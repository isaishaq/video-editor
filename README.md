# AI Video Editor (Travel Vlog & Montage Workspace)

An AI-assisted editing workspace for turning large folders of raw travel footage into clean, frame-accurate, trimmable **vlogs** or **high-energy montages** directly inside **Adobe Premiere Pro**.

## Features

- **One Folder per Trip, Multiple Edits Inside**: Drop all your trip footage into `raw/` once, analyze it once into a shared `analysis/` cache, and create multiple cuts (`edits/01-hype-montage`, `edits/02-story-vlog`, etc.) from the same footage without duplicating files.
- **Visual + Audio Clip Triage**: Generates lightweight 3×2 contact sheets (`analysis/frames/`) and audio loudness + FPS/slow-mo metadata (`analysis/clip_catalog.json`) so the AI can visually inspect clips, classify them into **A-Roll**, **Hero Moments**, **Bridge / B-Roll**, or **Skip / Dud** (`analysis/clip_index.json`), and pitch concrete video options before cutting.
- **Two Built-in Editing Modes**: Reusable presets for story-driven vlogs (`inspiration/vlog_style.md`) and excitement-driven highlight montages (`inspiration/montage_style.md`).
- **Cached Word-Level Transcription**: Uses a single reusable WhisperX (`large-v3`) environment and transcribes only the clips with speech (`--only-aroll` or `--files`), caching transcripts under `analysis/transcripts/` so no clip is ever transcribed twice.
- **Approval-First Live Premiere Pro Assembly**: Proposes `edits/<edit-name>/cuts.json`, waits for your approval, frame-snaps every cut, and lays real, trimmable edit points onto a footage-matched Premiere Pro sequence via `Adobe_Premiere_Pro_MCP` (`v1.2.3`).

---

## Folder Structure

```text
video-editor/
├── scripts/                    # Shared helper scripts (tracked in Git)
│   ├── bootstrap_machine.py    # One-command setup for WhisperX + Premiere MCP on any PC/Mac
│   ├── inspect_raw.py          # Recursive ffprobe scan (supports raw/day1/, slow-mo & orientation flags)
│   ├── analyze_clips.py        # Builds 3x2 visual contact sheets, audio stats & clip_index.json
│   ├── transcribe.py           # Runs cached WhisperX large-v3 word-level transcription
│   └── validate_cuts.py        # Validates edits/<edit>/cuts.json and snaps cuts to whole frames
├── inspiration/                # Shared editing modes & taste notes (tracked in Git)
│   ├── style_notes.md          # Personal pacing, creator references & keep/cut preferences
│   ├── vlog_style.md           # Story-first vlog preset (A-roll spine + V2 B-roll cover)
│   └── montage_style.md        # Excitement-first montage preset (peak 1.0–2.5s visual moments)
├── projects/                   # Per-trip folders (gitignored — footage stays local/SSD/cloud)
│   └── <trip-name>/            # e.g., 2026-06-japan-trip/
│       ├── raw/                # Dump all trip clips here once (optional day1/, day2/ subfolders)
│       ├── analysis/           # Shared AI cache (computed once, reused across edits)
│       │   ├── clip_catalog.json
│       │   ├── frames/         # Cached 3x2 visual contact sheets (*_sheet.jpg)
│       │   ├── transcripts/    # Cached WhisperX word transcripts (words_*.json)
│       │   └── clip_index.json # AI classification (A-Roll, Hero Moment, Bridge/B-Roll, Skip)
│       ├── edits/              # One subfolder per video cut from this trip
│       │   ├── 01-hype-montage/
│       │   │   ├── brief.md
│       │   │   ├── cuts.json
│       │   │   └── cuts_snapped.json
│       │   └── 02-story-vlog/
│       │       ├── brief.md
│       │       ├── cuts.json
│       │       └── cuts_snapped.json
│       ├── <trip-name>.prproj  # One Premiere project with sequences per edit
│       └── output/             # Optional exports or previews
├── vendor/                     # Cloned MCP connectors (gitignored, built by bootstrap script)
├── AGENTS.md                   # Workspace rules for Antigravity
├── GEMINI.md                   # Portable architecture & workflow notes (loaded by Antigravity)
├── prompt.md                   # Core AI editor instructions
└── .mcp.example.json           # Template for local .mcp.json (actual .mcp.json is gitignored)
```

---

## Prerequisites

Install these base tools once on each machine:

- **FFmpeg & FFprobe**
- **Git**
- **uv** (Python package/version manager)
- **Node.js 22+** (LTS)
- **Adobe Premiere Pro** (for live timeline control)

### Windows (`winget`)
```powershell
winget install -e --id Gyan.FFmpeg
winget install -e --id astral-sh.uv
winget install -e --id OpenJS.NodeJS.LTS
```
*(Restart your terminal / Antigravity after installing so `PATH` refreshes.)*

### macOS (`brew`)
```bash
brew install ffmpeg uv node git
```

---

## One-Command Bootstrap (Setting Up Another Machine)

Use this whenever you set up this repository on a second PC or Mac.

### 1. Clone the repository
```bash
git clone https://github.com/isaishaq/video-editor.git
cd video-editor
```

### 2. Run the One-Command Bootstrap
```bash
# Windows (PowerShell)
python scripts/bootstrap_machine.py

# macOS
python3 scripts/bootstrap_machine.py
```

**What `bootstrap_machine.py` automatically sets up for you:**
1. Installs a `uv`-managed **Python 3.11** (avoiding Windows Anaconda DLL conflicts) and creates the reusable WhisperX environment at `~/.cache/video-editor/whisperx-venv`.
2. Clones `Adobe_Premiere_Pro_MCP` pinned to **`v1.2.3` (commit `12684e3`)** into `vendor/premiere-mcp/` and builds it (`npm install && npm run build`).
3. Installs the **Adobe Premiere Pro CEP panel** (`MCPBridgeCEP`), enables Adobe `PlayerDebugMode`, and runs the OS doctor check.
4. Generates a machine-specific `.mcp.json` and merges the `premiere-pro` MCP server into Antigravity's `~/.gemini/config/mcp_config.json`.

