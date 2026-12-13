#!/usr/bin/env python3
"""
《经纬卷宗》EP05 肉馅行动（Operation Mincemeat）专版渲染组装脚本
================================================================
输出：1080x1920 / 60fps / ~95s / Obsidian & Amber 暗黑电影级成片。
      ep05_mincemeat_v<N>.mp4（版本号自动递增，永不覆盖旧版）。

七镜结构与页面契约（全部页面确定性逐帧驱动，不依赖真实时间）：
  · S01_HOOK_BODY            sim_ep05_hook.html      -> setSimTime（10.5s：0~4.5s 实拍
                             00_ocean_briefcase.mp4 暗夜海浪 + 绝密博弈钢印，4.5s 硬切
                             01_soaked_envelope.mp4 + CORPSE AGE 红章）
  · S02_HUELVA_DROP          renderer/map_3d_cinema.html + mediterranean_deadlock_plan.json
                             （北非跳板 → 西西里：显而易见的下一步）
  · S03_FORGED_IDENTITY      sim_huelva_current.html -> setSimTime（14.0s：潜艇在韦尔瓦
                             外海 1.6km 推入向岸洋流 → 漂移触滩）
  · S04_EYELASH_TRAP         sim_eyelash_envelope.html -> setSimTime（16.0s，实拍底片：
                             0~8s 01_soaked_envelope.mp4（法官送检的信封），8~16s
                             02_eyelash_macro.mp4（折痕里的防拆睫毛 + 0.50mm 游标），
                             逐帧 seek 到 <video>.currentTime，无手绘睫毛）
  · S05_FISHERMAN_HANDOFF    renderer/map_3d_cinema.html + mediterranean_armor_shift_plan.json
                             （西西里两个装甲师 → 900km 外的希腊）
  · S06_REINFORCEMENT_SHIFT  renderer/map_3d_cinema.html + mediterranean_landing_plan.json
                             （1943.07.10 登陆日：西西里零增援）
  · S07_SERIES_OUTRO         sim_ep05_globe.html?seg=2 -> setSimTime（13.3s，只走
                             "下一份卷宗 · 待启封"那一段，锁定 68.6°S 52.4°W）

为什么新增 kind="sim"（而不是复用 ep04 的 lab）：
  ep04 的 lab 页实现的是 window.__film = {ready, len, loaded(), seek(t)} 那套胶片时钟；
  ep05 这四张 canvas 页统一实现的是 window.__SIM_READY__ / __SIM_LEN__ / setSimTime(t)
  （首次调用 setSimTime 后页面自己停掉 rAF 自动播放）。不去改页面、也不去给页面加
  胶片时钟的假接口，而是在本脚本里加一条 "sim" 通道：
    prepare_page: 等 __SIM_READY__（缺省则等 setSimTime 存在），读 __SIM_LEN__
    step_frame  : 把本场 local_t 按比例映射到页面自己的 [0, page_len] 时间轴
  这样页面时长（12.6 / 12.8 / 14.0 / 18.8）与旁白重排后的场次时长（可能被 audio
  时间轴拉伸 5%~15%）解耦：场次变长 = 页面动画变慢，但一定在收声前播完最后一帧，
  绝不会出现"页面早播完、画面定格 3 秒"。

音频契约：
  · 每场旁白优先取 03_episodes/ep05_operation_mincemeat/audio/ 下手动录音；
    缺失时用 edge-tts 合成到 audio/tts_v2/ 并缓存（配音指纹 text/voice/rate/pitch 的
    sha1 写在 <mp3>.json 里，文案或音色一变就自动重合成）。
  · 按真实配音时长重新分配 7 场时长：每镜 = 该镜 TTS 真实时长 + 0.12s（0.06 开口 + 0.06 收声），
    总目标 88s（85~90s 带内）。七镜一律照此公式；storyboard 若写 slot_sec，则按目标槽位
    反算该镜 atempo（v4 已删掉 S03 的 slot_sec＝6.0s：那会把 8.66s 旁白压到 ×1.46，语速失真，
    S03 现在和其余六镜共用同一个全局 atempo），绝不裁句。
  · 片尾 S07 不再有 18.8s 下限：话音落后 0.12s 即收尾（"话音落后 0.5 秒内收尾"），
    正射地球的页面动画由 sim 通道线性映射进这一镜，镜头短了动画就加快。
  · 终版 FFmpeg：每路 adelay 到场景起点 + atempo 统一语速 + amix(normalize=0) + BGM 低音量，
    输出 AAC 192k；任何一场缺配音直接 RuntimeError，绝不产出无声成片。
  · 预检：JW_AUDIO_ONLY=1 python scripts/11_assemble_ep05_mincemeat.py（只生成/测量音频）

字幕（ep05 逐镜底边覆盖）：
  · 时间码由 write_subtitles_v2() 用每段 MP3 的 WordBoundary 生成 subtitles_v2.srt：
    显示文本逐字对齐到"真正被念到的时刻"，按标点断句，条首永不早于旁白开口。
  · SRT -> ASS（显式 PlayResX/Y = 1080x1920），FontSize 52（libass 实测字高 ≈43px）、
    默认 MarginV 470 —— 字幕底边 y≈1436（距底 24.5%）。
  · 但 ep05 有四镜的画面在 y≈1300~1750 铺了实体信息块，硬用 470 会压字，所以逐镜覆盖：
      S02_HUELVA_DROP     : MarginV 170（让开 1365~1445 的水文状态条）
      S03_FORGED_IDENTITY : MarginV 170（底边 y≈1750，压到页脚线上方的窄带）+ 单行
                            （口袋物证面板占 y 1330~1690，页脚线 1752，只有这一条带可放）
      S04_EYELASH_TRAP    : MarginV 170 + 单行（实拍底片页底部自带深色压边，字幕压在压边里）
      S05_FISHERMAN_HANDOFF: MarginV 170（同上，实拍微距页底部压边）
      其余三镜            : 470（S07 正射地球的底部条在 1600、页脚 1752，1436 正好在两块之间）
  · 一条字幕最多 2 行（S03/S04 覆写为 1 行）：超过就把该条按行拆成多段顺序播放，
    时间按显示宽度比例切分，首尾严格对接原条目（竖屏 3~4 行会从字幕带顶到画面中心）。

抓帧通道（关键性能 / 正确性约定）：
  · 所有页面统一 DOM 注入 HUD 叠加层 + page.screenshot(type="jpeg") 抓帧。
    CDP 截图抓的是合成器表面，WebGL / canvas 内容正确；实测 ~60-100 ms/帧。
  · 不要回退到 JS 内 canvas.toDataURL：全分辨率 JPEG 编码约 2s/帧。
  · 叠加层 id = jw-cinema-overlay（不能含 "hud"，否则被 dark_cinema_override.css 命中）。

成片命名（永不覆盖）：
  每次运行开始时 allocate_final_video() 扫描 output/ 里已有的 ep05_mincemeat_v*.mp4，
  取最大版本号 +1 并打印完整路径。

用法：
  python scripts/11_assemble_ep05_mincemeat.py                    # 全片渲染（自动递增版本号）
  JW_FRAME_LIMIT=3 python scripts/11_assemble_ep05_mincemeat.py    # 每场只抓 3 帧（探针）
  JW_AUDIO_ONLY=1 python scripts/11_assemble_ep05_mincemeat.py     # 只跑配音 + 时长预检
"""
import asyncio
import difflib
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlencode

from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent          # anomaly-coordinates
PROJ = ROOT.parent                                     # shortvideo
EP_DIR = ROOT / "03_episodes" / "ep05_operation_mincemeat"
DATA_DIR = ROOT / "data" / "episodes" / "ep05_operation_mincemeat"
STORYBOARD_PATH = EP_DIR / "storyboard.json"
# 字幕：v2 由 write_subtitles_v2() 按每段 MP3 的真实起始时间码生成（时间已经是成片时间轴，
# 烧字幕时不再经过分镜旧窗口的 warp）。v1 是当初按 storyboard 旧窗口手写的草稿，保留备查。
SUBTITLE_PATH = DATA_DIR / "subtitles_v6.srt"
SUBTITLE_DRAFT_PATH = DATA_DIR / "subtitles_v1.srt"

# ---------------------------------------------------------------------------
# 旁白 / 配乐
#   优先级：audio/narration.json 指定文件 > audio/<SCENE_ID>.wav|mp3 > audio/tts_v2 缓存
#           > edge-tts 现合成。任何一场都拿不到配音直接抛错 —— 绝不允许静音成片。
# ---------------------------------------------------------------------------
VOICE_DIR = EP_DIR / "audio"
TTS_CACHE_DIR = VOICE_DIR / "tts_v2"
BGM_CANDIDATES = [
    DATA_DIR / "_mincemeat_build" / "ep05_bgm.wav",            # 将来做了专属配乐放这里
    ROOT / "assets" / "audio" / "bgm_dark_drone.wav",          # 通用暗黑底噪（2:00）
    ROOT / "data" / "episodes" / "ep04_project_azorian" / "_azorian_build"
         / "ep04_pure_bgm_leveled.wav",                        # 同系列已做统一电平的配乐
]
DEFAULT_VOICE = "zh-CN-YunjianNeural"
DEFAULT_RATE = "+22%"
DEFAULT_PITCH = "-4Hz"
VOICE_LEAD = 0.04          # 每镜开口前的极短呼吸
VOICE_TAIL = 0.06          # 每镜收声后的极短余韵（末尾留白 <= 0.10s）
# v6 铁律：每镜独立封装含音频子片段，末尾总留白 = 0.10s，再用 ffmpeg concat 拼接，彻底杜绝跨镜抢跑。
SCENE_TAIL_PAD = round(VOICE_LEAD + VOICE_TAIL, 3)
TARGET_DURATION_FALLBACK = 108.0
MIN_SCENE_SEC = 2.2        # 仅兜底：旁白短于 2.2s 时镜头不至于一闪而过
MAX_SCENE_TEMPO = 1.60     # atempo 上限（人耳可懂的上限，超过就让成片变长，绝不裁句）
OUTRO_SCENE_ID = "S07_SERIES_OUTRO"
OUTRO_BRAND_EXTRA = 1.60   # S07 旁白与白字幕完全消失后：0.38s 暗金品牌标题淡入 + 1.22s 停留收尾
OUTRO_XFADE_SEC = 0.25     # S06 -> S07 0.25s 平滑叠化过渡（消除 01:32 切入地球时的明暗跳变）
BG_FADE_SEC = 0.2          # 接缝暗场总时长（0.1 出黑 + 0.1 入黑）
# v6：S06 -> S07 为地中海同视角连续拉升至卫星地球轨道，取消此处暗场黑屏以保持无缝连续拉升
DIP_SCENE_IDS = ("S03_FORGED_IDENTITY",)
# JW_FORCE_IDS=S02,S04,S05 只强制重抓指定镜头，其余镜头命中年限一致的旧片段就直接复用
FORCE_IDS = {s.strip() for s in os.environ.get("JW_FORCE_IDS", "").replace(" ", ",").split(",")
             if s.strip()}

BUILD_SUFFIX = os.environ.get("JW_BUILD_SUFFIX", "")
BUILD_DIR = ROOT / "output" / f"ep05_mincemeat_build{BUILD_SUFFIX}"
OUTPUT_DIR = ROOT / "output"
FINAL_VIDEO_PREFIX = "ep05_mincemeat_v"
FINAL_VIDEO = None            # 运行时由 allocate_final_video() 锁定本次的成片路径
_FINAL_VERSION_RE = re.compile(rf"^{re.escape(FINAL_VIDEO_PREFIX)}(\d+)")
PROBE_DIR = PROJ / "_qa_ep05" / "probe"
RENDER_LOG = PROJ / f"_render_log_ep05{BUILD_SUFFIX}.txt"

FRAME_LIMIT = int(os.environ.get("JW_FRAME_LIMIT", "0"))   # 0 = 全片
# JW_ONLY=S01,S05 只渲染指定场景（探针/单镜检查用，绝不产出成片）
ONLY = {s.strip() for s in os.environ.get("JW_ONLY", "").replace(" ", ",").split(",") if s.strip()}
FORCE = os.environ.get("JW_FORCE", "") == "1"
SKIP_FINAL = os.environ.get("JW_SKIP_FINAL", "") == "1"
# JW_AUDIO_ONLY=1 只生成/测量旁白并写出 audio_plan.json，不启动浏览器、不渲染视频
AUDIO_ONLY = os.environ.get("JW_AUDIO_ONLY", "") == "1"

