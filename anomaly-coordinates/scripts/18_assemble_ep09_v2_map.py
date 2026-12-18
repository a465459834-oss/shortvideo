#!/usr/bin/env python3
"""
《经纬卷宗 · 时空多米诺》EP.09 v2（基安海号 · 十六年漂流）组装脚本
严格参考 skills/15_douyin-map-explainer/SKILL.md：
  - 9:16 竖屏 (1080x1920) 居中嵌 16:9 横屏地图画框 (1080x608 @ Y:656..1264)
  - 顶部黑区横向章节导航条 + 6 层地图叠加栈 (L0 脱饱和卫星底图 -> L1..L5)
  - Edge-TTS WordBoundary 毫秒词边界驱动“话到图出”
  - 字幕精准落于 16:9 画框底沿内侧 (Y≈1248px)，单行居中、免疫抖音右下遮挡
  - 纯净谐波音效 + 低频战情室底噪 + alimiter 防削波 + 零跳帧 xfade 进片尾 + 九宫格 QA

输出：
  - output/ep09_khian_sea_v2.mp4 (1080x1920, 60fps)
  - data/episodes/ep09_khian_sea/qa_ep09_v2_9frames.png
  - data/episodes/ep09_khian_sea/subtitles_v2.srt
"""
import asyncio
import difflib
import hashlib
import http.server
import io
import json
import os
import re
import socketserver
import subprocess
import threading
import time
from pathlib import Path
from urllib.parse import urlencode

import edge_tts
import imageio_ffmpeg
from PIL import Image
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
EP_ID = "ep09_khian_sea"
EP_DIR = ROOT / "data" / "episodes" / EP_ID
STORYBOARD_PATH = EP_DIR / "storyboard_v2.json"
TTS_DIR = EP_DIR / "audio" / "tts_v2"
BUILD_DIR = ROOT / "output" / "ep09_khian_build_v2"
OUT_DIR = ROOT / "output"

FINAL_VIDEO = OUT_DIR / os.environ.get("JW_FINAL_NAME", "ep09_khian_sea_v2.mp4")
QA_PNG = EP_DIR / "qa_ep09_v2_9frames.png"
SUB_SRT = EP_DIR / "subtitles_v2.srt"

TTS_DIR.mkdir(parents=True, exist_ok=True)
BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

FPS = 60
VOICE_LEAD = 0.04
VOICE_TAIL = 0.12
XFADE_OUTRO = 0.25

FRAME_LIMIT = int(os.environ.get("JW_FRAME_LIMIT", "0"))
AUDIO_ONLY = os.environ.get("JW_AUDIO_ONLY", "") == "1"
FORCE = os.environ.get("JW_FORCE", "") == "1"
FORCE_IDS = {s.strip() for s in os.environ.get("JW_FORCE_IDS", "").split(",") if s.strip()}
ONLY_IDS = {s.strip() for s in os.environ.get("JW_ONLY", "").split(",") if s.strip()}

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

BGM_CANDIDATES = [
    ROOT / "data" / "episodes" / "ep06_endurance" / "_endurance_build" / "ep06_bgm.wav",
    ROOT / "assets" / "audio" / "bgm_dark_drone.wav",
]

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

# 字幕样式（douyin-map-explainer：单行纯净白字 + 柔和阴影，落于居中 16:9 画框下沿内侧 Y≈1248px）
SUB_SIZE_PX = 38
SUB_MARGIN_LR_PX = 72
SUB_OUTLINE_PX = 2.4
SUB_BOTTOM_PX = 1248


def log(msg: str):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def probe_duration(path: Path) -> float:
    r = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True)
    for line in r.stderr.splitlines():
        if "Duration:" in line:
            tok = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = tok.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _spoken_chars(s: str) -> str:
    return re.sub(r"[\s，。、；：？！“”‘’（）()—\-·,.?!:《》/]+", "", s or "")


def start_static_server(directory: Path):
    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    handler = lambda *a, **kw: QuietHandler(*a, directory=str(directory), **kw)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


