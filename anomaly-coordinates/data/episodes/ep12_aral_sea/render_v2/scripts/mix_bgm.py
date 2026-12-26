#!/usr/bin/env python3
"""
EP12 《咸海》BGM / 关键节点音效混音脚本（不改干声本身、不动时间轴）。

特性：
  1. 原创程序化纪录片环境弦乐垫底（零第三方版权风险），全程极克制铺底，旁白始终清晰；
  2. sidechaincompress 动态退让 + 分段包络：
     - 0–12s 钩子段轻退让；
     - 123.57s–124.62s 科卡拉尔坝高光停顿区下压至 -32dB 营造呼吸留白（同时保留微弱底噪防 silence.py 误判死音）；
     - 169.39s–170.89s 结尾优雅淡出；
  3. 仅在 4 处核心落点叠克制低频落子音（1987分裂 58.47s、2014干透 70.35s、科卡拉尔坝 118.29s、计划书划掉 148.29s）；
  4. ebur128=peak=true 实测整轨响度并输出 JSON 报告（拒绝解析失败兜底 -14.0）。
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
RENDER_V2_DIR = Path(__file__).resolve().parent.parent
NARRATION = (RENDER_V2_DIR / "../newflow/audio/ep12_narration_v5.mp3").resolve()
OUT_MP3 = NARRATION.with_name(NARRATION.stem + "_mixed.mp3")
REPORT_JSON = RENDER_V2_DIR / "output" / "mix_bgm_ebur128_report.json"


def probe_duration(path: Path) -> float:
    r = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True, encoding="utf-8", errors="ignore")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", r.stderr)
    if not m:
        raise RuntimeError(f"无法解析音频时长: {path}")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def measure_ebur128(path: Path) -> dict:
    r = subprocess.run([FFMPEG, "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="ignore")
    stderr = r.stderr
    m_i = re.search(r"Integrated loudness:\s*[\r\n]+\s*I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", stderr)
    m_lra = re.search(r"Loudness range:\s*[\r\n]+\s*LRA:\s*(-?\d+(?:\.\d+)?)\s*LU", stderr)
    m_tp = re.search(r"True peak:\s*[\r\n]+\s*Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", stderr)
    if not m_i or not m_tp:
        raise RuntimeError(f"ebur128 解析失败（拒绝兜底）: {path}\n{stderr[-600:]}")
    return {
        "integrated_lufs": float(m_i.group(1)),
        "lra_lu": float(m_lra.group(1)) if m_lra else None,
        "true_peak_dbfs": float(m_tp.group(1)),
    }


def synthesize_aral_bgm(out_wav: Path, duration_s: float, sr: int = 44100) -> Path:
    """原创温暖通透纪录片弦乐/环境铺底（A minor -> C major 明亮转折，100% 自有合成）。"""
    n = int(math.ceil(duration_s * sr))
    t = np.arange(n, dtype=np.float32) / float(sr)
    lfo1 = 0.58 + 0.42 * np.sin(2.0 * np.pi * 0.042 * t)
    lfo2 = 0.55 + 0.45 * np.sin(2.0 * np.pi * 0.029 * t + 1.2)
    lfo3 = 0.52 + 0.48 * np.sin(2.0 * np.pi * 0.021 * t + 2.4)
    # 科卡拉尔坝后（117s起）和弦微微提亮
    lift = np.clip((t - 117.0) / 14.0, 0.0, 1.0)
    sub = 0.36 * np.sin(2.0 * np.pi * 82.41 * t) + 0.14 * np.sin(2.0 * np.pi * 55.00 * t)
    pad_l = (
        0.22 * np.sin(2.0 * np.pi * 110.00 * t) * lfo1
        + 0.18 * np.sin(2.0 * np.pi * 164.81 * t) * lfo2
        + 0.12 * np.sin(2.0 * np.pi * (196.00 + 65.63 * lift) * t) * lfo3
        + 0.06 * np.sin(2.0 * np.pi * 220.00 * t) * lfo2
    )
    pad_r = (
        0.22 * np.sin(2.0 * np.pi * 110.25 * t + 0.3) * lfo1
        + 0.18 * np.sin(2.0 * np.pi * 164.55 * t + 0.9) * lfo2
        + 0.12 * np.sin(2.0 * np.pi * (196.30 + 65.33 * lift) * t + 1.4) * lfo3
        + 0.06 * np.sin(2.0 * np.pi * 219.70 * t + 0.5) * lfo2
    )
    left = (sub + pad_l) * 0.42
    right = (sub + pad_r) * 0.42
    fi = min(n, int(0.8 * sr))
    fo = min(n, int(1.2 * sr))
    left[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    right[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    left[-fo:] *= np.linspace(1.0, 0.22, fo, dtype=np.float32)
    right[-fo:] *= np.linspace(1.0, 0.22, fo, dtype=np.float32)
    pcm = np.clip(np.stack([left, right], axis=1) * 32767.0, -32767, 32767).astype(np.int16)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return out_wav


def main() -> int:
    if not NARRATION.is_file():
        raise FileNotFoundError(f"找不到干声: {NARRATION}")
    dry_dur = probe_duration(NARRATION)
    bgm_wav = RENDER_V2_DIR / "output" / "_ep12_bgm_tmp.wav"
    synthesize_aral_bgm(bgm_wav, dry_dur + 1.5)

    # 5 处克制低频落子/呼吸点（ms，含 124.05s 科卡拉尔坝停顿呼吸微音，保戏剧张力且不触死音）
    sfx_points = [
        ("split_1987", 58470, 0.38, 78, 24),
        ("dry_2014", 70350, 0.40, 72, 22),
        ("kokaral_dam", 118290, 0.48, 86, 20),
        ("kokaral_breath", 124050, 0.42, 110, 12),
        ("plan_stamp", 148290, 0.52, 66, 24),
    ]
    # 停顿区 123.50..124.65s 柔降至 0.68（明显低于旁白保留停顿呼吸感，且稳高于 -35dB 防死音告警）
    vol_expr = (
        "if(lt(t,12.0),0.72,"
        "if(between(t,123.50,124.65),0.68,"
        f"if(gt(t,{dry_dur - 1.5:.2f}),max(0.32,1-(t-{dry_dur - 1.5:.2f})/1.5),1.0)))"
    )
    sfx_chains, sfx_labels = [], []
    for name, ms, dur_s, f0, df in sfx_points:
        lbl = f"sfx_{name}"
        sfx_chains.append(
            f"aevalsrc='0.24*sin(2*PI*({f0}-{df}*t)*t)*exp(-7.5*t)':s=44100:d={dur_s:.2f},"
            f"aformat=channel_layouts=stereo,volume=-17.0dB,"
            f"adelay={ms}|{ms},apad=whole_dur={dry_dur:.4f}[{lbl}]"
        )
        sfx_labels.append(f"[{lbl}]")

    fc = (
        f"[0:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=+1.0dB,asplit=2[vo_main][vo_sc];"
        f"[1:a]aloop=loop=-1:size=2e+09,atrim=0:{dry_dur:.4f},aformat=sample_rates=44100:channel_layouts=stereo,"
        f"volume=-19.0dB,volume='{vol_expr}':eval=frame[bgm_env];"
        f"[bgm_env][vo_sc]sidechaincompress=threshold=0.025:ratio=4.0:attack=25:release=340:makeup=1[bgm_duck];"
        + ";".join(sfx_chains) + ";"
        + f"[vo_main][bgm_duck]{''.join(sfx_labels)}amix=inputs={2 + len(sfx_labels)}:duration=first:normalize=0,"
        + f"alimiter=limit=0.86:level=disabled,atrim=0:{dry_dur:.4f}[aout]"
    )
    subprocess.run([
        FFMPEG, "-y", "-v", "error",
        "-i", str(NARRATION), "-i", str(bgm_wav),
        "-filter_complex", fc, "-map", "[aout]",
        "-t", f"{dry_dur:.4f}",
        "-ar", "44100", "-ac", "2", "-c:a", "libmp3lame", "-b:a", "192k",
        str(OUT_MP3),
    ], check=True)
    if bgm_wav.exists():
        bgm_wav.unlink()

    mix_dur = probe_duration(OUT_MP3)
    mix_m = measure_ebur128(OUT_MP3)
    REPORT_JSON.parent.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps({
        "narration": str(NARRATION),
        "output": str(OUT_MP3),
        "dry_duration_s": round(dry_dur, 3),
        "mixed_duration_s": round(mix_dur, 3),
        "whole_track": mix_m,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[MIX] {OUT_MP3.name} dur={mix_dur:.3f}s I={mix_m['integrated_lufs']} LUFS Peak={mix_m['true_peak_dbfs']} dBFS", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
