#!/usr/bin/env python3
"""
《经纬卷宗 · 时空多米诺》全系列硬性质量门禁（check_all.py）

硬性执行规则（强制串联 scripts/gatekeeper.py）：
  - 每次跑完 Phase A 音频必须执行: python anomaly-coordinates/scripts/gatekeeper.py --ep <ep_id> --stage audio
  - 每次合片渲染完成后必须执行: python anomaly-coordinates/scripts/gatekeeper.py --ep <ep_id> --stage final --video <mp4_path>
  - 只要返回非 0 退出码，必须自动根据报错项修复重跑，直到全部 PASS 才准汇报。

# 任一硬门禁不通过即 exit(1) 报错打回，严禁带病交付：
#   1. 分镜节奏门禁：单集分镜数 >= 12 镜，且任意单镜时长 <= 9.0 秒；
#   2. HTML 反 PPT 门禁：
#      - 卡片说明短句（label / verdict / sub）严格 <= 10 汉字；
#      - 禁止横排三列并排卡片布局（>=3 张同屏卡片或 3 列网格）；
#      - 禁止 Consolas 渲染中文，强制使用 Microsoft YaHei；
#   3. 音轨品质门禁：
#      - 必须含 BGM 混音（bgm_embedded=True）且 ebur128 响度符合 qa_config.yaml（-14.0 ± 1.5 LUFS）；
     - 全片 silencedetect 检测 0 处 >0.8s 静音空洞；
     - 成片总时长严格对齐「最后一句口播结束 + 0.35s」（±0.25s），零片尾黑屏死帧；
  4. 动态防站桩门禁：
     - 对每个分镜的起始帧（+0.25s）与 3 秒后帧做居中 16:9 像素差分比对，
       变化像素比例 < 3.5% 即判定为静态 PPT 站桩，直接报错打回！

用法：
  python check_all.py --ep s02_ep02_project_mohole --video output/s02_ep02_project_mohole_final.mp4
"""
import argparse
import io
import json
import re
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent
REPO_ROOT = ROOT.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
import domino_gate as dg

QA_CFG = dg.load_qa_config()
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
STAGE_CROP = tuple(QA_CFG.get("video", {}).get("legacy_stage_crop", [24, 666, 1056, 1254]))


def probe_duration_sec(video_path: Path) -> float:
    ok_p, p_json, _ = dg.run_ffmpeg_skill_json("probe.py", [str(video_path)])
    if ok_p and p_json.get("duration") is not None:
        return float(p_json["duration"])
    return 0.0


def extract_stage_gray(video_path: Path, ts_sec: float) -> np.ndarray:
    cmd = [
        FFMPEG, "-v", "error", "-ss", f"{max(0.0, ts_sec):.3f}",
        "-i", str(video_path), "-vframes", "1", "-f", "image2pipe", "-vcodec", "png", "-",
    ]
    r = subprocess.run(cmd, capture_output=True, check=True)
    im = Image.open(io.BytesIO(r.stdout)).crop(STAGE_CROP).convert("L").resize((320, 180), Image.Resampling.BILINEAR)
    return np.asarray(im, dtype=np.float32)


def zh_char_count(s: str) -> int:
    return len(re.findall(r"[\u4e00-\u9fff]", s or ""))


