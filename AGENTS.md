# Workspace Agent Rules

1. **Always update `README.md` before every `git push`**:
   - Whenever scripts, folder conventions, setup steps, or supported editing workflows change, update `README.md` so it stays accurate and clear before committing and pushing.
2. **Never commit secrets, machine-specific paths, or raw media**:
   - Keep `.mcp.json`, `CLAUDE.local.md`, `vendor/`, and `projects/*` out of Git (they are gitignored).
   - Keep `CLAUDE.md` portable across machines; put machine-specific hardware or path notes in `CLAUDE.local.md`.
3. **Editing Workflow Conventions**:
   - Always inspect raw clips first (`scripts/inspect_raw.py`) and ask the user which clips to include before transcribing or cutting.
   - Cache WhisperX transcripts per clip in `projects/<project>/transcript/` and never transcribe the same clip twice.
   - Present `cuts.json` and wait for explicit user approval before assembling any timeline.
   - Match timeline resolution, orientation, and frame rate to the footage via `ffprobe`, snap cuts to whole frames, and place real trimmable clips (never flatten onto an app timeline).
