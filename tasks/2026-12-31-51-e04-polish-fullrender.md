# 任务51 S02E04英吉利海峡隧道 四项微调+复核五镜后--full正片（老板2026-12-31确认）

你在用户Windows PC本地执行。仓库 D:\vscode\gemini project\shortvideo
基线：HEAD=3555d29（云端=远程=PC已实测2026-12-31 15:49，PC未提交56项，含任务50探针改动）。先记录git status与HEAD；不回退、不清理、不覆盖未提交改动；如HEAD落后先git pull --ff-only，冲突即停报告。
集数 anomaly-coordinates\data\episodes\s02_ep04_channel_tunnel
前置：任务50探针已PASS（17镜7段，check零报错，guards C1/C3 PASS，58条SRT跨度164.363s，音轨165.863s，2s静音窗142.838–144.838s，gw_ratio最大0.0054，卫星占比最低75.4%）。在其基础上只做下面4项微调，其余17镜保持不变。
约束：不覆盖旧season2_v1/v2_final成片与旧音轨；正片新文件名 S02_EP04_英吉利海峡隧道_v4_2_final_16x9.mp4（若已存在加日期后缀，绝不覆盖）；不发布，不git commit/push；不动sau_wrapper.py/login_cookie.py/fetch_metrics_playwright.py与密钥；统一引擎一处实现；bright/ep12_natural/gold、60fps、sub_size64、xfade0.50、卫星≥70%、无PPT框/Q版。

## 四项微调（老板规格，逐项执行）
1. 全局地理底标：在海峡水域增加低饱和半透明地图水体字「英吉利海峡」（opacity 0.28–0.38，宽字距随底图运动）；在英国陆地左上、法国陆地右下补克制的国家底标「英国」「法国」（已有「英国·福克斯通」「法国·加来」等锚点的镜头做好主次分层，不重复堆字）。遇到2-2/2-3剖面、5-2误差尺、6-1/6-2双列账、6-3遇难字幕时，底标自动压暗至0.2以下或平滑淡出，绝不抢前景。
2. 全局防字抖动（硬要求）：所有新加的「英吉利海峡/英国/法国」底标以及原有全部动态文字、角标、年份钟和比例尺标签，统一走scene_kit.js的tgdV4SubpixelText（1:1未缩放层+浮点屏幕坐标），禁止对文字坐标做Math.round/Math.floor取整，也禁止把文字放进随镜头scale缩放的图层里，确保缓推缓拉全程丝滑无像素跳动。自查代码grep取整残留并记录。
3. 提亮1-2左侧两句短问（「凭什么没挖错？/又烧了多少钱？」），字号略放大一档、加柔和暗影。
4. 5-2误差收藏帧下方两条比例尺细线略加粗并加极淡暗角衬底，提升手机截屏收藏可读性。

## 复核五镜后直接放行--full
- 改完先跑 --check 零报错，再 --probe 复核1-2、2-1、5-2、6-2、7-1五镜关键帧（存render_v2\output\probe_polish_20261231\下，含五镜图+总览），并重点抽查慢推镜头的文字稳定性（连续帧/逐帧差分或等效实测，报告方法与数值）。
- 五镜确认不打架、不抖动、底标不抢前景后，直接跑 --full --aspect 16x9 --theme bright（按引擎既有full命令与approved参数），新文件名输出，旧版不动。
- 若五镜复核发现打架/抖动，先修再full；修不好停下如实报告，不假通过。

## 成片验收（全部实测，附数值）
- 时长/分辨率/fps/帧数与音轨165.863s对齐差；瓦片失败/重试数；gw_ratio；卫星占比。
- Domino-Gate STRICT QA结果原文（red/yellow明细）；响度走domino_gate/ffmpeg-skill实测 -14.0 LUFS / -1.0 dBTP（严禁解析失败兜底-14.0）。
- 体积MB；若>200MB按AGENTS标杆另存压缩版（libx264 crf21 maxrate5500k，不覆盖原片）并报告两版体积。
- 2.0s静音窗位置实测；字幕64px、无孤立标点；跨镜xfade无闪跳抽查（至少含慢推镜与剖面/账本切换）；底标opacity分镜实测值（常态0.28–0.38、压暗镜≤0.2）。
- QA抽帧总览图存render_v2\output\qa_v4_2_final_20261231\sheet_v4_2_final_10s.png，五镜复核图同目录或probe_polish目录并在result列路径。

## 回写
结果写tasks\results\2026-12-31-51-result.md：HEAD与未提交数、改动文件、四项微调落实证据、五镜复核结论、check/probe/full原文要点、成片路径/体积/时长/响度/QA/gw_ratio/底图占比/静音窗。失败如实停在哪一步。未发布未提交。
