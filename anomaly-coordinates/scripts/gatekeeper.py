#!/usr/bin/env python3
"""
《经纬卷宗 · 时空多米诺》硬代码质量门禁（gatekeeper.py）

严格执行四重硬门禁，任一项不通过即返回非 0 退出码并逐项打印可修复报错：
  - Gate 1（文案/字幕/多音字）：错字黑名单扫描、繁体字拦截、地壳多音字 TTS 纠偏校验；
  - Gate 2（音频母带）：时长 90~128s、静音断层 <=0.85s（0 处超标）、结尾余音 >=0.8s、BGM 混音校验；
  - Gate 3（分镜与反 PPT）：分镜数 >=12 镜且单镜 <=9.5s、禁用三列并排卡片与超长板书、强制 Microsoft YaHei；
  - Gate 4（终版成片与防站桩）：音画双流完整无错解码、相邻 3.5s 舞台像素变化率 >=2.5%。

用法：
  python anomaly-coordinates/scripts/gatekeeper.py --ep <ep_id> --stage audio
  python anomaly-coordinates/scripts/gatekeeper.py --ep <ep_id> --stage final --video <mp4_path>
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

SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = SCRIPT_DIR.parent  # anomaly-coordinates/
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
STAGE_CROP = (24, 666, 1056, 1254)  # 1080x608 居中 16:9 舞台区域

TYPO_BLACKLIST = [
    "花岗岩过度到玄武岩",
    "岩缝峰存着高压自由水",
    "回弹和拢",
    "克拉超深钻孔",
    "几十公里后的岩石",
    "大陆地确",
    "公里地确",
    "打穿地确",
    "大陆帝确",
    "公里帝确",
    "打穿帝确",
    "无毛浮船",
    "玄五言",
]

TRADITIONAL_SAMPLE_CHARS = "國線鎮錯駐陣專廳圖書館員條約塊對這與點實則還從樣萬兩際門開處發黃氣納計劃鑽殼層撥"


def probe_media_info(path: Path) -> tuple[float, bool, bool]:
    r = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True)
    dur = 0.0
    has_video = False
    has_audio = False
    for ln in r.stderr.splitlines():
        if "Duration:" in ln:
            tok = ln.split("Duration:")[1].split(",")[0].strip()
            h, m, s = tok.split(":")
            dur = int(h) * 3600 + int(m) * 60 + float(s)
        if "Stream #" in ln and "Video:" in ln:
            has_video = True
        if "Stream #" in ln and "Audio:" in ln:
            has_audio = True
    return dur, has_video, has_audio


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


def gate1_script_and_subtitles(ep_dir: Path, fails: list[str]):
    sb_path = ep_dir / "storyboard_v4.json"
    srt_path = ep_dir / "audio" / "s02_v4.srt"
    if not sb_path.exists():
        fails.append(f"[GATE1] 缺少分镜脚本: {sb_path}")
        return
    sb = json.loads(sb_path.read_text(encoding="utf-8"))
    pmap = sb.get("pronunciation_overrides") or {}
    has_crust_override = ("地壳" in pmap) and (pmap["地壳"] in ("地确", "帝确"))

    for sc in sb.get("scenes", []):
        for part in sc.get("parts", []):
            disp = part.get("display_phrased", "")
            tts = part.get("tts_sentence") or part.get("tts_phrased", "")
            for bad in TYPO_BLACKLIST:
                if bad in disp:
                    fails.append(f"[GATE1-TYPO] {sc['id']}/{part.get('part_id')} display_phrased 命中黑名单错字: {bad!r}")
            if "地壳" in disp and (not has_crust_override) and ("地壳" in tts):
                fails.append(f"[GATE1-POLYPHONE] {sc['id']}/{part.get('part_id')} TTS 未将「地壳」纠偏为「地确/帝确」")

    if srt_path.exists():
        srt_txt = srt_path.read_text(encoding="utf-8")
        for bad in TYPO_BLACKLIST:
            if bad in srt_txt:
                fails.append(f"[GATE1-SRT] {srt_path.name} 命中黑名单错字: {bad!r}")
        trad = [ch for ch in TRADITIONAL_SAMPLE_CHARS if ch in srt_txt]
        if trad:
            fails.append(f"[GATE1-SRT] {srt_path.name} 检测到繁体字: {''.join(trad)}")
    else:
        fails.append(f"[GATE1-SRT] 缺少字幕文件: {srt_path}")


def gate2_audio_master(ep_dir: Path, fails: list[str]) -> dict:
    audio_dir = ep_dir / "audio"
    master_mp3 = audio_dir / "s02_master.mp3"
    tl_path = audio_dir / "s02_timeline.json"
    if not master_mp3.exists() or not tl_path.exists():
        fails.append(f"[GATE2] 缺少音频母带或时间轴: {master_mp3} / {tl_path}")
        return {}

    tl = json.loads(tl_path.read_text(encoding="utf-8"))
    dur, _, has_audio = probe_media_info(master_mp3)
    if not has_audio:
        fails.append(f"[GATE2] {master_mp3.name} 无有效音频流")
    if not (90.0 <= dur <= 128.0):
        fails.append(f"[GATE2-DUR] 音频总时长 {dur:.2f}s 超出硬门禁 90~128s 区间")

    r_dec = subprocess.run([FFMPEG, "-v", "error", "-i", str(master_mp3), "-f", "null", "-"], capture_output=True, text=True)
    if r_dec.returncode != 0 or r_dec.stderr.strip():
        fails.append(f"[GATE2-DECODE] 音频解码报错: {r_dec.stderr[:240]}")

    r_sil = subprocess.run(
        [FFMPEG, "-i", str(master_mp3), "-af", "silencedetect=noise=-48dB:d=0.85", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    sil_hits = [ln.strip() for ln in r_sil.stderr.splitlines() if "silence_duration:" in ln]
    if sil_hits:
        fails.append(f"[GATE2-SILENCE] 检测到 {len(sil_hits)} 处 >0.85s 静音断层: {sil_hits[:3]}")

    last_vo_ms = tl.get("last_vo_end_ms")
    if last_vo_ms is None and tl.get("scenes"):
        last_sc = tl["scenes"][-1]
        last_vo_ms = last_sc["start_ms"] + last_sc.get("vo_end_local_ms", last_sc["duration_ms"])
    tail_sec = dur - (last_vo_ms or 0) / 1000.0
    if tail_sec < 0.80:
        fails.append(f"[GATE2-TAIL] 结尾余音仅 {tail_sec:.2f}s (< 0.80s 硬门禁，易导致急刹车掐断)")

    if not tl.get("bgm_embedded"):
        fails.append("[GATE2-BGM] timeline 未标记 bgm_embedded=True（缺少低频 BGM 混音）")

    return tl


def gate3_storyboard_and_html(ep_dir: Path, tl: dict, fails: list[str]):
    scenes = tl.get("scenes", [])
    if len(scenes) < 12:
        fails.append(f"[GATE3-COUNT] 分镜数仅 {len(scenes)} 镜 (< 12 镜硬门禁)")
    for sc in scenes:
        sc_dur = sc.get("duration_ms", 0) / 1000.0
        if sc_dur > 9.5:
            fails.append(f"[GATE3-DUR] 分镜 {sc['id']} 时长 {sc_dur:.2f}s (> 9.5s 单镜硬门禁)")

    html_files = sorted(ep_dir.glob("map_v5_*.html")) or sorted(ep_dir.glob("map_v4_*.html"))
    if not html_files:
        fails.append(f"[GATE3-HTML] 未找到场景 HTML 文件")
        return

    kit_texts = []
    for kf in list(ep_dir.glob("*_kit.js")) + list((ROOT / "shared").glob("*_kit.js")):
        try:
            kit_texts.append(kf.read_text(encoding="utf-8"))
        except Exception:
            pass
    kit_has_yahei = any("Microsoft YaHei" in kt for kt in kit_texts)

    for hf in html_files:
        src = hf.read_text(encoding="utf-8")
        if re.search(r"repeat\(\s*3\s*,|grid-template-columns\s*:[^;]*1fr\s+1fr\s+1fr", src):
            fails.append(f"[GATE3-LAYOUT] {hf.name} 检测到禁止的三列并排网格布局")
        if len(re.findall(r"\bdrawHudCard\s*\(", src)) >= 3:
            fails.append(f"[GATE3-LAYOUT] {hf.name} 同镜调用 >=3 次 drawHudCard（严禁多卡片堆砌）")
        for m in re.finditer(r"""\b(?:label|verdict|sub)\s*:\s*["']([^"']+)["']""", src):
            txt = m.group(1)
            n_zh = zh_char_count(txt)
            if n_zh > 12:
                fails.append(f"[GATE3-TEXT] {hf.name} 卡片说明超长 ({n_zh}字): {txt!r}")
        if ("Microsoft YaHei" not in src) and (not kit_has_yahei):
            fails.append(f"[GATE3-FONT] {hf.name} 未显式锁定 Microsoft YaHei 中文字体")


def gate4_final_video_and_motion(video_path: Path, tl: dict, fails: list[str]):
    if not video_path or not video_path.exists():
        fails.append(f"[GATE4-MISSING] 最终成片不存在: {video_path}")
        return

    dur, has_v, has_a = probe_media_info(video_path)
    if not has_v or not has_a:
        fails.append(f"[GATE4-STREAMS] 成片缺少音画流 (video={has_v}, audio={has_a})")

    r_dec = subprocess.run([FFMPEG, "-v", "error", "-i", str(video_path), "-f", "null", "-"], capture_output=True, text=True)
    if r_dec.returncode != 0 or r_dec.stderr.strip():
        fails.append(f"[GATE4-DECODE] 成片解码报错: {r_dec.stderr[:240]}")

    last_vo_sec = (tl.get("last_vo_end_ms") or int(dur * 1000)) / 1000.0
    check_end = max(4.0, min(dur - 0.5, last_vo_sec))
    t = 0.5
    prev_img = extract_stage_gray(video_path, t)
    static_hits = []
    min_ratio = 100.0
    while t + 3.5 <= check_end:
        t_next = t + 3.5
        cur_img = extract_stage_gray(video_path, t_next)
        diff = np.abs(cur_img - prev_img)
        changed_pct = float((diff > 4.5).mean() * 100.0)
        min_ratio = min(min_ratio, changed_pct)
        if changed_pct < 2.5:
            static_hits.append(f"{t:.1f}s->{t_next:.1f}s ({changed_pct:.2f}%)")
        prev_img = cur_img
        t = t_next

    if static_hits:
        fails.append(f"[GATE4-STATIC] 检测到 {len(static_hits)} 处相邻 3.5s 像素变化率 <2.5% 站桩画面: {static_hits[:4]}")
    else:
        print(f"[GATE4-MOTION] PASS (min adjacent 3.5s pixel change = {min_ratio:.2f}% >= 2.5%)")


def main():
    ap = argparse.ArgumentParser(description="《经纬卷宗 · 时空多米诺》硬代码质量门禁")
    ap.add_argument("--ep", required=True, help="Episode directory name, e.g. s02_ep01_kola_borehole")
    ap.add_argument("--stage", required=True, choices=["audio", "final"], help="Gate stage: audio or final")
    ap.add_argument("--video", default="", help="Path to final MP4 video (required for --stage final)")
    args = ap.parse_args()

    ep_dir = ROOT / "data" / "episodes" / args.ep
    if not ep_dir.exists():
        print(f"[FAIL] Episode directory not found: {ep_dir}", file=sys.stderr)
        sys.exit(2)

    fails: list[str] = []
    gate1_script_and_subtitles(ep_dir, fails)
    tl = gate2_audio_master(ep_dir, fails)

    if args.stage == "final":
        gate3_storyboard_and_html(ep_dir, tl, fails)
        vpath = Path(args.video) if args.video else (ROOT / "output" / f"{args.ep}_final.mp4")
        if not vpath.is_absolute():
            vpath = (Path.cwd() / vpath).resolve()
        gate4_final_video_and_motion(vpath, tl, fails)

    if fails:
        print(f"\n[GATEKEEPER FAILED] ep={args.ep} stage={args.stage} ({len(fails)} violation(s)):", file=sys.stderr)
        for f in fails:
            print(f"  - {f}", file=sys.stderr)
        sys.exit(1)

    print(f"[GATEKEEPER ALL PASS] ep={args.ep} stage={args.stage}")
    sys.exit(0)


if __name__ == "__main__":
    main()
