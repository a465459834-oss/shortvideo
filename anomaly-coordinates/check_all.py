"""临时静态校验脚本（跑完即删）：语法 / 字幕结构 / 违禁词 / JS 语法。"""
import ast
import json
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).parent
fail = []

# 1) Python 语法
py = ROOT / "scripts" / "10_assemble_ep04_azorian.py"
ast.parse(py.read_text(encoding="utf-8"))
print("[OK] python ast:", py.name, py.read_text(encoding="utf-8").count("\n") + 1, "lines")

# 2) SRT 结构
srt = (ROOT / "03_episodes/ep04_project_azorian/subtitles_v2.srt").read_text(encoding="utf-8-sig")
blocks = [b for b in re.split(r"\r?\n\r?\n", srt.strip()) if b.strip()]


def ts(s):
    h, m, rest = s.split(":")
    sec, ms = rest.split(",")
    return int(h) * 3600000 + int(m) * 60000 + int(sec) * 1000 + int(ms)


prev_end = -1
for i, b in enumerate(blocks, 1):
    lines = b.splitlines()
    if int(lines[0]) != i:
        fail.append(f"SRT 序号错位 @block{i}: {lines[0]}")
    a, c = [x.strip() for x in lines[1].split("-->")]
    t0, t1 = ts(a), ts(c)
    if t1 <= t0:
        fail.append(f"SRT 时间倒挂 @{i}: {lines[1]}")
    if t0 < prev_end - 1:
        fail.append(f"SRT 重叠 @{i}: {lines[1]} < prev {prev_end}")
    prev_end = t1
    if len(lines) < 3 or not lines[2].strip():
        fail.append(f"SRT 空文案 @{i}")
print("[OK] srt:", len(blocks), "cues, last end =", f"{prev_end/1000:.3f}s")

# 3) 违禁词
bad = ["EP.05", "EP05", "肉馅", "MINCEMEAT", "Mincemeat", "即击", "结艇身", "截艇身"]
targets = [
    "03_episodes/ep04_project_azorian/storyboard.json",
    "03_episodes/ep04_project_azorian/subtitles_v2.srt",
    "data/episodes/ep04_project_azorian/pearl_harbor_outro_plan.json",
]
for rel in targets:
    txt = (ROOT / rel).read_text(encoding="utf-8-sig")
    for w in bad:
        if w in txt:
            fail.append(f"违禁词 {w} 仍在 {rel}")
print("[OK] 违禁词扫描:", len(targets), "个文件")

# 4) storyboard / plan 关键点
sb = json.loads((ROOT / "03_episodes/ep04_project_azorian/storyboard.json").read_text(encoding="utf-8-sig"))
s07 = [s for s in sb["scenes"] if s["id"] == "S07_SERIES_OUTRO"][0]
if s07["source"] != "renderer/map_3d_cinema.html":
    fail.append("S07 source 不是 map_3d_cinema.html")
if "下期见" not in s07["text"]:
    fail.append("S07 文案缺结语")
for sid in ("S03_K129_CUTAWAY", "S06_GLOMAR_RESPONSE", "S07_SERIES_OUTRO"):
    sc = [s for s in sb["scenes"] if s["id"] == sid][0]
    if not sc.get("force_tts"):
        fail.append(f"{sid} 缺 force_tts")
if "38英尺" not in [s for s in sb["scenes"] if s["id"] == "S06_GLOMAR_RESPONSE"][0]["text"]:
    fail.append("S06 文案不是 38英尺")
print("[OK] storyboard 关键点")

# 5) JS 语法（抽出 <script type="module"> 交给 node --check）
node = shutil.which("node")
for rel in ("data/episodes/ep04_project_azorian/sim_k129_museum.html",
            "renderer/map_3d_cinema.html"):
    html = (ROOT / rel).read_text(encoding="utf-8")
    mods = re.findall(r'<script type="module">(.*?)</script>', html, re.S)
    plain = [m for m in re.findall(r"<script>(.*?)</script>", html, re.S) if len(m.strip()) > 200]
    mods += plain
    print(f"[..] {rel}: {len(mods)} script(s) ({len(plain)} classic)")
    if not node:
        print("[SKIP] 没有 node，跳过 JS 语法检查")
        continue
    for i, src in enumerate(mods):
        tmp = ROOT / f"_tmp_check_{i}.mjs"
        tmp.write_text(src, encoding="utf-8")
        r = subprocess.run([node, "--check", str(tmp)], capture_output=True, text=True)
        if r.returncode != 0:
            fail.append(f"JS 语法错误 {rel} #{i}:\n{r.stderr[:1200]}")
        tmp.unlink(missing_ok=True)

print()
if fail:
    print("FAILED:")
    for f in fail:
        print(" -", f)
    sys.exit(1)
print("ALL CHECKS PASSED")
