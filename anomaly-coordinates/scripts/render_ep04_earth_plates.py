#!/usr/bin/env python3
"""
scripts/render_ep04_earth_plates.py
为 EP 04《1960 智利跨洋海啸》渲染 4 条 100% 无字/无 HUD/无内置靶环的纯净 3D 卫星地球底片：
  1) ep04_01_valdivia_trench.mp4  (智利瓦尔迪维亚海沟俯冲带)
  2) ep04_02_pacific_crossing.mp4 (智利 -> 夏威夷跨洋弧线飞行)
  3) ep04_03_sanriku_coast.mp4    (日本三陆利亚斯型锯齿港湾)
  4) ep04_04_pacific_rim_wide.mp4 (环太平洋火环全域俯瞰)
"""

from __future__ import annotations

import functools
import http.server
import json
import os
import shutil
import socketserver
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = PROJECT_ROOT / "output" / "ep04_clean_earth_plates"
DATA_DIR = PROJECT_ROOT / "data" / "episodes" / "ep04_chile_1960"

W, H, FPS = 1080, 1920, 30
DUR_SEC = 3.0
N_FRAMES = int(DUR_SEC * FPS)


def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg

    return imageio_ffmpeg.get_ffmpeg_exe()


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        return


def start_local_server(root: Path):
    handler = functools.partial(QuietHandler, directory=str(root))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


