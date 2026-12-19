#!/usr/bin/env python3
"""
镜头 E（S06: 03:11.29 – 03:37.74）：互动留白 → 1.4s 归档切换 → 跨洋飞线锁定墨西哥外海莫霍计划 → 1.0s 同步压黑品牌落版
"""
import math
from typing import Dict

import cv2
import numpy as np
from PIL import Image, ImageDraw

from infographic_hud_py import (
    TOKENS,
    clamp01,
    ease_power2_in_out,
    ease_power3_in_out,
    ease_power3_out,
)
from scenes.scene_b_lunar_to_kola import apply_vignette, lonlat_to_stage_px, warp_basemap

STAGE_W, STAGE_H = 1080, 608


def render_scene_s06(t_local: float, dur: float, basemaps: Dict, metas: Dict, fonts: Dict) -> tuple[Image.Image, float]:
    """
    返回 (stage_rgba, brand_close_alpha)
    当进入最后 2.2s 时，地图与导航条同步 1.0s 渐隐压黑，主合成器在纯黑中央独立淡入暗金色《时空多米诺》
    """
    kola_lon, kola_lat = 30.6100, 69.3964
    mohole_lon, mohole_lat = -118.28, 28.88

    # 时间切分（基于 s02_timeline.json S06: seg_019 0..5.9s, seg_020 6.3..9.9s, 1.4s buffer 9.9..11.3s, seg_021-022 11.3..25.6s）
    t_buf = 9.9
    t_next = 11.3
    t_fade_start = max(dur - 2.3, t_next + 10.5)

    # 底图相机连续拉远 -> 跨洋飞线 -> 溶解推近墨西哥外海
    if t_local < 16.0:
        p = ease_power3_in_out(t_local / 16.0)
        sx_k, sy_k = lonlat_to_stage_px(kola_lon, kola_lat, metas["global_atlantic"])
        sx_m, sy_m = lonlat_to_stage_px(mohole_lon, mohole_lat, metas["global_atlantic"])
        # 前 10s 聚焦科拉逐步拉远；10s 后平滑移向大西洋-墨西哥视角
        p_pan = ease_power3_in_out((t_local - 9.5) / 6.5)
        cx = sx_k * (1.0 - p_pan) + (metas["global_atlantic"]["width"] * 0.44) * p_pan
        cy = sy_k * (1.0 - p_pan) + (metas["global_atlantic"]["height"] * 0.46) * p_pan
        z = 1.65 - 0.60 * ease_power3_in_out(t_local / 11.0)
        bgr = warp_basemap(basemaps["global_atlantic"], cx, cy, z)
        sc = STAGE_W / metas["global_atlantic"]["width"] * z
        kx = STAGE_W * 0.5 + (sx_k - cx) * sc
        ky = STAGE_H * 0.5 + (sy_k - cy) * sc
        mx = STAGE_W * 0.5 + (sx_m - cx) * sc
        my = STAGE_H * 0.5 + (sy_m - cy) * sc
    elif t_local < 17.2:
        blend = ease_power2_in_out((t_local - 16.0) / 1.2)
        b1 = warp_basemap(basemaps["global_atlantic"], metas["global_atlantic"]["width"] * 0.44, metas["global_atlantic"]["height"] * 0.46, 1.05 + 0.10 * blend)
        sx_m, sy_m = lonlat_to_stage_px(mohole_lon, mohole_lat, metas["mohole_mexico"])
        b2 = warp_basemap(basemaps["mohole_mexico"], sx_m, sy_m, 0.96 + 0.06 * blend)
        bgr = cv2.addWeighted(b1, 1.0 - blend, b2, blend, 0.0)
        kx, ky = -200.0, -200.0
        mx, my = STAGE_W * 0.56, STAGE_H * 0.44
    else:
        p = ease_power3_in_out((t_local - 17.2) / max(1.0, dur - 17.2))
        sx_m, sy_m = lonlat_to_stage_px(mohole_lon, mohole_lat, metas["mohole_mexico"])
        bgr = warp_basemap(basemaps["mohole_mexico"], sx_m - 60.0, sy_m + 10.0, 1.02 + 0.16 * p)
        kx, ky = -200.0, -200.0
        sc = STAGE_W / metas["mohole_mexico"]["width"] * (1.02 + 0.16 * p)
        mx = STAGE_W * 0.5 + 60.0 * sc
        my = STAGE_H * 0.5 - 10.0 * sc

    bgr = apply_vignette(bgr, 0.30)
    canvas = Image.fromarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)).convert("RGBA")
    d = ImageDraw.Draw(canvas)

    # 1. 互动留白段（0..9.9s，9.9s 前清屏）
    if t_local < t_buf:
        alpha_q = ease_power3_out(t_local / 0.5) * (1.0 - clamp01((t_local - (t_buf - 0.35)) / 0.35))
        if alpha_q > 0.02:
            ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            od.rectangle((48, 52, 48 + 4, 52 + 96), fill=(255, 184, 0, int(255 * alpha_q)))
            od.text((66, 54), "OPEN ARCHIVE // 互动留白", font=fonts["body_xs"], fill=(148, 163, 184, int(240 * alpha_q)))
            od.text((66, 84), "人类何时才能真正摸到地幔？", font=fonts["hero_sm"], fill=(248, 250, 252, int(255 * alpha_q)))
            od.text((66, 128), "评论区留下你的预测", font=fonts["body_xs"], fill=(203, 213, 225, int(220 * alpha_q)))
            canvas.alpha_composite(ov)

    # 2. 跨洋琥珀金多米诺飞线（10.4s -> 16.4s，抵达后尾迹自然收拢淡出）
    if 10.4 <= t_local <= 16.8 and kx > -100:
        p_arc = ease_power2_in_out((t_local - 10.4) / 2.2)
        fade_arc = 1.0 - clamp01((t_local - 15.6) / 1.2)
        p0, p2 = (kx, ky), (mx, my)
        p1 = ((p0[0] + p2[0]) * 0.5, min(p0[1], p2[1]) - 135.0)
        steps = 60
        pts = []
        for i in range(int(steps * p_arc) + 1):
            u = i / float(steps)
            pts.append((
                (1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u ** 2 * p2[0],
                (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u ** 2 * p2[1],
            ))
        if len(pts) >= 2:
            d.line(pts, fill=(255, 184, 0, int(245 * fade_arc)), width=4)
            hx, hy = pts[-1]
            d.ellipse((hx - 6, hy - 6, hx + 6, hy + 6), fill=(255, 240, 180, int(255 * fade_arc)))

    # 3. 墨西哥外海落点雷达脉冲 + 3 行无框预告文字（避开浅色陆地，落在左下纯深蓝太平洋海面）
    if t_local >= 12.4:
        p_hit = ease_power3_out((t_local - 12.4) / 0.5)
        pulse = (t_local * 1.5) % 1.0
        for ring in range(3):
            pr = (pulse + ring * 0.33) % 1.0
            rr = 10 + pr * 48
            d.ellipse((mx - rr, my - rr, mx + rr, my + rr), outline=(0, 229, 168, int(210 * (1.0 - pr) * p_hit)), width=2)
        d.ellipse((mx - 6, my - 6, mx + 6, my + 6), fill=TOKENS["accent_gold"])

        # 无边框高对比预告文字落在左侧纯深蓝太平洋海域 (x=64, y=284)
        ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        slide = int(round((1.0 - p_hit) * 18))
        tx, ty = 64, 286 + slide
        od.text((tx, ty), "NEXT FILE // 1961 · 墨西哥外海", font=fonts["body_xs"], fill=(255, 59, 48, int(255 * p_hit)))
        od.text((tx, ty + 32), "莫霍计划 · 深海钻探", font=fonts["hero_md"], fill=(248, 250, 252, int(255 * p_hit)))
        od.text((tx, ty + 90), "绕开厚重大陆地壳，直击地球最薄软肋", font=fonts["body_sm"], fill=(255, 184, 0, int(255 * p_hit)))
        canvas.alpha_composite(ov)

    # 4. 结尾 1.0s 同步渐隐压黑 + 暗金色《时空多米诺》独立落版
    brand_alpha = 0.0
    if t_local >= t_fade_start:
        fade_dark = ease_power2_in_out((t_local - t_fade_start) / 1.0)
        dark_layer = Image.new("RGBA", canvas.size, (0, 0, 0, int(255 * fade_dark)))
        canvas.alpha_composite(dark_layer)
        brand_alpha = ease_power3_out((t_local - (t_fade_start + 0.85)) / 0.55)

    return canvas, brand_alpha
