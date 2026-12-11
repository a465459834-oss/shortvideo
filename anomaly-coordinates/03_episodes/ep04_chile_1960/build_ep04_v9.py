#!/usr/bin/env python3
"""
03_episodes/ep04_chile_1960/build_ep04_v9.py
《经纬卷宗 // 时空多米诺 04》1960 智利大地震：跨洋 1.7 万公里的 22 小时海啸多米诺
V9 纸媒测绘档案美学（300g 暖米白棉浆纸 #F3EFE6 + 测绘墨绿蓝 #1B4965 + 档案朱砂红 #C81E1E）
协同 Orchestrator：
  - --stage audio  : 合成统一响度旁白 WAV + 生成 timeline.json + subtitles_v9.srt/.ass + 实录混音 + 海报封面
  - --stage qa     : 启动本地 HTTP 服务 + Playwright GPU Direct3D11 截取阶段 A 9 帧验收拼图（先过审后录屏）
  - --stage render : 60fps window.seekTo(ms) 逐帧无损截取（10_hyperframes，?clean=1）
  - --stage master : 锁定抖音高画质标准（1080x1920, 60fps, libx264, CRF 20, 10M/20M, yuv420p, AAC 192k, attached_pic）+ 剪映多轨草稿
"""

from __future__ import annotations

import argparse
import asyncio
import functools
import http.server
import json
import math
import os
import re
import shutil
import socketserver
import subprocess
import threading
import time
import wave
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
from playwright.sync_api import sync_playwright

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
EP_CODE_DIR = Path(__file__).resolve().parent
EP_DATA_DIR = PROJECT_ROOT / "data" / "episodes" / "ep04_chile_1960"
EP_ASSETS = EP_DATA_DIR / "assets"
REAL_AUDIO_DIR = PROJECT_ROOT / "assets" / "audio" / "v9_real"
BUILD_DIR = EP_CODE_DIR / "_v9_build"
QA_DIR = EP_CODE_DIR / "_qa_stage_a"
OUTPUT_DIR = PROJECT_ROOT / "output"

W, H, EXPORT_FPS = 1080, 1920, 60
TARGET_CRF = 20
TARGET_MAXRATE = "10M"
TARGET_BUFSIZE = "20M"
SR = 44100


