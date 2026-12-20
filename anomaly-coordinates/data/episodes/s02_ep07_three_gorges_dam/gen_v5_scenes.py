#!/usr/bin/env python3
"""
Generate 22 upgraded V5 tactical map & hydrological cutaway scenes for s02_ep07_three_gorges_dam
strictly matching shared/map_v5_kit.js (1080x608 16:9 tactical stage inside 1080x1920 vertical frame).
"""
from pathlib import Path

EP_DIR = Path(__file__).resolve().parent
CHAPTERS_JS = '["01 截流尺度", "02 洪峰调度", "03 汛期悖论", "04 泥沙与通航", "05 江河节拍"]'

SHARED_HELPERS = r"""
      const { COLORS, EASE, clamp, lerp } = window.MAP_V5;
      const W = 1080, H = 608;
      const SANS = "'Microsoft YaHei', sans-serif";
      const MONO = "'Consolas', monospace";

      const DAM_PT    = [111.003, 30.823]; // Sandouping, Yichang
      const CHONGQING = [106.551, 29.563]; // Upper reservoir tail
      const YICHANG   = [111.286, 30.692]; // Downstream Yichang
      const WUHAN     = [114.305, 30.593]; // Downstream plains
      const ITAIPU    = [-54.589, -25.408];// Itaipu Dam (EP.08)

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
        epTag: "经纬卷宗 · 第二季 第 07 期",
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
    # S01: Opening Hook — Flood peaks rewritten into controlled cycle
    {
        "file": "map_v5_s01.html",
        "title": "S02 EP.07 S01 — 把天然洪峰改写成可控人造周期",
        "active_ch": 0,
        "ep_sub": "长江三峡大坝 · 30.82°N 111.00°E",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [111.003, 30.823], zoom: 9.2, pitch: 28, bearing: -12 }]",
        "body": r"""
        const pD = map.project(DAM_PT);
        kit.drawTargetPing(pD.x, pD.y, t, 1, 58);
        kit.drawPill(pD.x, pD.y - 36, "三峡大坝 · 宜昌三斗坪", COLORS.gold, 1);

        drawEnclosedCard(ctx, 646, 26, 396, "水文重塑 // THREE GORGES", [
          { text: "坝高 185 米 · 顶长约 2.3 公里", color: COLORS.gold, size: 19 },
          { text: "装机 22.5 GW · 库容 393 亿 m³", color: COLORS.cyan, size: 19 },
          { text: "天然洪峰 → 可调度人造周期", color: COLORS.ink, size: 19 },
        ], COLORS.gold, clamp((t - 0.5) / 0.7, 0, 1));
