# Montage Style Preset (Moments, Energy & Excitement)

Use this guide when `edits/<edit-name>/brief.md` sets `mode: montage`.

## Core Editing Philosophy
- **Visuals & momentum first**: Skip long talking explanations. Build around `Hero Moment (Montage Gold)` and dynamic `Bridge / B-Roll` shots that spark excitement and make the viewer feel the trip.
- **Peak moments only**: Trim each clip down to its single best **1.0s–2.5s** window (strongest motion, reveal, smile, food sizzle, landscape sweep, or action peak) rather than laying whole clips.
- **Story arc for excitement**:
  1. **Hook (0–5s)**: Open with your absolute strongest 2–3 visual shots (fast 0.8s–1.5s cuts) to grab attention immediately.
  2. **Journey / Arrival**: Quick travel/movement transitions (plane, road, walking, stepping out) building anticipation.
  3. **Escalating Highlights**: Alternate wide scenic vistas with close-up details (food, textures, people/reactions, movement) so every cut feels fresh.
  4. **Climax**: Peak thrill/beauty moments — leverage `is_slowmo_candidate` (60/120fps) clips here for dramatic slow-motion impact.
  5. **Breather / Outro**: End on one lingering 3s–4s golden-hour, sunset, or peaceful closing frame so the video lands emotionally.
- **Audio**: Keep crisp natural ambient audio peeks (waves, city buzz, laughter, cheers) where they add energy, leaving room for a music track in Premiere.

## Premiere Pro Sequence Conventions
- Organize imported clips into bins: `01_Hero-Moments`, `02_Bridge-B-Roll`, `03_A-Roll-Soundbites`, `99_Skip`.
- Flag high-FPS slow-mo shots in `cuts.json` (`"speed": 0.5` or `"note": "60fps slow-mo candidate"`) so speed ramps are easy to refine in Premiere.
- Every cut must be a real, trimmable clip on the timeline (never flattened).
