# 《经纬卷宗 · 时空多米诺》全季视觉与工程生产铁律

> 完整规范文件位于 [anomaly-coordinates/STYLE_TACTICAL_MAP.md](anomaly-coordinates/STYLE_TACTICAL_MAP.md)，通用 4.5 秒弹道飞线片尾模板位于 [anomaly-coordinates/templates/domino_arc_outro.html](anomaly-coordinates/templates/domino_arc_outro.html)。
> 本文件为仓库根目录入口索引，自 **EP.07（2011 泰国洪水与硬盘危机）** 及后续所有剧集起无条件强制生效：

1. **统一战略侦察沙盘视觉**：WebGL 3D 倾角（`pitch: 35°–48°`）+ 高精深海/高程卫星底图，严格关闭底图行政地名；全屏径向暗角（边缘压暗 20%–25%）；禁用厚重黑底圆角框；四色语义锁死：危机 `#FF3B30`、飞线/因果 `#FFB800`、测距/锁定/破局 `#00E5A8`、核心标题 `#FFFFFF`。
2. **话到图出（WordBoundary 词级驱动）**：严禁开镜 `0.3s` 一次性摊开所有结果；必须导出 Edge-TTS `WordBoundary` 时间戳 JSON 注入 HTML，按关键词逐步生长亮起，动态指标随航线箭头推进（单屏单焦点）。
3. **跨镜清屏与实拍咬合**：同镜阶段切换须先 `0.15s` 清空上阶段曲线与文字零重影；实拍素材按关键词帧切入并自动隐藏地图残余 HUD 小字。
4. **黄金 7 秒开篇 + 自然纪录片语速**：`S01` 禁静图/翻书/铺垫，首帧强动态冲击、4 秒内砸红章、总长 ~7s；Edge-TTS 锁定 `rate="+0%"`（最高 `+2%`）。
5. **抖音 UI 安全区与单镜独立封装**：白色主字幕上移 `25px` 避开底部与右侧 UI；`S01`–`S07` 每镜独立封装单段 MP3 + 视频（尾留白 `<= 0.10s`）再 `ffmpeg concat`；去静音 `-52dB` + 尾音保护防吞字，`alimiter=limit=0.84:level=disabled`。
6. **全季统一 4.5 秒“多米诺弹道飞线”标准片尾**：直接调用 `anomaly-coordinates/templates/domino_arc_outro.html`；`<= 2.8s` 极简时间+地点独白（音字一致）；末 `1.2s` 背景压暗至 `12%` + 轻微虚化，中央独立淡入暗金色 **`时空多米诺`** 停留 `1.0s`。
