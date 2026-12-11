# Montage Style Preset (Cinematic, Lively & Relaxing Travel Films)

Distilled from your reference videos (`inspiration/montage/v1.mp4`–`v4.mp4`). Use this guide whenever `edits/<edit-name>/brief.md` sets `mode: montage`.

## The Shared Creative Formula ("Makes You Want to Travel the World")

1. **Macro ↔ Micro Breathing (Scale + Intimacy)**:
   - Never stack pure landscape shots back-to-back. Pair monumental wide vistas (peaks, bridges, valleys, golden sunbeams) with tactile, unscripted human micro-moments (coffee pouring, street fruit juicing, camera in hands by a stream, pack mules, laughing friends, goofy poses, milestone signs).
2. **Symmetrical Bookends**:
   - Open and close on matching visual calm (e.g., traveler seen from behind facing peaks at the start → lingering silhouette or walking-away exhale at the end, 3.5s–6s hold).
3. **Original Audio Overlapping With Music (Crucial!)**:
   - Always keep camera audio (`A1`) live and linked on every cut so real-world textures (airplane takeoff roar, street chatter, latte/cafe sounds, rushing waterfalls/streams, footsteps on bridges, genuine group laughter) poke through an upbeat or acoustic music bed on `A2` (and optional calm diary voiceover on `A3`).
4. **Two Core Pacing Archetypes**:
   - **Archetype 1 — Lively Wanderlust (`v1` + `v2` style, ~45–60s)**:
     - 23.976 fps, median **1.0s–1.6s** cuts.
     - Tactile ambient-audio intro (first ~6–8s) → snappy **0.5s–0.7s** friend/milestone burst into the beat drop → rhythmic **1.0s–1.8s** adventure build → epic summit climax → **3.5s–4.5s** peaceful bookend exhale.
   - **Archetype 2 — "Dear Diary" Slow-Burn Journey (`v3` + `v4` style, ~60–75s)**:
     - 23.976 fps, median **2.0s–3.0s** breathing cuts (never frantic!).
     - Quiet reflective cold open (`4s–6s` dusk/departure hold) → warm human "little moments in between" (coffee, candlelight, trail camaraderie) → golden sunlight & nature opening up → serene alpine peak climax & lingering `4s–5s` outro.
5. **Warm Nostalgic Film Color Recipe (Lumetri Color Starting Point for DJI Footage)**:
   - **Basic Correction**: Slight warmth (`Temp +6 to +12`), gentle contrast (`+10 to +15`), pull highlights slightly (`-15 to -25`) to protect clouds/snow, lift shadows (`+10 to +20`) for soft filmic depth.
   - **Creative**: Slight faded film (`+5 to +10`) and subtle vibrance (`+8 to +12`) without oversaturating greens.
   - **HSL / Curves**: Shift sky blues subtly toward cyan-teal; warm up greens slightly toward rich olive/emerald; keep skin tones golden-warm; add a gentle S-curve with softly lifted black point.
   - **Optional**: Add subtle glow/halation on golden-hour sun-flare clips (`#381`, `#382`, `#389`).

## Music Requirement (Always Included on Montages)

Every `mode: montage` edit **must include a music track** on **Audio Track 2 (`A2`)** overlapping live camera audio on **`A1`**:

1. **Choose or Discover the Track**:
   - Check `projects/<trip>/edits/<edit>/music/` (edit-specific override) or the shared library `music/lively/` / `music/relaxing/` + [music/playlist.md](../music/playlist.md).
   - If the user has not chosen a song yet, **ask them to pick or run a live web search** for `"trending cinematic travel songs for tiktok/reels"` matching the edit's vibe (`lively` vs. `relaxing`), and pitch 3–5 tailored song options.
2. **Analyze Beats Before Cutting**:
   - Once the user drops the audio file into `music/{lively,relaxing}/` or `edits/<edit>/music/`, run `scripts/analyze_music.py --project <trip> --edit <edit> --music <path>` to generate `edits/<edit>/beats.json` (BPM, beat timestamps, and primary drop).
   - Align the key visual reveal / drop burst to `primary_drop_sec` and cut on beat/bar boundaries from `beats.json`.
3. **Premiere Pro Audio Layering**:
   - **`A1`**: Keep original camera audio live and linked on every clip (`-14` to `-20 dB` bed, raised to `-6` to `-10 dB` on laughs, streams, engines, footsteps, and ambient highlights).
   - **`A2`**: Place the chosen music track starting at `0s` (or trimmed so the intro hook hits cleanly within the first 2–8s).
   - **`A3`** *(optional)*: Calm "Dear Diary" voiceover for `v3`/`v4`-style relaxing edits.

## Premiere Pro Sequence Conventions
- Organize imported clips into clean bins (e.g., `01_Hero-Moments`, `02_Bridge-Texture`, `03_SlowMo-60fps`, `04_Music`).
- Match sequence resolution (`3840×2160` 16:9) and frame rate (`23.976 fps`) to primary footage.
- Every cut must be a real, frame-snapped, trimmable clip with `A1` linked audio intact (never flattened).
