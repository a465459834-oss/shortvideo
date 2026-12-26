# 12_self-improving（本地 V8 暗黑换肤配方）

- 上游来源：`https://raw.githubusercontent.com/pskoett/pskoett-ai-skills/main/self-improving/SKILL.md`
- 定位：进化：每期出片审片后自动将踩坑经验沉淀追加至 PROJECT_RULES.md。

## V8 执行约束（Reskin Lock）
- 背景主色：`#08090D`（黑曜石）
- 金属/高亮：`#D4AF37`（拉丝琥珀金）
- 警示/朱砂：`#C81E1E`（徕卡朱砂红）
- 时间轴锁：必须接入 `window.seekTo(ms)` 支持 60fps 确定性渲染与 `?clean=1` 隐控。
