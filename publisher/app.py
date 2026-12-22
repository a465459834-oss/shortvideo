"""《经纬卷宗 · 时空多米诺》Domino-Gate 2.2 评审与复盘面板 (Streamlit).

职责边界（严格遵守 2.2 规范）：
  - 仅负责：红黄灯评审展示、黄灯 Override 强发备注、3 标签排雷、3:4 封面/三行文案预览、
    48h/7d CSV 手动导入与 EP06 实测基线对比。
  - 严禁调用：sau_wrapper.py / login_cookie.py / fetch_metrics_playwright.py（零封号风险）。

启动命令：
    streamlit run publisher/app.py
"""

from __future__ import annotations

import datetime as dt
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
import streamlit as st
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from copy_cover_templates import COVER_PALETTES, CoverSpec, build_three_line_copy
from metrics_store import DEFAULT_DB_PATH, PLATFORMS, MetricsStore

CONFIG_PATH = REPO_ROOT / "qa_config.yaml"
EPS_DIR = REPO_ROOT / "anomaly-coordinates" / "data" / "episodes"

st.set_page_config(
    page_title="经纬卷宗 · Domino-Gate 2.2 评审与复盘台",
    page_icon="🚦",
    layout="wide",
)


def load_baseline_ep06() -> Dict[str, float]:
    defaults = {"bounce_2s": 0.5924, "completion_5s": 0.2062, "completion_all": 0.0520, "avg_watch_s": 25.0}
    if CONFIG_PATH.is_file():
        cfg = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")) or {}
        b = cfg.get("baseline_ep06") or {}
        for k in defaults:
            if k in b:
                defaults[k] = float(b[k])
    return defaults


store = MetricsStore(DEFAULT_DB_PATH)
ep06_base = load_baseline_ep06()

st.title("🚦 《经纬卷宗》Domino-Gate 2.2 评审与复盘台")
st.caption("保险丝 + 体检报告 · 零自动上传 / 零爬虫 / 零封号风险 · 数据源：qa_config.yaml & publisher/metrics.db")

with st.sidebar:
    st.header("📌 Domino-Gate 2.2 状态")
    st.success("安全边界：仅做评审展示、Override 备注与 CSV 复盘")
    st.caption(f"配置文件：`{CONFIG_PATH.name}`")
    st.caption(f"唯一数据库：`publisher/{DEFAULT_DB_PATH.name}`")
    st.divider()
    st.subheader("🎯 S01 EP06 实测起步基线")
    st.metric("2s 跳出率（越低越好）", f"{ep06_base['bounce_2s']*100:.2f}%")
    st.metric("5s 完播率", f"{ep06_base['completion_5s']*100:.2f}%")
    st.metric("总完播率", f"{ep06_base['completion_all']*100:.2f}%")
    st.metric("平均播放时长", f"{ep06_base['avg_watch_s']:.1f} s")

tab_gate, tab_meta, tab_metrics = st.tabs([
    "🚦 评审门禁 & Override 强发",
    "🖼️ 封面与三行文案预览",
    "📊 48h/7d CSV 复盘与基线校准",
])

