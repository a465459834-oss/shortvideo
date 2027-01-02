# 任务53 S02E04英吉利海峡隧道 返修全量渲染（老板2026-12-31 21:13确认）

你在用户Windows PC本地执行。仓库 D:\vscode\gemini project\shortvideo
基线：PC HEAD b981ea0、未提交61项（任务52返修探针已完成并过关，result tasks\results\2026-12-31-52-result.md，check全过、probe瓦片0失败、卫星78.9%~99.8%、02:10底标opacity0.09）。不回退、不清理、不覆盖未提交改动。
集数 anomaly-coordinates\data\episodes\s02_ep04_channel_tunnel

## 执行
1. 先 --check 零报错。
2. 跑 --full --aspect 16x9 --theme bright（按引擎实际命令，含 --approved 如需），新文件名输出，严禁覆盖旧版：
   render_v2\output\S02_EP04_英吉利海峡隧道_v4_3_final_16x9.mp4
   旧 season2_v1 / v2_final / v4_2_final 全部保留不动。
3. 保留：现有配音、58条SRT、2.0s静音窗（142.838–144.838s）、-14.0 LUFS / -1.0 dBTP、tgdV4SubpixelText防抖、bright/ep12_natural/gold、60fps、sub_size64、xfade0.50、卫星≥70%。
4. 体积控制200MB内；超了按标杆另存压缩版（libx264 crf21 maxrate5500k，不覆盖原片）并报告两版体积。

## QA与抽帧（呈报用）
- Domino-Gate STRICT全量质检，报red/yellow原文；注意2.0s刻意静音窗可能触发R-AUD-03，须标注区间是否严格落在静音窗内、-40dB阈值复核结果，不许把BLOCKED写成PASS。
- 实测：时长/帧数/分辨率/fps、体积、响度LUFS/真峰值（domino_gate实测，禁止兜底-14.0）、瓦片失败/重试、gw_ratio、卫星占比。
- 关键点动态复核：01:29不断管、02:27–02:33火车单向无残影、00:40不压字、01:09无叠影、02:10底标opacity≤0.12、01:17术语「分段定向测量」、01:24三洞横截面。
- 导出QA抽帧总览图（每10s一帧拼图）到 render_v2\output\qa_v4_3_final_20261231\sheet_v4_3_final_10s.png。

## 回写
结果写 tasks\results\2026-12-31-53-result.md：HEAD与未提交数、成片路径/体积/时长/帧数、响度实测、QA原文要点、关键点复核、抽帧路径。失败如实停在哪一步。不发布，不git commit/push，不动sau_wrapper.py/login_cookie.py/fetch_metrics_playwright.py与密钥。
