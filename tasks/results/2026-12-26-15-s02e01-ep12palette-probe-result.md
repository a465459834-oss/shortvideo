# 任务15执行结果：S02E01 探针底图配色对齐 EP12 返工版

- **执行时间**：2026-12-26 23:03 ~ 23:20
- **范围约束确认**：严格执行「只重出探针抽帧与 10 秒动态小样、不全量渲染、不 `git push`、不覆盖上一版探针/小样/旧成片/旧音轨、统一引擎一处改（`scene_kit.js`）、EP12 零回退」，未改动受保护脚本（`sau_wrapper.py` / `login_cookie.py` / `fetch_metrics_playwright.py`），未改动分镜/时间轴/音轨/字幕，未提交任何密钥或 `.env`。

---

## 1. 改了什么（具体参数与色值前后对照）

仅修改统一引擎组件库一处文件：`anomaly-coordinates/engine/components/scene_kit.js`（`kola_s2_*` 模块），直接复用 EP12 已验证的 `aralBg`（含 `aralVignette` 与测绘经纬细线）、`AK` 色板与 `aralHaloText`，**未改动任何 EP12 `aral_*` 组件代码、未换卫星图源、未给科拉地貌染色或叠加色偏滤镜**。

### 1.1 底图处理层对照（`ks2Bg` → 复用 `aralBg`）

| 项目 | 改动前（任务14 `ks2Bg`） | 改动后（任务15 复用 `aralBg`） |
|---|---|---|
| 卫星瓦片层 (`satStyle`) | Esri World Imagery，`brightness 0.0~0.96, saturation 0.08, contrast 0.14` | **保持不变**（与 EP12 共用同一组参数，真实地貌不动） |
| 四边柔暗角 (`aralVignette`) | **无**（仅底部 `170px` 字幕暗带 → 画面发平） | 复用 EP12 `aralVignette()`：顶 `rgba(12,24,40,0.22→0)` (`0..112px`)、左右 `rgba(12,24,40,0.16→0)` (`110px`)、底字幕柔暗渐变 `rgba(10,18,30,0.74→0.56→0.18→0)` (`H-175..H`) |
| 测绘经纬细线 | **无** | 复用 EP12 极克制测绘经纬细线 `rgba(15,23,42,0.06)`（`lw=1`，竖线步长 `240px`、横线步长 `200px`） |

### 1.2 标注色板与文字/线条样式对照（`KS2` → 对齐 `AK`）

| 语义项 | 改动前（任务14 `KS2`） | 改动后（任务15 对齐 EP12 `AK`） |
|---|---|---|
| 金线主色（已钻进尺） | `#F59E0B` + 深暗外廓 `rgba(11,22,38,0.78)` + `#FDE68A` 芯线 | `AK.amberLine` **`#B45309`** + 暖白外廓 `rgba(252,249,242,0.90)` + `AK.hudGold` **`#FBBF24`** 芯线 |
| 青线主色（未达目标 15,000m） | `#06B6D4` + 深暗外廓 `rgba(11,22,38,0.68)` + `#67E8F9` 刻度 | `AK.teal` **`#0C5E74`** + 暖白外廓 `rgba(252,249,242,0.90)` + `#0E7490` 芯线 |
| 警示/高温/划掉红 | `#EF4444` / `#FCA5A5` / `rgba(220,38,38,0.74)` | `AK.crimsonLine` **`#B91C1C`** / `AK.crimson` **`#991B1B`** / `rgba(185,28,28,0.68)` |
| 标注文字排版（`ks2Callout` / 镜18账单句 / 镜5证伪字 / 镜14目标字 / 镜16比例注） | 深底圆角 pill `rgba(11,22,38,0.86)` + 白字 `#F8FAFC` / 浅灰 `#CBD5E1` | **EP12 式深墨粗字+暖白光晕直接长在地图上**：主字 `AK.ink` **`#0B192C`**、副字 `AK.sub` **`#1E293B`**、强调字 `AK.amber` **`#8A3B08`** / `AK.teal` **`#0C5E74`** + 暖白光晕 `rgba(252,249,242,0.94~0.95)`（`aralHaloText`，无白卡、无深底 pill）；`ks2Callout` 保留细引线（暖白外廓+色线）+ 定位圆圈 + 4px 细色竖标 |
| 顶部固定水印与坐标小字 (`ks2Chrome`) | 左右两个深底圆角 pill (`rgba(11,22,38,0.74)`) + 白字/浅黄字 | 复用 `aralHaloText` 直接落图：左上 `72, 24` (`top:14px, left:72px`) 深墨 `#0B192C` + 暖白光晕；右上 `W-72, 24` 深琥珀 `#8A3B08` + 暖白光晕 |
| 常驻左上角深度 HUD (`ks2DepthHud`) | `rgba(11,22,38,0.84)` + `#F59E0B` / `#FDE68A` + `rgba(6,182,212,0.34)` | 对齐 `AK.hudBg` **`rgba(15,23,42,0.84)`** + `AK.hudGold` **`#FBBF24`** + 青条 `rgba(12,94,116,0.58)`，红警态采用 `AK.crimsonLine` **`#B91C1C`** 侧条 |
| 镜12 热塑性流动羽化细节 | 径向热区裁切边界 `±320px`（左湖边缘可见轻微竖向裁切线） | 扩宽裁切边界至 `±440px`，径向衰减完全归零，零切边穿帮 |

