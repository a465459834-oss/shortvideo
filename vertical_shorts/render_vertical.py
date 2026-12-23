#!/usr/bin/env python3
"""
独立竖屏纯音乐视觉流渲染器（vertical_shorts/render_vertical.py）
与主线横屏 1920x1080 / map_v5_kit.js / Phase A TTS 完全隔离。
输出标准：1080x1920 @ 30fps CFR + 循环纯音乐混音（-14.0 LUFS）。

用法：
  python vertical_shorts/render_vertical.py
  python vertical_shorts/render_vertical.py --template s02_ep01_kola_48s.html --duration 48 --out s02_ep01_kola_48s_v916_music.mp4
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent
TEMPLATES_DIR = ROOT / "templates"
BGM_DIR = ROOT / "assets" / "bgm"
OUT_DIR = ROOT / "output"

FPS = 30
WIDTH = 1080
HEIGHT = 1920


def resolve_ffmpeg() -> str:
    local_ff = REPO_ROOT / "tools" / "ffmpeg" / "ffmpeg.exe"
    if local_ff.exists():
        return str(local_ff)
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which("ffmpeg") or "ffmpeg"


def resolve_bgm() -> Path | None:
    if BGM_DIR.exists():
        for ext in ("*.mp3", "*.wav", "*.m4a", "*.ogg"):
            hits = sorted(BGM_DIR.glob(ext))
            if hits:
                return hits[0]
    # 只读复用现有氛围 BGM（不修改主线资源）
    fallback = REPO_ROOT / "anomaly-coordinates" / "assets" / "audio" / "ep04_score" / "bgm_impact_prelude.mp3"
    if fallback.exists():
        return fallback
    return None


def build_music_track(ffmpeg: str, duration_s: float, out_wav: Path) -> None:
    bgm = resolve_bgm()
    fade_out_st = max(0.5, duration_s - 1.2)
    if bgm is not None:
        cmd = [
            ffmpeg, "-y", "-v", "error",
            "-stream_loop", "-1", "-i", str(bgm),
            "-t", f"{duration_s:.3f}",
            "-af", f"afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_st:.3f}:d=1.2,loudnorm=I=-14:TP=-1.0:LRA=7",
            "-ar", "44100", "-ac", "2", str(out_wav),
        ]
    else:
        # 兜底程序化低频暗黑脉冲音轨（零外部依赖）
        expr = "0.28*sin(2*PI*55*t)*(0.6+0.4*sin(2*PI*0.5*t))+0.14*sin(2*PI*110*t)*exp(-2*mod(t,2))"
        cmd = [
            ffmpeg, "-y", "-v", "error",
            "-f", "lavfi", "-i", f"aevalsrc='{expr}':s=44100:d={duration_s:.3f}",
            "-af", f"aformat=channel_layouts=stereo,afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_st:.3f}:d=1.2,loudnorm=I=-14:TP=-1.0:LRA=7",
            "-ar", "44100", "-ac", "2", str(out_wav),
        ]
    subprocess.run(cmd, check=True)


def render_video(template_path: Path, duration_s: float, out_mp4: Path) -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise RuntimeError(
            "Playwright 未在当前 Python 环境中可用（按 AGENTS.md 规则本脚本不自动安装 Playwright，请使用已配置 Playwright 的环境运行）。"
        ) from exc

    ffmpeg = resolve_ffmpeg()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tmp_audio = OUT_DIR / f"_tmp_{out_mp4.stem}.wav"
    total_frames = int(round(duration_s * FPS))
    print(f"[VERTICAL] Rendering {template_path.name} -> {out_mp4.name} ({WIDTH}x{HEIGHT} @ {FPS}fps CFR, {total_frames} frames)")

    build_music_track(ffmpeg, duration_s, tmp_audio)

    ff_cmd = [
        ffmpeg, "-y", "-v", "error",
        "-f", "image2pipe", "-vcodec", "png", "-r", str(FPS), "-i", "-",
        "-i", str(tmp_audio),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "18",
        "-r", str(FPS), "-fps_mode", "cfr",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        "-shortest",
        str(out_mp4),
    ]

    t0 = time.time()
    proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=1)
            page.goto(template_path.resolve().as_uri(), wait_until="load")
            page.wait_for_function("() => window.__READY__ === true", timeout=10000)
            for f in range(total_frames):
                sec = f / float(FPS)
                page.evaluate("(s) => window.seekTo(s)", sec)
                png = page.screenshot(type="png")
                assert proc.stdin is not None
                proc.stdin.write(png)
                if (f + 1) % 150 == 0 or f + 1 == total_frames:
                    print(f"  [{f + 1}/{total_frames}] elapsed={time.time() - t0:.1f}s", flush=True)
            browser.close()
    finally:
        if proc.stdin:
            proc.stdin.close()
        rc = proc.wait()
        tmp_audio.unlink(missing_ok=True)
    if rc != 0:
        raise RuntimeError(f"FFmpeg encode failed with code {rc}")
    print(f"[VERTICAL PASS] Output ready: {out_mp4}")


def main() -> int:
    ap = argparse.ArgumentParser(description="独立竖屏纯音乐视觉流渲染器")
    ap.add_argument("--template", default="s02_ep01_kola_48s.html")
    ap.add_argument("--duration", type=float, default=48.0)
    ap.add_argument("--out", default="s02_ep01_kola_48s_v916_music.mp4")
    args = ap.parse_args()

    tpl = Path(args.template)
    if not tpl.is_absolute():
        tpl = TEMPLATES_DIR / tpl
    if not tpl.exists():
        print(f"[ERROR] Template not found: {tpl}", file=sys.stderr)
        return 1
    out_path = Path(args.out)
    if not out_path.is_absolute():
        out_path = OUT_DIR / out_path

    render_video(tpl, args.duration, out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
