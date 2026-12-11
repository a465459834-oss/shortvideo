#!/usr/bin/env python3
"""
06_assemble_ep02_v3.py
《异常坐标》EP 02 V3 两分钟深度重制版总装流水线：
  - 时长精准控制在 ~118–125 秒（12 个高密度分镜，零水词）
  - 彻底打破与 EP 01 的重复感：
    1) 视觉主色：午夜冷银 / 幽蓝法医风（forensic_teal）+ 翡翠绿安全山脊
    2) 3D 运镜：贴脸倒退拉升 / 0°正射突转68°俯冲 / 3D 幽蓝气云漫谷多边形 / 高原平推
    3) 原图 AR 原理叠加：全部 5 张真实历史/实景照片均内置动态法医/物理原理标注（杜绝裸图慢推！）
    4) 定制机制动画（S08）：高坡 +120m（氧气21%幸存）vs 谷底 -80m（1.5x重CO2灌满）海拔生死线剖面
    5) 全新三幕声景（模板 B）：64 BPM 深夜低频心跳双搏 + 稀疏 F# 小调冷钢琴单音 → 水下高压沸腾与冰冷峡谷风 → 0.4s 心跳骤停黑洞 → 清亮合成竖琴拨弦 Arpeggio
  - 自动输出：
    * output/ep02_lake_nyos_v3_final.mp4
    * output/jianying_drafts/异常坐标_EP02_V3深度精剪版/
    * output/ep02_lake_nyos_cover_9x16.png（电影海报级封面，同步附带 3:4 居中安全构图）
"""

from __future__ import annotations

import asyncio
import math
import re
import shutil
import subprocess
import wave
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EP_DIR = PROJECT_ROOT / "data" / "episodes" / "ep02_lake_nyos"
SHOTS_3D_DIR = PROJECT_ROOT / "output" / "ep02_lake_nyos_3d_shots_9x16"
ARCHIVAL_DIR = EP_DIR / "archival_v2"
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
# EP 02 V3 12 镜 2 分钟高密度导演表（严格对齐 storyboard_v3.md）
# =============================================================================
BEATS: List[Dict[str, Any]] = [
    {
        "id": "s01a_hook_poster",
        "source": "photo",
        "file": "../cover_art_raw.png",
        "crop_focus": (0.50, 0.52),
        "zoom_range": (1.02, 1.12),
        "ar_mode": "s01_hook_clean",
        "badge": "时空多米诺 02 // 1986 · 喀麦隆",
        "text": "一夜之间，|一千七百多人|悄无声息地彻底定格！",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+22%",
        "pitch": "-5Hz",
        "pre_pause": 0.12,
        "post_pause": 0.14,
        "impact": "thump",
    },
    {
        "id": "s01b_hook_red_lake",
        "source": "photo",
        "file": "02_nyos_1986_red.jpg",
        "crop_focus": (0.48, 0.50),
        "zoom_range": (1.03, 1.12),
        "ar_mode": "s01b_mystery_evidence",
        "badge": "REAL ARCHIVE // 1986 USGS 现场档案",
        "text": "没有爆炸，|没有火焰，|甚至没惊醒一只狗。|屋里锅灶都没倒，|唯独山顶原本湛蓝的尼奥斯湖，|一夜变成了诡异的铁锈红，|沿岸悬崖被巨浪|剃光了整整二十五米！",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+23%",
        "pitch": "-4Hz",
        "pre_pause": 0.06,
        "post_pause": 0.14,
        "impact": None,
    },
    {
        "id": "s02_3d_villages_silenced",
        "source": "3d",
        "clip": "shot_01_villages_silenced.mp4",
        "trim": (0.0, 4.8),
        "text": "清晨救援队沿山谷搜寻，|从三公里外的尼奥斯村，|到八公里的卡姆村，|一直延伸到|二十三公里外的苏布姆村，|四座村庄像同时被按下了暂停键。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+23%",
        "pitch": "-4Hz",
        "pre_pause": 0.06,
        "post_pause": 0.14,
        "impact": None,
    },
    {
        "id": "s04_3d_ridge_vs_valley",
        "source": "3d",
        "clip": "shot_02_ridge_vs_valley.mp4",
        "trim": (0.0, 4.8),
        "text": "更诡异的是地形规律：|住在山脊高坡上的人|全部安然无恙，|而低洼谷底几乎无一幸免。|凶手到底藏在哪里？",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+22%",
        "pitch": "-4Hz",
        "pre_pause": 0.06,
        "post_pause": 0.18,
        "impact": None,
    },
    {
        "id": "s05_highland_crust_ar",
        "source": "photo",
        "file": "04_valley_village.jpg",
        "crop_focus": (0.50, 0.45),
        "zoom_range": (1.03, 1.11),
        "ar_mode": "s05_crust_lock",
        "badge": "GEOLOGY // 热带深水 20 倍大气压锁气原理",
        "text": "科学家潜入两百零八米湖底才发现，|地下岩浆数百年来|不断渗出二氧化碳。|热带湖水上下不翻滚，|二十倍水压就像巨锁，|把上亿立方米气体死死压在湖底。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+24%",
        "pitch": "-3Hz",
        "pre_pause": 0.06,
        "post_pause": 0.16,
        "impact": None,
    },
    {
        "id": "s06_3d_volcanic_line",
        "source": "3d",
        "clip": "shot_03_volcanic_line.mp4",
        "trim": (0.0, 5.2),
        "text": "就像摇晃了几个世纪的巨型可乐！|沿着喀麦隆火山断裂带，|1984 年莫农湖刚发过预警，|两年后的深夜，|一次山体滑坡彻底拧开了|尼奥斯湖的瓶盖——|这是地球仅记录过两次的|湖底喷发！",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+25%",
        "pitch": "-1Hz",
        "pre_pause": 0.06,
        "post_pause": 0.18,
        "impact": "eruption",
    },
    {
        "id": "s07_red_iron_physics_ar",
        "source": "photo",
        "file": "02_nyos_1986_red.jpg",
        "crop_focus": (0.55, 0.56),
        "zoom_range": (1.12, 1.22),
        "ar_mode": "s07_iron_oxidize",
        "badge": "CHEMISTRY // 100m 翻涌与铁离子氧化变红原理",
        "text": "数十万吨气体沸腾冲起百米水柱，|掀起二十五米巨浪；|而湖底富含铁离子的冷水|被强行翻上水面，|一碰空气，|就氧化成了铁锈红。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+24%",
        "pitch": "-2Hz",
        "pre_pause": 0.06,
        "post_pause": 0.16,
        "impact": None,
    },
    {
        "id": "s08_elevation_deathline",
        "source": "elevation_fx",
        "badge": "PHYSICS // 1.5 倍空气密度 · 海拔生死线剖面解析",
        "text": "真正致命的，|是紧随其后的隐形气墙。|二氧化碳密度是空气的一点五倍，|它不会升天，|而是死死贴着地面，|像冰冷洪水一样灌满低洼谷底。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+24%",
        "pitch": "-2Hz",
        "pre_pause": 0.06,
        "post_pause": 0.16,
        "impact": None,
    },
    {
        "id": "s09_3d_gas_cloud_25km",
        "source": "3d",
        "clip": "shot_04_gas_cloud_25km.mp4",
        "trim": (0.0, 5.5),
        "text": "它以每小时五十公里|无声横扫整整二十五公里！|幸存者回忆闻到臭鸡蛋和火药味，|其实二氧化碳毫无气味，|那是大脑极度缺氧|产生的嗅觉幻觉。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+24%",
        "pitch": "-2Hz",
        "pre_pause": 0.06,
        "post_pause": 0.16,
        "impact": "thump",
    },
    {
        "id": "s10_mist_recharge_ar",
        "source": "photo",
        "file": "03_mist_valley.jpg",
        "crop_focus": (0.45, 0.50),
        "zoom_range": (1.04, 1.14),
        "ar_mode": "s10_recharge_alert",
        "badge": "WARNING // 湖底 CO2 持续回升监测",
        "text": "更可怕的是，|地底岩浆根本没停，|这颗水下炸弹|正在日复一日重新蓄满。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+20%",
        "pitch": "-5Hz",
        "pre_pause": 0.08,
        "post_pause": 0.44,  # 0.44s 心跳骤停黑洞
        "impact": None,
    },
    {
        "id": "s11_fountain_siphon_ar",
        "source": "photo",
        "file": "05_degas_fountain.jpg",
        "crop_focus": (0.39, 0.50),
        "zoom_range": (1.03, 1.11),
        "ar_mode": "s11_siphon_cutaway",
        "badge": "ENGINEERING // 200 米无电虹吸排气管原理透视",
        "text": "人类想出了一个天才方案：|往两百米湖底插进三根巨型吸管。|深水上升减压冒出气泡，|密度变轻，|不用一滴电|就能靠物理虹吸把毒气抽上天空，|化作常年喷涌的五十米白色喷泉。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+20%",
        "pitch": "-3Hz",
        "pre_pause": 0.14,
        "post_pause": 0.20,
        "impact": None,
        "is_twist_start": True,
    },
    {
        "id": "s12_3d_nyos_finale",
        "source": "3d",
        "clip": "shot_05_nyos_finale.mp4",
        "trim": (0.0, 5.2),
        "text": "如今尼奥斯湖八成以上的积气|已被安全排空。|人类没能关掉地底的火山，|却用三根管子|给大自然装上了一枚安全阀。|下期时空多米诺，|坐标转向 1905 年的加州荒漠，|一场意想不到的失控，|究竟如何改写了那片地图？|关注我，下期揭晓。",
        "voice": "zh-CN-YunjianNeural",
        "rate": "+22%",
        "pitch": "-3Hz",
        "pre_pause": 0.08,
        "post_pause": 0.60,
        "impact": None,
    },
]


