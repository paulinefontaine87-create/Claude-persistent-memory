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
  - If credentials are missing or expired, NotebookLMClient raises — a missing
    storage file surfaces as FileNotFoundError, not ValueError. The script
    catches both, prints a clear message, and exits without proceeding.
    Re-authenticate with `notebooklm login` and re-run.
  - Notebooks whose id is still a `YOUR_..._ID` placeholder are skipped, so a
    partially configured setup reports cleanly instead of erroring per notebook.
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
    def _auth_failed(exc):
        print(f"ERROR: NotebookLM authentication failed — {exc}")
        print("Run 'notebooklm login' to authenticate, then retry.")

    # from_storage() is a context manager, not a coroutine; awaiting it is
    # deprecated in notebooklm-py >=0.7. Missing credentials surface as
    # FileNotFoundError when the context is entered, so guard both steps.
    try:
        client_ctx = NotebookLMClient.from_storage()
    except (ValueError, OSError) as e:
        _auth_failed(e)
        return

    try:
        client = await client_ctx.__aenter__()
    except (ValueError, OSError) as e:
        _auth_failed(e)
        return

    try:
        for notebook in NOTEBOOKS:
            print(f"--- {notebook['name']} ---")
            if notebook["id"].startswith("YOUR_"):
                print("  SKIPPED: notebook id not configured")
                continue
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
    finally:
        await client_ctx.__aexit__(None, None, None)

    print("--- done ---")

if __name__ == "__main__":
    asyncio.run(refresh_all())