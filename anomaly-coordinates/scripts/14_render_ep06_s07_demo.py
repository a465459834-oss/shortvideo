#!/usr/bin/env python3
"""
EP06 S07 极简多米诺弹道转场独立 4.5s Demo 渲染脚本
输出：
  - anomaly-coordinates/output/ep06_s07_domino_demo.mp4 (1080x1920, 60fps, 4.50s)
  - anomaly-coordinates/data/episodes/ep06_endurance/qa_s07_domino_demo_6frames.png
"""
import asyncio
import http.server
import json
import os
import shutil
import socketserver
import subprocess
import threading
import time
from pathlib import Path
from urllib.parse import urlencode

import edge_tts
import imageio_ffmpeg
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data" / "episodes" / "ep06_endurance"
OUT_DIR = ROOT / "output"
BUILD_DIR = OUT_DIR / "ep06_s07_domino_demo_build"
BUILD_DIR.mkdir(parents=True, exist_ok=True)

HTML_PATH = DATA_DIR / "domino_arc_s07_demo.html"
OUT_MP4 = OUT_DIR / "ep06_s07_domino_demo.mp4"
QA_PNG = DATA_DIR / "qa_s07_domino_demo_6frames.png"
SRT_PATH = DATA_DIR / "ep06_s07_domino_demo.srt"

VOICE = "zh-CN-YunjianNeural"
RATE = "+0%"
PITCH = "-4Hz"
VO_TEXT = "下一份卷宗：2011年10月，泰国大城府。"

FPS = 60
TOTAL_DUR = 4.50
BRAND_AT = 3.30
VO_LEAD = 0.08  # 0.08s 切入人声，经去首尾静音与紧缩停顿后在 ~3.05s 自然落音，严格早于 3.30s 品牌落版

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

CHROME_ARGS = [
    "--use-gl=angle",
    "--use-angle=d3d11",
    "--enable-webgl",
    "--ignore-gpu-blocklist",
    "--allow-file-access-from-files",
    "--autoplay-policy=no-user-gesture-required",
    "--hide-scrollbars",
    "--disable-features=CalculateNativeWinOcclusion",
]


def start_static_server(directory: Path):
    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(directory), **kwargs)

        def log_message(self, format, *args):
            pass

    httpd = socketserver.TCPServer(("127.0.0.1", 0), QuietHandler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


def probe_duration(path: Path) -> float:
    r = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True)
    for line in r.stderr.splitlines():
        if "Duration:" in line:
            tok = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = tok.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 2.5


def fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


async def synth_vo() -> tuple[Path, float]:
    raw_mp3 = BUILD_DIR / "s07_demo_vo_raw.mp3"
    trim_wav = BUILD_DIR / "s07_demo_vo_trim.wav"
    comm = edge_tts.Communicate(VO_TEXT, VOICE, rate=RATE, pitch=PITCH)
    with open(raw_mp3, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
    raw_dur = probe_duration(raw_mp3)

    # 去除 Edge-TTS 首尾长静音 + 将句间过长标点停顿自然收紧至 0.14s，保持 rate="+0%" 自然音色
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", "-i", str(raw_mp3),
            "-af",
            "silenceremove=start_periods=1:start_duration=0:start_threshold=-38dB,"
            "areverse,silenceremove=start_periods=1:start_duration=0:start_threshold=-38dB,areverse,"
            "silenceremove=stop_periods=-1:stop_duration=0.14:stop_threshold=-38dB",
            "-ar", "44100", "-ac", "2", str(trim_wav),
        ],
        check=True,
    )
    dur = probe_duration(trim_wav)
    # 若仍略超 3.05s，微调至 3.02s（<= 1.08x，听感无感），确保严格在 3.30s 品牌落版前干净落音
    max_vo = BRAND_AT - VO_LEAD - 0.18
    if dur > max_vo:
        tempo = dur / max_vo
        fit_wav = BUILD_DIR / "s07_demo_vo_fit.wav"
        subprocess.run(
            [FFMPEG, "-y", "-v", "error", "-i", str(trim_wav),
             "-af", f"atempo={tempo:.4f}", "-ar", "44100", "-ac", "2", str(fit_wav)],
            check=True,
        )
        trim_wav = fit_wav
        dur = probe_duration(trim_wav)
    print(f"[VOX] 合成完成: raw={raw_dur:.3f}s -> trim={dur:.3f}s (ends at {VO_LEAD+dur:.3f}s < {BRAND_AT:.2f}s)")

    # 切两段单行紧凑字幕，严格在 BRAND_AT (3.30s) 前消失
    end_t = min(BRAND_AT - 0.14, VO_LEAD + dur)
    mid_t = VO_LEAD + dur * 0.64
    srt_lines = [
        "1",
        f"{fmt_srt(VO_LEAD)} --> {fmt_srt(mid_t - 0.04)}",
        "下一份卷宗 · 2011年10月",
        "",
        "2",
        f"{fmt_srt(mid_t)} --> {fmt_srt(end_t)}",
        "泰国大城府",
        "",
    ]
    SRT_PATH.write_text("\n".join(srt_lines), encoding="utf-8")
    print(f"[SUB] 字幕写出: {VO_LEAD:.2f}s -> {mid_t:.2f}s -> {end_t:.2f}s")
    return trim_wav, dur


