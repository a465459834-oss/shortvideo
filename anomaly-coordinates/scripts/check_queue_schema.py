#!/usr/bin/env python3
"""发布队列 schema 只读校验（不改写任何 queue 数据）。

最小 schema（全部 32 条现有条目共同字段）:
  ep_code: str, unit: str, title_zh: str, data_dir: str, status: str

可选字段（成片/初稿条目才有，出现时校验类型）:
  html_count: int, qa_report_exists: bool, latest_mp4: str, publish_ready_mp4s: list[str]

一致性检查:
  - data_dir 指向的目录存在（相对仓库根目录解析）
  - status 为「已成片」时 latest_mp4 与 publish_ready_mp4s 至少一个非空
  - 未知字段给出 WARN（不报错，便于 schema 演进）

用法: python anomaly-coordinates/scripts/check_queue_schema.py [--queue-dir DIR]
退出码: 0 = 无 ERROR（可有 WARN），1 = 有 ERROR。
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_QUEUE_DIR = REPO_ROOT / "anomaly-coordinates" / "queue"

REQUIRED: Dict[str, type] = {
    "ep_code": str,
    "unit": str,
    "title_zh": str,
    "data_dir": str,
    "status": str,
}
OPTIONAL: Dict[str, type] = {
    "html_count": int,
    "qa_report_exists": bool,
    "latest_mp4": str,
    "publish_ready_mp4s": list,
}
FINISHED_MARK = "已成片"


def check_entry(path: Path, repo_root: Path = REPO_ROOT) -> List[str]:
    """返回问题列表，每条以 ERROR/WARN 开头。"""
    issues: List[str] = []
    try:
        data: Any = json.loads(path.read_text(encoding="utf-8"))
    except Exception as ex:
        return [f"ERROR {path.name}: JSON 解析失败: {ex}"]
    if not isinstance(data, dict):
        return [f"ERROR {path.name}: 顶层不是 JSON 对象"]

    for field, typ in REQUIRED.items():
        if field not in data:
            issues.append(f"ERROR {path.name}: 缺必填字段 {field}")
        elif not isinstance(data[field], typ) or not str(data[field]).strip():
            issues.append(f"ERROR {path.name}: 字段 {field} 应为非空 {typ.__name__}")
    for field, typ in OPTIONAL.items():
        if field in data and not isinstance(data[field], typ):
            issues.append(f"ERROR {path.name}: 可选字段 {field} 应为 {typ.__name__}")
    if isinstance(data.get("publish_ready_mp4s"), list) and not all(
        isinstance(x, str) for x in data["publish_ready_mp4s"]
    ):
        issues.append(f"ERROR {path.name}: publish_ready_mp4s 应为字符串列表")
    for field in data:
        if field not in REQUIRED and field not in OPTIONAL:
            issues.append(f"WARN {path.name}: 未知字段 {field}（schema 演进时请同步本脚本）")

    data_dir = data.get("data_dir")
    if isinstance(data_dir, str) and data_dir.strip():
        if not (repo_root / data_dir).is_dir():
            issues.append(f"ERROR {path.name}: data_dir 不存在: {data_dir}")

    status = str(data.get("status", ""))
    if FINISHED_MARK in status:
        latest = str(data.get("latest_mp4", "")).strip()
        ready = data.get("publish_ready_mp4s") or []
        if not latest and not ready:
            issues.append(
                f"WARN {path.name}: status 已成片但 latest_mp4 为空且 publish_ready_mp4s 为空，"
                "发布前请回填成片路径"
            )
        elif not latest:
            issues.append(
                f"WARN {path.name}: status 已成片且 publish_ready_mp4s 非空，但 latest_mp4 为空，"
                "两字段口径不一致，请回填 latest_mp4"
            )
        if data.get("html_count") == 0:
            issues.append(f"WARN {path.name}: status 已成片但 html_count=0，请确认统计是否过期")
    return issues


def main() -> None:
    ap = argparse.ArgumentParser(description="发布队列 schema 只读校验")
    ap.add_argument("--queue-dir", default=str(DEFAULT_QUEUE_DIR), help="queue 目录")
    args = ap.parse_args()
    queue_dir = Path(args.queue_dir)
    files = sorted(queue_dir.glob("*.json"))
    if not files:
        print(f"[ERROR] {queue_dir} 下没有 JSON 条目", file=sys.stderr)
        sys.exit(1)
    all_issues: List[str] = []
    for f in files:
        all_issues.extend(check_entry(f))
    for issue in all_issues:
        print(issue)
    errors = sum(1 for i in all_issues if i.startswith("ERROR"))
    warns = sum(1 for i in all_issues if i.startswith("WARN"))
    print(f"checked {len(files)} entries: {errors} ERROR, {warns} WARN")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