# =====================================================================
# TAB 1: Domino-Gate 2.2 Red/Yellow Review & Override
# =====================================================================
with tab_gate:
    st.subheader("1. 评审记录总览（`gate_reviews`）")
    reviews_df = store.load_gate_reviews()
    if reviews_df.empty:
        st.info("暂无评审记录。请在终端运行 `python domino_gate.py --episode <id> --mode FAST|STRICT` 后刷新。")
    else:
        view_cols = ["id", "episode_id", "gate_mode", "overall_status", "overridden_rules", "override_reason", "reviewed_at"]
        st.dataframe(reviews_df[view_cols], use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("2. 单集详情 · 红黄灯与 3 类排雷标签")
        sel_id = st.selectbox(
            "选择评审记录 #ID 查看详情或执行黄灯 Override",
            options=reviews_df["id"].tolist(),
            format_func=lambda rid: (
                f"#{rid} | {reviews_df.loc[reviews_df['id']==rid, 'episode_id'].iloc[0]} "
                f"[{reviews_df.loc[reviews_df['id']==rid, 'gate_mode'].iloc[0]}] -> "
                f"{reviews_df.loc[reviews_df['id']==rid, 'overall_status'].iloc[0]}"
            ),
        )
        row = reviews_df.loc[reviews_df["id"] == sel_id].iloc[0]
        reds: List[Dict[str, Any]] = json.loads(row["red_failures"] or "[]")
        yellows: List[Dict[str, Any]] = json.loads(row["yellow_warnings"] or "[]")
        diags: List[Dict[str, Any]] = json.loads(row["diagnostic_tags"] or "[]")

        c_red, c_yel = st.columns(2)
        with c_red:
            st.markdown(f"### 🔴 红灯硬拦截 ({len(reds)})")
            if not reds:
                st.success("0 项红灯，客观底线全部通过。")
            else:
                for item in reds:
                    st.error(f"**{item.get('rule_id')}** (Stage {item.get('stage')}): {item.get('message')}")

        with c_yel:
            st.markdown(f"### 🟡 黄灯软告警 ({len(yellows)})")
            if not yellows:
                st.success("0 项黄灯告警。")
            else:
                for item in yellows:
                    extra = f" | 区间 {item['window']} (score={item.get('score')})" if item.get("window") else ""
                    st.warning(f"**{item.get('rule_id')}** (Stage {item.get('stage')}): {item.get('message')}{extra}")

        st.markdown("### 🏷️ 3 类固定排雷标签（听不懂 / 走神 / 像 AI）")
        if not diags:
            st.info("无排雷诊断标签。")
        else:
            st.dataframe(pd.DataFrame(diags), use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("3. 黄灯强发协议（Override）")
        if reds:
            st.error("🚫 当前存在红灯硬拦截项，系统已强制锁定 `BLOCKED`，不允许提交 Override！")
        elif not yellows:
            st.success("✅ 当前无黄灯项，无需 Override。")
        else:
            yellow_ids = sorted({w.get("rule_id", "") for w in yellows if w.get("rule_id")})
            chosen_rules = st.multiselect("选择要跳过的黄灯规则", options=yellow_ids, default=yellow_ids)
            reason = st.text_input(
                "必填：一句话强发理由（override_reason）",
                value=str(row["override_reason"] or ""),
                placeholder="例如：该段为地图快速定位缓冲，人工回看肉眼可接受",
            )
            if st.button("⚡ 提交黄灯强发 (PASS_WITH_OVERRIDE)", type="primary"):
                try:
                    res = store.apply_override(int(sel_id), chosen_rules, reason)
                    # Sync override back to visual_qa_report.json if present
                    rep_file = EPS_DIR / res["episode_id"] / "visual_qa_report.json"
                    if rep_file.is_file():
                        rep_doc = json.loads(rep_file.read_text(encoding="utf-8"))
                        rep_doc["overall_status"] = "PASS_WITH_OVERRIDE"
                        rep_doc["overridden_rules"] = res["overridden_rules"]
                        rep_doc["override_reason"] = res["override_reason"]
                        rep_file.write_text(json.dumps(rep_doc, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                    st.success(f"已写入 `PASS_WITH_OVERRIDE`（跳过规则：{res['overridden_rules']}）！刷新页面可见最新状态。")
                except Exception as ex:
                    st.error(f"Override 被拒绝：{ex}")

# =====================================================================
# TAB 2: Title / 3:4 Cover / 3-Line Copy Preview (Metadata Only)
# =====================================================================
with tab_meta:
    col_l, col_r = st.columns([1.2, 1.0])
    with col_l:
        st.subheader("统一三行文案生成与预览")
        c1, c2, c3 = st.columns(3)
        season_no = int(c1.number_input("季数", min_value=1, max_value=10, value=2))
        ep_no = int(c2.number_input("期号", min_value=1, max_value=99, value=8))
        domino_no = c3.text_input("时空多米诺编号", value=f"{ep_no:02d}")

        hook_q = st.text_input("反常识提问", value="一座大坝横跨两国，一边用50Hz一边用60Hz怎么并网？")
        coord_text = st.text_input("经纬度坐标", value="25.41°S 54.59°W")
        closing_line = st.text_input("一句话收口", value="看伊泰普大坝如何用800公里高压直流抹平频率鸿沟")
        vertical_tag = st.text_input("垂类标签（不含#）", value="超级工程")

        copy_txt = build_three_line_copy(
            domino_no=domino_no,
            hook_question=hook_q,
            coord_text=coord_text,
            season_no=season_no,
            ep_no=ep_no,
            closing_sentence=closing_line,
            vertical_tag=vertical_tag,
        )
        st.text_area("标准三行文案（复制后手动发布）", value=copy_txt, height=110)

    with col_r:
        st.subheader("3:4 竖版封面骨架预览")
        theme = st.selectbox("题材色调", options=list(COVER_PALETTES.keys()), index=0)
        red_stat = st.text_input("红底数据副标", value="20台机组 · 50/60Hz 跨国并网")
        spec = CoverSpec(domino_no=domino_no, hook_title=hook_q[:18], red_badge_stat=red_stat, theme=theme).to_dict()
        pal = spec["palette"]
        st.markdown(
            f"""
            <div style="width:270px;height:360px;background:{pal['bg_hex']};border:2px solid {pal['accent_hex']};
                        border-radius:10px;padding:18px;display:flex;flex-direction:column;justify-content:space-between;
                        font-family:'Microsoft YaHei',sans-serif;">
                <div style="color:{pal['accent_hex']};font-size:13px;font-weight:700;letter-spacing:1px;">
                    {spec['top_eyebrow']}
                </div>
                <div style="color:{pal['text_hex']};font-size:24px;font-weight:900;line-height:1.28;">
                    {spec['main_hook_white']}
                </div>
                <div style="background:{pal['badge_red']};color:#FFFFFF;font-size:14px;font-weight:800;
                            padding:8px 10px;border-radius:6px;text-align:center;">
                    {spec['red_badge_subtitle']}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

# =====================================================================
# TAB 3: 48h / 7d CSV Review & EP06 Baseline Calibration
# =====================================================================
with tab_metrics:
    st.subheader("1. 手动快录 & 48h / 7d CSV 批量导入")
    col_form, col_imp = st.columns([1.3, 1.0])

    with col_form:
        with st.form("quick_entry_form", clear_on_submit=True):
            fc1, fc2, fc3 = st.columns(3)
            m_ep = fc1.text_input("期数 ID", value="s02_ep08_itapu_dam")
            m_plat = fc2.selectbox("平台", options=PLATFORMS)
            m_win = fc3.selectbox("复盘窗口", options=["48h", "7d"])

            fc4, fc5, fc6, fc7 = st.columns(4)
            m_views = fc4.number_input("播放量", min_value=0, value=0, step=100)
            m_b2 = fc5.number_input("2s 跳出率 (%)", min_value=0.0, max_value=100.0, value=59.24, step=0.5)
            m_c5 = fc6.number_input("5s 完播率 (%)", min_value=0.0, max_value=100.0, value=20.62, step=0.5)
            m_call = fc7.number_input("总完播率 (%)", min_value=0.0, max_value=100.0, value=5.20, step=0.2)

            fc8, fc9, fc10, fc11 = st.columns(4)
            m_watch = fc8.number_input("平均播放 (秒)", min_value=0.0, value=25.0, step=1.0)
            m_likes = fc9.number_input("点赞", min_value=0, value=0, step=10)
            m_comments = fc10.number_input("评论", min_value=0, value=0, step=1)
            m_shares = fc11.number_input("分享", min_value=0, value=0, step=1)

            m_notes = st.text_input("复盘笔记", value="")
            if st.form_submit_button("💾 写入 publisher/metrics.db", type="primary"):
                if not m_ep.strip():
                    st.error("请填写期数 ID")
                else:
                    rid = store.add_record({
                        "episode_id": m_ep,
                        "platform": m_plat,
                        "snapshot_window": m_win,
                        "publish_date": dt.date.today().isoformat(),
                        "views": m_views,
                        "bounce_2s": m_b2 / 100.0,
                        "completion_5s": m_c5 / 100.0,
                        "completion_all": m_call / 100.0,
                        "avg_watch_sec": m_watch,
                        "likes": m_likes,
                        "comments": m_comments,
                        "shares": m_shares,
                        "notes": m_notes,
                    })
                    st.success(f"已写入记录 #{rid}")

    with col_imp:
        st.markdown("**批量导入 48h / 7d 平台导出 CSV / XLSX**")
        uploaded = st.file_uploader("上传 .csv 或 .xlsx", type=["csv", "xlsx"])
        if uploaded is not None:
            try:
                imp_df = pd.read_csv(uploaded) if uploaded.name.lower().endswith(".csv") else pd.read_excel(uploaded)
                st.dataframe(imp_df.head(5), use_container_width=True)
                if st.button("📥 导入以上数据到 metrics.db"):
                    cnt = store.import_dataframe(imp_df)
                    st.success(f"成功导入 {cnt} 条记录！")
            except Exception as ex:
                st.error(f"解析失败: {ex}")
        st.caption("支持列名自动映射：`episode_id`、`bounce_2s` / `2s跳出率`、`completion_5s` / `5s完播率`、`completion_all` / `总完播率`、`avg_watch_s` / `平均播放`、`views`、`likes`、`comments`、`shares`。")

    st.divider()
    st.subheader("2. 真实表现 vs EP06 起步基线")
    df = store.load_all()
    if df.empty:
        st.info("暂无复盘数据，请先手动快录或导入 CSV。")
    else:
        cur_b2 = float(df["bounce_2s"].mean())
        cur_c5 = float(df["completion_5s"].mean())
        cur_ca = float(df["completion_all"].mean())
        cur_ws = float(df["avg_watch_sec"].mean())

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("均值 2s 跳出率", f"{cur_b2*100:.2f}%", f"{(cur_b2 - ep06_base['bounce_2s'])*100:+.2f}% vs EP06", delta_color="inverse")
        k2.metric("均值 5s 完播率", f"{cur_c5*100:.2f}%", f"{(cur_c5 - ep06_base['completion_5s'])*100:+.2f}% vs EP06")
        k3.metric("均值总完播率", f"{cur_ca*100:.2f}%", f"{(cur_ca - ep06_base['completion_all'])*100:+.2f}% vs EP06")
        k4.metric("均值播放时长", f"{cur_ws:.1f}s", f"{cur_ws - ep06_base['avg_watch_s']:+.1f}s vs EP06")

        st.dataframe(df, use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("3. 黄灯校准：强发跳过 (Override) vs 按黄灯修改均值对比")
    cmp_df = store.get_override_vs_revised_comparison()
    if cmp_df.empty:
        st.info("需同时存在 `gate_reviews` 与对应剧集的 `video_metrics` 数据后自动展示对比与淘汰建议。")
    else:
        st.dataframe(cmp_df, use_container_width=True, hide_index=True)
