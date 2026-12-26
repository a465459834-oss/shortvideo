#!/usr/bin/env python3
"""S02E01 科拉超深钻孔 · Phase B 本地渲染器（双轨）

方式同仓库 ep11_phase_b_render.py：Playwright 无头 Chromium 打开场景 HTML，
window.__SEEK__(t) 逐帧拨时钟（60fps）截图，MJPEG 管道喂 FFmpeg 编码；
场景 raw 拼接后烧硬字幕、混定版音轨（loudnorm I=-14 / TP=-1.0 标准化），
CRF 18 输出。音轨 v2.2 为定版，本脚本不重新配音、不改时间轴。

用法（在 render-package/ 目录）：
  python scripts/render_phase_b.py --approved            # 双轨全量
  python scripts/render_phase_b.py --approved --aspect 9x16
  python scripts/render_phase_b.py --probe               # 每镜 3 帧探针图，先看画面
  python scripts/render_phase_b.py --approved --only 1-1,5-8 --force
环境变量：JW_FORCE=1 强制重渲；JW_FRAME_LIMIT=3 探针帧数。
"""
import argparse
import asyncio
import http.server
import io
import json
import os
import socketserver
import subprocess
import sys
import threading
import time
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parent.parent
TIMELINE = ROOT / "timeline.json"
AUDIO = ROOT / "audio" / "s02e01_narration_v2.2.mp3"
SRT = ROOT / "audio" / "subtitles.srt"
OUT_DIR = ROOT / "output"
FPS = 60

ASPECTS = {
    "9x16": {"w": 1080, "h": 1920, "name": "S02_EP01_科拉超深钻孔_9x16_safe.mp4",
             "sub_size": 38, "sub_bottom": 1248},   # 字幕带避底部文案区
    "16x9": {"w": 1920, "h": 1080, "name": "S02_EP01_科拉超深钻孔_16x9.mp4",
             "sub_size": 40, "sub_bottom": 930},
}
CHROME_ARGS = [
    "--use-gl=angle", "--enable-webgl", "--ignore-gpu-blocklist",
    "--allow-file-access-from-files", "--autoplay-policy=no-user-gesture-required",
    "--hide-scrollbars", "--disable-features=CalculateNativeWinOcclusion",
]
# Windows 本地优先 d3d11（同仓库 ep11）；非 Windows 自动去掉
if sys.platform == "win32":
    CHROME_ARGS.insert(1, "--use-angle=d3d11")

FORCE = os.environ.get("JW_FORCE", "") == "1"


def ffmpeg_exe() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


FFMPEG = ffmpeg_exe()


def log(msg: str):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


def probe_duration(path: Path) -> float:
    r = subprocess.run([FFMPEG, "-i", str(path)], capture_output=True, text=True)
    for line in r.stderr.splitlines():
        if "Duration:" in line:
            tok = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = tok.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    return 0.0


def start_static_server(directory: Path):
    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass
    handler = lambda *a, **kw: QuietHandler(*a, directory=str(directory), **kw)
    httpd = socketserver.TCPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


