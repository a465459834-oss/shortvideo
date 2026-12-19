#!/usr/bin/env python3
"""
《经纬卷宗 · 时空多米诺》S02 EP.02（莫霍计划）专用 Phase A 整句连贯音轨与混音母带管线

彻底修复：
  1. 整句一次性 Edge-TTS 合成（严禁按碎字幕或 Whisper 强行劈字插停顿，彻底消除口吃与专有名词劈开）；
  2. 同音纠偏仅作用于 TTS 输入（地壳->地确、岩芯->岩心、取芯->取心），画面硬字幕 100% 保留规范汉字；
  3. 每句首尾 15ms 微淡入淡出防硬切杂音；句间停顿 0.28–0.30s、章节转场 0.55–0.60s，杜绝 >1s 冷场死寂；
  4. 真实暗黑悬疑纪录片 BGM（assets/audio/ep04_score/bgm_impact_prelude.mp3，只读引用）+ 2.7kHz 人声清晰度凹陷 +
     sidechaincompress 侧链闪避压至人声下方约 -22 dB；
  5. 四大节点战术地图音效（开场坐标锁定、3600m 深海下钻、1966 国会断供、片尾多米诺飞线）；
  6. 双遍 EBU R128 标准化至 -14.0 LUFS / -1.0 dBTP，输出锁死版 s02_master.mp3 + s02_timeline.json + s02_v4.srt。
"""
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

EP_DIR = Path(__file__).resolve().parent
ROOT = EP_DIR.parent.parent.parent  # anomaly-coordinates/
AUDIO_DIR = EP_DIR / "audio"
SEG_DIR = AUDIO_DIR / "segments"
WORK_DIR = AUDIO_DIR / "_work_v2"
STORYBOARD_PATH = EP_DIR / "storyboard_v4.json"
BGM_PATH = ROOT / "assets" / "audio" / "ep04_score" / "bgm_impact_prelude.mp3"
WHOOSH_WAV = ROOT / "skills" / "14_xiaopu-motion-generator" / "template" / "public" / "sfx" / "w-mid.wav"

MASTER_MP3 = AUDIO_DIR / "s02_master.mp3"
TIMELINE_JSON = AUDIO_DIR / "s02_timeline.json"
SUB_SRT = AUDIO_DIR / "s02_v4.srt"
QA_REPORT = AUDIO_DIR / "audio_qa_report.json"

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
VOICE = "zh-CN-YunjianNeural"
PITCH = "-2Hz"
FPS_TIMELINE = 30

# 送入 TTS 前同音纠偏（仅作用于发音，绝不改变硬字幕显示）
PRONUNCIATION_MAP = {
    "地壳": "地确",
    "岩芯": "岩心",
    "取芯": "取心",
}

DIGITS_ZH = "零一二三四五六七八九"


def log(msg: str):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def ms_to_frame(ms: int, fps: int = FPS_TIMELINE) -> int:
    return int(round(max(0, ms) * fps / 1000.0))


def fmt_srt(ms: int) -> str:
    ms = max(0, int(round(ms)))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def probe_duration_sec(path: Path) -> float:
    r = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True)
    for ln in r.stderr.splitlines():
        if "Duration:" in ln:
            tok = ln.split("Duration:")[1].split(",")[0].strip()
            h, m, s = tok.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def apply_pronunciation(text: str, extra: dict | None = None) -> str:
    pmap = dict(PRONUNCIATION_MAP)
    if extra:
        pmap.update(extra)
    out = text
    for src, dst in sorted(pmap.items(), key=lambda kv: -len(kv[0])):
        out = out.replace(src, dst)
    return out


def _spoken_chars(s: str) -> str:
    return re.sub(r"[\s|，。、；：？！“”‘’（）()—\-·,.?!:《》/]+", "", s or "")


