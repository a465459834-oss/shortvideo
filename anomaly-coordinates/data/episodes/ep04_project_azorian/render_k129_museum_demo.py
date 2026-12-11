#!/usr/bin/env python3
"""
data/episodes/ep04_project_azorian/render_k129_museum_demo.py
严格按 `02_machine-skill` 官方棚拍质感与瑞士编辑级排版直出 12 秒 60fps 竖屏样片：
  - 分辨率：1080×1920 @ 60fps (720 帧无损步进 `window.__film.seek`)
  - 编码规格：H.264 High, yuv420p, -crf 18, -maxrate 10M -bufsize 20M, AAC 192k
  - 配乐音效：Black Vortex 活跃段 + 1.8s 剖开卡点快门 + 8.6s 500bar 内爆超低频与鼓点（零白噪声）
"""

from __future__ import annotations

import functools
import http.server
import math
import shutil
import socketserver
import subprocess
import threading
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent.parent.parent
SCORE_MP3 = PROJECT_ROOT / "assets" / "audio" / "ep04_score" / "bgm_black_vortex.mp3"
SFX_DIR = PROJECT_ROOT / "assets" / "audio" / "v9_real"
OUT_DIR = PROJECT_ROOT / "output"
WORK_DIR = HERE / "_museum_demo_build"

W, H, FPS = 1080, 1920, 60
DUR_SEC = 12.0
SR = 44100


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


def decode_audio(path: Path, ff: str, start_sec: float = 0.0, dur_sec: float | None = None) -> np.ndarray:
    cmd = [ff, "-y"]
    if start_sec > 0:
        cmd.extend(["-ss", f"{start_sec:.3f}"])
    cmd.extend(["-i", str(path)])
    if dur_sec is not None:
        cmd.extend(["-t", f"{dur_sec:.3f}"])
    cmd.extend(["-ac", "2", "-ar", str(SR), "-f", "s16le", "-v", "error", "-"])
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return (np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32767.0).reshape(-1, 2)


def synth_sub_rupture(f_hi: float = 54.0, f_lo: float = 20.0, dur_sec: float = 1.45) -> np.ndarray:
    n = int(dur_sec * SR)
    t = np.linspace(0.0, dur_sec, n, dtype=np.float32)
    freq = f_lo + (f_hi - f_lo) * np.exp(-t * 3.2)
    phase = 2.0 * math.pi * np.cumsum(freq) / SR
    env = np.minimum(1.0, t / 0.015) * np.exp(-t * 2.2)
    sig = (np.sin(phase) * 0.78 + np.sin(phase * 2.0) * 0.22) * env
    return np.stack([sig, sig], axis=1).astype(np.float32)


def build_audio(ff: str) -> Path:
    n = int(round(DUR_SEC * SR))
    bgm = decode_audio(SCORE_MP3, ff, start_sec=52.0, dur_sec=DUR_SEC)
    if len(bgm) < n:
        bgm = np.pad(bgm, ((0, n - len(bgm)), (0, 0)))
    else:
        bgm = bgm[:n]

    rms = float(np.sqrt(np.mean(bgm ** 2)))
    if rms > 1e-5:
        bgm = bgm * (0.090 / rms)
    n_fi = int(0.05 * SR)
    n_fo = int(1.30 * SR)
    bgm[:n_fi] *= (0.5 * (1.0 - np.cos(math.pi * np.linspace(0.0, 1.0, n_fi, dtype=np.float32))))[:, None]
    bgm[-n_fo:] *= (0.5 * (1.0 + np.cos(math.pi * np.linspace(0.0, 1.0, n_fo, dtype=np.float32))))[:, None]

    mix = bgm.copy()
    events = [
        (0.08, decode_audio(SFX_DIR / "sfx_shutter.ogg", ff) * 0.42),
        (1.80, decode_audio(SFX_DIR / "sfx_page_turn.ogg", ff) * 0.46),
        (8.60, synth_sub_rupture() * 0.58),
        (8.60, decode_audio(SFX_DIR / "sfx_bass_drum.ogg", ff) * 0.80),
    ]
    for t_ev, clip in events:
        i0 = int(round(t_ev * SR))
        if i0 < n:
            take = min(len(clip), n - i0)
            mix[i0 : i0 + take] += clip[:take]

    wav_p = WORK_DIR / "k129_museum_audio.wav"
    pcm = (np.clip(mix, -0.95, 0.95) * 32767.0).astype(np.int16)
    with wave.open(str(wav_p), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.ravel().tobytes())
    return wav_p


