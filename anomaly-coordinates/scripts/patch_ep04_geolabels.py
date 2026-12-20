#!/usr/bin/env python3
"""Add big bold cartographic UK / France / Dover Strait labels to EP.04 live map scenes."""
import re
from pathlib import Path

EP = Path(__file__).resolve().parent.parent / "data" / "episodes" / "s02_ep04_channel_tunnel"

STRAIT_LABELS = """        // Bold cartographic landmass & strait labels
        const _pUK = map.project([0.92, 51.15]), _pFR = map.project([2.06, 50.80]), _pST = map.project([1.44, 50.84]);
        kit.drawGeoLabel(_pUK.x, _pUK.y, "英 国", "UNITED KINGDOM", { size: 34, accent: COLORS.oceanBlue });
        kit.drawGeoLabel(_pFR.x, _pFR.y, "法 国", "FRANCE", { size: 34, accent: COLORS.gold });
        kit.drawGeoLabel(_pST.x, _pST.y, "多佛尔海峡", "DOVER STRAIT · 英吉利海峡", { isWater: true, size: 25, angle: -0.34 });
"""

WIDE_LABELS = """        // Bold cartographic landmass & strait labels (wide view)
        const _pUK = map.project([-0.85, 51.45]), _pFR = map.project([2.55, 49.45]), _pST = map.project([0.35, 50.28]);
        kit.drawGeoLabel(_pUK.x, _pUK.y, "英 国", "UNITED KINGDOM", { size: 34, accent: COLORS.oceanBlue });
        kit.drawGeoLabel(_pFR.x, _pFR.y, "法 国", "FRANCE", { size: 34, accent: COLORS.gold });
        kit.drawGeoLabel(_pST.x, _pST.y, "英吉利海峡", "ENGLISH CHANNEL", { isWater: true, size: 26, angle: -0.22 });
"""

for fname, snippet in [
    ("map_v5_s01.html", STRAIT_LABELS),
    ("map_v5_s02.html", STRAIT_LABELS),
    ("map_v5_s03.html", STRAIT_LABELS),
    ("map_v5_s14.html", STRAIT_LABELS),
    ("map_v5_s18.html", WIDE_LABELS),
]:
    p = EP / fname
    html = p.read_text(encoding="utf-8")
    if "kit.drawGeoLabel" in html:
        print(f"[SKIP] {fname} already patched")
        continue
    html_new, n = re.subn(
        r"(draw\(t,\s*\{[^}]*\}\)\s*\{\s*\n)",
        lambda m: m.group(1) + snippet,
        html,
        count=1,
    )
    if n != 1:
        raise RuntimeError(f"Failed to patch {fname}")
    p.write_text(html_new, encoding="utf-8")
    print(f"[PATCHED] {fname}")
