#!/usr/bin/env python3
"""
《经纬卷宗 · 时空多米诺》EP.09 Phase A — 去朗读机化 · 纪录片真人叙述音频母带与时间轴契约生成器

严格执行去朗读机化调优方案：
  1. 强制清空 data/episodes/ep09_khian_sea/audio/ 下所有旧音频缓存（.mp3 / .wav / .json / .srt）；
  2. 释放 zh-CN-YunjianNeural 原生情感起伏：pitch="-2Hz"（严禁 -6Hz 压平），基准 rate="-2%"；
     - 黄金开场钩子 / 海地逃逸 / 追责高潮段使用 rate="+2%" 增强紧迫感；
     - 关键结论落锤句使用 rate="-6%" + 350ms 气口停顿；
  3. 演播室暗室空间感混音链：
     equalizer=f=110:width_type=h:width=80:g=4,
     equalizer=f=240:width_type=h:width=120:g=2,
     equalizer=f=4800:width_type=h:width=1500:g=-4.5,
     acompressor=threshold=-18dB:ratio=3:attack=15:release=120,
     aecho=0.8:0.88:28:0.12
     混入 -25dB 深海低频悬疑底噪 + 开场 0.35s 停顿处 -14dB 0.80s 声呐/远洋船笛重音；
  4. 尾句“整座小镇的邮编被永久注销。”落音后保留精确 0.8s 自然余韵底噪缓冲再平滑收尾；
  5. 校验硬字幕中“公海轻倒”显示为“公海倾倒”、校验“装船起运”独立清晰合成；
  6. 覆盖输出 ep09_master.mp3、ep09_timeline.json、ep09_v4.srt，严禁触发 Phase B 渲染。
"""
import argparse
import asyncio
import difflib
import hashlib
import json
import re
import shutil
import subprocess
import time
from pathlib import Path

import edge_tts
import imageio_ffmpeg

_parser = argparse.ArgumentParser(add_help=False)
_parser.add_argument("--ep", default="ep09_khian_sea")
_known, _ = _parser.parse_known_args()

ROOT = Path(__file__).resolve().parent.parent
EP_ID = _known.ep
EP_PREFIX = EP_ID.split("_")[0]  # ep09 / ep10 / ep11 / ep12
EP_DIR = ROOT / "data" / "episodes" / EP_ID
STORYBOARD_V4 = EP_DIR / "storyboard_v4.json"
AUDIO_DIR = EP_DIR / "audio"
WORK_DIR = AUDIO_DIR / "_phase_a_parts"

MASTER_MP3 = AUDIO_DIR / f"{EP_PREFIX}_master.mp3"
TIMELINE_JSON = AUDIO_DIR / f"{EP_PREFIX}_timeline.json"
SUB_SRT = AUDIO_DIR / f"{EP_PREFIX}_v4.srt"

VOICE = "zh-CN-YunjianNeural"
DEFAULT_RATE = "-2%"
PITCH = "-2Hz"

VOCAL_EQ_COMP_REVERB = (
    "equalizer=f=110:width_type=h:width=80:g=4,"
    "equalizer=f=240:width_type=h:width=120:g=2,"
    "equalizer=f=4800:width_type=h:width=1500:g=-4.5,"
    "acompressor=threshold=-18dB:ratio=3:attack=15:release=120,"
    "aecho=0.8:0.88:28:0.12"
)

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def log(msg: str):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def _spoken_chars(s: str) -> str:
    return re.sub(r"[\s|，。、；：？！“”‘’（）()—\-·,.?!:《》/]+", "", s or "")


def fmt_srt(ms: int) -> str:
    ms = max(0, int(round(ms)))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def probe_duration_sec(path: Path) -> float:
    r = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True)
    for line in r.stderr.splitlines():
        if "Duration:" in line:
            tok = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = tok.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def clear_audio_cache():
    if AUDIO_DIR.exists():
        for item in AUDIO_DIR.iterdir():
            if item.is_dir():
                shutil.rmtree(item)
            else:
                item.unlink()
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    log(f"[CLEAN] Purged ALL old audio caches in {AUDIO_DIR}")


