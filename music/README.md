# Music Library (`music/`)

Shared travel soundtrack library across all trips. **Audio files (`*.mp3`, `*.wav`, `*.m4a`, etc.) are gitignored** so copyrighted tracks stay local (or on your SSD/cloud sync), while `playlist.md` is tracked in Git so your song shortlist syncs across machines.

## Folder Organization
- `music/lively/` — Upbeat, playful wanderlust tracks (`105–130 BPM`, `v1`/`v2` style: indie-pop, retro soul, stompy indie-folk).
- `music/relaxing/` — Warm, nostalgic "Dear Diary" tracks (`70–100 BPM`, `v3`/`v4` style: acoustic folk, dreamy indie, cinematic builds).
- `projects/<trip>/edits/<edit>/music/` — Optional edit-specific track override (takes priority over the shared `music/` folder).

## How to Use in an Edit
1. Drop your chosen `.mp3`/`.wav`/`.m4a` into `music/lively/`, `music/relaxing/`, or `projects/<trip>/edits/<edit>/music/`.
2. Run the beat & energy-drop analyzer (uses your shared WhisperX venv which already has `numpy` + `scipy`):
   ```powershell
   # Windows
   $env:USERPROFILE\.cache\video-editor\whisperx-venv\Scripts\python.exe scripts/analyze_music.py --project abc --edit 01-abc-lively-wanderlust --music "music/lively/your-song.mp3"

   # macOS
   ~/.cache/video-editor/whisperx-venv/bin/python scripts/analyze_music.py --project abc --edit 01-abc-lively-wanderlust --music "music/lively/your-song.mp3"
   ```
3. This writes `projects/<trip>/edits/<edit>/beats.json` (BPM, exact beat timestamps, and biggest energy drop timestamp) so Antigravity can snap montage cuts to the rhythm and place the track onto **Audio Track 2 (`A2`)** in Premiere Pro while keeping original camera audio alive on **`A1`**.
