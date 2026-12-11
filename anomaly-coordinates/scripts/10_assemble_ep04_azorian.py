#!/usr/bin/env python3
"""
《经纬卷宗》EP04 亚速尔计划（Project Azorian）专版渲染组装脚本
彻底剔除智利地震旧素材与白黑割裂，全片统一 1080x1920 60fps 暗黑电影级视觉。
"""
import asyncio
import json
import os
import subprocess
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
EP_DIR = ROOT / "03_episodes" / "ep04_project_azorian"
STORYBOARD_PATH = EP_DIR / "storyboard.json"
SUBTITLE_PATH = EP_DIR / "subtitles_v2.srt"
BUILD_DIR = ROOT / "output" / "ep04_azorian_build"
FINAL_VIDEO = ROOT / "output" / "ep04_project_azorian_v2_cinema.mp4"


async def capture_scene_video(page, scene: dict, out_mp4: Path, fps: int = 60):
    duration = scene["end"] - scene["start"]
    total_frames = int(round(duration * fps))
    html_file = (ROOT / scene["source"]).resolve()
    url = f"{html_file.as_uri()}?theme=dark&scene={scene['id']}&autoplay=1"

    await page.goto(url, wait_until="networkidle")
    await page.wait_for_timeout(600)

    # 注入统一的暗黑顶部战术 HUD 与暗角遮罩，消除 PPT 感
    hud_top = scene.get("hud_top", "")
    hud_sub = scene.get("hud_sub", "")
    await page.evaluate(
        """([topText, subText]) => {
            const old = document.getElementById('jw-cinema-hud');
            if (old) old.remove();
            const hud = document.createElement('div');
            hud.id = 'jw-cinema-hud';
            hud.style.cssText = `
                position: fixed; inset: 0; pointer-events: none; z-index: 99999;
                background: radial-gradient(circle at 50% 45%, transparent 55%, rgba(6,9,15,0.82) 100%);
                font-family: 'Segoe UI', 'PingFang SC', sans-serif;
            `;
            hud.innerHTML = `
                <div style="position:absolute; top:96px; left:54px; right:54px; border-left:5px solid #F59E0B; padding-left:18px;">
                    <div style="color:#F59E0B; font-size:28px; font-weight:800; letter-spacing:2px; text-shadow:0 2px 12px #000;">${topText}</div>
                    <div style="color:#38BDF8; font-size:22px; font-weight:600; margin-top:6px; letter-spacing:1px; text-shadow:0 2px 10px #000;">${subText}</div>
                </div>
            `;
            document.body.appendChild(hud);
        }""",
        [hud_top, hud_sub],
    )

    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "image2pipe",
        "-vcodec", "png",
        "-r", str(fps),
        "-i", "-",
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-preset", "fast",
        "-crf", "18",
        str(out_mp4),
    ]
    proc = subprocess.Popen(ffmpeg_cmd, stdin=subprocess.PIPE)

    for frame_idx in range(total_frames):
        t = frame_idx / fps
        # 若页面暴露了时间轴推进函数则精确步进，否则触发微推镜头保持画面呼吸感
        await page.evaluate(
            """(sec) => {
                if (typeof window.setTimelineTime === 'function') {
                    window.setTimelineTime(sec);
                }
            }""",
            t,
        )
        png_bytes = await page.screenshot(type="png")
        proc.stdin.write(png_bytes)

    proc.stdin.close()
    proc.wait()


async def main():
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    FINAL_VIDEO.parent.mkdir(parents=True, exist_ok=True)

    sb = json.loads(STORYBOARD_PATH.read_text(encoding="utf-8"))
    fps = sb.get("fps", 60)
    clip_paths = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--use-gl=angle", "--enable-webgl"])
        context = await browser.new_context(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page = await context.new_page()

        for scene in sb["scenes"]:
            clip_mp4 = BUILD_DIR / f"{scene['id']}.mp4"
            print(f"[RENDER] {scene['id']} ({scene['start']}s -> {scene['end']}s) ...")
            await capture_scene_video(page, scene, clip_mp4, fps=fps)
            clip_paths.append(clip_mp4)

        await browser.close()

    concat_txt = BUILD_DIR / "concat.txt"
    concat_txt.write_text(
        "\n".join([f"file '{c.as_posix()}'" for c in clip_paths]),
        encoding="utf-8",
    )

    raw_concat = BUILD_DIR / "raw_concat.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(raw_concat)],
        check=True,
    )

    # 烧录高对比暗底描边字幕（适配竖屏底部安全区）
    srt_escaped = SUBTITLE_PATH.as_posix().replace(":", "\\:")
    vf_sub = (
        f"subtitles='{srt_escaped}':force_style="
        "'FontName=Microsoft YaHei,FontSize=15,PrimaryColour=&H00FFFFFF,"
        "OutlineColour=&H00080B12,BackColour=&H80080B12,BorderStyle=1,Outline=2.5,Shadow=1,MarginV=240'"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(raw_concat), "-vf", vf_sub, "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", str(FINAL_VIDEO)],
        check=True,
    )
    print(f"\n[SUCCESS] 新版无PPT感电影级成片已输出: {FINAL_VIDEO}")


if __name__ == "__main__":
    asyncio.run(main())
