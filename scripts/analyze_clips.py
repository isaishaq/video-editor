#!/usr/bin/env python3
"""Generate cached visual contact sheets (3x2 frames) and audio loudness stats for trip triage.

Outputs under projects/<project>/analysis/:
  - clip_catalog.json     (updated with contact_sheet, sample_timestamps_sec, volume stats)
  - frames/<stem>_sheet.jpg
  - clip_index.json       (initialized with unclassified slots for AI visual classification)
"""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ["PYTHONUTF8"] = "1"
os.environ["HF_HUB_DISABLE_SYMLINKS"] = "1"

# Import scanner from sibling module
sys.path.insert(0, str(Path(__file__).resolve().parent))
from inspect_raw import scan_project  # noqa: E402

SAMPLE_FRACTIONS = [0.08, 0.25, 0.42, 0.58, 0.75, 0.92]


def safe_stem(rel_file: str) -> str:
    p = Path(rel_file)
    joined = str(p.with_suffix("")).replace("/", "__").replace("\\", "__")
    return re.sub(r"[^A-Za-z0-9._-]+", "_", joined)


def build_contact_sheet(video_path: Path, duration: float, out_jpg: Path) -> list[float]:
    timestamps = [round(max(0.0, min(duration - 0.05, duration * f)), 2) for f in SAMPLE_FRACTIONS]
    if duration <= 0.3:
        timestamps = [0.0] * len(SAMPLE_FRACTIONS)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        frame_paths = []
        for idx, ts in enumerate(timestamps, 1):
            frame_out = tmp / f"f{idx:02d}.jpg"
            cmd = [
                "ffmpeg",
                "-y",
                "-v", "error",
                "-ss", f"{ts:.3f}",
                "-i", str(video_path),
                "-frames:v", "1",
                "-vf", "scale=480:-2",
                "-q:v", "4",
                str(frame_out),
            ]
            subprocess.run(cmd, check=True)
            if not frame_out.exists():
                # Fallback to frame 0 if seek overshot short clip
                fallback = [
                    "ffmpeg", "-y", "-v", "error", "-i", str(video_path),
                    "-frames:v", "1", "-vf", "scale=480:-2", "-q:v", "4", str(frame_out),
                ]
                subprocess.run(fallback, check=True)
            frame_paths.append(frame_out)

        tile_cmd = [
            "ffmpeg",
            "-y",
            "-v", "error",
            "-i", str(tmp / "f%02d.jpg"),
            "-vf", "tile=3x2:padding=8:margin=8:color=black",
            "-frames:v", "1",
            "-q:v", "3",
            str(out_jpg),
        ]
        subprocess.run(tile_cmd, check=True)

    return timestamps


def measure_audio_volume(video_path: Path) -> tuple[float | None, float | None]:
    cmd = [
        "ffmpeg",
        "-v", "info",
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


def sync_clip_index(analysis_dir: Path, project_name: str, catalog: list[dict]) -> Path:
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
            prev["contact_sheet"] = c.get("contact_sheet")
            prev["sample_timestamps_sec"] = c.get("sample_timestamps_sec")
            items.append(prev)
        else:
            items.append({
                "file": c["file"],
                "duration_sec": c["duration_sec"],
                "orientation": c["orientation"],
                "fps": c["fps"],
                "is_slowmo_candidate": c["is_slowmo_candidate"],
                "mean_volume_db": c.get("mean_volume_db"),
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
    parser = argparse.ArgumentParser(description="Build visual contact sheets and audio stats for trip triage.")
    parser.add_argument("--project", default="first-vlog", help="Trip/project folder name under projects/")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent), help="Workspace root")
    parser.add_argument(
        "--projects-dir",
        default=os.environ.get("VIDEO_EDITOR_PROJECTS_DIR"),
        help="Optional custom projects directory (e.g. external SSD or synced folder)",
    )
    parser.add_argument("--force", action="store_true", help="Regenerate existing contact sheets and volume stats")
    args = parser.parse_args()

    projects_base = Path(args.projects_dir) if args.projects_dir else Path(args.root) / "projects"
    proj_dir = projects_base / args.project
    analysis_dir = proj_dir / "analysis"
    frames_dir = analysis_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    catalog = scan_project(proj_dir, args.project)
    if not catalog:
        print(f"No video files found in {proj_dir / 'raw'}")
        return 0

    for c in catalog:
        vpath = Path(c["path"])
        sheet_path = frames_dir / f"{safe_stem(c['file'])}_sheet.jpg"

        if args.force or not sheet_path.exists() or not c.get("sample_timestamps_sec"):
            print(f"Generating 3x2 contact sheet: {c['file']}...", flush=True)
            ts_list = build_contact_sheet(vpath, float(c["duration_sec"]), sheet_path)
            c["contact_sheet"] = str(sheet_path.resolve())
            c["sample_timestamps_sec"] = ts_list
        else:
            c["contact_sheet"] = str(sheet_path.resolve())

        if c["has_audio"] and (args.force or c.get("mean_volume_db") is None):
            mean_db, max_db = measure_audio_volume(vpath)
            c["mean_volume_db"] = mean_db
            c["max_volume_db"] = max_db

    catalog_path = analysis_dir / "clip_catalog.json"
    catalog_path.write_text(json.dumps({"project": args.project, "clips": catalog}, indent=2), encoding="utf-8")
    index_path = sync_clip_index(analysis_dir, args.project, catalog)

    print(f"\nAnalyzed {len(catalog)} clips.")
    print(f"  Catalog:    {catalog_path}")
    print(f"  Clip Index: {index_path}")
    print(f"  Sheets dir: {frames_dir}")
    for c in catalog:
        vol = f"{c['mean_volume_db']:.1f} dB" if c.get("mean_volume_db") is not None else "no-audio"
        print(f"  - {c['file']} ({c['duration_sec']:.2f}s, {c['orientation']}, {c['fps']}fps, vol={vol}) -> {Path(c['contact_sheet']).name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