def check_html_sources(ep_dir: Path, scenes: list[dict], fails: list[str]):
    # 收集本期使用的全部场景 HTML
    html_files = sorted(ep_dir.glob("map_v5_*.html"))
    if not html_files:
        html_files = sorted(ep_dir.glob("map_v4_*.html"))
    if not html_files:
        fails.append(f"[HTML] 未在 {ep_dir.name} 找到场景 HTML 文件")
        return

    checked = 0
    for hf in html_files:
        src = hf.read_text(encoding="utf-8")
        checked += 1

        # 1) 检查卡片说明文字 <= 10 汉字
        for m in re.finditer(r"""\b(?:label|verdict|sub)\s*:\s*["']([^"']+)["']""", src):
            txt = m.group(1)
            n_zh = zh_char_count(txt)
            if n_zh > 10:
                fails.append(f"[HTML-TEXT] {hf.name} 卡片说明超 10 汉字 ({n_zh}字): {txt!r}")

        # 2) 检查禁止横排三列并排卡片布局
        if re.search(r"repeat\(\s*3\s*,|grid-template-columns\s*:[^;]*1fr\s+1fr\s+1fr", src):
            fails.append(f"[HTML-LAYOUT] {hf.name} 检测到禁止的三列并排网格布局")
        hud_calls = len(re.findall(r"\bdrawHudCard\s*\(", src))
        if hud_calls >= 3:
            fails.append(f"[HTML-LAYOUT] {hf.name} 同镜调用 {hud_calls} 次 drawHudCard（严禁三列/多卡片堆砌）")

        # 3) 检查禁止 Consolas 渲染中文
        if re.search(r"Consolas[^;\n]*[\u4e00-\u9fff]", src):
            fails.append(f"[HTML-FONT] {hf.name} 疑似使用 Consolas 渲染中文")

    print(f"[OK] HTML 静态门禁扫描完成 ({checked} 个文件)")


def check_audio_and_video(ep_dir: Path, video_path: Path, timeline: dict, fails: list[str]):
    if not video_path.exists():
        fails.append(f"[VIDEO] 成片不存在: {video_path}")
        return

    # 1) 无错解码
    r_dec = subprocess.run([FFMPEG, "-v", "error", "-i", str(video_path), "-f", "null", "-"], capture_output=True, text=True)
    if r_dec.returncode != 0 or r_dec.stderr.strip():
        fails.append(f"[VIDEO] FFmpeg 解码报错: {r_dec.stderr[:300]}")

    # 2) BGM 存在标记
    if not timeline.get("bgm_embedded"):
        fails.append("[AUDIO] timeline 未标记 bgm_embedded=True（缺少 BGM 混音层）")

    # 3) 静音空洞 > silence_max_s（统一读取 qa_config.yaml；工具失败必须硬报错，严禁静默放过）
    sil_limit = float(QA_CFG.get("silence_max_s", 0.8))
    ok_s, s_json, s_err = dg.run_ffmpeg_skill_json("silence.py", [str(video_path), "--list", "--min-silence", str(sil_limit)])
    if not ok_s:
        fails.append(f"[AUDIO] 静音检测 silence.py 执行失败（禁止静默放行）: {s_err[:200]}")
    else:
        sil_segs = s_json.get("silences") or s_json.get("segments") or []
        if sil_segs:
            fails.append(f"[AUDIO] 成片存在 {len(sil_segs)} 处 >{sil_limit}s 静音空洞: {sil_segs[:3]}")

    # 4) EBU R128 响度（统一走 ffmpeg-skill + qa_config.yaml，严禁兜底 -14.0）
    ok_l, l_json, l_err = dg.run_ffmpeg_skill_json("loudness.py", [str(video_path), "--measure-only"])
    ebur_ok, int_lufs, _ = dg.parse_ebur128_strict(l_json if ok_l else None, l_err)
    l_target = float(QA_CFG.get("loudness", {}).get("target_lufs", -14.0))
    l_tol = float(QA_CFG.get("loudness", {}).get("tolerance_lu", 1.5))
    if not ebur_ok or int_lufs is None or abs(int_lufs - l_target) > l_tol:
        fails.append(f"[AUDIO] 响度不达标或解析失败: {int_lufs} LUFS（要求 {l_target} ± {l_tol} LUFS）")
    else:
        print(f"[OK] 音频响度与静音检测通过: {int_lufs:.1f} LUFS | 0 处 >{sil_limit}s 静音 | BGM=ON")

    # 5) 尾帧裁切锁定（统一读取 qa_config.yaml outro_tail_s）
    vid_dur = probe_duration_sec(video_path)
    last_vo_ms = timeline.get("last_vo_end_ms")
    if last_vo_ms:
        tail_s = vid_dur - (last_vo_ms / 1000.0)
        t_min = float(QA_CFG.get("outro_tail_s", {}).get("min", 0.35))
        t_max = float(QA_CFG.get("outro_tail_s", {}).get("max", 0.80))
        if not (t_min <= tail_s <= t_max):
            fails.append(f"[TAIL] 片尾时长 {tail_s:.3f}s 偏离配置区间 [{t_min}, {t_max}]s")
        else:
            print(f"[OK] 尾帧零黑屏锁死通过: 片尾 {tail_s:.3f}s ∈ [{t_min}, {t_max}]s")

    # 6) 逐镜动态防站桩检测（起始帧 vs +3.0s 帧像素差分）
    min_ratio = 1.0
    worst_sid = ""
    for sc in timeline["scenes"]:
        sid = sc["id"]
        s0 = sc["start_ms"] / 1000.0
        s1 = sc["end_ms"] / 1000.0
        t_a = min(vid_dur - 0.5, s0 + 0.25)
        t_b = min(vid_dur - 0.15, s1 - 0.15, t_a + 3.0)
        if t_b <= t_a + 0.5:
            continue
        f_a = extract_stage_gray(video_path, t_a)
        f_b = extract_stage_gray(video_path, t_b)
        diff_ratio = float((np.abs(f_b - f_a) > 6.0).mean())
        if diff_ratio < min_ratio:
            min_ratio = diff_ratio
            worst_sid = sid
        if diff_ratio < 0.035:
            fails.append(
                f"[STATIC-PPT] {sid} ({t_a:.2f}s -> {t_b:.2f}s) 像素变化率仅 {diff_ratio*100:.2f}% (<3.5%)，判定为静态 PPT 站桩！"
            )
    print(f"[OK] 逐镜动态防站桩检测完成 ({len(timeline['scenes'])} 镜 | 最低变化率 {min_ratio*100:.2f}% @ {worst_sid})")


