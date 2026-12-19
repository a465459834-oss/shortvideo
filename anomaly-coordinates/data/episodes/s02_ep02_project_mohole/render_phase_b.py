#!/usr/bin/env python3
"""
《经纬卷宗 · 时空多米诺》S02 EP.02（莫霍计划）Phase B V5 — 15 镜快节奏 60fps 终片渲染器

硬性约束：
  - 直接复用 Phase A V3 锁死母带 audio/s02_master.mp3（已内置 -22dB 侧链 BGM + 战术音效 + -14 LUFS）；
  - 逐镜加载 map_v5_s01.html ~ map_v5_s15.html（基于 shared/map_v5_kit.js）；
  - 尾帧时长严格锁定 last_vo_end_ms + 350ms（+0.35s），零片尾黑屏死帧；
  - 硬字幕强制锁定 Microsoft YaHei，严禁 Consolas 渲染中文。
"""
import argparse
import asyncio
import hashlib
import http.server
import io
import json
import os
import socketserver
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlencode

import imageio_ffmpeg
from PIL import Image
from playwright.async_api import async_playwright

EP_DIR = Path(__file__).resolve().parent
ROOT = EP_DIR.parent.parent.parent  # anomaly-coordinates/
EP_ID = EP_DIR.name
AUDIO_DIR = EP_DIR / "audio"
MASTER_MP3 = AUDIO_DIR / "s02_master.mp3"
TIMELINE_JSON = AUDIO_DIR / "s02_timeline.json"

BUILD_DIR = ROOT / "output" / f"{EP_ID}_build_v5"
OUT_DIR = ROOT / "output"
FINAL_VIDEO = OUT_DIR / os.environ.get("JW_FINAL_NAME", f"{EP_ID}_final.mp4")
QA_PNG = EP_DIR / "qa_s02_ep02_final_9frames.png"

BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

FPS = 60
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

FRAME_LIMIT = int(os.environ.get("JW_FRAME_LIMIT", "0"))
FORCE = os.environ.get("JW_FORCE", "") == "1"
FORCE_IDS = {s.strip() for s in os.environ.get("JW_FORCE_IDS", "").split(",") if s.strip()}
ONLY_IDS = {s.strip() for s in os.environ.get("JW_ONLY", "").split(",") if s.strip()}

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

SUB_SIZE_PX = 38
SUB_MARGIN_LR_PX = 68
SUB_OUTLINE_PX = 2.4
SUB_BOTTOM_PX = 1248

REQUIRED_SUB_TERMS = [
    "183米", "1957年", "30公里", "瓜达卢佩岛外海", "240公里", "3600米",
    "埃菲尔铁塔", "斯坦贝克", "中新世沉积层", "玄武岩", "13米",
    "150万美元", "60倍", "1亿美元", "1966年", "莫霍计划", "大西洋", "深海钻探计划",
]
FORBIDDEN_SUB_TERMS = ["墨西哥湾外海", "钻到了地幔", "钻穿了莫霍面", "地确", "陆确", "洋确", "莫货", "岩心", "无毛", "前恐"]
TRADITIONAL_SAMPLE_CHARS = "國線鎮錯駐陣專廳圖書館員條約塊對這與點實則還從樣萬兩際門開處發黃氣納計劃鑽殼層撥"


def log(msg: str):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def fmt_srt(ms: int) -> str:
    ms = max(0, int(round(ms)))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def probe_duration(path: Path) -> float:
    r = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True)
    for line in r.stderr.splitlines():
        if "Duration:" in line:
            tok = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = tok.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def start_static_server(directory: Path):
    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    handler = lambda *a, **kw: QuietHandler(*a, directory=str(directory), **kw)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


def build_query_from_timeline(sc: dict) -> dict:
    tr = sc.get("triggers") or {}
    L_sec = sc["duration_ms"] / 1000.0
    q = {"render": "1", "len": f"{L_sec:.3f}"}
    for k, v in tr.items():
        q[k] = f"{v['local_ms'] / 1000.0:.3f}"
    return q


