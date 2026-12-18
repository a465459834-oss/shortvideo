#!/usr/bin/env python3
"""
《经纬卷宗 · 时空多米诺》Phase B 渲染后自动化视觉与响度质检脚本（Visual QA Check）

功能清单：
  1. 自动抽帧（带时间戳水印）至 data/episodes/<ep>/qa_frames/：
     - 0.5 fps（每 2 秒 1 帧）全片采样；
     - 自动读取 epXX_timeline.json，对所有镜头转场点后 +0.5s 精准补抽关键转场帧；
  2. 代码级红线硬扫描（任一不达标即判定 FAIL，退出码为 1）：
     - 黑屏/深海空镜检测：居中 16:9 画面（Y: 660..1260）连续 >1.5s 平均亮度 <18 或纹理边缘方差极低；
     - 5 秒死屏静止检测：连续 >5.0s 相邻采样帧像素变化率 <0.5%（完全静止画面）；
     - 响度硬检测：FFmpeg ebur128 实测综合响度必须在 -14.0 LUFS ± 1.0 LU（-15.0 ~ -13.0 LUFS）区间内；
     - 解码完整性检测：ffmpeg -v error 零错误解码；
  3. 输出结构化 JSON 报告与简明终端《Visual QA 自检报告》，支持 --clean 在人工/多模态目检通过后清理临时帧。

用法：
  python scripts/visual_qa_check.py --ep ep09_khian_sea --video output/ep09_khian_sea_release.mp4
  python scripts/visual_qa_check.py --ep ep10_centralia --video output/ep10_centralia_final.mp4 --clean
"""
import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

# 居中 16:9 主画面裁切区域（避开上下黑边与顶部章节条）
STAGE_CROP = (24, 666, 1056, 1254)


def probe_duration_sec(video_path: Path) -> float:
    r = subprocess.run([FFMPEG, "-i", str(video_path)], capture_output=True, text=True)
    for ln in r.stderr.splitlines():
        if "Duration:" in ln:
            tok = ln.split("Duration:")[1].split(",")[0].strip()
            h, m, s = tok.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def fmt_ts(sec: float) -> str:
    m, s = divmod(max(0.0, sec), 60.0)
    return f"{int(m):02d}:{s:05.2f}"