# ANGLE/D3D11 = 本机 Intel Iris Xe 上最快的 WebGL 通道；allow-file-access 让 ?plan= 的
# file:// fetch 可用（否则 map_3d_cinema 会静默回退到内置演示数据 = 佩尼厄湖，内容就错了）
CHROME_ARGS = [
    "--use-gl=angle",
    "--use-angle=d3d11",
    "--enable-webgl",
    "--ignore-gpu-blocklist",
    "--allow-file-access-from-files",
    "--autoplay-policy=no-user-gesture-required",
    "--hide-scrollbars",
    "--disable-features=CalculateNativeWinOcclusion",
]
# 注意：不要加 --disable-gpu-vsync / --disable-frame-rate-limit。
# headless-shell 下这两个开关会让 requestAnimationFrame 停摆，页面里的 waitRendered 永远不返回。

# ---------------------------------------------------------------------------
# 每场镜头的确定性时钟（不写进 storyboard.json，保持分镜文件干净）
#   ("sim", page_len) = 把本场时长线性映射到页面自己的 [0, page_len] 时间轴
#   ("cinema", 总长)   = 按 plan 里的 shots duration_sec 累加推进（本场时长再线性铺满它）
# 注：cinema 镜（S02/S06）不做"截断"，而是把整张 plan 铺进本场 —— 场次短了镜头就
#     略微加速、长了就略微减速，最后一镜一定在本场收尾处结束，不会定格在中间帧。
# ---------------------------------------------------------------------------
SCENE_SETUP = {
    # S01：实拍开篇 —— 暗夜海浪里的绝密公文包（0~4.5s 满屏）→ 硬切海捞信封 + CORPSE AGE 红章
    #      （4.5~10.5s）。全屏实拍，页面底部已铺深色压边，字幕 MarginV 200（底边 y≈1720）
    "S01_HOOK_BODY": {
        "kind": "sim", "clock": ("sim", 10.5),
        "query": {"render": "1"}, "hide_hud": True,
        "sub_margin_v": 200,
    },
    # S02：3D 地中海战区 —— 北非集结 → 唯一的跳板西西里（deadlock plan，单镜）。
    #      画面下半是浅色北非沙漠，纯白字压不住，本镜用半透明底框字幕（sub_box）
    "S02_HUELVA_DROP": {
        "kind": "cinema",
        "query": {
            "plan": (DATA_DIR / "mediterranean_deadlock_plan.json"), "aspect": "9:16",
            "render": "1", "tone": "bright",
        },
        "hide_hud": True,
        "sub_box": True,
    },
    # S03：2D 洋流页（v6 重构：取消正中央大黑框，顶部海域悬浮档案牌 0.2s~4.4s + 全速洋流 + 末 2.5s 推近落点）
    "S03_FORGED_IDENTITY": {
        "kind": "sim", "clock": ("sim", 9.5),
        "query": {"render": "1"}, "hide_hud": True,
        "sub_margin_v": 170,
    },
    # S04：Google Flow 实拍微距底片（archival_v2/01_soaked_envelope.mp4 + 02_eyelash_macro.mp4）。
    #      页面 16.0s：0~8s 海捞信封推近（火漆/水痕），8~16s 百微切进封舌夹层睫毛 + 标尺。
    #      实拍画面下沿是深色压边，字幕 MarginV 170（底边 y≈1750）落在压边里，单行
    "S04_EYELASH_TRAP": {
        "kind": "sim", "clock": ("sim", 16.0),
        "query": {"render": "1"}, "hide_hud": True,
        "sub_margin_v": 170, "sub_max_lines": 1,
    },
    # S05：3D 地中海海图 —— 西西里两个精锐装甲师连夜调往 900 公里外的希腊（armor_shift plan）。
    #      画面下沿是北非浅沙漠，纯白字压不住，本镜同样用半透明底框字幕（sub_box）
    "S05_FISHERMAN_HANDOFF": {
        "kind": "cinema",
        "query": {
            "plan": (DATA_DIR / "mediterranean_armor_shift_plan.json"), "aspect": "9:16",
            "render": "1", "tone": "bright",
        },
        "hide_hud": True,
        "sub_box": True,
    },
    # S06：3D 地中海海图 —— 1943.07.10 登陆日：西西里零增援，伤亡远低于预期（landing plan）。
    #      画面下半是北非的浅沙漠，纯白字压不住，本镜改用半透明底框字幕（sub_box）
    "S06_REINFORCEMENT_SHIFT": {
        "kind": "cinema",
        "query": {
            "plan": (DATA_DIR / "mediterranean_landing_plan.json"), "aspect": "9:16",
            "render": "1", "tone": "bright",
        },
        "hide_hud": True,
        "sub_box": True,
    },
    # S07：正射地球收尾 —— 从地中海旋转追踪至南半球威德尔海（68.6°S, 52.4°W），
    #      旁白与白色主字幕彻底结束后，画面中央淡入暗金色品牌标题（1.2s+停留 + 低音重击收尾）
    "S07_SERIES_OUTRO": {
        "kind": "sim", "clock": ("sim", 14.0),
        "query": {"render": "1"}, "hide_hud": True,
    },
}

# 分镜顺序硬约束：七镜必须齐全且按此顺序（缺镜 / 乱序一律中止，不产出残缺成片）
CANONICAL_SCENE_ORDER = [
    "S01_HOOK_BODY",
    "S02_HUELVA_DROP",
    "S03_FORGED_IDENTITY",
    "S04_EYELASH_TRAP",
    "S05_FISHERMAN_HANDOFF",
    "S06_REINFORCEMENT_SHIFT",
    "S07_SERIES_OUTRO",
]


def ffmpeg_exe() -> str:
    """优先用随仓库分发的静态 ffmpeg（tools/ffmpeg/ffmpeg.exe），否则回落到 PATH。"""
    local = PROJ / "tools" / "ffmpeg" / "ffmpeg.exe"
    if Path(local).exists():
        return str(local)
    found = shutil.which("ffmpeg")
    return found or "ffmpeg"


FFMPEG = ffmpeg_exe()


