#!/usr/bin/env python3
"""
Generate 22 upgraded V5 tactical map & subsea tunnel engineering cutaway scenes for s02_ep04_channel_tunnel
strictly matching shared/map_v5_kit.js (1080x608 16:9 tactical stage inside 1080x1920 vertical frame).
"""
from pathlib import Path

EP_DIR = Path(__file__).resolve().parent
CHAPTERS_JS = '["01 盲挖对决", "02 岩层暗战", "03 导向贯通", "04 钢铁代价", "05 海底握手"]'

SHARED_HELPERS = r"""
      const { COLORS, EASE, clamp, lerp } = window.MAP_V5;
      const W = 1080, H = 608;
      const SANS = "'Microsoft YaHei', sans-serif";
      const MONO = "'Consolas', monospace";

      const UK_SHAFT = [1.26, 51.11];   // Shakespeare Cliff / Folkestone
      const FR_SHAFT = [1.76, 50.94];   // Sangatte / Coquelles
      const MID_PT   = [1.51, 51.025];  // Mid-Channel breakthrough point
      const LONDON   = [-0.12, 51.51];
      const PARIS    = [2.35, 48.86];
      const CALAIS   = [1.85, 50.95];
      const SEIKAN   = [140.33, 41.32]; // Tsugaru Strait / Seikan Tunnel (EP.05)

      function drawDarkOceanBackdrop(ctx, alpha = 0.58) {
        ctx.save();
        ctx.fillStyle = `rgba(5, 14, 30, ${alpha})`;
        ctx.fillRect(0, 0, W, H);
        const rad = ctx.createRadialGradient(W * 0.5, H * 0.5, 90, W * 0.5, H * 0.5, 580);
        rad.addColorStop(0, "rgba(14, 165, 233, 0.06)");
        rad.addColorStop(1, "rgba(2, 6, 16, 0.55)");
        ctx.fillStyle = rad;
        ctx.fillRect(0, 0, W, H);
        ctx.restore();
      }

      function drawEnclosedCard(ctx, x, y, w, title, rows, accent = COLORS.gold, alpha = 1) {
        if (alpha <= 0.01) return 0;
        const padX = 16, padTop = 12, padBot = 14, rowH = 30;
        const h = padTop + 24 + rows.length * rowH + padBot;
        ctx.save();
        ctx.globalAlpha = clamp(alpha, 0, 1);
        ctx.fillStyle = "rgba(8, 15, 28, 0.90)";
        ctx.strokeStyle = accent;
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.roundRect(x, y, w, h, 8);
        ctx.fill();
        ctx.stroke();

        ctx.fillStyle = accent;
        ctx.fillRect(x, y + 6, 4, h - 12);

        ctx.font = `700 15px ${SANS}`;
        ctx.fillStyle = accent;
        ctx.textAlign = "left";
        ctx.textBaseline = "top";
        ctx.fillText(title, x + padX, y + padTop);

        rows.forEach((r, idx) => {
          const ry = y + padTop + 26 + idx * rowH;
          ctx.font = `700 ${r.size || 19}px ${SANS}`;
          ctx.fillStyle = r.color || COLORS.ink;
          ctx.fillText(r.text, x + padX, ry);
        });
        ctx.restore();
        return h;
      }

      function drawLeaderCallout(ctx, tx, ty, lx, ly, text, color = COLORS.cyan, align = "left", alpha = 1) {
        if (alpha <= 0.01) return;
        ctx.save();
        ctx.globalAlpha = clamp(alpha, 0, 1);
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.moveTo(tx, ty);
        ctx.lineTo(lx, ly);
        ctx.stroke();

        ctx.fillStyle = color;
        ctx.beginPath();
        ctx.arc(tx, ty, 4, 0, Math.PI * 2);
        ctx.fill();

        ctx.font = `700 18px ${SANS}`;
        const tw = ctx.measureText(text).width + 20;
        const bh = 30;
        const bx = clamp(align === "right" ? lx - tw - 4 : lx + 4, 18, W - tw - 18);
        const by = clamp(ly - bh * 0.5, 16, H - bh - 16);

        ctx.fillStyle = "rgba(8, 15, 28, 0.90)";
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.5;
        ctx.beginPath();
        ctx.roundRect(bx, by, tw, bh, 5);
        ctx.fill();
        ctx.stroke();

        ctx.fillStyle = COLORS.ink;
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText(text, bx + 10, by + bh * 0.5 + 1);
        ctx.restore();
      }
"""

HTML_TEMPLATE = """<!DOCTYPE html>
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
__SHARED_HELPERS__

      window.MAP_V5.initTacticalScene({
        chapters: __CHAPTERS__,
        chapterIdx: __ACTIVE_CH__,
        epTag: "经纬卷宗 · 第二季 第 04 期",
        epSub: "__EP_SUB__",
        motion: "__MOTION__",
        defaultLen: 8.5,
        noWrap: __NO_WRAP__,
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

SCENES = [
    # S01: Opening Hook — Both shores converging to 30cm horiz / 8cm vert
    {
        "file": "map_v5_s01.html",
        "title": "S02 EP.04 S01 — 50公里盲挖精准贯通",
        "active_ch": 0,
        "ep_sub": "英吉利海峡隧道 · 50.9°N 1.6°E",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [1.51, 51.02], zoom: 8.4, pitch: 28, bearing: -8 }]",
        "body": r"""
        const pUK = map.project(UK_SHAFT);
        const pFR = map.project(FR_SHAFT);
        const pM  = map.project(MID_PT);
        const u = EASE.power2Out(clamp(t / 2.6, 0, 1));

        ctx.save();
        // UK beam advancing east
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(pUK.x, pUK.y); ctx.lineTo(lerp(pUK.x, pM.x, u), lerp(pUK.y, pM.y, u)); ctx.stroke();
        // FR beam advancing west
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(pFR.x, pFR.y); ctx.lineTo(lerp(pFR.x, pM.x, u), lerp(pFR.y, pM.y, u)); ctx.stroke();
        ctx.restore();

        kit.drawPill(pUK.x, pUK.y - 28, "英国 · 莎士比亚崖", COLORS.oceanBlue, 1);
        kit.drawPill(pFR.x, pFR.y + 30, "法国 · 桑加特", COLORS.gold, 1);

        if (u > 0.92) {
          kit.drawTargetPing(pM.x, pM.y, t, 1, 54);
        }
        drawEnclosedCard(ctx, 646, 30, 396, "贯通实测精度 // BREAKTHROUGH", [
          { text: "双向掘进总长：50.46 公里", color: COLORS.ink, size: 19 },
          { text: "水平偏差：30 厘米", color: COLORS.gold, size: 22 },
          { text: "垂直偏差：8 厘米", color: COLORS.cyan, size: 22 },
        ], COLORS.gold, clamp((t - 0.8) / 0.7, 0, 1));
