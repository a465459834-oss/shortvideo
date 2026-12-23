# Repository Agent Instructions

## 自动化评审与工具调用硬规则（Domino-Gate 2.2）

- 音视频探测、响度校验、片尾裁切必须走 `ffmpeg-skill` / `domino_gate.py`（禁止手写裸 ffmpeg regex 解析，严禁响度解析失败默认兜底 `-14.0 LUFS`）。
- Phase A 默认 TTS 引擎保持 `edge`，切换统一走 `.env` 的 `TTS_PROVIDER` 或命令行 `--tts {edge,deepseek,volc}`；严禁把真实 API Key 或 `.env` 提交进 Git。
- 新增图表、动态数字卡片或转场前，先查 `hyperframes-registry` 复用组件思路或源码，保持统一纯 `1920×1080` 横屏、`map_v5_kit.js` 风格与 `>=16px` 字号。
- 视觉布局、口播画图与零抖帧铁律（`R-LAY-08` / `R-LAY-09` / `R-VIS-10` / `R-MAP-11` / `R-MAP-12` / `R-TYP-13` / `R-VIS-14` / `Y-VIS-15` / `Y-VIS-16`）：所有顶部 HUD 卡片/图表必须位于水印下方（`y >= 64px`）且全片水印固定 `top: 14px, left: 72px` 严禁跨镜跳动或遮挡；宽度 `>= 55%` 的主横幅及多列卡片组必须严格水平居中（左右留白差 `<= 16px`），左侧浮窗卡片宽度严禁超过 `380px`（35% 屏宽）以防压盖地图中心主体，相邻卡片与大字读数间距 `>= 20px`；严禁在 `seek()` 内逐帧调用 `map.jumpTo()` 或在 Python/OpenCV 中用半分辨率整数坐标光栅化湖泊/多边形掩码（须用 2× 超采样离屏快照 + 浮点 `setTransform`，OpenCV 多边形/折线须全分辨率 + `shift=4` 亚像素抗锯齿），`drawPill()` 带框标签须将框体锁死在整数屏幕坐标（仅引线追踪移动锚点）杜绝中文字体微颤；动态滚动数字严禁硬编码静态换算副标题；折线图卡片须配齐坐标轴网格、里程碑节点与渐暗面积填充；口播提到具体动作或地标（如水浇、土埋、图书馆、市政厅、警务巡逻、渔船等）时，地图上须同步绘制对应具象动效或图标徽章，禁止纯文字干等。
- 不改动现有自动多发脚本（`sau_wrapper.py`、`login_cookie.py`、`fetch_metrics_playwright.py`），不安装 Playwright 或 `social-auto-upload`，不自行执行 `git commit`。
