"""《经纬卷宗》本地一键分发与流量复盘面板 (Streamlit).

启动命令:
    streamlit run publisher/app.py

默认开启 Safe Mode（仅预检/日志落盘，绝不误发）。
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import List

import pandas as pd
import streamlit as st

from copy_cover_templates import COVER_PALETTES, CoverSpec, build_three_line_copy
from metrics_store import DEFAULT_DB_PATH, PLATFORMS, MetricsStore
from sau_wrapper import (
    PLATFORM_MAP,
    check_environment,
    dispatch_publish,
    load_publish_log,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = REPO_ROOT / "anomaly-coordinates" / "output"

st.set_page_config(
    page_title="经纬卷宗 · 本地分发与流量复盘面板",
    page_icon="🗺️",
    layout="wide",
)

store = MetricsStore(DEFAULT_DB_PATH)
env_info = check_environment()

st.title("🗺️ 《经纬卷宗》本地一键分发与流量复盘面板")

with st.sidebar:
    st.header("🛡️ 安全闸门 & 运行状态")
    safe_mode = st.toggle(
        "Safe Mode（仅预检，禁止真发）",
        value=True,
        help="默认开启。开启时点击发布按钮仅校验文件、Cookie、文案规范并写入本地日志，不会触发浏览器真实上传。",
    )
    if safe_mode:
        st.success("当前处于 Safe Mode：绝不误发")
    else:
        st.warning("已关闭 Safe Mode：点击分发将调用 social-auto-upload 真实上传！")

    st.divider()
    st.caption(f"social-auto-upload: {'✅ 已就绪' if env_info['sau_installed'] else '❌ 未克隆'}")
    for plat, ok in env_info["cookies_status"].items():
        st.caption(f"{plat} Cookie: {'✅ 已配置' if ok else '⚠️ 未登录'}")

    st.subheader("🔑 扫码登录保存 Cookie")
    login_plat = st.selectbox("选择要登录的平台", options=list(PLATFORM_MAP.keys()), key="sidebar_login_plat")
    c_l1, c_l2 = st.columns(2)
    if c_l1.button("🌐 打开登录窗", use_container_width=True):
        import os, subprocess, sys
        login_script = Path(__file__).resolve().parent / "login_cookie.py"
        creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        subprocess.Popen(
            [sys.executable, str(login_script), "--platform", login_plat],
            creationflags=creation_flags,
        )
        st.info(f"已打开 {login_plat} Chrome 窗口！扫码进入后台后会自动保存并关闭；若未自动关闭，点右侧「保存 Cookie」。")
    if c_l2.button("💾 保存 Cookie", use_container_width=True):
        sig = Path(__file__).resolve().parent / "cookies" / ".save_now"
        sig.parent.mkdir(parents=True, exist_ok=True)
        sig.write_text("save", encoding="utf-8")
        st.success("已发送保存指令，请 2 秒后刷新查看状态。")

    st.caption(f"SQLite 库: `{DEFAULT_DB_PATH.name}`")


def list_local_mp4s() -> List[str]:
    if not OUTPUT_DIR.exists():
        return []
    files = sorted(OUTPUT_DIR.glob("*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
    return [str(p) for p in files[:60]]


tab_pub, tab_metrics = st.tabs(["🚀 发布工作台（抖音 / B站 / 视频号 / 小红书）", "📊 流量复盘（SQLite / 导入 / 快录）"])

# =====================================================================
# TAB 1: Publishing Workbench
# =====================================================================
with tab_pub:
    col_left, col_right = st.columns([1.25, 1.0])

    with col_left:
        st.subheader("1. 剧集与成片选择（双轨画幅）")
        local_mp4s = list_local_mp4s()
        selected_mp4 = st.selectbox(
            "从 anomaly-coordinates/output/ 选择成片",
            options=["(手动输入路径)"] + local_mp4s,
        )
        video_path = (
            st.text_input("或手动填写本地 MP4 绝对路径", value="")
            if selected_mp4 == "(手动输入路径)"
            else selected_mp4
        )

        c1, c2, c3 = st.columns(3)
        episode_id = c1.text_input("期数 ID", value="s02_ep08_itapu_dam")
        season_no = int(c2.number_input("季数", min_value=1, max_value=10, value=2))
        ep_no = int(c3.number_input("期号", min_value=1, max_value=99, value=8))

        platforms = st.multiselect(
            "目标分发平台",
            options=list(PLATFORM_MAP.keys()),
            default=["抖音", "B站", "视频号", "小红书"],
        )
        for p in platforms:
            st.caption(f"- **{p}** 建议画幅：{PLATFORM_MAP[p]['recommended_aspect']}")

        st.subheader("2. 统一三行文案生成器")
        domino_no = st.text_input("时空多米诺编号", value=f"{ep_no:02d}")
        hook_q = st.text_input("反常识提问", value="一座大坝横跨两国，一边用50Hz一边用60Hz怎么并网？")
        coord_text = st.text_input("经纬度坐标", value="25.41°S 54.59°W")
        closing_line = st.text_input("一句话收口", value="看伊泰普大坝如何用800公里高压直流抹平频率鸿沟")
        vertical_tag = st.text_input("垂类标签（不含#）", value="超级工程")

        generated_copy = build_three_line_copy(
            domino_no=domino_no,
            hook_question=hook_q,
            coord_text=coord_text,
            season_no=season_no,
            ep_no=ep_no,
            closing_sentence=closing_line,
            vertical_tag=vertical_tag,
        )
        final_copy = st.text_area("最终发布文案（可直接微调）", value=generated_copy, height=110)

        cover_path = st.text_input("封面图路径（3:4 竖版 PNG/JPG，可选）", value="")
        schedule_time = st.text_input("定时发布时间（YYYY-MM-DD HH:MM，留空立即）", value="")

        btn_label = "🔍 执行 Safe Mode 预检（不真发）" if safe_mode else "🚀 执行真实分发"
        if st.button(btn_label, type="primary", use_container_width=True):
            if not platforms:
                st.error("请至少选择一个目标平台。")
            else:
                tags = ["经纬卷宗", "时空多米诺", "真实事件", vertical_tag.lstrip("#"), "冷知识"]
                title_line = final_copy.splitlines()[0] if final_copy.strip() else ""
                for plat in platforms:
                    res = dispatch_publish(
                        platform=plat,
                        episode_id=episode_id,
                        video_path=video_path,
                        title=title_line,
                        description=final_copy,
                        tags=tags,
                        cover_path=cover_path or None,
                        schedule_time=schedule_time or None,
                        safe_mode=safe_mode,
                    )
                    if res["status"] in ("SAFE_MODE_DRY_RUN_OK", "PUBLISHED"):
                        st.success(f"[{plat}] {res['status']} · {res.get('message', '')}")
                    else:
                        st.error(f"[{plat}] {res['status']} · {res.get('message', '')}")
                    if res.get("preflight", {}).get("warnings"):
                        for w in res["preflight"]["warnings"]:
                            st.warning(f"[{plat}] {w}")
                    if res.get("preflight", {}).get("errors"):
                        for e in res["preflight"]["errors"]:
                            st.error(f"[{plat}] {e}")

    with col_right:
        st.subheader("3. 统一 3:4 竖版封面骨架预览")
        theme = st.selectbox("题材色调", options=list(COVER_PALETTES.keys()), index=0)
        red_stat = st.text_input("红底数据副标", value="20台机组 · 50/60Hz 跨国并网")
        spec = CoverSpec(
            domino_no=domino_no,
            hook_title=hook_q[:18],
            red_badge_stat=red_stat,
            theme=theme,
        ).to_dict()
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

        st.subheader("4. 最近分发 / 预检日志")
        logs = load_publish_log(limit=10)
        if logs:
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "时间": x.get("timestamp", ""),
                            "期数": x.get("episode_id", ""),
                            "平台": x.get("platform", ""),
                            "模式": "Safe" if x.get("safe_mode", True) else "Live",
                            "状态": x.get("status", ""),
                        }
                        for x in logs
                    ]
                ),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("暂无发布/预检日志。")

# =====================================================================
# TAB 2: Traffic & ROI Review
# =====================================================================
with tab_metrics:
    st.subheader("1. 手动快录 & CSV/XLSX 批量导入")
    col_form, col_imp = st.columns([1.3, 1.0])

    with col_form:
        with st.form("quick_entry_form", clear_on_submit=True):
            fc1, fc2, fc3 = st.columns(3)
            m_ep = fc1.text_input("期数 ID", value="s02_ep08_itapu_dam")
            m_plat = fc2.selectbox("平台", options=PLATFORMS)
            m_track = fc3.selectbox("画幅版本", options=["16:9横屏", "9:16竖屏安全区", "90-120s精简版"])

            fc4, fc5 = st.columns([2, 1])
            m_title = fc4.text_input("视频标题", value="")
            m_date = fc5.date_input("发布日期", value=dt.date.today())

            fc6, fc7, fc8, fc9 = st.columns(4)
            m_views = fc6.number_input("播放量", min_value=0, value=0, step=100)
            m_likes = fc7.number_input("点赞", min_value=0, value=0, step=10)
            m_comments = fc8.number_input("评论", min_value=0, value=0, step=1)
            m_shares = fc9.number_input("分享", min_value=0, value=0, step=1)

            fc10, fc11, fc12, fc13 = st.columns(4)
            m_saves = fc10.number_input("收藏", min_value=0, value=0, step=1)
            m_comp = fc11.number_input("完播率 (%)", min_value=0.0, max_value=100.0, value=0.0, step=0.5)
            m_watch = fc12.number_input("人均观看(秒)", min_value=0.0, value=0.0, step=1.0)
            m_follow = fc13.number_input("涨粉数", min_value=0, value=0, step=1)

            m_notes = st.text_input("复盘备注（如：前3秒留存/封面点击率）", value="")
            submitted = st.form_submit_button("💾 写入 SQLite (metrics.db)", type="primary")
            if submitted:
                if not m_ep.strip():
                    st.error("请填写期数 ID")
                else:
                    row_id = store.add_record(
                        {
                            "episode_id": m_ep,
                            "platform": m_plat,
                            "title": m_title,
                            "publish_date": m_date.isoformat(),
                            "aspect_track": m_track,
                            "views": m_views,
                            "likes": m_likes,
                            "comments": m_comments,
                            "shares": m_shares,
                            "saves": m_saves,
                            "completion_rate": m_comp,
                            "avg_watch_sec": m_watch,
                            "new_followers": m_follow,
                            "notes": m_notes,
                        }
                    )
                    st.success(f"已写入记录 #{row_id}")

    with col_imp:
        st.markdown("**批量导入创作者后台导出的 CSV / XLSX**")
        uploaded = st.file_uploader("上传 .csv 或 .xlsx", type=["csv", "xlsx"])
        if uploaded is not None:
            try:
                if uploaded.name.lower().endswith(".csv"):
                    imp_df = pd.read_csv(uploaded)
                else:
                    imp_df = pd.read_excel(uploaded)
                st.dataframe(imp_df.head(5), use_container_width=True)
                if st.button("📥 导入以上数据到 metrics.db"):
                    cnt = store.import_dataframe(imp_df)
                    st.success(f"成功导入 {cnt} 条记录！")
            except Exception as ex:
                st.error(f"解析失败: {ex}")
        st.caption("支持常见中英文字段名自动映射：期数/episode_id、平台/platform、播放量/views、点赞/likes、评论/comments、分享/shares、收藏/saves、完播率/completion_rate。")

    st.divider()
    st.subheader("2. 历史表现总览与复盘")
    f1, f2 = st.columns(2)
    plat_filter = f1.selectbox("筛选平台", options=["全部"] + PLATFORMS)
    ep_filter = f2.selectbox("筛选期数", options=["全部"] + store.list_episodes())

    df = store.load_all(platform=plat_filter, episode_id=ep_filter)
    if df.empty:
        st.info("`metrics.db` 目前暂无记录，可在上方手动快录或导入 CSV/XLSX。")
    else:
        k1, k2, k3, k4, k5 = st.columns(5)
        k1.metric("总播放量", f"{int(df['views'].sum()):,}")
        k2.metric("总点赞", f"{int(df['likes'].sum()):,}")
        k3.metric("总评论+分享", f"{int(df['comments'].sum() + df['shares'].sum()):,}")
        k4.metric("平均完播率", f"{df['completion_rate'].mean():.1f}%")
        k5.metric("总涨粉", f"{int(df['new_followers'].sum()):,}")

        st.dataframe(df, use_container_width=True, hide_index=True)
        chart_df = df.groupby("episode_id", as_index=False)[["views", "likes", "shares"]].sum()
        if not chart_df.empty:
            st.bar_chart(chart_df.set_index("episode_id")[["views"]])
