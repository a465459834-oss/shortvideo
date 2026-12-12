#!/usr/bin/env python3
"""
《经纬卷宗》EP04 亚速尔计划（Project Azorian）专版渲染组装脚本
================================================================
输出：1080x1920 / 60fps / ≥95s / Obsidian & Amber 暗黑电影级成片。
      （片尾 S07 不再有下期预告卡，改用一镜琥珀色地图飞线：K-129 打捞坐标 -> 珍珠港封存地，
        只留 9s 结语，总长落在 ~96s；前六镜的场次时长与旁白节奏不变
        —— 见 build_audio_timeline 与 OUTRO_TEXT_WINDOW_SEC。）

渲染契约（全部页面均确定性逐帧驱动，不依赖真实时间）：
  · sim_abyss_profile.html / sim_claw_load_chart.html -> window.__film.seek(t)
  · sim_k129_museum.html                             -> window.__film.seek(t) + #hud-callouts 投影
  · sim_glomar_blueprint.html / sim_azorian_dossier.html -> window.__film.seek(t)
  · iso_moonpool_gimbal.html                         -> window.setIsoTime(t)
  · map_3d_cinema.html                               -> window.__CINEMA_CAM__.setShotFrame(i,p,t)
                                                       （S02 北太平洋 SOSUS / S07 珍珠港飞线，各一张 plan）
  · map_deduction_v2.html                            -> window.__MAP_ENGINE__.goTo(i) + waitTilesReady()
                                                       （EP04 已不再使用：预告卡整段删除）

音频契约（2024 修复：成片必须带旁白）：
  · 每场旁白优先取 03_episodes/ep04_project_azorian/audio/ 下手动录音；
    缺失时用 edge-tts 合成到 audio/tts_v2/ 并缓存；再退回 _azorian_build/tts_norm 旧轨。
  · 按真实配音时长重新分配 7 场时长（总长仍为 95s），而不是让 5s/15s 的旧窗口截断旁白。
  · 终版 FFmpeg：每路 adelay 到场景起点 + atempo 统一语速 + amix(normalize=0) + BGM 低音量，
    输出 AAC 192k；任何一场缺配音直接 RuntimeError，绝不产出无声成片。
  · 预检：JW_AUDIO_ONLY=1 python scripts/10_assemble_ep04_azorian.py（只生成/测量音频）
  · 文案改动后的 TTS 失效：缓存旁边写 <tts_v2/NN_Sxx.mp3>.json 记录 text/voice/rate/pitch
    的 sha1；分镜里给某场标 "force_tts": true 则强制重合成该场（S07 改写成珍珠港结语就是这条路），
    其余场次继续复用现有缓存 —— 保证“只重生成 S07 这一镜的配音”。

抓帧通道（关键性能 / 正确性约定）：
  · 所有页面统一 DOM 注入 HUD 叠加层 + page.screenshot(type="jpeg") 抓帧。
    CDP 截图抓的是合成器表面，WebGL canvas 内容正确；实测 ~60-100 ms/帧。
  · 不要回退到 JS 内 canvas.drawImage / readPixels / toDataURL：
    WebGL 上下文是 preserveDrawingBuffer:false，非合成帧内读取会把主线程挂死
    （表现为 evaluate 永不返回），且全分辨率 toDataURL JPEG 约 2 s/帧。
  · 叠加层 id = jw-cinema-overlay（不能含 "hud"，否则被 dark_cinema_override.css 命中）。

实拍底片合成（v4 重做：overlay 透明 UI 层，彻底告别洋红偏色）：
  · S01/S05/S06 叠 Google Flow 出品的 9:16 实拍底片（船体 / 深海机械爪 / 档案），
    素材在 data/episodes/ep04_project_azorian/ 下，可能是 xxx.mp4.mp4 重复扩展名，
    ensure_bg_assets() 会自动归一化成 glomar_ship_bg.mp4 / abyss_claw_bg.mp4 /
    cia_dossier_bg.mp4（标准副本，幂等）。
  · 每段底片在七镜里只出现一次，且 S01/S05 走"单向极慢速一镜到底"（mode=oneshot）：
    S01 = 船体（倍率自动 = 本场时长 / 素材原长 ≈ 2.7x，格洛玛号由远及近只来一遍，绝不倒放、
    绝不重播第二遍）、S05 = 机械爪（同样单向到底，机械爪一路下潜贯穿整段，绝不重复）、
    S06 = 档案（0.75x ping-pong；档案卡片没有方向性，正反交替正好无缝循环）。
    S04 改为纯蓝图页直出，不再重复船体素材。
  · 合成：底片先按 bg.grade 统一影调（去饱和/压暗/对比/冷青偏移），再压一层暗黑遮罩
    （0x0B0F17@veil + vignette）；页面 UI 用 **overlay** 叠到上层 —— 严禁再用
    `blend=all_mode=screen|lighten`：
      screen 是逐通道相加 1-(1-a)(1-b)，页面里的琥珀 + 朱砂辉光会同时抬高 R/B 通道，
      底片本身又是冷青蓝底，两者相加 = 整屏荧光洋红（EP04 v3 的 S04/S05 事故）。
      overlay 是"按 alpha 替换"，只要 alpha 正确，UI 的红色永远不会被加到视频的蓝色上。
  · JPEG 截图没有 alpha 通道，所以 alpha 靠颜色通道搬出来：
      [0:v] format=rgb24 -> colorlevels(rimin/gimin/bimin=BG_KNEE) 把页面纯黑底压成 0
            -> format=rgba -> colorchannelmixer(ar/ag/ab = 亮度权重 × BG_UI_ALPHA_GAIN, aa=0)
      即 alpha = 1.5 × luma：纯黑=完全透明，白/琥珀/青色文字≈不透明，深灰卡片≈半透明玻璃，
      于是卡片/文字像“透明中文数据浮窗”浮在实拍画面上，且视频保持原生冷青黑 + 暖琥珀。
  · 页面侧配合：?video=1 给页面加 html.video-mode（#stage 透明 + 隐藏整屏装饰层，只留数据层），
    prepare_page() 再兜底注入 html,body{#000} + #stage{transparent}，避免页面自带实心底色盖死底片。
  · S04 -> S05 接缝处 0.5s 深海暗场过渡（fadeblack：0.25s 出黑 + 0.25s 入黑）。
    实现方式是在**同一条视频流上串联两个 fade**（out@cut-0.25s + in@cut），帧数与时间戳
    完全不变，因此旁白/字幕时间轴零漂移。
    ⚠ 但**两个 fade 都必须带 enable 时间线**，否则整条流会被压成纯黑：
        fade 滤镜在"自己的时间窗之外"是**填黑**而不是直通 —— fade=t=in 会把 st 之前的
        所有帧刷黑，fade=t=out 会把 st+d 之后的所有帧刷黑。于是
          fade=out:st=57.37:d=0.25, fade=in:st=57.62:d=0.25
        等价于"0~57.62s 全黑（in 的前置黑）+ 57.62~105s 全黑（out 的后置黑）"
        = 整条成片纯黑（EP04 v3 的事故：时长 105.00s、音轨完整、无任何报错，
        但 video_subbed.mp4 只有 0.51MB，全是黑帧）。
      正确写法是给两个 fade 各自加时间线开关，窗口外直通：
          fade=out:st=T-0.25:d=0.25:enable='between(t,T-0.25,T)'
          fade=in :st=T     :d=0.25:enable='between(t,T,T+0.25)'
        （fade 声明了 AVFILTER_FLAG_SUPPORT_TIMELINE_GENERIC，enable 被关掉时帧原样透传；
          实测 lavfi testsrc 3s：不带 enable 整段 black_start:0 → black_end:2.97，
          带 enable 只有暗场中心 0.1s 判黑，与设计一致。）
    ⚠ 另外两种写法也已废弃：xfade 会吃掉 0.5s 重叠；split -> 两侧 fade -> concat 虽然名义
    上守恒，但实测会把 102.10s 的合流截成 47.30s（v2 成片 S04/S05 整镜消失、被 -shortest
    硬切成 47s 的直接原因）。
  · 黑屏兜底闸（assert_frames_visible）：每镜片段、合流、烧字幕、终版封装四道关都抽帧
    算平均亮度（ffmpeg 解一帧 rawvideo 灰度）。上述"整片纯黑但时长/音轨全对"的故障
    只能靠亮度采样发现 —— 时长断言、流映射断言全都拦不住它。

成片命名（永不覆盖）：
  · 每次运行开始时 allocate_final_video() 扫描 output/ 里已有的
    ep04_project_azorian_v*.mp4，取最大版本号 +1，例如 v2_cinema 存在 -> 本次输出 v3。
  · 版本号只取决于"什么时候跑"，与分镜/文案无关；同名已存在就继续 +1，绝不覆盖旧版。

  · 七镜合流（_concat_clips）用 filter 级 concat + 统一重采样（fps / setsar / yuv420p），
    不再用 `-f concat -c copy`：stream copy 的 concat 在各镜头 SPS/时间基不完全一致时会
    静默丢段，表现同样是"成片比配音短"。合流后立刻断言总时长 = 七段时长之和。

字幕烧录：
  · 先 SRT -> ASS（显式 PlayResX/Y = 1080x1920），再 ass= 烧录。
    FontSize 52（libass 实测字高 ≈43px，落在 42~46px 区间）、MarginV 470 —— 字幕底边
    y≈1436，即距画面底部约 24.5%，对齐 PROJECT_RULES 的 "bottom: 24.5%" 锚点。
  · 这个落点同时避开了顶部标题栏 / 顶部 HUD 与画面中部的 3D 锚点指示牌（铭牌上限 y≈1060）；
    S01/S02 的遥测仪、S07 的事件卡、S04 图纸页脚都相应上移，字幕带（y≈1330~1440）零遮挡。
  · 3D 锚点指示牌（#hud-callouts）由 storyboard 的 scene.callouts 经 add_init_script 注入，
    页面用 vector.project(camera) 每帧投影锚点并画 45° 折线；详见 sim_k129_museum.html。
  · 中文长句必须手工断行（_wrap_cjk）：libass 只在空格/西文词边界换行，
    无空格中文会铺成一整行溢出画面。
  · 一条字幕最多 2 行（srt_to_ass 里的 _chunk_cue）：超过 2 行就把该条按"行"切成多段
    顺序播放，时间按显示宽度比例切分、首尾严格对接原条目的起止点。竖屏 1080x1920 上
    3~4 行会从字幕带一直压到画面中心（S01 那条 70 字钩子句就是 4 行大字糊在 5K 标尺、
    「超深渊带 / HADAL」和「K-129 · GOLF-II」目标框上的）。
  · 单镜可以覆盖字幕底边：SCENE_SETUP[id]["sub_margin_v"]。S01 剖面图的刻度行一直铺到
    y≈1336，字幕带必须下沉到 bottom:14%（MarginV=269 -> 底边 y≈1651）才不压住
    HADAL / K-129 框；其余镜头仍用 Style 里的 MarginV=470（bottom:24.5%）。
  · 不要回退到 subtitles='*.srt':force_style：纯 SRT 会被 libass 按默认 384x288
    虚拟画布换算，FontSize/MarginV 放大 6.67 倍 —— 之前"字幕糊在画面上沿"就是这个原因。

用法：
  python scripts/10_assemble_ep04_azorian.py                   # 全片渲染（自动递增版本号）
  JW_FRAME_LIMIT=3 python scripts/10_assemble_ep04_azorian.py   # 每场只抓 3 帧（探针）

成片命名：每次运行都会扫 output/ 里已有的 ep04_project_azorian_v*.mp4，
取最大版本号 +1（v2_cinema 在 -> 本次出 ep04_project_azorian_v3.mp4），
运行一开始就把完整输出路径打印到控制台，**永不覆盖旧版本**。
"""
import asyncio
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
EP_DIR = ROOT / "03_episodes" / "ep04_project_azorian"
DATA_DIR = ROOT / "data" / "episodes" / "ep04_project_azorian"
STORYBOARD_PATH = EP_DIR / "storyboard.json"
SUBTITLE_PATH = EP_DIR / "subtitles_v2.srt"

# ---------------------------------------------------------------------------
# 旁白 / 配乐（终版混音的唯一真源）
#   优先级：audio/narration.json 指定文件 > audio/<SCENE_ID>.wav|mp3 > audio/tts_v2 缓存
#           > edge-tts 现合成 > _azorian_build/tts_norm 旧配音（仅紧急兜底）
#   任何一场既没有可用配音、兜底也找不到时直接抛错 —— 绝不允许静音成片。
# ---------------------------------------------------------------------------
VOICE_DIR = EP_DIR / "audio"
TTS_CACHE_DIR = VOICE_DIR / "tts_v2"
OLD_TTS_DIR = DATA_DIR / "_azorian_build" / "tts_norm"
BGM_CANDIDATES = [
    DATA_DIR / "_azorian_build" / "ep04_pure_bgm_leveled.wav",
    DATA_DIR / "_azorian_build" / "ep04_bgm_and_sfx.wav",
]
DEFAULT_VOICE = "zh-CN-YunjianNeural"
DEFAULT_RATE = "+22%"
DEFAULT_PITCH = "-3Hz"
VOICE_LEAD = 0.18          # 每场开口前的呼吸
VOICE_TAIL = 0.22          # 每场收声后的余韵
TARGET_DURATION_FALLBACK = 95.0
# S07 按自然语速收尾，不再参与“压进目标时长”的匀时长运算；这里给片尾自然时长一个上限，超出只警告不截断
OUTRO_SCENE_ID = "S07_SERIES_OUTRO"
# 片尾字幕窗口：S07 只留一句约 9.0s 的封存结语（珍珠港），字幕文件里片尾段也按 9.0s 写的
# （85.400 -> 94.400），make_time_warp 用这个窗口把片尾字幕线性映射到真实的 [S07.start, S07.end]
OUTRO_TEXT_WINDOW_SEC = 9.0
# 片尾静置：飞线落到珍珠港、坐标框弹出后，配音收声再多停这么多秒（BGM 最后 2s 同步淡出），
# 让"绝密封存"这张落点画面有足够呼吸，同时把成片总长稳在 ~96s：
#   85.40(S07 起点) + 0.18(呼吸) + 8.90(旁白) + 0.35(余韵) + 0.60(静置) ≈ 95.4s
OUTRO_TAIL_HOLD = 0.6

