# Repository Agent Instructions

## 自动化评审与工具调用硬规则（Domino-Gate 2.2）

- 音视频探测、响度校验、片尾裁切必须走 `ffmpeg-skill` / `domino_gate.py`（禁止手写裸 ffmpeg regex 解析，严禁响度解析失败默认兜底 `-14.0 LUFS`）。
- Phase A 默认 TTS 引擎保持 `edge`，切换统一走 `.env` 的 `TTS_PROVIDER` 或命令行 `--tts {edge,deepseek,volc}`；严禁把真实 API Key 或 `.env` 提交进 Git。
- 新增图表、动态数字卡片或转场前，先查 `hyperframes-registry` 复用组件思路或源码，保持统一纯 `1920×1080` 横屏、`map_v5_kit.js` 风格与 `>=16px` 字号。
- 视觉布局铁律（`R-LAY-08` / `R-LAY-09` / `R-VIS-10` / `R-MAP-11`）：所有顶部 HUD 卡片/图表必须位于水印下方（`y >= 64px`）且全片水印固定 `top: 14px, left: 72px` 严禁跨镜跳动或遮挡；宽度 `>= 55%` 的主横幅及多列卡片组必须严格水平居中（左右留白差 `<= 16px`），相邻卡片与大字读数间距 `>= 20px`；特写镜头严禁射出离屏飞线且飞线终点标题避开入射象限；地图套件强制 `"raster-fade-duration": 0`、场景 `initCam` 与第 0 帧零跳变、片尾转场采用「全图划线 → 先快后慢（easeOutQuart）锁定」并在缩放期等待瓦片就绪。
- 不改动现有自动多发脚本（`sau_wrapper.py`、`login_cookie.py`、`fetch_metrics_playwright.py`），不安装 Playwright 或 `social-auto-upload`，不自行执行 `git commit`。