def log(msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        # cmd.exe 的 GBK 控制台：不可编码字符降级为 '?'
        print(line.encode("gbk", "replace").decode("gbk"), flush=True)
    try:
        with RENDER_LOG.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except OSError:
        pass


def probe_duration_sec(path: Path) -> float:
    """用 ffmpeg -i 读媒体时长（不依赖 ffprobe，静态包只有 ffmpeg.exe）。"""
    try:
        res = subprocess.run(
            [FFMPEG, "-hide_banner", "-i", str(path)],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        )
    except Exception:
        return 0.0
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", res.stderr or "")
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def allocate_final_video() -> Path:
    """扫描 output/ 已有成片，取最大版本号 +1 作为本次输出路径；若指定 JW_FINAL_NAME 则直接输出该文件名。"""
    global FINAL_VIDEO
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    custom = os.environ.get("JW_FINAL_NAME", "").strip()
    if custom:
        FINAL_VIDEO = OUTPUT_DIR / custom
        log(f"[OUT] 指定输出文件名 -> {FINAL_VIDEO}")
        return FINAL_VIDEO
    used = []
    for p in OUTPUT_DIR.glob(f"{FINAL_VIDEO_PREFIX}*.mp4"):
        m = _FINAL_VERSION_RE.match(p.stem)
        if m:
            used.append(int(m.group(1)))
    ver = (max(used) + 1) if used else 1
    while True:
        cand = OUTPUT_DIR / f"{FINAL_VIDEO_PREFIX}{ver}{BUILD_SUFFIX}.mp4"
        if not cand.exists():
            break
        ver += 1
    FINAL_VIDEO = cand
    log(f"[OUT] 本次成片版本 v{ver}"
        + (f"（output/ 已有最高 v{max(used)}，旧版本一律不覆盖）" if used else "（首个版本）")
        + f" -> {FINAL_VIDEO}")
    return FINAL_VIDEO


# ---------------------------------------------------------------------------
# 黑屏兜底：抽帧算平均亮度
#   时长/音轨/流映射全对但画面是黑的，任何时间轴断言都拦不住，只能靠亮度采样。
# ---------------------------------------------------------------------------
def frame_luma(path: Path, t: float, w: int = 96, h: int = 170) -> float:
    """返回 path 在 t 秒处一帧的平均亮度（0~255）；读取失败返回 -1。"""
    try:
        res = subprocess.run(
            [FFMPEG, "-v", "error", "-nostdin", "-ss", f"{max(0.0, float(t)):.3f}",
             "-i", str(path), "-frames:v", "1", "-vf", f"scale={w}:{h}",
             "-pix_fmt", "gray", "-f", "rawvideo", "-"],
            capture_output=True, timeout=120,
        )
    except Exception:
        return -1.0
    data = res.stdout or b""
    if len(data) < w * h:
        return -1.0
    return sum(data[: w * h]) / float(w * h)


def luma_profile(path: Path, samples: int = 9) -> list:
    """整段均匀取 samples 帧，返回各帧平均亮度（每段取窗口中心，避开首尾黑场）。"""
    total = probe_duration_sec(path)
    if total <= 0:
        return []
    return [frame_luma(path, total * (i + 0.5) / float(samples)) for i in range(int(samples))]


def assert_frames_visible(path: Path, samples: int = 9, min_luma: float = 4.0,
                          min_visible: float = 0.7, label: str = "") -> list:
    """断言视频里真的画出了画面（不是整段黑屏）。

    判定：均匀抽 samples 帧，平均亮度 >= min_luma 的帧占比必须 >= min_visible。
    纯黑帧在 1080x1920 的 H.264 上平均亮度约 0~2，暗黑电影镜头通常 >20，
    所以 4.0 是很保守的"有画面"门槛；允许暗场过渡、黑场转场占少数。
    """
    prof = luma_profile(path, samples)
    if not prof:
        raise RuntimeError(f"{label or path.name} 无法抽样亮度（文件不可读/时长为 0）")
    ok = [v for v in prof if v >= min_luma]
    ratio = len(ok) / float(len(prof))
    log(f"[CHECK] {label or path.name} 亮度采样 " + " ".join(f"{v:.1f}" for v in prof)
        + f" · 可见 {len(ok)}/{len(prof)} 帧（阈值 {min_luma:.1f}）")
    if ratio < min_visible:
        raise RuntimeError(
            f"{label or path.name} 判定为黑屏：只有 {len(ok)}/{len(prof)} 帧平均亮度 "
            f">= {min_luma:.1f}（要求 {min_visible:.0%}）—— 拒绝输出没有画面的成片"
        )
    return prof


# ---------------------------------------------------------------------------
# 分镜 / 旁白
# ---------------------------------------------------------------------------
AUDIO_PLAN_PATH = DATA_DIR / "audio_plan.json"


def load_storyboard() -> dict:
    if not STORYBOARD_PATH.exists():
        raise FileNotFoundError(f"找不到分镜：{STORYBOARD_PATH}")
    sb = json.loads(STORYBOARD_PATH.read_text(encoding="utf-8"))
    scenes = sb.get("scenes") or []
    ids = [s.get("id") for s in scenes]
    if ids != CANONICAL_SCENE_ORDER:
        raise RuntimeError(
            f"分镜场景列表不符合本集硬约束：期望 {CANONICAL_SCENE_ORDER}，实际 {ids}"
        )
    for sc in scenes:
        if not sc.get("text"):
            raise RuntimeError(f"{sc['id']} 缺少旁白文本 text，无法配音")
        src = sc.get("source") or ""
        if not (ROOT / src).exists():
            raise FileNotFoundError(f"{sc['id']} 的页面不存在：{ROOT / src}")
    log(f"[SB] {len(scenes)} 镜 · 目标 {sb.get('target_duration_sec')}s · "
        f"{sb.get('resolution')} @ {sb.get('fps')}fps · 「{sb.get('title')}」")
    return sb


def _voice_manifest() -> dict:
    """audio/narration.json 可把某一镜指向任意手动录音（相对 audio/ 或绝对路径）。"""
    p = VOICE_DIR / "narration.json"
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def resolve_manual_voice(scene_id: str, manifest: dict):
    """手动录音优先级最高：narration.json 映射 > audio/<SCENE_ID>.wav|mp3|m4a。"""
    cands = []
    mapped = manifest.get(scene_id) or manifest.get("default")
    if mapped:
        p = Path(mapped)
        cands.append(p if p.is_absolute() else VOICE_DIR / p)
    for ext in (".wav", ".mp3", ".m4a"):
        cands.append(VOICE_DIR / f"{scene_id}{ext}")
    for p in cands:
        if p.exists() and p.stat().st_size > 2048:
            return p
    return None


def _tts_key(sc: dict) -> str:
    payload = json.dumps(
        {k: sc.get(k) for k in ("id", "text", "tts_text", "voice", "rate", "pitch")},
        ensure_ascii=False, sort_keys=True,
    )
    return hashlib.sha1(payload.encode("utf-8")).hexdigest()[:16]


async def _tts_one(sc: dict) -> tuple:
    """合成/复用一镜旁白，返回 (mp3 路径, 时长秒)。

    缓存指纹 = id+text+tts_text+voice+rate+pitch 的 sha1，写在 <id>.mp3.json 里：
    改文案 / 换音色 / 调语速都会自动重合成，不会拿旧音频配新文案。

    同时把 edge-tts 的 WordBoundary 时间戳一起落盘（boundaries）：字幕要按"每个字
    真正被念出来的时刻"排版，而不是按字数估算（估算会在长句里越拖越偏、提前抢跑）。
    """
    import edge_tts

    voice = sc.get("voice") or DEFAULT_VOICE
    rate = sc.get("rate") or DEFAULT_RATE
    pitch = sc.get("pitch") or DEFAULT_PITCH
    spoken_text = sc.get("tts_text") or sc["text"]
    TTS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    mp3 = TTS_CACHE_DIR / f"{sc['id']}.mp3"
    meta = mp3.with_suffix(".mp3.json")
    key = _tts_key(sc)

    if mp3.exists() and meta.exists():
        try:
            old = json.loads(meta.read_text(encoding="utf-8"))
        except Exception:
            old = {}
        if (old.get("key") == key and mp3.stat().st_size > 2048
                and "boundaries" in old):
            dur = probe_duration_sec(mp3)
            if dur > 0.3:
                log(f"[VOX] {sc['id']} 复用缓存 {dur:.2f}s（文案/音色未变）· "
                    f"{len(old.get('boundaries') or [])} 个边界时间戳")
                return mp3, dur
            log(f"[VOX] {sc['id']} 缓存时长异常（{dur:.2f}s），重新合成")

    last_err = None
    for attempt in range(1, 4):
        try:
            comm = edge_tts.Communicate(spoken_text, voice=voice, rate=rate, pitch=pitch)
            audio = bytearray()
            boundaries = []
            async for chunk in comm.stream():
                ctype = chunk.get("type")
                if ctype == "audio":
                    audio.extend(chunk.get("data") or b"")
                elif ctype in ("WordBoundary", "SentenceBoundary"):
                    boundaries.append({
                        "type": ctype,
                        "text": chunk.get("text") or "",
                        "offset": chunk.get("offset"),
                        "duration": chunk.get("duration"),
                    })
            mp3.write_bytes(bytes(audio))
            dur = probe_duration_sec(mp3)
            if dur <= 0.3 or mp3.stat().st_size <= 2048:
                raise RuntimeError(f"合成结果异常（{dur:.2f}s / {mp3.stat().st_size}B）")
            if not boundaries:
                raise RuntimeError("edge-tts 未返回任何边界时间戳（字幕无法逐句对齐）")
            meta.write_text(json.dumps({
                "key": key, "id": sc["id"], "voice": voice, "rate": rate, "pitch": pitch,
                "text": sc["text"], "tts_text": spoken_text,
                "duration_sec": round(dur, 3), "boundaries": boundaries,
                "created": time.strftime("%Y-%m-%d %H:%M:%S"),
            }, ensure_ascii=False, indent=2), encoding="utf-8")
            log(f"[VOX] {sc['id']} 合成完成 {dur:.2f}s · {voice} rate={rate} pitch={pitch} · "
                f"{len(boundaries)} 个边界时间戳"
                + (f"（第 {attempt} 次尝试）" if attempt > 1 else ""))
            return mp3, dur
        except Exception as exc:            # 网络抖动 / 服务限流
            last_err = exc
            log(f"[VOX] {sc['id']} 第 {attempt} 次合成失败：{exc}")
            await asyncio.sleep(1.2 * attempt)
    raise RuntimeError(f"{sc['id']} 的 TTS 合成三次均失败：{last_err}")


async def build_audio_timeline(scenes: list, sb: dict) -> list:
    """测得每镜真实旁白时长，按「TTS 真实时长 + 0.12s」重排七镜，返回带绝对时间的行列表。

    v4 时长规则（彻底替代 v3 的「片尾硬下限 + 均摊留白」）：
      1) 基础公式：slot_i = raw_i / tempo_i + 0.12s（0.06s 开口 + 0.06s 收声）。
         没有任何「至少 N 秒」的静场：话音一落，0.12s 后就是下一镜。
      2) storyboard 里写了 slot_sec 的镜头先按目标反算它需要的 atempo（≤ MAX_SCENE_TEMPO），
         把这一镜压进目标槽位；压不进就拉长这一镜并告警，绝不裁句。
         （本集 v4 已清空 slot_sec：S03 的 6.0s 槽位会逼出 ×1.46 语速，改为随旁白走。）
      3) 其余镜头**共用同一个全局 atempo**：由 target_duration_sec 反算，只有总长
         超标时才 >1.0（本集自然语速约 84~89s，通常 1.0，即完全原速）。
      4) 片尾 S07 不再为「等正射地球动画播完」铺满 18.8s：镜头长度同样只由旁白
         决定，页面动画由 sim 通道线性映射进这一镜 —— 话音落后 0.12s 即收尾。
    """
    manifest = _voice_manifest()
    manual = {}
    for sc in scenes:
        p = resolve_manual_voice(sc["id"], manifest)
        if p and not sc.get("force_tts"):
            dur = probe_duration_sec(p)
            if dur <= 0.3:
                raise RuntimeError(f"{sc['id']} 的手动录音不可读或时长异常：{p}（{dur:.2f}s）")
            manual[sc["id"]] = (p, dur)
            log(f"[VOX] {sc['id']} 使用手动录音 {p.name} {dur:.2f}s")
        elif sc.get("force_tts"):
            log(f"[VOX] {sc['id']} 标记 force_tts=true，忽略手动录音，走 TTS")

    tts_scenes = [sc for sc in scenes if sc["id"] not in manual]
    if tts_scenes:
        log(f"[VOX] 开始合成 {len(tts_scenes)} 镜旁白（edge-tts）…")
        results = await asyncio.gather(*[_tts_one(sc) for sc in tts_scenes])
        for sc, (path, dur) in zip(tts_scenes, results):
            manual[sc["id"]] = (path, dur)

    raw = {sid: dur for sid, (_p, dur) in manual.items()}
    target = float(sb.get("target_duration_sec") or TARGET_DURATION_FALLBACK)
    pad = SCENE_TAIL_PAD

    # 1) 指定槽位的镜头（S03）：反算该镜需要的 atempo
    pinned = {}
    for sc in scenes:
        want = sc.get("slot_sec")
        if not want:
            continue
        want = float(want)
        tempo_i = raw[sc["id"]] / max(0.1, want - pad)
        tempo_i = max(0.85, min(MAX_SCENE_TEMPO, tempo_i))
        slot = raw[sc["id"]] / tempo_i + pad
        pinned[sc["id"]] = (slot, tempo_i)
        if slot > want + 0.05:
            log(f"[TIME] {sc['id']} 槽位 {want:.2f}s：语速 ×{tempo_i:.2f} 已达上限，"
                f"该镜仍为 {slot:.2f}s（不裁句）")
        else:
            log(f"[TIME] {sc['id']} 槽位 {want:.2f}s → 语速 ×{tempo_i:.2f}，"
                f"镜头 {slot:.2f}s（旁白 {raw[sc['id']]:.2f}s + {pad:.2f}s）")

    # 2) 其余镜头：一个全局 atempo，让总和落进目标时长（S07 额外预留 OUTRO_BRAND_EXTRA）
    free_ids = [sc["id"] for sc in scenes if sc["id"] not in pinned]
    free_raw = sum(raw[sid] for sid in free_ids)
    outro_extra = OUTRO_BRAND_EXTRA if any(sc["id"] == OUTRO_SCENE_ID for sc in scenes) else 0.0
    fixed = sum(s for s, _t in pinned.values()) + len(free_ids) * pad + outro_extra
    budget = target - fixed
    tempo = 1.0 if (free_raw <= 0.1 or budget <= 0.1) else free_raw / budget
    tempo = max(1.0, min(MAX_SCENE_TEMPO, tempo))
    if free_raw > 0.1 and free_raw / tempo + fixed > target + 0.5:
        log(f"[TIME] 警告：全部旁白按 ×{MAX_SCENE_TEMPO:.2f} 提速后仍超出目标 "
            f"{target:.0f}s，成片会略长（不裁句）")

    rows = []
    cursor = 0.0
    for sc in scenes:
        sid = sc["id"]
        path, dur = manual[sid]
        if sid in pinned:
            slot, tempo_i = pinned[sid]
        else:
            tempo_i = tempo
            slot = dur / tempo_i + pad + (OUTRO_BRAND_EXTRA if sid == OUTRO_SCENE_ID else 0.0)
        if slot < MIN_SCENE_SEC:
            log(f"[TIME] {sid} 旁白只有 {dur:.2f}s，镜头兜底到 {MIN_SCENE_SEC:.1f}s")
            slot = MIN_SCENE_SEC
        narration_end = cursor + VOICE_LEAD + dur / tempo_i
        rows.append({
            "id": sid,
            "file": str(path),
            "text": sc["text"],
            "tts_text": sc.get("tts_text") or sc["text"],
            "voice": sc.get("voice") or DEFAULT_VOICE,
            "raw_dur": round(dur, 3),
            "tempo": round(tempo_i, 4),
            "start": round(cursor, 3),
            "end": round(cursor + slot, 3),
            "dur": round(slot, 3),
            "audio_start": round(cursor + VOICE_LEAD, 3),
            "narration_end": round(narration_end, 3),
        })
        cursor += slot

    log(f"[TIME] 总时长 {cursor:.2f}s（目标 {target:.0f}s，全局语速 ×{tempo:.3f}；"
        f"S01-S06 = 旁白 ÷ 语速 + {pad:.2f}s，S07 含 +{OUTRO_BRAND_EXTRA:.2f}s 品牌落幕）")
    for r in rows:
        log(f"[TIME]   {r['id']:<24} {r['start']:>7.2f} → {r['end']:>7.2f} "
            f"({r['dur']:>5.2f}s) 旁白 {r['raw_dur']:.2f}s ×{r['tempo']:.2f}")
    return rows


def write_audio_plan(rows: list) -> None:
    AUDIO_PLAN_PATH.write_text(json.dumps({
        "episode_id": "ep05_operation_mincemeat",
        "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total": rows[-1]["end"] if rows else 0,
        "scenes": rows,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"[TIME] 时间轴已写入 {AUDIO_PLAN_PATH}")


# ---------------------------------------------------------------------------
# 字幕 v2：按每段 MP3 的真实时间戳生成（不估算、不抢跑）
#   1) 发音文本（tts_text）与显示文本（text）只做 1:1 同音字替换，去掉标点后逐字等长。
#   2) edge-tts 的 WordBoundary 给出"每个词被念到的时刻"，按词内均分到每个字。
#   3) difflib 把"发音串"对齐到"显示串"，得到显示文本每个字的绝对时刻。
#   4) 以标点断句成字幕条：条首 = 该条首字的时刻，条尾 = 下一条条首 - 60ms。
#   5) atempo 会让人声变快，所以成片时间 = audio_start + 原始偏移 / tempo。
# ---------------------------------------------------------------------------
SUB_PUNCT_SET = set("，。、；：！？…—·“”‘’（）()《》〈〉【】, .!?;:\"'\u3000")
SUB_CUE_GAP = 0.06            # 条与条之间留 60ms 空档，避免两条同时挂屏


def _spoken_chars(text: str) -> str:
    """去掉标点/空格后的"真正会被念出来的字"，用于边界对齐。"""
    return "".join(ch for ch in str(text) if ch not in SUB_PUNCT_SET)


def _split_cues(text: str) -> list:
    """按标点断句 -> [(显示文本, 该条首字在发音串里的下标)]。

    小数点例外：1.6 / 68.6 / 52.4 里的 "." 不是断句标点，既不能把一条字幕切开
    （否则会切成"距岸1" + "6公里处"），也不能计入发音字数（对齐索引会整体错位）。
    """
    cues, buf, spoken, cue_spoken = [], [], 0, 0
    raw = str(text)
    for i, ch in enumerate(raw):
        if (ch == "." and 0 < i < len(raw) - 1
                and raw[i - 1].isdigit() and raw[i + 1].isdigit()):
            buf.append(ch)
            continue
        if ch in SUB_PUNCT_SET:
            if buf:
                cues.append(("".join(buf).strip(), cue_spoken))
                buf = []
                cue_spoken = spoken
            continue
        buf.append(ch)
        spoken += 1
    if buf:
        cues.append(("".join(buf).strip(), cue_spoken))
    return [(c, i) for c, i in cues if c]


def _boundary_seconds(raw) -> float:
    """edge-tts 的 offset/duration 是 100ns tick；老版本或某些语音直接给毫秒。"""
    try:
        v = float(raw)
    except (TypeError, ValueError):
        return -1.0
    if v <= 0:
        return -1.0
    return v / 1e7 if v > 5e5 else v / 1e3


def _boundary_track(meta: dict):
    """WordBoundary -> (发音串, 每个字的时刻[秒, mp3 原始时间轴])。"""
    chars, times = [], []
    for b in meta.get("boundaries") or []:
        t0 = _boundary_seconds(b.get("offset"))
        piece = _spoken_chars(b.get("text") or "")
        if t0 < 0 or not piece:
            continue
        dur = _boundary_seconds(b.get("duration"))
        step = (dur / len(piece)) if dur > 0 else 0.06
        for k, ch in enumerate(piece):
            chars.append(ch)
            times.append(t0 + step * k)
    return "".join(chars), times


def _align_char_times(spoken: str, track: str, track_times: list):
    """显示串每个字 -> 时刻。返回 (times, 匹配率)；匹配率太低由调用方回退按字数均分。"""
    n = len(spoken)
    times = [None] * n
    if n == 0 or not track:
        return times, 0.0
    sm = difflib.SequenceMatcher(None, spoken, track, autojunk=False)
    matched = 0
    for a, b, size in sm.get_matching_blocks():
        if size <= 0:
            continue
        matched += size
        for k in range(size):
            times[a + k] = track_times[b + k]
    return times, matched / float(n)


def _fill_missing_times(times: list, fallback_start: float, fallback_step: float) -> list:
    """未匹配上的字用前后锚点线性插值补上（并强制单调递增）。"""
    n = len(times)
    if n == 0:
        return times
    idx = [i for i, v in enumerate(times) if v is not None]
    if not idx:
        return [fallback_start + fallback_step * i for i in range(n)]
    first = idx[0]
    for i in range(first):
        times[i] = max(0.0, times[first] - fallback_step * (first - i))
    for a, b2 in zip(idx, idx[1:]):
        if b2 - a <= 1:
            continue
        v0, v1 = times[a], times[b2]
        span = b2 - a
        for k in range(a + 1, b2):
            times[k] = v0 + (v1 - v0) * (k - a) / span
    last = idx[-1]
    step = ((times[last] - times[idx[-2]]) / (last - idx[-2])
            if len(idx) > 1 and last > idx[-2] else fallback_step)
    step = max(0.02, min(0.25, step))
    for i in range(last + 1, n):
        times[i] = times[last] + step * (i - last)
    for i in range(1, n):
        if times[i] < times[i - 1]:
            times[i] = times[i - 1]
    return times


def write_subtitles_v2(rows: list) -> Path:
    """用真实配音时间戳重写字幕 SRT（已是成片时间轴），写入 SUBTITLE_PATH。"""
    entries = []
    for row in rows:
        sid = row["id"]
        text = str(row["text"])
        tts_text = str(row.get("tts_text") or text)
        tempo = float(row.get("tempo") or 1.0)
        a0 = float(row["audio_start"])
        # S07 字幕严格在旁白念完时立刻收束，确保白色主字幕完全消失后再淡入暗金色品牌标题
        row_end = float(row.get("narration_end") or row["end"]) if sid == OUTRO_SCENE_ID else float(row["end"])
        raw_dur = float(row["raw_dur"])
        mp3 = Path(row["file"])
        try:
            meta = json.loads(mp3.with_suffix(".mp3.json").read_text(encoding="utf-8"))
        except Exception:
            meta = {}

        cues = _split_cues(text)
        if not cues:
            continue
        spoken_disp = _spoken_chars(text)
        spoken_tts = _spoken_chars(tts_text)
        total_spoken = max(1, len(spoken_disp))

        times, mode = None, "按字数均分（无边界时间戳）"
        if "boundaries" in meta and len(spoken_tts) == len(spoken_disp):
            track, track_times = _boundary_track(meta)
            if track:
                raw_times, ratio = _align_char_times(spoken_disp, track, track_times)
                if ratio >= 0.6:
                    times = _fill_missing_times(raw_times, 0.0, raw_dur / total_spoken)
                    mode = f"word-boundary（对齐 {ratio:.0%}）"
                else:
                    mode = f"按字数均分（边界对齐率仅 {ratio:.0%}）"
        if times is None:
            times = [raw_dur * i / float(total_spoken) for i in range(total_spoken)]

        marks = []
        for cue_text, sp_idx in cues:
            sp_idx = min(max(0, sp_idx), total_spoken - 1)
            marks.append([times[sp_idx], cue_text])
        for k, mark in enumerate(marks):
            t_end = (marks[k + 1][0] - SUB_CUE_GAP) if k + 1 < len(marks) else raw_dur
            mark.append(max(mark[0] + 0.35, t_end))

        made = 0
        for t_start, cue_text, t_end in marks:
            s = a0 + max(0.0, t_start) / tempo
            e = a0 + min(raw_dur, max(t_start + 0.35, t_end)) / tempo
            s = max(a0, min(s, row_end - 0.3))
            e = max(s + 0.35, min(e, row_end - 0.02))
            if e <= s:
                continue
            entries.append((s, e, cue_text, sid))
            made += 1
        log(f"[SUB2] {sid:<24} {made} 条 · {mode} · 旁白 {a0:.2f}s/{raw_dur:.2f}s"
            f" · tempo ×{tempo:.3f}")

    if not entries:
        raise RuntimeError("subtitles_v2 生成失败：没有任何字幕条目")

    entries.sort(key=lambda x: x[0])
    lines = []
    for i, (s, e, text, _sid) in enumerate(entries, 1):
        lines += [str(i), f"{_srt_time(s)} --> {_srt_time(min(e, s + 9.0))}", text, ""]
    SUBTITLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    SUBTITLE_PATH.write_text("\n".join(lines), encoding="utf-8")

    # 自检：条首绝不能早于该场旁白开口（不抢跑）
    by_id = {r["id"]: r for r in rows}
    for s, _e, _t, sid in entries:
        a0 = float(by_id[sid]["audio_start"])
        if s < a0 - 0.02:
            raise RuntimeError(f"{sid} 字幕抢跑：条首 {s:.2f}s < 旁白起点 {a0:.2f}s")
    log(f"[SUB2] 写出 {SUBTITLE_PATH.name}：{len(entries)} 条（"
        f"{_srt_time(entries[0][0])} → {_srt_time(entries[-1][1])}）")
    return SUBTITLE_PATH


# ---------------------------------------------------------------------------
# 字幕：SRT -> ASS
#   1) force_style 在 Windows libass 上会被"部分忽略"（Fontsize 生效、MarginV 时灵时不灵），
#      所以这里生成完整 ASS 文件，把 PlayResX/PlayResY/样式全部显式写死。
#   2) 显式 PlayResY = 1920 后 FontSize 就是"像素级"：52 号 ≈ 43px 字高，
#      两行加行距 ≈ 100px，落在 1436 底边时占 1336~1436，正是竖屏安全区下沿。
#   3) 逐镜 MarginV 覆盖（见 SCENE_SETUP 的 sub_margin_v / sub_max_lines 注释）。
# ---------------------------------------------------------------------------
SUB_DEFAULT_MARGIN_V = 470
SUB_MAX_WIDTH = 17.5        # 单行最大显示宽度（全角字宽 = 1.0，数字/字母 ≈ 0.55）
SUB_FONT = "Microsoft YaHei"


def _srt_time(t: float) -> str:
    t = max(0.0, float(t))
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    ms = int(round((t - int(t)) * 1000))
    if ms == 1000:
        s += 1
        ms = 0
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _ass_time(t: float) -> str:
    t = max(0.0, float(t))
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    cs = int(round((t - int(t)) * 100))
    if cs == 100:
        s += 1
        cs = 0
    return f"{h:d}:{m:02d}:{s:02d}.{cs:02d}"


def parse_srt(path: Path) -> list:
    """解析 SRT -> [(start, end, text)]，多行文本合并为单行（用空格）。"""
    if not path.exists():
        raise FileNotFoundError(f"找不到字幕文件：{path}")
    raw = path.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n")
    cues = []
    blocks = re.split(r"\n\s*\n", raw.strip())
    for block in blocks:
        lines = [ln for ln in block.split("\n") if ln.strip()]
        if not lines:
            continue
        ti = None
        for i, ln in enumerate(lines):
            if "-->" in ln:
                ti = i
                break
        if ti is None:
            continue
        m = re.match(
            r"\s*(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)",
            lines[ti],
        )
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000.0
        end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000.0
        text = " ".join(" ".join(lines[ti + 1:]).split())
        if text and end > start:
            cues.append((start, end, text))
    if not cues:
        raise RuntimeError(f"{path} 里没有解析出任何字幕条目")
    cues.sort(key=lambda c: c[0])
    log(f"[SUB] 读取 {len(cues)} 条字幕（{_srt_time(cues[0][0])} → {_srt_time(cues[-1][1])}）")
    return cues


def _disp_width(text: str) -> float:
    """按全角=1.0 / 半角=0.55 估算显示宽度（用于折行与拆条）。"""
    w = 0.0
    for ch in text:
        w += 0.55 if ord(ch) < 0x2E80 else 1.0
    return w


def _take_width(text: str, width: float) -> int:
    """返回从 text 头部开始、显示宽度不超过 width 的字符个数（至少 1）。"""
    w = 0.0
    for i, ch in enumerate(text):
        w += 0.55 if ord(ch) < 0x2E80 else 1.0
        if w > width:
            return max(1, i)
    return len(text)


def _layout_cue(text: str, max_lines: int = 2, width: float = SUB_MAX_WIDTH) -> list:
    """把一条字幕排成"每段最多 max_lines 行"的若干段（段间顺序播放）。

    折行优先在空格处断（中文文案里的空格就是语义停顿），单个超宽词按宽度硬切。
    返回的每段内部用 ASS 的 \\N 换行。
    """
    text = " ".join(str(text).split())
    if not text:
        return []
    max_lines = max(1, int(max_lines))
    lines = []
    cur = ""
    for tok in text.split(" "):
        piece = tok if not cur else " " + tok
        if _disp_width(cur + piece) <= width:
            cur += piece
            continue
        if cur:
            lines.append(cur)
            cur = ""
        while _disp_width(tok) > width:
            cut = _take_width(tok, width)
            lines.append(tok[:cut])
            tok = tok[cut:]
        cur = tok
    if cur:
        lines.append(cur)

    chunks = []
    for i in range(0, len(lines), max_lines):
        chunks.append("\\N".join(lines[i:i + max_lines]))
    return chunks


def make_time_warp(old_scenes: list, rows: list):
    """构造"分镜旧时间 -> 配音重排后新时间"的分段线性映射。

    SRT 是按 storyboard 的 12.6/12.8/... 旧窗口写的；TTS 实测时长会把每场拉长或
    压缩，字幕如果原样烧上去就会整体漂移（越往后偏得越多）。这里以每场为一段做
    分段线性映射：场次内部的相对进度保持不变，场的交界处严格对齐新的场次边界。
    """
    pairs = []
    for sc, r in zip(old_scenes, rows):
        try:
            o0, o1 = float(sc.get("start", 0.0)), float(sc.get("end", 0.0))
        except (TypeError, ValueError):
            continue
        if o1 <= o0:
            continue
        pairs.append((o0, o1, float(r["start"]), float(r["end"])))
    if not pairs:
        return lambda t: t

    def warp(t: float) -> float:
        t = float(t)
        for o0, o1, n0, n1 in pairs:
            if o0 <= t <= o1:
                return n0 + (t - o0) * (n1 - n0) / (o1 - o0)
        if t < pairs[0][0]:
            return max(0.0, pairs[0][2] + (t - pairs[0][0]))
        if t > pairs[-1][1]:
            return pairs[-1][3] + (t - pairs[-1][1])
        for i in range(len(pairs) - 1):
            o0, o1, n0, n1 = pairs[i]
            nxt = pairs[i + 1]
            if o1 < t < nxt[0]:
                k = (t - o1) / max(1e-6, nxt[0] - o1)
                return n1 + (nxt[2] - n1) * k
        return pairs[-1][3]

    return warp


def make_style_lookup(rows: list):
    """新时间轴上的 t -> (MarginV, 最多行数, 场景 id)，实现逐镜字幕位置覆盖。"""
    spans = [(float(r["start"]), float(r["end"]), r["id"]) for r in rows]

    def lookup(t: float):
        for s, e, sid in spans:
            if s <= t < e:
                cfg = SCENE_SETUP.get(sid, {})
                return (float(cfg.get("sub_margin_v", SUB_DEFAULT_MARGIN_V)),
                        int(cfg.get("sub_max_lines", 2)), sid)
        return float(SUB_DEFAULT_MARGIN_V), 2, ""

    return lookup


def srt_to_ass(srt_path: Path, ass_path: Path, rows: list, old_scenes: list,
               assume_final: bool = False) -> Path:
    """SRT -> 逐镜 MarginV 覆盖的完整 ASS 文件。

    assume_final=True 表示 SRT 已经是成片时间轴（subtitles_v2 由真实配音时间戳生成），
    不再经过 分镜旧窗口 -> 新窗口 的分段线性 warp；否则按旧窗口做 warp（v1 草稿）。
    """
    cues = parse_srt(srt_path)
    warp = (lambda t: float(t)) if assume_final else make_time_warp(old_scenes, rows)
    style_of = make_style_lookup(rows)

    events = []
    used_margins = {}
    for start, end, text in cues:
        s0 = warp(start)
        s1 = warp(end)
        if s1 <= s0:
            continue
        mv, max_lines, sid = style_of((s0 + s1) / 2.0)
        chunks = _layout_cue(text, max_lines)
        if not chunks:
            continue
        # 浅色底（S06 的地中海沙岸）上白字压不住，这些镜改用半透明底框样式
        box = bool((SCENE_SETUP.get(sid) or {}).get("sub_box"))
        style_name = f"EP05_M{int(mv)}" + ("B" if box else "")
        used_margins[style_name] = (float(mv), box)
        if len(chunks) == 1:
            events.append((s0, s1, style_name, chunks[0], sid))
            continue
        # 一段装不下：按显示宽度比例切分时长，首尾严格对接原条目
        widths = [_disp_width(c) for c in chunks]
        wsum = sum(widths) or 1.0
        span = s1 - s0
        t = s0
        for i, chunk in enumerate(chunks):
            seg = span * widths[i] / wsum
            seg_end = s1 if i == len(chunks) - 1 else t + seg
            events.append((t, seg_end, style_name, chunk, sid))
            t = seg_end

    head = [
        "[Script Info]",
        "; 《经纬卷宗》EP05 肉馅行动 —— 由 11_assemble_ep05_mincemeat.py 自动生成",
        "ScriptType: v4.00+",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "WrapStyle: 2",              # 不自动折行：所有换行都由 _layout_cue 决定
        "ScaledBorderAndShadow: yes",
        "YCbCr Matrix: TV.709",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, "
        "Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, "
        "MarginV, Encoding",
    ]
    if not used_margins:
        used_margins = {"EP05_M470": (float(SUB_DEFAULT_MARGIN_V), False)}
    for name, (mv, box) in sorted(used_margins.items()):
        # BorderStyle=1 常规描边；=3 半透明底框（浅色画面专用，Outline 变成内边距）
        border_style = 3 if box else 1
        outline = 16.0 if box else 3.0
        shadow = 0.0 if box else 1.6
        back = "&H78000000" if box else "&H96000000"
        head.append(
            f"Style: {name},{SUB_FONT},52,&H00F2EAE0,&H000000FF,&H00100808,{back},"
            f"-1,0,0,0,100,100,1.4,0,{border_style},{outline},{shadow},2,72,72,"
            f"{int(round(mv))},1"
        )
    head += ["", "[Events]",
             "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]

    lines = list(head)
    for s0, s1, style_name, text, _sid in events:
        lines.append(f"Dialogue: 0,{_ass_time(s0)},{_ass_time(s1)},{style_name},,0,0,0,,{text}")

    ass_path.parent.mkdir(parents=True, exist_ok=True)
    ass_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    per_scene = {}
    for ev in events:
        per_scene[ev[4]] = per_scene.get(ev[4], 0) + 1
    margin_note = {
        k: f"{int(v[0])}{'B' if v[1] else ''}" for k, v in sorted(used_margins.items())
    }
    log(f"[SUB] ASS 写出 {ass_path.name}：{len(cues)} 条源字幕 -> {len(events)} 条事件"
        f"（逐镜 MarginV：{margin_note}）")
    for sid in [r["id"] for r in rows]:
        if sid in per_scene:
            row = next(r for r in rows if r["id"] == sid)
            mv, ml, _ = style_of(row["start"] + 0.001)
            box = bool((SCENE_SETUP.get(sid) or {}).get("sub_box"))
            tail = " · 底框" if box else ""
            log(f"[SUB]   {sid:<24} {per_scene[sid]:>2} 条 · MarginV {int(mv)} · 最多 {ml} 行{tail}")
    return ass_path


# ---------------------------------------------------------------------------
# 抓帧
# ---------------------------------------------------------------------------
DOM_HUD_JS = r"""
([topText, subText, hideVignette]) => {
  // 注意：id 里绝对不能出现 "hud"。01_shell/dark_cinema_override.css 用
  // [id*="hud"] / .hud 匹配，会 !important 地给元素加 border-left:4px #F59E0B
  // 和 background:rgba(11,15,23,0.82) —— 表现为画面左沿一条贯通全高的琥珀竖线。
  const old = document.getElementById('jw-cinema-overlay');
  if (old) old.remove();
  const wrap = document.createElement('div');
  wrap.id = 'jw-cinema-overlay';
  wrap.style.cssText = `
    position: absolute; left: 0; top: 0; pointer-events: none; z-index: 99999;
    width: 1080px; height: 1920px; transform-origin: top left;
    ${hideVignette ? '' : 'background: radial-gradient(circle at 50% 45%, transparent 55%, rgba(6,9,15,0.82) 100%);'}
    font-family: 'Microsoft YaHei', 'PingFang SC', 'Segoe UI', sans-serif;
  `;
  let html = '';
  if (topText) {
    html += `
    <div style="position:absolute; top:96px; left:54px; right:54px; border-left:5px solid #F59E0B; padding-left:18px;">
      <div style="color:#F59E0B; font-size:28px; font-weight:800; letter-spacing:2px; text-shadow:0 2px 12px #000;">${topText}</div>
      <div style="color:#38BDF8; font-size:22px; font-weight:600; margin-top:6px; letter-spacing:1px; text-shadow:0 2px 10px #000;">${subText || ''}</div>
    </div>`;
  }
  wrap.innerHTML = html;
  const stage = document.getElementById('stage');
  if (stage) {
    stage.appendChild(wrap);          // 页面是固定 1080x1920 舞台：HUD 跟着舞台缩放
  } else {
    const k = window.innerWidth / 1080;
    document.body.appendChild(wrap);
    wrap.style.position = 'fixed';
    wrap.style.transform = `scale(${k.toFixed(4)})`;
  }
}
"""


DOM_CARD_JS = r"""
(cfg) => {
  // S03 前 2s 的"假档案卡"：半透明全屏压暗 + 一张伪造证件卡，保证开场不空场。
  // 透明度由 step_frame 逐帧写入（不用 CSS transition，保证帧确定性）。
  const OLD = document.getElementById('jw-intro-card');
  if (OLD) OLD.remove();
  window.__JW_CARD_OP__ = null;
  if (!cfg) return;
  const wrap = document.createElement('div');
  wrap.id = 'jw-intro-card';
  wrap.style.cssText = `
    position: absolute; left: 0; top: 0; width: 1080px; height: 1920px;
    z-index: 100000; pointer-events: none; opacity: 0;
    display: flex; align-items: center; justify-content: center;
    background: radial-gradient(120% 85% at 50% 45%, rgba(6,10,18,0.52) 0%, rgba(4,7,13,0.88) 72%);
    font-family: 'Microsoft YaHei', 'PingFang SC', 'Segoe UI', sans-serif;
  `;
  const card = document.createElement('div');
  card.style.cssText = `
    position: relative; width: 812px; padding: 46px 52px 42px; box-sizing: border-box;
    background: linear-gradient(158deg, rgba(13,18,29,0.95), rgba(7,11,19,0.93));
    border: 1px solid rgba(212,175,55,0.42); border-left: 8px solid #D4AF37;
    box-shadow: 0 30px 90px rgba(0,0,0,0.78), inset 0 0 70px rgba(212,175,55,0.05);
    transform-origin: 50% 50%;
  `;
  card.innerHTML = `
    <div style="font:700 21px/1 'Consolas','Courier New',monospace; letter-spacing:4px; color:#D4AF37;">${cfg.kicker}</div>
    <div style="margin:26px 0 10px; font:800 42px/1.16 'Consolas','Courier New',monospace; letter-spacing:0.5px; color:#F8FAFC; text-shadow:0 4px 22px rgba(0,0,0,0.85);">${cfg.title}</div>
    <div style="font:600 32px/1.45 'Microsoft YaHei',sans-serif; color:#E2E8F0;">${cfg.line}</div>
    <div style="margin-top:32px; padding-top:22px; border-top:1px solid rgba(148,163,184,0.28);
                font:500 21px/1.55 'Microsoft YaHei',sans-serif; color:#94A3B8;">${cfg.foot}</div>
    <div style="position:absolute; right:40px; top:38px; transform:rotate(-8deg);
                border:3px solid rgba(239,68,68,0.82); color:rgba(248,113,113,0.92);
                padding:6px 16px; font:800 24px/1 'Consolas',monospace; letter-spacing:6px;">${cfg.stamp}</div>
  `;
  wrap.appendChild(card);
  const stage = document.getElementById('stage');
  if (stage) {
    stage.appendChild(wrap);
  } else {
    const k = window.innerWidth / 1080;
    document.body.appendChild(wrap);
    wrap.style.position = 'fixed';
    wrap.style.transform = `scale(${k.toFixed(4)})`;
  }
  window.__JW_CARD_OP__ = (op) => {
    const o = Math.max(0, Math.min(1, Number(op) || 0));
    wrap.style.opacity = o.toFixed(4);
    card.style.transform = `translateY(${((1 - o) * 14).toFixed(2)}px) scale(${(0.985 + 0.015 * o).toFixed(4)})`;
  };
}
"""


def intro_card_opacity(local_t: float, sec: float,
                       fade_in: float = 0.16, fade_out: float = 0.24) -> float:
    """档案卡的逐帧透明度：0→0.16s 淡入，尾部 0.24s 淡出，2.0s 处彻底撤掉。"""
    if local_t <= 0.0 or local_t >= sec:
        return 0.0
    if local_t < fade_in:
        return local_t / fade_in
    if local_t < sec - fade_out:
        return 1.0
    return max(0.0, (sec - local_t) / fade_out)



def scene_url(scene: dict, setup: dict) -> str:
    """拼出确定性渲染 URL：file:// 页面 + 场景专属查询参数。"""
    src = (ROOT / scene["source"]).resolve()
    query = {}
    query.update(setup.get("query") or {})
    query.setdefault("render", "1")       # 关掉页面自动驾驶，帧由 setSimTime 决定
    pairs = []
    for key, value in query.items():
        if isinstance(value, Path):
            value = value.resolve().as_uri()
        pairs.append((key, str(value)))
    return f"{src.as_uri()}?{urlencode(pairs)}"


async def prepare_page(page, scene: dict, setup: dict) -> dict:
    """打开页面并等到确定性时钟就绪，返回该场的时钟元数据。"""
    kind = setup["kind"]
    url = scene_url(scene, setup)
    log(f"  goto {kind}: {url.rsplit('/', 1)[-1]}")
    await page.goto(url, wait_until="domcontentloaded", timeout=120000)

    if kind == "sim":
        # ep05 的页面统一暴露 window.setSimTime(t)；__SIM_READY__ / __SIM_LEN__ 是可选契约
        # （实拍底片页把 ready 定义成"两个 <video> 都能 seek"，__SIM_ERROR__ 用于快速失败）。
        await page.wait_for_function(
            "() => typeof window.setSimTime === 'function' && "
            "(window.__SIM_READY__ === true || typeof window.__SIM_ERROR__ === 'string')",
            timeout=120000, polling=150,
        )
        err = await page.evaluate("() => window.__SIM_ERROR__ || ''")
        if err:
            raise RuntimeError(f"{scene['id']} 页面自检失败：{err}")
        meta = await page.evaluate(
            "() => ({ len: Number(window.__SIM_LEN__) || 0, "
            "ready: window.__SIM_READY__ === true })"
        )
        # 先把手动时钟钉在第 0 帧：页面自己的 rAF 会在下一次回调里发现 manual 标记并退出，
        # 之后每一帧都由我们 setSimTime 决定 —— 这是"同一时间点永远同一画面"的前提。
        await page.evaluate("() => window.setSimTime(0)")
        await page.wait_for_timeout(60)
        own_len = float(meta.get("len") or 0)
        want = float(setup["clock"][1])
        page_len = own_len if own_len > 0.2 else want
        if own_len > 0.2 and abs(own_len - want) > 0.25:
            log(f"    [WARN] 页面 __SIM_LEN__={own_len:.2f}s 与 SCENE_SETUP 的 {want:.2f}s "
                f"不一致，按页面值映射（改页面时记得同步 setup）")
        log(f"    sim ready · 页面时长 {page_len:.2f}s（本场 {scene['id']}）")
        return {"page_len": page_len}

    if kind == "cinema":
        await page.wait_for_function(
            "() => !!(window.__CINEMA_CAM__ && window.__CINEMA_CAM__.isReady())",
            timeout=180000, polling=200,
        )
        shots = await page.evaluate(
            "() => window.__CINEMA_CAM__.getShots().map(s => ({ id: s.id, d: Number(s.duration_sec) }))"
        )
        if not shots:
            raise RuntimeError(f"{scene['id']}：map_3d_cinema 未加载任何镜头（?plan= 读取失败？）")
        # 断言真的读到了本集授权的 plan，而不是页面内置的演示数据（佩尼厄湖）。
        # 期望值从 plan 文件里取首镜 id，不硬编码 —— 换 plan 不用改这里。
        plan_path = (setup.get("query") or {}).get("plan")
        expect = None
        if isinstance(plan_path, Path) and plan_path.exists():
            try:
                plan_data = json.loads(plan_path.read_text(encoding="utf-8-sig"))
                expect = ((plan_data.get("shots") or [{}])[0] or {}).get("id")
            except Exception as exc:
                log(f"    [WARN] 读取 plan 失败（跳过首镜断言）：{exc}")
        else:
            log(f"    [WARN] plan 文件不存在：{plan_path}")
        if expect and shots[0]["id"] != expect:
            raise RuntimeError(
                f"{scene['id']} 的 plan 未生效：当前首镜 = {shots[0]['id']}（应为 {expect}）"
            )
        starts, acc = [], 0.0
        for s in shots:
            starts.append(acc)
            acc += s["d"]
        log(f"  cinema plan OK: {len(shots)} shots / {acc:.1f}s · 首镜 {shots[0]['id']}"
            f"（{plan_path.name if isinstance(plan_path, Path) else plan_path}）")
        await page.evaluate("(ms) => window.__CINEMA_CAM__.waitRendered(ms)", 4000)
        # 末镜预取瓦片：把相机先硬推到每一镜的收尾（最深缩放），等瓦片全部落地，
        # 再退回第 0 帧。否则逐帧推进时 MapLibre 会临时用低清父瓦片顶上，
        # 水面出现"直角边色块"（S06 zoom 9.5 时尤其明显）。
        for idx in range(min(len(starts), 2)):
            await page.evaluate(
                "([i, p, t]) => window.__CINEMA_CAM__.setShotFrame(i, p, t)",
                [idx, 1.0, starts[idx] + shots[idx]["d"]])
            await page.evaluate("(ms) => window.__CINEMA_CAM__.waitRendered(ms)", 2500)
        await page.evaluate(
            "([i, p, t]) => window.__CINEMA_CAM__.setShotFrame(i, p, t)", [0, 0.0, 0.0])
        await page.evaluate("(ms) => window.__CINEMA_CAM__.waitRendered(ms)", 1500)
        return {"starts": starts, "durs": [s["d"] for s in shots], "total": acc}

    raise RuntimeError(f"未知 kind: {kind}")


async def step_frame(page, setup: dict, info: dict, local_t: float):
    """把该场第 local_t 秒的确定性画面推到位。"""
    kind = setup["kind"]

    if kind == "sim":
        # 本场时长（旁白重排后）线性映射到页面自己的 [0, page_len]：
        # 场次被拉长 = 页面动画变慢；被压缩 = 变快，但最后一帧一定落在本场收尾。
        page_len = float(info.get("page_len") or 0.0)
        total = float(info.get("duration") or 0.0)
        warp = setup.get("warp") or {}
        if warp:
            # 分段映射（S03）：卡片期钉在页面第 0 帧，撤卡后从 page_start 起漂到 page_end。
            hold = max(0.0, float(warp.get("hold_sec") or 0.0))
            p0 = float(warp.get("page_start") or 0.0)
            p1 = float(warp.get("page_end") or page_len)
            if page_len > 0.2:
                p1 = min(p1, page_len)
            if local_t < hold:
                pt = 0.0
            else:
                span = max(1e-6, total - hold)
                q = max(0.0, min(1.0, (local_t - hold) / span))
                pt = p0 + (p1 - p0) * q
        else:
            p = 0.0 if total <= 0 else max(0.0, min(1.0, local_t / total))
            pt = page_len * p
        await page.evaluate("(t) => window.setSimTime(t)", float(pt))
        card = setup.get("intro_card")
        if card:
            op = intro_card_opacity(local_t, float(card.get("sec") or 2.0))
            await page.evaluate(
                "(o) => { if (window.__JW_CARD_OP__) window.__JW_CARD_OP__(o); }", float(op))
        return pt

    if kind == "cinema":
        # 整张 plan 铺满本场（不截断、不定格）：local_t -> plan 时间轴
        total = float(info.get("duration") or 0.0)
        plan_total = float(info.get("total") or 0.0)
        p_all = 0.0 if total <= 0 else max(0.0, min(1.0, local_t / total))
        t_plan = plan_total * p_all
        starts, durs = info["starts"], info["durs"]
        idx = len(durs) - 1
        for i, st in enumerate(starts):
            if t_plan < st + durs[i] - 1e-6:
                idx = i
                break
        p = 0.0 if durs[idx] <= 0 else (t_plan - starts[idx]) / durs[idx]
        p = max(0.0, min(1.0, p))
        await page.evaluate(
            "([i, p, t]) => window.__CINEMA_CAM__.setShotFrame(i, p, t)",
            [idx, float(p), float(t_plan)],
        )
        return t_plan

    raise RuntimeError(f"未知 kind: {kind}")


async def capture_scene_video(page, scene: dict, setup: dict, out_mp4: Path,
                             fps: int, duration: float) -> None:
    """把一场镜头逐帧确定性渲染成 mp4（mjpeg 帧流直接喂给 ffmpeg）。"""
    full_frames = max(1, int(round(float(duration) * fps)))
    total_frames = min(full_frames, FRAME_LIMIT) if FRAME_LIMIT > 0 else full_frames
    probe = total_frames < full_frames

    hud_top = scene.get("hud_top", "") or ""
    hud_sub = scene.get("hud_sub", "") or ""
    if setup.get("hide_hud"):
        # 页面自带页眉/底栏时不再叠我们这套 HUD（避免两套标题压字）
        hud_top, hud_sub = "", ""

    info = await prepare_page(page, scene, setup)
    info["duration"] = float(duration)

    await page.evaluate(DOM_HUD_JS, [hud_top, hud_sub, bool(setup.get("hide_hud"))])
    if setup.get("intro_card"):
        await page.evaluate(DOM_CARD_JS, setup["intro_card"])
    await page.wait_for_timeout(100)
    t0 = time.perf_counter()
    await page.screenshot(type="jpeg", quality=94)     # 预热合成器（首张 ~2s，之后 ~100ms）
    log(f"    warmup screenshot {1000 * (time.perf_counter() - t0):.0f}ms")

    cmd = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-r", str(fps), "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE)
    started = time.perf_counter()

    try:
        for i in range(total_frames):
            # 探针模式下把有限帧均匀铺满整场，首末帧才是真正的检查点
            local_t = (float(duration) * (i / float(total_frames - 1))
                       if (probe and total_frames > 1) else i / float(fps))
            t_frame = time.perf_counter()
            await step_frame(page, setup, info, local_t)

            if setup["kind"] == "cinema" and (i % 12 == 0 or i + 1 == total_frames):
                # 地图页：周期性等待瓦片/图层渲染完成，避免满速推进时糊成低清占位图。
                # 末帧必须等一次 —— 重定镜后立刻截图会抓到尚未淡入的空白瓦片（整屏发黑）。
                # areTilesLoaded() 会在"瓦片已下载但还没上屏"的瞬间返回 true，
                # 所以后面再补 220ms 让 fade 走完，否则深色海面会漏出背景色直角块。
                await page.evaluate("(ms) => window.__CINEMA_CAM__.waitRendered(ms)", 4000)
                await page.wait_for_timeout(220)
            frame = await page.screenshot(type="jpeg", quality=94)

            try:
                proc.stdin.write(frame)
                proc.stdin.flush()
            except (BrokenPipeError, OSError) as exc:
                try:
                    proc.stdin.close()
                except (BrokenPipeError, ValueError, OSError):
                    pass
                err = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
                rc = proc.wait()
                raise RuntimeError(
                    f"ffmpeg 在 {scene['id']} 第 {i + 1}/{total_frames} 帧前就收尾了（rc={rc}）："
                    f"{total_frames} 帧只送出 {i} 帧（{i / float(max(1, fps)):.2f}s / "
                    f"本场 {duration:.2f}s）。ffmpeg stderr：{err[-800:] or '(空)'}"
                ) from exc

            if probe:
                PROBE_DIR.mkdir(parents=True, exist_ok=True)
                tag = "first" if i == 0 else ("last" if i == total_frames - 1 else None)
                if tag:
                    (PROBE_DIR / f"{scene['id']}_{tag}.jpg").write_bytes(frame)

            if (i + 1) % 60 == 0 or i + 1 == total_frames or probe:
                elapsed = time.perf_counter() - started
                per = elapsed / (i + 1)
                eta = per * (total_frames - i - 1) / 60.0
                log(f"    {scene['id']} {i + 1}/{total_frames} t={local_t:.2f}s "
                    f"{1000 * (time.perf_counter() - t_frame):.0f}ms/frame | avg {per * 1000:.0f}ms "
                    f"| ETA {eta:.1f}min")
    finally:
        unwinding = sys.exc_info()[0] is not None
        try:
            proc.stdin.close()
        except (BrokenPipeError, ValueError):
            pass
        err = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
        rc = proc.wait()
        if rc != 0 and not unwinding:
            raise RuntimeError(f"ffmpeg 编码 {scene['id']} 失败 (rc={rc}): {err[-1200:]}")

    got = probe_duration_sec(out_mp4)
    if not probe and abs(got - float(duration)) > max(2.0 / max(1, fps), 0.05):
        raise RuntimeError(
            f"{scene['id']} 片段时长 {got:.2f}s 与本场时长 {float(duration):.2f}s 不符"
            f"（差 {got - float(duration):+.2f}s）"
        )
    if not probe:
        # 画面守卫：抓帧全失败（页面没渲染 / 截图拿到全黑合成面）时片段仍是"正确时长"，
        # 只能靠抽帧亮度发现。ep05 七镜都是深色档案/海图风，纯黑片段为 0~2，
        # 正常镜头 ≥10，门槛取 2.5 / 六成帧即可分开，又不会误杀本身很暗的镜头。
        assert_frames_visible(out_mp4, samples=5, min_luma=2.5, min_visible=0.6,
                              label=f"{scene['id']} 片段")
    size_mb = out_mp4.stat().st_size / 1048576 if out_mp4.exists() else 0
    log(f"  [OK] {scene['id']} 完成：{total_frames} 帧 / {size_mb:.1f} MB / "
        f"{time.perf_counter() - started:.0f}s")


def clip_ok(path: Path, duration: float, fps: int, sid: str = "") -> bool:
    """增量续跑：片段存在、时长对得上、且不是探针产物，才允许复用。"""
    forced = FORCE or (sid and any(sid.startswith(s) or s in sid for s in FORCE_IDS))
    if FRAME_LIMIT > 0 or forced or not path.exists() or path.stat().st_size < 20000:
        return False
    got = probe_duration_sec(path)
    return abs(got - float(duration)) <= max(2.0 / max(1, fps), 0.05)


def _assert_clip_sequence(rows: list, clip_paths, fps: int) -> None:
    """合流前自检：镜数一致、顺序与时间轴一致、每段时长对得上。

    成片一旦少一段，观众只会看到"某镜直接跳走"，所以这里必须硬拦。
    """
    if len(clip_paths) != len(rows):
        raise RuntimeError(f"片段数 {len(clip_paths)} != 场次数 {len(rows)}：有镜头没抓到")
    tol = max(2.0 / max(1, fps), 0.05)
    acc = 0.0
    for row, clip in zip(rows, clip_paths):
        got = probe_duration_sec(clip)
        extra = OUTRO_XFADE_SEC if row["id"] == OUTRO_SCENE_ID else 0.0
        want = float(row["dur"]) + extra
        if abs(got - want) > tol:
            raise RuntimeError(
                f"{row['id']} 片段 {got:.2f}s != 时间轴 {want:.2f}s（差 {got - want:+.2f}s）"
            )
        acc += float(row["dur"])
    log(f"[SEQ] {len(clip_paths)} 段顺序校验通过，合计 {acc:.2f}s")


# ---------------------------------------------------------------------------
# 合流 / 混音 / 烧字幕 / 封装
# ---------------------------------------------------------------------------
def _mux_scene_av(video_clip: Path, row: dict, fps: int) -> Path:
    """v6 铁律：每镜先独立封装成带对应单段旁白音轨的子片段（末尾留白 <= 0.10s），
    彻底杜绝后续拼接时的跨镜抢跑与音画时间轴漂移。"""
    sid = row["id"]
    dur = float(row["dur"])
    extra = OUTRO_XFADE_SEC if sid == OUTRO_SCENE_ID else 0.0
    v_dur = dur + extra
    tempo = float(row.get("tempo") or 1.0)
    lead_ms = max(0, int(round(VOICE_LEAD * 1000)))
    out_av = BUILD_DIR / f"{sid}_av.mov"

    achain = f"[1:a]aformat=sample_rates=44100:channel_layouts=stereo"
    if abs(tempo - 1.0) > 0.005:
        achain += f",atempo={tempo:.4f}"
    achain += f",volume=1.15,adelay={lead_ms}|{lead_ms},apad=whole_dur={dur:.3f},atrim=0:{dur:.3f}[aout]"

    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-i", str(video_clip), "-i", str(row["file"]),
         "-filter_complex", f"[0:v]fps={int(fps)},setsar=1,format=yuv420p,trim=0:{v_dur:.3f},setpts=PTS-STARTPTS[vout];{achain}",
         "-map", "[vout]", "-map", "[aout]",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p",
         "-c:a", "pcm_s16le", "-ar", "44100", "-ac", "2",
         str(out_av)],
        check=True,
    )
    return out_av


def _concat_av_clips(clip_paths, rows: list, fps: int = 60) -> tuple:
    """先逐镜独立封装 A/V 子片段，再用 ffmpeg concat 拼接，并在 S06 -> S07 处执行 0.25s 平滑叠化（xfade）。
    返回 (raw_concat.mp4, voice_concat.wav)，保证音画帧级锁定、总时长不变、零跨镜抢跑。"""
    if not clip_paths or len(clip_paths) != len(rows):
        raise RuntimeError("镜头片段与分镜行数量不匹配")

    av_clips = []
    for clip, row in zip(clip_paths, rows):
        if not clip.exists() or clip.stat().st_size < 20000:
            raise RuntimeError(f"镜头片段缺失或过小：{clip}")
        av_clips.append(_mux_scene_av(clip, row, fps))
    log(f"[SCENE-MUX] 已独立封装 {len(av_clips)} 段含音轨子片段（每镜独立锁定音画边界）")

    inputs, chains = [], []
    n = len(av_clips)
    for i, avp in enumerate(av_clips):
        inputs += ["-i", str(avp)]
        chains.append(f"[{i}:v]fps={int(fps)},setsar=1,format=yuv420p,settb=AVTB[v{i}]")
        chains.append(f"[{i}:a]aformat=sample_rates=44100:channel_layouts=stereo[a{i}]")

    # 音频严格 7 段首尾无缝拼接（零漂移）
    a_in = "".join(f"[a{i}]" for i in range(n))
    chains.append(f"{a_in}concat=n={n}:v=0:a=1[avox]")

    # 视频：S01..S06 先拼接为 [v_pre]，再与带 0.25s 前置余量的 S07 执行 0.25s 平滑叠化（xfade）
    if n >= 2 and OUTRO_XFADE_SEC > 0 and rows[-1]["id"] == OUTRO_SCENE_ID:
        v_pre = "".join(f"[v{i}]" for i in range(n - 1))
        offset = max(0.0, float(rows[-1]["start"]) - OUTRO_XFADE_SEC)
        chains.append(f"{v_pre}concat=n={n - 1}:v=1:a=0[vpre]")
        chains.append(
            f"[vpre][v{n - 1}]xfade=transition=fade:duration={OUTRO_XFADE_SEC:.3f}:offset={offset:.3f},format=yuv420p[vall]"
        )
        log(f"[CONCAT] S01-S06 拼接 + S06->S07 处 {OUTRO_XFADE_SEC:.2f}s 平滑叠化（offset={offset:.2f}s）...")
    else:
        v_all = "".join(f"[v{i}]" for i in range(n))
        chains.append(f"{v_all}concat=n={n}:v=1:a=0[vall]")

    raw_concat = BUILD_DIR / "raw_concat.mp4"
    voice_concat = BUILD_DIR / "voice_concat.wav"
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", *inputs,
         "-filter_complex", ";".join(chains),
         "-map", "[vall]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
         "-pix_fmt", "yuv420p", "-r", str(int(fps)), "-movflags", "+faststart", str(raw_concat),
         "-map", "[avox]", "-c:a", "pcm_s16le", "-ar", "44100", "-ac", "2", str(voice_concat)],
        check=True,
    )
    got = probe_duration_sec(raw_concat)
    want = sum(float(r["dur"]) for r in rows)
    log(f"[CONCAT] 拼接完成 · 视频 {got:.2f}s / 人声轨 {probe_duration_sec(voice_concat):.2f}s（合计 {want:.2f}s）")
    if got < want - max(3.0 / max(1, fps), 0.12):
        raise RuntimeError(f"合流丢段：输出 {got:.2f}s < 各段合计 {want:.2f}s")
    assert_frames_visible(raw_concat, samples=9, min_luma=4.0, min_visible=0.8, label="合流")
    return raw_concat, voice_concat


