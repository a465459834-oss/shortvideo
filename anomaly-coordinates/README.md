# 《异常坐标》自动化地图推演内容工厂 (`anomaly-coordinates`)

一套面向短视频（9:16 竖屏 1080×1920）与中长视频合集（16:9 横屏 1920×1080）的本地自动化内容生产流水线：**维基带坐标长尾挖掘 → 防撞车脉冲过滤 → 四幕破案剧本生成 → `edge-tts` 声画毫秒级同步 → 暗黑地图 + 动态折线图推演渲染与自动录屏**。

## 目录结构

```text
anomaly-coordinates/
├── config.yaml                          # 大模型 API（默认兼容 Ollama）、TTS、过滤阈值、知识库与录屏配置
├── requirements.txt                     # Python 依赖清单
├── knowledge/
│   └── production_playbook.md           # V2 电影级生产经验知识库（剧本/3D镜头/选图/配乐/质检铁律，自动注入新剧集生成）
├── data/
│   ├── topics.db                        # SQLite 选题与状态库（预置 Season 01 全部 12 期）
│   └── episodes/
│       └── ep01_lake_peigneur/          # EP 01《1980 美国佩尼厄湖“倒流”》完整可运行数据包
│           ├── timeline.json
│           └── script.md
├── scripts/
│   ├── 01_mine_topics.py                # 维基百科带坐标长尾挖掘 + 60 天区间/脉冲过滤 + 种子初始化
│   ├── 02_build_episode.py              # 大模型四幕剧本洗稿 + edge-tts 声画同步 + SRT 字幕导出
│   ├── 03_record_video.py               # Playwright 1080p 瓦片预热自动录屏（自动输出 MP4）
│   ├── 04_fetch_photos.py               # Wikimedia Commons 公有领域历史考据旧照自动抓取
│   └── 05_auto_edit.py                  # 双模式自动剪辑：FFmpeg 直出 final.mp4 + 剪映多轨草稿箱生成
├── assets/audio/                        # 无版权纪录片氛围 BGM 与节点切换音效（可随时自行替换）
├── renderer/
│   └── map_deduction_v2.html            # V2 暗黑地图推演引擎（1080p/双底图/安全区/动态折线与柱状图）
└── output/                              # 自动录屏底片、直出成片 final.mp4 与剪映草稿输出目录
```

## 快速开始

### 1. 安装依赖

```powershell
pip install -r requirements.txt
# 如需使用 03_record_video.py 自动录屏，请额外安装 Chromium 内核：
playwright install chromium
```

### 2. 初始化选题库（预置第一季 12 期）与长尾挖掘

```powershell
# 初始化 data/topics.db 并写入第一季 12 期种子选题
python scripts/01_mine_topics.py --init-only

# 在线挖掘英文维基百科 1900-2018 带坐标长尾词条（双向过滤 60d 浏览 6,000-30,000 且单日脉冲 <= 35%）
python scripts/01_mine_topics.py --mine
```

### 3. 预览第一期《1980 佩尼厄湖“倒流”》地图推演动画

- 直接双击打开 `renderer/map_deduction_v2.html`（已内置 EP 01 完整 5 节点数据与水深 3m → 60m 折线动画）。
- 常用快捷键：
  - `Space`：单步推进节点（跟着配音节奏录屏）
  - `A`：自动连续播放
  - `H`：隐藏 / 显示右上角控制台（录屏前按 `H`）
  - `V`：一键切换 `9:16`（1080×1920）与 `16:9`（1920×1080）
  - `B`：一键切换 **暗调卫星图** 与 **暗黑矢量底图**
  - `G`：显示 / 隐藏抖音与 YouTube Shorts 安全区参考线
  - `R`：重置回节点 01

### 4. 单期自动化生产（剧本 + 配音同步 + 录屏）

```powershell
# 方式 A：对已有 EP 01 数据包合成免费 edge-tts 纪录片配音、精确同步 duration 并生成 subtitles.srt
python scripts/02_build_episode.py --ep ep01 --tts-only

# 方式 B：调用大模型从零生成 EP 02 剧本、timeline.json、配音与字幕（先在 config.yaml 配置 Ollama 或云端 Key）
python scripts/02_build_episode.py --ep ep02

# 自动录制 1080p 地图底片
python scripts/03_record_video.py --ep ep01 --aspect 9:16

# 自动从 Wikimedia Commons 拉取 3 张公有领域历史考据旧照到 photos/
python scripts/04_fetch_photos.py --ep ep01

# 双模式一键自动剪辑：同时直出 final.mp4（含配音/字幕/考据画中画/BGM/音效）并生成剪映多轨草稿
python scripts/05_auto_edit.py --ep ep01 --mode both
```
