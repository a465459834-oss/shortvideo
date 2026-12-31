# 任务49 PC代码上传（老板2026-12-31确认：先反重力上传，再拉最新）

你在用户Windows PC本地执行。仓库 D:\vscode\gemini project\shortvideo
基线实测：PC HEAD=3056981，未提交59项；远程main已到 f979815（云端刚上传E04音轨b64+SRT，与PC改动文件无重叠）。老板已确认本次上传。

## 目标
把PC上真实代码/配置改动提交并push到远程main，排除成片、密钥、垃圾；然后PC拉到最新，三处对齐。

## 步骤
1. 记录 git status --short 与 HEAD 原文到 result。
2. 先 git fetch origin，再 git pull --ff-only（工作区有未提交改动但与远程新提交无重叠，应可快进；若冲突/报错立即停，写result，不强行合并、不回退、不stash、不清理）。
3. 选择性暂存，只加以下真实改动（逐个 git add 指定路径，严禁 git add -A / git add .）：
   - anomaly-coordinates/data/episodes/s02_ep08_itapu_dam/render_v2/episode.json
   - anomaly-coordinates/data/episodes/s02_ep08_itapu_dam/render_v2/timeline.json
   - anomaly-coordinates/data/episodes/s02_ep08_itapu_dam/visual_qa_report.json
   - anomaly-coordinates/engine/components/registry.json
   - anomaly-coordinates/engine/components/scene_kit.js
   - tasks/2026-12-30-46-e08-v42template-probe.md
   - tasks/2026-12-31-47-e08-probe-polish.md
   - tasks/2026-12-31-48-e08-fullrender.md
   - tasks/2026-12-31-49-pc-code-upload.md
   - tasks/results/2026-12-30-46-result.md
   - tasks/results/2026-12-31-47-result.md
   - tasks/results/2026-12-31-48-result.md
   若上述文件有不存在的，跳过并在result注明。
4. 严禁暂存：*.mp4、*.mp3、.env、任何密钥/cookie、cache/、tile_cache/、*.log、*.bat、*_backup.json、backup-sync-*/、incoming-s02/、s02_ep10_ab_81s/、_e9_ls.txt、gate_map.log 等垃圾与备份。不要删除它们，只是不提交。
5. 暂存后 git diff --cached --stat 与 --name-only 全文记录；对暂存内容做密钥扫描（搜索 api_key/apikey/secret/token/password/cookie/.env 等模式，命中真实密钥立即停并写result；普通变量名/说明文字注明即可）。
6. 确认暂存清单无 mp4/mp3/密钥/垃圾后 commit，信息如：S02E08 v4_2 probe polish + full render engine/config sync (tasks 46-49)。再 git push origin main。push失败如实记录原文，不重试超过2次，不改远程历史。
7. push后 git pull --ff-only 拉最新，记录最终 HEAD、git status --porcelain 行数（剩余未提交应只剩垃圾/备份/缓存/mp3，逐类计数）。
8. 不动 sau_wrapper.py / login_cookie.py / fetch_metrics_playwright.py；不发布视频；不覆盖任何成片/旧版。

## 回写
结果写 tasks\results\2026-12-31-49-result.md：开始HEAD/未提交数、pull结果、暂存文件清单、密钥扫描结论、commit hash、push结果、最终HEAD、剩余未提交数与分类。失败停在哪一步如实写，不假通过。result本身若在commit之后产生，可再补一个小commit push（只加该result文件）；若补推失败，在result里注明。
