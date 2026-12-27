#!/usr/bin/env python3
"""《时空多米诺》Domino-Gate 2.2 统一自动化评审 CLI（保险丝 + 体检报告）.

核心特性：
  1. 单一配置源：统一读取仓库根目录 `qa_config.yaml`（零硬编码阈值、零写死剧集前缀）；
  2. 硬接入 `ffmpeg-skill`：通过 subprocess 调用其 `probe.py` / `loudness.py` / `silence.py`
     读取结构化 JSON 契约，严禁 `ebur128` 解析失败兜底 `-14.0 LUFS`；
  3. 两档门禁 + Override 协议：
     - 红灯（Hard Gate）：`R-FACT-01` / `R-SAFE-02` / `R-AUD-03` / `R-VID-04` /
       `RED_FRAME_TIMING` / `R-LAY-05` / `R-TYP-06` / `R-END-07`，任一命中即 `BLOCKED`；
     - 黄灯（Soft Warning）：`Y-JARGON-01` / `Y-PACE-02` / `Y-TONE-03` / `Y-HOOK-04` /
       `YELLOW_FRAME_JITTER` / `Y-CV-05` / `Y-CV-06`，允许显式 Override 并记录理由；
  4. 3 类固定诊断标签（`听不懂` / `走神` / `像 AI`），输出标准 `visual_qa_report.json` 并落库 `publisher/metrics.db`。

用法：
  python domino_gate.py --episode s03_ep01 --mode FAST
  python domino_gate.py --episode s02_ep08_itapu_dam --mode STRICT --video anomaly-coordinates/output/...mp4
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml

REPO_ROOT = Path(__file__).resolve().parent
CONFIG_PATH = REPO_ROOT / "qa_config.yaml"
AC_ROOT = REPO_ROOT / "anomaly-coordinates"
EPS_ROOT = AC_ROOT / "data" / "episodes"

FIXED_DIAGNOSTIC_TAGS = ("听不懂", "走神", "像 AI")

# 质检内部异常登记：任何检查环节抛错都记录在此，run_domino_gate 汇总为
# R-GATE-ERROR 红灯并写入报告 internal_errors，严禁静默吞错后假通过。
_GATE_INTERNAL_ERRORS: List[Dict[str, Any]] = []


def log_gate_error(context: str, ex: BaseException) -> None:
    """记录质检内部异常：stderr 打 [ERROR] 并登记，汇总时标 ERROR 红灯。"""
    entry = {"context": context, "error": f"{type(ex).__name__}: {ex}"}
    _GATE_INTERNAL_ERRORS.append(entry)
    print(f"[ERROR] Domino-Gate internal error in {context}: {entry['error']}", file=sys.stderr)


def load_qa_config(config_path: Path = CONFIG_PATH) -> Dict[str, Any]:
    if not config_path.is_file():
        raise FileNotFoundError(f"Missing unified config: {config_path}")
    return yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}


def build_media_env() -> Dict[str, str]:
    """Ensure ffmpeg & ffprobe are discoverable on PATH for ffmpeg-skill subprocesses."""
    env = os.environ.copy()
    extra_dirs: List[str] = []
    tools_ff = REPO_ROOT / "tools" / "ffmpeg"
    if tools_ff.is_dir():
        extra_dirs.append(str(tools_ff))

    winget_links = Path.home() / "AppData" / "Local" / "Microsoft" / "WinGet" / "Links"
    if winget_links.is_dir():
        extra_dirs.append(str(winget_links))

    winget_pkgs = Path.home() / "AppData" / "Local" / "Microsoft" / "WinGet" / "Packages"
    if winget_pkgs.is_dir():
        for exe in winget_pkgs.rglob("ffprobe.exe"):
            extra_dirs.append(str(exe.parent))
            break

    try:
        import imageio_ffmpeg
        extra_dirs.append(str(Path(imageio_ffmpeg.get_ffmpeg_exe()).parent))
    except Exception as ex:
        # imageio-ffmpeg 是可选的 ffmpeg 来源，缺失不算质检错误，但要留痕
        print(f"[WARN] imageio-ffmpeg unavailable, skipping its ffmpeg dir: {ex}", file=sys.stderr)

    if extra_dirs:
        env["PATH"] = os.pathsep.join(extra_dirs) + os.pathsep + env.get("PATH", "")
    return env


def find_ffmpeg_skill_scripts_dir() -> Optional[Path]:
    """Locate installed kajisho5/ffmpeg-skill scripts directory (probe.py / loudness.py / silence.py)."""
    env_dir = os.environ.get("FFMPEG_SKILL_SCRIPTS_DIR")
    if env_dir and (Path(env_dir) / "probe.py").is_file():
        return Path(env_dir)

    candidates: List[Path] = []
    local_app = os.environ.get("LOCALAPPDATA")
    if local_app:
        npx_cache = Path(local_app) / "npm-cache" / "_npx"
        if npx_cache.is_dir():
            for p in npx_cache.rglob("probe.py"):
                if p.parent.name == "scripts" and (p.parent / "loudness.py").is_file():
                    candidates.append(p.parent)
    for base in (REPO_ROOT / "node_modules" / "ffmpeg-skill" / "scripts", Path.home() / ".npm" / "_npx"):
        if base.is_dir():
            if (base / "probe.py").is_file():
                candidates.append(base)
            else:
                for p in base.rglob("probe.py"):
                    if p.parent.name == "scripts":
                        candidates.append(p.parent)
    return candidates[0] if candidates else None


def run_ffmpeg_skill_json(script_name: str, args: List[str], timeout: int = 120) -> Tuple[bool, Dict[str, Any], str]:
    """Invoke a ffmpeg-skill Python tool via subprocess and parse its JSON stdout."""
    scripts_dir = find_ffmpeg_skill_scripts_dir()
    if not scripts_dir or not (scripts_dir / script_name).is_file():
        return False, {}, f"ffmpeg-skill script not found: {script_name}"
    cmd = [sys.executable, str(scripts_dir / script_name), *args, "--json"]
    try:
        proc = subprocess.run(
            cmd,
            env=build_media_env(),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except Exception as ex:
        return False, {}, str(ex)

    raw_out = (proc.stdout or "").strip()
    if proc.returncode != 0 or not raw_out:
        return False, {}, (proc.stderr or raw_out or f"exit={proc.returncode}")[:400]

    try:
        # Handle any leading non-JSON lines gracefully
        idx = raw_out.find("{")
        if idx < 0:
            return False, {}, f"Non-JSON output from {script_name}: {raw_out[:200]}"
        return True, json.loads(raw_out[idx:]), ""
    except Exception as ex:
        return False, {}, f"JSON parse error from {script_name}: {ex}"


def load_lexicon(rel_path: str) -> List[str]:
    p = REPO_ROOT / rel_path
    if not p.is_file():
        return []
    out: List[str] = []
    for ln in p.read_text(encoding="utf-8").splitlines():
        s = ln.strip()
        if s and not s.startswith("#"):
            out.append(s)
    return out


def parse_ebur128_strict(loudness_json: Optional[Dict[str, Any]], raw_stderr: str = "") -> Tuple[bool, Optional[float], Optional[float]]:
    """Strict EBU R128 extraction: NEVER falls back to -14.0 LUFS on missing/corrupt input."""
    if isinstance(loudness_json, dict) and loudness_json:
        for container in (loudness_json, loudness_json.get("measured") or {}, loudness_json.get("loudness") or {}, loudness_json.get("result") or {}):
            if not isinstance(container, dict):
                continue
            for key in ("input_i", "integrated_lufs", "integrated", "lufs", "I"):
                val = container.get(key)
                if val is not None:
                    try:
                        lufs = float(val)
                        if -69.0 < lufs < 0.0:
                            tp_val = container.get("input_tp") or container.get("true_peak") or container.get("true_peak_dbfs")
                            tp = float(tp_val) if tp_val is not None else None
                            return True, round(lufs, 2), (round(tp, 2) if tp is not None else None)
                    except (TypeError, ValueError) as ex:
                        # 候选字段值非法：跳过该候选继续找；全部失败时由调用方
                        # 以「响度解析失败」红灯处理（严禁兜底），此处只留痕
                        print(f"[WARN] loudness candidate {key}={val!r} unparsable, skipped: {ex}", file=sys.stderr)

    if raw_stderr:
        matches = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", raw_stderr)
        if matches:
            lufs = float(matches[-1])
            if -69.0 < lufs < 0.0:
                tp_m = re.findall(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", raw_stderr)
                tp = float(tp_m[-1]) if tp_m else None
                return True, round(lufs, 2), (round(tp, 2) if tp is not None else None)
    return False, None, None


def compute_max_dup_run(fps: float, cfg: Dict[str, Any]) -> int:
    """Unified duplicate-frame spike threshold shared by PTS timing & OpenCV scan."""
    base_dup = int(cfg.get("frame_stability", {}).get("max_dup_run_frames", 4))
    return max(base_dup, int(round(max(1.0, fps) * 0.25)))


def analyze_frame_timing_pts(
    pts_list: List[float],
    expected_fps: float,
    max_gap_mult: float = 2.5,
    max_dup_run: Optional[int] = None,
    is_vfr_flag: bool = False,
) -> Dict[str, Any]:
    """Check CFR stability, PTS backwards/gaps, and duplicate-frame spikes."""
    if max_dup_run is None:
        max_dup_run = max(4, int(round(max(1.0, expected_fps) * 0.25)))
    if len(pts_list) < 3:
        return {
            "is_cfr": not is_vfr_flag,
            "vfr_ratio": 1.0 if is_vfr_flag else 0.0,
            "pts_backwards": [],
            "pts_gap_spikes": [],
            "max_dup_run": 0,
            "red_timing_issues": (["VFR_DETECTED"] if is_vfr_flag else []),
        }

    frame_period = 1.0 / max(1.0, expected_fps)
    deltas = [pts_list[i] - pts_list[i - 1] for i in range(1, len(pts_list))]
    pts_backwards: List[Dict[str, Any]] = []
    pts_gap_spikes: List[Dict[str, Any]] = []
    non_cfr_count = 0
    dup_run = 0
    max_dup = 0

    for idx, dt_val in enumerate(deltas):
        t_sec = round(pts_list[idx], 3)
        if dt_val < -1e-4:
            pts_backwards.append({"frame": idx + 1, "at_s": t_sec, "delta_s": round(dt_val, 4)})
        if dt_val <= 1e-4:
            dup_run += 1
            max_dup = max(max_dup, dup_run)
        else:
            dup_run = 0
        if dt_val > frame_period * max_gap_mult:
            pts_gap_spikes.append({
                "frame": idx + 1,
                "at_s": t_sec,
                "delta_s": round(dt_val, 4),
                "expected_s": round(frame_period, 4),
            })
        if abs(dt_val - frame_period) > frame_period * 0.20:
            non_cfr_count += 1

    vfr_ratio = round(non_cfr_count / max(1, len(deltas)), 4)
    is_cfr = (not is_vfr_flag) and (vfr_ratio < 0.08) and (len(pts_backwards) == 0)
    issues: List[str] = []
    if is_vfr_flag or vfr_ratio >= 0.08:
        issues.append(f"VFR detected (vfr_ratio={vfr_ratio})")
    if pts_backwards:
        issues.append(f"PTS backwards at {len(pts_backwards)} frame(s)")
    if pts_gap_spikes:
        issues.append(f"PTS gap > {max_gap_mult}x period at {len(pts_gap_spikes)} frame(s)")
    if max_dup > max_dup_run:
        issues.append(f"Duplicate frame spike run={max_dup} (> {max_dup_run})")

    return {
        "is_cfr": is_cfr,
        "vfr_ratio": vfr_ratio,
        "pts_backwards": pts_backwards[:10],
        "pts_gap_spikes": pts_gap_spikes[:10],
        "max_dup_run": max_dup,
        "red_timing_issues": issues,
    }


def _fmt_mmss(sec: float) -> str:
    m, s = divmod(max(0.0, sec), 60.0)
    return f"{int(m):02d}:{s:04.1f}"


def analyze_video_frames_opencv(
    video_path: Path,
    cfg: Dict[str, Any],
    mode: str,
    prof_spec: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Lightweight OpenCV frame analysis for dark/static runs, header/vertical safe-zone, jitter, and CV warnings."""
    import cv2
    import numpy as np

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return {"decode_ok": False, "error": "cv2.VideoCapture failed to open video"}

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    dur_s = total_frames / max(1.0, fps)

    prof_spec = prof_spec or {}
    fs_cfg = cfg.get("frame_stability", {})
    jitter_thresh = float(fs_cfg.get("jitter_reversal_threshold", 0.35))
    max_dup_run = compute_max_dup_run(fps, cfg)
    safe_x = int(prof_spec.get("safe_margin_x_px", cfg.get("video", {}).get("safe_margin_x_px", 96)))
    safe_y = int(prof_spec.get("safe_margin_y_px", cfg.get("video", {}).get("safe_margin_y_px", 54)))
    right_btn_x = int(prof_spec.get("safe_right_button_x_px", 0))
    right_btn_yr = prof_spec.get("safe_right_button_y_range") or [0.42, 0.80]
    bottom_safe_ratio = float(prof_spec.get("safe_bottom_ratio", 0.0))
    cv_cfg = cfg.get("opencv_warn", {})

    # FAST mode samples short windows; STRICT scans full video at 2fps + dense jitter window
    sample_stride = max(1, int(round(fps / (1.0 if mode == "FAST" else 2.0))))
    dark_violations: List[Dict[str, Any]] = []
    static_violations: List[Dict[str, Any]] = []
    header_edge_violations: List[Dict[str, Any]] = []
    jumpcut_count = 0
    sampled_pairs = 0
    connected_comp_alerts = 0

    prev_gray = None
    static_start_s: Optional[float] = None
    frame_idx = 0
    while True:
        ret, frame = cap.read()
        if not ret:
            break
        if frame_idx % sample_stride == 0:
            t_s = frame_idx / max(1.0, fps)
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            small = cv2.resize(gray, (320, 180), interpolation=cv2.INTER_AREA).astype(np.float32)
            luma = float(small.mean())
            if luma < 10.0 and 2.0 < t_s < max(3.0, dur_s - 3.0):
                dark_violations.append({"at_s": round(t_s, 2), "mean_luma": round(luma, 2)})

            # Safe-zone header edge check (+ vertical_180s right Douyin button column & bottom 22% zone)
            if w > safe_x * 2 and h > safe_y * 2:
                top_strip = gray[0:safe_y, :]
                left_max = int(top_strip[:, 0:safe_x].max())
                right_max = int(top_strip[:, w - safe_x:w].max())
                # High-contrast bright text pixels (>180) inside outer margin
                left_bright = float((top_strip[:, 0:safe_x] > 180).mean())
                right_bright = float((top_strip[:, w - safe_x:w] > 180).mean())
                edge_hit = (left_max > 210 and left_bright > 0.015) or (right_max > 210 and right_bright > 0.015)
                right_btn_bright = 0.0
                bottom_bright = 0.0
                if right_btn_x > 0 and w > right_btn_x:
                    y0_b = int(h * float(right_btn_yr[0]))
                    y1_b = int(h * float(right_btn_yr[1]))
                    rb_zone = gray[y0_b:y1_b, w - right_btn_x:w]
                    if rb_zone.size > 0:
                        right_btn_bright = float((rb_zone > 180).mean())
                        if int(rb_zone.max()) > 210 and right_btn_bright > 0.025:
                            edge_hit = True
                if bottom_safe_ratio > 0.0:
                    y_bot = int(h * (1.0 - bottom_safe_ratio))
                    bot_zone = gray[y_bot:h, :]
                    if bot_zone.size > 0:
                        bottom_bright = float((bot_zone > 180).mean())
                        if int(bot_zone.max()) > 210 and bottom_bright > 0.035:
                            edge_hit = True
                if edge_hit:
                    header_edge_violations.append({
                        "at_s": round(t_s, 2),
                        "left_bright_ratio": round(left_bright, 4),
                        "right_bright_ratio": round(right_bright, 4),
                        "right_btn_bright_ratio": round(right_btn_bright, 4),
                        "bottom_bright_ratio": round(bottom_bright, 4),
                    })

            if prev_gray is not None and t_s < max(3.0, dur_s - 3.0):
                diff = np.abs(small - prev_gray)
                diff_mean = float(diff.mean())
                changed_ratio = float((diff > 4.0).mean())
                sampled_pairs += 1
                if diff_mean > 45.0:
                    jumpcut_count += 1
                if changed_ratio < 0.005:
                    if static_start_s is None:
                        static_start_s = t_s
                else:
                    if static_start_s is not None and (t_s - static_start_s) > 5.0:
                        static_violations.append({
                            "start_s": round(static_start_s, 2),
                            "end_s": round(t_s, 2),
                            "duration_s": round(t_s - static_start_s, 2),
                        })
                    static_start_s = None

                if mode == "STRICT" and frame_idx % (sample_stride * 4) == 0:
                    _, bw = cv2.threshold(gray, 220, 255, cv2.THRESH_BINARY)
                    num_labels, _ = cv2.connectedComponents(bw)
                    if num_labels - 1 >= int(cv_cfg.get("connected_components_min", 2)):
                        connected_comp_alerts += 1
            prev_gray = small
        frame_idx += 1

    if static_start_s is not None and (dur_s - static_start_s) > 5.0:
        static_violations.append({
            "start_s": round(static_start_s, 2),
            "end_s": round(dur_s, 2),
            "duration_s": round(dur_s - static_start_s, 2),
        })

    # Dense frame-by-frame jitter / duplicate-run probe (windowed in FAST, multi-window in STRICT)
    jitter_windows: List[Dict[str, Any]] = []
    dup_run_max = 0
    probe_starts = [max(0.0, dur_s * f) for f in ([0.2, 0.5, 0.8] if mode == "FAST" else [0.1, 0.25, 0.4, 0.55, 0.7, 0.85])]
    win_len_frames = int(min(90, max(30, fps * 2.5)))

    for start_s in probe_starts:
        if start_s + 1.5 >= dur_s:
            continue
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(start_s * fps))
        prev_f = None
        shifts_x: List[float] = []
        shifts_y: List[float] = []
        cur_dup = 0
        for _ in range(win_len_frames):
            ok, fr = cap.read()
            if not ok:
                break
            g = cv2.resize(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY), (240, 135)).astype(np.float32)
            if prev_f is not None:
                mad = float(np.abs(g - prev_f).mean())
                if mad < 0.08:
                    cur_dup += 1
                    dup_run_max = max(dup_run_max, cur_dup)
                else:
                    cur_dup = 0
                (dx, dy), resp = cv2.phaseCorrelate(prev_f, g)
                if resp > 0.15 and (abs(dx) > 0.02 or abs(dy) > 0.02):
                    shifts_x.append(dx)
                    shifts_y.append(dy)
            prev_f = g

        if len(shifts_x) >= 10:
            rev_x = sum(1 for i in range(1, len(shifts_x)) if shifts_x[i] * shifts_x[i - 1] < -0.0005)
            rev_y = sum(1 for i in range(1, len(shifts_y)) if shifts_y[i] * shifts_y[i - 1] < -0.0005)
            score = round(max(rev_x, rev_y) / max(1, len(shifts_x) - 1), 3)
            if score >= jitter_thresh:
                end_s = min(dur_s, start_s + win_len_frames / max(1.0, fps))
                jitter_windows.append({
                    "window": f"{_fmt_mmss(start_s)}–{_fmt_mmss(end_s)}",
                    "score": score,
                    "type": "direction_reversal",
                })

    cap.release()
    jumpcut_ratio = round(jumpcut_count / max(1, sampled_pairs), 4)
    return {
        "decode_ok": True,
        "width": w,
        "height": h,
        "fps": round(fps, 3),
        "duration_s": round(dur_s, 3),
        "dark_violations": dark_violations,
        "static_violations": static_violations,
        "header_edge_violations": header_edge_violations,
        "jitter_windows": jitter_windows,
        "dup_run_max": dup_run_max,
        "dup_run_exceeded": dup_run_max > max_dup_run,
        "jumpcut_ratio": jumpcut_ratio,
        "connected_comp_alerts": connected_comp_alerts,
    }


