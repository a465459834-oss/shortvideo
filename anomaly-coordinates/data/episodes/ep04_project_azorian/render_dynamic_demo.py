#!/usr/bin/env python3
"""
data/episodes/ep04_project_azorian/render_dynamic_demo.py
纯代码驱动 60fps 竖屏动态成片直出小样（约 10.5 秒 · 1080×1920）：
  0.0s – 3.5s (210 frames @ 60fps): 04_anatomy 等距月池开门 + 防浪万向节动态补偿 + 5km钻柱
  3.5s – 10.5s (420 frames @ 60fps): 02_machine-skill 真3D克莱门汀巨爪抱死K-129上提 → 3,000m 断爪坠渊 + 火花粒子
配音轨：Black Vortex 管弦紧绷段 + 卡点定音鼓/机械快门/纯谐波断爪超低频（零白噪声）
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
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent.parent.parent
SCORE_MP3 = PROJECT_ROOT / "assets" / "audio" / "ep04_score" / "bgm_black_vortex.mp3"
SFX_DIR = PROJECT_ROOT / "assets" / "audio" / "v9_real"
OUT_DIR = PROJECT_ROOT / "output"
WORK_DIR = HERE / "_demo_build"

W, H, FPS = 1080, 1920, 60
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
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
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


def synth_sub_rupture(f_hi: float = 56.0, f_lo: float = 20.0, dur_sec: float = 1.35) -> np.ndarray:
    n = int(dur_sec * SR)
    t = np.linspace(0.0, dur_sec, n, dtype=np.float32)
    freq = f_lo + (f_hi - f_lo) * np.exp(-t * 3.5)
    phase = 2.0 * math.pi * np.cumsum(freq) / SR
    env = np.minimum(1.0, t / 0.012) * np.exp(-t * 2.4)
    sig = (np.sin(phase) * 0.78 + np.sin(phase * 2.0) * 0.22) * env
    return np.stack([sig, sig], axis=1).astype(np.float32)


def build_demo_audio(ff: str, total_sec: float = 10.5) -> Path:
    n = int(round(total_sec * SR))
    bgm = decode_audio(SCORE_MP3, ff, start_sec=42.0, dur_sec=total_sec)
    if len(bgm) < n:
        bgm = np.pad(bgm, ((0, n - len(bgm)), (0, 0)))
    else:
        bgm = bgm[:n]

    # Normalize & smooth edges
    rms = float(np.sqrt(np.mean(bgm ** 2)))
    if rms > 1e-5:
        bgm = bgm * (0.095 / rms)
    n_fi = int(0.04 * SR)
    n_fo = int(1.25 * SR)
    bgm[:n_fi] *= (0.5 * (1.0 - np.cos(math.pi * np.linspace(0.0, 1.0, n_fi, dtype=np.float32))))[:, None]
    bgm[-n_fo:] *= (0.5 * (1.0 + np.cos(math.pi * np.linspace(0.0, 1.0, n_fo, dtype=np.float32))))[:, None]

    mix = bgm.copy()
    events = [
        (0.15, decode_audio(SFX_DIR / "sfx_page_turn.ogg", ff) * 0.45),
        (3.50, decode_audio(SFX_DIR / "sfx_shutter.ogg", ff) * 0.55),
        (5.65, decode_audio(SFX_DIR / "sfx_bass_drum.ogg", ff) * 0.45),
        (7.70, synth_sub_rupture() * 0.55),
        (7.70, decode_audio(SFX_DIR / "sfx_bass_drum.ogg", ff) * 0.85),
    ]
    for t_ev, clip in events:
        i0 = int(round(t_ev * SR))
        if i0 < n:
            take = min(len(clip), n - i0)
            mix[i0 : i0 + take] += clip[:take]

    wav_path = WORK_DIR / "demo_score.wav"
    pcm = (np.clip(mix, -0.95, 0.95) * 32767.0).astype(np.int16)
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.ravel().tobytes())
    return wav_path


def main() -> None:
    t0 = time.time()
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ff = find_ffmpeg()

    silent_mp4 = WORK_DIR / "demo_silent_60fps.mp4"
    final_mp4 = OUT_DIR / "ep04_azorian_skill_dynamic_demo_9x16.mp4"

    httpd, port = start_server(PROJECT_ROOT)
    base = f"http://127.0.0.1:{port}/data/episodes/ep04_project_azorian"
    errors: list[str] = []

    enc_cmd = [
        ff, "-y",
        "-f", "image2pipe",
        "-vcodec", "mjpeg",
        "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264",
        "-preset", "medium",
        "-crf", "17",
        "-pix_fmt", "yuv420p",
        "-v", "error",
        str(silent_mp4),
    ]
    proc = subprocess.Popen(enc_cmd, stdin=subprocess.PIPE)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=[
                    "--use-gl=angle",
                    "--use-angle=d3d11",
                    "--enable-webgl",
                    "--ignore-gpu-blocklist",
                ],
            )
            page = browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=1.0)
            page.on("pageerror", lambda err: errors.append(f"PAGEERROR: {err}"))
            page.on("console", lambda msg: errors.append(f"CONSOLE[{msg.type}]: {msg.text}") if msg.type == "error" else None)

            # Segment A: 0.0s - 3.5s (210 frames) -> 04_anatomy Moon Pool Cutaway
            n_iso = int(3.5 * FPS)
            url_iso = f"{base}/iso_moonpool_gimbal.html?clean=1&static=1&hud=minimal"
            print(f"[DEMO] Rendering {n_iso} frames (60fps) from 04_anatomy Moon Pool...", flush=True)
            page.goto(url_iso, wait_until="load", timeout=25000)
            page.wait_for_function("() => typeof window.setIsoTime === 'function'", timeout=10000)
            for i in range(n_iso):
                page.evaluate("(s) => window.setIsoTime(s)", i / float(FPS))
                jpg = page.screenshot(type="jpeg", quality=94)
                proc.stdin.write(jpg)
                if (i + 1) % 70 == 0:
                    print(f"  iso frame {i + 1}/{n_iso}", flush=True)

            # Segment B: 3.5s - 10.5s (420 frames) -> 02_machine-skill 3D Clementine Claw & Fracture
            n_3d = int(7.0 * FPS)
            url_3d = f"{base}/sim_clementine_claw.html?clean=1&hud=minimal"
            print(f"[DEMO] Rendering {n_3d} frames (60fps) from 02_machine-skill Clementine 3D...", flush=True)
            page.goto(url_3d, wait_until="networkidle", timeout=45000)
            page.wait_for_function("() => typeof window.stepDemoFrame === 'function'", timeout=20000)
            page.evaluate("() => window.initDemo9x16()")
            for i in range(n_3d):
                page.evaluate("([s, dt]) => window.stepDemoFrame(s, dt)", [i / float(FPS), 1.0 / float(FPS)])
                jpg = page.screenshot(type="jpeg", quality=93)
                proc.stdin.write(jpg)
                if (i + 1) % 105 == 0:
                    print(f"  3D frame {i + 1}/{n_3d}", flush=True)

            browser.close()
    finally:
        httpd.shutdown()
        proc.stdin.close()
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg video encode failed rc={rc}")

    print("[DEMO] Synthesizing synced audio & muxing final 60fps MP4...", flush=True)
    audio_wav = build_demo_audio(ff, total_sec=10.5)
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
    print(f"[DONE] 10.5s 60fps dynamic MP4 -> {final_mp4} ({final_mp4.stat().st_size / 1024 / 1024:.2f} MB) in {time.time() - t0:.1f}s")
    print(f"[ERRORS] browser_errors={len(errors)}")
    for e in errors:
        print(" ", e)


if __name__ == "__main__":
    main()
