#!/usr/bin/env python3
"""
04_fetch_photos.py
《异常坐标》Wikimedia Commons 公有领域历史考据旧照自动抓取脚本：
  - 读取 data/episodes/<ep_code>/timeline.json 中的 meta.wikimedia_queries
  - 调用 Wikimedia Commons 官方 API 检索高分辨率真实历史旧照 / 地图 / 剖面图
  - 自动过滤非图片格式（SVG/PDF/TIFF）与过小图标，下载至 photos/ 目录
  - 生成 photos/manifest.json（含来源链接、版权许可、作者署名及建议画中画出现节点）

用法示例:
  python scripts/04_fetch_photos.py --ep ep01
  python scripts/04_fetch_photos.py --ep ep01 --force   # 重新抓取覆盖
"""

from __future__ import annotations

import argparse
import html
import json
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests
import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = PROJECT_ROOT / "config.yaml"
COMMONS_API = "https://commons.wikimedia.org/w/api.php"
ENWIKI_API = "https://en.wikipedia.org/w/api.php"


def load_config(config_path: Path = DEFAULT_CONFIG) -> Dict[str, Any]:
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def resolve_path(rel_or_abs: str) -> Path:
    p = Path(rel_or_abs)
    return p if p.is_absolute() else (PROJECT_ROOT / p)


def find_episode_dir(episodes_root: Path, ep_query: str) -> Path:
    exact = episodes_root / ep_query
    if exact.is_dir():
        return exact
    q = ep_query.lower()
    for d in sorted(episodes_root.iterdir()):
        if d.is_dir() and d.name.lower().startswith(q):
            return d
    raise SystemExit(f"[ERROR] 未找到期数目录: {ep_query} (搜索路径: {episodes_root})")


def strip_html(text: str) -> str:
    clean = re.sub(r"<[^>]+>", "", text or "")
    return re.sub(r"\s+", " ", html.unescape(clean)).strip()


def is_usable_photo(info: Dict[str, Any], title: str) -> bool:
    mime = (info.get("mime") or "").lower()
    if mime not in ("image/jpeg", "image/png", "image/webp"):
        return False
    width = int(info.get("width") or 0)
    height = int(info.get("height") or 0)
    if width < 380 or height < 240:
        return False
    lower_t = title.lower()
    bad_tokens = (
        "icon",
        "logo",
        "flag_of",
        "flag of",
        "locator_map",
        "locator map",
        "location_map",
        "location map",
        "commons-logo",
        "wikimedia",
        "stub",
    )
    if any(tok in lower_t for tok in bad_tokens):
        return False
    return True


def search_commons_images(session: requests.Session, query: str, limit: int = 8) -> List[Dict[str, Any]]:
    """通过 Wikimedia Commons API 检索真实图片并返回元信息列表。"""
    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": query,
        "gsrnamespace": 6,  # File: namespace
        "gsrlimit": limit,
        "prop": "imageinfo",
        "iiprop": "url|mime|size|extmetadata",
        "iiurlwidth": 1280,
        "format": "json",
    }
    try:
        resp = session.get(COMMONS_API, params=params, timeout=25)
        resp.raise_for_status()
        pages = resp.json().get("query", {}).get("pages", {})
    except requests.RequestException as exc:
        print(f"  [WARN] Commons 检索失败 ({query}): {exc}")
        return []

    ranked = sorted(pages.values(), key=lambda p: p.get("index", 999))
    results: List[Dict[str, Any]] = []
    for page in ranked:
        title = page.get("title", "")
        ii_list = page.get("imageinfo") or []
        if not ii_list:
            continue
        info = ii_list[0]
        if not is_usable_photo(info, title):
            continue
        ext = info.get("extmetadata") or {}
        license_name = strip_html((ext.get("LicenseShortName") or {}).get("value", "Wikimedia Commons"))
        artist = strip_html((ext.get("Artist") or {}).get("value", ""))[:60]
        desc = strip_html((ext.get("ImageDescription") or {}).get("value", ""))[:100]
        results.append(
            {
                "wiki_file": title,
                "download_url": info.get("thumburl") or info.get("url"),
                "source_url": info.get("descriptionurl") or "",
                "mime": info.get("mime"),
                "width": int(info.get("thumbwidth") or info.get("width") or 0),
                "height": int(info.get("thumbheight") or info.get("height") or 0),
                "license": license_name,
                "artist": artist,
                "description": desc,
            }
        )
    return results