def _int_to_zh(n: int) -> str:
    if n == 0:
        return "零"
    units = ["", "十", "百", "千", "万"]
    if n < 10:
        return DIGITS_ZH[n]
    if n < 20:
        return "十" + ("" if n == 10 else DIGITS_ZH[n % 10])
    if n < 100:
        t, o = divmod(n, 10)
        return DIGITS_ZH[t] + "十" + ("" if o == 0 else DIGITS_ZH[o])
    if n < 10000:
        s = ""
        digits = [int(c) for c in str(n)]
        L = len(digits)
        zero = False
        for i, d in enumerate(digits):
            pos = L - 1 - i
            if d == 0:
                zero = True
            else:
                if zero:
                    s += "零"
                    zero = False
                s += DIGITS_ZH[d] + units[pos]
        return s
    w, rem = divmod(n, 10000)
    res = _int_to_zh(w) + "万"
    if rem == 0:
        return res
    if rem < 1000:
        res += "零"
    return res + _int_to_zh(rem)


def norm_for_align(text: str) -> str:
    s = text or ""
    s = re.sub(r"(\d{4})年", lambda m: "".join(DIGITS_ZH[int(c)] for c in m.group(1)) + "年", s)
    s = re.sub(r"(\d+)\.(\d+)", lambda m: _int_to_zh(int(m.group(1))) + "点" + "".join(DIGITS_ZH[int(c)] for c in m.group(2)), s)
    s = re.sub(r"\d+", lambda m: _int_to_zh(int(m.group(0))), s)
    return _spoken_chars(s)


async def synth_whole_sentence(tts_text: str, rate: str, out_mp3: Path) -> list[dict]:
    """整句一次送入 Edge-TTS，严禁切片拼接，返回原生 WordBoundary 列表。"""
    comm = edge_tts.Communicate(
        tts_text,
        voice=VOICE,
        rate=rate,
        pitch=PITCH,
        boundary="WordBoundary",
    )
    boundaries = []
    with out_mp3.open("wb") as f:
        async for chunk in comm.stream():
            ctype = chunk.get("type")
            if ctype == "audio":
                f.write(chunk["data"])
            elif ctype == "WordBoundary":
                boundaries.append({
                    "text": chunk.get("text", ""),
                    "offset_ms": chunk.get("offset", 0) / 10000.0,
                    "duration_ms": chunk.get("duration", 0) / 10000.0,
                })
    return boundaries


def trim_and_fade_segment(raw_mp3: Path, clean_wav: Path) -> tuple[float, float]:
    """
    温和去首尾空白 + 强制首尾 15ms 微淡入淡出消除硬切杂音。
    返回 (lead_trimmed_ms, clean_duration_ms)。
    """
    raw_dur = probe_duration_sec(raw_mp3)
    tmp_trim = raw_mp3.with_suffix(".trim.wav")
    # 1) Measure lead trim by trimming start only first
    start_only = raw_mp3.with_suffix(".st.wav")
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", "-i", str(raw_mp3),
            "-af", "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.02",
            "-ar", "44100", "-ac", "2", str(start_only),
        ],
        check=True,
    )
    st_dur = probe_duration_sec(start_only)
    lead_trim_ms = max(0.0, (raw_dur - st_dur) * 1000.0)

    # 2) Gently trim trailing silence while protecting final syllable (-54dB + 0.06s tail)
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", "-i", str(start_only),
            "-af", "areverse,silenceremove=start_periods=1:start_threshold=-54dB:start_silence=0.06,areverse",
            "-ar", "44100", "-ac", "2", str(tmp_trim),
        ],
        check=True,
    )
    dur = max(0.15, probe_duration_sec(tmp_trim))
    fade_out_st = max(0.02, dur - 0.015)

    # 3) Apply 15ms fade-in & 15ms fade-out
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", "-i", str(tmp_trim),
            "-af", f"afade=t=in:st=0:d=0.015,afade=t=out:st={fade_out_st:.4f}:d=0.015",
            "-ar", "44100", "-ac", "2", str(clean_wav),
        ],
        check=True,
    )
    start_only.unlink(missing_ok=True)
    tmp_trim.unlink(missing_ok=True)
    return lead_trim_ms, dur * 1000.0


