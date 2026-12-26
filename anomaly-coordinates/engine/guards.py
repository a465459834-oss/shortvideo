"""防坑守卫：第一季 38 条 bug 的规则内建（见 render_v2/qa/08-阿码-第一季bug清单.md）。

铁律（G2 假通过治理）：任何检查测不出来 = FAIL，严禁兜底默认值冒充实测。
通过必须附实测值（帧数 / LUFS / Peak），口头通过无效。
"""
import json
import re
import subprocess
from pathlib import Path

# C3/B7：字幕禁用词（同音纠偏字不得进硬字幕）+ 繁体样本
FORBIDDEN_SUB_TERMS = ["帝确", "地确", "陆确", "洋确", "岩确", "帝窍", "洋窍",
                       "陆窍", "岩窍", "莫货", "岩心", "取心", "读心"]
TRADITIONAL_SAMPLE = "這裡們國時點開關門問題實麼"


class GuardFail(Exception):
    pass


def static_scan(js_paths, srt_path=None) -> list:
    """渲染前静态扫描，返回检查记录 [{name,status,measured}]。"""
    checks = []
    src = ""
    for p in js_paths:
        src += Path(p).read_text(encoding="utf-8", errors="ignore") + "\n"
    # D7 抖帧：seek 内逐帧 jumpTo 零容忍；地图 jumpTo 为第一季标准动作，
    # 前提是每帧 __WAIT_TILES__ 等瓦片（S02E01 补地图模式，2026-12-25）
    n = len(re.findall(r"\.jumpTo\s*\(", src))
    map_ok = n > 0 and "__WAIT_TILES__" in src and "areTilesLoaded" in src
    checks.append({"name": "D7 无逐帧 jumpTo 抖帧（地图 jumpTo 须等瓦片）",
                   "status": "PASS" if n == 0 or map_ok else "FAIL",
                   "measured": {"jumpTo_calls": n, "map_wait_tiles": map_ok}})
    # D7 瓦片淡入抖动：用了 MapLibre 必须 raster-fade-duration:0
    if "maplibre" in src.lower() or "mapboxgl" in src.lower():
        ok = bool(re.search(r"raster-fade-duration['\"]?\s*[:=]\s*0", src))
        checks.append({"name": "D7 raster-fade-duration=0", "status": "PASS" if ok else "FAIL",
                       "measured": {"found": ok}})
    # E1/E3 安全区常量必须存在（实测帧数在渲染后由 Domino-Gate 给）
    ok = "SAFE" in src
    checks.append({"name": "E1 安全区 SAFE 常量存在", "status": "PASS" if ok else "FAIL",
                   "measured": {"found": ok}})
    if srt_path:
        text = Path(srt_path).read_text(encoding="utf-8", errors="ignore")
        lines = [ln.strip() for ln in text.splitlines()
                 if ln.strip() and not ln.strip().isdigit() and "-->" not in ln]
        bad_terms = [t for t in FORBIDDEN_SUB_TERMS if t in text]
        trad = [c for c in TRADITIONAL_SAMPLE if c in text]
        long_lines = [ln for ln in lines if len(ln) > 16]
        punct_only = [ln for ln in lines if re.fullmatch(r"[，。！？、；：…—·,.!?]+", ln)]
        checks.append({"name": "C3/B7 字幕无禁用词/繁体",
                       "status": "PASS" if not bad_terms and not trad else "FAIL",
                       "measured": {"forbidden": bad_terms, "traditional": trad}})
        checks.append({"name": "C1 字幕单行≤16字且无孤立标点",
                       "status": "PASS" if not long_lines and not punct_only else "FAIL",
                       "measured": {"lines": len(lines), "overlong": long_lines,
                                    "punct_only": punct_only}})
    return checks


def measure_loudness(ffmpeg: str, media: Path) -> dict:
    """ebur128 实测响度。解析失败抛 GuardFail——严禁兜底 -14.0（G2）。"""
    r = subprocess.run([ffmpeg, "-i", str(media), "-af", "ebur128=peak=true",
                        "-f", "null", "-"], capture_output=True, text=True)
    tail = r.stderr[-4000:]
    mi = re.search(r"I:\s*(-?\d+\.\d+)\s*LUFS", tail)
    mp = re.search(r"Peak:\s*(-?\d+\.\d+)\s*dBFS", tail)
    if not mi or not mp:
        raise GuardFail(f"响度解析失败（{media}），按 G2 判 FAIL，不兜底")
    return {"integrated_lufs": float(mi.group(1)), "peak_dbfs": float(mp.group(1))}


def loudness_check(ffmpeg: str, media: Path, target: dict) -> dict:
    m = measure_loudness(ffmpeg, media)
    ok = abs(m["integrated_lufs"] - target["integrated_lufs"]) <= 1.0 and \
        m["peak_dbfs"] <= target["true_peak_dbtp"] + 0.3
    return {"name": "B8/G2 响度实测", "status": "PASS" if ok else "FAIL",
            "measured": {**m, "target": target}}


def domino_gate_check(repo_root: Path, slug: str, video: Path, profile: str, theme: str = "bright") -> dict:
    """E1 安全区逐帧实测走 Domino-Gate；跑不了 = FAIL，不假通过。"""
    gate = repo_root / "domino_gate.py"
    if not gate.exists():
        return {"name": "E1 Domino-Gate 安全区实测", "status": "FAIL",
                "measured": {"error": f"找不到 {gate}"}}
    r = subprocess.run(["python", str(gate), "--episode", slug, "--mode", "STRICT",
                        "--profile", profile, "--theme", theme or "bright", "--video", str(video)],
                       capture_output=True, text=True, cwd=str(repo_root))
    return {"name": "E1 Domino-Gate 安全区实测",
            "status": "PASS" if r.returncode == 0 else "FAIL",
            "measured": {"returncode": r.returncode,
                         "tail": (r.stdout + r.stderr)[-1500:]}}


def write_qa_report(path: Path, checks: list) -> dict:
    """汇总：全部 PASS 且每条都有 measured 实测值才算 PASS（G1/G2）。"""
    for c in checks:
        if not c.get("measured"):
            c["status"] = "FAIL"
            c["measured"] = {"error": "无实测值，假通过治理判 FAIL"}
    overall = "PASS" if checks and all(c["status"] == "PASS" for c in checks) else "FAIL"
    report = {"overall": overall, "checks": checks}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
