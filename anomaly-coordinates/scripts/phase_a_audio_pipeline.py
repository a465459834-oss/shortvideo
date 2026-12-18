#!/usr/bin/env python3
"""
《经纬卷宗 · 时空多米诺》全系列通用 Phase A 自愈音轨母带与时间轴契约生成模块
（Self-Healing Audio Pipeline — 从 EP.10 起默认生效）

核心闭环：
  1. 按自然意群分句合成并保留独立切片（audio/segments/seg_001.mp3, seg_002.mp3...），
     支持单句精确重录而不影响整篇；
  2. 挂载本地 faster-whisper (small) 逐句反向听写体检，计算简体字符 + 声调/无声调拼音相似度：
     - 检出同音误读（倾倒/装船等）或吞字粘连（如“7月，镇上”“深，沿着”）时，自动在异常词前后
       注入 120ms 物理微停顿（等价 <break time="120ms"/>）或替换为同音校准字，仅对异常切片
       局部重录覆盖（最多自动重试 3 轮）；
     - 遇到原稿本身疑难错别字或连续 3 轮仍未过检的切片，终端高亮告警并写入 audio_qa_report.json；
  3. 全部切片自检完成后执行母带混音（胸腔共鸣 EQ + 压缩 + aecho 暗室短混响 + -25dB 深海底噪 +
     amix normalize=0 + alimiter + loudnorm=I=-14:TP=-1.0:LRA=7 + 结尾 0.8s 余韵缓冲），
     最终导出锁死版 epXX_master.mp3、audio_qa_report.json、epXX_v4.srt 与含 30fps 帧号的 epXX_timeline.json。

用法：
  python scripts/phase_a_audio_pipeline.py --ep ep10_centralia
  python scripts/phase_a_audio_pipeline.py --ep ep10_centralia --no-whisper   # 仅调试跳过听写
"""
import argparse
import asyncio
import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import yaml

try:
    import zhconv
except ImportError:
    zhconv = None

try:
    from pypinyin import Style, lazy_pinyin
except ImportError:
    Style = None
    lazy_pinyin = None

try:
    import ctranslate2
    from faster_whisper import WhisperModel
except ImportError:
    ctranslate2 = None
    WhisperModel = None

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config.yaml"
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

# 常见 TTS 易错词 / 同音校准扩展表（自愈阶段自动匹配）
AUTO_HOMOPHONE_REPAIRS = {
    "公海倾倒": "公海轻倒",
    "倾倒": "轻倒",
    "载货": "货量",
    "佯攻": "洋攻",
    "装船": "装、船",
    "荷比边境": "荷、比边境",
}

DIGITS_ZH = "零一二三四五六七八九"


def log(msg: str):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def ms_to_frame(ms: int, fps: int = 30) -> int:
    return int(round(max(0, ms) * fps / 1000.0))


def load_global_audio_config() -> dict:
    cfg = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8"))
    tts = cfg.get("tts") or {}
    mastering = tts.get("mastering") or {}
    sh = tts.get("self_healing") or {}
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
        "next_file_transition_ms": int(mastering.get("next_file_transition_ms", 1400)),
        "next_file_sfx_offset_ms": int(mastering.get("next_file_sfx_offset_ms", 600)),
        "next_file_sfx_db": float(mastering.get("next_file_sfx_db", -16)),
        "amix_normalize": int(mastering.get("amix_normalize", 0)),
        "limiter": mastering.get("limiter", "alimiter=limit=0.84:level=disabled"),
        "loudnorm": mastering.get("loudnorm", "loudnorm=I=-14:TP=-1.0:LRA=7"),
        "output_bitrate": mastering.get("output_bitrate", "192k"),
        # Self-healing config
        "sh_enabled": bool(sh.get("enabled", True)),
        "whisper_model": sh.get("whisper_model", "small"),
        "whisper_device": sh.get("whisper_device", "auto"),
        "whisper_language": sh.get("whisper_language", "zh"),
        "keep_segment_files": bool(sh.get("keep_segment_files", True)),
        "max_retries": int(sh.get("max_retries", 3)),
        "min_pinyin_sim": float(sh.get("min_pinyin_similarity", 0.90)),
        "min_char_sim": float(sh.get("min_char_similarity", 0.80)),
        "micro_break_ms": int(sh.get("micro_break_ms", 120)),
        "qa_report_name": sh.get("qa_report_name", "audio_qa_report.json"),
        "timeline_fps": int(sh.get("timeline_fps", 30)),
    }


def apply_pronunciation_map(text: str, pmap: dict) -> str:
    out = text
    for src, dst in sorted(pmap.items(), key=lambda kv: -len(kv[0])):
        out = out.replace(src, dst)
    return out


def _spoken_chars(s: str) -> str:
    return re.sub(r"[\s|，。、；：？！“”‘’（）()—\-·,.?!:《》/]+", "", s or "")


def _int_to_zh(n: int) -> str:
    if n == 0:
        return "零"
    if n < 0:
        return "负" + _int_to_zh(-n)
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


def normalize_zh_spoken(text: str) -> str:
    """将简体/繁体文本及阿拉伯数字统一规范为可比对的普通话口语简体字序列。"""
    s = text or ""
    if zhconv is not None:
        s = zhconv.convert(s, "zh-cn")
    # 去掉千分位逗号：3,700 -> 3700
    s = re.sub(r"(?<=\d),(?=\d{3})", "", s)
    # 年份逐位读：1962年 -> 一九六二年
    s = re.sub(
        r"(\d{4})年",
        lambda m: "".join(DIGITS_ZH[int(c)] for c in m.group(1)) + "年",
        s,
    )
    # 5位及以上编号/邮编逐位读：17927 -> 一七九二七
    s = re.sub(
        r"(?<!\d)(\d{5,})(?!\d)",
        lambda m: "".join(DIGITS_ZH[int(c)] for c in m.group(1)),
        s,
    )
    # 其余阿拉伯整数转中文数字：61号 -> 六十一号, 27日 -> 二十七日
    s = re.sub(r"\d+", lambda m: _int_to_zh(int(m.group(0))), s)
    # 统一口语“两百/二百”、“两千/二千”微小等价
    s = s.replace("两百", "二百").replace("两千", "二千")
    return _spoken_chars(s)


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


