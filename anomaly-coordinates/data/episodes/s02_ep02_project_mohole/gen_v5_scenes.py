#!/usr/bin/env python3
"""
Generate 15 upgraded V5 tactical map & subsea engineering cutaway scenes for s02_ep02_project_mohole.
  - ZERO isolated island on black void (all Guadalupe shots retain Baja California coast, San Diego port, 240km ruler, lat/lon grid, bathymetric contours)
  - ZERO commercial bar charts (replaced with animated vertical subsea engineering cutaways: CUSS I + 4-thruster ripples + 3600m pipe = 12 Eiffel Towers + Miocene/Basalt 13m core extraction)
  - Washington D.C. satellite + 60x budget explosion + tilted crimson stamp '1966 · 国会断供'
  - Single golden great-circle arc (noWrap) from Guadalupe across Central America to the Atlantic Ocean (1968 Glomar Challenger) with 1.5s end hold
"""
from pathlib import Path

EP_DIR = Path(__file__).resolve().parent
CHAPTERS_JS = '["01 地幔赌局", "02 悬空下钻", "03 深海取芯", "04 预算崩盘", "05 遗产坐标"]'

SHARED_HELPERS = r"""
      const GUA = [-118.28, 28.88];
      const SD  = [-117.16, 32.72];
      const BAJA = [-115.72, 29.95];
      const DC  = [-77.01, 38.89];
      const ATL = [-60.0, 25.0];

      // Full geographical context around Guadalupe Island (Baja coast, San Diego, 240km ruler, bathymetry, lat/lon)
      function drawBajaSpatialRef(ctx, map, kit, t, showRoute) {
        const pG = map.project(GUA);
        const pSD = map.project(SD);
        const pB = map.project(BAJA);

        // Procedural bathymetric depth contour rings around Guadalupe trench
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

        // Lat/Lon coordinate labels along edges
        ctx.font = `700 13px 'Consolas', monospace`;
        ctx.fillStyle = "rgba(148, 163, 184, 0.72)";
        ctx.fillText("32°N", 16, 108);
        ctx.fillText("30°N", 16, 278);
        ctx.fillText("28°N", 16, 448);
        ctx.fillText("118°W", 360, 586);
        ctx.fillText("116°W", 640, 586);

        // 240km tactical distance ruler: Baja Peninsula -> Guadalupe Island
        ctx.strokeStyle = COLORS.cyan;
        ctx.lineWidth = 2;
        ctx.setLineDash([5, 4]);
        ctx.beginPath(); ctx.moveTo(pB.x, pB.y); ctx.lineTo(pG.x, pG.y); ctx.stroke();
        ctx.setLineDash([]);
        ctx.fillStyle = COLORS.cyan;
        ctx.beginPath(); ctx.arc(pB.x, pB.y, 4, 0, Math.PI * 2); ctx.fill();
        const mx = (pB.x + pG.x) * 0.5, my = (pB.y + pG.y) * 0.5;
        kit.drawPill(mx + 12, my - 22, "距半岛 240 km", COLORS.cyan, 0.92);

        // San Diego Port reference beacon + optional sailing route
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

      // Draw tilted dark-crimson tactical stamp (e.g. '1966 · 国会断供')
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
        ctx.fillStyle = "rgba(127, 29, 29, 0.86)";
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
    # S01: Opening Hook over full Baja + Guadalupe Pacific spatial map
    ("S01", 0, "莫霍计划 · 28.88°N 118.28°W", "zoomIn",
     "[{ center: [-116.8, 30.4], zoom: 5.5, pitch: 40, bearing: -8 }]",
     """
     drawBajaSpatialRef(ctx, map, kit, t, false);
     const pG = map.project(GUA);
     kit.drawPulse(pG.x, pG.y, t, COLORS.red, 1, 56);
     const cnt = Math.round(lerp(0, 183, EASE.power2Out(clamp(t / 2.2, 0, 1))));
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "1961 // PROJECT MOHOLE", hero: String(cnt), unit: "米", label: "耗时六年未穿地壳", accent: COLORS.red, progress: clamp(t / 0.45, 0, 1) });
     const tEnd = Number(qs.get("t_end")) || 3.4;
     if (t >= tEnd - 0.2) drawTiltedStamp(ctx, 700, 420, "未穿透地壳", clamp((t - (tEnd - 0.2)) / 0.35, 0, 1));
     """),

    # S02: 1957 Walter Munk at Scripps Institution of Oceanography (San Diego coast)
    ("S02", 0, "斯克里普斯海洋研究所 · 1957", "panRight",
     "[{ center: [-117.25, 32.86], zoom: 8.4, pitch: 42, bearing: -12 }]",
     """
     const pt = map.project([-117.25, 32.86]);
     kit.drawPulse(pt.x, pt.y, t, COLORS.gold, 1, 54);
     kit.drawPill(pt.x, pt.y - 54, "斯克里普斯海洋研究所", COLORS.gold, clamp(t / 0.5, 0, 1));
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "1957.03 // WALTER MUNK", hero: "1957", unit: "年", label: "蒙克提出海底打孔", accent: COLORS.gold, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S03: True Geological Cross-Section (Continental 30km stepping down to Oceanic 5-10km + Moho line)
    ("S03", 0, "大陆地壳 vs 大洋地壳剖面", "panLeft",
     "[{ center: [-116.5, 30.0], zoom: 5.8, pitch: 38, bearing: -6 }]",
     """
     // Dark translucent blueprint overlay preserving moving coastline behind
     ctx.save();
     ctx.fillStyle = "rgba(8, 13, 24, 0.72)";
     ctx.fillRect(0, 0, 1080, 608);

     const prog = EASE.power3Out(clamp(t / 1.4, 0, 1));
     // Animated magma/mantle base glow
     const mg = ctx.createLinearGradient(0, 360, 0, 580);
     mg.addColorStop(0, "rgba(255, 59, 48, 0.06)");
     mg.addColorStop(1, `rgba(255, 59, 48, ${0.26 + 0.08 * Math.sin(t * 3.2)})`);
     ctx.fillStyle = mg;
     ctx.fillRect(0, 340, 1080, 268);

     // Continental crust (left: y=140 to y=470 -> 30 km thick)
     ctx.fillStyle = "rgba(148, 163, 184, 0.30)";
     ctx.beginPath();
     ctx.moveTo(40, 155); ctx.lineTo(140, 125); ctx.lineTo(290, 145); ctx.lineTo(440, 175);
     ctx.lineTo(540, 255); ctx.lineTo(920, 255); // seabed
     ctx.lineTo(920, 330); ctx.lineTo(520, 330); ctx.lineTo(410, 470); ctx.lineTo(40, 470);
     ctx.closePath();
     ctx.fill();
     ctx.strokeStyle = "rgba(203, 213, 225, 0.75)"; ctx.lineWidth = 2; ctx.stroke();

     // Pacific Ocean water layer (right: y=175 to y=255)
     ctx.fillStyle = "rgba(56, 189, 248, 0.28)";
     ctx.beginPath();
     ctx.moveTo(440, 175); ctx.lineTo(920, 175); ctx.lineTo(920, 255); ctx.lineTo(540, 255);
     ctx.closePath(); ctx.fill();
     // Surface wave ripples
     ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2.2;
     ctx.beginPath();
     for (let x = 440; x <= 920; x += 12) {
       const wy = 175 + Math.sin(x * 0.04 + t * 4.5) * 3;
       x === 440 ? ctx.moveTo(x, wy) : ctx.lineTo(x, wy);
     }
     ctx.stroke();

     // Glowing Crimson Mohorovičić Discontinuity Boundary
     ctx.strokeStyle = COLORS.red; ctx.lineWidth = 3.8;
     ctx.beginPath();
     ctx.moveTo(40, 470); ctx.lineTo(410, 470); ctx.lineTo(520, 330); ctx.lineTo(lerp(520, 920, prog), 330);
     ctx.stroke();

     // Depth dimension callouts (pure Microsoft YaHei)
     ctx.font = `700 22px 'Microsoft YaHei', sans-serif`;
     ctx.fillStyle = COLORS.ink;
     ctx.fillText("大陆地壳 · 厚 30 公里", 86, 290);
     ctx.fillStyle = COLORS.oceanBlue;
     ctx.fillText("太平洋海水层", 650, 210);
     ctx.fillStyle = COLORS.gold;
     ctx.fillText("大洋地壳 · 仅 5-10 公里", 590, 286);
     ctx.fillStyle = COLORS.red;
     ctx.fillText("莫霍面（上地幔边界）", 590, 362);

     // Animated vertical golden drill laser on oceanic side
     const dy = lerp(175, 330, EASE.power2InOut(clamp((t - 0.6) / 1.8, 0, 1)));
     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
     ctx.setLineDash([6, 4]);
     ctx.beginPath(); ctx.moveTo(760, 175); ctx.lineTo(760, dy); ctx.stroke();
     ctx.setLineDash([]);
     ctx.restore();

     kit.drawHudCard({ side: "left", y: 36, eyebrow: "MOHO BOUNDARY", hero: "5-10", unit: "公里", label: "洋壳比陆壳薄数倍", accent: COLORS.gold, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S04: Guadalupe Island spatial lock with Baja coastline, San Diego, 240km ruler, bathymetry
    ("S04", 1, "墨西哥瓜达卢佩岛外海 · 240km", "zoomIn",
     "[{ center: [-116.8, 30.3], zoom: 5.7, pitch: 40, bearing: -10 }]",
     """
     drawBajaSpatialRef(ctx, map, kit, t, false);
     const pG = map.project(GUA);
     kit.drawPulse(pG.x, pG.y, t, COLORS.cyan, 1, 58);
     kit.drawPill(pG.x - 10, pG.y + 44, "瓜达卢佩岛外海", COLORS.cyan, clamp(t / 0.4, 0, 1));
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "28.88°N // 118.28°W", hero: "240", unit: "公里", label: "距半岛极薄洋壳区", accent: COLORS.cyan, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S05: 1961 CUSS I sailing from San Diego Port down to Guadalupe Island (ZERO black void!)
    ("S05", 1, "1961 · 库斯一号从圣迭戈启航", "panLeft",
     "[{ center: [-116.9, 30.6], zoom: 5.9, pitch: 40, bearing: -8 }]",
     """
     drawBajaSpatialRef(ctx, map, kit, t, true);
     const pG = map.project(GUA);
     kit.drawPulse(pG.x, pG.y, t, COLORS.gold, 0.95, 50);
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "1961.03 // CUSS I", hero: "库斯一号", label: "不抛锚钻探船出发", accent: COLORS.gold, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S06: Subsea Vertical Engineering Cutaway — Sea Surface CUSS I -> 3,600m Suspended Steel Pipe (= 12 Eiffel Towers!)
    ("S06", 1, "3,600 米深海垂直工程剖面", "zoomIn",
     "[{ center: [-116.8, 30.2], zoom: 5.8, pitch: 38, bearing: -8 }]",
     """
     ctx.save();
     // Rich deep-sea gradient backdrop over satellite
     const bg = ctx.createLinearGradient(0, 0, 0, 608);
     bg.addColorStop(0, "rgba(7, 18, 34, 0.80)");
     bg.addColorStop(0.78, "rgba(5, 12, 26, 0.88)");
     bg.addColorStop(1, "rgba(18, 16, 14, 0.94)");
     ctx.fillStyle = bg;
     ctx.fillRect(0, 0, 1080, 608);

     // Animated ocean surface wave at y=118
     const surfY = 118, bedY = 486;
     ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 2.6;
     ctx.beginPath();
     for (let x = 0; x <= 1080; x += 12) {
       const wy = surfY + Math.sin(x * 0.03 + t * 5.0) * 4;
       x === 0 ? ctx.moveTo(x, wy) : ctx.lineTo(x, wy);
     }
     ctx.stroke();

     // CUSS I drillship profile riding waves at center x=540
     const shipX = 540, sway = Math.sin(t * 3.2) * 4;
     ctx.save();
     ctx.translate(shipX + sway, surfY);
     ctx.fillStyle = "#1E293B"; ctx.strokeStyle = COLORS.ink; ctx.lineWidth = 2;
     ctx.beginPath(); ctx.moveTo(-64, -14); ctx.lineTo(68, -14); ctx.lineTo(54, 4); ctx.lineTo(-56, 4); ctx.closePath();
     ctx.fill(); ctx.stroke();
     // Derrick tower
     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2.2;
     ctx.beginPath(); ctx.moveTo(-12, -14); ctx.lineTo(-4, -64); ctx.lineTo(4, -64); ctx.lineTo(12, -14); ctx.stroke();
     ctx.beginPath(); ctx.moveTo(-8, -38); ctx.lineTo(8, -38); ctx.stroke();
     ctx.restore();

     // 3,600m suspended steel drill pipe descending with subtle ocean current bend!
     const pipeProg = EASE.power2Out(clamp(t / 1.8, 0, 1));
     const endY = lerp(surfY + 4, bedY + 26, pipeProg);
     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3.2;
     ctx.beginPath();
     ctx.moveTo(shipX + sway, surfY + 4);
     ctx.quadraticCurveTo(shipX + 18 * Math.sin(t * 2.8), (surfY + endY) * 0.5, shipX, endY);
     ctx.stroke();

     // Ocean current arrows pushing pipe from left
     const drift = (t * 42) % 44;
     ctx.strokeStyle = "rgba(56, 189, 248, 0.55)"; ctx.lineWidth = 2;
     [190, 270, 350, 420].forEach((cy, idx) => {
       const ax = 360 + ((drift + idx * 17) % 44);
       ctx.beginPath(); ctx.moveTo(ax, cy); ctx.lineTo(ax + 56, cy);
       ctx.lineTo(ax + 48, cy - 5); ctx.moveTo(ax + 56, cy); ctx.lineTo(ax + 48, cy + 5);
       ctx.stroke();
     });

     // Seabed horizon at bedY
     ctx.fillStyle = "rgba(120, 113, 108, 0.35)";
     ctx.fillRect(0, bedY, 1080, 122);
     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2;
     ctx.beginPath(); ctx.moveTo(0, bedY); ctx.lineTo(1080, bedY); ctx.stroke();

     // Right-hand scale comparison: 12 Eiffel Towers stacked = 3,600m!
     const rx = 690;
     ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 1.6;
     ctx.beginPath(); ctx.moveTo(rx, surfY); ctx.lineTo(rx, bedY); ctx.stroke();
     const towerH = (bedY - surfY) / 12;
     for (let i = 0; i < 12; i++) {
       const ty0 = surfY + i * towerH;
       ctx.strokeStyle = i % 2 === 0 ? "rgba(0,229,168,0.85)" : "rgba(56,189,248,0.75)";
       ctx.lineWidth = 1.4;
       ctx.beginPath();
       ctx.moveTo(rx + 18, ty0 + towerH - 2);
       ctx.lineTo(rx + 26, ty0 + 3);
       ctx.lineTo(rx + 34, ty0 + towerH - 2);
       ctx.stroke();
     }
     ctx.font = `700 22px 'Microsoft YaHei', sans-serif`;
     ctx.fillStyle = COLORS.cyan;
     ctx.fillText("= 12 座埃菲尔铁塔", rx + 46, 286);
     ctx.font = `700 18px 'Microsoft YaHei', sans-serif`;
     ctx.fillStyle = COLORS.muted;
     ctx.fillText("3,600 米全悬空细钢杆", rx + 46, 318);
     ctx.restore();

     const curW = Math.round(lerp(0, 3600, EASE.power2Out(clamp(t / 1.8, 0, 1))));
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "SUSPENDED DRILL PIPE", hero: curW.toLocaleString("en-US"), unit: "米", label: "海浪一推极易折断", accent: COLORS.cyan, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S07: CUSS I Four-Way Blue Vector Thrusters + Concentric Ripples Countering Pacific Currents
    ("S07", 1, "CUSS I 四向矢量推进器动态定位", "panRight",
     "[{ center: [-116.9, 30.2], zoom: 6.0, pitch: 38, bearing: -8 }]",
     """
     ctx.save();
     ctx.fillStyle = "rgba(8, 15, 28, 0.72)";
     ctx.fillRect(0, 0, 1080, 608);

     const cx = 630, cy = 304;
     // Sonar buoy station-keeping rings
     [68, 122, 176].forEach((r) => {
       ctx.strokeStyle = "rgba(0, 229, 168, 0.30)"; ctx.lineWidth = 1.5; ctx.setLineDash([6, 6]);
       ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke();
     });
     ctx.setLineDash([]);

     // Animated Pacific current streamlines flowing left -> right
     const flow = (t * 52) % 60;
     ctx.strokeStyle = "rgba(56, 189, 248, 0.35)"; ctx.lineWidth = 2;
     for (let row = -2; row <= 2; row++) {
       const wy = cy + row * 78;
       for (let k = 0; k < 3; k++) {
         const wx = 390 + ((flow + k * 140) % 420);
         ctx.beginPath(); ctx.moveTo(wx, wy); ctx.lineTo(wx + 50, wy); ctx.stroke();
       }
     }

     // CUSS I top-down hull with 4 blue vector thrusters & live animated ripples
     const swX = Math.sin(t * 2.6) * 4, swY = Math.cos(t * 2.1) * 3;
     ctx.translate(cx + swX, cy + swY);
     ctx.fillStyle = "rgba(15, 23, 42, 0.94)"; ctx.strokeStyle = COLORS.ink; ctx.lineWidth = 2.6;
     ctx.beginPath(); ctx.moveTo(-98, -28); ctx.lineTo(78, -28); ctx.lineTo(112, 0); ctx.lineTo(78, 28); ctx.lineTo(-98, 28); ctx.closePath();
     ctx.fill(); ctx.stroke();
     // Moonpool center
     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2; ctx.strokeRect(-16, -16, 32, 32);
     ctx.fillStyle = COLORS.gold; ctx.beginPath(); ctx.arc(0, 0, 5, 0, Math.PI * 2); ctx.fill();

     const thrusters = [[-76,-34,-34,-34],[58,-34,34,-34],[-76,34,-34,34],[58,34,34,34]];
     const jet = 0.72 + 0.28 * Math.sin(t * 9.5);
     thrusters.forEach(([tx, ty, vx, vy], idx) => {
       // Blue thruster ripple waves
       const ph = (t * 1.4 + idx * 0.25) % 1;
       ctx.strokeStyle = `rgba(56, 189, 248, ${(1 - ph) * 0.85})`; ctx.lineWidth = 2;
       ctx.beginPath(); ctx.arc(tx + vx * 0.4, ty + vy * 0.4, 8 + ph * 28, 0, Math.PI * 2); ctx.stroke();
       // Thrust vector arrow
       ctx.strokeStyle = COLORS.oceanBlue; ctx.lineWidth = 3.4;
       ctx.beginPath(); ctx.moveTo(tx, ty); ctx.lineTo(tx + vx * jet, ty + vy * jet); ctx.stroke();
       ctx.fillStyle = COLORS.cyan; ctx.beginPath(); ctx.arc(tx, ty, 5, 0, Math.PI * 2); ctx.fill();
     });
     ctx.restore();

     kit.drawHudCard({ side: "left", y: 44, eyebrow: "4-WAY VECTOR THRUST", hero: "动力定位", label: "四向推进实时抗洋流", accent: COLORS.oceanBlue, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S08: Steinbeck aboard CUSS I over Baja + Guadalupe spatial context
    ("S08", 2, "1961 · 斯坦贝克随船纪实", "zoomOut",
     "[{ center: [-116.8, 30.3], zoom: 6.1, pitch: 40, bearing: -10 }]",
     """
     drawBajaSpatialRef(ctx, map, kit, t, false);
     const pG = map.project(GUA);
     kit.drawPulse(pG.x, pG.y, t, COLORS.gold, 1, 56);
     kit.drawPill(pG.x - 10, pG.y + 44, "《生活》杂志随船记录", COLORS.gold, clamp(t / 0.5, 0, 1));
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "1961 // JOHN STEINBECK", hero: "斯坦贝克", label: "诺奖得主登船见证", accent: COLORS.gold, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S09: Subsea Vertical Stratigraphy Cutaway (Seawater -> Miocene Sediment -> Black Basalt Basement @ 183m)
    ("S09", 2, "海底地层垂直剖面 · 183 米", "zoomIn",
     "[{ center: [-116.8, 30.2], zoom: 5.8, pitch: 38, bearing: -8 }]",
     """
     ctx.save();
     ctx.fillStyle = "rgba(8, 13, 24, 0.84)";
     ctx.fillRect(0, 0, 1080, 608);

     // 3 Distinct Subsea Layers
     const yWater = 120, yMio = 370, yBasEnd = 540;
     // 1) Seawater bottom layer
     ctx.fillStyle = "rgba(56, 189, 248, 0.20)";
     ctx.fillRect(420, 0, 504, yWater);
     // 2) Miocene Sediment Layer (with horizontal sedimentary striations)
     ctx.fillStyle = "rgba(100, 116, 139, 0.28)";
     ctx.fillRect(420, yWater, 504, yMio - yWater);
     ctx.strokeStyle = "rgba(148, 163, 184, 0.22)"; ctx.lineWidth = 1;
     for (let sy = yWater + 22; sy < yMio; sy += 24) {
       ctx.beginPath(); ctx.moveTo(420, sy); ctx.lineTo(924, sy); ctx.stroke();
     }
     // 3) Black Basalt Basement
     ctx.fillStyle = "rgba(24, 24, 27, 0.92)";
     ctx.fillRect(420, yMio, 504, yBasEnd - yMio);
     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2.4;
     ctx.beginPath(); ctx.moveTo(420, yMio); ctx.lineTo(924, yMio); ctx.stroke();

     // Layer Labels
     ctx.font = `700 20px 'Microsoft YaHei', sans-serif`;
     ctx.fillStyle = COLORS.oceanBlue; ctx.fillText("深海海水层（3,600m）", 440, 68);
     ctx.fillStyle = COLORS.ink;       ctx.fillText("中新世沉积层（约 170m）", 440, 210);
     ctx.fillStyle = COLORS.gold;      ctx.fillText("黑色玄武岩基底", 440, 424);

     // Animated Drill String & Rotating Diamond Bit piercing into Basalt!
     const drillP = EASE.power2Out(clamp(t / 2.2, 0, 1));
     const tipY = lerp(yWater, yMio + 72, drillP);
     const bx = 760;
     ctx.strokeStyle = COLORS.ink; ctx.lineWidth = 10;
     ctx.beginPath(); ctx.moveTo(bx, 0); ctx.lineTo(bx, tipY); ctx.stroke();
     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 3;
     ctx.beginPath(); ctx.moveTo(bx, 0); ctx.lineTo(bx, tipY); ctx.stroke();

     // Rotating drill bit sparks at contact point
     ctx.fillStyle = COLORS.gold;
     ctx.beginPath(); ctx.moveTo(bx - 12, tipY - 6); ctx.lineTo(bx + 12, tipY - 6); ctx.lineTo(bx, tipY + 14); ctx.closePath(); ctx.fill();
     if (tipY >= yMio - 6) {
       const sp = 0.5 + 0.5 * Math.sin(t * 24);
       ctx.strokeStyle = `rgba(255, 184, 0, ${sp})`; ctx.lineWidth = 2;
       ctx.beginPath(); ctx.arc(bx, tipY + 6, 16 + sp * 10, 0, Math.PI * 2); ctx.stroke();
     }
     ctx.restore();

     kit.drawHudCard({ side: "left", y: 44, eyebrow: "SEABED CUTAWAY // 183M", hero: "183", unit: "米", label: "刺穿中新世触玄武岩", accent: COLORS.gold, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S10: 13m Basalt Core Extraction Close-Up (lifting glowing rock core up the core barrel!)
    ("S10", 2, "13 米玄武岩岩芯提取特写", "panLeft",
     "[{ center: [-116.8, 30.2], zoom: 5.8, pitch: 38, bearing: -8 }]",
     """
     ctx.save();
     ctx.fillStyle = "rgba(8, 13, 24, 0.84)";
     ctx.fillRect(0, 0, 1080, 608);

     // Cutaway Core Barrel on right half (x=540..720)
     const bx = 640, topY = 72, botY = 510;
     ctx.strokeStyle = "rgba(203, 213, 225, 0.72)"; ctx.lineWidth = 3;
     ctx.strokeRect(bx - 38, topY, 76, botY - topY);

     // Glowing 13m Basalt Core lifting upward inside barrel
     const liftP = EASE.power2InOut(clamp(t / 2.6, 0, 1));
     const coreH = 156;
     const coreY = lerp(botY - coreH - 12, topY + 74, liftP);
     const cg = ctx.createLinearGradient(bx - 24, coreY, bx + 24, coreY + coreH);
     cg.addColorStop(0, "#334155"); cg.addColorStop(0.5, "#1E293B"); cg.addColorStop(1, "#0F172A");
     ctx.fillStyle = cg;
     ctx.fillRect(bx - 24, coreY, 48, coreH);
     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 2.6;
     ctx.strokeRect(bx - 24, coreY, 48, coreH);

     // Upward extraction arrows
     const arrOff = (t * 48) % 36;
     ctx.strokeStyle = COLORS.cyan; ctx.lineWidth = 2.4;
     for (let i = 0; i < 3; i++) {
       const ay = coreY - 18 - ((arrOff + i * 24) % 72);
       if (ay > topY + 8) {
         ctx.beginPath(); ctx.moveTo(bx - 12, ay + 8); ctx.lineTo(bx, ay); ctx.lineTo(bx + 12, ay + 8); ctx.stroke();
       }
     }

     // Dimension bracket for 13m Basalt Core
     ctx.strokeStyle = COLORS.gold; ctx.lineWidth = 1.8;
     ctx.beginPath(); ctx.moveTo(bx + 54, coreY); ctx.lineTo(bx + 68, coreY); ctx.lineTo(bx + 68, coreY + coreH); ctx.lineTo(bx + 54, coreY + coreH); ctx.stroke();
     ctx.font = `700 24px 'Microsoft YaHei', sans-serif`;
     ctx.fillStyle = COLORS.gold;
     ctx.fillText("13 米玄武岩岩芯", bx + 82, coreY + coreH * 0.5 - 10);
     ctx.font = `700 18px 'Microsoft YaHei', sans-serif`;
     ctx.fillStyle = COLORS.cyan;
     ctx.fillText("深海精准取样成功", bx + 82, coreY + coreH * 0.5 + 22);
     ctx.restore();

     kit.drawHudCard({ side: "left", y: 44, eyebrow: "CORE EXTRACTION // 1961", hero: "13", unit: "米", label: "首次证实深海可取样", accent: COLORS.gold, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S11: Washington D.C. Satellite + 60x Budget Explosion ($1.5M -> >$100M) directly overlaid!
    ("S11", 3, "华盛顿国会 · 预算暴涨 60 倍", "zoomIn",
     "[{ center: [-77.01, 38.89], zoom: 11.2, pitch: 42, bearing: 8 }]",
     """
     const pDC = map.project(DC);
     kit.drawPulse(pDC.x, pDC.y, t, COLORS.red, 0.9, 54);
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "1958 -> 1966 // 60X SURGE", hero: ">$1亿", label: "预算失控暴涨60倍", accent: COLORS.red, progress: clamp(t / 0.45, 0, 1) });

     // Dramatic rising crimson cost line overlaid directly on Washington D.C. satellite!
     const prog = EASE.power2InOut(clamp((t - 0.2) / 2.6, 0, 1));
     const ax0 = 420, ax1 = 890, ay0 = 470, ay1 = 130;
     ctx.save();
     const steps = 42, maxI = Math.max(1, Math.floor(steps * prog));
     ctx.strokeStyle = COLORS.red; ctx.lineWidth = 4.6;
     ctx.beginPath();
     for (let i = 0; i <= maxI; i++) {
       const u = i / steps;
       const x = lerp(ax0, ax1, u), y = lerp(ay0, ay1, Math.pow(u, 2.3));
       i === 0 ? ctx.moveTo(x, y) : ctx.lineTo(x, y);
     }
     ctx.stroke();
     ctx.font = `700 20px 'Microsoft YaHei', sans-serif`;
     ctx.fillStyle = COLORS.ink; ctx.fillText("1958 起点：$150万", ax0, ay0 + 16);
     if (prog > 0.7) {
       ctx.fillStyle = COLORS.red; ctx.fillText("1966 飙升：超 $1亿（×60）", ax1 - 240, ay1 - 26);
     }
     ctx.restore();
     """),

    # S12: Washington D.C. Capitol Hearing & Scientific Split
    ("S12", 3, "华盛顿国会听证会 · 路线之争", "panRight",
     "[{ center: [-77.01, 38.89], zoom: 11.6, pitch: 42, bearing: 12 }]",
     """
     const pDC = map.project(DC);
     kit.drawPulse(pDC.x, pDC.y, t, COLORS.red, 1, 58);
     kit.drawPill(pDC.x, pDC.y - 54, "美国国会听证会", COLORS.red, clamp(t / 0.45, 0, 1));
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "HEARING // ROUTE SPLIT", hero: "路线分裂", label: "浅井派与地幔派争执", accent: COLORS.gold, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S13: 1966 Congress Cutoff + Tilted Dark-Crimson Stamp '1966 · 国会断供'
    ("S13", 3, "1966 · 美国国会切断拨款", "zoomOut",
     "[{ center: [-77.01, 38.89], zoom: 10.8, pitch: 40, bearing: 6 }]",
     """
     const pDC = map.project(DC);
     kit.drawPulse(pDC.x, pDC.y, t, COLORS.red, 1, 60);
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "1966 // HOUSE VOTE", hero: "1966", unit: "年", label: "国会切断项目拨款", accent: COLORS.red, progress: clamp(t / 0.45, 0, 1) });
     if (t > 0.8) drawTiltedStamp(ctx, 640, 310, "1966 · 国会断供", clamp((t - 0.8) / 0.35, 0, 1));
     """),

    # S14: Legacy over full Baja + Guadalupe Pacific spatial view
    ("S14", 4, "技术遗产 · 动力定位与深海取芯", "zoomOut",
     "[{ center: [-116.8, 30.3], zoom: 5.5, pitch: 38, bearing: -6 }]",
     """
     drawBajaSpatialRef(ctx, map, kit, t, false);
     const pG = map.project(GUA);
     kit.drawPulse(pG.x, pG.y, t, COLORS.cyan, 1, 54);
     kit.drawPill(pG.x, pG.y + 44, "核心工程技术留存", COLORS.cyan, clamp(t / 0.45, 0, 1));
     kit.drawHudCard({ side: "left", y: 44, eyebrow: "LEGACY // 1961 -> 1968", hero: "技术留存", label: "催生现代深海钻探", accent: COLORS.cyan, progress: clamp(t / 0.45, 0, 1) });
     """),

    # S15: Single Golden Great-Circle Arc (noWrap) from Guadalupe across Central America to the Atlantic Ocean (1.5s End Hold!)
    ("S15", 4, "1968 · 格洛玛挑战者号 · 大西洋", "panRight",
     "[{ center: [-88.0, 24.5], zoom: 2.95, pitch: 30, bearing: 0 }]",
     """
     const pOrig = map.project(GUA);
     const pAtl  = map.project(ATL);
     kit.drawPulse(pOrig.x, pOrig.y, t, COLORS.gold, 0.95, 40);
     kit.drawPill(pOrig.x, pOrig.y + 40, "1961 瓜达卢佩岛", COLORS.gold, 0.92);

     // Single continuous golden great-circle arc (noWrap) across Central America to Atlantic
     const arcP = EASE.power2InOut(clamp(t / 2.2, 0, 1));
     kit.drawArc(GUA, ATL, arcP, { color: COLORS.gold, width: 4.5, lift: 84 });

     if (arcP >= 0.78) {
       const lp = clamp((arcP - 0.78) / 0.22, 0, 1);
       kit.drawPulse(pAtl.x, pAtl.y, t, COLORS.cyan, lp, 56);
       kit.drawPill(pAtl.x - 10, pAtl.y + 44, "大西洋 · 1968 启航", COLORS.cyan, lp);
       kit.drawHudCard({ side: "right", y: 48, eyebrow: "NEXT // 1968 DSDP", hero: "格洛玛挑战者", label: "深海钻探计划启航", accent: COLORS.gold, progress: clamp((t - 1.8) / 0.5, 0, 1) });
     }
     """),
]

for old in EP_DIR.glob("map_v4_s*.html"):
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
        defaultLen: 6.2,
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

print(f"[OK] Generated {len(SCENES)} upgraded V5 spatial & subsea cutaway scenes in {EP_DIR}")