def check_decode_and_ebur128(video_path: Path) -> dict:
    r_dec = subprocess.run(
        [FFMPEG, "-v", "error", "-i", str(video_path), "-f", "null", "-"],
        capture_output=True, text=True,
    )
    decode_ok = (r_dec.returncode == 0) and (not r_dec.stderr.strip())

    r_eb = subprocess.run(
        [FFMPEG, "-i", str(video_path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    integrated_lufs = None
    true_peak_dbtp = None
    lra_lu = None
    in_summary = False
    for ln in r_eb.stderr.splitlines():
        if "Summary:" in ln:
            in_summary = True
        if in_summary:
            m_i = re.search(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", ln)
            if m_i:
                integrated_lufs = float(m_i.group(1))
            m_l = re.search(r"LRA:\s*(-?\d+(?:\.\d+)?)\s*LU", ln)
            if m_l:
                lra_lu = float(m_l.group(1))
            m_p = re.search(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", ln)
            if m_p:
                true_peak_dbtp = float(m_p.group(1))

    loud_ok = (integrated_lufs is not None) and (-15.0 <= integrated_lufs <= -13.0)
    return {
        "decode_ok": decode_ok,
        "decode_err": r_dec.stderr.strip(),
        "integrated_lufs": integrated_lufs,
        "lra_lu": lra_lu,
        "true_peak_dbfs": true_peak_dbtp,
        "loudness_ok": loud_ok,
    }


def load_transition_timestamps(ep_dir: Path) -> list[tuple[str, float]]:
    """读取 epXX_timeline.json 中所有镜头切点后 +0.5s 的抽帧时刻。"""
    audio_dir = ep_dir / "audio"
    tls = sorted(audio_dir.glob("*_timeline.json")) if audio_dir.exists() else []
    if not tls:
        return []
    doc = json.loads(tls[0].read_text(encoding="utf-8"))
    out = []
    for sc in doc.get("scenes") or []:
        t_sec = round(sc["start_ms"] / 1000.0 + 0.5, 2)
        out.append((f"{sc['id']}_cut+0.5s", t_sec))
    return out


def stamp_watermark(img: Image.Image, label: str) -> Image.Image:
    im = img.copy()
    draw = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 28)
    except Exception:
        font = ImageFont.load_default()
    draw.rectangle((18, 18, 430, 62), fill=(8, 12, 20))
    draw.text((28, 26), label, fill=(245, 197, 66), font=font)
    return im


def analyze_stage_metrics(img: Image.Image) -> tuple[float, float, np.ndarray]:
    """返回居中 16:9 画面平均亮度、边缘纹理能量与缩小灰度阵列（用于变化率扫描）。"""
    crop = img.crop(STAGE_CROP).convert("L")
    small = crop.resize((256, 144), Image.Resampling.BILINEAR)
    arr = np.asarray(small, dtype=np.float32)
    mean_luma = float(arr.mean())
    gx = np.abs(np.diff(arr, axis=1)).mean()
    gy = np.abs(np.diff(arr, axis=0)).mean()
    edge_energy = float(gx + gy)
    return mean_luma, edge_energy, arr


def scan_black_and_static_runs(video_path: Path, dur: float, sample_fps: float = 2.0) -> dict:
    """
    以 2.0 fps（每 0.5s 一帧）高速扫描全片居中 16:9 区域：
      - 检出连续 >1.5s 黑屏/极低纹理空镜（排除片尾最后 1.8s 正常压暗品牌落版）
      - 检出连续 >5.0s 静止死屏（相邻 0.5s 帧像素变化率 <0.5%）
    """
    step_sec = 1.0 / sample_fps
    w_s, h_s = 256, 144
    crop_w = STAGE_CROP[2] - STAGE_CROP[0]
    crop_h = STAGE_CROP[3] - STAGE_CROP[1]
    vf = f"fps={sample_fps},crop={crop_w}:{crop_h}:{STAGE_CROP[0]}:{STAGE_CROP[1]},scale={w_s}:{h_s},format=gray"
    cmd = [FFMPEG, "-v", "error", "-i", str(video_path), "-vf", vf, "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    raw = proc.stdout.read()
    proc.wait()

    frame_bytes = w_s * h_s
    n_frames = len(raw) // frame_bytes
    frames = np.frombuffer(raw[: n_frames * frame_bytes], dtype=np.uint8).reshape((n_frames, h_s, w_s)).astype(np.float32)

    dark_violations = []
    static_violations = []

    dark_start = None
    static_start = None
    outro_guard_sec = max(0.0, dur - 1.9)  # 放行片尾最后 1.5s 正常 12% 压暗品牌落版

    for i in range(n_frames):
        t = i * step_sec
        arr = frames[i]
        mean_luma = float(arr.mean())
        edge_energy = float(np.abs(np.diff(arr, axis=1)).mean() + np.abs(np.diff(arr, axis=0)).mean())

        # 黑屏/纯黑海沟空镜判定：均亮 <18 或极低边缘纹理 (<1.6)
        is_dark_void = (t < outro_guard_sec) and (mean_luma < 18.0 or edge_energy < 1.6)
        if is_dark_void:
            if dark_start is None:
                dark_start = t
        else:
            if dark_start is not None:
                span = t - dark_start
                if span > 1.5:
                    dark_violations.append({"start_sec": round(dark_start, 2), "end_sec": round(t, 2), "duration_sec": round(span, 2)})
                dark_start = None

        # 5 秒死屏静止判定：相邻帧平均变化像素比例 < 0.5%（像素差 > 3 计为变化）
        if i > 0 and t < outro_guard_sec:
            diff_ratio = float((np.abs(arr - frames[i - 1]) > 3.0).mean())
            is_static = diff_ratio < 0.005
            if is_static:
                if static_start is None:
                    static_start = (i - 1) * step_sec
            else:
                if static_start is not None:
                    span = t - static_start
                    if span > 5.0:
                        static_violations.append({"start_sec": round(static_start, 2), "end_sec": round(t, 2), "duration_sec": round(span, 2)})
                    static_start = None

    if dark_start is not None and (min(dur, outro_guard_sec) - dark_start) > 1.5:
        dark_violations.append({"start_sec": round(dark_start, 2), "end_sec": round(outro_guard_sec, 2), "duration_sec": round(outro_guard_sec - dark_start, 2)})
    if static_start is not None and (min(dur, outro_guard_sec) - static_start) > 5.0:
        static_violations.append({"start_sec": round(static_start, 2), "end_sec": round(outro_guard_sec, 2), "duration_sec": round(outro_guard_sec - static_start, 2)})

    return {
        "scanned_frames_2fps": n_frames,
        "dark_void_violations": dark_violations,
        "static_5s_violations": static_violations,
        "dark_ok": len(dark_violations) == 0,
        "static_ok": len(static_violations) == 0,
    }


def extract_watermarked_qa_frames(video_path: Path, ep_dir: Path, dur: float) -> list[Path]:
    qa_dir = ep_dir / "qa_frames"
    if qa_dir.exists():
        shutil.rmtree(qa_dir)
    qa_dir.mkdir(parents=True, exist_ok=True)

    # 1) 0.5 fps（每 2 秒 1 帧）全片抽帧
    subprocess.run(
        [
            FFMPEG, "-y", "-v", "error", "-i", str(video_path),
            "-vf", "fps=0.5,scale=540:960",
            str(qa_dir / "grid_%03d.png"),
        ],
        check=True,
    )
    saved = []
    for idx, fp in enumerate(sorted(qa_dir.glob("grid_*.png"))):
        ts = idx * 2.0
        im = Image.open(fp)
        stamped = stamp_watermark(im, f"T={fmt_ts(ts)} ({ts:06.2f}s)")
        new_fp = qa_dir / f"t_{ts:06.2f}s.png"
        stamped.save(new_fp)
        fp.unlink()
        saved.append(new_fp)

    # 2) 所有转场点后 +0.5s 补抽
    for tag, ts in load_transition_timestamps(ep_dir):
        if ts >= dur - 0.1:
            continue
        raw_fp = qa_dir / f"_tmp_{tag}.png"
        subprocess.run(
            [
                FFMPEG, "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(video_path),
                "-frames:v", "1", "-vf", "scale=540:960", str(raw_fp),
            ],
            check=True,
        )
        im = Image.open(raw_fp)
        out_fp = qa_dir / f"cut_{tag}_{ts:06.2f}s.png"
        stamp_watermark(im, f"{tag} | T={fmt_ts(ts)}").save(out_fp)
        raw_fp.unlink()
        saved.append(out_fp)

    return sorted(saved)


def main():
    ap = argparse.ArgumentParser(description="Phase B 视觉与响度自动红线质检脚本")
    ap.add_argument("--ep", required=True, help="期数目录名，例如 ep10_centralia")
    ap.add_argument("--video", required=True, help="成片路径（相对 anomaly-coordinates 或绝对路径）")
    ap.add_argument("--clean", action="store_true", help="质检输出后清理临时 qa_frames 目录")
    args = ap.parse_args()

    ep_dir = ROOT / "data" / "episodes" / args.ep
    video_path = Path(args.video)
    if not video_path.is_absolute():
        video_path = ROOT / video_path
    if not video_path.exists():
        print(f"[FAIL] 视频文件不存在: {video_path}", file=sys.stderr)
        sys.exit(2)

    dur = probe_duration_sec(video_path)
    frames = extract_watermarked_qa_frames(video_path, ep_dir, dur)
    scan = scan_black_and_static_runs(video_path, dur, sample_fps=2.0)
    audio = check_decode_and_ebur128(video_path)

    all_pass = bool(audio["decode_ok"] and audio["loudness_ok"] and scan["dark_ok"] and scan["static_ok"])
    report = {
        "episode_id": args.ep,
        "video": str(video_path),
        "duration_sec": round(dur, 3),
        "extracted_qa_frames": len(frames),
        "qa_frames_dir": str(ep_dir / "qa_frames"),
        "hard_checks": {
            "decode_ok": audio["decode_ok"],
            "dark_void_ok": scan["dark_ok"],
            "dark_void_violations": scan["dark_void_violations"],
            "static_5s_ok": scan["static_ok"],
            "static_5s_violations": scan["static_5s_violations"],
            "loudness_ok": audio["loudness_ok"],
            "integrated_lufs": audio["integrated_lufs"],
            "lra_lu": audio["lra_lu"],
            "true_peak_dbfs": audio["true_peak_dbfs"],
        },
        "overall_status": "PASS" if all_pass else "FAIL",
    }
    report_path = ep_dir / "visual_qa_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=" * 68)
    print(f"Visual QA 自检{'通过' if all_pass else '告警'}报告 | {args.ep} | {video_path.name}")
    print("=" * 68)
    print(f"  成片时长     : {dur:.3f}s | 抽帧总数: {len(frames)} 帧 (0.5fps + 转场+0.5s)")
    print(f"  无错解码     : {'PASS' if audio['decode_ok'] else 'FAIL'} {audio['decode_err']}")
    print(f"  黑屏/海沟空镜: {'PASS (0 处 >1.5s)' if scan['dark_ok'] else 'FAIL -> ' + str(scan['dark_void_violations'])}")
    print(f"  5 秒静止死屏 : {'PASS (0 处 >5.0s)' if scan['static_ok'] else 'FAIL -> ' + str(scan['static_5s_violations'])}")
    print(f"  ebur128 响度 : {'PASS' if audio['loudness_ok'] else 'FAIL'} ({audio['integrated_lufs']} LUFS, LRA={audio['lra_lu']} LU, Peak={audio['true_peak_dbfs']} dBFS)")
    print(f"  报告文件     : {report_path}")
    print("=" * 68)

    if args.clean:
        shutil.rmtree(ep_dir / "qa_frames", ignore_errors=True)
        print(f"[CLEAN] 已清理临时抽帧目录: {ep_dir / 'qa_frames'}")

    sys.exit(0 if all_pass else 1)


if __name__ == "__main__":
    main()