async def render_scene(page, port: int, sc: dict, aspect: str, build_dir: Path,
                       frame_limit: int) -> Path:
    sid = sc["id"]
    raw = build_dir / f"{sid.replace('-', '_')}_raw.mp4"
    if frame_limit == 0 and not FORCE and raw.exists():
        log(f"[CACHE] 复用 {raw.name}（--force 可重渲）")
        return raw
    L = sc["duration_ms"] / 1000.0
    q = {"shot": sid, "aspect": aspect, "len": f"{L:.3f}", "theme": __import__("os").environ.get("THEME", "bright"), "render": "1"}
    url = f"http://127.0.0.1:{port}/scenes/scene.html?{urlencode(q)}"
    total_frames = frame_limit if frame_limit > 0 else int(round(L * FPS))
    log(f"[RENDER] {aspect} 镜{sid} {sc['type']} · {L:.2f}s ({total_frames} 帧)")
    await page.goto(url, wait_until="domcontentloaded", timeout=60000)
    await page.wait_for_function("() => window.__READY__ === true", timeout=45000)

    cmd = [FFMPEG, "-y", "-v", "error",
           "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(FPS), "-i", "-",
           "-fps_mode", "cfr", "-r", str(FPS), "-c:v", "libx264",
           "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", str(raw)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    errors = []
    t0 = time.time()
    for i in range(total_frames):
        if frame_limit > 0:
            fracs = [0.15, 0.55, 0.92]
            t = L * fracs[min(i, 2)]
        else:
            t = i / FPS
        await page.evaluate(f"window.__SEEK__({t:.5f})")
        if i % 90 == 0:
            err = await page.evaluate("() => window.__ERR__ || ''")
            if err:
                errors.append((round(t, 2), err))
        try:
            buf = await page.screenshot(type="jpeg", quality=92)
        except Exception:
            await asyncio.sleep(0.15)
            buf = await page.screenshot(type="jpeg", quality=92)
        proc.stdin.write(buf)
        if frame_limit == 0 and ((i + 1) % 600 == 0 or i + 1 == total_frames):
            el = time.time() - t0
            eta = (total_frames - i - 1) * (el / (i + 1)) / 60.0
            log(f"    镜{sid} {i+1}/{total_frames} · ETA {eta:.1f}min")
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg 管道失败：镜{sid}")
    if errors:
        raise RuntimeError(f"镜{sid} JS 渲染错误：{errors[:3]}")
    log(f"  [OK] 镜{sid} 用时 {time.time()-t0:.1f}s")
    return raw


def assemble(raw_paths, timeline, aspect: str):
    spec = ASPECTS[aspect]
    total_sec = timeline["total_duration_ms"] / 1000.0
    build_dir = OUT_DIR / f"build_{aspect.replace('x', 'x')}"
    final = OUT_DIR / spec["name"]
    n = len(raw_paths)

    # 音轨标准化：定版音轨已 -14.3 LUFS，loudnorm 单遍对齐 -14 / TP -1.0（同 ep11 末端链）
    final_audio = build_dir / "final_audio.m4a"
    subprocess.run(
        [FFMPEG, "-y", "-v", "error", "-i", str(AUDIO),
         "-af", "alimiter=limit=0.84:level=disabled,loudnorm=I=-14:TP=-1.0:LRA=7",
         "-t", f"{total_sec:.4f}", "-ar", "44100", "-ac", "2",
         "-c:a", "aac", "-b:a", "192k", str(final_audio)],
        check=True)

    # 硬字幕样式：字号按 288 高度基准换算（同 ep11），微软雅黑粗体白字黑描边
    k = 288.0 / spec["h"]
    style = ("FontName=Microsoft YaHei,Bold=1,"
             f"FontSize={round(spec['sub_size'] * k, 2)},"
             "PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BackColour=&H64000000,"
             f"BorderStyle=1,Outline={round(2.4 * k, 2)},Shadow=0.6,Alignment=2,"
             f"MarginV={int(round((spec['h'] - spec['sub_bottom']) * k))},"
             f"MarginL={int(round(68 * k))},MarginR={int(round(68 * k))}")
    srt_esc = str(SRT).replace("\\", "/").replace(":", "\\:")

    in_args = []
    for p in raw_paths:
        in_args += ["-i", str(p)]
    in_args += ["-i", str(final_audio)]
    v_norm = "".join(
        f"[{i}:v]setpts=PTS-STARTPTS,fps={FPS},settb=1/60000,format=yuv420p[v{i}];"
        for i in range(n))
    v_filt = (v_norm
              + "".join(f"[v{i}]" for i in range(n))
              + f"concat=n={n}:v=1:a=0[vcat];"
              + f"[vcat]fps={FPS},setpts=N/({FPS}*TB),"
              + f"subtitles='{srt_esc}':force_style='{style}',format=yuv420p[vout]")
    log(f"[ASSEMBLE] {aspect} 拼接 {n} 镜 + 字幕 + 音轨 → {final.name}")
    subprocess.run(
        [FFMPEG, "-y", "-v", "error", *in_args,
         "-filter_complex", v_filt,
         "-map", "[vout]", "-map", f"{n}:a:0",
         "-t", f"{total_sec:.4f}",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-maxrate", "10M", "-bufsize", "20M", "-pix_fmt", "yuv420p",
         "-c:a", "copy", "-movflags", "+faststart", str(final)],
        check=True)
    log(f"[SUCCESS] {final}（{probe_duration(final):.2f}s / 音轨 {total_sec:.2f}s）")
    return final


def qa_9frames(final: Path, build_dir: Path):
    from PIL import Image
    tot = probe_duration(final)
    fracs = [0.03, 0.12, 0.25, 0.38, 0.5, 0.63, 0.76, 0.88, 0.97]
    frames = []
    for idx, f in enumerate(fracs):
        fp = build_dir / f"qa9_{idx}.png"
        subprocess.run([FFMPEG, "-y", "-v", "error", "-ss", f"{max(0.05, tot*f):.2f}",
                        "-i", str(final), "-vframes", "1",
                        "-vf", "scale=360:-2", str(fp)], check=True)
        frames.append(fp)
    imgs = [Image.open(fp) for fp in frames]
    w, h = imgs[0].size
    sheet = Image.new("RGB", (w * 3, h * 3), (5, 7, 11))
    for i, im in enumerate(imgs):
        sheet.paste(im, ((i % 3) * w, (i // 3) * h))
    out = build_dir / "qa_9frames.png"
    sheet.save(out)
    log(f"[QA] 9 帧抽帧图：{out}")


async def run_aspect(aspect: str, timeline: dict, only: set, frame_limit: int):
    from playwright.async_api import async_playwright
    spec = ASPECTS[aspect]
    build_dir = OUT_DIR / f"build_{aspect}"
    build_dir.mkdir(parents=True, exist_ok=True)
    scenes = [sc for sc in timeline["scenes"] if not only or sc["id"] in only]
    httpd, port = start_static_server(ROOT)
    try:
        async with async_playwright() as pw:
            browser = None
            for ch in ("chrome", "msedge", None):
                try:
                    kw = {"headless": True, "args": CHROME_ARGS}
                    if ch:
                        kw["channel"] = ch
                    browser = await pw.chromium.launch(**kw)
                    log(f"[BROWSER] Chromium channel={ch or 'bundled'}")
                    break
                except Exception as exc:
                    log(f"[BROWSER] channel={ch or 'bundled'} 不可用：{exc}")
            if browser is None:
                raise RuntimeError("无可用 Chromium：请装 Chrome/Edge，或 playwright install chromium")
            page = await browser.new_page(
                viewport={"width": spec["w"], "height": spec["h"]}, device_scale_factor=1)
            raw_paths = []
            for sc in scenes:
                raw_paths.append(await render_scene(page, port, sc, aspect, build_dir, frame_limit))
            await browser.close()
        if frame_limit > 0:
            from PIL import Image
            probe_dir = build_dir / "probe"
            probe_dir.mkdir(exist_ok=True)
            rows = []
            for sc, rp in zip(scenes, raw_paths):
                subprocess.run([FFMPEG, "-y", "-v", "error", "-i", str(rp),
                                str(probe_dir / f"{sc['id'].replace('-','_')}_%02d.png")], check=True)
                rows.append([Image.open(probe_dir / f"{sc['id'].replace('-','_')}_{k:02d}.png")
                             .resize((270, 480) if aspect == "9x16" else (480, 270))
                             for k in (1, 2, 3)])
            cw, chh = rows[0][0].size
            sheet = Image.new("RGB", (cw * 3, chh * len(rows)), (5, 7, 11))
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
        final = assemble(raw_paths, timeline, aspect)
        qa_9frames(final, build_dir)
        return final
    finally:
        httpd.shutdown()


def main():
    ap = argparse.ArgumentParser(description="S02E01 Phase B 双轨渲染")
    ap.add_argument("--approved", action="store_true",
                    help="确认音轨 v2.2 与分镜已定版（全量渲染必填）")
    ap.add_argument("--aspect", choices=["9x16", "16x9", "both"], default="both")
    ap.add_argument("--only", default="", help="只渲指定镜，如 1-1,5-8")
    ap.add_argument("--force", action="store_true", help="忽略 raw 缓存强制重渲")
    ap.add_argument("--probe", action="store_true", help="每镜只渲 3 帧探针图")
    args = ap.parse_args()

    global FORCE
    FORCE = FORCE or args.force or args.probe
    if not args.probe and not args.approved:
        print("[BLOCKED] 全量渲染前请确认音轨 v2.2 定版，加 --approved；"
              "或先 --probe 看探针图。", file=sys.stderr)
        sys.exit(2)
    for f in (TIMELINE, AUDIO, SRT):
        if not f.exists():
            raise FileNotFoundError(f"缺文件：{f}（timeline 可用 scripts/make_timeline.py 生成）")
    timeline = json.loads(TIMELINE.read_text(encoding="utf-8"))
    only = {s.strip() for s in args.only.split(",") if s.strip()}
    aspects = ["9x16", "16x9"] if args.aspect == "both" else [args.aspect]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    finals = []
    for aspect in aspects:
        finals.append(asyncio.run(run_aspect(aspect, timeline, only, 3 if args.probe else 0)))
    log(f"[DONE] 产物：{[str(f) for f in finals if f]}")


if __name__ == "__main__":
    main()
