#!/usr/bin/env python3
"""Parallel visual + audio analyzer for trip triage (scales from 1 clip to 500+ clips).

Default mode (fast triage for any trip size):
  - Probes all clips in parallel (supports external --raw-dir saved in project.json).
  - Extracts 1 crisp mid-clip thumbnail per clip (40% duration) + fast audio loudness scan (-t 20).
  - Packs thumbnails chronologically by day into 4x6 (24-clip) labeled Batch Overview Grids
    under projects/<project>/analysis/batches/ so AI can visually inspect hundreds of clips quickly.
  - Initializes/syncs projects/<project>/analysis/clip_index.json.

Detailed mode (--detailed or --files):
  - Generates 6-frame 3x2 contact sheets under projects/<project>/analysis/frames/ for close-up cut timing.
"""

import argparse
import concurrent.futures
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

os.environ["PYTHONUTF8"] = "1"
os.environ["HF_HUB_DISABLE_SYMLINKS"] = "1"

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inspect_raw import scan_project  # noqa: E402

SAMPLE_FRACTIONS = [0.08, 0.25, 0.42, 0.58, 0.75, 0.92]


def safe_stem(rel_file: str) -> str:
    p = Path(rel_file)
    joined = str(p.with_suffix("")).replace("/", "__").replace("\\", "__")
    return re.sub(r"[^A-Za-z0-9._-]+", "_", joined)


def extract_mid_thumb(video_path: Path, duration: float, out_jpg: Path) -> None:
    ts = round(max(0.0, min(duration - 0.1, duration * 0.42)), 2) if duration > 0.4 else 0.0
    cmd = [
        "ffmpeg", "-y", "-v", "error",
        "-noaccurate_seek",
        "-ss", f"{ts:.3f}",
        "-i", str(video_path),
        "-frames:v", "1",
        "-vf", "scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2:black",
        "-q:v", "5",
        str(out_jpg),
    ]
    subprocess.run(cmd, check=True)
    if not out_jpg.exists():
        fallback = [
            "ffmpeg", "-y", "-v", "error", "-i", str(video_path),
            "-frames:v", "1",
            "-vf", "scale=320:180:force_original_aspect_ratio=decrease,pad=320:180:(ow-iw)/2:(oh-ih)/2:black",
            "-q:v", "5", str(out_jpg),
        ]
        subprocess.run(fallback, check=True)


def build_contact_sheet(video_path: Path, duration: float, out_jpg: Path) -> list[float]:
    timestamps = [round(max(0.0, min(duration - 0.05, duration * f)), 2) for f in SAMPLE_FRACTIONS]
    if duration <= 0.3:
        timestamps = [0.0] * len(SAMPLE_FRACTIONS)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        for idx, ts in enumerate(timestamps, 1):
            frame_out = tmp / f"f{idx:02d}.jpg"
            cmd = [
                "ffmpeg", "-y", "-v", "error",
                "-noaccurate_seek",
                "-ss", f"{ts:.3f}",
                "-i", str(video_path),
                "-frames:v", "1",
                "-vf", "scale=480:-2",
                "-q:v", "4",
                str(frame_out),
            ]
            subprocess.run(cmd, check=True)
            if not frame_out.exists():
                fallback = [
                    "ffmpeg", "-y", "-v", "error", "-i", str(video_path),
                    "-frames:v", "1", "-vf", "scale=480:-2", "-q:v", "4", str(frame_out),
                ]
                subprocess.run(fallback, check=True)

        tile_cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(tmp / "f%02d.jpg"),
            "-vf", "tile=3x2:padding=8:margin=8:color=black",
            "-frames:v", "1",
            "-q:v", "3",
            str(out_jpg),
        ]
        subprocess.run(tile_cmd, check=True)

    return timestamps


