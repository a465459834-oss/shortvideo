#!/usr/bin/env python3
"""
《经纬卷宗 · 时空多米诺》EP.08 全新海洋工程雷达与流体力学风 60fps 终片渲染器
锁死已验收音轨 ep08_master.mp3 与 ep08_timeline.json（严禁重新合成音频），
输出 anomaly-coordinates/output/ep08_suez_redesign_final.mp4 与 qa_ep08_redesign_9frames.png。
"""
import argparse
import asyncio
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

ROOT = Path(__file__).resolve().parent.parent
EP_ID = "ep08_suez_ever_given"
EP_DIR = ROOT / "data" / "episodes" / EP_ID
AUDIO_DIR = EP_DIR / "audio"
MASTER_MP3 = AUDIO_DIR / "ep08_master.mp3"
TIMELINE_JSON = AUDIO_DIR / "ep08_timeline.json"

BUILD_DIR = ROOT / "output" / "ep08_suez_build_master30"
OUT_DIR = ROOT / "output"
FINAL_VIDEO = OUT_DIR / os.environ.get("JW_FINAL_NAME", "ep08_suez_master_final.mp4")
QA_PNG = EP_DIR / "qa_ep08_suez_master_final_9frames.png"

BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

# 强制恒定 30fps 逐帧精确采样，彻底根治全局抽帧感与掉帧重复！
FPS = 30
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

FRAME_LIMIT = int(os.environ.get("JW_FRAME_LIMIT", "0"))
FORCE = os.environ.get("JW_FORCE", "") == "1"
FORCE_IDS = {s.strip() for s in os.environ.get("JW_FORCE_IDS", "").split(",") if s.strip()}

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

SCENE_HTML_MAP = {
    "S01": "radar_s01.html",
    "S02": "radar_s02.html",
    "S03": "radar_s03.html",
    "S04": "radar_s04.html",
    "S05": "radar_s05.html",
    "S06": "radar_s06.html",
}

REQUIRED_SUB_TERMS = [
    "最南端单向深槽", "身长400米", "岸壁效应", "低压区像磁铁一样", "东岸砂岩",
    "剥离87%阻力", "“基安海号”毒灰船", "4亿美元", "193公里", "205米宽",
    "15艘满载巨轮", "38%", "422艘", "576亿美元", "6,500公里", "46厘米",
]
FORBIDDEN_SUB_TERMS = [
    "燒", "運河", "噸", "超級", "窄縫", "供應鏈", "富航", "四时节",
    "盐安海号", "像深槽", "深长", "暗壁", "趋向磁铁", "沙眼", "玻璃",
]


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
    sid = sc["id"]
    tr = sc["triggers"]
    L_sec = sc["duration_ms"] / 1000.0
    q = {"render": "1", "len": f"{L_sec:.3f}"}

    def sec(k: str, fallback: float = 1.0) -> str:
        return f"{tr[k]['local_ms'] / 1000.0:.3f}" if k in tr else f"{fallback:.3f}"

    if sid == "S01":
        q.update({"t_lock": sec("hook_lock", 2.0), "t_trade": sec("hook_trade", 4.6), "t_400m": sec("hook_400m", 7.4), "t_oil": sec("hook_oil", 10.0), "t_205": sec("hook_205m", 12.6)})
    elif sid == "S02":
        q.update({"t_193": sec("canal_193", 1.2), "t_bitter": sec("bitter_lake", 4.0), "t_single": sec("single_lane", 6.4), "t_205": sec("width_205", 8.2), "t_400": sec("ship_400", 11.0), "t_15": sec("convoy_15", 13.8)})
    elif sid == "S03":
        q.update({"t_wind": sec("storm_40kn", 1.5), "t_speed": sec("speed_13kn", 3.6), "t_bank": sec("bank_suction", 5.8), "t_vel": sec("vel_38", 8.0), "t_yaw": sec("yaw_wind", 11.2), "t_stuck": sec("bow_stuck", 13.5)})
    elif sid == "S04":
        q.update({"t_369": sec("day3_369", 5.2), "t_422": sec("day6_422", 9.0), "t_96": sec("daily_96", 13.0), "t_576": sec("total_576", 16.0), "t_cape": sec("detour_cape", 22.0), "t_6500": sec("detour_6500", 25.0)})
    elif sid == "S05":
        q.update({"t_dredge": sec("dredge_87", 9.0), "t_ballast": sec("ballast_9000", 15.0), "t_moon": sec("supermoon_46", 19.5), "t_tugs": sec("tugs_14", 24.5), "t_free": sec("refloated", 27.5)})
    elif sid == "S06":
        brand_local_ms = max(sc["vo_end_local_ms"] + 80, sc["duration_ms"] - 1750)
        q.update({"t_chain": sec("verdict_chain", 6.0), "t_stop": sec("verdict_stop", 11.0), "t_next": sec("outro_next", 14.0), "t_carib": sec("outro_carib", 16.0), "t_ash": sec("outro_ash", 20.0), "brand": f"{brand_local_ms / 1000.0:.3f}"})
    return q


