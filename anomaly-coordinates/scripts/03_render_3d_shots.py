#!/usr/bin/env python3
"""
03_render_3d_shots.py
《异常坐标》3D 倾斜电影级无损高清地图镜头渲染器：
  - 彻底抛弃模糊的 Playwright 实时 WebM 录屏
  - 通过 MapLibre GL JS WebGL 3D 引擎逐帧确定性渲染原生 1080×1920 / 1920×1080 无损 PNG 序列
  - 实时管道直压 FFmpeg H.264 (CRF 15, yuv420p)，输出清晰锐利、全程 3D 运镜不卡顿的独立镜头包
  - 可直接拖入剪映 / PR，与全屏真实历史影像交替剪辑

用法示例:
  python scripts/03_render_3d_shots.py --ep ep01
  python scripts/03_render_3d_shots.py --ep ep01 --fps 30 --aspect 9:16
  python scripts/03_render_3d_shots.py --ep ep01 --shot shot_04_canal_reverse
"""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import shutil
import socketserver
import subprocess
import threading
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = PROJECT_ROOT / "config.yaml"


def load_config(config_path: Path = DEFAULT_CONFIG) -> Dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve_path(rel_or_abs: str) -> Path:
    p = Path(rel_or_abs)
    return p if p.is_absolute() else (PROJECT_ROOT / p)


def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        raise SystemExit("[ERROR] 未找到 ffmpeg，请运行: pip install imageio-ffmpeg")


def find_episode_dir(episodes_root: Path, ep_query: str) -> Path:
    exact = episodes_root / ep_query
    if exact.is_dir():
        return exact
    q = ep_query.lower()
    for d in sorted(episodes_root.iterdir()):
        if d.is_dir() and d.name.lower().startswith(q):
            return d
    raise SystemExit(f"[ERROR] 未找到期数目录: {ep_query}")


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass


def start_local_server(root_dir: Path) -> tuple[socketserver.TCPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(root_dir))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


