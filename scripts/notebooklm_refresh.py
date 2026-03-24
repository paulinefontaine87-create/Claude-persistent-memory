"""
notebooklm_refresh — v0.3.1

Purpose:
  Refreshes all Google Drive sources in the Session Summaries and Raw Session
  Transcripts NotebookLM notebooks. Discovers sources at runtime by listing
  each notebook's sources, so no source IDs need to be maintained here.

  Run this after the Colab pipeline has finished writing to the Google Docs,
  to ensure NotebookLM reflects the latest session content.

Inputs:
  None. Only notebook IDs are configured below; source IDs are discovered
  at runtime via client.sources.list().

Outputs:
  None. Triggers an in-place refresh of each source found in each notebook.

Dependencies:
  - notebooklm-py: Unofficial Python API for Google NotebookLM.
    Install: pip install notebooklm-py
    Auth setup (one-time): notebooklm login

Trigger:
  Manual. Run from a terminal after the Colab pipeline completes:
    python notebooklm_refresh.py

Notes:
  - Requires a valid notebooklm-py auth session. Run `notebooklm login` once
    to authenticate; credentials are stored locally and reused on subsequent runs.
  - If credentials have expired, a ValueError is raised by NotebookLMClient.
    The script catches this, prints a clear message, and exits without proceeding.
    Re-authenticate with `notebooklm login` and re-run.
  - Source discovery uses client.sources.list(), consistent with the library's
    namespaced API design. Only notebook IDs need updating if notebooks change.
  - Refresh failures are non-fatal: the script warns and continues rather than
    aborting. A failed refresh can be retried manually in the NotebookLM UI.
  - Add delays between refreshes if rate limiting becomes a problem.
"""

import asyncio
from notebooklm import NotebookLMClient

# --- Config ---
# Replace these with the notebook IDs from your own NotebookLM setup.
# See the setup guide in the repository README for instructions.
NOTEBOOKS = [
    {"name": "Session Summaries",       "id": "YOUR_SESSION_SUMMARIES_NOTEBOOK_ID"},
    {"name": "Raw Session Transcripts", "id": "YOUR_RAW_TRANSCRIPTS_NOTEBOOK_ID"},
]

# --- Refresh ---
async def refresh_all():
    """Discover and refresh all sources in each configured notebook."""
    try:
        client_ctx = await NotebookLMClient.from_storage()
    except ValueError as e:
        print(f"ERROR: NotebookLM authentication failed — {e}")
        print("Run 'notebooklm login' to re-authenticate, then retry.")
        return

    async with client_ctx as client:
        for notebook in NOTEBOOKS:
            print(f"--- {notebook['name']} ---")
            try:
                sources = await client.sources.list(notebook["id"])
            except Exception as e:
                print(f"  WARNING: could not list sources: {e}")
                continue

            if not sources:
                print("  no sources found")
                continue

            for source in sources:
                try:
                    await client.sources.refresh(
                        notebook_id=notebook["id"],
                        source_id=source.id,
                    )
                    print(f"  refreshed: {source.title}")
                except Exception as e:
                    print(f"  WARNING: failed to refresh '{source.title}': {e}")

    print("--- done ---")

if __name__ == "__main__":
    asyncio.run(refresh_all())