def build_verified_srt(timeline: dict) -> Path:
    out_srt = BUILD_DIR / "ep08_redesign_verified.srt"
    s6 = timeline["scenes"][-1]
    brand_global_ms = s6["start_ms"] + max(s6["vo_end_local_ms"] + 80, s6["duration_ms"] - 1750)

    lines, idx = [], 1
    for sc in timeline["scenes"]:
        for cue in sc["sub_cues"]:
            t0, t1 = int(cue["global_start_ms"]), int(cue["global_end_ms"])
            if sc["id"] == "S06":
                t1 = min(t1, brand_global_ms - 200)
            if t1 <= t0 + 80:
                continue
            lines += [str(idx), f"{fmt_srt(t0)} --> {fmt_srt(t1)}", cue["text"], ""]
            idx += 1

    content = "\n".join(lines)
    for req in REQUIRED_SUB_TERMS:
        if req not in content:
            raise AssertionError(f"Missing required subtitle term: {req!r}")
    for bad in FORBIDDEN_SUB_TERMS:
        if bad in content:
            raise AssertionError(f"Forbidden subtitle term found: {bad!r}")
    out_srt.write_text(content, encoding="utf-8")
    log(f"[SUB OK] Verified {idx - 1} cues -> {out_srt.name} (all {len(REQUIRED_SUB_TERMS)} required terms present, 0 forbidden terms)")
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

    rel_html = SCENE_HTML_MAP[sid]
    url = f"http://127.0.0.1:{port}/data/episodes/{EP_ID}/{rel_html}?{urlencode(q)}"
    L = sc["duration_ms"] / 1000.0
    total_frames = FRAME_LIMIT if FRAME_LIMIT > 0 else int(round(L * FPS))
    log(f"[RENDER] {sid} ({sc['code']}) · {L:.3f}s ({total_frames} frames) -> {rel_html}")

    for attempt in range(3):
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_function("() => window.__READY__ === true", timeout=45000)
        for frac in (0.04, 0.22, 0.45, 0.68, 0.88):
            await page.evaluate(f"window.__SEEK__({L * frac:.4f})")
            await page.evaluate("window.__WAIT_TILES__(15000)")
            await page.wait_for_timeout(300)
        await page.evaluate(f"window.__SEEK__({L * 0.45:.4f})")
        await page.evaluate("window.__WAIT_TILES__(8000)")
        await page.wait_for_timeout(300)
        chk_buf = await page.screenshot(type="jpeg", quality=75)
        im = Image.open(io.BytesIO(chk_buf)).convert("L").crop((60, 680, 1020, 1240))
        px = list(im.get_flattened_data()) if hasattr(im, "get_flattened_data") else list(im.getdata())
        mean_luma = sum(px) / max(1, len(px))
        if 12.0 <= mean_luma <= 215.0:
            break
        log(f"  [RETRY] {sid} tiles not ready (luma={mean_luma:.1f}), retry {attempt+1}/3")
        await page.wait_for_timeout(2000)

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
            fracs = [0.22, 0.58, 0.90] if total_frames == 3 else [i / max(1, total_frames - 1) for i in range(total_frames)]
            t = L * fracs[i]
        else:
            t = i / float(FPS)
        await page.evaluate(f"window.__SEEK__({t:.5f})")
        if i in (0, 30, 120, 360, 720, 1200, 1800) or (FRAME_LIMIT > 0):
            await page.evaluate("window.__WAIT_TILES__(3000)")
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
        if FRAME_LIMIT == 0 and ((i + 1) % 300 == 0 or i + 1 == total_frames):
            el = time.time() - t_start
            avg = el / (i + 1) * 1000
            eta = (total_frames - i - 1) * (el / (i + 1)) / 60.0
            log(f"    {sid} {i+1}/{total_frames} t={t:.2f}s avg {avg:.0f}ms | ETA {eta:.1f}min")

    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg pipe failed for {sid}")
    if errors:
        raise RuntimeError(f"{sid}: JS render error(s): {errors[:3]}")
    log(f"  [OK] {sid} rendered in {time.time()-t_start:.1f}s")
    return raw_mp4