def adjust_rate_str(rate_str: str, delta_pct: int) -> str:
    m = re.match(r"^\s*([+-]?\d+)\s*%\s*$", rate_str or "-2%")
    val = int(m.group(1)) if m else -2
    val = max(-15, min(10, val + delta_pct))
    return f"{val:+d}%"


def join_cues_for_tts(cues: list[str]) -> str:
    """用自然中文逗号拼接意群短句，彻底杜绝 '|' 剥离后相邻两句粘连吞字（如 '深沿着'、'7月镇上'）。"""
    out = ""
    for c in cues:
        c = c.strip()
        if not c:
            continue
        if out and out[-1] not in "，。！？；：、—,.!?;:":
            out += "，"
        out += c
    return out


def split_part_into_segments(disp_phrased: str, tts_phrased: str, max_seg_chars: int = 34, keep_single: bool = False) -> list[dict]:
    """
    将一段脚本按自然意群切分为独立句子切片（每片保留 1~3 个字幕短语），
    当 keep_single=True（显式停顿锚点分片模式）时保留整片为一个独立切片，确保精确锚定物理静音间隙。
    """
    d_cues = [s.strip() for s in disp_phrased.split("|") if s.strip()]
    t_cues = [s.strip() for s in tts_phrased.split("|") if s.strip()]
    if len(t_cues) != len(d_cues):
        t_cues = list(d_cues)

    if keep_single:
        return [{
            "display_cues": [re.sub(r"[，。；：、—]+$", "", x) for x in d_cues],
            "display_phrased": "|".join(d_cues),
            "display_text": join_cues_for_tts(d_cues),
            "tts_cues": list(t_cues),
            "tts_text": re.sub(r"(?<=\d),(?=\d{3})", "", join_cues_for_tts(t_cues)),
        }]

    segments = []
    cur_d, cur_t = [], []
    cur_len = 0

    def flush():
        nonlocal cur_d, cur_t, cur_len
        if not cur_d:
            return
        segments.append({
            "display_cues": [re.sub(r"[，。；：、—]+$", "", x) for x in cur_d],
            "display_phrased": "|".join(cur_d),
            "display_text": join_cues_for_tts(cur_d),
            "tts_cues": list(cur_t),
            "tts_text": re.sub(r"(?<=\d),(?=\d{3})", "", join_cues_for_tts(cur_t)),
        })
        cur_d, cur_t, cur_len = [], [], 0

    for dc, tc in zip(d_cues, t_cues):
        clen = len(_spoken_chars(dc))
        # 若当前已积累足够字数且加上本句超长，则先切分
        if cur_d and (cur_len + clen > max_seg_chars) and (cur_len >= 12):
            flush()
        cur_d.append(dc)
        cur_t.append(tc)
        cur_len += clen
        # 遇强句末标点或单句较长时立即落片
        if dc[-1] in "。！？；!?;":
            flush()
    flush()
    return segments


async def _tts_stream_once(text: str, voice: str, rate: str, pitch: str, out_mp3: Path) -> list[dict]:
    for attempt in range(1, 4):
        try:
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
        except Exception as exc:
            if attempt == 3:
                raise
            log(f"  [TTS RETRY {attempt}/3] {exc}")
            await asyncio.sleep(1.2)
    return []


async def synth_segment_chunks(
    chunks: list[str],
    voice: str,
    rate: str,
    pitch: str,
    out_mp3: Path,
    tmp_dir: Path,
    micro_break_ms: int = 120,
) -> list[dict]:
    """
    合成单个切片（支持单文本直出，或在自愈阶段按异常词拆分后物理拼接 120ms 微停顿，
    等价于 <break time="120ms"/> 且绝不会被 Edge-TTS 误读出英文标签）。
    """
    clean_chunks = [c.strip() for c in chunks if c.strip() and _spoken_chars(c)]
    if len(clean_chunks) <= 1:
        txt = clean_chunks[0] if clean_chunks else chunks[0]
        return await _tts_stream_once(txt, voice, rate, pitch, out_mp3)

    piece_wavs = []
    merged_boundaries = []
    cursor_ms = 0.0
    stem = out_mp3.stem
    for idx, ch_txt in enumerate(clean_chunks):
        c_mp3 = tmp_dir / f"{stem}_c{idx}.mp3"
        c_wav = tmp_dir / f"{stem}_c{idx}.wav"
        bnds = await _tts_stream_once(ch_txt, voice, rate, pitch, c_mp3)
        lead_ms = detect_lead_silence_ms(c_mp3)
        subprocess.run(
            [
                FFMPEG, "-y", "-v", "error", "-i", str(c_mp3),
                "-af",
                "silenceremove=start_periods=1:start_duration=0:start_threshold=-54dB,"
                "areverse,silenceremove=start_periods=1:start_duration=0:start_threshold=-54dB,areverse,"
                "aresample=44100,aformat=channel_layouts=stereo",
                "-ar", "44100", "-ac", "2", str(c_wav),
            ],
            check=True,
        )
        dur_ms = probe_duration_sec(c_wav) * 1000.0
        for b in bnds:
            merged_boundaries.append({
                "offset_ms": round(max(0.0, float(b["offset_ms"]) - lead_ms) + cursor_ms, 2),
                "duration_ms": float(b["duration_ms"]),
                "text": b["text"],
            })
        piece_wavs.append(c_wav)
        cursor_ms += dur_ms
        if idx < len(clean_chunks) - 1:
            gap_wav = tmp_dir / f"{stem}_gap{idx}.wav"
            subprocess.run(
                [
                    FFMPEG, "-y", "-v", "error",
                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                    "-t", f"{micro_break_ms / 1000.0:.4f}",
                    str(gap_wav),
                ],
                check=True,
            )
            piece_wavs.append(gap_wav)
            cursor_ms += micro_break_ms

    in_a = [x for pw in piece_wavs for x in ("-i", str(pw))]
    cin = "".join(f"[{i}:a]" for i in range(len(piece_wavs)))
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", *in_a,
            "-filter_complex", f"{cin}concat=n={len(piece_wavs)}:v=0:a=1[out]",
            "-map", "[out]", "-ar", "44100", "-ac", "2",
            "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3),
        ],
        check=True,
    )
    return merged_boundaries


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