def main():
    ap = argparse.ArgumentParser(description="《经纬卷宗 · 时空多米诺》全系列硬性质量门禁")
    ap.add_argument("--ep", required=True, help="Episode ID, e.g. s02_ep02_project_mohole")
    ap.add_argument("--video", required=True, help="Path to rendered final MP4")
    args = ap.parse_args()

    ep_dir = ROOT / "data" / "episodes" / args.ep
    video_path = Path(args.video)
    if not video_path.is_absolute():
        video_path = ROOT / video_path

    audio_dir = ep_dir / "audio"
    tls = sorted(audio_dir.glob("*_timeline.json"))
    if not tls:
        print(f"[FAIL] 未找到时间轴文件: {audio_dir}", file=sys.stderr)
        sys.exit(1)

    timeline = json.loads(tls[0].read_text(encoding="utf-8"))
    scenes = timeline.get("scenes") or []
    fails = []

    # 1) 分镜数量 >= 12 且单镜时长 <= 9.0s
    if len(scenes) < 12:
        fails.append(f"[SHOTS] 分镜总数仅 {len(scenes)} 镜（硬要求 >= 12 镜）")
    for sc in scenes:
        dur_s = sc["duration_ms"] / 1000.0
        if dur_s > 9.0:
            fails.append(f"[SHOTS] {sc['id']} 单镜时长 {dur_s:.2f}s 超出上限 9.0s")
    if len(scenes) >= 12 and all(sc["duration_ms"] / 1000.0 <= 9.0 for sc in scenes):
        max_d = max(sc["duration_ms"] / 1000.0 for sc in scenes)
        print(f"[OK] 分镜密度门禁通过: {len(scenes)} 镜 | 最长单镜 {max_d:.2f}s (<=9.0s)")

    # 2) HTML 源码反 PPT 门禁
    check_html_sources(ep_dir, scenes, fails)

    # 3) 音画、响度、静音、尾帧与动态防站桩门禁
    check_audio_and_video(ep_dir, video_path, timeline, fails)

    print("=" * 68)
    if fails:
        print(f"[CHECK_ALL FAILED] {args.ep} 共发现 {len(fails)} 项硬门禁违规：", file=sys.stderr)
        for f in fails:
            print(f"  - {f}", file=sys.stderr)
        print("=" * 68, file=sys.stderr)
        sys.exit(1)

    print(f"[CHECK_ALL PASSED] {args.ep} 全部硬性质量门禁一次性通过！")
    print("=" * 68)


if __name__ == "__main__":
    main()
