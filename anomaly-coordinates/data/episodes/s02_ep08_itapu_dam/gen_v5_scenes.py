#!/usr/bin/env python3
"""
Generate 22 upgraded V5 tactical map & hydropower cutaway scenes for s02_ep08_itapu_dam
strictly matching shared/map_v5_kit.js (1080x608 16:9 tactical stage inside 1080x1920 vertical frame).
"""
from pathlib import Path

EP_DIR = Path(__file__).resolve().parent
CHAPTERS_JS = '["01 河流改道", "02 双频共生", "03 峰值交接", "04 瀑布与生态", "05 命运共坝"]'

SHARED_HELPERS = r"""
      const { COLORS, EASE, clamp, lerp } = window.MAP_V5;
      const W = 1080, H = 608;
      const SANS = "'Microsoft YaHei', sans-serif";
      const MONO = "'Consolas', monospace";

      const ITAIPU    = [-54.589, -25.408]; // Itaipu Dam (Brazil-Paraguay border)
      const F_BRIDGE  = [-54.601, -25.510]; // Friendship Bridge (15km south)
      const GUAIRA    = [-54.254, -24.073]; // Submerged Guaira Falls
      const SAOPAULO  = [-46.633, -23.550]; // SE Brazil industrial hub (800km HVDC)
      const ASUNCION  = [-57.576, -25.264]; // Paraguay grid
      const ASWAN     = [32.878, 23.970];   // Aswan High Dam (EP.09)

      function drawDarkOceanBackdrop(ctx, alpha = 0.62) {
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
        ctx.beginPath(); ctx.roundRect(x, y, w, h, 8); ctx.fill(); ctx.stroke();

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
        epTag: "经纬卷宗 · 第二季 第 08 期",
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
    # S01: Opening Hook — 2 Turbines = Entire Iguazu Falls Flow
    {
        "file": "map_v5_s01.html",
        "title": "S02 EP.08 S01 — 两台机组顶得上伊瓜苏大瀑布",
        "active_ch": 0,
        "ep_sub": "伊泰普水电站 · 25.41°S 54.59°W",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [-54.589, -25.408], zoom: 9.2, pitch: 26, bearing: -10 }]",
        "body": r"""
        const pI = map.project(ITAIPU);
        kit.drawTargetPing(pI.x, pI.y, t, 1, 56);
        kit.drawPill(pI.x, pI.y - 34, "伊泰普水电站 · 巴拉那河", COLORS.gold, 1);

        drawEnclosedCard(ctx, 646, 26, 396, "体量反差 // ITAIPU DAM", [
          { text: "仅 2 台机组流量 ≈ 整座伊瓜苏瀑布", color: COLORS.cyan, size: 19 },
          { text: "全厂装机：20 台 × 700 MW = 14 GW", color: COLORS.gold, size: 18 },
          { text: "巴西 × 巴拉圭边境跨界巨坝", color: COLORS.ink, size: 19 },
        ], COLORS.gold, clamp((t - 0.5) / 0.7, 0, 1));