def pick_bgm():
    """选第一条存在的配乐（将来做了 ep05 专属配乐，放到列表首位即可自动启用）。"""
    for cand in BGM_CANDIDATES:
        if cand.exists() and cand.stat().st_size > 20000:
            return cand
    return None


def _mix_graph(plan: dict, base: int = 0, voice_track: Path = None):
    """构造人声拼接轨 + BGM + 转场/落幕音效的滤镜链。"""
    inputs, filters, labels = [], [], []
    rows = plan["rows"]
    next_idx = base
    if voice_track and Path(voice_track).exists():
        inputs += ["-i", str(voice_track)]
        filters.append(f"[{next_idx}:a]aformat=sample_rates=44100:channel_layouts=stereo[vox_all]")
        labels.append("[vox_all]")
        next_idx += 1
    else:
        for i, row in enumerate(rows):
            inputs += ["-i", str(row["file"])]
            delay_ms = max(0, int(round(float(row["audio_start"]) * 1000)))
            chain = f"[{next_idx}:a]aformat=sample_rates=44100:channel_layouts=stereo"
            tempo = float(row.get("tempo") or 1.0)
            if abs(tempo - 1.0) > 0.005:
                chain += f",atempo={tempo:.4f}"
            chain += f",volume=1.15,adelay={delay_ms}|{delay_ms}[vc{i}]"
            filters.append(chain)
            labels.append(f"[vc{i}]")
            next_idx += 1

    total = float(plan["total"])
    bgm = plan.get("bgm")
    if bgm:
        inputs += ["-i", str(bgm)]
        filters.append(
            f"[{next_idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
            f"atrim=0:{total:.3f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:st=0:d=1.2,afade=t=out:st={max(0.0, total - 2.0):.3f}:d=2.0,"
            f"volume=0.22[bgm]"
        )
        labels.append("[bgm]")
        next_idx += 1

    # S07 开场 0.0s~1.8s 垂直拉升低沉气流音效（纯低频谐波扫频，零白噪刺耳杂音）
    outro_row = next((r for r in rows if r["id"] == OUTRO_SCENE_ID), None)
    if outro_row:
        whoosh_ms = max(0, int(round(float(outro_row["start"]) * 1000)))
        filters.append(
            f"aevalsrc=exprs='0.42*sin(2*PI*(50+58*sin(PI*t/1.2))*t)*sin(PI*t/1.2)"
            f"+0.22*sin(2*PI*(92+76*sin(PI*t/1.2))*t)*sin(PI*t/1.2)':"
            f"s=44100:d=1.2,aformat=sample_rates=44100:channel_layouts=stereo,"
            f"lowpass=f=220,volume=0.38,adelay={whoosh_ms}|{whoosh_ms}[sfx_whoosh]"
        )
        labels.append("[sfx_whoosh]")

        # S07 暗金色品牌标题落定低音重击声
        bass_path = ROOT / "assets" / "audio" / "v9_real" / "sfx_bass_drum.ogg"
        if bass_path.exists():
            brand_t = float(outro_row.get("narration_end") or (float(outro_row["end"]) - OUTRO_BRAND_EXTRA)) + 0.25
            bass_ms = max(0, int(round(brand_t * 1000)))
            inputs += ["-i", str(bass_path)]
            filters.append(
                f"[{next_idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
                f"lowpass=f=320,volume=0.68,adelay={bass_ms}|{bass_ms}[sfx_bass]"
            )
            labels.append("[sfx_bass]")
            next_idx += 1

    filters.append(
        f"{''.join(labels)}amix=inputs={len(labels)}:duration=longest:"
        f"dropout_transition=0:normalize=0,"
        f"apad=whole_dur={total:.3f},atrim=0:{total:.3f},alimiter=limit=0.84:level=disabled[afinal]"
    )
    return inputs, filters, labels, total, bgm


