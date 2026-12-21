"""Generate Season 2 publish pack:
  1. Complete V5 Visual QA reports for S02 EP01, EP03, EP05, EP08 (so EP01-EP08 are 100% QA PASS).
  2. Render 8 standardized 3:4 vertical covers (1080x1440 PNG) using real episode frames +
     the unified skeleton (top eyebrow + white big hook + red stat badge, theme palette).
  3. Export `S02_第二季_EP01至EP08_统一三行文案与发片清单.md` into
     `anomaly-coordinates/output/01_发布成品_PublishReady/S02_第二季/00_封面与三行文案/`.
  4. Sync `anomaly-coordinates/queue/ready_*.json` for S01 EP09-12 and S02 EP01-12.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageEnhance, ImageFont

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
ROOT = REPO_ROOT / "anomaly-coordinates"
OUT = ROOT / "output"
REL_S02 = OUT / "02_历代正式版留存_Releases" / "S02"
PUB_S02 = OUT / "01_发布成品_PublishReady" / "S02_第二季"
COVER_DIR = PUB_S02 / "00_封面与三行文案"

sys.path.insert(0, str(REPO_ROOT / "publisher"))
sys.path.insert(0, str(ROOT / "scripts"))

from copy_cover_templates import COVER_PALETTES, build_three_line_copy
import run_visual_qa_v5 as qa_mod

FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

S02_PACK = [
    {
        "ep_id": "s02_ep01_kola_borehole",
        "ep_no": 1,
        "domino": "01",
        "cn_name": "科拉超深钻孔",
        "mp4_16x9": "S02_EP01_科拉超深钻孔_16x9.mp4",
        "mp4_9x16": "S02_EP01_科拉超深钻孔_9x16_safe.mp4",
        "orig_mp4": "s02_ep01_release_103.mp4",
        "theme": "边境/档案/冷战",
        "hook_cover": "挖到12262米为何\n被苏联永久封井？",
        "red_badge": "1970 科拉半岛 · 180°C 岩壁塑性合拢",
        "hook_q": "苏联人挖了22年、直插地下12262米，为什么最后突然永久封井？",
        "coord": "69.40°N 30.61°E（俄罗斯·科拉半岛）",
        "closing": "拆解地球最深垂直钻孔在180度高温岩壁下的真实止步原因",
        "vtag": "地质工程",
        "frame_sec": 35,
    },
    {
        "ep_id": "s02_ep02_project_mohole",
        "ep_no": 2,
        "domino": "02",
        "cn_name": "莫霍计划",
        "mp4_16x9": "S02_EP02_莫霍计划_16x9.mp4",
        "mp4_9x16": "S02_EP02_莫霍计划_9x16_safe.mp4",
        "orig_mp4": "s02_ep02_release_104.mp4",
        "theme": "海洋/深潜/跨海",
        "hook_cover": "不抛铁锚在3600米\n深海怎么打穿地壳？",
        "red_badge": "1961 墨西哥外海 · 预算暴涨84倍烂尾",
        "hook_q": "不抛铁锚，美国人怎么在3600米深海把钻杆笔直插进海底、预算却暴涨84倍？",
        "coord": "28.88°N 118.28°W（墨西哥·瓜达卢佩岛外海）",
        "closing": "看被国会断供的莫霍计划如何意外催生现代深海动力定位技术",
        "vtag": "深海工程",
        "frame_sec": 45,
    },
    {
        "ep_id": "s02_ep03_deep_sea_drilling",
        "ep_no": 3,
        "domino": "03",
        "cn_name": "深海钻探计划",
        "mp4_16x9": "S02_EP03_深海钻探计划_16x9.mp4",
        "mp4_9x16": "S02_EP03_深海钻探计划_9x16_safe.mp4",
        "orig_mp4": "s02_ep03_release_203.mp4",
        "theme": "海洋/深潜/跨海",
        "hook_cover": "15年打下1092口\n深海井挖出什么铁证？",
        "red_badge": "1968-1983 DSDP · 96.4km 海底岩芯",
        "hook_q": "一艘无锚钻探船在三大洋连续钻了15年，怎么把大陆漂移假说钉成铁证？",
        "coord": "29.50°N 95.00°W → 全球三大洋",
        "closing": "复盘格罗玛·挑战者号如何用居里点磁带与1092口深海井改写地质史",
        "vtag": "地球科学",
        "frame_sec": 35,
    },
    {
        "ep_id": "s02_ep04_channel_tunnel",
        "ep_no": 4,
        "domino": "04",
        "cn_name": "英法海底隧道",
        "mp4_16x9": "S02_EP04_英法海底隧道_16x9.mp4",
        "mp4_9x16": "S02_EP04_英法海底隧道_9x16_safe.mp4",
        "orig_mp4": "s02_ep04_release_208.mp4",
        "theme": "海洋/深潜/跨海",
        "hook_cover": "海底没GPS双向盲挖\n50公里误差仅30厘米？",
        "red_badge": "1988-1994 英吉利海峡 · 11 bar 土压平衡盾构",
        "hook_q": "漆黑海底没有GPS信号，英法两国对向盲挖50公里，怎么做到会合误差仅30厘米？",
        "coord": "50.90°N 1.60°E（英吉利海峡）",
        "closing": "拆解激光竖井导向、三洞泄压管与土压平衡盾构三大海底黑科技",
        "vtag": "超级工程",
        "frame_sec": 35,
    },
    {
        "ep_id": "s02_ep05_seikan_tunnel",
        "ep_no": 5,
        "domino": "05",
        "cn_name": "青函隧道",
        "mp4_16x9": "S02_EP05_青函隧道_16x9.mp4",
        "mp4_9x16": "S02_EP05_青函隧道_9x16_safe.mp4",
        "orig_mp4": "s02_ep05_release_208.mp4",
        "theme": "海洋/深潜/跨海",
        "hook_cover": "海峡只有23公里，\n隧道为何修到53.85公里？",
        "red_badge": "1964-1988 津轻海峡 · 24倍大气压双液注浆",
        "hook_q": "津轻海峡海底段只有23.3公里，日本青函隧道为什么硬是修到了53.85公里？",
        "coord": "41.34°N 140.87°E（日本·津轻海峡）",
        "closing": "看懂12‰列车爬坡极限与24倍大气压海底断层的双液注浆绝杀",
        "vtag": "超级工程",
        "frame_sec": 35,
    },
    {
        "ep_id": "s02_ep06_tokyo_bay_aqua_line",
        "ep_no": 6,
        "domino": "06",
        "cn_name": "东京湾跨海公路",
        "mp4_16x9": "S02_EP06_东京湾跨海公路_16x9.mp4",
        "mp4_9x16": "S02_EP06_东京湾跨海公路_9x16_safe.mp4",
        "orig_mp4": "s02_ep06_release_208.mp4",
        "theme": "海洋/深潜/跨海",
        "hook_cover": "跨海大桥开到海中央，\n为何一头扎进海底？",
        "red_badge": "1997 东京湾 · 羽田限高 × 万吨巨轮死局",
        "hook_q": "好好一座跨海大桥，为什么开到东京湾正中央突然造座人工岛一头扎进海底？",
        "coord": "35.50°N 139.90°E（日本·东京湾海萤人工岛）",
        "closing": "一图看懂羽田机场限高与万吨巨轮航道上下夹击下的桥隧合一解法",
        "vtag": "超级工程",
        "frame_sec": 35,
    },
    {
        "ep_id": "s02_ep07_three_gorges_dam",
        "ep_no": 7,
        "domino": "07",
        "cn_name": "三峡大坝",
        "mp4_16x9": "S02_EP07_三峡大坝_16x9.mp4",
        "mp4_9x16": "S02_EP07_三峡大坝_9x16_safe.mp4",
        "orig_mp4": "s02_ep07_release_205.mp4",
        "theme": "海洋/深潜/跨海",
        "hook_cover": "汛期长江水量暴涨，\n三峡发电为何反而受限？",
        "red_badge": "22.5 GW 装机 · 145m 防洪 vs 175m 发电",
        "hook_q": "汛期长江水量明明最大，三峡大坝的发电水头为什么反而被压低了？",
        "coord": "30.82°N 111.00°E（中国·湖北宜昌三斗坪）",
        "closing": "拆解三峡重力坝受力、五级船闸爬楼梯与汛枯水位的动态博弈",
        "vtag": "超级工程",
        "frame_sec": 35,
    },
    {
        "ep_id": "s02_ep08_itapu_dam",
        "ep_no": 8,
        "domino": "08",
        "cn_name": "伊泰普大坝",
        "mp4_16x9": "S02_EP08_伊泰普大坝_16x9.mp4",
        "mp4_9x16": "S02_EP08_伊泰普大坝_9x16_safe.mp4",
        "orig_mp4": "s02_ep08_release_208.mp4",
        "theme": "海洋/深潜/跨海",
        "hook_cover": "两国共用一座大坝，\n50Hz和60Hz怎么并网？",
        "red_badge": "14 GW 跨国巨坝 · ±600kV 800km 高压直流",
        "hook_q": "巴西用60Hz、巴拉圭用50Hz，两国合建同一座超级水电站怎么把电并到一起？",
        "coord": "25.41°S 54.59°W（巴西/巴拉圭·巴拉那河）",
        "closing": "看伊泰普大坝如何用20台对半劈开的机组与800公里高压直流抹平频率鸿沟",
        "vtag": "超级工程",
        "frame_sec": 35,
    },
]


def load_font(size: int) -> ImageFont.FreeTypeFont:
    for p in (
        "C:/Windows/Fonts/msyhbd.ttc",
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
    ):
        if Path(p).is_file():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def render_cover_3x4(ep: dict, out_png: Path) -> None:
    """Render standardized 1080x1440 (3:4) cover using real 16:9 frame + unified skeleton."""
    W, H = 1080, 1440
    pal = COVER_PALETTES[ep["theme"]]
    bg_rgb = hex_to_rgb(pal["bg_hex"])
    acc_rgb = hex_to_rgb(pal["accent_hex"])
    red_rgb = hex_to_rgb(pal["badge_red"])
    txt_rgb = hex_to_rgb(pal["text_hex"])

    canvas = Image.new("RGB", (W, H), bg_rgb)

    # Extract real crisp frame from the 16:9 landscape MP4
    mp4_16x9 = PUB_S02 / "16x9_横屏全屏_抖音B站视频号" / ep["mp4_16x9"]
    tmp_jpg = COVER_DIR / f"_tmp_{ep['ep_id']}.jpg"
    subprocess.run(
        [FFMPEG, "-y", "-v", "error", "-ss", str(ep["frame_sec"]), "-i", str(mp4_16x9), "-vframes", "1", str(tmp_jpg)],
        check=True,
    )
    frame = Image.open(tmp_jpg).convert("RGB")
    tmp_jpg.unlink(missing_ok=True)

    # Place crisp darkened center-cropped frame as lower/middle background
    fw, fh = frame.size
    scale = max(W / fw, (H * 0.62) / fh)
    nw, nh = int(fw * scale), int(fh * scale)
    bg_img = frame.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = (nw - W) // 2
    y0 = max(0, (nh - int(H * 0.62)) // 2)
    bg_crop = bg_img.crop((x0, y0, x0 + W, y0 + int(H * 0.62)))
    bg_crop = ImageEnhance.Brightness(bg_crop).enhance(0.58)
    canvas.paste(bg_crop, (0, int(H * 0.38)))

    # Smooth vertical gradient overlay for high contrast typography
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    for y in range(H):
        if y < 560:
            a = 235
        elif y < 860:
            a = int(235 - (y - 560) * 145 / 300)
        elif y < 1180:
            a = 90
        else:
            a = int(90 + (y - 1180) * 145 / (H - 1180))
        od.line([(0, y), (W, y)], fill=(bg_rgb[0], bg_rgb[1], bg_rgb[2], max(0, min(255, a))))
    canvas = Image.alpha_composite(canvas.convert("RGBA"), ov).convert("RGB")

    d = ImageDraw.Draw(canvas)
    # Border frame
    d.rectangle([28, 28, W - 28, H - 28], outline=acc_rgb, width=4)

    # Top eyebrow: 经纬卷宗 · 时空多米诺 XX
    f_eyebrow = load_font(42)
    eyebrow = f"经纬卷宗 · 时空多米诺 {ep['domino']}"
    d.text((76, 86), eyebrow, font=f_eyebrow, fill=acc_rgb)
    d.rectangle([76, 150, 420, 156], fill=acc_rgb)

    # Main white big hook (2 lines)
    f_hook = load_font(92)
    d.multiline_text(
        (76, 200),
        ep["hook_cover"],
        font=f_hook,
        fill=txt_rgb,
        spacing=26,
        stroke_width=4,
        stroke_fill=(5, 8, 15),
    )

    # Red stat badge bar near bottom
    badge_y0, badge_y1 = 1170, 1272
    d.rounded_rectangle([68, badge_y0, W - 68, badge_y1], radius=14, fill=red_rgb)
    f_badge = load_font(42)
    bbox = d.textbbox((0, 0), ep["red_badge"], font=f_badge)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((W - tw) // 2, badge_y0 + (badge_y1 - badge_y0 - th) // 2 - 4), ep["red_badge"], font=f_badge, fill=(255, 255, 255))

    # Footer coordinate tag (avoid emoji tofu box in msyhbd.ttc)
    f_coord = load_font(32)
    d.text((76, 1316), f"坐标 // {ep['coord']}", font=f_coord, fill=(226, 232, 240))

    canvas.save(out_png, quality=95)
    print(f"[COVER 3:4] {out_png.name} ({W}x{H})", flush=True)


def main() -> None:
    COVER_DIR.mkdir(parents=True, exist_ok=True)

    # 1) Complete V5 Visual QA for remaining S02 EP01, EP03, EP05, EP08
    qa_mod.OUT_DIR = REL_S02
    for ep_id, mp4_name in [
        ("s02_ep01_kola_borehole", "s02_ep01_release_103.mp4"),
        ("s02_ep03_deep_sea_drilling", "s02_ep03_release_203.mp4"),
        ("s02_ep05_seikan_tunnel", "s02_ep05_release_208.mp4"),
        ("s02_ep08_itapu_dam", "s02_ep08_release_208.mp4"),
    ]:
        qa_mod.audit_episode(ep_id, mp4_name)

    # 2) Generate 3:4 covers + 3-line unified copy Markdown doc
    md_lines = [
        "# 《经纬卷宗》第二季（EP01–EP08）发布包 · 3:4 封面与三行统一文案",
        "",
        "> 画幅发片规范（方案 A 双轨）：",
        "> - **抖音 / B站 / 视频号主力**：上传 `16x9_横屏全屏_抖音B站视频号/` 下的 `_16x9.mp4`（原生 `1920×1080`，抖音自动弹出**「全屏观看」**，左右零遮挡）；",
        "> - **小红书 / 竖屏信息流**：上传 `9x16_竖屏安全区_防左右裁切/` 下的 `_9x16_safe.mp4`（左右各内收 56px）；",
        "> - **封面**：使用本目录下对应的 `S02_EPXX_*_cover_3x4.png`（`1080×1440` 竖版 3:4 统一骨架）。",
        "",
        "---",
        "",
    ]

    for ep in S02_PACK:
        cover_name = f"S02_EP{ep['ep_no']:02d}_{ep['cn_name']}_cover_3x4.png"
        render_cover_3x4(ep, COVER_DIR / cover_name)
        copy_3line = build_three_line_copy(
            domino_no=ep["domino"],
            hook_question=ep["hook_q"],
            coord_text=ep["coord"],
            season_no=2,
            ep_no=ep["ep_no"],
            closing_sentence=ep["closing"],
            vertical_tag=ep["vtag"],
        )
        md_lines += [
            f"## S02 EP{ep['ep_no']:02d} · {ep['cn_name']}",
            f"- **横屏全屏成片**：`../16x9_横屏全屏_抖音B站视频号/{ep['mp4_16x9']}`",
            f"- **竖屏安全区成片**：`../9x16_竖屏安全区_防左右裁切/{ep['mp4_9x16']}`",
            f"- **3:4 竖版封面**：`./{cover_name}`",
            "- **统一三行文案（直接复制发布）**：",
            "```text",
            copy_3line,
            "```",
            "",
        ]

    md_lines += [
        "---",
        "",
        "## 待制作剧集（EP09–EP12）当前状态",
        "- `s02_ep09_aswan_high_dam`：已有 `script_180s.md` 初稿；",
        "- `s02_ep10_piper_alpha`：已升级带成本账单/公关反差/互动提问/105s精简方案的 `script_180s.md`；",
        "- `s02_ep11_deepwater_horizon`：已升级带成本账单/公关反差/互动提问/108s精简方案的 `script_180s.md`；",
        "- `s02_ep12_brent_spar`：已有 `script_180s.md` 初稿。",
    ]

    doc_path = COVER_DIR / "S02_第二季_EP01至EP08_统一三行文案与发片清单.md"
    doc_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(f"[DOC] Wrote {doc_path}", flush=True)

    # 3) Sync queue/ready_*.json for S01 EP09-12 & S02 EP01-12
    queue_dir = ROOT / "queue"
    eps_dir = ROOT / "data" / "episodes"
    pub_all = list((OUT / "01_发布成品_PublishReady").rglob("*.mp4"))
    for qf in sorted(queue_dir.glob("ready_*.json")):
        if not any(qf.name.startswith(p) for p in ("ready_ep09", "ready_ep10", "ready_ep11", "ready_ep12", "ready_s02_")):
            continue
        data = json.loads(qf.read_text(encoding="utf-8"))
        ep_code = data["ep_code"]
        ep_dir = eps_dir / ep_code
        htmls = list(ep_dir.glob("*.html")) if ep_dir.exists() else []
        qa_json = ep_dir / "visual_qa_report.json"
        qa_pass = False
        if qa_json.exists():
            qa_pass = str(json.loads(qa_json.read_text(encoding="utf-8")).get("overall_status", "")).upper() == "PASS"

        # Match publish-ready MP4s
        if ep_code.startswith("s02_"):
            tag = ep_code[:8].upper()  # S02_EP01
        else:
            tag = "S01_" + ep_code[:4].upper()  # S01_EP09
        matched = sorted([p.name for p in pub_all if p.name.startswith(tag)])
        if matched and qa_pass:
            status = "已成片（已过 QA · 双轨发布就绪）"
        elif matched:
            status = "已成片（双轨发布就绪）"
        elif htmls:
            status = "已建 HTML"
        else:
            status = "仅初稿"
        data["status"] = status
        data["html_count"] = len(htmls)
        data["qa_report_exists"] = qa_json.exists()
        data["publish_ready_mp4s"] = matched
        qf.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"[QUEUE] {qf.name:40s} -> {status}", flush=True)


if __name__ == "__main__":
    main()
