#!/usr/bin/env python3
"""
03_record_video.py
《异常坐标》Playwright 1080p 高清地图推演自动录屏脚本：
  - 内置临时本地 HTTP 服务器（彻底规避 file:// CORS 限制）
  - 支持 9:16 (1080x1920) 与 16:9 (1920x1080) 原生高清录制
  - 预热地图瓦片并等待 tile 加载完成后再推进节点，杜绝黑瓦片
  - 按 timeline.json 每个节点的精确 duration 自动推进
  - 检测到 ffmpeg 时自动转码为高码率 H.264 MP4，支持 --mux-audio 自动混入配音

用法示例:
  python scripts/03_record_video.py --ep ep01_lake_peigneur
  python scripts/03_record_video.py --ep ep01 --aspect 16:9 --basemap dark
  python scripts/03_record_video.py --ep ep01 --mux-audio
"""

from __future__ import annotations

import argparse
import functools
import http.server
import json
import shutil
import socketserver
import subprocess
import sys
import threading
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, Optional

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = PROJECT_ROOT / "config.yaml"


def load_config(config_path: Path = DEFAULT_CONFIG) -> Dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve_path(rel_or_abs: str) -> Path:
    p = Path(rel_or_abs)
    return p if p.is_absolute() else (PROJECT_ROOT / p)


def find_episode_dir(episodes_root: Path, ep_query: str) -> Path:
    exact = episodes_root / ep_query
    if exact.is_dir():
        return exact
    q = ep_query.lower()
    for d in sorted(episodes_root.iterdir()):
        if d.is_dir() and d.name.lower().startswith(q):
            return d
    raise SystemExit(f"[ERROR] 未找到期数目录: {ep_query} (搜索路径: {episodes_root})")


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        pass


def start_local_server(root_dir: Path) -> tuple[socketserver.TCPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(root_dir))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    return httpd, port


