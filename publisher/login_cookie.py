"""Clean QR login helper (zero polling writes, zero flicker).

Opens system Chrome ONCE to the platform login page and waits quietly without
touching the page or writing files in a loop.
Saves Playwright `storage_state` ONCE when:
  1. The user clicks "💾 我已扫码登录，立即保存 Cookie" in the Streamlit sidebar
     (which creates `publisher/cookies/.save_now`), OR
  2. The URL reaches the logged-in creator dashboard home page.
"""

from __future__ import annotations

import argparse
import asyncio
import os
from pathlib import Path

from playwright.async_api import async_playwright

from sau_wrapper import COOKIES_DIR, PLATFORM_MAP

LOGIN_URLS = {
    "抖音": "https://creator.douyin.com/",
    "B站": "https://passport.bilibili.com/login?gourl=https%3A%2F%2Fmember.bilibili.com%2Fplatform%2Fhome",
    "视频号": "https://channels.weixin.qq.com/",
    "小红书": "https://creator.xiaohongshu.com/",
}

LOGGED_IN_HINTS = {
    "抖音": ("creator-micro/home", "creator-micro/content", "creator-micro/data"),
    "B站": ("platform/home", "platform/upload", "platform/data"),
    "视频号": ("platform/post", "platform/statistic", "platform/home"),
    "小红书": ("new/home", "publish/publish", "statistics/"),
}

SAVE_SIGNAL = COOKIES_DIR / ".save_now"


async def run_login(platform: str, timeout_sec: int = 300) -> Path:
    COOKIES_DIR.mkdir(parents=True, exist_ok=True)
    SAVE_SIGNAL.unlink(missing_ok=True)
    cookie_path: Path = PLATFORM_MAP[platform]["cookie"]
    url = LOGIN_URLS[platform]
    hints = LOGGED_IN_HINTS[platform]

    async with async_playwright() as p:
        launch_args = [
            "--disable-blink-features=AutomationControlled",
            "--no-first-run",
            "--no-default-browser-check",
        ]
        try:
            browser = await p.chromium.launch(
                channel="chrome",
                headless=False,
                args=launch_args,
                ignore_default_args=["--enable-automation"],
            )
        except Exception:
            browser = await p.chromium.launch(
                channel="msedge",
                headless=False,
                args=launch_args,
                ignore_default_args=["--enable-automation"],
            )

        context = await browser.new_context(
            viewport={"width": 1280, "height": 860},
            locale="zh-CN",
        )
        await context.add_init_script(
            "Object.defineProperty(navigator, 'webdriver', {get: () => undefined});"
        )
        page = await context.new_page()
        await page.goto(url, wait_until="domcontentloaded", timeout=60000)

        saved = False
        elapsed = 0.0
        while elapsed < timeout_sec:
            if page.is_closed():
                break
            cur_url = page.url or ""
            if SAVE_SIGNAL.exists() or any(h in cur_url for h in hints):
                # Wait briefly for auth cookies to settle, then save ONCE
                await asyncio.sleep(2.0)
                if not page.is_closed():
                    await context.storage_state(path=str(cookie_path))
                    saved = True
                SAVE_SIGNAL.unlink(missing_ok=True)
                break
            await asyncio.sleep(0.5)
            elapsed += 0.5

        if not saved and not page.is_closed():
            try:
                await context.storage_state(path=str(cookie_path))
            except Exception:
                pass
        try:
            await browser.close()
        except Exception:
            pass

    return cookie_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Open Chrome once for QR login and save cookie JSON")
    parser.add_argument("--platform", choices=list(LOGIN_URLS.keys()), required=True)
    parser.add_argument("--timeout", type=int, default=300)
    args = parser.parse_args()
    asyncio.run(run_login(args.platform, timeout_sec=args.timeout))


if __name__ == "__main__":
    main()
