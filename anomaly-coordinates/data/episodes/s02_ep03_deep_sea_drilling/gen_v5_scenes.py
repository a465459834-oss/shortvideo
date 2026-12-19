#!/usr/bin/env python3
"""
Generate 22 upgraded V5 tactical map & subsea engineering cutaway scenes for s02_ep03_deep_sea_drilling
strictly matching shared/map_v5_kit.js (1080x608 16:9 tactical stage inside 1080x1920 vertical frame).
"""
from pathlib import Path

EP_DIR = Path(__file__).resolve().parent
CHAPTERS_JS = '["01 磁带谜题", "02 脊线实证", "03 岩芯铁证", "04 极地织网", "05 科学坐标"]'

SHARED_HELPERS = r"""
      const { COLORS, EASE, clamp, lerp } = window.MAP_V5;
      const W = 1080, H = 608;
      const SANS = "'Microsoft YaHei', sans-serif";
      const MONO = "'Consolas', monospace";

      const GOM     = [-95.0, 29.5];     // Gulf of Mexico (示意海域)
      const SCRIPPS = [-117.25, 32.87];  // Scripps Institution of Oceanography
      const TAMU    = [-96.34, 30.62];   // Texas A&M University
      const BREMEN  = [8.80, 53.08];     // Germany archive
      const KOCHI   = [133.53, 33.56];   // Japan archive
      const UK      = [-0.12, 51.51];
      const FRANCE  = [2.35, 48.86];
      const USSR    = [37.62, 55.75];
      const MAR_C   = [-14.0, -24.0];    // South Atlantic Mid-Atlantic Ridge
      const SITE270 = [178.5, -77.44];   // Antarctica Site 270 (77°26.45'S)
      const CHUNNEL = [1.50, 51.02];     // English Channel Tunnel (EP.04)

      const MAR_SITES = [
        [-28.5, -26.2], [-24.2, -25.6], [-20.5, -24.8], [-17.2, -24.2], [-14.6, -23.8],
        [-12.8, -23.6], [-10.2, -24.1], [-7.0,  -24.7], [-3.5,  -25.4], [0.8,   -26.0],
      ];

      const DSDP_DOTS = [
        [-95,29],[-90,25],[-84,23],[-76,28],[-68,32],[-60,38],[-50,44],[-40,52],[-32,45],[-28,36],
        [-35,28],[-45,22],[-52,14],[-42,6],[-34,-4],[-30,-14],[-26,-24],[-18,-25],[-14,-24],[-8,-25],
        [-2,-26],[-22,-34],[-12,-12],[-18,2],[-22,16],[-20,28],[-14,40],[-24,58],[-10,48],[-38,12],
        [-118,28],[-125,35],[-140,42],[-155,22],[-165,12],[-148,-8],[-132,-18],[-115,-12],[-102,8],[-95,14],
        [-138,16],[-160,34],[-175,-20],[170,-15],[158,10],[148,25],[142,35],[162,40],[175,45],[-168,50],
        [52,12],[62,18],[68,8],[58,-6],[72,-12],[82,-18],[92,-8],[86,4],[76,-28],[60,-32],
        [46,-22],[98,-24],[145,-56],[165,-64],[175,-72],[178,-77]
      ];

      function drawDarkOceanBackdrop(ctx, alpha = 0.56) {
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

      function drawShipIcon(ctx, x, y, scale = 1, angle = 0) {
        ctx.save();
        ctx.translate(x, y);
        ctx.rotate(angle);
        ctx.scale(scale, scale);
        ctx.fillStyle = "#1E293B";
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(-54, 0); ctx.lineTo(44, 0); ctx.lineTo(60, -11); ctx.lineTo(40, 13); ctx.lineTo(-46, 13);
        ctx.closePath(); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#334155";
        ctx.fillRect(-40, -18, 28, 18);
        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.moveTo(-10, 0); ctx.lineTo(0, -52); ctx.lineTo(10, 0);
        ctx.moveTo(-7, -18); ctx.lineTo(7, -18);
        ctx.moveTo(-4, -34); ctx.lineTo(4, -34);
        ctx.stroke();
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
        epTag: "经纬卷宗 · 第二季 第 03 期",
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
    # S01: Opening hook — Magnetic zebra stripes + core age alignment
    {
        "file": "map_v5_s01.html",
        "title": "S02 EP.03 S01 — 磁条带与岩芯测龄对位",
        "active_ch": 0,
        "ep_sub": "1968 深海钻探计划 · 磁条带与岩芯对位",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [-16.0, -24.0], zoom: 3.1, pitch: 26, bearing: -10 }]",
        "body": r"""
        const pMid = map.project(MAR_C);
        ctx.save();
        ctx.translate(pMid.x, pMid.y);
        ctx.rotate(-0.14);
        const stripeReveal = EASE.power2Out(clamp(t / 2.2, 0, 1));
        for (let k = -7; k <= 7; k++) {
          const dist = Math.abs(k);
          const a = clamp((stripeReveal * 8 - dist) * 0.38, 0, 0.72);
          if (a <= 0.01) continue;
          const isPos = dist % 2 === 0;
          ctx.fillStyle = isPos ? `rgba(255, 184, 0, ${a * 0.44})` : `rgba(56, 189, 248, ${a * 0.36})`;
          ctx.fillRect(k * 28 - 11, -300, 22, 600);
        }
        ctx.strokeStyle = COLORS.red;
        ctx.lineWidth = 3.5;
        ctx.beginPath(); ctx.moveTo(0, -300); ctx.lineTo(0, 300); ctx.stroke();
        ctx.restore();

        kit.drawTargetPing(pMid.x, pMid.y, t, 1, 56);
        drawLeaderCallout(ctx, pMid.x, pMid.y, pMid.x - 90, pMid.y - 95, "大西洋中脊 · 磁条带对称轴", COLORS.red, "right", clamp(t / 0.8, 0, 1));

        drawEnclosedCard(ctx, 646, 36, 396, "实证对位 // AGE MATCH", [
          { text: "磁条带正负交替：黑白花纹", color: COLORS.oceanBlue, size: 19 },
          { text: "深海岩芯实测：年龄逐格吻合", color: COLORS.gold, size: 19 },
          { text: "大陆漂移 → 可验证坐标", color: COLORS.cyan, size: 20 },
        ], COLORS.gold, clamp((t - 0.9) / 0.7, 0, 1));
""",
    },

    # S02: 1968 Glomar Challenger leaves Gulf of Mexico (示意海域)
    {
        "file": "map_v5_s02.html",
        "title": "S02 EP.03 S02 — 格洛玛挑战者号起航",
        "active_ch": 0,
        "ep_sub": "1968.08 格洛玛挑战者号 · 墨西哥湾示意海域",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [-88.0, 27.0], zoom: 4.3, pitch: 24, bearing: 4 }]",
        "body": r"""
        const pStart = map.project(GOM);
        const pMid1  = map.project([-84.0, 24.5]);
        const pEnd   = map.project([-72.0, 25.5]);

        const prog = EASE.power2Out(clamp(t / 4.2, 0, 1));
        ctx.save();
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 3;
        ctx.setLineDash([9, 6]);
        ctx.beginPath();
        ctx.moveTo(pStart.x, pStart.y);
        const cx = lerp(pStart.x, pMid1.x, clamp(prog * 1.5, 0, 1));
        const cy = lerp(pStart.y, pMid1.y, clamp(prog * 1.5, 0, 1));
        ctx.lineTo(cx, cy);
        if (prog > 0.66) {
          const p2 = (prog - 0.66) / 0.34;
          ctx.lineTo(lerp(pMid1.x, pEnd.x, p2), lerp(pMid1.y, pEnd.y, p2));
        }
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.restore();

        kit.drawTargetPing(pStart.x, pStart.y, t, 1, 48);
        drawLeaderCallout(ctx, pStart.x, pStart.y, pStart.x + 60, pStart.y - 80, "墨西哥湾 · 示意海域 (29.5°N, 95.0°W)", COLORS.cyan, "left", 1);

        const sx = prog <= 0.66 ? cx : lerp(pMid1.x, pEnd.x, (prog - 0.66) / 0.34);
        const sy = prog <= 0.66 ? cy : lerp(pMid1.y, pEnd.y, (prog - 0.66) / 0.34);
        drawShipIcon(ctx, sx, sy - 8, 0.85, 0.04);

        drawEnclosedCard(ctx, 36, 36, 386, "DSDP 首航档案 // 1968–1983", [
          { text: "钻探船：格洛玛挑战者号", color: COLORS.gold, size: 20 },
          { text: "起航：1968年8月11日", color: COLORS.ink, size: 19 },
          { text: "服役：15年无锚深海取芯", color: COLORS.cyan, size: 19 },
        ], COLORS.gold, clamp(t / 0.7, 0, 1));
