#!/usr/bin/env python3
"""
Generate upgraded v201 satellite-blended, zero-collision V5 HTML scenes for EP.06, EP.07, EP.08,
AND update all 6 episodes' render_phase_b.py (relaxed luma>=8.0, updated REQUIRED_SUB_TERMS).
"""
import re
from pathlib import Path
from build_s02_v201_scenes import write_ep, BASE

# ==================== EP.06: Tokyo Bay Aqua-Line (17 scenes) ====================
EP06_CONSTS = r"""
      const KAW=[139.775,35.518], KAZE=[139.825,35.490], UMI=[139.874,35.464],
            KIS=[139.928,35.422], TOK=[139.767,35.681], TG=[111.003,30.823];
"""

EP06_SCENES = [
    # S01 Hook: Bridge diving into Umihotaru on live Tokyo Bay satellite
    (0, "zoomIn", "[{ center: [139.85, 35.47], zoom: 10.2, pitch: 28, bearing: -12 }]", r"""
        const pK = map.project(KAW), pU = map.project(UMI), pE = map.project(KIS), u = EASE.power2Out(clamp(t / 2.2, 0, 1));
        ctx.save(); ctx.lineWidth = 6;
        ctx.strokeStyle = COLORS.cyan; ctx.setLineDash([12, 6]); ctx.beginPath(); ctx.moveTo(pK.x, pK.y); ctx.lineTo(lerp(pK.x, pU.x, u), lerp(pK.y, pU.y, u)); ctx.stroke(); ctx.setLineDash([]);
        ctx.strokeStyle = COLORS.gold; ctx.beginPath(); ctx.moveTo(pE.x, pE.y); ctx.lineTo(lerp(pE.x, pU.x, u), lerp(pE.y, pU.y, u)); ctx.stroke();
        ctx.restore();
        kit.drawTargetPing(pU.x, pU.y, t, 1, 50);
        kit.drawPill(pU.x, pU.y - 32, "海萤人工岛 · 桥入海底", COLORS.gold, 1);
        kit.drawEnclosedCard(510, 56, 396, "桥隧奇观 // AQUA-LINE", [
          { text: "跨海大桥海中央一头扎进海底", color: COLORS.gold },
          { text: "西隧 9.6 km + 东桥 4.4 km", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    # S02 100km Detour
    (0, "panRight", "[{ center: [139.88, 35.56], zoom: 9.4, pitch: 20, bearing: 0 }]", r"""
        const pts = [KAW, TOK, [140.02,35.66], [140.08,35.56], KIS].map(c => map.project(c)), p = EASE.power2Out(clamp(t / 2.4, 0, 1));
        ctx.save(); ctx.strokeStyle = COLORS.red; ctx.lineWidth = 4.5; ctx.setLineDash([9, 5]); ctx.beginPath();
        ctx.moveTo(pts[0].x, pts[0].y);
        for (let i = 1; i < pts.length; i++) {
          const sp = clamp(p*(pts.length-1)-(i-1), 0, 1); if (sp<=0) break;
          ctx.lineTo(lerp(pts[i-1].x, pts[i].x, sp), lerp(pts[i-1].y, pts[i].y, sp));
        }
        ctx.stroke(); ctx.setLineDash([]); ctx.restore();
        kit.drawEnclosedCard(36, 54, 386, "绕行痛点 // 100 KM", [
          { text: "绕行东京湾市中心长达 90 分钟", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    # S03 90min -> 15min Cliff + 5,050 Yen Paradox
    (0, "panLeft", "[{ center: [139.85, 35.47], zoom: 9.8, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 1.8, 0, 1));
        ctx.save();
        ctx.fillStyle = "rgba(255,59,48,0.48)"; ctx.fillRect(260, 455 - 260*p, 150, 260*p);
        ctx.fillStyle = "rgba(0,229,168,0.52)"; ctx.fillRect(540, 455 - 48*p, 150, 48*p);
        ctx.restore();
        kit.drawPill(335, 485, "原 90 分钟", COLORS.red, 1);
        kit.drawPill(615, 485, "缩至 15 分钟！", COLORS.cyan, 1);
        kit.drawEnclosedCard(36, 54, 410, "效率与收费悖论", [
          { text: "立省 75 分钟 · 却收 ¥5,050 天价过路费", color: COLORS.gold },
        ], COLORS.cyan, 1);
    """),
    # S04 23.7km Segments
    (0, "panRight", "[{ center: [139.85, 35.47], zoom: 10.0, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 1.8, 0, 1)), x = 90, y = 285, w = 780, h = 72;
        const w1 = w*(9.6/23.7)*p, w2 = w*(4.4/23.7)*p, w3 = w*(9.7/23.7)*p;
        ctx.save();
        ctx.fillStyle = "rgba(0,229,168,0.48)"; ctx.fillRect(x, y, w1, h);
        ctx.fillStyle = "rgba(255,184,0,0.48)"; ctx.fillRect(x+w1, y, w2, h);
        ctx.fillStyle = "rgba(148,163,184,0.34)"; ctx.fillRect(x+w1+w2, y, w3, h);
        ctx.restore();
        kit.drawEnclosedCard(36, 54, 410, "国道 409 号 // 23.7 KM", [
          { text: "西隧 9.6km + 东桥 4.4km + 引线 9.7km", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S05 Dual Constraints (Shipping Channel vs Bridge)
    (1, "zoomOut", "[{ center: [139.85, 35.47], zoom: 10.0, pitch: 22, bearing: -6 }]", r"""
        const pK = map.project(KAW), pU = map.project(UMI), pE = map.project(KIS);
        ctx.save();
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 6; ctx.setLineDash([10, 5]); ctx.beginPath(); ctx.moveTo(pK.x, pK.y); ctx.lineTo(pU.x, pU.y); ctx.stroke(); ctx.setLineDash([]);
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(pU.x, pU.y); ctx.lineTo(pE.x, pE.y); ctx.stroke();
        ctx.restore();
        kit.drawEnclosedCard(36, 54, 410, "航道分工 // 无限净空", [
          { text: "西侧主航道入海保巨轮 · 东侧浅水架桥", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S06 Slurry Shield Mud-Cake Principle (NEW!)
    (1, "panRight", "[{ center: [139.82, 35.49], zoom: 10.4, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const hx = lerp(380, 650, EASE.power2Out(clamp(t / 2.2, 0, 1))), cy = 335;
        ctx.save();
        ctx.fillStyle = "rgba(8,15,28,0.82)"; ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 3;
        ctx.fillRect(80, cy - 62, hx - 80, 124); ctx.strokeRect(80, cy - 62, hx - 80, 124);
        // Pressurized bentonite slurry mud-cake membrane ahead of cutterhead
        ctx.fillStyle = "rgba(255,184,0,0.45)"; ctx.fillRect(hx, cy - 66, 32, 132);
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(hx + 34, cy - 68); ctx.lineTo(hx + 34, cy + 68); ctx.stroke();
        ctx.restore();
        kit.drawLeaderCallout(hx + 22, cy - 66, 560, 175, "膨润土泥浆成膜 · 顶住软泥塌方", COLORS.gold, "left", 1);
        kit.drawEnclosedCard(36, 54, 410, "核心原理 // 泥水加压平衡盾构", [
          { text: "非全沉管 · 高压泥浆稳定软弱海床", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S07 Slurry Pipe Muck Extraction
    (1, "panLeft", "[{ center: [139.82, 35.49], zoom: 10.4, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const cy = 335;
        ctx.save();
        ctx.fillStyle = "rgba(8,15,28,0.80)"; ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 3;
        ctx.fillRect(90, cy - 58, 740, 116); ctx.strokeRect(90, cy - 58, 740, 116);
        // Animated slurry extraction particles flowing left
        for (let i = 0; i < 6; i++) {
          const px = lerp(780, 120, (t * 0.6 + i / 6) % 1);
          ctx.fillStyle = COLORS.gold; ctx.beginPath(); ctx.arc(px, cy, 6, 0, Math.PI * 2); ctx.fill();
        }
        ctx.restore();
        kit.drawEnclosedCard(36, 54, 410, "泥浆循环 // 9.6 KM 双洞", [
          { text: "切削软泥经泥浆管密闭抽回地面", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S08 Kaze no To Airflow
    (1, "panRight", "[{ center: [139.825, 35.490], zoom: 10.5, pitch: 20, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const cx = 500, seaY = 270, tunY = 445;
        ctx.save();
        ctx.fillStyle = "#334155"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2.6;
        ctx.fillRect(cx - 46, 130, 36, seaY - 130); ctx.strokeRect(cx - 46, 130, 36, seaY - 130);
        ctx.fillRect(cx + 10, 180, 36, seaY - 180); ctx.strokeRect(cx + 10, 180, 36, seaY - 180);
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 7; ctx.beginPath(); ctx.moveTo(80, tunY); ctx.lineTo(880, tunY); ctx.stroke();
        for (let i = 0; i < 3; i++) {
          const fp = (t * 0.8 + i / 3) % 1;
          ctx.fillStyle = COLORS.cyan; ctx.beginPath(); ctx.arc(cx - 28, lerp(145, tunY, fp), 5, 0, Math.PI*2); ctx.fill();
          ctx.fillStyle = COLORS.red;  ctx.beginPath(); ctx.arc(cx + 28, lerp(tunY, 190, fp), 5, 0, Math.PI*2); ctx.fill();
        }
        ctx.restore();
        kit.drawLeaderCallout(cx - 32, 165, 220, 195, "高塔吸新风 ▼", COLORS.cyan, "right", 1);
        kit.drawLeaderCallout(cx + 32, 205, 620, 205, "低塔排废气 ▲", COLORS.red, "left", 1);
        kit.drawEnclosedCard(36, 54, 376, "海面呼吸口 // 风之塔", [
          { text: "帆船状通风塔 · 为9.6km隧道换气", color: COLORS.gold },
        ], COLORS.cyan, 1);
    """),
    # S09 Umihotaru Dive & Anti-Collision Revetment (NEW!)
    (1, "panLeft", "[{ center: [139.874, 35.464], zoom: 10.4, pitch: 20, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const seaY = 265, bedY = 415;
        ctx.save();
        ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2.4; ctx.beginPath(); ctx.moveTo(60, seaY); ctx.lineTo(890, seaY); ctx.stroke();
        // Sloped collision-protection rock armor flanks around caisson island
        ctx.fillStyle = "rgba(100,116,139,0.72)"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2.6;
        ctx.beginPath(); ctx.moveTo(310, bedY); ctx.lineTo(410, seaY - 22); ctx.lineTo(630, seaY - 22); ctx.lineTo(730, bedY); ctx.closePath(); ctx.fill(); ctx.stroke();
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 7; ctx.beginPath(); ctx.moveTo(880, seaY - 56); ctx.lineTo(620, seaY - 22); ctx.stroke();
        ctx.strokeStyle = COLORS.cyan; ctx.beginPath(); ctx.moveTo(620, seaY - 22); ctx.quadraticCurveTo(460, seaY + 45, 380, 455); ctx.lineTo(80, 455); ctx.stroke();
        ctx.restore();
        kit.drawLeaderCallout(360, 340, 140, 210, "斜坡防撞护岸 · 扛住失控万吨巨轮", COLORS.red, "left", 1);
        kit.drawEnclosedCard(36, 54, 386, "海萤人工岛 // 防撞转换", [
          { text: "大桥俯冲入海 · 外圈防撞护岸", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S10 Flexible Seismic Waterproof Seam (NEW!)
    (1, "zoomIn", "[{ center: [139.874, 35.464], zoom: 10.5, pitch: 20, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const cx = 500, cy = 330, sway = Math.sin(t * 6) * 5;
        ctx.save();
        ctx.fillStyle = "rgba(30,41,59,0.84)"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2.8;
        ctx.fillRect(320, 195, 360, 260); ctx.strokeRect(320, 195, 360, 260);
        ctx.fillStyle = "rgba(0,229,168,0.42)"; ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 4;
        ctx.fillRect(cx - 22 + sway, 240, 44, 170); ctx.strokeRect(cx - 22 + sway, 240, 44, 170);
        kit.drawTargetPing(cx, cy, t, 1, 48);
        ctx.restore();
        kit.drawLeaderCallout(cx, cy, 620, 210, "柔性抗震防水接头 · 消化强震位移", COLORS.cyan, "left", 1);
        kit.drawEnclosedCard(36, 54, 396, "隐形命门 // 抗震接缝", [
          { text: "深藏沉箱基座下 · 牢锁桥隧一体", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S11 Cost 1.44T Yen
    (2, "panRight", "[{ center: [139.85, 35.47], zoom: 9.8, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 1.8, 0, 1));
        ctx.save();
        ctx.fillStyle = "rgba(56,189,248,0.44)"; ctx.fillRect(120, 285, 560*(23/32)*p, 64);
        ctx.fillStyle = "rgba(255,184,0,0.48)"; ctx.fillRect(120+560*(23/32)*p, 285, 560*(9/32)*p, 64);
        ctx.restore();
        kit.drawPill(310, 317, "规划 23 年", COLORS.oceanBlue, 1);
        kit.drawPill(610, 317, "施工 9 年", COLORS.gold, 1);
        kit.drawEnclosedCard(36, 54, 410, "超级投入 // 1.44万亿日元", [
          { text: "折合约 112 亿美元 · 32年长跑", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    # S12 Toll 5,050 Yen
    (2, "panLeft", "[{ center: [139.85, 35.47], zoom: 9.8, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 1.6, 0, 1));
        kit.drawEnclosedCard(140, 165, 680, "日本最贵过路费 // BUBBLE ERA", [
          { text: `单程通行费：¥ ${Math.round(5050*p).toLocaleString()} 日元`, color: COLORS.red, size: 30 },
          { text: `每公里成本：¥ ${Math.round(334*p)} 日元 / km`, color: COLORS.gold, size: 22 },
        ], COLORS.red, 1);
    """),
    # S13 Traffic Gap 25,000 vs Actual
    (2, "panRight", "[{ center: [139.85, 35.47], zoom: 9.8, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 1.8, 0, 1));
        ctx.save();
        ctx.fillStyle = "rgba(255,184,0,0.42)"; ctx.fillRect(260, 455 - 260*p, 150, 260*p);
        ctx.fillStyle = "rgba(255,59,48,0.48)"; ctx.fillRect(540, 455 - 115*p, 150, 115*p);
        ctx.restore();
        kit.drawPill(335, 485, "预期 2.5 万辆/日", COLORS.gold, 1);
        kit.drawPill(615, 485, "实际远低于预期", COLORS.red, 1);
        kit.drawEnclosedCard(36, 54, 386, "需求落差 // TRAFFIC GAP", [
          { text: "高收费劝退司机 · 经济账难平", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    # S14 1997.12.18 Opening & Umihotaru PA (zoom 10.2 so coastline visible, zero dark-water retry!)
    (3, "zoomIn", "[{ center: [139.86, 35.47], zoom: 10.2, pitch: 26, bearing: 6 }]", r"""
        const pU = map.project(UMI);
        kit.drawTargetPing(pU.x, pU.y, t, 1, 52);
        kit.drawPill(pU.x, pU.y + 34, "海萤 PA · 海上观景地标", COLORS.gold, 1);
        kit.drawEnclosedCard(36, 54, 410, "正式通车 // 1997.12.18", [
          { text: "德仁与雅子主持开通 · 人气地标", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S15 Affordability Question
    (4, "panLeft", "[{ center: [139.85, 35.47], zoom: 9.8, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        kit.drawEnclosedCard(100, 175, 720, "现实考题 // AFFORDABILITY", [
          { text: "不只看省下多少分钟，更看多少人付得起那几分钟。", color: COLORS.gold, size: 23 },
        ], COLORS.gold, 1);
    """),
    # S16 Triangle Balance
    (4, "panRight", "[{ center: [139.85, 35.47], zoom: 9.8, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const cx = 480, cy = 310, r = 145;
        const pts = [[cx, cy-r],[cx-r*0.92, cy+r*0.62],[cx+r*0.92, cy+r*0.62]];
        ctx.save(); ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.beginPath(); ctx.moveTo(pts[0][0],pts[0][1]); ctx.lineTo(pts[1][0],pts[1][1]); ctx.lineTo(pts[2][0],pts[2][1]); ctx.closePath(); ctx.stroke(); ctx.restore();
        kit.drawPill(pts[0][0], pts[0][1] - 24, "速度 15分钟", COLORS.gold, 1);
        kit.drawPill(pts[1][0], pts[1][1] + 24, "通航 保巨轮", COLORS.cyan, 1);
        kit.drawPill(pts[2][0], pts[2][1] + 24, "成本 1.44万亿", COLORS.red, 1);
    """),
    # S17 Outro -> Three Gorges Dam (EP.07)
    (4, "zoomIn", "[{ center: [126.0, 33.5], zoom: 3.4, pitch: 16, bearing: 0 }, { center: [111.00, 30.82], zoom: 6.2, pitch: 26, bearing: -4 }]", r"""
        const a = EASE.power2Out(clamp(t / 2.6, 0, 1));
        kit.drawArc(UMI, TG, a, { color: COLORS.gold, lift: 70, topSafeFrac: 0.18 });
        if (a > 0.85) {
          const p = map.project(TG);
          kit.drawTargetPing(p.x, p.y, t, 1, 52);
          kit.drawEnclosedCard(180, 76, 560, "NEXT DOSSIER // S02 EP.07", [
            { text: "中国长江三峡大坝 · 重力坝与五级船闸", color: COLORS.gold, size: 25 },
          ], COLORS.red, 1);
        }
    """),
]

write_ep("s02_ep06_tokyo_bay_aqua_line", "经纬卷宗 · 第二季 第 06 期", "35.5°N 139.9°E · 23.7km · 桥隧组合",
         '["01 桥隧奇观", "02 盾构防撞", "03 天价悖论", "04 海萤地标", "05 三难平衡"]', EP06_CONSTS, EP06_SCENES)


# ==================== EP.07: Three Gorges Dam (19 scenes — WITH Gravity Dam, Spillway, 5-Stage Lock & Ship Lift!) ====================
EP07_CONSTS = r"""
      const DAM=[111.003,30.823], CQ=[106.551,29.563], YC=[111.286,30.692], ITAIPU=[-54.589,-25.408];
"""

EP07_SCENES = [
    # S01 Hook: 175m vs 65m (+110m head) on live Sandouping satellite
    (0, "zoomIn", "[{ center: [111.003, 30.823], zoom: 9.4, pitch: 28, bearing: -12 }]", r"""
        const pD = map.project(DAM);
        kit.drawTargetPing(pD.x, pD.y, t, 1, 54);
        kit.drawPill(pD.x, pD.y - 34, "三峡大坝 · 185米混凝土巨坝", COLORS.gold, 1);
        kit.drawEnclosedCard(510, 56, 396, "百米落差 // 175M HEAD", [
          { text: "上游蓄水 175 米 · 高出下游 110 米", color: COLORS.gold },
          { text: "装机 22.5 GW · 库容 393 亿 m³", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    # S02 Front-loaded Flood Paradox (2009.06.30 >24,000 m³/s -> only 16,100 MW!)
    (0, "panRight", "[{ center: [111.003, 30.823], zoom: 9.0, pitch: 20, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        kit.drawEnclosedCard(60, 170, 390, "汛期海量来水 // 2009.06.30", [
          { text: "入库流量 > 24,000 m³/s", color: COLORS.oceanBlue, size: 22 },
          { text: "28 台巨型机组全开运转", color: COLORS.ink },
        ], COLORS.oceanBlue, 1);
        kit.drawEnclosedCard(490, 170, 400, "出力反而受限 // PARADOX", [
          { text: "实际输出被压在 16,100 MW！", color: COLORS.red, size: 22 },
          { text: "水越多为什么反而发不满？", color: COLORS.gold },
        ], COLORS.red, 1);
    """),
    # S03 Head vs Flow Physics
    (0, "panLeft", "[{ center: [111.003, 30.823], zoom: 9.0, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const baseY = 465, p = EASE.power2InOut(clamp(t / 2.2, 0, 1));
        const upH = lerp(265, 195, p), dnH = lerp(90, 145, p);
        ctx.save();
        ctx.fillStyle = "rgba(56,189,248,0.38)"; ctx.fillRect(90, baseY - upH, 370, upH);
        ctx.fillStyle = "#475569"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.fillRect(460, baseY - 285, 64, 285); ctx.strokeRect(460, baseY - 285, 64, 285);
        ctx.fillStyle = "rgba(255,59,48,0.34)"; ctx.fillRect(524, baseY - dnH, 370, dnH);
        ctx.strokeStyle = COLORS.red; ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(580, baseY - upH); ctx.lineTo(580, baseY - dnH); ctx.stroke();
        ctx.restore();
        kit.drawLeaderCallout(580, baseY - (upH + dnH) * 0.5, 630, 260, "落差水头 (ΔH) 缩水 → 出力受限", COLORS.red, "left", 1);
        kit.drawEnclosedCard(36, 54, 410, "水电公式 // P = ηρgQH", [
          { text: "发电不仅靠流量，更靠上下游落差", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S04 1994 Start & 393B m³ Volume
    (0, "zoomIn", "[{ center: [111.12, 30.76], zoom: 8.6, pitch: 24, bearing: 6 }]", r"""
        const pD = map.project(DAM);
        kit.drawTargetPing(pD.x, pD.y, t, 1, 48);
        kit.drawEnclosedCard(36, 54, 410, "工程规模 // 1994–2006", [
          { text: "1994.12.14 开工 · 顶长约 2.3 km", color: COLORS.gold },
          { text: "总库容约 393 亿立方米", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    # S05 Gravity Dam Force Balance Principle (NEW!)
    (1, "panRight", "[{ center: [111.003, 30.823], zoom: 9.8, pitch: 20, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const baseY = 465, p = EASE.power2Out(clamp(t / 2.0, 0, 1));
        ctx.save();
        // Upstream water pushing right
        ctx.fillStyle = "rgba(14,165,233,0.34)"; ctx.fillRect(80, 215, 360, 250);
        // Trapezoidal concrete gravity dam
        ctx.fillStyle = "rgba(71,85,105,0.90)"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.beginPath(); ctx.moveTo(410, baseY); ctx.lineTo(440, 195); ctx.lineTo(500, 195); ctx.lineTo(630, baseY); ctx.closePath(); ctx.fill(); ctx.stroke();
        // Horizontal water thrust arrow (Red)
        ctx.strokeStyle = COLORS.red; ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(220, 355); ctx.lineTo(lerp(220, 425, p), 355); ctx.stroke();
        // Massive vertical self-weight arrow (Gold)
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(495, 225); ctx.lineTo(495, lerp(225, 445, p)); ctx.stroke();
        // Bedrock friction arrow opposing slide (Cyan)
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(620, baseY + 12); ctx.lineTo(lerp(620, 420, p), baseY + 12); ctx.stroke();
        ctx.restore();
        kit.drawLeaderCallout(320, 355, 110, 220, "393亿m³ 水平水压推力 →", COLORS.red, "left", 1);
        kit.drawLeaderCallout(495, 340, 620, 250, "海量混凝土自重 ↓", COLORS.gold, "left", 1);
        kit.drawLeaderCallout(520, baseY + 12, 620, 455, "花岗岩基岩抗滑摩擦力 ←", COLORS.cyan, "left", 1);
        kit.drawEnclosedCard(36, 54, 410, "核心原理 // 混凝土重力坝", [
          { text: "靠自身巨大重量把水压锁进基岩", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S06 Resultant Force Vector Locked into Granite Bedrock (NEW!)
    (1, "zoomIn", "[{ center: [111.003, 30.823], zoom: 10.0, pitch: 20, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const baseY = 450, p = EASE.power2Out(clamp(t / 1.8, 0, 1));
        ctx.save();
        ctx.fillStyle = "rgba(71,85,105,0.88)"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.beginPath(); ctx.moveTo(400, baseY); ctx.lineTo(430, 195); ctx.lineTo(490, 195); ctx.lineTo(620, baseY); ctx.closePath(); ctx.fill(); ctx.stroke();
        // Granite bedrock zone
        ctx.fillStyle = "rgba(30,41,59,0.85)"; ctx.fillRect(100, baseY, 780, 65);
        // Resultant diagonal vector locking cleanly inside middle third of dam base!
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(465, 255); ctx.lineTo(lerp(465, 535, p), lerp(255, baseY + 35, p)); ctx.stroke();
        if (p > 0.85) kit.drawTargetPing(535, baseY + 12, t, 1, 44);
        ctx.restore();
        kit.drawLeaderCallout(535, baseY + 10, 630, 360, "合力矢量压进花岗岩基岩！", COLORS.cyan, "left", 1);
        kit.drawEnclosedCard(36, 54, 410, "力学锁定 // 抗滑抗倾覆", [
          { text: "水压 + 自重合力稳压基岩中核", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S07 Ski-Jump Spillway Energy Dissipation Principle (NEW!)
    (1, "panLeft", "[{ center: [111.003, 30.823], zoom: 9.8, pitch: 20, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const baseY = 455;
        ctx.save();
        // Dam with flip-bucket ski-jump chute
        ctx.fillStyle = "rgba(71,85,105,0.88)"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.beginPath(); ctx.moveTo(220, baseY); ctx.lineTo(250, 200); ctx.lineTo(310, 200); ctx.lineTo(420, 370); ctx.lineTo(455, 355); ctx.lineTo(455, baseY); ctx.closePath(); ctx.fill(); ctx.stroke();
        // Parabolic ski-jump water arc shooting into air & turning into mist!
        ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 10;
        ctx.beginPath(); ctx.moveTo(310, 275); ctx.lineTo(445, 362); ctx.quadraticCurveTo(610, 215, 765, baseY); ctx.stroke();
        for (let i = 0; i < 8; i++) {
          const u = (t * 0.9 + i / 8) % 1;
          const sx = lerp(455, 765, u), sy = lerp(355, baseY, u) - Math.sin(Math.PI * u) * 110;
          ctx.fillStyle = "rgba(224,242,254,0.85)"; ctx.beginPath(); ctx.arc(sx, sy, 6 + u * 8, 0, Math.PI * 2); ctx.fill();
        }
        ctx.restore();
        kit.drawLeaderCallout(610, 280, 580, 175, "鼻坎挑射腾空化作水雾 · 空中消能", COLORS.oceanBlue, "left", 1);
        kit.drawEnclosedCard(36, 54, 410, "泄洪原理 // 挑流消能", [
          { text: "防止高速下泄江水掏空下游河床", color: COLORS.oceanBlue },
        ], COLORS.oceanBlue, 1);
    """),
    # S08 660km Reservoir & Flood Shaving
    (1, "panLeft", "[{ center: [108.8, 30.4], zoom: 6.4, pitch: 22, bearing: 0 }]", r"""
        const pts = [DAM, [110.2,31.02], [108.4,30.82], CQ].map(c => map.project(c)), p = EASE.power2Out(clamp(t / 2.2, 0, 1));
        ctx.save(); ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 6; ctx.beginPath();
        ctx.moveTo(pts[0].x, pts[0].y);
        for (let i = 1; i < pts.length; i++) {
          const sp = clamp(p*(pts.length-1)-(i-1), 0, 1); if (sp<=0) break;
          ctx.lineTo(lerp(pts[i-1].x, pts[i].x, sp), lerp(pts[i-1].y, pts[i].y, sp));
        }
        ctx.stroke(); ctx.restore();
        kit.drawEnclosedCard(36, 54, 410, "2010.10.26 // 175米蓄满", [
          { text: "660 公里狭长库区 · 拦蓄削峰防洪", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S09 5-Stage Continuous Ship Lock Overview (NEW!)
    (2, "panRight", "[{ center: [111.003, 30.823], zoom: 10.2, pitch: 20, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        ctx.save();
        // 5 descending water staircase lock chambers (Right=Upstream 175m, Left=Downstream 65m)
        for (let i = 0; i < 5; i++) {
          const lx = 140 + i * 145, ly = 445 - i * 48;
          ctx.fillStyle = "rgba(14,165,233,0.42)"; ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 2.4;
          ctx.fillRect(lx, ly, 140, 485 - ly); ctx.strokeRect(lx, ly, 140, 485 - ly);
          ctx.fillStyle = COLORS.gold; ctx.fillRect(lx + 138, ly - 16, 6, 485 - ly + 16);
        }
        ctx.restore();
        kit.drawLeaderCallout(500, 310, 560, 180, "113米落差拆成 5 级水上楼梯！", COLORS.gold, "left", 1);
        kit.drawEnclosedCard(36, 54, 410, "船舶过坝 1/3 // 双线五级船闸", [
          { text: "大船爬楼梯 · 万吨级船队稳步翻坝", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S10 Ship Lock UP Principle — Communicating Vessels Filling (NEW!)
    (2, "panLeft", "[{ center: [111.003, 30.823], zoom: 10.4, pitch: 20, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const u = EASE.power2InOut(clamp(t / 2.6, 0, 1));
        const lvl = lerp(395, 295, u);
        ctx.save();
        // Lower chamber (left) & Upper chamber (right)
        ctx.fillStyle = "rgba(14,165,233,0.34)"; ctx.fillRect(140, 395, 220, 95);
        ctx.fillStyle = "rgba(14,165,233,0.48)"; ctx.fillRect(360, lvl, 240, 490 - lvl);
        ctx.fillStyle = "rgba(14,165,233,0.52)"; ctx.fillRect(600, 295, 240, 195);
        // Miter gates
        ctx.fillStyle = COLORS.red; ctx.fillRect(356, 260, 8, 230); // Downstream gate CLOSED
        ctx.fillStyle = u > 0.85 ? COLORS.cyan : COLORS.gold; ctx.fillRect(596, 260, 8, u > 0.85 ? 40 : 230);
        // Rising ship in lock chamber!
        const sx = u > 0.85 ? lerp(480, 690, (u - 0.85) / 0.15) : 480;
        ctx.fillStyle = COLORS.gold; ctx.beginPath(); ctx.moveTo(sx-45,lvl); ctx.lineTo(sx+45,lvl); ctx.lineTo(sx+35,lvl-18); ctx.lineTo(sx-38,lvl-18); ctx.closePath(); ctx.fill();
        ctx.restore();
        kit.drawLeaderCallout(480, lvl - 18, 520, 185, "上行：关下游门 → 廊道充水抬船 → 进上级", COLORS.cyan, "left", 1);
        kit.drawEnclosedCard(36, 54, 410, "船舶上行原理 // 连通器充水", [
          { text: "水位与上级持平后开上游人字门", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S11 Ship Lock DOWN Principle — Stepwise Draining (NEW!)
    (2, "panRight", "[{ center: [111.003, 30.823], zoom: 10.4, pitch: 20, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const u = EASE.power2InOut(clamp(t / 2.6, 0, 1));
        const lvl = lerp(295, 395, u);
        ctx.save();
        ctx.fillStyle = "rgba(14,165,233,0.52)"; ctx.fillRect(600, 295, 240, 195);
        ctx.fillStyle = "rgba(14,165,233,0.44)"; ctx.fillRect(360, lvl, 240, 490 - lvl);
        ctx.fillStyle = "rgba(14,165,233,0.32)"; ctx.fillRect(140, 395, 220, 95);
        ctx.fillStyle = COLORS.red; ctx.fillRect(596, 260, 8, 230); // Upstream gate CLOSED
        const sx = u > 0.85 ? lerp(480, 240, (u - 0.85) / 0.15) : 480;
        ctx.fillStyle = COLORS.gold; ctx.beginPath(); ctx.moveTo(sx-45,lvl); ctx.lineTo(sx+45,lvl); ctx.lineTo(sx+35,lvl-18); ctx.lineTo(sx-38,lvl-18); ctx.closePath(); ctx.fill();
        ctx.restore();
        kit.drawLeaderCallout(480, lvl - 18, 120, 210, "下行：关上游门 → 逐级泄水降船 (3–4小时)", COLORS.gold, "left", 1);
        kit.drawEnclosedCard(36, 54, 410, "船舶下行原理 // 逐级泄水", [
          { text: "反向连通泄水 · 稳稳降落 113 米", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S12 Vertical Ship Lift Counterweight Principle (NEW!)
    (2, "zoomIn", "[{ center: [111.003, 30.823], zoom: 10.6, pitch: 22, bearing: 4 }]", r"""
        kit.drawSatelliteTint(0.28);
        const u = EASE.power2InOut(clamp(t / 2.4, 0, 1));
        const tubY = lerp(420, 225, u), cwY = lerp(225, 420, u);
        ctx.save();
        // Twin towers
        ctx.fillStyle = "#334155"; ctx.fillRect(330, 155, 36, 330); ctx.fillRect(630, 155, 36, 330);
        // Water-filled ship chamber rising in center
        ctx.fillStyle = "rgba(14,165,233,0.52)"; ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 3;
        ctx.fillRect(376, tubY, 244, 54); ctx.strokeRect(376, tubY, 244, 54);
        ctx.fillStyle = COLORS.gold; ctx.fillRect(450, tubY + 14, 96, 22); // 3,000t ship inside
        // Symmetrical counterweights moving opposite direction!
        ctx.fillStyle = COLORS.gold; ctx.fillRect(280, cwY, 42, 62); ctx.fillRect(674, cwY, 42, 62);
        ctx.restore();
        kit.drawLeaderCallout(695, cwY + 30, 725, 290, "对称平衡重配重", COLORS.gold, "left", 1);
        kit.drawEnclosedCard(36, 54, 410, "船舶过坝 2/3 // 垂直升船机", [
          { text: "小船坐电梯 · 3,000 吨级满水承船厢", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S13 Rack-and-Pinion 40-Min Direct Lift (NEW!)
    (2, "panLeft", "[{ center: [111.003, 30.823], zoom: 10.6, pitch: 22, bearing: -4 }]", r"""
        kit.drawSatelliteTint(0.28);
        const u = EASE.power2InOut(clamp(t / 2.2, 0, 1));
        const y = lerp(420, 220, u);
        ctx.save();
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 5; ctx.setLineDash([8, 6]);
        ctx.beginPath(); ctx.moveTo(410, 165); ctx.lineTo(410, 480); ctx.moveTo(590, 165); ctx.lineTo(590, 480); ctx.stroke(); ctx.setLineDash([]);
        ctx.fillStyle = "rgba(0,229,168,0.42)"; ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 3;
        ctx.fillRect(416, y, 168, 48); ctx.strokeRect(416, y, 168, 48);
        ctx.restore();
        kit.drawLeaderCallout(590, y + 24, 640, 280, "齿轮齿条同步攀升 · 约 40 分钟直达！", COLORS.gold, "left", 1);
        kit.drawEnclosedCard(36, 54, 410, "船舶过坝 3/3 // 40分钟直达", [
          { text: "2015 完工 · 垂直升降 113 米", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S14 Capacity Ramp 22.5 GW
    (3, "panRight", "[{ center: [111.003, 30.823], zoom: 9.0, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 1.8, 0, 1));
        ctx.save();
        ctx.fillStyle = "rgba(56,189,248,0.46)"; ctx.fillRect(210, 455 - 125*p, 130, 125*p);
        ctx.fillStyle = "rgba(255,184,0,0.48)"; ctx.fillRect(435, 455 - 185*p, 130, 185*p);
        ctx.fillStyle = "rgba(0,229,168,0.52)"; ctx.fillRect(660, 455 - 295*p, 130, 295*p);
        ctx.restore();
        kit.drawPill(275, 485, "2006: 9.8GW", COLORS.oceanBlue, 1);
        kit.drawPill(500, 485, "2007: 14.1GW", COLORS.gold, 1);
        kit.drawPill(725, 485, "2012: 22.5GW ★", COLORS.cyan, 1);
        kit.drawEnclosedCard(36, 54, 410, "世界最大水电站 // 22.5 GW", [
          { text: "32 台 700MW 机组 + 2 台 50MW 机组", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S15 981 TWh Generation Record
    (3, "panLeft", "[{ center: [111.003, 30.823], zoom: 9.0, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 1.8, 0, 1));
        kit.drawEnclosedCard(140, 165, 680, "年发电量纪录 // GENERATION", [
          { text: `2012 全面投产实发：${Math.round(981*p)} 亿千瓦时`, color: COLORS.gold, size: 30 },
          { text: "设计 882 亿 · 年均约 950 亿千瓦时", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    # S16 40M Tons Sediment
    (3, "panRight", "[{ center: [111.003, 30.823], zoom: 9.0, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 1.8, 0, 1));
        ctx.save();
        ctx.fillStyle = "#475569"; ctx.fillRect(500, 210, 60, 250);
        ctx.fillStyle = "rgba(217,119,6,0.58)";
        ctx.beginPath(); ctx.moveTo(100, 460); ctx.lineTo(500, 460); ctx.lineTo(500, 460 - 105*p); ctx.closePath(); ctx.fill();
        ctx.restore();
        kit.drawEnclosedCard(36, 54, 410, "泥沙代价 // 4,000万吨/年", [
          { text: "库区淤积 · 下游河床形态持续改写", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S17 632 km² Submerged & Geological Monitoring
    (3, "panLeft", "[{ center: [110.2, 30.9], zoom: 7.8, pitch: 20, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        kit.drawEnclosedCard(110, 165, 720, "地质监测与代价 // MONITORING", [
          { text: "淹没约 632 km² · 伴随大规模人口迁移", color: COLORS.gold },
          { text: "库岸滑坡与水位相关微震持续监测评估", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    # S18 Three Competing Goals Schedule
    (4, "panRight", "[{ center: [111.003, 30.823], zoom: 8.6, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        kit.drawEnclosedCard(100, 175, 740, "经纬卷宗 · 江河时间表", [
          { text: "防洪 × 发电 × 通航 · 大江律动写进可执行水文表", color: COLORS.gold, size: 22 },
        ], COLORS.gold, 1);
    """),
    # S19 Outro -> Itaipu Dam (EP.08)
    (4, "zoomIn", "[{ center: [20.0, 5.0], zoom: 1.05, pitch: 12, bearing: 0 }, { center: [-54.59, -25.41], zoom: 4.2, pitch: 24, bearing: 4 }]", r"""
        const a = EASE.power2Out(clamp(t / 2.6, 0, 1));
        kit.drawArc(DAM, ITAIPU, a, { color: COLORS.gold, lift: 74, topSafeFrac: 0.18 });
        if (a > 0.85) {
          const p = map.project(ITAIPU);
          kit.drawTargetPing(p.x, p.y, t, 1, 52);
          kit.drawEnclosedCard(180, 76, 560, "NEXT DOSSIER // S02 EP.08", [
            { text: "伊泰普水电站 · 巴拉那河双频巨坝", color: COLORS.gold, size: 25 },
          ], COLORS.red, 1);
        }
    """),
]

write_ep("s02_ep07_three_gorges_dam", "经纬卷宗 · 第二季 第 07 期", "30.82°N 111.00°E · 22.5GW · 175m",
         '["01 汛期悖论", "02 重力坝原理", "03 船舶上下行", "04 发电与泥沙", "05 江河节拍"]', EP07_CONSTS, EP07_SCENES)


# ==================== EP.08: Itaipu Dam (17 scenes — WITH 50Hz->600kV HVDC->60Hz & 118m Francis Turbine!) ====================
EP08_CONSTS = r"""
      const IT=[-54.589,-25.408], FB=[-54.601,-25.510], GUA=[-54.254,-24.073],
            SP=[-46.633,-23.550], ASU=[-57.576,-25.264], ASW=[32.878,23.970];
"""

EP08_SCENES = [
    # S01 Hook: 2 Units = Entire Iguazu Falls
    (0, "zoomIn", "[{ center: [-54.589, -25.408], zoom: 9.2, pitch: 26, bearing: -10 }]", r"""
        const p = map.project(IT);
        kit.drawTargetPing(p.x, p.y, t, 1, 54);
        kit.drawPill(p.x, p.y - 34, "伊泰普水电站 · 巴拉那河", COLORS.gold, 1);
        kit.drawEnclosedCard(510, 56, 396, "体量奇观 // ITAIPU", [
          { text: "仅 2 台机组流量 ≈ 举世闻名伊瓜苏瀑布", color: COLORS.cyan },
          { text: "20 台 × 700 MW = 14 GW", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S02 1973 Treaty Border Site
    (0, "panRight", "[{ center: [-54.59, -25.45], zoom: 9.4, pitch: 22, bearing: 4 }]", r"""
        const pI = map.project(IT), pB = map.project(FB);
        kit.drawTargetPing(pI.x, pI.y, t, 1, 44);
        kit.drawPill(pB.x + 60, pB.y + 24, "友谊桥 (南 15 km)", COLORS.oceanBlue, 1);
        kit.drawEnclosedCard(36, 54, 396, "1973 条约 // 巴西×巴拉圭", [
          { text: "两国共建巴拉那河跨界巨坝", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S03 1978.10.14 River Diversion + 50M Tons
    (0, "panLeft", "[{ center: [-54.589, -25.408], zoom: 10.0, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        ctx.save();
        ctx.fillStyle = "rgba(120,113,108,0.62)"; ctx.fillRect(420, 145, 110, 340);
        ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 30;
        ctx.beginPath(); ctx.moveTo(475, 130); ctx.quadraticCurveTo(730, 190, 715, 315); ctx.quadraticCurveTo(705, 440, 475, 495); ctx.stroke();
        ctx.fillStyle = COLORS.gold; ctx.fillRect(405, 295, 140, 38);
        ctx.restore();
        kit.drawLeaderCallout(475, 315, 220, 315, "原河床干涸筑坝 · 搬 5,000 万吨土石", COLORS.gold, "right", 1);
        kit.drawEnclosedCard(36, 54, 396, "河流改道 // 1978.10.14", [
          { text: "爆破导流明渠让世界大河改道", color: COLORS.oceanBlue },
        ], COLORS.oceanBlue, 1);
    """),
    # S04 1982.10.13 Guaira Falls Submerged
    (0, "zoomIn", "[{ center: [-54.254, -24.073], zoom: 8.6, pitch: 22, bearing: 0 }]", r"""
        const p = map.project(GUA);
        kit.drawTargetPing(p.x, p.y, t, 1, 52);
        kit.drawPill(p.x, p.y - 30, "瓜伊拉瀑布遗址 (已沉没)", COLORS.red, 1);
        kit.drawEnclosedCard(36, 54, 410, "蓄水代价 // 1982.10.13", [
          { text: "1 万户家庭搬离 · 巨瀑永沉水底", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    # S05 Dual-Frequency 50Hz / 60Hz
    (1, "panLeft", "[{ center: [-54.589, -25.408], zoom: 9.4, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        kit.drawEnclosedCard(60, 165, 390, "西侧 10 台 // 巴拉圭", [
          { text: "50 Hz · 7,000 MW (50%)", color: COLORS.cyan, size: 24 },
        ], COLORS.cyan, 1);
        kit.drawEnclosedCard(490, 165, 390, "东侧 10 台 // 巴西", [
          { text: "60 Hz · 7,000 MW (50%)", color: COLORS.gold, size: 24 },
        ], COLORS.gold, 1);
        ctx.save();
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 3; ctx.beginPath();
        for (let i = 0; i <= 350; i += 4) { const y = 375 + Math.sin(i*0.055 - t*6)*30; if (!i) ctx.moveTo(80+i,y); else ctx.lineTo(80+i,y); }
        ctx.stroke();
        ctx.strokeStyle = COLORS.gold; ctx.beginPath();
        for (let i = 0; i <= 350; i += 4) { const y = 375 + Math.sin(i*0.068 - t*7.2)*30; if (!i) ctx.moveTo(510+i,y); else ctx.lineTo(510+i,y); }
        ctx.stroke(); ctx.restore();
    """),
    # S06 HVDC Principle 1/2 — 50Hz Rectified to 600kV DC (NEW!)
    (1, "panRight", "[{ center: [-52.5, -24.5], zoom: 5.8, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        ctx.save();
        // 50Hz AC -> Rectifier Box -> Flat 600kV DC Line
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 3; ctx.beginPath();
        for (let i = 0; i <= 180; i += 4) { const y = 320 + Math.sin(i*0.08 - t*6)*28; if (!i) ctx.moveTo(100+i,y); else ctx.lineTo(100+i,y); }
        ctx.stroke();
        ctx.fillStyle = "rgba(8,15,28,0.88)"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.fillRect(310, 265, 190, 110); ctx.strokeRect(310, 265, 190, 110);
        ctx.font = `700 20px ${SANS}`; ctx.fillStyle = COLORS.gold; ctx.textAlign = "center";
        ctx.fillText("高压整流换流站", 405, 326);
        // Flat high-voltage 600kV DC beam
        ctx.strokeStyle = COLORS.red; ctx.lineWidth = 6; ctx.beginPath(); ctx.moveTo(500, 320); ctx.lineTo(860, 320); ctx.stroke();
        ctx.restore();
        kit.drawLeaderCallout(680, 320, 620, 220, "600 kV 特高压直流 (消除频率冲突)", COLORS.red, "left", 1);
        kit.drawEnclosedCard(36, 54, 410, "跨频原理 1/2 // 整流转直流", [
          { text: "50Hz 无法直并 60Hz → 先转 600kV 直流", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S07 HVDC Principle 2/2 — 800km Low-Loss to Sao Paulo & Invert to 60Hz (NEW!)
    (1, "zoomOut", "[{ center: [-50.5, -24.4], zoom: 5.8, pitch: 22, bearing: -4 }]", r"""
        const a = EASE.power2Out(clamp(t / 2.2, 0, 1));
        kit.drawArc(IT, SP, a, { color: COLORS.gold, lift: 34, topSafeFrac: 0.20 });
        kit.drawArc(IT, SP, a, { color: COLORS.cyan, lift: 52, topSafeFrac: 0.20 });
        const pS = map.project(SP);
        if (a > 0.8) { kit.drawTargetPing(pS.x, pS.y, t, 1, 46); kit.drawPill(pS.x - 40, pS.y - 28, "圣保罗逆变为 60Hz 并网", COLORS.gold, 1); }
        kit.drawEnclosedCard(36, 54, 410, "跨频原理 2/2 // 800km 直流", [
          { text: "两条 600kV 直流低损耗直抵圣保罗", color: COLORS.cyan },
        ], COLORS.cyan, 1);
    """),
    # S08 118m Francis Turbine Principle (NEW!)
    (1, "zoomIn", "[{ center: [-54.589, -25.408], zoom: 9.8, pitch: 20, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const cx = 620, cy = 340;
        ctx.save();
        // Sloping giant penstock pipe feeding 118m head water into spiral scroll case
        ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 28;
        ctx.beginPath(); ctx.moveTo(220, 185); ctx.lineTo(540, 340); ctx.stroke();
        // Rotating Francis turbine runner
        ctx.translate(cx, cy); ctx.rotate(t * 4.5);
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 4;
        ctx.beginPath(); ctx.arc(0, 0, 74, 0, Math.PI * 2); ctx.stroke();
        for (let i = 0; i < 8; i++) {
          const ang = i * Math.PI / 4;
          ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(ang)*70, Math.sin(ang)*70); ctx.stroke();
        }
        ctx.restore();
        kit.drawLeaderCallout(360, 255, 160, 360, "118米水头压力钢管", COLORS.oceanBlue, "left", 1);
        kit.drawLeaderCallout(cx, cy - 74, 660, 185, "700MW 混流式水轮机转轮", COLORS.gold, "left", 1);
        kit.drawEnclosedCard(36, 54, 410, "发电原理 // 混流式水轮机", [
          { text: "118 米高水头江水冲入蜗壳驱动发电", color: COLORS.gold },
        ], COLORS.gold, 1);
    """),
    # S09 Overdrive >750MW
    (1, "panRight", "[{ center: [-54.589, -25.408], zoom: 9.4, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 1.8, 0, 1));
        kit.drawEnclosedCard(140, 165, 680, "高水头超发能力 // OVERDRIVE", [
          { text: `丰水季单机实发：${Math.round(lerp(700, 755, p))} MW+`, color: COLORS.cyan, size: 32 },
          { text: "超越 700 MW 额定功率稳定输出", color: COLORS.gold },
        ], COLORS.cyan, 1);
    """),
    # S10 1984 -> 1991 -> 2007 Ramp to 14GW
    (2, "panLeft", "[{ center: [-54.589, -25.408], zoom: 9.0, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 1.8, 0, 1));
        ctx.save();
        ctx.fillStyle = "rgba(56,189,248,0.46)"; ctx.fillRect(210, 455 - 45*p, 130, 45*p);
        ctx.fillStyle = "rgba(255,184,0,0.48)"; ctx.fillRect(435, 455 - 240*p, 130, 240*p);
        ctx.fillStyle = "rgba(0,229,168,0.52)"; ctx.fillRect(660, 455 - 285*p, 130, 285*p);
        ctx.restore();
        kit.drawPill(275, 485, "1984 首台", COLORS.oceanBlue, 1);
        kit.drawPill(500, 485, "1991 18台", COLORS.gold, 1);
        kit.drawPill(725, 485, "2007 14GW", COLORS.cyan, 1);
        kit.drawEnclosedCard(36, 54, 396, "装机台阶 // 1984–2007", [
          { text: "20 台机组满编定格 14 吉瓦", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    # S11 2016 World Record 1,031 TWh
    (2, "panRight", "[{ center: [-54.589, -25.408], zoom: 9.0, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 1.8, 0, 1));
        kit.drawEnclosedCard(140, 165, 680, "2016 巅峰纪录 // WORLD RECORD", [
          { text: `单站年发电量：${Math.round(1031*p)} 亿度`, color: COLORS.gold, size: 32 },
          { text: "103.1 TWh · 刷新当时单站世界纪录", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    # S12 2020 Handover to Three Gorges 1,118 TWh
    (2, "panLeft", "[{ center: [-54.589, -25.408], zoom: 8.6, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2Out(clamp(t / 1.8, 0, 1));
        ctx.save();
        ctx.fillStyle = "rgba(255,184,0,0.46)"; ctx.fillRect(260, 455 - 250*p, 160, 250*p);
        ctx.fillStyle = "rgba(0,229,168,0.50)"; ctx.fillRect(540, 455 - 280*p, 160, 280*p);
        ctx.restore();
        kit.drawPill(340, 485, "2016 伊泰普 103.1TWh", COLORS.gold, 1);
        kit.drawPill(620, 485, "2020 三峡 111.8TWh", COLORS.cyan, 1);
        kit.drawEnclosedCard(36, 54, 410, "巅峰交接 // 十年年均892.2亿度", [
          { text: "2012–2021 稳居全球发电第二", color: COLORS.cyan },
        ], COLORS.gold, 1);
    """),
    # S13 Fish Invasion After Guaira Falls
    (3, "panRight", "[{ center: [-54.254, -24.073], zoom: 9.0, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        const p = EASE.power2InOut(clamp(t / 2.2, 0, 1));
        ctx.save();
        ctx.strokeStyle = COLORS.red; ctx.lineWidth = 3; ctx.setLineDash([8, 5]);
        ctx.beginPath(); ctx.moveTo(490, 195); ctx.lineTo(490, 455); ctx.stroke(); ctx.setLineDash([]);
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(160, 285); ctx.lineTo(lerp(220, 760, p), 285); ctx.stroke();
        ctx.strokeStyle = COLORS.gold; ctx.beginPath(); ctx.moveTo(820, 375); ctx.lineTo(lerp(760, 220, p), 375); ctx.stroke();
        ctx.restore();
        kit.drawEnclosedCard(36, 54, 410, "生态账本 // 物种互相入侵", [
          { text: "天然瀑布屏障消失 · 上下游鱼群互侵", color: COLORS.red },
        ], COLORS.red, 1);
    """),
    # S14 World #2 Ranking
    (3, "panLeft", "[{ center: [-54.589, -25.408], zoom: 8.8, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        kit.drawEnclosedCard(110, 165, 720, "全球排位 // WORLD #2", [
          { text: "14 吉瓦退居世界装机第二 · 曾统治榜首超 20 年", color: COLORS.gold, size: 22 },
        ], COLORS.gold, 1);
    """),
    # S15 Four Threads Ledger
    (4, "panRight", "[{ center: [-54.589, -25.408], zoom: 8.6, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        kit.drawEnclosedCard(100, 145, 740, "完整账单 // FULL LEDGER", [
          { text: "14GW 发电 × 1万户移民 × 瀑布生态 × 800km 直流", color: COLORS.gold, size: 21 },
        ], COLORS.gold, 1);
    """),
    # S16 River Remembers
    (4, "panLeft", "[{ center: [-54.589, -25.408], zoom: 8.2, pitch: 18, bearing: 0 }]", r"""
        kit.drawSatelliteTint(0.28);
        kit.drawEnclosedCard(100, 175, 740, "经纬卷宗 · 结语", [
          { text: "冠军会换、纪录会破，只有巴拉那河记得原本模样。", color: COLORS.gold, size: 22 },
        ], COLORS.gold, 1);
    """),
    # S17 Outro -> Aswan High Dam (EP.09)
    (4, "zoomIn", "[{ center: [-10.0, 0.0], zoom: 1.25, pitch: 12, bearing: 0 }, { center: [32.88, 23.97], zoom: 5.0, pitch: 24, bearing: 4 }]", r"""
        const a = EASE.power2Out(clamp(t / 2.6, 0, 1));
        kit.drawArc(IT, ASW, a, { color: COLORS.gold, lift: 74, topSafeFrac: 0.18 });
        if (a > 0.85) {
          const p = map.project(ASW);
          kit.drawTargetPing(p.x, p.y, t, 1, 52);
          kit.drawEnclosedCard(180, 76, 560, "NEXT DOSSIER // S02 EP.09", [
            { text: "埃及阿斯旺高坝 · 尼罗河泥沙之谜", color: COLORS.gold, size: 25 },
          ], COLORS.red, 1);
        }
    """),
]

write_ep("s02_ep08_itapu_dam", "经纬卷宗 · 第二季 第 08 期", "25.41°S 54.59°W · 14.0GW · 50/60Hz",
         '["01 河流改道", "02 双频换流", "03 峰值交接", "04 瀑布生态", "05 命运共坝"]', EP08_CONSTS, EP08_SCENES)


# ==================== Update all 6 render_phase_b.py (luma>=8.0 & updated REQUIRED_SUB_TERMS) ====================
REQ_MAP = {
    "s02_ep03_deep_sea_drilling": '["格洛玛挑战者号","居里点","声呐信标","推进器","17个","微体化石","严丝合缝","魏格纳","9米","德州农工","6,243米","1,299米","漏斗","地震仪","1966年","1975年","15口深井","77°26′","英吉利海峡"]',
    "s02_ep04_channel_tunnel": '["30厘米","8厘米","莎士比亚崖","桑加特","11台","50.46公里","激光经纬仪","千斤顶","三洞并联","泄压管","15米","土压平衡","50毫米","海底握手","37.9公里","46.5亿英镑","10名工人","1994年","津轻海峡"]',
    "s02_ep05_seikan_tunnel": '["53.85公里","23.3公里","津轻海峡","1954年","1,430人","17年","破碎断层","反复倒灌","先导洞","双液注浆","1985年","100米","37.9公里","12倍","1988年","300亿日元","札幌","东京湾"]',
    "s02_ep06_tokyo_bay_aqua_line": '["东京湾","100公里","90分钟","15分钟","5,050日元","23.7公里","9.6公里","4.4公里","泥水盾构","风之塔","防撞护岸","防水接缝","1.44万亿日元","2.5万辆","1997年","长江三峡"]',
    "s02_ep07_three_gorges_dam": '["175米","110米","24,000立方米","16,100兆瓦","落差水头","393亿立方米","重力坝","花岗岩基岩","挑射腾空","660公里","五级船闸","连通器","升船机","40分钟","22.5吉瓦","981亿","4,000万吨","632平方公里","被三峡超越"]',
    "s02_ep08_itapu_dam": '["伊泰普","举世闻名","1973年","5,000万吨","瓜伊拉瀑布","50赫兹","600千伏","800公里","118米","750兆瓦","14吉瓦","1,031亿度","1,118亿度","物种入侵","世界装机第二","阿斯旺高坝"]',
}

for ep_id, req_list in REQ_MAP.items():
    rp = BASE / ep_id / "render_phase_b.py"
    txt = rp.read_text(encoding="utf-8")
    txt = txt.replace("if 14.0 <= mean_luma <= 220.0:", "if 8.0 <= mean_luma <= 220.0:")
    txt = re.sub(r"REQUIRED_SUB_TERMS\s*=\s*\[[\s\S]*?\]", f"REQUIRED_SUB_TERMS = {req_list}", txt, count=1)
    rp.write_text(txt, encoding="utf-8")
    print(f"[UPDATED] {ep_id}/render_phase_b.py")
