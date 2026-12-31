# 任务46 S02E08伊泰普 v4_2标杆重构 → probe验收（老板2026-12-30确认派发，只探针不full）

你在用户Windows PC本地执行。仓库 D:\vscode\gemini project\shortvideo
基线 HEAD=3056981 与已固化S02E07 v4_2标杆模板（AGENTS.md与《异常坐标-第二季制作规则.md》第九节）。PC当前1108c92、未提交46项：先记录git status，尝试git pull --ff-only到3056981；若未提交冲突中止pull，如实报告停在哪，不回退不清理不覆盖未提交改动，不得假装已同步。
集数 anomaly-coordinates\data\episodes\s02_ep08_itapu_dam（注意拼写无i）。
约束：不覆盖v1/旧探针/旧音轨；不发布，不git commit/push，不动sau_wrapper.py/login_cookie.py/fetch_metrics_playwright.py与密钥；统一引擎一处实现。**只跑check+probe，严禁--full，等老板确认探针后再派全量。**

## 1 配置切换与全局标杆参数（render_v2/episode.json，先备份旧配置）
- 音轨字幕切最新 render_v2/audio/s02e08_narration_v2_20261230.mp3（从.b64.part00..14解码合成，校验sha256）与对应.srt（65条，00:00:00,120 --> 00:03:01,021，约181.0s）；检查SRT无孤立标点与拆词，单行≤16字。
- 套E07 v4_2标杆："theme":"bright"、"map_style":"ep12_natural"、"accent":"gold"、"fps":60、"sub_size":64、"sub_bottom":996、水印固定「超级工程 · 伊泰普大坝」(top:14px,left:72px)不跨镜跳动，顶部HUD在水印下方y>=64px。
- 转场混音："xfade_sec":0.50（跨景别单镜配"xfade_in_sec":0.45..0.60），"bgm_gain_db":-11.5、"bgm_fade_in_s":0.8、"bgm_fade_out_s":0.55；pipeline.py已内置alimiter=limit=0.89:level=disabled，核验终版响度接近-14.0 LUFS/-1.0 dBTP（走domino_gate实测，严禁兜底-14.0）。
- 若本地无assets/guaira_falls_archival.jpg，移除该未入库静态图依赖，全部纯地图推演+scene_kit.js原生绘制，零缺图gw_ratio=0.00。

## 2 复用scene_kit.js tgdV4*原语（防抖动/防闪烁/防PPT）
- 统一tgdV4Smooth/tgdV4In/tgdV4Out（全元素0.25–0.35s淡入淡出，严禁单帧硬显硬灭）。
- 地图锚点文字走tgdV4SubpixelText（浮点投影坐标+1:1非缩放层，禁止慢移Math.round/parseInt/|0取整，禁止ctx.scale内画字）；带框标签框体锁整数坐标仅引线追锚点。
- 辅助信息tgdV4EdgeScrim/tgdV4Badge/tgdV4BigNumberPin/tgdV4ProfileWater无边框半透明贴边浮层，卫星底图占比≥70%实测；严禁PPT大白框/黑框、Q版卡通小人、国旗互相碰撞打架。
- 色盘：金=巴西/现状，青=巴拉圭/历史/水下，红=条约限制/警告/高对比短标签。真卫星底图不变不假染色，seamfix取景避色块（z14.48–14.82参考）。

## 3 分镜10镜（起止秒严格对齐实测v2_20261230.srt，逐镜报秒数）
镜1开场钩子：暗化伊泰普底图叠半透明对半圆（青/金），巴拉圭余电箭头被红线单向锁死指回巴西；右上红底白字大标签「一半所有权 ≠ 一半定价权」。
镜2点题坐标：平滑拉出巴西南美交界大图，金圈落子「伊泰普大坝」。
镜3国境地势：巴拉那河金青国境线，坝体左移进巴拉圭、右移进巴西两次偏移后回中，落子「1973 条约 · 一人一半」。
镜4分电失衡+天平母题：大坝为支点无框极细横梁（左盘巴拉圭一半产权，右盘巴西借款/唯一买家）；双柱巴西顶格、巴拉圭一小截，余电被条约红线导回巴西，天平向巴西倾斜锁死。
镜5单一买家+光波对顶：巴拉圭两条外售虚线被红×封死，只留「巴西 · 唯一买家」；沿国境线青/金光带河心迎头对顶，随立场口播（卖太便宜↔钱大多我借）左右顶撞炸涟漪，挂stamp_slam。
镜6双频奇观：推近厂房20台机组劈两队，左10台·50Hz青、右10台·60Hz金，动态演示余电→直流转换站变身→巴西电网。
镜7瓜伊拉旧影：沿河上推上游瀑布，青虚线勾18道水帘/7组，标「流量曾居世界第一」。
镜8十四天吞没：底图不动右上年份滚屏1982.10.13→10.27，1,350km²青水面暴涨吞没瀑布；句尾bgm_hush_windows留0.6–1.0s骤停。
镜9还债到期+价尺收藏帧：天平左盘2023债还清轻弹一寸被单一买家红锁拉住无法回平；下方居中对称无框水平价尺（$9—$12.76—$19.28），两侧极简小国旗徽章静止对置，游标$12.76与$19.28间拉扯卡死，telegraph_tick+stamp_slam，红标「2026年底到期·未谈拢」供截图收藏。
镜10闭环帧：拉回镜1同坐标同构图，单向指回巴西余电箭头仍亮，结尾金句收尾（bgm_hush_windows收尾前2.0s静音窗，音轨紧贴可缩1.0–1.5s）。

## 4 检查验证（顺序不可跳）
1. anomaly-coordinates目录：python -m engine.render --episode s02_ep08_itapu_dam --check 零报错原文记录。
2. python -m engine.render --episode s02_ep08_itapu_dam --probe --aspect 16x9 --theme bright
3. probe拼图存render_v2\output\probe_v42template_20261230\sheet_probe.png（10镜关键帧+天平/光波对顶/价尺收藏帧特写），重点自查：清晰度、无硬切/无缺图gw_ratio=0.00/无PPT框、sub_size64竖屏可读、底图占比≥70%、水印不跳、数字与口播一致（20台/50/60Hz/18道7组/1350km²/14天/2023/2026年底/$9/$12.76/$19.28）。
4. 结果写tasks\results\2026-12-30-46-result.md：pull结果与HEAD、配置改动、10镜秒数对齐表、check/probe原文、拼图路径、gw_ratio、底图占比、响度预估、未提交变化。失败如实停在哪一步，不假通过。**不跑full。**
