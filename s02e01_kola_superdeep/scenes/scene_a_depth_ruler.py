#!/usr/bin/env python3
"""
镜头 A（S01: 00:00 – 00:22.97）：纵向深空海拔 / 深度剖面标尺
- 海平面 0m 为基准，向上拉出珠峰 +8,848 m，向下以 power3.out 阻尼拉出科拉钻孔 -12,262 m
- 数字采用 tabular-nums 等宽槽滚动递增，杜绝左右抖动
- 井底红热波纹 + 塑性岩层挤压断钻 + back.out(1.4) 警报红章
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
    ease_back_out,
    ease_power2_out,
    ease_power3_out,
)

STAGE_W, STAGE_H = 1080, 608


def _make_deep_space_bg(t: float) -> Image.Image:
    """深空到地壳纵向渐变背景（带微弱坐标网格）"""
    y = np.linspace(0.0, 1.0, STAGE_H, dtype=np.float32)[:, None]
    r = np.clip(8 + 20 * (y ** 2.1), 0, 255)
    g = np.clip(14 + 10 * (y ** 1.6), 0, 255)
    b = np.clip(28 - 8 * (y ** 1.8), 0, 255)
    arr = np.repeat(np.stack([r, g, b], axis=-1), STAGE_W, axis=1).astype(np.uint8)
    # 轻微地热底晕（后半段随高温亮起）
    heat = clamp01((t - 11.5) / 4.0)
    if heat > 0.01:
        yy, xx = np.mgrid[0:STAGE_H, 0:STAGE_W]
        dist = np.sqrt(((xx - 310.0) / 260.0) ** 2 + ((yy - 470.0) / 150.0) ** 2)
        glow = np.clip(1.0 - dist, 0.0, 1.0) ** 2.2 * heat * 0.55
        arr[:, :, 0] = np.clip(arr[:, :, 0] + glow * 210, 0, 255).astype(np.uint8)
        arr[:, :, 1] = np.clip(arr[:, :, 1] + glow * 48, 0, 255).astype(np.uint8)
        arr[:, :, 2] = np.clip(arr[:, :, 2] + glow * 32, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB").convert("RGBA")


def render_scene_a(t_local: float, dur: float, fonts: Dict) -> Image.Image:
    canvas = _make_deep_space_bg(t_local)
    d = ImageDraw.Draw(canvas)

    # 4px 对齐细网格背景
    for gx in range(40, STAGE_W, 80):
        d.line([(gx, 0), (gx, STAGE_H)], fill=(248, 250, 252, 12), width=1)
    for gy in range(40, STAGE_H, 60):
        d.line([(0, gy), (STAGE_W, gy)], fill=(248, 250, 252, 10), width=1)

    # 纵向标尺中轴（x=300），海平面 0m 位于 y=240
    axis_x = 300
    sea_y = 240
    everest_top_y = 92     # +8,848 m
    kola_bot_y = 488       # -12,262 m

    # 海平面基准线
    d.line([(48, sea_y), (924, sea_y)], fill=(0, 229, 168, 120), width=2)
    d.text((52, sea_y - 24), "SEA LEVEL // 0 m", font=fonts["mono_sm"], fill=TOKENS["tactical_cyan"])

    # 1. 珠峰向上生长 (t: 0.4 -> 3.0s, power3.out)
    p_ev = ease_power3_out((t_local - 0.4) / 2.6)
    ev_cur_y = sea_y - (sea_y - everest_top_y) * p_ev
    if p_ev > 0.01:
        # 珠峰剪影多边形
        peak_pts = [
            (axis_x - 108, sea_y),
            (axis_x - 44, sea_y - (sea_y - everest_top_y) * 0.62 * p_ev),
            (axis_x, ev_cur_y),
            (axis_x + 56, sea_y - (sea_y - everest_top_y) * 0.55 * p_ev),
            (axis_x + 116, sea_y),
        ]
        d.polygon(peak_pts, fill=(148, 163, 184, 38), outline=(203, 213, 225, 160))
        d.line([(axis_x, sea_y), (axis_x, ev_cur_y)], fill=TOKENS["ink"], width=3)
        ev_val = int(round(8848 * ease_power2_out((t_local - 0.4) / 2.6)))
        d.ellipse((axis_x - 5, ev_cur_y - 5, axis_x + 5, ev_cur_y + 5), fill=TOKENS["ink"])

    # 2. 科拉超深钻孔向下扎入 (t: 1.8 -> 6.8s, power3.out)
    p_kola = ease_power3_out((t_local - 1.8) / 5.0)
    kola_cur_y = sea_y + (kola_bot_y - sea_y) * p_kola
    kola_val = int(round(12262 * ease_power2_out((t_local - 1.8) / 5.0)))
    if p_kola > 0.01:
        # 钻井微光柱体
        d.line([(axis_x, sea_y), (axis_x, kola_cur_y)], fill=TOKENS["accent_gold"], width=4)
        # 标尺刻度（每 3,000m 一格）
        for km in (3, 6, 9, 12):
            ky = int(sea_y + (kola_bot_y - sea_y) * (km / 12.262))
            if ky <= kola_cur_y + 2:
                d.line([(axis_x - 14, ky), (axis_x - 4, ky)], fill=TOKENS["soft"], width=2)
                d.text((axis_x - 86, ky - 10), f"-{km},000m", font=fonts["mono_xs"], fill=TOKENS["soft"])

        # 钻头光点
        tip_col = TOKENS["alert_red"] if t_local >= 12.5 else TOKENS["accent_gold"]
        d.ellipse((axis_x - 6, kola_cur_y - 6, axis_x + 6, kola_cur_y + 6), fill=tip_col)

        # 塑性岩层向内挤压波纹 + 断钻震动 (t >= 12.5s)
        if t_local >= 12.5:
            p_squeeze = clamp01((t_local - 12.5) / 2.5)
            pulse = 0.5 + 0.5 * math.sin(t_local * 7.0)
            for ring in range(3):
                rr = 14 + ring * 18 + pulse * 8
                alpha = int(max(20, (180 - ring * 55) * p_squeeze))
                d.ellipse(
                    (axis_x - rr, kola_cur_y - rr, axis_x + rr, kola_cur_y + rr),
                    outline=(255, 59, 48, alpha),
                    width=2,
                )
            # 两侧挤压箭头示意岩石塑性合拢
            in_shift = int(28 * ease_power3_out(p_squeeze))
            for side in (-1, 1):
                sx = axis_x + side * (72 - in_shift)
                d.line([(sx + side * 30, kola_cur_y - 12), (sx, kola_cur_y - 12)], fill=TOKENS["alert_red"], width=3)
                d.line([(sx + side * 30, kola_cur_y + 12), (sx, kola_cur_y + 12)], fill=TOKENS["alert_red"], width=3)

    # 3. 8 象限防遮挡浮窗排布（LayoutSolver）
    solver = LayoutSolver(SAFE_ZONES["stage16x9"])
    solver.register_pin(axis_x, sea_y, radius=30, label="sea")
    solver.register_obstacle(axis_x - 120, everest_top_y, 240, kola_bot_y - everest_top_y, label="ruler_corridor")

    # 珠峰浮窗
    if p_ev > 0.08:
        pl_ev = solver.place(axis_x, ev_cur_y, 380, 124, offset=110, label="everest_card")
        draw_orthogonal_leader(d, pl_ev, TOKENS["muted"], progress=clamp01((t_local - 0.8) / 0.5))
        draw_infographic_callout(
            canvas, pl_ev,
            eyebrow="MOUNT EVEREST // HEIGHT",
            hero=f"+{ev_val:,} m",
            verdict="世界最高峰海拔基准",
            font_mono=fonts["mono_sm"], font_hero=fonts["hero_md"], font_verdict=fonts["body_sm"],
            accent=TOKENS["ink"], progress=clamp01((t_local - 0.9) / 0.45),
        )

    # 科拉钻孔主数据浮窗
    if p_kola > 0.10:
        pl_kola = solver.place(axis_x, kola_cur_y, 412, 132, offset=110, label="kola_card")
        accent_c = TOKENS["alert_red"] if t_local >= 13.0 else TOKENS["accent_gold"]
        draw_orthogonal_leader(d, pl_kola, accent_c, progress=clamp01((t_local - 2.2) / 0.5))
        verdict_txt = "180°C 塑性岩石咬断钻头" if t_local >= 13.0 else "比珠峰还深出三公里多"
        draw_infographic_callout(
            canvas, pl_kola,
            eyebrow="SG-3 KOLA BOREHOLE // 1989 MAX",
            hero=f"-{kola_val:,} m",
            verdict=verdict_txt,
            font_mono=fonts["mono_sm"], font_hero=fonts["hero_lg"], font_verdict=fonts["body_sm"],
            accent=accent_c, progress=clamp01((t_local - 2.3) / 0.45),
        )

    # 4. 180°C 警报红章（back.out(1.4) 物理过冲回弹）
    if t_local >= 15.2:
        p_st = clamp01((t_local - 15.2) / 0.36)
        sc = 1.35 - 0.35 * ease_back_out(p_st, 1.4)
        st_w, st_h = int(340 * sc), int(54 * sc)
        sx0, sy0 = 660 - st_w // 2, 240 - st_h // 2
        ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.rectangle((sx0, sy0, sx0 + st_w, sy0 + st_h), fill=(11, 18, 32, 224), outline=TOKENS["alert_red"], width=3)
        od.text((sx0 + 18, sy0 + 11), "180°C // 塑性岩层死锁", font=fonts["stamp"], fill=TOKENS["alert_red"])
        canvas.alpha_composite(ov)

    return canvas