def build_char_timeline(display_text: str, tts_text: str, dur_ms: float, lead_trim_ms: float, base_ms: int, boundaries: list[dict]):
    """用整句 WordBoundary 为显示文本构建逐字毫秒时间线。"""
    disp_norm = norm_for_align(display_text)
    tts_norm = norm_for_align(tts_text)
    total = max(1, len(disp_norm))

    chars, btimes = [], []
    for b in boundaries:
        piece = norm_for_align(b.get("text", ""))
        if not piece:
            continue
        t0 = max(0.0, float(b["offset_ms"]) - lead_trim_ms)
        step = max(30.0, float(b.get("duration_ms", 60.0)) / len(piece))
        for k, ch in enumerate(piece):
            chars.append(ch)
            btimes.append(t0 + step * k)

    track = "".join(chars)
    times = None
    if track:
        arr = [None] * total
        target = tts_norm if len(tts_norm) == total else disp_norm
        sm = difflib.SequenceMatcher(None, target, track, autojunk=False)
        matched = 0
        for a, b, sz in sm.get_matching_blocks():
            if sz > 0:
                matched += sz
                for k in range(sz):
                    if a + k < total:
                        arr[a + k] = btimes[b + k]
        if matched / float(total) >= 0.40:
            idx = [i for i, v in enumerate(arr) if v is not None]
            fb = dur_ms / total
            for i in range(idx[0]):
                arr[i] = max(0.0, arr[idx[0]] - fb * (idx[0] - i))
            for p, q in zip(idx, idx[1:]):
                for k in range(p + 1, q):
                    arr[k] = arr[p] + (arr[q] - arr[p]) * (k - p) / (q - p)
            for i in range(idx[-1] + 1, total):
                arr[i] = arr[idx[-1]] + fb * (i - idx[-1])
            for i in range(1, total):
                arr[i] = max(arr[i], arr[i - 1])
            scale = (dur_ms - 30.0) / max(1.0, arr[-1]) if arr[-1] > dur_ms else 1.0
            times = [t * scale for t in arr]

    if times is None:
        times = [dur_ms * i / float(total) for i in range(total)]
    return disp_norm, [base_ms + t for t in times]


def make_silence_wav(dur_ms: int, out_wav: Path):
    dur_s = max(0.005, dur_ms / 1000.0)
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error",
            "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
            "-t", f"{dur_s:.4f}", "-ar", "44100", "-ac", "2", str(out_wav),
        ],
        check=True,
    )


def concat_wavs(wavs: list[Path], out_wav: Path):
    if len(wavs) == 1:
        shutil.copyfile(wavs[0], out_wav)
        return
    in_args = [x for w in wavs for x in ("-i", str(w))]
    cin = "".join(f"[{i}:a]" for i in range(len(wavs)))
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", *in_args,
            "-filter_complex", f"{cin}concat=n={len(wavs)}:v=0:a=1[a]",
            "-map", "[a]", "-ar", "44100", "-ac", "2", str(out_wav),
        ],
        check=True,
    )


def run_readonly_whisper_audit(segments_meta: list[dict]) -> list[dict]:
    """只读听写连贯度体检：绝不劈句重录，仅核查整句连贯度与可读性。"""
    try:
        import numpy as np
        from faster_whisper import WhisperModel
    except ImportError:
        log("[AUDIT] faster-whisper unavailable; skipping ASR audit")
        return []
    log("[AUDIT] Loading faster-whisper (small, cpu:int8) for read-only whole-sentence coherence audit...")
    model = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=8)
    report = []
    for seg in segments_meta:
        # Decode to 16kHz mono float32 via FFmpeg to bypass PyAV compatibility issues
        r_pcm = subprocess.run(
            [FFMPEG, "-v", "error", "-i", str(seg["clean_wav"]), "-ar", "16000", "-ac", "1", "-f", "f32le", "-"],
            capture_output=True, check=True,
        )
        audio_np = np.frombuffer(r_pcm.stdout, dtype=np.float32)
        segs_iter, _ = model.transcribe(audio_np, language="zh", beam_size=3, vad_filter=False)
        heard = "".join(s.text for s in segs_iter).strip()
        exp_norm = norm_for_align(seg["tts_effective"])
        heard_norm = norm_for_align(heard)
        sim = difflib.SequenceMatcher(None, exp_norm, heard_norm).ratio()
        entry = {
            "seg_id": seg["seg_id"],
            "scene_id": seg["scene_id"],
            "display_text": seg["display_full"],
            "tts_effective": seg["tts_effective"],
            "heard": heard,
            "char_similarity": round(sim, 3),
            "duration_ms": round(seg["dur_ms"], 1),
        }
        report.append(entry)
        log(f"  [AUDIT] {seg['seg_id']} ({seg['scene_id']}) {seg['dur_ms']/1000:.2f}s sim={sim:.2f} | heard='{heard}'")
    return report


