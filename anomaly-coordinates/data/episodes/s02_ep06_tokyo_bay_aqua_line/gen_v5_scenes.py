#!/usr/bin/env python3
"""
Generate 22 upgraded V5 tactical map & bridge-tunnel cutaway scenes for s02_ep06_tokyo_bay_aqua_line
strictly matching shared/map_v5_kit.js (1080x608 16:9 tactical stage inside 1080x1920 vertical frame).
"""
from pathlib import Path

EP_DIR = Path(__file__).resolve().parent
CHAPTERS_JS = '["01 桥隧奇观", "02 航道与结构", "03 天价过路费", "04 海萤接缝", "05 三难平衡"]'

SHARED_HELPERS = r"""
      const { COLORS, EASE, clamp, lerp } = window.MAP_V5;
      const W = 1080, H = 608;
      const SANS = "'Microsoft YaHei', sans-serif";
      const MONO = "'Consolas', monospace";

      const KAWASAKI  = [139.775, 35.518]; // West end (Kanagawa)
      const KAZE_TOW  = [139.825, 35.490]; // Kaze no To ventilation tower
      const UMIHOTARU = [139.874, 35.464]; // Umihotaru artificial island
      const KISARAZU  = [139.928, 35.422]; // East end (Chiba)
      const TOKYO_CTR = [139.767, 35.681]; // Central Tokyo
      const THREE_G   = [111.003, 30.823]; // Three Gorges Dam (EP.07)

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
        epTag: "经纬卷宗 · 第二季 第 06 期",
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
    # S01: Opening Hook — Bridge diving into sea at Umihotaru artificial island
    {
        "file": "map_v5_s01.html",
        "title": "S02 EP.06 S01 — 跨海大桥突然扎进海底",
        "active_ch": 0,
        "ep_sub": "东京湾跨海公路 · 35.5°N 139.9°E",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [139.85, 35.47], zoom: 10.6, pitch: 28, bearing: -12 }]",
        "body": r"""
        const pK = map.project(KAWASAKI);
        const pU = map.project(UMIHOTARU);
        const pE = map.project(KISARAZU);
        const u = EASE.power2Out(clamp(t / 2.6, 0, 1));

        ctx.save();
        // West undersea tunnel (Cyan dashed)
        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 6;
        ctx.setLineDash([12, 6]);
        ctx.beginPath(); ctx.moveTo(pK.x, pK.y); ctx.lineTo(lerp(pK.x, pU.x, u), lerp(pK.y, pU.y, u)); ctx.stroke();
        ctx.setLineDash([]);
        // East bridge (Gold solid)
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(pE.x, pE.y); ctx.lineTo(lerp(pE.x, pU.x, u), lerp(pE.y, pU.y, u)); ctx.stroke();
        ctx.restore();

        kit.drawTargetPing(pU.x, pU.y, t, 1, 52);
        kit.drawPill(pU.x, pU.y - 34, "海萤人工岛 · 桥隧转换点", COLORS.gold, 1);
        kit.drawPill(pK.x - 20, pK.y - 26, "川崎 (海底隧道 9.6km)", COLORS.cyan, 1);
        kit.drawPill(pE.x + 15, pE.y + 28, "木更津 (跨海大桥 4.4km)", COLORS.gold, 1);

        drawEnclosedCard(ctx, 646, 26, 396, "桥隧组合 // AQUA-LINE", [
          { text: "全长：23.7 公里 (国道 409 号)", color: COLORS.ink, size: 19 },
          { text: "西段：9.6 km 海底盾构隧道", color: COLORS.cyan, size: 19 },
          { text: "东段：4.4 km 跨海大桥", color: COLORS.gold, size: 19 },
        ], COLORS.gold, clamp((t - 0.6) / 0.7, 0, 1));
""",
    },

    # S02: Tokyo Bay 100km Detour through Central Tokyo
    {
        "file": "map_v5_s02.html",
        "title": "S02 EP.06 S02 — 原需绕行东京湾100公里",
        "active_ch": 0,
        "ep_sub": "川崎 ↔ 木更津 · 过去绕行东京湾100公里",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [139.88, 35.56], zoom: 9.4, pitch: 20, bearing: 0 }]",
        "body": r"""
        const detour = [KAWASAKI, TOKYO_CTR, [140.02, 35.66], [140.08, 35.56], KISARAZU].map(c => map.project(c));
        const p = EASE.power2Out(clamp(t / 3.0, 0, 1));

        ctx.save();
        ctx.strokeStyle = COLORS.red;
        ctx.lineWidth = 4.5;
        ctx.setLineDash([10, 6]);
        ctx.beginPath();
        ctx.moveTo(detour[0].x, detour[0].y);
        for (let i = 1; i < detour.length; i++) {
          const sp = clamp(p * (detour.length - 1) - (i - 1), 0, 1);
          if (sp <= 0) break;
          ctx.lineTo(lerp(detour[i - 1].x, detour[i].x, sp), lerp(detour[i - 1].y, detour[i].y, sp));
        }
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.restore();

        const pTok = map.project(TOKYO_CTR);
        kit.drawTargetPing(pTok.x, pTok.y, t, 1, 44);
        kit.drawPill(pTok.x, pTok.y - 28, "东京市中心 · 常态拥堵", COLORS.red, 1);

        drawEnclosedCard(ctx, 36, 26, 390, "绕行痛点 // 100 KM DETOUR", [
          { text: "绕行距离：约 100 公里", color: COLORS.red, size: 22 },
          { text: "耗时：约 90 分钟 (常态堵车)", color: COLORS.gold, size: 19 },
        ], COLORS.red, 1);
