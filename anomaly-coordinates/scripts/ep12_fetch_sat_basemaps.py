#!/usr/bin/env python3
"""
EP.12 Remote-Sensing Spectral Hydrology — Hi-Res Esri World Imagery Stage Stitcher

Downloads real Esri World_Imagery 256x256 tiles in Web Mercator (EPSG:3857) for all
8 EP.12 camera stages, stitches them into crisp 2400x1350 supersampled PNGs with
dark-spectral remote-sensing color grading, and writes exact lon/lat -> pixel
projection metadata to data/episodes/ep12_aral_sea/sat_cache/stages_meta.json.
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

ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "data" / "episodes" / "ep12_aral_sea" / "sat_cache"
TILE_CACHE = CACHE_DIR / "tiles"
CACHE_DIR.mkdir(parents=True, exist_ok=True)
TILE_CACHE.mkdir(parents=True, exist_ok=True)

TILE_URL = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
HEADERS = {"User-Agent": "AnomalyCoordinatesSpectral/3.0"}

OUT_W, OUT_H = 2400, 1350

# 8 precision camera stages (center_lon, center_lat, zoom)
STAGES = {
    "eurasia":    {"center": [48.0, 56.0],   "zoom": 4.2},
    "basin":      {"center": [61.5, 44.0],   "zoom": 5.8},
    "watershed":  {"center": [62.4, 43.2],   "zoom": 6.6},
    "aral_full":  {"center": [59.85, 45.10], "zoom": 7.6},
    "moynaq":     {"center": [59.03, 43.77], "zoom": 11.2},
    "aralsk":     {"center": [61.52, 46.68], "zoom": 10.2},
    "north_aral": {"center": [60.65, 46.30], "zoom": 8.7},
    "kola_mid":   {"center": [30.61, 69.40], "zoom": 6.4},
    "kola":       {"center": [30.61, 69.40], "zoom": 8.6},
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
    return x, y, np.full((256, 256, 3), (20, 16, 12), dtype=np.uint8)


def apply_spectral_grade(bgr: np.ndarray) -> np.ndarray:
    """Rich dark remote-sensing spectral grading (high terrain contrast, calm mid-dark luma)."""
    f = bgr.astype(np.float32) / 255.0
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 0.78, 0.0, 1.0)  # Subtle desaturated realism
    hsv[:, :, 2] = np.clip((hsv[:, :, 2] ** 1.08) * 0.86, 0.04, 0.92)
    out = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    # Gentle S-curve contrast + subtle cool-slate shadow tint
    out = np.clip((out - 0.5) * 1.16 + 0.5, 0.03, 0.95)
    out[:, :, 0] = np.clip(out[:, :, 0] * 1.05, 0.0, 1.0)
    out[:, :, 2] = np.clip(out[:, :, 2] * 0.97, 0.0, 1.0)
    return (out * 255.0).astype(np.uint8)


def stitch_stage(name: str, cfg: dict) -> dict:
    lon, lat = cfg["center"]
    zf = float(cfg["zoom"])
    zi = int(math.ceil(zf))
    scale = 2.0 ** (zf - zi)  # <= 1.0, downsampling slightly for razor-sharp anti-aliasing!

    # Compute required pixel span in integer zoom zi space
    need_w = OUT_W / scale
    need_h = OUT_H / scale
    cx_i, cy_i = lonlat_to_world_px(lon, lat, zi)
    x0_i = cx_i - need_w / 2.0
    y0_i = cy_i - need_h / 2.0
    x1_i = cx_i + need_w / 2.0
    y1_i = cy_i + need_h / 2.0

    tx0, tx1 = int(math.floor(x0_i / 256.0)), int(math.floor(x1_i / 256.0))
    ty0, ty1 = int(math.floor(y0_i / 256.0)), int(math.floor(y1_i / 256.0))

    coords = [(tx, ty) for ty in range(ty0, ty1 + 1) for tx in range(tx0, tx1 + 1)]
    grid_w = (tx1 - tx0 + 1) * 256
    grid_h = (ty1 - ty0 + 1) * 256
    mosaic = np.zeros((grid_h, grid_w, 3), dtype=np.uint8)

    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
        futs = [ex.submit(fetch_tile, zi, tx, ty) for tx, ty in coords]
        for fut in concurrent.futures.as_completed(futs):
            tx, ty, tile = fut.result()
            px = (tx - tx0) * 256
            py = (ty - ty0) * 256
            mosaic[py : py + 256, px : px + 256] = tile

    # Sub-pixel exact warpAffine crop+resize to OUT_W x OUT_H!
    off_x = x0_i - tx0 * 256.0
    off_y = y0_i - ty0 * 256.0
    M = np.array([[scale, 0.0, -off_x * scale], [0.0, scale, -off_y * scale]], dtype=np.float64)
    cropped = cv2.warpAffine(mosaic, M, (OUT_W, OUT_H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT_101)
    graded = apply_spectral_grade(cropped)

    out_png = CACHE_DIR / f"stage_{name}.png"
    cv2.imwrite(str(out_png), graded)

    # Exact float projection constants for lonlat_to_stage_px(lon, lat)
    cx_f, cy_f = lonlat_to_world_px(lon, lat, zf)
    mean_luma = float(cv2.cvtColor(graded, cv2.COLOR_BGR2GRAY).mean())
    print(f"  [OK] stage_{name}.png ({OUT_W}x{OUT_H}, z={zf}<-{zi}, tiles={len(coords)}, luma={mean_luma:.1f})", flush=True)
    return {
        "file": out_png.name,
        "width": OUT_W,
        "height": OUT_H,
        "center": [lon, lat],
        "zoom": zf,
        "origin_world_x": cx_f - OUT_W / 2.0,
        "origin_world_y": cy_f - OUT_H / 2.0,
        "mean_luma": round(mean_luma, 1),
    }


def main():
    meta = {}
    for name, cfg in STAGES.items():
        meta[name] = stitch_stage(name, cfg)
    meta_path = CACHE_DIR / "stages_meta.json"
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[DONE] Saved {len(meta)} spectral satellite stages -> {meta_path}")


if __name__ == "__main__":
    main()