""",
    },

    # S03: Anchorless Dynamic Positioning + 6,000m vertical drill string
    {
        "file": "map_v5_s03.html",
        "title": "S02 EP.03 S03 — 无锚动力定位与6,000米悬钻",
        "active_ch": 0,
        "ep_sub": "声呐动力定位 · 6,000米垂直悬钻",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [-45.0, 24.0], zoom: 4.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.58);
        const seaY = 128, bedY = 516;
        const cx = 540 + Math.sin(t * 2.4) * 4;

        ctx.save();
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 2.6;
        ctx.beginPath();
        for (let x = 40; x <= 1040; x += 20) {
          const wy = seaY + Math.sin(x * 0.025 + t * 3.2) * 4;
          if (x === 40) ctx.moveTo(x, wy); else ctx.lineTo(x, wy);
        }
        ctx.stroke();

        const grad = ctx.createLinearGradient(0, seaY, 0, bedY);
        grad.addColorStop(0, "rgba(14, 165, 233, 0.14)");
        grad.addColorStop(1, "rgba(2, 6, 23, 0.72)");
        ctx.fillStyle = grad;
        ctx.fillRect(40, seaY, 1000, bedY - seaY);

        ctx.fillStyle = "#1E293B";
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.moveTo(40, bedY); ctx.lineTo(360, bedY - 8); ctx.lineTo(540, bedY + 3);
        ctx.lineTo(740, bedY - 8); ctx.lineTo(1040, bedY);
        ctx.lineTo(1040, H); ctx.lineTo(40, H); ctx.closePath();
        ctx.fill(); ctx.stroke();

        // Acoustic beacon sonar rings
        for (let i = 0; i < 4; i++) {
          const rp = ((t * 0.7 + i * 0.25) % 1);
          ctx.strokeStyle = `rgba(56, 189, 248, ${(1 - rp) * 0.65})`;
          ctx.lineWidth = 1.8;
          ctx.beginPath();
          ctx.arc(540, bedY + 2, 16 + rp * 330, -Math.PI * 0.82, -Math.PI * 0.18);
          ctx.stroke();
        }
        ctx.fillStyle = COLORS.gold;
        ctx.beginPath(); ctx.arc(540, bedY + 2, 6, 0, Math.PI * 2); ctx.fill();

        const drillProg = EASE.power2Out(clamp(t / 3.2, 0, 1));
        const tipY = lerp(seaY + 24, bedY + 28, drillProg);
        ctx.strokeStyle = "#F8FAFC";
        ctx.lineWidth = 4.5;
        ctx.beginPath(); ctx.moveTo(cx, seaY + 10); ctx.lineTo(cx, tipY); ctx.stroke();

        const thrust = 14 + Math.sin(t * 14) * 5;
        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 2.5;
        ctx.beginPath();
        ctx.moveTo(cx - 46, seaY + 10); ctx.lineTo(cx - 46 - thrust, seaY + 22);
        ctx.moveTo(cx + 46, seaY + 10); ctx.lineTo(cx + 46 + thrust, seaY + 22);
        ctx.stroke();

        drawShipIcon(ctx, cx, seaY - 4, 1.1, Math.sin(t * 1.8) * 0.02);

        // Depth scale on left
        ctx.strokeStyle = "rgba(148, 163, 184, 0.55)";
        ctx.lineWidth = 1.8;
        ctx.beginPath(); ctx.moveTo(116, seaY); ctx.lineTo(116, bedY); ctx.stroke();
        [0, 2000, 4000, 6000].forEach((d, idx) => {
          const dy = lerp(seaY, bedY, idx / 3);
          ctx.beginPath(); ctx.moveTo(108, dy); ctx.lineTo(124, dy); ctx.stroke();
          ctx.font = `700 15px ${MONO}`;
          ctx.fillStyle = COLORS.oceanBlue;
          ctx.fillText(`-${d}m`, 132, dy + 5);
        });
        ctx.restore();

        const curDepth = Math.round(lerp(0, 6000, drillProg));
        drawLeaderCallout(ctx, cx + 52, seaY + 12, 680, seaY - 36, "侧向推进器 · 无锚悬停", COLORS.cyan, "left", 1);
        drawLeaderCallout(ctx, 540, bedY + 2, 670, bedY - 48, "海底声呐信标 · 实时纠偏", COLORS.gold, "left", clamp((t - 0.7) / 0.7, 0, 1));
        drawEnclosedCard(ctx, 36, 26, 340, "实时下钻深度 // TELEMETRY", [
          { text: `悬垂钻杆：-${curDepth.toLocaleString()} m`, color: COLORS.gold, size: 22 },
          { text: "声呐动力定位系统 (DP)", color: COLORS.cyan, size: 18 },
        ], COLORS.cyan, 1);
""",
    },

    # S04: Mid-Atlantic Ridge (South America <-> Africa) 10 sites / 17 holes
    {
        "file": "map_v5_s04.html",
        "title": "S02 EP.03 S04 — 南大西洋中脊10站位17孔",
        "active_ch": 1,
        "ep_sub": "南美至非洲洋中脊 · 10站位17孔布阵",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [-14.0, -24.0], zoom: 2.3, pitch: 20, bearing: 0 }]",
        "body": r"""
        const ridgePts = [[-14.5,-5],[-13.2,-12],[-14.0,-18],[-13.6,-24],[-13.0,-31],[-15.2,-38]].map(c => map.project(c));
        ctx.save();
        ctx.strokeStyle = COLORS.red;
        ctx.lineWidth = 4;
        ctx.shadowColor = COLORS.red;
        ctx.shadowBlur = 12;
        ctx.beginPath();
        ridgePts.forEach((p, i) => i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y));
        ctx.stroke();
        ctx.restore();

        const pSA = map.project([-46, -22]);
        const pAF = map.project([20, -22]);
        kit.drawPill(pSA.x, pSA.y, "南美洲", COLORS.cyan, 0.92);
        kit.drawPill(pAF.x, pAF.y, "非洲", COLORS.cyan, 0.92);

        const revealed = Math.floor(clamp(t / 3.6, 0, 1) * MAR_SITES.length);
        MAR_SITES.forEach((c, idx) => {
          if (idx > revealed) return;
          const p = map.project(c);
          ctx.save();
          ctx.fillStyle = COLORS.gold;
          ctx.strokeStyle = "#0F172A";
          ctx.lineWidth = 2;
          ctx.beginPath(); ctx.arc(p.x, p.y, 6.5, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
          if (idx === revealed) kit.drawPulse(p.x, p.y, t * 1.8, COLORS.gold, 1, 36);
          ctx.restore();
        });

        drawEnclosedCard(ctx, 36, 32, 376, "南大西洋关键航次 // LEG 3", [
          { text: "布点：南美 — 非洲洋中脊", color: COLORS.ink, size: 19 },
          { text: `已布设站位：${Math.min(revealed + 1, 10)} / 10 个`, color: COLORS.gold, size: 21 },
          { text: "累计钻孔：17 口深海钻孔", color: COLORS.cyan, size: 19 },
        ], COLORS.red, 1);
""",
    },

    # S05: Seafloor magnetic zebra stripes cutaway
    {
        "file": "map_v5_s05.html",
        "title": "S02 EP.03 S05 — 洋壳磁条带斑马线",
        "active_ch": 1,
        "ep_sub": "洋壳正负磁条带 · 对称斑马线推算年龄",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [-14.0, -24.0], zoom: 3.8, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.60);
        const cx = 540, topY = 210, slabH = 220;
        const spread = EASE.power2Out(clamp(t / 2.8, 0, 1));
        const bands = [
          { w: 54, pos: true,  age: "0–5 Ma" },
          { w: 66, pos: false, age: "15 Ma" },
          { w: 74, pos: true,  age: "30 Ma" },
          { w: 80, pos: false, age: "48 Ma" },
          { w: 86, pos: true,  age: "65 Ma" },
        ];

        ctx.save();
        let offset = 0;
        bands.forEach((b, idx) => {
          const bw = b.w * spread;
          ctx.fillStyle = b.pos ? "rgba(255, 184, 0, 0.78)" : "rgba(30, 41, 59, 0.92)";
          ctx.strokeStyle = b.pos ? "#FCD34D" : COLORS.oceanBlue;
          ctx.lineWidth = 1.6;
          ctx.fillRect(cx + offset, topY, bw, slabH);
          ctx.strokeRect(cx + offset, topY, bw, slabH);
          ctx.fillRect(cx - offset - bw, topY, bw, slabH);
          ctx.strokeRect(cx - offset - bw, topY, bw, slabH);

          if (spread > 0.72) {
            ctx.font = `700 18px ${MONO}`;
            ctx.fillStyle = b.pos ? "#0F172A" : COLORS.oceanBlue;
            ctx.textAlign = "center";
            const sym = b.pos ? "+" : "-";
            ctx.fillText(sym, cx + offset + bw * 0.5, topY + 34);
            ctx.fillText(sym, cx - offset - bw * 0.5, topY + 34);
            if (idx % 2 === 0 || idx === 4) {
              ctx.fillStyle = COLORS.ink;
              ctx.font = `700 15px ${MONO}`;
              ctx.fillText(b.age, cx + offset + bw * 0.5, topY + slabH + 24);
              ctx.fillText(b.age, cx - offset - bw * 0.5, topY + slabH + 24);
            }
          }
          offset += bw;
        });

        ctx.fillStyle = COLORS.red;
        ctx.fillRect(cx - 7, topY - 10, 14, slabH + 46);
        ctx.font = `700 20px ${SANS}`;
        ctx.fillStyle = COLORS.red;
        ctx.textAlign = "center";
        ctx.fillText("▲ 地幔岩浆上涌 · 新生洋壳", cx, topY + slabH + 68);

        const arrShift = Math.sin(t * 4) * 8;
        ctx.fillStyle = COLORS.gold;
        ctx.font = `700 22px ${SANS}`;
        ctx.fillText("◀ 向西扩张", cx - 220 - arrShift, topY - 20);
        ctx.fillText("向东扩张 ▶", cx + 220 + arrShift, topY - 20);
        ctx.restore();

        drawEnclosedCard(ctx, 36, 24, 390, "地球物理磁异常 // MAGNETIC STRIPES", [
          { text: "金色 (+) 正向极化 / 深蓝 (-) 反向极化", color: COLORS.gold, size: 17 },
          { text: "沿洋中脊镜像对称铺开如斑马线", color: COLORS.ink, size: 18 },
        ], COLORS.gold, 1);
