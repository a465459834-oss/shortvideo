#!/usr/bin/env python3
"""
S02E01《1970 科拉半岛超深钻孔》主合成渲染管线（V13 暗色杂志信息图 + GSAP 物理阻尼）
用法：
  python s02e01_kola_superdeep/10_assemble_s02e01.py
输出：
  - anomaly-coordinates/output/s02_ep01_kola_v1.mp4 (1080x1920, 30fps, H.264 8-12Mbps, AAC 192k, faststart)
  - anomaly-coordinates/data/episodes/s02_ep01_kola_borehole/qa_s02_ep01_v1_9frames.png
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import cv2
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
sys.path.insert(0, str(REPO_ROOT / "anomaly-coordinates" / "scripts"))
sys.path.insert(0, str(HERE))

from infographic_hud_py import TOKENS, clamp01, ease_power3_out  # noqa: E402
from scenes.scene_a_depth_ruler import render_scene_a  # noqa: E402
from scenes.scene_b_lunar_to_kola import render_scene_b  # noqa: E402
from scenes.scene_c_7000m_cutaway import render_scene_c  # noqa: E402
from scenes.scene_d_lock_and_split import render_scene_s04, render_scene_s05  # noqa: E402
from scenes.scene_e_outro_mohole import render_scene_s06  # noqa: E402

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
W, H = 1080, 1920
STAGE_W, STAGE_H, STAGE_Y0 = 1080, 608, 560
FPS = 30


def load_fonts() -> dict:
    yahei_b = r"C:\Windows\Fonts\msyhbd.ttc"
    yahei_r = r"C:\Windows\Fonts\msyh.ttc"
    mono_b = r"C:\Windows\Fonts\consolab.ttf"
    mono_r = r"C:\Windows\Fonts\consola.ttf"
    if not Path(yahei_b).exists():
        yahei_b = yahei_r
    if not Path(mono_b).exists():
        mono_b = mono_r
    return {
        "hero_lg":  ImageFont.truetype(yahei_b, 50),
        "hero_md":  ImageFont.truetype(yahei_b, 42),
        "hero_sm":  ImageFont.truetype(yahei_b, 32),
        "body_md":  ImageFont.truetype(yahei_b, 26),
        "body_sm":  ImageFont.truetype(yahei_r, 23),
        "body_xs":  ImageFont.truetype(yahei_r, 20),
        "stamp":    ImageFont.truetype(yahei_b, 28),
        "nav":      ImageFont.truetype(yahei_b, 22),
        "brand":    ImageFont.truetype(yahei_b, 76),
        "brand_sub": ImageFont.truetype(mono_r, 22),
        "mono_sm":  ImageFont.truetype(mono_b, 19),
        "mono_xs":  ImageFont.truetype(mono_r, 17),
    }


def draw_top_chapter_bar(canvas: Image.Image, chapters: list, active_chapter: str, alpha: float, fonts: dict):
    if alpha <= 0.01:
        return
    ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    bar_y = 486
    d.line([(40, bar_y + 42), (1040, bar_y + 42)], fill=(248, 250, 252, int(36 * alpha)), width=1)
    step = 1000 // len(chapters)
    for idx, ch in enumerate(chapters):
        x = 40 + idx * step
        is_act = ch == active_chapter
        col = (255, 184, 0, int(255 * alpha)) if is_act else (148, 163, 184, int(170 * alpha))
        d.text((x + 4, bar_y + 8), ch, font=fonts["nav"], fill=col)
        if is_act:
            d.rectangle((x + 4, bar_y + 40, x + step - 18, bar_y + 44), fill=(255, 184, 0, int(255 * alpha)))
    canvas.alpha_composite(ov)


def draw_brand_close(canvas: Image.Image, alpha: float, fonts: dict):
    if alpha <= 0.01:
        return
    ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    title = "时空多米诺"
    sub = "SPACETIME DOMINO // SEASON 02"
    tw = d.textlength(title, font=fonts["brand"])
    sw = d.textlength(sub, font=fonts["brand_sub"])
    cy = 860
    # 细腻暗金色主标题
    d.text(((W - tw) * 0.5, cy), title, font=fonts["brand"], fill=(218, 176, 88, int(255 * alpha)))
    d.text(((W - sw) * 0.5, cy + 96), sub, font=fonts["brand_sub"], fill=(148, 163, 184, int(210 * alpha)))
    canvas.alpha_composite(ov)


def build_ass_subtitles(srt_path: Path, ass_path: Path):
    """生成抖音安全区简体硬字幕（y=1246，最后一条同步 1.0s 渐隐）"""
    raw = srt_path.read_text(encoding="utf-8").strip()
    blocks = [b.strip().splitlines() for b in raw.split("\n\n") if b.strip()]
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Microsoft YaHei,40,&H00F8FAFC,&H000000FF,&H000B1220,&H64000000,1,0,0,0,100,100,1,0,1,2.6,0,2,56,56,674,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    def srt_to_ass_t(ts: str) -> str:
        hms, ms = ts.strip().split(",")
        h, m, s = hms.split(":")
        return f"{int(h)}:{m}:{s}.{int(ms)//10:02d}"

    lines = [header]
    for i, blk in enumerate(blocks):
        if len(blk) < 3:
            continue
        t0, t1 = blk[1].split("-->")
        txt = "\\N".join(blk[2:])
        if i == len(blocks) - 1:
            txt = "{\\fad(0,1000)}" + txt
        lines.append(f"Dialogue: 0,{srt_to_ass_t(t0)},{srt_to_ass_t(t1)},Default,,0,0,0,,{txt}")
    ass_path.write_text("\n".join(lines), encoding="utf-8")


def main():
    t_start = time.time()
    cfg = json.loads((HERE / "config_s02e01.json").read_text(encoding="utf-8"))
    timeline = json.loads((HERE / cfg["timeline_json"]).read_text(encoding="utf-8"))
    audio_path = (HERE / cfg["audio_master"]).resolve()
    srt_path = (HERE / cfg["subtitle_srt"]).resolve()
    out_mp4 = (HERE / cfg["output_mp4"]).resolve()
    qa_png = (HERE / cfg["qa_contact_sheet"]).resolve()
    out_mp4.parent.mkdir(parents=True, exist_ok=True)

    # 加载离线卫星底图
    bdir = HERE / "basemaps"
    metas = json.loads((bdir / "stages_meta.json").read_text(encoding="utf-8"))
    basemaps = {k: cv2.imread(str(bdir / v["file"]), cv2.IMREAD_COLOR) for k, v in metas.items()}
    fonts = load_fonts()

    # 准备 ASS 字幕
    ass_path = HERE / "_s02e01_subs.ass"
    build_ass_subtitles(srt_path, ass_path)

    scenes = timeline["scenes"]
    total_sec = float(timeline["total_duration_sec"])
    total_frames = int(round(total_sec * FPS))
    chapters = cfg["chapters"]
    print(f"[S02E01] Rendering {total_frames} frames ({total_sec:.2f}s @ {FPS}fps) -> {out_mp4.name}", flush=True)

    # 临时无字幕视频管道
    raw_mp4 = HERE / "_s02e01_raw.mp4"
    cmd = [
        FFMPEG, "-y", "-v", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "bgr24",
        "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(audio_path),
        "-c:v", "libx264", "-preset", "medium", "-crf", "19",
        "-maxrate", "12M", "-bufsize", "24M", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-shortest",
        str(raw_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    assert proc.stdin is not None

    # 9 宫格抽检帧点
    qa_fracs = [0.02, 0.08, 0.14, 0.36, 0.56, 0.69, 0.78, 0.87, 0.96]
    qa_indices = {int(round(f * (total_frames - 1))): idx for idx, f in enumerate(qa_fracs)}
    qa_frames = {}

    for f_idx in range(total_frames):
        t = f_idx / float(FPS)
        # 定位当前幕次
        sc = scenes[-1]
        for s in scenes:
            if s["start_ms"] / 1000.0 <= t < s["end_ms"] / 1000.0:
                sc = s
                break
        sid = sc["id"]
        t_local = max(0.0, t - sc["start_ms"] / 1000.0)
        sc_dur = sc["duration_ms"] / 1000.0

        brand_alpha = 0.0
        nav_alpha = 1.0
        if sid == "S01":
            stage = render_scene_a(t_local, sc_dur, fonts)
        elif sid == "S02":
            stage = render_scene_b(t_local, sc_dur, basemaps, metas, fonts)
        elif sid == "S03":
            stage = render_scene_c(t_local, sc_dur, fonts)
        elif sid == "S04":
            stage = render_scene_s04(t_local, sc_dur, fonts)
        elif sid == "S05":
            stage = render_scene_s05(t_local, sc_dur, fonts)
        else:
            stage, brand_alpha = render_scene_s06(t_local, sc_dur, basemaps, metas, fonts)
            # 进入结尾落版前 1.0s 同步隐藏章节条
            t_fade = max(sc_dur - 2.3, 21.8)
            if t_local >= t_fade:
                nav_alpha = 1.0 - clamp01((t_local - t_fade) / 1.0)
            else:
                nav_alpha = 0.0 if t_local >= 9.9 else 1.0 - clamp01((t_local - 9.2) / 0.7)

        # 合成到 1080x1920 纯黑竖屏母版
        frame = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        frame.alpha_composite(stage, (0, STAGE_Y0))
        # 顶部系列眉标（落版时同步隐去）
        if nav_alpha > 0.01:
            d_top = ImageDraw.Draw(frame)
            d_top.text((40, 442), "经纬卷宗 // SEASON 02 · EP.01  1970 科拉超深钻孔", font=fonts["body_xs"],
                       fill=(148, 163, 184, int(200 * nav_alpha)))
        draw_top_chapter_bar(frame, chapters, sc["chapter"], nav_alpha, fonts)
        if brand_alpha > 0.01:
            draw_brand_close(frame, brand_alpha, fonts)

        bgr = cv2.cvtColor(np.asarray(frame.convert("RGB")), cv2.COLOR_RGB2BGR)
        proc.stdin.write(bgr.tobytes())

        if f_idx in qa_indices:
            qa_frames[qa_indices[f_idx]] = (t, bgr.copy())
        if f_idx % 300 == 0:
            print(f"  frame {f_idx}/{total_frames} ({100.0 * f_idx / total_frames:.1f}%) | {sid} t={t:.1f}s", flush=True)

    proc.stdin.close()
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg raw encode failed: {ret}")

    # 烧录 ASS 简体硬字幕 + faststart 封装成片
    ass_escaped = str(ass_path).replace("\\", "/").replace(":", "\\:")
    subprocess.run([
        FFMPEG, "-y", "-v", "error",
        "-i", str(raw_mp4),
        "-vf", f"ass='{ass_escaped}'",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19",
        "-maxrate", "12M", "-bufsize", "24M", "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart",
        str(out_mp4),
    ], check=True)
    raw_mp4.unlink(missing_ok=True)
    ass_path.unlink(missing_ok=True)

    # 生成 9 宫格 Visual QA 抽检图（从最终带字幕成片抽帧）
    cap = cv2.VideoCapture(str(out_mp4))
    thumbs = []
    for f_frac in qa_fracs:
        idx = int(round(f_frac * (total_frames - 1)))
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, fr = cap.read()
        if ok:
            th = cv2.resize(fr, (360, 640), interpolation=cv2.INTER_AREA)
            ts = idx / float(FPS)
            cv2.putText(th, f"{int(ts//60):02d}:{ts%60:05.2f}", (12, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (0, 229, 168), 2)
            thumbs.append(th)
    cap.release()
    if len(thumbs) == 9:
        grid = np.vstack([np.hstack(thumbs[0:3]), np.hstack(thumbs[3:6]), np.hstack(thumbs[6:9])])
        cv2.imwrite(str(qa_png), grid)

    sz_mb = out_mp4.stat().st_size / (1024 * 1024)
    print(f"[DONE] {out_mp4} ({sz_mb:.2f} MB) | QA: {qa_png} | Elapsed: {time.time() - t_start:.1f}s", flush=True)


if __name__ == "__main__":
    main()