---

## 2. 交付产物路径

所有产物均写入独立新路径，**未覆盖**任务 14 探针、小样、旧版成片或音轨：

1. **6 镜 EP12 配色探针拼图**（`1920×1620`，2 列 × 3 行，取帧时间点与任务 14 完全一致，实叠对应字幕）：
   - `D:\vscode\gemini project\shortvideo\anomaly-coordinates\data\episodes\s02_ep01_kola_borehole\render_v2\output\s02e01-season2-probe6-ep12palette.png`（`6,185,053 bytes`）
   - 取帧时间点核对：镜 1 (`1-1`, `t=5.495s`, `p=0.55`)、镜 5 (`2-3`, `t=9.889s`, `p=0.92`)、镜 9 (`3-2`, `t=5.302s`, `p=0.92`)、镜 12 (`4-3`, `t=5.472s`, `p=0.92`)、镜 14 (`5-1`, `t=13.900s`, `p=0.92`)、镜 18 (`7-1`, `t=15.501s`, `p=0.92`)。
2. **新旧配色左右对比拼图**（`1920×3294`，6 行 × 2 列，左 `OLD` 右 `EP12配色`，逐镜同帧并排）：
   - `D:\vscode\gemini project\shortvideo\anomaly-coordinates\data\episodes\s02_ep01_kola_borehole\render_v2\output\s02e01-probe-palette-compare.png`（`11,930,041 bytes`）
3. **10 秒动态小样（EP12 配色版）**（`0.0–10.0s`，`1920×1080`，`60 fps` CFR，600 帧，含 v3 音轨对应段与硬字幕）：
   - `D:\vscode\gemini project\shortvideo\anomaly-coordinates\data\episodes\s02_ep01_kola_borehole\render_v2\output\s02e01-season2-motion10s-ep12palette.mp4`（`10,950,162 bytes`，实测时长 `10.000s`）
