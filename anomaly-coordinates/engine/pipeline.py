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
import http.server
import json
import os
import shutil
import socketserver
import queue
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlencode

from . import guards
from .config import ENGINE_DIR, REPO_ROOT, load_registry

CHROME_ARGS = ["--use-gl=angle", "--enable-webgl", "--ignore-gpu-blocklist",
               "--allow-file-access-from-files",
               "--autoplay-policy=no-user-gesture-required",
               "--hide-scrollbars",
               "--disable-features=CalculateNativeWinOcclusion"]
if sys.platform == "win32":
    CHROME_ARGS.insert(1, "--use-angle=d3d11")


def ffmpeg_exe() -> str:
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
        "map_style": resolved_map_style,
    }
    (stage / "shots.js").write_text(
        "/* 由 engine 从 episode.json 生成，勿手改 */\n"
        "window.EPISODE = " + json.dumps(ep_meta, ensure_ascii=False, indent=2) + ";\n"
        "window.SHOTS = " + json.dumps(shots, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8")
    (stage / "scene.html").write_text(
        '<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8">'
        f'<title>{cfg["title"]}</title>'
        '<link href="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css" rel="stylesheet"><script src="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js"></script>'
        '<style>html,body{margin:0;padding:0;'
        'background:#F4F6F9;overflow:hidden}canvas{display:block}'
        '.maplibregl-ctrl-attrib,.maplibregl-ctrl-logo{display:none!important}</style></head>'
        '<body><canvas id="stage"></canvas>'
        '<script src="shots.js"></script>'
        '<script src="scene_kit.js"></script></body></html>', encoding="utf-8")
    return stage


def _static_server(directory: Path):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = lambda *a, **kw: Quiet(*a, directory=str(directory), **kw)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


async def _render_shot(page, port, cfg, shot, aspect, build_dir, frame_limit, force,
                       pipe="jpeg"):
    sid, fps = shot["id"], cfg["fps"]
    # probe 与 full 缓存分离：探针 3 帧不得污染全量 raw 缓存
    raw = build_dir / f"{sid.replace('-', '_')}_{'probe_' if frame_limit > 0 else '' }raw.mp4"
    if frame_limit == 0 and not force and raw.exists():
        log(f"[CACHE] 复用 {raw.name}（--force 可重渲）")
        return raw
    L = shot["duration_ms"] / 1000.0
    q = {"shot": sid, "aspect": aspect, "len": f"{L:.3f}",
         "t0": f"{shot.get('start_ms', 0) / 1000.0:.3f}",  # 全程地图底图相机全局时间连续
         "theme": cfg.get("theme", "bright"), "render": "1"}
    url = f"http://127.0.0.1:{port}/scene.html?{urlencode(q)}"
    total = frame_limit if frame_limit > 0 else int(round(L * fps))
    log(f"[RENDER] {aspect} 镜{sid} {shot['component']} · {L:.2f}s ({total} 帧) pipe={pipe}")
    await page.goto(url, wait_until="domcontentloaded", timeout=60000)
    await page.wait_for_function("() => window.__READY__ === true", timeout=180000)
    snap_info = await page.evaluate("() => window.__SNAP_INFO__ || ''")
    if snap_info:
        log(f"    镜{sid} 地图快照 {snap_info}")
    # 内存管道直喂 ffmpeg stdin：写线程喂帧，捕获与编码并行（ep10 做法）
    vcodec = "mjpeg" if pipe == "jpeg" else "png"
    proc = subprocess.Popen(
        [FFMPEG, "-y", "-v", "error", "-f", "image2pipe", "-vcodec", vcodec,
         "-framerate", str(fps), "-i", "-",
         "-fps_mode", "cfr", "-r", str(fps), "-c:v", "libx264",
         "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", str(raw)],
        stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    frame_q: queue.Queue = queue.Queue(maxsize=12)
    write_err = []

    def writer():
        # ffmpeg 提前退出时必须继续排空队列，否则生产者 put 堵死整条管线
        broken = False
        while True:
            buf = frame_q.get()
            if buf is None:
                break
            if broken:
                continue
            try:
                proc.stdin.write(buf)
            except Exception as exc:  # 管道断裂 = ffmpeg 提前退出
                write_err.append(str(exc))
                broken = True
        try:
            proc.stdin.close()
        except Exception:
            pass

    wt = threading.Thread(target=writer, daemon=True)
    wt.start()
    stderr_tail = []
    def _drain_stderr():  # 异步排空 stderr，防 PIPE 写满卡死 ffmpeg
        try:
            for line in proc.stderr:
                stderr_tail.append(line)
                del stderr_tail[:-40]
        except Exception:
            pass
    threading.Thread(target=_drain_stderr, daemon=True).start()
    shot_kw = {"type": "jpeg", "quality": 92} if pipe == "jpeg" else {"type": "png"}
    errors, t0 = [], time.time()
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
            try:
                buf = await page.screenshot(timeout=30000, **shot_kw)
            except Exception:
                await asyncio.sleep(0.15)
                buf = await page.screenshot(timeout=30000, **shot_kw)
            await asyncio.to_thread(frame_q.put, buf)
            if frame_limit == 0 and ((i + 1) % 600 == 0 or i + 1 == total):
                el = time.time() - t0
                log(f"    镜{sid} {i+1}/{total} · {60*(i+1)/el:.0f} 帧/分 · "
                    f"ETA {(total-i-1)*(el/(i+1))/60:.1f}min")
    finally:
        frame_q.put(None)
    wt.join(timeout=120)
    rc = proc.wait(timeout=180)
    if write_err or rc != 0:
        tail = b"".join(stderr_tail).decode("utf-8", "ignore")[-800:]
        raise RuntimeError(f"镜{sid} ffmpeg 管道失败 rc={rc} {write_err} {tail}")
    if errors:
        raise RuntimeError(f"镜{sid} JS 渲染错误：{errors[:3]}")
    el = time.time() - t0
    log(f"  [OK] 镜{sid} {total} 帧 用时 {el:.1f}s · {60*total/el:.0f} 帧/分")
    return raw


def assemble(cfg, raw_paths, aspect, build_dir, out_dir):
    spec, fps = cfg["aspects"][aspect], cfg["fps"]
    base = Path(cfg["_dir"])
    total_sec = cfg["_timeline"]["total_duration_ms"] / 1000.0
    final = out_dir / spec["output"]
    n = len(raw_paths)
    final_audio = build_dir / "final_audio.m4a"
    narration = base / cfg["audio"]
    if cfg.get("bgm_mix"):  # 时间戳对齐 SFX/BGM 混音并入管线（mix_bgm.py 不再散跑）
        mixed = narration.with_name(narration.stem + "_mixed.mp3")
        mix_script = base / "scripts" / "mix_bgm.py"
        if not mixed.exists() and mix_script.exists():
            log("[MIX] 生成 BGM/SFX 混音轨（时间戳对齐）")
            subprocess.run([sys.executable, str(mix_script)], check=True)
        if mixed.exists():
            narration = mixed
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
    v_norm = "".join(f"[{i}:v]setpts=PTS-STARTPTS,fps={fps},"
                     f"settb=1/60000,format=yuv420p[v{i}];" for i in range(n))
    v_filt = (v_norm + "".join(f"[v{i}]" for i in range(n))
              + f"concat=n={n}:v=1:a=0[vcat];"
              + f"[vcat]fps={fps},setpts=N/({fps}*TB),"
              + f"subtitles='{srt_esc}':force_style='{style}',format=yuv420p[vout]")
    log(f"[ASSEMBLE] {aspect} 拼接 {n} 镜 + 字幕 + 音轨 → {final.name}")
    tmp = build_dir / "assembled.mp4"
    subprocess.run([FFMPEG, "-y", "-v", "error", *in_args,
                    "-filter_complex", v_filt, "-map", "[vout]",
                    "-map", f"{n}:a:0", "-t", f"{total_sec:.4f}",
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                    "-maxrate", "10M", "-bufsize", "20M", "-pix_fmt", "yuv420p",
                    "-c:a", "copy", "-movflags", "+faststart", str(tmp)], check=True)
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


async def _run_aspect(cfg, aspect, only, frame_limit, force, workers=2, pipe="jpeg"):
    from playwright.async_api import async_playwright
    spec = cfg["aspects"][aspect]
    out_dir = Path(cfg["_dir"]) / "output"
    tag = cfg.get("build_tag")
    build_dir = out_dir / (f"build_{aspect}_{tag}" if tag else f"build_{aspect}")
    build_dir.mkdir(parents=True, exist_ok=True)
    stage = prepare_stage(cfg, build_dir)
    shots = [s for s in cfg["shots"] if not only or s["id"] in only]
    httpd, port = _static_server(stage)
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
            pages = [await browser.new_page(
                viewport={"width": spec["w"], "height": spec["h"]},
                device_scale_factor=1) for _ in range(n_workers)]
            work: asyncio.Queue = asyncio.Queue()
            for s in shots:
                work.put_nowait(s)
            raw_by_id = {}

            async def worker(page):
                while True:
                    try:
                        s = work.get_nowait()
                    except asyncio.QueueEmpty:
                        return
                    raw_by_id[s["id"]] = await _render_shot(
                        page, port, cfg, s, aspect, build_dir, frame_limit,
                        force or frame_limit > 0, pipe)

            await asyncio.gather(*[worker(p) for p in pages])
            await browser.close()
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
        final = assemble(cfg, raws, aspect, build_dir, out_dir)
        qa_9frames(final, build_dir)
        return final
    finally:
        httpd.shutdown()




def render(cfg, aspects, only=(), frame_limit=0, force=False, workers=2, pipe="jpeg"):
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
