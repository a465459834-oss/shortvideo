# 任务50 S02E04英吉利海峡隧道 v4_2标杆17镜7段重构探针（老板2026-12-31确认，只check+probe不full）

你在用户Windows PC本地执行。仓库 D:\vscode\gemini project\shortvideo
基线：仓库最新HEAD=3555d29（云端=远程已实测2026-12-31），PC上次已同步3555d29、未提交48项。先记录git status与HEAD；如PC落后先git pull --ff-only，冲突即停报告；不回退不清理不覆盖未提交改动。
集数 anomaly-coordinates\data\episodes\s02_ep04_channel_tunnel
约束：不覆盖旧v1/v2_final成片与旧音轨，新探针新目录；不发布，不git commit/push（result回写除外按既有模式不提交），不动sau_wrapper.py/login_cookie.py/fetch_metrics_playwright.py与密钥；统一引擎一处实现。**本次先只跑--check与--probe，暂不要跑--full。**

## 任务全文（老板规格，逐项执行）

基于仓库最新HEAD及S02E07三峡大坝v4_2标杆节奏（22镜/214.87s/平均9.77s），按同等密度把s02_ep04_channel_tunnel（英吉利海峡隧道，164.4s）重构为「17镜·7段」（平均约9.7s/镜）。本次先只跑--check与--probe，暂不要跑--full。

### 一、接入新音轨与修复字幕/口径
- 解码合并render_v2/audio/s02e04_narration_final_20261231.mp3.b64.part00..14与对应.srt（共58条，约164.4s），替换episode.json/timeline.json中旧的v2音轨。
- 修复SRT末两行拆词bug：「最贵的一」/「段距离。」→合并调整为完整意群（如「这三十六厘米，」/「是整条隧道最贵的一段距离。」），并将SRT中长中文数字统一为阿拉伯数字（38公里、35.8厘米、5.8厘米、40多厘米、11台、15,000人、10名），确保过guards.py C1（单行≤16字、无孤立标点）与C3。
- 同步更新s02_ep04_channel_tunnel/fact_sheet.md，补记：英法基准面差约0.442m（四十多厘米）、1994完工口径约46.5亿英镑（超预算80%，连融资/现值约90–98亿英镑）、高峰15,000人、日耗超300万英镑、10名工人遇难。

### 二、统一标杆参数（严格对齐S02E07 v4_2）
- 全局配置：theme:"bright"、map_style:"ep12_natural"、accent:"gold"、fps:60、sub_size:64、sub_bottom:996、xfade_sec:0.50（单镜xfade_in_sec 0.45–0.60）。
- 音频参数：-14.0 LUFS/-1.0 dBTP（alimiter=limit=0.89:level=disabled），bgm_gain_db:-11.5，bgm_fade_in_s:0.8，bgm_fade_out_s:0.55；在「还有十名工人没能回家。」后严格卡出2.0s bgm_hush_windows彻底静音窗。
- 复用scene_kit.js的tgdV4*组件：tgdV4SubpixelText（浮点防抖动）、tgdV4In/Out（0.25–0.35s淡入淡出）、tgdV4Watermark（超级工程·英吉利海峡隧道）、tgdV4YearClock、tgdV4Badge、tgdV4EdgeScrim；禁止黑底PPT白框、禁止Q版卡通、底图裸露度≥70%。

### 三、17镜·7段分镜表（严格对齐58条SRT实测时间锚点，全程bright自然海图底色，禁止同机位连用超2镜）

第1段·开局双问（2镜）
- 1-1 海峡对冲开局：海峡深蓝特写，英法两岸金线向海心对冲，红金角标「38km对挖·只差36cm」。
- 1-2 双问立题：微拉镜头，浮现两短问锚点「凭什么没挖错？/又烧了多少钱？」。

第2段·地理骨架与岩层（3镜）
- 2-1 倒带海峡全景：拉远至英法海峡广角（英国白崖↔法国海岸），叠尺度锚点，顶部年份条启动。
- 2-2 白垩泥灰岩金带：切海床底部无框半透明剖面，高亮中间「20+m白垩泥灰岩」缝隙。
- 2-3 穿针线风险演示：上方闪红警「偏高漏水」、下方闪红警「偏低黏土」，金色隧道线贴缝稳稳穿过。

第3段·基准面与坐标（2镜）
- 3-1 双零点错位尺：两侧拉出英国/法国海平面基准面错位「44cm」可视化错齿标尺。
- 3-2 专用坐标钉死：金色统一坐标网格覆盖并盖章锁定两岸同一把尺。

第4段·盲挖导航与11台掘进机（3镜）
- 4-1 地底断联定向：保持bright自然海图底色（仅给隧道层压极淡暗角衬底），海面卫星信号打红叉断联，切激光与陀螺仪方向标。
- 4-2 三洞平行推进：拉出「英国6台·法国5台」三条平行管线（中探路小洞+两侧火车洞）。务必修复旧版E04掘进机箭头切线偏角，严格对齐轨道切线。
- 4-3 静默年份推进：海平面压顶提示（头顶几十米），顶部年份条1988→1990快跳3–4秒，配低频推进音效。

第5段·贯通高潮（2镜）
- 5-1 1990.12.1贯通：海床下约40m（旁注≈13层楼深）节点亮金光，红标盖章「1990.12.1贯通」。
- 5-2 误差收藏帧：弹出简洁比例尺收藏帧：「横差35.8cm（约一尺出头）/竖差5.8cm（不到一指长）」。

第6段·无框双列账本与代价（3镜，对齐三峡03:08–03:20）
- 6-1 总账左：拉回海峡广角，居中对称无框账本左列渐显「超支+80%/连融资£90亿+」。
- 6-2 总账右：右列对称渐显「高峰15,000人/日烧£300万+」。
- 6-3 伤亡与静音窗：色温微冷，落下「10名工人没能回家」，紧接2.0s bgm_hush_windows彻底静音。

第7段·通车与闭环（2镜）
- 7-1 1994通车：冷转暖，伦敦—巴黎列车光轨一次贯通海底（2小时+·不用上船）。
- 7-2 同构图闭环：平滑拉回1-1海峡对冲构图，定格「38km→36cm」，无缝接回00:00。

### 四、输出要求
执行--check与--probe --aspect 16x9 --theme bright，导出17镜探针总览图+3张1:1局部特写（2-3白垩泥灰岩剖面、3-1双零点错位尺、5-2误差收藏帧），报告guards.py C1/C3结果与58条SRT实测总时长，确认通过后再跑--full（本次不跑full）。

## 落地细则
1. anomaly-coordinates目录：python -m engine.render --episode s02_ep04_channel_tunnel --check 零报错原文记录。
2. python -m engine.render --episode s02_ep04_channel_tunnel --probe --aspect 16x9 --theme bright
3. 17镜探针总览图存render_v2\output\probe_v42template_20261231\sheet_probe.png，特写同目录closeup_2_3.png/closeup_3_1.png/closeup_5_2.png。
4. 自查：17镜7段齐、同机位连用≤2镜、底图≥70%、gw_ratio≈0零缺图、字幕64px、数字与口播一致、2.0s静音窗位置、掘进机箭头切线对齐、无PPT框/Q版。
5. 结果写tasks\results\2026-12-31-50-result.md：HEAD与未提交数、改动文件、guards C1/C3原文、58条SRT实测总时长、check/probe原文、总览与三特写路径、gw_ratio、底图占比。失败如实停在哪一步，不假通过。**不跑full。**