def fetch_enwiki_article_images(session: requests.Session, title_en: str) -> List[Dict[str, Any]]:
    """兜底：直接抓取英文维基百科主词条中嵌入的历史图片（通常最贴题）。"""
    if not title_en:
        return []
    params = {
        "action": "query",
        "titles": title_en,
        "generator": "images",
        "gimlimit": 12,
        "prop": "imageinfo",
        "iiprop": "url|mime|size|extmetadata",
        "iiurlwidth": 1280,
        "format": "json",
    }
    try:
        resp = session.get(ENWIKI_API, params=params, timeout=25)
        resp.raise_for_status()
        pages = resp.json().get("query", {}).get("pages", {})
    except requests.RequestException as exc:
        print(f"  [WARN] 维基主词条配图拉取失败 ({title_en}): {exc}")
        return []

    results: List[Dict[str, Any]] = []
    for page in pages.values():
        title = page.get("title", "")
        ii_list = page.get("imageinfo") or []
        if not ii_list:
            continue
        info = ii_list[0]
        if not is_usable_photo(info, title):
            continue
        ext = info.get("extmetadata") or {}
        license_name = strip_html((ext.get("LicenseShortName") or {}).get("value", "Wikipedia / Commons"))
        artist = strip_html((ext.get("Artist") or {}).get("value", ""))[:60]
        desc = strip_html((ext.get("ImageDescription") or {}).get("value", ""))[:100]
        results.append(
            {
                "wiki_file": title,
                "download_url": info.get("thumburl") or info.get("url"),
                "source_url": info.get("descriptionurl") or "",
                "mime": info.get("mime"),
                "width": int(info.get("thumbwidth") or info.get("width") or 0),
                "height": int(info.get("thumbheight") or info.get("height") or 0),
                "license": license_name,
                "artist": artist,
                "description": desc,
            }
        )
    return results


def download_image(session: requests.Session, url: str, dest: Path) -> bool:
    try:
        resp = session.get(url, timeout=30)
        resp.raise_for_status()
        if len(resp.content) < 4096:
            return False
        dest.write_bytes(resp.content)
        return True
    except requests.RequestException as exc:
        print(f"  [WARN] 图片下载失败: {url} -> {exc}")
        return False


