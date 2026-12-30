"""引擎层管线：逐帧截图 → 内存管道直喂 FFmpeg → 合成（统一引擎一处实现）。

2026-12-26 按第一季 ep10 做法改造：
  地图快照仿射（scene_kit.js，逐帧不等瓦片）+ JPEG q92 管道直喂（捕获/编码并行）
  + 多 page 并行分镜 + 一次渲染双版裁切导出（横屏主渲，竖版 letterbox 导出）
  + 逐镜 raw 缓存保留（--only/--force，改哪镜只重渲哪镜）
内建防坑：
  F1  管道直喂须小样本实测花屏（--pipe png 为内存管道无损替代，仍不落盘）
  F3  探针先行 + raw 缓存增量重渲
  B4  alimiter=limit=0.84:level=disabled（禁自动补偿顶回 0dBFS）
  B8  amix/loudnorm 链尾 I=-14:TP=-1.0，成片响度实测附数据
  F2  第 0 帧海报 + attached_pic 封面轨
确定性主时钟：window.__SEEK__(t) 逐帧拨时钟，禁 rAF 漂移。
"""
import asyncio
import base64
import concurrent.futures
import http.server
import io
import json
import math
import os
import re
import shutil
import socketserver
import queue
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlencode

from . import guards
from .config import AC_ROOT, ENGINE_DIR, REPO_ROOT, load_registry

# 全片统一真卫星地图打底（S02E01 全面对齐 EP12 v4 亮色真卫星地图 + 悬浮圆角剖面窗）
DEFAULT_SNAP_SCALE = 1.65

BLANK_CHECK_SPEC = {
    "roi_norm": [0.20, 0.16, 0.82, 0.78],
    "map_min_roi_std": 12.0,
    "map_max_roi_luma_lowstd": 210.0,
    "map_lowstd_ceiling": 22.0,
    "map_max_grey_white_ratio": 0.75,
    "map_min_roi_luma": 12.0,
    "profile_min_roi_std": 6.0,
    "profile_min_roi_luma": 5.0,
    "profile_max_roi_luma": 240.0,
}

DEFAULT_TILE_URL = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
TILE_HEADERS = {"User-Agent": "AnomalyCoordinatesEngine/2.3"}


def get_snap_scale(cfg: dict) -> float:
    """单一配置源：获取底图超采样倍率（默认 1.65x，可由 --snap-scale 或 episode.json 覆盖）。"""
    try:
        v = float(cfg.get("snap_scale", DEFAULT_SNAP_SCALE) or DEFAULT_SNAP_SCALE)
        return max(1.0, min(2.5, v))
    except Exception:
        return DEFAULT_SNAP_SCALE


def shot_needs_map(shot: dict) -> bool:
    comp = str(shot.get("component", ""))
    if comp.startswith("piper_ab_"):
        return False
    return True


def _lonlat_to_tile_xy(lon: float, lat: float, z: int) -> tuple:
    n = 1 << z
    lat_c = max(-85.0511, min(85.0511, float(lat)))
    x = int(math.floor((float(lon) + 180.0) / 360.0 * n)) % n
    lat_rad = math.radians(lat_c)
    y = int(math.floor((1.0 - math.log(math.tan(lat_rad) + 1.0 / math.cos(lat_rad)) / math.pi) / 2.0 * n))
    y = max(0, min(n - 1, y))
    return x, y


def _parse_cam_table_from_scene_kit(scene_kit_path: Path) -> dict:
    """从统一引擎 scene_kit.js 提取所有镜头的 {c0, c1, z0, z1}，供预热瓦片复用，避免重复维护两份坐标表。"""
    if not scene_kit_path.exists():
        return {}
    src = scene_kit_path.read_text(encoding="utf-8", errors="ignore")
    pat = re.compile(
        r"([a-zA-Z0-9_]+)\s*:\s*\{\s*c0\s*:\s*\[\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\]\s*,"
        r"\s*c1\s*:\s*\[\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\]\s*,"
        r"\s*z0\s*:\s*([-\d.]+)\s*,\s*z1\s*:\s*([-\d.]+)"
    )
    cams = {}
    for m in pat.finditer(src):
        cams[m.group(1)] = {
            "c0": [float(m.group(2)), float(m.group(3))],
            "c1": [float(m.group(4)), float(m.group(5))],
            "z0": float(m.group(6)),
            "z1": float(m.group(7)),
        }
    return cams


def _fetch_single_tile(z: int, x: int, y: int, tile_cache_dir: Path, upstream_url: str) -> tuple:
    """下载并校验单张 256×256 卫星瓦片（自动重试 3 次，落盘缓存）。返回 (status, key)。"""
    from PIL import Image
    n = 1 << z
    wx = x % n
    wy = max(0, min(n - 1, y))
    fp = tile_cache_dir / f"z{z}_{wx}_{wy}.jpg"
    if fp.exists() and fp.stat().st_size > 400:
        return "cached", (z, wx, wy)
    url = upstream_url.replace("{z}", str(z)).replace("{y}", str(wy)).replace("{x}", str(wx))
    req = urllib.request.Request(url, headers=TILE_HEADERS)
    last_err = ""
    for _ in range(3):
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = resp.read()
            if len(data) < 400:
                last_err = f"too_small:{len(data)}"
                continue
            im = Image.open(io.BytesIO(data)).convert("RGB")
            if im.size != (256, 256):
                im = im.resize((256, 256))
            tmp = tile_cache_dir / f".tmp_z{z}_{wx}_{wy}_{threading.get_ident()}.jpg"
            im.save(tmp, format="JPEG", quality=93)
            os.replace(tmp, fp)
            return "downloaded", (z, wx, wy)
        except Exception as exc:
            last_err = str(exc)
            time.sleep(0.35)
    return f"failed:{last_err}", (z, wx, wy)


