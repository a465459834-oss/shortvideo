#!/usr/bin/env python3
"""成片预检（Domino-Gate 之前的快速自查，不替代 STRICT 质检）。

检查：文件存在、时长≈178.05s、分辨率、60fps CFR、响度（loudnorm 测量）。
用法：python qa/qa_check.py [成片路径...]（默认查 output/ 双轨）
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPECT = {
    "S02_EP01_科拉超深钻孔_9x16_safe.mp4": (1080, 1920),
    "S02_EP01_科拉超深钻孔_16x9.mp4": (1920, 1080),
}
TOTAL_SEC = 178.05


def ffmpeg_exe():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


FFMPEG = ffmpeg_exe()


def check(path: Path):
    print(f"\n== {path.name} ==")
    if not path.exists():
        print("  [FAIL] 文件不存在")
        return False
    info = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True).stderr
    ok = True
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", info)
    dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3)) if m else 0
    good = abs(dur - TOTAL_SEC) <= 0.6
    ok &= good
    print(f"  时长 {dur:.2f}s（目标 {TOTAL_SEC}±0.6）{'OK' if good else 'FAIL'}")
    m = re.search(r"Video:.*?(\d{3,4})x(\d{3,4}).*?([\d.]+) fps", info)
    if m:
        w, h, fps = int(m.group(1)), int(m.group(2)), float(m.group(3))
        exp = EXPECT.get(path.name)
        good = (exp is None or (w, h) == exp) and abs(fps - 60) < 0.1
        ok &= good
        print(f"  画幅 {w}x{h} · {fps}fps {'OK' if good else 'FAIL'}")
    else:
        ok = False
        print("  [FAIL] 未解析到视频流")
    # 响度测量（loudnorm print_format=json 输出到 stderr）
    r = subprocess.run([FFMPEG, "-i", str(path), "-vn",
                        "-af", "loudnorm=I=-14:TP=-1.0:LRA=7:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True)
    m = re.search(r'"input_i"\s*:\s*"(-?[\d.]+)"', r.stderr)
    m2 = re.search(r'"input_tp"\s*:\s*"(-?[\d.]+)"', r.stderr)
    if m:
        lufs, tp = float(m.group(1)), float(m2.group(1)) if m2 else 0
        good = abs(lufs + 14) <= 1.0 and tp <= -0.9
        ok &= good
        print(f"  响度 I={lufs} LUFS · TP={tp} dBTP（目标 -14±1 / ≤-1.0）{'OK' if good else 'FAIL'}")
    else:
        print("  [WARN] 响度未测出，请用 Domino-Gate 复核")
    print(f"  => {'预检通过' if ok else '预检未通过'}")
    return ok


def main():
    paths = [Path(p) for p in sys.argv[1:]] or [ROOT / "output" / n for n in EXPECT]
    results = [check(p) for p in paths]
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
