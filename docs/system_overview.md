# System Overview

---

## Purpose

This system gives Claude persistent memory across conversations. Claude cannot natively retain context between sessions — when a conversation ends, everything in its context window is lost. This architecture compensates by encoding session history into an external queryable store and instructing Claude to retrieve it at session start.

The system is built entirely from free-tier Google ecosystem tools plus Claude's existing MCP integrations. It requires no custom infrastructure, API keys, or paid services beyond what is already available.

---

## Architecture

Four layers, each with a distinct role, organized by volatility and access pattern.

```
┌─────────────────────────────────────────────────────────┐
│  Layer 1 — Claude Project Store            [static]     │
│  Reference docs, README, procedural guides              │
│  Claude reads automatically via RAG at session start     │
└─────────────────────────────────────────────────────────┘
        │ reads at session start
        ▼
┌─────────────────────────────────────────────────────────┐
│  Layer 3 — NotebookLM                      [medium]     │
│  Semantic retrieval over session history                 │
│  Claude queries via MCP tool (notebook_query)            │
│  Indexes Google Docs from Layer 2 via live reference     │
└─────────────────────────────────────────────────────────┘
        ▲ live sync (automatic)
        │
┌─────────────────────────────────────────────────────────┐
│  Layer 2 — Google Drive                    [high]       │
│  Session transcripts, Google Docs, Colab notebooks      │
│  Primary writable store for all dynamic content          │
└─────────────────────────────────────────────────────────┘
        ▲ reads from / writes to
        │
┌─────────────────────────────────────────────────────────┐
│  Layer 4 — Google Colab + Gemini           [on-demand]  │
│  Pipeline execution: summarize, archive, sync to Docs   │
│  Triggered manually after each session                   │
└─────────────────────────────────────────────────────────┘
```

---

## Layer Details

### Layer 1 — Claude Project Store

**What lives here:** The bootstrap README and static reference documents Claude needs at the start of every session. Contents may change over time as the project evolves.

**Current documents:**
- **README** — session bootstrap instructions and startup query sequence
- **System Overview** — this document; full architecture reference
- **Directive System** — syntax and behavior of the `%%DIRECTIVE:` system for embedding structured pipeline commands in session transcripts

**How Claude accesses it:** Automatically, via RAG. Files attached to a Claude Project are indexed and available in context at conversation start without any explicit retrieval step.

**Constraints:**
- Claude cannot create or edit files here. All updates require manual upload by the user.
- JSON files are not supported and will silently stall indexing. Use plain text, Markdown, or PDF only.

### Layer 2 — Google Drive

**What lives here:** Raw session transcripts, the consolidated Google Docs that NotebookLM indexes, archived transcripts, and the Colab pipeline notebooks.

**Folder structure:**

```
My Drive/
├── claude_logs/
│   ├── *.md                                  ← raw transcripts dropped here after each session
│   ├── log_archive/
│   │   └── *_archived_*.md                   ← timestamped copies of raw transcripts
│   ├── Claude Session Summaries              ← Google Doc; all session summaries, appended chronologically
│   ├── Claude Raw Session Transcripts        ← Google Doc; all verbatim transcripts, appended chronologically
│   ├── Claude Session Index                  ← Google Doc; tab-separated index: filename | timestamp | tags
│   ├── Claude Latest Session                 ← Google Doc; filename, timestamp, tags, and summary for most recent session only; overwritten each run
│   └── Claude Session Notes                  ← Google Doc; notes and TODO items persisted via the directive system
└── Colab Notebooks/
    └── gemini_summarizer.ipynb               ← the processing pipeline Colab notebook
```

The five Google Docs are created automatically by the pipeline on first run if they do not already exist. The `claude_logs/` folder and `log_archive/` subfolder must be created manually before first use.

**Locating documents:** Claude does not access Drive directly. Documents are located and queried by name through the Session Summaries NotebookLM notebook. Direct Google Doc URLs are not maintained here — they are fragile and not required for Claude's operation.

**Security note:** The architecture intentionally keeps Claude at arm's length from Google Drive. All Drive interactions are handled by the user manually or via the Colab pipeline — Claude never has direct read/write access to Drive content. This avoids exposing Drive to arbitrary LLM-initiated modifications, which would be difficult to audit or constrain reliably.

### Layer 3 — NotebookLM

**What lives here:** Two notebooks, each indexing Google Docs from Layer 2. NotebookLM holds live references to each Doc — when a Doc is updated, NotebookLM syncs automatically (with a short delay).

**Notebook 1 — Session Summaries** (routine queries)
- Sources:
  - **Claude Session Summaries** — full summaries for all sessions, appended chronologically
  - **Claude Session Index** — chronological tab-separated index: `filename | timestamp | topic tags`
  - **Claude Latest Session** — filename, timestamp, tags, and summary for the most recent session only; overwritten on each pipeline run
  - **Claude Session Notes** — notes, TODO items, and standing behavioral preferences persisted from sessions via the directive system
- Use: Claude queries this notebook at every session start for prior context and standing preferences. Session Notes is also queried on demand when the user asks about outstanding tasks or open items.

**Notebook 2 — Raw Session Transcripts** (deep queries)
- Indexes: "Claude Raw Session Transcripts" Google Doc
- Use: Query only when summaries are insufficient and full verbatim detail is needed — exact code versions, precise wording of a prior exchange, etc.

