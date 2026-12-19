#!/usr/bin/env python3
"""
《经纬卷宗 · 时空多米诺》Python (PIL / OpenCV) 同构信息图与物理阻尼 HUD 库
与 anomaly-coordinates/shared/infographic_hud_kit.js 及 docs/MAP_INFOGRAPHIC_RULES.md 100% 对齐：
  - GSAP 物理阻尼曲线（严禁 linear：power3_out / back_out(1.4) / power2_in_out / power2_out）
  - 暗色杂志级语义色板（Graphite Dark + 单帧 <= 2 焦点色，禁用 box-shadow）
  - 8 象限防遮挡引出线求解器（LayoutSolver）与几何碰撞自检（verify_frame_geometry）
  - 固定数字槽宽 draw_tabular_text（消灭 PIL 滚动数字左右抖动）
  - 三层文字锚点浮窗 draw_infographic_callout & 物理回弹钢印 draw_tactical_stamp
"""
from dataclasses import dataclass
import math
from typing import Dict, List, Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

# 1. 暗色杂志级语义色板（RGBA）
TOKENS: Dict[str, Tuple[int, int, int, int]] = {
    "surface_deep":  (11, 18, 32, 255),
    "surface_glass": (11, 18, 32, 186),
    "ink":           (248, 250, 252, 255),
    "muted":         (203, 213, 225, 255),
    "soft":          (148, 163, 184, 255),
    "rule":          (248, 250, 252, 36),
    "accent_gold":   (255, 184, 0, 255),
    "alert_red":     (255, 59, 48, 255),
    "tactical_cyan": (0, 229, 168, 255),
}

# 2. 抖音安全区硬参数（4px 网格）
SAFE_ZONES = {
    "stage16x9": {"x0": 36, "y0": 40, "x1": 924, "y1": 520, "width": 1080, "height": 608},
    "full9x16":  {"x0": 44, "y0": 220, "x1": 916, "y1": 1460, "width": 1080, "height": 1920},
}


# 3. GSAP 物理阻尼动效曲线（全片禁 linear）
def clamp01(t: float) -> float:
    return 0.0 if t <= 0.0 else (1.0 if t >= 1.0 else float(t))


def ease_power2_out(t: float) -> float:
    t = clamp01(t)
    return 1.0 - (1.0 - t) ** 2


def ease_power2_in(t: float) -> float:
    t = clamp01(t)
    return t * t


def ease_power2_in_out(t: float) -> float:
    t = clamp01(t)
    return 2.0 * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 2) / 2.0


def ease_power3_out(t: float) -> float:
    t = clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def ease_power3_in_out(t: float) -> float:
    t = clamp01(t)
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def ease_back_out(t: float, overshoot: float = 1.4) -> float:
    t = clamp01(t)
    c1 = overshoot
    c3 = c1 + 1.0
    return 1.0 + c3 * ((t - 1.0) ** 3) + c1 * ((t - 1.0) ** 2)


def snap4(v: float) -> int:
    return int(round(v / 4.0) * 4)


@dataclass
class Rect:
    x: int
    y: int
    w: int
    h: int
    label: str = ""

    def overlaps(self, other: "Rect", pad: int = 12) -> bool:
        return not (
            self.x + self.w + pad <= other.x
            or other.x + other.w + pad <= self.x
            or self.y + self.h + pad <= other.y
            or other.y + other.h + pad <= self.y
        )


def _seg_intersects_rect(x1: float, y1: float, x2: float, y2: float, r: Rect) -> bool:
    return not (
        max(x1, x2) < r.x
        or min(x1, x2) > r.x + r.w
        or max(y1, y2) < r.y
        or min(y1, y2) > r.y + r.h
    )