async def run_phase_a():
    sb = json.loads(STORYBOARD_PATH.read_text(encoding="utf-8"))
    overrides = sb.get("pronunciation_overrides") or {}

    # Clean old audio directory completely
    if AUDIO_DIR.exists():
        for item in AUDIO_DIR.iterdir():
            shutil.rmtree(item) if item.is_dir() else item.unlink()
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    SEG_DIR.mkdir(parents=True, exist_ok=True)
    WORK_DIR.mkdir(parents=True, exist_ok=True)

    scenes_out = []
    scene_wavs = []
    all_segments_meta = []
    srt_lines = []
    srt_idx = 1
    cursor_ms = 0
    seg_counter = 0

    log(f"[STEP 1/4] Whole-sentence Edge-TTS synthesis ({VOICE}, pitch={PITCH}) with pronunciation overrides {overrides}")

    for sc in sb["scenes"]:
        sid = sc["id"]
        lead_ms = int(sc.get("voice_lead_ms", 0))
        tail_ms = int(sc.get("tail_pause_ms", 550))
        local_ms = 0
        sc_wav_parts = []
        sc_cues = []
        sc_segs_out = []
        sc_char_tracks = []  # (disp_norm, char_times_local)

        if lead_ms > 0:
            sil = WORK_DIR / f"{sid}_lead.wav"
            make_silence_wav(lead_ms, sil)
            sc_wav_parts.append(sil)
            local_ms += lead_ms

        for part in sc["parts"]:
            seg_counter += 1
            seg_id = f"seg_{seg_counter:03d}"
            p_before = int(part.get("pause_before_ms", 0))
            p_after = int(part.get("pause_after_ms", 0))

            if p_before > 0:
                sil = WORK_DIR / f"{seg_id}_pre.wav"
                make_silence_wav(p_before, sil)
                sc_wav_parts.append(sil)
                local_ms += p_before

            display_phrased = part["display_phrased"]
            cue_lines = [c.strip() for c in display_phrased.split("|") if c.strip()]
            # Enforce <= 16 visible chars per subtitle line
            for cl in cue_lines:
                vis_len = len(re.sub(r"[\s，。、；：？！—,.?!]+", "", cl))
                if vis_len > 16:
                    log(f"  [WARN] Subtitle line > 16 chars ({vis_len}): {cl}")

            display_full = "".join(cue_lines)
            tts_raw = part["tts_sentence"]
            tts_effective = apply_pronunciation(tts_raw, overrides)
            rate = part.get("rate", "-2%")

            raw_mp3 = SEG_DIR / f"{seg_id}.mp3"
            clean_wav = WORK_DIR / f"{seg_id}_clean.wav"
            boundaries = await synth_whole_sentence(tts_effective, rate, raw_mp3)
            lead_trim_ms, dur_ms = trim_and_fade_segment(raw_mp3, clean_wav)
            dur_ms_int = int(round(dur_ms))

            seg_start_local = local_ms
            seg_end_local = seg_start_local + dur_ms_int

            disp_norm, char_times_local = build_char_timeline(
                display_full, tts_effective, dur_ms, lead_trim_ms, seg_start_local, boundaries
            )
            sc_char_tracks.append((disp_norm, char_times_local))

            # Map display_phrased `|` lines onto exact WordBoundary intervals
            char_pos = 0
            for ci, line_txt in enumerate(cue_lines):
                ln_norm = norm_for_align(line_txt)
                ln_len = max(1, len(ln_norm))
                c_start = int(round(char_times_local[min(char_pos, len(char_times_local) - 1)]))
                next_pos = min(char_pos + ln_len, len(char_times_local))
                if ci == len(cue_lines) - 1:
                    c_end = seg_end_local
                else:
                    c_end = int(round(char_times_local[min(next_pos, len(char_times_local) - 1)]))
                c_end = max(c_start + 120, min(seg_end_local, c_end))
                sc_cues.append({
                    "text": line_txt,
                    "local_start_ms": c_start,
                    "local_end_ms": c_end,
                    "global_start_ms": cursor_ms + c_start,
                    "global_end_ms": cursor_ms + c_end,
                })
                srt_lines += [
                    str(srt_idx),
                    f"{fmt_srt(cursor_ms + c_start)} --> {fmt_srt(cursor_ms + c_end)}",
                    line_txt,
                    "",
                ]
                srt_idx += 1
                char_pos = next_pos

            sc_wav_parts.append(clean_wav)
            local_ms = seg_end_local

            sc_segs_out.append({
                "seg_id": seg_id,
                "part_id": part["part_id"],
                "rate": rate,
                "display_text": display_full,
                "tts_effective": tts_effective,
                "local_start_ms": seg_start_local,
                "local_end_ms": seg_end_local,
                "global_start_ms": cursor_ms + seg_start_local,
                "global_end_ms": cursor_ms + seg_end_local,
                "duration_ms": dur_ms_int,
            })
            all_segments_meta.append({
                "seg_id": seg_id,
                "scene_id": sid,
                "display_full": display_full,
                "tts_effective": tts_effective,
                "clean_wav": clean_wav,
                "dur_ms": dur_ms,
            })
            log(f"  [TTS] {seg_id} ({sid}/{part['part_id']}) {dur_ms/1000:.2f}s rate={rate} | {tts_effective}")

            if p_after > 0:
                sil = WORK_DIR / f"{seg_id}_post.wav"
                make_silence_wav(p_after, sil)
                sc_wav_parts.append(sil)
                local_ms += p_after

        vo_end_local_ms = local_ms

        if tail_ms > 0:
            sil = WORK_DIR / f"{sid}_tail.wav"
            make_silence_wav(tail_ms, sil)
            sc_wav_parts.append(sil)
            local_ms += tail_ms

        sc_wav = WORK_DIR / f"{sid}_slot.wav"
        concat_wavs(sc_wav_parts, sc_wav)
        scene_wavs.append(sc_wav)

        # Resolve scene triggers from concatenated character tracks
        full_norm = "".join(t[0] for t in sc_char_tracks)
        full_times = [ms for t in sc_char_tracks for ms in t[1]]
        trigs_out = {}
        for tk, needle in (sc.get("triggers") or {}).items():
            n_norm = norm_for_align(needle)
            pos = full_norm.find(n_norm)
            t_loc = int(round(full_times[pos])) if (pos >= 0 and pos < len(full_times)) else lead_ms
            trigs_out[tk] = {
                "keyword": needle,
                "local_ms": t_loc,
                "global_ms": cursor_ms + t_loc,
                "global_frame_30fps": ms_to_frame(cursor_ms + t_loc),
            }

        s0 = cursor_ms
        s1 = cursor_ms + local_ms
        scenes_out.append({
            "id": sid,
            "code": sc["code"],
            "chapter": sc["chapter"],
            "start_ms": s0,
            "end_ms": s1,
            "duration_ms": local_ms,
            "start_frame_30fps": ms_to_frame(s0),
            "end_frame_30fps": ms_to_frame(s1),
            "vo_end_local_ms": vo_end_local_ms,
            "tail_pause_ms": tail_ms,
            "segments": sc_segs_out,
            "triggers": trigs_out,
            "sub_cues": sc_cues,
        })
        cursor_ms = s1

    total_sec = cursor_ms / 1000.0
    log(f"[STEP 2/4] Whole-sentence synthesis complete: {len(all_segments_meta)} sentences, total={total_sec:.3f}s")

    # Read-only Whisper coherence check (NEVER re-slices sentences!)
    audit_entries = run_readonly_whisper_audit(all_segments_meta)

    # Concatenate raw dry vocal master
    dry_vocals_wav = WORK_DIR / "dry_vocals.wav"
    concat_wavs(scene_wavs, dry_vocals_wav)

    # STEP 3/4: Studio vocal chain + Sidechained Documentary BGM (-22 dB below voice) + 4 Tactical Map SFX
    log("[STEP 3/4] Mixing studio vocals + sidechained documentary BGM (-22 dB) + 4 tactical SFX...")

    # Trigger timestamps for the 4 tactical SFX nodes
    t_open_ms = 120
    t_drill_ms = scenes_out[1]["triggers"]["depth_3600m"]["global_ms"]
    t_gavel_ms = scenes_out[3]["triggers"]["congress_stop"]["global_ms"]
    t_arc_ms = scenes_out[5]["triggers"]["outro_next"]["global_ms"]

    sfx_events = [
        {"id": "opening_coord_lock", "scene": "S01", "global_ms": t_open_ms},
        {"id": "deep_sea_drill_3600m", "scene": "S02", "global_ms": t_drill_ms},
        {"id": "congress_1966_cutoff", "scene": "S04", "global_ms": t_gavel_ms},
        {"id": "domino_arc_launch", "scene": "S06", "global_ms": t_arc_ms},
    ]

    # Vocal EQ + compression + subtle studio room -> split into [v_mix] and [v_sc] for sidechaincompress
    vocal_chain = (
        "equalizer=f=110:width_type=h:width=80:g=3.5,"
        "equalizer=f=240:width_type=h:width=120:g=1.8,"
        "equalizer=f=4800:width_type=h:width=1500:g=-4.0,"
        "acompressor=threshold=-18dB:ratio=3:attack=15:release=120,"
        "aecho=0.8:0.88:28:0.10,volume=7.5dB"
    )

    fade_out_bgm = max(1.0, total_sec - 1.1)

    # Pure harmonic tactical SFX (Zero harsh white noise!)
    # 1. Opening coord lock: soft low whoosh + crisp electronic ping (880Hz + 1320Hz)
    sfx1_expr = (
        "0.30*sin(2*PI*(65+40*t)*t)*sin(PI*min(1,t/0.45))*exp(-3.2*t)"
        "+0.28*sin(2*PI*880*max(0,t-0.12))*exp(-11*max(0,t-0.12))*gt(t,0.12)"
        "+0.14*sin(2*PI*1320*max(0,t-0.12))*exp(-14*max(0,t-0.12))*gt(t,0.12)"
    )
    # 2. 3600m deep sea drill: downward sub-whoosh + deep sonar ping (520Hz)
    sfx2_expr = (
        "0.38*sin(2*PI*(110-55*t)*t)*min(1,t/0.06)*exp(-3.6*t)"
        "+0.24*sin(2*PI*520*max(0,t-0.10))*exp(-9.5*max(0,t-0.10))*gt(t,0.10)"
    )
    # 3. 1966 Congress cutoff: low impact thud + sharp double alert ping (740Hz)
    sfx3_expr = (
        "0.44*sin(2*PI*(68-26*t)*t)*exp(-5.8*t)"
        "+0.22*sin(2*PI*740*max(0,t-0.08))*exp(-13*max(0,t-0.08))*gt(t,0.08)"
    )
    # 4. Domino arc launch: rising tactical whoosh + radar lock ping (960Hz)
    sfx4_expr = (
        "0.32*sin(2*PI*(70+65*t)*t)*sin(PI*min(1,t/0.55))*exp(-2.8*t)"
        "+0.26*sin(2*PI*960*max(0,t-0.20))*exp(-10*max(0,t-0.20))*gt(t,0.20)"
    )

    pre_master_wav = WORK_DIR / "pre_master.wav"
    if not BGM_PATH.exists():
        raise FileNotFoundError(f"Documentary BGM missing: {BGM_PATH}")

    filt = (
        # Vocal bus split for sidechain ducking
        f"[0:a]{vocal_chain},asplit=2[v_mix][v_sc];"
        # BGM bus: trim to total_sec, notch 2.7kHz vocal pocket, warm lowpass, set base -19dB then sidechain duck to ~-22..-24dB under speech
        f"[1:a]atrim=start=2.0:duration={total_sec:.4f},asetpts=PTS-STARTPTS,"
        f"aformat=sample_rates=44100:channel_layouts=stereo,"
        f"equalizer=f=2700:width_type=q:width=1.4:g=-5.5,"
        f"lowpass=f=4200,volume=-18dB,"
        f"afade=t=in:st=0:d=0.6,afade=t=out:st={fade_out_bgm:.3f}:d=1.05[bgm_raw];"
        f"[bgm_raw][v_sc]sidechaincompress=threshold=0.025:ratio=3.5:attack=35:release=320:makeup=1[bgm_ducked];"
        # 4 Tactical SFX
        f"aevalsrc='{sfx1_expr}':s=44100:d=0.70,aformat=channel_layouts=stereo,lowpass=f=2800,"
        f"afade=t=out:st=0.52:d=0.18,volume=-15dB,adelay={t_open_ms}|{t_open_ms},apad=whole_dur={total_sec:.4f}[sfx1];"
        f"aevalsrc='{sfx2_expr}':s=44100:d=0.75,aformat=channel_layouts=stereo,lowpass=f=2400,"
        f"afade=t=out:st=0.55:d=0.20,volume=-15dB,adelay={t_drill_ms}|{t_drill_ms},apad=whole_dur={total_sec:.4f}[sfx2];"
        f"aevalsrc='{sfx3_expr}':s=44100:d=0.65,aformat=channel_layouts=stereo,lowpass=f=2400,"
        f"afade=t=out:st=0.48:d=0.17,volume=-14dB,adelay={t_gavel_ms}|{t_gavel_ms},apad=whole_dur={total_sec:.4f}[sfx3];"
        f"aevalsrc='{sfx4_expr}':s=44100:d=0.75,aformat=channel_layouts=stereo,lowpass=f=2800,"
        f"afade=t=out:st=0.55:d=0.20,volume=-15dB,adelay={t_arc_ms}|{t_arc_ms},apad=whole_dur={total_sec:.4f}[sfx4];"
        # Final bus mix (normalize=0!) + limiter
        f"[v_mix][bgm_ducked][sfx1][sfx2][sfx3][sfx4]amix=inputs=6:duration=first:normalize=0,"
        f"alimiter=limit=0.84:level=disabled[aout]"
    )

    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error",
            "-i", str(dry_vocals_wav),
            "-i", str(BGM_PATH),
            "-filter_complex", filt,
            "-map", "[aout]", "-t", f"{total_sec:.4f}",
            "-ar", "44100", "-ac", "2", str(pre_master_wav),
        ],
        check=True,
    )

    # STEP 4/4: Two-pass EBU R128 loudnorm -> exact -14.0 LUFS / -1.0 dBTP
    log("[STEP 4/4] Two-pass EBU R128 loudnorm (-14.0 LUFS / -1.0 dBTP)...")
    r_m = subprocess.run(
        [FFMPEG, "-i", str(pre_master_wav), "-af", "loudnorm=I=-14:TP=-1.0:LRA=7:print_format=json", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    ln_filter = "loudnorm=I=-14:TP=-1.0:LRA=7"
    m_json = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r_m.stderr, re.DOTALL)
    if m_json:
        st = json.loads(m_json.group(0))
        ln_filter = (
            f"loudnorm=I=-14:TP=-1.0:LRA=7:linear=true"
            f":measured_I={st['input_i']}:measured_TP={st['input_tp']}"
            f":measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}"
            f":offset={st['target_offset']}"
        )

    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", "-i", str(pre_master_wav),
            "-af", ln_filter, "-t", f"{total_sec:.4f}",
            "-ar", "44100", "-ac", "2", "-c:a", "libmp3lame", "-b:a", "192k",
            str(MASTER_MP3),
        ],
        check=True,
    )

    # Automated QA: decode + ebur128 + silencedetect (>1.0s dead silence check)
    r_dec = subprocess.run([FFMPEG, "-v", "error", "-i", str(MASTER_MP3), "-f", "null", "-"], capture_output=True, text=True)
    if r_dec.returncode != 0 or r_dec.stderr.strip():
        raise RuntimeError(f"Master MP3 decode error: {r_dec.stderr}")

    r_eb = subprocess.run([FFMPEG, "-i", str(MASTER_MP3), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    int_lufs, tp_db, lra_lu = "", "", ""
    in_sum = False
    for ln in r_eb.stderr.splitlines():
        if "Summary:" in ln:
            in_sum = True
        if in_sum:
            if "I:" in ln and "LUFS" in ln:
                int_lufs = ln.strip()
            elif "LRA:" in ln and "LU" in ln:
                lra_lu = ln.strip()
            elif "Peak:" in ln and "dBFS" in ln:
                tp_db = ln.strip()

    r_sil = subprocess.run(
        [FFMPEG, "-i", str(MASTER_MP3), "-af", "silencedetect=noise=-48dB:d=1.0", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    sil_hits = [ln.strip() for ln in r_sil.stderr.splitlines() if "silence_duration:" in ln]

    actual_mp3_ms = int(round(probe_duration_sec(MASTER_MP3) * 1000.0))
    md5 = hashlib.md5(MASTER_MP3.read_bytes()).hexdigest()

    QA_REPORT.write_text(json.dumps({
        "episode_id": "s02_ep02_project_mohole",
        "mode": "whole_sentence_no_fragment_splice",
        "pronunciation_overrides": overrides,
        "bgm_source": str(BGM_PATH.relative_to(ROOT)),
        "bgm_mix": "2.7kHz -5.5dB notch + sidechaincompress (~-22 dB below voice)",
        "tactical_sfx_events": sfx_events,
        "dead_silence_gt_1s_count": len(sil_hits),
        "dead_silence_hits": sil_hits,
        "ebur128": {"integrated": int_lufs, "lra": lra_lu, "peak": tp_db},
        "segments_audit": audit_entries,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    TIMELINE_JSON.write_text(json.dumps({
        "schema_version": "s02_ep02_whole_sentence_v2",
        "episode_id": "s02_ep02_project_mohole",
        "phase_a_status": "READY_FOR_USER_AUDIO_APPROVAL",
        "fps": FPS_TIMELINE,
        "total_frames_30fps": ms_to_frame(cursor_ms),
        "master_audio": f"audio/{MASTER_MP3.name}",
        "qa_report": f"audio/{QA_REPORT.name}",
        "subtitle_srt": f"audio/{SUB_SRT.name}",
        "mastering": {
            "actual_mp3_ms": actual_mp3_ms,
            "integrated_lufs": int_lufs,
            "true_peak": tp_db,
            "bgm_source": str(BGM_PATH.relative_to(ROOT)),
            "size_bytes": MASTER_MP3.stat().st_size,
            "md5": md5,
        },
        "sfx_events": sfx_events,
        "total_duration_ms": cursor_ms,
        "total_duration_sec": round(total_sec, 3),
        "scenes": scenes_out,
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    SUB_SRT.write_text("\n".join(srt_lines), encoding="utf-8")
    shutil.rmtree(WORK_DIR, ignore_errors=True)

    log(f"[PHASE A V2 DONE] {MASTER_MP3.name} ({actual_mp3_ms/1000:.2f}s | {int_lufs} | {tp_db} | dead_silence>1s={len(sil_hits)})")


if __name__ == "__main__":
    asyncio.run(run_phase_a())
