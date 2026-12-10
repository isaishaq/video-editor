#!/usr/bin/env python3
"""Validate cuts.json and snap segment boundaries to whole video frames."""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

os.environ["PYTHONUTF8"] = "1"
os.environ["HF_HUB_DISABLE_SYMLINKS"] = "1"


def probe_fps_and_duration(path: Path) -> tuple[float, float]:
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
    v_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    if not v_stream:
        raise ValueError(f"No video stream in {path}")
    rate_str = v_stream.get("avg_frame_rate") or v_stream.get("r_frame_rate") or "0/0"
    num, den = rate_str.split("/")
    fps = float(num) / float(den)
    duration = float(data.get("format", {}).get("duration", 0.0))
    return fps, duration


def snap_to_frame(sec: float, fps: float) -> tuple[int, float]:
    frame = max(0, round(sec * fps))
    return frame, frame / fps


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and frame-snap transcript/cuts.json.")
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
    cuts_path = proj_dir / "transcript" / "cuts.json"

    if not cuts_path.exists():
        print(f"Missing cuts file: {cuts_path}", file=sys.stderr)
        return 1

    data = json.loads(cuts_path.read_text(encoding="utf-8"))
    segments = data.get("segments", [])
    if not segments:
        print("cuts.json has no segments", file=sys.stderr)
        return 1

    # Default file if segments omit "file" (single-clip project)
    raw_videos = sorted(p for p in raw_dir.iterdir() if p.is_file())
    default_file = raw_videos[0].name if len(raw_videos) == 1 else None

    fps_cache: dict[str, tuple[float, float]] = {}
    last_end_by_file: dict[str, int] = {}
    snapped = []
    total_sec = 0.0

    for idx, seg in enumerate(segments, 1):
        fname = seg.get("file") or default_file
        if not fname:
            print(f"Segment {idx} missing 'file' field in multi-clip project.", file=sys.stderr)
            return 1
        fpath = raw_dir / fname
        if fname not in fps_cache:
            fps_cache[fname] = probe_fps_and_duration(fpath)
        fps, dur = fps_cache[fname]

        s_frame, s_sec = snap_to_frame(float(seg["start"]), fps)
        e_frame, e_sec = snap_to_frame(min(float(seg["end"]), dur), fps)

        if e_frame <= s_frame:
            print(f"Segment {idx} ({fname}) has non-positive length after snapping.", file=sys.stderr)
            return 1
        if fname in last_end_by_file and s_frame < last_end_by_file[fname]:
            print(f"WARNING: Segment {idx} overlaps or goes backward in {fname} (start frame {s_frame} < prev end {last_end_by_file[fname]})")
        last_end_by_file[fname] = e_frame

        seg_dur = (e_frame - s_frame) / fps
        total_sec += seg_dur
        snapped.append({
            "index": idx,
            "file": fname,
            "fps": round(fps, 4),
            "start_frame": s_frame,
            "end_frame": e_frame,
            "start_sec": round(s_sec, 6),
            "end_sec": round(e_sec, 6),
            "duration_frames": e_frame - s_frame,
            "duration_sec": round(seg_dur, 4),
            "text": seg.get("text", ""),
        })

    out_path = proj_dir / "transcript" / "cuts_snapped.json"
    out_path.write_text(json.dumps({"segments": snapped, "total_duration_sec": round(total_sec, 4)}, indent=2), encoding="utf-8")
    print(f"Validated {len(snapped)} segments | Total duration: {total_sec:.2f}s | Wrote {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