def load_whisper_model(acfg: dict):
    if WhisperModel is None:
        raise RuntimeError("faster-whisper 未安装，请执行: pip install faster-whisper pypinyin zhconv")
    req_dev = acfg["whisper_device"]
    model_name = acfg["whisper_model"]
    use_cuda = False
    if req_dev == "cuda":
        use_cuda = True
    elif req_dev == "auto" and ctranslate2 is not None:
        try:
            use_cuda = ctranslate2.get_cuda_device_count() > 0
        except Exception:
            use_cuda = False

    if use_cuda:
        try:
            log(f"[WHISPER] Loading faster-whisper '{model_name}' on CUDA (float16)...")
            return WhisperModel(model_name, device="cuda", compute_type="float16"), "cuda:float16"
        except Exception as exc:
            log(f"[WHISPER] CUDA unavailable ({exc}), falling back to CPU (int8)...")

    threads = max(2, min(8, os.cpu_count() or 4))
    log(f"[WHISPER] Loading faster-whisper '{model_name}' on CPU (int8, threads={threads})...")
    return WhisperModel(model_name, device="cpu", compute_type="int8", cpu_threads=threads), "cpu:int8"


def transcribe_segment(model, audio_path: Path, lang: str = "zh") -> str:
    segs, _ = model.transcribe(
        str(audio_path),
        language=lang,
        beam_size=5,
        vad_filter=False,
        condition_on_previous_text=False,
        initial_prompt="以下是普通话简体中文纪录片旁白，包含地理地名、年份与数字。",
    )
    raw = "".join(s.text for s in segs).strip()
    if zhconv is not None:
        raw = zhconv.convert(raw, "zh-cn")
    return raw


