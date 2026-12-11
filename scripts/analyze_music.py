#!/usr/bin/env python3
"""Analyze a music track's BPM, beat grid, and energy drops for beat-synced montage cutting.

Uses ffmpeg + numpy + scipy (already installed in ~/.cache/video-editor/whisperx-venv).
Writes projects/<project>/edits/<edit>/beats.json.
"""

import argparse
import json
import os
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

os.environ["PYTHONUTF8"] = "1"
os.environ["HF_HUB_DISABLE_SYMLINKS"] = "1"

AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".aac", ".flac", ".ogg", ".opus"}


def decode_mono_pcm(audio_path: Path, sr: int = 22050) -> tuple["np.ndarray", float]:
    import numpy as np

    with tempfile.TemporaryDirectory() as tmpdir:
        wav_path = Path(tmpdir) / "track.wav"
        cmd = [
            "ffmpeg", "-y", "-v", "error",
            "-i", str(audio_path),
            "-vn", "-ac", "1", "-ar", str(sr),
            "-c:a", "pcm_s16le",
            str(wav_path),
        ]
        subprocess.run(cmd, check=True)
        with wave.open(str(wav_path), "rb") as wf:
            frames = wf.readframes(wf.getnframes())
            samples = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
            dur = len(samples) / float(sr)
    return samples, dur


def analyze_beats(samples, sr: int = 22050) -> dict:
    import numpy as np
    from scipy.signal import find_peaks, stft

    # Compute spectral flux onset envelope
    hop = 512
    nperseg = 1024
    _, times, zxx = stft(samples, fs=sr, nperseg=nperseg, noverlap=nperseg - hop)
    mag = np.abs(zxx)
    diff = np.maximum(0.0, np.diff(mag, axis=1))
    onset = diff.mean(axis=0)
    onset_times = times[1:]

    # Smooth & normalize onset envelope
    if onset.max() > 0:
        onset = onset / onset.max()

    # Estimate BPM via autocorrelation in 65-160 BPM range
    env_fps = sr / float(hop)
    min_lag = int(round(env_fps * 60.0 / 160.0))
    max_lag = int(round(env_fps * 60.0 / 65.0))
    centered = onset - onset.mean()
    corr = np.correlate(centered, centered, mode="full")[len(centered) - 1 :]
    search = corr[min_lag : min(max_lag + 1, len(corr))]
    best_lag = int(np.argmax(search)) + min_lag if len(search) else int(round(env_fps * 0.5))
    bpm = round(60.0 * env_fps / best_lag, 1)
    beat_period = 60.0 / bpm

    # Find strong onset peaks spaced near the beat period
    min_dist = max(1, int(round(best_lag * 0.72)))
    prom = max(0.05, float(np.percentile(onset, 72)) * 0.45)
    peaks, props = find_peaks(onset, distance=min_dist, prominence=prom)
    beat_times = [round(float(onset_times[p]), 3) for p in peaks]

    # Measure RMS energy in 2-second windows to detect quiet intros & biggest drop/chorus
    win = int(sr * 2.0)
    step = int(sr * 0.5)
    energy_curve = []
    for start in range(0, max(1, len(samples) - win + 1), step):
        seg = samples[start : start + win]
        rms = float(np.sqrt(np.mean(seg * seg) + 1e-12))
        energy_curve.append((round(start / sr, 2), round(rms, 4)))

    # Biggest positive energy jump in first 60s = primary beat drop / chorus entry
    drop_sec = 0.0
    best_jump = -1.0
    for i in range(2, len(energy_curve)):
        t_now, e_now = energy_curve[i]
        if t_now > 65.0:
            break
        e_prev = energy_curve[i - 2][1]
        jump = e_now - e_prev
        if jump > best_jump and e_now > 0.05:
            best_jump = jump
            drop_sec = t_now

    # Snap drop_sec to nearest detected beat if within 0.4s
    if beat_times:
        nearest = min(beat_times, key=lambda b: abs(b - drop_sec))
        if abs(nearest - drop_sec) <= 0.4:
            drop_sec = nearest

    # Downbeats (every 4th beat roughly)
    bar_beats = beat_times[::4]

    return {
        "bpm": bpm,
        "beat_period_sec": round(beat_period, 4),
        "primary_drop_sec": round(drop_sec, 3),
        "beat_count": len(beat_times),
        "beats_sec": beat_times,
        "bar_markers_sec": bar_beats,
    }


def find_music_file(proj_dir: Path, edit_dir: Path | None, root: Path, music_arg: str | None) -> Path:
    if music_arg:
        p = Path(music_arg)
        if not p.is_absolute():
            # Try relative to CWD, then repo root, then repo/music/
            for cand in [Path.cwd() / p, root / p, root / "music" / p]:
                if cand.exists():
                    return cand.resolve()
        if p.exists():
            return p.resolve()
        raise FileNotFoundError(f"Music file not found: {music_arg}")

    # Auto-discover in edits/<edit>/music/
    if edit_dir:
        edit_music = edit_dir / "music"
        if edit_music.exists():
            tracks = sorted(f for f in edit_music.iterdir() if f.is_file() and f.suffix.lower() in AUDIO_EXTS)
            if tracks:
                return tracks[0].resolve()

    raise FileNotFoundError(
        "No music file specified or found in edits/<edit>/music/. "
        "Pass --music <path> or drop an audio file into edits/<edit>/music/ or music/{lively,relaxing}/."
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze music BPM, beat timestamps, and energy drop for montage cuts.")
    parser.add_argument("--project", required=True, help="Trip/project folder name under projects/")
    parser.add_argument("--edit", required=True, help="Edit folder name under projects/<project>/edits/")
    parser.add_argument("--music", default=None, help="Path to audio file (optional if placed in edits/<edit>/music/)")
    parser.add_argument("--root", default=str(Path(__file__).resolve().parent.parent), help="Workspace root")
    parser.add_argument(
        "--projects-dir",
        default=os.environ.get("VIDEO_EDITOR_PROJECTS_DIR"),
        help="Optional custom projects directory",
    )
    args = parser.parse_args()

    root = Path(args.root)
    projects_base = Path(args.projects_dir) if args.projects_dir else root / "projects"
    proj_dir = projects_base / args.project
    edit_dir = proj_dir / "edits" / args.edit
    edit_dir.mkdir(parents=True, exist_ok=True)

    try:
        track_path = find_music_file(proj_dir, edit_dir, root, args.music)
    except FileNotFoundError as exc:
        print(str(exc), file=sys.stderr)
        return 1

    print(f"Analyzing music track: {track_path.name}...", flush=True)
    samples, dur = decode_mono_pcm(track_path)
    info = analyze_beats(samples)
    payload = {
        "project": args.project,
        "edit": args.edit,
        "music_file": track_path.name,
        "music_path": str(track_path),
        "duration_sec": round(dur, 3),
        **info,
    }
    out_path = edit_dir / "beats.json"
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print(f"Track:        {track_path.name} ({dur:.1f}s)")
    print(f"Est. BPM:     {info['bpm']} (beat every {info['beat_period_sec']:.3f}s)")
    print(f"Primary Drop: {info['primary_drop_sec']:.2f}s")
    print(f"Beats found:  {info['beat_count']} | Bar markers: {len(info['bar_markers_sec'])}")
    print(f"Saved:        {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
