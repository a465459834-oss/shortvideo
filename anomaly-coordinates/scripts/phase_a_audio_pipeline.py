#!/usr/bin/env python3
"""
《经纬卷宗 · 时空多米诺》全系列通用 Phase A 音轨母带与时间轴契约生成模块
（从 EP.10 起默认生效，固化自 EP.09 验收定版 ep09_master_3.mp3）

用法：
  python scripts/phase_a_audio_pipeline.py --ep ep10_centralia
  python scripts/phase_a_audio_pipeline.py --ep ep09_khian_sea --storyboard storyboard_v4.json

设计铁律：
  1. 从 config.yaml 读取全局锁定的 TTS / 动态变速 / 多音字校准 / FFmpeg 演播室混音链参数；
  2. 执行前强制清空 data/episodes/<ep>/audio/ 下旧 .mp3 / .wav / .json / .srt 缓存；
  3. 仅输出 <prefix>_master.mp3、<prefix>_timeline.json、<prefix>_v4.srt，严禁在人工验收前启动 Phase B 渲染。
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
import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.yaml"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def log(msg: str):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def load_global_audio_config() -> dict:
    cfg = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
    tts = cfg.get("tts") or {}
    mastering = tts.get("mastering") or {}
    return {
        "voice": tts.get("voice", "zh-CN-YunjianNeural"),
        "pitch": tts.get("pitch", "-2Hz"),
        "rate_base": tts.get("rate", "-2%"),
        "rate_urgent": tts.get("rate_urgent", "+2%"),
        "rate_verdict": tts.get("rate_verdict", "-6%"),
        "verdict_break_ms": int(tts.get("verdict_break_ms", 350)),
        "force_clean_cache": bool(tts.get("force_clean_cache", True)),
        "pronunciation_map": dict(tts.get("pronunciation_map") or {}),
        "vocal_filter_chain": mastering.get(
            "vocal_filter_chain",
            "equalizer=f=110:width_type=h:width=80:g=4,"
            "equalizer=f=240:width_type=h:width=120:g=2,"
            "equalizer=f=4800:width_type=h:width=1500:g=-4.5,"
            "acompressor=threshold=-18dB:ratio=3:attack=15:release=120,"
            "aecho=0.8:0.88:28:0.12",
        ),
        "vocal_makeup_db": float(mastering.get("vocal_makeup_db", 8.5)),
        "ambient_bed_db": float(mastering.get("ambient_bed_db", -25)),
        "outro_tail_ambient_ms": int(mastering.get("outro_tail_ambient_ms", 800)),
        "amix_normalize": int(mastering.get("amix_normalize", 0)),
        "limiter": mastering.get("limiter", "alimiter=limit=0.84:level=disabled"),
        "loudnorm": mastering.get("loudnorm", "loudnorm=I=-14:TP=-1.0:LRA=7"),
        "output_bitrate": mastering.get("output_bitrate", "192k"),
    }


def apply_pronunciation_map(text: str, pmap: dict) -> str:
    out = text
    for src, dst in sorted(pmap.items(), key=lambda kv: -len(kv[0])):
        out = out.replace(src, dst)
    return out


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


def resolve_rate(part: dict, acfg: dict) -> str:
    r = part.get("rate")
    if r:
        return r
    role = (part.get("prosody_role") or "base").lower()
    if role == "urgent":
        return acfg["rate_urgent"]
    if role == "verdict":
        return acfg["rate_verdict"]
    return acfg["rate_base"]


async def _tts_stream(text: str, voice: str, rate: str, pitch: str, out_mp3: Path) -> list[dict]:
    comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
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


def build_char_timeline_ms(disp_txt: str, tts_txt: str, vo_dur_ms: float, lead_trim_ms: float, base_ms: int, boundaries: list[dict]):
    disp = _spoken_chars(disp_txt)
    tts_clean = _spoken_chars(tts_txt)
    target = tts_clean if len(tts_clean) == len(disp) else disp
    total = max(1, len(disp))
    times = None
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
            if matched / float(total) >= 0.5:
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
    return disp, [base_ms + t for t in times]


async def run_phase_a(ep_id: str, storyboard_name: str = "storyboard_v4.json"):
    acfg = load_global_audio_config()
    ep_dir = ROOT / "data" / "episodes" / ep_id
    sb_path = ep_dir / storyboard_name
    sb = json.loads(sb_path.read_text(encoding="utf-8"))

    prefix = ep_id.split("_")[0]  # e.g. ep10
    audio_dir = ep_dir / "audio"
    work_dir = audio_dir / "_phase_a_parts"
    if acfg["force_clean_cache"] and audio_dir.exists():
        for item in audio_dir.iterdir():
            shutil.rmtree(item) if item.is_dir() else item.unlink()
    audio_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    master_mp3 = audio_dir / f"{prefix}_master.mp3"
    timeline_json = audio_dir / f"{prefix}_timeline.json"
    sub_srt = audio_dir / f"{prefix}_v4.srt"

    rows = []
    scenes = sb["scenes"]
    for s_idx, sc in enumerate(scenes):
        sid = sc["id"]
        is_last = s_idx == len(scenes) - 1
        voice_lead_ms = int(sc.get("voice_lead_ms", 220 if s_idx else 120))
        tail_pause_ms = int(sc.get("tail_pause_ms", acfg["outro_tail_ambient_ms"] if is_last else 350))
        parts_cfg = sc.get("parts") or [
            {
                "part_id": sid,
                "tts_phrased": sc.get("tts_phrased") or sc["display_phrased"],
                "display_phrased": sc["display_phrased"],
                "rate": sc.get("rate", acfg["rate_base"]),
            }
        ]
        part_wavs, all_disp, all_times, all_wb, all_cues, sfx_local = [], [], [], [], [], []
        cursor_local = 0
        for p_idx, part in enumerate(parts_cfg):
            pid = part["part_id"]
            rate = resolve_rate(part, acfg)
            disp_phrased = part["display_phrased"]
            tts_phrased = part.get("tts_phrased") or apply_pronunciation_map(disp_phrased, acfg["pronunciation_map"])
            disp_txt, tts_txt = disp_phrased.replace("|", ""), tts_phrased.replace("|", "")
            default_pre = acfg["verdict_break_ms"] if rate == acfg["rate_verdict"] else 0
            pause_before = (voice_lead_ms if p_idx == 0 else 0) + int(part.get("pause_before_ms", default_pre))
            pause_after = int(part.get("pause_after_ms", 0))

            raw_mp3 = work_dir / f"{pid}_raw.mp3"
            trim_wav = work_dir / f"{pid}_trim.wav"
            boundaries = await _tts_stream(tts_txt, acfg["voice"], rate, acfg["pitch"], raw_mp3)
            lead_trim_ms = detect_lead_silence_ms(raw_mp3)

            subprocess.run(
                [
                    FFMPEG, "-y", "-v", "error", "-i", str(raw_mp3),
                    "-af",
                    "silenceremove=start_periods=1:start_duration=0:start_threshold=-54dB,"
                    "areverse,silenceremove=start_periods=1:start_duration=0:start_threshold=-54dB,areverse,"
                    "aresample=44100,aformat=channel_layouts=stereo,"
                    f"{acfg['vocal_filter_chain']},volume={acfg['vocal_makeup_db']}dB,afade=t=in:st=0:d=0.015",
                    "-ar", "44100", "-ac", "2", str(trim_wav),
                ],
                check=True,
            )
            vo_dur_ms = int(round(probe_duration_sec(trim_wav) * 1000.0))
            speech_start = cursor_local + pause_before
            p_disp, p_times = build_char_timeline_ms(disp_txt, tts_txt, float(vo_dur_ms), lead_trim_ms, speech_start, boundaries)
            all_disp.append(p_disp)
            all_times.extend(p_times)

            segs = [re.sub(r"[，。；：、—]+$", "", s.strip()) for s in disp_phrased.split("|") if s.strip()]
            seg_c, p_cues = 0, []
            for seg in segs:
                cs = _spoken_chars(seg)
                pos = p_disp.find(cs, seg_c)
                if pos < 0:
                    pos = min(len(p_times) - 1, seg_c)
                p_cues.append({"text": seg, "local_start_ms": int(round(p_times[pos])), "local_end_ms": 0})
                seg_c = min(len(p_disp), pos + len(cs))
            for i, c in enumerate(p_cues):
                c["local_end_ms"] = (
                    max(c["local_start_ms"] + 180, p_cues[i + 1]["local_start_ms"] - 30)
                    if i < len(p_cues) - 1
                    else max(c["local_start_ms"] + 280, speech_start + vo_dur_ms)
                )
            all_cues.extend(p_cues)
            for b in boundaries:
                all_wb.append({
                    "text": b["text"],
                    "local_ms": int(round(max(0.0, float(b["offset_ms"]) - lead_trim_ms) + speech_start)),
                    "duration_ms": int(round(float(b["duration_ms"]))),
                })
            pslot = work_dir / f"{pid}_pslot.wav"
            full_ms = pause_before + vo_dur_ms + pause_after
            af = ([f"adelay={pause_before}|{pause_before}"] if pause_before > 0 else []) + [
                f"apad=whole_dur={full_ms/1000:.4f}", f"atrim=0:{full_ms/1000:.4f}", "asetpts=PTS-STARTPTS"
            ]
            subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(trim_wav), "-af", ",".join(af), "-ar", "44100", "-ac", "2", str(pslot)], check=True)
            if part.get("sfx_after"):
                sfx_local.append({"id": part["sfx_after"], "local_ms": speech_start + vo_dur_ms, "pause_ms": pause_after})
            cursor_local += int(round(probe_duration_sec(pslot) * 1000.0))
            part_wavs.append(pslot)

        slot_wav = work_dir / f"{sid}_slot.wav"
        final_ms = cursor_local + tail_pause_ms
        if len(part_wavs) == 1:
            subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(part_wavs[0]), "-af", f"apad=whole_dur={final_ms/1000:.4f},atrim=0:{final_ms/1000:.4f},asetpts=PTS-STARTPTS", "-ar", "44100", "-ac", "2", str(slot_wav)], check=True)
        else:
            in_a = [x for pw in part_wavs for x in ("-i", str(pw))]
            cin = "".join(f"[{i}:a]" for i in range(len(part_wavs)))
            subprocess.run([FFMPEG, "-y", "-v", "error", *in_a, "-filter_complex", f"{cin}concat=n={len(part_wavs)}:v=0:a=1,apad=whole_dur={final_ms/1000:.4f},atrim=0:{final_ms/1000:.4f},asetpts=PTS-STARTPTS[out]", "-map", "[out]", "-ar", "44100", "-ac", "2", str(slot_wav)], check=True)

        actual_ms = int(round(probe_duration_sec(slot_wav) * 1000.0))
        disp_full = "".join(all_disp)
        triggers_local = {}
        for tkey, kw in (sc.get("triggers") or {}).items():
            pos = disp_full.find(_spoken_chars(kw))
            if pos >= 0:
                triggers_local[tkey] = {
                    "keyword": kw,
                    "local_ms": int(round(all_times[pos])),
                    "local_end_ms": min(actual_ms, int(round(all_times[min(len(all_times) - 1, pos + len(_spoken_chars(kw)) - 1)] + 120))),
                }
        rows.append({
            "id": sid, "code": sc.get("code", sid), "chapter": sc.get("chapter", ""), "title": sc.get("title", ""),
            "slot_wav": slot_wav, "duration_ms": actual_ms, "vo_end_local_ms": cursor_local,
            "tail_pause_ms": tail_pause_ms, "triggers_local": triggers_local,
            "sub_cues_local": all_cues, "word_boundaries_local": all_wb, "sfx_local": sfx_local,
        })

    cursor_ms, scenes_out, sfx_global, srt_lines, srt_i = 0, [], [], [], 1
    for r in rows:
        s0, s1 = cursor_ms, cursor_ms + r["duration_ms"]
        cursor_ms = s1
        for ev in r["sfx_local"]:
            sfx_global.append({"scene": r["id"], "id": ev["id"], "global_ms": s0 + ev["local_ms"], "pause_ms": ev["pause_ms"]})
        trigs = {k: {**v, "global_ms": s0 + v["local_ms"], "global_end_ms": s0 + v["local_end_ms"]} for k, v in r["triggers_local"].items()}
        cues = [{**c, "global_start_ms": s0 + c["local_start_ms"], "global_end_ms": s0 + c["local_end_ms"]} for c in r["sub_cues_local"]]
        for c in cues:
            srt_lines += [str(srt_i), f"{fmt_srt(c['global_start_ms'])} --> {fmt_srt(c['global_end_ms'])}", c["text"], ""]
            srt_i += 1
        scenes_out.append({
            "id": r["id"], "code": r["code"], "chapter": r["chapter"], "title": r["title"],
            "start_ms": s0, "end_ms": s1, "duration_ms": r["duration_ms"],
            "vo_end_local_ms": r["vo_end_local_ms"], "tail_pause_ms": r["tail_pause_ms"],
            "triggers": trigs, "sub_cues": cues,
            "word_boundaries": [{**b, "global_ms": s0 + b["local_ms"]} for b in r["word_boundaries_local"]],
        })

    total_sec = cursor_ms / 1000.0
    in_a = [x for r in rows for x in ("-i", str(r["slot_wav"]))]
    cin = "".join(f"[{i}:a]" for i in range(len(rows)))
    fade_st = max(0.5, total_sec - 0.55)

    sfx_chains = []
    mix_inputs = ["[vocals]", "[amb]"]
    for idx, ev in enumerate(sfx_global):
        ev_id = ev.get("id", "")
        delay_ms = int(ev["global_ms"])
        if ev_id in ("opening_sonar_horn", "opening_deep_rumble"):
            if ev_id == "opening_deep_rumble":
                # Subterranean low seismic coal-fire rumble + distant metallic ping (-14dB, 0.80s)
                expr = (
                    "(0.56*sin(2*PI*46*t)+0.34*sin(2*PI*69*t+0.5)+0.18*sin(2*PI*92*t+1.1))"
                    "*min(1,t/0.05)*exp(-2.6*t)+0.24*sin(2*PI*520*t)*exp(-8.0*t)"
                )
            else:
                expr = (
                    "(0.52*sin(2*PI*74*t)+0.32*sin(2*PI*111*t+0.4)+0.16*sin(2*PI*148*t+0.9))"
                    "*min(1,t/0.045)*exp(-2.8*t)+0.30*sin(2*PI*660*t)*exp(-7.5*t)"
                )
            sfx_chains.append(
                f"aevalsrc='{expr}':s=44100:d=0.80,"
                f"aformat=channel_layouts=stereo,lowpass=f=900,"
                f"afade=t=out:st=0.62:d=0.18,volume=-14dB,"
                f"adelay={delay_ms}|{delay_ms},apad=whole_dur={total_sec:.4f}[sfx{idx}];"
            )
            mix_inputs.append(f"[sfx{idx}]")

    filt = (
        f"{cin}concat=n={len(rows)}:v=0:a=1[vocals];"
        f"aevalsrc='(0.55*sin(2*PI*48*t)+0.28*sin(2*PI*72*t+0.6)+0.17*sin(2*PI*96*t+1.3))"
        f"*(0.78+0.22*sin(2*PI*0.09*t))':s=44100:d={total_sec:.4f},aformat=channel_layouts=stereo,"
        f"lowpass=f=150,afade=t=in:st=0:d=0.5,afade=t=out:st={fade_st:.3f}:d=0.55,volume={acfg['ambient_bed_db']}dB[amb];"
        + "".join(sfx_chains)
        + f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:normalize={acfg['amix_normalize']},"
        + f"{acfg['limiter']},{acfg['loudnorm']}[aout]"
    )
    subprocess.run([FFMPEG, "-y", "-v", "error", *in_a, "-filter_complex", filt, "-map", "[aout]", "-t", f"{total_sec:.4f}", "-ar", "44100", "-ac", "2", "-c:a", "libmp3lame", "-b:a", acfg["output_bitrate"], str(master_mp3)], check=True)
    shutil.rmtree(work_dir, ignore_errors=True)

    # Automated Stage A decode & loudness verification
    r_dec = subprocess.run([FFMPEG, "-v", "error", "-i", str(master_mp3), "-f", "null", "-"], capture_output=True, text=True)
    if r_dec.returncode != 0 or r_dec.stderr.strip():
        raise RuntimeError(f"Master MP3 decode error: {r_dec.stderr}")
    r_vol = subprocess.run([FFMPEG, "-i", str(master_mp3), "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True)
    mean_db, max_db = "", ""
    for ln in r_vol.stderr.splitlines():
        if "mean_volume:" in ln:
            mean_db = ln.split("mean_volume:")[1].strip()
        elif "max_volume:" in ln:
            max_db = ln.split("max_volume:")[1].strip()
    r_ln = subprocess.run([FFMPEG, "-i", str(master_mp3), "-af", "loudnorm=I=-14:TP=-1.0:LRA=7:print_format=summary", "-f", "null", "-"], capture_output=True, text=True)
    int_lufs, tp_db = "", ""
    for ln in r_ln.stderr.splitlines():
        if "Input Integrated:" in ln:
            int_lufs = ln.split("Input Integrated:")[1].strip()
        elif "Input True Peak:" in ln:
            tp_db = ln.split("Input True Peak:")[1].strip()

    actual_mp3_ms = int(round(probe_duration_sec(master_mp3) * 1000.0))
    timeline_json.write_text(json.dumps({
        "schema_version": "global_phase_a_v1",
        "episode_id": ep_id,
        "phase_a_status": "READY_FOR_USER_AUDIO_APPROVAL",
        "phase_b_locked_until_approved": True,
        "master_audio": f"audio/{master_mp3.name}",
        "subtitle_srt": f"audio/{sub_srt.name}",
        "voice": {"name": acfg["voice"], "pitch": acfg["pitch"], "rate_base": acfg["rate_base"], "rate_urgent": acfg["rate_urgent"], "rate_verdict": acfg["rate_verdict"]},
        "mastering": {
            "vocal_filter_chain": acfg["vocal_filter_chain"],
            "ambient_bed_db": acfg["ambient_bed_db"],
            "outro_tail_ambient_ms": acfg["outro_tail_ambient_ms"],
            "amix_normalize": acfg["amix_normalize"],
            "loudnorm": acfg["loudnorm"],
            "actual_mp3_ms": actual_mp3_ms,
            "mean_volume": mean_db,
            "max_volume": max_db,
            "integrated_lufs": int_lufs,
            "true_peak": tp_db,
            "size_bytes": master_mp3.stat().st_size,
            "md5": hashlib.md5(master_mp3.read_bytes()).hexdigest(),
        },
        "sfx_events": sfx_global,
        "total_duration_ms": cursor_ms,
        "total_duration_sec": round(total_sec, 3),
        "scenes": scenes_out,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    sub_srt.write_text("\n".join(srt_lines), encoding="utf-8")
    log(f"[PHASE A DONE] {master_mp3} ({actual_mp3_ms/1000:.2f}s | {int_lufs} | TP {tp_db} | mean {mean_db}) | {timeline_json}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ep", required=True, help="Episode folder name under data/episodes/, e.g. ep10_centralia")
    ap.add_argument("--storyboard", default="storyboard_v4.json")
    args = ap.parse_args()
    asyncio.run(run_phase_a(args.ep, args.storyboard))