# ---------------------------------------------------------------------------
# 实拍底片（Google Flow 9:16 素材）：S01 船体 / S05 深海机械爪 / S06 档案卡片
#   素材目录里可能是 xxx.mp4.mp4（重复扩展名），ensure_bg_assets() 归一化成标准名。
# ---------------------------------------------------------------------------
BG_STANDARD_NAMES = ("glomar_ship_bg.mp4", "abyss_claw_bg.mp4", "cia_dossier_bg.mp4")
BG_DIRNAME = "bg"            # BUILD_DIR/bg 下的中间片段（单向慢放 / 往返 / 交叉淡化）
BG_REVERSE_FPS = 24          # reverse 滤镜要把整段塞进内存，按素材原生 24fps 处理
BG_KNEE = 0.045              # 页面纯黑底(<4.5% 亮度)压成 0 —— overlay 下 alpha=亮度, 0 = 透明
BG_VEIL_COLOR = "0x0B0F17"   # 暗黑渐变遮罩底色（与暗黑电影调色板一致）
# 截图没有 alpha：alpha = luma × 该增益（colorchannelmixer 把 RGB 亮度搬进 A 通道）。
# 1.5 让白/琥珀/青色文字接近不透明，深灰卡片保留半透明玻璃感（详见 capture_scene_video）。
BG_UI_ALPHA_GAIN = 1.5
BG_FADE_SEC = 0.5            # S04 -> S05 深海暗场过渡总时长（0.25 出黑 + 0.25 入黑）
SCENE_VOICE_FALLBACK = {
    "S01_HOOK_CLAW": "01_b01_claw_hook.wav",
    "S02_SOSUS_MAP": "03_b03_sosus_halibut.wav",
    "S03_K129_CUTAWAY": "04_b04_k129_cutaway.wav",
    "S04_GIMBAL_ENGINEERING": "06_b06_gimbal_engineering.wav",
    "S05_CLAW_FRACTURE": "07_b07_fracture_climax.wav",
    "S06_GLOMAR_RESPONSE": "09_b09_glomar_response.wav",
    # S07 旧片尾（1943 肉馅行动预告）录音已随预告卡一起作废：文案改成珍珠港封存收尾后，
    # 任何回退到旧 wav 都会让人听到下期剧透，所以这里直接留空 —— S07 必须由 TTS 重生成
    # （storyboard 里已标 force_tts: true；合成失败会中止而不是静默用旧音频）。
    "S07_SERIES_OUTRO": "",
}

BUILD_SUFFIX = os.environ.get("JW_BUILD_SUFFIX", "")
BUILD_DIR = ROOT / "output" / f"ep04_azorian_build{BUILD_SUFFIX}"
OUTPUT_DIR = ROOT / "output"
# 成片文件名前缀：版本号由 allocate_final_video() 在每次运行开始时自动取
# output/ 里已有 ep04_project_azorian_v*.mp4 的最大版本号 +1，绝不覆盖旧版本。
#   ep04_project_azorian_v2_cinema.mp4 存在  ->  本次输出 ep04_project_azorian_v3.mp4
FINAL_VIDEO_PREFIX = "ep04_project_azorian_v"
FINAL_VIDEO = None            # 运行时由 allocate_final_video() 锁定本次的成片路径
_FINAL_VERSION_RE = re.compile(rf"^{re.escape(FINAL_VIDEO_PREFIX)}(\d+)")
PROBE_DIR = PROJ / "_qa_ep04" / "probe"
RENDER_LOG = PROJ / f"_render_log{BUILD_SUFFIX}.txt"

FRAME_LIMIT = int(os.environ.get("JW_FRAME_LIMIT", "0"))   # 0 = 全片
# JW_ONLY=S01,S05 只渲染指定场景（探针/单镜检查用，绝不产出成片）
ONLY = {s.strip() for s in os.environ.get("JW_ONLY", "").replace(" ", ",").split(",") if s.strip()}
FORCE = os.environ.get("JW_FORCE", "") == "1"
SKIP_FINAL = os.environ.get("JW_SKIP_FINAL", "") == "1"
# JW_AUDIO_ONLY=1 只生成/测量旁白并写出 audio_plan.json，不启动浏览器、不渲染视频
AUDIO_ONLY = os.environ.get("JW_AUDIO_ONLY", "") == "1"

# ANGLE/D3D11 = 本机 Intel Iris Xe 上最快的 WebGL 通道；allow-file-access 让 ?plan=/?data= 的
# file:// fetch 可用（否则页面会静默回退到内置演示数据 = 佩尼厄湖，内容就错了）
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
# headless-shell 下这两个开关会让 requestAnimationFrame 停摆，页面里的 waitRendered / rAF 轮询永远不返回。

# ---------------------------------------------------------------------------
# 每场镜头的确定性时钟（不写进 storyboard.json，保持分镜文件干净）
#   ("film", f0, f1)  = 把本场时长线性映射到页面影片的 [f0, f1] 秒
#   ("cinema", total) = 按 plan 里 shots 的 duration_sec 累加推进
#   ("iso", total)    = setIsoTime 直接吃本场秒数
#   ("nodes", total)  = 按 episode 节点 duration(ms) 推进
# S03/S05 为三维 lab 页面（三维剖面 / 机械爪），走各自页面里的确定性 film 时钟；
# S04/S06 为自建 2D 页面（sim_glomar_blueprint / sim_azorian_dossier），
# 各自实现 window.__film = {ready, len, loaded(), seek(t)}，len 是页面影片时长；
# 因此 clock 写 ("film", 0.0, 页面 len)，音频重排后按本场时长线性压缩/拉伸。
# 注：三维页面里 storyboard 的 callouts 用"本场旁白秒数"配，页内按 ct/sd 换算。
# ---------------------------------------------------------------------------
# S01/S02 使用同一张太平洋海图会连续 18s 重复同一画面；S01 改为 5000m 垂直深度剖面 +
# 声呐脉冲（sim_abyss_profile.html），S02 保留太平洋 SOSUS 海图，两场视觉彻底分开。
SCENE_SETUP = {
    # S01：首帧视觉钩子 —— Google Flow 的"格洛玛探索者号船体"实拍底片（满屏定场）+ 5000m 深渊剖面 HUD 浮层
    #      （无 3D 模型）。页面 sim_abyss_profile.html 带 ?video=1 进入 video-mode：舞台透明、
    #      网格/光柱/深海底色/暗角全关，只留垂直深度标尺、0 -> 5,010 M 计数、右侧遥测与
    #      TARGET LOCK 框；这些亮部经 overlay(alpha=亮度) 半透明浮在底片上 —— 开场第一秒
    #      就是"船已就位、钻杆正往 5 公里深处下潜"的第一幕定场镜，而不是一张静态海报。
    #      底片走"单向极慢速一镜到底"（mode=oneshot）：素材原长约 4s、本场旁白约 11s，
    #      build_bg_clip 自动算出 pts_scale = 本场时长 / 素材原长 ≈ 2.7x 慢放，并用
    #      minterpolate=fps=24:mi_mode=blend 补帧 —— 格洛玛号从第 0 秒到最后一秒只朝一个
    #      方向由远及近驶来：绝不倒放、绝不重播第二遍、也绝不做往返拼接。
    #      ⚠ S04 已改成纯蓝图页，不再重复这段船体素材 ——
    #      七镜里每段实拍底片只出现一次（S01 船 / S05 爪 / S06 档案）。
    "S01_HOOK_CLAW": {
        "kind": "lab",
        "clock": ("film", 0.0, 12.0),
        "query": {"film": "1"},
        # 页面自带页眉（ABYSS PROFILE / 坐标 / 深度），再叠 HUD 会互相压字
        "hide_hud": True,
        # 字幕带下沉：剖面图的刻度行一路铺到 y≈1222（K-129 · GOLF-II 目标框）、
        # y≈1321（5K 主刻度）、y≈1336（超深渊带 / HADAL）——24.5% 的字幕底边
        # （y≈1436）正好横在这些数据上，所以本镜单独把字幕底边压到 bottom:14%
        # （MarginV=269 -> 底边 y≈1651）。页面里的 .timeline 同步上提到 y≈1478，
        # 给单行字幕留出净空（见 sim_abyss_profile.html）。
        "sub_margin_v": 269,
        "bg": {
            # 不写 speed：单向慢放倍率由 build_bg_clip 按"本场时长 / 素材原长"实时算，
            # 旁白时长一变（重新配音）倍率自动跟着变，永远不会出现"素材播完了还得再来一遍"。
            "file": "glomar_ship_bg.mp4", "mode": "oneshot", "tail": 0.6,
            "veil": 0.46,
            # 海面/天空本身偏亮：压 18% 亮度 + 提对比 + 冷青偏移，既让标尺与 HUD 读数压得住，
            # 又保留船体金属与海面反光的层次（不能压成一团黑）
            "grade": {"sat": 0.90, "gain": 0.82, "contrast": 1.09,
                      "cool": (0.96, 1.00, 1.06)},
        },
    },
    "S02_SOSUS_MAP": {
        "kind": "cinema",
        "clock": ("cinema", 15.0),
        "query": {
            "plan": (DATA_DIR / "pacific_k129_plan.json"), "aspect": "9:16", "render": "1",
            # tone=bright（新增）：页内把暗黑遮罩/暗角压到最轻、底图轻微提亮对比，
            # 让太平洋海沟等高线在坐标放大时仍然读得出来（见 map_3d_cinema.html）
            "tone": "bright",
        },
        # 海图页自带左上角 brand，且 S01 已用独立剖面页，这里不再叠顶部 HUD
        "hide_hud": True,
    },
    "S03_K129_CUTAWAY": {
        "kind": "lab", "clock": ("film", 0.0, 8.5), "query": {"film": "1"},
    },
    # S04：纯页面直出（不叠实拍底片）—— 暗黑工程蓝图（页面自带 #080A0F 底 + 冷青网格）+ 船底月池剖面，
    #      右侧 3 张依次高亮的琥珀指标卡（60,000吨 / 5,000米 / 3.5亿美元）。
    #      为什么不再压船体底片：S01 已经把"格洛玛探索者号"实拍用作开场定场镜，同一段船体
    #      素材再出现一次会让两镜撞脸；这一镜要讲清的是"工程怎么造出来的"，纯蓝图页的
    #      剖线与数据卡片比实拍更清楚，也让七镜的画面语言彻底不重复。
    #      ⚠ 本镜曾经的洋红事故（blend=screen + 海面高光 + 琥珀卡片）随底片一并消失；
    #      若以后再加底片，仍必须走 overlay(alpha=亮度)，严禁 screen/lighten。
    "S04_GIMBAL_ENGINEERING": {
        "kind": "lab", "clock": ("film", 0.0, 20.0), "query": {"film": "1"},
    },
    # S05：改用同目录 sim_claw_load_chart.html 的 2D 载荷曲线（去 3D 模型 / 去锚点牌），
    #      断裂点按旁白重排到 12.9s 场次内，载荷冲顶 -> 三爪断裂 -> 载荷骤降。
    #      底片“深海机械爪”同样走单向极慢速一镜到底（mode=oneshot，倍率自动 = 本场时长 /
    #      素材原长）：从第一帧一路潜到最后一帧，绝不倒放、绝不把同一段播第二遍，
    #      机械爪始终朝下，正好承接 3,000M 处的断裂警报。
    #      v3 洋红的另一半就在这里（screen + 朱砂辉光 .glow-r + 冷青底片），v4 一并改 overlay。
    "S05_CLAW_FRACTURE": {
        "kind": "lab", "clock": ("film", 0.0, 13.0), "query": {"film": "1"},
        "bg": {
            "file": "abyss_claw_bg.mp4", "mode": "oneshot", "tail": 0.6,
            "veil": 0.44,
            "grade": {"sat": 0.92, "gain": 0.85, "contrast": 1.08,
                      "cool": (0.97, 1.01, 1.06)},
        },
    },
    # S06：删掉重复的潜艇受压模型 -> 历史档案卡片 + 荧光笔批注
    #      底片“解密的档案胶片”0.75x 慢放 + 往返循环；veil 0.50，突出荧光笔批注。
    #      ⚠ 洋红事故复盘：根因不是底片偏暖，而是 blend=screen 把页面里的琥珀(.glow-a)/
    #      青(.glow-b/.archive) 与底片的冷青蓝逐通道相加，R/B 同时冲顶 -> 整屏品红。
    #      v4 已删掉 blend 一律走 overlay(alpha=亮度)；底片侧只保留"统一影调"：
    #      去饱和 + 压暗 15% + 提对比 + 冷青偏移 + 单通道高光封顶(colorlevels)，
    #      把画面锁在 #0B0F17 深青灰基调里，档案胶片感还在但不再发紫。
    #      改 grade/veil 会自动让该镜重抓（见 _bg_signature 的 .bgkey 指纹）。
    "S06_GLOMAR_RESPONSE": {
        "kind": "lab", "clock": ("film", 0.0, 14.0), "query": {"film": "1"},
        "bg": {
            "file": "cia_dossier_bg.mp4", "speed": 0.75, "mode": "pingpong",
            "veil": 0.50,
            "grade": {"sat": 0.40, "gain": 0.85, "contrast": 1.06,
                      "cool": (0.90, 0.99, 1.12), "cap": (0.52, 0.58, 0.64)},
        },
    },
    # S07：彻底删掉 EP.05 预告卡（连同回顾列表 / 下期剧透），回到"经典地图飞线收尾"——
    #      复用 S02 的 3D 海图引擎（map_3d_cinema.html）：镜头从 K-129 打捞坐标
    #      （40.07°N 179.93°W）拉起，拖出一条发光琥珀色高空飞线掠过北太平洋，
    #      锁定夏威夷珍珠港（21.35°N 157.95°W）绝密海军基地，落点弹出
    #      CLASSIFIED ARCHIVE // PEARL HARBOR 战术坐标框，停在封存画面上收声。
    #      plan = pearl_harbor_outro_plan.json（两镜共 9.2s：拉起 + 跨洋锁定），
    #      page 侧 hide_hud=true，顶部标题仍由本脚本的 HUD 层叠上去（storyboard 里那份）。
    "S07_SERIES_OUTRO": {
        "kind": "cinema",
        "clock": ("cinema", 9.2),
        "query": {
            "plan": (DATA_DIR / "pearl_harbor_outro_plan.json"),
            "aspect": "9:16", "render": "1",
        },
    },
}