""",
    },

    # S06: Microfossils in basal sediment on top of basalt
    {
        "file": "map_v5_s06.html",
        "title": "S02 EP.03 S06 — 玄武岩顶沉积层微体化石定年",
        "active_ch": 1,
        "ep_sub": "玄武岩顶最底层沉积物 · 微体化石定年",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [-14.0, -24.0], zoom: 4.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.62);
        const colX = 160, colW = 240, colTop = 148;
        ctx.save();
        ctx.fillStyle = "rgba(56, 189, 248, 0.24)";
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 2;
        ctx.fillRect(colX, colTop, colW, 130);
        ctx.strokeRect(colX, colTop, colW, 130);
        ctx.font = `700 18px ${SANS}`;
        ctx.fillStyle = COLORS.oceanBlue;
        ctx.textAlign = "center";
        ctx.fillText("上覆年轻沉积层", colX + colW * 0.5, colTop + 72);

        ctx.fillStyle = "rgba(255, 184, 0, 0.40)";
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 3;
        ctx.fillRect(colX, colTop + 130, colW, 96);
        ctx.strokeRect(colX, colTop + 130, colW, 96);
        ctx.fillStyle = "#FEF3C7";
        ctx.fillText("最底层沉积物 (定年层)", colX + colW * 0.5, colTop + 184);

        ctx.fillStyle = "rgba(30, 41, 59, 0.95)";
        ctx.strokeStyle = COLORS.red;
        ctx.lineWidth = 2.5;
        ctx.fillRect(colX, colTop + 226, colW, 160);
        ctx.strokeRect(colX, colTop + 226, colW, 160);
        ctx.fillStyle = "#FDA4AF";
        ctx.fillText("洋壳玄武岩基底", colX + colW * 0.5, colTop + 312);

        // Magnifying glass PiP
        const magX = 720, magY = 310, magR = 158;
        const magProg = EASE.backOut(clamp((t - 0.4) / 0.9, 0, 1), 1.3);
        if (magProg > 0.01) {
          ctx.strokeStyle = COLORS.gold;
          ctx.lineWidth = 2.2;
          ctx.setLineDash([6, 5]);
          ctx.beginPath();
          ctx.moveTo(colX + colW, colTop + 178);
          ctx.lineTo(magX - magR * magProg, magY);
          ctx.stroke();
          ctx.setLineDash([]);

          ctx.save();
          ctx.beginPath(); ctx.arc(magX, magY, magR * magProg, 0, Math.PI * 2);
          ctx.fillStyle = "rgba(6, 18, 34, 0.94)"; ctx.fill();
          ctx.lineWidth = 3.5; ctx.strokeStyle = COLORS.gold; ctx.stroke();
          ctx.clip();

          const fossils = [[-52,-36,28],[44,-44,24],[-16,32,34],[58,40,22],[-64,52,18],[12,-68,17]];
          fossils.forEach((f, idx) => {
            const fx = magX + f[0] + Math.sin(t * 1.5 + idx) * 4;
            const fy = magY + f[1] + Math.cos(t * 1.3 + idx) * 4;
            ctx.strokeStyle = idx % 2 === 0 ? COLORS.gold : COLORS.cyan;
            ctx.lineWidth = 2.2;
            ctx.beginPath(); ctx.arc(fx, fy, f[2], 0, Math.PI * 2); ctx.stroke();
            ctx.beginPath(); ctx.arc(fx, fy, f[2] * 0.52, 0, Math.PI * 2); ctx.stroke();
            for (let a = 0; a < 6; a++) {
              const ang = a * Math.PI / 3 + t * 0.25;
              ctx.beginPath();
              ctx.moveTo(fx + Math.cos(ang) * f[2] * 0.52, fy + Math.sin(ang) * f[2] * 0.52);
              ctx.lineTo(fx + Math.cos(ang) * f[2], fy + Math.sin(ang) * f[2]);
              ctx.stroke();
            }
          });
          ctx.restore();
          kit.drawPill(magX, magY + magR + 26, "微体化石 · 生物地层定年", COLORS.gold, 1);
        }
        ctx.restore();

        drawEnclosedCard(ctx, 36, 22, 390, "实物核验 // MICROFOSSIL DATING", [
          { text: "取样位：玄武岩顶接触沉积面", color: COLORS.ink, size: 18 },
          { text: "定年依据：钙质超微体化石群", color: COLORS.gold, size: 18 },
        ], COLORS.cyan, 1);
""",
    },

    # S07: Distance vs Age scatter plot locking Wegener's hypothesis
    {
        "file": "map_v5_s07.html",
        "title": "S02 EP.03 S07 — 距离与年龄严丝合缝",
        "active_ch": 1,
        "ep_sub": "磁条带推算与岩芯化石年龄双轨锁死",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [-14.0, -24.0], zoom: 3.5, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const x0 = 136, y0 = 472, cw = 840, ch = 326;
        ctx.save();
        ctx.fillStyle = "rgba(8, 15, 28, 0.86)";
        ctx.strokeStyle = "rgba(56, 189, 248, 0.42)";
        ctx.lineWidth = 1.8;
        ctx.beginPath(); ctx.roundRect(x0 - 52, y0 - ch - 24, cw + 86, ch + 86, 10); ctx.fill(); ctx.stroke();

        ctx.strokeStyle = COLORS.ink;
        ctx.lineWidth = 2.2;
        ctx.beginPath(); ctx.moveTo(x0, y0 - ch); ctx.lineTo(x0, y0); ctx.lineTo(x0 + cw, y0); ctx.stroke();

        ctx.font = `700 15px ${MONO}`;
        ctx.fillStyle = COLORS.oceanBlue;
        ctx.textAlign = "right";
        [0, 20, 40, 60, 80].forEach(age => {
          const gy = y0 - (age / 80) * ch;
          ctx.strokeStyle = "rgba(148,163,184,0.16)";
          ctx.lineWidth = 1;
          ctx.beginPath(); ctx.moveTo(x0, gy); ctx.lineTo(x0 + cw, gy); ctx.stroke();
          ctx.fillText(`${age}Ma`, x0 - 10, gy + 5);
        });
        ctx.textAlign = "center";
        [0, 400, 800, 1200, 1600].forEach(km => {
          const gx = x0 + (km / 1600) * cw;
          ctx.fillText(`${km} km`, gx, y0 + 24);
        });
        ctx.fillStyle = COLORS.gold;
        ctx.font = `700 17px ${SANS}`;
        ctx.fillText("距大西洋中脊距离 (km) →", x0 + cw * 0.5, y0 + 52);

        const lineProg = EASE.power2Out(clamp(t / 2.2, 0, 1));
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 3;
        ctx.setLineDash([9, 5]);
        ctx.beginPath();
        ctx.moveTo(x0, y0);
        ctx.lineTo(x0 + cw * 0.94 * lineProg, y0 - ch * 0.90 * lineProg);
        ctx.stroke();
        ctx.setLineDash([]);

        const pts = [[110,5.5],[260,13],[420,21.5],[610,31],[790,39.5],[980,49],[1160,57.5],[1340,66.5],[1480,72]];
        const count = Math.floor(clamp((t - 0.7) / 2.6, 0, 1) * pts.length);
        pts.forEach((p, idx) => {
          if (idx > count) return;
          const px = x0 + (p[0] / 1600) * cw;
          const py = y0 - (p[1] / 80) * ch;
          ctx.fillStyle = COLORS.cyan;
          ctx.strokeStyle = "#0F172A";
          ctx.lineWidth = 2;
          ctx.beginPath(); ctx.arc(px, py, 8, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
        });
        ctx.restore();

        drawEnclosedCard(ctx, 36, 20, 440, "双轨闭环验证 // VERIFIED", [
          { text: "虚线：磁条带推算 / 绿点：岩芯实测", color: COLORS.gold, size: 18 },
          { text: "强证据印证魏格纳大陆漂移假说", color: COLORS.cyan, size: 18 },
        ], COLORS.cyan, 1);
""",
    },

    # S08: 9m x 6.5cm core longitudinal split (50% Archive / 50% Research)
    {
        "file": "map_v5_s08.html",
        "title": "S02 EP.03 S08 — 9米岩芯一分为二",
        "active_ch": 2,
        "ep_sub": "9米×6.5厘米岩芯 · 一半封存一半研究",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [-45.0, 24.0], zoom: 4.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.62);
        const cx = 540, cy = 330, coreW = 780, coreH = 92;
        const splitGap = EASE.power2Out(clamp((t - 1.1) / 1.3, 0, 1)) * 46;

        ctx.save();
        const upY = cy - coreH * 0.5 - splitGap;
        ctx.fillStyle = "rgba(56, 189, 248, 0.34)";
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 2.6;
        ctx.beginPath(); ctx.roundRect(cx - coreW * 0.5, upY, coreW, coreH * 0.5, [10, 10, 0, 0]); ctx.fill(); ctx.stroke();

        const dnY = cy + splitGap;
        ctx.fillStyle = "rgba(255, 184, 0, 0.34)";
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 2.6;
        ctx.beginPath(); ctx.roundRect(cx - coreW * 0.5, dnY, coreW, coreH * 0.5, [0, 0, 10, 10]); ctx.fill(); ctx.stroke();

        for (let x = cx - coreW * 0.5 + 32; x < cx + coreW * 0.5 - 20; x += 48) {
          ctx.strokeStyle = "rgba(248, 250, 252, 0.25)";
          ctx.lineWidth = 1.6;
          ctx.beginPath(); ctx.moveTo(x, upY + 5); ctx.lineTo(x, upY + coreH * 0.5 - 5); ctx.stroke();
          ctx.beginPath(); ctx.moveTo(x, dnY + 5); ctx.lineTo(x, dnY + coreH * 0.5 - 5); ctx.stroke();
        }

        if (t > 0.3 && t < 2.1) {
          const lx = lerp(cx - coreW * 0.5, cx + coreW * 0.5, clamp((t - 0.3) / 1.3, 0, 1));
          ctx.strokeStyle = COLORS.red;
          ctx.lineWidth = 3;
          ctx.beginPath(); ctx.moveTo(cx - coreW * 0.5, cy); ctx.lineTo(lx, cy); ctx.stroke();
        }

        const dimY = dnY + coreH * 0.5 + 34;
        ctx.strokeStyle = COLORS.ink;
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.moveTo(cx - coreW * 0.5, dimY); ctx.lineTo(cx + coreW * 0.5, dimY);
        ctx.moveTo(cx - coreW * 0.5, dimY - 10); ctx.lineTo(cx - coreW * 0.5, dimY + 10);
        ctx.moveTo(cx + coreW * 0.5, dimY - 10); ctx.lineTo(cx + coreW * 0.5, dimY + 10);
        ctx.stroke();
        ctx.font = `700 20px ${SANS}`;
        ctx.fillStyle = COLORS.ink;
        ctx.textAlign = "center";
        ctx.fillText("单根标准岩芯长度：9.0 米  ｜  直径：6.5 厘米", cx, dimY + 28);
        ctx.restore();

        drawLeaderCallout(ctx, cx, upY + 10, cx - 70, upY - 46, "50% 永久封存档案半芯 (Archive)", COLORS.oceanBlue, "right", clamp((t - 1.1) / 0.7, 0, 1));
        drawLeaderCallout(ctx, cx, dnY + coreH * 0.5 - 10, cx + 70, dnY + coreH * 0.5 + 90, "50% 全球学者公开研究半芯", COLORS.gold, "left", clamp((t - 1.3) / 0.7, 0, 1));

        drawEnclosedCard(ctx, 36, 22, 376, "标准岩芯规范 // CORE PROTOCOL", [
          { text: "规格：长 9 m × 径 6.5 cm", color: COLORS.gold, size: 19 },
          { text: "全球科研界公开可查", color: COLORS.cyan, size: 18 },
        ], COLORS.gold, 1);
""",
    },

    # S09: 3 Global Archives (US, Germany, Japan) + Texas A&M University
    {
        "file": "map_v5_s09.html",
        "title": "S02 EP.03 S09 — 美德日三库归档",
        "active_ch": 2,
        "ep_sub": "美德日三处岩芯库 · 德州农工数据托管",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [12.0, 34.0], zoom: 1.25, pitch: 12, bearing: 0 }]",
        "body": r"""
        const ORIG = [-35.0, 26.0];
        const a1 = EASE.power2Out(clamp(t / 2.2, 0, 1));
        const a2 = EASE.power2Out(clamp((t - 0.5) / 2.2, 0, 1));
        const a3 = EASE.power2Out(clamp((t - 1.0) / 2.4, 0, 1));

        kit.drawArc(ORIG, TAMU,   a1, { color: COLORS.gold, topSafeFrac: 0.20 });
        kit.drawArc(ORIG, BREMEN, a2, { color: COLORS.oceanBlue, topSafeFrac: 0.20 });
        kit.drawArc(ORIG, KOCHI,  a3, { color: COLORS.cyan, topSafeFrac: 0.20 });

        const pUS = map.project(TAMU);
        const pDE = map.project(BREMEN);
        const pJP = map.project(KOCHI);

        if (a1 > 0.85) { kit.drawTargetPing(pUS.x, pUS.y, t, 1, 34); kit.drawPill(pUS.x, pUS.y + 28, "美国 · 德州农工数据托管", COLORS.gold, 1); }
        if (a2 > 0.85) { kit.drawTargetPing(pDE.x, pDE.y, t, 1, 34); kit.drawPill(pDE.x, pDE.y - 28, "德国岩芯库", COLORS.oceanBlue, 1); }
        if (a3 > 0.85) { kit.drawTargetPing(pJP.x, pJP.y, t, 1, 34); kit.drawPill(pJP.x - 40, pJP.y + 28, "日本岩芯库", COLORS.cyan, 1); }

        drawEnclosedCard(ctx, 36, 26, 396, "全球实体与数据归档 // ARCHIVE", [
          { text: "实体库：美国 / 德国 / 日本", color: COLORS.gold, size: 19 },
          { text: "数据库：德州农工大学托管", color: COLORS.cyan, size: 19 },
          { text: "跨世代恒温永久保存", color: COLORS.ink, size: 18 },
        ], COLORS.cyan, 1);
""",
    },

    # S10: Engineering Limit — 6,243m suspended drill string & 1,299m seabed penetration
    {
        "file": "map_v5_s10.html",
        "title": "S02 EP.03 S10 — 6,243米悬钻与1,299米入岩",
        "active_ch": 2,
        "ep_sub": "工程极限 · 6,243米悬垂钻杆与1,299米入岩",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [-45.0, 24.0], zoom: 4.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.62);
        const topY = 122, bedY = 412, botY = 550, cx = 420;
        const p1 = EASE.power2Out(clamp(t / 2.6, 0, 1));
        const p2 = EASE.power2Out(clamp((t - 1.5) / 2.2, 0, 1));

        ctx.save();
        ctx.fillStyle = "rgba(14, 165, 233, 0.14)";
        ctx.fillRect(60, topY, 960, bedY - topY);
        ctx.fillStyle = "rgba(30, 41, 59, 0.85)";
        ctx.fillRect(60, bedY, 960, H - bedY);
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 2.2;
        ctx.beginPath(); ctx.moveTo(60, bedY); ctx.lineTo(1020, bedY); ctx.stroke();

        drawShipIcon(ctx, cx, topY - 4, 0.92, 0);

        const sY = lerp(topY, bedY, p1);
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(cx, topY + 10); ctx.lineTo(cx, sY); ctx.stroke();

        const penY = lerp(bedY, botY, p2);
        if (p2 > 0.01) {
          ctx.strokeStyle = COLORS.red;
          ctx.lineWidth = 7;
          ctx.beginPath(); ctx.moveTo(cx, bedY); ctx.lineTo(cx, penY); ctx.stroke();
        }
        ctx.restore();

        const curStr = Math.round(lerp(0, 6243, p1));
        const curPen = Math.round(lerp(0, 1299, p2));
        drawLeaderCallout(ctx, cx, lerp(topY, bedY, 0.5), 540, 260, `最长悬垂钻杆：约 ${curStr.toLocaleString()} m`, COLORS.oceanBlue, "left", 1);
        drawLeaderCallout(ctx, cx, botY - 22, 540, 495, `最大海底贯入：约 ${curPen.toLocaleString()} m`, COLORS.red, "left", clamp((t - 1.4) / 0.6, 0, 1));

        drawEnclosedCard(ctx, 36, 22, 360, "工程能力边界 // LIMITS", [
          { text: `悬垂钻杆：约 ${curStr.toLocaleString()} 米`, color: COLORS.oceanBlue, size: 20 },
          { text: `海底入岩：约 ${curPen.toLocaleString()} 米`, color: COLORS.red, size: 20 },
        ], COLORS.red, 1);
