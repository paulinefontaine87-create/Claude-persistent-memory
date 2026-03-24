# Directive System

## Purpose

Directives are structured commands embedded in session transcripts that instruct the Colab pipeline to perform actions during processing. They allow Claude to flag items for persistence — notes, todos, and future action types — at the point in a conversation where they naturally arise, without requiring any post-session manual work.

---

## Syntax

A directive is a single line in a Claude response with the following format:

```
%%DIRECTIVE: {"action": "<action_type>", "topic": "<topic>", "content": "<content>"}
```

- `%%DIRECTIVE:` is the parse sigil. It is distinctive enough that it will not appear naturally in prose or code.
- The payload is a JSON object. Malformed JSON is skipped with a warning during processing.
- Directives appear in `## Response:` blocks in the exported transcript.

### Mangling convention

When discussing directive syntax in conversation — as examples, in documentation, or during design discussion — the sigil is mangled to prevent accidental parsing:

```
% %DIRECTIVE: { ... }
```

The mangling is dropped only when a directive is intended to be live (i.e. actually emitted for the pipeline to act on). Claude will note when a directive is live.

---

## Actions

### `save_note`

Saves a freeform note to the Claude Session Notes Google Doc.

```
%%DIRECTIVE: {"action": "save_note", "topic": "<subject>", "content": "<note text>"}
```

**Fields:**
- `topic` — short label for the note. Used as a header in the notes doc and as a lookup key.
- `content` — freeform prose. Should be self-contained enough to be useful without the surrounding conversation context.

**Output format in notes doc:**
```
=== <source filename> — <timestamp> ===
Topic: <topic>
<content>
```

### `save_note` with TODO convention

To record a deferred task, prefix the topic with `TODO:`:

```
%%DIRECTIVE: {"action": "save_note", "topic": "TODO: <subject>", "content": "<task description>"}
```

This uses no special pipeline logic — the TODO prefix is a topic naming convention only. Notes with `TODO:` in the topic are queryable as a group via NotebookLM or by direct text search in the notes doc.

### `save_note` with behavioural preference convention

To record a standing behavioural instruction or user preference, prefix the topic with `PREF:`:

```
%%DIRECTIVE: {"action": "save_note", "topic": "PREF: <subject>", "content": "<preference or instruction>"}
```

This uses no special pipeline logic — the PREF prefix is a topic naming convention only. At every session start, Claude queries Claude Session Notes for entries of this type as part of the standard startup sequence (see README Step 2). Preferences found are applied before the session begins. Content should be written as a direct instruction to Claude, self-contained enough to be actionable without the surrounding conversation context.

---

## Pipeline integration

The Colab script (`gemini_summarizer.ipynb`) handles directives as follows:

1. Before summarization, each transcript is scanned for lines matching `%%DIRECTIVE: {...}`.
2. Valid directives are parsed and collected.
3. The Gemini summarization prompt explicitly ignores `%%DIRECTIVE:` lines so they do not appear in summaries.
4. After all other docs are written, `save_note` directives are appended to the Claude Session Notes Google Doc (created automatically on first run, same pattern as other docs).
5. Unknown action types are skipped with a printed warning.

**Note:** The notes doc has no deduplication check. Re-processing a transcript will duplicate its notes entries. Re-processing should be avoided where possible.

---

## NotebookLM integration

Once the Claude Session Notes doc exists in Drive, add it to the Session Summaries notebook as a source. Claude can then query it during sessions to surface saved notes, outstanding TODOs, and standing behavioural preferences.

---

## Adding new action types

New actions are added by:
1. Defining the action name and required fields in this document.
2. Adding a handler branch in the notes-writing block of the Colab script.
3. Bumping the script version (patch if the action is additive, minor if it changes existing behavior).
