"""SQLite metrics & Domino-Gate 2.2 review store (`publisher/metrics.db`).

In-place extension of `publisher/metrics.db` (zero new `review.db`, preserves all existing rows):
  - `video_metrics`: existing table + non-destructive ALTER TABLE columns for
    `bounce_2s`, `completion_5s`, `completion_all`, `snapshot_window`, `metrics_updated_at`.
  - `gate_reviews`: stores FAST/STRICT gate runs, red/yellow items, 3-tag diagnostics,
    and yellow Override audit (`overridden_rules`, `override_reason`).
"""

from __future__ import annotations

import datetime as dt
import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

PUBLISHER_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = PUBLISHER_DIR / "metrics.db"

PLATFORMS = ["抖音", "B站", "视频号", "小红书"]

COLUMN_ALIASES = {
    "episode_id": ["episode_id", "期数", "剧集", "ep", "episode"],
    "platform": ["platform", "平台"],
    "title": ["title", "标题", "视频标题"],
    "publish_date": ["publish_date", "发布日期", "发布时间", "date"],
    "aspect_track": ["aspect_track", "画幅", "版本", "track"],
    "snapshot_window": ["snapshot_window", "复盘窗口", "窗口", "window"],
    "views": ["views", "播放量", "播放", "阅读量"],
    "likes": ["likes", "点赞", "点赞数"],
    "comments": ["comments", "评论", "评论数"],
    "shares": ["shares", "分享", "转发", "分享数"],
    "saves": ["saves", "收藏", "收藏数"],
    "bounce_2s": ["bounce_2s", "2s跳出率", "2秒跳出率", "2s_bounce"],
    "completion_5s": ["completion_5s", "5s完播率", "5秒完播率", "5s_completion"],
    "completion_all": ["completion_all", "总完播率", "完播率", "completion_rate", "完播率(%)", "完播"],
    "avg_watch_sec": ["avg_watch_sec", "avg_watch_s", "平均观看时长", "平均播放", "平均播放时长(秒)", "人均时长"],
    "new_followers": ["new_followers", "涨粉", "净增粉丝", "新增粉丝"],
    "notes": ["notes", "备注", "复盘笔记"],
}

EXTRA_VIDEO_METRIC_COLS = {
    "bounce_2s": "REAL DEFAULT 0.0",
    "completion_5s": "REAL DEFAULT 0.0",
    "completion_all": "REAL DEFAULT 0.0",
    "snapshot_window": "TEXT DEFAULT '48h'",
    "metrics_updated_at": "TEXT DEFAULT ''",
}


def _parse_ratio_or_float(val: Any) -> float:
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return 0.0
    if isinstance(val, str):
        s = val.strip()
        if s.endswith("%"):
            return round(float(s.rstrip("%")) / 100.0, 4)
        val = float(s)
    f = float(val)
    # Normalize percentage inputs like 59.24 -> 0.5924 when > 1.0
    if f > 1.0:
        return round(f / 100.0, 4)
    return round(f, 4)


