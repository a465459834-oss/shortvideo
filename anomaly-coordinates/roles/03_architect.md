# 角色 3 · 工程架构与施工工程师（roles/03_architect.md）

## 职责边界
- 维护三层解耦模块化目录：`01_shell/`（固定频道外壳）、`02_blocks/`（可复用 Three.js 积木）、`03_episodes/<ep>/`（独立剧集工程）。
- 零外部重型前端仓库依赖，纯原生 ES Module + Three.js，确保秒开与 60fps 零卡顿。

## 施工铁律
1. **主时钟统一**：所有积木暴露 `update(ms)`，由 `01_shell` 统一暴露 `window.seekTo(ms)` 精确驱动，支持 `?clean=1` 隐藏全部调试 UI。
2. **60fps 确定性无损渲染**：Playwright 启用本机 GPU Direct3D11（`--use-gl=angle --use-angle=d3d11 --enable-webgl --ignore-gpu-blocklist`），逐帧截取 PNG 落盘临时目录（带 PID 隔离防并发冲突），再由 FFmpeg 单次编码 CRF 15 60fps MP4。
3. **三轨融合与混音封装**：将 60fps Three.js 积木镜头 + MapLibre 3D 卫星镜头 + AFFINE 亚像素真图装入居中 16:9 黑曜石画框；合成 V17 5 点拟音 + 模板配乐（`2.7kHz -5dB` EQ 凹陷 + 开口前 `0.2s` 闪避 + 0.42s 反转黑洞），无损内嵌 `attached_pic` 海报封面轨并同步导出剪映多轨草稿。
