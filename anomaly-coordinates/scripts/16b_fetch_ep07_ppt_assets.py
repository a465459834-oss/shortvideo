#!/usr/bin/env python3
"""
EP.07 v3 PPT 级静态图文资产采集与矢量图生成脚本：
  1) 从 Wikimedia Commons 拉取 4 张高清无水印真实历史照片（合规 User-Agent）：
     - 01_hdd_internal.jpg   (机械硬盘内部磁头与盘片特写)
     - 02_flood_aerial.jpg   (2011 泰国大城府/工业园洪水航拍实拍)
     - 03_levee_breach.jpg   (2011 泰国防洪墙溃决/工业园进水实拍)
     - 06_ever_given.jpg     (2021 长赐号横卡苏伊士运河实拍)
  2) 用高 DPI SVG + Playwright 渲染 2 张透明底战情室矢量原理/数据图：
     - 04_hdd_motor.png      (硬盘内部拆解结构图 + 红圈高亮“精密主轴马达 · 占全球70%产能”)
     - 05_price_chart.png    (透明底高清矢量折线图：2011.10 前后全球 HDD 均价暴涨 200%)
"""
import asyncio
import json
import urllib.parse
import urllib.request
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "data" / "episodes" / "ep07_thailand_floods" / "assets_ppt"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "AnomalyCoordinatesBot/1.0 (https://github.com/a465459834-oss/shortvideo; educational documentary)"}


def wiki_search_image(queries: list[str], min_w: int = 800) -> str | None:
    for q in queries:
        params = urllib.parse.urlencode({
            "action": "query",
            "generator": "search",
            "gsrsearch": q,
            "gsrnamespace": "6",
            "gsrlimit": "8",
            "prop": "imageinfo",
            "iiprop": "url|size|mime",
            "iiurlwidth": "1280",
            "format": "json",
        })
        url = f"https://commons.wikimedia.org/w/api.php?{params}"
        req = urllib.request.Request(url, headers=HEADERS)
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            print(f"[WARN] query failed {q}: {e}")
            continue
        pages = list((data.get("query") or {}).get("pages", {}).values())
        # 按宽度优先选高清 JPEG
        cand = []
        for p in pages:
            ii = (p.get("imageinfo") or [{}])[0]
            mime = ii.get("mime", "")
            w = int(ii.get("width") or 0)
            h = int(ii.get("height") or 0)
            if mime in ("image/jpeg", "image/png") and w >= min_w and h >= 450:
                ratio = w / max(1, h)
                if 1.1 <= ratio <= 2.3:
                    cand.append((w, ii.get("thumburl") or ii.get("url"), p.get("title", "")))
        cand.sort(reverse=True)
        if cand:
            print(f"[FOUND] {q} -> {cand[0][2]} ({cand[0][0]}px)")
            return cand[0][1]
    return None


def download_file(url: str, dest: Path):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        dest.write_bytes(resp.read())
    print(f"[DL] {dest.name} ({dest.stat().st_size / 1024:.1f} KB)")