class MetricsStore:
    def __init__(self, db_path: Path | str = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS video_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    recorded_at TEXT NOT NULL,
                    episode_id TEXT NOT NULL,
                    platform TEXT NOT NULL,
                    title TEXT DEFAULT '',
                    publish_date TEXT DEFAULT '',
                    aspect_track TEXT DEFAULT '16:9横屏',
                    views INTEGER DEFAULT 0,
                    likes INTEGER DEFAULT 0,
                    comments INTEGER DEFAULT 0,
                    shares INTEGER DEFAULT 0,
                    saves INTEGER DEFAULT 0,
                    completion_rate REAL DEFAULT 0.0,
                    avg_watch_sec REAL DEFAULT 0.0,
                    new_followers INTEGER DEFAULT 0,
                    notes TEXT DEFAULT ''
                )
                """
            )
            existing_cols = {
                row[1] for row in conn.execute("PRAGMA table_info(video_metrics)").fetchall()
            }
            for col_name, col_def in EXTRA_VIDEO_METRIC_COLS.items():
                if col_name not in existing_cols:
                    conn.execute(f"ALTER TABLE video_metrics ADD COLUMN {col_name} {col_def}")

            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS gate_reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    episode_id TEXT NOT NULL,
                    gate_mode TEXT NOT NULL,
                    overall_status TEXT NOT NULL,
                    red_failures TEXT DEFAULT '[]',
                    yellow_warnings TEXT DEFAULT '[]',
                    overridden_rules TEXT DEFAULT '[]',
                    override_reason TEXT DEFAULT '',
                    diagnostic_tags TEXT DEFAULT '[]',
                    reviewed_at TEXT NOT NULL
                )
                """
            )
            gr_cols = {
                row[1] for row in conn.execute("PRAGMA table_info(gate_reviews)").fetchall()
            }
            if "diagnostic_tags" not in gr_cols:
                conn.execute("ALTER TABLE gate_reviews ADD COLUMN diagnostic_tags TEXT DEFAULT '[]'")

            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_metrics_ep_plat
                ON video_metrics (episode_id, platform, recorded_at)
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_gate_reviews_ep
                ON gate_reviews (episode_id, reviewed_at)
                """
            )

    # ---------------- Metrics CRUD ----------------

    def add_record(self, rec: Dict[str, Any]) -> int:
        now = dt.datetime.now().isoformat(timespec="seconds")
        comp_all = _parse_ratio_or_float(rec.get("completion_all", rec.get("completion_rate", 0.0)))
        bounce_2s = _parse_ratio_or_float(rec.get("bounce_2s", 0.0))
        comp_5s = _parse_ratio_or_float(rec.get("completion_5s", 0.0))

        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO video_metrics (
                    recorded_at, episode_id, platform, title, publish_date,
                    aspect_track, snapshot_window, views, likes, comments, shares, saves,
                    completion_rate, bounce_2s, completion_5s, completion_all,
                    avg_watch_sec, new_followers, notes, metrics_updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(rec.get("recorded_at") or now),
                    str(rec.get("episode_id", "")).strip(),
                    str(rec.get("platform", "抖音")).strip(),
                    str(rec.get("title", "")).strip(),
                    str(rec.get("publish_date", dt.date.today().isoformat())).strip(),
                    str(rec.get("aspect_track", "16:9横屏")).strip(),
                    str(rec.get("snapshot_window", "48h")).strip(),
                    int(float(rec.get("views") or 0)),
                    int(float(rec.get("likes") or 0)),
                    int(float(rec.get("comments") or 0)),
                    int(float(rec.get("shares") or 0)),
                    int(float(rec.get("saves") or 0)),
                    round(comp_all * 100.0, 2),
                    bounce_2s,
                    comp_5s,
                    comp_all,
                    float(rec.get("avg_watch_sec") or 0.0),
                    int(float(rec.get("new_followers") or 0)),
                    str(rec.get("notes", "")).strip(),
                    now,
                ),
            )
            return int(cur.lastrowid)

    def _normalize_df(self, df: pd.DataFrame) -> List[Dict[str, Any]]:
        col_map: Dict[str, str] = {}
        lower_cols = {str(c).strip().lower(): c for c in df.columns}
        for canonical, aliases in COLUMN_ALIASES.items():
            for a in aliases:
                if a.lower() in lower_cols:
                    col_map[canonical] = lower_cols[a.lower()]
                    break

        rows: List[Dict[str, Any]] = []
        for _, row in df.iterrows():
            rec: Dict[str, Any] = {}
            for canonical, src_col in col_map.items():
                val = row[src_col]
                if pd.isna(val):
                    continue
                rec[canonical] = val
            if rec.get("episode_id"):
                rows.append(rec)
        return rows

    def import_dataframe(self, df: pd.DataFrame) -> int:
        records = self._normalize_df(df)
        for rec in records:
            self.add_record(rec)
        return len(records)

    def import_file(self, file_path: Path | str) -> int:
        p = Path(file_path)
        if p.suffix.lower() == ".csv":
            df = pd.read_csv(p)
        elif p.suffix.lower() in (".xlsx", ".xls"):
            df = pd.read_excel(p)
        else:
            raise ValueError(f"Unsupported file type: {p.suffix}")
        return self.import_dataframe(df)

    def load_all(self, platform: Optional[str] = None, episode_id: Optional[str] = None) -> pd.DataFrame:
        query = "SELECT * FROM video_metrics WHERE 1=1"
        params: List[Any] = []
        if platform and platform != "全部":
            query += " AND platform = ?"
            params.append(platform)
        if episode_id and episode_id != "全部":
            query += " AND episode_id = ?"
            params.append(episode_id)
        query += " ORDER BY recorded_at DESC, id DESC"
        with self._connect() as conn:
            return pd.read_sql_query(query, conn, params=params)

    def list_episodes(self) -> List[str]:
        with self._connect() as conn:
            cur = conn.execute("SELECT DISTINCT episode_id FROM video_metrics ORDER BY episode_id")
            return [r[0] for r in cur.fetchall()]

    # ---------------- Domino-Gate 2.2 Reviews & Override ----------------

    def record_gate_review(self, report: Dict[str, Any]) -> int:
        now = dt.datetime.now().isoformat(timespec="seconds")
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO gate_reviews (
                    episode_id, gate_mode, overall_status,
                    red_failures, yellow_warnings, overridden_rules,
                    override_reason, diagnostic_tags, reviewed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(report.get("episode_id", "")),
                    str(report.get("mode", "FAST")),
                    str(report.get("overall_status", "BLOCKED")),
                    json.dumps(report.get("red_failures") or [], ensure_ascii=False),
                    json.dumps(report.get("yellow_warnings") or [], ensure_ascii=False),
                    json.dumps(report.get("overridden_rules") or [], ensure_ascii=False),
                    str(report.get("override_reason") or "").strip(),
                    json.dumps(report.get("diagnostic_tags") or [], ensure_ascii=False),
                    now,
                ),
            )
            return int(cur.lastrowid)

    def apply_override(
        self,
        review_id: int,
        overridden_rules: List[str],
        override_reason: str,
    ) -> Dict[str, Any]:
        """Apply Yellow Override to an existing gate_reviews row. Hard-blocks if red_failures > 0."""
        reason = (override_reason or "").strip()
        if not reason:
            raise ValueError("Override 必须填写一句话原因备注 (override_reason)")

        with self._connect() as conn:
            row = conn.execute("SELECT * FROM gate_reviews WHERE id = ?", (int(review_id),)).fetchone()
            if not row:
                raise ValueError(f"未找到评审记录 #{review_id}")
            reds = json.loads(row["red_failures"] or "[]")
            if reds:
                raise PermissionError("存在红灯硬拦截项，严禁执行 Override 强发！")
            yellows = json.loads(row["yellow_warnings"] or "[]")
            valid_yellow_ids = {w["rule_id"] for w in yellows if isinstance(w, dict) and "rule_id" in w}
            selected = sorted(set(r for r in overridden_rules if (not valid_yellow_ids or r in valid_yellow_ids)))
            if not selected:
                raise ValueError("请选择至少一条黄灯规则进行 Override")

            now = dt.datetime.now().isoformat(timespec="seconds")
            conn.execute(
                """
                UPDATE gate_reviews
                SET overall_status = 'PASS_WITH_OVERRIDE',
                    overridden_rules = ?,
                    override_reason = ?,
                    reviewed_at = ?
                WHERE id = ?
                """,
                (json.dumps(selected, ensure_ascii=False), reason, now, int(review_id)),
            )
            return {
                "id": int(review_id),
                "episode_id": row["episode_id"],
                "overall_status": "PASS_WITH_OVERRIDE",
                "overridden_rules": selected,
                "override_reason": reason,
            }

    def load_gate_reviews(self, episode_id: Optional[str] = None) -> pd.DataFrame:
        query = "SELECT * FROM gate_reviews WHERE 1=1"
        params: List[Any] = []
        if episode_id and episode_id != "全部":
            query += " AND episode_id = ?"
            params.append(episode_id)
        query += " ORDER BY id DESC"
        with self._connect() as conn:
            return pd.read_sql_query(query, conn, params=params)

    def get_override_vs_revised_comparison(self) -> pd.DataFrame:
        """Compare real post-publish metrics between '强发跳过 (Override)' and '按黄灯修改 (Revised)'."""
        reviews = self.load_gate_reviews()
        metrics = self.load_all()
        if reviews.empty or metrics.empty:
            return pd.DataFrame()

        # Latest review per episode
        latest_rev = reviews.sort_values("id").groupby("episode_id", as_index=False).last()
        # Mean metrics per episode
        ep_met = metrics.groupby("episode_id", as_index=False).agg(
            views=("views", "mean"),
            bounce_2s=("bounce_2s", "mean"),
            completion_5s=("completion_5s", "mean"),
            completion_all=("completion_all", "mean"),
            avg_watch_sec=("avg_watch_sec", "mean"),
        )
        merged = latest_rev.merge(ep_met, on="episode_id", how="inner")
        if merged.empty:
            return pd.DataFrame()

        rows: List[Dict[str, Any]] = []
        for _, r in merged.iterrows():
            ov_rules = json.loads(r["overridden_rules"] or "[]")
            yel_rules = [w.get("rule_id") for w in json.loads(r["yellow_warnings"] or "[]") if isinstance(w, dict)]
            group = "强发跳过 (Override)" if ov_rules else "按黄灯修改 / 无黄灯"
            rule_keys = ov_rules if ov_rules else (yel_rules or ["NONE"])
            for rk in set(rule_keys):
                rows.append({
                    "rule_id": rk,
                    "group": group,
                    "episode_id": r["episode_id"],
                    "views": float(r["views"]),
                    "bounce_2s": float(r["bounce_2s"]),
                    "completion_5s": float(r["completion_5s"]),
                    "completion_all": float(r["completion_all"]),
                    "avg_watch_sec": float(r["avg_watch_sec"]),
                })

        df_cmp = pd.DataFrame(rows)
        summary = df_cmp.groupby(["rule_id", "group"], as_index=False).agg(
            samples=("episode_id", "nunique"),
            avg_views=("views", "mean"),
            avg_bounce_2s=("bounce_2s", "mean"),
            avg_comp_5s=("completion_5s", "mean"),
            avg_comp_all=("completion_all", "mean"),
            avg_watch_s=("avg_watch_sec", "mean"),
        )

        # Flag yellow rules where Override performs >= Revised as "建议删除"
        retire_flags: Dict[str, str] = {}
        for rid, sub in summary.groupby("rule_id"):
            if rid == "NONE":
                retire_flags[rid] = "-"
                continue
            ov_row = sub[sub["group"] == "强发跳过 (Override)"]
            rev_row = sub[sub["group"] != "强发跳过 (Override)"]
            if not ov_row.empty and not rev_row.empty:
                if float(ov_row["avg_comp_all"].iloc[0]) >= float(rev_row["avg_comp_all"].iloc[0]):
                    retire_flags[rid] = "建议删除（跳过不差反好）"
                else:
                    retire_flags[rid] = "保留有效"
            else:
                retire_flags[rid] = "样本积累中"

        summary["calibration_advice"] = summary["rule_id"].map(retire_flags)
        return summary
