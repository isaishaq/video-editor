# Workspace Agent Rules

1. **Always update `README.md` before every `git push`**:
   - Whenever scripts, folder conventions, setup steps, or supported editing workflows change, update `README.md` so it stays accurate and clear before committing and pushing.
2. **Never commit secrets, machine-specific paths, or raw media**:
   - Keep `.mcp.json`, `GEMINI.local.md`, `vendor/`, and `projects/*` out of Git (they are gitignored).
   - Keep `GEMINI.md` portable across machines; put machine-specific hardware or path notes in `GEMINI.local.md`.
3. **Trip Triage, Music & Multi-Mode Editing Workflow**:
   - Always run `scripts/analyze_clips.py --project <trip>` (passing `--raw-dir <path>` when footage lives on an external drive so large media is never copied) to inspect metadata and generate labeled 4×6 batch overview grids (`analysis/batches/`) or 3×2 contact sheets (`analysis/frames/`).
   - Visually inspect batch grids / contact sheets, classify every clip into `analysis/clip_index.json` (`A-Roll (Vlog / Story)`, `Hero Moment (Montage Gold)`, `Bridge / B-Roll`, `Skip / Dud`), and pitch concrete video options (vlog, montage, or both) so the user chooses which clips and style(s) to include before transcribing or cutting.
   - **Montages always include music**: Before finalizing a montage, check `edits/<edit>/music/` or `music/{lively,relaxing}/`; if no song is chosen yet, ask the user or search the web for `"trending cinematic travel songs for tiktok/reels"` matching the vibe, run `scripts/analyze_music.py` to generate `beats.json`, cut to the beat/drop, and place the track on `A2` beneath/alongside live `A1` camera audio.
   - Cache WhisperX transcripts in `projects/<trip>/analysis/transcripts/` (transcribe only needed speech/A-roll clips with `--only-aroll` or `--files`, never transcribe the same clip twice).
   - Store each video edit under `projects/<trip>/edits/<edit-name>/` (`brief.md`, `music/`, `beats.json`, `cuts.json`, `cuts_snapped.json`), follow `inspiration/vlog_style.md` or `inspiration/montage_style.md`, and wait for explicit user approval of `cuts.json` (unless the user explicitly asks to build immediately) before assembling the Premiere Pro sequence.
   - Match sequence resolution, orientation, and frame rate to the footage via `ffprobe`, snap cuts to whole frames, and place real trimmable clips (never flatten onto an app timeline).
4. **Color Grading, LUT Reminder & Adjustment Layers**:
   - **Always remind the user to select a LUT before grading**: Whenever starting an Adjustment Layer for color grading, explicitly list the available DJI LUTs in `DJI OSMO Action 5 Pro Rec.709 to Color Grading LUTs/` (`Ju`, `Lan`, `Mei`, `Zhu`) and ask the user which LUT (if any) they want to apply.
   - **Use real native Premiere Adjustment Layers**: Do not use the MCP `add_adjustment_layer` tool (it inserts a transparent PNG that does not grade clips underneath). If the project does not yet contain a native Adjustment Layer (`isAdjustmentLayer: true`), prompt the user to create one via `File > New > Adjustment Layer`, then place it on `V2` (overall warm sunlit grade with `Lumetri Color` + `VR Glow`) and `V3` (individual exposure-fix layers over high-exposure / Yellow-labeled clips).
   - **Visually verify graded frames**: Set the playhead and export verification frames (`export_frame`) to inspect highlights, snow/sky retention, and midtone brightness before saving the final sequence.