def find_ffmpeg() -> Optional[str]:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def convert_with_ffmpeg(
    webm_path: Path,
    mp4_path: Path,
    crf: int,
    audio_path: Optional[Path] = None,
    trim_start_sec: float = 0.0,
) -> bool:
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        print("[INFO] 未检测到 ffmpeg，保留原始 WebM 文件。")
        print(f"       如需转无损感 MP4，安装 ffmpeg 后执行:")
        print(f'       ffmpeg -y -i "{webm_path}" -c:v libx264 -crf {crf} -pix_fmt yuv420p "{mp4_path}"')
        return False

    cmd = [ffmpeg, "-y"]
    if trim_start_sec > 0.05:
        cmd.extend(["-ss", f"{trim_start_sec:.3f}"])
    cmd.extend(["-i", str(webm_path)])
    if audio_path and audio_path.exists():
        cmd.extend(["-i", str(audio_path), "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "192k", "-shortest"])
    cmd.extend(["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(mp4_path)])

    print(f"[FFMPEG] 正在转码高码率 MP4（精确裁切开屏等待 {trim_start_sec:.2f}s）-> {mp4_path}")
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return True


def record_episode(
    ep_dir: Path,
    aspect: str,
    basemap: Optional[str],
    output_dir: Path,
    cfg: Dict[str, Any],
    mux_audio: bool,
    headless: bool,
) -> Path:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        raise SystemExit("[ERROR] 未安装 playwright。请先运行:\n  pip install playwright\n  playwright install chromium")

    timeline_path = ep_dir / "timeline.json"
    if not timeline_path.exists():
        raise SystemExit(f"[ERROR] 缺少 timeline.json: {timeline_path}")

    data = json.loads(timeline_path.read_text(encoding="utf-8"))
    nodes = data["nodes"] if isinstance(data, dict) else data
    if not nodes:
        raise SystemExit("[ERROR] timeline.json 中没有有效节点。")

    width, height = (1920, 1080) if aspect == "16:9" else (1080, 1920)
    aspect_slug = "16x9" if aspect == "16:9" else "9x16"
    output_dir.mkdir(parents=True, exist_ok=True)
    tmp_video_dir = output_dir / "_tmp_webm"
    tmp_video_dir.mkdir(parents=True, exist_ok=True)

    rec_cfg = cfg.get("recorder", {})
    tile_wait_ms = int(rec_cfg.get("tile_wait_ms", 2500))
    outro_hold_ms = int(rec_cfg.get("outro_hold_ms", 1200))
    crf = int(rec_cfg.get("ffmpeg_crf", 18))

    rel_json = timeline_path.relative_to(PROJECT_ROOT).as_posix()
    httpd, port = start_local_server(PROJECT_ROOT)

    params = {
        "data": f"/{rel_json}",
        "aspect": aspect,
        "record": "1",
    }
    if basemap:
        params["basemap"] = basemap

    url = f"http://127.0.0.1:{port}/renderer/map_deduction_v2.html?{urllib.parse.urlencode(params)}"
    print(f"[REC] 启动本地服务端口 {port}，画幅 {aspect} ({width}×{height})")
    print(f"[REC] 渲染地址: {url}")

    saved_webm: Optional[Path] = None
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=headless)

            # 1) 瓦片静默预热（不录屏），避免正式录屏飞行途中出现空白瓦片
            print("[REC] 正在预热各节点地图瓦片...")
            warm_ctx = browser.new_context(viewport={"width": width, "height": height})
            warm_page = warm_ctx.new_page()
            warm_page.goto(url, wait_until="networkidle")
            warm_page.wait_for_function("() => window.__MAP_ENGINE__ && window.__MAP_ENGINE__.getState().totalNodes > 0")
            for idx in range(len(nodes)):
                warm_page.evaluate(f"window.__MAP_ENGINE__.goTo({idx}, true)")
                warm_page.evaluate(f"window.__MAP_ENGINE__.waitTilesReady({tile_wait_ms})")
            warm_ctx.close()

            # 2) 正式高清录屏（记录页面加载耗时，转码时精确裁掉开屏加载前导，确保与配音/字幕毫秒级同步）
            print(f"[REC] 开始正式录制（共 {len(nodes)} 个节点）...")
            rec_ctx = browser.new_context(
                viewport={"width": width, "height": height},
                record_video_dir=str(tmp_video_dir),
                record_video_size={"width": width, "height": height},
            )
            page = rec_ctx.new_page()
            rec_origin = time.monotonic()
            page.goto(url, wait_until="networkidle")
            page.wait_for_function("() => window.__MAP_ENGINE__ && window.__MAP_ENGINE__.getState().totalNodes > 0")
            page.evaluate(f"window.__MAP_ENGINE__.waitTilesReady({tile_wait_ms})")
            lead_trim_sec = max(0.0, time.monotonic() - rec_origin)
            print(f"[REC] 页面就绪，录屏开屏前导 {lead_trim_sec:.2f}s 将在导出 MP4 时自动裁切以保证声画零漂移。")

            for idx, node in enumerate(nodes):
                dur_ms = int(node.get("duration", 15000))
                if idx > 0:
                    page.evaluate(f"window.__MAP_ENGINE__.goTo({idx}, false)")
                print(f"  -> 录制节点 {idx + 1}/{len(nodes)} [{node.get('title', '')}] 停留 {dur_ms/1000:.2f}s")
                page.wait_for_timeout(dur_ms)

            page.wait_for_timeout(outro_hold_ms)
            video = page.video
            rec_ctx.close()
            if video:
                raw_path = Path(video.path())
                target_webm = output_dir / f"{ep_dir.name}_{aspect_slug}.webm"
                shutil.move(str(raw_path), str(target_webm))
                saved_webm = target_webm
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()
        shutil.rmtree(tmp_video_dir, ignore_errors=True)

    if not saved_webm or not saved_webm.exists():
        raise SystemExit("[ERROR] 录屏文件生成失败。")

    mp4_path = output_dir / f"{ep_dir.name}_{aspect_slug}.mp4"
    audio_path = (ep_dir / "audio" / "narration_full.mp3") if mux_audio else None
    if convert_with_ffmpeg(saved_webm, mp4_path, crf=crf, audio_path=audio_path, trim_start_sec=lead_trim_sec):
        print(f"[DONE] 高清成片已导出: {mp4_path}")
        return mp4_path

    print(f"[DONE] 高清底片已导出: {saved_webm}")
    return saved_webm


def main() -> None:
    parser = argparse.ArgumentParser(description="《异常坐标》1080p 高清地图推演自动录屏")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="config.yaml 路径")
    parser.add_argument("--ep", type=str, default="ep01_lake_peigneur", help="期数编号或前缀（如 ep01）")
    parser.add_argument("--aspect", choices=["9:16", "16:9"], default=None, help="画幅规格（默认读取 config.yaml）")
    parser.add_argument("--basemap", choices=["satellite_dark", "dark"], default=None, help="覆盖底图模式")
    parser.add_argument("--mux-audio", action="store_true", help="若有 ffmpeg 且存在 audio/narration_full.mp3，自动混入配音")
    parser.add_argument("--headed", action="store_true", help="有头模式运行浏览器以便肉眼观察录制过程")
    args = parser.parse_args()

    cfg = load_config(args.config)
    episodes_root = resolve_path(cfg["project"]["episodes_dir"])
    output_dir = resolve_path(cfg["project"]["output_dir"])
    aspect = args.aspect or cfg.get("recorder", {}).get("default_aspect", "9:16")

    ep_dir = find_episode_dir(episodes_root, args.ep)
    record_episode(
        ep_dir=ep_dir,
        aspect=aspect,
        basemap=args.basemap,
        output_dir=output_dir,
        cfg=cfg,
        mux_audio=args.mux_audio,
        headless=not args.headed,
    )


if __name__ == "__main__":
    main()
