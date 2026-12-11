#!/usr/bin/env python3
"""
06_assemble_ep03_v8.py
《经纬卷宗 // 时空多米诺 03》1905 加州索尔顿海 · V8 工业化 60fps 融合总装流水线：
  - 统一 Obsidian & Amber 黑曜石宽银幕画框（9:16 1080×1920 @ 60fps，居中 16:9 宽银幕 1080×608 + 永久朱砂方印「经纬/卷宗」）
  - 三轨视觉无缝融合：
    1) 60fps Three.js V17 奢华精装翻书 + 2.5D 等高线 6 枚多米诺沙盘（M01）与 3D 流体决口红警（M05）
    2) MapLibre GL 3D 真实高清卫星镜头（装入居中 16:9 黑曜石宽银幕框）
    3) 6 张目测筛选的真实历史档案/实景照片（AFFINE 亚像素防抖 + 瑞士风琥珀 AR 原理标注）
  - 院线级混音：
    * V17 开场 5 处毫秒级拟音（0ms 皮革 / 540&760ms 棉纸翻页 / 1120ms 全息脉冲 / 1660ms 64→24Hz 铁砧钢印 / 1750ms 穿镜 Whoosh）
    * 模板 C 荒漠铁道声景 + 真实 RBJ 二阶 Peaking EQ（2700Hz, Q=1.4, -5.0dB 挖频让出人声频段）
    * 解说开口前 0.20s 预闪避 + 反转前 0.42s 绝对静音黑洞（100% 零白噪声）
  - 字幕严格锚定 bottom: 24.5%（MarginV=470），显式 '|' 零断字
  - 终版 MP4 无损内嵌 V8 海报封面轨（attached_pic），并导出剪映 V8 多轨草稿
"""

from __future__ import annotations

import asyncio
import json
import math
import re
import shutil
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EP_V8_DIR = PROJECT_ROOT / "03_episodes" / "ep03_salton_sea"
EP_DATA_DIR = PROJECT_ROOT / "data" / "episodes" / "ep03_salton_sea"
ASSETS_DIR = EP_DATA_DIR / "assets"
SHOTS_3D_DIR = PROJECT_ROOT / "output" / "ep03_salton_sea_3d_shots_9x16"
WORK_DIR = EP_V8_DIR / "_v8_build"
OUTPUT_DIR = PROJECT_ROOT / "output"

W, H, FPS = 1080, 1920, 60
VP_W, VP_H = 1080, 608
VP_Y0 = (H - VP_H) // 2  # 656
SR = 44100