**How Claude accesses it:** Via the NotebookLM MCP server (https://github.com/jacob-bd/notebooklm-mcp-cli). The MCP server must be connected in Claude's settings for retrieval to work. The README includes a failure check — if the MCP tool is unavailable, Claude stops and informs the user rather than proceeding without context.

**Claude's NotebookLM capabilities:** Claude can do more than just query. Via the MCP server, Claude can create/update/delete notes, add sources, delete sources, create and delete notebooks, run web or Drive research to find new sources, and generate studio artifacts. This makes NotebookLM a read-write store for Claude, not just a retrieval layer.

**Key design decision:** All session content is consolidated into single Google Docs (one for summaries, one for raw transcripts, etc.) rather than individual files per session. NotebookLM has native, stable support for Google Docs via live reference.

### Layer 4 — Google Colab + Gemini

**What lives here:** The Colab notebook that runs the processing pipeline for session transcripts.

**Current scripts:**
- `gemini_summarizer.ipynb` (v0.11.0) — the primary pipeline script; processes transcripts, summarizes via Gemini, extracts tags, parses directives, and writes to five Google Docs
- `notebooklm_refresh.py` (v0.3.0) — local post-processing script; discovers and refreshes all sources in both NotebookLM notebooks after the pipeline runs

**What the pipeline does:**
1. Mounts Google Drive and authenticates
2. Scans `claude_logs/` for Markdown files (`.md`), sorted by modification time (chronological order)
3. For each file:
   - Scans for `%%DIRECTIVE: {...}` lines and collects valid directives
   - Archives a timestamped copy to `claude_logs/log_archive/`
   - Calls Gemini (via `google.colab.ai`, free tier) to produce a summary (under 500 words, plain prose, preserving decisions/topics/action items/findings); directive lines are excluded from summarization
   - Extracts topic tags via Gemini
   - Removes the original from `claude_logs/`
4. Appends all summaries to the **Claude Session Summaries** Google Doc
5. Appends all raw transcripts to the **Claude Raw Session Transcripts** Google Doc
6. Appends a tab-separated index row to the **Claude Session Index** Google Doc
7. Overwrites the **Claude Latest Session** Google Doc with the most recent session's filename, timestamp, tags, and summary
8. Appends any `save_note` directives to the **Claude Session Notes** Google Doc

**Division of labor:** Claude designs and documents code; Gemini in Colab executes it. During development, Gemini proved unreliable for tasks requiring judgement — it frequently reached for outdated patterns and required extensive iteration to arrive at correct solutions. The established approach is to have Claude produce well-specified code and use Gemini only for targeted execution tasks (running scripts, calling APIs) rather than open-ended problem solving.

**Trigger:** Manual. After exporting a session transcript, the user drops the Markdown file into `claude_logs/` and runs the Colab notebook. No automation or scheduling is currently configured.

---

## Session Lifecycle

### 1. Session start

Claude reads the README from the project store (automatic via RAG), then queries the NotebookLM Session Summaries notebook using the MCP tool. If the MCP tool is unavailable, Claude stops and asks the user to check the connection. Otherwise, Claude retrieves the most recent session summary and standing behavioral preferences from Session Notes, then retrieves any additional context needed based on the user's opening statement, and invites the user to continue.

### 2. During the session

Normal conversation. Claude has access to the project store files and the NotebookLM MCP tool for querying session history and managing notebook content. Claude may emit `%%DIRECTIVE:` lines in its responses to flag items for pipeline action — for example, to save notes, TODO items, or standing behavioral preferences. See the Directive System document for full syntax and conventions.

### 3. Session end

The user exports the conversation transcript using the AI Chat Exporter browser extension (https://www.ai-chat-exporter.net). The exported Markdown file is saved to `claude_logs/` in Google Drive.

### 4. Post-session processing

The user opens the pipeline Colab notebook and runs it. The script archives the raw transcript, generates a Gemini summary, extracts tags, processes any directives, and writes to all five Google Docs.

Once the Colab pipeline has completed, the user runs `notebooklm_refresh.py` locally. This script discovers and refreshes all sources in both NotebookLM notebooks, ensuring they reflect the latest Google Doc content. The next Claude session will pick up the new context.

---

## Known Technical Constraints

- **Claude cannot create or edit files in its own project store.** All updates to project store files require manual upload by the user.
- **Claude does not have direct access to Google Drive by design.** All Drive interactions go through the user manually or via the Colab pipeline, keeping LLM-initiated writes out of the picture entirely.
- **Gemini is unreliable for tasks requiring judgement.** Both the chat interface and Colab integration struggle with open-ended tasks, defaulting to outdated patterns and requiring heavy iteration. Best used for specific, well-defined execution tasks with Claude-designed code.
- **Gemini's chat interface is read-only for Drive.** Any Drive writes from Gemini require a Colab script.
- **NotebookLM sync is not instantaneous.** There is a short delay after a Google Doc is updated before the notebook reflects the new content.
- **JSON files are not supported** as Claude Project attachments and will silently stall indexing. Use plain text, Markdown, or PDF.

---

## External Dependencies

| Component | Source | Cost |
|---|---|---|
| Claude (claude.ai) | Anthropic | Free tier / subscription |
| Google Drive | Google | Free tier |
| Google Colab | Google | Free tier |
| Gemini in Colab (`google.colab.ai`) | Google | Free tier (monthly usage limits) |
| NotebookLM | Google | Free tier |
| NotebookLM MCP server | https://github.com/jacob-bd/notebooklm-mcp-cli | Open source |
| AI Chat Exporter | https://www.ai-chat-exporter.net | Browser extension |
