#!/usr/bin/env python3
"""
《经纬卷宗 · 时空多米诺》EP.08 2021 苏伊士运河 · 长赐号六天多米诺 组装脚本
流程与 16_assemble_ep07_thailand.py 完全一致：
  edge-tts 逐镜配音 -> Playwright 逐帧 seek 抓取 -> ffmpeg 字幕/BGM 封装 -> xfade 拼接 -> 九宫格 QA
输出：
  - output/ep08_suez_ever_given_v1.mp4 (1080x1920, 60fps)
  - data/episodes/ep08_suez_ever_given/qa_ep08_v1_9frames.png
  - data/episodes/ep08_suez_ever_given/subtitles_v1.srt
"""
import asyncio
import difflib
import http.server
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
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
EP_DIR = ROOT / "data" / "episodes" / "ep08_suez_ever_given"
STORYBOARD_PATH = EP_DIR / "storyboard.json"
TEMPLATES_DIR = ROOT / "templates"
TTS_DIR = EP_DIR / "audio" / "tts_v1"
BUILD_DIR = ROOT / "output" / "ep08_suez_build_v1"
OUT_DIR = ROOT / "output"

FINAL_VIDEO = OUT_DIR / os.environ.get("JW_FINAL_NAME", "ep08_suez_ever_given_v1.mp4")
QA_PNG = EP_DIR / "qa_ep08_v1_9frames.png"
SUB_SRT = EP_DIR / "subtitles_v1.srt"

TTS_DIR.mkdir(parents=True, exist_ok=True)
BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

FPS = 60
VOICE_LEAD = 0.04
VOICE_TAIL = 0.06
XFADE_OUTRO = 0.25

FRAME_LIMIT = int(os.environ.get("JW_FRAME_LIMIT", "0"))
AUDIO_ONLY = os.environ.get("JW_AUDIO_ONLY", "") == "1"
FORCE = os.environ.get("JW_FORCE", "") == "1"
FORCE_IDS = {s.strip() for s in os.environ.get("JW_FORCE_IDS", "").split(",") if s.strip()}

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

# 字幕样式（由 storyboard.subtitle 的 1080x1920 像素规格换算成 libass 的 288 基准）
SUB_SIZE_PX = 54
SUB_MARGIN_V_PX = 540
SUB_MARGIN_LR_PX = 72
SUB_OUTLINE_PX = 3.2
# 字幕底边实际落点（像素）：storyboard 的 540 会压到 y1330 的脚注区，这里下移到 1500 保持与 EP.07 一致的观影节奏
SUB_BOTTOM_PX = 1500

SHOT_COUNTS = {
    "S01_HOOK": 3,
    "S02_SCALE": 7,
    "S03_BANK_EFFECT": 5,
    "S04_DOMINO_CURVE": 6,
    "S05_DETOUR": 5,
    "S06_RESCUE": 5,
    "S07_VERDICT": 6,
}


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
    return re.sub(r"[\s，。、；：？！“”‘’（）()—\-·,.?!:]+", "", s or "")


