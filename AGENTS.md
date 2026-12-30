# Repository Agent Instructions

## 自动化评审与工具调用硬规则（Domino-Gate 2.2）

- 音视频探测、响度校验、片尾裁切必须走 `ffmpeg-skill` / `domino_gate.py`（禁止手写裸 ffmpeg regex 解析，严禁响度解析失败默认兜底 `-14.0 LUFS`）。
- Phase A 默认 TTS 引擎保持 `edge`，切换统一走 `.env` 的 `TTS_PROVIDER` 或命令行 `--tts {edge,deepseek,volc}`；严禁把真实 API Key 或 `.env` 提交进 Git。
- 新增图表、动态数字卡片或转场前，先查 `hyperframes-registry` 复用组件思路或源码，保持统一纯 `1920×1080` 横屏、`map_v5_kit.js` 风格与 `>=16px` 字号。
- **第二季过审标杆模板（S02E07 `v4_2` 定版，2026-12-30）**：后续各集默认参照 `anomaly-coordinates/knowledge/异常坐标-第二季制作规则.md` 第九节执行——七段 ~22 镜问题链结构、`bright` + `ep12_natural` 真卫星底图占比 `>= 70%`（严禁居中 PPT 黑/白框）、正北朝上零缺图（`gw_ratio=0.00`）、跨镜 `xfade 0.45–0.60s`、元素 `0.25–0.35s` 淡入淡出、浮点防抖文字、主字幕 `64px`（`sub_bottom: 996`）、收尾前 `2.0s` 静音窗及同构图闭环；成片超 200 MB 时可按 `libx264 -preset slow -crf 21 -maxrate 5500k -c:a copy -movflags +faststart` 另存压缩版（不覆盖原片）。
- 视觉布局、口播画图与零抖帧铁律（`R-LAY-08` / `R-LAY-09` / `R-VIS-10` / `R-MAP-11` / `R-MAP-12` / `R-TYP-13` / `R-VIS-14` / `Y-VIS-15` / `Y-VIS-16`）：所有顶部 HUD 卡片/图表必须位于水印下方（`y >= 64px`）且全片水印固定 `top: 14px, left: 72px` 严禁跨镜跳动或遮挡；宽度 `>= 55%` 的主横幅及多列卡片组必须严格水平居中（左右留白差 `<= 16px`），左侧浮窗卡片宽度严禁超过 `380px`（35% 屏宽）以防压盖地图中心主体，相邻卡片与大字读数间距 `>= 20px`；严禁在 `seek()` 内逐帧调用 `map.jumpTo()` 或在 Python/OpenCV 中用半分辨率整数坐标光栅化湖泊/多边形掩码（须用 2× 超采样离屏快照 + 浮点 `setTransform`，OpenCV 多边形/折线须全分辨率 + `shift=4` 亚像素抗锯齿），`drawPill()` 带框标签须将框体锁死在整数屏幕坐标（仅引线追踪移动锚点）杜绝中文字体微颤；动态滚动数字严禁硬编码静态换算副标题；折线图卡片须配齐坐标轴网格、里程碑节点与渐暗面积填充；口播提到具体动作或地标（如水浇、土埋、图书馆、市政厅、警务巡逻、渔船等）时，地图上须同步绘制对应具象动效或图标徽章，禁止纯文字干等。
- 不改动现有自动多发脚本（`sau_wrapper.py`、`login_cookie.py`、`fetch_metrics_playwright.py`），不安装 Playwright 或 `social-auto-upload`，不自行执行 `git commit`。

---

# 云端-本地 AI 协作说明（2026-12-25，老板批准）

## 项目是什么

《异常坐标》地图推演短视频系列：坐标挖掘 → 考据 → 剧本 → 配音 → HTML 地图动画逐帧渲染 → 双轨成片（9:16 主发抖音 + 16:9）。第二季标准：180 秒七段式、东方浩然主声、map_v5 视觉。

## 协作分工（谁干什么）

- **云端调度 wjr + 12 角色**：选题（雷达）、考据（老图）、剧本（妙笔）、分镜（阿镜）、配音制作（小匠）、排期（小播）、运营（阿粉）、数据（乔巴）；评审三岗：**阿眸评视觉/成片、阿码评代码、阿聆评音频**，只有打回权。
- **本地反重力 Antigravity（主力执行）**：渲染执行、改场景/引擎代码、补质检 profile、组件扩充。按 `tasks/` 任务单干活。
- **本地 WorkBuddy（免费档）**：只做企业微信遥控启动与轻量文件活，不派复杂任务（省额度）。
- **老板 JUNREN**：唯一拍板人——剧本定稿、音轨确认、发布时间、推送/合并。任何 AI 不得代拍。

