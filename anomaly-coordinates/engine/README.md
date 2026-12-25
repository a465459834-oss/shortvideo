# 统一渲染引擎（engine/）

造一台放映机，每集换胶片。旧 `epXX_phase_b_render.py` 保留兼容，新集一律走引擎。

## 三层架构

| 层 | 位置 | 内容 |
|---|---|---|
| 引擎层 | `engine/render.py` `pipeline.py` `guards.py` `config.py` | 逐帧截图（Playwright 60fps，`__SEEK__` 确定性时钟）、PNG 序列落盘编码、字幕烧录、FFmpeg 合成、响度标准化、探针图、单镜重渲、抽帧+实测质检 |
| 组件层 | `engine/components/scene_kit.js` + `registry.json` | 32 个程序化组件（钩子裂缝/剖面下潜/地图定位/计数器/曲线/对照柱/落锤大字/双卡结尾等 10 个家族），参数 schema 与安全区约束在 registry |
| 数据层 | `data/episodes/<集>/render_v2/episode.json` | 每集一份：坐标、镜头表（组件+参数）、时间轴/音轨/字幕路径、双轨输出名、强调色 |

## 一条命令（老板回家）

仓库根双击 `一键渲染S02E01.bat`，或手动：

```bash
cd anomaly-coordinates
python -m engine.render --episode s02_ep01 --check            # 配置+防坑扫描
python -m engine.render --episode s02_ep01 --probe            # 每镜3帧探针图
python -m engine.render --episode s02_ep01 --full --approved  # 双轨全量+质检
python -m engine.render --episode s02_ep01 --full --approved --only 1-1,5-8 --force
```

依赖：`pip install -r data/episodes/s02_ep01_kola_borehole/render_v2/requirements.txt`
+ `playwright install chromium`（本机有 Chrome/Edge 可跳过）。

## 新一集怎么做（填配置拼组件）

1. 复制上一集 `render_v2/` 为新集目录，换音轨/字幕，生成 `timeline.json`（`scripts/make_timeline.py`）。
2. 改 `episode.json`：`episode_id/slug/title/coordinates`，镜头表逐镜选组件
   （组件清单与参数见 `engine/components/registry.json`），`params.title` 必填，
   大数字用 `big+unit+countTo`（计数器动态算，禁硬编码换算值 R-VIS-14），
   强调色 `accent: red|gold|cyan|blue`。
3. 镜头 `start_ms/end_ms` 必须首尾连续、与 timeline 镜数/总时长对账——
   `python -m engine.render --episode <id> --check` 全过才许渲。
4. `--probe` 看探针图 → `--full --approved` 出片，质检报告
   `output/engine_qa_report.json` 必须 PASS 且附实测值。
5. 新组件：在 `scene_kit.js` 的组件表加绘制函数 + `registry.json` 注册，
   全系列立即可用；不要再复制整份渲染脚本。

## 内建防坑（第一季 38 条 bug，详见 render_v2/qa/08-阿码-第一季bug清单.md）

- **假通过治理 G1/G2**：每项检查必须附实测值，测不出来 = FAIL；
  响度解析失败严禁兜底 -14.0；配置与 timeline 对账不一致直接 BLOCKED。
- **安全区 E1**：组件 SAFE 常量静态扫描 + 渲染后 Domino-Gate STRICT 逐帧实测。
- **抖帧 D7**：静态扫描 `jumpTo` 零容忍；MapLibre 必须 `raster-fade-duration:0`。
- **字幕 C1/C3/B7**：单行 ≤16 字、禁孤立标点、禁纠偏字/繁体进硬字幕。
- **工程 F1/F2/F3**：PNG 序列落盘单次编码（禁管道直喂）；封面轨
  attached_pic；探针先行 + raw 缓存增量重渲。
- **音频 B4/B8**：`alimiter=level=disabled`；链尾 loudnorm I=-14/TP=-1.0 后实测复核。

## 旧脚本迁移路径

旧集不强制迁移（`epXX_phase_b_render.py` 原样保留）。新集/重制集按上面
五步建 `episode.json`；旧集若重渲，优先把镜头表迁成 episode.json 走引擎，
组件缺口补进 scene_kit + registry，而不是再分叉一份脚本。

## 已知缺口（未实渲验证）

- 云端无 Playwright/Chromium：引擎只过了语法/stub/配置校验测试
  （`python -m engine.tests.test_engine`），首次本地探针图即实渲验证。
- Domino-Gate 无竖屏 180s profile：9x16 质检会如实 FAIL 并写明原因，
  待阿码补 `vertical_180s` profile 后自动转 PASS 判定。
- 场景为程序化绘制（示意多边形），未接真实地图瓦片（版权台账缺口）。
- BGM/音效未混，只有定版干声；混音后须复测响度过阿聆评审。
