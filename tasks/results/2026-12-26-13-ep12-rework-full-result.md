# 任务13执行结果：EP12《咸海》返工全量渲染与 Domino-Gate STRICT 质检

- **执行时间**：2026-12-26 21:30 ~ 22:02（全量 18 镜 16:9 渲染 + 拼接 + 响度 + Domino-Gate STRICT 质检总耗时 **16 分 43 秒**）
- **仓库范围确认**：未执行 `git push`，未发布抖音，未改动 `sau_wrapper.py` / `login_cookie.py` / `fetch_metrics_playwright.py`，未提交任何密钥或 `.env`，未重录/修改 v5 锁定音轨，未覆盖任何旧版成片。

---

## 1. 改了什么

### 1.1 探针残留三项收尾 + 顺带微调（统一引擎唯一处 `anomaly-coordinates/engine/components/scene_kit.js`）
1. **白卡砍干净（全 18 镜排查）**：
   - 废除原 `rgba(252,250,245,0.88)` + 矩形描边的白色卡片模式；新增 `aralHaloText()`（深墨/深琥珀/深红/深青粗字 + 锐利暖白描边光晕）与 `aralSoftWash()`（边缘渐隐融入地图的无边框轻薄羽化底条，非白矩形卡）。
   - **`150 km` / `1960s` / `68,000 km²` / `30,000 人` / `1987 年` / `60,000 km²` / `2005 年`**：`aralHeroNum` 与 `aralHeadline` 全面去除白矩形框，无框大字直接锚定地图。
   - **`3-2` 面积曲线图（`aral_collapse_curve`）**：彻底去除右侧白底 PPT 大卡片，改细红线带白光底层直接生长在地图上，保留细网格、渐暗面积填充与 `1960 / 1987 (62%) / 1998 (42%) / 2007 (<10%)` 年代节点落点。
   - **`5-1` / `6-2` 大坝剖面（`drawDamSection`）**：彻底去除白底方框，只留克制写实工程坝体线条（含斜影线、芯墙、闸墩）+ `30m 原水位 / 42m ↑` 动态水位线，底部三区标注（`北咸海 · 蓄水` / `13km 坝体` / `南咸海 · 干涸`）拉足间距无碰字。
   - **`4-1` 盐度柱对比 / `5-2` 三项逆转 / `3-3` 盐漠剖面**：全部去除白矩形框，直锚地图；`5-2` 统一黑体（修复 `20+种` 宋体回退）且数字与箭头分离。
   - **`6-2` 结尾选择（`aral_choice`）**：去除所有白卡，左右地理分区（`保眼前饭碗` / `保未来这片海`）直接深色粗字+细引线锚定南北咸海，信息仅出现一次（底部仅留 `评论区站个队`，距字幕 `y=990` 留足 ~250px 安全距）。
2. **HUD / 小标签放大**：
   - 取消顶部冗余拥挤的 6 章节细条；保留左上固定水印（`异常坐标 · 咸海`，`22px` 无白卡，固定位置永不跳动）与右上坐标小字（`20px` 无白卡）。
   - 在水印下方（`y=66..114`）改为单一手机清晰可读的深石板底证据节点条（`25px` 金色 `01 / 10` 编号 + `26px` 白色短标签 + 下沿紧凑进度细轨），不遮挡湖泊主体与底部字幕。
   - `aralAnchorTag` 引线 pill 从 `24px / 18px` 白框升级为 **`30px / 22px` 手机可读无白卡粗字光晕 + 轻薄羽化底条**，仍死锁整数屏幕坐标（零抖动），微调 `2-2` 锡尔河标签避开北侧渠线。
3. **盐尘虚线圈删除（`4-2` `aral_salt_dust`）**：
   - 删除原 `SOUTH_1987` 虚线大圆罩；改用真实古湖盆干涸盐漠范围（`saltbasin` 柔和实边，非几何虚线圈）+ 残余 `WEST_2007` / `NORTH_2008` 真实水体 + 东盆地盐碱颗粒地表纹理。
   - 新增 6 条从真实暴露盐漠出发的二次贝塞尔风向细曲线 + 48 粒随时间连续飘移的盐尘微粒，吹向周边牧场绿洲、下游灌溉农田与盆地周边村庄。
