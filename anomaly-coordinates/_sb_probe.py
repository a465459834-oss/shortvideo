# -*- coding: utf-8 -*-
"""临时探针：打印 storyboard 的 S03/S07 结构（含 view/camera 参数），供核对远景取景。"""
import json
import io

d = json.load(io.open("03_episodes/ep04_project_azorian/storyboard.json", encoding="utf-8-sig"))
print("top keys:", list(d))
for k, v in d.items():
    if isinstance(v, list) and v and isinstance(v[0], dict):
        print("\nlist key:", k, "len:", len(v))
        print("  item keys:", list(v[0]))
        for it in v:
            sid = it.get("id") or it.get("scene_id") or it.get("name")
            print("  -", sid, "| keys:", list(it))
        break
