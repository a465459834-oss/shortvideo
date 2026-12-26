# 10_hyperframes（统一主时钟确定性导出）

- 上游来源：`https://raw.githubusercontent.com/heygen-com/hyperframes/main/SKILL.md`
- 定位：渲染管线手艺。管线不规定配色/画幅，规矩认全局规范。

> **规矩引用**：画幅/明暗/面板/音频等全局规矩只认 `anomaly-coordinates/PROJECT_RULES.md`「现行全局规范」一节，本 skill 只留手艺，不再复述规矩；冲突以全局规范为准。

## 手艺
- 所有 Three.js/Canvas/SVG 动画由全局 `window.seekTo(ms)` 主时钟驱动，禁止 `requestAnimationFrame` 自由漂移；逐帧截图后 FFmpeg 单次编码，60fps 确定性导出。
- 时间基准是已确认的旁白音轨（音频先行见全局规范），画面 cue 锁音轨时间戳。
- 输出一律新文件名，不覆盖原版（见全局规范第 8 条）；探针帧与全量帧缓存隔离，探针不污染全量。
- `?clean=1` 隐藏全部调试控件；导出后跑 Domino-Gate STRICT，附实测数据才算通过。