## 仓库结构

- `anomaly-coordinates/engine/`：渲染引擎三层——引擎层（render.py/pipeline.py/guards.py/config.py）、组件层（components/scene_kit.js + registry.json）、数据层（每集 episode.json）。新集填配置选组件，不复制分叉脚本。
- `anomaly-coordinates/data/episodes/<集>/render_v2/`：每集渲染资产（episode.json、timeline.json、scenes/、audio/、qa/）。
- `domino_gate.py`：Domino-Gate 质检门（STRICT）。
- `tasks/`：云端派给本地 AI 的任务单；`tasks/results/`：本地执行结果回写。
- 仓库根 `一键渲染S02E01.bat/.sh`：一键入口（还原音轨→装依赖→探针→全量→质检）。

## 引擎命令

```bash
cd anomaly-coordinates
python -m engine.render --episode s02_ep01 --check            # 配置+防坑扫描
python -m engine.render --episode s02_ep01 --probe            # 每镜3帧探针图
python -m engine.render --episode s02_ep01 --full --approved  # 双轨全量+质检
python -m engine.render --episode s02_ep01 --full --approved --only 1-1,5-8 --force  # 单镜重渲
```

## 任务单模式流程

1. 云端调度把任务单写进 `tasks/` 并推送；老板本地 `git pull`。
2. 本地 AI 读本文件 + `tasks/` 最新任务单，严格按单执行（目标/输入/步骤/验收/回写格式都在单里）。
3. 结果写回 `tasks/results/<任务单名>-result.md`（附实测数据、产物路径、截图说明），commit + push 回仓库。
4. 云端评审（阿眸/阿码/阿聆按类型）→ 调度汇总 → 老板拍板。打回的任务单会更新后重派，同一问题最多两轮，第三轮升级老板裁决。

## 铁律（所有 AI 共同遵守）

1. **音轨先行**：先确认音轨，画面时间轴完全跟音轨走，不许画面反过来改音轨时长。
2. **读音纠偏**：地壳 dìqiào→合成文本用「帝窍」，洋壳→洋窍、陆壳→陆窍、岩壳→岩窍（窍 qiào）；严禁旧口径「帝确/洋确/陆确/岩确」。字幕保留规范汉字。
3. **安全区逐帧实测**：分镜写 SAFE 区不算，渲染后逐帧实测零越界才算（竖屏避右侧按钮列+底部 22%，标注 ≥16px）。
4. **通过必须附实测数据**：响度、时长、帧数、越界帧数等测不出来 = FAIL；严禁响度解析失败兜底 -14.0；严禁 queue/报告写「已过 QA」而无实测支撑（第一季假通过教训）。
5. **密钥不进仓库、不进聊天**：API Key 只放本地 `.env`；`.env` 永不提交。
6. **禁动受保护脚本**：`sau_wrapper.py`、`login_cookie.py`、`fetch_metrics_playwright.py` 不改、不跑、不装 social-auto-upload。
7. **发布与推送老板拍板**：任务单授权范围内的结果回写 push 可以；对外发布、合并主分支之外的重大变更，先报老板。
8. **字幕规则**：单行 ≤16 字、禁孤立标点、禁词内断行、禁纠偏字进硬字幕。

## 音轨 base64 分片说明

定版音轨 mp3 因推送通道不支持二进制，以 `*.mp3.b64.part00..14` 分片存放在集数 `render_v2/audio/`。一键脚本第 0 步自动拼回 mp3 并打印 sha256（S02E01 应为 `eb0088a87750defaa517765159f6df808c6d000c58d54d52e809fb9b3990cdd5`）；手动还原：拼接所有 part 文本后 base64 解码。mp3 本体不提交 Git（.gitignore 已忽略，定向例外仅云端克隆使用）。

## 本地渲染依赖说明

上文「不安装 Playwright」指云端/发布侧环境；**本地渲染机**按任务单与 `render_v2/requirements.txt` 安装 Playwright + Chromium 属授权范围（逐帧截图必需）。
