#!/usr/bin/env python3
"""
07_render_jh_sample_15s.py
《时空多米诺》V9（方案 B）Johnny Harris / Vox 复古新闻桌面拼贴 + 真实电影原声 15 秒样板大片：
  - 彻底抛弃：黑边宽银幕框、假 3D 代码方块、SaaS 监控大屏卡片、np.sin() 电子合成音！
  - 全面升级为 9:16 满屏电影触感：
    1) 真实纸张纤维与 12fps 轻微胶片呼吸颗粒（Tactile Imperfection）
    2) Shot 1 (0.0–3.1s)：暗胡桃木档案桌 + 1905 真实排版复古报纸砸落 + 乘算黄色荧光笔划重点 + 手绘红圈
    3) Shot 2 (3.1–6.2s)：撕纸转场 → 满屏 35mm 电影胶片调色 1906 蒸汽列车抛石决口 + 无框杂志级大字
    4) Shot 3 (6.2–9.6s)：去饱和羊皮纸风真实卫星地图 + 手绘红蜡笔虚线轨迹 + 拍立得白边红图钉历史旧照弹出
    5) Shot 4 (9.6–12.7s)：满屏真实高空索尔顿海航拍 + 海岸线手绘红圈描边 + 无框超大数字 1,350 km²
    6) Shot 5 (12.7–15.6s)：高盐结晶岸 + 孟买海滩废弃游艇快切 + 黄色荧光高亮悬念结句
  - 100% 真实录制音频：Kevin MacLeod 真实管弦悬疑配乐（2.7kHz -5dB EQ + 0.2s 预闪避）+ 真实翻纸/瀑布/蒸汽火车/低音大鼓实录 SFX！
"""

from __future__ import annotations

import asyncio
import math
import re
import shutil
import subprocess
import wave
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EP_ASSETS = PROJECT_ROOT / "data" / "episodes" / "ep03_salton_sea" / "assets"
REAL_AUDIO_DIR = PROJECT_ROOT / "assets" / "audio" / "v9_real"
SHOTS_3D_DIR = PROJECT_ROOT / "output" / "ep03_salton_sea_3d_shots_9x16"
WORK_DIR = PROJECT_ROOT / "data" / "episodes" / "ep03_salton_sea" / "_v9_jh_sample_15s"
OUTPUT_DIR = PROJECT_ROOT / "output"

W, H, FPS = 1080, 1920, 30
SR = 44100