def fetch_photos_for_episode(ep_dir: Path, cfg: Dict[str, Any], force: bool = False) -> Path:
    timeline_path = ep_dir / "timeline.json"
    if not timeline_path.exists():
        raise SystemExit(f"[ERROR] 缺少 timeline.json: {timeline_path}")

    data = json.loads(timeline_path.read_text(encoding="utf-8"))
    meta = data.get("meta", {}) if isinstance(data, dict) else {}
    nodes = data.get("nodes", []) if isinstance(data, dict) else data

    photos_dir = ep_dir / "photos"
    photos_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = photos_dir / "manifest.json"

    if manifest_path.exists() and not force:
        existing = json.loads(manifest_path.read_text(encoding="utf-8"))
        if existing.get("photos"):
            print(f"[PHOTOS] 已有考据图清单 ({len(existing['photos'])} 张)，跳过抓取（加 --force 可重新拉取）: {manifest_path}")
            return manifest_path

    max_count = int(cfg.get("editor", {}).get("photos_max_count", 3))
    queries_raw = meta.get("wikimedia_queries") or []
    queries: List[Dict[str, str]] = []
    for q in queries_raw:
        if isinstance(q, dict) and q.get("query"):
            queries.append({"query": q["query"], "usage": q.get("usage", "历史考据画中画")})
        elif isinstance(q, str) and q.strip():
            queries.append({"query": q.strip(), "usage": "历史考据画中画"})

    # 尝试从 topics.db 读取对应英文维基词条名用于兜底
    title_en = ""
    db_path = resolve_path(cfg["project"]["db_path"])
    if db_path.exists():
        import sqlite3

        conn = sqlite3.connect(db_path)
        row = conn.execute("SELECT title_en FROM topics WHERE ep_code = ?", (ep_dir.name,)).fetchone()
        if row:
            title_en = row[0] or ""
        conn.close()

    session = requests.Session()
    session.headers.update({"User-Agent": cfg["wikipedia"]["user_agent"]})

    selected: List[Dict[str, Any]] = []
    seen_files = set()

    # 1) 优先按 timeline.json 的 3 个定向关键词去 Wikimedia Commons 检索
    for q_obj in queries:
        if len(selected) >= max_count:
            break
        q_text = q_obj["query"]
        print(f"[COMMONS] 检索公有领域考据图: {q_text}")
        candidates = search_commons_images(session, q_text, limit=8)
        picked: Optional[Dict[str, Any]] = None
        for c in candidates:
            if c["wiki_file"] not in seen_files:
                picked = c
                break
        if picked:
            seen_files.add(picked["wiki_file"])
            picked["query"] = q_text
            picked["usage"] = q_obj["usage"]
            selected.append(picked)
            print(f"  -> 命中: {picked['wiki_file']} ({picked['width']}×{picked['height']}, {picked['license']})")
        time.sleep(0.35)

    # 2) 若不足 max_count 张，自动从英文维基百科主词条配图补齐
    if len(selected) < max_count and title_en:
        print(f"[WIKI-IMG] 补齐主词条历史配图: {title_en}")
        for c in fetch_enwiki_article_images(session, title_en):
            if len(selected) >= max_count:
                break
            if c["wiki_file"] not in seen_files:
                seen_files.add(c["wiki_file"])
                c["query"] = f"Wikipedia:{title_en}"
                c["usage"] = "主词条历史档案配图"
                selected.append(c)
                print(f"  -> 补齐: {c['wiki_file']} ({c['width']}×{c['height']}, {c['license']})")

    # 3) 若仍不足，使用精简英文标题再查一次 Commons
    if len(selected) < max_count and title_en:
        print(f"[COMMONS] 放宽关键词补齐: {title_en}")
        for c in search_commons_images(session, title_en, limit=8):
            if len(selected) >= max_count:
                break
            if c["wiki_file"] not in seen_files:
                seen_files.add(c["wiki_file"])
                c["query"] = title_en
                c["usage"] = "维基共享资源相关历史影像"
                selected.append(c)
                print(f"  -> 补齐: {c['wiki_file']} ({c['width']}×{c['height']}, {c['license']})")

    # 分配最佳画中画出现节点（避开第 1 节点纯地图钩子，集中放在中段转折节点 1/2/3）
    node_count = max(1, len(nodes))
    default_slots = [1, 2, 3] if node_count >= 4 else list(range(node_count))

    saved_items: List[Dict[str, Any]] = []
    for idx, item in enumerate(selected, start=1):
        ext = ".png" if item.get("mime") == "image/png" else ".jpg"
        filename = f"photo_{idx:02d}{ext}"
        dest = photos_dir / filename
        ok = download_image(session, item["download_url"], dest)
        if not ok:
            continue

        node_idx = default_slots[(idx - 1) % len(default_slots)]
        node_title = nodes[node_idx].get("title", "") if node_idx < len(nodes) else ""
        short_name = item["wiki_file"].replace("File:", "").rsplit(".", 1)[0][:36]
        saved_items.append(
            {
                "file": filename,
                "node_index": node_idx,
                "caption": f"ARCHIVE // {short_name}",
                "node_title": node_title,
                "license": item["license"],
                "artist": item["artist"],
                "source_url": item["source_url"],
                "query": item["query"],
                "usage": item["usage"],
            }
        )
        print(f"[SAVE] 已下载考据图 {idx}: {dest} -> 绑定节点 0{node_idx + 1}")

    manifest = {
        "ep_code": ep_dir.name,
        "photos": saved_items,
        "note": "可随时替换 photos/ 目录中的图片或调整 manifest.json 中的 node_index 与 caption。",
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n[DONE] 考据图抓取完成，共 {len(saved_items)} 张，清单已保存至: {manifest_path}")
    return manifest_path


def main() -> None:
    parser = argparse.ArgumentParser(description="《异常坐标》Wikimedia Commons 公有领域历史考据旧照自动抓取")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="config.yaml 路径")
    parser.add_argument("--ep", type=str, default="ep01", help="期数编号或前缀（如 ep01）")
    parser.add_argument("--force", action="store_true", help="忽略已有清单，强制重新抓取")
    args = parser.parse_args()

    cfg = load_config(args.config)
    episodes_root = resolve_path(cfg["project"]["episodes_dir"])
    ep_dir = find_episode_dir(episodes_root, args.ep)
    fetch_photos_for_episode(ep_dir, cfg, force=args.force)


if __name__ == "__main__":
    main()
