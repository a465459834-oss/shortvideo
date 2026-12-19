#!/usr/bin/env python3
"""
镜头 D（S04 + S05）：
- S04 (01:39.40 – 02:35.96)：
  1) 深度—温度双轴曲线（严格区分：主孔最深 12,262m vs 第四孔 11,882m 实测 180°C）
  2) 1984–1994 沿井壁推进绝境时间轴 + 暗红机密印章 SEALED (back.out(1.4) + 微震动)
- S05 (02:35.96 – 03:11.29)：
  1) 35km 地壳 1/3 + 地球半径 6,371km 的千分之二 (1.92‰ · 苹果表层划痕)
  2) Split Comparison 左右同比例对比卡片：科拉垂直井 (12,262m) vs 卡塔尔水平井 (总长 12,289m / 垂深 1,387m)
"""
import math
from typing import Dict

import numpy as np
from PIL import Image, ImageDraw

from infographic_hud_py import (
    TOKENS,
    clamp01,
    draw_infographic_callout,
    draw_tabular_text,
    ease_back_out,
    ease_power2_in_out,
    ease_power2_out,
    ease_power3_out,
)

STAGE_W, STAGE_H = 1080, 608


def _dark_bg(warmth: float = 0.0) -> Image.Image:
    y = np.linspace(0.0, 1.0, STAGE_H, dtype=np.float32)[:, None]
    r = np.clip(10 + 14 * y + warmth * 26 * (y ** 1.5), 0, 255)
    g = np.clip(16 + 8 * y, 0, 255)
    b = np.clip(28 - 6 * y, 0, 255)
    arr = np.repeat(np.stack([r, g, b], axis=-1), STAGE_W, axis=1).astype(np.uint8)
    return Image.fromarray(arr, mode="RGB").convert("RGBA")


def render_scene_s04(t_local: float, dur: float, fonts: Dict) -> Image.Image:
    # 前半段 (0..39.5s): 深度-温度双轴曲线；后半段 (39.5s..end): 1984-1994 井壁绝境时间轴
    split_t = 39.5
    if t_local < split_t:
        return _render_s04_dual_axis(t_local, split_t, fonts)
    return _render_s04_timeline(t_local - split_t, dur - split_t, fonts)


