# AI Video Editor (Starter Workspace)

An AI-assisted starter workflow for turning raw travel footage and vlogs into clean, frame-accurate, trimmable rough cuts directly on an **Adobe Premiere Pro** timeline (with full support for multi-project organization and cross-machine setup).

## Features

- **Shared Engine, Isolated Projects**: Keep scripts, style notes, and connectors shared across all videos while each travel video or vlog lives in its own isolated `projects/<project-name>/` folder.
- **Interactive Clip Triage**: Scans raw footage (`ffprobe`) for duration, resolution, vertical/horizontal orientation, FPS, and audio before transcribing so you choose which clips make the cut.
- **Cached Word-Level Transcription**: Uses a single reusable WhisperX (`large-v3`) environment with word-level alignment and caches transcripts so the same clip is never transcribed twice.
- **Approval-First Rough Cuts**: Proposes `cuts.json` (removing dead air, filler, false starts, and repeated takes while preserving your speaking style) and waits for your approval before touching the timeline.
- **Live Premiere Pro Assembly**: Connects to Adobe Premiere Pro via `Adobe_Premiere_Pro_MCP` (`v1.2.3`) and lays real, frame-snapped, trimmable edit points onto a footage-matched sequence.

---

## Folder Structure

```text
video-editor/
├── scripts/                    # Shared helper scripts (tracked in Git)
│   ├── bootstrap_machine.py    # One-command setup for WhisperX + Premiere MCP on any PC/Mac
│   ├── inspect_raw.py          # Scans raw/ footage and builds clip_catalog.json
│   ├── transcribe.py           # Runs cached WhisperX large-v3 word-level transcription
│   └── validate_cuts.py        # Validates cuts.json and snaps timestamps to whole frames
├── inspiration/                # Shared pacing & editing style references (tracked in Git)
│   └── style_notes.md
├── projects/                   # Per-video folders (gitignored — footage stays local/SSD/cloud)
│   └── <project-name>/
│       ├── raw/                # Raw camera / phone footage
│       ├── transcript/         # clip_catalog.json, words*.json, cuts.json, cuts_snapped.json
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
- Create a **new, empty project**, save it to disk under a real name, and keep it open.
- Go to **Window > Extensions > MCP Bridge (CEP)**.
- Confirm the Temp Directory is `<OS temp>/premiere-mcp-bridge`, then click **Save Configuration** and **Start Bridge**.

### 4. Restart Antigravity
- Restart Antigravity in this folder and approve the `premiere-pro` MCP connector when prompted.

---

## Editing Workflow

1. **Add Footage**: Create a project folder (e.g., `projects/tokyo-vlog/raw/`) and drop in your raw clips.
2. **Inspect & Select Clips**:
   ```bash
   python scripts/inspect_raw.py --project tokyo-vlog
   ```
   Review the clip table and tell the AI editor which clips to include and in what order.
3. **Transcribe Selected Clips** (uses the shared WhisperX venv; cached automatically):
   ```powershell
   # Windows
   $env:USERPROFILE\.cache\video-editor\whisperx-venv\Scripts\python.exe scripts/transcribe.py --project tokyo-vlog --files clip1.mp4 clip2.mp4

   # macOS
   ~/.cache/video-editor/whisperx-venv/bin/python scripts/transcribe.py --project tokyo-vlog --files clip1.mp4 clip2.mp4
   ```
4. **Review & Approve the Cut List**:
   The AI reads the transcripts + `inspiration/style_notes.md`, generates `projects/<project>/transcript/cuts.json`, and waits for your approval.
5. **Validate & Frame-Snap Cuts**:
   ```bash
   python scripts/validate_cuts.py --project tokyo-vlog
   ```
6. **Assemble in Premiere Pro**:
   The AI imports your selected clips, creates a sequence matching your footage's resolution, orientation, and FPS, places each kept segment as a real trimmable clip, verifies clip counts/durations frame-for-frame, and saves the project.

---

## Using Across Multiple Machines

GitHub only syncs the **code and workflow** — never raw footage or machine-local installs. To edit seamlessly across multiple machines:

1. **Code & Style Notes (`GitHub`)**: Pull this repo on Machine B and run `python scripts/bootstrap_machine.py` once.
2. **Projects & Raw Footage (`External NVMe SSD` or `Private Cloud Sync`)**:
   - Store your `projects/` folder on a fast external SSD (recommended for large travel footage) or private sync folder (Google Drive, OneDrive, Syncthing, or NAS).
   - Point every script to that shared projects folder via `--projects-dir` or the `VIDEO_EDITOR_PROJECTS_DIR` environment variable:
     ```powershell
     # Example (Windows PowerShell)
     $env:VIDEO_EDITOR_PROJECTS_DIR = "E:\VideoProjects"
     python scripts/inspect_raw.py --project tokyo-vlog
     ```
     ```bash
     # Example (macOS / Linux)
     export VIDEO_EDITOR_PROJECTS_DIR="/Volumes/EditSSD/VideoProjects"
     python3 scripts/inspect_raw.py --project tokyo-vlog
     ```

---

## Troubleshooting & Notes

- **Windows + Anaconda**: `bootstrap_machine.py` explicitly installs a `uv`-managed Python 3.11 (`--python-preference only-managed`) because older Anaconda `msvcp140.dll` runtimes can crash `onnxruntime` on import (`0xC0000005`).
- **Premiere CEP Panel Missing**: Adobe only scans CEP extensions and `PlayerDebugMode` at launch — quit Premiere completely and reopen it.
- **Starter Scope**: This starter creates an approved, trimmable rough cut based on word timestamps plus fixed padding. It does not perform waveform-verified cuts, audio mixing/polish, color grading, captions/graphics, SFX, music, or final platform exports.

---

## Maintenance Rule

Per [AGENTS.md](./AGENTS.md), **update this `README.md` before every `git push`** whenever scripts, folder layout, or setup steps change.