class LayoutSolver:
    """8 象限防遮挡引出线布局求解器（与 JS 版同构）"""

    def __init__(self, safe_zone: Optional[Dict[str, int]] = None):
        self.safe = safe_zone or SAFE_ZONES["stage16x9"]
        self.placed: List[Rect] = []
        self.pins: List[Rect] = []

    def reset(self) -> None:
        self.placed.clear()
        self.pins.clear()

    def register_pin(self, ax: float, ay: float, radius: int = 28, label: str = "pin") -> None:
        self.pins.append(Rect(int(ax - radius), int(ay - radius), radius * 2, radius * 2, label))

    def register_obstacle(self, x: int, y: int, w: int, h: int, label: str = "obs") -> None:
        self.placed.append(Rect(x, y, w, h, label))

    def place(self, ax: float, ay: float, w: int, h: int, offset: int = 64, label: str = "callout") -> Dict:
        dirs = [
            (1, -1), (-1, -1), (1, 1), (-1, 1),
            (1, 0), (-1, 0), (0, -1), (0, 1),
        ]
        cx = (self.safe["x0"] + self.safe["x1"]) * 0.5
        cy = (self.safe["y0"] + self.safe["y1"]) * 0.5
        best = None
        best_score = float("inf")

        for scale in (1.0, 1.35, 1.75):
            d = offset * scale
            for dx, dy in dirs:
                bx = ax + d if dx > 0 else (ax - d - w if dx < 0 else ax - w * 0.5)
                by = ay + d * 0.75 if dy > 0 else (ay - d * 0.75 - h if dy < 0 else ay - h * 0.5)
                bx = snap4(max(self.safe["x0"], min(self.safe["x1"] - w, bx)))
                by = snap4(max(self.safe["y0"], min(self.safe["y1"] - h, by)))
                cand = Rect(bx, by, w, h, label)

                attach_x = bx - 6 if (bx + w * 0.5) >= ax else bx + w + 6
                attach_y = by + h * 0.5
                elbow_x, elbow_y = ax, attach_y

                score = 0.0
                for box in self.placed:
                    if cand.overlaps(box, pad=12):
                        score += 10000.0
                    if _seg_intersects_rect(ax, ay, elbow_x, elbow_y, box) or _seg_intersects_rect(
                        elbow_x, elbow_y, attach_x, attach_y, box
                    ):
                        score += 5000.0
                for pin in self.pins:
                    if cand.overlaps(pin, pad=6):
                        score += 10000.0
                if math.hypot(bx + w * 0.5 - cx, by + h * 0.5 - cy) < 110:
                    score += 300.0
                score += math.hypot(attach_x - ax, attach_y - ay) * 0.5

                if score < best_score:
                    best_score = score
                    best = {
                        "x": bx, "y": by, "w": w, "h": h,
                        "anchor": (ax, ay),
                        "elbow": (elbow_x, elbow_y),
                        "attach": (attach_x, attach_y),
                        "score": score,
                        "label": label,
                    }

        assert best is not None
        self.placed.append(Rect(best["x"], best["y"], best["w"], best["h"], label))
        return best

    def verify_geometry(self) -> List[str]:
        """几何碰撞与安全区越界自检（返回缺陷列表，空列表代表 PASS）"""
        issues: List[str] = []
        for i, a in enumerate(self.placed):
            if a.x < self.safe["x0"] or a.x + a.w > self.safe["x1"] or a.y < self.safe["y0"] or a.y + a.h > self.safe["y1"]:
                issues.append(f"OUT_OF_SAFE_ZONE: {a.label} ({a.x},{a.y},{a.w},{a.h})")
            for j in range(i + 1, len(self.placed)):
                b = self.placed[j]
                if a.overlaps(b, pad=4):
                    issues.append(f"OVERLAP: {a.label} <-> {b.label}")
        return issues


def _with_alpha(rgba: Tuple[int, int, int, int], mul: float) -> Tuple[int, int, int, int]:
    return (rgba[0], rgba[1], rgba[2], max(0, min(255, int(round(rgba[3] * clamp01(mul))))))