MOTOR_SVG_HTML = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  html,body{margin:0;padding:0;width:860px;height:520px;background:transparent;overflow:hidden;font-family:"Microsoft YaHei",sans-serif;}
</style></head><body>
<svg width="860" height="520" viewBox="0 0 860 520" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <radialGradient id="platter" cx="45%" cy="42%" r="55%">
      <stop offset="0%" stop-color="#e2e8f0"/>
      <stop offset="45%" stop-color="#94a3b8"/>
      <stop offset="80%" stop-color="#475569"/>
      <stop offset="100%" stop-color="#1e293b"/>
    </radialGradient>
    <radialGradient id="hub" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fbbf24"/>
      <stop offset="55%" stop-color="#d97706"/>
      <stop offset="100%" stop-color="#78350f"/>
    </radialGradient>
    <linearGradient id="arm" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#cbd5e1"/>
      <stop offset="100%" stop-color="#64748b"/>
    </linearGradient>
    <filter id="glow" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="5" result="b"/>
      <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>
  </defs>

  <!-- 硬盘金属外壳轮廓 -->
  <rect x="34" y="42" width="440" height="436" rx="18" fill="rgba(10,18,32,0.88)" stroke="rgba(148,163,184,0.55)" stroke-width="2.5"/>
  <rect x="48" y="56" width="412" height="408" rx="12" fill="rgba(15,23,42,0.92)" stroke="rgba(255,184,0,0.28)" stroke-width="1.5"/>

  <!-- 磁记录盘片 -->
  <circle cx="254" cy="222" r="142" fill="url(#platter)" stroke="#cbd5e1" stroke-width="2"/>
  <circle cx="254" cy="222" r="118" fill="none" stroke="rgba(255,255,255,0.25)" stroke-width="1" stroke-dasharray="6 4"/>
  <circle cx="254" cy="222" r="88"  fill="none" stroke="rgba(255,255,255,0.20)" stroke-width="1"/>
  <circle cx="254" cy="222" r="58"  fill="none" stroke="rgba(255,255,255,0.18)" stroke-width="1"/>

  <!-- 精密主轴马达核心（红圈高亮焦点） -->
  <circle cx="254" cy="222" r="36" fill="url(#hub)" stroke="#fef08a" stroke-width="2.5"/>
  <circle cx="254" cy="222" r="14" fill="#0f172a" stroke="#fbbf24" stroke-width="2"/>
  <!-- 螺丝孔 -->
  <circle cx="254" cy="197" r="3" fill="#0f172a"/>
  <circle cx="276" cy="210" r="3" fill="#0f172a"/>
  <circle cx="276" cy="234" r="3" fill="#0f172a"/>
  <circle cx="254" cy="247" r="3" fill="#0f172a"/>
  <circle cx="232" cy="234" r="3" fill="#0f172a"/>
  <circle cx="232" cy="210" r="3" fill="#0f172a"/>

  <!-- 警示红高亮锁定环 -->
  <circle cx="254" cy="222" r="54" fill="rgba(255,59,48,0.12)" stroke="#FF3B30" stroke-width="4" filter="url(#glow)"/>
  <circle cx="254" cy="222" r="68" fill="none" stroke="rgba(255,59,48,0.55)" stroke-width="2" stroke-dasharray="10 6"/>

  <!-- 磁头音圈电机与读写臂 -->
  <circle cx="132" cy="392" r="34" fill="#334155" stroke="#94a3b8" stroke-width="2"/>
  <polygon points="122,374 148,386 244,296 232,286" fill="url(#arm)" stroke="#e2e8f0" stroke-width="1.5"/>
  <circle cx="240" cy="291" r="6" fill="#00E5A8"/>

  <!-- 右侧技术引线与中文标注 -->
  <!-- 1. 主轴马达（核心红色强调） -->
  <polyline points="308,222 496,222 522,190 544,190" fill="none" stroke="#FF3B30" stroke-width="3"/>
  <circle cx="308" cy="222" r="5" fill="#FF3B30"/>
  <text x="554" y="166" fill="#FF3B30" font-size="20" font-weight="800" font-family="Consolas,monospace">SINGLE-POINT CHOKEPOINT</text>
  <text x="554" y="206" fill="#FFFFFF" font-size="34" font-weight="900">精密主轴马达</text>
  <text x="554" y="248" fill="#FFB800" font-size="28" font-weight="900">泰国占全球 70% 产能</text>
  <text x="554" y="282" fill="#cbd5e1" font-size="20" font-weight="700">上游一停 · 下游整机厂无料可装</text>

  <!-- 2. 纳米级盘片 -->
  <polyline points="356,120 496,120 520,96 544,96" fill="none" stroke="#FFB800" stroke-width="2"/>
  <circle cx="356" cy="120" r="4" fill="#FFB800"/>
  <text x="554" y="104" fill="#e2e8f0" font-size="24" font-weight="800">高密度磁记录盘片</text>

  <!-- 3. 磁头读写臂 -->
  <polyline points="246,294 496,386 544,386" fill="none" stroke="#00E5A8" stroke-width="2"/>
  <circle cx="246" cy="294" r="4" fill="#00E5A8"/>
  <text x="554" y="394" fill="#00E5A8" font-size="24" font-weight="800">纳米级悬浮读写磁头</text>