def start_static_server(directory: Path):
    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(directory), **kwargs)

        def log_message(self, format, *args):
            pass

    httpd = socketserver.TCPServer(("127.0.0.1", 0), QuietHandler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port



async def synth_scene_tts(scene: dict, voice: str, pitch: str) -> dict:
    sid = scene["id"]
    raw_mp3 = TTS_DIR / f"{sid}_raw.mp3"
    meta_json = TTS_DIR / f"{sid}_raw.json"
    clean_wav = TTS_DIR / f"{sid}_clean.wav"
    tts_text = scene.get("tts_text") or scene["narration"]
    rate = scene.get("rate", "+2%")

    if FORCE or (sid in FORCE_IDS) or (not raw_mp3.exists()) or (not meta_json.exists()):
        comm = edge_tts.Communicate(tts_text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
        boundaries = []
        with open(raw_mp3, "wb") as f:
            async for chunk in comm.stream():
                if chunk["type"] == "audio":
                    f.write(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    boundaries.append({
                        "offset": chunk["offset"] / 1e7,
                        "duration": chunk["duration"] / 1e7,
                        "text": chunk["text"],
                    })
        meta_json.write_text(json.dumps({"boundaries": boundaries}, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        boundaries = json.loads(meta_json.read_text(encoding="utf-8")).get("boundaries", [])

    # 铁律 5：温和去纯静音（-52dB）+ 尾音保护；片尾严禁加速，保持自然语速
    is_outro = sid.endswith("_OUTRO")
    if is_outro:
        subprocess.run(
            [
                FFMPEG, "-y", "-v", "error", "-i", str(raw_mp3),
                "-af",
                "silenceremove=start_periods=1:start_duration=0:start_threshold=-52dB,"
                "areverse,silenceremove=start_periods=1:start_duration=0:start_threshold=-52dB,areverse,"
                "silenceremove=stop_periods=-1:stop_duration=0.20:stop_threshold=-46dB,"
                "apad=pad_dur=0.10",
                "-ar", "44100", "-ac", "2", str(clean_wav),
            ],
            check=True,
        )
        vo_dur = probe_duration(clean_wav)
        brand_at = round(0.06 + vo_dur + 0.14, 3)
        brand_hold = float(scene.get("brand_hold", scene.get("tail_pause", 1.20)))
        scene_dur = round(brand_at + brand_hold, 3)
        lead_trim = 0.0
    else:
        r_sd = subprocess.run(
            [FFMPEG, "-i", str(raw_mp3), "-af", "silencedetect=noise=-50dB:d=0.05", "-f", "null", "-"],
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
        subprocess.run(
            [
                FFMPEG, "-y", "-v", "error", "-i", str(raw_mp3),
                "-af",
                "silenceremove=start_periods=1:start_duration=0:start_threshold=-50dB,"
                "areverse,silenceremove=start_periods=1:start_duration=0:start_threshold=-50dB,areverse,"
                "apad=pad_dur=0.06",
                "-ar", "44100", "-ac", "2", str(clean_wav),
            ],
            check=True,
        )
        vo_dur = probe_duration(clean_wav)
        tail_pad = float(scene.get("tail_pause", VOICE_TAIL))
        scene_dur = round(VOICE_LEAD + vo_dur + tail_pad, 3)
        brand_at = 0.0

    log(f"[VOX] {sid:18s} vo={vo_dur:.2f}s -> scene={scene_dur:.2f}s (boundaries={len(boundaries)})")
    return {
        "id": sid,
        "scene": scene,
        "wav": clean_wav,
        "vo_dur": vo_dur,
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
    lead = 0.08 if row["id"].endswith("_OUTRO") else VOICE_LEAD
    return disp, [lead + t for t in times]


def find_cue(row: dict, keyword: str, end_of_word: bool = False, fallback_ratio: float = 0.5) -> float:
    disp, times = char_timeline(row)
    kw = _spoken_chars(keyword)
    pos = disp.find(kw)
    if pos < 0:
        return round(row["dur"] * fallback_ratio, 3)
    idx = min(len(times) - 1, pos + len(kw) - 1) if end_of_word else pos
    extra = 0.12 if end_of_word else 0.0
    return round(min(row["dur"] - 0.12, max(0.05, times[idx] - 0.10 + extra)), 3)


def cuts_from(row: dict, keywords: list[str]) -> str:
    """把语义关键词时刻换算成 0-1 之间的镜头分界比例（严格单调、留最小间隔）。"""
    L = row["dur"]
    fracs = []
    prev = 0.0
    for i, kw in enumerate(keywords):
        fb = (i + 1) / float(len(keywords) + 1)
        f = find_cue(row, kw, False, fb) / L
        f = max(prev + 0.05, min(0.96, f))
        fracs.append(round(f, 4))
        prev = f
    return ",".join(f"{v:.4f}" for v in fracs)


def build_scene_cues(row: dict) -> dict:
    """每个镜头页面的 query 参数（?len=&cuts=/&mode=/&brand=...）"""
    sid = row["id"]
    L = row["dur"]
    q = {"len": f"{L:.3f}"}

    if sid == "S01_HOOK":
        q["cuts"] = cuts_from(row, ["每过一个小时", "冻结四亿美元"])
        return q

    if sid == "S02_SCALE":
        q["mode"] = "scale"
        q["cuts"] = cuts_from(row, [
            "二零二一年三月二十三日", "单向航道", "航道只有", "巨轮却有", "排在船队第五", "后面还压着",
        ])
        return q

    if sid == "S03_BANK_EFFECT":
        q["mode"] = "physics"
        q["cuts"] = cuts_from(row, ["船尾被低压", "船头偏一点", "四十节横风", "甩尾横卡"])
        return q

    if sid == "S04_DOMINO_CURVE":
        q["mode"] = "curve"
        q["cuts"] = cuts_from(row, ["第三天", "复航那天", "每天九十六亿", "六天，就是", "复航后"])
        return q

    if sid == "S05_DETOUR":
        q["mode"] = "detour"
        q["cuts"] = cuts_from(row, ["绕行好望角", "要多走九千公里", "每一艘改道的船", "运河通行费"])
        return q

    if sid == "S06_RESCUE":
        q["cuts"] = cuts_from(row, ["燃油和九千吨", "超级月亮", "十四艘拖船", "船身终于摆正"])
        return q

    if sid == "S07_VERDICT":
        q["cuts"] = cuts_from(row, ["是那条只允许", "全球供应链最怕", "从来不是远", "而是某个节点", "一个节点卡住"])
        return q

    if sid.endswith("_OUTRO"):
        p = dict(row["scene"].get("outro_params") or {})
        q["brand"] = f"{float(row.get('brand_at') or 3.30):.3f}"
        q["orig_lon"] = f"{float(p.get('orig_lng', 32.58)):.4f}"
        q["orig_lat"] = f"{float(p.get('orig_lat', 30.01)):.4f}"
        q["orig_name"] = str(p.get("orig_name", "苏伊士运河"))
        q["tgt_lon"] = f"{float(p.get('target_lng', -72.33)):.4f}"
        q["tgt_lat"] = f"{float(p.get('target_lat', 18.55)):.4f}"
        q["tgt_name"] = str(p.get("target_name", "加勒比海 · 海地"))
        q["top_log"] = str(p.get("top_log", "ARCHIVE LOG // EP.09"))
        q["kicker"] = str(p.get("kicker", "NEXT FILE // 1986"))
        q["title"] = str(p.get("title", "基安海号 · 毒灰漂流"))
        q["hook1"] = str(p.get("hook1", "一艘载着毒灰的船"))
        q["hook2"] = str(p.get("hook2", "被四大洋拒之门外"))
        q["brand_txt"] = str(p.get("brand_txt", "时空多米诺"))
        return q

    return q



def build_scene_srt(row: dict) -> Path:
    """为单镜生成精准单行短句字幕（<=13字/行，片尾严格在品牌落版前消失）。"""
    sid = row["id"]
    srt_path = BUILD_DIR / f"{sid}.srt"
    text = row["scene"]["narration"]

    if sid.endswith("_OUTRO"):
        brand_at = float(row.get("brand_at") or 3.30)
        end_t = min(brand_at - 0.12, 0.06 + row["vo_dur"])
        mid_t = 0.06 + row["vo_dur"] * 0.62
        lines = [
            "1", f"{fmt_srt(0.06)} --> {fmt_srt(mid_t - 0.04)}", "下一份卷宗 · 1986 年", "",
            "2", f"{fmt_srt(mid_t)} --> {fmt_srt(end_t)}", "加勒比海 · 海地", "",
        ]
        srt_path.write_text("\n".join(lines), encoding="utf-8")
        return srt_path

    # 优先使用 storyboard.json 中人工语义切分好的 sub_segs（彻底杜绝半字/断词）
    segs = list(row["scene"].get("sub_segs") or [])
    if not segs:
        raw_segs = [s.strip() for s in re.split(r"[，。？！、；：]+", text) if s.strip()]
        for s in raw_segs:
            if len(s) <= 13:
                segs.append(s)
            else:
                half = len(s) // 2
                segs.append(s[:half])
                segs.append(s[half:])

    # 按语义短句字数占比在真实语音区间内平滑分配，确保每句完整且绝不越入呼吸停顿期
    vo_end = VOICE_LEAD + row["vo_dur"]
    weights = [max(1, len(_spoken_chars(s))) for s in segs]
    tot_w = float(sum(weights))
    cues = []
    acc = 0.0
    for seg, w in zip(segs, weights):
        t0 = VOICE_LEAD + row["vo_dur"] * (acc / tot_w)
        acc += w
        t1 = VOICE_LEAD + row["vo_dur"] * (acc / tot_w)
        cues.append([t0, min(vo_end, t1), seg])

    for i in range(len(cues) - 1):
        if cues[i][1] > cues[i + 1][0] - 0.02:
            cues[i][1] = max(cues[i][0] + 0.15, cues[i + 1][0] - 0.02)

    lines = []
    for idx, (t0, t1, seg) in enumerate(cues, 1):
        lines += [str(idx), f"{fmt_srt(t0)} --> {fmt_srt(t1)}", seg, ""]
    srt_path.write_text("\n".join(lines), encoding="utf-8")
    return srt_path


def write_master_srt(rows: list[dict]):
    """汇总全片时间轴字幕到 subtitles_v1.srt（供查阅与复核）。"""
    all_lines = []
    offset = 0.0
    idx = 1
    for i, row in enumerate(rows):
        srt_p = BUILD_DIR / f"{row['id']}.srt"
        if not srt_p.exists():
            continue
        blocks = srt_p.read_text(encoding="utf-8").strip().split("\n\n")
        for b in blocks:
            parts = b.splitlines()
            if len(parts) < 3 or "-->" not in parts[1]:
                continue
            a, c = [x.strip() for x in parts[1].split("-->")]

            def to_s(ts):
                hh, mm, rest = ts.split(":")
                ss, ms = rest.split(",")
                return int(hh) * 3600 + int(mm) * 60 + int(ss) + int(ms) / 1000.0

            t0 = offset + to_s(a)
            t1 = offset + to_s(c)
            all_lines += [str(idx), f"{fmt_srt(t0)} --> {fmt_srt(t1)}", *parts[2:], ""]
            idx += 1
        if i == len(rows) - 2:
            offset += row["dur"] - XFADE_OUTRO
        else:
            offset += row["dur"]
    SUB_SRT.write_text("\n".join(all_lines), encoding="utf-8")
    log(f"[SUB] 汇总写出 {SUB_SRT.name}：{idx - 1} 条")


async def render_scene_video(page, port: int, row: dict, cues: dict) -> Path:
    sid = row["id"]
    raw_mp4 = BUILD_DIR / f"{sid}_raw.mp4"
    if (not FORCE) and (sid not in FORCE_IDS) and raw_mp4.exists() and FRAME_LIMIT == 0:
        log(f"[CACHE] 复用 {sid}_raw.mp4")
        return raw_mp4

    rel_html = row["scene"]["html"]
    if rel_html.startswith("templates/"):
        url_path = "/" + rel_html
    else:
        url_path = f"/data/episodes/ep08_suez_ever_given/{rel_html}"
    q = {"render": "1", **cues}
    url = f"http://127.0.0.1:{port}{url_path}?{urlencode(q)}"

    L = row["dur"]
    total_frames = FRAME_LIMIT if FRAME_LIMIT > 0 else int(round(L * FPS))
    log(f"[RENDER] {sid} · {L:.2f}s ({total_frames} frames) -> {rel_html}")

    cmd = [
        FFMPEG, "-y", "-v", "error",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(FPS), "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "17",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(raw_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    await page.goto(url, wait_until="domcontentloaded", timeout=60000)
    await page.wait_for_function("() => window.__READY__ === true", timeout=45000)

    # 预热关键时间节点瓦片
    for frac in (0.0, 0.25, 0.5, 0.75, 0.95):
        await page.evaluate(f"window.__SEEK__({L * frac:.4f})")
        await page.evaluate("window.__WAIT_TILES__(10000)")

    t_start = time.time()
    for i in range(total_frames):
        if FRAME_LIMIT > 0:
            t = 0.0 if total_frames == 1 else (L * i / float(total_frames - 1))
        else:
            t = i / float(FPS)
        await page.evaluate(f"window.__SEEK__({t:.5f})")
        if i in (0, 30, 90, 180) or (FRAME_LIMIT > 0):
            await page.evaluate("window.__WAIT_TILES__(2500)")
        try:
            buf = await page.screenshot(type="jpeg", quality=92)
        except Exception:
            await asyncio.sleep(0.15)
            buf = await page.screenshot(type="jpeg", quality=92)
        proc.stdin.write(buf)
        if FRAME_LIMIT == 0 and ((i + 1) % 120 == 0 or i + 1 == total_frames):
            el = time.time() - t_start
            avg = el / (i + 1) * 1000
            eta = (total_frames - i - 1) * (el / (i + 1)) / 60.0
            log(f"    {sid} {i+1}/{total_frames} t={t:.2f}s avg {avg:.0f}ms | ETA {eta:.1f}min")

    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed for {sid}")
    log(f"  [OK] {sid} 完成 ({time.time()-t_start:.1f}s)")
    return raw_mp4



def mux_scene_av(row: dict, raw_mp4: Path, srt_path: Path) -> Path:
    """铁律 5：单镜独立封装 语音 + BGM + 字幕，严禁跨镜抢跑。"""
    sid = row["id"]
    out_av = BUILD_DIR / f"{sid}_av.mp4"
    L = row["dur"]
    is_outro = sid.endswith("_OUTRO")
    lead_ms = int(round((0.08 if is_outro else VOICE_LEAD) * 1000))

    bgm_path = next((p for p in BGM_CANDIDATES if p.exists()), None)
    inputs = ["-i", str(row["wav"])]
    if bgm_path:
        inputs += ["-stream_loop", "-1", "-i", str(bgm_path)]
        bgm_vol = "0.18" if is_outro else "0.14"
        fade_out = f",afade=t=out:st={L-0.6:.3f}:d=0.6" if is_outro else ""
        bgm_chain = f"[1:a]atrim=0:{L:.3f},asetpts=PTS-STARTPTS,volume={bgm_vol}{fade_out}[bgm];"
    else:
        bgm_chain = f"aevalsrc=0.02*sin(2*PI*54*t):s=44100:d={L:.3f}[bgm];"

    sfx_chain = ""
    mix_in = "[vo][bgm]"
    n_in = 2
    if is_outro:
        brand_ms = int(round(float(row.get("brand_at") or 3.30) * 1000))
        sfx_chain = (
            f"aevalsrc='0.14*sin(2*PI*880*t)*exp(-14*t)+0.09*sin(2*PI*1320*t)*exp(-18*t)':s=44100:d=0.45,"
            f"adelay=1800|1800,apad=whole_dur={L:.3f}[ping];"
            f"aevalsrc='0.28*sin(2*PI*(64-28*t)*t)*exp(-4.5*t)':s=44100:d=0.85,"
            f"adelay={brand_ms}|{brand_ms},apad=whole_dur={L:.3f}[thud];"
        )
        mix_in = "[vo][bgm][ping][thud]"
        n_in = 4

    audio_m4a = BUILD_DIR / f"{sid}_audio.m4a"
    filt = (
        f"[0:a]aresample=44100,aformat=channel_layouts=stereo,"
        f"adelay={lead_ms}|{lead_ms},apad=whole_dur={L:.3f},volume=1.18[vo];"
        + bgm_chain + sfx_chain
        + f"{mix_in}amix=inputs={n_in}:duration=first:normalize=0,"
        + "alimiter=limit=0.84:level=disabled[aout]"
    )
    subprocess.run(
        [FFMPEG, "-y", "-v", "error", *inputs, "-filter_complex", filt,
         "-map", "[aout]", "-t", f"{L:.3f}", "-c:a", "aac", "-b:a", "192k", str(audio_m4a)],
        check=True,
    )

    # libass 以 288 为基准高度，按 1920 画布像素规格换算字号/边距
    k = 288.0 / 1920.0
    fs = round(SUB_SIZE_PX * k, 2)
    mv = int(round((1920 - SUB_BOTTOM_PX) * k))
    ml = int(round(SUB_MARGIN_LR_PX * k))
    outline = round(SUB_OUTLINE_PX * k, 2)
    srt_esc = str(srt_path).replace("\\", "/").replace(":", "\\:")
    style = (
        "FontName=Microsoft YaHei,Bold=1,"
        f"FontSize={fs},PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BackColour=&H64000000,"
        f"BorderStyle=1,Outline={outline},Shadow=0.2,Alignment=2,"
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
    """零跳帧接缝拼接：统一 PTS/帧率后按精确帧对齐做 xfade 进片尾。"""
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
    log(f"[SEAM] 精确帧对齐接缝: body={body_dur:.4f}s, xfade={XFADE_OUTRO:.2f}s, offset={offset:.4f}s")

    s7 = n_body
    filt = (
        v_norm + a_norm
        + f"{c_in}concat=n={n_body}:v=1:a=1[vbody0][abody];"
        + f"[vbody0]fps={FPS},settb=1/60000,format=yuv420p[vbody];"
        + f"[{s7}:v]setpts=PTS-STARTPTS,fps={FPS},settb=1/60000,format=yuv420p[v7];"
        + f"[{s7}:a]asetpts=PTS-STARTPTS,aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo[a7];"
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
    log(f"[SUCCESS] 成片输出: {FINAL_VIDEO} ({tot:.2f}s)")


def build_qa_9frames():
    tot = probe_duration(FINAL_VIDEO)
    fracs = [0.04, 0.14, 0.28, 0.42, 0.56, 0.70, 0.84, 0.968, 0.992]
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
    log(f"[QA] 九宫格质检图: {QA_PNG}")


async def main():
    sb = json.loads(STORYBOARD_PATH.read_text(encoding="utf-8"))
    voice_cfg = sb.get("voice")
    if isinstance(voice_cfg, dict):
        voice = voice_cfg.get("name") or "zh-CN-YunjianNeural"
        pitch = voice_cfg.get("pitch") or "-4Hz"
    else:
        voice = voice_cfg or "zh-CN-YunjianNeural"
        pitch = sb.get("pitch") or "-4Hz"

    rows = []
    for sc in sb["scenes"]:
        rows.append(await synth_scene_tts(sc, voice, pitch))

    total_est = sum(r["dur"] for r in rows) - XFADE_OUTRO
    log(f"[TIME] 全片预计总时长 {total_est:.2f}s（EP.08 苏伊士运河 · 六天多米诺）")
    cur = 0.0
    cues_map = {}
    srt_map = {}
    for i, r in enumerate(rows):
        nxt = cur + r["dur"] - (XFADE_OUTRO if i == len(rows) - 2 else 0.0)
        log(f"[TIME]   {r['id']:22s} {cur:6.2f} -> {nxt:6.2f} ({r['dur']:.2f}s)")
        cur = nxt
        cues_map[r["id"]] = build_scene_cues(r)
        srt_map[r["id"]] = build_scene_srt(r)
        log(f"[CUES]   {r['id']:22s} {cues_map[r['id']]}")

    write_master_srt(rows)
    if AUDIO_ONLY:
        log("[AUDIO_ONLY] 旁白与字幕轴生成完成。")
        return

    httpd, port = start_static_server(ROOT)
    try:
        raw_paths = []
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True, args=CHROME_ARGS)
            page = await browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
            for r in rows:
                raw_p = await render_scene_video(page, port, r, cues_map[r["id"]])
                raw_paths.append(raw_p)
            await browser.close()

        if FRAME_LIMIT > 0:
            probe_dir = BUILD_DIR / "probe"
            probe_dir.mkdir(exist_ok=True)
            for r, rp in zip(rows, raw_paths):
                subprocess.run(
                    [FFMPEG, "-y", "-v", "error", "-i", str(rp), str(probe_dir / f"{r['id']}_%02d.png")],
                    check=True,
                )
            log(f"[PROBE] 探针帧已导出至 {probe_dir}")
            return

        av_paths = [mux_scene_av(r, rp, srt_map[r["id"]]) for r, rp in zip(rows, raw_paths)]
        concat_final(av_paths, rows)
        build_qa_9frames()
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    asyncio.run(main())

