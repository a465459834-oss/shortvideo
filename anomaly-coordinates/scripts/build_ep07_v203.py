#!/usr/bin/env python3
"""
Build focused v203 Three Gorges Dam (s02_ep07_three_gorges_dam):
  - 17 tight, purpose-driven scenes (~3:05 at rate=+0%, natural pauses, zero filler)
  - Bold cartographic geo labels on all satellite shots (上游 175m 库区 / 三斗坪坝址 / 下游宜昌江段)
  - STRICT ONE-WAY NON-LOOPING 5-stage ship lock (S09: 1->3, S10: 3->5+exit, S11: 5->1+exit)
    & vertical ship lift (S12: entry, S13: 0%->100% ascent)
"""
import json
import re
from pathlib import Path

EP_DIR = Path(__file__).resolve().parent.parent / "data" / "episodes" / "s02_ep07_three_gorges_dam"

CHAPTERS = ["01 汛期悖论", "02 重力坝原理", "03 船舶上下行", "04 发电与泥沙", "05 江河节拍"]
ROWS = [
    ("S01", "S01_HOOK_175M", "01 汛期悖论",
     "185米混凝土巨坝横亘长江三斗坪，|把上游水位抬升至175米，足足高出下游110多米！",
     "一百八十五米混凝土巨坝横亘长江三斗坪，把上游水位抬升至一百七十五米，足足高出下游一百一十多米！", {"t1": "175米"}),
    ("S02", "S02_PARADOX_2009", "01 汛期悖论",
     "可汛期却有个反常识悖论：2009年洪峰流量超每秒|24,000立方米，28台机组全开，反而只发16,100兆瓦！",
     "可汛期却有个反常识悖论：二零零九年洪峰流量超过每秒两万四千立方米，二十八台机组全开，反而只发一万六千一百兆瓦！", {"t1": "16,100兆瓦"}),
    ("S03", "S03_HEAD_PHYSICS", "01 汛期悖论",
     "为什么水越多反而发不满？水电靠流量，更靠上下游落差水头：|汛期防洪压低上游、泄洪抬高下游，落差水头缩水了！",
     "为什么水越多反而发不满？水电靠流量，更靠上下游落差水头：汛期防洪要压低上游、泄洪又抬高了下游，落差水头缩水了！", {"t1": "落差水头"}),
    ("S04", "S04_GRAVITY_FORCE", "02 重力坝原理",
     "大坝凭什么顶住393亿方江水的恐怖推力？|混凝土重力坝，全靠2,720万方混凝土自重产生巨大底面摩擦力！",
     "大坝凭什么顶住三百九十三亿方江水的恐怖推力？混凝土重力坝，全靠两千七百二十万方混凝土自重，产生巨大底面摩擦力！", {"t1": "重力坝"}),
    ("S05", "S05_BEDROCK_LOCK", "02 重力坝原理",
     "水平水推力与垂直自重合成斜向合力，|稳稳压进整块三斗坪花岗岩基岩，把整座大坝死死锁住绝不滑动！",
     "水平水推力与垂直自重合成斜向合力，稳稳压进整块三斗坪花岗岩基岩，把整座大坝死死锁住，绝不滑动！", {"t1": "花岗岩基岩"}),
    ("S06", "S06_SPILLWAY", "02 重力坝原理",
     "巨量泄洪时怎么不冲垮下游河床？|高速水流经向上翘起的鼻坎挑射腾空，化作漫天水雾在空中消能！",
     "巨量泄洪时怎么不冲垮下游河床？高速水流经向上翘起的鼻坎挑射腾空，化作漫天水雾，在空中耗散动能！", {"t1": "挑射腾空"}),
    ("S07", "S07_FLOOD_SHAVE", "02 重力坝原理",
     "2010年首次蓄满175米，库区绵延660公里，|预留221.5亿方防洪库容，汛期先拦洪峰再错峰下泄，护住荆江下游。",
     "二零一零年首次蓄满一百七十五米，库区绵延六百六十公里，预留两百二十一点五亿方防洪库容，汛期先拦洪峰再错峰下泄，护住荆江下游。", {"t1": "660公里"}),
    ("S08", "S08_PASSAGE_MAP", "03 船舶上下行",
     "110多米高的大坝横在江心，江上船队怎么翻越？|三峡给出两套绝招：大船爬楼梯，小船坐电梯！",
     "一百一十多米高的大坝横在江心，江上船队怎么翻越？三峡给出两套绝招：大船爬楼梯，小船坐电梯！", {"t1": "爬楼梯"}),
    ("S09", "S09_LOCK_UP_1_3", "03 船舶上下行",
     "先看万吨大船上行：船驶入第1级，关闭下游人字门，|地下廊道充水至与第2级持平，再开上游门驶入下一级！",
     "先看万吨大船上行：船驶入第一级，关闭下游人字门，地下输水廊道充水至与第二级持平，再开上游门驶入下一级！", {"t1": "上行"}),
    ("S10", "S10_LOCK_UP_3_5", "03 船舶上下行",
     "利用连通器原理一格一格注水抬升，|连爬五级水上台阶后打开上游大门，万吨船队稳稳驶入175米高水位库区！",
     "利用连通器原理，一格一格注水抬升，连爬五级水上台阶后，打开上游大门，万吨船队稳稳驶入一百七十五米高水位库区！", {"t1": "五级"}),
    ("S11", "S11_LOCK_DOWN", "03 船舶上下行",
     "下行船则完全反向：从第5级逐级打开廊道泄水降落水位，|像下楼梯一样稳稳托回下游江面，全程约三到四小时。",
     "下行船则完全反向：从第五级逐级打开廊道泄水降落水位，像下楼梯一样稳稳托回下游江面，全程大约三到四个小时。", {"t1": "下行"}),
    ("S12", "S12_LIFT_ENTRY", "03 船舶上下行",
     "2015年完工的垂直升船机，干脆让3,000吨客货船直接坐电梯：|船驶入满水承船厢，两侧巨型平衡重完美抵消自重！",
     "二零一五年完工的垂直升船机，干脆让三千吨客货船直接坐电梯：船驶入满水承船厢，两侧巨型平衡重完美抵消自重！", {"t1": "平衡重"}),
    ("S13", "S13_LIFT_CLIMB", "03 船舶上下行",
     "四座塔柱上的电机驱动齿轮齿条同步攀升，|短短约40分钟，承船厢就能单程垂直抬升百米直达上游航道！",
     "四座塔柱上的电机，驱动齿轮齿条同步攀升，短短约四十分钟，承船厢就能单程垂直抬升百米，直达上游航道！", {"t1": "40分钟"}),
    ("S14", "S14_CAP_225GW", "04 发电与泥沙",
     "坝后与地下厂房共装32台700兆瓦、2台50兆瓦机组，|2007年超越伊泰普、2012年定格22.5吉瓦，单年发电破千亿度！",
     "坝后与地下厂房，共装三十二台七百兆瓦、两台五十兆瓦机组，二零零七年超越伊泰普、二零一二年定格二十二点五吉瓦，单年发电破千亿度！", {"t1": "22.5吉瓦"}),
    ("S15", "S15_SEDIMENT_COST", "04 发电与泥沙",
     "巨大收益背后也有长期考题：每年约4,000万吨泥沙沉积库区，|淹没632平方公里伴随百万级移民，库岸微震至今严密监测。",
     "巨大收益背后也有长期考题：每年约四千万吨泥沙沉积库区，淹没六百三十二平方公里，伴随百万级移民，库岸微震至今严密监测。", {"t1": "4,000万吨"}),
    ("S16", "S16_THREE_GOALS", "05 江河节拍",
     "防洪要低水位、发电要高水头、通航要稳水流，|三峡不是一堵死墙，而是把大江四季律动写进日历的调度中枢！",
     "防洪要低水位、发电要高水头、通航要稳水流，三峡不是一堵死墙，而是把大江四季律动，写进日历的调度中枢！", {"t1": "调度中枢"}),
    ("S17", "S17_OUTRO_ITAIPU", "05 江河节拍",
     "下一站，南美巴拉那河：巴西与巴拉圭共建的伊泰普，|曾稳坐世界第一二十年，直到被三峡超越！",
     "下一站，南美巴拉那河：巴西与巴拉圭共建的伊泰普，曾稳坐世界第一二十年，直到被三峡超越！", {"t1": "被三峡超越"}),
]