def draw_tabular_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    x: float,
    y: float,
    font: ImageFont.FreeTypeFont,
    fill: Tuple[int, int, int, int],
    align: str = "left",
) -> float:
    """强制等宽数字槽绘制（消除 PIL 比例字体数字递增抖动）"""
    digit_w = draw.textlength("0", font=font)
    cells = []
    total_w = 0.0
    for ch in str(text):
        is_digit = "0" <= ch <= "9"
        cw = digit_w if is_digit else draw.textlength(ch, font=font)
        cells.append((ch, cw, is_digit))
        total_w += cw

    cur_x = x - total_w if align == "right" else (x - total_w * 0.5 if align == "center" else x)
    for ch, cw, is_digit in cells:
        if is_digit:
            real_w = draw.textlength(ch, font=font)
            draw.text((cur_x + (cw - real_w) * 0.5, y), ch, font=font, fill=fill)
        else:
            draw.text((cur_x, y), ch, font=font, fill=fill)
        cur_x += cw
    return total_w


def draw_orthogonal_leader(
    draw: ImageDraw.ImageDraw,
    placement: Dict,
    color: Tuple[int, int, int, int],
    progress: float = 1.0,
) -> None:
    p = ease_power2_in_out(progress)
    if p <= 0.001:
        return
    ax, ay = placement["anchor"]
    ex, ey = placement["elbow"]
    tx, ty = placement["attach"]
    d1 = math.hypot(ex - ax, ey - ay)
    d2 = math.hypot(tx - ex, ty - ey)
    total = max(1.0, d1 + d2)
    cur = total * p

    # 锚点实心圆 + 呼吸环
    r_dot = 4
    draw.ellipse((ax - r_dot, ay - r_dot, ax + r_dot, ay + r_dot), fill=_with_alpha(color, p))
    r_ring = 9 + 3 * p
    draw.ellipse((ax - r_ring, ay - r_ring, ax + r_ring, ay + r_ring), outline=_with_alpha(color, 0.45 * p), width=2)

    line_col = _with_alpha(color, 0.92)
    if cur <= d1:
        ratio = cur / d1 if d1 > 0 else 1.0
        draw.line([(ax, ay), (ax + (ex - ax) * ratio, ay + (ey - ay) * ratio)], fill=line_col, width=2)
    else:
        ratio = (cur - d1) / d2 if d2 > 0 else 1.0
        draw.line([(ax, ay), (ex, ey)], fill=line_col, width=2)
        draw.line([(ex, ey), (ex + (tx - ex) * ratio, ey + (ty - ey) * ratio)], fill=line_col, width=2)


def draw_infographic_callout(
    canvas_rgba: Image.Image,
    placement: Dict,
    eyebrow: str,
    hero: str,
    verdict: str,
    font_mono: ImageFont.FreeTypeFont,
    font_hero: ImageFont.FreeTypeFont,
    font_verdict: ImageFont.FreeTypeFont,
    accent: Tuple[int, int, int, int] = TOKENS["accent_gold"],
    progress: float = 1.0,
    glass_backdrop: bool = True,
) -> None:
    """在 RGBA 画布上绘制三层文字锚点浮窗（power3.out 阻尼入场 + 禁用 box-shadow）"""
    p = ease_power3_out(progress)
    if p <= 0.001:
        return
    slide_y = int(round((1.0 - p) * 18.0))
    x, y, w, h = placement["x"], placement["y"] + slide_y, placement["w"], placement["h"]

    overlay = Image.new("RGBA", canvas_rgba.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)

    if glass_backdrop:
        d.rectangle((x, y, x + w, y + h), fill=_with_alpha(TOKENS["surface_glass"], p), outline=_with_alpha(TOKENS["rule"], p), width=1)

    # 左侧 3px 语义色竖条
    d.rectangle((x, y, x + 3, y + h), fill=_with_alpha(accent, p))

    tx = x + 14
    ty = y + 10
    if eyebrow:
        d.text((tx, ty), eyebrow.upper(), font=font_mono, fill=_with_alpha(TOKENS["soft"], p))
        ty += 24
    if hero:
        draw_tabular_text(d, hero, tx, ty, font_hero, fill=_with_alpha(accent, p), align="left")
        ty += 52
    if verdict:
        d.text((tx, ty), verdict, font=font_verdict, fill=_with_alpha(TOKENS["ink"], p))

    canvas_rgba.alpha_composite(overlay)
