#!/usr/bin/env python3
"""
Build unified v205 gold-standard storyboards & HTML scenes for EP.04, EP.05, EP.06, EP.08:
  - Focused 16-17 scene documentary narrative (~3:00 at rate=+0%, natural pauses)
  - Smooth causal bridge transition into the next episode (ZERO abrupt outro jumps)
  - Bold cartographic geo labels (kit.drawGeoLabel) on all live satellite shots
  - Always-visible crisp elements (0.85+) + voice-synced pulse highlights (t1/t2/t3)
  - Auto-fit HUD cards (via upgraded map_v5_kit.js) + BlueprintFX engineering cutaways
"""
import json
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "data" / "episodes"
OVERRIDES = {"地壳": "帝确", "陆壳": "陆确", "洋壳": "洋确", "岩壳": "岩确", "岩芯": "岩心", "取芯": "取心"}

TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=1080, height=1920, initial-scale=1.0" />
  <title>__EPTAG__ __SID__</title>
  <link href="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css" rel="stylesheet" />
  <script src="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js"></script>
  <script src="/shared/map_v5_kit.js"></script>
  <script src="/shared/blueprint_fx.js"></script>
</head>
<body>
  <script>
    (function () {
      const { COLORS, EASE, clamp, lerp } = window.MAP_V5;
      const W = 1080, H = 608;
      const SANS = "'Microsoft YaHei', sans-serif";
      const MONO = "'Consolas', monospace";
__CONSTS__
      window.MAP_V5.initTacticalScene({
        chapters: __CHAPTERS__,
        chapterIdx: __CH__,
        epTag: "__EPTAG__",
        epSub: "__EPSUB__",
        motion: "__MOTION__",
        defaultLen: 9.5,
        noWrap: true,
        stages: __STAGES__,
        draw(t, { ctx, kit, qs, map, PAGE_LEN }) {
          const T1 = Number(qs.get("t1")) || 1.5;
          const T2 = Number(qs.get("t2")) || 4.2;
          const T3 = Number(qs.get("t3")) || 6.8;
          const pulse = 0.68 + 0.32 * Math.sin(t * 9.0);
__BODY__
        },
      });
    })();
  </script>
</body>
</html>
"""


def write_episode(ep_id, ep_num, title, ep_tag, ep_sub, chapters, req_terms, consts, rows, htmls):
    assert len(rows) == len(htmls), f"{ep_id}: rows={len(rows)} != htmls={len(htmls)}"
    ep_dir = BASE / ep_id
    scenes_json = []
    for idx, (sid, code, ch, disp, tts, tr) in enumerate(rows):
        is_last = (idx == len(rows) - 1)
        next_ch = rows[idx + 1][2] if not is_last else ch
        tp = 500 if is_last else (420 if next_ch != ch else 260)
        scenes_json.append({
            "id": sid, "code": code, "chapter": ch,
            "voice_lead_ms": 80 if idx == 0 else 0, "tail_pause_ms": tp,
            "parts": [{"part_id": f"{sid}_P1", "rate": "+0%", "display_phrased": disp, "tts_sentence": tts}],
            "triggers": tr,
        })
    sb = {
        "episode_id": ep_id, "season": 2, "episode_number": ep_num, "title": title,
        "chapters": chapters, "pronunciation_overrides": OVERRIDES, "scenes": scenes_json,
    }
    (ep_dir / "storyboard_v4.json").write_text(json.dumps(sb, ensure_ascii=False, indent=2), encoding="utf-8")

    rb_path = ep_dir / "render_phase_b.py"
    rb_txt = rb_path.read_text(encoding="utf-8")
    rb_txt = re.sub(r"REQUIRED_SUB_TERMS\s*=\s*\[[^\]]+\]", f"REQUIRED_SUB_TERMS = {json.dumps(req_terms, ensure_ascii=False)}", rb_txt, count=1)
    rb_path.write_text(rb_txt, encoding="utf-8")

    for old in ep_dir.glob("map_v5_s*.html"):
        old.unlink()
    ch_js = json.dumps(chapters, ensure_ascii=False)
    for idx, (ch_idx, motion, stages, body) in enumerate(htmls, 1):
        sid = f"S{idx:02d}"
        html = (
            TEMPLATE
            .replace("__EPTAG__", ep_tag).replace("__SID__", sid)
            .replace("__CONSTS__", consts).replace("__CHAPTERS__", ch_js)
            .replace("__CH__", str(ch_idx)).replace("__EPSUB__", ep_sub)
            .replace("__MOTION__", motion).replace("__STAGES__", stages).replace("__BODY__", body)
        )
        (ep_dir / f"map_v5_{sid.lower()}.html").write_text(html, encoding="utf-8")
    print(f"[OK] {ep_id}: {len(rows)} focused v205 scenes written!")


# ==============================================================================
# EP.04: Channel Tunnel (17 scenes, ~3:02)
# ==============================================================================
EP04_CONSTS = """
      const UK_SH=[1.26,51.11], FR_SH=[1.76,50.94], MID=[1.51,51.025],
            LON=[-0.12,51.51], PAR=[2.35,48.86], SEIKAN=[140.33,41.32];
      const UK_POLY=[[0.65,51.35],[1.42,51.38],[1.45,51.14],[1.10,51.02],[0.88,50.90],[0.55,50.92]];
      const FR_POLY=[[1.62,50.96],[2.35,51.05],[2.42,50.62],[1.58,50.62],[1.55,50.85]];
      const CH_FLOW=[[1.10,50.72],[1.38,50.92],[1.62,51.10],[1.92,51.28]];
      function drawStraitLabels(ctx, kit, map, t) {
        kit.drawTerritoryOutline(UK_POLY, COLORS.oceanBlue, { fillAlpha: 0.12 });
        kit.drawTerritoryOutline(FR_POLY, COLORS.gold, { fillAlpha: 0.12 });
        kit.drawRiverFlow(CH_FLOW, COLORS.cyan, t || 0, { width: 4, arrows: 4, speed: 0.22 });
        const pU = map.project([0.92, 51.15]), pF = map.project([2.06, 50.80]), pS = map.project([1.44, 50.84]);
        kit.drawGeoLabel(pU.x, pU.y, "英 国", "UNITED KINGDOM", { size: 34, accent: COLORS.oceanBlue, alpha: 0.95 });
        kit.drawGeoLabel(pF.x, pF.y, "法 国", "FRANCE", { size: 34, accent: COLORS.gold, alpha: 0.95 });
        kit.drawGeoLabel(pS.x, pS.y, "英吉利海峡", "ENGLISH CHANNEL", { isWater: true, size: 26, angle: -0.34, alpha: 0.92 });
      }
