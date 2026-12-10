# Video Editor Workspace Notes (Portable)

> Put machine-specific paths, GPU details, and local quirks in `GEMINI.local.md` (gitignored).

## Folder Structure
- `scripts/` — Shared Python helper scripts across all projects (`bootstrap_machine.py`, `inspect_raw.py`, `transcribe.py`, `validate_cuts.py`). All scripts enforce `PYTHONUTF8=1` and `HF_HUB_DISABLE_SYMLINKS=1` on Windows.
- `inspiration/` — Shared pacing references, style notes (`style_notes.md`), and travel/vlog examples.
- `vendor/premiere-mcp/` — Cloned locally (gitignored) via `scripts/bootstrap_machine.py`. Pinned to `Adobe_Premiere_Pro_MCP` release `v1.2.3` (commit `12684e3`). Never use `npm install -g adobe-premiere-pro-mcp`.
- `projects/<project-name>/` — Per-project folders containing `raw/`, `transcript/`, and `output/` (gitignored). Can also live on an external SSD or synced folder via `VIDEO_EDITOR_PROJECTS_DIR` or `--projects-dir`.

## Cross-Machine Rules
- **Always update `README.md` before every `git push`** when scripts, setup, or workflows change.
- **WhisperX shared venv**: `~/.cache/video-editor/whisperx-venv` (create once using uv-managed CPython 3.11 via `--python-preference only-managed`; reuse forever, never `--clear`). On Windows, avoid basing the venv on Anaconda Python because older Anaconda `msvcp140.dll` versions can crash `onnxruntime`.
- **Premiere Pro MCP**:
  - `PREMIERE_TEMP_DIR` must match the CEP panel's Temp Directory setting (`<OS temp>/premiere-mcp-bridge`).
  - Always build inside an already-open, saved, empty Premiere project.
  - `create_sequence_from_clips` takes a single `projectItemId` string (not a list) and places the entire raw clip on V1/A1, so remove that full clip before laying cut segments with `add_to_timeline_batch`.
