#!/usr/bin/env python3
"""
data/episodes/ep04_project_azorian/capture_skill_proof.py
使用 Playwright GPU Direct3D11 + 本地 HTTP 服务截取 4 张 EP 04 Skill 动效实机小样拼图：
  1. sim_clementine_claw.html?clean=1 -> 下降张爪准备抓取 K-129
  2. sim_clementine_claw.html?clean=1 -> 八臂抱死千吨上提 (-3,500m)
  3. sim_clementine_claw.html?clean=1 -> 3,000m 应力脆断 + 后半截艇身下坠
  4. iso_moonpool_gimbal.html         -> 04_anatomy 等距精密月池与万向节剖面
"""

from __future__ import annotations

import functools
import http.server
import io
import socketserver
import threading
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent.parent.parent


def load_font(size: int = 24) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for c in [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\consolab.ttf"]:
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def start_server(root: Path):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(root))
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    port = httpd.server_address[1]
    t = threading.Thread(target=httpd.serve_forever, daemon=True)
    t.start()
    return httpd, port


def main() -> None:
    httpd, port = start_server(PROJECT_ROOT)
    base = f"http://127.0.0.1:{port}/data/episodes/ep04_project_azorian"
    errors: list[str] = []

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=True,
                args=[
                    "--use-gl=angle",
                    "--use-angle=d3d11",
                    "--enable-webgl",
                    "--ignore-gpu-blocklist",
                ],
            )
            page = browser.new_page(viewport={"width": 960, "height": 720}, device_scale_factor=1.5)
            page.on("pageerror", lambda err: errors.append(f"PAGEERROR: {err}"))
            page.on("console", lambda msg: errors.append(f"CONSOLE[{msg.type}]: {msg.text}") if msg.type == "error" else None)

            tiles: list[tuple[str, Image.Image]] = []

            # Capture 1-3: 3D Clementine Claw (machine-skill)
            url_3d = f"{base}/sim_clementine_claw.html?clean=1"
            print(f"[CAPTURE] Loading {url_3d} ...", flush=True)
            page.goto(url_3d, wait_until="networkidle", timeout=45000)
            page.wait_for_function("() => typeof window.setSimState === 'function'", timeout=20000)
            time.sleep(0.6)

            shots_3d = [
                ("01 · 5,000m 下潜张爪逼近 K-129", {"phase": 0.16, "broken": False, "camPreset": "open"}),
                ("02 · 八臂机械爪锁死 1,750吨上提", {"phase": 0.65, "broken": False, "camPreset": "lock"}),
                ("03 · 3,000m 三爪脆断 · 后段坠渊", {"phase": 0.85, "broken": True, "camPreset": "fracture"}),
            ]
            for label, st in shots_3d:
                page.evaluate("(s) => window.setSimState(s)", st)
                time.sleep(0.25)
                raw = page.screenshot(type="png")
                im = Image.open(io.BytesIO(raw)).convert("RGB").resize((960, 720), Image.Resampling.LANCZOS)
                tiles.append((label, im))
                print(f"  captured {label}", flush=True)

            # Capture 4: 04_anatomy Dark Isometric Moon Pool Cutaway (?clean=1&static=1 full centered diagram)
            url_iso = f"{base}/iso_moonpool_gimbal.html?clean=1&static=1"
            print(f"[CAPTURE] Loading {url_iso} ...", flush=True)
            page.set_viewport_size({"width": 960, "height": 720})
            page.goto(url_iso, wait_until="load", timeout=20000)
            page.wait_for_function("() => typeof window.setIsoTime === 'function'", timeout=10000)
            page.evaluate("() => window.setIsoTime(1.6)")
            time.sleep(0.25)
            raw_iso = page.screenshot(type="png")
            im_iso = Image.open(io.BytesIO(raw_iso)).convert("RGB").resize((960, 720), Image.Resampling.LANCZOS)
            tiles.append(("04 · Moon Pool 月池与防浪万向节 (04_anatomy)", im_iso))
            print("  captured 04 · Moon Pool Cutaway", flush=True)

            browser.close()
    finally:
        httpd.shutdown()

    # Compose 2x2 proof sheet
    grid = Image.new("RGB", (960 * 2, 720 * 2), (8, 10, 14))
    draw = ImageDraw.Draw(grid)
    font = load_font(22)
    for idx, (lbl, im) in enumerate(tiles):
        ox = (idx % 2) * 960
        oy = (idx // 2) * 720
        grid.paste(im, (ox, oy))
        draw.rectangle([(ox + 16, oy + 14), (ox + 560, oy + 52)], fill=(8, 11, 16))
        draw.text((ox + 26, oy + 20), lbl, font=font, fill=(238, 210, 112))

    out_path = HERE / "qa_skills_motion_proof.png"
    grid.save(out_path, quality=94)
    print(f"[DONE] Saved 4-frame proof sheet -> {out_path}")
    print(f"[ERRORS] count={len(errors)}")
    for e in errors:
        print(" ", e)


if __name__ == "__main__":
    main()
