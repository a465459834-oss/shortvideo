"""Batch export Plan A dual-track safe MP4s (S01 EP09 & S02 EP01-EP08) and organize output/.

Produces a clean 3-folder structure under `anomaly-coordinates/output/`:
  - 01_发布成品_PublishReady/
      ├── S01_第一季/
      └── S02_第二季/
          ├── 16x9_横屏全屏_抖音B站视频号/   (1920x1080 native 16:9, triggers Douyin "全屏观看")
          └── 9x16_竖屏安全区_防左右裁切/    (1080x1920 with 56px left/right inset)
  - 02_历代正式版留存_Releases/ (S01/ and S02/ historical MP4 & PNG releases preserved intact)
  - 03_构建缓存与草稿_BuildCache/ (build folders, shots, plates, jianying_drafts)
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"

PUB_S01 = OUT / "01_发布成品_PublishReady" / "S01_第一季"
PUB_S02_16X9 = OUT / "01_发布成品_PublishReady" / "S02_第二季" / "16x9_横屏全屏_抖音B站视频号"
PUB_S02_9X16 = OUT / "01_发布成品_PublishReady" / "S02_第二季" / "9x16_竖屏安全区_防左右裁切"
REL_S01 = OUT / "02_历代正式版留存_Releases" / "S01"
REL_S02 = OUT / "02_历代正式版留存_Releases" / "S02"
CACHE_DIR = OUT / "03_构建缓存与草稿_BuildCache"

S02_EPISODES = [
    ("s02_ep01_release_103.mp4", "S02_EP01_科拉超深钻孔"),
    ("s02_ep02_release_104.mp4", "S02_EP02_莫霍计划"),
    ("s02_ep03_release_203.mp4", "S02_EP03_深海钻探计划"),
    ("s02_ep04_release_208.mp4", "S02_EP04_英法海底隧道"),
    ("s02_ep05_release_208.mp4", "S02_EP05_青函隧道"),
    ("s02_ep06_release_208.mp4", "S02_EP06_东京湾跨海公路"),
    ("s02_ep07_release_205.mp4", "S02_EP07_三峡大坝"),
    ("s02_ep08_release_208.mp4", "S02_EP08_伊泰普大坝"),
]

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def run_ffmpeg(args: list[str]) -> None:
    cmd = [FFMPEG, "-y", "-v", "error", *args]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"ffmpeg failed ({res.returncode}): {res.stderr.strip()}")


def find_source(filename: str) -> Path:
    for cand in (OUT / filename, REL_S01 / filename, REL_S02 / filename):
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"Source MP4 not found: {filename}")


def export_vertical_safe(src: Path, dst: Path, inset_px: int = 56) -> None:
    if dst.is_file() and dst.stat().st_size > 1_000_000:
        print(f"[SKIP] exists: {dst.name}", flush=True)
        return
    safe_w = 1080 - inset_px * 2  # 968px
    vf = (
        f"scale={safe_w}:-2:flags=lanczos,"
        "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=#05070B,setsar=1"
    )
    run_ffmpeg([
        "-i", str(src),
        "-vf", vf,
        "-c:v", "libx264", "-preset", "fast", "-crf", "17",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "copy",
        str(dst),
    ])
    print(f"[OK 9:16 SAFE] {dst.name} ({dst.stat().st_size / 1048576:.1f} MB)", flush=True)


def export_landscape_16x9(src: Path, dst: Path, crop_y: int = 656, crop_h: int = 608) -> None:
    if dst.is_file() and dst.stat().st_size > 1_000_000:
        print(f"[SKIP] exists: {dst.name}", flush=True)
        return
    vf = f"crop=1080:{crop_h}:0:{crop_y},scale=1920:1080:flags=lanczos,setsar=1"
    run_ffmpeg([
        "-i", str(src),
        "-vf", vf,
        "-c:v", "libx264", "-preset", "fast", "-crf", "17",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        "-c:a", "copy",
        str(dst),
    ])
    print(f"[OK 16:9 FULL] {dst.name} ({dst.stat().st_size / 1048576:.1f} MB)", flush=True)


def organize_legacy_output() -> None:
    for d in (PUB_S01, PUB_S02_16X9, PUB_S02_9X16, REL_S01, REL_S02, CACHE_DIR):
        d.mkdir(parents=True, exist_ok=True)

    keep_top = {
        "01_发布成品_PublishReady",
        "02_历代正式版留存_Releases",
        "03_构建缓存与草稿_BuildCache",
    }
    moved_rel = 0
    moved_cache = 0
    for item in list(OUT.iterdir()):
        if item.name in keep_top:
            continue
        if item.is_dir():
            target = CACHE_DIR / item.name
            if not target.exists():
                shutil.move(str(item), str(target))
                moved_cache += 1
        else:
            # Remove already-copied temp EP08 dual-track files from top-level if duplicated
            if item.name in (
                "s02_ep08_release_208_landscape_16x9.mp4",
                "s02_ep08_release_208_vertical_safe9x16.mp4",
            ):
                item.unlink(missing_ok=True)
                continue
            dest_dir = REL_S02 if item.name.lower().startswith("s02_") else REL_S01
            target = dest_dir / item.name
            if not target.exists():
                shutil.move(str(item), str(target))
                moved_rel += 1
    print(f"[ORGANIZE] Moved {moved_rel} historical release files -> 02_历代正式版留存_Releases/, {moved_cache} cache dirs -> 03_构建缓存与草稿_BuildCache/", flush=True)


def main() -> None:
    for d in (PUB_S01, PUB_S02_16X9, PUB_S02_9X16, REL_S01, REL_S02, CACHE_DIR):
        d.mkdir(parents=True, exist_ok=True)

    # 1) Reuse already-exported S02 EP08 dual-track files if present
    ep08_land_pre = OUT / "s02_ep08_release_208_landscape_16x9.mp4"
    ep08_vert_pre = OUT / "s02_ep08_release_208_vertical_safe9x16.mp4"
    ep08_land_dst = PUB_S02_16X9 / "S02_EP08_伊泰普大坝_16x9.mp4"
    ep08_vert_dst = PUB_S02_9X16 / "S02_EP08_伊泰普大坝_9x16_safe.mp4"
    if ep08_land_pre.is_file() and not ep08_land_dst.is_file():
        shutil.copy2(ep08_land_pre, ep08_land_dst)
        print(f"[REUSED] {ep08_land_dst.name}", flush=True)
    if ep08_vert_pre.is_file() and not ep08_vert_dst.is_file():
        shutil.copy2(ep08_vert_pre, ep08_vert_dst)
        print(f"[REUSED] {ep08_vert_dst.name}", flush=True)

    # 2) Export S01 EP09 (full-frame 9:16 -> 56px left/right safe-zone vertical)
    ep09_src = find_source("ep09_khian_sea_v1.mp4")
    export_vertical_safe(ep09_src, PUB_S01 / "S01_EP09_费城毒灰船_9x16_safe.mp4", inset_px=56)

    # 3) Export S02 EP01-EP08 dual-track (1920x1080 native 16:9 + 1080x1920 56px-inset safe 9:16)
    for src_name, cn_base in S02_EPISODES:
        src = find_source(src_name)
        export_landscape_16x9(src, PUB_S02_16X9 / f"{cn_base}_16x9.mp4")
        export_vertical_safe(src, PUB_S02_9X16 / f"{cn_base}_9x16_safe.mp4", inset_px=56)

    # 4) Organize output/ cleanly
    organize_legacy_output()

    # 5) Verify every exported MP4 in 01_发布成品_PublishReady
    pub_files = sorted((OUT / "01_发布成品_PublishReady").rglob("*.mp4"))
    print(f"\n=== VERIFYING {len(pub_files)} PUBLISH-READY MP4s ===", flush=True)
    for pf in pub_files:
        r = subprocess.run([FFMPEG, "-v", "error", "-i", str(pf), "-f", "null", "-"], capture_output=True, text=True)
        mb = pf.stat().st_size / 1048576
        status = "OK" if (r.returncode == 0 and not r.stderr.strip()) else f"ERR({r.returncode})"
        print(f"  [{status}] {pf.relative_to(OUT)} ({mb:.1f} MB)", flush=True)
        if status != "OK":
            raise RuntimeError(f"Verification failed for {pf}: {r.stderr}")
    print("ALL_DONE_CLEAN", flush=True)


if __name__ == "__main__":
    main()