""",
    },

    # S11: Re-entry Cone + Hydraulic Piston Coring
    {
        "file": "map_v5_s11.html",
        "title": "S02 EP.03 S11 — 重返钻孔漏斗与液压取芯",
        "active_ch": 2,
        "ep_sub": "重返钻孔漏斗 · 换钻头不弃旧井与液压取芯",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [-45.0, 24.0], zoom: 4.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.62);
        const cx = 540, bedY = 392;
        ctx.save();
        ctx.fillStyle = "#1E293B";
        ctx.fillRect(60, bedY, 960, H - bedY);
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 2.2;
        ctx.beginPath(); ctx.moveTo(60, bedY); ctx.lineTo(1020, bedY); ctx.stroke();

        ctx.fillStyle = "#090E17";
        ctx.fillRect(cx - 20, bedY, 40, 190);
        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 2.5;
        ctx.strokeRect(cx - 20, bedY, 40, 190);

        // Steel re-entry funnel cone
        ctx.fillStyle = "rgba(255, 184, 0, 0.24)";
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 3.5;
        ctx.beginPath();
        ctx.moveTo(cx - 95, bedY - 96); ctx.lineTo(cx + 95, bedY - 96);
        ctx.lineTo(cx + 22, bedY); ctx.lineTo(cx - 22, bedY);
        ctx.closePath(); ctx.fill(); ctx.stroke();

        [-90, 0, 90].forEach(dx => {
          ctx.fillStyle = COLORS.cyan;
          ctx.beginPath(); ctx.arc(cx + dx, bedY - 99, 6, 0, Math.PI * 2); ctx.fill();
        });

        const guideP = EASE.power2InOut(clamp(t / 2.0, 0, 1));
        const plungeP = EASE.power2Out(clamp((t - 1.9) / 1.7, 0, 1));
        const bitX = lerp(cx - 130, cx, guideP);
        const bitY = lerp(180, bedY + 130, plungeP);

        ctx.strokeStyle = "#F8FAFC";
        ctx.lineWidth = 7;
        ctx.beginPath(); ctx.moveTo(bitX, 30); ctx.lineTo(bitX, bitY); ctx.stroke();

        if (plungeP < 0.35) {
          ctx.fillStyle = "rgba(56, 189, 248, 0.22)";
          ctx.beginPath(); ctx.moveTo(bitX, bitY); ctx.lineTo(bitX - 75, bitY + 130); ctx.lineTo(bitX + 75, bitY + 130); ctx.closePath(); ctx.fill();
        }
        if (plungeP > 0.6) {
          kit.drawPulse(cx, bitY, t * 1.8, COLORS.cyan, 1, 46);
        }
        ctx.restore();

        drawLeaderCallout(ctx, cx + 92, bedY - 96, 700, bedY - 120, "重返钻孔漏斗 (声呐反射靶)", COLORS.gold, "left", 1);
        drawLeaderCallout(ctx, cx + 20, bedY + 100, 680, bedY + 100, "液压活塞取芯 · 岩芯更完整", COLORS.cyan, "left", clamp((t - 2.0) / 0.7, 0, 1));

        drawEnclosedCard(ctx, 36, 22, 376, "关键工程突破 // RE-ENTRY", [
          { text: "声呐引导新钻头精准插回原孔", color: COLORS.gold, size: 18 },
          { text: "配合液压取芯提升岩芯完整度", color: COLORS.cyan, size: 18 },
        ], COLORS.gold, 1);
""",
    },

    # S12: Downhole Seismometer — Long-term Earth monitoring
    {
        "file": "map_v5_s12.html",
        "title": "S02 EP.03 S12 — 孔内海底地震监测站",
        "active_ch": 2,
        "ep_sub": "一孔多用 · 下放海底地震仪长期监测",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [-45.0, 24.0], zoom: 4.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.62);
        const cx = 310, bedY = 230;
        ctx.save();
        ctx.fillStyle = "#1E293B";
        ctx.fillRect(40, bedY, 1000, H - bedY);
        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 2.2;
        ctx.beginPath(); ctx.moveTo(40, bedY); ctx.lineTo(1040, bedY); ctx.stroke();

        ctx.fillStyle = "#090E17";
        ctx.fillRect(cx - 22, bedY, 44, 300);
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 2.5;
        ctx.strokeRect(cx - 22, bedY, 44, 300);

        const dropP = EASE.power2Out(clamp(t / 1.9, 0, 1));
        const capY = lerp(bedY - 60, bedY + 190, dropP);
        ctx.fillStyle = COLORS.cyan;
        ctx.strokeStyle = "#F8FAFC";
        ctx.lineWidth = 2;
        ctx.beginPath(); ctx.roundRect(cx - 14, capY - 26, 28, 52, 6); ctx.fill(); ctx.stroke();

        for (let i = 0; i < 4; i++) {
          const rp = (t * 0.65 + i * 0.25) % 1;
          ctx.strokeStyle = `rgba(0, 229, 168, ${(1 - rp) * 0.62})`;
          ctx.lineWidth = 2;
          ctx.beginPath(); ctx.arc(cx, capY, 18 + rp * 240, 0, Math.PI * 2); ctx.stroke();
        }

        const wx = 530, wy = 285, ww = 470, wh = 220;
        ctx.fillStyle = "rgba(8, 15, 28, 0.90)";
        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 2;
        ctx.beginPath(); ctx.roundRect(wx, wy, ww, wh, 10); ctx.fill(); ctx.stroke();
        ctx.font = `700 16px ${SANS}`;
        ctx.fillStyle = COLORS.cyan;
        ctx.fillText("实时地壳微震监测波形 // SEISMOGRAM", wx + 16, wy + 26);

        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        for (let i = 0; i <= 430; i += 4) {
          const phase = i * 0.08 - t * 9.0;
          const amp = (Math.sin(phase) * 0.5 + Math.sin(phase * 2.7) * 0.35) * (Math.abs(Math.sin(i * 0.015 - t * 1.6)) * 48 + 8);
          const px = wx + 20 + i, py = wy + 124 + amp;
          if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
        }
        ctx.stroke();
        ctx.restore();

        drawLeaderCallout(ctx, cx + 16, capY, 520, 232, "孔内地震仪 · 监听地球脉动前哨站", COLORS.cyan, "left", 1);
        drawEnclosedCard(ctx, 36, 22, 376, "钻孔复用 // MULTI-USE HOLE", [
          { text: "取完岩芯不废弃 → 下放地震仪", color: COLORS.cyan, size: 19 },
          { text: "构建深海长期微震监测网", color: COLORS.ink, size: 18 },
        ], COLORS.cyan, 1);
