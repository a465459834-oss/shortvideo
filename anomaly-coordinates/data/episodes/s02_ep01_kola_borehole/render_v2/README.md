# S02E01《科拉超深钻孔》一键渲染

音轨定版 v2.2（东方浩然，178.05s，阿聆评审通过）+ 阿镜分镜 v3 锁定版（32 镜）。
方式同仓库 Phase B：Playwright 无头 Chromium 逐帧 `__SEEK__` 截图（60fps）→ FFmpeg 拼接烧字幕混音轨。

## 三步出片

1. **拉代码**：`git pull`（本目录随仓库一起下来，音轨字幕都在仓内）
2. **双击**：仓库根目录的 `一键渲染S02E01.bat`（Windows）或运行 `./一键渲染S02E01.sh`（Mac/Linux）
3. **等出片**：脚本自动装依赖 → 出探针图（看一眼画面，按任意键继续）→ 双轨全量渲染 → 预检 + Domino-Gate STRICT 质检 → 打开输出目录

前提：本机装有 Python 3.10+（Windows 安装时勾选 Add to PATH）。其余依赖脚本自动装。

## 产物（output/，不入仓）

- `S02_EP01_科拉超深钻孔_9x16_safe.mp4`（1080×1920，主发）
- `S02_EP01_科拉超深钻孔_16x9.mp4`（1920×1080，合集版）
- `build_*/qa_9frames.png`（9 帧抽帧图）、`build_9x16/probe/probe_sheet.png`（探针图）
- 时长约 178.05s，60fps CFR，响度约 -14 LUFS

渲染后把 QA 结果 + `qa_9frames.png` 发回调度，阿眸审成片、老板拍板后再发布，不自动发布。

## 目录内容

| 路径 | 说明 |
|---|---|
| `timeline.json` | 80 条字幕 cue + 32 镜场景时间轴（由 SRT 生成） |
| `audio/s02e01_narration_v2.2.mp3` | 定版音轨（勿改，改了要重过阿聆评审；已做 .gitignore 例外入仓） |
| `audio/subtitles.srt` | 修正版字幕（80 条，单行 ≤16 字） |
| `scenes/` | 32 镜程序化场景（Canvas，navy 主题，离线无瓦片无外部素材） |
| `scripts/render_phase_b.py` | 双轨渲染器（60fps、CRF18、loudnorm -14 LUFS/TP-1.0） |
| `scripts/make_timeline.py` | SRT → timeline.json 重新生成 |
| `qa/qa_check.py` | 成片预检（时长/画幅/fps/响度） |
| `qa/08-阿码-第一季bug清单.md` | 第一季 38 条 bug + 本期 27 条必查清单 |
| `docs/04-阿镜-map_v5分镜方案-v3锁定版.md` | 32 镜分镜（时间轴锁定版） |

## 手动运行（不想用一键时）

```bash
pip install -r requirements.txt
playwright install chromium   # 本机已有 Chrome/Edge 可跳过
python scripts/render_phase_b.py --probe --aspect 9x16        # 探针图先行
python scripts/render_phase_b.py --approved --aspect both     # 双轨全量
python qa/qa_check.py                                          # 预检
# 仓库根目录跑 Domino-Gate STRICT（16:9）：
python domino_gate.py --episode s02_ep01_kola_borehole --mode STRICT --profile landscape_180s \
  --video anomaly-coordinates/data/episodes/s02_ep01_kola_borehole/render_v2/output/S02_EP01_科拉超深钻孔_16x9.mp4
```

单镜重渲：`python scripts/render_phase_b.py --approved --only 5-8 --force`
（raw 有缓存，改了场景代码记得 `--force`）

## 常见报错

| 现象 | 处理 |
|---|---|
| 没找到 Python | 装 Python 3.10+，Windows 勾选 Add to PATH 后重开 bat |
| `No module named playwright` | 重跑 bat，或手动 `pip install -r requirements.txt` |
| `无可用 Chromium` | 装 Chrome/Edge，或 `playwright install chromium`（需联网） |
| 字幕烧录失败 / 字体方框 | 确认系统有微软雅黑；FFmpeg 需带 libass（imageio-ffmpeg 自带版一般可用，不行就装官方 FFmpeg 并确保在 PATH） |
| 渲染很慢 | 正常：178s×60fps≈10,700 帧/轨。探针先行验证；可先 `--aspect 9x16` 只出主发版 |
| 改了场景画面没变 | raw 缓存命中，加 `--force` |
| `[BLOCKED] ... --approved` | 音轨已定版，加 `--approved`（防误渲未定版） |
| Domino-Gate 红灯 | 不许 override，把报告发回调度；黄灯 override 必须带 `--override-reason` 并留痕 |

## 已知缺口（不假装完成）

1. **场景为程序化首版，未经视觉评审**：32 镜 Canvas 程序化绘制，未用真实地图瓦片
   （规避瓦片源与版权台账缺口）。镜 2-1/3-1 科拉半岛为示意多边形，画面已标注「示意」。
   探针图出来后阿眸审一轮，不达标的镜逐镜改 `scenes/shots.js` / `scene_kit.js`。
2. **BGM/音效未混**：只有定版干声。混 BGM 需另出脚本，混后响度复测并过阿聆。
3. **Domino-Gate 竖屏 180s profile 缺失**：只有 `landscape_180s` / `vertical_music_48s`，
   竖屏靠 qa_check + 阿眸抽帧审，待阿码补 profile。
4. **云端未实渲验证**：云端无 Playwright/Chromium，仅做语法与逻辑 stub 测试。
   首次本地运行探针图异常，把报错/截图发回调度。

## 素材版权台账（老图登记 2026-12-25）
- 地图底图：Esri World_Imagery 卫星瓦片（server.arcgisonline.com），与第一季 EP06/EP07 同源同用法；MapLibre GL JS 4.7.1（unpkg CDN，BSD-3）。
- 用途：S02E01 镜 2-1/3-1/7-1 地图飞入/推近/拉远；底图无行政标注，地名标注为自绘 Canvas。