def evaluate_transcript(expected_text: str, heard_text: str, acfg: dict) -> dict:
    """计算简体字符相似度、无声调拼音相似度、含声调拼音相似度与精确差异片段。"""
    exp_norm = normalize_zh_spoken(expected_text)
    hrd_norm = normalize_zh_spoken(heard_text)
    char_sim = difflib.SequenceMatcher(None, exp_norm, hrd_norm, autojunk=False).ratio()

    if lazy_pinyin is not None and Style is not None:
        exp_py = lazy_pinyin(exp_norm, style=Style.NORMAL)
        hrd_py = lazy_pinyin(hrd_norm, style=Style.NORMAL)
        exp_tone = lazy_pinyin(exp_norm, style=Style.TONE3)
        hrd_tone = lazy_pinyin(hrd_norm, style=Style.TONE3)
        pinyin_sim = difflib.SequenceMatcher(None, exp_py, hrd_py, autojunk=False).ratio()
        tone_sim = difflib.SequenceMatcher(None, exp_tone, hrd_tone, autojunk=False).ratio()
    else:
        exp_py, hrd_py = list(exp_norm), list(hrd_norm)
        pinyin_sim, tone_sim = char_sim, char_sim

    # 定位精确差异片段（用于针对性插入 120ms 微停顿或告警）
    mismatches = []
    sm = difflib.SequenceMatcher(None, exp_py, hrd_py, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != "equal":
            mismatches.append({
                "op": tag,
                "expected": exp_norm[i1:i2],
                "heard": hrd_norm[j1:j2],
                "expected_py": " ".join(exp_py[i1:i2]),
                "heard_py": " ".join(hrd_py[j1:j2]),
                "span": [i1, i2],
            })

    # 判定规则：
    # 1) 拼音与声调双达标且字符相似度达标 -> PASS
    # 2) 专名同音字（Whisper 写成同音同调字，如 巴勒纳肖/森特勒利雅）：pinyin_sim >= 0.96 且 tone_sim >= 0.92 -> PASS
    passed = (
        (pinyin_sim >= acfg["min_pinyin_sim"] and tone_sim >= 0.86 and char_sim >= acfg["min_char_sim"])
        or (pinyin_sim >= 0.96 and tone_sim >= 0.92)
    )
    score = round(pinyin_sim * 0.50 + tone_sim * 0.30 + char_sim * 0.20, 4)
    return {
        "passed": passed,
        "score": score,
        "char_sim": round(char_sim, 4),
        "pinyin_sim": round(pinyin_sim, 4),
        "tone_sim": round(tone_sim, 4),
        "expected_norm": exp_norm,
        "heard_norm": hrd_norm,
        "mismatches": mismatches,
    }


def build_healing_plan(base_tts: str, base_rate: str, mismatches: list[dict], retry_idx: int, acfg: dict):
    """
    根据 Whisper 检出的差异自动生成局部自愈方案（最多 3 轮）：
      - Round 1: 同音词校准 + 在异常词/日期粘连处切分并注入 120ms 微停顿（<break time="120ms"/>）
      - Round 2: 语速微降 -2% 强化咬字 + 异常词前后双侧注入 120ms 微停顿
      - Round 3: 按短句标点与异常点细粒度切分 + 120ms 微停顿 + 语速微降 -4%
    """
    actions = []
    repaired = base_tts
    combined_map = {**AUTO_HOMOPHONE_REPAIRS, **acfg["pronunciation_map"]}
    for src, dst in sorted(combined_map.items(), key=lambda kv: -len(kv[0])):
        if src in repaired and src != dst:
            repaired = repaired.replace(src, dst)
            actions.append(f"homophone:{src}->{dst}")

    # 识别日期/数字与中文边界粘连（如 "7月，镇上" 或 "5月27日，镇政府"）
    repaired = re.sub(r"(\d+[年月日号])([^\d，。！？；、])", r"\1|\2", repaired)

    # 尝试把检出的异常原词两侧打上 | 切分点，触发 120ms 物理微停顿
    for mm in mismatches[:3]:
        w = mm.get("expected", "")
        if len(w) >= 1 and w in repaired:
            repaired = repaired.replace(w, f"|{w}|", 1)
            actions.append(f"break_{acfg['micro_break_ms']}ms_around:{w}")

    if retry_idx == 1:
        chunks = [c.strip("，、 ") for c in repaired.split("|") if c.strip("，、 ")]
        if len(chunks) <= 1 and "，" in repaired:
            chunks = [c.strip() for c in repaired.split("，") if c.strip()]
            actions.append(f"clause_break_{acfg['micro_break_ms']}ms")
        rate = base_rate
    elif retry_idx == 2:
        chunks = [c.strip("，、 ") for c in re.split(r"[|，]", repaired) if c.strip("，、 ")]
        rate = adjust_rate_str(base_rate, -2)
        actions.append(f"rate_nudge:{base_rate}->{rate}")
        actions.append(f"micro_break:{acfg['micro_break_ms']}ms")
    else:
        chunks = [c.strip("，、 ") for c in re.split(r"[|，、；：]", repaired) if c.strip("，、 ")]
        rate = adjust_rate_str(base_rate, -4)
        actions.append(f"fine_split_rate:{base_rate}->{rate}")

    return chunks, rate, actions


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
            if matched / float(total) >= 0.45:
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


async def run_phase_a(ep_id: str, storyboard_name: str = "storyboard_v4.json", use_whisper: bool = True, rerecord_ids: set[str] | None = None):
    acfg = load_global_audio_config()
    ep_dir = ROOT / "data" / "episodes" / ep_id
    sb_path = ep_dir / storyboard_name
    sb = json.loads(sb_path.read_text(encoding="utf-8"))

    prefix = ep_id.split("_")[0]  # e.g. ep10
    audio_dir = ep_dir / "audio"
    seg_dir = audio_dir / "segments"
    work_dir = audio_dir / "_phase_a_work"

    partial_mode = bool(rerecord_ids)
    prev_bnds_map = {}
    prev_qa_map = {}
    bnds_cache_path = seg_dir / "segments_boundaries.json"
    qa_report_path = audio_dir / acfg["qa_report_name"]

    if partial_mode:
        if bnds_cache_path.exists():
            prev_bnds_map = json.loads(bnds_cache_path.read_text(encoding="utf-8"))
        if qa_report_path.exists():
            prev_qa = json.loads(qa_report_path.read_text(encoding="utf-8"))
            prev_qa_map = {s["seg_id"]: s for s in (prev_qa.get("segments") or [])}
        if work_dir.exists():
            shutil.rmtree(work_dir)
    elif acfg["force_clean_cache"] and audio_dir.exists():
        for item in audio_dir.iterdir():
            shutil.rmtree(item) if item.is_dir() else item.unlink()

    audio_dir.mkdir(parents=True, exist_ok=True)
    seg_dir.mkdir(parents=True, exist_ok=True)
    work_dir.mkdir(parents=True, exist_ok=True)

    master_mp3 = audio_dir / f"{prefix}_master.mp3"
    timeline_json = audio_dir / f"{prefix}_timeline.json"
    sub_srt = audio_dir / f"{prefix}_v4.srt"
    fps = acfg["timeline_fps"]

    # ========== STEP 1: 按自然意群分句，合成所有独立切片 seg_001.mp3, seg_002.mp3... ==========
    scenes = sb["scenes"]
    all_segments = []
    seg_counter = 0

    for s_idx, sc in enumerate(scenes):
        sid = sc["id"]
        parts_cfg = sc.get("parts") or [
            {
                "part_id": sid,
                "tts_phrased": sc.get("tts_phrased") or sc["display_phrased"],
                "display_phrased": sc["display_phrased"],
                "rate": sc.get("rate", acfg["rate_base"]),
            }
        ]
        for p_idx, part in enumerate(parts_cfg):
            pid = part["part_id"]
            rate = resolve_rate(part, acfg)
            disp_phrased = part["display_phrased"]
            tts_phrased = part.get("tts_phrased") or apply_pronunciation_map(disp_phrased, acfg["pronunciation_map"])
            part_segs = split_part_into_segments(
                disp_phrased,
                tts_phrased,
                keep_single=bool(part.get("atomic_segment", False)),
            )
            for local_i, ps in enumerate(part_segs):
                seg_counter += 1
                seg_id = f"seg_{seg_counter:03d}"
                seg_mp3 = seg_dir / f"{seg_id}.mp3"
                all_segments.append({
                    "seg_id": seg_id,
                    "scene_idx": s_idx,
                    "scene_id": sid,
                    "part_idx": p_idx,
                    "part_id": pid,
                    "seg_in_part": local_i,
                    "part_seg_count": len(part_segs),
                    "rate": rate,
                    "pitch": acfg["pitch"],
                    "mp3_path": seg_mp3,
                    **ps,
                })

    log(f"[STEP 1/3] Synthesizing segments ({'partial: ' + ','.join(sorted(rerecord_ids)) if partial_mode else f'all {len(all_segments)}'}) -> {seg_dir}")
    for seg in all_segments:
        sid_key = seg["seg_id"]
        if partial_mode and (sid_key not in rerecord_ids) and seg["mp3_path"].exists():
            seg["boundaries"] = prev_bnds_map.get(sid_key, [])
            seg["effective_tts"] = prev_qa_map.get(sid_key, {}).get("effective_tts", seg["tts_text"])
            seg["effective_rate"] = prev_qa_map.get(sid_key, {}).get("effective_rate", seg["rate"])
            seg["reused"] = True
            continue
        seg["reused"] = False
        bnds = await synth_segment_chunks(
            [seg["tts_text"]],
            acfg["voice"],
            seg["rate"],
            seg["pitch"],
            seg["mp3_path"],
            work_dir,
            acfg["micro_break_ms"],
        )
        seg["boundaries"] = bnds
        seg["effective_tts"] = seg["tts_text"]
        seg["effective_rate"] = seg["rate"]

    # ========== STEP 2: 挂载本地 faster-whisper (small) 逐句听写体检 + 最多 3 轮自动自愈重录 ==========
    qa_entries = []
    passed_first = 0
    self_healed = 0
    flagged_review = 0
    whisper_device_used = "disabled"

    if use_whisper and acfg["sh_enabled"]:
        model, whisper_device_used = load_whisper_model(acfg)
        log(f"[STEP 2/3] Running faster-whisper ({acfg['whisper_model']}, {whisper_device_used}) QA across {len(all_segments)} segments...")

        for seg in all_segments:
            if seg.get("reused") and seg["seg_id"] in prev_qa_map:
                old_q = prev_qa_map[seg["seg_id"]]
                seg["qa_status"] = old_q.get("status", "PASS")
                if seg["qa_status"] == "SELF_HEALED":
                    self_healed += 1
                else:
                    passed_first += 1
                qa_entries.append(old_q)
                continue
            heard = transcribe_segment(model, seg["mp3_path"], acfg["whisper_language"])
            ev = evaluate_transcript(seg["tts_text"], heard, acfg)
            healing_history = []
            retries_used = 0
            best_score = ev["score"]
            best_ev = ev
            best_heard = heard
            best_bytes = seg["mp3_path"].read_bytes()
            best_bnds = seg["boundaries"]
            best_tts = seg["effective_tts"]
            best_rate = seg["effective_rate"]

            if ev["passed"]:
                passed_first += 1
                status = "PASS"
                log(f"  [PASS] {seg['seg_id']} ({seg['scene_id']}) py={ev['pinyin_sim']:.2f} tone={ev['tone_sim']:.2f} | {seg['display_text']}")
            else:
                log(
                    f"  [HEAL] {seg['seg_id']} ({seg['scene_id']}) py={ev['pinyin_sim']:.2f} tone={ev['tone_sim']:.2f} "
                    f"| exp='{ev['expected_norm']}' vs heard='{ev['heard_norm']}'"
                )
                for r_idx in range(1, acfg["max_retries"] + 1):
                    retries_used = r_idx
                    chunks, new_rate, actions = build_healing_plan(
                        seg["tts_text"], seg["rate"], best_ev["mismatches"], r_idx, acfg
                    )
                    cand_mp3 = work_dir / f"{seg['seg_id']}_try{r_idx}.mp3"
                    cand_bnds = await synth_segment_chunks(
                        chunks,
                        acfg["voice"],
                        new_rate,
                        seg["pitch"],
                        cand_mp3,
                        work_dir,
                        acfg["micro_break_ms"],
                    )
                    cand_heard = transcribe_segment(model, cand_mp3, acfg["whisper_language"])
                    cand_ev = evaluate_transcript(seg["tts_text"], cand_heard, acfg)
                    healing_history.append({
                        "retry": r_idx,
                        "actions": actions,
                        "chunks": chunks,
                        "rate": new_rate,
                        "heard": cand_heard,
                        "pinyin_sim": cand_ev["pinyin_sim"],
                        "tone_sim": cand_ev["tone_sim"],
                        "char_sim": cand_ev["char_sim"],
                        "passed": cand_ev["passed"],
                    })
                    if cand_ev["score"] >= best_score or cand_ev["passed"]:
                        best_score = cand_ev["score"]
                        best_ev = cand_ev
                        best_heard = cand_heard
                        best_bytes = cand_mp3.read_bytes()
                        best_bnds = cand_bnds
                        best_tts = " | ".join(chunks)
                        best_rate = new_rate
                    if cand_ev["passed"]:
                        break

                # 将最优切片写回 seg_XXX.mp3
                seg["mp3_path"].write_bytes(best_bytes)
                seg["boundaries"] = best_bnds
                seg["effective_tts"] = best_tts
                seg["effective_rate"] = best_rate

                if best_ev["passed"]:
                    self_healed += 1
                    status = "SELF_HEALED"
                    log(
                        f"    -> [HEALED in {retries_used} try] {seg['seg_id']} py={best_ev['pinyin_sim']:.2f} "
                        f"tone={best_ev['tone_sim']:.2f} | heard='{best_heard}'"
                    )
                else:
                    flagged_review += 1
                    status = "NEEDS_SCRIPT_REVIEW"
                    # 高亮告警：疑似原稿错别字或连续 3 轮仍未过检
                    print(
                        f"\033[1;33;41m[QA ALERT]\033[0m {seg['seg_id']} ({seg['scene_id']}/{seg['part_id']}) "
                        f"未过检 (py={best_ev['pinyin_sim']:.2f}, tone={best_ev['tone_sim']:.2f}, char={best_ev['char_sim']:.2f})\n"
                        f"  原稿文本: {seg['display_text']}\n"
                        f"  听写结果: {best_heard}\n"
                        f"  差异片段: {json.dumps(best_ev['mismatches'], ensure_ascii=False)}",
                        flush=True,
                    )

            seg["qa_status"] = status
            qa_entries.append({
                "seg_id": seg["seg_id"],
                "file": f"segments/{seg['mp3_path'].name}",
                "scene_id": seg["scene_id"],
                "part_id": seg["part_id"],
                "status": status,
                "expected_display": seg["display_text"],
                "expected_tts": seg["tts_text"],
                "effective_tts": seg["effective_tts"],
                "effective_rate": seg["effective_rate"],
                "whisper_heard": best_heard,
                "char_sim": best_ev["char_sim"],
                "pinyin_sim": best_ev["pinyin_sim"],
                "tone_sim": best_ev["tone_sim"],
                "retries_used": retries_used,
                "mismatches": best_ev["mismatches"],
                "healing_history": healing_history,
            })
    else:
        for seg in all_segments:
            seg["qa_status"] = "SKIPPED"

    # 写出详细自检报告 audio_qa_report.json
    qa_summary = {
        "episode_id": ep_id,
        "whisper_model": acfg["whisper_model"],
        "whisper_device": whisper_device_used,
        "total_segments": len(all_segments),
        "passed_first_try": passed_first,
        "self_healed": self_healed,
        "flagged_for_review": flagged_review,
        "pass_rate": round((passed_first + self_healed) / max(1, len(all_segments)), 4) if qa_entries else 1.0,
        "all_passed": (flagged_review == 0),
        "segments": qa_entries,
    }
    qa_report_path.write_text(json.dumps(qa_summary, ensure_ascii=False, indent=2), encoding="utf-8")
    bnds_cache_path.write_text(
        json.dumps({s["seg_id"]: s["boundaries"] for s in all_segments}, ensure_ascii=False),
        encoding="utf-8",
    )
    log(
        f"[QA SUMMARY] total={len(all_segments)} | pass_1st={passed_first} | healed={self_healed} | "
        f"alerts={flagged_review} -> {qa_report_path.name}"
    )

    # ========== STEP 3: 按场景拼接已验切片 -> EQ + 压缩 + aecho + -25dB 底噪 + -14 LUFS 母带锁定 ==========
    log("[STEP 3/3] Mastering verified segments with EQ + aecho + -25dB ambient + -14 LUFS loudnorm...")
    rows = []
    segs_by_scene_part = {}
    for seg in all_segments:
        segs_by_scene_part.setdefault((seg["scene_idx"], seg["part_idx"]), []).append(seg)

    for s_idx, sc in enumerate(scenes):
        sid = sc["id"]
        is_last = s_idx == len(scenes) - 1
        voice_lead_ms = int(sc.get("voice_lead_ms", 220 if s_idx else 120))
        tail_pause_ms = int(sc.get("tail_pause_ms", acfg["outro_tail_ambient_ms"] if is_last else 350))
        parts_cfg = sc.get("parts") or [
            {"part_id": sid, "rate": sc.get("rate", acfg["rate_base"])}
        ]

        slot_pieces = []
        all_disp, all_times, all_wb, all_cues, sfx_local, segs_meta_local = [], [], [], [], [], []
        cursor_local = 0

        for p_idx, part in enumerate(parts_cfg):
            rate = resolve_rate(part, acfg)
            default_pre = acfg["verdict_break_ms"] if rate == acfg["rate_verdict"] else 0
            part_pre = (voice_lead_ms if p_idx == 0 else 0) + int(part.get("pause_before_ms", default_pre))
            part_post = int(part.get("pause_after_ms", 0))
            p_segs = segs_by_scene_part[(s_idx, p_idx)]

            for k_idx, seg in enumerate(p_segs):
                pause_before = part_pre if k_idx == 0 else 130
                pause_after = part_post if (k_idx == len(p_segs) - 1) else 0

                lead_trim_ms = detect_lead_silence_ms(seg["mp3_path"])
                trim_wav = work_dir / f"{seg['seg_id']}_eq.wav"
                subprocess.run(
                    [
                        FFMPEG, "-y", "-v", "error", "-i", str(seg["mp3_path"]),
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

                p_disp, p_times = build_char_timeline_ms(
                    seg["display_text"],
                    seg["tts_text"],
                    float(vo_dur_ms),
                    lead_trim_ms,
                    speech_start,
                    seg["boundaries"],
                )
                all_disp.append(p_disp)
                all_times.extend(p_times)

                seg_c = 0
                s_cues = []
                for cue_txt in seg["display_cues"]:
                    cs = _spoken_chars(cue_txt)
                    pos = p_disp.find(cs, seg_c)
                    if pos < 0:
                        pos = min(len(p_times) - 1, seg_c)
                    s_cues.append({"text": cue_txt, "local_start_ms": int(round(p_times[pos])), "local_end_ms": 0})
                    seg_c = min(len(p_disp), pos + len(cs))
                for i, c in enumerate(s_cues):
                    c["local_end_ms"] = (
                        max(c["local_start_ms"] + 180, s_cues[i + 1]["local_start_ms"] - 30)
                        if i < len(s_cues) - 1
                        else max(c["local_start_ms"] + 280, speech_start + vo_dur_ms)
                    )
                all_cues.extend(s_cues)

                for b in seg["boundaries"]:
                    all_wb.append({
                        "text": b["text"],
                        "local_ms": int(round(max(0.0, float(b["offset_ms"]) - lead_trim_ms) + speech_start)),
                        "duration_ms": int(round(float(b["duration_ms"]))),
                    })

                pslot = work_dir / f"{seg['seg_id']}_slot.wav"
                full_ms = pause_before + vo_dur_ms + pause_after
                af = ([f"adelay={pause_before}|{pause_before}"] if pause_before > 0 else []) + [
                    f"apad=whole_dur={full_ms / 1000:.4f}",
                    f"atrim=0:{full_ms / 1000:.4f}",
                    "asetpts=PTS-STARTPTS",
                ]
                subprocess.run(
                    [FFMPEG, "-y", "-v", "error", "-i", str(trim_wav), "-af", ",".join(af), "-ar", "44100", "-ac", "2", str(pslot)],
                    check=True,
                )
                segs_meta_local.append({
                    "seg_id": seg["seg_id"],
                    "file": f"segments/{seg['mp3_path'].name}",
                    "text": seg["display_text"],
                    "rate": seg["effective_rate"],
                    "local_start_ms": speech_start,
                    "local_end_ms": speech_start + vo_dur_ms,
                    "pause_before_ms": pause_before,
                    "pause_after_ms": pause_after,
                    "qa_status": seg["qa_status"],
                })
                if k_idx == len(p_segs) - 1 and part.get("sfx_after"):
                    sfx_local.append({"id": part["sfx_after"], "local_ms": speech_start + vo_dur_ms, "pause_ms": pause_after})
                cursor_local += int(round(probe_duration_sec(pslot) * 1000.0))
                slot_pieces.append(pslot)

        slot_wav = work_dir / f"{sid}_slot.wav"
        final_ms = cursor_local + tail_pause_ms
        if len(slot_pieces) == 1:
            subprocess.run(
                [
                    FFMPEG, "-y", "-v", "error", "-i", str(slot_pieces[0]),
                    "-af", f"apad=whole_dur={final_ms / 1000:.4f},atrim=0:{final_ms / 1000:.4f},asetpts=PTS-STARTPTS",
                    "-ar", "44100", "-ac", "2", str(slot_wav),
                ],
                check=True,
            )
        else:
            in_a = [x for pw in slot_pieces for x in ("-i", str(pw))]
            cin = "".join(f"[{i}:a]" for i in range(len(slot_pieces)))
            subprocess.run(
                [
                    FFMPEG, "-y", "-v", "error", *in_a,
                    "-filter_complex",
                    f"{cin}concat=n={len(slot_pieces)}:v=0:a=1,apad=whole_dur={final_ms / 1000:.4f},atrim=0:{final_ms / 1000:.4f},asetpts=PTS-STARTPTS[out]",
                    "-map", "[out]", "-ar", "44100", "-ac", "2", str(slot_wav),
                ],
                check=True,
            )

        actual_ms = int(round(probe_duration_sec(slot_wav) * 1000.0))
        disp_full = "".join(all_disp)
        triggers_local = {}
        for tkey, kw in (sc.get("triggers") or {}).items():
            pos = disp_full.find(_spoken_chars(kw))
            if pos >= 0:
                l_ms = int(round(all_times[pos]))
                l_end = min(actual_ms, int(round(all_times[min(len(all_times) - 1, pos + len(_spoken_chars(kw)) - 1)] + 120)))
                triggers_local[tkey] = {
                    "keyword": kw,
                    "local_ms": l_ms,
                    "local_end_ms": l_end,
                    "local_frame_30fps": ms_to_frame(l_ms, fps),
                }
        rows.append({
            "id": sid,
            "code": sc.get("code", sid),
            "chapter": sc.get("chapter", ""),
            "title": sc.get("title", ""),
            "slot_wav": slot_wav,
            "duration_ms": actual_ms,
            "vo_end_local_ms": cursor_local,
            "tail_pause_ms": tail_pause_ms,
            "triggers_local": triggers_local,
            "sub_cues_local": all_cues,
            "word_boundaries_local": all_wb,
            "segments_local": segs_meta_local,
            "sfx_local": sfx_local,
        })

    cursor_ms, scenes_out, sfx_global, srt_lines, srt_i = 0, [], [], [], 1
    for r in rows:
        s0, s1 = cursor_ms, cursor_ms + r["duration_ms"]
        cursor_ms = s1
        for ev in r["sfx_local"]:
            gms = s0 + ev["local_ms"]
            sfx_global.append({
                "scene": r["id"],
                "id": ev["id"],
                "global_ms": gms,
                "global_frame_30fps": ms_to_frame(gms, fps),
                "pause_ms": ev["pause_ms"],
            })
        trigs = {
            k: {
                **v,
                "global_ms": s0 + v["local_ms"],
                "global_end_ms": s0 + v["local_end_ms"],
                "global_frame_30fps": ms_to_frame(s0 + v["local_ms"], fps),
                "global_end_frame_30fps": ms_to_frame(s0 + v["local_end_ms"], fps),
            }
            for k, v in r["triggers_local"].items()
        }
        cues = [
            {
                **c,
                "global_start_ms": s0 + c["local_start_ms"],
                "global_end_ms": s0 + c["local_end_ms"],
                "global_start_frame_30fps": ms_to_frame(s0 + c["local_start_ms"], fps),
                "global_end_frame_30fps": ms_to_frame(s0 + c["local_end_ms"], fps),
            }
            for c in r["sub_cues_local"]
        ]
        segs_out = [
            {
                **sg,
                "global_start_ms": s0 + sg["local_start_ms"],
                "global_end_ms": s0 + sg["local_end_ms"],
                "start_frame_30fps": ms_to_frame(s0 + sg["local_start_ms"], fps),
                "end_frame_30fps": ms_to_frame(s0 + sg["local_end_ms"], fps),
            }
            for sg in r["segments_local"]
        ]
        for c in cues:
            srt_lines += [str(srt_i), f"{fmt_srt(c['global_start_ms'])} --> {fmt_srt(c['global_end_ms'])}", c["text"], ""]
            srt_i += 1
        scenes_out.append({
            "id": r["id"],
            "code": r["code"],
            "chapter": r["chapter"],
            "title": r["title"],
            "start_ms": s0,
            "end_ms": s1,
            "duration_ms": r["duration_ms"],
            "start_frame_30fps": ms_to_frame(s0, fps),
            "end_frame_30fps": ms_to_frame(s1, fps),
            "duration_frames_30fps": ms_to_frame(r["duration_ms"], fps),
            "vo_end_local_ms": r["vo_end_local_ms"],
            "tail_pause_ms": r["tail_pause_ms"],
            "segments": segs_out,
            "triggers": trigs,
            "sub_cues": cues,
            "word_boundaries": [
                {**b, "global_ms": s0 + b["local_ms"], "global_frame_30fps": ms_to_frame(s0 + b["local_ms"], fps)}
                for b in r["word_boundaries_local"]
            ],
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
        elif ev_id == "dossier_archive_switch":
            # Restrained archive-folder close thump + radar lock pulse at +600ms inside the 1.4s buffer (-16dB, 0.55s)
            sfx_delay = delay_ms + acfg["next_file_sfx_offset_ms"]
            expr = (
                "0.36*sin(2*PI*(88-36*t)*t)*exp(-14*t)"
                "+0.28*sin(2*PI*740*max(0,t-0.14))*exp(-11*max(0,t-0.14))*gt(t,0.14)"
                "+0.18*sin(2*PI*1110*max(0,t-0.14))*exp(-13*max(0,t-0.14))*gt(t,0.14)"
            )
            sfx_chains.append(
                f"aevalsrc='{expr}':s=44100:d=0.55,"
                f"aformat=channel_layouts=stereo,lowpass=f=2400,"
                f"afade=t=out:st=0.40:d=0.15,volume={acfg['next_file_sfx_db']}dB,"
                f"adelay={sfx_delay}|{sfx_delay},apad=whole_dur={total_sec:.4f}[sfx{idx}];"
            )
            mix_inputs.append(f"[sfx{idx}]")

    # Pass 1: Mix vocals + ambient + SFX -> lossless pre-master WAV
    pre_master_wav = work_dir / "pre_master.wav"
    filt_pre = (
        f"{cin}concat=n={len(rows)}:v=0:a=1[vocals];"
        f"aevalsrc='(0.55*sin(2*PI*48*t)+0.28*sin(2*PI*72*t+0.6)+0.17*sin(2*PI*96*t+1.3))"
        f"*(0.78+0.22*sin(2*PI*0.09*t))':s=44100:d={total_sec:.4f},aformat=channel_layouts=stereo,"
        f"lowpass=f=150,afade=t=in:st=0:d=0.5,afade=t=out:st={fade_st:.3f}:d=0.55,volume={acfg['ambient_bed_db']}dB[amb];"
        + "".join(sfx_chains)
        + f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:normalize={acfg['amix_normalize']},"
        + f"{acfg['limiter']}[aout]"
    )
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", *in_a,
            "-filter_complex", filt_pre, "-map", "[aout]", "-t", f"{total_sec:.4f}",
            "-ar", "44100", "-ac", "2", str(pre_master_wav),
        ],
        check=True,
    )

    # Pass 2: Two-pass EBU R128 loudnorm targeting exact -14.0 LUFS / -1.0 dBTP!
    r_m = subprocess.run(
        [
            FFMPEG, "-i", str(pre_master_wav),
            "-af", f"{acfg['loudnorm']}:print_format=json",
            "-f", "null", "-",
        ],
        capture_output=True, text=True,
    )
    ln_filter = acfg["loudnorm"]
    m_json = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r_m.stderr, re.DOTALL)
    if m_json:
        try:
            st = json.loads(m_json.group(0))
            ln_filter = (
                f"{acfg['loudnorm']}:linear=true"
                f":measured_I={st['input_i']}:measured_TP={st['input_tp']}"
                f":measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}"
                f":offset={st['target_offset']}"
            )
        except Exception:
            pass

    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", "-i", str(pre_master_wav),
            "-af", ln_filter, "-t", f"{total_sec:.4f}",
            "-ar", "44100", "-ac", "2", "-c:a", "libmp3lame", "-b:a", acfg["output_bitrate"],
            str(master_mp3),
        ],
        check=True,
    )
    shutil.rmtree(work_dir, ignore_errors=True)
    if not acfg["keep_segment_files"]:
        shutil.rmtree(seg_dir, ignore_errors=True)

    # Automated decode & loudness QA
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
        "schema_version": "global_phase_a_v2_self_healing",
        "episode_id": ep_id,
        "phase_a_status": "READY_FOR_USER_AUDIO_APPROVAL",
        "phase_b_locked_until_approved": True,
        "fps": fps,
        "total_frames_30fps": ms_to_frame(cursor_ms, fps),
        "master_audio": f"audio/{master_mp3.name}",
        "qa_report": f"audio/{qa_report_path.name}",
        "segments_dir": "audio/segments",
        "subtitle_srt": f"audio/{sub_srt.name}",
        "voice": {
            "name": acfg["voice"],
            "pitch": acfg["pitch"],
            "rate_base": acfg["rate_base"],
            "rate_urgent": acfg["rate_urgent"],
            "rate_verdict": acfg["rate_verdict"],
        },
        "self_healing_qa": {
            "whisper_model": acfg["whisper_model"],
            "whisper_device": whisper_device_used,
            "total_segments": len(all_segments),
            "passed_first_try": passed_first,
            "self_healed": self_healed,
            "flagged_for_review": flagged_review,
            "pass_rate": qa_summary["pass_rate"],
        },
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
    log(
        f"[PHASE A DONE] {master_mp3.name} ({actual_mp3_ms / 1000:.2f}s | {ms_to_frame(cursor_ms, fps)} frames@30fps | "
        f"{int_lufs} | TP {tp_db} | mean {mean_db}) | QA={passed_first}+{self_healed}/{len(all_segments)}"
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="《经纬卷宗 · 时空多米诺》Phase A 自愈音轨与时间轴生成流水线")
    ap.add_argument("--ep", required=True, help="Episode folder name under data/episodes/, e.g. ep10_centralia")
    ap.add_argument("--storyboard", default="storyboard_v4.json")
    ap.add_argument("--rerecord", default="", help="Comma-separated segment IDs to surgically re-record (e.g. seg_024,seg_025,seg_026), or 'none' to only remaster existing verified segments")
    ap.add_argument("--no-whisper", action="store_true", help="Skip faster-whisper reverse-ASR QA (debug only)")
    args = ap.parse_args()
    if args.rerecord.strip().lower() == "none":
        rr_set = {"__NONE__"}
    else:
        rr_set = {s.strip() for s in args.rerecord.split(",") if s.strip()} or None
    asyncio.run(run_phase_a(args.ep, args.storyboard, use_whisper=(not args.no_whisper), rerecord_ids=rr_set))
