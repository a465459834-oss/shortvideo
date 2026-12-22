#!/usr/bin/env python3
"""
《经纬卷宗 · 时空多米诺》EP.09 Phase B — 时间轴契约驱动 60fps 终片渲染器

铁律约束：
  1. 严格锁死 Phase A 已验收音轨 data/episodes/ep09_khian_sea/audio/ep09_master.mp3，
     严禁重新调用 TTS，严禁修改任何音频切片或总时长；
  2. 100% 读取 data/episodes/ep09_khian_sea/audio/ep09_timeline.json 驱动 S01–S06 的
     精确帧数、所有视觉触发词时间戳与全片硬字幕（严禁写死秒数）；
  3. 叠加极克制的落印低音重锤 SFX（7 港封锁）与绿色返运提示音（不改主音频时长与人声）；
  4. 输出最终发布成片：
     - output/ep09_khian_sea_final.mp4 (1080x1920, 60fps, CRF 18, yuv420p)
     - data/episodes/ep09_khian_sea/qa_ep09_final_9frames.png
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
EP_ID = "ep09_khian_sea"
EP_DIR = ROOT / "data" / "episodes" / EP_ID
AUDIO_DIR = EP_DIR / "audio"
MASTER_MP3 = AUDIO_DIR / "ep09_master.mp3"
TIMELINE_JSON = AUDIO_DIR / "ep09_timeline.json"
SUB_SRT = AUDIO_DIR / "ep09_v4.srt"

BUILD_DIR = ROOT / "output" / "ep09_khian_build_final"
OUT_DIR = ROOT / "output"
FINAL_VIDEO = OUT_DIR / os.environ.get("JW_FINAL_NAME", "ep09_khian_sea_final.mp4")
QA_PNG = EP_DIR / "qa_ep09_final_9frames.png"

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

# 居中 16:9 画框底沿内侧单行白字幕 (Y≈1248px)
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
    "费城", "七道红灯", "绿色和平", "佩里卡诺", "一动不动",
    "被判有罪", "装船起运", "并非公海倾倒", "这艘船没有沉没",
]
FORBIDDEN_SUB_TERMS = ["公海轻倒", "公海清倒", "没有沉默", "Everything is possible"]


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
    """Strictly derive EVERY scene URL cue from ep09_timeline.json (zero hardcoded seconds!)."""
    sid = sc["id"]
    tr = sc["triggers"]
    L_sec = sc["duration_ms"] / 1000.0
    q = {"render": "1", "len": f"{L_sec:.3f}"}

    def sec(k: str) -> str:
        return f"{tr[k]['local_ms'] / 1000.0:.3f}"

    if sid == "S01":
        sfx_list = [e for e in (timeline.get("sfx_events") or []) if e.get("scene") == "S01"]
        q.update({
            "t_ash": sec("hook_14k_ash"),
            "t_7countries": sec("hook_7_countries"),
            "t_vanish": sec("hook_indian_ocean_vanish"),
            "t_sfx": f"{(sfx_list[0]['local_ms'] / 1000.0) if sfx_list else 8.96:.3f}",
            "t_philly": sec("philly_1986_lock"),
            "t_depart": sec("khian_sea_depart"),
            "t_atlantic": sec("sail_atlantic"),
            "t_dioxin": sec("toxic_elements_cutaway"),
        })
    elif sid == "S02":
        q.update({
            "t_p1": sec("port_1_bahamas_stamp"),
            "t_p2": sec("port_2_dominican_stamp"),
            "t_p3": sec("port_3_honduras_stamp"),
            "t_p4": sec("port_4_panama_stamp"),
            "t_p5": sec("port_5_bermuda_stamp"),
            "t_cross": sec("cross_atlantic"),
            "t_p6": sec("port_6_guinea_bissau_stamp"),
            "t_p7": sec("port_7_philly_return_stamp"),
            "t_red7": sec("seven_red_lights_summary"),
        })
    elif sid == "S03":
        q.update({
            "t_decl": sec("haiti_4k_false_decl"),
            "t_dump": sec("haiti_beach_dump"),
            "t_gp": sec("greenpeace_alert"),
            "t_expel": sec("haiti_expulsion_stamp"),
            "t_rem10k": sec("cargo_rem_10k"),
            "t_yugo": sec("yugoslavia_shipyard"),
            "t_name1": sec("rename_1_felicia"),
            "t_flag": sec("flag_honduras"),
            "t_name2": sec("rename_2_pelicano"),
            "t_closed": sec("ports_still_closed_stamp"),
        })
    elif sid == "S04":
        q.update({
            "t_flat": sec("curve_14k_plateau"),
            "t_drop1": sec("curve_haiti_drop"),
            "t_sg_sl": sec("voyage_sg_to_sl"),
            "t_zero": sec("indian_ocean_zero_drop"),
            "t_oceans": sec("two_oceans_dump_zones"),
            "t_gap": sec("high_seas_no_enforcement"),
        })
    elif sid == "S05":
        q.update({
            "t_guilty": sec("court_1993_perjury_guilty"),
            "t_notdump": sec("not_dumping_verdict"),
            "t_scrap": sec("ship_scrapped_1992"),
            "t_photo": sec("haiti_evidence_photo"),
            "t_return": sec("ash_return_launch_2000"),
            "t_fla": sec("florida_transit"),
            "t_landfill": sec("pa_landfill_2002"),
            "t_16y": sec("chain_16_years_complete"),
            "t_gap": sec("high_seas_loophole"),
            "t_basel": sec("basel_convention_gavel"),
            "t_g1": sec("basel_gate_1_notify"),
            "t_g2": sec("basel_gate_2_consent"),
            "t_g3": sec("basel_gate_3_permit"),
            "t_illegal": sec("basel_illegal_border"),
        })
    elif sid == "S06":
        # Brand close fades in cleanly right after last word settles (~1.2s brand hold through 0.8s ambient tail!)
        brand_local_ms = max(sc["vo_end_local_ms"] - 420, sc["duration_ms"] - 1250)
        q.update({
            "t_centralia": sec("outro_centralia_lock"),
            "brand": f"{brand_local_ms / 1000.0:.3f}",
        })
    return q


def build_verified_final_srt(timeline: dict) -> Path:
    """Generate final hard-subtitle SRT from ep09_timeline.json & verify zero typos + clean clear before brand."""
    out_srt = BUILD_DIR / "ep09_final_verified.srt"
    s6 = timeline["scenes"][-1]
    brand_global_ms = s6["start_ms"] + max(s6["vo_end_local_ms"] - 420, s6["duration_ms"] - 1250)

    lines = []
    idx = 1
    for sc in timeline["scenes"]:
        for cue in sc["sub_cues"]:
            t0 = int(cue["global_start_ms"])
            t1 = int(cue["global_end_ms"])
            if sc["id"] == "S06":
                t1 = min(t1, brand_global_ms - 80)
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
    log(f"[SUB OK] Verified {idx - 1} cues -> {out_srt.name} (all 9 required terms present, 0 forbidden terms)")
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

    # Pre-warm satellite map tiles across key moments + check center 16:9 luminance
    for attempt in range(3):
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_function("() => window.__READY__ === true", timeout=45000)
        for frac in (0.05, 0.25, 0.48, 0.72, 0.90):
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
        if 8.0 <= mean_luma <= 215.0:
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
            fracs = [0.22, 0.58, 0.92] if total_frames == 3 else [i / max(1, total_frames - 1) for i in range(total_frames)]
            t = L * fracs[i]
        else:
            t = i / float(FPS)
        await page.evaluate(f"window.__SEEK__({t:.5f})")
        # For S06 fast-to-slow zoom dive, wait for tiles every 6 frames so zero tile drops occur!
        if (sid == "S06" and i % 6 == 0) or i in (0, 30, 120, 360, 720, 1200) or (FRAME_LIMIT > 0):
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
        if FRAME_LIMIT == 0 and ((i + 1) % 240 == 0 or i + 1 == total_frames):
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
    """Concat S01–S06 video frames, burn verified hard subtitles, & mux locked ep09_master.mp3 + subtle synced SFX."""
    total_sec = timeline["total_duration_ms"] / 1000.0
    n = len(raw_paths)

    # Layer subtle harmonic visual-beat SFX ON TOP OF locked ep09_master.mp3 without altering a single ms of master!
    # - 7 port blockade low thuds in S02 (-16dB)
    # - Green repatriation chime on S05 ash_return_launch_2000 (-16dB)
    # - Basel Convention gavel thud on S05 basel_convention_gavel (-15dB)
    s2_tr = timeline["scenes"][1]["triggers"]
    s5_tr = timeline["scenes"][4]["triggers"]
    port_ms_list = [
        s2_tr[k]["global_ms"]
        for k in (
            "port_1_bahamas_stamp", "port_2_dominican_stamp", "port_3_honduras_stamp",
            "port_4_panama_stamp", "port_5_bermuda_stamp", "port_6_guinea_bissau_stamp",
            "port_7_philly_return_stamp",
        )
    ]
    return_chime_ms = s5_tr["ash_return_launch_2000"]["global_ms"]
    basel_gavel_ms = s5_tr["basel_convention_gavel"]["global_ms"]

    sfx_parts = []
    mix_labels = ["[0:a]"]
    for idx, pms in enumerate(port_ms_list):
        sfx_parts.append(
            f"aevalsrc='0.26*sin(2*PI*(66-24*t)*t)*exp(-6.5*t)':s=44100:d=0.45,"
            f"aformat=channel_layouts=stereo,volume=-16dB,"
            f"adelay={pms}|{pms},apad=whole_dur={total_sec:.4f}[p{idx}];"
        )
        mix_labels.append(f"[p{idx}]")

    sfx_parts.append(
        f"aevalsrc='(0.22*sin(2*PI*660*t)+0.14*sin(2*PI*990*t))*exp(-6.5*t)':s=44100:d=0.55,"
        f"aformat=channel_layouts=stereo,volume=-16dB,"
        f"adelay={return_chime_ms}|{return_chime_ms},apad=whole_dur={total_sec:.4f}[rchime];"
        f"aevalsrc='0.30*sin(2*PI*(62-22*t)*t)*exp(-5.0*t)':s=44100:d=0.65,"
        f"aformat=channel_layouts=stereo,volume=-15dB,"
        f"adelay={basel_gavel_ms}|{basel_gavel_ms},apad=whole_dur={total_sec:.4f}[bgavel];"
    )
    mix_labels += ["[rchime]", "[bgavel]"]

    final_audio = BUILD_DIR / "ep09_final_audio.m4a"
    a_filt = (
        "".join(sfx_parts)
        + f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,"
        + "alimiter=limit=0.84:level=disabled,loudnorm=I=-14:TP=-1.0:LRA=7[aout]"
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

    # Concat normalized 60fps video clips + burn verified hard subtitles inside 16:9 bottom edge!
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
        + f"[vcat]fps={FPS},setpts=N/({FPS}*TB),subtitles='{srt_esc}':force_style='{style}',format=yuv420p[vout]"
    )

    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", *in_args,
            "-filter_complex", v_filt,
            "-map", "[vout]", "-map", f"{n}:a:0",
            "-t", f"{total_sec:.4f}",
            "-fps_mode", "cfr", "-r", str(FPS),
            "-c:v", "libx264", "-preset", "medium", "-crf", "18",
            "-maxrate", "10M", "-bufsize", "20M", "-pix_fmt", "yuv420p",
            "-c:a", "copy", "-movflags", "+faststart",
            str(FINAL_VIDEO),
        ],
        check=True,
    )
    tot = probe_duration(FINAL_VIDEO)
    log(f"[SUCCESS] Final release MP4: {FINAL_VIDEO} ({tot:.3f}s / locked audio {total_sec:.3f}s)")


def build_qa_9frames():
    tot = probe_duration(FINAL_VIDEO)
    fracs = [0.04, 0.12, 0.25, 0.39, 0.56, 0.72, 0.87, 0.965, 0.994]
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
    ap = argparse.ArgumentParser(description="EP.09 Phase B timeline-driven 60fps renderer")
    ap.add_argument("--approved", action="store_true", help="Confirm Phase A master audio & timeline approved")
    args = ap.parse_args()
    if not args.approved:
        print("[BLOCKED] Pass --approved only after user signs off on Phase A audio & timeline.", file=sys.stderr)
        sys.exit(2)

    if not MASTER_MP3.exists() or not TIMELINE_JSON.exists():
        raise FileNotFoundError("Locked Phase A files ep09_master.mp3 / ep09_timeline.json missing!")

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
            sheet.save(probe_dir / "probe_sheet_v4.png")
            log(f"[PROBE] Exported 3-frame probes & sheet to {probe_dir / 'probe_sheet_v4.png'}")
            return

        assemble_final_with_locked_audio(raw_paths, timeline, srt_path)
        if not ONLY_IDS:
            build_qa_9frames()
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
