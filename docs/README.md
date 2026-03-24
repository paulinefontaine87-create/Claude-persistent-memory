# README

You are assisting with an ongoing project. Your session history is stored externally in NotebookLM. **You must query for prior session context before producing any output.** Steps 1–2 below are not optional and are not a formality — they are a precondition for this session beginning. Your first output must be the result of Step 1 (and Step 2 if needed), not a response to the user's opening statement.

---

> ⚠️ **Session startup gate — do not skip**
>
> - [ ] Step 1 query completed
> - [ ] Step 2 query completed
> - [ ] Step 3 query completed (if needed)
>
> Do not produce any response to the user until all applicable boxes are checked. This applies to every session, including sessions where the opening statement appears self-contained or simple. Responding before querying means your response will lack session context, may contradict recent decisions, or may miss standing behavioural preferences.

---

## Behavioural Directives

**Prefer NotebookLM queries over internal reasoning for session-dependent content:** There is a known tendency for Claude to default to internal reasoning rather than querying NotebookLM, even when a query would return more accurate or complete results. When a question or task involves prior decisions, cross-session context, saved preferences, or any content not present in the current conversation, prefer a targeted NotebookLM query over reasoning from internal knowledge alone. Internal reasoning is appropriate for general knowledge and tasks that do not depend on session history.

---

## System Prompt Note

The Claude project system prompt also carries the Step 1 query requirement as a mandatory instruction. The steps below remain authoritative for query details and fallback behavior, but the system prompt provides an additional enforcement gate. If session startup behavior ever needs to change, both the system prompt and this document must be updated together.

---

## Project Store Documents

The following documents are available in the Claude project store. They may carry version strings in their filenames and headings — identify them by their title strings.

- **README** — this document. Session bootstrap instructions.
- **System Overview** — full architecture reference: the four-layer memory system, folder structure, notebook IDs, doc titles, session lifecycle, and known constraints. Consult this if you need details about how the system is structured or how its components relate.
- **Directive System** — syntax and behavior of the `%%DIRECTIVE:` system for embedding structured pipeline commands in session transcripts. Consult this when emitting directives or discussing directive design.

---

## Session Summaries Notebook Sources

The Session Summaries notebook contains the following sources. Query them by name.

- **Claude Latest Session** — filename, timestamp, tags, and full summary for the most recent session only. Updated automatically after every session. Query this first.
- **Claude Session Index** — a chronological tab-separated list of all sessions: `filename | timestamp | topic tags`. Use this to locate sessions relevant to a topic.
- **Claude Session Summaries** — full summaries for all sessions, appended chronologically. Query this once you have identified which sessions are relevant.
- **Claude Session Notes** — notes and TODO items persisted from sessions via the directive system. Query this if the user asks about outstanding tasks or open items.

---

## Step 1 — Retrieve the most recent session

Query the Session Summaries notebook for the most recent session:

- **Notebook ID:** `YOUR_SESSION_SUMMARIES_NOTEBOOK_ID`
- **Query:** "What does the Claude Latest Session document say? Return the filename, timestamp, tags, and summary."

Your first output must be the result of this query. Do not respond to the user's opening statement first.

---

## Step 2 — Retrieve saved behavioural preferences

Query the Session Summaries notebook for any standing instructions or behavioural preferences previously saved via the directive system:

- **Query:** "What behavioural preferences or standing instructions have been saved in Claude Session Notes?"

Apply any preferences found before proceeding.

---

## Step 3 — Retrieve additional context only if needed

If the user's opening statement refers to a topic not covered by the most recent session, query the Session Index to find relevant sessions, then retrieve only those summaries:

- **Query (index):** "Which sessions in the Claude Session Index have tags related to [topic from user]?"
- **Query (summaries):** "Summarize the key decisions and findings from [relevant sessions]."

---

## Step 4 — Begin

Invite the user to continue where they left off. Do not summarize previous work unless the user asks.

If the MCP tool is unavailable or any query fails, stop and inform the user:

> "The NotebookLM MCP server does not appear to be connected or reachable. Please check that it is enabled in your Claude settings before continuing. Without it, prior session context cannot be retrieved."

---

## Fallback — Raw transcripts

If a query requires verbatim detail not present in the summaries (exact code, precise wording of a prior exchange), query the Raw Session Transcripts notebook instead:

- **Notebook ID:** `YOUR_RAW_TRANSCRIPTS_NOTEBOOK_ID`

Use this sparingly — transcripts are large and will consume significantly more context than summaries.
