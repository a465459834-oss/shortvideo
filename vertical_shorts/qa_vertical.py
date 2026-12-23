#!/usr/bin/env python3
"""
竖屏纯音乐试水线 QA 入口（薄包装，直接复用根目录 domino_gate.py --profile vertical_music_48s）。
用法：
  python vertical_shorts/qa_vertical.py --video vertical_shorts/output/s02_ep01_kola_48s_v916_music.mp4
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent


def main() -> int:
    ap = argparse.ArgumentParser(description="竖屏纯音乐 QA（复用 domino_gate.py --profile vertical_music_48s）")
    ap.add_argument("--episode", default="s02_ep01_kola_borehole")
    ap.add_argument("--video", default=str(ROOT / "output" / "s02_ep01_kola_48s_v916_music.mp4"))
    ap.add_argument("--mode", choices=["FAST", "STRICT"], default="STRICT")
    ap.add_argument("--no-db", action="store_true")
    args = ap.parse_args()

    cmd = [
        sys.executable,
        str(REPO_ROOT / "domino_gate.py"),
        "--episode", args.episode,
        "--profile", "vertical_music_48s",
        "--mode", args.mode,
        "--video", str(args.video),
    ]
    if args.no_db:
        cmd.append("--no-db")
    return subprocess.run(cmd).returncode


if __name__ == "__main__":
    raise SystemExit(main())