scenes_json = []
for idx, (sid, code, ch, disp, tts, tr) in enumerate(ROWS):
    is_last = (idx == len(ROWS) - 1)
    next_ch = ROWS[idx + 1][2] if not is_last else ch
    tp = 500 if is_last else (420 if next_ch != ch else 260)
    scenes_json.append({
        "id": sid,
        "code": code,
        "chapter": ch,
        "voice_lead_ms": 80 if idx == 0 else 0,
        "tail_pause_ms": tp,
        "parts": [{
            "part_id": f"{sid}_P1",
            "rate": "+0%",
            "display_phrased": disp,
            "tts_sentence": tts,
        }],
        "triggers": tr,
    })

sb = {
    "episode_id": "s02_ep07_three_gorges_dam",
    "season": 2,
    "episode_number": 7,
    "title": "1994 长江三峡大坝 · 重力坝力学、五级船闸与洪峰调度",
    "chapters": CHAPTERS,
    "pronunciation_overrides": {"地壳": "帝确", "陆壳": "陆确", "洋壳": "洋确"},
    "scenes": scenes_json,
}
(EP_DIR / "storyboard_v4.json").write_text(json.dumps(sb, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"[OK] Wrote focused 17-scene storyboard_v4.json for EP07")

# Update REQUIRED_SUB_TERMS in render_phase_b.py
rb_path = EP_DIR / "render_phase_b.py"
rb_txt = rb_path.read_text(encoding="utf-8")
new_req = 'REQUIRED_SUB_TERMS = ["185米","175米","16,100兆瓦","落差水头","重力坝","花岗岩基岩","挑射腾空","660公里","上行","下行","平衡重","40分钟","22.5吉瓦","4,000万吨","632平方公里","被三峡超越"]'
rb_txt = re.sub(r"REQUIRED_SUB_TERMS\s*=\s*\[[^\]]+\]", new_req, rb_txt, count=1)
rb_path.write_text(rb_txt, encoding="utf-8")
print("[OK] Updated REQUIRED_SUB_TERMS in render_phase_b.py")

# Generate all 17 upgraded HTML scenes
TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=1080, height=1920, initial-scale=1.0" />
  <title>经纬卷宗 · 第二季 第 07 期 __SID__</title>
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
      const DAM = [111.003, 30.823], LOCKS = [111.008, 30.834], LIFT = [110.999, 30.818],
            YICHANG = [111.28, 30.70], CHONGQING = [106.55, 29.56], ITAIPU = [-54.59, -25.41];

      window.MAP_V5.initTacticalScene({
        chapters: ["01 汛期悖论", "02 重力坝原理", "03 船舶上下行", "04 发电与泥沙", "05 江河节拍"],
        chapterIdx: __CH__,
        epTag: "经纬卷宗 · 第二季 第 07 期",
        epSub: "30.82°N 111.00°E · 22.5GW · 175m",
        motion: "__MOTION__",
        defaultLen: 9.5,
        noWrap: true,
        stages: __STAGES__,
        draw(t, { ctx, kit, qs, map, PAGE_LEN }) {
__BODY__
        },
      });
    })();
  </script>
