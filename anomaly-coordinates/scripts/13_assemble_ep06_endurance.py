#!/usr/bin/env python3
"""
《经纬卷宗 · 时空多米诺》EP06 坚忍号（1914 600天冰海漂流）专版渲染组装脚本
========================================================================
输出：1080x1920 / 60fps / ~95s
      anomaly-coordinates/output/ep06_endurance_v1.mp4
      anomaly-coordinates/data/episodes/ep06_endurance/qa_ep06_v1_9frames.png

核心铁律（继承 EP05 v6_final 实战规范）：
  1) 逐镜独立封装 A/V 子片段（末尾留白 <= 0.10s），再用 ffmpeg concat 拼接，零跨镜抢跑；
  2) S06 -> S07 接缝采用 0.25s 平滑叠化（xfade），总时长分毫不差；
  3) S07 写实卫星地球极薄羽化大气微光（<= 8px / alpha <= 0.22）+ 末 1.2s 整体压暗至 25%；
  4) alimiter=limit=0.84:level=disabled 防削波；支持 JW_FRAME_LIMIT=3 快速探针目检。
"""
import asyncio
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlencode

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent          # anomaly-coordinates
PROJ = ROOT.parent                                     # shortvideo
EP_DIR = ROOT / "03_episodes" / "ep06_endurance"
DATA_DIR = ROOT / "data" / "episodes" / "ep06_endurance"
STORYBOARD_PATH = EP_DIR / "storyboard.json"
SUBTITLE_PATH = DATA_DIR / "subtitles_v3.srt"
AUDIO_PLAN_PATH = DATA_DIR / "audio_plan.json"
VOICE_DIR = EP_DIR / "audio"
TTS_CACHE_DIR = VOICE_DIR / "tts_v3"

BGM_CANDIDATES = [
    DATA_DIR / "_endurance_build" / "ep06_bgm.wav",
    ROOT / "assets" / "audio" / "bgm_dark_drone.wav",
]

DEFAULT_VOICE = "zh-CN-YunjianNeural"
DEFAULT_RATE = "+24%"
DEFAULT_PITCH = "-4Hz"
VOICE_LEAD = 0.04
VOICE_TAIL = 0.06
SCENE_TAIL_PAD = round(VOICE_LEAD + VOICE_TAIL, 3)     # 0.10s
TARGET_DURATION_FALLBACK = 98.0
MAX_SCENE_TEMPO = 1.06     # v3 铁律：严禁赶火车语速，保持自然纪录片节奏（最高 <= 1.06x）
OUTRO_SCENE_ID = "S07_TUNGUSKA_OUTRO"
OUTRO_BRAND_EXTRA = 1.30   # 最后 1.3s：0.30s 压暗至12%+虚化淡入 + 1.00s 暗金“时空多米诺”停留收尾
OUTRO_XFADE_SEC = 0.25

BUILD_DIR = ROOT / "output" / "ep06_endurance_build_v3"
OUTPUT_DIR = ROOT / "output"
FINAL_VIDEO = OUTPUT_DIR / os.environ.get("JW_FINAL_NAME", "ep06_endurance_v3.mp4")
QA_PNG_PATH = DATA_DIR / "qa_ep06_v3_9frames.png"
PROBE_DIR = PROJ / "_qa_ep06" / "probe"
RENDER_LOG = PROJ / "_render_log_ep06.txt"

FRAME_LIMIT = int(os.environ.get("JW_FRAME_LIMIT", "0"))
ONLY = {s.strip() for s in os.environ.get("JW_ONLY", "").replace(" ", ",").split(",") if s.strip()}
FORCE = os.environ.get("JW_FORCE", "") == "1"
FORCE_IDS = {s.strip() for s in os.environ.get("JW_FORCE_IDS", "").replace(" ", ",").split(",") if s.strip()}
AUDIO_ONLY = os.environ.get("JW_AUDIO_ONLY", "") == "1"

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

CANONICAL_SCENE_ORDER = [
    "S01_ICE_CRUSH",
    "S02_DEADZONE_COORDS",
    "S03_FLOE_DRIFT",
    "S04_ELEPHANT_SEXTANT",
    "S05_SCOTIA_CROSSING",
    "S06_RESCUE_COMPLETE",
    "S07_TUNGUSKA_OUTRO",
]

# 白色主字幕整体上移 +25px，彻底避开抖音底部标题栏遮挡
SCENE_SETUP = {
    "S01_ICE_CRUSH":         {"has_tiles": False, "sub_margin_v": 225, "sub_box": False},
    "S02_DEADZONE_COORDS":   {"has_tiles": True,  "sub_margin_v": 465, "sub_box": False},
    "S03_FLOE_DRIFT":        {"has_tiles": True,  "sub_margin_v": 465, "sub_box": False},
    "S04_ELEPHANT_SEXTANT":  {"has_tiles": True,  "sub_margin_v": 465, "sub_box": False},
    "S05_SCOTIA_CROSSING":   {"has_tiles": True,  "sub_margin_v": 465, "sub_box": False},
    "S06_RESCUE_COMPLETE":   {"has_tiles": True,  "sub_margin_v": 465, "sub_box": False},
    "S07_TUNGUSKA_OUTRO":    {"has_tiles": False, "sub_margin_v": 465, "sub_box": False},
}