def main() -> None:
    t0 = time.time()
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ff = find_ffmpeg()

    silent_mp4 = WORK_DIR / "k129_silent_60fps.mp4"
    final_mp4 = OUT_DIR / "ep04_k129_museum_demo_9x16_60fps.mp4"

    httpd, port = start_server(PROJECT_ROOT)
    url = f"http://127.0.0.1:{port}/data/episodes/ep04_project_azorian/sim_k129_museum.html?clean=1&portrait=1&film=1"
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
        str(silent_mp4),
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

            print(f"[RENDER] Loading {url}", flush=True)
            page.goto(url, wait_until="networkidle", timeout=45000)
            page.wait_for_function("() => window.__film?.ready && window.__film?.loaded()", timeout=25000)
            page.evaluate("() => window.__film.start()")

            for i in range(n_frames):
                t = i / float(FPS)
                page.evaluate("(t) => window.__film.seek(t)", t)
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
            raise RuntimeError(f"FFmpeg encode failed rc={rc}")

    audio_wav = build_audio(ff)
    subprocess.run(
        [
            ff, "-y",
            "-i", str(silent_mp4),
            "-i", str(audio_wav),
            "-c:v", "copy",
            "-af", "alimiter=limit=0.84:level=disabled",
            "-c:a", "aac", "-b:a", "192k",
            "-shortest",
            "-movflags", "+faststart",
            "-v", "error",
            str(final_mp4),
        ],
        check=True,
    )

    # Verify decode & extract final 4-frame visual sheet from the actual encoded MP4
    dec = subprocess.run([ff, "-v", "error", "-i", str(final_mp4), "-f", "null", "-"], capture_output=True, text=True)
    info = subprocess.run([ff, "-i", str(final_mp4)], capture_output=True, text=True).stderr
    pcm = subprocess.run([ff, "-i", str(final_mp4), "-ac", "2", "-ar", "44100", "-f", "s16le", "-v", "error", "-"], capture_output=True, check=True).stdout
    amp = np.abs(np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32767.0)

    print(f"[QA-DECODE] rc={dec.returncode}, stderr_len={len(dec.stderr.strip())}")
    for ln in info.splitlines():
        if any(k in ln for k in ["Duration:", "Stream #", "bitrate"]):
            print(" ", ln.strip())
    print(f"  File size: {final_mp4.stat().st_size / 1024 / 1024:.2f} MB, browser_errors={len(errors)}")
    print(f"[QA-PEAK] 99.99%={np.quantile(amp, 0.9999):.4f}, max={amp.max():.4f}")

    font = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 22)
    cells = []
    for ts in [0.6, 3.6, 6.8, 10.2]:
        raw = subprocess.run([ff, "-ss", f"{ts:.2f}", "-i", str(final_mp4), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-v", "error", "-"], capture_output=True, check=True).stdout
        im = Image.frombytes("RGB", (W, H), raw).resize((540, 960), Image.Resampling.LANCZOS)
        d = ImageDraw.Draw(im)
        d.rectangle([(14, 14), (150, 48)], fill=(28, 28, 30))
        d.text((22, 20), f"t={ts:.1f}s", font=font, fill=(240, 236, 224))
        cells.append(im)
    grid = Image.new("RGB", (540 * 4, 960), (240, 239, 234))
    for idx, c in enumerate(cells):
        grid.paste(c, (idx * 540, 0))
    grid_p = HERE / "qa_k129_museum_proof.png"
    grid.save(grid_p, quality=94)
    print(f"[QA-GRID] updated -> {grid_p}")


if __name__ == "__main__":
    main()