def measure_audio_volume(video_path: Path, max_sec: int = 5) -> tuple[float | None, float | None]:
    cmd = [
        "ffmpeg", "-v", "info",
        "-t", str(max_sec),
        "-i", str(video_path),
        "-vn",
        "-af", "volumedetect",
        "-f", "null",
        "NUL" if os.name == "nt" else "/dev/null",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    stderr = res.stderr or ""
    mean_m = re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", stderr)
    max_m = re.search(r"max_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", stderr)
    mean_db = float(mean_m.group(1)) if mean_m else None
    max_db = float(max_m.group(1)) if max_m else None
    return mean_db, max_db


def process_clip(
    c: dict,
    thumbs_dir: Path,
    frames_dir: Path,
    detailed: bool,
    force: bool,
    skip_audio: bool,
) -> dict:
    vpath = Path(c["path"])
    stem = safe_stem(c["file"])

    thumb_path = thumbs_dir / f"{c['clip_id']:03d}_{stem}.jpg"
    if force or not thumb_path.exists():
        extract_mid_thumb(vpath, float(c["duration_sec"]), thumb_path)
    c["thumb"] = str(thumb_path.resolve())

    if detailed:
        sheet_path = frames_dir / f"{stem}_sheet.jpg"
        if force or not sheet_path.exists() or not c.get("sample_timestamps_sec"):
            ts_list = build_contact_sheet(vpath, float(c["duration_sec"]), sheet_path)
            c["contact_sheet"] = str(sheet_path.resolve())
            c["sample_timestamps_sec"] = ts_list
        else:
            c["contact_sheet"] = str(sheet_path.resolve())

    if not skip_audio and c["has_audio"] and (force or c.get("mean_volume_db") is None):
        mean_db, max_db = measure_audio_volume(vpath)
        c["mean_volume_db"] = mean_db
        c["max_volume_db"] = max_db

    return c


def build_batch_grids(catalog: list[dict], batches_dir: Path, cols: int = 4, rows: int = 6) -> list[dict]:
    from PIL import Image, ImageDraw, ImageFont

    batches_dir.mkdir(parents=True, exist_ok=True)
    # Remove stale grids before rebuilding
    for old in batches_dir.glob("batch_*.jpg"):
        old.unlink()

    tile_w, tile_h = 320, 180
    label_h = 26
    pad = 6
    per_grid = cols * rows

    by_day: dict[str, list[dict]] = defaultdict(list)
    for c in catalog:
        by_day[c.get("day", "unknown")].append(c)

    try:
        font = ImageFont.truetype("arial.ttf", 14)
    except Exception:
        font = ImageFont.load_default()

    manifest = []
    batch_num = 0
    for day in sorted(by_day.keys()):
        day_clips = by_day[day]
        for start in range(0, len(day_clips), per_grid):
            chunk = day_clips[start : start + per_grid]
            batch_num += 1
            actual_rows = (len(chunk) + cols - 1) // cols
            canvas_w = cols * tile_w + (cols + 1) * pad
            canvas_h = actual_rows * (tile_h + label_h) + (actual_rows + 1) * pad + 28
            canvas = Image.new("RGB", (canvas_w, canvas_h), (18, 18, 22))
            draw = ImageDraw.Draw(canvas)

            first_id = chunk[0]["clip_id"]
            last_id = chunk[-1]["clip_id"]
            header = f"Batch {batch_num:02d} | Day {day} | Clips #{first_id:03d}-#{last_id:03d} ({len(chunk)} clips)"
            draw.text((pad, 6), header, fill=(245, 220, 120), font=font)

            for i, c in enumerate(chunk):
                r, col = divmod(i, cols)
                x = pad + col * (tile_w + pad)
                y = 28 + pad + r * (tile_h + label_h + pad)

                # Label bar above thumbnail
                draw.rectangle([x, y, x + tile_w, y + label_h], fill=(35, 38, 46))
                orient = "V" if c["orientation"] == "vertical" else "H"
                slomo = " SLO" if c.get("is_slowmo_candidate") else ""
                vol = (
                    f"{c['mean_volume_db']:.0f}dB"
                    if c.get("mean_volume_db") is not None
                    else ("A" if c.get("has_audio") else "noA")
                )
                label = f"#{c['clip_id']:03d} | {c['duration_sec']:.1f}s | {orient} {c['fps']:.0f}f{slomo} | {vol}"
                draw.text((x + 6, y + 5), label, fill=(240, 240, 245), font=font)

                thumb = c.get("thumb")
                if thumb and Path(thumb).exists():
                    with Image.open(thumb) as im:
                        canvas.paste(im.convert("RGB"), (x, y + label_h))

            out_name = f"batch_{batch_num:02d}_{day}_{first_id:03d}-{last_id:03d}.jpg"
            out_path = batches_dir / out_name
            canvas.save(out_path, "JPEG", quality=84)
            manifest.append({
                "batch": batch_num,
                "day": day,
                "clip_ids": [c["clip_id"] for c in chunk],
                "file": str(out_path.resolve()),
                "count": len(chunk),
            })

    (batches_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def sync_clip_index(analysis_dir: Path, project_name: str, raw_dir: Path, catalog: list[dict]) -> Path:
    index_path = analysis_dir / "clip_index.json"
    existing_map: dict[str, dict] = {}
    if index_path.exists():
        try:
            old = json.loads(index_path.read_text(encoding="utf-8"))
            existing_map = {c["file"]: c for c in old.get("clips", []) if "file" in c}
        except json.JSONDecodeError:
            pass

    items = []
    for c in catalog:
        prev = existing_map.get(c["file"])
        if prev:
            prev["clip_id"] = c["clip_id"]
            prev["day"] = c.get("day", "")
            prev["thumb"] = c.get("thumb")
            if c.get("contact_sheet"):
                prev["contact_sheet"] = c["contact_sheet"]
                prev["sample_timestamps_sec"] = c.get("sample_timestamps_sec")
            if c.get("mean_volume_db") is not None:
                prev["mean_volume_db"] = c["mean_volume_db"]
            items.append(prev)
        else:
            items.append({
                "clip_id": c["clip_id"],
                "day": c.get("day", ""),
                "file": c["file"],
                "duration_sec": c["duration_sec"],
                "orientation": c["orientation"],
                "fps": c["fps"],
                "is_slowmo_candidate": c["is_slowmo_candidate"],
                "mean_volume_db": c.get("mean_volume_db"),
                "thumb": c.get("thumb"),
                "contact_sheet": c.get("contact_sheet"),
                "sample_timestamps_sec": c.get("sample_timestamps_sec"),
                "category": "unclassified",
                "summary": "",
                "best_moments": [],
                "tags": [],
                "recommended_for": [],
            })

    payload = {
        "project": project_name,
        "raw_dir": str(raw_dir),
        "categories_legend": [
            "A-Roll (Vlog / Story)",
            "Hero Moment (Montage Gold)",
            "Bridge / B-Roll",
            "Skip / Dud",
        ],
        "clips": items,
    }
    index_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return index_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze trip footage in parallel and build visual batch grids.")
    parser.add_argument("--project", default="first-vlog", help="Trip/project folder name under projects/")
    parser.add_argument("--raw-dir", default=None, help="Optional external raw footage path (saved in project.json)")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent), help="Workspace root")
    parser.add_argument(
        "--projects-dir",
        default=os.environ.get("VIDEO_EDITOR_PROJECTS_DIR"),
        help="Optional custom projects directory (e.g. external SSD or synced folder)",
    )
    parser.add_argument("--files", nargs="*", help="Only generate detailed 3x2 contact sheets for these specific files")
    parser.add_argument("--detailed", action="store_true", help="Also generate 3x2 contact sheets for every clip")
    parser.add_argument("--skip-audio", action="store_true", help="Skip audio loudness detection for extra speed")
    parser.add_argument("--with-audio", action="store_true", help="Force audio loudness scan even for large (>50 clip) trips")
    parser.add_argument("--workers", type=int, default=4, help="Parallel worker count (default: 4, gentle on external HDDs)")
    parser.add_argument("--force", action="store_true", help="Regenerate existing thumbnails/sheets/audio stats")
    args = parser.parse_args()

    projects_base = Path(args.projects_dir) if args.projects_dir else Path(args.root) / "projects"
    proj_dir = projects_base / args.project
    analysis_dir = proj_dir / "analysis"
    thumbs_dir = analysis_dir / "thumbs"
    frames_dir = analysis_dir / "frames"
    batches_dir = analysis_dir / "batches"
    thumbs_dir.mkdir(parents=True, exist_ok=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    print(f"Scanning metadata for project '{args.project}'...", flush=True)
    catalog, raw_dir = scan_project(proj_dir, args.project, args.raw_dir, workers=args.workers)
    if not catalog:
        print(f"No video files found in {raw_dir}")
        return 0

    targets = catalog
    detailed_mode = args.detailed or len(catalog) <= 12
    if args.files:
        wanted = set(args.files)
        targets = [c for c in catalog if c["file"] in wanted or c["name"] in wanted]
        detailed_mode = True

    skip_audio = args.skip_audio or (len(targets) > 50 and not args.with_audio)
    print(f"Processing {len(targets)} clips with {args.workers} workers (detailed={detailed_mode}, audio={not skip_audio})...", flush=True)
    done = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = [
            ex.submit(process_clip, c, thumbs_dir, frames_dir, detailed_mode, args.force, skip_audio)
            for c in targets
        ]
        for f in concurrent.futures.as_completed(futs):
            f.result()
            done += 1
            if done % 25 == 0 or done == len(targets):
                print(f"  Progress: {done}/{len(targets)} clips", flush=True)

    catalog_path = analysis_dir / "clip_catalog.json"
    catalog_path.write_text(
        json.dumps({"project": args.project, "raw_dir": str(raw_dir), "clip_count": len(catalog), "clips": catalog}, indent=2),
        encoding="utf-8",
    )
    index_path = sync_clip_index(analysis_dir, args.project, raw_dir, catalog)

    manifest = []
    if not args.files:
        try:
            manifest = build_batch_grids(catalog, batches_dir)
            print(f"Built {len(manifest)} labeled 4x6 batch overview grids in {batches_dir}", flush=True)
        except ImportError:
            print("Pillow not installed in this Python; skipping labeled batch grids (run with whisperx-venv Python to build grids).", file=sys.stderr)

    print(f"\nDone! Analyzed {len(catalog)} clips from {raw_dir}")
    print(f"  Catalog:    {catalog_path}")
    print(f"  Clip Index: {index_path}")
    if manifest:
        print(f"  Batch Dir:  {batches_dir} ({len(manifest)} grids)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
