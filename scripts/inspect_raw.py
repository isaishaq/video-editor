#!/usr/bin/env python3
"""Scan raw footage in a project folder and produce a clip catalog for selection."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

os.environ["PYTHONUTF8"] = "1"
os.environ["HF_HUB_DISABLE_SYMLINKS"] = "1"

VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".m4v", ".mts", ".m2ts", ".webm", ".mxf"}


def parse_fps(rate_str: str) -> float:
    if not rate_str or rate_str == "0/0":
        return 0.0
    if "/" in rate_str:
        num, den = rate_str.split("/", 1)
        den_f = float(den)
        return float(num) / den_f if den_f else 0.0
    return float(rate_str)


def probe_clip(path: Path) -> dict:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(res.stdout)
    streams = data.get("streams", [])
    fmt = data.get("format", {})

    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    width = int(v_stream.get("width", 0)) if v_stream else 0
    height = int(v_stream.get("height", 0)) if v_stream else 0

    # Check rotation metadata (common in phone/vlog clips)
    rotation = 0
    if v_stream:
        tags = v_stream.get("tags", {}) or {}
        if "rotate" in tags:
            try:
                rotation = int(tags["rotate"])
            except ValueError:
                pass
        for sd in v_stream.get("side_data_list", []) or []:
            if "rotation" in sd:
                try:
                    rotation = int(sd["rotation"])
                except ValueError:
                    pass

    disp_w, disp_h = (height, width) if abs(rotation) in (90, 270) else (width, height)
    orientation = "vertical" if disp_h > disp_w else ("square" if disp_h == disp_w else "horizontal")

    r_fps = v_stream.get("avg_frame_rate") or v_stream.get("r_frame_rate") if v_stream else "0/0"
    fps = round(parse_fps(r_fps), 4)
    duration = round(float(fmt.get("duration", 0.0)), 3)
    size_mb = round(path.stat().st_size / (1024 * 1024), 2)
    creation_time = (fmt.get("tags", {}) or {}).get("creation_time", "")

    return {
        "file": path.name,
        "path": str(path.resolve()),
        "duration_sec": duration,
        "width": disp_w,
        "height": disp_h,
        "rotation": rotation,
        "orientation": orientation,
        "fps_raw": r_fps,
        "fps": fps,
        "has_audio": a_stream is not None,
        "audio_codec": a_stream.get("codec_name") if a_stream else None,
        "video_codec": v_stream.get("codec_name") if v_stream else None,
        "size_mb": size_mb,
        "creation_time": creation_time,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect raw footage clips for a project.")
    parser.add_argument("--project", default="first-vlog", help="Project folder name under projects/")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent), help="Workspace root")
    parser.add_argument(
        "--projects-dir",
        default=os.environ.get("VIDEO_EDITOR_PROJECTS_DIR"),
        help="Optional custom projects directory (e.g. external SSD or synced folder)",
    )
    args = parser.parse_args()

    projects_base = Path(args.projects_dir) if args.projects_dir else Path(args.root) / "projects"
    proj_dir = projects_base / args.project
    raw_dir = proj_dir / "raw"
    transcript_dir = proj_dir / "transcript"
    transcript_dir.mkdir(parents=True, exist_ok=True)

    if not raw_dir.exists():
        print(f"Raw directory not found: {raw_dir}", file=sys.stderr)
        return 1

    clips = sorted(p for p in raw_dir.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXTS)
    if not clips:
        print(f"No video files found in {raw_dir}")
        return 0

    catalog = [probe_clip(c) for c in clips]
    out_path = transcript_dir / "clip_catalog.json"
    out_path.write_text(json.dumps({"project": args.project, "clips": catalog}, indent=2), encoding="utf-8")

    print(f"Project: {args.project} ({len(catalog)} clips)")
    print(f"{'#':<3} {'File':<32} {'Dur(s)':>8} {'Res':>11} {'Orient':<10} {'FPS':>7} {'Audio':<5} {'MB':>7}")
    print("-" * 92)
    for i, c in enumerate(catalog, 1):
        res_str = f"{c['width']}x{c['height']}"
        audio_str = "yes" if c["has_audio"] else "no"
        print(
            f"{i:<3} {c['file'][:32]:<32} {c['duration_sec']:>8.2f} {res_str:>11} "
            f"{c['orientation']:<10} {c['fps']:>7.3f} {audio_str:<5} {c['size_mb']:>7.1f}"
        )
    print(f"\nSaved catalog to: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
