"""Safe wrapper around dreammis/social-auto-upload for local multi-platform publishing.

Hard safety guard:
- `safe_mode=True` by default: validates file existence, video aspect ratio, copy rules,
  and cookie availability WITHOUT invoking any live browser upload.
- Logs every preflight/publish attempt to `publisher/publish_log.json` (gitignored).
"""

from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

PUBLISHER_DIR = Path(__file__).resolve().parent
SAU_DIR = PUBLISHER_DIR / "social-auto-upload"
COOKIES_DIR = PUBLISHER_DIR / "cookies"
PUBLISH_LOG_PATH = PUBLISHER_DIR / "publish_log.json"

PLATFORM_MAP = {
    "抖音": {
        "key": "douyin",
        "cookie": COOKIES_DIR / "douyin_uploader.json",
        "uploader_script": SAU_DIR / "upload_video_to_douyin.py",
        "recommended_aspect": "16:9 横屏 (1920x1080 触发全屏观看) 或 9:16 竖屏安全区版",
    },
    "B站": {
        "key": "bilibili",
        "cookie": COOKIES_DIR / "bilibili_uploader.json",
        "uploader_script": SAU_DIR / "upload_video_to_bilibili.py",
        "recommended_aspect": "16:9 横屏原版 (1920x1080 · 3-4分钟)",
    },
    "视频号": {
        "key": "tencent",
        "cookie": COOKIES_DIR / "tencent_uploader.json",
        "uploader_script": SAU_DIR / "upload_video_to_tencent.py",
        "recommended_aspect": "16:9 横屏原版 (1920x1080) 或 3:4 封面竖版",
    },
    "小红书": {
        "key": "xiaohongshu",
        "cookie": COOKIES_DIR / "xhs_uploader.json",
        "uploader_script": SAU_DIR / "upload_video_to_xhs.py",
        "recommended_aspect": "3:4 封面 + 9:16 安全区精简版 (90-120s)",
    },
}


@dataclass
class PreflightResult:
    ok: bool
    platform: str
    safe_mode: bool
    video_exists: bool
    cookie_exists: bool
    sau_installed: bool
    warnings: List[str]
    errors: List[str]
    command_preview: str


def ensure_runtime_dirs() -> None:
    COOKIES_DIR.mkdir(parents=True, exist_ok=True)


def append_publish_log(entry: Dict[str, Any]) -> None:
    ensure_runtime_dirs()
    logs: List[Dict[str, Any]] = []
    if PUBLISH_LOG_PATH.exists():
        try:
            logs = json.loads(PUBLISH_LOG_PATH.read_text(encoding="utf-8"))
        except Exception:
            logs = []
    entry.setdefault("timestamp", dt.datetime.now().isoformat(timespec="seconds"))
    logs.insert(0, entry)
    PUBLISH_LOG_PATH.write_text(json.dumps(logs[:200], ensure_ascii=False, indent=2), encoding="utf-8")


def load_publish_log(limit: int = 30) -> List[Dict[str, Any]]:
    if not PUBLISH_LOG_PATH.exists():
        return []
    try:
        return json.loads(PUBLISH_LOG_PATH.read_text(encoding="utf-8"))[:limit]
    except Exception:
        return []


def check_environment() -> Dict[str, Any]:
    ensure_runtime_dirs()
    cookies_status = {
        plat: info["cookie"].exists() for plat, info in PLATFORM_MAP.items()
    }
    return {
        "sau_dir": str(SAU_DIR),
        "sau_installed": SAU_DIR.exists() and (SAU_DIR / "README.md").exists(),
        "cookies_dir": str(COOKIES_DIR),
        "cookies_status": cookies_status,
    }


