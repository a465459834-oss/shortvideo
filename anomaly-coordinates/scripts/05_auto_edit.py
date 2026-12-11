#!/usr/bin/env python3
"""
05_auto_edit.py
《异常坐标》双模式自动剪辑与成片流水线：
  - 模式 A (--mode ffmpeg)  : 全自动合成配音 + 字幕烧录 + 历史考据图画中画 + 纪录片氛围音与转场音效，直出可发布 final.mp4
  - 模式 B (--mode jianying): 使用 pyJianYingDraft 自动生成剪映专业版多轨草稿工程（底片/配音/考据画中画/字幕/BGM/音效全部排好）
  - 模式 Both (--mode both) : 默认同时输出直出成片与剪映草稿（平时直接发 final.mp4，需要精修时打开剪映草稿微调）

用法示例:
  python scripts/05_auto_edit.py --ep ep01
  python scripts/05_auto_edit.py --ep ep01 --mode ffmpeg
  python scripts/05_auto_edit.py --ep ep01 --mode jianying --draft-root "C:/Users/xxx/AppData/Local/JianyingPro/User Data/Projects/com.lveditor.draft"
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = PROJECT_ROOT / "config.yaml"


def load_config(config_path: Path = DEFAULT_CONFIG) -> Dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve_path(rel_or_abs: str) -> Path:
    p = Path(rel_or_abs)
    return p if p.is_absolute() else (PROJECT_ROOT / p)


def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        raise SystemExit("[ERROR] 未找到 ffmpeg，请运行: pip install imageio-ffmpeg 或安装系统 ffmpeg。")


def find_episode_dir(episodes_root: Path, ep_query: str) -> Path:
    exact = episodes_root / ep_query
    if exact.is_dir():
        return exact
    q = ep_query.lower()
    for d in sorted(episodes_root.iterdir()):
        if d.is_dir() and d.name.lower().startswith(q):
            return d
    raise SystemExit(f"[ERROR] 未找到期数目录: {ep_query} (搜索路径: {episodes_root})")


def _write_wav_stereo(path: Path, samples: np.ndarray, sample_rate: int = 44100) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    clipped = np.clip(samples, -0.98, 0.98)
    pcm = (clipped * 32767.0).astype(np.int16)
    stereo = np.column_stack((pcm, pcm)).ravel()
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(stereo.tobytes())


def ensure_documentary_audio_assets(assets_dir: Path, min_bgm_sec: float) -> Tuple[Path, Path]:
    """
    若 assets/audio/ 中没有用户自定义 BGM 或音效，则自动程序化生成无版权风险的：
      1) bgm_dark_drone.wav  : 低频暗黑纪录片氛围铺底音
      2) sfx_node_pulse.wav  : 节点切换低频重音 + 细微雷达脉冲音
    用户随时可用自己的音频覆盖同名文件。
    """
    audio_dir = assets_dir / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)

    # 支持用户放入自定义 mp3 或 wav
    bgm_path = audio_dir / "bgm_dark_drone.mp3"
    if not bgm_path.exists():
        bgm_path = audio_dir / "bgm_dark_drone.wav"
    sfx_path = audio_dir / "sfx_node_pulse.mp3"
    if not sfx_path.exists():
        sfx_path = audio_dir / "sfx_node_pulse.wav"

    sr = 44100
    need_bgm = not bgm_path.exists()
    if not need_bgm and bgm_path.suffix == ".wav":
        with wave.open(str(bgm_path), "rb") as wf:
            if wf.getnframes() / float(wf.getframerate()) < min_bgm_sec:
                need_bgm = True

    if need_bgm:
        dur = max(120.0, min_bgm_sec + 8.0)
        t = np.linspace(0.0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        # 温暖低沉的 A1/E2/A2 和声暗黑纪录片氛围铺底 + 缓慢呼吸包络
        lfo1 = 0.72 + 0.28 * np.sin(2.0 * np.pi * 0.08 * t)
        lfo2 = 0.65 + 0.35 * np.sin(2.0 * np.pi * 0.13 * t + 1.1)
        drone = (
            0.42 * np.sin(2.0 * np.pi * 55.0 * t) * lfo1
            + 0.26 * np.sin(2.0 * np.pi * 82.41 * t) * lfo2
            + 0.16 * np.sin(2.0 * np.pi * 110.0 * t) * lfo1
            + 0.08 * np.sin(2.0 * np.pi * 164.81 * t + 0.3 * np.sin(2.0 * np.pi * 0.05 * t))
        )
        # 柔和淡入淡出
        fade_n = int(sr * 2.5)
        drone[:fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
        drone[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)
        drone *= 0.48
        _write_wav_stereo(bgm_path, drone, sr)
        print(f"[AUDIO] 已自动生成无版权纪录片氛围 BGM: {bgm_path}")

    if not sfx_path.exists():
        dur = 0.85
        t = np.linspace(0.0, dur, int(sr * dur), endpoint=False, dtype=np.float32)
        # 低频下潜重音（Sub-bass drop）+ 极细微战术雷达提示音
        sub_freq = 92.0 * np.exp(-3.4 * t) + 38.0
        sub_phase = 2.0 * np.pi * np.cumsum(sub_freq) / sr
        sub = 0.65 * np.sin(sub_phase) * np.exp(-4.2 * t)
        ping = 0.14 * np.sin(2.0 * np.pi * 1180.0 * t) * np.exp(-13.0 * t)
        sfx = sub + ping
        attack = int(sr * 0.008)
        sfx[:attack] *= np.linspace(0.0, 1.0, attack, dtype=np.float32)
        _write_wav_stereo(sfx_path, sfx, sr)
        print(f"[AUDIO] 已自动生成节点切换低频雷达音效: {sfx_path}")

    return bgm_path, sfx_path


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\consolab.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def build_framed_pip_card(
    src_img_path: Path,
    out_png_path: Path,
    caption: str,
    license_text: str,
    card_w: int,
    card_h: int,
) -> Path:
    """用 Pillow 将真实考据旧照包装为暗黑纪录片带红框+阴影+档案底签的透明 PNG 画中画卡片。"""
    shadow_pad = 18
    canvas_w = card_w + shadow_pad * 2
    canvas_h = card_h + shadow_pad * 2
    canvas = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))

    # 柔和暗影
    shadow = Image.new("RGBA", (canvas_w, canvas_h), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shadow)
    sdraw.rounded_rectangle(
        [shadow_pad, shadow_pad + 4, shadow_pad + card_w, shadow_pad + card_h + 4],
        radius=12,
        fill=(0, 0, 0, 195),
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(10))
    canvas.alpha_composite(shadow)

    # 卡片底板
    card = Image.new("RGBA", (card_w, card_h), (9, 13, 22, 242))
    draw = ImageDraw.Draw(card)

    footer_h = 46
    top_bar_h = 4
    img_pad = 8
    img_box_w = card_w - img_pad * 2
    img_box_h = card_h - top_bar_h - footer_h - img_pad

    with Image.open(src_img_path) as im:
        im_rgb = ImageOps.exif_transpose(im).convert("RGB")
        fitted = ImageOps.fit(im_rgb, (img_box_w, img_box_h), method=Image.Resampling.LANCZOS)
        card.paste(fitted, (img_pad, top_bar_h + img_pad))

    # 顶部深红档案强调线 + 细灰外描边
    draw.rectangle([0, 0, card_w, top_bar_h], fill=(239, 68, 68, 255))
    draw.rectangle([0, 0, card_w - 1, card_h - 1], outline=(148, 163, 184, 90), width=1)

    # 底部考据来源条
    font_cap = load_font(16)
    font_lic = load_font(13)
    cap_y = card_h - footer_h + 6
    draw.text((12, cap_y), (caption or "HISTORICAL ARCHIVE")[:34], fill=(248, 250, 252, 240), font=font_cap)
    lic_str = f"SOURCE: {license_text}" if license_text else "HISTORICAL RECORD"
    draw.text((12, cap_y + 20), lic_str[:46], fill=(245, 158, 11, 215), font=font_lic)

    canvas.alpha_composite(card, (shadow_pad, shadow_pad))
    out_png_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_png_path, format="PNG")
    return out_png_path


def collect_pip_items(ep_dir: Path, nodes: List[Dict[str, Any]], cfg: Dict[str, Any], aspect: str) -> List[Dict[str, Any]]:
    """
    收集 photos/ 中的考据图片（优先按 manifest.json；也自动兼容用户手动放入的 jpg/png），
    计算每个画中画的精确起止时间并生成包装好的透明 PNG 卡片。
    """
    photos_dir = ep_dir / "photos"
    manifest_path = photos_dir / "manifest.json"
    ed_cfg = cfg.get("editor", {})
    pip_dur = float(ed_cfg.get("pip_duration_sec", 5.5))
    delay_in_node = float(ed_cfg.get("pip_delay_into_node_sec", 2.2))

    # 计算每个节点的累计开始时间与时长（秒）
    node_spans: List[Tuple[float, float]] = []
    cursor = 0.0
    for n in nodes:
        dur_s = float(n.get("duration", 15000)) / 1000.0
        node_spans.append((cursor, dur_s))
        cursor += dur_s

    raw_entries: List[Dict[str, Any]] = []
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for item in manifest.get("photos", []):
            fp = photos_dir / item.get("file", "")
            if fp.exists():
                raw_entries.append(item)

    # 若用户手工丢了图片到 photos/ 但没写 manifest，自动纳管
    known_files = {e.get("file") for e in raw_entries}
    default_slots = [1, 2, 3] if len(nodes) >= 4 else list(range(len(nodes)))
    if photos_dir.exists():
        for fp in sorted(photos_dir.iterdir()):
            if fp.is_file() and fp.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") and fp.name not in known_files:
                slot = default_slots[len(raw_entries) % len(default_slots)]
                raw_entries.append(
                    {
                        "file": fp.name,
                        "node_index": slot,
                        "caption": f"ARCHIVE // {fp.stem[:26]}",
                        "license": "Local Archive",
                    }
                )

    framed_dir = photos_dir / "_framed"
    card_w, card_h = (500, 356) if aspect == "16:9" else (430, 306)
    pip_items: List[Dict[str, Any]] = []

    for idx, entry in enumerate(raw_entries[: int(ed_cfg.get("photos_max_count", 3))], start=1):
        src_path = photos_dir / entry["file"]
        node_idx = max(0, min(int(entry.get("node_index", idx)), len(node_spans) - 1))
        node_start, node_dur = node_spans[node_idx]
        start_s = node_start + min(delay_in_node, max(0.5, node_dur * 0.18))
        actual_dur = min(pip_dur, max(2.5, node_dur - (start_s - node_start) - 1.2))
        end_s = start_s + actual_dur

        framed_png = framed_dir / f"pip_{idx:02d}_{aspect.replace(':', 'x')}.png"
        build_framed_pip_card(
            src_img_path=src_path,
            out_png_path=framed_png,
            caption=entry.get("caption", f"ARCHIVE 0{idx}"),
            license_text=entry.get("license", "Wikimedia Commons"),
            card_w=card_w,
            card_h=card_h,
        )
        pip_items.append(
            {
                "index": idx,
                "src_path": src_path,
                "framed_png": framed_png,
                "start_s": round(start_s, 3),
                "end_s": round(end_s, 3),
                "duration_s": round(actual_dur, 3),
                "node_index": node_idx,
            }
        )

    return pip_items


def parse_srt_time_to_ass(t_str: str) -> str:
    # 00:01:23,450 -> 0:01:23.45
    h, m, rest = t_str.strip().split(":")
    s, ms = rest.replace(".", ",").split(",")
    cs = int(ms[:3]) // 10
    return f"{int(h)}:{int(m):02d}:{int(s):02d}.{cs:02d}"


def build_styled_ass_from_srt(srt_path: Path, ass_path: Path, width: int, height: int, font_name: str) -> Path:
    """将 subtitles.srt 转为纪录片视觉风格的 ASS 字幕（9:16 精准悬停于事件卡片上方安全区）。"""
    is_vertical = height > width
    font_size = 44 if is_vertical else 48
    # 9:16 竖屏放在事件卡片红线正上方（y ≈ 925px，100% 躲开抖音底部 21% 文案区与右侧按钮）
    margin_v = 955 if is_vertical else 44
    margin_lr = 64 if is_vertical else 120

    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: DocSub,{font_name},{font_size},&H00F8FAFC,&H000000FF,&H00090D16,&H96060910,1,0,0,0,100,100,1,0,1,3.2,1.5,2,{margin_lr},{margin_lr},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    raw = srt_path.read_text(encoding="utf-8")
    blocks = re.split(r"\r?\n\r?\n+", raw.strip())
    events: List[str] = []
    for blk in blocks:
        lines = [l.strip() for l in blk.splitlines() if l.strip()]
        if len(lines) < 3 or "-->" not in lines[1]:
            continue
        t_start, t_end = [x.strip() for x in lines[1].split("-->")]
        text = r"\N".join(lines[2:])
        events.append(f"Dialogue: 0,{parse_srt_time_to_ass(t_start)},{parse_srt_time_to_ass(t_end)},DocSub,,0,0,0,,{text}")

    ass_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return ass_path


def ensure_base_mp4(ep_dir: Path, output_dir: Path, aspect: str, cfg: Dict[str, Any], ffmpeg_exe: str) -> Path:
    """确保存在标准 H.264 MP4 底片（自动将 03_record_video 产出的 webm 转为 mp4，供 FFmpeg 与剪映共用）。"""
    aspect_slug = "16x9" if aspect == "16:9" else "9x16"
    mp4_path = output_dir / f"{ep_dir.name}_{aspect_slug}.mp4"
    webm_path = output_dir / f"{ep_dir.name}_{aspect_slug}.webm"

    if mp4_path.exists():
        if not webm_path.exists() or mp4_path.stat().st_mtime >= webm_path.stat().st_mtime:
            return mp4_path

    if not webm_path.exists():
        raise SystemExit(
            f"[ERROR] 未找到底片视频: {mp4_path} 或 {webm_path}。\n"
            f"        请先运行: python scripts/03_record_video.py --ep {ep_dir.name} --aspect {aspect}"
        )

    crf = int(cfg.get("recorder", {}).get("ffmpeg_crf", 18))
    print(f"[PREP] 正在将 WebM 底片转为剪辑通用高码率 MP4: {mp4_path}")
    subprocess.run(
        [
            ffmpeg_exe,
            "-y",
            "-i",
            str(webm_path),
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            str(crf),
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(mp4_path),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return mp4_path


def escape_ffmpeg_filter_path(p: Path) -> str:
    """Windows 下 FFmpeg ass= 滤镜路径转义。"""
    s = p.resolve().as_posix()
    return s.replace(":", r"\:").replace("'", r"\'")


def render_ffmpeg_final(
    ep_dir: Path,
    base_mp4: Path,
    nodes: List[Dict[str, Any]],
    pip_items: List[Dict[str, Any]],
    bgm_path: Path,
    sfx_path: Path,
    output_dir: Path,
    aspect: str,
    cfg: Dict[str, Any],
    ffmpeg_exe: str,
) -> Path:
    """模式 A：FFmpeg 全自动合成（地图底片 + 5段精确对齐配音 + 考据画中画 + 风格化字幕 + BGM/转场音效）直出 final.mp4。"""
    width, height = (1920, 1080) if aspect == "16:9" else (1080, 1920)
    aspect_slug = "16x9" if aspect == "16:9" else "9x16"
    final_mp4 = output_dir / f"{ep_dir.name}_{aspect_slug}_final.mp4"

    ed_cfg = cfg.get("editor", {})
    bgm_vol = float(ed_cfg.get("bgm_volume", 0.14))
    sfx_vol = float(ed_cfg.get("sfx_volume", 0.45))
    crf = int(cfg.get("recorder", {}).get("ffmpeg_crf", 18))
    font_name = ed_cfg.get("subtitle_font", "Microsoft YaHei")

    total_sec = sum(float(n.get("duration", 15000)) / 1000.0 for n in nodes) + 1.2

    inputs: List[str] = ["-i", str(base_mp4)]
    next_idx = 1

    # 视频输入：考据图画中画（单张静态图转为循环流，配合 fade 实现流畅淡入淡出）
    pip_input_indices: List[Tuple[int, Dict[str, Any]]] = []
    for item in pip_items:
        inputs.extend(["-loop", "1", "-t", f"{total_sec:.2f}", "-i", str(item["framed_png"])])
        pip_input_indices.append((next_idx, item))
        next_idx += 1

    # 音频输入：逐节点 MP3 配音（按 timeline.json 累计毫秒精准对齐）
    node_audio_inputs: List[Tuple[int, int]] = []
    node_start_ms_list: List[int] = []
    cursor_ms = 0
    for idx, n in enumerate(nodes, start=1):
        node_start_ms_list.append(cursor_ms)
        mp3_rel = n.get("audio_file") or f"audio/node_{idx:02d}.mp3"
        mp3_path = ep_dir / mp3_rel
        if mp3_path.exists():
            inputs.extend(["-i", str(mp3_path)])
            node_audio_inputs.append((next_idx, cursor_ms))
            next_idx += 1
        cursor_ms += int(n.get("duration", 15000))

    # BGM 与转场 SFX 输入
    inputs.extend(["-i", str(bgm_path)])
    bgm_idx = next_idx
    next_idx += 1

    inputs.extend(["-i", str(sfx_path)])
    sfx_idx = next_idx
    next_idx += 1

    # 组装视频滤镜链：画中画叠加 + ASS 字幕烧录
    v_filters: List[str] = []
    cur_v = "[0:v]"
    # 9:16 放在中右上开阔区（避开顶部 HUD、底部卡片与右侧按钮区）；16:9 放在右上角
    pip_x, pip_y = (1350, 44) if aspect == "16:9" else (484, 354)

    for idx_pos, (in_i, item) in enumerate(pip_input_indices):
        st = item["start_s"]
        ed = item["end_s"]
        fade_d = 0.42
        fade_out_st = max(st + 0.2, ed - fade_d)
        p_lbl = f"[pip{idx_pos}]"
        out_v = f"[vpip{idx_pos}]"
        v_filters.append(
            f"[{in_i}:v]format=rgba,"
            f"fade=t=in:st={st:.3f}:d={fade_d:.2f}:alpha=1,"
            f"fade=t=out:st={fade_out_st:.3f}:d={fade_d:.2f}:alpha=1{p_lbl}"
        )
        v_filters.append(
            f"{cur_v}{p_lbl}overlay=x={pip_x}:y={pip_y}:shortest=1:enable='between(t,{st:.3f},{ed:.3f})'{out_v}"
        )
        cur_v = out_v

    srt_path = ep_dir / "subtitles.srt"
    if srt_path.exists():
        ass_path = ep_dir / f"subtitles_{aspect_slug}.ass"
        build_styled_ass_from_srt(srt_path, ass_path, width, height, font_name)
        ass_esc = escape_ffmpeg_filter_path(ass_path)
        v_filters.append(f"{cur_v}ass='{ass_esc}'[vfinal]")
        final_v_label = "[vfinal]"
    else:
        v_filters.append(f"{cur_v}copy[vfinal]")
        final_v_label = "[vfinal]"

    # 组装音频滤镜链：5 段配音精准延时 + 节点切换 SFX + 暗黑氛围 BGM
    a_filters: List[str] = []
    mix_labels: List[str] = []

    for i, (in_i, delay_ms) in enumerate(node_audio_inputs):
        lbl = f"[nar{i}]"
        a_filters.append(f"[{in_i}:a]aformat=sample_rates=44100:channel_layouts=stereo,adelay={delay_ms}|{delay_ms},volume=1.08{lbl}")
        mix_labels.append(lbl)

    # 在第 2~5 节点切换瞬间叠入低频雷达转场音效
    sfx_split_count = max(1, len(node_start_ms_list) - 1)
    if len(node_start_ms_list) > 1:
        split_outs = "".join(f"[sfxsrc{i}]" for i in range(sfx_split_count))
        a_filters.append(f"[{sfx_idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,asplit={sfx_split_count}{split_outs}")
        for i, ms in enumerate(node_start_ms_list[1:]):
            lbl = f"[sfx{i}]"
            a_filters.append(f"[sfxsrc{i}]adelay={ms}|{ms},volume={sfx_vol:.2f}{lbl}")
            mix_labels.append(lbl)

    # BGM 截取总长并淡出
    bgm_fade_out = max(1.0, total_sec - 2.0)
    a_filters.append(
        f"[{bgm_idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,atrim=0:{total_sec:.2f},"
        f"afade=t=in:st=0:d=1.2,afade=t=out:st={bgm_fade_out:.2f}:d=1.8,volume={bgm_vol:.2f}[bgma]"
    )
    mix_labels.append("[bgma]")

    a_filters.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=longest:dropout_transition=0:normalize=0,"
        f"alimiter=limit=0.95[afinal]"
    )

    filter_complex = ";".join(v_filters + a_filters)
    cmd = [
        ffmpeg_exe,
        "-y",
        *inputs,
        "-filter_complex",
        filter_complex,
        "-map",
        final_v_label,
        "-map",
        "[afinal]",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        str(crf),
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-shortest",
        "-movflags",
        "+faststart",
        str(final_mp4),
    ]

    print(f"[MODE-A] 正在通过 FFmpeg 全自动合成成片（含 {len(pip_items)} 张考据画中画 + 字幕 + 配音 + 音效）...")
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        print(proc.stderr[-2500:])
        raise SystemExit(f"[ERROR] FFmpeg 合成失败 (exit={proc.returncode})")

    size_mb = final_mp4.stat().st_size / (1024 * 1024)
    print(f"[MODE-A DONE] 成片已直出: {final_mp4} ({size_mb:.1f} MB)")
    return final_mp4


def detect_jianying_draft_root(cfg: Dict[str, Any], cli_override: Optional[str]) -> Tuple[Path, bool]:
    """返回 (草稿根目录, 是否为本机剪映实际草稿箱)。"""
    if cli_override:
        p = Path(cli_override)
        p.mkdir(parents=True, exist_ok=True)
        return p, True

    cfg_root = (cfg.get("editor", {}).get("jianying_draft_root") or "").strip()
    if cfg_root:
        p = Path(cfg_root)
        p.mkdir(parents=True, exist_ok=True)
        return p, True

    local_app = os.environ.get("LOCALAPPDATA", "")
    candidates = [
        Path(local_app) / "JianyingPro" / "User Data" / "Projects" / "com.lveditor.draft",
        Path.home() / "Videos" / "JianyingPro Drafts",
    ]
    for c in candidates:
        if c.exists():
            return c, True

    fallback = resolve_path(cfg["project"]["output_dir"]) / "jianying_drafts"
    fallback.mkdir(parents=True, exist_ok=True)
    return fallback, False


def export_jianying_draft(
    ep_dir: Path,
    base_mp4: Path,
    nodes: List[Dict[str, Any]],
    pip_items: List[Dict[str, Any]],
    bgm_path: Path,
    sfx_path: Path,
    aspect: str,
    cfg: Dict[str, Any],
    cli_draft_root: Optional[str],
) -> Path:
    """模式 B：通过 pyJianYingDraft 自动生成剪映专业版多轨草稿箱工程。"""
    import pyJianYingDraft as draft
    from pyJianYingDraft import (
        AudioMaterial,
        AudioSegment,
        ClipSettings,
        IntroType,
        OutroType,
        TextBorder,
        TextSegment,
        TextStyle,
        TrackSpec,
        TrackType,
        VideoMaterial,
        VideoSegment,
        trange,
    )

    width, height = (1920, 1080) if aspect == "16:9" else (1080, 1920)
    aspect_slug = "16x9" if aspect == "16:9" else "9x16"
    draft_root, is_live_jy = detect_jianying_draft_root(cfg, cli_draft_root)
    draft_name = f"异常坐标_{ep_dir.name}_{aspect_slug}"

    ed_cfg = cfg.get("editor", {})
    bgm_vol = float(ed_cfg.get("bgm_volume", 0.14))
    sfx_vol = float(ed_cfg.get("sfx_volume", 0.45))

    print(f"[MODE-B] 正在生成剪映多轨草稿工程: {draft_name} -> {draft_root}")
    folder = draft.DraftFolder(str(draft_root))
    script = folder.create_draft(draft_name, width, height, fps=30, allow_replace=True)

    # 1) 主视频轨：地图推演底片
    t_main = script.append_track(TrackSpec(TrackType.video, name="map_base"))
    main_mat = VideoMaterial(str(base_mp4.resolve()))
    total_us = main_mat.duration
    total_sec = total_us / 1_000_000.0
    script.add_segment(VideoSegment(main_mat, trange(0, total_us)), t_main)

    # 2) 画中画轨：2-3 张已装裱的历史考据旧照（含渐显/渐隐动画）
    if pip_items:
        t_pip = script.append_track(TrackSpec(TrackType.video, name="archival_photos_pip"))
        # 剪映坐标：transform_x/y 以半画布为单位（-1..1）
        if aspect == "16:9":
            pip_clip = ClipSettings(scale_x=0.28, scale_y=0.28, transform_x=0.60, transform_y=0.58)
        else:
            pip_clip = ClipSettings(scale_x=0.43, scale_y=0.43, transform_x=0.33, transform_y=0.46)

        for item in pip_items:
            mat = VideoMaterial(str(item["framed_png"].resolve()))
            seg = VideoSegment(
                mat,
                trange(f"{item['start_s']:.3f}s", f"{item['duration_s']:.3f}s"),
                clip_settings=pip_clip,
            )
            seg.add_animation(IntroType.渐显, duration="0.4s")
            seg.add_animation(OutroType.渐隐, duration="0.4s")
            script.add_segment(seg, t_pip)

    # 3) 配音轨：5 个独立节点配音按精确时间轴排列
    t_nar = script.append_track(TrackSpec(TrackType.audio, name="narration_voice"))
    cursor_ms = 0
    node_start_sec_list: List[float] = []
    for idx, n in enumerate(nodes, start=1):
        start_s = cursor_ms / 1000.0
        node_start_sec_list.append(start_s)
        mp3_rel = n.get("audio_file") or f"audio/node_{idx:02d}.mp3"
        mp3_path = ep_dir / mp3_rel
        if mp3_path.exists():
            a_mat = AudioMaterial(str(mp3_path.resolve()))
            a_seg = AudioSegment(a_mat, trange(f"{start_s:.3f}s", a_mat.duration), volume=1.08)
            script.add_segment(a_seg, t_nar)
        cursor_ms += int(n.get("duration", 15000))

    # 4) 转场音效轨：每个节点切换瞬间的低频雷达重音
    if len(node_start_sec_list) > 1 and sfx_path.exists():
        t_sfx = script.append_track(TrackSpec(TrackType.audio, name="node_transition_sfx"))
        sfx_mat = AudioMaterial(str(sfx_path.resolve()))
        for st_s in node_start_sec_list[1:]:
            script.add_segment(AudioSegment(sfx_mat, trange(f"{st_s:.3f}s", sfx_mat.duration), volume=sfx_vol), t_sfx)

    # 5) 氛围 BGM 轨：暗黑纪录片低频铺底
    if bgm_path.exists():
        t_bgm = script.append_track(TrackSpec(TrackType.audio, name="documentary_bgm"))
        bgm_mat = AudioMaterial(str(bgm_path.resolve()))
        bgm_dur = min(bgm_mat.duration, total_us)
        script.add_segment(AudioSegment(bgm_mat, trange(0, bgm_dur), volume=bgm_vol), t_bgm)

    # 6) 字幕轨：直接导入同步 subtitles.srt（自动置于安全区）
    srt_path = ep_dir / "subtitles.srt"
    if srt_path.exists():
        sub_y = 0.04 if aspect == "9:16" else -0.82
        style_ref = TextSegment(
            "参考样式",
            trange("0s", "1s"),
            style=TextStyle(size=9.5 if aspect == "9:16" else 8.0, bold=True, color=(0.97, 0.98, 0.99), align=1),
            border=TextBorder(color=(0.04, 0.05, 0.09), width=45.0),
            clip_settings=ClipSettings(transform_y=sub_y),
        )
        script.import_srt(str(srt_path.resolve()), track_name="subtitles", style_reference=style_ref)

    script.save()
    draft_dir = draft_root / draft_name
    print(f"[MODE-B DONE] 剪映多轨草稿已生成: {draft_dir}")
    if not is_live_jy:
        print("              提示：本机默认路径未检测到剪映专业版，已导出到 output/jianying_drafts/。")
        print("              若已安装剪映，可在 config.yaml 中填写 editor.jianying_draft_root，或直接把该文件夹拖入剪映草稿目录。")
    return draft_dir


def main() -> None:
    parser = argparse.ArgumentParser(description="《异常坐标》双模式自动剪辑（FFmpeg 直出 MP4 + 剪映草稿工程）")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="config.yaml 路径")
    parser.add_argument("--ep", type=str, default="ep01", help="期数编号或前缀（如 ep01）")
    parser.add_argument("--aspect", choices=["9:16", "16:9"], default=None, help="画幅规格（默认读取 config.yaml）")
    parser.add_argument("--mode", choices=["ffmpeg", "jianying", "both"], default=None, help="剪辑输出模式")
    parser.add_argument("--draft-root", type=str, default=None, help="手动指定剪映草稿箱目录")
    parser.add_argument("--skip-fetch-photos", action="store_true", help="跳过自动检查抓取考据旧照")
    args = parser.parse_args()

    cfg = load_config(args.config)
    episodes_root = resolve_path(cfg["project"]["episodes_dir"])
    output_dir = resolve_path(cfg["project"]["output_dir"])
    output_dir.mkdir(parents=True, exist_ok=True)

    aspect = args.aspect or cfg.get("recorder", {}).get("default_aspect", "9:16")
    mode = args.mode or cfg.get("editor", {}).get("default_mode", "both")
    ep_dir = find_episode_dir(episodes_root, args.ep)

    timeline_path = ep_dir / "timeline.json"
    if not timeline_path.exists():
        raise SystemExit(f"[ERROR] 缺少 timeline.json: {timeline_path}")
    data = json.loads(timeline_path.read_text(encoding="utf-8"))
    nodes = data["nodes"] if isinstance(data, dict) else data

    # 若尚未抓取考据图，自动调用 04_fetch_photos 逻辑补齐
    photos_manifest = ep_dir / "photos" / "manifest.json"
    if not args.skip_fetch_photos and not photos_manifest.exists():
        print("[AUTO] 检测到尚未抓取历史考据旧照，自动调用 Wikimedia Commons 抓取...")
        subprocess.run([sys.executable, str(PROJECT_ROOT / "scripts" / "04_fetch_photos.py"), "--ep", ep_dir.name], check=False)

    ffmpeg_exe = find_ffmpeg()
    base_mp4 = ensure_base_mp4(ep_dir, output_dir, aspect, cfg, ffmpeg_exe)
    total_sec = sum(float(n.get("duration", 15000)) / 1000.0 for n in nodes) + 2.0
    bgm_path, sfx_path = ensure_documentary_audio_assets(PROJECT_ROOT / "assets", total_sec)
    pip_items = collect_pip_items(ep_dir, nodes, cfg, aspect)
    print(f"[PIP] 已准备 {len(pip_items)} 张装裱考据画中画卡片。")

    if mode in ("ffmpeg", "both"):
        render_ffmpeg_final(ep_dir, base_mp4, nodes, pip_items, bgm_path, sfx_path, output_dir, aspect, cfg, ffmpeg_exe)

    if mode in ("jianying", "both"):
        export_jianying_draft(ep_dir, base_mp4, nodes, pip_items, bgm_path, sfx_path, aspect, cfg, args.draft_root)


if __name__ == "__main__":
    main()