def assemble_final(raw_paths: list[Path], timeline: dict, srt_path: Path):
    total_sec = timeline["total_duration_ms"] / 1000.0
    n = len(raw_paths)

    s3_tr = timeline["scenes"][2]["triggers"]
    s5_tr = timeline["scenes"][4]["triggers"]
    s6_tr = timeline["scenes"][5]["triggers"]
    stuck_ms = s3_tr["bow_stuck"]["global_ms"]
    free_ms  = s5_tr["refloated"]["global_ms"]
    arch_sfx_ms = max(0, s6_tr["outro_next"]["global_ms"] - 800)

    final_audio = BUILD_DIR / "ep08_redesign_audio.m4a"
    a_filt = (
        f"aevalsrc='0.28*sin(2*PI*(62-22*t)*t)*exp(-6.0*t)':s=44100:d=0.50,"
        f"aformat=channel_layouts=stereo,volume=-16dB,adelay={stuck_ms}|{stuck_ms},apad=whole_dur={total_sec:.4f}[sfx_stuck];"
        f"aevalsrc='0.26*sin(2*PI*(72+18*t)*t)*exp(-5.0*t)':s=44100:d=0.55,"
        f"aformat=channel_layouts=stereo,volume=-16dB,adelay={free_ms}|{free_ms},apad=whole_dur={total_sec:.4f}[sfx_free];"
        f"aevalsrc='0.24*sin(2*PI*(95-35*t)*t)*exp(-8.0*t)+0.10*sin(2*PI*980*t)*exp(-14.0*t)':s=44100:d=0.45,"
        f"aformat=channel_layouts=stereo,volume=-15dB,adelay={arch_sfx_ms}|{arch_sfx_ms},apad=whole_dur={total_sec:.4f}[sfx_arch];"
        f"[0:a][sfx_stuck][sfx_free][sfx_arch]amix=inputs=4:duration=first:normalize=0,"
        f"alimiter=limit=0.84:level=disabled,loudnorm=I=-14:TP=-1.0:LRA=7[aout]"
    )
    subprocess.run(
        [FFMPEG, "-y", "-v", "error", "-i", str(MASTER_MP3), "-filter_complex", a_filt,
         "-map", "[aout]", "-t", f"{total_sec:.4f}", "-ar", "44100", "-ac", "2", "-c:a", "aac", "-b:a", "192k", str(final_audio)],
        check=True,
    )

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

    in_args = [x for p in raw_paths for x in ("-i", str(p))] + ["-i", str(final_audio)]
    v_norm = "".join(f"[{i}:v]setpts=PTS-STARTPTS,fps={FPS},settb=1/30000,format=yuv420p[v{i}];" for i in range(n))
    c_in = "".join(f"[v{i}]" for i in range(n))
    v_filt = v_norm + f"{c_in}concat=n={n}:v=1:a=0[vcat];[vcat]subtitles='{srt_esc}':force_style='{style}',format=yuv420p[vout]"

    subprocess.run(
        [FFMPEG, "-y", "-v", "error", *in_args, "-filter_complex", v_filt,
         "-map", "[vout]", "-map", f"{n}:a:0", "-t", f"{total_sec:.4f}",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-maxrate", "10M", "-bufsize", "20M", "-pix_fmt", "yuv420p",
         "-c:a", "copy", "-movflags", "+faststart", str(FINAL_VIDEO)],
        check=True,
    )
    tot = probe_duration(FINAL_VIDEO)
    log(f"[SUCCESS] Redesigned EP.08 MP4: {FINAL_VIDEO} ({tot:.3f}s / locked audio {total_sec:.3f}s)")