4. **顺带微调**：
   - `drawRealisticTrawler` 取消 `Math.round` 以支持亚像素平滑跟随地图；`1-1` 与 `4-3` 渔船直接锚定在穆伊纳克地理坐标（`ARAL_GEO.MOYNAQ`）不悬空；`1-2` 首段（`p=0..0.44`）承接同坐标渔船并随退水自然淡出，消除 `1-1 → 1-2` 转场渔船突兀消失；`4-3` 船坟场引线锚点落于船头右下方沙岸，零穿船身。

### 1.2 `domino_gate` 三处口径修复（不删规则、不降级 STRICT）
修改文件：`domino_gate.py`、`qa_config.yaml`、`anomaly-coordinates/engine/guards.py`、`anomaly-coordinates/engine/pipeline.py`、`anomaly-coordinates/engine/tests/test_engine.py`。

1. **timeline 口径对齐 EP12 v5 实际 `170.89s`（`R-END-07`）**：
   - `domino_gate.py` Stage 3 优先读取活跃统一引擎的 `render_v2/timeline.json`（`170890ms`，`last_vo_end_ms=169395ms`），仅当不存在时回退旧版 `audio/*_timeline.json`，彻底消除旧 209s 残留导致的 `-38.28s` 误判。
   - 同时新增 active timeline 总时长核对（`abs(duration_s - total_duration_ms/1000) > 0.50s` 即判 `R-END-07` 红灯）；并将 `qa_config.yaml` 中 `outro_tail_s.max` 从 `0.80` 校准为 `1.80`（对齐 v5 及第二季标准 `1.5s` BGM 淡出尾声，`170.89 - 169.395 = 1.495s` 合法，仍严格拦截负尾声、截断口播 `<0.35s` 及拖尾 `>1.80s`）。
2. **`Y-OUTRO-TRAILER` 误报修复且真实 >5s 预告保持硬拦截 `BLOCKED`**：
   - `domino_gate.py` Stage 1 文本源优先读取活跃 `render_v2/timeline.json` 口播 cues（其次 `newflow/script_v5.md`），不再被旧版含下期预告的 `storyboard_v4.json` 污染。
   - 规则语义收紧且升级：结尾站队提问（如「这闸门，你关还是不关？保眼前饭碗，还是保未来这片海？评论区站个队。」）不含预告词不触发误报；若在互动提问后出现真实下期预告词（`下一站` / `下一份卷宗` / `下期` / `下集` / `敬请期待`）且预告正文 `>22` 字（约 `>5s`），直接记入 `red_failures`（`rule_id: "Y-OUTRO-TRAILER"`）并触发 **`BLOCKED`**。
3. **`theme` 默认统一 `bright`**：
   - `qa_config.yaml` 的 `themes.default` 改为 `bright`，`allowed` 增补 `bright`；`domino_gate.py` CLI `--theme` 与默认回退统一为 `bright`，亮主题 `bright` 与 `editorial` 一致豁免暗色边缘亮度红灯误判；`guards.py` 与 `pipeline.py` 将配置中的 `theme`（`bright`）显式透传给 `domino_gate.py`，QA 报告明确输出 `"theme": "bright"`。

### 1.3 静态检查与单测结果
- `node --check anomaly-coordinates/engine/components/scene_kit.js`：通过（exit `0`）
- `python -m engine.render --episode ep12_aral_sea --check`：**5/5 PASS**（`jumpTo_calls: 0`、`raster-fade-duration=0`、`SAFE` 存在、字幕零禁用词/繁体、56 行字幕单行 ≤16 字）
- `python -m pytest engine/tests/test_engine.py -v`：**10/10 PASSED**（`0.56s`，原 9/9 全过 + 新增 `test_domino_gate_ep12_v5_no_false_trailer_and_bright_default` 覆盖 `bright` 默认主题、EP12 v5 无误报、真实 >5s 下期预告触发 `BLOCKED`）

