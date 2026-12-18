#!/usr/bin/env python3
"""
《经纬卷宗 · 时空多米诺》EP.12（第一季收官集《中亚咸海》）Phase B — 时间轴驱动 60fps 防抖渲染器

铁律约束：
  1. 严格锁死 Phase A 已验收音轨 data/episodes/ep12_aral_sea/audio/ep12_master.mp3；
  2. 100% 读取 ep12_timeline.json 驱动 S01–S06 精确帧数、触发词时间与纯简体硬字幕；
  3. 叠加克制的落子低频音效（1960s 引水渠切入 / 生命线切断印章 / 2005 科卡拉尔大坝合龙），
     末端强制挂载 amix normalize=0 + alimiter + loudnorm=I=-14:TP=-1.0:LRA=7；
  4. 输出最终成片：
     - output/ep12_aral_sea_final.mp4 (1080x1920, 60fps, CRF 18, yuv420p)
     - data/episodes/ep12_aral_sea/qa_ep12_final_9frames.png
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
EP_ID = "ep12_aral_sea"
EP_DIR = ROOT / "data" / "episodes" / EP_ID
AUDIO_DIR = EP_DIR / "audio"
MASTER_MP3 = AUDIO_DIR / "ep12_master.mp3"
TIMELINE_JSON = AUDIO_DIR / "ep12_timeline.json"

BUILD_DIR = ROOT / "output" / "ep12_aral_build_final"
OUT_DIR = ROOT / "output"
FINAL_VIDEO = OUT_DIR / os.environ.get("JW_FINAL_NAME", "ep12_aral_sea_final.mp4")
QA_PNG = EP_DIR / "qa_ep12_final_9frames.png"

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

SCENE_HTML_MAP = {
    "S01": "map_v4_s01.html",
    "S02": "map_v4_s02.html",
    "S03": "map_v4_s03.html",
    "S04": "map_v4_s04.html",
    "S05": "map_v4_s05.html",
    "S06": "map_v4_s06.html",
}

REQUIRED_SUB_TERMS = [
    "中亚咸海",
    "只剩一成",
    "阿姆河",
    "锡尔河",
    "拦腰裂成南北两半",
    "28,687平方公里",
    "阿拉尔库姆沙漠",
    "穆伊纳克港",
    "阿拉尔斯克港",
    "荒漠船坟场",
    "科卡拉尔大坝",
    "俄罗斯科拉半岛",
    "12,262米",
]
FORBIDDEN_SUB_TERMS = [
    "只剩一层", "咸海消失四十年整", "钻到了地幔", "打通地球", "罗罗斯", "克拉半岛",
    "Everything is possible",
]
TRADITIONAL_ONLY_CHARS = "國線鎮錯駐陣專廳圖書館員條約塊對這與點實則還從樣萬兩際門開處發黃氣納壩鹹"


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


def build_query_from_timeline(sc: dict, timeline: dict) -> dict:
    sid = sc["id"]
    tr = sc["triggers"]
    L_sec = sc["duration_ms"] / 1000.0
    q = {"render": "1", "len": f"{L_sec:.3f}"}

    def sec(k: str, fallback: float = 1.0) -> str:
        if k in tr:
            return f"{tr[k]['local_ms'] / 1000.0:.3f}"
        return f"{fallback:.3f}"

    if sid == "S01":
        sfx_list = [e for e in (timeline.get("sfx_events") or []) if e.get("scene") == "S01"]
        q.update({
            "t_shrink": sec("hook_shrink_10pct", 9.2),
            "t_ships": sec("hook_desert_ships", 12.6),
            "t_sfx": f"{(sfx_list[0]['global_ms'] / 1000.0) if sfx_list else 17.4:.3f}",
        })
    elif sid == "S02":
        q.update({
            "t_lock": sec("aral_lock", 6.2),
            "t_rivers": sec("two_rivers", 15.0),
            "t_divert": sec("divert_1960s", 19.6),
            "t_cut": sec("lifeline_cut", 32.0),
        })
    elif sid == "S03":
        q.update({
            "t_1987": sec("split_1987", 3.4),
            "t_1998": sec("area_1998", 9.2),
            "t_2007": sec("remnant_2007", 15.8),
            "t_2014": sec("aralkum_2014", 22.0),
            "t_sal": sec("salinity_30", 30.2),
        })
    elif sid == "S04":
        q.update({
            "t_moynaq": sec("moynaq_port", 6.4),
            "t_aralsk": sec("aralsk_15km", 16.5),
            "t_grave": sec("ship_graveyard", 23.0),
        })
    elif sid == "S05":
        q.update({
            "t_dam": sec("dam_2005", 7.0),
            "t_rebound": sec("area_rebound", 18.5),
            "t_sal8": sec("salinity_8g", 29.5),
            "t_fish": sec("fish_24_return", 33.5),
        })
    elif sid == "S06":
        # Exact zero-ghosting brand close:
        #   - Eyebrow reveals Season 2 only when archive buffer ends / next file starts (ZERO premature spoiler!)
        #   - Cards + map + subtitles reach opacity=0 at L - 2.00s -> 0.20s pure black -> 1.80s independent 时空多米诺 brand!
        t_next_s = float(sec("outro_next_file", 12.0))
        t_reveal_s = max(0.0, t_next_s - 0.40)
        t_clear_s = max(t_next_s + 6.0, L_sec - 2.00)
        t_brand_s = t_clear_s + 0.20
        q.update({
            "t_next": f"{t_next_s:.3f}",
            "t_reveal": f"{t_reveal_s:.3f}",
            "t_kola": sec("outro_kola_lock", 15.6),
            "t_temp": sec("outro_temp_180", 22.8),
            "t_clear": f"{t_clear_s:.3f}",
            "brand": f"{t_brand_s:.3f}",
        })
    return q


def build_verified_final_srt(timeline: dict) -> Path:
    out_srt = BUILD_DIR / "ep12_final_verified.srt"
    s6 = timeline["scenes"][-1]
    t_clear_global_ms = int(s6["start_ms"] + max(0, s6["duration_ms"] - 2050))

    lines = []
    idx = 1
    for sc in timeline["scenes"]:
        for cue in sc["sub_cues"]:
            t0 = int(cue["global_start_ms"])
            t1 = int(cue["global_end_ms"])
            txt = cue["text"]
            if sc["id"] == "S06":
                t1 = min(t1, t_clear_global_ms)
            if t1 <= t0 + 80:
                continue
            lines += [str(idx), f"{fmt_srt(t0)} --> {fmt_srt(t1)}", txt, ""]
            idx += 1

    content = "\n".join(lines)
    try:
        import zhconv
        if zhconv.convert(content, "zh-cn") != content:
            raise AssertionError("Detected Traditional Chinese in SRT via zhconv!")
    except ImportError:
        pass
    found_trad = [ch for ch in TRADITIONAL_ONLY_CHARS if ch in content]
    if found_trad:
        raise AssertionError(f"Traditional Chinese char(s) detected in SRT: {found_trad}")
    for req in REQUIRED_SUB_TERMS:
        if req not in content:
            raise AssertionError(f"Missing required subtitle term: {req!r}")
    for bad in FORBIDDEN_SUB_TERMS:
        if bad in content:
            raise AssertionError(f"Forbidden subtitle term found: {bad!r}")

    out_srt.write_text(content, encoding="utf-8")
    log(f"[SUB OK] Verified {idx - 1} pure Simplified Chinese cues -> {out_srt.name} (all {len(REQUIRED_SUB_TERMS)} terms present, 0 forbidden/Traditional)")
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
        await page.evaluate(f"window.__SEEK__({L * 0.45:.4f})")
        await page.wait_for_timeout(200)
        chk_buf = await page.screenshot(type="jpeg", quality=75)
        im = Image.open(io.BytesIO(chk_buf)).convert("L").crop((60, 680, 1020, 1240))
        px = list(im.get_flattened_data()) if hasattr(im, "get_flattened_data") else list(im.getdata())
        mean_luma = sum(px) / max(1, len(px))
        if 12.0 <= mean_luma <= 220.0:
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
            fracs = [0.18, 0.56, 0.90] if total_frames == 3 else [i / max(1, total_frames - 1) for i in range(total_frames)]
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


def assemble_final_with_locked_audio(raw_paths: list[Path], timeline: dict, srt_path: Path):
    total_sec = timeline["total_duration_ms"] / 1000.0
    n = len(raw_paths)

    # Layer subtle Iron Law 10 chessboard thud SFX ON TOP OF locked ep12_master.mp3!
    s2_tr = timeline["scenes"][1]["triggers"]
    s5_tr = timeline["scenes"][4]["triggers"]
    divert_ms = s2_tr["divert_1960s"]["global_ms"]
    cut_ms = s2_tr["lifeline_cut"]["global_ms"]
    dam_ms = s5_tr["dam_2005"]["global_ms"]

    final_audio = BUILD_DIR / "ep12_final_audio.m4a"
    a_filt = (
        f"aevalsrc='0.24*sin(2*PI*(86-28*t)*t)*exp(-9.0*t)':s=44100:d=0.40,"
        f"aformat=channel_layouts=stereo,volume=-16dB,adelay={divert_ms}|{divert_ms},apad=whole_dur={total_sec:.4f}[sfx_dv];"
        f"aevalsrc='0.30*sin(2*PI*(62-22*t)*t)*exp(-5.4*t)':s=44100:d=0.58,"
        f"aformat=channel_layouts=stereo,volume=-15dB,adelay={cut_ms}|{cut_ms},apad=whole_dur={total_sec:.4f}[sfx_ct];"
        f"aevalsrc='0.28*sin(2*PI*(78-24*t)*t)*exp(-6.0*t)':s=44100:d=0.55,"
        f"aformat=channel_layouts=stereo,volume=-15dB,adelay={dam_ms}|{dam_ms},apad=whole_dur={total_sec:.4f}[sfx_dm];"
        f"[0:a][sfx_dv][sfx_ct][sfx_dm]amix=inputs=4:duration=first:normalize=0,"
        f"alimiter=limit=0.84:level=disabled,loudnorm=I=-14:TP=-1.0:LRA=7[aout]"
    )
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", "-i", str(MASTER_MP3),
            "-filter_complex", a_filt,
            "-map", "[aout]", "-t", f"{total_sec:.4f}",
            "-ar", "44100", "-ac", "2", "-c:a", "aac", "-b:a", "192k",
            str(final_audio),
        ],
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

    in_args = []
    for p in raw_paths:
        in_args += ["-i", str(p)]
    in_args += ["-i", str(final_audio)]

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
            "-c:a", "copy", "-movflags", "+faststart",
            str(FINAL_VIDEO),
        ],
        check=True,
    )
    tot = probe_duration(FINAL_VIDEO)
    log(f"[SUCCESS] Final EP.12 MP4: {FINAL_VIDEO} ({tot:.3f}s / locked audio {total_sec:.3f}s)")


def build_qa_9frames():
    tot = probe_duration(FINAL_VIDEO)
    fracs = [0.05, 0.14, 0.25, 0.38, 0.54, 0.68, 0.84, 0.955, 0.994]
    frames = []
    for idx, f in enumerate(fracs):
        ts = max(0.05, min(tot - 0.10, tot * f))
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
    ap = argparse.ArgumentParser(description="EP.12 Phase B timeline-driven 60fps renderer")
    ap.add_argument("--approved", action="store_true", help="Confirm Phase A master audio & timeline approved")
    args = ap.parse_args()
    if not args.approved:
        print("[BLOCKED] Pass --approved only after user signs off on Phase A audio & timeline.", file=sys.stderr)
        sys.exit(2)

    if not MASTER_MP3.exists() or not TIMELINE_JSON.exists():
        raise FileNotFoundError("Locked Phase A files ep12_master.mp3 / ep12_timeline.json missing!")

    timeline = json.loads(TIMELINE_JSON.read_text(encoding="utf-8"))
    srt_path = build_verified_final_srt(timeline)

    scenes = timeline["scenes"]
    render_scenes = [sc for sc in scenes if (not ONLY_IDS) or (sc["id"] in ONLY_IDS)]
    q_map = {sc["id"]: build_query_from_timeline(sc, timeline) for sc in render_scenes}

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
            for sc in render_scenes:
                raw_paths.append(await render_scene_raw(page, port, sc, q_map[sc["id"]]))
            await browser.close()

        if FRAME_LIMIT > 0:
            probe_dir = BUILD_DIR / "probe"
            probe_dir.mkdir(exist_ok=True)
            for sc, rp in zip(render_scenes, raw_paths):
                subprocess.run(
                    [FFMPEG, "-y", "-v", "error", "-i", str(rp), str(probe_dir / f"{sc['id']}_%02d.png")],
                    check=True,
                )
            sheet_imgs = [
                [Image.open(probe_dir / f"{sc['id']}_{k:02d}.png").resize((360, 640)) for k in (1, 2, 3)]
                for sc in render_scenes
            ]
            sheet = Image.new("RGB", (360 * 3, 640 * len(sheet_imgs)), (5, 7, 11))
            for ri, rimgs in enumerate(sheet_imgs):
                for ci, im in enumerate(rimgs):
                    sheet.paste(im, (ci * 360, ri * 640))
            sheet.save(probe_dir / "probe_sheet_ep12.png")
            log(f"[PROBE] Exported 3-frame probes & sheet to {probe_dir / 'probe_sheet_ep12.png'}")
            return

        assemble_final_with_locked_audio(raw_paths, timeline, srt_path)
        if not ONLY_IDS:
            build_qa_9frames()
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
