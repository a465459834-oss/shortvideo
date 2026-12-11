#!/usr/bin/env python3
"""
08_assemble_ep03_v95_cinema.py
《时空多米诺 03》1905 加州索尔顿海 · V9.5 完整 2 分钟纯电影纪录片终版总装引擎：
  - 零 PPT 卡片、零黑边、零嘈杂水流声、零撕报音效、零代码合成正弦配乐！
  - 四轨真动态电影融合：
    1) 1905 复古头条报纸砸桌 + 乘算黄荧光笔 + 0.72s 舒缓利落 S 曲线整页左右撕开（静音撕报）
    2) 100% 纯净无字 3D 卫星地球飞行（4 段 GPU 实渲底片，暖羊皮纸调色）
    3) 真实 1080p 无版权纪录片动态视频（加州 Klamath River 狂涌激流 + 巨瀑泄洪，统一 35mm 暖胶片调色）
    4) 2.5D 活体蒸汽烟羽与尘雾（1906 火车烟囱持续滚滚升烟 + 地热锂谷电站实拍持续升汽）+ 三联电影分屏展开 + 香港真实版图轮廓空降叠湖
  - 电影级去花字排版：细腻衬线/雅黑无重描边大字 + 2px 极细琥珀金线 + 等宽英文档案眉标
  - 真实管弦原声混音（Kevin MacLeod 实录母带 + 2.7kHz -5.5dB EQ + 0.20s 预闪避 + 0.42s 反转绝对静音黑洞 + 佳能 T50 快门/交响大鼓）
  - 自动输出：
    * output/ep03_salton_sea_v96_cinema_final.mp4（含 attached_pic 无损内嵌海报封面）
    * output/jianying_drafts/时空多米诺_EP03_V96纯电影终版/（多轨可 2 分钟换真人配音）
    * data/episodes/ep03_salton_sea/subtitles_v95.srt（全片零断字 4–15 字）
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
EP_DIR = PROJECT_ROOT / "data" / "episodes" / "ep03_salton_sea"
EP_ASSETS = EP_DIR / "assets"
REAL_AUDIO_DIR = PROJECT_ROOT / "assets" / "audio" / "v9_real"
REAL_VIDEO_DIR = PROJECT_ROOT / "assets" / "video" / "v95_real"
CLEAN_EARTH_DIR = PROJECT_ROOT / "output" / "ep03_clean_earth_plates"
WORK_DIR = EP_DIR / "_v95_cinema_full"
OUTPUT_DIR = PROJECT_ROOT / "output"

W, H, FPS = 1080, 1920, 30
EXPORT_FPS = 60
TARGET_CRF = 20
TARGET_MAXRATE = "10M"   # 严格控制在 8–12 Mbps 抖音高画质区间，单集控制在 80–150 MB
TARGET_BUFSIZE = "20M"
SR = 44100


def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


def probe_video_duration(path: Path, ffmpeg_exe: str) -> float:
    res = subprocess.run([ffmpeg_exe, "-i", str(path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", res.stderr)
    if not m:
        return -1.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def load_font(size: int, style: str = "bold") -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    table = {
        "bold": [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\msyh.ttc"],
        "light": [r"C:\Windows\Fonts\msyhl.ttc", r"C:\Windows\Fonts\msyh.ttc"],
        "serif_zh": [r"C:\Windows\Fonts\simsun.ttc", r"C:\Windows\Fonts\msyhbd.ttc"],
        "serif": [r"C:\Windows\Fonts\georgiaz.ttf", r"C:\Windows\Fonts\georgiab.ttf", r"C:\Windows\Fonts\timesbd.ttf"],
        "mono": [r"C:\Windows\Fonts\consolab.ttf", r"C:\Windows\Fonts\courbd.ttf"],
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


def ease_in_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_out_back(t: float, s: float = 1.65) -> float:
    t = clamp01(t) - 1.0
    return 1.0 + t * t * ((s + 1.0) * t + s)


def ease_out_quint(t: float) -> float:
    t = clamp01(t)
    return 1.0 - (1.0 - t) ** 5


# =============================================================================
# 1. 完整 2 分钟 9 镜电影级叙事表（前 4 秒结果炸弹，显式 '|' 严格 4–15 字零断字）
# =============================================================================
BEATS: List[Dict[str, Any]] = [
    {
        "id": "b01_newspaper_result_bomb",
        "text": "一九零五年，|美国加州滚烫的荒漠中央，|凭空多出一片比香港还大的海！",
        "rate": "+21%",
        "pitch": "-5Hz",
        "pre": 0.16,
        "post": 0.65,  # 留出 0.72s 从容而利落的静音整页撕报！
    },
    {
        "id": "b02_elevation_and_1903",
        "text": "这并非地质奇迹，|而是一场蓄谋省钱引发的失控。|东边科罗拉多河高出海平面三十米，|百公里外的索尔顿盆地|却深陷海平面以下八十四米。|一九零四年泥沙堵死引水主闸，|濒临破产的工程师铤而走险。",
        "rate": "+22%",
        "pitch": "-4Hz",
        "pre": 0.05,
        "post": 0.12,
    },
    {
        "id": "b03_breach_and_live_rapids",
        "text": "他竟偷偷在河堤上切开一道|三米宽的无闸临时豁口！|次年春天暴雨与雪水同时爆发，|整条科罗拉多河彻底撕碎河堤，|顺着一百一十四米的致命滑梯|疯狂倾泻进干涸的加州荒漠。",
        "rate": "+23%",
        "pitch": "-3Hz",
        "pre": 0.05,
        "post": 0.12,
    },
    {
        "id": "b04_dry_bed_and_waterfall",
        "text": "你看当年实拍的下游河床，|宽阔的主河道竟然彻底断流见底。|洪水在沙土里硬生生切出|两条近百公里的新峡谷，|还冲出一道二十四米高的沙漠瀑布，|顺着引水渠一路逆流疯狂啃噬！",
        "rate": "+23%",
        "pitch": "-2Hz",
        "pre": 0.05,
        "post": 0.14,
    },
    {
        "id": "b05_flood_and_hongkong_drop",
        "text": "盆地水面一路疯狂飙升，|突破一千平方公里红线，|峰值冲上一千三百五十平方公里。|把整个香港全境放进去，|这片荒漠巨海竟然还有富余，|逼得总统罗斯福亲自下令死守决口。",
        "rate": "+23%",
        "pitch": "-2Hz",
        "pre": 0.05,
        "post": 0.14,
    },
    {
        "id": "b06_railroad_steam_climax",
        "text": "南太平洋铁路被迫五次向高处迁轨。|最终两千多名工人跨河架起木桥，|重载蒸汽列车昼夜狂飙十五天，|硬生生往激流里倒进|三千多节车厢的巨石，|才在一九零七年二月彻底合龙！",
        "rate": "+24%",
        "pitch": "-2Hz",
        "pre": 0.05,
        "post": 0.14,
    },
    {
        "id": "b07_triptych_salt_ruins",
        "text": "河口虽被锁死，|没有出海口的巨海却留了下来。|五十年代它一度爆火成豪华度假村，|可在烈日蒸发与农田盐分倒灌下，|湖水比太平洋还咸百分之五十，|鱼群大批消失，|码头沦为满地盐壳的废墟。",
        "rate": "+22%",
        "pitch": "-3Hz",
        "pre": 0.05,
        "post": 0.44,  # 反转前蓄势呼吸
    },
    {
        "id": "b08_lithium_valley_reversal",
        "is_twist_start": True,
        "text": "就在所有人以为，|这片失误伤疤已经彻底废掉时，|二十一世纪迎来神级反转。|湖底滚烫的地热卤水之下，|科学家探明三百四十万吨碳酸锂，|当年的荒唐失误，|意外造就了全美最大的未来锂谷。",
        "rate": "+21%",
        "pitch": "-3Hz",
        "pre": 0.08,
        "post": 0.16,
    },
    {
        "id": "b09_pacific_ep04_teaser",
        "text": "一道三米宽的无闸豁口，|改写了加州一百二十年的命运。|下期时空多米诺，|坐标沉入一九七四年的太平洋深海，|一艘号称采矿的神秘巨轮，|究竟在水下五千米隐瞒了什么？|关注我，下期揭晓。",
        "rate": "+21%",
        "pitch": "-3Hz",
        "pre": 0.06,
        "post": 0.45,
    },
]


def probe_mp3(path: Path) -> float:
    from mutagen.mp3 import MP3

    return float(MP3(str(path)).info.length)


async def _tts(text: str, rate: str, pitch: str, out: Path) -> None:
    import edge_tts

    await edge_tts.Communicate(text.replace("|", ""), voice="zh-CN-YunjianNeural", rate=rate, pitch=pitch).save(str(out))


def build_voices(audio_dir: Path, norm_dir: Path, ffmpeg_exe: str) -> List[Dict[str, Any]]:
    audio_dir.mkdir(parents=True, exist_ok=True)
    norm_dir.mkdir(parents=True, exist_ok=True)
    cur = 0.0
    out = []
    print("[TTS-V9.6] 正在校验/合成 9 镜完整 2 分钟电影解说并统一响度...", flush=True)
    for idx, b in enumerate(BEATS, 1):
        mp3 = audio_dir / f"v95_{idx:02d}_{b['id']}.mp3"
        # b01–b06 保持原有配音文件以确保缓存镜头时长绝对一致；b07–b09 强制用统一 -3Hz 重合成
        if idx >= 7 or not mp3.exists():
            asyncio.run(_tts(b["text"], b["rate"], b["pitch"], mp3))
        # 全片每镜统一 RMS 响度归一化 (0.145) + 15ms/20ms 余弦防咔哒淡入淡出
        wav = norm_dir / f"v96_{idx:02d}_{b['id']}.wav"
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

        sp = len(clip) / float(SR)
        dur = b["pre"] + sp + b["post"]
        if idx == 1:
            dur = max(dur, 4.90)  # 保证首镜报纸+荧光笔+0.72s 撕报节奏饱满舒展
        item = dict(b)
        item.update(idx=idx, mp3=mp3, wav=wav, speech_sec=sp, duration_sec=dur, start_sec=cur, speech_start=cur + b["pre"], speech_end=cur + b["pre"] + sp, end_sec=cur + dur)
        cur += dur
        out.append(item)
        print(f"  -> {idx:02d} {b['id']:28s} | {item['start_sec']:6.2f}s–{item['end_sec']:6.2f}s ({dur:.2f}s, norm_rms=0.145)", flush=True)
    print(f"[TTS-V9.6] 完整成片总时长: {cur:.2f}s ({cur/60:.2f} 分钟)", flush=True)
    return out


# =============================================================================
# 2. 电影纪录片级去花字排版 + 活体蒸汽烟羽 + 转场与素材准备
# =============================================================================
def draw_cinema_headline(canvas: Image.Image, kicker: str, headline: str, y: int, alpha: float = 1.0, y_shift: int = 0, big_size: int = 72) -> None:
    """
    电影纪录片级去花字排版（彻底告别重黑描边剪映黄字！）：
      - 上行：宽字距极简等宽英文档案眉标（柔和拉丝琥珀金）
      - 主行：干净无重描边纯净奶白大字 + 柔和电影光学投影
      - 下方：2px 极细琥珀金横线居中收束
    """
    if alpha <= 0.02:
        return
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    yy = y + y_shift

    if kicker:
        fk = load_font(22, "mono")
        bk = d.textbbox((0, 0), kicker, font=fk)
        kx = (W - (bk[2] - bk[0])) // 2
        d.text((kx, yy + 2), kicker, fill=(0, 0, 0, int(145 * alpha)), font=fk)
        d.text((kx, yy), kicker, fill=(235, 202, 118, int(245 * alpha)), font=fk)
        yy += 38

    fh = load_font(big_size, "bold")
    bh = d.textbbox((0, 0), headline, font=fh)
    hw, hh = bh[2] - bh[0], bh[3] - bh[1]
    hx = (W - hw) // 2
    # 柔和自然投影（非生硬黑描边！）
    shad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shad).text((hx, yy + 5), headline, fill=(0, 0, 0, int(195 * alpha)), font=fh)
    shad = shad.filter(ImageFilter.GaussianBlur(7))
    ov = Image.alpha_composite(ov, shad)
    d = ImageDraw.Draw(ov)
    d.text((hx, yy), headline, fill=(252, 249, 242, int(255 * alpha)), font=fh)

    # 极细 2.5px 电影杂志琥珀金细线
    rule_w = min(hw + 24, 520)
    rx0 = (W - rule_w) // 2
    d.rectangle([rx0, yy + hh + 18, rx0 + rule_w, yy + hh + 21], fill=(224, 186, 88, int(215 * alpha)))
    canvas.alpha_composite(ov)


def add_top_scrim(canvas: Image.Image, h_px: int = 480, alpha_max: int = 165) -> None:
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for y in range(h_px):
        d.line([(0, y), (W, y)], fill=(10, 9, 8, int(alpha_max * (1 - y / float(h_px)) ** 1.4)))
    canvas.alpha_composite(ov)


def build_steam_puff_sprite() -> Image.Image:
    """预生成柔和的逆光蒸汽云团贴图，供 1906 蒸汽火车烟囱 & 地热电站持续活体升腾！"""
    sz = 180
    yy = np.linspace(-1, 1, sz, dtype=np.float32)[:, None]
    xx = np.linspace(-1, 1, sz, dtype=np.float32)[None, :]
    r2 = xx * xx + yy * yy
    a = np.clip(np.exp(-r2 * 2.8) * 0.55, 0, 1) * 255
    arr = np.zeros((sz, sz, 4), dtype=np.uint8)
    arr[:, :, 0], arr[:, :, 1], arr[:, :, 2] = 248, 236, 214
    arr[:, :, 3] = a.astype(np.uint8)
    return Image.fromarray(arr, mode="RGBA")


def overlay_living_steam(canvas: Image.Image, puff: Image.Image, emitters: List[Tuple[int, int, float, float]], t_sec: float, count: int = 16) -> None:
    """在实景图烟囱/冷却塔位置实时叠加柔和飘散的逆光蒸汽云，让静态史料照片真正呼吸起来！"""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for ex, ey, vx, vy in emitters:
        for k in range(count):
            phase = ((t_sec * 0.42) + k / float(count)) % 1.0
            px = int(ex + vx * phase + math.sin(phase * 6.0 + k) * 24)
            py = int(ey + vy * phase)
            sc = 0.45 + phase * 1.65
            alpha = math.sin(phase * math.pi) * 0.42
            if alpha <= 0.02:
                continue
            ns = max(12, int(puff.width * sc))
            sp = puff.resize((ns, ns), Image.Resampling.BILINEAR)
            a_ch = sp.split()[3].point(lambda v: int(v * alpha))
            sp.putalpha(a_ch)
            ov.alpha_composite(sp, (px - ns // 2, py - ns // 2))
    canvas.alpha_composite(ov)


def extract_video_frames_9x16(src: Path, out_dir: Path, n_frames: int, ffmpeg_exe: str, start_sec: float = 0.0, dur_sec: float = 5.0, warm_lut: bool = True, parchment: bool = False) -> List[Path]:
    """将 1080p 真实实景视频或纯净 3D 卫星地球无损裁切至 9:16 并套用统一 35mm 电影暖胶片调色。"""
    if out_dir.exists():
        cached = sorted(out_dir.glob("v_*.jpg"))
        if len(cached) >= n_frames - 2:
            print(f"[SEQ-CACHE] {src.name} -> 复用 {len(cached)} 帧 ({out_dir.name})", flush=True)
            return cached
    shutil.rmtree(out_dir, ignore_errors=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    fps_out = n_frames / max(0.5, dur_sec)
    if parchment:
        vf = f"fps={fps_out:.4f},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},eq=saturation=0.52:contrast=1.20:brightness=0.02,colorbalance=rs=0.07:gs=0.03:bs=-0.09:rm=0.05:bm=-0.07"
    elif warm_lut:
        vf = f"fps={fps_out:.4f},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},eq=saturation=0.82:contrast=1.20:brightness=-0.03,colorbalance=rs=0.08:gs=0.02:bs=-0.10:rm=0.06:bm=-0.08"
    else:
        vf = f"fps={fps_out:.4f},scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}"
    cmd = [ffmpeg_exe, "-y"]
    if start_sec > 0:
        cmd.extend(["-ss", f"{start_sec:.3f}"])
    cmd.extend(["-i", str(src), "-t", f"{dur_sec:.3f}", "-vf", vf, "-q:v", "3", str(out_dir / "v_%04d.jpg")])
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    files = sorted(out_dir.glob("v_*.jpg"))
    print(f"[SEQ] {src.name} -> {len(files)} 帧 ({out_dir.name})", flush=True)
    return files


def make_grain_frames(count: int = 6) -> List[np.ndarray]:
    rng = np.random.default_rng(1905)
    return [np.repeat(np.repeat(rng.normal(0.0, 6.2, (H // 2, W // 2, 1)).astype(np.float32), 2, axis=0), 2, axis=1) for _ in range(count)]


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
    f_mast, f_meta, f_head, f_sub, f_col = load_font(44, "serif"), load_font(18, "mono"), load_font(54, "serif"), load_font(28, "bold"), load_font(16, "serif")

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


def split_newspaper_two_halves(img: Image.Image) -> Tuple[Image.Image, Image.Image]:
    iw, ih = img.size
    seam_x = [(iw // 2 + int(28 * math.sin(y * 0.022 + 0.5) + 16 * math.cos(y * 0.068) + 8 * math.sin(y * 0.17)), y) for y in range(0, ih + 16, 16)]
    mask_l = Image.new("L", (iw, ih), 0)
    ImageDraw.Draw(mask_l).polygon([(0, 0)] + seam_x + [(0, ih)], fill=255)
    mask_r = Image.new("L", (iw, ih), 0)
    ImageDraw.Draw(mask_r).polygon([(iw, 0)] + seam_x + [(iw, ih)], fill=255)
    orig_a = img.split()[3]
    lh, rh = img.copy(), img.copy()
    ImageDraw.Draw(lh).line([(x - 4, y) for x, y in seam_x], fill=(248, 244, 234, 245), width=11)
    ImageDraw.Draw(rh).line([(x + 4, y) for x, y in seam_x], fill=(248, 244, 234, 245), width=11)
    lh.putalpha(ImageChops.darker(orig_a, mask_l))
    rh.putalpha(ImageChops.darker(orig_a, mask_r))
    return lh, rh


def build_hongkong_silhouette() -> Image.Image:
    cw, ch = 560, 400
    img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    nt = [(135, 118), (195, 76), (275, 58), (368, 66), (432, 96), (470, 148), (438, 198), (398, 212), (382, 244), (344, 238), (324, 214), (292, 236), (264, 226), (242, 198), (185, 206), (132, 184), (112, 148)]
    lan = [(78, 244), (128, 222), (194, 218), (222, 238), (198, 276), (138, 294), (82, 282)]
    hki = [(262, 258), (326, 254), (362, 274), (348, 304), (296, 308), (264, 286)]
    for poly in (nt, lan, hki):
        d.polygon(poly, fill=(255, 214, 74, 138), outline=(255, 248, 220, 248))
        d.line(poly + [poly[0]], fill=(255, 248, 220, 248), width=5, joint="curve")
    fb, fs = load_font(34, "bold"), load_font(24, "mono")
    b1, b2 = d.textbbox((0, 0), "香港全境", font=fb), d.textbbox((0, 0), "1,108 km²", font=fs)
    d.text((285 - (b1[2] - b1[0]) // 2, 114), "香港全境", fill=(255, 255, 255, 255), font=fb, stroke_width=3, stroke_fill=(24, 18, 10, 220))
    d.text((285 - (b2[2] - b2[0]) // 2, 158), "1,108 km²", fill=(255, 232, 132, 255), font=fs, stroke_width=3, stroke_fill=(24, 18, 10, 220))
    return img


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


def whip_pan(img_a: Image.Image, img_b: Image.Image, p01: float, axis: str = "h") -> Image.Image:
    t = clamp01(p01)
    e = 0.5 * (2.0 ** (14.0 * (t - 0.5))) if t < 0.5 else 1.0 - 0.5 * (2.0 ** (-14.0 * (t - 0.5)))
    blur = math.sin(t * math.pi)
    out = Image.new("RGB", (W, H), (10, 9, 8))
    if axis == "h":
        dx = int(W * e)
        out.paste(img_a.convert("RGB"), (-dx, 0))
        out.paste(img_b.convert("RGB"), (W - dx, 0))
        if blur > 0.08:
            arr = np.asarray(out, dtype=np.float32)
            k = max(3, int(blur * 54) | 1)
            cs = np.cumsum(np.pad(arr, ((0, 0), (k // 2 + 1, k // 2), (0, 0)), mode="edge"), axis=1)
            out = Image.fromarray(np.clip((cs[:, k:, :] - cs[:, :-k, :]) / float(k), 0, 255).astype(np.uint8), mode="RGB")
    else:
        dy = int(H * e)
        out.paste(img_a.convert("RGB"), (0, -dy))
        out.paste(img_b.convert("RGB"), (0, H - dy))
        if blur > 0.08:
            arr = np.asarray(out, dtype=np.float32)
            k = max(3, int(blur * 64) | 1)
            cs = np.cumsum(np.pad(arr, ((k // 2 + 1, k // 2), (0, 0), (0, 0)), mode="edge"), axis=0)
            out = Image.fromarray(np.clip((cs[k:, :, :] - cs[:-k, :, :]) / float(k), 0, 255).astype(np.uint8), mode="RGB")
    return out.convert("RGBA")


def apply_film_burn(canvas: Image.Image, intensity: float) -> Image.Image:
    """V9.7: neutral dark dip (no yellow leak). Only clearly visible at the very end of the window."""
    k = clamp01(intensity) ** 2.4 * 0.90
    if k <= 0.01:
        return canvas
    dark = Image.new("RGBA", (W, H), (8, 8, 10, int(255 * k)))
    out = canvas.convert("RGBA").copy()
    out.alpha_composite(dark)
    return out


def apply_torn_wipe(bg_old: Image.Image, bg_new: Image.Image, p01: float) -> Image.Image:
    cut_x = int(W * ease_out_expo(p01))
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
    nm = bg_new.copy().convert("RGBA")
    nm.putalpha(mask)
    out.alpha_composite(rim)
    out.alpha_composite(nm)
    return out


def draw_hand_circle(draw: ImageDraw.ImageDraw, cx: int, cy: int, rx: int, ry: int, p01: float, color=(208, 34, 28, 235), width: int = 7) -> None:
    steps = max(2, int(48 * ease_out_expo(p01)))
    pts = [(cx + math.cos(-math.pi * 0.5 + (i / 48.0) * math.pi * 2.08) * rx * (1 + 0.04 * math.sin(i * 0.4)),
            cy + math.sin(-math.pi * 0.5 + (i / 48.0) * math.pi * 2.08) * ry * (1 + 0.04 * math.sin(i * 0.4))) for i in range(steps + 1)]
    if len(pts) >= 2:
        draw.line(pts, fill=color, width=width, joint="curve")


def draw_hand_polyline(draw: ImageDraw.ImageDraw, pts: List[Tuple[int, int]], p01: float, color=(224, 36, 30, 245), width: int = 10) -> None:
    if p01 <= 0.01 or len(pts) < 2:
        return
    dense = []
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        for k in range(16):
            u = k / 16.0
            dense.append((x0 + (x1 - x0) * u + math.sin((i * 16 + k) * 0.8) * 2.4, y0 + (y1 - y0) * u + math.cos((i * 16 + k) * 0.7) * 2.4))
    dense.append(pts[-1])
    draw.line(dense[: max(2, int(len(dense) * ease_out_quint(p01)))], fill=color, width=width, joint="curve")


def prep_photo(path: Path, border_trim: float = 0.0, sepia: bool = False) -> Image.Image:
    im = Image.open(path).convert("RGB")
    if border_trim > 0:
        bx, by = int(im.width * border_trim), int(im.height * border_trim)
        im = im.crop((bx, by, im.width - bx, im.height - by))
    im = ImageEnhance.Contrast(im).enhance(1.20)
    im = ImageEnhance.Brightness(im).enhance(0.92)
    if sepia:
        arr = np.asarray(im, dtype=np.float32)
        g = arr.mean(axis=2, keepdims=True)
        im = Image.fromarray(np.concatenate([np.clip(g * 1.10 + 10, 0, 255), np.clip(g * 0.96 + 4, 0, 255), np.clip(g * 0.76, 0, 255)], axis=2).astype(np.uint8), mode="RGB")
    else:
        im = ImageEnhance.Color(im).enhance(1.08)
    return im


def neutralize_wb(im: Image.Image, strength: float = 0.6) -> Image.Image:
    arr = np.asarray(im.convert("RGB"), dtype=np.float32)
    m = arr.reshape(-1, 3).mean(axis=0)
    g = m.mean()
    gain = 1.0 + strength * (g / np.maximum(m, 1.0) - 1.0)
    return Image.fromarray(np.clip(arr * gain, 0, 255).astype(np.uint8), "RGB")


def affine_fit(im: Image.Image, tw: int, th: int, focus: Tuple[float, float], zoom: float, pan: Tuple[float, float] = (0.0, 0.0)) -> Image.Image:
    iw, ih = im.size
    base = max(tw / iw, th / ih) * zoom
    vw, vh = tw / base, th / base
    cx = max(vw * 0.5, min(iw - vw * 0.5, iw * focus[0] + pan[0]))
    cy = max(vh * 0.5, min(ih - vh * 0.5, ih * focus[1] + pan[1]))
    return im.transform((tw, th), Image.Transform.AFFINE, (vw / tw, 0.0, cx - vw * 0.5, 0.0, vh / th, cy - vh * 0.5), resample=Image.Resampling.BICUBIC)


def apply_thermal_amber_grade(im: Image.Image) -> Image.Image:
    """将卫星地球底片转为黑曜石地热琥珀夜视扫描质感（非矩形 PPT 卡片）。"""
    arr = np.asarray(im.convert("RGB"), dtype=np.float32) / 255.0
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    dark = np.clip((lum - 0.10) * 1.45, 0.0, 1.0)
    r = np.clip(18.0 + dark * 228.0, 0, 255)
    g = np.clip(14.0 + (dark ** 1.35) * 146.0, 0, 255)
    b = np.clip(16.0 + (dark ** 2.2) * 58.0, 0, 255)
    return Image.fromarray(np.stack([r, g, b], axis=2).astype(np.uint8), mode="RGB").convert("RGBA")


def overlay_dust_embers(canvas: Image.Image, t_sec: float, color=(248, 224, 175), count: int = 28, direction: float = -1.0) -> None:
    """叠加轻微漂浮盐粒（direction>0）或上升金色地热热尘粒子（direction<0）。"""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for k in range(count):
        seed = (k * 137.5) % 100.0
        phase = ((t_sec * (0.16 + (k % 5) * 0.04)) + k / float(count)) % 1.0
        px = int(((seed * 19.7 + math.sin(phase * 5.2 + k) * 38.0 + phase * 65.0 * (1 if k % 2 == 0 else -1)) % (W - 40)) + 20)
        py = int(H * (1.0 - phase) if direction < 0 else H * phase)
        r = 2 + (k % 3)
        alpha = int(math.sin(phase * math.pi) * (135 + (k % 4) * 25))
        if alpha > 8:
            d.ellipse([px - r, py - r, px + r, py + r], fill=(color[0], color[1], color[2], alpha))
    canvas.alpha_composite(ov)


def draw_radar_pulse(draw: ImageDraw.ImageDraw, cx: int, cy: int, t_sec: float, color=(238, 178, 66), max_r: int = 190) -> None:
    for ring in range(3):
        p = ((t_sec * 0.55) + ring / 3.0) % 1.0
        r = int(24 + ease_out_quint(p) * max_r)
        a = int((1.0 - p) ** 1.3 * 220)
        if a > 6:
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(color[0], color[1], color[2], a), width=3)


def draw_gold_stat_counter(canvas: Image.Image, num_text: str, sub_text: str, y: int, alpha: float = 1.0) -> None:
    """纯净无框电影金色数据大字跳变（无白底卡片），用于锂谷 340 万吨宏观特写。"""
    if alpha <= 0.02:
        return
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    f_num = load_font(104, "bold")
    f_sub = load_font(28, "bold")
    d = ImageDraw.Draw(ov)
    bn = d.textbbox((0, 0), num_text, font=f_num)
    nw, nh = bn[2] - bn[0], bn[3] - bn[1]
    nx = (W - nw) // 2
    shad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shad).text((nx, y + 6), num_text, fill=(0, 0, 0, int(210 * alpha)), font=f_num)
    shad = shad.filter(ImageFilter.GaussianBlur(8))
    ov = Image.alpha_composite(ov, shad)
    d = ImageDraw.Draw(ov)
    d.text((nx, y), num_text, fill=(248, 214, 108, int(255 * alpha)), font=f_num)
    rw = min(nw + 36, 560)
    rx0 = (W - rw) // 2
    d.rectangle([rx0, y + nh + 22, rx0 + rw, y + nh + 25], fill=(232, 192, 92, int(225 * alpha)))
    bs = d.textbbox((0, 0), sub_text, font=f_sub)
    sx = (W - (bs[2] - bs[0])) // 2
    d.text((sx, y + nh + 40 + 2), sub_text, fill=(0, 0, 0, int(175 * alpha)), font=f_sub)
    d.text((sx, y + nh + 40), sub_text, fill=(246, 240, 228, int(245 * alpha)), font=f_sub)
    canvas.alpha_composite(ov)


def apply_sun_flare_sweep(canvas: Image.Image, p01: float) -> Image.Image:
    """在航拍金光大地上扫过一道柔和黄金小时斜向光学晕光。"""
    arr = np.asarray(canvas.convert("RGB"), dtype=np.float32)
    yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    fx = 0.15 + 0.72 * ease_in_out_cubic(p01)
    fy = 0.34 + 0.14 * math.sin(p01 * math.pi)
    flare = np.exp(-((xx - fx) ** 2 * 2.6 + (yy - fy) ** 2 * 5.2)) * (0.28 + 0.18 * math.sin(p01 * math.pi))
    arr[:, :, 0] = np.clip(arr[:, :, 0] * 1.08 + flare * 255.0, 0, 255)
    arr[:, :, 1] = np.clip(arr[:, :, 1] * 1.02 + flare * 195.0, 0, 255)
    arr[:, :, 2] = np.clip(arr[:, :, 2] * 0.90 + flare * 92.0, 0, 255)
    return Image.fromarray(arr.astype(np.uint8), mode="RGB").convert("RGBA")


def build_deep_ocean_frame(t_sec: float) -> Image.Image:
    yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, W, dtype=np.float32)[None, :]
    base_r = 4.0 + 6.0 * (1.0 - yy)
    base_g = 10.0 + 22.0 * (1.0 - yy)
    base_b = 14.0 + 26.0 * (1.0 - yy)
    field = (
        np.sin(xx * 7.1 + yy * 3.3 + t_sec * 0.12)
        + 0.8 * np.sin(xx * 3.7 - yy * 6.4 - t_sec * 0.09)
        + 0.6 * np.sin((xx + yy) * 11.3 + t_sec * 0.07)
    )
    contour = (np.abs(((field * 3.2) % 1.0) - 0.5) < 0.035).astype(np.float32) * (0.55 + 0.45 * (1.0 - yy))
    r = base_r + contour * 10.0
    g = base_g + contour * 34.0
    b = base_b + contour * 40.0
    arr = np.stack([np.broadcast_to(r, (H, W)), np.broadcast_to(g, (H, W)), np.broadcast_to(b, (H, W))], axis=2)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB").convert("RGBA")


def draw_sonar_sweep(canvas: Image.Image, cx: int, cy: int, radius: int, t_sec: float, depth_m: int) -> None:
    """太平洋深海五千米声呐旋转扫描扇区 + 动态下潜深度读数。"""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    for rr in (int(radius * 0.42), int(radius * 0.72), radius):
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(108, 206, 224, 95), width=2)
    d.line([(cx - radius, cy), (cx + radius, cy)], fill=(108, 206, 224, 70), width=1)
    d.line([(cx, cy - radius), (cx, cy + radius)], fill=(108, 206, 224, 70), width=1)
    ang = (t_sec * 115.0) % 360.0
    for step in range(18):
        a0 = ang - step * 2.5
        a1 = a0 - 2.6
        alpha = int(115 * (1.0 - step / 18.0) ** 1.6)
        d.pieslice([cx - radius, cy - radius, cx + radius, cy + radius], start=a1, end=a0, fill=(94, 212, 232, alpha))
    draw_radar_pulse(d, cx, cy, t_sec, color=(244, 198, 92), max_r=int(radius * 0.85))
    f_d = load_font(42, "mono")
    f_c = load_font(22, "mono")
    d_txt = f"-{depth_m:,}m"
    c_txt = "40.00°N · 179.90°W"
    bd = d.textbbox((0, 0), d_txt, font=f_d)
    dx = max(48, min(W - (bd[2] - bd[0]) - 48, cx - (bd[2] - bd[0]) // 2))
    dy = cy + radius + 28
    d.text((dx, dy + 2), d_txt, fill=(0, 0, 0, 195), font=f_d)
    d.text((dx, dy), d_txt, fill=(248, 214, 108, 250), font=f_d)
    bc = d.textbbox((0, 0), c_txt, font=f_c)
    cx_t = max(48, min(W - (bc[2] - bc[0]) - 48, cx - (bc[2] - bc[0]) // 2))
    d.text((cx_t, dy + 54 + 2), c_txt, fill=(0, 0, 0, 185), font=f_c)
    d.text((cx_t, dy + 54), c_txt, fill=(176, 228, 238, 235), font=f_c)
    canvas.alpha_composite(ov)


# =============================================================================
# 3. 逐镜生成全部 9 段独立电影片段（既用于最终无损拼接，也直接导入剪映多轨草稿！）
# =============================================================================
def render_all_beat_clips(beats: List[Dict[str, Any]], ffmpeg_exe: str) -> List[Path]:
    clips_dir = WORK_DIR / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    # 预解码 4 段纯净无字 3D 卫星地球 + 2 段 1080p 真实实景动态视频（均统一 35mm 暖电影调色）
    seq_breach = extract_video_frames_9x16(CLEAN_EARTH_DIR / "clean_01_breach_dive.mp4", WORK_DIR / "seq_breach", 180, ffmpeg_exe, 0.0, 3.0, parchment=True)
    seq_valley = extract_video_frames_9x16(CLEAN_EARTH_DIR / "clean_02_valley_glide.mp4", WORK_DIR / "seq_valley", 180, ffmpeg_exe, 0.0, 3.0, parchment=True)
    seq_flood = extract_video_frames_9x16(CLEAN_EARTH_DIR / "clean_03_basin_flood.mp4", WORK_DIR / "seq_flood", 180, ffmpeg_exe, 0.0, 3.0, parchment=True)
    seq_pacific = extract_video_frames_9x16(CLEAN_EARTH_DIR / "clean_04_pacific_pullout.mp4", WORK_DIR / "seq_pacific", 220, ffmpeg_exe, 0.0, 3.0, parchment=True)

    seq_rapids = extract_video_frames_9x16(REAL_VIDEO_DIR / "real_rapids.webm", WORK_DIR / "seq_rapids", 180, ffmpeg_exe, 1.5, 6.5, warm_lut=True)
    seq_dam_wf = extract_video_frames_9x16(REAL_VIDEO_DIR / "real_flood_dam.webm", WORK_DIR / "seq_dam_wf", 180, ffmpeg_exe, 1.0, 6.5, warm_lut=True)

    grains = make_grain_frames(6)
    vig = build_vignette_mask(0.42)
    desk_bg = build_archival_desk()
    steam_puff = build_steam_puff_sprite()
    hk_sil = build_hongkong_silhouette()

    np_base, hl_rect, yr_pos = build_vintage_1905_newspaper()
    np_done = np_base.copy()
    x0, y0, x1, y1 = hl_rect
    hl_full = Image.new("RGB", np_done.size, (255, 255, 255))
    ImageDraw.Draw(hl_full).rounded_rectangle([x0, y0, x1, y1], radius=8, fill=(255, 224, 72))
    np_done_rgb = ImageChops.multiply(np_done.convert("RGB"), hl_full)
    np_done_rgb.putalpha(np_done.split()[3])
    draw_hand_circle(ImageDraw.Draw(np_done_rgb), yr_pos[0], yr_pos[1], 66, 26, 1.0, color=(205, 28, 24, 240), width=6)
    np_lh, np_rh = split_newspaper_two_halves(np_done_rgb)

    im_1903 = prep_photo(EP_ASSETS / "08_canal_break_1903.jpg", border_trim=0.06, sepia=True)
    im_1905_dry = prep_photo(EP_ASSETS / "02_intake_1905.jpg", sepia=True)
    im_aerial = prep_photo(EP_ASSETS / "03_aerial_south.jpg")
    aerial_fixed = affine_fit(im_aerial, W, H, (0.36, 0.46), 1.06).convert("RGBA")
    im_train = prep_photo(EP_ASSETS / "cover_art_raw.jpg")
    im_salt = prep_photo(EP_ASSETS / "04_salty_beach.jpg")
    im_ruins = neutralize_wb(prep_photo(EP_ASSETS / "10_marina_boat.jpg"), 0.55)
    im_pond = prep_photo(EP_ASSETS / "07_salt_pond.jpg")
    im_geo = prep_photo(EP_ASSETS / "06_geothermal_lithium.jpg")
    im_bones = prep_photo(EP_ASSETS / "11_tilapia_bones.jpg")
    im_aerial_wide = neutralize_wb(prep_photo(EP_ASSETS / "01_desert_sea_aerial.jpg"), 0.65)

    lake_pts = [(16, 420), (240, 412), (445, 456), (735, 474), (998, 514), (1018, 562), (830, 608), (545, 662), (285, 700), (62, 678), (16, 420)]
    clip_paths: List[Path] = []
    global_fi = 0

    for b in beats:
        bid = b["id"]
        dur = float(b["duration_sec"])
        n_f = max(20, int(round(dur * FPS)))
        out_mp4 = clips_dir / f"{b['idx']:02d}_{bid}.mp4"
        # b01–b05 视觉无改动时，若时长一致则直接无损复用，仅精修重渲 b06–b09！
        if b["idx"] <= 5 and out_mp4.exists():
            cdur = probe_video_duration(out_mp4, ffmpeg_exe)
            if cdur > 0 and abs(cdur - dur) <= 0.15:
                print(f"[CLIP-CACHE {b['idx']}/{len(beats)}] 复用 {out_mp4.name} ({cdur:.2f}s)", flush=True)
                clip_paths.append(out_mp4)
                global_fi += n_f
                continue

        fdir = WORK_DIR / f"_tmp_{bid}"
        shutil.rmtree(fdir, ignore_errors=True)
        fdir.mkdir(parents=True, exist_ok=True)
        print(f"[CLIP {b['idx']}/{len(beats)}] 渲染 {bid} ({dur:.2f}s / {n_f} 帧)...", flush=True)

        for fi in range(n_f):
            u = fi / float(max(1, n_f - 1))
            u_step = math.floor(u * 36.0) / 36.0
            t_local = fi / float(FPS)
            grain = grains[(global_fi // 2) % len(grains)]
            global_fi += 1

            if bid == "b01_newspaper_result_bomb":
                # 0.00–0.85：报纸砸桌+黄荧光笔+红圈；最后 0.72s（0.85–1.00）舒缓利落 S 曲线整页左右撕开！
                rip_start = max(0.75, 1.0 - 0.72 / dur)
                if u < rip_start:
                    lu = u / rip_start
                    canvas = desk_bg.copy().convert("RGBA")
                    eb = ease_out_back(lu / 0.22, s=1.5)
                    scale = 1.24 - 0.22 * eb + ease_out_quint(lu) * 0.04
                    cy = int(1090 + (1.0 - eb) * 350)
                    np_c = np_base.copy()
                    hl_p = ease_out_expo((math.floor(lu * 30) / 30 - 0.18) / 0.36)
                    if hl_p > 0.01:
                        rgb_b = np_c.convert("RGB")
                        hl_l = Image.new("RGB", rgb_b.size, (255, 255, 255))
                        ImageDraw.Draw(hl_l).rounded_rectangle([x0, y0, max(x0 + 4, int(x0 + (x1 - x0) * hl_p)), y1], radius=8, fill=(255, 224, 72))
                        m = ImageChops.multiply(rgb_b, hl_l)
                        m.putalpha(np_c.split()[3])
                        np_c = m
                    cp = clamp01((math.floor(lu * 30) / 30 - 0.38) / 0.28)
                    if cp > 0.01:
                        draw_hand_circle(ImageDraw.Draw(np_c), yr_pos[0], yr_pos[1], 66, 26, cp, color=(205, 28, 24, 240), width=6)
                    paste_shadowed(canvas, np_c, (W // 2, cy), -11.0 + 7.8 * eb, scale=scale)
                    draw_cinema_headline(canvas, "CALIFORNIA · FEBRUARY 1905", "荒漠中央凭空多出一片海", 275, alpha=ease_out_expo(lu / 0.22), y_shift=int((1 - ease_out_expo(lu / 0.22)) * 24), big_size=74)
                else:
                    # 0.72s 黄金 S 曲线整页撕开：清晰看到撕裂瞬间，再优雅利落飞出画外！
                    rp = clamp01((u - rip_start) / (1.0 - rip_start))
                    e_rip = ease_in_out_cubic(rp)
                    earth_peek = Image.open(seq_valley[min(len(seq_valley) - 1, int(rp * 8))]).convert("RGBA")
                    canvas = Image.blend(desk_bg.convert("RGBA"), earth_peek, ease_in_out_cubic(rp))
                    sep_x = int(880 * e_rip)
                    drop_y = int(110 * (rp ** 2))
                    if sep_x < 850:
                        paste_shadowed(canvas, np_lh, (W // 2 - sep_x, 1090 + drop_y), -3.2 + 22.0 * e_rip, scale=1.06 + 0.08 * e_rip)
                        paste_shadowed(canvas, np_rh, (W // 2 + sep_x, 1090 + drop_y), -3.2 - 22.0 * e_rip, scale=1.06 + 0.08 * e_rip)
                    draw_cinema_headline(canvas, "CALIFORNIA · FEBRUARY 1905", "荒漠中央凭空多出一片海", 275, alpha=max(0.0, 1.0 - rp * 1.6), big_size=74)

            elif bid == "b02_elevation_and_1903":
                # 前 52% 纯净 3D 卫星山谷滑翔（+30m → -84m）；水平甩镜切入满屏 1903 淤塞老照片！
                def r2a(lu):
                    im = Image.open(seq_valley[min(len(seq_valley) - 1, int(lu * (len(seq_valley) - 1)))]).convert("RGBA")
                    add_top_scrim(im, 450, 160)
                    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    d = ImageDraw.Draw(ov)
                    draw_hand_polyline(d, [(855, 1185), (675, 1020), (505, 865), (385, 745)], clamp01(lu / 0.55), color=(222, 38, 32, 245), width=11)
                    fm = load_font(34, "bold")
                    if lu > 0.08:
                        d.text((610, 1215), "科罗拉多河  +30m", fill=(252, 246, 232, 255), font=fm, stroke_width=3, stroke_fill=(18, 14, 10, 220))
                    if lu > 0.42:
                        d.text((165, 675), "索尔顿盆地  -84m", fill=(248, 214, 102, 255), font=fm, stroke_width=3, stroke_fill=(18, 14, 10, 220))
                    im.alpha_composite(ov)
                    draw_cinema_headline(im, "ELEVATION DIFFERENTIAL · 114M", "一百一十四米致命滑梯", 268, alpha=ease_out_expo(lu / 0.22), big_size=70)
                    return im

                def r2b(lu):
                    im = affine_fit(im_1903, W, H, (0.50, 0.52), 1.04 + 0.20 * ease_out_quint(lu)).convert("RGBA")
                    add_top_scrim(im, 450, 175)
                    draw_cinema_headline(im, "ARCHIVAL RECORD · 1904", "主闸淤死 · 工程师铤而走险", 268, alpha=ease_out_expo(lu / 0.22), big_size=64)
                    return im

                if u < 0.50:
                    canvas = r2a(u / 0.50)
                elif u < 0.56:
                    canvas = whip_pan(r2a(1.0), r2b(0.0), (u - 0.50) / 0.06, "h")
                else:
                    canvas = r2b((u - 0.56) / 0.44)

            elif bid == "b03_breach_and_live_rapids":
                # 前 45% 纯净 3D 卫星俯冲决口；水平甩镜切入「1080p 真实加州狂涌激流实拍视频」！
                def r3a(lu):
                    im = Image.open(seq_breach[min(len(seq_breach) - 1, int(lu * (len(seq_breach) - 1)))]).convert("RGBA")
                    add_top_scrim(im, 460, 165)
                    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    d = ImageDraw.Draw(ov)
                    draw_hand_polyline(d, [(725, 735), (610, 855), (545, 955)], clamp01(lu / 0.45), color=(224, 38, 32, 248), width=11)
                    if lu > 0.28:
                        draw_hand_circle(d, 540, 960, 96, 74, clamp01((lu - 0.28) / 0.35), color=(248, 212, 92, 245), width=7)
                    im.alpha_composite(ov)
                    draw_cinema_headline(im, "LOWER MEXICAN INTAKE · 3M CUT", "偷切三米宽无闸临时豁口", 268, alpha=ease_out_expo(lu / 0.22), big_size=68)
                    return im

                def r3b(lu):
                    im = Image.open(seq_rapids[min(len(seq_rapids) - 1, int(lu * (len(seq_rapids) - 1)))]).convert("RGBA")
                    add_top_scrim(im, 460, 175)
                    draw_cinema_headline(im, "SPRING FLOOD · 1905", "整条大河全线撕碎河堤", 268, alpha=ease_out_expo(lu / 0.22), big_size=70)
                    return im

                if u < 0.44:
                    canvas = r3a(u / 0.44)
                elif u < 0.50:
                    canvas = whip_pan(r3a(1.0), r3b(0.0), (u - 0.44) / 0.06, "h")
                else:
                    canvas = r3b((u - 0.50) / 0.50)

            elif bid == "b04_dry_bed_and_waterfall":
                # 前 46% 满屏 1905 干涸河床旧照；垂直甩镜切入「1080p 真实奔涌大瀑布实拍视频」！
                def r4a(lu):
                    im = affine_fit(im_1905_dry, W, H, (0.50, 0.56), 1.03 + 0.22 * ease_out_quint(lu)).convert("RGBA")
                    add_top_scrim(im, 460, 180)
                    draw_cinema_headline(im, "DOWNSTREAM BED · 1905", "下游主河道彻底断流见底", 268, alpha=ease_out_expo(lu / 0.22), big_size=68)
                    return im

                def r4b(lu):
                    im = Image.open(seq_dam_wf[min(len(seq_dam_wf) - 1, int(lu * (len(seq_dam_wf) - 1)))]).convert("RGBA")
                    add_top_scrim(im, 460, 175)
                    draw_cinema_headline(im, "HEADWARD EROSION · 24M FALLS", "二十四米沙漠瀑布逆流啃噬", 268, alpha=ease_out_expo(lu / 0.22), big_size=64)
                    return im

                if u < 0.46:
                    canvas = r4a(u / 0.46)
                elif u < 0.52:
                    canvas = whip_pan(r4a(1.0), r4b(0.0), (u - 0.46) / 0.06, "v")
                else:
                    canvas = r4b((u - 0.52) / 0.48)

            elif bid == "b05_flood_and_hongkong_drop":
                # 前 38% 纯净 3D 卫星洪水扩张；手撕纸横扫切入高空航拍 + 像素级红线描湖 + 香港全境版图轮廓空降砸进湖面！
                if u < 0.38:
                    lu = u / 0.38
                    canvas = Image.open(seq_flood[min(len(seq_flood) - 1, int(lu * (len(seq_flood) - 1)))]).convert("RGBA")
                    add_top_scrim(canvas, 480, 175)
                    num = int(round(1350 * ease_out_quint(lu)))
                    draw_cinema_headline(canvas, "SALTON BASIN FLOOD AREA", f"{num:,} 平方公里", 268, alpha=1.0, big_size=92)
                else:
                    lu = (u - 0.38) / 0.62
                    lu_step = math.floor(lu * 24.0) / 24.0
                    nv = aerial_fixed.copy()
                    add_top_scrim(nv, 400, 155)
                    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    if lu > 0.08:
                        draw_hand_polyline(ImageDraw.Draw(ov), lake_pts, clamp01((lu_step - 0.08) / 0.38), color=(224, 36, 30, 248), width=10)
                    nv.alpha_composite(ov)
                    if lu > 0.32:
                        eb = ease_out_back((lu - 0.32) / 0.20, s=1.8)
                        paste_shadowed(nv, hk_sil, (410, 565), angle=-6.0, scale=max(0.3, 1.48 - 0.60 * eb), offset=(12, 16))
                        if 0.40 <= lu <= 0.46:
                            nv = ImageChops.offset(nv, int(math.sin(fi * 3.0) * 6), int(math.cos(fi * 2.7) * 5))
                    draw_cinema_headline(nv, "PEAK AREA · 1,350 KM²", "装得下整个香港还有富余", 252, alpha=ease_out_expo((lu - 0.05) / 0.18), big_size=66)
                    canvas = apply_torn_wipe(Image.open(seq_flood[-1]).convert("RGBA"), nv, lu / 0.13) if lu < 0.13 else nv

            elif bid == "b06_railroad_steam_climax":
                # 前 34% 纯净 3D 决口高空追踪；胶片漏光切入「2.5D 活体冒烟 1906 蒸汽火车木桥抛石」电影高潮！
                if u < 0.34:
                    lu = u / 0.34
                    canvas = Image.open(seq_breach[min(len(seq_breach) - 1, int(lu * (len(seq_breach) - 1)))]).convert("RGBA")
                    add_top_scrim(canvas, 460, 170)
                    draw_cinema_headline(canvas, "SOUTHERN PACIFIC RAILROAD", "铁轨被迫五次向高处迁改", 268, alpha=ease_out_expo(lu / 0.22), big_size=66)
                    if lu > 0.80:
                        canvas = apply_film_burn(canvas, ((lu - 0.80) / 0.20) * 0.92)
                else:
                    lu = (u - 0.34) / 0.66
                    z = 1.02 + 0.16 * ease_out_quint(lu)
                    canvas = affine_fit(im_train, W, H, (0.50, 0.55), z, (math.sin(t_local * 0.8) * 6.0, 0.0)).convert("RGBA")
                    # 2.5D 活体逆光蒸汽从 1906 蒸汽机车烟囱滚滚升腾 + 桥下巨石水雾飘散！
                    overlay_living_steam(canvas, steam_puff, [(640, 1080, -240, -340), (465, 1290, -110, -200)], t_local, count=14)
                    add_top_scrim(canvas, 500, 180)
                    draw_cinema_headline(canvas, "FEB 11, 1907 · CLOSURE", "十五天倾倒三千车巨石合龙", 268, alpha=ease_out_expo(lu / 0.20), big_size=64)
                    if lu < 0.14:
                        canvas = apply_film_burn(canvas, (1.0 - lu / 0.14) * 0.92)

            elif bid == "b07_triptych_salt_ruins":
                # 4 镜高频视觉接力（每镜 <= 3.1s，彻底告别单图站桩）：三联屏 → 废墟游艇推进 → 鱼骨微距+盐尘 → 盐塘拉远入暗蓄势
                def r7a(lu):
                    c = Image.new("RGBA", (W, H), (10, 9, 8, 255))
                    sh = 640
                    e1 = ease_out_expo(lu / 0.18)
                    c.paste(affine_fit(im_salt, W, sh, (0.50, 0.58), 1.05 + 0.10 * lu).convert("RGBA"), (int(-W * (1 - e1)), 0))
                    if lu >= 0.12:
                        e2 = ease_out_expo((lu - 0.12) / 0.18)
                        c.paste(affine_fit(im_ruins, W, sh, (0.48, 0.52), 1.05 + 0.10 * lu).convert("RGBA"), (int(W * (1 - e2)), sh))
                    if lu >= 0.24:
                        e3 = ease_out_expo((lu - 0.24) / 0.18)
                        c.paste(affine_fit(im_pond, W, sh, (0.50, 0.58), 1.04 + 0.10 * lu).convert("RGBA"), (int(-W * (1 - e3)), sh * 2))
                    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    d = ImageDraw.Draw(ov)
                    d.line([(0, sh), (W, sh)], fill=(246, 240, 224, 240), width=5)
                    d.line([(0, sh * 2), (W, sh * 2)], fill=(246, 240, 224, 240), width=5)
                    ft = load_font(32, "bold")
                    if lu > 0.12:
                        d.text((46, sh - 70), "01 · 盐度比太平洋高 50%", fill=(252, 228, 128, 255), font=ft, stroke_width=3, stroke_fill=(14, 10, 8, 230))
                    if lu > 0.24:
                        d.text((46, sh * 2 - 70), "02 · 昔日豪华游艇码头荒废", fill=(252, 248, 240, 255), font=ft, stroke_width=3, stroke_fill=(14, 10, 8, 230))
                    if lu > 0.36:
                        d.text((46, sh * 3 - 80), "03 · 无出海口蒸发死循环", fill=(252, 228, 128, 255), font=ft, stroke_width=3, stroke_fill=(14, 10, 8, 230))
                    c.alpha_composite(ov)
                    add_top_scrim(c, 360, 165)
                    draw_cinema_headline(c, "ECOLOGICAL RECOIL", "盐度飙升 · 昔日奇迹沦为废墟", 198, alpha=ease_out_expo(lu / 0.22), big_size=60)
                    if lu > 0.82:
                        c = apply_film_burn(c, ((lu - 0.82) / 0.18) * 0.90)
                    return c

                def r7b(lu):
                    c = affine_fit(im_ruins, W, H, (0.48, 0.52), 1.04 + 0.14 * ease_out_quint(lu), (math.sin(lu * 2.5) * 14.0, 0.0)).convert("RGBA")
                    add_top_scrim(c, 500, 215)
                    draw_cinema_headline(c, "RESORT TO RUIN · 1960s", "昔日豪华码头彻底荒废", 268, alpha=ease_out_expo(lu / 0.25), big_size=66)
                    return c

                def r7c(lu):
                    c = affine_fit(im_bones, W, H, (0.52, 0.50), 1.03 + 0.15 * ease_out_quint(lu)).convert("RGBA")
                    overlay_dust_embers(c, t_local, color=(236, 232, 218), count=26, direction=0.4)
                    add_top_scrim(c, 480, 185)
                    draw_cinema_headline(c, "SALINITY +50% · MASS DIE-OFF", "湖水比太平洋更咸 · 鱼群大批消失", 268, alpha=ease_out_expo(lu / 0.25), big_size=56)
                    return c

                def r7d(lu):
                    c = affine_fit(im_pond, W, H, (0.50, 0.55), 1.16 - 0.13 * ease_out_quint(lu)).convert("RGBA")
                    add_top_scrim(c, 460, 175)
                    draw_cinema_headline(c, "ENDORHEIC BASIN", "沦为满地盐壳的地理伤疤", 268, alpha=ease_out_expo(lu / 0.25), big_size=64)
                    if lu > 0.45:
                        dark = Image.new("RGBA", (W, H), (6, 6, 8, int(205 * ((lu - 0.45) / 0.55))))
                        c.alpha_composite(dark)
                    return c

                if u < 0.44:
                    canvas = r7a(u / 0.44)
                elif u < 0.64:
                    lu = (u - 0.44) / 0.20
                    canvas = r7b(lu)
                    if lu < 0.22:
                        canvas = apply_film_burn(canvas, (1.0 - lu / 0.22) * 0.88)
                elif u < 0.69:
                    canvas = whip_pan(r7b(1.0), r7c(0.0), (u - 0.64) / 0.05, "h")
                elif u < 0.83:
                    canvas = r7c((u - 0.69) / 0.14)
                elif u < 0.88:
                    canvas = whip_pan(r7c(1.0), r7d(0.0), (u - 0.83) / 0.05, "v")
                else:
                    canvas = r7d((u - 0.88) / 0.12)

            elif bid == "b08_lithium_valley_reversal":
                # 4 镜高频反转推演：热成像 3D 卫星倒扫 → 地热卤水电站活体蒸汽 → 微距 340 万吨跳字 → 全景金光航拍（100%裁掉机翼）
                def r8a(lu):
                    idx_f = max(0, min(len(seq_flood) - 1, int((1.0 - lu) * (len(seq_flood) - 1))))
                    c = apply_thermal_amber_grade(Image.open(seq_flood[idx_f]))
                    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    d = ImageDraw.Draw(ov)
                    draw_radar_pulse(d, 520, 960, t_local, color=(248, 192, 74), max_r=220)
                    sy = int(420 + ((lu * 1.4) % 1.0) * 1120)
                    for dy in range(-28, 29):
                        a_l = int(95 * (1.0 - abs(dy) / 29.0) ** 2)
                        d.line([(0, sy + dy), (W, sy + dy)], fill=(248, 188, 72, a_l))
                    c.alpha_composite(ov)
                    add_top_scrim(c, 480, 175)
                    draw_cinema_headline(c, "21ST CENTURY · PLOT TWIST", "百年地理伤疤迎来神级反转", 268, alpha=ease_out_expo(lu / 0.25), big_size=64)
                    return c

                def r8b(lu):
                    z = 1.02 + 0.12 * ease_out_quint(lu)
                    c = affine_fit(im_geo, W, H, (0.54, 0.50), z).convert("RGBA")
                    overlay_living_steam(c, steam_puff, [(680, 680, 140, -340), (840, 740, 120, -300)], t_local, count=15)
                    add_top_scrim(c, 480, 175)
                    draw_cinema_headline(c, "GEOTHERMAL BRINE · SALTON SEA", "湖底滚烫卤水暗藏天量宝藏", 268, alpha=ease_out_expo(lu / 0.24), big_size=64)
                    if lu > 0.80:
                        c = apply_film_burn(c, ((lu - 0.80) / 0.20) * 0.90)
                    return c

                def r8c(lu):
                    z = 1.55 + 0.17 * ease_out_quint(lu)
                    c = affine_fit(im_geo, W, H, (0.35, 0.62), z).convert("RGBA")
                    c = ImageEnhance.Contrast(c.convert("RGB")).enhance(1.18).convert("RGBA")
                    c.alpha_composite(Image.new("RGBA", (W, H), (8, 8, 10, 72)))
                    overlay_dust_embers(c, t_local, color=(252, 212, 112), count=32, direction=-1.0)
                    val = int(round(340 * ease_out_quint(clamp01(lu / 0.72))))
                    draw_gold_stat_counter(c, f"{val:,} 万吨", "探明碳酸锂储量 · LITHIUM CARBONATE", 480, alpha=ease_out_expo(lu / 0.22))
                    add_top_scrim(c, 340, 145)
                    if lu < 0.20:
                        c = apply_film_burn(c, (1.0 - lu / 0.20) * 0.90)
                    return c

                def r8d(lu):
                    z = 1.24 + 0.12 * ease_out_quint(lu)
                    c = affine_fit(im_aerial_wide, W, H, (0.50, 0.58), z).convert("RGBA")
                    add_top_scrim(c, 500, 215)
                    draw_cinema_headline(c, "AMERICA'S LITHIUM VALLEY", "百年失误意外造就全美最大锂谷", 268, alpha=ease_out_expo(lu / 0.24), big_size=60)
                    return c

                if u < 0.24:
                    canvas = r8a(u / 0.24)
                elif u < 0.29:
                    canvas = whip_pan(r8a(1.0), r8b(0.0), (u - 0.24) / 0.05, "h")
                elif u < 0.52:
                    canvas = r8b((u - 0.29) / 0.23)
                elif u < 0.76:
                    canvas = r8c((u - 0.52) / 0.24)
                elif u < 0.81:
                    canvas = whip_pan(r8c(1.0), r8d(0.0), (u - 0.76) / 0.05, "v")
                else:
                    canvas = r8d((u - 0.81) / 0.19)

            else:  # b09_pacific_ep04_teaser
                # 3 段全速无拖拽收尾：全速山谷回顾 → 全速拉向太平洋 → 声呐旋转扫描 + -5,000m 下潜深海（绝不剧透谜底！）
                if u < 0.28:
                    lu = u / 0.28
                    canvas = Image.open(seq_valley[min(len(seq_valley) - 1, int(lu * (len(seq_valley) - 1)))]).convert("RGBA")
                    add_top_scrim(canvas, 480, 175)
                    draw_cinema_headline(canvas, "SALTON SEA · 1905–2026", "三米豁口改写加州百廿年", 268, alpha=ease_out_expo(lu / 0.25), big_size=66)
                    if lu > 0.78:
                        canvas = apply_film_burn(canvas, ((lu - 0.78) / 0.22) * 0.90)
                elif u < 0.66:
                    lu = (u - 0.28) / 0.38
                    canvas = Image.open(seq_pacific[min(len(seq_pacific) - 1, int(lu * (len(seq_pacific) - 1)))]).convert("RGBA")
                    add_top_scrim(canvas, 500, 175)
                    draw_cinema_headline(canvas, "NEXT · SPACETIME DOMINO 04", "一九七四 · 太平洋深海五千米", 268, alpha=ease_out_expo(lu / 0.24), big_size=64)
                    if lu < 0.18:
                        canvas = apply_film_burn(canvas, (1.0 - lu / 0.18) * 0.90)
                    if lu > 0.82:
                        canvas = apply_film_burn(canvas, (lu - 0.82) / 0.18)
                else:
                    lu = (u - 0.66) / 0.34
                    canvas = build_deep_ocean_frame(t_local)
                    overlay_dust_embers(canvas, t_local, color=(150, 205, 215), count=34, direction=0.4)
                    depth_m = int(round(5000 * ease_out_quint(clamp01(lu / 0.78))))
                    draw_sonar_sweep(canvas, 540, 1010, 250, t_local, depth_m)
                    add_top_scrim(canvas, 520, 185)
                    draw_cinema_headline(canvas, "NEXT · SPACETIME DOMINO 04", "一九七四 · 太平洋深海五千米", 268, alpha=1.0, big_size=64)
                    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                    fs = load_font(36, "bold")
                    txt = "那艘神秘“采矿巨轮”究竟隐瞒了什么？"
                    bt = ImageDraw.Draw(ov).textbbox((0, 0), txt, font=fs)
                    a_s = ease_out_expo(lu / 0.28)
                    ImageDraw.Draw(ov).text(((W - (bt[2] - bt[0])) // 2, 434), txt, fill=(248, 220, 128, int(250 * a_s)), font=fs, stroke_width=3, stroke_fill=(10, 12, 16, int(225 * a_s)))
                    canvas.alpha_composite(ov)
                    if lu < 0.16:
                        canvas = apply_film_burn(canvas, 1.0 - lu / 0.16)

            apply_film_grain(canvas.convert("RGB"), grain, vig).save(fdir / f"f_{fi + 1:05d}.jpg", quality=93)

        subprocess.run(
            [ffmpeg_exe, "-y", "-framerate", str(FPS), "-i", str(fdir / "f_%05d.jpg"), "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-maxrate", "12M", "-bufsize", "24M", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_mp4)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        shutil.rmtree(fdir, ignore_errors=True)
        clip_paths.append(out_mp4)
        print(f"  -> [OK] {out_mp4.name} ({out_mp4.stat().st_size / 1024 / 1024:.1f} MB)", flush=True)

    return clip_paths


# =============================================================================
# 4. 纯净真实管弦配乐 + 物理实录 SFX（0 水流噪杂、0 撕纸音、0.42s 反转绝对静音黑洞）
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


def build_v95_soundtrack(beats: List[Dict[str, Any]], ffmpeg_exe: str, out_wav: Path) -> Path:
    total_sec = beats[-1]["end_sec"]
    n = int(math.ceil(total_sec * SR))
    mix = np.zeros((n, 2), dtype=np.float32)

    # 1) 只切取 bgm_ghost_dance.mp3 有效音乐核心段（14s–50s，剔除 50s–73s 死寂尾奏！）
    src_bgm = decode_audio(REAL_AUDIO_DIR / "bgm_ghost_dance.mp3", ffmpeg_exe, start_sec=14.0, dur_sec=36.0)
    # 2) 平滑 2.5s RMS 自动电平均衡，将 14–34s 与 36–50s 的 6 倍音量断崖抚平为均衡铺底
    mono_b = src_bgm.mean(axis=1)
    win = int(2.5 * SR)
    pad_w = win // 2
    padded_sq = np.pad(mono_b ** 2, (pad_w, win - 1 - pad_w), mode="edge")
    env = np.sqrt(np.convolve(padded_sq, np.ones(win, dtype=np.float32) / win, mode="valid"))[: len(src_bgm)]
    g = np.clip((0.062 / (env + 0.005)) ** 0.92, 0.48, 3.80).astype(np.float32)
    k_sm = int(1.5 * SR)
    pad_g = k_sm // 2
    g = np.convolve(np.pad(g, (pad_g, k_sm - 1 - pad_g), mode="edge"), np.ones(k_sm, dtype=np.float32) / k_sm, mode="valid")[: len(src_bgm)]
    src_bgm = src_bgm * g[:, None]

    # 3) 等功率 4.0s 交叉淡化循环铺满全片（cos² + sin² = 1，彻底消除接缝 -3dB 凹陷）
    xf = int(4.0 * SR)
    bgm = np.zeros((n, 2), dtype=np.float32)
    t_xf = np.linspace(0.0, 0.5 * math.pi, xf, dtype=np.float32)[:, None]
    win_in, win_out = np.sin(t_xf), np.cos(t_xf)
    pos = 0
    while pos < n:
        seg = src_bgm.copy()
        if pos > 0:
            seg[:xf] *= win_in
        if pos + len(seg) < n:
            seg[-xf:] *= win_out
        end = min(n, pos + len(seg))
        bgm[pos:end] += seg[: end - pos]
        pos += len(src_bgm) - xf
    mix += apply_peaking_eq(bgm, 2700.0, 1.4, -5.5) * 0.85

    def place(fname: str, at_sec: float, gain: float, ss: float = 0.0, sd: float = 1.4, fi: float = 0.01, fo: float = 0.16) -> None:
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

    # 严格遵守用户要求：1) 彻底去掉撕报声音；2) 彻底去掉嘈杂水流声！只保留克制高级的交响大鼓与快门卡点
    place("sfx_bass_drum.ogg", 0.12, 0.34, 0.0, 1.4, 0.005, 0.38)
    place("sfx_shutter.ogg", beats[1]["start_sec"] + beats[1]["duration_sec"] * 0.52, 0.34, 0.0, 0.6, 0.005, 0.12)
    place("sfx_shutter.ogg", beats[2]["start_sec"] + beats[2]["duration_sec"] * 0.46, 0.34, 0.0, 0.6, 0.005, 0.12)
    place("sfx_shutter.ogg", beats[3]["start_sec"] + beats[3]["duration_sec"] * 0.48, 0.34, 0.0, 0.6, 0.005, 0.12)
    place("sfx_bass_drum.ogg", beats[4]["start_sec"] + beats[4]["duration_sec"] * 0.60, 0.38, 0.0, 1.6, 0.005, 0.45)
    place("sfx_bass_drum.ogg", beats[5]["start_sec"] + beats[5]["duration_sec"] * 0.34, 0.36, 0.0, 1.5, 0.005, 0.45)
    for frac in (0.0, 0.08, 0.16):
        place("sfx_shutter.ogg", beats[6]["start_sec"] + beats[6]["duration_sec"] * frac, 0.32, 0.0, 0.55, 0.004, 0.10)

    # 4) 反转前呼吸停顿（250ms 余弦柔和淡出 → 0.30s 干净静音呼吸 → 350ms 余弦平滑推回）
    twist = next(b for b in beats if b.get("is_twist_start"))
    sil_end = twist["start_sec"] + 0.02
    sil_start = max(0.0, sil_end - 0.30)
    fo_start = max(0.0, sil_start - 0.25)
    fi_end = min(total_sec, sil_end + 0.35)
    k0, k1, k2, k3 = int(fo_start * SR), int(sil_start * SR), int(sil_end * SR), int(fi_end * SR)
    if k1 > k0:
        mix[k0:k1] *= np.cos(np.linspace(0.0, 0.5 * math.pi, k1 - k0, dtype=np.float32))[:, None]
    if k2 > k1:
        mix[k1:k2] = 0.0
    if k3 > k2:
        mix[k2:k3] *= np.sin(np.linspace(0.0, 0.5 * math.pi, k3 - k2, dtype=np.float32))[:, None]
    # 反转重音大鼓紧接呼吸之后完美起拍
    place("sfx_bass_drum.ogg", sil_end + 0.02, 0.38, 0.0, 1.5, 0.005, 0.45)

    # 5) 反抽吸闪避：仅 >= 0.55s 真实空档才回升至 0.86，连续口播及短停顿全程稳守 0.54（400ms 平滑核）
    duck = np.full(n, 0.54, dtype=np.float32)
    for i in range(len(beats) - 1):
        gap_s = beats[i + 1]["speech_start"] - beats[i]["speech_end"]
        if gap_s >= 0.55:
            g0 = max(0, int((beats[i]["speech_end"] + 0.04) * SR))
            g1 = min(n, int((beats[i + 1]["speech_start"] - 0.14) * SR))
            if g1 > g0:
                duck[g0:g1] = 0.86
    k_dk = int(0.40 * SR)
    pad_d = k_dk // 2
    duck_s = np.convolve(np.pad(duck, (pad_d, k_dk - 1 - pad_d), mode="edge"), np.ones(k_dk, dtype=np.float32) / k_dk, mode="valid")[:n]
    tail = int(1.5 * SR)
    if tail < n:
        duck_s[-tail:] *= 0.5 * (1.0 + np.cos(math.pi * np.linspace(0.0, 1.0, tail, dtype=np.float32)))
    mix *= duck_s[:, None]

    out_wav.parent.mkdir(parents=True, exist_ok=True)
    pcm = (np.clip(mix, -0.95, 0.95) * 32767.0).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.ravel().tobytes())
    print(f"[AUDIO-V9.6] 连贯实录管弦混音完成（14–50s 均衡环绕/4s等功率叠化/呼吸黑洞 {sil_start:.2f}s–{sil_end:.2f}s）", flush=True)
    return out_wav


# =============================================================================
# 5. 零断字字幕 & 剪映 V9.5 多轨草稿导出
# =============================================================================
def fmt_srt(sec: float) -> str:
    ms = max(0, int(round(sec * 1000)))
    return f"{ms // 3_600_000:02d}:{(ms % 3_600_000) // 60_000:02d}:{(ms % 60_000) // 1000:02d},{ms % 1000:03d}"


def fmt_ass(sec: float) -> str:
    cs = max(0, int(round(sec * 100)))
    return f"{cs // 360_000}:{(cs % 360_000) // 6000:02d}:{(cs % 6000) // 100:02d}.{cs % 100:02d}"


def build_subtitles(beats: List[Dict[str, Any]], srt_path: Path, ass_path: Path) -> None:
    srt_b, ass_e, qi = [], [], 1
    for b in beats:
        segs = [re.sub(r"[。！？!?，,：:；;——……、]+$", "", s.strip()).strip() for s in b["text"].split("|") if s.strip()]
        tot = sum(len(x) for x in segs) or 1
        cur, span = b["speech_start"], b["speech_sec"]
        for i, ln in enumerate(segs):
            end_t = b["speech_end"] if i == len(segs) - 1 else min(b["speech_end"], cur + span * (len(ln) / tot))
            srt_b.append(f"{qi}\n{fmt_srt(cur)} --> {fmt_srt(end_t)}\n{ln}\n")
            ass_e.append(f"Dialogue: 0,{fmt_ass(cur)},{fmt_ass(end_t)},CinemaSub,,0,0,0,,{ln}")
            qi += 1
            cur = end_t
    srt_path.write_text("\n".join(srt_b), encoding="utf-8")
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: CinemaSub,Microsoft YaHei,44,&H00F8F6F0,&H000000FF,&H00120E0B,&H800A0806,1,0,0,0,100,100,1.5,0,1,2.6,1.8,2,72,72,475,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass_path.write_text(header + "\n".join(ass_e) + "\n", encoding="utf-8")
    print(f"[SUB-V9.5] 零断字字幕完成 ({qi - 1} 行): {srt_path}", flush=True)


def export_jianying_v95_draft(beats: List[Dict[str, Any]], clip_paths: List[Path], score_wav: Path, srt_path: Path) -> Path:
    import pyJianYingDraft as draft
    from pyJianYingDraft import AudioMaterial, AudioSegment, ClipSettings, TextBorder, TextSegment, TextStyle, TrackSpec, TrackType, VideoMaterial, VideoSegment, trange

    draft_root = OUTPUT_DIR / "jianying_drafts"
    draft_root.mkdir(parents=True, exist_ok=True)
    name = "时空多米诺_EP03_V97纯电影终版"
    script = draft.DraftFolder(str(draft_root)).create_draft(name, W, H, fps=FPS, allow_replace=True)

    tv = script.append_track(TrackSpec(TrackType.video, name="cinema_9beats_v97"))
    vc = 0.0
    for b, cp in zip(beats, clip_paths):
        vm = VideoMaterial(str(cp.resolve()))
        us = min(vm.duration, int(round(b["duration_sec"] * 1_000_000)))
        script.add_segment(VideoSegment(vm, trange(f"{vc:.3f}s", us)), tv)
        vc += us / 1_000_000.0

    tn = script.append_track(TrackSpec(TrackType.audio, name="voiceover_replaceable"))
    for b in beats:
        am = AudioMaterial(str(b["wav"].resolve()))
        script.add_segment(AudioSegment(am, trange(f"{b['speech_start']:.3f}s", am.duration), volume=1.08), tn)

    tb = script.append_track(TrackSpec(TrackType.audio, name="real_orchestral_bgm_sfx"))
    bm = AudioMaterial(str(score_wav.resolve()))
    script.add_segment(AudioSegment(bm, trange(0, bm.duration), volume=1.0), tb)

    style_ref = TextSegment(
        "字幕参考", trange("0s", "1s"),
        style=TextStyle(size=9.2, bold=True, color=(0.98, 0.97, 0.94), align=1),
        border=TextBorder(color=(0.06, 0.05, 0.04), width=35.0),
        clip_settings=ClipSettings(transform_y=-0.50),
    )
    script.import_srt(str(srt_path.resolve()), track_name="subtitles_v95", style_reference=style_ref)
    script.save()
    out = draft_root / name
    print(f"[JIANYING-V9.5] 剪映多轨草稿已生成（静音 voiceover_replaceable 即可 2 分钟换真人配音）: {out}", flush=True)
    return out


def main() -> None:
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    ff = find_ffmpeg()

    beats = build_voices(WORK_DIR / "audio", WORK_DIR / "audio_norm", ff)
    clip_paths = render_all_beat_clips(beats, ff)

    # 拼接 9 段无声电影母带
    concat_vid = WORK_DIR / "v97_master_nosound.mp4"
    inputs, norm = [], []
    for i, cp in enumerate(clip_paths):
        inputs.extend(["-i", str(cp)])
        norm.append(f"[{i}:v:0]fps={FPS},scale={W}:{H},setsar=1[v{i}]")
    fc_v = ";".join(norm) + f";{''.join(f'[v{i}]' for i in range(len(clip_paths)))}concat=n={len(clip_paths)}:v=1:a=0[vout]"
    subprocess.run([ff, "-y", *inputs, "-filter_complex", fc_v, "-map", "[vout]", "-c:v", "libx264", "-preset", "fast", "-crf", "18", "-maxrate", "12M", "-bufsize", "24M", "-pix_fmt", "yuv420p", str(concat_vid)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    score_wav = build_v95_soundtrack(beats, ff, WORK_DIR / "score_v95_real.wav")
    srt_path = EP_DIR / "subtitles_v95.srt"
    ass_path = WORK_DIR / "subtitles_v95.ass"
    build_subtitles(beats, srt_path, ass_path)

    raw_final = WORK_DIR / "ep03_v97_raw.mp4"
    final_mp4 = OUTPUT_DIR / "ep03_salton_sea_v97_cinema_final.mp4"
    cover_png = OUTPUT_DIR / "ep03_salton_sea_v8_cover_9x16.png"

    a_in = ["-i", str(concat_vid), "-i", str(score_wav)]
    a_flt = ["[1:a]aformat=sample_rates=44100:channel_layouts=stereo,volume=1.0[score]"]
    labels = ["[score]"]
    for i, b in enumerate(beats):
        a_in.extend(["-i", str(b["wav"])])
        d_ms = int(round(b["speech_start"] * 1000))
        a_flt.append(f"[{i+2}:a]aformat=sample_rates=44100:channel_layouts=stereo,adelay={d_ms}|{d_ms},volume=1.08[v{i}]")
        labels.append(f"[v{i}]")
    a_flt.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=longest:dropout_transition=0:normalize=0,alimiter=limit=0.90[afinal]")
    ass_esc = ass_path.resolve().as_posix().replace(":", r"\:").replace("'", r"\'")
    fc_f = f"[0:v]ass='{ass_esc}'[vfinal];" + ";".join(a_flt)

    print(f"\n[MASTER-V9.7] 正在总装完整 2 分钟纯电影终版 -> {raw_final}", flush=True)
    proc = subprocess.run(
        [ff, "-y", *a_in, "-filter_complex", fc_f, "-map", "[vfinal]", "-map", "[afinal]",
         "-r", str(EXPORT_FPS), "-c:v", "libx264", "-preset", "medium", "-crf", str(TARGET_CRF),
         "-maxrate", TARGET_MAXRATE, "-bufsize", TARGET_BUFSIZE, "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(raw_final)],
        capture_output=True, text=True,
    )
    if proc.returncode != 0:
        print(proc.stderr[-1500:])
        raise SystemExit(f"[ERROR] V9.7 总装失败: {proc.returncode}")

    if cover_png.exists():
        subprocess.run(
            [ff, "-y", "-i", str(raw_final), "-i", str(cover_png), "-map", "0:v:0", "-map", "0:a:0", "-map", "1:v:0",
             "-c:v:0", "copy", "-c:a:0", "copy", "-c:v:1", "png", "-disposition:v:1", "attached_pic", "-movflags", "+faststart", str(final_mp4)],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
    else:
        shutil.copy2(raw_final, final_mp4)

    print(f"[DONE] EP03 V9.7 完整 2 分钟纯电影终版已导出: {final_mp4} ({final_mp4.stat().st_size / 1024 / 1024:.1f} MB)", flush=True)
    export_jianying_v95_draft(beats, clip_paths, score_wav, srt_path)


if __name__ == "__main__":
    main()