def build_verified_final_srt(timeline: dict) -> Path:
    out_srt = BUILD_DIR / f"{EP_ID}_final_verified.srt"
    lines = []
    idx = 1
    for sc in timeline["scenes"]:
        for cue in sc["sub_cues"]:
            t0 = int(cue["global_start_ms"])
            t1 = int(cue["global_end_ms"])
            txt = cue["text"]
            if t1 <= t0 + 80:
                continue
            lines += [str(idx), f"{fmt_srt(t0)} --> {fmt_srt(t1)}", txt, ""]
            idx += 1

    content = "\n".join(lines)
    found_trad = [ch for ch in TRADITIONAL_SAMPLE_CHARS if ch in content]
    if found_trad:
        raise AssertionError(f"Traditional Chinese char(s) detected in SRT: {found_trad}")
    for req in REQUIRED_SUB_TERMS:
        if req not in content:
            raise AssertionError(f"Missing required subtitle term: {req!r}")
    for bad in FORBIDDEN_SUB_TERMS:
        if bad in content:
            raise AssertionError(f"Forbidden subtitle term found: {bad!r}")
    out_srt.write_text(content, encoding="utf-8")
    log(f"[SUB OK] Verified {idx - 1} pure Simplified Chinese cues -> {out_srt.name}")
    return out_srt


async def render_scene_raw(page, port: int, sc: dict, q: dict) -> Path:
    sid = sc["id"]
    if FRAME_LIMIT > 0:
        probe_dir = BUILD_DIR / "probe"
        probe_dir.mkdir(exist_ok=True)
        raw_mp4 = probe_dir / f"{sid}_probe.mp4"
    else:
        raw_mp4 = BUILD_DIR / f"{sid}_raw.mp4"
        if (not FORCE) and (sid not in FORCE_IDS) and raw_mp4.exists():
            log(f"[CACHE] Reuse {raw_mp4.name}")
            return raw_mp4

    rel_html = f"map_v5_{sid.lower()}.html"
    url = f"http://127.0.0.1:{port}/data/episodes/{EP_ID}/{rel_html}?{urlencode(q)}"
    L = sc["duration_ms"] / 1000.0
    total_frames = FRAME_LIMIT if FRAME_LIMIT > 0 else int(round(L * FPS))
    log(f"[RENDER] {sid} ({sc['code']}) · {L:.3f}s ({total_frames} frames) -> {rel_html}")

    for attempt in range(3):
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_function("() => window.__READY__ === true", timeout=45000)
        await page.evaluate(f"window.__SEEK__({L * 0.45:.4f})")
        await page.wait_for_timeout(250)
        chk_buf = await page.screenshot(type="jpeg", quality=75)
        im = Image.open(io.BytesIO(chk_buf)).convert("L").crop((60, 680, 1020, 1240))
        px = list(im.get_flattened_data()) if hasattr(im, "get_flattened_data") else list(im.getdata())
        mean_luma = sum(px) / max(1, len(px))
        if 14.0 <= mean_luma <= 220.0:
            break
        log(f"  [RETRY] {sid} tiles not ready (luma={mean_luma:.1f}), retry {attempt + 1}/3")
        await page.wait_for_timeout(1500)

    cmd = [
        FFMPEG, "-y", "-v", "error",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(raw_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    errors = []
    t_start = time.time()
    for i in range(total_frames):
        if FRAME_LIMIT > 0:
            fracs = [0.18, 0.54, 0.88] if total_frames == 3 else [i / max(1, total_frames - 1) for i in range(total_frames)]
            t = L * fracs[i]
        else:
            t = i / float(FPS)
        await page.evaluate(f"window.__SEEK__({t:.5f})")
        if i % 90 == 0 or FRAME_LIMIT > 0:
            err = await page.evaluate("() => window.__ERR__ || ''")
            if err:
                errors.append((round(t, 2), err))
        try:
            buf = await page.screenshot(type="jpeg", quality=92)
        except Exception:
            await asyncio.sleep(0.15)
            buf = await page.screenshot(type="jpeg", quality=92)
        proc.stdin.write(buf)

    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg pipe failed for {sid}")
    if errors:
        raise RuntimeError(f"{sid}: JS render error(s): {errors[:3]}")
    log(f"  [OK] {sid} rendered in {time.time() - t_start:.1f}s")
    return raw_mp4


def assemble_final_with_locked_audio(raw_paths: list[Path], timeline: dict, srt_path: Path):
    # Preserve exact Phase A locked duration (last_vo_end_ms + 1500ms breathing tail & end-card hold)
    tail_ms = timeline.get("tail_lock_ms", 1500)
    last_vo_ms = timeline.get("last_vo_end_ms") or (timeline["total_duration_ms"] - tail_ms)
    total_sec = (last_vo_ms + tail_ms) / 1000.0
    n = len(raw_paths)

    expected_md5 = timeline.get("mastering", {}).get("md5", "")
    actual_md5 = hashlib.md5(MASTER_MP3.read_bytes()).hexdigest()
    if expected_md5 and actual_md5 != expected_md5:
        raise RuntimeError(f"Locked master MP3 MD5 mismatch! expected={expected_md5} actual={actual_md5}")

    k = 288.0 / 1920.0
    fs = round(SUB_SIZE_PX * k, 2)
    mv = int(round((1920 - SUB_BOTTOM_PX) * k))
    ml = int(round(SUB_MARGIN_LR_PX * k))
    outline = round(SUB_OUTLINE_PX * k, 2)
    srt_esc = str(srt_path).replace("\\", "/").replace(":", "\\:")
    style = (
        "FontName=Microsoft YaHei,Bold=1,"
        f"FontSize={fs},PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BackColour=&H64000000,"
        f"BorderStyle=1,Outline={outline},Shadow=0.6,Alignment=2,"
        f"MarginV={mv},MarginL={ml},MarginR={ml}"
    )

    in_args = []
    for p in raw_paths:
        in_args += ["-i", str(p)]
    in_args += ["-i", str(MASTER_MP3)]

    v_norm = "".join(
        f"[{i}:v]setpts=PTS-STARTPTS,fps={FPS},settb=1/60000,format=yuv420p[v{i}];" for i in range(n)
    )
    c_in = "".join(f"[v{i}]" for i in range(n))
    v_filt = (
        v_norm
        + f"{c_in}concat=n={n}:v=1:a=0[vcat];"
        + f"[vcat]subtitles='{srt_esc}':force_style='{style}',format=yuv420p[vout]"
    )

    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", *in_args,
            "-filter_complex", v_filt,
            "-map", "[vout]", "-map", f"{n}:a:0",
            "-t", f"{total_sec:.4f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-maxrate", "10M", "-bufsize", "20M", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
            str(FINAL_VIDEO),
        ],
        check=True,
    )
    tot = probe_duration(FINAL_VIDEO)
    log(f"[SUCCESS] Final V5 MP4: {FINAL_VIDEO} ({tot:.3f}s / tail-locked target {total_sec:.3f}s)")


