# AI Video Editor (Travel Vlog & Montage Workspace)

An AI-assisted editing workspace for turning large folders of raw travel footage into clean, frame-accurate, trimmable **vlogs** or **high-energy montages** directly inside **Adobe Premiere Pro**.

## Features

- **One Folder per Trip, Zero Footage Copying**: Point any trip to an existing footage folder with `--raw-dir` (saved in `projects/<trip>/project.json`) or use `raw/`, analyze it once into `analysis/`, and create multiple cuts (`edits/01-lively-wanderlust`, `edits/02-dear-diary`, `edits/03-story-vlog`) from the same trip.
- **Scales to 500+ Clips**: Parallel `ffprobe` + keyframe thumbnails packed into day-grouped 4×6 **Batch Overview Grids** (`analysis/batches/`) for rapid full-trip classification into **A-Roll**, **Hero Moments**, **Bridge / B-Roll**, or **Skip / Dud**, plus on-demand 3×2 detailed contact sheets (`analysis/frames/`) for exact cut timing.
- **Built-in Music & Beat-Sync Structure**: Shared `music/{lively,relaxing}/` library + tracked `music/playlist.md` (curated + web-searched trending TikTok/Reels tracks), per-edit `edits/<edit>/music/` overrides, and `scripts/analyze_music.py` to detect BPM, beats, and energy drops (`beats.json`) so montages always have music on `A2` overlapping live `A1` camera audio.
- **Two Built-in Editing Modes**: Reusable presets for story-driven vlogs (`inspiration/vlog_style.md`) and cinematic, lively/relaxing montages (`inspiration/montage_style.md`).
- **Cached Word-Level Transcription**: Uses a single reusable WhisperX (`large-v3`) environment and transcribes only the clips with speech (`--only-aroll` or `--files`), caching transcripts under `analysis/transcripts/` so no clip is ever transcribed twice.
- **Approval-First Live Premiere Pro Assembly & Non-Destructive Grading**: Proposes `edits/<edit-name>/cuts.json`, waits for your approval, frame-snaps every cut, lays real trimmable edit points onto a footage-matched Premiere Pro sequence via `Adobe_Premiere_Pro_MCP` (`v1.2.3`), balances per-clip `A1` audio under `A2` music, reminds you to select a DJI LUT whenever starting an Adjustment Layer, and stacks non-destructive `V2` overall warm film grading (`Lumetri Color` + `VR Glow`) plus `V3` targeted exposure-fix Adjustment Layers over high-exposure clips.

---

## Folder Structure

