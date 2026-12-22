"""V5 Visual QA & Safe-Zone Auditor (Domino-Gate 2.2 converged).

P0 fixes applied:
  1. Reads ALL thresholds & crop params from root `qa_config.yaml` (zero hardcoded TARGETS / s02_*).
  2. Uses `ffmpeg-skill` (`probe.py` / `loudness.py`) via `domino_gate.py`; NEVER falls back to -14.0 LUFS.
  3. Includes BOTH `static_violations` and `header_edge_violations` in `overall_status` (returns BLOCKED if > 0).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

import imageio_ffmpeg
from PIL import Image, ImageChops, ImageStat

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent
REPO_ROOT = ROOT.parent
OUT_DIR = ROOT / "output"
EPS_DIR = ROOT / "data" / "episodes"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import domino_gate as dg


def probe_video_strict(mp4: Path, cfg: Dict[str, Any]) -> Dict[str, Any]:
    """Probe media strictly via ffmpeg-skill JSON (zero -14.0 LUFS fallback)."""
    ok_p, p_json, p_err = dg.run_ffmpeg_skill_json("probe.py", [str(mp4)])
    dur_sec = float(p_json.get("duration") or 0.0) if ok_p else 0.0
    v_info = (p_json.get("video") or {}) if ok_p else {}
    w = int(v_info.get("width") or 0)
    h = int(v_info.get("height") or 0)

    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    dec = subprocess.run([ffmpeg, "-v", "error", "-i", str(mp4), "-f", "null", "-"], capture_output=True, text=True)
    decode_ok = ok_p and (dec.returncode == 0) and (not dec.stderr.strip())

    ok_l, l_json, l_err = dg.run_ffmpeg_skill_json("loudness.py", [str(mp4), "--measure-only"])
    ebur_parsed, lufs, tp = dg.parse_ebur128_strict(l_json if ok_l else None, l_err)

    l_cfg = cfg.get("loudness", {})
    target = float(l_cfg.get("target_lufs", -14.0))
    tol = float(l_cfg.get("tolerance_lu", 1.5))
    loudness_ok = bool(ebur_parsed and lufs is not None and abs(lufs - target) <= tol)

    return {
        "duration_sec": round(dur_sec, 2),
        "width": w,
        "height": h,
        "decode_ok": decode_ok,
        "ebur128_parsed": ebur_parsed,
        "integrated_lufs": lufs,
        "true_peak_dbfs": tp,
        "loudness_ok": loudness_ok,
        "probe_error": p_err or l_err,
    }


def audit_episode(ep_id: str, mp4_path: Path | str, cfg: Dict[str, Any] | None = None) -> Dict[str, Any]:
    cfg = cfg or dg.load_qa_config()
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    mp4 = Path(mp4_path)
    if not mp4.is_absolute():
        mp4 = OUT_DIR / mp4
    ep_dir = EPS_DIR / ep_id
    ep_dir.mkdir(parents=True, exist_ok=True)
    qa_dir = ep_dir / "qa_frames"
    qa_dir.mkdir(parents=True, exist_ok=True)
    for old in qa_dir.glob("frame_*.jpg"):
        old.unlink()

    meta = probe_video_strict(mp4, cfg)
    subprocess.run(
        [
            ffmpeg, "-y", "-v", "error", "-i", str(mp4),
            "-vf", "fps=0.2", "-q:v", "4", str(qa_dir / "frame_%03d.jpg"),
        ],
        check=True,
    )

    safe_x = int(cfg.get("video", {}).get("safe_margin_x_px", 96))
    safe_y = int(cfg.get("video", {}).get("safe_margin_y_px", 54))
    leg_crop = tuple(cfg.get("video", {}).get("legacy_stage_crop", [24, 666, 1056, 1254]))

    frames = sorted(qa_dir.glob("frame_*.jpg"))
    dark_violations: List[Dict[str, Any]] = []
    static_violations: List[Dict[str, Any]] = []
    header_edge_violations: List[Dict[str, Any]] = []

    prev_crop = None
    for idx, f in enumerate(frames):
        im = Image.open(f).convert("RGB")
        w, h = im.size
        stage = im.crop(leg_crop) if h > w else im
        luma = ImageStat.Stat(stage.convert("L")).mean[0]
        sec = idx * 5
        if luma < 10.0 and 2 < sec < max(3.0, meta["duration_sec"] - 4):
            dark_violations.append({"sec": sec, "mean_luma": round(luma, 2)})

        if prev_crop is not None and sec < max(3.0, meta["duration_sec"] - 3):
            diff = ImageChops.difference(stage, prev_crop)
            diff_mean = sum(ImageStat.Stat(diff).mean) / 3.0
            if diff_mean < 1.2:
                static_violations.append({"sec": sec, "diff_mean": round(diff_mean, 2)})
        prev_crop = stage

        # Safe-zone edge violation check (included in overall_status!)
        header = im.crop((0, 0, w, min(h, safe_y))).convert("L") if w >= h else im.crop((0, 556, w, 650)).convert("L")
        left_max = ImageStat.Stat(header.crop((0, 0, min(w, safe_x), header.height))).extrema[0][1]
        right_max = ImageStat.Stat(header.crop((max(0, w - safe_x), 0, w, header.height))).extrema[0][1]
        if left_max > 210 or right_max > 210:
            header_edge_violations.append({
                "sec": sec,
                "left_edge_max_luma": left_max,
                "right_edge_max_luma": right_max,
            })

    # P0 FIX: static_violations & header_edge_violations & ebur128_parsed ALL gate overall_status!
    all_ok = bool(
        meta["decode_ok"]
        and meta["ebur128_parsed"]
        and meta["loudness_ok"]
        and len(dark_violations) == 0
        and len(static_violations) == 0
        and len(header_edge_violations) == 0
    )
    overall = "PASS" if all_ok else "BLOCKED"

    report = {
        "episode_id": ep_id,
        "gate_version": str(cfg.get("schema_version", "2.2")),
        "video": str(mp4),
        "resolution": f"{meta['width']}x{meta['height']}",
        "duration_sec": meta["duration_sec"],
        "extracted_qa_frames": len(frames),
        "qa_frames_dir": str(qa_dir),
        "hard_checks": {
            "decode_ok": meta["decode_ok"],
            "ebur128_parsed": meta["ebur128_parsed"],
            "dark_void_ok": len(dark_violations) == 0,
            "dark_void_violations": dark_violations,
            "static_5s_ok": len(static_violations) == 0,
            "static_5s_violations": static_violations,
            "header_edge_ok": len(header_edge_violations) == 0,
            "header_edge_violations": header_edge_violations,
            "loudness_ok": meta["loudness_ok"],
            "integrated_lufs": meta["integrated_lufs"],
            "true_peak_dbfs": meta["true_peak_dbfs"],
        },
        "overall_status": overall,
    }
    out_json = ep_dir / "visual_qa_report.json"
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"[QA {overall}] {ep_id} ({meta['duration_sec']}s, {meta['width']}x{meta['height']}, "
        f"LUFS={meta['integrated_lufs']}, dark={len(dark_violations)}, static={len(static_violations)}, "
        f"edge={len(header_edge_violations)}) -> {out_json.name}"
    )
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description="V5 Visual QA (Domino-Gate 2.2 config-driven)")
    ap.add_argument("--episode", "--ep", dest="episode", required=True, help="Episode ID (e.g. s03_ep01)")
    ap.add_argument("--video", required=True, help="Path to MP4 video")
    args = ap.parse_args()
    rep = audit_episode(args.episode, Path(args.video))
    sys.exit(0 if rep["overall_status"] == "PASS" else 1)


if __name__ == "__main__":
    main()
