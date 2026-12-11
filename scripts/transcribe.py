#!/usr/bin/env python3
"""Transcribe selected raw clips using WhisperX large-v3 with word-level alignment.

Saves cached transcripts under projects/<project>/analysis/transcripts/ so clips are
never transcribed twice, even across multiple edits (vlog, montage, etc.).

Run with the shared WhisperX venv Python:
  Windows: %USERPROFILE%\\.cache\\video-editor\\whisperx-venv\\Scripts\\python.exe scripts/transcribe.py --project first-vlog
  macOS:   ~/.cache/video-editor/whisperx-venv/bin/python scripts/transcribe.py --project first-vlog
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from inspect_raw import resolve_raw_dir  # noqa: E402

VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".m4v", ".mts", ".m2ts", ".webm", ".mxf"}


def safe_stem(rel_file: str) -> str:
    p = Path(rel_file)
    joined = str(p.with_suffix("")).replace("/", "__").replace("\\", "__")
    return re.sub(r"[^A-Za-z0-9._-]+", "_", joined)


def extract_wav(src: Path, wav_path: Path) -> None:
    cmd = [
        "ffmpeg",
        "-y",
        "-v", "error",
        "-i", str(src),
        "-vn",
        "-ac", "1",
        "-ar", "16000",
        "-c:a", "pcm_s16le",
        str(wav_path),
    ]
    subprocess.run(cmd, check=True)


def run_whisperx(wav_path: Path, model_name: str, language: str | None) -> dict:
    import torch
    import whisperx

    use_cuda = torch.cuda.is_available()
    device = "cuda" if use_cuda else "cpu"
    compute_type = "float16" if use_cuda else "int8"

    def _transcribe(dev: str, ctype: str) -> dict:
        print(f"Loading WhisperX {model_name} on {dev} ({ctype})...", flush=True)
        model = whisperx.load_model(model_name, dev, compute_type=ctype, language=language)
        audio = whisperx.load_audio(str(wav_path))
        result = model.transcribe(audio, batch_size=8 if dev == "cuda" else 4)
        lang = result.get("language") or language or "en"
        print(f"Aligning word timestamps (language={lang})...", flush=True)
        align_model, metadata = whisperx.load_align_model(language_code=lang, device=dev)
        aligned = whisperx.align(result["segments"], align_model, metadata, audio, dev, return_char_alignments=False)
        aligned["language"] = lang
        return aligned

    try:
        return _transcribe(device, compute_type)
    except Exception as exc:
        if device == "cuda":
            print(f"CUDA failed ({exc}); falling back to CPU int8...", file=sys.stderr, flush=True)
            return _transcribe("cpu", "int8")
        raise


def flatten_words(aligned: dict) -> list[dict]:
    words = []
    for seg in aligned.get("segments", []):
        for w in seg.get("words", []):
            if "start" in w and "end" in w:
                words.append({
                    "word": w.get("word", ""),
                    "start": round(float(w["start"]), 3),
                    "end": round(float(w["end"]), 3),
                    "score": round(float(w.get("score", 0.0)), 4),
                })
    return words


def main() -> int:
    parser = argparse.ArgumentParser(description="Transcribe raw clips with WhisperX (cached in analysis/transcripts/).")
    parser.add_argument("--project", default="first-vlog", help="Trip/project folder name under projects/")
    parser.add_argument("--raw-dir", default=None, help="Optional external raw footage path (reads project.json if omitted)")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent), help="Workspace root")
    parser.add_argument(
        "--projects-dir",
        default=os.environ.get("VIDEO_EDITOR_PROJECTS_DIR"),
        help="Optional custom projects directory (e.g. external SSD or synced folder)",
    )
    parser.add_argument("--files", nargs="*", help="Specific filenames or relative paths inside raw/ to transcribe")
    parser.add_argument("--only-aroll", action="store_true", help="Transcribe only clips classified as A-Roll in analysis/clip_index.json")
    parser.add_argument("--model", default="large-v3", help="Whisper model name (default: large-v3)")
    parser.add_argument("--language", default=None, help="Optional language code (e.g. en)")
    args = parser.parse_args()

    projects_base = Path(args.projects_dir) if args.projects_dir else Path(args.root) / "projects"
    proj_dir = projects_base / args.project
    raw_dir = resolve_raw_dir(proj_dir, args.raw_dir)
    transcript_dir = proj_dir / "analysis" / "transcripts"
    transcript_dir.mkdir(parents=True, exist_ok=True)

    if args.files:
        targets = [raw_dir / f for f in args.files]
    elif args.only_aroll:
        idx_path = proj_dir / "analysis" / "clip_index.json"
        if not idx_path.exists():
            print(f"Missing clip_index.json: {idx_path}. Run analyze_clips.py and classify clips first.", file=sys.stderr)
            return 1
        idx_data = json.loads(idx_path.read_text(encoding="utf-8"))
        targets = [
            raw_dir / c["file"]
            for c in idx_data.get("clips", [])
            if "a-roll" in str(c.get("category", "")).lower()
        ]
    else:
        targets = sorted(
            p for p in raw_dir.rglob("*")
            if p.is_file() and p.suffix.lower() in VIDEO_EXTS
        )

    if not targets:
        print(f"No clips matched for transcription in {raw_dir}")
        return 0

    for clip in targets:
        if not clip.exists():
            print(f"Missing clip: {clip}", file=sys.stderr)
            return 1

        rel_file = clip.relative_to(raw_dir).as_posix()
        out_path = transcript_dir / f"words_{safe_stem(rel_file)}.json"
        if out_path.exists():
            print(f"Cached transcript already exists, skipping: {out_path}")
            continue

        print(f"Extracting 16 kHz mono WAV from {rel_file}...", flush=True)
        with tempfile.TemporaryDirectory() as tmpdir:
            wav_path = Path(tmpdir) / f"{clip.stem}.wav"
            extract_wav(clip, wav_path)
            aligned = run_whisperx(wav_path, args.model, args.language)

        payload = {
            "source_file": rel_file,
            "source_path": str(clip.resolve()),
            "language": aligned.get("language", "unknown"),
            "words": flatten_words(aligned),
            "segments": aligned.get("segments", []),
        }
        out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"Saved transcript: {out_path} ({len(payload['words'])} words)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