</body>
</html>
"""

SCENES_HTML = [
    # S01: Bold geo labels + 185m dam hero
    (0, "zoomIn", "[{ center: [111.03, 30.81], zoom: 11.4, pitch: 28, bearing: -8 }]", r"""
        const pD = map.project(DAM), pUp = map.project([110.88, 30.86]), pDn = map.project([111.18, 30.76]);
        kit.drawGeoLabel(pUp.x, pUp.y, "上游 175m 库区", "UPSTREAM RESERVOIR", { size: 28, isWater: true });
        kit.drawGeoLabel(pDn.x, pDn.y, "下游宜昌江段", "DOWNSTREAM YANGTZE", { size: 28, isWater: true });
        kit.drawTargetPing(pD.x, pD.y, t, 1, 56);
        kit.drawPill(pD.x, pD.y + 38, "三斗坪坝址 · 185m 混凝土巨坝", COLORS.gold, 1);
        kit.drawEnclosedCard(500, 54, 404, "百米落差 // 175M HEAD", [
          { text: "上游蓄水 175 米 · 高出下游 110+ 米", color: COLORS.gold },
          { text: "装机 22.5 GW · 总库容 393 亿 m³", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    # S02: 2009 Flood Paradox
    (0, "panRight", "[{ center: [111.003, 30.823], zoom: 12.2, pitch: 24, bearing: 6 }]", r"""
        kit.drawSatelliteTint(0.28);
        const u = EASE.power2Out(clamp(t / 3.0, 0, 1));
        kit.drawEnclosedCard(36, 54, 460, "汛期悖论 // 2009 洪峰实测", [
          { text: "入库流量飙升 > 24,000 m³/s", color: COLORS.red },
          { text: "28 台机组全开 · 出力反降至 16,100 MW", color: COLORS.gold },
        ], COLORS.red, 1);
        const bx = 130, by = 225, bw = 720, bh = 240;
        window.BlueprintFX.viewport(ctx, bx, by, bw, bh, "2009 汛期实测反差 // FLOW vs OUTPUT", "PARADOX");
        const h1 = 155 * u, h2 = 104 * u;
        ctx.fillStyle = "rgba(56,189,248,0.78)"; ctx.fillRect(bx + 140, by + 205 - h1, 140, h1);
        ctx.fillStyle = "rgba(239,68,68,0.82)"; ctx.fillRect(bx + 420, by + 205 - h2, 140, h2);
        kit.drawPill(bx + 210, by + 215, "洪峰流量 24,000 m³/s ↑", COLORS.cyan, 1);
        kit.drawPill(bx + 490, by + 215, "实际出力 16,100 MW ↓", COLORS.red, 1);
    """),
    # S03: Head Physics (Strict One-Way ΔH shrinking animation)
    (0, "zoomIn", "[{ center: [111.003, 30.823], zoom: 12.6, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const u = EASE.power2Out(clamp(t / Math.max(2.0, PAGE_LEN - 1.2), 0, 1));
        const bx = 48, by = 176, bw = 856, bh = 334;
        window.BlueprintFX.viewport(ctx, bx, by, bw, bh, "水电出力公式 P = ηρgQH · 汛期落差水头缩水", "ΔH SHRINKING");
        const ix = bx + 20, iy = by + 40, iw = bw - 40, ih = bh - 56;
        const baseY = iy + ih - 20, damX = ix + iw * 0.48;
        const upY = lerp(iy + 24, iy + 86, u);      // Upstream drops from 175m -> 145m
        const dnY = lerp(baseY - 36, baseY - 108, u); // Downstream tailwater rises during flood release
        window.BlueprintFX.fillWater(ctx, ix, upY, damX - ix, baseY - upY, t, { amp: 2.2 });
        window.BlueprintFX.fillWater(ctx, damX + 64, dnY, ix + iw - (damX + 64), baseY - dnY, t, { amp: 3.0, colTop: "rgba(239,68,68,0.45)" });
        window.BlueprintFX.fillConcrete(ctx, [[damX, baseY], [damX, iy + 12], [damX + 24, iy + 12], [damX + 66, baseY]]);
        const headM = Math.round(lerp(113, 72, u));
        window.BlueprintFX.drawDimension(ctx, damX + 120, upY, damX + 120, dnY, `有效落差水头 ΔH ≈ ${headM}m`, COLORS.gold);
        kit.drawEnclosedCard(36, 52, 460, "物理真相 // P = ηρgQH", [
          { text: "汛期防洪压低上游 + 泄洪抬高下游", color: COLORS.cyan },
          { text: "落差水头 ΔH 缩水 → 单机出力受限", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S04: Gravity Dam Force Balance
    (1, "zoomIn", "[{ center: [111.003, 30.823], zoom: 13.0, pitch: 22, bearing: -4 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawGravityDam(ctx, 48, 176, 856, 334, t, "force");
        kit.drawEnclosedCard(36, 52, 460, "设计原理 1/2 // 混凝土重力坝", [
          { text: "393 亿方水平水推力随水深线性递增", color: COLORS.cyan },
          { text: "靠 2,720 万方混凝土自重产生抗滑摩擦", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S05: Granite Bedrock Lock
    (1, "panLeft", "[{ center: [111.003, 30.823], zoom: 13.2, pitch: 24, bearing: 4 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawGravityDam(ctx, 48, 176, 856, 334, t + 1.5, "force");
        kit.drawEnclosedCard(36, 52, 460, "基岩锁止 // 花岗岩地基", [
          { text: "水平水推力 × 垂直自重 → 斜向合力", color: COLORS.gold },
          { text: "稳稳压进整块三斗坪花岗岩基岩死死锁住", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    # S06: Ski-Jump Spillway Energy Dissipation
    (1, "panRight", "[{ center: [111.003, 30.823], zoom: 13.4, pitch: 24, bearing: -6 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawGravityDam(ctx, 48, 176, 856, 334, t, "spillway");
        kit.drawEnclosedCard(36, 52, 460, "设计原理 2/2 // 鼻坎挑流消能", [
          { text: "深孔与表孔高速水流经鼻坎挑射腾空", color: COLORS.cyan },
          { text: "化作漫天水雾空中耗散动能保护下游河床", color: COLORS.gold },
        ], COLORS.cyan, 1);
    """),
    # S07: 660km Reservoir & Flood Shaving
    (1, "panLeft", "[{ center: [108.9, 30.3], zoom: 6.4, pitch: 22, bearing: 0 }]", r"""
        const pD = map.project(DAM), pC = map.project(CHONGQING), pY = map.project(YICHANG);
        kit.drawGeoLabel(pC.x + 120, pC.y - 36, "660 公里三峡库区", "RESERVOIR · 221.5亿方防洪库容", { size: 26, isWater: true });
        kit.drawGeoLabel(pY.x + 80, pY.y + 42, "荆江下游防洪区", "DOWNSTREAM FLOODPLAIN", { size: 24, accent: COLORS.cyan });
        kit.drawArc(pC.x, pC.y, pD.x, pD.y, clamp(t / 2.2, 0, 1), COLORS.cyan, 4);
        kit.drawTargetPing(pD.x, pD.y, t, 1, 46);
        kit.drawEnclosedCard(36, 54, 420, "拦峰错峰 // FLOOD CONTROL", [
          { text: "2010 年首次蓄满 175 米 · 库长 660 km", color: COLORS.cyan },
          { text: "221.5 亿方防洪库容护住下游数百万人", color: COLORS.gold },
        ], COLORS.cyan, 1);
    """),
    # S08: Real Satellite Locations of 5-Stage Locks + Vertical Ship Lift
    (2, "zoomIn", "[{ center: [111.005, 30.826], zoom: 13.2, pitch: 26, bearing: -12 }]", r"""
        const pL = map.project(LOCKS), pS = map.project(LIFT), pD = map.project(DAM);
        kit.drawTargetPing(pL.x, pL.y, t, 1, 44);
        kit.drawTargetPing(pS.x, pS.y, t, 1, 44);
        kit.drawPill(pL.x + 12, pL.y - 38, "北岸：双线五级船闸（大船爬楼梯）", COLORS.gold, 1);
        kit.drawPill(pS.x - 16, pS.y + 40, "南侧：垂直升船机（小船坐电梯）", COLORS.cyan, 1);
        kit.drawEnclosedCard(36, 54, 410, "翻越 113m 落差 // TWO SYSTEMS", [
          { text: "万吨船队走五级船闸 · 3,000吨船坐升船机", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S09: 5-Stage Ship Lock UP (STRICT ONE-WAY: Stage 1 -> Stage 3, ZERO LOOPING!)
    (2, "panRight", "[{ center: [111.008, 30.834], zoom: 13.8, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawFiveStageLock(ctx, 48, 176, 856, 334, t, {
          dir: "up", startStage: 0, endStage: 2, dur: PAGE_LEN, exitAtEnd: false
        });
        kit.drawEnclosedCard(36, 52, 460, "上行原理 1/2 // 连通器充水平水", [
          { text: "关下游人字门 → 地下廊道充水与上级持平", color: COLORS.cyan },
          { text: "开上游门进下一级（第 1 级 → 第 3 级）", color: COLORS.gold },
        ], COLORS.cyan, 1);
    """),
    # S10: 5-Stage Ship Lock UP (STRICT ONE-WAY: Stage 3 -> Stage 5 + Exit to 175m Reservoir!)
    (2, "panRight", "[{ center: [111.008, 30.834], zoom: 13.8, pitch: 22, bearing: 4 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawFiveStageLock(ctx, 48, 176, 856, 334, t, {
          dir: "up", startStage: 2, endStage: 4, dur: PAGE_LEN, exitAtEnd: true
        });
        kit.drawEnclosedCard(36, 52, 460, "上行原理 2/2 // 逐级登顶 175m 库区", [
          { text: "一格一格注水抬升（第 3 级 → 第 5 级）", color: COLORS.gold },
          { text: "打开上游大门 · 万吨船队稳步驶入上游", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    # S11: 5-Stage Ship Lock DOWN (STRICT ONE-WAY: Stage 5 -> Stage 1 + Exit Downstream!)
    (2, "panLeft", "[{ center: [111.008, 30.834], zoom: 13.8, pitch: 22, bearing: -4 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawFiveStageLock(ctx, 48, 176, 856, 334, t, {
          dir: "down", startStage: 4, endStage: 0, dur: PAGE_LEN, exitAtEnd: true
        });
        kit.drawEnclosedCard(36, 52, 460, "下行原理 // 逐级泄水降船（5→1级）", [
          { text: "反向打开输水廊道逐级泄水降低水位", color: COLORS.cyan },
          { text: "全程约 3~4 小时平稳送船回归下游江面", color: COLORS.gold },
        ], COLORS.cyan, 1);
    """),
    # S12: Vertical Ship Lift Entry & Counterweight Balance (STRICT ONE-WAY ENTRY!)
    (2, "zoomIn", "[{ center: [110.999, 30.818], zoom: 14.2, pitch: 24, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawVerticalShipLift(ctx, 48, 176, 856, 334, t, {
          mode: "entry", dur: PAGE_LEN
        });
        kit.drawEnclosedCard(36, 52, 460, "垂直升船机 1/2 // 进厢与平衡重", [
          { text: "3,000 吨客货船驶入满水承船厢", color: COLORS.cyan },
          { text: "两侧巨型平衡重等重配平抵消绝大部分自重", color: COLORS.gold },
        ], COLORS.cyan, 1);
    """),
    # S13: Vertical Ship Lift One-Way Climb 0% -> 100% (STRICT ONE-WAY, ZERO OSCILLATION!)
    (2, "zoomOut", "[{ center: [110.999, 30.818], zoom: 14.2, pitch: 24, bearing: 4 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawVerticalShipLift(ctx, 48, 176, 856, 334, t, {
          mode: "lift", dur: PAGE_LEN
        });
        kit.drawEnclosedCard(36, 52, 460, "垂直升船机 2/2 // 40 分钟单程直达", [
          { text: "四塔柱齿轮齿条驱动 · 0%→100% 单程抬升", color: COLORS.gold },
          { text: "仅需约 40 分钟垂直跨越百米直达上游", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    # S14: 22.5 GW World #1 Capacity
    (3, "panRight", "[{ center: [111.003, 30.823], zoom: 11.8, pitch: 24, bearing: 6 }]", r"""
        kit.drawSatelliteTint(0.28);
        const u = EASE.power2Out(clamp(t / 3.0, 0, 1));
        const bars = [
          { x: 160, h: 92 * u, col: COLORS.cyan, lbl: "2006: 9.8 GW" },
          { x: 380, h: 136 * u, col: COLORS.gold, lbl: "2007: 14.1 GW" },
          { x: 600, h: 214 * u, col: "#10b981", lbl: "2012: 22.5 GW ★" },
        ];
        for (const b of bars) {
          ctx.fillStyle = b.col; ctx.globalAlpha = 0.84;
          ctx.fillRect(b.x, 452 - b.h, 130, b.h);
          ctx.globalAlpha = 1;
          kit.drawPill(b.x + 65, 470, b.lbl, b.col, 1);
        }
        kit.drawEnclosedCard(36, 54, 440, "世界最大水电站 // 22.5 GW", [
          { text: "32 台 700MW + 2 台 50MW · 单年发电破千亿度", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S15: Sediment & Cost Monitoring
    (3, "panLeft", "[{ center: [110.2, 30.8], zoom: 7.8, pitch: 22, bearing: -4 }]", r"""
        kit.drawSatelliteTint(0.26);
        kit.drawEnclosedCard(36, 54, 460, "长期考题 // SEDIMENT & MONITORING", [
          { text: "年均约 4,000 万吨泥沙沉积库区", color: COLORS.gold },
          { text: "淹没 632 km² · 百万移民 · 库岸微震持续监测", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    # S16: Three Goals Calendar
    (4, "zoomOut", "[{ center: [111.003, 30.823], zoom: 9.8, pitch: 26, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.24);
        const u = EASE.power2Out(clamp(t / 3.2, 0, 1));
        const bx = 68, by = 188, bw = 816, bh = 286;
        window.BlueprintFX.viewport(ctx, bx, by, bw, bh, "三峡全年水位动态调度日历 // ANNUAL SCHEDULE", "145m ↔ 175m");
        const pts = [[bx+40,by+96],[bx+180,by+120],[bx+320,by+215],[bx+490,by+215],[bx+630,by+90],[bx+776,by+90]];
        ctx.save(); ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 4; ctx.beginPath();
        const maxSeg = Math.max(1, Math.floor(u * (pts.length - 1)));
        ctx.moveTo(pts[0][0], pts[0][1]);
        for (let i = 1; i < pts.length; i++) {
          const segU = clamp(u * (pts.length - 1) - (i - 1), 0, 1);
          if (segU <= 0) break;
          ctx.lineTo(lerp(pts[i-1][0], pts[i][0], segU), lerp(pts[i-1][1], pts[i][1], segU));
        }
        ctx.stroke(); ctx.restore();
        kit.drawPill(bx + 405, by + 238, "汛期 145m 腾库防洪", COLORS.red, 1);
        kit.drawPill(bx + 700, by + 68, "枯期 175m 高水头满发", COLORS.gold, 1);
        kit.drawEnclosedCard(36, 54, 460, "江河节拍 // DYNAMIC SCHEDULING", [
          { text: "防洪低水位 × 发电高水头 × 通航稳水流", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S17: Outro Fly-line to Itaipu
    (4, "zoomOut", "[{ center: [28.0, 4.0], zoom: 1.55, pitch: 12, bearing: 0 }]", r"""
        const pA = map.project(DAM), pB = map.project(ITAIPU);
        const u = EASE.power2Out(clamp(t / 3.0, 0, 1));
        kit.drawArc(pA.x, pA.y, pB.x, pB.y, u, COLORS.gold, 4);
        if (u > 0.85) kit.drawTargetPing(pB.x, pB.y, t, 1, 52);
        kit.drawEnclosedCard(260, 56, 480, "NEXT DOSSIER // S02 EP.08", [
          { text: "南美伊泰普水电站 · 一坝双频 600kV 直流", color: COLORS.gold },
        ], COLORS.red, 1);
    """),
]

for old in EP_DIR.glob("map_v5_s*.html"):
    old.unlink()
for idx, (ch, motion, stages, body) in enumerate(SCENES_HTML, 1):
    sid = f"S{idx:02d}"
    html = (
        TEMPLATE
        .replace("__SID__", sid)
        .replace("__CH__", str(ch))
        .replace("__MOTION__", motion)
        .replace("__STAGES__", stages)
        .replace("__BODY__", body)
    )
    (EP_DIR / f"map_v5_{sid.lower()}.html").write_text(html, encoding="utf-8")
print(f"[OK] Generated {len(SCENES_HTML)} upgraded non-looping v203 HTMLs for EP07!")
