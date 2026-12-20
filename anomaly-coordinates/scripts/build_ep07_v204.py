#!/usr/bin/env python3
"""
Build EP.07 v204 (Three Gorges Dam):
  - Fixed documentary narrative arc:
      Act 1 (01 巨坝三难): Immediately establishes the core 3-goal conflict (防洪 × 发电 × 通航)
      Act 2 (02 重力坝原理): Concrete gravity dam forces + granite bedrock lock + ski-jump spillway
      Act 3 (03 船舶上下行): Strict non-looping 5-stage ship lock (UP 1->3, UP 3->5, DOWN 5->1) + vertical ship lift
      Act 4 (04 汛期悖论): Pays off the flood-head paradox as the climax proof of the 3-goal tradeoff
      Act 5 (05 江河节拍): Annual schedule + handover to Itaipu Dam
  - Voice-Synced Spotlight Highlighting (讲到哪，亮到哪!) using exact WordBoundary t1/t2/t3 triggers
"""
import json
import re
from pathlib import Path

EP_DIR = Path(__file__).resolve().parent.parent / "data" / "episodes" / "s02_ep07_three_gorges_dam"

CHAPTERS = ["01 巨坝三难", "02 重力坝原理", "03 船舶上下行", "04 汛期悖论", "05 江河节拍"]
ROWS = [
    ("S01", "S01_HOOK_175M", "01 巨坝三难",
     "185米混凝土巨坝横亘长江三斗坪，|把上游水位抬升至175米，足足高出下游110多米！",
     "一百八十五米混凝土巨坝横亘长江三斗坪，把上游水位抬升至一百七十五米，足足高出下游一百一十多米！",
     {"t1": "185米", "t2": "175米", "t3": "110多米"}),
    ("S02", "S02_THREE_CONFLICT", "01 巨坝三难",
     "它要同时摆平三件天生打架的事：|防洪要压低水位，发电要抬高落差，通航还要稳住百米水路！",
     "它要同时摆平三件天生打架的事：防洪要压低水位，发电要抬高落差，通航还要稳住百米水路！",
     {"t1": "防洪", "t2": "发电", "t3": "通航"}),
    ("S03", "S03_SCALE_BASE", "01 巨坝三难",
     "1994年开工、2006年全线到顶，全长2.3公里、|浇筑2,720万方混凝土，蓄起393亿方巨型水库。",
     "一九九四年开工、二零零六年全线到顶，全长二点三公里、浇筑两千七百二十万方混凝土，蓄起三百九十三亿方巨型水库。",
     {"t1": "2.3公里", "t2": "2,720万方", "t3": "393亿方"}),
    ("S04", "S04_GRAVITY_FORCE", "02 重力坝原理",
     "大坝凭什么顶住393亿方江水的恐怖推力？|全靠海量混凝土自重压在坝底，产生巨大底面摩擦力！",
     "大坝凭什么顶住三百九十三亿方江水的恐怖推力？全靠海量混凝土自重压在坝底，产生巨大底面摩擦力！",
     {"t1": "推力", "t2": "自重", "t3": "摩擦力"}),
    ("S05", "S05_BEDROCK_LOCK", "02 重力坝原理",
     "水平水推力与垂直自重合成斜向合力，|稳稳压进整块三斗坪花岗岩基岩，把大坝死死锁住！",
     "水平水推力与垂直自重合成斜向合力，稳稳压进整块三斗坪花岗岩基岩，把大坝死死锁住！",
     {"t1": "水平水推力", "t2": "垂直自重", "t3": "斜向合力"}),
    ("S06", "S06_SPILLWAY", "02 重力坝原理",
     "巨量泄洪怎么不冲垮下游河床？|高速水流经向上翘起的鼻坎挑射腾空，化作漫天水雾空中消能！",
     "巨量泄洪怎么不冲垮下游河床？高速水流经向上翘起的鼻坎挑射腾空，化作漫天水雾，在空中耗散动能！",
     {"t1": "泄洪", "t2": "鼻坎", "t3": "水雾"}),
    ("S07", "S07_FLOOD_SHAVE", "02 重力坝原理",
     "2010年首次蓄满175米，库区绵延660公里，|预留221.5亿方防洪库容，汛期先拦洪峰护住荆江下游。",
     "二零一零年首次蓄满一百七十五米，库区绵延六百六十公里，预留两百二十一点五亿方防洪库容，汛期先拦洪峰护住荆江下游。",
     {"t1": "660公里", "t2": "221.5亿方", "t3": "荆江下游"}),
    ("S08", "S08_PASSAGE_MAP", "03 船舶上下行",
     "110多米高的大坝横在江心，船队怎么翻越？|三峡给出两套绝招：大船爬楼梯，小船坐电梯！",
     "一百一十多米高的大坝横在江心，船队怎么翻越？三峡给出两套绝招：大船爬楼梯，小船坐电梯！",
     {"t1": "爬楼梯", "t2": "坐电梯"}),
    ("S09", "S09_LOCK_UP_1_3", "03 船舶上下行",
     "先看万吨大船上行：船驶入第1级，关闭下游人字门，|地下廊道充水至与第2级持平，再开上游门驶入下一级！",
     "先看万吨大船上行：船驶入第一级，关闭下游人字门，地下输水廊道充水至与第二级持平，再开上游门驶入下一级！",
     {"t1": "人字门", "t2": "充水", "t3": "下一级"}),
    ("S10", "S10_LOCK_UP_3_5", "03 船舶上下行",
     "利用连通器原理一格一格注水抬升，|连爬五级水上台阶后打开上游大门，稳稳驶入175米高水位库区！",
     "利用连通器原理，一格一格注水抬升，连爬五级水上台阶后，打开上游大门，稳稳驶入一百七十五米高水位库区！",
     {"t1": "连通器", "t2": "五级", "t3": "175米"}),
    ("S11", "S11_LOCK_DOWN", "03 船舶上下行",
     "下行船则完全反向：从第5级逐级打开廊道泄水降落水位，|像下楼梯一样托回下游江面，全程约三到四小时。",
     "下行船则完全反向：从第五级逐级打开廊道泄水降落水位，像下楼梯一样托回下游江面，全程大约三到四个小时。",
     {"t1": "第5级", "t2": "泄水", "t3": "下游"}),
    ("S12", "S12_LIFT_ENTRY", "03 船舶上下行",
     "2015年完工的垂直升船机，让3,000吨客货船直接坐电梯：|船驶入满水承船厢，两侧巨型平衡重完美抵消自重！",
     "二零一五年完工的垂直升船机，让三千吨客货船直接坐电梯：船驶入满水承船厢，两侧巨型平衡重完美抵消自重！",
     {"t1": "承船厢", "t2": "平衡重"}),
    ("S13", "S13_LIFT_CLIMB", "03 船舶上下行",
     "四座塔柱上的电机驱动齿轮齿条同步攀升，|短短约40分钟，承船厢就能单程垂直抬升百米直达上游！",
     "四座塔柱上的电机，驱动齿轮齿条同步攀升，短短约四十分钟，承船厢就能单程垂直抬升百米，直达上游！",
     {"t1": "齿轮齿条", "t2": "40分钟"}),
    ("S14", "S14_CAP_225GW", "04 汛期悖论",
     "发电同样惊人：34台机组在2007年超越伊泰普，|2012年定格22.5吉瓦世界第一，单年发电破千亿度！",
     "发电同样惊人：三十四台机组在二零零七年超越伊泰普，二零一二年定格二十二点五吉瓦世界第一，单年发电破千亿度！",
     {"t1": "2007年", "t2": "22.5吉瓦"}),
    ("S15", "S15_PARADOX_2009", "04 汛期悖论",
     "可既然这么强，为什么2009年汛期流量超每秒24,000方，|28台机组全开，反而只发16,100兆瓦？",
     "可既然这么强，为什么二零零九年汛期流量超过每秒两万四千方，二十八台机组全开，反而只发一万六千一百兆瓦？",
     {"t1": "24,000", "t2": "16,100兆瓦"}),
    ("S16", "S16_HEAD_PHYSICS", "04 汛期悖论",
     "答案就在三难博弈里：汛期防洪必须压低上游，|泄洪又抬高了下游，导致落差水头缩水——发电更靠落差！",
     "答案就在三难博弈里：汛期防洪必须压低上游，泄洪又抬高了下游，导致落差水头缩水，水电更靠上下游落差！",
     {"t1": "压低上游", "t2": "抬高", "t3": "落差水头"}),
    ("S17", "S17_SCHEDULE_COST", "05 江河节拍",
     "三峡靠这套年度调度日历，平衡了防洪、发电与通航，|尽管伴随年均四千万吨泥沙淤积，但它终究在一国之内完成了统一调度。",
     "三峡靠这套年度调度日历，平衡了防洪、发电与通航，尽管伴随年均四千万吨泥沙淤积，但它终究在一个国家内部，完成了统一调度。",
     {"t1": "防洪", "t2": "发电"}),
    ("S18", "S18_OUTRO_ITAIPU", "05 江河节拍",
     "可如果一条同样狂暴的大河，横在两个电网频率都不同的国家之间呢？|下一站南美巴拉那河：伊泰普曾稳坐世界第一，直到被三峡超越！",
     "可如果一条同样狂暴的大河，横在两个电网频率都完全不同的国家之间呢？下一站，南美巴拉那河：巴西与巴拉圭共建的伊泰普，曾稳坐世界第一二十年，直到被三峡超越！",
     {"t1": "伊泰普", "t2": "被三峡超越"}),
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
print("[OK] Wrote EP07 v204 18-scene storyboard (Act 1=Theme, Act 4=Flood Paradox)")

rb_path = EP_DIR / "render_phase_b.py"
rb_txt = rb_path.read_text(encoding="utf-8")
new_req = 'REQUIRED_SUB_TERMS = ["185米","175米","防洪","发电","通航","393亿方","摩擦力","花岗岩基岩","鼻坎","660公里","上行","下行","平衡重","40分钟","22.5吉瓦","16,100兆瓦","落差水头","被三峡超越"]'
rb_txt = re.sub(r"REQUIRED_SUB_TERMS\s*=\s*\[[^\]]+\]", new_req, rb_txt, count=1)
rb_path.write_text(rb_txt, encoding="utf-8")
print("[OK] Updated REQUIRED_SUB_TERMS")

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
        chapters: ["01 巨坝三难", "02 重力坝原理", "03 船舶上下行", "04 汛期悖论", "05 江河节拍"],
        chapterIdx: __CH__,
        epTag: "经纬卷宗 · 第二季 第 07 期",
        epSub: "30.82°N 111.00°E · 22.5GW · 175m",
        motion: "__MOTION__",
        defaultLen: 9.5,
        noWrap: true,
        stages: __STAGES__,
        draw(t, { ctx, kit, qs, map, PAGE_LEN }) {
          const T1 = Number(qs.get("t1")) || 1.5;
          const T2 = Number(qs.get("t2")) || 4.2;
          const T3 = Number(qs.get("t3")) || 6.8;
__BODY__
        },
      });
    })();
  </script>
