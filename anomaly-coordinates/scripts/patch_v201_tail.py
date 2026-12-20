from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EPS = [
    "s02_ep03_deep_sea_drilling",
    "s02_ep04_channel_tunnel",
    "s02_ep05_seikan_tunnel",
    "s02_ep06_tokyo_bay_aqua_line",
    "s02_ep07_three_gorges_dam",
    "s02_ep08_itapu_dam",
]

OLD_TOT = '    total_sec = timeline["total_duration_ms"] / 1000.0'
NEW_TOT = '    total_sec = (timeline.get("last_vo_end_ms", timeline["total_duration_ms"] - 500) + 500) / 1000.0'

OLD_CA = '            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",'
NEW_CA = (
    '            "-af", f"afade=t=out:st={max(0.1, total_sec - 0.45):.3f}:d=0.45",\n'
    '            "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",'
)

for ep in EPS:
    p = ROOT / "data" / "episodes" / ep / "render_phase_b.py"
    txt = p.read_text(encoding="utf-8")
    changed = False
    if OLD_TOT in txt:
        txt = txt.replace(OLD_TOT, NEW_TOT, 1)
        changed = True
    elif NEW_TOT not in txt:
        raise RuntimeError(f"Could not find total_sec line in {p}")
    if "afade=t=out" not in txt:
        if OLD_CA not in txt:
            raise RuntimeError(f"Could not find -c:a line in {p}")
        txt = txt.replace(OLD_CA, NEW_CA, 1)
        changed = True
    if changed:
        p.write_text(txt, encoding="utf-8")
        print(f"[PATCHED] {ep}/render_phase_b.py")
    else:
        print(f"[ALREADY OK] {ep}/render_phase_b.py")