def concat_preview_reel(clip_paths: List[Path], out_reel: Path, ffmpeg_exe: str) -> None:
    if not clip_paths:
        return
    inputs: List[str] = []
    for p in clip_paths:
        inputs.extend(["-i", str(p)])
    v_labels = "".join(f"[{i}:v:0]" for i in range(len(clip_paths)))
    subprocess.run(
        [
            ffmpeg_exe,
            "-y",
            *inputs,
            "-filter_complex",
            f"{v_labels}concat=n={len(clip_paths)}:v=1:a=0[vout]",
            "-map",
            "[vout]",
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "20",
            "-maxrate",
            "10M",
            "-bufsize",
            "20M",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(out_reel),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    size_mb = out_reel.stat().st_size / (1024 * 1024)
    print(f"[REEL] 已拼接全部 3D 镜头预览合集: {out_reel} ({size_mb:.1f} MB)", flush=True)


def render_3d_shots(
    ep_dir: Path,
    aspect: str,
    fps: int,
    crf: int,
    output_root: Path,
    only_shot: Optional[str] = None,
    skip_existing: bool = False,
) -> List[Path]:
    from playwright.sync_api import sync_playwright

    plan_path = ep_dir / "shots_3d.json"
    if not plan_path.exists():
        raise SystemExit(f"[ERROR] 缺少 3D 镜头脚本: {plan_path}")

    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    shots: List[Dict[str, Any]] = plan.get("shots", [])
    if not shots:
        raise SystemExit("[ERROR] shots_3d.json 中没有定义任何镜头。")

    width, height = (1920, 1080) if aspect == "16:9" else (1080, 1920)
    aspect_slug = "16x9" if aspect == "16:9" else "9x16"
    shots_out_dir = output_root / f"{ep_dir.name}_3d_shots_{aspect_slug}"
    shots_out_dir.mkdir(parents=True, exist_ok=True)

    ffmpeg_exe = find_ffmpeg()
    rel_plan = plan_path.relative_to(PROJECT_ROOT).as_posix()
    httpd, port = start_local_server(PROJECT_ROOT)
    url = (
        f"http://127.0.0.1:{port}/renderer/map_3d_cinema.html?"
        + urllib.parse.urlencode({"plan": f"/{rel_plan}", "aspect": aspect, "render": "1"})
    )

    rendered_clips: List[Path] = []
    print(f"[3D-RENDER] 画幅 {width}×{height} @ {fps}fps (CRF {crf} 无损级 H.264, GPU Direct3D11 加速)", flush=True)
    print(f"[3D-RENDER] 输出目录: {shots_out_dir}", flush=True)

    try:
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(
                    headless=True,
                    channel="chromium",
                    args=[
                        "--use-gl=angle",
                        "--use-angle=d3d11",
                        "--enable-webgl",
                        "--ignore-gpu-blocklist",
                    ],
                )
            except Exception:
                browser = p.chromium.launch(
                    headless=True,
                    args=["--enable-webgl", "--ignore-gpu-blocklist"],
                )
            ctx = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1)
            page = ctx.new_page()
            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_function("() => window.__CINEMA_CAM__ && window.__CINEMA_CAM__.isReady()", timeout=45000)

            for s_idx, shot in enumerate(shots):
                shot_id = shot["id"]
                if only_shot and only_shot != shot_id:
                    continue

                out_mp4 = shots_out_dir / f"{shot_id}.mp4"
                if skip_existing and out_mp4.exists() and out_mp4.stat().st_size > 200_000:
                    print(f"\n[SKIP] 已存在有效镜头，直接复用: {out_mp4.name} ({out_mp4.stat().st_size/1024/1024:.1f} MB)", flush=True)
                    rendered_clips.append(out_mp4)
                    continue

                dur_sec = float(shot.get("duration_sec", 5.0))
                total_frames = max(2, int(round(dur_sec * fps)))
                t_shot_start = time.monotonic()

                print(f"\n[SHOT {s_idx + 1}/{len(shots)}] {shot_id} ({shot.get('name', '')}) | {dur_sec:.1f}s / {total_frames} 帧", flush=True)
                print("  -> 正在预热本镜 3D 卫星瓦片缓存...", flush=True)
                for warm_p in (0.0, 0.25, 0.5, 0.75, 1.0):
                    page.evaluate(f"window.__CINEMA_CAM__.setShotFrame({s_idx}, {warm_p:.3f}, {warm_p * dur_sec:.3f})")
                    page.evaluate("window.__CINEMA_CAM__.waitRendered(3500)")

                # 写入临时无损 PNG 帧目录后再由 FFmpeg 单次编码（彻底避免 Windows 管道满缓冲导致的 NAL 损坏）
                frames_dir = shots_out_dir / f"_tmp_frames_{shot_id}"
                shutil.rmtree(frames_dir, ignore_errors=True)
                frames_dir.mkdir(parents=True, exist_ok=True)
                try:
                    for f_idx in range(total_frames):
                        prog = f_idx / float(total_frames - 1)
                        elapsed = f_idx / float(fps)
                        page.evaluate(f"window.__CINEMA_CAM__.setShotFrame({s_idx}, {prog:.6f}, {elapsed:.4f})")
                        wait_ms = 2200 if f_idx == 0 else 280
                        page.evaluate(f"window.__CINEMA_CAM__.waitRendered({wait_ms})")
                        frame_path = frames_dir / f"frame_{f_idx + 1:04d}.png"
                        page.screenshot(path=str(frame_path), type="png")

                        if (f_idx + 1) % max(1, total_frames // 5) == 0 or f_idx == total_frames - 1:
                            pct = int(round((f_idx + 1) * 100 / total_frames))
                            print(f"  -> 渲染进度: {f_idx + 1}/{total_frames} 帧 ({pct}%)", flush=True)

                    ff_cmd = [
                        ffmpeg_exe,
                        "-y",
                        "-framerate",
                        str(fps),
                        "-i",
                        str(frames_dir / "frame_%04d.png"),
                        "-c:v",
                        "libx264",
                        "-preset",
                        "medium",
                        "-crf",
                        str(crf),
                        "-maxrate",
                        "10M",
                        "-bufsize",
                        "20M",
                        "-pix_fmt",
                        "yuv420p",
                        "-movflags",
                        "+faststart",
                        str(out_mp4),
                    ]
                    enc = subprocess.run(ff_cmd, capture_output=True, text=True)
                    if enc.returncode != 0:
                        print(enc.stderr[-1500:])
                        raise SystemExit(f"[ERROR] FFmpeg 编码失败: {shot_id} (code={enc.returncode})")
                finally:
                    shutil.rmtree(frames_dir, ignore_errors=True)

                cost = time.monotonic() - t_shot_start
                size_mb = out_mp4.stat().st_size / (1024 * 1024)
                print(f"  [OK] 镜头导出完成: {out_mp4.name} ({size_mb:.1f} MB, 耗时 {cost:.1f}s)", flush=True)
                rendered_clips.append(out_mp4)

            ctx.close()
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    if len(rendered_clips) > 1:
        concat_preview_reel(rendered_clips, shots_out_dir / f"_preview_reel_{aspect_slug}.mp4", ffmpeg_exe)

    return rendered_clips


def main() -> None:
    parser = argparse.ArgumentParser(description="《异常坐标》逐帧无损 3D 电影地图镜头渲染器")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="config.yaml 路径")
    parser.add_argument("--ep", type=str, default="ep01", help="期数编号或前缀（如 ep01）")
    parser.add_argument("--aspect", choices=["9:16", "16:9"], default="9:16", help="输出画幅")
    parser.add_argument("--fps", type=int, default=60, help="帧率（默认锁定 60fps 抖音高画质标准）")
    parser.add_argument("--crf", type=int, default=20, help="H.264 质量（默认 20，配合 10M 限幅适配抖音体积）")
    parser.add_argument("--shot", type=str, default=None, help="仅渲染指定单个镜头 ID")
    parser.add_argument("--skip-existing", action="store_true", help="跳过已生成的有效镜头 MP4")
    args = parser.parse_args()

    cfg = load_config(args.config)
    episodes_root = resolve_path(cfg["project"]["episodes_dir"])
    output_root = resolve_path(cfg["project"]["output_dir"])
    ep_dir = find_episode_dir(episodes_root, args.ep)

    render_3d_shots(
        ep_dir=ep_dir,
        aspect=args.aspect,
        fps=args.fps,
        crf=args.crf,
        output_root=output_root,
        only_shot=args.shot,
        skip_existing=args.skip_existing,
    )


if __name__ == "__main__":
    main()
