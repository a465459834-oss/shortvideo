"""SQLite metrics store for 《经纬卷宗》 multi-platform traffic & ROI review.

Stores performance snapshots in `publisher/metrics.db` (gitignored).
Supports manual quick-entry, CSV/XLSX bulk import, and pandas aggregation.
"""

from __future__ import annotations

import datetime as dt
import sqlite3
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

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
    "views": ["views", "播放量", "播放", "阅读量"],
    "likes": ["likes", "点赞", "点赞数"],
    "comments": ["comments", "评论", "评论数"],
    "shares": ["shares", "分享", "转发", "分享数"],
    "saves": ["saves", "收藏", "收藏数"],
    "completion_rate": ["completion_rate", "完播率", "完播率(%)", "完播"],
    "avg_watch_sec": ["avg_watch_sec", "平均观看时长", "平均播放时长(秒)", "人均时长"],
    "new_followers": ["new_followers", "涨粉", "净增粉丝", "新增粉丝"],
    "notes": ["notes", "备注", "复盘笔记"],
}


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
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_metrics_ep_plat
                ON video_metrics (episode_id, platform, recorded_at)
                """
            )

    def add_record(self, rec: Dict[str, Any]) -> int:
        now = dt.datetime.now().isoformat(timespec="seconds")
        with self._connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO video_metrics (
                    recorded_at, episode_id, platform, title, publish_date,
                    aspect_track, views, likes, comments, shares, saves,
                    completion_rate, avg_watch_sec, new_followers, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    str(rec.get("recorded_at") or now),
                    str(rec.get("episode_id", "")).strip(),
                    str(rec.get("platform", "抖音")).strip(),
                    str(rec.get("title", "")).strip(),
                    str(rec.get("publish_date", dt.date.today().isoformat())).strip(),
                    str(rec.get("aspect_track", "16:9横屏")).strip(),
                    int(float(rec.get("views") or 0)),
                    int(float(rec.get("likes") or 0)),
                    int(float(rec.get("comments") or 0)),
                    int(float(rec.get("shares") or 0)),
                    int(float(rec.get("saves") or 0)),
                    float(rec.get("completion_rate") or 0.0),
                    float(rec.get("avg_watch_sec") or 0.0),
                    int(float(rec.get("new_followers") or 0)),
                    str(rec.get("notes", "")).strip(),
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
                if canonical == "completion_rate" and isinstance(val, str) and val.endswith("%"):
                    val = float(val.rstrip("%"))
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

    def delete_record(self, record_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM video_metrics WHERE id = ?", (int(record_id),))

    def list_episodes(self) -> List[str]:
        with self._connect() as conn:
            cur = conn.execute("SELECT DISTINCT episode_id FROM video_metrics ORDER BY episode_id")
            return [r[0] for r in cur.fetchall()]
