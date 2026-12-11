# Video Editor Workspace Notes (Portable)

> Put machine-specific paths, GPU details, and local quirks in `GEMINI.local.md` (gitignored).

## Folder Structure
- `scripts/` — Shared Python scripts across all trips (`bootstrap_machine.py`, `inspect_raw.py`, `analyze_clips.py`, `analyze_music.py`, `transcribe.py`, `validate_cuts.py`). All scripts enforce `PYTHONUTF8=1` and `HF_HUB_DISABLE_SYMLINKS=1` on Windows.
- `DJI OSMO Action 5 Pro Rec.709 to Color Grading LUTs/` — Tracked DJI Osmo Action 5 Pro Rec.709 `.cube` LUT pack (`Ju`, `Lan`, `Mei`, `Zhu`). **Always remind the user to select which LUT to use whenever starting an Adjustment Layer.**
- `inspiration/` — Shared editing presets (`vlog_style.md`, `montage_style.md`) and personal taste notes (`style_notes.md`). Reference videos in `inspiration/montage/` are gitignored.
- `music/` — Shared travel soundtrack library (`lively/`, `relaxing/`, tracked `playlist.md` & `README.md`; audio binaries are gitignored).
- `vendor/premiere-mcp/` — Cloned locally (gitignored) via `scripts/bootstrap_machine.py`. Pinned to `Adobe_Premiere_Pro_MCP` release `v1.2.3` (commit `12684e3`). Never use `npm install -g adobe-premiere-pro-mcp`.
- `projects/<trip-name>/` — One folder per trip/shoot (gitignored; can live on an external SSD or synced folder via `VIDEO_EDITOR_PROJECTS_DIR` or `--projects-dir`):
  - `project.json` — Optional pointer to an external `--raw-dir` (e.g., `E:\Gallery Isa\DJI\Trip\ABC`) so huge footage folders never need to be copied into `raw/`.
  - `raw/` — Default local raw clips folder (supports subfolders like `day1/`, `day2/`).
  - `analysis/` — Shared AI cache (`clip_catalog.json`, `batches/*.jpg` 4×6 grids, `frames/*_sheet.jpg` 3×2 sheets, `transcripts/words_*.json`, `clip_index.json`).
  - `edits/<edit-name>/` — Individual cuts from the same trip (`brief.md`, optional `music/`, `beats.json`, `cuts.json`, `cuts_snapped.json`), e.g. `01-abc-lively-wanderlust/`, `02-abc-dear-diary-journey/`.
  - `output/` — Optional final exports.

## Cross-Machine Rules
- **Always update `README.md` before every `git push`** when scripts, setup, or workflows change.
- **WhisperX shared venv**: `~/.cache/video-editor/whisperx-venv` (create once using uv-managed CPython 3.11 via `--python-preference only-managed`; reuse forever, never `--clear`). On Windows, avoid basing the venv on Anaconda Python because older Anaconda `msvcp140.dll` versions can crash `onnxruntime`.
- **Premiere Pro MCP**:
  - `PREMIERE_TEMP_DIR` must match the CEP panel's Temp Directory setting (`<OS temp>/premiere-mcp-bridge`).
  - Always build inside an already-open, saved, empty Premiere project (one `.prproj` per trip with multiple sequences per edit).
  - `create_sequence_from_clips` takes a single `projectItemId` string (not a list) and places the entire raw clip on V1/A1, so remove that full clip before laying cut segments with `add_to_timeline_batch`.
  - **Native Adjustment Layers**: Premiere ExtendScript (`app.project` / `qe.project`) has no `newAdjustmentLayer()` method, and the MCP `add_adjustment_layer` tool creates a transparent PNG that does not grade tracks below. Ask the user to run `File > New > Adjustment Layer` once per project, then reuse that `projectItem` (`isAdjustmentLayer: true`) on `V2` (overall grade + `VR Glow`) and `V3` (targeted exposure fixes) via ExtendScript.
  - **LUT Reminder**: Whenever creating or configuring a color-grading Adjustment Layer, always remind the user to pick a LUT from `DJI OSMO Action 5 Pro Rec.709 to Color Grading LUTs/` (`Ju`, `Lan`, `Mei`, `Zhu`) or confirm no LUT.
  - **Lumetri Color Property Indices (Premiere Pro 27)**: `14`=Temperature, `15`=Tint, `16`=Basic Saturation, `19`=Exposure, `20`=Contrast, `21`=Highlights, `22`=Shadows, `23`=Whites, `24`=Blacks, `40`=Faded Film, `41`=Sharpen, `42`=Vibrance, `43`=Creative Saturation, `110`=Vignette Amount, `113`=Vignette Feather.
  - **Reading Timeline Clip Color Labels**: Per-clip timeline labels (e.g., Rose = swap clip, Yellow = high exposure) are stored in the saved `.prproj` gzipped XML as `<asl.clip.label.name>BE.Prefs.LabelColors.N</asl.clip.label.name>` (`6`=Rose, `15`=Yellow), not on `TrackItem` or `projectItem.getColorLabel()`.
  - **Frame Verification**: Always call `set_playhead_position` before `export_frame` when exporting verification frames to visually inspect grades and exposure fixes.