def build_audio_mix(plan: dict, out_path: Path, voice_track: Path = None) -> Path:
    """在逐镜独立封装拼接的无缝人声轨上叠加 BGM 与转场/落幕音效，输出无损 PCM。"""
    inputs, filters, _labels, total, bgm = _mix_graph(plan, base=0, voice_track=voice_track)
    log(f"[MIX] 独立拼接人声轨 + {'BGM ' + Path(bgm).name if bgm else '无 BGM'} · "
        f"PCM 直出 · 总长 {total:.2f}s")
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         *inputs, "-filter_complex", ";".join(filters),
         "-map", "[afinal]", "-c:a", "pcm_s16le", "-ar", "44100", "-ac", "2",
         "-t", f"{total:.3f}", str(out_path)],
        check=True,
    )
    log(f"[MIX] 音轨输出 {out_path.name}（{probe_duration_sec(out_path):.2f}s）")
    return out_path


def render_subbed_video(raw_concat: Path, ass_path: Path, fps: int, dips=()) -> Path:
    """烧字幕 + 在指定接缝处做暗场过渡，**严格不改变总时长**。

    dips 是接缝的绝对时刻（ep05：S02→S03 的海图转档案页、S06→S07 的海图转正射地球）。
    做法是在**同一条视频流上串联 fade**：每个接缝先 `fade=out`（cut-0.25s 起 0.25s 出黑），
    紧接 `fade=in`（cut 起 0.25s 入黑）—— 帧数、PTS 一帧不动，旁白/字幕时间轴零漂移。

    ⚠ 每个 fade 必须带 `enable='between(t,..)'`：fade 在时间窗之外是**填黑**而不是直通。
      裸串联会让 fade=in 把 cut 之前全部刷黑、fade=out 把 cut 之后全部刷黑
      （ep04 曾因此输出过整片纯黑的 105.00s 文件）。带 enable 后只有
      [cut-0.25, cut+0.25] 这 0.5s 变暗，其余帧原样透传。
    ⚠ 不要用 xfade（两段重叠会让总长变短）或 split/trim/concat（实测丢段）。
    """
    ass_escaped = ass_path.as_posix().replace(":", "\\:")
    out_path = BUILD_DIR / "video_subbed.mp4"
    src_len = probe_duration_sec(raw_concat)
    half = BG_FADE_SEC / 2.0

    cuts = []
    for t in dips or ():
        cand = round(float(t) * fps) / fps          # 对齐到帧边界
        if 1.0 < cand < src_len - 1.0 and all(abs(cand - c) > 0.5 for c in cuts):
            cuts.append(cand)
    cuts.sort()

    chain = f"[0:v]ass='{ass_escaped}'"
    for cut in cuts:
        fo = max(0.0, cut - half)
        fi_end = cut + half
        chain += (
            f",fade=t=out:st={fo:.3f}:d={half:.3f}:enable='between(t,{fo:.3f},{cut:.3f})'"
            f",fade=t=in:st={cut:.3f}:d={half:.3f}:enable='between(t,{cut:.3f},{fi_end:.3f})'"
        )
    chain += "[vfinal]"

    if cuts:
        log("[SUBS] 烧录字幕 + " + " / ".join(f"{c:.2f}s" for c in cuts)
            + f" 处 {BG_FADE_SEC:.2f}s 暗场过渡（同流 fades + enable 时间线：只变暗对应"
              f"窗口，其余帧直通，总长不变）...")
    else:
        log("[SUBS] 烧录字幕 + 终版视频编码 ...")

    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw_concat),
         "-filter_complex", chain, "-map", "[vfinal]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "18",
         "-pix_fmt", "yuv420p", "-r", str(fps), "-an",
         "-movflags", "+faststart", str(out_path)],
        check=True,
    )
    got = probe_duration_sec(out_path)
    log(f"[SUBS] 视频输出 {out_path.name}（{got:.2f}s / 合流 {src_len:.2f}s）")
    if abs(got - src_len) > max(3.0 / max(1, fps), 0.12):
        raise RuntimeError(
            f"烧字幕阶段时长漂移：输出 {got:.2f}s vs 合流 {src_len:.2f}s"
            f"（差 {got - src_len:+.2f}s）—— 拒绝输出残缺成片"
        )
    before = luma_profile(raw_concat, 11)
    after = assert_frames_visible(out_path, samples=11, min_luma=4.0, min_visible=0.7,
                                  label="烧字幕成片")
    if before and sum(after) / len(after) < 0.45 * (sum(before) / len(before)):
        raise RuntimeError(
            f"烧字幕阶段画面被压黑：平均亮度 {sum(after) / len(after):.1f} "
            f"远低于合流的 {sum(before) / len(before):.1f}（检查 fade/ass 的滤镜链）"
        )
    return out_path