"""
EP04_ROWS = [
    ("S01", "S01_HOOK_30CM", "01 盲挖奇迹",
     "从英法两岸海底盲挖几十公里，在漆黑海床正中会合，|水平只差30厘米，垂直仅仅相差8厘米！",
     "从英法两岸海底盲挖几十公里，在漆黑海床正中会合，水平只差三十厘米，垂直仅仅相差八厘米！", {"t1": "英法", "t2": "30厘米"}),
    ("S02", "S02_TWO_SHORES", "01 盲挖奇迹",
     "西侧英国莎士比亚崖，东侧法国桑加特，|中间隔着最窄三十多公里、全球最繁忙的英吉利海峡。",
     "西侧英国莎士比亚崖，东侧法国桑加特，中间隔着最窄三十多公里、全球最繁忙的英吉利海峡。", {"t1": "莎士比亚崖", "t2": "桑加特"}),
    ("S03", "S03_11_TBMS", "01 盲挖奇迹",
     "1988年全面动工，11台巨型盾构机从两岸齐发：|全长50.46公里，其中37.9公里深埋海底45到75米！",
     "一九八八年全面动工，十一台巨型盾构机从两岸齐发：全长五十点四六公里，其中三十七点九公里，深埋海底四十五到七十五米！", {"t1": "11台", "t2": "50.46公里"}),
    ("S04", "S04_LASER_GUIDE", "02 导向原理",
     "漆黑海底没有任何卫星信号，怎么保证不挖偏？|工程师先把地面控制网垂准入井，用激光经纬仪射出基准光束！",
     "漆黑海底没有任何卫星信号，怎么保证不挖偏？工程师先把地面控制网垂准入井，用激光经纬仪射出基准光束！", {"t1": "垂准入井", "t2": "激光经纬仪"}),
    ("S05", "S05_JACK_CORRECT", "02 导向原理",
     "盾构尾部的光敏靶实时捕捉毫米级偏航，|液压千斤顶立刻分组调节推力，把刀盘稳稳压回中线！",
     "盾构尾部的光敏靶实时捕捉毫米级偏航，液压千斤顶立刻分组调节推力，把刀盘稳稳压回中线！", {"t1": "光敏靶", "t2": "千斤顶"}),
    ("S06", "S06_THREE_BORES", "02 导向原理",
     "结构采用两主一服三洞并联设计：|两条7.6米铁路主洞，中间夹着一条4.8米中央服务隧道。",
     "结构采用两主一服三洞并联设计：两条七点六米铁路主洞，中间夹着一条四点八米中央服务隧道。", {"t1": "三洞并联", "t2": "服务隧道"}),
    ("S07", "S07_PISTON_RELIEF", "02 导向原理",
     "每375米设横向逃生联络道与活塞风泄压管，|300公里时速高铁冲过时，气压波瞬间泄向相邻洞室！",
     "每三百七十五米，设横向逃生联络道与活塞风泄压管，三百公里时速高铁冲过时，气压波瞬间泄向相邻洞室！", {"t1": "逃生", "t2": "泄压管"}),
    ("S08", "S08_GEOLOGY_SPLIT", "03 岩层暗战",
     "可两岸地质截然不同：英国白垩泥灰岩致密防水，|法国侧却裂隙渗水，断层错位足足高达15米！",
     "可两岸地质截然不同：英国白垩泥灰岩致密防水，法国侧却裂隙渗水，断层错位足足高达十五米！", {"t1": "白垩泥灰岩", "t2": "15米"}),
    ("S09", "S09_EPB_TBM", "03 岩层暗战",
     "法国侧果断换上土压平衡盾构机，|用密闭土舱顶住高压地下水，把破碎岩层一步步稳稳啃过。",
     "法国侧果断换上土压平衡盾构机，用密闭土舱顶住高压地下水，把破碎岩层一步步稳稳啃过。", {"t1": "土压平衡", "t2": "密闭土舱"}),
    ("S10", "S10_SHIP_LANE", "03 岩层暗战",
     "头顶每天上百艘万吨货轮川流不息，|脚下水下75米深处，11台钢铁巨兽日夜轰鸣推进。",
     "头顶每天上百艘万吨货轮川流不息，脚下水下七十五米深处，十一台钢铁巨兽日夜轰鸣推进。", {"t1": "万吨货轮", "t2": "75米"}),
    ("S11", "S11_PILOT_50MM", "04 贯通握手",
     "1990年10月30日，英法服务盾构在海底停机，|一根50毫米细长的导向钻杆，率先钻透最后岩壁！",
     "一九九零年十月三十日，英法服务盾构在海底停机，一根五十毫米细长的导向钻杆，率先钻透最后岩壁！", {"t1": "1990年", "t2": "50毫米"}),
    ("S12", "S12_TOLERANCE", "04 贯通握手",
     "实测水平误差30厘米、垂直8厘米、总长仅差2厘米，|放到50.46公里里不到十万分之一，宛如两根细针相撞！",
     "实测水平误差三十厘米、垂直八厘米、总长仅差两厘米，放到五十点四六公里里不到十万分之一，宛如两根细针相撞！", {"t1": "30厘米", "t2": "十万分之一"}),
    ("S13", "S13_HANDSHAKE", "04 贯通握手",
     "同年12月1日，英法矿工在海底紧紧握手，|分离万年的不列颠岛，从此靠37.9公里海底隧道重连欧洲。",
     "同年十二月一日，英法矿工在海底紧紧握手，分离万年的不列颠岛，从此靠三十七点九公里海底隧道重连欧洲。", {"t1": "握手", "t2": "37.9公里"}),
    ("S14", "S14_COST_WORKERS", "04 贯通握手",
     "1988到1994年，最终造价飙至46.5亿英镑、10名工人殉职，|每一寸毫米级精度，背后都刻着沉重代价。",
     "一九八八到一九九四年，最终造价飙至四十六点五亿英镑、十名工人殉职，每一寸毫米级精度，背后都刻着沉重代价。", {"t1": "46.5亿英镑", "t2": "10名工人"}),
    ("S15", "S15_OPEN_1994", "05 精度典范",
     "1994年5月6日英法首脑在加来剪彩开通，|伦敦与巴黎从此陆路直连，欧洲之星飞驰海峡之下。",
     "一九九四年五月六日，英法首脑在加来剪彩开通，伦敦与巴黎从此陆路直连，欧洲之星飞驰海峡之下。", {"t1": "1994年", "t2": "欧洲之星"}),
    ("S16", "S16_ALIGN_LEGACY", "05 精度典范",
     "英吉利海峡靠相对致密的白垩岩层，把盲挖精度做到了极致，|成为现代海底隧道工程的坐标标杆。",
     "英吉利海峡靠相对致密的白垩岩层，把盲挖精度做到了极致，成为现代海底隧道工程的坐标标杆。", {"t1": "白垩岩层", "t2": "坐标标杆"}),
    ("S17", "S17_OUTRO_SEIKAN", "05 精度典范",
     "可如果把海底隧道修在地震频发、布满破碎断层带的深海下面呢？|下一站日本津轻海峡：看看耗时17年的青函隧道如何杀出血路！",
     "可如果把海底隧道，修在地震频发、布满破碎断层带的深海下面呢？下一站，日本津轻海峡：看看耗时十七年的青函隧道，如何在高压海水倒灌中硬生生杀出一条血路！", {"t1": "津轻海峡", "t2": "青函隧道"}),
]
EP04_HTMLS = [
    (0, "zoomIn", "[{ center: [1.51, 51.02], zoom: 8.4, pitch: 28, bearing: -8 }]", r"""
        drawStraitLabels(ctx, kit, map, t, T1, T2, pulse);
        const pU = map.project(UK_SH), pF = map.project(FR_SH), pM = map.project(MID);
        const u = EASE.power2Out(clamp(t / 3.0, 0, 1));
        ctx.save(); ctx.lineWidth = 5;
        ctx.strokeStyle = COLORS.oceanBlue; ctx.beginPath(); ctx.moveTo(pU.x, pU.y); ctx.lineTo(lerp(pU.x, pM.x, u), lerp(pU.y, pM.y, u)); ctx.stroke();
        ctx.strokeStyle = COLORS.gold; ctx.beginPath(); ctx.moveTo(pF.x, pF.y); ctx.lineTo(lerp(pF.x, pM.x, u), lerp(pF.y, pM.y, u)); ctx.stroke();
        ctx.restore();
        if (u > 0.85) kit.drawTargetPing(pM.x, pM.y, t, 1, 54);
        kit.drawEnclosedCard(500, 54, 404, "贯通奇迹 // BREAKTHROUGH", [
          { text: "水平仅差 30 cm · 垂直仅差 8 cm", color: COLORS.gold },
          { text: "50.46 公里海底双向盲挖精准会合", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    (0, "panRight", "[{ center: [1.51, 51.02], zoom: 8.8, pitch: 24, bearing: 4 }]", r"""
        drawStraitLabels(ctx, kit, map, t, T1, T2, pulse);
        const pU = map.project(UK_SH), pF = map.project(FR_SH);
        kit.drawTargetPing(pU.x, pU.y, t, 1, t >= T1 && t < T2 ? 56 : 40);
        kit.drawTargetPing(pF.x, pF.y, t, 1, t >= T2 ? 56 : 40);
        kit.drawPill(pU.x, pU.y + 34, "英国 · 莎士比亚崖", COLORS.oceanBlue, 1);
        kit.drawPill(pF.x, pF.y - 34, "法国 · 桑加特", COLORS.gold, 1);
        kit.drawEnclosedCard(36, 54, 380, "两岸井口 // ENGLISH CHANNEL", [
          { text: "英吉利海峡最窄处仅约 33 公里", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    (0, "zoomIn", "[{ center: [1.51, 51.02], zoom: 8.6, pitch: 26, bearing: -4 }]", r"""
        drawStraitLabels(ctx, kit, map, t, T1, T2, pulse);
        const pU = map.project(UK_SH), pF = map.project(FR_SH);
        const u = EASE.power2Out(clamp(t / 3.5, 0, 1));
        for (let k = -1; k <= 1; k++) {
          ctx.strokeStyle = k === 0 ? COLORS.gold : COLORS.oceanBlue; ctx.lineWidth = 3;
          ctx.beginPath(); ctx.moveTo(pU.x, pU.y + k * 8); ctx.lineTo(lerp(pU.x, pF.x, u), lerp(pU.y, pF.y, u) + k * 8); ctx.stroke();
        }
        kit.drawEnclosedCard(36, 54, 430, "1988 全面动工 // 11 台盾构机", [
          { text: "全长 50.46 km · 海底段 37.9 km", color: COLORS.gold },
          { text: "深埋海床下 45–75 米双向掘进", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    (1, "zoomIn", "[{ center: [1.51, 51.02], zoom: 9.2, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawTBMGuide(ctx, 48, 176, 856, 334, t, "laser", PAGE_LEN);
        kit.drawEnclosedCard(36, 52, 460, "导向原理 1/2 // 垂准入井 + 激光基准", [
          { text: "① 地面控制网垂准入井 → ② 激光经纬仪射基准线", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    (1, "panRight", "[{ center: [1.51, 51.02], zoom: 9.2, pitch: 22, bearing: 4 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawTBMGuide(ctx, 48, 176, 856, 334, t, "jack", PAGE_LEN);
        kit.drawEnclosedCard(36, 52, 460, "导向原理 2/2 // 千斤顶差动纠偏", [
          { text: "光敏靶检出偏航 → 下排千斤顶加压抬回中线", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (1, "panLeft", "[{ center: [1.51, 51.02], zoom: 9.0, pitch: 22, bearing: -4 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawThreeBores(ctx, 48, 176, 856, 334, t);
        kit.drawEnclosedCard(36, 52, 460, "结构设计 // 两主一服三洞并联", [
          { text: "双 Ø7.6m 铁路主洞 + 中央 Ø4.8m 服务洞", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    (1, "zoomIn", "[{ center: [1.51, 51.02], zoom: 9.0, pitch: 22, bearing: 2 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawThreeBores(ctx, 48, 176, 856, 334, t + 1.5);
        kit.drawEnclosedCard(36, 52, 460, "气动原理 // 活塞风泄压管", [
          { text: "每 375m 设逃生联络道 + 顶部泄压管", color: COLORS.cyan },
          { text: "300km/h 高铁气压波瞬间分流至邻洞", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (2, "panRight", "[{ center: [1.51, 51.02], zoom: 8.8, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawChannelGeology(ctx, 48, 176, 856, 334, t);
        kit.drawEnclosedCard(36, 52, 460, "岩层暗战 1/2 // 两岸冰火两重天", [
          { text: "英国白垩岩致密不渗水 · 法国断层错位 15 米", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    (2, "zoomIn", "[{ center: [1.76, 50.94], zoom: 9.6, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawEPBShield(ctx, 48, 176, 856, 334, t);
        kit.drawEnclosedCard(36, 52, 460, "岩层暗战 2/2 // 土压平衡盾构破局", [
          { text: "密闭土舱 11 bar 内压顶住裂隙水 · 螺旋机带压排渣", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (2, "panLeft", "[{ center: [1.51, 51.02], zoom: 8.8, pitch: 24, bearing: -4 }]", r"""
        drawStraitLabels(ctx, kit, map, t, T1, T2, pulse);
        const pU = map.project(UK_SH), pF = map.project(FR_SH);
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 3; ctx.setLineDash([8, 6]);
        ctx.beginPath(); ctx.moveTo(pU.x, pU.y); ctx.lineTo(pF.x, pF.y); ctx.stroke(); ctx.setLineDash([]);
        kit.drawEnclosedCard(36, 54, 440, "立体航道 // 海下 -75m", [
          { text: "头顶全球最繁忙航道 · 脚下 11 台巨兽掘进", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    (3, "zoomIn", "[{ center: [1.51, 51.02], zoom: 9.4, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        const u = EASE.power2Out(clamp(t / 3.5, 0, 1));
        const bx = 68, by = 196, bw = 816, bh = 276;
        window.BlueprintFX.viewport(ctx, bx, by, bw, bh, "1990.10.30 // 50mm 导向钻杆率先凿穿最后岩壁", "BREAKTHROUGH");
        ctx.fillStyle = "#334155"; ctx.fillRect(bx + 360, by + 56, 96, 180);
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(bx + 60, by + 146); ctx.lineTo(bx + 60 + 680 * u, by + 146); ctx.stroke();
        kit.drawPill(bx + 408, by + 250, "50mm 细长导向钻杆打通英法最后岩壁", COLORS.gold, 1);
        kit.drawEnclosedCard(36, 54, 440, "历史瞬间 // 1990.10.30", [
          { text: "服务盾构停机 · 50mm 导向钻杆率先钻透", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (3, "zoomIn", "[{ center: [1.51, 51.02], zoom: 9.0, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const cx = 480, cy = 340;
        for (const r of [120, 80, 40]) {
          ctx.strokeStyle = "rgba(56,189,248,0.45)"; ctx.lineWidth = 1.6;
          ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke();
        }
        ctx.fillStyle = COLORS.cyan; ctx.beginPath(); ctx.arc(cx, cy, 5, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = COLORS.gold; ctx.beginPath(); ctx.arc(cx + 22, cy - 8, 6, 0, Math.PI * 2); ctx.fill();
        kit.drawPill(cx, cy + 144, "水平 30cm · 垂直 8cm · 总长 -2cm (< 十万分之一)", COLORS.gold, 1);
        kit.drawEnclosedCard(36, 54, 460, "实测精度 // < 1 / 100,000", [
          { text: "宛如足球场两端两根细针在正中相撞", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (3, "zoomIn", "[{ center: [1.51, 51.02], zoom: 8.6, pitch: 26, bearing: 0 }]", r"""
        drawStraitLabels(ctx, kit, map, t, T1, T2, pulse);
        const pU = map.project(UK_SH), pF = map.project(FR_SH), pM = map.project(MID);
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(pU.x, pU.y); ctx.lineTo(pF.x, pF.y); ctx.stroke();
        kit.drawTargetPing(pM.x, pM.y, t, 1, 56);
        kit.drawPill(pM.x, pM.y - 42, "1990.12.01 英法矿工海底握手", COLORS.gold, 1);
        kit.drawEnclosedCard(36, 54, 440, "重连欧陆 // 37.9 KM 海底段", [
          { text: "稳居世界最长连续海底隧道段", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    (3, "panRight", "[{ center: [1.51, 51.02], zoom: 8.8, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const u = EASE.power2Out(clamp(t / 2.8, 0, 1));
        ctx.fillStyle = "rgba(251,191,36,0.82)"; ctx.fillRect(220, 440 - 110 * u, 130, 110 * u);
        ctx.fillStyle = "rgba(239,68,68,0.86)"; ctx.fillRect(520, 440 - 210 * u, 130, 210 * u);
        kit.drawPill(285, 464, "1994 决算：£46.5亿", COLORS.gold, 1);
        kit.drawPill(585, 464, "折合今值：≈£98亿", COLORS.red, 1);
        kit.drawEnclosedCard(36, 54, 440, "贯通代价 // 1988–1994", [
          { text: "最终造价 46.5 亿英镑 · 10 名工人殉职", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    (4, "zoomOut", "[{ center: [1.2, 50.2], zoom: 6.2, pitch: 22, bearing: 0 }]", r"""
        const pUK = map.project([-0.85, 51.45]), pFR = map.project([2.55, 49.45]), pST = map.project([0.35, 50.28]);
        kit.drawGeoLabel(pUK.x, pUK.y, "英 国", "UNITED KINGDOM", { size: 32, accent: COLORS.oceanBlue });
        kit.drawGeoLabel(pFR.x, pFR.y, "法 国", "FRANCE", { size: 32, accent: COLORS.gold });
        kit.drawGeoLabel(pST.x, pST.y, "英吉利海峡", "ENGLISH CHANNEL", { isWater: true, size: 24, angle: -0.22 });
        kit.drawArc(LON, PAR, clamp(t / 2.8, 0, 1), { color: COLORS.gold, width: 4 });
        kit.drawEnclosedCard(36, 54, 440, "1994.05.06 // 正式通车", [
          { text: "伦敦 ↔ 巴黎陆路直连 · 欧洲之星飞驰海底", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (4, "panLeft", "[{ center: [1.51, 51.02], zoom: 8.6, pitch: 24, bearing: 0 }]", r"""
        drawStraitLabels(ctx, kit, map, t);
        const pU = map.project(UK_SH), pF = map.project(FR_SH);
        ctx.save(); ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 5; ctx.shadowColor = COLORS.gold; ctx.shadowBlur = 12;
        ctx.beginPath(); ctx.moveTo(pU.x, pU.y); ctx.lineTo(pF.x, pF.y); ctx.stroke(); ctx.restore();
        const cards = [
          { x: 56,  col: COLORS.cyan, t: "01 // 激光+千斤顶", s: "50km 盲挖误差 ±30cm" },
          { x: 344, col: COLORS.gold, t: "02 // 三洞泄压管",  s: "化解 300km/h 高铁气压" },
          { x: 632, col: COLORS.red,  t: "03 // 土压平衡盾构", s: "硬扛 15m 断层高压水" },
        ];
        const active = t >= 5.2 ? 2 : (t >= 2.6 ? 1 : 0);
        for (let i = 0; i < cards.length; i++) {
          const c = cards[i], lit = (i === active);
          ctx.save(); ctx.globalAlpha = lit ? 1.0 : 0.88;
          if (lit) { ctx.shadowColor = c.col; ctx.shadowBlur = 20 * pulse; }
          ctx.fillStyle = "rgba(8, 15, 28, 0.88)"; ctx.fillRect(c.x, 380, 268, 96);
          ctx.strokeStyle = c.col; ctx.lineWidth = lit ? 3.2 : 1.5; ctx.strokeRect(c.x, 380, 268, 96);
          ctx.shadowBlur = 0;
          ctx.font = `900 18px ${SANS}`; ctx.fillStyle = c.col; ctx.textAlign = "left";
          ctx.fillText(c.t, c.x + 16, 412);
          ctx.font = `700 15px ${SANS}`; ctx.fillStyle = "#f8fafc";
          ctx.fillText(c.s, c.x + 16, 448);
          ctx.restore();
        }
        kit.drawEnclosedCard(36, 54, 460, "工程标杆 // 致密白垩岩的精度极限", [
          { text: "三大核心技术铸就现代海底隧道坐标标杆", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    (4, "zoomOut", "[{ center: [65.0, 46.0], zoom: 1.85, pitch: 12, bearing: 0 }]", r"""
        const pB = map.project(SEIKAN);
        const u = EASE.power2Out(clamp(t / 3.2, 0, 1));
        kit.drawArc(MID, SEIKAN, u, { color: COLORS.gold, width: 4 });
        if (u > 0.85) kit.drawTargetPing(pB.x, pB.y, t, 1, 52);
        kit.drawEnclosedCard(260, 56, 480, "NEXT DOSSIER // S02 EP.05", [
          { text: "日本青函隧道 · 津轻海峡断层带 17 年血战", color: COLORS.gold },
        ], COLORS.red, 1);
    """),
]

# ==============================================================================
# EP.05: Seikan Tunnel (16 scenes, ~3:00)
# ==============================================================================
EP05_CONSTS = """
      const AOMORI=[140.42,41.25], HAKODATE=[140.45,41.48], MID=[140.43,41.36],
            SAPPORO=[141.35,43.06], TOKYO_BAY=[139.87,35.46];
      const HOK_POLY=[[139.95,41.45],[140.45,41.48],[141.15,41.78],[140.95,42.05],[139.85,41.95]];
      const HON_POLY=[[140.15,41.22],[140.68,41.24],[141.35,41.15],[141.30,40.75],[140.05,40.75]];
      const TS_FLOW=[[139.80,41.34],[140.35,41.37],[140.95,41.38],[141.55,41.44]];
      function drawTsugaruLabels(ctx, kit, map, t) {
        kit.drawTerritoryOutline(HOK_POLY, COLORS.cyan, { fillAlpha: 0.12 });
        kit.drawTerritoryOutline(HON_POLY, COLORS.gold, { fillAlpha: 0.12 });
        kit.drawRiverFlow(TS_FLOW, COLORS.cyan, t || 0, { width: 4.5, arrows: 5, speed: 0.28 });
        const pH = map.project([140.52, 41.68]), pB = map.project([140.35, 41.02]), pS = map.project([140.98, 41.36]);
        kit.drawGeoLabel(pH.x, pH.y, "北海道 · 函馆", "HOKKAIDO", { size: 30, accent: COLORS.cyan, alpha: 0.95 });
        kit.drawGeoLabel(pB.x, pB.y, "本州 · 青森", "HONSHU", { size: 30, accent: COLORS.gold, alpha: 0.95 });
        kit.drawGeoLabel(pS.x, pS.y, "津轻海峡", "TSUGARU STRAIT", { isWater: true, size: 26, alpha: 0.92 });
      }
"""
EP05_ROWS = [
    ("S01", "S01_HOOK_PARADOX", "01 冠军反差",
     "世界总长第一的海底隧道，海底段却不是最长！|青函隧道全长53.85公里，竟只有23.3公里在水下。",
     "世界总长第一的海底隧道，海底段却不是最长！青函隧道全长五十三点八五公里，竟只有二十三点三公里在水下。", {"t1": "53.85公里", "t2": "23.3公里"}),
    ("S02", "S02_TOYAMARU_1954", "01 冠军反差",
     "这里横跨本州青森与北海道函馆间的津轻海峡，|1954年洞爷丸等5艘渡轮台风沉没、1,430人遇难，倒逼日本修筑海底通道！",
     "这里横跨本州青森与北海道函馆间的津轻海峡，一九五四年，洞爷丸等五艘渡轮台风沉没、一千四百三十人遇难，倒逼日本修筑海底通道！", {"t1": "本州", "t2": "北海道"}),
    ("S03", "S03_FAULT_GEO", "01 冠军反差",
     "可津轻海峡地质堪称噩梦：本州是火山岩、北海道是新第三纪沉积岩，|正中间偏偏夹着近乎直立的破碎断层带！",
     "可津轻海峡地质堪称噩梦：本州是火山岩、北海道是新第三纪沉积岩，正中间偏偏夹着近乎直立的破碎断层带！", {"t1": "火山岩", "t2": "破碎断层"}),
    ("S04", "S04_FLOODING", "01 冠军反差",
     "1971年动工后，高压海水顺裂缝反复倒灌，|最惨烈一次每分钟涌水70吨、淹没3公里巷道，工程陷入生死拉锯！",
     "一九七一年动工后，高压海水顺裂缝反复倒灌，最惨烈一次每分钟涌水七十吨、淹没三公里巷道，工程陷入生死拉锯！", {"t1": "70吨", "t2": "3公里"}),
    ("S05", "S05_PILOT_PROBE", "02 探水注浆",
     "如何防止主洞一头撞穿高压水囊？|工程师在主洞下方先掘小断面先导洞，向前打几十米水平探水孔！",
     "如何防止主洞一头撞穿高压水囊？工程师在主洞下方先掘小断面先导洞，向前打几十米水平探水孔！", {"t1": "先导洞", "t2": "探水孔"}),
    ("S06", "S06_PROBE_LOCK", "02 探水注浆",
     "水平探水钻杆提前穿透破碎裂隙，|既能精准标出前方高压水囊坐标，又能先把致命水压泄掉！",
     "水平探水钻杆提前穿透破碎裂隙，既能精准标出前方高压水囊坐标，又能先把致命水压泄掉！", {"t1": "高压水囊", "t2": "泄掉"}),
    ("S07", "S07_TWO_LIQUID", "02 探水注浆",
     "普通水泥遇24倍大气压海水瞬间冲散，怎么止水？|必须高压同时注入水泥浆与水玻璃双液，让它在裂隙中数秒凝胶！",
     "普通水泥遇二十四倍大气压海水瞬间冲散，怎么止水？必须高压同时注入水泥浆与水玻璃双液，让它在裂隙中数秒凝胶！", {"t1": "24倍", "t2": "水玻璃"}),
    ("S08", "S08_WATERPROOF_SHELL", "02 探水注浆",
     "双液在围岩四周凝结出一圈厚实的人造止水岩壳，|硬生生挡住太平洋海水，上方主铁路洞才敢从壳中央安全穿过！",
     "双液在围岩四周凝结出一圈厚实的人造止水岩壳，硬生生挡住太平洋海水，上方主铁路洞才敢从壳中央安全穿过！", {"t1": "止水岩壳", "t2": "主铁路洞"}),
    ("S09", "S09_DEPTH_240M", "03 百米贯通",
     "为了躲开浅层破碎带，轨道被迫深埋海床下100米、|海平面下240米，通车当年稳坐世界最深海底铁路宝座！",
     "为了躲开浅层破碎带，轨道被迫深埋海床下约一百米、海平面下两百四十米，通车当年稳坐世界最深海底铁路宝座！", {"t1": "100米", "t2": "240米"}),
    ("S10", "S10_SLOPE_12", "03 百米贯通",
     "真相揭晓：火车爬坡极限只有千分之十二，|为了爬出240米深坑，两岸被迫拉出30公里引洞，才凑出53.85公里总长！",
     "真相揭晓：火车爬坡极限只有千分之十二，为了爬出两百四十米深坑，两岸被迫拉出三十公里引洞，才凑出五十三点八五公里总长！", {"t1": "千分之十二", "t2": "30公里"}),
    ("S11", "S11_LENGTH_DUEL", "03 百米贯通",
     "对比英吉利海峡隧道：青函总长53.85公里世界第一，|可23.3公里海底段，却远短于英法的37.9公里！",
     "对比英吉利海峡隧道：青函总长五十三点八五公里世界第一，可二十三点三公里海底段，却远短于英法的三十七点九公里！", {"t1": "53.85公里", "t2": "37.9公里"}),
    ("S12", "S12_COST_12X", "04 账单维护",
     "17年死磕换来1985年主洞贯通、1988年通车，|却付出34名工人殉职、造价飙至1.1万亿日元（原预算12倍）的代价！",
     "十七年死磕，换来一九八五年主洞贯通、一九八八年通车，却付出三十四名工人殉职、造价飙至一点一万亿日元、原预算十二倍的代价！", {"t1": "1985年", "t2": "12倍"}),
    ("S13", "S13_QUAKE_MAINT", "04 账单维护",
     "建成也绝非一劳永逸：每次地震后隧道涌水都会瞬间猛增，|30年日夜抽水与维护，累计又花掉约300亿日元。",
     "建成也绝非一劳永逸：每次地震后隧道涌水都会瞬间猛增，三十年日夜抽水与维护，累计又花掉约三百亿日元。", {"t1": "地震", "t2": "300亿日元"}),
    ("S14", "S14_SHINKANSEN", "04 账单维护",
     "2016年采用三轨共线的北海道新干线驶入百米海底，|货车与高铁共用隧道，未来还规划一路延伸至札幌。",
     "二零一六年，采用三轨共线的北海道新干线驶入百米海底，货车与高铁共用隧道，未来还规划一路延伸至札幌。", {"t1": "新干线", "t2": "札幌"}),
    ("S15", "S15_TWO_RULERS", "05 尺度真相",
     "如今海面渡轮依旧、百米海底高铁飞驰，|换一把尺子冠军就会易主——贴标签前，先问清量的是总长还是海底段！",
     "如今海面渡轮依旧、百米海底高铁飞驰，换一把尺子冠军就会易主，贴标签前，先问清量的是总长还是海底段！", {"t1": "总长", "t2": "海底段"}),
    ("S16", "S16_OUTRO_TOKYO", "05 尺度真相",
     "青函用17年死磕断层海水；可如果面对挤满巨轮、头顶机场限高、|海底全是软泥的超级海湾呢？下一站，东京湾人工岛硬接桥与隧！",
     "青函隧道用十七年死磕断层海水；可如果面对一片挤满万吨巨轮、头顶紧挨国际机场限高、海底全是软淤泥的超级海湾呢？下一站，日本东京湾——看看工程师如何用人工岛把跨海大桥一头扎进海底！", {"t1": "东京湾", "t2": "人工岛"}),
]
EP05_HTMLS = [
    (0, "zoomIn", "[{ center: [140.48, 41.36], zoom: 8.4, pitch: 26, bearing: -6 }]", r"""
        drawTsugaruLabels(ctx, kit, map, t, T1, T2, pulse);
        const pA = map.project(AOMORI), pH = map.project(HAKODATE);
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 4.5;
        ctx.beginPath(); ctx.moveTo(pA.x, pA.y); ctx.lineTo(pH.x, pH.y); ctx.stroke();
        kit.drawTargetPing(map.project(MID).x, map.project(MID).y, t, 1, 52);
        kit.drawEnclosedCard(36, 54, 440, "冠军反差 // SEIKAN TUNNEL", [
          { text: "总长 53.85 km（世界第一）", color: COLORS.gold },
          { text: "海底段仅 23.30 km（短于英吉利海峡）", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    (0, "panRight", "[{ center: [140.48, 41.36], zoom: 8.2, pitch: 24, bearing: 4 }]", r"""
        drawTsugaruLabels(ctx, kit, map, t, T1, T2, pulse);
        const pM = map.project(MID);
        kit.drawTargetPing(pM.x, pM.y, t, 1, 58);
        kit.drawEnclosedCard(36, 54, 440, "历史触发 // 1954 洞爷丸海难", [
          { text: "5 艘渡轮台风中沉没 · 1,430 人遇难", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    (0, "zoomIn", "[{ center: [140.48, 41.36], zoom: 8.6, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const bx = 68, by = 186, bw = 816, bh = 296;
        window.BlueprintFX.viewport(ctx, bx, by, bw, bh, "津轻海峡噩梦地质 // VOLCANIC × FAULT × SEDIMENT", "VERTICAL FAULT");
        ctx.fillStyle = "rgba(180,83,9,0.40)"; ctx.fillRect(bx + 20, by + 48, 260, 220);
        ctx.fillStyle = "rgba(239,68,68,0.45)"; ctx.fillRect(bx + 290, by + 48, 236, 220);
        ctx.fillStyle = "rgba(56,189,248,0.34)"; ctx.fillRect(bx + 536, by + 48, 260, 220);
        kit.drawPill(bx + 150, by + 160, "本州：火山岩", COLORS.gold, 1);
        kit.drawPill(bx + 408, by + 160, "近直立破碎断层带", COLORS.red, 1);
        kit.drawPill(bx + 666, by + 160, "北海道：新第三纪沉积岩", COLORS.cyan, 1);
        kit.drawEnclosedCard(36, 52, 460, "海底地质 // 向斜破碎断层", [
          { text: "火山岩 × 新第三纪沉积岩夹击破碎断层带", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    (0, "panLeft", "[{ center: [140.48, 41.36], zoom: 8.8, pitch: 22, bearing: -4 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawPilotGrouting(ctx, 48, 176, 856, 334, t, "probe");
        kit.drawEnclosedCard(36, 52, 460, "1971 开工生死拉锯 // 海水倒灌", [
          { text: "最惨烈一次每分钟涌水 70 吨 · 淹没 3 公里巷道", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    (1, "zoomIn", "[{ center: [140.48, 41.36], zoom: 9.0, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawPilotGrouting(ctx, 48, 176, 856, 334, t, "probe");
        kit.drawEnclosedCard(36, 52, 460, "探水原理 1/2 // 下方先导洞", [
          { text: "主洞下方超前掘进先导洞 · 打几十米水平探水孔", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    (1, "panRight", "[{ center: [140.48, 41.36], zoom: 9.0, pitch: 22, bearing: 4 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawPilotGrouting(ctx, 48, 176, 856, 334, t + 1.5, "probe");
        kit.drawEnclosedCard(36, 52, 460, "提前泄压 // 锁定高压水囊", [
          { text: "先导洞提前穿透裂隙 · 精准定位并泄掉水压", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (1, "zoomIn", "[{ center: [140.48, 41.36], zoom: 9.2, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawPilotGrouting(ctx, 48, 176, 856, 334, t, "grout");
        kit.drawEnclosedCard(36, 52, 460, "止水原理 2/2 // 水泥 + 水玻璃双液", [
          { text: "24 倍大气压高压注入裂隙 · 数秒瞬间凝胶", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (1, "panLeft", "[{ center: [140.48, 41.36], zoom: 9.2, pitch: 22, bearing: -4 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawPilotGrouting(ctx, 48, 176, 856, 334, t + 2.0, "grout");
        kit.drawEnclosedCard(36, 52, 460, "人造止水岩壳 // 主洞安全穿越", [
          { text: "围岩凝出厚实止水护壳 · 主铁路洞居中穿过", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    (2, "zoomOut", "[{ center: [140.48, 41.36], zoom: 8.6, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const bx = 68, by = 186, bw = 816, bh = 296;
        window.BlueprintFX.viewport(ctx, bx, by, bw, bh, "世界最深海底铁路纵剖面 // DEPTH -240 m", "-240 m");
        window.BlueprintFX.fillWater(ctx, bx + 20, by + 48, 776, 110, t, { amp: 2.0 });
        window.BlueprintFX.fillBedrock(ctx, bx + 20, by + 158, 776, 120, "#292524");
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(bx + 40, by + 236); ctx.lineTo(bx + 776, by + 236); ctx.stroke();
        window.BlueprintFX.drawDimension(ctx, bx + 180, by + 48, bx + 180, by + 236, "海平面下 240m", COLORS.cyan);
        window.BlueprintFX.drawDimension(ctx, bx + 540, by + 158, bx + 540, by + 236, "海床下 100m", COLORS.gold);
        kit.drawEnclosedCard(36, 52, 460, "深度纪录 // -240m 海底隧道", [
          { text: "深埋海床下 100 米 · 海平面下 240 米", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    (2, "panRight", "[{ center: [140.48, 41.36], zoom: 8.4, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawTrainSlopeLimit(ctx, 48, 176, 856, 334, t, PAGE_LEN);
        kit.drawEnclosedCard(36, 52, 460, "物理真相 // 铁路坡度极限 12‰", [
          { text: "陡坡铁轮打滑 → 两岸被迫拉出 30.5km 缓坡引洞", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (2, "panLeft", "[{ center: [140.48, 41.36], zoom: 8.4, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const u = EASE.power2Out(clamp(t / 2.8, 0, 1));
        ctx.fillStyle = "rgba(251,191,36,0.85)"; ctx.fillRect(140, 260, 520 * u, 42);
        ctx.fillStyle = "rgba(56,189,248,0.85)"; ctx.fillRect(140, 310, 225 * u, 36);
        ctx.fillStyle = "rgba(239,68,68,0.85)"; ctx.fillRect(140, 390, 366 * u, 42);
        kit.drawPill(400, 240, "青函总长 53.85 km（世界第一）", COLORS.gold, 1);
        kit.drawPill(252, 366, "青函海底段：23.3 km", COLORS.cyan, 1);
        kit.drawPill(330, 456, "英吉利海峡海底段：37.9 km", COLORS.red, 1);
        kit.drawEnclosedCard(36, 52, 460, "双尺对比 // 总长 vs 海底段", [
          { text: "青函总长第一 · 英法海底段远超青函", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    (3, "zoomIn", "[{ center: [140.48, 41.36], zoom: 8.6, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const u = EASE.power2Out(clamp(t / 2.8, 0, 1));
        ctx.fillStyle = "rgba(56,189,248,0.82)"; ctx.fillRect(220, 440 - 36 * u, 130, 36 * u);
        ctx.fillStyle = "rgba(239,68,68,0.88)"; ctx.fillRect(520, 440 - 220 * u, 130, 220 * u);
        kit.drawPill(285, 464, "原预算 1×", COLORS.cyan, 1);
        kit.drawPill(585, 464, "1.1 万亿日元 (≈12×)", COLORS.red, 1);
        kit.drawEnclosedCard(36, 54, 460, "17 年死磕代价 // 1985 贯通 · 1988 通车", [
          { text: "34 名工人殉职 · 造价飙至原预算 12 倍", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    (3, "panRight", "[{ center: [140.48, 41.36], zoom: 8.6, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const u = EASE.power2Out(clamp(t / 3.0, 0, 1));
        const pts = [[100,360],[240,380],[340,250],[420,390],[580,405],[650,270],[760,415]];
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(pts[0][0], pts[0][1]);
        for (let i = 1; i < pts.length; i++) {
          const su = clamp(u * (pts.length - 1) - (i - 1), 0, 1);
          if (su <= 0) break;
          ctx.lineTo(lerp(pts[i-1][0], pts[i][0], su), lerp(pts[i-1][1], pts[i][1], su));
        }
        ctx.stroke();
        kit.drawPill(340, 226, "大地震后涌水瞬间飙升", COLORS.red, 1);
        kit.drawEnclosedCard(36, 54, 460, "30 年抽水账单 // 约 300 亿日元", [
          { text: "平时渗水回落 · 每次地震后涌水暴涨", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    (3, "zoomOut", "[{ center: [140.9, 42.2], zoom: 6.4, pitch: 22, bearing: 0 }]", r"""
        kit.drawArc(AOMORI, SAPPORO, clamp(t / 2.8, 0, 1), { color: COLORS.gold, width: 4 });
        const pS = map.project(SAPPORO);
        kit.drawGeoLabel(pS.x, pS.y - 26, "北海道 · 札幌", "SAPPORO EXTENSION", { size: 28, accent: COLORS.gold });
        kit.drawEnclosedCard(36, 54, 460, "2016 新干线入海 // 三轨共线", [
          { text: "窄轨货车 × 标准轨高铁共用百米海底隧道", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (4, "panLeft", "[{ center: [140.48, 41.36], zoom: 8.4, pitch: 24, bearing: 0 }]", r"""
        drawTsugaruLabels(ctx, kit, map, t, T1, T2, pulse);
        kit.drawEnclosedCard(36, 54, 460, "尺度真相 // 换尺子冠军易主", [
          { text: "贴标签前先问清：量的是总长还是海底段", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (4, "zoomOut", "[{ center: [140.2, 38.4], zoom: 5.2, pitch: 18, bearing: 0 }]", r"""
        const pB = map.project(TOKYO_BAY);
        const u = EASE.power2Out(clamp(t / 3.0, 0, 1));
        kit.drawArc(MID, TOKYO_BAY, u, { color: COLORS.gold, width: 4 });
        if (u > 0.85) kit.drawTargetPing(pB.x, pB.y, t, 1, 52);
        kit.drawEnclosedCard(260, 56, 480, "NEXT DOSSIER // S02 EP.06", [
          { text: "东京湾跨海公路 · 海萤人工岛硬接桥与隧", color: COLORS.gold },
        ], COLORS.red, 1);
    """),
]

# ==============================================================================
# EP.06: Tokyo Bay Aqua-Line (16 scenes, ~3:00)
# ==============================================================================
EP06_CONSTS = """
      const KAWASAKI=[139.77,35.51], KAZE=[139.83,35.485], UMI=[139.874,35.464],
            KISARAZU=[139.92,35.44], HANEDA=[139.78,35.55], THREE_GORGES=[111.003,30.823];
      const KW_POLY=[[139.55,35.60],[139.77,35.58],[139.76,35.42],[139.55,35.42]];
      const CH_POLY=[[139.92,35.52],[140.15,35.52],[140.15,35.30],[139.88,35.32]];
      const BAY_FLOW=[[139.78,35.28],[139.81,35.42],[139.82,35.52],[139.80,35.60]];
      function drawBayLabels(ctx, kit, map, t) {
        kit.drawTerritoryOutline(KW_POLY, COLORS.cyan, { fillAlpha: 0.12 });
        kit.drawTerritoryOutline(CH_POLY, COLORS.gold, { fillAlpha: 0.12 });
        kit.drawRiverFlow(BAY_FLOW, COLORS.cyan, t || 0, { width: 4, arrows: 4, speed: 0.25 });
        const pK = map.project([139.67, 35.53]), pC = map.project([140.02, 35.42]), pB = map.project([139.82, 35.36]);
        kit.drawGeoLabel(pK.x, pK.y, "神奈川 · 川崎", "KAWASAKI", { size: 28, accent: COLORS.cyan, alpha: 0.95 });
        kit.drawGeoLabel(pC.x, pC.y, "千叶 · 木更津", "KISARAZU", { size: 28, accent: COLORS.gold, alpha: 0.95 });
        kit.drawGeoLabel(pB.x, pB.y, "东京湾主航道", "TOKYO BAY", { isWater: true, size: 25, alpha: 0.92 });
      }
"""
EP06_ROWS = [
    ("S01", "S01_HOOK_DIVE", "01 空间死锁",
     "跨海大桥开到海中央，竟一头扎进了海底！|东京湾为什么非要造一座人工岛，硬把桥和隧道接在一起？",
     "跨海大桥开到海中央，竟一头扎进了海底！东京湾为什么非要造一座人工岛，硬把桥和隧道接在一起？", {"t1": "扎进", "t2": "人工岛"}),
    ("S02", "S02_DETOUR_100KM", "01 空间死锁",
     "西岸神奈川川崎、东岸千叶木更津直线不过十余公里，|可过去开车绕行东京湾足足100公里、拥堵长达90分钟！",
     "西岸神奈川川崎、东岸千叶木更津，直线不过十余公里，可过去开车绕行东京湾足足一百公里、拥堵长达九十分钟！", {"t1": "川崎", "t2": "木更津"}),
    ("S03", "S03_WHY_TUNNEL", "01 空间死锁",
     "为什么不全架桥？西侧是日本最繁忙万吨巨轮主航道，|头顶又紧挨羽田机场起降航线——高桥既挡船又限高，必须钻海底！",
     "为什么不全架桥？西侧是日本最繁忙万吨巨轮主航道，头顶又紧挨羽田机场起降航线，高桥既挡船又限高，必须钻海底！", {"t1": "主航道", "t2": "羽田机场"}),
    ("S04", "S04_WHY_BRIDGE", "01 空间死锁",
     "为什么不全挖隧道？东侧水浅航运少、架桥便宜得多，|于是敲定西侧9.6公里海底隧道、东侧4.4公里跨海大桥！",
     "为什么不全挖隧道？东侧水浅航运少、架桥便宜得多，于是敲定西侧九点六公里海底隧道、东侧四点四公里跨海大桥！", {"t1": "9.6公里", "t2": "4.4公里"}),
    ("S05", "S05_SLURRY_SHIELD", "02 盾构防撞",
     "东京湾海底是30米厚的豆腐软淤泥，一挖就塌！|8台直径14.14米的巨型泥水盾构双向起掘，刷新世界纪录。",
     "东京湾海底是三十米厚的豆腐软淤泥，一挖就塌！八台直径十四点一四米的巨型泥水盾构双向起掘，刷新世界纪录。", {"t1": "软淤泥", "t2": "14.14米"}),
    ("S06", "S06_MUD_PIPE", "02 盾构防撞",
     "刀盘前高压注入膨润土泥浆，压出一层泥膜顶住水土压，|切削下的软泥再经密闭泥浆管循环抽回地面处理！",
     "刀盘前高压注入膨润土泥浆，压出一层泥膜顶住水土压，切削下的软泥，再经密闭泥浆管循环抽回地面处理！", {"t1": "膨润土", "t2": "泥浆管"}),
    ("S07", "S07_KAZE_AIRFLOW", "02 盾构防撞",
     "9.6公里密封海底隧道怎么排废气？|正中海面矗立帆船状巨塔风之塔：高塔吸海面新风、低塔排隧道废气！",
     "九点六公里密封海底隧道怎么排废气？正中海面矗立帆船状巨塔风之塔：高塔吸海面新风、低塔排隧道废气！", {"t1": "风之塔", "t2": "废气"}),
    ("S08", "S08_UMIHOTARU_DIVE", "02 盾构防撞",
     "东侧大桥在650米长的海萤人工岛俯冲入海，|四周筑起斜坡块石防撞护岸，失控万吨巨轮撞上来会先搁浅减速！",
     "东侧大桥在六百五十米长的海萤人工岛俯冲入海，四周筑起斜坡块石防撞护岸，失控万吨巨轮撞上来会先搁浅减速！", {"t1": "海萤人工岛", "t2": "防撞护岸"}),
    ("S09", "S09_SEISMIC_SEAM", "02 盾构防撞",
     "桥与隧道最关键的柔性抗震防水接缝藏在沉箱基座下，|像手风琴一样消化强震位移，2011年大地震安然扛过！",
     "桥与隧道最关键的柔性抗震防水接缝，藏在沉箱基座下，像手风琴一样消化强震位移，二零一一年大地震安然扛过！", {"t1": "防水接缝", "t2": "2011年"}),
    ("S10", "S10_CLIFF_15MIN", "03 天价悖论",
     "1997年12月通车后，90分钟车程瞬间暴跌至15分钟！|可规划23年、施工9年，总造价高达1.44万亿日元。",
     "一九九七年十二月通车后，九十分钟车程瞬间暴跌至十五分钟！可规划二十三年、施工九年，总造价高达一点四四万亿日元。", {"t1": "15分钟", "t2": "1.44万亿日元"}),
    ("S11", "S11_TOLL_334", "03 天价悖论",
     "诞生于泡沫经济顶峰的巨额账单全摊进过路费：|通车初期单程5,050日元、每公里334日元，创全日本最贵！",
     "诞生于泡沫经济顶峰的巨额账单全摊进过路费：通车初期单程五千零五十日元、每公里三百三十四日元，创全日本最贵！", {"t1": "5,050日元", "t2": "334日元"}),
    ("S12", "S12_TRAFFIC_GAP", "03 天价悖论",
     "道路公团原预期日均2.5万辆车，高收费却把大批司机挡在外面，|直到2009年大幅降价至800日元，车流才瞬间翻倍！",
     "道路公团原预期日均两万五千辆车，高收费却把大批司机挡在外面，直到二零零九年大幅降价至八百日元，车流才瞬间翻倍！", {"t1": "2.5万辆", "t2": "800日元"}),
    ("S13", "S13_LANDMARK", "04 海萤地标",
     "如今酷似海上邮轮的海萤人工岛，|成了俯瞰万吨巨轮与富士山的超级海上地标。",
     "如今酷似海上邮轮的海萤人工岛，成了俯瞰万吨巨轮与富士山的超级海上地标。", {"t1": "海萤人工岛", "t2": "地标"}),
    ("S14", "S14_VALUE_Q", "05 三难平衡",
     "一条超级通道的价值不只看省下多少分钟，|更要看有多少普通通勤司机，真正付得起那几分钟！",
     "一条超级通道的价值，不只看省下多少分钟，更要看有多少普通通勤司机，真正付得起那几分钟！", {"t1": "多少分钟", "t2": "付得起"}),
    ("S15", "S15_TRIANGLE", "05 三难平衡",
     "速度、通航、成本三根钢索拧在一起，|东京湾证明：力学账算满分，经济账也绝不能缺席。",
     "速度、通航、成本三根钢索拧在一起，东京湾证明：力学账算满分，经济账也绝不能缺席。", {"t1": "三根钢索", "t2": "经济账"}),
    ("S16", "S16_OUTRO_TG", "05 三难平衡",
     "从英法到东京湾，人类都在设法穿过海洋；可如果要直接拦住亚洲第一大江、|兼顾防洪发电与通航呢？下一站，中国长江三峡大坝！",
     "从英法海峡到东京湾，人类都在设法从水下穿过海洋；可如果我们要直接拦住亚洲第一大江、同时兼顾防洪、发电与百米通航呢？下一站，中国长江三峡大坝！", {"t1": "亚洲第一大江", "t2": "长江三峡"}),
]
EP06_HTMLS = [
    (0, "zoomIn", "[{ center: [139.86, 35.47], zoom: 10.6, pitch: 28, bearing: -8 }]", r"""
        drawBayLabels(ctx, kit, map, t, T1, T2, pulse);
        const pK = map.project(KAWASAKI), pU = map.project(UMI), pC = map.project(KISARAZU);
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 4; ctx.setLineDash([8, 6]);
        ctx.beginPath(); ctx.moveTo(pK.x, pK.y); ctx.lineTo(pU.x, pU.y); ctx.stroke(); ctx.setLineDash([]);
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(pU.x, pU.y); ctx.lineTo(pC.x, pC.y); ctx.stroke();
        kit.drawTargetPing(pU.x, pU.y, t, 1, 52);
        kit.drawPill(pU.x, pU.y + 36, "海萤人工岛 · 桥入海底", COLORS.gold, 1);
        kit.drawEnclosedCard(500, 54, 404, "桥隧奇观 // AQUA-LINE", [
          { text: "跨海大桥在海中央一头扎进海底", color: COLORS.gold },
          { text: "西隧 9.6 km + 东桥 4.4 km", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    (0, "panRight", "[{ center: [139.86, 35.52], zoom: 9.6, pitch: 24, bearing: 4 }]", r"""
        drawBayLabels(ctx, kit, map, t, T1, T2, pulse);
        kit.drawArc(KAWASAKI, KISARAZU, clamp(t / 2.6, 0, 1), { color: COLORS.gold, width: 4 });
        kit.drawEnclosedCard(36, 54, 440, "隔湾相望 // 绕行 100 KM", [
          { text: "直线仅十余公里 · 绕行东京拥堵 90 分钟", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    (0, "zoomIn", "[{ center: [139.83, 35.50], zoom: 10.8, pitch: 24, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawTokyoBayDeadlock(ctx, 48, 176, 856, 334, t, PAGE_LEN);
        kit.drawEnclosedCard(36, 52, 460, "空间死锁 // 为什么西侧必须钻海底？", [
          { text: "万吨巨轮主航道 + 羽田机场航线双重限高", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    (0, "panRight", "[{ center: [139.86, 35.47], zoom: 10.8, pitch: 24, bearing: 4 }]", r"""
        drawBayLabels(ctx, kit, map, t, T1, T2, pulse);
        const pK = map.project(KAWASAKI), pU = map.project(UMI), pC = map.project(KISARAZU);
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 5; ctx.setLineDash([8, 5]);
        ctx.beginPath(); ctx.moveTo(pK.x, pK.y); ctx.lineTo(pU.x, pU.y); ctx.stroke(); ctx.setLineDash([]);
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(pU.x, pU.y); ctx.lineTo(pC.x, pC.y); ctx.stroke();
        kit.drawEnclosedCard(36, 54, 460, "最优解 // 西隧东桥组合", [
          { text: "西侧 9.6km 海底隧道 · 东侧浅水 4.4km 大桥", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (1, "zoomIn", "[{ center: [139.83, 35.485], zoom: 11.4, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawTBMGuide(ctx, 48, 176, 856, 334, t, "slurry");
        kit.drawEnclosedCard(36, 52, 460, "掘进原理 1/2 // 14.14m 泥水盾构", [
          { text: "30m 豆腐软淤泥 · 8 台世界级盾构双向起掘", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    (1, "panRight", "[{ center: [139.83, 35.485], zoom: 11.4, pitch: 22, bearing: 4 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawTBMGuide(ctx, 48, 176, 856, 334, t + 2.0, "slurry");
        kit.drawEnclosedCard(36, 52, 460, "泥浆闭环 2/2 // 膨润土泥膜", [
          { text: "高压泥膜平衡水土压 · 废泥经密闭管抽回地面", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (1, "zoomIn", "[{ center: [139.83, 35.485], zoom: 12.6, pitch: 24, bearing: -4 }]", r"""
        kit.drawSatelliteTint(0.28);
        const bx = 68, by = 186, bw = 816, bh = 296;
        window.BlueprintFX.viewport(ctx, bx, by, bw, bh, "9.6km 密封隧道呼吸系统 // 风之塔 KAZE-NO-TO", "AIRFLOW");
        window.BlueprintFX.fillWater(ctx, bx + 20, by + 160, 776, 118, t, { amp: 2.0 });
        window.BlueprintFX.fillConcrete(ctx, [[bx + 290, by + 250], [bx + 290, by + 62], [bx + 350, by + 94], [bx + 350, by + 250]]);
        window.BlueprintFX.fillConcrete(ctx, [[bx + 460, by + 250], [bx + 460, by + 114], [bx + 516, by + 136], [bx + 516, by + 250]]);
        window.BlueprintFX.drawForceArrow(ctx, bx + 320, by + 48, bx + 320, by + 210, COLORS.cyan, "高塔吸入海面新风 ↓", t, { lx: bx + 210, ly: by + 110 });
        window.BlueprintFX.drawForceArrow(ctx, bx + 488, by + 210, bx + 488, by + 76, COLORS.red, "低塔排出隧道废气 ↑", t, { lx: bx + 610, ly: by + 110 });
        kit.drawEnclosedCard(36, 52, 460, "海底换气 // 帆船状巨塔风之塔", [
          { text: "高塔吸海面新风 · 低塔抽排 9.6km 隧道废气", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    (1, "panLeft", "[{ center: [139.874, 35.464], zoom: 13.0, pitch: 24, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawUmihotaruCutaway(ctx, 48, 176, 856, 334, t, "revetment");
        kit.drawEnclosedCard(36, 52, 460, "海萤人工岛 // 斜坡块石防撞护岸", [
          { text: "失控万吨巨轮先在斜坡护岸搁浅减速护主岛", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (1, "zoomIn", "[{ center: [139.874, 35.464], zoom: 13.0, pitch: 24, bearing: 4 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawUmihotaruCutaway(ctx, 48, 176, 856, 334, t, "seismic");
        kit.drawEnclosedCard(36, 52, 460, "抗震防水 // 柔性伸缩接缝", [
          { text: "沉箱基座下如手风琴吸收位移 · 扛过 2011 大地震", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    (2, "panRight", "[{ center: [139.86, 35.47], zoom: 10.6, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const u = EASE.power2Out(clamp(t / 2.8, 0, 1));
        ctx.fillStyle = "rgba(239,68,68,0.85)"; ctx.fillRect(220, 440 - 200 * u, 130, 200 * u);
        ctx.fillStyle = "rgba(16,185,129,0.88)"; ctx.fillRect(520, 440 - 44 * u, 130, 44 * u);
        kit.drawPill(285, 464, "原绕行：90 分钟", COLORS.red, 1);
        kit.drawPill(585, 464, "通车后：15 分钟！", "#10b981", 1);
        kit.drawEnclosedCard(36, 54, 460, "1997 通车 // 耗资 1.44 万亿日元", [
          { text: "规划 23 年 + 施工 9 年 · 车程暴跌至 15 分钟", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (2, "panLeft", "[{ center: [139.86, 35.47], zoom: 10.6, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        kit.drawEnclosedCard(36, 54, 460, "天价过路费 // 全日本最贵", [
          { text: "泡沫经济顶峰产物 · 初期单程 ¥5,050", color: COLORS.red },
          { text: "折合每公里 334 日元挡回大批通勤司机", color: COLORS.gold },
        ], COLORS.red, 1);
    """),
    (2, "zoomIn", "[{ center: [139.86, 35.47], zoom: 10.6, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const u = EASE.power2Out(clamp(t / 3.0, 0, 1));
        ctx.fillStyle = "rgba(239,68,68,0.82)"; ctx.fillRect(200, 440 - 80 * u, 140, 80 * u);
        ctx.fillStyle = "rgba(16,185,129,0.88)"; ctx.fillRect(520, 440 - 210 * u, 140, 210 * u);
        kit.drawPill(270, 464, "¥5,050 时期：车流冷清", COLORS.red, 1);
        kit.drawPill(590, 464, "2009 降至 ¥800：车流翻倍！", "#10b981", 1);
        kit.drawEnclosedCard(36, 54, 460, "2009 价格反转 // 预期 2.5 万辆/日", [
          { text: "过路费大降至 800 日元后车流终于爆发", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (3, "zoomIn", "[{ center: [139.874, 35.464], zoom: 14.2, pitch: 30, bearing: -14 }]", r"""
        const pU = map.project(UMI);
        kit.drawTargetPing(pU.x, pU.y, t, 1, 56);
        kit.drawPill(pU.x, pU.y + 40, "650m 邮轮造型 · 海萤人工岛", COLORS.gold, 1);
        kit.drawEnclosedCard(36, 54, 440, "海上地标 // UMIHOTARU", [
          { text: "俯瞰东京湾万吨巨轮与富士山的人气休息站", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (4, "panLeft", "[{ center: [139.86, 35.47], zoom: 10.6, pitch: 24, bearing: 0 }]", r"""
        drawBayLabels(ctx, kit, map, t, T1, T2, pulse);
        kit.drawEnclosedCard(36, 54, 460, "现实考题 // AFFORDABILITY", [
          { text: "不只看省下多少分钟 · 更看多少人付得起", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (4, "zoomOut", "[{ center: [139.86, 35.47], zoom: 10.0, pitch: 22, bearing: 0 }]", r"""
        drawBayLabels(ctx, kit, map, t, T1, T2, pulse);
        kit.drawEnclosedCard(36, 54, 460, "三难铁律 // 速度 × 通航 × 成本", [
          { text: "力学账算满分 · 经济账也绝不能缺席", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    (4, "zoomOut", "[{ center: [125.0, 33.0], zoom: 4.1, pitch: 16, bearing: 0 }]", r"""
        const pB = map.project(THREE_GORGES);
        const u = EASE.power2Out(clamp(t / 3.0, 0, 1));
        kit.drawArc(UMI, THREE_GORGES, u, { color: COLORS.gold, width: 4 });
        if (u > 0.85) kit.drawTargetPing(pB.x, pB.y, t, 1, 52);
        kit.drawEnclosedCard(260, 56, 480, "NEXT DOSSIER // S02 EP.07", [
          { text: "中国长江三峡大坝 · 重力坝力学与五级船闸", color: COLORS.gold },
        ], COLORS.red, 1);
    """),
]

# ==============================================================================
# EP.08: Itaipu Dam (16 scenes, ~3:02)
# ==============================================================================
EP08_CONSTS = """
      const ITAIPU=[-54.59,-25.41], GUAIRA=[-54.28,-24.07], SAOPAULO=[-46.63,-23.55], ASWAN=[32.88,23.97];
      const BR_POLY=[[-54.57,-25.15],[-54.18,-25.15],[-54.18,-25.68],[-54.58,-25.68]];
      const PY_POLY=[[-55.02,-25.15],[-54.61,-25.15],[-54.62,-25.68],[-55.02,-25.68]];
      const PARANA_FLOW=[[-54.48,-25.10],[-54.56,-25.28],[-54.59,-25.41],[-54.60,-25.55],[-54.62,-25.72]];
      function drawParanaLabels(ctx, kit, map, t) {
        kit.drawTerritoryOutline(BR_POLY, COLORS.gold, { fillAlpha: 0.12 });
        kit.drawTerritoryOutline(PY_POLY, COLORS.cyan, { fillAlpha: 0.12 });
        kit.drawRiverFlow(PARANA_FLOW, COLORS.cyan, t || 0, { width: 5, arrows: 5, speed: 0.28 });
        const pBR = map.project([-54.40, -25.41]), pPY = map.project([-54.78, -25.41]), pRV = map.project([-54.59, -25.54]);
        kit.drawGeoLabel(pBR.x, pBR.y, "巴 西", "BRAZIL · 60Hz", { size: 32, accent: COLORS.gold, alpha: 0.95 });
        kit.drawGeoLabel(pPY.x, pPY.y, "巴拉圭", "PARAGUAY · 50Hz", { size: 32, accent: COLORS.cyan, alpha: 0.95 });
        kit.drawGeoLabel(pRV.x, pRV.y, "巴拉那河 (自北向南)", "PARANÁ RIVER ↓", { isWater: true, size: 22, alpha: 0.94 });
      }
"""
EP08_ROWS = [
    ("S01", "S01_HOOK_FALLS", "01 跨国死局",
     "伊泰普仅仅两台机组全开的水流量，|就顶得上举世闻名的伊瓜苏大瀑布——而它足足装了20台！",
     "伊泰普仅仅两台机组全开的水流量，就顶得上举世闻名的伊瓜苏大瀑布，而它足足装了二十台！", {"t1": "举世闻名", "t2": "20台"}),
    ("S02", "S02_BORDER_FREQ", "01 跨国死局",
     "1973年巴西与巴拉圭在巴拉那河签约共建、电力各占一半，|却迎面撞上死局：巴拉圭用50赫兹、巴西用60赫兹，直连会瞬间炸机！",
     "一九七三年，巴西与巴拉圭在巴拉那河签约共建、电力各占一半，却迎面撞上死局：巴拉圭用五十赫兹、巴西用六十赫兹，两网直连会瞬间炸机！", {"t1": "巴西", "t2": "巴拉圭"}),
    ("S03", "S03_DIVERSION_78", "02 改道换流",
     "第一步先让大河让路：1978年10月一声巨响炸开导流明渠，|搬动5,000万吨土石方，硬生生干涸旧河床！",
     "第一步先让大河让路：一九七八年十月，一声巨响炸开导流明渠，搬动五千万吨土石方，硬生生干涸旧河床！", {"t1": "导流明渠", "t2": "5,000万吨"}),
    ("S04", "S04_DAM_196M", "02 改道换流",
     "他们在干涸河床上浇筑1,230万方混凝土，|筑起全长7.9公里、高196米的超级空心重力坝！",
     "他们在干涸河床上浇筑一千二百三十万方混凝土，筑起全长七点九公里、高一百九十六米的超级空心重力坝！", {"t1": "7.9公里", "t2": "196米"}),
    ("S05", "S05_DUAL_FREQ", "02 改道换流",
     "如何破解跨国频率死局？20台700兆瓦机组史无前例地对半劈开：|10台发50赫兹供巴拉圭，10台发60赫兹供巴西！",
     "如何破解跨国频率死局？二十台七百兆瓦机组，史无前例地对半劈开：十台发五十赫兹供巴拉圭，十台发六十赫兹供巴西！", {"t1": "50赫兹", "t2": "60赫兹"}),
    ("S06", "S06_HVDC_RECTIFY", "02 改道换流",
     "巴拉圭人口少，用不完的50赫兹余电怎么卖给巴西？|先在换流站整流成600千伏高压直流电，彻底抹平频率差异！",
     "巴拉圭人口少，用不完的五十赫兹余电怎么卖给巴西？先在换流站，整流成六十万伏高压直流电，彻底抹平频率差异！", {"t1": "整流", "t2": "600千伏"}),
    ("S07", "S07_HVDC_INVERT", "02 改道换流",
     "两条高压直流线低损耗跨越800公里直抵圣保罗，|再由逆变站转回60赫兹交流电，无缝并入巴西电网！",
     "两条高压直流线，低损耗跨越八百公里直抵圣保罗，再由逆变站转回六十赫兹交流电，无缝并入巴西电网！", {"t1": "800公里", "t2": "圣保罗"}),
    ("S08", "S08_FRANCIS_118M", "02 改道换流",
     "大坝设计水头118米，江水经压力钢管冲入蜗壳，|推动直径8.6米的巨型混流式转轮高速旋转发电！",
     "大坝设计水头一百一十八米，江水经压力钢管冲入蜗壳，推动直径八点六米的巨型混流式转轮高速旋转发电！", {"t1": "118米", "t2": "转轮"}),
    ("S09", "S09_OVERDRIVE_750", "02 改道换流",
     "每当丰水季实际水头进一步抬升时，|额定700兆瓦单机常能超发至750兆瓦以上，展现惊人冗余！",
     "每当丰水季实际水头进一步抬升时，额定七百兆瓦单机，常能超发至七百五十兆瓦以上，展现惊人冗余！", {"t1": "700兆瓦", "t2": "750兆瓦"}),
    ("S10", "S10_RAMP_14GW", "03 峰值交接",
     "1984年首台投运、2007年补齐20台定格14吉瓦，|一举点亮了巴西近两成与巴拉圭绝大部分全国用电！",
     "一九八四年首台投运、二零零七年补齐二十台，定格十四吉瓦，一举点亮了巴西近两成与巴拉圭绝大部分全国用电！", {"t1": "14吉瓦", "t2": "两成"}),
    ("S11", "S11_RECORD_DUEL", "03 峰值交接",
     "2016年伊泰普单年狂发1,031亿度创世界纪录，|直到2020年才被三峡以1,118亿度打破，至今稳居世界第二！",
     "二零一六年，伊泰普单年狂发一千零三十一亿度创世界纪录，直到二零二零年，才被三峡以一千一百一十八亿度打破，至今稳居世界第二！", {"t1": "1,031亿度", "t2": "1,118亿度"}),
    ("S12", "S12_GUAIRA_1982", "04 瀑布生态",
     "澎湃电力背后也有沉重生态账本：1982年蓄水1万户搬离，|世界最大流量瀑布之一瓜伊拉瀑布从此沉入水底！",
     "澎湃电力背后也有沉重生态账本：一九八二年蓄水，约一万户搬离，世界最大流量瀑布之一瓜伊拉瀑布，从此沉入水底！", {"t1": "1万户", "t2": "瓜伊拉瀑布"}),
    ("S13", "S13_FISH_INVASION", "04 瀑布生态",
     "天然瀑布屏障消失后，原本隔绝的上下游鱼类顺水汇合，|引发了巴拉那河剧烈的生态大洗牌。",
     "天然瀑布屏障消失后，原本隔绝的上下游鱼类顺水汇合，引发了巴拉那河剧烈的生态大洗牌。", {"t1": "屏障消失", "t2": "生态"}),
    ("S14", "S14_DEBT_2023", "04 瀑布生态",
     "2023年伊泰普正式还清全部建坝债务，|这座统治世界榜首超二十年的巨坝，早已重塑南美工业命脉。",
     "二零二三年，伊泰普正式还清全部建坝债务，这座统治世界榜首超二十年的巨坝，早已重塑南美工业命脉。", {"t1": "2023年", "t2": "二十年"}),
    ("S15", "S15_LEGACY", "05 命运共坝",
     "世界冠军终会易主，纪录终会被刷新，|但跨越国界与频率鸿沟的800公里直流，至今仍是能源工程典范。",
     "世界冠军终会易主，纪录终会被刷新，但跨越国界与频率鸿沟的八百公里直流，至今仍是能源工程典范。", {"t1": "800公里", "t2": "典范"}),
    ("S16", "S16_OUTRO_ASWAN", "05 命运共坝",
     "伊泰普用淹没瀑布换来光明；而在北非尼罗河，另一座终结五千年泛滥的高坝，|却拿走了三角洲的肥沃泥沙——下一站，埃及阿斯旺高坝！",
     "伊泰普用淹没瀑布换来了光明；而在地球另一端的北非尼罗河，另一座终结五千年泛滥的超级高坝，却悄悄拿走了滋养三角洲的肥沃泥沙！下一站，埃及阿斯旺高坝！", {"t1": "尼罗河", "t2": "阿斯旺高坝"}),
]
EP08_HTMLS = [
    (0, "zoomIn", "[{ center: [-54.59, -25.41], zoom: 10.6, pitch: 28, bearing: -6 }]", r"""
        drawParanaLabels(ctx, kit, map, t, T1, T2, pulse);
        const pI = map.project(ITAIPU);
        kit.drawTargetPing(pI.x, pI.y, t, 1, 56);
        kit.drawPill(pI.x, pI.y + 38, "伊泰普水电站 · 巴拉那河", COLORS.gold, 1);
        kit.drawEnclosedCard(490, 54, 410, "体量奇观 // ITAIPU", [
          { text: "仅 2 台机组流量 = 举世闻名伊瓜苏瀑布", color: COLORS.gold },
          { text: "20 台 × 700 MW = 14 GW 跨国巨坝", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    (0, "panRight", "[{ center: [-54.59, -25.41], zoom: 10.2, pitch: 24, bearing: 4 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawFreqClash(ctx, 48, 176, 856, 334, t);
        kit.drawEnclosedCard(36, 52, 460, "1973 跨国频率死局 // 50Hz vs 60Hz", [
          { text: "巴拉圭 50Hz × 巴西 60Hz · 两网直连瞬间炸机", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    (1, "zoomIn", "[{ center: [-54.59, -25.41], zoom: 11.4, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        const u = EASE.power2Out(clamp(t / 3.2, 0, 1));
        ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 18;
        ctx.beginPath(); ctx.arc(480, 340, 118, -Math.PI * 0.5, -Math.PI * 0.5 + Math.PI * u); ctx.stroke();
        ctx.fillStyle = COLORS.gold; ctx.fillRect(430, 324, 96, 32);
        kit.drawPill(340, 340, "旧河床干涸筑坝 · 搬 5,000 万吨土石", COLORS.gold, 1);
        kit.drawEnclosedCard(36, 54, 460, "大河改道 // 1978.10 爆破导流明渠", [
          { text: "搬动 5,000 万吨土石方让巴拉那河绕道", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    (1, "panLeft", "[{ center: [-54.59, -25.41], zoom: 11.8, pitch: 24, bearing: -4 }]", r"""
        drawParanaLabels(ctx, kit, map, t, T1, T2, pulse);
        kit.drawEnclosedCard(36, 54, 460, "空心重力巨坝 // 1,230 万方混凝土", [
          { text: "坝轴全长 7.9 公里 · 最大坝高 196 米", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (1, "zoomIn", "[{ center: [-54.59, -25.41], zoom: 11.0, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawHVDCGrid(ctx, 48, 176, 856, 334, t);
        kit.drawEnclosedCard(36, 52, 460, "一坝双频 // 50Hz × 60Hz 对半劈开", [
          { text: "10 台发 50Hz 供巴拉圭 · 10 台发 60Hz 供巴西", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    (1, "panRight", "[{ center: [-54.59, -25.41], zoom: 11.0, pitch: 22, bearing: 4 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawHVDCGrid(ctx, 48, 176, 856, 334, t + 1.4);
        kit.drawEnclosedCard(36, 52, 460, "换流破局 // ±600kV 高压直流", [
          { text: "50Hz 余电整流成高压直流 · 抹平频率差异", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (1, "zoomOut", "[{ center: [-50.6, -24.5], zoom: 6.2, pitch: 20, bearing: 0 }]", r"""
        const pS = map.project(SAOPAULO);
        kit.drawArc(ITAIPU, SAOPAULO, clamp(t / 2.8, 0, 1), { color: COLORS.gold, width: 4.5 });
        kit.drawTargetPing(pS.x, pS.y, t, 1, 48);
        kit.drawGeoLabel(pS.x, pS.y - 34, "圣保罗 · 逆变并网", "SÃO PAULO · 60Hz AC", { size: 26, accent: COLORS.gold });
        kit.drawEnclosedCard(36, 54, 460, "800 KM 直流输电 // 低损耗直抵圣保罗", [
          { text: "双回 ±600kV 直流抵达圣保罗逆变为 60Hz", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (1, "zoomIn", "[{ center: [-54.59, -25.41], zoom: 11.6, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawFrancisTurbine(ctx, 48, 176, 856, 334, t);
        kit.drawEnclosedCard(36, 52, 460, "发电心脏 // 118m 水头混流式水轮机", [
          { text: "压力钢管冲入蜗壳 · 驱动 Ø8.6m 巨型转轮", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    (1, "panLeft", "[{ center: [-54.59, -25.41], zoom: 11.6, pitch: 22, bearing: -4 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawFrancisTurbine(ctx, 48, 176, 856, 334, t + 1.8);
        kit.drawEnclosedCard(36, 52, 460, "丰水季超发 // 单机 750 MW+", [
          { text: "额定 700MW 单机高水头常超发至 755MW+", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (2, "panRight", "[{ center: [-54.59, -25.41], zoom: 9.8, pitch: 22, bearing: 0 }]", r"""
        drawParanaLabels(ctx, kit, map, t, T1, T2, pulse);
        kit.drawEnclosedCard(36, 54, 460, "14 GW 装机定格 // 1984–2007", [
          { text: "点亮巴西近两成与巴拉圭绝大部分用电", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (2, "zoomIn", "[{ center: [-54.59, -25.41], zoom: 9.8, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const u = EASE.power2Out(clamp(t / 2.8, 0, 1));
        ctx.fillStyle = "rgba(251,191,36,0.85)"; ctx.fillRect(210, 440 - 190 * u, 140, 190 * u);
        ctx.fillStyle = "rgba(16,185,129,0.88)"; ctx.fillRect(510, 440 - 210 * u, 140, 210 * u);
        kit.drawPill(280, 464, "2016 伊泰普：1,031 亿度", COLORS.gold, 1);
        kit.drawPill(580, 464, "2020 三峡：1,118 亿度", "#10b981", 1);
        kit.drawEnclosedCard(36, 54, 460, "世界纪录交接 // 双子巨坝", [
          { text: "伊泰普 2016 创纪录 · 2020 交棒三峡稳居第二", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (3, "zoomIn", "[{ center: [-54.28, -24.07], zoom: 10.2, pitch: 24, bearing: 0 }]", r"""
        const pG = map.project(GUAIRA);
        kit.drawTargetPing(pG.x, pG.y, t, 1, 56);
        kit.drawGeoLabel(pG.x, pG.y - 36, "瓜伊拉瀑布旧址", "SUBMERGED 1982", { size: 28, accent: COLORS.red });
        kit.drawEnclosedCard(36, 54, 460, "1982 蓄水代价 // 瀑布沉没", [
          { text: "约 1 万户搬迁 · 世界级瓜伊拉瀑布永久淹没", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    (3, "panLeft", "[{ center: [-54.44, -24.75], zoom: 8.6, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawGuairaFlood(ctx, 48, 176, 856, 334, t, PAGE_LEN);
        kit.drawEnclosedCard(36, 52, 460, "生态大洗牌 // 瀑布屏障淹没", [
          { text: "原本隔绝的上下游鱼群跨界混流 · 重塑生态", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    (3, "panRight", "[{ center: [-54.59, -25.41], zoom: 9.8, pitch: 22, bearing: 0 }]", r"""
        drawParanaLabels(ctx, kit, map, t, T1, T2, pulse);
        kit.drawEnclosedCard(36, 54, 460, "2023 还清建坝债务 // 半世纪跨越", [
          { text: "统治榜首超二十年 · 重塑南美工业命脉", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (4, "zoomOut", "[{ center: [-52.0, -24.8], zoom: 6.2, pitch: 18, bearing: 0 }]", r"""
        kit.drawArc(ITAIPU, SAOPAULO, 1, { color: COLORS.gold, width: 4 });
        kit.drawEnclosedCard(36, 54, 460, "能源工程典范 // 800 KM 直流", [
          { text: "跨越国界与 50/60Hz 频率鸿沟的超级电网", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    (4, "zoomOut", "[{ center: [-10.0, 2.0], zoom: 1.75, pitch: 12, bearing: 0 }]", r"""
        const pB = map.project(ASWAN);
        const u = EASE.power2Out(clamp(t / 3.2, 0, 1));
        kit.drawArc(ITAIPU, ASWAN, u, { color: COLORS.gold, width: 4 });
        if (u > 0.85) kit.drawTargetPing(pB.x, pB.y, t, 1, 52);
        kit.drawEnclosedCard(260, 56, 480, "NEXT DOSSIER // S02 EP.09", [
          { text: "埃及阿斯旺高坝 · 尼罗河消失的泥沙之谜", color: COLORS.gold },
        ], COLORS.red, 1);
    """),
]

write_episode(
    "s02_ep04_channel_tunnel", 4,
    "1994 英吉利海峡隧道 · 50公里海底盲挖的精准握手",
    "经纬卷宗 · 第二季 第 04 期", "50.9°N 1.6°E · 50.46km · 1988–1994",
    ["01 盲挖奇迹", "02 导向原理", "03 岩层暗战", "04 贯通握手", "05 精度典范"],
    ["30厘米","8厘米","莎士比亚崖","桑加特","11台","50.46公里","激光经纬仪","千斤顶","三洞并联","泄压管","15米","土压平衡","50毫米","握手","37.9公里","46.5亿英镑","10名工人","1994年","津轻海峡"],
    EP04_CONSTS, EP04_ROWS, EP04_HTMLS,
)
write_episode(
    "s02_ep05_seikan_tunnel", 5,
    "1988 日本青函隧道 · 穿越津轻海峡断层带的十七年死磕",
    "经纬卷宗 · 第二季 第 05 期", "41.34°N 140.87°E · 53.85km · -240m",
    ["01 冠军反差", "02 探水注浆", "03 百米贯通", "04 账单维护", "05 尺度真相"],
    ["53.85公里","23.3公里","津轻海峡","1954年","1,430人","破碎断层","70吨","先导洞","水玻璃","100米","37.9公里","12倍","300亿日元","札幌","东京湾"],
    EP05_CONSTS, EP05_ROWS, EP05_HTMLS,
)
write_episode(
    "s02_ep06_tokyo_bay_aqua_line", 6,
    "1997 东京湾跨海公路 · 在繁忙海湾把大桥与海底隧道硬接在一起",
    "经纬卷宗 · 第二季 第 06 期", "35.5°N 139.9°E · 23.7km · 桥隧组合",
    ["01 空间死锁", "02 盾构防撞", "03 天价悖论", "04 海萤地标", "05 三难平衡"],
    ["海萤人工岛","100公里","90分钟","羽田机场","9.6公里","14.14米","泥浆管","风之塔","防撞护岸","防水接缝","15分钟","1.44万亿日元","5,050日元","800日元","长江三峡"],
    EP06_CONSTS, EP06_ROWS, EP06_HTMLS,
)
write_episode(
    "s02_ep08_itapu_dam", 8,
    "1984 伊泰普水电站 · 一条巴拉那河重塑南美两国电力版图",
    "经纬卷宗 · 第二季 第 08 期", "25.41°S 54.59°W · 14.0GW · 50/60Hz",
    ["01 跨国死局", "02 改道换流", "03 峰值交接", "04 瀑布生态", "05 命运共坝"],
    ["伊泰普","举世闻名","1973年","5,000万吨","50赫兹","600千伏","800公里","118米","750兆瓦","14吉瓦","1,031亿度","1,118亿度","瓜伊拉瀑布","2023年","阿斯旺高坝"],
    EP08_CONSTS, EP08_ROWS, EP08_HTMLS,
)