---

## 2. 新成片交付与实测规格

- **成片绝对路径**：`D:\vscode\gemini project\shortvideo\anomaly-coordinates\data\episodes\ep12_aral_sea\render_v2\output\ep12_aral_release_rework_20261226_16x9.mp4`
- **文件大小**：`217,655,399 bytes`（**207.57 MB**）
- **时长（`ffmpeg-skill probe.py` 实测）**：**`170.89s`**（视频流 `170.883333s` / `10,253` 帧，音频流 `170.89s`，与锁定 v5 音轨 `170.89s` 一致）
- **分辨率与编码**：**`1920×1080`**（16:9 横屏），H.264 High，**`60.0 fps` CFR**（`60/1`，`vfr_ratio: 0.0`），音频 AAC 44100 Hz Stereo（192 kbps），含封面轨 `attached_pic`
- **响度实测（严禁兜底）**：
  - 引擎 `ebur128=peak=true` 实测：**`-14.0 LUFS`**，True Peak **`-3.6 dBFS`**（目标 `-14.0 LUFS` / Peak `≤ -1.0 dBFS`）→ **PASS**
  - Domino-Gate `ffmpeg-skill loudness.py` 实测：**`-14.09 LUFS`**（容差 `-14.0 ± 1.5 LUFS`）→ **PASS**

---

## 3. QA 结果原文要点（Domino-Gate 2.2 STRICT）

- **引擎质检报告**：`D:\vscode\gemini project\shortvideo\anomaly-coordinates\data\episodes\ep12_aral_sea\render_v2\output\engine_qa_report.json` → `"overall": "PASS"`
- **Domino-Gate 报告**：`D:\vscode\gemini project\shortvideo\anomaly-coordinates\data\episodes\ep12_aral_sea\visual_qa_report.json`

原文核心字段：
- `episode_id`: `"ep12_aral_sea"`
- `gate_version`: `"2.2"`
- `mode`: `"STRICT"`
- `profile`: `"landscape_180s"`
- `theme`: `"bright"`
- `media_checked`: `true`
- `overall_status`: **`"PASS"`**（CLI `returncode: 0`）
- `internal_errors`: `[]`
- `red_failures`: `[]`（0 红灯）
- `yellow_warnings`:
  - `Y-CV-06`（stage 3）：`"OpenCV 高亮连通域叠显告警 (83 帧)"`（亮底卫星盐滩自然高亮特征触发，未删规则，不影响 `STRICT PASS`）
- `metrics_snapshot`: `duration_s=170.89`, `loudness_lufs=-14.09`, `silence_max_s=0.0`, `static_violations=0`, `header_edge_violations=6`（外缘亮沙卫星像元，非 UI 越界）
- `raw_measurements`: `ebur128_parsed=true`, `probe_backend="ffmpeg-skill"`, `tts_provider="volc"`, `resolution="1920x1080"`, `min_font_px=19`, `is_cfr=true`, `vfr_ratio=0.0`, `pts_gap_spikes=[]`, `jitter_windows=[]`

---

## 4. 抽帧拼图路径与目视自检