""",
    },

    # S13: 1966.06.24 NSF-UC Contract & Scripps HQ
    {
        "file": "map_v5_s13.html",
        "title": "S02 EP.03 S13 — 1966斯克里普斯总部",
        "active_ch": 3,
        "ep_sub": "1966.06.24 合同起点 · 斯克里普斯总部",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [-117.25, 32.87], zoom: 5.8, pitch: 26, bearing: -6 }]",
        "body": r"""
        const pHQ = map.project(SCRIPPS);
        kit.drawTargetPing(pHQ.x, pHQ.y, t, 1, 54);
        drawLeaderCallout(ctx, pHQ.x, pHQ.y, pHQ.x - 60, pHQ.y + 90, "斯克里普斯海洋研究所 (加利福尼亚)", COLORS.gold, "right", 1);

        drawEnclosedCard(ctx, 36, 30, 410, "计划起点档案 // 1966.06.24", [
          { text: "签约：NSF × 加州大学董事会", color: COLORS.gold, size: 19 },
          { text: "总部：斯克里普斯海洋研究所", color: COLORS.cyan, size: 19 },
          { text: "规划：JOIDES 250人科学顾问团", color: COLORS.ink, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S14: 1968–1983 15-year global campaign across Atlantic, Pacific & Indian Oceans (true maritime passages only)
    {
        "file": "map_v5_s14.html",
        "title": "S02 EP.03 S14 — 1968–1983十五年横跨三大洋",
        "active_ch": 3,
        "ep_sub": "1968–1983 · 十五年横跨三大洋昼夜钻探",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [-14.0, 2.0], zoom: 1.12, pitch: 10, bearing: 0 }]",
        "body": r"""
        // Semi-transparent ocean watermark labels over open water
        const watermarks = [
          { coord: [-130, -14], zh: "太平洋", en: "PACIFIC" },
          { coord: [-32,  -10], zh: "大西洋", en: "ATLANTIC" },
          { coord: [76,   -20], zh: "印度洋", en: "INDIAN OCEAN" },
        ];
        ctx.save();
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        watermarks.forEach(w => {
          const pw = map.project(w.coord);
          ctx.font = `900 30px ${SANS}`;
          ctx.fillStyle = "rgba(186, 230, 253, 0.24)";
          ctx.fillText(w.zh, pw.x, pw.y - 10);
          ctx.font = `700 13px ${MONO}`;
          ctx.fillStyle = "rgba(186, 230, 253, 0.20)";
          ctx.fillText(w.en, pw.x, pw.y + 16);
        });
        ctx.restore();

        // True maritime-only voyage tracks (Panama Canal, Cape of Good Hope, Mozambique Channel — ZERO land crossing!)
        const legs = [
          // Atlantic track (Gold): Yucatan/Caribbean (clear of top-left card) -> Mid-Atlantic -> South Atlantic -> Cape of Good Hope
          {
            color: COLORS.gold,
            pts: [[-85, 20], [-74, 23], [-46, 22], [-28, 4], [-14, -22], [2, -36], [18, -37.5]]
          },
          // Pacific track (Ocean Blue): Caribbean -> Panama Canal -> East & Central Pacific
          {
            color: COLORS.oceanBlue,
            pts: [[-82, 16], [-79.8, 9.0], [-92, 4], [-112, 10], [-134, 16], [-156, 12]]
          },
          // Indian Ocean track (Cyan): Cape of Good Hope -> Mozambique Channel (west of Madagascar) -> Arabian Sea -> South of India -> East Indian Ocean
          {
            color: COLORS.cyan,
            pts: [[18, -37.5], [32, -32], [38, -24], [41.5, -16], [48, -8], [62, 8], [78, 0], [92, -6], [104, -12]]
          },
        ];

        const legProg = clamp(t / 4.2, 0, 1);
        ctx.save();
        legs.forEach((route, rIdx) => {
          const rp = clamp((legProg - rIdx * 0.22) / 0.56, 0, 1);
          if (rp <= 0.01) return;
          const pts = route.pts.map(c => map.project(c));
          const segCount = pts.length - 1;

          // Dashed maritime track
          ctx.strokeStyle = route.color;
          ctx.lineWidth = 3;
          ctx.setLineDash([8, 5]);
          ctx.beginPath();
          ctx.moveTo(pts[0].x, pts[0].y);
          for (let i = 1; i < pts.length; i++) {
            const segP = clamp(rp * segCount - (i - 1), 0, 1);
            if (segP <= 0) break;
            ctx.lineTo(lerp(pts[i - 1].x, pts[i].x, segP), lerp(pts[i - 1].y, pts[i].y, segP));
          }
          ctx.stroke();
          ctx.setLineDash([]);

          // Dense cyan/gold drilling station dots along the track & waypoints
          for (let i = 0; i < pts.length; i++) {
            const nodeP = i / segCount;
            if (rp < nodeP) break;
            ctx.fillStyle = i % 2 === 0 ? COLORS.gold : COLORS.cyan;
            ctx.strokeStyle = "#0F172A";
            ctx.lineWidth = 1.4;
            ctx.beginPath(); ctx.arc(pts[i].x, pts[i].y, 4.6, 0, Math.PI * 2); ctx.fill(); ctx.stroke();

            if (i < pts.length - 1 && rp >= (i + 0.5) / segCount) {
              const mx = (pts[i].x + pts[i + 1].x) * 0.5;
              const my = (pts[i].y + pts[i + 1].y) * 0.5;
              ctx.fillStyle = route.color;
              ctx.beginPath(); ctx.arc(mx, my, 3.2, 0, Math.PI * 2); ctx.fill();
            }
          }
        });
        ctx.restore();

        const yr = Math.round(lerp(1968, 1983, EASE.power2Out(clamp(t / 4.0, 0, 1))));
        drawEnclosedCard(ctx, 36, 26, 396, "全球远征时间轴 // DSDP", [
          { text: `运行年份：1968 — ${yr}`, color: COLORS.gold, size: 24 },
          { text: "作业海域：大西洋 / 太平洋 / 印度洋", color: COLORS.cyan, size: 18 },
          { text: "规划阵容：250位顶尖地学家", color: COLORS.ink, size: 18 },
        ], COLORS.gold, 1);
""",
    },

    # S15: 1975 IPOD International Phase — 5 nations join
    {
        "file": "map_v5_s15.html",
        "title": "S02 EP.03 S15 — 1975 IPOD五国加入",
        "active_ch": 3,
        "ep_sub": "1975 IPOD 国际阶段 · 德日英苏法加入",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [24.0, 44.0], zoom: 1.55, pitch: 14, bearing: 0 }]",
        "body": r"""
        const HUB = [-35.0, 34.0];
        const nations = [
          { coord: BREMEN, name: "德国", color: COLORS.gold,      delay: 0.2 },
          { coord: UK,     name: "英国", color: COLORS.oceanBlue, delay: 0.6 },
          { coord: FRANCE, name: "法国", color: "#A78BFA",        delay: 1.0 },
          { coord: USSR,   name: "苏联", color: COLORS.red,       delay: 1.4 },
          { coord: KOCHI,  name: "日本", color: COLORS.cyan,      delay: 1.8 },
        ];
        nations.forEach(n => {
          const ap = EASE.power2Out(clamp((t - n.delay) / 1.4, 0, 1));
          if (ap <= 0.01) return;
          kit.drawArc(n.coord, HUB, ap, { color: n.color, topSafeFrac: 0.20 });
          const p = map.project(n.coord);
          ctx.save();
          ctx.fillStyle = n.color;
          ctx.beginPath(); ctx.arc(p.x, p.y, 6, 0, Math.PI * 2); ctx.fill();
          ctx.restore();
          kit.drawPill(p.x, p.y - 24, n.name, n.color, clamp(ap * 2, 0, 1));
        });
        const pHub = map.project(HUB);
        kit.drawTargetPing(pHub.x, pHub.y, t, 1, 44);

        drawEnclosedCard(ctx, 36, 26, 396, "国际大洋钻探阶段 // IPOD 1975", [
          { text: "升级年份：1975年", color: COLORS.gold, size: 21 },
          { text: "加入成员：德 / 日 / 英 / 苏 / 法", color: COLORS.cyan, size: 19 },
          { text: "冷战格局下的跨国大洋读芯", color: COLORS.ink, size: 18 },
        ], COLORS.cyan, 1);
""",
    },

    # S16: Global Sampling Grid — 66 dense ocean drilling points
    {
        "file": "map_v5_s16.html",
        "title": "S02 EP.03 S16 — 全球取样网格",
        "active_ch": 3,
        "ep_sub": "全球取样点织成网格 · 海底年龄首次坐标化",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [-10.0, 6.0], zoom: 1.14, pitch: 10, bearing: 0 }]",
        "body": r"""
        const showCount = Math.floor(EASE.power2Out(clamp(t / 3.2, 0, 1)) * DSDP_DOTS.length);
        const proj = DSDP_DOTS.slice(0, showCount).map(c => map.project(c));
        ctx.save();
        ctx.strokeStyle = "rgba(56, 189, 248, 0.24)";
        ctx.lineWidth = 1.2;
        for (let i = 0; i < proj.length; i++) {
          for (let j = i + 1; j < proj.length; j++) {
            const dx = proj[i].x - proj[j].x, dy = proj[i].y - proj[j].y;
            if (dx * dx + dy * dy < 12000) {
              ctx.beginPath(); ctx.moveTo(proj[i].x, proj[i].y); ctx.lineTo(proj[j].x, proj[j].y); ctx.stroke();
            }
          }
        }
        proj.forEach((p, idx) => {
          ctx.fillStyle = idx % 3 === 0 ? COLORS.gold : COLORS.cyan;
          ctx.beginPath(); ctx.arc(p.x, p.y, 4.5, 0, Math.PI * 2); ctx.fill();
        });
        ctx.restore();

        drawEnclosedCard(ctx, 36, 26, 396, "全球海底坐标网 // AGE MATRIX", [
          { text: "覆盖：全球三大洋盆 + 极地海域", color: COLORS.cyan, size: 19 },
          { text: "成果：海底诞生年龄首次拥有坐标", color: COLORS.gold, size: 19 },
        ], COLORS.gold, 1);
""",
    },

    # S17: Antarctic Campaign (1972–1976, 4 austral summers, 15 holes)
    {
        "file": "map_v5_s17.html",
        "title": "S02 EP.03 S17 — 南极冰海15口深井",
        "active_ch": 3,
        "ep_sub": "1972–1976 南极航次 · 4个夏季15口深井",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [164.0, -67.0], zoom: 2.3, pitch: 20, bearing: 0 }]",
        "body": r"""
        const polarHoles = [
          [145,-56],[150,-60],[156,-63],[162,-66],[168,-69],
          [172,-72],[175,-74],[178.5,-77.44],[165,-73],[158,-69],
          [142,-64],[136,-62],[128,-61],[170,-65],[176,-68]
        ];
        const cnt = Math.floor(EASE.power2Out(clamp(t / 3.2, 0, 1)) * polarHoles.length);
        polarHoles.slice(0, cnt).forEach((c, idx) => {
          const p = map.project(c);
          ctx.save();
          ctx.fillStyle = idx === 7 ? COLORS.red : COLORS.oceanBlue;
          ctx.strokeStyle = "#F8FAFC";
          ctx.lineWidth = 1.6;
          ctx.beginPath(); ctx.arc(p.x, p.y, idx === 7 ? 7.5 : 5, 0, Math.PI * 2); ctx.fill(); ctx.stroke();
          ctx.restore();
        });
        const p270 = map.project(SITE270);
        if (cnt >= 8) {
          kit.drawTargetPing(p270.x, p270.y, t, 1, 46);
          kit.drawPill(p270.x - 40, p270.y - 30, "最南端 · Site 270", COLORS.red, 1);
        }

        drawEnclosedCard(ctx, 36, 26, 396, "南极冰海航次 // LEGS 28·29·35·36", [
          { text: "时间：1972–1976 (4个南半球夏季)", color: COLORS.oceanBlue, size: 18 },
          { text: `极地钻井：${Math.min(cnt + 1, 15)} / 15 口深海井`, color: COLORS.gold, size: 21 },
          { text: "最南纪录：直抵南纬 77°26′", color: COLORS.red, size: 19 },
        ], COLORS.oceanBlue, 1);
""",
    },

    # S18: Site 270 at 77°26.45'S — Drifting Icebergs near Drillship
    {
        "file": "map_v5_s18.html",
        "title": "S02 EP.03 S18 — 南纬77°26′冰山作业",
        "active_ch": 3,
        "ep_sub": "270号站位 · 南纬77°26′冰山环伺下钻",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [178.5, -77.44], zoom: 4.2, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.56);
        const u = clamp(t / Math.max(PAGE_LEN, 1), 0, 1);
        const seaY = 236, cx = 540;
        ctx.save();
        for (let r = 110; r <= 270; r += 80) {
          ctx.strokeStyle = "rgba(56, 189, 248, 0.24)";
          ctx.lineWidth = 1.5;
          ctx.setLineDash([6, 6]);
          ctx.beginPath(); ctx.arc(cx, seaY, r, 0, Math.PI * 2); ctx.stroke();
        }
        ctx.setLineDash([]);

        function drawIceberg(ix, iy, sc) {
          ctx.save();
          ctx.translate(ix, iy); ctx.scale(sc, sc);
          ctx.fillStyle = "rgba(224, 242, 254, 0.85)";
          ctx.strokeStyle = COLORS.oceanBlue;
          ctx.lineWidth = 2;
          ctx.beginPath();
          ctx.moveTo(-54, 0); ctx.lineTo(-30, -46); ctx.lineTo(10, -34); ctx.lineTo(32, -56); ctx.lineTo(56, 0);
          ctx.closePath(); ctx.fill(); ctx.stroke();
          ctx.fillStyle = "rgba(56, 189, 248, 0.28)";
          ctx.beginPath();
          ctx.moveTo(-54, 0); ctx.lineTo(-38, 72); ctx.lineTo(16, 94); ctx.lineTo(56, 0);
          ctx.closePath(); ctx.fill();
          ctx.restore();
        }
        const drift = lerp(-75, 75, u);
        drawIceberg(230 + drift, seaY, 1.0);
        drawIceberg(840 - drift * 0.7, seaY, 1.15);

        ctx.strokeStyle = COLORS.oceanBlue;
        ctx.lineWidth = 2.5;
        ctx.beginPath(); ctx.moveTo(40, seaY); ctx.lineTo(1040, seaY); ctx.stroke();

        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(cx, seaY + 12); ctx.lineTo(cx, 560); ctx.stroke();

        drawShipIcon(ctx, cx, seaY - 4, 1.15, 0);
        ctx.restore();

        drawLeaderCallout(ctx, 230 + drift, seaY + 42, 110, 410, "巨型冰山擦过船舷", COLORS.oceanBlue, "left", 1);
        drawLeaderCallout(ctx, cx, 430, 660, 430, "深水钻杆在冰海中稳定下钻", COLORS.gold, "left", 1);

        drawEnclosedCard(ctx, 36, 22, 370, "最南站位遥测 // SITE 270", [
          { text: "实测纬度：77°26.45′S", color: COLORS.red, size: 22 },
          { text: "海况：漂浮冰山警戒区", color: COLORS.oceanBlue, size: 18 },
        ], COLORS.red, 1);
