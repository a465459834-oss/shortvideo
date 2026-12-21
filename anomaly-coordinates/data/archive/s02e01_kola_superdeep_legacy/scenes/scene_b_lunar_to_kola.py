#!/usr/bin/env python3
"""
镜头 B（S02: 00:22.97 – 00:56.44）：月球轨道拉回地球 → 飞线锁定北极圈科拉半岛
- 00:00–04.5s（镜内）：深空月球弧光拉远 → 琥珀金飞线砸中北极圈科拉半岛 69°23'47"N, 30°36'36"E
- 三级亚像素浮点平滑推近（arctic_macro -> kola_mid -> kola_sg3），推近前飞线自动清零
- 标注 1970.05.24 | SG-3 钻孔开钻 + 7,000m -> 15,000m 钻机升级标尺
"""
import math
from typing import Dict

import cv2
import numpy as np
from PIL import Image, ImageDraw

from infographic_hud_py import (
    LayoutSolver,
    SAFE_ZONES,
    TOKENS,
    clamp01,
    draw_infographic_callout,
    draw_orthogonal_leader,
    draw_tabular_text,
    ease_power2_in_out,
    ease_power3_in_out,
    ease_power3_out,
)

STAGE_W, STAGE_H = 1080, 608


def lonlat_to_stage_px(lon: float, lat: float, meta: dict) -> tuple[float, float]:
    zf = float(meta["zoom"])
    n = 256.0 * (2.0 ** zf)
    def proj(lo, la):
        x = (lo + 180.0) / 360.0 * n
        lr = math.radians(max(-85.0511, min(85.0511, la)))
        y = (1.0 - math.log(math.tan(lr) + 1.0 / math.cos(lr)) / math.pi) / 2.0 * n
        return x, y
    cx, cy = proj(meta["center"][0], meta["center"][1])
    px, py = proj(lon, lat)
    sx = meta["width"] * 0.5 + (px - cx)
    sy = meta["height"] * 0.5 + (py - cy)
    return sx, sy


