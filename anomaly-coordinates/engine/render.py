#!/usr/bin/env python3
"""统一渲染引擎 CLI（在 anomaly-coordinates/ 目录运行）。

  python -m engine.render --episode s02_ep01 --check            # 配置+防坑静态扫描
  python -m engine.render --episode s02_ep01 --probe            # 每镜 3 帧探针图
  python -m engine.render --episode s02_ep01 --full --approved  # 横屏全量+质检（只出横屏）
  python -m engine.render --episode s02_ep01 --full --approved --theme navy
  python -m engine.render --episode s02_ep01 --full --approved --only 1-1,5-8 --force
"""
import argparse
import sys
from pathlib import Path

from . import guards, pipeline
from .config import ENGINE_DIR, ConfigError, load_episode


def main(argv=None):
    ap = argparse.ArgumentParser(description="《异常坐标》统一渲染引擎")
    ap.add_argument("--episode", required=True, help="集数 id，如 s02_ep01")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="只做配置校验+防坑静态扫描")
    mode.add_argument("--probe", action="store_true", help="每镜 3 帧探针图")
    mode.add_argument("--full", action="store_true", help="全量渲染+拼接+质检")
    ap.add_argument("--aspect", choices=["16x9"], default="16x9", help="只出横屏")
    ap.add_argument("--theme", choices=["bright", "navy"], default="", help="视觉主题，默认 bright 明亮")
    ap.add_argument("--build-tag", default="", help="覆盖构建目录标签（防覆盖旧缓存）")
    ap.add_argument("--workers", type=int, default=4, help="并发 page 数，默认 4")
    ap.add_argument("--fps", type=int, default=0, help="覆盖帧率（默认沿用 episode.json，如 60；可传 30 提速预览）")
    ap.add_argument("--snap-scale", type=float, default=1.65, help="卫星底图超采样倍率，默认 1.65")
    ap.add_argument("--only", default="", help="只渲指定镜，如 1-1,5-8")
    ap.add_argument("--force", action="store_true", help="忽略 raw 缓存强制重渲")
    ap.add_argument("--approved", action="store_true",
                    help="确认音轨与分镜已定版（--full 必填，防误渲）")
    args = ap.parse_args(argv)

    try:
        cfg = load_episode(args.episode)
    except ConfigError as e:
        print(f"[BLOCKED] {e}", file=sys.stderr)
        return 2
    print(f"[EPISODE] {cfg['episode_id']} {cfg['title']} · {len(cfg['shots'])} 镜 · "
          f"{cfg['_timeline']['total_duration_ms']/1000:.2f}s · 配置 {cfg['_path']}")

    # 渲染前防坑静态扫描（D7/E1/C1/C3），不过不许渲
    checks = guards.static_scan(
        [ENGINE_DIR / "components" / "scene_kit.js"],
        Path(cfg["_dir"]) / cfg["subtitles"])
    for c in checks:
        print(f"  [{c['status']}] {c['name']} · {c['measured']}")
    if any(c["status"] == "FAIL" for c in checks):
        print("[BLOCKED] 防坑静态扫描未过，先修再渲。", file=sys.stderr)
        return 3
    if args.check:
        print("[CHECK] 配置与静态扫描全过（未实渲）。")
        return 0
    if args.full and not args.approved:
        print("[BLOCKED] 全量渲染前请确认音轨与分镜定版，加 --approved；"
              "或先 --probe 看探针图。", file=sys.stderr)
        return 2
    aspects = [args.aspect]
    if args.theme:
        cfg["theme"] = args.theme
    if args.build_tag:
        cfg["build_tag"] = args.build_tag
    if args.fps and args.fps > 0:
        cfg["fps"] = int(args.fps)
    if args.snap_scale and args.snap_scale > 0:
        cfg["snap_scale"] = float(args.snap_scale)
    only = {s.strip() for s in args.only.split(",") if s.strip()}
    finals = pipeline.render(cfg, aspects, only,
                             frame_limit=3 if args.probe else 0,
                             force=args.force, workers=args.workers)
    print(f"[DONE] 产物：{[str(f) for f in finals if f]}")
    if args.full and not only:
        report, path = pipeline.post_qa(cfg, list(zip(aspects, finals)))
        print(f"[QA] {report['overall']} · 报告 {path}")
        for c in report["checks"]:
            print(f"  [{c['status']}] {c['name']}")
        return 0 if report["overall"] == "PASS" else 4
    return 0


if __name__ == "__main__":
    sys.exit(main())
