#!/usr/bin/env python3
"""《异常坐标》短视频生产控制面板（零侵入 engine/ 外壳）。

启动方式（在 anomaly-coordinates/ 或仓库根目录均可）：
  streamlit run anomaly-coordinates/studio_app.py
"""
from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import streamlit as st

AC_ROOT = Path(__file__).resolve().parent
REPO_ROOT = AC_ROOT.parent
EPISODES_DIR = AC_ROOT / "data" / "episodes"
STUDIO_OUT_DIR = AC_ROOT / "output"
STUDIO_LOGS_DIR = STUDIO_OUT_DIR / "studio_logs"
PID_LOCK_FILE = STUDIO_OUT_DIR / ".studio_render.pid"
PUBLISHER_APP = REPO_ROOT / "publisher" / "app.py"

st.set_page_config(
    page_title="异常坐标 · 短视频生产面板",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------------------------
# Process Lock & Async Runner Helpers
# ---------------------------------------------------------------------------
def _is_pid_alive(pid: int) -> bool:
    if not pid or pid <= 0:
        return False
    if sys.platform == "win32":
        try:
            r = subprocess.run(
                ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
                capture_output=True, text=True, timeout=5,
            )
            return f'"{pid}"' in r.stdout
        except Exception:
            return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def read_lock() -> dict | None:
    if not PID_LOCK_FILE.exists():
        return None
    try:
        data = json.loads(PID_LOCK_FILE.read_text(encoding="utf-8"))
    except Exception:
        return None
    if _is_pid_alive(int(data.get("pid", 0))):
        return data
    # Stale lock -> clean up
    try:
        PID_LOCK_FILE.unlink(missing_ok=True)
    except Exception:
        pass
    return None


def kill_active_task() -> str:
    lock = read_lock()
    if not lock:
        PID_LOCK_FILE.unlink(missing_ok=True)
        return "当前无运行中的任务。"
    pid = int(lock["pid"])
    try:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"],
                           capture_output=True, text=True, timeout=10)
        else:
            os.killpg(os.getpgid(pid), signal.SIGTERM)
    except Exception as exc:
        return f"中止进程 {pid} 时出错：{exc}"
    finally:
        PID_LOCK_FILE.unlink(missing_ok=True)
    return f"已中止任务 PID={pid} 并释放并发锁。"


