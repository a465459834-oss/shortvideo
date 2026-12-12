#!/usr/bin/env python3
"""
data/episodes/ep04_project_azorian/render_gimbal_museum.py
渲染 10.0 秒 60fps 竖屏《5,000m 防浪万向节与液压补偿器》博物馆级剖视视频 + 4 帧质检拼图。
"""

from __future__ import annotations

import functools
import http.server
import shutil
import socketserver
import subprocess
import threading
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent.parent.parent
OUT_DIR = PROJECT_ROOT / "output"
WORK_DIR = HERE / "_gimbal_build"

W, H, FPS = 1080, 1920, 60
DUR_SEC = 10.0


def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def start_server(root: Path):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


def main() -> None:
    t0 = time.time()
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ff = find_ffmpeg()

    final_mp4 = OUT_DIR / "ep04_gimbal_museum_9x16_60fps.mp4"
    httpd, port = start_server(PROJECT_ROOT)
    url = f"http://127.0.0.1:{port}/data/episodes/ep04_project_azorian/sim_gimbal_museum.html?clean=1&portrait=1&film=1"
    errors: list[str] = []

    enc_cmd = [
        ff, "-y",
        "-f", "image2pipe",
        "-vcodec", "mjpeg",
        "-r", str(FPS),
        "-i", "-",
        "-vf", "format=yuv420p",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "18",
        "-maxrate", "10M",
        "-bufsize", "20M",
        "-pix_fmt", "yuv420p",
        "-v", "error",
        str(final_mp4),
    ]
    proc = subprocess.Popen(enc_cmd, stdin=subprocess.PIPE)
    n_frames = int(round(DUR_SEC * FPS))

    try:
        with sync_playwright() as p:
            b = p.chromium.launch(
                headless=True,
                args=["--use-gl=angle", "--use-angle=d3d11", "--enable-webgl", "--ignore-gpu-blocklist"],
            )
            page = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1.0)
            page.on("pageerror", lambda e: errors.append(f"PAGEERROR: {e}"))
            page.on("console", lambda m: errors.append(f"CONSOLE[{m.type}]: {m.text}") if m.type == "error" else None)

            print(f"[GIMBAL] Loading {url}", flush=True)
            page.goto(url, wait_until="networkidle", timeout=45000)
            page.wait_for_function("() => window.__film?.ready && window.__film?.loaded()", timeout=25000)
            page.evaluate("() => window.__film.start()")

            for i in range(n_frames):
                page.evaluate("(t) => window.__film.seek(t)", i / float(FPS))
                jpg = page.screenshot(type="jpeg", quality=94)
                proc.stdin.write(jpg)
                if (i + 1) % 120 == 0:
                    print(f"  rendered {i + 1}/{n_frames} frames ({time.time() - t0:.1f}s)", flush=True)
            b.close()
    finally:
        httpd.shutdown()
        proc.stdin.close()
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg failed rc={rc}")

    print(f"[DONE] Gimbal 60fps MP4 -> {final_mp4} ({final_mp4.stat().st_size / 1024 / 1024:.2f} MB), errors={len(errors)}")

    font = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 22)
    cells = []
    for ts in [0.8, 3.2, 5.8, 8.2]:
        raw = subprocess.run([ff, "-ss", f"{ts:.2f}", "-i", str(final_mp4), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-v", "error", "-"], capture_output=True, check=True).stdout
        im = Image.frombytes("RGB", (W, H), raw).resize((540, 960), Image.Resampling.LANCZOS)
        d = ImageDraw.Draw(im)
        d.rectangle([(14, 14), (150, 48)], fill=(28, 28, 30))
        d.text((22, 20), f"t={ts:.1f}s", font=font, fill=(240, 236, 224))
        cells.append(im)
    grid = Image.new("RGB", (540 * 4, 960), (240, 239, 234))
    for idx, c in enumerate(cells):
        grid.paste(c, (idx * 540, 0))
    grid_p = HERE / "qa_gimbal_museum_proof.png"
    grid.save(grid_p, quality=94)
    print(f"[QA-GRID] saved -> {grid_p}")


if __name__ == "__main__":
    main()
