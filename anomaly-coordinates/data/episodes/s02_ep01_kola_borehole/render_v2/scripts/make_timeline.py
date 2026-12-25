#!/usr/bin/env python3
"""由 SRT 生成 timeline.json（句级字幕 cue + 32 镜场景时间轴）。

场景起止以 SRT cue 为锚：scene.start = 首 cue.start（首镜强制 0），
scene.end = 下一镜 start，末镜 end = 音轨总时长。气口间隙归前一镜，
保证画面连续、无黑帧。重跑本脚本可从 subtitles.srt 重新生成 timeline.json。
"""
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRT = ROOT / "audio" / "subtitles.srt"
AUDIO = ROOT / "audio" / "s02e01_narration_v2.2.mp3"
OUT = ROOT / "timeline.json"

# (镜号, 段, 首cue序号, 末cue序号, 场景类型, 画面标题)
SHOTS = [
    ("1-1", 1, 1, 1, "crack", "地狱之门？"),
    ("1-2", 1, 2, 2, "negation", "不。"),
    ("1-3", 1, 3, 4, "dive", "垂直钻了 12,262 米"),
    ("1-4", 1, 5, 8, "flow", "岩石自己，开始流动"),
    ("2-1", 2, 9, 9, "map", "科拉半岛 · 69.38, 30.64"),
    ("2-2", 2, 10, 11, "rig", "不是钻头不够硬"),
    ("2-3", 2, 12, 14, "strata_curve", "岩石不按教科书长"),
    ("3-1", 3, 15, 18, "map_rig", "1970.05.24 · SG-3 开钻"),
    ("3-2", 3, 19, 19, "scale", "最初目标 7,000 米"),
    ("3-3", 3, 20, 22, "rig_upgrade", "目标抬到 15,000 米"),
    ("3-4", 3, 23, 23, "crust", "誓要钻穿大陆地壳"),
    ("3-5", 3, 24, 26, "strata_predict", "预测：花岗岩 → 玄武岩"),
    ("3-6", 3, 27, 29, "strata_cross", "全是花岗岩，没有玄武岩"),
    ("3-7", 3, 30, 30, "lattice", "高压让花岗岩变了性"),
    ("3-8", 3, 31, 32, "fossil", "6 公里 · 远古微体化石"),
    ("3-9", 3, 33, 34, "mud", "泥浆沸腾 · 异常氢气 H₂"),
    ("4-1", 4, 35, 38, "temp_curve", "温度涨得不讲道理"),
    ("4-2", 4, 39, 40, "cost", "每钻一米，账单厚一分"),
    ("5-1", 5, 41, 42, "stairs1", "1979 · 9,583 米 世界第一"),
    ("5-2", 5, 43, 44, "stairs2", "12,262 米 垂深纪录"),
    ("5-3", 5, 45, 48, "dual_curve", "11,882 米 · 180℃"),
    ("5-4", 5, 49, 51, "compare_bars", "德国 KTB 9,101 米 · >260℃"),
    ("5-5", 5, 52, 53, "gradient", "更深未必更热"),
    ("5-6", 5, 54, 56, "flow_close", "井壁回弹合拢"),
    ("5-7", 5, 57, 58, "break", "1984 / 1990 两次断钻"),
    ("5-8", 5, 59, 61, "peak", "输给的不是硬度，是岩石自己会流动"),
    ("5-9", 5, 62, 64, "seal", "1992 停工 · 1994 封存"),
    ("6-1", 6, 65, 68, "horizontal", "卡塔尔 12,289 米 · 垂深 1,387 米"),
    ("6-2", 6, 69, 70, "vertical_record", "垂直深钻 无人超越"),
    ("6-3", 6, 71, 73, "earth_arc", "只划破地壳约三分之一（示意）"),
    ("6-4", 6, 74, 75, "split_space", "飞进星际空间 / 凿不穿脚下岩石"),
    ("7-1", 7, 76, 80, "choice", "继续钻，还是封存止损？"),
]


def parse_srt(path: Path):
    text = path.read_text(encoding="utf-8-sig")
    cues = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if len(lines) < 3:
            continue
        m = re.match(r"(\d+):(\d+):(\d+),(\d+)\s*-->\s*(\d+):(\d+):(\d+),(\d+)", lines[1])
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        start = ((g[0] * 60 + g[1]) * 60 + g[2]) * 1000 + g[3]
        end = ((g[4] * 60 + g[5]) * 60 + g[6]) * 1000 + g[7]
        cues.append({"index": int(lines[0]), "start_ms": start, "end_ms": end,
                     "text": " ".join(lines[2:])})
    return cues


def audio_duration_ms(path: Path) -> int:
    try:
        import imageio_ffmpeg
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        ffmpeg = "ffmpeg"
    r = subprocess.run([ffmpeg, "-i", str(path)], capture_output=True, text=True)
    for line in r.stderr.splitlines():
        if "Duration:" in line:
            tok = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = tok.split(":")
            return int(round((int(h) * 3600 + int(m) * 60 + float(s)) * 1000))
    raise RuntimeError(f"无法探测音轨时长: {path}")


def main():
    cues = parse_srt(SRT)
    if len(cues) != 80:
        print(f"[WARN] SRT cue 数={len(cues)}，预期 80，请核对字幕版本", file=sys.stderr)
    total_ms = audio_duration_ms(AUDIO)
    by_index = {c["index"]: c for c in cues}
    scenes = []
    for i, (sid, seg, c0, c1, stype, title) in enumerate(SHOTS):
        start = 0 if i == 0 else by_index[c0]["start_ms"]
        if i + 1 < len(SHOTS):
            end = by_index[SHOTS[i + 1][2]]["start_ms"]
        else:
            end = total_ms
        scenes.append({
            "id": sid, "segment": seg, "type": stype, "title": title,
            "cue_from": c0, "cue_to": c1,
            "start_ms": start, "end_ms": end, "duration_ms": end - start,
            "html": f"scenes/scene.html?shot={sid}",
            "narration": "".join(by_index[k]["text"] for k in range(c0, c1 + 1)),
        })
    timeline = {
        "episode": "s02_ep01_kola_borehole",
        "title": "科拉超深钻孔",
        "audio": "audio/s02e01_narration_v2.2.mp3",
        "subtitles": "audio/subtitles.srt",
        "fps": 60,
        "total_duration_ms": total_ms,
        "voice": "东方浩然 2.0 (zh_male_dongfanghaoran_uranus_bigtts)",
        "loudness_target": {"integrated_lufs": -14.0, "true_peak_dbtp": -1.0},
        "cues": cues,
        "scenes": scenes,
    }
    OUT.write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[OK] timeline.json: {len(cues)} cues, {len(scenes)} scenes, total {total_ms/1000:.3f}s")
    for sc in scenes:
        print(f"  {sc['id']:>4} {sc['start_ms']/1000:7.3f}-{sc['end_ms']/1000:7.3f}s "
              f"({sc['duration_ms']/1000:5.2f}s) {sc['type']}")


if __name__ == "__main__":
    main()