""",
    },

    # S03: Efficiency Cliff — 90 min -> 15 min
    {
        "file": "map_v5_s03.html",
        "title": "S02 EP.06 S03 — 90分钟骤降至15分钟",
        "active_ch": 0,
        "ep_sub": "效率断崖 · 车程从90分钟压缩至15分钟",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [139.85, 35.47], zoom: 9.8, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const baseY = 468;
        const p1 = EASE.power2Out(clamp(t / 1.4, 0, 1));
        const p2 = EASE.power2Out(clamp((t - 0.8) / 1.4, 0, 1));
        const h1 = 320 * p1, h2 = 55 * p2;

        ctx.save();
        ctx.strokeStyle = "rgba(148, 163, 184, 0.5)";
        ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(160, baseY); ctx.lineTo(920, baseY); ctx.stroke();

        ctx.fillStyle = "rgba(255, 59, 48, 0.44)"; ctx.strokeStyle = COLORS.red; ctx.lineWidth = 3;
        ctx.fillRect(280, baseY - h1, 170, h1); ctx.strokeRect(280, baseY - h1, 170, h1);
        ctx.font = `700 28px ${MONO}`; ctx.fillStyle = COLORS.red; ctx.textAlign = "center";
        ctx.fillText(`${Math.round(90 * p1)} min`, 365, baseY - h1 - 14);
        ctx.font = `700 19px ${SANS}`; ctx.fillStyle = COLORS.ink;
        ctx.fillText("过去绕行东京湾 (100km)", 365, baseY + 28);

        ctx.fillStyle = "rgba(0, 229, 168, 0.48)"; ctx.strokeStyle = COLORS.cyan;
        ctx.fillRect(610, baseY - h2, 170, h2); ctx.strokeRect(610, baseY - h2, 170, h2);
        ctx.font = `700 28px ${MONO}`; ctx.fillStyle = COLORS.cyan;
        ctx.fillText(`${Math.round(15 * p2)} min`, 695, baseY - h2 - 14);
        ctx.font = `700 19px ${SANS}`; ctx.fillStyle = COLORS.ink;
        ctx.fillText("跨海公路直达 (23.7km)", 695, baseY + 28);
        ctx.restore();

        drawEnclosedCard(ctx, 36, 22, 396, "时间断崖 // -83% TIME", [
          { text: "90 分钟 → 15 分钟 (立省 75 分钟)", color: COLORS.cyan, size: 20 },
          { text: "绕湾一整圈拉成一条直线", color: COLORS.gold, size: 18 },
        ], COLORS.cyan, 1);
""",
    },

    # S04: 23.7km Segment Breakdown (9.6km Tunnel + 4.4km Bridge + Approaches)
    {
        "file": "map_v5_s04.html",
        "title": "S02 EP.06 S04 — 23.7公里桥隧分段构成",
        "active_ch": 0,
        "ep_sub": "全长23.7公里 · 9.6km盾构隧道 + 4.4km跨海桥",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [139.85, 35.47], zoom: 10.2, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const bx = 90, by = 260, bw = 900, bh = 86;
        const p = EASE.power2Out(clamp(t / 2.2, 0, 1));
        const wTun = bw * (9.6 / 23.7) * p;
        const wBrg = bw * (4.4 / 23.7) * p;
        const wApp = bw * (9.7 / 23.7) * p;

        ctx.save();
        ctx.fillStyle = "rgba(0, 229, 168, 0.42)"; ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 2.5;
        ctx.fillRect(bx, by, wTun, bh); ctx.strokeRect(bx, by, wTun, bh);

        ctx.fillStyle = "rgba(255, 184, 0, 0.42)"; ctx.strokeStyle = COLORS.gold;
        ctx.fillRect(bx + wTun, by, wBrg, bh); ctx.strokeRect(bx + wTun, by, wBrg, bh);

        ctx.fillStyle = "rgba(148, 163, 184, 0.30)"; ctx.strokeStyle = "#94A3B8";
        ctx.fillRect(bx + wTun + wBrg, by, wApp, bh); ctx.strokeRect(bx + wTun + wBrg, by, wApp, bh);

        if (p > 0.7) {
          ctx.font = `700 20px ${SANS}`; ctx.fillStyle = COLORS.ink; ctx.textAlign = "center";
          ctx.fillText("海底盾构隧道 9.6 km", bx + wTun * 0.5, by + 50);
          ctx.fillText("跨海大桥 4.4 km", bx + wTun + wBrg * 0.5, by + 50);
          ctx.fillText("两岸引线 9.7 km", bx + wTun + wBrg + wApp * 0.5, by + 50);
        }
        ctx.restore();

        drawEnclosedCard(ctx, 36, 22, 410, "国道 409 号分段 // 23.7 KM", [
          { text: "9.6 km 盾构 + 4.4 km 跨海桥 + 引线", color: COLORS.gold, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S05: Umihotaru Artificial Island — Bridge Diving into Undersea Tunnel
    {
        "file": "map_v5_s05.html",
        "title": "S02 EP.06 S05 — 海萤人工岛桥隧转换剖面",
        "active_ch": 1,
        "ep_sub": "海萤人工岛 · 跨海大桥俯冲沉入海底",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [139.874, 35.464], zoom: 11.4, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.62);
        const seaY = 250, bedY = 395, tunY = 468;
        const p = EASE.power2Out(clamp(t / 2.8, 0, 1));

        ctx.save();
        // Sea water
        ctx.fillStyle = "rgba(14, 165, 233, 0.18)";
        ctx.fillRect(40, seaY, 1000, bedY - seaY);
        ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2.4;
        ctx.beginPath(); ctx.moveTo(40, seaY); ctx.lineTo(1040, seaY); ctx.stroke();

        // Seabed
        ctx.fillStyle = "#1E293B";
        ctx.fillRect(40, bedY, 1000, 175);

        // Umihotaru Artificial Island concrete caisson deck in center
        ctx.fillStyle = "#334155"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(430, seaY - 26); ctx.lineTo(650, seaY - 26);
        ctx.lineTo(680, bedY); ctx.lineTo(400, bedY);
        ctx.closePath(); ctx.fill(); ctx.stroke();

        // Bridge piers on right (east)
        [740, 840, 940].forEach(px => {
          ctx.strokeStyle = "#94A3B8"; ctx.lineWidth = 8;
          ctx.beginPath(); ctx.moveTo(px, seaY - 58); ctx.lineTo(px, bedY); ctx.stroke();
        });

        // Continuous glowing highway descending from East Bridge -> Umihotaru -> West Tunnel
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 7;
        ctx.beginPath();
        ctx.moveTo(1000, seaY - 62);
        ctx.lineTo(640, seaY - 24);
        ctx.stroke();

        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 7;
        ctx.beginPath();
        ctx.moveTo(640, seaY - 24);
        ctx.quadraticCurveTo(500, seaY + 40, 420, tunY);
        ctx.lineTo(lerp(420, 60, p), tunY);
        ctx.stroke();
        ctx.restore();

        drawLeaderCallout(ctx, 540, seaY - 26, 610, 115, "海萤人工岛 (Umihotaru) · 桥隧转换", COLORS.gold, "left", 1);
        drawLeaderCallout(ctx, 220, tunY, 140, 520, "平滑俯冲沉入海底隧道 (9.6 km)", COLORS.cyan, "left", 1);
        drawEnclosedCard(ctx, 36, 22, 376, "海上转换点 // UMIHOTARU", [
          { text: "东接跨海长桥 · 西连海底深隧", color: COLORS.gold, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S06: Kaze no To — Mid-Bay Ventilation Tower Airflow Cutaway
    {
        "file": "map_v5_s06.html",
        "title": "S02 EP.06 S06 — 风之塔海面呼吸口",
        "active_ch": 1,
        "ep_sub": "风之塔 (Kaze no Tō) · 海底隧道换气地标",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [139.825, 35.490], zoom: 11.4, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.62);
        const cx = 540, seaY = 275, bedY = 395, tunY = 465;

        ctx.save();
        ctx.fillStyle = "rgba(14, 165, 233, 0.16)";
        ctx.fillRect(40, seaY, 1000, bedY - seaY);
        ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2.4;
        ctx.beginPath(); ctx.moveTo(40, seaY); ctx.lineTo(1040, seaY); ctx.stroke();

        ctx.fillStyle = "#1E293B";
        ctx.fillRect(40, bedY, 1000, 175);

        // Twin sail-shaped Kaze no To ventilation towers
        ctx.fillStyle = "#334155"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2.8;
        ctx.beginPath(); ctx.moveTo(cx - 58, seaY); ctx.lineTo(cx - 46, 108); ctx.lineTo(cx - 10, 132); ctx.lineTo(cx - 10, seaY); ctx.closePath(); ctx.fill(); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(cx + 12, seaY); ctx.lineTo(cx + 12, 165); ctx.lineTo(cx + 50, 185); ctx.lineTo(cx + 58, seaY); ctx.closePath(); ctx.fill(); ctx.stroke();

        // Underground shaft connecting towers to tunnel
        ctx.fillStyle = "#0F172A"; ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 2.4;
        ctx.fillRect(cx - 42, seaY, 84, tunY - seaY); ctx.strokeRect(cx - 42, seaY, 84, tunY - seaY);

        // Tunnel horizontal tube
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 8;
        ctx.beginPath(); ctx.moveTo(60, tunY); ctx.lineTo(1020, tunY); ctx.stroke();

        // Animated airflow particles: Fresh air DOWN (cyan), Exhaust UP (red)
        for (let i = 0; i < 4; i++) {
          const fp = (t * 0.8 + i * 0.25) % 1;
          ctx.fillStyle = COLORS.cyan;
          ctx.beginPath(); ctx.arc(cx - 24, lerp(145, tunY, fp), 5, 0, Math.PI * 2); ctx.fill();
          ctx.fillStyle = COLORS.red;
          ctx.beginPath(); ctx.arc(cx + 24, lerp(tunY, 175, fp), 5, 0, Math.PI * 2); ctx.fill();
        }
        ctx.restore();

        drawLeaderCallout(ctx, cx - 28, 160, 260, 150, "高塔吸入海面新风 ▼", COLORS.cyan, "right", 1);
        drawLeaderCallout(ctx, cx + 32, 200, 680, 175, "低塔排出隧道废气 ▲", COLORS.red, "left", 1);
        drawEnclosedCard(ctx, 36, 22, 370, "海面呼吸口 // KAZE NO TO", [
          { text: "立于 9.6 km 隧道中段海面", color: COLORS.gold, size: 19 },
          { text: "双帆造型 · 成为东京湾地标", color: COLORS.cyan, size: 18 },
        ], COLORS.cyan, 1);
""",
    },

    # S07: Dual Constraints — Busy Mega-Ships Above, Cars Below
    {
        "file": "map_v5_s07.html",
        "title": "S02 EP.06 S07 — 上保通航下保结构双约束",
        "active_ch": 1,
        "ep_sub": "繁忙东京湾 · 保巨轮通航与保结构双约束",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [139.82, 35.49], zoom: 10.8, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.62);
        const u = clamp(t / Math.max(PAGE_LEN, 1), 0, 1);
        const seaY = 205, bedY = 345, tunY = 458;

        ctx.save();
        ctx.fillStyle = "rgba(14, 165, 233, 0.18)";
        ctx.fillRect(40, seaY, 1000, bedY - seaY);
        ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2.5;
        ctx.beginPath(); ctx.moveTo(40, seaY); ctx.lineTo(1040, seaY); ctx.stroke();

        // Mega container ship gliding across Tokyo Bay shipping channel
        const sx = lerp(220, 820, u);
        ctx.fillStyle = "#334155"; ctx.strokeStyle = COLORS.ink; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(sx - 85, seaY); ctx.lineTo(sx + 85, seaY); ctx.lineTo(sx + 70, seaY + 18); ctx.lineTo(sx - 72, seaY + 18); ctx.closePath(); ctx.fill(); ctx.stroke();
        ctx.fillStyle = COLORS.red; ctx.fillRect(sx - 56, seaY - 22, 30, 22);
        ctx.fillStyle = COLORS.gold; ctx.fillRect(sx - 20, seaY - 28, 34, 28);
        ctx.fillStyle = COLORS.cyan; ctx.fillRect(sx + 18, seaY - 20, 32, 20);

        // Seabed & Tunnel with traffic lights below
        ctx.fillStyle = "#1E293B";
        ctx.fillRect(40, bedY, 1000, 200);
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(60, tunY); ctx.lineTo(1020, tunY); ctx.stroke();
        const cxCar = lerp(900, 160, u);
        ctx.fillStyle = COLORS.gold;
        ctx.fillRect(cxCar - 18, tunY - 8, 36, 16);
        ctx.restore();

        drawLeaderCallout(ctx, sx, seaY - 28, clamp(sx + 60, 260, 740), 115, "约束 1：万吨巨轮航道无限净空", COLORS.oceanBlue, "left", 1);
        drawLeaderCallout(ctx, cxCar, tunY, clamp(cxCar + 70, 260, 740), 395, "约束 2：海底双洞高速车流安全结构", COLORS.gold, "left", 1);

        drawEnclosedCard(ctx, 36, 22, 376, "双约束平衡 // CONSTRAINTS", [
          { text: "上面船要能过 · 下面车要能跑", color: COLORS.gold, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S08: Shield Tunneling Clarification — 9.6km Slurry Shield TBM (NOT immersed tube!)
    {
        "file": "map_v5_s08.html",
        "title": "S02 EP.06 S08 — 泥水盾构掘进9.6公里",
        "active_ch": 1,
        "ep_sub": "非全沉管 · 巨型泥水盾构掘进9.6公里",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [139.82, 35.49], zoom: 11.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const cy = 335;
        const p = EASE.power2Out(clamp(t / 3.0, 0, 1));
        const headX = lerp(340, 720, p);

        ctx.save();
        // Soft seabed mud strata
        ctx.fillStyle = "rgba(30, 41, 59, 0.85)";
        ctx.fillRect(60, 185, 960, 300);

        // Completed lined tunnel behind shield
        ctx.fillStyle = "#090E17"; ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 3;
        ctx.fillRect(60, cy - 64, headX - 60, 128); ctx.strokeRect(60, cy - 64, headX - 60, 128);
        // Segment ring joints
        for (let x = 100; x < headX - 20; x += 48) {
          ctx.strokeStyle = "rgba(0, 229, 168, 0.35)"; ctx.lineWidth = 1.6;
          ctx.beginPath(); ctx.moveTo(x, cy - 64); ctx.lineTo(x, cy + 64); ctx.stroke();
        }

        // Giant Slurry Shield TBM cutterhead
        ctx.fillStyle = COLORS.gold;
        ctx.fillRect(headX, cy - 68, 22, 136);
        for (let i = 0; i < 6; i++) {
          const ty = cy - 58 + ((i * 22 + t * 45) % 116);
          ctx.fillStyle = COLORS.red;
          ctx.fillRect(headX + 22, ty, 10, 10);
        }
        ctx.restore();

        drawLeaderCallout(ctx, headX + 12, cy - 68, clamp(headX + 40, 480, 740), 145, "巨型泥水盾构机 · 软泥海底逐米掘进", COLORS.gold, "left", 1);
        drawEnclosedCard(ctx, 36, 22, 410, "施工工艺校准 // SHIELD TBM", [
          { text: "主隧道为泥水盾构法 (非全沉管)", color: COLORS.gold, size: 19 },
          { text: "海底软泥中凿出 9.6 km 双洞隧道", color: COLORS.cyan, size: 18 },
        ], COLORS.cyan, 1);
""",
    },

    # S09: West Deep Channel (Tunnel) vs East Shallow Water (Bridge)
    {
        "file": "map_v5_s09.html",
        "title": "S02 EP.06 S09 — 西隧东桥空间分工",
        "active_ch": 1,
        "ep_sub": "西侧主航道沉入海底 · 东侧浅水区架长桥",
        "motion": "zoomOut",
        "no_wrap": "true",
        "stages": "[{ center: [139.85, 35.47], zoom: 10.4, pitch: 22, bearing: -6 }]",
        "body": r"""
        const pK = map.project(KAWASAKI);
        const pU = map.project(UMIHOTARU);
        const pE = map.project(KISARAZU);

        ctx.save();
        // West shipping lane highlight
        ctx.fillStyle = "rgba(56, 189, 248, 0.16)";
        ctx.fillRect(pK.x + 20, 80, (pU.x - pK.x) - 30, 460);
        // Tunnel (cyan) + Bridge (gold)
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 6; ctx.setLineDash([10, 5]);
        ctx.beginPath(); ctx.moveTo(pK.x, pK.y); ctx.lineTo(pU.x, pU.y); ctx.stroke();
        ctx.setLineDash([]);
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 6;
        ctx.beginPath(); ctx.moveTo(pU.x, pU.y); ctx.lineTo(pE.x, pE.y); ctx.stroke();
        ctx.restore();

        kit.drawPill((pK.x + pU.x) * 0.5, 160, "西侧深水主航道 → 隧道留净空", COLORS.cyan, 1);
        kit.drawPill((pU.x + pE.x) * 0.5 + 30, 420, "东侧浅水区 → 架桥降造价", COLORS.gold, 1);

        drawEnclosedCard(ctx, 36, 26, 396, "空间分工 // CHANNEL CLEARANCE", [
          { text: "西隧：保巨轮主航道畅通无阻", color: COLORS.cyan, size: 18 },
          { text: "东桥：浅水海域大幅压低成本", color: COLORS.gold, size: 18 },
        ], COLORS.gold, 1);
""",
    },

    # S10: 23 Years Planning + 9 Years Construction = 1.44 Trillion Yen
    {
        "file": "map_v5_s10.html",
        "title": "S02 EP.06 S10 — 规划23年施工9年耗资1.44万亿日元",
        "active_ch": 2,
        "ep_sub": "规划23年 · 施工9年 · 耗资约1.44万亿日元",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [139.85, 35.47], zoom: 10.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const yBar = 285, x0 = 110, totalW = 860;
        const p = EASE.power2Out(clamp(t / 2.6, 0, 1));
        const wPlan = totalW * (23 / 32) * p;
        const wBuild = totalW * (9 / 32) * p;

        ctx.save();
        ctx.fillStyle = "rgba(56, 189, 248, 0.35)"; ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2.5;
        ctx.fillRect(x0, yBar, wPlan, 72); ctx.strokeRect(x0, yBar, wPlan, 72);
        ctx.fillStyle = "rgba(255, 184, 0, 0.45)"; ctx.strokeStyle = COLORS.gold;
        ctx.fillRect(x0 + wPlan, yBar, wBuild, 72); ctx.strokeRect(x0 + wPlan, yBar, wBuild, 72);

        if (p > 0.65) {
          ctx.font = `700 22px ${SANS}`; ctx.fillStyle = COLORS.ink; ctx.textAlign = "center";
          ctx.fillText("漫长规划与论证：23 年", x0 + wPlan * 0.5, yBar + 44);
          ctx.fillText("施工：9 年", x0 + wPlan + wBuild * 0.5, yBar + 44);
        }
        ctx.restore();

        drawEnclosedCard(ctx, 250, 405, 580, "最终工程总造价 // TOTAL COST", [
          { text: "约 1.44 万亿日元 (折合约 112 亿美元)", color: COLORS.red, size: 24 },
        ], COLORS.red, clamp((t - 1.0) / 0.7, 0, 1));

        drawEnclosedCard(ctx, 36, 22, 376, "32 年跨海长跑 // TIMELINE", [
          { text: "规划 23 年 + 兴建 9 年", color: COLORS.gold, size: 20 },
        ], COLORS.gold, 1);
""",
    },

    # S11: Bubble Era Stamp — Last Mega-Infrastructure of 20th-Century Japan
    {
        "file": "map_v5_s11.html",
        "title": "S02 EP.06 S11 — 泡沫经济时代的超级基建印记",
        "active_ch": 2,
        "ep_sub": "泡沫经济印记 · 上世纪日本最后的超级基建",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [139.85, 35.47], zoom: 9.8, pitch: 26, bearing: 8 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.52);
        const pU = map.project(UMIHOTARU);
        kit.drawTargetPing(pU.x, pU.y, t, 1, 56);

        drawEnclosedCard(ctx, 180, 175, 720, "时代印记 // BUBBLE ERA MEGA-PROJECT", [
          { text: "酝酿并动工于日本泡沫经济最炽热的年代", color: COLORS.gold, size: 24 },
          { text: "1.44 万亿日元 · 上世纪末最后的超级基建之一", color: COLORS.cyan, size: 21 },
        ], COLORS.gold, clamp(t / 0.8, 0, 1));
""",
    },

    # S12: Toll Shock — 5,050 Yen One-Way (334 Yen/km)
    {
        "file": "map_v5_s12.html",
        "title": "S02 EP.06 S12 — 日本最贵过路费5,050日元",
        "active_ch": 2,
        "ep_sub": "开通时日本最贵过路费 · 单程5,050日元",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [139.85, 35.47], zoom: 10.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        const p = EASE.power2Out(clamp(t / 1.8, 0, 1));
        const curYen = Math.round(lerp(0, 5050, p));
        const curKm  = Math.round(lerp(0, 334, p));

        drawEnclosedCard(ctx, 180, 145, 720, "开通初期收费标准 // HIGHEST TOLL IN JAPAN", [
          { text: `小汽车单程通行费：¥ ${curYen.toLocaleString()} 日元`, color: COLORS.red, size: 32 },
          { text: `折合每公里收费：¥ ${curKm} 日元 / 公里`, color: COLORS.gold, size: 24 },
          { text: "创下当年全日本最高高速公路过路费纪录", color: COLORS.ink, size: 20 },
        ], COLORS.red, 1);
""",
    },

    # S13: Traffic Expectation Gap — Projected 25,000/day vs Far Lower Actual
    {
        "file": "map_v5_s13.html",
        "title": "S02 EP.06 S13 — 日均2.5万辆预期落空",
        "active_ch": 2,
        "ep_sub": "预期日均2.5万辆 · 高收费导致实际车流偏低",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [139.85, 35.47], zoom: 10.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const baseY = 468;
        const p1 = EASE.power2Out(clamp(t / 1.5, 0, 1));
        const p2 = EASE.power2Out(clamp((t - 0.8) / 1.5, 0, 1));
        const h1 = 310 * p1, h2 = 135 * p2;

        ctx.save();
        ctx.strokeStyle = "rgba(148, 163, 184, 0.5)"; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.moveTo(160, baseY); ctx.lineTo(920, baseY); ctx.stroke();

        ctx.fillStyle = "rgba(255, 184, 0, 0.35)"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.fillRect(280, baseY - h1, 180, h1); ctx.strokeRect(280, baseY - h1, 180, h1);
        ctx.font = `700 24px ${SANS}`; ctx.fillStyle = COLORS.gold; ctx.textAlign = "center";
        ctx.fillText("25,000 辆 / 日", 370, baseY - h1 - 14);
        ctx.font = `700 19px ${SANS}`; ctx.fillStyle = COLORS.ink;
        ctx.fillText("道路公团乐观预期", 370, baseY + 28);

        ctx.fillStyle = "rgba(255, 59, 48, 0.42)"; ctx.strokeStyle = COLORS.red;
        ctx.fillRect(600, baseY - h2, 180, h2); ctx.strokeRect(600, baseY - h2, 180, h2);
        ctx.font = `700 22px ${SANS}`; ctx.fillStyle = COLORS.red;
        ctx.fillText("实际车流远低于预期", 690, baseY - h2 - 14);
        ctx.font = `700 19px ${SANS}`; ctx.fillStyle = COLORS.ink;
        ctx.fillText("高收费劝退大量司机", 690, baseY + 28);
        ctx.restore();

        drawEnclosedCard(ctx, 36, 22, 396, "需求落差 // TRAFFIC GAP", [
          { text: "预期：2.5 万辆/日 vs 实际偏低", color: COLORS.red, size: 19 },
        ], COLORS.red, 1);
""",
    },

    # S14: Paradox — Saved 75 Minutes, Blocked by Toll Gate
    {
        "file": "map_v5_s14.html",
        "title": "S02 EP.06 S14 — 省下时间却被过路费挡回",
        "active_ch": 2,
        "ep_sub": "省下75分钟 · 天价过路费挡住普通司机",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [139.85, 35.47], zoom: 10.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        drawEnclosedCard(ctx, 80, 165, 420, "工程红利 // TIME SAVED", [
          { text: "单程立省 75 分钟", color: COLORS.cyan, size: 24 },
          { text: "90 分钟 → 15 分钟", color: COLORS.ink, size: 19 },
        ], COLORS.cyan, clamp(t / 0.8, 0, 1));

        drawEnclosedCard(ctx, 580, 165, 420, "收费壁垒 // TOLL BARRIER", [
          { text: "单程 5,050 日元高墙", color: COLORS.red, size: 24 },
          { text: "大批司机宁可继续绕行拥堵路", color: COLORS.gold, size: 18 },
        ], COLORS.red, clamp((t - 0.8) / 0.8, 0, 1));

        drawEnclosedCard(ctx, 210, 365, 660, "现实悖论", [
          { text: "路虽然修成了工程奇迹，经济账却迟迟算不平。", color: COLORS.gold, size: 21 },
        ], COLORS.gold, clamp((t - 1.5) / 0.7, 0, 1));
""",
    },

    # S15: 1997.12.18 Official Opening — Crown Prince Naruhito & Princess Masako
    {
        "file": "map_v5_s15.html",
        "title": "S02 EP.06 S15 — 1997.12.18正式开通",
        "active_ch": 3,
        "ep_sub": "1997年12月18日 · 东京湾跨海公路通车",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [139.85, 35.47], zoom: 10.6, pitch: 24, bearing: 6 }]",
        "body": r"""
        const pK = map.project(KAWASAKI);
        const pE = map.project(KISARAZU);
        const pU = map.project(UMIHOTARU);
        const u = (t * 0.35) % 1;

        ctx.save();
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(pK.x, pK.y); ctx.lineTo(pU.x, pU.y); ctx.stroke();
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(pU.x, pU.y); ctx.lineTo(pE.x, pE.y); ctx.stroke();

        const cx = lerp(pK.x, pE.x, u), cy = lerp(pK.y, pE.y, u);
        ctx.fillStyle = "#FFFFFF";
        ctx.shadowColor = COLORS.gold; ctx.shadowBlur = 12;
        ctx.beginPath(); ctx.arc(cx, cy, 6.5, 0, Math.PI * 2); ctx.fill();
        ctx.restore();

        kit.drawTargetPing(pU.x, pU.y, t, 1, 48);
        drawEnclosedCard(ctx, 36, 26, 420, "正式开通 // 1997.12.18", [
          { text: "通车日期：1997年12月18日", color: COLORS.gold, size: 21 },
          { text: "主持：当时皇太子德仁与雅子妃", color: COLORS.cyan, size: 19 },
          { text: "川崎 ↔ 木更津穿海银龙贯通", color: COLORS.ink, size: 18 },
        ], COLORS.gold, 1);
""",
    },

    # S16: Umihotaru Offshore Service Area Landmark
    {
        "file": "map_v5_s16.html",
        "title": "S02 EP.06 S16 — 海萤人工岛海上休息站",
        "active_ch": 3,
        "ep_sub": "海萤休息站 · 东京湾正中的海上观景地标",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [139.874, 35.464], zoom: 12.2, pitch: 30, bearing: -14 }]",
        "body": r"""
        const pU = map.project(UMIHOTARU);
        kit.drawTargetPing(pU.x, pU.y, t, 1, 60);
        drawLeaderCallout(ctx, pU.x, pU.y, pU.x + 80, pU.y - 75, "海萤 PA · 360° 俯瞰东京湾巨轮", COLORS.gold, "left", 1);

        drawEnclosedCard(ctx, 36, 26, 396, "海上地标 // UMIHOTARU PA", [
          { text: "角色：桥隧转换点 + 海上休息站", color: COLORS.gold, size: 19 },
          { text: "体验：开到海中央下车吹风看船", color: COLORS.cyan, size: 19 },
        ], COLORS.cyan, 1);
""",
    },

    # S17: Bridge & Tunnel Handshake in Mid-Bay
    {
        "file": "map_v5_s17.html",
        "title": "S02 EP.06 S17 — 高桥与深隧的海上握手",
        "active_ch": 3,
        "ep_sub": "非纯桥非纯隧 · 高空桥梁与海底盾构握手",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [139.85, 35.47], zoom: 10.6, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const cy = 310;
        const p = EASE.power2InOut(clamp(t / 2.6, 0, 1));
        ctx.save();
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 10;
        ctx.beginPath(); ctx.moveTo(110, cy + 50); ctx.lineTo(lerp(110, 525, p), lerp(cy + 50, cy, p)); ctx.stroke();
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 10;
        ctx.beginPath(); ctx.moveTo(970, cy - 50); ctx.lineTo(lerp(970, 555, p), lerp(cy - 50, cy, p)); ctx.stroke();
        if (p > 0.9) kit.drawTargetPing(540, cy, t, 1, 60);
        ctx.restore();

        kit.drawPill(240, cy + 95, "海底盾构隧道 (9.6 km)", COLORS.cyan, 1);
        kit.drawPill(840, cy - 95, "高空跨海大桥 (4.4 km)", COLORS.gold, 1);
        drawEnclosedCard(ctx, 36, 22, 410, "混合形态 // BRIDGE-TUNNEL", [
          { text: "桥梁与盾构在东京湾中央完成握手", color: COLORS.gold, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S18: Optimal Engineering Tradeoff — Speed vs Navigation
    {
        "file": "map_v5_s18.html",
        "title": "S02 EP.06 S18 — 两难约束下的最优折中解",
        "active_ch": 3,
        "ep_sub": "想快拉直 · 想通航压深 · 最优工程解",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [139.85, 35.47], zoom: 10.4, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        drawEnclosedCard(ctx, 80, 155, 420, "诉求 A // 极致提速", [
          { text: "把百公里绕湾路拉成直线", color: COLORS.gold, size: 21 },
          { text: "车程压缩至 15 分钟", color: COLORS.ink, size: 19 },
        ], COLORS.gold, clamp(t / 0.8, 0, 1));

        drawEnclosedCard(ctx, 580, 155, 420, "诉求 B // 巨轮通航", [
          { text: "主航道下路面压进海床深处", color: COLORS.cyan, size: 21 },
          { text: "绝不阻断东京湾航运命脉", color: COLORS.ink, size: 19 },
        ], COLORS.cyan, clamp((t - 0.8) / 0.8, 0, 1));

        drawEnclosedCard(ctx, 210, 355, 660, "工程折中解", [
          { text: "人工岛桥隧转换 = 速度与通航的帕累托最优解", color: COLORS.oceanBlue, size: 21 },
        ], COLORS.oceanBlue, clamp((t - 1.5) / 0.7, 0, 1));
""",
    },

    # S19: Hidden Waterproof Transition Seam Beneath Umihotaru
    {
        "file": "map_v5_s19.html",
        "title": "S02 EP.06 S19 — 藏在人工岛底下的关键接缝",
        "active_ch": 3,
        "ep_sub": "最关键的防水过渡接缝 · 藏于人工岛基座下",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [139.874, 35.464], zoom: 11.4, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const cx = 540, cy = 335;
        ctx.save();
        // Giant concrete caisson foundation cutaway
        ctx.fillStyle = "#1E293B"; ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
        ctx.fillRect(320, 175, 440, 290); ctx.strokeRect(320, 175, 440, 290);
        // Waterproof flexible transition joint glowing at center
        ctx.fillStyle = "rgba(0, 229, 168, 0.35)";
        ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 4;
        ctx.fillRect(cx - 24, 235, 48, 175); ctx.strokeRect(cx - 24, 235, 48, 175);
        // Bridge deck entering from right, Tunnel ring leaving to left
        ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 10;
        ctx.beginPath(); ctx.moveTo(960, 270); ctx.lineTo(cx + 24, 320); ctx.stroke();
        ctx.strokeStyle = COLORS.cyan;
        ctx.beginPath(); ctx.moveTo(cx - 24, 320); ctx.lineTo(120, 390); ctx.stroke();
        kit.drawTargetPing(cx, 320, t, 1, 52);
        ctx.restore();

        drawLeaderCallout(ctx, cx, 320, 680, 145, "沉箱基座下 · 桥隧防水过渡接缝", COLORS.cyan, "left", 1);
        drawEnclosedCard(ctx, 36, 22, 390, "隐形命门 // HIDDEN SEAM", [
          { text: "游客看不见，却将全线牢牢锁为一体", color: COLORS.gold, size: 18 },
        ], COLORS.cyan, 1);
""",
    },

    # S20: Economic Reality Question — Who Can Afford Those Minutes?
    {
        "file": "map_v5_s20.html",
        "title": "S02 EP.06 S20 — 多少人付得起那几分钟",
        "active_ch": 4,
        "ep_sub": "现实考题 · 不只看省几分钟，更看谁付得起",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [139.85, 35.47], zoom: 10.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.66);
        drawEnclosedCard(ctx, 110, 145, 860, "超级工程现实考题 // AFFORDABILITY", [
          { text: "衡量一条跨海通道的真实价值：", color: "#94A3B8", size: 22 },
          { text: "绝不只看它省下了多少分钟 (90 → 15 min)，", color: COLORS.cyan, size: 25 },
          { text: "更要看究竟有多少普通人真正付得起那几分钟。", color: COLORS.gold, size: 25 },
        ], COLORS.gold, clamp(t / 0.8, 0, 1));
""",
    },

    # S21: Triangle Balance — Speed × Navigation × Cost
    {
        "file": "map_v5_s21.html",
        "title": "S02 EP.06 S21 — 速度、通航与成本三角平衡",
        "active_ch": 4,
        "ep_sub": "速度 × 通航 × 成本 · 繁忙海湾修路答案",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [139.85, 35.47], zoom: 10.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const cx = 540, cy = 310, r = 165;
        const pts = [
          [cx, cy - r],
          [cx - r * 0.92, cy + r * 0.62],
          [cx + r * 0.92, cy + r * 0.62],
        ];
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

        kit.drawPill(pts[0][0], pts[0][1] - 26, "速度 · 15分钟直达", COLORS.gold, 1);
        kit.drawPill(pts[1][0] - 20, pts[1][1] + 28, "通航 · 保万吨巨轮", COLORS.cyan, 1);
        kit.drawPill(pts[2][0] + 20, pts[2][1] + 28, "成本 · 1.44万亿日元", COLORS.red, 1);

        drawEnclosedCard(ctx, 36, 22, 396, "经纬卷宗 · 结语", [
          { text: "三根紧绷钢索拧出跨海桥隧范本", color: COLORS.ink, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S22: Outro — Single non-wrapping ballistic arc west to Three Gorges Dam (S02 EP.07)
    {
        "file": "map_v5_s22.html",
        "title": "S02 EP.06 S22 — 下期预告长江三峡大坝",
        "active_ch": 4,
        "ep_sub": "下期预告 · 中国长江三峡大坝",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [126.0, 33.5], zoom: 3.4, pitch: 16, bearing: 0 }, { center: [111.00, 30.82], zoom: 6.2, pitch: 26, bearing: -4 }]",
        "body": r"""
        const arcP = EASE.power2Out(clamp(t / 3.2, 0, 1));
        const pFrom = map.project(UMIHOTARU);
        const pTo   = map.project(THREE_G);

        kit.drawPulse(pFrom.x, pFrom.y, t, COLORS.gold, 1, 40);
        kit.drawArc(UMIHOTARU, THREE_G, arcP, { color: COLORS.gold, lift: 72, topSafeFrac: 0.18 });

        if (arcP > 0.88) {
          kit.drawTargetPing(pTo.x, pTo.y, t, 1, 56);
          const cardA = clamp((t - 2.8) / 0.7, 0, 1);
          drawEnclosedCard(ctx, 230, 86, 620, "NEXT DOSSIER // SEASON 02 · EP.07", [
            { text: "中国长江三峡大坝", color: COLORS.gold, size: 30 },
            { text: "把天然洪峰改写成可精准调度的人造周期", color: COLORS.cyan, size: 20 },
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
          ctx.fillText("SEASON 02 // EP.07", W * 0.5, 260);
          ctx.font = `700 40px ${SANS}`;
          ctx.fillStyle = COLORS.ink;
          ctx.fillText("长江三峡大坝 · 改写江河洪峰", W * 0.5, 326);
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