def build_qa_9frames():
    tot = probe_duration(FINAL_VIDEO)
    fracs = [0.03, 0.14, 0.25, 0.37, 0.49, 0.61, 0.74, 0.86, 0.97]
    frames = []
    for idx, f in enumerate(fracs):
        ts = max(0.05, min(tot - 0.15, tot * f))
        fp = BUILD_DIR / f"qa9_{idx}.png"
        subprocess.run(
            [FFMPEG, "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(FINAL_VIDEO),
             "-vframes", "1", "-vf", "scale=360:640", str(fp)],
            check=True,
        )
        frames.append(fp)
    inp = [x for fp in frames for x in ("-i", str(fp))]
    filt = (
        "[0:v][1:v][2:v]hstack=inputs=3[r1];"
        "[3:v][4:v][5:v]hstack=inputs=3[r2];"
        "[6:v][7:v][8:v]hstack=inputs=3[r3];"
        "[r1][r2][r3]vstack=inputs=3"
    )
    subprocess.run([FFMPEG, "-y", "-v", "error", *inp, "-filter_complex", filt, str(QA_PNG)], check=True)
    log(f"[QA] 9-frame contact sheet: {QA_PNG}")


async def main():
    ap = argparse.ArgumentParser(description="S02 EP.02 Project Mohole Phase B V5 60fps renderer")
    ap.add_argument("--approved", action="store_true", help="Confirm Phase A master audio & timeline locked")
    args = ap.parse_args()
    if not args.approved:
        print("[BLOCKED] Pass --approved after Phase A audio lock.", file=sys.stderr)
        sys.exit(2)

    timeline = json.loads(TIMELINE_JSON.read_text(encoding="utf-8"))
    srt_path = build_verified_final_srt(timeline)

    scenes = timeline["scenes"]
    render_scenes = [sc for sc in scenes if (not ONLY_IDS) or (sc["id"] in ONLY_IDS)]
    q_map = {sc["id"]: build_query_from_timeline(sc) for sc in render_scenes}

    httpd, port = start_static_server(ROOT)
    try:
        raw_paths = []
        async with async_playwright() as p:
            browser = None
            for ch in ("chrome", "msedge", None):
                try:
                    kw = {"headless": True, "args": CHROME_ARGS}
                    if ch:
                        kw["channel"] = ch
                    browser = await p.chromium.launch(**kw)
                    log(f"[BROWSER] Launched Chromium (channel={ch or 'bundled'})")
                    break
                except Exception:
                    pass
            if browser is None:
                raise RuntimeError("No Chromium browser available")
            page = await browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            for sc in render_scenes:
                raw_paths.append(await render_scene_raw(page, port, sc, q_map[sc["id"]]))
            await browser.close()

        if FRAME_LIMIT > 0:
            return
        assemble_final_with_locked_audio(raw_paths, timeline, srt_path)
        if not ONLY_IDS:
            build_qa_9frames()
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