async def _tts_one(text: str, out_mp3: Path, voice: str, rate: str, pitch: str) -> None:
    import edge_tts

    clean_text = text.replace("|", "")
    await edge_tts.Communicate(text=clean_text, voice=voice, rate=rate, pitch=pitch).save(str(out_mp3))


def probe_mp3_sec(mp3_path: Path) -> float:
    from mutagen.mp3 import MP3

    return float(MP3(str(mp3_path)).info.length)


def generate_beat_voices(audio_dir: Path) -> List[Dict[str, Any]]:
    audio_dir.mkdir(parents=True, exist_ok=True)
    results: List[Dict[str, Any]] = []
    cursor = 0.0
    print("[TTS-V3] 正在按 12 分镜紧凑节奏合成解说（目标 ~2 分钟）...", flush=True)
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
    print(f"[TTS-V3] 最终总时长: {cursor:.2f} 秒 ({cursor/60:.2f} 分钟)", flush=True)
    return results


# =============================================================================
# 原图 AR 法医/物理原理解析叠层（彻底杜绝干巴巴裸图！）
# =============================================================================
def create_vignette_mask(w: int, h: int) -> Image.Image:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx - w * 0.5) / (w * 0.56)
    ny = (yy - h * 0.48) / (h * 0.56)
    dist = np.sqrt(nx * nx + ny * ny)
    vign = np.clip((dist - 0.56) * 1.12, 0.0, 0.82)
    top_fade = np.clip((h * 0.25 - yy) / (h * 0.25), 0.0, 0.78)
    bot_fade = np.clip((yy - h * 0.68) / (h * 0.32), 0.0, 0.86)
    alpha = np.clip(np.maximum(vign, np.maximum(top_fade, bot_fade)), 0.0, 0.88)
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    rgba[:, :, 0], rgba[:, :, 1], rgba[:, :, 2] = 4, 8, 16
    rgba[:, :, 3] = (alpha * 255).astype(np.uint8)
    return Image.fromarray(rgba, mode="RGBA")


VIGNETTE_IMG = create_vignette_mask(W, H)


