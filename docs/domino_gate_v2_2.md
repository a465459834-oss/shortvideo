# 《时空多米诺》自动化评审平台方案 2.2（完整版）

> 基于仓库 commit `5ba7977` 现状与 S01 EP06 实测数据整理的独立可执行规范。

## 1. 产品定位与边界
- **仓库基线**：commit `5ba7977`
- **流水线**：4 阶段全链路评审（Stage 1 选题与脚本预检 → Stage 2 音频与时间轴硬门禁 → Stage 3 视觉与成片预检 → Stage 4 排雷提示与发后复盘校准）
- **门禁档位**：2 档（红灯硬拦截 `BLOCKED` / 黄灯可强发 `PASS_WITH_OVERRIDE`）
- **账号风险**：0 封号风险（不装 Playwright、不接 `social-auto-upload`、不动 `sau_wrapper.py` / `login_cookie.py` / `fetch_metrics_playwright.py`、不新建 `FastAPI` 或 `review.db`）

## 2. 总体架构与文件映射
- `qa_config.yaml`：单一配置源（阈值 / 安全区 / 帧率稳定性 / 词库 / EP06 基线 / TTS 默认）
- `domino_gate.py`：统一 CLI 入口（`--episode <id> --mode FAST|STRICT`），通过 `subprocess` 调用 `ffmpeg-skill`（`probe.py` / `audio.py`）读取结构化 JSON，汇总红黄灯并输出 `visual_qa_report.json` 与写入 `publisher/metrics.db`
- `AGENTS.md`：仓库根目录硬规则
- `.env.example`：仅保留 TTS 环境变量占位符
- `anomaly-coordinates/scripts/run_visual_qa_v5.py`、`anomaly-coordinates/check_all.py`、`anomaly-coordinates/scripts/gatekeeper.py`、`anomaly-coordinates/scripts/visual_qa_check.py`：修复 P0 Bug 并统一读取 `qa_config.yaml`
- `publisher/metrics_store.py` + `publisher/metrics.db`：原地扩展 `gate_reviews` 表与 `episode_metrics` 关联字段
- `publisher/app.py`：保留 Streamlit 框架，新增红黄灯展示、黄灯 Override 备注录入、标题/封面预览与 48h/7d CSV 导入均值对比

## 3. 红灯 / 黄灯规则与 Override 协议
- **红灯（Hard Gate）**：`R-FACT-01`、`R-SAFE-02`、`R-AUD-03`、`R-VID-04`、`RED_FRAME_TIMING`、`R-LAY-05`、`R-TYP-06`、`R-END-07`、`R-LAY-08`（水印区零遮挡 `y >= 64px` 且全片固定 `top <= 24px` 防跳动）、`R-LAY-09`（宽横幅/多列卡片水平居中 `<=16px` 且相邻读数间距 `>=20px`）、`R-VIS-10`（禁离屏突兀飞线、禁飞线穿字、片尾全图划线+先快后慢锁定）、`R-MAP-11`（`raster-fade-duration: 0`、零 `initCam` 跳变、缩放期等瓦片防掉帧）
- **黄灯（Soft Warning）**：`Y-JARGON-01`、`Y-PACE-02`、`Y-TONE-03`、`Y-HOOK-04`、`YELLOW_FRAME_JITTER`、`Y-CV-05`、`Y-CV-06`
- **3 类固定诊断标签**：`听不懂`、`走神`、`像 AI`
- **EP06 真实起步基线**：2s 跳出率 `59.24%` / 5s 完播率 `20.62%` / 总完播率 `5.2%` / 平均播放 `25s`
- **Override 协议**：仅黄灯允许跳过，必须同时写入 `overridden_rules` 与 `override_reason`，红灯未清零时强制 `BLOCKED`。
