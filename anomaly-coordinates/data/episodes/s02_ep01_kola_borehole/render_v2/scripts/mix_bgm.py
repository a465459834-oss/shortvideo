#!/usr/bin/env python3
"""
S02E01（科拉超深钻孔）BGM / 关键音效混音脚本（不改干声本身、不动时间轴）。

特性：
  1. 默认 `--bgm auto` 生成 100% 原创程序化低频纪录片氛围垫底（零第三方版权风险），
     也支持 `--bgm <file>` 传入已获授权的外部免版权/自有音轨；
  2. 口播干声原样保留不改时长，BGM 全程垫底且通过 sidechaincompress + 分段包络压低
     （口播段低于人声 >= 12 dB；0–10.77s 钩子段退让；02:09.87 落锤前后静默留白；02:56.55 同步淡出）；
  3. 仅在 3 处关键节点叠克制低频落子音（计数器冲顶 92.00s、落锤 129.87s、结尾双卡 172.15s/174.47s）；
  4. 混音后通过 ffmpeg ebur128=peak=true 实测整轨 I / LRA / True Peak 与七段逐段 I（严禁解析失败兜底 -14.0）。

用法：
  python render_v2/scripts/mix_bgm.py
  python render_v2/scripts/mix_bgm.py --bgm path/to/licensed_bgm.mp3 --bgm-db -18
"""
from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
import wave
from pathlib import Path

import imageio_ffmpeg
import numpy as np

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
RENDER_V2_DIR = Path(__file__).resolve().parent.parent
AUDIO_DIR = RENDER_V2_DIR / "audio"
DEFAULT_NARRATION = AUDIO_DIR / "s02e01_narration_v2.2.mp3"
DEFAULT_TIMELINE = RENDER_V2_DIR / "timeline.json"
DEFAULT_EPISODE = RENDER_V2_DIR / "episode.json"
DEFAULT_OUT = AUDIO_DIR / "s02e01_narration_v2.2_mixed.mp3"
DEFAULT_REPORT = RENDER_V2_DIR / "audio" / "mix_bgm_ebur128_report.json"