def mux_final(video_path: Path, audio_path: Path, total: float) -> Path:
    """终版封装：显式流映射（视频 0:v:0 / 音频 1:a:0），不依赖 FFmpeg 的自动选流。

    输出文件名由 allocate_final_video() 在运行开始时锁定（自动递增版本号，永不覆盖旧版）。
    封装前先比对两条流：视频比音轨短就抛错；封装后再抽帧确认画面不是黑的。
    """
    global FINAL_VIDEO
    if FINAL_VIDEO is None:
        allocate_final_video()
    out_path = FINAL_VIDEO
    vid = probe_duration_sec(video_path)
    aud = probe_duration_sec(audio_path)
    if vid < min(total, aud) - 0.35:
        raise RuntimeError(
            f"视频流只有 {vid:.2f}s，短于音轨 {aud:.2f}s / 目标 {total:.2f}s —— "
            f"拒绝封装残缺成片（检查 _concat_clips 与 render_subbed_video 的时长断言）"
        )
    log(f"[MUX] -map 0:v:0 -map 1:a:0 · 视频 {vid:.2f}s / 音频 {aud:.2f}s · "
        f"视频流拷贝 · 音频 AAC 192k · 截到 {total:.2f}s -> {out_path.name}")
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-i", str(video_path), "-i", str(audio_path),
         "-map", "0:v:0", "-map", "1:a:0",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
         "-t", f"{total:.3f}", "-movflags", "+faststart", str(out_path)],
        check=True,
    )
    got = probe_duration_sec(out_path)
    log(f"[MUX] 成片 {out_path.name}（{got:.2f}s）")
    if got < total - 0.35:
        raise RuntimeError(f"成片时长 {got:.2f}s 短于配音总长 {total:.2f}s")
    assert_frames_visible(out_path, samples=9, min_luma=4.0, min_visible=0.7, label="成片")
    log(f"[OUT] 最终文件（完整路径）：{out_path}")
    return out_path


