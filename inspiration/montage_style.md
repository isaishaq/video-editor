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
5. **Warm Nostalgic Film Color Recipe (Approved Benchmark for DJI Osmo Action 5 Pro Footage)**:
   - **Step 0 — LUT Reminder (Always Ask First!)**: Before dialing Lumetri sliders on an Adjustment Layer, **always remind the user to choose which LUT to apply** from `DJI OSMO Action 5 Pro Rec.709 to Color Grading LUTs/` (`Ju.cube`, `Lan.cube`, `Mei.cube`, `Zhu.cube`) — or confirm if they prefer no LUT.
   - **`V2` Overall Warm Sunlit Grade** *(native Premiere Adjustment Layer spanning the full sequence)*:
     - **Lumetri Color (Proven Baseline)**: `Temperature +11`, `Tint +2`, `Contrast +12`, `Highlights -14`, `Shadows +15`, `Whites +14`, `Blacks +5`, `Faded Film +6`, `Sharpen +8`, `Vibrance +14`, `Creative Saturation 104`, soft `Vignette (-0.5 / Feather 70)`.
     - **VR Glow (Sunlight Halation/Bloom)**: `Luma Threshold 0.84`, `Glow Radius 45`, `Glow Brightness 0.32`, `Glow Saturation 1.15` — softly illuminates sunbeams, bright clouds, and golden window light without washing out shadows.
   - **`V3` Targeted Exposure Recovery** *(individual native Adjustment Layers over overexposed / Yellow-labeled clips such as snow peaks, bright skies, or blown-out windows)*:
     - **Lumetri Color**: `Exposure -0.45 to -0.55`, `Highlights -24 to -34`, `Whites -10 to -14`, `Shadows +14 to +18`, `Contrast +4 to +8` — protects highlight texture while keeping upbeat foreground midtones bright and lively (avoid going past `-0.70 EV` on cheerful edits).
   - **HSL / Curves (Optional Polish)**: Shift sky blues subtly toward cyan-teal; warm greens slightly toward olive/emerald; keep skin tones golden-warm.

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
- **Non-Destructive Track Stack**:
  - `V1` / `A1`: Trimmable picture cuts with per-clip loudness-balanced live camera audio.
  - `V2`: Native Adjustment Layer (`ADJ - Overall Warm Film Grade`) with chosen DJI LUT + Lumetri Color + VR Glow.
  - `V3`: Individual native Adjustment Layers (`ADJ - Exp Fix <clip>`) over high-exposure / Yellow-labeled clips.
  - `A2`: Music track (typically `-6 dB` for lively edits, adjusted so `A1` laughter and ambient peaks shine through).
  - `A3` *(optional)*: Calm "Dear Diary" voiceover.
- **Label-Based Revision Workflow**: When reviewing in Premiere Pro, color-label clips directly on the timeline (e.g., **Rose** = swap clip, **Yellow** = high exposure needing a `V3` Adjustment Layer) and save the project so Antigravity can read exact timeline labels from the `.prproj` XML.