> **Optional flags**:
> - `python scripts/bootstrap_machine.py --skip-premiere` — only set up WhisperX (skip Premiere MCP).
> - `python scripts/bootstrap_machine.py --skip-whisperx` — only set up Premiere Pro MCP & CEP panel.
>
> **NVIDIA GPU on Windows**: PyPI installs CPU-only PyTorch by default. If your second machine has an NVIDIA GPU, swap `torch` and `torchaudio` inside `~/.cache/video-editor/whisperx-venv` to the matching `cu128` wheels (same version WhisperX installed). On non-NVIDIA GPUs or macOS, `scripts/transcribe.py` automatically runs in **CPU `int8`** mode.

### 3. Start the Premiere Pro CEP Bridge
- Launch (or quit and reopen) **Adobe Premiere Pro**.
- Create a **new, empty project** inside `projects/<trip-name>/`, save it under a real name, and keep it open.
- Go to **Window > Extensions > MCP Bridge (CEP)**.
- Confirm the Temp Directory is `<OS temp>/premiere-mcp-bridge`, then click **Save Configuration** and **Start Bridge**.

### 4. Restart Antigravity
- Restart Antigravity in this folder and approve the `premiere-pro` MCP connector when prompted.

---

## Travel Footage Workflow (Triage → Choose Mode → Cut)

1. **Drop Raw Footage**: Put all clips from a trip into `projects/<trip-name>/raw/` (subfolders like `day1/`, `day2/` are supported automatically).
2. **Scan & Generate Visual Contact Sheets**:
   ```bash
   python scripts/analyze_clips.py --project 2026-06-japan-trip
   ```
   This probes every clip (chronological order, resolution, orientation, slow-mo ≥48fps flag, audio loudness) and generates 3×2 visual contact sheets in `analysis/frames/`.
3. **AI Classification & Video Pitch**:
   Ask Antigravity to classify the trip. It inspects the contact sheets, populates `analysis/clip_index.json` (`A-Roll`, `Hero Moment`, `Bridge / B-Roll`, `Skip / Dud`), and pitches what you can build (e.g., a 45s hype montage, a story vlog, or both). You pick the direction and clips.
4. **Transcribe Speech Clips Only** *(needed for vlogs or soundbites; cached forever in `analysis/transcripts/`)*:
   ```powershell
   # Windows — transcribe only clips classified as A-Roll
   $env:USERPROFILE\.cache\video-editor\whisperx-venv\Scripts\python.exe scripts/transcribe.py --project 2026-06-japan-trip --only-aroll

   # macOS
   ~/.cache/video-editor/whisperx-venv/bin/python scripts/transcribe.py --project 2026-06-japan-trip --only-aroll
   ```
5. **Review & Approve the Cut List**:
   The AI writes `edits/<edit-name>/brief.md` and `edits/<edit-name>/cuts.json` (using `inspiration/vlog_style.md` or `inspiration/montage_style.md`) and stops for your approval.
6. **Validate & Frame-Snap Cuts**:
   ```bash
   python scripts/validate_cuts.py --project 2026-06-japan-trip --edit 01-hype-montage
   ```
7. **Assemble in Premiere Pro**:
   The AI imports your chosen clips into organized bins, creates a footage-matched sequence, places every segment as a real trimmable clip, verifies clip counts and durations frame-for-frame, and saves the project.

---

## Using Across Multiple Machines

GitHub syncs the **code, scripts, and style presets** — never raw footage or machine-local installs. To edit seamlessly across multiple machines:

1. **Code & Style Notes (`GitHub`)**: Pull this repo on Machine B and run `python scripts/bootstrap_machine.py` once.
2. **Projects & Raw Footage (`External NVMe SSD` or `Private Cloud Sync`)**:
   - Store your `projects/` folder on a fast external SSD (recommended for large travel footage) or private sync folder (Google Drive, OneDrive, Syncthing, or NAS).
   - Point every script to that shared projects folder via `--projects-dir` or the `VIDEO_EDITOR_PROJECTS_DIR` environment variable:
     ```powershell
     # Example (Windows PowerShell)
     $env:VIDEO_EDITOR_PROJECTS_DIR = "E:\VideoProjects"
     python scripts/analyze_clips.py --project 2026-06-japan-trip
     ```
     ```bash
     # Example (macOS / Linux)
     export VIDEO_EDITOR_PROJECTS_DIR="/Volumes/EditSSD/VideoProjects"
     python3 scripts/analyze_clips.py --project 2026-06-japan-trip
     ```

---

## Troubleshooting & Notes

- **Windows + Anaconda**: `bootstrap_machine.py` explicitly installs a `uv`-managed Python 3.11 (`--python-preference only-managed`) because older Anaconda `msvcp140.dll` runtimes can crash `onnxruntime` on import (`0xC0000005`).
- **Premiere CEP Panel Missing**: Adobe only scans CEP extensions and `PlayerDebugMode` at launch — quit Premiere completely and reopen it.
- **Starter Scope**: This starter creates an approved, trimmable rough cut based on visual contact sheets and word timestamps plus fixed padding. It does not perform waveform-verified cuts, audio mixing/polish, color grading, captions/graphics, SFX, music, or final platform exports.

---

## Maintenance Rule

Per [AGENTS.md](./AGENTS.md), **update this `README.md` before every `git push`** whenever scripts, folder layout, or setup steps change.