def draw_badge_teal(img_rgba: Image.Image, badge_text: str) -> None:
    if not badge_text:
        return
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)
    font = load_font(21, bold=True)
    bx, by = 46, 172
    bb = draw.textbbox((0, 0), badge_text, font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    draw.rounded_rectangle([bx, by, min(W - 40, bx + tw + 44), by + th + 22], radius=6, fill=(6, 12, 22, 208), outline=(56, 189, 248, 110), width=1)
    draw.rectangle([bx, by, bx + 5, by + th + 22], fill=(56, 189, 248, 255))
    draw.text((bx + 20, by + 9), badge_text, fill=(241, 245, 249, 245), font=font)
    img_rgba.alpha_composite(ov)


def draw_dashed_line(draw: ImageDraw.ImageDraw, p0: tuple[int, int], p1: tuple[int, int], color: tuple[int, int, int, int], width: int = 3, dash: int = 16, gap: int = 10) -> None:
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    dist = math.hypot(dx, dy)
    if dist < 1:
        return
    ux, uy = dx / dist, dy / dist
    pos = 0.0
    while pos < dist:
        e = min(dist, pos + dash)
        draw.line([(p0[0] + ux * pos, p0[1] + uy * pos), (p0[0] + ux * e, p0[1] + uy * e)], fill=color, width=width)
        pos += dash + gap


def draw_callout_box(draw: ImageDraw.ImageDraw, x: int, y: int, title: str, sub: str, accent: tuple[int, int, int, int], alpha_f: float = 1.0) -> None:
    if alpha_f <= 0.02:
        return
    f_t = load_font(26, bold=True)
    f_s = load_font(20, bold=False)
    bt = draw.textbbox((0, 0), title, font=f_t)
    bs = draw.textbbox((0, 0), sub, font=f_s) if sub else (0, 0, 0, 0)
    bw = max(bt[2] - bt[0], bs[2] - bs[0]) + 40
    bh = (bt[3] - bt[1]) + (bs[3] - bs[1] if sub else 0) + (32 if sub else 22)
    a_bg = int(218 * alpha_f)
    a_tx = int(248 * alpha_f)
    a_ac = int(accent[3] * alpha_f)
    draw.rounded_rectangle([x, y, x + bw, y + bh], radius=8, fill=(7, 12, 22, a_bg), outline=(148, 163, 184, int(100 * alpha_f)), width=1)
    draw.rectangle([x, y, x + 5, y + bh], fill=(accent[0], accent[1], accent[2], a_ac))
    draw.text((x + 18, y + 10), title, fill=(248, 250, 252, a_tx), font=f_t)
    if sub:
        draw.text((x + 18, y + 44), sub, fill=(203, 213, 225, int(230 * alpha_f)), font=f_s)


def draw_ar_overlay(img: Image.Image, ar_mode: str, t: float) -> None:
    """根据每张真实历史/实景照片，动态叠加定制的 AR 物理/法医/工程原理解析。"""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)

    if ar_mode == "s01_hook_clean":
        # 黄金 3.5 秒强悬念开屏（零剧透！绝不在开场泄露“高压封存”谜底！）
        f_hero = load_font(96, bold=True)
        f_sub = load_font(36, bold=True)
        hero_t = "一夜静音 25 公里"
        hb = draw.textbbox((0, 0), hero_t, font=f_hero)
        tx = (W - (hb[2] - hb[0])) // 2
        draw.text((tx + 5, 315), hero_t, fill=(0, 0, 0, 215), font=f_hero)
        draw.text((tx, 310), hero_t, fill=(255, 255, 255, 255), font=f_hero)
        sub_t = "没有爆炸 · 没有火焰 · 1700 余人无声定格"
        sb = draw.textbbox((0, 0), sub_t, font=f_sub)
        sw = sb[2] - sb[0]
        draw.rounded_rectangle([(W - sw) // 2 - 24, 434, (W + sw) // 2 + 24, 496], radius=8, fill=(153, 27, 27, 228), outline=(252, 165, 165, 215), width=2)
        draw.text(((W - sw) // 2, 442), sub_t, fill=(255, 255, 255, 255), font=f_sub)

    elif ar_mode == "s01b_mystery_evidence":
        # 第 4–10 秒硬切真实 1986 USGS 铁证：只抛出两个悬疑异常物证，保留“为什么变红”的谜底到 S07 闭环！
        p1 = min(1.0, max(0.0, (t - 0.10) / 0.22))
        p2 = min(1.0, max(0.0, (t - 0.42) / 0.22))
        if p1 > 0.02:
            draw.ellipse([360 - 10, 1110 - 10, 360 + 10, 1110 + 10], fill=(255, 255, 255, 240), outline=(239, 68, 68, 255), width=3)
            draw.line([(370, 1105), (500, 1020)], fill=(252, 165, 165, int(235 * p1)), width=2)
            draw_callout_box(draw, 440, 935, "湖水一夜变铁锈红", "前一天仍清澈湛蓝 · 原因成谜", (239, 68, 68, 255), p1)
        if p2 > 0.02:
            x_end = int(110 + 860 * p2)
            draw_dashed_line(draw, (110, 845), (x_end, 885), (245, 158, 11, int(235 * p2)), width=4)
            draw.ellipse([265 - 8, 852 - 8, 265 + 8, 852 + 8], fill=(255, 255, 255, 240), outline=(245, 158, 11, 255), width=3)
            draw.line([(265, 844), (265, 680)], fill=(253, 224, 71, int(230 * p2)), width=2)
            draw_callout_box(draw, 110, 585, "25 米巨浪冲刷线", "沿岸悬崖植被被连根剃光", (245, 158, 11, 255), p2)

    elif ar_mode == "s01_hook":
        # 前 2.5 秒震撼大字钩子标题 + 湖面深度靶标圆环
        f_hero = load_font(86, bold=True)
        f_sub = load_font(34, bold=True)
        fade_title = 1.0 if t < 0.58 else max(0.0, 1.0 - (t - 0.58) / 0.16)
        if fade_title > 0.02:
            a = int(255 * fade_title)
            hero_t = "一夜静音 25 公里"
            hb = draw.textbbox((0, 0), hero_t, font=f_hero)
            hw = hb[2] - hb[0]
            tx = (W - hw) // 2
            draw.text((tx + 4, 304), hero_t, fill=(0, 0, 0, int(200 * fade_title)), font=f_hero)
            draw.text((tx, 300), hero_t, fill=(255, 255, 255, a), font=f_hero)
            sub_t = "没有爆炸 · 没有火焰 · 全村却瞬间静止"
            sb = draw.textbbox((0, 0), sub_t, font=f_sub)
            sw = sb[2] - sb[0]
            draw.rounded_rectangle([(W - sw) // 2 - 22, 412, (W + sw) // 2 + 22, 468], radius=8, fill=(14, 116, 144, int(215 * fade_title)), outline=(125, 211, 252, a), width=2)
            draw.text(((W - sw) // 2, 418), sub_t, fill=(255, 255, 255, a), font=f_sub)

        # 湖心冷蓝深度靶标环（随进度展开）
        rp = min(1.0, t / 0.40)
        cx, cy = W // 2, 1020
        r = int(120 + 80 * rp)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(56, 189, 248, int(210 * rp)), width=3)
        draw.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=(255, 255, 255, 240), outline=(56, 189, 248, 255), width=3)
        draw.line([(cx, cy - 12), (cx + 120, cy - 170)], fill=(125, 211, 252, int(220 * rp)), width=2)
        draw_callout_box(draw, cx - 20, cy - 260, "火山口深水 -208m", "20 倍大气压高压封存区", (56, 189, 248, 255), rp)

    elif ar_mode == "s03_usgs_forensic":
        # 1986 USGS 锈红湖照：法医级标注 25m 植被冲刷线 + Fe2+ 铁离子氧化变红
        p1 = min(1.0, max(0.0, (t - 0.08) / 0.24))
        p2 = min(1.0, max(0.0, (t - 0.36) / 0.24))
        # 岸线 25m 巨浪冲刷水平虚线（穿过画面中上裸露褐土岸线 y ≈ 840）
        if p1 > 0.02:
            x_end = int(110 + 860 * p1)
            draw_dashed_line(draw, (110, 845), (x_end, 885), (245, 158, 11, int(235 * p1)), width=4)
            draw.ellipse([265 - 8, 852 - 8, 265 + 8, 852 + 8], fill=(255, 255, 255, 240), outline=(245, 158, 11, 255), width=3)
            draw.line([(265, 844), (265, 680)], fill=(253, 224, 71, int(230 * p1)), width=2)
            draw_callout_box(draw, 110, 585, "25 米巨浪冲刷线", "沿岸悬崖植被被连根撕光", (245, 158, 11, 255), p1)
        # 湖水 Fe2+ 铁离子氧化变红标注
        if p2 > 0.02:
            draw.ellipse([360 - 10, 1110 - 10, 360 + 10, 1110 + 10], fill=(255, 255, 255, 240), outline=(239, 68, 68, 255), width=3)
            draw.line([(370, 1105), (520, 1020)], fill=(252, 165, 165, int(235 * p2)), width=2)
            draw_callout_box(draw, 460, 935, "深层 Fe2+ 铁离子翻涌", "接触空气瞬间氧化变锈红", (239, 68, 68, 255), p2)

    elif ar_mode == "s05_crust_lock":
        # 喀麦隆火山高原实景下方叠加半透明地壳锁气透视原理图
        p = min(1.0, max(0.0, (t - 0.10) / 0.28))
        if p > 0.02:
            # 下半部透视工程遮罩板（y = 870..1300，位于字幕正上方）
            draw.rounded_rectangle([64, 860, W - 64, 1265], radius=14, fill=(6, 12, 24, int(214 * p)), outline=(56, 189, 248, int(145 * p)), width=2)
            f_h = load_font(25, bold=True)
            f_s = load_font(21, bold=False)
            draw.text((96, 884), "水下 208m 锁气物理机制（热带深水不翻滚）", fill=(125, 211, 252, int(250 * p)), font=f_h)
            # 三层结构条
            bars = [
                (938, "表层温水（0–50m）", "温度高、密度轻 → 像盖子浮在上方", (14, 116, 144, int(195 * p))),
                (1038, "深层冷水（50–208m）", "20 倍水压死锁上亿 m3 高压 CO2", (30, 58, 138, int(210 * p))),
                (1138, "火山岩浆通道（-208m 以下）", "数百年持续向湖底渗出二氧化碳", (153, 27, 27, int(210 * p))),
            ]
            for by, title, desc, col in bars:
                draw.rounded_rectangle([96, by, W - 96, by + 80], radius=8, fill=col)
                draw.text((120, by + 12), title, fill=(255, 255, 255, int(248 * p)), font=f_h)
                draw.text((120, by + 46), desc, fill=(226, 232, 240, int(235 * p)), font=f_s)
            # 向上渗透动态箭头
            arrow_y = int(1130 - ((t * 1.4) % 1.0) * 105)
            draw.line([(W - 150, 1145), (W - 150, arrow_y)], fill=(253, 224, 71, int(240 * p)), width=4)
            draw.polygon([(W - 162, arrow_y + 12), (W - 138, arrow_y + 12), (W - 150, arrow_y - 8)], fill=(253, 224, 71, int(240 * p)))

    elif ar_mode == "s07_iron_oxidize":
        # 翻涌动力学与铁离子氧化公式标注
        p = min(1.0, max(0.0, (t - 0.08) / 0.25))
        if p > 0.02:
            # 向上 100m 翻涌动态箭头群
            for ax in (320, 420, 520):
                ay_top = int(960 - ((t * 1.8 + ax * 0.002) % 1.0) * 280)
                draw.line([(ax, 1080), (ax, ay_top)], fill=(125, 211, 252, int(210 * p)), width=4)
                draw.polygon([(ax - 11, ay_top + 12), (ax + 11, ay_top + 12), (ax, ay_top - 8)], fill=(125, 211, 252, int(230 * p)))
            draw_callout_box(draw, 110, 560, "湖底喷发翻涌 100m", "深层富铁冷水被气泡柱强行掀上水面", (56, 189, 248, 255), p)
            draw_callout_box(draw, 390, 1060, "氧化反应：Fe2+ + O2 -> Fe2O3", "湖水一夜氧化成铁锈红（真相闭环）", (239, 68, 68, 255), p)

    elif ar_mode == "s10_recharge_alert":
        # 峡谷迷雾照 + 动态蓄气压力警报进度条
        p = min(1.0, max(0.0, (t - 0.10) / 0.25))
        if p > 0.02:
            bx, by, bw, bh = 90, 960, W - 180, 190
            draw.rounded_rectangle([bx, by, bx + bw, by + bh], radius=12, fill=(7, 12, 22, int(220 * p)), outline=(56, 189, 248, int(150 * p)), width=2)
            f_h = load_font(26, bold=True)
            f_s = load_font(21, bold=False)
            pct = int(58 + 34 * min(1.0, t / 0.85))
            draw.text((bx + 28, by + 22), "LAKE NYOS // 湖底 CO2 蓄气预警监测", fill=(125, 211, 252, int(250 * p)), font=f_h)
            draw.text((bx + bw - 140, by + 20), f"{pct}%", fill=(248, 113, 113, int(255 * p)), font=load_font(34, bold=True))
            # 进度槽与动态增长红蓝条
            draw.rounded_rectangle([bx + 28, by + 78, bx + bw - 28, by + 112], radius=8, fill=(30, 41, 59, 220))
            fill_w = int((bw - 56) * (pct / 100.0))
            draw.rounded_rectangle([bx + 28, by + 78, bx + 28 + fill_w, by + 112], radius=8, fill=(239, 68, 68, int(235 * p)))
            draw.text((bx + 28, by + 132), "地下岩浆持续注气 · 预计 15–30 年内再次突破临界水压", fill=(226, 232, 240, int(235 * p)), font=f_s)

    elif ar_mode == "s11_siphon_cutaway":
        # 王牌原图 AR 原理图解！直接在 50m 真实白色喷泉照片水面下透视画出 200m 无电虹吸排气管原理！
        p1 = min(1.0, max(0.0, (t - 0.08) / 0.20))
        p2 = min(1.0, max(0.0, (t - 0.30) / 0.22))
        # 喷泉喷口在裁切后的画面中位于 x ≈ 540, 水面 y ≈ 1410
        px = 542
        surf_y = 1410
        # 1) 湖面水平线 + 水下透视 200m 虚线管直插湖底（从 y=1410 画到 y=1740，避开字幕 y=1300）
        if p1 > 0.02:
            draw_dashed_line(draw, (80, surf_y), (W - 80, surf_y), (125, 211, 252, int(190 * p1)), width=2, dash=12, gap=8)
            pipe_bot = int(surf_y + 310 * p1)
            # 发光垂直虹吸管透视线
            draw.rectangle([px - 10, surf_y, px + 10, pipe_bot], fill=(52, 211, 153, int(90 * p1)), outline=(52, 211, 153, int(245 * p1)), width=3)
            # 管内向上流动的减压气泡粒子
            for k in range(6):
                by = pipe_bot - ((t * 1.5 + k / 6.0) % 1.0) * max(20, pipe_bot - surf_y)
                draw.ellipse([px - 6, by - 6, px + 6, by + 6], fill=(255, 255, 255, int(240 * p1)))

            # 上方标出真实 50m 白色喷泉
            draw.line([(px + 18, 760), (px + 110, 680)], fill=(52, 211, 153, int(235 * p1)), width=2)
            draw_callout_box(draw, 580, 580, "50 米常年白色喷泉", "毒气在空中迅速稀释消散", (52, 211, 153, 255), p1)

        if p2 > 0.02:
            # 左侧三步极简工程原理卡（位置 y = 780..1110，绝不挡住中间白色水柱和下方字幕！）
            draw.rounded_rectangle([48, 790, 488, 1110], radius=12, fill=(6, 12, 22, int(222 * p2)), outline=(52, 211, 153, int(180 * p2)), width=2)
            f_h = load_font(25, bold=True)
            f_s = load_font(21, bold=False)
            draw.text((70, 814), "无电物理虹吸 3 步原理", fill=(52, 211, 153, int(255 * p2)), font=f_h)
            steps = [
                ("01 管插 -200m 湖底", "直达高压二氧化碳富集层"),
                ("02 上升减压冒气泡", "管内水气混合密度骤降变轻"),
                ("03 零耗电自动自抽", "外部重水压差持续向上喷涌"),
            ]
            for idx_s, (st_t, st_d) in enumerate(steps):
                sy = 864 + idx_s * 78
                draw.text((70, sy), st_t, fill=(248, 250, 252, int(250 * p2)), font=load_font(22, bold=True))
                draw.text((70, sy + 30), st_d, fill=(203, 213, 225, int(235 * p2)), font=f_s)

            # 指向水下管道的标注
            draw.line([(px + 12, 1560), (620, 1560)], fill=(52, 211, 153, int(235 * p2)), width=2)
            draw_callout_box(draw, 622, 1510, "水下 -200m 虹吸管", "零电力永久自动排气", (52, 211, 153, 255), p2)

    img.alpha_composite(ov)


def render_photo_with_ar(beat: Dict[str, Any], out_mp4: Path, ffmpeg_exe: str) -> Path:
    src_path = ARCHIVAL_DIR / beat["file"]
    dur = float(beat["duration_sec"])
    n_frames = max(15, int(round(dur * FPS)))
    z0, z1 = beat.get("zoom_range", (1.03, 1.15))
    fx, fy = beat.get("crop_focus", (0.5, 0.5))
    badge = beat.get("badge", "")
    ar_mode = beat.get("ar_mode", "")

    with Image.open(src_path) as im:
        base = ImageOps.exif_transpose(im).convert("RGB")
        # 午夜法医冷银调色（S11 喷泉反转镜头保持略明亮通透）
        is_bright = ar_mode == "s11_siphon_cutaway"
        base = ImageEnhance.Color(base).enhance(0.86 if is_bright else 0.76)
        base = ImageEnhance.Contrast(base).enhance(1.14 if is_bright else 1.18)
        base = ImageEnhance.Brightness(base).enhance(0.92 if is_bright else 0.84)

    src_w, src_h = base.size
    target_ratio = W / float(H)
    if src_w / float(src_h) > target_ratio:
        crop_h0, crop_w0 = src_h, src_h * target_ratio
    else:
        crop_w0, crop_h0 = src_w, src_w / target_ratio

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
            # 浮点亚像素仿射变换（Image.Transform.AFFINE），彻底消除 Image.crop() 整数取整导致的 1px 步进画面抖动！
            sx = cw / float(W)
            sy = ch / float(H)
            tx = cx - cw / 2.0
            ty = cy - ch / 2.0
            frame = base.transform(
                (W, H),
                Image.Transform.AFFINE,
                (sx, 0.0, tx, 0.0, sy, ty),
                resample=Image.Resampling.BICUBIC,
            ).convert("RGBA")
            frame.alpha_composite(VIGNETTE_IMG)
            if ar_mode:
                draw_ar_overlay(frame, ar_mode, t)
            draw_badge_teal(frame, badge)
            frame.convert("RGB").save(frames_dir / f"f_{i+1:04d}.jpg", quality=95)

        subprocess.run(
            [ffmpeg_exe, "-y", "-framerate", str(FPS), "-i", str(frames_dir / "f_%04d.jpg"), "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", str(out_mp4)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    finally:
        shutil.rmtree(frames_dir, ignore_errors=True)
    return out_mp4


# =============================================================================
# 全新定制机制动画（S08）：海拔生死线剖面（高坡 +120m 绿区幸存 vs 谷底 -80m 1.5x CO2 灌满）
# =============================================================================
def render_elevation_deathline_fx(beat: Dict[str, Any], out_mp4: Path, ffmpeg_exe: str) -> Path:
    dur = float(beat["duration_sec"])
    n_frames = max(15, int(round(dur * FPS)))
    frames_dir = WORK_DIR / f"_frames_{beat['id']}"
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    f_big = load_font(48, bold=True)
    f_med = load_font(26, bold=True)
    f_sm = load_font(21, bold=False)

    try:
        for i in range(n_frames):
            t = i / float(max(1, n_frames - 1))
            img = Image.new("RGBA", (W, H), (5, 10, 18, 255))
            draw = ImageDraw.Draw(img)

            for gx in range(0, W, 60):
                draw.line([(gx, 0), (gx, H)], fill=(30, 41, 59, 60), width=1)
            for gy in range(0, H, 60):
                draw.line([(0, gy), (W, gy)], fill=(30, 41, 59, 60), width=1)

            # 顶部物理对比抬头
            banner = "CO2 密度 = 1.5x 空气（贴地淹没谷底）"
            bb = draw.textbbox((0, 0), banner, font=f_big)
            bw = bb[2] - bb[0]
            draw.rounded_rectangle([(W - bw) // 2 - 26, 258, (W + bw) // 2 + 26, 336], radius=10, fill=(12, 74, 110, 220), outline=(56, 189, 248, 255), width=2)
            draw.text(((W - bw) // 2, 268), banner, fill=(255, 255, 255, 255), font=f_big)

            # 地形剖面曲线：左高（山脊 +120m, y=640）→ 右低（谷底 -80m, y=1180）→ 右缘微升（y=1020）
            terrain = [(0, 620), (310, 640), (470, 820), (650, 1160), (920, 1170), (W, 990), (W, H), (0, H)]
            draw.polygon(terrain, fill=(17, 25, 39, 255), outline=(100, 116, 139, 170))

            # 高坡安全村落小屋（x=150..260, y=580..640）
            for hx in (120, 200):
                draw.rectangle([hx, 592, hx + 52, 636], fill=(16, 185, 129, 220), outline=(167, 243, 208, 255), width=2)
                draw.polygon([(hx - 8, 594), (hx + 60, 594), (hx + 26, 560)], fill=(52, 211, 153, 240))
            # 谷底村落小屋（x=680..850, y=1120..1165）
            for hx in (690, 775, 855):
                draw.rectangle([hx, 1122, hx + 46, 1164], fill=(51, 65, 85, 230), outline=(148, 163, 184, 210), width=2)
                draw.polygon([(hx - 6, 1124), (hx + 52, 1124), (hx + 23, 1094)], fill=(71, 85, 105, 230))

            # 动态上涨并沿坡灌入谷底的幽蓝高密度 CO2 气层（半透明 alpha_composite！）
            fill_prog = min(1.0, t / 0.72)
            gas_surface_y = int(1170 - fill_prog * 275)  # 涨至 y ≈ 895（远低于山脊 y=640，完全淹没谷底 y=1160！）
            fx = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            fdraw = ImageDraw.Draw(fx)
            if fill_prog > 0.02:
                gas_poly = [(450 + int((gas_surface_y - 820) * 0.52), gas_surface_y), (W, gas_surface_y), (W, 990), (920, 1170), (650, 1160)]
                fdraw.polygon(gas_poly, fill=(56, 189, 248, 92))
                draw_dashed_line(fdraw, (420, gas_surface_y), (W - 20, gas_surface_y), (186, 230, 253, 235), width=3)
                # 向下灌流的箭头
                for k in range(3):
                    ap = ((t * 1.4 + k * 0.33) % 1.0)
                    ax = int(430 + ap * 240)
                    ay = int(750 + ap * 300)
                    fdraw.line([(ax - 24, ay - 30), (ax, ay)], fill=(125, 211, 252, 235), width=4)
                    fdraw.polygon([(ax + 6, ay + 6), (ax - 12, ay - 2), (ax - 2, ay - 14)], fill=(125, 211, 252, 245))
            img.alpha_composite(fx)

            draw = ImageDraw.Draw(img)
            # 绿色安全线标注（高坡）
            draw_dashed_line(draw, (40, 640), (390, 640), (52, 211, 153, 220), width=2)
            draw_callout_box(draw, 64, 430, "山脊高坡 (+120m)", "氧气 21% 正常 · 居民幸存", (52, 211, 153, 255), 1.0)

            # 谷底实时 CO2 浓度与氧气归零警示
            co2_pct = int(fill_prog * 22)
            o2_pct = max(2, int(21 - fill_prog * 19))
            draw_callout_box(draw, 480, 960, f"低洼谷底 (-80m) · CO2 {co2_pct}%", f"氧气骤降至 {o2_pct}% · 贴地无声淹没", (56, 189, 248, 255), min(1.0, t / 0.25))

            draw_badge_teal(img, beat.get("badge", ""))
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


# =============================================================================
# 全新声景模板 B（彻底告别 EP01 钟表滴答 + D 小调大提琴！）
# 64 BPM 深夜低频心跳双搏 + 稀疏冰冷 F# 小调单键钢琴 → 水下沸腾与冰冷峡谷风
# → 0.4s 心跳骤停黑洞 → 清亮通透的合成竖琴/拨弦 Arpeggio
# =============================================================================
def write_wav_stereo(path: Path, left: np.ndarray, right: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    l_pcm = (np.clip(left, -0.96, 0.96) * 32767.0).astype(np.int16)
    r_pcm = (np.clip(right, -0.96, 0.96) * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.column_stack((l_pcm, r_pcm)).ravel().tobytes())


def add_heartbeat(left: np.ndarray, right: np.ndarray, t_sec: float, amp: float = 0.42) -> None:
    """合成低沉真实的双搏心跳 (Lub-Dub)。"""
    n = len(left)
    for offset, f0, f1, scale in ((0.0, 74.0, 38.0, 1.0), (0.24, 62.0, 34.0, 0.72)):
        i0 = int((t_sec + offset) * SR)
        d = int(0.18 * SR)
        if 0 <= i0 and i0 + d < n:
            tt = np.arange(d, dtype=np.float32) / SR
            ph = 2.0 * np.pi * np.cumsum(f0 * np.exp(-12.0 * tt) + f1) / SR
            beat = np.sin(ph) * np.exp(-16.0 * tt) * scale * amp
            atk = int(0.012 * SR)
            beat[:atk] *= np.linspace(0.0, 1.0, atk)
            left[i0 : i0 + d] += beat
            right[i0 : i0 + d] += beat


def add_cold_piano_note(left: np.ndarray, right: np.ndarray, t_sec: float, freq: float, amp: float = 0.22, pan: float = 0.5) -> None:
    """稀疏冰冷的高音单键悬疑钢琴（带轻微钟鸣泛音与长尾混响感）。"""
    n = len(left)
    i0 = int(t_sec * SR)
    d = int(3.2 * SR)
    if 0 <= i0 and i0 + d < n:
        tt = np.arange(d, dtype=np.float32) / SR
        sig = (
            0.62 * np.sin(2.0 * np.pi * freq * tt) * np.exp(-1.45 * tt)
            + 0.24 * np.sin(2.0 * np.pi * freq * 2.0 * tt) * np.exp(-2.8 * tt)
            + 0.09 * np.sin(2.0 * np.pi * freq * 3.01 * tt) * np.exp(-4.5 * tt)
        )
        atk = int(0.012 * SR)
        sig[:atk] *= np.linspace(0.0, 1.0, atk)
        left[i0 : i0 + d] += sig * amp * (1.0 - pan * 0.4)
        right[i0 : i0 + d] += sig * amp * (0.6 + pan * 0.4)


def add_harp_pluck(left: np.ndarray, right: np.ndarray, t_sec: float, freq: float, amp: float = 0.20, pan: float = 0.5) -> None:
    """清亮通透的合成竖琴/拨弦（反转后的理性工程之光）。"""
    n = len(left)
    i0 = int(t_sec * SR)
    d = int(1.9 * SR)
    if 0 <= i0 and i0 + d < n:
        tt = np.arange(d, dtype=np.float32) / SR
        sig = (
            0.68 * np.sin(2.0 * np.pi * freq * tt) * np.exp(-2.4 * tt)
            + 0.26 * np.sin(2.0 * np.pi * freq * 2.0 * tt) * np.exp(-4.2 * tt)
            + 0.10 * np.sin(2.0 * np.pi * freq * 3.0 * tt) * np.exp(-6.8 * tt)
        )
        atk = int(0.006 * SR)
        sig[:atk] *= np.linspace(0.0, 1.0, atk)
        left[i0 : i0 + d] += sig * amp * (1.0 - pan * 0.5)
        right[i0 : i0 + d] += sig * amp * (0.5 + pan * 0.5)


def synthesize_template_b_soundtrack(beats: List[Dict[str, Any]], out_wav: Path) -> Path:
    total_sec = beats[-1]["end_sec"]
    n = int(math.ceil(total_sec * SR))
    left = np.zeros(n, dtype=np.float32)
    right = np.zeros(n, dtype=np.float32)

    twist_beat = next((b for b in beats if b.get("is_twist_start")), beats[-2])
    eruption_start = beats[5]["start_sec"]  # S06 湖底喷发
    silence_end = twist_beat["start_sec"] + 0.04
    silence_start = max(0.0, silence_end - 0.44)

    # 1) 64 BPM 深夜低频心跳双搏（高潮略加速至 78 BPM，反转前彻底骤停！）
    hb_t = 0.10
    while hb_t < silence_start - 0.35:
        in_climax = hb_t >= eruption_start
        bpm = 78.0 if in_climax else 64.0
        add_heartbeat(left, right, hb_t, amp=0.46 if in_climax else 0.38)
        hb_t += 60.0 / bpm

    # 2) 稀疏冰冷 F# 小调单键悬疑钢琴（含诡异减五度 C5，只在悬疑前中段点缀，绝不喧宾夺主）
    cold_notes = [739.99, 523.25, 659.25, 587.33, 739.99, 493.88, 554.37, 523.25]  # F#5, C5, E5, D5...
    pt, pi = 1.6, 0
    while pt < silence_start - 1.2:
        add_cold_piano_note(left, right, pt, cold_notes[pi % len(cold_notes)], amp=0.17, pan=0.25 if pi % 2 == 0 else 0.75)
        pt += 3.8 if pt < eruption_start else 2.8
        pi += 1

    # 3) 纯净无杂音深水低频和声铺底（彻底移除白噪声滤波，根治中间段 55s-109s 的沙沙杂音！）
    if int(silence_start * SR) > 0:
        wlen = int(silence_start * SR)
        wt = np.arange(wlen, dtype=np.float32) / SR
        # 极低频深水 F#1 (46.25Hz) + C#2 (69.30Hz) + F#2 (92.50Hz) 纯净正弦/泛音呼吸垫底，高潮段柔和加强，零高频沙沙噪声
        breath = 0.78 + 0.22 * np.sin(2.0 * np.pi * 0.14 * wt)
        # 平滑过渡高潮增益（2秒斜坡，消除任何突变台阶）
        climax_ramp = np.clip((wt - eruption_start) / 2.0, 0.0, 1.0)
        gain = (0.09 + 0.07 * climax_ramp) * breath
        sub = (
            0.58 * np.sin(2.0 * np.pi * 46.25 * wt)
            + 0.28 * np.sin(2.0 * np.pi * 69.30 * wt)
            + 0.14 * np.sin(2.0 * np.pi * 92.50 * wt)
        ) * gain
        fade_in = min(int(1.2 * SR), wlen // 4)
        fade_end = min(int(0.40 * SR), wlen // 4)
        sub[:fade_in] *= np.linspace(0.0, 1.0, fade_in)
        sub[-fade_end:] *= np.linspace(1.0, 0.0, fade_end)
        left[:wlen] += sub
        right[:wlen] += sub

    # 4) 0.44 秒绝对心跳骤停黑洞
    left[int(silence_start * SR) : int(silence_end * SR)] = 0.0
    right[int(silence_start * SR) : int(silence_end * SR)] = 0.0

    # 5) 反转后（S11–S12）：清亮通透的合成竖琴/拨弦分解和弦（F# 大调 / A 大调明亮理性光感！）
    arp_notes = [293.66, 369.99, 440.00, 587.33, 440.00, 369.99, 329.63, 440.00, 554.37, 659.25, 554.37, 440.00]
    at, ai = silence_end + 0.12, 0
    while at < total_sec - 1.2:
        add_harp_pluck(left, right, at, arp_notes[ai % len(arp_notes)], amp=0.19, pan=(ai % 4) / 3.0)
        at += 0.42
        ai += 1

    # 反转温暖清亮高频气流垫底
    ri0 = int(silence_end * SR)
    if ri0 < n:
        rt = np.arange(n - ri0, dtype=np.float32) / SR
        pad = 0.09 * np.sin(2 * np.pi * 146.83 * rt) + 0.07 * np.sin(2 * np.pi * 220.0 * rt) + 0.05 * np.sin(2 * np.pi * 293.66 * rt)
        fi, fo = min(int(0.8 * SR), len(rt) // 3), min(int(1.6 * SR), len(rt) // 2)
        pad[:fi] *= np.linspace(0.0, 1.0, fi)
        pad[-fo:] *= np.linspace(1.0, 0.0, fo)
        left[ri0:] += pad
        right[ri0:] += pad

    # 6) 关键冲击点（水下喷发闷响 / 气浪低频压迫）
    for b in beats:
        imp = b.get("impact")
        if not imp:
            continue
        idx0 = int(b["start_sec"] * SR)
        bdur = int((1.4 if imp == "eruption" else 0.9) * SR)
        if idx0 + bdur < n:
            bt = np.arange(bdur, dtype=np.float32) / SR
            ph = 2.0 * np.pi * np.cumsum(88.0 * np.exp(-3.2 * bt) + 32.0) / SR
            hit = 0.58 * np.sin(ph) * np.exp(-2.8 * bt)
            atk = int(0.012 * SR)
            hit[:atk] *= np.linspace(0.0, 1.0, atk)
            left[idx0 : idx0 + bdur] += hit * 0.55
            right[idx0 : idx0 + bdur] += hit * 0.55

    # 7) 人声自动闪避（人声开口压低配乐至 0.48，停顿自然浮升至 0.94）
    duck = np.full(n, 0.94, dtype=np.float32)
    for b in beats:
        duck[max(0, int(b["speech_start_sec"] * SR)) : min(n, int(b["speech_end_sec"] * SR))] = 0.48
    duck_s = np.convolve(duck, np.ones(int(0.14 * SR), dtype=np.float32) / int(0.14 * SR), mode="same")
    write_wav_stereo(out_wav, left * duck_s, right * duck_s)
    print(f"[SCORE-B] 模板 B 声景（心跳+冷钢琴+竖琴反转）合成完成: {out_wav} (静音黑洞 {silence_start:.2f}s–{silence_end:.2f}s)", flush=True)
    return out_wav


# =============================================================================
# 电影海报级封面合成器（告别“纯地图当封面太 Low”！）
# =============================================================================
def build_cinema_poster_cover(out_png: Path) -> Path:
    """
    优先使用 AI 生成的电影级无字主视觉 cover_art_raw.png；若未生成则用真实火山湖 + 1986 锈红湖法医上下对切。
    在其上叠加高清杂志大片级中文主标题、悬念副标题与极简《异常坐标》系列标！
    """
    raw_art = EP_DIR / "cover_art_raw.png"
    if raw_art.exists():
        with Image.open(raw_art) as im:
            bg = ImageOps.fit(im.convert("RGB"), (W, H), method=Image.Resampling.LANCZOS).convert("RGBA")
    else:
        with Image.open(ARCHIVAL_DIR / "01_nyos_crater.jpg") as im:
            bg = ImageOps.fit(im.convert("RGB"), (W, H), method=Image.Resampling.LANCZOS).convert("RGBA")

    # 顶部与底部柔和暗幕，确保文字在缩略图上一眼清晰、居中适配 3:4 裁切
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    alpha_top = np.clip((0.46 - yy) / 0.46, 0.0, 1.0) ** 1.3 * 0.78
    alpha_bot = np.clip((yy - 0.62) / 0.38, 0.0, 1.0) ** 1.2 * 0.82
    a_arr = (np.clip(np.maximum(alpha_top, alpha_bot), 0.0, 0.88) * 255).astype(np.uint8)
    g_np = np.zeros((H, W, 4), dtype=np.uint8)
    g_np[:, :, 0], g_np[:, :, 1], g_np[:, :, 2] = 4, 9, 18
    g_np[:, :, 3] = np.repeat(a_arr, W, axis=1)
    bg.alpha_composite(Image.fromarray(g_np, mode="RGBA"))

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(ov)

    # 1) 极简系列档案顶标（居中靠上，进入 3:4 裁切安全区 y = 310）
    tag = "SPACETIME DOMINO // 时空多米诺 02"
    f_tag = load_font(26, bold=True)
    tb = draw.textbbox((0, 0), tag, font=f_tag)
    tw = tb[2] - tb[0]
    tx = (W - tw) // 2
    draw.rounded_rectangle([tx - 24, 295, tx + tw + 24, 345], radius=6, fill=(7, 15, 28, 205), outline=(56, 189, 248, 175), width=2)
    draw.text((tx, 303), tag, fill=(186, 230, 253, 250), font=f_tag)

    # 2) 超大高反差双行杂志大片主标题（手机小图一眼炸出！）
    f_l1 = load_font(128, bold=True)
    f_l2 = load_font(138, bold=True)
    l1 = "一夜静音"
    l2_a, l2_b = "25", " 公里"
    b1 = draw.textbbox((0, 0), l1, font=f_l1)
    x1 = (W - (b1[2] - b1[0])) // 2
    draw.text((x1 + 6, 386), l1, fill=(0, 0, 0, 210), font=f_l1)
    draw.text((x1, 380), l1, fill=(255, 255, 255, 255), font=f_l1)

    ba = draw.textbbox((0, 0), l2_a, font=f_l2)
    bb = draw.textbbox((0, 0), l2_b, font=f_l2)
    w_tot = (ba[2] - ba[0]) + (bb[2] - bb[0])
    x2 = (W - w_tot) // 2
    draw.text((x2 + 6, 534), l2_a, fill=(0, 0, 0, 220), font=f_l2)
    draw.text((x2, 528), l2_a, fill=(56, 189, 248, 255), font=f_l2)
    x2b = x2 + (ba[2] - ba[0])
    draw.text((x2b + 6, 534), l2_b, fill=(0, 0, 0, 220), font=f_l2)
    draw.text((x2b, 528), l2_b, fill=(255, 255, 255, 255), font=f_l2)

    # 3) 强悬念撞色副标题条（一眼勾起点击欲）
    sub = "没有爆炸没有火 · 千人却同时静止"
    f_sub = load_font(40, bold=True)
    sb = draw.textbbox((0, 0), sub, font=f_sub)
    sw = sb[2] - sb[0]
    sx = (W - sw) // 2
    draw.rounded_rectangle([sx - 30, 704, sx + sw + 30, 774], radius=10, fill=(153, 27, 27, 232), outline=(252, 165, 165, 210), width=2)
    draw.text((sx, 712), sub, fill=(255, 255, 255, 255), font=f_sub)

    # 4) 底部极简真实地理档案坐标角标（避开抖音底栏，置于 y = 1485）
    coord = "6.4383° N  10.2986° E // 1986 喀麦隆尼奥斯湖"
    f_co = load_font(26, bold=True)
    cb = draw.textbbox((0, 0), coord, font=f_co)
    cx = (W - (cb[2] - cb[0])) // 2
    draw.text((cx + 2, 1487), coord, fill=(0, 0, 0, 210), font=f_co)
    draw.text((cx, 1485), coord, fill=(186, 230, 253, 235), font=f_co)

    bg.alpha_composite(ov)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    bg.convert("RGB").save(out_png, format="PNG")
    print(f"[COVER] 电影海报级封面已导出: {out_png}", flush=True)
    return out_png


def fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    return f"{ms // 3_600_000:02d}:{(ms % 3_600_000) // 60_000:02d}:{(ms % 60_000) // 1000:02d},{ms % 1000:03d}"


def fmt_ass(sec: float) -> str:
    cs = max(0, int(round(sec * 100)))
    return f"{cs // 360_000}:{(cs % 360_000) // 6000:02d}:{(cs % 6000) // 100:02d}.{cs % 100:02d}"


def split_clauses(text: str, max_len: int = 16) -> List[str]:
    """中文智能语义分行：若包含人工软断句符 '|' 则严格按语义断句并清除末尾标点；否则自动按语义边界居中平分。"""
    if "|" in text:
        out: List[str] = []
        for seg in text.split("|"):
            clean = re.sub(r"[。！？!?，,：:；;——……、]+$", "", seg.strip()).strip()
            clean = re.sub(r"[，,、]+", " ", clean).strip()
            if clean:
                out.append(clean)
        return out or [text.replace("|", "").strip()]

    raw_parts = [p.strip() for p in re.split(r"[。！？!?，,：:；;——……、]+", text) if p.strip()]
    # 若相邻极短句（<=3字）则与下一句合理合并避免一闪而过
    parts: List[str] = []
    for p in raw_parts:
        if parts and len(parts[-1]) <= 3 and len(parts[-1]) + len(p) <= max_len:
            parts[-1] = parts[-1] + " " + p
        else:
            parts.append(p)

    # 适合在其“后方”切分的中文语义边界字（助词、方位词、量词、常见句中停顿词）
    split_after = set("的地得了着里中上下前后时外内把被却而就才到为于米年万倍度村湖管海墙浪雾氧水气风 ")
    # 绝对禁止在其“后方”切分的前缀/修饰字，避免腰斩双字/四字词
    no_split_after = set("一二三四五六七八九十百千万几这那每全所有无不非最极更太很正刚仍已悄彻底无声铁锈")

    def smart_split_one(s: str) -> List[str]:
        if len(s) <= max_len:
            return [s]
        # 计算需要拆成的行数（尽量均匀，每行 >= 5 字）
        n_lines = math.ceil(len(s) / float(max_len))
        target = len(s) / float(n_lines)
        # 在 target 附近寻找最佳语义切分点
        best_idx = int(round(target))
        best_score = -999.0
        lo = max(4, int(target) - 4)
        hi = min(len(s) - 4, int(target) + 4)
        for idx in range(lo, hi + 1):
            ch_prev = s[idx - 1]
            ch_next = s[idx]
            # 严禁切断连续数字/英文（如 1986、CO2、25m）
            if ch_prev.isascii() and ch_prev.isalnum() and ch_next.isascii() and ch_next.isalnum():
                continue
            score = -abs(idx - target) * 1.2
            if ch_prev in split_after:
                score += 4.5
            if ch_prev in no_split_after:
                score -= 5.0
            if ch_next in set("的了着地得"):
                score -= 6.0
            if score > best_score:
                best_score = score
                best_idx = idx
        left_part = s[:best_idx].strip()
        right_part = s[best_idx:].strip()
        return [left_part] + smart_split_one(right_part)

    lines: List[str] = []
    for p in parts:
        lines.extend(smart_split_one(p))
    return [ln for ln in lines if ln] or [text.strip()]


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
Style: CinemaSub,Microsoft YaHei,46,&H00FFFFFF,&H000000FF,&H00060C18,&H8804070D,1,0,0,0,100,100,1.5,0,1,3.5,1.8,2,72,72,585,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass_path.write_text(ass_header + "\n".join(ass_events) + "\n", encoding="utf-8")


def export_jianying_v3_draft(beats: List[Dict[str, Any]], clip_paths: List[Path], score_wav: Path, srt_path: Path) -> Path:
    import pyJianYingDraft as draft
    from pyJianYingDraft import AudioMaterial, AudioSegment, ClipSettings, TextBorder, TextSegment, TextStyle, TrackSpec, TrackType, VideoMaterial, VideoSegment, trange

    draft_root = OUTPUT_DIR / "jianying_drafts"
    draft_root.mkdir(parents=True, exist_ok=True)
    draft_name = "时空多米诺_EP02_V3深度精剪版"
    script = draft.DraftFolder(str(draft_root)).create_draft(draft_name, W, H, fps=FPS, allow_replace=True)

    t_vid = script.append_track(TrackSpec(TrackType.video, name="cinema_12shots_v3"))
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

    t_bgm = script.append_track(TrackSpec(TrackType.audio, name="template_b_heartbeat_piano"))
    bmat = AudioMaterial(str(score_wav.resolve()))
    script.add_segment(AudioSegment(bmat, trange(0, bmat.duration), volume=0.95), t_bgm)

    style_ref = TextSegment(
        "字幕参考", trange("0s", "1s"),
        style=TextStyle(size=9.5, bold=True, color=(1.0, 1.0, 1.0), align=1),
        border=TextBorder(color=(0.03, 0.05, 0.09), width=45.0),
        clip_settings=ClipSettings(transform_y=-0.38),
    )
    script.import_srt(str(srt_path.resolve()), track_name="subtitles_v3", style_reference=style_ref)
    script.save()
    out_dir = draft_root / draft_name
    print(f"[JIANYING-V3] 剪映 V3 多轨草稿已生成: {out_dir}", flush=True)
    return out_dir


def main() -> None:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    ffmpeg_exe = find_ffmpeg()

    # 0) 生成海报级封面
    build_cinema_poster_cover(OUTPUT_DIR / "ep02_lake_nyos_cover_9x16.png")

    # 1) 12 分镜紧凑情绪解说
    beats = generate_beat_voices(WORK_DIR / "audio")

    # 2) 制作全部 12 段视频（3D 幽蓝镜头 + 原图 AR 原理叠加 + 海拔生死线剖面动画）
    clips_dir = WORK_DIR / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    clip_paths: List[Path] = []
    print("\n[VIDEO-V3] 正在制作 12 段高密度视觉镜头（全原图带 AR 原理解析）...", flush=True)
    for b in beats:
        out_c = clips_dir / f"{b['idx']:02d}_{b['id']}.mp4"
        if b["source"] == "3d":
            prepare_3d_clip_segment(b, out_c, ffmpeg_exe)
        elif b["source"] == "elevation_fx":
            render_elevation_deathline_fx(b, out_c, ffmpeg_exe)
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

    # 4) 模板 B 声景 + 字幕
    score_wav = WORK_DIR / "soundtrack_template_b.wav"
    synthesize_template_b_soundtrack(beats, score_wav)

    srt_path = EP_DIR / "subtitles_v3.srt"
    ass_path = WORK_DIR / "subtitles_v3.ass"
    build_subtitles(beats, srt_path, ass_path)

    # 5) 最终封装
    final_mp4 = OUTPUT_DIR / "ep02_lake_nyos_v3_final.mp4"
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

    print(f"\n[MASTER-V3] 正在总装最终 2 分钟 V3 成片 -> {final_mp4}", flush=True)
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
        raise SystemExit(f"[ERROR] V3 最终总装失败: {proc.returncode}")

    print(f"[DONE] EP02 V3 最终成片已导出: {final_mp4} ({final_mp4.stat().st_size / 1024 / 1024:.1f} MB)", flush=True)
    export_jianying_v3_draft(beats, clip_paths, score_wav, srt_path)


if __name__ == "__main__":
    main()