def _render_s04_dual_axis(t: float, phase_dur: float, fonts: Dict) -> Image.Image:
    heat = clamp01((t - 13.0) / 8.0)
    canvas = _dark_bg(warmth=heat)
    d = ImageDraw.Draw(canvas)

    # 淡出过渡（最后 0.35s 干净清屏）
    fade_all = 1.0 - clamp01((t - (phase_dur - 0.35)) / 0.35)

    # 顶部无边框眉标与标题
    d.text((48, 40), "DEPTH VS TEMPERATURE // DUAL-AXIS TELEMETRY", font=fonts["mono_xs"], fill=TOKENS["soft"])
    d.text((48, 64), "深度与温度双轴失控：180°C 突破预期极限", font=fonts["body_md"], fill=TOKENS["ink"])

    # 图表坐标系 (x: 84..560 -> 0..13,000 m, y: 472..140 -> 0..200 °C)
    gx0, gx1 = 88, 560
    gy0, gy1 = 472, 148

    def to_xy(depth_m: float, temp_c: float):
        px = gx0 + (gx1 - gx0) * (depth_m / 13000.0)
        py = gy0 - (gy0 - gy1) * (temp_c / 200.0)
        return px, py

    # 极细 1px 辅助刻度线（无粗黑框）
    for tc in (50, 100, 150, 200):
        _, py = to_xy(0, tc)
        d.line([(gx0, py), (gx1, py)], fill=(248, 250, 252, 22), width=1)
        d.text((42, py - 9), f"{tc}°C", font=fonts["mono_xs"], fill=TOKENS["soft"])
    for dm in (0, 3000, 6000, 9000, 12000):
        px, _ = to_xy(dm, 0)
        d.line([(px, gy1), (px, gy0)], fill=(248, 250, 252, 16), width=1)
        d.text((px - 18, gy0 + 10), f"{dm // 1000}km", font=fonts["mono_xs"], fill=TOKENS["soft"])
    d.line([(gx0, gy0), (gx1, gy0)], fill=TOKENS["soft"], width=2)
    d.line([(gx0, gy0), (gx0, gy1)], fill=TOKENS["soft"], width=2)

    # 1. 原预测温度曲线 (0m: 0°C -> 12,000m: 100°C 虚线)
    p_pred = ease_power2_in_out((t - 11.5) / 2.2)
    if p_pred > 0.01:
        x_end, y_end = to_xy(12000 * p_pred, 100 * p_pred)
        steps = 28
        for i in range(0, steps, 2):
            u0, u1 = i / steps, min(1.0, (i + 1) / steps)
            d.line(
                [(gx0 + (x_end - gx0) * u0, gy0 + (y_end - gy0) * u0),
                 (gx0 + (x_end - gx0) * u1, gy0 + (y_end - gy0) * u1)],
                fill=TOKENS["tactical_cyan"], width=2,
            )
        if p_pred > 0.8:
            d.text((gx1 - 155, to_xy(12000, 100)[1] + 10), "原预测 ~100°C", font=fonts["body_xs"], fill=TOKENS["tactical_cyan"])

    # 2. 实测高温陡升曲线 (第四孔 11,882m -> 180°C)
    p_real = ease_power3_out((t - 16.5) / 4.0)
    if p_real > 0.01:
        pts = []
        for i in range(41):
            u = (i / 40.0) * p_real
            dm = 11882.0 * u
            tc = 180.0 * (u ** 1.32)
            pts.append(to_xy(dm, tc))
        if len(pts) >= 2:
            d.line(pts, fill=TOKENS["alert_red"], width=4)
            hx, hy = pts[-1]
            d.ellipse((hx - 6, hy - 6, hx + 6, hy + 6), fill=TOKENS["alert_red"])
            d.ellipse((hx - 14, hy - 14, hx + 14, hy + 14), outline=(255, 59, 48, 150), width=2)

    # 3. 右侧两张严格区分口径的三层锚点浮窗（x: 596..920，绝不重叠）
    # 卡 1: 主孔最深纪录 12,262 m (1989 第三孔)
    p_c1 = clamp01((t - 1.5) / 0.5)
    cur_depth = int(round(9583 + (12262 - 9583) * ease_power2_out((t - 4.0) / 5.5))) if t >= 4.0 else int(round(9583 * ease_power2_out(t / 4.0)))
    draw_infographic_callout(
        canvas, {"x": 596, "y": 144, "w": 324, "h": 140},
        eyebrow="MAIN BOREHOLE // 1989 SG-3",
        hero=f"{cur_depth:,} m",
        verdict="第三孔创下人类垂深纪录",
        font_mono=fonts["mono_xs"], font_hero=fonts["hero_md"], font_verdict=fonts["body_xs"],
        accent=TOKENS["accent_gold"], progress=p_c1 * fade_all,
    )

    # 卡 2: 第四孔实测高温 180°C @ 11,882 m (1992)
    if t >= 15.0:
        p_c2 = clamp01((t - 15.0) / 0.5)
        cur_temp = int(round(180 * ease_power2_out((t - 16.5) / 4.0)))
        draw_infographic_callout(
            canvas, {"x": 596, "y": 312, "w": 324, "h": 148},
            eyebrow="BRANCH #4 // 1992 @ 11,882 m",
            hero=f"{cur_temp} °C",
            verdict="远超 100°C 预测 · 岩石塑性流动",
            font_mono=fonts["mono_xs"], font_hero=fonts["hero_md"], font_verdict=fonts["body_xs"],
            accent=TOKENS["alert_red"], progress=p_c2 * fade_all,
        )

    return canvas


