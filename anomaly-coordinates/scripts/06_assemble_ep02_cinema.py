#!/usr/bin/env python3
"""
06_assemble_ep02_cinema.py
《异常坐标》EP 02《1986 喀麦隆尼奥斯湖无声之夜》V2 电影级成片总装流水线
严格遵循 knowledge/production_playbook.md 全部规范：
  - 5 段 1080×1920 无损 3D 火山口与山谷等高线镜头
  - 5 段目测核验全屏实景摄影慢推（含 1986 USGS 锈红湖水旧照 + 真实湖底排气管 50m 喷泉实景！）
  - 1 段 S06 定制暗黑风物理剖面动效（208m 火山湖高压 CO2“开可乐瓶”式失压沸腾 + 100m 水柱 + 1.5倍密度气云翻越山口）
  - 12 分镜差异化情绪解说 + 三幕悬疑声景（96 BPM 滴答 + D 小调大提琴 + 0.48s 反转绝对静音黑洞 + 温暖 D 大调余韵 + 人声自动闪避）
  - 导出 ep02_lake_nyos_v2_final.mp4 + 同步剪映 V2 多轨草稿
"""

from __future__ import annotations

import asyncio
import math
import re
import shutil
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EP_DIR = PROJECT_ROOT / "data" / "episodes" / "ep02_lake_nyos"
SHOTS_3D_DIR = PROJECT_ROOT / "output" / "ep02_lake_nyos_3d_shots_9x16"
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
# EP 02 12 分镜情绪导演表（严格对齐 ep02_lake_nyos/storyboard_v2.md）
# =============================================================================
BEATS: List[Dict[str, Any]] = [
    {
        "id": "s01_crater_hook",
        "source": "3d",
        "clip": "shot_01_crater_dive.mp4",
        "trim": (0.0, 5.0),
        "text": "1986 年，非洲深山里的一座火山湖，在一夜之间，没有爆炸、没有火焰、甚至没有发出一声巨响……",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+11%",
        "pitch": "-5Hz",
        "pre_pause": 0.25,
        "post_pause": 0.25,
        "boom": True,
    },
    {
        "id": "s02_silent_crater",
        "source": "photo",
        "file": "01_nyos_crater.jpg",
        "crop_focus": (0.50, 0.54),
        "zoom_range": (1.04, 1.18),
        "badge": "VISUAL // 喀麦隆火山口湖深水地貌实景",
        "text": "却让山谷里整整四座村庄、一千七百多条生命，在一小时内悄无声息地彻底定格，甚至连屋里的油灯和炉灶都没倒。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+6%",
        "pitch": "-6Hz",
        "pre_pause": 0.10,
        "post_pause": 0.42,
        "boom": True,
    },
    {
        "id": "s03_3d_orbit",
        "source": "3d",
        "clip": "shot_02_lake_orbit.mp4",
        "trim": (0.0, 2.8),
        "text": "当山坡高处的幸存者天亮醒来时，只看到一个无法解释的怪象：原本清澈蔚蓝的湖水，竟然一夜变成了铁锈红色。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+10%",
        "pitch": "-3Hz",
        "pre_pause": 0.12,
        "post_pause": 0.25,
        "boom": False,
    },
    {
        "id": "s04_1986_red_lake",
        "source": "photo",
        "file": "02_nyos_1986_red.jpg",
        "crop_focus": (0.48, 0.52),
        "zoom_range": (1.06, 1.22),
        "badge": "REAL ARCHIVE // 1986 USGS 尼奥斯湖变锈红与 25m 巨浪冲刷岸线",
        "text": "没有火山灰，没有毒气味，高处的人安然无恙，低洼山谷却彻底沉寂。凶手，到底藏在哪里？",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+7%",
        "pitch": "-5Hz",
        "pre_pause": 0.10,
        "post_pause": 0.35,
        "boom": False,
    },
    {
        "id": "s05_3d_magma_trap",
        "source": "3d",
        "clip": "shot_02_lake_orbit.mp4",
        "trim": (2.5, 5.5),
        "text": "地质学家潜入两百米深的湖底才揭开真相：尼奥斯湖下面连着活跃岩浆，数百年来，巨量二氧化碳源源不断渗入冰冷湖底，被二十倍大气压死死锁在水下。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+12%",
        "pitch": "-3Hz",
        "pre_pause": 0.10,
        "post_pause": 0.22,
        "boom": False,
    },
    {
        "id": "s06_soda_eruption_fx",
        "source": "cross_section",
        "badge": "PHYSICS // 湖底喷发机制 · 20 倍水压失衡瞬间沸腾",
        "text": "它就像一瓶被摇晃了几个世纪的巨型碳酸饮料！1986 年 8 月 21 日深夜，一次不起眼的山体滑坡，突然拧开了瓶盖！",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+17%",
        "pitch": "-1Hz",
        "pre_pause": 0.08,
        "post_pause": 0.32,
        "boom": True,
    },
    {
        "id": "s07_3d_eruption_rings",
        "source": "3d",
        "clip": "shot_03_eruption_rings.mp4",
        "trim": (0.0, 5.5),
        "text": "数十万吨高浓度二氧化碳瞬间从湖底沸腾喷发，把湖水顶起近百米高，掀起二十五米巨浪，顺带把富含铁质的深层湖水翻上水面氧化变红。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+15%",
        "pitch": "-2Hz",
        "pre_pause": 0.10,
        "post_pause": 0.22,
        "boom": False,
    },
    {
        "id": "s08_mist_valley",
        "source": "photo",
        "file": "03_mist_valley.jpg",
        "crop_focus": (0.45, 0.50),
        "zoom_range": (1.06, 1.22),
        "badge": "VISUAL // 1.5 倍空气密度 · 隐形气云贴地滑下峡谷",
        "text": "但真正致命的不是水浪，而是紧随其后的一团隐形气云。二氧化碳比空气重一点五倍，它不会飘向天空，而是像洪水一样紧紧贴着地面……",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+14%",
        "pitch": "-3Hz",
        "pre_pause": 0.08,
        "post_pause": 0.22,
        "boom": True,
    },
    {
        "id": "s09_3d_valley_plume",
        "source": "3d",
        "clip": "shot_04_valley_plume.mp4",
        "trim": (0.0, 5.5),
        "text": "以每小时五十公里的速度，顺着山谷等高线无声倾泻出整整二十五公里！低洼村落的氧气被瞬间排空，只有高处山脊的人侥幸逃过一劫。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+16%",
        "pitch": "-1Hz",
        "pre_pause": 0.08,
        "post_pause": 0.22,
        "boom": True,
    },
    {
        "id": "s10_cameroon_hills",
        "source": "photo",
        "file": "04_valley_village.jpg",
        "crop_focus": (0.50, 0.52),
        "zoom_range": (1.05, 1.18),
        "badge": "REAL ARCHIVE // 喀麦隆西北部火山高原与山脊村落",
        "text": "灾难之后，科学家检测湖水却惊出一身冷汗：湖底的岩浆还在持续放气，这颗定时炸弹，正在重新蓄满。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+10%",
        "pitch": "-4Hz",
        "pre_pause": 0.10,
        "post_pause": 0.48,  # 反转前 0.48s 绝对静音黑洞
        "boom": False,
    },
    {
        "id": "s11_twist_degas_pipe",
        "source": "photo",
        "file": "05_degas_fountain.jpg",
        "crop_focus": (0.40, 0.50),
        "zoom_range": (1.04, 1.18),
        "badge": "REAL ARCHIVE // 尼奥斯湖底无电虹吸排气管 · 50m 白色喷泉",
        "text": "怎么拆除一颗装在两百米深湖底的炸弹？人类想出了一个极简却天才的办法：直接往湖底插进三根两百米长的巨型吸管。不用一滴电，靠气压差自己把底部的二氧化碳抽上天空，化作常年喷涌的五十米白色喷泉。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+4%",
        "pitch": "-4Hz",
        "pre_pause": 0.20,
        "post_pause": 0.35,
        "boom": False,
        "is_twist_start": True,
    },
    {
        "id": "s12_3d_outro",
        "source": "3d",
        "clip": "shot_05_degas_pipes.mp4",
        "trim": (0.0, 5.5),
        "text": "如今，湖底八成以上的积气已被安全排空。人类没能关掉地底的火山，却用几根管子，给大自然装上了一枚安全阀。关注我，下一个异常坐标见。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+5%",
        "pitch": "-4Hz",
        "pre_pause": 0.10,
        "post_pause": 0.85,
        "boom": False,
    },
]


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
    print("[TTS-EP02] 正在按 12 分镜差异化情绪节奏合成解说...", flush=True)
    for idx, beat in enumerate(BEATS, start=1):
        mp3_path = audio_dir / f"beat_{idx:02d}_{beat['id']}.mp3"
        asyncio.run(_tts_one(beat["text"], mp3_path, beat["voice"], beat["rate"], beat["pitch"]))
        speech_sec = probe_mp3_sec(mp3_path)
        pre, post = float(beat["pre_pause"]), float(beat["post_pause"])
        total_sec = pre + speech_sec + post
        entry = dict(beat)
        entry.update(
            {
                "idx": idx,
                "mp3": mp3_path,
                "speech_sec": speech_sec,
                "duration_sec": total_sec,
                "start_sec": cursor,
                "speech_start_sec": cursor + pre,
                "speech_end_sec": cursor + pre + speech_sec,
                "end_sec": cursor + total_sec,
            }
        )
        results.append(entry)
        print(f"  -> S{idx:02d} [{beat['id']:<22}] {cursor:5.2f}s - {cursor+total_sec:5.2f}s ({beat['rate']}, {speech_sec:.2f}s)", flush=True)
        cursor += total_sec
    print(f"[TTS-EP02] 12 分镜总时长: {cursor:.2f} 秒", flush=True)
    return results


