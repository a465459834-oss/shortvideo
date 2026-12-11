#!/usr/bin/env python3
"""
06_assemble_v2_cinema.py
《异常坐标》EP 01 V2 电影级成片总装流水线：
  - 将 5 段 1080×1920 逐帧无损 3D 地图镜头与 4 段全屏电影感真实实景影像 + 1 段定制暗黑风 35cm 钻头击穿地质剖面动画交替快切（共 12 个 3–7 秒高密度分镜）
  - 按 12 分镜差异化情绪节奏（语速/音高/戏剧停顿）生成解说，并在“55人零伤亡”反转前留出 0.45 秒绝对静音黑洞
  - 编排三幕悬疑纪录片配乐（96 BPM 钟表滴答 + D 小调低音大提琴铺底 + 高潮急促脉冲/水流呼啸 + 0.45s 骤停 + 温暖大提琴钢琴余韵 + 人声自动闪避）
  - 烧录安全区极简纪录片字幕，导出可直接发布的 ep01_lake_peigneur_v2_final.mp4
  - 同步导出剪映 V2 多轨精剪草稿（方便你后续随时用真人录音一键替换配音轨）

用法:
  python scripts/06_assemble_v2_cinema.py
"""

from __future__ import annotations

import asyncio
import json
import math
import os
import re
import shutil
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EP_DIR = PROJECT_ROOT / "data" / "episodes" / "ep01_lake_peigneur"
SHOTS_3D_DIR = PROJECT_ROOT / "output" / "ep01_lake_peigneur_3d_shots_9x16"
ARCHIVAL_DIR = EP_DIR / "archival_v2"
WORK_DIR = EP_DIR / "_v2_cinema_build"
OUTPUT_DIR = PROJECT_ROOT / "output"

W, H, FPS = 1080, 1920, 30
SR = 44100