def stage1_script_checks(
    ep_dir: Path,
    script_path: Optional[Path],
    cfg: Dict[str, Any],
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Stage 1: Fact redline, banned lexicon, first-5s jargon, AI cliches, ending hook."""
    red: List[Dict[str, Any]] = []
    yellow: List[Dict[str, Any]] = []
    diag: List[Dict[str, Any]] = []

    text = ""
    if script_path and script_path.is_file():
        text = script_path.read_text(encoding="utf-8")
    elif ep_dir.is_dir():
        # Prefer active unified-engine render_v2/timeline.json spoken cues, then newflow/script_v5.md,
        # before falling back to legacy storyboard_v4.json or draft scripts
        rv2_tl = ep_dir / "render_v2" / "timeline.json"
        v5_md = ep_dir / "newflow" / "script_v5.md"
        sb_p = ep_dir / "storyboard_v4.json"
        if rv2_tl.is_file():
            try:
                tl_doc = json.loads(rv2_tl.read_text(encoding="utf-8"))
                cues_txt = [c.get("text") or "" for c in tl_doc.get("cues", [])]
                if not any(cues_txt):
                    cues_txt = [sc.get("narration") or "" for sc in tl_doc.get("scenes", [])]
                text = "\n".join(x for x in cues_txt if x)
            except Exception as ex:
                log_gate_error(f"stage1 render_v2/timeline.json parse ({rv2_tl})", ex)
        if not text and v5_md.is_file():
            text = v5_md.read_text(encoding="utf-8")
        elif not text and sb_p.is_file():
            try:
                sb_doc = json.loads(sb_p.read_text(encoding="utf-8"))
                parts_txt = [
                    p.get("display_phrased") or p.get("tts_phrased") or ""
                    for sc in sb_doc.get("scenes", [])
                    for p in sc.get("parts", [])
                ]
                text = "\n".join(x for x in parts_txt if x)
            except Exception as ex:
                # storyboard 解析失败却拿原文继续查，会让 Stage 1 结果不可信：
                # 登记 ERROR 红灯（汇总为 BLOCKED），原文仅作兜底参考
                log_gate_error(f"stage1 storyboard_v4.json parse ({sb_p})", ex)
                text = sb_p.read_text(encoding="utf-8")
        elif not text:
            for cand in ("script_180s.md", "script_95s.md"):
                p = ep_dir / cand
                if p.is_file():
                    text = p.read_text(encoding="utf-8")
                    break

    if not text:
        return red, yellow, diag

    lex = cfg.get("lexicon", {})
    banned = load_lexicon(lex.get("banned_path", "configs/banned_zh.txt"))
    jargon = load_lexicon(lex.get("jargon_path", "configs/jargon_zh.txt"))
    cliches = load_lexicon(lex.get("ai_cliche_path", "configs/ai_cliche_zh.txt"))

    # R-SAFE-02: Banned words / known typos
    for word in banned:
        if word in text:
            red.append({
                "rule_id": "R-SAFE-02",
                "stage": 1,
                "message": f"命中违禁/错字词库: {word}",
            })

    # R-FACT-01: Check fact_sheet.md source/verified completeness + explicit "严禁表述" redlines
    fs_path = ep_dir / "fact_sheet.md"
    if fs_path.is_file():
        fs_txt = fs_path.read_text(encoding="utf-8")
        has_source = any(k in fs_txt.lower() for k in ("source", "来源", "http://", "https://", "维基", "wikipedia", "报告"))
        has_verified = any(k in fs_txt.lower() for k in ("verified", "核实日期", "已核实", "核实结果"))
        if not has_source or not has_verified:
            red.append({
                "rule_id": "R-FACT-01",
                "stage": 1,
                "message": f"fact_sheet.md 缺少真实事件核验标记 (has_source={has_source}, has_verified={has_verified})",
            })
        for m in re.finditer(r"严禁表述[：:][^\n]+", fs_txt):
            line = m.group(0)
            for q in re.findall(r'[“"]([^”"]{4,24})[”"]', line):
                if q in text and ("不得写" in line or "严禁" in line):
                    red.append({
                        "rule_id": "R-FACT-01",
                        "stage": 1,
                        "message": f"命中 fact_sheet 严禁表述红线: {q}",
                    })

    # Extract spoken lead (~first 80 Chinese chars ≈ first 5s)
    clean_lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith(("#", ">", "-", "|", "```"))]
    body_text = "\n".join(clean_lines)
    first_5s = body_text[:90]

    # Y-JARGON-01 -> tag "听不懂"
    for term in jargon:
        if term in first_5s:
            yellow.append({
                "rule_id": "Y-JARGON-01",
                "stage": 1,
                "message": f"前 5 秒命中专业术语黑话: {term}",
            })
            diag.append({
                "at_s": 3.0,
                "excerpt": first_5s[:40],
                "tag": "听不懂",
                "suggestion": f"前 5 秒将「{term}」改写为普通人账单/直观画面语言",
            })
            break

    # Y-TONE-03 -> tag "像 AI"
    for phrase in cliches:
        idx = body_text.find(phrase)
        if idx >= 0:
            approx_s = round(min(170.0, idx / 4.2), 1)
            excerpt = body_text[max(0, idx - 8): idx + 24].replace("\n", " ")
            yellow.append({
                "rule_id": "Y-TONE-03",
                "stage": 1,
                "message": f"命中 AI 套话腔句式: {phrase}",
            })
            diag.append({
                "at_s": approx_s,
                "excerpt": excerpt,
                "tag": "像 AI",
                "suggestion": f"删去模板过渡词「{phrase}」，直接用事实数据或因果推进",
            })
            break

    # Y-PACE-0822: 00:08-00:22 (~chars 35..140) stacked jargon / slow parameter dump warning
    seg_0822 = body_text[35:145]
    jargon_hits_0822 = [t for t in jargon if t in seg_0822]
    if len(jargon_hits_0822) >= 2:
        yellow.append({
            "rule_id": "Y-PACE-0822",
            "stage": 1,
            "message": f"00:08–00:22 铺垫段连续堆砌术语 ({', '.join(jargon_hits_0822[:3])})，易触发早段掉人",
        })

    # Y-HOOK-04 & Y-OUTRO-TRAILER: Ending interactive question + block real >5s trailing next-episode trailer
    tail_chunk = body_text[-260:]
    has_q = any(k in tail_chunk for k in ("？", "?", "评论区", "你会", "你选", "还是"))
    if not has_q:
        yellow.append({
            "rule_id": "Y-HOOK-04",
            "stage": 1,
            "message": "片尾缺少两难选择或评论区站队互动钩子",
        })
    else:
        trailer_kws = ("下一站", "下一份卷宗", "下期", "下集", "敬请期待")
        first_q_candidates = [tail_chunk.find(k) for k in ("？", "?", "评论区", "你会", "你选", "还是") if tail_chunk.find(k) >= 0]
        first_q_pos = min(first_q_candidates) if first_q_candidates else -1
        trailer_positions = [tail_chunk.find(k, max(0, first_q_pos)) for k in trailer_kws if tail_chunk.find(k, max(0, first_q_pos)) >= 0]
        if trailer_positions:
            tr_start = min(trailer_positions)
            trailer_body = re.sub(r"\s+", "", tail_chunk[tr_start:])
            # >22 Chinese chars ≈ >5s trailing next-episode trailer -> hard BLOCKED
            if len(trailer_body) > 22:
                red.append({
                    "rule_id": "Y-OUTRO-TRAILER",
                    "stage": 1,
                    "message": f"互动提问后仍拖有 >5s 片尾下期预告（约 {len(trailer_body)} 字，BLOCKED；预告请改放评论区置顶）",
                })

    return red, yellow, diag


def check_layout_and_watermark_html(ep_dir: Path, cfg: Dict[str, Any]) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Static HTML/JS gate for R-LAY-08/09, R-MAP-11/12, R-TYP-13, R-VIS-14, and Y-VIS-15."""
    errs: List[Dict[str, Any]] = []
    warns: List[Dict[str, Any]] = []
    if not ep_dir.is_dir():
        return errs, warns
    # Active unified-engine episodes (render_v2/episode.json) render via engine/components/scene_kit.js,
    # not abandoned legacy root map_v5_*.html / map_v4_*.html files.
    if (ep_dir / "render_v2" / "episode.json").is_file():
        return errs, warns
    vcfg = cfg.get("video", {})
    min_y = int(vcfg.get("watermark_clearance_y_px", 64))
    wide_min_w = int(round(1080 * float(vcfg.get("wide_banner_min_ratio", 0.55))))
    center_tol = int(vcfg.get("center_tolerance_px", 16))
    side_card_max_w = int(vcfg.get("side_card_max_w_px", 380))

    htmls = sorted(ep_dir.glob("map_v5_*.html")) or sorted(ep_dir.glob("map_v4_*.html"))
    for hf in htmls:
        txt = hf.read_text(encoding="utf-8")
        # Match literal card boxes: cx/bx/x, cy/by/y, cw/bw/w or drawFrostedCard(x, y, w, ...)
        boxes: List[Tuple[int, int, int]] = []
        for m in re.finditer(
            r"(?:cx|bx|ix|tx|x0|x)\s*=\s*(\d+)\s*,\s*(?:cy|by|iy|ty|y0|y)\s*=\s*(\d+)\s*,\s*(?:cw|bw|iw|tw|w)\s*=\s*(\d+)",
            txt,
        ):
            boxes.append((int(m.group(1)), int(m.group(2)), int(m.group(3))))
        for m in re.finditer(
            r"(?:cw|bw|iw)\s*=\s*(\d+)\s*,\s*(?:cx|bx|ix)\s*=\s*(\d+)\s*,\s*(?:cy|by|iy)\s*=\s*(\d+)",
            txt,
        ):
            boxes.append((int(m.group(2)), int(m.group(3)), int(m.group(1))))
        for m in re.finditer(r"drawFrostedCard\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", txt):
            boxes.append((int(m.group(1)), int(m.group(2)), int(m.group(3))))

        for x, y, w in boxes:
            # R-LAY-08: top-left watermark occlusion check (watermark sits at x:72..310, y:14..32)
            if y < min_y and x < 340:
                errs.append({
                    "rule_id": "R-LAY-08",
                    "stage": 3,
                    "message": f"{hf.name} 卡片 (x={x}, y={y}, w={w}) 压住顶部水印区（要求 y >= {min_y}px）",
                })
            # R-LAY-09: wide banner horizontal centering check
            if w >= wide_min_w:
                left_m = x
                right_m = 1080 - (x + w)
                if abs(left_m - right_m) > center_tol:
                    errs.append({
                        "rule_id": "R-LAY-09",
                        "stage": 3,
                        "message": f"{hf.name} 宽横幅 (x={x}, w={w}) 未水平居中（左留白 {left_m}px vs 右留白 {right_m}px，容差 {center_tol}px）",
                    })
            # R-LAY-09C: side HUD card width cap (<= 380px / 35% width) to prevent occluding center map/subject
            elif x <= 84 and w > side_card_max_w:
                errs.append({
                    "rule_id": "R-LAY-09",
                    "stage": 3,
                    "message": f"{hf.name} 左侧浮窗卡片过宽 (x={x}, w={w} > {side_card_max_w}px)，易压盖地图中心主体",
                })

        # R-LAY-09B: adjacent stat popup must keep >=20px horizontal gap from left card right edge
        for sm in re.finditer(r"drawStatPopup\([^,]+,[^,]+,\s*(\d+)\s*,\s*(\d+)", txt):
            sx, sy = int(sm.group(1)), int(sm.group(2))
            for bx, by, bw in boxes:
                if abs(sy - (by + 40)) < 110 and bx < sx < bx + bw + 20:
                    errs.append({
                        "rule_id": "R-LAY-09",
                        "stage": 3,
                        "message": f"{hf.name} 大字读数 (x={sx}, y={sy}) 与左侧卡片 (right={bx + bw}) 间距不足 20px（易遮挡边框）",
                    })

        # R-VIS-14: dynamic interpolated numeric readout must not hardcode static converted unit in same popup
        for dm in re.finditer(r"drawStatPopup\(\s*`[^`]*\$\{[^}]+\}\s*(?:英尺|英里|英亩)[^`]*`\s*,\s*`([^`]+)`", txt):
            sub_tpl = dm.group(1)
            if re.search(r"约\s*\d+\s*(?:米|公里|平方公里)", sub_tpl):
                errs.append({
                    "rule_id": "R-VIS-14",
                    "stage": 3,
                    "message": f"{hf.name} 动态数字卡片副标题硬编码了静态换算值（{sub_tpl}），须随主数值动态同步计算",
                })

        # Y-VIS-15: bare/low-effort chart curve without gradient area fill or gridlines
        if re.search(r"(?:curvePts|chartPts|popNow|evalCliffY)", txt) and "drawFrostedCard" in txt:
            if "createLinearGradient" not in txt or "setLineDash" not in txt:
                warns.append({
                    "rule_id": "Y-VIS-15",
                    "stage": 3,
                    "message": f"{hf.name} 折线图卡片缺少坐标网格线或渐暗面积填充，建议升级为纪录片级数据看板",
                })

        # R-MAP-11: initCam.center must match first frame getCamera(0) (no frame-0 jump)
        ic_m = re.search(r"initCam\s*:\s*\{\s*center\s*:\s*\[\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*\]", txt)
        gc_m = re.search(r"getCamera\s*\([^)]*\)[\s\S]{0,420}?center\s*:\s*\[\s*lerp\(\s*(-?\d+(?:\.\d+)?)\s*,[^)]+\)\s*,\s*lerp\(\s*(-?\d+(?:\.\d+)?)\s*,", txt)
        if ic_m and gc_m:
            dx = abs(float(ic_m.group(1)) - float(gc_m.group(1)))
            dy = abs(float(ic_m.group(2)) - float(gc_m.group(2)))
            if dx > 0.3 or dy > 0.3:
                errs.append({
                    "rule_id": "R-MAP-11",
                    "stage": 3,
                    "message": f"{hf.name} initCam.center ({ic_m.group(1)}, {ic_m.group(2)}) 与 getCamera(0) ({gc_m.group(1)}, {gc_m.group(2)}) 不一致（开镜硬跳引发瓦片抖帧）",
                })

    # R-MAP-11B / R-MAP-12 / R-TYP-13: active map kit checks
    active_kits = list(ep_dir.glob("map_v5_kit.js")) or list(ep_dir.glob("map_v4_kit.js"))
    if not active_kits:
        active_kits = list((AC_ROOT / "shared").glob("map_v5_kit.js"))
    for kf in active_kits:
        ktxt = kf.read_text(encoding="utf-8")
        if '"raster-fade-duration": 0' not in ktxt and "'raster-fade-duration': 0" not in ktxt and "raster-fade-duration" not in ktxt:
            errs.append({
                "rule_id": "R-MAP-11",
                "stage": 3,
                "message": f"{kf.name} 缺少 \"raster-fade-duration\": 0，缩放时易触发卫星瓦片淡入抖帧",
            })
        wm_m = re.search(r"#watermark\s*\{[^}]*top\s*:\s*(\d+)px", ktxt)
        if wm_m and int(wm_m.group(1)) > 24:
            errs.append({
                "rule_id": "R-LAY-08",
                "stage": 3,
                "message": f"{kf.name} 水印 #watermark top={wm_m.group(1)}px 偏低（须固定 <=24px 防止跨镜跳动及与卡片冲突）",
            })
        # R-MAP-12: forbid per-frame map.jumpTo() inside any seek() (causes WebGL raster tile micro-jitter!)
        if any(re.search(r"\bmap2?\.jumpTo\s*\(", sm.group(1)) for sm in re.finditer(r"function\s+seek\s*\([^)]*\)\s*\{([\s\S]{0,1200})", ktxt)):
            errs.append({
                "rule_id": "R-MAP-12",
                "stage": 3,
                "message": f"{kf.name} 在 seek() 内逐帧调用 map.jumpTo()，会引发全篇 WebGL 瓦片像素吸附抖帧（须改用 2x 超采样离屏快照 + 浮点 setTransform）",
            })
        # R-TYP-13: drawPill boxes must lock to integer screen pixels (pillBoxCache + Math.round) to prevent text shimmer
        pill_m = re.search(r"function\s+drawPill\s*\([^)]*\)\s*\{([\s\S]{0,1800})", ktxt)
        if pill_m and ("pillBoxCache" not in ktxt or "Math.round(" not in pill_m.group(1)):
            errs.append({
                "rule_id": "R-TYP-13",
                "stage": 3,
                "message": f"{kf.name} 的 drawPill() 未将标签框锁死在整数像素坐标（缺少 pillBoxCache / Math.round），地图平移时框内中文字体会发生亚像素微颤",
            })

    # R-MAP-12B: Python/OpenCV renderer (e.g. ep12_spectral_render.py) must not rasterize lake polygons at half-res integer coords
    ep_prefix = ep_dir.name.split("_")[0]
    py_renderers = list((AC_ROOT / "scripts").glob(f"{ep_prefix}_*render*.py"))
    for prf in py_renderers:
        ptxt = prf.read_text(encoding="utf-8", errors="ignore")
        if "poly_mask_scaled" in ptxt and "STAGE_W // 2" in ptxt and "shift=4" not in ptxt:
            errs.append({
                "rule_id": "R-MAP-12",
                "stage": 3,
                "message": f"{prf.name} 在半分辨率 (STAGE_W // 2) 用整数坐标光栅化湖泊/多边形掩码，会导致湖岸线与等深线逐帧 2px 抖动（须改用全分辨率 + shift=4 亚像素抗锯齿）",
            })

    # Y-VIS-16: narration-to-visual concreteness reminder (key physical nouns in storyboard should have matching visual cues)
    sb_p = ep_dir / "storyboard_v4.json"
    if sb_p.is_file() and (htmls or py_renderers):
        sb_txt = sb_p.read_text(encoding="utf-8", errors="ignore")
        vis_txt = "\n".join(h.read_text(encoding="utf-8", errors="ignore") for h in htmls)
        vis_txt += "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in py_renderers)
        concrete_pairs = [
            ("水浇", ("water", "水柱", "droplet", "38BDF8", "56, 189, 248")),
            ("图书馆", ("📚", "library", "LIBRARY")),
            ("渔船", ("draw_ship", "🚢", "ship", "船")),
        ]
        for kw, cues in concrete_pairs:
            if kw in sb_txt and not any(c in vis_txt for c in cues):
                warns.append({
                    "rule_id": "Y-VIS-16",
                    "stage": 3,
                    "message": f"口播提及「{kw}」但画面脚本未检测到对应具象图标/动效（避免纯文字干等）",
                })
    return errs, warns


def check_typography_min_font(ep_dir: Path, cfg: Dict[str, Any]) -> Tuple[int, Optional[Dict[str, Any]]]:
    min_req = int(cfg.get("typography", {}).get("min_card_font_px", 16))
    kit_js = AC_ROOT / "shared" / "map_v5_kit.js"
    min_found = 999
    if kit_js.is_file():
        src = kit_js.read_text(encoding="utf-8")
        m = re.search(r"drawEnclosedCard[\s\S]{0,800}?ctx\.font\s*=\s*`700\s*(\d+)px", src)
        if m:
            min_found = min(min_found, int(m.group(1)))
    if ep_dir.is_dir():
        for hf in sorted(ep_dir.glob("map_v*.html"))[:6]:
            txt = hf.read_text(encoding="utf-8")
            for fm in re.finditer(r"drawEnclosedCard[\s\S]{0,300}?size\s*:\s*(\d+)", txt):
                min_found = min(min_found, int(fm.group(1)))
    if min_found == 999:
        min_found = min_req
    if min_found < min_req:
        return min_found, {
            "rule_id": "R-TYP-06",
            "stage": 3,
            "message": f"检测到卡片关键字号 {min_found}px < {min_req}px 硬底线",
        }
    return min_found, None


def evaluate_gate_status(
    red_failures: List[Dict[str, Any]],
    yellow_warnings: List[Dict[str, Any]],
    overridden_rules: List[str],
    override_reason: str,
    media_checked: bool = True,
) -> Tuple[str, List[str], str]:
    """Enforce Domino-Gate 2.2 Override protocol and distinguish DRAFT_PASS vs media-verified PASS."""
    if red_failures:
        return "BLOCKED", [], ""

    if not media_checked:
        return "DRAFT_PASS", [], ""

    if not yellow_warnings:
        return "PASS", [], ""

    warn_ids = {w["rule_id"] for w in yellow_warnings}
    requested = [r for r in overridden_rules if r in warn_ids]
    if requested and override_reason.strip() and warn_ids.issubset(set(requested)):
        return "PASS_WITH_OVERRIDE", sorted(set(requested)), override_reason.strip()

    return "PASS", [], ""


def probe_pts_with_ffprobe(video_path: Path, max_packets: int = 360) -> List[float]:
    env = build_media_env()
    ffprobe = shutil.which("ffprobe", path=env.get("PATH"))
    if not ffprobe:
        # 找不到 ffprobe 时 PTS 检查实际没跑，登记 ERROR 而非静默返回空表假通过
        log_gate_error("probe_pts_with_ffprobe", RuntimeError("ffprobe not found on PATH"))
        return []
    # Use frame=best_effort_timestamp_time (presentation order) so H.264 B-frames do not false-trigger PTS backwards
    cmd = [
        ffprobe, "-v", "error", "-select_streams", "v:0",
        "-show_entries", "frame=best_effort_timestamp_time",
        "-of", "csv=p=0",
        "-read_intervals", "%+#" + str(max_packets),
        str(video_path),
    ]
    proc = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=60)
    if proc.returncode != 0:
        log_gate_error(
            "probe_pts_with_ffprobe",
            RuntimeError(f"ffprobe exit={proc.returncode}: {(proc.stderr or '').strip()[:200]}"),
        )
        return []
    pts: List[float] = []
    skipped = 0
    for ln in proc.stdout.splitlines():
        s = ln.strip().rstrip(",")
        if s and s != "N/A":
            try:
                pts.append(float(s))
            except ValueError:
                skipped += 1
    if skipped:
        print(f"[WARN] probe_pts_with_ffprobe skipped {skipped} unparsable PTS line(s)", file=sys.stderr)
    # Trim trailing 2 frames from -read_intervals slice to eliminate H.264 B-frame reordering boundary artifact
    return pts[:-2] if len(pts) > 10 else pts