def build_qa_9frames():
    tot = probe_duration(FINAL_VIDEO)
    fracs = [0.05, 0.16, 0.28, 0.41, 0.54, 0.68, 0.80, 0.94, 0.994]
    frames = []
    for idx, f in enumerate(fracs):
        ts = max(0.05, min(tot - 0.12, tot * f))
        fp = BUILD_DIR / f"qa9_{idx}.png"
        subprocess.run([FFMPEG, "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(FINAL_VIDEO), "-vframes", "1", "-vf", "scale=360:640", str(fp)], check=True)
        frames.append(fp)
    inp = [x for fp in frames for x in ("-i", str(fp))]
    filt = "[0:v][1:v][2:v]hstack=inputs=3[r1];[3:v][4:v][5:v]hstack=inputs=3[r2];[6:v][7:v][8:v]hstack=inputs=3[r3];[r1][r2][r3]vstack=inputs=3"
    subprocess.run([FFMPEG, "-y", "-v", "error", *inp, "-filter_complex", filt, str(QA_PNG)], check=True)
    log(f"[QA] 9-frame contact sheet: {QA_PNG}")


async def main():
    ap = argparse.ArgumentParser(description="EP.08 Marine Radar & Fluid Dynamics 60fps Renderer")
    ap.add_argument("--approved", action="store_true", help="Confirm locked Phase A audio")
    args = ap.parse_args()
    if not args.approved:
        print("[BLOCKED] Pass --approved to render with locked ep08_master.mp3.", file=sys.stderr)
        sys.exit(2)

    if not MASTER_MP3.exists() or not TIMELINE_JSON.exists():
        raise FileNotFoundError("Locked Phase A files ep08_master.mp3 / ep08_timeline.json missing!")

    timeline = json.loads(TIMELINE_JSON.read_text(encoding="utf-8"))
    srt_path = build_verified_srt(timeline)
    scenes = timeline["scenes"]
    q_map = {sc["id"]: build_query_from_timeline(sc) for sc in scenes}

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
                except Exception as exc:
                    log(f"[BROWSER] channel={ch or 'bundled'} unavailable: {exc}")
            if browser is None:
                raise RuntimeError("No Chromium browser available")
            page = await browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            for sc in scenes:
                raw_paths.append(await render_scene_raw(page, port, sc, q_map[sc["id"]]))
            await browser.close()

        if FRAME_LIMIT > 0:
            probe_dir = BUILD_DIR / "probe"
            probe_dir.mkdir(exist_ok=True)
            for sc, rp in zip(scenes, raw_paths):
                subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(rp), str(probe_dir / f"{sc['id']}_%02d.png")], check=True)
            sheet_imgs = [[Image.open(probe_dir / f"{sc['id']}_{k:02d}.png").resize((360, 640)) for k in (1, 2, 3)] for sc in scenes]
            sheet = Image.new("RGB", (360 * 3, 640 * len(sheet_imgs)), (4, 10, 20))
            for ri, rimgs in enumerate(sheet_imgs):
                for ci, im in enumerate(rimgs):
                    sheet.paste(im, (ci * 360, ri * 640))
            sheet.save(probe_dir / "probe_sheet_redesign.png")
            log(f"[PROBE] Exported 3-frame probes & sheet to {probe_dir / 'probe_sheet_redesign.png'}")
            return

        assemble_final(raw_paths, timeline, srt_path)
        build_qa_9frames()
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