def warp_basemap(bgr: np.ndarray, cx_src: float, cy_src: float, zoom_mul: float) -> np.ndarray:
    """亚像素浮点仿射变换（杜绝整数像素抽帧微颤）"""
    h, w = bgr.shape[:2]
    base_scale = STAGE_W / float(w)
    sc = base_scale * zoom_mul
    tx = STAGE_W * 0.5 - cx_src * sc
    ty = STAGE_H * 0.5 - cy_src * sc
    M = np.array([[sc, 0.0, tx], [0.0, sc, ty]], dtype=np.float32)
    return cv2.warpAffine(bgr, M, (STAGE_W, STAGE_H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def apply_vignette(bgr: np.ndarray, strength: float = 0.28) -> np.ndarray:
    yy, xx = np.mgrid[0:STAGE_H, 0:STAGE_W]
    nx = (xx - STAGE_W * 0.5) / (STAGE_W * 0.5)
    ny = (yy - STAGE_H * 0.5) / (STAGE_H * 0.5)
    mask = 1.0 - strength * np.clip(nx * nx + ny * ny, 0.0, 1.35)
    out = (bgr.astype(np.float32) * mask[:, :, None]).clip(0, 255).astype(np.uint8)
    return out


def render_scene_b(t_local: float, dur: float, basemaps: Dict, metas: Dict, fonts: Dict) -> Image.Image:
    kola_lon, kola_lat = 30.6100, 69.3964

    # 三级平滑推近时间段（含 0.8s 交叉溶解消除贴图硬跳）
    # Stage 1: arctic_macro (0..10s, zoom 1.0 -> 1.48)
    # Stage 2: kola_mid     (9.2..21s, zoom 1.0 -> 1.42)
    # Stage 3: kola_sg3     (20.2..end, zoom 1.0 -> 1.24)
    if t_local < 9.2:
        p = ease_power3_in_out(t_local / 10.0)
        sx, sy = lonlat_to_stage_px(kola_lon, kola_lat, metas["arctic_macro"])
        cx = metas["arctic_macro"]["width"] * 0.5 * (1 - p) + sx * p
        cy = metas["arctic_macro"]["height"] * 0.5 * (1 - p) + sy * p
        z = 1.0 + 0.48 * p
        bgr = warp_basemap(basemaps["arctic_macro"], cx, cy, z)
        pin_x = STAGE_W * 0.5 + (sx - cx) * (STAGE_W / metas["arctic_macro"]["width"] * z)
        pin_y = STAGE_H * 0.5 + (sy - cy) * (STAGE_W / metas["arctic_macro"]["width"] * z)
    elif t_local < 10.2:
        blend = ease_power2_in_out((t_local - 9.2) / 1.0)
        sx1, sy1 = lonlat_to_stage_px(kola_lon, kola_lat, metas["arctic_macro"])
        b1 = warp_basemap(basemaps["arctic_macro"], sx1, sy1, 1.48 + 0.14 * blend)
        sx2, sy2 = lonlat_to_stage_px(kola_lon, kola_lat, metas["kola_mid"])
        b2 = warp_basemap(basemaps["kola_mid"], sx2, sy2, 0.96 + 0.06 * blend)
        bgr = cv2.addWeighted(b1, 1.0 - blend, b2, blend, 0.0)
        pin_x, pin_y = STAGE_W * 0.5, STAGE_H * 0.5
    elif t_local < 20.2:
        p = ease_power3_in_out((t_local - 10.2) / 10.0)
        sx, sy = lonlat_to_stage_px(kola_lon, kola_lat, metas["kola_mid"])
        bgr = warp_basemap(basemaps["kola_mid"], sx, sy, 1.02 + 0.38 * p)
        pin_x, pin_y = STAGE_W * 0.5, STAGE_H * 0.5
    elif t_local < 21.2:
        blend = ease_power2_in_out((t_local - 20.2) / 1.0)
        sx1, sy1 = lonlat_to_stage_px(kola_lon, kola_lat, metas["kola_mid"])
        b1 = warp_basemap(basemaps["kola_mid"], sx1, sy1, 1.40 + 0.12 * blend)
        sx2, sy2 = lonlat_to_stage_px(kola_lon, kola_lat, metas["kola_sg3"])
        b2 = warp_basemap(basemaps["kola_sg3"], sx2, sy2, 0.98 + 0.04 * blend)
        bgr = cv2.addWeighted(b1, 1.0 - blend, b2, blend, 0.0)
        pin_x, pin_y = STAGE_W * 0.5, STAGE_H * 0.5
    else:
        p = ease_power3_in_out((t_local - 21.2) / max(1.0, dur - 21.2))
        sx, sy = lonlat_to_stage_px(kola_lon, kola_lat, metas["kola_sg3"])
        bgr = warp_basemap(basemaps["kola_sg3"], sx, sy, 1.02 + 0.22 * p)
        pin_x, pin_y = STAGE_W * 0.5, STAGE_H * 0.5

    bgr = apply_vignette(bgr, 0.30)
    canvas = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)).convert("RGBA")
    d = ImageDraw.Draw(canvas)

    # 1. 月球轨道残影 + 太空飞线锁定科拉半岛（仅在 0..5.2s 显示，推镜前彻底淡出清零！）
    if t_local < 5.6:
        fade_out = 1.0 - clamp01((t_local - 4.8) / 0.8)
        # 左上角深空月球弧光
        moon_alpha = int(190 * fade_out)
        if moon_alpha > 4:
            ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            od.ellipse((-90, -110, 170, 150), fill=(203, 213, 225, int(42 * fade_out)), outline=(248, 250, 252, moon_alpha), width=2)
            od.text((38, 42), "LUNAR ORBIT // 1969", font=fonts["mono_xs"], fill=(203, 213, 225, moon_alpha))
            # 贝塞尔大圆飞线 -> 科拉坐标
            p_arc = ease_power2_in_out(t_local / 2.2)
            p0 = (135.0, 96.0)
            p2 = (pin_x, pin_y)
            p1 = ((p0[0] + p2[0]) * 0.5 + 80.0, min(p0[1], p2[1]) - 90.0)
            steps = 48
            pts = []
            for i in range(int(steps * p_arc) + 1):
                u = i / float(steps)
                bx = (1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u ** 2 * p2[0]
                by = (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u ** 2 * p2[1]
                pts.append((bx, by))
            if len(pts) >= 2:
                od.line(pts, fill=(255, 184, 0, int(235 * fade_out)), width=3)
                hx, hy = pts[-1]
                od.ellipse((hx - 5, hy - 5, hx + 5, hy + 5), fill=(255, 235, 160, int(255 * fade_out)))
            canvas.alpha_composite(ov)

    # 2. 科拉坐标雷达脉冲环
    pulse = (t_local * 1.4) % 1.0
    for k in range(2):
        pk = (pulse + k * 0.5) % 1.0
        rr = 10 + pk * 42
        d.ellipse((pin_x - rr, pin_y - rr, pin_x + rr, pin_y + rr), outline=(255, 184, 0, int(210 * (1.0 - pk))), width=2)
    d.ellipse((pin_x - 6, pin_y - 6, pin_x + 6, pin_y + 6), fill=TOKENS["accent_gold"])

    # 3. 8 象限防遮挡主浮窗：1970.05.24 | SG-3 钻孔开钻
    solver = LayoutSolver(SAFE_ZONES["stage16x9"])
    solver.register_pin(pin_x, pin_y, radius=36, label="kola_pin")

    if t_local >= 2.0:
        pl_main = solver.place(pin_x, pin_y, 430, 128, offset=88, label="sg3_open")
        draw_orthogonal_leader(d, pl_main, TOKENS["accent_gold"], progress=clamp01((t_local - 2.0) / 0.45))
        draw_infographic_callout(
            canvas, pl_main,
            eyebrow="69°23'47\"N, 30°36'36\"E // ARCTIC",
            hero="1970.05.24",
            verdict="SG-3 科拉超深钻孔正式开钻",
            font_mono=fonts["mono_sm"], font_hero=fonts["hero_md"], font_verdict=fonts["body_sm"],
            accent=TOKENS["accent_gold"], progress=clamp01((t_local - 2.1) / 0.45),
        )

    # 4. 1974 钻机升级：7,000 m -> 15,000 m 动态目标标尺 (seg_006 14.7s 起)
    if t_local >= 14.5:
        p_up = ease_power3_out((t_local - 14.5) / 0.5)
        p_grow = ease_power3_out((t_local - 18.5) / 2.2)
        target_m = int(round(7000 + 8000 * p_grow))
        ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        bx, by, bw, bh = 44, 344, 396, 152
        od.rectangle((bx, by, bx + bw, by + bh), fill=(11, 18, 32, int(196 * p_up)), outline=(248, 250, 252, int(40 * p_up)), width=1)
        od.rectangle((bx, by, bx + 3, by + bh), fill=(0, 229, 168, int(255 * p_up)))
        od.text((bx + 16, by + 12), "URALMASH-15000 // TARGET DEPTH", font=fonts["mono_xs"], fill=TOKENS["soft"])
        draw_tabular_text(od, f"{target_m:,} m", bx + 16, by + 38, fonts["hero_md"], fill=TOKENS["tactical_cyan"] if p_grow < 0.5 else TOKENS["accent_gold"])
        # 进度条
        bar_x, bar_y, bar_w = bx + 16, by + 102, bw - 32
        od.rectangle((bar_x, bar_y, bar_x + bar_w, bar_y + 10), fill=(248, 250, 252, 28))
        fill_w = int(bar_w * (target_m / 15000.0))
        od.rectangle((bar_x, bar_y, bar_x + fill_w, bar_y + 10), fill=TOKENS["accent_gold"])
        od.text((bx + 16, by + 120), "1970 原定 7km  →  1974 升级至 15km", font=fonts["body_xs"], fill=TOKENS["muted"])
        canvas.alpha_composite(ov)

    return canvas
