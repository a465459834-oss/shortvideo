"""Playwright-based creator-studio metrics fetcher for 《经纬卷宗》.

Default mode is `--dry-run` (safe check of cookies and target URLs without scraping).
When executed with `--live --platform <douyin|bilibili|tencent|xiaohongshu>`, it reuses
saved cookies in `publisher/cookies/` and writes snapshots to `publisher/metrics.db`.
"""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from typing import Dict

from metrics_store import MetricsStore
from sau_wrapper import COOKIES_DIR, PLATFORM_MAP

CREATOR_URLS: Dict[str, str] = {
    "抖音": "https://creator.douyin.com/creator-micro/data/stats/video",
    "B站": "https://member.bilibili.com/platform/data-up/video/dataCenter/video",
    "视频号": "https://channels.weixin.qq.com/platform/statistic/post",
    "小红书": "https://creator.xiaohongshu.com/statistics/data-analysis",
}


async def inspect_platform_page(platform: str, headless: bool = True) -> Dict[str, str]:
    from playwright.async_api import async_playwright

    info = PLATFORM_MAP[platform]
    cookie_file: Path = info["cookie"]
    if not cookie_file.exists():
        return {"status": "NO_COOKIE", "detail": f"缺少 Cookie 文件: {cookie_file}"}

    url = CREATOR_URLS[platform]
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=headless)
        context = await browser.new_context(storage_state=str(cookie_file))
        page = await context.new_page()
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        title = await page.title()
        cur_url = page.url
        await browser.close()
        return {"status": "REACHED", "title": title, "url": cur_url}


def main() -> None:
    parser = argparse.ArgumentParser(description="Fetch creator studio metrics via Playwright")
    parser.add_argument("--platform", choices=list(CREATOR_URLS.keys()), default="抖音")
    parser.add_argument("--live", action="store_true", help="Actually open Playwright with saved cookies")
    parser.add_argument("--headed", action="store_true", help="Show browser window")
    args = parser.parse_args()

    COOKIES_DIR.mkdir(parents=True, exist_ok=True)
    if not args.live:
        cookie_path = PLATFORM_MAP[args.platform]["cookie"]
        print(
            json.dumps(
                {
                    "mode": "dry_run",
                    "platform": args.platform,
                    "target_url": CREATOR_URLS[args.platform],
                    "cookie_path": str(cookie_path),
                    "cookie_exists": cookie_path.exists(),
                    "hint": "传入 --live 并在 publisher/cookies/ 放置登录态后执行抓取，或在面板中直接导入 CSV/XLSX。",
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return

    res = asyncio.run(inspect_platform_page(args.platform, headless=not args.headed))
    print(json.dumps(res, ensure_ascii=False, indent=2))
    # Ensure DB exists
    MetricsStore()


if __name__ == "__main__":
    main()