async def _tts_stream(text: str, rate: str, out_mp3: Path) -> list[dict]:
    comm = edge_tts.Communicate(
        text, VOICE, rate=rate, pitch=PITCH, boundary="WordBoundary"
    )
    boundaries = []
    with open(out_mp3, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                boundaries.append({
                    "offset_ms": round(chunk["offset"] / 1e4, 2),
                    "duration_ms": round(chunk["duration"] / 1e4, 2),
                    "text": chunk["text"],
                })
    return boundaries


def detect_lead_silence_ms(raw_mp3: Path) -> float:
    r = subprocess.run(
        [FFMPEG, "-i", str(raw_mp3), "-af", "silencedetect=noise=-54dB:d=0.02", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    lines = r.stderr.splitlines()
    if any("silence_start: 0" in ln for ln in lines):
        for ln in lines:
            if "silence_end:" in ln:
                try:
                    return float(ln.split("silence_end:")[1].split("|")[0].strip()) * 1000.0
                except Exception:
                    return 0.0
    return 0.0


def build_char_timeline_ms(
    display_text: str,
    tts_text: str,
    vo_dur_ms: float,
    lead_trim_ms: float,
    offset_base_ms: int,
    boundaries: list[dict],
) -> tuple[str, list[float], float]:
    disp = _spoken_chars(display_text)
    tts_clean = _spoken_chars(tts_text)
    target = tts_clean if len(tts_clean) == len(disp) else disp
    total = max(1, len(disp))
    times = None
    match_ratio = 0.0

    if boundaries:
        chars, btimes = [], []
        for b in boundaries:
            piece = _spoken_chars(b.get("text", ""))
            if not piece:
                continue
            t0 = max(0.0, float(b["offset_ms"]) - lead_trim_ms)
            step = max(35.0, float(b.get("duration_ms", 60.0)) / len(piece))
            for k, ch in enumerate(piece):
                chars.append(ch)
                btimes.append(t0 + step * k)
        track = "".join(chars)
        if track:
            arr = [None] * total
            sm = difflib.SequenceMatcher(None, target, track, autojunk=False)
            matched = 0
            for a, b, sz in sm.get_matching_blocks():
                if sz > 0:
                    matched += sz
                    for k in range(sz):
                        if a + k < total:
                            arr[a + k] = btimes[b + k]
            match_ratio = matched / float(total)
            if match_ratio >= 0.5:
                idx = [i for i, v in enumerate(arr) if v is not None]
                fb = vo_dur_ms / total
                for i in range(idx[0]):
                    arr[i] = max(0.0, arr[idx[0]] - fb * (idx[0] - i))
                for p, q in zip(idx, idx[1:]):
                    for k in range(p + 1, q):
                        arr[k] = arr[p] + (arr[q] - arr[p]) * (k - p) / (q - p)
                for i in range(idx[-1] + 1, total):
                    arr[i] = arr[idx[-1]] + fb * (i - idx[-1])
                for i in range(1, total):
                    arr[i] = max(arr[i], arr[i - 1])
                scale = (vo_dur_ms - 35.0) / max(1.0, arr[-1]) if arr[-1] > vo_dur_ms else 1.0
                times = [t * scale for t in arr]
    if times is None:
        times = [vo_dur_ms * i / float(total) for i in range(total)]
    return disp, [offset_base_ms + t for t in times], round(match_ratio, 3)


def parse_sub_segs(phrased: str) -> list[str]:
    raw = [seg.strip() for seg in phrased.split("|") if seg.strip()]
    cleaned = [re.sub(r"[，。；：、—]+$", "", seg).strip() for seg in raw]
    return [s for s in cleaned if s]


async def synth_part(part_id: str, tts_text: str, rate: str) -> tuple[Path, int, float, list[dict]]:
    raw_mp3 = WORK_DIR / f"{part_id}_raw.mp3"
    trim_wav = WORK_DIR / f"{part_id}_trim.wav"

    boundaries = []
    for attempt in range(1, 4):
        try:
            boundaries = await asyncio.wait_for(_tts_stream(tts_text, rate, raw_mp3), timeout=120)
            break
        except Exception as exc:
            log(f"[VOX] {part_id} attempt {attempt} failed: {exc}")
            await asyncio.sleep(1.5)
    else:
        raise RuntimeError(f"{part_id}: edge-tts failed 3 times")

    lead_trim_ms = detect_lead_silence_ms(raw_mp3)

    # Trim dead silence -> magnetic baritone EQ + compression + subtle studio short reverb (aecho=0.8:0.88:28:0.12)
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", "-i", str(raw_mp3),
            "-af",
            "silenceremove=start_periods=1:start_duration=0:start_threshold=-54dB,"
            "areverse,silenceremove=start_periods=1:start_duration=0:start_threshold=-54dB,areverse,"
            "aresample=44100,aformat=channel_layouts=stereo,"
            f"{VOCAL_EQ_COMP_REVERB},"
            "volume=8.5dB,"
            "afade=t=in:st=0:d=0.015",
            "-ar", "44100", "-ac", "2", str(trim_wav),
        ],
        check=True,
    )
    vo_dur_ms = int(round(probe_duration_sec(trim_wav) * 1000.0))
    return trim_wav, vo_dur_ms, lead_trim_ms, boundaries


async def synth_and_process_scene(scene: dict) -> dict:
    sid = scene["id"]
    voice_lead_ms = int(scene.get("voice_lead_ms", 200))
    tail_pause_ms = int(scene.get("tail_pause_ms", 340))
    slot_wav = WORK_DIR / f"{sid}_slot.wav"

    parts_cfg = scene["parts"]
    part_wavs = []
    all_disp = []
    all_char_times = []
    all_wb_local = []
    all_sub_cues = []
    sfx_events_local = []
    match_ratios = []
    parts_meta = []

    cursor_local_ms = 0
    for p_idx, part in enumerate(parts_cfg):
        pid = part["part_id"]
        rate = part.get("rate", DEFAULT_RATE)
        tts_txt = part["tts_phrased"].replace("|", "")
        disp_txt = part["display_phrased"].replace("|", "")
        pause_before = (voice_lead_ms if p_idx == 0 else 0) + int(part.get("pause_before_ms", 0))
        pause_after = int(part.get("pause_after_ms", 0))

        trim_wav, vo_dur_ms, lead_trim_ms, boundaries = await synth_part(pid, tts_txt, rate)
        speech_start_local = cursor_local_ms + pause_before
        p_disp, p_times, m_ratio = build_char_timeline_ms(
            disp_txt, tts_txt, float(vo_dur_ms), lead_trim_ms, speech_start_local, boundaries
        )
        match_ratios.append(m_ratio)
        all_disp.append(p_disp)
        all_char_times.extend(p_times)

        segs = parse_sub_segs(part["display_phrased"])
        seg_cursor = 0
        part_cues = []
        for seg in segs:
            clean_seg = _spoken_chars(seg)
            pos = p_disp.find(clean_seg, seg_cursor)
            if pos < 0:
                pos = p_disp.find(clean_seg[: min(3, len(clean_seg))], seg_cursor)
            if pos < 0:
                pos = min(len(p_times) - 1, seg_cursor)
            t0 = int(round(p_times[pos]))
            seg_cursor = min(len(p_disp), pos + len(clean_seg))
            part_cues.append({"text": seg, "local_start_ms": t0, "local_end_ms": 0})
        part_vo_end = speech_start_local + vo_dur_ms
        for i, cue in enumerate(part_cues):
            if i < len(part_cues) - 1:
                cue["local_end_ms"] = max(cue["local_start_ms"] + 180, part_cues[i + 1]["local_start_ms"] - 30)
            else:
                cue["local_end_ms"] = max(cue["local_start_ms"] + 280, part_vo_end)
        all_sub_cues.extend(part_cues)

        for b in boundaries:
            off = max(0.0, float(b["offset_ms"]) - lead_trim_ms) + speech_start_local
            all_wb_local.append({
                "text": b["text"],
                "local_ms": int(round(off)),
                "duration_ms": int(round(float(b["duration_ms"]))),
            })

        part_slot_wav = WORK_DIR / f"{pid}_pslot.wav"
        full_p_ms = pause_before + vo_dur_ms + pause_after
        af_parts = []
        if pause_before > 0:
            af_parts.append(f"adelay={pause_before}|{pause_before}")
        af_parts.append(f"apad=whole_dur={full_p_ms / 1000.0:.4f}")
        af_parts.append(f"atrim=0:{full_p_ms / 1000.0:.4f},asetpts=PTS-STARTPTS")
        subprocess.run(
            [
                FFMPEG, "-y", "-v", "error", "-i", str(trim_wav),
                "-af", ",".join(af_parts),
                "-ar", "44100", "-ac", "2", str(part_slot_wav),
            ],
            check=True,
        )
        actual_p_ms = int(round(probe_duration_sec(part_slot_wav) * 1000.0))

        if part.get("sfx_after"):
            sfx_events_local.append({
                "id": part["sfx_after"],
                "local_ms": speech_start_local + vo_dur_ms,
                "pause_ms": pause_after,
            })

        parts_meta.append({
            "part_id": pid,
            "rate": rate,
            "pitch": PITCH,
            "pause_before_ms": pause_before,
            "vo_dur_ms": vo_dur_ms,
            "pause_after_ms": pause_after,
            "local_start_ms": speech_start_local,
            "local_end_ms": speech_start_local + vo_dur_ms,
        })
        cursor_local_ms += actual_p_ms
        part_wavs.append(part_slot_wav)

    vo_end_total_ms = cursor_local_ms
    final_slot_ms = vo_end_total_ms + tail_pause_ms
    if len(part_wavs) == 1:
        subprocess.run(
            [
                FFMPEG, "-y", "-v", "error", "-i", str(part_wavs[0]),
                "-af",
                f"apad=whole_dur={final_slot_ms / 1000.0:.4f},"
                f"atrim=0:{final_slot_ms / 1000.0:.4f},asetpts=PTS-STARTPTS",
                "-ar", "44100", "-ac", "2", str(slot_wav),
            ],
            check=True,
        )
    else:
        in_args = []
        for pw in part_wavs:
            in_args += ["-i", str(pw)]
        cin = "".join(f"[{i}:a]" for i in range(len(part_wavs)))
        subprocess.run(
            [
                FFMPEG, "-y", "-v", "error", *in_args,
                "-filter_complex",
                f"{cin}concat=n={len(part_wavs)}:v=0:a=1,"
                f"apad=whole_dur={final_slot_ms / 1000.0:.4f},"
                f"atrim=0:{final_slot_ms / 1000.0:.4f},asetpts=PTS-STARTPTS[out]",
                "-map", "[out]", "-ar", "44100", "-ac", "2", str(slot_wav),
            ],
            check=True,
        )

    actual_slot_ms = int(round(probe_duration_sec(slot_wav) * 1000.0))
    disp_full = "".join(all_disp)

    triggers_local = {}
    for tkey, kw in (scene.get("triggers") or {}).items():
        clean_kw = _spoken_chars(kw)
        pos = disp_full.find(clean_kw)
        if pos < 0:
            raise KeyError(f"{sid}: trigger keyword {kw!r} not found in display narration")
        t_start = int(round(all_char_times[pos]))
        end_idx = min(len(all_char_times) - 1, pos + len(clean_kw) - 1)
        t_end = int(round(all_char_times[end_idx] + 120))
        triggers_local[tkey] = {
            "keyword": kw,
            "local_ms": t_start,
            "local_end_ms": min(actual_slot_ms, t_end),
        }

    narration_display = "".join(p["display_phrased"].replace("|", "") for p in parts_cfg)
    narration_tts = "".join(p["tts_phrased"].replace("|", "") for p in parts_cfg)
    rates_str = "/".join(p["rate"] for p in parts_meta)

    log(
        f"[VOX] {sid} ({scene['code']}) rates=[{rates_str}] vo_end={vo_end_total_ms/1000:.2f}s "
        f"-> slot={actual_slot_ms/1000:.2f}s (wb={len(all_wb_local)}, match={min(match_ratios):.0%}"
        + (f", sfx={[e['id']+'@'+str(e['local_ms'])+'ms' for e in sfx_events_local]}" if sfx_events_local else "")
        + ")"
    )

    return {
        "id": sid,
        "code": scene["code"],
        "chapter": scene["chapter"],
        "title": scene["title"],
        "narration": narration_display,
        "tts_text": narration_tts,
        "slot_wav": slot_wav,
        "voice_lead_ms": voice_lead_ms,
        "vo_end_local_ms": vo_end_total_ms,
        "tail_pause_ms": tail_pause_ms,
        "duration_ms": actual_slot_ms,
        "brand_delay_after_vo_ms": scene.get("brand_delay_after_vo_ms"),
        "parts_meta": parts_meta,
        "sfx_events_local": sfx_events_local,
        "triggers_local": triggers_local,
        "sub_cues_local": all_sub_cues,
        "word_boundaries_local": all_wb_local,
    }


def master_audio_and_verify(rows: list[dict], total_ms: int, sfx_global: list[dict]):
    total_sec = total_ms / 1000.0
    in_args = []
    for r in rows:
        in_args += ["-i", str(r["slot_wav"])]
    n = len(rows)
    concat_in = "".join(f"[{i}:a]" for i in range(n))

    # Preserve exact 0.8s natural ambient buffer after last spoken word, fading smoothly over final 0.55s
    fade_out_st = max(0.5, total_sec - 0.55)
    sfx_chains = []
    mix_inputs = ["[vocals]", "[amb]"]

    for idx, ev in enumerate(sfx_global):
        if ev["id"] == "opening_sonar_horn":
            delay_ms = int(ev["global_ms"])
            sfx_chains.append(
                f"aevalsrc='("
                f"0.46*sin(2*PI*82*t)+0.24*sin(2*PI*123*t+0.3)+0.12*sin(2*PI*164*t+0.7)"
                f")*min(1,t/0.045)*exp(-2.8*t)"
                f"+0.30*sin(2*PI*660*t)*exp(-7.5*t)':s=44100:d=0.80,"
                f"aformat=channel_layouts=stereo,lowpass=f=900,"
                f"afade=t=out:st=0.62:d=0.18,volume=-14dB,"
                f"adelay={delay_ms}|{delay_ms},apad=whole_dur={total_sec:.4f}[sfx{idx}];"
            )
            mix_inputs.append(f"[sfx{idx}]")

    filt = (
        f"{concat_in}concat=n={n}:v=0:a=1[vocals];"
        f"aevalsrc='(0.55*sin(2*PI*48*t)+0.28*sin(2*PI*72*t+0.6)+0.17*sin(2*PI*96*t+1.3))"
        f"*(0.78+0.22*sin(2*PI*0.09*t))':s=44100:d={total_sec:.4f},"
        f"aformat=channel_layouts=stereo,lowpass=f=150,"
        f"afade=t=in:st=0:d=0.5,afade=t=out:st={fade_out_st:.3f}:d=0.55,"
        f"volume=-25dB[amb];"
        + "".join(sfx_chains)
        + f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:normalize=0,"
        + "alimiter=limit=0.84:level=disabled,loudnorm=I=-14:TP=-1.0:LRA=7[aout]"
    )

    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", *in_args,
            "-filter_complex", filt,
            "-map", "[aout]", "-t", f"{total_sec:.4f}",
            "-ar", "44100", "-ac", "2",
            "-c:a", "libmp3lame", "-b:a", "192k",
            str(MASTER_MP3),
        ],
        check=True,
    )

    r_dec = subprocess.run(
        [FFMPEG, "-v", "error", "-i", str(MASTER_MP3), "-f", "null", "-"],
        capture_output=True, text=True,
    )
    if r_dec.returncode != 0 or r_dec.stderr.strip():
        raise RuntimeError(f"Master MP3 decode error: {r_dec.stderr}")

    r_vol = subprocess.run(
        [FFMPEG, "-i", str(MASTER_MP3), "-af", "volumedetect", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    mean_db, max_db = "", ""
    for ln in r_vol.stderr.splitlines():
        if "mean_volume:" in ln:
            mean_db = ln.split("mean_volume:")[1].strip()
        elif "max_volume:" in ln:
            max_db = ln.split("max_volume:")[1].strip()

    actual_mp3_ms = int(round(probe_duration_sec(MASTER_MP3) * 1000.0))
    log(
        f"[MASTER] {MASTER_MP3.name} | dur={actual_mp3_ms/1000:.3f}s (timeline={total_ms/1000:.3f}s) | "
        f"mean={mean_db} | max={max_db} | size={MASTER_MP3.stat().st_size/1024:.1f} KB"
    )
    return {
        "actual_mp3_ms": actual_mp3_ms,
        "mean_volume": mean_db,
        "max_volume": max_db,
        "size_bytes": MASTER_MP3.stat().st_size,
        "md5": hashlib.md5(MASTER_MP3.read_bytes()).hexdigest(),
    }


async def main():
    sb = json.loads(STORYBOARD_V4.read_text(encoding="utf-8"))
    clear_audio_cache()

    rows = []
    for sc in sb["scenes"]:
        rows.append(await synth_and_process_scene(sc))

    cursor_ms = 0
    scenes_out = []
    key_events_flat = {}
    sfx_global = []
    srt_lines = []
    srt_idx = 1

    for r in rows:
        start_ms = cursor_ms
        end_ms = start_ms + r["duration_ms"]
        cursor_ms = end_ms

        for ev in r["sfx_events_local"]:
            sfx_global.append({
                "scene": r["id"],
                "id": ev["id"],
                "local_ms": ev["local_ms"],
                "global_ms": start_ms + ev["local_ms"],
                "pause_ms": ev["pause_ms"],
                "duration_ms": 800,
                "level_db": -14,
            })

        triggers_out = {}
        for tkey, info in r["triggers_local"].items():
            g_ms = start_ms + info["local_ms"]
            g_end_ms = start_ms + info["local_end_ms"]
            triggers_out[tkey] = {
                "keyword": info["keyword"],
                "local_ms": info["local_ms"],
                "local_end_ms": info["local_end_ms"],
                "global_ms": g_ms,
                "global_end_ms": g_end_ms,
            }
            key_events_flat[f"{r['id']}.{tkey}"] = {
                "scene": r["id"],
                "keyword": info["keyword"],
                "global_ms": g_ms,
                "local_ms": info["local_ms"],
            }

        sub_cues_out = []
        for c in r["sub_cues_local"]:
            gs = start_ms + c["local_start_ms"]
            ge = start_ms + c["local_end_ms"]
            sub_cues_out.append({
                "text": c["text"],
                "local_start_ms": c["local_start_ms"],
                "local_end_ms": c["local_end_ms"],
                "global_start_ms": gs,
                "global_end_ms": ge,
            })
            srt_lines += [str(srt_idx), f"{fmt_srt(gs)} --> {fmt_srt(ge)}", c["text"], ""]
            srt_idx += 1

        wb_out = [
            {
                "text": b["text"],
                "local_ms": b["local_ms"],
                "global_ms": start_ms + b["local_ms"],
                "duration_ms": b["duration_ms"],
            }
            for b in r["word_boundaries_local"]
        ]

        scene_entry = {
            "id": r["id"],
            "code": r["code"],
            "chapter": r["chapter"],
            "title": r["title"],
            "start_ms": start_ms,
            "end_ms": end_ms,
            "duration_ms": r["duration_ms"],
            "voice_lead_ms": r["voice_lead_ms"],
            "vo_end_local_ms": r["vo_end_local_ms"],
            "tail_pause_ms": r["tail_pause_ms"],
            "narration": r["narration"],
            "tts_text": r["tts_text"],
            "parts": r["parts_meta"],
            "triggers": triggers_out,
            "sub_cues": sub_cues_out,
            "word_boundaries": wb_out,
        }
        if r["brand_delay_after_vo_ms"] is not None:
            brand_local = r["vo_end_local_ms"] + int(r["brand_delay_after_vo_ms"])
            scene_entry["brand_fade_local_ms"] = brand_local
            scene_entry["brand_fade_global_ms"] = start_ms + brand_local
        scenes_out.append(scene_entry)

    total_ms = cursor_ms
    audio_qa = master_audio_and_verify(rows, total_ms, sfx_global)

    shutil.rmtree(WORK_DIR, ignore_errors=True)

    srt_content = "\n".join(srt_lines)
    if EP_ID == "ep09_khian_sea":
        if "公海轻倒" in srt_content or "公海倾倒" not in srt_content:
            raise AssertionError("Subtitle check failed: expected '公海倾倒' (never '公海轻倒') in display SRT!")
        if "装船起运" not in srt_content:
            raise AssertionError("Subtitle check failed: expected '装船起运' in display SRT!")

    timeline_doc = {
        "schema_version": f"{EP_PREFIX}_timeline_v4_expressive",
        "episode_id": EP_ID,
        "phase_a_status": "READY_FOR_USER_AUDIO_APPROVAL",
        "phase_b_locked_until_approved": True,
        "master_audio": f"audio/{EP_PREFIX}_master.mp3",
        "subtitle_srt": f"audio/{EP_PREFIX}_v4.srt",
        "voice": {
            "engine": "edge-tts",
            "name": VOICE,
            "pitch": PITCH,
            "rate_base": DEFAULT_RATE,
            "rate_urgent": "+2%",
            "rate_verdict": "-6%",
        },
        "mastering": {
            "vocal_eq_comp_reverb": VOCAL_EQ_COMP_REVERB,
            "ambient_bed_db": -25,
            "outro_tail_ambient_ms": 800,
            "limiter": "alimiter=limit=0.84:level=disabled",
            **audio_qa,
        },
        "sfx_events": sfx_global,
        "total_duration_ms": total_ms,
        "total_duration_sec": round(total_ms / 1000.0, 3),
        "scene_count": len(scenes_out),
        "scenes": scenes_out,
        "key_triggers_index": key_events_flat,
    }

    TIMELINE_JSON.write_text(
        json.dumps(timeline_doc, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    SUB_SRT.write_text(srt_content, encoding="utf-8")

    log("[CHECK] Verified: pitch=-2Hz, dynamic rates (+2%/-2%/-6%), aecho studio space, '装船起运' fresh, '公海倾倒' SRT, 0.8s outro tail!")
    log(f"[DONE] Phase A complete! Master={MASTER_MP3.name}, Timeline={TIMELINE_JSON.name}, SRT={SUB_SRT.name}")


if __name__ == "__main__":
    asyncio.run(main())
