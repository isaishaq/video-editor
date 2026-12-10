# Vlog Style Preset (Story & Personality First)

Use this guide when `edits/<edit-name>/brief.md` sets `mode: vlog`.

## Core Editing Philosophy
- **Spine first (V1 / A1)**: Build the story chronologically from classified `A-Roll (Vlog / Story)` clips using cached WhisperX transcripts.
- **Keep your voice**: Cut dead air, filler words, false starts, and botched retakes (keeping the strongest complete take, usually the last), while preserving natural humor, reactions, and pacing.
- **Word padding**: Leave ~0.08 s before the first word and ~0.12 s after the last word without intruding into cut words; split the gap if adjacent kept segments are closer so clips never overlap.
- **Visual cover (V2 B-Roll)**: Layer matching `Hero Moment` and `Bridge / B-Roll` clips on V2 over jump cuts and location mentions (keeping A-roll dialogue running cleanly underneath).
- **Scene transitions**: Use 1.5s–3.0s `Bridge / B-Roll` establishing shots (planes, trains, walking into a new spot, ambient sound) between locations or days.

## Premiere Pro Sequence Conventions
- Organize imported clips into bins: `01_A-Roll`, `02_Hero-B-Roll`, `03_Bridge-B-Roll`, `99_Skip`.
- Match sequence resolution, orientation, and FPS to the primary A-roll footage.
- Every cut must be a real, trimmable clip on the timeline (never flattened).