</svg>
</body></html>"""


PRICE_CHART_HTML = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
  html,body{margin:0;padding:0;width:820px;height:460px;background:transparent;overflow:hidden;font-family:"Microsoft YaHei",sans-serif;}
</style></head><body>
<svg width="820" height="460" viewBox="0 0 820 460" xmlns="http://www.w3.org/2000/svg">
  <defs>
    <linearGradient id="areaGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="rgba(255,59,48,0.45)"/>
      <stop offset="65%" stop-color="rgba(255,184,0,0.14)"/>
      <stop offset="100%" stop-color="rgba(255,184,0,0)"/>
    </linearGradient>
    <linearGradient id="lineGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#00E5A8"/>
      <stop offset="38%" stop-color="#FFB800"/>
      <stop offset="62%" stop-color="#FF3B30"/>
      <stop offset="100%" stop-color="#FFB800"/>
    </linearGradient>
  </defs>

  <!-- 标题 -->
  <text x="40" y="42" fill="#FFB800" font-size="18" font-weight="800" font-family="Consolas,monospace" letter-spacing="2">GLOBAL HDD RETAIL PRICE INDEX // 2011 - 2012</text>
  <text x="40" y="82" fill="#FFFFFF" font-size="32" font-weight="900">全球机械硬盘均价暴涨曲线</text>

  <!-- 网格线 -->
  <g stroke="rgba(148,163,184,0.22)" stroke-width="1">
    <line x1="86" y1="130" x2="770" y2="130"/>
    <line x1="86" y1="205" x2="770" y2="205"/>
    <line x1="86" y1="280" x2="770" y2="280"/>
    <line x1="86" y1="355" x2="770" y2="355" stroke="rgba(255,255,255,0.45)" stroke-width="1.5"/>
  </g>
  <!-- Y 轴刻度 -->
  <g fill="#94a3b8" font-size="18" font-family="Consolas,monospace" font-weight="700" text-anchor="end">
    <text x="74" y="136">300%</text>
    <text x="74" y="211">200%</text>
    <text x="74" y="286">150%</text>
    <text x="74" y="361">100%</text>
  </g>

  <!-- 10.08 溃坝垂直红虚线 -->
  <line x1="330" y1="118" x2="330" y2="355" stroke="#FF3B30" stroke-width="2" stroke-dasharray="6 5"/>
  <text x="338" y="338" fill="#FF3B30" font-size="18" font-weight="800">10.08 防洪墙溃决</text>

  <!-- 面积填充 + 暴涨折线 -->
  <path d="M 90,348 L 170,346 L 250,344 L 330,336 L 410,230 L 490,148 L 580,158 L 670,192 L 760,218 L 760,355 L 90,355 Z" fill="url(#areaGrad)"/>
  <path d="M 90,348 L 170,346 L 250,344 L 330,336 L 410,230 L 490,148 L 580,158 L 670,192 L 760,218" fill="none" stroke="url(#lineGrad)" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/>

  <!-- 峰值标注点 -->
  <circle cx="490" cy="148" r="14" fill="rgba(255,59,48,0.28)"/>
  <circle cx="490" cy="148" r="7" fill="#FF3B30" stroke="#FFFFFF" stroke-width="2.5"/>
  <text x="514" y="142" fill="#FF3B30" font-size="40" font-weight="900" font-family="Consolas,monospace">+200%</text>
  <text x="514" y="176" fill="#FFB800" font-size="22" font-weight="800">全球价格飙升 · 短缺延至 2012</text>

  <!-- X 轴月份 -->
  <g fill="#cbd5e1" font-size="18" font-family="Consolas,monospace" font-weight="700" text-anchor="middle">
    <text x="110" y="392">2011.07</text>
    <text x="250" y="392">2011.09</text>
    <text x="330" y="392" fill="#FF3B30">2011.10</text>
    <text x="490" y="392" fill="#FFB800">2011.12</text>
    <text x="670" y="392">2012.03</text>
  </g>
</svg>
</body></html>"""


async def render_vector_pngs():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(viewport={"width": 860, "height": 520}, device_scale_factor=2)
        await page.set_content(MOTOR_SVG_HTML)
        await page.screenshot(path=str(ASSETS_DIR / "04_hdd_motor.png"), omit_background=True)
        print("[SVG] rendered 04_hdd_motor.png")

        await page.set_viewport_size({"width": 820, "height": 460})
        await page.set_content(PRICE_CHART_HTML)
        await page.screenshot(path=str(ASSETS_DIR / "05_price_chart.png"), omit_background=True)
        print("[SVG] rendered 05_price_chart.png")
        await browser.close()


def main():
    targets = [
        ("01_hdd_internal.jpg", [
            "opened hard disk drive platter head closeup",
            "hard disk drive internal platter actuator",
            "hard drive open platter",
        ]),
        ("02_flood_aerial.jpg", [
            "2011 Thailand floods aerial Ayutthaya",
            "2011 Thailand floods Ayutthaya",
            "Thailand floods 2011 industrial",
        ]),
        ("03_levee_breach.jpg", [
            "2011 Thailand floods factory OR industrial OR Rojana OR Navanakorn",
            "2011 Thailand floods Bangkok floodwater street",
            "2011 Thailand floods submerged",
        ]),
        ("06_ever_given.jpg", [
            "Ever Given Suez Canal March 2021",
            "Ever Given 2021 Suez",
        ]),
    ]
    for fname, qs in targets:
        dest = ASSETS_DIR / fname
        if dest.exists() and dest.stat().st_size > 20_000:
            print(f"[SKIP] {fname} already exists")
            continue
        url = wiki_search_image(qs)
        if url:
            download_file(url, dest)
        else:
            print(f"[MISS] could not find {fname}")

    asyncio.run(render_vector_pngs())


if __name__ == "__main__":
    main()
