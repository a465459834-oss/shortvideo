#!/usr/bin/env python3
"""
07_render_jh_sample_v3.py
《时空多米诺》V9.3 Johnny Harris 电影级非线性动效样板大片（针对用户微调意见精准升级）：
  1) 彻底消灭匀速移动：全面引入 After Effects 级物理缓动曲线：
     - ease_out_back（弹性过冲回拉：拍立得/对比卡/报纸砸落自带微弹与惯性）
     - ease_out_expo / ease_in_expo（急停急启甩动进退场）
     - 砸落瞬间 3 帧轻微镜头震动（Micro Camera Shake）
  2) 新增物理碎纸爆裂退场（Paper-Shatter Burst）与撕纸划像转场（Torn-Paper Rip Wipe）：
     - Shot 1 报纸结尾炸裂为 18 块旋转飞散的复古纸片揭示动态 3D 地图
     - Shot 2 工程草图与 1903 拍立得在豁口失控瞬间碎裂飞散
     - Shot 3 干涸河床拍立得与剖面急加速甩出画外
     - Shot 4a → 4b 采用真实锯齿撕纸横扫转场，红毛线证据墙弹射绷紧
  3) 彻底删掉嘈杂水流声（sfx_waterfall.ogg）：改用清脆实录翻纸 + 佳能 T50 机械快门 + 低沉交响大鼓闷响，人声与管弦乐极度通透！
  4) 顺手清零 2 处视觉微瑕：修复 S02 草图「✕」豆腐块（改为手绘红叉），放宽 S04b 对比卡右侧留白（1,350 km² 绝不贴边）。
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
PREV_WORK_DIR = PROJECT_ROOT / "data" / "episodes" / "ep03_salton_sea" / "_v9_jh_sample_v2"
WORK_DIR = PROJECT_ROOT / "data" / "episodes" / "ep03_salton_sea" / "_v9_jh_sample_v3"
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


# =============================================================================
# After Effects 级非线性缓动曲线库（彻底告别匀速！）
# =============================================================================
def clamp01(x: float) -> float:
    return 0.0 if x <= 0.0 else (1.0 if x >= 1.0 else x)


def ease_out_expo(t: float) -> float:
    t = clamp01(t)
    return 1.0 if t >= 1.0 else 1.0 - (2.0 ** (-10.0 * t))


def ease_in_expo(t: float) -> float:
    t = clamp01(t)
    return 0.0 if t <= 0.0 else (2.0 ** (10.0 * (t - 1.0)))


def ease_out_back(t: float, s: float = 1.65) -> float:
    """带物理过冲回弹的弹性进场曲线！"""
    t = clamp01(t)
    t -= 1.0
    return 1.0 + t * t * ((s + 1.0) * t + s)


def ease_in_back(t: float, s: float = 1.5) -> float:
    """蓄力回拉再加速甩出的退场曲线！"""
    t = clamp01(t)
    return t * t * ((s + 1.0) * t - s)


def ease_out_quint(t: float) -> float:
    t = clamp01(t)
    return 1.0 - (1.0 - t) ** 5


SHOTS_SPEC: List[Dict[str, Any]] = [
    {"id": "s01_newspaper_desk", "text": "一九零五年二月，|加州报纸突然爆出一条离奇头条——", "rate": "+18%", "pitch": "-5Hz", "pre": 0.16, "post": 0.08},
    {"id": "s02_live_breach_cut", "text": "滚滚奔涌的科罗拉多河，|竟顺着一道三米宽的无闸豁口凭空消失！", "rate": "+19%", "pitch": "-4Hz", "pre": 0.05, "post": 0.08},
    {"id": "s03_live_elevation_drop", "text": "整条大河顺着一百一十四米落差改道，|下游主河床彻底断流见底。", "rate": "+19%", "pitch": "-4Hz", "pre": 0.05, "post": 0.08},
    {"id": "s04_live_flood_and_trace", "text": "在最炙热的荒漠正中央，|硬生生灌出一千三百五十平方公里巨海，|比整个香港还要大！", "rate": "+20%", "pitch": "-3Hz", "pre": 0.05, "post": 0.08},
    {"id": "s05_evidence_board", "text": "整整倒灌十八个月，|这场人类史上最离谱的失控究竟如何收场？", "rate": "+18%", "pitch": "-5Hz", "pre": 0.05, "post": 0.35},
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
        # 直接复用 V9.2 已合成的干净配音 MP3 省时提速
        cached = PREV_WORK_DIR / "audio" / f"v92_{idx:02d}_{s['id']}.mp3"
        mp3 = audio_dir / f"v93_{idx:02d}_{s['id']}.mp3"
        if not mp3.exists():
            if cached.exists():
                shutil.copy2(cached, mp3)
            else:
                asyncio.run(_tts(s["text"], s["rate"], s["pitch"], mp3))
        sp = probe_mp3(mp3)
        dur = s["pre"] + sp + s["post"]
        item = dict(s)
        item.update(idx=idx, mp3=mp3, speech_sec=sp, duration_sec=dur, start_sec=cur, speech_start=cur + s["pre"], speech_end=cur + s["pre"] + sp, end_sec=cur + dur)
        cur += dur
        out.append(item)
    print(f"[TTS-V9.3] 样板总时长: {cur:.2f}s", flush=True)
    return out


# =============================================================================
# 碎纸爆裂退场引擎（Paper-Shatter Burst）+ 撕纸横扫转场（Torn-Paper Rip Wipe）
# =============================================================================
def prebuild_paper_shards(img: Image.Image, cols: int = 4, rows: int = 5, seed: int = 1905) -> List[Dict[str, Any]]:
    """将一张复古报纸或卡片切割成 cols×rows 块不规则锯齿碎纸片，赋予各自独立的爆裂初速度、角速度与重力！"""
    rng = np.random.default_rng(seed)
    iw, ih = img.size
    cw, ch = iw // cols, ih // rows
    shards = []
    for r in range(rows):
        for c in range(cols):
            x0, y0 = c * cw, r * ch
            x1 = iw if c == cols - 1 else (c + 1) * cw
            y1 = ih if r == rows - 1 else (r + 1) * ch
            piece = img.crop((x0, y0, x1, y1)).convert("RGBA")
            # 给每块碎片边缘做轻微斜角裁切感，避免呆板正矩形网格
            pw, ph = piece.size
            mask = Image.new("L", (pw, ph), 0)
            md = ImageDraw.Draw(mask)
            pad_l = int(rng.integers(0, max(2, pw // 10)))
            pad_r = int(rng.integers(0, max(2, pw // 10)))
            pad_t = int(rng.integers(0, max(2, ph // 10)))
            pad_b = int(rng.integers(0, max(2, ph // 10)))
            md.polygon([(pad_l, pad_t), (pw - pad_r, 0), (pw, ph - pad_b), (0, ph - pad_t // 2)], fill=255)
            # 与原 alpha 取交集
            orig_a = piece.split()[3]
            piece.putalpha(ImageChops.darker(orig_a, mask))

            # 从中心向外放射爆裂速度向量
            rel_x = (x0 + pw * 0.5) - iw * 0.5
            rel_y = (y0 + ph * 0.5) - ih * 0.5
            dist = max(40.0, math.hypot(rel_x, rel_y))
            speed = float(rng.uniform(420.0, 980.0))
            vx = (rel_x / dist) * speed + float(rng.uniform(-140, 140))
            vy = (rel_y / dist) * speed - float(rng.uniform(120, 380))
            spin = float(rng.uniform(-240.0, 240.0))
            shards.append({
                "img": piece,
                "ox": rel_x,
                "oy": rel_y,
                "vx": vx,
                "vy": vy,
                "spin": spin,
                "delay": float(rng.uniform(0.0, 0.14)),
            })
    return shards


def draw_shatter_burst(canvas: Image.Image, shards: List[Dict[str, Any]], center: Tuple[int, int], base_angle: float, base_scale: float, p01: float) -> None:
    """按非线性的重力+爆裂曲线将纸片炸裂飞散，同时渐隐消散。"""
    p = clamp01(p01)
    rad = math.radians(-base_angle)
    ca, sa = math.cos(rad), math.sin(rad)
    for sh in shards:
        lp = clamp01((p - sh["delay"]) / max(0.2, 1.0 - sh["delay"]))
        # 急加速飞散（ease_in_expo 混合二次重力抛物线）
        t_fly = lp ** 1.45
        rx = sh["ox"] * base_scale
        ry = sh["oy"] * base_scale
        wx = center[0] + rx * ca - ry * sa + sh["vx"] * t_fly
        wy = center[1] + rx * sa + ry * ca + sh["vy"] * t_fly + 520.0 * (t_fly ** 2)
        ang = base_angle + sh["spin"] * t_fly
        sc = base_scale * (1.0 + 0.18 * t_fly)
        alpha_mul = max(0.0, 1.0 - (lp ** 1.8))
        if alpha_mul <= 0.03:
            continue
        piece = sh["img"]
        if abs(sc - 1.0) > 0.02:
            piece = piece.resize((max(4, int(piece.width * sc)), max(4, int(piece.height * sc))), Image.Resampling.BILINEAR)
        rot = piece.rotate(ang, resample=Image.Resampling.BILINEAR, expand=True)
        if alpha_mul < 0.99:
            a = rot.split()[3].point(lambda v: int(v * alpha_mul))
            rot.putalpha(a)
        canvas.alpha_composite(rot, (int(wx - rot.width // 2), int(wy - rot.height // 2)))


def apply_torn_paper_wipe(bg_old: Image.Image, bg_new: Image.Image, p01: float) -> Image.Image:
    """锯齿撕纸横向急扫转场（带真实白纸撕边与暗影！）。"""
    e = ease_out_expo(p01)
    cut_x = int(W * e)
    out = bg_old.copy().convert("RGBA")
    if cut_x <= 4:
        return out
    if cut_x >= W - 4:
        return bg_new.copy().convert("RGBA")

    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    edge_pts = []
    for y in range(0, H + 24, 24):
        jag = int(26 * math.sin(y * 0.032) + 14 * math.cos(y * 0.095))
        edge_pts.append((max(0, min(W, cut_x + jag)), y))
    poly = [(0, 0)] + edge_pts + [(0, H)]
    md.polygon(poly, fill=255)

    # 白色手撕纸边厚感 + 投影
    rim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rim)
    shad_pts = [(x + 14, y) for x, y in edge_pts]
    rd.line(shad_pts, fill=(0, 0, 0, 145), width=22)
    rd.line(edge_pts, fill=(244, 238, 224, 250), width=14)

    new_masked = bg_new.copy().convert("RGBA")
    new_masked.putalpha(mask)
    out.alpha_composite(rim)
    out.alpha_composite(new_masked)
    return out


# =============================================================================
# 基础视觉资产工厂（复用 V9.2 动态 3D 羊皮纸序列 + 修复 ✕ 与对比卡右边距）
# =============================================================================
def get_or_extract_3d_seq(src_mp4: Path, seq_name: str, n_frames: int, ffmpeg_exe: str) -> List[Path]:
    prev_dir = PREV_WORK_DIR / seq_name
    if prev_dir.exists():
        cached = sorted(prev_dir.glob("m_*.jpg"))
        if len(cached) >= max(20, int(n_frames * 0.8)):
            return cached
    out_dir = WORK_DIR / seq_name
    shutil.rmtree(out_dir, ignore_errors=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    res = subprocess.run([ffmpeg_exe, "-i", str(src_mp4)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", res.stderr)
    src_dur = (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) if m else 6.0
    vf = (
        f"fps={n_frames / max(0.5, src_dur):.4f},crop=1080:1420:0:400,scale={W}:{H}:flags=lanczos,"
        f"eq=saturation=0.45:contrast=1.22:brightness=0.03,colorbalance=rs=0.08:gs=0.03:bs=-0.10:rm=0.06:bm=-0.08"
    )
    subprocess.run([ffmpeg_exe, "-y", "-i", str(src_mp4), "-vf", vf, "-q:v", "3", str(out_dir / "m_%04d.jpg")], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return sorted(out_dir.glob("m_*.jpg"))


def make_grain_frames(count: int = 6) -> List[np.ndarray]:
    rng = np.random.default_rng(1905)
    return [np.repeat(np.repeat(rng.normal(0.0, 6.8, (H // 2, W // 2, 1)).astype(np.float32), 2, axis=0), 2, axis=1) for _ in range(count)]


def build_vignette_mask(strength: float = 0.42) -> np.ndarray:
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    return (np.clip((np.sqrt(xx * xx * 0.75 + yy * yy * 0.85) - 0.46) / 0.85, 0.0, 1.0) ** 1.7 * strength)[:, :, None]


def apply_film_grain(img_rgb: Image.Image, grain: np.ndarray, vig: np.ndarray) -> Image.Image:
    arr = np.asarray(img_rgb, dtype=np.float32)
    return Image.fromarray(np.clip(arr * (1.0 - vig) + grain, 0, 255).astype(np.uint8), mode="RGB")


def build_archival_desk() -> Image.Image:
    rng = np.random.default_rng(42)
    yy = np.linspace(-1.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, W, dtype=np.float32)[None, :]
    lamp = np.exp(-(xx * xx * 1.1 + (yy + 0.05) ** 2 * 1.35) * 1.15)
    wood = np.sin(yy * 140 + rng.normal(0, 0.25, (H, 1))) * 3.5 + rng.normal(0, 3.0, (H, W))
    arr = np.stack([np.clip(22 + lamp * 44 + wood, 0, 255), np.clip(18 + lamp * 35 + wood * 0.85, 0, 255), np.clip(14 + lamp * 24 + wood * 0.7, 0, 255)], axis=2)
    return Image.fromarray(arr.astype(np.uint8), mode="RGB")


def build_vintage_1905_newspaper() -> Tuple[Image.Image, Tuple[int, int, int, int], Tuple[int, int]]:
    nw, nh = 860, 1180
    rng = np.random.default_rng(190502)
    base = np.zeros((nh, nw, 3), dtype=np.float32)
    base[:, :, 0], base[:, :, 1], base[:, :, 2] = 236, 224, 198
    yy = np.linspace(-1, 1, nh, dtype=np.float32)[:, None, None]
    xx = np.linspace(-1, 1, nw, dtype=np.float32)[None, :, None]
    edge = np.clip((np.maximum(np.abs(xx), np.abs(yy)) - 0.72) / 0.28, 0, 1) * 28.0
    paper = Image.fromarray(np.clip(base + rng.normal(0, 6.0, (nh, nw, 1)) - edge, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")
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
    ImageDraw.Draw(mask).polygon([(0, nh)] + [(x, nh - int(14 + 10 * math.sin(x * 0.045) + 6 * math.cos(x * 0.13))) for x in range(0, nw + 16, 16)] + [(nw, nh)], fill=0)
    paper.putalpha(mask)
    return paper, hl_rect, yr_center


def make_polaroid(photo_path: Path, caption: str, pw: int = 470, ph: int = 330, sepia: bool = False, border_trim: float = 0.0, stamp: str = "") -> Image.Image:
    im = Image.open(photo_path).convert("RGB")
    if border_trim > 0:
        bx, by = int(im.width * border_trim), int(im.height * border_trim)
        im = im.crop((bx, by, im.width - bx, im.height - by))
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
        im = Image.fromarray(np.concatenate([np.clip(g * 1.07 + 12, 0, 255), np.clip(g * 0.96 + 6, 0, 255), np.clip(g * 0.80, 0, 255)], axis=2).astype(np.uint8), mode="RGB")

    cw, ch = pw + 40, ph + 104
    card = Image.new("RGBA", (cw, ch), (242, 236, 220, 255))
    card.paste(im.convert("RGBA"), (20, 20))
    d = ImageDraw.Draw(card)
    d.rectangle([20, 20, 20 + pw, 20 + ph], outline=(60, 50, 40, 150), width=2)
    f_cap = load_font(23, "bold")
    bc = d.textbbox((0, 0), caption, font=f_cap)
    d.text(((cw - (bc[2] - bc[0])) // 2, ph + 40), caption, fill=(28, 22, 16, 245), font=f_cap)
    if stamp:
        st = Image.new("RGBA", (220, 74), (0, 0, 0, 0))
        sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([4, 4, 214, 68], radius=6, outline=(198, 28, 24, 225), width=5)
        fs = load_font(34, "bold")
        bs = sd.textbbox((0, 0), stamp, font=fs)
        sd.text(((218 - (bs[2] - bs[0])) // 2, 14), stamp, fill=(198, 28, 24, 230), font=fs)
        st = st.rotate(14, resample=Image.Resampling.BICUBIC, expand=True)
        card.alpha_composite(st, (cw - st.width - 26, ph - st.height + 10))
    px, py = cw // 2, 18
    d.ellipse([px - 11, py - 9, px + 15, py + 17], fill=(0, 0, 0, 95))
    d.ellipse([px - 13, py - 13, px + 13, py + 13], fill=(205, 32, 28, 255), outline=(255, 215, 205, 220), width=2)
    return card


def paste_shadowed(canvas: Image.Image, fg: Image.Image, center: Tuple[int, int], angle: float, scale: float = 1.0, offset=(20, 26)) -> Tuple[int, int]:
    if abs(scale - 1.0) > 0.004:
        fg = fg.resize((max(8, int(fg.width * scale)), max(8, int(fg.height * scale))), Image.Resampling.BICUBIC)
    rot = fg.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)
    alpha = rot.split()[3]
    sw, sh = max(4, rot.width // 4), max(4, rot.height // 4)
    shad_s = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    shad_s.paste((0, 0, 0, 155), (0, 0), alpha.resize((sw, sh), Image.Resampling.BILINEAR))
    shad = shad_s.filter(ImageFilter.GaussianBlur(5)).resize(rot.size, Image.Resampling.BILINEAR)
    x, y = center[0] - rot.width // 2, center[1] - rot.height // 2
    canvas.alpha_composite(shad, (x + offset[0], y + offset[1]))
    canvas.alpha_composite(rot, (x, y))
    rad = math.radians(-angle)
    dy = -(fg.height * 0.5 - 18 * scale)
    return (int(center[0] - dy * math.sin(rad)), int(center[1] + dy * math.cos(rad)))


def draw_editorial_title(canvas: Image.Image, text: str, y: int, size: int, fill=(252, 248, 238, 255), underline: bool = False, alpha: float = 1.0, y_shift: int = 0) -> None:
    if alpha <= 0.02:
        return
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    f = load_font(size, "bold")
    bb = d.textbbox((0, 0), text, font=f)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    x = (W - tw) // 2
    yy = y + y_shift
    a_s, a_f = int(210 * alpha), int(fill[3] * alpha)
    for dx, dy in [(-2, -2), (2, -2), (-2, 2), (2, 2), (0, 6), (4, 8)]:
        d.text((x + dx, yy + dy), text, fill=(0, 0, 0, a_s), font=f)
    d.text((x, yy), text, fill=(fill[0], fill[1], fill[2], a_f), font=f)
    if underline:
        d.rounded_rectangle([x - 8, yy + th + 14, x + tw + 8, yy + th + 24], radius=4, fill=(244, 196, 48, int(238 * alpha)))
    canvas.alpha_composite(ov)


def draw_hand_circle(draw: ImageDraw.ImageDraw, cx: int, cy: int, rx: int, ry: int, p01: float, color=(208, 34, 28, 235), width: int = 7) -> None:
    steps = max(2, int(48 * ease_out_expo(p01)))
    pts = [(cx + math.cos(-math.pi * 0.5 + (i / 48.0) * math.pi * 2.08) * rx * (1 + 0.04 * math.sin(i * 0.4)),
            cy + math.sin(-math.pi * 0.5 + (i / 48.0) * math.pi * 2.08) * ry * (1 + 0.04 * math.sin(i * 0.4))) for i in range(steps + 1)]
    if len(pts) >= 2:
        draw.line(pts, fill=color, width=width, joint="curve")


def draw_hand_polyline(draw: ImageDraw.ImageDraw, pts: List[Tuple[int, int]], p01: float, color=(224, 36, 30, 245), width: int = 11) -> None:
    if p01 <= 0.01 or len(pts) < 2:
        return
    dense = []
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        for k in range(16):
            u = k / 16.0
            dense.append((x0 + (x1 - x0) * u + math.sin((i * 16 + k) * 0.8) * 2.5, y0 + (y1 - y0) * u + math.cos((i * 16 + k) * 0.7) * 2.5))
    dense.append(pts[-1])
    draw.line(dense[: max(2, int(len(dense) * ease_out_quint(p01)))], fill=color, width=width, joint="curve")


def draw_paper_cutout_breach_diagram(p01: float) -> Image.Image:
    """修复了 ✕ 豆腐块（改手绘红叉），并用非线性脉冲加速血流喷涌！"""
    cw, ch = 920, 340
    card = Image.new("RGBA", (cw, ch), (240, 232, 212, 248))
    d = ImageDraw.Draw(card)
    for gx in range(20, cw, 32):
        d.line([(gx, 0), (gx, ch)], fill=(180, 168, 145, 75), width=1)
    for gy in range(20, ch, 32):
        d.line([(0, gy), (cw, gy)], fill=(180, 168, 145, 75), width=1)
    d.rectangle([6, 6, cw - 6, ch - 6], outline=(55, 45, 34, 190), width=3)

    f_t, f_s = load_font(26, "bold"), load_font(20, "bold")
    d.text((28, 18), "1904–1905 工程草图 // 下墨西哥河堤偷挖豁口", fill=(32, 26, 20, 245), font=f_t)
    d.line([(28, 56), (cw - 28, 56)], fill=(55, 45, 34, 150), width=2)

    d.rounded_rectangle([34, 82, 270, 290], radius=6, fill=(38, 108, 132, 225), outline=(24, 58, 72, 255), width=3)
    d.text((68, 162), "科罗拉多河", fill=(250, 246, 236, 255), font=f_t)
    d.text((78, 200), "春汛暴涨", fill=(255, 224, 112, 255), font=f_s)

    # 上方淤死主水闸（手绘大红叉，绝无豆腐块！）
    d.rectangle([270, 96, 480, 148], fill=(120, 102, 82, 210), outline=(50, 40, 30, 230), width=2)
    d.text((288, 108), "主闸：泥沙淤死", fill=(255, 235, 210, 255), font=f_s)
    d.line([(446, 108), (468, 134)], fill=(215, 36, 30, 255), width=5)
    d.line([(468, 108), (446, 134)], fill=(215, 36, 30, 255), width=5)

    d.rectangle([270, 192, 340, 262], fill=(205, 34, 28, 225))
    d.text((274, 268), "3m 无闸口!", fill=(195, 28, 24, 255), font=f_s)

    surge_len = int(500 * ease_out_expo(p01 * 1.15))
    if surge_len > 15:
        d.rounded_rectangle([340, 202, 340 + surge_len, 252], radius=8, fill=(26, 138, 156, 220))
        for k in range(4):
            ap = ((p01 * 2.6 + k * 0.25) % 1.0)
            ax = 365 + int(ap * max(30, surge_len - 50))
            d.polygon([(ax + 24, 227), (ax, 212), (ax, 242)], fill=(255, 232, 120, 245))
    if p01 > 0.35:
        d.text((595, 156), "100% 河水失控倒灌", fill=(195, 28, 24, 255), font=f_t)
        d.text((625, 268), "直扑加州荒漠盆地", fill=(32, 26, 20, 240), font=f_s)
    return card


def draw_paper_elevation_strip(p01: float) -> Image.Image:
    cw, ch = 920, 320
    card = Image.new("RGBA", (cw, ch), (242, 234, 215, 246))
    d = ImageDraw.Draw(card)
    for gx in range(20, cw, 32):
        d.line([(gx, 0), (gx, ch)], fill=(180, 168, 145, 72), width=1)
    for gy in range(20, ch, 32):
        d.line([(0, gy), (cw, gy)], fill=(180, 168, 145, 72), width=1)
    d.rectangle([6, 6, cw - 6, ch - 6], outline=(55, 45, 34, 190), width=3)

    f_t, f_s = load_font(25, "bold"), load_font(20, "bold")
    d.text((28, 16), "地形纵剖面 // 114 米致命海拔滑梯", fill=(32, 26, 20, 245), font=f_t)
    for x in range(30, cw - 30, 22):
        d.line([(x, 148), (x + 12, 148)], fill=(90, 102, 118, 185), width=2)
    d.text((34, 118), "海平面 0m", fill=(82, 92, 106, 230), font=f_s)

    d.polygon([(30, 102), (240, 102), (610, 266), (885, 266), (885, 305), (30, 305)], fill=(168, 146, 112, 195), outline=(65, 52, 38, 225))
    ep = ease_out_expo(p01 * 1.15)
    cur_x = int(240 + 370 * ep)
    cur_y = int(102 + 164 * ep)
    d.line([(240, 96), (cur_x, cur_y - 6)], fill=(205, 32, 26, 245), width=9)
    d.ellipse([cur_x - 10, cur_y - 16, cur_x + 10, cur_y + 4], fill=(205, 32, 26, 255))

    d.text((40, 62), "科罗拉多河 +30m", fill=(22, 86, 112, 255), font=f_t)
    if p01 > 0.25:
        d.text((595, 222), "索尔顿盆地 -84m", fill=(195, 28, 24, 255), font=f_t)
        d.text((385, 148), "落差 114m", fill=(195, 28, 24, 255), font=f_t)
    return card


def draw_hongkong_compare_card(p01: float) -> Image.Image:
    """放宽右侧留白（1,350 km² 距右边框 >55px），进度条采用 ease_out_expo 非线性急冲！"""
    cw, ch = 900, 270
    card = Image.new("RGBA", (cw, ch), (242, 235, 218, 246))
    d = ImageDraw.Draw(card)
    d.rectangle([6, 6, cw - 6, ch - 6], outline=(48, 38, 28, 200), width=3)
    f_t, f_s = load_font(28, "bold"), load_font(24, "bold")
    d.text((32, 20), "实测峰值面积对比（1907 年）", fill=(30, 24, 18, 245), font=f_t)
    d.line([(32, 62), (cw - 32, 62)], fill=(120, 108, 92, 160), width=2)

    p = ease_out_expo(p01 * 1.15)
    d.text((34, 92), "香港陆地面积", fill=(65, 56, 46, 245), font=f_s)
    w_hk = int(370 * p)
    d.rounded_rectangle([235, 94, 235 + max(10, w_hk), 130], radius=5, fill=(96, 110, 126, 220))
    d.text((250 + w_hk, 92), "1,108 km²", fill=(45, 52, 62, 255), font=f_s)

    d.text((34, 166), "索尔顿海峰值", fill=(195, 28, 24, 255), font=f_s)
    w_ss = int(455 * p)
    d.rounded_rectangle([235, 168, 235 + max(10, w_ss), 204], radius=5, fill=(208, 34, 28, 238))
    d.text((250 + w_ss, 166), "1,350 km²", fill=(195, 28, 24, 255), font=f_s)
    return card


def affine_fullbleed(im: Image.Image, focus: Tuple[float, float], zoom: float) -> Image.Image:
    iw, ih = im.size
    base = max(W / iw, H / ih) * zoom
    vis_w, vis_h = W / base, H / base
    cx = max(vis_w * 0.5, min(iw - vis_w * 0.5, iw * focus[0]))
    cy = max(vis_h * 0.5, min(ih - vis_h * 0.5, ih * focus[1]))
    return im.transform((W, H), Image.Transform.AFFINE, (vis_w / W, 0.0, cx - vis_w * 0.5, 0.0, vis_h / H, cy - vis_h * 0.5), resample=Image.Resampling.BICUBIC)


# =============================================================================
# 主视觉渲染管线（非线性物理缓动 + 碎纸爆裂退场 + 锯齿撕纸转场）
# =============================================================================
def render_v93_visuals(beats: List[Dict[str, Any]], ffmpeg_exe: str) -> Path:
    frames_dir = WORK_DIR / "frames"
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    n_s2 = max(30, int(round(beats[1]["duration_sec"] * FPS)))
    n_s3 = max(30, int(round(beats[2]["duration_sec"] * FPS)))
    n_s4_map = max(30, int(round(beats[3]["duration_sec"] * 0.42 * FPS)))

    map_s2_seq = get_or_extract_3d_seq(SHOTS_3D_DIR / "shot_03_railroad_battle.mp4", "seq_s2", n_s2, ffmpeg_exe)
    map_s3_seq = get_or_extract_3d_seq(SHOTS_3D_DIR / "shot_01_elevation_trap.mp4", "seq_s3", n_s3, ffmpeg_exe)
    map_s4_seq = get_or_extract_3d_seq(SHOTS_3D_DIR / "shot_02_basin_flooding.mp4", "seq_s4", n_s4_map, ffmpeg_exe)

    grains = make_grain_frames(6)
    vig = build_vignette_mask(0.42)
    desk_bg = build_archival_desk()
    newspaper_base, hl_rect, yr_pos = build_vintage_1905_newspaper()

    # 预生成带完整荧光高亮 + 红圈的报纸终态，供 Shot 1 结尾（u > 0.84）碎纸爆裂退场！
    np_final = newspaper_base.copy()
    x0, y0, x1, y1 = hl_rect
    hl_full = Image.new("RGB", np_final.size, (255, 255, 255))
    ImageDraw.Draw(hl_full).rounded_rectangle([x0, y0, x1, y1], radius=8, fill=(255, 224, 72))
    np_final_rgb = ImageChops.multiply(np_final.convert("RGB"), hl_full)
    np_final_rgb.putalpha(np_final.split()[3])
    draw_hand_circle(ImageDraw.Draw(np_final_rgb), yr_pos[0], yr_pos[1], 66, 26, 1.0, color=(205, 28, 24, 240), width=6)
    newspaper_shards = prebuild_paper_shards(np_final_rgb, cols=4, rows=5, seed=1905)

    pol_1903 = make_polaroid(EP_ASSETS / "08_canal_break_1903.jpg", "1903 · 主引水渠泥沙淤塞", pw=450, ph=310, sepia=True, border_trim=0.06, stamp="主闸淤死")
    pol_1903_shards = prebuild_paper_shards(pol_1903, cols=4, rows=3, seed=1903)
    breach_final_shards = prebuild_paper_shards(draw_paper_cutout_breach_diagram(1.0), cols=5, rows=3, seed=1904)

    pol_1905_dry = make_polaroid(EP_ASSETS / "02_intake_1905.jpg", "1905 · 下游主河床彻底断流", pw=470, ph=330, sepia=True, stamp="断流见底")
    pol_salt = make_polaroid(EP_ASSETS / "04_salty_beach.jpg", "湖岸厚盐结晶 · 比海水咸 50%", pw=430, ph=285)
    pol_ruins = make_polaroid(EP_ASSETS / "10_marina_boat.jpg", "昔日游艇码头沦为废墟", pw=430, ph=285)
    pol_train_teaser = make_polaroid(EP_ASSETS / "cover_art_raw.jpg", "1906 火车木桥昼夜抛石堵河？", pw=460, ph=300, stamp="下回拆解")

    im_aerial = ImageEnhance.Contrast(Image.open(EP_ASSETS / "03_aerial_south.jpg").convert("RGB")).enhance(1.16)
    aerial_fixed = affine_fullbleed(im_aerial, (0.36, 0.46), 1.06).convert("RGBA")
    lake_shoreline_pts = [
        (16, 420), (240, 412), (445, 456), (735, 474), (998, 514),
        (1018, 562), (830, 608), (545, 662), (285, 700), (62, 678), (16, 420),
    ]

    total_sec = beats[-1]["end_sec"]
    total_frames = int(round(total_sec * FPS))
    print(f"[VISUAL-V9.3] 开始渲染 {total_frames} 帧非线性缓动 + 碎纸爆裂样板大片...", flush=True)

    for fi in range(total_frames):
        t_sec = fi / float(FPS)
        grain = grains[(fi // 2) % len(grains)]
        cur_b = beats[-1]
        for b in beats:
            if b["start_sec"] <= t_sec < b["end_sec"]:
                cur_b = b
                break
        u = clamp01((t_sec - cur_b["start_sec"]) / max(0.01, cur_b["duration_sec"]))
        u_step = math.floor(u * 36.0) / 36.0
        sid = cur_b["id"]

        if sid == "s01_newspaper_desk":
            # 1–3.8s 弹性砸桌 + 乘算黄荧光笔 + 红圈；结尾 0.84–1.00s 碎纸爆裂飞散退场露出动态 3D 地图！
            if u < 0.84:
                canvas = desk_bg.copy().convert("RGBA")
                eb = ease_out_back(u / 0.22, s=1.55)
                scale = 1.24 - 0.22 * eb + ease_out_quint(u) * 0.04
                ang = -11.0 + 7.8 * eb
                cy = int(1090 + (1.0 - eb) * 360)

                np_copy = newspaper_base.copy()
                hl_p = ease_out_expo((u_step - 0.22) / 0.36)
                if hl_p > 0.01:
                    rgb_base = np_copy.convert("RGB")
                    hl_layer = Image.new("RGB", rgb_base.size, (255, 255, 255))
                    ImageDraw.Draw(hl_layer).rounded_rectangle([x0, y0, max(x0 + 4, int(x0 + (x1 - x0) * hl_p)), y1], radius=8, fill=(255, 224, 72))
                    multiplied = ImageChops.multiply(rgb_base, hl_layer)
                    multiplied.putalpha(np_copy.split()[3])
                    np_copy = multiplied
                circ_p = clamp01((u_step - 0.40) / 0.28)
                if circ_p > 0.01:
                    draw_hand_circle(ImageDraw.Draw(np_copy), yr_pos[0], yr_pos[1], 66, 26, circ_p, color=(205, 28, 24, 240), width=6)

                paste_shadowed(canvas, np_copy, (W // 2, cy), ang, scale=scale)
                t_in = ease_out_expo(u / 0.20)
                draw_editorial_title(canvas, "1905 年 2 月 · 加州头条", 268, 56, fill=(245, 208, 86, 255), alpha=t_in, y_shift=int((1 - t_in) * 24))
                t2 = ease_out_expo((u - 0.12) / 0.20)
                draw_editorial_title(canvas, "一条大河凭空消失", 350, 86, fill=(255, 252, 242, 255), underline=True, alpha=t2, y_shift=int((1 - t2) * 32))
            else:
                # 0.84–1.00：报纸猛然粉碎爆裂为 20 块旋转飞散纸片，底层自然透出 Shot 2 动态 3D 卫星地图！
                sp = clamp01((u - 0.84) / 0.16)
                map_peek = Image.open(map_s2_seq[0]).convert("RGBA")
                canvas = Image.blend(desk_bg.convert("RGBA"), map_peek, ease_out_expo(sp))
                draw_shatter_burst(canvas, newspaper_shards, (W // 2, 1090), -3.2, 1.06, sp)
                draw_editorial_title(canvas, "一条大河凭空消失", 350, 86, fill=(255, 252, 242, 255), underline=True, alpha=max(0.0, 1.0 - sp * 1.4))

        elif sid == "s02_live_breach_cut":
            idx_m = min(len(map_s2_seq) - 1, int(u * (len(map_s2_seq) - 1)))
            canvas = Image.open(map_s2_seq[idx_m]).convert("RGBA")
            top_g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            td = ImageDraw.Draw(top_g)
            for y in range(490):
                td.line([(0, y), (W, y)], fill=(12, 10, 8, int(175 * (1 - y / 490.0) ** 1.35)))
            canvas.alpha_composite(top_g)

            if u < 0.85:
                # 弹性过冲甩入 1903 拍立得（ease_out_back，非匀速！）
                if u > 0.05:
                    e1 = ease_out_back((u - 0.05) / 0.16, s=1.8)
                    cx1 = int(-280 + (345 + 280) * e1)
                    ang1 = -12.0 + 7.8 * clamp01((u - 0.05) / 0.18)
                    paste_shadowed(canvas, pol_1903, (cx1, 760), angle=ang1, scale=0.96)
                # 底部工程草图以弹性过冲急弹升起
                if u > 0.30:
                    e2 = ease_out_back((u - 0.30) / 0.16, s=1.6)
                    diag = draw_paper_cutout_breach_diagram(clamp01((u - 0.30) / 0.52))
                    cy2 = int(1620 - (1620 - 1175) * e2)
                    paste_shadowed(canvas, diag, (W // 2, cy2), angle=1.4, scale=0.98)
            else:
                # 0.85–1.00：决口失控瞬间，拍立得与工程草图同步粉碎爆裂飞散！
                sp = clamp01((u - 0.85) / 0.15)
                draw_shatter_burst(canvas, pol_1903_shards, (345, 760), -4.2, 0.96, sp)
                draw_shatter_burst(canvas, breach_final_shards, (W // 2, 1175), 1.4, 0.98, sp)

            t1 = ease_out_expo(u / 0.16)
            t_out = 1.0 if u < 0.86 else max(0.0, 1.0 - (u - 0.86) / 0.14)
            draw_editorial_title(canvas, "罪魁祸首", 245, 50, fill=(245, 208, 86, 255), alpha=t1 * t_out, y_shift=int((1 - t1) * 20))
            t2 = ease_out_expo((u - 0.06) / 0.18)
            draw_editorial_title(canvas, "一道 3 米宽的无闸豁口", 316, 76, fill=(255, 252, 242, 255), underline=True, alpha=t2 * t_out, y_shift=int((1 - t2) * 28))

        elif sid == "s03_live_elevation_drop":
            idx_m = min(len(map_s3_seq) - 1, int(u * (len(map_s3_seq) - 1)))
            canvas = Image.open(map_s3_seq[idx_m]).convert("RGBA")
            top_g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            td = ImageDraw.Draw(top_g)
            for y in range(470):
                td.line([(0, y), (W, y)], fill=(12, 10, 8, int(170 * (1 - y / 470.0) ** 1.35)))
            canvas.alpha_composite(top_g)

            # 0.86–1.00 急加速蓄力甩出退场（ease_in_back！）
            exit_p = ease_in_back((u - 0.86) / 0.14, s=1.4) if u > 0.86 else 0.0
            exit_dx = int(-1200 * exit_p)

            if u > 0.05:
                e_el = ease_out_back((u - 0.05) / 0.16, s=1.6)
                el_card = draw_paper_elevation_strip(clamp01((u - 0.05) / 0.48))
                cy_el = int(1580 - (1580 - 1190) * e_el)
                paste_shadowed(canvas, el_card, (W // 2 + exit_dx, cy_el), angle=-1.2 - exit_p * 8.0, scale=0.98)

            # 0.42 起：1905 干涸河床拍立得弹性重砸（scale 1.48 → 0.94 → 0.98 + 砸落微震！）
            if u > 0.42:
                ep = ease_out_back((u - 0.42) / 0.16, s=1.9)
                sc = 1.42 - 0.44 * ep
                paste_shadowed(canvas, pol_1905_dry, (725 - exit_dx, 765), angle=4.6 + exit_p * 10.0, scale=max(0.5, sc))
                # 砸落瞬间 4 帧微小镜头震动
                if 0.48 <= u <= 0.54:
                    sx = int(math.sin(fi * 2.8) * 7)
                    sy = int(math.cos(fi * 3.1) * 5)
                    canvas = ImageChops.offset(canvas, sx, sy)

            t1 = ease_out_expo(u / 0.16)
            draw_editorial_title(canvas, "114 米致命海拔落差", 268, 76, fill=(255, 250, 238, 255), underline=True, alpha=t1 * (1.0 - max(0.0, exit_p)), y_shift=int((1 - t1) * 26))

        elif sid == "s04_live_flood_and_trace":
            # 前 40% 动态 3D 羊皮纸洪水扩张；0.40–0.49 锯齿撕纸横扫转场切入高空实拍！
            if u < 0.40:
                lu = u / 0.40
                idx_m = min(len(map_s4_seq) - 1, int(lu * (len(map_s4_seq) - 1)))
                canvas = Image.open(map_s4_seq[idx_m]).convert("RGBA")
                top_g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                td = ImageDraw.Draw(top_g)
                for y in range(520):
                    td.line([(0, y), (W, y)], fill=(12, 10, 8, int(175 * (1 - y / 520.0) ** 1.35)))
                canvas.alpha_composite(top_g)
                num = int(round(1350 * ease_out_quint(lu)))
                draw_editorial_title(canvas, "荒漠中央疯狂蓄水", 252, 54, fill=(245, 208, 86, 255), alpha=ease_out_expo(lu / 0.18))
                draw_editorial_title(canvas, f"{num:,} 平方公里", 332, 98, fill=(255, 252, 242, 255), underline=True, alpha=1.0)
            else:
                lu = (u - 0.40) / 0.60
                lu_step = math.floor(lu * 24.0) / 24.0
                new_view = aerial_fixed.copy()
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                d = ImageDraw.Draw(ov)
                for y in range(420):
                    d.line([(0, y), (W, y)], fill=(10, 12, 16, int(155 * (1 - y / 420.0) ** 1.35)))
                if lu > 0.12:
                    draw_hand_polyline(d, lake_shoreline_pts, clamp01((lu_step - 0.12) / 0.44), color=(226, 36, 30, 248), width=11)
                new_view.alpha_composite(ov)

                # 香港对比卡：弹性过冲滑入，0.88–1.00 急加速向下滑出退场
                if lu > 0.24:
                    e_in = ease_out_back((lu - 0.24) / 0.18, s=1.7)
                    e_out = ease_in_expo((lu - 0.88) / 0.12) if lu > 0.88 else 0.0
                    hk_card = draw_hongkong_compare_card(clamp01((lu - 0.24) / 0.45))
                    cy_hk = int(1620 - (1620 - 1175) * e_in + 560 * e_out)
                    paste_shadowed(new_view, hk_card, (W // 2, cy_hk), angle=-1.6, scale=0.98)

                t_h = ease_out_expo((lu - 0.06) / 0.16)
                draw_editorial_title(new_view, "1,350 平方公里 · 比香港还大", 252, 68, fill=(255, 218, 84, 255), underline=True, alpha=t_h, y_shift=int((1 - t_h) * 24))

                if lu < 0.15:
                    # 锯齿撕纸急扫揭示高空航拍！
                    old_last = Image.open(map_s4_seq[-1]).convert("RGBA")
                    canvas = apply_torn_paper_wipe(old_last, new_view, lu / 0.15)
                else:
                    canvas = new_view

        else:
            # Shot 5：暗胡桃木桌面「3 拍立得弹性重砸 + 动态弹射红毛线证据墙」！
            canvas = desk_bg.copy().convert("RGBA")
            bg_d = ImageDraw.Draw(canvas)
            for gx in range(90, W, 120):
                bg_d.line([(gx, 0), (gx, H)], fill=(212, 175, 55, 22), width=1)
            for gy in range(120, H, 120):
                bg_d.line([(0, gy), (W, gy)], fill=(212, 175, 55, 22), width=1)

            pins = []
            # 每张拍立得均用 ease_out_back 弹性砸桌 + 旋转定格！
            if u >= 0.04:
                eb = ease_out_back((u - 0.04) / 0.14, s=1.85)
                pins.append(paste_shadowed(canvas, pol_salt, (315, 725), angle=-13.0 + 7.2 * clamp01((u - 0.04) / 0.14), scale=max(0.5, 1.32 - 0.34 * eb)))
            if u >= 0.28:
                eb = ease_out_back((u - 0.28) / 0.14, s=1.85)
                pins.append(paste_shadowed(canvas, pol_ruins, (765, 865), angle=12.0 - 7.4 * clamp01((u - 0.28) / 0.14), scale=max(0.5, 1.32 - 0.34 * eb)))
            if u >= 0.52:
                eb = ease_out_back((u - 0.52) / 0.14, s=1.85)
                pins.append(paste_shadowed(canvas, pol_train_teaser, (485, 1185), angle=-9.0 + 6.8 * clamp01((u - 0.52) / 0.14), scale=max(0.5, 1.36 - 0.34 * eb)))

            # 鲜红刑侦毛线随下一枚拍立得砸落瞬间急射拉紧（ease_out_expo！）
            if len(pins) >= 2:
                yarn = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                yd = ImageDraw.Draw(yarn)
                yarn_starts = [0.32, 0.56]
                for k in range(len(pins) - 1):
                    yp = ease_out_expo((u - yarn_starts[k]) / 0.12)
                    if yp <= 0.02:
                        continue
                    (px0, py0), (px1, py1) = pins[k], pins[k + 1]
                    steps = max(2, int(20 * yp))
                    pts = [(px0 + (px1 - px0) * (s / 20.0), py0 + (py1 - py0) * (s / 20.0) + math.sin((s / 20.0) * math.pi) * 24) for s in range(steps + 1)]
                    yd.line(pts, fill=(212, 34, 28, 245), width=6, joint="curve")
                canvas.alpha_composite(yarn)

            t1 = ease_out_expo(u / 0.14)
            t2 = ease_out_expo((u - 0.16) / 0.16)
            draw_editorial_title(canvas, "失控倒灌 18 个月", 252, 82, fill=(255, 214, 74, 255), alpha=t1, y_shift=int((1 - t1) * 24))
            draw_editorial_title(canvas, "这场灾难究竟如何收场？", 362, 64, fill=(255, 252, 244, 255), underline=True, alpha=t2, y_shift=int((1 - t2) * 28))

        apply_film_grain(canvas.convert("RGB"), grain, vig).save(frames_dir / f"f_{fi + 1:05d}.jpg", quality=93)

    vid_nosound = WORK_DIR / "jh_v93_nosound.mp4"
    subprocess.run(
        [ffmpeg_exe, "-y", "-framerate", str(FPS), "-i", str(frames_dir / "f_%05d.jpg"), "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", str(vid_nosound)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    shutil.rmtree(frames_dir, ignore_errors=True)
    return vid_nosound


# =============================================================================
# 干净通透的真实管弦原声 + 物理实录 SFX（彻底删除嘈杂水流声！）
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


def mix_clean_soundtrack(beats: List[Dict[str, Any]], ffmpeg_exe: str, out_wav: Path) -> Path:
    total_sec = beats[-1]["end_sec"]
    n = int(math.ceil(total_sec * SR))
    mix = np.zeros((n, 2), dtype=np.float32)

    bgm = decode_audio(REAL_AUDIO_DIR / "bgm_ghost_dance.mp3", ffmpeg_exe, start_sec=10.0, dur_sec=total_sec + 1.0)[:n]
    if len(bgm) < n:
        bgm = np.pad(bgm, ((0, n - len(bgm)), (0, 0)))
    mix += apply_peaking_eq(bgm, 2700.0, 1.4, -5.5) * 0.42

    def place(fname: str, at_sec: float, gain: float, ss: float = 0.0, sd: float = 1.4, fi: float = 0.015, fo: float = 0.16) -> None:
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

    # Shot 1 报纸砸桌 + 结尾碎纸爆裂撕裂声
    place("sfx_page_turn.ogg", 0.08, 0.44, 0.2, 1.3, 0.01, 0.18)
    place("sfx_bass_drum.ogg", 0.12, 0.45, 0.0, 1.4, 0.005, 0.35)
    place("sfx_page_turn.ogg", beats[0]["start_sec"] + beats[0]["duration_sec"] * 0.84, 0.48, 0.1, 0.8, 0.005, 0.15)
    # Shot 2 彻底移除嘈杂瀑布水流声！改用清脆快门 + 工程纸张展开 + 结尾碎裂低鼓重音！
    place("sfx_shutter.ogg", beats[1]["start_sec"] + 0.30, 0.38, 0.0, 0.65, 0.005, 0.12)
    place("sfx_page_turn.ogg", beats[1]["start_sec"] + beats[1]["duration_sec"] * 0.30, 0.40, 0.3, 0.9, 0.01, 0.16)
    place("sfx_bass_drum.ogg", beats[1]["start_sec"] + beats[1]["duration_sec"] * 0.85, 0.42, 0.0, 1.1, 0.005, 0.35)
    place("sfx_page_turn.ogg", beats[1]["start_sec"] + beats[1]["duration_sec"] * 0.85, 0.42, 0.2, 0.7, 0.005, 0.14)
    # Shot 3 地形剖面弹入 + 1905 干涸河床拍立得砸落快门 + 甩出翻纸
    place("sfx_page_turn.ogg", beats[2]["start_sec"] + 0.25, 0.36, 0.4, 0.9, 0.01, 0.16)
    place("sfx_shutter.ogg", beats[2]["start_sec"] + beats[2]["duration_sec"] * 0.42, 0.42, 0.0, 0.65, 0.005, 0.12)
    place("sfx_bass_drum.ogg", beats[2]["start_sec"] + beats[2]["duration_sec"] * 0.46, 0.32, 0.0, 0.9, 0.005, 0.30)
    # Shot 4 锯齿撕纸转场 + 航拍揭晓大鼓 + 香港对比卡滑入
    place("sfx_page_turn.ogg", beats[3]["start_sec"] + beats[3]["duration_sec"] * 0.40, 0.46, 0.15, 0.8, 0.005, 0.15)
    place("sfx_bass_drum.ogg", beats[3]["start_sec"] + beats[3]["duration_sec"] * 0.42, 0.50, 0.0, 1.6, 0.005, 0.45)
    place("sfx_page_turn.ogg", beats[3]["start_sec"] + beats[3]["duration_sec"] * 0.54, 0.34, 0.3, 0.8, 0.01, 0.16)
    # Shot 5 证据墙 3 拍立得机械快门三连击
    for frac in (0.04, 0.28, 0.52):
        place("sfx_shutter.ogg", beats[4]["start_sec"] + beats[4]["duration_sec"] * frac, 0.42, 0.0, 0.65, 0.005, 0.12)
        place("sfx_page_turn.ogg", beats[4]["start_sec"] + beats[4]["duration_sec"] * frac + 0.05, 0.28, 0.5, 0.6, 0.01, 0.14)

    duck = np.full(n, 0.95, dtype=np.float32)
    for b in beats:
        duck[max(0, int((b["speech_start"] - 0.20) * SR)) : min(n, int((b["speech_end"] + 0.05) * SR))] = 0.54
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
    print(f"[AUDIO-V9.3] 零水流噪杂的纯净电影混音完成: {out_wav}", flush=True)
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
    vid_nosound = render_v93_visuals(beats, ff)
    bgm_wav = mix_clean_soundtrack(beats, ff, WORK_DIR / "clean_score_v93.wav")
    ass_path = WORK_DIR / "subtitles_v93.ass"
    build_ass(beats, ass_path)

    out_mp4 = OUTPUT_DIR / "ep03_v9_johnny_harris_v3_sample.mp4"
    raw_mp4 = WORK_DIR / "v93_raw.mp4"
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
    print(f"[DONE] V9.3 非线性动效+碎纸爆裂样板已生成: {out_mp4} ({out_mp4.stat().st_size / 1024 / 1024:.1f} MB)", flush=True)


if __name__ == "__main__":
    main()