async def render_video_raw(port: int) -> Path:
    raw_mp4 = BUILD_DIR / "s07_demo_raw.mp4"
    total_frames = int(round(TOTAL_DUR * FPS))
    url = f"http://127.0.0.1:{port}/{HTML_PATH.name}?" + urlencode({
        "render": "1",
        "len": f"{TOTAL_DUR:.3f}",
        "brand": f"{BRAND_AT:.3f}",
    })

    cmd = [
        FFMPEG, "-y", "-v", "error",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(raw_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    t_start = time.time()
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True, args=CHROME_ARGS)
        page = await browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_function("() => window.__READY__ === true", timeout=30000)

        # 预热关键相机点位瓦片，杜绝拉升/跨洋瞬间瓦片缺失
        for probe_t in (0.0, 0.35, 0.65, 1.15, 1.80, 2.50):
            await page.evaluate(f"window.__SEEK__({probe_t:.4f})")
            await page.evaluate("window.__WAIT_TILES__(10000)")

        for i in range(total_frames):
            t = i / float(FPS)
            await page.evaluate(f"window.__SEEK__({t:.5f})")
            if i in (0, 15, 30, 60, 90, 108):
                await page.evaluate("window.__WAIT_TILES__(2500)")
            buf = await page.screenshot(type="jpeg", quality=93)
            proc.stdin.write(buf)
            if (i + 1) % 60 == 0 or i + 1 == total_frames:
                el = time.time() - t_start
                print(f"[RENDER] {i+1}/{total_frames} t={t:.2f}s | {el:.1f}s")

        await browser.close()

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"ffmpeg raw encode failed rc={rc}")
    return raw_mp4


