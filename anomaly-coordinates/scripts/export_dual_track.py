"""Plan A Dual-Track Exporter for 《经纬卷宗》 (S01 EP09-12 & S02 EP01-08+).

Converts an existing 1080x1920 letterboxed MP4 (which embeds a 1080x608 16:9 stage
at y=656..1264, or a 1080x720 content band) into:
  1. `*_landscape_16x9.mp4` (1920x1080 native 16:9):
     - Automatically triggers Douyin's "全屏观看" (Fullscreen) button!
     - Ideal for Douyin landscape, Bilibili, and WeChat Channels with zero edge crop.
  2. `*_vertical_safe9x16.mp4` (1080x1920 strict Douyin safe-zone):
     - Scales the active band inward to width=968px centered (56px left & right safe margin),
       preventing iPhone/Android full-screen 40-55px left/right edge cropping.

Usage:
    python anomaly-coordinates/scripts/export_dual_track.py --input anomaly-coordinates/output/s02_ep08_release_208.mp4
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

import imageio_ffmpeg


def run_ffmpeg(args: list[str]) -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    cmd = [ffmpeg, "-y", "-v", "error", *args]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed ({res.returncode}): {res.stderr.strip()}")


def export_dual_track(
    input_mp4: Path,
    crop_y: int = 656,
    crop_h: int = 608,
    include_header: bool = False,
    vertical_inset_px: int = 56,
) -> dict[str, Path]:
    if not input_mp4.is_file():
        raise FileNotFoundError(f"Input MP4 not found: {input_mp4}")

    stem = input_mp4.stem
    out_dir = input_mp4.parent
    out_landscape = out_dir / f"{stem}_landscape_16x9.mp4"
    out_vertical = out_dir / f"{stem}_vertical_safe9x16.mp4"

    # 1) Native 1920x1080 16:9 (triggers Douyin "全屏观看")
    if include_header:
        # Include eyebrow + chapter bar + 16:9 stage (y=556..1264 -> 708px tall) pillarboxed cleanly into 1920x1080
        vf_land = (
            "crop=1080:712:0:556,"
            "scale=1920:1080:force_original_aspect_ratio=decrease:flags=lanczos,"
            "pad=1920:1080:(ow-iw)/2:(oh-ih)/2:color=#05070B,setsar=1"
        )
    else:
        # Pure 16:9 map & blueprint stage (1080x608 -> 1920x1080 full-bleed)
        vf_land = f"crop=1080:{crop_h}:0:{crop_y},scale=1920:1080:flags=lanczos,setsar=1"

    run_ffmpeg([
        "-i", str(input_mp4),
        "-vf", vf_land,
        "-c:v", "libx264", "-preset", "medium", "-crf", "17",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "copy",
        str(out_landscape),
    ])

    # 2) Strict 1080x1920 vertical safe-zone (inset left/right by 56px -> 968px wide centered)
    safe_w = 1080 - vertical_inset_px * 2
    vf_vert = (
        f"scale={safe_w}:-2:flags=lanczos,"
        f"pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=#05070B,setsar=1"
    )
    run_ffmpeg([
        "-i", str(input_mp4),
        "-vf", vf_vert,
        "-c:v", "libx264", "-preset", "medium", "-crf", "17",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "copy",
        str(out_vertical),
    ])

    return {"landscape_16x9": out_landscape, "vertical_safe9x16": out_vertical}


def main() -> None:
    parser = argparse.ArgumentParser(description="Export Plan A dual-track MP4s (1920x1080 + safe 1080x1920)")
    parser.add_argument("--input", required=True, help="Source 1080x1920 MP4 path")
    parser.add_argument("--crop-y", type=int, default=656, help="Top Y of 16:9 stage in 1080x1920 (default 656)")
    parser.add_argument("--crop-h", type=int, default=608, help="Height of 16:9 stage (default 608)")
    parser.add_argument("--include-header", action="store_true", help="Include chapter bar inside 1920x1080 frame")
    parser.add_argument("--inset", type=int, default=56, help="Left/right safe padding for 9:16 vertical")
    args = parser.parse_args()

    res = export_dual_track(
        Path(args.input),
        crop_y=args.crop_y,
        crop_h=args.crop_h,
        include_header=args.include_header,
        vertical_inset_px=args.inset,
    )
    for k, v in res.items():
        mb = v.stat().st_size / (1024 * 1024)
        print(f"[OK] {k}: {v} ({mb:.2f} MB)")


if __name__ == "__main__":
    main()