def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def load_font(size: int, style: str = "bold") -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    table = {
        "bold": [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc"],
        "reg": [r"C:\Windows\Fonts\msyh.ttc"],
        "serif": [r"C:\Windows\Fonts\georgiaz.ttf", r"C:\Windows\Fonts\georgiab.ttf", r"C:\Windows\Fonts\timesbd.ttf"],
        "serif_zh": [r"C:\Windows\Fonts\simsun.ttc", r"C:\Windows\Fonts\msyhbd.ttc"],
        "typewriter": [r"C:\Windows\Fonts\courbd.ttf", r"C:\Windows\Fonts\consolab.ttf"],
    }
    for c in table.get(style, table["bold"]):
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


# =============================================================================
# 1. 15 秒 5 镜高密叙事配音（每 3 秒一换画面，显式 '|' 零断字）
# =============================================================================
SHOTS_SPEC: List[Dict[str, Any]] = [
    {
        "id": "s01_newspaper_desk",
        "text": "一九零五年二月，|加州报纸突然爆出一条离奇头条——",
        "rate": "+18%",
        "pitch": "-5Hz",
        "pre": 0.18,
        "post": 0.08,
    },
    {
        "id": "s02_breach_cinema",
        "text": "滚滚奔涌的科罗拉多河，|竟顺着一道三米宽的无闸豁口凭空消失！",
        "rate": "+19%",
        "pitch": "-4Hz",
        "pre": 0.05,
        "post": 0.08,
    },
    {
        "id": "s03_vintage_map_pinup",
        "text": "整条大河顺着一百一十四米落差改道，|下游主河床彻底断流见底。",
        "rate": "+19%",
        "pitch": "-4Hz",
        "pre": 0.05,
        "post": 0.08,
    },
    {
        "id": "s04_aerial_sea_scale",
        "text": "在最炙热的荒漠正中央，|硬生生灌出一千三百五十平方公里巨海，|比整个香港还要大！",
        "rate": "+20%",
        "pitch": "-3Hz",
        "pre": 0.05,
        "post": 0.08,
    },
    {
        "id": "s05_salt_ruins_hook",
        "text": "整整倒灌十八个月，|这场人类史上最离谱的失控究竟如何收场？",
        "rate": "+18%",
        "pitch": "-5Hz",
        "pre": 0.05,
        "post": 0.35,
    },
]


def probe_mp3(path: Path) -> float:
    from mutagen.mp3 import MP3

    return float(MP3(str(path)).info.length)


async def _tts(text: str, rate: str, pitch: str, out: Path) -> None:
    import edge_tts

    await edge_tts.Communicate(text.replace("|", ""), voice="zh-CN-YunjianNeural", rate=rate, pitch=pitch).save(str(out))


def build_voices(audio_dir: Path) -> List[Dict[str, Any]]:
    audio_dir.mkdir(parents=True, exist_ok=True)
    cur = 0.0
    out = []
    for idx, s in enumerate(SHOTS_SPEC, 1):
        mp3 = audio_dir / f"v9_{idx:02d}_{s['id']}.mp3"
        asyncio.run(_tts(s["text"], s["rate"], s["pitch"], mp3))
        sp = probe_mp3(mp3)
        dur = s["pre"] + sp + s["post"]
        item = dict(s)
        item.update(idx=idx, mp3=mp3, speech_sec=sp, duration_sec=dur, start_sec=cur, speech_start=cur + s["pre"], speech_end=cur + s["pre"] + sp, end_sec=cur + dur)
        cur += dur
        out.append(item)
        print(f"[TTS] {idx:02d} {s['id']:24s} | {item['start_sec']:5.2f}s–{item['end_sec']:5.2f}s ({dur:.2f}s)", flush=True)
    print(f"[TTS] 样板总时长: {cur:.2f}s", flush=True)
    return out


# =============================================================================
# 2. 真实物理纸张纹理、35mm 胶片颗粒、暗胡桃木桌面与 1905 复古报纸工厂
# =============================================================================
def make_grain_frames(count: int = 6) -> List[np.ndarray]:
    """预生成 6 张 35mm 模拟胶片微颗粒，以 12fps 循环叠加制造 Johnny Harris 手工质感。"""
    rng = np.random.default_rng(1905)
    grains = []
    for _ in range(count):
        # 1/2 分辨率放大模拟真实 35mm 胶片粗粒，不刺眼且极有质感
        small = rng.normal(0.0, 7.5, (H // 2, W // 2, 1)).astype(np.float32)
        g = np.repeat(np.repeat(small, 2, axis=0), 2, axis=1)
        grains.append(g)
    return grains


def apply_film_grain_and_vignette(img_rgb: Image.Image, grain: np.ndarray, vig_alpha: np.ndarray) -> Image.Image:
    arr = np.asarray(img_rgb, dtype=np.float32)
    arr = arr * (1.0 - vig_alpha) + grain
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")


def build_vignette_mask(strength: float = 0.48) -> np.ndarray:
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    r = np.sqrt(xx * xx * 0.75 + yy * yy * 0.85)
    v = np.clip((r - 0.45) / 0.85, 0.0, 1.0) ** 1.7 * strength
    return v[:, :, None]


def build_archival_desk() -> Image.Image:
    """深暗胡桃木/复古记者桌面，带柔和台灯光晕与纸纤维底纹。"""
    rng = np.random.default_rng(42)
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    lamp = np.exp(-(xx * xx * 1.1 + (yy + 0.06) ** 2 * 1.4) * 1.15)
    r = 22 + lamp * 44
    g = 18 + lamp * 35
    b = 14 + lamp * 24
    # 细腻木纹/台面肌理
    wood = np.sin(yy * 140 + rng.normal(0, 0.25, (H, 1))) * 3.5 + rng.normal(0, 3.0, (H, W))
    arr = np.stack([np.clip(r + wood, 0, 255), np.clip(g + wood * 0.85, 0, 255), np.clip(b + wood * 0.7, 0, 255)], axis=2)
    return Image.fromarray(arr.astype(np.uint8), mode="RGB")


def build_vintage_1905_newspaper() -> Tuple[Image.Image, Tuple[int, int, int, int], Tuple[int, int]]:
    """生成高写实 1905 年洛杉矶先驱报剪报（含真实老照片网点插图、复古多栏排印、折痕阴影与撕裂纸边）。"""
    nw, nh = 860, 1180
    rng = np.random.default_rng(190502)
    # 泛黄棉浆报纸底色 + 细腻纸纤维斑点
    base = np.zeros((nh, nw, 3), dtype=np.float32)
    base[:, :, 0] = 236
    base[:, :, 1] = 224
    base[:, :, 2] = 198
    noise = rng.normal(0, 6.0, (nh, nw, 1))
    # 纸面自然氧化暗边
    yy = np.linspace(-1, 1, nh, dtype=np.float32)[:, None, None]
    xx = np.linspace(-1, 1, nw, dtype=np.float32)[None, :, None]
    edge = np.clip((np.maximum(np.abs(xx), np.abs(yy)) - 0.72) / 0.28, 0, 1) * 28.0
    arr = np.clip(base + noise - edge, 0, 255).astype(np.uint8)
    paper = Image.fromarray(arr, mode="RGB").convert("RGBA")
    d = ImageDraw.Draw(paper)

    ink = (26, 22, 18, 245)
    ink_soft = (68, 58, 46, 220)

    # 报头
    f_mast = load_font(44, "serif")
    f_meta = load_font(18, "typewriter")
    f_head = load_font(54, "serif")
    f_sub = load_font(28, "bold")
    f_col = load_font(16, "serif")

    d.line([(40, 42), (nw - 40, 42)], fill=ink, width=4)
    mast = "THE LOS ANGELES HERALD"
    bm = d.textbbox((0, 0), mast, font=f_mast)
    d.text(((nw - (bm[2] - bm[0])) // 2, 54), mast, fill=ink, font=f_mast)
    d.line([(40, 114), (nw - 40, 114)], fill=ink, width=2)
    d.text((44, 122), "VOL. XXXII — NO. 138", fill=ink_soft, font=f_meta)
    date_txt = "FEBRUARY 1905"
    bd = d.textbbox((0, 0), date_txt, font=f_meta)
    d.text((nw - 44 - (bd[2] - bd[0]), 122), date_txt, fill=ink, font=f_meta)
    year_center = (nw - 44 - 36, 132)
    d.line([(40, 150), (nw - 40, 150)], fill=ink, width=3)

    # 巨型头版标题（供黄色荧光笔逐帧涂抹！）
    h1 = "COLORADO RIVER"
    h2 = "VANISHES INTO DESERT"
    b1 = d.textbbox((0, 0), h1, font=f_head)
    b2 = d.textbbox((0, 0), h2, font=f_head)
    d.text(((nw - (b1[2] - b1[0])) // 2, 174), h1, fill=ink, font=f_head)
    x2 = (nw - (b2[2] - b2[0])) // 2
    y2 = 242
    d.text((x2, y2), h2, fill=ink, font=f_head)
    hl_rect = (x2 - 14, y2 - 4, x2 + (b2[2] - b2[0]) + 14, y2 + 64)

    # 中文译注副标（方便抖音观众 0.3 秒读懂！）
    sub = "科罗拉多河全线改道 · 洪流直扑加州索尔顿深盆"
    bs = d.textbbox((0, 0), sub, font=f_sub)
    d.text(((nw - (bs[2] - bs[0])) // 2, 326), sub, fill=(138, 28, 22, 240), font=f_sub)
    d.line([(40, 372), (nw - 40, 372)], fill=ink_soft, width=2)

    # 嵌入真实 1903 历史黑白老照片（模拟报纸铜版网点）
    old_photo = Image.open(EP_ASSETS / "08_canal_break_1903.jpg").convert("L")
    bx, by = int(old_photo.width * 0.06), int(old_photo.height * 0.06)
    old_photo = old_photo.crop((bx, by, old_photo.width - bx, old_photo.height - by))
    old_photo = ImageEnhance.Contrast(old_photo).enhance(1.35).resize((760, 440), Image.Resampling.LANCZOS)
    # 泛黄黑白印油着色
    op_arr = np.asarray(old_photo, dtype=np.float32)
    op_rgb = np.stack([np.clip(op_arr * 0.94 + 14, 0, 255), np.clip(op_arr * 0.88 + 10, 0, 255), np.clip(op_arr * 0.76 + 6, 0, 255)], axis=2).astype(np.uint8)
    paper.paste(Image.fromarray(op_rgb, mode="RGB").convert("RGBA"), (50, 392))
    d.rectangle([50, 392, 810, 832], outline=ink, width=2)
    d.text((52, 842), "FIG 1. UNGATED TEMPORARY CUT SOUTH OF ALAMO HEADGATE — IMPERIAL VALLEY.", fill=ink_soft, font=f_meta)

    # 底部三栏真实感英文排印正文
    cols = [
        ["IMPERIAL VALLEY —", "Torrential spring floods", "have torn wide open the", "temporary cut dug without", "headgates along the river", "bank. Entire channel now", "pours northwest into the", "ancient dry Salton Sink."],
        ["ENGINEERS ALARMED", "The basin lies 275 feet", "below sea level, creating", "a relentless hydraulic", "drop. Railway crews from", "Southern Pacific report", "tracks already threatened", "by rising desert waters."],
        ["NO EXIT TO SEA", "Geologists warn that with", "no natural outlet, water", "pouring into the trough", "could forge an inland sea", "larger than any lake in", "California history within", "the coming months."],
    ]
    for ci, lines in enumerate(cols):
        cx = 50 + ci * 260
        if ci > 0:
            d.line([(cx - 14, 882), (cx - 14, 1110)], fill=(120, 108, 92, 160), width=1)
        for li, ln in enumerate(lines):
            d.text((cx, 884 + li * 26), ln, fill=ink if li == 0 else ink_soft, font=f_col)

    # 中心淡淡折痕阴影
    crease = Image.new("RGBA", (nw, nh), (0, 0, 0, 0))
    cd = ImageDraw.Draw(crease)
    for dy in range(-12, 13):
        a = int(28 * (1 - abs(dy) / 13.0))
        cd.line([(0, nh // 2 + dy), (nw, nh // 2 + dy)], fill=(45, 35, 22, a))
    paper = Image.alpha_composite(paper, crease)

    # 底部轻微手工撕裂边缘（Alpha 蒙版）
    mask = Image.new("L", (nw, nh), 255)
    md = ImageDraw.Draw(mask)
    tear_pts = [(0, nh)]
    for x in range(0, nw + 16, 16):
        y_off = int(14 + 10 * math.sin(x * 0.045) + 6 * math.cos(x * 0.13))
        tear_pts.append((x, nh - y_off))
    tear_pts.append((nw, nh))
    md.polygon(tear_pts, fill=0)
    paper.putalpha(mask)
    return paper, hl_rect, year_center


def make_polaroid_cutout(photo_path: Path, caption: str) -> Image.Image:
    """制作 Johnny Harris 标志性白边剪纸/拍立得历史照片 + 顶部红色地图图钉。"""
    im = Image.open(photo_path).convert("RGB")
    im = ImageEnhance.Contrast(im).enhance(1.22)
    pw, ph = 490, 350
    im = im.resize((pw, ph), Image.Resampling.LANCZOS)
    # 复古暖棕调色
    arr = np.asarray(im, dtype=np.float32)
    g = arr.mean(axis=2, keepdims=True)
    tinted = np.concatenate([np.clip(g * 1.06 + 12, 0, 255), np.clip(g * 0.96 + 6, 0, 255), np.clip(g * 0.80, 0, 255)], axis=2).astype(np.uint8)
    im = Image.fromarray(tinted, mode="RGB")

    cw, ch = pw + 44, ph + 112
    card = Image.new("RGBA", (cw, ch), (242, 236, 220, 255))
    card.paste(im.convert("RGBA"), (22, 22))
    d = ImageDraw.Draw(card)
    d.rectangle([22, 22, 22 + pw, 22 + ph], outline=(60, 50, 40, 140), width=2)
    f_cap = load_font(24, "bold")
    bc = d.textbbox((0, 0), caption, font=f_cap)
    d.text(((cw - (bc[2] - bc[0])) // 2, ph + 44), caption, fill=(32, 26, 20, 245), font=f_cap)
    # 顶部小红图钉
    px, py = cw // 2, 18
    d.ellipse([px - 12, py - 10, px + 16, py + 18], fill=(0, 0, 0, 95))
    d.ellipse([px - 14, py - 14, px + 14, py + 14], fill=(205, 32, 28, 255), outline=(255, 210, 200, 220), width=2)
    d.ellipse([px - 6, py - 8, px + 2, py], fill=(255, 190, 180, 200))
    return card


def paste_with_drop_shadow(canvas: Image.Image, fg: Image.Image, center: Tuple[int, int], angle: float, scale: float = 1.0, shadow_offset: Tuple[int, int] = (22, 28)) -> None:
    if scale != 1.0:
        fg = fg.resize((max(4, int(fg.width * scale)), max(4, int(fg.height * scale))), Image.Resampling.BICUBIC)
    rot = fg.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    # 物理投影层
    alpha = rot.split()[3]
    shad = Image.new("RGBA", rot.size, (0, 0, 0, 0))
    shad.paste((0, 0, 0, 155), (0, 0), alpha)
    shad = shad.filter(ImageFilter.GaussianBlur(18))
    x = center[0] - rot.width // 2
    y = center[1] - rot.height // 2
    canvas.alpha_composite(shad, (x + shadow_offset[0], y + shadow_offset[1]))
    canvas.alpha_composite(rot, (x, y))


def draw_editorial_text(canvas: Image.Image, text: str, y: int, size: int, fill=(252, 248, 238, 255), accent_underline: bool = False, x_center: int = W // 2, alpha: float = 1.0) -> None:
    """无框杂志级电影大字（彻底告别网页圆角框！）。"""
    if alpha <= 0.02:
        return
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = load_font(size, "bold")
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x = x_center - tw // 2
    a_s = int(205 * alpha)
    a_f = int(fill[3] * alpha)
    for dx, dy in [(-2, -2), (2, -2), (-2, 2), (2, 2), (0, 6), (4, 8)]:
        d.text((x + dx, y + dy), text, fill=(0, 0, 0, a_s), font=f)
    d.text((x, y), text, fill=(fill[0], fill[1], fill[2], a_f), font=f)
    if accent_underline:
        # 手绘感黄色荧光笔底划线
        uy = y + th + 14
        d.rounded_rectangle([x - 8, uy, x + tw + 8, uy + 10], radius=4, fill=(244, 196, 48, int(235 * alpha)))
    canvas.alpha_composite(ov)


def prep_editorial_bg(path: Path, warm_film: bool = True, parchment_map: bool = False) -> Image.Image:
    im = Image.open(path).convert("RGB")
    if parchment_map:
        # Vox / Johnny Harris 去饱和温暖羊皮纸测绘地图调色！
        im = ImageEnhance.Color(im).enhance(0.42)
        im = ImageEnhance.Contrast(im).enhance(1.24)
        arr = np.asarray(im, dtype=np.float32)
        arr[:, :, 0] = np.clip(arr[:, :, 0] * 1.06 + 14, 0, 255)
        arr[:, :, 1] = np.clip(arr[:, :, 1] * 1.01 + 8, 0, 255)
        arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.86, 0, 255)
        return Image.fromarray(arr.astype(np.uint8), mode="RGB")
    if warm_film:
        im = ImageEnhance.Contrast(im).enhance(1.18)
        im = ImageEnhance.Color(im).enhance(1.08)
        im = ImageEnhance.Brightness(im).enhance(0.92)
    return im


def affine_fullbleed(im: Image.Image, focus: Tuple[float, float], zoom: float, pan_px: Tuple[float, float] = (0.0, 0.0)) -> Image.Image:
    iw, ih = im.size
    base = max(W / iw, H / ih) * zoom
    vis_w, vis_h = W / base, H / base
    cx = max(vis_w * 0.5, min(iw - vis_w * 0.5, iw * focus[0] + pan_px[0]))
    cy = max(vis_h * 0.5, min(ih - vis_h * 0.5, ih * focus[1] + pan_px[1]))
    tx, ty = cx - vis_w * 0.5, cy - vis_h * 0.5
    return im.transform((W, H), Image.Transform.AFFINE, (vis_w / W, 0.0, tx, 0.0, vis_h / H, ty), resample=Image.Resampling.BICUBIC)


def draw_hand_circle(draw: ImageDraw.ImageDraw, cx: int, cy: int, rx: int, ry: int, p01: float, color=(208, 34, 28, 235), width: int = 7) -> None:
    """手绘红蜡笔顺时针画圈（带轻微有机笔触抖动）。"""
    steps = max(2, int(48 * min(1.0, p01)))
    pts = []
    for i in range(steps + 1):
        ang = -math.pi * 0.5 + (i / 48.0) * math.pi * 2.08
        wob = 1.0 + 0.045 * math.sin(ang * 3.0 + 0.5)
        pts.append((cx + math.cos(ang) * rx * wob, cy + math.sin(ang) * ry * wob))
    if len(pts) >= 2:
        draw.line(pts, fill=color, width=width, joint="curve")


def draw_hand_dashed_route(draw: ImageDraw.ImageDraw, pts: List[Tuple[int, int]], p01: float, color=(215, 36, 30, 245), width: int = 9) -> None:
    """在复古地图上画出 Johnny Harris 标志性手绘红蜡笔虚线轨迹 + 终点箭头。"""
    if p01 <= 0.01 or len(pts) < 2:
        return
    # 插值细分
    dense = []
    segs = len(pts) - 1
    for i in range(segs):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        for k in range(24):
            u = k / 24.0
            wob_x = math.sin((i * 24 + k) * 0.7) * 3.0
            wob_y = math.cos((i * 24 + k) * 0.6) * 3.0
            dense.append((x0 + (x1 - x0) * u + wob_x, y0 + (y1 - y0) * u + wob_y))
    dense.append(pts[-1])
    end_idx = max(2, int(len(dense) * min(1.0, p01)))
    # 每 4 点画 2 点形成有机虚线
    for i in range(0, end_idx - 2, 5):
        j = min(end_idx - 1, i + 3)
        draw.line(dense[i : j + 1], fill=color, width=width)
    # 终点实心红圆环
    ex, ey = dense[end_idx - 1]
    draw.ellipse([ex - 14, ey - 14, ex + 14, ey + 14], fill=(215, 36, 30, 255), outline=(252, 244, 224, 240), width=4)


# =============================================================================
# 3. 逐帧渲染 5 镜 15 秒 Johnny Harris 样板大片
# =============================================================================
def extract_clean_satellite_map(ffmpeg_exe: str) -> Path:
    """从现有高清 MapLibre 3D 镜头中提取一帧干净的南加州卫星地形图并裁除旧 HUD。"""
    out = WORK_DIR / "clean_sat_map.png"
    src = SHOTS_3D_DIR / "shot_01_elevation_trap.mp4"
    tmp = WORK_DIR / "raw_sat.png"
    subprocess.run([ffmpeg_exe, "-y", "-ss", "0.10", "-i", str(src), "-frames:v", "1", str(tmp)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    im = Image.open(tmp).convert("RGB")
    # 裁掉顶部旧 HUD (0..380) 与底部微小归属栏，保留高锐度南加州荒漠+索尔顿盆地+科罗拉多河全貌
    cropped = im.crop((0, 390, 1080, 1840))
    cropped.save(out)
    return out


def render_15s_visuals(beats: List[Dict[str, Any]], ffmpeg_exe: str) -> Path:
    frames_dir = WORK_DIR / "frames"
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    grains = make_grain_frames(6)
    vig = build_vignette_mask(0.46)
    desk_bg = build_archival_desk()
    newspaper_base, hl_rect, yr_pos = build_vintage_1905_newspaper()
    polaroid_dry = make_polaroid_cutout(EP_ASSETS / "02_intake_1905.jpg", "1905 · 下游主河床彻底断流")
    sat_path = extract_clean_satellite_map(ffmpeg_exe)

    im_breach = prep_editorial_bg(EP_ASSETS / "cover_art_raw.jpg", warm_film=True)
    im_sat_map = prep_editorial_bg(sat_path, parchment_map=True)
    im_aerial = prep_editorial_bg(EP_ASSETS / "03_aerial_south.jpg", warm_film=True)
    im_salt = prep_editorial_bg(EP_ASSETS / "04_salty_beach.jpg", warm_film=True)
    im_ruins = prep_editorial_bg(EP_ASSETS / "10_marina_boat.jpg", warm_film=True)

    total_sec = beats[-1]["end_sec"]
    total_frames = int(round(total_sec * FPS))
    print(f"[VISUAL-JH] 开始渲染 {total_frames} 帧 9:16 满屏复古拼贴样板大片...", flush=True)

    # 预计算各镜起止帧
    for fi in range(total_frames):
        t_sec = fi / float(FPS)
        # 12fps 胶片颗粒与手工定格节拍（每 2 帧刷新一次微质感！）
        grain = grains[(fi // 2) % len(grains)]
        # 找到当前镜头
        cur_b = beats[-1]
        for b in beats:
            if b["start_sec"] <= t_sec < b["end_sec"]:
                cur_b = b
                break
        u = max(0.0, min(1.0, (t_sec - cur_b["start_sec"]) / max(0.01, cur_b["duration_sec"])))
        # 15fps 手工定格微节拍（用于剪纸/荧光笔/手绘线，赋予 Johnny Harris 物理胶片灵魂！）
        u_step = math.floor(u * 36.0) / 36.0

        sid = cur_b["id"]
        if sid == "s01_newspaper_desk":
            canvas = desk_bg.copy().convert("RGBA")
            # 0.0–0.22：报纸从右下角猛然拍落桌面（物理弹性微回弹）
            drop_p = min(1.0, u / 0.22)
            ease = 1.0 - (1.0 - drop_p) ** 3
            scale = 1.18 - 0.16 * ease + u * 0.045
            ang = -9.5 + 6.3 * ease
            cy = int(1090 + (1.0 - ease) * 320)

            # 在报纸副本上叠加黄色荧光笔划重点（Multiply 混合保持黑字清晰！）+ 红蜡笔圈 1905
            np_copy = newspaper_base.copy()
            hl_p = max(0.0, min(1.0, (u_step - 0.24) / 0.38))
            if hl_p > 0.01:
                x0, y0, x1, y1 = hl_rect
                cur_x1 = int(x0 + (x1 - x0) * hl_p)
                # 亮黄荧光笔层（通过 RGB multiply 染黄纸底，绝不糊掉黑色铅字！）
                rgb_base = np_copy.convert("RGB")
                hl_layer = Image.new("RGB", rgb_base.size, (255, 255, 255))
                hd = ImageDraw.Draw(hl_layer)
                hd.rounded_rectangle([x0, y0, max(x0 + 4, cur_x1), y1], radius=8, fill=(255, 224, 72))
                multiplied = ImageChops.multiply(rgb_base, hl_layer)
                multiplied.putalpha(np_copy.split()[3])
                np_copy = multiplied

            circ_p = max(0.0, min(1.0, (u_step - 0.42) / 0.30))
            if circ_p > 0.01:
                nd = ImageDraw.Draw(np_copy)
                draw_hand_circle(nd, yr_pos[0], yr_pos[1], 66, 26, circ_p, color=(205, 28, 24, 240), width=6)

            paste_with_drop_shadow(canvas, np_copy, (W // 2, cy), ang, scale=scale)
            draw_editorial_text(canvas, "1905 年 2 月 · 加州头条", 270, 56, fill=(245, 208, 86, 255), alpha=min(1.0, u / 0.20))
            draw_editorial_text(canvas, "一条大河凭空消失", 352, 86, fill=(255, 252, 242, 255), accent_underline=True, alpha=min(1.0, max(0.0, (u - 0.14) / 0.18)))

        elif sid == "s02_breach_cinema":
            # 满屏 35mm 电影胶片感 1906 蒸汽火车抛石决口 + 手持微晃推进
            z = 1.03 + 0.10 * u
            j_x = math.sin(fi * 0.45) * 4.0
            j_y = math.cos(fi * 0.38) * 3.0
            canvas = affine_fullbleed(im_breach, (0.50, 0.54), z, (j_x, j_y)).convert("RGBA")
            # 顶部柔和胶片压暗（仅保证无框白字锐度，绝非黑框）
            top_g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            td = ImageDraw.Draw(top_g)
            for y in range(560):
                td.line([(0, y), (W, y)], fill=(10, 8, 6, int(170 * (1 - y / 560.0) ** 1.4)))
            canvas.alpha_composite(top_g)
            draw_editorial_text(canvas, "罪魁祸首", 285, 52, fill=(245, 208, 86, 255), alpha=min(1.0, u / 0.16))
            draw_editorial_text(canvas, "一道 3 米宽的无闸豁口", 360, 78, fill=(255, 252, 242, 255), accent_underline=True, alpha=min(1.0, max(0.0, (u - 0.10) / 0.18)))

        elif sid == "s03_vintage_map_pinup":
            # Johnny Harris 去饱和羊皮纸风真实卫星地图 + 手绘红蜡笔虚线 + 拍立得白边红图钉弹出！
            z = 1.04 + 0.08 * u
            canvas = affine_fullbleed(im_sat_map, (0.50, 0.48), z).convert("RGBA")
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            # 手绘红蜡笔虚线：东南科罗拉多河(+30m) → 西北索尔顿深盆(-84m)
            route = [(810, 1210), (690, 1080), (575, 930), (495, 760)]
            draw_hand_dashed_route(d, route, min(1.0, u_step / 0.52), color=(212, 34, 28, 245), width=10)
            # 起点终点极简手盖印章字（零圆角大屏框！）
            f_lbl = load_font(34, "bold")
            if u > 0.06:
                d.text((640, 1230), "科罗拉多河 +30m", fill=(255, 248, 232, 255), font=f_lbl, stroke_width=4, stroke_fill=(20, 16, 12, 240))
            if u > 0.40:
                d.text((220, 680), "索尔顿盆地 -84m", fill=(255, 224, 102, 255), font=f_lbl, stroke_width=4, stroke_fill=(20, 16, 12, 240))
                draw_hand_circle(d, 495, 760, 115, 82, min(1.0, (u_step - 0.40) / 0.25), color=(212, 34, 28, 240), width=7)
            canvas.alpha_composite(ov)

            # 0.32 起弹出拍立得白边历史旧照（1905 干涸河床）带红图钉与物理投影！
            if u > 0.30:
                pop = min(1.0, (u - 0.30) / 0.16)
                bounce = 1.0 + 0.08 * math.sin(pop * math.pi)
                sc = (0.72 + 0.28 * pop) * bounce
                paste_with_drop_shadow(canvas, polaroid_dry, (710, 1070), angle=4.8, scale=sc)

            draw_editorial_text(canvas, "114 米致命海拔落差", 285, 76, fill=(255, 250, 238, 255), accent_underline=True, alpha=min(1.0, u / 0.18))

        elif sid == "s04_aerial_sea_scale":
            # 满屏高空真实索尔顿海航拍 + 手绘红圈勾勒真实湖岸 + 超大无框滚动数字 1,350 km²
            z = 1.03 + 0.10 * u
            canvas = affine_fullbleed(im_aerial, (0.45, 0.42), z).convert("RGBA")
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            d = ImageDraw.Draw(ov)
            for y in range(620):
                d.line([(0, y), (W, y)], fill=(12, 10, 8, int(155 * (1 - y / 620.0) ** 1.35)))
            # 在真实航拍索尔顿海主体周围手绘红蜡笔圈出巨海轮廓
            draw_hand_circle(d, 430, 830, 270, 145, min(1.0, u_step / 0.48), color=(224, 42, 34, 240), width=8)
            canvas.alpha_composite(ov)

            num = int(round(1350 * min(1.0, (u / 0.55) ** 0.75)))
            draw_editorial_text(canvas, f"{num:,} 平方公里", 290, 104, fill=(255, 214, 74, 255), alpha=min(1.0, u / 0.15))
            draw_editorial_text(canvas, "比整个香港还要大", 425, 74, fill=(255, 252, 244, 255), accent_underline=True, alpha=min(1.0, max(0.0, (u - 0.32) / 0.18)))

        else:  # s05_salt_ruins_hook: 高盐岸 + 废弃游艇 1.5s 快切 + 荧光高亮悬念结句
            if u < 0.48:
                lu = u / 0.48
                canvas = affine_fullbleed(im_salt, (0.50, 0.54), 1.04 + 0.08 * lu).convert("RGBA")
            else:
                lu = (u - 0.48) / 0.52
                canvas = affine_fullbleed(im_ruins, (0.48, 0.52), 1.04 + 0.09 * lu).convert("RGBA")
            top_g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            td = ImageDraw.Draw(top_g)
            for y in range(600):
                td.line([(0, y), (W, y)], fill=(12, 10, 8, int(175 * (1 - y / 600.0) ** 1.35)))
            canvas.alpha_composite(top_g)
            draw_editorial_text(canvas, "失控倒灌 18 个月", 295, 84, fill=(255, 214, 74, 255), alpha=min(1.0, u / 0.16))
            draw_editorial_text(canvas, "这场灾难究竟如何收场？", 408, 66, fill=(255, 252, 244, 255), accent_underline=True, alpha=min(1.0, max(0.0, (u - 0.25) / 0.18)))

        # 叠加模拟 35mm 胶片颗粒与柔和暗角
        out_img = apply_film_grain_and_vignette(canvas.convert("RGB"), grain, vig)
        out_img.save(frames_dir / f"f_{fi + 1:05d}.jpg", quality=93)

    vid_nosound = WORK_DIR / "jh_15s_nosound.mp4"
    subprocess.run(
        [ffmpeg_exe, "-y", "-framerate", str(FPS), "-i", str(frames_dir / "f_%05d.jpg"), "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", str(vid_nosound)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    shutil.rmtree(frames_dir, ignore_errors=True)
    return vid_nosound


# =============================================================================
# 4. 100% 真实录制电影原声 BGM + 真实物理 SFX 混音（彻底告别 np.sin()！）
# =============================================================================
def decode_audio_to_stereo_f32(path: Path, ffmpeg_exe: str, start_sec: float = 0.0, dur_sec: float | None = None) -> np.ndarray:
    cmd = [ffmpeg_exe, "-y"]
    if start_sec > 0:
        cmd.extend(["-ss", f"{start_sec:.3f}"])
    cmd.extend(["-i", str(path)])
    if dur_sec is not None:
        cmd.extend(["-t", f"{dur_sec:.3f}"])
    cmd.extend(["-ac", "2", "-ar", str(SR), "-f", "s16le", "-"])
    proc = subprocess.run(cmd, capture_output=True, check=True)
    data = np.frombuffer(proc.stdout, dtype=np.int16).astype(np.float32) / 32767.0
    return data.reshape(-1, 2)


def apply_peaking_eq(x: np.ndarray, f0: float = 2700.0, q: float = 1.4, gain_db: float = -5.5) -> np.ndarray:
    a = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * f0 / SR
    alpha = math.sin(w0) / (2.0 * q)
    cos_w0 = math.cos(w0)
    b0, b1, b2 = 1.0 + alpha * a, -2.0 * cos_w0, 1.0 - alpha * a
    a0, a1, a2 = 1.0 + alpha / a, -2.0 * cos_w0, 1.0 - alpha / a
    b0, b1, b2, a1, a2 = b0 / a0, b1 / a0, b2 / a0, a1 / a0, a2 / a0
    n = len(x)
    nfft = 1 << (n - 1).bit_length()
    freqs = np.fft.rfftfreq(nfft, d=1.0 / SR)
    z1 = np.exp(-1j * 2.0 * math.pi * freqs / SR)
    H_f = np.abs((b0 + b1 * z1 + b2 * z1 * z1) / (1.0 + a1 * z1 + a2 * z1 * z1))
    out = np.zeros_like(x)
    for ch in range(2):
        out[:, ch] = np.fft.irfft(np.fft.rfft(x[:, ch], n=nfft) * H_f, n=nfft)[:n]
    return out


def mix_real_soundtrack(beats: List[Dict[str, Any]], ffmpeg_exe: str, out_wav: Path) -> Path:
    total_sec = beats[-1]["end_sec"]
    n = int(math.ceil(total_sec * SR))
    mix = np.zeros((n, 2), dtype=np.float32)

    # 1) 真实录制的 Kevin MacLeod 电影暗黑管弦悬疑配乐（Ghost Dance，取最富张力的 12s 起段）
    bgm = decode_audio_to_stereo_f32(REAL_AUDIO_DIR / "bgm_ghost_dance.mp3", ffmpeg_exe, start_sec=10.0, dur_sec=total_sec + 1.0)
    bgm = bgm[:n]
    if len(bgm) < n:
        bgm = np.pad(bgm, ((0, n - len(bgm)), (0, 0)))
    # 2.7kHz 人声清晰度凹陷 -5.5dB
    bgm = apply_peaking_eq(bgm, f0=2700.0, q=1.4, gain_db=-5.5) * 0.42
    mix += bgm

    def place_sfx(fname: str, at_sec: float, gain: float, s_start: float = 0.0, s_dur: float = 2.0, fade_in: float = 0.03, fade_out: float = 0.18) -> None:
        p = REAL_AUDIO_DIR / fname
        if not p.exists():
            return
        clip = decode_audio_to_stereo_f32(p, ffmpeg_exe, start_sec=s_start, dur_sec=s_dur)
        # 归一化峰值让响度可控
        pk = float(np.max(np.abs(clip)))
        if pk > 1e-4:
            clip = clip / pk
        fi = min(len(clip) // 3, int(fade_in * SR))
        fo = min(len(clip) // 2, int(fade_out * SR))
        if fi > 1:
            clip[:fi] *= np.linspace(0.0, 1.0, fi)[:, None]
        if fo > 1:
            clip[-fo:] *= np.linspace(1.0, 0.0, fo)[:, None]
        i0 = int(at_sec * SR)
        i1 = min(n, i0 + len(clip))
        if i1 > i0 >= 0:
            mix[i0:i1] += clip[: i1 - i0] * gain

    # 2) 全部采用真实物理录制 SFX 卡点！
    # Shot 1 报纸砸桌 + 真实大鼓闷响 + 真实翻纸声
    place_sfx("sfx_page_turn.ogg", 0.08, gain=0.45, s_start=0.2, s_dur=1.4, fade_in=0.01, fade_out=0.2)
    place_sfx("sfx_bass_drum.ogg", 0.12, gain=0.48, s_start=0.0, s_dur=1.6, fade_in=0.005, fade_out=0.4)
    # Shot 2 切入 1906 洪水决口与蒸汽列车：真实瀑布轰鸣 + 真实蒸汽机车呼啸！
    place_sfx("sfx_waterfall.ogg", beats[1]["start_sec"], gain=0.18, s_start=2.0, s_dur=beats[1]["duration_sec"] + 0.3, fade_in=0.25, fade_out=0.45)
    place_sfx("sfx_steam_train.ogg", beats[1]["start_sec"] + 0.15, gain=0.20, s_start=3.0, s_dur=2.6, fade_in=0.2, fade_out=0.5)
    # Shot 3 切入羊皮纸地图 + 拍立得旧照弹出：真实翻纸声
    place_sfx("sfx_page_turn.ogg", beats[2]["start_sec"], gain=0.42, s_start=0.3, s_dur=1.1, fade_in=0.01, fade_out=0.2)
    place_sfx("sfx_page_turn.ogg", beats[2]["start_sec"] + 1.05, gain=0.36, s_start=1.2, s_dur=0.9, fade_in=0.01, fade_out=0.2)
    # Shot 4 1,350 平方公里高空航拍震撼揭晓：真实交响低音大鼓重击
    place_sfx("sfx_bass_drum.ogg", beats[3]["start_sec"], gain=0.52, s_start=0.0, s_dur=1.8, fade_in=0.005, fade_out=0.5)
    # Shot 5 盐碱与废墟快切：翻纸切镜
    place_sfx("sfx_page_turn.ogg", beats[4]["start_sec"], gain=0.38, s_start=0.4, s_dur=1.0, fade_in=0.01, fade_out=0.2)

    # 3) 人声开口前 0.20s 平滑预闪避 + 结尾自然淡出
    duck = np.full(n, 0.95, dtype=np.float32)
    for b in beats:
        s0 = max(0, int((b["speech_start"] - 0.20) * SR))
        s1 = min(n, int((b["speech_end"] + 0.05) * SR))
        duck[s0:s1] = 0.56
    k = np.ones(int(0.14 * SR), dtype=np.float32) / int(0.14 * SR)
    duck_s = np.convolve(duck, k, mode="same")
    tail = int(0.9 * SR)
    if tail < n:
        duck_s[-tail:] *= np.linspace(1.0, 0.0, tail)
    mix *= duck_s[:, None]

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(mix, -0.95, 0.95) * 32767.0).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.ravel().tobytes())
    print(f"[AUDIO-REAL] 真实管弦配乐 + 物理实录 SFX 混音完成: {out_wav}", flush=True)
    return out_wav


# =============================================================================
# 5. 安全区零断字字幕 & 最终封装
# =============================================================================
def fmt_ass(sec: float) -> str:
    cs = max(0, int(round(sec * 100)))
    return f"{cs // 360_000}:{(cs % 360_000) // 6000:02d}:{(cs % 6000) // 100:02d}.{cs % 100:02d}"


def build_ass(beats: List[Dict[str, Any]], ass_path: Path) -> None:
    events = []
    for b in beats:
        segs = [re.sub(r"[。！？!?，,：:；;——……、]+$", "", s.strip()).strip() for s in b["text"].split("|") if s.strip()]
        tot = sum(len(x) for x in segs) or 1
        cur, span = b["speech_start"], b["speech_sec"]
        for i, ln in enumerate(segs):
            end_t = b["speech_end"] if i == len(segs) - 1 else min(b["speech_end"], cur + span * (len(ln) / tot))
            events.append(f"Dialogue: 0,{fmt_ass(cur)},{fmt_ass(end_t)},JHSub,,0,0,0,,{ln}")
            cur = end_t
    # 满屏 9:16 黄金视觉安全区（MarginV=470 避开抖音底部 23% 文案栏，无框锐利白字黑描边）
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: JHSub,Microsoft YaHei,46,&H00F8F6F0,&H000000FF,&H00100D0A,&H900A0806,1,0,0,0,100,100,1.5,0,1,3.8,2.0,2,72,72,470,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")


def main() -> None:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    ff = find_ffmpeg()

    beats = build_voices(WORK_DIR / "audio")
    vid_nosound = render_15s_visuals(beats, ff)
    bgm_wav = mix_real_soundtrack(beats, ff, WORK_DIR / "real_score_sfx.wav")
    ass_path = WORK_DIR / "subtitles_15s.ass"
    build_ass(beats, ass_path)

    out_mp4 = OUTPUT_DIR / "ep03_v9_johnny_harris_15s_sample.mp4"
    raw_mp4 = WORK_DIR / "sample_raw.mp4"
    a_in = ["-i", str(vid_nosound), "-i", str(bgm_wav)]
    a_flt = ["[1:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=1.0[score]"]
    labels = ["[score]"]
    for i, b in enumerate(beats):
        a_in.extend(["-i", str(b["mp3"])])
        d_ms = int(round(b["speech_start"] * 1000))
        a_flt.append(f"[{i+2}:a]aformat=sample_rates=44100:channel_layouts=stereo,adelay={d_ms}|{d_ms},volume=1.22[v{i}]")
        labels.append(f"[v{i}]")
    a_flt.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=longest:dropout_transition=0:normalize=0,alimiter=limit=0.95[afinal]")
    ass_esc = ass_path.resolve().as_posix().replace(":", r"\:").replace("'", r"\'")
    fc = f"[0:v]ass='{ass_esc}'[vfinal];" + ";".join(a_flt)

    proc = subprocess.run(
        [
            ff, "-y", *a_in, "-filter_complex", fc,
            "-map", "[vfinal]", "-map", "[afinal]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(raw_mp4),
        ],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        print(proc.stderr[-1500:])
        raise SystemExit(f"FFmpeg 封装失败: {proc.returncode}")

    cover = OUTPUT_DIR / "ep03_salton_sea_v8_cover_9x16.png"
    if cover.exists():
        subprocess.run(
            [ff, "-y", "-i", str(raw_mp4), "-i", str(cover), "-map", "0:v:0", "-map", "0:a:0", "-map", "1:v:0", "-c:v:0", "copy", "-c:a:0", "copy", "-c:v:1", "png", "-disposition:v:1", "attached_pic", "-movflags", "+faststart", str(out_mp4)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    else:
        shutil.copy2(raw_mp4, out_mp4)

    print(f"[DONE] 15 秒 Johnny Harris V9 样板大片已生成: {out_mp4} ({out_mp4.stat().st_size / 1024 / 1024:.1f} MB)", flush=True)


if __name__ == "__main__":
    main()