# 分镜顺序硬约束：七镜必须齐全且按此顺序（缺镜 / 乱序一律中止，不产出残缺成片）
CANONICAL_SCENE_ORDER = [
    "S01_HOOK_CLAW",
    "S02_SOSUS_MAP",
    "S03_K129_CUTAWAY",
    "S04_GIMBAL_ENGINEERING",
    "S05_CLAW_FRACTURE",
    "S06_GLOMAR_RESPONSE",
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

# ---------------------------------------------------------------------------
# 旁白生成 / 真实时长测量 / 场次重排
# ---------------------------------------------------------------------------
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
    """扫描 output/ 已有成片，取最大版本号 +1 作为本次输出路径（永不覆盖旧版）。

    只按文件名前缀里的版本号比较，后缀不参与解析：
      ep04_project_azorian_v1.mp4 / _v2_cinema.mp4 / _v2.mp4  ->  本次 v3
    目标文件若已存在（并发/重跑）继续 +1，保证"任何一次渲染都不会写进旧文件"。
    """
    global FINAL_VIDEO
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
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
#   EP04 v3 的"105s 全黑成片"时长、音轨、流映射全对，只有画面是黑的 —— 任何
#   时间轴/映射断言都拦不住。这里用 ffmpeg 解一帧 rawvideo 灰度（不落盘、不编码）
#   直接算平均亮度，作为每一道合成关卡的守卫。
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
    纯黑帧在 1080x1920 的 H.264 上平均亮度约 0~2（暗角/量化噪声），暗黑电影镜头通常 >20，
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
# 实拍底片：素材归一化 + 慢放 / 往返 / 交叉淡化循环
# ---------------------------------------------------------------------------
def ensure_bg_assets() -> dict:
    """把 data/episodes/ep04_project_azorian/ 下重复扩展名的素材归一化成标准名。

    目录里经常是 `glomar_ship_bg.mp4.mp4`（导出时多打了一层扩展名），而分镜/脚本里
    统一按标准名引用。这里做幂等的“标准副本”：已存在就跳过；不存在就复制
    xxx.mp4.mp4；再不行按前缀模糊匹配（xxx*.mp4）。返回 {标准名: 路径}。
    """
    found = {}
    for name in BG_STANDARD_NAMES:
        dst = DATA_DIR / name
        if not dst.exists():
            stem = Path(name).stem
            cands = sorted(p for p in DATA_DIR.glob(f"{stem}*.mp4") if p.is_file())
            exact = next((p for p in cands if p.name == f"{name}.mp4"), None)
            src = exact or (cands[0] if cands else None)
            if src is None:
                log(f"[BG][WARN] 缺少实拍素材 {name}（也找不到 {stem}*.mp4），该镜将退回纯 UI")
                continue
            shutil.copy2(src, dst)
            log(f"[BG] 归一化素材 {src.name} -> {name}（{dst.stat().st_size / 1048576:.1f} MB）")
        found[name] = dst
    return found


def _bg_grade_chain(grade: dict) -> str:
    """把底片调色配置编译成 ffmpeg 滤镜串（空配置返回空串）。

    只做「统一影调」这一件事：去饱和 + 压暗 + 提对比 + 冷青灰偏移 + 高光封顶，让底片稳稳落在
    #0B0F17 冷青黑 + 暖琥珀的频道色域里，不再靠 blend 去压偏色。参数全部可缺省：

      sat      0~1，亮度混合系数（0.32 = 只保留 32% 原色，其余按 0.2126/0.7152/0.0722 回流）
      gain     整体增益（<1 压暗，约 0.85 = 压暗 15%）
      contrast eq 对比度（1.06~1.10，压暗后把细节拉回来，避免一压就死黑）
      cool     (r, g, b) 通道权重，往 #0B0F17 深青灰方向偏
      cap      (r, g, b) 单通道输出上限（colorlevels 的 romax/gomax/bomax）—— 硬性封顶，
               底片再亮也到不了"洋红高光"

    实现用 colorchannelmixer（RGB 专用，行列即通道增益）+ colorlevels（RGB 专用的
    输入/输出电平）+ eq（对比度）。这些滤镜都只在 RGB 下工作，调用方负责先 format=rgb24。
    """
    if not grade:
        return ""
    sat = max(0.0, min(1.0, float(grade.get("sat", 1.0))))
    gain = max(0.0, min(4.0, float(grade.get("gain", 1.0))))
    contrast = max(0.2, min(3.0, float(grade.get("contrast", 1.0) or 1.0)))
    cool = [float(v) for v in (grade.get("cool") or (1.0, 1.0, 1.0))]
    if len(cool) != 3:
        cool = [1.0, 1.0, 1.0]
    # 去饱和矩阵：out_i = sat * in_i + (1 - sat) * luma(in)，再叠每通道的 cool / gain 权重
    luma = (0.2126, 0.7152, 0.0722)
    rows = []
    for i, k in enumerate(cool):
        w = [sat * (1.0 if i == j else 0.0) + (1.0 - sat) * luma[j] for j in range(3)]
        rows.append([max(-2.0, min(2.0, v * k * gain)) for v in w])
    chain = ""
    if abs(contrast - 1.0) > 1e-3:
        chain += f",eq=contrast={contrast:.3f}:saturation=1.0"
    chain += (
        ",colorchannelmixer="
        f"rr={rows[0][0]:.4f}:rg={rows[0][1]:.4f}:rb={rows[0][2]:.4f}:"
        f"gr={rows[1][0]:.4f}:gg={rows[1][1]:.4f}:gb={rows[1][2]:.4f}:"
        f"br={rows[2][0]:.4f}:bg={rows[2][1]:.4f}:bb={rows[2][2]:.4f}"
    )
    cap = grade.get("cap")
    if cap:
        cap = [max(0.05, min(1.0, float(v))) for v in cap]
        chain += f",colorlevels=romax={cap[0]:.4f}:gomax={cap[1]:.4f}:bomax={cap[2]:.4f}"
    return chain


def _bg_signature(setup: dict) -> str:
    """底片合成参数指纹：veil / grade / 合成方式 / 暗部膝点 任何一项变了，这一镜就该重抓。

    片段复用靠 clip_ok()，它只看片段时长和"页面源文件 mtime"—— 而调色参数写在脚本里，
    页面 mtime 不会变（S06 的洋红修复就是这样：不重抓就会静默复用旧片段，色偏永远修不掉）。
    指纹写到片段旁边的 <clip>.bgkey，比对不一致就强制重抓。
    切到 overlay 后 blend 字段已废弃，改用固定的 compose 标记 + alpha 增益进指纹，
    保证旧 screen 片段（v3 遗留）一定被判为"不一致"。
    """
    bgcfg = setup.get("bg") or {}
    payload = {
        "compose": "overlay-luma",
        "alpha_gain": BG_UI_ALPHA_GAIN,
        "mode": bgcfg.get("mode"),          # oneshot -> pingpong 之类的节奏变更也必须重抓
        "tail": bgcfg.get("tail"),
        "veil": bgcfg.get("veil"),
        "grade": bgcfg.get("grade"),
        "knee": BG_KNEE,
        "veil_color": BG_VEIL_COLOR,
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def _bg_key_changed(clip: Path, setup: dict) -> bool:
    """片段旁的 .bgkey 与当前调色配置是否不一致（不一致 = 该镜必须重抓）。

    老版本片段没有 .bgkey 文件，一律视为"不一致"，让第一轮渲染把旧色偏清掉。
    """
    key_file = clip.with_suffix(".bgkey")
    old = key_file.read_text(encoding="utf-8").strip() if key_file.exists() else ""
    return old != _bg_signature(setup)


def build_bg_clip(cfg: dict, duration: float, tag: str) -> Path:
    """生成一镜用的实拍底片（长度 ≥ 本场时长；内部 24fps 处理，最后升到 60fps）。

    cfg["mode"]   oneshot   = 单向极慢速一镜到底（S01 船体 / S05 机械爪）：素材只播一遍、
                              方向永不反转；慢放倍率 = 本场时长 / 素材原长（代码算，不手填），
                              再用 minterpolate 补帧成连续慢动作。
    cfg["speed"]  （仅 pingpong/crossfade 用）播放速度（0.75 = 放慢；setpts=PTS/speed 拉长 PTS）
    cfg["mode"]   pingpong  = 正向 + 反向拼成一段，首尾同帧 -> 循环无缝（S06 档案）
                  crossfade = 只单向慢放，多份之间做 1.0s xfade 交叉淡化（保留给将来要循环的镜头）
    cfg["tail"]   oneshot 的尾垫秒数（默认 0.6）：比本场时长多一点点，末帧才不会被
                  overlay 的 shortest=1 提前截掉。
    """
    src = Path(cfg["path"])
    bg_root = BUILD_DIR / BG_DIRNAME
    bg_root.mkdir(parents=True, exist_ok=True)
    mode = str(cfg.get("mode") or "pingpong")
    speed = min(4.0, max(0.2, float(cfg.get("speed") or 1.0)))
    want = float(duration) + 1.2

    # 0) 单向极慢速一镜到底（S01/S05）：D0 = 素材原长、D1 = 本场时长，k = D1 / D0。
    #    一次 setpts 把整段拉到刚好的长度 —— 没有 reverse、没有 concat、没有 stream_loop，
    #    物理上不可能"倒放"，也不可能把同一段素材播第二遍。
    #    ⚠ setpts 方向（v6 修的就是这里）：k > 1 是"拉长"（慢放），必须写 PTS*k。
    #      写成 PTS/k 会变成 k 倍快放：4.01s 素材被压成 1.33s，下游 overlay 的
    #      shortest=1 于是在 1.33s 就收尾、ffmpeg 正常退出（rc=0），帧流写到一半才
    #      抛 BrokenPipeError —— 症状离病因很远。pingpong 分支的 speed < 1 才是 PTS/speed。
    if mode == "oneshot":
        src_len = probe_duration_sec(src)
        if src_len < 0.3:
            raise RuntimeError(f"底片素材时长异常（{src} = {src_len:.2f}s）")
        span = float(duration) + float(cfg.get("tail") or 0.6)
        scale = max(1.0, min(8.0, span / src_len))
        dst = bg_root / f"{tag}_one_x{scale:.2f}.mp4"
        if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
            got = probe_duration_sec(dst)
            # 必须长过"本场时长 + 尾垫"：短一点点 shortest=1 就会把末帧截掉，
            # 短一大截（setpts 方向写反就是 span/scale）整条帧流会中途 EPIPE。
            if got >= span - 0.35:
                log(f"[BG] 复用底片 {dst.name}（{got:.2f}s ≥ 需求 {span:.2f}s）")
                return dst
            log(f"[BG] 旧底片 {dst.name} 只有 {got:.2f}s < 需求 {span:.2f}s -> 重建")
        # minterpolate=fps=24:mi_mode=blend：blend 只做加权混合（不做运动估计），
        # 足以把 setpts 拉稀疏的帧接成顺滑慢动作，1080x1920 全片也不会太慢；
        # 最后 fps=60 对齐成片帧率（重复帧由编码器合并，播放端看不出台阶）。
        subprocess.run(
            [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-an",
             "-vf", (f"setpts=PTS*{scale:.4f},minterpolate=fps={BG_REVERSE_FPS}:mi_mode=blend,"
                     f"scale=1080:1920:force_original_aspect_ratio=increase,"
                     f"crop=1080:1920,setsar=1,fps=60"),
             "-t", f"{span:.3f}",
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
             "-pix_fmt", "yuv420p", str(dst)],
            check=True,
        )
        got = probe_duration_sec(dst)
        if got < span - 0.35:
            # 立刻删掉坏片段：否则它 mtime 比素材新，下一轮会被"复用"检查挡住却
            # 又因太短而重建，来回折腾；更糟的是漏检就直接进入帧流中途 EPIPE。
            dst.unlink(missing_ok=True)
            raise RuntimeError(
                f"底片 {tag} 单向拉长失败：{src.name} {src_len:.2f}s x{scale:.2f} -> "
                f"{got:.2f}s，需求 {span:.2f}s（本场 {duration:.2f}s + 尾垫 "
                f"{float(cfg.get('tail') or 0.6):.2f}s）"
            )
        log(f"[BG] {tag} 单向一镜到底：{src.name} 原长 {src_len:.2f}s x{scale:.2f} 慢放 -> "
            f"{dst.name}（{got:.2f}s / 本场 {duration:.2f}s）")
        return dst

    dst = bg_root / f"{tag}_{mode}_x{speed:.2f}.mp4"

    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        got = probe_duration_sec(dst)
        if got >= want - 0.05:
            log(f"[BG] 复用底片 {dst.name}（{got:.2f}s ≥ 需求 {want:.2f}s）")
            return dst

    # 1) 慢放 + 规整成 1080x1920 / 24fps：setpts 拉长 PTS，fps 过滤器重采样补帧。
    #    24fps 处理是为了 reverse 滤镜（整段进内存）不把内存吃满，最后一步再升 60fps。
    norm = bg_root / f"{tag}_norm_x{speed:.2f}.mp4"
    if not norm.exists() or norm.stat().st_mtime < src.stat().st_mtime:
        subprocess.run(
            [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(src), "-an",
             "-vf", (f"setpts=PTS/{speed:.4f},fps={BG_REVERSE_FPS},"
                     f"scale=1080:1920:force_original_aspect_ratio=increase,"
                     f"crop=1080:1920,setsar=1"),
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
             "-pix_fmt", "yuv420p", str(norm)],
            check=True,
        )
        log(f"[BG] 慢放 {src.name} x{speed:.2f} -> {norm.name}（{probe_duration_sec(norm):.2f}s）")

    seg = probe_duration_sec(norm)
    if seg < 0.3:
        raise RuntimeError(f"底片慢放失败（{norm} 时长 {seg:.2f}s）")

    if mode == "crossfade":
        # 单向循环：n 份首尾交叉淡化，n*seg-(n-1)*T >= want -> n >= (want-T)/(seg-T)
        T = min(float(cfg.get("xfade") or 1.0), max(0.2, seg * 0.4))
        need = math.ceil((want - T) / max(0.1, seg - T)) if want > seg else 1
        n = max(1, min(int(need), 6))
        inputs, filters = [], []
        for _ in range(n):
            inputs += ["-i", str(norm)]
        prev = "[0:v]"
        for k in range(1, n):
            out = f"[x{k}]"
            # 第 k 次折叠的 offset = 已拼长度 - 淡化时长 = k*(seg-T)
            filters.append(
                f"{prev}[{k}:v]xfade=transition=fade:duration={T:.3f}:"
                f"offset={k * (seg - T):.3f}{out}"
            )
            prev = out
        cmd = [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", *inputs]
        if filters:
            cmd += ["-filter_complex", ";".join(filters), "-map", prev]
        else:
            cmd += ["-map", "0:v:0"]
        cmd += ["-t", f"{want:.3f}", "-an", "-r", "60",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
                "-pix_fmt", "yuv420p", str(dst)]
        subprocess.run(cmd, check=True)
        log(f"[BG] 交叉淡化循环 {n} 份 x{seg:.2f}s(T={T:.2f}) -> {dst.name}"
            f"（{probe_duration_sec(dst):.2f}s）")
        return dst

    # 2) ping-pong：正向 + reverse 反向 concat。首尾同为第一帧，-stream_loop 循环零跳变。
    pp = bg_root / f"{tag}_pp_x{speed:.2f}.mp4"
    if not pp.exists() or pp.stat().st_mtime < norm.stat().st_mtime:
        subprocess.run(
            [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(norm), "-an",
             "-filter_complex", "[0:v]split[a][b];[b]reverse[r];[a][r]concat=n=2:v=1:a=0[v]",
             "-map", "[v]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
             "-pix_fmt", "yuv420p", str(pp)],
            check=True,
        )
        log(f"[BG] 往返段 {pp.name}（{probe_duration_sec(pp):.2f}s）")

    # 3) 循环到本场需要的长度，并升到 60fps（与成片帧率一致）
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-stream_loop", "-1",
         "-i", str(pp), "-t", f"{want:.3f}", "-an", "-r", "60",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
         "-pix_fmt", "yuv420p", str(dst)],
        check=True,
    )
    log(f"[BG] {tag} 底片就绪：{src.name} x{speed:.2f} {mode} -> {dst.name}"
        f"（{probe_duration_sec(dst):.2f}s / 需求 {want:.2f}s）")
    return dst


def _load_voice_manifest() -> dict:
    p = VOICE_DIR / "narration.json"
    if not p.exists():
        return {}
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except Exception as exc:
        log(f"[WARN] 读取 {p} 失败：{exc}")
        return {}


def _manual_voice(scene: dict, idx: int, manifest: dict):
    """手动录音优先：narration.json 显式指定 > Sxx_ID.wav/mp3 > 01_Sxx_ID.wav/mp3。"""
    names = []
    explicit = manifest.get(scene["id"])
    if isinstance(explicit, str) and explicit.strip():
        names.append(explicit.strip())
    for ext in (".wav", ".mp3", ".m4a"):
        names.append(f"{scene['id']}{ext}")
        names.append(f"{idx:02d}_{scene['id']}{ext}")
    for name in names:
        p = VOICE_DIR / name
        if p.exists() and p.stat().st_size > 8192:
            return p
    return None


def _fallback_voice(scene: dict):
    name = SCENE_VOICE_FALLBACK.get(scene["id"])
    if not name:
        return None
    p = OLD_TTS_DIR / name
    return p if p.exists() and p.stat().st_size > 8192 else None


def _tts_text(text: str) -> str:
    # 旁白里的竖线/破折号是画面节奏标记，读出来会变成奇怪停顿
    return text.replace("|", "，").replace("——", "，").replace("—", "，").strip()


def _tts_key(text: str, voice: str, rate: str, pitch: str) -> str:
    """旁白内容的指纹：文案 / 音色 / 语速 / 音调任何一项变了，TTS 缓存就该作废。"""
    raw = f"{voice}|{rate}|{pitch}|{text}".encode("utf-8")
    return hashlib.sha1(raw).hexdigest()


def _read_tts_key(meta_path: Path):
    try:
        data = json.loads(meta_path.read_text(encoding="utf-8"))
        return str(data.get("key") or "") or None
    except Exception:
        return None


def _write_tts_key(meta_path: Path, key: str, text: str, voice: str, rate: str, pitch: str) -> None:
    meta_path.write_text(
        json.dumps(
            {"key": key, "text": text, "voice": voice, "rate": rate, "pitch": pitch},
            ensure_ascii=False, indent=2,
        ),
        encoding="utf-8",
    )


def _load_prev_audio_plan():
    """读上一版 audio_plan.json：用于把前六镜的场次起止原样沿用（已渲染镜头零漂移）。"""
    p = BUILD_DIR / "audio_plan.json"
    if not p.exists():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))
    except Exception:
        return None
    return data if isinstance(data, dict) and data.get("scenes") else None