4. **独立临时渲染目录**（不污染任务 14 `build_16x9_season2_v3`）：
   - `D:\vscode\gemini project\shortvideo\anomaly-coordinates\data\episodes\s02_ep01_kola_borehole\render_v2\output\build_16x9_season2_v3_ep12palette\`

---

## 3. 校验与实测数据

### 3.1 静态扫描、EP12 回归与单测（最终精修后实跑）

| 命令 | 实测结果 | 退出码 |
|---|---|---|
| `node --check anomaly-coordinates/engine/components/scene_kit.js` | 语法无错误 | `0`（PASS） |
| `python -m engine.render --episode s02_ep01 --check` | **5/5 PASS**（18 镜 · `177.47s`；`jumpTo_calls: 0`、`raster-fade-duration=0`、`SAFE` 存在、字幕零禁用词/繁体、69 行单行 `≤16` 字无孤立标点） | `0`（PASS） |
| `python -m engine.render --episode ep12_aral_sea --check`（EP12 回归） | **5/5 PASS**（18 镜 · `170.89s`；`jumpTo_calls: 0`、`raster-fade-duration=0`、`SAFE` 存在、字幕零禁用词/繁体、56 行合规，**EP12 零回退**） | `0`（PASS） |
| `python -m pytest engine/tests/test_engine.py -q` | **10 passed, 1 warning in 0.52s** | `0`（PASS） |

### 3.2 10 秒动态小样响度与文字漂移实测

- **音频响度实测**（`guards.measure_loudness` / `ebur128=peak=true`）：
  - Integrated：**`-14.2 LUFS`**（目标 `-14.0 ± 1.0 LUFS`，PASS）
  - True Peak：**`-3.9 dBFS`**（目标 `≤ -1.0 dBFS`，PASS）
- **文字漂移像素实测**（`s02e01-season2-motion10s-ep12palette.mp4`，采样镜 1 连续缩放运动段 `frames 160..420`，`2.67s–7.00s` 共 `261` 帧）：
  - **锁屏唯一标注**（「钻到 12,262 米，为什么停下？」，ROI `x=1192..1630, y=248..316`）：
    - OpenCV 相位相关最大亚像素位移：**`dx_max = 0.0412 px`，`dy_max = 0.0411 px`**（暖白光晕字形掩码 `luma>195` 相位相关：**`dx_max = 0.0269 px`，`dy_max = 0.0289 px`**）
    - 帧 160 vs 帧 420 字形外接框整数坐标：`[0..429, 0..66]` → `[0..429, 0..66]`（**整数像素漂移 `0.00 px`**）
  - **左上固定水印**（「异常坐标 · 科拉超深钻孔」，ROI `x=72..290, y=14..42`）：
    - 帧 160 vs 帧 420 字形外接框整数坐标：`[0..217, 0..20]` → `[0..217, 0..20]`（**整数像素漂移 `0.00 px`**）
    - 原始 ROI 相位相关：`dx_max = 0.5467 px, dy_max = 0.0517 px`（系去深底 pill 后 92% 不透明暖白光晕外缘透出下方缓慢缩放的卫星地形所致，字形本身锚定整数坐标 `(72, 24)` 无抖动）
  - **开阔运动卫星底图区 MAD 对照**（ROI `x=220..620, y=420..720`）：帧间平均像素绝对差 `0.7924`（地图平稳单调缓动）
- **6 镜卫星底图快照亮度实测**：`1-1` `z14.37/luma65`、`2-3` `z12.37/luma63`、`3-2` `z12.17/luma63`、`4-3` `z13.92/luma65`、`5-1` `z11.17/luma65 z12.17/luma70`、`7-1` `z11.67/luma69 z12.67/luma68`（明亮清晰、与任务 14 一致、零黑底/零洗灰）。

---

## 4. 自检结论（逐项对照硬约束）

| # | 自检项 | 核验依据（实测 + 目视复核 `probe6` / `compare` / `motion10s` 6 帧抽检） | 结论 |
|---|---|---|---|
| 1 | **配色对齐 EP12** | 统一复用 `aralBg` + `AK` 色板（`#0B192C` / `#8A3B08` / `#B45309` / `#991B1B` / `#B91C1C` / `#0C5E74` / 暖白光晕 / `hudBg` + `hudGold`），撤除高饱和霓虹色与深底白字 pill；真实科拉苔原/湖泊地貌未染色伪造 | **PASS** |
| 2 | **四边暗角** | `ks2Bg` 直接调用 `aralBg` → `aralVignette()`，顶部/左右柔和收边、底部字幕柔暗托底，消除原版画面发平感 | **PASS** |
| 3 | **经纬线** | 复用 `aralBg` 极克制测绘经纬细线 `rgba(15,23,42,0.06)`，增添纪录片测绘质感且不干扰地形 | **PASS** |
| 4 | **深色粗字可读（含金青线可读性）** | 目视复核全 6 镜及对比图：深墨粗字+暖白光晕在暗湖、深苔原与亮灰岩上均锐利清晰，无亮底白字薄描边、无白卡/面板/OPTION 卡；金线（`#B45309`+暖白外廓+`#FBBF24`芯）与青线（`#0C5E74`+暖白外廓+`#0E7490`芯）双线区分明确；底部白字深半透明字幕位置固定清晰 | **PASS** |
| 5 | **遮挡穿帮** | 6 镜零遮挡：镜 18 顶部账单句与井架留足净空、左右站队引线零交叉；镜 12 首轮发现左湖轻微渐变裁切边后已扩宽至 `±440px` 重渲清零；数字 `12,262` / `7,000` / `15,000` 全屏唯一、计数常驻左上角 `y=72` 与钻头分离 | **PASS** |
| 6 | **旧版未覆盖** | 核验 `s02e01-season2-probe6.png` (`5,850,395 B`, `22:39:24`)、`s02e01-season2-motion10s.mp4` (`10,861,336 B`, `22:43:55`)、旧版 4 个成片 MP4 及 `audio/s02e01_narration_v3.mp3/.srt`、`build_16x9_season2_v3/` 均原封未动 | **PASS** |

---

## 5. 未决问题（待老板审阅拍板）

1. **配色方案最终拍板与全量渲染授权**：请老板审阅 `s02e01-probe-palette-compare.png`（左右直观对比旧版 vs EP12 配色）、`s02e01-season2-probe6-ep12palette.png` 与 `s02e01-season2-motion10s-ep12palette.mp4`。本任务严格按令未执行 18 镜全量渲染、未执行 `git push`，待拍板后可启动 S02E01 v3 全量渲染。
2. **镜 14（`5-1`）中景卫星瓦片天然拼接色差**：在 `raw_5_1.png` / 镜 14 中可见 Esri World Imagery 在该缩放级别（`z11–12`）存在原始卫星影像区块色差（为真实底图本身特征，新旧两版均一致存在）；因规则要求不换图源、不动底图，未作篡改，如需微调镜 14 缩放级避开拼接缝，可在全量前指令调整。