</body>
</html>
"""

SCENES_HTML = [
    # S01: Act 1 Hook — voice-synced spotlight on dam -> upstream 175m -> downstream 110m drop
    (0, "zoomIn", "[{ center: [111.03, 30.81], zoom: 11.4, pitch: 28, bearing: -8 }]", r"""
        const pD = map.project(DAM), pUp = map.project([110.88, 30.86]), pDn = map.project([111.18, 30.76]);
        const pulse = 0.72 + 0.28 * Math.sin(t * 9.0);
        kit.drawTargetPing(pD.x, pD.y, t, 1, 56);
        kit.drawPill(pD.x, pD.y + 38, "三斗坪坝址 · 185m 混凝土巨坝", COLORS.gold, 1);
        kit.drawGeoLabel(pUp.x, pUp.y, "上游 175m 库区", "UPSTREAM RESERVOIR", {
          size: (t >= T2 && t < T3) ? 31 : 27, isWater: true, alpha: (t >= T2 && t < T3) ? pulse : 0.92
        });
        kit.drawGeoLabel(pDn.x, pDn.y, "下游宜昌江段", "DOWNSTREAM · 落差 110+m", {
          size: t >= T3 ? 31 : 27, isWater: true, alpha: t >= T3 ? pulse : 0.92
        });
        kit.drawEnclosedCard(500, 54, 404, "超级坐标 // 三峡大坝", [
          { text: "185m 混凝土巨坝 · 抬升上游至 175m", color: COLORS.gold },
          { text: "上下游水位差高达 110+ 米", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    # S02: Core Theme — 3 conflicting goals spotlight one-by-one as spoken!
    (0, "panRight", "[{ center: [111.003, 30.823], zoom: 11.8, pitch: 26, bearing: 4 }]", r"""
        kit.drawSatelliteTint(0.30);
        const active = t >= T3 ? 2 : (t >= T2 ? 1 : (t >= T1 ? 0 : -1));
        const cards = [
          { idx: 0, x: 56,  col: COLORS.red,  t: "01 // 防洪", s1: "汛期压低水位", s2: "腾空防洪库容" },
          { idx: 1, x: 344, col: COLORS.gold, t: "02 // 发电", s1: "抬高上游落差", s2: "保持高水头满发" },
          { idx: 2, x: 632, col: COLORS.cyan, t: "03 // 通航", s1: "稳住江面水流", s2: "翻越百米水位差" },
        ];
        const pulse = 0.65 + 0.35 * Math.sin(t * 9.0);
        for (const c of cards) {
          const lit = (active === c.idx);
          ctx.save();
          ctx.globalAlpha = lit ? 1.0 : 0.88;
          if (lit) { ctx.shadowColor = c.col; ctx.shadowBlur = 24 * pulse; }
          ctx.fillStyle = lit ? "rgba(14, 28, 52, 0.94)" : "rgba(8, 15, 28, 0.84)";
          ctx.fillRect(c.x, 226, 268, 178);
          ctx.strokeStyle = c.col; ctx.lineWidth = lit ? 3.8 : 1.6;
          ctx.strokeRect(c.x, 226, 268, 178);
          ctx.shadowBlur = 0;
          ctx.font = `900 22px ${SANS}`; ctx.fillStyle = c.col; ctx.textAlign = "left";
          ctx.fillText(c.t, c.x + 20, 268);
          ctx.font = `700 18px ${SANS}`; ctx.fillStyle = "#f8fafc";
          ctx.fillText(c.s1, c.x + 20, 316);
          ctx.font = `700 15px ${SANS}`; ctx.fillStyle = "#cbd5e1";
          ctx.fillText(c.s2, c.x + 20, 352);
          ctx.restore();
        }
        kit.drawEnclosedCard(36, 54, 460, "本期核心命题 // 三难物理博弈", [
          { text: "防洪 × 发电 × 通航 — 三件事天生互相打架", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S03: Scale base — spotlight 2.3km -> 2720万方 -> 393亿方
    (0, "panLeft", "[{ center: [111.003, 30.823], zoom: 12.6, pitch: 24, bearing: -4 }]", r"""
        kit.drawSatelliteTint(0.24);
        const pD = map.project(DAM);
        kit.drawTargetPing(pD.x, pD.y, t, 1, 48);
        const items = [
          { y: 210, lit: t >= T1 && t < T2, done: t >= T2, col: COLORS.cyan, lbl: "坝轴全长：2.3 公里" },
          { y: 292, lit: t >= T2 && t < T3, done: t >= T3, col: COLORS.gold, lbl: "浇筑混凝土：2,720 万立方米" },
          { y: 374, lit: t >= T3,           done: false,   col: COLORS.red,  lbl: "总蓄水库容：393 亿立方米" },
        ];
        const pulse = 0.65 + 0.35 * Math.sin(t * 9.0);
        for (const it of items) {
          ctx.save();
          ctx.globalAlpha = it.lit ? 1.0 : 0.88;
          if (it.lit) { ctx.shadowColor = it.col; ctx.shadowBlur = 22 * pulse; }
          ctx.fillStyle = it.lit ? "rgba(14, 28, 52, 0.94)" : "rgba(8, 15, 28, 0.84)";
          ctx.fillRect(52, it.y, 430, 62);
          ctx.strokeStyle = it.col; ctx.lineWidth = it.lit ? 3.6 : 1.5;
          ctx.strokeRect(52, it.y, 430, 62);
          ctx.font = `900 22px ${SANS}`; ctx.fillStyle = it.col; ctx.textAlign = "left";
          ctx.fillText(it.lbl, 72, it.y + 39);
          ctx.restore();
        }
        kit.drawEnclosedCard(36, 54, 440, "工程基座 // 1994–2006", [
          { text: "1994 年开工 · 2006 年大坝全线浇筑到顶", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S04: Gravity Dam Force — VOICE-SYNCED SPOTLIGHT (pressure -> weight -> friction!)
    (1, "zoomIn", "[{ center: [111.003, 30.823], zoom: 13.0, pitch: 22, bearing: -4 }]", r"""
        kit.drawSatelliteTint(0.26);
        const focus = t >= T3 ? "friction" : (t >= T2 ? "weight" : (t >= T1 ? "pressure" : "none"));
        window.BlueprintFX.drawGravityDam(ctx, 48, 176, 856, 334, t, { mode: "force", focus });
        kit.drawEnclosedCard(36, 52, 460, "挡水原理 1/2 // 混凝土重力坝", [
          { text: "① 静水推力 → ② 巨量自重 → ③ 底面抗滑摩擦", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S05: Granite Bedrock Lock — VOICE-SYNCED SPOTLIGHT (pressure -> weight -> resultant!)
    (1, "panLeft", "[{ center: [111.003, 30.823], zoom: 13.2, pitch: 24, bearing: 4 }]", r"""
        kit.drawSatelliteTint(0.26);
        const focus = t >= T3 ? "resultant" : (t >= T2 ? "weight" : "pressure");
        window.BlueprintFX.drawGravityDam(ctx, 48, 176, 856, 334, t + 1.5, { mode: "force", focus });
        kit.drawEnclosedCard(36, 52, 460, "基岩锁止 // 花岗岩地基", [
          { text: "水推力 × 自重合成斜向合力 · 压入花岗岩基岩", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S06: Ski-Jump Spillway — VOICE-SYNCED SPOTLIGHT (flow -> flip-bucket -> mist!)
    (1, "panRight", "[{ center: [111.003, 30.823], zoom: 13.4, pitch: 24, bearing: -6 }]", r"""
        kit.drawSatelliteTint(0.26);
        const focus = t >= T3 ? "mist" : (t >= T2 ? "bucket" : "flow");
        window.BlueprintFX.drawGravityDam(ctx, 48, 176, 856, 334, t, { mode: "spillway", focus });
        kit.drawEnclosedCard(36, 52, 460, "泄洪原理 2/2 // 鼻坎挑流消能", [
          { text: "① 泄洪出流 → ② 鼻坎挑射 → ③ 水雾空中消能", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S07: 660km Reservoir — VOICE-SYNCED SPOTLIGHT (660km -> 221.5亿方 -> 荆江下游)
    (1, "panLeft", "[{ center: [108.9, 30.3], zoom: 6.4, pitch: 22, bearing: 0 }]", r"""
        const pD = map.project(DAM), pC = map.project(CHONGQING), pY = map.project(YICHANG);
        const pulse = 0.72 + 0.28 * Math.sin(t * 9.0);
        kit.drawArc(CHONGQING, DAM, clamp(t / 2.2, 0, 1), { color: COLORS.cyan, width: 4 });
        kit.drawTargetPing(pD.x, pD.y, t, 1, 46);
        kit.drawGeoLabel(pC.x + 120, pC.y - 36, "660 公里三峡库区", "221.5 亿方防洪库容", {
          size: (t >= T1 && t < T3) ? 30 : 27, isWater: true, alpha: (t >= T1 && t < T3) ? pulse : 0.92
        });
        kit.drawGeoLabel(pY.x + 80, pY.y + 42, "荆江下游防洪区", "DOWNSTREAM FLOODPLAIN", {
          size: t >= T3 ? 30 : 27, accent: COLORS.gold, alpha: t >= T3 ? pulse : 0.92
        });
        kit.drawEnclosedCard(36, 54, 420, "拦峰错峰 // FLOOD CONTROL", [
          { text: "2010 年蓄满 175m · 预留 221.5 亿方防洪库容", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S08: Satellite locations of 5-stage locks & ship lift — voice-synced!
    (2, "zoomIn", "[{ center: [111.005, 30.826], zoom: 13.2, pitch: 26, bearing: -12 }]", r"""
        const pL = map.project(LOCKS), pS = map.project(LIFT);
        kit.drawTargetPing(pL.x, pL.y, t, 1, (t >= T1 && t < T2) ? 58 : 42);
        kit.drawPill(pL.x + 12, pL.y - 38, "北岸：双线五级船闸（大船爬楼梯）", COLORS.gold, 1);
        kit.drawTargetPing(pS.x, pS.y, t, 1, t >= T2 ? 58 : 42);
        kit.drawPill(pS.x - 16, pS.y + 40, "南侧：垂直升船机（小船坐电梯）", COLORS.cyan, 1);
        kit.drawEnclosedCard(36, 54, 410, "翻越 113m 落差 // TWO SYSTEMS", [
          { text: "万吨船队爬五级楼梯 · 3,000吨船坐垂直电梯", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S09: 5-Stage Lock UP (1 -> 3, strict one-way non-looping!)
    (2, "panRight", "[{ center: [111.008, 30.834], zoom: 13.8, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawFiveStageLock(ctx, 48, 176, 856, 334, t, {
          dir: "up", startStage: 0, endStage: 2, dur: PAGE_LEN, exitAtEnd: false
        });
        kit.drawEnclosedCard(36, 52, 460, "上行原理 1/2 // 连通器充水平水", [
          { text: "关人字门 → 地下廊道充水平水 → 开门进下一级", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S10: 5-Stage Lock UP (3 -> 5 + Exit to 175m Reservoir, strict one-way!)
    (2, "panRight", "[{ center: [111.008, 30.834], zoom: 13.8, pitch: 22, bearing: 4 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawFiveStageLock(ctx, 48, 176, 856, 334, t, {
          dir: "up", startStage: 2, endStage: 4, dur: PAGE_LEN, exitAtEnd: true
        });
        kit.drawEnclosedCard(36, 52, 460, "上行原理 2/2 // 逐级登顶 175m 库区", [
          { text: "一格一格注水抬升（第 3→5 级）· 驶入上游", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S11: 5-Stage Lock DOWN (5 -> 1 + Exit Downstream, strict one-way!)
    (2, "panLeft", "[{ center: [111.008, 30.834], zoom: 13.8, pitch: 22, bearing: -4 }]", r"""
        kit.drawSatelliteTint(0.26);
        window.BlueprintFX.drawFiveStageLock(ctx, 48, 176, 856, 334, t, {
          dir: "down", startStage: 4, endStage: 0, dur: PAGE_LEN, exitAtEnd: true
        });
        kit.drawEnclosedCard(36, 52, 460, "下行原理 // 逐级泄水降船（5→1级）", [
          { text: "反向逐级泄水降落 · 全程约 3~4 小时回下游", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S12: Vertical Ship Lift Entry — VOICE-SYNCED SPOTLIGHT (chamber -> counterweight!)
    (2, "zoomIn", "[{ center: [110.999, 30.818], zoom: 14.2, pitch: 24, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        const focus = t >= T2 ? "counterweight" : "chamber";
        window.BlueprintFX.drawVerticalShipLift(ctx, 48, 176, 856, 334, t, {
          mode: "entry", dur: PAGE_LEN, focus
        });
        kit.drawEnclosedCard(36, 52, 460, "垂直升船机 1/2 // 进厢与平衡重", [
          { text: "① 驶入满水承船厢 → ② 两侧平衡重等重配平", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S13: Vertical Ship Lift One-Way Climb 0%->100% — VOICE-SYNCED SPOTLIGHT (gears -> full climb!)
    (2, "zoomOut", "[{ center: [110.999, 30.818], zoom: 14.2, pitch: 24, bearing: 4 }]", r"""
        kit.drawSatelliteTint(0.26);
        const focus = t < T2 ? "gears" : "all";
        window.BlueprintFX.drawVerticalShipLift(ctx, 48, 176, 856, 334, t, {
          mode: "lift", dur: PAGE_LEN, focus
        });
        kit.drawEnclosedCard(36, 52, 460, "垂直升船机 2/2 // 40 分钟单程直达", [
          { text: "齿轮齿条驱动 · 承船厢单程 62m→175m 直达上游", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S14: 22.5 GW World #1 — voice-synced bars!
    (3, "panRight", "[{ center: [111.003, 30.823], zoom: 11.8, pitch: 24, bearing: 6 }]", r"""
        kit.drawSatelliteTint(0.28);
        const u1 = EASE.power2Out(clamp(t / 1.5, 0, 1));
        const u2 = EASE.power2Out(clamp((t - T1 + 0.6) / 1.5, 0, 1));
        const u3 = EASE.power2Out(clamp((t - T2 + 0.6) / 1.5, 0, 1));
        const bars = [
          { x: 160, h: 92 * u1,  col: COLORS.cyan, lbl: "2006: 9.8 GW",  lit: t < T1 },
          { x: 380, h: 136 * u2, col: COLORS.gold, lbl: "2007: 14.1 GW", lit: t >= T1 && t < T2 },
          { x: 600, h: 214 * u3, col: "#10b981",   lbl: "2012: 22.5 GW ★", lit: t >= T2 },
        ];
        for (const b of bars) {
          ctx.save(); ctx.globalAlpha = b.lit ? 1.0 : 0.85;
          if (b.lit) { ctx.shadowColor = b.col; ctx.shadowBlur = 22 * (0.65 + 0.35 * Math.sin(t * 9.0)); }
          ctx.fillStyle = b.col; ctx.fillRect(b.x, 452 - b.h, 130, b.h);
          ctx.restore();
          if (b.h > 8) kit.drawPill(b.x + 65, 470, b.lbl, b.col, 1);
        }
        kit.drawEnclosedCard(36, 54, 440, "世界第一水电站 // 22.5 GW", [
          { text: "34 台机组 · 2007 超越伊泰普 · 单年破千亿度", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S15: Flood-Head Paradox Climax — voice-synced left flow bar -> right output alarm!
    (3, "panLeft", "[{ center: [111.003, 30.823], zoom: 12.2, pitch: 24, bearing: -4 }]", r"""
        kit.drawSatelliteTint(0.28);
        const u1 = EASE.power2Out(clamp((t - T1 + 0.8) / 1.6, 0, 1));
        const u2 = EASE.power2Out(clamp((t - T2 + 0.8) / 1.6, 0, 1));
        const bx = 120, by = 212, bw = 740, bh = 264;
        window.BlueprintFX.viewport(ctx, bx, by, bw, bh, "2009 汛期反常识实测 // 为什么水越多反而发不满？", "PARADOX");
        ctx.save(); ctx.globalAlpha = t >= T2 ? 0.85 : 1.0;
        ctx.fillStyle = "rgba(56,189,248,0.85)"; ctx.fillRect(bx + 140, by + 224 - 165 * u1, 150, 165 * u1);
        ctx.restore();
        if (u1 > 0.1) kit.drawPill(bx + 215, by + 236, "洪峰流量 > 24,000 m³/s ↑", COLORS.cyan, 1);
        ctx.save(); ctx.globalAlpha = t >= T2 ? 1.0 : 0.82;
        if (t >= T2) { ctx.shadowColor = COLORS.red; ctx.shadowBlur = 22 * (0.65 + 0.35 * Math.sin(t * 9.0)); }
        ctx.fillStyle = "rgba(239,68,68,0.88)"; ctx.fillRect(bx + 440, by + 224 - 102 * u2, 150, 102 * u2);
        ctx.restore();
        if (u2 > 0.1) kit.drawPill(bx + 515, by + 236, "28 台全开仅 16,100 MW ↓", COLORS.red, 1);
        kit.drawEnclosedCard(36, 54, 460, "高潮悬念 // 汛期水多反而发不满", [
          { text: "2009 洪峰超 24,000 m³/s · 出力反受限", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    # S16: Head Physics Reveal — VOICE-SYNCED SPOTLIGHT (upstream drop -> downstream rise -> ΔH shrink!)
    (3, "zoomIn", "[{ center: [111.003, 30.823], zoom: 12.6, pitch: 22, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const uUp = EASE.power2Out(clamp((t - T1 + 0.4) / 2.2, 0, 1));
        const uDn = EASE.power2Out(clamp((t - T2 + 0.4) / 2.2, 0, 1));
        const bx = 48, by = 176, bw = 856, bh = 334;
        window.BlueprintFX.viewport(ctx, bx, by, bw, bh, "水电出力公式 P = ηρgQH · 三难博弈下的水头缩水", "ΔH SHRINKING");
        const ix = bx + 20, iy = by + 40, iw = bw - 40, ih = bh - 56;
        const baseY = iy + ih - 20, damX = ix + iw * 0.48;
        const upY = lerp(iy + 24, iy + 88, uUp);
        const dnY = lerp(baseY - 36, baseY - 108, uDn);
        window.BlueprintFX.fillWater(ctx, ix, upY, damX - ix, baseY - upY, t, { amp: 2.2 });
        window.BlueprintFX.fillWater(ctx, damX + 64, dnY, ix + iw - (damX + 64), baseY - dnY, t, { amp: 3.0, colTop: "rgba(239,68,68,0.48)" });
        window.BlueprintFX.fillConcrete(ctx, [[damX, baseY], [damX, iy + 12], [damX + 24, iy + 12], [damX + 66, baseY]]);
        if (t >= T1 && t < T2) {
          window.BlueprintFX.drawForceArrow(ctx, ix + 150, iy + 14, ix + 150, upY - 4, COLORS.red, "① 防洪压低上游水位 ↓", t, { lx: ix + 150, ly: iy + 12 });
        }
        if (t >= T2 && t < T3) {
          window.BlueprintFX.drawForceArrow(ctx, damX + 220, baseY - 14, damX + 220, dnY + 4, COLORS.red, "② 泄洪抬高下游尾水 ↑", t, { lx: damX + 220, ly: dnY - 22 });
        }
        const headM = Math.round(lerp(113, 72, (uUp + uDn) * 0.5));
        window.BlueprintFX.drawDimension(ctx, damX + 120, upY, damX + 120, dnY, `③ 有效落差 ΔH ≈ ${headM}m`, t >= T3 ? COLORS.gold : "#94a3b8");
        kit.drawEnclosedCard(36, 52, 460, "物理揭秘 // P = ηρgQH", [
          { text: "① 压低上游 + ② 抬高下游 → ③ 落差水头缩水", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S17: Sediment Cost + Annual Schedule — voice-synced flood vs power peaks!
    (4, "zoomOut", "[{ center: [111.003, 30.823], zoom: 9.8, pitch: 26, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        const u = EASE.power2Out(clamp(t / 3.0, 0, 1));
        const bx = 68, by = 188, bw = 816, bh = 286;
        window.BlueprintFX.viewport(ctx, bx, by, bw, bh, "三峡全年水位动态调度日历 // ANNUAL SCHEDULE", "145m ↔ 175m");
        const pts = [[bx+40,by+96],[bx+180,by+120],[bx+320,by+215],[bx+490,by+215],[bx+630,by+90],[bx+776,by+90]];
        ctx.save(); ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 4; ctx.beginPath();
        ctx.moveTo(pts[0][0], pts[0][1]);
        for (let i = 1; i < pts.length; i++) {
          const segU = clamp(u * (pts.length - 1) - (i - 1), 0, 1);
          if (segU <= 0) break;
          ctx.lineTo(lerp(pts[i-1][0], pts[i][0], segU), lerp(pts[i-1][1], pts[i][1], segU));
        }
        ctx.stroke(); ctx.restore();
        if (t >= T1 - 0.5) kit.drawPill(bx + 405, by + 238, "汛期 145m · 腾库防洪", COLORS.red, 1);
        if (t >= T2 - 0.5) kit.drawPill(bx + 650, by + 68, "枯期 175m · 高水头发电", COLORS.gold, 1);
        kit.drawEnclosedCard(36, 54, 460, "江河节拍 // 调度中枢", [
          { text: "年均 4,000 万吨泥沙淤积 · 一国之内统一调度", color: COLORS.cyan },
          { text: "防洪 × 发电 × 通航 · 写进日历的动态平衡", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S18: Outro Fly-line to Itaipu
    (4, "zoomOut", "[{ center: [28.0, 4.0], zoom: 1.55, pitch: 12, bearing: 0 }]", r"""
        const pB = map.project(ITAIPU);
        const u = EASE.power2Out(clamp(t / 3.0, 0, 1));
        kit.drawArc(DAM, ITAIPU, u, { color: COLORS.gold, width: 4 });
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
print(f"[OK] Generated {len(SCENES_HTML)} voice-synced spotlight v204 HTMLs for EP07!")
