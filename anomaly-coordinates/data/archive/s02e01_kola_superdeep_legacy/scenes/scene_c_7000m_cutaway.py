#!/usr/bin/env python3
"""
镜头 C（S03: 00:56.44 – 01:39.40）：7,000m 认知颠覆地层纵深剖面
- 左侧（x ∈ [40, 416]）：0–12km 地质纵深剖面 + 7km 地震波拐弯虚线（钻破后证伪碎裂）
- 右侧（x ∈ [488, 916]）：3 张磨砂半透明浮窗卡片，严格按 stagger: 0.12s + power3.out 依次入场，
  并带 45° 转水平防遮挡引出线精准指回左侧对应深度层：
  1) 高压变质花岗岩（7km 根本没有玄武岩）
  2) 3~6km 高压自由水
  3) 远古浮游生物微体化石（6km）
"""
import math
from typing import Dict

import numpy as np
from PIL import Image, ImageDraw

from infographic_hud_py import (
    TOKENS,
    clamp01,
    draw_infographic_callout,
    ease_power2_in_out,
    ease_power3_out,
)

STAGE_W, STAGE_H = 1080, 608


def _draw_45_leader(draw: ImageDraw.ImageDraw, ax: float, ay: float, tx: float, ty: float, color, progress: float):
    """45° 斜出再水平延伸至卡片左缘的防遮挡引出线"""
    p = ease_power2_in_out(progress)
    if p <= 0.001:
        return
    dy = ty - ay
    # 45° 斜段水平距离等于 |dy|，上限 42px
    diag_dx = min(44.0, abs(dy))
    mx = ax + diag_dx
    my = ay + math.copysign(diag_dx, dy) if abs(dy) > 1 else ay
    # 如果 dy 大于 44，再微调斜连至 ty
    if abs(ty - my) > 1:
        mx = ax + min(56.0, max(24.0, abs(dy) * 0.55))
        my = ty

    d1 = math.hypot(mx - ax, my - ay)
    d2 = math.hypot(tx - mx, ty - my)
    total = max(1.0, d1 + d2)
    cur = total * p

    col = (color[0], color[1], color[2], int(235 * p))
    draw.ellipse((ax - 4, ay - 4, ax + 4, ay + 4), fill=col)
    draw.ellipse((ax - 9, ay - 9, ax + 9, ay + 9), outline=(color[0], color[1], color[2], int(120 * p)), width=2)
    if cur <= d1:
        r = cur / d1 if d1 > 0 else 1.0
        draw.line([(ax, ay), (ax + (mx - ax) * r, ay + (my - ay) * r)], fill=col, width=2)
    else:
        r = (cur - d1) / d2 if d2 > 0 else 1.0
        draw.line([(ax, ay), (mx, my)], fill=col, width=2)
        draw.line([(mx, my), (mx + (tx - mx) * r, my + (ty - my) * r)], fill=col, width=2)


