#!/usr/bin/env python3
"""
Generate upgraded v201 satellite-blended, zero-collision V5 HTML scenes for EP.03, EP.04, EP.05.
  - Strictly uses kit.drawSatelliteTint (<=0.30, ZERO pure-black/blue PPT!),
    kit.drawEnclosedCard (auto-clamped y>=52, x+w<=918, y+h<=520),
    kit.drawLeaderCallout & kit.drawPill (full AABB collision guard).
  - Top-right #ep-sub displays static global telemetry only (zero redundancy with HUD cards).
"""
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent / "data" / "episodes"

TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=1080, height=1920, initial-scale=1.0" />
  <title>__TITLE__</title>
  <link href="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css" rel="stylesheet" />
  <script src="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js"></script>
  <script src="/shared/map_v5_kit.js"></script>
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
        defaultLen: 5.5,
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


def write_ep(ep_id, ep_tag, ep_sub, chapters, consts, scenes):
    ep_dir = BASE / ep_id
    # Remove any leftover old scene HTMLs beyond len(scenes)
    for old in ep_dir.glob("map_v5_s*.html"):
        old.unlink()
    for idx, (ch, motion, stages, body) in enumerate(scenes, 1):
        sid = f"S{idx:02d}"
        html = (
            TEMPLATE
            .replace("__TITLE__", f"{ep_tag} {sid}")
            .replace("__CONSTS__", consts)
            .replace("__CHAPTERS__", chapters)
            .replace("__CH__", str(ch))
            .replace("__EPTAG__", ep_tag)
            .replace("__EPSUB__", ep_sub)
            .replace("__MOTION__", motion)
            .replace("__STAGES__", stages)
            .replace("__BODY__", body)
        )
        (ep_dir / f"map_v5_{sid.lower()}.html").write_text(html, encoding="utf-8")
    print(f"[OK] {ep_id}: generated {len(scenes)} satellite-blended v201 HTMLs")


# ==================== EP.03: Deep Sea Drilling Project (25 scenes) ====================
EP03_CONSTS = r"""
      const GOM=[-95.0,29.5], SCRIPPS=[-117.25,32.87], TAMU=[-96.34,30.62], BREMEN=[8.80,53.08],
            KOCHI=[133.53,33.56], UK=[-0.12,51.51], FRANCE=[2.35,48.86], USSR=[37.62,55.75],
            MAR_C=[-14.0,-24.0], SITE270=[178.5,-77.44], CHUNNEL=[1.50,51.02];
      const MAR_SITES=[[-28.5,-26.2],[-24.2,-25.6],[-20.5,-24.8],[-17.2,-24.2],[-14.6,-23.8],
                       [-12.8,-23.6],[-10.2,-24.1],[-7.0,-24.7],[-3.5,-25.4],[0.8,-26.0]];
      const DSDP_DOTS=[[-95,29],[-90,25],[-76,28],[-60,38],[-40,52],[-28,36],[-45,22],[-42,6],[-30,-14],
        [-18,-25],[-14,-24],[-8,-25],[-22,-34],[-18,2],[-20,28],[-14,40],[-118,28],[-140,42],[-155,22],
        [-148,-8],[-115,-12],[-102,8],[-160,34],[170,-15],[158,10],[148,25],[162,40],[52,12],[68,8],
        [58,-6],[82,-18],[86,4],[76,-28],[46,-22],[145,-56],[165,-64],[175,-72],[178,-77]];
      function drawShip(ctx,x,y,sc=1){
        ctx.save(); ctx.translate(x,y); ctx.scale(sc,sc);
        ctx.fillStyle="#1E293B"; ctx.strokeStyle=COLORS.gold; ctx.lineWidth=2;
        ctx.beginPath(); ctx.moveTo(-48,0); ctx.lineTo(40,0); ctx.lineTo(54,-10); ctx.lineTo(36,12); ctx.lineTo(-42,12); ctx.closePath(); ctx.fill(); ctx.stroke();
        ctx.strokeStyle=COLORS.cyan; ctx.lineWidth=2.2;
        ctx.beginPath(); ctx.moveTo(-9,0); ctx.lineTo(0,-46); ctx.lineTo(9,0); ctx.stroke();
        ctx.restore();
      }
"""