def launch_cli_task(slug: str, mode: str, cmd: list[str], cwd: Path = AC_ROOT) -> tuple[bool, str]:
    existing = read_lock()
    if existing:
        return False, f"已有渲染任务在运行（PID={existing['pid']} · {existing['slug']} · {existing['mode']}），请先等待完成或点击中止。"
    STUDIO_LOGS_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_path = STUDIO_LOGS_DIR / f"{slug}_{mode}_{ts}.log"
    log_fh = open(log_path, "w", encoding="utf-8", buffering=1)
    log_fh.write(f"[STUDIO] {datetime.now().isoformat(timespec='seconds')} CWD={cwd}\n")
    log_fh.write(f"[STUDIO] CMD={' '.join(cmd)}\n\n")
    log_fh.flush()

    kwargs: dict = {
        "cwd": str(cwd),
        "stdout": log_fh,
        "stderr": subprocess.STDOUT,
        "stdin": subprocess.DEVNULL,
    }
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True

    proc = subprocess.Popen(cmd, **kwargs)
    lock_payload = {
        "pid": proc.pid,
        "slug": slug,
        "mode": mode,
        "cmd": cmd,
        "log_path": str(log_path),
        "started_at": datetime.now().isoformat(timespec="seconds"),
    }
    STUDIO_OUT_DIR.mkdir(parents=True, exist_ok=True)
    PID_LOCK_FILE.write_text(json.dumps(lock_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    st.session_state["last_log_path"] = str(log_path)
    return True, f"已启动后台任务（PID={proc.pid}），日志：{log_path.name}"


def open_local_folder(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        os.startfile(str(path))  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])


# ---------------------------------------------------------------------------
# Episode Discovery & Asset Inspection
# ---------------------------------------------------------------------------
def discover_episodes() -> tuple[list[dict], list[Path]]:
    ready: list[dict] = []
    drafts: list[Path] = []
    if not EPISODES_DIR.exists():
        return ready, drafts
    for ep_dir in sorted(EPISODES_DIR.iterdir()):
        if not ep_dir.is_dir():
            continue
        ep_json = ep_dir / "render_v2" / "episode.json"
        if not ep_json.exists():
            alt = ep_dir / "episode.json"
            ep_json = alt if alt.exists() else None
        if ep_json is None:
            drafts.append(ep_dir)
            continue
        try:
            cfg = json.loads(ep_json.read_text(encoding="utf-8"))
        except Exception:
            drafts.append(ep_dir)
            continue
        base = ep_json.parent
        audio_dir = base / "audio"
        out_dir = base / "output"
        has_storyboard = bool(list(base.glob("storyboard*.md")) or list(ep_dir.glob("storyboard*.md")))
        has_audio_parts = bool(list(audio_dir.glob("*.b64.part*"))) if audio_dir.exists() else False
        has_audio_mp3 = (base / cfg.get("audio", "")).exists() if cfg.get("audio") else False
        has_srt = (base / cfg.get("subtitles", "")).exists() if cfg.get("subtitles") else False
        probe_sheets = sorted(out_dir.glob("build_*_probe/probe/probe_sheet.png")) if out_dir.exists() else []
        mp4s = sorted(out_dir.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True) if out_dir.exists() else []
        ready.append({
            "slug": cfg.get("slug") or ep_dir.name,
            "episode_id": cfg.get("episode_id") or ep_dir.name,
            "title": cfg.get("title") or ep_dir.name,
            "build_tag": cfg.get("build_tag") or "",
            "ep_dir": ep_dir,
            "base_dir": base,
            "cfg_path": ep_json,
            "cfg": cfg,
            "status": {
                "storyboard": has_storyboard,
                "audio": has_audio_parts or has_audio_mp3,
                "audio_parts": has_audio_parts,
                "srt": has_srt,
                "probe": bool(probe_sheets),
                "video": bool(mp4s),
            },
            "mp4s": mp4s,
        })
    return ready, drafts


def _dot(ok: bool) -> str:
    return "🟢" if ok else "⚪"


def _resolve_probe_dir(ep: dict, aspect: str, build_tag: str) -> Path:
    out_dir = ep["base_dir"] / "output"
    tag = build_tag.strip()
    name = f"build_{aspect}_{tag}_probe" if tag else f"build_{aspect}_probe"
    return out_dir / name


def _parse_timing_cards(log_text: str) -> list[tuple[str, str]]:
    cards = []
    for line in log_text.splitlines():
        if "[TIMING]" in line:
            msg = line.split("[TIMING]", 1)[1].strip()
            if "：" in msg:
                k, v = msg.split("：", 1)
                cards.append((k.strip(), v.strip()))
            else:
                cards.append(("阶段耗时", msg))
        elif "[PREWARM]" in line and "耗时" in line:
            cards.append(("瓦片预热", line.split("[PREWARM]", 1)[1].strip()))
    return cards


def _latest_log_for_slug(slug: str) -> Path | None:
    if not STUDIO_LOGS_DIR.exists():
        return None
    logs = sorted(STUDIO_LOGS_DIR.glob(f"{slug}_*.log"), key=lambda p: p.stat().st_mtime, reverse=True)
    return logs[0] if logs else None


# ---------------------------------------------------------------------------
# Sidebar: Episode Selector & Quick Actions
# ---------------------------------------------------------------------------
episodes, draft_dirs = discover_episodes()
active_lock = read_lock()

with st.sidebar:
    st.title("🎬 异常坐标 · 生产面板")
    if active_lock:
        st.error(f"运行中：`{active_lock['slug']}` ({active_lock['mode']}) · PID {active_lock['pid']}")
        if st.button("🛑 中止当前任务", type="primary", use_container_width=True):
            msg = kill_active_task()
            st.warning(msg)
            st.rerun()
    else:
        st.success("渲染空闲 · 并发锁未占用")

    st.divider()
    st.subheader(f"可执行剧集（{len(episodes)}）")
    if not episodes:
        st.error(f"未找到任何包含 episode.json 的剧集：{EPISODES_DIR}")
        st.stop()

    labels = []
    for ep in episodes:
        s = ep["status"]
        dots = f"{_dot(s['storyboard'])}{_dot(s['audio'])}{_dot(s['srt'])}{_dot(s['probe'])}{_dot(s['video'])}"
        tag_s = f" [{ep['build_tag']}]" if ep["build_tag"] else ""
        labels.append(f"{dots} {ep['episode_id']} · {ep['title']}{tag_s}")

    selected_idx = st.radio(
        "图例：分镜 / 音频 / 字幕 / 探针 / 成片",
        range(len(episodes)),
        format_func=lambda i: labels[i],
    )
    ep = episodes[selected_idx]
    cfg = ep["cfg"]

    st.divider()
    c1, c2 = st.columns(2)
    if c1.button("📂 剧集目录", use_container_width=True):
        open_local_folder(ep["base_dir"])
    if c2.button("📦 产物目录", use_container_width=True):
        open_local_folder(ep["base_dir"] / "output")

    if draft_dirs:
        with st.expander(f"草案目录（{len(draft_dirs)}）", expanded=False):
            for d in draft_dirs:
                st.caption(f"• {d.name}")


# ---------------------------------------------------------------------------
# Header & Enhancement #2 (build_tag) + Enhancement #3 (duplicate component)
# ---------------------------------------------------------------------------
st.header(f"{ep['episode_id']} · {ep['title']}")
h1, h2, h3, h4 = st.columns(4)
h1.metric("集数 Slug", ep["slug"])
h2.metric("Build Tag", ep["build_tag"] or "(默认)")
h3.metric("镜头总数", f"{len(cfg.get('shots', []))} 镜")
h4.metric("配置 FPS / 主题", f"{cfg.get('fps', 60)} fps · {cfg.get('theme', 'bright')}")

# Enhancement #3: Auto-detect duplicate shots[].component
comp_counts = Counter(s.get("component", "") for s in cfg.get("shots", []) if s.get("component"))
dup_comps = {k: v for k, v in comp_counts.items() if v > 1}
if dup_comps:
    dup_str = "、".join(f"`{k}` (×{v})" for k, v in dup_comps.items())
    st.warning(f"⚠️ 检测到 `shots[].component` 存在重复复用：{dup_str}，请确认是否为有意复用，避免分镜视觉撞车。")

tab1, tab2, tab3, tab4 = st.tabs([
    "📋 总览与资产校验",
    "🔍 探针工作台",
    "🚀 全片渲染控制台",
    "✅ 质检与发片准备",
])


# ---------------------------------------------------------------------------
# Tab 1: Overview & Asset Verification
# ---------------------------------------------------------------------------
with tab1:
    col_l, col_r = st.columns([3, 2])
    with col_l:
        st.subheader("资产完整性校验")
        audio_dir = ep["base_dir"] / "audio"
        parts = sorted(audio_dir.glob("*.b64.part*")) if audio_dir.exists() else []
        audio_file = ep["base_dir"] / cfg.get("audio", "")
        srt_file = ep["base_dir"] / cfg.get("subtitles", "")

        m1, m2, m3 = st.columns(3)
        m1.metric("音频分片 (b64)", f"{len(parts)} 片" if parts else "无分片")
        m2.metric("主音轨文件", "已就绪" if audio_file.exists() else "缺失")
        m3.metric("字幕文件 (SRT)", "已就绪" if srt_file.exists() else "缺失")

        b1, b2 = st.columns(2)
        if b1.button("🧪 运行 --check 静态校验", disabled=bool(active_lock), use_container_width=True):
            cmd = [sys.executable, "-m", "engine.render", "--episode", ep["episode_id"], "--check"]
            ok, msg = launch_cli_task(ep["slug"], "check", cmd)
            (st.success if ok else st.error)(msg)
            st.rerun()
        latest_mp4 = ep["mp4s"][0] if ep["mp4s"] else None
        if b2.button("🛡️ 运行 domino_gate.py 质检", disabled=bool(active_lock) or not latest_mp4, use_container_width=True):
            cmd = [
                sys.executable, str(REPO_ROOT / "domino_gate.py"),
                "--episode", ep["slug"], "--mode", "STRICT",
                "--profile", "landscape_180s", "--theme", cfg.get("theme", "bright"),
                "--video", str(latest_mp4),
            ]
            ok, msg = launch_cli_task(ep["slug"], "gate", cmd, cwd=REPO_ROOT)
            (st.success if ok else st.error)(msg)
            st.rerun()

        # Storyboard preview
        sb_files = sorted(ep["base_dir"].glob("storyboard*.md")) + sorted(ep["ep_dir"].glob("storyboard*.md"))
        if sb_files:
            with st.expander(f"📝 分镜稿预览：{sb_files[0].name}", expanded=False):
                st.markdown(sb_files[0].read_text(encoding="utf-8", errors="ignore"))
        else:
            st.info("未在剧集目录找到 `storyboard*.md` 分镜稿。")

        # SRT preview
        if srt_file.exists():
            with st.expander(f"💬 字幕预览：{srt_file.name}", expanded=False):
                st.text(srt_file.read_text(encoding="utf-8", errors="ignore")[:8000])

    with col_r:
        st.subheader("最新成片与封面")
        if latest_mp4:
            st.caption(f"最新成片：`{latest_mp4.name}`（{latest_mp4.stat().st_size / (1024*1024):.1f} MB）")
            st.video(str(latest_mp4))
        else:
            st.info("`output/` 下暂无 `.mp4` 成片。")

        # Cover.jpg preview
        out_dir = ep["base_dir"] / "output"
        covers = sorted(out_dir.glob("build_*/cover.jpg"), key=lambda p: p.stat().st_mtime, reverse=True) if out_dir.exists() else []
        if covers:
            st.caption(f"封面海报（0.5s）：`{covers[0].parent.name}/cover.jpg`")
            st.image(str(covers[0]), use_container_width=True)


# ---------------------------------------------------------------------------
# Tab 2: Probe Workbench
# ---------------------------------------------------------------------------
with tab2:
    st.subheader("探针参数与启动")
    all_shot_ids = [s["id"] for s in cfg.get("shots", [])]
    p_col1, p_col2, p_col3 = st.columns([3, 2, 1])
    selected_shots = p_col1.multiselect(
        "指定重渲镜号（留空则全量探针，自动拼入 --only）",
        options=all_shot_ids,
        default=[],
    )
    probe_build_tag = p_col2.text_input("Build Tag（--build-tag）", value=ep["build_tag"], key=f"p_tag_{ep['slug']}")
    probe_force = p_col3.checkbox("--force 强刷", value=False, key=f"p_force_{ep['slug']}")

    probe_cmd = [sys.executable, "-m", "engine.render", "--episode", ep["episode_id"], "--probe"]
    if probe_build_tag.strip():
        probe_cmd += ["--build-tag", probe_build_tag.strip()]
    if selected_shots:
        probe_cmd += ["--only", ",".join(selected_shots)]
    if probe_force:
        probe_cmd += ["--force"]

    st.code(" ".join(probe_cmd), language="bash")
    if st.button("🔍 启动 --probe 探针渲染", type="primary", disabled=bool(active_lock)):
        ok, msg = launch_cli_task(ep["slug"], "probe", probe_cmd)
        (st.success if ok else st.error)(msg)
        st.rerun()

    st.divider()
    probe_build_dir = _resolve_probe_dir(ep, "16x9", probe_build_tag)
    probe_img_dir = probe_build_dir / "probe"

    # Bidirectional probe completeness check
    if probe_img_dir.exists():
        found_shot_ids = set()
        for png in probe_img_dir.glob("*_01.png"):
            sid = png.stem.rsplit("_", 1)[0].replace("_", "-")
            found_shot_ids.add(sid)
        missing = [sid for sid in all_shot_ids if sid not in found_shot_ids]
        if missing:
            st.warning(f"⚠️ 探针产物缺失以下镜号（共 {len(missing)} 镜）：`{', '.join(missing)}`")
        else:
            st.success(f"✅ 探针双向校验通过：全部 {len(all_shot_ids)} 镜均已生成探针图。")

        # Parse blank_retry_log.json (with Enhancement #1: edge_missing_tile)
        blank_log_p = probe_build_dir / "blank_retry_log.json"
        flagged_shots: dict[str, list[str]] = {}
        if blank_log_p.exists():
            try:
                blog = json.loads(blank_log_p.read_text(encoding="utf-8"))
                for rec in blog.get("shots", []):
                    sid = rec.get("shot_id") or rec.get("id", "?")
                    reasons = []
                    if rec.get("load_retries", 0) > 0:
                        reasons.append(f"load_retries={rec['load_retries']}")
                    if rec.get("frame_retries", 0) > 0:
                        reasons.append(f"frame_retries={rec['frame_retries']}")
                    stats = rec.get("last_stats") or rec.get("stats") or {}
                    gwr = stats.get("grey_white_ratio")
                    if isinstance(gwr, (int, float)) and gwr >= 0.45:
                        reasons.append(f"grey_white_ratio={gwr:.2f}")
                    reason_str = str(stats.get("reason", "")) + " " + json.dumps(rec, ensure_ascii=False)
                    if "edge_missing_tile" in reason_str:
                        reasons.append("edge_missing_tile")
                    if reasons:
                        flagged_shots[sid] = reasons
            except Exception as exc:
                st.caption(f"解析 blank_retry_log.json 失败：{exc}")

        if flagged_shots:
            st.error("🚨 检测到白屏/灰屏/边缘漏瓦片告警镜头：" + " ｜ ".join(
                f"**{sid}** ({', '.join(rs)})" for sid, rs in flagged_shots.items()
            ))

        # Parse tile_prewarm_report.json
        prewarm_p = probe_build_dir / "tile_prewarm_report.json"
        if prewarm_p.exists():
            try:
                pw = json.loads(prewarm_p.read_text(encoding="utf-8"))
                failed_n = pw.get("failed", 0)
                if failed_n > 0:
                    st.error(f"🚨 瓦片预热失败 {failed_n} / {pw.get('total_tiles', 0)} 张：{pw.get('failed_samples', [])[:3]}")
                else:
                    st.caption(f"🗺️ 瓦片预热：{pw.get('total_tiles', 0)} 张（新下 {pw.get('downloaded', 0)} / 缓存 {pw.get('cached', 0)} / 失败 0 · {pw.get('elapsed_s', 0)}s）")
            except Exception:
                pass

        # Show probe_sheet.png
        sheet_p = probe_img_dir / "probe_sheet.png"
        if sheet_p.exists():
            with st.expander("🖼️ 探针拼图总览 (probe_sheet.png)", expanded=True):
                st.image(str(sheet_p), use_container_width=True)

        # Grid of per-shot 3 frames
        st.subheader("逐镜 3 帧探针切片")
        for s in cfg.get("shots", []):
            sid = s["id"]
            prefix = sid.replace("-", "_")
            frames = [probe_img_dir / f"{prefix}_{k:02d}.png" for k in (1, 2, 3)]
            existing_f = [f for f in frames if f.exists()]
            if not existing_f:
                continue
            hdr = f"镜 {sid} · `{s['component']}` · {s.get('params', {}).get('title', '')}"
            if sid in flagged_shots:
                st.markdown(f":red[**🚨 {hdr} — {', '.join(flagged_shots[sid])}**]")
            else:
                st.markdown(f"**{hdr}**")
            cols = st.columns(3)
            for col, fp in zip(cols, existing_f):
                col.image(str(fp), caption=fp.name, use_container_width=True)
    else:
        st.info(f"尚未生成探针目录：`{probe_build_dir}`，请点击上方按钮启动 `--probe`。")


# ---------------------------------------------------------------------------
# Tab 3: Full Render Console + Live Log Fragment
# ---------------------------------------------------------------------------
with tab3:
    st.subheader("全片渲染参数")
    f1, f2, f3, f4, f5 = st.columns(5)
    aspect = f1.selectbox("--aspect", ["16x9"], index=0)
    theme_opts = ["bright", "navy"]
    default_theme_idx = theme_opts.index(cfg.get("theme", "bright")) if cfg.get("theme") in theme_opts else 0
    theme = f2.selectbox("--theme", theme_opts, index=default_theme_idx)
    fps_choice = f3.selectbox("--fps", [30, 0, 60], index=0, format_func=lambda v: "0 (沿用配置)" if v == 0 else f"{v} fps")
    snap_scale = f4.number_input("--snap-scale", min_value=1.0, max_value=2.5, value=1.65, step=0.05)
    workers = f5.number_input("--workers", min_value=1, max_value=8, value=4, step=1)

    full_build_tag = st.text_input("Build Tag（--build-tag）", value=ep["build_tag"], key=f"f_tag_{ep['slug']}")
    full_force = st.checkbox("--force 忽略缓存全量重渲", value=False, key=f"f_force_{ep['slug']}")
    approved = st.checkbox("✅ 已核验探针，允许开跑全片（解锁 --approved）", value=False, key=f"f_app_{ep['slug']}")

    full_cmd = [
        sys.executable, "-m", "engine.render",
        "--episode", ep["episode_id"], "--full",
        "--aspect", aspect, "--theme", theme,
        "--fps", str(fps_choice), "--snap-scale", f"{snap_scale:.2f}",
        "--workers", str(int(workers)),
    ]
    if full_build_tag.strip():
        full_cmd += ["--build-tag", full_build_tag.strip()]
    if full_force:
        full_cmd += ["--force"]
    if approved:
        full_cmd += ["--approved"]

    st.code(" ".join(full_cmd), language="bash")
    if st.button("🚀 启动 --full 全片渲染", type="primary", disabled=(not approved) or bool(active_lock)):
        ok, msg = launch_cli_task(ep["slug"], "full", full_cmd)
        (st.success if ok else st.error)(msg)
        st.rerun()

    st.divider()
    st.subheader("实时日志与阶段耗时")

    def _render_log_stream():
        lock = read_lock()
        log_file = Path(lock["log_path"]) if lock and lock.get("log_path") else None
        if log_file is None or not log_file.exists():
            sess_lp = st.session_state.get("last_log_path")
            if sess_lp and Path(sess_lp).exists():
                log_file = Path(sess_lp)
            else:
                log_file = _latest_log_for_slug(ep["slug"])
        if lock:
            st.info(f"⏳ 任务运行中（PID={lock['pid']} · 启动于 {lock['started_at']}），每 2 秒自动刷新...")
        if log_file and log_file.exists():
            text = log_file.read_text(encoding="utf-8", errors="ignore")
            timing_cards = _parse_timing_cards(text)
            if timing_cards:
                tcols = st.columns(min(4, len(timing_cards)))
                for idx, (k, v) in enumerate(timing_cards[-4:]):
                    tcols[idx % len(tcols)].metric(k, v)
            lines = text.splitlines()
            tail = "\n".join(lines[-120:])
            st.caption(f"日志文件：`{log_file.name}`（共 {len(lines)} 行）")
            st.code(tail, language="log")
        else:
            st.caption("暂无渲染日志。")

    if hasattr(st, "fragment"):
        st.fragment(run_every=2)(_render_log_stream)()
    else:
        _render_log_stream()


# ---------------------------------------------------------------------------
# Tab 4: QA Reports & Publishing Handoff
# ---------------------------------------------------------------------------
with tab4:
    st.subheader("质检报告解析")
    vqa_path = ep["ep_dir"] / "visual_qa_report.json"
    eqa_path = ep["base_dir"] / "output" / "engine_qa_report.json"

    q1, q2 = st.columns(2)
    with q1:
        st.markdown("**1. 视觉质检 (`visual_qa_report.json`)**")
        if vqa_path.exists():
            try:
                vqa = json.loads(vqa_path.read_text(encoding="utf-8"))
                overall = vqa.get("overall") or vqa.get("status") or "INFO"
                (st.success if str(overall).upper() == "PASS" else st.warning)(f"总体结论：{overall}")
                st.json(vqa)
            except Exception as exc:
                st.error(f"解析失败：{exc}")
        else:
            st.info("暂无 `visual_qa_report.json`。")

    with q2:
        st.markdown("**2. 引擎成片质检 (`output/engine_qa_report.json`)**")
        if eqa_path.exists():
            try:
                eqa = json.loads(eqa_path.read_text(encoding="utf-8"))
                overall = eqa.get("overall", "UNKNOWN")
                (st.success if overall == "PASS" else st.error)(f"总体结论：{overall}")
                for chk in eqa.get("checks", []):
                    icon = "✅" if chk.get("status") == "PASS" else "❌"
                    st.write(f"{icon} **{chk.get('name')}**")
                    st.caption(json.dumps(chk.get("measured", {}), ensure_ascii=False))
            except Exception as exc:
                st.error(f"解析失败：{exc}")
        else:
            st.info("暂无 `output/engine_qa_report.json`。")

    st.divider()
    st.subheader("运营物料与发片衔接")
    default_title = f"【异常坐标】{ep['title']}：{cfg.get('shots', [{}])[0].get('params', {}).get('title', '')} #超级工程 #地理 #纪录片"
    default_comment = "如果是你站在当年的决策位，评论区打两字站队：你会怎么选？"
    if "piper" in ep["slug"]:
        default_comment = "邻台起火命令未到，评论区打两字：「关阀」还是「等令」？"

    op1, op2 = st.columns(2)
    with op1:
        title_draft = st.text_area("视频标题模板（可编辑）", value=default_title, height=90)
        st.caption("一键复制标题（点击右上角复制图标）：")
        st.code(title_draft, language=None)
    with op2:
        comment_draft = st.text_area("置顶互动评论草稿（可编辑）", value=default_comment, height=90)
        st.caption("一键复制置顶评论（点击右上角复制图标）：")
        st.code(comment_draft, language=None)

    st.divider()
    st.markdown("**移交 `publisher/app.py` 推进发布**")
    if PUBLISHER_APP.exists():
        pub_cmd = f'streamlit run "{PUBLISHER_APP}"'
        st.code(pub_cmd, language="bash")
        if st.button("📤 在新进程启动 publisher/app.py"):
            subprocess.Popen([sys.executable, "-m", "streamlit", "run", str(PUBLISHER_APP)], cwd=str(REPO_ROOT))
            st.success("已启动 `publisher/app.py`，请在浏览器新标签页查看。")
    else:
        st.info("未检测到 `publisher/app.py`。")
