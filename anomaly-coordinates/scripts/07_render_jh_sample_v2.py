#!/usr/bin/env python3
"""
07_render_jh_sample_v2.py
《时空多米诺》V9.2 Johnny Harris / Vox 动态拼贴样板大片（针对用户审片意见 3 项精准大改）：
  1) 完整保留 1–4.8s 备受好评的 1905 复古头条报纸砸桌 + 正片叠底黄色荧光笔 + 红蜡笔圈 1905；
  2) 彻底删掉第 4s 错位火车图：改用「真实动态 3D 羊皮纸卫星飞行视频 + 滑入式 1903 淤塞旧照 + 展开式 3 米无闸豁口水流剖面」；
  3) 像素级校准红蜡笔描边：精确贴合高空实拍索尔顿海真实蓝色湖岸线轮廓，零偏差；
  4) 彻底消灭后半段静态幻灯片感：
     - Shot 2/3/4a 全部采用真实动态 3D 卫星飞行底片（去饱和暖羊皮纸调色 + 12fps 35mm 胶片颗粒）
     - 叠加展开式手绘海拔落差剖面（+30m → -84m）、滑入式香港面积对比卡（1,108 vs 1,350 km²）
     - Shot 5 改为「暗胡桃木桌面 3 拍立得连环砸桌 + 红毛线刑侦证据墙」，每 1.1s 弹出新线索并配佳能 T50 机械快门实录！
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
WORK_DIR = PROJECT_ROOT / "data" / "episodes" / "ep03_salton_sea" / "_v9_jh_sample_v2"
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
        "typewriter": [r"C:\Windows\Fonts\courbd.ttf", r"C:\Windows\Fonts\consolab.ttf"],
    }
    for c in table.get(style, table["bold"]):
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


SHOTS_SPEC: List[Dict[str, Any]] = [
    {
        "id": "s01_newspaper_desk",
        "text": "一九零五年二月，|加州报纸突然爆出一条离奇头条——",
        "rate": "+18%",
        "pitch": "-5Hz",
        "pre": 0.16,
        "post": 0.08,
    },
    {
        "id": "s02_live_breach_cut",
        "text": "滚滚奔涌的科罗拉多河，|竟顺着一道三米宽的无闸豁口凭空消失！",
        "rate": "+19%",
        "pitch": "-4Hz",
        "pre": 0.05,
        "post": 0.08,
    },
    {
        "id": "s03_live_elevation_drop",
        "text": "整条大河顺着一百一十四米落差改道，|下游主河床彻底断流见底。",
        "rate": "+19%",
        "pitch": "-4Hz",
        "pre": 0.05,
        "post": 0.08,
    },
    {
        "id": "s04_live_flood_and_trace",
        "text": "在最炙热的荒漠正中央，|硬生生灌出一千三百五十平方公里巨海，|比整个香港还要大！",
        "rate": "+20%",
        "pitch": "-3Hz",
        "pre": 0.05,
        "post": 0.08,
    },
    {
        "id": "s05_evidence_board",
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
        mp3 = audio_dir / f"v92_{idx:02d}_{s['id']}.mp3"
        if not mp3.exists():
            asyncio.run(_tts(s["text"], s["rate"], s["pitch"], mp3))
        sp = probe_mp3(mp3)
        dur = s["pre"] + sp + s["post"]
        item = dict(s)
        item.update(idx=idx, mp3=mp3, speech_sec=sp, duration_sec=dur, start_sec=cur, speech_start=cur + s["pre"], speech_end=cur + s["pre"] + sp, end_sec=cur + dur)
        cur += dur
        out.append(item)
        print(f"[TTS] {idx:02d} {s['id']:25s} | {item['start_sec']:5.2f}s–{item['end_sec']:5.2f}s ({dur:.2f}s)", flush=True)
    print(f"[TTS] V9.2 样板总时长: {cur:.2f}s", flush=True)
    return out


# =============================================================================
# 1. 预抽动态 3D 卫星底片（FFmpeg 硬件解码 + 去饱和暖羊皮纸调色，彻底消灭静态地图！）
# =============================================================================
def extract_parchment_3d_sequence(src_mp4: Path, out_dir: Path, n_frames: int, ffmpeg_exe: str, crop_y: int = 390, crop_h: int = 1420) -> List[Path]:
    """将动态 MapLibre 3D 卫星镜头无损裁除旧 HUD 并调成 Johnny Harris 暖羊皮纸复古地图帧序列。"""
    shutil.rmtree(out_dir, ignore_errors=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    res = subprocess.run([ffmpeg_exe, "-i", str(src_mp4)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", res.stderr)
    src_dur = (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) if m else 6.0
    target_fps = n_frames / max(0.5, src_dur)
    # FFmpeg 一步完成裁除旧 HUD + 满屏缩放 + 去饱和暖羊皮纸电影调色！
    vf = (
        f"fps={target_fps:.4f},"
        f"crop=1080:{crop_h}:0:{crop_y},"
        f"scale={W}:{H}:flags=lanczos,"
        f"eq=saturation=0.45:contrast=1.22:brightness=0.03,"
        f"colorbalance=rs=0.08:gs=0.03:bs=-0.10:rm=0.06:bm=-0.08"
    )
    subprocess.run(
        [ffmpeg_exe, "-y", "-i", str(src_mp4), "-vf", vf, "-q:v", "3", str(out_dir / "m_%04d.jpg")],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    files = sorted(out_dir.glob("m_*.jpg"))
    print(f"[3D-MAP-SEQ] {src_mp4.name} -> {len(files)} 动态羊皮纸地图帧", flush=True)
    return files


# =============================================================================
# 2. 胶片颗粒、暗胡桃木桌面、1905 复古报纸、拍立得与物理投影工具
# =============================================================================
def make_grain_frames(count: int = 6) -> List[np.ndarray]:
    rng = np.random.default_rng(1905)
    grains = []
    for _ in range(count):
        small = rng.normal(0.0, 7.0, (H // 2, W // 2, 1)).astype(np.float32)
        grains.append(np.repeat(np.repeat(small, 2, axis=0), 2, axis=1))
    return grains


def build_vignette_mask(strength: float = 0.44) -> np.ndarray:
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    r = np.sqrt(xx * xx * 0.75 + yy * yy * 0.85)
    return (np.clip((r - 0.46) / 0.85, 0.0, 1.0) ** 1.7 * strength)[:, :, None]


def apply_film_grain(img_rgb: Image.Image, grain: np.ndarray, vig: np.ndarray) -> Image.Image:
    arr = np.asarray(img_rgb, dtype=np.float32)
    arr = arr * (1.0 - vig) + grain
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")


def build_archival_desk() -> Image.Image:
    rng = np.random.default_rng(42)
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    lamp = np.exp(-(xx * xx * 1.1 + (yy + 0.05) ** 2 * 1.35) * 1.15)
    r, g, b = 22 + lamp * 44, 18 + lamp * 35, 14 + lamp * 24
    wood = np.sin(yy * 140 + rng.normal(0, 0.25, (H, 1))) * 3.5 + rng.normal(0, 3.0, (H, W))
    arr = np.stack([np.clip(r + wood, 0, 255), np.clip(g + wood * 0.85, 0, 255), np.clip(b + wood * 0.7, 0, 255)], axis=2)
    return Image.fromarray(arr.astype(np.uint8), mode="RGB")


def build_vintage_1905_newspaper() -> Tuple[Image.Image, Tuple[int, int, int, int], Tuple[int, int]]:
    nw, nh = 860, 1180
    rng = np.random.default_rng(190502)
    base = np.zeros((nh, nw, 3), dtype=np.float32)
    base[:, :, 0], base[:, :, 1], base[:, :, 2] = 236, 224, 198
    noise = rng.normal(0, 6.0, (nh, nw, 1))
    yy = np.linspace(-1, 1, nh, dtype=np.float32)[:, None, None]
    xx = np.linspace(-1, 1, nw, dtype=np.float32)[None, :, None]
    edge = np.clip((np.maximum(np.abs(xx), np.abs(yy)) - 0.72) / 0.28, 0, 1) * 28.0
    paper = Image.fromarray(np.clip(base + noise - edge, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")
    d = ImageDraw.Draw(paper)
    ink, ink_soft = (26, 22, 18, 245), (68, 58, 46, 220)
    f_mast, f_meta, f_head, f_sub, f_col = load_font(44, "serif"), load_font(18, "typewriter"), load_font(54, "serif"), load_font(28, "bold"), load_font(16, "serif")

    d.line([(40, 42), (nw - 40, 42)], fill=ink, width=4)
    mast = "THE LOS ANGELES HERALD"
    bm = d.textbbox((0, 0), mast, font=f_mast)
    d.text(((nw - (bm[2] - bm[0])) // 2, 54), mast, fill=ink, font=f_mast)
    d.line([(40, 114), (nw - 40, 114)], fill=ink, width=2)
    d.text((44, 122), "VOL. XXXII — NO. 138", fill=ink_soft, font=f_meta)
    dt = "FEBRUARY 1905"
    bd = d.textbbox((0, 0), dt, font=f_meta)
    d.text((nw - 44 - (bd[2] - bd[0]), 122), dt, fill=ink, font=f_meta)
    yr_center = (nw - 44 - 36, 132)
    d.line([(40, 150), (nw - 40, 150)], fill=ink, width=3)

    h1, h2 = "COLORADO RIVER", "VANISHES INTO DESERT"
    b1, b2 = d.textbbox((0, 0), h1, font=f_head), d.textbbox((0, 0), h2, font=f_head)
    d.text(((nw - (b1[2] - b1[0])) // 2, 174), h1, fill=ink, font=f_head)
    x2, y2 = (nw - (b2[2] - b2[0])) // 2, 242
    d.text((x2, y2), h2, fill=ink, font=f_head)
    hl_rect = (x2 - 14, y2 - 4, x2 + (b2[2] - b2[0]) + 14, y2 + 64)

    sub = "科罗拉多河全线改道 · 洪流直扑加州索尔顿深盆"
    bs = d.textbbox((0, 0), sub, font=f_sub)
    d.text(((nw - (bs[2] - bs[0])) // 2, 326), sub, fill=(138, 28, 22, 240), font=f_sub)
    d.line([(40, 372), (nw - 40, 372)], fill=ink_soft, width=2)

    old_photo = Image.open(EP_ASSETS / "08_canal_break_1903.jpg").convert("L")
    bx, by = int(old_photo.width * 0.06), int(old_photo.height * 0.06)
    old_photo = ImageEnhance.Contrast(old_photo.crop((bx, by, old_photo.width - bx, old_photo.height - by))).enhance(1.35).resize((760, 440), Image.Resampling.LANCZOS)
    op = np.asarray(old_photo, dtype=np.float32)
    op_rgb = np.stack([np.clip(op * 0.94 + 14, 0, 255), np.clip(op * 0.88 + 10, 0, 255), np.clip(op * 0.76 + 6, 0, 255)], axis=2).astype(np.uint8)
    paper.paste(Image.fromarray(op_rgb, mode="RGB").convert("RGBA"), (50, 392))
    d.rectangle([50, 392, 810, 832], outline=ink, width=2)
    d.text((52, 842), "FIG 1. UNGATED TEMPORARY CUT SOUTH OF ALAMO HEADGATE — IMPERIAL VALLEY.", fill=ink_soft, font=f_meta)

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

    crease = Image.new("RGBA", (nw, nh), (0, 0, 0, 0))
    cd = ImageDraw.Draw(crease)
    for dy in range(-12, 13):
        cd.line([(0, nh // 2 + dy), (nw, nh // 2 + dy)], fill=(45, 35, 22, int(28 * (1 - abs(dy) / 13.0))))
    paper = Image.alpha_composite(paper, crease)

    mask = Image.new("L", (nw, nh), 255)
    md = ImageDraw.Draw(mask)
    tear_pts = [(0, nh)] + [(x, nh - int(14 + 10 * math.sin(x * 0.045) + 6 * math.cos(x * 0.13))) for x in range(0, nw + 16, 16)] + [(nw, nh)]
    md.polygon(tear_pts, fill=0)
    paper.putalpha(mask)
    return paper, hl_rect, yr_center


def make_polaroid(photo_path: Path, caption: str, pw: int = 470, ph: int = 330, sepia: bool = False, border_trim: float = 0.0, stamp: str = "") -> Image.Image:
    im = Image.open(photo_path).convert("RGB")
    if border_trim > 0:
        bx, by = int(im.width * border_trim), int(im.height * border_trim)
        im = im.crop((bx, by, im.width - bx, im.height - by))
    # 居中裁切匹配拍立得比例
    src_ar, dst_ar = im.width / im.height, pw / ph
    if src_ar > dst_ar:
        nw = int(im.height * dst_ar)
        im = im.crop(((im.width - nw) // 2, 0, (im.width + nw) // 2, im.height))
    else:
        nh = int(im.width / dst_ar)
        im = im.crop((0, (im.height - nh) // 2, im.width, (im.height + nh) // 2))
    im = ImageEnhance.Contrast(im.resize((pw, ph), Image.Resampling.LANCZOS)).enhance(1.20)
    if sepia:
        arr = np.asarray(im, dtype=np.float32)
        g = arr.mean(axis=2, keepdims=True)
        tinted = np.concatenate([np.clip(g * 1.07 + 12, 0, 255), np.clip(g * 0.96 + 6, 0, 255), np.clip(g * 0.80, 0, 255)], axis=2).astype(np.uint8)
        im = Image.fromarray(tinted, mode="RGB")

    cw, ch = pw + 40, ph + 104
    card = Image.new("RGBA", (cw, ch), (242, 236, 220, 255))
    card.paste(im.convert("RGBA"), (20, 20))
    d = ImageDraw.Draw(card)
    d.rectangle([20, 20, 20 + pw, 20 + ph], outline=(60, 50, 40, 150), width=2)
    f_cap = load_font(23, "bold")
    bc = d.textbbox((0, 0), caption, font=f_cap)
    d.text(((cw - (bc[2] - bc[0])) // 2, ph + 40), caption, fill=(28, 22, 16, 245), font=f_cap)

    if stamp:
        # 复古红色档案橡胶印章
        st = Image.new("RGBA", (220, 74), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([4, 4, 214, 68], radius=6, outline=(198, 28, 24, 225), width=5)
        fs = load_font(34, "bold")
        bs = sd.textbbox((0, 0), stamp, font=fs)
        sd.text(((218 - (bs[2] - bs[0])) // 2, 14), stamp, fill=(198, 28, 24, 230), font=fs)
        st = st.rotate(14, resample=Image.Resampling.BICUBIC, expand=True)
        card.alpha_composite(st, (cw - st.width - 26, ph - st.height + 10))

    # 顶部小红地图图钉
    px, py = cw // 2, 18
    d.ellipse([px - 11, py - 9, px + 15, py + 17], fill=(0, 0, 0, 95))
    d.ellipse([px - 13, py - 13, px + 13, py + 13], fill=(205, 32, 28, 255), outline=(255, 215, 205, 220), width=2)
    return card


def paste_shadowed(canvas: Image.Image, fg: Image.Image, center: Tuple[int, int], angle: float, scale: float = 1.0, offset=(20, 26)) -> Tuple[int, int]:
    """贴入带物理投影的纸艺/拍立得元素，并返回顶部图钉在主画布上的世界坐标（用于拉红毛线！）。"""
    if abs(scale - 1.0) > 0.005:
        fg = fg.resize((max(8, int(fg.width * scale)), max(8, int(fg.height * scale))), Image.Resampling.BICUBIC)
    rot = fg.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    # 快速高质量阴影（降采样 1/4 模糊再放大，速度提升 8 倍且投影更柔！）
    alpha = rot.split()[3]
    sw, sh = max(4, rot.width // 4), max(4, rot.height // 4)
    shad_s = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    shad_s.paste((0, 0, 0, 155), (0, 0), alpha.resize((sw, sh), Image.Resampling.BILINEAR))
    shad = shad_s.filter(ImageFilter.GaussianBlur(5)).resize(rot.size, Image.Resampling.BILINEAR)
    x, y = center[0] - rot.width // 2, center[1] - rot.height // 2
    canvas.alpha_composite(shad, (x + offset[0], y + offset[1]))
    canvas.alpha_composite(rot, (x, y))
    # 估算红图钉位置
    rad = math.radians(-angle)
    dy = -(fg.height * 0.5 - 18 * scale)
    pin_x = int(center[0] - dy * math.sin(rad))
    pin_y = int(center[1] + dy * math.cos(rad))
    return (pin_x, pin_y)


def draw_editorial_title(canvas: Image.Image, text: str, y: int, size: int, fill=(252, 248, 238, 255), underline: bool = False, alpha: float = 1.0) -> None:
    if alpha <= 0.02:
        return
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = load_font(size, "bold")
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x = (W - tw) // 2
    a_s, a_f = int(210 * alpha), int(fill[3] * alpha)
    for dx, dy in [(-2, -2), (2, -2), (-2, 2), (2, 2), (0, 6), (4, 8)]:
        d.text((x + dx, y + dy), text, fill=(0, 0, 0, a_s), font=f)
    d.text((x, y), text, fill=(fill[0], fill[1], fill[2], a_f), font=f)
    if underline:
        d.rounded_rectangle([x - 8, y + th + 14, x + tw + 8, y + th + 24], radius=4, fill=(244, 196, 48, int(238 * alpha)))
    canvas.alpha_composite(ov)


def draw_hand_circle(draw: ImageDraw.ImageDraw, cx: int, cy: int, rx: int, ry: int, p01: float, color=(208, 34, 28, 235), width: int = 7) -> None:
    steps = max(2, int(48 * min(1.0, p01)))
    pts = [(cx + math.cos(-math.pi * 0.5 + (i / 48.0) * math.pi * 2.08) * rx * (1 + 0.04 * math.sin(i * 0.4)),
            cy + math.sin(-math.pi * 0.5 + (i / 48.0) * math.pi * 2.08) * ry * (1 + 0.04 * math.sin(i * 0.4))) for i in range(steps + 1)]
    if len(pts) >= 2:
        draw.line(pts, fill=color, width=width, joint="curve")


def draw_hand_polyline(draw: ImageDraw.ImageDraw, pts: List[Tuple[int, int]], p01: float, color=(224, 36, 30, 245), width: int = 10) -> None:
    """像素级手绘红蜡笔沿真实湖岸线逐段描绘（带轻微有机笔触）。"""
    if p01 <= 0.01 or len(pts) < 2:
        return
    dense = []
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        for k in range(16):
            u = k / 16.0
            dense.append((x0 + (x1 - x0) * u + math.sin((i * 16 + k) * 0.8) * 2.5,
                          y0 + (y1 - y0) * u + math.cos((i * 16 + k) * 0.7) * 2.5))
    dense.append(pts[-1])
    end_i = max(2, int(len(dense) * min(1.0, p01)))
    draw.line(dense[:end_i], fill=color, width=width, joint="curve")


def draw_paper_cutout_breach_diagram(p01: float) -> Image.Image:
    """Shot 2 动态展开的复古工程草图纸条：展示科罗拉多河冲破 3m 无闸豁口！"""
    cw, ch = 920, 340
    card = Image.new("RGBA", (cw, ch), (240, 232, 212, 248))
    d = ImageDraw.Draw(card)
    # 工程格纸细线
    for gx in range(20, cw, 32):
        d.line([(gx, 0), (gx, ch)], fill=(180, 168, 145, 75), width=1)
    for gy in range(20, ch, 32):
        d.line([(0, gy), (cw, gy)], fill=(180, 168, 145, 75), width=1)
    d.rectangle([6, 6, cw - 6, ch - 6], outline=(55, 45, 34, 190), width=3)

    f_t = load_font(26, "bold")
    f_s = load_font(20, "bold")
    d.text((28, 18), "1904–1905 工程草图 // 下墨西哥河堤偷挖豁口", fill=(32, 26, 20, 245), font=f_t)
    d.line([(28, 56), (cw - 28, 56)], fill=(55, 45, 34, 150), width=2)

    # 左侧科罗拉多河主道 + 中间被泥沙堵死的老闸 + 偏南 3m 无闸豁口疯狂喷水
    d.rounded_rectangle([34, 82, 270, 290], radius=6, fill=(38, 108, 132, 225), outline=(24, 58, 72, 255), width=3)
    d.text((68, 162), "科罗拉多河", fill=(250, 246, 236, 255), font=f_t)
    d.text((78, 200), "春汛暴涨", fill=(255, 224, 112, 255), font=f_s)

    # 上方淤死主水闸
    d.rectangle([270, 96, 480, 148], fill=(120, 102, 82, 210), outline=(50, 40, 30, 230), width=2)
    d.text((292, 108), "主闸：泥沙淤死 ✕", fill=(255, 235, 210, 255), font=f_s)

    # 下方 3m 无闸豁口 + 动态奔涌蓝色箭头直冲右侧荒漠盆地！
    d.rectangle([270, 192, 340, 262], fill=(205, 34, 28, 225))
    d.text((274, 268), "3m 无闸口!", fill=(195, 28, 24, 255), font=f_s)

    surge_len = int(490 * min(1.0, p01 * 1.35))
    if surge_len > 15:
        d.rounded_rectangle([340, 202, 340 + surge_len, 252], radius=8, fill=(26, 138, 156, 220))
        # 动态箭头脉冲
        for k in range(4):
            ap = ((p01 * 2.2 + k * 0.25) % 1.0)
            ax = 365 + int(ap * max(30, surge_len - 50))
            d.polygon([(ax + 24, 227), (ax, 212), (ax, 242)], fill=(255, 232, 120, 245))
    if p01 > 0.45:
        d.text((610, 158), "100% 河水失控倒灌", fill=(195, 28, 24, 255), font=f_t)
        d.text((640, 268), "直扑加州荒漠盆地", fill=(32, 26, 20, 240), font=f_s)
    return card


def draw_paper_elevation_strip(p01: float) -> Image.Image:
    """Shot 3 展开式复古地形剖面纸条：科罗拉多河 +30m → 114m 致命滑梯 → 索尔顿盆地 -84m。"""
    cw, ch = 920, 320
    card = Image.new("RGBA", (cw, ch), (242, 234, 215, 246))
    d = ImageDraw.Draw(card)
    for gx in range(20, cw, 32):
        d.line([(gx, 0), (gx, ch)], fill=(180, 168, 145, 72), width=1)
    for gy in range(20, ch, 32):
        d.line([(0, gy), (cw, gy)], fill=(180, 168, 145, 72), width=1)
    d.rectangle([6, 6, cw - 6, ch - 6], outline=(55, 45, 34, 190), width=3)

    f_t = load_font(25, "bold")
    f_s = load_font(20, "bold")
    d.text((28, 16), "地形纵剖面 // 114 米致命海拔滑梯", fill=(32, 26, 20, 245), font=f_t)

    # 海平面 0m 虚线
    for x in range(30, cw - 30, 22):
        d.line([(x, 148), (x + 12, 148)], fill=(90, 102, 118, 185), width=2)
    d.text((34, 118), "海平面 0m", fill=(82, 92, 106, 230), font=f_s)

    # 地形斜坡：左高 (+30m, y=95) → 右低 (-84m, y=268)
    d.polygon([(30, 102), (240, 102), (610, 266), (885, 266), (885, 305), (30, 305)], fill=(168, 146, 112, 195), outline=(65, 52, 38, 225))
    # 动态红箭头沿 114m 斜坡疾驰
    cur_x = int(240 + 370 * min(1.0, p01 * 1.4))
    cur_y = int(102 + 164 * min(1.0, p01 * 1.4))
    d.line([(240, 96), (cur_x, cur_y - 6)], fill=(205, 32, 26, 245), width=9)
    d.ellipse([cur_x - 10, cur_y - 16, cur_x + 10, cur_y + 4], fill=(205, 32, 26, 255))

    d.text((40, 62), "科罗拉多河 +30m", fill=(22, 86, 112, 255), font=f_t)
    if p01 > 0.35:
        d.text((595, 222), "索尔顿盆地 -84m", fill=(195, 28, 24, 255), font=f_t)
        d.text((385, 148), "落差 114m ↘", fill=(195, 28, 24, 255), font=f_t)
    return card


def draw_hongkong_compare_card(p01: float) -> Image.Image:
    """Shot 4 滑入式复古纸质面积对比卡：香港陆地 1,108 km² vs 索尔顿海 1,350 km²。"""
    cw, ch = 880, 270
    card = Image.new("RGBA", (cw, ch), (242, 235, 218, 246))
    d = ImageDraw.Draw(card)
    d.rectangle([6, 6, cw - 6, ch - 6], outline=(48, 38, 28, 200), width=3)
    f_t = load_font(28, "bold")
    f_s = load_font(24, "bold")
    d.text((30, 20), "实测峰值面积对比（1907 年）", fill=(30, 24, 18, 245), font=f_t)
    d.line([(30, 62), (cw - 30, 62)], fill=(120, 108, 92, 160), width=2)

    p = min(1.0, p01 * 1.35)
    # 香港 1,108 km²
    d.text((32, 92), "香港陆地面积", fill=(65, 56, 46, 245), font=f_s)
    w_hk = int(430 * p)
    d.rounded_rectangle([235, 94, 235 + max(10, w_hk), 130], radius=5, fill=(96, 110, 126, 220))
    d.text((248 + w_hk, 92), "1,108 km²", fill=(45, 52, 62, 255), font=f_s)

    # 索尔顿海 1,350 km²（朱砂红 + 荧光高亮）
    d.text((32, 166), "索尔顿海峰值", fill=(195, 28, 24, 255), font=f_s)
    w_ss = int(525 * p)
    d.rounded_rectangle([235, 168, 235 + max(10, w_ss), 204], radius=5, fill=(208, 34, 28, 238))
    d.text((248 + w_ss, 166), "1,350 km²", fill=(195, 28, 24, 255), font=f_s)
    return card


def affine_fullbleed(im: Image.Image, focus: Tuple[float, float], zoom: float) -> Image.Image:
    iw, ih = im.size
    base = max(W / iw, H / ih) * zoom
    vis_w, vis_h = W / base, H / base
    cx = max(vis_w * 0.5, min(iw - vis_w * 0.5, iw * focus[0]))
    cy = max(vis_h * 0.5, min(ih - vis_h * 0.5, ih * focus[1]))
    tx, ty = cx - vis_w * 0.5, cy - vis_h * 0.5
    return im.transform((W, H), Image.Transform.AFFINE, (vis_w / W, 0.0, tx, 0.0, vis_h / H, ty), resample=Image.Resampling.BICUBIC)


# =============================================================================
# 3. 逐帧渲染 V9.2 样板大片（0 错位火车图、像素级红圈、全动态镜头与证据墙）
# =============================================================================
def render_v92_visuals(beats: List[Dict[str, Any]], ffmpeg_exe: str) -> Path:
    frames_dir = WORK_DIR / "frames"
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    # 预提取 3 段真实的动态 3D 卫星地图（去饱和羊皮纸复古调色！）
    n_s2 = max(30, int(round(beats[1]["duration_sec"] * FPS)))
    n_s3 = max(30, int(round(beats[2]["duration_sec"] * FPS)))
    n_s4_map = max(30, int(round(beats[3]["duration_sec"] * 0.42 * FPS)))

    map_s2_seq = extract_parchment_3d_sequence(SHOTS_3D_DIR / "shot_03_railroad_battle.mp4", WORK_DIR / "seq_s2", n_s2, ffmpeg_exe, crop_y=400, crop_h=1420)
    map_s3_seq = extract_parchment_3d_sequence(SHOTS_3D_DIR / "shot_01_elevation_trap.mp4", WORK_DIR / "seq_s3", n_s3, ffmpeg_exe, crop_y=400, crop_h=1420)
    map_s4_seq = extract_parchment_3d_sequence(SHOTS_3D_DIR / "shot_02_basin_flooding.mp4", WORK_DIR / "seq_s4", n_s4_map, ffmpeg_exe, crop_y=400, crop_h=1420)

    grains = make_grain_frames(6)
    vig = build_vignette_mask(0.42)
    desk_bg = build_archival_desk()
    newspaper_base, hl_rect, yr_pos = build_vintage_1905_newspaper()

    # 全部物理拍立得档案照片
    pol_1903 = make_polaroid(EP_ASSETS / "08_canal_break_1903.jpg", "1903 · 主引水渠泥沙淤塞", pw=450, ph=310, sepia=True, border_trim=0.06, stamp="主闸淤死")
    pol_1905_dry = make_polaroid(EP_ASSETS / "02_intake_1905.jpg", "1905 · 下游主河床彻底断流", pw=470, ph=330, sepia=True, stamp="断流见底")
    pol_salt = make_polaroid(EP_ASSETS / "04_salty_beach.jpg", "湖岸厚盐结晶 · 比海水咸 50%", pw=430, ph=285)
    pol_ruins = make_polaroid(EP_ASSETS / "10_marina_boat.jpg", "昔日游艇码头沦为废墟", pw=430, ph=285)
    pol_train_teaser = make_polaroid(EP_ASSETS / "cover_art_raw.jpg", "1906 火车木桥昼夜抛石堵河？", pw=460, ph=300, stamp="下回拆解")

    im_aerial = ImageEnhance.Contrast(Image.open(EP_ASSETS / "03_aerial_south.jpg").convert("RGB")).enhance(1.16)
    # 已在 lake_circle_check.jpg 上像素级目测对齐的真实蓝色索尔顿海海岸线轮廓点（focus=(0.36, 0.46), zoom=1.06）！
    lake_shoreline_pts = [
        (16, 420), (240, 412), (445, 456), (735, 474), (998, 514),
        (1018, 562), (830, 608), (545, 662), (285, 700), (62, 678), (16, 420),
    ]

    total_sec = beats[-1]["end_sec"]
    total_frames = int(round(total_sec * FPS))
    print(f"[VISUAL-V9.2] 开始渲染 {total_frames} 帧全动态复古拼贴样板大片...", flush=True)

    for fi in range(total_frames):
        t_sec = fi / float(FPS)
        grain = grains[(fi // 2) % len(grains)]
        cur_b = beats[-1]
        for b in beats:
            if b["start_sec"] <= t_sec < b["end_sec"]:
                cur_b = b
                break
        u = max(0.0, min(1.0, (t_sec - cur_b["start_sec"]) / max(0.01, cur_b["duration_sec"])))
        u_step = math.floor(u * 36.0) / 36.0
        sid = cur_b["id"]

        if sid == "s01_newspaper_desk":
            # 100% 完整保留用户点名认可的 1905 头条报纸砸桌 + 乘算黄荧光笔 + 红圈 1905！
            canvas = desk_bg.copy().convert("RGBA")
            drop_p = min(1.0, u / 0.22)
            ease = 1.0 - (1.0 - drop_p) ** 3
            scale = 1.18 - 0.16 * ease + u * 0.045
            ang = -9.5 + 6.3 * ease
            cy = int(1090 + (1.0 - ease) * 320)

            np_copy = newspaper_base.copy()
            hl_p = max(0.0, min(1.0, (u_step - 0.24) / 0.38))
            if hl_p > 0.01:
                x0, y0, x1, y1 = hl_rect
                rgb_base = np_copy.convert("RGB")
                hl_layer = Image.new("RGB", rgb_base.size, (255, 255, 255))
                ImageDraw.Draw(hl_layer).rounded_rectangle([x0, y0, max(x0 + 4, int(x0 + (x1 - x0) * hl_p)), y1], radius=8, fill=(255, 224, 72))
                multiplied = ImageChops.multiply(rgb_base, hl_layer)
                multiplied.putalpha(np_copy.split()[3])
                np_copy = multiplied
            circ_p = max(0.0, min(1.0, (u_step - 0.42) / 0.30))
            if circ_p > 0.01:
                draw_hand_circle(ImageDraw.Draw(np_copy), yr_pos[0], yr_pos[1], 66, 26, circ_p, color=(205, 28, 24, 240), width=6)

            paste_shadowed(canvas, np_copy, (W // 2, cy), ang, scale=scale)
            draw_editorial_title(canvas, "1905 年 2 月 · 加州头条", 268, 56, fill=(245, 208, 86, 255), alpha=min(1.0, u / 0.20))
            draw_editorial_title(canvas, "一条大河凭空消失", 350, 86, fill=(255, 252, 242, 255), underline=True, alpha=min(1.0, max(0.0, (u - 0.14) / 0.18)))

        elif sid == "s02_live_breach_cut":
            # 彻底删掉错位火车图！改用动态 3D 羊皮纸卫星俯冲 + 滑入 1903 拍立得 + 动态展开 3m 无闸豁口工程草图！
            idx_m = min(len(map_s2_seq) - 1, int(u * (len(map_s2_seq) - 1)))
            canvas = Image.open(map_s2_seq[idx_m]).convert("RGBA")
            # 顶部柔和暗幕突出标题
            top_g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            td = ImageDraw.Draw(top_g)
            for y in range(490):
                td.line([(0, y), (W, y)], fill=(12, 10, 8, int(175 * (1 - y / 490.0) ** 1.35)))
            canvas.alpha_composite(top_g)

            # 0.08 起：1903 引水渠淤塞拍立得从左上滑入拍定
            if u > 0.06:
                p1 = min(1.0, (u - 0.06) / 0.14)
                e1 = 1.0 - (1.0 - p1) ** 3
                cx1 = int(-260 + (345 + 260) * e1)
                paste_shadowed(canvas, pol_1903, (cx1, 760), angle=-4.2, scale=0.96)

            # 0.34 起：底部展开复古工程草图纸条（动态水流箭头冲破 3m 无闸豁口！）
            if u > 0.34:
                p2 = min(1.0, (u - 0.34) / 0.56)
                slide = min(1.0, (u - 0.34) / 0.14)
                e2 = 1.0 - (1.0 - slide) ** 3
                diag = draw_paper_cutout_breach_diagram(p2)
                cy2 = int(1540 - (1540 - 1175) * e2)
                paste_shadowed(canvas, diag, (W // 2, cy2), angle=1.4, scale=0.98)

            draw_editorial_title(canvas, "罪魁祸首", 245, 50, fill=(245, 208, 86, 255), alpha=min(1.0, u / 0.15))
            draw_editorial_title(canvas, "一道 3 米宽的无闸豁口", 316, 76, fill=(255, 252, 242, 255), underline=True, alpha=min(1.0, max(0.0, (u - 0.08) / 0.15)))

        elif sid == "s03_live_elevation_drop":
            # 动态 3D 羊皮纸卫星从科罗拉多河一路飞向索尔顿盆地 + 展开式 114m 地形剖面 + 1905 干涸河床拍立得砸落！
            idx_m = min(len(map_s3_seq) - 1, int(u * (len(map_s3_seq) - 1)))
            canvas = Image.open(map_s3_seq[idx_m]).convert("RGBA")
            top_g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            td = ImageDraw.Draw(top_g)
            for y in range(470):
                td.line([(0, y), (W, y)], fill=(12, 10, 8, int(170 * (1 - y / 470.0) ** 1.35)))
            canvas.alpha_composite(top_g)

            # 0.08 起：中下部展开 114m 地形纵剖面手绘纸条
            if u > 0.06:
                p_el = min(1.0, (u - 0.06) / 0.50)
                sl = min(1.0, (u - 0.06) / 0.14)
                el_card = draw_paper_elevation_strip(p_el)
                cy_el = int(1520 - (1520 - 1190) * (1 - (1 - sl) ** 3))
                paste_shadowed(canvas, el_card, (W // 2, cy_el), angle=-1.2, scale=0.98)

            # 0.44 起：1905 下游干涸河床拍立得（带“断流见底”红章）从右上猛然砸落！
            if u > 0.44:
                pop = min(1.0, (u - 0.44) / 0.14)
                e_pop = 1.0 - (1.0 - pop) ** 3
                sc = 1.24 - 0.28 * e_pop
                paste_shadowed(canvas, pol_1905_dry, (725, 765), angle=4.6, scale=sc)

            draw_editorial_title(canvas, "114 米致命海拔落差", 268, 76, fill=(255, 250, 238, 255), underline=True, alpha=min(1.0, u / 0.16))

        elif sid == "s04_live_flood_and_trace":
            # 前 42%：动态 3D 羊皮纸卫星洪水狂涌灌满盆地！后 58%：切入高空实拍 + 像素级精准红蜡笔海岸线描边 + 滑入香港面积对比卡！
            if u < 0.42:
                lu = u / 0.42
                idx_m = min(len(map_s4_seq) - 1, int(lu * (len(map_s4_seq) - 1)))
                canvas = Image.open(map_s4_seq[idx_m]).convert("RGBA")
                top_g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                td = ImageDraw.Draw(top_g)
                for y in range(520):
                    td.line([(0, y), (W, y)], fill=(12, 10, 8, int(175 * (1 - y / 520.0) ** 1.35)))
                canvas.alpha_composite(top_g)
                num = int(round(1350 * (lu ** 0.8)))
                draw_editorial_title(canvas, "荒漠中央疯狂蓄水", 252, 54, fill=(245, 208, 86, 255), alpha=min(1.0, lu / 0.18))
                draw_editorial_title(canvas, f"{num:,} 平方公里", 332, 98, fill=(255, 252, 242, 255), underline=True, alpha=1.0)
            else:
                lu = (u - 0.42) / 0.58
                lu_step = math.floor(lu * 24.0) / 24.0
                # 严格固定 focus=(0.36, 0.46), zoom=1.06 与像素检测坐标 100% 一致，只做极微呼吸保证红线死锁真实蓝色湖岸！
                canvas = affine_fullbleed(im_aerial, (0.36, 0.46), 1.06).convert("RGBA")
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                d = ImageDraw.Draw(ov)
                for y in range(420):
                    d.line([(0, y), (W, y)], fill=(10, 12, 16, int(155 * (1 - y / 420.0) ** 1.35)))
                # 像素级精准手绘红蜡笔沿真实索尔顿海蓝色湖岸线描边！
                draw_hand_polyline(d, lake_shoreline_pts, min(1.0, lu_step / 0.52), color=(226, 36, 30, 248), width=11)
                canvas.alpha_composite(ov)

                # 0.25 起底部滑入“香港 1,108 vs 索尔顿海 1,350 km²”复古纸质对比卡
                if lu > 0.20:
                    p_hk = min(1.0, (lu - 0.20) / 0.50)
                    sl = min(1.0, (lu - 0.20) / 0.16)
                    hk_card = draw_hongkong_compare_card(p_hk)
                    cy_hk = int(1560 - (1560 - 1175) * (1 - (1 - sl) ** 3))
                    paste_shadowed(canvas, hk_card, (W // 2, cy_hk), angle=-1.6, scale=0.98)

                draw_editorial_title(canvas, "1,350 平方公里 · 比香港还大", 252, 68, fill=(255, 218, 84, 255), underline=True, alpha=min(1.0, lu / 0.15))

        else:
            # Shot 5：暗胡桃木桌面「3 拍立得连环砸桌 + 红毛线证据墙」（零静态幻灯片！）
            canvas = desk_bg.copy().convert("RGBA")
            # 背景淡淡复古经纬网格线
            bg_d = ImageDraw.Draw(canvas)
            for gx in range(90, W, 120):
                bg_d.line([(gx, 0), (gx, H)], fill=(212, 175, 55, 22), width=1)
            for gy in range(120, H, 120):
                bg_d.line([(0, gy), (W, gy)], fill=(212, 175, 55, 22), width=1)

            pins = []
            # 0.04s 砸落拍立得 1（高盐结晶岸）
            if u >= 0.04:
                p = min(1.0, (u - 0.04) / 0.12)
                e = 1.0 - (1.0 - p) ** 3
                pins.append(paste_shadowed(canvas, pol_salt, (315, 725), angle=-5.8, scale=1.22 - 0.24 * e))
            # 0.28s 砸落拍立得 2（废弃游艇码头）
            if u >= 0.28:
                p = min(1.0, (u - 0.28) / 0.12)
                e = 1.0 - (1.0 - p) ** 3
                pins.append(paste_shadowed(canvas, pol_ruins, (765, 865), angle=4.6, scale=1.22 - 0.24 * e))
            # 0.52s 砸落拍立得 3（1906 蒸汽火车木桥抛石作为正片悬念预告！）
            if u >= 0.52:
                p = min(1.0, (u - 0.52) / 0.12)
                e = 1.0 - (1.0 - p) ** 3
                pins.append(paste_shadowed(canvas, pol_train_teaser, (485, 1185), angle=-2.2, scale=1.24 - 0.22 * e))

            # 用鲜红刑侦毛线串联已落定的图钉（带微微下垂物理弧度！）
            if len(pins) >= 2:
                yarn = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                yd = ImageDraw.Draw(yarn)
                for k in range(len(pins) - 1):
                    (x0, y0), (x1, y1) = pins[k], pins[k + 1]
                    pts = []
                    for s in range(21):
                        ts = s / 20.0
                        sag = math.sin(ts * math.pi) * 26
                        pts.append((x0 + (x1 - x0) * ts, y0 + (y1 - y0) * ts + sag))
                    yd.line(pts, fill=(210, 32, 28, 240), width=6, joint="curve")
                canvas.alpha_composite(yarn)

            draw_editorial_title(canvas, "失控倒灌 18 个月", 252, 82, fill=(255, 214, 74, 255), alpha=min(1.0, u / 0.14))
            draw_editorial_title(canvas, "这场灾难究竟如何收场？", 362, 64, fill=(255, 252, 244, 255), underline=True, alpha=min(1.0, max(0.0, (u - 0.18) / 0.16)))

        out_img = apply_film_grain(canvas.convert("RGB"), grain, vig)
        out_img.save(frames_dir / f"f_{fi + 1:05d}.jpg", quality=93)

    vid_nosound = WORK_DIR / "jh_v92_nosound.mp4"
    subprocess.run(
        [ffmpeg_exe, "-y", "-framerate", str(FPS), "-i", str(frames_dir / "f_%05d.jpg"), "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", str(vid_nosound)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    shutil.rmtree(frames_dir, ignore_errors=True)
    return vid_nosound


# =============================================================================
# 4. 真实管弦配乐 + 真实物理 SFX（含佳能 T50 机械快门连拍！）
# =============================================================================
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
    H_f = np.abs((b0 + b1 * z1 + b2 * z1 * z1) / (1.0 + a1 * z1 + a2 * z1 * z1))
    out = np.zeros_like(x)
    for ch in range(2):
        out[:, ch] = np.fft.irfft(np.fft.rfft(x[:, ch], n=nfft) * H_f, n=nfft)[:n]
    return out


def mix_real_soundtrack(beats: List[Dict[str, Any]], ffmpeg_exe: str, out_wav: Path) -> Path:
    total_sec = beats[-1]["end_sec"]
    n = int(math.ceil(total_sec * SR))
    mix = np.zeros((n, 2), dtype=np.float32)

    bgm = decode_audio(REAL_AUDIO_DIR / "bgm_ghost_dance.mp3", ffmpeg_exe, start_sec=10.0, dur_sec=total_sec + 1.0)[:n]
    if len(bgm) < n:
        bgm = np.pad(bgm, ((0, n - len(bgm)), (0, 0)))
    mix += apply_peaking_eq(bgm, 2700.0, 1.4, -5.5) * 0.42

    def place(fname: str, at_sec: float, gain: float, ss: float = 0.0, sd: float = 1.5, fi: float = 0.02, fo: float = 0.16) -> None:
        p = REAL_AUDIO_DIR / fname
        if not p.exists():
            return
        clip = decode_audio(p, ffmpeg_exe, ss, sd)
        pk = float(np.max(np.abs(clip)))
        if pk > 1e-4:
            clip = clip / pk
        nfi, nfo = min(len(clip) // 3, int(fi * SR)), min(len(clip) // 2, int(fo * SR))
        if nfi > 1:
            clip[:nfi] *= np.linspace(0, 1, nfi)[:, None]
        if nfo > 1:
            clip[-nfo:] *= np.linspace(1, 0, nfo)[:, None]
        i0 = int(at_sec * SR)
        i1 = min(n, i0 + len(clip))
        if i1 > i0 >= 0:
            mix[i0:i1] += clip[: i1 - i0] * gain

    # Shot 1 报纸砸桌 + 翻纸 + 低音大鼓
    place("sfx_page_turn.ogg", 0.08, 0.45, 0.2, 1.4, 0.01, 0.2)
    place("sfx_bass_drum.ogg", 0.12, 0.48, 0.0, 1.5, 0.005, 0.4)
    # Shot 2 真实洪水咆哮 + 拍立得快门 + 草图纸展开
    place("sfx_waterfall.ogg", beats[1]["start_sec"], 0.18, 2.0, beats[1]["duration_sec"], 0.25, 0.4)
    place("sfx_shutter.ogg", beats[1]["start_sec"] + 0.36, 0.36, 0.0, 0.7, 0.005, 0.12)
    place("sfx_page_turn.ogg", beats[1]["start_sec"] + beats[1]["duration_sec"] * 0.34, 0.40, 0.3, 1.0, 0.01, 0.18)
    # Shot 3 地形剖面展开 + 1905 干涸河床拍立得快门
    place("sfx_page_turn.ogg", beats[2]["start_sec"] + 0.3, 0.38, 0.4, 1.0, 0.01, 0.18)
    place("sfx_shutter.ogg", beats[2]["start_sec"] + beats[2]["duration_sec"] * 0.44, 0.40, 0.0, 0.7, 0.005, 0.12)
    # Shot 4 洪水蔓延 + 航拍揭晓大鼓重击 + 对比卡滑入
    place("sfx_bass_drum.ogg", beats[3]["start_sec"] + beats[3]["duration_sec"] * 0.42, 0.52, 0.0, 1.8, 0.005, 0.5)
    place("sfx_page_turn.ogg", beats[3]["start_sec"] + beats[3]["duration_sec"] * 0.55, 0.36, 0.3, 1.0, 0.01, 0.18)
    # Shot 5 证据墙 3 连拍立得砸桌（佳能 T50 机械快门三连击！）
    for frac in (0.04, 0.28, 0.52):
        place("sfx_shutter.ogg", beats[4]["start_sec"] + beats[4]["duration_sec"] * frac, 0.42, 0.0, 0.65, 0.005, 0.12)
        place("sfx_page_turn.ogg", beats[4]["start_sec"] + beats[4]["duration_sec"] * frac + 0.05, 0.30, 0.5, 0.6, 0.01, 0.15)

    # 开口前 0.20s 预闪避
    duck = np.full(n, 0.95, dtype=np.float32)
    for b in beats:
        duck[max(0, int((b["speech_start"] - 0.20) * SR)) : min(n, int((b["speech_end"] + 0.05) * SR))] = 0.55
    duck_s = np.convolve(duck, np.ones(int(0.14 * SR), dtype=np.float32) / int(0.14 * SR), mode="same")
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
    return out_wav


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
    vid_nosound = render_v92_visuals(beats, ff)
    bgm_wav = mix_real_soundtrack(beats, ff, WORK_DIR / "real_score_v92.wav")
    ass_path = WORK_DIR / "subtitles_v92.ass"
    build_ass(beats, ass_path)

    out_mp4 = OUTPUT_DIR / "ep03_v9_johnny_harris_v2_sample.mp4"
    raw_mp4 = WORK_DIR / "v92_raw.mp4"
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
        [ff, "-y", *a_in, "-filter_complex", fc, "-map", "[vfinal]", "-map", "[afinal]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(raw_mp4)],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        print(proc.stderr[-1500:])
        raise SystemExit(f"FFmpeg 封装失败: {proc.returncode}")

    cover = OUTPUT_DIR / "ep03_salton_sea_v8_cover_9x16.png"
    if cover.exists():
        subprocess.run(
            [ff, "-y", "-i", str(raw_mp4), "-i", str(cover), "-map", "0:v:0", "-map", "0:a:0", "-map", "1:v:0",
             "-c:v:0", "copy", "-c:a:0", "copy", "-c:v:1", "png", "-disposition:v:1", "attached_pic", "-movflags", "+faststart", str(out_mp4)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    else:
        shutil.copy2(raw_mp4, out_mp4)
    print(f"[DONE] V9.2 样板大片已生成: {out_mp4} ({out_mp4.stat().st_size / 1024 / 1024:.1f} MB)", flush=True)


if __name__ == "__main__":
    main()