EP03_SCENES = [
    # S01 Hook: Zebra stripes on live South Atlantic ridge
    (0, "zoomIn", "[{ center: [-14.0, -24.0], zoom: 3.2, pitch: 26, bearing: -10 }]", r"""
        const pM = map.project(MAR_C);
        ctx.save(); ctx.translate(pM.x, pM.y); ctx.rotate(-0.14);
        const r = EASE.power2Out(clamp(t / 1.8, 0, 1));
        for (let k = -6; k <= 6; k++) {
          const a = clamp((r * 7 - Math.abs(k)) * 0.38, 0, 0.65);
          if (a <= 0.01) continue;
          ctx.fillStyle = Math.abs(k) % 2 === 0 ? `rgba(255,184,0,${a*0.42})` : `rgba(56,189,248,${a*0.34})`;
          ctx.fillRect(k * 26 - 10, -280, 20, 560);
        }
        ctx.strokeStyle = COLORS.red; ctx.lineWidth = 3.5;
        ctx.beginPath(); ctx.moveTo(0, -280); ctx.lineTo(0, 280); ctx.stroke();
        ctx.restore();
        kit.drawTargetPing(pM.x, pM.y, t, 1, 52);
        kit.drawEnclosedCard(520, 56, 386, "实证对位 // AGE MATCH", [
          { text: "磁条带正负花纹 × 岩芯实测年龄", color: COLORS.gold },
          { text: "大陆漂移 → 可验证坐标铁证", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    # S02 Glomar Challenger leaves Gulf of Mexico
    (0, "panRight", "[{ center: [-88.0, 27.0], zoom: 4.3, pitch: 24, bearing: 4 }]", r"""
        const pS = map.project(GOM), pE = map.project([-72.0, 25.5]);
        const u = EASE.power2Out(clamp(t / 3.2, 0, 1));
        ctx.save(); ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3; ctx.setLineDash([9, 6]);
        ctx.beginPath(); ctx.moveTo(pS.x, pS.y); ctx.lineTo(lerp(pS.x, pE.x, u), lerp(pS.y, pE.y, u)); ctx.stroke();
        ctx.setLineDash([]); ctx.restore();
        kit.drawTargetPing(pS.x, pS.y, t, 1, 44);
        drawShip(ctx, lerp(pS.x, pE.x, u), lerp(pS.y, pE.y, u) - 8, 0.85);
        kit.drawLeaderCallout(pS.x, pS.y, pS.x + 60, pS.y + 85, "墨西哥湾 · 示意海域", COLORS.cyan, "left", 1);
        kit.drawEnclosedCard(36, 54, 370, "DSDP 首航 // 1968.08.11", [
          { text: "格洛玛挑战者号无锚远征", color: COLORS.gold },
          { text: "连续深海取芯整整 15 年", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    # S03 Curie Point Magnetic Tape Principle (NEW!)
    (0, "zoomIn", "[{ center: [-14.0, -24.0], zoom: 3.6, pitch: 24, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const cx = 500, cy = 315, p = EASE.power2Out(clamp(t / 2.2, 0, 1));
        ctx.save();
        // Glowing magma upwelling cooling past Curie point
        ctx.fillStyle = "rgba(255,59,48,0.72)";
        ctx.fillRect(cx - 16, 200, 32, 230);
        for (let side of [-1, 1]) {
          for (let i = 1; i <= 4; i++) {
            const bx = cx + side * (24 + i * 74 * p);
            const pos = i % 2 === 1;
            ctx.fillStyle = pos ? "rgba(255,184,0,0.45)" : "rgba(56,189,248,0.40)";
            ctx.strokeStyle = pos ? COLORS.gold : COLORS.oceanBlue; ctx.lineWidth = 2;
            ctx.fillRect(bx - 28, 220, 56, 175); ctx.strokeRect(bx - 28, 220, 56, 175);
            // Frozen compass arrow inside rock
            ctx.fillStyle = "#FFFFFF"; ctx.font = `700 26px ${SANS}`; ctx.textAlign = "center";
            ctx.fillText(pos ? "↑" : "↓", bx, 315);
          }
        }
        ctx.restore();
        kit.drawEnclosedCard(36, 54, 410, "核心原理 // 居里点地球磁带", [
          { text: "岩浆冷却过居里点 → 磁性矿物冻住", color: COLORS.gold },
          { text: "像微型指南针永久录下当时磁极", color: COLORS.cyan },
        ], COLORS.red, 1);
    """),
    # S04 Symmetrical Zebra Stripes
    (0, "panLeft", "[{ center: [-14.0, -24.0], zoom: 3.8, pitch: 20, bearing: -4 }]", r"""
        kit.drawSatelliteTint(0.26);
        const cx = 490, topY = 215, h = 195, sp = EASE.power2Out(clamp(t / 2.0, 0, 1));
        ctx.save();
        let off = 0;
        [48, 56, 62, 68].forEach((w, i) => {
          const bw = w * sp, pos = i % 2 === 0;
          ctx.fillStyle = pos ? "rgba(255,184,0,0.58)" : "rgba(15,23,42,0.78)";
          ctx.strokeStyle = pos ? "#FCD34D" : COLORS.oceanBlue; ctx.lineWidth = 1.6;
          ctx.fillRect(cx + off, topY, bw, h); ctx.strokeRect(cx + off, topY, bw, h);
          ctx.fillRect(cx - off - bw, topY, bw, h); ctx.strokeRect(cx - off - bw, topY, bw, h);
          off += bw;
        });
        ctx.fillStyle = COLORS.red; ctx.fillRect(cx - 6, topY - 8, 12, h + 16);
        ctx.restore();
        kit.drawEnclosedCard(36, 54, 386, "对称斑马线 // MAGNETIC STRIPES", [
          { text: "地磁周期倒转 → 洋壳正负交替", color: COLORS.gold },
          { text: "沿洋中脊两侧绝对镜像对称", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    # S05 DP Sonar Beacon Principle (NEW!)
    (1, "panRight", "[{ center: [-45.0, 24.0], zoom: 4.0, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const cx = 520, seaY = 175, bedY = 475;
        ctx.save();
        ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2.4;
        ctx.beginPath(); ctx.moveTo(60, seaY); ctx.lineTo(900, seaY); ctx.stroke();
        ctx.strokeStyle = "#F8FAFC"; ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(cx, seaY + 8); ctx.lineTo(cx, bedY); ctx.stroke();
        for (let i = 0; i < 4; i++) {
          const rp = (t * 0.75 + i * 0.25) % 1;
          ctx.strokeStyle = `rgba(56,189,248,${(1 - rp) * 0.72})`; ctx.lineWidth = 2;
          ctx.beginPath(); ctx.arc(cx, bedY, 18 + rp * 290, -Math.PI * 0.82, -Math.PI * 0.18); ctx.stroke();
        }
        ctx.fillStyle = COLORS.gold; ctx.beginPath(); ctx.arc(cx, bedY, 7, 0, Math.PI * 2); ctx.fill();
        drawShip(ctx, cx, seaY - 4, 1.05);
        ctx.restore();
        kit.drawLeaderCallout(cx, bedY, 630, 440, "海底声呐信标 · 发射测距脉冲", COLORS.gold, "left", 1);
        kit.drawEnclosedCard(36, 54, 386, "悬钻原理 1/2 // 声呐信标", [
          { text: "6,000 米深海无锚悬停", color: COLORS.cyan },
          { text: "船底水听器实时测相位差定位", color: COLORS.ink },
        ], COLORS.cyan, 1);
    """),
    # S06 DP 4-Thruster Closed-Loop Control (NEW!)
    (1, "zoomIn", "[{ center: [-45.0, 24.0], zoom: 4.5, pitch: 22, bearing: 6 }]", r"""
        kit.drawSatelliteTint(0.28);
        const cx = 540, cy = 315;
        const drift = Math.sin(t * 5) * 6;
        ctx.save();
        // Top-down ship hull with 4 side thrusters countering ocean current
        ctx.fillStyle = "rgba(30,41,59,0.86)"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.beginPath(); ctx.roundRect(cx - 110 + drift, cy - 36, 220, 72, 24); ctx.fill(); ctx.stroke();
        // Current arrows from left
        for (let y of [cy - 65, cy, cy + 65]) {
          ctx.strokeStyle = COLORS.red; ctx.lineWidth = 2.6;
          ctx.beginPath(); ctx.moveTo(220, y); ctx.lineTo(350, y); ctx.stroke();
        }
        // 4 thruster jets firing to counter drift
        [[-75,-36],[75,-36],[-75,36],[75,36]].forEach(([dx, dy]) => {
          ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 4;
          ctx.beginPath(); ctx.moveTo(cx + dx + drift, cy + dy); ctx.lineTo(cx + dx + drift, cy + dy + Math.sign(dy) * 44); ctx.stroke();
        });
        kit.drawTargetPing(cx, cy, t, 1, 46);
        ctx.restore();
        kit.drawLeaderCallout(cx + 75, cy + 65, 650, 425, "4台侧向推进器 · 秒级反向顶流", COLORS.cyan, "left", 1);
        kit.drawEnclosedCard(36, 54, 396, "悬钻原理 2/2 // 闭环顶流", [
          { text: "计算机秒级计算船体漂移", color: COLORS.gold },
          { text: "四向推进器死死钉住钻孔中心", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    # S07 Mid-Atlantic Ridge 10 Sites 17 Holes
    (2, "zoomIn", "[{ center: [-14.0, -24.0], zoom: 2.5, pitch: 22, bearing: 0 }]", r"""
        const ridge = [[-14.5,-5],[-13.6,-24],[-15.2,-38]].map(c => map.project(c));
        ctx.save(); ctx.strokeStyle = COLORS.red; ctx.lineWidth = 4;
        ctx.beginPath(); ridge.forEach((p, i) => i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)); ctx.stroke(); ctx.restore();
        const rev = Math.floor(clamp(t / 2.6, 0, 1) * MAR_SITES.length);
        MAR_SITES.forEach((c, i) => {
          if (i > rev) return;
          const p = map.project(c);
          ctx.fillStyle = COLORS.gold; ctx.beginPath(); ctx.arc(p.x, p.y, 6, 0, Math.PI * 2); ctx.fill();
        });
        kit.drawEnclosedCard(36, 54, 386, "关键航次 // LEG 3", [
          { text: "南美 — 非洲大西洋中脊两侧", color: COLORS.ink },
          { text: `布设 ${Math.min(rev + 1, 10)} / 10 站位 · 17 口深孔`, color: COLORS.gold },
        ], COLORS.red, 1);
    """),
    # S08 Basal Sediment Microfossils
    (2, "panRight", "[{ center: [-14.0, -24.0], zoom: 3.8, pitch: 20, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        ctx.save();
        ctx.fillStyle = "rgba(56,189,248,0.28)"; ctx.fillRect(140, 210, 200, 90);
        ctx.fillStyle = "rgba(255,184,0,0.48)"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2.5;
        ctx.fillRect(140, 300, 200, 75); ctx.strokeRect(140, 300, 200, 75);
        ctx.fillStyle = "rgba(30,41,59,0.88)"; ctx.fillRect(140, 375, 200, 110);
        // Magnifier circle showing microfossils
        const mx = 660, my = 310, mr = 130;
        ctx.beginPath(); ctx.arc(mx, my, mr, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(8,15,28,0.84)"; ctx.fill(); ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3; ctx.stroke();
        [[-40,-28,24],[36,-32,20],[-12,28,28],[48,32,18]].forEach(([dx,dy,r], i) => {
          ctx.strokeStyle = i % 2 ? COLORS.cyan : COLORS.gold; ctx.lineWidth = 2;
          ctx.beginPath(); ctx.arc(mx + dx, my + dy, r, 0, Math.PI * 2); ctx.stroke();
        });
        ctx.restore();
        kit.drawLeaderCallout(340, 338, 410, 445, "玄武岩顶最底层沉积物 · 微体化石定年", COLORS.gold, "left", 1);
        kit.drawEnclosedCard(36, 54, 386, "实物核验 // MICROFOSSILS", [
          { text: "切开接触面沉积物读出真实年龄", color: COLORS.gold },
        ], COLORS.cyan, 1);
    """),
    # S09 Distance vs Age Linear Match
    (2, "panLeft", "[{ center: [-14.0, -24.0], zoom: 3.5, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const x0 = 150, y0 = 460, cw = 720, ch = 260, p = EASE.power2Out(clamp(t / 2.2, 0, 1));
        ctx.save();
        ctx.fillStyle = "rgba(8,15,28,0.78)"; ctx.strokeStyle = "rgba(56,189,248,0.4)"; ctx.lineWidth = 1.6;
        ctx.beginPath(); ctx.roundRect(x0 - 44, y0 - ch - 20, cw + 70, ch + 66, 10); ctx.fill(); ctx.stroke();
        ctx.strokeStyle = COLORS.ink; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(x0, y0 - ch); ctx.lineTo(x0, y0); ctx.lineTo(x0 + cw, y0); ctx.stroke();
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3; ctx.setLineDash([8, 5]);
        ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x0 + cw * 0.92 * p, y0 - ch * 0.90 * p); ctx.stroke(); ctx.setLineDash([]);
        [[110,5.5],[320,16],[540,27],[780,39],[1020,51],[1280,64],[1460,72]].forEach(([km,ma], i) => {
          if (i / 7 > p) return;
          ctx.fillStyle = COLORS.cyan;
          ctx.beginPath(); ctx.arc(x0 + (km / 1600) * cw, y0 - (ma / 80) * ch, 7.5, 0, Math.PI * 2); ctx.fill();
        });
        ctx.restore();
        kit.drawEnclosedCard(36, 54, 410, "双轨闭环 // 严丝合缝", [
          { text: "虚线：磁条带推算 / 绿点：岩芯实测", color: COLORS.gold },
        ], COLORS.cyan, 1);
    """),
    # S10 Wegener Coordinate Lock
    (2, "zoomOut", "[{ center: [-14.0, -24.0], zoom: 2.2, pitch: 22, bearing: 6 }]", r"""
        kit.drawArc([-38,-22], [14,-22], EASE.power2Out(clamp(t / 2.2, 0, 1)), { color: COLORS.gold, lift: 56, topSafeFrac: 0.22 });
        kit.drawEnclosedCard(36, 54, 410, "印证魏格纳 // VERIFIED", [
          { text: "为大陆漂移与海底更新提供强证据", color: COLORS.cyan },
          { text: "假说正式成为可验证坐标系", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S11 9m x 6.5cm Core Split 50/50
    (2, "panRight", "[{ center: [-45.0, 24.0], zoom: 4.0, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const cx = 480, cy = 325, cw = 680, ch = 80, gap = EASE.power2Out(clamp((t - 0.6) / 1.2, 0, 1)) * 36;
        ctx.save();
        ctx.fillStyle = "rgba(56,189,248,0.40)"; ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2.4;
        ctx.fillRect(cx - cw/2, cy - ch/2 - gap, cw, ch/2); ctx.strokeRect(cx - cw/2, cy - ch/2 - gap, cw, ch/2);
        ctx.fillStyle = "rgba(255,184,0,0.40)"; ctx.strokeStyle = COLORS.gold;
        ctx.fillRect(cx - cw/2, cy + gap, cw, ch/2); ctx.strokeRect(cx - cw/2, cy + gap, cw, ch/2);
        ctx.restore();
        kit.drawLeaderCallout(cx, cy - ch/2 - gap, 540, 200, "50% 永久封存档案半芯", COLORS.oceanBlue, "left", 1);
        kit.drawLeaderCallout(cx, cy + ch/2 + gap, 540, 455, "50% 全球学者开放研究", COLORS.gold, "left", 1);
        kit.drawEnclosedCard(36, 54, 386, "标准岩芯 // 9m × 6.5cm", [
          { text: "沿中轴一分为二 · 全球公开查验", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S12 3 Global Archives (US, DE, JP) + Texas A&M
    (2, "panRight", "[{ center: [12.0, 34.0], zoom: 1.25, pitch: 14, bearing: 0 }]", r"""
        const O = [-35, 26], a = EASE.power2Out(clamp(t / 2.2, 0, 1));
        kit.drawArc(O, TAMU, a, { color: COLORS.gold, topSafeFrac: 0.22 });
        kit.drawArc(O, BREMEN, a, { color: COLORS.oceanBlue, topSafeFrac: 0.22 });
        kit.drawArc(O, KOCHI, a, { color: COLORS.cyan, topSafeFrac: 0.22 });
        if (a > 0.8) {
          kit.drawPill(map.project(TAMU).x, map.project(TAMU).y + 28, "美国 · 德州农工托管", COLORS.gold, 1);
          kit.drawPill(map.project(BREMEN).x, map.project(BREMEN).y - 26, "德国岩芯库", COLORS.oceanBlue, 1);
          kit.drawPill(map.project(KOCHI).x - 40, map.project(KOCHI).y + 26, "日本岩芯库", COLORS.cyan, 1);
        }
        kit.drawEnclosedCard(36, 54, 386, "全球三库归档 // ARCHIVE", [
          { text: "美 / 德 / 日恒温保存 · 德州农工托管", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S13 6,243m String / 1,299m Seabed Limit
    (2, "panLeft", "[{ center: [-45.0, 24.0], zoom: 4.0, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 2.2, 0, 1));
        ctx.save();
        ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(420, 140); ctx.lineTo(420, lerp(140, 390, p)); ctx.stroke();
        ctx.strokeStyle = COLORS.red; ctx.lineWidth = 8;
        ctx.beginPath(); ctx.moveTo(420, 390); ctx.lineTo(420, lerp(390, 500, p)); ctx.stroke();
        drawShip(ctx, 420, 134, 0.9);
        ctx.restore();
        kit.drawLeaderCallout(420, 270, 510, 250, `最长悬垂钻杆：约 ${Math.round(6243*p)} m`, COLORS.oceanBlue, "left", 1);
        kit.drawLeaderCallout(420, 450, 510, 450, `最大海底入岩：约 ${Math.round(1299*p)} m`, COLORS.red, "left", 1);
        kit.drawEnclosedCard(36, 54, 360, "工程边界 // LIMITS", [
          { text: "直触当年深海钻探物理极限", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    # S14 Re-entry Cone
    (2, "zoomIn", "[{ center: [-45.0, 24.0], zoom: 4.2, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const cx = 500, bedY = 385, gp = EASE.power2InOut(clamp(t / 1.6, 0, 1)), pp = EASE.power2Out(clamp((t - 1.4) / 1.4, 0, 1));
        ctx.save();
        ctx.fillStyle = "rgba(255,184,0,0.28)"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.beginPath(); ctx.moveTo(cx-85,bedY-85); ctx.lineTo(cx+85,bedY-85); ctx.lineTo(cx+20,bedY); ctx.lineTo(cx-20,bedY); ctx.closePath(); ctx.fill(); ctx.stroke();
        const bx = lerp(cx - 110, cx, gp), by = lerp(190, bedY + 100, pp);
        ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(bx, 60); ctx.lineTo(bx, by); ctx.stroke();
        ctx.restore();
        kit.drawLeaderCallout(cx + 80, bedY - 85, 640, 270, "重返钻孔漏斗 · 声呐重插原孔", COLORS.gold, "left", 1);
        kit.drawEnclosedCard(36, 54, 376, "突破 // RE-ENTRY CONE", [
          { text: "换钻头不用放弃原井", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S15 Hydraulic Coring + Downhole Seismometer
    (2, "panRight", "[{ center: [-45.0, 24.0], zoom: 4.0, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const cx = 320, cy = 365;
        ctx.save();
        ctx.fillStyle = COLORS.cyan; ctx.fillRect(cx - 12, cy - 24, 24, 48);
        for (let i = 0; i < 3; i++) {
          const rp = (t * 0.7 + i * 0.33) % 1;
          ctx.strokeStyle = `rgba(0,229,168,${(1 - rp) * 0.65})`; ctx.lineWidth = 2;
          ctx.beginPath(); ctx.arc(cx, cy, 20 + rp * 190, 0, Math.PI * 2); ctx.stroke();
        }
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 2.4; ctx.beginPath();
        for (let i = 0; i <= 340; i += 4) {
          const py = 365 + Math.sin(i * 0.1 - t * 8) * (Math.abs(Math.sin(i * 0.02 - t)) * 36 + 6);
          if (i === 0) ctx.moveTo(520 + i, py); else ctx.lineTo(520 + i, py);
        }
        ctx.stroke(); ctx.restore();
        kit.drawEnclosedCard(36, 54, 410, "一孔多用 // SEISMOMETER", [
          { text: "液压取芯 + 孔内海底地震监测站", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S16 1966 Scripps Contract
    (3, "zoomIn", "[{ center: [-117.25, 32.87], zoom: 6.2, pitch: 26, bearing: -6 }]", r"""
        const pH = map.project(SCRIPPS);
        kit.drawTargetPing(pH.x, pH.y, t, 1, 52);
        kit.drawLeaderCallout(pH.x, pH.y, pH.x + 60, pH.y + 80, "斯克里普斯海洋研究所总部", COLORS.gold, "left", 1);
        kit.drawEnclosedCard(36, 54, 400, "计划起点 // 1966.06.24", [
          { text: "NSF × 加州大学签约启动", color: COLORS.gold },
          { text: "JOIDES 250 位科学家科学规划", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    # S17 1968-1983 Three Oceans (True Maritime Passages — ZERO land crossing!)
    (3, "panRight", "[{ center: [-14.0, 2.0], zoom: 1.12, pitch: 12, bearing: 0 }]", r"""
        [[-130,-14,"太平洋"],[-32,-10,"大西洋"],[76,-20,"印度洋"]].forEach(([lon,lat,lbl]) => {
          const p = map.project([lon,lat]);
          ctx.font = `900 28px ${SANS}`; ctx.fillStyle = "rgba(186,230,253,0.26)"; ctx.textAlign = "center";
          ctx.fillText(lbl, p.x, p.y);
        });
        const legs = [
          { c: COLORS.gold, pts: [[-85,20],[-74,23],[-46,22],[-28,4],[-14,-22],[2,-36],[18,-37.5]] },
          { c: COLORS.oceanBlue, pts: [[-82,16],[-79.8,9.0],[-92,4],[-118,12],[-148,16]] },
          { c: COLORS.cyan, pts: [[18,-37.5],[32,-32],[38,-24],[41.5,-16],[48,-8],[62,8],[78,0],[96,-8]] },
        ];
        const lp = clamp(t / 3.0, 0, 1);
        ctx.save();
        legs.forEach(r => {
          const pts = r.pts.map(c => map.project(c));
          ctx.strokeStyle = r.c; ctx.lineWidth = 3; ctx.setLineDash([8, 5]); ctx.beginPath();
          ctx.moveTo(pts[0].x, pts[0].y);
          for (let i = 1; i < pts.length; i++) {
            const sp = clamp(lp * (pts.length - 1) - (i - 1), 0, 1);
            if (sp <= 0) break;
            ctx.lineTo(lerp(pts[i-1].x, pts[i].x, sp), lerp(pts[i-1].y, pts[i].y, sp));
          }
          ctx.stroke(); ctx.setLineDash([]);
          pts.forEach(p => { ctx.fillStyle = r.c; ctx.beginPath(); ctx.arc(p.x, p.y, 4, 0, Math.PI * 2); ctx.fill(); });
        });
        ctx.restore();
        kit.drawEnclosedCard(36, 54, 386, "1968–1983 // 十五年三大洋", [
          { text: "横跨大西洋 / 太平洋 / 印度洋", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S18 1975 IPOD 5 Nations
    (3, "panRight", "[{ center: [24.0, 44.0], zoom: 1.55, pitch: 14, bearing: 0 }]", r"""
        const HUB = [-35, 34];
        [[BREMEN,"德国",COLORS.gold],[UK,"英国",COLORS.oceanBlue],[FRANCE,"法国","#A78BFA"],[USSR,"苏联",COLORS.red],[KOCHI,"日本",COLORS.cyan]].forEach(([c,n,col], i) => {
          const ap = EASE.power2Out(clamp((t - i * 0.25) / 1.2, 0, 1));
          if (ap > 0.01) { kit.drawArc(c, HUB, ap, { color: col, topSafeFrac: 0.22 }); kit.drawPill(map.project(c).x, map.project(c).y - 24, n, col, ap); }
        });
        kit.drawEnclosedCard(36, 54, 396, "1975 IPOD // 国际阶段", [
          { text: "德 / 日 / 英 / 苏 / 法五国加入", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S19 Global Sampling Grid
    (3, "panRight", "[{ center: [-10.0, 6.0], zoom: 1.15, pitch: 12, bearing: 0 }]", r"""
        const cnt = Math.floor(EASE.power2Out(clamp(t / 2.6, 0, 1)) * DSDP_DOTS.length);
        DSDP_DOTS.slice(0, cnt).forEach((c, i) => {
          const p = map.project(c);
          ctx.fillStyle = i % 2 ? COLORS.cyan : COLORS.gold;
          ctx.beginPath(); ctx.arc(p.x, p.y, 4.5, 0, Math.PI * 2); ctx.fill();
        });
        kit.drawEnclosedCard(36, 54, 386, "海底年龄坐标网 // GRID", [
          { text: "全球取样点首次织成海底网格", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S20 Antarctic 15 Holes (1972-1976)
    (3, "zoomIn", "[{ center: [164.0, -67.0], zoom: 2.3, pitch: 20, bearing: 0 }]", r"""
        const holes = [[145,-56],[150,-60],[156,-63],[162,-66],[168,-69],[172,-72],[175,-74],[178.5,-77.44],[165,-73],[158,-69],[142,-64],[136,-62],[128,-61],[170,-65],[176,-68]];
        const cnt = Math.floor(EASE.power2Out(clamp(t / 2.4, 0, 1)) * holes.length);
        holes.slice(0, cnt).forEach((c, i) => {
          const p = map.project(c);
          ctx.fillStyle = i === 7 ? COLORS.red : COLORS.oceanBlue;
          ctx.beginPath(); ctx.arc(p.x, p.y, i === 7 ? 7 : 4.8, 0, Math.PI * 2); ctx.fill();
        });
        kit.drawTargetPing(map.project(SITE270).x, map.project(SITE270).y, t, 1, 42);
        kit.drawEnclosedCard(36, 54, 396, "南极冰海 // 1972–1976", [
          { text: "4 个南半球夏季 · 15 口深井", color: COLORS.gold },
        ], COLORS.oceanBlue, 1);
    """),
    # S21 Site 270 at 77°26'S (Icebergs — ZERO card collision!)
    (3, "zoomIn", "[{ center: [178.5, -77.44], zoom: 4.0, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const u = clamp(t / Math.max(PAGE_LEN, 1), 0, 1), seaY = 250, cx = 520, drift = lerp(-60, 60, u);
        ctx.save();
        ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2.4; ctx.beginPath(); ctx.moveTo(40, seaY); ctx.lineTo(900, seaY); ctx.stroke();
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 5; ctx.beginPath(); ctx.moveTo(cx, seaY + 10); ctx.lineTo(cx, 505); ctx.stroke();
        // Left & Right icebergs
        [220 + drift, 790 - drift * 0.7].forEach(ix => {
          ctx.fillStyle = "rgba(224,242,254,0.85)"; ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2;
          ctx.beginPath(); ctx.moveTo(ix-46,seaY); ctx.lineTo(ix-22,seaY-42); ctx.lineTo(ix+18,seaY-48); ctx.lineTo(ix+48,seaY); ctx.closePath(); ctx.fill(); ctx.stroke();
        });
        drawShip(ctx, cx, seaY - 4, 1.05);
        ctx.restore();
        kit.drawLeaderCallout(220 + drift, seaY + 24, 100, 415, "巨型冰山擦过船舷", COLORS.oceanBlue, "left", 1);
        kit.drawEnclosedCard(36, 54, 370, "最南端 // SITE 270", [
          { text: "实测纬度：77°26.45′S", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    # S22 Equator to Pole Atlas
    (3, "zoomOut", "[{ center: [-10.0, -14.0], zoom: 1.18, pitch: 12, bearing: 0 }]", r"""
        DSDP_DOTS.forEach((c, i) => {
          const p = map.project(c);
          ctx.fillStyle = i % 2 ? COLORS.cyan : COLORS.gold;
          ctx.beginPath(); ctx.arc(p.x, p.y, 4, 0, Math.PI * 2); ctx.fill();
        });
        kit.drawEnclosedCard(36, 54, 396, "赤道至极地 // EARTH ATLAS", [
          { text: "数千万年洋底演化首次成图", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S23 Legacy Twist
    (4, "panRight", "[{ center: [-30.0, 20.0], zoom: 2.2, pitch: 16, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.30);
        kit.drawEnclosedCard(80, 120, 760, "DSDP 核心科学遗产 // SYSTEM", [
          { text: "不抢“谁先钻穿地壳”的虚名", color: "#94A3B8" },
          { text: "建立能对年龄、查坐标的全球实证体系", color: COLORS.gold, size: 24 },
        ], COLORS.gold, 1);
    """),
    # S24 Storytelling to Evidence
    (4, "panLeft", "[{ center: [-20.0, 10.0], zoom: 2.0, pitch: 16, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.30);
        kit.drawEnclosedCard(80, 150, 760, "地球科学范式跃迁 // EVIDENCE", [
          { text: "从讲故事 → 摆出海底岩芯看证据", color: COLORS.cyan, size: 25 },
        ], COLORS.cyan, 1);
    """),
    # S25 Outro Ballistic Arc -> English Channel Tunnel (EP.04)
    (4, "zoomIn", "[{ center: [-18.0, 42.0], zoom: 2.3, pitch: 18, bearing: -4 }, { center: [1.5, 51.02], zoom: 4.8, pitch: 28, bearing: 4 }]", r"""
        const arcP = EASE.power2Out(clamp(t / 2.6, 0, 1));
        kit.drawArc([-34, 28], CHUNNEL, arcP, { color: COLORS.gold, lift: 74, topSafeFrac: 0.18 });
        if (arcP > 0.85) {
          const pT = map.project(CHUNNEL);
          kit.drawTargetPing(pT.x, pT.y, t, 1, 52);
          kit.drawEnclosedCard(180, 76, 560, "NEXT DOSSIER // S02 EP.04", [
            { text: "英吉利海峡隧道 · 11台盾构盲挖", color: COLORS.gold, size: 26 },
          ], COLORS.red, 1);
        }
    """),
]

write_ep("s02_ep03_deep_sea_drilling", "经纬卷宗 · 第二季 第 03 期", "29.5°N 95.0°W · 1968–1983 · 15年远征",
         '["01 磁带谜题", "02 悬钻原理", "03 脊线实证", "04 极地织网", "05 科学坐标"]', EP03_CONSTS, EP03_SCENES)


# ==================== EP.04: Channel Tunnel (21 scenes) ====================
EP04_CONSTS = r"""
      const UK_SH=[1.26,51.11], FR_SH=[1.76,50.94], MID=[1.51,51.025],
            LON=[-0.12,51.51], PAR=[2.35,48.86], CALAIS=[1.85,50.95], SEIKAN=[140.33,41.32];
"""

EP04_SCENES = [
    # S01 Hook: Both shores converging to 30cm / 8cm
    (0, "zoomIn", "[{ center: [1.51, 51.02], zoom: 8.4, pitch: 28, bearing: -8 }]", r"""
        const pU = map.project(UK_SH), pF = map.project(FR_SH), pM = map.project(MID);
        const u = EASE.power2Out(clamp(t / 2.2, 0, 1));
        ctx.save(); ctx.lineWidth = 5;
        ctx.strokeStyle = COLORS.oceanBlue; ctx.beginPath(); ctx.moveTo(pU.x, pU.y); ctx.lineTo(lerp(pU.x, pM.x, u), lerp(pU.y, pM.y, u)); ctx.stroke();
        ctx.strokeStyle = COLORS.gold; ctx.beginPath(); ctx.moveTo(pF.x, pF.y); ctx.lineTo(lerp(pF.x, pM.x, u), lerp(pF.y, pM.y, u)); ctx.stroke();
        ctx.restore();
        if (u > 0.88) kit.drawTargetPing(pM.x, pM.y, t, 1, 52);
        kit.drawEnclosedCard(510, 56, 396, "贯通偏差 // BREAKTHROUGH", [
          { text: "水平仅差 30 cm · 垂直仅差 8 cm", color: COLORS.gold },
          { text: "50.46 公里海底双向盲挖会合", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    # S02 Two Shores
    (0, "panRight", "[{ center: [1.51, 51.02], zoom: 8.8, pitch: 24, bearing: 4 }]", r"""
        const pU = map.project(UK_SH), pF = map.project(FR_SH);
        kit.drawTargetPing(pU.x, pU.y, t, 1, 42); kit.drawTargetPing(pF.x, pF.y, t, 1, 42);
        kit.drawPill(pU.x, pU.y + 34, "英国 · 莎士比亚崖", COLORS.oceanBlue, 1);
        kit.drawPill(pF.x, pF.y - 34, "法国 · 桑加特", COLORS.gold, 1);
        kit.drawEnclosedCard(36, 54, 376, "两岸井口 // DOVER STRAIT", [
          { text: "多佛尔海峡最窄处超 30 公里", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S03 11 TBMs
    (0, "zoomIn", "[{ center: [1.51, 51.02], zoom: 8.6, pitch: 20, bearing: 0 }]", r"""
        const pU = map.project(UK_SH), pF = map.project(FR_SH), pM = map.project(MID), a = EASE.power2Out(clamp(t / 2.6, 0, 1));
        ctx.save(); [-10, 0, 10].forEach(dy => {
          ctx.lineWidth = 3.5; ctx.strokeStyle = COLORS.oceanBlue;
          ctx.beginPath(); ctx.moveTo(pU.x, pU.y+dy); ctx.lineTo(lerp(pU.x, pM.x, a), lerp(pU.y, pM.y, a)+dy); ctx.stroke();
          ctx.strokeStyle = COLORS.gold;
          ctx.beginPath(); ctx.moveTo(pF.x, pF.y+dy); ctx.lineTo(lerp(pF.x, pM.x, a), lerp(pF.y, pM.y, a)+dy); ctx.stroke();
        }); ctx.restore();
        kit.drawEnclosedCard(36, 54, 376, "1988 全面动工 // 11 TBMs", [
          { text: "英国 6 台 + 法国 5 台双向对进", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S04 50.46km Profile
    (0, "panRight", "[{ center: [1.51, 51.02], zoom: 8.2, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 2.2, 0, 1));
        ctx.save();
        ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(120, 210); ctx.lineTo(860, 210); ctx.stroke();
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(120, 315); ctx.lineTo(860, 315); ctx.stroke();
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 7; ctx.beginPath(); ctx.moveTo(120, 240); ctx.lineTo(220, 420); ctx.lineTo(lerp(220, 760, p), 420); ctx.stroke();
        ctx.restore();
        kit.drawLeaderCallout(490, 420, 560, 355, "平均海床下 45m · 最深 -75m", COLORS.cyan, "left", 1);
        kit.drawEnclosedCard(36, 54, 386, "纵深剖面 // 50.46 KM", [
          { text: "全长 50.46 km · 海底段 37.9 km", color: COLORS.gold },
        ], COLORS.cyan, 1);
    """),
    # S05 Laser Theodolite Guidance Principle (NEW!)
    (1, "zoomIn", "[{ center: [1.51, 51.02], zoom: 9.0, pitch: 20, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 2.0, 0, 1));
        ctx.save();
        // Vertical plumbing shaft from surface -> underground laser beam
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3; ctx.setLineDash([6, 4]);
        ctx.beginPath(); ctx.moveTo(190, 155); ctx.lineTo(190, 355); ctx.stroke(); ctx.setLineDash([]);
        // Red laser reference beam shooting into tunnel
        ctx.strokeStyle = COLORS.red; ctx.lineWidth = 3.5;
        ctx.beginPath(); ctx.moveTo(190, 355); ctx.lineTo(lerp(190, 820, p), 355); ctx.stroke();
        if (p > 0.7) kit.drawTargetPing(820, 355, t, 1, 36);
        ctx.restore();
        kit.drawLeaderCallout(190, 250, 260, 210, "地面控制网经竖井垂准传递", COLORS.gold, "left", 1);
        kit.drawLeaderCallout(580, 355, 580, 435, "井下激光经纬仪基准光束", COLORS.red, "left", 1);
        kit.drawEnclosedCard(36, 54, 396, "盲挖原理 1/2 // 激光导向", [
          { text: "地面坐标垂准导入海底洞室", color: COLORS.gold },
        ], COLORS.red, 1);
    """),
    # S06 Photosensitive Target + Hydraulic Jacks Correction (NEW!)
    (1, "panLeft", "[{ center: [1.51, 51.02], zoom: 9.0, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const cy = 335, err = Math.sin(t * 4) * (1 - clamp(t / 3.2, 0, 1)) * 28;
        ctx.save();
        ctx.fillStyle = "rgba(30,41,59,0.85)"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.fillRect(360, cy - 65 + err, 320, 130); ctx.strokeRect(360, cy - 65 + err, 320, 130);
        // Hydraulic jack pistons pushing differentially to correct drift
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(260, cy - 42); ctx.lineTo(360, cy - 42 + err); ctx.moveTo(260, cy + 42); ctx.lineTo(360, cy + 42 + err); ctx.stroke();
        // Center ideal line
        ctx.strokeStyle = COLORS.red; ctx.lineWidth = 2; ctx.setLineDash([8, 5]);
        ctx.beginPath(); ctx.moveTo(120, cy); ctx.lineTo(860, cy); ctx.stroke(); ctx.setLineDash([]);
        ctx.restore();
        kit.drawLeaderCallout(310, cy + 42, 160, 455, "液压千斤顶分组调推力纠偏", COLORS.cyan, "left", 1);
        kit.drawEnclosedCard(36, 54, 410, "盲挖原理 2/2 // 姿态纠偏", [
          { text: "光敏靶测毫米偏航 → 千斤顶压回中线", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S07 Three-Bore Parallel Structure (NEW!)
    (1, "panRight", "[{ center: [1.51, 51.02], zoom: 8.8, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const cy = 330;
        ctx.save();
        // Left Rail 7.6m, Center Service 4.8m, Right Rail 7.6m
        [[280,72,COLORS.oceanBlue,"北行铁路洞 7.6m"],[500,46,COLORS.gold,"服务隧道 4.8m"],[720,72,COLORS.oceanBlue,"南行铁路洞 7.6m"]].forEach(([x,r,c,l]) => {
          ctx.fillStyle = "rgba(8,15,28,0.82)"; ctx.strokeStyle = c; ctx.lineWidth = 4;
          ctx.beginPath(); ctx.arc(x, cy, r, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
          kit.drawPill(x, cy + r + 32, l, c, 1);
        });
        ctx.restore();
        kit.drawEnclosedCard(36, 54, 396, "结构原理 // 两主一服三洞", [
          { text: "双 7.6m 铁路主洞 + 中央 4.8m 服务洞", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S08 Cross-Passages & Piston Relief Ducts (NEW!)
    (1, "panLeft", "[{ center: [1.51, 51.02], zoom: 8.8, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const cy = 330;
        ctx.save();
        [[280,68,COLORS.oceanBlue],[500,44,COLORS.gold],[720,68,COLORS.oceanBlue]].forEach(([x,r,c]) => {
          ctx.fillStyle = "rgba(8,15,28,0.82)"; ctx.strokeStyle = c; ctx.lineWidth = 3.5;
          ctx.beginPath(); ctx.arc(x, cy, r, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
        });
        // Cross-escape passages & overhead piston-relief duct
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(348, cy); ctx.lineTo(456, cy); ctx.moveTo(544, cy); ctx.lineTo(652, cy); ctx.stroke();
        ctx.strokeStyle = COLORS.red; ctx.lineWidth = 4; ctx.setLineDash([7, 5]);
        ctx.beginPath(); ctx.moveTo(280, cy - 68); ctx.quadraticCurveTo(500, 180, 720, cy - 68); ctx.stroke(); ctx.setLineDash([]);
        ctx.restore();
        kit.drawLeaderCallout(500, 220, 560, 165, "活塞风泄压管 · 化解高铁气压爆轰", COLORS.red, "left", 1);
        kit.drawLeaderCallout(400, cy, 400, 465, "每 375m 横向逃生联络道", COLORS.cyan, "left", 1);
        kit.drawEnclosedCard(36, 54, 396, "安全原理 // 泄压与逃生", [
          { text: "保火灾撤离 · 消高铁活塞风压", color: COLORS.cyan },
        ], COLORS.red, 1);
    """),
    # S09 Geology Split
    (2, "panRight", "[{ center: [1.51, 51.02], zoom: 8.5, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        kit.drawEnclosedCard(60, 190, 380, "英国侧 // 白垩泥灰岩", [
          { text: "岩层致密隔水 · 断层极小易掘", color: COLORS.oceanBlue },
        ], COLORS.oceanBlue, 1);
        kit.drawEnclosedCard(490, 190, 400, "法国侧 // 15米断层涌水", [
          { text: "裂隙渗水剧烈 · 断层错位 15m", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    # S10 EPB TBM
    (2, "panLeft", "[{ center: [1.76, 50.94], zoom: 8.8, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        ctx.save();
        ctx.fillStyle = "rgba(30,41,59,0.86)"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.fillRect(420, 230, 380, 180); ctx.strokeRect(420, 230, 380, 180);
        const pulse = Math.sin(t * 6) * 8;
        for (let y of [265, 320, 375]) {
          ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 3;
          ctx.beginPath(); ctx.moveTo(150 + pulse, y); ctx.lineTo(395 + pulse, y); ctx.stroke();
        }
        ctx.restore();
        kit.drawLeaderCallout(280, 320, 140, 455, "高压地下水渗压", COLORS.oceanBlue, "left", 1);
        kit.drawEnclosedCard(36, 54, 400, "法国侧特种装备 // EPB TBM", [
          { text: "土压平衡密闭舱硬扛高压涌水", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S11 Busy Shipping Lane Above -75m
    (2, "panRight", "[{ center: [1.51, 51.02], zoom: 8.4, pitch: 22, bearing: -4 }]", r"""
        kit.drawSatelliteTint(0.26);
        const u = clamp(t / Math.max(PAGE_LEN, 1), 0, 1);
        ctx.save();
        ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(60, 225); ctx.lineTo(900, 225); ctx.stroke();
        ctx.fillStyle = COLORS.gold; ctx.fillRect(lerp(220, 740, u) - 45, 205, 90, 20);
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(60, 425); ctx.lineTo(900, 425); ctx.stroke();
        ctx.restore();
        kit.drawEnclosedCard(36, 54, 396, "立体分层 // -75M", [
          { text: "海面万吨航道 · 海下 -75m 刀盘掘进", color: COLORS.gold },
        ], COLORS.red, 1);
    """),
    # S12 1990.10.30 50mm Pilot Borehole
    (3, "zoomIn", "[{ center: [1.51, 51.02], zoom: 9.2, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 2.2, 0, 1));
        ctx.save();
        ctx.fillStyle = "rgba(51,65,85,0.85)"; ctx.fillRect(450, 215, 110, 220);
        ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(310, 325); ctx.lineTo(lerp(360, 640, p), 325); ctx.stroke();
        if (p > 0.8) kit.drawTargetPing(560, 325, t, 1, 56);
        ctx.restore();
        kit.drawEnclosedCard(36, 54, 410, "历史贯通 // 1990.10.30", [
          { text: "50 毫米导向钻杆率先钻透岩壁", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S13 Exact Tolerance 30cm / 8cm / -2cm
    (3, "zoomIn", "[{ center: [1.51, 51.02], zoom: 9.0, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const cx = 600, cy = 320, p = EASE.power2Out(clamp(t / 1.6, 0, 1));
        ctx.save();
        [70, 135].forEach(r => { ctx.strokeStyle = "rgba(56,189,248,0.35)"; ctx.lineWidth = 1.6; ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke(); });
        ctx.fillStyle = COLORS.oceanBlue; ctx.beginPath(); ctx.arc(cx, cy, 8, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = COLORS.gold; ctx.beginPath(); ctx.arc(cx + 80 * p, cy - 22 * p, 8, 0, Math.PI * 2); ctx.fill();
        ctx.restore();
        kit.drawEnclosedCard(36, 54, 386, "实测偏差 // 非笼统几厘米", [
          { text: "水平 30 cm · 垂直 8 cm · 总长 -2 cm", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S14 1990.12.01 Handshake
    (3, "zoomOut", "[{ center: [1.51, 51.02], zoom: 8.2, pitch: 26, bearing: 6 }]", r"""
        const pU = map.project(UK_SH), pF = map.project(FR_SH), pM = map.project(MID);
        ctx.save(); ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(pU.x, pU.y); ctx.lineTo(pF.x, pF.y); ctx.stroke(); ctx.restore();
        kit.drawTargetPing(pM.x, pM.y, t, 1, 60);
        kit.drawEnclosedCard(36, 54, 396, "海底握手 // 1990.12.01", [
          { text: "英法矿工跨越边界紧紧握手", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S15 3-Segment Breakdown
    (3, "panRight", "[{ center: [1.51, 51.02], zoom: 8.2, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 1.8, 0, 1)), x = 90, y = 285, w = 780, h = 72;
        const w1 = w*(9.3/50.46)*p, w2 = w*(37.9/50.46)*p, w3 = w*(3.3/50.46)*p;
        ctx.save();
        ctx.fillStyle = "rgba(56,189,248,0.48)"; ctx.fillRect(x, y, w1, h);
        ctx.fillStyle = "rgba(0,229,168,0.42)"; ctx.fillRect(x+w1, y, w2, h);
        ctx.fillStyle = "rgba(255,184,0,0.48)"; ctx.fillRect(x+w1+w2, y, w3, h);
        ctx.restore();
        kit.drawEnclosedCard(36, 54, 420, "世界最长海底段 // 50.46 KM", [
          { text: "英陆 9.3 + 海底 37.9 + 法陆 3.3 km", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S16 Cost £4.65B
    (3, "panLeft", "[{ center: [1.51, 51.02], zoom: 7.8, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 1.8, 0, 1));
        ctx.save();
        ctx.fillStyle = "rgba(255,184,0,0.45)"; ctx.fillRect(250, 455 - 140*p, 150, 140*p);
        ctx.fillStyle = "rgba(255,59,48,0.45)"; ctx.fillRect(520, 455 - 280*p, 150, 280*p);
        ctx.restore();
        kit.drawPill(325, 485, "1994：£46.5亿", COLORS.gold, 1);
        kit.drawPill(595, 485, "今值：≈£98亿", COLORS.red, 1);
        kit.drawEnclosedCard(36, 54, 376, "世纪豪赌 // £4.65B", [
          { text: "1988–1994 最终造价约 46.5 亿英镑", color: COLORS.gold },
        ], COLORS.red, 1);
    """),
    # S17 10 Workers Lost
    (3, "panRight", "[{ center: [1.51, 51.02], zoom: 8.6, pitch: 20, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        const pU = map.project(UK_SH), pF = map.project(FR_SH);
        for (let i = 1; i <= 10; i++) {
          ctx.fillStyle = i <= 8 ? COLORS.gold : COLORS.oceanBlue;
          ctx.beginPath(); ctx.arc(lerp(pU.x, pF.x, i/11), lerp(pU.y, pF.y, i/11), 5.5, 0, Math.PI*2); ctx.fill();
        }
        kit.drawEnclosedCard(36, 54, 396, "生命代价 // 1987–1993", [
          { text: "10 名工人殉职 (含 8 名英国工人)", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    # S18 1994.05.06 Opening at Calais
    (4, "zoomOut", "[{ center: [1.2, 50.2], zoom: 5.6, pitch: 24, bearing: -4 }]", r"""
        const a = EASE.power2Out(clamp(t / 2.0, 0, 1));
        kit.drawArc(LON, PAR, a, { color: COLORS.gold, lift: 32, topSafeFrac: 0.20 });
        kit.drawTargetPing(map.project(CALAIS).x, map.project(CALAIS).y, t, 1, 44);
        kit.drawEnclosedCard(36, 54, 410, "正式通车 // 1994.05.06", [
          { text: "伊丽莎白二世 × 密特朗加来开通", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S19 Needle on Football Pitch
    (4, "panRight", "[{ center: [1.51, 51.02], zoom: 8.0, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 2.0, 0, 1));
        ctx.save();
        ctx.fillStyle = "rgba(16,185,129,0.20)"; ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 2.4;
        ctx.fillRect(140, 200, 720, 250); ctx.strokeRect(140, 200, 720, 250);
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(150, 325); ctx.lineTo(lerp(150, 496, p), 325); ctx.stroke();
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.beginPath(); ctx.moveTo(850, 325); ctx.lineTo(lerp(850, 504, p), 325); ctx.stroke();
        if (p > 0.9) kit.drawTargetPing(500, 325, t, 1, 50);
        ctx.restore();
        kit.drawEnclosedCard(36, 54, 420, "精度换算 // < 1 / 100,000", [
          { text: "宛如足球场两端两根细针正中相撞", color: COLORS.gold },
        ], COLORS.cyan, 1);
    """),
    # S20 Alignment Legacy
    (4, "panLeft", "[{ center: [1.51, 51.02], zoom: 7.5, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        kit.drawEnclosedCard(90, 185, 740, "经纬卷宗 · 结语", [
          { text: "只要坐标对齐、方向一致，再深的海底也能中点相遇。", color: COLORS.gold, size: 23 },
        ], COLORS.gold, 1);
    """),
    # S21 Outro -> Seikan Tunnel (EP.05)
    (4, "zoomIn", "[{ center: [65.0, 46.0], zoom: 1.5, pitch: 14, bearing: 0 }, { center: [140.33, 41.32], zoom: 4.5, pitch: 26, bearing: 4 }]", r"""
        const a = EASE.power2Out(clamp(t / 2.6, 0, 1));
        kit.drawArc(MID, SEIKAN, a, { color: COLORS.gold, lift: 74, topSafeFrac: 0.18 });
        if (a > 0.85) {
          const p = map.project(SEIKAN);
          kit.drawTargetPing(p.x, p.y, t, 1, 52);
          kit.drawEnclosedCard(180, 76, 560, "NEXT DOSSIER // S02 EP.05", [
            { text: "日本青函隧道 · 津轻海峡断层暗战", color: COLORS.gold, size: 26 },
          ], COLORS.red, 1);
        }
    """),
]

write_ep("s02_ep04_channel_tunnel", "经纬卷宗 · 第二季 第 04 期", "50.9°N 1.6°E · 50.46km · 1988–1994",
         '["01 盲挖奇迹", "02 导向原理", "03 岩层暗战", "04 贯通代价", "05 海底握手"]', EP04_CONSTS, EP04_SCENES)


# ==================== EP.05: Seikan Tunnel (19 scenes) ====================
EP05_CONSTS = r"""
      const AOM=[140.35,41.25], HAK=[140.42,41.45], STR=[140.38,41.34], SAP=[141.35,43.06], TOK=[139.87,35.46];
"""

EP05_SCENES = [
    # S01 Hook Paradox
    (0, "zoomIn", "[{ center: [140.42, 41.36], zoom: 7.4, pitch: 26, bearing: -10 }]", r"""
        const p1 = map.project(AOM), p2 = map.project(HAK), pC = map.project(STR);
        ctx.save(); ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(p1.x, p1.y); ctx.lineTo(p2.x, p2.y); ctx.stroke(); ctx.restore();
        kit.drawTargetPing(pC.x, pC.y, t, 1, 50);
        kit.drawEnclosedCard(510, 56, 396, "冠军反差 // SEIKAN", [
          { text: "总长 53.85 km (世界第一)", color: COLORS.gold },
          { text: "海底段仅 23.30 km (短于英吉利)", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    # S02 Tsugaru Strait
    (0, "panRight", "[{ center: [140.68, 41.42], zoom: 7.5, pitch: 22, bearing: 4 }]", r"""
        kit.drawTargetPing(map.project(STR).x, map.project(STR).y, t, 1, 44);
        kit.drawEnclosedCard(36, 54, 386, "津轻海峡 // 两道20km海颈", [
          { text: "本州青森 ↔ 北海道函馆风浪不息", color: COLORS.oceanBlue },
        ], COLORS.oceanBlue, 1);
    """),
    # S03 1954 Toya Maru
    (0, "zoomIn", "[{ center: [140.55, 41.55], zoom: 7.8, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        const p = map.project([140.68, 41.72]);
        kit.drawTargetPing(p.x, p.y, t, 1, 56);
        kit.drawEnclosedCard(36, 54, 400, "历史触发 // 1954 洞爷丸", [
          { text: "5 艘渡轮台风沉没 · 1,430 人遇难", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    # S04 1971 Start 17 Years
    (0, "panLeft", "[{ center: [140.38, 41.34], zoom: 8.2, pitch: 24, bearing: -6 }]", r"""
        const pA = map.project(AOM), pH = map.project(HAK), pC = map.project(STR), a = EASE.power2Out(clamp(t / 2.6, 0, 1));
        ctx.save(); ctx.lineWidth = 6;
        ctx.strokeStyle = COLORS.gold; ctx.beginPath(); ctx.moveTo(pA.x, pA.y); ctx.lineTo(lerp(pA.x, pC.x, a), lerp(pA.y, pC.y, a)); ctx.stroke();
        ctx.strokeStyle = COLORS.cyan; ctx.beginPath(); ctx.moveTo(pH.x, pH.y); ctx.lineTo(lerp(pH.x, pC.x, a), lerp(pH.y, pC.y, a)); ctx.stroke();
        ctx.restore();
        kit.drawEnclosedCard(36, 54, 386, "1971–1988 // 17年死磕", [
          { text: "1972 两岸起钻 · 几乎耗尽一代人", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S05 Fault Geology
    (1, "panRight", "[{ center: [140.38, 41.34], zoom: 8.2, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        ctx.save();
        for (let i = -3; i <= 3; i++) {
          ctx.strokeStyle = i === 0 ? COLORS.red : "rgba(255,184,0,0.5)"; ctx.lineWidth = i === 0 ? 4 : 2;
          ctx.beginPath(); ctx.moveTo(490 + i * 36, 170); ctx.quadraticCurveTo(490 + i * 18, 440, 490 + i * 30, 505); ctx.stroke();
        }
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 7; ctx.beginPath(); ctx.moveTo(100, 390); ctx.lineTo(880, 390); ctx.stroke();
        ctx.restore();
        kit.drawEnclosedCard(36, 54, 410, "海底地质 // 直立向斜断层", [
          { text: "火山岩 × 新第三纪沉积岩破碎带", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    # S06 High-Pressure Water Flooding
    (1, "panLeft", "[{ center: [140.38, 41.34], zoom: 8.4, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const w = lerp(55, 130, (Math.sin(t * 3.5) + 1) * 0.5);
        ctx.save();
        ctx.fillStyle = "rgba(8,15,28,0.75)"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2.5;
        ctx.fillRect(100, 240, 780, 210); ctx.strokeRect(100, 240, 780, 210);
        ctx.fillStyle = "rgba(14,165,233,0.48)"; ctx.fillRect(102, 450 - w, 776, w);
        ctx.strokeStyle = COLORS.red; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(490, 155); ctx.lineTo(490, 242); ctx.stroke();
        ctx.restore();
        kit.drawEnclosedCard(36, 54, 396, "涌水倒灌 // 残酷拉锯", [
          { text: "高压海水顺裂隙灌入 · 反复抽水", color: COLORS.oceanBlue },
        ], COLORS.red, 1);
    """),
    # S07 Pilot Bore & Horizontal Probe Ahead Principle (NEW!)
    (1, "panRight", "[{ center: [140.38, 41.34], zoom: 8.4, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 2.2, 0, 1));
        ctx.save();
        // Upper main tunnel stopped safely behind fault
        ctx.fillStyle = "rgba(30,41,59,0.84)"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.fillRect(100, 225, 300, 95); ctx.strokeRect(100, 225, 300, 95);
        // Lower pilot tunnel advancing ahead + horizontal probe drill
        ctx.fillRect(100, 360, 440, 56); ctx.strokeStyle = COLORS.cyan; ctx.strokeRect(100, 360, 440, 56);
        ctx.strokeStyle = COLORS.red; ctx.lineWidth = 4; ctx.setLineDash([8, 4]);
        ctx.beginPath(); ctx.moveTo(540, 388); ctx.lineTo(lerp(540, 810, p), 388); ctx.stroke(); ctx.setLineDash([]);
        // High-pressure water pocket detected ahead
        ctx.fillStyle = "rgba(56,189,248,0.42)"; ctx.beginPath(); ctx.arc(790, 330, 58, 0, Math.PI * 2); ctx.fill();
        ctx.restore();
        kit.drawLeaderCallout(680, 388, 600, 465, "先导洞超前水平探水孔", COLORS.cyan, "left", 1);
        kit.drawLeaderCallout(790, 330, 620, 215, "提前探明前方高压水囊！", COLORS.red, "left", 1);
        kit.drawEnclosedCard(36, 54, 396, "防突水原理 1/2 // 先导洞", [
          { text: "下方先导洞提前几十米探水排险", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S08 Two-Liquid Grouting Waterproof Shell Principle (NEW!)
    (1, "zoomIn", "[{ center: [140.38, 41.34], zoom: 8.6, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const gp = EASE.power2Out(clamp(t / 2.2, 0, 1));
        ctx.save();
        ctx.fillStyle = "rgba(30,41,59,0.85)"; ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 3;
        ctx.fillRect(100, 265, 290, 130); ctx.strokeRect(100, 265, 290, 130);
        [-0.5,-0.25,0,0.25,0.5].forEach(a => {
          const ex = 390 + Math.cos(a) * 300 * gp, ey = 330 + Math.sin(a) * 300 * gp;
          ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(390, 330); ctx.lineTo(ex, ey); ctx.stroke();
          ctx.fillStyle = "rgba(255,184,0,0.22)"; ctx.beginPath(); ctx.arc(ex, ey, 28 * gp, 0, Math.PI * 2); ctx.fill();
        });
        ctx.restore();
        kit.drawLeaderCallout(630, 240, 600, 175, "水泥 + 水玻璃双液数秒凝胶硬化", COLORS.gold, "left", 1);
        kit.drawEnclosedCard(36, 54, 410, "防突水原理 2/2 // 双液注浆", [
          { text: "高压注浆硬造一圈人造止水岩壳", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S09 Milestones 1982-1985
    (2, "panRight", "[{ center: [140.38, 41.34], zoom: 8.2, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 2.2, 0, 1));
        ctx.save(); ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(120, 325); ctx.lineTo(lerp(120, 860, p), 325); ctx.stroke(); ctx.restore();
        kit.drawPill(220, 280, "1982 剩1000m", COLORS.oceanBlue, 1);
        kit.drawPill(500, 280, "1983.01 导洞通", COLORS.gold, clamp((t-0.6)/0.6,0,1));
        kit.drawPill(780, 280, "1985.03 主洞穿", COLORS.cyan, clamp((t-1.2)/0.6,0,1));
        kit.drawEnclosedCard(36, 54, 386, "贯通节点 // 1982–1985", [
          { text: "导洞先通 → 主洞全线凿穿", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S10 -100m Deepest Rail Tunnel
    (2, "zoomIn", "[{ center: [140.38, 41.34], zoom: 8.2, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 1.8, 0, 1));
        ctx.save();
        ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(80, 185); ctx.lineTo(880, 185); ctx.stroke();
        ctx.strokeStyle = COLORS.red; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(300, 185); ctx.lineTo(300, lerp(185, 455, p)); ctx.stroke();
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 7; ctx.beginPath(); ctx.moveTo(80, 455); ctx.lineTo(880, 455); ctx.stroke();
        ctx.restore();
        kit.drawLeaderCallout(300, 360, 390, 350, `海平面以下 -${Math.round(100*p)} 米`, COLORS.red, "left", 1);
        kit.drawEnclosedCard(36, 54, 386, "深度纪录 // -100M", [
          { text: "通车时世界最深海底铁路隧道", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    # S11 Length Duel
    (2, "panLeft", "[{ center: [140.38, 41.34], zoom: 7.5, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 1.8, 0, 1)), x = 210, mw = 640;
        ctx.save();
        ctx.fillStyle = "rgba(255,184,0,0.34)"; ctx.fillRect(x, 225, mw*(53.85/55)*p, 48);
        ctx.fillStyle = "rgba(0,229,168,0.65)"; ctx.fillRect(x, 225, mw*(23.3/55)*p, 48);
        ctx.fillStyle = "rgba(255,184,0,0.22)"; ctx.fillRect(x, 335, mw*(50.46/55)*p, 48);
        ctx.fillStyle = "rgba(56,189,248,0.65)"; ctx.fillRect(x, 335, mw*(37.9/55)*p, 48);
        ctx.restore();
        kit.drawPill(120, 249, "青函隧道", COLORS.gold, 1);
        kit.drawPill(120, 359, "英吉利隧道", COLORS.oceanBlue, 1);
        kit.drawEnclosedCard(36, 54, 420, "长度反差 // 总长 vs 海底段", [
          { text: "青函总长第一 · 海底段英吉利第一", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S12 Cost 1.1T Yen (12x)
    (3, "panRight", "[{ center: [140.38, 41.34], zoom: 7.5, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 1.8, 0, 1));
        ctx.save();
        ctx.fillStyle = "rgba(56,189,248,0.48)"; ctx.fillRect(260, 455 - 28*p, 140, 28*p);
        ctx.fillStyle = "rgba(255,59,48,0.52)"; ctx.fillRect(540, 455 - 290*p, 150, 290*p);
        ctx.restore();
        kit.drawPill(330, 485, "原预算 1×", COLORS.oceanBlue, 1);
        kit.drawPill(615, 485, "1.1万亿日元 (≈12×)", COLORS.red, 1);
        kit.drawEnclosedCard(36, 54, 386, "造价飙升 // ×12 BUDGET", [
          { text: "最终耗资约 1.1 万亿日元 (≈70亿美元)", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    # S13 1988.03.13 Open
    (3, "zoomOut", "[{ center: [140.42, 41.38], zoom: 7.6, pitch: 24, bearing: 6 }]", r"""
        const pA = map.project(AOM), pH = map.project(HAK), u = (t * 0.45) % 1;
        ctx.save(); ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 5; ctx.beginPath(); ctx.moveTo(pA.x, pA.y); ctx.lineTo(pH.x, pH.y); ctx.stroke();
        ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(lerp(pA.x, pH.x, u), lerp(pA.y, pH.y, u), 7, 0, Math.PI * 2); ctx.fill(); ctx.restore();
        kit.drawEnclosedCard(36, 54, 396, "正式通车 // 1988.03.13", [
          { text: "本州 ↔ 北海道不再受台风封航", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S14 Quake Inflow & 30B Yen Maintenance
    (3, "panRight", "[{ center: [140.38, 41.34], zoom: 7.8, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const x0 = 130, y0 = 455, cw = 720, ch = 250, p = EASE.power2Out(clamp(t / 2.2, 0, 1));
        ctx.save(); ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 3.5; ctx.beginPath();
        for (let i = 0; i <= Math.floor(80*p); i++) {
          const f = i/80; let v = 0.68*Math.exp(-f*1.8) + 0.16;
          if (Math.abs(f - 0.45) < 0.04) v += (0.04 - Math.abs(f - 0.45)) * 9;
          if (Math.abs(f - 0.78) < 0.04) v += (0.04 - Math.abs(f - 0.78)) * 8;
          const px = x0 + f*cw, py = y0 - clamp(v, 0.05, 0.95)*ch;
          if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.stroke(); ctx.restore();
        kit.drawEnclosedCard(36, 54, 410, "长期维护 // 30年约300亿日元", [
          { text: "平时衰减 · 每次大地震涌水瞬间猛增", color: COLORS.oceanBlue },
        ], COLORS.oceanBlue, 1);
    """),
    # S15 Subsea Station Closed
    (3, "panLeft", "[{ center: [140.38, 41.34], zoom: 8.6, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        kit.drawEnclosedCard(140, 190, 680, "百米深海遗址 // SUBSEA STATION", [
          { text: "原海底车站随运营调整关闭 · 静静停摆百米岩层下", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S16 2016 Shinkansen & 2038 Sapporo
    (3, "zoomOut", "[{ center: [140.8, 42.1], zoom: 6.4, pitch: 24, bearing: 6 }]", r"""
        const a = EASE.power2Out(clamp(t / 2.2, 0, 1));
        kit.drawArc(AOM, HAK, a, { color: COLORS.cyan, lift: 18, topSafeFrac: 0.20 });
        kit.drawArc(HAK, SAP, a, { color: COLORS.gold, lift: 24, topSafeFrac: 0.20 });
        kit.drawPill(map.project(SAP).x, map.project(SAP).y - 24, "札幌 (2038 规划)", COLORS.gold, 1);
        kit.drawEnclosedCard(36, 54, 396, "高速重生 // 2016 新干线", [
          { text: "2016 开通北海道新干线 · 2038 延至札幌", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S17 Layered Eras
    (4, "panRight", "[{ center: [140.38, 41.34], zoom: 8.0, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.26);
        const u = clamp(t / Math.max(PAGE_LEN, 1), 0, 1);
        ctx.save();
        ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2.5; ctx.beginPath(); ctx.moveTo(60, 225); ctx.lineTo(900, 225); ctx.stroke();
        ctx.fillStyle = "#E2E8F0"; ctx.fillRect(lerp(220, 740, u) - 40, 208, 80, 17);
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 5; ctx.beginPath(); ctx.moveTo(60, 420); ctx.lineTo(900, 420); ctx.stroke();
        ctx.fillStyle = COLORS.cyan; ctx.fillRect(lerp(780, 180, u) - 55, 410, 110, 20);
        ctx.restore();
        kit.drawEnclosedCard(36, 54, 396, "时空叠层 // LAYERED ERAS", [
          { text: "海面渡轮依旧 · 海底百米高铁飞驰", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S18 Two Rulers
    (4, "panLeft", "[{ center: [140.38, 41.34], zoom: 7.5, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        kit.drawEnclosedCard(90, 175, 740, "经纬卷宗 · 尺度真相", [
          { text: "换了尺子冠军易主 · 贴标签前先问清总长还是海底段", color: COLORS.gold, size: 22 },
        ], COLORS.gold, 1);
    """),
    # S19 Outro -> Tokyo Bay Aqua-Line (EP.06)
    (4, "zoomIn", "[{ center: [140.2, 38.6], zoom: 4.8, pitch: 18, bearing: 0 }, { center: [139.87, 35.46], zoom: 8.0, pitch: 28, bearing: -4 }]", r"""
        const a = EASE.power2Out(clamp(t / 2.6, 0, 1));
        kit.drawArc(STR, TOK, a, { color: COLORS.gold, lift: 68, topSafeFrac: 0.18 });
        if (a > 0.85) {
          const p = map.project(TOK);
          kit.drawTargetPing(p.x, p.y, t, 1, 52);
          kit.drawEnclosedCard(180, 76, 560, "NEXT DOSSIER // S02 EP.06", [
            { text: "东京湾跨海公路 · 海萤人工岛硬接桥隧", color: COLORS.gold, size: 25 },
          ], COLORS.red, 1);
        }
    """),
]

write_ep("s02_ep05_seikan_tunnel", "经纬卷宗 · 第二季 第 05 期", "41.34°N 140.87°E · 53.85km · -100m",
         '["01 冠军反差", "02 探水注浆", "03 百米贯通", "04 账单维护", "05 尺度真相"]', EP05_CONSTS, EP05_SCENES)