def create_vignette_mask(w: int, h: int) -> Image.Image:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx - w * 0.5) / (w * 0.55)
    ny = (yy - h * 0.48) / (h * 0.55)
    dist = np.sqrt(nx * nx + ny * ny)
    vign = np.clip((dist - 0.55) * 1.15, 0.0, 0.85)
    top_fade = np.clip((h * 0.24 - yy) / (h * 0.24), 0.0, 0.72)
    bot_fade = np.clip((yy - h * 0.66) / (h * 0.34), 0.0, 0.84)
    alpha = np.clip(np.maximum(vign, np.maximum(top_fade, bot_fade)), 0.0, 0.88)
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[:, :, 0], rgba[:, :, 1], rgba[:, :, 2] = 5, 8, 15
    rgba[:, :, 3] = (alpha * 255).astype(np.uint8)
    return Image.fromarray(rgba, mode="RGBA")


VIGNETTE_IMG = create_vignette_mask(W, H)


def draw_cinema_badge(img_rgba: Image.Image, badge_text: str) -> None:
    if not badge_text:
        return
    draw = ImageDraw.Draw(img_rgba)
    font = load_font(21, bold=True)
    bx, by = 46, 174
    bbox = draw.textbbox((0, 0), badge_text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad_x, pad_y = 16, 11
    draw.rounded_rectangle(
        [bx, by, min(W - 40, bx + tw + pad_x * 2 + 12), by + th + pad_y * 2],
        radius=6,
        fill=(6, 10, 18, 200),
        outline=(148, 163, 184, 72),
        width=1,
    )
    draw.rectangle([bx, by, bx + 5, by + th + pad_y * 2], fill=(239, 68, 68, 255))
    draw.text((bx + pad_x + 6, by + pad_y - 2), badge_text, fill=(248, 250, 252, 242), font=font)


def render_photo_ken_burns(beat: Dict[str, Any], out_mp4: Path, ffmpeg_exe: str) -> Path:
    src_path = ARCHIVAL_DIR / beat["file"]
    dur = float(beat["duration_sec"])
    n_frames = max(15, int(round(dur * FPS)))
    z0, z1 = beat.get("zoom_range", (1.04, 1.16))
    fx, fy = beat.get("crop_focus", (0.5, 0.5))
    badge = beat.get("badge", "")

    with Image.open(src_path) as im:
        base = ImageOps.exif_transpose(im).convert("RGB")
        base = ImageEnhance.Color(base).enhance(0.80)
        base = ImageEnhance.Contrast(base).enhance(1.16)
        base = ImageEnhance.Brightness(base).enhance(0.86)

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
            z = z0 + (z1 - z0) * t
            cw, ch = crop_w0 / z, crop_h0 / z
            cx = max(cw / 2.0, min(src_w - cw / 2.0, src_w * fx))
            cy = max(ch / 2.0, min(src_h - ch / 2.0, src_h * fy))
            frame = base.crop((cx - cw / 2.0, cy - ch / 2.0, cx + cw / 2.0, cy + ch / 2.0)).resize((W, H), Image.Resampling.LANCZOS).convert("RGBA")
            frame.alpha_composite(VIGNETTE_IMG)
            draw_cinema_badge(frame, badge)
            frame.convert("RGB").save(frames_dir / f"f_{i+1:04d}.jpg", quality=95)

        subprocess.run(
            [ffmpeg_exe, "-y", "-framerate", str(FPS), "-i", str(frames_dir / "f_%04d.jpg"), "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", str(out_mp4)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    finally:
        shutil.rmtree(frames_dir, ignore_errors=True)
    return out_mp4


def render_limnic_eruption_fx(beat: Dict[str, Any], out_mp4: Path, ffmpeg_exe: str) -> Path:
    """
    S06 定制暗黑风物理机制剖面动画：
    208m 火山口湖高压封存 CO₂ → 山体滑坡扰动打破水压平衡 → 如同拧开摇晃的巨型可乐瓶，
    高压气体沸腾喷出 100m 水柱并沿右侧山口向下贴地倾泻！
    """
    dur = float(beat["duration_sec"])
    n_frames = max(15, int(round(dur * FPS)))
    frames_dir = WORK_DIR / f"_frames_{beat['id']}"
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    f_big = load_font(52, bold=True)
    f_med = load_font(27, bold=True)
    f_sm = load_font(22, bold=False)

    rng = np.random.default_rng(1986)
    bubbles = [(float(rng.uniform(280, 740)), float(rng.uniform(0.0, 1.0)), float(rng.uniform(6, 16))) for _ in range(42)]

    try:
        for i in range(n_frames):
            t = i / float(max(1, n_frames - 1))
            img = Image.new("RGBA", (W, H), (6, 10, 18, 255))
            draw = ImageDraw.Draw(img)

            # 工程背景网格
            for gx in range(0, W, 60):
                draw.line([(gx, 0), (gx, H)], fill=(30, 41, 59, 62), width=1)
            for gy in range(0, H, 60):
                draw.line([(0, gy), (W, gy)], fill=(30, 41, 59, 62), width=1)

            # 喷发瞬间镜头微震（t >= 0.45）
            sx, sy = 0, 0
            if 0.45 <= t <= 0.88:
                mag = 13 * math.exp(-6.5 * (t - 0.45))
                sx = int(math.sin(t * 145) * mag)
                sy = int(math.cos(t * 170) * mag)

            # 1) 火山湖盆截面（倒梯形深盆 y = 660..1280，右侧为山谷斜坡！）
            water_y = 690 + sy
            bottom_y = 1280 + sy
            # 深水层
            draw.polygon([(190 + sx, water_y), (820 + sx, water_y), (710 + sx, bottom_y), (300 + sx, bottom_y)], fill=(12, 54, 88, 235))
            # 底层 20 倍高压 CO₂ 饱和区（琥珀红发光层）
            co2_top = 1090 + sy
            draw.polygon([(265 + sx, co2_top), (745 + sx, co2_top), (710 + sx, bottom_y), (300 + sx, bottom_y)], fill=(127, 29, 29, 225))
            draw.line([(265 + sx, co2_top), (745 + sx, co2_top)], fill=(245, 158, 11, 240), width=3)

            # 火山口两岸岩壁与右侧低洼山谷斜坡
            left_wall = [(0, 560 + sy), (160 + sx, 595 + sy), (300 + sx, bottom_y), (0, bottom_y + 260)]
            right_wall = [(820 + sx, 670 + sy), (885 + sx, 685 + sy), (W, 990 + sy), (W, bottom_y + 260), (710 + sx, bottom_y)]
            draw.polygon(left_wall, fill=(18, 25, 38, 255), outline=(71, 85, 105, 160))
            draw.polygon(right_wall, fill=(18, 25, 38, 255), outline=(71, 85, 105, 160))
            draw.rectangle([0, bottom_y, W, H], fill=(14, 19, 30, 255))

            # 底部岩浆热源发光纹
            draw.ellipse([260 + sx, bottom_y + 55, 760 + sx, bottom_y + 230], fill=(153, 27, 27, 175), outline=(239, 68, 68, 220), width=3)
            draw.text((360 + sx, bottom_y + 115), "地下活跃岩浆 · 持续渗出 CO2", fill=(254, 202, 202, 245), font=f_med)

            # 湖面水平线与深度标尺
            draw.line([(190 + sx, water_y), (820 + sx, water_y)], fill=(56, 189, 248, 240), width=4)
            draw.text((70 + sx, water_y - 135), "尼奥斯火山口湖 (水深 208m)", fill=(125, 211, 252, 240), font=f_med)

            # 2) 左侧山体滑坡碎石滚落触发扰动（t: 0.10 -> 0.48）
            if 0.08 <= t <= 0.65:
                lp = min(1.0, (t - 0.08) / 0.38)
                rock_x = int(145 + lp * 165) + sx
                rock_y = int(595 + lp * 465) + sy
                for drx, dry, rr in ((0, 0, 14), (-22, -18, 10), (18, -26, 9)):
                    draw.ellipse([rock_x + drx - rr, rock_y + dry - rr, rock_x + drx + rr, rock_y + dry + rr], fill=(148, 163, 184, 230))
                if t < 0.50:
                    draw.text((64 + sx, 810 + sy), "山体滑坡打破水压平衡", fill=(248, 113, 113, 240), font=f_sm)

            # 3) 失压沸腾喷发！半透明气柱叠加层（alpha_composite 防实心色块遮字）
            if t >= 0.42:
                ep = min(1.0, (t - 0.42) / 0.58)
                fx_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                fdraw = ImageDraw.Draw(fx_layer)

                plume_top_y = int(water_y - ep * 290)
                fdraw.rounded_rectangle([425 + sx, plume_top_y, 595 + sx, bottom_y - 10], radius=55, fill=(239, 68, 68, 52))
                fdraw.rounded_rectangle([460 + sx, plume_top_y + 12, 560 + sx, bottom_y - 10], radius=38, fill=(252, 165, 165, 68))
                for bx, phase, r in bubbles:
                    by = bottom_y - ((ep * 1.6 + phase) % 1.0) * (bottom_y - plume_top_y)
                    bx_cur = int(510 + (bx - 510) * (0.28 + 0.55 * ((by - plume_top_y) / max(1, bottom_y - plume_top_y)))) + sx
                    fdraw.ellipse([bx_cur - r, by - r, bx_cur + r, by + r], outline=(254, 226, 226, 225), fill=(239, 68, 68, 95), width=2)

                cloud_len = int(ep * 290)
                if cloud_len > 20:
                    pts = [
                        (790 + sx, water_y - 25),
                        (885 + sx, 645 + sy),
                        (min(W, 885 + cloud_len) + sx, int(685 + cloud_len * 1.12) + sy),
                        (min(W, 845 + cloud_len) + sx, int(745 + cloud_len * 1.05) + sy),
                        (855 + sx, 695 + sy),
                    ]
                    fdraw.polygon(pts, fill=(245, 158, 11, 130), outline=(253, 224, 71, 220))

                img.alpha_composite(fx_layer)
                draw = ImageDraw.Draw(img)
                if cloud_len > 20:
                    draw.text((735 + sx, 855 + sy), "1.5x 空气密度\n贴地沿山谷下沉", fill=(253, 224, 71, 245), font=f_sm)

                banner = "高压 CO2 失压沸腾 · 100m 喷泉"
                bb = draw.textbbox((0, 0), banner, font=f_big)
                bw = bb[2] - bb[0]
                draw.rounded_rectangle([(W - bw) // 2 - 28, 250, (W + bw) // 2 + 28, 336], radius=10, fill=(127, 29, 29, 230), outline=(239, 68, 68, 255), width=2)
                draw.text(((W - bw) // 2, 260), banner, fill=(255, 255, 255, 255), font=f_big)

            # 底层标注置于最上层确保永不被气泡遮挡
            draw.text((345 + sx, 1165 + sy), "20 倍水压高压封存层", fill=(253, 230, 138, 248), font=f_med)

            draw_cinema_badge(img, beat.get("badge", ""))
            img.convert("RGB").save(frames_dir / f"f_{i+1:04d}.jpg", quality=95)

        subprocess.run(
            [ffmpeg_exe, "-y", "-framerate", str(FPS), "-i", str(frames_dir / "f_%04d.jpg"), "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", str(out_mp4)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    finally:
        shutil.rmtree(frames_dir, ignore_errors=True)
    return out_mp4


def prepare_3d_clip_segment(beat: Dict[str, Any], out_mp4: Path, ffmpeg_exe: str) -> Path:
    src = SHOTS_3D_DIR / beat["clip"]
    t0, t1 = beat["trim"]
    src_dur = max(0.5, t1 - t0)
    target_dur = float(beat["duration_sec"])
    pts_factor = target_dur / src_dur
    subprocess.run(
        [
            ffmpeg_exe, "-y", "-ss", f"{t0:.3f}", "-t", f"{src_dur:.3f}", "-i", str(src),
            "-vf", f"setpts={pts_factor:.5f}*PTS,fps={FPS},scale={W}:{H},setsar=1",
            "-t", f"{target_dur:.3f}", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-pix_fmt", "yuv420p",
            str(out_mp4),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return out_mp4


def write_wav_stereo(path: Path, left: np.ndarray, right: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    l_pcm = (np.clip(left, -0.96, 0.96) * 32767.0).astype(np.int16)
    r_pcm = (np.clip(right, -0.96, 0.96) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.column_stack((l_pcm, r_pcm)).ravel().tobytes())


def warm_cello_chord(t: np.ndarray, freqs: List[float], vibrato_hz: float = 4.4) -> np.ndarray:
    out = np.zeros_like(t, dtype=np.float32)
    vib = 1.0 + 0.0028 * np.sin(2.0 * np.pi * vibrato_hz * t)
    for f in freqs:
        phase = 2.0 * np.pi * np.cumsum(f * vib) / SR
        out += 0.55 * np.sin(phase) + 0.24 * np.sin(2.0 * phase) + 0.11 * np.sin(3.0 * phase) + 0.05 * np.sin(4.0 * phase)
    return out / max(1, len(freqs))


def synthesize_3act_soundtrack(beats: List[Dict[str, Any]], out_wav: Path) -> Path:
    """三幕悬疑配乐（严格遵循知识库规范）：96 BPM 滴答 + D 小调大提琴 → 高潮山谷低频风啸 → 0.48s 绝对静音 → 温暖 D 大调余韵 + 人声自动闪避。"""
    total_sec = beats[-1]["end_sec"]
    n_samples = int(math.ceil(total_sec * SR))
    twist_beat = next((b for b in beats if b.get("is_twist_start")), beats[-2])
    climax_start = beats[5]["start_sec"]
    silence_end = twist_beat["start_sec"] + 0.05
    silence_start = max(0.0, silence_end - 0.48)

    left = np.zeros(n_samples, dtype=np.float32)
    right = np.zeros(n_samples, dtype=np.float32)

    minor_prog = [
        [73.42, 110.00, 146.83, 174.61],
        [58.27, 116.54, 146.83, 174.61],
        [65.41, 98.00, 146.83, 196.00],
        [55.00, 110.00, 138.59, 164.81],
    ]
    major_res = [73.42, 110.00, 146.83, 185.00, 220.00]

    pos_s, c_idx = 0.0, 0
    while pos_s < silence_start:
        end_s = min(silence_start, pos_s + 4.0)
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

    res_i0 = int(silence_end * SR)
    if res_i0 < n_samples:
        seg_t = np.arange(n_samples - res_i0, dtype=np.float32) / SR
        warm = warm_cello_chord(seg_t, major_res, vibrato_hz=4.0)
        env = np.ones_like(seg_t)
        fi, fo = min(int(0.9 * SR), len(env) // 3), min(int(1.8 * SR), len(env) // 2)
        env[:fi] *= np.linspace(0.0, 1.0, fi)
        env[-fo:] *= np.linspace(1.0, 0.0, fo)
        left[res_i0:] += warm * env * 0.26
        right[res_i0:] += warm * env * 0.26
        for k, note_f in enumerate([293.66, 440.00, 369.99, 587.33, 440.00]):
            ns, nd = res_i0 + int((0.45 + k * 3.1) * SR), int(2.4 * SR)
            if ns + nd < n_samples:
                bt = np.arange(nd, dtype=np.float32) / SR
                piano = (0.65 * np.sin(2 * np.pi * note_f * bt) + 0.22 * np.sin(4 * np.pi * note_f * bt)) * np.exp(-2.1 * bt)
                atk = int(0.015 * SR)
                piano[:atk] *= np.linspace(0.0, 1.0, atk)
                left[ns : ns + nd] += piano * 0.14
                right[ns : ns + nd] += piano * 0.14

    beat_iv = 60.0 / 96.0
    tick_t, step_num = 0.25, 0
    while tick_t < silence_start - 0.12:
        in_climax = tick_t >= climax_start
        iv = beat_iv / 2.0 if in_climax else beat_iv
        idx0, tdur = int(tick_t * SR), int(0.065 * SR)
        if idx0 + tdur < n_samples:
            tt = np.arange(tdur, dtype=np.float32) / SR
            is_accent = step_num % 2 == 0
            click = np.sin(2 * np.pi * (1650.0 if is_accent else 1220.0) * tt) * np.exp(-68.0 * tt) + 0.45 * np.sin(2 * np.pi * 240.0 * tt) * np.exp(-42.0 * tt)
            amp = (0.14 if is_accent else 0.085) * (1.22 if in_climax else 1.0)
            left[idx0 : idx0 + tdur] += click * amp * (0.85 if is_accent else 0.55)
            right[idx0 : idx0 + tdur] += click * amp * (0.55 if is_accent else 0.85)
        tick_t += iv
        step_num += 1

    c_i0, c_i1 = int(climax_start * SR), int(silence_start * SR)
    if c_i1 > c_i0:
        rng = np.random.default_rng(1986)
        rumble = np.convolve(rng.standard_normal(c_i1 - c_i0).astype(np.float32), np.ones(56, dtype=np.float32) / 56.0, mode="same")
        r_env = np.linspace(0.25, 1.0, c_i1 - c_i0, dtype=np.float32)
        f_out = min(int(0.25 * SR), len(r_env) // 4)
        r_env[-f_out:] *= np.linspace(1.0, 0.0, f_out)
        left[c_i0:c_i1] += rumble * r_env * 0.15
        right[c_i0:c_i1] += rumble * r_env * 0.15

    s_i0, s_i1 = int(silence_start * SR), int(silence_end * SR)
    if s_i1 > s_i0:
        left[s_i0:s_i1] = 0.0
        right[s_i0:s_i1] = 0.0

    for b in beats:
        if not b.get("boom"):
            continue
        idx0, bdur = int(b["start_sec"] * SR), int(1.15 * SR)
        if idx0 + bdur < n_samples:
            bt = np.arange(bdur, dtype=np.float32) / SR
            ph = 2.0 * np.pi * np.cumsum(98.0 * np.exp(-3.8 * bt) + 34.0) / SR
            boom = 0.55 * np.sin(ph) * np.exp(-3.2 * bt) + 0.16 * np.sin(2 * np.pi * 190 * bt) * np.exp(-14.0 * bt)
            atk = int(0.01 * SR)
            boom[:atk] *= np.linspace(0.0, 1.0, atk)
            left[idx0 : idx0 + bdur] += boom * 0.52
            right[idx0 : idx0 + bdur] += boom * 0.52

    duck = np.full(n_samples, 0.92, dtype=np.float32)
    for b in beats:
        duck[max(0, int(b["speech_start_sec"] * SR)) : min(n_samples, int(b["speech_end_sec"] * SR))] = 0.46
    duck_smooth = np.convolve(duck, np.ones(int(0.14 * SR), dtype=np.float32) / int(0.14 * SR), mode="same")
    write_wav_stereo(out_wav, left * duck_smooth, right * duck_smooth)
    print(f"[SCORE-EP02] 三幕悬疑声景合成完成: {out_wav} (含 {silence_start:.2f}s–{silence_end:.2f}s 绝对静音反转)", flush=True)
    return out_wav


def fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    return f"{ms // 3_600_000:02d}:{(ms % 3_600_000) // 60_000:02d}:{(ms % 60_000) // 1000:02d},{ms % 1000:03d}"


def fmt_ass(sec: float) -> str:
    cs = max(0, int(round(sec * 100)))
    return f"{cs // 360_000}:{(cs % 360_000) // 6000:02d}:{(cs % 6000) // 100:02d}.{cs % 100:02d}"


def split_clauses(text: str, max_len: int = 15) -> List[str]:
    parts = [p.strip() for p in re.split(r"[。！？!?，,：:……]+", text) if p.strip()]
    lines: List[str] = []
    for p in parts:
        for i in range(0, len(p), max_len):
            lines.append(p[i : i + max_len])
    return lines or [text.strip()]


def build_subtitles(beats: List[Dict[str, Any]], srt_path: Path, ass_path: Path) -> None:
    srt_blocks, ass_events, cue_i = [], [], 1
    for b in beats:
        lines = split_clauses(b["text"], max_len=15)
        total_chars = sum(len(x) for x in lines) or 1
        cur, span = b["speech_start_sec"], b["speech_sec"]
        for i, ln in enumerate(lines):
            end_t = b["speech_end_sec"] if i == len(lines) - 1 else min(b["speech_end_sec"], cur + span * (len(ln) / total_chars))
            srt_blocks.append(f"{cue_i}\n{fmt_srt(cur)} --> {fmt_srt(end_t)}\n{ln}\n")
            ass_events.append(f"Dialogue: 0,{fmt_ass(cur)},{fmt_ass(end_t)},CinemaSub,,0,0,0,,{ln}")
            cue_i += 1
            cur = end_t
    srt_path.write_text("\n".join(srt_blocks), encoding="utf-8")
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


def export_jianying_v2_draft(beats: List[Dict[str, Any]], clip_paths: List[Path], score_wav: Path, srt_path: Path) -> Path:
    import pyJianYingDraft as draft
    from pyJianYingDraft import AudioMaterial, AudioSegment, ClipSettings, TextBorder, TextSegment, TextStyle, TrackSpec, TrackType, VideoMaterial, VideoSegment, trange

    draft_root = OUTPUT_DIR / "jianying_drafts"
    draft_root.mkdir(parents=True, exist_ok=True)
    draft_name = "异常坐标_EP02_V2电影精剪版"
    script = draft.DraftFolder(str(draft_root)).create_draft(draft_name, W, H, fps=FPS, allow_replace=True)

    t_vid = script.append_track(TrackSpec(TrackType.video, name="cinema_12shots"))
    v_cursor = 0.0
    for b, cpath in zip(beats, clip_paths):
        vmat = VideoMaterial(str(cpath.resolve()))
        seg_us = min(vmat.duration, int(round(b["duration_sec"] * 1_000_000)))
        script.add_segment(VideoSegment(vmat, trange(f"{v_cursor:.3f}s", seg_us)), t_vid)
        v_cursor += seg_us / 1_000_000.0

    t_nar = script.append_track(TrackSpec(TrackType.audio, name="voiceover_12beats"))
    for b in beats:
        amat = AudioMaterial(str(b["mp3"].resolve()))
        script.add_segment(AudioSegment(amat, trange(f"{b['speech_start_sec']:.3f}s", amat.duration), volume=1.15), t_nar)

    t_bgm = script.append_track(TrackSpec(TrackType.audio, name="3act_suspense_score"))
    bmat = AudioMaterial(str(score_wav.resolve()))
    script.add_segment(AudioSegment(bmat, trange(0, bmat.duration), volume=0.95), t_bgm)

    style_ref = TextSegment(
        "字幕参考", trange("0s", "1s"),
        style=TextStyle(size=9.5, bold=True, color=(1.0, 1.0, 1.0), align=1),
        border=TextBorder(color=(0.03, 0.05, 0.09), width=45.0),
        clip_settings=ClipSettings(transform_y=-0.38),
    )
    script.import_srt(str(srt_path.resolve()), track_name="subtitles_v2", style_reference=style_ref)
    script.save()
    out_dir = draft_root / draft_name
    print(f"[JIANYING-EP02] 剪映 V2 多轨精剪草稿已生成: {out_dir}", flush=True)
    return out_dir


def main() -> None:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    ffmpeg_exe = find_ffmpeg()

    beats = generate_beat_voices(WORK_DIR / "audio")

    clips_dir = WORK_DIR / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    clip_paths: List[Path] = []
    print("\n[VIDEO-EP02] 正在制作 12 段快切电影视觉镜头...", flush=True)
    for b in beats:
        out_c = clips_dir / f"{b['idx']:02d}_{b['id']}.mp4"
        if b["source"] == "3d":
            prepare_3d_clip_segment(b, out_c, ffmpeg_exe)
        elif b["source"] == "cross_section":
            render_limnic_eruption_fx(b, out_c, ffmpeg_exe)
        else:
            render_photo_ken_burns(b, out_c, ffmpeg_exe)
        print(f"  -> [OK] {out_c.name} ({b['duration_sec']:.2f}s, {b['source']})", flush=True)
        clip_paths.append(out_c)

    concat_vid = WORK_DIR / "video_master_nosound.mp4"
    inputs, norm_filters = [], []
    for i, cp in enumerate(clip_paths):
        inputs.extend(["-i", str(cp)])
        norm_filters.append(f"[{i}:v:0]fps={FPS},scale={W}:{H},setsar=1[v{i}]")
    fc_vid = ";".join(norm_filters) + f";{''.join(f'[v{i}]' for i in range(len(clip_paths)))}concat=n={len(clip_paths)}:v=1:a=0[vout]"
    subprocess.run(
        [ffmpeg_exe, "-y", *inputs, "-filter_complex", fc_vid, "-map", "[vout]", "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-pix_fmt", "yuv420p", str(concat_vid)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    score_wav = WORK_DIR / "soundtrack_3act.wav"
    synthesize_3act_soundtrack(beats, score_wav)

    srt_path = EP_DIR / "subtitles_v2.srt"
    ass_path = WORK_DIR / "subtitles_v2.ass"
    build_subtitles(beats, srt_path, ass_path)

    final_mp4 = OUTPUT_DIR / "ep02_lake_nyos_v2_final.mp4"
    a_inputs = ["-i", str(concat_vid), "-i", str(score_wav)]
    a_filters = ["[1:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=0.92[score]"]
    mix_labels = ["[score]"]
    for i, b in enumerate(beats):
        a_inputs.extend(["-i", str(b["mp3"])])
        delay_ms = int(round(b["speech_start_sec"] * 1000))
        a_filters.append(f"[{i+2}:a]aformat=sample_rates=44100:channel_layouts=stereo,adelay={delay_ms}|{delay_ms},volume=1.18[v{i}]")
        mix_labels.append(f"[v{i}]")
    a_filters.append(f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=longest:dropout_transition=0:normalize=0,alimiter=limit=0.95[afinal]")

    ass_esc = ass_path.resolve().as_posix().replace(":", r"\:").replace("'", r"\'")
    fc_final = f"[0:v]ass='{ass_esc}'[vfinal];" + ";".join(a_filters)

    print(f"\n[MASTER-EP02] 正在总装最终电影级成片 -> {final_mp4}", flush=True)
    proc = subprocess.run(
        [
            ffmpeg_exe, "-y", *a_inputs, "-filter_complex", fc_final,
            "-map", "[vfinal]", "-map", "[afinal]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(final_mp4),
        ],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        print(proc.stderr[-2000:])
        raise SystemExit(f"[ERROR] 最终总装失败: {proc.returncode}")

    print(f"[DONE] EP02 V2 最终成片已导出: {final_mp4} ({final_mp4.stat().st_size / 1024 / 1024:.1f} MB)", flush=True)
    export_jianying_v2_draft(beats, clip_paths, score_wav, srt_path)


if __name__ == "__main__":
    main()