def _render_s04_timeline(t: float, phase_dur: float, fonts: Dict) -> Image.Image:
    """1984–1994 沿井壁推进绝境时间轴 + 暗红机密印章 (back.out(1.4) + 微震动)"""
    canvas = _dark_bg(warmth=0.65)
    d = ImageDraw.Draw(canvas)

    # 印章落点微震动 (t ≈ 12.2s 念到“永久焊死”)
    shake_x, shake_y = 0, 0
    if 12.2 <= t <= 12.65:
        decay = 1.0 - (t - 12.2) / 0.45
        shake_x = int(round(math.sin(t * 75.0) * 5.0 * decay))
        shake_y = int(round(math.cos(t * 62.0) * 4.0 * decay))

    d.text((48 + shake_x, 38 + shake_y), "BOREHOLE FAILURE TIMELINE // 1984–1994", font=fonts["mono_xs"], fill=TOKENS["soft"])
    d.text((48 + shake_x, 62 + shake_y), "十年绝境：高温塑性回弹与永久封井", font=fonts["body_md"], fill=TOKENS["ink"])

    # 井壁纵轴 (x=196)
    wall_x = 196 + shake_x
    top_y, bot_y = 128 + shake_y, 504 + shake_y
    p_shaft = ease_power3_out(t / 1.2)
    cur_bot = top_y + (bot_y - top_y) * p_shaft
    # 井壁双线
    d.rectangle((wall_x - 16, top_y, wall_x + 16, cur_bot), fill=(26, 20, 26, 220), outline=TOKENS["soft"], width=2)
    d.line([(wall_x, top_y), (wall_x, cur_bot)], fill=TOKENS["accent_gold"], width=3)

    # 4 个里程碑节点逐条落子（对齐 seg_015 约 15.6s）
    nodes = [
        (0.5,  160, "1984", "断钻 5 km",     "5 公里钻柱被岩层咬断永久遗落井底", TOKENS["accent_gold"]),
        (5.6,  256, "1990", "再次断钻",      "高温井壁持续回弹合拢卡死钻具",     TOKENS["accent_gold"]),
        (8.2,  352, "1992", "180°C 停工",    "第四孔 11,882 m 实测 180°C 逼停",  TOKENS["alert_red"]),
        (10.6, 448, "1994", "铁盖焊死",      "经费耗尽，生锈铁盖永久焊死封存",   TOKENS["alert_red"]),
    ]
    for t_in, ny, yr, title, desc, col in nodes:
        if t >= t_in:
            p = ease_power3_out((t - t_in) / 0.42)
            ny_s = ny + shake_y
            # 节点圆 + 引出短线
            d.ellipse((wall_x - 8, ny_s - 8, wall_x + 8, ny_s + 8), fill=col)
            d.line([(wall_x + 16, ny_s), (wall_x + 74, ny_s)], fill=col, width=2)
            # 右侧无框轻量条卡（x: 276..908, h: 74）
            slide_x = int(round((1.0 - p) * 24))
            bx, by, bw, bh = 276 + slide_x + shake_x, ny_s - 37, 632, 74
            ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
            od = ImageDraw.Draw(ov)
            od.rectangle((bx, by, bx + bw, by + bh), fill=(11, 18, 32, int(190 * p)), outline=(248, 250, 252, int(34 * p)), width=1)
            od.rectangle((bx, by, bx + 4, by + bh), fill=(col[0], col[1], col[2], int(255 * p)))
            draw_tabular_text(od, yr, bx + 18, by + 16, fonts["hero_sm"], fill=(col[0], col[1], col[2], int(255 * p)))
            od.text((bx + 128, by + 14), title, font=fonts["body_md"], fill=(248, 250, 252, int(255 * p)))
            od.text((bx + 128, by + 46), desc, font=fonts["body_xs"], fill=(203, 213, 225, int(235 * p)))
            canvas.alpha_composite(ov)

    # 暗红机密印章 SEALED // 永久封存 (back.out(1.4) 物理回弹)
    if t >= 12.2:
        p_st = clamp01((t - 12.2) / 0.34)
        sc = 1.42 - 0.42 * ease_back_out(p_st, 1.4)
        sw, sh = int(380 * sc), int(76 * sc)
        cx, cy = 690 + shake_x, 260 + shake_y
        ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.rectangle((cx - sw // 2, cy - sh // 2, cx + sw // 2, cy + sh // 2),
                     fill=(36, 8, 12, 232), outline=TOKENS["alert_red"], width=4)
        od.rectangle((cx - sw // 2 + 6, cy - sh // 2 + 6, cx + sw // 2 - 6, cy + sh // 2 - 6),
                     outline=(255, 59, 48, 160), width=1)
        od.text((cx - sw // 2 + 26, cy - 18), "SEALED // 1994 永久焊死", font=fonts["stamp"], fill=TOKENS["alert_red"])
        canvas.alpha_composite(ov)

    return canvas


def render_scene_s05(t_local: float, dur: float, fonts: Dict) -> Image.Image:
    # 前半段 (0..18.6s): 35km 地壳 1/3 + 地球半径 6,371 km (1.92‰ 苹果表层划痕)
    # 后半段 (18.6s..end): Split Comparison 左右同比例对比卡片（科拉垂直井 vs 卡塔尔水平井）
    split_t = 18.6
    if t_local < split_t:
        return _render_s05_earth_scale(t_local, split_t, fonts)
    return _render_s05_split_comparison(t_local - split_t, dur - split_t, fonts)


def _render_s05_earth_scale(t: float, phase_dur: float, fonts: Dict) -> Image.Image:
    canvas = _dark_bg(warmth=0.1)
    d = ImageDraw.Draw(canvas)

    # 左侧绘制地球半径弧面剖面（圆心在左下外侧）
    cx, cy = 240, 820
    R_outer = 680
    # 地幔暗橙弧层 + 35km 地壳薄壳层
    d.ellipse((cx - R_outer, cy - R_outer, cx + R_outer, cy + R_outer), fill=(46, 26, 22, 210), outline=TOKENS["accent_gold"], width=3)
    R_mantle = R_outer - 54
    d.ellipse((cx - R_mantle, cy - R_mantle, cx + R_mantle, cy + R_mantle), fill=(26, 18, 22, 235), outline=(255, 184, 0, 110), width=1)

    # 科拉钻孔在 35km 地壳中仅扎入 1/3（约 18px）
    p_cut = ease_power3_out(t / 1.8)
    d.line([(240, cy - R_outer), (240, cy - R_outer + 19 * p_cut)], fill=TOKENS["alert_red"], width=5)
    d.ellipse((234, cy - R_outer + 19 * p_cut - 6, 246, cy - R_outer + 19 * p_cut + 6), fill=TOKENS["alert_red"])

    # 标注地壳 35km 厚度
    d.text((64, 152), "CONTINENTAL CRUST ~35 km", font=fonts["mono_xs"], fill=TOKENS["accent_gold"])
    d.text((64, 214), "EARTH MANTLE  //  地幔", font=fonts["body_xs"], fill=TOKENS["soft"])
    d.text((64, 320), "EARTH RADIUS  //  6,371 km", font=fonts["mono_sm"], fill=TOKENS["muted"])

    # 右侧两张严格校准的三层锚点浮窗
    draw_infographic_callout(
        canvas, {"x": 492, "y": 88, "w": 424, "h": 144},
        eyebrow="CRUST PENETRATION // 24 YEARS",
        hero="1 / 3",
        verdict="仅划破 35 公里大陆地壳的三分之一",
        font_mono=fonts["mono_xs"], font_hero=fonts["hero_lg"], font_verdict=fonts["body_xs"],
        accent=TOKENS["accent_gold"], progress=clamp01(t / 0.5),
    )

    if t >= 10.2:
        draw_infographic_callout(
            canvas, {"x": 492, "y": 272, "w": 424, "h": 168},
            eyebrow="12.26 km / 6,371 km EARTH RADIUS",
            hero="1.92‰",
            verdict="不足地球半径千分之二 · 苹果表层划痕",
            font_mono=fonts["mono_xs"], font_hero=fonts["hero_lg"], font_verdict=fonts["body_xs"],
            accent=TOKENS["alert_red"], progress=clamp01((t - 10.2) / 0.5),
        )

    return canvas


def _render_s05_split_comparison(t: float, phase_dur: float, fonts: Dict) -> Image.Image:
    """Split Comparison 左右同比例井深对比卡片（1:1 真实纵横尺度）"""
    canvas = _dark_bg(warmth=0.05)
    d = ImageDraw.Draw(canvas)

    d.text((48, 38), "SPLIT COMPARISON // 1:1 TRUE DEPTH SCALE", font=fonts["mono_xs"], fill=TOKENS["soft"])
    d.text((48, 62), "垂直深度 vs 水平总长：同比例尺对比", font=fonts["body_md"], fill=TOKENS["ink"])

    p_in = ease_power3_out(t / 0.55)
    p_draw = ease_power3_out((t - 0.35) / 2.2)

    # 左栏：科拉垂直井 (x: 48..468, y: 112..508)
    # 右栏：卡塔尔水平井 (x: 492..920, y: 112..508)
    cards = [
        (48, 112, 420, 396, TOKENS["accent_gold"], "KOLA SG-3 // 1989", "科拉垂直超深井"),
        (492, 112, 428, 396, TOKENS["tactical_cyan"], "QATAR BD-04A // 2008", "卡塔尔油田水平井"),
    ]
    for bx, by, bw, bh, col, eb, ttl in cards:
        ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.rectangle((bx, by, bx + bw, by + bh), fill=(11, 18, 32, int(196 * p_in)), outline=(248, 250, 252, int(36 * p_in)), width=1)
        od.rectangle((bx, by, bx + bw, by + 3), fill=(col[0], col[1], col[2], int(255 * p_in)))
        od.text((bx + 18, by + 14), eb, font=fonts["mono_xs"], fill=TOKENS["soft"])
        od.text((bx + 18, by + 38), ttl, font=fonts["body_md"], fill=TOKENS["ink"])
        canvas.alpha_composite(ov)

    # 统一 1:1 比例尺：每 1,000 m = 21.5 px，地表基准线 y_surf = 204
    y_surf = 204
    px_per_km = 21.5
    d.line([(66, y_surf), (450, y_surf)], fill=(248, 250, 252, 80), width=1)
    d.line([(510, y_surf), (902, y_surf)], fill=(248, 250, 252, 80), width=1)

    # 左侧：科拉垂直井笔直扎入 12.262 km -> 263.6 px
    kx = 136
    kola_h = 12.262 * px_per_km * p_draw
    d.line([(kx, y_surf), (kx, y_surf + kola_h)], fill=TOKENS["accent_gold"], width=5)
    d.ellipse((kx - 6, y_surf + kola_h - 6, kx + 6, y_surf + kola_h + 6), fill=TOKENS["accent_gold"])
    draw_tabular_text(d, "12,262 m", 184, 276, fonts["hero_md"], fill=TOKENS["accent_gold"])
    d.text((184, 336), "垂直深度世界第一", font=fonts["body_sm"], fill=TOKENS["ink"])
    d.text((184, 368), "至今无人超越", font=fonts["body_xs"], fill=TOKENS["muted"])

    # 右侧：卡塔尔水平井 垂深仅 1.387 km (29.8 px)，然后水平延伸 ~11 km (236 px)
    qx = 540
    q_vert = 1.387 * px_per_km * min(1.0, p_draw * 3.0)
    q_horiz = 10.902 * px_per_km * clamp01((p_draw - 0.25) / 0.75)
    d.line([(qx, y_surf), (qx, y_surf + q_vert)], fill=TOKENS["tactical_cyan"], width=5)
    if q_horiz > 1:
        d.line([(qx, y_surf + q_vert), (qx + q_horiz, y_surf + q_vert)], fill=TOKENS["tactical_cyan"], width=5)
        d.ellipse((qx + q_horiz - 5, y_surf + q_vert - 5, qx + q_horiz + 5, y_surf + q_vert + 5), fill=TOKENS["tactical_cyan"])
    draw_tabular_text(d, "1,387 m", 540, 276, fonts["hero_md"], fill=TOKENS["tactical_cyan"])
    d.text((540, 336), "真实垂直深度极浅", font=fonts["body_sm"], fill=TOKENS["ink"])
    d.text((540, 368), "总测长 12,289 m（近地表横钻）", font=fonts["body_xs"], fill=TOKENS["muted"])

    return canvas