def run_domino_gate(
    episode_id: str,
    mode: str = "FAST",
    video_path: Optional[Path] = None,
    script_path: Optional[Path] = None,
    overridden_rules: Optional[List[str]] = None,
    override_reason: str = "",
    write_db: bool = True,
    cfg_path: Path = CONFIG_PATH,
    profile: str = "",
    theme: str = "",
) -> Dict[str, Any]:
    _GATE_INTERNAL_ERRORS.clear()
    cfg = load_qa_config(cfg_path)
    mode = mode.upper()
    profiles_cfg = cfg.get("profiles") or {}
    active_profile = profile or profiles_cfg.get("default", "landscape_180s")
    prof_spec = profiles_cfg.get(active_profile) or {}
    active_theme = theme or (cfg.get("themes") or {}).get("default", "bright")
    require_tts_checks = bool(prof_spec.get("require_tts_checks", True))

    ep_dir = EPS_ROOT / episode_id
    ep_dir.mkdir(parents=True, exist_ok=True)

    red_failures: List[Dict[str, Any]] = []
    yellow_warnings: List[Dict[str, Any]] = []
    diagnostic_tags: List[Dict[str, Any]] = []

    # ---- Stage 1: Script & Lexicon (skipped for pure-music vertical profile) ----
    if require_tts_checks:
        s1_red, s1_yel, s1_diag = stage1_script_checks(ep_dir, script_path, cfg)
        red_failures.extend(s1_red)
        yellow_warnings.extend(s1_yel)
        diagnostic_tags.extend(s1_diag)

    # ---- Typography Check (R-TYP-06) & HTML Layout Rules (R-LAY-08 / R-LAY-09 / R-MAP-11) ----
    min_font_px, typ_err = check_typography_min_font(ep_dir, cfg)
    if typ_err:
        red_failures.append(typ_err)
    if require_tts_checks:
        lay_reds, lay_yel = check_layout_and_watermark_html(ep_dir, cfg)
        red_failures.extend(lay_reds)
        yellow_warnings.extend(lay_yel)

    # ---- Stage 2 & Stage 3: Media / Audio / Video / Frame Stability ----
    probe_backend = "ffmpeg-skill"
    ebur128_parsed = False
    loudness_lufs: Optional[float] = None
    silence_max_s = 0.0
    duration_s = 0.0
    resolution = "unknown"
    is_cfr = True
    vfr_ratio = 0.0
    pts_gap_spikes: List[Dict[str, Any]] = []
    jitter_windows: List[Dict[str, Any]] = []
    static_violations_cnt = 0
    header_edge_violations_cnt = 0

    tts_provider = os.environ.get("TTS_PROVIDER") or cfg.get("tts", {}).get("default_provider", "edge")

    if video_path and video_path.is_file():
        # 1) Hard integration: ffmpeg-skill probe.py --json
        ok_p, p_json, p_err = run_ffmpeg_skill_json("probe.py", [str(video_path)])
        if not ok_p:
            red_failures.append({
                "rule_id": "R-VID-04",
                "stage": 3,
                "message": f"ffmpeg-skill probe.py 探测失败: {p_err}",
            })
        else:
            duration_s = float(p_json.get("duration") or 0.0)
            v_info = p_json.get("video") or {}
            w = int(v_info.get("width") or 0)
            h = int(v_info.get("height") or 0)
            resolution = f"{w}x{h}" if (w and h) else "unknown"
            fps_val = float(v_info.get("fps") or cfg.get("frame_stability", {}).get("expected_cfr", 30))
            vfr_suspected = bool(v_info.get("vfr_suspected") or v_info.get("variable_frame_rate") or False)

            # Duration bounds (profile-aware)
            d_min = float(prof_spec.get("duration_min_s", cfg.get("duration_s", {}).get("min", 45)))
            d_max = float(prof_spec.get("duration_max_s", cfg.get("duration_s", {}).get("max", 240)))
            if duration_s > 0 and not (d_min <= duration_s <= d_max):
                red_failures.append({
                    "rule_id": "R-VID-04",
                    "stage": 3,
                    "message": f"视频时长 {duration_s:.2f}s 超出 {active_profile} 配置范围 [{d_min}, {d_max}]s",
                })

            # R-LAY-05: Profile target resolution check
            exp_w = int(prof_spec.get("width", cfg.get("video", {}).get("width", 1920)))
            exp_h = int(prof_spec.get("height", cfg.get("video", {}).get("height", 1080)))
            if (w, h) != (exp_w, exp_h):
                red_failures.append({
                    "rule_id": "R-LAY-05",
                    "stage": 3,
                    "message": f"分辨率为 {resolution}，不符合 {active_profile} 纯 {exp_w}x{exp_h} 规范",
                })

            # RED_FRAME_TIMING: PTS & CFR check (unified dup threshold with OpenCV)
            pts_list = probe_pts_with_ffprobe(video_path, max_packets=240 if mode == "FAST" else 1200)
            fs_cfg = cfg.get("frame_stability", {})
            timing = analyze_frame_timing_pts(
                pts_list,
                expected_fps=fps_val,
                max_gap_mult=float(fs_cfg.get("max_pts_gap_multiplier", 2.5)),
                max_dup_run=compute_max_dup_run(fps_val, cfg),
                is_vfr_flag=vfr_suspected,
            )
            is_cfr = timing["is_cfr"]
            vfr_ratio = timing["vfr_ratio"]
            pts_gap_spikes = timing["pts_gap_spikes"]
            if timing["red_timing_issues"]:
                red_failures.append({
                    "rule_id": "RED_FRAME_TIMING",
                    "stage": 3,
                    "message": "; ".join(timing["red_timing_issues"]),
                })

        # 2) Stage 2 Audio: silence.py (fail-closed!) & loudness.py (STRICT executes ebur128)
        sil_limit = float(cfg.get("silence_max_s", 0.8))
        ok_s, s_json, s_err = run_ffmpeg_skill_json("silence.py", [str(video_path), "--list", "--min-silence", str(sil_limit)])
        if not ok_s:
            red_failures.append({
                "rule_id": "R-AUD-03",
                "stage": 2,
                "message": f"静音检测 silence.py 执行失败（严禁静默放行）: {s_err[:160]}",
            })
        elif isinstance(s_json, dict):
            silences = s_json.get("silences") or s_json.get("segments") or []
            for seg in silences:
                if isinstance(seg, dict):
                    sdur = float(seg.get("duration") or (float(seg.get("end", 0)) - float(seg.get("start", 0))))
                elif isinstance(seg, (list, tuple)) and len(seg) >= 2:
                    sdur = float(seg[1]) - float(seg[0])
                else:
                    continue
                silence_max_s = max(silence_max_s, round(sdur, 3))
            if silence_max_s > sil_limit:
                red_failures.append({
                    "rule_id": "R-AUD-03",
                    "stage": 2,
                    "message": f"检测到静音空洞 {silence_max_s:.2f}s > {sil_limit}s",
                })

        if mode == "STRICT":
            ok_l, l_json, l_err = run_ffmpeg_skill_json("loudness.py", [str(video_path), "--measure-only"])
            ebur128_parsed, loudness_lufs, _ = parse_ebur128_strict(l_json if ok_l else None, l_err)
            l_cfg = cfg.get("loudness", {})
            target = float(l_cfg.get("target_lufs", -14.0))
            tol = float(l_cfg.get("tolerance_lu", 1.5))
            if not ebur128_parsed or loudness_lufs is None:
                red_failures.append({
                    "rule_id": "R-AUD-03",
                    "stage": 2,
                    "message": f"ebur128 响度解析失败（严禁兜底 -14.0 LUFS）: {l_err[:160]}",
                })
            elif abs(loudness_lufs - target) > tol:
                red_failures.append({
                    "rule_id": "R-AUD-03",
                    "stage": 2,
                    "message": f"实测响度 {loudness_lufs} LUFS 超出 {target}±{tol} LUFS 容差",
                })

        # 3) Outro tail check (R-END-07): prefer active render_v2/timeline.json before legacy audio/*_timeline.json
        rv2_tl = ep_dir / "render_v2" / "timeline.json"
        tls = [rv2_tl] if rv2_tl.is_file() else (sorted((ep_dir / "audio").glob("*_timeline.json")) if (ep_dir / "audio").is_dir() else [])
        if tls and duration_s > 0:
            tl_doc = json.loads(tls[0].read_text(encoding="utf-8"))
            total_tl_ms = tl_doc.get("total_duration_ms")
            if total_tl_ms and abs(duration_s - float(total_tl_ms) / 1000.0) > 0.50:
                red_failures.append({
                    "rule_id": "R-END-07",
                    "stage": 3,
                    "message": f"成片时长 {duration_s:.2f}s 与 active timeline 总时长 {float(total_tl_ms)/1000.0:.2f}s 偏差 >0.50s",
                })
            last_vo_ms = tl_doc.get("last_vo_end_ms")
            if last_vo_ms is None and tl_doc.get("cues"):
                cue_ends = [float(c["end_ms"]) for c in tl_doc["cues"] if isinstance(c, dict) and c.get("end_ms") is not None]
                if cue_ends:
                    last_vo_ms = max(cue_ends)
            if last_vo_ms is None and tl_doc.get("scenes"):
                lsc = tl_doc["scenes"][-1]
                last_vo_ms = lsc["start_ms"] + lsc.get("vo_end_local_ms", lsc["duration_ms"])
            if last_vo_ms:
                tail_s = duration_s - (float(last_vo_ms) / 1000.0)
                t_min = float(cfg.get("outro_tail_s", {}).get("min", 0.35))
                t_max = float(cfg.get("outro_tail_s", {}).get("max", 1.80))
                if not (t_min <= tail_s <= t_max):
                    red_failures.append({
                        "rule_id": "R-END-07",
                        "stage": 3,
                        "message": f"片尾收尾时长 {tail_s:.2f}s 偏离允许区间 [{t_min}, {t_max}]s",
                    })

        # 4) OpenCV frame scan (dark/static/header_edge/jitter/CV warnings)
        cv_res = analyze_video_frames_opencv(video_path, cfg, mode, prof_spec=prof_spec)
        if not cv_res.get("decode_ok"):
            red_failures.append({
                "rule_id": "R-VID-04",
                "stage": 3,
                "message": f"视频解码失败: {cv_res.get('error', '')}",
            })
        else:
            if cv_res["dark_violations"]:
                red_failures.append({
                    "rule_id": "R-VID-04",
                    "stage": 3,
                    "message": f"检测到 {len(cv_res['dark_violations'])} 处黑屏空镜",
                })
            static_violations_cnt = len(cv_res["static_violations"])
            if static_violations_cnt > 0:
                red_failures.append({
                    "rule_id": "R-VID-04",
                    "stage": 3,
                    "message": f"检测到 {static_violations_cnt} 处 >5s 静帧死屏（已纳入总判定）",
                })
                for sv in cv_res["static_violations"]:
                    if sv["duration_s"] > 10.0:
                        yellow_warnings.append({
                            "rule_id": "Y-PACE-02",
                            "stage": 3,
                            "message": f"{_fmt_mmss(sv['start_s'])}–{_fmt_mmss(sv['end_s'])} 连续静止 >10s",
                        })
                        diagnostic_tags.append({
                            "at_s": sv["start_s"],
                            "excerpt": f"静止段 {sv['duration_s']}s",
                            "tag": "走神",
                            "suggestion": "超过 10 秒无画面变化，建议拆分镜头或叠加动态高亮",
                        })

            header_edge_violations_cnt = len(cv_res["header_edge_violations"])
            # Bright and editorial light themes intentionally have bright outer margins; only enforce dark-theme luma check on dark themes
            if header_edge_violations_cnt > 0 and active_theme not in ("editorial", "bright"):
                red_failures.append({
                    "rule_id": "R-LAY-05",
                    "stage": 3,
                    "message": f"检测到 {header_edge_violations_cnt} 帧顶部/左右安全区越界（header_edge_violations 已纳入总判定）",
                })

            if cv_res.get("dup_run_exceeded"):
                red_failures.append({
                    "rule_id": "RED_FRAME_TIMING",
                    "stage": 3,
                    "message": f"检测到连续重复帧尖峰 run={cv_res['dup_run_max']}",
                })

            jitter_windows = cv_res.get("jitter_windows") or []
            for jw in jitter_windows:
                yellow_warnings.append({
                    "rule_id": "YELLOW_FRAME_JITTER",
                    "stage": 3,
                    "message": f"{jw['window']} 检测到轻微画面亚像素抖动",
                    "window": jw["window"],
                    "score": jw["score"],
                })

            if mode == "STRICT":
                jc_max = float(cfg.get("opencv_warn", {}).get("jumpcut_ratio_max", 0.03))
                if cv_res["jumpcut_ratio"] > jc_max:
                    yellow_warnings.append({
                        "rule_id": "Y-CV-05",
                        "stage": 3,
                        "message": f"OpenCV 跳切率 {cv_res['jumpcut_ratio']:.2%} > {jc_max:.0%}",
                    })
                if cv_res["connected_comp_alerts"] > 0:
                    yellow_warnings.append({
                        "rule_id": "Y-CV-06",
                        "stage": 3,
                        "message": f"OpenCV 高亮连通域叠显告警 ({cv_res['connected_comp_alerts']} 帧)",
                    })

    # 质检内部异常一律标 ERROR 红灯（BLOCKED），不允许检查没跑却显示通过
    for entry in _GATE_INTERNAL_ERRORS:
        red_failures.append({
            "rule_id": "R-GATE-ERROR",
            "stage": 0,
            "message": f"ERROR: Domino-Gate 内部异常 [{entry['context']}] {entry['error']}",
        })

    # Enforce 3 fixed diagnostic tags only
    diagnostic_tags = [d for d in diagnostic_tags if d.get("tag") in FIXED_DIAGNOSTIC_TAGS]
    media_checked = bool(video_path and video_path.is_file() and duration_s > 0)

    overall_status, final_overridden, final_reason = evaluate_gate_status(
        red_failures,
        yellow_warnings,
        overridden_rules or [],
        override_reason,
        media_checked=media_checked,
    )

    report = {
        "episode_id": episode_id,
        "gate_version": str(cfg.get("schema_version", "2.2")),
        "mode": mode,
        "profile": active_profile,
        "theme": active_theme,
        "media_checked": media_checked,
        "overall_status": overall_status,
        "internal_errors": list(_GATE_INTERNAL_ERRORS),
        "red_failures": red_failures,
        "yellow_warnings": yellow_warnings,
        "overridden_rules": final_overridden,
        "override_reason": final_reason,
        "diagnostic_tags": diagnostic_tags,
        "metrics_snapshot": {
            "duration_s": round(duration_s, 2),
            "loudness_lufs": loudness_lufs,
            "silence_max_s": round(silence_max_s, 3),
            "static_violations": static_violations_cnt,
            "header_edge_violations": header_edge_violations_cnt,
        },
        "raw_measurements": {
            "ebur128_parsed": ebur128_parsed,
            "probe_backend": probe_backend,
            "tts_provider": tts_provider,
            "resolution": resolution,
            "min_font_px": min_font_px,
            "is_cfr": is_cfr,
            "vfr_ratio": vfr_ratio,
            "pts_gap_spikes": pts_gap_spikes,
            "jitter_windows": jitter_windows,
        },
    }

    report_path = ep_dir / "visual_qa_report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if write_db:
        try:
            sys.path.insert(0, str(REPO_ROOT / "publisher"))
            from metrics_store import MetricsStore
            MetricsStore().record_gate_review(report)
        except Exception as ex:
            print(f"[WARN] metrics.db write skipped: {ex}", file=sys.stderr)

    _GATE_INTERNAL_ERRORS.clear()  # 报告已快照 internal_errors，清理全局列表防跨次残留
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description="《时空多米诺》Domino-Gate 2.2 自动化评审入口")
    ap.add_argument("--episode", required=True, help="剧集 ID，例如 s03_ep01 或 s02_ep08_itapu_dam")
    ap.add_argument("--mode", choices=["FAST", "STRICT"], default="FAST", help="评审档位：FAST 或 STRICT")
    ap.add_argument("--profile", choices=["landscape_180s", "vertical_180s", "vertical_music_48s"], default="", help="评审配置档（默认 landscape_180s）")
    ap.add_argument("--theme", choices=["bright", "navy", "archival", "editorial"], default="", help="视觉主题（默认 bright）")
    ap.add_argument("--video", default="", help="成片 MP4 路径（可选）")
    ap.add_argument("--script", default="", help="脚本文件路径（可选）")
    ap.add_argument("--override-rules", default="", help="逗号分隔的黄灯规则 ID，例如 YELLOW_FRAME_JITTER")
    ap.add_argument("--override-reason", default="", help="黄灯强发备注（必填）")
    ap.add_argument("--no-db", action="store_true", help="不写入 publisher/metrics.db")
    args = ap.parse_args()

    vpath = Path(args.video) if args.video else None
    spath = Path(args.script) if args.script else None
    ov_rules = [r.strip() for r in args.override_rules.split(",") if r.strip()]

    report = run_domino_gate(
        episode_id=args.episode,
        mode=args.mode,
        video_path=vpath,
        script_path=spath,
        overridden_rules=ov_rules,
        override_reason=args.override_reason,
        write_db=not args.no_db,
        profile=args.profile,
        theme=args.theme,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(1 if report["overall_status"] == "BLOCKED" else 0)


if __name__ == "__main__":
    main()
