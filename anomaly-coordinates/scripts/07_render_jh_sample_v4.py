#!/usr/bin/env python3
"""
07_render_jh_sample_v4.py
《时空多米诺》V9.4 零 PPT 纯电影纪录片样板（针对用户反馈彻底脱胎换骨）：
  1) 镜 1 报纸转场：整页 1905 复古报纸沿锯齿中缝「左右生生撕成两半」飞出画外，直接露出底下飞行的纯净 3D 卫星地球！
  2) 彻底消除 PPT 感（0 张白色矩形草图/柱状图卡片！）：
     - 启用 100% 纯净无字 3D 卫星飞行底片（零旧黑框残留）
     - 所有高差线、箭头、大字直接绘于动态地球与满屏实景之上
     - 镜 4 废除香港柱状图卡片：直接把半透明金色「香港真实版图轮廓（1,108 km²）」空降叠落在航拍索尔顿海蓝色湖面内部，一眼震撼！
     - 镜 2/3/5 全面采用满屏 35mm 电影胶片推进 + 方向性动态模糊甩镜（Whip-Pan Motion Blur）+ 真实暖橙胶片烧灼漏光转场（Film Burn Light Leak）！
  3) 彻底移除火车图上的「下回拆解」错误印章，并在纯净原声配乐（无嘈杂水流声）+ 真实翻纸/快门/低音大鼓上精准卡点。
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
CLEAN_EARTH_DIR = PROJECT_ROOT / "output" / "ep03_clean_earth_plates"
PREV_AUDIO_DIR = PROJECT_ROOT / "data" / "episodes" / "ep03_salton_sea" / "_v9_jh_sample_v2" / "audio"
WORK_DIR = PROJECT_ROOT / "data" / "episodes" / "ep03_salton_sea" / "_v9_jh_sample_v4"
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


# 非线性电影缓动曲线
def clamp01(x: float) -> float:
    return 0.0 if x <= 0.0 else (1.0 if x >= 1.0 else x)


def ease_out_expo(t: float) -> float:
    t = clamp01(t)
    return 1.0 if t >= 1.0 else 1.0 - (2.0 ** (-10.0 * t))


def ease_in_expo(t: float) -> float:
    t = clamp01(t)
    return 0.0 if t <= 0.0 else (2.0 ** (10.0 * (t - 1.0)))


def ease_out_back(t: float, s: float = 1.65) -> float:
    t = clamp01(t) - 1.0
    return 1.0 + t * t * ((s + 1.0) * t + s)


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
        mp3 = audio_dir / f"v94_{idx:02d}_{s['id']}.mp3"
        cached = PREV_AUDIO_DIR / f"v92_{idx:02d}_{s['id']}.mp3"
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
    print(f"[TTS-V9.4] 电影样板总时长: {cur:.2f}s", flush=True)
    return out


# =============================================================================
# 1. 电影级转场工具：整页撕开两半、方向性甩镜动态模糊（Whip-Pan）、35mm 胶片烧灼漏光
# =============================================================================
def split_newspaper_into_two_torn_halves(img: Image.Image) -> Tuple[Image.Image, Image.Image]:
    """把整页 1905 报纸沿真实不规则锯齿中缝精准撕成左右两整半（带撕裂白纤维纸边）！"""
    iw, ih = img.size
    seam_x = []
    for y in range(0, ih + 16, 16):
        jag = int(28 * math.sin(y * 0.022 + 0.5) + 16 * math.cos(y * 0.068) + 8 * math.sin(y * 0.17))
        seam_x.append((iw // 2 + jag, y))

    mask_l = Image.new("L", (iw, ih), 0)
    ImageDraw.Draw(mask_l).polygon([(0, 0)] + seam_x + [(0, ih)], fill=255)
    mask_r = Image.new("L", (iw, ih), 0)
    ImageDraw.Draw(mask_r).polygon([(iw, 0)] + seam_x + [(iw, ih)], fill=255)

    orig_a = img.split()[3]
    left_half = img.copy()
    right_half = img.copy()

    # 在撕口处绘制真实发白的撕纸纤维边
    dl = ImageDraw.Draw(left_half)
    dl.line([(x - 4, y) for x, y in seam_x], fill=(248, 244, 234, 245), width=11)
    dr = ImageDraw.Draw(right_half)
    dr.line([(x + 4, y) for x, y in seam_x], fill=(248, 244, 234, 245), width=11)

    left_half.putalpha(ImageChops.darker(orig_a, mask_l))
    right_half.putalpha(ImageChops.darker(orig_a, mask_r))
    return left_half, right_half


def whip_pan_transition(img_a: Image.Image, img_b: Image.Image, p01: float, axis: str = "h") -> Image.Image:
    """电影级方向性动态模糊甩镜（Whip-Pan Motion Blur）！"""
    t = clamp01(p01)
    # 先急加速后急刹车的 S 曲线
    e = 0.5 * (2.0 ** (14.0 * (t - 0.5))) if t < 0.5 else 1.0 - 0.5 * (2.0 ** (-14.0 * (t - 0.5)))
    blur_strength = math.sin(t * math.pi)  # 中点动态模糊最强！

    out = Image.new("RGB", (W, H), (10, 9, 8))
    if axis == "h":
        dx = int(W * e)
        out.paste(img_a.convert("RGB"), (-dx, 0))
        out.paste(img_b.convert("RGB"), (W - dx, 0))
        if blur_strength > 0.08:
            # 1D 水平方向动态模糊卷积核（快速 NumPy 滑动均值，纯正电影甩镜拖影！）
            arr = np.asarray(out, dtype=np.float32)
            k = max(3, int(blur_strength * 54) | 1)
            cs = np.cumsum(np.pad(arr, ((0, 0), (k // 2 + 1, k // 2), (0, 0)), mode="edge"), axis=1)
            blurred = (cs[:, k:, :] - cs[:, :-k, :]) / float(k)
            out = Image.fromarray(np.clip(blurred, 0, 255).astype(np.uint8), mode="RGB")
    else:
        dy = int(H * e)
        out.paste(img_a.convert("RGB"), (0, -dy))
        out.paste(img_b.convert("RGB"), (0, H - dy))
        if blur_strength > 0.08:
            arr = np.asarray(out, dtype=np.float32)
            k = max(3, int(blur_strength * 64) | 1)
            cs = np.cumsum(np.pad(arr, ((k // 2 + 1, k // 2), (0, 0), (0, 0)), mode="edge"), axis=0)
            blurred = (cs[k:, :, :] - cs[:-k, :, :]) / float(k)
            out = Image.fromarray(np.clip(blurred, 0, 255).astype(np.uint8), mode="RGB")
    return out.convert("RGBA")


def apply_film_burn_leak(canvas: Image.Image, intensity: float) -> Image.Image:
    """真实 35mm 胶片暖琥珀/朱红烧灼漏光（Film Burn Light Leak）转场闪光！"""
    if intensity <= 0.02:
        return canvas
    arr = np.asarray(canvas.convert("RGB"), dtype=np.float32)
    yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    # 偏右上与偏左下的有机暖橙漏光云团
    glow1 = np.exp(-((xx - 0.82) ** 2 * 2.2 + (yy - 0.25) ** 2 * 1.4))
    glow2 = np.exp(-((xx - 0.15) ** 2 * 1.8 + (yy - 0.72) ** 2 * 1.6))
    leak = np.clip((glow1 * 1.15 + glow2 * 0.85) * intensity, 0.0, 1.0)
    # 屏幕混合（Screen Blend）呈现真实 Kodak 胶片过曝金红光晕！
    lr = leak * 255.0
    lg = leak * 155.0
    lb = leak * 42.0
    out_r = 255.0 - (255.0 - arr[:, :, 0]) * (1.0 - lr / 255.0)
    out_g = 255.0 - (255.0 - arr[:, :, 1]) * (1.0 - lg / 255.0)
    out_b = 255.0 - (255.0 - arr[:, :, 2]) * (1.0 - lb / 255.0)
    res = np.stack([out_r, out_g, out_b], axis=2)
    return Image.fromarray(np.clip(res, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")


def apply_torn_paper_wipe(bg_old: Image.Image, bg_new: Image.Image, p01: float) -> Image.Image:
    e = ease_out_expo(p01)
    cut_x = int(W * e)
    out = bg_old.copy().convert("RGBA")
    if cut_x <= 4:
        return out
    if cut_x >= W - 4:
        return bg_new.copy().convert("RGBA")
    mask = Image.new("L", (W, H), 0)
    edge_pts = [(max(0, min(W, cut_x + int(26 * math.sin(y * 0.032) + 14 * math.cos(y * 0.095)))), y) for y in range(0, H + 24, 24)]
    ImageDraw.Draw(mask).polygon([(0, 0)] + edge_pts + [(0, H)], fill=255)
    rim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    rd = ImageDraw.Draw(rim)
    rd.line([(x + 14, y) for x, y in edge_pts], fill=(0, 0, 0, 145), width=22)
    rd.line(edge_pts, fill=(244, 238, 224, 250), width=14)
    new_m = bg_new.copy().convert("RGBA")
    new_m.putalpha(mask)
    out.alpha_composite(rim)
    out.alpha_composite(new_m)
    return out


# =============================================================================
# 2. 真实香港版图轮廓（直接空降叠落在航拍索尔顿海蓝色湖面，彻底告别 PPT 柱状图！）
# =============================================================================
def build_hongkong_silhouette() -> Image.Image:
    """绘制高辨识度的半透明琥珀金香港真实轮廓（新界 + 九龙 + 香港岛 + 大屿山），标注「香港 1,108 km²」。"""
    cw, ch = 560, 400
    img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # 新界与九龙半岛轮廓（简化真实地理形态）
    nt_kowloon = [
        (135, 118), (195, 76), (275, 58), (368, 66), (432, 96), (470, 148),
        (438, 198), (398, 212), (382, 244), (344, 238), (324, 214), (292, 236),
        (264, 226), (242, 198), (185, 206), (132, 184), (112, 148),
    ]
    # 大屿山（西南大岛）
    lantau = [
        (78, 244), (128, 222), (194, 218), (222, 238), (198, 276), (138, 294), (82, 282),
    ]
    # 香港岛（九龙正南）
    hk_island = [
        (262, 258), (326, 254), (362, 274), (348, 304), (296, 308), (264, 286),
    ]

    fill_col = (255, 214, 74, 138)
    edge_col = (255, 248, 220, 248)
    for poly in (nt_kowloon, lantau, hk_island):
        d.polygon(poly, fill=fill_col, outline=edge_col)
        d.line(poly + [poly[0]], fill=edge_col, width=5, joint="curve")

    f_big = load_font(36, "bold")
    f_sub = load_font(26, "bold")
    t1, t2 = "香港全境", "1,108 km²"
    b1, b2 = d.textbbox((0, 0), t1, font=f_big), d.textbbox((0, 0), t2, font=f_sub)
    d.text((285 - (b1[2] - b1[0]) // 2, 114), t1, fill=(255, 255, 255, 255), font=f_big, stroke_width=4, stroke_fill=(24, 18, 10, 245))
    d.text((285 - (b2[2] - b2[0]) // 2, 158), t2, fill=(255, 232, 120, 255), font=f_sub, stroke_width=4, stroke_fill=(24, 18, 10, 245))
    return img


# =============================================================================
# 3. 纯净无字 3D 卫星底片提取 + 报纸与胶片基础工具
# =============================================================================
def extract_clean_earth_seq(plate_name: str, n_frames: int, ffmpeg_exe: str) -> List[Path]:
    src = CLEAN_EARTH_DIR / f"{plate_name}.mp4"
    out_dir = WORK_DIR / f"seq_{plate_name}"
    shutil.rmtree(out_dir, ignore_errors=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    res = subprocess.run([ffmpeg_exe, "-i", str(src)], capture_output=True, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", res.stderr)
    src_dur = (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) if m else 3.0
    # 纯净 3D 地球零裁切满屏 + Johnny Harris 暖羊皮纸电影调色！
    vf = (
        f"fps={n_frames / max(0.5, src_dur):.4f},"
        f"scale={W}:{H}:flags=lanczos,"
        f"eq=saturation=0.52:contrast=1.20:brightness=0.02,"
        f"colorbalance=rs=0.07:gs=0.03:bs=-0.09:rm=0.05:bm=-0.07"
    )
    subprocess.run([ffmpeg_exe, "-y", "-i", str(src), "-vf", vf, "-q:v", "3", str(out_dir / "e_%04d.jpg")], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return sorted(out_dir.glob("e_*.jpg"))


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


def paste_shadowed(canvas: Image.Image, fg: Image.Image, center: Tuple[int, int], angle: float, scale: float = 1.0, offset=(20, 26)) -> None:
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
    a_s, a_f = int(215 * alpha), int(fill[3] * alpha)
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


def prep_cinema_photo(path: Path, border_trim: float = 0.0, sepia: bool = False) -> Image.Image:
    im = Image.open(path).convert("RGB")
    if border_trim > 0:
        bx, by = int(im.width * border_trim), int(im.height * border_trim)
        im = im.crop((bx, by, im.width - bx, im.height - by))
    im = ImageEnhance.Contrast(im).enhance(1.22)
    im = ImageEnhance.Brightness(im).enhance(0.92)
    if sepia:
        arr = np.asarray(im, dtype=np.float32)
        g = arr.mean(axis=2, keepdims=True)
        im = Image.fromarray(np.concatenate([np.clip(g * 1.10 + 10, 0, 255), np.clip(g * 0.96 + 4, 0, 255), np.clip(g * 0.76, 0, 255)], axis=2).astype(np.uint8), mode="RGB")
    else:
        im = ImageEnhance.Color(im).enhance(1.10)
    return im


def affine_fullbleed(im: Image.Image, focus: Tuple[float, float], zoom: float, pan_px: Tuple[float, float] = (0.0, 0.0)) -> Image.Image:
    iw, ih = im.size
    base = max(W / iw, H / ih) * zoom
    vis_w, vis_h = W / base, H / base
    cx = max(vis_w * 0.5, min(iw - vis_w * 0.5, iw * focus[0] + pan_px[0]))
    cy = max(vis_h * 0.5, min(ih - vis_h * 0.5, ih * focus[1] + pan_px[1]))
    return im.transform((W, H), Image.Transform.AFFINE, (vis_w / W, 0.0, cx - vis_w * 0.5, 0.0, vis_h / H, cy - vis_h * 0.5), resample=Image.Resampling.BICUBIC)


def add_top_scrim(canvas: Image.Image, h_px: int = 500, alpha_max: int = 165) -> None:
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for y in range(h_px):
        d.line([(0, y), (W, y)], fill=(10, 8, 6, int(alpha_max * (1 - y / float(h_px)) ** 1.35)))
    canvas.alpha_composite(ov)


# =============================================================================
# 4. 逐帧渲染 V9.4 零 PPT 纯电影纪录片样板
# =============================================================================
def render_v94_visuals(beats: List[Dict[str, Any]], ffmpeg_exe: str) -> Path:
    frames_dir = WORK_DIR / "frames"
    shutil.rmtree(frames_dir, ignore_errors=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    # 提取 3 段 100% 纯净无字 3D 卫星地球飞行底片！
    seq_breach = extract_clean_earth_seq("clean_01_breach_dive", 95, ffmpeg_exe)
    seq_valley = extract_clean_earth_seq("clean_02_valley_glide", 95, ffmpeg_exe)
    seq_flood = extract_clean_earth_seq("clean_03_basin_flood", 85, ffmpeg_exe)

    grains = make_grain_frames(6)
    vig = build_vignette_mask(0.42)
    desk_bg = build_archival_desk()
    newspaper_base, hl_rect, yr_pos = build_vintage_1905_newspaper()

    # 预制完整高亮 + 红圈后的报纸，并沿真实锯齿中缝拆成「左整半」和「右整半」用于整页撕开！
    np_done = newspaper_base.copy()
    x0, y0, x1, y1 = hl_rect
    hl_full = Image.new("RGB", np_done.size, (255, 255, 255))
    ImageDraw.Draw(hl_full).rounded_rectangle([x0, y0, x1, y1], radius=8, fill=(255, 224, 72))
    np_done_rgb = ImageChops.multiply(np_done.convert("RGB"), hl_full)
    np_done_rgb.putalpha(np_done.split()[3])
    draw_hand_circle(ImageDraw.Draw(np_done_rgb), yr_pos[0], yr_pos[1], 66, 26, 1.0, color=(205, 28, 24, 240), width=6)
    np_left_half, np_right_half = split_newspaper_into_two_torn_halves(np_done_rgb)

    # 全屏电影感实景与档案素材（0 白色 PPT 卡片！）
    im_1903 = prep_cinema_photo(EP_ASSETS / "08_canal_break_1903.jpg", border_trim=0.06, sepia=True)
    im_1905_dry = prep_cinema_photo(EP_ASSETS / "02_intake_1905.jpg", sepia=True)
    im_aerial = prep_cinema_photo(EP_ASSETS / "03_aerial_south.jpg")
    aerial_fixed = affine_fullbleed(im_aerial, (0.36, 0.46), 1.06).convert("RGBA")
    im_salt = prep_cinema_photo(EP_ASSETS / "04_salty_beach.jpg")
    im_ruins = prep_cinema_photo(EP_ASSETS / "10_marina_boat.jpg")
    im_train = prep_cinema_photo(EP_ASSETS / "cover_art_raw.jpg")

    hk_silhouette = build_hongkong_silhouette()
    lake_shoreline_pts = [
        (16, 420), (240, 412), (445, 456), (735, 474), (998, 514),
        (1018, 562), (830, 608), (545, 662), (285, 700), (62, 678), (16, 420),
    ]

    total_sec = beats[-1]["end_sec"]
    total_frames = int(round(total_sec * FPS))
    print(f"[VISUAL-V9.4] 开始渲染 {total_frames} 帧零 PPT 纯电影样板大片...", flush=True)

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
            # 0.00–0.89：1905 报纸弹性砸桌 + 乘算黄荧光笔 + 红圈；0.89–1.00（仅 0.52s 极速急撕！）：整页沿中缝瞬间左右撕飞露出纯净 3D 卫星地球！
            if u < 0.89:
                canvas = desk_bg.copy().convert("RGBA")
                eb = ease_out_back(u / 0.22, s=1.55)
                scale = 1.24 - 0.22 * eb + ease_out_quint(u) * 0.04
                ang = -11.0 + 7.8 * eb
                cy = int(1090 + (1.0 - eb) * 360)

                np_copy = newspaper_base.copy()
                hl_p = ease_out_expo((u_step - 0.20) / 0.35)
                if hl_p > 0.01:
                    rgb_base = np_copy.convert("RGB")
                    hl_layer = Image.new("RGB", rgb_base.size, (255, 255, 255))
                    ImageDraw.Draw(hl_layer).rounded_rectangle([x0, y0, max(x0 + 4, int(x0 + (x1 - x0) * hl_p)), y1], radius=8, fill=(255, 224, 72))
                    multiplied = ImageChops.multiply(rgb_base, hl_layer)
                    multiplied.putalpha(np_copy.split()[3])
                    np_copy = multiplied
                circ_p = clamp01((u_step - 0.38) / 0.28)
                if circ_p > 0.01:
                    draw_hand_circle(ImageDraw.Draw(np_copy), yr_pos[0], yr_pos[1], 66, 26, circ_p, color=(205, 28, 24, 240), width=6)

                paste_shadowed(canvas, np_copy, (W // 2, cy), ang, scale=scale)
                t1 = ease_out_expo(u / 0.20)
                t2 = ease_out_expo((u - 0.12) / 0.20)
                draw_editorial_title(canvas, "1905 年 2 月 · 加州头条", 268, 56, fill=(245, 208, 86, 255), alpha=t1, y_shift=int((1 - t1) * 24))
                draw_editorial_title(canvas, "一条大河凭空消失", 350, 86, fill=(255, 252, 242, 255), underline=True, alpha=t2, y_shift=int((1 - t2) * 32))
            else:
                # 仅 0.52s（约 15 帧）极速爆裂撕开！ease_out_expo 第一帧即发力扯开，迅速完全清场露出 3D 卫星地球！
                rp = clamp01((u - 0.89) / 0.11)
                e_rip = ease_out_expo(rp * 1.12)
                earth_peek = Image.open(seq_breach[min(len(seq_breach) - 1, int(rp * 6))]).convert("RGBA")
                canvas = Image.blend(desk_bg.convert("RGBA"), earth_peek, ease_out_expo(rp * 1.8))
                sep_x = int(980 * e_rip)
                drop_y = int(140 * (rp ** 1.5))
                if sep_x < 920:
                    paste_shadowed(canvas, np_left_half, (W // 2 - sep_x, 1090 + drop_y), -3.2 + 28.0 * e_rip, scale=1.06 + 0.12 * e_rip)
                    paste_shadowed(canvas, np_right_half, (W // 2 + sep_x, 1090 + drop_y), -3.2 - 28.0 * e_rip, scale=1.06 + 0.12 * e_rip)
                # 撕开瞬间 2 帧手撕微震
                if rp < 0.22:
                    canvas = ImageChops.offset(canvas, int(math.sin(fi * 4.5) * 9), int(math.cos(fi * 3.8) * 6))
                draw_editorial_title(canvas, "一条大河凭空消失", 350, 86, fill=(255, 252, 242, 255), underline=True, alpha=max(0.0, 1.0 - rp * 2.5))

        elif sid == "s02_live_breach_cut":
            # 0 白色 PPT 卡片！前半纯净 3D 地球俯冲决口 + 直接画在地球上的手绘红箭，0.50 方向性水平甩镜切入满屏 1903 实拍激流！
            def render_2a(lu: float) -> Image.Image:
                idx = min(len(seq_breach) - 1, int(lu * (len(seq_breach) - 1)))
                im = Image.open(seq_breach[idx]).convert("RGBA")
                add_top_scrim(im, 480, 165)
                # 直接在纯净地球上用红蜡笔划出破堤箭头（零卡片！）
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                d = ImageDraw.Draw(ov)
                draw_hand_polyline(d, [(720, 740), (610, 860), (545, 955)], clamp01(lu / 0.45), color=(226, 36, 30, 248), width=12)
                if lu > 0.28:
                    draw_hand_circle(d, 540, 960, 96, 74, clamp01((lu - 0.28) / 0.35), color=(255, 214, 74, 245), width=8)
                im.alpha_composite(ov)
                t1 = ease_out_expo(lu / 0.20)
                draw_editorial_title(im, "罪魁祸首", 252, 52, fill=(245, 208, 86, 255), alpha=t1, y_shift=int((1 - t1) * 20))
                draw_editorial_title(im, "一道 3 米宽的无闸豁口", 326, 78, fill=(255, 252, 242, 255), underline=True, alpha=ease_out_expo((lu - 0.08) / 0.20))
                return im

            def render_2b(lu: float) -> Image.Image:
                # 满屏 35mm 电影推进真实 1903 泥沙淤塞引水渠旧照（0 拍立得白框，完全沉浸！）
                z = 1.04 + 0.22 * ease_out_quint(lu)
                im = affine_fullbleed(im_1903, (0.50, 0.52), z, (math.sin(fi * 0.4) * 3.0, 0.0)).convert("RGBA")
                add_top_scrim(im, 460, 175)
                t1 = ease_out_expo(lu / 0.20)
                draw_editorial_title(im, "1903 真实档案 · 主闸泥沙淤死", 268, 48, fill=(245, 208, 86, 255), alpha=t1)
                draw_editorial_title(im, "河堤偷切零防洪缺口", 340, 76, fill=(255, 252, 242, 255), underline=True, alpha=ease_out_expo((lu - 0.08) / 0.22))
                return im

            if u < 0.48:
                canvas = render_2a(u / 0.48)
            elif u < 0.56:
                canvas = whip_pan_transition(render_2a(1.0), render_2b(0.0), (u - 0.48) / 0.08, axis="h")
            else:
                canvas = render_2b((u - 0.56) / 0.44)

        elif sid == "s03_live_elevation_drop":
            # 0 白色 PPT 卡片！前半纯净 3D 卫星沿河谷滑翔 + 直接画在真实山谷上的 114m 陡降线；0.48 垂直甩镜直切满屏 1905 干涸河床！
            def render_3a(lu: float) -> Image.Image:
                idx = min(len(seq_valley) - 1, int(lu * (len(seq_valley) - 1)))
                im = Image.open(seq_valley[idx]).convert("RGBA")
                add_top_scrim(im, 460, 165)
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                d = ImageDraw.Draw(ov)
                # 直接凌空画在真实 3D 沙漠地形上的陡降高差轨迹线！
                drop_pts = [(855, 1185), (675, 1020), (505, 865), (385, 745)]
                draw_hand_polyline(d, drop_pts, clamp01(lu / 0.55), color=(226, 36, 30, 248), width=12)
                f_m = load_font(38, "bold")
                if lu > 0.08:
                    d.text((590, 1215), "科罗拉多河 +30m", fill=(255, 248, 232, 255), font=f_m, stroke_width=5, stroke_fill=(18, 14, 10, 245))
                if lu > 0.45:
                    d.text((160, 670), "索尔顿盆地 -84m", fill=(255, 218, 84, 255), font=f_m, stroke_width=5, stroke_fill=(18, 14, 10, 245))
                im.alpha_composite(ov)
                draw_editorial_title(im, "114 米致命海拔滑梯", 268, 78, fill=(255, 250, 238, 255), underline=True, alpha=ease_out_expo(lu / 0.22))
                return im

            def render_3b(lu: float) -> Image.Image:
                # 满屏 35mm 电影推进真实 1905 干涸科罗拉多河床（完全沉浸，零白框！）
                z = 1.03 + 0.24 * ease_out_quint(lu)
                im = affine_fullbleed(im_1905_dry, (0.50, 0.56), z).convert("RGBA")
                add_top_scrim(im, 470, 180)
                draw_editorial_title(im, "1905 真实档案 · 决口下游", 262, 48, fill=(245, 208, 86, 255), alpha=ease_out_expo(lu / 0.18))
                draw_editorial_title(im, "主河道彻底断流见底", 334, 78, fill=(255, 252, 242, 255), underline=True, alpha=ease_out_expo((lu - 0.08) / 0.20))
                return im

            if u < 0.46:
                canvas = render_3a(u / 0.46)
            elif u < 0.54:
                canvas = whip_pan_transition(render_3a(1.0), render_3b(0.0), (u - 0.46) / 0.08, axis="v")
            else:
                canvas = render_3b((u - 0.54) / 0.46)

        elif sid == "s04_live_flood_and_trace":
            # 0 白色柱状图！前半纯净 3D 卫星洪水扩张；锯齿手撕纸转场切入航拍真湖 + 精准红线描湖 + 真实香港版图轮廓空降叠落进蓝色湖面！
            if u < 0.36:
                lu = u / 0.36
                idx = min(len(seq_flood) - 1, int(lu * (len(seq_flood) - 1)))
                canvas = Image.open(seq_flood[idx]).convert("RGBA")
                add_top_scrim(canvas, 500, 175)
                num = int(round(1350 * ease_out_quint(lu)))
                draw_editorial_title(canvas, "荒漠中央疯狂蓄水", 252, 54, fill=(245, 208, 86, 255), alpha=ease_out_expo(lu / 0.20))
                draw_editorial_title(canvas, f"{num:,} 平方公里", 332, 102, fill=(255, 252, 242, 255), underline=True, alpha=1.0)
            else:
                lu = (u - 0.36) / 0.64
                lu_step = math.floor(lu * 24.0) / 24.0
                new_view = aerial_fixed.copy()
                add_top_scrim(new_view, 400, 155)
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                d = ImageDraw.Draw(ov)
                if lu > 0.10:
                    draw_hand_polyline(d, lake_shoreline_pts, clamp01((lu_step - 0.10) / 0.42), color=(226, 36, 30, 248), width=11)
                new_view.alpha_composite(ov)

                # 高能非 PPT 视觉隐喻：0.36 起，真实半透明金色「香港版图轮廓」弹性空降叠落到蓝色索尔顿海里面！
                if lu > 0.34:
                    eb = ease_out_back((lu - 0.34) / 0.20, s=1.8)
                    sc = max(0.3, 1.48 - 0.60 * eb)
                    paste_shadowed(new_view, hk_silhouette, (410, 565), angle=-6.0, scale=sc, offset=(12, 16))
                    # 砸落瞬间微震
                    if 0.42 <= lu <= 0.48:
                        new_view = ImageChops.offset(new_view, int(math.sin(fi * 3.0) * 6), int(math.cos(fi * 2.7) * 5))

                draw_editorial_title(new_view, "1,350 平方公里 · 装得下整个香港", 248, 64, fill=(255, 218, 84, 255), underline=True, alpha=ease_out_expo((lu - 0.05) / 0.18))

                if lu < 0.14:
                    old_last = Image.open(seq_flood[-1]).convert("RGBA")
                    canvas = apply_torn_paper_wipe(old_last, new_view, lu / 0.14)
                else:
                    canvas = new_view

        else:
            # Shot 5：将最后三张图整合为「电影三联分屏画幅（Triptych）→ 暖橙胶片漏光无缝展开为满屏 1906 火车悬念高潮」！
            def render_strip(im: Image.Image, target_h: int, focus: Tuple[float, float], zoom: float) -> Image.Image:
                iw, ih = im.size
                base = max(W / iw, target_h / ih) * zoom
                vw, vh = W / base, target_h / base
                cx = max(vw * 0.5, min(iw - vw * 0.5, iw * focus[0]))
                cy = max(vh * 0.5, min(ih - vh * 0.5, ih * focus[1]))
                return im.transform((W, target_h), Image.Transform.AFFINE, (vw / W, 0.0, cx - vw * 0.5, 0.0, vh / target_h, cy - vh * 0.5), resample=Image.Resampling.BICUBIC)

            if u < 0.58:
                # 0.00–0.58：三幅实景电影横条 0.36s 内交替左右急滑锁合成一体（每条同步缓慢推进 + 极简无框侧标）
                canvas = Image.new("RGBA", (W, H), (10, 9, 8, 255))
                sh = 640
                # 面板 1（上）：高盐结晶岸（从左急滑入）
                e1 = ease_out_expo(u / 0.14)
                s1 = render_strip(im_salt, sh, (0.50, 0.58), 1.05 + 0.10 * u)
                x1_off = int(-W * (1.0 - e1))
                canvas.paste(s1.convert("RGBA"), (x1_off, 0))
                # 面板 2（中）：废弃游艇码头（从右急滑入）
                if u >= 0.08:
                    e2 = ease_out_expo((u - 0.08) / 0.14)
                    s2 = render_strip(im_ruins, sh, (0.48, 0.52), 1.05 + 0.10 * u)
                    x2_off = int(W * (1.0 - e2))
                    canvas.paste(s2.convert("RGBA"), (x2_off, sh))
                # 面板 3（下）：1906 蒸汽火车木桥抛石（从左急滑入）
                if u >= 0.16:
                    e3 = ease_out_expo((u - 0.16) / 0.14)
                    s3 = render_strip(im_train, sh, (0.50, 0.56), 1.04 + 0.10 * u)
                    x3_off = int(-W * (1.0 - e3))
                    canvas.paste(s3.convert("RGBA"), (x3_off, sh * 2))

                # 电影胶片白色分格细线 + 极简无框左下电影角标（绝非 PPT 卡片！）
                ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                d = ImageDraw.Draw(ov)
                d.line([(0, sh), (W, sh)], fill=(246, 240, 224, 240), width=6)
                d.line([(0, sh * 2), (W, sh * 2)], fill=(246, 240, 224, 240), width=6)
                f_tag = load_font(36, "bold")
                if u > 0.08:
                    d.text((48, sh - 78), "01 · 盐度超太平洋 50%", fill=(255, 224, 102, 255), font=f_tag, stroke_width=4, stroke_fill=(12, 10, 8, 240))
                if u > 0.16:
                    d.text((48, sh * 2 - 78), "02 · 昔日度假村沦为废墟", fill=(255, 250, 240, 255), font=f_tag, stroke_width=4, stroke_fill=(12, 10, 8, 240))
                if u > 0.24:
                    d.text((48, sh * 3 - 90), "03 · 1906 火车木桥昼夜堵河", fill=(255, 224, 102, 255), font=f_tag, stroke_width=4, stroke_fill=(12, 10, 8, 240))
                canvas.alpha_composite(ov)
                add_top_scrim(canvas, 340, 155)
                draw_editorial_title(canvas, "失控倒灌 18 个月", 205, 80, fill=(255, 214, 74, 255), underline=True, alpha=ease_out_expo(u / 0.18))
                # 0.50–0.58 暖橙胶片漏光拉起，准备展开下屏火车为全屏！
                if u > 0.49:
                    canvas = apply_film_burn_leak(canvas, ((u - 0.49) / 0.09) * 0.92)
            else:
                # 0.58–1.00：下屏 1906 蒸汽火车无缝展开为满屏 9:16 终极电影悬念画面（顶部收束退场）！
                lu = (u - 0.58) / 0.42
                exp = ease_out_expo(lu / 0.24)
                z = 1.03 + 0.15 * ease_out_quint(lu)
                canvas = affine_fullbleed(im_train, (0.50, 0.54), z).convert("RGBA")
                # 展开瞬间（前 0.22）上两格向上快速推离收束
                if exp < 0.99:
                    push_up = int(-1280 * exp)
                    s1 = render_strip(im_salt, 640, (0.50, 0.58), 1.11)
                    s2 = render_strip(im_ruins, 640, (0.48, 0.52), 1.11)
                    canvas.paste(s1.convert("RGBA"), (0, push_up))
                    canvas.paste(s2.convert("RGBA"), (0, 640 + push_up))
                    ImageDraw.Draw(canvas).line([(0, 1280 + push_up), (W, 1280 + push_up)], fill=(246, 240, 224, 240), width=6)

                add_top_scrim(canvas, 540, 185)
                draw_editorial_title(canvas, "失控倒灌 18 个月", 268, 84, fill=(255, 214, 74, 255), alpha=1.0)
                draw_editorial_title(canvas, "这场灾难究竟如何收场？", 378, 66, fill=(255, 252, 244, 255), underline=True, alpha=ease_out_expo((lu - 0.08) / 0.22))
                if lu < 0.18:
                    canvas = apply_film_burn_leak(canvas, (1.0 - lu / 0.18) * 0.92)

        apply_film_grain(canvas.convert("RGB"), grain, vig).save(frames_dir / f"f_{fi + 1:05d}.jpg", quality=93)

    vid_nosound = WORK_DIR / "jh_v94_nosound.mp4"
    subprocess.run(
        [ffmpeg_exe, "-y", "-framerate", str(FPS), "-i", str(frames_dir / "f_%05d.jpg"), "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", str(vid_nosound)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    shutil.rmtree(frames_dir, ignore_errors=True)
    return vid_nosound


# =============================================================================
# 5. 零水流噪杂纯净真实电影配乐 + 精准撕纸/甩镜/漏光/大鼓卡点混音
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


def mix_clean_cinema_soundtrack(beats: List[Dict[str, Any]], ffmpeg_exe: str, out_wav: Path) -> Path:
    total_sec = beats[-1]["end_sec"]
    n = int(math.ceil(total_sec * SR))
    mix = np.zeros((n, 2), dtype=np.float32)

    bgm = decode_audio(REAL_AUDIO_DIR / "bgm_ghost_dance.mp3", ffmpeg_exe, start_sec=10.0, dur_sec=total_sec + 1.0)[:n]
    if len(bgm) < n:
        bgm = np.pad(bgm, ((0, n - len(bgm)), (0, 0)))
    mix += apply_peaking_eq(bgm, 2700.0, 1.4, -5.5) * 0.42

    def place(fname: str, at_sec: float, gain: float, ss: float = 0.0, sd: float = 1.4, fi: float = 0.012, fo: float = 0.16) -> None:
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

    # Shot 1 报纸砸桌 + 0.89 极速整页撕开声！
    place("sfx_page_turn.ogg", 0.08, 0.44, 0.2, 1.2)
    place("sfx_bass_drum.ogg", 0.12, 0.44, 0.0, 1.4, 0.005, 0.35)
    place("sfx_page_turn.ogg", beats[0]["start_sec"] + beats[0]["duration_sec"] * 0.88, 0.62, 0.05, 0.65, 0.004, 0.12)
    # Shot 2 水平甩镜切入 1903 旧照
    place("sfx_shutter.ogg", beats[1]["start_sec"] + beats[1]["duration_sec"] * 0.50, 0.42, 0.0, 0.65, 0.005, 0.12)
    # Shot 3 垂直甩镜切入 1905 干涸河床
    place("sfx_shutter.ogg", beats[2]["start_sec"] + beats[2]["duration_sec"] * 0.48, 0.42, 0.0, 0.65, 0.005, 0.12)
    # Shot 4 锯齿撕纸揭示航拍 + 香港轮廓空降砸湖低鼓重击！
    place("sfx_page_turn.ogg", beats[3]["start_sec"] + beats[3]["duration_sec"] * 0.36, 0.48, 0.1, 0.85, 0.005, 0.16)
    place("sfx_bass_drum.ogg", beats[3]["start_sec"] + beats[3]["duration_sec"] * 0.62, 0.54, 0.0, 1.6, 0.005, 0.45)
    # Shot 5 三联分屏 0.36s 内机械快门三连锁合 + 0.58 火车展开全屏大鼓重击！
    for frac in (0.0, 0.08, 0.16):
        place("sfx_shutter.ogg", beats[4]["start_sec"] + beats[4]["duration_sec"] * frac, 0.40, 0.0, 0.55, 0.004, 0.10)
    place("sfx_bass_drum.ogg", beats[4]["start_sec"] + beats[4]["duration_sec"] * 0.58, 0.50, 0.0, 1.6, 0.005, 0.5)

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
    vid_nosound = render_v94_visuals(beats, ff)
    bgm_wav = mix_clean_cinema_soundtrack(beats, ff, WORK_DIR / "cinema_score_v94.wav")
    ass_path = WORK_DIR / "subtitles_v94.ass"
    build_ass(beats, ass_path)

    out_mp4 = OUTPUT_DIR / "ep03_v9_johnny_harris_v4_cinema.mp4"
    raw_mp4 = WORK_DIR / "v94_raw.mp4"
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
    print(f"[DONE] V9.4 零 PPT 纯电影样板已生成: {out_mp4} ({out_mp4.stat().st_size / 1024 / 1024:.1f} MB)", flush=True)


if __name__ == "__main__":
    main()
