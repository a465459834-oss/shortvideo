#!/usr/bin/env python3
"""
Generate 22 upgraded V5 tactical map & subsea tunnel engineering cutaway scenes for s02_ep05_seikan_tunnel
strictly matching shared/map_v5_kit.js (1080x608 16:9 tactical stage inside 1080x1920 vertical frame).
"""
from pathlib import Path

EP_DIR = Path(__file__).resolve().parent
CHAPTERS_JS = '["01 冠军反差", "02 断层倒灌", "03 百米贯通", "04 账单与维护", "05 尺度真相"]'

SHARED_HELPERS = r"""
      const { COLORS, EASE, clamp, lerp } = window.MAP_V5;
      const W = 1080, H = 608;
      const SANS = "'Microsoft YaHei', sans-serif";
      const MONO = "'Consolas', monospace";

      const AOMORI   = [140.35, 41.25];  // Honshu side (Tsugaru Peninsula)
      const HAKODATE = [140.42, 41.45];  // Hokkaido side (Matsumae Peninsula)
      const STRAIT_C = [140.38, 41.34];  // Tsugaru Strait western neck (tunnel axis)
      const EAST_NCK = [140.95, 41.55];  // Tsugaru Strait eastern neck
      const SAPPORO  = [141.35, 43.06];
      const TOKYO    = [139.87, 35.46];  // Tokyo Bay Aqua-Line (EP.06)

      function drawDarkOceanBackdrop(ctx, alpha = 0.60) {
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
        ctx.beginPath(); ctx.moveTo(tx, ty); ctx.lineTo(lx, ly); ctx.stroke();

        ctx.fillStyle = color;
        ctx.beginPath(); ctx.arc(tx, ty, 4, 0, Math.PI * 2); ctx.fill();

        ctx.font = `700 18px ${SANS}`;
        const tw = ctx.measureText(text).width + 20;
        const bh = 30;
        const bx = clamp(align === "right" ? lx - tw - 4 : lx + 4, 18, W - tw - 18);
        const by = clamp(ly - bh * 0.5, 16, H - bh - 16);

        ctx.fillStyle = "rgba(8, 15, 28, 0.90)";
        ctx.strokeStyle = color;
        ctx.lineWidth = 1.5;
        ctx.beginPath(); ctx.roundRect(bx, by, tw, bh, 5); ctx.fill(); ctx.stroke();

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
        epTag: "经纬卷宗 · 第二季 第 05 期",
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
    # S01: Opening Hook Paradox — 53.85 km total, only 23.3 km undersea
    {
        "file": "map_v5_s01.html",
        "title": "S02 EP.05 S01 — 总长第一与海底段反差",
        "active_ch": 0,
        "ep_sub": "日本青函隧道 · 41.34°N 140.87°E",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [140.42, 41.36], zoom: 7.4, pitch: 26, bearing: -10 }]",
        "body": r"""
        const pS = map.project([140.33, 41.15]);
        const pM1 = map.project(AOMORI);
        const pM2 = map.project(HAKODATE);
        const pN = map.project([140.46, 41.58]);
        const u = EASE.power2Out(clamp(t / 2.6, 0, 1));

        ctx.save();
        // Land approaches (Gold)
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(pS.x, pS.y); ctx.lineTo(pM1.x, pM1.y); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(pM2.x, pM2.y); ctx.lineTo(pN.x, pN.y); ctx.stroke();
        // Undersea segment (Cyan)
        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 6.5;
        ctx.beginPath(); ctx.moveTo(pM1.x, pM1.y); ctx.lineTo(lerp(pM1.x, pM2.x, u), lerp(pM1.y, pM2.y, u)); ctx.stroke();
        ctx.restore();

        const pC = map.project(STRAIT_C);
        kit.drawTargetPing(pC.x, pC.y, t, 1, 52);
        kit.drawPill(pS.x, pS.y + 24, "本州 · 青森", COLORS.gold, 1);
        kit.drawPill(pN.x, pN.y - 24, "北海道 · 函馆", COLORS.gold, 1);

        drawEnclosedCard(ctx, 646, 26, 396, "尺度反差 // SEIKAN TUNNEL", [
          { text: "隧道总长：53.85 公里 (世界第一)", color: COLORS.gold, size: 19 },
          { text: "海底段长：仅 23.30 公里", color: COLORS.cyan, size: 21 },
          { text: "轨道深度：海平面下约 100 米", color: COLORS.ink, size: 19 },
        ], COLORS.gold, clamp((t - 0.6) / 0.7, 0, 1));
""",
    },

    # S02: Tsugaru Strait — Two 20km necks & converging ocean currents
    {
        "file": "map_v5_s02.html",
        "title": "S02 EP.05 S02 — 津轻海峡两道20公里海颈",
        "active_ch": 0,
        "ep_sub": "津轻海峡 · 东西两道各宽约20公里",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [140.68, 41.42], zoom: 7.5, pitch: 22, bearing: 4 }]",
        "body": r"""
        const pW = map.project(STRAIT_C);
        const pE = map.project(EAST_NCK);

        // Animated current flow arrows from Japan Sea (west) to Pacific (east)
        ctx.save();
        for (let i = 0; i < 4; i++) {
          const fp = (t * 0.45 + i * 0.25) % 1;
          const fx = lerp(220, 880, fp);
          const fy = lerp(340, 275, fp) + Math.sin(fp * 8 + i) * 16;
          ctx.strokeStyle = `rgba(56, 189, 248, ${(1 - Math.abs(fp - 0.5) * 2) * 0.75})`;
          ctx.lineWidth = 3;
          ctx.beginPath(); ctx.moveTo(fx - 26, fy); ctx.lineTo(fx + 26, fy - 4); ctx.stroke();
        }
        ctx.restore();

        kit.drawTargetPing(pW.x, pW.y, t, 1, 46);
        kit.drawPulse(pE.x, pE.y, t, COLORS.oceanBlue, 1, 40);
        drawLeaderCallout(ctx, pW.x, pW.y, pW.x - 90, pW.y - 80, "西海颈：约 20 km (隧道选线)", COLORS.gold, "right", 1);
        drawLeaderCallout(ctx, pE.x, pE.y, pE.x + 40, pE.y + 80, "东海颈：约 20 km", COLORS.oceanBlue, "left", 1);

        drawEnclosedCard(ctx, 36, 26, 380, "海峡地貌 // TSUGARU STRAIT", [
          { text: "连接：本州青森 ↔ 北海道函馆", color: COLORS.ink, size: 19 },
          { text: "海况：太平洋与日本海寒暖流交汇", color: COLORS.oceanBlue, size: 18 },
        ], COLORS.oceanBlue, 1);
