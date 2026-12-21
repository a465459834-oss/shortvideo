"""Unified 3:4 cover spec & 3-line social copy generator for 《经纬卷宗 · 时空多米诺》."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

COVER_PALETTES: Dict[str, Dict[str, str]] = {
    "海洋/深潜/跨海": {
        "name": "海洋冷蓝",
        "bg_hex": "#07182B",
        "accent_hex": "#38BDF8",
        "badge_red": "#D92D20",
        "text_hex": "#F8FAFC",
    },
    "灾害/干涸/爆炸": {
        "name": "沙黄暗红",
        "bg_hex": "#1F120D",
        "accent_hex": "#EAB308",
        "badge_red": "#B91C1C",
        "text_hex": "#FEF3C7",
    },
    "边境/档案/冷战": {
        "name": "复古灰白",
        "bg_hex": "#16191D",
        "accent_hex": "#CBD5E1",
        "badge_red": "#991B1B",
        "text_hex": "#F1F5F9",
    },
}


@dataclass
class CoverSpec:
    domino_no: str
    hook_title: str
    red_badge_stat: str
    theme: str
    width: int = 1080
    height: int = 1440  # 3:4 vertical cover

    def to_dict(self) -> Dict[str, object]:
        palette = COVER_PALETTES.get(self.theme, COVER_PALETTES["海洋/深潜/跨海"])
        return {
            "aspect_ratio": "3:4",
            "resolution": f"{self.width}x{self.height}",
            "top_eyebrow": f"经纬卷宗 · 时空多米诺 {self.domino_no}",
            "main_hook_white": self.hook_title,
            "red_badge_subtitle": self.red_badge_stat,
            "palette": palette,
        }


def build_three_line_copy(
    domino_no: str,
    hook_question: str,
    coord_text: str,
    season_no: int,
    ep_no: int,
    closing_sentence: str,
    vertical_tag: str,
) -> str:
    """Strictly enforce the 3-line unified caption format."""
    vtag = vertical_tag.lstrip("#").strip() or "超级工程"
    line1 = f"【时空多米诺 {domino_no}】{hook_question.strip()}"
    line2 = f"📍 坐标 {coord_text.strip()}"
    line3 = (
        f"《经纬卷宗》第{season_no}季第{ep_no}期，{closing_sentence.strip().rstrip('。')}。"
        f" #经纬卷宗 #时空多米诺 #真实事件 #{vtag} #冷知识"
    )
    return "\n".join([line1, line2, line3])