def ffmpeg_exe() -> str:
    local = PROJ / "tools" / "ffmpeg" / "ffmpeg.exe"
    if local.exists():
        return str(local)
    return shutil.which("ffmpeg") or "ffmpeg"


FFMPEG = ffmpeg_exe()


def log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        print(line.encode("gbk", "replace").decode("gbk"), flush=True)
    try:
        with RENDER_LOG.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except OSError:
        pass


def probe_duration_sec(path: Path) -> float:
    try:
        res = subprocess.run(
            [FFMPEG, "-hide_banner", "-i", str(path)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        )
    except Exception:
        return 0.0
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", res.stderr or "")
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def frame_luma(path: Path, t: float, w: int = 96, h: int = 170) -> float:
    try:
        res = subprocess.run(
            [FFMPEG, "-v", "error", "-nostdin", "-ss", f"{max(0.0, float(t)):.3f}",
             "-i", str(path), "-frames:v", "1", "-vf", f"scale={w}:{h}",
             "-pix_fmt", "gray", "-f", "rawvideo", "-"],
            capture_output=True, timeout=120,
        )
    except Exception:
        return -1.0
    data = res.stdout or b""
    return (sum(data[: w * h]) / float(w * h)) if len(data) >= w * h else -1.0


def assert_frames_visible(path: Path, samples: int = 7, min_luma: float = 3.0,
                          min_visible: float = 0.7, label: str = "") -> None:
    total = probe_duration_sec(path)
    if total <= 0:
        raise RuntimeError(f"{label or path.name} 不可读或时长为 0")
    prof = [frame_luma(path, total * (i + 0.5) / float(samples)) for i in range(samples)]
    ok = [v for v in prof if v >= min_luma]
    log(f"[CHECK] {label or path.name} 亮度 " + " ".join(f"{v:.1f}" for v in prof)
        + f" · 可见 {len(ok)}/{len(prof)}")
    if len(ok) / float(len(prof)) < min_visible:
        raise RuntimeError(f"{label or path.name} 判定为黑屏（仅 {len(ok)}/{len(prof)} 帧可见）")


def _tts_key(sc: dict) -> str:
    payload = json.dumps(
        {k: sc.get(k) for k in ("id", "text", "tts_text", "voice", "rate", "pitch")},
        ensure_ascii=False, sort_keys=True,
    )
    return hashlib.sha1(payload.encode("utf-8")).hexdigest()[:16]


async def _tts_one(sc: dict) -> tuple:
    import edge_tts

    voice = sc.get("voice") or DEFAULT_VOICE
    rate = sc.get("rate") or DEFAULT_RATE
    pitch = sc.get("pitch") or DEFAULT_PITCH
    spoken_text = sc.get("tts_text") or sc["text"]
    TTS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    mp3 = TTS_CACHE_DIR / f"{sc['id']}.mp3"
    meta = mp3.with_suffix(".mp3.json")
    key = _tts_key(sc)

    if mp3.exists() and meta.exists():
        try:
            old = json.loads(meta.read_text(encoding="utf-8"))
        except Exception:
            old = {}
        if old.get("key") == key and mp3.stat().st_size > 2048 and "boundaries" in old:
            dur = probe_duration_sec(mp3)
            if dur > 0.3:
                log(f"[VOX] {sc['id']} 复用缓存 {dur:.2f}s")
                return mp3, dur

    last_err = None
    for attempt in range(1, 4):
        try:
            comm = edge_tts.Communicate(spoken_text, voice=voice, rate=rate, pitch=pitch)
            audio = bytearray()
            boundaries = []
            async for chunk in comm.stream():
                ctype = chunk.get("type")
                if ctype == "audio":
                    audio.extend(chunk.get("data") or b"")
                elif ctype in ("WordBoundary", "SentenceBoundary"):
                    boundaries.append({
                        "type": ctype,
                        "text": chunk.get("text") or "",
                        "offset": chunk.get("offset"),
                        "duration": chunk.get("duration"),
                    })
            mp3.write_bytes(bytes(audio))
            dur = probe_duration_sec(mp3)
            if dur <= 0.3 or not boundaries:
                raise RuntimeError(f"合成异常 dur={dur:.2f}s boundaries={len(boundaries)}")
            meta.write_text(json.dumps({
                "key": key, "id": sc["id"], "voice": voice, "rate": rate, "pitch": pitch,
                "text": sc["text"], "tts_text": spoken_text,
                "duration_sec": round(dur, 3), "boundaries": boundaries,
            }, ensure_ascii=False, indent=2), encoding="utf-8")
            log(f"[VOX] {sc['id']} 合成完成 {dur:.2f}s · {len(boundaries)} 个边界")
            return mp3, dur
        except Exception as exc:
            last_err = exc
            log(f"[VOX] {sc['id']} 第 {attempt} 次失败：{exc}")
            await asyncio.sleep(1.2 * attempt)
    raise RuntimeError(f"{sc['id']} TTS 三次均失败：{last_err}")


async def build_audio_timeline(scenes: list, sb: dict) -> list:
    results = await asyncio.gather(*[_tts_one(sc) for sc in scenes])
    raw = {sc["id"]: dur for sc, (_p, dur) in zip(scenes, results)}
    files = {sc["id"]: path for sc, (path, _d) in zip(scenes, results)}

    target = float(sb.get("target_duration_sec") or TARGET_DURATION_FALLBACK)
    pad = SCENE_TAIL_PAD

    # 支持 S01 (~7.2s) 与 S07 (<=7.4s) 通过 slot_sec 精准锁定槽位
    pinned = {}
    for sc in scenes:
        want = sc.get("slot_sec")
        if not want:
            continue
        want = float(want)
        extra = OUTRO_BRAND_EXTRA if sc["id"] == OUTRO_SCENE_ID else 0.0
        avail = max(0.5, want - pad - extra)
        tempo_i = max(0.92, min(MAX_SCENE_TEMPO, raw[sc["id"]] / avail))
        slot = raw[sc["id"]] / tempo_i + pad + extra
        pinned[sc["id"]] = (slot, tempo_i)

    free_ids = [sc["id"] for sc in scenes if sc["id"] not in pinned]
    free_raw = sum(raw[sid] for sid in free_ids)
    fixed = sum(s for s, _t in pinned.values()) + len(free_ids) * pad
    budget = target - fixed
    tempo = 1.0 if (free_raw <= 0.1 or budget <= 0.1) else free_raw / budget
    tempo = max(1.0, min(MAX_SCENE_TEMPO, tempo))

    rows, cursor = [], 0.0
    for sc in scenes:
        sid = sc["id"]
        dur = raw[sid]
        if sid in pinned:
            slot, tempo_i = pinned[sid]
        else:
            tempo_i = tempo
            slot = dur / tempo_i + pad + (OUTRO_BRAND_EXTRA if sid == OUTRO_SCENE_ID else 0.0)
        nar_end = cursor + VOICE_LEAD + dur / tempo_i
        rows.append({
            "id": sid, "file": str(files[sid]), "text": sc["text"],
            "tts_text": sc.get("tts_text") or sc["text"],
            "raw_dur": round(dur, 3), "tempo": round(tempo_i, 4),
            "start": round(cursor, 3), "end": round(cursor + slot, 3),
            "dur": round(slot, 3), "audio_start": round(cursor + VOICE_LEAD, 3),
            "narration_end": round(nar_end, 3),
        })
        cursor += slot

    AUDIO_PLAN_PATH.write_text(json.dumps({
        "episode_id": "ep06_endurance", "total": round(cursor, 3), "scenes": rows,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    log(f"[TIME] 总时长 {cursor:.2f}s（目标 {target:.0f}s，统一语速 ×{tempo:.3f}）")
    for r in rows:
        log(f"[TIME]   {r['id']:<24} {r['start']:>7.2f} → {r['end']:>7.2f} ({r['dur']:>5.2f}s) 旁白 {r['raw_dur']:.2f}s")
    return rows


# --- 字幕对齐（WordBoundary -> SRT -> 1080x1920 ASS）---
SUB_PUNCT_SET = set("，。、；：！？…—·“”‘’（）()《》〈〉【】, .!?;:\"'\u3000")
SUB_CUE_GAP = 0.06
SUB_MAX_WIDTH = 17.5


def _spoken_chars(text: str) -> str:
    return "".join(ch for ch in str(text) if ch not in SUB_PUNCT_SET)


def _split_cues(text: str) -> list:
    cues, buf, spoken, cue_spoken = [], [], 0, 0
    raw = str(text)
    for i, ch in enumerate(raw):
        if ch == "." and 0 < i < len(raw) - 1 and raw[i - 1].isdigit() and raw[i + 1].isdigit():
            buf.append(ch)
            continue
        if ch in SUB_PUNCT_SET:
            if buf:
                cues.append(("".join(buf).strip(), cue_spoken))
                buf, cue_spoken = [], spoken
            continue
        buf.append(ch)
        spoken += 1
    if buf:
        cues.append(("".join(buf).strip(), cue_spoken))
    return [(c, i) for c, i in cues if c]


def _boundary_seconds(raw) -> float:
    try:
        v = float(raw)
    except (TypeError, ValueError):
        return -1.0
    return -1.0 if v <= 0 else (v / 1e7 if v > 5e5 else v / 1e3)


def _srt_time(t: float) -> str:
    t = max(0.0, float(t))
    h, m, s = int(t // 3600), int((t % 3600) // 60), int(t % 60)
    ms = int(round((t - int(t)) * 1000))
    if ms == 1000:
        s += 1
        ms = 0
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _ass_time(t: float) -> str:
    t = max(0.0, float(t))
    h, m, s = int(t // 3600), int((t % 3600) // 60), int(t % 60)
    cs = int(round((t - int(t)) * 100))
    if cs == 100:
        s += 1
        cs = 0
    return f"{h:d}:{m:02d}:{s:02d}.{cs:02d}"


def write_subtitles_v1(rows: list) -> Path:
    entries = []
    for row in rows:
        sid = row["id"]
        text = str(row["text"])
        tts_text = str(row.get("tts_text") or text)
        tempo = float(row.get("tempo") or 1.0)
        a0 = float(row["audio_start"])
        row_end = float(row["narration_end"]) if sid == OUTRO_SCENE_ID else float(row["end"])
        raw_dur = float(row["raw_dur"])
        try:
            meta = json.loads(Path(row["file"]).with_suffix(".mp3.json").read_text(encoding="utf-8"))
        except Exception:
            meta = {}

        cues = _split_cues(text)
        spoken_disp = _spoken_chars(text)
        total_spoken = max(1, len(spoken_disp))

        times = None
        if "boundaries" in meta and len(_spoken_chars(tts_text)) == len(spoken_disp):
            chars, btimes = [], []
            for b in meta.get("boundaries") or []:
                t0 = _boundary_seconds(b.get("offset"))
                piece = _spoken_chars(b.get("text") or "")
                if t0 < 0 or not piece:
                    continue
                bd = _boundary_seconds(b.get("duration"))
                step = (bd / len(piece)) if bd > 0 else 0.06
                for k, ch in enumerate(piece):
                    chars.append(ch)
                    btimes.append(t0 + step * k)
            track = "".join(chars)
            if track:
                arr = [None] * total_spoken
                sm = difflib.SequenceMatcher(None, spoken_disp, track, autojunk=False)
                matched = 0
                for a, b, sz in sm.get_matching_blocks():
                    if sz > 0:
                        matched += sz
                        for k in range(sz):
                            arr[a + k] = btimes[b + k]
                if matched / float(total_spoken) >= 0.6:
                    idx = [i for i, v in enumerate(arr) if v is not None]
                    step_fb = raw_dur / total_spoken
                    for i in range(idx[0]):
                        arr[i] = max(0.0, arr[idx[0]] - step_fb * (idx[0] - i))
                    for p, q in zip(idx, idx[1:]):
                        for k in range(p + 1, q):
                            arr[k] = arr[p] + (arr[q] - arr[p]) * (k - p) / (q - p)
                    for i in range(idx[-1] + 1, total_spoken):
                        arr[i] = arr[idx[-1]] + step_fb * (i - idx[-1])
                    for i in range(1, total_spoken):
                        arr[i] = max(arr[i], arr[i - 1])
                    times = arr
        if times is None:
            times = [raw_dur * i / float(total_spoken) for i in range(total_spoken)]

        marks = [[times[min(max(0, sp_idx), total_spoken - 1)], ct] for ct, sp_idx in cues]
        for k, m in enumerate(marks):
            t_end = (marks[k + 1][0] - SUB_CUE_GAP) if k + 1 < len(marks) else raw_dur
            m.append(max(m[0] + 0.35, t_end))

        for t_start, ct, t_end in marks:
            s = max(a0, min(a0 + max(0.0, t_start) / tempo, row_end - 0.25))
            e = max(s + 0.30, min(a0 + min(raw_dur, t_end) / tempo, row_end - 0.02))
            if e > s:
                entries.append((s, e, ct, sid))

    entries.sort(key=lambda x: x[0])
    lines = []
    for i, (s, e, text, _sid) in enumerate(entries, 1):
        lines += [str(i), f"{_srt_time(s)} --> {_srt_time(min(e, s + 9.0))}", text, ""]
    SUBTITLE_PATH.write_text("\n".join(lines), encoding="utf-8")
    log(f"[SUB] 写出 {SUBTITLE_PATH.name}：{len(entries)} 条（{_srt_time(entries[0][0])} → {_srt_time(entries[-1][1])}）")
    return SUBTITLE_PATH


def _disp_width(text: str) -> float:
    return sum(0.55 if ord(ch) < 0x2E80 else 1.0 for ch in text)


def _wrap_two_lines(text: str, width: float = SUB_MAX_WIDTH) -> str:
    if _disp_width(text) <= width:
        return text
    # 尽量均分两行，避免孤字
    target = _disp_width(text) / 2.0
    w, cut = 0.0, len(text) // 2
    for i, ch in enumerate(text):
        w += 0.55 if ord(ch) < 0x2E80 else 1.0
        if w >= target:
            cut = i + 1
            break
    return text[:cut] + "\\N" + text[cut:]


def srt_to_ass(srt_path: Path, ass_path: Path, rows: list) -> Path:
    raw = srt_path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    blocks = re.split(r"\n\s*\n", raw.strip())
    spans = [(float(r["start"]), float(r["end"]), r["id"]) for r in rows]

    def style_of(t: float):
        for s, e, sid in spans:
            if s <= t < e:
                cfg = SCENE_SETUP.get(sid, {})
                return int(cfg.get("sub_margin_v", 440)), bool(cfg.get("sub_box", False))
        return 440, False

    events, used = [], {}
    for blk in blocks:
        lns = [ln for ln in blk.split("\n") if ln.strip()]
        if len(lns) < 3:
            continue
        m = re.match(r"\s*(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", lns[1])
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        s0 = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000.0
        s1 = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000.0
        txt = _wrap_two_lines(" ".join(lns[2:]).strip())
        mv, box = style_of((s0 + s1) * 0.5)
        sname = f"EP06_M{mv}{'B' if box else ''}"
        used[sname] = (mv, box)
        events.append((s0, s1, sname, txt))

    head = [
        "[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920",
        "WrapStyle: 2", "ScaledBorderAndShadow: yes", "YCbCr Matrix: TV.709", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
        "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, "
        "BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
    ]
    for sname, (mv, box) in sorted(used.items()):
        bs = 3 if box else 1
        ol = 15.0 if box else 3.0
        sh = 0.0 if box else 1.6
        bc = "&H78000000" if box else "&H96000000"
        head.append(
            f"Style: {sname},Microsoft YaHei,50,&H00F2EAE0,&H000000FF,&H00100808,{bc},"
            f"-1,0,0,0,100,100,1.2,0,{bs},{ol},{sh},2,72,72,{mv},1"
        )
    head += ["", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
    for s0, s1, sname, txt in events:
        head.append(f"Dialogue: 0,{_ass_time(s0)},{_ass_time(s1)},{sname},,0,0,0,,{txt}")
    ass_path.write_text("\n".join(head) + "\n", encoding="utf-8")
    return ass_path


async def capture_scene(page, scene: dict, setup: dict, out_mp4: Path, fps: int,
                        duration: float, query: dict) -> None:
    full_frames = max(1, int(round(duration * fps)))
    total_frames = min(full_frames, FRAME_LIMIT) if FRAME_LIMIT > 0 else full_frames
    probe = total_frames < full_frames

    src = (ROOT / scene["source"]).resolve()
    q = {"render": "1", **query}
    url = f"{src.as_uri()}?{urlencode(q)}"
    log(f"  goto: {src.name}?{urlencode(q)}")
    await page.goto(url, wait_until="domcontentloaded", timeout=120000)
    await page.wait_for_function(
        "() => typeof window.setSimTime === 'function' && "
        "(window.__SIM_READY__ === true || typeof window.__SIM_ERROR__ === 'string')",
        timeout=120000, polling=150,
    )
    err = await page.evaluate("() => window.__SIM_ERROR__ || ''")
    if err:
        raise RuntimeError(f"{scene['id']} 页面自检失败：{err}")

    if setup.get("has_tiles"):
        await page.evaluate("() => window.__WAIT_TILES__ ? window.__WAIT_TILES__(4000) : true")
        await page.wait_for_timeout(180)
    await page.screenshot(type="jpeg", quality=94)

    cmd = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-r", str(fps), "-movflags", "+faststart", str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    t0 = time.perf_counter()
    try:
        for i in range(total_frames):
            local_t = (duration * (i / float(total_frames - 1)) if (probe and total_frames > 1) else i / float(fps))
            await page.evaluate("(t) => window.setSimTime(t)", float(local_t))
            if setup.get("has_tiles") and (i % 15 == 0 or i + 1 == total_frames):
                await page.evaluate("() => window.__WAIT_TILES__ ? window.__WAIT_TILES__(3000) : true")
                await page.wait_for_timeout(120)
            frame = await page.screenshot(type="jpeg", quality=94)
            proc.stdin.write(frame)
            proc.stdin.flush()
            if probe:
                PROBE_DIR.mkdir(parents=True, exist_ok=True)
                tag = "first" if i == 0 else ("last" if i == total_frames - 1 else "mid")
                (PROBE_DIR / f"{scene['id']}_{tag}.jpg").write_bytes(frame)
            if (i + 1) % 90 == 0 or i + 1 == total_frames or probe:
                el = time.perf_counter() - t0
                per = el / (i + 1)
                eta = per * (total_frames - i - 1) / 60.0
                log(f"    {scene['id']} {i + 1}/{total_frames} t={local_t:.2f}s avg {per * 1000:.0f}ms | ETA {eta:.1f}min")
    finally:
        try:
            proc.stdin.close()
        except Exception:
            pass
        err_out = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
        rc = proc.wait()
        if rc != 0:
            raise RuntimeError(f"ffmpeg 编码 {scene['id']} 失败 (rc={rc}): {err_out[-800:]}")
    if not probe:
        assert_frames_visible(out_mp4, samples=5, min_luma=2.5, min_visible=0.6, label=scene["id"])
    log(f"  [OK] {scene['id']} 完成 ({time.perf_counter() - t0:.0f}s)")


def clip_ok(path: Path, duration: float, fps: int, sid: str) -> bool:
    forced = FORCE or any(sid.startswith(s) or s in sid for s in FORCE_IDS)
    if FRAME_LIMIT > 0 or forced or not path.exists() or path.stat().st_size < 20000:
        return False
    return abs(probe_duration_sec(path) - duration) <= max(2.0 / fps, 0.06)


def _mux_scene_av(video_clip: Path, row: dict, fps: int) -> Path:
    sid = row["id"]
    dur = float(row["dur"])
    v_dur = dur + (OUTRO_XFADE_SEC if sid == OUTRO_SCENE_ID else 0.0)
    tempo = float(row.get("tempo") or 1.0)
    lead_ms = max(0, int(round(VOICE_LEAD * 1000)))
    out_av = BUILD_DIR / f"{sid}_av.mov"
    achain = "[1:a]aformat=sample_rates=44100:channel_layouts=stereo"
    if abs(tempo - 1.0) > 0.005:
        achain += f",atempo={tempo:.4f}"
    achain += f",volume=1.15,adelay={lead_ms}|{lead_ms},apad=whole_dur={dur:.3f},atrim=0:{dur:.3f}[aout]"
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-i", str(video_clip), "-i", str(row["file"]),
         "-filter_complex", f"[0:v]fps={fps},setsar=1,format=yuv420p,trim=0:{v_dur:.3f},setpts=PTS-STARTPTS[vout];{achain}",
         "-map", "[vout]", "-map", "[aout]",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
         "-c:a", "pcm_s16le", "-ar", "44100", "-ac", "2", str(out_av)],
        check=True,
    )
    return out_av


def assemble_final(clip_paths: list, rows: list, fps: int) -> Path:
    av_clips = [_mux_scene_av(c, r, fps) for c, r in zip(clip_paths, rows)]
    log(f"[SCENE-MUX] 独立封装 {len(av_clips)} 段含单段旁白的音画子片段")

    inputs, chains = [], []
    n = len(av_clips)
    for i, avp in enumerate(av_clips):
        inputs += ["-i", str(avp)]
        chains.append(f"[{i}:v]fps={fps},setsar=1,format=yuv420p,settb=AVTB[v{i}]")
        chains.append(f"[{i}:a]aformat=sample_rates=44100:channel_layouts=stereo[a{i}]")
    chains.append("".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[avox]")

    v_pre = "".join(f"[v{i}]" for i in range(n - 1))
    offset = max(0.0, float(rows[-1]["start"]) - OUTRO_XFADE_SEC)
    chains.append(f"{v_pre}concat=n={n - 1}:v=1:a=0[vpre]")
    chains.append(f"[vpre][v{n - 1}]xfade=transition=fade:duration={OUTRO_XFADE_SEC:.3f}:offset={offset:.3f},format=yuv420p[vall]")

    raw_concat = BUILD_DIR / "raw_concat.mp4"
    voice_concat = BUILD_DIR / "voice_concat.wav"
    log(f"[CONCAT] S01-S06 拼接 + S06->S07 {OUTRO_XFADE_SEC:.2f}s 叠化 (offset={offset:.2f}s)...")
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", *inputs,
         "-filter_complex", ";".join(chains),
         "-map", "[vall]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
         "-pix_fmt", "yuv420p", "-r", str(fps), "-movflags", "+faststart", str(raw_concat),
         "-map", "[avox]", "-c:a", "pcm_s16le", "-ar", "44100", "-ac", "2", str(voice_concat)],
        check=True,
    )

    ass_path = BUILD_DIR / "ep06_subs.ass"
    srt_to_ass(SUBTITLE_PATH, ass_path, rows)
    ass_esc = ass_path.as_posix().replace(":", "\\:")
    video_subbed = BUILD_DIR / "video_subbed.mp4"
    log("[SUBS] 烧录同步字幕...")
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw_concat),
         "-vf", f"ass='{ass_esc}'", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-pix_fmt", "yuv420p", "-r", str(fps), "-an", "-movflags", "+faststart", str(video_subbed)],
        check=True,
    )

    total = float(rows[-1]["end"])
    bgm = next((p for p in BGM_CANDIDATES if p.exists() and p.stat().st_size > 20000), None)
    ain, afilt, alabs = ["-i", str(voice_concat)], ["[0:a]aformat=sample_rates=44100:channel_layouts=stereo[vox]"], ["[vox]"]
    idx = 1
    if bgm:
        ain += ["-i", str(bgm)]
        afilt.append(
            f"[{idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,atrim=0:{total:.3f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:st=0:d=1.2,afade=t=out:st={max(0.0, total - 2.0):.3f}:d=2.0,volume=0.22[bgm]"
        )
        alabs.append("[bgm]")
        idx += 1

    whoosh_ms = max(0, int(round(float(rows[-1]["start"]) * 1000)))
    afilt.append(
        f"aevalsrc=exprs='0.40*sin(2*PI*(50+56*sin(PI*t/1.1))*t)*sin(PI*t/1.1)"
        f"+0.20*sin(2*PI*(90+72*sin(PI*t/1.1))*t)*sin(PI*t/1.1)':"
        f"s=44100:d=1.1,aformat=sample_rates=44100:channel_layouts=stereo,"
        f"lowpass=f=220,volume=0.36,adelay={whoosh_ms}|{whoosh_ms}[whoosh]"
    )
    alabs.append("[whoosh]")

    bass_path = ROOT / "assets" / "audio" / "v9_real" / "sfx_bass_drum.ogg"
    if bass_path.exists():
        brand_ms = max(0, int(round((float(rows[-1]["narration_end"]) + 0.24) * 1000)))
        ain += ["-i", str(bass_path)]
        afilt.append(
            f"[{idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,lowpass=f=320,"
            f"volume=0.68,adelay={brand_ms}|{brand_ms}[bass]"
        )
        alabs.append("[bass]")

    afilt.append(
        f"{''.join(alabs)}amix=inputs={len(alabs)}:duration=longest:dropout_transition=0:normalize=0,"
        f"apad=whole_dur={total:.3f},atrim=0:{total:.3f},alimiter=limit=0.84:level=disabled[afinal]"
    )
    audio_mix = BUILD_DIR / "audio_mix.wav"
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", *ain,
         "-filter_complex", ";".join(afilt), "-map", "[afinal]",
         "-c:a", "pcm_s16le", "-ar", "44100", "-ac", "2", "-t", f"{total:.3f}", str(audio_mix)],
        check=True,
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-i", str(video_subbed), "-i", str(audio_mix),
         "-map", "0:v:0", "-map", "1:a:0",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
         "-t", f"{total:.3f}", "-movflags", "+faststart", str(FINAL_VIDEO)],
        check=True,
    )
    assert_frames_visible(FINAL_VIDEO, samples=9, min_luma=3.0, min_visible=0.75, label="成片")

    # 9 帧质检联络表
    tmp = BUILD_DIR / "proof"
    if tmp.exists():
        shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True, exist_ok=True)
    got_total = probe_duration_sec(FINAL_VIDEO)
    for i in range(9):
        ts = got_total * (i + 0.5) / 9.0
        subprocess.run(
            [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{ts:.3f}",
             "-i", str(FINAL_VIDEO), "-frames:v", "1", "-vf", "scale=360:640", str(tmp / f"p{i + 1:02d}.jpg")],
            check=True,
        )
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-start_number", "1", "-i", str(tmp / "p%02d.jpg"),
         "-vf", "tile=3x3:margin=6:padding=4:color=0x111111", "-frames:v", "1", str(QA_PNG_PATH)],
        check=True,
    )
    log(f"[SUCCESS] 成片: {FINAL_VIDEO} ({got_total:.2f}s) | 质检图: {QA_PNG_PATH}")
    return FINAL_VIDEO


