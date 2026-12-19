#!/usr/bin/env python3
"""
《经纬卷宗 · 时空多米诺》S02 EP.01（科拉超深钻孔）Phase B — 反PPT动态分镜 60fps 终片渲染器

铁律约束：
  1. 强制校验 Phase A 音频时长熔断（严格锁定 <= 130s，推荐 90~125s）；
  2. 全片中文字体显式锁定 Microsoft YaHei，严禁黑底 PPT 板书；
  3. 严格校验 6 项错别字已全部修复且零繁体字/禁词；
  4. 输出：
     - anomaly-coordinates/output/s02_ep01_kola_v2.mp4 (1080x1920, 60fps, CRF 18, yuv420p)
     - anomaly-coordinates/data/episodes/s02_ep01_kola_borehole/qa_s02_ep01_v2_9frames.png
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

BUILD_DIR = ROOT / "output" / f"{EP_ID}_build_v2"
OUT_DIR = ROOT / "output"
FINAL_VIDEO = OUT_DIR / os.environ.get("JW_FINAL_NAME", "s02_ep01_kola_v2.mp4")
QA_PNG = EP_DIR / "qa_s02_ep01_v2_9frames.png"

BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

FPS = int(os.environ.get("JW_FPS", "60"))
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
    "S01A": "map_v4_s01.html",
    "S01B": "map_v4_s01.html",
    "S02A": "map_v4_s02.html",
    "S02B": "map_v4_s02.html",
    "S03A": "map_v4_s03.html",
    "S03B": "map_v4_s03.html",
    "S03C": "map_v4_s03.html",
    "S03D": "map_v4_s03.html",
    "S04A": "map_v4_s04a.html",
    "S04B1": "map_v4_s04b.html",
    "S04B2": "map_v4_s04b.html",
    "S04C": "map_v4_s04c.html",
    "S05A": "map_v4_s05.html",
    "S05B": "map_v4_s05.html",
    "S05C": "map_v4_s05.html",
    "S05D": "map_v4_s05.html",
    "S05E1": "map_v4_s05.html",
    "S05E2": "map_v4_s05.html",
    "S05F": "map_v4_s05.html",
}

SCENE_GROUPS = {
    "S01": ["S01A", "S01B"],
    "S02": ["S02A", "S02B"],
    "S03": ["S03A", "S03B", "S03C", "S03D"],
    "S04A": ["S04A"],
    "S04B": ["S04B1", "S04B2"],
    "S04C": ["S04C"],
    "S05": ["S05A", "S05B", "S05C", "S05D", "S05E1", "S05E2", "S05F"],
}

REQUIRED_SUB_TERMS = [
    "钻穿大陆地壳",
    "60米高的钢铁巨兽",
    "花岗岩过渡到玄武岩",
    "但一切远超预期",
    "岩缝封存着高压自由水",
    "回弹合拢",
    "12,289米",
    "科拉超深钻孔",
    "几十公里厚的岩石",
    "12,262米",
    "微体化石",
    "墨西哥外海",
    "深海打穿地壳",
    "莫霍计划",
]
FORBIDDEN_SUB_TERMS = [
    "大陆地确",
    "公里地确",
    "打穿地确",
    "花岗岩过度到玄武岩",
    "岩缝峰存着高压自由水",
    "回弹和拢",
    "12280",
    "克拉超深钻孔",
    "几十公里后的岩石",
]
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


def build_query_from_timeline(sc: dict, timeline: dict) -> dict:
    sid = sc["id"]
    L_sec = sc["duration_ms"] / 1000.0
    scenes_by_id = {s["id"]: s for s in timeline["scenes"]}

    # Find continuous visual group so sub-scenes play seamlessly across group duration
    grp_key = next((k for k, ids in SCENE_GROUPS.items() if sid in ids), sid)
    grp_ids = SCENE_GROUPS.get(grp_key, [sid])
    grp_scenes = [scenes_by_id[i] for i in grp_ids if i in scenes_by_id]
    grp_start_ms = grp_scenes[0]["start_ms"]
    grp_end_ms = grp_scenes[-1]["end_ms"]
    t_base = (sc["start_ms"] - grp_start_ms) / 1000.0
    t_total = (grp_end_ms - grp_start_ms) / 1000.0

    # Merge triggers across all scenes in the group relative to grp_start_ms
    grp_tr = {}
    for gs in grp_scenes:
        for tk, tv in gs.get("triggers", {}).items():
            grp_tr[tk] = (tv["global_ms"] - grp_start_ms) / 1000.0

    q = {
        "render": "1",
        "len": f"{L_sec:.3f}",
        "t_base": f"{t_base:.3f}",
        "t_total": f"{t_total:.3f}",
    }

    def sec(k: str, fallback: float = 1.0) -> str:
        return f"{grp_tr.get(k, fallback):.3f}"

    if grp_key == "S01":
        q.update({"t_everest": sec("hook_everest", 2.8), "t_temp180": sec("hook_temp_180", 8.5)})
    elif grp_key == "S02":
        q.update({"t_beast": sec("rig_beast", 6.5), "t_crust": sec("target_crust", 10.5)})
    elif grp_key == "S03":
        q.update({
            "t_seismic": sec("seismic_7000", 2.0),
            "t_nobasalt": sec("no_basalt", 7.2),
            "t_meta": sec("metamorphism", 14.0),
            "t_water": sec("deep_water", 18.0),
            "t_fossil": sec("deep_fossil", 21.0),
        })
    elif grp_key == "S04A":
        q.update({"t_9583": sec("depth_9583", 1.0), "t_12262": sec("depth_12262", 5.8)})
    elif grp_key == "S04B":
        q.update({"t_temp180": sec("temp_180", 5.2), "t_rebound": sec("rebound", 9.6)})
    elif grp_key == "S04C":
        q.update({"t_snap84": sec("snap_1984", 0.4), "t_snap90": sec("snap_1990", 2.8), "t_stop92": sec("stop_1992", 4.8)})
    elif grp_key == "S05":
        last_sc = grp_scenes[-1]
        vo_end_sec = (last_sc["start_ms"] + last_sc.get("vo_end_local_ms", last_sc["duration_ms"] - 2700) - grp_start_ms) / 1000.0
        q.update({
            "t_crust": sec("crust_35km", 12.0),
            "t_outro": sec("outro_next_file", 22.8),
            "t_mexico": sec("outro_mexico", 29.0),
            "t_vo_end": f"{vo_end_sec:.3f}",
        })
    return q


def build_verified_final_srt(timeline: dict) -> Path:
    out_srt = BUILD_DIR / f"{EP_ID}_final_verified.srt"
    s_last = timeline["scenes"][-1]
    vo_end_global = s_last["start_ms"] + s_last.get("vo_end_local_ms", max(0, s_last["duration_ms"] - 1400))
    clear_global_ms = vo_end_global + 100

    lines = []
    idx = 1
    for sc in timeline["scenes"]:
        for cue in sc["sub_cues"]:
            t0 = int(cue["global_start_ms"])
            t1 = int(cue["global_end_ms"])
            txt = cue["text"]
            if sc["id"] == s_last["id"]:
                t1 = min(t1, clear_global_ms)
            if t1 <= t0 + 80:
                continue
            lines += [str(idx), f"{fmt_srt(t0)} --> {fmt_srt(t1)}", txt, ""]
            idx += 1

    content = "\n".join(lines)
    try:
        import zhconv
        converted = zhconv.convert(content, "zh-cn")
        if converted != content:
            raise AssertionError("Detected Traditional Chinese characters in SRT via zhconv!")
    except ImportError:
        pass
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
    log(f"[SUB OK] Verified {idx - 1} Simplified Chinese cues (all 6 typo fixes passed) -> {out_srt.name}")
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
    log(f"[RENDER] {sid} ({sc['code']}) · {L:.3f}s ({total_frames} frames @ {FPS}fps) -> {rel_html}")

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
            fracs = [0.20, 0.56, 0.88] if total_frames == 3 else [i / max(1, total_frames - 1) for i in range(total_frames)]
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
            log(f"    {sid} {i + 1}/{total_frames} t={t:.2f}s avg {avg:.0f}ms | ETA {eta:.1f}min")

    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg pipe failed for {sid}")
    if errors:
        raise RuntimeError(f"{sid}: JS render error(s): {errors[:3]}")
    log(f"  [OK] {sid} rendered in {time.time() - t_start:.1f}s")
    return raw_mp4


def assemble_final_with_locked_audio(raw_paths: list[Path], timeline: dict, srt_path: Path):
    total_sec = timeline["total_duration_ms"] / 1000.0
    if total_sec > 130.0:
        raise RuntimeError(f"[AUDIO FUSE] Refusing Phase B assembly: duration {total_sec:.2f}s > 130.0s")
    n = len(raw_paths)

    expected_md5 = timeline.get("mastering", {}).get("md5", "")
    actual_md5 = hashlib.md5(MASTER_MP3.read_bytes()).hexdigest()
    if expected_md5 and actual_md5 != expected_md5:
        raise RuntimeError(f"Locked master MP3 MD5 mismatch! expected={expected_md5} actual={actual_md5}")

    # Subtle metallic snap SFX on 1984 drill-string shear + clean loudnorm master
    s4c = next((sc for sc in timeline["scenes"] if sc["id"] == "S04C"), timeline["scenes"][-2])
    snap_ms = s4c["triggers"].get("snap_1984", {}).get("global_ms", 73000)

    final_audio = BUILD_DIR / f"{EP_ID}_final_audio.m4a"
    a_filt = (
        f"aevalsrc='0.34*sin(2*PI*(95-35*t)*t)*exp(-10*t)+0.22*sin(2*PI*620*t)*exp(-14*t)':s=44100:d=0.45,"
        f"aformat=channel_layouts=stereo,volume=-15dB,adelay={snap_ms}|{snap_ms},apad=whole_dur={total_sec:.4f}[sfx_s];"
        f"[0:a][sfx_s]amix=inputs=2:duration=first:normalize=0,"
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
    log(f"[SUCCESS] Final S02 EP.01 MP4: {FINAL_VIDEO} ({tot:.3f}s / locked audio {total_sec:.3f}s)")


def build_qa_9frames():
    tot = probe_duration(FINAL_VIDEO)
    # Sample evenly across all 5 scenes + Phase A/B/C of S05 (including Guadalupe outro!)
    fracs = [0.05, 0.13, 0.24, 0.42, 0.50, 0.65, 0.78, 0.87, 0.965]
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
    ap = argparse.ArgumentParser(description="S02 EP.01 Kola Superdeep Borehole Phase B renderer")
    ap.add_argument("--approved", action="store_true", help="Confirm Phase A master audio & timeline approved")
    args = ap.parse_args()
    if not args.approved:
        print("[BLOCKED] Pass --approved after Phase A audio & timeline lock.", file=sys.stderr)
        sys.exit(2)

    if not MASTER_MP3.exists() or not TIMELINE_JSON.exists():
        raise FileNotFoundError("Locked Phase A files s02_master.mp3 / s02_timeline.json missing!")

    timeline = json.loads(TIMELINE_JSON.read_text(encoding="utf-8"))
    dur = timeline.get("total_duration_sec", 0)
    if dur > 130.0:
        raise RuntimeError(f"[AUDIO FUSE] s02_timeline.json duration {dur:.2f}s > 130.0s hard limit!")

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
            sheet.save(probe_dir / "probe_sheet_s02_ep01.png")
            log(f"[PROBE] Exported 3-frame probes & sheet to {probe_dir / 'probe_sheet_s02_ep01.png'}")
            return

        assemble_final_with_locked_audio(raw_paths, timeline, srt_path)
        if not ONLY_IDS:
            build_qa_9frames()
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