""",
    },

    # S19: Equator to Pole — Global Earth History Atlas
    {
        "file": "map_v5_s19.html",
        "title": "S02 EP.03 S19 — 赤道至极地全球演化图谱",
        "active_ch": 3,
        "ep_sub": "从赤道到极地 · 全球大洋演化高精度图谱",
        "motion": "zoomOut",
        "no_wrap": "true",
        "stages": "[{ center: [-10.0, -14.0], zoom: 1.18, pitch: 10, bearing: 0 }]",
        "body": r"""
        const pEq = map.project([-10, 0]);
        const pPo = map.project([-10, -70]);
        ctx.save();
        ctx.strokeStyle = "rgba(255, 184, 0, 0.55)";
        ctx.lineWidth = 1.8;
        ctx.setLineDash([8, 6]);
        ctx.beginPath(); ctx.moveTo(30, pEq.y); ctx.lineTo(1050, pEq.y); ctx.stroke();
        ctx.strokeStyle = "rgba(56, 189, 248, 0.55)";
        ctx.beginPath(); ctx.moveTo(30, pPo.y); ctx.lineTo(1050, pPo.y); ctx.stroke();
        ctx.setLineDash([]);

        const spanP = EASE.power2Out(clamp(t / 2.5, 0, 1));
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 3.5;
        ctx.beginPath(); ctx.moveTo(540, pEq.y); ctx.lineTo(540, lerp(pEq.y, pPo.y, spanP)); ctx.stroke();

        DSDP_DOTS.forEach((c, idx) => {
          const p = map.project(c);
          ctx.fillStyle = idx % 2 === 0 ? COLORS.gold : COLORS.cyan;
          ctx.beginPath(); ctx.arc(p.x, p.y, 4.2, 0, Math.PI * 2); ctx.fill();
        });
        ctx.restore();

        kit.drawPill(870, pEq.y - 22, "赤道 0°", COLORS.gold, 1);
        kit.drawPill(870, pPo.y - 22, "极地 77°S", COLORS.oceanBlue, 1);

        drawEnclosedCard(ctx, 36, 26, 396, "全球地球史图谱 // EARTH ATLAS", [
          { text: "跨度：赤道海域 → 南极冰盖边缘", color: COLORS.gold, size: 18 },
          { text: "千万年洋底演化首次完整成图", color: COLORS.cyan, size: 18 },
        ], COLORS.gold, 1);