async def _tts_one(text: str, out: Path, voice: str, rate: str, pitch: str) -> None:
    import edge_tts

    await edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch).save(str(out))




async def build_audio_timeline(scenes: list, target_total: float) -> dict:
    """生成/收集 7 场旁白，按真实语音长度重排场次，返回可直接喂给 FFmpeg 的混音计划。"""
    VOICE_DIR.mkdir(parents=True, exist_ok=True)
    TTS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    manifest = _load_voice_manifest()
    rows = []

    for idx, scene in enumerate(scenes, 1):
        sid = scene["id"]
        # 手工录音优先；但分镜标了 force_tts 就无视手录音与缓存，强制重合成这一镜
        # （S03 潜艇型号正音、S06 "38 英尺"、S07 珍珠港结语都走这条路，只重生成被点名的镜）。
        force_tts = bool(scene.get("force_tts"))
        voice_path = None if force_tts else _manual_voice(scene, idx, manifest)
        src = "manual"
        if force_tts:
            log(f"[TTS] {sid} force_tts=1 -> 跳过手录音/缓存，强制重合成")

        voice_name = str(scene.get("voice") or DEFAULT_VOICE)
        rate = str(scene.get("rate") or DEFAULT_RATE)
        pitch = str(scene.get("pitch") or DEFAULT_PITCH)
        speak = _tts_text(scene["text"])
        key = _tts_key(speak, voice_name, rate, pitch)

        if voice_path is None:
            cached = TTS_CACHE_DIR / f"{idx:02d}_{sid}.mp3"
            meta_path = TTS_CACHE_DIR / f"{idx:02d}_{sid}.mp3.json"
            reuse = (not force_tts) and cached.exists() and cached.stat().st_size > 8192
            if reuse:
                old_key = _read_tts_key(meta_path)
                if old_key and old_key != key:
                    log(f"[TTS] {sid} 文案/音色已变（{old_key[:8]}.. -> {key[:8]}..），缓存作废重合成")
                    reuse = False
                else:
                    if not old_key:  # 老缓存没有指纹：补写一份，下次改动才能识别
                        _write_tts_key(meta_path, key, speak, voice_name, rate, pitch)
                    voice_path, src = cached, "tts-cache"

            if not reuse:
                try:
                    await asyncio.wait_for(
                        _tts_one(speak, cached, voice_name, rate, pitch),
                        timeout=120,
                    )
                    if not cached.exists() or cached.stat().st_size <= 8192:
                        raise RuntimeError("edge-tts 输出为空")
                    _write_tts_key(meta_path, key, speak, voice_name, rate, pitch)
                    voice_path, src = cached, f"tts {voice_name} {rate} {pitch}"
                    log(f"[TTS] {sid} -> {cached.name} ({cached.stat().st_size / 1024:.0f} KB)")
                except Exception as exc:
                    if cached.exists() and cached.stat().st_size <= 8192:
                        cached.unlink(missing_ok=True)
                    log(f"[WARN] {sid} edge-tts 失败：{exc}；尝试旧配音兜底")

        if voice_path is None and force_tts:
            raise RuntimeError(
                f"{sid} 标了 force_tts 但重新合成失败。为避免用旧文案的配音继续渲染，先中止；"
                f"请检查 edge-tts 网络/音色配置后重跑。"
            )
        if voice_path is None:
            voice_path = _fallback_voice(scene)
            src = "fallback tts_norm"
        if voice_path is None:
            raise RuntimeError(
                f"{sid} 没有可用旁白：请把录音放到 {VOICE_DIR}"
                f"（文件名 {sid}.wav/.mp3，或在 narration.json 里指定），并确认 edge-tts 可用。"
            )

        dur = probe_duration_sec(voice_path)
        if dur < 0.4:
            raise RuntimeError(f"{sid} 旁白时长异常（{dur:.2f}s）：{voice_path}")
        rows.append({"id": sid, "voice": voice_path, "src": src, "raw": dur})
        log(f"[VOICE] {sid} {dur:.2f}s · {src} · {voice_path.name}")

    total_target = float(target_total or TARGET_DURATION_FALLBACK)
    prev = _load_prev_audio_plan()
    prev_rows = {
        str(p.get("id")): p
        for p in (prev or {}).get("scenes") or []
        if isinstance(p, dict) and p.get("id")
    }
    tempo_hint = float((prev or {}).get("atempo") or 0.0) or None

    # ---- A. 可复用场次：起止点原样沿用上一版计划。
    #     前六镜的画面已经渲染并按旧时长切好，只要旁白文件没换（raw 时长一致），
    #     场次时长就必须一帧都别动 —— 否则复用的镜头会和新旁白/新字幕错位。
    cursor = 0.0
    pending = []
    pinned = 0
    for r in rows:
        p = prev_rows.get(r["id"])
        if (r["id"] != OUTRO_SCENE_ID and p
                and abs(float(p.get("raw_sec") or 0.0) - r["raw"]) < 0.05):
            start, end = float(p["start"]), float(p["end"])
            r.update({
                "start": round(start, 3),
                "end": round(end, 3),
                "scene_dur": round(end - start, 3),
                "speech_start": round(start + VOICE_LEAD, 3),
                "speech_end": round(
                    float(p.get("speech_end") or (start + VOICE_LEAD + r["raw"])), 3),
                "tempo": float(p.get("tempo") or tempo_hint or 1.0),
            })
            tempo_hint = r["tempo"]
            cursor = max(cursor, end)
            pinned += 1
        else:
            pending.append(r)
    if pinned:
        log(f"[VOICE] 沿用上一版场次排布 {pinned} 镜（已渲染镜头直接复用，音画零漂移）")

    # ---- B. 其余场次：按统一语速铺进剩余预算。
    #     片尾（S07）不参与“压进目标时长”：珍珠港封存结语是独立收尾镜，按自然语速播完，
    #     总长由此自然收在 ~95s，前六镜的节奏完全不受影响。
    outro_row = next((r for r in pending if r["id"] == OUTRO_SCENE_ID), None)
    body = [r for r in pending if r is not outro_row]
    outro_tempo = max(1.0, min(1.75, tempo_hint or 1.0))
    outro_slot = ((VOICE_LEAD + outro_row["raw"] / outro_tempo + 0.35 + OUTRO_TAIL_HOLD)
                  if outro_row else 0.0)
    tempo = outro_tempo

    if body:
        room = max(1.0, (total_target - cursor) - outro_slot)
        overhead = [VOICE_LEAD + VOICE_TAIL for _ in body]
        budget = max(1.0, room - sum(overhead))
        raw_total = sum(r["raw"] for r in body)
        tempo = max(1.0, min(1.75, raw_total / budget))
        speech = [r["raw"] / tempo for r in body]
        slack = max(0.0, room - (sum(speech) + sum(overhead)))
        speech_sum = sum(speech) or 1.0
        for i, r in enumerate(body):
            dur = speech[i] + overhead[i] + slack * (speech[i] / speech_sum)
            start = cursor
            cursor += dur
            r.update({
                "start": round(start, 3),
                "end": round(cursor, 3),
                "scene_dur": round(dur, 3),
                "speech_start": round(start + VOICE_LEAD, 3),
                "speech_end": round(start + VOICE_LEAD + speech[i], 3),
                "tempo": round(tempo, 5),
            })

    if outro_row:
        speech = outro_row["raw"] / outro_tempo
        start = cursor
        end = start + VOICE_LEAD + speech + 0.35 + OUTRO_TAIL_HOLD
        outro_row.update({
            "start": round(start, 3),
            "end": round(end, 3),
            "scene_dur": round(end - start, 3),
            "speech_start": round(start + VOICE_LEAD, 3),
            "speech_end": round(start + VOICE_LEAD + speech, 3),
            "tempo": round(outro_tempo, 5),
        })
        cursor = end
        log(f"[VOICE] {outro_row['id']} 片尾按自然语速铺开：{speech:.2f}s 语音 "
            f"+ 0.35s 余韵 + {OUTRO_TAIL_HOLD:.2f}s 静置（飞线落到珍珠港后停一拍）")

    if cursor + 0.05 < total_target:
        log(f"[WARN] 配音重排总长 {cursor:.2f}s 短于目标 {total_target:.2f}s")
    elif cursor > total_target + 0.05:
        log(f"[INFO] 成片总长 {cursor:.2f}s（基准 {total_target:.2f}s）：片尾自然延长 "
            f"{cursor - total_target:+.2f}s；前六镜排布不变")

    override = os.environ.get("JW_BGM", "").strip()
    candidates = ([Path(override)] if override else []) + BGM_CANDIDATES
    bgm = next((p for p in candidates if p.exists() and p.stat().st_size > 100000), None)
    if bgm:
        log(f"[BGM] {bgm.name}（音量 0.22，首尾淡入淡出）")
    else:
        log("[WARN] 未找到 BGM，将只混旁白")

    return {"total": round(cursor, 3), "tempo": round(tempo, 5), "bgm": bgm, "rows": rows}