def _char_times_for_row(row: dict) -> tuple:
    """返回 (spoken_disp, 每个字在单镜局部时间轴上的时刻列表[秒])，用于精准词级卡点。"""
    text = str(row["text"])
    tts_text = str(row.get("tts_text") or text)
    tempo = float(row.get("tempo") or 1.0)
    raw_dur = float(row["raw_dur"])
    spoken_disp = _spoken_chars(text)
    total_spoken = max(1, len(spoken_disp))
    try:
        meta = json.loads(Path(row["file"]).with_suffix(".mp3.json").read_text(encoding="utf-8"))
    except Exception:
        meta = {}

    times = None
    if "boundaries" in meta and len(_spoken_chars(tts_text)) == len(spoken_disp):
        chars, btimes = [], []
        for b in meta.get("boundaries") or []:
            t0 = _boundary_seconds(b.get("offset"))
            piece = _spoken_chars(b.get("text") or "")
            if t0 < 0 or not piece:
                continue
            bd = _boundary_seconds(b.get("duration"))
            step = (bd / len(piece)) if bd > 0 else 0.06
            for k, ch in enumerate(piece):
                chars.append(ch)
                btimes.append(t0 + step * k)
        track = "".join(chars)
        if track:
            arr = [None] * total_spoken
            sm = difflib.SequenceMatcher(None, spoken_disp, track, autojunk=False)
            matched = 0
            for a, b, sz in sm.get_matching_blocks():
                if sz > 0:
                    matched += sz
                    for k in range(sz):
                        arr[a + k] = btimes[b + k]
            if matched / float(total_spoken) >= 0.6:
                idx = [i for i, v in enumerate(arr) if v is not None]
                step_fb = raw_dur / total_spoken
                for i in range(idx[0]):
                    arr[i] = max(0.0, arr[idx[0]] - step_fb * (idx[0] - i))
                for p, q in zip(idx, idx[1:]):
                    for k in range(p + 1, q):
                        arr[k] = arr[p] + (arr[q] - arr[p]) * (k - p) / (q - p)
                for i in range(idx[-1] + 1, total_spoken):
                    arr[i] = arr[idx[-1]] + step_fb * (i - idx[-1])
                for i in range(1, total_spoken):
                    arr[i] = max(arr[i], arr[i - 1])
                times = arr
    if times is None:
        times = [raw_dur * i / float(total_spoken) for i in range(total_spoken)]
    local_times = [VOICE_LEAD + t / tempo for t in times]
    return spoken_disp, local_times