async def _tts_stream(text: str, voice: str, rate: str, pitch: str, path: Path) -> list:
    comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    boundaries = []
    with open(path, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                boundaries.append({
                    "offset": chunk["offset"] / 1e7,
                    "duration": chunk["duration"] / 1e7,
                    "text": chunk["text"],
                })
    return boundaries


async def synth_scene_tts(scene: dict, voice: str, pitch: str) -> dict:
    sid = scene["id"]
    raw_mp3 = TTS_DIR / f"{sid}_raw.mp3"
    meta_json = TTS_DIR / f"{sid}_raw.json"
    clean_wav = TTS_DIR / f"{sid}_clean.wav"
    tts_text = scene.get("tts_text") or scene["narration"]
    rate = scene.get("rate", "+0%")
    is_outro = sid.endswith("_OUTRO")

    if FORCE or (sid in FORCE_IDS) or (not raw_mp3.exists()) or (not meta_json.exists()):
        boundaries = []
        for attempt in range(1, 4):
            try:
                boundaries = await asyncio.wait_for(
                    _tts_stream(tts_text, voice, rate, pitch, raw_mp3), timeout=120
                )
                break
            except Exception as exc:
                log(f"[VOX] {sid} attempt {attempt} failed: {exc}")
                await asyncio.sleep(1.5)
        else:
            raise RuntimeError(f"{sid}: edge-tts failed 3 times")
        meta_json.write_text(json.dumps({"boundaries": boundaries}, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        boundaries = json.loads(meta_json.read_text(encoding="utf-8")).get("boundaries", [])

    # Measure leading silence trimmed so WordBoundary offsets stay exact
    r_sd = subprocess.run(
        [FFMPEG, "-i", str(raw_mp3), "-af", "silencedetect=noise=-52dB:d=0.04", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    lead_trim = 0.0
    for line in r_sd.stderr.splitlines():
        if "silence_end:" in line and "silence_start: 0" in r_sd.stderr:
            try:
                lead_trim = float(line.split("silence_end:")[1].split("|")[0].strip())
            except Exception:
                lead_trim = 0.0
            break

    thresh = "-56dB" if is_outro else "-54dB"
    pad_tail = "0.24" if is_outro else "0.10"
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", "-i", str(raw_mp3),
            "-af",
            f"silenceremove=start_periods=1:start_duration=0:start_threshold={thresh},"
            f"areverse,silenceremove=start_periods=1:start_duration=0:start_threshold={thresh},areverse,"
            f"apad=pad_dur={pad_tail}",
            "-ar", "44100", "-ac", "2", str(clean_wav),
        ],
        check=True,
    )
    vo_dur = probe_duration(clean_wav)

    if is_outro:
        # Leave 0.45s breath after S07 xfade, then narrate cleanly, then 1.55s brand hold
        vo_lead = 0.45
        brand_at = round(vo_lead + vo_dur + 0.14, 3)
        brand_hold = float(scene.get("brand_hold", 1.55))
        scene_dur = round(max(6.20, brand_at + brand_hold), 3)
    else:
        vo_lead = VOICE_LEAD
        tail_pad = float(scene.get("tail_pause", VOICE_TAIL))
        scene_dur = round(vo_lead + vo_dur + tail_pad, 3)
        brand_at = 0.0

    md5_hex = hashlib.md5(clean_wav.read_bytes()).hexdigest()[:10]
    log(
        f"[VOX] {sid:14s} rate={rate:3s} vo={vo_dur:5.2f}s -> scene={scene_dur:5.2f}s"
        + (f" brand@{brand_at:.2f}s" if brand_at else "")
        + f" (wb={len(boundaries)}) #{md5_hex}"
    )
    return {
        "id": sid,
        "scene": scene,
        "wav": clean_wav,
        "vo_dur": vo_dur,
        "vo_lead": vo_lead,
        "dur": scene_dur,
        "brand_at": brand_at,
        "lead_trim": lead_trim,
        "boundaries": boundaries,
    }


def char_timeline(row: dict) -> tuple[str, list[float]]:
    disp = _spoken_chars(row["scene"]["narration"])
    total = max(1, len(disp))
    vo_dur = row["vo_dur"]
    lead_trim = row["lead_trim"]
    boundaries = row["boundaries"]

    times = None
    if boundaries:
        chars, btimes = [], []
        for b in boundaries:
            piece = _spoken_chars(b.get("text", ""))
            if not piece:
                continue
            t0 = max(0.0, float(b["offset"]) - lead_trim)
            step = max(0.04, float(b.get("duration", 0.06)) / len(piece))
            for k, ch in enumerate(piece):
                chars.append(ch)
                btimes.append(t0 + step * k)
        track = "".join(chars)
        if track:
            arr = [None] * total
            sm = difflib.SequenceMatcher(None, disp, track, autojunk=False)
            matched = 0
            for a, b, sz in sm.get_matching_blocks():
                if sz > 0:
                    matched += sz
                    for k in range(sz):
                        arr[a + k] = btimes[b + k]
            if matched / float(total) >= 0.5:
                idx = [i for i, v in enumerate(arr) if v is not None]
                fb = vo_dur / total
                for i in range(idx[0]):
                    arr[i] = max(0.0, arr[idx[0]] - fb * (idx[0] - i))
                for p, q in zip(idx, idx[1:]):
                    for k in range(p + 1, q):
                        arr[k] = arr[p] + (arr[q] - arr[p]) * (k - p) / (q - p)
                for i in range(idx[-1] + 1, total):
                    arr[i] = arr[idx[-1]] + fb * (i - idx[-1])
                for i in range(1, total):
                    arr[i] = max(arr[i], arr[i - 1])
                times = arr
    if times is None:
        times = [vo_dur * i / float(total) for i in range(total)]
    lead = row["vo_lead"]
    return disp, [lead + t for t in times]


def find_cue(row: dict, keyword: str) -> float:
    disp, times = char_timeline(row)
    kw = _spoken_chars(keyword)
    pos = disp.find(kw)
    if pos < 0:
        raise KeyError(f"{row['id']}: cue keyword not found in narration: {keyword!r}")
    return round(min(row["dur"] - 0.12, max(0.05, times[pos] - 0.08)), 3)


def build_scene_cues(row: dict) -> dict:
    q = {"len": f"{row['dur']:.3f}"}
    for key, kw in (row["scene"].get("cues") or {}).items():
        q[key] = f"{find_cue(row, kw):.3f}"
    if row["brand_at"] > 0:
        q["brand"] = f"{row['brand_at']:.3f}"
    return q


def build_scene_srt(row: dict) -> Path:
    sid = row["id"]
    srt_path = BUILD_DIR / f"{sid}.srt"
    scene = row["scene"]
    segs = [s.strip() for s in (scene.get("sub_segs") or []) if s.strip()]

    vo_lead = row["vo_lead"]
    vo_end = vo_lead + row["vo_dur"]
    brand_at = float(row.get("brand_at") or 0.0)
    end_limit = min(vo_end, brand_at - 0.14) if brand_at else vo_end

    # Use real WordBoundary character timeline to align each subtitle line accurately!
    disp, times = char_timeline(row)
    cues = []
    cursor = 0
    weights = [max(1, len(_spoken_chars(s))) for s in segs]
    tot_w = float(sum(weights))
    acc = 0.0
    for idx, (seg, w) in enumerate(zip(segs, weights)):
        clean_seg = _spoken_chars(seg)
        pos = disp.find(clean_seg[: min(4, len(clean_seg))], cursor) if clean_seg else -1
        if pos >= 0:
            t0 = times[pos]
            cursor = pos + len(clean_seg)
        else:
            t0 = vo_lead + row["vo_dur"] * (acc / tot_w)
        acc += w
        cues.append([t0, 0.0, seg])

    for i in range(len(cues)):
        if i < len(cues) - 1:
            cues[i][1] = max(cues[i][0] + 0.18, cues[i + 1][0] - 0.03)
        else:
            cues[i][1] = min(end_limit, max(cues[i][0] + 0.35, vo_end - 0.04))

    lines = []
    kept = []
    for t0, t1, seg in cues:
        if t0 >= end_limit - 0.05:
            continue
        kept.append((t0, min(t1, end_limit), seg))
    for i, (t0, t1, seg) in enumerate(kept, 1):
        lines += [str(i), f"{fmt_srt(t0)} --> {fmt_srt(max(t0 + 0.15, t1))}", seg, ""]
    srt_path.write_text("\n".join(lines), encoding="utf-8")
    return srt_path


def write_master_srt(rows: list[dict]):
    all_lines, offset, idx = [], 0.0, 1
    for i, row in enumerate(rows):
        srt_p = BUILD_DIR / f"{row['id']}.srt"
        if srt_p.exists():
            for b in srt_p.read_text(encoding="utf-8").strip().split("\n\n"):
                parts = b.splitlines()
                if len(parts) < 3 or "-->" not in parts[1]:
                    continue
                a, c = [x.strip() for x in parts[1].split("-->")]

                def to_s(ts):
                    hh, mm, rest = ts.split(":")
                    ss, ms = rest.split(",")
                    return int(hh) * 3600 + int(mm) * 60 + int(ss) + int(ms) / 1000.0

                all_lines += [
                    str(idx),
                    f"{fmt_srt(offset + to_s(a))} --> {fmt_srt(offset + to_s(c))}",
                    *parts[2:], "",
                ]
                idx += 1
        offset += row["dur"] - (XFADE_OUTRO if i == len(rows) - 2 else 0.0)
    SUB_SRT.write_text("\n".join(all_lines), encoding="utf-8")
    log(f"[SUB] Master SRT written: {SUB_SRT.name} ({idx - 1} cues)")


async def render_scene_video(page, port: int, row: dict, cues: dict) -> Path:
    sid = row["id"]
    if FRAME_LIMIT > 0:
        probe_dir = BUILD_DIR / "probe"
        probe_dir.mkdir(exist_ok=True)
        raw_mp4 = probe_dir / f"{sid}_probe.mp4"
    else:
        raw_mp4 = BUILD_DIR / f"{sid}_raw.mp4"
        if (not FORCE) and (sid not in FORCE_IDS) and raw_mp4.exists():
            log(f"[CACHE] Reuse {sid}_raw.mp4")
            return raw_mp4

    rel_html = row["scene"]["html"]
    url_path = f"/data/episodes/{EP_ID}/{rel_html}"
    q = {"render": "1", **cues}
    url = f"http://127.0.0.1:{port}{url_path}?{urlencode(q)}"

    L = row["dur"]
    total_frames = FRAME_LIMIT if FRAME_LIMIT > 0 else int(round(L * FPS))
    log(f"[RENDER] {sid} · {L:.2f}s ({total_frames} frames) -> {rel_html}")

    # Pre-warm satellite map tiles + verify non-blank center 16:9 stage luminance
    for attempt in range(3):
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_function("() => window.__READY__ === true", timeout=45000)
        for frac in (0.0, 0.25, 0.5, 0.75, 0.95):
            await page.evaluate(f"window.__SEEK__({L * frac:.4f})")
            await page.evaluate("window.__WAIT_TILES__(15000)")
            await page.wait_for_timeout(320)
        await page.evaluate(f"window.__SEEK__({L * 0.45:.4f})")
        await page.evaluate("window.__WAIT_TILES__(8000)")
        await page.wait_for_timeout(350)
        chk_buf = await page.screenshot(type="jpeg", quality=75)
        # Check inside the 16:9 map window (Y: 660..1260)
        im = Image.open(io.BytesIO(chk_buf)).convert("L").crop((60, 680, 1020, 1240))
        px = list(im.getdata())
        mean_luma = sum(px) / max(1, len(px))
        if 10.0 <= mean_luma <= 215.0:
            break
        log(f"  [RETRY] {sid} map tiles not ready (mean_luma={mean_luma:.1f}), retry {attempt+1}/3...")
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
            # Sample early, middle, and late dramatic frames cleanly (not t=0 blank intro!)
            fracs = [0.20, 0.58, 0.92] if total_frames == 3 else [i / max(1, total_frames - 1) for i in range(total_frames)]
            t = L * fracs[i]
        else:
            t = i / float(FPS)
        await page.evaluate(f"window.__SEEK__({t:.5f})")
        if i in (0, 30, 90, 180) or (FRAME_LIMIT > 0):
            await page.evaluate("window.__WAIT_TILES__(3000)")
        if i % 60 == 0 or FRAME_LIMIT > 0:
            err = await page.evaluate("() => window.__ERR__ || ''")
            if err:
                errors.append((round(t, 2), err))
        try:
            buf = await page.screenshot(type="jpeg", quality=92)
        except Exception:
            await asyncio.sleep(0.15)
            buf = await page.screenshot(type="jpeg", quality=92)
        proc.stdin.write(buf)
        if FRAME_LIMIT == 0 and ((i + 1) % 180 == 0 or i + 1 == total_frames):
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


def mux_scene_av(row: dict, raw_mp4: Path, srt_path: Path, cues: dict) -> Path:
    sid = row["id"]
    out_av = BUILD_DIR / f"{sid}_av.mp4"
    L = row["dur"]
    is_outro = sid.endswith("_OUTRO")
    lead_ms = int(round(row["vo_lead"] * 1000))

    bgm_path = next((p for p in BGM_CANDIDATES if p.exists()), None)
    inputs = ["-i", str(row["wav"])]
    if bgm_path:
        inputs += ["-stream_loop", "-1", "-i", str(bgm_path)]
        bgm_vol = "0.17" if is_outro else "0.13"
        fade_out = f",afade=t=out:st={L-0.65:.3f}:d=0.65" if is_outro else ""
        bgm_chain = (
            f"[1:a]atrim=0:{L:.3f},asetpts=PTS-STARTPTS,"
            f"equalizer=f=2700:width_type=q:width=1.4:g=-5,volume={bgm_vol}{fade_out}[bgm];"
        )
    else:
        bgm_chain = f"aevalsrc=0.022*sin(2*PI*54*t)+0.012*sin(2*PI*81*t):s=44100:d={L:.3f},lowpass=f=180[bgm];"

    # Subtle pure harmonic war-room ambient bed (zero white noise)
    amb_chain = (
        f"aevalsrc='0.026*sin(2*PI*50*t)+0.014*sin(2*PI*75*t+0.4)':s=44100:d={L:.3f},"
        f"lowpass=f=160,volume=-26dB[amb];"
    )

    sfx_parts = [amb_chain]
    mix_labels = ["[vo]", "[bgm]", "[amb]"]

    # Synced harmonic SFX triggers per douyin-map-explainer Audio & SFX Pairing
    if is_outro:
        brand_ms = int(round(float(row.get("brand_at") or (L - 1.55)) * 1000))
        sfx_parts.append(
            f"aevalsrc='0.14*sin(2*PI*880*t)*exp(-14*t)+0.08*sin(2*PI*1320*t)*exp(-18*t)':s=44100:d=0.45,"
            f"adelay=2050|2050,apad=whole_dur={L:.3f}[ping];"
            f"aevalsrc='0.28*sin(2*PI*(64-28*t)*t)*exp(-4.5*t)':s=44100:d=0.85,"
            f"adelay={brand_ms}|{brand_ms},apad=whole_dur={L:.3f}[thud];"
        )
        mix_labels += ["[ping]", "[thud]"]
    else:
        # Subtle chapter/scene entry ping
        sfx_parts.append(
            f"aevalsrc='0.09*sin(2*PI*740*t)*exp(-16*t)+0.05*sin(2*PI*1110*t)*exp(-20*t)':s=44100:d=0.35,"
            f"adelay=120|120,apad=whole_dur={L:.3f}[eping];"
        )
        mix_labels.append("[eping]")
        # Stamp thud on dramatic impact cues
        for stamp_key in ("t_vanish", "t_red7", "t_dump", "t_closed", "t_zero"):
            if stamp_key in cues:
                ms = max(150, int(round(float(cues[stamp_key]) * 1000)))
                sfx_parts.append(
                    f"aevalsrc='0.24*sin(2*PI*(68-26*t)*t)*exp(-5.2*t)':s=44100:d=0.65,"
                    f"adelay={ms}|{ms},apad=whole_dur={L:.3f}[st_{stamp_key}];"
                )
                mix_labels.append(f"[st_{stamp_key}]")
                break

    audio_m4a = BUILD_DIR / f"{sid}_audio.m4a"
    filt = (
        f"[0:a]aresample=44100,aformat=channel_layouts=stereo,"
        f"equalizer=f=130:width_type=h:width=100:g=2.5,equalizer=f=4500:width_type=h:width=1500:g=-3.5,"
        f"adelay={lead_ms}|{lead_ms},apad=whole_dur={L:.3f},volume=1.18[vo];"
        + bgm_chain
        + "".join(sfx_parts)
        + f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,"
        + "alimiter=limit=0.84:level=disabled[aout]"
    )
    subprocess.run(
        [FFMPEG, "-y", "-v", "error", *inputs, "-filter_complex", filt,
         "-map", "[aout]", "-t", f"{L:.3f}", "-c:a", "aac", "-b:a", "192k", str(audio_m4a)],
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
    subprocess.run(
        [FFMPEG, "-y", "-v", "error",
         "-i", str(raw_mp4), "-i", str(audio_m4a),
         "-vf", f"subtitles='{srt_esc}':force_style='{style}'",
         "-map", "0:v:0", "-map", "1:a:0",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart",
         "-t", f"{L:.3f}", str(out_av)],
        check=True,
    )
    return out_av


def concat_final(av_paths: list[Path], rows: list[dict]):
    n_body = len(av_paths) - 1
    in_args = []
    for p in av_paths:
        in_args += ["-i", str(p)]

    v_norm = "".join(
        f"[{i}:v]setpts=PTS-STARTPTS,fps={FPS},settb=1/60000,format=yuv420p[bv{i}];" for i in range(n_body)
    )
    a_norm = "".join(
        f"[{i}:a]asetpts=PTS-STARTPTS,aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo[ba{i}];"
        for i in range(n_body)
    )
    c_in = "".join(f"[bv{i}][ba{i}]" for i in range(n_body))

    body_dur = sum(probe_duration(p) for p in av_paths[:n_body])
    offset = round(round((body_dur - XFADE_OUTRO) * FPS) / float(FPS), 4)
    log(f"[SEAM] Frame-locked xfade to outro: body={body_dur:.4f}s, xfade={XFADE_OUTRO:.2f}s, offset={offset:.4f}s")

    s_outro = n_body
    filt = (
        v_norm + a_norm
        + f"{c_in}concat=n={n_body}:v=1:a=1[vbody0][abody];"
        + f"[vbody0]fps={FPS},settb=1/60000,format=yuv420p[vbody];"
        + f"[{s_outro}:v]setpts=PTS-STARTPTS,fps={FPS},settb=1/60000,format=yuv420p[v7];"
        + f"[{s_outro}:a]asetpts=PTS-STARTPTS,aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo[a7];"
        + f"[vbody][v7]xfade=transition=fade:duration={XFADE_OUTRO:.2f}:offset={offset:.4f},format=yuv420p[vout];"
        + f"[abody][a7]acrossfade=d={XFADE_OUTRO:.2f}:c1=tri:c2=tri[aout]"
    )
    subprocess.run(
        [FFMPEG, "-y", "-v", "error", *in_args,
         "-filter_complex", filt,
         "-map", "[vout]", "-map", "[aout]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-maxrate", "10M", "-bufsize", "20M", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
         str(FINAL_VIDEO)],
        check=True,
    )
    tot = probe_duration(FINAL_VIDEO)
    log(f"[SUCCESS] Final video: {FINAL_VIDEO} ({tot:.2f}s)")
    return tot


def build_qa_9frames():
    tot = probe_duration(FINAL_VIDEO)
    fracs = [0.05, 0.16, 0.28, 0.41, 0.55, 0.69, 0.83, 0.962, 0.992]
    frames = []
    for idx, f in enumerate(fracs):
        ts = max(0.05, min(tot - 0.12, tot * f))
        fp = BUILD_DIR / f"qa9_{idx}.png"
        subprocess.run(
            [FFMPEG, "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(FINAL_VIDEO),
             "-vframes", "1", "-vf", "scale=360:640", str(fp)],
            check=True,
        )
        frames.append(fp)
    inp = []
    for fp in frames:
        inp += ["-i", str(fp)]
    filt = (
        "[0:v][1:v][2:v]hstack=inputs=3[r1];"
        "[3:v][4:v][5:v]hstack=inputs=3[r2];"
        "[6:v][7:v][8:v]hstack=inputs=3[r3];"
        "[r1][r2][r3]vstack=inputs=3"
    )
    subprocess.run([FFMPEG, "-y", "-v", "error", *inp, "-filter_complex", filt, str(QA_PNG)], check=True)
    log(f"[QA] 9-frame contact sheet: {QA_PNG}")


async def main():
    sb = json.loads(STORYBOARD_PATH.read_text(encoding="utf-8"))
    voice_cfg = sb.get("voice") or {}
    voice = voice_cfg.get("name", "zh-CN-YunjianNeural")
    pitch = voice_cfg.get("pitch", "-3Hz")

    rows = []
    for sc in sb["scenes"]:
        rows.append(await synth_scene_tts(sc, voice, pitch))

    total_est = sum(r["dur"] for r in rows) - XFADE_OUTRO
    log(f"[TIME] Estimated total duration: {total_est:.2f}s ({len(rows)} scenes, EP.09 v2 Douyin Map Explainer)")
    cur = 0.0
    cues_map, srt_map = {}, {}
    for i, r in enumerate(rows):
        nxt = cur + r["dur"] - (XFADE_OUTRO if i == len(rows) - 2 else 0.0)
        log(f"[TIME]   {r['id']:14s} {cur:6.2f} -> {nxt:6.2f} ({r['dur']:.2f}s)")
        cur = nxt
        cues_map[r["id"]] = build_scene_cues(r)
        srt_map[r["id"]] = build_scene_srt(r)
        log(f"[CUES]   {r['id']:14s} {cues_map[r['id']]}")

    write_master_srt(rows)
    if AUDIO_ONLY:
        log("[AUDIO_ONLY] Audio & SRT generation done.")
        return

    render_rows = [r for r in rows if (not ONLY_IDS) or (r["id"] in ONLY_IDS)]
    httpd, port = start_static_server(ROOT)
    try:
        raw_paths = []
        async with async_playwright() as p:
            browser = None
            for ch in ("chrome", "msedge", None):
                try:
                    kwargs = {"headless": True, "args": CHROME_ARGS}
                    if ch:
                        kwargs["channel"] = ch
                    browser = await p.chromium.launch(**kwargs)
                    log(f"[BROWSER] Launched Chromium (channel={ch or 'bundled'})")
                    break
                except Exception as exc:
                    log(f"[BROWSER] channel={ch or 'bundled'} unavailable: {exc}")
            if browser is None:
                raise RuntimeError("No Chromium/Chrome/Edge browser available for Playwright")
            page = await browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            for r in render_rows:
                raw_paths.append(await render_scene_video(page, port, r, cues_map[r["id"]]))
            await browser.close()

        if FRAME_LIMIT > 0:
            probe_dir = BUILD_DIR / "probe"
            probe_dir.mkdir(exist_ok=True)
            for r, rp in zip(render_rows, raw_paths):
                subprocess.run(
                    [FFMPEG, "-y", "-v", "error", "-i", str(rp), str(probe_dir / f"{r['id']}_%02d.png")],
                    check=True,
                )
            # Also build a single combined contact sheet of the 3-frame probes (8 rows x 3 cols)
            sheet_imgs = []
            for r in render_rows:
                row_imgs = [Image.open(probe_dir / f"{r['id']}_{k:02d}.png").resize((360, 640)) for k in (1, 2, 3)]
                sheet_imgs.append(row_imgs)
            sheet = Image.new("RGB", (360 * 3, 640 * len(sheet_imgs)), (5, 7, 11))
            for ri, rimgs in enumerate(sheet_imgs):
                for ci, im in enumerate(rimgs):
                    sheet.paste(im, (ci * 360, ri * 640))
            sheet_path = probe_dir / "probe_sheet_all.png"
            sheet.save(sheet_path)
            log(f"[PROBE] Exported probe frames & combined sheet to {sheet_path}")
            return

        av_paths = [mux_scene_av(r, rp, srt_map[r["id"]], cues_map[r["id"]]) for r, rp in zip(render_rows, raw_paths)]
        concat_final(av_paths, render_rows)
        if not ONLY_IDS:
            build_qa_9frames()
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
