"""Read-only Douyin Creator Center metrics fetch -> publisher/metrics.db.

Uses the saved Playwright storage_state (cookies/douyin_uploader.json) with the
system Chrome channel. Never publishes or modifies anything on Douyin.
Upserts one snapshot row per episode per day into video_metrics.
Exit codes: 0 ok, 2 login expired, 3 fetch/parse failure.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import re
import sqlite3
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
from playwright.async_api import async_playwright

PUBLISHER_DIR = Path(__file__).resolve().parent
COOKIE = PUBLISHER_DIR / "cookies" / "douyin_uploader.json"
DB_PATH = PUBLISHER_DIR / "metrics.db"
DATA_URL = "https://creator.douyin.com/creator-micro/data/stats/video"
MANAGE_URL = "https://creator.douyin.com/creator-micro/content/manage"

EP_RE = re.compile(r"时空多米诺\s*(\d{1,2})")
DATE_RE = re.compile(r"(\d{4})年(\d{1,2})月(\d{1,2})日\s*(\d{1,2}):(\d{2})")
DUR_RE = re.compile(r"^(\d{1,2}):(\d{2})$")


def parse_manage_text(text: str) -> list[dict]:
    """Parse content/manage innerText blocks into per-work metric dicts."""
    lines = [ln.strip() for ln in text.splitlines()]
    rows: list[dict] = []
    i = 0
    while i < len(lines):
        if not DUR_RE.match(lines[i] or "") or i + 2 >= len(lines):
            i += 1
            continue
        duration = lines[i]
        title = lines[i + 1]
        # next non-empty line should be publish date
        j = i + 2
        m = DATE_RE.search(lines[j]) if j < len(lines) else None
        if not m or len(title) < 4:
            i += 1
            continue
        publish = dt.datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)),
                              int(m.group(4)), int(m.group(5)))
        # collect label/value pairs until next duration block or end
        fields: dict[str, str] = {}
        k = j + 1
        labels = {"播放", "点赞", "评论", "分享", "收藏", "弹幕", "封面点击率",
                  "平均播放占比", "完播率", "2秒跳出率", "吸粉量"}
        while k < len(lines):
            if DUR_RE.match(lines[k] or "") and k + 2 < len(lines) and DATE_RE.search(lines[k + 2] or ""):
                break
            if lines[k] in labels and k + 1 < len(lines):
                fields[lines[k]] = lines[k + 1]
                k += 2
                continue
            k += 1
        ep = EP_RE.search(title)
        if ep:
            episode_id = f"ep{int(ep.group(1)):02d}"
        elif "圣诞" in title:
            episode_id = "christmas_tree_2026"
        else:
            episode_id = "douyin_" + re.sub(r"\W+", "_", title[:24]).strip("_")
        def num(label: str) -> int:
            v = fields.get(label, "-").replace(",", "")
            return int(float(v)) if re.fullmatch(r"-?\d+(\.\d+)?", v or "") else 0
        def ratio(label: str) -> float:
            v = fields.get(label, "-").strip()
            if v.endswith("%"):
                try:
                    return round(float(v.rstrip("%")) / 100.0, 4)
                except ValueError:
                    return 0.0
            return 0.0
        scheduled = publish > dt.datetime.now()
        rows.append({
            "episode_id": episode_id,
            "title": title,
            "publish_date": publish.strftime("%Y-%m-%d %H:%M"),
            "duration": duration,
            "scheduled": scheduled,
            "views": num("播放"), "likes": num("点赞"), "comments": num("评论"),
            "shares": num("分享"), "saves": num("收藏"),
            "completion_all": ratio("完播率"),
            "avg_play_ratio": ratio("平均播放占比"),
            "bounce_2s": ratio("2秒跳出率"),
            "new_followers": num("吸粉量"),
        })
        i = k
    return rows


def snapshot_window(publish_date: str, now: dt.datetime) -> str:
    try:
        pub = dt.datetime.strptime(publish_date, "%Y-%m-%d %H:%M")
    except ValueError:
        return "baseline"
    age_h = (now - pub).total_seconds() / 3600.0
    if age_h <= 36:
        return "24h"
    if age_h <= 24 * 8:
        return "7d"
    return "baseline"


def upsert(rows: list[dict], perf: dict[str, dict]) -> list[dict]:
    now = dt.datetime.now()
    recorded = now.isoformat(timespec="seconds")
    today = now.strftime("%Y-%m-%d")
    written = []
    conn = sqlite3.connect(DB_PATH)
    try:
        for r in rows:
            if r["scheduled"]:
                continue
            p = perf.get(r["publish_date"], {})
            avg_watch = float(p.get("average_play_duration") or 0.0)
            bounce = r["bounce_2s"] or round(float(p.get("bounce_rate_2s") or 0.0), 4)
            comp5 = round(float(p.get("completion_rate_5s") or 0.0), 4)
            notes = f"creator-center auto fetch; duration={r['duration']}"
            if r["avg_play_ratio"]:
                notes += f"; avg_play_ratio={r['avg_play_ratio']:.2%}"
            vals = (
                recorded, r["episode_id"], "抖音", r["title"][:200], r["publish_date"],
                "16:9横屏", snapshot_window(r["publish_date"], now),
                r["views"], r["likes"], r["comments"], r["shares"], r["saves"],
                round(r["completion_all"] * 100.0, 2), bounce, comp5,
                r["completion_all"], round(avg_watch, 2), r["new_followers"],
                notes, recorded,
            )
            cur = conn.execute(
                "SELECT id FROM video_metrics WHERE episode_id=? AND platform=? "
                "AND substr(recorded_at,1,10)=?",
                (r["episode_id"], "抖音", today))
            existing = cur.fetchone()
            if existing:
                conn.execute(
                    """UPDATE video_metrics SET recorded_at=?, title=?, publish_date=?,
                       aspect_track=?, snapshot_window=?, views=?, likes=?, comments=?,
                       shares=?, saves=?, completion_rate=?, bounce_2s=?, completion_5s=?,
                       completion_all=?, avg_watch_sec=?, new_followers=?, notes=?,
                       metrics_updated_at=? WHERE id=?""",
                    (vals[0], vals[3], vals[4], vals[5], vals[6], vals[7], vals[8],
                     vals[9], vals[10], vals[11], vals[12], vals[13], vals[14],
                     vals[15], vals[16], vals[17], vals[18], vals[19], existing[0]))
            else:
                conn.execute(
                    """INSERT INTO video_metrics (recorded_at, episode_id, platform, title,
                       publish_date, aspect_track, snapshot_window, views, likes, comments,
                       shares, saves, completion_rate, bounce_2s, completion_5s,
                       completion_all, avg_watch_sec, new_followers, notes,
                       metrics_updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    vals)
            written.append({**r, "avg_watch_sec": round(avg_watch, 2),
                            "bounce_2s": bounce, "completion_5s": comp5,
                            "snapshot_window": vals[6]})
        conn.commit()
    finally:
        conn.close()
    return written