def find_cue_sec(row: dict, keyword: str, end_of_word: bool = False, fallback_ratio: float = 0.5) -> float:
    """查询关键词在该镜局部时间轴上的精确秒数（话到图出）。"""
    spoken, local_times = _char_times_for_row(row)
    kw = _spoken_chars(keyword)
    pos = spoken.find(kw)
    if pos < 0:
        return round(float(row["dur"]) * fallback_ratio, 3)
    idx = min(len(local_times) - 1, pos + len(kw) - 1) if end_of_word else pos
    extra = 0.22 if end_of_word else 0.0
    return round(min(float(row["dur"]) - 0.1, local_times[idx] + extra), 3)


def build_scene_cues(row: dict) -> dict:
    """按分镜关键词生成精确词级时间戳查询参数。"""
    sid = row["id"]
    cap_dur = float(row["dur"]) + (OUTRO_XFADE_SEC if sid == OUTRO_SCENE_ID else 0.0)
    q = {"len": f"{cap_dur:.3f}"}
    if sid == "S01_ICE_CRUSH":
        q["trigger_at"] = f"{find_cue_sec(row, '零下三十五度', False, 0.42):.3f}"
    elif sid == "S02_DEADZONE_COORDS":
        q["t_sg"] = f"{find_cue_sec(row, '南乔治亚岛', False, 0.42):.3f}"
        q["t_gale"] = f"{find_cue_sec(row, '狂暴的西风带', False, 0.72):.3f}"
    elif sid == "S03_FLOE_DRIFT":
        q["t_drift"] = f"{find_cue_sec(row, '向北被动漂流', False, 0.55):.3f}"
        q["t_crack"] = f"{find_cue_sec(row, '裂成碎片', False, 0.84):.3f}"
    elif sid == "S04_ELEPHANT_SEXTANT":
        q["t_land"] = f"{find_cue_sec(row, '终于登上', False, 0.56):.3f}"
    elif sid == "S05_SCOTIA_CROSSING":
        q["t_sex_in"] = f"{find_cue_sec(row, '导航员沃斯利', False, 0.52):.3f}"
        q["t_sex_out"] = f"{find_cue_sec(row, '完成盲航定位', True, 0.80):.3f}"
        q["t_hit"] = f"{find_cue_sec(row, '精准命中', False, 0.84):.3f}"
    elif sid == "S06_RESCUE_COMPLETE":
        q["t_south"] = f"{find_cue_sec(row, '无人居住的南岸', False, 0.08):.3f}"
        q["t_glacier"] = f"{find_cue_sec(row, '翻越海拔', False, 0.28):.3f}"
        q["t_rescue"] = f"{find_cue_sec(row, '随后他四次租船破冰', False, 0.52):.3f}"
        q["t_alive"] = f"{find_cue_sec(row, '二十八人全部活着回家', False, 0.86):.3f}"
    elif sid == OUTRO_SCENE_ID:
        nar_local = float(row["narration_end"]) - float(row["start"]) + OUTRO_XFADE_SEC
        brand_ratio = min(0.95, max(0.68, (nar_local + 0.08) / max(1.0, cap_dur)))
        q["brand_ratio"] = f"{brand_ratio:.4f}"
    return q


