# 07_tinycharts（本地 V8 暗黑换肤配方）

- 上游来源：`https://raw.githubusercontent.com/april-zhu/tinycharts/main/SKILL.md`
- 定位：T2 2.5D 科普图表结构（严禁马卡龙原色，强制覆写为黑曜石+琥珀金+朱砂红警）。

## V8 执行约束（Reskin Lock）
- 背景主色：`#08090D`（黑曜石）
- 金属/高亮：`#D4AF37`（拉丝琥珀金）
- 警示/朱砂：`#C81E1E`（徕卡朱砂红）
- 时间轴锁：必须接入 `window.seekTo(ms)` 支持 60fps 确定性渲染与 `?clean=1` 隐控。