def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (
        [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\arialbd.ttf"]
        if bold
        else [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\consola.ttf"]
    )
    for c in candidates:
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


# =============================================================================
# 12 分镜情绪导演表（严格对齐 storyboard_v2.md）
# =============================================================================
BEATS: List[Dict[str, Any]] = [
    {
        "id": "s01_hook_dive",
        "source": "3d",
        "clip": "shot_01_gulf_dive.mp4",
        "trim": (0.0, 5.0),
        "text": "如果我告诉你，一个平均水深只有三米、比你家客厅还浅的湖，在三小时内凭空蒸发……",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+12%",
        "pitch": "-4Hz",
        "pre_pause": 0.25,
        "post_pause": 0.28,
        "boom": True,
    },
    {
        "id": "s02_hook_vortex",
        "source": "photo",
        "file": "03_vortex_water.jpg",
        "crop_focus": (0.62, 0.72),  # 精准放大聚焦右侧湖面巨型黑洞漩涡
        "zoom_range": (1.18, 1.34),
        "badge": "VISUAL // 巨型湖面漏斗漩涡原理示意",
        "text": "不仅一口吞掉十一艘货船，还硬生生把通往大海的运河逼得……倒流，你会信吗？",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+6%",
        "pitch": "-6Hz",
        "pre_pause": 0.10,
        "post_pause": 0.42,
        "boom": True,
    },
    {
        "id": "s03_3d_reveal",
        "source": "3d",
        "clip": "shot_02_rig_orbit.mp4",
        "trim": (0.0, 2.9),
        "text": "这不是科幻片，而是 1980 年真实发生在美国路易斯安那州的佩尼厄湖事件。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+10%",
        "pitch": "-3Hz",
        "pre_pause": 0.12,
        "post_pause": 0.25,
        "boom": False,
    },
    {
        "id": "s04_salt_mine",
        "source": "photo",
        "file": "01_salt_mine.jpg",
        "crop_focus": (0.50, 0.48),
        "zoom_range": (1.02, 1.15),
        "badge": "REAL ARCHIVE // 地下巨型岩盐矿巷道实景",
        "text": "很少有人知道，这片浅水湖正下方，藏着一座开采数十年的地下巨型盐矿，就像一块被掏空的巨型蜂巢。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+8%",
        "pitch": "-5Hz",
        "pre_pause": 0.12,
        "post_pause": 0.30,
        "boom": False,
    },
    {
        "id": "s05_oil_rig",
        "source": "photo",
        "file": "02_oil_rig.jpg",
        "crop_focus": (0.52, 0.46),
        "zoom_range": (1.04, 1.17),
        "badge": "ARCHIVE // 墨西哥湾水上石油勘探钻井平台",
        "text": "当天清晨，湖面上的石油钻井队打算打一口勘探井。可一次低级的三角坐标换算失误，让一根直径只有三十五厘米的钻头……",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+11%",
        "pitch": "-3Hz",
        "pre_pause": 0.10,
        "post_pause": 0.22,
        "boom": False,
    },
    {
        "id": "s06_drill_impact",
        "source": "cross_section",
        "badge": "GEOLOGY // 35CM 钻头击穿地下 -374M 盐矿顶板",
        "text": "精准戳进了地下四百米的盐矿顶板！",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+18%",
        "pitch": "-1Hz",
        "pre_pause": 0.06,
        "post_pause": 0.35,
        "boom": True,
    },
    {
        "id": "s07_3d_vortex",
        "source": "3d",
        "clip": "shot_03_vortex_pull.mp4",
        "trim": (0.0, 5.5),
        "text": "三十五厘米听起来很小，但别忘了，下面是盐。高压淡水灌进极易溶水的岩盐层，矿柱像方糖一样在几分钟内化开。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+15%",
        "pitch": "-2Hz",
        "pre_pause": 0.10,
        "post_pause": 0.22,
        "boom": False,
    },
    {
        "id": "s08_bathtub_vortex",
        "source": "photo",
        "file": "03_vortex_water.jpg",
        "crop_focus": (0.64, 0.78),
        "zoom_range": (1.26, 1.44),
        "badge": "COLLAPSE // 百米漩涡吞噬 11 艘驳船与钻塔",
        "text": "整座湖瞬间变成拔掉塞子的巨型浴缸。五百万美元钻塔、十一艘驳船、甚至半座植物园，全被上百米宽的漩涡拖进地底。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+17%",
        "pitch": "-2Hz",
        "pre_pause": 0.08,
        "post_pause": 0.25,
        "boom": True,
    },
    {
        "id": "s09_3d_canal_reverse",
        "source": "3d",
        "clip": "shot_04_canal_reverse.mp4",
        "trim": (0.0, 5.5),
        "text": "更离谱的是，抽空的湖盆制造出惊人落差。原本流向墨西哥湾的运河竟然调转方向疯狂倒灌，在湖口砸出五十米高的临时瀑布！",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+16%",
        "pitch": "-1Hz",
        "pre_pause": 0.10,
        "post_pause": 0.22,
        "boom": True,
    },
    {
        "id": "s10_geyser_plume",
        "source": "photo",
        "file": "04_geyser_plume.jpg",
        "crop_focus": (0.65, 0.45),
        "zoom_range": (1.06, 1.20),
        "badge": "PRESSURE // 地下压缩空气冲出 120 米气柱",
        "text": "被海水挤出来的地下高压空气，甚至化作一百二十米高的气柱直冲云霄。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+12%",
        "pitch": "-3Hz",
        "pre_pause": 0.08,
        "post_pause": 0.48,  # 为反转前的 0.45s 绝对静音黑洞留足呼吸！
        "boom": False,
    },
    {
        "id": "s11_twist_abyss",
        "source": "3d",
        "clip": "shot_05_abyss_reveal.mp4",
        "trim": (0.0, 3.6),
        "text": "两天后，水流终于停了。三米浅湖，永久变成六十米深渊。可最不可思议的是……井下五十名矿工与湖面工作人员靠着有序撤离，全部生还，无一人遇难。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+3%",
        "pitch": "-5Hz",
        "pre_pause": 0.22,
        "post_pause": 0.38,
        "boom": False,
        "is_twist_start": True,
    },
    {
        "id": "s12_outro",
        "source": "3d",
        "clip": "shot_05_abyss_reveal.mp4",
        "trim": (3.2, 5.5),
        "text": "人类只算错了一个小数点，大自然就亲手重绘了这片土地。关注我，下一个异常坐标见。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+5%",
        "pitch": "-4Hz",
        "pre_pause": 0.10,
        "post_pause": 0.85,
        "boom": False,
    },
]


# =============================================================================
# 1. 情绪分段配音合成与精准时长测量
# =============================================================================
async def _tts_one(text: str, out_mp3: Path, voice: str, rate: str, pitch: str) -> None:
    import edge_tts

    comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await comm.save(str(out_mp3))


def probe_mp3_sec(mp3_path: Path) -> float:
    from mutagen.mp3 import MP3

    return float(MP3(str(mp3_path)).info.length)


def generate_beat_voices(audio_dir: Path) -> List[Dict[str, Any]]:
    audio_dir.mkdir(parents=True, exist_ok=True)
    results: List[Dict[str, Any]] = []
    cursor = 0.0

    print("[TTS-V2] 正在按 12 分镜差异化语速与音高合成情绪解说...", flush=True)
    for idx, beat in enumerate(BEATS, start=1):
        mp3_path = audio_dir / f"beat_{idx:02d}_{beat['id']}.mp3"
        asyncio.run(_tts_one(beat["text"], mp3_path, beat["voice"], beat["rate"], beat["pitch"]))
        speech_sec = probe_mp3_sec(mp3_path)
        pre = float(beat["pre_pause"])
        post = float(beat["post_pause"])
        total_sec = pre + speech_sec + post

        entry = dict(beat)
        entry["idx"] = idx
        entry["mp3"] = mp3_path
        entry["speech_sec"] = speech_sec
        entry["duration_sec"] = total_sec
        entry["start_sec"] = cursor
        entry["speech_start_sec"] = cursor + pre
        entry["speech_end_sec"] = cursor + pre + speech_sec
        entry["end_sec"] = cursor + total_sec
        results.append(entry)
        print(f"  -> S{idx:02d} [{beat['id']:<20}] {cursor:5.2f}s - {cursor+total_sec:5.2f}s (语速 {beat['rate']}, {speech_sec:.2f}s)", flush=True)
        cursor += total_sec

    print(f"[TTS-V2] 12 分镜总时长: {cursor:.2f} 秒", flush=True)
    return results


# =============================================================================
# 2. 视觉分镜渲染：全屏 Ken Burns 实景摄影 + 暗黑风 35cm 钻头击穿地质剖面动画 + 3D 镜头适配
# =============================================================================
def create_vignette_mask(w: int, h: int) -> Image.Image:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx - w * 0.5) / (w * 0.55)
    ny = (yy - h * 0.48) / (h * 0.55)
    dist = np.sqrt(nx * nx + ny * ny)
    vign = np.clip((dist - 0.55) * 1.15, 0.0, 0.85)
    # 顶部和底部加电影压暗，保证文字与 HUD 清晰
    top_fade = np.clip((h * 0.24 - yy) / (h * 0.24), 0.0, 0.72)
    bot_fade = np.clip((yy - h * 0.66) / (h * 0.34), 0.0, 0.84)
    alpha = np.clip(np.maximum(vign, np.maximum(top_fade, bot_fade)), 0.0, 0.88)
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[:, :, 0] = 5
    rgba[:, :, 1] = 8
    rgba[:, :, 2] = 15
    rgba[:, :, 3] = (alpha * 255).astype(np.uint8)
    return Image.fromarray(rgba, mode="RGBA")


VIGNETTE_IMG = create_vignette_mask(W, H)


def draw_cinema_badge(img_rgba: Image.Image, badge_text: str) -> None:
    if not badge_text:
        return
    draw = ImageDraw.Draw(img_rgba)
    font = load_font(22, bold=True)
    bx, by = 48, 174
    bbox = draw.textbbox((0, 0), badge_text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 18, 11
    draw.rounded_rectangle(
        [bx, by, bx + tw + pad_x * 2 + 12, by + th + pad_y * 2],
        radius=6,
        fill=(6, 10, 18, 195),
        outline=(148, 163, 184, 70),
        width=1,
    )
    draw.rectangle([bx, by, bx + 5, by + th + pad_y * 2], fill=(239, 68, 68, 255))
    draw.text((bx + pad_x + 6, by + pad_y - 2), badge_text, fill=(248, 250, 252, 240), font=font)


def render_photo_ken_burns(beat: Dict[str, Any], out_mp4: Path, ffmpeg_exe: str) -> Path:
    """将真实高分辨率摄影图做电影暗黑调色 + 丝滑 30fps Ken Burns 慢推缩放，输出全屏 1080×1920 MP4。"""
    src_path = ARCHIVAL_DIR / beat["file"]
    dur = float(beat["duration_sec"])
    n_frames = max(15, int(round(dur * FPS)))
    z0, z1 = beat.get("zoom_range", (1.04, 1.16))
    fx, fy = beat.get("crop_focus", (0.5, 0.5))
    badge = beat.get("badge", "")

    with Image.open(src_path) as im:
        base = ImageOps.exif_transpose(im).convert("RGB")
        # 电影冷青暗黑调色，与 3D 地图无缝衔接
        base = ImageEnhance.Color(base).enhance(0.76)
        base = ImageEnhance.Contrast(base).enhance(1.16)
        base = ImageEnhance.Brightness(base).enhance(0.84)

    # 先按 9:16 封面比例放大底图至 1.6x 方便无损子像素裁切推近
    src_w, src_h = base.size
    target_ratio = W / float(H)
    if src_w / float(src_h) > target_ratio:
        crop_h0 = src_h
        crop_w0 = src_h * target_ratio
    else:
        crop_w0 = src_w
        crop_h0 = src_w / target_ratio

    frames_dir = WORK_DIR / f"_frames_{beat['id']}"
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    try:
        for i in range(n_frames):
            t = i / float(max(1, n_frames - 1))
            # 平滑 S 曲线微推
            z = z0 + (z1 - z0) * t
            cw = crop_w0 / z
            ch = crop_h0 / z
            cx = max(cw / 2.0, min(src_w - cw / 2.0, src_w * fx))
            cy = max(ch / 2.0, min(src_h - ch / 2.0, src_h * fy))
            box = (cx - cw / 2.0, cy - ch / 2.0, cx + cw / 2.0, cy + ch / 2.0)
            frame = base.crop(box).resize((W, H), Image.Resampling.LANCZOS).convert("RGBA")
            frame.alpha_composite(VIGNETTE_IMG)
            draw_cinema_badge(frame, badge)
            frame.convert("RGB").save(frames_dir / f"f_{i+1:04d}.jpg", quality=95)

        subprocess.run(
            [
                ffmpeg_exe,
                "-y",
                "-framerate",
                str(FPS),
                "-i",
                str(frames_dir / "f_%04d.jpg"),
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "16",
                "-pix_fmt",
                "yuv420p",
                str(out_mp4),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    finally:
        shutil.rmtree(frames_dir, ignore_errors=True)

    return out_mp4


def render_cross_section_impact(beat: Dict[str, Any], out_mp4: Path, ffmpeg_exe: str) -> Path:
    """定制暗黑纪录片风动画分镜：35cm 钻头从 3m 浅湖直刺地下 -374m 盐矿顶板并引爆裂纹冲击！"""
    dur = float(beat["duration_sec"])
    n_frames = max(15, int(round(dur * FPS)))
    frames_dir = WORK_DIR / f"_frames_{beat['id']}"
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    f_big = load_font(54, bold=True)
    f_med = load_font(28, bold=True)
    f_sm = load_font(22, bold=False)

    try:
        for i in range(n_frames):
            t = i / float(max(1, n_frames - 1))
            img = Image.new("RGBA", (W, H), (6, 10, 18, 255))
            draw = ImageDraw.Draw(img)

            # 细密工程网格背景
            for gx in range(0, W, 60):
                draw.line([(gx, 0), (gx, H)], fill=(30, 41, 59, 65), width=1)
            for gy in range(0, H, 60):
                draw.line([(0, gy), (W, gy)], fill=(30, 41, 59, 65), width=1)

            # 冲击瞬间轻微镜头震动（t > 0.52）
            shake_x, shake_y = 0, 0
            if 0.50 <= t <= 0.85:
                mag = 12 * math.exp(-8.0 * (t - 0.50))
                shake_x = int(math.sin(t * 140) * mag)
                shake_y = int(math.cos(t * 175) * mag)

            # 1) 佩尼厄湖 3 米浅水层（y = 430..500）
            lake_y1, lake_y2 = 430 + shake_y, 505 + shake_y
            draw.rectangle([0, lake_y1, W, lake_y2], fill=(14, 74, 110, 220))
            draw.line([(0, lake_y1), (W, lake_y1)], fill=(56, 189, 248, 240), width=4)
            draw.text((70 + shake_x, lake_y1 - 44), "佩尼厄湖 // 初始水深仅 3.0m", fill=(125, 211, 252, 240), font=f_med)

            # 湖面钻塔剪影
            rx = W // 2 + shake_x
            draw.polygon([(rx - 52, lake_y1), (rx + 52, lake_y1), (rx + 18, lake_y1 - 110), (rx - 18, lake_y1 - 110)], outline=(248, 250, 252, 220), width=3)
            draw.line([(rx - 38, lake_y1 - 40), (rx + 38, lake_y1 - 40)], fill=(248, 250, 252, 180), width=2)

            # 2) 中间沉积泥岩层（y = 505..1060）
            draw.rectangle([0, lake_y2, W, 1060 + shake_y], fill=(15, 22, 34, 245))
            for sy in (650, 800, 940):
                draw.line([(0, sy + shake_y), (W, sy + shake_y)], fill=(51, 65, 85, 110), width=2)
            draw.text((70 + shake_x, 760 + shake_y), "湖底沉积岩层（约 370 米）", fill=(148, 163, 184, 190), font=f_sm)

            # 3) 地下 -400m 钻石水晶盐矿巨型蜂巢巷道（y = 1060..1460）
            mine_top = 1060 + shake_y
            draw.rectangle([0, mine_top, W, 1480 + shake_y], fill=(24, 29, 44, 255))
            draw.line([(0, mine_top), (W, mine_top)], fill=(245, 158, 11, 235), width=4)
            # 镂空矿洞巷道柱体
            for col in range(4):
                cx1 = 96 + col * 235 + shake_x
                draw.rounded_rectangle([cx1, mine_top + 48, cx1 + 175, mine_top + 220], radius=10, fill=(6, 9, 16, 255), outline=(245, 158, 11, 130), width=2)
                draw.rounded_rectangle([cx1, mine_top + 255, cx1 + 175, mine_top + 380], radius=10, fill=(6, 9, 16, 255), outline=(245, 158, 11, 100), width=2)
            draw.text((70 + shake_x, mine_top - 42), "地下 -400m 钻石水晶盐矿顶板（高可溶岩盐）", fill=(251, 191, 36, 245), font=f_med)

            # 4) 动态下刺的 35cm 红色钻杆（t: 0.0 -> 0.52 极速刺穿顶板！）
            drill_prog = min(1.0, t / 0.52)
            drill_y = int(lake_y1 + (mine_top + 78 - lake_y1) * (1 - (1 - drill_prog) ** 2))
            # 钻杆发光外晕 + 锐利红芯
            draw.line([(rx, lake_y1 - 80), (rx, drill_y)], fill=(239, 68, 68, 110), width=18)
            draw.line([(rx, lake_y1 - 80), (rx, drill_y)], fill=(254, 202, 202, 255), width=6)
            draw.polygon([(rx - 14, drill_y - 20), (rx + 14, drill_y - 20), (rx, drill_y + 14)], fill=(239, 68, 68, 255))
            draw.text((rx + 28, min(drill_y - 20, 960)), "35cm 钻头", fill=(252, 165, 165, 255), font=f_med)

            # 5) 击穿瞬间冲击波 + 淡水灌入裂纹（t >= 0.50）
            if t >= 0.50:
                p_imp = min(1.0, (t - 0.50) / 0.50)
                for r_mul, a_val in ((1.0, 220), (1.7, 130), (2.5, 70)):
                    rad = int((30 + p_imp * 180) * r_mul)
                    draw.ellipse([rx - rad, mine_top + 10 - rad, rx + rad, mine_top + 10 + rad], outline=(239, 68, 68, int(a_val * (1 - p_imp * 0.55))), width=4)
                # 裂纹折线
                cracks = [
                    [(rx, mine_top + 8), (rx - 65, mine_top + 52), (rx - 120, mine_top + 38)],
                    [(rx, mine_top + 8), (rx + 78, mine_top + 48), (rx + 145, mine_top + 95)],
                    [(rx, mine_top + 8), (rx - 30, mine_top + 115), (rx + 22, mine_top + 175)],
                ]
                for c_pts in cracks:
                    draw.line(c_pts, fill=(254, 226, 226, 240), width=4)

                # 核心冲击大字
                banner = "击穿盐矿顶板  -374m"
                bb = draw.textbbox((0, 0), banner, font=f_big)
                bw = bb[2] - bb[0]
                draw.rounded_rectangle([(W - bw) // 2 - 34, 245, (W + bw) // 2 + 34, 330], radius=10, fill=(127, 29, 29, 225), outline=(239, 68, 68, 255), width=2)
                draw.text(((W - bw) // 2, 256), banner, fill=(255, 255, 255, 255), font=f_big)

            draw_cinema_badge(img, beat.get("badge", ""))
            img.convert("RGB").save(frames_dir / f"f_{i+1:04d}.jpg", quality=95)

        subprocess.run(
            [
                ffmpeg_exe,
                "-y",
                "-framerate",
                str(FPS),
                "-i",
                str(frames_dir / "f_%04d.jpg"),
                "-c:v",
                "libx264",
                "-preset",
                "fast",
                "-crf",
                "16",
                "-pix_fmt",
                "yuv420p",
                str(out_mp4),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    finally:
        shutil.rmtree(frames_dir, ignore_errors=True)

    return out_mp4


def prepare_3d_clip_segment(beat: Dict[str, Any], out_mp4: Path, ffmpeg_exe: str) -> Path:
    """将 3D 无损高清镜头按需截取并丝滑变速对齐分镜时长（全程运动不停顿）。"""
    src = SHOTS_3D_DIR / beat["clip"]
    t0, t1 = beat["trim"]
    src_dur = max(0.5, t1 - t0)
    target_dur = float(beat["duration_sec"])
    pts_factor = target_dur / src_dur

    subprocess.run(
        [
            ffmpeg_exe,
            "-y",
            "-ss",
            f"{t0:.3f}",
            "-t",
            f"{src_dur:.3f}",
            "-i",
            str(src),
            "-vf",
            f"setpts={pts_factor:.5f}*PTS,fps={FPS},scale={W}:{H},setsar=1",
            "-t",
            f"{target_dur:.3f}",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "15",
            "-pix_fmt",
            "yuv420p",
            str(out_mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return out_mp4


# =============================================================================
# 3. 三幕悬疑纪录片配乐 + 0.45 秒静音黑洞 + 电影重音/水流音效合成
# =============================================================================
def write_wav_stereo(path: Path, left: np.ndarray, right: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    l_pcm = (np.clip(left, -0.96, 0.96) * 32767.0).astype(np.int16)
    r_pcm = (np.clip(right, -0.96, 0.96) * 32767.0).astype(np.int16)
    interleaved = np.column_stack((l_pcm, r_pcm)).ravel()
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(interleaved.tobytes())


def warm_cello_chord(t: np.ndarray, freqs: List[float], vibrato_hz: float = 4.6) -> np.ndarray:
    """用柔和奇偶谐波 + 缓慢揉弦合成温暖深沉的悬疑大提琴弦乐铺底（彻底告别生硬正弦嗡嗡声）。"""
    out = np.zeros_like(t, dtype=np.float32)
    vib = 1.0 + 0.0028 * np.sin(2.0 * np.pi * vibrato_hz * t)
    for f in freqs:
        phase = 2.0 * np.pi * np.cumsum(f * vib) / SR
        out += 0.55 * np.sin(phase)
        out += 0.24 * np.sin(2.0 * phase)
        out += 0.11 * np.sin(3.0 * phase)
        out += 0.05 * np.sin(4.0 * phase)
    return out / max(1, len(freqs))


def synthesize_3act_soundtrack(beats: List[Dict[str, Any]], out_wav: Path) -> Path:
    """
    合成真正匹配悬疑地理纪录片的三幕声景：
      - Act 1-2: 96 BPM 机械秒针滴答脉冲 + D 小调低音大提琴紧张和声
      - Act 3 Climax: 半拍加密紧张脉冲 + 滤噪水流暗涌
      - Twist Drop: 反转前 0.45 秒彻底抽空绝对静音（制造极大心理张力）
      - Resolution: 温暖克制的 D 大调大提琴 + 柔和钢琴泛音余韵
      - Impact Booms: 在关键视觉转折点精准打入低频电影重音
      - Auto-Ducking: 人声说话期间背景音乐自然闪避 -6dB，停顿时平滑回升
    """
    total_sec = beats[-1]["end_sec"]
    n_samples = int(math.ceil(total_sec * SR))
    t = np.arange(n_samples, dtype=np.float32) / SR

    twist_beat = next((b for b in beats if b.get("is_twist_start")), beats[-2])
    climax_start = beats[5]["start_sec"]  # S06 钻头击穿开始进入高潮
    silence_end = twist_beat["start_sec"] + 0.05
    silence_start = max(0.0, silence_end - 0.48)

    left = np.zeros(n_samples, dtype=np.float32)
    right = np.zeros(n_samples, dtype=np.float32)

    # 1) 弦乐和声层（每 4 秒切换一个 D 小调悬疑和弦；反转后转为温暖 D 大调）
    minor_prog = [
        [73.42, 110.00, 146.83, 174.61],  # Dm
        [58.27, 116.54, 146.83, 174.61],  # Bb
        [65.41, 98.00, 146.83, 196.00],   # Gm/C
        [55.00, 110.00, 138.59, 164.81],  # A7 tension
    ]
    major_res = [73.42, 110.00, 146.83, 185.00, 220.00]  # D major warm resolution

    chord_len_s = 4.0
    pos_s = 0.0
    c_idx = 0
    while pos_s < silence_start:
        end_s = min(silence_start, pos_s + chord_len_s)
        i0, i1 = int(pos_s * SR), int(end_s * SR)
        if i1 > i0:
            seg_t = np.arange(i1 - i0, dtype=np.float32) / SR
            pad = warm_cello_chord(seg_t, minor_prog[c_idx % len(minor_prog)])
            env = np.ones_like(seg_t)
            fade = min(int(0.35 * SR), len(env) // 3)
            env[:fade] *= np.linspace(0.0, 1.0, fade)
            env[-fade:] *= np.linspace(1.0, 0.0, fade)
            gain = 0.24 if pos_s < climax_start else 0.34
            left[i0:i1] += pad * env * gain
            right[i0:i1] += pad * env * gain
        pos_s = end_s
        c_idx += 1

    # 反转后温暖大提琴 + 柔和钢琴泛音余韵
    res_i0 = int(silence_end * SR)
    if res_i0 < n_samples:
        seg_t = np.arange(n_samples - res_i0, dtype=np.float32) / SR
        warm = warm_cello_chord(seg_t, major_res, vibrato_hz=4.0)
        env = np.ones_like(seg_t)
        fi = min(int(0.9 * SR), len(env) // 3)
        fo = min(int(1.8 * SR), len(env) // 2)
        env[:fi] *= np.linspace(0.0, 1.0, fi)
        env[-fo:] *= np.linspace(1.0, 0.0, fo)
        left[res_i0:] += warm * env * 0.26
        right[res_i0:] += warm * env * 0.26

        # 每 2.8 秒点缀一颗柔和温暖的 D 大调高音钢琴音（D5 / A4 / F#5）
        bell_notes = [293.66, 440.00, 369.99, 587.33]
        for k, note_f in enumerate(bell_notes):
            ns = res_i0 + int((0.4 + k * 2.8) * SR)
            nd = int(2.4 * SR)
            if ns + nd < n_samples:
                bt = np.arange(nd, dtype=np.float32) / SR
                piano = (0.65 * np.sin(2 * np.pi * note_f * bt) + 0.22 * np.sin(4 * np.pi * note_f * bt)) * np.exp(-2.1 * bt)
                atk = int(0.015 * SR)
                piano[:atk] *= np.linspace(0.0, 1.0, atk)
                left[ns : ns + nd] += piano * 0.14
                right[ns : ns + nd] += piano * 0.14

    # 2) 96 BPM 悬疑钟表滴答脉冲（高潮段加密为半拍，反转静音前戛然而止）
    bpm = 96.0
    beat_iv = 60.0 / bpm
    tick_t = 0.25
    step_num = 0
    while tick_t < silence_start - 0.12:
        in_climax = tick_t >= climax_start
        iv = beat_iv / 2.0 if in_climax else beat_iv
        idx0 = int(tick_t * SR)
        tdur = int(0.065 * SR)
        if idx0 + tdur < n_samples:
            tt = np.arange(tdur, dtype=np.float32) / SR
            is_accent = (step_num % 2 == 0)
            freq = 1650.0 if is_accent else 1220.0
            click = (
                np.sin(2 * np.pi * freq * tt) * np.exp(-68.0 * tt)
                + 0.45 * np.sin(2 * np.pi * 240.0 * tt) * np.exp(-42.0 * tt)
            )
            amp = (0.14 if is_accent else 0.085) * (1.22 if in_climax else 1.0)
            pan_l = 0.85 if is_accent else 0.55
            pan_r = 0.55 if is_accent else 0.85
            left[idx0 : idx0 + tdur] += click * amp * pan_l
            right[idx0 : idx0 + tdur] += click * amp * pan_r
        tick_t += iv
        step_num += 1

    # 3) 高潮段柔和低频水流呼啸暗涌（S07-S10，反转前切断）
    c_i0, c_i1 = int(climax_start * SR), int(silence_start * SR)
    if c_i1 > c_i0:
        rng = np.random.default_rng(1980)
        white = rng.standard_normal(c_i1 - c_i0).astype(np.float32)
        # 简单滑动平均低通滤波模拟深沉水声轰鸣
        kernel = np.ones(48, dtype=np.float32) / 48.0
        rumble = np.convolve(white, kernel, mode="same")
        r_env = np.linspace(0.25, 1.0, c_i1 - c_i0, dtype=np.float32)
        f_out = min(int(0.25 * SR), len(r_env) // 4)
        r_env[-f_out:] *= np.linspace(1.0, 0.0, f_out)
        left[c_i0:c_i1] += rumble * r_env * 0.16
        right[c_i0:c_i1] += rumble * r_env * 0.16

    # 4) 反转前 0.45s 绝对静音黑洞
    s_i0, s_i1 = int(silence_start * SR), int(silence_end * SR)
    if s_i1 > s_i0:
        left[s_i0:s_i1] = 0.0
        right[s_i0:s_i1] = 0.0

    # 5) 关键视觉转折点电影重音 Boom SFX
    for b in beats:
        if not b.get("boom"):
            continue
        idx0 = int(b["start_sec"] * SR)
        bdur = int(1.15 * SR)
        if idx0 + bdur < n_samples:
            bt = np.arange(bdur, dtype=np.float32) / SR
            f_sweep = 98.0 * np.exp(-3.8 * bt) + 34.0
            ph = 2.0 * np.pi * np.cumsum(f_sweep) / SR
            boom = 0.55 * np.sin(ph) * np.exp(-3.2 * bt) + 0.16 * np.sin(2 * np.pi * 190 * bt) * np.exp(-14.0 * bt)
            atk = int(0.01 * SR)
            boom[:atk] *= np.linspace(0.0, 1.0, atk)
            left[idx0 : idx0 + bdur] += boom * 0.52
            right[idx0 : idx0 + bdur] += boom * 0.52

    # 6) 人声自动闪避包络（人声开口时配乐柔和下压至 0.48，停顿时自然回升至 0.92）
    duck = np.full(n_samples, 0.92, dtype=np.float32)
    for b in beats:
        i0 = max(0, int(b["speech_start_sec"] * SR))
        i1 = min(n_samples, int(b["speech_end_sec"] * SR))
        duck[i0:i1] = 0.46
    # 平滑包络（约 140ms 过渡，零突兀感）
    smooth_k = np.ones(int(0.14 * SR), dtype=np.float32) / int(0.14 * SR)
    duck_smooth = np.convolve(duck, smooth_k, mode="same")
    left *= duck_smooth
    right *= duck_smooth

    write_wav_stereo(out_wav, left, right)
    print(f"[SCORE] 三幕悬疑纪录片配乐合成完成: {out_wav} (含 {silence_start:.2f}s–{silence_end:.2f}s 绝对静音反转)", flush=True)
    return out_wav


# =============================================================================
# 4. 字幕生成（SRT + ASS 安全区精排版）
# =============================================================================
def fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    h = ms // 3_600_000
    m = (ms % 3_600_000) // 60_000
    s = (ms % 60_000) // 1000
    r = ms % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{r:03d}"


def fmt_ass(sec: float) -> str:
    cs_tot = max(0, int(round(sec * 100)))
    h = cs_tot // 360_000
    m = (cs_tot % 360_000) // 6000
    s = (cs_tot % 6000) // 100
    cs = cs_tot % 100
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def split_clauses(text: str, max_len: int = 15) -> List[str]:
    parts = [p.strip() for p in re.split(r"[。！？!?，,……]+", text) if p.strip()]
    lines: List[str] = []
    for p in parts:
        if len(p) <= max_len:
            lines.append(p)
        else:
            for i in range(0, len(p), max_len):
                lines.append(p[i : i + max_len])
    return lines or [text.strip()]


def build_subtitles(beats: List[Dict[str, Any]], srt_path: Path, ass_path: Path) -> None:
    srt_blocks: List[str] = []
    ass_events: List[str] = []
    cue_i = 1

    for b in beats:
        lines = split_clauses(b["text"], max_len=15)
        total_chars = sum(len(x) for x in lines) or 1
        cur = b["speech_start_sec"]
        span = b["speech_sec"]
        for i, ln in enumerate(lines):
            end_t = b["speech_end_sec"] if i == len(lines) - 1 else min(b["speech_end_sec"], cur + span * (len(ln) / total_chars))
            srt_blocks.append(f"{cue_i}\n{fmt_srt(cur)} --> {fmt_srt(end_t)}\n{ln}\n")
            ass_events.append(f"Dialogue: 0,{fmt_ass(cur)},{fmt_ass(end_t)},CinemaSub,,0,0,0,,{ln}")
            cue_i += 1
            cur = end_t

    srt_path.write_text("\n".join(srt_blocks), encoding="utf-8")

    # 字幕置于下方安全区且位于左下紧凑遥测仪（bottom:404px + height:145px => 550px）正上方，100% 零重叠！
    ass_header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: CinemaSub,Microsoft YaHei,46,&H00FFFFFF,&H000000FF,&H00080C16,&H8804070D,1,0,0,0,100,100,1.5,0,1,3.5,1.8,2,72,72,585,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass_path.write_text(ass_header + "\n".join(ass_events) + "\n", encoding="utf-8")
    print(f"[SUB] 已生成 12 分镜对齐字幕: {srt_path} & {ass_path}", flush=True)


# =============================================================================
# 5. 剪映 V2 多轨草稿同步生成（方便随时替换为真人录音！）
# =============================================================================
def export_jianying_v2_draft(
    beats: List[Dict[str, Any]],
    clip_paths: List[Path],
    score_wav: Path,
    srt_path: Path,
) -> Path:
    import pyJianYingDraft as draft
    from pyJianYingDraft import (
        AudioMaterial,
        AudioSegment,
        ClipSettings,
        TextBorder,
        TextSegment,
        TextStyle,
        TrackSpec,
        TrackType,
        VideoMaterial,
        VideoSegment,
        trange,
    )

    draft_root = OUTPUT_DIR / "jianying_drafts"
    draft_root.mkdir(parents=True, exist_ok=True)
    draft_name = "异常坐标_EP01_V2电影精剪版"
    folder = draft.DraftFolder(str(draft_root))
    script = folder.create_draft(draft_name, W, H, fps=FPS, allow_replace=True)

    # 1) 主视频轨：12 段快切镜头（3D 地图 + 全屏历史摄影 + 地质剖面动画）
    t_vid = script.append_track(TrackSpec(TrackType.video, name="cinema_12shots"))
    v_cursor = 0.0
    for b, cpath in zip(beats, clip_paths):
        vmat = VideoMaterial(str(cpath.resolve()))
        seg_us = min(vmat.duration, int(round(b["duration_sec"] * 1_000_000)))
        script.add_segment(VideoSegment(vmat, trange(f"{v_cursor:.3f}s", seg_us)), t_vid)
        v_cursor += seg_us / 1_000_000.0

    # 2) 配音轨：12 段独立解说（可一键静音并拖入你的真人录音）
    t_nar = script.append_track(TrackSpec(TrackType.audio, name="voiceover_12beats"))
    for b in beats:
        amat = AudioMaterial(str(b["mp3"].resolve()))
        script.add_segment(AudioSegment(amat, trange(f"{b['speech_start_sec']:.3f}s", amat.duration), volume=1.15), t_nar)

    # 3) 三幕悬疑配乐与音效轨
    t_bgm = script.append_track(TrackSpec(TrackType.audio, name="3act_suspense_score"))
    bmat = AudioMaterial(str(score_wav.resolve()))
    script.add_segment(AudioSegment(bmat, trange(0, bmat.duration), volume=0.95), t_bgm)

    # 4) 字幕轨
    style_ref = TextSegment(
        "字幕参考",
        trange("0s", "1s"),
        style=TextStyle(size=9.5, bold=True, color=(1.0, 1.0, 1.0), align=1),
        border=TextBorder(color=(0.03, 0.05, 0.09), width=45.0),
        clip_settings=ClipSettings(transform_y=-0.38),
    )
    script.import_srt(str(srt_path.resolve()), track_name="subtitles_v2", style_reference=style_ref)
    script.save()
    out_dir = draft_root / draft_name
    print(f"[JIANYING-V2] 剪映 V2 多轨精剪草稿已生成: {out_dir}", flush=True)
    return out_dir


# =============================================================================
# 主流程
# =============================================================================
def main() -> None:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    ffmpeg_exe = find_ffmpeg()

    # Step 1: 12 分镜情绪配音
    beats = generate_beat_voices(WORK_DIR / "audio")

    # Step 2: 生成/适配全部 12 段视频镜头
    clips_dir = WORK_DIR / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    clip_paths: List[Path] = []
    print("\n[VIDEO-V2] 正在制作 12 段快切电影视觉镜头...", flush=True)
    for b in beats:
        out_c = clips_dir / f"{b['idx']:02d}_{b['id']}.mp4"
        if b["source"] == "3d":
            prepare_3d_clip_segment(b, out_c, ffmpeg_exe)
        elif b["source"] == "cross_section":
            render_cross_section_impact(b, out_c, ffmpeg_exe)
        else:
            render_photo_ken_burns(b, out_c, ffmpeg_exe)
        print(f"  -> [OK] {out_c.name} ({b['duration_sec']:.2f}s, {b['source']})", flush=True)
        clip_paths.append(out_c)

    # Step 3: 拼接无声视频母带
    concat_vid = WORK_DIR / "video_master_nosound.mp4"
    inputs: List[str] = []
    norm_filters: List[str] = []
    for i, cp in enumerate(clip_paths):
        inputs.extend(["-i", str(cp)])
        norm_filters.append(f"[{i}:v:0]fps={FPS},scale={W}:{H},setsar=1[v{i}]")
    v_labels = "".join(f"[v{i}]" for i in range(len(clip_paths)))
    fc_vid = ";".join(norm_filters) + f";{v_labels}concat=n={len(clip_paths)}:v=1:a=0[vout]"
    subprocess.run(
        [
            ffmpeg_exe,
            "-y",
            *inputs,
            "-filter_complex",
            fc_vid,
            "-map",
            "[vout]",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "15",
            "-pix_fmt",
            "yuv420p",
            str(concat_vid),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # Step 4: 合成三幕悬疑配乐 + 字幕
    score_wav = WORK_DIR / "soundtrack_3act.wav"
    synthesize_3act_soundtrack(beats, score_wav)

    srt_path = EP_DIR / "subtitles_v2.srt"
    ass_path = WORK_DIR / "subtitles_v2.ass"
    build_subtitles(beats, srt_path, ass_path)

    # Step 5: 混音（12 段情绪人声 + 三幕悬疑配乐）并烧录字幕输出最终 V2 成片！
    final_mp4 = OUTPUT_DIR / "ep01_lake_peigneur_v2_final.mp4"
    a_inputs: List[str] = ["-i", str(concat_vid), "-i", str(score_wav)]
    a_filters: List[str] = ["[1:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=0.92[score]"]
    mix_labels = ["[score]"]
    for i, b in enumerate(beats):
        in_idx = i + 2
        a_inputs.extend(["-i", str(b["mp3"])])
        delay_ms = int(round(b["speech_start_sec"] * 1000))
        lbl = f"[v{i}]"
        a_filters.append(f"[{in_idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,adelay={delay_ms}|{delay_ms},volume=1.18{lbl}")
        mix_labels.append(lbl)

    a_filters.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=longest:dropout_transition=0:normalize=0,"
        f"alimiter=limit=0.95[afinal]"
    )
    ass_esc = ass_path.resolve().as_posix().replace(":", r"\:").replace("'", r"\'")
    fc_final = f"[0:v]ass='{ass_esc}'[vfinal];" + ";".join(a_filters)

    print(f"\n[MASTER] 正在总装最终电影级成片 -> {final_mp4}", flush=True)
    proc = subprocess.run(
        [
            ffmpeg_exe,
            "-y",
            *a_inputs,
            "-filter_complex",
            fc_final,
            "-map",
            "[vfinal]",
            "-map",
            "[afinal]",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "16",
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
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        print(proc.stderr[-2000:])
        raise SystemExit(f"[ERROR] 最终总装失败: {proc.returncode}")

    size_mb = final_mp4.stat().st_size / (1024 * 1024)
    print(f"[DONE] V2 最终成片已导出: {final_mp4} ({size_mb:.1f} MB)", flush=True)

    # Step 6: 同步导出剪映 V2 多轨草稿
    export_jianying_v2_draft(beats, clip_paths, score_wav, srt_path)


if __name__ == "__main__":
    main()
