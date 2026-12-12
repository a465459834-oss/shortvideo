#!/usr/bin/env python3
"""
scripts/render_ep04_azorian_earth.py
为 EP 04《1974 CIA“亚速尔人计划”》渲染 3 条 100% 无字/无 HUD/无内置靶环的纯净 3D 卫星地球底片：
  1) az_01_k129_pacific.mp4      (北太平洋公海 40.00°N, 179.90°W 沉没海域俯冲)
  2) az_02_hawaii_pacific_arc.mp4 (夏威夷 -> 北太平洋深海 SOSUS 跨洋搜索弧线)
  3) az_03_spain_ep05.mp4        (大西洋 -> 西班牙维尔瓦海岸 EP 05 肉馅行动 37.18°N, 7.33°W)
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
OUT_DIR = PROJECT_ROOT / "output" / "ep04_azorian_earth_plates"
DATA_DIR = PROJECT_ROOT / "data" / "episodes" / "ep04_project_azorian"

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
        "id": "az_01_k129_pacific",
        "from": {"center": [-174.5, 34.0], "zoom": 3.4, "pitch": 34, "bearing": -14},
        "to": {"center": [-179.6, 40.0], "zoom": 5.5, "pitch": 52, "bearing": 10},
    },
    {
        "id": "az_02_hawaii_pacific_arc",
        "from": {"center": [-158.0, 22.0], "zoom": 3.5, "pitch": 35, "bearing": -24},
        "to": {"center": [-178.5, 39.2], "zoom": 4.4, "pitch": 46, "bearing": -8},
    },
    {
        "id": "az_03_spain_ep05",
        "from": {"center": [-12.5, 35.8], "zoom": 4.4, "pitch": 35, "bearing": 12},
        "to": {"center": [-7.1, 37.18], "zoom": 7.0, "pitch": 54, "bearing": -8},
    },
]


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_io(t: float) -> float:
    return 4 * t * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    ff = find_ffmpeg()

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
      center: [-176.5, 36.0],
      zoom: 3.5,
      pitch: 36,
      bearing: -12,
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
    base_url = f"http://127.0.0.1:{port}/{html_path.relative_to(PROJECT_ROOT).as_posix()}"

    preview_cells: List[Image.Image] = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(
                headless=True,
                args=["--use-gl=angle", "--use-angle=d3d11", "--enable-webgl", "--ignore-gpu-blocklist"],
            )
            page = b.new_page(viewport={"width": W, "height": H}, device_scale_factor=1.0)
            page.goto(base_url, wait_until="domcontentloaded")
            page.wait_for_function("() => window.__SAT_READY__ === true", timeout=30000)

            for pl in PLATES:
                pid = pl["id"]
                out_mp4 = OUT_DIR / f"{pid}.mp4"
                frames_dir = OUT_DIR / f"_frames_{pid}"
                shutil.rmtree(frames_dir, ignore_errors=True)
                frames_dir.mkdir(parents=True, exist_ok=True)

                print(f"[EARTH] Rendering {pid} ...", flush=True)
                fr, to = pl["from"], pl["to"]
                for i in range(N_FRAMES):
                    u = ease_io(i / max(1, N_FRAMES - 1))
                    cx = lerp(fr["center"][0], to["center"][0], u)
                    cy = lerp(fr["center"][1], to["center"][1], u)
                    zm = lerp(fr["zoom"], to["zoom"], u)
                    pt = lerp(fr["pitch"], to["pitch"], u)
                    br = lerp(fr["bearing"], to["bearing"], u)
                    page.evaluate(f"window.setCam([{cx:.5f}, {cy:.5f}], {zm:.4f}, {pt:.3f}, {br:.3f})")
                    fp = frames_dir / f"f_{i:04d}.jpg"
                    page.screenshot(path=str(fp), type="jpeg", quality=93)

                subprocess.run([
                    ff, "-y", "-framerate", str(FPS), "-i", str(frames_dir / "f_%04d.jpg"),
                    "-c:v", "libx264", "-preset", "fast", "-crf", "16", "-pix_fmt", "yuv420p", "-v", "error", str(out_mp4)
                ], check=True)
                shutil.rmtree(frames_dir, ignore_errors=True)
                print(f"  saved {out_mp4} ({out_mp4.stat().st_size/1024/1024:.2f} MB)", flush=True)

                raw = subprocess.run([
                    ff, "-ss", "1.5", "-i", str(out_mp4), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-v", "error", "-"
                ], capture_output=True, check=True).stdout
                preview_cells.append(Image.frombytes("RGB", (W, H), raw).resize((360, 640), Image.Resampling.LANCZOS))
            b.close()
    finally:
        httpd.shutdown()

    grid = Image.new("RGB", (360 * len(preview_cells), 640), (8, 10, 14))
    for i, im in enumerate(preview_cells):
        grid.paste(im, (i * 360, 0))
    prev = DATA_DIR / "_earth_plates_preview.jpg"
    grid.save(prev, quality=92)
    print(f"[EARTH-PREVIEW] saved -> {prev}")


if __name__ == "__main__":
    main()