async def fetch() -> dict:
    perf: dict[str, dict] = {}
    login_expired = False
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            channel="chrome", headless=True,
            args=["--disable-blink-features=AutomationControlled", "--no-first-run"],
            ignore_default_args=["--enable-automation"])
        ctx = await browser.new_context(
            storage_state=str(COOKIE), viewport={"width": 1440, "height": 1000},
            locale="zh-CN", timezone_id="Asia/Shanghai")
        await ctx.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});")
        page = await ctx.new_page()

        async def on_resp(resp):
            nonlocal login_expired
            u = resp.url
            if "user/info" in u and "json" in resp.headers.get("content-type", ""):
                try:
                    body = json.loads(await resp.text())
                    if body.get("status_code") == 8:
                        login_expired = True
                except Exception:
                    pass
            if "item_performance" in u:
                try:
                    body = json.loads(await resp.text())
                    for item in body.get("items", []):
                        perf[item.get("publish_time", "")] = item
                except Exception:
                    pass

        page.on("response", lambda r: asyncio.create_task(on_resp(r)))
        await page.goto(DATA_URL, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_timeout(8000)
        await page.goto(MANAGE_URL, wait_until="domcontentloaded", timeout=60000)
        await page.wait_for_timeout(9000)
        text = await page.evaluate("() => document.body ? document.body.innerText : ''")
        await browser.close()
    if login_expired or "扫码登录" in text:
        return {"status": "LOGIN_EXPIRED"}
    rows = parse_manage_text(text)
    if not rows:
        return {"status": "PARSE_EMPTY", "text_head": text[:500]}
    written = upsert(rows, perf)
    scheduled = [r["episode_id"] + " " + r["publish_date"] for r in rows if r["scheduled"]]
    return {"status": "OK", "written": len(written), "scheduled": scheduled,
            "rows": [{k: r[k] for k in ("episode_id", "publish_date", "views", "likes",
                     "comments", "completion_all", "bounce_2s", "avg_watch_sec",
                     "snapshot_window")} for r in written]}


def main() -> int:
    if not COOKIE.exists():
        print(json.dumps({"status": "NO_COOKIE"}, ensure_ascii=False))
        return 2
    try:
        result = asyncio.run(fetch())
    except Exception as e:  # noqa: BLE001
        print(json.dumps({"status": "ERROR", "error": str(e)[:500]}, ensure_ascii=False))
        return 3
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return {"OK": 0, "LOGIN_EXPIRED": 2}.get(result["status"], 3)


if __name__ == "__main__":
    raise SystemExit(main())
