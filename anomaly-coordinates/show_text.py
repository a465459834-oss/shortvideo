import json, pathlib, re
R = pathlib.Path(".")
sb = json.loads((R / "03_episodes/ep04_project_azorian/storyboard.json").read_text(encoding="utf-8-sig"))
for s in sb["scenes"]:
    print(f"--- {s['id']}  dur={s.get('duration')}  hud_sub={s.get('hud_sub')!r}")
    print("    text:", s["text"].replace("\n", " ⏎ "))
srt = (R / "03_episodes/ep04_project_azorian/subtitles_v2.srt").read_text(encoding="utf-8-sig")
for b in re.split(r"\r?\n\r?\n", srt.strip()):
    ls = b.splitlines()
    print(ls[0], ls[1], "|", " / ".join(ls[2:]))