PLATES: List[Dict[str, Any]] = [
    {
        "id": "ep04_01_valdivia_trench",
        "from": {"center": [-74.5, -39.5], "zoom": 4.2, "pitch": 38, "bearing": -15},
        "to": {"center": [-73.25, -39.82], "zoom": 7.4, "pitch": 56, "bearing": 18},
    },
    {
        "id": "ep04_02_pacific_crossing",
        "from": {"center": [-88.0, -28.0], "zoom": 2.4, "pitch": 28, "bearing": -25},
        "to": {"center": [-155.1, 19.7], "zoom": 4.6, "pitch": 42, "bearing": -32},
    },
    {
        "id": "ep04_03_sanriku_coast",
        "from": {"center": [145.0, 38.2], "zoom": 5.0, "pitch": 42, "bearing": -28},
        "to": {"center": [141.88, 39.27], "zoom": 8.6, "pitch": 58, "bearing": -18},
    },
    {
        "id": "ep04_04_pacific_rim_wide",
        "from": {"center": [-172.0, 8.0], "zoom": 1.85, "pitch": 20, "bearing": 0},
        "to": {"center": [-178.0, 14.0], "zoom": 2.25, "pitch": 28, "bearing": -12},
    },
]


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_in_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ff = find_ffmpeg()

    # 写入一个纯 MapLibre 卫星视图页面在 OUT_DIR 下（绝不含任何标签层/HUD/圆环！）
    html_path = OUT_DIR / "_pure_sat_stage.html"
    html_path.write_text(
        """<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8" />
  <link href="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css" rel="stylesheet" />
  <script src="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js"></script>
  <style>
    * { margin: 0; padding: 0; }
    html, body, #map { width: 1080px; height: 1920px; overflow: hidden; background: #070b10; }
    .maplibregl-ctrl-attrib, .maplibregl-control-container { display: none !important; }
  </style>
</head>
<body>
  <div id="map"></div>
  <script>
    const map = new maplibregl.Map({
      container: "map",
      center: [-74.5, -39.5],
      zoom: 4.2,
      pitch: 38,
      bearing: -15,
      maxPitch: 75,
      antialias: true,
      preserveDrawingBuffer: true,
      attributionControl: false,
      style: {
        version: 8,
        sources: {
          esri_sat: {
            type: "raster",
            tiles: ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"],
            tileSize: 256,
            maxzoom: 18
          }
        },
        layers: [
          { id: "sat-layer", type: "raster", source: "esri_sat" }
        ]
      }
    });
    window.__SAT_READY__ = false;
    map.on("load", () => { window.__SAT_READY__ = true; });
    window.setCam = async (c, z, p, b) => {
      map.jumpTo({ center: c, zoom: z, pitch: p, bearing: b });
      await new Promise((res) => {
        if (map.areTilesLoaded()) return res();
        const t0 = performance.now();
        const check = () => {
          if (map.areTilesLoaded() || performance.now() - t0 > 3500) res();
          else requestAnimationFrame(check);
        };
        requestAnimationFrame(check);
      });
      await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
    };
  </script>
</body>
</html>
""",
        encoding="utf-8",
    )

    httpd, port = start_local_server(PROJECT_ROOT)
    rel_url = html_path.relative_to(PROJECT_ROOT).as_posix()
    url = f"http://127.0.0.1:{port}/{rel_url}"
    preview_tiles: List[Image.Image] = []

    try:
        with sync_playwright() as p:
            try:
                browser = p.chromium.launch(
                    headless=True,
                    channel="chromium",
                    args=["--use-gl=angle", "--use-angle=d3d11", "--enable-webgl", "--ignore-gpu-blocklist"],
                )
            except Exception:
                browser = p.chromium.launch(headless=True, args=["--enable-webgl", "--ignore-gpu-blocklist"])

            ctx = browser.new_context(viewport={"width": W, "height": H}, device_scale_factor=1)
            page = ctx.new_page()
            page.goto(url, wait_until="domcontentloaded")
            page.wait_for_function("() => window.__SAT_READY__ === true", timeout=30000)

            for pl in PLATES:
                pid = pl["id"]
                fdir = OUT_DIR / f"_tmp_{pid}_{os.getpid()}"
                shutil.rmtree(fdir, ignore_errors=True)
                fdir.mkdir(parents=True, exist_ok=True)
                out_mp4 = OUT_DIR / f"{pid}.mp4"
                print(f"[EARTH-PLATE] 渲染 {pid} ({N_FRAMES} 帧 @ {FPS}fps)...", flush=True)

                f0, f1 = pl["from"], pl["to"]
                for i in range(N_FRAMES):
                    u = ease_in_out_cubic(i / float(max(1, N_FRAMES - 1)))
                    # 处理跨日界线经度（如 ep04_02 从 -88 到 -155 或 -172 到 -178 均为连续负经度）
                    cx = lerp(f0["center"][0], f1["center"][0], u)
                    cy = lerp(f0["center"][1], f1["center"][1], u)
                    zm = lerp(f0["zoom"], f1["zoom"], u)
                    pt = lerp(f0["pitch"], f1["pitch"], u)
                    br = lerp(f0["bearing"], f1["bearing"], u)
                    page.evaluate(f"window.setCam([{cx:.5f}, {cy:.5f}], {zm:.4f}, {pt:.3f}, {br:.3f})")
                    jpg = fdir / f"f_{i + 1:04d}.jpg"
                    page.screenshot(path=str(jpg), type="jpeg", quality=93)

                subprocess.run(
                    [
                        ff, "-y", "-framerate", str(FPS),
                        "-i", str(fdir / "f_%04d.jpg"),
                        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
                        "-maxrate", "10M", "-bufsize", "20M",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                        str(out_mp4),
                    ],
                    check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                )

                # 取第 75 帧入拼图自检
                last_im = Image.open(fdir / f"f_{min(N_FRAMES, 75):04d}.jpg").convert("RGB").resize((270, 480), Image.Resampling.LANCZOS)
                d = ImageDraw.Draw(last_im)
                d.rectangle([0, 0, 270, 26], fill=(10, 12, 16))
                d.text((6, 6), pid, fill=(255, 224, 128))
                preview_tiles.append(last_im)
                shutil.rmtree(fdir, ignore_errors=True)
                print(f"  -> [OK] {out_mp4.name} ({out_mp4.stat().st_size / 1024 / 1024:.2f} MB)", flush=True)

            ctx.close()
            browser.close()
    finally:
        httpd.shutdown()
        httpd.server_close()

    sheet = Image.new("RGB", (270 * len(preview_tiles), 480), (12, 14, 18))
    for i, im in enumerate(preview_tiles):
        sheet.paste(im, (i * 270, 0))
    prev = DATA_DIR / "_earth_plates_preview.jpg"
    sheet.save(prev, quality=90)
    print(f"[DONE] 4 张卫星底片预检图已保存 -> {prev}", flush=True)


if __name__ == "__main__":
    main()
