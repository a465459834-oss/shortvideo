#!/usr/bin/env python3
"""
Generate 26 upgraded V5 tactical map & subsea engineering cutaway scenes for s02_ep02_project_mohole (~3 min documentary).
  - Full geographical context around Guadalupe Island (Baja coast, San Diego port, 240km ruler, bathymetric contours)
  - Rich subsea engineering cutaways (30km vs 5-10km Moho, CUSS I + 3,600m pipe, 4-thruster DP, sonar array, Miocene/Basalt 13m core)
  - Washington D.C. satellite + 60x budget explosion + tilted crimson stamp '1966 · 国会断供'
  - Single non-wrapping golden comet arc (18% top safety clamp + dual-layer Red/Gold Ping) from Guadalupe -> Atlantic Ocean (1968 Glomar Challenger)
"""
from pathlib import Path

EP_DIR = Path(__file__).resolve().parent
CHAPTERS_JS = '["01 地幔赌局", "02 悬空下钻", "03 深海取芯", "04 预算崩盘", "05 遗产坐标"]'

SHARED_HELPERS = r"""
      const KOLA = [30.61, 69.396];
      const GUA  = [-118.28, 28.88];
      const SD   = [-117.16, 32.72];
      const BAJA = [-115.72, 29.95];
      const DC   = [-77.01, 38.89];
      const ATL  = [-48.0, 26.0];
      const GOM  = [-90.0, 26.5];
      const NSEA = [2.5, 58.0];
      const SANT = [-42.5, -25.0];

      // 56+ dense global DSDP drilling coordinates across Pacific, Atlantic & Indian Oceans
      const DSDP_DOTS = [
        [-118,28],[-125,35],[-140,42],[-155,22],[-165,12],[-148,-8],[-132,-18],[-115,-12],[-102,8],[-95,14],
        [-138,16],[-160,34],[-175,-20],[170,-15],[158,10],[148,25],[142,35],[162,40],[175,45],[-168,50],
        [-92,25],[-86,23],[-76,28],[-68,32],[-60,38],[-50,44],[-40,52],[-32,45],[-28,36],[-35,28],
        [-45,22],[-52,14],[-42,6],[-34,-4],[-30,-14],[-36,-24],[-42,-32],[-25,-36],[-14,-28],[-12,-12],
        [-18,2],[-22,16],[-20,28],[-14,40],[-24,58],[-10,48],[-38,12],[-48,30],[-58,20],[-44,-18],
        [52,12],[62,18],[68,8],[58,-6],[72,-12],[82,-18],[92,-8],[86,4],[76,-28],[60,-32],[46,-22],[98,-24]
      ];

      function drawBajaSpatialRef(ctx, map, kit, t, showRoute) {
        const pG = map.project(GUA);
        const pSD = map.project(SD);
        const pB = map.project(BAJA);

        ctx.save();
        const contours = [
          { r: 58, lbl: "-1000m", a: 0.34 },
          { r: 102, lbl: "-2500m", a: 0.26 },
          { r: 148, lbl: "-3600m", a: 0.22 },
        ];
        contours.forEach((c, i) => {
          ctx.strokeStyle = `rgba(56, 189, 248, ${c.a})`;
          ctx.lineWidth = 1.4;
          ctx.setLineDash([6, 5]);
          ctx.beginPath();
          ctx.ellipse(pG.x, pG.y, c.r * 1.25, c.r * 0.85, -0.35, 0, Math.PI * 2);
          ctx.stroke();
          ctx.setLineDash([]);
          ctx.font = `700 13px 'Consolas', monospace`;
          ctx.fillStyle = "rgba(56, 189, 248, 0.72)";
          ctx.fillText(c.lbl, pG.x - c.r * 1.18, pG.y + 18 + i * 14);
        });

        ctx.font = `700 13px 'Consolas', monospace`;
        ctx.fillStyle = "rgba(148, 163, 184, 0.72)";
        ctx.fillText("32°N", 16, 108);
        ctx.fillText("30°N", 16, 278);
        ctx.fillText("28°N", 16, 448);
        ctx.fillText("118°W", 360, 586);
        ctx.fillText("116°W", 640, 586);

        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 2;
        ctx.setLineDash([5, 4]);
        ctx.beginPath(); ctx.moveTo(pB.x, pB.y); ctx.lineTo(pG.x, pG.y); ctx.stroke();
        ctx.setLineDash([]);
        ctx.fillStyle = COLORS.cyan;
        ctx.beginPath(); ctx.arc(pB.x, pB.y, 4, 0, Math.PI * 2); ctx.fill();
        const mx = (pB.x + pG.x) * 0.5, my = (pB.y + pG.y) * 0.5;
        kit.drawPill(mx + 12, my - 22, "距半岛 240 km", COLORS.cyan, 0.92);

        ctx.fillStyle = COLORS.gold;
        ctx.beginPath(); ctx.arc(pSD.x, pSD.y, 5, 0, Math.PI * 2); ctx.fill();
        kit.drawPill(pSD.x + 76, pSD.y - 8, "圣迭戈港", COLORS.gold, 0.92);
        if (showRoute) {
          const u = EASE.power2Out(clamp(t / 2.6, 0, 1));
          const sx = lerp(pSD.x, pG.x, u), sy = lerp(pSD.y, pG.y, u);
          ctx.strokeStyle = COLORS.gold;
          ctx.lineWidth = 2.6;
          ctx.setLineDash([8, 6]);
          ctx.beginPath(); ctx.moveTo(pSD.x, pSD.y); ctx.lineTo(sx, sy); ctx.stroke();
          ctx.setLineDash([]);
          ctx.fillStyle = COLORS.ink;
          ctx.beginPath(); ctx.arc(sx, sy, 6, 0, Math.PI * 2); ctx.fill();
        }
        ctx.restore();
      }

      function drawTiltedStamp(ctx, x, y, text, prog) {
        if (prog <= 0.01) return;
        const sc = lerp(1.42, 1.0, EASE.backOut(clamp(prog, 0, 1), 1.4));
        ctx.save();
        ctx.globalAlpha = clamp(prog * 2.5, 0, 1);
        ctx.translate(x, y);
        ctx.rotate(-0.16);
        ctx.scale(sc, sc);
        ctx.font = `900 34px 'Microsoft YaHei', sans-serif`;
        const tw = ctx.measureText(text).width;
        const bw = tw + 44, bh = 62;
        ctx.fillStyle = "rgba(127, 29, 29, 0.88)";
        ctx.fillRect(-bw * 0.5, -bh * 0.5, bw, bh);
        ctx.strokeStyle = "#FF3B30";
        ctx.lineWidth = 3.2;
        ctx.strokeRect(-bw * 0.5, -bh * 0.5, bw, bh);
        ctx.fillStyle = "#FFFFFF";
        ctx.textAlign = "center";
        ctx.textBaseline = "middle";
        ctx.fillText(text, 0, 1);
        ctx.restore();
      }
"""

