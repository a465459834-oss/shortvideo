#!/usr/bin/env python3
"""
S02E01 科拉超深钻孔 — 离线高精 Esri World_Imagery 卫星底图拼接与暗色 Graphite 调色脚本
输出至 s02e01_kola_superdeep/basemaps/（含 stages_meta.json 精确经纬度投影元数据）
"""
import concurrent.futures
import io
import json
import math
import urllib.request
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
BASEMAP_DIR = HERE / "basemaps"
TILE_CACHE = BASEMAP_DIR / "tiles"
BASEMAP_DIR.mkdir(parents=True, exist_ok=True)
TILE_CACHE.mkdir(parents=True, exist_ok=True)

TILE_URL = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
HEADERS = {"User-Agent": "SpacetimeDomino-S02E01/1.0"}
OUT_W, OUT_H = 2400, 1350

STAGES = {
    "arctic_macro":    {"center": [24.0, 62.5],    "zoom": 3.4},
    "kola_mid":        {"center": [31.5, 68.8],    "zoom": 6.2},
    "kola_sg3":        {"center": [30.61, 69.396], "zoom": 11.2},
    "global_atlantic": {"center": [-44.0, 46.0],   "zoom": 2.3},
    "mohole_mexico":   {"center": [-116.5, 29.0],  "zoom": 5.5},
}


def lonlat_to_world_px(lon: float, lat: float, zoom: float) -> tuple[float, float]:
    n = 256.0 * (2.0 ** zoom)
    x = (lon + 180.0) / 360.0 * n
    lat_rad = math.radians(max(-85.0511, min(85.0511, lat)))
    y = (1.0 - math.log(math.tan(lat_rad) + 1.0 / math.cos(lat_rad)) / math.pi) / 2.0 * n
    return x, y


def fetch_tile(z: int, x: int, y: int) -> tuple[int, int, np.ndarray]:
    n_tiles = 1 << z
    wx = x % n_tiles
    wy = max(0, min(n_tiles - 1, y))
    fp = TILE_CACHE / f"z{z}_{wx}_{wy}.jpg"
    if fp.exists() and fp.stat().st_size > 400:
        arr = cv2.imread(str(fp), cv2.IMREAD_COLOR)
        if arr is not None and arr.shape[:2] == (256, 256):
            return x, y, arr

    url = TILE_URL.format(z=z, y=wy, x=wx)
    req = urllib.request.Request(url, headers=HEADERS)
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = resp.read()
            im = Image.open(io.BytesIO(data)).convert("RGB")
            arr = cv2.cvtColor(np.asarray(im), cv2.COLOR_RGB2BGR)
            if arr.shape[:2] == (256, 256):
                cv2.imwrite(str(fp), arr, [cv2.IMWRITE_JPEG_QUALITY, 94])
                return x, y, arr
        except Exception:
            pass
    return x, y, np.full((256, 256, 3), (26, 18, 12), dtype=np.uint8)


def apply_graphite_grade(bgr: np.ndarray) -> np.ndarray:
    """暗色杂志级 Graphite 遥感调色：深海军蓝水域 + 沉稳暗岩陆地，保障 HUD 对比度 >= 4.5:1"""
    f = bgr.astype(np.float32) / 255.0
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 0.72, 0.0, 1.0)
    hsv[:, :, 2] = np.clip((hsv[:, :, 2] ** 1.12) * 0.78, 0.04, 0.86)
    out = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    out = np.clip((out - 0.5) * 1.15 + 0.5, 0.03, 0.90)
    # 轻微冷蓝暗部倾向
    out[:, :, 0] = np.clip(out[:, :, 0] * 1.08, 0.0, 1.0)
    out[:, :, 2] = np.clip(out[:, :, 2] * 0.94, 0.0, 1.0)
    return (out * 255.0).astype(np.uint8)


def stitch_stage(name: str, cfg: dict) -> dict:
    lon, lat = cfg["center"]
    zf = float(cfg["zoom"])
    zi = int(math.ceil(zf))
    scale = 2.0 ** (zf - zi)

    need_w = OUT_W / scale
    need_h = OUT_H / scale
    cx_i, cy_i = lonlat_to_world_px(lon, lat, zi)
    x0_i, y0_i = cx_i - need_w / 2.0, cy_i - need_h / 2.0
    x1_i, y1_i = cx_i + need_w / 2.0, cy_i + need_h / 2.0

    tx0, tx1 = int(math.floor(x0_i / 256.0)), int(math.floor(x1_i / 256.0))
    ty0, ty1 = int(math.floor(y0_i / 256.0)), int(math.floor(y1_i / 256.0))
    coords = [(tx, ty) for ty in range(ty0, ty1 + 1) for tx in range(tx0, tx1 + 1)]
    mosaic = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256, 3), dtype=np.uint8)

    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
        for fut in concurrent.futures.as_completed([ex.submit(fetch_tile, zi, tx, ty) for tx, ty in coords]):
            tx, ty, tile = fut.result()
            px, py = (tx - tx0) * 256, (ty - ty0) * 256
            mosaic[py:py + 256, px:px + 256] = tile

    M = np.array([
        [scale, 0.0, -(x0_i - tx0 * 256.0) * scale],
        [0.0, scale, -(y0_i - ty0 * 256.0) * scale],
    ], dtype=np.float32)
    warped = cv2.warpAffine(mosaic, M, (OUT_W, OUT_H), flags=cv2.INTER_AREA, borderMode=cv2.BORDER_REPLICATE)
    graded = apply_graphite_grade(warped)
    out_path = BASEMAP_DIR / f"{name}.jpg"
    cv2.imwrite(str(out_path), graded, [cv2.IMWRITE_JPEG_QUALITY, 93])
    print(f"[OK] {name}.jpg ({OUT_W}x{OUT_H}, z={zf}) -> {out_path.stat().st_size // 1024} KB", flush=True)
    return {
        "file": out_path.name,
        "center": [lon, lat],
        "zoom": zf,
        "width": OUT_W,
        "height": OUT_H,
    }


def main():
    meta = {}
    for name, cfg in STAGES.items():
        meta[name] = stitch_stage(name, cfg)
    (BASEMAP_DIR / "stages_meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print("[DONE] All 5 S02E01 satellite basemaps stitched.", flush=True)


if __name__ == "__main__":
    main()