def render_scene_c(t_local: float, dur: float, fonts: Dict) -> Image.Image:
    # 深邃岩层暗底
    y = np.linspace(0.0, 1.0, STAGE_H, dtype=np.float32)[:, None]
    r = np.clip(11 + 16 * y, 0, 255)
    g = np.clip(18 + 10 * y, 0, 255)
    b = np.clip(32 - 6 * y, 0, 255)
    arr = np.repeat(np.stack([r, g, b], axis=-1), STAGE_W, axis=1).astype(np.uint8)
    canvas = Image.fromarray(arr, mode="RGB").convert("RGBA")
    d = ImageDraw.Draw(canvas)

    # 左侧地层纵深剖面框架 (x: 56..412, y: 60..520 -> 对应 0..10 km)
    x0, x1 = 56, 412
    y0, y1 = 64, 512
    def depth_to_y(km: float) -> float:
        return y0 + (y1 - y0) * (km / 10.0)

    # 分层岩体纹理（柔和低饱和，不抢卡片视觉）
    bands = [
        (0.0, 3.0, (28, 38, 54, 210), "0–3 km  表层花岗岩"),
        (3.0, 6.0, (24, 46, 62, 210), "3–6 km  裂隙封存自由水"),
        (6.0, 7.0, (34, 42, 58, 210), "6–7 km  古老变质岩层"),
        (7.0, 10.0, (44, 34, 42, 220), "7–10 km 高压变质花岗岩"),
    ]
    for k0, k1, col, lbl in bands:
        by0, by1 = depth_to_y(k0), depth_to_y(k1)
        d.rectangle((x0, by0, x1, by1), fill=col, outline=(248, 250, 252, 24), width=1)
        d.text((x0 + 12, by0 + 8), lbl, font=fonts["body_xs"], fill=TOKENS["soft"])

    # 7,000m 地震波不连续面（前期青色“教科书预测”，11.2s 钻破后变红证伪！）
    y7 = depth_to_y(7.0)
    disproved = t_local >= 11.2
    line_c = TOKENS["alert_red"] if disproved else TOKENS["tactical_cyan"]
    for dx in range(x0, x1, 16):
        d.line([(dx, y7), (min(x1, dx + 9), y7)], fill=line_c, width=2)
    tag_7k = "7,000 m // 预测证伪：无玄武岩" if disproved else "7,000 m // 教科书预测：玄武岩界线"
    d.text((x0 + 12, y7 - 22), tag_7k, font=fonts["body_xs"], fill=line_c)

    # 钻柱向下钻进动画 (0..12s 扎破 7km，继续下潜至 9.5km)
    drill_km = min(9.4, 2.0 + 5.6 * ease_power3_out(t_local / 11.5) + 1.8 * ease_power3_out((t_local - 18.0) / 8.0))
    drill_x = (x0 + x1) // 2 + 40
    drill_y = depth_to_y(drill_km)
    d.line([(drill_x, y0), (drill_x, drill_y)], fill=TOKENS["accent_gold"], width=4)
    d.ellipse((drill_x - 6, drill_y - 6, drill_x + 6, drill_y + 6), fill=TOKENS["accent_gold"])

    # 3–6km 水分子微光点（当讲到自由水 seg_011 ~31.1s 时点亮）
    if t_local >= 28.0:
        p_w = clamp01((t_local - 28.0) / 1.5)
        for i in range(18):
            wx = x0 + 28 + ((i * 53) % (x1 - x0 - 56))
            wy = depth_to_y(3.2 + (i * 0.15) % 2.6) + math.sin(t_local * 3.0 + i) * 3.0
            d.ellipse((wx - 3, wy - 3, wx + 3, wy + 3), fill=(0, 229, 168, int(200 * p_w)))

    # 右侧 3 张磨砂半透明浮窗卡片（stagger: 0.12s 基准，同时严格对齐口播触发节奏）
    # 卡片 1: 7km 高压变质花岗岩 (seg_010 ~19.2s)
    # 卡片 2: 3~6km 高压自由水 (seg_011 ~31.2s)
    # 卡片 3: 6km 远古浮游生物微体化石 (seg_011 ~35.2s，与卡 2 保持 stagger 节奏)
    cards = [
        {
            "t_in": 19.0,
            "anchor": (drill_x + 6, depth_to_y(7.4)),
            "rect": {"x": 496, "y": 64, "w": 420, "h": 132},
            "eyebrow": "DEPTH 7,000 m+ // NO BASALT",
            "hero": "高压变质花岗岩",
            "verdict": "地震波拐弯源于高压物理变质",
            "accent": TOKENS["alert_red"],
        },
        {
            "t_in": 31.1,
            "anchor": (x1 - 36, depth_to_y(4.5)),
            "rect": {"x": 496, "y": 216, "w": 420, "h": 132},
            "eyebrow": "DEPTH 3–6 km // TRAPPED FLUID",
            "hero": "3~6km 高压自由水",
            "verdict": "岩缝高压封存无法逸出的深部水",
            "accent": TOKENS["tactical_cyan"],
        },
        {
            "t_in": 31.1 + 0.12 + 3.6,  # 对齐化石口播，保持 >=0.12s 交错节奏
            "anchor": (x1 - 24, depth_to_y(6.0)),
            "rect": {"x": 496, "y": 368, "w": 420, "h": 132},
            "eyebrow": "DEPTH 6,000 m // 2 BILLION YRS",
            "hero": "远古浮游微体化石",
            "verdict": "六公里深岩中钻出远古生命遗迹",
            "accent": TOKENS["accent_gold"],
        },
    ]

    # 先画全部 45° 引出线，再画浮窗文字层（严禁线压字）
    for c in cards:
        if t_local >= c["t_in"]:
            p_line = clamp01((t_local - c["t_in"]) / 0.35)
            ax, ay = c["anchor"]
            tx, ty = c["rect"]["x"] - 6, c["rect"]["y"] + c["rect"]["h"] * 0.5
            _draw_45_leader(d, ax, ay, tx, ty, c["accent"], p_line)

    for c in cards:
        if t_local >= c["t_in"]:
            p_card = clamp01((t_local - (c["t_in"] + 0.12)) / 0.38)
            draw_infographic_callout(
                canvas, c["rect"],
                eyebrow=c["eyebrow"],
                hero=c["hero"],
                verdict=c["verdict"],
                font_mono=fonts["mono_xs"],
                font_hero=fonts["hero_sm"],
                font_verdict=fonts["body_xs"],
                accent=c["accent"],
                progress=p_card,
                glass_backdrop=True,
            )

    return canvas