def mix_and_burn(raw_mp4: Path, vo_mp3: Path):
    # 构建 4.5s 极简氛围音轨：微弱深空底噪 + 0.5s 弹道发射低频气流 + 1.8s 落点清脆雷达脉冲 + 3.3s 落版低音重击
    audio_mix = BUILD_DIR / "s07_demo_audio.m4a"
    bgm_cand = DATA_DIR / "_endurance_build" / "ep06_bgm.wav"
    has_bgm = bgm_cand.exists()

    inputs = ["-i", str(vo_mp3)]
    if has_bgm:
        inputs += ["-stream_loop", "-1", "-i", str(bgm_cand)]
        bgm_chain = f"[1:a]atrim=0:{TOTAL_DUR:.3f},asetpts=PTS-STARTPTS,volume=0.18,afade=t=in:st=0:d=0.3,afade=t=out:st={TOTAL_DUR-0.6:.3f}:d=0.6[bgm];"
    else:
        bgm_chain = f"aevalsrc=0.025*sin(2*PI*52*t)+0.015*sin(2*PI*78*t):s=44100:d={TOTAL_DUR:.3f},afade=t=out:st={TOTAL_DUR-0.6:.3f}:d=0.6[bgm];"

    # 合成极克制的电影拟音：1.80s 雷达落点 ping（1320Hz+660Hz 衰减）+ 3.30s 落版低频重击（58Hz）
    sfx_chain = (
        f"aevalsrc='0.14*sin(2*PI*880*t)*exp(-14*t)+0.09*sin(2*PI*1320*t)*exp(-18*t)':s=44100:d=0.45,"
        f"adelay=1800|1800,apad=whole_dur={TOTAL_DUR:.3f}[ping];"
        f"aevalsrc='0.28*sin(2*PI*(64-28*t)*t)*exp(-4.5*t)':s=44100:d=0.85,"
        f"adelay=3300|3300,apad=whole_dur={TOTAL_DUR:.3f}[thud];"
    )
    vo_delay_ms = int(round(VO_LEAD * 1000))
    filt = (
        f"[0:a]aresample=44100,aformat=channel_layouts=stereo,"
        f"adelay={vo_delay_ms}|{vo_delay_ms},apad=whole_dur={TOTAL_DUR:.3f},volume=1.15[vo];"
        + bgm_chain
        + sfx_chain
        + "[vo][bgm][ping][thud]amix=inputs=4:duration=first:normalize=0,"
        + "alimiter=limit=0.84:level=disabled[aout]"
    )
    subprocess.run(
        [FFMPEG, "-y", "-v", "error", *inputs, "-filter_complex", filt,
         "-map", "[aout]", "-t", f"{TOTAL_DUR:.3f}", "-c:a", "aac", "-b:a", "192k", str(audio_mix)],
        check=True,
    )

    # 烧录白色主字幕（单行利落字号，整体上移避开抖音底部 UI 栏）
    srt_esc = str(SRT_PATH).replace("\\", "/").replace(":", "\\:")
    style = (
        "FontName=Microsoft YaHei,FontSize=13,Bold=1,"
        "PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BackColour=&H64000000,"
        "BorderStyle=1,Outline=2.0,Shadow=0.8,Alignment=2,MarginV=62,MarginL=24,MarginR=24"
    )
    # 注意：libass 默认 PlayResY=288，MarginV=82/288*1920 ≈ 546px (高于底部 25%+ UI 安全区)
    vf = f"subtitles='{srt_esc}':force_style='{style}'"
    subprocess.run(
        [FFMPEG, "-y", "-v", "error",
         "-i", str(raw_mp4), "-i", str(audio_mix),
         "-vf", vf,
         "-map", "0:v:0", "-map", "1:a:0",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-maxrate", "10M", "-bufsize", "20M", "-pix_fmt", "yuv420p",
         "-c:a", "copy", "-movflags", "+faststart",
         "-t", f"{TOTAL_DUR:.3f}",
         str(OUT_MP4)],
        check=True,
    )
    print(f"[OUT] 成片输出: {OUT_MP4}")


def build_qa_sheet():
    times = [0.15, 0.95, 1.85, 2.45, 3.45, 4.15]
    frames = []
    for idx, ts in enumerate(times):
        fp = BUILD_DIR / f"qa_{idx}.png"
        subprocess.run(
            [FFMPEG, "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(OUT_MP4),
             "-vframes", "1", "-vf", "scale=360:640", str(fp)],
            check=True,
        )
        frames.append(fp)
    inp = []
    for fp in frames:
        inp += ["-i", str(fp)]
    filt = "[0:v][1:v][2:v]hstack=inputs=3[r1];[3:v][4:v][5:v]hstack=inputs=3[r2];[r1][r2]vstack=inputs=2"
    subprocess.run(
        [FFMPEG, "-y", "-v", "error", *inp, "-filter_complex", filt, str(QA_PNG)],
        check=True,
    )
    print(f"[QA] 6帧质检图: {QA_PNG}")


async def main():
    httpd, port = start_static_server(DATA_DIR)
    try:
        vo_mp3, _ = await synth_vo()
        raw_mp4 = await render_video_raw(port)
        mix_and_burn(raw_mp4, vo_mp3)
        build_qa_sheet()
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
