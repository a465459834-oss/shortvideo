# 《异常坐标 / 时空多米诺》短视频自动化流水线

本地自动化内容工厂：维基带坐标选题挖掘 → 四幕剧本 → TTS 配音与字幕同步 → 暗黑地图推演渲染 → FFmpeg/剪映剪辑 → Domino-Gate 质检 → 发布审核。支持 9:16 竖屏短视频与 16:9 横屏合集。

## 目录地图

| 路径 | 内容 |
| --- | --- |
| `anomaly-coordinates/` | 主流水线：`scripts/` 生产脚本、`data/episodes/` 37 个剧集数据、`queue/` 发布队列、`01_shell/`+`02_blocks/` 视觉组件、`skills/` vendored 技能 |
| `domino_gate.py` + `qa_config.yaml` | Domino-Gate 2.2 统一质检门与单一配置源 |
| `publisher/` | Streamlit 审核/复盘面板与发布工具（登录态 Cookie 只存本地，不入库） |
| `vertical_shorts/` | 竖屏渲染与 QA 试点 |
| `configs/` | 违禁词/黑话/AI 套话词库 |
| `docs/` | Domino-Gate 说明、地图信息图规则、计划文档 |
| `AGENTS.md` / `anomaly-coordinates/PROJECT_RULES.md` | Agent 操作规则与项目铁律，动手前必读 |

## 快速开始

主流水线安装与单集生产命令见 [`anomaly-coordinates/README.md`](anomaly-coordinates/README.md)；发布面板见 `publisher/SETUP_WINDOWS.md`。依赖版本下限见各 `requirements.txt`，可复现锁定见同目录 `requirements-lock.txt`（需在能跑通的机器上 `pip freeze` 覆盖确认）。

密钥只走本地 `.env`（模板 `.env.example`），严禁提交真实 Key 或 `.env`。

## 当前状态

三季共 37 个剧集目录；`anomaly-coordinates/queue/` 32 条发布队列（12 条已成片过 QA、4 条仅初稿、16 条待编码）。最近提交：2026-12-24 EP11/EP12 v2.0 视觉升级与 map_v5_kit 组件。
