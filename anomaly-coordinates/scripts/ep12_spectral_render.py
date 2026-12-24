#!/usr/bin/env python3
"""
《经纬卷宗 · 时空多米诺》EP.12（第一季收官集《中亚咸海：消失与重生》）
全新独立“遥感光谱水文 + 抖音竖屏高可读无边框视觉”管线（100% 脱离第 11 期模板）

核心特性：
  1. 严格锁死 Phase A 已验收音轨 ep12_master.mp3 与 ep12_timeline.json（绝不重录）；
  2. 全程采用 cv2.warpAffine(..., flags=cv2.INTER_CUBIC) 亚像素浮点仿射防抖引擎；
  3. 遥感光谱水文渲染：深海湛蓝等深线波纹水体（distanceTransform）+ 白色年轮状干涸盐壳（Bath-tub Ring），零塑料绿蒙版；
  4. 抖音竖屏无边框大字号（+30% 字号）+ 极细激光指示引线 + 中式尺度换算（≈宁夏面积 / ≈28个三峡水库），零粗边框黑底大卡片；
  5. 严格按 ep12_timeline.json 逐句开口卡点解锁（±0.05s），02:51 准时切入第五幕，03:27.2 隐藏顶栏并独立呈现放大版暗金色“时空多米诺”落版；
  6. 末端挂载 amix normalize=0 + alimiter + loudnorm=I=-14:TP=-1.0:LRA=7，输出 output/ep12_aral_sea_release.mp4。
"""
import argparse
import concurrent.futures
import hashlib
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
EP_ID = "ep12_aral_sea"
EP_DIR = ROOT / "data" / "episodes" / EP_ID
AUDIO_DIR = EP_DIR / "audio"
SAT_DIR = EP_DIR / "sat_cache"
MASTER_MP3 = AUDIO_DIR / "ep12_master.mp3"
TIMELINE_JSON = AUDIO_DIR / "ep12_timeline.json"

BUILD_DIR = ROOT / "output" / "ep12_spectral_build"
OUT_DIR = ROOT / "output"
FINAL_VIDEO = OUT_DIR / os.environ.get("JW_FINAL_NAME", "ep12_aral_sea_release.mp4")
QA_PNG = EP_DIR / "qa_ep12_release_9frames.png"

BUILD_DIR.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FPS = 60
W_FULL, H_FULL = 1080, 1920
STAGE_W, STAGE_H = 1080, 608
STAGE_TOP = 656
SAFE_X0, SAFE_X1 = 36, 932  # Clear of Douyin right-side interaction icons

CHAPTERS = [
    "01 第四湖萎缩",
    "02 截流引水渠",
    "03 卫星时空抹除",
    "04 大坝逆转奇迹",
    "05 季终双界对照",
]

# Subtitle styling (crisp white Microsoft YaHei inside bottom of 16:9 stage)
SUB_SIZE_PX = 40
SUB_MARGIN_LR_PX = 64
SUB_OUTLINE_PX = 2.6
SUB_BOTTOM_PX = 1246

REQUIRED_SUB_TERMS = [
    "中亚咸海", "只剩一成", "阿姆河", "锡尔河", "拦腰裂成南北两半",
    "28,687平方公里", "阿拉尔库姆沙漠", "穆伊纳克港", "阿拉尔斯克港",
    "荒漠船坟场", "科卡拉尔大坝", "俄罗斯科拉半岛", "12,262米",
]
FORBIDDEN_SUB_TERMS = ["只剩一层", "咸海消失四十年整", "钻到了地幔", "打通地球", "罗罗斯", "克拉半岛", "Everything is possible"]
TRADITIONAL_ONLY_CHARS = "國線鎮錯駐陣專廳圖書館員條約塊對這與點實則還從樣萬兩際門開處發黃氣納壩鹹"

# Geographic coordinates (lon, lat)
GEO = {
    "ARAL": (59.85, 45.10),
    "MOYNAQ": (59.03, 43.77),
    "ARALSK": (61.67, 46.80),
    "KOK_A": (60.62, 46.12),
    "KOK_B": (60.98, 46.04),
    "KOK_MID": (60.80, 46.08),
    "KOLA": (30.61, 69.40),
    "SHORE_1960": [
        (58.35, 43.65), (58.20, 44.65), (58.32, 45.65), (59.05, 46.35),
        (60.15, 46.78), (61.48, 46.76), (61.75, 46.12), (61.55, 45.25),
        (61.35, 44.35), (60.65, 43.72), (59.65, 43.42), (58.85, 43.52),
    ],
    "NORTH_1987": [
        (59.35, 46.20), (60.10, 46.66), (61.30, 46.62), (61.45, 46.15),
        (60.85, 45.98), (59.85, 46.02),
    ],
    "SOUTH_1987": [
        (58.42, 43.82), (58.34, 44.85), (58.55, 45.62), (59.45, 45.88),
        (60.75, 45.78), (61.22, 45.05), (60.95, 44.20), (60.10, 43.76), (59.10, 43.68),
    ],
    "NORTH_1998": [
        (59.65, 46.22), (60.30, 46.56), (61.18, 46.50), (61.26, 46.16),
        (60.65, 46.06), (59.92, 46.10),
    ],
    "SOUTH_1998": [
        (58.48, 44.10), (58.42, 45.10), (58.85, 45.65), (59.52, 45.40),
        (60.45, 45.55), (60.82, 44.95), (60.45, 44.22), (59.58, 44.08), (58.95, 44.50),
    ],
    "NORTH_2007": [
        (59.82, 46.28), (60.42, 46.56), (61.22, 46.52), (61.28, 46.20),
        (60.68, 46.10), (60.05, 46.14),
    ],
    "WEST_2007": [
        (58.48, 44.32), (58.52, 45.45), (58.95, 45.55), (59.05, 44.95), (58.88, 44.22),
    ],
    "EAST_2007": [
        (59.82, 44.65), (60.15, 45.32), (60.58, 45.05), (60.30, 44.45),
    ],
    "TUSH_2007": [
        (59.15, 45.75), (59.52, 45.92), (59.68, 45.72), (59.28, 45.62),
    ],
    "NORTH_2003": [
        (59.95, 46.28), (60.42, 46.50), (61.06, 46.46), (61.10, 46.20),
        (60.60, 46.14), (60.12, 46.17),
    ],
    "NORTH_2008": [
        (59.52, 46.24), (60.18, 46.68), (61.42, 46.66), (61.52, 46.18),
        (60.86, 46.04), (59.92, 46.08),
    ],
    "SYR_DARYA": [
        (68.40, 41.40), (67.20, 43.20), (65.50, 44.85), (63.50, 45.65),
        (62.10, 45.95), (61.25, 46.18), (60.88, 46.30),
    ],
    "AMU_DARYA": [
        (66.20, 38.20), (64.40, 39.60), (62.20, 41.20), (60.60, 42.10),
        (59.55, 42.85), (59.18, 43.45), (59.05, 43.82),
    ],
    "CANALS": [
        [(64.40, 39.60), (62.50, 38.80), (60.20, 38.40), (58.30, 38.60)],
        [(62.20, 41.20), (63.80, 41.90), (65.20, 41.40)],
        [(60.60, 42.10), (58.90, 41.80), (57.60, 42.10)],
        [(65.50, 44.85), (67.00, 44.50), (68.20, 43.90)],
        [(67.20, 43.20), (65.60, 42.70), (64.40, 42.50)],
        [(63.50, 45.65), (64.60, 46.30), (65.70, 46.50)],
    ],
}


def smooth_ring(pts: list[tuple[float, float]], iters: int = 3) -> list[tuple[float, float]]:
    """Chaikin corner-cutting subdivision for organic natural satellite lake shorelines."""
    cur = list(pts)
    for _ in range(iters):
        nxt = []
        n = len(cur)
        for i in range(n):
            p0 = cur[i]
            p1 = cur[(i + 1) % n]
            nxt.append((0.75 * p0[0] + 0.25 * p1[0], 0.75 * p0[1] + 0.25 * p1[1]))
            nxt.append((0.25 * p0[0] + 0.75 * p1[0], 0.25 * p0[1] + 0.75 * p1[1]))
        cur = nxt
    return cur


# Apply organic shoreline smoothing to all Aral Sea multi-era contours
for _k in (
    "SHORE_1960", "NORTH_1987", "SOUTH_1987", "NORTH_1998", "SOUTH_1998",
    "NORTH_2007", "WEST_2007", "EAST_2007", "TUSH_2007", "NORTH_2003", "NORTH_2008",
):
    GEO[_k] = smooth_ring(GEO[_k], iters=3)


def clamp(v: float, a: float, b: float) -> float:
    return a if v < a else (b if v > b else v)


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_out(t: float) -> float:
    u = clamp(t, 0.0, 1.0)
    return 1.0 - (1.0 - u) ** 3


def ease_in_out(t: float) -> float:
    u = clamp(t, 0.0, 1.0)
    return 4.0 * u * u * u if u < 0.5 else 1.0 - ((-2.0 * u + 2.0) ** 3) / 2.0


def ease_out_back(t: float) -> float:
    u = clamp(t, 0.0, 1.0) - 1.0
    return 1.0 + 2.5 * u * u * u + 1.5 * u * u


def lonlat_to_world_px(lon: float, lat: float, zoom: float) -> tuple[float, float]:
    n = 256.0 * (2.0 ** zoom)
    x = (lon + 180.0) / 360.0 * n
    lat_rad = math.radians(max(-85.0511, min(85.0511, lat)))
    y = (1.0 - math.log(math.tan(lat_rad) + 1.0 / math.cos(lat_rad)) / math.pi) / 2.0 * n
    return x, y


def slerp_geo(a: tuple[float, float], b: tuple[float, float], u: float) -> tuple[float, float]:
    la, pa = math.radians(a[0]), math.radians(a[1])
    lb, pb = math.radians(b[0]), math.radians(b[1])
    va = (math.cos(pa) * math.cos(la), math.cos(pa) * math.sin(la), math.sin(pa))
    vb = (math.cos(pb) * math.cos(lb), math.cos(pb) * math.sin(lb), math.sin(pb))
    dot = clamp(va[0] * vb[0] + va[1] * vb[1] + va[2] * vb[2], -1.0, 1.0)
    om = math.acos(dot)
    if om < 1e-4:
        return (lerp(a[0], b[0], u), lerp(a[1], b[1], u))
    s = math.sin(om)
    wa, wb = math.sin((1.0 - u) * om) / s, math.sin(u * om) / s
    vx, vy, vz = wa * va[0] + wb * vb[0], wa * va[1] + wb * vb[1], wa * va[2] + wb * vb[2]
    return (math.degrees(math.atan2(vy, vx)), math.degrees(math.asin(clamp(vz, -1.0, 1.0))))


class FontBank:
    def __init__(self):
        self.zh_bold = "C:/Windows/Fonts/msyhbd.ttc"
        self.zh_reg = "C:/Windows/Fonts/msyh.ttc"
        self.mono = "C:/Windows/Fonts/consolab.ttf"
        self._cache = {}

    def get(self, size: int, kind: str = "bold") -> ImageFont.FreeTypeFont:
        key = (size, kind)
        if key not in self._cache:
            fp = self.zh_bold if kind == "bold" else (self.mono if kind == "mono" else self.zh_reg)
            self._cache[key] = ImageFont.truetype(fp, size)
        return self._cache[key]


FONTS = FontBank()