- **抽帧拼图路径**：`D:\vscode\gemini project\shortvideo\anomaly-coordinates\data\episodes\ep12_aral_sea\render_v2\output\ep12-rework-full-qa-sheet.png`
- **拼图规格**：`2560×1440`（4 列 × 4 行共 16 格，每格 `640×360` 均标右上角清晰时间码与镜号），`6,000,193 bytes`（5.72 MB）
- **16 格覆盖清单（全量覆盖 8 大核心场景 + 全部 9 个老板发虚时间点）**：
  1. `00:05.0` `1-1` 钩子船 / 150km（渔船锚定穆伊纳克、无白卡）
  2. `00:08.5` `1-2` 退水（老板点 **00:08**：深墨粗字+渔船自然承接淡出、字幕清晰）
  3. `00:14.0` `1-2` 棉T账单（老板点 **00:12** 附近：复古纸质账单+棉田纹，无 T 恤吊牌）
  4. `00:21.5` `1-3` 北岸伏笔（老板点 **00:21**：无白卡深色大字、字幕清晰）
  5. `00:44.0` `2-2` 两河改道（锡尔河/阿姆河细水系+琥珀灌溉渠，无购物袋、无白卡）
  6. `00:54.5` `2-3` 账单盲点（老板点 **00:54**：深色粗字与字幕清晰）
  7. `01:08.5` `3-2` 年表翻牌（无白卡细线面积曲线直接生长在地图上+年代落点）
  8. `01:16.0` `3-3` 2014 东盆地干透 / `60,000 km²` + 无白底盐漠地层剖面
  9. `01:22.5` `3-4` 反直觉问题（老板点 **01:22**：南北岸对比清晰、无粉圈）
  10. `01:41.0` `4-2` 盐尘吹回（无虚线圈，真实盐漠+6 股风向细线与尘粒吹向农田村庄）
  11. `01:52.5` `4-3` 穆伊纳克船坟场（老板点 **01:52**：单艘锈船锚定港口、红线零穿船身）
  12. `02:02.5` `5-1` 科卡拉尔坝（无白底坝体工程线条+30m/42m 水位线+2005年无白卡）
  13. `02:13.5` `5-2` 北咸海三数据（30→42m / 30→8g/L / 1→20+种，无白卡、数字箭头分离）
  14. `02:20.5` `5-3` 南死北活（老板点 **02:20**：深色粗字与字幕锐利可读）
  15. `02:28.5` `6-1` 计划书划掉（老板点 **02:28**：红章落底部留白区，零压「出口外汇」）
  16. `02:46.5` `6-2` 结尾选择（老板点 **02:46**：左右地理分区深色大字无卡+去白底坝体线条+距字幕 ~250px 安全距）
- **逐帧目视结论**：上述 16 格及所有老板问题时间点（`00:08/00:12/00:21/00:54/01:22/01:52/02:20/02:28/02:46`）字幕与画面深色粗字均清晰锐利，白卡清零、盐尘圈清零、HUD 手机可读、无遮挡穿帮、无下期预告。

---

## 5. 旧版未覆盖复核

核验对象：`D:\vscode\gemini project\shortvideo\anomaly-coordinates\data\episodes\ep12_aral_sea\render_v2\output\ep12_aral_release_bright_mapbase_20261226_16x9.mp4`

| 核验时刻 | 文件大小（bytes） | 修改时间（本地） | 修改时间（UTC） | 结果 |
|---|---|---|---|---|
| 渲染前（21:31） | `188,028,693` | `2026/12/26 20:33:18` | `2026/12/26 12:33:18` | 基线记录 |
| 渲染后（22:01） | `188,028,693` | `2026/12/26 20:33:18` | `2026/12/26 12:33:18` | **完全一致，未被覆盖或修改** |

---

## 6. 未决问题

1. **`Y-CV-06` 亮底自然盐滩告警（黄灯，未阻塞 `STRICT PASS`）**：Domino-Gate 2.2 的 OpenCV `gray > 220` 连通域检测在明亮卫星咸海白色盐壳/云斑帧触发 83 帧黄灯提示；本轮严格遵守不删规则、不降级 STRICT，保持如实记录。
2. **`ep12_narration_v5.srt` 第 28 条行首句号**：原文为 `。同样被截断了河水，`（本任务遵守音轨/字幕不动未擅改），后续如老板需精修可单独微调移回第 27 条行尾。
3. **里程碑推送与发布**：本任务已按要求未执行 `git push`、未发布抖音，待老板审阅成片与 `ep12-rework-full-qa-sheet.png` 后由调度统一安排。
