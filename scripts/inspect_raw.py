#!/usr/bin/env python3
"""Scan raw footage in a trip/project folder (or external --raw-dir) into analysis/clip_catalog.json."""

import argparse
import concurrent.futures
import json
import os
import re
import subprocess
import sys
from pathlib import Path

os.environ["PYTHONUTF8"] = "1"
os.environ["HF_HUB_DISABLE_SYMLINKS"] = "1"

VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".m4v", ".mts", ".m2ts", ".webm", ".mxf"}


def resolve_raw_dir(proj_dir: Path, raw_dir_arg: str | None = None) -> Path:
    """Resolve raw footage directory from CLI arg, saved project.json, or default raw/."""
    cfg_path = proj_dir / "project.json"
    if raw_dir_arg:
        raw_path = Path(raw_dir_arg).resolve()
        proj_dir.mkdir(parents=True, exist_ok=True)
        cfg = {}
        if cfg_path.exists():
            try:
                cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                cfg = {}
        cfg["raw_dir"] = str(raw_path)
        cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
        return raw_path

    if cfg_path.exists():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            if cfg.get("raw_dir"):
                return Path(cfg["raw_dir"])
        except json.JSONDecodeError:
            pass

    return proj_dir / "raw"


def parse_fps(rate_str: str) -> float:
    if not rate_str or rate_str == "0/0":
        return 0.0
    if "/" in rate_str:
        num, den = rate_str.split("/", 1)
        den_f = float(den)
        return float(num) / den_f if den_f else 0.0
    return float(rate_str)


def infer_day(rel_file: str, creation_time: str) -> str:
    m = re.search(r"(\d{4})(\d{2})(\d{2})", Path(rel_file).name)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    if creation_time and len(creation_time) >= 10:
        return creation_time[:10]
    return "unknown-date"


def probe_clip(path: Path, raw_dir: Path) -> dict:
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
    rel_file = path.relative_to(raw_dir).as_posix()

    return {
        "file": rel_file,
        "name": path.name,
        "path": str(path.resolve()),
        "day": infer_day(rel_file, creation_time),
        "duration_sec": duration,
        "width": disp_w,
        "height": disp_h,
        "rotation": rotation,
        "orientation": orientation,
        "fps_raw": r_fps,
        "fps": fps,
        "is_slowmo_candidate": fps >= 48.0,
        "has_audio": a_stream is not None,
        "audio_codec": a_stream.get("codec_name") if a_stream else None,
        "video_codec": v_stream.get("codec_name") if v_stream else None,
        "size_mb": size_mb,
        "creation_time": creation_time,
    }


def scan_project(proj_dir: Path, project_name: str, raw_dir_arg: str | None = None, workers: int = 8) -> tuple[list[dict], Path]:
    raw_dir = resolve_raw_dir(proj_dir, raw_dir_arg)
    analysis_dir = proj_dir / "analysis"
    analysis_dir.mkdir(parents=True, exist_ok=True)

    if not raw_dir.exists():
        raise FileNotFoundError(f"Raw directory not found: {raw_dir}")

    clips = sorted(
        p for p in raw_dir.rglob("*")
        if p.is_file() and p.suffix.lower() in VIDEO_EXTS
    )
    if not clips:
        return [], raw_dir

    out_path = analysis_dir / "clip_catalog.json"
    existing_by_file: dict[str, dict] = {}
    if out_path.exists():
        try:
            old = json.loads(out_path.read_text(encoding="utf-8"))
            existing_by_file = {c["file"]: c for c in old.get("clips", []) if "file" in c}
        except json.JSONDecodeError:
            pass

    to_probe: list[Path] = []
    cached: list[dict] = []
    for c in clips:
        rel = c.relative_to(raw_dir).as_posix()
        prev = existing_by_file.get(rel)
        size_mb = round(c.stat().st_size / (1024 * 1024), 2)
        if prev and prev.get("size_mb") == size_mb and prev.get("path") == str(c.resolve()):
            if "day" not in prev:
                prev["day"] = infer_day(rel, prev.get("creation_time", ""))
            cached.append(prev)
        else:
            to_probe.append(c)

    probed: list[dict] = []
    if to_probe:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            futs = [ex.submit(probe_clip, c, raw_dir) for c in to_probe]
            for f in concurrent.futures.as_completed(futs):
                entry = f.result()
                prev = existing_by_file.get(entry["file"], {})
                for keep_key in ("thumb", "contact_sheet", "sample_timestamps_sec", "mean_volume_db", "max_volume_db"):
                    if keep_key in prev and keep_key not in entry:
                        entry[keep_key] = prev[keep_key]
                probed.append(entry)

    merged = cached + probed
    merged.sort(key=lambda c: (c.get("day") or "9999", c.get("creation_time") or "9999", c["file"]))
    for idx, entry in enumerate(merged, 1):
        entry["clip_id"] = idx

    out_path.write_text(
        json.dumps({"project": project_name, "raw_dir": str(raw_dir), "clip_count": len(merged), "clips": merged}, indent=2),
        encoding="utf-8",
    )
    return merged, raw_dir


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect raw footage clips for a trip/project.")
    parser.add_argument("--project", default="first-vlog", help="Trip/project folder name under projects/")
    parser.add_argument("--raw-dir", default=None, help="Optional external raw footage path (saved in project.json)")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent), help="Workspace root")
    parser.add_argument(
        "--projects-dir",
        default=os.environ.get("VIDEO_EDITOR_PROJECTS_DIR"),
        help="Optional custom projects directory (e.g. external SSD or synced folder)",
    )
    parser.add_argument("--workers", type=int, default=8, help="Parallel ffprobe workers")
    args = parser.parse_args()

    projects_base = Path(args.projects_dir) if args.projects_dir else Path(args.root) / "projects"
    proj_dir = projects_base / args.project

    try:
        catalog, raw_dir = scan_project(proj_dir, args.project, args.raw_dir, workers=args.workers)
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    if not catalog:
        print(f"No video files found in {raw_dir}")
        return 0

    total_dur = sum(c["duration_sec"] for c in catalog)
    total_gb = sum(c["size_mb"] for c in catalog) / 1024.0
    print(f"Trip/Project: {args.project} | Raw: {raw_dir}")
    print(f"Clips: {len(catalog)} | Total Duration: {total_dur/60:.1f} min | Total Size: {total_gb:.2f} GB\n")
    for c in catalog[:30]:
        res_str = f"{c['width']}x{c['height']}"
        slomo_str = "SLOMO" if c["is_slowmo_candidate"] else "     "
        print(f"#{c['clip_id']:03d} [{c['day']}] {c['file']:<34} {c['duration_sec']:>6.1f}s {res_str:>10} {c['orientation']:<10} {c['fps']:>6.2f}fps {slomo_str}")
    if len(catalog) > 30:
        print(f"... ({len(catalog) - 30} more clips in analysis/clip_catalog.json)")
    print(f"\nSaved catalog to: {proj_dir / 'analysis' / 'clip_catalog.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