""",
    },

    # S20: Legacy Twist — Didn't chase piercing crust, built verifiable age-coordinate system
    {
        "file": "map_v5_s20.html",
        "title": "S02 EP.03 S20 — 真正的科学遗产",
        "active_ch": 4,
        "ep_sub": "真正的遗产 · 能对年龄查坐标的实证体系",
        "motion": "panRight",
        "no_wrap": "true",
        "stages": "[{ center: [-30.0, 20.0], zoom: 2.2, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const pA = clamp(t / 0.9, 0, 1);
        const pB = clamp((t - 1.0) / 0.9, 0, 1);

        ctx.save();
        ctx.globalAlpha = 0.68 * pA;
        ctx.fillStyle = "rgba(15, 23, 42, 0.88)";
        ctx.strokeStyle = "#64748B";
        ctx.lineWidth = 2;
        ctx.beginPath(); ctx.roundRect(110, 62, 860, 134, 10); ctx.fill(); ctx.stroke();
        ctx.font = `700 18px ${SANS}`;
        ctx.fillStyle = "#94A3B8";
        ctx.fillText("单点竞速思维", 142, 98);
        ctx.font = `700 28px ${SANS}`;
        ctx.fillStyle = "#CBD5E1";
        const qTxt = "谁先一口气钻穿地壳？";
        ctx.fillText(qTxt, 142, 148);
        const qW = ctx.measureText(qTxt).width;
        const stP = EASE.power2Out(clamp((t - 0.7) / 0.6, 0, 1));
        ctx.strokeStyle = COLORS.red;
        ctx.lineWidth = 4.5;
        ctx.beginPath(); ctx.moveTo(140, 138); ctx.lineTo(lerp(140, 142 + qW, stP), 138); ctx.stroke();
        ctx.restore();

        if (pB > 0.01) {
          ctx.save();
          ctx.globalAlpha = pB;
          ctx.fillStyle = "rgba(8, 20, 38, 0.94)";
          ctx.strokeStyle = COLORS.gold;
          ctx.lineWidth = 3;
          ctx.beginPath(); ctx.roundRect(110, 240, 860, 280, 12); ctx.fill(); ctx.stroke();
          ctx.fillStyle = COLORS.gold;
          ctx.fillRect(110, 252, 7, 256);
          ctx.font = `700 18px ${SANS}`;
          ctx.fillStyle = COLORS.gold;
          ctx.fillText("DSDP 核心科学遗产 // VERIFIABLE SYSTEM", 144, 284);
          ctx.font = `700 32px ${SANS}`;
          ctx.fillStyle = COLORS.ink;
          ctx.fillText("能对年龄、可查坐标的实证体系", 144, 346);
          ctx.font = `700 22px ${SANS}`;
          ctx.fillStyle = COLORS.oceanBlue;
          ctx.fillText("取芯位置 × 微体化石定年 × 磁条带印证", 144, 410);
          ctx.fillStyle = COLORS.cyan;
          ctx.fillText("让全球海洋地质档案永久开放可复核", 144, 462);
          ctx.restore();
        }
""",
    },

    # S21: Earth Science Paradigm Shift — From Storytelling to Hard Core Evidence
    {
        "file": "map_v5_s21.html",
        "title": "S02 EP.03 S21 — 从讲故事到看证据",
        "active_ch": 4,
        "ep_sub": "地球科学范式跃迁 · 先拿岩芯说话",
        "motion": "panLeft",
        "no_wrap": "true",
        "stages": "[{ center: [-20.0, 10.0], zoom: 2.0, pitch: 0, bearing: 0 }]",
        "body": r"""
        drawDarkOceanBackdrop(ctx, 0.64);
        const cx = 540, cy = 285;
        ctx.save();
        ctx.translate(cx, cy);
        ctx.rotate(t * 0.25);
        ctx.strokeStyle = "rgba(56, 189, 248, 0.26)";
        ctx.lineWidth = 1.8;
        ctx.setLineDash([10, 8]);
        ctx.beginPath(); ctx.arc(0, 0, 230, 0, Math.PI * 2); ctx.stroke();
        ctx.rotate(-t * 0.45);
        ctx.strokeStyle = "rgba(255, 184, 0, 0.34)";
        ctx.beginPath(); ctx.arc(0, 0, 165, 0, Math.PI * 2); ctx.stroke();
        ctx.setLineDash([]);
        ctx.restore();

        const shiftP = EASE.power2Out(clamp((t - 0.5) / 1.3, 0, 1));
        drawEnclosedCard(ctx, 84, 150, 350, "旧时代 // BEFORE", [
          { text: "讲故事 · 凭地图猜想", color: "#94A3B8", size: 22 },
          { text: "缺少海底实物锚点", color: "#64748B", size: 18 },
        ], "#64748B", 0.92);

        ctx.save();
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 5;
        ctx.beginPath(); ctx.moveTo(454, 215); ctx.lineTo(lerp(454, 608, shiftP), 215); ctx.stroke();
        if (shiftP > 0.8) {
          ctx.fillStyle = COLORS.gold;
          ctx.beginPath(); ctx.moveTo(622, 215); ctx.lineTo(596, 199); ctx.lineTo(596, 231); ctx.closePath(); ctx.fill();
        }
        ctx.restore();

        drawEnclosedCard(ctx, 640, 150, 360, "新时代 // DSDP", [
          { text: "看证据 · 摆出海底岩芯", color: COLORS.gold, size: 22 },
          { text: "一切猜想必须过实测关", color: COLORS.cyan, size: 18 },
        ], COLORS.gold, shiftP);

        drawEnclosedCard(ctx, 210, 386, 660, "经纬卷宗 · 结语", [
          { text: "一个假想要在科学史上站住脚，得先拿出岩芯。", color: COLORS.ink, size: 22 },
        ], COLORS.oceanBlue, clamp((t - 1.4) / 0.8, 0, 1));
""",
    },

    # S22: Outro — Single non-wrapping ballistic arc to English Channel Tunnel (S02 EP.04)
    {
        "file": "map_v5_s22.html",
        "title": "S02 EP.03 S22 — 下期预告英吉利海峡隧道",
        "active_ch": 4,
        "ep_sub": "下期预告 · 英吉利海峡隧道",
        "motion": "zoomIn",
        "no_wrap": "true",
        "stages": "[{ center: [-18.0, 42.0], zoom: 2.3, pitch: 18, bearing: -4 }, { center: [1.5, 51.02], zoom: 4.8, pitch: 28, bearing: 4 }]",
        "body": r"""
        const ORIG = [-34.0, 28.0];
        const arcP = EASE.power2Out(clamp(t / 3.2, 0, 1));
        const pFrom = map.project(ORIG);
        const pTo   = map.project(CHUNNEL);

        kit.drawPulse(pFrom.x, pFrom.y, t, COLORS.gold, 1, 44);
        kit.drawArc(ORIG, CHUNNEL, arcP, { color: COLORS.gold, lift: 78, topSafeFrac: 0.18 });

        if (arcP > 0.88) {
          kit.drawTargetPing(pTo.x, pTo.y, t, 1, 56);
          const cardA = clamp((t - 2.8) / 0.7, 0, 1);
          drawEnclosedCard(ctx, 230, 86, 620, "NEXT DOSSIER // SEASON 02 · EP.04", [
            { text: "英吉利海峡隧道", color: COLORS.gold, size: 30 },
            { text: "英法双盾构海底掘进 · 误差锁在半米之内", color: COLORS.cyan, size: 20 },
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
          ctx.fillText("SEASON 02 // EP.04", W * 0.5, 260);
          ctx.font = `700 40px ${SANS}`;
          ctx.fillStyle = COLORS.ink;
          ctx.fillText("英吉利海峡隧道 · 海底半米握手", W * 0.5, 326);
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