async def main() -> int:
    t0 = time.perf_counter()
    RENDER_LOG.write_text("", encoding="utf-8")
    BUILD_DIR.mkdir(parents=True, exist_ok=True)

    sb = json.loads(STORYBOARD_PATH.read_text(encoding="utf-8"))
    scenes = sb["scenes"]
    if [s["id"] for s in scenes] != CANONICAL_SCENE_ORDER:
        raise RuntimeError("storyboard 场景顺序不匹配")
    fps = int(sb.get("fps") or 60)
    w, h = (sb.get("resolution") or [1080, 1920])[:2]

    rows = await build_audio_timeline(scenes, sb)
    write_subtitles_v1(rows)
    for r in rows:
        log(f"[CUES] {r['id']:<22} {build_scene_cues(r)}")
    if AUDIO_ONLY:
        return 0

    scene_by_id = {sc["id"]: sc for sc in scenes}
    clips = []
    async with async_playwright() as pw:
        try:
            browser = await pw.chromium.launch(headless=True, channel="chromium", args=CHROME_ARGS)
        except Exception:
            browser = await pw.chromium.launch(headless=True, args=CHROME_ARGS)
        page = await browser.new_page(viewport={"width": int(w), "height": int(h)}, device_scale_factor=1)
        try:
            for i, row in enumerate(rows, 1):
                sid = row["id"]
                sc = scene_by_id[sid]
                setup = SCENE_SETUP[sid]
                cap_dur = float(row["dur"]) + (OUTRO_XFADE_SEC if sid == OUTRO_SCENE_ID else 0.0)
                q = build_scene_cues(row)
                out_mp4 = BUILD_DIR / f"{sid}.mp4"
                if ONLY and not any(sid.startswith(s) or s in sid for s in ONLY):
                    if out_mp4.exists():
                        clips.append(out_mp4)
                    continue
                log(f"[{i}/{len(rows)}] {sid} · {cap_dur:.2f}s")
                if clip_ok(out_mp4, cap_dur, fps, sid):
                    log(f"  [SKIP] 复用 {out_mp4.name}")
                else:
                    await capture_scene(page, sc, setup, out_mp4, fps, cap_dur, q)
                clips.append(out_mp4)
        finally:
            await page.close()
            await browser.close()

    if ONLY or FRAME_LIMIT > 0:
        log(f"[PROBE] 探针完成 ({time.perf_counter() - t0:.1f}s)")
        return 0

    assemble_final(clips, rows, fps)
    log(f"总耗时 {(time.perf_counter() - t0) / 60:.1f} 分钟")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