SCENES = [
    # S01: Opening Hook 183m
    ("S01", 0, "莫霍计划 · 28.88°N 118.28°W", "zoomIn",
     "[{ center: [-116.8, 30.4], zoom: 5.5, pitch: 40, bearing: -8 }]",
     """
     drawBajaSpatialRef(ctx, map, kit, t, false);
     const pG = map.project(GUA);
     kit.drawPulse(pG.x, pG.y, t, COLORS.red, 1, 56);
     const cnt = Math.round(lerp(0, 183, EASE.power2Out(clamp(t / 2.2, 0, 1))));
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "1961 // PROJECT MOHOLE", hero: String(cnt), unit: "米", label: "耗时六年未穿地壳", accent: COLORS.red, progress: clamp(t / 0.45, 0, 1) });
     if (t >= 3.2) drawTiltedStamp(ctx, 700, 420, "未穿透地壳", clamp((t - 3.2) / 0.35, 0, 1));
     """),

    # S02: Link to EP01 Kola 12km
    ("S02", 0, "前情回顾 · 科拉半岛 12 公里", "zoomOut",
     "[{ center: [30.61, 69.396], zoom: 6.4, pitch: 40, bearing: -12 }]",
     """
     const pK = map.project(KOLA);
     kit.drawPulse(pK.x, pK.y, t, COLORS.gold, 1, 60);
     kit.drawPill(pK.x, pK.y + 46, "科拉 SG-3 · 12.26 km", COLORS.gold, clamp(t / 0.45, 0, 1));
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "EP.01 // KOLA LIMIT", hero: "1 / 3", label: "陆地深钻步履维艰", accent: COLORS.gold, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S03: 1957 Walter Munk at Scripps
    ("S03", 0, "斯克里普斯海洋研究所 · 1957", "panRight",
     "[{ center: [-117.25, 32.86], zoom: 8.4, pitch: 42, bearing: -12 }]",
     """
     const pt = map.project([-117.25, 32.86]);
     kit.drawPulse(pt.x, pt.y, t, COLORS.gold, 1, 54);
     kit.drawPill(pt.x, pt.y - 54, "斯克里普斯海洋研究所", COLORS.gold, clamp(t / 0.5, 0, 1));
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "1957.03 // WALTER MUNK", hero: "1957", unit: "年", label: "蒙克提出海底打孔", accent: COLORS.gold, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S04: Continental 30km vs Oceanic 5-10km Geological Cross-Section
    ("S04", 0, "大陆地壳 vs 大洋地壳剖面", "panLeft",
     "[{ center: [-116.5, 30.0], zoom: 5.8, pitch: 38, bearing: -6 }]",
     """
     ctx.save();
     ctx.fillStyle = "rgba(8, 13, 24, 0.74)";
     ctx.fillRect(0, 0, 1080, 608);
     const prog = EASE.power3Out(clamp(t / 1.4, 0, 1));
     const mg = ctx.createLinearGradient(0, 360, 0, 580);
     mg.addColorStop(0, "rgba(255, 59, 48, 0.06)");
     mg.addColorStop(1, `rgba(255, 59, 48, ${0.26 + 0.08 * Math.sin(t * 3.2)})`);
     ctx.fillStyle = mg; ctx.fillRect(0, 340, 1080, 268);

     ctx.fillStyle = "rgba(148, 163, 184, 0.30)";
     ctx.beginPath();
     ctx.moveTo(40, 155); ctx.lineTo(140, 125); ctx.lineTo(290, 145); ctx.lineTo(440, 175);
     ctx.lineTo(540, 255); ctx.lineTo(920, 255);
     ctx.lineTo(920, 330); ctx.lineTo(520, 330); ctx.lineTo(410, 470); ctx.lineTo(40, 470);
     ctx.closePath(); ctx.fill();
     ctx.strokeStyle = "rgba(203, 213, 225, 0.75)"; ctx.lineWidth = 2; ctx.stroke();

     ctx.fillStyle = "rgba(56, 189, 248, 0.28)";
     ctx.beginPath();
     ctx.moveTo(440, 175); ctx.lineTo(920, 175); ctx.lineTo(920, 255); ctx.lineTo(540, 255);
     ctx.closePath(); ctx.fill();
     ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2.2;
     ctx.beginPath();
     for (let x = 440; x <= 920; x += 12) {
       const wy = 175 + Math.sin(x * 0.04 + t * 4.5) * 3;
       x === 440 ? ctx.moveTo(x, wy) : ctx.lineTo(x, wy);
     }
     ctx.stroke();

     ctx.strokeStyle = COLORS.red; ctx.lineWidth = 3.8;
     ctx.beginPath();
     ctx.moveTo(40, 470); ctx.lineTo(410, 470); ctx.lineTo(520, 330); ctx.lineTo(lerp(520, 920, prog), 330);
     ctx.stroke();

     ctx.font = `700 22px 'Microsoft YaHei', sans-serif`;
     ctx.fillStyle = COLORS.ink; ctx.fillText("大陆地壳 · 厚 30 公里", 86, 290);
     ctx.fillStyle = COLORS.oceanBlue; ctx.fillText("太平洋海水层", 650, 210);
     ctx.fillStyle = COLORS.gold; ctx.fillText("大洋地壳 · 仅 5-10 公里", 590, 286);
     ctx.fillStyle = COLORS.red; ctx.fillText("莫霍面（上地幔边界）", 590, 362);

     const dy = lerp(175, 330, EASE.power2InOut(clamp((t - 0.6) / 1.8, 0, 1)));
     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
     ctx.setLineDash([6, 4]);
     ctx.beginPath(); ctx.moveTo(760, 175); ctx.lineTo(760, dy); ctx.stroke();
     ctx.setLineDash([]);
     ctx.restore();
     kit.drawHudCard({ side: "left", y: 36, eyebrow: "MOHO BOUNDARY", hero: "5-10", unit: "公里", label: "洋壳比陆壳薄数倍", accent: COLORS.gold, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S05: Fatal Price — Unanchored Open Ocean (clean centered label, ZERO stray '0 km' collision!)
    ("S05", 0, "深海捷径的致命代价 · 无法抛锚", "zoomIn",
     "[{ center: [-126.0, 27.0], zoom: 5.0, pitch: 40, bearing: -10 }]",
     """
     const pCenter = map.project([-126.0, 27.0]);
     kit.drawPulse(pCenter.x, pCenter.y, t, COLORS.red, 1, 64);
     kit.drawPill(pCenter.x, pCenter.y - 54, "无锚深海 · 悬空作业", COLORS.red, clamp(t / 0.5, 0, 1));
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "SHORTCUT PRICE", hero: "-2 / 3", label: "路程缩短但无法抛锚", accent: COLORS.red, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S06: Guadalupe Island Target Lock
    ("S06", 1, "墨西哥瓜达卢佩岛外海 · 240km", "zoomIn",
     "[{ center: [-116.8, 30.3], zoom: 5.7, pitch: 40, bearing: -10 }]",
     """
     drawBajaSpatialRef(ctx, map, kit, t, false);
     const pG = map.project(GUA);
     kit.drawPulse(pG.x, pG.y, t, COLORS.cyan, 1, 58);
     kit.drawPill(pG.x - 10, pG.y + 44, "瓜达卢佩岛外海", COLORS.cyan, clamp(t / 0.4, 0, 1));
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "28.88°N // 118.28°W", hero: "240", unit: "公里", label: "距半岛极薄洋壳区", accent: COLORS.cyan, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S07: 1958 AMSOC & $15,000 Seed Grant
    ("S07", 1, "1958 · 美国杂项学会首笔拨款", "panRight",
     "[{ center: [-77.04, 38.89], zoom: 10.6, pitch: 40, bearing: 6 }]",
     """
     const pDC = map.project(DC);
     kit.drawPulse(pDC.x, pDC.y, t, COLORS.gold, 1, 54);
     kit.drawPill(pDC.x, pDC.y - 52, "美国国家科学基金会", COLORS.gold, clamp(t / 0.45, 0, 1));
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "1958.06 // SEED GRANT", hero: "$1.5万", label: "首笔可行性研究拨款", accent: COLORS.gold, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S08: 1961 CUSS I Sailing from San Diego
    ("S08", 1, "1961 · 库斯一号从圣迭戈启航", "panLeft",
     "[{ center: [-116.9, 30.6], zoom: 5.9, pitch: 40, bearing: -8 }]",
     """
     drawBajaSpatialRef(ctx, map, kit, t, true);
     const pG = map.project(GUA);
     kit.drawPulse(pG.x, pG.y, t, COLORS.gold, 0.95, 50);
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "1961.03 // CUSS I", hero: "库斯一号", label: "四油企改装无锚驳船", accent: COLORS.gold, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S09: 3,600m Suspended Steel Drill Pipe = 12 Eiffel Towers
    ("S09", 1, "3,600 米深海垂直工程剖面", "zoomIn",
     "[{ center: [-116.8, 30.2], zoom: 5.8, pitch: 38, bearing: -8 }]",
     """
     ctx.save();
     const bg = ctx.createLinearGradient(0, 0, 0, 608);
     bg.addColorStop(0, "rgba(7, 18, 34, 0.80)");
     bg.addColorStop(0.78, "rgba(5, 12, 26, 0.88)");
     bg.addColorStop(1, "rgba(18, 16, 14, 0.94)");
     ctx.fillStyle = bg; ctx.fillRect(0, 0, 1080, 608);

     const surfY = 118, bedY = 486;
     ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2.6;
     ctx.beginPath();
     for (let x = 0; x <= 1080; x += 12) {
       const wy = surfY + Math.sin(x * 0.03 + t * 5.0) * 4;
       x === 0 ? ctx.moveTo(x, wy) : ctx.lineTo(x, wy);
     }
     ctx.stroke();

     const shipX = 540, sway = Math.sin(t * 3.2) * 4;
     ctx.save();
     ctx.translate(shipX + sway, surfY);
     ctx.fillStyle = "#1E293B"; ctx.strokeStyle = COLORS.ink; ctx.lineWidth = 2;
     ctx.beginPath(); ctx.moveTo(-64, -14); ctx.lineTo(68, -14); ctx.lineTo(54, 4); ctx.lineTo(-56, 4); ctx.closePath();
     ctx.fill(); ctx.stroke();
     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2.2;
     ctx.beginPath(); ctx.moveTo(-12, -14); ctx.lineTo(-4, -64); ctx.lineTo(4, -64); ctx.lineTo(12, -14); ctx.stroke();
     ctx.beginPath(); ctx.moveTo(-8, -38); ctx.lineTo(8, -38); ctx.stroke();
     ctx.restore();

     const pipeProg = EASE.power2Out(clamp(t / 1.8, 0, 1));
     const endY = lerp(surfY + 4, bedY + 26, pipeProg);
     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3.2;
     ctx.beginPath();
     ctx.moveTo(shipX + sway, surfY + 4);
     ctx.quadraticCurveTo(shipX + 18 * Math.sin(t * 2.8), (surfY + endY) * 0.5, shipX, endY);
     ctx.stroke();

     const drift = (t * 42) % 44;
     ctx.strokeStyle = "rgba(56, 189, 248, 0.55)"; ctx.lineWidth = 2;
     [190, 270, 350, 420].forEach((cy, idx) => {
       const ax = 360 + ((drift + idx * 17) % 44);
       ctx.beginPath(); ctx.moveTo(ax, cy); ctx.lineTo(ax + 56, cy);
       ctx.lineTo(ax + 48, cy - 5); ctx.moveTo(ax + 56, cy); ctx.lineTo(ax + 48, cy + 5);
       ctx.stroke();
     });

     ctx.fillStyle = "rgba(120, 113, 108, 0.35)"; ctx.fillRect(0, bedY, 1080, 122);
     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2;
     ctx.beginPath(); ctx.moveTo(0, bedY); ctx.lineTo(1080, bedY); ctx.stroke();

     const rx = 690;
     ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 1.6;
     ctx.beginPath(); ctx.moveTo(rx, surfY); ctx.lineTo(rx, bedY); ctx.stroke();
     const towerH = (bedY - surfY) / 12;
     for (let i = 0; i < 12; i++) {
       const ty0 = surfY + i * towerH;
       ctx.strokeStyle = i % 2 === 0 ? "rgba(0,229,168,0.85)" : "rgba(56,189,248,0.75)";
       ctx.lineWidth = 1.4;
       ctx.beginPath();
       ctx.moveTo(rx + 18, ty0 + towerH - 2); ctx.lineTo(rx + 26, ty0 + 3); ctx.lineTo(rx + 34, ty0 + towerH - 2);
       ctx.stroke();
     }
     ctx.font = `700 22px 'Microsoft YaHei', sans-serif`;
     ctx.fillStyle = COLORS.cyan; ctx.fillText("百层高楼头发丝穿针", rx + 46, 286);
     ctx.font = `700 18px 'Microsoft YaHei', sans-serif`;
     ctx.fillStyle = COLORS.muted; ctx.fillText("3,600 米全悬空细钢杆", rx + 46, 318);
     ctx.restore();

     const curW = Math.round(lerp(0, 3600, EASE.power2Out(clamp(t / 1.8, 0, 1))));
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "SUSPENDED DRILL PIPE", hero: curW.toLocaleString("en-US"), unit: "米", label: "深海悬空极易折断", accent: COLORS.cyan, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S10: 4-Way Vector Thrusters Dynamic Positioning
    ("S10", 1, "CUSS I 四向矢量推进器动力定位", "panRight",
     "[{ center: [-116.9, 30.2], zoom: 6.0, pitch: 38, bearing: -8 }]",
     """
     ctx.save();
     ctx.fillStyle = "rgba(8, 15, 28, 0.72)";
     ctx.fillRect(0, 0, 1080, 608);
     const cx = 630, cy = 304;
     [68, 122, 176].forEach((r) => {
       ctx.strokeStyle = "rgba(0, 229, 168, 0.30)"; ctx.lineWidth = 1.5; ctx.setLineDash([6, 6]);
       ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke();
     });
     ctx.setLineDash([]);

     const flow = (t * 52) % 60;
     ctx.strokeStyle = "rgba(56, 189, 248, 0.35)"; ctx.lineWidth = 2;
     for (let row = -2; row <= 2; row++) {
       const wy = cy + row * 78;
       for (let k = 0; k < 3; k++) {
         const wx = 390 + ((flow + k * 140) % 420);
         ctx.beginPath(); ctx.moveTo(wx, wy); ctx.lineTo(wx + 50, wy); ctx.stroke();
       }
     }

     const swX = Math.sin(t * 2.6) * 4, swY = Math.cos(t * 2.1) * 3;
     ctx.translate(cx + swX, cy + swY);
     ctx.fillStyle = "rgba(15, 23, 42, 0.94)"; ctx.strokeStyle = COLORS.ink; ctx.lineWidth = 2.6;
     ctx.beginPath(); ctx.moveTo(-98, -28); ctx.lineTo(78, -28); ctx.lineTo(112, 0); ctx.lineTo(78, 28); ctx.lineTo(-98, 28); ctx.closePath();
     ctx.fill(); ctx.stroke();
     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2; ctx.strokeRect(-16, -16, 32, 32);
     ctx.fillStyle = COLORS.gold; ctx.beginPath(); ctx.arc(0, 0, 5, 0, Math.PI * 2); ctx.fill();

     const thrusters = [[-76,-34,-34,-34],[58,-34,34,-34],[-76,34,-34,34],[58,34,34,34]];
     const jet = 0.72 + 0.28 * Math.sin(t * 9.5);
     thrusters.forEach(([tx, ty, vx, vy], idx) => {
       const ph = (t * 1.4 + idx * 0.25) % 1;
       ctx.strokeStyle = `rgba(56, 189, 248, ${(1 - ph) * 0.85})`; ctx.lineWidth = 2;
       ctx.beginPath(); ctx.arc(tx + vx * 0.4, ty + vy * 0.4, 8 + ph * 28, 0, Math.PI * 2); ctx.stroke();
       ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 3.4;
       ctx.beginPath(); ctx.moveTo(tx, ty); ctx.lineTo(tx + vx * jet, ty + vy * jet); ctx.stroke();
       ctx.fillStyle = COLORS.cyan; ctx.beginPath(); ctx.arc(tx, ty, 5, 0, Math.PI * 2); ctx.fill();
     });
     ctx.restore();
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "4-WAY VECTOR THRUST", hero: "动力定位", label: "四台舷外推进器抗浪", accent: COLORS.oceanBlue, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S11: Sonar Buoy Acoustic Array Locking Coordinates
    ("S11", 1, "海底声呐浮标阵列 · 雷达锁点", "zoomOut",
     "[{ center: [-118.28, 28.88], zoom: 6.8, pitch: 40, bearing: -12 }]",
     """
     ctx.save();
     ctx.fillStyle = "rgba(6, 14, 26, 0.56)";
     ctx.fillRect(0, 0, 1080, 608);
     const cx = 630, cy = 310;
     // Rotating radar sweep beam
     const ang = (t * 1.45) % (Math.PI * 2);
     const g = ctx.createRadialGradient(cx, cy, 8, cx, cy, 210);
     g.addColorStop(0, "rgba(0, 229, 168, 0.24)");
     g.addColorStop(1, "rgba(0, 229, 168, 0.0)");
     ctx.fillStyle = g;
     ctx.beginPath(); ctx.moveTo(cx, cy); ctx.arc(cx, cy, 210, ang - 0.55, ang); ctx.closePath(); ctx.fill();

     // 5 Sonar buoys triangulating center hull
     for (let i = 0; i < 5; i++) {
       const ba = (i / 5) * Math.PI * 2 + 0.3;
       const bx = cx + Math.cos(ba) * 185, by = cy + Math.sin(ba) * 145;
       ctx.strokeStyle = "rgba(0, 229, 168, 0.52)"; ctx.lineWidth = 1.6; ctx.setLineDash([5, 5]);
       ctx.beginPath(); ctx.moveTo(bx, by); ctx.lineTo(cx, cy); ctx.stroke();
       ctx.setLineDash([]);
       kit.drawPulse(bx, by, t + i * 0.4, COLORS.cyan, 0.85, 28);
     }
     kit.drawTargetPing(cx, cy, t, 1, 52);
     ctx.restore();
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "SONAR TRIANGULATION", hero: "坐标锁死", label: "声呐浮标抗洋流定船", accent: COLORS.cyan, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S12: Nobel Laureate John Steinbeck aboard CUSS I
    ("S12", 2, "1961 · 斯坦贝克随船纪实", "zoomOut",
     "[{ center: [-116.8, 30.3], zoom: 6.1, pitch: 40, bearing: -10 }]",
     """
     drawBajaSpatialRef(ctx, map, kit, t, false);
     const pG = map.project(GUA);
     kit.drawPulse(pG.x, pG.y, t, COLORS.gold, 1, 56);
     kit.drawPill(pG.x - 10, pG.y + 44, "《生活》杂志随船记录", COLORS.gold, clamp(t / 0.5, 0, 1));
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "1961 // JOHN STEINBECK", hero: "斯坦贝克", label: "诺奖得主登船见证", accent: COLORS.gold, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S13: 5 Test Boreholes — Deepest 183m
    ("S13", 2, "1961.03-04 · 连钻五孔最深 183m", "panRight",
     "[{ center: [-116.8, 30.2], zoom: 5.8, pitch: 38, bearing: -8 }]",
     """
     ctx.save();
     ctx.fillStyle = "rgba(8, 13, 24, 0.82)";
     ctx.fillRect(0, 0, 1080, 608);
     const bedY = 170;
     ctx.fillStyle = "rgba(56, 189, 248, 0.18)"; ctx.fillRect(410, 0, 540, bedY);
     ctx.fillStyle = "rgba(71, 85, 105, 0.30)"; ctx.fillRect(410, bedY, 540, 438);
     ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 2;
     ctx.beginPath(); ctx.moveTo(410, bedY); ctx.lineTo(950, bedY); ctx.stroke();

     const holes = [
       { x: 480, m: 71,  lbl: "#1 · 71m" },
       { x: 575, m: 110, lbl: "#2 · 110m" },
       { x: 670, m: 145, lbl: "#3 · 145m" },
       { x: 765, m: 162, lbl: "#4 · 162m" },
       { x: 865, m: 183, lbl: "#5 · 183m", hero: true },
     ];
     holes.forEach((h, i) => {
       const p = EASE.power2Out(clamp((t - i * 0.42) / 1.2, 0, 1));
       const len = (h.m / 183) * 320 * p;
       ctx.strokeStyle = h.hero ? COLORS.gold : COLORS.cyan;
       ctx.lineWidth = h.hero ? 6 : 3.5;
       ctx.beginPath(); ctx.moveTo(h.x, bedY); ctx.lineTo(h.x, bedY + len); ctx.stroke();
       if (p > 0.4) {
         ctx.font = `700 17px 'Consolas', monospace`;
         ctx.fillStyle = h.hero ? COLORS.gold : COLORS.ink;
         ctx.fillText(h.lbl, h.x - 36, bedY + len + 24);
       }
     });
     ctx.restore();
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "1961.03 - 04 // 5 HOLES", hero: "183", unit: "米", label: "五孔连钻刷新深海纪录", accent: COLORS.gold, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S14: Miocene Sediment + 13m Basalt Basement Cutaway
    ("S14", 2, "海底地层垂直剖面 · 中新世与玄武岩", "zoomIn",
     "[{ center: [-116.8, 30.2], zoom: 5.8, pitch: 38, bearing: -8 }]",
     """
     ctx.save();
     ctx.fillStyle = "rgba(8, 13, 24, 0.84)"; ctx.fillRect(0, 0, 1080, 608);
     const yWater = 120, yMio = 370, yBasEnd = 540;
     ctx.fillStyle = "rgba(56, 189, 248, 0.20)"; ctx.fillRect(420, 0, 504, yWater);
     ctx.fillStyle = "rgba(100, 116, 139, 0.28)"; ctx.fillRect(420, yWater, 504, yMio - yWater);
     ctx.strokeStyle = "rgba(148, 163, 184, 0.22)"; ctx.lineWidth = 1;
     for (let sy = yWater + 22; sy < yMio; sy += 24) {
       ctx.beginPath(); ctx.moveTo(420, sy); ctx.lineTo(924, sy); ctx.stroke();
     }
     ctx.fillStyle = "rgba(24, 24, 27, 0.92)"; ctx.fillRect(420, yMio, 504, yBasEnd - yMio);
     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2.4;
     ctx.beginPath(); ctx.moveTo(420, yMio); ctx.lineTo(924, yMio); ctx.stroke();

     ctx.font = `700 20px 'Microsoft YaHei', sans-serif`;
     ctx.fillStyle = COLORS.oceanBlue; ctx.fillText("深海海水层（3,600m）", 440, 68);
     ctx.fillStyle = COLORS.ink;       ctx.fillText("中新世沉积物（约 170m）", 440, 210);
     ctx.fillStyle = COLORS.gold;      ctx.fillText("洋壳玄武岩基底（13m）", 440, 424);

     const drillP = EASE.power2Out(clamp(t / 2.2, 0, 1));
     const tipY = lerp(yWater, yMio + 72, drillP);
     const bx = 760;
     ctx.strokeStyle = COLORS.ink; ctx.lineWidth = 10;
     ctx.beginPath(); ctx.moveTo(bx, 0); ctx.lineTo(bx, tipY); ctx.stroke();
     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
     ctx.beginPath(); ctx.moveTo(bx, 0); ctx.lineTo(bx, tipY); ctx.stroke();

     ctx.fillStyle = COLORS.gold;
     ctx.beginPath(); ctx.moveTo(bx - 12, tipY - 6); ctx.lineTo(bx + 12, tipY - 6); ctx.lineTo(bx, tipY + 14); ctx.closePath(); ctx.fill();
     if (tipY >= yMio - 6) {
       const sp = 0.5 + 0.5 * Math.sin(t * 24);
       ctx.strokeStyle = `rgba(255, 184, 0, ${sp})`; ctx.lineWidth = 2;
       ctx.beginPath(); ctx.arc(bx, tipY + 6, 16 + sp * 10, 0, Math.PI * 2); ctx.stroke();
     }
     ctx.restore();
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "BASALT BREAKTHROUGH", hero: "13", unit: "米", label: "切出洋壳玄武岩岩芯", accent: COLORS.gold, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S15: 13m Basalt Core Extraction Close-Up
    ("S15", 2, "无锚浮船深海取芯历史性突破", "panLeft",
     "[{ center: [-116.8, 30.2], zoom: 5.8, pitch: 38, bearing: -8 }]",
     """
     ctx.save();
     ctx.fillStyle = "rgba(8, 13, 24, 0.84)"; ctx.fillRect(0, 0, 1080, 608);
     const bx = 640, topY = 72, botY = 510;
     ctx.strokeStyle = "rgba(203, 213, 225, 0.72)"; ctx.lineWidth = 3;
     ctx.strokeRect(bx - 38, topY, 76, botY - topY);

     const liftP = EASE.power2InOut(clamp(t / 2.6, 0, 1));
     const coreH = 156;
     const coreY = lerp(botY - coreH - 12, topY + 74, liftP);
     const cg = ctx.createLinearGradient(bx - 24, coreY, bx + 24, coreY + coreH);
     cg.addColorStop(0, "#334155"); cg.addColorStop(0.5, "#1E293B"); cg.addColorStop(1, "#0F172A");
     ctx.fillStyle = cg; ctx.fillRect(bx - 24, coreY, 48, coreH);
     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2.6;
     ctx.strokeRect(bx - 24, coreY, 48, coreH);

     const arrOff = (t * 48) % 36;
     ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 2.4;
     for (let i = 0; i < 3; i++) {
       const ay = coreY - 18 - ((arrOff + i * 24) % 72);
       if (ay > topY + 8) {
         ctx.beginPath(); ctx.moveTo(bx - 12, ay + 8); ctx.lineTo(bx, ay); ctx.lineTo(bx + 12, ay + 8); ctx.stroke();
       }
     }

     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 1.8;
     ctx.beginPath(); ctx.moveTo(bx + 54, coreY); ctx.lineTo(bx + 68, coreY); ctx.lineTo(bx + 68, coreY + coreH); ctx.lineTo(bx + 54, coreY + coreH); ctx.stroke();
     ctx.font = `700 24px 'Microsoft YaHei', sans-serif`;
     ctx.fillStyle = COLORS.gold; ctx.fillText("深海无锚精准取芯", bx + 82, coreY + coreH * 0.5 - 10);
     ctx.font = `700 18px 'Microsoft YaHei', sans-serif`;
     ctx.fillStyle = COLORS.cyan; ctx.fillText("首次验证技术可行", bx + 82, coreY + coreH * 0.5 + 22);
     ctx.restore();
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "CORE EXTRACTION // 1961", hero: "首次", label: "无锚浮船深海取样", accent: COLORS.cyan, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S16: JFK Telegram & Phase II Ambition
    ("S16", 2, "1961 · 肯尼迪贺电与二期野心", "zoomIn",
     "[{ center: [-77.036, 38.897], zoom: 11.4, pitch: 42, bearing: 10 }]",
     """
     const pWH = map.project([-77.036, 38.897]);
     kit.drawPulse(pWH.x, pWH.y, t, COLORS.gold, 1, 58);
     kit.drawPill(pWH.x, pWH.y - 52, "白宫贺电 · 二期立项", COLORS.gold, clamp(t / 0.45, 0, 1));
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "1961 // WHITE HOUSE", hero: "PHASE II", label: "正式冲刺莫霍面", accent: COLORS.gold, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S17: Budget Explosion Multiplier ($1.5M -> $15M -> $43M -> $127M, ×84倍!) on pure deep-ocean cold-blue basemap
    ("S17", 3, "预算暴涨 ×84 倍（$1.5M → $127M）", "zoomIn",
     "[{ center: [-128.0, 26.0], zoom: 5.2, pitch: 36, bearing: -6 }]",
     """
     ctx.save();
     // Pure deep-ocean cold-blue 55% dark vignette overlay (unified deep-sea visual tone!)
     ctx.fillStyle = "rgba(5, 14, 30, 0.55)";
     ctx.fillRect(0, 0, 1080, 608);

     const bars = [
       { x: 430, val: "$1.5M", sub: "初始预算", h: 18,  col: COLORS.cyan, t0: 0.15, yLift: 20 },
       { x: 555, val: "$15M",  sub: "一期追加", h: 72,  col: COLORS.gold, t0: 0.90, yLift: 12 },
       { x: 680, val: "$43M",  sub: "平台改型", h: 168, col: "#FF8A00",   t0: 1.70, yLift: 12 },
       { x: 805, val: "$127M", sub: "最终估算", h: 356, col: COLORS.red,  t0: 2.50, yLift: 12 },
     ];
     const baseY = 486;
     ctx.strokeStyle = "rgba(248, 250, 252, 0.28)"; ctx.lineWidth = 1.6;
     ctx.beginPath(); ctx.moveTo(400, baseY); ctx.lineTo(940, baseY); ctx.stroke();

     const tops = [];
     bars.forEach((b) => {
       const p = EASE.power3Out(clamp((t - b.t0) / 0.85, 0, 1));
       const bh = b.h * p;
       const by = baseY - bh;
       tops.push([b.x + 36, by, p]);
       ctx.fillStyle = b.col;
       ctx.globalAlpha = 0.88;
       ctx.fillRect(b.x, by, 72, bh);
       ctx.globalAlpha = 1;
       ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 1.2;
       ctx.strokeRect(b.x, by, 72, bh);

       if (p > 0.15) {
         ctx.font = `800 22px 'Consolas', monospace`;
         ctx.fillStyle = b.col; ctx.textAlign = "center";
         ctx.fillText(b.val, b.x + 36, by - b.yLift);
         ctx.font = `700 16px 'Microsoft YaHei', sans-serif`;
         ctx.fillStyle = COLORS.ink;
         ctx.fillText(b.sub, b.x + 36, baseY + 26);
       }
     });
     ctx.textAlign = "left";

     ctx.strokeStyle = COLORS.red; ctx.lineWidth = 3.2;
     ctx.beginPath();
     tops.forEach(([tx, ty, p], i) => { if (p > 0.1) i === 0 ? ctx.moveTo(tx, ty) : ctx.lineTo(tx, ty); });
     ctx.stroke();

     if (t >= 3.2) {
       drawTiltedStamp(ctx, 645, 195, "预算暴涨 ×84倍", clamp((t - 3.2) / 0.35, 0, 1));
     }
     ctx.restore();
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "BUDGET SURGE // ×84", hero: "$1.27亿", label: "从150万美元狂飙失控", accent: COLORS.red, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S18: Giant 6-Pontoon Semi-Submersible Rig Engineering Blueprint on pure deep-ocean cold-blue basemap + leader lines + full-wrap card
    ("S18", 3, "六浮筒巨型半潜平台工程参数", "panLeft",
     "[{ center: [-128.0, 26.0], zoom: 5.2, pitch: 36, bearing: -4 }]",
     """
     ctx.save();
     // Pure deep-ocean cold-blue 55% dark vignette overlay (ZERO land coastline!)
     ctx.fillStyle = "rgba(5, 14, 30, 0.55)"; ctx.fillRect(0, 0, 1080, 608);
     const cx = 655, cy = 344;
     const p = EASE.power3Out(clamp(t / 1.6, 0, 1));
     const zoom = lerp(0.96, 1.07, EASE.power2InOut(clamp(t / 6.8, 0, 1)));

     // Blueprint grid
     ctx.strokeStyle = "rgba(56, 189, 248, 0.14)"; ctx.lineWidth = 1;
     for (let x = 380; x <= 970; x += 36) { ctx.beginPath(); ctx.moveTo(x, 40); ctx.lineTo(x, 550); ctx.stroke(); }
     for (let y = 40; y <= 550; y += 36) { ctx.beginPath(); ctx.moveTo(380, y); ctx.lineTo(970, y); ctx.stroke(); }

     ctx.save();
     ctx.translate(cx, cy); ctx.scale(zoom, zoom); ctx.translate(-cx, -cy);

     // Animated ocean waterline
     ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2.2;
     ctx.beginPath();
     for (let x = 380; x <= 970; x += 14) {
       const wy = cy + 36 + Math.sin(x * 0.03 + t * 4.0) * 3.5;
       x === 380 ? ctx.moveTo(x, wy) : ctx.lineTo(x, wy);
     }
     ctx.stroke();

     // Twin giant lower hulls
     ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 2.8;
     ctx.fillStyle = "rgba(0, 229, 168, 0.14)";
     ctx.fillRect(cx - 210, cy + 72, 420 * p, 32);
     ctx.strokeRect(cx - 210, cy + 72, 420 * p, 32);

     // 6 Vertical Pontoon Columns (3 front + 3 back)
     [-165, 0, 165].forEach((ox) => {
       ctx.fillStyle = "rgba(56, 189, 248, 0.24)";
       ctx.fillRect(cx + ox - 20, cy - 42, 40, 114 * p);
       ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 2.2;
       ctx.strokeRect(cx + ox - 20, cy - 42, 40, 114 * p);
       ctx.strokeStyle = "rgba(56, 189, 248, 0.48)";
       ctx.strokeRect(cx + ox - 10, cy - 52, 40, 114 * p);
     });

     // Upper Main Working Deck
     ctx.fillStyle = "rgba(15, 23, 42, 0.88)";
     ctx.fillRect(cx - 195, cy - 72, 390 * p, 32);
     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2.6;
     ctx.strokeRect(cx - 195, cy - 72, 390 * p, 32);

     // Tall Lattice Derrick Tower
     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2.6;
     ctx.beginPath();
     ctx.moveTo(cx - 32, cy - 72); ctx.lineTo(cx - 12, cy - 235 * p);
     ctx.lineTo(cx + 12, cy - 235 * p); ctx.lineTo(cx + 32, cy - 72);
     ctx.stroke();
     for (let lv = 1; lv <= 5; lv++) {
       const ly = lerp(cy - 72, cy - 235 * p, lv / 5);
       const hw = lerp(32, 12, lv / 5);
       ctx.beginPath(); ctx.moveTo(cx - hw, ly); ctx.lineTo(cx + hw, ly); ctx.stroke();
     }
     ctx.restore();

     // Thin Engineering Leader Lines for floating spec pills!
     const aL1 = clamp((t - 0.5) / 0.4, 0, 1);
     if (aL1 > 0.05) {
       ctx.save(); ctx.globalAlpha = aL1;
       ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 1.6; ctx.setLineDash([5, 4]);
       ctx.beginPath(); ctx.moveTo(490, 96); ctx.lineTo(490, 320); ctx.stroke();
       ctx.setLineDash([]);
       ctx.fillStyle = COLORS.cyan; ctx.beginPath(); ctx.arc(490, 320, 4.5, 0, Math.PI * 2); ctx.fill();
       ctx.restore();
       kit.drawPill(490, 74, "6浮筒半潜式结构", COLORS.cyan, aL1);
     }

     const aL2 = clamp((t - 1.2) / 0.4, 0, 1);
     if (aL2 > 0.05) {
       ctx.save(); ctx.globalAlpha = aL2;
       ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 1.6; ctx.setLineDash([5, 4]);
       ctx.beginPath(); ctx.moveTo(790, 96); ctx.lineTo(790, 272); ctx.stroke();
       ctx.setLineDash([]);
       ctx.fillStyle = COLORS.gold; ctx.beginPath(); ctx.arc(790, 272, 4.5, 0, Math.PI * 2); ctx.fill();
       ctx.restore();
       kit.drawPill(790, 74, "排水量 > 20,000吨", COLORS.gold, aL2);
     }

     kit.drawPill(655, 518, "工期：1964 → 1968（无限期延误）", COLORS.red, clamp((t - 2.2) / 0.4, 0, 1));

     // Adaptive-height top-left Info Card (100% wraps all 3 lines cleanly inside dark backing!)
     const ca = EASE.power3Out(clamp(t / 0.45, 0, 1));
     ctx.globalAlpha = ca;
     const bx = 36, by = 44, bw = 312, bh = 152;
     ctx.fillStyle = "rgba(8, 14, 28, 0.88)"; ctx.fillRect(bx, by, bw, bh);
     ctx.fillStyle = COLORS.gold; ctx.fillRect(bx, by, 5, bh);
     ctx.strokeStyle = "rgba(248, 250, 252, 0.22)"; ctx.lineWidth = 1.2; ctx.strokeRect(bx, by, bw, bh);
     ctx.textBaseline = "top";
     ctx.font = `700 15px 'Consolas', monospace`; ctx.fillStyle = COLORS.gold;
     ctx.fillText("PROJECT MOHOLE RIG", bx + 18, by + 16);
     ctx.font = `900 44px 'Microsoft YaHei', sans-serif`; ctx.fillStyle = COLORS.ink;
     ctx.fillText(">2万吨", bx + 18, by + 44);
     ctx.font = `700 20px 'Microsoft YaHei', sans-serif`; ctx.fillStyle = COLORS.muted;
     ctx.fillText("六浮筒半潜平台延误", bx + 18, by + 106);
     ctx.restore();
     """),

    # S19: Scientific Route Split Dual Oceanic Crust Cutaway + Crimson Jagged 'SPLIT' Crack
    ("S19", 3, "路线分裂双剖面对比（SPLIT）", "panRight",
     "[{ center: [-128.0, 26.0], zoom: 5.2, pitch: 36, bearing: -4 }]",
     """
     ctx.save();
     ctx.fillStyle = "rgba(7, 12, 24, 0.88)"; ctx.fillRect(0, 0, 1080, 608);

     const p = EASE.power2Out(clamp(t / 1.4, 0, 1));
     const surfY = 128, bedY = 232, mohoY = 472;

     ctx.fillStyle = "rgba(56, 189, 248, 0.20)"; ctx.fillRect(46, surfY, 456, bedY - surfY);
     ctx.fillStyle = "rgba(100, 116, 139, 0.28)"; ctx.fillRect(46, bedY, 456, 108);
     ctx.fillStyle = "rgba(30, 41, 59, 0.60)"; ctx.fillRect(46, bedY + 108, 456, 185);
     ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 2;
     ctx.beginPath(); ctx.moveTo(46, bedY); ctx.lineTo(502, bedY); ctx.stroke();

     [110, 190, 270, 350, 430].forEach((hx, i) => {
       const dp = EASE.power2Out(clamp((t - i * 0.2) / 1.1, 0, 1));
       ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 3.5;
       ctx.beginPath(); ctx.moveTo(hx, surfY); ctx.lineTo(hx, bedY + (42 + (i % 3) * 18) * dp); ctx.stroke();
     });
     kit.drawPill(260, 74, "A派：多点浅孔", COLORS.cyan, 1);
     ctx.font = `700 20px 'Microsoft YaHei', sans-serif`; ctx.fillStyle = COLORS.cyan;
     ctx.fillText("100–500m · 测沉积层研究地球史", 92, 410);

     ctx.fillStyle = "rgba(56, 189, 248, 0.20)"; ctx.fillRect(578, surfY, 456, bedY - surfY);
     ctx.fillStyle = "rgba(100, 116, 139, 0.28)"; ctx.fillRect(578, bedY, 456, 108);
     ctx.fillStyle = "rgba(55, 25, 28, 0.72)"; ctx.fillRect(578, bedY + 108, 456, 185);
     ctx.strokeStyle = COLORS.red; ctx.lineWidth = 2.6; ctx.setLineDash([8, 6]);
     ctx.beginPath(); ctx.moveTo(578, mohoY); ctx.lineTo(1034, mohoY); ctx.stroke();
     ctx.setLineDash([]);

     const deepY = lerp(surfY, mohoY + 24, EASE.power2InOut(clamp((t - 0.6) / 2.0, 0, 1)));
     ctx.strokeStyle = COLORS.red; ctx.lineWidth = 5.5;
     ctx.beginPath(); ctx.moveTo(806, surfY); ctx.lineTo(806, deepY); ctx.stroke();
     ctx.fillStyle = COLORS.gold;
     ctx.beginPath(); ctx.arc(806, deepY, 6, 0, Math.PI * 2); ctx.fill();

     kit.drawPill(810, 74, "B派：单点深井", COLORS.red, 1);
     ctx.font = `700 20px 'Microsoft YaHei', sans-serif`; ctx.fillStyle = COLORS.red;
     ctx.fillText(">6,000m · 强行穿透莫霍面", 650, 410);

     const crackP = EASE.power3Out(clamp((t - 0.3) / 0.8, 0, 1));
     ctx.strokeStyle = COLORS.red; ctx.lineWidth = 4.5;
     ctx.beginPath();
     const pts = [[540, 48], [528, 140], [552, 230], [526, 330], [550, 430], [536, 550]];
     pts.forEach(([x, y], i) => {
       if (i / (pts.length - 1) <= crackP + 0.05) i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
     });
     ctx.stroke();
     kit.drawPill(540, 290, "SPLIT · 彻底撕裂", COLORS.red, crackP);
     ctx.restore();
     """),

    # S20: Capitol Hill Slow Zoom + 1966 Federal Spending Squeeze Comparison (Row 1 = Apollo $59亿, Row 2 = Vietnam $541亿!)
    ("S20", 3, "1966 美国联邦财政挤压对比", "zoomIn",
     "[{ center: [-77.009, 38.89], zoom: 12.0, pitch: 44, bearing: 12 }]",
     """
     const pDC = map.project(DC);
     kit.drawPulse(pDC.x, pDC.y, t, COLORS.red, 1, 56);

     ctx.save();
     const px = 445, py = 86, pw = 590, ph = 396;
     ctx.fillStyle = "rgba(7, 13, 26, 0.88)"; ctx.fillRect(px, py, pw, ph);
     ctx.fillStyle = COLORS.red; ctx.fillRect(px, py, 5, ph);
     ctx.strokeStyle = "rgba(248, 250, 252, 0.22)"; ctx.lineWidth = 1.2; ctx.strokeRect(px, py, pw, ph);

     ctx.font = `800 22px 'Microsoft YaHei', sans-serif`;
     ctx.fillStyle = COLORS.ink; ctx.fillText("1966 美国联邦重大财政支出对比", px + 24, py + 38);

     // Ordered to strictly match narration: 1st Apollo ($59亿/年) -> 2nd Vietnam ($541亿/年) -> 3rd Mohole ($1.27亿)
     const rows = [
       { lbl: "阿波罗登月", val: "$59亿 / 年",  frac: 0.34,  col: COLORS.gold, t0: 0.4 },
       { lbl: "越战军费",   val: "$541亿 / 年", frac: 1.00,  col: COLORS.red,  t0: 1.1 },
       { lbl: "莫霍计划",   val: "$1.27亿（总价）", frac: 0.08, col: COLORS.cyan, t0: 1.9 },
     ];
     rows.forEach((r, idx) => {
       const ry = py + 104 + idx * 96;
       const rp = EASE.power3Out(clamp((t - r.t0) / 0.8, 0, 1));
       ctx.font = `700 21px 'Microsoft YaHei', sans-serif`;
       ctx.fillStyle = COLORS.ink; ctx.fillText(r.lbl, px + 24, ry);
       ctx.font = `800 21px 'Consolas', monospace`;
       ctx.fillStyle = r.col; ctx.textAlign = "right";
       ctx.fillText(r.val, px + pw - 24, ry); ctx.textAlign = "left";
       ctx.fillStyle = "rgba(148, 163, 184, 0.18)"; ctx.fillRect(px + 24, ry + 16, pw - 48, 26);
       ctx.fillStyle = r.col; ctx.fillRect(px + 24, ry + 16, (pw - 48) * r.frac * rp, 26);
     });
     ctx.restore();
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "1966 // FISCAL SQUEEZE", hero: "首个祭旗", label: "天文账单夹击莫霍", accent: COLORS.red, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S21: 1966.08 House Vote Cutoff + TERMINATED Stamp
    ("S21", 3, "1966.08 · 众议院切断全部拨款", "zoomOut",
     "[{ center: [-77.01, 38.89], zoom: 11.4, pitch: 42, bearing: 8 }]",
     """
     const pDC = map.project(DC);
     kit.drawPulse(pDC.x, pDC.y, t, COLORS.red, 1, 62);
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "1966.08 // HOUSE VOTE", hero: "切断拨款", label: "莫霍计划就此烂尾", accent: COLORS.red, progress: clamp(t / 0.45, 0, 1) });
     if (t > 0.4) {
       drawTiltedStamp(ctx, 645, 290, "1966.08 众议院切断拨款", clamp((t - 0.4) / 0.35, 0, 1));
     }
     if (t > 1.2) {
       kit.drawPill(645, 366, "PROJECT MOHOLE // TERMINATED", COLORS.red, clamp((t - 1.2) / 0.4, 0, 1));
     }
     """),

    # S22: Ballard Insight + 1st DP Diffusion Arc -> Gulf of Mexico (>3,000m)
    ("S22", 4, "巴拉德点破技术遗产", "panRight",
     "[{ center: [-62.0, 22.0], zoom: 1.78, pitch: 26, bearing: 0 }]",
     """
     const pG = map.project(GUA);
     const pGOM = map.project(GOM);
     kit.drawPulse(pG.x, pG.y, t, COLORS.gold, 1, 52);
     kit.drawPill(pG.x, pG.y + 42, "瓜达卢佩岛 · 起点", COLORS.gold, 0.95);

     const a1 = EASE.power2InOut(clamp((t - 0.6) / 1.8, 0, 1));
     kit.drawArc(GUA, GOM, a1, { color: COLORS.gold, width: 4.0, lift: 65, topSafeFrac: 0.18 });
     if (a1 > 0.72) {
       const lp = clamp((a1 - 0.72) / 0.28, 0, 1);
       kit.drawTargetPing(pGOM.x, pGOM.y, t, lp, 52);
       kit.drawPill(pGOM.x + 18, pGOM.y + 40, "墨西哥湾（水深 >3,000m）", COLORS.cyan, lp);
     }
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "LEGACY // ROBERT BALLARD", hero: "绝没白花", label: "深海技术真正留存", accent: COLORS.cyan, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S23: 3 Golden DP Diffusion Arcs (Gulf of Mexico, North Sea, Santos Basin Brazil)
    ("S23", 4, "DP 动力定位全球扩散飞线", "zoomOut",
     "[{ center: [-52.0, 18.0], zoom: 1.52, pitch: 24, bearing: 0 }]",
     """
     const pG = map.project(GUA);
     const pGOM = map.project(GOM);
     const pNS = map.project(NSEA);
     const pSA = map.project(SANT);
     kit.drawPulse(pG.x, pG.y, t, COLORS.gold, 1, 48);

     kit.drawArc(GUA, GOM, 1.0, { color: COLORS.gold, width: 3.6, lift: 56, topSafeFrac: 0.18 });
     kit.drawTargetPing(pGOM.x, pGOM.y, t, 0.95, 44);
     kit.drawPill(pGOM.x - 10, pGOM.y - 36, "墨西哥湾（水深 >3,000m）", COLORS.cyan, 0.96);

     const a2 = EASE.power2InOut(clamp((t - 0.4) / 1.8, 0, 1));
     kit.drawArc(GUA, NSEA, a2, { color: COLORS.gold, width: 3.8, lift: 84, topSafeFrac: 0.18 });
     if (a2 > 0.75) {
       const p2 = clamp((a2 - 0.75) * 4, 0, 1);
       kit.drawTargetPing(pNS.x, pNS.y, t + 0.3, p2, 46);
       kit.drawPill(pNS.x - 18, pNS.y + 36, "北海油田", COLORS.gold, p2);
     }

     const a3 = EASE.power2InOut(clamp((t - 1.5) / 1.8, 0, 1));
     kit.drawArc(GUA, SANT, a3, { color: COLORS.gold, width: 3.8, lift: 72, topSafeFrac: 0.18 });
     if (a3 > 0.75) {
       const p3 = clamp((a3 - 0.75) * 4, 0, 1);
       kit.drawTargetPing(pSA.x, pSA.y, t + 0.6, p3, 46);
       kit.drawPill(pSA.x + 12, pSA.y - 36, "巴西桑托斯盆地", COLORS.gold, p3);
     }

     kit.drawPill(540, 548, "DP无锚动力定位 → 全球深水钻井船标配", COLORS.cyan, clamp(t / 0.6, 0, 1));
     """),

    # S24: Global 3-Ocean DSDP Dense Drilling Matrix Awakening (62 Dots!)
    ("S24", 4, "1968 深海钻探计划（DSDP）全球点阵", "zoomOut",
     "[{ center: [-15.0, 12.0], zoom: 1.12, pitch: 18, bearing: 0 }]",
     """
     ctx.save();
     DSDP_DOTS.forEach((ll, idx) => {
       const tOn = (idx / DSDP_DOTS.length) * 3.8;
       if (t >= tOn) {
         const a = EASE.power2Out(clamp((t - tOn) / 0.45, 0, 1));
         const p = map.project(ll);
         const pulse = 0.65 + 0.35 * Math.sin(t * 4.5 + idx);
         ctx.globalAlpha = a * 0.92;
         ctx.fillStyle = idx % 3 === 0 ? COLORS.gold : COLORS.cyan;
         ctx.beginPath(); ctx.arc(p.x, p.y, 4.2 + pulse * 1.6, 0, Math.PI * 2); ctx.fill();
         ctx.strokeStyle = idx % 3 === 0 ? "rgba(255,184,0,0.45)" : "rgba(0,229,168,0.45)";
         ctx.lineWidth = 1.4;
         ctx.beginPath(); ctx.arc(p.x, p.y, 8 + pulse * 4, 0, Math.PI * 2); ctx.stroke();
       }
     });
     ctx.restore();
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "1968 // DSDP REBORN", hero: "DSDP", label: "浅孔派重启全球钻探", accent: COLORS.cyan, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S25: Full Global DSDP Matrix + Properly Enclosed Hard-Core Record Card + Mid-Atlantic Ridge Red Box
    ("S25", 4, "DSDP 15 年全球战绩与大西洋中脊", "zoomIn",
     "[{ center: [-35.0, 16.0], zoom: 1.55, pitch: 22, bearing: 0 }]",
     """
     ctx.save();
     DSDP_DOTS.forEach((ll, idx) => {
       const p = map.project(ll);
       const pulse = 0.6 + 0.4 * Math.sin(t * 4.2 + idx * 0.7);
       ctx.fillStyle = idx % 3 === 0 ? COLORS.gold : COLORS.cyan;
       ctx.beginPath(); ctx.arc(p.x, p.y, 4.2 + pulse * 1.4, 0, Math.PI * 2); ctx.fill();
     });

     const pAtl = map.project(ATL);
     const boxP = EASE.power3Out(clamp((t - 1.2) / 0.7, 0, 1));
     if (boxP > 0.02) {
       ctx.strokeStyle = COLORS.red; ctx.lineWidth = 3.2;
       ctx.strokeRect(pAtl.x - 58, pAtl.y - 72, 116 * boxP, 144 * boxP);
       kit.drawPill(pAtl.x, pAtl.y + 92, "大西洋中脊 · 铁证坐标", COLORS.red, boxP);
     }

     // Right-Side Hard-Core DSDP Record Card (shifted up-left & 100% enclosing all 4 rows cleanly inside dark frame!)
     const cx = 656, cy = 32, cw = 392, ch = 312;
     const ca = EASE.power3Out(clamp(t / 0.55, 0, 1));
     ctx.globalAlpha = ca;
     ctx.fillStyle = "rgba(7, 13, 26, 0.90)"; ctx.fillRect(cx, cy, cw, ch);
     ctx.fillStyle = COLORS.gold; ctx.fillRect(cx, cy, 5, ch);
     ctx.strokeStyle = "rgba(248, 250, 252, 0.24)"; ctx.lineWidth = 1.2; ctx.strokeRect(cx, cy, cw, ch);

     ctx.textBaseline = "top";
     ctx.font = `800 18px 'Consolas', monospace`; ctx.fillStyle = COLORS.cyan;
     ctx.fillText("1968–1983（15年战绩）", cx + 22, cy + 20);

     const stats = [
       { n: "1,092", u: "口深海钻孔", col: COLORS.gold },
       { n: "96.4",  u: "km 累计岩芯", col: COLORS.cyan },
     ];
     stats.forEach((st, i) => {
       const sy = cy + 64 + i * 80;
       ctx.font = `900 42px 'Consolas', monospace`; ctx.fillStyle = st.col;
       ctx.fillText(st.n, cx + 22, sy);
       const nw = ctx.measureText(st.n).width;
       ctx.font = `700 22px 'Microsoft YaHei', sans-serif`; ctx.fillStyle = COLORS.ink;
       ctx.fillText(st.u, cx + 32 + nw, sy + 12);
     });

     // 4th Row Tag cleanly nested INSIDE the dark card container (ZERO floating overflow!)
     const tagY = cy + 240;
     ctx.fillStyle = "rgba(255, 59, 48, 0.18)";
     ctx.fillRect(cx + 22, tagY, cw - 44, 46);
     ctx.fillStyle = COLORS.red;
     ctx.fillRect(cx + 22, tagY, 4, 46);
     ctx.font = `700 22px 'Microsoft YaHei', sans-serif`;
     ctx.fillStyle = "#FFFFFF";
     ctx.textBaseline = "middle";
     ctx.fillText("海底扩张与板块构造铁证", cx + 38, tagY + 24);
     ctx.restore();
     """),

    # S26: Outro Cross-Oceanic Ballistic Flight Arc (18% top clamp + Dual-layer Red/Gold Ping!)
    ("S26", 4, "下一份卷宗 · 1968 格洛玛挑战者号", "panRight",
     "[{ center: [-82.0, 24.5], zoom: 2.75, pitch: 28, bearing: 0 }]",
     """
     const pOrig = map.project(GUA);
     const pAtl  = map.project(ATL);
     kit.drawPulse(pOrig.x, pOrig.y, t, COLORS.gold, 0.95, 44);
     kit.drawPill(pOrig.x, pOrig.y + 42, "1961 莫霍计划", COLORS.gold, 0.92);

     // Season 2 Standard Ballistic Arc (18% top safety clamp + luminous comet tail!)
     const arcP = EASE.power2InOut(clamp((t - 0.35) / 2.4, 0, 1));
     kit.drawArc(GUA, ATL, arcP, { color: COLORS.gold, width: 4.2, lift: 92, topSafeFrac: 0.18 });

     if (arcP >= 0.78) {
       const lp = EASE.power3Out(clamp((arcP - 0.78) / 0.22, 0, 1));
       kit.drawTargetPing(pAtl.x, pAtl.y, t, lp, 68);
       kit.drawPill(pAtl.x - 10, pAtl.y + 48, "1968 · 大西洋深海", COLORS.cyan, lp);
       kit.drawHudCard({ side: "right", y: 34, eyebrow: "NEXT FILE // 1968", hero: "挑战者号", label: "岩芯丈量大陆漂移", accent: COLORS.gold, progress: lp });
     }
     """),
]

for old in EP_DIR.glob("map_v5_s*.html"):
    old.unlink()

for sid, ch_idx, ep_sub, motion, stages_js, draw_body in SCENES:
    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=1080, height=1920, initial-scale=1.0" />
  <title>S02 EP.02 {sid} — {ep_sub}</title>
  <link href="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css" rel="stylesheet" />
  <script src="https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js"></script>
  <script src="/shared/map_v5_kit.js"></script>
</head>
<body>
  <script>
    (function () {{
      const {{ COLORS, EASE, clamp, lerp }} = window.MAP_V5;
{SHARED_HELPERS}
      window.MAP_V5.initTacticalScene({{
        chapters: {CHAPTERS_JS},
        chapterIdx: {ch_idx},
        epTag: "经纬卷宗 · 第二季 第 02 期",
        epSub: "{ep_sub}",
        motion: "{motion}",
        defaultLen: 7.2,
        stages: {stages_js},
        draw(t, {{ ctx, kit, qs, map, PAGE_LEN }}) {{
{draw_body}
        }},
      }});
    }})();
  </script>
</body>
</html>
"""
    (EP_DIR / f"map_v5_{sid.lower()}.html").write_text(html, encoding="utf-8")

print(f"[OK] Generated {len(SCENES)} upgraded V5 3-minute scenes in {EP_DIR}")
