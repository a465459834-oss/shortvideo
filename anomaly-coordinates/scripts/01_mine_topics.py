#!/usr/bin/env python3
"""
01_mine_topics.py
《异常坐标》维基百科带坐标长尾选题挖掘 + 防撞车脉冲热点过滤 + 第一季种子库初始化

用法示例:
  python scripts/01_mine_topics.py --init-only        # 初始化数据库并预置第一季 12 期种子选题
  python scripts/01_mine_topics.py --mine             # 初始化并执行英文维基百科长尾挖掘入库
  python scripts/01_mine_topics.py --list             # 查看 topics.db 当前选题队列
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import sqlite3
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import requests
import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = PROJECT_ROOT / "config.yaml"

# 第一季（Season 01）4 单元 × 3 期 = 12 期种子选题库
SEASON_01_SEEDS: List[Dict[str, Any]] = [
    {
        "ep_code": "ep01_lake_peigneur",
        "unit": "物理失控",
        "title_en": "Lake Peigneur",
        "title_zh": "1980 美国佩尼厄湖“倒流”",
        "event_year": 1980,
        "lat": 29.98,
        "lon": -91.97,
        "views_60d": 14800,
        "spike_ratio": 0.04,
        "wiki_url": "https://en.wikipedia.org/wiki/Lake_Peigneur",
        "summary": "35cm 钻头打偏 → 击穿湖底盐矿 → 漩涡吞噬 11 艘船并逼迫运河倒流成 50 米瀑布（55 人零死亡）。",
        "angle_hook": "用 3 米浅湖骤变 60 米深渊的水深曲线，复盘一次三角测量误差引发的流体力学链式崩塌。",
    },
    {
        "ep_code": "ep02_lake_nyos",
        "unit": "物理失控",
        "title_en": "Lake Nyos disaster",
        "title_zh": "1986 喀麦隆尼奥斯湖无声之夜",
        "event_year": 1986,
        "lat": 6.44,
        "lon": 10.30,
        "views_60d": 18200,
        "spike_ratio": 0.05,
        "wiki_url": "https://en.wikipedia.org/wiki/Lake_Nyos_disaster",
        "summary": "火山湖底 160 万吨二氧化碳喷发 → 沿山谷等高线无声蔓延 25 公里 → 沿途 1700 余人受重创（纪录片克制表述）。",
        "angle_hook": "从等高线地形与气体密度差切入，用扩散半径与海拔剖面还原湖泊喷发的隐蔽物理机制。",
    },
    {
        "ep_code": "ep03_salton_sea",
        "unit": "物理失控",
        "title_en": "Salton Sea",
        "title_zh": "1905 加州索尔顿海诞生记",
        "event_year": 1905,
        "lat": 33.32,
        "lon": -115.84,
        "views_60d": 22500,
        "spike_ratio": 0.03,
        "wiki_url": "https://en.wikipedia.org/wiki/Salton_Sea",
        "summary": "科罗拉多河引水渠决口倒灌两年 → 人工失误在沙漠盆地造出比香港还大的内陆咸水湖。",
        "angle_hook": "聚焦引水闸门失守后的两年洪峰流量与盆地水位曲线，展示工程短视如何重绘地理版图。",
    },
    {
        "ep_code": "ep04_project_azorian",
        "unit": "绝密博弈",
        "title_en": "Project Azorian",
        "title_zh": "1974 CIA“亚速尔人计划”",
        "event_year": 1974,
        "lat": 40.00,
        "lon": -179.90,
        "views_60d": 16400,
        "spike_ratio": 0.04,
        "wiki_url": "https://en.wikipedia.org/wiki/Project_Azorian",
        "summary": "苏联核潜艇沉入 5000 米太平洋底 → CIA 伪造深海采矿船，用巨型机械爪在苏军监视下偷捞潜艇。",
        "angle_hook": "用 5000 米深海载荷与机械爪抓举深度拆解冷战史上造价最高的一次深海工程豪赌。",
    },
    {
        "ep_code": "ep05_operation_mincemeat",
        "unit": "绝密博弈",
        "title_en": "Operation Mincemeat",
        "title_zh": "1943 二战“肉馅行动”",
        "event_year": 1943,
        "lat": 37.18,
        "lon": -7.33,
        "views_60d": 21000,
        "spike_ratio": 0.05,
        "wiki_url": "https://en.wikipedia.org/wiki/Operation_Mincemeat",
        "summary": "英军在西班牙海岸投放携伪造绝密公文的拟真载体 → 诱导德军调走两个装甲师，改写西西里登陆战局。",
        "angle_hook": "从地中海洋流漂移路径与德军防线兵力调动坐标切入，复盘信息战如何撬动整个战区。",
    },
    {
        "ep_code": "ep06_endurance",
        "unit": "绝密博弈",
        "title_en": "Imperial Trans-Antarctic Expedition",
        "title_zh": "1914 “坚忍号”600天冰海漂流",
        "event_year": 1914,
        "lat": -68.63,
        "lon": -52.45,
        "views_60d": 19500,
        "spike_ratio": 0.04,
        "wiki_url": "https://en.wikipedia.org/wiki/Imperial_Trans-Antarctic_Expedition",
        "summary": "探险船被南极浮冰挤碎 → 28 名船员靠救生艇漂流与翻越冰川，在极端坐标下全员生还。",
        "angle_hook": "以 600 天漂流里程与气温/纬度变化轨迹，呈现极端坐标系下的人类极限导航与组织韧性。",
    },
    {
        "ep_code": "ep07_thailand_floods",
        "unit": "动脉危机",
        "title_en": "2011 Thailand floods",
        "title_zh": "2011 泰国洪水与硬盘危机",
        "event_year": 2011,
        "lat": 14.35,
        "lon": 100.57,
        "views_60d": 11200,
        "spike_ratio": 0.04,
        "wiki_url": "https://en.wikipedia.org/wiki/2011_Thailand_floods",
        "summary": "大城府洪泛区工业园泡水 → 上游马达断供拖垮未受灾工厂，全球硬盘涨价两年并催熟 SSD。",
        "angle_hook": "追踪全球硬盘均价飙升曲线与大城府单一节点断供，揭示现代供应链单点故障的蝴蝶效应。",
    },
    {
        "ep_code": "ep08_suez_ever_given",
        "unit": "动脉危机",
        "title_en": "2021 Suez Canal obstruction",
        "title_zh": "2021 苏伊士运河“长赐号”堵塞",
        "event_year": 2021,
        "lat": 30.01,
        "lon": 32.58,
        "views_60d": 17600,
        "spike_ratio": 0.05,
        "wiki_url": "https://en.wikipedia.org/wiki/2021_Suez_Canal_obstruction",
        "summary": "400 米巨轮横卡运河咽喉 6 天 → 全球每小时损失 4 亿美元，数百艘巨轮被迫绕行好望角。",
        "angle_hook": "避开泛泛叙事，聚焦窄航道岸壁效应与滞留船只数量/每小时贸易冻结额的实时攀升曲线。",
    },
    {
        "ep_code": "ep09_khian_sea",
        "unit": "动脉危机",
        "title_en": "Khian Sea waste disposal incident",
        "title_zh": "1986 费城毒灰船16年流浪记",
        "event_year": 1986,
        "lat": 39.95,
        "lon": -75.16,
        "views_60d": 8900,
        "spike_ratio": 0.05,
        "wiki_url": "https://en.wikipedia.org/wiki/Khian_Sea_waste_disposal_incident",
        "summary": "货轮载 1.4 万吨剧毒飞灰遭四大洋多国驱逐 → 三次改名漂泊 16 年，万吨飞灰在公海离奇消失。",
        "angle_hook": "用跨四大洋的诡异折返航线与船载吨位骤降节点，揭开巴塞尔公约诞生前的跨国灰色航运史。",
    },
    {
        "ep_code": "ep10_centralia",
        "unit": "地理伤疤",
        "title_en": "Centralia mine fire",
        "title_zh": "1962 美国森特勒利亚地下煤火",
        "event_year": 1962,
        "lat": 40.80,
        "lon": -76.34,
        "views_60d": 24100,
        "spike_ratio": 0.03,
        "wiki_url": "https://en.wikipedia.org/wiki/Centralia_mine_fire",
        "summary": "垃圾焚烧引燃地下煤层 → 大火燃烧超 60 年未灭，地表裂开喷毒烟，整座小镇被邮政编码抹除。",
        "angle_hook": "以小镇常住人口从千余人跌至个位数的垂直断崖，对照地下煤脉蔓延面积的持续扩张。",
    },
    {
        "ep_code": "ep11_baarle_nassau",
        "unit": "地理伤疤",
        "title_en": "Baarle-Nassau",
        "title_zh": "荷比边境巴勒纳绍飞地迷宫",
        "event_year": 1995,
        "lat": 51.44,
        "lon": 4.93,
        "views_60d": 13400,
        "spike_ratio": 0.04,
        "wiki_url": "https://en.wikipedia.org/wiki/Baarle-Nassau",
        "summary": "30 多个“飞地套飞地”交织 → 国界线穿过餐厅厨房与客厅，出现同店半边营业半边关门奇观。",
        "angle_hook": "用卫星视图放大中世纪领地遗留的 30 块嵌套边界，看现代税法与疫情管控如何在门牌前撞车。",
    },
    {
        "ep_code": "ep12_aral_sea",
        "unit": "地理伤疤",
        "title_en": "Aral Sea",
        "title_zh": "中亚咸海40年消失记",
        "event_year": 1960,
        "lat": 45.00,
        "lon": 59.00,
        "views_60d": 26800,
        "spike_ratio": 0.03,
        "wiki_url": "https://en.wikipedia.org/wiki/Aral_Sea",
        "summary": "苏联引水灌溉工程致入湖河水断流 → 世界第四大湖 40 年缩水 90% 变荒漠，万吨巨轮搁浅沙丘。",
        "angle_hook": "以 6.8 万平方公里到不足 10% 的水域面积坍塌曲线，对比盐度飙升如何彻底改写中亚气候。",
    },
]


def load_config(config_path: Path = DEFAULT_CONFIG) -> Dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve_path(rel_or_abs: str) -> Path:
    p = Path(rel_or_abs)
    return p if p.is_absolute() else (PROJECT_ROOT / p)


def init_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS topics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ep_code TEXT UNIQUE,
            unit TEXT DEFAULT '长尾挖掘',
            title_en TEXT UNIQUE NOT NULL,
            title_zh TEXT,
            event_year INTEGER,
            lat REAL NOT NULL,
            lon REAL NOT NULL,
            views_60d INTEGER DEFAULT 0,
            spike_ratio REAL DEFAULT 0.0,
            wiki_url TEXT,
            summary TEXT,
            angle_hook TEXT,
            cn_heat_status TEXT DEFAULT 'unchecked',
            status TEXT NOT NULL DEFAULT 'pending',
            created_at TEXT NOT NULL
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_topics_status ON topics(status)")
    conn.execute("CREATE INDEX IF NOT EXISTS idx_topics_ep_code ON topics(ep_code)")
    conn.commit()
    return conn


def seed_season_01(conn: sqlite3.Connection) -> Tuple[int, int]:
    """预置第一季 12 期种子选题（幂等写入，不覆盖已推进的生产状态）。"""
    inserted = 0
    existing = 0
    now_iso = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")

    for item in SEASON_01_SEEDS:
        row = conn.execute(
            "SELECT id, status FROM topics WHERE ep_code = ? OR title_en = ?",
            (item["ep_code"], item["title_en"]),
        ).fetchone()
        if row:
            existing += 1
            conn.execute(
                """
                UPDATE topics
                SET unit = COALESCE(NULLIF(unit, ''), ?),
                    title_zh = COALESCE(NULLIF(title_zh, ''), ?),
                    event_year = COALESCE(event_year, ?),
                    angle_hook = COALESCE(NULLIF(angle_hook, ''), ?)
                WHERE id = ?
                """,
                (item["unit"], item["title_zh"], item["event_year"], item["angle_hook"], row["id"]),
            )
            continue

        conn.execute(
            """
            INSERT INTO topics (
                ep_code, unit, title_en, title_zh, event_year,
                lat, lon, views_60d, spike_ratio, wiki_url,
                summary, angle_hook, cn_heat_status, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
            """,
            (
                item["ep_code"],
                item["unit"],
                item["title_en"],
                item["title_zh"],
                item["event_year"],
                item["lat"],
                item["lon"],
                item["views_60d"],
                item["spike_ratio"],
                item["wiki_url"],
                item["summary"],
                item["angle_hook"],
                "seed_ready",
                now_iso,
            ),
        )
        inserted += 1

    conn.commit()
    return inserted, existing


def slugify_ep_code(title_en: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", title_en.lower()).strip("_")
    return f"cand_{slug[:42]}" if slug else f"cand_{int(time.time())}"


def extract_event_year(title: str, summary: str, year_min: int, year_max: int) -> Optional[int]:
    """优先从标题提取年份，其次从首段摘要提取 1900-2018 范围内的代表年份。"""
    pattern = re.compile(r"\b(1[89]\d{2}|20[0-2]\d)\b")
    for text in (title, summary[:600]):
        matches = [int(y) for y in pattern.findall(text or "")]
        if matches:
            in_range = [y for y in matches if year_min <= y <= year_max]
            if in_range:
                return in_range[0]
            return matches[0]
    return None


def is_excluded_title(title: str, prefixes: List[str]) -> bool:
    t_lower = title.lower()
    if "(disambiguation)" in t_lower:
        return True
    for p in prefixes:
        if t_lower.startswith(p.lower()):
            return True
    return False


class WikiMiner:
    def __init__(self, cfg: Dict[str, Any]):
        self.wiki_cfg = cfg["wikipedia"]
        self.filter_cfg = cfg["filters"]
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.wiki_cfg["user_agent"]})
        self.delay = float(self.wiki_cfg.get("request_delay_sec", 0.35))

    def _get_json(self, url: str, params: Optional[Dict[str, Any]] = None, retries: int = 3) -> Optional[Dict[str, Any]]:
        for attempt in range(retries):
            try:
                resp = self.session.get(url, params=params, timeout=20)
                if resp.status_code == 404:
                    return None
                if resp.status_code in (429, 503):
                    time.sleep(1.5 * (attempt + 1))
                    continue
                resp.raise_for_status()
                return resp.json()
            except requests.RequestException as exc:
                if attempt == retries - 1:
                    print(f"  [WARN] 请求失败: {url} -> {exc}")
                    return None
                time.sleep(1.0 * (attempt + 1))
        return None

    def fetch_category_titles(self, category: str, limit: int) -> List[str]:
        titles: List[str] = []
        cmcontinue: Optional[str] = None
        prefixes = self.wiki_cfg.get("exclude_prefixes", [])

        while len(titles) < limit:
            batch_size = min(50, limit - len(titles))
            params: Dict[str, Any] = {
                "action": "query",
                "list": "categorymembers",
                "cmtitle": category,
                "cmnamespace": 0,
                "cmtype": "page",
                "cmlimit": batch_size,
                "format": "json",
            }
            if cmcontinue:
                params["cmcontinue"] = cmcontinue

            data = self._get_json(self.wiki_cfg["api_endpoint"], params=params)
            if not data:
                break

            members = data.get("query", {}).get("categorymembers", [])
            for m in members:
                title = m.get("title", "")
                if title and not is_excluded_title(title, prefixes):
                    titles.append(title)

            cmcontinue = data.get("continue", {}).get("cmcontinue")
            if not cmcontinue:
                break
            time.sleep(self.delay)

        return titles

    def fetch_page_metadata_batch(self, titles: List[str]) -> List[Dict[str, Any]]:
        """批量获取 coordinates、extracts 与 fullurl，剔除无坐标词条。"""
        results: List[Dict[str, Any]] = []
        for i in range(0, len(titles), 20):
            chunk = titles[i : i + 20]
            params = {
                "action": "query",
                "titles": "|".join(chunk),
                "prop": "coordinates|extracts|info",
                "inprop": "url",
                "exintro": 1,
                "explaintext": 1,
                "exsentences": 4,
                "colimit": "max",
                "redirects": 1,
                "format": "json",
            }
            data = self._get_json(self.wiki_cfg["api_endpoint"], params=params)
            if not data:
                continue

            pages = data.get("query", {}).get("pages", {})
            for page in pages.values():
                if "missing" in page:
                    continue
                coords = page.get("coordinates")
                if not coords:
                    continue
                c0 = coords[0]
                lat, lon = c0.get("lat"), c0.get("lon")
                if lat is None or lon is None:
                    continue
                results.append(
                    {
                        "title_en": page.get("title", ""),
                        "lat": float(lat),
                        "lon": float(lon),
                        "wiki_url": page.get("fullurl", ""),
                        "summary": (page.get("extract") or "").strip(),
                    }
                )
            time.sleep(self.delay)
        return results

    def fetch_pageviews_stats(self, title_en: str) -> Optional[Tuple[int, float]]:
        """调用 Wikimedia REST API 获取近 60 天总浏览量与单日最高占比（spike_ratio）。"""
        lookback = int(self.filter_cfg.get("lookback_days", 60))
        end_date = dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)
        start_date = end_date - dt.timedelta(days=lookback - 1)

        article_slug = urllib.parse.quote(title_en.replace(" ", "_"), safe="")
        base = self.wiki_cfg["pageviews_endpoint"].rstrip("/")
        url = f"{base}/{article_slug}/daily/{start_date.strftime('%Y%m%d')}00/{end_date.strftime('%Y%m%d')}00"

        data = self._get_json(url)
        if not data or "items" not in data:
            return None

        daily_views = [int(item.get("views", 0)) for item in data["items"]]
        total_views = sum(daily_views)
        if total_views <= 0:
            return 0, 1.0
        spike_ratio = max(daily_views) / total_views
        return total_views, round(spike_ratio, 4)

    def mine_into_db(self, conn: sqlite3.Connection, limit_override: Optional[int] = None) -> Dict[str, int]:
        stats = {
            "scanned_titles": 0,
            "with_coords": 0,
            "dropped_year": 0,
            "dropped_views": 0,
            "dropped_spike": 0,
            "inserted": 0,
            "duplicates": 0,
        }
        year_min = int(self.wiki_cfg.get("year_min", 1900))
        year_max = int(self.wiki_cfg.get("year_max", 2018))
        v_min = int(self.filter_cfg.get("views_60d_min", 6000))
        v_max = int(self.filter_cfg.get("views_60d_max", 30000))
        max_spike = float(self.filter_cfg.get("max_spike_ratio", 0.35))
        per_cat = limit_override or int(self.wiki_cfg.get("max_pages_per_category", 30))

        seen_titles = set()
        for category in self.wiki_cfg.get("categories", []):
            print(f"\n[MINE] 正在扫描分类: {category} (上限 {per_cat} 条)...")
            titles = self.fetch_category_titles(category, per_cat)
            unique_titles = [t for t in titles if t not in seen_titles]
            seen_titles.update(unique_titles)
            stats["scanned_titles"] += len(unique_titles)

            candidates = self.fetch_page_metadata_batch(unique_titles)
            stats["with_coords"] += len(candidates)
            print(f"  -> 含精确经纬度词条: {len(candidates)} / {len(unique_titles)}")

            for cand in candidates:
                title_en = cand["title_en"]
                exists = conn.execute("SELECT 1 FROM topics WHERE title_en = ?", (title_en,)).fetchone()
                if exists:
                    stats["duplicates"] += 1
                    continue

                ev_year = extract_event_year(title_en, cand["summary"], year_min, year_max)
                if ev_year is None or not (year_min <= ev_year <= year_max):
                    stats["dropped_year"] += 1
                    continue

                pv = self.fetch_pageviews_stats(title_en)
                time.sleep(self.delay)
                if pv is None:
                    stats["dropped_views"] += 1
                    continue

                views_60d, spike_ratio = pv
                if views_60d < v_min or views_60d > v_max:
                    stats["dropped_views"] += 1
                    continue
                if spike_ratio > max_spike:
                    stats["dropped_spike"] += 1
                    continue

                ep_code = slugify_ep_code(title_en)
                now_iso = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
                conn.execute(
                    """
                    INSERT OR IGNORE INTO topics (
                        ep_code, unit, title_en, title_zh, event_year,
                        lat, lon, views_60d, spike_ratio, wiki_url,
                        summary, angle_hook, cn_heat_status, status, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'unchecked', 'pending', ?)
                    """,
                    (
                        ep_code,
                        category.replace("Category:", ""),
                        title_en,
                        "",
                        ev_year,
                        cand["lat"],
                        cand["lon"],
                        views_60d,
                        spike_ratio,
                        cand["wiki_url"],
                        cand["summary"][:600],
                        "",
                        now_iso,
                    ),
                )
                conn.commit()
                stats["inserted"] += 1
                print(
                    f"  [PASS] {title_en} ({ev_year}) | 坐标({cand['lat']:.2f}, {cand['lon']:.2f}) "
                    f"| 60d浏览={views_60d} | 脉冲占比={spike_ratio:.1%}"
                )

        return stats


def print_topics_table(conn: sqlite3.Connection) -> None:
    rows = conn.execute(
        """
        SELECT id, ep_code, unit, event_year, title_zh, title_en, lat, lon, views_60d, spike_ratio, status
        FROM topics
        ORDER BY id ASC
        """
    ).fetchall()
    print(f"\n=== topics.db 当前选题总计: {len(rows)} 条 ===")
    header = f"{'ID':>3} | {'EP_CODE':<24} | {'单元':<8} | {'年份':>4} | {'状态':<8} | {'60d浏览':>7} | {'脉冲':>5} | {'标题'}"
    print(header)
    print("-" * len(header) + "--------------------")
    for r in rows:
        title_show = r["title_zh"] if r["title_zh"] else r["title_en"]
        yr = str(r["event_year"]) if r["event_year"] else "----"
        print(
            f"{r['id']:>3} | {r['ep_code']:<24} | {r['unit']:<8} | {yr:>4} | {r['status']:<8} "
            f"| {r['views_60d']:>7} | {r['spike_ratio']:>4.0%} | {title_show} ({r['lat']:.2f}, {r['lon']:.2f})"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="《异常坐标》维基百科长尾选题挖掘与种子库初始化")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="config.yaml 路径")
    parser.add_argument("--init-only", action="store_true", help="仅初始化数据库并预置第一季 12 期种子选题")
    parser.add_argument("--mine", action="store_true", help="执行英文维基百科 API 抓取与防撞车过滤")
    parser.add_argument("--list", action="store_true", help="打印 topics.db 中的所有选题")
    parser.add_argument("--limit-per-cat", type=int, default=None, help="覆盖每个分类的最大抓取页数")
    args = parser.parse_args()

    cfg = load_config(args.config)
    db_path = resolve_path(cfg["project"]["db_path"])
    conn = init_db(db_path)

    inserted, existing = seed_season_01(conn)
    print(f"[DB] 数据库就绪: {db_path}")
    print(f"[SEED] 第一季种子选题写入 {inserted} 条，已存在 {existing} 条。")

    # 若既未指定 --init-only 也未指定 --list，且指定了 --mine 则运行在线挖掘
    if args.mine and not args.init_only:
        miner = WikiMiner(cfg)
        stats = miner.mine_into_db(conn, limit_override=args.limit_per_cat)
        print("\n[SUMMARY] 维基百科长尾挖掘完成:")
        for k, v in stats.items():
            print(f"  - {k}: {v}")

    if args.list or args.init_only or not args.mine:
        print_topics_table(conn)

    conn.close()


if __name__ == "__main__":
    main()
