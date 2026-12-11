#!/usr/bin/env python3
"""
scripts/09_assemble_ep04_option_a.py
《经纬卷宗 // 时空多米诺 04》1960 智利大地震：跨洋 22 小时无声海啸
方案 A（Fern 全画幅电影纪实 × Johnny Harris 桌面实物证据）· 约 120 秒电影级成片直出管线

严格约束与验收门禁：
1. 全画幅 9:16 (1080x1920)，零网页控制台框/常驻表格，每段微镜头 <= 3.5s。
2. 零 apply_film_burn 橙黄漏光、零撕纸声、零瀑布白噪音、零豆腐块字形。
3. 明亮天空底片顶部渐变遮罩 deepen (h_px=540, alpha_max=225)；Tilt 档案卡置于 y=560..600 避开底部安全字幕区 (bottom: 24.5%, MarginV=475)。
4. ep04_04_pacific_rim_wide.mp4 裁剪参数 focus=(0.50, 0.56), zoom=1.14 消除右上角 Mercator 黑边；
   real_pacific_waves_02.webm 只取真实拍岸浪区间 (8.0–14.5s, 20.0–27.0s, 32.0–36.0s)。
5. 双乐章实录管弦配乐（非 Ghost Dance）：
   - 第一乐章 (B01–B08)：Incompetech `Black Vortex.mp3` 活跃段 (16.0s–94.0s)
   - B08->B09 反转前精确呼吸静音 (250ms 余弦淡出 + 0.30s 纯静音 + 350ms 余弦淡入)
   - 第二乐章 (B09–B10 + 1.5s 尾奏)：Incompetech `Impact Prelude.mp3` 活跃段 (64.0s–114.0s)
   - 2.5s 平滑 RMS 电平均衡 + 4.0s 等功率环绕 + 2700Hz/Q1.4/-5.5dB 人声 EQ + 防抽吸闪避 + alimiter=0.90。
6. 抖音高画质直出：1080x1920, 60fps, libx264, -crf 20, -maxrate 10M -bufsize 20M, yuv420p, AAC 192k, attached_pic。
   同步输出 4 轨剪映草稿（video / voiceover_replaceable / two_movement_orchestral_bgm_sfx / subtitles_option_a）。
"""

from __future__ import annotations

import asyncio
import json
import math
import os
import re
import shutil
import subprocess
import time
import wave
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EP_DATA_DIR = PROJECT_ROOT / "data" / "episodes" / "ep04_chile_1960"
EP_ASSETS = EP_DATA_DIR / "assets"
EARTH_DIR = PROJECT_ROOT / "output" / "ep04_clean_earth_plates"
WAVE_VID = PROJECT_ROOT / "assets" / "video" / "ep04_real" / "real_pacific_waves_02.webm"
SFX_DIR = PROJECT_ROOT / "assets" / "audio" / "v9_real"
SCORE_DIR = PROJECT_ROOT / "assets" / "audio" / "ep04_score"
WORK_DIR = EP_DATA_DIR / "_option_a_build"
OUTPUT_DIR = PROJECT_ROOT / "output"

W, H = 1080, 1920
BASE_FPS = 30
EXPORT_FPS = 60
SR = 44100


# ==============================================================================
# 0. 工具、字体、非线形缓动与视觉基元
# ==============================================================================
def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def find_ffprobe() -> str | None:
    exe = shutil.which("ffprobe")
    if exe:
        return exe
    return None


def clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def ease_in_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_out_expo(t: float) -> float:
    t = clamp01(t)
    return 1.0 if t >= 1.0 else 1.0 - (2.0 ** (-10.0 * t))


def ease_out_back(t: float) -> float:
    t = clamp01(t)
    c1, c3 = 1.70158, 2.70158
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def snap_drop(t: float) -> float:
    t = clamp01(t)
    if t < 0.72:
        p = t / 0.72
        return 1.0 - (1.0 - p) ** 2 * (1.0 - 0.14 * p)
    return 1.0 + math.sin((t - 0.72) / 0.28 * math.pi) * 0.015


