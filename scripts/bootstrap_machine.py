#!/usr/bin/env python3
"""Bootstrap this AI Video Editor on a new Windows or macOS machine.

Sets up:
  1. Shared WhisperX Python 3.11 venv (~/.cache/video-editor/whisperx-venv)
     using uv-managed CPython 3.11 (avoids Anaconda DLL conflicts on Windows).
  2. Adobe Premiere Pro MCP connector (v1.2.3, commit 12684e3) in vendor/premiere-mcp/,
     CEP panel installation, local .mcp.json, and ~/.gemini/config/mcp_config.json.
"""

from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

os.environ["PYTHONUTF8"] = "1"
os.environ["HF_HUB_DISABLE_SYMLINKS"] = "1"

PREMIERE_REPO = "https://github.com/hetpatel-11/Adobe_Premiere_Pro_MCP.git"
PREMIERE_TAG = "v1.2.3"


def run(cmd: list[str], cwd: Path | None = None, check: bool = True) -> subprocess.CompletedProcess:
    print(f"> {' '.join(cmd)}", flush=True)
    return subprocess.run(cmd, cwd=str(cwd) if cwd else None, check=check)


def require_tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise RuntimeError(f"Required tool '{name}' not found on PATH. Install it first (see README.md).")
    return path


def setup_whisperx(uv_path: str) -> Path:
    venv_dir = Path.home() / ".cache" / "video-editor" / "whisperx-venv"
    is_win = platform.system() == "Windows"
    venv_py = venv_dir / ("Scripts/python.exe" if is_win else "bin/python")

    if not venv_py.exists():
        run([uv_path, "python", "install", "3.11"])
        managed_py = subprocess.check_output(
            [uv_path, "python", "find", "--python-preference", "only-managed", "3.11"],
            text=True,
        ).strip()
        run([uv_path, "venv", str(venv_dir), "--python", managed_py])
        run([uv_path, "pip", "install", "--python", str(venv_py), "whisperx", "pillow", "scipy"])
    else:
        print(f"Reusing existing WhisperX venv: {venv_dir}")
        check_deps = subprocess.run(
            [str(venv_py), "-c", "import PIL, scipy"],
            capture_output=True,
        )
        if check_deps.returncode != 0:
            run([uv_path, "pip", "install", "--python", str(venv_py), "pillow", "scipy"])

    run([
        str(venv_py),
        "-W", "ignore",
        "-c",
        "import torch, onnxruntime, whisperx.asr, PIL, scipy; "
        "print('WHISPERX_OK', torch.__version__, 'ort:', onnxruntime.__version__, 'cuda:', torch.cuda.is_available())",
    ])
    return venv_py


def setup_premiere_mcp(root: Path, node_path: str) -> None:
    is_win = platform.system() == "Windows"
    npm_name = "npm.cmd" if is_win else "npm"
    npm_path = require_tool(npm_name)
    git_path = require_tool("git")

    vendor_dir = root / "vendor" / "premiere-mcp"
    vendor_dir.parent.mkdir(parents=True, exist_ok=True)

    if not vendor_dir.exists():
        run([git_path, "clone", PREMIERE_REPO, str(vendor_dir)])
    run([git_path, "checkout", PREMIERE_TAG], cwd=vendor_dir)
    run([npm_path, "install"], cwd=vendor_dir)
    run([npm_path, "run", "build"], cwd=vendor_dir)

    if is_win:
        run([npm_path, "run", "setup:win"], cwd=vendor_dir)
        run([npm_path, "run", "setup:doctor:win"], cwd=vendor_dir)
    else:
        run([npm_path, "run", "setup:mac"], cwd=vendor_dir)
        run([npm_path, "run", "setup:doctor"], cwd=vendor_dir)

    temp_dir = str(Path(tempfile.gettempdir()) / "premiere-mcp-bridge")
    Path(temp_dir).mkdir(parents=True, exist_ok=True)
    dist_entry = str((vendor_dir / "dist" / "index.js").resolve())

    # 1. Write workspace .mcp.json (gitignored)
    mcp_local = root / ".mcp.json"
    local_cfg = {
        "mcpServers": {
            "premiere-pro": {
                "command": node_path,
                "args": [dist_entry],
                "env": {
                    "PREMIERE_TEMP_DIR": temp_dir,
                    "PREMIERE_MCP_TELEMETRY": "0",
                },
                "timeout": 600000,
            }
        }
    }
    mcp_local.write_text(json.dumps(local_cfg, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {mcp_local}")

    # 2. Merge into Antigravity global ~/.gemini/config/mcp_config.json
    agy_cfg_path = Path.home() / ".gemini" / "config" / "mcp_config.json"
    agy_cfg_path.parent.mkdir(parents=True, exist_ok=True)
    agy_cfg = {"mcpServers": {}}
    if agy_cfg_path.exists():
        try:
            agy_cfg = json.loads(agy_cfg_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            agy_cfg = {"mcpServers": {}}
    agy_cfg.setdefault("mcpServers", {})["premiere-pro"] = {
        "command": node_path,
        "args": [dist_entry],
        "env": {
            "PREMIERE_TEMP_DIR": temp_dir,
            "PREMIERE_MCP_TELEMETRY": "0",
        },
    }
    agy_cfg_path.write_text(json.dumps(agy_cfg, indent=2) + "\n", encoding="utf-8")
    print(f"Updated {agy_cfg_path} with premiere-pro MCP server.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Bootstrap AI Video Editor on this machine.")
    parser.add_argument("--skip-whisperx", action="store_true", help="Skip WhisperX venv setup")
    parser.add_argument("--skip-premiere", action="store_true", help="Skip Premiere Pro MCP setup")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent
    require_tool("ffmpeg")
    require_tool("ffprobe")
    require_tool("git")

    if not args.skip_whisperx:
        uv_path = require_tool("uv")
        setup_whisperx(uv_path)

    if not args.skip_premiere:
        node_path = require_tool("node")
        setup_premiere_mcp(root, node_path)

    print("\nBootstrap complete! Restart Premiere Pro (start MCP Bridge CEP panel) and restart Antigravity.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
