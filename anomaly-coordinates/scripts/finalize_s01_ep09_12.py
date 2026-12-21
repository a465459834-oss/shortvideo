"""Export Plan A dual-track MP4s for S01 EP09-EP12 and keep output/ spotless."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"

PUB_S01_16X9 = OUT / "01_发布成品_PublishReady" / "S01_第一季" / "16x9_横屏全屏_抖音B站视频号"
PUB_S01_9X16 = OUT / "01_发布成品_PublishReady" / "S01_第一季" / "9x16_竖屏安全区_防左右裁切"
REL_S01 = OUT / "02_历代正式版留存_Releases" / "S01"
CACHE_DIR = OUT / "03_构建缓存与草稿_BuildCache"

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

S01_TARGETS = [
    ("ep09_khian_sea_v4_release.mp4", "S01_EP09_费城毒灰船"),
    ("ep10_centralia_v4_release.mp4", "S01_EP10_森特勒利亚地下煤火"),
    ("ep11_baarle_nassau_v4_release.mp4", "S01_EP11_巴勒纳绍飞地"),
    ("ep12_aral_sea_v4_release.mp4", "S01_EP12_中亚咸海消失与重生"),
]


def run_ffmpeg(args: list[str]) -> None:
    res = subprocess.run([FFMPEG, "-y", "-v", "error", *args], capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed ({res.returncode}): {res.stderr.strip()}")


def main() -> None:
    for d in (PUB_S01_16X9, PUB_S01_9X16, REL_S01, CACHE_DIR):
        d.mkdir(parents=True, exist_ok=True)

    # Remove older standalone S01_EP09_费城毒灰船_9x16_safe.mp4 at S01_第一季 root so all S01 EP09-12 share the exact same subfolder layout
    old_ep09 = OUT / "01_发布成品_PublishReady" / "S01_第一季" / "S01_EP09_费城毒灰船_9x16_safe.mp4"
    old_ep09.unlink(missing_ok=True)

    for src_name, cn_base in S01_TARGETS:
        src = OUT / src_name
        if not src.is_file():
            src = REL_S01 / src_name
        if not src.is_file():
            raise FileNotFoundError(f"Missing rendered MP4: {src_name}")

        dst_16x9 = PUB_S01_16X9 / f"{cn_base}_16x9.mp4"
        dst_9x16 = PUB_S01_9X16 / f"{cn_base}_9x16_safe.mp4"

        # 1) Native 1920x1080 16:9 (crops 1080x608 active stage at y=656)
        run_ffmpeg([
            "-i", str(src),
            "-vf", "crop=1080:608:0:656,scale=1920:1080:flags=lanczos,setsar=1",
            "-c:v", "libx264", "-preset", "fast", "-crf", "17",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-c:a", "copy",
            str(dst_16x9),
        ])
        print(f"[OK 16:9 FULL] {dst_16x9.name} ({dst_16x9.stat().st_size / 1048576:.1f} MB)", flush=True)

        # 2) Strict 1080x1920 safe 9:16 (56px left/right inset -> 968px wide centered)
        run_ffmpeg([
            "-i", str(src),
            "-vf", "scale=968:-2:flags=lanczos,pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=#05070B,setsar=1",
            "-c:v", "libx264", "-preset", "fast", "-crf", "17",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            "-c:a", "copy",
            str(dst_9x16),
        ])
        print(f"[OK 9:16 SAFE] {dst_9x16.name} ({dst_9x16.stat().st_size / 1048576:.1f} MB)", flush=True)

    # Keep output/ spotless (move new release MP4s -> 02_历代正式版留存_Releases/S01, build dirs -> 03_构建缓存与草稿_BuildCache)
    keep_top = {"01_发布成品_PublishReady", "02_历代正式版留存_Releases", "03_构建缓存与草稿_BuildCache"}
    for item in list(OUT.iterdir()):
        if item.name in keep_top:
            continue
        if item.is_dir():
            dst = CACHE_DIR / item.name
            if dst.exists():
                shutil.rmtree(dst, ignore_errors=True)
            shutil.move(str(item), str(dst))
        else:
            dst = REL_S01 / item.name
            if dst.exists():
                dst.unlink()
            shutil.move(str(item), str(dst))

    # Verify all 8 S01 EP09-12 publish-ready MP4s
    print("\n=== VERIFYING S01 EP09-12 PUBLISH-READY MP4s ===", flush=True)
    for pf in sorted((OUT / "01_发布成品_PublishReady" / "S01_第一季").rglob("*.mp4")):
        r = subprocess.run([FFMPEG, "-v", "error", "-i", str(pf), "-f", "null", "-"], capture_output=True, text=True)
        mb = pf.stat().st_size / 1048576
        if r.returncode != 0 or r.stderr.strip():
            raise RuntimeError(f"Decode failed for {pf}: {r.stderr}")
        print(f"  [OK] {pf.relative_to(OUT)} ({mb:.1f} MB)", flush=True)
    print("S01_EP09_12_ALL_DONE", flush=True)


if __name__ == "__main__":
    main()