def proof_sheet(video_path: Path, out_path: Path = None, count: int = 9) -> Path:
    """从成片均匀抽 9 帧拼 3x3 联络表（交付前肉眼复核用，不参与成片）。"""
    out_path = out_path or (BUILD_DIR / "ep05_proof_sheet.jpg")
    tmp_dir = BUILD_DIR / "proof"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir, ignore_errors=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    total = probe_duration_sec(video_path)
    if total <= 0:
        log("[PROOF] 成片时长不可读，跳过联络表")
        return out_path
    for i in range(count):
        t = total * (i + 0.5) / float(count)
        subprocess.run(
            [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{t:.3f}",
             "-i", str(video_path), "-frames:v", "1",
             "-vf", "scale=360:640", str(tmp_dir / f"p{i + 1:02d}.jpg")],
            check=True,
        )
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
         "-start_number", "1", "-i", str(tmp_dir / "p%02d.jpg"),
         "-vf", "tile=3x3:margin=6:padding=4:color=0x111111",
         "-frames:v", "1", "-q:v", "3", str(out_path)],
        check=True,
    )
    log(f"[PROOF] 联络表 {out_path.name}（9 帧 / 成片 {total:.2f}s）")
    return out_path


def publish_deliverables(video: Path, sheet_jpg: Path) -> None:
    """交付物落位（版本化，不覆盖旧版）：
        03_episodes/ep05_operation_mincemeat/ep05_mincemeat_v<N>.mp4
        data/episodes/ep05_operation_mincemeat/qa_ep05_v<N>_9frames.png
    """
    m = re.search(rf"{re.escape(FINAL_VIDEO_PREFIX)}(\d+)", video.stem)
    ver = m.group(1) if m else "0"
    EP_DIR.mkdir(parents=True, exist_ok=True)
    dst_mp4 = EP_DIR / f"ep05_mincemeat_v{ver}.mp4"
    shutil.copy2(video, dst_mp4)
    log(f"[PUBLISH] 成片 -> {dst_mp4}（{probe_duration_sec(dst_mp4):.2f}s）")
    if sheet_jpg and Path(sheet_jpg).exists():
        png = DATA_DIR / f"qa_ep05_v{ver}_9frames.png"
        subprocess.run(
            [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(sheet_jpg),
             "-frames:v", "1", str(png)],
            check=True,
        )
        log(f"[PUBLISH] 联络表 -> {png}")


