#!/usr/bin/env python3
"""
《经纬卷宗 · 时空多米诺》EP.09 基安海号 · 毒灰漂流 组装脚本
流程与 17_assemble_ep08_suez.py 一致，但完全由 storyboard.json 驱动：
  edge-tts 逐场配音 -> Playwright 逐帧 __SEEK__ 抓取 -> ffmpeg 字幕/低音铺底封装 -> 拼接 -> 九宫格 QA
差异点（EP.09 专属）：
  1. 片尾品牌落版与判决镜头同页（s08_verdict.html），用 ?brand=<秒> 门控，不再有独立 OUTRO 页；
  2. 每场的切割点由 storyboard.cuts_keywords 语义关键词换算，不写死；
  3. 渲染时抽样读取 window.__ERR__，任何镜头页 RENDER ERROR 直接抛错；
  4. 页面上限统一用 ?len= 控制，拼接为硬切（不做 xfade，避免吞掉片尾首字）。
输出：
  - output/ep09_khian_sea_v1.mp4 (1080x1920, 60fps)
  - data/episodes/ep09_khian_sea/qa_ep09_v1_9frames.png
  - data/episodes/ep09_khian_sea/subtitles_v1.srt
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
EP_ID = "ep09_khian_sea"
EP_DIR = ROOT / "data" / "episodes" / EP_ID
STORYBOARD_PATH = EP_DIR / "storyboard.json"
TTS_DIR = EP_DIR / "audio" / "tts_v1"
BUILD_DIR = ROOT / "output" / "ep09_khian_build_v1"
OUT_DIR = ROOT / "output"

FINAL_VIDEO = OUT_DIR / os.environ.get("JW_FINAL_NAME", "ep09_khian_sea_v1.mp4")
QA_PNG = EP_DIR / "qa_ep09_v1_9frames.png"
SUB_SRT = EP_DIR / "subtitles_v1.srt"

TTS_DIR.mkdir(parents=True, exist_ok=True)
BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

FPS = 60
VOICE_LEAD = 0.04
VOICE_TAIL = 0.12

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

# 字幕样式：storyboard.subtitle 的 1080x1920 像素规格，换算成 libass 的 288 基准
SUB_SIZE_PX = 54
SUB_MARGIN_LR_PX = 72
SUB_OUTLINE_PX = 3.2
SUB_BOTTOM_PX = 1500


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
    """去掉标点与空白，只保留会被念出来的字符（与 edge-tts 的 WordBoundary 对齐用）。"""
    return re.sub(r"[\s，。、；：？！“”‘’（）()—\-·,.?!:《》/]+", "", s or "")


def start_static_server(directory: Path):
    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    handler = lambda *a, **kw: QuietHandler(*a, directory=str(directory), **kw)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


async def _tts_stream(text, voice, rate, pitch, path: Path) -> list:
    """把 edge-tts 的流写盘并收集 WordBoundary；单场 120s 内必须结束，否则上层重试。"""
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
    rate = scene.get("rate", "+2%")

    if FORCE or (sid in FORCE_IDS) or (not raw_mp3.exists()) or (not meta_json.exists()):
        boundaries = []
        for attempt in range(1, 4):
            try:
                boundaries = await asyncio.wait_for(
                    _tts_stream(tts_text, voice, rate, pitch, raw_mp3), timeout=120
                )
                break
            except Exception as exc:  # 网络抖动 / 长文本卡流 -> 重试
                log(f"[VOX] {sid} tts attempt {attempt} failed: {exc}")
                await asyncio.sleep(1.5)
        else:
            raise RuntimeError(f"{sid}: edge-tts 连续三次失败")
        meta_json.write_text(json.dumps({"boundaries": boundaries}, ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        boundaries = json.loads(meta_json.read_text(encoding="utf-8")).get("boundaries", [])

    # 温和去首尾纯静音（-54dB）+ 极短尾垫；不做变速，保持自然语速
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", "-i", str(raw_mp3),
            "-af",
            "silenceremove=start_periods=1:start_duration=0:start_threshold=-54dB,"
            "areverse,silenceremove=start_periods=1:start_duration=0:start_threshold=-54dB,areverse,"
            "apad=pad_dur=0.12",
            "-ar", "44100", "-ac", "2", str(clean_wav),
        ],
        check=True,
    )
    vo_dur = probe_duration(clean_wav)

    tail_pad = float(scene.get("tail_pause", VOICE_TAIL))
    prov_dur = round(VOICE_LEAD + vo_dur + tail_pad, 3)

    row = {
        "id": sid,
        "scene": scene,
        "wav": clean_wav,
        "vo_dur": vo_dur,
        "dur": prov_dur,
        "brand_at": 0.0,
        "lead_trim": 0.0,
        "boundaries": boundaries,
    }

    brand_at = 0.0
    if scene.get("brand_keyword"):
        brand_at = round(max(0.40, find_cue(row, scene["brand_keyword"]) + 0.55), 3)
        hold = float(scene.get("brand_hold", 1.80))
        row["dur"] = round(max(prov_dur, brand_at + hold), 3)
    row["brand_at"] = brand_at

    log(f"[VOX] {sid:14s} vo={vo_dur:6.2f}s -> scene={row['dur']:6.2f}s"
        + (f" brand@{brand_at:.2f}s" if brand_at else "")
        + f" (boundaries={len(boundaries)})")
    return row


def char_timeline(row: dict) -> tuple[str, list[float]]:
    """把 edge-tts 的 WordBoundary 展开成逐字时间轴（与旁白去掉标点后的字符串一一对应）。"""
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
    return disp, [VOICE_LEAD + t for t in times]


def find_cue(row: dict, keyword: str, end_of_word: bool = False) -> float:
    disp, times = char_timeline(row)
    kw = _spoken_chars(keyword)
    pos = disp.find(kw)
    if pos < 0:
        raise KeyError(f"{row['id']}: cue keyword not spoken: {keyword!r}")
    idx = min(len(times) - 1, pos + len(kw) - 1) if end_of_word else pos
    extra = 0.12 if end_of_word else 0.0
    return round(min(row["dur"] - 0.12, max(0.05, times[idx] - 0.10 + extra)), 3)


def cuts_from(row: dict) -> str:
    """语义关键词时刻 -> 0~1 镜头分界比例（严格单调；每镜保底 1.30s，避免尾镜一闪而过）。"""
    kws = list(row["scene"].get("cuts_keywords") or [])
    L = row["dur"]
    gap = max(0.05, min(0.18, 1.30 / L))
    fracs, prev = [], 0.0
    for kw in kws:
        f = find_cue(row, kw) / L
        f = max(prev + gap, min(1.0 - gap, f))
        fracs.append(round(f, 4))
        prev = f
    return ",".join(f"{v:.4f}" for v in fracs)


def build_scene_cues(row: dict) -> dict:
    """每张镜头页的 query 参数：?len=&cuts=&mode=&brand= —— 全部由 storyboard 推导。"""
    q = {"len": f"{row['dur']:.3f}"}
    scene = row["scene"]
    if scene.get("mode"):
        q["mode"] = scene["mode"]
    if scene.get("cuts_keywords"):
        q["cuts"] = cuts_from(row)
    if scene.get("brand_keyword"):
        q["brand"] = f"{row['brand_at']:.3f}"
    for k, v in (scene.get("page_params") or {}).items():
        q[str(k)] = str(v)
    return q


def build_scene_srt(row: dict) -> Path:
    """单场字幕：<=13 字/行，按语义短句字数占比分配，片尾严格在品牌落版前消失。"""
    sid = row["id"]
    srt_path = BUILD_DIR / f"{sid}.srt"
    scene = row["scene"]
    text = scene["narration"]

    segs = [s for s in (scene.get("sub_segs") or []) if s.strip()]
    if not segs:
        raw_segs = [s.strip() for s in re.split(r"[，。？！、；：]+", text) if s.strip()]
        for s in raw_segs:
            if len(s) <= 13:
                segs.append(s)
            else:
                half = max(1, len(s) // 2)
                segs.append(s[:half])
                segs.append(s[half:])

    vo_end = VOICE_LEAD + row["vo_dur"]
    brand_at = float(row.get("brand_at") or 0.0)
    end_limit = min(vo_end, brand_at - 0.10) if brand_at else vo_end

    weights = [max(1, len(_spoken_chars(s))) for s in segs]
    tot_w = float(sum(weights))
    cues, acc = [], 0.0
    for seg, w in zip(segs, weights):
        t0 = VOICE_LEAD + row["vo_dur"] * (acc / tot_w)
        acc += w
        t1 = VOICE_LEAD + row["vo_dur"] * (acc / tot_w)
        cues.append([t0, min(vo_end, t1), seg])

    for i in range(len(cues) - 1):
        if cues[i][1] > cues[i + 1][0] - 0.02:
            cues[i][1] = max(cues[i][0] + 0.15, cues[i + 1][0] - 0.02)

    kept = []
    for t0, t1, seg in cues:
        if t0 >= end_limit - 0.06:
            continue
        kept.append((t0, min(t1, end_limit), seg))

    lines = []
    for idx, (t0, t1, seg) in enumerate(kept, 1):
        lines += [str(idx), f"{fmt_srt(t0)} --> {fmt_srt(t1)}", seg, ""]
    srt_path.write_text("\n".join(lines), encoding="utf-8")
    if len(kept) < len(cues):
        log(f"[SUB] {sid} 品牌落版前截断 {len(cues) - len(kept)} 行字幕（brand@{brand_at:.2f}s）")
    return srt_path


def write_master_srt(rows: list[dict]):
    """汇总全片时间轴字幕（硬切拼接，直接按场时长累加）。"""
    all_lines, offset, idx = [], 0.0, 1
    for row in rows:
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
        offset += row["dur"]
    SUB_SRT.write_text("\n".join(all_lines), encoding="utf-8")
    log(f"[SUB] 汇总写出 {SUB_SRT.name}：{idx - 1} 条")



async def wait_tiles(page, ms: int):
    await page.evaluate(f"() => window.__WAIT_TILES__ ? window.__WAIT_TILES__({ms}) : true")


async def render_scene_video(page, port: int, row: dict, cues: dict) -> Path:
    sid = row["id"]
    raw_mp4 = BUILD_DIR / f"{sid}_raw.mp4"
    if (not FORCE) and (sid not in FORCE_IDS) and raw_mp4.exists() and FRAME_LIMIT == 0:
        log(f"[CACHE] 复用 {sid}_raw.mp4")
        return raw_mp4

    rel_html = row["scene"]["html"]
    url_path = rel_html if rel_html.startswith("templates/") else f"/data/episodes/{EP_ID}/{rel_html}"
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
    n_shots = int(row["scene"].get("n") or 1)
    if row["scene"].get("mode"):
        got_mode = await page.evaluate("() => window.__MODE__ || ''")
        if got_mode != row["scene"]["mode"]:
            raise RuntimeError(f"{sid}: mode mismatch page={got_mode!r} expect={row['scene']['mode']!r}")

    # 预热：把每个镜头的首帧都画一遍，避免首帧丢图
    cuts = [float(v) for v in (cues.get("cuts") or "").split(",") if v]
    probe_ts = sorted({0.0, *[(cuts[i - 1] if i else 0.0) * L + 0.02 for i in range(n_shots)]})
    for pt in probe_ts + [L * 0.5, L * 0.95]:
        await page.evaluate(f"window.__SEEK__({min(L - 0.02, pt):.4f})")
        await wait_tiles(page, 8000)

    # 抽样自检时间点：每镜中点 + 每 2s
    check_ts = set()
    bounds = [0.0, *[c * L for c in cuts], L]
    for i in range(len(bounds) - 1):
        check_ts.add(round((bounds[i] + bounds[i + 1]) / 2.0, 3))
    t = 1.0
    while t < L:
        check_ts.add(round(t, 3))
        t += 2.0
    check_frames = {min(total_frames - 1, max(0, int(round(ts * FPS)))) for ts in check_ts}

    errors = []
    t_start = time.time()
    for i in range(total_frames):
        if FRAME_LIMIT > 0:
            t = 0.0 if total_frames == 1 else (L * i / float(total_frames - 1))
        else:
            t = i / float(FPS)
        await page.evaluate(f"window.__SEEK__({t:.5f})")
        if i in check_frames:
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
            eta = (total_frames - i - 1) * (el / (i + 1)) / 60.0
            log(f"    {sid} {i+1}/{total_frames} t={t:.2f}s avg {el/(i+1)*1000:.0f}ms | ETA {eta:.1f}min")

    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed for {sid}")
    if errors:
        detail = "; ".join(f"t={a}s: {b}" for a, b in errors[:5])
        raise RuntimeError(f"{sid}: RENDER ERROR overlay at {len(errors)} sampled frame(s) -> {detail}")
    log(f"  [OK] {sid} 完成 ({time.time()-t_start:.1f}s, err-check {len(check_frames)} frames clean)")
    return raw_mp4



def mux_scene_av(row: dict, raw_mp4: Path, srt_path: Path) -> Path:
    """单场独立封装：旁白 + 低音铺底（+ 片尾品牌 ping/thud）+ 烧字幕，严禁跨场抢跑。"""
    sid = row["id"]
    out_av = BUILD_DIR / f"{sid}_av.mp4"
    L = row["dur"]
    brand_at = float(row.get("brand_at") or 0.0)
    lead_ms = int(round(VOICE_LEAD * 1000))

    bgm_path = next((p for p in BGM_CANDIDATES if p.exists()), None)
    inputs = ["-i", str(row["wav"])]
    if bgm_path:
        inputs += ["-stream_loop", "-1", "-i", str(bgm_path)]
        bgm_vol = "0.18" if brand_at else "0.14"
        fade_out = f",afade=t=out:st={L-0.6:.3f}:d=0.6" if brand_at else ""
        bgm_chain = f"[1:a]atrim=0:{L:.3f},asetpts=PTS-STARTPTS,volume={bgm_vol}{fade_out}[bgm];"
    else:
        bgm_chain = f"aevalsrc=0.02*sin(2*PI*54*t):s=44100:d={L:.3f}[bgm];"

    sfx_chain, mix_in, n_in = "", "[vo][bgm]", 2
    if brand_at:
        brand_ms = int(round(brand_at * 1000))
        sfx_chain = (
            f"aevalsrc='0.14*sin(2*PI*880*t)*exp(-14*t)+0.09*sin(2*PI*1320*t)*exp(-18*t)':s=44100:d=0.45,"
            f"adelay={brand_ms}|{brand_ms},apad=whole_dur={L:.3f}[ping];"
            f"aevalsrc='0.28*sin(2*PI*(64-28*t)*t)*exp(-4.5*t)':s=44100:d=0.85,"
            f"adelay={brand_ms}|{brand_ms},apad=whole_dur={L:.3f}[thud];"
        )
        mix_in, n_in = "[vo][bgm][ping][thud]", 4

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
    """硬切拼接：所有场统一 PTS/帧率后 concat，不做跨场 crossfade（避免吞掉下一场首字）。"""
    n = len(av_paths)
    in_args = []
    for p in av_paths:
        in_args += ["-i", str(p)]

    v_norm = "".join(
        f"[{i}:v]setpts=PTS-STARTPTS,fps={FPS},settb=1/60000,format=yuv420p[bv{i}];" for i in range(n)
    )
    a_norm = "".join(
        f"[{i}:a]asetpts=PTS-STARTPTS,aresample=44100,aformat=sample_fmts=fltp:channel_layouts=stereo[ba{i}];"
        for i in range(n)
    )
    c_in = "".join(f"[bv{i}][ba{i}]" for i in range(n))
    filt = v_norm + a_norm + f"{c_in}concat=n={n}:v=1:a=1[vout][aout]"

    expect = sum(r["dur"] for r in rows)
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
    log(f"[SUCCESS] 成片输出: {FINAL_VIDEO} ({tot:.2f}s / 预期 {expect:.2f}s)")
    if abs(tot - expect) > 0.6:
        raise RuntimeError(f"成片时长偏差过大: {tot:.2f}s vs {expect:.2f}s")
    return tot



def build_qa_9frames():
    tot = probe_duration(FINAL_VIDEO)
    fracs = [0.03, 0.13, 0.26, 0.40, 0.54, 0.68, 0.82, 0.955, 0.992]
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

    total = sum(r["dur"] for r in rows)
    log(f"[TIME] 全片总时长 {total:.2f}s · {len(rows)} 场 / {sum(int(r['scene'].get('n') or 0) for r in rows)} 镜（EP.09 基安海号 · 毒灰漂流）")
    cur = 0.0
    cues_map, srt_map = {}, {}
    for r in rows:
        log(f"[TIME]   {r['id']:14s} {cur:6.2f} -> {cur + r['dur']:6.2f} ({r['dur']:.2f}s)")
        cur += r["dur"]
        cues_map[r["id"]] = build_scene_cues(r)
        srt_map[r["id"]] = build_scene_srt(r)
        log(f"[CUES]   {r['id']:14s} {cues_map[r['id']]}")

    write_master_srt(rows)
    if AUDIO_ONLY:
        log("[AUDIO_ONLY] 旁白与字幕轴生成完成，跳过渲染。")
        return

    render_rows = [r for r in rows if (not ONLY_IDS) or (r["id"] in ONLY_IDS)]
    if len(render_rows) != len(rows):
        log(f"[ONLY] 仅渲染 {[r['id'] for r in render_rows]}")

    httpd, port = start_static_server(ROOT)
    try:
        raw_paths = []
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True, args=CHROME_ARGS)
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
            log(f"[PROBE] 探针帧已导出至 {probe_dir}")
            return

        av_paths = [mux_scene_av(r, rp, srt_map[r["id"]]) for r, rp in zip(render_rows, raw_paths)]
        concat_final(av_paths, render_rows)
        if not ONLY_IDS:
            build_qa_9frames()
    finally:
        httpd.shutdown()


if __name__ == "__main__":
    asyncio.run(main())

