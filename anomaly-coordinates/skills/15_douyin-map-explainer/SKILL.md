---
name: douyin-map-explainer
description: Produce map and geopolitics/history explainer video blueprints for landscape 1920x1080: 6-layer map stack, chapter bar, glass HUD panels over a persistent satellite map, camera grammar, shot density. Use whenever planning, scripting, storyboarding, or reviewing a map explainer episode （分镜， 图层叠加， 章节导航条， 地图运镜， 数据浮窗）.
---
# Douyin Map Explainer（横屏地图讲解蓝图）

> **规矩引用**：画幅/明暗/面板/音频等全局规矩只认 `anomaly-coordinates/PROJECT_RULES.md`「现行全局规范」一节，本 skill 只留手艺，不再复述规矩；冲突以全局规范为准。与 13 号冲突处（章节条位置等）以本文件为准。

## When to Use

- Storyboard （分镜）, layer stack （图层叠加）, voiceover script, or shot list for a geography/geopolitics/history/resource explainer episode.
- Converting an article/event/topic into a high-retention map documentary format.

## Canvas Layout (craft)

- 章节导航条在画面内顶部（横屏全宽），当前章高亮、其余弱化；水印固定位置不跨镜跳动。
- 数据面板贴边成组（默认左贴双小面板），地图区占其余画面并全程承担动态任务；字幕底部居中单行，≤16 字。
- 面板透明度分档、暗膜、占宽上限等参数见全局规范，不在此复述。

## 6-Layer Visual Stack (Bottom to Top)

1. **L0 明亮卫星底图**：真实卫星地形提亮打底 + 约 35% 暗膜（参数见全局规范）；非焦点区域弱化，焦点区一眼可辨。
2. **L1 Region Highlight and Border Glow**：活跃区域半透明高亮填充 + 金色描边（`#F5C542`）+ 柔光；区域型选题必备，「在哪」靠看图不靠读字。
3. **L2 Vector Paths, Cutaways, Tactical Markings**：航线/贸易线/行军线动画生长，颜色语义全片唯一（绿=支援/资金、黄白=移动/中性、红=攻击/封锁）；剖面/标尺箭头只在本层内走，不穿数字区。
4. **L3 Focal Pins, Icons, Pulse Rings**：白底黑字 pill 标签贴地名旁，井口/站点标记落下 + 脉冲环；里程碑 pill 只带事件名，不带重复数字。
5. **L4 HUD Data Cards（玻璃面板）**：计数器、曲线、对比条放玻璃面板浮于地图；面板固定只动数字/曲线；同屏 ≤2 pill + 1 HUD，超了分段出场或并入同一面板。
6. **L5 Typography, Subtitles, Chrome**：章节条、水印、沿地形排的地名大字、底部字幕；大标题不全程静止占屏，不与字幕语义重复。

## Camera and Motion Grammar

- 每镜一个主运镜（不叠 zoom+orbit+pan+shake）；分镜按锁定格式写：`[景别/俯仰角]. 起点：[构图], [单一运镜+速度], 终点：[清晰停格画面]. 锁定：[文字/边界/地标锚点].`
- **三段 zoom**：大陆/国家 → 区域/盆地 → 城镇/站点，瓦片预载，不跳切到街景、不横扫空海面。
- **地图区动态任务编排**：飞入定位 → 标记落下 → 坐标 pill 弹出 → 扫描/异常点依次高亮 → 里程碑变色扩散 → 拉远连线对比；与左侧数据联动（数字到关键值时地图同步动作）。
- **Hold-and-Build**：重数据面板动画时地图相机近乎静止但标注仍在动，保证可读且不空。
- Ending profiles: `Edit point`（硬切边界）/ `Hero hold`（停格读数）/ `Reveal or punch`（峰值落末帧）。

## Script Rhythm and Shot Density

七段式结构（时长标准见全局规范）：钩子（首帧甩终值/落锤句，再倒回过程）→ 背景 → 推进 → 异常/转折 → 对比 → 落锤 → 结尾留白/A-B 选择。0–5s 钩子必须是异常+定位，不许流程感开场（如计数器从 0 慢慢涨）。

**Shot Density Check**：`S = 时长（秒） / (动作节拍数 + 复杂度负载)`；`S >= 3.0` 安全，`2.0 <= S < 3.0` 紧，`S < 2.0` 必须拆镜。每约 2.5s 一次视觉刷新。

## Audio Pairing (craft)

- 每镜标注 `Sound: [环境底噪]. SFX: [与画面终点同步的触发音]. Music: [留白或节拍锚点].`
- 主声、读音纠偏、响度与评审流程见全局规范（音频先行）；画面 cue 锁音轨时间戳（±0.05s），不提前剧透数值。
- SFX: zoom whoosh、标记落下 ping、里程碑低频 hit、数据条 tick。

## Anti-Slop and Compliance

- 分镜视觉描述禁用空形容词（电影感/史诗/8K/高级感/震撼/cinematic/epic），写物理光向、对比、构图边界、材质。
- 标题/字幕/口播敏感词预筛，换中性地理/可观测表述；不用谐音拆字绕审。
- 结尾明亮收束（地图拉远 + 选择卡/品牌字），禁止纯黑结尾。

## Required Output Format

1. **Metadata and Chapter Bar**：标题钩子、文案+3–5 标签、目标时长、章节条标签。
2. **Shot-by-Shot Storyboard Table**：Timecode / Chapter / Voiceover / Camera Move（起→运镜→终+Ending Profile）/ Shot Density `S` / Active Layers L0–L5 / HUD-Text Overlay / Audio。
3. **Asset Checklist**：底图范围、区域多边形/高亮、航线弧、剖面、数据组件。
4. **Publish and Compliance Check**：安全区、封面字（<10 字）、敏感词、系列钩子。

## Gotchas

- 同屏 >2 pill 或 >1 HUD 先弱化旧层再上新层。
- 字幕不与大数字抢屏；大数字放口播停顿或画面上中部。
- 信息只出现一次、数字箭头分离（全局规范），分镜表逐镜自查。
- 每个视觉论断先考据或标注待核，再定稿口播。

## Production Engineering (craft)

- **防抖运镜**：慢速 zoom/pan 不逐帧 `map.jumpTo()` 光栅瓦片；用连续 Web Mercator 金字塔 + `cv2.warpAffine`（INTER_CUBIC）同相机参数变形，叠加层用与阶段无关的投影函数。
- **逐层出场**：干净底图锚点 → 地理骨架 → 冲突/动作 + 低频 SFX → 结论卡；不许 >5s 静止屏，不许空面板先出场。
- **几何门**：地图标注过 LayoutSolver 防遮挡校验（`verify_geometry() == []`）再出帧；pill 框体锁整数屏幕坐标防字体微颤。
- **渲染与质检**：探针先行（每镜抽帧）→ 全量 → Domino-Gate STRICT 附实测数据；新版新文件名不覆盖原版。