""",
    },

    # S02: 1973 Itaipu Treaty — Brazil & Paraguay Border Site
    {
        "file": "map_v5_s02.html",
        "title": "S02 EP.08 S02 — 1973伊泰普条约边境坝址",
        "active_ch": 0,
        "ep_sub": "1973《伊泰普条约》 · 友谊桥以北15公里",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [-54.59, -25.45], zoom: 9.4, pitch: 22, bearing: 4 }]",
        "body": r"""
        const pI = map.project(ITAIPU);
        const pB = map.project(F_BRIDGE);
        kit.drawTargetPing(pI.x, pI.y, t, 1, 48);
        kit.drawPulse(pB.x, pB.y, t, COLORS.cyan, 1, 34);
        kit.drawPill(pI.x - 140, pI.y, "巴拉圭 (西岸)", COLORS.cyan, 1);
        kit.drawPill(pI.x + 140, pI.y, "巴西 (东岸)", COLORS.gold, 1);
        kit.drawPill(pB.x + 70, pB.y + 24, "友谊桥 (南 15 km)", COLORS.oceanBlue, 1);

        drawEnclosedCard(ctx, 36, 26, 396, "跨国协议 // 1973.04.26", [
          { text: "签约：巴西 × 巴拉圭联合开发", color: COLORS.gold, size: 19 },
          { text: "界河：巴拉那河 (Paraná River)", color: COLORS.cyan, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S03: 1978.10.14 River Diversion Cutaway
    {
        "file": "map_v5_s03.html",
        "title": "S02 EP.08 S03 — 1978.10.14巴拉那河整体改道",
        "active_ch": 0,
        "ep_sub": "1978年10月14日 · 爆破明渠让巴拉那河改道",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [-54.589, -25.408], zoom: 10.2, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const p = EASE.power2InOut(clamp(t / 2.8, 0, 1));

        ctx.save();
        // Original riverbed drying out in center (brown/grey)
        ctx.fillStyle = `rgba(120, 113, 108, ${0.35 + p * 0.45})`;
        ctx.fillRect(460, 110, 120, 410);
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2; ctx.setLineDash([8, 6]);
        ctx.strokeRect(460, 110, 120, 410); ctx.setLineDash([]);

        // Diversion bypass channel glowing blue on right
        ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 36;
        ctx.beginPath();
        ctx.moveTo(520, 100);
        ctx.quadraticCurveTo(780, 160, 760, 315);
        ctx.quadraticCurveTo(750, 460, 520, 525);
        ctx.stroke();

        // Main dam foundation rising in dry old riverbed
        if (p > 0.5) {
          ctx.fillStyle = COLORS.gold;
          ctx.fillRect(445, 295, 150, 42);
        }
        ctx.restore();

        drawLeaderCallout(ctx, 520, 315, 240, 315, "原河床干涸露出 → 浇筑主坝地基", COLORS.gold, "right", 1);
        drawLeaderCallout(ctx, 760, 315, 810, 220, "人工导流明渠 · 整体改道", COLORS.oceanBlue, "left", 1);
        drawEnclosedCard(ctx, 36, 22, 396, "改道壮举 // 1978.10.14", [
          { text: "先让世界级大河让路，再在河心筑坝", color: COLORS.oceanBlue, size: 18 },
        ], COLORS.oceanBlue, 1);
""",
    },

    # S04: 50 Million Tons of Earth & Rock Moved
    {
        "file": "map_v5_s04.html",
        "title": "S02 EP.08 S04 — 搬动5,000万吨土石方",
        "active_ch": 0,
        "ep_sub": "搬动超过5,000万吨土石方 · 整体挪开河床",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [-54.589, -25.408], zoom: 9.8, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const p = EASE.power2Out(clamp(t / 2.2, 0, 1));
        const curTons = Math.round(5000 * p);

        drawEnclosedCard(ctx, 180, 155, 720, "超级土石方工程 // EXCAVATION", [
          { text: `累计搬动土石方：${curTons.toLocaleString()} 万吨`, color: COLORS.gold, size: 32 },
          { text: "奔流亿万年的巴拉那河床被整体挪开", color: COLORS.cyan, size: 22 },
          { text: "南美第二长河首次听从人类工程图纸安排", color: COLORS.ink, size: 20 },
        ], COLORS.gold, 1);
""",
    },

    # S05: 1982.10.13 Reservoir Impoundment — Guaira Falls Submerged, 10,000 Families Displaced
    {
        "file": "map_v5_s05.html",
        "title": "S02 EP.08 S05 — 瓜伊拉瀑布沉入水底",
        "active_ch": 0,
        "ep_sub": "1982.10.13 蓄水 · 淹没瓜伊拉瀑布与1万户家庭",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [-54.254, -24.073], zoom: 8.6, pitch: 22, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.50);
        const pG = map.project(GUAIRA);
        kit.drawTargetPing(pG.x, pG.y, t, 1, 56);
        kit.drawPill(pG.x, pG.y - 34, "瓜伊拉瀑布遗址 (已沉没)", COLORS.red, 1);

        drawEnclosedCard(ctx, 36, 26, 410, "蓄水代价 // 1982.10.13", [
          { text: "拆迁移民：约 10,000 户家庭搬离", color: COLORS.gold, size: 19 },
          { text: "瓜伊拉瀑布 (曾为最大流量瀑布之一)", color: COLORS.red, size: 19 },
          { text: "随水库蓄满永远从地图上消失", color: COLORS.ink, size: 18 },
        ], COLORS.red, 1);
""",
    },

    # S06: 1984.05.05 First 700MW Unit Online
    {
        "file": "map_v5_s06.html",
        "title": "S02 EP.08 S06 — 1984.05.05首台机组投运",
        "active_ch": 1,
        "ep_sub": "1984年5月5日 · 首台700MW机组并网发电",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [-54.589, -25.408], zoom: 10.2, pitch: 26, bearing: -8 }]",
        "body": r"""
        const pI = map.project(ITAIPU);
        kit.drawTargetPing(pI.x, pI.y, t, 1, 60);

        drawEnclosedCard(ctx, 36, 26, 400, "投运起点 // 1984.05.05", [
          { text: "首台 700 MW 水轮机组并网", color: COLORS.gold, size: 21 },
          { text: "1984 年正式成为伊泰普投运元年", color: COLORS.cyan, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S07: Capacity Step Ramp — 1984 -> 1991 (18 units) -> 2007 (20 units = 14GW)
    {
        "file": "map_v5_s07.html",
        "title": "S02 EP.08 S07 — 装机台阶升至14GW",
        "active_ch": 1,
        "ep_sub": "每年2–3台扩容 · 20台机组定格14GW",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [-54.589, -25.408], zoom: 9.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const baseY = 468;
        const bars = [
          { x: 200, h: 42,  val: "0.7 GW",  yr: "1984 首台", col: COLORS.oceanBlue, d: 0.0 },
          { x: 455, h: 275, val: "12.6 GW", yr: "1991 (18台)", col: COLORS.gold, d: 0.7 },
          { x: 710, h: 325, val: "14.0 GW", yr: "2007 (20台满编)", col: COLORS.cyan, d: 1.4 },
        ];
        ctx.save();
        ctx.strokeStyle = "rgba(148, 163, 184, 0.5)"; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(140, baseY); ctx.lineTo(940, baseY); ctx.stroke();
        bars.forEach(b => {
          const bp = EASE.power2Out(clamp((t - b.d) / 1.2, 0, 1));
          const ch = b.h * bp;
          ctx.fillStyle = b.col + "44"; ctx.strokeStyle = b.col; ctx.lineWidth = 3;
          ctx.fillRect(b.x, baseY - ch, 150, ch); ctx.strokeRect(b.x, baseY - ch, 150, ch);
          if (bp > 0.3) {
            ctx.font = `700 24px ${MONO}`; ctx.fillStyle = b.col; ctx.textAlign = "center";
            ctx.fillText(b.val, b.x + 75, baseY - ch - 12);
            ctx.font = `700 18px ${SANS}`; ctx.fillStyle = COLORS.ink;
            ctx.fillText(b.yr, b.x + 75, baseY + 28);
          }
        });
        ctx.restore();

        drawEnclosedCard(ctx, 36, 22, 400, "台阶式扩容 // 20 × 700 MW", [
          { text: "最终定格 14 GW · 统治榜首二十余年", color: COLORS.cyan, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S08: Dual-Frequency Plant — 10 Units 50Hz (Paraguay) vs 10 Units 60Hz (Brazil)
    {
        "file": "map_v5_s08.html",
        "title": "S02 EP.08 S08 — 50Hz与60Hz同坝双频共生",
        "active_ch": 1,
        "ep_sub": "10台50Hz供巴拉圭 · 10台60Hz供巴西",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [-54.589, -25.408], zoom: 9.6, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        // Left: 10 units 50Hz Paraguay
        drawEnclosedCard(ctx, 70, 150, 430, "西侧 10 台机组 // PARAGUAY", [
          { text: "电网频率：50 Hz", color: COLORS.cyan, size: 30 },
          { text: "装机份额：7,000 MW (50%)", color: COLORS.ink, size: 19 },
        ], COLORS.cyan, 1);

        // Right: 10 units 60Hz Brazil
        drawEnclosedCard(ctx, 580, 150, 430, "东侧 10 台机组 // BRAZIL", [
          { text: "电网频率：60 Hz", color: COLORS.gold, size: 30 },
          { text: "装机份额：7,000 MW (50%)", color: COLORS.ink, size: 19 },
        ], COLORS.gold, 1);

        // Animated live sine waves below each side (50Hz vs 60Hz)
        ctx.save();
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 3;
        ctx.beginPath();
        for (let i = 0; i <= 390; i += 4) {
          const py = 385 + Math.sin(i * 0.055 - t * 6.0) * 34;
          if (i === 0) ctx.moveTo(90 + i, py); else ctx.lineTo(90 + i, py);
        }
        ctx.stroke();

        ctx.strokeStyle = COLORS.gold;
        ctx.beginPath();
        for (let i = 0; i <= 390; i += 4) {
          const py = 385 + Math.sin(i * 0.068 - t * 7.2) * 34;
          if (i === 0) ctx.moveTo(600 + i, py); else ctx.lineTo(600 + i, py);
        }
        ctx.stroke();
        ctx.restore();
""",
    },

    # S09: Paraguay Surplus Power Exported Back to Brazil
    {
        "file": "map_v5_s09.html",
        "title": "S02 EP.08 S09 — 巴拉圭余电反送回巴西",
        "active_ch": 1,
        "ep_sub": "各分一半发电权 · 巴拉圭余电经换流站反送巴西",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [-52.5, -24.5], zoom: 5.5, pitch: 18, bearing: 0 }]",
        "body": r"""
        const ap = EASE.power2Out(clamp(t / 2.4, 0, 1));
        kit.drawArc(ITAIPU, ASUNCION, ap, { color: COLORS.cyan, lift: 22, topSafeFrac: 0.18 });
        kit.drawArc(ITAIPU, SAOPAULO, ap, { color: COLORS.gold, lift: 36, topSafeFrac: 0.18 });

        const pI = map.project(ITAIPU);
        const pA = map.project(ASUNCION);
        const pS = map.project(SAOPAULO);
        kit.drawTargetPing(pI.x, pI.y, t, 1, 44);
        kit.drawPill(pA.x, pA.y + 26, "巴拉圭电网", COLORS.cyan, 1);
        kit.drawPill(pS.x, pS.y - 26, "巴西东南部 (承接余电)", COLORS.gold, 1);

        drawEnclosedCard(ctx, 36, 26, 410, "跨国余电调度 // POWER FLOW", [
          { text: "巴拉圭余电经直流换流站反送巴西", color: COLORS.gold, size: 18 },
        ], COLORS.gold, 1);
""",
    },

    # S10: 2016 World Record — 103.1 TWh
    {
        "file": "map_v5_s10.html",
        "title": "S02 EP.08 S10 — 2016年1,031亿度世界纪录",
        "active_ch": 2,
        "ep_sub": "2016年发电103.1 TWh · 创当时单站世界纪录",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [-54.589, -25.408], zoom: 9.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const p = EASE.power2Out(clamp(t / 2.0, 0, 1));
        const cur = (1031 * p).toFixed(0);
        drawEnclosedCard(ctx, 180, 155, 720, "历史发电巅峰 // 2016 WORLD RECORD", [
          { text: `2016 年单站发电量：${cur} 亿度`, color: COLORS.gold, size: 34 },
          { text: "103.1 TWh · 创下当时全球单座电站最高纪录", color: COLORS.cyan, size: 21 },
          { text: "一条巴拉那河撑起南美两国的工业电力", color: COLORS.ink, size: 20 },
        ], COLORS.gold, 1);
""",
    },

    # S11: 2020 Peak Handover — Itaipu 103.1 TWh -> Three Gorges 111.8 TWh
    {
        "file": "map_v5_s11.html",
        "title": "S02 EP.08 S11 — 2020年发电纪录交接给三峡",
        "active_ch": 2,
        "ep_sub": "2016 伊泰普103.1TWh → 2020 三峡111.8TWh",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [-54.589, -25.408], zoom: 8.6, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const baseY = 468;
        const p1 = EASE.power2Out(clamp(t / 1.5, 0, 1));
        const p2 = EASE.power2Out(clamp((t - 0.8) / 1.5, 0, 1));
        const h1 = 290 * p1, h2 = 318 * p2;

        ctx.save();
        ctx.strokeStyle = "rgba(148, 163, 184, 0.5)"; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(160, baseY); ctx.lineTo(920, baseY); ctx.stroke();

        ctx.fillStyle = "rgba(255, 184, 0, 0.42)"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.fillRect(280, baseY - h1, 180, h1); ctx.strokeRect(280, baseY - h1, 180, h1);
        ctx.font = `700 26px ${MONO}`; ctx.fillStyle = COLORS.gold; ctx.textAlign = "center";
        ctx.fillText("103.1 TWh", 370, baseY - h1 - 14);
        ctx.font = `700 19px ${SANS}`; ctx.fillStyle = COLORS.ink;
        ctx.fillText("2016 伊泰普 (1,031亿度)", 370, baseY + 28);

        ctx.fillStyle = "rgba(0, 229, 168, 0.45)"; ctx.strokeStyle = COLORS.cyan;
        ctx.fillRect(600, baseY - h2, 180, h2); ctx.strokeRect(600, baseY - h2, 180, h2);
        ctx.font = `700 26px ${MONO}`; ctx.fillStyle = COLORS.cyan;
        ctx.fillText("111.8 TWh ★", 690, baseY - h2 - 14);
        ctx.font = `700 19px ${SANS}`; ctx.fillStyle = COLORS.ink;
        ctx.fillText("2020 三峡大坝 (1,118亿度)", 690, baseY + 28);
        ctx.restore();

        drawEnclosedCard(ctx, 36, 22, 396, "巅峰交接 // RECORD HANDOVER", [
          { text: "两座跨洲超级水电站的冠军接力", color: COLORS.cyan, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S12: World #2 Installed Capacity — Ranking Is Never the Finish Line
    {
        "file": "map_v5_s12.html",
        "title": "S02 EP.08 S12 — 14GW稳居世界装机第二",
        "active_ch": 2,
        "ep_sub": "装机14GW位居世界第二 · 统治榜单二十余年",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [-54.589, -25.408], zoom: 8.8, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        drawEnclosedCard(ctx, 130, 155, 820, "全球装机排位 // GLOBAL RANKING", [
          { text: "世界第一：中国三峡大坝 (22.5 GW)", color: COLORS.cyan, size: 23 },
          { text: "世界第二：南美伊泰普水电站 (14.0 GW)", color: COLORS.gold, size: 25 },
          { text: "纪录终会被打破，但伊泰普曾统治榜首超过二十年", color: COLORS.ink, size: 20 },
        ], COLORS.gold, clamp(t / 0.8, 0, 1));
""",
    },

    # S13: Two 600kV HVDC Lines — 800km to Southeast Brazil
    {
        "file": "map_v5_s13.html",
        "title": "S02 EP.08 S13 — 两条600kV直流跨越800公里",
        "active_ch": 2,
        "ep_sub": "两条600kV特高压直流 · 跨越800公里直抵圣保罗",
        "motion": "zoomOut",
        "no_wrap": "true",
        "stages": "[{ center: [-50.5, -24.4], zoom: 5.8, pitch: 22, bearing: -4 }]",
        "body": r"""
        const ap = EASE.power2Out(clamp(t / 2.6, 0, 1));
        kit.drawArc(ITAIPU, SAOPAULO, ap, { color: COLORS.gold, lift: 32, topSafeFrac: 0.18 });
        kit.drawArc(ITAIPU, SAOPAULO, ap, { color: COLORS.cyan, lift: 52, topSafeFrac: 0.18 });

        const pI = map.project(ITAIPU);
        const pS = map.project(SAOPAULO);
        kit.drawTargetPing(pI.x, pI.y, t, 1, 40);
        if (ap > 0.85) kit.drawTargetPing(pS.x, pS.y, t, 1, 48);
        kit.drawPill(pS.x, pS.y - 30, "圣保罗 / 巴西东南部工业区", COLORS.gold, 1);

        drawEnclosedCard(ctx, 36, 26, 410, "特高压外送 // 600kV HVDC", [
          { text: "线路：两条 600 kV 特高压直流线", color: COLORS.gold, size: 19 },
          { text: "跨度：800 公里直供核心工业带", color: COLORS.cyan, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S14: 118m Design Head — Single Unit Output > 750MW
    {
        "file": "map_v5_s14.html",
        "title": "S02 EP.08 S14 — 118米设计水头与750MW超发",
        "active_ch": 3,
        "ep_sub": "设计水头118米 · 丰水季单机常超750MW",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [-54.589, -25.408], zoom: 9.6, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const baseY = 475, p = EASE.power2Out(clamp(t / 2.2, 0, 1));
        const headH = lerp(180, 290, p);
        ctx.save();
        ctx.fillStyle = "rgba(56, 189, 248, 0.34)";
        ctx.fillRect(80, baseY - headH, 390, headH);
        ctx.fillStyle = "#475569"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.fillRect(470, baseY - 310, 72, 310); ctx.strokeRect(470, baseY - 310, 72, 310);
        ctx.fillStyle = "rgba(0, 229, 168, 0.24)";
        ctx.fillRect(542, baseY - 85, 458, 85);
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.beginPath(); ctx.moveTo(605, baseY - headH); ctx.lineTo(605, baseY - 85); ctx.stroke();
        ctx.restore();

        const curMw = Math.round(lerp(700, 755, p));
        drawLeaderCallout(ctx, 605, baseY - (headH + 85) * 0.5, 670, 260, "设计水头：118 米 (丰水季更高)", COLORS.gold, "left", 1);
        drawEnclosedCard(ctx, 36, 22, 400, "超发能力 // >750 MW/UNIT", [
          { text: "额定单机：700 MW", color: COLORS.ink, size: 19 },
          { text: `高水头实发：${curMw} MW+`, color: COLORS.cyan, size: 22 },
        ], COLORS.cyan, 1);
""",
    },

    # S15: Ecological Side Effect — Fish Species Invasion After Guaira Falls Submerged
    {
        "file": "map_v5_s15.html",
        "title": "S02 EP.08 S15 — 瀑布消失后的鱼类物种入侵",
        "active_ch": 3,
        "ep_sub": "天然屏障消失 · 上下游鱼类互相入侵水域",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [-54.254, -24.073], zoom: 9.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const cy = 325, p = EASE.power2InOut(clamp(t / 2.8, 0, 1));
        ctx.save();
        // Former waterfall barrier (fading red dashed vertical line)
        ctx.strokeStyle = `rgba(255, 59, 48, ${lerp(0.85, 0.15, p)})`;
        ctx.lineWidth = 4; ctx.setLineDash([8, 6]);
        ctx.beginPath(); ctx.moveTo(540, 175); ctx.lineTo(540, 475); ctx.stroke();
        ctx.setLineDash([]);

        // Upstream species crossing right (cyan) & Downstream species crossing left (gold)
        const xUp = lerp(220, 780, p);
        const xDn = lerp(860, 300, p);
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(160, cy - 45); ctx.lineTo(xUp, cy - 45); ctx.stroke();
        ctx.strokeStyle = COLORS.gold;
        ctx.beginPath(); ctx.moveTo(920, cy + 45); ctx.lineTo(xDn, cy + 45); ctx.stroke();
        ctx.restore();

        kit.drawPill(280, cy - 95, "上游鱼群越界南下 →", COLORS.cyan, 1);
        kit.drawPill(800, cy + 95, "← 下游鱼群越界北上", COLORS.gold, 1);
        drawEnclosedCard(ctx, 36, 22, 430, "生态账本 // SPECIES INVASION", [
          { text: "瓜伊拉瀑布天然生态屏障消失", color: COLORS.red, size: 19 },
          { text: "原本隔绝百万年的鱼类互相入侵", color: COLORS.gold, size: 18 },
        ], COLORS.red, 1);
""",
    },

    # S16: 10-Year Average Generation (2012–2021) — 89.22 TWh vs Three Gorges 97.22 TWh
    {
        "file": "map_v5_s16.html",
        "title": "S02 EP.08 S16 — 十年年均892.2亿度稳居全球第二",
        "active_ch": 3,
        "ep_sub": "2012–2021 年均892.2亿度 · 仅次于三峡",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [-54.589, -25.408], zoom: 8.6, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const p = EASE.power2Out(clamp(t / 2.0, 0, 1));
        const x0 = 220, maxW = 660;
        ctx.save();
        // Three Gorges 97.22 TWh
        ctx.fillStyle = "rgba(0, 229, 168, 0.40)"; ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 2.5;
        ctx.fillRect(x0, 215, maxW * (97.22 / 105) * p, 56); ctx.strokeRect(x0, 215, maxW * (97.22 / 105) * p, 56);
        ctx.font = `700 20px ${SANS}`; ctx.fillStyle = COLORS.ink; ctx.textAlign = "right";
        ctx.fillText("三峡大坝", x0 - 18, 250);
        ctx.textAlign = "left"; ctx.fillStyle = COLORS.cyan;
        ctx.fillText("97.22 TWh / 年", x0 + maxW * (97.22 / 105) * p + 12, 250);

        // Itaipu 89.22 TWh
        ctx.fillStyle = "rgba(255, 184, 0, 0.44)"; ctx.strokeStyle = COLORS.gold;
        ctx.fillRect(x0, 335, maxW * (89.22 / 105) * p, 56); ctx.strokeRect(x0, 335, maxW * (89.22 / 105) * p, 56);
        ctx.textAlign = "right"; ctx.fillStyle = COLORS.ink;
        ctx.fillText("伊泰普", x0 - 18, 370);
        ctx.textAlign = "left"; ctx.fillStyle = COLORS.gold;
        ctx.fillText("89.22 TWh / 年", x0 + maxW * (89.22 / 105) * p + 12, 370);
        ctx.restore();

        drawEnclosedCard(ctx, 36, 22, 410, "十年长跑 // 2012–2021 AVG", [
          { text: "以 14 GW 装机逼近 22.5 GW 发电量", color: COLORS.gold, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S17: 2006.09 & 2007.03 Final 2 Units Completed
    {
        "file": "map_v5_s17.html",
        "title": "S02 EP.08 S17 — 2007年20台机组全部满编",
        "active_ch": 3,
        "ep_sub": "2006–2007 补齐最后两台 · 三十余年收官",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [-54.589, -25.408], zoom: 10.6, pitch: 26, bearing: 6 }]",
        "body": r"""
        const pI = map.project(ITAIPU);
        kit.drawTargetPing(pI.x, pI.y, t, 1, 56);
        drawEnclosedCard(ctx, 36, 26, 410, "全面收官 // 2006–2007", [
          { text: "2006.09 & 2007.03 最后两台投运", color: COLORS.gold, size: 19 },
          { text: "20 台满编定格 14 GW · 跨越三十余年", color: COLORS.cyan, size: 18 },
        ], COLORS.cyan, 1);
""",
    },

    # S18: Two Nations' Destiny on One Concrete Dam
    {
        "file": "map_v5_s18.html",
        "title": "S02 EP.08 S18 — 两国工业命运押在同一道坝",
        "active_ch": 4,
        "ep_sub": "跨国界河重量 · 两国命运共系一坝",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [-54.589, -25.408], zoom: 8.8, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        drawEnclosedCard(ctx, 130, 165, 820, "跨国命运 // SHARED DESTINY", [
          { text: "一条跨国界河的真正重量，不只在于每秒奔流多少水，", color: "#94A3B8", size: 21 },
          { text: "而在于巴西与巴拉圭数千万人的工业与民生，", color: COLORS.gold, size: 24 },
          { text: "全部把能源命脉押在了同一道混凝土巨坝上。", color: COLORS.cyan, size: 24 },
        ], COLORS.gold, clamp(t / 0.8, 0, 1));
""",
    },

    # S19: Friendship Bridge & Shared Parana River
    {
        "file": "map_v5_s19.html",
        "title": "S02 EP.08 S19 — 友谊桥与共用的巴拉那河",
        "active_ch": 4,
        "ep_sub": "南行15公里友谊桥 · 同一份条约切出双频电网",
        "motion": "zoomOut",
        "no_wrap": "true",
        "stages": "[{ center: [-54.595, -25.46], zoom: 9.8, pitch: 24, bearing: -6 }]",
        "body": r"""
        const pI = map.project(ITAIPU);
        const pB = map.project(F_BRIDGE);
        ctx.save();
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(pI.x, pI.y); ctx.lineTo(pB.x, pB.y); ctx.stroke();
        ctx.restore();
        kit.drawTargetPing(pI.x, pI.y, t, 1, 44);
        kit.drawPulse(pB.x, pB.y, t, COLORS.gold, 1, 40);
        kit.drawPill(pI.x, pI.y - 30, "伊泰普巨坝", COLORS.gold, 1);
        kit.drawPill(pB.x, pB.y + 30, "友谊桥 · 两国共用界河", COLORS.cyan, 1);
""",
    },

    # S20: Four Intertwined Threads — Power, Resettlement, Ecology, HVDC
    {
        "file": "map_v5_s20.html",
        "title": "S02 EP.08 S20 — 驯服大河的四条真实账单",
        "active_ch": 4,
        "ep_sub": "发电 × 移民 × 生态 × 输电 · 完整工程账单",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [-54.589, -25.408], zoom: 8.6, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        drawEnclosedCard(ctx, 130, 140, 820, "驯服大河的完整账单 // FULL LEDGER", [
          { text: "01 澎湃发电：14 GW 双频机组，年均近 900 亿度", color: COLORS.gold, size: 21 },
          { text: "02 移民迁徙：约 10,000 户家庭告别故土", color: COLORS.ink, size: 21 },
          { text: "03 生态剧变：瓜伊拉瀑布消失，上下游鱼类互侵", color: COLORS.red, size: 21 },
          { text: "04 特高压网：两条 600 kV 直流跨越 800 公里", color: COLORS.cyan, size: 21 },
        ], COLORS.gold, clamp(t / 0.8, 0, 1));
""",
    },

    # S21: Closing Reflection — Only the Diverted River Remembers
    {
        "file": "map_v5_s21.html",
        "title": "S02 EP.08 S21 — 被改道的河记得原来的样子",
        "active_ch": 4,
        "ep_sub": "冠军会换 · 纪录会破 · 只有大河铭记原貌",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [-54.589, -25.408], zoom: 8.2, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        const cx = 540, cy = 285;
        ctx.save();
        ctx.translate(cx, cy);
        ctx.rotate(t * 0.22);
        ctx.strokeStyle = "rgba(56, 189, 248, 0.28)"; ctx.lineWidth = 2; ctx.setLineDash([12, 8]);
        ctx.beginPath(); ctx.arc(0, 0, 210, 0, Math.PI * 2); ctx.stroke();
        ctx.rotate(-t * 0.42);
        ctx.strokeStyle = "rgba(255, 184, 0, 0.36)";
        ctx.beginPath(); ctx.arc(0, 0, 145, 0, Math.PI * 2); ctx.stroke();
        ctx.setLineDash([]);
        ctx.restore();

        drawEnclosedCard(ctx, 160, 200, 760, "经纬卷宗 · 结语", [
          { text: "世界冠军终会易主，发电纪录也终会被刷新；", color: COLORS.gold, size: 24 },
          { text: "只有被改道的巴拉那河，仍铭记着原本奔腾的模样。", color: COLORS.ink, size: 22 },
        ], COLORS.gold, clamp(t / 0.8, 0, 1));
""",
    },

    # S22: Outro — Single non-wrapping ballistic arc across Atlantic to Aswan High Dam (S02 EP.09)
    {
        "file": "map_v5_s22.html",
        "title": "S02 EP.08 S22 — 下期预告埃及阿斯旺高坝",
        "active_ch": 4,
        "ep_sub": "下期预告 · 北非尼罗河阿斯旺高坝",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [-10.0, 0.0], zoom: 1.25, pitch: 12, bearing: 0 }, { center: [32.88, 23.97], zoom: 5.0, pitch: 24, bearing: 4 }]",
        "body": r"""
        const arcP = EASE.power2Out(clamp(t / 3.4, 0, 1));
        const pFrom = map.project(ITAIPU);
        const pTo   = map.project(ASWAN);

        kit.drawPulse(pFrom.x, pFrom.y, t, COLORS.gold, 1, 38);
        kit.drawArc(ITAIPU, ASWAN, arcP, { color: COLORS.gold, lift: 76, topSafeFrac: 0.18 });

        if (arcP > 0.88) {
          kit.drawTargetPing(pTo.x, pTo.y, t, 1, 56);
          const cardA = clamp((t - 2.9) / 0.7, 0, 1);
          drawEnclosedCard(ctx, 230, 86, 620, "NEXT DOSSIER // SEASON 02 · EP.09", [
            { text: "埃及阿斯旺高坝 · 尼罗河", color: COLORS.gold, size: 30 },
            { text: "终结五千年泛滥，却也拿走了滋养三角洲的泥沙", color: COLORS.cyan, size: 20 },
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
          ctx.font = `700 22px ${MONO}`; ctx.fillStyle = COLORS.gold;
          ctx.fillText("SEASON 02 // EP.09", W * 0.5, 260);
          ctx.font = `700 40px ${SANS}`; ctx.fillStyle = COLORS.ink;
          ctx.fillText("阿斯旺高坝 · 尼罗河泥沙之谜", W * 0.5, 326);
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