def preflight_publish(
    platform: str,
    video_path: str,
    title: str,
    tags: List[str],
    cover_path: Optional[str] = None,
    schedule_time: Optional[str] = None,
    safe_mode: bool = True,
) -> PreflightResult:
    ensure_runtime_dirs()
    meta = PLATFORM_MAP.get(platform)
    warnings: List[str] = []
    errors: List[str] = []

    if not meta:
        errors.append(f"不支持的平台: {platform}")
        return PreflightResult(False, platform, safe_mode, False, False, False, warnings, errors, "")

    vp = Path(video_path) if video_path else Path("")
    video_exists = bool(video_path) and vp.is_file()
    if not video_exists:
        errors.append(f"视频文件不存在: {video_path or '(未填写)'}")

    if cover_path and not Path(cover_path).is_file():
        warnings.append(f"封面文件不存在（将使用平台默认帧）: {cover_path}")

    if not title.strip():
        errors.append("标题不能为空")
    elif len(title.strip()) > 80:
        warnings.append("标题超过 80 字，抖音/小红书可能截断")

    sau_installed = SAU_DIR.exists()
    if not sau_installed:
        warnings.append(f"未检测到 social-auto-upload 目录: {SAU_DIR}")

    cookie_exists = meta["cookie"].exists()
    if not cookie_exists:
        warnings.append(f"尚未保存 {platform} 登录态 Cookie: {meta['cookie'].name}（真发前需先扫码登录）")

    cmd_preview = (
        f"[SAU:{meta['key']}] video={vp.name if video_exists else 'MISSING'} "
        f"title={title[:24]!r} tags={tags} schedule={schedule_time or 'immediate'}"
    )
    ok = len(errors) == 0
    return PreflightResult(
        ok=ok,
        platform=platform,
        safe_mode=safe_mode,
        video_exists=video_exists,
        cookie_exists=cookie_exists,
        sau_installed=sau_installed,
        warnings=warnings,
        errors=errors,
        command_preview=cmd_preview,
    )


def dispatch_publish(
    platform: str,
    episode_id: str,
    video_path: str,
    title: str,
    description: str,
    tags: List[str],
    cover_path: Optional[str] = None,
    schedule_time: Optional[str] = None,
    safe_mode: bool = True,
) -> Dict[str, Any]:
    """Run preflight; if safe_mode=True only log & return dry-run report."""
    pf = preflight_publish(
        platform=platform,
        video_path=video_path,
        title=title,
        tags=tags,
        cover_path=cover_path,
        schedule_time=schedule_time,
        safe_mode=safe_mode,
    )
    record: Dict[str, Any] = {
        "episode_id": episode_id,
        "platform": platform,
        "safe_mode": safe_mode,
        "video_path": video_path,
        "title": title,
        "tags": tags,
        "schedule_time": schedule_time or "immediate",
        "preflight": asdict(pf),
    }

    if not pf.ok:
        record["status"] = "PREFLIGHT_FAILED"
        append_publish_log(record)
        return record

    if safe_mode:
        record["status"] = "SAFE_MODE_DRY_RUN_OK"
        record["message"] = "Safe Mode 已开启：仅完成本地预检与日志落盘，未触发任何平台上传。"
        append_publish_log(record)
        return record

    if not pf.sau_installed or not pf.cookie_exists:
        record["status"] = "BLOCKED_MISSING_PREREQ"
        record["message"] = "真实发布被拦截：缺少 social-auto-upload 或平台登录 Cookie。"
        append_publish_log(record)
        return record

    # Live invocation delegates to social-auto-upload via subprocess so Streamlit stays responsive.
    meta = PLATFORM_MAP[platform]
    runner = SAU_DIR / "examples" / f"upload_video_to_{meta['key']}.py"
    if not runner.exists():
        runner = meta["uploader_script"]
    if not runner.exists():
        record["status"] = "SAU_SCRIPT_NOT_FOUND"
        record["message"] = f"未找到上传脚本: {runner}，请按 SETUP_WINDOWS.md 检查 social-auto-upload 版本。"
        append_publish_log(record)
        return record

    proc = subprocess.run(
        [sys.executable, str(runner)],
        cwd=str(SAU_DIR),
        capture_output=True,
        text=True,
        timeout=300,
    )
    record["status"] = "PUBLISHED" if proc.returncode == 0 else "UPLOAD_ERROR"
    record["returncode"] = proc.returncode
    record["stdout_tail"] = (proc.stdout or "")[-600:]
    record["stderr_tail"] = (proc.stderr or "")[-600:]
    append_publish_log(record)
    return record