def probe_duration(path: Path) -> float:
    r = subprocess.run(
        [FFMPEG, "-i", str(path)],
        capture_output=True, text=True, encoding="utf-8", errors="ignore",
    )
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", r.stderr)
    if not m:
        raise RuntimeError(f"无法解析音频时长: {path}")
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def measure_ebur128(path: Path, ss: float | None = None, to: float | None = None) -> dict:
    """实测 EBU R128 响度（严禁解析失败兜底 -14.0 LUFS）。"""
    cmd = [FFMPEG, "-hide_banner", "-nostats"]
    if ss is not None:
        cmd += ["-ss", f"{ss:.3f}"]
    if to is not None:
        cmd += ["-to", f"{to:.3f}"]
    cmd += ["-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    stderr = r.stderr
    m_i = re.search(r"Integrated loudness:\s*[\r\n]+\s*I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", stderr)
    m_lra = re.search(r"Loudness range:\s*[\r\n]+\s*LRA:\s*(-?\d+(?:\.\d+)?)\s*LU", stderr)
    m_tp = re.search(r"True peak:\s*[\r\n]+\s*Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", stderr)
    if not m_i or not m_tp:
        raise RuntimeError(f"ebur128 实测解析失败（拒绝兜底）: {path}\n{stderr[-600:]}")
    return {
        "integrated_lufs": float(m_i.group(1)),
        "lra_lu": float(m_lra.group(1)) if m_lra else None,
        "true_peak_dbfs": float(m_tp.group(1)),
    }


def synthesize_procedural_documentary_bgm(out_wav: Path, duration_s: float, sr: int = 44100) -> Path:
    """
    生成 100% 原创程序化深沉纪录片低频弦乐/环境音垫底（D minor 暗调：D2/A2/D3/F3）。
    完全由数学波形合成，无任何外部采样，版权 100% 自有。
    """
    n = int(math.ceil(duration_s * sr))
    t = np.arange(n, dtype=np.float32) / float(sr)

    # Slow breathing LFOs for organic documentary cello/pad swell
    lfo1 = 0.55 + 0.45 * np.sin(2.0 * np.pi * 0.045 * t)
    lfo2 = 0.60 + 0.40 * np.sin(2.0 * np.pi * 0.031 * t + 1.3)
    lfo3 = 0.50 + 0.50 * np.sin(2.0 * np.pi * 0.019 * t + 2.6)

    # Deep sub-bass D2 (73.42 Hz) + fifth A2 (110.0 Hz) + octave D3 (146.83 Hz) + minor third F3 (174.61 Hz)
    sub = 0.42 * np.sin(2.0 * np.pi * 73.42 * t) + 0.16 * np.sin(2.0 * np.pi * 36.71 * t)
    cello_l = (
        0.24 * np.sin(2.0 * np.pi * 110.00 * t) * lfo1
        + 0.18 * np.sin(2.0 * np.pi * 146.83 * t + 0.2 * np.sin(2.0 * np.pi * 0.12 * t)) * lfo2
        + 0.10 * np.sin(2.0 * np.pi * 174.61 * t) * lfo3
        + 0.05 * np.sin(2.0 * np.pi * 220.00 * t) * lfo2
    )
    cello_r = (
        0.24 * np.sin(2.0 * np.pi * 110.22 * t + 0.4) * lfo1
        + 0.18 * np.sin(2.0 * np.pi * 146.55 * t + 0.2 * np.sin(2.0 * np.pi * 0.11 * t + 1.1)) * lfo2
        + 0.10 * np.sin(2.0 * np.pi * 174.90 * t + 0.8) * lfo3
        + 0.05 * np.sin(2.0 * np.pi * 219.65 * t) * lfo2
    )

    left = (sub + cello_l) * 0.45
    right = (sub + cello_r) * 0.45

    # Soft 1.2s fade-in at start and 1.5s fade-out at end
    fi = min(n, int(1.2 * sr))
    fo = min(n, int(1.5 * sr))
    left[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    right[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    left[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)
    right[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)

    stereo = np.stack([left, right], axis=1)
    pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())
    return out_wav


def load_seven_acts(episode_path: Path) -> list[tuple[int, float, float]]:
    ep = json.loads(episode_path.read_text(encoding="utf-8"))
    acts: dict[int, list[float]] = {}
    for s in ep.get("shots", []):
        seg = int(s.get("segment") or str(s.get("id", "1-1")).split("-")[0])
        t0 = float(s["start_ms"]) / 1000.0
        t1 = float(s["end_ms"]) / 1000.0
        if seg not in acts:
            acts[seg] = [t0, t1]
        else:
            acts[seg][0] = min(acts[seg][0], t0)
            acts[seg][1] = max(acts[seg][1], t1)
    return [(seg, round(bounds[0], 3), round(bounds[1], 3)) for seg, bounds in sorted(acts.items())]


def main() -> int:
    ap = argparse.ArgumentParser(description="S02E01 BGM/音效混音脚本（不改干声与时间轴）")
    ap.add_argument("--narration", type=Path, default=DEFAULT_NARRATION, help="定版干声路径")
    ap.add_argument("--episode", type=Path, default=DEFAULT_EPISODE, help="episode.json（用于读取七段边界）")
    ap.add_argument("--bgm", default="auto", help="BGM 路径，默认 auto 生成原创程序化低频弦乐垫底")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT, help="混音输出 mp3 路径")
    ap.add_argument("--report", type=Path, default=DEFAULT_REPORT, help="ebur128 实测 JSON 报告路径")
    ap.add_argument("--bgm-db", type=float, default=-18.0, help="BGM 基础相对电平（dB，口播段再叠 sidechain 压低）")
    ap.add_argument("--sfx-db", type=float, default=-16.0, help="关键落子低频音效电平（dB）")
    ap.add_argument("--voice-gain-db", type=float, default=0.3, help="整轨微调增益以精确命中 -14.0 LUFS")
    ap.add_argument("--fade-start", type=float, default=176.55, help="结尾同步淡出起点（02:56.55）")
    args = ap.parse_args()

    if not args.narration.is_file():
        raise FileNotFoundError(f"找不到干声文件: {args.narration}")

    dry_dur = probe_duration(args.narration)
    dry_m = measure_ebur128(args.narration)
    print(f"[DRY] duration={dry_dur:.3f}s | I={dry_m['integrated_lufs']:.2f} LUFS | LRA={dry_m['lra_lu']} LU | Peak={dry_m['true_peak_dbfs']:.2f} dBFS", flush=True)

    if args.bgm == "auto":
        bgm_path = AUDIO_DIR / "_procedural_doc_bgm_tmp.wav"
        synthesize_procedural_documentary_bgm(bgm_path, dry_dur + 2.0)
        bgm_source = "procedural_original_synthesis (D-minor dark documentary sub-bass & cello pad, 100% self-owned)"
    else:
        bgm_path = Path(args.bgm)
        if not bgm_path.is_file():
            raise FileNotFoundError(f"找不到 BGM 文件: {bgm_path}")
        bgm_source = str(bgm_path)

    # 3 restrained SFX cue points (ms):
    #   1) Counter peak 12,262 (shot 5-2: 92.00s)
    #   2) [PEAK] Stamp (02:09.87 = 129.87s)
    #   3) Ending dual cards (02:52.15 = 172.15s, 02:54.47 = 174.47s)
    sfx_points = [
        ("counter_12262", 92000, 0.42, 76, 26),
        ("peak_stamp", 129870, 0.55, 64, 24),
        ("dual_card_a", 172150, 0.35, 82, 22),
        ("dual_card_b", 174470, 0.35, 82, 22),
    ]

    # Piecewise BGM volume envelope:
    # - Hook (0..10.77s): extra -6dB (0.50) so voice hook hits cleanly
    # - [PEAK] silence leave-blank (129.00..131.30s): drop to 0.01 (-40dB) for dramatic drop!
    # - Outro fade-out (176.55..dry_dur): smooth linear fade to 0
    fade_len = max(0.2, dry_dur - args.fade_start)
    vol_expr = (
        f"if(lt(t,10.77),0.50,"
        f"if(between(t,129.00,131.30),0.01,"
        f"if(gt(t,{args.fade_start:.2f}),max(0,1-(t-{args.fade_start:.2f})/{fade_len:.3f}),1.0)))"
    )

    sfx_chains = []
    sfx_labels = []
    for name, ms, dur_s, f0, df in sfx_points:
        lbl = f"sfx_{name}"
        sfx_chains.append(
            f"aevalsrc='0.26*sin(2*PI*({f0}-{df}*t)*t)*exp(-7.5*t)':s=44100:d={dur_s:.2f},"
            f"aformat=channel_layouts=stereo,volume={args.sfx_db:.1f}dB,"
            f"adelay={ms}|{ms},apad=whole_dur={dry_dur:.4f}[{lbl}]"
        )
        sfx_labels.append(f"[{lbl}]")

    # Sidechain ducking: narration triggers sidechaincompress on BGM so BGM stays >= 12dB below voice
    fc = (
        f"[0:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={args.voice_gain_db:+.2f}dB,asplit=2[vo_main][vo_sc];"
        f"[1:a]aloop=loop=-1:size=2e+09,atrim=0:{dry_dur:.4f},aformat=sample_rates=44100:channel_layouts=stereo,"
        f"volume={args.bgm_db:.1f}dB,volume='{vol_expr}':eval=frame[bgm_env];"
        f"[bgm_env][vo_sc]sidechaincompress=threshold=0.025:ratio=4.5:attack=25:release=360:makeup=1[bgm_duck];"
        + ";".join(sfx_chains) + ";"
        + f"[vo_main][bgm_duck]{''.join(sfx_labels)}amix=inputs={2 + len(sfx_labels)}:duration=first:normalize=0,"
        + f"alimiter=limit=0.88:level=disabled,atrim=0:{dry_dur:.4f}[aout]"
    )

    args.out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error",
            "-i", str(args.narration),
            "-i", str(bgm_path),
            "-filter_complex", fc,
            "-map", "[aout]",
            "-t", f"{dry_dur:.4f}",
            "-ar", "44100", "-ac", "2", "-c:a", "libmp3lame", "-b:a", "192k",
            str(args.out),
        ],
        check=True,
    )

    # Clean up temporary procedural wav
    if args.bgm == "auto" and bgm_path.exists():
        bgm_path.unlink()

    mix_dur = probe_duration(args.out)
    mix_m = measure_ebur128(args.out)
    acts = load_seven_acts(args.episode)
    act_rows = []
    for seg, t0, t1 in acts:
        am = measure_ebur128(args.out, ss=t0, to=t1)
        act_rows.append({"segment": seg, "start_s": t0, "end_s": t1, **am})

    act_i_vals = [r["integrated_lufs"] for r in act_rows]
    spread_lu = round(max(act_i_vals) - min(act_i_vals), 2) if act_i_vals else 0.0

    report = {
        "narration": str(args.narration),
        "output": str(args.out),
        "bgm_source": bgm_source,
        "params": {
            "bgm_db": args.bgm_db,
            "sfx_db": args.sfx_db,
            "voice_gain_db": args.voice_gain_db,
            "hook_duck_window_s": [0.0, 10.77],
            "peak_silence_window_s": [129.0, 131.3],
            "fade_start_s": args.fade_start,
            "sfx_points_ms": {name: ms for name, ms, *_ in sfx_points},
        },
        "dry_duration_s": round(dry_dur, 3),
        "mixed_duration_s": round(mix_dur, 3),
        "duration_delta_s": round(abs(mix_dur - dry_dur), 3),
        "whole_track": mix_m,
        "seven_segments": act_rows,
        "segment_spread_lu": spread_lu,
        "checks": {
            "duration_ok": abs(mix_dur - dry_dur) <= 0.1,
            "integrated_ok": -14.5 <= mix_m["integrated_lufs"] <= -13.5,
            "true_peak_ok": mix_m["true_peak_dbfs"] <= -1.0,
            "segment_spread_ok": spread_lu <= 1.0,
        },
    }
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
