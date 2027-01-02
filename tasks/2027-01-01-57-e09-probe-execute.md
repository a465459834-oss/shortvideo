# 任务57 S02E09阿斯旺高坝 分镜定版v2执行探针（老板2027-01-01 23:20指令：讨论完之后执行）

你在用户Windows PC本地执行。仓库 D:\vscode\gemini project\shortvideo
基线：PC HEAD 5bc8625、未提交67项（任务56评审只新增result文件）。不回退、不清理、不覆盖未提交改动与旧版产物。
集数 anomaly-coordinates\data\episodes\s02_ep09_aswan_high_dam

## 讨论结论（云端已逐条裁定，全部采纳你的任务56评审，无未决分歧）
- 21镜定版（3+3+3+3+4+3+2），逐镜时间码/相机约束/组件名/落子时刻按 tasks\results\2027-01-01-56-result.md 第二节表格执行。
- 拍板点A：抓OSM纳赛尔湖真实水体轮廓（同E07 ODbL路径，简化~800顶点入ASWAN_V4_GEO.LAKE_NASSER_POLY）；抓取失败则降级轴线+水纹并在result如实报。
- 拍板点B：6-3纯矢量贴边无框标高剖面（宽≤360px），本轮不叠UNESCO照片。
- 拍板点C：7-2精确回1-1同构图闭环。
- 其余全部按评审：新建aswan_s2_v4_*族（旧18壳保留兼容）、无数据不染降级清单、相机防撞墙约束、单集沙漠高光保护、bgm_hush_windows [189.41,191.41]、render_v2内备份旧v1配置后更新episode.json/timeline.json（sub_size64/sub_bottom996/map_style ep12_natural/xfade0.50/BGM-11.5等改动清单）、数字去重与禁旧稿数字、3-2四拍、5-2动态化、7-1总账分步同步。

## 执行（只到探针，停全量）
1. 阶段0：备份旧配置、写21组件与配置、还原校验音轨（4,631,085 bytes，SHA-256 35c69da5a5e89035e42ccba1e7190f8adab21abf7caf382f198b524127fbc535，192.913s）。
2. 阶段1：python -m engine.render --episode s02_ep09 --check，零报错才继续，报原文要点。
3. 阶段2：全21镜静态探针 --probe --aspect 16x9 --theme bright --build-tag v4_2_20270101 --force；报gw_ratio逐镜、瓦片失败/重试、卫星占比、probe_sheet路径；合成带64px实叠字幕关键帧总览拼图 sheet_probe.png。
4. 阶段3：8镜动态探针30fps --full --approved --aspect 16x9 --theme bright --build-tag v4_2_20270101_dynprobe --fps 30 --only 1-1,4-1,5-1,5-3,6-1,6-3,7-1,7-2 --force；报每镜raw.mp4路径/时长/帧数、平移是否撞墙、静态>3s自查。
5. 探针后停：不跑全量、不拼接成片，等老板确认探针。

## 回写
结果写 tasks\results\2027-01-01-57-result.md：HEAD与未提交数、改动文件清单、OSM抓取结果、check原文要点、静态/动态探针产物路径与实测（gw_ratio/瓦片/卫星占比/帧数/耗时）、自查发现的问题与已修/未修。失败如实停在哪一步。不发布，不git commit/push，不动sau_wrapper.py/login_cookie.py/fetch_metrics_playwright.py与密钥。
