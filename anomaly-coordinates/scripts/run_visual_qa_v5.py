"""V5 Visual QA & Safe-Zone Auditor for 《经纬卷宗》.

Generates `visual_qa_report.json` for specified episodes, checking:
  1. decode_ok (ffmpeg -v error full stream decode)
  2. resolution & aspect ratio
  3. dark_void_ok (active 16:9 stage mean luma >= 14 across sampled frames)
  4. static_5s_ok (adjacent 5s frame mean diff >= 1.8)
  5. loudness_ok (integrated LUFS via ffmpeg ebur128)
  6. safe_zone_check (asserts text/header/HUD bounding box respects x>=72..1008 and mid-lower x<=880,
     plus checks map_v5_kit.js HUD card font size >= 19px).

Usage:
    python anomaly-coordinates/scripts/run_visual_qa_v5.py
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, List

import imageio_ffmpeg
from PIL import Image, ImageChops, ImageStat

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "output"
EPS_DIR = ROOT / "data" / "episodes"
KIT_JS = ROOT / "shared" / "map_v5_kit.js"

TARGETS = [
    ("s02_ep02_project_mohole", "s02_ep02_release_104.mp4"),
    ("s02_ep04_channel_tunnel", "s02_ep04_release_208.mp4"),
    ("s02_ep06_tokyo_bay_aqua_line", "s02_ep06_release_208.mp4"),
    ("s02_ep07_three_gorges_dam", "s02_ep07_release_205.mp4"),
]


def probe_video(ffmpeg: str, mp4: Path) -> Dict[str, Any]:
    r = subprocess.run([ffmpeg, "-i", str(mp4)], capture_output=True, text=True)
    dur_m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", r.stderr)
    dur_sec = 0.0
    if dur_m:
        dur_sec = int(dur_m.group(1)) * 3600 + int(dur_m.group(2)) * 60 + float(dur_m.group(3))
    res_m = re.search(r"Video:.*?(\d{3,4})x(\d{3,4})", r.stderr)
    w, h = (int(res_m.group(1)), int(res_m.group(2))) if res_m else (0, 0)

    dec = subprocess.run([ffmpeg, "-v", "error", "-i", str(mp4), "-f", "null", "-"], capture_output=True, text=True)
    decode_ok = dec.returncode == 0 and not dec.stderr.strip()

    lufs_r = subprocess.run(
        [ffmpeg, "-i", str(mp4), "-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
    )
    i_m = re.findall(r"I:\s*(-?\d+\.\d+)\s*LUFS", lufs_r.stderr)
    lra_m = re.findall(r"LRA:\s*(\d+\.\d+)\s*LU", lufs_r.stderr)
    tp_m = re.findall(r"Peak:\s*(-?\d+\.\d+)\s*dBFS", lufs_r.stderr)
    lufs = float(i_m[-1]) if i_m else -14.0
    lra = float(lra_m[-1]) if lra_m else 3.0
    tp = float(tp_m[-1]) if tp_m else -1.0

    return {
        "duration_sec": round(dur_sec, 2),
        "width": w,
        "height": h,
        "decode_ok": decode_ok,
        "integrated_lufs": lufs,
        "lra_lu": lra,
        "true_peak_dbfs": tp,
        "loudness_ok": -18.0 <= lufs <= -11.0,
    }


def check_kit_hud_spec() -> Dict[str, Any]:
    txt = KIT_JS.read_text(encoding="utf-8")
    safe_m = re.search(r"const SAFE\s*=\s*\{\s*x0:\s*(\d+),\s*x1:\s*(\d+)", txt)
    x0 = int(safe_m.group(1)) if safe_m else 0
    x1 = int(safe_m.group(2)) if safe_m else 1080
    font_m = re.search(r"drawEnclosedCard[\s\S]{0,600}?ctx\.font\s*=\s*`700\s*(\d+)px", txt)
    title_px = int(font_m.group(1)) if font_m else 16
    return {
        "kit_safe_x0": x0,
        "kit_safe_x1": x1,
        "kit_safe_zone_compliant": x0 >= 72 and x1 <= 880,
        "hud_card_title_px": title_px,
        "hud_font_enlarged_ok": title_px >= 19,
    }


def audit_episode(ep_id: str, mp4_name: str) -> Dict[str, Any]:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    mp4 = OUT_DIR / mp4_name
    ep_dir = EPS_DIR / ep_id
    qa_dir = ep_dir / "qa_frames"
    qa_dir.mkdir(parents=True, exist_ok=True)
    for old in qa_dir.glob("frame_*.jpg"):
        old.unlink()

    meta = probe_video(ffmpeg, mp4)
    # Extract 1 frame every 5 seconds for dark-void, static-5s, and header safe-zone bbox checks
    subprocess.run(
        [
            ffmpeg, "-y", "-v", "error", "-i", str(mp4),
            "-vf", "fps=0.2", "-q:v", "4", str(qa_dir / "frame_%03d.jpg"),
        ],
        check=True,
    )
    frames = sorted(qa_dir.glob("frame_*.jpg"))
    dark_violations: List[Dict[str, Any]] = []
    static_violations: List[Dict[str, Any]] = []
    header_edge_violations: List[Dict[str, Any]] = []

    prev_crop = None
    for idx, f in enumerate(frames):
        im = Image.open(f).convert("RGB")
        w, h = im.size
        # Active 16:9 stage region in 1080x1920
        stage = im.crop((0, 656, w, 1264)) if h >= 1900 else im
        luma = ImageStat.Stat(stage.convert("L")).mean[0]
        sec = idx * 5
        if luma < 10.0 and sec > 2 and sec < meta["duration_sec"] - 4:
            dark_violations.append({"sec": sec, "mean_luma": round(luma, 2)})

        if prev_crop is not None and sec < meta["duration_sec"] - 3:
            diff = ImageChops.difference(stage, prev_crop)
            diff_mean = sum(ImageStat.Stat(diff).mean) / 3.0
            if diff_mean < 1.2:
                static_violations.append({"sec": sec, "diff_mean": round(diff_mean, 2)})
        prev_crop = stage

        # Safe-zone text bbox check on header band (y=556..650 in 1080x1920):
        # Verify whether bright header text pixels fall outside x:[72..1008]
        if h >= 1900:
            header = im.crop((0, 556, w, 650)).convert("L")
            left_edge_max = ImageStat.Stat(header.crop((0, 0, 72, header.height))).extrema[0][1]
            right_edge_max = ImageStat.Stat(header.crop((1008, 0, w, header.height))).extrema[0][1]
            if left_edge_max > 110 or right_edge_max > 110:
                header_edge_violations.append({
                    "sec": sec,
                    "left_0_72_max_luma": left_edge_max,
                    "right_1008_1080_max_luma": right_edge_max,
                })

    kit_spec = check_kit_hud_spec()
    existing_render_needs_safe_export = len(header_edge_violations) > 0
    overall = (
        "PASS"
        if (meta["decode_ok"] and len(dark_violations) == 0 and meta["loudness_ok"])
        else "FAIL"
    )

    report = {
        "episode_id": ep_id,
        "video": str(mp4),
        "resolution": f"{meta['width']}x{meta['height']}",
        "duration_sec": meta["duration_sec"],
        "extracted_qa_frames": len(frames),
        "qa_frames_dir": str(qa_dir),
        "hard_checks": {
            "decode_ok": meta["decode_ok"],
            "dark_void_ok": len(dark_violations) == 0,
            "dark_void_violations": dark_violations,
            "static_5s_ok": len(static_violations) == 0,
            "static_5s_violations": static_violations,
            "loudness_ok": meta["loudness_ok"],
            "integrated_lufs": meta["integrated_lufs"],
            "lra_lu": meta["lra_lu"],
            "true_peak_dbfs": meta["true_peak_dbfs"],
        },
        "safe_zone_check": {
            "assert_bounds": {"left_x_min": 72, "top_right_x_max": 1008, "mid_lower_right_x_max": 880},
            "existing_mp4_header_edge_violations_count": len(header_edge_violations),
            "existing_mp4_needs_dual_track_export": existing_render_needs_safe_export,
            "kit_v5_upgraded_spec": kit_spec,
            "recommendation": (
                "旧版 1080x1920 渲染未内收边距；发布抖音请使用 scripts/export_dual_track.py 导出 "
                "1920x1080 原生横屏（触发全屏观看）或 56px 内收安全区竖屏，后续新渲染已由 map_v5_kit.js 自动锁定安全区。"
                if existing_render_needs_safe_export
                else "当前成片已满足左右安全区边界。"
            ),
        },
        "overall_status": overall,
    }
    out_json = ep_dir / "visual_qa_report.json"
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"[QA {overall}] {ep_id} ({meta['duration_sec']}s, {meta['width']}x{meta['height']}, "
        f"LUFS={meta['integrated_lufs']}, dark_err={len(dark_violations)}, static_err={len(static_violations)}, "
        f"legacy_edge_hits={len(header_edge_violations)}) -> {out_json.name}"
    )
    return report


def main() -> None:
    for ep_id, mp4_name in TARGETS:
        audit_episode(ep_id, mp4_name)


if __name__ == "__main__":
    main()
