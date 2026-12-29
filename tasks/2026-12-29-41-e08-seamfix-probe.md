# 任务41 S02E08水面色块处理探针（老板2026-12-29 19:40「处理掉」）

你在用户Windows PC本地执行。仓库 D:\vscode\gemini project\shortvideo
集数目录 anomaly-coordinates\data\episodes\s02_ep08_itapu_dam
调度约束：只出探针，不全量，不覆盖旧v1与任务40探针，不发布，不git commit/push。老板看图确认后再全量。

## 背景（实测）
- 三处版本：云端=远程main=PC=33bd60a。PC有89处未提交（含E04-E08改动）；严禁回退清理，只动统一引擎E08必需部分（scene_kit.js IS_ITAIPU_S2/itaipuS2CamAt及E08绘制模块），改前记录git status。
- 任务40探针已完成：定稿v3音轨173.976s/53 cues同步，18镜，微暖EP12配色，z14.24-14.65坝区。老板审图指出：f01-f04水面右上仍有矩形色块（Esri原图固嵌色差，任务40称避开东北块 lon>-54.5636,lat>-25.4025，但拼图上仍可见）。老板指令：处理掉。
- 规则不变：真Esri卫星ep12_natural底图不动（仅E08模块提亮0.042），不许假图/涂抹伪造底图；明亮微暖#F7F6F3、粗金线、放大局部+平移、一镜一主运镜、音轨字幕数字镜界不动。f05字幕行首逗号是定稿SRT原文，本任务不动。

## 本任务要做
1. 定位色块：逐帧核f01-f04（及全18镜地图镜）色块实际经纬范围与出现镜号/时间段，写清是原图固嵌还是瓦片拼缝。先实测再改，不许凭感觉。
2. 处理手法（按优先级，组合可用）：①收取景/镜头中心西偏南移、提高z使色块出画；②平移路径改道避开色块区；③确需展示该水域时用剖面/标注层合理遮挡（不许大面积糊色块冒充底图）。目标：全18镜地图镜零可见矩形色块，同时坝体/厂房/国境线主体不丢、标注可读、放大局部原则不退回小地图。
3. 出探针：新目录render_v2\output\probe_seamfix_20261229\，8帧同时间点关键帧拼图sheet_probe_seamfix.png + 与任务40同帧对比拼图sheet_seamfix_compare.png（上旧下新，至少f01-f04四组）+动态探针约12-17s（开场+一处原色块镜平移段）probe_seamfix_motion.mp4。真实引擎帧，瓦片预热/空帧重试/均亮如实记录，逐帧注明色块是否消除（目视+量化 seam 指标）。
4. 校验：node --check；E08/EP12/E07/E06 --check；单测；旧v1大小时间戳核对原样，v2_final仍不生成。结果写tasks\results\2026-12-29-41-result.md，含色块定位、每镜新取景z/中心、处理手法、caveat。失败如实写。不commit/push/发布，不动sau_wrapper.py/login_cookie.py/fetch_metrics_playwright.py，不提交密钥。
