# 任务：提交 PC 未提交代码到 git main（2026-12-28 老板指令）

仓库：D:\vscode\gemini project\shortvideo，当前 HEAD 835128a，43 处未提交（6 改动 + 37 未跟踪）。

## 只提交这些（真代码/正式文件）
- 改动 6 个：s02_ep01 timeline.json、s02_ep01 visual_qa_report.json、s02_ep02 visual_qa_report.json、s02_ep03 episode.json、engine/components/scene_kit.js、engine/pipeline.py
- 未跟踪正式文件：anomaly-coordinates/engine/sfx_synth.py、anomaly-coordinates/data/episodes/s02_ep01_kola_borehole/render_v2/storyboard_final_20261227.md、anomaly-coordinates/data/episodes/s02_ep01_kola_borehole/render_v2/audio/s02e01_narration_final_20261227_v2.srt、publisher/douyin_metrics_fetch.py、tasks/2026-12-27-24-s02e01-storyboard-probe-final.md、tasks/2026-12-27-24b-s02e01-storyboard-probe-final.md、本任务单 tasks/2026-12-28-25-commit-pc-code.md

## 不要提交（留在本地，不要删除）
- 所有 *.log / *.err / *.bat（map0/par0/probe 等）、anomaly-coordinates/_e9_ls.txt
- 所有 *.mp3（音轨已以 b64 分片入仓）、s02e01_final_v2.srt（零字节残留，若非零先核对再决定并说明）
- backup-sync-ep12-20261226/、incoming-s02/、anomaly-coordinates/data/episodes/s02_ep01/（疑似重复目录）
- ep09_khian_sea 下的 _*.log/_*.bat

## 步骤
1. git status 核对与上面一致；不一致先停下写明差异，不要扩大提交范围。
2. 密钥扫描：提交文件里不得有 API key/token/.env 内容；发现就停下报告，不要提交。
3. git add 上面清单（逐个路径，不要 git add .），commit 信息：`sync PC code 20261228: engine scene_kit/pipeline/sfx + s02e01 storyboard/timeline + douyin metrics fetch`
4. git push origin main。push 失败写明原因，不要 force。
5. 结果写到 tasks/2026-12-28-25-commit-pc-code-result.md：新 commit hash、提交文件清单、排除清单、push 结果、剩余未提交数量。然后把 result 文件也提交推送（第二个 commit 可以）。
6. 不要改任何代码内容，不要渲染，不要发布。
