# 任务16执行结果：S02E01 EP12配色全量渲染一版

- **执行时间**：2026-12-26 23:30 ~ 2026-12-27 00:22
- **范围与红线核验**：
  - 全量渲染 18 镜 16:9 横屏一版，**未执行 `git push`**，**未发布**，**未改动**受保护脚本（`sau_wrapper.py` / `login_cookie.py` / `fetch_metrics_playwright.py`），**未提交**任何密钥或 `.env`。
  - **未改动**分镜结构、时间轴、v3 音轨、硬字幕文本或 EP12 配色方案；**BGM/SFX 沿用现有配置 `bgm_mix: false`（无 BGM/SFX，未擅自新增）**。
  - 所有产物均落独立新文件与独立新构建目录，**零覆盖**任何旧版成片、探针、小样、旧 build 目录或音轨。

---

## 1. 新成片规格与实测数据

- **成片绝对路径**：`D:\vscode\gemini project\shortvideo\anomaly-coordinates\data\episodes\s02_ep01_kola_borehole\render_v2\output\S02_EP01_科拉超深钻孔_season2_v3_ep12palette_16x9.mp4`
- **独立构建目录**：`D:\vscode\gemini project\shortvideo\anomaly-coordinates\data\episodes\s02_ep01_kola_borehole\render_v2\output\build_16x9_season2_v3_ep12palette_full\`
- **文件大小**：`207,855,942 bytes`（**198.23 MB**）
- **时长（`ffmpeg-skill probe.py` 实测）**：**`177.47s`**（视频流 `177.466667s` / `10,648` 帧，音频流 `177.47s`，与确认版 v3 音轨 `177.47s` 严丝合缝）
- **分辨率与编码**：**`1920×1080`**（16:9 横屏，SAR `1:1`），H.264 High，**`60.0 fps` CFR**（`60/1`，`variable_frame_rate_suspected: false`，`vfr_ratio: 0.0`），码率 `9.37 Mbps`（视频 `9.16 Mbps` / 音频 AAC 44100 Hz Stereo `189 kbps`），已嵌入硬字幕与封面轨 `attached_pic`。
- **BGM / SFX 说明**：沿用 `episode.json` 现有配置 `"bgm_mix": false`，采用东方浩然 2.0 确认版纯口播音轨 `audio/s02e01_narration_v3.mp3`（经 `alimiter=limit=0.84:level=disabled` + `loudnorm=I=-14:TP=-1.0:LRA=7` 规范化），未擅自新增 BGM 或 SFX。
- **响度实测（严禁兜底）**：
  - 统一引擎 `ebur128=peak=true` 实测：Integrated **`-14.1 LUFS`**（目标 `-14.0 ± 1.0 LUFS`），True Peak **`-3.9 dBFS`**（目标 `≤ -1.0 dBFS`）→ **PASS**
  - Domino-Gate `ffmpeg-skill loudness.py` 实测：Integrated **`-14.15 LUFS`**（容差 `-14.0 ± 1.5 LUFS`，`ebur128_parsed: true`）→ **PASS**

---

## 2. 渲染与 QA 暴露硬伤及最小修复记录

本轮严格遵循「除非渲染/QA 暴露硬伤需最小修复（统一引擎一处改，EP12 回归复跑）」原则，共修复 3 处实测暴露的硬伤（均不动分镜/时间轴/音轨/字幕/配色）：

1. **多级大跨度变焦 WebGL 上下文耗尽（`1-2` 8 级变焦出现 `luma0` 黑快照 + `2-1` 7 级变焦 90s 超时）**：
   - 根因：`scene_kit.js` 原 `buildSnaps()` 使用 `Promise.all` 并发创建 7~8 个 `3168×1782` MapLibre WebGL 实例且未释放，触发 Chromium WebGL 上下文上限导致后 5 级快照黑帧。
   - 最小修复：统一引擎 `anomaly-coordinates/engine/components/scene_kit.js` 改为串行截快照并在抓取 2D 画布后保留 `map.transform.clone()` 精确投影、即刻 `map.remove()` 释放 WebGL 上下文；`anomaly-coordinates/engine/pipeline.py` 将单镜准备超时由 `90s` 放宽至 `180s`。
   - 实测复验：`1-2` 全 8 级快照 `luma 44~69`、`2-1` 全 7 级快照 `luma 46~63`，18 镜全部非零高亮、零黑帧。
2. **`RED_FRAME_TIMING` 连续重复帧尖峰（首轮实测 `run=62 > 15`）**：
   - 根因：`kolaS2CamAt` 原在 `p >= settle`（72%）处将相机硬锁至完全静止，导致尾段连续 3~4 秒帧间像素差为 `0.0000`。
   - 最小修复：统一引擎 `anomaly-coordinates/engine/components/scene_kit.js` 中 `kolaS2CamAt` 改用全程 `C∞` 单调缓动 `0.68 * easeOutCubic(p) + 0.32 * p`（导数恒 `>= 0.32`，前 72% 完成约 90% 主位移、尾段 10% 极缓单调微漂到位，零回弹/零反转/文字仍死锁整数像素），仅影响 `kola_s2_*`、不触动 EP12 `aral_*`。
   - 实测复验：镜 `5-1` 全 907 帧 `full_max_dup = 0`（最小 MAD `0.5325`），复跑 Domino-Gate STRICT 后 `RED_FRAME_TIMING` **彻底清零**。
3. **`R-END-07` 片尾收尾时长误报 `0.00s`**：
   - 根因：`domino_gate.py` 读取 `render_v2/timeline.json` 时未从 S02 `cues` 末条（`end_ms: 175966`）提取口播结束时刻，回退取了末镜总长 `177470ms`。
   - 最小修复：`domino_gate.py` 在 `last_vo_end_ms` 缺失时优先取 `max(c["end_ms"] for c in tl_doc["cues"])`（不放宽任何阈值）。
   - 实测复验：真实片尾收尾时长 `177.470 - 175.966 = 1.504s`（落入 `[0.35, 1.80]s`），复跑后 `R-END-07` **通过清零**。

> 注：渲染期间还发生一次系统零点遗留批处理并发写入导致 `2-1 / 2-2 / 3-2 / 7-1` 四个 raw 缓存截断，已在拼接前通过全 18 镜完整性扫描发现并用 `--workers 1` 定向重渲修复，最终成片 18 镜全部完整无损。

---

## 3. Domino-Gate 2.2 STRICT 质检结论（如实记录，不放水）

- **引擎质检报告**：`D:\vscode\gemini project\shortvideo\anomaly-coordinates\data\episodes\s02_ep01_kola_borehole\render_v2\output\engine_qa_report.json`
  - `B8/G2 响度实测[16x9]`：**`PASS`**（`-14.1 LUFS` / Peak `-3.9 dBFS`）
  - `E1 Domino-Gate 安全区实测[16x9/landscape_180s]`：**`FAIL`**（`returncode: 1`，见下表实测）
- **Domino-Gate 报告**：`D:\vscode\gemini project\shortvideo\anomaly-coordinates\data\episodes\s02_ep01_kola_borehole\visual_qa_report.json`

| 字段 | 最终实测值 |
|---|---|
| `episode_id` / `gate_version` / `mode` / `profile` / `theme` | `s02_ep01_kola_borehole` / `2.2` / `STRICT` / `landscape_180s` / `bright` |
| `overall_status` | **`BLOCKED`**（由 3 红灯收敛至 **1 红灯**；视觉/时序/片尾/响度/分辨率/脚本全绿） |
| `internal_errors` | `[]` |
| `red_failures`（共 1 项） | **`R-AUD-03`**（Stage 2）：`"检测到静音空洞 1.49s > 0.8s"` |
| `yellow_warnings`（共 1 项） | `Y-CV-06`（Stage 3）：`"OpenCV 高亮连通域叠显告警 (87 帧)"`（明亮卫星底图自然高亮特征） |
| `metrics_snapshot` | `duration_s=177.47`, `loudness_lufs=-14.15`, `silence_max_s=1.493`, `static_violations=0`, `header_edge_violations=355`（亮底外缘地形像元，亮主题豁免非越界） |
| `raw_measurements` | `ebur128_parsed=true`, `probe_backend="ffmpeg-skill"`, `tts_provider="volc"`, `resolution="1920x1080"`, `min_font_px=19`, `is_cfr=true`, `vfr_ratio=0.0`, `pts_gap_spikes=[]`, `jitter_windows=[]` |

### 唯一残留红灯 `R-AUD-03` 的精确实测定位
- 使用 `ffmpeg-skill silence.py`（`-35.0dB`, `d=0.8`）实测全片静音段仅有一处：**`[175.943s, 177.436s]`（时长 `1.493s`，`digital silence = 0.0s`）**。
- **正片全部口播区间 `0.000s ~ 175.943s` 静音空洞为 `0.00s`（完全无断气/空洞）**。
- 该 `1.493s` 恰好是确认版 v3 纯人声配音末尾 `175.966s ~ 177.470s` 的 `1.50s` 标准尾声留白；因本任务明确约束「不改音轨、沿用现有 `bgm_mix: false` 不擅自新增 BGM、红灯不许放水」，未修改音轨亦未削弱 `R-AUD-03`，如实记为 **`BLOCKED`（仅片尾无 BGM 静音项）**。后续若为 v3 混入 BGM 淡出底轨，该项将自然归零转 `PASS`。

---

## 4. 18 镜抽帧拼图路径与目视核验

- **抽帧拼图绝对路径**：`D:\vscode\gemini project\shortvideo\anomaly-coordinates\data\episodes\s02_ep01_kola_borehole\render_v2\output\s02e01-season2-full-qa-sheet.png`
- **规格**：`1920×2352`（3 列 × 6 行共 18 格，每格 `640×360` 视频帧 + 独立 `32px` 顶部标题条标注 `#镜序 [镜号] mm:ss.ff · 主题`，零遮挡视频画幅），文件大小 `8,028,074 bytes`（7.66 MB）。
- **18 镜全量覆盖与目视核验结果**：
  1. `#01 [1-1] 00:05.50 · 开场钩子`：SG-3 真实卫星正俯视、钻塔+钻头、EP12 暖白光晕深墨粗字「钻到 12,262 米，为什么停下？」、左上水印与深度 HUD `80%` 分离清晰。
  2. `#02 [1-2] 00:18.80 · 拉远科拉半岛`：全半岛真实卫星底图无黑块（WebGL 串行修复生效）、单标注「科拉半岛 · 北极圈边缘」。
  3. `#03 [2-1] 00:28.00 · 1970开钻7000m`：推近钻孔、金线推进 `2,396 m` + 青色目标虚线。
  4. `#04 [2-2] 00:36.20 · 目标抬至15000m`：金线 `5,564 m` + 向下延展至 15,000 米的青色虚线。
  5. `#05 [2-3] 00:48.70 · 7000m玄武岩证伪`：左侧红线划掉「教科书预测：玄武岩 → 实测：全是花岗岩」，右侧主标「7,000 米：没有玄武岩」。
  6. `#06 [2-4] 00:54.00 · 6km远古化石`：克制写实化石涡旋图标锚定钻孔，标注「6 公里 · 远古化石」。
  7. `#07 [2-5] 00:59.00 · 沸腾泥浆带氢气`：正俯视井口泥浆池 + 氢气上升微泡动效，标注「泥浆带氢气」。
  8. `#08 [3-1] 01:09.80 · 1979世界第一`：金线推进至 `9,583 m`，标注「1979 · 世界第一」。
  9. `#09 [3-2] 01:17.24 · 12262m落锤`：金线定格 `12,262 m` 垂深纪录、青线仍悬在前方，计数与钻头分离。
  10. `#10 [4-1] 01:23.50 · 180°C超预期高温`：钻头深红热晕、`11,882 m` HUD，标注「180℃ · 远高于预期」。
  11. `#11 [4-2] 01:33.20 · 德国KTB对比`：欧洲大尺度双点连线同框对比「德国 9,101 米 · 260℃」，明亮清晰。
  12. `#12 [4-3] 01:41.15 · 岩石塑性流动`：正俯视井壁向心热塑性流纹，径向羽化彻底无切边穿帮。
  13. `#13 [4-4] 01:49.20 · 1984咬断5km钻杆`：金线在 `~7,000 m` 处错位断裂 + 红色断裂斜杠，标注「1984 · 咬断 5 公里钻杆」。
  14. `#14 [5-1] 02:05.68 · 金线止步/青线未达`：金线封存于 `12,262 m`、青线通向「目标 15,000 m（无人走完）」，主标「金线到此为止」。
  15. `#15 [6-1] 02:17.00 · 卡塔尔水平井对比`：竖向科拉金线 vs 横向卡塔尔青线同框，标注「总长 12,289 · 垂深 1,387」。
  16. `#16 [6-2] 02:25.40 · 仅划破地壳约1/3`：半透明地壳厚度带（约 35 km）对照 `12.26 km` 金线，标注「只划破地壳约 1/3」。
  17. `#17 [6-3] 02:37.50 · 地热深部能源`：深部热晕叠加钻塔，标注「地热 · 深部能源绕不开」。
  18. `#18 [7-1] 02:54.80 · 闭环站队帧`：顶部无卡账单句「20 多年 · 一口井 · 12,262 米 · 经费耗尽」完整居中，左右站队「继续砸钱往下钻 / 及时封存止损」引线零交叉，底部硬字幕清晰锐利。