def write_audio_plan(plan: dict) -> None:
    payload = {
        "total_sec": plan["total"],
        "atempo": plan["tempo"],
        "bgm": str(plan["bgm"]) if plan.get("bgm") else None,
        "scenes": [
            {
                "id": r["id"],
                "voice": str(r["voice"]),
                "source": r["src"],
                "raw_sec": round(r["raw"], 3),
                "tempo": r["tempo"],
                "start": r["start"],
                "end": r["end"],
                "speech_start": r["speech_start"],
                "speech_end": r["speech_end"],
            }
            for r in plan["rows"]
        ],
    }
    (BUILD_DIR / "audio_plan.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def make_time_warp(old_scenes: list, new_scenes: list, outro_window=None):
    """把按旧分镜写的字幕时间，按同一场景内的相对位置映射到重排后的时间轴。

    outro_window：片尾字幕窗口。片尾改成“珍珠港封存”结语后，字幕文件里的片尾段是按
    “S07 持续 OUTRO_TEXT_WINDOW_SEC 秒”写的（固定文案，方便反复改写），而实际
    片尾时长由旁白决定；这里把最后一镜的旧窗口替换成该文案窗口，再线性拉到真实时长。
    """
    pairs = [
        (float(o["start"]), float(o["end"]), float(n["start"]), float(n["end"]))
        for o, n in zip(old_scenes, new_scenes)
    ]
    if outro_window and pairs:
        os_, _oe, ns, ne = pairs[-1]
        pairs[-1] = (os_, os_ + float(outro_window), ns, ne)

    def warp(t: float) -> float:
        if not pairs:
            return t
        if t <= pairs[0][0]:
            return pairs[0][2]
        for os_, oe, ns, ne in pairs:
            if t <= oe + 1e-6:
                frac = max(0.0, min(1.0, (t - os_) / max(1e-6, oe - os_)))
                return ns + frac * (ne - ns)
        return pairs[-1][3]

    return warp


DOM_HUD_JS = r"""
([topText, subText, poster]) => {
  // 注意：id 里绝对不能出现 "hud"。01_shell/dark_cinema_override.css 用
  // [id*="hud"] / .hud 匹配，会 !important 地给元素加 border-left:4px #F59E0B
  // 和 background:rgba(11,15,23,0.82) —— 表现为画面左沿一条贯通全高的琥珀竖线，
  // 且整幅画面被压暗一层（暗角渐变被覆盖）。
  const old = document.getElementById('jw-cinema-overlay');
  if (old) old.remove();
  const hud = document.createElement('div');
  hud.id = 'jw-cinema-overlay';
  hud.style.cssText = `
    position: absolute; left: 0; top: 0; pointer-events: none; z-index: 99999;
    width: 1080px; height: 1920px; transform-origin: top left;
    background: radial-gradient(circle at 50% 45%, transparent 55%, rgba(6,9,15,0.82) 100%);
    font-family: 'Microsoft YaHei', 'PingFang SC', 'Segoe UI', sans-serif;
  `;
  let html = '';
  // 顶部条：页面自带页眉（地图页左上角 brand 块）时置空，避免两套标题互相压字
  if (topText) {
    html += `
    <div style="position:absolute; top:96px; left:54px; right:54px; border-left:5px solid #F59E0B; padding-left:18px;">
      <div style="color:#F59E0B; font-size:28px; font-weight:800; letter-spacing:2px; text-shadow:0 2px 12px #000;">${topText}</div>
      <div style="color:#38BDF8; font-size:22px; font-weight:600; margin-top:6px; letter-spacing:1px; text-shadow:0 2px 10px #000;">${subText}</div>
    </div>`;
  }
  // 大字报：给"5,010 M 深渊"这类无字模镜头用的巨型数字标题
  if (poster) {
    html += `
    <div style="position:absolute; top:376px; left:54px; right:54px;">
      <div style="display:flex; align-items:flex-end; gap:20px;">
        <span style="font:800 150px/0.85 'Consolas','JetBrains Mono',monospace; color:#F59E0B; letter-spacing:-4px; text-shadow:0 12px 38px rgba(0,0,0,0.92);">${poster.num}</span>
        <span style="font:800 50px/1 'Microsoft YaHei',sans-serif; color:#F8FAFC; letter-spacing:5px; padding-bottom:14px; text-shadow:0 6px 24px rgba(0,0,0,0.92);">${poster.unit}</span>
      </div>
      <div style="margin-top:22px; height:3px; width:560px; background:linear-gradient(90deg,#F59E0B,rgba(245,158,11,0));"></div>
      <div style="margin-top:16px; font:700 25px/1.35 'Microsoft YaHei',sans-serif; color:#7DD3FC; letter-spacing:2px; text-shadow:0 4px 16px rgba(0,0,0,0.9);">${poster.sub}</div>
    </div>`;
  }
  hud.innerHTML = html;
  const stage = document.getElementById('stage');
  if (stage) {
    // 地图页 stage 是 1080x1920 的固定舞台，靠 transform scale 适配视口：HUD 贴进 stage 一起缩放
    stage.appendChild(hud);
  } else {
    const k = window.innerWidth / 1080;
    document.body.appendChild(hud);
    hud.style.position = 'fixed';
    hud.style.transform = `scale(${k.toFixed(4)})`;
  }
}
"""



def scene_url(scene: dict, setup: dict) -> str:
    """拼出确定性渲染 URL：文件页 + 暗黑主题 + 场景专属查询参数。"""
    src = (ROOT / scene["source"]).resolve()
    query = {"clean": "1", "theme": "dark"}
    query.update(setup.get("query") or {})
    if setup.get("kind") == "lab":
        query["scene"] = scene["id"]
        # 3D 锚点指示牌：storyboard 里的 start_sec/end_sec 按"本场旁白秒数"(0..sd) 配，
        # 而页面自己的 film 时钟只走到 ct，页内用 sd/ct 换算后再比较。
        clock = setup.get("clock") or ()
        if len(clock) == 3 and clock[0] == "film":
            query["ct"] = clock[2]
            query["sd"] = round(float(scene["end"]) - float(scene["start"]), 3)

    # 实拍底片镜：用 video=1 让页面进入 html.video-mode（#stage 透明 + 关掉网格/光柱/暗角等
    # 整屏装饰层，只留数据层）。页面是实现方，prepare_page() 再注入一次纯黑底兜底
    # （body #000 + #stage 透明），保证截图的"空白处"是纯黑 —— overlay 合成时 alpha=亮度，
    # 纯黑即完全透明。
    if setup.get("bg") and os.environ.get("JW_BG", "1").strip() != "0":
        query["video"] = "1"

    pairs = []
    for key, value in query.items():
        if isinstance(value, Path):
            value = value.resolve().as_uri()
        pairs.append((key, str(value)))
    return f"{src.as_uri()}?{urlencode(pairs)}"

async def prepare_page(page, scene: dict, setup: dict) -> dict:
    """打开页面并等待确定性时钟就绪，返回该场的时钟元数据。"""
    kind = setup["kind"]
    url = scene_url(scene, setup)
    log(f"  goto {kind}: {url}")
    await page.goto(url, wait_until="domcontentloaded", timeout=120000)
    log("    dom ready")

    # 实拍底片镜：即使页面没实现 html.video-mode，也要保证截图交出纯黑底 —— 否则整块
    # #stage 底色（#07090E / #0F141E）会被 alpha 提取成一层不透明灰雾，把底片盖死。
    # ?video=1 已在页面侧加了 video-mode 样式，这里只是逐帧兜底注入。
    if setup.get("bg"):
        await page.add_style_tag(content=(
            "html,body{background:#000 !important;}"
            "#stage,.stage{background:transparent !important;}"
        ))

    if kind == "lab":
        await page.wait_for_function(
            "() => !!(window.__film && window.__film.ready && window.__film.loaded())",
            timeout=120000, polling=200,
        )
        meta = await page.evaluate("() => ({ len: window.__film.len })")
        log(f"    film ready, len={meta.get('len')}")
        return {"film_len": float(meta.get("len") or 0)}

    if kind == "iso":
        await page.wait_for_function(
            "() => typeof window.setIsoTime === 'function'", timeout=120000, polling=200
        )
        await page.evaluate("() => window.setIsoTime(0)")
        return {}

    if kind == "cinema":
        await page.wait_for_function(
            "() => !!(window.__CINEMA_CAM__ && window.__CINEMA_CAM__.isReady())",
            timeout=180000, polling=200,
        )
        shots = await page.evaluate(
            "() => window.__CINEMA_CAM__.getShots().map(s => ({ id: s.id, d: Number(s.duration_sec) }))"
        )
        if not shots:
            raise RuntimeError("map_3d_cinema 未加载任何镜头（?plan= 读取失败？）")
        # 断言真的读到了我们授权的 plan，而不是内置的佩尼厄湖回退数据。
        # 期望值直接从 plan 文件里取（S02 = 北太平洋 SOSUS、S07 = 珍珠港飞线，首镜 id 各不相同），
        # 不再硬编码某个 id，否则每加一张 plan 就得改一次这里。
        plan_path = (setup.get("query") or {}).get("plan")
        expect = None
        if isinstance(plan_path, Path) and plan_path.exists():
            try:
                plan_data = json.loads(plan_path.read_text(encoding="utf-8-sig"))
                expect = ((plan_data.get("shots") or [{}])[0] or {}).get("id")
            except Exception as exc:  # 读不动 plan 就只跳过断言，不影响渲染
                log(f"    [WARN] 读取 plan 失败（跳过首镜断言）：{exc}")
        if expect and shots[0]["id"] != expect:
            raise RuntimeError(f"plan 未生效，当前首镜 = {shots[0]['id']}（应为 {expect}）")
        starts, acc = [], 0.0
        for s in shots:
            starts.append(acc)
            acc += s["d"]
        log(f"  cinema plan OK: {len(shots)} shots / {acc:.1f}s")
        await page.evaluate("(ms) => window.__CINEMA_CAM__.waitRendered(ms)", 4000)
        return {"starts": starts, "durs": [s["d"] for s in shots], "total": acc}

    if kind == "deduction":
        await page.wait_for_function(
            "() => !!(window.__MAP_ENGINE__ && window.__MAP_ENGINE__.getState().totalNodes)",
            timeout=180000, polling=250,
        )
        state = await page.evaluate("() => window.__MAP_ENGINE__.getState()")
        durations = [max(800, int(d)) / 1000.0 for d in state["durations"]]
        starts, acc = [], 0.0
        for d in durations:
            starts.append(acc)
            acc += d
        log(f"  deduction episode OK: {state['totalNodes']} nodes / {acc:.1f}s")
        await page.evaluate("() => window.__MAP_ENGINE__.goTo(0, true)")
        await page.evaluate("() => window.__MAP_ENGINE__.waitTilesReady(6000)")
        return {"starts": starts, "durs": durations, "total": acc, "node": -1}

    raise RuntimeError(f"未知 kind: {kind}")


async def step_frame(page, setup: dict, info: dict, local_t: float):
    """把该场第 local_t 秒的确定性画面推到位；lab 通道返回 film 时间，其余返回 None。"""
    kind = setup["kind"]
    clock = setup["clock"]

    if kind == "lab":
        _, f0, f1 = clock
        total = info.get("duration") or 0.0
        p = 0.0 if total <= 0 else min(1.0, local_t / total)
        film_t = f0 + (f1 - f0) * p
        # 胶片时钟只能前进（seek 内部按 1/30s 步进），所以这里必须真的把画面推到 film_t，
        # 否则 screenshot 抓到的还是上一帧（探针里表现为 first==last 完全同图）。
        cap = float(info.get("film_len") or 0)
        if cap > 0:
            film_t = min(film_t, cap - 1e-3)
        await page.evaluate("(t) => window.__film.seek(t)", float(film_t))
        return film_t

    if kind == "iso":
        await page.evaluate("(s) => window.setIsoTime(s)", local_t)
        return None

    if kind == "cinema":
        starts, durs = info["starts"], info["durs"]
        idx = len(durs) - 1
        for i, st in enumerate(starts):
            if local_t < st + durs[i]:
                idx = i
                break
        p = (local_t - starts[idx]) / durs[idx]
        await page.evaluate(
            "([i, p, t]) => window.__CINEMA_CAM__.setShotFrame(i, p, t)", [idx, float(p), local_t]
        )
        return None

    if kind == "deduction":
        idx = len(info["starts"]) - 1
        for i, st in enumerate(info["starts"]):
            if local_t < st + info["durs"][i]:
                idx = i
                break
        if idx != info.get("node"):
            info["node"] = idx
            await page.evaluate("(i) => window.__MAP_ENGINE__.goTo(i, false)", idx)
            await page.evaluate("() => window.__MAP_ENGINE__.waitTilesReady(4000)")
        return None

    raise RuntimeError(f"未知 kind: {kind}")


async def capture_scene_video(page, scene: dict, setup: dict, out_mp4: Path, fps: int) -> None:
    """把一场镜头逐帧确定性渲染成 mp4（mjpeg 帧流直接喂给 ffmpeg）。"""
    duration = float(scene["end"]) - float(scene["start"])
    full_frames = int(round(duration * fps))
    total_frames = min(full_frames, FRAME_LIMIT) if FRAME_LIMIT > 0 else full_frames
    probe = total_frames < full_frames

    hud_top = scene.get("hud_top", "")
    hud_sub = scene.get("hud_sub", "")
    if setup.get("hide_hud"):
        # 页面自带页眉时不再叠顶部 HUD（避免两套标题互相压字）
        hud_top, hud_sub = "", ""
    poster = setup.get("poster")
    kind = setup["kind"]

    info = await prepare_page(page, scene, setup)
    info["duration"] = duration

    if kind == "lab":
        f0 = float(setup["clock"][1])
        # preroll：分小段推进到本场起始 film 时间。__film.seek() 内部按 1/30 s 同步步进渲染
        # （实测 ~110ms/step，不随 rAF 走），一次跳 20s 会静默跑好几分钟且看不到进度，
        # 所以分段推进并持续打点。
        t = 0.0
        while t < f0 - 1e-6:
            t = min(f0, t + 2.0)
            await page.evaluate("(t) => window.__film.seek(t)", t)
            log(f"    preroll film t={t:.1f}s / {f0:.1f}s")

    await page.evaluate(DOM_HUD_JS, [hud_top, hud_sub, poster])
    await page.wait_for_timeout(120)
    if kind == "lab":
        # 预热合成器（首张 screenshot 约 2s，之后稳定 ~100ms）
        await page.screenshot(type="jpeg", quality=94)
        log("    warmup screenshot done")

    bg_clip = setup.get("bg_clip")
    cmd = [
        FFMPEG, "-y", "-hide_banner", "-loglevel", "error",
        "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
    ]
    if bg_clip:
        # 逐帧合成（overlay 透明 UI 层，严禁任何 blend 模式）：
        #   [0:v] 页面 UI：没有 alpha 通道，所以先把 <BG_KNEE 的暗部压成纯 0（吃掉页面黑色底
        #         与暗角残留），再用 colorchannelmixer 把 RGB 亮度搬进 A 通道（aa=0 忽略原 alpha；
        #         ar/ag/ab = Rec.709 亮度权重 × BG_UI_ALPHA_GAIN）。得到
        #         "纯黑=全透明 / 白·琥珀·青色文字≈不透明 / 深灰卡片≈半透明玻璃" 的 UI 层；
        #   [1:v] 实拍底片：先按 bg.grade 统一影调（去饱和/压暗 15%/提对比/冷青偏移），
        #         再压一层暗黑遮罩(veil) + vignette，保证 UI 与字幕带可读；
        #   overlay : dst = src*a + dst*(1-a)，按 alpha 替换。绝不能像 screen 那样把 UI 的琥珀/
        #         朱砂与底片的冷青蓝逐通道相加 —— 那正是 v3 里 S04/S05 整屏荧光洋红的根因。
        #         合成全在 RGB 里做，只在最后统一转 yuv420p，避免反复 YUV↔RGB 走色。
        bgcfg = setup.get("bg") or {}
        veil = float(bgcfg.get("veil") or 0.5)
        grade = _bg_grade_chain(bgcfg.get("grade") or {})
        a_r = 0.2126 * BG_UI_ALPHA_GAIN
        a_g = 0.7152 * BG_UI_ALPHA_GAIN
        a_b = 0.0722 * BG_UI_ALPHA_GAIN
        graph = (
            f"[0:v]format=rgb24,"
            f"colorlevels=rimin={BG_KNEE}:gimin={BG_KNEE}:bimin={BG_KNEE}[uik];"
            f"[uik]format=rgba,"
            f"colorchannelmixer=ar={a_r:.4f}:ag={a_g:.4f}:ab={a_b:.4f}:aa=0[ui];"
            f"[1:v]format=rgb24{grade},"
            f"drawbox=x=0:y=0:w=iw:h=ih:color={BG_VEIL_COLOR}@{veil:.2f}:t=fill,"
            f"vignette=angle=PI/4.2[bg];"
            f"[bg][ui]overlay=format=rgb:shortest=1,format=yuv420p[vout]"
        )
        cmd += ["-i", str(bg_clip), "-filter_complex", graph, "-map", "[vout]"]
    cmd += [
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-r", str(fps), "-movflags", "+faststart",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    started = time.perf_counter()

    try:
        for i in range(total_frames):
            # 探针模式下把有限帧均匀铺满整场，首末帧才是真正的检查点
            if probe and total_frames > 1:
                local_t = duration * (i / float(total_frames - 1))
            else:
                local_t = i / float(fps)
            t_frame = time.perf_counter()
            film_t = await step_frame(page, setup, info, local_t)

            # 全通道统一用 page.screenshot：CDP 抓的是合成后的表面，WebGL 画布内容正确，
            # 且速度（~100ms）远快于 JS 内 toDataURL 全分辨率 JPEG 编码（~2s）。
            if kind == "cinema" and (i % 20 == 0 or i + 1 == total_frames):
                # 地图页：周期性等待瓦片/图层渲染完成，避免满速推进时糊成低清占位图。
                # 末帧必须等一次 —— 重定镜后立刻截图会抓到尚未淡入的空白瓦片（整屏发黑）。
                await page.evaluate("(ms) => window.__CINEMA_CAM__.waitRendered(ms)", 900)
            frame = await page.screenshot(type="jpeg", quality=94)

            try:
                proc.stdin.write(frame)
                proc.stdin.flush()
            except (BrokenPipeError, OSError) as exc:
                # ffmpeg 已经把输出收尾并正常退出（rc 仍是 0），管道这头才断。所以绝不能
                # 只把这个 BrokenPipe 往上抛 —— 真正的病因写在 ffmpeg 自己的 stderr 里。
                # 最常见：底片比本场短，overlay 的 shortest=1 提前收尾（见 build_bg_clip 的
                # setpts 方向守卫）；其次是编码器被外部杀掉/磁盘写满。
                try:
                    proc.stdin.close()
                except (BrokenPipeError, ValueError, OSError):
                    pass
                err = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
                rc = proc.wait()
                raise RuntimeError(
                    f"ffmpeg 在 {scene['id']} 第 {i + 1}/{total_frames} 帧前就收尾了"
                    f"（rc={rc}）：{total_frames} 帧只送出 {i} 帧"
                    f"（{i / float(max(1, fps)):.2f}s / 本场 {duration:.2f}s）。"
                    f"常见原因：底片长度 < 本场时长，overlay 的 shortest=1 提前截流；"
                    f"或 mjpeg 帧流里有截断帧。ffmpeg stderr：{err[-800:] or '(空)'}"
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
                log(
                    f"    {scene['id']} {i + 1}/{total_frames} t={local_t:.2f}s "
                    f"{1000 * (time.perf_counter() - t_frame):.0f}ms/frame | avg {per * 1000:.0f}ms | ETA {eta:.1f}min"
                )
    finally:
        # 进门第一件事记下"本 finally 是不是异常回卷"：Python 3 退出 except 块会恢复
        # sys.exc_info()，但别依赖这个细节。
        unwinding = sys.exc_info()[0] is not None
        try:
            proc.stdin.close()
        except (BrokenPipeError, ValueError):
            pass
        err = proc.stderr.read().decode("utf-8", "replace") if proc.stderr else ""
        rc = proc.wait()
        # 只在"没有别的异常正在冒泡"时才用 rc 报错：否则会把上面那段带帧号/stderr 的
        # 详细诊断覆盖成一句 rc=... （旧代码就是这样把 BrokenPipe 的真实原因吞掉的）。
        if rc != 0 and not unwinding:
            raise RuntimeError(f"ffmpeg 编码 {scene['id']} 失败 (rc={rc}): {err[-1200:]}")

    # 片段自检：时长必须等于本场时长（探针模式跳过）。短了说明 bg 的 shortest=1 提前截了
    # 画面、或 mjpeg 帧流断流 —— 这类问题一旦漏过去，成片就会被 -shortest 硬切短。
    got = probe_duration_sec(out_mp4)
    if total_frames == full_frames and abs(got - duration) > max(2.0 / max(1, fps), 0.05):
        raise RuntimeError(
            f"{scene['id']} 片段时长 {got:.2f}s 与本场时长 {duration:.2f}s 不符"
            f"（差 {got - duration:+.2f}s）"
        )
    # 画面守卫：抓帧全失败（页面没渲染 / 截图拿到全黑合成面）时片段仍是"正确时长"，
    # 只能靠抽帧亮度发现。实测七镜平均亮度 3.6~39.8（最暗是 S02 海图右下角 3.6、
    # S06 档案 18+），纯黑片段为 0.0~2.0，所以门槛取 2.5 / 半数帧即可分开两者，
    # 又不会因为某个镜头本身较暗而误杀（一旦误杀，40 分钟渲染会白跑）。
    if not probe:
        assert_frames_visible(out_mp4, samples=5, min_luma=2.5, min_visible=0.6,
                              label=f"{scene['id']} 片段")
    if bg_clip:
        # 记录本镜的底片合成指纹（grade / veil / blend）：下次参数没改就直接复用片段
        out_mp4.with_suffix(".bgkey").write_text(_bg_signature(setup), encoding="utf-8")
    else:
        # 本镜已改成纯页面直出：清掉上一版遗留的底片指纹，否则 clip_ok 每轮都会判定
        # "这镜该重抓"，增量续跑就废了（S04 从底片改成纯蓝图页后的收尾动作）。
        out_mp4.with_suffix(".bgkey").unlink(missing_ok=True)

    size_mb = out_mp4.stat().st_size / 1048576 if out_mp4.exists() else 0
    log(f"  [OK] {scene['id']} 完成：{total_frames} 帧 / {size_mb:.1f} MB / {time.perf_counter() - started:.0f}s")


def _assert_clip_sequence(scenes: list, clip_paths, fps: int) -> None:
    """合流前自检：镜数一致、顺序与 storyboard 一致、每段时长对得上、总长对得上时间轴。

    EP04 v2 的 47.30s 成片就是缺了这道闸：S04/S05 在合流里被吞掉，脚本照常往下跑，
    最后只表现为"38 秒处 S03 直接跳到 S06"。
    """
    if len(clip_paths) != len(scenes):
        raise RuntimeError(f"片段数 {len(clip_paths)} != 场次数 {len(scenes)}：有镜头没抓到")
    tol = max(2.0 / max(1, fps), 0.05)
    expect = total = 0.0
    for scene, clip in zip(scenes, clip_paths):
        if scene["id"] not in clip.name:
            raise RuntimeError(f"片段顺序错位：{clip.name} 不是 {scene['id']}")
        want = float(scene["end"]) - float(scene["start"])
        got = probe_duration_sec(clip)
        if abs(got - want) > tol:
            raise RuntimeError(
                f"{scene['id']} 片段 {got:.2f}s 与时间轴 {want:.2f}s 不符（差 {got - want:+.2f}s）"
            )
        expect += want
        total += got
    if abs(total - expect) > tol * max(1, len(scenes)):
        raise RuntimeError(f"各镜合计 {total:.2f}s 与时间轴 {expect:.2f}s 不符")
    log("[CHECK] 镜头齐全且按序：" + " → ".join(
        f"{s['id'][:3]}({float(s['end']) - float(s['start']):.2f}s)" for s in scenes
    ) + f" = {total:.2f}s")


def clip_ok(path: Path, scene: dict, fps: int, setup: dict = None) -> bool:
    """增量续跑：已存在且时长接近预期的片段直接复用。"""
    if FORCE or FRAME_LIMIT > 0 or not path.exists() or path.stat().st_size < 20000:
        return False
    # "叠底片 -> 纯页面"的改版：旧片段上还压着实拍底片，时长又刚好够，只看时长会静默复用它
    # （S04 从"船体底片"改成纯蓝图页就踩这个坑）。本版不再合成底片时，只要片段旁边还留着
    # .bgkey 指纹，就说明上一版是叠底片抓的 -> 必须重抓；重抓结束会顺手删掉这份陈旧指纹
    # （见 capture_scene_video），所以下一轮不会反复重渲这一镜。
    if setup is not None and not setup.get("bg_clip") and path.with_suffix(".bgkey").exists():
        return False
    # 页面改版后，旧片段可能仍满足时长容差（例如只调整了布局/文案）；按源文件 mtime 失效，
    # 避免最终渲染静默复用旧版排版。
    src = ROOT / str(scene.get("source", ""))
    if src.is_file() and src.stat().st_mtime > path.stat().st_mtime + 1e-6:
        return False
    got = probe_duration_sec(path)
    want = float(scene["end"]) - float(scene["start"])
    # 容差收紧到约 1.5 帧：音频重排后每场时长会变，旧片段哪怕只差 0.1~0.2s，
    # 多场累积也会让画面/旁白/字幕整体漂移。
    return abs(got - want) < max(1.5 / max(1, fps), 0.02)


def _ass_time(seconds: float) -> str:
    """秒 -> ASS 时间戳 H:MM:SS.cc"""
    centis = int(round(max(0.0, seconds) * 100))
    hour, centis = divmod(centis, 360000)
    minute, centis = divmod(centis, 6000)
    sec, centis = divmod(centis, 100)
    return f"{hour}:{minute:02d}:{sec:02d}.{centis:02d}"


def _srt_time(stamp: str) -> float:
    m = re.match(r"\s*(\d+):(\d{2}):(\d{2})[,.](\d{1,3})", stamp)
    if not m:
        raise ValueError(f"无法解析 SRT 时间戳: {stamp!r}")
    h, mi, se, ms = m.groups()
    return int(h) * 3600 + int(mi) * 60 + int(se) + int(ms.ljust(3, "0")) / 1000.0


def _disp_width(text: str) -> float:
    """显示宽度：CJK 记 1.0、ASCII 记 0.55（Microsoft YaHei 下的粗略字宽比）。"""
    return sum(0.55 if ord(ch) < 128 else 1.0 for ch in text)


def _wrap_cjk_lines(text: str, limit: float = 18.0) -> list:
    """按显示宽度硬换行，返回行列表（CJK 记 1.0、ASCII 记 0.55）。

    libass 对"没有空格的中文长句"不会自动断行（它只在空格 / 西文词边界换行），
    SRT 里一整句 60 个汉字会被铺成一行直接溢出 1080 画幅两端，所以这里自己断行：
    18 个字宽 ≈ 792px，留足 MarginL/R 余量；行首禁止出现收尾标点，避免"逗号换行"。
    """
    closing = "，。、；：！？）》〉”’%」』"
    lines, cur, width = [], [], 0.0
    for ch in text:
        w = 0.55 if ord(ch) < 128 else 1.0
        if cur and width + w > limit and ch not in closing:
            lines.append("".join(cur))
            cur, width = [], 0.0
        cur.append(ch)
        width += w
    if cur:
        lines.append("".join(cur))
    # 尾行只剩"——"这类装饰时单独成行会在屏幕上闪一下（_chunk_cue 会把它切成独立一段），
    # 这里从前一行尾部匀几个字过来，让最后一行至少 5 个字宽（未超 limit，画面不变宽）。
    while (len(lines) >= 2 and _disp_width(lines[-1]) < 5
           and _disp_width(lines[-2]) > 6):
        lines[-1] = lines[-2][-1] + lines[-1]
        lines[-2] = lines[-2][:-1]
    return [ln for ln in lines if ln]


def _wrap_cjk(text: str, limit: float = 18.0) -> str:
    """按显示宽度硬换行，用 ASS 的 \\N 断行（单段文本用）。"""
    return "\\N".join(_wrap_cjk_lines(text, limit))


def _chunk_cue(lines: list, t0: float, t1: float, max_lines: int = 2):
    """把超过 max_lines 行的字幕拆成多段顺序播放，时间按显示宽度比例切分。

    1080x1920 竖屏上一条字幕最多舒服地读 2 行；铺到 3~4 行时会从字幕带一路顶到画面
    中心（EP04 v2 的 S01 就是 4 行大字压在 5K 标尺 / HADAL / K-129 目标框上）。这里
    把行按 max_lines 分组，各组独占原条目的一个子时间窗：
      · 文字不增不减，起止点首尾严格对接原条目（t0 … t1），总时长零漂移；
      · 组内时间按该组显示宽度占比分配，读得多的停留更久；
      · 单段（≤ max_lines 行）原样返回，不做任何切分。
    返回 [(行列表, 起, 止), ...]。
    """
    if not lines:
        return [([], t0, t1)]
    if len(lines) <= max_lines:
        return [(lines, t0, t1)]
    # 前端少排、后端多排（front-light）：seg = remaining // left_groups，最后一组自然吃掉余数。
    # 这样"18/18/2"会分成 [18] + [18,2]，而不是 [18,18] + [2]（后者只剩两三个字却独占一段时间）。
    n_groups = max(1, math.ceil(len(lines) / max_lines))
    groups, taken = [], 0
    while taken < len(lines):
        left_groups = n_groups - len(groups)
        seg = max(1, min(max_lines, (len(lines) - taken) // left_groups))
        groups.append(lines[taken:taken + seg])
        taken += seg
    total = sum(_disp_width(line) for line in lines) or 1.0
    out, cursor, span = [], float(t0), max(0.0, float(t1) - float(t0))
    for i, group in enumerate(groups):
        if i == len(groups) - 1:
            nxt = float(t1)
        else:
            share = sum(_disp_width(line) for line in group) / total
            nxt = cursor + span * share
        out.append((group, cursor, nxt))
        cursor = nxt
    return out


def make_margin_lookup(old_scenes: list):
    """按"旧分镜时间"返回该条字幕应该用的 MarginV（0 = 用 Style 默认值）。

    SRT 的每一条字幕都落在某一镜的时间窗里，而字幕底边是按镜排的：S01 剖面图的刻度行
    一直铺到 y≈1336，用默认的 MarginV=470（底边 y≈1436）会把这些数据压住，所以在
    SCENE_SETUP 里给 S01 单独写了 sub_margin_v=269（bottom:14%，底边 y≈1651）。
    """
    spans = []
    for scene in old_scenes or ():
        setup = SCENE_SETUP.get(scene.get("id")) or {}
        margin = setup.get("sub_margin_v")
        if margin:
            spans.append((float(scene["start"]), float(scene["end"]), int(margin)))

    def lookup(t: float) -> int:
        for a, b, margin in spans:
            if a - 1e-6 <= float(t) <= b + 1e-6:
                return margin
        return 0        # 0 = 交给 Style 的 MarginV（默认 470 / bottom:24.5%）

    return lookup


def srt_to_ass(srt_path: Path, ass_path: Path, font_size: int = 52, margin_v: int = 470,
               warp=None, margin_fn=None) -> int:
    """SRT -> 带显式画布尺寸的 ASS，保证字号/边距按 1080x1920 的真实像素落位。

    libass 解析纯 SRT 时用的是默认虚拟画布 384x288，FontSize 与 MarginV 都要乘 6.67
    才是屏幕像素 —— 原脚本 FontSize=15 / MarginV=240 实际等于 ~100px 字号、字幕底边
    停在 1920-1600=320px 处，正好糊在顶部标题栏上。这里显式声明 PlayResX/Y=1080x1920：
      · FontSize 52 -> libass 实际字高 ≈43px（实测字号 ×0.82 = 屏幕像素），
        落在要求的 42~46px 区间内
      · MarginV 470px -> 实测字幕底边 y≈1436（距画面底部约 24.5%，即 bottom: 24.5% 锚点）
        S07/S04 等页面底部的卡片与图纸页脚已相应上移，落点在"中下部安全区 + 零遮挡"
      · Alignment 2（底部居中，多行向上堆叠）+ 手工断行（见 _wrap_cjk 的 \\N）
      · 每条最多 2 行：超过 2 行的条目由 _chunk_cue 拆成多段顺序播放（时间按字宽切分），
        避免 3~4 行大字从字幕带一直顶到画面中心
      · margin_fn(t) 可按"旧分镜时间"覆盖该条的 MarginV（S01 用它把字幕压到 bottom:14%）
    """
    raw = srt_path.read_text(encoding="utf-8-sig")
    header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        "PlayResX: 1080\n"
        "PlayResY: 1920\n"
        "WrapStyle: 0\n"
        "ScaledBorderAndShadow: yes\n"
        "YCbCr Matrix: TV.709\n"
        "\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        f"Style: JWSub,Microsoft YaHei,{font_size},&H00FFFFFF,&H00FFFFFF,&H00080B12,&H66080B12,"
        f"0,0,0,0,100,100,1,0,1,2.6,1.2,2,90,90,{margin_v},1\n"
        "\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )
    events, cues, source_cues = [], 0, 0
    for block in re.split(r"\r?\n\s*\r?\n", raw.strip()):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        arrow = next((i for i, ln in enumerate(lines) if "-->" in ln), None)
        if arrow is None:
            continue
        left, _, right = lines[arrow].partition("-->")
        raw_start, raw_end = _srt_time(left), _srt_time(right)
        raw_body = "\\N".join(lines[arrow + 1:]) or " "
        # ASS 里 {} 是内联标签分隔符，正文里要替换掉，避免被当成样式指令吞掉
        raw_body = raw_body.replace("{", "（").replace("}", "）")
        wrapped = [ln for part in raw_body.split("\\N") for ln in _wrap_cjk_lines(part)]
        # 该条字幕的底边：0 = 用 Style 默认（bottom:24.5%），否则用分镜覆盖值（S01=269）
        cue_margin = int(margin_fn(raw_start)) if margin_fn else 0
        source_cues += 1
        for group, c0, c1 in _chunk_cue(wrapped, raw_start, raw_end, max_lines=2):
            start, end = c0, c1
            if warp is not None:
                start, end = warp(c0), warp(c1)
            body = "\\N".join(group) or " "
            events.append(
                f"Dialogue: 0,{_ass_time(start)},{_ass_time(end)},JWSub,,0,0,{cue_margin},,{body}"
            )
            cues += 1
    if not cues:
        raise RuntimeError(f"字幕文件没有解析出任何条目: {srt_path}")
    if cues != source_cues:
        log(f"[SUBS] 超过 2 行的条目自动拆段：{source_cues} 条 SRT -> {cues} 条 ASS 事件")
    ass_path.parent.mkdir(parents=True, exist_ok=True)
    ass_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return cues


def _concat_clips(clip_paths, fps: int = 60) -> Path:
    """按顺序把逐镜片段编成一条连续视频流，并断言总时长 = 各段时长之和。

    ⚠ 不能用 `-f concat -c copy`：各镜头虽然都是 1080x1920/60fps，但 h264 的 SPS、
    time_base 与容器时长并不完全一致（叠底片的镜头还多经过一次 filter_complex 编码），
    stream copy 的 concat 在这种输入上会静默丢段 —— EP04 v2 成片就是这样把 S04/S05
    两整镜吞掉、只剩 47.30s 的。这里改成 filter 级 concat：先逐路 fps/setsar/pix_fmt
    归一化，再 concat=n=N:v=1 串起来，一帧不少、时间戳严格连续。
    """
    if not clip_paths:
        raise RuntimeError("没有可合并的镜头片段")
    inputs, chains, labels = [], [], []
    for i, clip in enumerate(clip_paths):
        if not clip.exists() or clip.stat().st_size < 20000:
            raise RuntimeError(f"镜头片段缺失或过小：{clip}")
        inputs += ["-i", str(clip)]
        chains.append(f"[{i}:v]fps={int(fps)},setsar=1,format=yuv420p[v{i}]")
        labels.append(f"[v{i}]")
    chains.append(f"{''.join(labels)}concat=n={len(clip_paths)}:v=1:a=0[vall]")

    raw_concat = BUILD_DIR / "raw_concat.mp4"
    log(f"[CONCAT] 合并 {len(clip_paths)} 段镜头（filter concat · 统一 {int(fps)}fps/SAR）...")
    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", *inputs,
         "-filter_complex", ";".join(chains), "-map", "[vall]",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "16",
         "-pix_fmt", "yuv420p", "-r", str(int(fps)), "-movflags", "+faststart",
         str(raw_concat)],
        check=True,
    )
    got = probe_duration_sec(raw_concat)
    want = sum(probe_duration_sec(c) for c in clip_paths)
    log(f"[CONCAT] 合并完成 · {got:.2f}s（{len(clip_paths)} 段合计 {want:.2f}s）")
    if got < want - max(3.0 / max(1, fps), 0.10):
        raise RuntimeError(
            f"合流丢段：输出 {got:.2f}s < 各段合计 {want:.2f}s —— 拒绝输出残缺成片"
        )
    assert_frames_visible(raw_concat, samples=9, min_luma=4.0, min_visible=0.8,
                          label="合流")
    return raw_concat


def _mix_graph(audio_plan: dict, base: int = 0):
    """构造旁白 + BGM 的输入与滤镜链。

    base = 输入流起始下标（音画同命令时为 1，纯音频渲染时为 0）。
    返回 (inputs, filters, labels, total, bgm)。
    """
    inputs, filters, labels = [], [], []
    rows = audio_plan["rows"]
    for i, row in enumerate(rows):
        inputs += ["-i", str(row["voice"])]
        # 每路旁白按 speech_start 延迟进入，统一 atempo 后与 BGM 无损叠加
        delay_ms = max(0, int(round(float(row["speech_start"]) * 1000)))
        chain = f"[{base + i}:a]aformat=sample_rates=44100:channel_layouts=stereo"
        tempo = float(row["tempo"])
        if abs(tempo - 1.0) > 0.005:
            chain += f",atempo={tempo:.4f}"
        chain += f",volume=1.15,adelay={delay_ms}|{delay_ms}[vc{i}]"
        filters.append(chain)
        labels.append(f"[vc{i}]")

    total = float(audio_plan["total"])
    bgm = audio_plan.get("bgm")
    if bgm:
        bgm_idx = base + len(rows)
        inputs += ["-i", str(bgm)]
        filters.append(
            f"[{bgm_idx}:a]aformat=sample_rates=44100:channel_layouts=stereo,"
            f"atrim=0:{total:.3f},asetpts=PTS-STARTPTS,"
            f"afade=t=in:st=0:d=1.2,afade=t=out:st={max(0.0, total - 2.0):.3f}:d=2.0,"
            f"volume=0.22[bgm]"
        )
        labels.append("[bgm]")

    filters.append(
        f"{''.join(labels)}amix=inputs={len(labels)}:duration=longest:"
        f"dropout_transition=0:normalize=0,"
        f"apad=whole_dur={total:.3f},atrim=0:{total:.3f},alimiter=limit=0.90[afinal]"
    )
    return inputs, filters, labels, total, bgm


def build_audio_mix(audio_plan: dict, out_path: Path) -> Path:
    """单独渲染一条无损音轨（PCM），最后一步再一次性编码 AAC 192k —— 避免二次有损转码。"""
    inputs, filters, _labels, total, bgm = _mix_graph(audio_plan, base=0)
    log(
        f"[MIX] {len(audio_plan['rows'])} 路旁白 + {'BGM' if bgm else '无 BGM'} · "
        f"atempo={audio_plan['tempo']:.3f} · PCM 直出 · 总长 {total:.2f}s"
    )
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

    dips 里是接缝的绝对时刻（S04 -> S05）。做法是在**同一条视频流上串联两个 fade**：
    先 `fade=out`（从 cut-0.25s 起 0.25s 出黑），紧接着 `fade=in`（cut 起 0.25s 入黑）——
    帧数、PTS 一帧不动，所以旁白/字幕时间轴零漂移。

    ⚠ 两个 fade 必须带 `enable='between(t,..)'`：fade 在时间窗之外是**填黑**，不是直通。
      裸串联会让 fade=in 把 cut 之前全部刷黑、fade=out 把 cut 之后全部刷黑 ——
      EP04 v3 输出 105.00s 纯黑成片（video_subbed.mp4 只有 0.51MB）就是这个原因。
      带 enable 后只有 [cut-0.25, cut+0.25] 这 0.5s 变暗，其余帧原样透传
      （fade 声明了 AVFILTER_FLAG_SUPPORT_TIMELINE_GENERIC；已用 lavfi testsrc 验证）。
    ⚠ 另两种写法已废弃：
      · xfade 会让两段重叠 0.5s，总长变短；
      · split -> trim 两侧 fade -> concat（EP04 v2 的写法）名义上守恒，实测却把
        102.10s 的合流输出成 47.30s（S04/S05 整镜消失、再被 -shortest 硬切），不要回头用。
    结束前会断言输出时长 ≈ 输入时长，并对成片抽帧算平均亮度 —— 短了、黑了都抛错，
    绝不产出残缺/黑屏成片。
    """
    ass_escaped = ass_path.as_posix().replace(":", "\\:")
    out_path = BUILD_DIR / "video_subbed.mp4"
    src_len = probe_duration_sec(raw_concat)

    cut = None
    for t in dips or ():
        cand = round(float(t) * fps) / fps          # 对齐到帧边界
        if 1.0 < cand < src_len - 1.0:
            cut = cand
            break

    if cut is None:
        graph = f"[0:v]ass='{ass_escaped}'[vfinal]"
        log("[SUBS] 烧录字幕 + 终版视频编码 ...")
    else:
        half = BG_FADE_SEC / 2.0
        fade_out_st = max(0.0, cut - half)
        fade_in_end = cut + half
        # ⚠ 两个 fade 必须各自带 enable 时间线：fade 在窗口之外是"填黑"而不是直通，
        #   裸串联 fade=out@cut-0.25 + fade=in@cut 会把画面前后两侧全部刷黑（整片纯黑）。
        graph = (
            f"[0:v]ass='{ass_escaped}',"
            f"fade=t=out:st={fade_out_st:.3f}:d={half:.3f}:"
            f"enable='between(t,{fade_out_st:.3f},{cut:.3f})',"
            f"fade=t=in:st={cut:.3f}:d={half:.3f}:"
            f"enable='between(t,{cut:.3f},{fade_in_end:.3f})'[vfinal]"
        )
        log(f"[SUBS] 烧录字幕 + {cut:.2f}s 处 {BG_FADE_SEC:.2f}s 深海暗场过渡"
            f"（同流 fades + enable 时间线：只有 {fade_out_st:.2f}~{fade_in_end:.2f}s 变暗，"
            f"其余帧直通，总长不变）...")

    subprocess.run(
        [FFMPEG, "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw_concat),
         "-filter_complex", graph, "-map", "[vfinal]",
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
    # 画面守卫：时长对不代表有画面（fade 填黑事故就是这样漏过所有断言的）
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
    EP04 v2 的 47.30s 成片就是视频流被截短、却照样被封装出去的结果
    （日志里只写"截到 102.10s"，实际画面早没了）。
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
    # 最后一道画面闸：封装用的是 -c:v copy，画面好坏完全取决于上一步，这里只做交付前确认
    assert_frames_visible(out_path, samples=9, min_luma=4.0, min_visible=0.7, label="成片")
    log(f"[OUT] 最终文件（完整路径）：{out_path}")
    return out_path


def concat_and_burn_subs(clip_paths, fps: int, audio_plan: dict, subtitle_warp=None,
                         dip_times=(), old_scenes=None) -> Path:
    if not audio_plan or not audio_plan.get("rows"):
        raise RuntimeError("终版混音缺少旁白计划，拒绝输出无声成片")

    raw_concat = _concat_clips(clip_paths, fps)

    # 字幕：SRT -> ASS（PlayRes 1080x1920，FontSize 52 ≈ 屏幕 43px，MarginV 470 → 底边 y≈1436）
    ass_path = BUILD_DIR / "ep04_subs.ass"
    # 逐镜覆盖字幕底边：S01 的剖面刻度和目标框铺到 y≈1336，必须压到 bottom:14%（269）
    margin_fn = make_margin_lookup(old_scenes) if old_scenes else None
    cues = srt_to_ass(SUBTITLE_PATH, ass_path, font_size=52, margin_v=470,
                      warp=subtitle_warp, margin_fn=margin_fn)
    log(f"[SUBS] 字幕转 ASS 完成：{cues} 条 · FontSize=52(≈43px) · "
        f"MarginV=470（底边 y≈1436，距底 24.5%）· S01 覆盖 269（底边 y≈1651，bottom:14%）")

    # 三段式：① 视频（烧字幕 + 暗场过渡）  ② 音频（PCM 混音）  ③ 显式映射封装
    video = render_subbed_video(raw_concat, ass_path, fps, dip_times)
    audio = build_audio_mix(audio_plan, BUILD_DIR / "audio_mix.wav")
    total = float(audio_plan["total"])
    out = mux_final(video, audio, total)
    log(f"[SUCCESS] 终版封装完成：{out.name}（{probe_duration_sec(out):.2f}s）")
    return out


async def launch_gpu_browser(pw):
    """优先用完整版 Chromium 的 new-headless（合成器完整，screenshot 能抓到 WebGL 画布），
    失败再退回 chrome-headless-shell。"""
    try:
        return await pw.chromium.launch(headless=True, channel="chromium", args=CHROME_ARGS)
    except Exception:
        return await pw.chromium.launch(headless=True, args=CHROME_ARGS)


async def main() -> int:
    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    if RENDER_LOG.exists():
        RENDER_LOG.unlink()
    # 成片路径：先锁定本次版本号（output/ 已有 v1/v2/... 一律不覆盖），再开始渲染，
    # 这样控制台一开始就能告诉用户"这一版会写到哪个文件"。
    if not (ONLY or SKIP_FINAL or FRAME_LIMIT > 0):
        allocate_final_video()
    log(f"[OUT] 本次运行中间产物 {BUILD_DIR}")

    sb = json.loads(STORYBOARD_PATH.read_text(encoding="utf-8-sig"))
    fps = int(sb.get("fps", 60))
    scenes = sb["scenes"]
    # 源头校验：分镜必须 S01 → S07 七镜齐全且按序（缺镜 / 乱序一律中止）
    if not ONLY:
        ids = [s.get("id") for s in scenes]
        if ids != CANONICAL_SCENE_ORDER:
            raise RuntimeError(
                "storyboard 场次与标准顺序不一致：\n"
                f"  实际 {ids}\n"
                f"  期望 {CANONICAL_SCENE_ORDER}"
            )
    if ONLY:
        picked = [s for s in scenes if s["id"] in ONLY or any(s["id"].startswith(o) for o in ONLY)]
        if not picked:
            raise RuntimeError(f"JW_ONLY={sorted(ONLY)} 未匹配任何场景（可用 id: {[s['id'] for s in scenes]}）")
        scenes = picked
    original_scenes = [dict(s) for s in scenes]
    audio_plan = None
    subtitle_warp = None

    # 音频优先：先拿到真实旁白、重排 7 场时长，再启动浏览器 —— 避免渲染 40 分钟后才发现缺音轨。
    target_total = float(sb.get("target_duration_sec", 95.0))
    if AUDIO_ONLY:
        audio_plan = await build_audio_timeline(scenes, target_total)
        write_audio_plan(audio_plan)
        for scene, row in zip(scenes, audio_plan["rows"]):
            log(f"[TIMELINE] {scene['id']} {row['start']:.2f} -> {row['end']:.2f}s（旁白 {row['raw']:.2f}s）")
        log(f"[DONE] 仅音频预检完成 · 总长 {audio_plan['total']:.2f}s · {BUILD_DIR / 'audio_plan.json'}")
        return 0

    if not (ONLY or SKIP_FINAL or FRAME_LIMIT > 0):
        audio_plan = await build_audio_timeline(scenes, target_total)
        write_audio_plan(audio_plan)
        for scene, row in zip(scenes, audio_plan["rows"]):
            scene["start"] = row["start"]
            scene["end"] = row["end"]
            log(f"[TIMELINE] {scene['id']} {row['start']:.2f} -> {row['end']:.2f}s（旁白 {row['raw']:.2f}s）")
        subtitle_warp = make_time_warp(original_scenes, scenes, OUTRO_TEXT_WINDOW_SEC)
        log(f"[TIMELINE] 重排完成 · 总长 {audio_plan['total']:.2f}s · 字幕按场景比例重映射"
            f"（片尾按 {OUTRO_TEXT_WINDOW_SEC:.1f}s 文案窗口线性拉到实际时长）")

    # 实拍底片素材归一化（xxx.mp4.mp4 -> 标准名），缺素材只警告不阻断
    bg_assets = ensure_bg_assets() if os.environ.get("JW_BG", "1").strip() != "0" else {}
    if bg_assets:
        log(f"[BG] 可用实拍素材 {len(bg_assets)}/{len(BG_STANDARD_NAMES)}："
            f"{', '.join(sorted(bg_assets))}")

    log(f"EP04 渲染开始 · {len(scenes)} 场 · {fps} fps · ffmpeg={FFMPEG}"
        + (f" · 探针模式 FRAME_LIMIT={FRAME_LIMIT}" if FRAME_LIMIT else "")
        + (f" · JW_ONLY={[s['id'] for s in scenes]}" if ONLY else ""))

    clip_paths = []
    async with async_playwright() as pw:
        browser = await launch_gpu_browser(pw)
        context = await browser.new_context(
            viewport={"width": 1080, "height": 1920}, device_scale_factor=1
        )
        page = await context.new_page()

        # storyboard.json 的 3D 锚点指示牌（scene.callouts）一次性注入页面全局变量，
        # 页面按 ?scene=<id> 取用 —— 分镜文件是唯一真源，页面里那份只是兜底默认值。
        callout_map = {s["id"]: s["callouts"] for s in scenes if isinstance(s.get("callouts"), list)}
        if callout_map:
            await page.add_init_script(
                "window.__HUD_CALLOUTS_MAP = %s;" % json.dumps(callout_map, ensure_ascii=False)
            )
            log(
                "[CALLOUTS] 注入 3D 锚点标签 %d 条 / %d 场"
                % (sum(len(v) for v in callout_map.values()), len(callout_map))
            )

        page.on("pageerror", lambda e: log(f"  [pageerror] {e}"))
        page.on("console", lambda m: log(f"  [console.{m.type}] {m.text}") if m.type == "error" else None)

        for scene in scenes:
            setup = SCENE_SETUP.get(scene["id"])
            if not setup:
                raise RuntimeError(f"storyboard 里的场景 {scene['id']} 没有渲染配置（SCENE_SETUP 缺失）")
            clip = BUILD_DIR / f"{scene['id']}.mp4"
            log(f"[SCENE] {scene['id']}  {scene['start']}s -> {scene['end']}s  ({scene['source']})")

            # 实拍底片：按本场真实时长生成/复用（S01/S05 单向一镜到底，S06 往返循环）
            bg_clip = None
            if setup.get("bg"):
                bg_cfg = dict(setup["bg"])
                bg_path = bg_assets.get(str(bg_cfg.get("file")))
                if bg_path and bg_path.exists():
                    bg_cfg["path"] = bg_path
                    bg_clip = build_bg_clip(
                        bg_cfg, float(scene["end"]) - float(scene["start"]), scene["id"])
                    setup = {**setup, "bg": bg_cfg, "bg_clip": bg_clip}
                else:
                    log(f"  [BG][WARN] {scene['id']} 缺少素材 {bg_cfg.get('file')}，这一镜退回纯 UI")
                    setup = {k: v for k, v in setup.items() if k != "bg"}

            if (clip.exists() and bg_clip is not None
                    and bg_clip.stat().st_mtime > clip.stat().st_mtime + 1e-6):
                # 底片刚重建/换了节奏（例如时长变了重做循环），这一镜必须重抓
                log("  [BG] 底片比已有片段新 -> 强制重抓这一镜")
                await capture_scene_video(page, scene, setup, clip, fps)
            elif bg_clip is not None and _bg_key_changed(clip, setup):
                # 调色/遮罩/混合模式写在脚本里，页面 mtime 不会变 —— 靠 .bgkey 指纹失效
                log("  [BG] 底片合成参数（veil/blend/grade）变了 -> 强制重抓这一镜")
                await capture_scene_video(page, scene, setup, clip, fps)
            elif clip_ok(clip, scene, fps, setup):
                log(f"  [reuse] 复用已有片段 {clip.name}（JW_FORCE=1 可强制重渲）")
            else:
                await capture_scene_video(page, scene, setup, clip, fps)
            clip_paths.append(clip)

        await browser.close()

    if SKIP_FINAL or FRAME_LIMIT > 0 or ONLY:
        log("探针模式：跳过合并与字幕烧录。")
        log("[DONE] 探针帧见 " + str(PROBE_DIR))
        return 0

    # 合流前最后一道闸：七镜必须一个不少、顺序正确、每段长度与时间轴一致。
    # （EP04 v2 就是这里没有校验，S04/S05 丢了也照样输出 47.3s 成片。）
    _assert_clip_sequence(scenes, clip_paths, fps)

    # S04 -> S05 的深海暗场过渡：接缝取 S05 场次的起点（绝对时间）
    dip_times = [float(r["start"]) for r in audio_plan["rows"] if r["id"] == "S05_CLAW_FRACTURE"]
    out = concat_and_burn_subs(clip_paths, fps, audio_plan, subtitle_warp, dip_times,
                               old_scenes=original_scenes)
    log(f"[SUCCESS] 成片已输出：{out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