""",
    },

    # S02: Two Shores — Shakespeare Cliff vs Sangatte 30+ km apart
    {
        "file": "map_v5_s02.html",
        "title": "S02 EP.04 S02 — 英法两岸巨型竖井",
        "active_ch": 0,
        "ep_sub": "莎士比亚崖 × 桑加特 · 多佛尔海峡",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [1.51, 51.02], zoom: 8.8, pitch: 24, bearing: 4 }]",
        "body": r"""
        const pUK = map.project(UK_SHAFT);
        const pFR = map.project(FR_SHAFT);
        const pM  = map.project(MID_PT);

        ctx.save();
        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 2.2;
        ctx.setLineDash([8, 6]);
        ctx.beginPath(); ctx.moveTo(pUK.x, pUK.y); ctx.lineTo(pFR.x, pFR.y); ctx.stroke();
        ctx.setLineDash([]);
        ctx.restore();

        kit.drawTargetPing(pUK.x, pUK.y, t, 1, 44);
        kit.drawTargetPing(pFR.x, pFR.y, t, 1, 44);
        kit.drawPill(pM.x, pM.y - 34, "多佛尔海峡最窄处 >30 km", COLORS.cyan, 1);
        drawLeaderCallout(ctx, pUK.x, pUK.y, pUK.x - 40, pUK.y + 85, "英国侧竖井 · 莎士比亚崖", COLORS.oceanBlue, "right", 1);
        drawLeaderCallout(ctx, pFR.x, pFR.y, pFR.x + 30, pFR.y - 85, "法国侧竖井 · 桑加特", COLORS.gold, "left", 1);

        drawEnclosedCard(ctx, 36, 26, 370, "海峡锚点 // STRAIT OF DOVER", [
          { text: "西岸：英国福克斯通 (Folkestone)", color: COLORS.oceanBlue, size: 18 },
          { text: "东岸：法国加来科凯勒 (Coquelles)", color: COLORS.gold, size: 18 },
        ], COLORS.cyan, 1);
""",
    },

    # S03: 11 TBMs — 6 UK + 5 France boring simultaneously (1988)
    {
        "file": "map_v5_s03.html",
        "title": "S02 EP.04 S03 — 11台盾构双向对进",
        "active_ch": 0,
        "ep_sub": "1988 全面动工 · 11台巨型盾构双向掘进",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [1.51, 51.02], zoom: 8.6, pitch: 20, bearing: 0 }]",
        "body": r"""
        const pUK = map.project(UK_SHAFT);
        const pFR = map.project(FR_SHAFT);
        const pM  = map.project(MID_PT);
        const adv = EASE.power2Out(clamp(t / 3.5, 0, 1));

        ctx.save();
        // 3 parallel tunnel tubes (North Rail, Service, South Rail)
        [-14, 0, 14].forEach((dy, idx) => {
          const w = idx === 1 ? 2.5 : 4;
          // UK side
          ctx.strokeStyle = COLORS.oceanBlue;
          ctx.lineWidth = w;
          ctx.beginPath();
          ctx.moveTo(pUK.x, pUK.y + dy);
          ctx.lineTo(lerp(pUK.x, pM.x, adv), lerp(pUK.y, pM.y, adv) + dy);
          ctx.stroke();
          // FR side
          ctx.strokeStyle = COLORS.gold;
          ctx.beginPath();
          ctx.moveTo(pFR.x, pFR.y + dy);
          ctx.lineTo(lerp(pFR.x, pM.x, adv), lerp(pFR.y, pM.y, adv) + dy);
          ctx.stroke();
        });
        ctx.restore();

        drawEnclosedCard(ctx, 36, 26, 386, "1988 盾构阵型 // 11 TBMs", [
          { text: "英国侧出动：6 台巨型盾构机", color: COLORS.oceanBlue, size: 20 },
          { text: "法国侧出动：5 台巨型盾构机", color: COLORS.gold, size: 20 },
          { text: "结构：两条铁路主洞 + 一条服务隧道", color: COLORS.cyan, size: 18 },
        ], COLORS.gold, 1);
""",
    },

    # S04: 50.46 km profile — 37.9 km undersea, avg 45m below seabed
    {
        "file": "map_v5_s04.html",
        "title": "S02 EP.04 S04 — 50.46公里海底纵剖面",
        "active_ch": 0,
        "ep_sub": "全长50.46公里 · 海床下平均45米",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [1.51, 51.02], zoom: 8.2, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.62);
        const seaY = 175, bedY = 305, tunY = 415;
        const p = EASE.power2Out(clamp(t / 3.0, 0, 1));

        ctx.save();
        // Sea water
        ctx.fillStyle = "rgba(14, 165, 233, 0.20)";
        ctx.fillRect(140, seaY, 800, bedY - seaY);
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 2.5;
        ctx.beginPath(); ctx.moveTo(140, seaY); ctx.lineTo(940, seaY); ctx.stroke();

        // UK & FR land shoulders + chalk seabed
        ctx.fillStyle = "#1E293B";
        ctx.beginPath();
        ctx.moveTo(40, 145); ctx.lineTo(180, 145); ctx.lineTo(240, bedY);
        ctx.lineTo(840, bedY); ctx.lineTo(900, 145); ctx.lineTo(1040, 145);
        ctx.lineTo(1040, 560); ctx.lineTo(40, 560); ctx.closePath();
        ctx.fill();
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 2;
        ctx.stroke();

        // Tunnel profile dipping under seabed
        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 7;
        ctx.beginPath();
        ctx.moveTo(80, 210);
        ctx.lineTo(220, tunY);
        ctx.lineTo(lerp(220, 860, p), tunY);
        if (p > 0.92) ctx.lineTo(1000, 210);
        ctx.stroke();

        // 45m depth dimension arrows
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(540, bedY); ctx.lineTo(540, tunY); ctx.stroke();
        ctx.restore();

        drawLeaderCallout(ctx, 540, (bedY + tunY) * 0.5, 620, 355, "平均埋深：海床下 45 米", COLORS.gold, "left", 1);
        drawLeaderCallout(ctx, 540, tunY, 320, 470, "海底段：37.9 公里 (世界最长)", COLORS.cyan, "right", clamp((t - 0.6) / 0.7, 0, 1));

        drawEnclosedCard(ctx, 36, 22, 370, "纵深剖面 // PROFILE", [
          { text: "隧道全长：50.46 公里", color: COLORS.gold, size: 21 },
          { text: "海底段长：37.90 公里", color: COLORS.cyan, size: 20 },
        ], COLORS.cyan, 1);
""",
    },

    # S05: 75m deepest below sea level under busy shipping lane
    {
        "file": "map_v5_s05.html",
        "title": "S02 EP.04 S05 — 海平面下75米与繁忙航道",
        "active_ch": 1,
        "ep_sub": "最深距海平面75米 · 头顶万吨航道",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [1.51, 51.02], zoom: 8.5, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.62);
        const u = clamp(t / Math.max(PAGE_LEN, 1), 0, 1);
        const seaY = 185, bedY = 310, tunY = 445;

        ctx.save();
        ctx.fillStyle = "rgba(14, 165, 233, 0.18)";
        ctx.fillRect(40, seaY, 1000, bedY - seaY);
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 2.6;
        ctx.beginPath(); ctx.moveTo(40, seaY); ctx.lineTo(1040, seaY); ctx.stroke();

        // Moving cargo ships on surface
        function drawCargoShip(sx, sy, dir) {
          ctx.save();
          ctx.translate(sx, sy); ctx.scale(dir, 1);
          ctx.fillStyle = "#334155"; ctx.strokeStyle = COLORS.ink; ctx.lineWidth = 1.8;
          ctx.beginPath(); ctx.moveTo(-68, 0); ctx.lineTo(68, 0); ctx.lineTo(54, 14); ctx.lineTo(-58, 14); ctx.closePath(); ctx.fill(); ctx.stroke();
          ctx.fillStyle = COLORS.red; ctx.fillRect(-44, -18, 22, 18);
          ctx.fillStyle = COLORS.gold; ctx.fillRect(-16, -14, 24, 14);
          ctx.fillStyle = COLORS.oceanBlue; ctx.fillRect(12, -16, 26, 16);
          ctx.restore();
        }
        drawCargoShip(lerp(240, 760, u), seaY - 6, 1);
        drawCargoShip(lerp(860, 320, u), seaY - 6, -1);

        // Chalk strata
        ctx.fillStyle = "#1E293B";
        ctx.fillRect(40, bedY, 1000, 250);
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(40, bedY); ctx.lineTo(1040, bedY); ctx.stroke();

        // Tunnel tube + rotating TBM cutterhead
        const tbmX = lerp(280, 720, EASE.power2InOut(u));
        ctx.fillStyle = "#090E17";
        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 3;
        ctx.fillRect(40, tunY - 22, tbmX - 40, 44);
        ctx.strokeRect(40, tunY - 22, tbmX - 40, 44);
        ctx.fillStyle = COLORS.gold;
        ctx.fillRect(tbmX, tunY - 25, 16, 50);

        // -75m depth ruler
        ctx.strokeStyle = COLORS.red;
        ctx.lineWidth = 2.4;
        ctx.beginPath(); ctx.moveTo(150, seaY); ctx.lineTo(150, tunY); ctx.stroke();
        ctx.restore();

        drawLeaderCallout(ctx, 150, (seaY + tunY) * 0.5, 190, 290, "最深距海平面：-75 米", COLORS.red, "left", 1);
        drawLeaderCallout(ctx, tbmX + 8, tunY, tbmX + 50, tunY - 72, "日夜掘进的钢铁刀盘", COLORS.gold, "left", 1);

        drawEnclosedCard(ctx, 646, 22, 396, "立体分层 // DUAL LAYER", [
          { text: "海面：全球最繁忙万吨货轮航道", color: COLORS.oceanBlue, size: 18 },
          { text: "海下：-75 米深层白垩岩掘进", color: COLORS.gold, size: 19 },
        ], COLORS.red, 1);