def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def load_font(size: int, style: str = "bold") -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    table = {
        "bold": [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc"],
        "serif_zh": [r"C:\Windows\Fonts\simsun.ttc", r"C:\Windows\Fonts\msyhbd.ttc"],
        "serif": [r"C:\Windows\Fonts\georgiaz.ttf", r"C:\Windows\Fonts\georgiab.ttf", r"C:\Windows\Fonts\timesbd.ttf"],
        "mono": [r"C:\Windows\Fonts\consolab.ttf", r"C:\Windows\Fonts\courbd.ttf"],
    }
    for c in table.get(style, table["bold"]):
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def decode_audio(path: Path, ffmpeg_exe: str, start_sec: float = 0.0, dur_sec: float | None = None) -> np.ndarray:
    cmd = [ffmpeg_exe, "-y"]
    if start_sec > 0:
        cmd.extend(["-ss", f"{start_sec:.3f}"])
    cmd.extend(["-i", str(path)])
    if dur_sec is not None:
        cmd.extend(["-t", f"{dur_sec:.3f}"])
    cmd.extend(["-ac", "2", "-ar", str(SR), "-f", "s16le", "-"])
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return (np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32767.0).reshape(-1, 2)


async def _tts(text: str, rate: str, pitch: str, out: Path) -> None:
    import edge_tts

    await edge_tts.Communicate(text.replace("|", ""), voice="zh-CN-YunjianNeural", rate=rate, pitch=pitch).save(str(out))


def build_voices_and_timeline(sb: Dict[str, Any], ffmpeg_exe: str) -> Dict[str, Any]:
    raw_dir = BUILD_DIR / "audio_raw"
    norm_dir = BUILD_DIR / "audio_norm"
    raw_dir.mkdir(parents=True, exist_ok=True)
    norm_dir.mkdir(parents=True, exist_ok=True)

    cur_sec = 0.0
    timeline_shots: List[Dict[str, Any]] = []
    print("[TTS-EP04-V9] 正在合成 6 镜统一音色与响度解说...", flush=True)

    for idx, sh in enumerate(sb["shots"], 1):
        sid = sh["shot_id"]
        mp3 = raw_dir / f"{idx:02d}_{sid}.mp3"
        if not mp3.exists():
            asyncio.run(_tts(sh["narration"], "+21%", "-3Hz", mp3))

        wav = norm_dir / f"{idx:02d}_{sid}.wav"
        clip = decode_audio(mp3, ffmpeg_exe)
        rms = float(np.sqrt(np.mean(clip ** 2)))
        if rms > 1e-5:
            clip = clip * (0.145 / rms)
        n_fi = min(len(clip) // 4, int(0.015 * SR))
        n_fo = min(len(clip) // 4, int(0.020 * SR))
        if n_fi > 1:
            clip[:n_fi] *= (0.5 * (1.0 - np.cos(math.pi * np.linspace(0.0, 1.0, n_fi, dtype=np.float32))))[:, None]
        if n_fo > 1:
            clip[-n_fo:] *= (0.5 * (1.0 + np.cos(math.pi * np.linspace(0.0, 1.0, n_fo, dtype=np.float32))))[:, None]
        pcm = (np.clip(clip, -0.95, 0.95) * 32767.0).astype(np.int16)
        with wave.open(str(wav), "wb") as wf:
            wf.setnchannels(2)
            wf.setsampwidth(2)
            wf.setframerate(SR)
            wf.writeframes(pcm.ravel().tobytes())

        sp_sec = len(clip) / float(SR)
        pre = float(sh["pre_sec"])
        post = float(sh["post_sec"])
        dur = pre + sp_sec + post
        item = {
            "idx": idx,
            "shot_id": sid,
            "skills": sh["skills"],
            "step_cards": sh.get("step_cards", []),
            "is_twist_start": bool(sh.get("is_twist_start", False)),
            "narration": sh["narration"],
            "start_sec": round(cur_sec, 4),
            "speech_start_sec": round(cur_sec + pre, 4),
            "speech_end_sec": round(cur_sec + pre + sp_sec, 4),
            "end_sec": round(cur_sec + dur, 4),
            "duration_sec": round(dur, 4),
            "speech_sec": round(sp_sec, 4),
            "start_ms": int(round(cur_sec * 1000)),
            "speech_start_ms": int(round((cur_sec + pre) * 1000)),
            "speech_end_ms": int(round((cur_sec + pre + sp_sec) * 1000)),
            "end_ms": int(round((cur_sec + dur) * 1000)),
            "duration_ms": int(round(dur * 1000)),
            "wav_rel": wav.relative_to(EP_CODE_DIR).as_posix(),
        }
        timeline_shots.append(item)
        cur_sec += dur
        print(f"  -> {idx:02d} {sid:26s} | {item['start_sec']:6.2f}s–{item['end_sec']:6.2f}s ({dur:.2f}s)", flush=True)

    tl = {
        "episode_id": sb["episode_id"],
        "series": sb["series"],
        "title": sb["title"],
        "fps": EXPORT_FPS,
        "total_sec": round(cur_sec, 4),
        "total_ms": int(round(cur_sec * 1000)),
        "assets": sb["assets"],
        "shots": timeline_shots,
    }
    tl_path = EP_CODE_DIR / "timeline.json"
    tl_path.write_text(json.dumps(tl, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[TIMELINE] 总时长 {cur_sec:.2f}s ({tl['total_ms']} ms) -> {tl_path}", flush=True)
    return tl


def apply_peaking_eq(x: np.ndarray, f0: float = 2700.0, q: float = 1.4, gain_db: float = -5.5) -> np.ndarray:
    a = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * f0 / SR
    alpha = math.sin(w0) / (2.0 * q)
    cw = math.cos(w0)
    b0, b1, b2 = 1 + alpha * a, -2 * cw, 1 - alpha * a
    a0, a1, a2 = 1 + alpha / a, -2 * cw, 1 - alpha / a
    b0, b1, b2, a1, a2 = b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0
    n = len(x)
    nfft = 1 << (n - 1).bit_length()
    freqs = np.fft.rfftfreq(nfft, d=1.0 / SR)
    z1 = np.exp(-1j * 2.0 * math.pi * freqs / SR)
    H_f = np.abs((b0 + b1 * z1 + b2 * z1 * z1) / (1.0 + a1 * z1 + a2 * z1 * z1))
    out = np.zeros_like(x)
    for ch in range(2):
        out[:, ch] = np.fft.irfft(np.fft.rfft(x[:, ch], n=nfft) * H_f, n=nfft)[:n]
    return out


def synth_typewriter_clack(dur_sec: float = 0.24) -> np.ndarray:
    """纯净谐波合成机械打字机铅字敲击 + 铜铃微鸣（严格 0 白噪声）。"""
    n = int(dur_sec * SR)
    t = np.linspace(0.0, dur_sec, n, dtype=np.float32)
    click = np.sin(2.0 * math.pi * 320.0 * t) * np.exp(-t * 95.0) * 0.55
    latch = (
        np.sin(2.0 * math.pi * 1480.0 * t) * np.exp(-t * 32.0) * 0.42
        + np.sin(2.0 * math.pi * 2960.0 * t) * np.exp(-t * 48.0) * 0.26
        + np.sin(2.0 * math.pi * 4440.0 * t) * np.exp(-t * 65.0) * 0.14
    )
    sig = click + latch
    sig *= np.minimum(1.0, t / 0.003)
    return np.stack([sig, sig * 0.96], axis=1).astype(np.float32)


def synth_sub_rupture(f_hi: float = 52.0, f_lo: float = 22.0, dur_sec: float = 1.15) -> np.ndarray:
    """纯净谐波低频板块/巨浪压迫坠落（无白噪声）。"""
    n = int(dur_sec * SR)
    t = np.linspace(0.0, dur_sec, n, dtype=np.float32)
    freq = f_lo + (f_hi - f_lo) * np.exp(-t * 3.8)
    phase = 2.0 * math.pi * np.cumsum(freq) / SR
    env = np.minimum(1.0, t / 0.015) * np.exp(-t * 2.6)
    sig = (np.sin(phase) * 0.78 + np.sin(phase * 2.0) * 0.22) * env
    return np.stack([sig, sig], axis=1).astype(np.float32)


def build_ep04_soundtrack(tl: Dict[str, Any], ffmpeg_exe: str, out_wav: Path) -> Path:
    total_sec = float(tl["total_sec"])
    n = int(math.ceil(total_sec * SR))
    mix = np.zeros((n, 2), dtype=np.float32)
    shots = tl["shots"]

    # 1) 只切片 bgm_ghost_dance.mp3 活跃核心段（14s–50s）+ 2.5s 平滑 RMS 电平均衡 + 4.0s 等功率交叉淡化
    src_bgm = decode_audio(REAL_AUDIO_DIR / "bgm_ghost_dance.mp3", ffmpeg_exe, start_sec=14.0, dur_sec=36.0)
    mono_b = src_bgm.mean(axis=1)
    win = int(2.5 * SR)
    pad_w = win // 2
    padded_sq = np.pad(mono_b ** 2, (pad_w, win - 1 - pad_w), mode="edge")
    env = np.sqrt(np.convolve(padded_sq, np.ones(win, dtype=np.float32) / win, mode="valid"))[: len(src_bgm)]
    g = np.clip((0.062 / (env + 0.005)) ** 0.92, 0.48, 3.80).astype(np.float32)
    k_sm = int(1.5 * SR)
    pad_g = k_sm // 2
    g = np.convolve(np.pad(g, (pad_g, k_sm - 1 - pad_g), mode="edge"), np.ones(k_sm, dtype=np.float32) / k_sm, mode="valid")[: len(src_bgm)]
    src_bgm = src_bgm * g[:, None]

    xf = int(4.0 * SR)
    bgm = np.zeros((n, 2), dtype=np.float32)
    t_xf = np.linspace(0.0, 0.5 * math.pi, xf, dtype=np.float32)[:, None]
    win_in, win_out = np.sin(t_xf), np.cos(t_xf)
    pos = 0
    while pos < n:
        seg = src_bgm.copy()
        if pos > 0:
            seg[:xf] *= win_in
        if pos + len(seg) < n:
            seg[-xf:] *= win_out
        end = min(n, pos + len(seg))
        bgm[pos:end] += seg[: end - pos]
        pos += len(src_bgm) - xf
    mix += apply_peaking_eq(bgm, 2700.0, 1.4, -5.5) * 0.85

    def add_arr(clip: np.ndarray, at_sec: float, gain: float) -> None:
        pk = float(np.max(np.abs(clip)))
        if pk > 1e-4:
            clip = clip / pk
        i0 = int(at_sec * SR)
        i1 = min(n, i0 + len(clip))
        if i1 > i0 >= 0:
            mix[i0:i1] += clip[: i1 - i0] * gain

    def place(fname: str, at_sec: float, gain: float, ss: float = 0.0, sd: float = 1.4, fi: float = 0.01, fo: float = 0.16) -> None:
        p = REAL_AUDIO_DIR / fname
        if not p.exists():
            return
        clip = decode_audio(p, ffmpeg_exe, ss, sd)
        nfi, nfo = min(len(clip) // 3, int(fi * SR)), min(len(clip) // 2, int(fo * SR))
        if nfi > 1:
            clip[:nfi] *= np.linspace(0, 1, nfi)[:, None]
        if nfo > 1:
            clip[-nfo:] *= np.linspace(1, 0, nfo)[:, None]
        add_arr(clip, at_sec, gain)

    # S01 翻页开卷 + 快门锁定
    place("sfx_page_turn.ogg", 0.08, 0.34, 0.0, 1.2, 0.01, 0.18)
    place("sfx_shutter.ogg", shots[0]["start_sec"] + shots[0]["duration_sec"] * 0.42, 0.32, 0.0, 0.6, 0.005, 0.12)

    # 6 枚 STEP 打字机铅字骨牌卡点
    tw_clip = synth_typewriter_clack()
    for sh in shots:
        for sc in sh.get("step_cards", []):
            at = sh["start_sec"] + sh["duration_sec"] * float(sc["u"])
            add_arr(tw_clip, at, 0.30)

    # S02 STEP 02 板块断裂低频重音 & S03 STEP 04 海啸撞击陆架低频
    add_arr(synth_sub_rupture(54.0, 22.0, 1.25), shots[1]["start_sec"] + shots[1]["duration_sec"] * 0.50, 0.34)
    place("sfx_bass_drum.ogg", shots[1]["start_sec"] + shots[1]["duration_sec"] * 0.50, 0.34, 0.0, 1.4, 0.005, 0.40)
    add_arr(synth_sub_rupture(46.0, 20.0, 1.30), shots[2]["start_sec"] + shots[2]["duration_sec"] * 0.56, 0.32)

    # S04 号外飞入快门三连击
    for frac in (0.06, 0.36, 0.64):
        place("sfx_shutter.ogg", shots[3]["start_sec"] + shots[3]["duration_sec"] * frac, 0.30, 0.0, 0.55, 0.004, 0.10)

    # S05 现代预警网反转前呼吸停顿（250ms 余弦淡出 → 0.30s 干净静音 → 350ms 余弦淡入）
    twist = next(s for s in shots if s.get("is_twist_start"))
    sil_end = twist["start_sec"] + 0.02
    sil_start = max(0.0, sil_end - 0.30)
    fo_start = max(0.0, sil_start - 0.25)
    fi_end = min(total_sec, sil_end + 0.35)
    k0, k1, k2, k3 = int(fo_start * SR), int(sil_start * SR), int(sil_end * SR), int(fi_end * SR)
    if k1 > k0:
        mix[k0:k1] *= np.cos(np.linspace(0.0, 0.5 * math.pi, k1 - k0, dtype=np.float32))[:, None]
    if k2 > k1:
        mix[k1:k2] = 0.0
    if k3 > k2:
        mix[k2:k3] *= np.sin(np.linspace(0.0, 0.5 * math.pi, k3 - k2, dtype=np.float32))[:, None]
    place("sfx_bass_drum.ogg", sil_end + 0.02, 0.34, 0.0, 1.5, 0.005, 0.45)

    # S06 合卷 + 【已归档 · FILE 004】黄铜钢印铁砧砸落重音
    s6 = shots[5]
    place("sfx_page_turn.ogg", s6["start_sec"] + 0.15, 0.30, 0.0, 1.0, 0.01, 0.16)
    stamp_sec = s6["start_sec"] + s6["duration_sec"] * 0.58
    place("sfx_bass_drum.ogg", stamp_sec, 0.40, 0.0, 1.5, 0.004, 0.48)
    add_arr(synth_sub_rupture(64.0, 24.0, 0.90), stamp_sec, 0.34)

    # 反抽吸闪避：稳态 0.54，仅 >= 0.55s 空档回升至 0.86，400ms 平滑核 + 片尾 1.5s 余弦淡出
    duck = np.full(n, 0.54, dtype=np.float32)
    for i in range(len(shots) - 1):
        gap_s = shots[i + 1]["speech_start_sec"] - shots[i]["speech_end_sec"]
        if gap_s >= 0.55:
            g0 = max(0, int((shots[i]["speech_end_sec"] + 0.04) * SR))
            g1 = min(n, int((shots[i + 1]["speech_start_sec"] - 0.14) * SR))
            if g1 > g0:
                duck[g0:g1] = 0.86
    k_dk = int(0.40 * SR)
    pad_d = k_dk // 2
    duck_s = np.convolve(np.pad(duck, (pad_d, k_dk - 1 - pad_d), mode="edge"), np.ones(k_dk, dtype=np.float32) / k_dk, mode="valid")[:n]
    tail = int(1.5 * SR)
    if tail < n:
        duck_s[-tail:] *= 0.5 * (1.0 + np.cos(math.pi * np.linspace(0.0, 1.0, tail, dtype=np.float32)))
    mix *= duck_s[:, None]

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(mix, -0.95, 0.95) * 32767.0).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.ravel().tobytes())
    print(f"[AUDIO-EP04-V9] 配乐混音完成（呼吸黑洞 {sil_start:.2f}s–{sil_end:.2f}s）-> {out_wav}", flush=True)
    return out_wav


def fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    return f"{ms // 3_600_000:02d}:{(ms % 3_600_000) // 60_000:02d}:{(ms % 60_000) // 1000:02d},{ms % 1000:03d}"


def fmt_ass(sec: float) -> str:
    cs = max(0, int(round(sec * 100)))
    return f"{cs // 360_000}:{(cs % 360_000) // 6000:02d}:{(cs % 6000) // 100:02d}.{cs % 100:02d}"


def build_subtitles(tl: Dict[str, Any], srt_path: Path, ass_path: Path) -> None:
    srt_b, ass_e, qi = [], [], 1
    for sh in tl["shots"]:
        segs = [re.sub(r"[。！？!?，,：:；;——……、]+$", "", s.strip()).strip() for s in sh["narration"].split("|") if s.strip()]
        tot = sum(len(x) for x in segs) or 1
        cur, span = sh["speech_start_sec"], sh["speech_sec"]
        for i, ln in enumerate(segs):
            end_t = sh["speech_end_sec"] if i == len(segs) - 1 else min(sh["speech_end_sec"], cur + span * (len(ln) / tot))
            srt_b.append(f"{qi}\n{fmt_srt(cur)} --> {fmt_srt(end_t)}\n{ln}\n")
            ass_e.append(f"Dialogue: 0,{fmt_ass(cur)},{fmt_ass(end_t)},SurveySub,,0,0,0,,{ln}")
            qi += 1
            cur = end_t
    srt_path.parent.mkdir(parents=True, exist_ok=True)
    srt_path.write_text("\n".join(srt_b), encoding="utf-8")
    # ASS：V9 棉浆纸浅底高对比度炭黑墨字 + 暖棉白柔和描边，strictly anchored bottom: 24.5% (MarginV=470)
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: SurveySub,Microsoft YaHei,46,&H0028221A,&H000000FF,&H00E6EFF3,&H661A1612,1,0,0,0,100,100,1.5,0,1,3.2,1.2,2,72,72,470,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass_path.write_text(header + "\n".join(ass_e) + "\n", encoding="utf-8")
    print(f"[SUB-EP04-V9] 零断字字幕完成 ({qi - 1} 行): {srt_path}", flush=True)


def generate_v9_cover(cover_path: Path) -> Path:
    """生成 V9 博物馆级 9:16 棉浆纸档案海报封面（无损内嵌 MP4 attached_pic）。"""
    rng = np.random.default_rng(19600522)
    base = np.zeros((H, W, 3), dtype=np.float32)
    base[:, :, 0], base[:, :, 1], base[:, :, 2] = 243, 239, 230
    noise = rng.normal(0, 4.2, (H, W, 1)).astype(np.float32)
    arr = np.clip(base + noise, 0, 255).astype(np.uint8)
    canvas = Image.fromarray(arr, mode="RGB").convert("RGBA")
    d = ImageDraw.Draw(canvas)

    # 胡桃木档案外框 + 测绘网格细线
    d.rectangle([0, 0, W - 1, H - 1], outline=(43, 33, 26, 255), width=26)
    d.rectangle([38, 38, W - 39, H - 39], outline=(27, 73, 101, 140), width=3)
    for gx in range(90, W - 60, 120):
        d.line([(gx, 60), (gx, H - 60)], fill=(27, 73, 101, 24), width=1)
    for gy in range(90, H - 60, 120):
        d.line([(60, gy), (W - 60, gy)], fill=(27, 73, 101, 24), width=1)

    # 顶部档案编号与眉标
    f_mono = load_font(24, "mono")
    f_big = load_font(86, "bold")
    f_sub = load_font(44, "bold")
    f_tag = load_font(28, "bold")
    d.rectangle([86, 150, 482, 198], fill=(200, 30, 30, 245))
    d.text((104, 158), "FILE 004 // 1960 CHILE 9.5", fill=(252, 248, 240, 255), font=f_mono)
    d.text((86, 224), "跨洋 22 小时", fill=(26, 34, 40, 255), font=f_big)
    d.text((86, 326), "死亡倒计时", fill=(200, 30, 30, 255), font=f_big)
    d.line([(86, 444), (W - 86, 444)], fill=(27, 73, 101, 200), width=4)
    d.text((86, 466), "太平洋底一声闷响，抹平 1.7 万公里外渔村", fill=(27, 73, 101, 255), font=load_font(34, "bold"))

    # 中部主档案写真与跨洋海啸等时图叠印卡
    photo = Image.open(EP_ASSETS / "04_hilo_aftermath_1960.jpg").convert("RGB")
    photo = ImageEnhance.Contrast(photo).enhance(1.22)
    pw, ph = 900, 620
    pr = photo.resize((pw, ph), Image.Resampling.LANCZOS).convert("RGBA")
    # 牛皮纸托底与阴影
    d.rectangle([104, 566, 104 + pw, 566 + ph], fill=(32, 24, 18, 90))
    d.rectangle([82, 544, 98 + pw, 560 + ph], fill=(212, 186, 148, 255), outline=(43, 33, 26, 220), width=3)
    canvas.paste(pr, (90, 552))

    # 右下角圆章叠放 NOAA 跨洋等时图缩略卡
    noaa = Image.open(EP_ASSETS / "03_travel_time_noaa_1960.jpg").convert("RGB").resize((330, 306), Image.Resampling.LANCZOS)
    d.rectangle([668, 956, 1014, 1278], fill=(243, 239, 230, 255), outline=(200, 30, 30, 240), width=5)
    canvas.paste(noaa, (676, 964))
    d.line([(130, 1130), (676, 1045)], fill=(200, 30, 30, 235), width=6)
    d.ellipse([116, 1116, 144, 1144], fill=(200, 30, 30, 255), outline=(255, 255, 255, 255), width=3)

    # 下方核心数据标尺
    d.line([(86, 1320), (W - 86, 1320)], fill=(27, 73, 101, 180), width=3)
    stats = [("9.5 Mw", "震级极限"), ("17,000 km", "跨洋传导"), ("748 km/h", "深海波速"), ("22 HOURS", "死亡倒计时")]
    for si, (sv, sl) in enumerate(stats):
        sx = 86 + si * 232
        d.text((sx, 1344), sv, fill=(200, 30, 30, 255) if si in (0, 3) else (27, 73, 101, 255), font=load_font(38, "bold"))
        d.text((sx, 1396), sl, fill=(68, 76, 82, 255), font=load_font(24, "bold"))

    # 朱砂方印「经纬/卷宗」
    bx0, by0 = W - 210, H - 360
    d.rounded_rectangle([bx0, by0, bx0 + 112, by0 + 112], radius=8, fill=(200, 30, 30, 242), outline=(145, 18, 18, 255), width=4)
    f_seal = load_font(38, "serif_zh")
    d.text((bx0 + 14, by0 + 10), "经纬", fill=(252, 246, 238, 255), font=f_seal)
    d.text((bx0 + 14, by0 + 56), "卷宗", fill=(252, 246, 238, 255), font=f_seal)

    d.text((86, H - 110), "JINGWEI SURVEY BUREAU // ARCHIVAL SURVEY SERIES V9", fill=(27, 73, 101, 180), font=f_mono)
    cover_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").save(cover_path, quality=95)
    print(f"[COVER-EP04-V9] 海报封面已生成 -> {cover_path}", flush=True)
    return cover_path


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        return


def start_local_server(root: Path) -> Tuple[socketserver.TCPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(root))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


def launch_gpu_browser(p):
    try:
        return p.chromium.launch(
            headless=True,
            channel="chromium",
            args=["--use-gl=angle", "--use-angle=d3d11", "--enable-webgl", "--ignore-gpu-blocklist"],
        )
    except Exception:
        return p.chromium.launch(headless=True, args=["--enable-webgl", "--ignore-gpu-blocklist"])


def stage_qa(tl: Dict[str, Any]) -> Path:
    QA_DIR.mkdir(parents=True, exist_ok=True)
    shots = tl["shots"]
    # 9 个核心检验时间点覆盖全部 6 镜与 STEP 01-06
    stamps = [
        ("01_S01_hook", shots[0]["start_ms"] + 1600),
        ("02_S01_3d_basin", shots[0]["start_ms"] + int(shots[0]["duration_ms"] * 0.68)),
        ("03_S02_step01_sub", shots[1]["start_ms"] + int(shots[1]["duration_ms"] * 0.25)),
        ("04_S02_step02_uplift", shots[1]["start_ms"] + int(shots[1]["duration_ms"] * 0.72)),
        ("05_S03_step03_deep", shots[2]["start_ms"] + int(shots[2]["duration_ms"] * 0.26)),
        ("06_S03_step04_shoal", shots[2]["start_ms"] + int(shots[2]["duration_ms"] * 0.78)),
        ("07_S04_clippings_step05", shots[3]["start_ms"] + int(shots[3]["duration_ms"] * 0.68)),
        ("08_S05_ptws_step06", shots[4]["start_ms"] + int(shots[4]["duration_ms"] * 0.55)),
        ("09_S06_stamped_seal", shots[5]["start_ms"] + int(shots[5]["duration_ms"] * 0.78)),
    ]
    httpd, port = start_local_server(PROJECT_ROOT)
    rel_html = (EP_CODE_DIR / "index.html").relative_to(PROJECT_ROOT).as_posix()
    url = f"http://127.0.0.1:{port}/{rel_html}?clean=1"
    tiles: List[Image.Image] = []
    try:
        with sync_playwright() as p:
            browser = launch_gpu_browser(p)
            ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
            page = ctx.new_page()
            page.on("pageerror", lambda err: print("[PAGEERROR]", err, flush=True))
            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_function("() => window.__EP04_READY__ === true", timeout=30000)
            for label, ms in stamps:
                page.evaluate(f"window.seekTo({ms})")
                page.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
                fp = QA_DIR / f"{label}.png"
                page.screenshot(path=str(fp), type="png")
                im = Image.open(fp).convert("RGB").resize((360, 640), Image.Resampling.LANCZOS)
                d = ImageDraw.Draw(im)
                d.rectangle([0, 0, 360, 28], fill=(15, 18, 22))
                d.text((8, 6), f"{label} ({ms}ms)", fill=(255, 224, 128))
                tiles.append(im)
                print(f"[QA-A] 截帧完成: {label} @ {ms}ms", flush=True)
            ctx.close()
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    sheet = Image.new("RGB", (360 * 3, 640 * 3), (12, 14, 18))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % 3) * 360, (i // 3) * 640))
    out_sheet = QA_DIR / "qa_stage_a_9frames.png"
    sheet.save(out_sheet, quality=92)
    print(f"[QA-A] 9 帧总览拼接完成 -> {out_sheet}", flush=True)
    return out_sheet


def stage_render_and_master(tl: Dict[str, Any], ffmpeg_exe: str, do_render: bool = True) -> Path:
    total_ms = int(tl["total_ms"])
    total_frames = max(2, int(round((total_ms / 1000.0) * EXPORT_FPS)))
    frames_dir = BUILD_DIR / f"_frames_60fps_{os.getpid()}"
    silent_mp4 = BUILD_DIR / "ep04_v9_silent_60fps.mp4"

    if do_render:
        shutil.rmtree(frames_dir, ignore_errors=True)
        frames_dir.mkdir(parents=True, exist_ok=True)
        httpd, port = start_local_server(PROJECT_ROOT)
        rel_html = (EP_CODE_DIR / "index.html").relative_to(PROJECT_ROOT).as_posix()
        url = f"http://127.0.0.1:{port}/{rel_html}?clean=1"
        t0 = time.monotonic()
        print(f"[RENDER-60FPS] 启动 Playwright GPU 逐帧捕捉: {total_frames} 帧 @ {EXPORT_FPS}fps", flush=True)
        try:
            with sync_playwright() as p:
                browser = launch_gpu_browser(p)
                ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
                page = ctx.new_page()
                page.on("pageerror", lambda err: print("[PAGEERROR]", err, flush=True))
                page.goto(url, wait_until="domcontentloaded")
                page.wait_for_function("() => window.__EP04_READY__ === true", timeout=30000)

                for i in range(total_frames):
                    ms = (i / float(EXPORT_FPS)) * 1000.0
                    page.evaluate(f"window.seekTo({ms:.3f})")
                    page.evaluate("() => new Promise(r => requestAnimationFrame(r))")
                    page.screenshot(path=str(frames_dir / f"f_{i + 1:05d}.jpg"), type="jpeg", quality=93)
                    if (i + 1) % max(1, total_frames // 10) == 0 or i == total_frames - 1:
                        el = time.monotonic() - t0
                        fps_act = (i + 1) / max(0.1, el)
                        pct = int(round((i + 1) * 100 / total_frames))
                        print(f"  -> 渲染进度 {i + 1}/{total_frames} ({pct}%) | {fps_act:.1f} fps", flush=True)
                ctx.close()
                browser.close()

            print("[ENCODE-SILENT] 封装 60fps 视频底片...", flush=True)
            subprocess.run(
                [
                    ffmpeg_exe, "-y", "-framerate", str(EXPORT_FPS),
                    "-i", str(frames_dir / "f_%05d.jpg"),
                    "-c:v", "libx264", "-preset", "medium", "-crf", str(TARGET_CRF),
                    "-maxrate", TARGET_MAXRATE, "-bufsize", TARGET_BUFSIZE,
                    "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                    str(silent_mp4),
                ],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        finally:
            shutil.rmtree(frames_dir, ignore_errors=True)
            httpd.shutdown()
            httpd.server_close()

    # 总装混音、烧录字幕与附加海报封面轨（锁定抖音 8-12Mbps / CRF 20 / 60fps / yuv420p）
    score_wav = BUILD_DIR / "score_ep04_v9.wav"
    ass_path = BUILD_DIR / "subtitles_v9.ass"
    srt_path = EP_DATA_DIR / "subtitles_v9.srt"
    cover_png = OUTPUT_DIR / "ep04_chile_1960_v9_cover_9x16.png"
    raw_final = BUILD_DIR / "ep04_v9_raw_mux.mp4"
    final_mp4 = OUTPUT_DIR / "ep04_chile_1960_v9_douyin_ready.mp4"

    a_in = ["-i", str(silent_mp4), "-i", str(score_wav)]
    a_flt = ["[1:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=1.0[score]"]
    labels = ["[score]"]
    for i, sh in enumerate(tl["shots"]):
        wav_path = EP_CODE_DIR / sh["wav_rel"]
        a_in.extend(["-i", str(wav_path)])
        d_ms = int(sh["speech_start_ms"])
        a_flt.append(f"[{i+2}:a]aformat=sample_rates=44100:channel_layouts=stereo,adelay={d_ms}|{d_ms},volume=1.08[v{i}]")
        labels.append(f"[v{i}]")
    a_flt.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=longest:dropout_transition=0:normalize=0,alimiter=limit=0.90[afinal]")
    ass_esc = ass_path.resolve().as_posix().replace(":", r"\:").replace("'", r"\'")
    fc_f = f"[0:v]ass='{ass_esc}'[vfinal];" + ";".join(a_flt)

    print("[MASTER-DOUYIN] 正在烧录字幕、混音并按抖音高画质标准压制终版...", flush=True)
    proc = subprocess.run(
        [
            ffmpeg_exe, "-y", *a_in, "-filter_complex", fc_f, "-map", "[vfinal]", "-map", "[afinal]",
            "-r", str(EXPORT_FPS), "-c:v", "libx264", "-preset", "medium", "-crf", str(TARGET_CRF),
            "-maxrate", TARGET_MAXRATE, "-bufsize", TARGET_BUFSIZE,
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
            str(raw_final),
        ],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        print(proc.stderr[-1500:])
        raise SystemExit(f"[ERROR] 终版混音压制失败 rc={proc.returncode}")

    if cover_png.exists():
        subprocess.run(
            [
                ffmpeg_exe, "-y", "-i", str(raw_final), "-i", str(cover_png),
                "-map", "0:v:0", "-map", "0:a:0", "-map", "1:v:0",
                "-c:v:0", "copy", "-c:a:0", "copy", "-c:v:1", "png", "-disposition:v:1", "attached_pic",
                "-movflags", "+faststart", str(final_mp4),
            ],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    else:
        shutil.copy2(raw_final, final_mp4)

    print(f"[DONE] EP04 V9 抖音终版已导出: {final_mp4} ({final_mp4.stat().st_size / 1024 / 1024:.2f} MB)", flush=True)
    export_jianying_draft(tl, silent_mp4, score_wav, srt_path)
    return final_mp4


def export_jianying_draft(tl: Dict[str, Any], silent_mp4: Path, score_wav: Path, srt_path: Path) -> Path:
    import pyJianYingDraft as draft
    from pyJianYingDraft import AudioMaterial, AudioSegment, ClipSettings, TextBorder, TextSegment, TextStyle, TrackSpec, TrackType, VideoMaterial, VideoSegment, trange

    draft_root = OUTPUT_DIR / "jianying_drafts"
    draft_root.mkdir(parents=True, exist_ok=True)
    name = "经纬卷宗_EP04_1960智利海啸_V9"
    script = draft.DraftFolder(str(draft_root)).create_draft(name, W, H, fps=EXPORT_FPS, allow_replace=True)

    tv = script.append_track(TrackSpec(TrackType.video, name="archival_v9_60fps"))
    vm = VideoMaterial(str(silent_mp4.resolve()))
    script.add_segment(VideoSegment(vm, trange(0, vm.duration)), tv)

    tn = script.append_track(TrackSpec(TrackType.audio, name="voiceover_replaceable"))
    for sh in tl["shots"]:
        wav_path = EP_CODE_DIR / sh["wav_rel"]
        am = AudioMaterial(str(wav_path.resolve()))
        script.add_segment(AudioSegment(am, trange(f"{sh['speech_start_sec']:.3f}s", am.duration), volume=1.08), tn)

    tb = script.append_track(TrackSpec(TrackType.audio, name="score_bgm_sfx"))
    bm = AudioMaterial(str(score_wav.resolve()))
    script.add_segment(AudioSegment(bm, trange(0, bm.duration), volume=1.0), tb)

    style_ref = TextSegment(
        "字幕参考", trange("0s", "1s"),
        style=TextStyle(size=9.4, bold=True, color=(0.10, 0.13, 0.16), align=1),
        border=TextBorder(color=(0.95, 0.94, 0.90), width=42.0),
        clip_settings=ClipSettings(transform_y=-0.51),
    )
    script.import_srt(str(srt_path.resolve()), track_name="subtitles_v9", style_reference=style_ref)
    script.save()
    out = draft_root / name
    print(f"[JIANYING-EP04-V9] 剪映多轨草稿已生成 -> {out}", flush=True)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="EP04《1960 智利大地震》V9 纸媒档案版构建流水线")
    parser.add_argument("--stage", choices=["audio", "qa", "render", "master", "all"], default="all")
    args = parser.parse_args()

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    ff = find_ffmpeg()
    sb = json.loads((EP_CODE_DIR / "storyboard.json").read_text(encoding="utf-8"))
    tl_path = EP_CODE_DIR / "timeline.json"

    if args.stage in ("audio", "all") or not tl_path.exists():
        tl = build_voices_and_timeline(sb, ff)
        build_ep04_soundtrack(tl, ff, BUILD_DIR / "score_ep04_v9.wav")
        build_subtitles(tl, EP_DATA_DIR / "subtitles_v9.srt", BUILD_DIR / "subtitles_v9.ass")
        generate_v9_cover(OUTPUT_DIR / "ep04_chile_1960_v9_cover_9x16.png")
    else:
        tl = json.loads(tl_path.read_text(encoding="utf-8"))

    if args.stage in ("qa", "all"):
        stage_qa(tl)

    if args.stage in ("render", "all"):
        stage_render_and_master(tl, ff, do_render=True)
    elif args.stage == "master":
        stage_render_and_master(tl, ff, do_render=False)


if __name__ == "__main__":
    main()