def load_font(size: int, style: str = "bold") -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    table = {
        "bold": [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc"],
        "serif_zh": [r"C:\Windows\Fonts\simsun.ttc", r"C:\Windows\Fonts\msyhbd.ttc"],
        "serif": [r"C:\Windows\Fonts\georgiab.ttf", r"C:\Windows\Fonts\georgiaz.ttf", r"C:\Windows\Fonts\timesbd.ttf"],
        "mono": [r"C:\Windows\Fonts\consolab.ttf", r"C:\Windows\Fonts\courbd.ttf"],
    }
    for c in table.get(style, table["bold"]):
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


FONT_CACHE: Dict[Tuple[int, str], ImageFont.FreeTypeFont | ImageFont.ImageFont] = {}


def gf(size: int, style: str = "bold") -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    k = (size, style)
    if k not in FONT_CACHE:
        FONT_CACHE[k] = load_font(size, style)
    return FONT_CACHE[k]


def neutralize_wb(img: Image.Image) -> Image.Image:
    rgb = img.convert("RGB")
    arr = np.asarray(rgb, dtype=np.float32)
    means = arr.mean(axis=(0, 1))
    target = float(means.mean())
    if target > 1.0 and means[0] > 0:
        scale = np.clip(target / np.maximum(means, 8.0), 0.78, 1.22)
        # 抑制老照片偏暖泛黄，回归高对比新闻档案中性银盐质感
        scale[0] *= 0.96
        scale[2] *= 1.03
        arr = np.clip(arr * scale[None, None, :], 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")


def prep_photo(
    path: Path,
    contrast: float = 1.10,
    color: float = 0.85,
    brightness: float = 0.92,
    neutral: bool = True,
) -> Image.Image:
    im = Image.open(path).convert("RGB")
    if neutral:
        im = neutralize_wb(im)
    im = ImageEnhance.Contrast(im).enhance(contrast)
    im = ImageEnhance.Color(im).enhance(color)
    im = ImageEnhance.Brightness(im).enhance(brightness)
    return im


def affine_fit(
    src: Image.Image,
    zoom: float = 1.0,
    focus: Tuple[float, float] = (0.5, 0.5),
    out_w: int = W,
    out_h: int = H,
) -> Image.Image:
    sw, sh = src.size
    base_scale = max(out_w / sw, out_h / sh)
    scale = base_scale * max(1.0, zoom)
    view_w = out_w / scale
    view_h = out_h / scale
    cx = sw * focus[0]
    cy = sh * focus[1]
    x0 = max(0.0, min(sw - view_w, cx - view_w * 0.5))
    y0 = max(0.0, min(sh - view_h, cy - view_h * 0.5))
    x1 = x0 + view_w
    y1 = y0 + view_h
    return src.transform(
        (out_w, out_h),
        Image.Transform.EXTENT,
        (x0, y0, x1, y1),
        resample=Image.Resampling.BICUBIC,
    )


def build_vignette_mask(w: int = W, h: int = H, strength: float = 0.52) -> Image.Image:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx - w * 0.5) / (w * 0.52)
    ny = (yy - h * 0.50) / (h * 0.54)
    r2 = nx * nx + ny * ny
    alpha = np.clip((r2 - 0.58) / 0.88, 0.0, 1.0) ** 1.45 * (255.0 * strength)
    arr = np.zeros((h, w, 4), dtype=np.uint8)
    arr[:, :, 0] = 6
    arr[:, :, 1] = 8
    arr[:, :, 2] = 12
    arr[:, :, 3] = alpha.astype(np.uint8)
    return Image.fromarray(arr, mode="RGBA")


VIGNETTE_STD = build_vignette_mask(W, H, 0.52)


def build_top_scrim_img(h_px: int = 540, alpha_max: int = 225) -> Image.Image:
    row = np.zeros((h_px, 1, 4), dtype=np.uint8)
    for y in range(h_px):
        u = 1.0 - (y / float(h_px))
        row[y, 0, 0] = 6
        row[y, 0, 1] = 8
        row[y, 0, 2] = 12
        row[y, 0, 3] = int(alpha_max * (u ** 1.25))
    return Image.fromarray(np.repeat(row, W, axis=1), mode="RGBA")


TOP_SCRIM_STD = build_top_scrim_img(480, 196)
TOP_SCRIM_DEEP = build_top_scrim_img(600, 240)


def add_top_scrim(frame: Image.Image, deep: bool = False) -> Image.Image:
    scrim = TOP_SCRIM_DEEP if deep else TOP_SCRIM_STD
    out = frame.convert("RGBA")
    out.alpha_composite(scrim, dest=(0, 0))
    return out.convert("RGB")


def apply_neutral_dip(frame: Image.Image, intensity: float) -> Image.Image:
    """V9.7 中性暗场过渡（严禁任何橙黄光斑/胶片漏光！）。"""
    k = clamp01(intensity) ** 2.3 * 0.92
    if k <= 0.02:
        return frame
    arr = np.asarray(frame, dtype=np.float32)
    arr = arr * (1.0 - k) + np.array([7.0, 8.0, 11.0], dtype=np.float32)[None, None, :] * k
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")


def whip_pan(img_a: Image.Image, img_b: Image.Image, p: float, direction: int = 1) -> Image.Image:
    p = clamp01(p)
    ep = ease_in_out_cubic(p)
    shift = int(ep * W) * direction
    canvas = Image.new("RGB", (W, H), (8, 10, 14))
    if direction > 0:
        canvas.paste(img_a, (-shift, 0))
        canvas.paste(img_b, (W - shift, 0))
    else:
        canvas.paste(img_a, (-shift, 0))
        canvas.paste(img_b, (-W - shift, 0))
    blur_amt = math.sin(p * math.pi)
    if blur_amt > 0.14:
        # 轻量水平动感模糊
        small = canvas.resize((int(W / (1.0 + 1.4 * blur_amt)), H), Image.Resampling.BILINEAR)
        canvas = small.resize((W, H), Image.Resampling.BILINEAR)
    return canvas


def draw_cinema_headline(
    frame: Image.Image,
    kicker: str,
    title: str,
    sub: str = "",
    y0: int = 158,
    reveal: float = 1.0,
) -> Image.Image:
    out = frame.convert("RGBA")
    draw = ImageDraw.Draw(out)
    r = ease_out_expo(clamp01(reveal))
    dy = int((1.0 - r) * 18)

    # Kicker
    if kicker:
        f_k = gf(21, "mono")
        tw = draw.textlength(kicker, font=f_k)
        x_k = (W - tw) * 0.5
        draw.text((x_k + 1, y0 + dy + 2), kicker, font=f_k, fill=(0, 0, 0, 190))
        draw.text((x_k, y0 + dy), kicker, font=f_k, fill=(214, 175, 58, 240))

    # Headline
    f_t = gf(52, "bold")
    tw = draw.textlength(title, font=f_t)
    x_t = (W - tw) * 0.5
    draw.text((x_t + 2, y0 + 34 + dy + 3), title, font=f_t, fill=(0, 0, 0, 215))
    draw.text((x_t, y0 + 34 + dy), title, font=f_t, fill=(246, 243, 236, 250))

    # Amber thin accent rule
    bar_w = int(min(tw * 0.42, 180) * r)
    if bar_w > 4:
        draw.rectangle(
            [(W * 0.5 - bar_w * 0.5, y0 + 98 + dy), (W * 0.5 + bar_w * 0.5, y0 + 101 + dy)],
            fill=(212, 175, 55, 220),
        )

    if sub:
        f_s = gf(26, "bold")
        sw = draw.textlength(sub, font=f_s)
        x_s = (W - sw) * 0.5
        draw.text((x_s + 1, y0 + 114 + dy + 2), sub, font=f_s, fill=(0, 0, 0, 200))
        draw.text((x_s, y0 + 114 + dy), sub, font=f_s, fill=(205, 214, 222, 235))

    return out.convert("RGB")


def draw_transient_step_badge(
    frame: Image.Image,
    step_label: str,
    detail: str,
    age_sec: float,
    max_sec: float = 2.8,
    y: int = 328,
) -> Image.Image:
    """瞬态多米诺浮标：弹出后停留约 2.8s 即干净淡出，绝不常驻遮挡画面。"""
    if age_sec < 0.0 or age_sec > max_sec:
        return frame
    fi = clamp01(age_sec / 0.24)
    fo = clamp01((max_sec - age_sec) / 0.35)
    alpha = min(fi, fo)
    if alpha <= 0.02:
        return frame

    out = frame.convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    f_tag = gf(22, "mono")
    f_det = gf(25, "bold")
    w1 = d.textlength(step_label, font=f_tag)
    w2 = d.textlength(detail, font=f_det)
    box_w = int(w1 + w2 + 72)
    x0 = int((W - box_w) * 0.5 + (1.0 - ease_out_back(fi)) * 22)
    y0 = y
    a_bg = int(205 * alpha)
    a_tx = int(245 * alpha)

    d.rounded_rectangle([(x0, y0), (x0 + box_w, y0 + 48)], radius=8, fill=(11, 14, 20, a_bg), outline=(200, 30, 30, int(225 * alpha)), width=2)
    d.rounded_rectangle([(x0 + 8, y0 + 8), (x0 + 24 + int(w1), y0 + 40)], radius=4, fill=(200, 30, 30, a_bg))
    d.text((x0 + 16, y0 + 13), step_label, font=f_tag, fill=(250, 248, 244, a_tx))
    d.text((x0 + 38 + int(w1), y0 + 10), detail, font=f_det, fill=(242, 236, 224, a_tx))

    out.alpha_composite(ov)
    return out.convert("RGB")


def draw_vermilion_corner_seal(frame: Image.Image) -> Image.Image:
    """右下角永久朱砂方印「经纬/卷宗」(62x62)。"""
    out = frame.convert("RGBA")
    d = ImageDraw.Draw(out)
    sx, sy, sz = W - 92, H - 106, 60
    d.rounded_rectangle([(sx, sy), (sx + sz, sy + sz)], radius=4, fill=(182, 24, 24, 218), outline=(238, 198, 160, 140), width=1)
    f_seal = gf(21, "serif_zh")
    d.text((sx + 8, sy + 6), "经纬", font=f_seal, fill=(248, 240, 226, 245))
    d.text((sx + 8, sy + 30), "卷宗", font=f_seal, fill=(248, 240, 226, 245))
    return out.convert("RGB")


def build_desk_surface(seed: int = 42) -> Image.Image:
    rng = np.random.default_rng(seed)
    base = np.zeros((H, W, 3), dtype=np.float32)
    base[:, :, 0] = 17.0
    base[:, :, 1] = 19.0
    base[:, :, 2] = 24.0
    grain = rng.normal(0.0, 2.2, size=(H, W, 1)).astype(np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # 柔和顶部斜射暗房聚光
    spot = np.exp(-(((xx - W * 0.48) / 560.0) ** 2 + ((yy - H * 0.44) / 680.0) ** 2)) * 22.0
    arr = np.clip(base + spot[:, :, None] + grain, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB")


DESK_BG = build_desk_surface()


def paste_shadowed_card(
    bg: Image.Image,
    photo: Image.Image,
    target_w: int,
    center_xy: Tuple[int, int],
    angle_deg: float = -2.2,
    border_px: int = 16,
    label_text: str = "",
) -> Image.Image:
    """Johnny Harris 风格白边照片纸卡片，精确居中置于 y=560..600 绝不入侵底部字幕区。"""
    pw, ph = photo.size
    th = int(round(ph * (target_w / pw)))
    rs = photo.resize((target_w, th), Image.Resampling.LANCZOS)
    foot_extra = 40 if label_text else 0
    cw, ch = target_w + border_px * 2, th + border_px * 2 + foot_extra
    card = Image.new("RGBA", (cw, ch), (242, 237, 226, 255))
    card.paste(rs, (border_px, border_px))

    cd = ImageDraw.Draw(card)
    cd.rectangle([(0, 0), (cw - 1, ch - 1)], outline=(196, 188, 172, 255), width=2)
    if label_text:
        cd.text((border_px + 4, border_px + th + 10), label_text, font=gf(21, "mono"), fill=(42, 46, 54, 240))

    rot = card.rotate(angle_deg, expand=True, resample=Image.Resampling.BICUBIC)
    sh = Image.new("RGBA", rot.size, (0, 0, 0, 0))
    sh_alpha = rot.split()[3].point(lambda a: int(a * 0.62))
    sh.paste((0, 0, 0, 255), (0, 0), sh_alpha)
    sh = sh.filter(ImageFilter.GaussianBlur(radius=16))

    cx, cy = center_xy
    out = bg.convert("RGBA")
    px = cx - rot.width // 2
    py = cy - rot.height // 2
    out.alpha_composite(sh, dest=(px + 12, py + 18))
    out.alpha_composite(rot, dest=(px, py))
    return out.convert("RGB")


def draw_hand_circle(
    frame: Image.Image,
    cx: int,
    cy: int,
    rx: int,
    ry: int,
    progress: float,
    color: Tuple[int, int, int] = (206, 28, 28),
    width: int = 6,
) -> Image.Image:
    p = clamp01(progress)
    if p <= 0.02:
        return frame
    out = frame.convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    n_pts = max(8, int(48 * p))
    pts = []
    for i in range(n_pts + 1):
        u = i / 48.0
        ang = -0.35 + u * (math.pi * 2.12)
        wob = 1.0 + 0.04 * math.sin(ang * 3.0) + 0.02 * math.cos(ang * 5.0)
        pts.append((cx + math.cos(ang) * rx * wob, cy + math.sin(ang) * ry * wob))
    if len(pts) >= 2:
        d.line(pts, fill=color + (235,), width=width, joint="curve")
    out.alpha_composite(ov)
    return out.convert("RGB")


def draw_hand_polyline(
    frame: Image.Image,
    pts: List[Tuple[int, int]],
    progress: float,
    color: Tuple[int, int, int] = (212, 34, 34),
    width: int = 6,
    glow: bool = True,
) -> Image.Image:
    p = clamp01(progress)
    if p <= 0.01 or len(pts) < 2:
        return frame
    segs = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
    tot = sum(segs)
    if tot < 1e-3:
        return frame
    target = tot * p
    draw_pts = [pts[0]]
    acc = 0.0
    for i, sl in enumerate(segs):
        if acc + sl <= target:
            draw_pts.append(pts[i + 1])
            acc += sl
        else:
            r = (target - acc) / max(sl, 1e-5)
            nx = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * r
            ny = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * r
            draw_pts.append((int(nx), int(ny)))
            break

    out = frame.convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    if glow and len(draw_pts) >= 2:
        d.line(draw_pts, fill=color + (75,), width=width + 10, joint="curve")
    if len(draw_pts) >= 2:
        d.line(draw_pts, fill=color + (240,), width=width, joint="curve")
    hx, hy = draw_pts[-1]
    d.ellipse([(hx - 9, hy - 9), (hx + 9, hy + 9)], fill=(255, 224, 165, 245))
    out.alpha_composite(ov)
    return out.convert("RGB")


def extract_video_frames_9x16(
    vid_path: Path,
    ffmpeg_exe: str,
    start_sec: float,
    dur_sec: float,
    fps: int = BASE_FPS,
    focus: Tuple[float, float] = (0.50, 0.50),
    zoom: float = 1.0,
    grade: str = "cinema",
) -> List[Image.Image]:
    n_target = max(1, int(round(dur_sec * fps)))
    probe_dir = WORK_DIR / "_vid_cache"
    probe_dir.mkdir(parents=True, exist_ok=True)
    cache_key = f"{vid_path.stem}_{start_sec:.2f}_{dur_sec:.2f}_{fps}_{focus[0]:.2f}_{focus[1]:.2f}_{zoom:.2f}_{grade}"
    out_raw = probe_dir / f"{cache_key}.raw"

    # 用 ffmpeg 解码源帧为原始 RGB 流并裁剪缩放
    cmd = [
        ffmpeg_exe, "-y",
        "-ss", f"{start_sec:.3f}",
        "-t", f"{dur_sec + 0.15:.3f}",
        "-i", str(vid_path),
        "-r", str(fps),
        "-f", "rawvideo",
        "-pix_fmt", "rgb24",
        "-v", "error",
        "-",
    ]
    # 探测视频分辨率
    raw_info = subprocess.run([ffmpeg_exe, "-i", str(vid_path)], capture_output=True, text=True)
    m = re.search(r"(\d{3,4})x(\d{3,4})", raw_info.stderr)
    vw, vh = (int(m.group(1)), int(m.group(2))) if m else (1920, 1080)

    proc = subprocess.run(cmd, capture_output=True, check=True)
    frame_bytes = vw * vh * 3
    buf = proc.stdout
    avail = len(buf) // frame_bytes
    if avail == 0:
        raise RuntimeError(f"Decoded 0 frames from {vid_path} @ {start_sec}s")

    frames: List[Image.Image] = []
    for i in range(n_target):
        src_i = min(avail - 1, i)
        arr = np.frombuffer(buf, dtype=np.uint8, count=frame_bytes, offset=src_i * frame_bytes).reshape((vh, vw, 3))
        im = Image.fromarray(arr, mode="RGB")
        im = affine_fit(im, zoom=zoom, focus=focus)
        if grade == "dark_ocean":
            im = ImageEnhance.Contrast(im).enhance(1.16)
            im = ImageEnhance.Color(im).enhance(0.86)
            im = ImageEnhance.Brightness(im).enhance(0.84)
        elif grade == "earth":
            im = ImageEnhance.Contrast(im).enhance(1.06)
            im = ImageEnhance.Brightness(im).enhance(0.95)
        frames.append(im)
    return frames


def split_newspaper_two_halves(page: Image.Image) -> Tuple[Image.Image, Image.Image]:
    """制作真实粗糙锯齿撕纸边界，将 1960 档案页撕开为左右两半（无撕纸音效）。"""
    rng = np.random.default_rng(1960)
    rgba = page.convert("RGBA")
    arr = np.array(rgba)
    yy = np.arange(H, dtype=np.float32)
    # 随机锯齿撕裂曲线
    seam = W * 0.50 + 26.0 * np.sin(yy * 0.015) + 12.0 * np.cos(yy * 0.043) + rng.normal(0.0, 4.5, size=H)
    seam = np.convolve(seam, np.ones(7) / 7.0, mode="same")

    left_arr = arr.copy()
    right_arr = arr.copy()
    xx = np.arange(W, dtype=np.float32)[None, :]
    seam_2d = seam[:, None]

    left_mask = xx <= seam_2d
    right_mask = xx >= seam_2d
    left_arr[~left_mask] = 0
    right_arr[~right_mask] = 0

    # 沿撕裂线加上浅米白纤维纸毛边
    edge_l = (xx >= (seam_2d - 7.0)) & left_mask
    edge_r = (xx <= (seam_2d + 7.0)) & right_mask
    left_arr[edge_l, :3] = [235, 229, 214]
    right_arr[edge_r, :3] = [235, 229, 214]
    return Image.fromarray(left_arr, mode="RGBA"), Image.fromarray(right_arr, mode="RGBA")


def draw_marigram_strip(frame: Image.Image, progress: float, y_top: int = 580) -> Image.Image:
    """绘制 1960 验潮仪红墨水震荡纸带（Johnny Harris 档案证据风格）。"""
    p = clamp01(progress)
    out = frame.convert("RGBA")
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)

    sx0, sx1 = 76, W - 76
    sy0, sy1 = y_top, y_top + 195
    # 纸带底色带轻微投影
    d.rounded_rectangle([(sx0 + 6, sy0 + 8), (sx1 + 6, sy1 + 8)], radius=8, fill=(0, 0, 0, 145))
    d.rounded_rectangle([(sx0, sy0), (sx1, sy1)], radius=8, fill=(242, 236, 223, 240), outline=(170, 158, 138, 255), width=2)

    # 网格虚线
    for gx in range(sx0 + 60, sx1, 70):
        d.line([(gx, sy0 + 34), (gx, sy1 - 24)], fill=(195, 185, 168, 130), width=1)
    for gy in range(sy0 + 48, sy1 - 20, 36):
        d.line([(sx0 + 18, gy), (sx1 - 18, gy)], fill=(195, 185, 168, 130), width=1)

    d.text((sx0 + 20, sy0 + 10), "ONAGAWA TIDE MARIGRAM // MAY 24-25, 1960 (AMPLITUDE +/- 3.6m)", font=gf(18, "mono"), fill=(50, 52, 58, 235))

    # 动态绘制红墨水验潮曲线
    n_pts = 110
    max_i = max(2, int(n_pts * p))
    pts = []
    mid_y = (sy0 + sy1 + 14) * 0.5
    for i in range(max_i):
        u = i / float(n_pts - 1)
        x = sx0 + 24 + u * (sx1 - sx0 - 48)
        # 22h 后剧烈持续震荡 48 小时
        env = 0.08 if u < 0.14 else (math.sin((u - 0.14) / 0.14 * math.pi * 0.5) if u < 0.28 else 1.0 - 0.35 * max(0.0, u - 0.55))
        osc = math.sin(u * 68.0) * 0.65 + math.sin(u * 145.0) * 0.35
        y = mid_y + osc * 58.0 * env
        pts.append((x, y))
    if len(pts) >= 2:
        d.line(pts, fill=(196, 24, 24, 245), width=3, joint="curve")
        px, py = pts[-1]
        d.ellipse([(px - 5, py - 5), (px + 5, py + 5)], fill=(200, 20, 20, 255))

    out.alpha_composite(ov)
    return out.convert("RGB")


# ==============================================================================
# 1. 10 镜 ~120 秒强悬疑剧本与 TTS 合成
# ==============================================================================
BEATS: List[Dict[str, Any]] = [
    {
        "id": "b01_sanriku_hook",
        "pre_sec": 0.25,
        "post_sec": 0.30,
        "narration": "一九六零年五月二十四日，|凌晨三点的日本三陆渔村，|没感觉到一丝地震，|整片大海却突然退干，|露出漆黑的海底！",
    },
    {
        "id": "b02_dispatch_tear",
        "pre_sec": 0.20,
        "post_sec": 0.85,  # 留出 0.72s 静音整页撕报入地图
        "narration": "二十二小时前，|地球另一端到底发生了什么？|翻开一九六零年五月|美国号外与发报电文，|坐标直指智利南部瓦尔迪维亚。",
    },
    {
        "id": "b03_nazca_rupture",
        "pre_sec": 0.15,
        "post_sec": 0.25,
        "narration": "海底纳斯卡板块，|正以每年八厘米的速度，|死死顶入南美大陆下方；|百年蓄满的应力在一瞬间崩断，|爆发九点五级人类最强地震！",
    },
    {
        "id": "b04_seabed_uplift",
        "pre_sec": 0.15,
        "post_sec": 0.30,
        "narration": "上千公里的海底断层，|在几十秒内垂直掀高十米；|数万亿吨太平洋海水，|被海床整块向上托起，|坍塌成第一枚海底多米诺。",
    },
    {
        "id": "b05_invisible_jet",
        "pre_sec": 0.15,
        "post_sec": 0.30,
        "narration": "最反常的是在深水区，|它的波高往往只有几十厘米，|连过往渔船都毫无察觉；|却在四千多米深海里，|以七百五十公里时速狂奔，|堪比一架隐形喷气客机。",
    },
    {
        "id": "b06_shoaling_wall",
        "pre_sec": 0.15,
        "post_sec": 0.30,
        "narration": "可一旦撞上夏威夷与日本|浅水大陆架，|前排浪头遇阻骤然刹车，|后方海量海水追尾挤压，|海啸墙垂直暴涨十米以上！",
    },
    {
        "id": "b07_hilo_kamaishi",
        "pre_sec": 0.15,
        "post_sec": 0.30,
        "narration": "震后十五小时，|夏威夷希洛全城断电，|铸铁停车表被水墙折弯，|六十一人遇难；|二十二小时后，|日本釜石港在凌晨突遭横扫，|一百四十二人遇难。",
    },
    {
        "id": "b08_noaa_blindspot",
        "pre_sec": 0.15,
        "post_sec": 0.55,  # 留出结尾 0.30s 纯静音反转呼吸黑洞
        "narration": "事后翻开官方等时图才发现，|整整二十二个小时里，|竟然没有一道跨洋警报|跑赢这道水下死神；|港口的验潮仪纸带，|疯狂震荡了整整两天。",
    },
    {
        "id": "b09_dart_reversal",
        "pre_sec": 0.25,
        "post_sec": 0.25,
        "is_twist": True,
        "narration": "但这场跨洋灾难也改写了历史，|太平洋海啸预警网由此诞生；|布满大洋底部的深海压力浮标，|二十四小时盯紧每条俯冲海沟，|把二十二小时的通讯盲区，|硬生生压缩成十五分钟防线。",
    },
    {
        "id": "b10_archive_outro",
        "pre_sec": 0.20,
        "post_sec": 1.35,  # 利落 0.8s 封条落印 + 余韵
        "narration": "智利海底一道十米断层，|改写了太平洋百年的防御秩序；|下期《经纬卷宗》，|我们去看看世界上最怪异的|国中飞地迷宫。",
    },
]


def validate_narration_lines() -> None:
    for b in BEATS:
        for seg in b["narration"].split("|"):
            pure = seg.strip()
            if len(pure) < 4 or len(pure) > 15:
                raise ValueError(f"字幕超长/过短 ({len(pure)}字) in {b['id']}: {pure!r}")
    print("[CHECK] 10 镜全部字幕分行均严格落在 4-15 字区间。", flush=True)


async def _tts(text: str, rate: str, pitch: str, out: Path) -> None:
    import edge_tts

    await edge_tts.Communicate(text.replace("|", ""), voice="zh-CN-YunjianNeural", rate=rate, pitch=pitch).save(str(out))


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


def synthesize_all_tts(ffmpeg_exe: str) -> List[Dict[str, Any]]:
    raw_dir = WORK_DIR / "tts_raw"
    norm_dir = WORK_DIR / "tts_norm"
    raw_dir.mkdir(parents=True, exist_ok=True)
    norm_dir.mkdir(parents=True, exist_ok=True)

    cur_sec = 0.0
    tl_beats: List[Dict[str, Any]] = []
    print("[TTS] 正在生成并归一化 10 镜解说音轨...", flush=True)

    for idx, b in enumerate(BEATS, 1):
        bid = b["id"]
        mp3 = raw_dir / f"{idx:02d}_{bid}.mp3"
        if not mp3.exists():
            asyncio.run(_tts(b["narration"], "+21%", "-3Hz", mp3))

        wav = norm_dir / f"{idx:02d}_{bid}.wav"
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
        dur = float(b["pre_sec"]) + sp_sec + float(b["post_sec"])
        item = {
            "idx": idx,
            "id": bid,
            "narration": b["narration"],
            "is_twist": bool(b.get("is_twist", False)),
            "start_sec": round(cur_sec, 4),
            "speech_start_sec": round(cur_sec + float(b["pre_sec"]), 4),
            "speech_end_sec": round(cur_sec + float(b["pre_sec"]) + sp_sec, 4),
            "end_sec": round(cur_sec + dur, 4),
            "duration_sec": round(dur, 4),
            "speech_sec": round(sp_sec, 4),
            "wav_path": str(wav),
        }
        tl_beats.append(item)
        cur_sec += dur
        print(f"  -> {idx:02d} {bid:22s} | {item['start_sec']:6.2f}s - {item['end_sec']:6.2f}s ({dur:.2f}s)", flush=True)

    print(f"[TIMELINE] 总时长 {cur_sec:.2f}s (~{cur_sec/60.0:.2f} min)", flush=True)
    return tl_beats


# ==============================================================================
# 2. 封面海报合成 (EP 04 Option A 9:16)
# ==============================================================================
def build_ep04_cover() -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    cover_path = OUTPUT_DIR / "ep04_chile_1960_option_a_cover_9x16.png"

    base = prep_photo(EP_ASSETS / "art_03_sanriku_dawn_recede.png", contrast=1.16, color=0.92, brightness=0.88, neutral=False)
    im = affine_fit(base, zoom=1.08, focus=(0.50, 0.48))
    im = add_top_scrim(im, deep=True)

    # 底部加重压暗确保坐标和方印清楚
    arr = np.asarray(im, dtype=np.float32)
    yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None, None]
    bot_fade = np.clip((yy - 0.62) / 0.38, 0.0, 1.0) ** 1.4 * 0.72
    arr = arr * (1.0 - bot_fade) + np.array([7.0, 9.0, 13.0], dtype=np.float32)[None, None, :] * bot_fade
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")

    out = im.convert("RGBA")
    out.alpha_composite(VIGNETTE_STD)
    d = ImageDraw.Draw(out)

    # 顶部频道标
    kicker = "经纬卷宗 // 时空多米诺 04"
    fk = gf(26, "bold")
    kw = d.textlength(kicker, font=fk)
    d.rounded_rectangle([((W - kw) * 0.5 - 24, 210), ((W + kw) * 0.5 + 24, 260)], radius=6, fill=(14, 17, 24, 215), outline=(212, 175, 55, 195), width=2)
    d.text(((W - kw) * 0.5, 220), kicker, font=fk, fill=(228, 192, 82, 245))

    # 主标题（超大张力防踩雷）
    t1 = "凌晨3点 · 无震退潮"
    f1 = gf(86, "bold")
    w1 = d.textlength(t1, font=f1)
    d.text(((W - w1) * 0.5 + 4, 326), t1, font=f1, fill=(0, 0, 0, 230))
    d.text(((W - w1) * 0.5, 320), t1, font=f1, fill=(248, 245, 238, 255))

    t2 = "跨洋22小时死亡倒计时"
    f2 = gf(52, "bold")
    w2 = d.textlength(t2, font=f2)
    d.rounded_rectangle([((W - w2) * 0.5 - 28, 434), ((W + w2) * 0.5 + 28, 514)], radius=8, fill=(190, 26, 26, 235))
    d.text(((W - w2) * 0.5, 444), t2, font=f2, fill=(252, 248, 240, 255))

    # 底部坐标线
    coord = "38.24°S 73.05°W  >>>  17,000 KM  >>>  39.27°N 141.88°E"
    fc = gf(21, "mono")
    wc = d.textlength(coord, font=fc)
    d.text(((W - wc) * 0.5, H - 235), coord, font=fc, fill=(214, 182, 92, 240))

    final = draw_vermilion_corner_seal(out.convert("RGB"))
    final.save(cover_path, quality=95)
    print(f"[COVER] 已生成 9:16 封面 -> {cover_path}", flush=True)
    return cover_path


# ==============================================================================
# 3. 28 个高频微镜头电影级合成 (每镜 <= 3.5s)
# ==============================================================================
def render_all_beats_video(tl_beats: List[Dict[str, Any]], ffmpeg_exe: str) -> Tuple[Path, List[Dict[str, Any]]]:
    clips_dir = WORK_DIR / "beat_clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    print("[ASSETS] 正在预加载 1960 档案底片、NatGeo 剖面原画与纯净 3D 地球镜头...", flush=True)
    art_recede = prep_photo(EP_ASSETS / "art_03_sanriku_dawn_recede.png", contrast=1.10, color=0.92, brightness=0.92, neutral=False)
    art_sub = prep_photo(EP_ASSETS / "art_01_subduction_cutaway.png", contrast=1.10, color=0.92, brightness=0.92, neutral=False)
    art_shoal = prep_photo(EP_ASSETS / "art_02_tsunami_shoaling_cutaway.png", contrast=1.10, color=0.92, brightness=0.92, neutral=False)

    arch_dispatch = prep_photo(EP_ASSETS / "02_chile_quake_1960.jpg", contrast=1.16, color=0.22, brightness=0.96, neutral=True)
    arch_valdivia = prep_photo(EP_ASSETS / "01_valdivia_1960.jpg", contrast=1.14, color=0.72, brightness=0.90, neutral=True)
    arch_shakemap = prep_photo(EP_ASSETS / "06_valdivia_street_1960.jpg", contrast=1.10, color=0.90, brightness=0.92, neutral=False)
    arch_hilo = prep_photo(EP_ASSETS / "04_hilo_aftermath_1960.jpg", contrast=1.12, color=0.68, brightness=0.90, neutral=True)
    arch_kamaishi = prep_photo(EP_ASSETS / "05_kamaishi_japan_1960.jpg", contrast=1.06, color=0.55, brightness=0.72, neutral=True)
    # 轻微压暗并微冷调 NOAA 等时图，避免高饱和亮黄等高线造成偏黄感并凸显标题
    arch_noaa = prep_photo(EP_ASSETS / "03_travel_time_noaa_1960.jpg", contrast=1.08, color=0.70, brightness=0.76, neutral=False)
    _noaa_arr = np.asarray(arch_noaa, dtype=np.float32)
    _noaa_arr[:, :, 0] *= 0.84
    _noaa_arr[:, :, 1] *= 0.94
    _noaa_arr[:, :, 2] = np.minimum(255.0, _noaa_arr[:, :, 2] * 1.06)
    arch_noaa = Image.fromarray(np.clip(_noaa_arr, 0, 255).astype(np.uint8), mode="RGB")

    # 预提取干净 3D 卫星地球序列与 1080p 真海浪（严格避开非拍岸与 Mercator 黑角）
    earth_valdivia = extract_video_frames_9x16(EARTH_DIR / "ep04_01_valdivia_trench.mp4", ffmpeg_exe, 0.0, 3.0, BASE_FPS, focus=(0.50, 0.50), zoom=1.03, grade="earth")
    earth_pacific = extract_video_frames_9x16(EARTH_DIR / "ep04_02_pacific_crossing.mp4", ffmpeg_exe, 0.0, 3.0, BASE_FPS, focus=(0.50, 0.50), zoom=1.03, grade="earth")
    earth_sanriku = extract_video_frames_9x16(EARTH_DIR / "ep04_03_sanriku_coast.mp4", ffmpeg_exe, 0.0, 3.0, BASE_FPS, focus=(0.50, 0.50), zoom=1.03, grade="earth")
    earth_wide = extract_video_frames_9x16(EARTH_DIR / "ep04_04_pacific_rim_wide.mp4", ffmpeg_exe, 0.0, 3.0, BASE_FPS, focus=(0.50, 0.56), zoom=1.14, grade="earth")

    waves_b01 = extract_video_frames_9x16(WAVE_VID, ffmpeg_exe, 20.0, 3.5, BASE_FPS, focus=(0.38, 0.50), zoom=1.12, grade="dark_ocean")
    waves_b05 = extract_video_frames_9x16(WAVE_VID, ffmpeg_exe, 32.0, 4.5, BASE_FPS, focus=(0.52, 0.48), zoom=1.10, grade="dark_ocean")
    waves_b06 = extract_video_frames_9x16(WAVE_VID, ffmpeg_exe, 8.0, 4.5, BASE_FPS, focus=(0.38, 0.50), zoom=1.12, grade="dark_ocean")

    dispatch_full = affine_fit(arch_dispatch, zoom=1.06, focus=(0.50, 0.50))
    half_l, half_r = split_newspaper_two_halves(dispatch_full)

    def sample_seq(seq: List[Image.Image], u: float, pingpong: bool = True) -> Image.Image:
        u = clamp01(u)
        if pingpong and len(seq) > 2:
            k = int(u * (len(seq) - 1))
        else:
            k = int(u * (len(seq) - 1))
        return seq[min(len(seq) - 1, max(0, k))]

    # 记录额外精确拟音卡点事件（由视觉微切换自动驱动）
    sfx_events: List[Dict[str, Any]] = []
    clip_paths: List[Path] = []

    for b in tl_beats:
        bid = b["id"]
        dur = float(b["duration_sec"])
        t_start = float(b["start_sec"])
        n_frames = max(1, int(round(dur * BASE_FPS)))
        out_mp4 = clips_dir / f"{b['idx']:02d}_{bid}.mp4"
        clip_paths.append(out_mp4)

        # 添加精确每镜 SFX 触发时间点
        if bid == "b01_sanriku_hook":
            sfx_events.append({"t": t_start + 0.05, "kind": "bass_low"})
            sfx_events.append({"t": t_start + dur * 0.34, "kind": "shutter"})
        elif bid == "b02_dispatch_tear":
            sfx_events.append({"t": t_start + 0.06, "kind": "page"})
            sfx_events.append({"t": t_start + dur * 0.44, "kind": "shutter"})
        elif bid == "b03_nazca_rupture":
            sfx_events.append({"t": t_start + 0.08, "kind": "typewriter"})
            sfx_events.append({"t": t_start + dur * 0.38, "kind": "shutter"})
            sfx_events.append({"t": t_start + dur * 0.72, "kind": "shutter"})
        elif bid == "b04_seabed_uplift":
            sfx_events.append({"t": t_start + 0.08, "kind": "rupture"})
            sfx_events.append({"t": t_start + 0.16, "kind": "typewriter"})
        elif bid == "b05_invisible_jet":
            sfx_events.append({"t": t_start + 0.08, "kind": "typewriter"})
        elif bid == "b06_shoaling_wall":
            sfx_events.append({"t": t_start + 0.08, "kind": "typewriter"})
            sfx_events.append({"t": t_start + dur * 0.42, "kind": "rupture"})
            sfx_events.append({"t": t_start + dur * 0.72, "kind": "bass_heavy"})
        elif bid == "b07_hilo_kamaishi":
            sfx_events.append({"t": t_start + 0.08, "kind": "page"})
            sfx_events.append({"t": t_start + dur * 0.45, "kind": "shutter"})
            sfx_events.append({"t": t_start + dur * 0.76, "kind": "typewriter"})
        elif bid == "b08_noaa_blindspot":
            sfx_events.append({"t": t_start + 0.08, "kind": "shutter"})
        elif bid == "b09_dart_reversal":
            sfx_events.append({"t": t_start + 0.04, "kind": "bass_heavy"})
            sfx_events.append({"t": t_start + 0.14, "kind": "typewriter"})
            sfx_events.append({"t": t_start + dur * 0.52, "kind": "typewriter"})
        elif bid == "b10_archive_outro":
            sfx_events.append({"t": t_start + dur * 0.55, "kind": "stamp"})

        if out_mp4.exists() and out_mp4.stat().st_size > 200_000:
            print(f"[CACHE-BEAT] {b['idx']:02d} {bid} 复用已渲染片段。", flush=True)
            continue

        print(f"[RENDER-BEAT] {b['idx']:02d} {bid} ({n_frames} frames @ {BASE_FPS}fps)...", flush=True)
        cmd = [
            ffmpeg_exe, "-y",
            "-f", "rawvideo",
            "-vcodec", "rawvideo",
            "-s", f"{W}x{H}",
            "-pix_fmt", "rgb24",
            "-r", str(BASE_FPS),
            "-i", "-",
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "16",
            "-pix_fmt", "yuv420p",
            "-v", "error",
            str(out_mp4),
        ]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

        try:
            for fi in range(n_frames):
                p = fi / max(1, n_frames - 1)
                t_local = fi / float(BASE_FPS)

                if bid == "b01_sanriku_hook":
                    if p < 0.33:
                        u = p / 0.33
                        fr = sample_seq(waves_b01, u)
                        fr = add_top_scrim(fr, deep=True)
                        fr = draw_cinema_headline(fr, "MAY 24, 1960 // 03:00 JST", "凌晨三点 · 大海突然退干", "日本三陆海岸 · 震感为零", reveal=u * 3.0)
                    elif p < 0.70:
                        u = (p - 0.33) / 0.37
                        fr = affine_fit(art_recede, zoom=1.04 + 0.09 * ease_in_out_cubic(u), focus=(0.50, 0.52 - 0.03 * u))
                        fr = add_top_scrim(fr, deep=True)
                        fr = draw_cinema_headline(fr, "39.27°N 141.88°E", "毫无前兆的诡异退潮", "近海渔船直接搁浅在淤泥海底", reveal=1.0)
                        fr = draw_transient_step_badge(fr, "T+22:00", "无震退潮异常", t_local - dur * 0.33, max_sec=2.6)
                    else:
                        u = (p - 0.70) / 0.30
                        fr = affine_fit(art_recede, zoom=1.14 + 0.12 * ease_in_out_cubic(u), focus=(0.50, 0.47 - 0.06 * u))
                        fr = add_top_scrim(fr, deep=True)
                        fr = draw_cinema_headline(fr, "HORIZON ALERT // 03:02 JST", "远方地平线正浮出白线", "二十二小时前的太平洋另一端", reveal=1.0)
                        fr = draw_hand_polyline(fr, [(160, 820), (540, 808), (920, 822)], u * 1.4, color=(235, 195, 70), width=4, glow=True)
                    if p > 0.94:
                        fr = apply_neutral_dip(fr, (p - 0.94) / 0.06)

                elif bid == "b02_dispatch_tear":
                    if p < 0.38:
                        u = p / 0.38
                        drop = snap_drop(min(1.0, u * 2.2))
                        card = prep_photo(EP_ASSETS / "02_chile_quake_1960.jpg", contrast=1.18, color=0.20, brightness=0.96, neutral=True)
                        cy = int(890 - (1.0 - drop) * 200)
                        fr = paste_shadowed_card(DESK_BG, card, target_w=800, center_xy=(W // 2, cy), angle_deg=-1.6, border_px=18, label_text="INWARD DISPATCH // MAY 1960 CHILE")
                        fr = add_top_scrim(fr, deep=False)
                        fr = draw_cinema_headline(fr, "ARCHIVAL EVIDENCE 01", "二十二小时前的发报电文", "跨越太平洋一万七千公里", reveal=u * 3.0)
                        if u > 0.28:
                            fr = draw_hand_circle(fr, 540, 795, 275, 92, (u - 0.28) / 0.55)
                    elif p < 0.47:
                        # 0.72s 静音整页双半撕开露出真实 3D 卫星地球（严禁撕纸音）
                        u = (p - 0.38) / 0.09
                        eu = ease_in_out_cubic(u)
                        under = sample_seq(earth_valdivia, 0.05 + 0.15 * u).convert("RGBA")
                        sep = int(eu * 620)
                        rot_deg = eu * 7.5
                        l_part = half_l.rotate(rot_deg, expand=False)
                        r_part = half_r.rotate(-rot_deg, expand=False)
                        under.alpha_composite(l_part, dest=(-sep, int(eu * 45)))
                        under.alpha_composite(r_part, dest=(sep, int(eu * 45)))
                        fr = add_top_scrim(under.convert("RGB"), deep=False)
                    else:
                        u = (p - 0.47) / 0.53
                        fr = sample_seq(earth_valdivia, 0.15 + 0.85 * u)
                        fr = add_top_scrim(fr, deep=False)
                        fr = draw_cinema_headline(fr, "38.24°S 73.05°W", "智利南部 · 瓦尔迪维亚海沟", "全球地震仪同时破表的终点坐标", reveal=min(1.0, u * 3.2))

                elif bid == "b03_nazca_rupture":
                    if p < 0.38:
                        u = p / 0.38
                        fr = sample_seq(earth_valdivia, 0.25 + 0.70 * u)
                        fr = add_top_scrim(fr, deep=False)
                        fr = draw_hand_polyline(fr, [(455, 620), (470, 820), (485, 1020), (492, 1210)], u * 1.4, color=(212, 32, 32), width=8)
                        fr = draw_cinema_headline(fr, "NAZCA SUBDUCTION ZONE", "纳斯卡板块百年应力崩断", "Mw 9.5 · 人类仪器记录最强地震", reveal=min(1.0, u * 3.0))
                        fr = draw_transient_step_badge(fr, "STEP 01", "1,000 KM 断层撕裂", t_local, max_sec=2.9)
                    elif p < 0.72:
                        u = (p - 0.38) / 0.34
                        fr_prev = add_top_scrim(sample_seq(earth_valdivia, 0.95), deep=False)
                        fr_curr = affine_fit(arch_valdivia, zoom=1.06 + 0.08 * u, focus=(0.40 + 0.20 * ease_in_out_cubic(u), 0.52))
                        fr_curr = paste_shadowed_card(fr_curr, arch_valdivia, target_w=540, center_xy=(W // 2, 740), angle_deg=-2.2, label_text="VALDIVIA STREET · MAY 1960")
                        fr_curr = add_top_scrim(fr_curr, deep=True)
                        fr_curr = draw_cinema_headline(fr_curr, "MAY 22, 1960 // 15:11 CLT", "瓦尔迪维亚全城地面错位", "能量相当于两万倍广岛原子弹", reveal=1.0)
                        if u < 0.14:
                            fr = whip_pan(fr_prev, fr_curr, u / 0.14, direction=1)
                        else:
                            fr = fr_curr
                    else:
                        u = (p - 0.72) / 0.28
                        fr = affine_fit(arch_shakemap, zoom=1.06 + 0.12 * ease_in_out_cubic(u), focus=(0.50, 0.52))
                        fr = add_top_scrim(fr, deep=False)
                        fr = draw_hand_circle(fr, 540, 860, 140, 140, min(1.0, u * 2.0), color=(224, 52, 36), width=6)
                        fr = draw_cinema_headline(fr, "USGS SHAKEMAP // INTENSITY XII", "整条安第斯西麓都在剧烈震颤", "真正的杀机却藏在漆黑海底", reveal=1.0)
                    if p > 0.94:
                        fr = apply_neutral_dip(fr, (p - 0.94) / 0.06)

                elif bid == "b04_seabed_uplift":
                    if p < 0.42:
                        u = p / 0.42
                        fr = affine_fit(art_sub, zoom=1.04 + 0.08 * ease_in_out_cubic(u), focus=(0.50, 0.54 - 0.04 * u))
                        fr = add_top_scrim(fr, deep=True)
                        fr = draw_cinema_headline(fr, "VERTICAL DISPLACEMENT // +10.0m", "上千公里海床垂直掀高十米", "数万亿吨太平洋海水被整块托起", reveal=min(1.0, u * 3.0))
                        fr = draw_transient_step_badge(fr, "STEP 02", "+10m 海底抬升", t_local, max_sec=2.9)
                    elif p < 0.75:
                        u = (p - 0.42) / 0.33
                        fr = affine_fit(art_sub, zoom=1.18 + 0.10 * u, focus=(0.38 + 0.24 * ease_in_out_cubic(u), 0.48))
                        fr = add_top_scrim(fr, deep=True)
                        fr = draw_cinema_headline(fr, "POTENTIAL ENERGY SURGE", "海洋表面瞬间拱起百公里巨脊", "重力坍塌化作第一枚海底多米诺", reveal=1.0)
                        fr = draw_hand_polyline(fr, [(380, 990), (540, 860), (700, 990)], u * 1.4, color=(238, 185, 58), width=5)
                    else:
                        u = (p - 0.75) / 0.25
                        fr = sample_seq(earth_valdivia, 0.40 + 0.60 * u)
                        fr = add_top_scrim(fr, deep=False)
                        fr = draw_cinema_headline(fr, "PACIFIC OUTBOUND VECTOR", "水下能量向整片大洋辐射", "目标直指西北一万七千公里外", reveal=1.0)
                        # 辐射同心波环
                        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                        d = ImageDraw.Draw(ov)
                        rad = int(80 + u * 340)
                        d.ellipse([(540 - rad, 920 - rad), (540 + rad, 920 + rad)], outline=(218, 42, 42, int(210 * (1.0 - 0.4 * u))), width=4)
                        tmp = fr.convert("RGBA")
                        tmp.alpha_composite(ov)
                        fr = tmp.convert("RGB")
                    if p > 0.94:
                        fr = apply_neutral_dip(fr, (p - 0.94) / 0.06)

                elif bid == "b05_invisible_jet":
                    if p < 0.40:
                        u = p / 0.40
                        fr = sample_seq(earth_pacific, u * 0.65)
                        fr = add_top_scrim(fr, deep=False)
                        fr = draw_cinema_headline(fr, "OPEN OCEAN // 4,400m DEPTH", "深海波高仅几十厘米", "过往货轮完全感觉不到它经过", reveal=min(1.0, u * 3.0))
                        fr = draw_transient_step_badge(fr, "STEP 03", "750 km/h 隐形高速波", t_local, max_sec=2.9)
                    elif p < 0.72:
                        u = (p - 0.40) / 0.32
                        fr = sample_seq(earth_pacific, 0.35 + 0.65 * u)
                        fr = add_top_scrim(fr, deep=False)
                        fr = draw_hand_polyline(fr, [(760, 1180), (620, 980), (490, 810), (340, 680)], u * 1.3, color=(216, 40, 40), width=7)
                        fr = draw_cinema_headline(fr, "v = sqrt(g * h) ≈ 748 km/h", "深海四千米里狂奔的冲击波", "航速堪比大型喷气式客机", reveal=1.0)
                    else:
                        u = (p - 0.72) / 0.28
                        fr = sample_seq(waves_b05, u)
                        fr = add_top_scrim(fr, deep=True)
                        fr = draw_cinema_headline(fr, "SILENT TRANSIT // 17,000 KM", "万亿吨能量藏在深海之下", "整整半个地球没有任何防备", reveal=1.0)
                    if p > 0.94:
                        fr = apply_neutral_dip(fr, (p - 0.94) / 0.06)

                elif bid == "b06_shoaling_wall":
                    if p < 0.38:
                        u = p / 0.38
                        fr = affine_fit(art_shoal, zoom=1.04 + 0.08 * ease_in_out_cubic(u), focus=(0.50, 0.50))
                        fr = add_top_scrim(fr, deep=True)
                        fr = draw_cinema_headline(fr, "SHOALING PHYSICS // DEPTH 4,400m -> 12m", "浅水大陆架急剧减速", "能量在几分钟内向垂直方向压缩", reveal=min(1.0, u * 3.0))
                        fr = draw_transient_step_badge(fr, "STEP 04", "浅水效应：波高暴涨十米", t_local, max_sec=2.9)
                    elif p < 0.72:
                        u = (p - 0.38) / 0.34
                        fr = affine_fit(art_shoal, zoom=1.22 + 0.08 * u, focus=(0.68 - 0.34 * ease_in_out_cubic(u), 0.52))
                        fr = add_top_scrim(fr, deep=True)
                        depth_m = int(round(4400 - 4388 * ease_in_out_cubic(u)))
                        wave_m = 0.6 + 10.1 * ease_in_out_cubic(u)
                        fr = draw_cinema_headline(fr, f"DEPTH {depth_m}m  //  WAVE {wave_m:.1f}m", "前排急刹 · 后排海水追尾挤压", "十米以上的黑水高墙扑向海岸", reveal=1.0)
                    else:
                        u = (p - 0.72) / 0.28
                        fr_prev = add_top_scrim(affine_fit(art_shoal, zoom=1.30, focus=(0.34, 0.52)), deep=True)
                        fr_curr = sample_seq(waves_b06, u)
                        fr_curr = add_top_scrim(fr_curr, deep=True)
                        fr_curr = draw_cinema_headline(fr_curr, "10.7m WALL OF WATER", "整座港口被水墙正面拍碎", "第一站 · 夏威夷希洛港", reveal=1.0)
                        if u < 0.14:
                            fr = whip_pan(fr_prev, fr_curr, u / 0.14, direction=-1)
                        else:
                            fr = fr_curr
                    if p > 0.94:
                        fr = apply_neutral_dip(fr, (p - 0.94) / 0.06)

                elif bid == "b07_hilo_kamaishi":
                    if p < 0.45:
                        u = p / 0.45
                        # Tilt 档案卡安全居中置于 y=740 避开上方主标题与 bottom: 24.5% (y=1445) 字幕区
                        drop = snap_drop(min(1.0, u * 2.5))
                        fr = paste_shadowed_card(DESK_BG, arch_hilo, target_w=740, center_xy=(W // 2, int(740 - (1.0 - drop) * 140)), angle_deg=-2.4, border_px=18, label_text="T+15:00 // HILO, HAWAII (BENT METERS, 61 LOST)")
                        fr = add_top_scrim(fr, deep=False)
                        fr = draw_cinema_headline(fr, "T+15 HOURS // HAWAII", "夏威夷希洛 · 铸铁表被水墙折弯", "全城断电 · 六十一人遇难", reveal=min(1.0, u * 3.0))
                        if u > 0.32:
                            fr = draw_hand_circle(fr, 535, 745, 195, 130, (u - 0.32) / 0.55)
                    elif p < 0.76:
                        u = (p - 0.45) / 0.31
                        fr = affine_fit(arch_kamaishi, zoom=1.05 + 0.11 * ease_in_out_cubic(u), focus=(0.50, 0.50))
                        fr = add_top_scrim(fr, deep=True)
                        fr = draw_cinema_headline(fr, "T+22 HOURS // KAMAISHI, JAPAN", "三陆釜石港 · 清晨毫无防备", "一百四十二人在废墟中失踪", reveal=1.0)
                        fr = draw_transient_step_badge(fr, "STEP 05", "T+22:00 越洋致命打击", t_local - dur * 0.45, max_sec=2.9)
                        if u > 0.25:
                            fr = draw_hand_circle(fr, 490, 920, 210, 145, (u - 0.25) / 0.55)
                    else:
                        u = (p - 0.76) / 0.24
                        fr = affine_fit(arch_kamaishi, zoom=1.16 + 0.05 * u, focus=(0.50, 0.52))
                        fr = add_top_scrim(fr, deep=True)
                        fr = draw_marigram_strip(fr, u, y_top=575)
                        fr = draw_cinema_headline(fr, "MAY 24-25 // MARIGRAM RECORD", "整整两昼夜的海湾来回共振", "验潮仪针尖几近甩出纸带", reveal=1.0)
                    if p > 0.94:
                        fr = apply_neutral_dip(fr, (p - 0.94) / 0.06)

                elif bid == "b08_noaa_blindspot":
                    if p < 0.42:
                        u = p / 0.42
                        fr = affine_fit(arch_noaa, zoom=1.05 + 0.10 * ease_in_out_cubic(u), focus=(0.50, 0.52))
                        fr = add_top_scrim(fr, deep=True)
                        fr = draw_cinema_headline(fr, "NOAA TRAVEL-TIME ISOCHRONS // 1960", "事后还原的太平洋等时图", "五小时 · 十五小时 · 二十二小时", reveal=min(1.0, u * 3.0))
                    elif p < 0.78:
                        u = (p - 0.42) / 0.36
                        fr = affine_fit(arch_noaa, zoom=1.16 + 0.10 * u, focus=(0.45 - 0.10 * u, 0.45))
                        fr = add_top_scrim(fr, deep=True)
                        fr = draw_hand_polyline(fr, [(790, 1080), (540, 860), (260, 710)], u * 1.2, color=(224, 38, 38), width=7)
                        fr = draw_cinema_headline(fr, "ZERO TRANSOCEANIC WARNING", "没有一道警报跑赢海啸波", "整片北太平洋处于信息盲区", reveal=1.0)
                    else:
                        u = (p - 0.78) / 0.22
                        fr = sample_seq(earth_sanriku, u)
                        fr = add_top_scrim(fr, deep=False)
                        fr = draw_cinema_headline(fr, "SANRIKU COAST // MAY 1960", "血的代价换来转折起点", reveal=1.0)
                        # 为 0.30s 纯静音反转呼吸准备平稳暗场淡出
                        if u > 0.35:
                            fr = apply_neutral_dip(fr, (u - 0.35) / 0.65)

                elif bid == "b09_dart_reversal":
                    if p < 0.52:
                        u = p / 0.52
                        # 严格 focus=(0.50, 0.56), zoom=1.14 裁除左下/右上极小墨卡托黑边
                        fr = sample_seq(earth_wide, u * 0.65)
                        fr = add_top_scrim(fr, deep=False)
                        # 绘制现代深海 DART 浮标监测网格连线
                        fr = draw_hand_polyline(fr, [(760, 1140), (630, 990), (500, 880), (320, 770)], u * 1.4, color=(64, 212, 186), width=5)
                        fr = draw_cinema_headline(fr, "PTWC & DART BUOY NETWORK", "太平洋海啸预警网由此诞生", "海底压力传感器二十四小时监测", reveal=min(1.0, u * 3.0))
                        fr = draw_transient_step_badge(fr, "STEP 06", "22 小时 -> 15 分钟预警", t_local, max_sec=2.9)
                    else:
                        u = (p - 0.52) / 0.48
                        fr = sample_seq(earth_wide, 0.35 + u * 0.65)
                        fr = add_top_scrim(fr, deep=False)
                        fr = draw_hand_polyline(fr, [(760, 1140), (500, 880), (320, 770)], 1.0, color=(64, 212, 186), width=5)
                        fr = draw_hand_circle(fr, 500, 880, 95, 95, u * 1.5, color=(64, 212, 186), width=4)
                        fr = draw_cinema_headline(fr, "BLIND SPOT: 22 HOURS -> 15 MIN", "越洋盲区压缩成十五分钟防线", "深海多米诺从此在发源地被截断", reveal=1.0)
                    if p > 0.94:
                        fr = apply_neutral_dip(fr, (p - 0.94) / 0.06)

                elif bid == "b10_archive_outro":
                    if p < 0.55:
                        u = p / 0.55
                        fr = sample_seq(earth_wide, 0.90 - u * 0.45)
                        fr = add_top_scrim(fr, deep=False)
                        fr = draw_cinema_headline(fr, "SPACETIME DOMINO // FILE 004", "十米海底断层改写百年防御", "环太平洋命运紧密相连", reveal=min(1.0, u * 3.0))
                    else:
                        u = (p - 0.55) / 0.45
                        fr = paste_shadowed_card(DESK_BG, arch_noaa, target_w=620, center_xy=(W // 2, 820), angle_deg=1.4, label_text="FILE 004 // CHILE-SANRIKU 1960")
                        fr = add_top_scrim(fr, deep=False)
                        # 利落【已归档 · FILE 004】红印在 0.1..0.78 阶段砸落定格（不粘屏）
                        if u < 0.78:
                            sp = snap_drop(min(1.0, u / 0.25))
                            out_rgba = fr.convert("RGBA")
                            sd = ImageDraw.Draw(out_rgba)
                            bx0, by0, bx1, by1 = 270, 760, 810, 880
                            scale_pad = int((1.0 - sp) * 28)
                            sd.rounded_rectangle([(bx0 - scale_pad, by0 - scale_pad), (bx1 + scale_pad, by1 + scale_pad)], radius=10, fill=(28, 12, 12, 225), outline=(212, 34, 34, 248), width=5)
                            st_txt = "【已归档 · FILE 004】"
                            fst = gf(40, "bold")
                            stw = sd.textlength(st_txt, font=fst)
                            sd.text(((W - stw) * 0.5, by0 + 36), st_txt, font=fst, fill=(242, 72, 64, 252))
                            fr = out_rgba.convert("RGB")
                        fr = draw_cinema_headline(fr, "NEXT FILE // CASE 005", "下期《经纬卷宗》", "世界上最怪异的国中飞地迷宫", reveal=1.0)
                        if u > 0.72:
                            fr = apply_neutral_dip(fr, (u - 0.72) / 0.28)

                # 统一 9:16 电影暗角 + 右下角朱砂方印
                rgba = fr.convert("RGBA")
                rgba.alpha_composite(VIGNETTE_STD)
                fr_done = draw_vermilion_corner_seal(rgba.convert("RGB"))
                proc.stdin.write(fr_done.tobytes())
        finally:
            proc.stdin.close()
            rc = proc.wait()
            if rc != 0:
                raise RuntimeError(f"FFmpeg clip encode failed for {bid}, rc={rc}")

    # 拼接全片纯视频轨
    concat_txt = WORK_DIR / "concat_beats.txt"
    concat_txt.write_text("\n".join([f"file '{p.as_posix()}'" for p in clip_paths]), encoding="utf-8")
    raw_video = WORK_DIR / "option_a_raw_video_30fps.mp4"
    subprocess.run(
        [ffmpeg_exe, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", "-v", "error", str(raw_video)],
        check=True,
    )
    print(f"[VIDEO] 全片 28 微镜头合并完成 -> {raw_video}", flush=True)
    return raw_video, sfx_events


# ==============================================================================
# 4. 字幕 SRT / ASS (strict bottom: 24.5% -> MarginV=475)
# ==============================================================================
def write_subtitles(tl_beats: List[Dict[str, Any]]) -> Tuple[Path, Path]:
    srt_path = EP_DATA_DIR / "subtitles_option_a.srt"
    ass_path = WORK_DIR / "subtitles_option_a.ass"

    def fmt_srt(s: float) -> str:
        ms = int(round(s * 1000))
        hh = ms // 3600000
        mm = (ms % 3600000) // 60000
        ss = (ms % 60000) // 1000
        rem = ms % 1000
        return f"{hh:02d}:{mm:02d}:{ss:02d},{rem:03d}"

    def fmt_ass(s: float) -> str:
        cs = int(round(s * 100))
        hh = cs // 360000
        mm = (cs % 360000) // 6000
        ss = (cs % 6000) // 100
        rem = cs % 100
        return f"{hh:d}:{mm:02d}:{ss:02d}.{rem:02d}"

    srt_blocks = []
    ass_events = []
    sub_idx = 1

    for b in tl_beats:
        t0 = float(b["speech_start_sec"])
        t1 = float(b["speech_end_sec"])
        total_sp = max(0.2, t1 - t0)
        lines = [seg.strip() for seg in b["narration"].split("|") if seg.strip()]
        weights = [max(1, len(re.sub(r"[，。！？、；：“”‘’《》\s]", "", ln))) + 1.5 for ln in lines]
        wsum = sum(weights)
        cur = t0
        for li, (ln, w) in enumerate(zip(lines, weights)):
            seg_dur = total_sp * (w / wsum)
            s_a = cur
            s_b = t1 if li == len(lines) - 1 else cur + seg_dur
            cur = s_b
            clean_ln = ln.rstrip("，。；、！")
            srt_blocks.append(f"{sub_idx}\n{fmt_srt(s_a)} --> {fmt_srt(s_b)}\n{clean_ln}\n")
            ass_events.append(f"Dialogue: 0,{fmt_ass(s_a)},{fmt_ass(s_b)},Main,,0,0,0,,{clean_ln}")
            sub_idx += 1

    srt_path.write_text("\n".join(srt_blocks), encoding="utf-8")
    ass_header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,Microsoft YaHei,54,&H00F6F3EC,&H000000FF,&H00090B0E,&H96000000,-1,0,0,0,100,100,1,0,1,3.2,1.6,2,64,64,475,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass_path.write_text(ass_header + "\n".join(ass_events) + "\n", encoding="utf-8")
    print(f"[SUBS] 已写入 {sub_idx - 1} 条零断字安全字幕 -> {srt_path}", flush=True)
    return srt_path, ass_path


# ==============================================================================
# 5. 双乐章实录管弦配乐 + 拟音混音 (严格 0 白噪音 + B09 前 0.30s 纯静音)
# ==============================================================================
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
    hf = np.abs((b0 + b1 * z1 + b2 * z1 * z1) / (1.0 + a1 * z1 + a2 * z1 * z1))
    out = np.zeros_like(x)
    for ch in range(2):
        out[:, ch] = np.fft.irfft(np.fft.rfft(x[:, ch], n=nfft) * hf, n=nfft)[:n]
    return out


def level_and_loop(src_bgm: np.ndarray, need_samples: int, target_rms: float = 0.062) -> np.ndarray:
    """1.6s 平滑 RMS 电平均衡 + 4.0s 等功率交叉淡化闭环延伸。"""
    mono_b = src_bgm.mean(axis=1)
    win = int(1.6 * SR)
    pad_w = win // 2
    padded_sq = np.pad(mono_b ** 2, (pad_w, win - 1 - pad_w), mode="edge")
    env = np.sqrt(np.convolve(padded_sq, np.ones(win, dtype=np.float32) / win, mode="valid"))[: len(src_bgm)]
    g = np.clip((target_rms / (env + 0.004)) ** 0.95, 0.42, 4.40).astype(np.float32)
    k_sm = int(1.0 * SR)
    pad_g = k_sm // 2
    g = np.convolve(np.pad(g, (pad_g, k_sm - 1 - pad_g), mode="edge"), np.ones(k_sm, dtype=np.float32) / k_sm, mode="valid")[: len(src_bgm)]
    leveled = src_bgm * g[:, None]

    # 4.0s equal-power crossfade loop
    ov = min(int(4.0 * SR), len(leveled) // 4)
    core_step = len(leveled) - ov
    if core_step <= ov:
        rep = int(math.ceil(need_samples / len(leveled)))
        return np.tile(leveled, (rep, 1))[:need_samples]

    out = np.zeros((need_samples + len(leveled), 2), dtype=np.float32)
    t_ang = np.linspace(0.0, math.pi * 0.5, ov, dtype=np.float32)[:, None]
    w_in = np.sin(t_ang)
    w_out = np.cos(t_ang)
    pos = 0
    first = True
    while pos < need_samples:
        chunk = leveled.copy()
        if not first:
            chunk[:ov] *= w_in
            out[pos : pos + ov] *= w_out
        out[pos : pos + len(chunk)] += chunk
        pos += core_step
        first = False
    return out[:need_samples]


def synth_typewriter_clack(dur_sec: float = 0.24) -> np.ndarray:
    n = int(dur_sec * SR)
    t = np.linspace(0.0, dur_sec, n, dtype=np.float32)
    click = np.sin(2.0 * math.pi * 320.0 * t) * np.exp(-t * 95.0) * 0.55
    latch = (
        np.sin(2.0 * math.pi * 1480.0 * t) * np.exp(-t * 32.0) * 0.42
        + np.sin(2.0 * math.pi * 2960.0 * t) * np.exp(-t * 48.0) * 0.26
        + np.sin(2.0 * math.pi * 4440.0 * t) * np.exp(-t * 65.0) * 0.14
    )
    sig = (click + latch) * np.minimum(1.0, t / 0.003)
    return np.stack([sig, sig * 0.96], axis=1).astype(np.float32)


def synth_sub_rupture(f_hi: float = 54.0, f_lo: float = 22.0, dur_sec: float = 1.15) -> np.ndarray:
    n = int(dur_sec * SR)
    t = np.linspace(0.0, dur_sec, n, dtype=np.float32)
    freq = f_lo + (f_hi - f_lo) * np.exp(-t * 3.8)
    phase = 2.0 * math.pi * np.cumsum(freq) / SR
    env = np.minimum(1.0, t / 0.015) * np.exp(-t * 2.6)
    sig = (np.sin(phase) * 0.78 + np.sin(phase * 2.0) * 0.22) * env
    return np.stack([sig, sig], axis=1).astype(np.float32)


def build_ep04_option_a_soundtrack(
    tl_beats: List[Dict[str, Any]],
    sfx_events: List[Dict[str, Any]],
    ffmpeg_exe: str,
) -> Tuple[Path, Path]:
    total_sec = float(tl_beats[-1]["end_sec"])
    n_tot = int(math.ceil(total_sec * SR))
    bgm_track = np.zeros((n_tot, 2), dtype=np.float32)
    sfx_track = np.zeros((n_tot, 2), dtype=np.float32)

    twist_beat = next(b for b in tl_beats if b.get("is_twist"))
    twist_t = float(twist_beat["start_sec"])
    breath_dur = 0.30
    fade_out_dur = 0.25
    fade_in_dur = 0.35

    m1_end_sec = max(1.0, twist_t - breath_dur)
    m2_start_sec = twist_t
    m1_len = int(round(m1_end_sec * SR))
    m2_start_idx = int(round(m2_start_sec * SR))
    m2_len = n_tot - m2_start_idx

    # 1) 第一乐章: Black Vortex (16.0s–94.0s)
    src_m1 = decode_audio(SCORE_DIR / "bgm_black_vortex.mp3", ffmpeg_exe, start_sec=16.0, dur_sec=78.0)
    m1 = level_and_loop(src_m1, m1_len, target_rms=0.064)
    m1 = apply_peaking_eq(m1, 2700.0, 1.4, -5.5)
    # 头部 40ms 丝滑淡入，尾部 250ms 余弦淡出进入 0.30s 纯静音黑洞
    n_m1_in = min(len(m1), int(0.040 * SR))
    m1[:n_m1_in] *= (0.5 * (1.0 - np.cos(math.pi * np.linspace(0.0, 1.0, n_m1_in, dtype=np.float32))))[:, None]
    n_m1_fo = min(len(m1), int(fade_out_dur * SR))
    m1[-n_m1_fo:] *= (0.5 * (1.0 + np.cos(math.pi * np.linspace(0.0, 1.0, n_m1_fo, dtype=np.float32))))[:, None]
    bgm_track[:m1_len] = m1

    # 2) 第二乐章: Impact Prelude (64.0s–114.0s)
    src_m2 = decode_audio(SCORE_DIR / "bgm_impact_prelude.mp3", ffmpeg_exe, start_sec=64.0, dur_sec=50.0)
    m2 = level_and_loop(src_m2, m2_len, target_rms=0.068)
    m2 = apply_peaking_eq(m2, 2700.0, 1.4, -5.5)
    n_m2_fi = min(len(m2), int(fade_in_dur * SR))
    m2[:n_m2_fi] *= (0.5 * (1.0 - np.cos(math.pi * np.linspace(0.0, 1.0, n_m2_fi, dtype=np.float32))))[:, None]
    n_outro = min(len(m2), int(1.50 * SR))
    m2[-n_outro:] *= (0.5 * (1.0 + np.cos(math.pi * np.linspace(0.0, 1.0, n_outro, dtype=np.float32))))[:, None]
    bgm_track[m2_start_idx:] = m2

    pure_bgm_wav = WORK_DIR / "ep04_pure_bgm_leveled.wav"
    pcm_pure = (np.clip(bgm_track, -0.95, 0.95) * 32767.0).astype(np.int16)
    with wave.open(str(pure_bgm_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm_pure.ravel().tobytes())

    # 3) 防抽吸智能闪避 (0.54 steady, 0.86 on gaps >= 0.55s; 严禁侵入 0.30s 纯静音黑洞)
    duck = np.full(n_tot, 0.54, dtype=np.float32)
    prev_end = 0.0
    for b in tl_beats:
        sp0 = float(b["speech_start_sec"])
        sp1 = float(b["speech_end_sec"])
        if sp0 - prev_end >= 0.55:
            a0 = int(round((prev_end + 0.06) * SR))
            a1 = int(round((sp0 - 0.08) * SR))
            if a1 > a0:
                duck[a0:a1] = 0.86
        prev_end = sp1
    if total_sec - prev_end >= 0.55:
        a0 = int(round((prev_end + 0.06) * SR))
        duck[a0:] = 0.86

    k_duck = int(0.40 * SR)
    pad_d = k_duck // 2
    duck = np.convolve(np.pad(duck, (pad_d, k_duck - 1 - pad_d), mode="edge"), np.ones(k_duck, dtype=np.float32) / k_duck, mode="valid")[:n_tot]
    bgm_track *= duck[:, None]

    # 精确护栏：保证 breath_start .. m2_start 期间 100% 绝对零振幅
    b_zero_0 = int(round(m1_end_sec * SR))
    b_zero_1 = int(round(m2_start_sec * SR))
    bgm_track[b_zero_0:b_zero_1] = 0.0

    # 4) 实录拟音 + 纯谐波低频（严禁任何白噪声与撕纸声）
    sfx_lib = {
        "shutter": decode_audio(SFX_DIR / "sfx_shutter.ogg", ffmpeg_exe) * 0.42,
        "page": decode_audio(SFX_DIR / "sfx_page_turn.ogg", ffmpeg_exe) * 0.44,
        "bass_low": decode_audio(SFX_DIR / "sfx_bass_drum.ogg", ffmpeg_exe) * 0.50,
        "bass_heavy": decode_audio(SFX_DIR / "sfx_bass_drum.ogg", ffmpeg_exe) * 0.68,
        "stamp": decode_audio(SFX_DIR / "sfx_bass_drum.ogg", ffmpeg_exe) * 0.72,
        "typewriter": synth_typewriter_clack() * 0.48,
        "rupture": synth_sub_rupture(54.0, 22.0, 1.15) * 0.42,
    }
    for ev in sfx_events:
        t_ev = float(ev["t"])
        kind = ev["kind"]
        # 避开呼吸静音窗
        if (m1_end_sec - 0.15) <= t_ev <= (m2_start_sec + 0.02):
            continue
        clip = sfx_lib.get(kind)
        if clip is None:
            continue
        i0 = int(round(t_ev * SR))
        if 0 <= i0 < n_tot:
            take = min(len(clip), n_tot - i0)
            sfx_track[i0 : i0 + take] += clip[:take]

    sfx_track[b_zero_0:b_zero_1] = 0.0

    # 输出配乐直出轨 + 全片分轨（供剪映独立调音）
    bgm_only_wav = WORK_DIR / "ep04_bgm_and_sfx.wav"
    combo_bgm_sfx = np.clip(bgm_track + sfx_track, -0.95, 0.95)
    pcm_bgm = (combo_bgm_sfx * 32767.0).astype(np.int16)
    with wave.open(str(bgm_only_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm_bgm.ravel().tobytes())

    # 叠加完整人声导出母带 WAV（同样留待 FFmpeg `alimiter=limit=0.90`）
    master_mix = combo_bgm_sfx.copy()
    for b in tl_beats:
        v = decode_audio(Path(b["wav_path"]), ffmpeg_exe)
        i0 = int(round(float(b["speech_start_sec"]) * SR))
        if i0 < n_tot:
            take = min(len(v), n_tot - i0)
            master_mix[i0 : i0 + take] += v[:take]

    master_wav = WORK_DIR / "ep04_master_mix.wav"
    pcm_m = (np.clip(master_mix, -0.96, 0.96) * 32767.0).astype(np.int16)
    with wave.open(str(master_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm_m.ravel().tobytes())

    print(f"[AUDIO] 双乐章管弦配乐 + 人声混音完成 -> {master_wav}", flush=True)
    return bgm_only_wav, master_wav


# ==============================================================================
# 6. 抖音 60fps 母带封装 + 剪映草稿工程导出
# ==============================================================================
def export_douyin_master_and_draft(
    raw_video: Path,
    ass_path: Path,
    master_wav: Path,
    bgm_only_wav: Path,
    srt_path: Path,
    cover_png: Path,
    tl_beats: List[Dict[str, Any]],
    ffmpeg_exe: str,
) -> Tuple[Path, Path]:
    raw_final = WORK_DIR / "option_a_muxed_60fps.mp4"
    final_mp4 = OUTPUT_DIR / "ep04_chile_1960_option_a_douyin_ready.mp4"

    ass_rel = ass_path.relative_to(PROJECT_ROOT).as_posix()
    print("[MASTER] 正在烧录字幕、升帧至 60fps 并按抖音高画质直出 (CRF 20, maxrate 10M)...", flush=True)

    subprocess.run(
        [
            ffmpeg_exe, "-y",
            "-i", str(raw_video),
            "-i", str(master_wav),
            "-vf", f"ass={ass_rel}",
            "-af", "alimiter=limit=0.84:level=disabled",
            "-r", str(EXPORT_FPS),
            "-c:v", "libx264",
            "-preset", "medium",
            "-crf", "20",
            "-maxrate", "10M",
            "-bufsize", "20M",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            "-movflags", "+faststart",
            "-v", "error",
            str(raw_final),
        ],
        cwd=str(PROJECT_ROOT),
        check=True,
    )

    # 嵌入第一帧/attached_pic 封面（严防平台首帧抓取黑屏或地图废帧）
    subprocess.run(
        [
            ffmpeg_exe, "-y",
            "-i", str(raw_final),
            "-i", str(cover_png),
            "-map", "0:v:0",
            "-map", "0:a:0",
            "-map", "1:v:0",
            "-c:v:0", "copy",
            "-c:a:0", "copy",
            "-c:v:1", "png",
            "-disposition:v:1", "attached_pic",
            "-movflags", "+faststart",
            "-v", "error",
            str(final_mp4),
        ],
        check=True,
    )
    print(f"[MASTER] 成片导出成功 -> {final_mp4} ({final_mp4.stat().st_size / 1024 / 1024:.2f} MB)", flush=True)

    # 导出 4 轨剪映草稿（独立可调视频 / 可替换旁白 / 独立双乐章配乐拟音 / 字幕）
    draft_root = OUTPUT_DIR / "jianying_drafts"
    draft_root.mkdir(parents=True, exist_ok=True)
    draft_name = "经纬卷宗_EP04_1960智利海啸_电影版"
    try:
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

        df = draft.DraftFolder(str(draft_root))
        sc = df.create_draft(draft_name, W, H, fps=EXPORT_FPS, allow_replace=True)

        tv = sc.append_track(TrackSpec(TrackType.video, name="cinema_visual_clean"))
        vm = VideoMaterial(str(raw_video.resolve()))
        sc.add_segment(VideoSegment(vm, trange(0, vm.duration)), tv)

        tn = sc.append_track(TrackSpec(TrackType.audio, name="voiceover_replaceable"))
        for b in tl_beats:
            am = AudioMaterial(str(Path(b["wav_path"]).resolve()))
            sc.add_segment(AudioSegment(am, trange(f"{float(b['speech_start_sec']):.3f}s", am.duration), volume=1.08), tn)

        tb = sc.append_track(TrackSpec(TrackType.audio, name="two_movement_orchestral_bgm_sfx"))
        bm = AudioMaterial(str(bgm_only_wav.resolve()))
        sc.add_segment(AudioSegment(bm, trange(0, bm.duration), volume=1.0), tb)

        style_ref = TextSegment(
            "字幕参考",
            trange("0s", "1s"),
            style=TextStyle(size=9.4, bold=True, color=(0.96, 0.95, 0.92), align=1),
            border=TextBorder(color=(0.04, 0.05, 0.07), width=38.0),
            clip_settings=ClipSettings(transform_y=-0.51),
        )
        sc.import_srt(str(srt_path.resolve()), track_name="subtitles_option_a", style_reference=style_ref)
        sc.save()
        draft_json = draft_root / draft_name / "draft_content.json"
        print(f"[JIANYING] 剪映多轨草稿已保存 -> {draft_json}", flush=True)
    except Exception as e:
        print(f"[WARN] 剪映草稿生成异常（不影响 MP4 成片）: {e}", flush=True)
        draft_json = draft_root / draft_name / "draft_content.json"

    return final_mp4, draft_json


def main() -> None:
    t0 = time.time()
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    validate_narration_lines()
    ff = find_ffmpeg()

    tl_beats = synthesize_all_tts(ff)
    cover_png = build_ep04_cover()
    raw_video, sfx_events = render_all_beats_video(tl_beats, ff)
    srt_path, ass_path = write_subtitles(tl_beats)
    bgm_only_wav, master_wav = build_ep04_option_a_soundtrack(tl_beats, sfx_events, ff)
    final_mp4, draft_json = export_douyin_master_and_draft(
        raw_video, ass_path, master_wav, bgm_only_wav, srt_path, cover_png, tl_beats, ff
    )
    print(f"\n[DONE] EP 04 Option A 全部管线执行完毕，耗时 {time.time() - t0:.1f}s")
    print(f"  MP4  : {final_mp4}")
    print(f"  Cover: {cover_png}")
    print(f"  SRT  : {srt_path}")
    print(f"  Draft: {draft_json}")


if __name__ == "__main__":
    main()