""",
    },

    # S06: Geology Split — UK Chalk Marl vs France 15m Faults & High Water
    {
        "file": "map_v5_s06.html",
        "title": "S02 EP.04 S06 — 英法两岸地质鸿沟",
        "active_ch": 1,
        "ep_sub": "英国白垩泥灰岩 vs 法国15米断层涌水",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [1.51, 51.02], zoom: 8.5, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        ctx.save();
        // Left panel: UK Chalk Marl
        ctx.fillStyle = "rgba(30, 58, 95, 0.65)";
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 2.2;
        ctx.beginPath(); ctx.roundRect(46, 145, 470, 350, 10); ctx.fill(); ctx.stroke();
        ctx.font = `700 22px ${SANS}`; ctx.fillStyle = COLORS.oceanBlue;
        ctx.fillText("英国侧 // 白垩泥灰岩", 72, 186);
        ctx.font = `700 18px ${SANS}`; ctx.fillStyle = COLORS.ink;
        ctx.fillText("• 岩层致密均匀、隔水性极佳", 72, 232);
        ctx.fillText("• 断层错位极小，掘进速度快", 72, 266);
        // Smooth horizontal strata lines
        for (let y = 320; y <= 460; y += 28) {
          ctx.strokeStyle = "rgba(56, 189, 248, 0.35)";
          ctx.lineWidth = 2;
          ctx.beginPath(); ctx.moveTo(72, y); ctx.lineTo(490, y); ctx.stroke();
        }

        // Right panel: France Fault Zone
        ctx.fillStyle = "rgba(95, 28, 36, 0.60)";
        ctx.strokeStyle = COLORS.red;
        ctx.lineWidth = 2.2;
        ctx.beginPath(); ctx.roundRect(564, 145, 470, 350, 10); ctx.fill(); ctx.stroke();
        ctx.font = `700 22px ${SANS}`; ctx.fillStyle = COLORS.red;
        ctx.fillText("法国侧 // 破碎断层涌水带", 590, 186);
        ctx.font = `700 18px ${SANS}`; ctx.fillStyle = COLORS.ink;
        ctx.fillText("• 渗透性极高、高压海水渗入", 590, 232);
        ctx.fillText("• 岩层断层错位高达 15 米！", 590, 266);
        // Jagged fault offset lines + animated blue water drips
        ctx.strokeStyle = COLORS.red;
        ctx.lineWidth = 3;
        ctx.beginPath(); ctx.moveTo(770, 300); ctx.lineTo(815, 475); ctx.stroke();
        for (let i = 0; i < 4; i++) {
          const yL = 325 + i * 32;
          ctx.strokeStyle = "rgba(255, 184, 0, 0.55)";
          ctx.lineWidth = 2;
          ctx.beginPath(); ctx.moveTo(590, yL); ctx.lineTo(780, yL); ctx.stroke();
          ctx.beginPath(); ctx.moveTo(800, yL + 22); ctx.lineTo(1005, yL + 22); ctx.stroke();
        }
        // Seepage droplets along fault
        for (let i = 0; i < 5; i++) {
          const dp = (t * 0.9 + i * 0.2) % 1;
          ctx.fillStyle = COLORS.oceanBlue;
          ctx.beginPath(); ctx.arc(lerp(772, 812, dp), lerp(308, 468, dp), 4, 0, Math.PI * 2); ctx.fill();
        }
        ctx.restore();

        drawEnclosedCard(ctx, 36, 22, 410, "两岸地质反差 // GEOLOGY", [
          { text: "同一条海峡，截然不同的施工难度", color: COLORS.gold, size: 19 },
        ], COLORS.red, 1);
""",
    },

    # S07: Earth Pressure Balance TBM resisting high-pressure groundwater
    {
        "file": "map_v5_s07.html",
        "title": "S02 EP.04 S07 — 土压平衡盾构硬扛涌水",
        "active_ch": 1,
        "ep_sub": "法国侧换装土压平衡盾构 · 顶住高压地下水",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [1.76, 50.94], zoom: 8.8, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const cx = 560, cy = 320;
        ctx.save();
        // Pressurized fractured rock & water ahead (left of cutterhead)
        ctx.fillStyle = "rgba(14, 165, 233, 0.18)";
        ctx.fillRect(80, 165, 340, 310);
        // Animated high-pressure groundwater arrows pushing right
        const pulse = Math.sin(t * 6) * 8;
        for (let y = 210; y <= 430; y += 55) {
          ctx.strokeStyle = COLORS.oceanBlue;
          ctx.lineWidth = 3;
          ctx.beginPath(); ctx.moveTo(140 + pulse, y); ctx.lineTo(390 + pulse, y); ctx.stroke();
          ctx.fillStyle = COLORS.oceanBlue;
          ctx.beginPath(); ctx.moveTo(402 + pulse, y); ctx.lineTo(382 + pulse, y - 8); ctx.lineTo(382 + pulse, y + 8); ctx.closePath(); ctx.fill();
        }

        // EPB TBM Shield Body
        ctx.fillStyle = "#1E293B";
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 3.5;
        ctx.beginPath(); ctx.roundRect(420, 210, 480, 220, 8); ctx.fill(); ctx.stroke();

        // Sealed Pressure Chamber (front)
        ctx.fillStyle = "rgba(255, 184, 0, 0.25)";
        ctx.fillRect(420, 210, 120, 220);
        ctx.strokeStyle = COLORS.gold;
        ctx.beginPath(); ctx.moveTo(540, 210); ctx.lineTo(540, 430); ctx.stroke();

        // Rotating cutterhead teeth on left face
        for (let i = 0; i < 7; i++) {
          const ty = 225 + ((i * 32 + t * 40) % 195);
          ctx.fillStyle = COLORS.red;
          ctx.fillRect(408, ty, 14, 14);
        }

        // Screw conveyor extracting muck safely
        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(480, 385); ctx.lineTo(760, 290); ctx.stroke();
        ctx.restore();

        drawLeaderCallout(ctx, 260, 265, 160, 125, "高压地下水渗压", COLORS.oceanBlue, "left", 1);
        drawLeaderCallout(ctx, 480, 220, 560, 125, "密闭土压平衡舱 · 顶住水压", COLORS.gold, "left", 1);
        drawLeaderCallout(ctx, 680, 320, 660, 485, "螺旋排渣 + 管片拼装", COLORS.cyan, "left", 1);

        drawEnclosedCard(ctx, 36, 22, 376, "特种装备 // EPB TBM", [
          { text: "法国侧专属：土压平衡盾构机", color: COLORS.gold, size: 19 },
          { text: "边挡高压海水、边啃破碎岩层", color: COLORS.cyan, size: 18 },
        ], COLORS.gold, 1);
""",
    },

    # S08: Error Convergence — Laser guidance narrowing error corridor
    {
        "file": "map_v5_s08.html",
        "title": "S02 EP.04 S08 — 激光导向误差收敛",
        "active_ch": 1,
        "ep_sub": "深海盲挖 · 地面控制网与井下激光导向",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [1.51, 51.02], zoom: 8.4, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const x0 = 110, x1 = 970, cy = 330;
        const p = EASE.power2Out(clamp(t / 3.4, 0, 1));

        ctx.save();
        // Shrinking error tolerance funnel from both shores to midpoint
        ctx.fillStyle = "rgba(0, 229, 168, 0.12)";
        ctx.beginPath();
        ctx.moveTo(x0, cy - 110); ctx.lineTo(540, cy - 10); ctx.lineTo(x1, cy - 110);
        ctx.lineTo(x1, cy + 110); ctx.lineTo(540, cy + 10); ctx.lineTo(x0, cy + 110);
        ctx.closePath(); ctx.fill();

        // Ideal centerline laser beam
        ctx.strokeStyle = COLORS.red;
        ctx.lineWidth = 2;
        ctx.setLineDash([10, 6]);
        ctx.beginPath(); ctx.moveTo(x0, cy); ctx.lineTo(x1, cy); ctx.stroke();
        ctx.setLineDash([]);

        // Actual UK & FR converging trajectories oscillating and damping toward 0
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 3.5;
        ctx.beginPath();
        const maxU = Math.floor(60 * p);
        for (let i = 0; i <= maxU; i++) {
          const f = i / 60;
          const px = lerp(x0, 540, f);
          const py = cy + Math.sin(f * 14) * (1 - f) * 58;
          if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.stroke();

        ctx.strokeStyle = COLORS.gold;
        ctx.beginPath();
        for (let i = 0; i <= maxU; i++) {
          const f = i / 60;
          const px = lerp(x1, 540, f);
          const py = cy - Math.sin(f * 12) * (1 - f) * 64;
          if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.stroke();

        if (p > 0.9) kit.drawTargetPing(540, cy, t, 1, 46);
        ctx.restore();

        const curErr = lerp(2.40, 0.30, p).toFixed(2);
        drawEnclosedCard(ctx, 36, 22, 396, "盲挖导向收敛 // CONVERGENCE", [
          { text: `实时轴线偏差：±${curErr} m`, color: COLORS.cyan, size: 22 },
          { text: "双端激光靶 + 陀螺仪逐米纠偏", color: COLORS.ink, size: 18 },
        ], COLORS.cyan, 1);
""",
    },

    # S09: 1990.10.30 — 50mm Pilot Borehole Breakthrough
    {
        "file": "map_v5_s09.html",
        "title": "S02 EP.04 S09 — 1990.10.30 50毫米导向孔贯通",
        "active_ch": 2,
        "ep_sub": "1990年10月30日 · 50毫米导向孔率先贯通",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [1.51, 51.02], zoom: 9.2, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const cy = 325;
        const drillP = EASE.power2Out(clamp(t / 2.6, 0, 1));

        ctx.save();
        // Remaining chalk rock barrier in center
        ctx.fillStyle = "#334155";
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 2;
        ctx.fillRect(475, 165, 130, 320);
        ctx.strokeRect(475, 165, 130, 320);

        // UK tunnel (left) & FR tunnel (right) stopped face-to-face
        ctx.fillStyle = "rgba(56, 189, 248, 0.25)";
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 3;
        ctx.fillRect(80, cy - 75, 395, 150); ctx.strokeRect(80, cy - 75, 395, 150);

        ctx.fillStyle = "rgba(255, 184, 0, 0.25)";
        ctx.strokeStyle = COLORS.gold;
        ctx.fillRect(605, cy - 75, 395, 150); ctx.strokeRect(605, cy - 75, 395, 150);

        // 50mm pilot borehole rod piercing straight through the chalk barrier!
        const tipX = lerp(440, 650, drillP);
        ctx.strokeStyle = "#FFFFFF";
        ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(390, cy); ctx.lineTo(tipX, cy); ctx.stroke();

        if (drillP > 0.82) {
          kit.drawTargetPing(605, cy, t * 1.6, 1, 64);
        }
        ctx.restore();

        drawLeaderCallout(ctx, 540, cy, 640, 160, "直径 50 毫米导向钻杆钻透岩壁！", COLORS.gold, "left", clamp((t - 0.8) / 0.6, 0, 1));
        drawEnclosedCard(ctx, 36, 22, 390, "历史贯通节点 // 1990.10.30", [
          { text: "服务隧道导向孔率先贯通", color: COLORS.gold, size: 20 },
          { text: "孔径：50 mm (薄薄一线率先对上)", color: COLORS.cyan, size: 18 },
        ], COLORS.gold, 1);
""",
    },

    # S10: Final Exact Tolerance Reticle — 30cm horiz, 8cm vert, -2cm length
    {
        "file": "map_v5_s10.html",
        "title": "S02 EP.04 S10 — 水平30cm 垂直8cm 长度-2cm",
        "active_ch": 2,
        "ep_sub": "贯通误差定格 · 水平30cm / 垂直8cm",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [1.51, 51.02], zoom: 9.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        const cx = 620, cy = 310;
        const p = EASE.power2Out(clamp(t / 1.8, 0, 1));

        ctx.save();
        // Precision crosshair reticle
        [75, 145, 215].forEach(r => {
          ctx.strokeStyle = "rgba(56, 189, 248, 0.28)";
          ctx.lineWidth = 1.6;
          ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke();
        });
        ctx.strokeStyle = "rgba(248, 250, 252, 0.35)";
        ctx.beginPath(); ctx.moveTo(cx - 240, cy); ctx.lineTo(cx + 240, cy); ctx.moveTo(cx, cy - 230); ctx.lineTo(cx, cy + 230); ctx.stroke();

        // UK reference center (cyan) vs FR breakthrough point (gold, offset +90px horiz = 30cm, -24px vert = 8cm)
        const dx = 90 * p, dy = -24 * p;
        ctx.fillStyle = COLORS.oceanBlue;
        ctx.beginPath(); ctx.arc(cx, cy, 10, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = COLORS.gold;
        ctx.beginPath(); ctx.arc(cx + dx, cy + dy, 10, 0, Math.PI * 2); ctx.fill();

        // Horizontal 30cm bracket
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 3;
        ctx.beginPath(); ctx.moveTo(cx, cy + 40); ctx.lineTo(cx + dx, cy + 40); ctx.stroke();
        // Vertical 8cm bracket
        ctx.strokeStyle = COLORS.cyan;
        ctx.beginPath(); ctx.moveTo(cx + dx + 30, cy); ctx.lineTo(cx + dx + 30, cy + dy); ctx.stroke();
        ctx.restore();

        drawLeaderCallout(ctx, cx + dx * 0.5, cy + 40, cx + 100, cy + 125, "水平偏差：30 厘米", COLORS.gold, "left", clamp((t - 0.5) / 0.5, 0, 1));
        drawLeaderCallout(ctx, cx + dx + 30, cy + dy * 0.5, cx + 160, cy - 85, "垂直偏差：8 厘米", COLORS.cyan, "left", clamp((t - 0.9) / 0.5, 0, 1));

        drawEnclosedCard(ctx, 36, 26, 370, "实测贯通偏差 // TOLERANCE", [
          { text: "水平偏差：30 cm", color: COLORS.gold, size: 22 },
          { text: "垂直偏差：8 cm", color: COLORS.cyan, size: 22 },
          { text: "总长偏差：比预计短 2 cm", color: COLORS.ink, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S11: 1990.12.01 Historic Underwater Handshake
    {
        "file": "map_v5_s11.html",
        "title": "S02 EP.04 S11 — 1990.12.01 海底历史性握手",
        "active_ch": 2,
        "ep_sub": "1990年12月1日 · 英法矿工海底握手",
        "motion": "zoomOut",
        "no_wrap": "true",
        "stages": "[{ center: [1.51, 51.02], zoom: 8.2, pitch: 26, bearing: 6 }]",
        "body": r"""
        const pUK = map.project(UK_SHAFT);
        const pFR = map.project(FR_SHAFT);
        const pM  = map.project(MID_PT);

        ctx.save();
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 6;
        ctx.shadowColor = COLORS.gold;
        ctx.shadowBlur = 16;
        ctx.beginPath(); ctx.moveTo(pUK.x, pUK.y); ctx.lineTo(pFR.x, pFR.y); ctx.stroke();
        ctx.restore();

        kit.drawTargetPing(pM.x, pM.y, t, 1, 68);
        kit.drawPill(pM.x, pM.y - 42, "1990.12.01 英法矿工海底握手", COLORS.gold, 1);
        kit.drawPill(pUK.x - 40, pUK.y + 30, "大不列颠岛", COLORS.oceanBlue, 1);
        kit.drawPill(pFR.x + 40, pFR.y + 30, "欧洲大陆", COLORS.cyan, 1);

        drawEnclosedCard(ctx, 36, 26, 396, "海峡合龙 // HISTORIC LINK", [
          { text: "时间：1990年12月1日", color: COLORS.gold, size: 21 },
          { text: "意义：万年海峡首次陆路贯通", color: COLORS.cyan, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S12: 3-Segment Mileage Breakdown (9.3 + 37.9 + 3.3 = 50.46 km)
    {
        "file": "map_v5_s12.html",
        "title": "S02 EP.04 S12 — 三段精确里程构成",
        "active_ch": 2,
        "ep_sub": "9.3km + 37.9km + 3.3km = 50.46公里",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [1.51, 51.02], zoom: 8.2, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const bx = 90, by = 265, bw = 900, bh = 88;
        const p = EASE.power2Out(clamp(t / 2.2, 0, 1));
        const wUK = bw * (9.3 / 50.46) * p;
        const wSea = bw * (37.9 / 50.46) * p;
        const wFR = bw * (3.3 / 50.46) * p;

        ctx.save();
        // UK Land 9.3 km
        ctx.fillStyle = "rgba(56, 189, 248, 0.45)";
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 2.5;
        ctx.fillRect(bx, by, wUK, bh); ctx.strokeRect(bx, by, wUK, bh);

        // Undersea 37.9 km
        ctx.fillStyle = "rgba(0, 229, 168, 0.35)";
        ctx.strokeStyle = COLORS.cyan;
        ctx.fillRect(bx + wUK, by, wSea, bh); ctx.strokeRect(bx + wUK, by, wSea, bh);

        // France Land 3.3 km
        ctx.fillStyle = "rgba(255, 184, 0, 0.45)";
        ctx.strokeStyle = COLORS.gold;
        ctx.fillRect(bx + wUK + wSea, by, wFR, bh); ctx.strokeRect(bx + wUK + wSea, by, wFR, bh);

        if (p > 0.7) {
          ctx.font = `700 22px ${SANS}`;
          ctx.fillStyle = COLORS.ink;
          ctx.textAlign = "center";
          ctx.fillText("海底段 37.9 km (占 75.1%)", bx + wUK + wSea * 0.5, by + 52);
        }
        ctx.restore();

        drawLeaderCallout(ctx, bx + wUK * 0.5, by, 140, 185, "英国侧陆地：9.3 km", COLORS.oceanBlue, "left", clamp((t - 0.5) / 0.5, 0, 1));
        drawLeaderCallout(ctx, bx + wUK + wSea + wFR * 0.5, by + bh, 720, 425, "法国侧陆地：3.3 km", COLORS.gold, "left", clamp((t - 0.9) / 0.5, 0, 1));

        drawEnclosedCard(ctx, 36, 22, 396, "精确里程构成 // 50.46 KM", [
          { text: "9.3 + 37.9 + 3.3 = 50.46 公里", color: COLORS.gold, size: 21 },
          { text: "海底段占比超过四分之三", color: COLORS.cyan, size: 18 },
        ], COLORS.cyan, 1);
""",
    },

    # S13: World Status — Longest undersea tunnel section
    {
        "file": "map_v5_s13.html",
        "title": "S02 EP.04 S13 — 世界最长海底段隧道",
        "active_ch": 3,
        "ep_sub": "欧洲最长 · 世界最长海底段超级隧道",
        "motion": "zoomOut",
        "no_wrap": "true",
        "stages": "[{ center: [1.8, 50.6], zoom: 5.8, pitch: 22, bearing: -4 }]",
        "body": r"""
        const pUK = map.project(UK_SHAFT);
        const pFR = map.project(FR_SHAFT);
        const pM  = map.project(MID_PT);
        ctx.save();
        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(pUK.x, pUK.y); ctx.lineTo(pFR.x, pFR.y); ctx.stroke();
        ctx.restore();
        kit.drawTargetPing(pM.x, pM.y, t, 1, 56);

        drawEnclosedCard(ctx, 36, 26, 410, "世界工程坐标 // RECORDS", [
          { text: "通车时：欧洲最长超级隧道", color: COLORS.gold, size: 20 },
          { text: "海底段：37.9 km (世界最长海底段)", color: COLORS.cyan, size: 19 },
          { text: "铁路隧道：位居世界第三长", color: COLORS.ink, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S14: Cost £4.65B (1988–1994) vs ~£9.8B (2025)
    {
        "file": "map_v5_s14.html",
        "title": "S02 EP.04 S14 — 46.5亿英镑世纪豪赌",
        "active_ch": 3,
        "ep_sub": "1988–1994 最终造价约46.5亿英镑",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [1.51, 51.02], zoom: 7.5, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const baseY = 472;
        const p1 = EASE.power2Out(clamp(t / 1.8, 0, 1));
        const p2 = EASE.power2Out(clamp((t - 0.8) / 1.8, 0, 1));
        const h1 = 155 * p1, h2 = 315 * p2;

        ctx.save();
        ctx.strokeStyle = "rgba(148, 163, 184, 0.5)";
        ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(160, baseY); ctx.lineTo(920, baseY); ctx.stroke();

        // Bar 1: £4.65B (1994)
        ctx.fillStyle = "rgba(255, 184, 0, 0.45)";
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 3;
        ctx.fillRect(280, baseY - h1, 180, h1); ctx.strokeRect(280, baseY - h1, 180, h1);
        ctx.font = `700 26px ${MONO}`; ctx.fillStyle = COLORS.gold; ctx.textAlign = "center";
        ctx.fillText(`£${(4.65 * p1).toFixed(2)}B`, 370, baseY - h1 - 14);
        ctx.font = `700 19px ${SANS}`; ctx.fillStyle = COLORS.ink;
        ctx.fillText("1994 最终造价 (46.5亿英镑)", 370, baseY + 30);

        // Bar 2: ~£9.8B (2025)
        ctx.fillStyle = "rgba(255, 59, 48, 0.42)";
        ctx.strokeStyle = COLORS.red;
        ctx.fillRect(600, baseY - h2, 180, h2); ctx.strokeRect(600, baseY - h2, 180, h2);
        ctx.font = `700 26px ${MONO}`; ctx.fillStyle = COLORS.red;
        ctx.fillText(`≈£${(9.8 * p2).toFixed(1)}B`, 690, baseY - h2 - 14);
        ctx.font = `700 19px ${SANS}`; ctx.fillStyle = COLORS.ink;
        ctx.fillText("2025 折算现值 (近百亿英镑)", 690, baseY + 30);
        ctx.restore();

        drawEnclosedCard(ctx, 36, 22, 376, "世纪财政账单 // COST", [
          { text: "工期：1988 — 1994 (6年)", color: COLORS.ink, size: 19 },
          { text: "最终造价：约 46.5 亿英镑", color: COLORS.gold, size: 21 },
        ], COLORS.red, 1);
""",
    },

    # S15: Human Cost — 10 Workers Lost (1987–1993, 8 British)
    {
        "file": "map_v5_s15.html",
        "title": "S02 EP.04 S15 — 10名工人的生命代价",
        "active_ch": 3,
        "ep_sub": "1987–1993 施工代价 · 10名工人殉职",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [1.51, 51.02], zoom: 8.6, pitch: 20, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.56);
        const pUK = map.project(UK_SHAFT);
        const pFR = map.project(FR_SHAFT);

        ctx.save();
        ctx.strokeStyle = "rgba(248, 250, 252, 0.35)";
        ctx.lineWidth = 3;
        ctx.beginPath(); ctx.moveTo(pUK.x, pUK.y); ctx.lineTo(pFR.x, pFR.y); ctx.stroke();

        // 10 quiet amber commemorative lights along the tunnel
        const cnt = Math.floor(clamp(t / 2.8, 0, 1) * 10);
        for (let i = 0; i < cnt; i++) {
          const f = (i + 1) / 11;
          const px = lerp(pUK.x, pFR.x, f);
          const py = lerp(pUK.y, pFR.y, f);
          ctx.fillStyle = i < 8 ? COLORS.gold : COLORS.oceanBlue;
          ctx.beginPath(); ctx.arc(px, py, 6, 0, Math.PI * 2); ctx.fill();
          ctx.strokeStyle = "rgba(255, 184, 0, 0.45)";
          ctx.lineWidth = 1.6;
          ctx.beginPath(); ctx.arc(px, py, 14, 0, Math.PI * 2); ctx.stroke();
        }
        ctx.restore();

        drawEnclosedCard(ctx, 36, 26, 400, "工程背后 // 1987–1993", [
          { text: "施工期间殉职：10 名工人", color: COLORS.red, size: 22 },
          { text: "其中 8 名为英国侧施工人员", color: COLORS.gold, size: 19 },
          { text: "每一寸海底精度皆以血汗铸就", color: COLORS.ink, size: 18 },
        ], COLORS.red, 1);
""",
    },

    # S16: 1994.05.06 Official Opening at Calais (Queen Elizabeth II & Mitterrand)
    {
        "file": "map_v5_s16.html",
        "title": "S02 EP.04 S16 — 1994.05.06 加来正式开通",
        "active_ch": 3,
        "ep_sub": "1994年5月6日 · 女王与密特朗在加来开通",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [1.65, 50.96], zoom: 7.4, pitch: 24, bearing: 6 }]",
        "body": r"""
        const pCal = map.project(CALAIS);
        const pLon = map.project(LONDON);
        const pPar = map.project(PARIS);
        const ap = EASE.power2Out(clamp(t / 2.2, 0, 1));

        kit.drawArc(LONDON, CALAIS, ap, { color: COLORS.oceanBlue, lift: 24, topSafeFrac: 0.20 });
        kit.drawArc(CALAIS, PARIS,  ap, { color: COLORS.gold,      lift: 24, topSafeFrac: 0.20 });
        kit.drawTargetPing(pCal.x, pCal.y, t, 1, 56);
        kit.drawPill(pCal.x + 12, pCal.y - 34, "法国加来 · 开通仪式现场", COLORS.gold, 1);

        drawEnclosedCard(ctx, 36, 26, 416, "正式通车 // 1994.05.06", [
          { text: "地点：法国加来 (Calais)", color: COLORS.gold, size: 20 },
          { text: "见证：伊丽莎白二世 × 密特朗总统", color: COLORS.cyan, size: 19 },
          { text: "伦敦 — 巴黎陆路通道全线贯通", color: COLORS.ink, size: 18 },
        ], COLORS.gold, 1);
""",
    },

    # S17: Blind Meeting Underground — True Difficulty
    {
        "file": "map_v5_s17.html",
        "title": "S02 EP.04 S17 — 看不见的岩层里精准对口",
        "active_ch": 4,
        "ep_sub": "真正的难题 · 几十公里盲挖精准对口",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [1.51, 51.02], zoom: 8.6, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const cy = 320;
        const p = EASE.power2InOut(clamp(t / 3.0, 0, 1));
        const xL = lerp(120, 520, p);
        const xR = lerp(960, 560, p);

        ctx.save();
        // Opaque dark rock block
        ctx.fillStyle = "rgba(30, 41, 59, 0.72)";
        ctx.fillRect(60, 170, 960, 300);

        // Two glowing approaching tunnel dragons
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 14;
        ctx.beginPath(); ctx.moveTo(80, cy); ctx.lineTo(xL, cy); ctx.stroke();
        ctx.strokeStyle = COLORS.gold;
        ctx.beginPath(); ctx.moveTo(1000, cy); ctx.lineTo(xR, cy); ctx.stroke();

        // Docking lock ring at center
        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 3;
        ctx.setLineDash([8, 6]);
        ctx.beginPath(); ctx.arc(540, cy, 48, 0, Math.PI * 2); ctx.stroke();
        ctx.setLineDash([]);
        if (p > 0.92) kit.drawTargetPing(540, cy, t, 1, 66);
        ctx.restore();

        drawEnclosedCard(ctx, 36, 22, 410, "核心复盘 // BLIND DOCKING", [
          { text: "难点从来不是开挖本身", color: "#94A3B8", size: 19 },
          { text: "而是盲挖几十公里后分毫不差对口", color: COLORS.gold, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S18: Precision Honesty — NOT "a few cm", exact 30cm horiz / 8cm vert (zero overshoot!)
    {
        "file": "map_v5_s18.html",
        "title": "S02 EP.04 S18 — 精度辨析：水平30cm 垂直8cm",
        "active_ch": 4,
        "ep_sub": "较真数据 · 水平30厘米 垂直8厘米",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [1.51, 51.02], zoom: 8.2, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        const pA = clamp(t / 0.8, 0, 1);
        const pB = clamp((t - 0.9) / 0.9, 0, 1);

        ctx.save();
        ctx.globalAlpha = 0.70 * pA;
        ctx.fillStyle = "rgba(15, 23, 42, 0.88)";
        ctx.strokeStyle = "#64748B";
        ctx.lineWidth = 2;
        ctx.beginPath(); ctx.roundRect(110, 62, 860, 134, 10); ctx.fill(); ctx.stroke();
        ctx.font = `700 18px ${SANS}`; ctx.fillStyle = "#94A3B8";
        ctx.fillText("常见笼统误传", 142, 98);
        ctx.font = `700 28px ${SANS}`; ctx.fillStyle = "#CBD5E1";
        const mTxt = "“贯通误差只有几厘米”";
        ctx.fillText(mTxt, 142, 148);
        const mW = ctx.measureText(mTxt).width;
        const stP = EASE.power2Out(clamp((t - 0.6) / 0.6, 0, 1));
        ctx.strokeStyle = COLORS.red;
        ctx.lineWidth = 4.5;
        ctx.beginPath(); ctx.moveTo(140, 138); ctx.lineTo(lerp(140, 142 + mW, stP), 138); ctx.stroke();
        ctx.restore();

        if (pB > 0.01) {
          ctx.save();
          ctx.globalAlpha = pB;
          ctx.fillStyle = "rgba(8, 20, 38, 0.94)";
          ctx.strokeStyle = COLORS.gold;
          ctx.lineWidth = 3;
          ctx.beginPath(); ctx.roundRect(110, 238, 860, 260, 12); ctx.fill(); ctx.stroke();
          ctx.fillStyle = COLORS.gold;
          ctx.fillRect(110, 250, 7, 236);
          ctx.font = `700 18px ${SANS}`; ctx.fillStyle = COLORS.gold;
          ctx.fillText("维基原始记录 // VERIFIED PRECISION", 144, 282);
          ctx.font = `700 32px ${SANS}`; ctx.fillStyle = COLORS.ink;
          ctx.fillText("水平偏差 30 厘米 · 垂直偏差 8 厘米", 144, 344);
          ctx.font = `700 22px ${SANS}`; ctx.fillStyle = COLORS.cyan;
          ctx.fillText("把工程数字说准，才真正对得起这座丰碑", 144, 412);
          ctx.restore();
        }
""",
    },

    # S19: Eurostar High-Speed Link — London <-> Paris
    {
        "file": "map_v5_s19.html",
        "title": "S02 EP.04 S19 — 伦敦直抵巴黎高速通道",
        "active_ch": 4,
        "ep_sub": "海峡天堑变坦途 · 伦敦直抵巴黎",
        "motion": "zoomOut",
        "no_wrap": "true",
        "stages": "[{ center: [1.2, 50.2], zoom: 5.5, pitch: 26, bearing: -6 }]",
        "body": r"""
        const pLon = map.project(LONDON);
        const pPar = map.project(PARIS);
        const trP  = EASE.power2InOut(clamp(t / 2.8, 0, 1));

        kit.drawArc(LONDON, PARIS, trP, { color: COLORS.gold, lift: 36, topSafeFrac: 0.18 });
        kit.drawTargetPing(pLon.x, pLon.y, t, 1, 44);
        if (trP > 0.85) kit.drawTargetPing(pPar.x, pPar.y, t, 1, 44);

        kit.drawPill(pLon.x - 42, pLon.y - 26, "伦敦 LONDON", COLORS.oceanBlue, 1);
        kit.drawPill(pPar.x + 42, pPar.y + 28, "巴黎 PARIS", COLORS.gold, 1);

        drawEnclosedCard(ctx, 36, 26, 390, "跨海高铁 // EUROSTAR LINK", [
          { text: "高速列车呼啸穿越海床深处", color: COLORS.gold, size: 19 },
          { text: "千年天堑化作寻常地下坦途", color: COLORS.cyan, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S20: Scale Analogy — 30cm in 50.46km = Two Needles on a 100m Football Pitch
    {
        "file": "map_v5_s20.html",
        "title": "S02 EP.04 S20 — 足球场两端两根细针相撞",
        "active_ch": 4,
        "ep_sub": "十万分之一误差 · 足球场两根细针相撞",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [1.51, 51.02], zoom: 8.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const px = 140, py = 175, pw = 800, ph = 290;
        const p = EASE.power2Out(clamp(t / 2.4, 0, 1));

        ctx.save();
        // Tactical football pitch outline
        ctx.fillStyle = "rgba(16, 185, 129, 0.16)";
        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 2.5;
        ctx.fillRect(px, py, pw, ph); ctx.strokeRect(px, py, pw, ph);
        ctx.beginPath(); ctx.moveTo(px + pw * 0.5, py); ctx.lineTo(px + pw * 0.5, py + ph); ctx.stroke();
        ctx.beginPath(); ctx.arc(px + pw * 0.5, py + ph * 0.5, 58, 0, Math.PI * 2); ctx.stroke();

        // Two luminous needles flying from opposite goals to center spot
        const cy = py + ph * 0.5;
        const nL = lerp(px + 12, px + pw * 0.5 - 4, p);
        const nR = lerp(px + pw - 12, px + pw * 0.5 + 4, p);
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(px + 12, cy); ctx.lineTo(nL, cy); ctx.stroke();
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.beginPath(); ctx.moveTo(px + pw - 12, cy); ctx.lineTo(nR, cy); ctx.stroke();

        if (p > 0.92) kit.drawTargetPing(px + pw * 0.5, cy, t, 1, 56);
        ctx.restore();

        drawEnclosedCard(ctx, 36, 22, 430, "尺度换算 // < 1 / 100,000", [
          { text: "30 cm ÷ 50.46 km ≈ 0.00059%", color: COLORS.gold, size: 21 },
          { text: "等效于百米球场两端两根细针正中相撞", color: COLORS.cyan, size: 18 },
        ], COLORS.cyan, 1);
""",
    },

    # S21: Alignment Legacy — Two Forces Aligned Meet at Midpoint
    {
        "file": "map_v5_s21.html",
        "title": "S02 EP.04 S21 — 坐标对齐，中点相遇",
        "active_ch": 4,
        "ep_sub": "测量刻度遗产 · 只要方向一致终将相遇",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [1.51, 51.02], zoom: 7.5, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const cx = 540, cy = 290;
        const p = EASE.power2Out(clamp(t / 2.2, 0, 1));

        ctx.save();
        ctx.translate(cx, cy);
        ctx.rotate(t * 0.22);
        ctx.strokeStyle = "rgba(56, 189, 248, 0.28)";
        ctx.lineWidth = 2;
        ctx.setLineDash([12, 8]);
        ctx.beginPath(); ctx.arc(0, 0, 210, 0, Math.PI * 2); ctx.stroke();
        ctx.rotate(-t * 0.42);
        ctx.strokeStyle = "rgba(255, 184, 0, 0.36)";
        ctx.beginPath(); ctx.arc(0, 0, 145, 0, Math.PI * 2); ctx.stroke();
        ctx.setLineDash([]);
        ctx.restore();

        ctx.save();
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(140, cy); ctx.lineTo(lerp(140, cx - 10, p), cy); ctx.stroke();
        ctx.strokeStyle = COLORS.gold;
        ctx.beginPath(); ctx.moveTo(940, cy); ctx.lineTo(lerp(940, cx + 10, p), cy); ctx.stroke();
        if (p > 0.9) kit.drawTargetPing(cx, cy, t, 1, 56);
        ctx.restore();

        drawEnclosedCard(ctx, 210, 396, 660, "经纬卷宗 · 结语", [
          { text: "只要坐标对齐、方向一致，再深的海底也能精准相遇。", color: COLORS.ink, size: 22 },
        ], COLORS.gold, clamp((t - 0.8) / 0.7, 0, 1));
""",
    },

    # S22: Outro — Single non-wrapping ballistic arc across Eurasia to Japan's Tsugaru Strait (Seikan Tunnel S02 EP.05)
    {
        "file": "map_v5_s22.html",
        "title": "S02 EP.04 S22 — 下期预告日本青函隧道",
        "active_ch": 4,
        "ep_sub": "下期预告 · 日本津轻海峡青函隧道",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [65.0, 46.0], zoom: 1.5, pitch: 14, bearing: 0 }, { center: [140.33, 41.32], zoom: 4.5, pitch: 26, bearing: 4 }]",
        "body": r"""
        const arcP = EASE.power2Out(clamp(t / 3.4, 0, 1));
        const pFrom = map.project(MID_PT);
        const pTo   = map.project(SEIKAN);

        kit.drawPulse(pFrom.x, pFrom.y, t, COLORS.gold, 1, 42);
        kit.drawArc(MID_PT, SEIKAN, arcP, { color: COLORS.gold, lift: 76, topSafeFrac: 0.18 });

        if (arcP > 0.88) {
          kit.drawTargetPing(pTo.x, pTo.y, t, 1, 56);
          const cardA = clamp((t - 2.9) / 0.7, 0, 1);
          drawEnclosedCard(ctx, 230, 86, 620, "NEXT DOSSIER // SEASON 02 · EP.05", [
            { text: "日本青函隧道 · 津轻海峡", color: COLORS.gold, size: 30 },
            { text: "更长海底隧道 · 断层破碎带遭遇海水反复倒灌", color: COLORS.cyan, size: 20 },
          ], COLORS.red, cardA);
        }

        const fadeStart = Math.max(PAGE_LEN - 1.4, 4.8);
        if (t > fadeStart) {
          const fa = clamp((t - fadeStart) / 0.9, 0, 1);
          ctx.save();
          ctx.fillStyle = `rgba(5, 7, 11, ${fa * 0.90})`;
          ctx.fillRect(0, 0, W, H);
          ctx.globalAlpha = fa;
          ctx.textAlign = "center";
          ctx.font = `700 22px ${MONO}`;
          ctx.fillStyle = COLORS.gold;
          ctx.fillText("SEASON 02 // EP.05", W * 0.5, 260);
          ctx.font = `700 40px ${SANS}`;
          ctx.fillStyle = COLORS.ink;
          ctx.fillText("日本青函隧道 · 津轻海峡断层暗战", W * 0.5, 326);
          ctx.restore();
        }
""",
    },
]


def main():
    for s in SCENES:
        html = (
            HTML_TEMPLATE
            .replace("__TITLE__", s["title"])
            .replace("__CHAPTERS__", CHAPTERS_JS)
            .replace("__ACTIVE_CH__", str(s["active_ch"]))
            .replace("__EP_SUB__", s["ep_sub"])
            .replace("__MOTION__", s["motion"])
            .replace("__NO_WRAP__", s["no_wrap"])
            .replace("__STAGES__", s["stages"])
            .replace("__SHARED_HELPERS__", SHARED_HELPERS)
            .replace("__BODY__", s["body"])
        )
        out = EP_DIR / s["file"]
        out.write_text(html, encoding="utf-8")
    print(f"Generated {len(SCENES)} V5 HTML scenes in {EP_DIR}")


if __name__ == "__main__":
    main()