""",
    },

    # S02: 1994.12.14 Sandouping Kickoff
    {
        "file": "map_v5_s02.html",
        "title": "S02 EP.07 S02 — 1994.12.14宜昌三斗坪开工",
        "active_ch": 0,
        "ep_sub": "1994年12月14日 · 湖北宜昌三斗坪开工",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [111.12, 30.76], zoom: 8.6, pitch: 24, bearing: 6 }]",
        "body": r"""
        const pD = map.project(DAM_PT);
        const pY = map.project(YICHANG);
        kit.drawTargetPing(pD.x, pD.y, t, 1, 52);
        kit.drawPulse(pY.x, pY.y, t, COLORS.cyan, 1, 34);
        kit.drawPill(pD.x - 45, pD.y - 30, "三斗坪坝址", COLORS.gold, 1);
        kit.drawPill(pY.x + 50, pY.y + 26, "宜昌市区", COLORS.cyan, 1);

        drawEnclosedCard(ctx, 36, 26, 400, "工程起点 // 1994.12.14", [
          { text: "坐标：湖北宜昌夷陵区三斗坪", color: COLORS.ink, size: 19 },
          { text: "开工：1994年12月14日", color: COLORS.gold, size: 21 },
          { text: "类型：混凝土重力坝", color: COLORS.cyan, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S03: Dam Scale Cutaway — 185m High, ~2.3km Long
    {
        "file": "map_v5_s03.html",
        "title": "S02 EP.07 S03 — 185米高2.3公里长混凝土重力坝",
        "active_ch": 0,
        "ep_sub": "坝高185米 · 顶长约2.3公里 · 2006坝体完工",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [111.003, 30.823], zoom: 10.2, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const baseY = 472, damH = 290, p = EASE.power2Out(clamp(t / 2.2, 0, 1));

        ctx.save();
        // Concrete gravity dam trapezoidal profile
        const curH = damH * p;
        ctx.fillStyle = "#334155"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(430, baseY); ctx.lineTo(460, baseY - curH);
        ctx.lineTo(525, baseY - curH); ctx.lineTo(665, baseY);
        ctx.closePath(); ctx.fill(); ctx.stroke();

        // Upstream water (left)
        ctx.fillStyle = "rgba(14, 165, 233, 0.28)";
        ctx.fillRect(60, baseY - curH * 0.92, 385, curH * 0.92);
        // Downstream water (right)
        ctx.fillStyle = "rgba(0, 229, 168, 0.22)";
        ctx.fillRect(640, baseY - 95, 380, 95);

        // 185m vertical height bar
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2.4;
        ctx.beginPath(); ctx.moveTo(395, baseY); ctx.lineTo(395, baseY - curH); ctx.stroke();
        ctx.restore();

        drawLeaderCallout(ctx, 395, baseY - curH * 0.5, 160, 285, `坝体高度：${Math.round(185 * p)} 米`, COLORS.gold, "left", 1);
        drawLeaderCallout(ctx, 560, baseY - curH * 0.5, 690, 240, "全长约 2.3 公里 (2006年完工)", COLORS.cyan, "left", 1);

        drawEnclosedCard(ctx, 36, 22, 396, "重力坝体 // GRAVITY DAM", [
          { text: "高度：185 m  ｜  长度：约 2.3 km", color: COLORS.gold, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S04: 175m Reservoir Water Level (+110m above downstream, 2010.10.26)
    {
        "file": "map_v5_s04.html",
        "title": "S02 EP.07 S04 — 正常蓄水位175米",
        "active_ch": 0,
        "ep_sub": "2010.10.26 首次蓄满175米 · 高出下游110米",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [111.003, 30.823], zoom: 9.8, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const baseY = 480;
        const p = EASE.power2Out(clamp(t / 2.6, 0, 1));
        const upH = lerp(110, 300, p);
        const dnH = 110;

        ctx.save();
        // Rising upstream water
        ctx.fillStyle = "rgba(56, 189, 248, 0.34)";
        ctx.fillRect(60, baseY - upH, 430, upH);
        ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 3;
        ctx.beginPath(); ctx.moveTo(60, baseY - upH); ctx.lineTo(490, baseY - upH); ctx.stroke();

        // Dam wall
        ctx.fillStyle = "#475569"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.fillRect(490, baseY - 320, 72, 320); ctx.strokeRect(490, baseY - 320, 72, 320);

        // Downstream water
        ctx.fillStyle = "rgba(0, 229, 168, 0.25)";
        ctx.fillRect(562, baseY - dnH, 458, dnH);
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 2.5;
        ctx.beginPath(); ctx.moveTo(562, baseY - dnH); ctx.lineTo(1020, baseY - dnH); ctx.stroke();

        // 110m head drop arrow
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2.6;
        ctx.beginPath(); ctx.moveTo(620, baseY - upH); ctx.lineTo(620, baseY - dnH); ctx.stroke();
        ctx.restore();

        const curLvl = Math.round(lerp(65, 175, p));
        drawLeaderCallout(ctx, 280, baseY - upH, 160, 145, `上游蓄水位：${curLvl} 米`, COLORS.oceanBlue, "left", 1);
        drawLeaderCallout(ctx, 620, baseY - (upH + dnH) * 0.5, 690, 275, `比下游高出 ${Math.round(110 * p)} 米`, COLORS.gold, "left", 1);

        drawEnclosedCard(ctx, 36, 22, 410, "蓄水纪录 // 2010.10.26", [
          { text: "历史上首次蓄满至 175 米设计水位", color: COLORS.gold, size: 19 },
        ], COLORS.oceanBlue, 1);
""",
    },

    # S05: 660km Narrow Reservoir from Yichang to Chongqing
    {
        "file": "map_v5_s05.html",
        "title": "S02 EP.07 S05 — 660公里狭长山间库区",
        "active_ch": 1,
        "ep_sub": "平均长660公里 · 水面面积1,045平方公里",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [108.8, 30.4], zoom: 6.4, pitch: 22, bearing: 0 }]",
        "body": r"""
        const riverPts = [DAM_PT, [110.2, 31.02], [109.5, 31.05], [108.4, 30.82], [107.6, 30.05], CHONGQING].map(c => map.project(c));
        const p = EASE.power2Out(clamp(t / 2.8, 0, 1));

        ctx.save();
        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 7;
        ctx.shadowColor = COLORS.cyan; ctx.shadowBlur = 12;
        ctx.beginPath();
        ctx.moveTo(riverPts[0].x, riverPts[0].y);
        for (let i = 1; i < riverPts.length; i++) {
          const sp = clamp(p * (riverPts.length - 1) - (i - 1), 0, 1);
          if (sp <= 0) break;
          ctx.lineTo(lerp(riverPts[i - 1].x, riverPts[i].x, sp), lerp(riverPts[i - 1].y, riverPts[i].y, sp));
        }
        ctx.stroke();
        ctx.restore();

        const pD = map.project(DAM_PT);
        const pC = map.project(CHONGQING);
        kit.drawTargetPing(pD.x, pD.y, t, 1, 44);
        kit.drawPill(pD.x + 40, pD.y + 28, "三峡大坝", COLORS.gold, 1);
        kit.drawPill(pC.x - 20, pC.y - 28, "重庆库尾", COLORS.cyan, 1);

        drawEnclosedCard(ctx, 36, 26, 400, "狭长库区 // 660 KM", [
          { text: "平均长度：660 公里 · 宽 1.12 公里", color: COLORS.cyan, size: 19 },
          { text: "水面面积：1,045 平方公里", color: COLORS.gold, size: 19 },
        ], COLORS.cyan, 1);
""",
    },

    # S06: 39.3 Billion m³ Total Reservoir Capacity
    {
        "file": "map_v5_s06.html",
        "title": "S02 EP.07 S06 — 393亿立方米总库容",
        "active_ch": 1,
        "ep_sub": "总库容约393亿立方米 · 巨型缓冲蓄水池",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [111.003, 30.823], zoom: 9.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const p = EASE.power2Out(clamp(t / 2.2, 0, 1));
        const curVol = (393 * p).toFixed(0);
        const fillH = 260 * p;

        ctx.save();
        ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 3;
        ctx.strokeRect(260, 175, 560, 280);
        ctx.fillStyle = "rgba(14, 165, 233, 0.36)";
        ctx.fillRect(262, 453 - fillH, 556, fillH);

        ctx.font = `700 44px ${MONO}`; ctx.fillStyle = COLORS.ink; ctx.textAlign = "center";
        ctx.fillText(`${curVol} 亿 m³`, 540, 325);
        ctx.font = `700 20px ${SANS}`; ctx.fillStyle = COLORS.gold;
        ctx.fillText("总库容 39.3 立方公里 · 拦蓄上游狂暴来水", 540, 370);
        ctx.restore();

        drawEnclosedCard(ctx, 36, 22, 396, "库容体量 // 39.3 KM³", [
          { text: "总库容：约 393 亿立方米", color: COLORS.oceanBlue, size: 21 },
        ], COLORS.oceanBlue, 1);
""",
    },

    # S07: Flood Peak Shaving Dual Curve (Inflow Spike vs Flattened Outflow)
    {
        "file": "map_v5_s07.html",
        "title": "S02 EP.07 S07 — 拦蓄削峰双曲线",
        "active_ch": 1,
        "ep_sub": "先拦再放 · 把陡涨陡落的洪峰抹成平缓坡",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [111.003, 30.823], zoom: 8.4, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        const x0 = 120, y0 = 468, cw = 840, ch = 290;
        const p = EASE.power2Out(clamp(t / 2.8, 0, 1));

        ctx.save();
        ctx.fillStyle = "rgba(8, 15, 28, 0.86)";
        ctx.strokeStyle = "rgba(56, 189, 248, 0.35)"; ctx.lineWidth = 1.8;
        ctx.beginPath(); ctx.roundRect(x0 - 30, y0 - ch - 24, cw + 60, ch + 74, 10); ctx.fill(); ctx.stroke();

        ctx.strokeStyle = COLORS.ink; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(x0, y0 - ch); ctx.lineTo(x0, y0); ctx.lineTo(x0 + cw, y0); ctx.stroke();

        const maxI = Math.floor(80 * p);
        // Red dashed: Natural sharp flood spike
        ctx.strokeStyle = COLORS.red; ctx.lineWidth = 3.2; ctx.setLineDash([8, 5]);
        ctx.beginPath();
        for (let i = 0; i <= maxI; i++) {
          const f = i / 80;
          const v = 0.18 + 0.78 * Math.exp(-Math.pow((f - 0.45) / 0.10, 2));
          const px = x0 + f * cw, py = y0 - v * ch;
          if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.stroke(); ctx.setLineDash([]);

        // Cyan solid: Regulated flattened outflow curve
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 4;
        ctx.beginPath();
        for (let i = 0; i <= maxI; i++) {
          const f = i / 80;
          const v = 0.18 + 0.36 * Math.exp(-Math.pow((f - 0.56) / 0.24, 2));
          const px = x0 + f * cw, py = y0 - v * ch;
          if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.stroke();
        ctx.restore();

        if (p > 0.55) {
          drawLeaderCallout(ctx, x0 + 0.45 * cw, y0 - 0.94 * ch, x0 + 0.54 * cw, y0 - 0.92 * ch, "天然入库尖锐洪峰", COLORS.red, "left", 1);
          drawLeaderCallout(ctx, x0 + 0.62 * cw, y0 - 0.52 * ch, x0 + 0.68 * cw, y0 - 0.62 * ch, "调蓄削峰后平稳下泄", COLORS.cyan, "left", 1);
        }
        drawEnclosedCard(ctx, 36, 22, 410, "防洪削峰 // PEAK SHAVING", [
          { text: "为下游平原数百万人提供防洪保护", color: COLORS.cyan, size: 19 },
        ], COLORS.cyan, 1);
""",
    },

    # S08: Capacity Step Ramp — 9.8GW (2006) -> 14.1GW (2007) -> 22.5GW (2012)
    {
        "file": "map_v5_s08.html",
        "title": "S02 EP.07 S08 — 装机台阶飙升至22.5GW",
        "active_ch": 1,
        "ep_sub": "32台700MW主机组 · 2012定格22.5GW世界第一",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [111.003, 30.823], zoom: 9.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const baseY = 468;
        const bars = [
          { x: 220, h: 138, val: "9.8 GW",  yr: "2006年", col: COLORS.oceanBlue, d: 0.0 },
          { x: 460, h: 205, val: "14.1 GW", yr: "2007年 (超越伊泰普)", col: COLORS.gold, d: 0.7 },
          { x: 700, h: 325, val: "22.5 GW", yr: "2012年 (世界第一)", col: COLORS.cyan, d: 1.4 },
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
            ctx.font = `700 17px ${SANS}`; ctx.fillStyle = COLORS.ink;
            ctx.fillText(b.yr, b.x + 75, baseY + 26);
          }
        });
        ctx.restore();

        drawEnclosedCard(ctx, 36, 22, 410, "装机爬坡 // 32 × 700 MW", [
          { text: "32台主机组 + 2台厂用 = 22.5 GW", color: COLORS.cyan, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S09: Annual Generation — Design 88.2 TWh vs 2012 Record 98.1 TWh
    {
        "file": "map_v5_s09.html",
        "title": "S02 EP.07 S09 — 2012年创981亿千瓦时纪录",
        "active_ch": 1,
        "ep_sub": "设计年发882亿度 · 2012实发981亿千瓦时",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [111.003, 30.823], zoom: 9.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const p = EASE.power2Out(clamp(t / 2.0, 0, 1));
        const curTwh = (981 * p).toFixed(0);

        drawEnclosedCard(ctx, 180, 145, 720, "年发电量纪录 // GENERATION", [
          { text: "设计年发电量：882 亿千瓦时 (88.2 TWh)", color: COLORS.oceanBlue, size: 22 },
          { text: `2012 全面投产实发：${curTwh} 亿千瓦时`, color: COLORS.gold, size: 30 },
          { text: "长期年均约 950 ± 200 亿千瓦时", color: COLORS.cyan, size: 20 },
        ], COLORS.gold, 1);
""",
    },

    # S10: Flood-Season Paradox — 2009.06.30 >24,000 m³/s Flow, Only 16,100 MW
    {
        "file": "map_v5_s10.html",
        "title": "S02 EP.07 S10 — 汛期水太多反而发不满电",
        "active_ch": 2,
        "ep_sub": "2009.06.30 流量超24,000m³/s · 仅发16,100MW",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [111.003, 30.823], zoom: 9.2, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        drawEnclosedCard(ctx, 80, 155, 420, "汛期海量来水 // INFLOW", [
          { text: "2009年6月30日实测", color: "#94A3B8", size: 18 },
          { text: "入库流量 > 24,000 m³/s", color: COLORS.oceanBlue, size: 24 },
          { text: "28 台巨型机组全开运转", color: COLORS.ink, size: 19 },
        ], COLORS.oceanBlue, clamp(t / 0.8, 0, 1));

        drawEnclosedCard(ctx, 580, 155, 420, "出力反而受限 // OUTPUT CAP", [
          { text: "实际输出被压在：", color: "#94A3B8", size: 18 },
          { text: "仅 16,100 MW", color: COLORS.red, size: 28 },
          { text: "远低于 28 台满额能力！", color: COLORS.gold, size: 19 },
        ], COLORS.red, clamp((t - 0.8) / 0.8, 0, 1));

        drawEnclosedCard(ctx, 210, 365, 660, "汛期水电悖论", [
          { text: "水多到溢出来，为什么反而发不出满额电力？", color: COLORS.gold, size: 22 },
        ], COLORS.gold, clamp((t - 1.5) / 0.7, 0, 1));
""",
    },

    # S11: Head vs Flow Physics Cutaway
    {
        "file": "map_v5_s11.html",
        "title": "S02 EP.07 S11 — 水力发电不仅靠水量更靠落差",
        "active_ch": 2,
        "ep_sub": "汛期腾库压低上游 · 下游抬升导致水头缩水",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [111.003, 30.823], zoom: 9.2, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const baseY = 475;
        const p = EASE.power2InOut(clamp(t / 2.4, 0, 1));
        // Flood season: upstream drops slightly for flood control, downstream rises sharply -> head shrinks!
        const upH = lerp(290, 215, p);
        const dnH = lerp(100, 155, p);

        ctx.save();
        ctx.fillStyle = "rgba(56, 189, 248, 0.34)";
        ctx.fillRect(80, baseY - upH, 400, upH);
        ctx.fillStyle = "#475569"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.fillRect(480, baseY - 310, 68, 310); ctx.strokeRect(480, baseY - 310, 68, 310);
        ctx.fillStyle = "rgba(255, 59, 48, 0.28)";
        ctx.fillRect(548, baseY - dnH, 452, dnH);

        // Shrinking Head Bracket
        ctx.strokeStyle = COLORS.red; ctx.lineWidth = 4;
        ctx.beginPath(); ctx.moveTo(615, baseY - upH); ctx.lineTo(615, baseY - dnH); ctx.stroke();
        ctx.restore();

        drawLeaderCallout(ctx, 615, baseY - (upH + dnH) * 0.5, 680, 260, "落差水头 (ΔH) 缩水 → 出力受限", COLORS.red, "left", 1);
        drawEnclosedCard(ctx, 36, 22, 420, "水电物理公式 // P = ηρgQH", [
          { text: "发电功率 = 流量 (Q) × 落差水头 (H)", color: COLORS.gold, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S12: Three Competing Goals Triangle — Flood Control, Power, Navigation
    {
        "file": "map_v5_s12.html",
        "title": "S02 EP.07 S12 — 防洪发电通航三目标拉扯",
        "active_ch": 2,
        "ep_sub": "防洪 × 发电 × 通航 · 三大目标互相让路",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [111.003, 30.823], zoom: 8.8, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const cx = 540, cy = 310, r = 165;
        const pts = [[cx, cy - r], [cx - r * 0.92, cy + r * 0.62], [cx + r * 0.92, cy + r * 0.62]];
        const p = EASE.power2Out(clamp(t / 2.0, 0, 1));
        ctx.save();
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3.5;
        ctx.beginPath();
        ctx.moveTo(pts[0][0], pts[0][1]);
        ctx.lineTo(lerp(pts[0][0], pts[1][0], p), lerp(pts[0][1], pts[1][1], p));
        ctx.lineTo(lerp(pts[1][0], pts[2][0], p), lerp(pts[1][1], pts[2][1], p));
        ctx.closePath();
        ctx.fillStyle = "rgba(255, 184, 0, 0.12)"; ctx.fill(); ctx.stroke();
        kit.drawTargetPing(cx, cy + 16, t, 1, 44);
        ctx.restore();

        kit.drawPill(pts[0][0], pts[0][1] - 26, "防洪 · 要求低水位腾库", COLORS.red, 1);
        kit.drawPill(pts[1][0] - 20, pts[1][1] + 28, "发电 · 偏爱高水头满发", COLORS.gold, 1);
        kit.drawPill(pts[2][0] + 20, pts[2][1] + 28, "通航 · 需要平稳水流", COLORS.cyan, 1);
""",
    },

    # S13: Navigation Improvement — Smooth Deep Channel
    {
        "file": "map_v5_s13.html",
        "title": "S02 EP.07 S13 — 川江险滩变身平稳深水航道",
        "active_ch": 3,
        "ep_sub": "淹没川江险滩 · 万吨级船队直抵西南",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [109.8, 30.9], zoom: 7.4, pitch: 24, bearing: -8 }]",
        "body": r"""
        const p1 = map.project(DAM_PT);
        const p2 = map.project([108.5, 30.85]);
        const u = (t * 0.35) % 1;
        ctx.save();
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(p1.x, p1.y); ctx.lineTo(p2.x, p2.y); ctx.stroke();
        ctx.fillStyle = "#FFFFFF";
        ctx.beginPath(); ctx.arc(lerp(p1.x, p2.x, u), lerp(p1.y, p2.y, u), 6.5, 0, Math.PI * 2); ctx.fill();
        ctx.restore();

        drawEnclosedCard(ctx, 36, 26, 400, "航运升级 // NAVIGATION", [
          { text: "昔日湍急险滩 → 平稳深水航道", color: COLORS.cyan, size: 19 },
          { text: "万吨级船队逆流直抵西南腹地", color: COLORS.gold, size: 19 },
        ], COLORS.cyan, 1);
""",
    },

    # S14: Sediment Flux — 40 Million Tons Deposited Yearly
    {
        "file": "map_v5_s14.html",
        "title": "S02 EP.07 S14 — 每年4,000万吨泥沙沉积库区",
        "active_ch": 3,
        "ep_sub": "泥沙通量骤降 · 每年约4,000万吨沉积库内",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [111.003, 30.823], zoom: 9.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const baseY = 475;
        const p = EASE.power2Out(clamp(t / 2.6, 0, 1));

        ctx.save();
        // Dam wall
        ctx.fillStyle = "#475569"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.fillRect(520, 195, 64, 280); ctx.strokeRect(520, 195, 64, 280);
        // Depositing sediment wedge upstream
        ctx.fillStyle = "rgba(217, 119, 6, 0.55)";
        ctx.beginPath();
        ctx.moveTo(80, baseY); ctx.lineTo(520, baseY);
        ctx.lineTo(520, baseY - 110 * p); ctx.lineTo(140, baseY - 25 * p);
        ctx.closePath(); ctx.fill();
        // Falling silt particles
        for (let i = 0; i < 16; i++) {
          const sx = 120 + (i * 25);
          const sy = 240 + ((t * 55 + i * 37) % 190);
          ctx.fillStyle = COLORS.gold;
          ctx.beginPath(); ctx.arc(sx, sy, 3, 0, Math.PI * 2); ctx.fill();
        }
        ctx.restore();

        drawLeaderCallout(ctx, 360, baseY - 60, 180, 210, "每年约 4,000 万吨泥沙沉积库区", COLORS.gold, "left", 1);
        drawLeaderCallout(ctx, 760, baseY - 30, 660, 320, "下游泥沙补给骤减 · 河道重塑", COLORS.cyan, "left", 1);
        drawEnclosedCard(ctx, 36, 22, 396, "泥沙代价 // 40M TONS/YR", [
          { text: "库区淤积与下游冲刷同步发生", color: COLORS.gold, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S15: Reservoir Side Effects — 632 km² Submerged, Landslides & Microseismicity
    {
        "file": "map_v5_s15.html",
        "title": "S02 EP.07 S15 — 淹没面积与地质副作用监测",
        "active_ch": 3,
        "ep_sub": "淹没约632平方公里 · 滑坡与微震持续监测",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [110.2, 30.9], zoom: 7.8, pitch: 20, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.62);
        drawEnclosedCard(ctx, 110, 140, 860, "工程副作用与监测记录 // GEOLOGICAL MONITORING", [
          { text: "• 水库淹没面积：约 632 平方公里（伴随大规模人口迁移）", color: COLORS.gold, size: 21 },
          { text: "• 库岸边坡：高水位周期变动诱发库岸滑坡监测", color: COLORS.red, size: 21 },
          { text: "• 水库微震：地震频率与水位相关性被持续记录与审慎评估", color: COLORS.cyan, size: 21 },
        ], COLORS.red, clamp(t / 0.8, 0, 1));
""",
    },

    # S16: 2012 Full Power Generation & 2015 Vertical Ship Lift
    {
        "file": "map_v5_s16.html",
        "title": "S02 EP.07 S16 — 2012全面投产与2015升船机",
        "active_ch": 3,
        "ep_sub": "2012全面运行 · 2015巨型垂直升船机完工",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [111.003, 30.823], zoom: 10.6, pitch: 28, bearing: 8 }]",
        "body": r"""
        const pD = map.project(DAM_PT);
        kit.drawTargetPing(pD.x, pD.y, t, 1, 56);
        drawEnclosedCard(ctx, 36, 26, 416, "收官节点 // 2012–2015", [
          { text: "2012年：最后一台机组投产全面运行", color: COLORS.gold, size: 19 },
          { text: "2015年：巨型垂直升船机正式完工", color: COLORS.cyan, size: 19 },
        ], COLORS.cyan, 1);
""",
    },

    # S17: System Reordering — Water, Sediment, Ships
    {
        "file": "map_v5_s17.html",
        "title": "S02 EP.07 S17 — 水、沙、船整体重新编排",
        "active_ch": 4,
        "ep_sub": "不止是筑墙挡水 · 水沙船全系统重新编排",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [111.003, 30.823], zoom: 8.6, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        drawEnclosedCard(ctx, 130, 155, 820, "系统视角 // SYSTEM REORDERING", [
          { text: "上游奔涌的江水 → 按防洪与发电曲线精准调蓄", color: COLORS.oceanBlue, size: 22 },
          { text: "挟带的泥沙通量 → 拦截沉积与下游河床重塑", color: COLORS.gold, size: 22 },
          { text: "往来的万吨船队 → 深水航道 + 船闸与升船机过坝", color: COLORS.cyan, size: 22 },
        ], COLORS.gold, clamp(t / 0.8, 0, 1));
""",
    },

    # S18: Dispatch Matrix — Solving Conflicting Curves
    {
        "file": "map_v5_s18.html",
        "title": "S02 EP.07 S18 — 闸门指令背后的冲突曲线求解",
        "active_ch": 4,
        "ep_sub": "何时蓄、何时放 · 多重冲突曲线反复求解",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [111.003, 30.823], zoom: 8.6, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const x0 = 120, y0 = 455, cw = 840, ch = 260;
        ctx.save();
        ctx.strokeStyle = COLORS.ink; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(x0, y0 - ch); ctx.lineTo(x0, y0); ctx.lineTo(x0 + cw, y0); ctx.stroke();
        // Two oscillating phase-shifted curves (Hydrology vs Grid Demand)
        [COLORS.oceanBlue, COLORS.gold].forEach((col, cIdx) => {
          ctx.strokeStyle = col; ctx.lineWidth = 3.2;
          ctx.beginPath();
          for (let i = 0; i <= 80; i++) {
            const f = i / 80;
            const v = 0.5 + 0.32 * Math.sin(f * Math.PI * 3 + t * 1.4 + cIdx * 1.8);
            const px = x0 + f * cw, py = y0 - v * ch;
            if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
          }
          ctx.stroke();
        });
        ctx.restore();

        drawEnclosedCard(ctx, 36, 22, 430, "调度方程 // DISPATCH SOLVER", [
          { text: "蓝线：水文来水曲线 / 金线：电网需求曲线", color: COLORS.gold, size: 18 },
        ], COLORS.cyan, 1);
""",
    },

    # S19: Dam Crest View — 175m Calm Lake Upstream vs Regulated Flow Downstream
    {
        "file": "map_v5_s19.html",
        "title": "S02 EP.07 S19 — 185米坝顶俯瞰上下游",
        "active_ch": 4,
        "ep_sub": "上游175米平静湖面 · 下游受控定拍江流",
        "motion": "zoomOut",
        "no_wrap": "true",
        "stages": "[{ center: [111.003, 30.823], zoom: 10.0, pitch: 26, bearing: -6 }]",
        "body": r"""
        const pD = map.project(DAM_PT);
        kit.drawTargetPing(pD.x, pD.y, t, 1, 50);
        kit.drawPill(pD.x - 160, pD.y - 25, "上游：175米辽阔平湖", COLORS.oceanBlue, 1);
        kit.drawPill(pD.x + 165, pD.y + 35, "下游：重新定拍的受控江流", COLORS.cyan, 1);
""",
    },

    # S20: Peak Sliced into Scheduled Batches
    {
        "file": "map_v5_s20.html",
        "title": "S02 EP.07 S20 — 洪峰未被消灭而是分批下泄",
        "active_ch": 4,
        "ep_sub": "天然洪峰拆成若干段 · 按时分批送往下游",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [111.003, 30.823], zoom: 8.6, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        drawEnclosedCard(ctx, 130, 175, 820, "防洪本质 // SCHEDULED RELEASE", [
          { text: "天然洪峰从来不会凭空消失，", color: "#94A3B8", size: 22 },
          { text: "巨坝只是把狂暴的瞬时来水拆成若干段，", color: COLORS.gold, size: 25 },
          { text: "按安全时间表分批送往下游平原。", color: COLORS.cyan, size: 25 },
        ], COLORS.gold, clamp(t / 0.8, 0, 1));
""",
    },

    # S21: River's Rhythm Written into an Executable Schedule
    {
        "file": "map_v5_s21.html",
        "title": "S02 EP.07 S21 — 大江律动写进水文时间表",
        "active_ch": 4,
        "ep_sub": "百万年大江律动 · 首次写进可执行时间表",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [111.003, 30.823], zoom: 8.2, pitch: 0, bearing: 0 }]",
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

        drawEnclosedCard(ctx, 170, 200, 740, "经纬卷宗 · 结语", [
          { text: "一条大江延续百万年的自然律动，", color: COLORS.gold, size: 24 },
          { text: "第一次被写进了一张可以精确执行的水文时间表。", color: COLORS.ink, size: 23 },
        ], COLORS.gold, clamp(t / 0.8, 0, 1));
""",
    },

    # S22: Outro — Single non-wrapping ballistic arc to Itaipu Dam (S02 EP.08)
    {
        "file": "map_v5_s22.html",
        "title": "S02 EP.07 S22 — 下期预告伊泰普水电站",
        "active_ch": 4,
        "ep_sub": "下期预告 · 南美巴拉那河伊泰普水电站",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [20.0, 5.0], zoom: 1.05, pitch: 12, bearing: 0 }, { center: [-54.59, -25.41], zoom: 4.2, pitch: 24, bearing: 4 }]",
        "body": r"""
        const arcP = EASE.power2Out(clamp(t / 3.4, 0, 1));
        const pFrom = map.project(DAM_PT);
        const pTo   = map.project(ITAIPU);

        kit.drawPulse(pFrom.x, pFrom.y, t, COLORS.gold, 1, 38);
        kit.drawArc(DAM_PT, ITAIPU, arcP, { color: COLORS.gold, lift: 76, topSafeFrac: 0.18 });

        if (arcP > 0.88) {
          kit.drawTargetPing(pTo.x, pTo.y, t, 1, 56);
          const cardA = clamp((t - 2.9) / 0.7, 0, 1);
          drawEnclosedCard(ctx, 230, 86, 620, "NEXT DOSSIER // SEASON 02 · EP.08", [
            { text: "伊泰普水电站 · 巴拉那河", color: COLORS.gold, size: 30 },
            { text: "巴西与巴拉圭共建 · 曾长期稳坐世界装机第一", color: COLORS.cyan, size: 20 },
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
          ctx.fillText("SEASON 02 // EP.08", W * 0.5, 260);
          ctx.font = `700 40px ${SANS}`; ctx.fillStyle = COLORS.ink;
          ctx.fillText("伊泰普水电站 · 双频共生巨坝", W * 0.5, 326);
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
