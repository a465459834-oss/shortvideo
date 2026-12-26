"""引擎 stub 测试：云端无 Playwright/Chromium，验配置/守卫/舞台生成逻辑。
运行：cd anomaly-coordinates && python -m pytest engine/tests -q
  或：python -m engine.tests.test_engine
"""
import copy
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from engine import guards, pipeline          # noqa: E402
from engine.config import ConfigError, load_episode, load_registry, validate  # noqa: E402


def test_s02e01_config_valid():
    cfg = load_episode("s02_ep01")
    assert len(cfg["shots"]) == 32
    assert cfg["_timeline"]["total_duration_ms"] == 178050


def test_registry_covers_all_shots():
    cfg, reg = load_episode("s02_ep01"), load_registry()
    assert all(s["component"] in reg["components"] for s in cfg["shots"])


def test_bad_component_rejected():
    cfg = copy.deepcopy(load_episode("s02_ep01"))
    cfg["shots"][0]["component"] = "no_such_component"
    try:
        validate(cfg)
        raise AssertionError("应抛 ConfigError")
    except ConfigError:
        pass


def test_timeline_gap_rejected():
    cfg = copy.deepcopy(load_episode("s02_ep01"))
    cfg["shots"][3]["start_ms"] += 100
    try:
        validate(cfg)
        raise AssertionError("应抛 ConfigError")
    except ConfigError:
        pass


def test_static_scan_catches_jumpto_and_bad_subtitle():
    with tempfile.TemporaryDirectory() as d:
        js = Path(d) / "x.js"
        js.write_text("function seek(t){ map.jumpTo({center:[0,0]}); } var SAFE={};",
                      encoding="utf-8")
        srt = Path(d) / "x.srt"
        srt.write_text("1\n00:00:00,000 --> 00:00:01,000\n钻穿帝确\n\n"
                       "2\n00:00:01,000 --> 00:00:02,000\n，\n", encoding="utf-8")
        checks = guards.static_scan([js], srt)
        by_name = {c["name"]: c["status"] for c in checks}
        assert by_name["D7 无逐帧 jumpTo 抖帧（地图 jumpTo 须等瓦片）"] == "FAIL"
        assert by_name["C3/B7 字幕无禁用词/繁体"] == "FAIL"
        assert by_name["C1 字幕单行≤16字且无孤立标点"] == "FAIL"


def test_real_assets_pass_static_scan():
    cfg = load_episode("s02_ep01")
    checks = guards.static_scan(
        [Path(__file__).parents[1] / "components" / "scene_kit.js"],
        Path(cfg["_dir"]) / cfg["subtitles"])
    assert all(c["status"] == "PASS" for c in checks), checks


def test_loudness_parse_failure_is_fail_not_fallback():
    # G2：测不出来必须 FAIL，严禁兜底 -14.0
    try:
        guards.measure_loudness("ffmpeg", Path("/nonexistent.mp4"))
        raise AssertionError("应抛 GuardFail")
    except guards.GuardFail:
        pass


def test_qa_report_requires_measured_values():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "qa.json"
        rep = guards.write_qa_report(p, [{"name": "x", "status": "PASS", "measured": None}])
        assert rep["overall"] == "FAIL"
        rep = guards.write_qa_report(p, [{"name": "x", "status": "PASS",
                                          "measured": {"frames": 0}}])
        assert rep["overall"] == "PASS"


def test_prepare_stage_generates_shots_from_episode_json():
    cfg = load_episode("s02_ep01")
    with tempfile.TemporaryDirectory() as d:
        stage = pipeline.prepare_stage(cfg, Path(d))
        shots_js = (stage / "shots.js").read_text(encoding="utf-8")
        assert '"1-1"' in shots_js and '"crack"' in shots_js
        assert (stage / "scene.html").exists() and (stage / "scene_kit.js").exists()


def test_domino_gate_ep12_v5_no_false_trailer_and_bright_default():
    repo_root = Path(__file__).resolve().parents[3]
    sys.path.insert(0, str(repo_root))
    import domino_gate as dg

    # 1. Default theme unified to bright
    qa_cfg = dg.load_qa_config()
    assert qa_cfg["themes"]["default"] == "bright"
    assert "bright" in qa_cfg["themes"]["allowed"]

    # 2. EP12 v5 stance ending must NOT trigger Y-OUTRO-TRAILER
    ep12_dir = repo_root / "anomaly-coordinates" / "data" / "episodes" / "ep12_aral_sea"
    reds, yellows, _ = dg.stage1_script_checks(ep12_dir, None, qa_cfg)
    assert not any(r["rule_id"] == "Y-OUTRO-TRAILER" for r in reds + yellows), (reds, yellows)

    # 3. Real >5s next-episode trailer after question MUST trigger Y-OUTRO-TRAILER red (BLOCKED)
    with tempfile.TemporaryDirectory() as d:
        fake_ep = Path(d)
        sc = fake_ep / "script.md"
        sc.write_text(
            "这闸门，你关还是不关？保眼前饭碗，还是保未来这片海？评论区站个队。"
            "下一份卷宗，开启第二季：俄罗斯科拉半岛，世界最深科学钻井，人类垂直钻入地下一万两千米却遭遇高温封井。",
            encoding="utf-8",
        )
        reds2, _, _ = dg.stage1_script_checks(fake_ep, sc, qa_cfg)
        assert any(r["rule_id"] == "Y-OUTRO-TRAILER" for r in reds2), reds2
        status, _, _ = dg.evaluate_gate_status(reds2, [], [], "", media_checked=True)
        assert status == "BLOCKED"


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print(f"PASS {fn.__name__}")
    print(f"{len(fns)}/{len(fns)} passed")
