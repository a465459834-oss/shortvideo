#!/usr/bin/env python3
"""
data/episodes/ep04_chile_1960/make_proof_sheet.py
合成 EP 04 方案 A「Fern 电影纪实 + Johnny Harris 实物证据」6 帧全画幅 9:16 样张总览图（ep04_option_a_proof_6frames.png）。
严格守则：零网页控制台边框、零常驻表格、零底栏 tab、零粗糙 Three.js 方块、零偏黄漏光！
"""

from __future__ import annotations

import math
import subprocess
from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont
import imageio_ffmpeg

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
EP_DIR = Path(__file__).resolve().parent
ASSETS = EP_DIR / "assets"
PLATES = PROJECT_ROOT / "output" / "ep04_clean_earth_plates"
WAVES = PROJECT_ROOT / "assets" / "video" / "ep04_real" / "real_pacific_waves_02.webm"

W, H = 1080, 1920


def load_font(size: int, style: str = "bold") -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    table = {
        "bold": [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc"],
        "mono": [r"C:\Windows\Fonts\consolab.ttf", r"C:\Windows\Fonts\courbd.ttf"],
    }
    for c in table.get(style, table["bold"]):
        if Path(c).exists():
            return ImageFont.truetype(c, size=size)
    return ImageFont.load_default()


def affine_fit(im: Image.Image, tw: int, th: int, focus: Tuple[float, float], zoom: float = 1.0) -> Image.Image:
    iw, ih = im.size
    base = max(tw / iw, th / ih) * zoom
    vw, vh = tw / base, th / base
    cx = max(vw * 0.5, min(iw - vw * 0.5, iw * focus[0]))
    cy = max(vh * 0.5, min(ih - vh * 0.5, ih * focus[1]))
    return im.transform((tw, th), Image.Transform.AFFINE, (vw / tw, 0.0, cx - vw * 0.5, 0.0, vh / th, cy - vh * 0.5), resample=Image.Resampling.BICUBIC)


def add_top_scrim(canvas: Image.Image, h_px: int = 500, alpha_max: int = 190) -> None:
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for y in range(h_px):
        d.line([(0, y), (W, y)], fill=(8, 10, 14, int(alpha_max * (1 - y / float(h_px)) ** 1.45)))
    canvas.alpha_composite(ov)


def add_bottom_sub_scrim(canvas: Image.Image) -> None:
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for y in range(1320, 1660):
        p = 1.0 - abs(y - 1475) / 185.0
        a = int(max(0.0, p) * 125)
        d.line([(0, y), (W, y)], fill=(6, 8, 12, a))
    canvas.alpha_composite(ov)


def draw_cinema_headline(canvas: Image.Image, kicker: str, headline: str, y: int = 262, big_size: int = 64) -> None:
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    yy = y
    if kicker:
        fk = load_font(22, "mono")
        bk = d.textbbox((0, 0), kicker, font=fk)
        kx = (W - (bk[2] - bk[0])) // 2
        d.text((kx, yy + 2), kicker, fill=(0, 0, 0, 160), font=fk)
        d.text((kx, yy), kicker, fill=(238, 206, 124, 248), font=fk)
        yy += 38

    fh = load_font(big_size, "bold")
    bh = d.textbbox((0, 0), headline, font=fh)
    hw, hh = bh[2] - bh[0], bh[3] - bh[1]
    hx = (W - hw) // 2
    shad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shad).text((hx, yy + 5), headline, fill=(0, 0, 0, 210), font=fh)
    shad = shad.filter(ImageFilter.GaussianBlur(7))
    ov = Image.alpha_composite(ov, shad)
    d = ImageDraw.Draw(ov)
    d.text((hx, yy), headline, fill=(252, 249, 242, 255), font=fh)
    rule_w = min(hw + 28, 560)
    rx0 = (W - rule_w) // 2
    d.rectangle([rx0, yy + hh + 18, rx0 + rule_w, yy + hh + 21], fill=(224, 186, 88, 225))
    canvas.alpha_composite(ov)