```text
video-editor/
├── scripts/                    # Shared helper scripts (tracked in Git)
│   ├── bootstrap_machine.py    # One-command setup for WhisperX + Premiere MCP on any PC/Mac
│   ├── inspect_raw.py          # Parallel ffprobe scan (supports external --raw-dir, slow-mo & orientation)
│   ├── analyze_clips.py        # Builds 4x6 batch overview grids, 3x2 contact sheets & clip_index.json
│   ├── analyze_music.py        # Detects track BPM, beat timestamps & primary drop -> beats.json
│   ├── transcribe.py           # Runs cached WhisperX large-v3 word-level transcription
│   └── validate_cuts.py        # Validates edits/<edit>/cuts.json and snaps cuts to whole frames
├── DJI OSMO Action 5 Pro Rec.709 to Color Grading LUTs/  # DJI Rec.709 .cube LUTs (Ju, Lan, Mei, Zhu)
├── inspiration/                # Shared editing modes & taste notes (tracked in Git)
│   ├── style_notes.md          # Personal pacing, creator references & keep/cut preferences
│   ├── vlog_style.md           # Story-first vlog preset (A-roll spine + V2 B-roll cover)
│   └── montage_style.md        # Cinematic montage preset (lively + relaxing patterns, color, music)
├── music/                      # Shared travel soundtrack library (audio binaries gitignored)
│   ├── README.md               # How to organize tracks and run beat detection
│   ├── playlist.md             # Curated & trending TikTok/Reels song shortlist (tracked in Git)
│   ├── lively/                 # Upbeat wanderlust tracks (105–130 BPM, v1/v2 style)
│   └── relaxing/               # Warm nostalgic "Dear Diary" tracks (70–100 BPM, v3/v4 style)
├── projects/                   # Per-trip folders (gitignored — footage stays local/SSD/cloud)
│   └── <trip-name>/            # e.g., abc/ or 2026-06-japan-trip/
│       ├── project.json        # Optional external --raw-dir pointer (zero media duplication)
│       ├── raw/                # Local raw clips (used if project.json raw_dir is not set)
│       ├── analysis/           # Shared AI cache (computed once, reused across edits)
│       │   ├── clip_catalog.json
│       │   ├── batches/        # Day-grouped 4x6 labeled overview grids for large trips
│       │   ├── frames/         # Detailed 3x2 contact sheets for shortlisted clips
│       │   ├── transcripts/    # Cached WhisperX word transcripts (words_*.json)
│       │   └── clip_index.json # AI classification (A-Roll, Hero Moment, Bridge/B-Roll, Skip)
│       ├── edits/              # One subfolder per video cut from this trip
│       │   ├── 01-lively-montage/
│       │   │   ├── brief.md
│       │   │   ├── music/      # Optional edit-specific soundtrack override
│       │   │   ├── beats.json  # Auto-detected BPM, beats & drop from analyze_music.py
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
winget install -e --id Git.Git
winget install -e --id Gyan.FFmpeg
winget install -e --id astral-sh.uv
winget install -e --id OpenJS.NodeJS.LTS
```
*(Restart your terminal / Antigravity after installing so `PATH` refreshes. You do **not** need to install Python manually—`uv` manages Python 3.11 for you.)*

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
# Windows (PowerShell) or macOS — works even without a system Python install
uv run --python 3.11 scripts/bootstrap_machine.py
```

**What `bootstrap_machine.py` automatically sets up for you:**
1. Installs a `uv`-managed **Python 3.11** (avoiding Windows Anaconda DLL conflicts) and creates the reusable shared venv at `~/.cache/video-editor/whisperx-venv` with `whisperx`, `pillow` (4×6 contact grids), and `scipy` (beat detection).
2. Clones `Adobe_Premiere_Pro_MCP` pinned to **`v1.2.3` (commit `12684e3`)** into `vendor/premiere-mcp/` and builds it (`npm install && npm run build`).
3. Installs the **Adobe Premiere Pro CEP panel** (`MCPBridgeCEP`), enables Adobe `PlayerDebugMode`, and runs the OS doctor check.
4. Generates a machine-specific `.mcp.json` and merges the `premiere-pro` MCP server into Antigravity's `~/.gemini/config/mcp_config.json`.

> **Optional flags**:
> - `uv run --python 3.11 scripts/bootstrap_machine.py --skip-premiere` — only set up WhisperX + Python deps (skip Premiere MCP).
> - `uv run --python 3.11 scripts/bootstrap_machine.py --skip-whisperx` — only set up Premiere Pro MCP & CEP panel.
>
> **NVIDIA GPU on Windows**: PyPI installs CPU-only PyTorch by default. If your second machine has an NVIDIA GPU, swap `torch` and `torchaudio` inside `~/.cache/video-editor/whisperx-venv` to the matching `cu128` wheels (same version WhisperX installed). On non-NVIDIA GPUs or macOS, `scripts/transcribe.py` automatically runs in **CPU `int8`** mode.

### 3. Start the Premiere Pro CEP Bridge
- Launch (or quit and reopen) **Adobe Premiere Pro**.
- Create a **new, empty project** inside `projects/<trip-name>/`, save it under a real name, and keep it open.
- Go to **Window > Extensions > MCP Bridge (CEP)**.
- Confirm the Temp Directory is `<OS temp>/premiere-mcp-bridge`, then click **Save Configuration** and **Start Bridge**.

### 4. Restart Antigravity & Start Editing
- Open this cloned folder in Antigravity (or restart Antigravity) and approve the `premiere-pro` MCP connector when prompted.
- Antigravity automatically loads [AGENTS.md](./AGENTS.md), [GEMINI.md](./GEMINI.md), your presets in `inspiration/`, and your DJI `.cube` LUTs. On a new machine, let it save machine-specific GPU/path notes into a local `GEMINI.local.md` (gitignored).

---

## Travel Footage Workflow (Triage → Music → Cut)

1. **Point to Raw Footage (No Copying Needed)**:
   Either drop clips into `projects/<trip-name>/raw/` **or** point directly to an existing drive/folder with `--raw-dir` (run with the shared venv Python so `Pillow` is always available):
   ```powershell
   # Windows
   $env:USERPROFILE\.cache\video-editor\whisperx-venv\Scripts\python.exe scripts/analyze_clips.py --project abc --raw-dir "E:\Gallery Isa\DJI\Trip\ABC"

   # macOS
   ~/.cache/video-editor/whisperx-venv/bin/python scripts/analyze_clips.py --project abc --raw-dir "/Volumes/EditSSD/DJI/Trip/ABC"
   ```
   This saves `raw_dir` to `projects/<trip-name>/project.json`, probes all clips in parallel, and builds day-grouped 4×6 **Batch Overview Grids** (`analysis/batches/`).
2. **AI Classification & Video Pitch**:
   Ask Antigravity to classify the trip. It inspects the batch grids, populates `analysis/clip_index.json` (`A-Roll`, `Hero Moment`, `Bridge / B-Roll`, `Skip / Dud`), and pitches what you can build (lively montage, relaxing diary montage, or story vlog).
3. **Pick & Analyze Music** *(always used for montages)*:
   Choose a track from `music/lively/`, `music/relaxing/`, or [music/playlist.md](./music/playlist.md) (or ask Antigravity to search `"trending cinematic travel songs for tiktok/reels"`), drop the audio file into `music/{lively,relaxing}/` or `edits/<edit>/music/`, and detect BPM + beat drops:
   ```powershell
   # Windows
   $env:USERPROFILE\.cache\video-editor\whisperx-venv\Scripts\python.exe scripts/analyze_music.py --project abc --edit 01-abc-lively-wanderlust --music "music/lively/your-song.mp3"

   # macOS
   ~/.cache/video-editor/whisperx-venv/bin/python scripts/analyze_music.py --project abc --edit 01-abc-lively-wanderlust --music "music/lively/your-song.mp3"
   ```
4. **Transcribe Speech Clips Only** *(needed for vlogs or soundbites; cached forever in `analysis/transcripts/`)*:
   ```powershell
   # Windows — transcribe only clips classified as A-Roll
   $env:USERPROFILE\.cache\video-editor\whisperx-venv\Scripts\python.exe scripts/transcribe.py --project abc --only-aroll

   # macOS
   ~/.cache/video-editor/whisperx-venv/bin/python scripts/transcribe.py --project abc --only-aroll
   ```
5. **Review & Approve the Cut List**:
   The AI inspects 3×2 contact sheets on shortlisted clips (`--files ...`), aligns montage cuts to `beats.json`, writes `edits/<edit-name>/brief.md` and `edits/<edit-name>/cuts.json`, and stops for your approval.
6. **Validate & Frame-Snap Cuts**:
   ```powershell
   # Windows
   $env:USERPROFILE\.cache\video-editor\whisperx-venv\Scripts\python.exe scripts/validate_cuts.py --project abc --edit 01-abc-lively-wanderlust

   # macOS
   ~/.cache/video-editor/whisperx-venv/bin/python scripts/validate_cuts.py --project abc --edit 01-abc-lively-wanderlust
   ```
7. **Assemble in Premiere Pro**:
   The AI imports your chosen clips and soundtrack into organized bins, creates a footage-matched sequence, places every clip as a real trimmable cut on `V1`/`A1` with per-clip loudness-balanced camera audio and the music track on `A2`, verifies clip counts and zero gaps frame-for-frame, and saves the project.
8. **Color Grade, LUT Selection & Label-Based Polish**:
   - Color-label clips directly on your Premiere timeline for fast revision passes (e.g., **Rose** = swap clip, **Yellow** = high exposure) and save the project so Antigravity reads your exact timeline labels.
   - Before grading, create one native Adjustment Layer in Premiere (`File > New > Adjustment Layer`), and choose your preferred LUT from `DJI OSMO Action 5 Pro Rec.709 to Color Grading LUTs/` (`Ju`, `Lan`, `Mei`, `Zhu`) when prompted.
   - Antigravity places a non-destructive `V2` Adjustment Layer (`Lumetri Color` warm sunlit recipe + `VR Glow` highlight bloom) and individual `V3` exposure-fix Adjustment Layers over any Yellow/overexposed clips, visually verifies exported frames, and saves the project.

---

## Using Across Multiple Machines

GitHub syncs the **code, scripts, DJI `.cube` LUTs, and style presets** — never raw footage, audio binaries (`.mp3`/`.wav`), reference `.mp4` videos, `GEMINI.local.md`, or machine-local installs. To edit seamlessly across multiple machines:

1. **Code, LUTs & Style Notes (`GitHub`)**: Pull this repo on Machine B and run `uv run --python 3.11 scripts/bootstrap_machine.py` once (or ask Antigravity in the cloned folder to follow this `README.md`).
2. **Projects, Raw Footage & Music (`External NVMe SSD` or `Private Cloud Sync`)**:
   - Store your `projects/` folder on a fast external SSD (recommended for large travel footage) or private sync folder (Google Drive, OneDrive, Syncthing, or NAS).
   - Drop any chosen soundtrack audio files into `music/{lively,relaxing}/` or `projects/<trip>/edits/<edit>/music/` on Machine B (only `music/playlist.md` is synced in Git).
   - Point every script to that shared projects folder via `--projects-dir` or the `VIDEO_EDITOR_PROJECTS_DIR` environment variable:
     ```powershell
     # Example (Windows PowerShell)
     $env:VIDEO_EDITOR_PROJECTS_DIR = "E:\VideoProjects"
     $env:USERPROFILE\.cache\video-editor\whisperx-venv\Scripts\python.exe scripts/analyze_clips.py --project 2026-06-japan-trip
     ```
     ```bash
     # Example (macOS / Linux)
     export VIDEO_EDITOR_PROJECTS_DIR="/Volumes/EditSSD/VideoProjects"
     ~/.cache/video-editor/whisperx-venv/bin/python scripts/analyze_clips.py --project 2026-06-japan-trip
     ```

---

## Troubleshooting & Notes

- **Windows + Anaconda**: `bootstrap_machine.py` explicitly installs a `uv`-managed Python 3.11 (`--python-preference only-managed`) because older Anaconda `msvcp140.dll` runtimes can crash `onnxruntime` on import (`0xC0000005`).
- **Premiere CEP Panel Missing**: Adobe only scans CEP extensions and `PlayerDebugMode` at launch — quit Premiere completely and reopen it.
- **Premiere Native Adjustment Layers**: Premiere's ExtendScript API cannot create a native Adjustment Layer programmatically (the MCP `add_adjustment_layer` tool inserts a transparent PNG that does not grade tracks below). Create one real Adjustment Layer per project via `File > New > Adjustment Layer`, and Antigravity reuses it across `V2`/`V3` with real `Lumetri Color` and `VR Glow` effects.
- **Timeline Labels**: Per-instance timeline clip color labels (Rose, Yellow, etc.) are read from the saved `.prproj` XML, so press `Ctrl+S` / `Cmd+S` in Premiere before asking Antigravity to inspect your labeled cuts.

---

## Maintenance Rule

Per [AGENTS.md](./AGENTS.md), **update this `README.md` before every `git push`** whenever scripts, folder layout, or setup steps change.
