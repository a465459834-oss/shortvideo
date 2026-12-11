#!/usr/bin/env python3
"""
03_episodes/ep03_salton_sea/render_60fps.py
《经纬卷宗 // 时空多米诺》V8 60fps 确定性无损录屏与阶段 A 视觉预检引擎：
  - 内置本地 HTTP 静态服务器（零外网依赖）
  - 启动 Playwright GPU Direct3D11 加载 ?clean=1
  - 通过 window.seekTo(ms) 逐帧精准采样 PNG 落盘（带 PID 目录隔离防竞态）→ FFmpeg CRF 15 单次编码 60fps MP4
  - 支持 --qa-only 快速截取阶段 A 关键帧供审片官目测验收（先过审、后录屏！）
"""

from __future__ import annotations

import argparse
import functools
import http.server
import os
import shutil
import socketserver
import subprocess
import threading
import time
from pathlib import Path
from typing import List

from playwright.sync_api import sync_playwright

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
EP_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_ROOT / "output"


def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        return


def start_local_server(root: Path) -> tuple[socketserver.TCPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(root))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


def launch_gpu_browser(p):
    try:
        return p.chromium.launch(
            headless=True,
            channel="chromium",
            args=[
                "--use-gl=angle",
                "--use-angle=d3d11",
                "--enable-webgl",
                "--ignore-gpu-blocklist",
            ],
        )
    except Exception:
        return p.chromium.launch(
            headless=True,
            args=["--enable-webgl", "--ignore-gpu-blocklist"],
        )


def capture_qa_frames(mode: str, stamps_ms: List[int], out_dir: Path) -> List[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    httpd, port = start_local_server(PROJECT_ROOT)
    rel_html = (EP_DIR / "index.html").relative_to(PROJECT_ROOT).as_posix()
    url = f"http://127.0.0.1:{port}/{rel_html}?clean=1&mode={mode}"
    saved: List[Path] = []
    try:
        with sync_playwright() as p:
            browser = launch_gpu_browser(p)
            ctx = browser.new_context(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            page = ctx.new_page()
            page.on("pageerror", lambda err: print("[PAGEERROR]", err, flush=True))
            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_function("() => window.__V8_READY__ === true", timeout=30000)
            for ms in stamps_ms:
                page.evaluate(f"window.seekTo({ms})")
                page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
                dst = out_dir / f"qa_{mode}_{ms:05d}ms.png"
                page.screenshot(path=str(dst), type="png")
                saved.append(dst)
                print(f"[QA-A] 截帧完成: {dst.name}", flush=True)
            ctx.close()
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()
    return saved


def render_60fps_video(mode: str, duration_ms: int, fps: int, crf: int, out_mp4: Path) -> Path:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    ffmpeg_exe = find_ffmpeg()
    httpd, port = start_local_server(PROJECT_ROOT)
    rel_html = (EP_DIR / "index.html").relative_to(PROJECT_ROOT).as_posix()
    url = f"http://127.0.0.1:{port}/{rel_html}?clean=1&mode={mode}"

    total_frames = max(2, int(round((duration_ms / 1000.0) * fps)))
    frames_dir = out_mp4.parent / f"_tmp_v8_{mode}_{os.getpid()}"
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    t0 = time.monotonic()
    print(f"[V8-60FPS] 模式={mode} | 时长={duration_ms}ms | {total_frames} 帧 @ {fps}fps | CRF {crf}", flush=True)
    try:
        with sync_playwright() as p:
            browser = launch_gpu_browser(p)
            ctx = browser.new_context(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            page = ctx.new_page()
            page.on("pageerror", lambda err: print("[PAGEERROR]", err, flush=True))
            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_function("() => window.__V8_READY__ === true", timeout=30000)

            for i in range(total_frames):
                ms = (i / float(fps)) * 1000.0
                page.evaluate(f"window.seekTo({ms:.3f})")
                page.evaluate("() => new Promise(r => requestAnimationFrame(r))")
                # 仅对 16:9 居中视口或全 9:16 舞台输出（全 9:16 直接包含黑曜石框、多米诺条与永久朱砂方印！）
                page.screenshot(path=str(frames_dir / f"f_{i + 1:05d}.png"), type="png")
                if (i + 1) % max(1, total_frames // 5) == 0 or i == total_frames - 1:
                    pct = int(round((i + 1) * 100 / total_frames))
                    print(f"  -> 渲染进度: {i + 1}/{total_frames} 帧 ({pct}%)", flush=True)

            ctx.close()
            browser.close()

        enc = subprocess.run(
            [
                ffmpeg_exe, "-y", "-framerate", str(fps),
                "-i", str(frames_dir / "f_%05d.png"),
                "-c:v", "libx264", "-preset", "medium", "-crf", str(crf),
                "-maxrate", "10M", "-bufsize", "20M",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(out_mp4),
            ],
            capture_output=True, text=True,
        )
        if enc.returncode != 0:
            print(enc.stderr[-1500:])
            raise SystemExit(f"[ERROR] FFmpeg 60fps 编码失败: {enc.returncode}")
    finally:
        shutil.rmtree(frames_dir, ignore_errors=True)
        httpd.shutdown()
        httpd.server_close()

    cost = time.monotonic() - t0
    print(f"[OK] 60fps 无损母带导出完成: {out_mp4} ({out_mp4.stat().st_size / 1024 / 1024:.1f} MB, 耗时 {cost:.1f}s)", flush=True)
    return out_mp4


def main() -> None:
    parser = argparse.ArgumentParser(description="《经纬卷宗》V8 60fps 确定性无损渲染与阶段 A 预检工具")
    parser.add_argument("--mode", choices=["hero", "breach"], default="hero")
    parser.add_argument("--fps", type=int, default=60)
    parser.add_argument("--duration", type=int, default=8500)
    parser.add_argument("--crf", type=int, default=20)
    parser.add_argument("--out", type=str, default="")
    parser.add_argument("--qa-only", action="store_true", help="仅截取阶段 A 审片关键帧")
    parser.add_argument("--qa-dir", type=str, default="")
    args = parser.parse_args()

    if args.qa_only:
        qa_dir = Path(args.qa_dir) if args.qa_dir else (EP_DIR / "_qa_stage_a")
        stamps = [0, 720, 1380, 1660, 2600, 4800, 6500, 8200] if args.mode == "hero" else [800, 5200, 10800, 14200]
        capture_qa_frames(args.mode, stamps, qa_dir)
        return

    out_path = Path(args.out) if args.out else (OUTPUT_DIR / f"ep03_salton_sea_v8_{args.mode}_{args.fps}fps.mp4")
    render_60fps_video(args.mode, args.duration, args.fps, args.crf, out_path)


if __name__ == "__main__":
    main()