def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def load_font(size: int, bold: bool = True, serif: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if serif:
        cands = [r"C:\Windows\Fonts\simsun.ttc", r"C:\Windows\Fonts\msyhbd.ttc"]
    elif mono:
        cands = [r"C:\Windows\Fonts\consolab.ttf", r"C:\Windows\Fonts\consola.ttf", r"C:\Windows\Fonts\msyhbd.ttc"]
    elif bold:
        cands = [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc"]
    else:
        cands = [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\consola.ttf"]
    for c in cands:
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


# =============================================================================
# 1. 统一 Obsidian & Amber 9:16 宽银幕壳体底板（与 HTML channel_shell.css 像素级对齐）
# =============================================================================
def build_obsidian_shell_overlay(phase_text: str, sb: Dict[str, Any]) -> Image.Image:
    """生成带透明居中 16:9 视口窗口（y=656..1264）的黑曜石外壳 RGBA 蒙版。"""
    img = Image.new("RGBA", (W, H), (8, 9, 13, 255))
    draw = ImageDraw.Draw(img)

    # 居中 16:9 电影视口完全挖空透明（让底层视频/真图无损透出）
    draw.rectangle([0, VP_Y0, W, VP_Y0 + VP_H], fill=(0, 0, 0, 0))

    # 视口上下琥珀金细线边框 + 四角精密准星
    amber = (212, 175, 55, 195)
    draw.line([(0, VP_Y0), (W, VP_Y0)], fill=amber, width=2)
    draw.line([(0, VP_Y0 + VP_H), (W, VP_Y0 + VP_H)], fill=amber, width=2)
    for cx, cy, dx, dy in [
        (16, VP_Y0 + 14, 18, 18),
        (W - 16, VP_Y0 + 14, -18, 18),
        (16, VP_Y0 + VP_H - 14, 18, -18),
        (W - 16, VP_Y0 + VP_H - 14, -18, -18),
    ]:
        draw.line([(cx, cy), (cx + dx, cy)], fill=(212, 175, 55, 180), width=2)
        draw.line([(cx, cy), (cx, cy + dy)], fill=(212, 175, 55, 180), width=2)

    # 顶部黑曜石档案抬头（严格对齐 channel_shell.css top: 332px；必须用含中文的微软雅黑粗体避免 Consolas 缺字！）
    f_kicker = load_font(20, bold=True)
    f_title = load_font(46, bold=True)
    f_coord = load_font(22, mono=True)
    f_phase = load_font(18, bold=False)

    draw.ellipse([56, 341, 66, 351], fill=(200, 30, 30, 255))
    kicker = f"{sb['series_zh']} · {sb['file_no']}"
    draw.text((76, 332), kicker, fill=(212, 175, 55, 255), font=f_kicker)
    draw.text((56, 366), sb["title_zh"], fill=(248, 245, 237, 255), font=f_title)

    # 右侧经纬度 + 当前分幕阶段
    cb = draw.textbbox((0, 0), sb["coords"], font=f_coord)
    draw.text((W - 56 - (cb[2] - cb[0]), 346), sb["coords"], fill=(245, 215, 122, 255), font=f_coord)
    pb = draw.textbbox((0, 0), phase_text, font=f_phase)
    draw.text((W - 56 - (pb[2] - pb[0]), 382), phase_text, fill=(148, 163, 184, 245), font=f_phase)
    draw.line([(56, 434), (W - 56, 434)], fill=(212, 175, 55, 82), width=1)

    # 右下角永久朱砂方印「经纬 / 卷宗」（严格对齐 right: 54px, top: 1288px）
    sx0, sy0, sz = W - 54 - 78, 1288, 78
    draw.rounded_rectangle([sx0, sy0, sx0 + sz, sy0 + sz], radius=5, fill=(200, 30, 30, 42), outline=(200, 30, 30, 248), width=3)
    f_seal = load_font(28, serif=True)
    chars = sb.get("seal_chars", ["经", "纬", "卷", "宗"])
    for idx, ch in enumerate(chars):
        col, row = idx % 2, idx // 2
        draw.text((sx0 + 10 + col * 32, sy0 + 7 + row * 33), ch, fill=(224, 40, 40, 255), font=f_seal)

    # 底部极简档案编号注脚（y ≈ 1480，高于 22% 留白区）
    f_foot = load_font(14, mono=True)
    draw.text((56, 1482), f"{sb['file_no']} // SALTON TROUGH", fill=(148, 163, 184, 122), font=f_foot)
    ft_r = "OBSIDIAN TELEMETRY V8"
    rb = draw.textbbox((0, 0), ft_r, font=f_foot)
    draw.text((W - 56 - (rb[2] - rb[0]), 1482), ft_r, fill=(148, 163, 184, 122), font=f_foot)

    return img


# =============================================================================
# 2. V8 海报级封面（同步更新为《经纬卷宗 // 时空多米诺 03》+ 朱砂方印）
# =============================================================================
def build_v8_poster_cover(sb: Dict[str, Any], out_png: Path) -> Path:
    raw_src = ASSETS_DIR / "cover_art_raw.jpg"
    im = Image.open(raw_src).convert("RGB")
    scale = max(W / im.width, H / im.height)
    nw, nh = int(round(im.width * scale)), int(round(im.height * scale))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    left, top = (nw - W) // 2, (nh - H) // 2
    base = im.crop((left, top, left + W, top + H)).convert("RGBA")

    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(620):
        a = int(205 * (1.0 - y / 620.0) ** 1.35)
        gd.line([(0, y), (W, y)], fill=(8, 9, 13, a))
    for y in range(H - 420, H):
        a = int(195 * ((y - (H - 420)) / 420.0) ** 1.35)
        gd.line([(0, y), (W, y)], fill=(8, 9, 13, a))
    base = Image.alpha_composite(base, grad)

    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    f_badge = load_font(27, bold=True)
    f_h1 = load_font(120, bold=True)
    f_num = load_font(150, bold=True)
    f_pill = load_font(35, bold=True)
    f_coord = load_font(26, mono=True)

    badge_txt = "经纬卷宗 // 时空多米诺 03"
    bb = od.textbbox((0, 0), badge_txt, font=f_badge)
    bw, bh = bb[2] - bb[0], bb[3] - bb[1]
    bx, by = (W - bw - 48) // 2, 285
    od.rounded_rectangle([bx, by, bx + bw + 48, by + bh + 22], radius=8, fill=(8, 9, 13, 205), outline=(212, 175, 55, 225), width=2)
    od.rectangle([bx, by + 6, bx + 6, by + bh + 16], fill=(212, 175, 55, 255))
    od.text((bx + 26, by + 9), badge_txt, font=f_badge, fill=(245, 215, 122, 255))

    def shadow_txt(pos, txt, font, fill):
        x, y = pos
        for dx, dy in [(-2, -2), (2, -2), (-2, 2), (2, 2), (0, 6)]:
            od.text((x + dx, y + dy), txt, font=font, fill=(0, 0, 0, 205))
        od.text((x, y), txt, font=font, fill=fill)

    l1 = "沙漠惊现巨海"
    b1 = od.textbbox((0, 0), l1, font=f_h1)
    shadow_txt(((W - (b1[2] - b1[0])) // 2, 366), l1, f_h1, (255, 255, 255, 255))

    pl, pn, pr = "倒灌 ", "18", " 个月"
    bl = od.textbbox((0, 0), pl, font=f_h1)
    bn = od.textbbox((0, 0), pn, font=f_num)
    br = od.textbbox((0, 0), pr, font=f_h1)
    sx = (W - ((bl[2] - bl[0]) + (bn[2] - bn[0]) + (br[2] - br[0]))) // 2
    shadow_txt((sx, 514), pl, f_h1, (255, 255, 255, 255))
    shadow_txt((sx + (bl[2] - bl[0]), 488), pn, f_num, (245, 215, 122, 255))
    shadow_txt((sx + (bl[2] - bl[0]) + (bn[2] - bn[0]), 514), pr, f_h1, (255, 255, 255, 255))

    pill = "比香港还大 · 1350 平方公里沙漠海"
    bp = od.textbbox((0, 0), pill, font=f_pill)
    pw, ph = bp[2] - bp[0], bp[3] - bp[1]
    px, py = (W - pw - 56) // 2, 696
    od.rounded_rectangle([px, py, px + pw + 56, py + ph + 28], radius=10, fill=(200, 30, 30, 236), outline=(245, 215, 122, 215), width=2)
    od.text((px + 28, py + 11), pill, font=f_pill, fill=(255, 255, 255, 255))

    # 底部经纬度 + 右侧朱砂方印
    coord = "33.32°N, 115.84°W  ·  FILE NO. 003"
    bc = od.textbbox((0, 0), coord, font=f_coord)
    cx, cy = (W - (bc[2] - bc[0]) - 36) // 2, 1488
    od.rounded_rectangle([cx, cy, cx + (bc[2] - bc[0]) + 36, cy + 44], radius=6, fill=(8, 9, 13, 185), outline=(212, 175, 55, 155), width=1)
    od.text((cx + 18, cy + 9), coord, font=f_coord, fill=(245, 215, 122, 245))

    sx0, sy0, sz = W - 64 - 84, 1456, 84
    od.rounded_rectangle([sx0, sy0, sx0 + sz, sy0 + sz], radius=6, fill=(18, 6, 8, 185), outline=(220, 38, 38, 255), width=3)
    f_seal = load_font(30, serif=True)
    for idx, ch in enumerate(["经", "纬", "卷", "宗"]):
        od.text((sx0 + 11 + (idx % 2) * 34, sy0 + 8 + (idx // 2) * 35), ch, fill=(235, 48, 48, 255), font=f_seal)

    final = Image.alpha_composite(base, ov).convert("RGB")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    final.save(out_png, optimize=True)
    print(f"[COVER-V8] 海报封面已导出: {out_png}", flush=True)
    return out_png


# =============================================================================
# 3. 16:9 宽银幕内真图 AR 原理叠加 + AFFINE 亚像素防抖渲染（60fps）
# =============================================================================
def draw_vp_badge(vp: Image.Image, text: str) -> None:
    if not text:
        return
    ov = Image.new("RGBA", (VP_W, VP_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = load_font(18, bold=True)
    bb = d.textbbox((0, 0), text, font=f)
    tw = bb[2] - bb[0]
    d.rounded_rectangle([28, 20, 28 + tw + 30, 54], radius=4, fill=(8, 9, 13, 205), outline=(212, 175, 55, 195), width=1)
    d.rectangle([28, 24, 32, 50], fill=(212, 175, 55, 255))
    d.text((42, 24), text, fill=(245, 215, 122, 255), font=f)
    vp.alpha_composite(ov)


def draw_vp_callout(vp: Image.Image, x: int, y: int, title: str, sub: str, accent: Tuple[int, int, int, int], alpha01: float) -> None:
    if alpha01 <= 0.02:
        return
    ov = Image.new("RGBA", (VP_W, VP_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    ft = load_font(25, bold=True)
    fs = load_font(18, bold=False)
    bt = d.textbbox((0, 0), title, font=ft)
    bs = d.textbbox((0, 0), sub, font=fs)
    bw = max(bt[2] - bt[0], bs[2] - bs[0]) + 36
    bh = 78
    x = max(24, min(VP_W - bw - 24, x))
    y = y + int((1 - alpha01) * 14)
    d.rounded_rectangle([x, y, x + bw, y + bh], radius=6, fill=(8, 9, 13, int(222 * alpha01)), outline=(accent[0], accent[1], accent[2], int(235 * alpha01)), width=2)
    d.rectangle([x, y + 6, x + 6, y + bh - 6], fill=(accent[0], accent[1], accent[2], int(255 * alpha01)))
    d.text((x + 18, y + 10), title, fill=(255, 255, 255, int(255 * alpha01)), font=ft)
    d.text((x + 18, y + 44), sub, fill=(203, 213, 225, int(240 * alpha01)), font=fs)
    vp.alpha_composite(ov)


def draw_vp_ar(vp: Image.Image, mode: str, t: float) -> None:
    if mode == "aerial_sea":
        a1 = min(1.0, max(0.0, (t - 0.10) / 0.18))
        a2 = min(1.0, max(0.0, (t - 0.50) / 0.18))
        draw_vp_callout(vp, 36, 94, "索尔顿海 · 峰值 1,350 km²", "年降雨不足 70mm 的酷热荒漠正中央", (212, 175, 55, 255), a1)
        draw_vp_callout(vp, 510, 468, "长度 56km · 宽度 24km", "1905 年前这里还是一片干涸盐碱盆地", (20, 184, 166, 255), a2)
    elif mode == "canal_blunder":
        a1 = min(1.0, max(0.0, (t - 0.10) / 0.22))
        a2 = min(1.0, max(0.0, (t - 0.50) / 0.22))
        draw_vp_callout(vp, 36, 94, "1904 主水闸泥沙淤死", "开发商资金链告急 · 农田引水中断", (212, 175, 55, 255), a1)
        draw_vp_callout(vp, 440, 468, "致命失误：偷切三米无闸豁口", "零防洪闸门 · 埋下 18 个月失控祸根", (200, 30, 30, 255), a2)
    elif mode == "dry_bed":
        a1 = min(1.0, max(0.0, (t - 0.12) / 0.22))
        draw_vp_callout(vp, 36, 94, "下游主河床 100% 彻底断流", "1905 春汛整条大河全线冲入无闸豁口", (200, 30, 30, 255), a1)
    elif mode == "salinity_bar":
        a1 = min(1.0, max(0.0, (t - 0.08) / 0.20))
        prog = min(1.0, max(0.0, (t - 0.14) / 0.55))
        if a1 > 0.02:
            ov = Image.new("RGBA", (VP_W, VP_H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            bx, by, bw, bh = 42, 84, 620, 164
            d.rounded_rectangle([bx, by, bx + bw, by + bh], radius=8, fill=(8, 9, 13, int(226 * a1)), outline=(212, 175, 55, int(215 * a1)), width=2)
            ft = load_font(22, bold=True)
            fl = load_font(19, bold=True)
            d.text((bx + 20, by + 14), "无出海口 + 烈日蒸发 = 盐度死循环", fill=(245, 215, 122, int(255 * a1)), font=ft)
            d.text((bx + 20, by + 62), "太平洋海水", fill=(186, 230, 253, int(245 * a1)), font=fl)
            d.rounded_rectangle([bx + 146, by + 65, bx + 146 + int(250 * min(1.0, prog * 1.4)), by + 87], radius=4, fill=(56, 189, 248, int(235 * a1)))
            d.text((bx + 412, by + 62), "3.5%", fill=(186, 230, 253, int(255 * a1)), font=fl)
            d.text((bx + 20, by + 108), "索尔顿海", fill=(245, 215, 122, int(255 * a1)), font=fl)
            cw = int(340 * prog)
            d.rounded_rectangle([bx + 146, by + 111, bx + 146 + max(10, cw), by + 133], radius=4, fill=(200, 30, 30, int(245 * a1)))
            d.text((bx + 158 + cw, by + 108), f"{3.5 + 1.8 * prog:.1f}% (+50%)", fill=(252, 165, 165, int(255 * a1)), font=fl)
            vp.alpha_composite(ov)
    elif mode == "ghost_marina":
        a1 = min(1.0, max(0.0, (t - 0.10) / 0.22))
        draw_vp_callout(vp, 36, 94, "孟买海滩 · 昔日豪华度假胜地", "高盐致鱼群消失 · 游艇码头彻底沦为废墟", (200, 30, 30, 255), a1)
    elif mode == "lithium_reversal":
        a1 = min(1.0, max(0.0, (t - 0.12) / 0.18))
        a2 = min(1.0, max(0.0, (t - 0.45) / 0.18))
        draw_vp_callout(vp, 36, 94, "湖底深层高温地热卤水层", "热泉持续把含锂矿脉带向浅层", (20, 184, 166, 255), a1)
        draw_vp_callout(vp, 380, 468, "探明碳酸锂 (Li2CO3) ≈ 340 万吨", "全美最大“未来锂谷” · 支撑数亿辆电动车", (212, 175, 55, 255), a2)


def _prep_img(path: Path, border_trim: float = 0.0, sepia: bool = False) -> Image.Image:
    im = Image.open(path).convert("RGB")
    if border_trim > 0:
        bx, by = int(im.width * border_trim), int(im.height * border_trim)
        im = im.crop((bx, by, im.width - bx, im.height - by))
    im = ImageEnhance.Contrast(im).enhance(1.15)
    im = ImageEnhance.Brightness(im).enhance(0.90)
    if sepia:
        arr = np.asarray(im, dtype=np.float32)
        g = arr.mean(axis=2, keepdims=True)
        tinted = np.concatenate([np.clip(g * 1.09 + 10, 0, 255), np.clip(g * 0.96 + 4, 0, 255), np.clip(g * 0.78, 0, 255)], axis=2)
        im = Image.fromarray(tinted.astype(np.uint8), mode="RGB")
    else:
        im = ImageEnhance.Color(im).enhance(1.06)
    return im


def _render_vp_affine_seq(im: Image.Image, shell_ov: Image.Image, frames_dir: Path, start_idx: int, n_frames: int, focus: Tuple[float, float], zrange: Tuple[float, float], ar_mode: str, badge: str) -> None:
    iw, ih = im.size
    base_scale = max(VP_W / iw, VP_H / ih)
    fx, fy = focus
    z0, z1 = zrange
    for i in range(n_frames):
        t = i / float(max(1, n_frames - 1))
        e = t * t * (3.0 - 2.0 * t)
        z = z0 + (z1 - z0) * e
        eff = base_scale * z
        vis_w, vis_h = VP_W / eff, VP_H / eff
        cx = max(vis_w * 0.5, min(iw - vis_w * 0.5, iw * fx))
        cy = max(vis_h * 0.5, min(ih - vis_h * 0.5, ih * fy))
        tx, ty = cx - vis_w * 0.5, cy - vis_h * 0.5
        vp = im.transform((VP_W, VP_H), Image.Transform.AFFINE, (vis_w / VP_W, 0.0, tx, 0.0, vis_h / VP_H, ty), resample=Image.Resampling.BICUBIC).convert("RGBA")
        if ar_mode:
            draw_vp_ar(vp, ar_mode, t)
        draw_vp_badge(vp, badge)

        canvas = Image.new("RGBA", (W, H), (8, 9, 13, 255))
        canvas.paste(vp, (0, VP_Y0))
        canvas.alpha_composite(shell_ov)
        canvas.convert("RGB").save(frames_dir / f"f_{start_idx + i + 1:05d}.jpg", quality=93)


def render_photo_in_shell(beat: Dict[str, Any], sb: Dict[str, Any], out_mp4: Path, ffmpeg_exe: str) -> Path:
    dur = float(beat["duration_sec"])
    # 30fps 生成真图帧再在总装时统一平滑 60fps（画质肉眼无损且渲染快 2 倍！）
    rfps = 30
    n_frames = max(15, int(round(dur * rfps)))
    frames_dir = WORK_DIR / f"_frames_{beat['id']}"
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)
    shell_ov = build_obsidian_shell_overlay(beat["phase"], sb)
    try:
        if beat["source"] == "dual_photo":
            na = int(round(n_frames * 0.52))
            nb = n_frames - na
            sepia = "1903" in beat["file_a"]
            ima = _prep_img(ASSETS_DIR / beat["file_a"], border_trim=0.06 if sepia else 0.0, sepia=sepia)
            imb = _prep_img(ASSETS_DIR / beat["file_b"], sepia=sepia)
            _render_vp_affine_seq(ima, shell_ov, frames_dir, 0, na, (0.50, 0.52), (1.02, 1.12), beat["ar_a"], beat["badge_a"])
            _render_vp_affine_seq(imb, shell_ov, frames_dir, na, nb, (0.50, 0.52), (1.02, 1.12), beat["ar_b"], beat["badge_b"])
        else:
            im = _prep_img(ASSETS_DIR / beat["file"])
            _render_vp_affine_seq(im, shell_ov, frames_dir, 0, n_frames, tuple(beat.get("crop_focus", [0.5, 0.5])), tuple(beat.get("zoom_range", [1.02, 1.12])), beat.get("ar_mode", ""), beat.get("badge", ""))

        subprocess.run(
            [ffmpeg_exe, "-y", "-framerate", str(rfps), "-i", str(frames_dir / "f_%05d.jpg"), "-vf", f"fps={FPS}", "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", str(out_mp4)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    finally:
        shutil.rmtree(frames_dir, ignore_errors=True)
    return out_mp4


def wrap_maplibre_in_shell(beat: Dict[str, Any], sb: Dict[str, Any], out_mp4: Path, ffmpeg_exe: str) -> Path:
    """将高清 MapLibre 3D 卫星镜头的黄金中景（1080×608）精准装入 Obsidian & Amber 黑曜石宽银幕壳体并同步时长。"""
    src = SHOTS_3D_DIR / beat["clip"]
    res = subprocess.run([ffmpeg_exe, "-i", str(src)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", res.stderr)
    src_dur = (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) if m else 6.0
    target_dur = float(beat["duration_sec"])
    pts_factor = target_dur / max(0.5, src_dur)

    ov_png = WORK_DIR / f"_shell_{beat['id']}.png"
    build_obsidian_shell_overlay(beat["phase"], sb).save(ov_png)

    # 裁取 MapLibre 3D 镜头中景核心区域（避开旧版顶部 HUD 与底部空白，让 3D 地形与浮空标注完美落入 1080×608 宽银幕！）
    crop_y = 656
    fc = (
        f"[0:v]setpts={pts_factor:.5f}*PTS,fps={FPS},crop={VP_W}:{VP_H}:0:{crop_y}[vp];"
        f"color=c=#08090D:s={W}x{H}:r={FPS}:d={target_dur + 0.5:.3f}[bg];"
        f"[bg][vp]overlay=0:{VP_Y0}:shortest=1[comp];"
        f"[comp][1:v]overlay=0:0[out]"
    )
    subprocess.run(
        [
            ffmpeg_exe, "-y", "-i", str(src), "-loop", "1", "-i", str(ov_png),
            "-filter_complex", fc, "-map", "[out]", "-t", f"{target_dur:.3f}",
            "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-pix_fmt", "yuv420p", str(out_mp4),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return out_mp4


def conform_v8_60fps_clip(src_mp4: Path, target_dur: float, out_mp4: Path, ffmpeg_exe: str) -> Path:
    res = subprocess.run([ffmpeg_exe, "-i", str(src_mp4)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", res.stderr)
    src_dur = (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) if m else target_dur
    # 若语音比 8.5s 稍长，平滑微拉后半段或整段精准贴合（保持 60fps 丝滑）
    pts = target_dur / max(0.5, src_dur)
    subprocess.run(
        [
            ffmpeg_exe, "-y", "-i", str(src_mp4),
            "-vf", f"setpts={pts:.5f}*PTS,fps={FPS},scale={W}:{H},setsar=1",
            "-t", f"{target_dur:.3f}", "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-pix_fmt", "yuv420p", str(out_mp4),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return out_mp4


# =============================================================================
# 4. TTS 语音合成 + V8 音频引擎（V17 5 点物理拟音 + 模板 C + 2.7kHz -5dB RBJ EQ + 0.2s 预闪避）
# =============================================================================
def probe_duration(path: Path) -> float:
    from mutagen.mp3 import MP3

    return float(MP3(str(path)).info.length)


async def _synth_one(text: str, voice: str, rate: str, pitch: str, out_mp3: Path) -> None:
    import edge_tts

    clean = text.replace("|", "")
    await edge_tts.Communicate(clean, voice=voice, rate=rate, pitch=pitch).save(str(out_mp3))


def generate_voices(sb: Dict[str, Any], audio_dir: Path) -> List[Dict[str, Any]]:
    audio_dir.mkdir(parents=True, exist_ok=True)
    cursor = 0.0
    out_beats: List[Dict[str, Any]] = []
    print("[TTS-V8] 正在合成 EP03 V8 分镜配音...", flush=True)
    for idx, b in enumerate(sb["beats"], start=1):
        mp3 = audio_dir / f"{idx:02d}_{b['id']}.mp3"
        asyncio.run(_synth_one(b["text"], b["voice"], b["rate"], b["pitch"], mp3))
        sp = probe_duration(mp3)
        pre = float(b.get("speech_offset_sec", b.get("pre_pause", 0.06)))
        post = float(b.get("post_pause", 0.15))
        dur = pre + sp + post
        # M01 开场保证不短于 8.5s（留足 V17 翻书 + 6 枚多米诺完整演完！）
        if b["source"] == "v8_hero_60fps":
            dur = max(dur, 8.65)
        item = dict(b)
        item.update(
            idx=idx, mp3=mp3, speech_sec=sp, duration_sec=dur,
            start_sec=cursor, speech_start_sec=cursor + pre,
            speech_end_sec=cursor + pre + sp, end_sec=cursor + dur,
        )
        cursor += dur
        out_beats.append(item)
        print(f"  -> {idx:02d} {b['id']:30s} | {item['start_sec']:6.2f}s–{item['end_sec']:6.2f}s (speech {sp:.2f}s)", flush=True)
    print(f"[TTS-V8] 全片总时长: {cursor:.2f}s ({cursor/60:.2f} 分钟)", flush=True)
    return out_beats


def apply_peaking_eq_biquad(x: np.ndarray, sr: int, f0: float = 2700.0, q: float = 1.4, gain_db: float = -5.0) -> np.ndarray:
    """RBJ Audio EQ Cookbook 标准二阶 Peaking EQ（对 2kHz–3.5kHz 人声核心频段精准挖出 -5dB 凹陷）。"""
    a = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * f0 / sr
    alpha = math.sin(w0) / (2.0 * q)
    cos_w0 = math.cos(w0)

    b0 = 1.0 + alpha * a
    b1 = -2.0 * cos_w0
    b2 = 1.0 - alpha * a
    a0 = 1.0 + alpha / a
    a1 = -2.0 * cos_w0
    a2 = 1.0 - alpha / a

    b0, b1, b2 = b0 / a0, b1 / a0, b2 / a0
    a1, a2 = a1 / a0, a2 / a0

    # 用频域精确传递函数实现零相位/零循环高效滤波（纯 NumPy 毫秒级完成！）
    n = len(x)
    nfft = 1 << (n - 1).bit_length()
    freqs = np.fft.rfftfreq(nfft, d=1.0 / sr)
    z_inv = np.exp(-1j * 2.0 * math.pi * freqs / sr)
    z_inv2 = z_inv * z_inv
    H_f = (b0 + b1 * z_inv + b2 * z_inv2) / (1.0 + a1 * z_inv + a2 * z_inv2)
    y = np.fft.irfft(np.fft.rfft(x, n=nfft) * np.abs(H_f), n=nfft)[:n]
    return y.astype(np.float32)


def add_rail_pulse(left: np.ndarray, right: np.ndarray, t_sec: float, amp: float = 0.24, heavy: bool = False) -> None:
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


def add_pluck(left: np.ndarray, right: np.ndarray, t_sec: float, freq: float, amp: float = 0.17, pan: float = 0.5, bright: bool = False) -> None:
    n = len(left)
    i0 = int(t_sec * SR)
    d = int((2.5 if bright else 1.6) * SR)
    if 0 <= i0 and i0 + d < n:
        tt = np.arange(d, dtype=np.float32) / SR
        dec = 1.6 if bright else 2.5
        sig = (
            0.66 * np.sin(2.0 * np.pi * freq * tt) * np.exp(-dec * tt)
            + 0.24 * np.sin(2.0 * np.pi * freq * 2.0 * tt) * np.exp(-(dec * 1.9) * tt)
            + 0.10 * np.sin(2.0 * np.pi * freq * 3.0 * tt) * np.exp(-(dec * 3.0) * tt)
        )
        atk = int(0.008 * SR)
        sig[:atk] *= np.linspace(0.0, 1.0, atk)
        left[i0 : i0 + d] += sig * amp * (1.0 - pan * 0.45)
        right[i0 : i0 + d] += sig * amp * (0.55 + pan * 0.45)


def synthesize_v8_soundtrack(beats: List[Dict[str, Any]], out_wav: Path) -> Path:
    total_sec = beats[-1]["end_sec"]
    n = int(math.ceil(total_sec * SR))
    t_arr = np.arange(n, dtype=np.float32) / SR
    left = np.zeros(n, dtype=np.float32)
    right = np.zeros(n, dtype=np.float32)

    # ===== A. V17 开场 5 处毫秒级物理拟音（按首镜实际播放倍率精确锁死，0ms 漂移，0 白噪声） =====
    hero_scale = beats[0]["duration_sec"] / 8.50
    # 1) 0ms 皮革厚重翻封低频铺底
    d0 = int(0.58 * SR)
    tt0 = np.arange(d0, dtype=np.float32) / SR
    leather = (0.28 * np.sin(2.0 * np.pi * (95.0 - 40.0 * tt0) * tt0) + 0.12 * np.sin(2.0 * np.pi * 190.0 * tt0)) * np.sin(np.pi * tt0 / 0.58)
    left[:d0] += leather
    right[:d0] += leather

    # 2) 540ms & 760ms 两声清脆错位棉纸弧翻声 (-4dB)
    for t_pg, pan in ((0.54 * hero_scale, 0.25), (0.76 * hero_scale, 0.75)):
        i0 = int(t_pg * SR)
        d = int(0.22 * SR)
        tt = np.arange(d, dtype=np.float32) / SR
        ph = 2.0 * np.pi * np.cumsum(320.0 + 580.0 * np.sin(np.pi * tt / 0.22)) / SR
        snap = 0.16 * np.sin(ph) * np.exp(-14.0 * tt) * np.sin(np.pi * tt / 0.22)
        left[i0 : i0 + d] += snap * (1.0 - pan * 0.4)
        right[i0 : i0 + d] += snap * (0.6 + pan * 0.4)

    # 3) 1120ms 电子全息地形隆起脉冲音
    i_holo = int(1.12 * hero_scale * SR)
    d_h = int(0.52 * SR)
    tth = np.arange(d_h, dtype=np.float32) / SR
    ph_h = 2.0 * np.pi * np.cumsum(220.0 + 440.0 * (tth / 0.52)) / SR
    holo = (0.14 * np.sin(ph_h) + 0.06 * np.sin(2.0 * ph_h)) * np.sin(np.pi * tth / 0.52)
    left[i_holo : i_holo + d_h] += holo
    right[i_holo : i_holo + d_h] += holo

    # 4) 1660ms 重型铁砧钢印砸落（64Hz → 24Hz + 黄铜金属卡扣高音）
    i_st = int(1.66 * hero_scale * SR)
    d_st = int(0.75 * SR)
    tts = np.arange(d_st, dtype=np.float32) / SR
    ph_st = 2.0 * np.pi * np.cumsum(40.0 * np.exp(-6.5 * tts) + 24.0) / SR
    anvil = 0.62 * np.sin(ph_st) * np.exp(-4.2 * tts) + 0.18 * np.sin(2.0 * np.pi * 1380.0 * tts) * np.exp(-38.0 * tts)
    anvil[: int(0.005 * SR)] *= np.linspace(0.0, 1.0, int(0.005 * SR))
    left[i_st : i_st + d_st] += anvil
    right[i_st : i_st + d_st] += anvil

    # 5) 1750ms 穿镜俯冲低频 Whoosh
    i_wh = int(1.75 * hero_scale * SR)
    d_wh = int(0.48 * SR)
    ttw = np.arange(d_wh, dtype=np.float32) / SR
    ph_w = 2.0 * np.pi * np.cumsum(160.0 * np.exp(-3.5 * ttw) + 45.0) / SR
    whoosh = 0.24 * np.sin(ph_w) * np.sin(np.pi * ttw / 0.48)
    left[i_wh : i_wh + d_wh] += whoosh
    right[i_wh : i_wh + d_wh] += whoosh

    # ===== B. 模板 C 荒漠铁道三幕配乐（0 白噪声） =====
    twist_beat = next((b for b in beats if b.get("is_twist_start")), beats[-2])
    surge_start = beats[3]["start_sec"]
    silence_end = twist_beat["start_sec"] + 0.04
    silence_start = max(0.0, silence_end - 0.42)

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
        + 0.04 * np.sin(2.0 * np.pi * 207.65 * t_arr)
    ) * breath

    k = np.ones(int(0.08 * SR), dtype=np.float32) / int(0.08 * SR)
    env_pre = np.convolve(((t_arr >= 0.4) & (t_arr < silence_start)).astype(np.float32), k, mode="same")
    env_post = np.convolve((t_arr >= silence_end).astype(np.float32), k, mode="same")
    left += drone_dark * env_pre + drone_bright * env_post
    right += drone_dark * env_pre * 0.96 + drone_bright * env_post * 1.04

    step = 60.0 / 108.0
    cur, bk = 2.25, 0
    while cur < silence_start - 0.12:
        in_climax = cur >= surge_start
        if in_climax or (bk % 2 == 0):
            add_rail_pulse(left, right, cur, amp=0.26 if in_climax else 0.16, heavy=in_climax and (bk % 2 == 0))
        cur += step
        bk += 1

    desert_notes = [164.81, 174.61, 196.00, 164.81, 246.94, 261.63, 196.00, 174.61]
    cur, ni = 2.45, 0
    while cur < silence_start - 0.5:
        add_pluck(left, right, cur, desert_notes[ni % len(desert_notes)], amp=0.17, pan=(ni % 3) * 0.45, bright=False)
        cur += 1.55 if cur < surge_start else 1.05
        ni += 1

    rev_notes = [329.63, 415.30, 493.88, 659.25, 493.88, 415.30, 329.63, 392.00]
    cur, ni = silence_end + 0.08, 0
    while cur < total_sec - 0.8:
        add_pluck(left, right, cur, rev_notes[ni % len(rev_notes)], amp=0.18, pan=0.2 + 0.6 * (ni % 2), bright=True)
        cur += 0.90
        ni += 1

    # 关键冲击点
    for b in beats:
        imp = b.get("impact")
        if not imp:
            continue
        if imp == "chime":
            add_pluck(left, right, b["start_sec"] + 0.02, 659.25, amp=0.28, pan=0.5, bright=True)
            add_pluck(left, right, b["start_sec"] + 0.06, 987.77, amp=0.16, pan=0.5, bright=True)
            continue
        idx0 = int(b["start_sec"] * SR)
        bdur = int((1.35 if imp == "eruption" else 0.85) * SR)
        if idx0 + bdur < n:
            bt = np.arange(bdur, dtype=np.float32) / SR
            ph = 2.0 * np.pi * np.cumsum(92.0 * np.exp(-3.4 * bt) + 34.0) / SR
            hit = 0.50 * np.sin(ph) * np.exp(-2.8 * bt)
            hit[: int(0.012 * SR)] *= np.linspace(0.0, 1.0, int(0.012 * SR))
            left[idx0 : idx0 + bdur] += hit * 0.52
            right[idx0 : idx0 + bdur] += hit * 0.52

    # ===== C. 2kHz–3.5kHz 核心人声频段 -5dB Peaking EQ 凹陷 =====
    left = apply_peaking_eq_biquad(left, SR, f0=2700.0, q=1.4, gain_db=-5.0)
    right = apply_peaking_eq_biquad(right, SR, f0=2700.0, q=1.4, gain_db=-5.0)

    # ===== D. 强制清空反转前 0.42s 静音黑洞 + 开口前 0.20s 提前预闪避 =====
    s0, s1 = int(silence_start * SR), int(silence_end * SR)
    if s1 > s0:
        fi = min(int(0.03 * SR), (s1 - s0) // 4)
        left[s0 + fi : s1 - fi] = 0.0
        right[s0 + fi : s1 - fi] = 0.0

    duck = np.full(n, 0.92, dtype=np.float32)
    for b in beats:
        # 严格遵守 V8 铁律：解说开口前 0.20s 自动预闪避！
        d_start = max(0, int((b["speech_start_sec"] - 0.20) * SR))
        d_end = min(n, int((b["speech_end_sec"] + 0.06) * SR))
        duck[d_start:d_end] = 0.45
    duck_s = np.convolve(duck, np.ones(int(0.14 * SR), dtype=np.float32) / int(0.14 * SR), mode="same")
    tail = int(1.2 * SR)
    if tail < n:
        duck_s[-tail:] *= np.linspace(1.0, 0.0, tail)

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    l_pcm = (np.clip(left * duck_s, -0.95, 0.95) * 32767.0).astype(np.int16)
    r_pcm = (np.clip(right * duck_s, -0.95, 0.95) * 32767.0).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.column_stack((l_pcm, r_pcm)).ravel().tobytes())
    print(f"[AUDIO-V8] V8 声景合成完成（V17拟音 + 2.7kHz -5dB EQ + 0.2s预闪避 + 黑洞 {silence_start:.2f}s–{silence_end:.2f}s）", flush=True)
    return out_wav


# =============================================================================
# 5. 安全区字幕（严格锚定 bottom: 24.5% => MarginV=470，显式 '|' 零断字）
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
        if clean:
            out.append(clean)
    return out or [text.replace("|", "").strip()]


def build_subtitles(beats: List[Dict[str, Any]], srt_path: Path, ass_path: Path) -> None:
    srt_blocks, ass_events, cue_i = [], [], 1
    for b in beats:
        lines = split_clauses(b["text"])
        tot = sum(len(x) for x in lines) or 1
        cur, span = b["speech_start_sec"], b["speech_sec"]
        for i, ln in enumerate(lines):
            end_t = b["speech_end_sec"] if i == len(lines) - 1 else min(b["speech_end_sec"], cur + span * (len(ln) / tot))
            srt_blocks.append(f"{cue_i}\n{fmt_srt(cur)} --> {fmt_srt(end_t)}\n{ln}\n")
            ass_events.append(f"Dialogue: 0,{fmt_ass(cur)},{fmt_ass(end_t)},V8Sub,,0,0,0,,{ln}")
            cue_i += 1
            cur = end_t
    srt_path.write_text("\n".join(srt_blocks), encoding="utf-8")
    # bottom: 24.5% => 1920 * 0.245 = 470px，精准紧贴居中 16:9 宽银幕下沿黑曜石留白区！
    ass_header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: V8Sub,Microsoft YaHei,44,&H00FFFFFF,&H000000FF,&H0008090D,&H88040508,1,0,0,0,100,100,1.5,0,1,3.2,1.5,2,72,120,470,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass_path.write_text(ass_header + "\n".join(ass_events) + "\n", encoding="utf-8")
    print(f"[SUB-V8] 安全字幕已生成（bottom: 24.5% / MarginV=470，共 {cue_i - 1} 行）: {srt_path}", flush=True)


def export_jianying_v8_draft(beats: List[Dict[str, Any]], clip_paths: List[Path], score_wav: Path, srt_path: Path) -> Path:
    import pyJianYingDraft as draft
    from pyJianYingDraft import AudioMaterial, AudioSegment, ClipSettings, TextBorder, TextSegment, TextStyle, TrackSpec, TrackType, VideoMaterial, VideoSegment, trange

    draft_root = OUTPUT_DIR / "jianying_drafts"
    draft_root.mkdir(parents=True, exist_ok=True)
    draft_name = "经纬卷宗_EP03_V8电影版"
    script = draft.DraftFolder(str(draft_root)).create_draft(draft_name, W, H, fps=FPS, allow_replace=True)

    t_vid = script.append_track(TrackSpec(TrackType.video, name="v8_obsidian_60fps"))
    v_cursor = 0.0
    for b, cp in zip(beats, clip_paths):
        vmat = VideoMaterial(str(cp.resolve()))
        seg_us = min(vmat.duration, int(round(b["duration_sec"] * 1_000_000)))
        script.add_segment(VideoSegment(vmat, trange(f"{v_cursor:.3f}s", seg_us)), t_vid)
        v_cursor += seg_us / 1_000_000.0

    t_nar = script.append_track(TrackSpec(TrackType.audio, name="voiceover_v8"))
    for b in beats:
        amat = AudioMaterial(str(b["mp3"].resolve()))
        script.add_segment(AudioSegment(amat, trange(f"{b['speech_start_sec']:.3f}s", amat.duration), volume=1.18), t_nar)

    t_bgm = script.append_track(TrackSpec(TrackType.audio, name="score_v8_eq_ducked"))
    bmat = AudioMaterial(str(score_wav.resolve()))
    script.add_segment(AudioSegment(bmat, trange(0, bmat.duration), volume=0.95), t_bgm)

    style_ref = TextSegment(
        "字幕参考", trange("0s", "1s"),
        style=TextStyle(size=9.2, bold=True, color=(1.0, 1.0, 1.0), align=1),
        border=TextBorder(color=(0.03, 0.035, 0.05), width=42.0),
        clip_settings=ClipSettings(transform_y=-0.51),
    )
    script.import_srt(str(srt_path.resolve()), track_name="subtitles_v8_safe", style_reference=style_ref)
    script.save()
    out_dir = draft_root / draft_name
    print(f"[JIANYING-V8] 剪映 60fps 多轨草稿已生成: {out_dir}", flush=True)
    return out_dir


def main() -> None:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    ffmpeg_exe = find_ffmpeg()
    sb = json.loads((EP_V8_DIR / "storyboard.json").read_text(encoding="utf-8"))

    hero_mp4 = OUTPUT_DIR / "ep03_salton_sea_v8_hero_60fps.mp4"
    breach_mp4 = OUTPUT_DIR / "ep03_salton_sea_v8_breach_60fps.mp4"
    assert hero_mp4.exists(), f"缺少 60fps 开场母带: {hero_mp4}"
    assert breach_mp4.exists(), f"缺少 60fps 流体决口母带: {breach_mp4}"

    # 1) 生成 V8 海报级封面
    cover_png = OUTPUT_DIR / "ep03_salton_sea_v8_cover_9x16.png"
    build_v8_poster_cover(sb, cover_png)

    # 2) 合成全部 9 镜情绪配音
    beats = generate_voices(sb, WORK_DIR / "audio")

    # 3) 制作/对齐全部 9 段 60fps 黑曜石宽银幕镜头
    clips_dir = WORK_DIR / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)
    clip_paths: List[Path] = []
    print("\n[VIDEO-V8] 正在封装 9 段 60fps Obsidian & Amber 宽银幕镜头...", flush=True)
    for b in beats:
        out_c = clips_dir / f"{b['idx']:02d}_{b['id']}.mp4"
        src_type = b["source"]
        if src_type == "v8_hero_60fps":
            conform_v8_60fps_clip(hero_mp4, b["duration_sec"], out_c, ffmpeg_exe)
        elif src_type == "v8_breach_60fps":
            conform_v8_60fps_clip(breach_mp4, b["duration_sec"], out_c, ffmpeg_exe)
        elif src_type == "maplibre_3d":
            wrap_maplibre_in_shell(b, sb, out_c, ffmpeg_exe)
        else:
            render_photo_in_shell(b, sb, out_c, ffmpeg_exe)
        print(f"  -> [OK] {out_c.name} ({b['duration_sec']:.2f}s, {src_type})", flush=True)
        clip_paths.append(out_c)

    # 4) 拼接 60fps 视频母带
    concat_vid = WORK_DIR / "v8_master_nosound_60fps.mp4"
    inputs, norm_filters = [], []
    for i, cp in enumerate(clip_paths):
        inputs.extend(["-i", str(cp)])
        norm_filters.append(f"[{i}:v:0]fps={FPS},scale={W}:{H},setsar=1[v{i}]")
    fc_vid = ";".join(norm_filters) + f";{''.join(f'[v{i}]' for i in range(len(clip_paths)))}concat=n={len(clip_paths)}:v=1:a=0[vout]"
    subprocess.run(
        [ffmpeg_exe, "-y", *inputs, "-filter_complex", fc_vid, "-map", "[vout]", "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-pix_fmt", "yuv420p", str(concat_vid)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    # 5) V8 混音声景 + 安全字幕
    score_wav = WORK_DIR / "soundtrack_v8_eq.wav"
    synthesize_v8_soundtrack(beats, score_wav)

    srt_path = EP_V8_DIR / "subtitles_v8.srt"
    ass_path = WORK_DIR / "subtitles_v8.ass"
    build_subtitles(beats, srt_path, ass_path)

    # 6) 烧录字幕 + 混音封装 + 无损内嵌 V8 海报封面轨（attached_pic）
    raw_final = WORK_DIR / "ep03_v8_raw_final.mp4"
    final_mp4 = OUTPUT_DIR / "ep03_salton_sea_v8_final.mp4"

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

    print(f"\n[MASTER-V8] 正在总装 60fps 最终成片 -> {raw_final}", flush=True)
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
        raise SystemExit(f"[ERROR] V8 总装失败: {proc.returncode}")

    subprocess.run(
        [
            ffmpeg_exe, "-y", "-i", str(raw_final), "-i", str(cover_png),
            "-map", "0:v:0", "-map", "0:a:0", "-map", "1:v:0",
            "-c:v:0", "copy", "-c:a:0", "copy", "-c:v:1", "png",
            "-disposition:v:1", "attached_pic", "-movflags", "+faststart",
            str(final_mp4),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    print(f"[DONE] EP03 V8 60fps 最终成片已导出: {final_mp4} ({final_mp4.stat().st_size / 1024 / 1024:.1f} MB)", flush=True)
    export_jianying_v8_draft(beats, clip_paths, score_wav, srt_path)


if __name__ == "__main__":
    main()
