#!/usr/bin/env python3
"""
06_assemble_ep03_v3.py
《时空多米诺 03》1905 加州索尔顿海诞生记 · V3.2 电影级总装流水线：
  - 严格遵循 knowledge/production_playbook.md V3.2 全部铁律：
    1) 品牌统一：SPACETIME DOMINO // 时空多米诺 03
    2) 视觉主色：desert_amber（荒漠琥珀金 + 铁锈红 + 碧蓝湖水，彻底区别于 EP01 与 EP02）
    3) 黄金前 15 秒 3 连快切（0–4.8s 海报原画钩子 → 4.8–14.8s 高空航拍铁证 → 14.8s+ 3D 地形落差），零提前剧透
    4) 全部 6 张真实实拍/历史档案照片均使用 Image.Transform.AFFINE 亚像素防抖 + AR 原理解析标注
    5) 定制暗黑工程剖面动画（S05）：114m 海拔滑梯 + 97km 切谷 + 24m 逆流大瀑布
    6) 全新声景模板 C：108 BPM 铁道钢轨脉冲 + 荒漠低音管风琴五度铺底 + 反转前 0.42s 静音黑洞 + 明亮 E 大调泛音（100% 零白噪声）
    7) 显式 '|' 语义断句防断字字幕（TTS 前自动清洗，MarginV=585 安全区）
    8) 终版 MP4 同时保证第 0 帧即海报，且无损内嵌 attached_pic 封面轨（Windows 文件夹与手机相册直接显示海报）
    9) 同步导出剪映 V3 多轨草稿：output/jianying_drafts/时空多米诺_EP03_V3深度精剪版/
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
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EP_DIR = PROJECT_ROOT / "data" / "episodes" / "ep03_salton_sea"
SHOTS_3D_DIR = PROJECT_ROOT / "output" / "ep03_salton_sea_3d_shots_9x16"
ASSETS_DIR = EP_DIR / "assets"
WORK_DIR = EP_DIR / "_v3_cinema_build"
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
# EP 03 V3.2 11 镜高密度导演表（全部使用显式 '|' 语义断句，0 断字、0 提前剧透）
# =============================================================================
BEATS: List[Dict[str, Any]] = [
    {
        "id": "s01a_hook_poster",
        "source": "photo",
        "file": "cover_art_raw.jpg",
        "crop_focus": (0.50, 0.52),
        "zoom_range": (1.01, 1.11),
        "ar_mode": "s01_hook_poster",
        "badge": "时空多米诺 03 // 1905 · 加州",
        "text": "一九零五年，|美国加州滚烫的荒漠中央，|突然凭空多出了一片|比香港还要大的内陆海！",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+22%",
        "pitch": "-4Hz",
        "pre_pause": 0.12,
        "post_pause": 0.14,
        "impact": "thump",
    },
    {
        "id": "s01b_aerial_evidence",
        "source": "photo",
        "file": "03_aerial_south.jpg",
        "crop_focus": (0.45, 0.42),
        "zoom_range": (1.03, 1.13),
        "ar_mode": "s01b_aerial_sea",
        "badge": "REAL ARCHIVE // 索尔顿海荒漠高空实拍",
        "text": "你看这张高空实拍，|周围全是干裂的荒漠沙丘，|偏偏在最炙热的盆地正中央，|卧着一片长五十六公里的咸水巨海。|它并非天然形成，|而是人类历史上最离谱的一次失控。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+23%",
        "pitch": "-4Hz",
        "pre_pause": 0.06,
        "post_pause": 0.14,
        "impact": None,
    },
    {
        "id": "s02_3d_elevation_trap",
        "source": "3d",
        "clip": "shot_01_elevation_trap.mp4",
        "text": "把视角拉回三D卫星图，|致命的地理陷阱立刻暴露。|东边是奔涌入海的科罗拉多河，|河床海拔高于海平面三十米；|而西北方向一百公里外，|索尔顿盆地却深陷在|海平面以下八十四米。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+23%",
        "pitch": "-4Hz",
        "pre_pause": 0.06,
        "post_pause": 0.16,
        "impact": None,
    },
    {
        "id": "s03_canal_1903_ar",
        "source": "photo",
        "file": "08_canal_break_1903.jpg",
        "border_trim": 0.06,
        "crop_focus": (0.50, 0.50),
        "zoom_range": (1.02, 1.12),
        "sepia_grade": True,
        "ar_mode": "s03_canal_blunder",
        "badge": "REAL ARCHIVE // 1903 科罗拉多河引水渠旧照",
        "text": "一九零零年，|开发商修筑引水渠，|准备把河水引向荒漠造出万亩良田。|可仅仅四年后，|泥沙彻底堵死了主水闸。|面临破产的首席工程师铤而走险，|竟偷偷在河堤上切开了一个|连水闸都没装的临时豁口。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+24%",
        "pitch": "-3Hz",
        "pre_pause": 0.06,
        "post_pause": 0.16,
        "impact": None,
    },
    {
        "id": "s04_dry_riverbed_1905_ar",
        "source": "photo",
        "file": "02_intake_1905.jpg",
        "crop_focus": (0.50, 0.52),
        "zoom_range": (1.02, 1.12),
        "sepia_grade": True,
        "ar_mode": "s04_dry_bed",
        "badge": "REAL ARCHIVE // 1905 决口下游干涸河床实拍",
        "text": "一九零五年春天，|百年罕见的暴雨与雪水同时爆发。|你看这张当年实拍的下游河床，|原本宽阔的科罗拉多河|竟然彻底断流见底，|因为一整条大河，|已经百分之百冲进了那个无闸豁口。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+24%",
        "pitch": "-2Hz",
        "pre_pause": 0.06,
        "post_pause": 0.18,
        "impact": "surge",
    },
    {
        "id": "s05_breach_waterfall_fx",
        "source": "breach_fx",
        "badge": "PHYSICS // 114米海拔落差与24米溯源瀑布",
        "text": "灾难的物理链条瞬间引爆！|一百一十四米的落差，|让整条大河像脱缰野马|俯冲进干涸沙土。|洪水硬生生切出两条|近百公里的新峡谷，|还冲出一道二十四米高的|沙漠大瀑布，|顺着引水渠一路逆流|向上疯狂啃噬。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+25%",
        "pitch": "-1Hz",
        "pre_pause": 0.06,
        "post_pause": 0.16,
        "impact": "eruption",
    },
    {
        "id": "s06_3d_basin_flooding",
        "source": "3d",
        "clip": "shot_02_basin_flooding.mp4",
        "text": "在长达十八个月的失控倒灌里，|铁道、盐场和印第安人保留地|接连被吞没。|盆地水面面积疯狂飙升，|一路冲破一千一百平方公里，|逼得美国总统罗斯福亲自下令，|必须在瀑布切穿主河道之前|死守决口。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+24%",
        "pitch": "-2Hz",
        "pre_pause": 0.06,
        "post_pause": 0.16,
        "impact": None,
    },
    {
        "id": "s07_3d_railroad_battle",
        "source": "3d",
        "clip": "shot_03_railroad_battle.mp4",
        "text": "人类历史上最疯狂的一场|堵河之战打响了。|南太平洋铁路公司调集|两千多名工人，|直接在咆哮的激流上方|架起木质栈桥。|重载蒸汽列车昼夜不停冲上桥面，|十五天硬生生倒进|三千多节车厢的巨石，|终于在一九零七年二月|彻底锁死决口。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+24%",
        "pitch": "-2Hz",
        "pre_pause": 0.06,
        "post_pause": 0.16,
        "impact": "thump",
    },
    {
        "id": "s08_salt_and_ruins_dual",
        "source": "dual_photo",
        "file_a": "04_salty_beach.jpg",
        "file_b": "10_marina_boat.jpg",
        "badge_a": "REAL ARCHIVE // 索尔顿海高盐结晶湖岸",
        "badge_b": "REAL ARCHIVE // 孟买海滩废弃游艇码头",
        "text": "河口堵住了，|这片没有出海口的沙漠巨海|却留了下来。|五十年代它一度爆火成|豪华度假胜地，|可在烈日蒸发与农田盐分倒灌下，|湖水盐度飙升到|比太平洋还咸百分之五十。|鱼群大批消失，|昔日游艇码头沦为|满地盐壳的末日废墟。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+23%",
        "pitch": "-4Hz",
        "pre_pause": 0.06,
        "post_pause": 0.44,  # 反转前留出 0.42s 绝对静音黑洞
        "impact": None,
    },
    {
        "id": "s09_lithium_valley_reversal",
        "source": "photo",
        "file": "06_geothermal_lithium.jpg",
        "crop_focus": (0.52, 0.50),
        "zoom_range": (1.02, 1.11),
        "ar_mode": "s09_lithium_reversal",
        "badge": "REAL ARCHIVE // 索尔顿海地热电站与“美国锂谷”",
        "is_twist_start": True,
        "text": "就在所有人都以为，|这片失误造出的伤疤|已经彻底废掉时，|二十一世纪的地质探测|带来了神级反转。|在湖底滚烫的地热卤水之下，|科学家发现了约三百四十万吨|碳酸锂储量，|当年的荒唐失误，|竟然意外造就了|全美最大的未来锂谷。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+22%",
        "pitch": "-1Hz",
        "pre_pause": 0.08,
        "post_pause": 0.18,
        "impact": "chime",
    },
    {
        "id": "s10_3d_pacific_teaser",
        "source": "3d",
        "clip": "shot_04_pacific_teaser.mp4",
        "text": "一个没装水闸的小豁口，|改写了加州一百二十年的|地貌与命运。|下期时空多米诺，|坐标沉入一九七四年的太平洋深海，|一艘号称去采矿的神秘巨轮，|究竟在水下五千米隐瞒了什么？|关注我，下期揭晓。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+21%",
        "pitch": "-3Hz",
        "pre_pause": 0.06,
        "post_pause": 0.40,
        "impact": None,
    },
]


# =============================================================================
# 1. TTS 语音合成（自动剥离 '|' 断句标记，精准测量每镜时长）
# =============================================================================
def probe_duration(path: Path) -> float:
    from mutagen.mp3 import MP3

    return float(MP3(str(path)).info.length)


async def _synth_one(text: str, voice: str, rate: str, pitch: str, out_mp3: Path) -> None:
    import edge_tts

    clean_text = text.replace("|", "").replace("三D", "3D")
    comm = edge_tts.Communicate(clean_text, voice=voice, rate=rate, pitch=pitch)
    await comm.save(str(out_mp3))


def generate_beat_voices(audio_dir: Path) -> List[Dict[str, Any]]:
    audio_dir.mkdir(parents=True, exist_ok=True)
    cursor = 0.0
    out_beats: List[Dict[str, Any]] = []
    print("[TTS-EP03] 正在合成 11 镜高情绪解说音轨...", flush=True)
    for idx, b in enumerate(BEATS, start=1):
        mp3 = audio_dir / f"{idx:02d}_{b['id']}.mp3"
        asyncio.run(_synth_one(b["text"], b["voice"], b["rate"], b["pitch"], mp3))
        speech_sec = probe_duration(mp3)
        pre = float(b.get("pre_pause", 0.06))
        post = float(b.get("post_pause", 0.16))
        dur = pre + speech_sec + post
        item = dict(b)
        item["idx"] = idx
        item["mp3"] = mp3
        item["speech_sec"] = speech_sec
        item["duration_sec"] = dur
        item["start_sec"] = cursor
        item["speech_start_sec"] = cursor + pre
        item["speech_end_sec"] = cursor + pre + speech_sec
        item["end_sec"] = cursor + dur
        cursor += dur
        out_beats.append(item)
        print(f"  -> {idx:02d} {b['id']:28s} | {item['start_sec']:6.2f}s–{item['end_sec']:6.2f}s (speech {speech_sec:.2f}s)", flush=True)
    print(f"[TTS-EP03] 全片总时长: {cursor:.2f}s ({cursor/60:.2f} 分钟)", flush=True)
    return out_beats


# =============================================================================
# 2. 电影级暗角、沙漠琥珀 HUD 与 AR 原理叠加绘制组件（全部 alpha_composite + AFFINE）
# =============================================================================
def _build_vignette() -> Image.Image:
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    r = np.sqrt(xx * xx * 0.72 + yy * yy * 0.95)
    alpha = np.clip((r - 0.50) / 0.72, 0.0, 1.0) ** 1.55 * 0.76
    top_bar = np.clip((0.20 - (yy + 1.0) * 0.5) / 0.20, 0.0, 1.0) * 0.78
    bot_bar = np.clip(((yy + 1.0) * 0.5 - 0.72) / 0.28, 0.0, 1.0) * 0.80
    a = (np.clip(np.maximum(np.maximum(alpha, top_bar), bot_bar), 0.0, 0.88) * 255).astype(np.uint8)
    arr = np.zeros((H, W, 4), dtype=np.uint8)
    arr[:, :, 0], arr[:, :, 1], arr[:, :, 2] = 10, 8, 5
    arr[:, :, 3] = a
    return Image.fromarray(arr, mode="RGBA")


VIGNETTE_IMG = _build_vignette()


def draw_badge_amber(img: Image.Image, text: str) -> None:
    if not text:
        return
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = load_font(22, bold=True)
    bb = d.textbbox((0, 0), text, font=f)
    tw = bb[2] - bb[0]
    x, y = 46, 166
    d.rounded_rectangle([x, y, x + tw + 40, y + 46], radius=6, fill=(14, 11, 8, 205), outline=(245, 158, 11, 210), width=2)
    d.rectangle([x, y + 6, x + 5, y + 40], fill=(245, 158, 11, 255))
    d.text((x + 20, y + 8), text, fill=(254, 243, 199, 255), font=f)
    img.alpha_composite(ov)


def draw_dashed_line(draw: ImageDraw.ImageDraw, p0: tuple[int, int], p1: tuple[int, int], color: tuple[int, int, int, int], width: int = 3, dash: int = 16, gap: int = 10) -> None:
    x0, y0 = p0
    x1, y1 = p1
    dist = math.hypot(x1 - x0, y1 - y0)
    if dist < 1:
        return
    dx, dy = (x1 - x0) / dist, (y1 - y0) / dist
    pos = 0.0
    while pos < dist:
        end = min(dist, pos + dash)
        draw.line([(x0 + dx * pos, y0 + dy * pos), (x0 + dx * end, y0 + dy * end)], fill=color, width=width)
        pos += dash + gap


def draw_callout_box(img: Image.Image, x: int, y: int, title: str, sub: str, accent: tuple[int, int, int, int], alpha01: float) -> None:
    if alpha01 <= 0.02:
        return
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f_t = load_font(30, bold=True)
    f_s = load_font(22, bold=False)
    bt = d.textbbox((0, 0), title, font=f_t)
    bs = d.textbbox((0, 0), sub, font=f_s)
    box_w = max(bt[2] - bt[0], bs[2] - bs[0]) + 44
    box_h = 98
    x = max(36, min(W - box_w - 36, x))
    slide = int((1.0 - alpha01) * 18)
    y = y + slide
    a_bg = int(218 * alpha01)
    a_tx = int(255 * alpha01)
    d.rounded_rectangle([x, y, x + box_w, y + box_h], radius=10, fill=(12, 10, 8, a_bg), outline=(accent[0], accent[1], accent[2], int(235 * alpha01)), width=2)
    d.rectangle([x, y + 8, x + 7, y + box_h - 8], fill=(accent[0], accent[1], accent[2], a_tx))
    d.text((x + 22, y + 12), title, fill=(255, 255, 255, a_tx), font=f_t)
    d.text((x + 22, y + 54), sub, fill=(226, 232, 240, int(235 * alpha01)), font=f_s)
    img.alpha_composite(ov)


def draw_ar_overlay(img: Image.Image, ar_mode: str, t: float) -> None:
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    if ar_mode == "s01_hook_poster":
        # 第 0 帧即电影级大字视觉重击（零剧透！与海报封面同源统一）
        f_h1 = load_font(116, bold=True)
        f_num = load_font(144, bold=True)
        f_pill = load_font(35, bold=True)
        l1 = "沙漠惊现巨海"
        b1 = d.textbbox((0, 0), l1, font=f_h1)
        x1 = (W - (b1[2] - b1[0])) // 2
        for dx, dy in [(-2, -2), (2, -2), (-2, 2), (2, 2), (0, 6)]:
            d.text((x1 + dx, 330 + dy), l1, fill=(0, 0, 0, 200), font=f_h1)
        d.text((x1, 330), l1, fill=(255, 255, 255, 255), font=f_h1)

        p_l, p_n, p_r = "倒灌 ", "18", " 个月"
        bl = d.textbbox((0, 0), p_l, font=f_h1)
        bn = d.textbbox((0, 0), p_n, font=f_num)
        br = d.textbbox((0, 0), p_r, font=f_h1)
        tot = (bl[2] - bl[0]) + (bn[2] - bn[0]) + (br[2] - br[0])
        sx = (W - tot) // 2
        by = 472
        for dx, dy in [(-2, -2), (2, 2), (0, 6)]:
            d.text((sx + dx, by + dy), p_l, fill=(0, 0, 0, 200), font=f_h1)
            d.text((sx + (bl[2] - bl[0]) + dx, by - 24 + dy), p_n, fill=(0, 0, 0, 210), font=f_num)
            d.text((sx + (bl[2] - bl[0]) + (bn[2] - bn[0]) + dx, by + dy), p_r, fill=(0, 0, 0, 200), font=f_h1)
        d.text((sx, by), p_l, fill=(255, 255, 255, 255), font=f_h1)
        d.text((sx + (bl[2] - bl[0]), by - 24), p_n, fill=(251, 191, 36, 255), font=f_num)
        d.text((sx + (bl[2] - bl[0]) + (bn[2] - bn[0]), by), p_r, fill=(255, 255, 255, 255), font=f_h1)

        pill = "比香港还大 · 一整条大河凭空改道"
        bp = d.textbbox((0, 0), pill, font=f_pill)
        pw = bp[2] - bp[0]
        px = (W - pw - 52) // 2
        py = 650
        d.rounded_rectangle([px, py, px + pw + 52, py + 66], radius=12, fill=(185, 28, 28, 232), outline=(253, 224, 71, 210), width=2)
        d.text((px + 26, py + 12), pill, fill=(255, 255, 255, 255), font=f_pill)
        img.alpha_composite(ov)
        return

    if ar_mode == "s01b_aerial_sea":
        a1 = min(1.0, max(0.0, (t - 0.08) / 0.16))
        a2 = min(1.0, max(0.0, (t - 0.48) / 0.16))
        if a1 > 0.02:
            # 指向高空实拍湖面主体的定位十字与标尺
            draw_dashed_line(d, (310, 510), (490, 620), (251, 191, 36, int(235 * a1)), width=3)
            d.ellipse([480, 610, 502, 632], fill=(251, 191, 36, int(255 * a1)), outline=(255, 255, 255, int(255 * a1)), width=3)
            img.alpha_composite(ov)
            draw_callout_box(img, 58, 385, "索尔顿海 · 1100 平方公里", "酷热荒漠中央凭空出现的咸水巨海", (245, 158, 11, 255), a1)
        if a2 > 0.02:
            draw_callout_box(img, 420, 960, "长度 56 公里 · 宽度 24 公里", "1905 年前这里还是干涸盐碱盆地", (20, 184, 166, 255), a2)
        return

    if ar_mode == "s03_canal_blunder":
        a1 = min(1.0, max(0.0, (t - 0.12) / 0.18))
        a2 = min(1.0, max(0.0, (t - 0.52) / 0.18))
        if a1 > 0.02:
            draw_callout_box(img, 58, 360, "1904 主水闸彻底淤死", "科罗拉多河泥沙阻断引水 · 农田告急", (245, 158, 11, 255), a1)
        if a2 > 0.02:
            draw_dashed_line(d, (560, 1020), (760, 880), (239, 68, 68, int(245 * a2)), width=4)
            d.ellipse([748, 868, 772, 892], fill=(239, 68, 68, int(255 * a2)), outline=(255, 255, 255, int(255 * a2)), width=3)
            img.alpha_composite(ov)
            draw_callout_box(img, 240, 1020, "致命失误：偷挖“无闸豁口”", "河堤南侧 6.4 公里 · 未装任何防洪闸门", (239, 68, 68, 255), a2)
        return

    if ar_mode == "s04_dry_bed":
        a1 = min(1.0, max(0.0, (t - 0.14) / 0.18))
        a2 = min(1.0, max(0.0, (t - 0.50) / 0.18))
        if a1 > 0.02:
            draw_dashed_line(d, (160, 820), (920, 820), (251, 191, 36, int(230 * a1)), width=3)
            img.alpha_composite(ov)
            draw_callout_box(img, 58, 370, "原科罗拉多河下游河床", "暴雨洪峰期却彻底断流见底", (245, 158, 11, 255), a1)
        if a2 > 0.02:
            draw_callout_box(img, 260, 990, "100% 河水全线弃道改线", "整条大河涌入无闸豁口直扑加州", (239, 68, 68, 255), a2)
        return

    if ar_mode == "s08a_salinity_bar":
        a1 = min(1.0, max(0.0, (t - 0.08) / 0.22))
        prog = min(1.0, max(0.0, (t - 0.15) / 0.55))
        if a1 > 0.02:
            # 顶部直观盐度对比条（太平洋 3.5% vs 索尔顿海 5.2%+）
            bx, by, bw, bh = 74, 340, 932, 236
            d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=14, fill=(14, 11, 8, int(222 * a1)), outline=(245, 158, 11, int(220 * a1)), width=2)
            f_title = load_font(30, bold=True)
            f_lbl = load_font(24, bold=True)
            d.text((bx + 28, by + 20), "无出海口 + 荒漠蒸发 = 盐度飙升对比", fill=(254, 243, 199, int(255 * a1)), font=f_title)
            # 太平洋 3.5%
            d.text((bx + 28, by + 84), "太平洋海水", fill=(186, 230, 253, int(245 * a1)), font=f_lbl)
            d.rounded_rectangle([bx + 210, by + 86, bx + 210 + int(420 * min(1.0, prog * 1.4)), by + 116], radius=6, fill=(56, 189, 248, int(230 * a1)))
            d.text((bx + 650, by + 84), "3.5%", fill=(186, 230, 253, int(255 * a1)), font=f_lbl)
            # 索尔顿海 5.2%+
            d.text((bx + 28, by + 150), "索尔顿海", fill=(251, 191, 36, int(255 * a1)), font=f_lbl)
            cur_w = int(630 * prog)
            d.rounded_rectangle([bx + 210, by + 152, bx + 210 + max(12, cur_w), by + 182], radius=6, fill=(239, 68, 68, int(240 * a1)))
            cur_val = 3.5 + 1.8 * prog
            d.text((bx + 224 + cur_w, by + 150), f"{cur_val:.1f}% (+50%)", fill=(253, 224, 71, int(255 * a1)), font=f_lbl)
            img.alpha_composite(ov)
        return

    if ar_mode == "s08b_ghost_marina":
        a1 = min(1.0, max(0.0, (t - 0.12) / 0.20))
        if a1 > 0.02:
            draw_callout_box(img, 76, 370, "孟买海滩 · 昔日豪华度假村", "盐度失控致鱼群消失 · 游艇码头彻底荒废", (239, 68, 68, 255), a1)
        return

    if ar_mode == "s09_lithium_reversal":
        a1 = min(1.0, max(0.0, (t - 0.14) / 0.18))
        a2 = min(1.0, max(0.0, (t - 0.46) / 0.18))
        if a1 > 0.02:
            # 绿色-琥珀金地热深层探针示意线
            draw_dashed_line(d, (540, 740), (540, 1080), (52, 211, 153, int(235 * a1)), width=4)
            d.ellipse([528, 728, 552, 752], fill=(52, 211, 153, int(255 * a1)), outline=(255, 255, 255, int(255 * a1)), width=3)
            img.alpha_composite(ov)
            draw_callout_box(img, 58, 355, "湖底深层高温地热卤水层", "热泉持续把富含锂矿的卤水带向浅层", (52, 211, 153, 255), a1)
        if a2 > 0.02:
            draw_callout_box(img, 140, 995, "探明碳酸锂 (Li2CO3) ≈ 340 万吨", "全美最大“未来锂谷” · 可支撑数亿辆电动车", (251, 191, 36, 255), a2)
        return


def _prep_photo_canvas(src_path: Path, border_trim: float = 0.0, sepia_grade: bool = False) -> Image.Image:
    im = Image.open(src_path).convert("RGB")
    if border_trim > 0:
        bx = int(im.width * border_trim)
        by = int(im.height * border_trim)
        im = im.crop((bx, by, im.width - bx, im.height - by))
    # 荒漠琥珀电影调色（保留高锐度，微暖暗部）
    im = ImageEnhance.Contrast(im).enhance(1.14)
    im = ImageEnhance.Brightness(im).enhance(0.90)
    if sepia_grade:
        arr = np.asarray(im, dtype=np.float32)
        gray = arr.mean(axis=2, keepdims=True)
        # 温暖复古棕琥珀档案胶片感
        tinted = np.concatenate([
            np.clip(gray * 1.08 + 10, 0, 255),
            np.clip(gray * 0.96 + 4, 0, 255),
            np.clip(gray * 0.78, 0, 255),
        ], axis=2)
        im = Image.fromarray(tinted.astype(np.uint8), mode="RGB")
    else:
        im = ImageEnhance.Color(im).enhance(1.06)
    return im


def _render_affine_frames(
    im: Image.Image,
    frames_dir: Path,
    start_idx: int,
    n_frames: int,
    crop_focus: tuple[float, float],
    zoom_range: tuple[float, float],
    ar_mode: str,
    badge: str,
) -> None:
    iw, ih = im.size
    base_scale = max(W / iw, H / ih)
    fx, fy = crop_focus
    z0, z1 = zoom_range
    for i in range(n_frames):
        t = i / float(max(1, n_frames - 1))
        e = t * t * (3.0 - 2.0 * t)
        z = z0 + (z1 - z0) * e
        eff_scale = base_scale * z
        vis_w = W / eff_scale
        vis_h = H / eff_scale
        cx = max(vis_w * 0.5, min(iw - vis_w * 0.5, iw * fx))
        cy = max(vis_h * 0.5, min(ih - vis_h * 0.5, ih * fy))
        tx = cx - vis_w * 0.5
        ty = cy - vis_h * 0.5
        sx = vis_w / W
        sy = vis_h / H
        frame = im.transform(
            (W, H),
            Image.Transform.AFFINE,
            (sx, 0.0, tx, 0.0, sy, ty),
            resample=Image.Resampling.BICUBIC,
        ).convert("RGBA")
        frame.alpha_composite(VIGNETTE_IMG)
        if ar_mode:
            draw_ar_overlay(frame, ar_mode, t)
        draw_badge_amber(frame, badge)
        frame.convert("RGB").save(frames_dir / f"f_{start_idx + i + 1:04d}.jpg", quality=95)


def render_photo_with_ar(beat: Dict[str, Any], out_mp4: Path, ffmpeg_exe: str) -> Path:
    dur = float(beat["duration_sec"])
    n_frames = max(15, int(round(dur * FPS)))
    frames_dir = WORK_DIR / f"_frames_{beat['id']}"
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)
    try:
        src = ASSETS_DIR / beat["file"]
        im = _prep_photo_canvas(src, border_trim=float(beat.get("border_trim", 0.0)), sepia_grade=bool(beat.get("sepia_grade", False)))
        _render_affine_frames(
            im, frames_dir, 0, n_frames,
            beat.get("crop_focus", (0.5, 0.5)),
            beat.get("zoom_range", (1.02, 1.12)),
            beat.get("ar_mode", ""),
            beat.get("badge", ""),
        )
        subprocess.run(
            [ffmpeg_exe, "-y", "-framerate", str(FPS), "-i", str(frames_dir / "f_%04d.jpg"), "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", str(out_mp4)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    finally:
        shutil.rmtree(frames_dir, ignore_errors=True)
    return out_mp4


def render_dual_photo_clip(beat: Dict[str, Any], out_mp4: Path, ffmpeg_exe: str) -> Path:
    """S08 双硬切：前半高盐结晶岸 + 盐度柱状图，后半孟买海滩废弃游艇废墟。"""
    dur = float(beat["duration_sec"])
    n_total = max(30, int(round(dur * FPS)))
    n_a = int(round(n_total * 0.56))
    n_b = n_total - n_a
    frames_dir = WORK_DIR / f"_frames_{beat['id']}"
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)
    try:
        im_a = _prep_photo_canvas(ASSETS_DIR / beat["file_a"])
        im_b = _prep_photo_canvas(ASSETS_DIR / beat["file_b"])
        _render_affine_frames(im_a, frames_dir, 0, n_a, (0.50, 0.55), (1.02, 1.12), "s08a_salinity_bar", beat["badge_a"])
        _render_affine_frames(im_b, frames_dir, n_a, n_b, (0.48, 0.52), (1.03, 1.13), "s08b_ghost_marina", beat["badge_b"])
        subprocess.run(
            [ffmpeg_exe, "-y", "-framerate", str(FPS), "-i", str(frames_dir / "f_%04d.jpg"), "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", str(out_mp4)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    finally:
        shutil.rmtree(frames_dir, ignore_errors=True)
    return out_mp4


# =============================================================================
# 3. S05 定制暗黑工程剖面动画：114m 海拔滑梯 + 24m 溯源大瀑布逆推 + 盆地蓄水
# =============================================================================
def render_breach_waterfall_fx(beat: Dict[str, Any], out_mp4: Path, ffmpeg_exe: str) -> Path:
    dur = float(beat["duration_sec"])
    n_frames = max(20, int(round(dur * FPS)))
    frames_dir = WORK_DIR / f"_frames_{beat['id']}"
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    f_big = load_font(44, bold=True)
    f_med = load_font(26, bold=True)
    f_sm = load_font(21, bold=False)

    try:
        for i in range(n_frames):
            t = i / float(max(1, n_frames - 1))
            # 轻微地质冲击微震（仅在引爆前 0.35s 期间）
            shake_x = int(math.sin(t * 95.0) * 5 * max(0.0, 1.0 - t * 3.0))
            shake_y = int(math.cos(t * 78.0) * 4 * max(0.0, 1.0 - t * 3.0))

            img = Image.new("RGBA", (W, H), (11, 9, 7, 255))
            draw = ImageDraw.Draw(img)

            # 暗琥珀工程坐标网格
            for gx in range(0, W, 60):
                draw.line([(gx, 0), (gx, H)], fill=(58, 42, 24, 65), width=1)
            for gy in range(0, H, 60):
                draw.line([(0, gy), (W, gy)], fill=(58, 42, 24, 65), width=1)

            # 顶部物理抬头
            banner = "114m 地形滑梯 · 24m 溯源瀑布逆推"
            bb = draw.textbbox((0, 0), banner, font=f_big)
            bw = bb[2] - bb[0]
            draw.rounded_rectangle([(W - bw) // 2 - 26, 258, (W + bw) // 2 + 26, 332], radius=10, fill=(120, 53, 15, 220), outline=(251, 191, 36, 255), width=2)
            draw.text(((W - bw) // 2, 268), banner, fill=(255, 255, 255, 255), font=f_big)

            # 海平面参考虚线 (0m, y = 760)
            draw_dashed_line(draw, (30, 760), (W - 30, 760), (148, 163, 184, 150), width=2)
            draw.text((48, 728), "海平面 0m 基准线", fill=(148, 163, 184, 210), font=f_sm)

            # 溯源大瀑布位置：随时间从右侧 x=610 一路逆流向左侧科罗拉多河 x=300 疯狂啃噬！
            wf_x = int(610 - t * 290) + shake_x
            wf_top_y = int(660 + (wf_x - 240) * 0.16) + shake_y
            wf_bot_y = wf_top_y + 150  # 24m 垂直落差瀑布

            # 地形剖面多边形：左高科罗拉多河 (+30m, y=620) → 瀑布悬崖 → 右低索尔顿盆地 (-84m, y=1170)
            terrain = [
                (0, 620 + shake_y),
                (220 + shake_x, 620 + shake_y),
                (wf_x, wf_top_y),
                (wf_x + 18, wf_bot_y),
                (670, 1150),
                (940, 1170),
                (W, 1020),
                (W, H),
                (0, H),
            ]
            draw.polygon(terrain, fill=(38, 27, 19, 255), outline=(217, 119, 6, 190))

            # 半透明水体层（独立 RGBA 图层 alpha_composite）
            fx = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            fd = ImageDraw.Draw(fx)

            # 1) 左侧科罗拉多河高水位 + 决口奔涌洪流
            river_poly = [
                (0, 565 + shake_y),
                (225 + shake_x, 568 + shake_y),
                (wf_x + 8, wf_top_y - 34),
                (wf_x + 30, wf_bot_y - 18),
                (680, 1126),
                (670, 1150),
                (wf_x + 18, wf_bot_y),
                (wf_x, wf_top_y),
                (220 + shake_x, 620 + shake_y),
                (0, 620 + shake_y),
            ]
            fd.polygon(river_poly, fill=(20, 184, 166, 165))

            # 2) 瀑布白色冲击泡沫与向下流动脉冲
            fd.ellipse([wf_x - 10, wf_bot_y - 26, wf_x + 68, wf_bot_y + 24], fill=(204, 251, 241, 180))
            for k in range(5):
                ap = (t * 2.2 + k * 0.2) % 1.0
                px = int(wf_x + 30 + ap * (670 - wf_x - 30))
                py = int(wf_bot_y - 12 + ap * (1128 - wf_bot_y))
                fd.ellipse([px - 8, py - 8, px + 8, py + 8], fill=(253, 224, 71, 220))

            # 3) 右侧索尔顿盆地疯狂蓄水上升（从 y=1168 涨到 y=920）
            fill_p = min(1.0, t / 0.88)
            sea_y = int(1168 - fill_p * 235)
            sea_left_x = int(670 - fill_p * 115)
            sea_poly = [(sea_left_x, sea_y), (W, sea_y), (W, 1020), (940, 1170), (670, 1150)]
            fd.polygon(sea_poly, fill=(20, 184, 166, 138))
            draw_dashed_line(fd, (sea_left_x, sea_y), (W - 20, sea_y), (94, 234, 212, 235), width=3)

            # 逆流啃噬方向红箭头（指向左方科罗拉多河主干！）
            ax0, ay0 = wf_x + 20, wf_top_y - 68
            fd.line([(ax0 + 90, ay0), (ax0, ay0)], fill=(239, 68, 68, 250), width=6)
            fd.polygon([(ax0 - 16, ay0), (ax0 + 10, ay0 - 14), (ax0 + 10, ay0 + 14)], fill=(239, 68, 68, 255))
            fd.text((ax0 + 10, ay0 - 42), "逆流溯源切穿主河道", fill=(252, 165, 165, 255), font=f_med)

            img.alpha_composite(fx)

            # 清晰标注卡
            draw_callout_box(img, 48, 390, "科罗拉多河 (+30m)", "无闸豁口崩溃 · 100% 河水倾泻", (245, 158, 11, 255), 1.0)
            cur_area = int(fill_p * 1100)
            draw_callout_box(img, 485, 815, f"索尔顿盆地 (-84m) · {cur_area} km2", "切出 97km 新峡谷 · 24m 沙漠大瀑布", (20, 184, 166, 255), min(1.0, t / 0.22))

            draw_badge_amber(img, beat.get("badge", ""))
            img.convert("RGB").save(frames_dir / f"f_{i+1:04d}.jpg", quality=95)

        subprocess.run(
            [ffmpeg_exe, "-y", "-framerate", str(FPS), "-i", str(frames_dir / "f_%04d.jpg"), "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", str(out_mp4)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    finally:
        shutil.rmtree(frames_dir, ignore_errors=True)
    return out_mp4


def prepare_3d_clip_segment(beat: Dict[str, Any], out_mp4: Path, ffmpeg_exe: str) -> Path:
    src = SHOTS_3D_DIR / beat["clip"]
    # 探测 3D 源片真实时长，平滑拉伸匹配当前分镜配音时长
    res = subprocess.run([ffmpeg_exe, "-i", str(src)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", res.stderr)
    src_dur = (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) if m else 12.0
    target_dur = float(beat["duration_sec"])
    pts_factor = target_dur / max(0.5, src_dur)
    subprocess.run(
        [
            ffmpeg_exe, "-y", "-i", str(src),
            "-vf", f"setpts={pts_factor:.5f}*PTS,fps={FPS},scale={W}:{H},setsar=1",
            "-t", f"{target_dur:.3f}", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-pix_fmt", "yuv420p",
            str(out_mp4),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return out_mp4


# =============================================================================
# 4. 全新声景模板 C（100% 零白噪声！与 EP01/EP02 听感彻底区分）
#    108 BPM 铁道钢轨双脉冲 + 荒漠低音管风琴五度铺底 + 荒漠拨弦音型
#    → 反转前 0.42s 绝对静音黑洞 → 明亮 E 大调温暖泛音（锂谷反转 + 太平洋悬念）
# =============================================================================
def write_wav_stereo(path: Path, left: np.ndarray, right: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    l_pcm = (np.clip(left, -0.95, 0.95) * 32767.0).astype(np.int16)
    r_pcm = (np.clip(right, -0.95, 0.95) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.column_stack((l_pcm, r_pcm)).ravel().tobytes())


def add_rail_pulse(left: np.ndarray, right: np.ndarray, t_sec: float, amp: float = 0.24, heavy: bool = False) -> None:
    """纯净无白噪的木铁双拍律动（致敬南太平洋铁路堵河节奏）。"""
    n = len(left)
    hits = ((0.0, 145.0, 68.0, 1.0), (0.14, 195.0, 92.0, 0.58)) if heavy else ((0.0, 165.0, 82.0, 0.85),)
    for off, f0, f1, sc in hits:
        i0 = int((t_sec + off) * SR)
        d = int(0.11 * SR)
        if 0 <= i0 and i0 + d < n:
            tt = np.arange(d, dtype=np.float32) / SR
            ph = 2.0 * np.pi * np.cumsum(f0 * np.exp(-24.0 * tt) + f1) / SR
            sig = (np.sin(ph) + 0.25 * np.sin(2.0 * ph)) * np.exp(-26.0 * tt) * sc * amp
            atk = int(0.004 * SR)
            sig[:atk] *= np.linspace(0.0, 1.0, atk)
            left[i0 : i0 + d] += sig
            right[i0 : i0 + d] += sig


def add_desert_pluck(left: np.ndarray, right: np.ndarray, t_sec: float, freq: float, amp: float = 0.18, pan: float = 0.5, bright: bool = False) -> None:
    """纯净荒漠低沉拨弦 / 反转后温暖吉他泛音。"""
    n = len(left)
    i0 = int(t_sec * SR)
    d = int((2.6 if bright else 1.7) * SR)
    if 0 <= i0 and i0 + d < n:
        tt = np.arange(d, dtype=np.float32) / SR
        decay = 1.6 if bright else 2.5
        sig = (
            0.66 * np.sin(2.0 * np.pi * freq * tt) * np.exp(-decay * tt)
            + 0.24 * np.sin(2.0 * np.pi * freq * 2.0 * tt) * np.exp(-(decay * 1.9) * tt)
            + 0.10 * np.sin(2.0 * np.pi * freq * 3.0 * tt) * np.exp(-(decay * 3.0) * tt)
        )
        atk = int(0.008 * SR)
        sig[:atk] *= np.linspace(0.0, 1.0, atk)
        left[i0 : i0 + d] += sig * amp * (1.0 - pan * 0.45)
        right[i0 : i0 + d] += sig * amp * (0.55 + pan * 0.45)


def synthesize_template_c_soundtrack(beats: List[Dict[str, Any]], out_wav: Path) -> Path:
    total_sec = beats[-1]["end_sec"]
    n = int(math.ceil(total_sec * SR))
    t_arr = np.arange(n, dtype=np.float32) / SR
    left = np.zeros(n, dtype=np.float32)
    right = np.zeros(n, dtype=np.float32)

    twist_beat = next((b for b in beats if b.get("is_twist_start")), beats[-2])
    surge_start = beats[4]["start_sec"]  # S04 暴雨断流开始推进
    silence_end = twist_beat["start_sec"] + 0.04
    silence_start = max(0.0, silence_end - 0.42)

    # 1) 温暖纯净荒漠低音管风琴五度铺底（E1=41.2Hz, B1=61.74Hz, E2=82.41Hz，反转后转明亮 E 大三和弦）
    breath = 0.72 + 0.28 * np.sin(2.0 * np.pi * 0.18 * t_arr)
    drone_dark = (
        0.13 * np.sin(2.0 * np.pi * 41.20 * t_arr)
        + 0.09 * np.sin(2.0 * np.pi * 61.74 * t_arr + 0.3)
        + 0.06 * np.sin(2.0 * np.pi * 82.41 * t_arr)
    ) * breath
    drone_bright = (
        0.11 * np.sin(2.0 * np.pi * 82.41 * t_arr)
        + 0.08 * np.sin(2.0 * np.pi * 123.47 * t_arr)
        + 0.06 * np.sin(2.0 * np.pi * 164.81 * t_arr)
        + 0.04 * np.sin(2.0 * np.pi * 207.65 * t_arr)  # G#3 大三度温暖希望感
    ) * breath

    mask_pre = (t_arr < silence_start).astype(np.float32)
    mask_post = (t_arr >= silence_end).astype(np.float32)
    # 平滑淡出/淡入避免切换爆音
    fade_len = int(0.08 * SR)
    kernel = np.ones(fade_len, dtype=np.float32) / fade_len
    env_pre = np.convolve(mask_pre, kernel, mode="same")
    env_post = np.convolve(mask_post, kernel, mode="same")

    left += drone_dark * env_pre + drone_bright * env_post
    right += drone_dark * env_pre * 0.96 + drone_bright * env_post * 1.04

    # 2) 108 BPM 铁道钢轨脉冲（前戏轻拍，进入决口/堵河高潮改为重拍双搏，静音黑洞彻底切断）
    step = 60.0 / 108.0
    cur = 0.25
    beat_k = 0
    while cur < silence_start - 0.12:
        in_climax = cur >= surge_start
        if in_climax or (beat_k % 2 == 0):
            add_rail_pulse(left, right, cur, amp=0.26 if in_climax else 0.16, heavy=in_climax and (beat_k % 2 == 0))
        cur += step
        beat_k += 1

    # 3) 荒漠悬疑拨弦音型（E 弗里吉亚小调：E3, F3, G3, B3, C4 — 浓厚西部荒漠纪录片质感）
    desert_notes = [164.81, 174.61, 196.00, 164.81, 246.94, 261.63, 196.00, 174.61]
    cur = 0.6
    ni = 0
    while cur < silence_start - 0.5:
        add_desert_pluck(left, right, cur, desert_notes[ni % len(desert_notes)], amp=0.17, pan=(ni % 3) * 0.45, bright=False)
        cur += 1.65 if cur < surge_start else 1.10
        ni += 1

    # 4) 反转后（S09 锂谷 + S10 太平洋深海悬念）：清澈温暖的 E 大调上行拨弦
    rev_notes = [329.63, 415.30, 493.88, 659.25, 493.88, 415.30, 329.63, 392.00]
    cur = silence_end + 0.08
    ni = 0
    while cur < total_sec - 0.8:
        add_desert_pluck(left, right, cur, rev_notes[ni % len(rev_notes)], amp=0.18, pan=0.2 + 0.6 * ((ni % 2)), bright=True)
        cur += 0.92
        ni += 1

    # 5) 关键视觉冲击重音（纯净低频正弦扫频，零噪声）
    for b in beats:
        imp = b.get("impact")
        if not imp:
            continue
        idx0 = int(b["start_sec"] * SR)
        if imp == "chime":
            add_desert_pluck(left, right, b["start_sec"] + 0.02, 659.25, amp=0.28, pan=0.5, bright=True)
            add_desert_pluck(left, right, b["start_sec"] + 0.06, 987.77, amp=0.16, pan=0.5, bright=True)
            continue
        bdur = int((1.35 if imp == "eruption" else 0.85) * SR)
        if idx0 + bdur < n:
            bt = np.arange(bdur, dtype=np.float32) / SR
            ph = 2.0 * np.pi * np.cumsum(92.0 * np.exp(-3.4 * bt) + 34.0) / SR
            hit = 0.52 * np.sin(ph) * np.exp(-2.8 * bt)
            atk = int(0.012 * SR)
            hit[:atk] *= np.linspace(0.0, 1.0, atk)
            left[idx0 : idx0 + bdur] += hit * 0.55
            right[idx0 : idx0 + bdur] += hit * 0.55

    # 强制清空静音黑洞区间（保证 0.42s 极致反差）
    s0 = int(silence_start * SR)
    s1 = int(silence_end * SR)
    if s1 > s0:
        fade_in = min(int(0.03 * SR), (s1 - s0) // 4)
        left[s0 + fade_in : s1 - fade_in] = 0.0
        right[s0 + fade_in : s1 - fade_in] = 0.0

    # 6) 自动人声闪避
    duck = np.full(n, 0.92, dtype=np.float32)
    for b in beats:
        duck[max(0, int(b["speech_start_sec"] * SR)) : min(n, int(b["speech_end_sec"] * SR))] = 0.46
    duck_s = np.convolve(duck, np.ones(int(0.14 * SR), dtype=np.float32) / int(0.14 * SR), mode="same")
    # 片尾 1.2s 自然淡出
    tail = int(1.2 * SR)
    if tail < n:
        duck_s[-tail:] *= np.linspace(1.0, 0.0, tail)

    write_wav_stereo(out_wav, left * duck_s, right * duck_s)
    print(f"[SCORE-C] 模板 C 荒漠铁道声景合成完成: {out_wav} (静音黑洞 {silence_start:.2f}s–{silence_end:.2f}s)", flush=True)
    return out_wav


# =============================================================================
# 5. 显式 '|' 防断字字幕（SRT + ASS 安全区 MarginV=585）
# =============================================================================
def fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    return f"{ms // 3_600_000:02d}:{(ms % 3_600_000) // 60_000:02d}:{(ms % 60_000) // 1000:02d},{ms % 1000:03d}"


def fmt_ass(sec: float) -> str:
    cs = max(0, int(round(sec * 100)))
    return f"{cs // 360_000}:{(cs % 360_000) // 6000:02d}:{(cs % 6000) // 100:02d}.{cs % 100:02d}"


def split_clauses(text: str) -> List[str]:
    out: List[str] = []
    for seg in text.split("|"):
        clean = re.sub(r"[。！？!?，,：:；;——……、]+$", "", seg.strip()).strip()
        clean = re.sub(r"[，,、]+", " ", clean).strip()
        clean = clean.replace("三D", "3D")
        if clean:
            out.append(clean)
    return out or [text.replace("|", "").strip()]


def build_subtitles(beats: List[Dict[str, Any]], srt_path: Path, ass_path: Path) -> None:
    srt_blocks, ass_events, cue_i = [], [], 1
    for b in beats:
        lines = split_clauses(b["text"])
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
Style: CinemaSub,Microsoft YaHei,46,&H00FFFFFF,&H000000FF,&H000A0806,&H88080604,1,0,0,0,100,100,1.5,0,1,3.5,1.8,2,72,72,585,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass_path.write_text(ass_header + "\n".join(ass_events) + "\n", encoding="utf-8")
    print(f"[SUB-EP03] 字幕生成完成: {srt_path} ({cue_i - 1} 行)", flush=True)


# =============================================================================
# 6. 剪映 V3 多轨草稿导出
# =============================================================================
def export_jianying_v3_draft(beats: List[Dict[str, Any]], clip_paths: List[Path], score_wav: Path, srt_path: Path) -> Path:
    import pyJianYingDraft as draft
    from pyJianYingDraft import AudioMaterial, AudioSegment, ClipSettings, TextBorder, TextSegment, TextStyle, TrackSpec, TrackType, VideoMaterial, VideoSegment, trange

    draft_root = OUTPUT_DIR / "jianying_drafts"
    draft_root.mkdir(parents=True, exist_ok=True)
    draft_name = "时空多米诺_EP03_V3深度精剪版"
    script = draft.DraftFolder(str(draft_root)).create_draft(draft_name, W, H, fps=FPS, allow_replace=True)

    t_vid = script.append_track(TrackSpec(TrackType.video, name="cinema_11shots_ep03"))
    v_cursor = 0.0
    for b, cpath in zip(beats, clip_paths):
        vmat = VideoMaterial(str(cpath.resolve()))
        seg_us = min(vmat.duration, int(round(b["duration_sec"] * 1_000_000)))
        script.add_segment(VideoSegment(vmat, trange(f"{v_cursor:.3f}s", seg_us)), t_vid)
        v_cursor += seg_us / 1_000_000.0

    t_nar = script.append_track(TrackSpec(TrackType.audio, name="voiceover_11beats"))
    for b in beats:
        amat = AudioMaterial(str(b["mp3"].resolve()))
        script.add_segment(AudioSegment(amat, trange(f"{b['speech_start_sec']:.3f}s", amat.duration), volume=1.15), t_nar)

    t_bgm = script.append_track(TrackSpec(TrackType.audio, name="template_c_desert_railroad"))
    bmat = AudioMaterial(str(score_wav.resolve()))
    script.add_segment(AudioSegment(bmat, trange(0, bmat.duration), volume=0.95), t_bgm)

    style_ref = TextSegment(
        "字幕参考", trange("0s", "1s"),
        style=TextStyle(size=9.5, bold=True, color=(1.0, 1.0, 1.0), align=1),
        border=TextBorder(color=(0.04, 0.03, 0.02), width=45.0),
        clip_settings=ClipSettings(transform_y=-0.38),
    )
    script.import_srt(str(srt_path.resolve()), track_name="subtitles_ep03_v3", style_reference=style_ref)
    script.save()
    out_dir = draft_root / draft_name
    print(f"[JIANYING-EP03] 剪映多轨草稿已生成: {out_dir}", flush=True)
    return out_dir


def main() -> None:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    ffmpeg_exe = find_ffmpeg()

    # 1) 合成 11 镜配音
    beats = generate_beat_voices(WORK_DIR / "audio")

    # 2) 制作全部 11 段视觉镜头
    clips_dir = WORK_DIR / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    clip_paths: List[Path] = []
    print("\n[VIDEO-EP03] 正在制作 11 段高密度视觉镜头（全原图带 AR 原理 + AFFINE 亚像素防抖）...", flush=True)
    for b in beats:
        out_c = clips_dir / f"{b['idx']:02d}_{b['id']}.mp4"
        if b["source"] == "3d":
            prepare_3d_clip_segment(b, out_c, ffmpeg_exe)
        elif b["source"] == "breach_fx":
            render_breach_waterfall_fx(b, out_c, ffmpeg_exe)
        elif b["source"] == "dual_photo":
            render_dual_photo_clip(b, out_c, ffmpeg_exe)
        else:
            render_photo_with_ar(b, out_c, ffmpeg_exe)
        print(f"  -> [OK] {out_c.name} ({b['duration_sec']:.2f}s, {b['source']})", flush=True)
        clip_paths.append(out_c)

    # 3) 拼接视频母带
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

    # 4) 模板 C 荒漠声景 + 防断字字幕
    score_wav = WORK_DIR / "soundtrack_template_c.wav"
    synthesize_template_c_soundtrack(beats, score_wav)

    srt_path = EP_DIR / "subtitles_v3.srt"
    ass_path = WORK_DIR / "subtitles_v3.ass"
    build_subtitles(beats, srt_path, ass_path)

    # 5) 最终烧录总装 + 无损内嵌海报封面轨（attached_pic）
    raw_final = WORK_DIR / "ep03_raw_final.mp4"
    final_mp4 = OUTPUT_DIR / "ep03_salton_sea_v3_final.mp4"
    cover_png = OUTPUT_DIR / "ep03_salton_sea_cover_9x16.png"

    a_inputs = ["-i", str(concat_vid), "-i", str(score_wav)]
    a_filters = ["[1:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=0.95[score]"]
    mix_labels = ["[score]"]
    for i, b in enumerate(beats):
        a_inputs.extend(["-i", str(b["mp3"])])
        d_ms = int(round(b["speech_start_sec"] * 1000))
        a_filters.append(f"[{i+2}:a]aformat=sample_rates=44100:channel_layouts=stereo,adelay={d_ms}|{d_ms},volume=1.18[v{i}]")
        mix_labels.append(f"[v{i}]")
    a_filters.append(f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=longest:dropout_transition=0:normalize=0,alimiter=limit=0.95[afinal]")
    ass_esc = ass_path.resolve().as_posix().replace(":", r"\:").replace("'", r"\'")
    fc_final = f"[0:v]ass='{ass_esc}'[vfinal];" + ";".join(a_filters)

    print(f"\n[MASTER-EP03] 正在总装最终 2 分钟 V3 成片 -> {raw_final}", flush=True)
    proc = subprocess.run(
        [
            ffmpeg_exe, "-y", *a_inputs, "-filter_complex", fc_final,
            "-map", "[vfinal]", "-map", "[afinal]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(raw_final),
        ],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        print(proc.stderr[-2000:])
        raise SystemExit(f"[ERROR] EP03 总装失败: {proc.returncode}")

    # 6) 无损内嵌海报封面轨（attached_pic），让 Windows 文件夹与手机相册第一眼直接显示电影海报
    if cover_png.exists():
        print(f"[COVER-EMBED] 正在无损内嵌海报封面轨 -> {final_mp4}", flush=True)
        proc2 = subprocess.run(
            [
                ffmpeg_exe, "-y", "-i", str(raw_final), "-i", str(cover_png),
                "-map", "0:v:0", "-map", "0:a:0", "-map", "1:v:0",
                "-c:v:0", "copy", "-c:a:0", "copy", "-c:v:1", "png",
                "-disposition:v:1", "attached_pic", "-movflags", "+faststart",
                str(final_mp4),
            ],
            capture_output=True, text=True,
        )
        if proc2.returncode != 0:
            print("[WARN] 内嵌封面轨失败，回退拷贝原始成片:", proc2.stderr[-600:])
            shutil.copy2(raw_final, final_mp4)
    else:
        shutil.copy2(raw_final, final_mp4)

    print(f"[DONE] EP03 V3 最终成片已导出: {final_mp4} ({final_mp4.stat().st_size / 1024 / 1024:.1f} MB)", flush=True)
    export_jianying_v3_draft(beats, clip_paths, score_wav, srt_path)


if __name__ == "__main__":
    main()