""",
    },

    # S03: 1954 Toya Maru Typhoon Tragedy — 5 Ferries, 1,430 Lives Lost
    {
        "file": "map_v5_s03.html",
        "title": "S02 EP.05 S03 — 1954洞爷丸台风海难",
        "active_ch": 0,
        "ep_sub": "1954 洞爷丸事故 · 5艘渡轮沉没1,430人遇难",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [140.55, 41.55], zoom: 7.8, pitch: 18, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.52);
        const pH = map.project([140.68, 41.72]);

        // Swirling dark typhoon spiral rings over Hakodate Bay
        ctx.save();
        ctx.translate(pH.x, pH.y);
        ctx.rotate(t * 0.9);
        for (let r = 55; r <= 195; r += 45) {
          ctx.strokeStyle = "rgba(255, 59, 48, 0.35)";
          ctx.lineWidth = 2.5;
          ctx.setLineDash([28, 16]);
          ctx.beginPath(); ctx.arc(0, 0, r, 0, Math.PI * 1.5); ctx.stroke();
        }
        ctx.setLineDash([]);
        ctx.restore();

        // 5 red warning markers representing the 5 lost ferries
        const wrecks = [[140.62,41.68],[140.66,41.74],[140.71,41.70],[140.60,41.75],[140.69,41.65]];
        const cnt = Math.floor(clamp(t / 2.2, 0, 1) * 5);
        wrecks.slice(0, cnt + 1).forEach(c => {
          const p = map.project(c);
          ctx.save();
          ctx.fillStyle = COLORS.red;
          ctx.beginPath(); ctx.arc(p.x, p.y, 6, 0, Math.PI * 2); ctx.fill();
          ctx.restore();
        });

        drawEnclosedCard(ctx, 36, 26, 400, "历史触发点 // 1954.09.26", [
          { text: "洞爷丸等 5 艘渡轮在台风中沉没", color: COLORS.red, size: 20 },
          { text: "遇难人数：1,430 人", color: COLORS.gold, size: 24 },
          { text: "诉求：修建永不沉没的跨海固定通道", color: COLORS.ink, size: 18 },
        ], COLORS.red, 1);
""",
    },

    # S04: 1971 Decision & 1972 Bidirectional Drilling — 17 Years
    {
        "file": "map_v5_s04.html",
        "title": "S02 EP.05 S04 — 1971开工与17年双向掘进",
        "active_ch": 0,
        "ep_sub": "1971决定开工 · 1972双向起钻历时17年",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [140.38, 41.34], zoom: 8.2, pitch: 24, bearing: -6 }]",
        "body": r"""
        const pA = map.project(AOMORI);
        const pH = map.project(HAKODATE);
        const pC = map.project(STRAIT_C);
        const adv = EASE.power2Out(clamp(t / 3.4, 0, 1));

        ctx.save();
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(pA.x, pA.y); ctx.lineTo(lerp(pA.x, pC.x, adv), lerp(pA.y, pC.y, adv)); ctx.stroke();
        ctx.strokeStyle = COLORS.cyan;
        ctx.beginPath(); ctx.moveTo(pH.x, pH.y); ctx.lineTo(lerp(pH.x, pC.x, adv), lerp(pH.y, pC.y, adv)); ctx.stroke();
        ctx.restore();

        kit.drawPill(pA.x - 45, pA.y + 26, "本州侧起钻点", COLORS.gold, 1);
        kit.drawPill(pH.x + 45, pH.y - 26, "北海道侧起钻点", COLORS.cyan, 1);

        const yr = Math.round(lerp(1971, 1988, adv));
        drawEnclosedCard(ctx, 36, 26, 396, "十七年长征 // 1971–1988", [
          { text: `建设年份：1971 — ${yr}`, color: COLORS.gold, size: 24 },
          { text: "1964 设公团 · 1972 双向起钻", color: COLORS.cyan, size: 18 },
          { text: "整整 17 年 · 几乎耗尽一代人", color: COLORS.ink, size: 18 },
        ], COLORS.gold, 1);
""",
    },

    # S05: Submarine Fault & Vertical Syncline Geology Cutaway
    {
        "file": "map_v5_s05.html",
        "title": "S02 EP.05 S05 — 火山岩与直立向斜断层带",
        "active_ch": 1,
        "ep_sub": "海底火山岩 · 近乎直立的向斜褶皱断层",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [140.38, 41.34], zoom: 8.2, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const seaY = 148, bedY = 238, tunY = 435;

        ctx.save();
        // Sea water
        ctx.fillStyle = "rgba(14, 165, 233, 0.18)";
        ctx.fillRect(40, seaY, 1000, bedY - seaY);
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 2.4;
        ctx.beginPath(); ctx.moveTo(40, seaY); ctx.lineTo(1040, seaY); ctx.stroke();

        // Honshu Volcanic/Andesite (Left) + Hokkaido Sedimentary (Right)
        ctx.fillStyle = "rgba(71, 85, 105, 0.72)";
        ctx.fillRect(40, bedY, 440, 320);
        ctx.fillStyle = "rgba(51, 65, 85, 0.72)";
        ctx.fillRect(480, bedY, 560, 320);

        // Nearly vertical syncline fold lines in the center
        for (let i = -3; i <= 3; i++) {
          ctx.strokeStyle = i === 0 ? COLORS.red : "rgba(255, 184, 0, 0.45)";
          ctx.lineWidth = i === 0 ? 4 : 2;
          ctx.beginPath();
          ctx.moveTo(540 + i * 36, bedY);
          ctx.quadraticCurveTo(540 + i * 18, 490, 540 + i * 32, 550);
          ctx.stroke();
        }

        // Tunnel boring straight through the soft fractured syncline core
        const p = EASE.power2Out(clamp(t / 3.0, 0, 1));
        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 8;
        ctx.beginPath(); ctx.moveTo(80, tunY); ctx.lineTo(lerp(80, 960, p), tunY); ctx.stroke();
        ctx.restore();

        drawLeaderCallout(ctx, 240, 330, 120, 490, "本州侧：火山岩 / 安山岩", COLORS.gold, "left", 1);
        drawLeaderCallout(ctx, 540, 330, 620, 290, "近乎直立向斜褶皱 · 破碎断层带", COLORS.red, "left", 1);
        drawLeaderCallout(ctx, 840, 360, 740, 490, "北海道侧：新第三纪沉积岩", COLORS.oceanBlue, "left", 1);

        drawEnclosedCard(ctx, 36, 22, 396, "海峡地质噩梦 // GEOLOGY", [
          { text: "火山岩 × 碎屑岩 × 直立向斜褶皱", color: COLORS.red, size: 19 },
        ], COLORS.red, 1);
""",
    },

    # S06: High-Pressure Water Flooding Saw-Tooth Tug-of-War
    {
        "file": "map_v5_s06.html",
        "title": "S02 EP.05 S06 — 高压海水顺裂缝反复倒灌",
        "active_ch": 1,
        "ep_sub": "高压涌水反复倒灌 · 抽水与掘进残酷拉锯",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [140.38, 41.34], zoom: 8.4, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        const cy = 340;
        const floodWave = (Math.sin(t * 2.8) + 1) * 0.5; // oscillating water level

        ctx.save();
        // Tunnel gallery outline
        ctx.fillStyle = "#0F172A";
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 3;
        ctx.fillRect(80, 220, 920, 240); ctx.strokeRect(80, 220, 920, 240);

        // Overhead jagged fault crack pouring pressurized blue water jets
        ctx.strokeStyle = COLORS.red;
        ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(520, 120); ctx.lineTo(545, 175); ctx.lineTo(532, 222); ctx.stroke();

        // Pressurized jet spray streams
        for (let i = -3; i <= 3; i++) {
          ctx.strokeStyle = "rgba(56, 189, 248, 0.78)";
          ctx.lineWidth = 3;
          ctx.beginPath();
          ctx.moveTo(532, 222);
          ctx.quadraticCurveTo(532 + i * 28, 300, 532 + i * 56, 456);
          ctx.stroke();
        }

        // Rising/falling flooded water pool inside tunnel
        const waterH = lerp(65, 155, floodWave);
        ctx.fillStyle = "rgba(14, 165, 233, 0.42)";
        ctx.fillRect(82, 460 - waterH, 916, waterH);
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 2.5;
        ctx.beginPath(); ctx.moveTo(82, 460 - waterH); ctx.lineTo(998, 460 - waterH); ctx.stroke();
        ctx.restore();

        drawLeaderCallout(ctx, 532, 222, 620, 155, "断层裂缝高压海水倒灌", COLORS.red, "left", 1);
        drawLeaderCallout(ctx, 320, 460 - waterH, 160, 495, "工地反复成水洞：抽水 → 注浆 → 再挖", COLORS.oceanBlue, "left", 1);

        drawEnclosedCard(ctx, 36, 22, 396, "涌水险情 // HIGH-PRESSURE INFLOW", [
          { text: "高压海水顺断层反复倒灌巷道", color: COLORS.oceanBlue, size: 19 },
          { text: "工程陷入漫长排水拉锯战", color: COLORS.red, size: 19 },
        ], COLORS.red, 1);
""",
    },

    # S07: Advance Grouting Curtain & Knee-Deep Water Push
    {
        "file": "map_v5_s07.html",
        "title": "S02 EP.05 S07 — 超前注浆止水一米米硬凿",
        "active_ch": 1,
        "ep_sub": "齐膝冰水中超前注浆止水 · 逐米硬凿",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [140.38, 41.34], zoom: 8.4, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const cy = 330;
        const groutP = EASE.power2Out(clamp(t / 2.6, 0, 1));

        ctx.save();
        // Tunnel face on left
        ctx.fillStyle = "#1E293B";
        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 3;
        ctx.fillRect(80, cy - 85, 340, 170); ctx.strokeRect(80, cy - 85, 340, 170);

        // Fan-shaped advance grouting boreholes injecting cement/chemical grout ahead of face
        const angles = [-0.55, -0.32, -0.12, 0.12, 0.32, 0.55];
        angles.forEach(ang => {
          const len = 340 * groutP;
          const ex = 420 + Math.cos(ang) * len;
          const ey = cy + Math.sin(ang) * len;
          ctx.strokeStyle = COLORS.gold;
          ctx.lineWidth = 3;
          ctx.beginPath(); ctx.moveTo(420, cy); ctx.lineTo(ex, ey); ctx.stroke();
          // Grout consolidation halo
          ctx.fillStyle = "rgba(255, 184, 0, 0.18)";
          ctx.beginPath(); ctx.arc(ex, ey, 26 * groutP, 0, Math.PI * 2); ctx.fill();
        });

        // Waterproof solidified rock shield ring
        if (groutP > 0.6) {
          ctx.strokeStyle = COLORS.cyan;
          ctx.lineWidth = 3;
          ctx.setLineDash([8, 6]);
          ctx.beginPath(); ctx.arc(420, cy, 330, -0.62, 0.62); ctx.stroke();
          ctx.setLineDash([]);
        }
        ctx.restore();

        drawLeaderCallout(ctx, 640, cy - 110, 680, 145, "扇形超前注浆 · 构筑止水帷幕", COLORS.gold, "left", 1);
        drawLeaderCallout(ctx, 260, cy + 85, 180, 490, "齐膝冰水中逐米稳步推进", COLORS.cyan, "left", 1);

        drawEnclosedCard(ctx, 36, 22, 390, "止水工法 // ADVANCE GROUTING", [
          { text: "先向岩体高压注浆封堵裂隙", color: COLORS.gold, size: 19 },
          { text: "再一米一米硬凿穿越破碎带", color: COLORS.cyan, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S08: Milestones Timeline (1982 -> 1983.01.27 Pilot -> 1985.03.10 Main)
    {
        "file": "map_v5_s08.html",
        "title": "S02 EP.05 S08 — 1982至1985贯通里程碑",
        "active_ch": 2,
        "ep_sub": "1983.01.27 导洞贯通 · 1985.03.10 主洞凿穿",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [140.38, 41.34], zoom: 8.2, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const yLine = 310, x0 = 120, x1 = 960;
        const p = EASE.power2Out(clamp(t / 3.4, 0, 1));

        ctx.save();
        ctx.strokeStyle = "rgba(148, 163, 184, 0.35)";
        ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(x0, yLine); ctx.lineTo(x1, yLine); ctx.stroke();

        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(x0, yLine); ctx.lineTo(lerp(x0, x1, p), yLine); ctx.stroke();

        const nodes = [
          { f: 0.15, yr: "1982年中",   lbl: "全线仅剩 1,000 米", col: COLORS.oceanBlue },
          { f: 0.52, yr: "1983.01.27", lbl: "先导导洞率先贯通",  col: COLORS.gold },
          { f: 0.90, yr: "1985.03.10", lbl: "青函主洞全线凿穿！", col: COLORS.cyan },
        ];
        nodes.forEach(n => {
          if (p < n.f) return;
          const nx = lerp(x0, x1, n.f);
          ctx.fillStyle = n.col;
          ctx.beginPath(); ctx.arc(nx, yLine, 11, 0, Math.PI * 2); ctx.fill();
          ctx.font = `700 22px ${MONO}`; ctx.fillStyle = n.col; ctx.textAlign = "center";
          ctx.fillText(n.yr, nx, yLine - 30);
          ctx.font = `700 20px ${SANS}`; ctx.fillStyle = COLORS.ink;
          ctx.fillText(n.lbl, nx, yLine + 44);
          if (n.f === 0.90) kit.drawTargetPing(nx, yLine, t, 1, 50);
        });
        ctx.restore();

        drawEnclosedCard(ctx, 36, 22, 396, "贯通时间轴 // BREAKTHROUGH", [
          { text: "1983.01.27 导洞贯通", color: COLORS.gold, size: 20 },
          { text: "1985.03.10 主洞凿穿", color: COLORS.cyan, size: 20 },
        ], COLORS.gold, 1);
""",
    },

    # S09: 100m Below Sea Level — Deepest Undersea Rail Tunnel at Opening
    {
        "file": "map_v5_s09.html",
        "title": "S02 EP.05 S09 — 海平面下100米世界最深",
        "active_ch": 2,
        "ep_sub": "轨道深埋海平面下100米 · 当年世界最深",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [140.38, 41.34], zoom: 8.2, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const seaY = 148, bedY = 310, trackY = 468;
        const p = EASE.power2Out(clamp(t / 2.2, 0, 1));

        ctx.save();
        ctx.fillStyle = "rgba(14, 165, 233, 0.18)";
        ctx.fillRect(60, seaY, 960, bedY - seaY);
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 2.6;
        ctx.beginPath(); ctx.moveTo(60, seaY); ctx.lineTo(1020, seaY); ctx.stroke();

        ctx.fillStyle = "#1E293B";
        ctx.fillRect(60, bedY, 960, 240);
        ctx.strokeStyle = COLORS.gold;
        ctx.beginPath(); ctx.moveTo(60, bedY); ctx.lineTo(1020, bedY); ctx.stroke();

        // Depth gauge bar descending from 0m to -100m
        const curY = lerp(seaY, trackY, p);
        ctx.strokeStyle = COLORS.red;
        ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(260, seaY); ctx.lineTo(260, curY); ctx.stroke();

        // Illuminated tunnel track at -100m
        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 8;
        ctx.beginPath(); ctx.moveTo(100, trackY); ctx.lineTo(980, trackY); ctx.stroke();
        ctx.restore();

        const curM = Math.round(lerp(0, 100, p));
        drawLeaderCallout(ctx, 260, curY, 350, 390, `轨道埋深：海平面以下 -${curM} 米`, COLORS.red, "left", 1);
        drawEnclosedCard(ctx, 36, 22, 410, "深度纪录 // -100M DEPTH", [
          { text: "轨道层位置：海平面下约 100 米", color: COLORS.red, size: 20 },
          { text: "通车时：世界最深海底铁路隧道", color: COLORS.gold, size: 19 },
        ], COLORS.red, 1);
""",
    },

    # S10: Length Duel — Seikan vs Channel Tunnel (Total vs Undersea)
    {
        "file": "map_v5_s10.html",
        "title": "S02 EP.05 S10 — 青函 vs 英吉利长度反差",
        "active_ch": 2,
        "ep_sub": "总长 53.85km 第一 · 海底段 23.3km 却落后",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [140.38, 41.34], zoom: 7.5, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        const p = EASE.power2Out(clamp(t / 2.2, 0, 1));
        const x0 = 190, maxW = 720;

        ctx.save();
        // Row 1: Seikan Tunnel (53.85km total, 23.3km undersea)
        const y1 = 215;
        ctx.font = `700 20px ${SANS}`; ctx.fillStyle = COLORS.ink; ctx.textAlign = "right";
        ctx.fillText("日本青函隧道", x0 - 18, y1 + 32);
        const w1Tot = maxW * (53.85 / 55) * p;
        const w1Sea = maxW * (23.3 / 55) * p;
        ctx.fillStyle = "rgba(255, 184, 0, 0.30)"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2.4;
        ctx.fillRect(x0, y1, w1Tot, 52); ctx.strokeRect(x0, y1, w1Tot, 52);
        ctx.fillStyle = "rgba(0, 229, 168, 0.55)"; ctx.strokeStyle = COLORS.cyan;
        ctx.fillRect(x0, y1, w1Sea, 52); ctx.strokeRect(x0, y1, w1Sea, 52);
        ctx.textAlign = "left"; ctx.font = `700 18px ${SANS}`;
        ctx.fillStyle = COLORS.ink; ctx.fillText("海底 23.3 km", x0 + 12, y1 + 32);
        ctx.fillStyle = COLORS.gold; ctx.fillText("总长 53.85 km ★", x0 + w1Tot + 12, y1 + 32);

        // Row 2: Channel Tunnel (50.46km total, 37.9km undersea)
        const y2 = 345;
        ctx.textAlign = "right"; ctx.font = `700 20px ${SANS}`; ctx.fillStyle = COLORS.ink;
        ctx.fillText("英吉利海峡隧道", x0 - 18, y2 + 32);
        const w2Tot = maxW * (50.46 / 55) * p;
        const w2Sea = maxW * (37.9 / 55) * p;
        ctx.fillStyle = "rgba(255, 184, 0, 0.22)"; ctx.strokeStyle = COLORS.gold;
        ctx.fillRect(x0, y2, w2Tot, 52); ctx.strokeRect(x0, y2, w2Tot, 52);
        ctx.fillStyle = "rgba(56, 189, 248, 0.55)"; ctx.strokeStyle = COLORS.oceanBlue;
        ctx.fillRect(x0, y2, w2Sea, 52); ctx.strokeRect(x0, y2, w2Sea, 52);
        ctx.textAlign = "left"; ctx.font = `700 18px ${SANS}`;
        ctx.fillStyle = COLORS.ink; ctx.fillText("海底 37.9 km ★", x0 + 12, y2 + 32);
        ctx.fillStyle = "#CBD5E1"; ctx.fillText("总长 50.46 km", x0 + w2Tot + 12, y2 + 32);
        ctx.restore();

        drawEnclosedCard(ctx, 36, 22, 430, "核心长度反差 // TOTAL vs UNDERSEA", [
          { text: "青函：总长第一 (53.85 > 50.46)", color: COLORS.gold, size: 19 },
          { text: "英吉利：海底段第一 (37.9 > 23.3)", color: COLORS.oceanBlue, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S11: True Undersea Champion Clarification
    {
        "file": "map_v5_s11.html",
        "title": "S02 EP.05 S11 — 水下穿行冠军辨析",
        "active_ch": 2,
        "ep_sub": "青函赢在总长 · 水下段英吉利37.9km夺冠",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [140.38, 41.34], zoom: 7.5, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        const p = clamp(t / 1.0, 0, 1);

        drawEnclosedCard(ctx, 80, 165, 430, "按总长排名 // TOTAL LENGTH", [
          { text: "冠军：日本青函隧道", color: COLORS.gold, size: 24 },
          { text: "53.85 公里 (含两岸长引道)", color: COLORS.ink, size: 19 },
        ], COLORS.gold, p);

        drawEnclosedCard(ctx, 570, 165, 430, "按海底段排名 // UNDERSEA ONLY", [
          { text: "冠军：英吉利海峡隧道", color: COLORS.oceanBlue, size: 24 },
          { text: "37.90 公里 (远超青函 23.3 km)", color: COLORS.cyan, size: 19 },
        ], COLORS.oceanBlue, clamp((t - 0.8) / 0.9, 0, 1));

        drawEnclosedCard(ctx, 210, 360, 660, "事实口径校准", [
          { text: "青函隧道“世界最长海底隧道”桂冠，赢在总长而非海底段。", color: COLORS.ink, size: 20 },
        ], COLORS.cyan, clamp((t - 1.5) / 0.8, 0, 1));
""",
    },

    # S12: Cost Explosion — 1.1 Trillion Yen (~12x Original Budget)
    {
        "file": "map_v5_s12.html",
        "title": "S02 EP.05 S12 — 1.1万亿日元暴涨12倍",
        "active_ch": 3,
        "ep_sub": "总造价约1.1万亿日元 · 接近原预算12倍",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [140.38, 41.34], zoom: 7.5, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const baseY = 468;
        const p1 = EASE.power2Out(clamp(t / 1.4, 0, 1));
        const p2 = EASE.power2Out(clamp((t - 0.7) / 2.0, 0, 1));
        const h1 = 32 * p1, h2 = 340 * p2;

        ctx.save();
        ctx.strokeStyle = "rgba(148, 163, 184, 0.5)";
        ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(160, baseY); ctx.lineTo(920, baseY); ctx.stroke();

        // Bar 1: Original Budget (~1x)
        ctx.fillStyle = "rgba(56, 189, 248, 0.45)";
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 2.5;
        ctx.fillRect(280, baseY - h1, 160, h1); ctx.strokeRect(280, baseY - h1, 160, h1);
        ctx.font = `700 22px ${SANS}`; ctx.fillStyle = COLORS.oceanBlue; ctx.textAlign = "center";
        ctx.fillText("原始预算 (1×)", 360, baseY - h1 - 14);
        ctx.font = `700 18px ${SANS}`; ctx.fillStyle = COLORS.ink;
        ctx.fillText("初期估算", 360, baseY + 28);

        // Bar 2: Final 1.1 Trillion Yen (~12x)
        ctx.fillStyle = "rgba(255, 59, 48, 0.48)";
        ctx.strokeStyle = COLORS.red;
        ctx.fillRect(600, baseY - h2, 180, h2); ctx.strokeRect(600, baseY - h2, 180, h2);
        ctx.font = `700 24px ${SANS}`; ctx.fillStyle = COLORS.red;
        ctx.fillText(`1.1万亿日元 (≈12×)`, 690, baseY - h2 - 14);
        ctx.font = `700 18px ${SANS}`; ctx.fillStyle = COLORS.ink;
        ctx.fillText("最终总投入 (≈70亿美元)", 690, baseY + 28);
        ctx.restore();

        drawEnclosedCard(ctx, 36, 22, 396, "预算失控 // ×12 BUDGET", [
          { text: "最终造价：约 1.1 万亿日元", color: COLORS.red, size: 21 },
          { text: "飙升幅度：接近原预算 12 倍", color: COLORS.gold, size: 20 },
        ], COLORS.red, 1);
""",
    },

    # S13: 1988.03.13 Official Opening
    {
        "file": "map_v5_s13.html",
        "title": "S02 EP.05 S13 — 1988.03.13正式通车",
        "active_ch": 3,
        "ep_sub": "1988年3月13日 · 跨海列车正式通车",
        "motion": "zoomOut",
        "no_wrap": "true",
        "stages": "[{ center: [140.42, 41.38], zoom: 7.6, pitch: 24, bearing: 6 }]",
        "body": r"""
        const pA = map.project(AOMORI);
        const pH = map.project(HAKODATE);
        const trU = (t * 0.35) % 1;

        ctx.save();
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(pA.x, pA.y); ctx.lineTo(pH.x, pH.y); ctx.stroke();

        // Luminous train light zipping from Honshu to Hokkaido
        const tx = lerp(pA.x, pH.x, trU), ty = lerp(pA.y, pH.y, trU);
        ctx.fillStyle = "#FFFFFF";
        ctx.shadowColor = COLORS.cyan;
        ctx.shadowBlur = 14;
        ctx.beginPath(); ctx.arc(tx, ty, 7, 0, Math.PI * 2); ctx.fill();
        ctx.restore();

        kit.drawPill(pA.x - 50, pA.y + 24, "本州 · 青森", COLORS.gold, 1);
        kit.drawPill(pH.x + 50, pH.y - 24, "北海道 · 函馆", COLORS.cyan, 1);

        drawEnclosedCard(ctx, 36, 26, 400, "正式通车 // 1988.03.13", [
          { text: "通车日期：1988年3月13日", color: COLORS.gold, size: 21 },
          { text: "本州 ↔ 北海道从此不再惧怕台风", color: COLORS.cyan, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S14: Ongoing Water Inflow + Earthquake Spikes + 30B Yen 30-Year Maintenance
    {
        "file": "map_v5_s14.html",
        "title": "S02 EP.05 S14 — 涌水衰减与地震骤增曲线",
        "active_ch": 3,
        "ep_sub": "大地震后涌水猛增 · 30年维护费约300亿日元",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [140.38, 41.34], zoom: 7.8, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const x0 = 120, y0 = 468, cw = 840, ch = 290;
        const p = EASE.power2Out(clamp(t / 3.2, 0, 1));

        ctx.save();
        ctx.fillStyle = "rgba(8, 15, 28, 0.84)";
        ctx.strokeStyle = "rgba(56, 189, 248, 0.35)";
        ctx.lineWidth = 1.8;
        ctx.beginPath(); ctx.roundRect(x0 - 30, y0 - ch - 26, cw + 60, ch + 78, 10); ctx.fill(); ctx.stroke();

        ctx.strokeStyle = COLORS.ink; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(x0, y0 - ch); ctx.lineTo(x0, y0); ctx.lineTo(x0 + cw, y0); ctx.stroke();

        // Decaying inflow curve with sharp earthquake spikes!
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 3.5;
        ctx.beginPath();
        const maxI = Math.floor(80 * p);
        for (let i = 0; i <= maxI; i++) {
          const f = i / 80;
          let val = 0.72 * Math.exp(-f * 1.8) + 0.16;
          // Two sharp seismic inflow spikes
          if (Math.abs(f - 0.42) < 0.04) val += (0.04 - Math.abs(f - 0.42)) * 9.5;
          if (Math.abs(f - 0.76) < 0.04) val += (0.04 - Math.abs(f - 0.76)) * 8.5;
          const px = x0 + f * cw;
          const py = y0 - clamp(val, 0.05, 0.96) * ch;
          if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.stroke();
        ctx.restore();

        if (p > 0.48) drawLeaderCallout(ctx, x0 + 0.42 * cw, y0 - 0.85 * ch, x0 + 0.48 * cw, y0 - 0.92 * ch, "大地震后涌水瞬间猛增！", COLORS.red, "left", 1);
        drawEnclosedCard(ctx, 36, 22, 430, "长期排水维护 // 1988–2018", [
          { text: "趋势：平时缓慢回落，强震后猛增", color: COLORS.oceanBlue, size: 18 },
          { text: "30年累计维护费：约 300 亿日元", color: COLORS.gold, size: 20 },
        ], COLORS.oceanBlue, 1);
""",
    },

    # S15: Closed Undersea Station at -100m
    {
        "file": "map_v5_s15.html",
        "title": "S02 EP.05 S15 — 百米海底车站停摆",
        "active_ch": 3,
        "ep_sub": "曾设海底车站 · 百米岩层深处静静停摆",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [140.38, 41.34], zoom: 8.6, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        const cx = 540, cy = 325;
        ctx.save();
        // Subsea cavern chamber schematic
        ctx.fillStyle = "#0F172A";
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 3;
        ctx.beginPath(); ctx.roundRect(180, cy - 95, 720, 190, 20); ctx.fill(); ctx.stroke();

        // Platform tracks + dimmed station lamps
        ctx.strokeStyle = "rgba(148, 163, 184, 0.45)";
        ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(180, cy + 40); ctx.lineTo(900, cy + 40); ctx.stroke();
        ctx.fillStyle = "#334155";
        ctx.fillRect(240, cy - 22, 600, 42);

        ctx.font = `700 22px ${SANS}`; ctx.fillStyle = "#94A3B8"; ctx.textAlign = "center";
        ctx.fillText("海平面以下 -100m · 原海底防灾/观光车站", cx, cy + 6);

        // Quiet CLOSED indicator badge
        const a = clamp((t - 0.8) / 0.7, 0, 1);
        ctx.globalAlpha = a;
        ctx.fillStyle = "rgba(127, 29, 29, 0.82)";
        ctx.strokeStyle = COLORS.red;
        ctx.lineWidth = 2.5;
        ctx.beginPath(); ctx.roundRect(cx - 120, cy - 78, 240, 40, 6); ctx.fill(); ctx.stroke();
        ctx.font = `700 19px ${SANS}`; ctx.fillStyle = "#FFFFFF";
        ctx.fillText("已停止客运 · 仅作防灾节点", cx, cy - 51);
        ctx.restore();

        drawEnclosedCard(ctx, 36, 22, 396, "深海遗址 // SUBSEA STATION", [
          { text: "曾为世界最深海底车站", color: COLORS.gold, size: 19 },
          { text: "随运营调整关闭，静静停摆海底", color: "#94A3B8", size: 18 },
        ], COLORS.gold, 1);
""",
    },

    # S16: 2016 Hokkaido Shinkansen & 2038 Sapporo Extension
    {
        "file": "map_v5_s16.html",
        "title": "S02 EP.05 S16 — 2016北海道新干线与2038札幌延伸",
        "active_ch": 3,
        "ep_sub": "2016 北海道新干线开通 · 2038 拟延至札幌",
        "motion": "zoomOut",
        "no_wrap": "true",
        "stages": "[{ center: [140.8, 42.1], zoom: 6.4, pitch: 24, bearing: 6 }]",
        "body": r"""
        const p1 = EASE.power2Out(clamp(t / 2.0, 0, 1));
        const p2 = EASE.power2Out(clamp((t - 1.4) / 2.0, 0, 1));

        kit.drawArc(AOMORI, HAKODATE, p1, { color: COLORS.cyan, lift: 18, topSafeFrac: 0.18 });
        kit.drawArc(HAKODATE, SAPPORO, p2, { color: COLORS.gold, lift: 24, topSafeFrac: 0.18 });

        const pA = map.project(AOMORI);
        const pH = map.project(HAKODATE);
        const pS = map.project(SAPPORO);
        kit.drawPill(pA.x - 45, pA.y + 22, "青森", COLORS.cyan, 1);
        kit.drawPill(pH.x + 50, pH.y + 10, "函馆 (2016)", COLORS.cyan, 1);
        if (p2 > 0.7) {
          kit.drawTargetPing(pS.x, pS.y, t, 1, 44);
          kit.drawPill(pS.x + 55, pS.y - 18, "札幌 (2038 规划)", COLORS.gold, 1);
        }

        drawEnclosedCard(ctx, 36, 26, 400, "高速重生 // SHINKANSEN", [
          { text: "2016年：北海道新干线正式通车", color: COLORS.cyan, size: 19 },
          { text: "2038年：规划一路高速延伸至札幌", color: COLORS.gold, size: 19 },
        ], COLORS.cyan, 1);
""",
    },

    # S17: Two Rulers — Winning Total Length vs Losing Undersea Length
    {
        "file": "map_v5_s17.html",
        "title": "S02 EP.05 S17 — 世界第一不止一种量法",
        "active_ch": 4,
        "ep_sub": "赢在总长 · 输在海底段 · 不止一种量法",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [140.38, 41.34], zoom: 7.5, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        const p = EASE.power2Out(clamp(t / 1.6, 0, 1));
        ctx.save();
        // Dual parallel rulers
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(140, 230); ctx.lineTo(lerp(140, 940, p), 230); ctx.stroke();
        ctx.font = `700 22px ${SANS}`; ctx.fillStyle = COLORS.gold;
        ctx.fillText("尺子 A · 隧道总长度：青函 53.85 km 胜出", 140, 204);

        ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(140, 360); ctx.lineTo(lerp(140, 620, p), 360); ctx.stroke();
        ctx.fillStyle = COLORS.oceanBlue;
        ctx.fillText("尺子 B · 纯海底段长度：青函仅 23.30 km (短于英吉利 37.9 km)", 140, 334);
        ctx.restore();

        drawEnclosedCard(ctx, 36, 22, 410, "双轨标尺 // TWO RULERS", [
          { text: "“世界第一”从来不止一种量法", color: COLORS.ink, size: 20 },
        ], COLORS.gold, 1);
""",
    },

    # S18: Cost vs Safety — 17 Years & 1.1T Yen for an Unsinkable Link
    {
        "file": "map_v5_s18.html",
        "title": "S02 EP.05 S18 — 经济账与安全账",
        "active_ch": 4,
        "ep_sub": "17年 × 1.1万亿日元 · 换一条永不封航的路",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [140.38, 41.34], zoom: 7.5, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        drawEnclosedCard(ctx, 80, 155, 420, "付出代价 // INVESTMENT", [
          { text: "工期：17 年 (整整一代人)", color: COLORS.gold, size: 20 },
          { text: "造价：1.1 万亿日元 (×12倍)", color: COLORS.red, size: 20 },
          { text: "维护：30 年约 300 亿日元", color: COLORS.ink, size: 19 },
        ], COLORS.red, clamp(t / 0.8, 0, 1));

        drawEnclosedCard(ctx, 580, 155, 420, "换回价值 // SAFETY LINK", [
          { text: "永不被台风切断的跨海动脉", color: COLORS.cyan, size: 20 },
          { text: "杜绝 1954 洞爷丸式海难重演", color: COLORS.oceanBlue, size: 19 },
          { text: "接入北海道新干线高速网", color: COLORS.ink, size: 19 },
        ], COLORS.cyan, clamp((t - 0.8) / 0.8, 0, 1));

        drawEnclosedCard(ctx, 210, 375, 660, "价值衡量", [
          { text: "这笔账值不值，取决于你用经济还是安全去衡量。", color: COLORS.gold, size: 21 },
        ], COLORS.gold, clamp((t - 1.5) / 0.7, 0, 1));
""",
    },

    # S19: Layered Eras — Ferries Above, High-Speed Trains -100m Below
    {
        "file": "map_v5_s19.html",
        "title": "S02 EP.05 S19 — 新时代叠在旧时代之下",
        "active_ch": 4,
        "ep_sub": "海面渡轮依旧 · 海底百米高铁无声飞驰",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [140.38, 41.34], zoom: 8.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.62);
        const u = clamp(t / Math.max(PAGE_LEN, 1), 0, 1);
        const seaY = 195, bedY = 315, tunY = 440;

        ctx.save();
        ctx.fillStyle = "rgba(14, 165, 233, 0.16)";
        ctx.fillRect(40, seaY, 1000, bedY - seaY);
        ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2.5;
        ctx.beginPath(); ctx.moveTo(40, seaY); ctx.lineTo(1040, seaY); ctx.stroke();

        // Ferry gliding on surface
        const fx = lerp(240, 820, u);
        ctx.fillStyle = "#E2E8F0"; ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(fx - 50, seaY); ctx.lineTo(fx + 50, seaY); ctx.lineTo(fx + 38, seaY - 18); ctx.lineTo(fx - 42, seaY - 18); ctx.closePath(); ctx.fill(); ctx.stroke();

        // Seabed & Shinkansen streaking -100m below
        ctx.fillStyle = "#1E293B";
        ctx.fillRect(40, bedY, 1000, 230);
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(40, tunY); ctx.lineTo(1040, tunY); ctx.stroke();

        const tx = lerp(900, 160, u);
        ctx.fillStyle = COLORS.cyan;
        ctx.beginPath(); ctx.roundRect(tx - 75, tunY - 12, 150, 24, 10); ctx.fill();
        ctx.restore();

        drawLeaderCallout(ctx, fx, seaY - 18, fx + 40, 118, "旧时代：海面渡轮仍在穿行", COLORS.oceanBlue, "left", 1);
        drawLeaderCallout(ctx, tx, tunY, clamp(tx + 90, 260, 760), 375, "新时代：百米海底新干线飞驰", COLORS.cyan, "left", 1);

        drawEnclosedCard(ctx, 36, 22, 370, "时空叠层 // LAYERED ERAS", [
          { text: "一个时代稳稳叠在另一个时代之下", color: COLORS.gold, size: 18 },
        ], COLORS.gold, 1);
""",
    },

    # S20: Naming Lesson — Ask Total vs Undersea First
    {
        "file": "map_v5_s20.html",
        "title": "S02 EP.05 S20 — 贴标签前先问清口径",
        "active_ch": 4,
        "ep_sub": "命名清醒注脚 · 总长还是水下那一段",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [140.38, 41.34], zoom: 7.5, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        drawEnclosedCard(ctx, 110, 125, 860, "超级工程清醒注脚 // CHECK THE DEFINITION", [
          { text: "贴上“世界之最”标签之前，必须先问清：", color: "#94A3B8", size: 22 },
          { text: "它量的究竟是总长 (53.85 km)，还是水下那一段 (23.3 km)？", color: COLORS.gold, size: 25 },
        ], COLORS.gold, clamp(t / 0.8, 0, 1));

        drawEnclosedCard(ctx, 110, 315, 860, "双维度对照", [
          { text: "青函隧道：总长世界第一  ｜  英吉利海峡隧道：海底段世界第一", color: COLORS.cyan, size: 22 },
        ], COLORS.cyan, clamp((t - 1.0) / 0.8, 0, 1));
""",
    },

    # S21: Numbers Never Lie — People Pick Angles
    {
        "file": "map_v5_s21.html",
        "title": "S02 EP.05 S21 — 数字从不说谎",
        "active_ch": 4,
        "ep_sub": "换了尺子冠军易主 · 数字从不说谎",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [140.38, 41.34], zoom: 7.5, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        const cx = 540, cy = 285;
        ctx.save();
        ctx.translate(cx, cy);
        ctx.rotate(t * 0.25);
        ctx.strokeStyle = "rgba(56, 189, 248, 0.28)";
        ctx.lineWidth = 2;
        ctx.setLineDash([12, 8]);
        ctx.beginPath(); ctx.arc(0, 0, 210, 0, Math.PI * 2); ctx.stroke();
        ctx.rotate(-t * 0.45);
        ctx.strokeStyle = "rgba(255, 184, 0, 0.36)";
        ctx.beginPath(); ctx.arc(0, 0, 145, 0, Math.PI * 2); ctx.stroke();
        ctx.setLineDash([]);
        ctx.restore();

        drawEnclosedCard(ctx, 170, 200, 740, "经纬卷宗 · 结语", [
          { text: "测量换了一把尺子，排行榜上的冠军就会瞬间易主。", color: COLORS.gold, size: 24 },
          { text: "工程数据从来不说谎，挑角度的往往只是解读数字的人。", color: COLORS.ink, size: 22 },
        ], COLORS.gold, clamp(t / 0.8, 0, 1));
""",
    },

    # S22: Outro — Single non-wrapping ballistic arc south to Tokyo Bay Aqua-Line (S02 EP.06)
    {
        "file": "map_v5_s22.html",
        "title": "S02 EP.05 S22 — 下期预告东京湾跨海公路",
        "active_ch": 4,
        "ep_sub": "下期预告 · 日本东京湾跨海公路",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [140.2, 38.6], zoom: 4.8, pitch: 18, bearing: 0 }, { center: [139.87, 35.46], zoom: 8.0, pitch: 28, bearing: -4 }]",
        "body": r"""
        const arcP = EASE.power2Out(clamp(t / 3.2, 0, 1));
        const pFrom = map.project(STRAIT_C);
        const pTo   = map.project(TOKYO);

        kit.drawPulse(pFrom.x, pFrom.y, t, COLORS.gold, 1, 40);
        kit.drawArc(STRAIT_C, TOKYO, arcP, { color: COLORS.gold, lift: 68, topSafeFrac: 0.18 });

        if (arcP > 0.88) {
          kit.drawTargetPing(pTo.x, pTo.y, t, 1, 56);
          const cardA = clamp((t - 2.8) / 0.7, 0, 1);
          drawEnclosedCard(ctx, 230, 86, 620, "NEXT DOSSIER // SEASON 02 · EP.06", [
            { text: "东京湾跨海公路 · 海萤人工岛", color: COLORS.gold, size: 30 },
            { text: "一半跨海大桥、一半海底隧道如何在海中央硬接？", color: COLORS.cyan, size: 20 },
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
          ctx.fillText("SEASON 02 // EP.06", W * 0.5, 260);
          ctx.font = `700 40px ${SANS}`;
          ctx.fillStyle = COLORS.ink;
          ctx.fillText("东京湾跨海公路 · 桥隧海中硬接", W * 0.5, 326);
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