def prewarm_tiles(cfg: dict, shots: list, tile_cache_dir: Path,
                  scene_kit_path: Path = None, upstream_url: str = DEFAULT_TILE_URL) -> dict:
    """迁回 EP09/EP10/EP12 瓦片预热机制：渲染前并发预热本集全部地图镜头各缩放级瓦片到本地缓存。"""
    tile_cache_dir.mkdir(parents=True, exist_ok=True)
    sk_path = scene_kit_path or (ENGINE_DIR / "components" / "scene_kit.js")
    cams = _parse_cam_table_from_scene_kit(sk_path)
    snap_scale = get_snap_scale(cfg)
    spec_16x9 = (cfg.get("aspects") or {}).get("16x9") or {"w": 1920, "h": 1080}
    base_w, base_h = int(spec_16x9.get("w", 1920)), int(spec_16x9.get("h", 1080))
    snap_w = int(round(base_w * snap_scale))
    snap_h = int(round(base_h * snap_scale))
    zoom_comp = math.log2(1.0 / ((float(base_w) / snap_w) * 1.42))

    needed = set()
    by_shot = {}
    for s in shots:
        if not shot_needs_map(s):
            continue
        comp = s["component"]
        cam = cams.get(comp)
        if not cam:
            coords = cfg.get("coordinates") or [69.38, 30.64]
            cam = {"c0": [coords[1], coords[0]], "c1": [coords[1], coords[0]], "z0": 9.0, "z1": 9.0}
        z_min = min(cam["z0"], cam["z1"])
        z_max = max(cam["z0"], cam["z1"])
        # scene_kit.js buildSnaps 按 1 级步进取 level，实际 MapLibre 请求 ceil(snapZoom) 瓦片
        z_levels = set()
        lv = z_min
        while lv < z_max - 0.001:
            z_levels.add(max(1, min(15, int(math.floor(lv + zoom_comp)))))
            z_levels.add(max(1, min(15, int(math.ceil(lv + zoom_comp)))))
            lv += 1.0
        z_levels.add(max(1, min(15, int(math.floor(z_min + zoom_comp)))))
        z_levels.add(max(1, min(15, int(math.ceil(z_max + zoom_comp)))))
        z_levels.add(max(1, min(15, int(math.ceil(z_max + zoom_comp)) + 1)))

        shot_tiles = set()
        for zi in sorted(z_levels):
            # 在该缩放级，按镜头起止轨迹采样，覆盖 3168×1782 画幅 + 2 瓦片安全边距（杜绝左/底边缘漏瓦片）
            half_tx = max(3, int(math.ceil((snap_w / 256.0) * 0.5)) + 2)
            half_ty = max(3, int(math.ceil((snap_h / 256.0) * 0.5)) + 2)
            # 采样点限制在该 zoom 区间内，避免大跨度镜头在不需要的高缩放级预热无关远点
            sample_us = []
            for k in range(11):
                u = k / 10.0
                zu = cam["z0"] + (cam["z1"] - cam["z0"]) * u + zoom_comp
                if abs(zu - zi) <= 1.35:
                    sample_us.append(u)
            if not sample_us:
                sample_us = [0.0, 0.5, 1.0]
            n_tiles = 1 << zi
            for u in sample_us:
                lon = cam["c0"][0] + (cam["c1"][0] - cam["c0"][0]) * u
                lat = cam["c0"][1] + (cam["c1"][1] - cam["c0"][1]) * u
                cx, cy = _lonlat_to_tile_xy(lon, lat, zi)
                for dy in range(-half_ty, half_ty + 1):
                    ty = max(0, min(n_tiles - 1, cy + dy))
                    for dx in range(-half_tx, half_tx + 1):
                        tx = (cx + dx) % n_tiles
                        shot_tiles.add((zi, tx, ty))
        by_shot[f"{s['id']}({comp})"] = {"zooms": sorted(z_levels), "tile_count": len(shot_tiles)}
        needed.update(shot_tiles)

    t0 = time.time()
    downloaded = cached = failed = 0
    failed_samples = []
    if needed:
        log(f"[PREWARM] 开始预热地图瓦片：{len(needed)} 张（覆盖 {len(by_shot)} 个地图定位镜）...")
        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
            futs = [ex.submit(_fetch_single_tile, z, x, y, tile_cache_dir, upstream_url)
                    for (z, x, y) in sorted(needed)]
            for fut in concurrent.futures.as_completed(futs):
                st, key = fut.result()
                if st == "downloaded":
                    downloaded += 1
                elif st == "cached":
                    cached += 1
                else:
                    failed += 1
                    if len(failed_samples) < 8:
                        failed_samples.append({"tile": list(key), "error": st})
        log(f"[PREWARM] 瓦片预热完成：共 {len(needed)} 张（新下载 {downloaded} · 命中缓存 {cached} · 失败 {failed} · 耗时 {time.time()-t0:.1f}s）")
    else:
        log("[PREWARM] 当前待渲染镜均无卫星地图需求，跳过瓦片预热")

    return {
        "total_tiles": len(needed),
        "downloaded": downloaded,
        "cached": cached,
        "failed": failed,
        "failed_samples": failed_samples,
        "elapsed_s": round(time.time() - t0, 2),
        "by_shot": by_shot,
        "tile_cache_dir": str(tile_cache_dir),
    }

CHROME_ARGS = ["--use-gl=angle", "--enable-webgl", "--ignore-gpu-blocklist",
               "--allow-file-access-from-files",
               "--autoplay-policy=no-user-gesture-required",
               "--hide-scrollbars",
               "--disable-features=CalculateNativeWinOcclusion"]
if sys.platform == "win32":
    CHROME_ARGS.insert(1, "--use-angle=d3d11")


def ffmpeg_exe() -> str:
    sys_ff = shutil.which("ffmpeg")
    if sys_ff:
        return sys_ff
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