- **硬约束目视总评**：全程 16:9 明亮真实卫星底图、EP12 四边暗角+经纬线+深墨粗字暖白光晕、一屏一标注、数字不重复、计数与钻头分离、无白卡/面板/OPTION 卡、无卡通贴纸、无亮底白字发虚、无遮挡穿帮、无下期预告/留人话术。

---

## 5. 校验与回归实测（全部代码定稿后实跑）

| 校验命令 | 实测结果 | 退出码 |
|---|---|---|
| `node --check anomaly-coordinates/engine/components/scene_kit.js` | 语法检查通过 | `0`（PASS） |
| `python -m engine.render --episode s02_ep01 --check` | **5/5 PASS**（18 镜 · `177.47s`；`jumpTo_calls: 0`、`raster-fade-duration=0`、`SAFE` 存在、字幕零禁用词/繁体、69 行合规） | `0`（PASS） |
| `python -m engine.render --episode ep12_aral_sea --check`（EP12 回归） | **5/5 PASS**（18 镜 · `170.89s`；`jumpTo_calls: 0`、`raster-fade-duration=0`、`SAFE` 存在、字幕零禁用词/繁体、56 行合规，**EP12 零回退**） | `0`（PASS） |
| `python -m pytest engine/tests -q` | **`10 passed, 1 warning in 0.32s`** | `0`（PASS） |
| 受保护脚本核验（`sau_wrapper.py` / `login_cookie.py` / `fetch_metrics_playwright.py` / `.env`） | `git diff --name-only` 输出为空，零改动 | `0`（PASS） |