def draw_transient_badge(canvas: Image.Image, text: str, y: int = 186, accent_red: bool = True) -> None:
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    ft = load_font(24, "bold")
    bt = d.textbbox((0, 0), text, font=ft)
    tw, th = bt[2] - bt[0], bt[3] - bt[1]
    x0 = (W - tw) // 2 - 22
    x1 = (W + tw) // 2 + 22
    fill = (196, 30, 28, 232) if accent_red else (22, 46, 64, 230)
    d.rounded_rectangle([x0, y, x1, y + th + 20], radius=4, fill=fill, outline=(248, 232, 180, 160), width=1)
    d.text(((W - tw) // 2, y + 7), text, fill=(252, 249, 242, 255), font=ft)
    canvas.alpha_composite(ov)


def draw_subtitle(canvas: Image.Image, sub: str) -> None:
    add_bottom_sub_scrim(canvas)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    fs = load_font(46, "bold")
    bs = d.textbbox((0, 0), sub, font=fs)
    sx = (W - (bs[2] - bs[0])) // 2
    sy = 1445
    d.text((sx, sy), sub, fill=(250, 248, 242, 255), font=fs, stroke_width=4, stroke_fill=(14, 12, 10, 235))
    canvas.alpha_composite(ov)


def add_vermilion_seal_small(canvas: Image.Image) -> None:
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    x0, y0 = W - 138, H - 392
    d.rounded_rectangle([x0, y0, x0 + 68, y0 + 68], radius=6, fill=(198, 28, 28, 210), outline=(135, 14, 14, 220), width=2)
    fs = load_font(23, "bold")
    d.text((x0 + 10, y0 + 6), "经纬", fill=(252, 246, 238, 240), font=fs)
    d.text((x0 + 10, y0 + 34), "卷宗", fill=(252, 246, 238, 240), font=fs)
    canvas.alpha_composite(ov)


def extract_video_frame(mp4_or_webm: Path, ts_sec: float, ff: str) -> Image.Image:
    tmp = EP_DIR / "_tmp_extract.png"
    subprocess.run([ff, "-y", "-ss", f"{ts_sec:.2f}", "-i", str(mp4_or_webm), "-frames:v", "1", "-q:v", "2", str(tmp)], capture_output=True, check=True)
    return Image.open(tmp).convert("RGB")


def main() -> None:
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    tiles = []

    # 1. Tile 1 (00:02 Cold Open Hook)
    t1 = affine_fit(Image.open(ASSETS / "art_03_sanriku_dawn_recede.png").convert("RGB"), W, H, (0.5, 0.52), 1.04).convert("RGBA")
    add_top_scrim(t1, 520, 195)
    draw_cinema_headline(t1, "MAY 24, 1960 · 03:00 AM", "没有一丝地震 · 大海突然退干", 268, 62)
    draw_subtitle(t1, "日本三陆渔村没感觉到一丝地震")
    add_vermilion_seal_small(t1)
    tiles.append(("01_00:02_Hook", t1))

    # 2. Tile 2 (00:18 智利 9.5 级断层 — 纯净 3D 卫星 + 手绘 1000km 红裂线)
    sat_chile = extract_video_frame(PLATES / "ep04_01_valdivia_trench.mp4", 2.2, ff)
    t2 = affine_fit(sat_chile, W, H, (0.5, 0.5), 1.02).convert("RGBA")
    add_top_scrim(t2, 500, 195)
    ov2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(ov2)
    pts_fault = [(360, 620), (342, 780), (330, 960), (322, 1140), (318, 1290)]
    d2.line(pts_fault, fill=(228, 38, 32, 245), width=12, joint="curve")
    d2.ellipse([306, 932, 354, 980], outline=(248, 214, 108, 245), width=5)
    d2.text((385, 935), "1,000 KM 闭锁断层瞬间撕裂", fill=(252, 242, 218, 250), font=load_font(30, "bold"), stroke_width=3, stroke_fill=(12, 10, 8, 225))
    t2.alpha_composite(ov2)
    draw_transient_badge(t2, "T+00:00 · 智利瓦尔迪维亚 (Mw 9.5)", 182, accent_red=True)
    draw_cinema_headline(t2, "MEGATHRUST RUPTURE · 39.8°S", "一千公里断层瞬间崩断", 268, 64)
    draw_subtitle(t2, "整整一千公里海床彻底撕裂")
    add_vermilion_seal_small(t2)
    tiles.append(("02_00:18_ChileFault", t2))

    # 3. Tile 3 (00:34 板块俯冲原理 — 国家地理级 3D 剖面原画 + 浮动测绘标尺，无不透明方框！)
    t3 = affine_fit(Image.open(ASSETS / "art_01_subduction_cutaway.png").convert("RGB"), W, H, (0.5, 0.52), 1.03).convert("RGBA")
    add_top_scrim(t3, 500, 195)
    ov3 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d3 = ImageDraw.Draw(ov3)
    # 细测绘标尺箭头：海床抬升 +10.0m
    d3.line([(720, 855), (720, 680)], fill=(238, 52, 42, 245), width=6)
    d3.polygon([(720, 660), (706, 688), (734, 688)], fill=(238, 52, 42, 245))
    d3.text((575, 608), "+10.0 m 垂直抬升", fill=(252, 224, 118, 255), font=load_font(34, "bold"), stroke_width=4, stroke_fill=(12, 10, 8, 235))
    t3.alpha_composite(ov3)
    draw_transient_badge(t3, "STEP 02 // 俯冲应力崩断", 182, accent_red=True)
    draw_cinema_headline(t3, "NAZCA PLATE SUBDUCTION", "纳斯卡板块掀高海床十米", 268, 64)
    draw_subtitle(t3, "瞬间将海底向上掀高整整十米")
    add_vermilion_seal_small(t3)
    tiles.append(("03_00:34_Subduction", t3))

    # 4. Tile 4 (00:52 浅水挤压十米巨浪 — 国家地理级剖面原画 + 浮动水深/波速标尺)
    t4 = affine_fit(Image.open(ASSETS / "art_02_tsunami_shoaling_cutaway.png").convert("RGB"), W, H, (0.52, 0.50), 1.03).convert("RGBA")
    add_top_scrim(t4, 520, 200)
    ov4 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d4 = ImageDraw.Draw(ov4)
    f_stat = load_font(32, "mono")
    d4.text((88, 1210), "4,400m  →  12m", fill=(252, 248, 240, 250), font=f_stat, stroke_width=4, stroke_fill=(8, 12, 16, 235))
    d4.text((530, 1210), "748 km/h  →  10.7m", fill=(252, 214, 108, 255), font=f_stat, stroke_width=4, stroke_fill=(8, 12, 16, 235))
    t4.alpha_composite(ov4)
    draw_transient_badge(t4, "STEP 04 // 浅水大陆架挤压", 182, accent_red=False)
    draw_cinema_headline(t4, "GREEN'S LAW AMPLIFICATION", "浅水陆架瞬间挤出十米水墙", 268, 62)
    draw_subtitle(t4, "能量向垂直方向疯狂挤压")
    add_vermilion_seal_small(t4)
    tiles.append(("04_00:52_Shoaling", t4))

    # 5. Tile 5 (01:18 1960 实物证据 — Johnny Harris 白边投影剪报叠放 + 红笔圈注)
    k_bg = ImageEnhance.Contrast(Image.open(ASSETS / "05_kamaishi_japan_1960.jpg").convert("RGB")).enhance(1.22)
    t5 = affine_fit(k_bg, W, H, (0.5, 0.48), 1.05).convert("RGBA")
    t5.alpha_composite(Image.new("RGBA", (W, H), (10, 12, 16, 55)))
    add_top_scrim(t5, 500, 200)
    # 带白边重投影的希洛弯曲停车表剪报卡片
    hilo_raw = ImageEnhance.Contrast(Image.open(ASSETS / "04_hilo_aftermath_1960.jpg").convert("RGB")).enhance(1.18).resize((620, 480), Image.Resampling.LANCZOS)
    card = Image.new("RGBA", (652, 560), (246, 242, 232, 255))
    card.paste(hilo_raw, (16, 16))
    dc = ImageDraw.Draw(card)
    dc.text((22, 506), "HILO, HAWAII · MAY 23, 1960 · 61 DEAD", fill=(185, 28, 24, 255), font=load_font(24, "mono"))
    rot_card = card.rotate(-4.5, resample=Image.Resampling.BICUBIC, expand=True)
    # 柔和投影
    shad_c = Image.new("RGBA", rot_card.size, (0, 0, 0, 0))
    shad_c.paste((0, 0, 0, 155), (0, 0), rot_card.split()[3])
    shad_c = shad_c.filter(ImageFilter.GaussianBlur(10))
    t5.alpha_composite(shad_c, (215 + 16, 735 + 20))
    t5.alpha_composite(rot_card, (215, 735))
    # 红墨水手绘圈注
    ov5 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ov5).ellipse([280, 990, 620, 1210], outline=(222, 34, 28, 240), width=8)
    t5.alpha_composite(ov5)
    draw_transient_badge(t5, "T+22:00 · 希洛61人 · 三陆142人", 182, accent_red=True)
    draw_cinema_headline(t5, "ARCHIVAL DISPATCH · 1960", "跨洋一万七千公里的清晨突袭", 268, 60)
    draw_subtitle(t5, "跨洋一万七千公里吞没三陆港")
    add_vermilion_seal_small(t5)
    tiles.append(("05_01:18_Archives", t5))

    # 6. Tile 6 (01:44 真实 1080p 海浪实拍 + 现代预警逆转)
    w_raw = extract_video_frame(WAVES, 10.2, ff)
    # 电影级冷青高反差调色
    t6_rgb = affine_fit(w_raw, W, H, (0.38, 0.50), 1.12)
    t6_rgb = ImageEnhance.Contrast(t6_rgb).enhance(1.24)
    t6_rgb = ImageEnhance.Color(t6_rgb).enhance(0.86)
    t6 = t6_rgb.convert("RGBA")
    add_top_scrim(t6, 520, 200)
    draw_transient_badge(t6, "STEP 06 // 太平洋海啸预警网 PTWS", 182, accent_red=False)
    draw_cinema_headline(t6, "BLIND SPOT ELIMINATED", "二十二小时盲区 → 十五分钟防线", 268, 58)
    draw_subtitle(t6, "把死亡盲区压缩成十五分钟防线")
    add_vermilion_seal_small(t6)
    tiles.append(("06_01:44_LiveWave", t6))

    # 拼接 3x2 高清预览拼图 (360x640 per tile -> 1080x1280)
    tw, th = 360, 640
    sheet = Image.new("RGB", (tw * 3, th * 2), (10, 12, 16))
    for i, (lbl, im) in enumerate(tiles):
        thumb = im.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        d = ImageDraw.Draw(thumb)
        d.rectangle([0, 0, tw, 28], fill=(10, 12, 16))
        d.text((8, 6), lbl, fill=(255, 224, 128))
        sheet.paste(thumb, ((i % 3) * tw, (i // 3) * th))
    out_sheet = EP_DIR / "ep04_option_a_proof_6frames.png"
    sheet.save(out_sheet, quality=94)
    print("[PROOF] 6 帧方案 A 样张已生成 ->", out_sheet)


if __name__ == "__main__":
    main()