FFMPEG = ffmpeg_exe()


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def probe_duration(path: Path) -> float:
    r = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True)
    for line in r.stderr.splitlines():
        if "Duration:" in line:
            tok = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = tok.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def prepare_stage(cfg: dict, build_dir: Path) -> Path:
    """数据层 → 舞台：episode.json 生成 shots.js，组件库 scene_kit.js 拷入。"""
    stage = build_dir / "stage"
    stage.mkdir(parents=True, exist_ok=True)
    shutil.copy(ENGINE_DIR / "components" / "scene_kit.js", stage / "scene_kit.js")
    webgl_kit = ENGINE_DIR / "components" / "webgl_3d_kit.js"
    has_webgl_kit = webgl_kit.exists()
    if has_webgl_kit:
        shutil.copy(webgl_kit, stage / "webgl_3d_kit.js")
    base = Path(cfg["_dir"])
    for dest_name, rel_src in (cfg.get("stage_assets") or {}).items():
        src = Path(rel_src) if Path(rel_src).is_absolute() else (base / rel_src)
        if not src.exists():
            src = AC_ROOT / rel_src
        if src.exists():
            shutil.copy(src, stage / dest_name)
    shots = {}
    for s in cfg["shots"]:
        shots[s["id"]] = {"type": s["component"], **(s.get("params") or {})}
    reg = load_registry()
    map_styles = reg.get("map_styles") or {}
    style_name = cfg.get("map_style") or reg.get("default_map_style", "ep12_natural")
    style_preset = map_styles.get(style_name) or map_styles.get("ep12_natural") or {}
    resolved_paint = dict(style_preset.get("paint") or {})
    if isinstance(cfg.get("map_paint"), dict):
        resolved_paint.update(cfg["map_paint"])
    resolved_paint["raster-fade-duration"] = 0  # D7 铁律：禁瓦片淡入抖动
    resolved_map_style = {
        "name": style_name,
        "tiles": list(cfg.get("map_tiles") or style_preset.get("tiles") or [
            "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
        ]),
        "paint": resolved_paint,
    }
    ep_meta = {
        "episode_id": cfg.get("episode_id", ""),
        "slug": cfg.get("slug", ""),
        "title": cfg.get("title", ""),
        "series": cfg.get("series", ""),
        "coordinates": cfg.get("coordinates", []),
        "chapters": cfg.get("chapters", []),
        "coord_label": cfg.get("coord_label", ""),
        "total_duration_s": round(cfg.get("_timeline", {}).get("total_duration_ms", 178390) / 1000.0, 3),
        "snap_scale": get_snap_scale(cfg),
        "map_style": resolved_map_style,
    }
    (stage / "shots.js").write_text(
        "/* 由 engine 从 episode.json 生成，勿手改 */\n"
        "window.EPISODE = " + json.dumps(ep_meta, ensure_ascii=False, indent=2) + ";\n"
        "window.SHOTS = " + json.dumps(shots, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8")
    need_maplibre = any(shot_needs_map(s) for s in cfg["shots"])
    maplibre_tags = (
        '<link href="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css" rel="stylesheet">'
        '<script src="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js"></script>'
    ) if need_maplibre else ""
    webgl_tag = '<script src="webgl_3d_kit.js"></script>' if has_webgl_kit else ""
    (stage / "scene.html").write_text(
        '<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8">'
        f'<title>{cfg["title"]}</title>'
        f'{maplibre_tags}'
        '<style>html,body{margin:0;padding:0;'
        'background:#08121E;overflow:hidden}canvas{display:block}'
        '.maplibregl-ctrl-attrib,.maplibregl-ctrl-logo{display:none!important}</style></head>'
        '<body><canvas id="stage"></canvas>'
        f'<script src="shots.js"></script>{webgl_tag}'
        '<script src="scene_kit.js"></script></body></html>', encoding="utf-8")
    return stage


def _static_server(directory: Path, tile_cache_dir: Path = None, upstream_url: str = DEFAULT_TILE_URL):
    tile_re = re.compile(r"^/_tiles/(\d+)/(\d+)/(\d+)\.(?:jpg|jpeg|png)$")

    class ThreadingServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
        allow_reuse_address = True
        daemon_threads = True

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def do_GET(self):
            m = tile_re.match(self.path.split("?", 1)[0])
            if m and tile_cache_dir is not None:
                z, y, x = int(m.group(1)), int(m.group(2)), int(m.group(3))
                n = 1 << z
                wx, wy = x % n, max(0, min(n - 1, y))
                fp = tile_cache_dir / f"z{z}_{wx}_{wy}.jpg"
                if not (fp.exists() and fp.stat().st_size > 400):
                    _fetch_single_tile(z, wx, wy, tile_cache_dir, upstream_url)
                if fp.exists() and fp.stat().st_size > 400:
                    data = fp.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", "image/jpeg")
                    self.send_header("Content-Length", str(len(data)))
                    self.send_header("Cache-Control", "public, max-age=86400")
                    self.end_headers()
                    self.wfile.write(data)
                    return
                self.send_error(502, "Tile fetch failed")
                return
            super().do_GET()

    handler = lambda *a, **kw: Quiet(*a, directory=str(directory), **kw)
    httpd = ThreadingServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


def _frame_contrast_stats(img_bytes: bytes) -> tuple:
    """兼容旧调用：返回全帧 (mean_luma, std_luma)。"""
    from PIL import Image, ImageStat
    im = Image.open(io.BytesIO(img_bytes)).convert("L").resize((160, 90))
    st = ImageStat.Stat(im)
    return float(st.mean[0]), float(st.stddev[0])


def detect_blank_frame(img_bytes: bytes, is_map_shot: bool = True) -> tuple:
    """实测空帧/灰白底检测（迁回 EP10/EP12 口径并补中心地图 ROI 防底暗角/HUD 误放行）。

    检测区域：剔除顶部水印/左上 HUD/底部字幕暗角，取中心内容区 ROI (x∈[20%,82%], y∈[16%,78%])。
    返回 (is_blank: bool, stats: dict)。
    """
    from PIL import Image, ImageStat
    im_rgb = Image.open(io.BytesIO(img_bytes)).convert("RGB").resize((160, 90))
    im_gray = im_rgb.convert("L")
    st_full = ImageStat.Stat(im_gray)

    x0, y0, x1, y1 = (
        int(round(160 * BLANK_CHECK_SPEC["roi_norm"][0])),
        int(round(90 * BLANK_CHECK_SPEC["roi_norm"][1])),
        int(round(160 * BLANK_CHECK_SPEC["roi_norm"][2])),
        int(round(90 * BLANK_CHECK_SPEC["roi_norm"][3])),
    )
    roi_rgb = im_rgb.crop((x0, y0, x1, y1))
    roi_gray = im_gray.crop((x0, y0, x1, y1))
    st_roi = ImageStat.Stat(roi_gray)
    roi_luma = float(st_roi.mean[0])
    roi_std = float(st_roi.stddev[0])

    # 统计近似灰白回退底 (#DCE7F2 / #EEF3F8 / #F4F6F9) 像素占比
    px = list(roi_rgb.get_flattened_data() if hasattr(roi_rgb, "get_flattened_data") else roi_rgb.getdata())
    gw = 0
    for r, g, b in px:
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        if lum >= 205.0 and (max(r, g, b) - min(r, g, b)) <= 28:
            gw += 1
    gw_ratio = gw / max(1, len(px))

    reasons = []
    edge_bad_block = None
    if is_map_shot:
        is_deep_ocean = (15.0 <= roi_luma <= 55.0 and gw_ratio <= 0.10 and roi_std >= 3.5)
        if roi_std < BLANK_CHECK_SPEC["map_min_roi_std"] and not is_deep_ocean:
            reasons.append(f"roi_std={roi_std:.1f}<{BLANK_CHECK_SPEC['map_min_roi_std']}")
        if roi_luma > BLANK_CHECK_SPEC["map_max_roi_luma_lowstd"] and roi_std < BLANK_CHECK_SPEC["map_lowstd_ceiling"]:
            reasons.append(f"grey_white_wash(luma={roi_luma:.1f},std={roi_std:.1f})")
        if gw_ratio > BLANK_CHECK_SPEC["map_max_grey_white_ratio"]:
            reasons.append(f"grey_white_ratio={gw_ratio:.2f}>{BLANK_CHECK_SPEC['map_max_grey_white_ratio']}")
        if roi_luma < BLANK_CHECK_SPEC["map_min_roi_luma"]:
            reasons.append(f"black_frame(luma={roi_luma:.1f})")
        # 边缘分块漏瓦片巡检（拦截左侧竖列白块与底部灰白渐变坏瓦片，避开顶部水印条 y<8% 与底部字幕条 y>94%）
        bx_edges = [0, 32, 64, 96, 128, 160]
        by_edges = [8, 34, 60, 84]
        for r_i in range(len(by_edges) - 1):
            for c_i in range(len(bx_edges) - 1):
                blk_rgb = im_rgb.crop((bx_edges[c_i], by_edges[r_i], bx_edges[c_i + 1], by_edges[r_i + 1]))
                blk_px = list(blk_rgb.get_flattened_data() if hasattr(blk_rgb, "get_flattened_data") else blk_rgb.getdata())
                blk_gw = sum(1 for (r, g, b) in blk_px if (0.299 * r + 0.587 * g + 0.114 * b) >= 220.0 and (max(r, g, b) - min(r, g, b)) <= 22)
                blk_ratio = blk_gw / max(1, len(blk_px))
                blk_std = float(ImageStat.Stat(blk_rgb.convert("L")).stddev[0])
                if blk_ratio >= 0.48 and blk_std < 18.0:
                    edge_bad_block = f"r{r_i}c{c_i}(gw={blk_ratio:.2f},std={blk_std:.1f})"
                    break
            if edge_bad_block:
                break
        if edge_bad_block:
            reasons.append(f"edge_missing_tile({edge_bad_block})")
    else:
        if roi_std < BLANK_CHECK_SPEC["profile_min_roi_std"]:
            reasons.append(f"profile_flat(std={roi_std:.1f})")
        if roi_luma < BLANK_CHECK_SPEC["profile_min_roi_luma"]:
            reasons.append(f"profile_black(luma={roi_luma:.1f})")
        if roi_luma > BLANK_CHECK_SPEC["profile_max_roi_luma"]:
            reasons.append(f"profile_white(luma={roi_luma:.1f})")

    stats = {
        "full_luma": round(float(st_full.mean[0]), 2),
        "full_std": round(float(st_full.stddev[0]), 2),
        "roi_luma": round(roi_luma, 2),
        "roi_std": round(roi_std, 2),
        "grey_white_ratio": round(gw_ratio, 4),
        "reason": "; ".join(reasons),
    }
    return bool(reasons), stats


async def _cdp_screenshot(cdp, pipe: str = "jpeg") -> bytes:
    """复用 CDP session 直接抓帧（跳过 Playwright 稳定性等待开销，零画质损失）。"""
    params = {"format": "jpeg", "quality": 92} if pipe == "jpeg" else {"format": "png"}
    res = await cdp.send("Page.captureScreenshot", params)
    return base64.b64decode(res["data"])


async def _render_shot(page, cdp, port, cfg, shot, aspect, build_dir, frame_limit, force,
                       pipe="jpeg", retry_log=None, use_tile_proxy=True):
    sid, fps = shot["id"], cfg["fps"]
    is_map = shot_needs_map(shot)
    # probe 与 full 缓存分离：探针 3 帧不得污染全量 raw 缓存
    raw = build_dir / f"{sid.replace('-', '_')}_{'probe_' if frame_limit > 0 else ''}raw.mp4"
    if frame_limit == 0 and not force and raw.exists():
        log(f"[CACHE] 复用 {raw.name}（--force 可重渲）")
        return raw
    L = shot["duration_ms"] / 1000.0
    q = {"shot": sid, "aspect": aspect, "len": f"{L:.3f}",
         "t0": f"{shot.get('start_ms', 0) / 1000.0:.3f}",  # 全程地图底图相机全局时间连续
         "theme": cfg.get("theme", "bright"), "render": "1"}
    if use_tile_proxy:
        q["tile_base"] = f"http://127.0.0.1:{port}/_tiles/{{z}}/{{y}}/{{x}}.jpg"
    url = f"http://127.0.0.1:{port}/scene.html?{urlencode(q)}"
    total = frame_limit if frame_limit > 0 else int(round(L * fps))
    log(f"[RENDER] {aspect} 镜{sid} {shot['component']} ({'MAP' if is_map else 'PROFILE'}) · {L:.2f}s ({total} 帧) pipe={pipe}")

    # 收紧超时放大：本地 /_tiles/ 代理命中时最多 2×2，避免网络抖动时单镜卡死
    max_shot_attempts = 2
    max_load_tries = 2
    shot_record = {
        "shot": sid,
        "component": shot["component"],
        "is_map": is_map,
        "load_retries": 0,
        "frame_retries": 0,
        "shot_restarts": 0,
        "warmup_checks": [],
        "retry_events": [],
    }

    for shot_attempt in range(1, max_shot_attempts + 1):
        # 1) 加载并执行多时间点空帧/灰白底预检（迁回 EP10 多点预热+校验）
        loaded_ok = False
        last_fail_msg = ""
        for load_try in range(1, max_load_tries + 1):
            await page.goto(url, wait_until="domcontentloaded", timeout=45000)
            await page.wait_for_function("() => window.__READY__ === true", timeout=60000)
            snap_info = await page.evaluate("() => window.__SNAP_INFO__ || ''")
            snap_ok = await page.evaluate("() => window.__SNAP_OK__ !== false")
            probe_fracs = (0.02, 0.35, 0.70, 0.95) if is_map else (0.05, 0.50, 0.92)
            bad_pt = None
            pt_stats = []
            for frac in probe_fracs:
                t_chk = L * frac
                await page.evaluate(f"window.__SEEK__({t_chk:.5f})")
                probe_buf = await _cdp_screenshot(cdp, pipe)
                is_blank, st = detect_blank_frame(probe_buf, is_map_shot=is_map)
                st_rec = {"t": round(t_chk, 3), **st}
                pt_stats.append(st_rec)
                if is_blank:
                    bad_pt = st_rec
                    break
            shot_record["warmup_checks"] = pt_stats
            if snap_info:
                s0 = pt_stats[0]
                log(f"    镜{sid} 快照 {snap_info} (ROI首检 luma={s0['roi_luma']:.1f} std={s0['roi_std']:.1f} gw={s0['grey_white_ratio']:.2f})")
            if snap_ok and bad_pt is None:
                loaded_ok = True
                break
            shot_record["load_retries"] += 1
            last_fail_msg = f"snap_ok={snap_ok} bad_pt={bad_pt}"
            evt = {
                "stage": "warmup",
                "shot_attempt": shot_attempt,
                "load_try": load_try,
                "snap_ok": snap_ok,
                "bad_pt": bad_pt,
            }
            shot_record["retry_events"].append(evt)
            log(f"  [BLANK_RETRY {load_try}/{max_load_tries}] 镜{sid} 预检命中空帧/灰白底 ({last_fail_msg})，重载瓦片...")
            await asyncio.sleep(0.8)

        if not loaded_ok:
            if shot_attempt == max_shot_attempts:
                if retry_log is not None:
                    retry_log.append(shot_record)
                raise RuntimeError(f"镜{sid} 连续预检失败，阻断防灰白底：{last_fail_msg}")
            shot_record["shot_restarts"] += 1
            continue

        # 2) 第一遍中间片降编码开销（veryfast crf 15，最终 assemble 仍保持 medium crf 18 零画质损失）
        vcodec = "mjpeg" if pipe == "jpeg" else "png"
        x264_threads = "2" if frame_limit > 0 else "4"
        proc = subprocess.Popen(
            [FFMPEG, "-y", "-v", "error", "-f", "image2pipe", "-vcodec", vcodec,
             "-framerate", str(fps), "-i", "-",
             "-fps_mode", "cfr", "-r", str(fps), "-c:v", "libx264",
             "-threads", x264_threads, "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
             "-movflags", "+faststart", str(raw)],
            stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        frame_q: queue.Queue = queue.Queue(maxsize=12)
        write_err = []

        def writer():
            broken = False
            while True:
                buf = frame_q.get()
                if buf is None:
                    break
                if broken:
                    continue
                try:
                    proc.stdin.write(buf)
                except Exception as exc:
                    write_err.append(str(exc))
                    broken = True
            try:
                proc.stdin.close()
            except Exception:
                pass

        wt = threading.Thread(target=writer, daemon=True)
        wt.start()
        stderr_tail = []

        def _drain_stderr():
            try:
                for line in proc.stderr:
                    stderr_tail.append(line)
                    del stderr_tail[:-40]
            except Exception:
                pass

        threading.Thread(target=_drain_stderr, daemon=True).start()
        errors, t0 = [], time.time()
        restart_needed = False
        try:
            for i in range(total):
                t = L * [0.15, 0.55, 0.92][min(i, 2)] if frame_limit > 0 else i / fps
                await page.evaluate(f"window.__SEEK__({t:.5f})")
                if i % 90 == 0:
                    if proc.poll() is not None:
                        raise RuntimeError(f"镜{sid} ffmpeg 在第 {i} 帧提前退出 rc={proc.returncode}")
                    err = await page.evaluate("() => window.__ERR__ || ''")
                    if err:
                        errors.append((round(t, 2), err))
                buf = None
                for f_try in range(1, 3):
                    try:
                        cand = await _cdp_screenshot(cdp, pipe)
                    except Exception:
                        cand = await _cdp_screenshot(cdp, pipe)
                    is_blank, st = detect_blank_frame(cand, is_map_shot=is_map)
                    if not is_blank:
                        buf = cand
                        break
                    shot_record["frame_retries"] += 1
                    evt = {
                        "stage": "frame",
                        "shot_attempt": shot_attempt,
                        "frame_idx": i,
                        "t": round(t, 3),
                        "frame_try": f_try,
                        **st,
                    }
                    shot_record["retry_events"].append(evt)
                    log(f"  [FRAME_RETRY {f_try}/2] 镜{sid} f={i} t={t:.2f}s 命中空帧/灰白底 ({st['reason']})，重试抓帧...")
                    await page.evaluate(f"window.__SEEK__({t:.5f})")

                if buf is None:
                    restart_needed = True
                    shot_record["shot_restarts"] += 1
                    log(f"  [SHOT_RESTART {shot_attempt}/{max_shot_attempts}] 镜{sid} 第 {i} 帧连续重试仍为空帧，重载整镜...")
                    break
                await asyncio.to_thread(frame_q.put, buf)
                if frame_limit == 0 and ((i + 1) % 600 == 0 or i + 1 == total):
                    el = time.time() - t0
                    log(f"    镜{sid} {i+1}/{total} · {60*(i+1)/el:.0f} 帧/分 · "
                        f"ETA {(total-i-1)*(el/(i+1))/60:.1f}min")
        finally:
            frame_q.put(None)
        wt.join(timeout=120)
        rc = proc.wait(timeout=180)
        if restart_needed:
            if shot_attempt == max_shot_attempts:
                if retry_log is not None:
                    retry_log.append(shot_record)
                raise RuntimeError(f"镜{sid} 逐帧空帧重试耗尽（{max_shot_attempts} 轮），阻断防灰白底")
            await asyncio.sleep(1.5)
            continue
        if write_err or rc != 0:
            tail = b"".join(stderr_tail).decode("utf-8", "ignore")[-800:]
            raise RuntimeError(f"镜{sid} ffmpeg 管道失败 rc={rc} {write_err} {tail}")
        if errors:
            raise RuntimeError(f"镜{sid} JS 渲染错误：{errors[:3]}")
        el = time.time() - t0
        if retry_log is not None:
            retry_log.append(shot_record)
        log(f"  [OK] 镜{sid} {total} 帧 用时 {el:.1f}s · {60*total/el:.0f} 帧/分 "
            f"(重载重试={shot_record['load_retries']} 帧重试={shot_record['frame_retries']})")
        return raw


def assemble(cfg, raw_paths, aspect, build_dir, out_dir):
    spec, fps = cfg["aspects"][aspect], cfg["fps"]
    base = Path(cfg["_dir"])
    total_sec = cfg["_timeline"]["total_duration_ms"] / 1000.0
    final = out_dir / spec["output"]
    n = len(raw_paths)
    final_audio = build_dir / "final_audio.m4a"
    narration = base / cfg["audio"]
    bgm_asset_cfg = cfg.get("bgm_asset")
    use_engine_bgm = bool(cfg.get("bgm_mix")) and bool(bgm_asset_cfg)
    if cfg.get("bgm_mix") and not use_engine_bgm:  # 兼容旧集 mix_bgm.py 路径
        mixed = narration.with_name(narration.stem + "_mixed.mp3")
        mix_script = base / "scripts" / "mix_bgm.py"
        if not mixed.exists() and mix_script.exists():
            log("[MIX] 生成 BGM/SFX 混音轨（时间戳对齐）")
            subprocess.run([sys.executable, str(mix_script)], check=True)
        if mixed.exists():
            narration = mixed
    if use_engine_bgm:
        bgm_path = Path(bgm_asset_cfg)
        if not bgm_path.is_absolute():
            cand = base / bgm_asset_cfg
            bgm_path = cand if cand.exists() else (AC_ROOT / bgm_asset_cfg)
        if not bgm_path.exists():
            raise FileNotFoundError(f"找不到 BGM 素材：{bgm_path}")
        bgm_gain_db = float(cfg.get("bgm_gain_db", -11.0))
        fade_in_s = float(cfg.get("bgm_fade_in_s", 0.8))
        fade_out_s = float(cfg.get("bgm_fade_out_s", 0.45))
        fade_st = max(0.0, total_sec - fade_out_s)

        # 情绪骤停 BGM 留白窗口（如档案大图 2 秒收声呼吸口）
        hush_wins = cfg.get("bgm_hush_windows") or []
        hush_expr = ""
        if hush_wins:
            conds = "+".join(
                f"between(t,{float(w['start_s']):.3f},{float(w['end_s']):.3f})"
                for w in hush_wins
            )
            hush_expr = f",volume='if(gt({conds},0),0.08,1.0)':eval=frame"

        # 关键节点程序化短音效（声呐/重击/地震闷响/钻探/电报/发现提示）
        sfx_cues = cfg.get("sfx_cues") or []
        sfx_inputs = []
        sfx_filters = []
        sfx_labels = []
        if sfx_cues:
            from .sfx_synth import ensure_sfx_wav
            sfx_dir = build_dir / "sfx"
            for idx, cue in enumerate(sfx_cues):
                wav_p = ensure_sfx_wav(cue["type"], sfx_dir)
                in_idx = 2 + idx
                delay_ms = max(0, int(round(float(cue["at_s"]) * 1000.0)))
                gain_db = float(cue.get("gain_db", -8.0))
                lbl = f"sfx{idx}"
                sfx_inputs.extend(["-i", str(wav_p)])
                sfx_filters.append(
                    f"[{in_idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
                    f"volume={gain_db:+.1f}dB,adelay={delay_ms}|{delay_ms}[{lbl}];"
                )
                sfx_labels.append(f"[{lbl}]")

        log(f"[BGM] 统一引擎混音：{bgm_path.name} gain={bgm_gain_db:+.1f}dB fade_out={fade_out_s:.2f}s"
            + (f" sfx={len(sfx_cues)}" if sfx_cues else "")
            + (f" hush={len(hush_wins)}" if hush_wins else ""))
        mix_inputs = 2 + len(sfx_labels)
        fc_audio = (
            "[0:a]aformat=sample_rates=44100:channel_layouts=stereo,"
            "alimiter=limit=0.89:level=disabled,asplit=2[vo_main][vo_sc];"
            f"[1:a]aloop=loop=-1:size=2e+09,atrim=0:{total_sec:.4f},asetpts=PTS-STARTPTS,"
            f"aformat=sample_rates=44100:channel_layouts=stereo,volume={bgm_gain_db:+.1f}dB,"
            f"afade=t=in:st=0:d={fade_in_s:.2f},"
            f"afade=t=out:st={fade_st:.4f}:d={fade_out_s:.4f}:curve=qsin{hush_expr}[bgm_env];"
            "[bgm_env][vo_sc]sidechaincompress=threshold=0.03:ratio=2.8:attack=30:release=320:makeup=1[bgm_duck];"
            + "".join(sfx_filters)
            + f"[vo_main][bgm_duck]{''.join(sfx_labels)}amix=inputs={mix_inputs}:duration=longest:normalize=0,"
            "alimiter=limit=0.84:level=disabled,loudnorm=I=-14:TP=-1.0:LRA=7[aout]"
        )
        subprocess.run([FFMPEG, "-y", "-v", "error",
                        "-i", str(narration), "-i", str(bgm_path), *sfx_inputs,
                        "-filter_complex", fc_audio, "-map", "[aout]",
                        "-t", f"{total_sec:.4f}", "-ar", "44100", "-ac", "2",
                        "-c:a", "aac", "-b:a", "192k", str(final_audio)], check=True)
    else:
        subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(narration),
                        "-af", "alimiter=limit=0.84:level=disabled,"
                               "loudnorm=I=-14:TP=-1.0:LRA=7",
                        "-t", f"{total_sec:.4f}", "-ar", "44100", "-ac", "2",
                        "-c:a", "aac", "-b:a", "192k", str(final_audio)], check=True)
    k = 288.0 / spec["h"]
    # 轻薄半透明深色底条（BorderStyle=3），在明亮地图/沙漠底图及手机小屏上均清晰锐利
    style = ("FontName=Microsoft YaHei,Bold=1,"
             f"FontSize={round(spec.get('sub_size', 38) * k, 2)},"
             "PrimaryColour=&H00FFFFFF,OutlineColour=&H580E1726,"
             "BackColour=&H580E1726,BorderStyle=3,"
             f"Outline={round(5.5 * k, 2)},Shadow=0,Alignment=2,"
             f"MarginV={int(round((spec['h'] - spec.get('sub_bottom', spec['h']-80)) * k))},"
             f"MarginL={int(round(68 * k))},MarginR={int(round(68 * k))}")
    srt_esc = str(base / cfg["subtitles"]).replace("\\", "/").replace(":", "\\:")
    in_args = []
    for p in raw_paths:
        in_args += ["-i", str(p)]
    in_args += ["-i", str(final_audio)]
    shots_cfg = cfg["shots"]
    xfade_default = float(cfg.get("xfade_sec", 0.0) or 0.0)
    xfade_durs = [
        float(shots_cfg[i].get("xfade_in_sec", xfade_default) or 0.0)
        for i in range(1, n)
    ] if n > 1 else []
    if any(d > 0 for d in xfade_durs) and n > 1:
        # 交叉淡化拼接（支持全局 xfade_sec 与单镜 xfade_in_sec）：
        # 前镜尾帧按下一镜转场时长 d_{i+1} 补出 tpad 重叠缓冲，统一 settb=1/60000 防 timebase 漂移，
        # 按镜头精确 start_ms 做 xfade，彻底消除硬切跳变且全片总时长与口播/字幕毫秒级零漂移。
        parts = []
        for i in range(n):
            d_next = xfade_durs[i] if i < n - 1 else 0.0
            pad = f",tpad=stop_mode=clone:stop_duration={d_next:.3f}" if d_next > 0 else ""
            parts.append(f"[{i}:v]setpts=PTS-STARTPTS,fps={fps}{pad},settb=1/60000,format=yuv420p[v{i}];")
        prev = "v0"
        for i in range(1, n):
            d_cur = max(0.017, xfade_durs[i - 1])
            offset = shots_cfg[i]["start_ms"] / 1000.0
            nxt = "vcat" if i == n - 1 else f"vx{i}"
            parts.append(f"[{prev}][v{i}]xfade=transition=fade:duration={d_cur:.3f}:offset={offset:.4f},settb=1/60000[{nxt}];")
            prev = nxt
        v_filt = ("".join(parts)
                  + f"[vcat]fps={fps},setpts=N/({fps}*TB),"
                  + f"subtitles='{srt_esc}':force_style='{style}',format=yuv420p[vout]")
        log(f"[ASSEMBLE] {aspect} xfade({min(xfade_durs):.2f}–{max(xfade_durs):.2f}s) 拼接 {n} 镜 + 字幕 + 音轨 → {final.name}")
    else:
        v_norm = "".join(f"[{i}:v]setpts=PTS-STARTPTS,fps={fps},"
                         f"settb=1/60000,format=yuv420p[v{i}];" for i in range(n))
        v_filt = (v_norm + "".join(f"[v{i}]" for i in range(n))
                  + f"concat=n={n}:v=1:a=0[vcat];"
                  + f"[vcat]fps={fps},setpts=N/({fps}*TB),"
                  + f"subtitles='{srt_esc}':force_style='{style}',format=yuv420p[vout]")
        log(f"[ASSEMBLE] {aspect} 拼接 {n} 镜 + 字幕 + 音轨 → {final.name}")
    tmp = build_dir / "assembled.mp4"
    res = subprocess.run([FFMPEG, "-y", "-v", "error", *in_args,
                          "-filter_complex", v_filt, "-map", "[vout]",
                          "-map", f"{n}:a:0", "-t", f"{total_sec:.4f}",
                          "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                          "-maxrate", "10M", "-bufsize", "20M", "-pix_fmt", "yuv420p",
                          "-c:a", "copy", "-movflags", "+faststart", str(tmp)],
                         capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg 拼接失败 rc={res.returncode}: {res.stderr[-1200:]}")
    # F2：封面轨 attached_pic（取 0.5s 帧为海报）
    cover = build_dir / "cover.jpg"
    subprocess.run([FFMPEG, "-y", "-v", "error", "-ss", "0.5", "-i", str(tmp),
                    "-vframes", "1", str(cover)], check=True)
    subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(tmp), "-i", str(cover),
                    "-map", "0", "-map", "1", "-c", "copy",
                    "-disposition:v:1", "attached_pic",
                    "-movflags", "+faststart", str(final)], check=True)
    log(f"[SUCCESS] {final}（{probe_duration(final):.2f}s / 音轨 {total_sec:.2f}s）")
    return final


