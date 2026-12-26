"""数据层：episode.json 加载与校验。校验不过直接报错，不带病渲染。"""
import base64
import json
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parent
AC_ROOT = ENGINE_DIR.parent                      # anomaly-coordinates/
REPO_ROOT = AC_ROOT.parent
REGISTRY = ENGINE_DIR / "components" / "registry.json"

REQUIRED = ["episode_id", "slug", "title", "fps", "timeline", "audio",
            "subtitles", "aspects", "shots"]


class ConfigError(Exception):
    pass


def find_episode(episode_id: str) -> Path:
    """按 episode_id 或 slug 前缀定位 episode.json（render_v2/ 或集数根目录）。"""
    cands = sorted(AC_ROOT.glob("data/episodes/*/render_v2/episode.json")) + \
            sorted(AC_ROOT.glob("data/episodes/*/episode.json"))
    for p in cands:
        try:
            cfg = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        if episode_id in (cfg.get("episode_id"), cfg.get("slug")) or \
                cfg.get("slug", "").startswith(episode_id):
            return p
    raise ConfigError(f"找不到 episode.json：{episode_id}（已搜 {len(cands)} 个候选）")


def load_registry() -> dict:
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


def load_episode(episode_id: str) -> dict:
    path = find_episode(episode_id)
    cfg = json.loads(path.read_text(encoding="utf-8"))
    cfg["_dir"] = str(path.parent)
    cfg["_path"] = str(path)
    validate(cfg)
    return cfg


def _restore_audio_from_parts(audio_path: Path) -> None:
    """音轨 mp3 缺失时由同目录 *.b64.partNN 分片自动还原（拉仓库即跑，单测不挂）。"""
    if not str(audio_path) or audio_path.exists():
        return
    parts = sorted(audio_path.parent.glob(audio_path.name + ".b64.part*"))
    if not parts:
        return
    audio_path.write_bytes(base64.b64decode(
        "".join(p.read_text(encoding="utf-8").strip() for p in parts)))


def validate(cfg: dict) -> list:
    """返回警告列表；硬错误抛 ConfigError。"""
    errors, warnings = [], []
    for k in REQUIRED:
        if k not in cfg:
            errors.append(f"缺必填字段 {k}")
    if errors:
        raise ConfigError("; ".join(errors))
    base = Path(cfg["_dir"])
    _restore_audio_from_parts(base / cfg.get("audio", ""))
    for k in ("timeline", "audio", "subtitles"):
        if not (base / cfg[k]).exists():
            errors.append(f"{k} 文件不存在：{base / cfg[k]}")
    reg = load_registry()
    comps, schema = reg["components"], reg["param_schema"]
    shots = cfg["shots"]
    if not shots:
        errors.append("shots 为空")
    prev_end = 0
    for s in shots:
        sid = s.get("id", "?")
        if s.get("component") not in comps:
            errors.append(f"镜{sid} 组件未注册：{s.get('component')}")
        for pk, pv in (s.get("params") or {}).items():
            spec = schema.get(pk)
            if spec is None:
                warnings.append(f"镜{sid} 参数 {pk} 不在 schema 内")
            elif spec["type"] == "string" and not isinstance(pv, str):
                errors.append(f"镜{sid} 参数 {pk} 应为 string")
            elif spec["type"] == "number" and not isinstance(pv, (int, float)):
                errors.append(f"镜{sid} 参数 {pk} 应为 number")
            elif "enum" in spec and pv not in spec["enum"]:
                errors.append(f"镜{sid} 参数 {pk}={pv} 不在 {spec['enum']}")
        if "title" not in (s.get("params") or {}):
            errors.append(f"镜{sid} 缺 params.title")
        # 时间轴连续性：无黑帧、无重叠（F3 跨镜漂移防坑）
        if s.get("start_ms") != prev_end:
            errors.append(f"镜{sid} start_ms={s.get('start_ms')} 与前镜 end={prev_end} 不连续")
        if s.get("duration_ms") != s.get("end_ms", 0) - s.get("start_ms", 0):
            errors.append(f"镜{sid} duration_ms 与起止不一致")
        prev_end = s.get("end_ms", prev_end)
    # 与 timeline.json 对账：镜数/总时长一致（G1 状态一致性防坑）
    tl_path = base / cfg["timeline"]
    if tl_path.exists():
        tl = json.loads(tl_path.read_text(encoding="utf-8"))
        if len(tl.get("scenes", [])) != len(shots):
            errors.append(f"timeline 镜数 {len(tl.get('scenes', []))} != episode.json {len(shots)}")
        if tl.get("total_duration_ms") != prev_end:
            errors.append(f"timeline 总时长 {tl.get('total_duration_ms')} != 镜头表末端 {prev_end}")
        cfg["_timeline"] = tl
    for name, spec in cfg["aspects"].items():
        for k in ("w", "h", "output"):
            if k not in spec:
                errors.append(f"aspect {name} 缺 {k}")
    if errors:
        raise ConfigError("配置校验失败：\n  - " + "\n  - ".join(errors))
    return warnings