def concat_and_burn_subs(clip_paths, fps: int, plan: dict, rows: list,
                         old_scenes: list, dip_times=()) -> Path:
    if not plan or not plan.get("rows"):
        raise RuntimeError("终版混音缺少旁白计划，拒绝输出无声成片")

    raw_concat, voice_concat = _concat_av_clips(clip_paths, rows, fps)

    # 字幕：SRT -> ASS（PlayRes 1080x1920，逐镜 MarginV 覆盖，见 SCENE_SETUP 注释）
    ass_path = BUILD_DIR / "ep05_subs.ass"
    srt_to_ass(SUBTITLE_PATH, ass_path, rows, old_scenes, assume_final=True)

    # 三段式：① 视频（烧字幕 + 暗场过渡）  ② 音频（在独立拼接人声轨上叠 BGM/SFX）  ③ 显式映射封装
    video = render_subbed_video(raw_concat, ass_path, fps, dip_times)
    audio = build_audio_mix(plan, BUILD_DIR / "audio_mix.wav", voice_track=voice_concat)
    total = float(plan["total"])
    out = mux_final(video, audio, total)
    sheet = proof_sheet(out)
    publish_deliverables(out, sheet)
    log(f"[SUCCESS] 终版封装完成：{out.name}（{probe_duration_sec(out):.2f}s）")
    return out


async def launch_gpu_browser(pw):
    """优先用完整版 Chromium 的 new-headless（合成器完整，screenshot 能抓到 WebGL 画布），
    失败再退回 chrome-headless-shell。"""
    try:
        return await pw.chromium.launch(headless=True, channel="chromium", args=CHROME_ARGS)
    except Exception as exc:
        log(f"[BROWSER] 完整版 Chromium 启动失败（{type(exc).__name__}），回退 headless-shell")
        return await pw.chromium.launch(headless=True, args=CHROME_ARGS)


async def main() -> int:
    t_start = time.perf_counter()
    RENDER_LOG.write_text("", encoding="utf-8")
    log("=" * 78)
    log("《经纬卷宗》EP05 肉馅行动 · 专版渲染")
    log("=" * 78)
    BUILD_DIR.mkdir(parents=True, exist_ok=True)

    sb = load_storyboard()
    scenes = sb["scenes"]
    fps = int(sb.get("fps") or 60)
    w, h = (sb.get("resolution") or [1080, 1920])[:2]

    rows = await build_audio_timeline(scenes, sb)
    write_audio_plan(rows)
    write_subtitles_v2(rows)

    bgm = pick_bgm()
    if bgm is None:
        log("[WARN] 没有找到任何配乐文件（BGM_CANDIDATES 全缺）—— 本片将只有旁白")
    plan = {
        "rows": rows,
        "total": float(rows[-1]["end"]),
        "tempo": float(rows[0].get("tempo") or 1.0),
        "bgm": str(bgm) if bgm else None,
    }

    if AUDIO_ONLY:
        log(f"[AUDIO-ONLY] 时间轴预检完成：{len(rows)} 镜 / 总长 {plan['total']:.2f}s / "
            f"语速 ×{plan['tempo']:.3f} / BGM {Path(bgm).name if bgm else '无'}")
        log("[AUDIO-ONLY] 未渲染视频（去掉 JW_AUDIO_ONLY 即跑全片）")
        return 0

    if not FINAL_VIDEO:
        allocate_final_video()

    scene_by_id = {sc["id"]: sc for sc in scenes}
    clips = []
    async with async_playwright() as pw:
        browser = await launch_gpu_browser(pw)
        page = await browser.new_page(viewport={"width": int(w), "height": int(h)},
                                      device_scale_factor=1)
        try:
            for i, row in enumerate(rows, 1):
                sid = row["id"]
                scene = scene_by_id[sid]
                setup = dict(SCENE_SETUP.get(sid) or {})
                if not setup:
                    raise RuntimeError(f"{sid} 在 SCENE_SETUP 里没有配置")
                if sid == "S01_HOOK_BODY":
                    q = dict(setup.get("query") or {})
                    q["len"] = f"{float(row['dur']):.3f}"
                    q["forensic_at"] = "0.48"
                    setup["query"] = q
                    setup["clock"] = ("sim", float(row["dur"]))
                elif sid == "S03_FORGED_IDENTITY":
                    q = dict(setup.get("query") or {})
                    q["len"] = f"{float(row['dur']):.3f}"
                    setup["query"] = q
                    setup["clock"] = ("sim", float(row["dur"]))
                elif sid == OUTRO_SCENE_ID:
                    q = dict(setup.get("query") or {})
                    cap_dur = float(row["dur"]) + OUTRO_XFADE_SEC
                    nar_local = float(row.get("narration_end", row["end"])) - float(row["start"]) + OUTRO_XFADE_SEC
                    brand_ratio = min(0.95, max(0.68, (nar_local + 0.14) / max(1.0, cap_dur)))
                    q["len"] = f"{cap_dur:.3f}"
                    q["brand_ratio"] = f"{brand_ratio:.4f}"
                    setup["query"] = q
                    setup["clock"] = ("sim", cap_dur)
                out_mp4 = BUILD_DIR / f"{sid}.mp4"
                cap_dur = float(row["dur"]) + (OUTRO_XFADE_SEC if sid == OUTRO_SCENE_ID else 0.0)

                if ONLY and not any(sid.startswith(s) or s in sid for s in ONLY):
                    if out_mp4.exists():
                        clips.append(out_mp4)
                    continue

                log(f"[{i}/{len(rows)}] {sid} · {cap_dur:.2f}s · {row['text'][:24]}…")
                if clip_ok(out_mp4, cap_dur, fps, sid):
                    log(f"  [SKIP] 已有片段时长匹配，复用 {out_mp4.name}（JW_FORCE=1 可强制重抓）")
                else:
                    await capture_scene_video(page, scene, setup, out_mp4, fps, cap_dur)
                clips.append(out_mp4)
        finally:
            await page.close()
            await browser.close()

    if ONLY:
        log(f"[ONLY] 只渲染了 {sorted(ONLY)}，未合成成片")
        return 0

    if FRAME_LIMIT > 0:
        # 探针模式：每场只抓 FRAME_LIMIT 帧（首末帧落盘到 _qa_ep05/probe），
        # 供人工核对 HUD 压字 / 海图是否加载了正确 plan / 字幕安全区，绝不合成成片。
        shots = sorted(PROBE_DIR.glob("*.jpg"))
        log(f"[PROBE] JW_FRAME_LIMIT={FRAME_LIMIT}：{len(rows)} 场各抓 "
            f"{FRAME_LIMIT} 帧，未合成成片")
        for p in shots:
            log(f"[PROBE]   {p}")
        return 0

    _assert_clip_sequence(rows, clips, fps)

    if SKIP_FINAL:
        log("[SKIP-FINAL] JW_SKIP_FINAL=1：只保留片段，不合成成片")
        return 0

    start_of = {r["id"]: float(r["start"]) for r in rows}
    dip_times = [start_of[sid] for sid in DIP_SCENE_IDS if sid in start_of]
    out = concat_and_burn_subs(clips, fps, plan, rows, scenes, dip_times)

    log("=" * 78)
    log(f"完成 · {out}（{probe_duration_sec(out):.2f}s）· 总耗时 "
        f"{(time.perf_counter() - t_start) / 60:.1f} 分钟")
    log("=" * 78)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except KeyboardInterrupt:
        log("[ABORT] 用户中断")
        sys.exit(130)
    except Exception as exc:
        log(f"[FAIL] {type(exc).__name__}: {exc}")
        raise