def qa_9frames(final, build_dir):
    from PIL import Image
    tot = probe_duration(final)
    frames = []
    for idx, f in enumerate([0.03, 0.12, 0.25, 0.38, 0.5, 0.63, 0.76, 0.88, 0.97]):
        fp = build_dir / f"qa9_{idx}.png"
        subprocess.run([FFMPEG, "-y", "-v", "error", "-ss", f"{max(0.05, tot*f):.2f}",
                        "-i", str(final), "-vframes", "1", "-vf", "scale=360:-2",
                        str(fp)], check=True)
        frames.append(fp)
    imgs = [Image.open(fp) for fp in frames]
    w, h = imgs[0].size
    sheet = Image.new("RGB", (w * 3, h * 3), (13, 27, 46))
    for i, im in enumerate(imgs):
        sheet.paste(im, ((i % 3) * w, (i // 3) * h))
    out = build_dir / "qa_9frames.png"
    sheet.save(out)
    log(f"[QA] 9 帧抽帧图：{out}")
    return out


async def _run_aspect(cfg, aspect, only, frame_limit, force, workers=4, pipe="jpeg"):
    from playwright.async_api import async_playwright
    t_total0 = time.time()
    spec = cfg["aspects"][aspect]
    out_dir = Path(cfg["_dir"]) / "output"
    tag = cfg.get("build_tag")
    # 探针与全量使用严格分离的构建目录，杜绝探针污染全量缓存
    suffix = "_probe" if frame_limit > 0 else ""
    build_dir = out_dir / (f"build_{aspect}_{tag}{suffix}" if tag else f"build_{aspect}{suffix}")
    build_dir.mkdir(parents=True, exist_ok=True)
    stage = prepare_stage(cfg, build_dir)
    shots = [s for s in cfg["shots"] if not only or s["id"] in only]

    # 迁回瓦片预热：渲染前预热本集全部地图镜头瓦片到本地缓存，并通过本地服务直供 MapLibre
    tile_cache_dir = build_dir / "tile_cache"
    reg = load_registry()
    style_name = cfg.get("map_style") or reg.get("default_map_style", "ep12_natural")
    style_preset = (reg.get("map_styles") or {}).get(style_name) or {}
    upstream_tiles = list(cfg.get("map_tiles") or style_preset.get("tiles") or [DEFAULT_TILE_URL])
    upstream_url = upstream_tiles[0]
    prewarm_rep = prewarm_tiles(cfg, shots, tile_cache_dir,
                                scene_kit_path=stage / "scene_kit.js",
                                upstream_url=upstream_url)
    (build_dir / "tile_prewarm_report.json").write_text(
        json.dumps(prewarm_rep, ensure_ascii=False, indent=2), encoding="utf-8")

    httpd, port = _static_server(stage, tile_cache_dir=tile_cache_dir, upstream_url=upstream_url)
    retry_log = []
    try:
        async with async_playwright() as pw:
            browser = None
            for ch in ("chrome", "msedge", None):
                try:
                    kw = {"headless": True, "args": CHROME_ARGS}
                    if ch:
                        kw["channel"] = ch
                    browser = await pw.chromium.launch(**kw)
                    log(f"[BROWSER] Chromium channel={ch or 'bundled'} workers={workers}")
                    break
                except Exception as exc:
                    log(f"[BROWSER] channel={ch or 'bundled'} 不可用：{exc}")
            if browser is None:
                raise RuntimeError("无可用 Chromium：请装 Chrome/Edge，或 playwright install chromium")
            n_workers = max(1, min(workers, len(shots)))
            # 复用单一 BrowserContext + 每个 worker 固定复用 Page 与 CDP session
            context = await browser.new_context(
                viewport={"width": spec["w"], "height": spec["h"]},
                device_scale_factor=1)
            worker_slots = []
            for _ in range(n_workers):
                pg = await context.new_page()
                cdp = await context.new_cdp_session(pg)
                worker_slots.append((pg, cdp))
            work: asyncio.Queue = asyncio.Queue()
            for s in shots:
                work.put_nowait(s)
            raw_by_id = {}
            t_shots0 = time.time()

            async def worker(page, cdp):
                while True:
                    try:
                        s = work.get_nowait()
                    except asyncio.QueueEmpty:
                        return
                    raw_by_id[s["id"]] = await _render_shot(
                        page, cdp, port, cfg, s, aspect, build_dir, frame_limit,
                        force or frame_limit > 0, pipe, retry_log=retry_log,
                        use_tile_proxy=True)

            await asyncio.gather(*[worker(pg, cdp) for pg, cdp in worker_slots])
            t_shots = time.time() - t_shots0
            log(f"[TIMING] 分镜渲染阶段耗时：{t_shots:.1f}s（{len(shots)} 镜 · workers={n_workers} · fps={cfg['fps']} · snap={get_snap_scale(cfg):.2f}x）")
            await context.close()
            await browser.close()
        (build_dir / "blank_retry_log.json").write_text(
            json.dumps({
                "spec": BLANK_CHECK_SPEC,
                "total_load_retries": sum(r["load_retries"] for r in retry_log),
                "total_frame_retries": sum(r["frame_retries"] for r in retry_log),
                "total_shot_restarts": sum(r["shot_restarts"] for r in retry_log),
                "shots": retry_log,
            }, ensure_ascii=False, indent=2), encoding="utf-8")
        raws = [raw_by_id[s["id"]] for s in shots]
        if frame_limit > 0:
            from PIL import Image
            probe_dir = build_dir / "probe"
            probe_dir.mkdir(exist_ok=True)
            rows = []
            for s, rp in zip(shots, raws):
                subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(rp),
                                str(probe_dir / f"{s['id'].replace('-', '_')}_%02d.png")],
                               check=True)
                rows.append([Image.open(probe_dir / f"{s['id'].replace('-', '_')}_{k:02d}.png")
                             .resize((480, 270))
                             for k in (1, 2, 3)])
            cw, chh = rows[0][0].size
            sheet = Image.new("RGB", (cw * 3, chh * len(rows)), (13, 27, 46))
            for r, row in enumerate(rows):
                for c, im in enumerate(row):
                    sheet.paste(im, (c * cw, r * chh))
            out = probe_dir / "probe_sheet.png"
            sheet.save(out)
            log(f"[PROBE] 探针图（每镜 3 帧）：{out}")
            return None
        if only:
            log("[SKIP] --only 模式只渲单镜 raw，不拼接成片")
            return None
        t_asm0 = time.time()
        final = assemble(cfg, raws, aspect, build_dir, out_dir)
        t_asm = time.time() - t_asm0
        log(f"[TIMING] assemble() 耗时：{t_asm:.1f}s · 全流程总耗时：{time.time() - t_total0:.1f}s")
        qa_9frames(final, build_dir)
        return final
    finally:
        httpd.shutdown()




def render(cfg, aspects, only=(), frame_limit=0, force=False, workers=4, pipe="jpeg"):
    """只出横屏（老板令）：aspects 仅 16x9，逐镜 raw 缓存复用。"""
    return [asyncio.run(_run_aspect(cfg, a, set(only), frame_limit, force, workers, pipe))
            for a in aspects]


def post_qa(cfg, finals):
    """渲染后质检：响度实测 + Domino-Gate 安全区实测，报告附实测值。"""
    checks = []
    for aspect, final in finals:
        if not final:
            continue
        try:
            checks.append({**guards.loudness_check(
                FFMPEG, final, cfg.get("loudness_target",
                                       {"integrated_lufs": -14.0, "true_peak_dbtp": -1.0})),
                "name": f"B8/G2 响度实测[{aspect}]"})
        except guards.GuardFail as e:
            checks.append({"name": f"B8/G2 响度实测[{aspect}]", "status": "FAIL",
                           "measured": {"error": str(e)}})
        profile = "landscape_180s"
        c = guards.domino_gate_check(REPO_ROOT, cfg["slug"], final, profile, cfg.get("theme", "bright"))
        c["name"] += f"[{aspect}/{profile}]"
        checks.append(c)
    out = Path(cfg["_dir"]) / "output" / "engine_qa_report.json"
    return guards.write_qa_report(out, checks), out