---

## 6. 旧版未覆盖核验

全部既有成片、探针、小样、旧构建目录与 v3 音轨/字幕在任务前后逐字节核对均**原封未动**：

| 资产路径（`render_v2\output\` 或 `audio\`） | 字节大小 | 修改时间 | 核验结论 |
|---|---:|---|---|
| `S02_EP01_科拉超深钻孔_16x9.mp4` | `36,673,306` | `2026/12/25 23:36:44` | 未覆盖 |
| `S02_EP01_科拉超深钻孔_16x9_bgm.mp4` | `36,722,395` | `2026/12/25 23:50:41` | 未覆盖 |
| `S02_EP01_科拉超深钻孔_16x9_map_bgm.mp4` | `59,481,646` | `2026/12/26 01:25:45` | 未覆盖 |
| `S02_EP01_科拉超深钻孔_9x16_safe.mp4` | `32,412,507` | `2026/12/25 23:05:41` | 未覆盖 |
| `s02e01-season2-probe6.png` | `5,850,395` | `2026/12/26 22:39:24` | 未覆盖 |
| `s02e01-season2-probe6-ep12palette.png` | `6,185,053` | `2026/12/26 23:17:43` | 未覆盖 |
| `s02e01-probe-palette-compare.png` | `11,930,041` | `2026/12/26 23:17:44` | 未覆盖 |
| `s02e01-season2-motion10s.mp4` | `10,861,336` | `2026/12/26 22:43:55` | 未覆盖 |
| `s02e01-season2-motion10s-ep12palette.mp4` | `10,950,162` | `2026/12/26 23:18:00` | 未覆盖 |
| `build_16x9/`、`build_9x16/`、`build_16x9_season2_v3/`、`build_16x9_season2_v3_ep12palette/` | 独立保留 | 原时间不变 | 未污染 |
| `audio/s02e01_narration_v3.mp3` & `render_v2/audio/s02e01_narration_v3_subtitles.srt` | `4,260,717` / `4,829` | `22:26:45` / `22:34:10` | 未覆盖 |

---

## 7. 未决问题（待老板审阅拍板）

1. **`R-AUD-03` 片尾 `1.493s` 静音红灯（因 `bgm_mix: false` 无 BGM 底轨）**：本版严格按令沿用纯口播 v3 音轨、未擅自新增 BGM，正片口播段零静音，仅 `175.943–177.436s` 片尾留白触发 `R-AUD-03`。若老板看片认可画面，建议下一版补配低存在感纪录片 BGM 淡出尾声（或经阿聆/老板定版混音轨后复跑装配与 STRICT QA），即可实现全绿 `PASS`。
2. **`Y-CV-06` 亮底自然卫星地貌高亮黄灯（87 帧）**：与 EP12 返工版一致，系明亮卫星底图自然高反光湖岸/云斑像元触发 OpenCV 提示，不阻塞 STRICT PASS，未删规则如实保留。
3. **本机定时批处理残留提醒**：执行期间观测到系统在 `23:59` 自动触发了仓库根目录下遗留的 `map0.bat` 等脚本并对 `s02_ep01` 构建目录并发写入（本轮已排查补渲清零，未触碰系统计划任务）；建议后续由老板清理该遗留计划任务，避免再次干扰夜间渲染。
4. **提交与发布**：本任务已严格遵守不 `git push`、不发布；请老板先审阅成片 `S02_EP01_科拉超深钻孔_season2_v3_ep12palette_16x9.mp4` 与 18 镜抽帧拼图 `s02e01-season2-full-qa-sheet.png` 后再决定下一轮调整或合并推送。
