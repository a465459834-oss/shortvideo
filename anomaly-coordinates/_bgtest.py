"""临时诊断：验证 oneshot 底片的 setpts 方向（只输出 null，不写文件）。"""
import re
import shutil
import subprocess
from pathlib import Path

FF = r"D:\vscode\gemini project\shortvideo\tools\ffmpeg\ffmpeg.exe"
SRC = "data/episodes/ep04_project_azorian/glomar_ship_bg.mp4"

print("ffmpeg:", FF, Path(FF).exists())
p = subprocess.run([FF, "-hide_banner", "-i", SRC], capture_output=True, text=True)
print("--- src header ---")
for line in p.stderr.splitlines():
    if "Duration" in line or "Stream" in line:
        print("   ", line.strip())


def run(setpts: str) -> None:
    vf = f"setpts={setpts},scale=120:214,minterpolate=fps=24:mi_mode=blend,fps=60"
    r = subprocess.run([FF, "-hide_banner", "-nostats", "-i", SRC, "-an", "-vf", vf,
                        "-t", "11.883", "-f", "null", "-"],
                       capture_output=True, text=True)
    times = re.findall(r"time=(\d+:\d+:\d+\.\d+)", r.stderr)
    print(f"--- {setpts} --- rc={r.returncode} last_time={times[-1] if times else 'n/a'}")
    tail = [l for l in r.stderr.splitlines() if "frame=" in l or "Error" in l or "error" in l]
    for line in tail[-3:]:
        print("   ", line.strip()[:200])


run("PTS/2.9697")   # 现状
run("PTS*2.9697")   # 候选修复