class SatStage:
    """2400x1350 supersampled Esri satellite stage driven strictly via cv2.warpAffine(INTER_CUBIC)."""

    def __init__(self, name: str, meta: dict):
        self.name = name
        self.w = int(meta["width"])
        self.h = int(meta["height"])
        self.zoom = float(meta["zoom"])
        self.ox = float(meta["origin_world_x"])
        self.oy = float(meta["origin_world_y"])
        bgr = cv2.imread(str(SAT_DIR / meta["file"]), cv2.IMREAD_COLOR)
        if bgr is None:
            raise FileNotFoundError(f"Missing sat stage: {SAT_DIR / meta['file']}")
        self.rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        # Base scale includes 1.12x bleed margin so panX/panY never expose edges
        self.base_eff = (STAGE_H / float(self.h)) * 1.12

    def geo_to_src(self, ll: tuple[float, float]) -> tuple[float, float]:
        wx, wy = lonlat_to_world_px(ll[0], ll[1], self.zoom)
        return (wx - self.ox, wy - self.oy)

    def compute_affine(self, scale: float = 1.0, pan_x: float = 0.0, pan_y: float = 0.0, focus_ll=None) -> tuple[float, float, float]:
        eff = self.base_eff * max(1.0, float(scale))
        if focus_ll is not None:
            ax, ay = self.geo_to_src(focus_ll)
        else:
            ax, ay = self.w * 0.5, self.h * 0.5
        raw_tx = STAGE_W * 0.5 + pan_x - ax * eff
        raw_ty = STAGE_H * 0.5 + pan_y - ay * eff
        tx = clamp(raw_tx, STAGE_W - self.w * eff, 0.0)
        ty = clamp(raw_ty, STAGE_H - self.h * eff, 0.0)
        return eff, tx, ty

    def warp(self, eff: float, tx: float, ty: float) -> np.ndarray:
        M = np.array([[eff, 0.0, tx], [0.0, eff, ty]], dtype=np.float64)
        return cv2.warpAffine(self.rgb, M, (STAGE_W, STAGE_H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)

    def warp_at_cam(self, cam_lon: float, cam_lat: float, cam_z: float) -> tuple[np.ndarray, float]:
        """
        Warp this stage to the exact unified Web Mercator camera (cam_lon, cam_lat, cam_z).
        Returns (warped_rgb, min_src_margin_px) where min_src_margin_px >= 0 guarantees 100% full-frame coverage!
        """
        eff = 2.0 ** (cam_z - self.zoom)
        cx, cy = self.geo_to_src((cam_lon, cam_lat))
        tx = STAGE_W * 0.5 - cx * eff
        ty = STAGE_H * 0.5 - cy * eff
        # Source-space bounds covered by screen [0..STAGE_W, 0..STAGE_H]
        sx0 = -tx / eff
        sx1 = (STAGE_W - tx) / eff
        sy0 = -ty / eff
        sy1 = (STAGE_H - ty) / eff
        margin = min(sx0, self.w - sx1, sy0, self.h - sy1)
        M = np.array([[eff, 0.0, tx], [0.0, eff, ty]], dtype=np.float64)
        rgb = cv2.warpAffine(self.rgb, M, (STAGE_W, STAGE_H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
        return rgb, margin

    def project(self, ll: tuple[float, float], eff: float, tx: float, ty: float) -> tuple[float, float]:
        sx, sy = self.geo_to_src(ll)
        return (sx * eff + tx, sy * eff + ty)


def project_cam(ll: tuple[float, float], cam_lon: float, cam_lat: float, cam_z: float) -> tuple[float, float]:
    """Exact stage-independent Web Mercator screen projection at continuous zoom cam_z (0.0px drift!)."""
    cx, cy = lonlat_to_world_px(cam_lon, cam_lat, cam_z)
    px, py = lonlat_to_world_px(ll[0], ll[1], cam_z)
    return (STAGE_W * 0.5 + (px - cx), STAGE_H * 0.5 + (py - cy))


def render_pyramid(stages_dict: dict[str, SatStage], names_coarse_to_fine: list[str], cam_lon: float, cam_lat: float, cam_z: float) -> np.ndarray:
    """
    Unified Continuous Web Mercator Pyramid Renderer:
      Warps coarse-to-fine Esri satellite stages to the EXACT SAME (cam_lon, cam_lat, cam_z)
      with 0.0px alignment error and smoothly blends finer detail in as coverage margin opens.
      Eliminates ALL 1-frame jump cuts / scale pops during continuous exponential zooms!
    """
    base_st = stages_dict[names_coarse_to_fine[0]]
    out, _ = base_st.warp_at_cam(cam_lon, cam_lat, cam_z)
    for name in names_coarse_to_fine[1:]:
        st = stages_dict.get(name)
        if st is None:
            continue
        eff = 2.0 ** (cam_z - st.zoom)
        if eff < 0.44:
            continue
        cx, cy = st.geo_to_src((cam_lon, cam_lat))
        tx = STAGE_W * 0.5 - cx * eff
        ty = STAGE_H * 0.5 - cy * eff
        margin = min(-tx / eff, st.w - (STAGE_W - tx) / eff, -ty / eff, st.h - (STAGE_H - ty) / eff)
        if margin <= 4.0:
            continue
        # Smooth ease-in-out blend weight governed by both full-frame margin AND native zoom proximity!
        w_margin = ease_in_out(clamp((margin - 4.0) / 140.0, 0.0, 1.0))
        w_scale = ease_in_out(clamp((eff - 0.46) / 0.24, 0.0, 1.0))
        w = min(w_margin, w_scale)
        if w <= 0.004:
            continue
        M = np.array([[eff, 0.0, tx], [0.0, eff, ty]], dtype=np.float64)
        fine = cv2.warpAffine(st.rgb, M, (STAGE_W, STAGE_H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
        if w >= 0.996:
            out = fine
        else:
            out = cv2.addWeighted(out, 1.0 - w, fine, w, 0.0)
    return out


def build_vignette_mask() -> np.ndarray:
    yy, xx = np.mgrid[0:STAGE_H, 0:STAGE_W].astype(np.float32)
    nx = (xx - STAGE_W * 0.48) / (STAGE_W * 0.56)
    ny = (yy - STAGE_H * 0.50) / (STAGE_H * 0.54)
    rad = np.clip((nx * nx + ny * ny - 0.52) / 0.95, 0.0, 1.0)
    top_v = np.clip((96.0 - yy) / 96.0, 0.0, 1.0) * 0.34
    bot_v = np.clip((yy - (STAGE_H - 120.0)) / 120.0, 0.0, 1.0) * 0.58
    dark = np.clip(rad * 0.44 + top_v + bot_v, 0.0, 0.72)
    return (1.0 - dark)[:, :, None]


VIGNETTE = build_vignette_mask()

# Active middle rendering band (y=544..1284 -> 1080x740; FFmpeg pads top/bottom #05070B in C!)
BAND_TOP = 544
BAND_H = 740
STAGE_IN_BAND = STAGE_TOP - BAND_TOP  # 112px

# Subtle fine mineral salt-flat grain texture (deterministic, half-res tiled once!)
_rng = np.random.default_rng(42)
SALT_GRAIN_HALF = (_rng.normal(0.0, 9.0, (STAGE_H // 2, STAGE_W // 2))).astype(np.float32)


def poly_mask_scaled(pts_list: list[list[tuple[float, float]]], w: int, h: int, sc: float = 1.0) -> np.ndarray:
    """Sub-pixel anti-aliased polygon mask using OpenCV shift=4 (1/16th pixel precision, zero 2px staircase jitter!)."""
    m = np.zeros((h, w), dtype=np.uint8)
    scale_fixed = sc * 16.0
    for pts in pts_list:
        if len(pts) >= 3:
            arr = np.round(np.array(pts, dtype=np.float32) * scale_fixed).astype(np.int32)
            cv2.fillPoly(m, [arr], 255, lineType=cv2.LINE_AA, shift=4)
    return m


def render_spectral_water(canvas: np.ndarray, water_rings_px: list[list[tuple[float, float]]], t: float, alpha: float = 1.0):
    """
    Deep sapphire true-color satellite hydrology + silky sub-pixel anti-aliased bathymetry contours.
    Rendered at FULL 1080x608 resolution with shift=4 + Gaussian-smoothed distance field (ZERO lake shoreline jitter!).
    """
    if alpha <= 0.01 or not water_rings_px:
        return
    mask = poly_mask_scaled(water_rings_px, STAGE_W, STAGE_H, 1.0)
    if not mask.any():
        return
    dist_raw = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    # Smooth distance field eliminates any 1px contour boiling/jumping during slow zoom!
    dist = cv2.GaussianBlur(dist_raw, (7, 7), 1.8)
    max_d = max(12.0, float(dist.max()))
    depth = np.clip(dist / (max_d * 0.85), 0.0, 1.0)
    soft = cv2.GaussianBlur(mask.astype(np.float32) / 255.0, (5, 5), 1.1)

    r = lerp(42.0, 8.0, depth)
    g = lerp(152.0, 56.0, depth)
    b = lerp(226.0, 134.0, depth)

    # Gentle, slow bathymetry contour shimmer (no harsh high-frequency strobing)
    wave = np.sin(dist * 0.24 - t * 1.35)
    ripple = np.clip((wave - 0.85) / 0.15, 0.0, 1.0) * (1.0 - depth * 0.45) * 0.36
    rim = np.exp(-((dist - 2.4) ** 2) / 4.2) * 0.58

    wr = np.clip(r + (238.0 - r) * (ripple + rim), 0, 255)
    wg = np.clip(g + (248.0 - g) * (ripple + rim), 0, 255)
    wb = np.clip(b + (255.0 - b) * (ripple + rim), 0, 255)
    water_rgb = np.stack([wr, wg, wb], axis=-1).astype(np.float32)
    blend = (soft * (0.76 * alpha))[:, :, None].astype(np.float32)
    canvas[:] = np.clip(canvas.astype(np.float32) * (1.0 - blend) + water_rgb * blend, 0, 255).astype(np.uint8)


def render_salt_bathtub_rings(
    canvas: np.ndarray,
    full_1960_px: list[tuple[float, float]],
    water_rings_px: list[list[tuple[float, float]]],
    alpha: float = 1.0,
    highlight_east_px: list[tuple[float, float]] | None = None,
):
    """
    Authentic white concentric evaporite salt-crust 'Bath-tub Rings' (年轮状干涸盐壳)
    rendered at FULL 1080x608 resolution with shift=4 sub-pixel anti-aliasing (zero jitter!).
    """
    if alpha <= 0.01:
        return
    m1960 = poly_mask_scaled([full_1960_px], STAGE_W, STAGE_H, 1.0)
    mcur = poly_mask_scaled(water_rings_px, STAGE_W, STAGE_H, 1.0) if water_rings_px else np.zeros_like(m1960)
    exposed = cv2.subtract(m1960, mcur)
    if not exposed.any():
        return

    dist_outer = cv2.GaussianBlur(cv2.distanceTransform(m1960, cv2.DIST_L2, 5), (7, 7), 1.8)
    rings = np.clip((np.sin(dist_outer * 0.36) - 0.62) / 0.38, 0.0, 1.0)
    soft_exp = cv2.GaussianBlur(exposed.astype(np.float32) / 255.0, (5, 5), 1.1)

    base_r = np.clip(218.0 + rings * 30.0, 170, 255)
    base_g = np.clip(212.0 + rings * 30.0, 165, 255)
    base_b = np.clip(196.0 + rings * 34.0, 150, 250)
    salt_rgb = np.stack([base_r, base_g, base_b], axis=-1).astype(np.float32)
    blend = (soft_exp * (0.46 + 0.22 * rings) * alpha)[:, :, None].astype(np.float32)
    canvas[:] = np.clip(canvas.astype(np.float32) * (1.0 - blend) + salt_rgb * blend, 0, 255).astype(np.uint8)

    pts_fixed = np.round(np.array(full_1960_px, dtype=np.float32) * 16.0).astype(np.int32)
    cv2.polylines(canvas, [pts_fixed], True, (226, 220, 204), 2, cv2.LINE_AA, shift=4)

    if highlight_east_px:
        me = poly_mask_scaled([highlight_east_px], STAGE_W, STAGE_H, 1.0)
        se = cv2.GaussianBlur(me.astype(np.float32) / 255.0, (5, 5), 1.1)[:, :, None] * (0.30 * alpha)
        tint = np.array([[[235.0, 120.0, 68.0]]], dtype=np.float32)
        canvas[:] = np.clip(canvas.astype(np.float32) * (1.0 - se) + tint * se, 0, 255).astype(np.uint8)


def draw_glow_polyline(
    canvas: np.ndarray,
    pts: list[tuple[float, float]],
    prog: float,
    color_rgb: tuple[int, int, int],
    width: int = 4,
    dashed: bool = False,
    t: float = 0.0,
    alpha: float = 1.0,
):
    if alpha <= 0.01 or prog <= 0.005 or len(pts) < 2:
        return None
    prog = clamp(prog, 0.0, 1.0)
    n_seg = len(pts) - 1
    f = prog * n_seg
    mi = min(n_seg - 1, int(math.floor(f)))
    rem = f - mi
    out = list(pts[: mi + 1])
    out.append((lerp(pts[mi][0], pts[mi + 1][0], rem), lerp(pts[mi][1], pts[mi + 1][1], rem)))

    overlay = np.zeros_like(canvas)
    if not dashed:
        arr = np.round(np.array(out, dtype=np.float32) * 16.0).astype(np.int32)
        cv2.polylines(overlay, [arr], False, color_rgb, width + 5, cv2.LINE_AA, shift=4)
        glow = cv2.GaussianBlur(overlay, (11, 11), 3.0)
        canvas[:] = np.clip(canvas.astype(np.float32) + glow.astype(np.float32) * (0.55 * alpha), 0, 255).astype(np.uint8)
        cv2.polylines(canvas, [arr], False, color_rgb, width, cv2.LINE_AA, shift=4)
    else:
        # Animated flowing dashes along polyline!
        dash_len, gap_len = 16.0, 11.0
        period = dash_len + gap_len
        phase = (t * 42.0) % period
        acc = -phase
        for i in range(len(out) - 1):
            x0, y0 = out[i]
            x1, y1 = out[i + 1]
            seg_l = math.hypot(x1 - x0, y1 - y0)
            if seg_l < 1e-3:
                continue
            dx, dy = (x1 - x0) / seg_l, (y1 - y0) / seg_l
            pos = 0.0
            while pos < seg_l:
                mod = (acc + pos) % period
                if mod < dash_len:
                    step = min(dash_len - mod, seg_l - pos)
                    p0 = (int(round(x0 + dx * pos)), int(round(y0 + dy * pos)))
                    p1 = (int(round(x0 + dx * (pos + step))), int(round(y0 + dy * (pos + step))))
                    cv2.line(overlay, p0, p1, color_rgb, width + 3, cv2.LINE_AA)
                    cv2.line(canvas, p0, p1, color_rgb, width, cv2.LINE_AA)
                    pos += step + 0.5
                else:
                    pos += min(period - mod, seg_l - pos) + 0.5
            acc += seg_l
        glow = cv2.GaussianBlur(overlay, (9, 9), 2.2)
        canvas[:] = np.clip(canvas.astype(np.float32) + glow.astype(np.float32) * (0.45 * alpha), 0, 255).astype(np.uint8)
    return out[-1]


def draw_pulse_cv(canvas: np.ndarray, cx: float, cy: float, color_rgb: tuple[int, int, int], t: float, max_r: float = 44.0, alpha: float = 1.0):
    if alpha <= 0.01:
        return
    ix, iy = int(round(cx)), int(round(cy))
    for k in range(3):
        ph = (t * 0.9 + k / 3.0) % 1.0
        r = int(round(6 + ease_out(ph) * max_r))
        a = (1.0 - ph) * 0.78 * alpha
        if a > 0.03 and r > 1:
            ov = canvas.copy()
            cv2.circle(ov, (ix, iy), r, color_rgb, 2, cv2.LINE_AA)
            cv2.addWeighted(ov, a, canvas, 1.0 - a, 0.0, canvas)
    cv2.circle(canvas, (ix, iy), 6, color_rgb, -1, cv2.LINE_AA)
    cv2.circle(canvas, (ix, iy), 2, (255, 255, 255), -1, cv2.LINE_AA)


# ==================== PIL FRAMELESS TYPOGRAPHY & VECTOR ICONS ====================

def draw_text_shadow(
    draw: ImageDraw.ImageDraw,
    pos: tuple[float, float],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    anchor: str = "la",
    shadow_alpha: int = 235,
    offset: int = 3,
):
    a = fill[3]
    if a <= 3:
        return
    sa = int(shadow_alpha * (a / 255.0))
    x, y = pos
    for ox, oy in ((-offset, 0), (offset, 0), (0, -offset), (0, offset), (offset, offset + 1)):
        draw.text((x + ox, y + oy), text, font=font, fill=(4, 7, 12, sa), anchor=anchor)
    draw.text((x, y), text, font=font, fill=fill, anchor=anchor)


def draw_laser_pill(
    draw: ImageDraw.ImageDraw,
    ax: float,
    ay: float,
    tx: float,
    ty: float,
    title: str,
    sub: str = "",
    accent: tuple[int, int, int] = (245, 197, 66),
    alpha: float = 1.0,
    title_size: int = 26,
    sub_size: int = 19,
    align: str = "left",
):
    """
    Ultra-thin glowing laser leader line + translucent dark pill capsule (ZERO thick rectangular card!).
    +30% mobile-friendly font sizes for effortless one-handed Douyin viewing.
    """
    if alpha <= 0.02:
        return
    a255 = int(255 * clamp(alpha, 0.0, 1.0))
    f_t = FONTS.get(title_size, "bold")
    f_s = FONTS.get(sub_size, "bold")
    tb = draw.textbbox((0, 0), title, font=f_t)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    sw, sh = 0, 0
    if sub:
        sb = draw.textbbox((0, 0), sub, font=f_s)
        sw, sh = sb[2] - sb[0], sb[3] - sb[1]

    pad_x, pad_y = 18, 10
    pw = max(tw, sw) + pad_x * 2
    ph = (th + sh + 8 if sub else th) + pad_y * 2

    px = tx if align == "left" else (tx - pw if align == "right" else tx - pw / 2.0)
    px = int(round(clamp(px, SAFE_X0, SAFE_X1 - pw)))
    py = int(round(clamp(ty - ph / 2.0, 64, STAGE_H - 96 - ph)))

    # Ultra-thin laser leader line from anchor (ax, ay) to nearest pill edge
    edge_x = px if ax < px else (px + pw if ax > px + pw else ax)
    edge_y = py + ph * 0.5
    elbow_x = lerp(ax, edge_x, 0.65)
    draw.line([(ax, ay), (elbow_x, edge_y), (edge_x, edge_y)], fill=(*accent, int(225 * alpha)), width=2)
    draw.ellipse((ax - 5, ay - 5, ax + 5, ay + 5), fill=(*accent, a255), outline=(255, 255, 255, a255), width=1)

    # Translucent dark pill capsule (rounded radius = 14px, subtle 1.5px accent hairline)
    draw.rounded_rectangle(
        (px, py, px + pw, py + ph),
        radius=12,
        fill=(7, 12, 22, int(202 * alpha)),
        outline=(*accent, int(190 * alpha)),
        width=2,
    )
    # Left glowing vertical accent bar inside capsule
    draw.rounded_rectangle((px + 5, py + 7, px + 9, py + ph - 7), radius=2, fill=(*accent, a255))
    draw.text((px + pad_x + 4, py + pad_y - 2), title, font=f_t, fill=(255, 255, 255, a255), anchor="la")
    if sub:
        draw.text((px + pad_x + 4, py + pad_y + th + 6), sub, font=f_s, fill=(*accent, a255), anchor="la")


def draw_frameless_seal(
    overlay_img: Image.Image,
    cx: float,
    cy: float,
    lines: list[str],
    color: tuple[int, int, int] = (255, 66, 56),
    size: int = 44,
    rot_deg: float = -4.5,
    scale: float = 1.0,
    alpha: float = 1.0,
):
    """Frameless high-impact ink stamp (crisp double-line crimson/gold seal with transparent dark wash)."""
    if alpha <= 0.02:
        return
    f = FONTS.get(size, "bold")
    tmp = Image.new("RGBA", (720, 260), (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp)
    widths = [td.textbbox((0, 0), ln, font=f)[2] for ln in lines]
    lh = int(size * 1.25)
    bw = max(widths) + 52
    bh = lh * len(lines) + 28
    x0, y0 = (720 - bw) // 2, (260 - bh) // 2
    a255 = int(255 * clamp(alpha, 0.0, 1.0))
    td.rounded_rectangle((x0, y0, x0 + bw, y0 + bh), radius=8, fill=(20, 6, 8, int(196 * alpha)), outline=(*color, a255), width=4)
    td.rounded_rectangle((x0 + 6, y0 + 6, x0 + bw - 6, y0 + bh - 6), radius=5, outline=(255, 255, 255, int(90 * alpha)), width=1)
    for i, ln in enumerate(lines):
        td.text((360, y0 + 14 + int(lh * (i + 0.5))), ln, font=f, fill=(*color, a255), anchor="mm")
    if abs(scale - 1.0) > 1e-3:
        nw, nh = max(2, int(round(720 * scale))), max(2, int(round(260 * scale)))
        tmp = tmp.resize((nw, nh), Image.Resampling.BICUBIC)
    rot = tmp.rotate(rot_deg, resample=Image.Resampling.BICUBIC, expand=True)
    px, py = int(round(cx - rot.width / 2.0)), int(round(cy - rot.height / 2.0))
    overlay_img.alpha_composite(rot, (px, py))


def draw_ship_pil(
    overlay_img: Image.Image,
    cx: float,
    cy: float,
    scale: float = 1.0,
    rot_deg: float = 0.0,
    hull_rgb: tuple[int, int, int] = (196, 62, 40),
    trim_rgb: tuple[int, int, int] = (255, 224, 130),
    alpha: float = 1.0,
):
    if alpha <= 0.02:
        return
    a = int(255 * clamp(alpha, 0.0, 1.0))
    sz = 120
    tmp = Image.new("RGBA", (sz, sz), (0, 0, 0, 0))
    d = ImageDraw.Draw(tmp)
    m = sz // 2
    # Shadow under hull
    d.ellipse((m - 34, m + 10, m + 36, m + 20), fill=(4, 6, 10, int(125 * alpha)))
    # Steel trawler hull
    d.polygon([(m - 34, m + 2), (m + 38, m + 2), (m + 27, m + 16), (m - 29, m + 16)], fill=(*hull_rgb, a), outline=(*trim_rgb, a))
    # Wheelhouse & cabin
    d.rectangle((m - 18, m - 14, m + 6, m + 2), fill=(*hull_rgb, a), outline=(*trim_rgb, a), width=2)
    d.rectangle((m - 13, m - 10, m - 3, m - 4), fill=(255, 255, 255, int(180 * alpha)))
    # Mast & boom
    d.line([(m + 14, m + 2), (m + 14, m - 24)], fill=(*trim_rgb, a), width=2)
    d.line([(m + 7, m - 14), (m + 23, m - 14)], fill=(*trim_rgb, a), width=2)
    if abs(scale - 1.0) > 1e-3:
        ns = max(4, int(round(sz * scale)))
        tmp = tmp.resize((ns, ns), Image.Resampling.BICUBIC)
    if abs(rot_deg) > 0.1:
        tmp = tmp.rotate(rot_deg, resample=Image.Resampling.BICUBIC, expand=True)
    overlay_img.alpha_composite(tmp, (int(round(cx - tmp.width / 2.0)), int(round(cy - tmp.height / 2.0))))


def draw_fish_pil(draw: ImageDraw.ImageDraw, cx: float, cy: float, scale: float, rgb: tuple[int, int, int], alpha: float):
    if alpha <= 0.02:
        return
    a = int(255 * clamp(alpha, 0.0, 1.0))
    rx, ry = 15 * scale, 6.5 * scale
    draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=(*rgb, a))
    draw.polygon([(cx - rx + 2, cy), (cx - rx - 10 * scale, cy - 7 * scale), (cx - rx - 10 * scale, cy + 7 * scale)], fill=(*rgb, a))
    draw.ellipse((cx + rx * 0.45 - 2, cy - 2, cx + rx * 0.45 + 2, cy + 2), fill=(5, 7, 11, a))


# ==================== CHROME (TOP CHAPTER BAR + EYEBROW, HIDES AT 03:27.2!) ====================

def draw_top_chrome(band_img: Image.Image, chapter_idx: int, ep_sub: str, chrome_alpha: float):
    if chrome_alpha <= 0.01:
        return
    ov = Image.new("RGBA", (W_FULL, 112), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    a = clamp(chrome_alpha, 0.0, 1.0)

    f_eye = FONTS.get(20, "bold")
    d.text((38, 12), "经纬卷宗 · 第 12 期（第一季收官）", font=f_eye, fill=(245, 197, 66, int(205 * a)), anchor="la")
    d.text((W_FULL - 38, 12), ep_sub, font=f_eye, fill=(245, 197, 66, int(225 * a)), anchor="ra")
    d.line([(24, 46), (W_FULL - 24, 46)], fill=(255, 255, 255, int(34 * a)), width=1)

    f_ch = FONTS.get(22, "bold")
    cell_w = (W_FULL - 48) / 5.0
    for i, lbl in enumerate(CHAPTERS):
        cx = 24 + cell_w * (i + 0.5)
        if i == chapter_idx:
            col = (255, 255, 255, int(255 * a))
            d.rounded_rectangle((cx - cell_w * 0.40, 95, cx + cell_w * 0.40, 99), radius=2, fill=(245, 197, 66, int(255 * a)))
        elif i < chapter_idx:
            col = (255, 255, 255, int(148 * a))
        else:
            col = (255, 255, 255, int(92 * a))
        d.text((cx, 72), lbl, font=f_ch, fill=col, anchor="mm")
        if i < 4:
            sx = int(round(24 + cell_w * (i + 1)))
            d.line([(sx, 62), (sx, 82)], fill=(255, 255, 255, int(45 * a)), width=1)

    band_img.alpha_composite(ov, (0, 2))


def draw_brand_close(band_img: Image.Image, alpha: float):
    if alpha <= 0.01:
        return
    ov = Image.new("RGBA", (W_FULL, BAND_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    a = clamp(alpha, 0.0, 1.0)
    cy = STAGE_IN_BAND + STAGE_H // 2
    cx = W_FULL // 2
    lw = int(lerp(220, 480, ease_out(a)))
    d.line([(cx - lw // 2, cy - 72), (cx + lw // 2, cy - 72)], fill=(218, 178, 62, int(225 * a)), width=2)
    d.line([(cx - lw // 2, cy + 72), (cx + lw // 2, cy + 72)], fill=(218, 178, 62, int(225 * a)), width=2)

    f_brand = FONTS.get(86, "bold")
    spaced = "时 空 多 米 诺"
    glow_layer = Image.new("RGBA", (W_FULL, 220), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_layer)
    gd.text((cx, 110), spaced, font=f_brand, fill=(245, 197, 66, int(125 * a)), anchor="mm")
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(14))
    ov.alpha_composite(glow_layer, (0, cy - 110))
    d.text((cx, cy), spaced, font=f_brand, fill=(216, 176, 58, int(255 * a)), anchor="mm")
    band_img.alpha_composite(ov, (0, 0))


# ==================== SCENE TIMING EXTRACTOR (100% FROM ep12_timeline.json) ====================

def extract_cues(timeline: dict) -> dict:
    segs = {}
    seg_idx = 1
    for sc in timeline["scenes"]:
        if "segments" in sc:
            for s in sc["segments"]:
                segs[s["seg_id"]] = s
        else:
            sc_start = sc["start_ms"]
            for p in sc.get("parts", []):
                gs = p.get("global_start_ms", sc_start + p.get("local_start_ms", 0))
                ge = p.get("global_end_ms", sc_start + p.get("local_end_ms", p.get("duration_ms", 0)))
                segs[f"seg_{seg_idx:03d}"] = {"global_start_ms": gs, "global_end_ms": ge}
                seg_idx += 1
    tr = {k: v["global_ms"] / 1000.0 for sc in timeline["scenes"] for k, v in sc["triggers"].items()}
    sub_by_phrase = {}
    for sc in timeline["scenes"]:
        for c in sc["sub_cues"]:
            sub_by_phrase[c["text"]] = (c["global_start_ms"] / 1000.0, c["global_end_ms"] / 1000.0)

    def find_sub(substr: str, fallback: float) -> float:
        for txt, (t0, _) in sub_by_phrase.items():
            if substr in txt:
                return t0
        return fallback

    def seg_start(key: str, fallback: float) -> float:
        return segs[key]["global_start_ms"] / 1000.0 if key in segs else fallback

    def seg_end(key: str, fallback: float) -> float:
        return segs[key]["global_end_ms"] / 1000.0 if key in segs else fallback

    total_s = timeline["total_duration_ms"] / 1000.0
    s01_end = timeline["scenes"][0]["end_ms"] / 1000.0
    s02_end = timeline["scenes"][1]["end_ms"] / 1000.0
    s03_end = timeline["scenes"][2]["end_ms"] / 1000.0
    s04_end = timeline["scenes"][3]["end_ms"] / 1000.0
    t_act5 = seg_start("seg_020", 171.30)  # 171.30s (02:51.30 ON TIME!)

    return {
        "total": total_s,
        "s01_end": s01_end,                                         # 22.05s
        "s02_end": s02_end,                                         # 59.66s
        "s03_end": s03_end,                                         # 101.35s
        "s04_end": s04_end,                                         # 132.56s
        "act5_start": t_act5,                                       # 171.30s (02:51.30!)
        # Act 1
        "t_fourth": tr.get("hook_fourth_lake", 2.87),
        "t_shrink": tr.get("hook_shrink_10pct", 9.15),
        "t_ships": tr.get("hook_desert_ships", 12.25),
        "t_sonar": 16.31,
        # Act 2
        "t_aral_lock": tr.get("aral_lock", 27.54),
        "t_68k": seg_start("seg_005", 28.85),                       # 28.85s
        "t_rivers": tr.get("two_rivers", 37.72) - 2.0,              # ~35.7s
        "t_divert": seg_start("seg_006", 41.22),                    # 41.22s (FIXED!)
        "t_cut": tr.get("lifeline_cut", 57.75) - 1.5,               # ~56.25s
        # Act 3A
        "t_1987": find_sub("1987年", 62.88),
        "t_1998": find_sub("1998年", 68.02),
        "t_2007": find_sub("2007年", 75.13),
        "t_2014": find_sub("2014年8月", 81.53),
        "t_aralkum": find_sub("阿拉尔库姆沙漠", 86.24),
        "t_sal_start": find_sub("盐度从每升10克", 90.10),
        "t_sal_35": find_sub("35克的大洋海水", 95.70),
        "t_fish_dead": find_sub("原生鱼群几乎全军覆没", 98.40),
        # Act 3B (Ports & Graveyard)
        "t_moynaq": find_sub("穆伊纳克港", 107.05),
        "t_aralsk": find_sub("阿拉尔斯克港", 116.17),
        "t_grave_start": find_sub("无水可航的钢铁渔船", 120.41),
        "t_grave_stamp": find_sub("荒漠船坟场", 128.06),
        # Act 4 (STRICTLY zero early spoilers!)
        "t_dam": find_sub("2005年，哈萨克斯坦", 137.22),
        "t_rev_area": find_sub("2003到2008年", 150.12),
        "t_rev_depth": find_sub("最大水深从30米", 157.21),
        "t_rev_sal": find_sub("修复区平均盐度", 160.67),
        "t_rev_fish": find_sub("约24种淡水鱼", 164.92),
        # Act 5 (Dual-World -> Interactive -> 1.4s Archive -> Kola -> Clean Hidden-Bar Brand Close)
        "t_inter": find_sub("如果回到1960年代", 183.91),
        "t_arch0": seg_end("seg_022", 189.04),                      # 189.04s
        "t_next": seg_start("seg_023", 190.44),                     # 190.44s
        "t_kola_title": find_sub("俄罗斯科拉半岛", 192.86),
        "t_kola_dive": seg_start("seg_024", 196.30),                # 196.30s
        "t_kola_180": find_sub("180度高温", 200.06),
        "t_fade_start": 206.20,                                     # 03:26.20 (1.0s smooth cross-dissolve to black!)
        "t_clear": 207.20,                                          # 03:27.20 (clear complete + start brand fade-in!)
        "t_brand": 207.20,                                          # 03:27.20 (immediate seamless brand fade-in!)
    }


def lerp_ring(r_a: list[tuple[float, float]], r_b: list[tuple[float, float]], u: float) -> list[tuple[float, float]]:
    return [(lerp(a[0], b[0], u), lerp(a[1], b[1], u)) for a, b in zip(r_a, r_b)]


# ==================== MASTER FRAME COMPOSITOR ====================

class SpectralRenderer:
    def __init__(self, stages: dict[str, SatStage], cues: dict):
        self.st = stages
        self.c = cues

    def render_band(self, t: float) -> np.ndarray:
        """Render active middle band (1080x740); FFmpeg pads top/bottom #05070B letterbox in C."""
        c = self.c
        band = Image.new("RGBA", (W_FULL, BAND_H), (5, 7, 11, 255))

        # 1.0s smooth cross-dissolve to black (03:26.20 -> 03:27.20) + seamless brand fade-in at 03:27.20!
        fade_u = ease_in_out(clamp((t - c["t_fade_start"]) / max(0.1, c["t_clear"] - c["t_fade_start"]), 0.0, 1.0))
        scene_alpha = 1.0 - fade_u
        chrome_alpha = 1.0 - fade_u
        brand_alpha = ease_out(clamp((t - c["t_brand"]) / 0.55, 0.0, 1.0))

        if t < c["s01_end"]:
            ch_idx, ep_sub = 0, "中亚咸海 · 45.00°N 59.00°E"
        elif t < c["s02_end"]:
            ch_idx, ep_sub = 1, "阿姆河 / 锡尔河 · 1960 年代引水改道"
        elif t < c["s04_end"]:
            ch_idx, ep_sub = 2, "1987–2014 卫星时空抹除 · 双港荒漠化"
        elif t < c["act5_start"]:
            ch_idx, ep_sub = 3, "2005 科卡拉尔大坝 · 北咸海逆转"
        else:
            ch_idx = 4
            ep_sub = "SEASON 02 // 俄罗斯科拉半岛 (69.40°N, 30.61°E)" if t >= c["t_next"] else "季终双界对照 · 中亚咸海"

        if scene_alpha > 0.005:
            if t < c["s01_end"]:
                stage_rgb, ov = self._render_act1(t)
            elif t < c["s02_end"]:
                stage_rgb, ov = self._render_act2(t)
            elif t < c["s03_end"]:
                stage_rgb, ov = self._render_act3a(t)
            elif t < c["s04_end"]:
                stage_rgb, ov = self._render_act3b(t)
            elif t < c["act5_start"]:
                stage_rgb, ov = self._render_act4(t)
            else:
                stage_rgb, ov = self._render_act5(t)

            # Apply vignette + silky smooth 64px edge feather (R-LAY-05 zero bright-edge violations, zero hard seam!) + R-LAY-08 fixed watermark
            st_f = stage_rgb.astype(np.float32) * VIGNETTE
            _edge = np.linspace(0.22, 1.0, 64, dtype=np.float32).reshape(1, 64, 1)
            st_f[:, :64, :] *= _edge
            st_f[:, STAGE_W - 64:, :] *= _edge[:, ::-1, :]
            wm = ImageDraw.Draw(ov)
            wm.text((72, 14), "经纬卷宗 · 时空多米诺", font=FONTS.get(16, "bold"), fill=(255, 255, 255, 118), anchor="la")
            ov_np = np.asarray(ov, dtype=np.float32)
            oa = ov_np[:, :, 3:4] * (1.0 / 255.0)
            comp = st_f * (1.0 - oa) + ov_np[:, :, :3] * oa
            if scene_alpha < 0.998:
                comp = comp * scene_alpha + np.array([[[5.0, 7.0, 11.0]]], dtype=np.float32) * (1.0 - scene_alpha)
            stage_out = np.clip(comp, 0, 255).astype(np.uint8)
            band.paste(Image.fromarray(stage_out, mode="RGB"), (0, STAGE_IN_BAND))

            if chrome_alpha > 0.02:
                hd = ImageDraw.Draw(band)
                ha = int(90 * chrome_alpha)
                hd.line([(0, STAGE_IN_BAND), (W_FULL, STAGE_IN_BAND)], fill=(245, 197, 66, ha), width=1)
                hd.line([(0, STAGE_IN_BAND + STAGE_H), (W_FULL, STAGE_IN_BAND + STAGE_H)], fill=(245, 197, 66, ha), width=1)

        draw_top_chrome(band, ch_idx, ep_sub, chrome_alpha)
        draw_brand_close(band, brand_alpha)
        return np.asarray(band.convert("RGB"))

    def render_frame(self, t: float) -> np.ndarray:
        full = np.full((H_FULL, W_FULL, 3), (5, 7, 11), dtype=np.uint8)
        full[BAND_TOP : BAND_TOP + BAND_H, :, :] = self.render_band(t)
        return full

    # -------------------- ACT 1: 01 第四湖萎缩 (00:00 – 00:22.05) --------------------
    # Upgraded v2.0: ZERO vertical split line! Smooth time-lapse lake draining + Red-Pen Strike/Split "先认后翻" card!
    def _render_act1(self, t: float):
        c = self.c
        k = ease_in_out(clamp(t / c["s01_end"], 0.0, 1.0))
        st = self.st["aral_full"]
        # Shift lake slightly RIGHT so the top-left "先认后翻" card never covers the Aral Sea shoreline!
        eff, tx, ty = st.compute_affine(scale=lerp(1.00, 1.18, k), pan_x=lerp(90, 118, k), pan_y=lerp(10, -8, k))
        stage = st.warp(eff, tx, ty)

        shore_px = [st.project(p, eff, tx, ty) for p in GEO["SHORE_1960"]]
        n87_px = [st.project(p, eff, tx, ty) for p in GEO["NORTH_1987"]]
        s87_px = [st.project(p, eff, tx, ty) for p in GEO["SOUTH_1987"]]
        west_px = [st.project(p, eff, tx, ty) for p in GEO["WEST_2007"]]

        # Continuous time-lapse draining (NO ugly vertical split line!)
        drain_p = ease_in_out(clamp((t - (c["t_shrink"] - 1.2)) / 5.5, 0.0, 1.0))
        if drain_p <= 0.01:
            render_spectral_water(stage, [shore_px], t, alpha=1.0)
        else:
            # Concentric white salt-crust rings bloom as water drains away!
            render_salt_bathtub_rings(stage, shore_px, [west_px], alpha=drain_p)
            if drain_p < 0.55:
                u = drain_p / 0.55
                render_spectral_water(stage, [shore_px], t, alpha=1.0 - u)
                render_spectral_water(stage, [n87_px, s87_px], t, alpha=u)
            else:
                u = (drain_p - 0.55) / 0.45
                render_spectral_water(stage, [n87_px, s87_px], t, alpha=1.0 - u)
                render_spectral_water(stage, [west_px], t, alpha=0.88)

        # Sonar shockwave centered directly on the Aral Sea on opening beat
        if c["t_sonar"] <= t <= c["t_sonar"] + 1.0:
            sp = (t - c["t_sonar"]) / 1.0
            cx_aral, cy_aral = st.project(GEO["ARAL"], eff, tx, ty)
            r = int(round(24 + ease_out(sp) * 210))
            ov_s = stage.copy()
            cv2.circle(ov_s, (int(round(cx_aral)), int(round(cy_aral))), r, (245, 197, 66), 4, cv2.LINE_AA)
            cv2.addWeighted(ov_s, (1.0 - sp) * 0.85, stage, 1.0 - (1.0 - sp) * 0.85, 0.0, stage)

        ov = Image.new("RGBA", (STAGE_W, STAGE_H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # v2.0 "先认后翻" Red-Pen Strike & Split Card (x=72, y=68 >= 64px, w=372 <= 380px — zero watermark/lake overlap!)
        card_in = ease_out(clamp((t - max(0.2, c["t_fourth"] - 1.2)) / 0.55, 0.0, 1.0))
        strike_p = ease_out(clamp((t - (c["t_shrink"] - 0.5)) / 0.65, 0.0, 1.0))
        reveal_p = ease_out(clamp((t - (c["t_shrink"] + 0.10)) / 0.55, 0.0, 1.0))
        if card_in > 0.01:
            a = int(255 * card_in)
            cx, cy, cw = 72, 68, 372
            split_gap = int(round(reveal_p * 12))

            # Top half: Official 1960 baseline ("世界第四大湖 · 68,000 km²")
            top_h = 128
            d.rounded_rectangle([cx, cy, cx + cw, cy + top_h], radius=10, fill=(8, 15, 28, int(224 * card_in)), outline=(245, 197, 66, a) if strike_p < 0.1 else (239, 68, 68, a), width=2)
            d.rectangle([cx, cy + 8, cx + 5, cy + top_h - 8], fill=(56, 189, 248, a))
            draw_text_shadow(d, (cx + 18, cy + 12), "1960 · 世界第四大内陆湖", FONTS.get(22, "bold"), (125, 211, 252, a))
            val_col = (180, 190, 205, int(150 * card_in)) if strike_p > 0.45 else (255, 255, 255, a)
            draw_text_shadow(d, (cx + 18, cy + 44), "68,000 km²", FONTS.get(46, "bold"), val_col)
            draw_text_shadow(d, (cx + 18, cy + 96), "≈ 整个宁夏回族自治区面积", FONTS.get(20, "bold"), (245, 197, 66, int(a * (0.55 if strike_p > 0.45 else 1.0))))

            # Crimson Red-Pen Slash across 68,000 km²!
            if strike_p > 0.01:
                sx0, sy0 = cx + 16, cy + 78
                sx1 = int(round(lerp(sx0, cx + 286, strike_p)))
                sy1 = int(round(lerp(sy0, cy + 64, strike_p)))
                d.line([(sx0, sy0), (sx1, sy1)], fill=(239, 68, 68, a), width=6)

            # Bottom half: Splits open to reveal 2014 Truth Ledger ("萎缩至 10% · 仅剩一成残水")
            if reveal_p > 0.01:
                ra = int(255 * card_in * reveal_p)
                by = cy + top_h + split_gap
                bh = 122
                d.rounded_rectangle([cx, by, cx + cw, by + bh], radius=10, fill=(95, 18, 22, int(232 * card_in * reveal_p)), outline=(255, 92, 82, ra), width=2)
                d.rectangle([cx, by + 8, cx + 5, by + bh - 8], fill=(255, 92, 82, ra))
                draw_text_shadow(d, (cx + 18, by + 12), "2014 · 白色盐漠吞噬湖底", FONTS.get(21, "bold"), (255, 185, 175, ra))
                draw_text_shadow(d, (cx + 18, by + 44), "萎缩至 10%", FONTS.get(42, "bold"), (255, 255, 255, ra))
                draw_text_shadow(d, (cx + 18, by + 90), "钢铁渔船搁浅在滚烫沙丘", FONTS.get(19, "bold"), (255, 224, 130, ra))

        # 3 Stranded steel trawler icons appear directly on the exposed dry eastern lakebed!
        sa = ease_out(clamp((t - (c["t_ships"] - 1.2)) / 0.55, 0.0, 1.0))
        if sa > 0.01:
            ax, ay = st.project(GEO["ARAL"], eff, tx, ty)
            ships = [(int(ax + 12), int(ay + 24), 1.18, 11), (int(ax + 84), int(ay + 66), 1.10, -9), (int(ax + 48), int(ay - 28), 1.02, 8)]
            for sx, sy, sc, rot in ships:
                if 480 < sx < SAFE_X1 + 20:
                    draw_ship_pil(ov, sx, sy, sc, rot, (196, 62, 40), (255, 224, 130), sa)

        return stage, ov

    # -------------------- ACT 2: 02 截流引水渠 (00:22.05 – 00:59.66) --------------------
    def _render_act2(self, t: float):
        c = self.c
        lt = t - c["s01_end"]
        dur = c["s02_end"] - c["s01_end"]

        # Unified Continuous Exponential Zoom-In (00:22.05 .. 00:28.50, ZERO hard jump cuts!)
        # Web Mercator cam_z linear interpolation IS true exponential scale magnification!
        t_zoom_end = 6.45  # 22.05 + 6.45 = 28.50s
        if lt < t_zoom_end:
            u = ease_in_out(clamp(lt / t_zoom_end, 0.0, 1.0))
            cam_z = lerp(3.26, 5.62, u)
            # Exponentially weighted center glide so target Aral Sea tracks dead-smoothly without drift
            w_pos = (2.0 ** (cam_z - 3.26) - 1.0) / (2.0 ** (5.62 - 3.26) - 1.0)
            # Blend gentle ease_in_out with exponential tracking for cinematic feel
            u_pos = lerp(u, w_pos, 0.55)
            cam_lon = lerp(50.0, 61.55, u_pos)
            cam_lat = lerp(52.2, 43.35, u_pos)
        else:
            k2 = ease_in_out(clamp((lt - t_zoom_end) / max(1.0, dur - t_zoom_end), 0.0, 1.0))
            cam_z = lerp(5.62, 5.92, k2)
            cam_lon = lerp(61.55, 62.10, k2)
            cam_lat = lerp(43.35, 43.18, k2)

        stage = render_pyramid(self.st, ["eurasia", "basin", "watershed"], cam_lon, cam_lat, cam_z)
        proj = lambda ll: project_cam(ll, cam_lon, cam_lat, cam_z)

        ov = Image.new("RGBA", (STAGE_W, STAGE_H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # Continuous sapphire Aral Sea water body (always pixel-locked via unified projection!)
        shore_px = [proj(p) for p in GEO["SHORE_1960"]]
        cut_k = ease_in_out(clamp((t - c["t_cut"]) / 2.2, 0.0, 1.0))
        render_spectral_water(stage, [shore_px], t, alpha=lerp(0.95, 0.58, cut_k))

        # Top-left Zoom-In Locator Title: smooth 0.7s fade-out over 00:26.50 – 00:27.20 (NEVER snaps off!)
        title_fade_in = ease_out(clamp(lt / 0.45, 0.0, 1.0))
        title_fade_out = 1.0 - ease_in_out(clamp((t - 26.50) / 0.70, 0.0, 1.0))
        z_a = title_fade_in * title_fade_out
        if z_a > 0.01:
            p_aral = proj(GEO["ARAL"])
            draw_pulse_cv(stage, p_aral[0], p_aral[1], (245, 197, 66), t, 50.0, z_a)
            a = int(255 * z_a)
            # Smoothly cross-text from Eurasia Macro -> Kazakhstan-Uzbekistan Basin halfway through zoom
            lbl_top = "欧亚大陆 · 中亚腹地" if lt < 2.6 else "哈乌交界内陆盆地"
            draw_text_shadow(d, (42, 46), lbl_top, FONTS.get(44, "bold"), (245, 197, 66, a))
            draw_text_shadow(d, (42, 102), "连续推近锁定中亚咸海全流域", FONTS.get(26, "bold"), (255, 255, 255, a))
            if lt > 0.9:
                pa = ease_out(clamp((lt - 0.9) / 0.45, 0.0, 1.0)) * z_a
                draw_laser_pill(d, p_aral[0], p_aral[1], p_aral[0] + 55, p_aral[1] - 48, "中亚咸海", "45.00°N 59.00°E", (255, 72, 60), pa)

        # Layer 1: Frameless Chinese-scale water metrics in top-left whitespace (strictly on seg_005 = 28.85s!)
        m_a = ease_out(clamp((t - (c["t_68k"] - 0.1)) / 0.50, 0.0, 1.0))
        if m_a > 0.01:
            ma = int(255 * m_a)
            draw_text_shadow(d, (38, 42), "68,000 km²", FONTS.get(52, "bold"), (255, 255, 255, ma))
            draw_text_shadow(d, (38, 102), "≈ 整个宁夏回族自治区面积", FONTS.get(24, "bold"), (125, 211, 252, ma))
            v_a = ease_out(clamp((t - (c["t_68k"] + 3.2)) / 0.45, 0.0, 1.0))
            if v_a > 0.01:
                va = int(255 * v_a)
                draw_text_shadow(d, (38, 142), "蓄水量 1,100 km³", FONTS.get(36, "bold"), (245, 197, 66, va))
                draw_text_shadow(d, (38, 186), "≈ 28 个三峡水库", FONTS.get(24, "bold"), (255, 224, 130, va))

        # Layer 2: Syr Darya & Amu Darya luminous blue river arteries
        if t >= c["t_rivers"] - 0.3:
            rp = ease_out(clamp((t - (c["t_rivers"] - 0.3)) / 2.6, 0.0, 1.0))
            syr_px = [proj(p) for p in GEO["SYR_DARYA"]]
            amu_px = [proj(p) for p in GEO["AMU_DARYA"]]
            if t < c["t_cut"] - 0.4:
                draw_glow_polyline(stage, syr_px, rp, (56, 189, 248), 5, True, t, 1.0)
                draw_glow_polyline(stage, amu_px, rp, (56, 189, 248), 6, True, t, 1.0)
            else:
                draw_glow_polyline(stage, syr_px[:5], 1.0, (56, 189, 248), 5, True, t, 1.0)
                draw_glow_polyline(stage, syr_px[4:], 1.0, (255, 66, 56), 5, True, t, 1.0)
                draw_glow_polyline(stage, amu_px[:4], 1.0, (56, 189, 248), 5, True, t, 1.0)
                draw_glow_polyline(stage, amu_px[3:], 1.0, (255, 66, 56), 5, True, t, 1.0)

            p_syr_mid = syr_px[2]
            p_amu_mid = amu_px[2]
            draw_laser_pill(d, p_syr_mid[0], p_syr_mid[1], 665, 86, "锡尔河 · 北线补水", "冰川融水动脉", (56, 189, 248), rp, align="left")
            draw_laser_pill(d, p_amu_mid[0], p_amu_mid[1], 110, 446, "阿姆河 · 南线补水", "中亚最大入湖河", (56, 189, 248), rp, align="left")

        # Layer 3: Drop 6 glowing amber-gold cotton irrigation canals strictly on seg_006 (41.22s)!
        if t >= c["t_divert"] - 0.1:
            n_canals = 0
            for idx, canal in enumerate(GEO["CANALS"]):
                cp = ease_out(clamp((t - (c["t_divert"] + idx * 1.1)) / 1.1, 0.0, 1.0))
                if cp > 0.02:
                    n_canals += 1
                    c_px = [proj(p) for p in canal]
                    head = draw_glow_polyline(stage, c_px, cp, (255, 184, 0), 4, True, t, 1.0)
                    if cp > 0.85 and head is not None:
                        draw_pulse_cv(stage, head[0], head[1], (255, 184, 0), t + idx * 0.25, 22.0, 0.85)
            ca = ease_out(clamp((t - c["t_divert"]) / 0.45, 0.0, 1.0))
            if ca > 0.01:
                draw_text_shadow(d, (38, 244), f"1960s 棉花引水渠：{n_canals}/6", FONTS.get(28, "bold"), (255, 198, 42, int(255 * ca)))

        # Layer 4: Frameless Crimson Blockade Seal on "生命线切断" (56.25s)!
        if t >= c["t_cut"] - 0.1:
            sk = clamp((t - (c["t_cut"] - 0.1)) / 0.34, 0.0, 1.0)
            draw_frameless_seal(ov, 680, 345, ["生命线切断 · 零补水"], (255, 66, 56), 40, -5.0, lerp(1.48, 1.0, ease_out_back(sk)), clamp(sk * 1.4, 0.0, 1.0))

        return stage, ov

    # -------------------- ACT 3A: 03 卫星时空抹除 & 盐度飙升 (00:59.66 – 01:41.35) --------------------
    def _render_act3a(self, t: float):
        c = self.c
        lt = t - c["s02_end"]
        dur = c["s03_end"] - c["s02_end"]
        st = self.st["aral_full"]
        k = ease_in_out(clamp(lt / dur, 0.0, 1.0))
        # Center lake slightly left-of-center so right desert whitespace holds Aralkum label & Salinity Scale cleanly!
        eff, tx, ty = st.compute_affine(scale=lerp(1.00, 1.18, k), pan_x=lerp(-42.0, -58.0, k), pan_y=lerp(16.0, 4.0, k))
        stage = st.warp(eff, tx, ty)

        # Determine exact era synced to narration timestamps!
        era = 0
        if t >= c["t_2014"] - 0.1:
            era = 4
        elif t >= c["t_2007"] - 0.1:
            era = 3
        elif t >= c["t_1998"] - 0.1:
            era = 2
        elif t >= c["t_1987"] - 0.1:
            era = 1

        proj = lambda ring: [st.project(p, eff, tx, ty) for p in ring]
        s1960 = proj(GEO["SHORE_1960"])

        if era == 0:
            water_rings = [s1960]
        elif era == 1:
            water_rings = [proj(GEO["NORTH_1987"]), proj(GEO["SOUTH_1987"])]
        elif era == 2:
            water_rings = [proj(GEO["NORTH_1998"]), proj(GEO["SOUTH_1998"])]
        elif era == 3:
            water_rings = [proj(GEO["NORTH_2007"]), proj(GEO["WEST_2007"]), proj(GEO["EAST_2007"]), proj(GEO["TUSH_2007"])]
        else:
            water_rings = [proj(GEO["NORTH_2007"]), proj(GEO["WEST_2007"]), proj(GEO["TUSH_2007"])]

        # Render white concentric salt-crust bath-tub rings wherever water receded + deep sapphire remaining water!
        if era >= 1:
            render_salt_bathtub_rings(stage, s1960, water_rings, alpha=1.0, highlight_east_px=proj(GEO["EAST_2007"]) if era == 4 else None)
        render_spectral_water(stage, water_rings, t, alpha=1.0)

        ov = Image.new("RGBA", (STAGE_W, STAGE_H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # 1) Top Floating Frameless Horizontal Timeline Scrubber (clear of top-left watermark!)
        sx0, sx1, sy = 190, 868, 66
        d.line([(sx0, sy), (sx1, sy)], fill=(255, 255, 255, 72), width=3)
        years = ["1960", "1987", "1998", "2007", "2014"]
        prog_u = clamp(era / 4.0, 0.0, 1.0)
        cur_x = lerp(sx0, sx1, prog_u)
        d.line([(sx0, sy), (cur_x, sy)], fill=(255, 72, 60, 240), width=5)
        for i, yr in enumerate(years):
            ux = lerp(sx0, sx1, i / 4.0)
            lit = i <= era
            col = (245, 197, 66, 255) if i == era else ((255, 255, 255, 220) if lit else (255, 255, 255, 105))
            r = 9 if i == era else 6
            d.ellipse((ux - r, sy - r, ux + r, sy + r), fill=col, outline=(5, 7, 11, 255), width=2)
            draw_text_shadow(d, (ux, sy - 24), yr, FONTS.get(22 if i == era else 18, "bold"), col, anchor="mm", offset=2)

        # 2) Upper-Left Frameless Giant Year / Area Readout (ZERO black box!)
        era_info = [
            ("1960", "68,000 km²", "世界第四大湖", (125, 211, 252)),
            ("1987", "南北分裂", "拦腰裂成南北两半", (255, 210, 80)),
            ("1998", "28,687 km²", "世界第四跌落第八", (245, 197, 66)),
            ("2007", "仅剩约 10%", "碎裂成四块孤水", (255, 92, 76)),
            ("2014.08", "东盆地干涸", "裸露湖底化作盐漠", (255, 66, 56)),
        ][era]
        draw_text_shadow(d, (40, 112), era_info[0], FONTS.get(30, "bold"), (*era_info[3], 255))
        draw_text_shadow(d, (40, 148), era_info[1], FONTS.get(56, "bold"), (255, 255, 255, 255))
        draw_text_shadow(d, (40, 218), era_info[2], FONTS.get(26, "bold"), (*era_info[3], 255))

        # 3) 2014 Aralkum Desert Label pulled via ultra-thin laser line into RIGHT desert whitespace (NEVER covering lakebed!)
        if t >= c["t_aralkum"] - 0.15 and t < c["t_sal_start"] - 0.15:
            da = ease_out(clamp((t - (c["t_aralkum"] - 0.15)) / 0.45, 0.0, 1.0))
            p_east = st.project((60.30, 44.88), eff, tx, ty)
            draw_laser_pill(d, p_east[0], p_east[1], 664, 305, "阿拉尔库姆沙漠", "2014.08 东盆地彻底干涸", (255, 82, 68), da, align="left")

        # 4) Frameless Vertical Spectral Salinity Scale on right edge (10 g/L -> 35+ g/L!) strictly at 01:30.10!
        if t >= c["t_sal_start"] - 0.1:
            sa = ease_out(clamp((t - (c["t_sal_start"] - 0.1)) / 0.45, 0.0, 1.0))
            sp = ease_in_out(clamp((t - c["t_sal_start"]) / 6.2, 0.0, 1.0))
            cur_sal = lerp(10.0, 36.2, sp)
            a255 = int(255 * sa)

            gx, gy0, gy1, gw = 858, 126, 424, 24
            # Frosted minimal vertical bar (no outer black box!)
            d.rounded_rectangle((gx, gy0, gx + gw, gy1), radius=12, fill=(10, 16, 26, int(195 * sa)), outline=(255, 255, 255, int(90 * sa)), width=1)
            fill_h = int((gy1 - gy0) * clamp(cur_sal / 42.0, 0.0, 1.0))
            bar_col = (56, 189, 248) if cur_sal < 20 else ((245, 197, 66) if cur_sal < 30 else (255, 66, 56))
            if fill_h > 4:
                d.rounded_rectangle((gx + 3, gy1 - fill_h, gx + gw - 3, gy1 - 3), radius=9, fill=(*bar_col, a255))

            # 35 g/L Ocean Seawater Reference Tick Line
            y35 = gy1 - int((gy1 - gy0) * (35.0 / 42.0))
            d.line([(gx - 22, y35), (gx + gw + 14, y35)], fill=(56, 189, 248, a255), width=3)
            draw_text_shadow(d, (gx - 28, y35), "35 g/L 大洋海水线", FONTS.get(22, "bold"), (125, 211, 252, a255), anchor="rm", offset=2)

            # Giant frameless salinity readout directly left of the bar
            sal_txt = "35 g/L+" if cur_sal >= 35.0 else f"{cur_sal:.0f} g/L"
            draw_text_shadow(d, (gx - 28, gy0 + 115), "湖水盐度飙升", FONTS.get(24, "bold"), (255, 224, 130, a255), anchor="rm")
            draw_text_shadow(d, (gx - 28, gy0 + 168), sal_txt, FONTS.get(54, "bold"), (*bar_col, a255), anchor="rm")
            if t >= c["t_sal_35"] - 0.1:
                draw_text_shadow(d, (gx - 28, gy0 + 216), "直逼/反超大洋海水", FONTS.get(24, "bold"), (255, 92, 76, a255), anchor="rm")
            if t >= c["t_fish_dead"] - 0.2:
                draw_text_shadow(d, (gx - 28, gy0 + 252), "原生鱼群几乎全军覆没", FONTS.get(24, "bold"), (255, 255, 255, a255), anchor="rm")

        return stage, ov

    # -------------------- ACT 3B: 03 双港推进微距 + 荒漠船坟场 (01:41.35 – 02:12.56, ZERO static freeze!) --------------------
    def _render_act3b(self, t: float):
        c = self.c
        t_aralsk = c["t_aralsk"]
        t_grave = c["t_grave_start"]
        ov = Image.new("RGBA", (STAGE_W, STAGE_H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # Sub-shot 1 (101.35 .. 116.17): Smooth continuous push-in toward South Shore Moynaq Port!
        if t < t_aralsk - 0.25:
            k = ease_in_out(clamp((t - c["s03_end"]) / max(1.0, (t_aralsk - 0.25) - c["s03_end"]), 0.0, 1.0))
            st = self.st["aral_full"]
            eff, tx, ty = st.compute_affine(scale=lerp(1.08, 1.58, k), focus_ll=(59.10, 44.10), pan_x=lerp(-20, 40, k), pan_y=lerp(-15, 28, k))
            stage = st.warp(eff, tx, ty)
            s1960 = [st.project(p, eff, tx, ty) for p in GEO["SHORE_1960"]]
            west = [st.project(p, eff, tx, ty) for p in GEO["WEST_2007"]]
            north = [st.project(p, eff, tx, ty) for p in GEO["NORTH_2007"]]
            render_salt_bathtub_rings(stage, s1960, [west, north], alpha=0.95)
            render_spectral_water(stage, [west, north], t, alpha=0.95)

            if t >= c["t_moynaq"] - 0.3:
                ma = ease_out(clamp((t - (c["t_moynaq"] - 0.3)) / 0.45, 0.0, 1.0))
                p_m = st.project(GEO["MOYNAQ"], eff, tx, ty)
                p_w = st.project((58.78, 44.45), eff, tx, ty)
                draw_glow_polyline(stage, [p_m, p_w], ease_out(clamp((t - c["t_moynaq"]) / 1.4, 0.0, 1.0)), (255, 66, 56), 5, True, t, ma)
                draw_pulse_cv(stage, p_m[0], p_m[1], (255, 66, 56), t, 46.0, ma)
                draw_laser_pill(d, p_m[0], p_m[1], p_m[0] + 64, p_m[1] - 18, "乌兹别克斯坦 · 穆伊纳克港", "退离水岸 30–90 km", (255, 72, 60), ma)
                # Giant frameless top-left metric
                a255 = int(255 * ma)
                draw_text_shadow(d, (40, 46), "南岸 · 穆伊纳克港", FONTS.get(30, "bold"), (255, 110, 96, a255))
                draw_text_shadow(d, (40, 88), "距岸 30–90 km", FONTS.get(54, "bold"), (255, 255, 255, a255))
                draw_text_shadow(d, (40, 156), "原约 3 万渔业人口失水衰落", FONTS.get(26, "bold"), (245, 197, 66, a255))
            else:
                a0 = ease_out(clamp((t - c["s03_end"]) / 0.45, 0.0, 1.0))
                draw_text_shadow(d, (40, 48), "大湖退场 · 港口搁浅内陆", FONTS.get(40, "bold"), (245, 197, 66, int(255 * a0)))
            return stage, ov

        # Sub-shot 2 (115.9 .. 120.41): Smooth zoom onto North Shore Aralsk Port!
        if t < t_grave:
            k = ease_in_out(clamp((t - (t_aralsk - 0.25)) / max(0.8, t_grave - (t_aralsk - 0.25)), 0.0, 1.0))
            st = self.st["aralsk"]
            eff, tx, ty = st.compute_affine(scale=lerp(1.00, 1.28, k), focus_ll=GEO["ARALSK"], pan_x=lerp(15, -18, k), pan_y=lerp(-8, 8, k))
            stage = st.warp(eff, tx, ty)
            aa = ease_out(clamp((t - (t_aralsk - 0.2)) / 0.4, 0.0, 1.0))
            p_a = st.project(GEO["ARALSK"], eff, tx, ty)
            p_shore = st.project((61.26, 46.50), eff, tx, ty)
            draw_glow_polyline(stage, [p_a, p_shore], ease_out(clamp((t - t_aralsk) / 1.1, 0.0, 1.0)), (245, 197, 66), 5, True, t, aa)
            draw_pulse_cv(stage, p_a[0], p_a[1], (245, 197, 66), t, 48.0, aa)
            draw_laser_pill(d, p_a[0], p_a[1], p_a[0] - 58, p_a[1] + 56, "哈萨克斯坦 · 阿拉尔斯克港", "退离水岸约 15 km", (245, 197, 66), aa, align="right")
            a255 = int(255 * aa)
            draw_text_shadow(d, (40, 46), "北岸 · 阿拉尔斯克港", FONTS.get(30, "bold"), (245, 197, 66, a255))
            draw_text_shadow(d, (40, 88), "退离湖岸约 15 km", FONTS.get(52, "bold"), (255, 255, 255, a255))
            return stage, ov

        # Sub-shot 3 (120.41 .. 132.56): Moynaq Ship Graveyard Close-Up — ALL TEXT IN TOP WHITESPACE (NEVER covers ships!)
        k = ease_in_out(clamp((t - t_grave) / max(1.0, c["s04_end"] - t_grave), 0.0, 1.0))
        st = self.st["moynaq"]
        eff, tx, ty = st.compute_affine(scale=lerp(1.00, 1.32, k), focus_ll=GEO["MOYNAQ"], pan_x=lerp(-22, 22, k), pan_y=lerp(10, -10, k))
        stage = st.warp(eff, tx, ty)

        # Animated toxic salt-dust wind streaks across desert!
        a2 = ease_out(clamp((t - t_grave) / 0.45, 0.0, 1.0))
        dust_ov = stage.copy()
        for i in range(18):
            sx = int(((t * 175.0 + i * 113.0) % (STAGE_W + 260)) - 130)
            sy = 160 + (i * 27) % 340
            cv2.line(dust_ov, (sx, sy), (sx + 105, sy - 16), (235, 226, 205), 2, cv2.LINE_AA)
        cv2.addWeighted(dust_ov, 0.36 * a2, stage, 1.0 - 0.36 * a2, 0.0, stage)

        # 4 Prominent Stranded Steel Trawler Icons placed cleanly in LOWER-MID sand dunes (y = 335..435)
        ships = [(235, 365, 1.48, 10), (445, 415, 1.35, -9), (665, 355, 1.30, 8), (835, 405, 1.18, -11)]
        for idx, (sx, sy, sc, rot) in enumerate(ships):
            sa = ease_out(clamp((t - (t_grave + idx * 0.25)) / 0.45, 0.0, 1.0)) * a2
            draw_ship_pil(ov, sx, sy, sc, rot, (206, 56, 38), (255, 224, 130), sa)

        # ALL labels strictly in TOP whitespace (y: 38..178) — ZERO overlap on any red ship icon!
        a255 = int(255 * a2)
        draw_text_shadow(d, (42, 42), "乌兹别克斯坦 · 穆伊纳克干涸沙床", FONTS.get(26, "bold"), (255, 224, 130, a255))
        draw_text_shadow(d, (42, 78), "钢铁渔船永久弃置荒漠", FONTS.get(46, "bold"), (255, 255, 255, a255))
        draw_text_shadow(d, (42, 136), "狂风卷起农药与盐粒毒沙暴", FONTS.get(26, "bold"), (255, 96, 82, a255))

        if t >= c["t_grave_stamp"] - 0.2:
            sk = clamp((t - (c["t_grave_stamp"] - 0.2)) / 0.34, 0.0, 1.0)
            # Placed cleanly top-right whitespace (x=728, y=120) — ZERO occlusion of ships!
            draw_frameless_seal(ov, 728, 120, ["荒漠船坟场"], (255, 66, 56), 44, -4.5, lerp(1.48, 1.0, ease_out_back(sk)), clamp(sk * 1.4, 0.0, 1.0))

        return stage, ov

    # -------------------- ACT 4: 04 大坝逆转奇迹 (02:12.56 – 02:51.30, ZERO early spoilers!) --------------------
    def _render_act4(self, t: float):
        c = self.c
        lt = t - c["s04_end"]
        dur = c["act5_start"] - c["s04_end"]
        st = self.st["north_aral"]
        k = ease_in_out(clamp(lt / dur, 0.0, 1.0))
        # Shift North Aral slightly right so left edge whitespace hosts frameless sequential unlock metrics cleanly!
        eff, tx, ty = st.compute_affine(scale=lerp(1.00, 1.24, k), focus_ll=(60.55, 46.28), pan_x=lerp(96.0, 118.0, k), pan_y=lerp(8.0, -8.0, k))
        stage = st.warp(eff, tx, ty)

        # Syr Darya sapphire inflow arrow
        syr_px = [st.project(p, eff, tx, ty) for p in GEO["SYR_DARYA"][3:]]
        draw_glow_polyline(stage, syr_px, 1.0, (56, 189, 248), 5, True, t, 0.92)

        # Live North Aral Deep Sapphire Water Expansion ONLY starts once 2003->2008 revival is spoken (150.12s)!
        rev_k = ease_in_out(clamp((t - (c["t_rev_area"] - 0.8)) / 12.0, 0.0, 1.0))
        cur_north = lerp_ring(GEO["NORTH_2003"], GEO["NORTH_2008"], rev_k)
        cur_px = [st.project(p, eff, tx, ty) for p in cur_north]
        full_px = [st.project(p, eff, tx, ty) for p in GEO["NORTH_2008"]]
        # Subtle white target contour showing full 3,300 km2 shoreline
        cv2.polylines(stage, [np.round(np.array(full_px, dtype=np.float32)).astype(np.int32)], True, (186, 230, 253), 1, cv2.LINE_AA)
        render_spectral_water(stage, [cur_px], t, alpha=1.0)

        ov = Image.new("RGBA", (STAGE_W, STAGE_H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # 02:17.22: Build luminous cyan-white engineered Kok-Aral Dam across Berg Strait!
        if t >= c["t_dam"] - 0.15:
            dk = ease_out(clamp((t - (c["t_dam"] - 0.15)) / 0.85, 0.0, 1.0))
            p_a = st.project(GEO["KOK_A"], eff, tx, ty)
            p_b = st.project(GEO["KOK_B"], eff, tx, ty)
            p_m = st.project(GEO["KOK_MID"], eff, tx, ty)
            p_end = (lerp(p_a[0], p_b[0], dk), lerp(p_a[1], p_b[1], dk))
            draw_glow_polyline(stage, [p_a, p_end], 1.0, (56, 224, 255), 9, False, t, dk)
            cv2.line(stage, (int(p_a[0]), int(p_a[1])), (int(p_end[0]), int(p_end[1])), (255, 255, 255), 3, cv2.LINE_AA)
            draw_pulse_cv(stage, p_m[0], p_m[1], (56, 224, 255), t, 46.0, dk)
            draw_laser_pill(d, p_m[0], p_m[1], p_m[0] + 24, p_m[1] + 68, "2005 科卡拉尔大坝", "拦截锡尔河 · 抢救北咸海", (56, 224, 255), dk)

        # STRICTLY ZERO EARLY SPOILERS: Unlock each frameless readout on the EXACT spoken sentence!
        # 1) 02:30.12 — Area rebound
        if t >= c["t_rev_area"] - 0.1:
            u = ease_out(clamp((t - (c["t_rev_area"] - 0.1)) / 0.45, 0.0, 1.0))
            a = int(255 * u)
            cur_area = int(round(lerp(2550, 3300, ease_in_out(clamp((t - c["t_rev_area"]) / 3.8, 0.0, 1.0)))))
            draw_text_shadow(d, (38, 44), "面积回升（2,550 → 3,300）", FONTS.get(22, "bold"), (125, 211, 252, a))
            draw_text_shadow(d, (38, 74), f"{cur_area:,} km²", FONTS.get(52, "bold"), (255, 255, 255, a))

        # 2) 02:37.21 — Depth rebound
        if t >= c["t_rev_depth"] - 0.1:
            u = ease_out(clamp((t - (c["t_rev_depth"] - 0.1)) / 0.45, 0.0, 1.0))
            a = int(255 * u)
            cur_dep = int(round(lerp(30, 42, ease_in_out(clamp((t - c["t_rev_depth"]) / 2.2, 0.0, 1.0)))))
            draw_text_shadow(d, (38, 152), "最大水深", FONTS.get(22, "bold"), (125, 211, 252, a))
            draw_text_shadow(d, (38, 180), f"30 m → {cur_dep} m", FONTS.get(44, "bold"), (56, 224, 255, a))

        # 3) 02:40.67 — Salinity drop
        if t >= c["t_rev_sal"] - 0.1:
            u = ease_out(clamp((t - (c["t_rev_sal"] - 0.1)) / 0.45, 0.0, 1.0))
            a = int(255 * u)
            cur_sal = int(round(lerp(30, 8, ease_in_out(clamp((t - c["t_rev_sal"]) / 2.6, 0.0, 1.0)))))
            draw_text_shadow(d, (38, 254), "平均盐度骤降", FONTS.get(22, "bold"), (125, 211, 252, a))
            draw_text_shadow(d, (38, 282), f"30 → {cur_sal} g/L", FONTS.get(44, "bold"), (69, 196, 102, a))

        # 4) 02:44.92 — 24 Freshwater fish species return + fishing boats back on water!
        if t >= c["t_rev_fish"] - 0.1:
            u = ease_out(clamp((t - (c["t_rev_fish"] - 0.1)) / 0.45, 0.0, 1.0))
            a = int(255 * u)
            draw_text_shadow(d, (38, 356), "24 种淡水鱼回归", FONTS.get(38, "bold"), (245, 197, 66, a))
            draw_text_shadow(d, (38, 404), "久违的渔船重新扬帆起航", FONTS.get(24, "bold"), (255, 255, 255, a))
            # Swimming cyan fish & floating fishing boats inside revived North Aral sapphire water!
            for idx, ll in enumerate([(60.35, 46.46), (60.92, 46.40), (60.65, 46.28), (61.22, 46.32)]):
                px, py = st.project(ll, eff, tx, ty)
                draw_fish_pil(d, px + math.sin(t * 2.4 + idx) * 10, py, 1.25, (125, 240, 255), u)
            bx, by = st.project((60.75, 46.52), eff, tx, ty)
            draw_ship_pil(ov, bx, by, 1.05, math.sin(t * 2.0) * 3.0, (24, 152, 118), (255, 255, 255), u)

        return stage, ov

    # -------------------- ACT 5: 05 季终双界对照 + 连续丝滑拉远/俯冲 + 1.0s 渐隐落版 (02:51.30 – 03:29.97) --------------------
    def _render_act5(self, t: float):
        c = self.c
        t_zoom_out_0 = 188.00       # 03:08.00: start continuous exponential zoom-out from Aral Sea -> Eurasia Macro!
        t_zoom_out_1 = 190.20       # 03:10.20: arrive smoothly at Eurasia Macro (ZERO 1-frame jump!)
        t_next = c["t_next"]        # 190.44s: shoot amber-gold domino arc -> Kola Peninsula
        t_dive_0 = 194.50           # 03:14.50: start 1.8s smooth damped dive -> Kola SG-3 borehole!
        t_dive_1 = 196.30           # 03:16.30: arrive smoothly at SG-3 crosshair & start 0m->12,262m depth gauge!

        ov = Image.new("RGBA", (STAGE_W, STAGE_H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # ----- Continuous Unified Web Mercator Camera Trajectory (ZERO hard jumps anywhere in Act 5!) -----
        if t < t_zoom_out_0:
            # 02:51.30 .. 03:08.00: Gentle pull over Aral Sea North/South Dual-Fate Horizon
            k0 = ease_in_out(clamp((t - c["act5_start"]) / max(1.0, t_zoom_out_0 - c["act5_start"]), 0.0, 1.0))
            cam_z = lerp(6.82, 6.62, k0)
            cam_lon = lerp(59.95, 59.85, k0)
            cam_lat = lerp(45.18, 45.10, k0)
            stage = render_pyramid(self.st, ["eurasia", "basin", "watershed", "aral_full"], cam_lon, cam_lat, cam_z)
        elif t < t_zoom_out_1:
            # 03:08.00 .. 03:10.20: Continuous 2.2s Exponential Ease-In-Out Zoom-Out -> Eurasia Macro!
            u = ease_in_out(clamp((t - t_zoom_out_0) / (t_zoom_out_1 - t_zoom_out_0), 0.0, 1.0))
            cam_z = lerp(6.62, 3.24, u)
            cam_lon = lerp(59.85, 48.0, u)
            cam_lat = lerp(45.10, 56.0, u)
            stage = render_pyramid(self.st, ["eurasia", "basin", "watershed", "aral_full"], cam_lon, cam_lat, cam_z)
        elif t < t_dive_0:
            # 03:10.20 .. 03:14.50: Eurasia Macro glide while amber-gold domino arc flies Aral -> Kola!
            u = ease_in_out(clamp((t - t_zoom_out_1) / (t_dive_0 - t_zoom_out_1), 0.0, 1.0))
            cam_z = lerp(3.24, 3.48, u)
            cam_lon = lerp(48.0, 44.5, u)
            cam_lat = lerp(56.0, 59.5, u)
            stage = render_pyramid(self.st, ["eurasia", "kola_mid", "kola"], cam_lon, cam_lat, cam_z)
        elif t < t_dive_1:
            # 03:14.50 .. 03:16.30: Continuous 1.8s Damped Exponential Dive -> Kola SG-3 Borehole!
            u = ease_in_out(clamp((t - t_dive_0) / (t_dive_1 - t_dive_0), 0.0, 1.0))
            cam_z = lerp(3.48, 7.62, u)
            w_pos = (2.0 ** (cam_z - 3.48) - 1.0) / (2.0 ** (7.62 - 3.48) - 1.0)
            u_pos = lerp(u, w_pos, 0.45)
            cam_lon = lerp(44.5, GEO["KOLA"][0], u_pos)
            cam_lat = lerp(59.5, GEO["KOLA"][1], u_pos)
            stage = render_pyramid(self.st, ["eurasia", "kola_mid", "kola"], cam_lon, cam_lat, cam_z)
        else:
            # 03:16.30 .. 03:27.20: Gentle damped push-in around Kola SG-3 borehole crosshair!
            k2 = ease_in_out(clamp((t - t_dive_1) / max(1.0, c["t_clear"] - t_dive_1), 0.0, 1.0))
            cam_z = lerp(7.62, 8.06, k2)
            cam_lon = lerp(GEO["KOLA"][0], GEO["KOLA"][0] + 0.08, k2)
            cam_lat = lerp(GEO["KOLA"][1], GEO["KOLA"][1] - 0.04, k2)
            stage = render_pyramid(self.st, ["eurasia", "kola_mid", "kola"], cam_lon, cam_lat, cam_z)

        proj = lambda ll: project_cam(ll, cam_lon, cam_lat, cam_z)

        # ----- Part 5A Overlays: North Sapphire vs South Salt Desert (fade smoothly during 03:08.0–03:09.2 zoom-out!) -----
        aral_fade = 1.0 - ease_in_out(clamp((t - t_zoom_out_0) / 1.15, 0.0, 1.0))
        if aral_fade > 0.01:
            fa = ease_out(clamp((t - c["act5_start"]) / 0.45, 0.0, 1.0)) * aral_fade
            a255 = int(255 * fa)
            s1960 = [proj(p) for p in GEO["SHORE_1960"]]
            n2008 = [proj(p) for p in GEO["NORTH_2008"]]
            render_salt_bathtub_rings(stage, s1960, [n2008], alpha=0.95 * aral_fade)
            render_spectral_water(stage, [n2008], t, alpha=aral_fade)

            p_dam = proj(GEO["KOK_MID"])
            y_div = int(round(p_dam[1]))
            if 20 < y_div < STAGE_H - 20:
                for x in range(36, SAFE_X1, 22):
                    d.line([(x, y_div), (min(x + 12, SAFE_X1), y_div)], fill=(245, 197, 66, int(230 * fa)), width=3)

            draw_text_shadow(d, (42, 44), "北侧 · 碧波重现的北咸海", FONTS.get(32, "bold"), (125, 240, 255, a255))
            draw_text_shadow(d, (42, 84), "科卡拉尔大坝锁水 · 24 种鱼回归", FONTS.get(22, "bold"), (255, 255, 255, a255))
            draw_text_shadow(d, (SAFE_X1, 44), "南侧 · 风沙肆虐的荒漠船坟场", FONTS.get(32, "bold"), (255, 92, 76, a255), anchor="ra")
            draw_text_shadow(d, (SAFE_X1, 84), "阿拉尔库姆盐漠持续扩张", FONTS.get(22, "bold"), (255, 224, 130, a255), anchor="ra")

            nbx, nby = proj((60.65, 46.42))
            draw_ship_pil(ov, nbx, nby, 0.85, 0, (24, 152, 118), (255, 255, 255), fa)
            sbx, sby = proj((59.65, 44.35))
            draw_ship_pil(ov, sbx, sby, 0.95, 11, (206, 56, 38), (255, 224, 130), fa)

            # Fix #3: Concise non-duplicating ribbon label above bottom interactive hard subtitle!
            if t >= c["t_inter"] - 0.15:
                ia = ease_out(clamp((t - (c["t_inter"] - 0.15)) / 0.42, 0.0, 1.0)) * aral_fade
                ry0, ry1 = 448, 500
                d.rectangle((0, ry0, STAGE_W, ry1), fill=(8, 12, 22, int(172 * ia)))
                d.line([(120, ry0), (STAGE_W - 120, ry0)], fill=(245, 197, 66, int(235 * ia)), width=2)
                d.line([(200, ry1), (STAGE_W - 200, ry1)], fill=(245, 197, 66, int(120 * ia)), width=1)
                draw_text_shadow(d, (STAGE_W // 2, (ry0 + ry1) // 2), "季终抉择 // 1960 年代棉花引水工程", FONTS.get(28, "bold"), (255, 232, 150, int(255 * ia)), anchor="mm", offset=2)

        # ----- Part 5B Overlays: Ballistic Arc -> Season 02 Kola Superdeep Borehole! -----
        if t >= t_next - 0.05:
            a2 = ease_out(clamp((t - (t_next - 0.05)) / 0.35, 0.0, 1.0))
            arc_p = ease_out(clamp((t - t_next) / 2.6, 0.0, 1.0))
            # Arc fades cleanly out as camera dives into Kola Peninsula (03:14.5 .. 03:15.6)
            arc_fade = 1.0 - ease_in_out(clamp((t - t_dive_0) / 1.1, 0.0, 1.0))
            if arc_fade > 0.01:
                arc_pts = []
                steps = 44
                for i in range(steps + 1):
                    u = i / float(steps)
                    px, py = proj(slerp_geo(GEO["ARAL"], GEO["KOLA"], u))
                    arc_pts.append((px, py - math.sin(math.pi * u) * 64.0))
                head = draw_glow_polyline(stage, arc_pts, arc_p, (255, 184, 0), 5, False, t, a2 * arc_fade)
                if head is not None and arc_p < 0.99:
                    cv2.circle(stage, (int(head[0]), int(head[1])), 8, (255, 255, 255), -1, cv2.LINE_AA)

            p_k = proj(GEO["KOLA"])
            if arc_p > 0.55 or t >= t_dive_0:
                ka = ease_out(clamp((arc_p - 0.55) / 0.45, 0.0, 1.0)) * a2 if t < t_dive_0 else a2
                draw_pulse_cv(stage, p_k[0], p_k[1], (245, 197, 66), t, 56.0, ka)
                dive_in = ease_out(clamp((t - (t_dive_1 - 0.4)) / 0.55, 0.0, 1.0))
                if dive_in > 0.02:
                    cx, cy = int(round(p_k[0])), int(round(p_k[1]))
                    d.ellipse((cx - 38, cy - 38, cx + 38, cy + 38), outline=(245, 197, 66, int(210 * dive_in)), width=2)
                    d.line([(cx - 56, cy), (cx - 18, cy)], fill=(245, 197, 66, int(220 * dive_in)), width=2)
                    d.line([(cx + 18, cy), (cx + 56, cy)], fill=(245, 197, 66, int(220 * dive_in)), width=2)
                    d.line([(cx, cy - 56), (cx, cy - 18)], fill=(245, 197, 66, int(220 * dive_in)), width=2)
                    d.line([(cx, cy + 18), (cx, cy + 56)], fill=(245, 197, 66, int(220 * dive_in)), width=2)

                # Frameless Season 02 Header — smoothly glides up & shrinks during the 1.8s dive so it NEVER blocks crosshair!
                if t >= c["t_kola_title"] - 0.35:
                    ta = ease_out(clamp((t - (c["t_kola_title"] - 0.35)) / 0.40, 0.0, 1.0))
                    shrink_k = ease_in_out(clamp((t - t_dive_0) / (t_dive_1 - t_dive_0), 0.0, 1.0))
                    y_top = lerp(68.0, 28.0, shrink_k)
                    sz_kicker = int(round(lerp(24, 18, shrink_k)))
                    sz_title = int(round(lerp(38, 28, shrink_k)))
                    a255 = int(255 * ta)
                    draw_text_shadow(d, (STAGE_W // 2, y_top), "SEASON 02 // 第二季开篇 · 69.40°N, 30.61°E", FONTS.get(sz_kicker, "bold"), (245, 197, 66, a255), anchor="ma")
                    draw_text_shadow(d, (STAGE_W // 2, y_top + sz_kicker + 10), "俄罗斯科拉半岛 · 12,262 米世界最深钻井", FONTS.get(sz_title, "bold"), (255, 255, 255, a255), anchor="ma")

                # Right-edge Frameless Vertical SG-3 Depth & 180°C Heat Gauge (starts once dive finishes at 03:16.30!)
                if t >= t_dive_1 - 0.05:
                    da = ease_out(clamp((t - (t_dive_1 - 0.05)) / 0.45, 0.0, 1.0))
                    dp = ease_in_out(clamp((t - t_dive_1) / 4.2, 0.0, 1.0))
                    cur_d = int(round(lerp(11402, 12262, dp))) if dp > 0.25 else int(round(lerp(0, 11402, dp / 0.25)))
                    a255 = int(255 * da)

                    rx, ry0, ry1 = 876, 128, 434
                    d.line([(rx, ry0), (rx, ry1)], fill=(255, 255, 255, int(90 * da)), width=4)
                    drill_y = int(round(lerp(ry0, ry1, cur_d / 12262.0)))
                    d.line([(rx, ry0), (rx, drill_y)], fill=(255, 72, 60, a255), width=6)
                    d.ellipse((rx - 8, drill_y - 8, rx + 8, drill_y + 8), fill=(245, 197, 66, a255), outline=(255, 255, 255, a255), width=2)

                    draw_text_shadow(d, (rx - 20, ry0 + 18), "SG-3 垂深标尺", FONTS.get(22, "bold"), (255, 224, 130, a255), anchor="rm")
                    draw_text_shadow(d, (rx - 20, ry0 + 68), f"{cur_d:,} m", FONTS.get(48, "bold"), (255, 255, 255, a255), anchor="rm")
                    if t >= c["t_kola_180"] - 0.3:
                        ha = ease_out(clamp((t - (c["t_kola_180"] - 0.3)) / 0.40, 0.0, 1.0))
                        draw_text_shadow(d, (rx - 20, ry0 + 126), "180℃ 超预期高温", FONTS.get(28, "bold"), (255, 72, 60, int(255 * ha)), anchor="rm")
                        draw_text_shadow(d, (rx - 20, ry0 + 162), "岩石如塑料流动 · 永久封井", FONTS.get(22, "bold"), (255, 224, 130, int(255 * ha)), anchor="rm")

        return stage, ov


# ==================== SRT VERIFICATION + FINAL AUDIO/VIDEO ASSEMBLY ====================

def fmt_srt(ms: int) -> str:
    ms = max(0, int(round(ms)))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def build_verified_srt(timeline: dict, clear_sec: float) -> Path:
    out_srt = BUILD_DIR / "ep12_release_verified.srt"
    clear_ms = int(round((clear_sec - 0.05) * 1000.0))
    lines, idx = [], 1
    for sc in timeline["scenes"]:
        for cue in sc["sub_cues"]:
            t0 = int(cue["global_start_ms"])
            t1 = min(int(cue["global_end_ms"]), clear_ms) if sc["id"] == "S06" else int(cue["global_end_ms"])
            if t1 <= t0 + 80:
                continue
            lines += [str(idx), f"{fmt_srt(t0)} --> {fmt_srt(t1)}", cue["text"], ""]
            idx += 1
    content = "\n".join(lines)
    try:
        import zhconv
        if zhconv.convert(content, "zh-cn") != content:
            raise AssertionError("Detected Traditional Chinese via zhconv!")
    except ImportError:
        pass
    found_trad = [ch for ch in TRADITIONAL_ONLY_CHARS if ch in content]
    if found_trad:
        raise AssertionError(f"Traditional Chinese char(s) in SRT: {found_trad}")
    for req in REQUIRED_SUB_TERMS:
        if req not in content:
            raise AssertionError(f"Missing required subtitle term: {req!r}")
    for bad in FORBIDDEN_SUB_TERMS:
        if bad in content:
            raise AssertionError(f"Forbidden subtitle term found: {bad!r}")
    out_srt.write_text(content, encoding="utf-8")
    print(f"[SUB OK] Verified {idx - 1} pure Simplified cues -> {out_srt.name} (0 Traditional / 0 forbidden)", flush=True)
    return out_srt


def build_locked_audio_with_sfx(timeline: dict, cues: dict) -> Path:
    total_sec = cues["total"]
    divert_ms = int(round(cues["t_divert"] * 1000))
    cut_ms = int(round(cues["t_cut"] * 1000))
    dam_ms = int(round(cues["t_dam"] * 1000))

    out_m4a = BUILD_DIR / "ep12_release_audio.m4a"
    a_filt = (
        f"aevalsrc='0.24*sin(2*PI*(86-28*t)*t)*exp(-9.0*t)':s=44100:d=0.40,"
        f"aformat=channel_layouts=stereo,volume=-16dB,adelay={divert_ms}|{divert_ms},apad=whole_dur={total_sec:.4f}[sfx_dv];"
        f"aevalsrc='0.30*sin(2*PI*(62-22*t)*t)*exp(-5.4*t)':s=44100:d=0.58,"
        f"aformat=channel_layouts=stereo,volume=-15dB,adelay={cut_ms}|{cut_ms},apad=whole_dur={total_sec:.4f}[sfx_ct];"
        f"aevalsrc='0.28*sin(2*PI*(78-24*t)*t)*exp(-6.0*t)':s=44100:d=0.55,"
        f"aformat=channel_layouts=stereo,volume=-15dB,adelay={dam_ms}|{dam_ms},apad=whole_dur={total_sec:.4f}[sfx_dm];"
        f"[0:a][sfx_dv][sfx_ct][sfx_dm]amix=inputs=4:duration=first:normalize=0,"
        f"alimiter=limit=0.84:level=disabled,loudnorm=I=-14:TP=-1.0:LRA=7[aout]"
    )
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", "-i", str(MASTER_MP3),
            "-filter_complex", a_filt,
            "-map", "[aout]", "-t", f"{total_sec:.4f}",
            "-ar", "44100", "-ac", "2", "-c:a", "aac", "-b:a", "192k",
            str(out_m4a),
        ],
        check=True,
    )
    return out_m4a


def build_qa_9frames(video_path: Path):
    fracs = [0.07, 0.21, 0.275, 0.42, 0.60, 0.78, 0.85, 0.96, 0.994]
    dur = 209.97
    frames = []
    for i, f in enumerate(fracs):
        fp = BUILD_DIR / f"qa9_{i}.png"
        subprocess.run(
            [FFMPEG, "-y", "-v", "error", "-ss", f"{dur * f:.2f}", "-i", str(video_path),
             "-vframes", "1", "-vf", "scale=360:640", str(fp)],
            check=True,
        )
        frames.append(fp)
    inp = [x for fp in frames for x in ("-i", str(fp))]
    filt = (
        "[0:v][1:v][2:v]hstack=inputs=3[r1];"
        "[3:v][4:v][5:v]hstack=inputs=3[r2];"
        "[6:v][7:v][8:v]hstack=inputs=3[r3];"
        "[r1][r2][r3]vstack=inputs=3"
    )
    subprocess.run([FFMPEG, "-y", "-v", "error", *inp, "-filter_complex", filt, str(QA_PNG)], check=True)
    print(f"[QA] 9-frame contact sheet -> {QA_PNG}", flush=True)


def _render_chunk_worker(args: tuple[int, int, int, dict]) -> str:
    chunk_idx, f_start, f_end, cues = args
    meta = json.loads((SAT_DIR / "stages_meta.json").read_text(encoding="utf-8"))
    stages = {k: SatStage(k, v) for k, v in meta.items()}
    renderer = SpectralRenderer(stages, cues)
    out_chunk = BUILD_DIR / f"chunk_{chunk_idx:02d}.mp4"
    cmd = [
        FFMPEG, "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W_FULL}x{BAND_H}", "-pix_fmt", "rgb24", "-r", str(FPS), "-i", "-",
        "-vf", f"pad={W_FULL}:{H_FULL}:0:{BAND_TOP}:color=0x05070B,format=yuv420p",
        "-c:v", "libx264", "-preset", "fast", "-crf", "16",
        "-pix_fmt", "yuv420p",
        str(out_chunk),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    n_tot = f_end - f_start
    for idx, fi in enumerate(range(f_start, f_end)):
        band_rgb = renderer.render_band(fi / float(FPS))
        proc.stdin.write(band_rgb.tobytes())
        if (idx + 1) % 600 == 0 or idx + 1 == n_tot:
            el = time.time() - t0
            print(f"  [W{chunk_idx}] {idx + 1}/{n_tot} ({(idx + 1) / n_tot * 100:.0f}%) | {(idx + 1) / max(0.01, el):.1f} fps", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"Chunk {chunk_idx} ffmpeg encode failed!")
    return str(out_chunk)


def fmt_ass_time(ms: int) -> str:
    ms = max(0, int(round(ms)))
    h, rem = divmod(ms, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    cs = ms // 10
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def build_window_ass(timeline: dict, win_start_ms: int, win_end_ms: int, fade_out_last_ms: int = 0, name: str = "win.ass") -> Path:
    """Build exact time-shifted ASS subtitles for a spliced window (supports smooth 1.0s fade-out on final cue!)."""
    out_ass = BUILD_DIR / name
    mv = int(round(1920 - SUB_BOTTOM_PX))
    header = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: Default,Microsoft YaHei,{SUB_SIZE_PX},&H00FFFFFF,&H000000FF,&H00000000,&H64000000,"
        f"-1,0,0,0,100,100,0,0,1,{SUB_OUTLINE_PX},0.6,2,{SUB_MARGIN_LR_PX},{SUB_MARGIN_LR_PX},{mv},1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    ev_lines = []
    all_cues = [cue for sc in timeline["scenes"] for cue in sc["sub_cues"]]
    for idx, cue in enumerate(all_cues):
        g0, g1 = int(cue["global_start_ms"]), int(cue["global_end_ms"])
        if g1 <= win_start_ms or g0 >= win_end_ms:
            continue
        t0 = max(0, g0 - win_start_ms)
        t1 = min(win_end_ms - win_start_ms, g1 - win_start_ms)
        if idx == len(all_cues) - 1 and fade_out_last_ms > 0:
            # Smoothly fade out final subtitle over 03:26.20 -> 03:27.20 in sync with screen dissolve!
            t1 = min(t1, 207200 - win_start_ms)
            txt = f"{{\\fad(0,{fade_out_last_ms})}}{cue['text']}"
        else:
            txt = cue["text"]
        if t1 <= t0 + 60:
            continue
        ev_lines.append(f"Dialogue: 0,{fmt_ass_time(t0)},{fmt_ass_time(t1)},Default,,0,0,0,,{txt}")
    out_ass.write_text(header + "\n".join(ev_lines) + "\n", encoding="utf-8")
    return out_ass


def main():
    ap = argparse.ArgumentParser(description="EP.12 Spectral Hydrology Frameless cv2.warpAffine Renderer")
    ap.add_argument("--approved", action="store_true", help="Confirm locked Phase A audio approved")
    ap.add_argument("--probe", action="store_true", help="Render 12 keyframe probes only (~3s)")
    ap.add_argument("--probe-transitions", action="store_true", help="Render 9 transition probes for v3 polish verification")
    ap.add_argument("--splice-from", type=str, default="", help="Fast surgical splice: re-render ONLY Act 2 + Act 5 and splice with untouched Act 1 & Act 3-4 from this MP4")
    ap.add_argument("--workers", type=int, default=6, help="Parallel worker processes for 60fps render")
    ap.add_argument("--theme", choices=["navy", "archival", "editorial"], default=os.environ.get("JW_THEME", "navy"), help="Visual theme token (navy|archival|editorial)")
    args = ap.parse_args()
    os.environ["JW_THEME"] = args.theme
    if not args.approved:
        print("[BLOCKED] Pass --approved to render using locked ep12_master.mp3.", file=sys.stderr)
        sys.exit(2)

    timeline = json.loads(TIMELINE_JSON.read_text(encoding="utf-8"))
    cues = extract_cues(timeline)
    srt_path = build_verified_srt(timeline, cues["t_clear"])

    md5 = hashlib.md5(MASTER_MP3.read_bytes()).hexdigest()
    print(f"[LOCKED AUDIO] ep12_master.mp3 MD5={md5} | total={cues['total']:.2f}s | Act5={cues['act5_start']:.2f}s | Fade={cues['t_fade_start']:.2f}->{cues['t_clear']:.2f}s", flush=True)

    if args.probe_transitions:
        meta = json.loads((SAT_DIR / "stages_meta.json").read_text(encoding="utf-8"))
        stages = {k: SatStage(k, v) for k, v in meta.items()}
        renderer = SpectralRenderer(stages, cues)
        probe_dir = BUILD_DIR / "probes_v3"
        probe_dir.mkdir(exist_ok=True)
        probe_ts = [
            ("01_00m24s_zoom_mid", 24.0),
            ("02_00m26s8_title_fade", 26.85),
            ("03_00m28s5_watershed", 28.5),
            ("04_03m06s_ribbon", 186.0),
            ("05_03m09s1_zoom_out", 189.1),
            ("06_03m15s4_kola_dive", 195.4),
            ("07_03m16s8_kola_lock", 196.8),
            ("08_03m26s7_crossfade", 206.7),
            ("09_03m28s0_brand", 208.0),
        ]
        imgs = []
        t0 = time.time()
        for name, ts in probe_ts:
            rgb = renderer.render_frame(ts)
            im = Image.fromarray(rgb)
            im.save(probe_dir / f"{name}.png")
            imgs.append(im.resize((360, 640)))
        sheet = Image.new("RGB", (360 * 3, 640 * 3), (5, 7, 11))
        for idx, im in enumerate(imgs):
            sheet.paste(im, ((idx % 3) * 360, (idx // 3) * 640))
        sheet.save(probe_dir / "probe_v3_9grid.png")
        print(f"[PROBE V3 OK] Exported 9 transition probes in {time.time() - t0:.1f}s -> {probe_dir / 'probe_v3_9grid.png'}", flush=True)
        return

    if args.probe:
        meta = json.loads((SAT_DIR / "stages_meta.json").read_text(encoding="utf-8"))
        stages = {k: SatStage(k, v) for k, v in meta.items()}
        renderer = SpectralRenderer(stages, cues)
        probe_dir = BUILD_DIR / "probes"
        probe_dir.mkdir(exist_ok=True)
        probe_ts = [
            ("01_act1_split", 14.5),
            ("02_act2_rivers", 39.5),
            ("03_act2_cut", 58.2),
            ("04_act3a_2014", 88.0),
            ("05_act3a_salinity", 99.0),
            ("06_act3b_moynaq", 113.0),
            ("07_act3b_graveyard", 130.5),
            ("08_act4_early_clean", 135.0),
            ("09_act4_revival", 168.0),
            ("10_act5_dual", 186.5),
            ("11_act5_kola_dive", 203.0),
            ("12_act5_brand", 208.5),
        ]
        imgs = []
        t0 = time.time()
        for name, ts in probe_ts:
            rgb = renderer.render_frame(ts)
            im = Image.fromarray(rgb)
            im.save(probe_dir / f"{name}.png")
            imgs.append(im.resize((360, 640)))
        sheet = Image.new("RGB", (360 * 4, 640 * 3), (5, 7, 11))
        for idx, im in enumerate(imgs):
            sheet.paste(im, ((idx % 4) * 360, (idx // 4) * 640))
        sheet.save(probe_dir / "probe_12grid.png")
        print(f"[PROBE OK] Exported 12 keyframes + grid in {time.time() - t0:.1f}s -> {probe_dir / 'probe_12grid.png'}", flush=True)
        return

    final_audio = build_locked_audio_with_sfx(timeline, cues)
    total_frames = int(round(cues["total"] * FPS))
    n_workers = max(1, min(8, args.workers))

    if args.splice_from:
        src_mp4 = Path(args.splice_from)
        if not src_mp4.is_absolute():
            src_mp4 = ROOT / src_mp4
        if not src_mp4.exists():
            raise FileNotFoundError(f"Base video for splice not found: {src_mp4}")

        f_a1_end = int(round(cues["s01_end"] * FPS))      # 22.05s
        f_a2_end = int(round(cues["s02_end"] * FPS))      # 59.66s
        f_a4_end = int(round(cues["act5_start"] * FPS))   # 171.30s

        # Split Act 2 (3 chunks) + Act 5 (3 chunks) across 6 parallel workers!
        jobs = []
        cid = 0
        for f0, f1 in ((f_a1_end, f_a2_end), (f_a4_end, total_frames)):
            sub_n = 3
            st_len = (f1 - f0 + sub_n - 1) // sub_n
            for k in range(sub_n):
                s = f0 + k * st_len
                e = min(f1, s + st_len)
                if s < e:
                    jobs.append((cid, s, e, cues))
                    cid += 1

        t_start = time.time()
        print(f"[SURGICAL SPLICE] Rendering Act 2 ({f_a2_end - f_a1_end}f) + Act 5 ({total_frames - f_a4_end}f) across {len(jobs)} workers...", flush=True)
        with concurrent.futures.ProcessPoolExecutor(max_workers=len(jobs)) as ex:
            chunk_paths = list(ex.map(_render_chunk_worker, jobs))

        a2_list = BUILD_DIR / "a2_chunks.txt"
        a5_list = BUILD_DIR / "a5_chunks.txt"
        a2_list.write_text("\n".join(f"file '{Path(p).as_posix()}'" for p in chunk_paths[:3]), encoding="utf-8")
        a5_list.write_text("\n".join(f"file '{Path(p).as_posix()}'" for p in chunk_paths[3:]), encoding="utf-8")

        # Burn exact time-shifted ASS subtitles onto newly rendered Act 2 & Act 5 (Act 5 final cue gets 1000ms smooth fade-out!)
        a2_ass = build_window_ass(timeline, int(round(f_a1_end * 1000 / FPS)), int(round(f_a2_end * 1000 / FPS)), 0, "a2.ass")
        a5_ass = build_window_ass(timeline, int(round(f_a4_end * 1000 / FPS)), int(round(total_frames * 1000 / FPS)), 1000, "a5.ass")
        a2_sub_mp4 = BUILD_DIR / "act2_subbed.mp4"
        a5_sub_mp4 = BUILD_DIR / "act5_subbed.mp4"

        for lst, ass_p, out_p in ((a2_list, a2_ass, a2_sub_mp4), (a5_list, a5_ass, a5_sub_mp4)):
            ass_esc = str(ass_p).replace("\\", "/").replace(":", "\\:")
            subprocess.run(
                [
                    FFMPEG, "-y", "-v", "error",
                    "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-vf", f"ass='{ass_esc}',format=yuv420p",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                    "-pix_fmt", "yuv420p", "-an",
                    str(out_p),
                ],
                check=True,
            )

        # Seamless frame-exact 4-part concat: [Act1 from release] + [Act2 new] + [Act3-4 from release] + [Act5 new] + locked audio!
        print("[SPLICE MUX] Stitching Act 1 + Act 2 (v3) + Act 3-4 + Act 5 (v3) with locked -14 LUFS audio...", flush=True)
        fc = (
            f"[0:v]trim=start_frame=0:end_frame={f_a1_end},setpts=PTS-STARTPTS,fps={FPS},settb=1/60000,format=yuv420p[v0];"
            f"[1:v]setpts=PTS-STARTPTS,fps={FPS},settb=1/60000,format=yuv420p[v1];"
            f"[0:v]trim=start_frame={f_a2_end}:end_frame={f_a4_end},setpts=PTS-STARTPTS,fps={FPS},settb=1/60000,format=yuv420p[v2];"
            f"[2:v]setpts=PTS-STARTPTS,fps={FPS},settb=1/60000,format=yuv420p[v3];"
            f"[v0][v1][v2][v3]concat=n=4:v=1:a=0[vout]"
        )
        subprocess.run(
            [
                FFMPEG, "-y", "-v", "error",
                "-i", str(src_mp4),
                "-i", str(a2_sub_mp4),
                "-i", str(a5_sub_mp4),
                "-i", str(final_audio),
                "-filter_complex", fc,
                "-map", "[vout]", "-map", "3:a:0",
                "-t", f"{cues['total']:.4f}",
                "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                "-maxrate", "10M", "-bufsize", "20M", "-pix_fmt", "yuv420p",
                "-c:a", "copy", "-movflags", "+faststart",
                str(FINAL_VIDEO),
            ],
            check=True,
        )
        print(f"[SUCCESS] EP.12 Release v3 MP4: {FINAL_VIDEO} (total {time.time() - t_start:.1f}s)", flush=True)
        build_qa_9frames(FINAL_VIDEO)
        return

    step = (total_frames + n_workers - 1) // n_workers
    jobs = [(wi, wi * step, min(total_frames, (wi + 1) * step), cues) for wi in range(n_workers) if wi * step < total_frames]

    t_start = time.time()
    print(f"[PARALLEL] Launching {len(jobs)} workers for {total_frames} frames @ {FPS}fps...", flush=True)
    with concurrent.futures.ProcessPoolExecutor(max_workers=len(jobs)) as ex:
        chunk_paths = list(ex.map(_render_chunk_worker, jobs))

    concat_txt = BUILD_DIR / "chunks_concat.txt"
    concat_txt.write_text("\n".join(f"file '{Path(p).as_posix()}'" for p in chunk_paths), encoding="utf-8")

    k = 288.0 / 1920.0
    fs = round(SUB_SIZE_PX * k, 2)
    mv = int(round((1920 - SUB_BOTTOM_PX) * k))
    ml = int(round(SUB_MARGIN_LR_PX * k))
    outline = round(SUB_OUTLINE_PX * k, 2)
    srt_esc = str(srt_path).replace("\\", "/").replace(":", "\\:")
    style = (
        "FontName=Microsoft YaHei,Bold=1,"
        f"FontSize={fs},PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BackColour=&H64000000,"
        f"BorderStyle=1,Outline={outline},Shadow=0.6,Alignment=2,"
        f"MarginV={mv},MarginL={ml},MarginR={ml}"
    )

    print("[MUX] Burning pure Simplified subtitles & muxing locked -14 LUFS audio...", flush=True)
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-i", str(final_audio),
            "-vf", f"subtitles='{srt_esc}':force_style='{style}',format=yuv420p",
            "-map", "0:v:0", "-map", "1:a:0",
            "-t", f"{cues['total'] - 0.25:.4f}",
            "-c:v", "libx264", "-preset", "medium", "-crf", "21",
            "-maxrate", "6500k", "-bufsize", "13000k", "-pix_fmt", "yuv420p",
            "-fps_mode", "cfr", "-r", str(FPS),
            "-c:a", "copy", "-movflags", "+faststart",
            str(FINAL_VIDEO),
        ],
        check=True,
    )
    print(f"[SUCCESS] EP.12 Release MP4: {FINAL_VIDEO} (total {time.time() - t_start:.1f}s)", flush=True)
    build_qa_9frames(FINAL_VIDEO)


if __name__ == "__main__":
    main()
