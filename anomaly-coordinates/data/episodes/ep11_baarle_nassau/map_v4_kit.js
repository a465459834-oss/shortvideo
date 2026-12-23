/* EP.11 v4 Phase B — Timeline-Driven 6-Layer Tactical Map Kit (16:9 inside 9:16)
 *
 * 5-Chapter Bar: 01 客厅国界 | 02 套娃飞地 | 03 铁钉门牌 | 04 千年地契 | 05 双国日常
 * Supports Iron Law 10 (dualMap 3-Stage Zoom Progression) & Iron Law 11 (Layer-by-Layer Stacking).
 */
window.DME11 = (function () {
  "use strict";

  const STAGE_W = 1080;
  const STAGE_H = 608;
  const SAFE = { x0: 40, x1: 916, y0: 36, y1: 520 };

  const COLORS = {
    bg: "#05070B",
    gold: "#F5C542",
    amber: "#FFB800",
    amberHi: "#FFE082",
    beGold: "#F59E0B",
    nlBlue: "#38BDF8",
    nlDeep: "#0284C7",
    red: "#D93829",
    redHi: "#FF4238",
    green: "#45C466",
    cyan: "#00E5A8",
    white: "#FFFFFF",
    muted: "rgba(226, 232, 240, 0.80)",
    panelBg: "rgba(11, 15, 24, 0.88)",
    panelBorder: "rgba(245, 197, 66, 0.48)",
  };

  const SANS = "'Microsoft YaHei', 'PingFang SC', sans-serif";
  const MONO = "'Consolas', 'JetBrains Mono', monospace";
  const CHAPTERS = ["01 客厅国界", "02 套娃飞地", "03 铁钉门牌", "04 千年地契", "05 双国日常"];

  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const easeOut = (t) => 1 - Math.pow(1 - clamp(t, 0, 1), 3);
  const easeInOut = (t) => {
    const x = clamp(t, 0, 1);
    return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
  };
  const easeOutBack = (t) => {
    const x = clamp(t, 0, 1) - 1;
    return 1 + 2.5 * x * x * x + 1.5 * x * x;
  };

  function toVec(lon, lat) {
    const rl = (lon * Math.PI) / 180;
    const rp = (lat * Math.PI) / 180;
    return [Math.cos(rp) * Math.cos(rl), Math.cos(rp) * Math.sin(rl), Math.sin(rp)];
  }
  function fromVec(v) {
    return [
      (Math.atan2(v[1], v[0]) * 180) / Math.PI,
      (Math.asin(clamp(v[2], -1, 1)) * 180) / Math.PI,
    ];
  }
  function slerpGeo(a, b, u) {
    const v0 = toVec(a[0], a[1]);
    const v1 = toVec(b[0], b[1]);
    const dot = clamp(v0[0] * v1[0] + v0[1] * v1[1] + v0[2] * v1[2], -1, 1);
    const omega = Math.acos(dot);
    if (omega < 1e-4) return [lerp(a[0], b[0], u), lerp(a[1], b[1], u)];
    const sinO = Math.sin(omega);
    const sa = Math.sin((1 - u) * omega) / sinO;
    const sb = Math.sin(u * omega) / sinO;
    return fromVec([sa * v0[0] + sb * v1[0], sa * v0[1] + sb * v1[1], sa * v0[2] + sb * v1[2]]);
  }

  function injectChromeDOM(chapterIdx, epSub) {
    const style = document.createElement("style");
    style.textContent = `
      * { box-sizing: border-box; margin: 0; padding: 0; }
      html, body {
        width: 1080px; height: 1920px; overflow: hidden;
        background: #05070B; font-family: ${SANS};
      }
      #frame-9x16 {
        position: relative; width: 1080px; height: 1920px; overflow: hidden;
        background: #05070B;
      }
      #stage-bin {
        position: absolute; left: 0; top: 0; width: 1920px; height: 1080px;
        z-index: 0; pointer-events: none; overflow: hidden;
      }
      #chrome-cover {
        position: absolute; inset: 0; z-index: 2; background: #05070B;
      }
      #ep-eyebrow {
        position: absolute; top: 562px; left: 72px; right: 72px; height: 26px;
        display: flex; align-items: center; justify-content: space-between;
        font: 700 16px/1 ${SANS}; letter-spacing: 2px;
        color: rgba(245, 197, 66, 0.68);
      }
      #chapter-bar {
        position: absolute; top: 598px; left: 72px; right: 72px; height: 48px;
        display: flex; align-items: center; justify-content: space-between;
        padding: 0 4px;
        border-top: 1px solid rgba(255, 255, 255, 0.10);
      }
      .ch-item {
        position: relative; flex: 1; text-align: center;
        font: 700 20px/46px ${SANS}; letter-spacing: 0.5px;
        color: rgba(255, 255, 255, 0.34);
      }
      .ch-item.past { color: rgba(255, 255, 255, 0.56); }
      .ch-item.active {
        color: #FFFFFF;
        text-shadow: 0 0 16px rgba(245, 197, 66, 0.55);
      }
      .ch-item.active::after {
        content: ""; position: absolute; left: 8%; right: 8%; bottom: 2px; height: 3px;
        background: linear-gradient(90deg, rgba(245,197,66,0.12), #F5C542, rgba(245,197,66,0.12));
        border-radius: 2px;
      }
      .ch-sep {
        width: 1px; height: 16px; background: rgba(255, 255, 255, 0.16); flex: 0 0 1px;
      }
      #stage-16x9 {
        position: absolute; left: 0; top: 656px; width: 1080px; height: 608px;
        overflow: hidden; background: #05070B;
        border-top: 1px solid rgba(245, 197, 66, 0.30);
        border-bottom: 1px solid rgba(245, 197, 66, 0.30);
      }
      #scene-layer {
        position: absolute; inset: 0; width: 1080px; height: 608px;
        transform: translate3d(0, 0, 0);
        will-change: transform, filter;
      }
      #map, #map2 { position: absolute; inset: 0; width: 1080px; height: 608px; }
      #map { z-index: 1; }
      #map2 { z-index: 2; opacity: 0; pointer-events: none; }
      #bg-canvas {
        position: absolute; inset: 0; width: 1080px; height: 608px;
        z-index: 3; display: none; pointer-events: none;
      }
      .maplibregl-ctrl-attrib, .maplibregl-ctrl-logo { display: none !important; }
      #vignette {
        position: absolute; inset: 0; z-index: 5; pointer-events: none;
        background:
          radial-gradient(98% 92% at 48% 50%, rgba(10,16,26,0.0) 52%, rgba(4,7,12,0.50) 100%),
          linear-gradient(180deg, rgba(5,8,14,0.38) 0%, rgba(5,8,14,0.0) 16%, rgba(5,8,14,0.0) 78%, rgba(5,8,14,0.68) 100%);
      }
      #hud { position: absolute; inset: 0; z-index: 12; pointer-events: none; }
      #watermark {
        position: absolute; top: 14px; left: 72px; z-index: 18; pointer-events: none;
        font: 700 15px/1 ${SANS}; letter-spacing: 2px;
        color: rgba(255, 255, 255, 0.45);
        text-shadow: 0 1px 6px rgba(0, 0, 0, 0.92);
      }
      #brand-layer {
        position: absolute; inset: 0; z-index: 30; pointer-events: none;
        display: flex; flex-direction: column; align-items: center; justify-content: center;
        opacity: 0;
      }
      .brand-line {
        width: 380px; height: 1.5px;
        background: linear-gradient(90deg, rgba(245,197,66,0), rgba(245,197,66,0.85), rgba(245,197,66,0));
      }
      .brand-title {
        margin: 20px 0;
        font: 900 66px/1.1 ${SANS}; letter-spacing: 14px; padding-left: 14px;
        color: #D4AF37;
        text-shadow: 0 4px 28px rgba(0,0,0,0.96), 0 0 24px rgba(245,197,66,0.34);
      }
    `;
    document.head.appendChild(style);

    const barHtml = CHAPTERS.map((label, idx) => {
      const cls = idx === chapterIdx ? "ch-item active" : idx < chapterIdx ? "ch-item past" : "ch-item";
      return `<div class="${cls}">${label}</div>`;
    }).join('<div class="ch-sep"></div>');

    document.body.innerHTML = `
      <div id="frame-9x16">
        <div id="stage-bin"></div>
        <div id="chrome-cover">
          <div id="ep-eyebrow">
            <span>经纬卷宗 · 第 11 期</span>
            <span id="ep-sub">${epSub || "荷比边境巴勒纳绍 · 51.44°N 4.93°E"}</span>
          </div>
          <div id="chapter-bar">${barHtml}</div>
          <div id="stage-16x9">
            <div id="scene-layer">
              <div id="map"></div>
              <div id="map2"></div>
              <canvas id="bg-canvas" width="${STAGE_W}" height="${STAGE_H}"></canvas>
              <div id="vignette"></div>
              <canvas id="hud" width="${STAGE_W}" height="${STAGE_H}"></canvas>
              <div id="watermark">经纬卷宗 · 时空多米诺</div>
            </div>
            <div id="brand-layer">
              <div class="brand-line"></div>
              <div class="brand-title">时空多米诺</div>
              <div class="brand-line"></div>
            </div>
          </div>
        </div>
      </div>
    `;
  }

  function makeKit(ctx, map) {
    function rr(x, y, w, h, r) {
      r = Math.min(r, Math.abs(w) / 2, Math.abs(h) / 2);
      ctx.beginPath();
      ctx.moveTo(x + r, y);
      ctx.arcTo(x + w, y, x + w, y + h, r);
      ctx.arcTo(x + w, y + h, x, y + h, r);
      ctx.arcTo(x, y + h, x, y, r);
      ctx.arcTo(x, y, x + w, y, r);
      ctx.closePath();
    }

    function drawFlag(country, x, y, w, h, alpha) {
      if (alpha <= 0.01) return;
      ctx.save();
      ctx.globalAlpha = alpha;
      if (country === "NL") {
        // Horizontal Red / White / Blue
        ctx.fillStyle = "#AE1C28"; ctx.fillRect(x, y, w, h / 3);
        ctx.fillStyle = "#FFFFFF"; ctx.fillRect(x, y + h / 3, w, h / 3);
        ctx.fillStyle = "#21468B"; ctx.fillRect(x, y + (2 * h) / 3, w, h / 3);
      } else {
        // Vertical Black / Yellow / Red (Belgium)
        ctx.fillStyle = "#111827"; ctx.fillRect(x, y, w / 3, h);
        ctx.fillStyle = "#FACC15"; ctx.fillRect(x + w / 3, y, w / 3, h);
        ctx.fillStyle = "#DC2626"; ctx.fillRect(x + (2 * w) / 3, y, w / 3, h);
      }
      ctx.strokeStyle = "rgba(255,255,255,0.6)";
      ctx.lineWidth = 1.2;
      ctx.strokeRect(x, y, w, h);
      ctx.restore();
    }

    function drawEnclavePoly(lonLatRing, dropProg, opts) {
      opts = opts || {};
      const alpha = (opts.alpha == null ? 1 : opts.alpha) * clamp(dropProg * 2.2, 0, 1);
      if (alpha <= 0.01) return;
      const pts = lonLatRing.map((ll) => map.project(ll));
      const cx = pts.reduce((s, p) => s + p.x, 0) / pts.length;
      const cy = pts.reduce((s, p) => s + p.y, 0) / pts.length;
      const sc = lerp(1.38, 1.0, easeOutBack(clamp(dropProg, 0, 1)));
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.translate(cx, cy);
      ctx.scale(sc, sc);
      ctx.translate(-cx, -cy);
      ctx.beginPath();
      pts.forEach((p, idx) => (idx === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
      ctx.closePath();
      ctx.fillStyle = opts.fill || "rgba(245, 197, 66, 0.34)";
      ctx.fill();
      ctx.strokeStyle = opts.stroke || COLORS.gold;
      ctx.lineWidth = opts.lineWidth || 2.4;
      ctx.shadowColor = opts.stroke || COLORS.gold;
      ctx.shadowBlur = opts.blur == null ? 12 : opts.blur;
      ctx.stroke();
      ctx.restore();
    }

    function drawRegionGlow(lonLatRing, opts) {
      return drawEnclavePoly(lonLatRing, 1.0, opts);
    }

    function drawArc(llA, llB, prog, opts) {
      opts = opts || {};
      prog = clamp(prog, 0, 1);
      if (prog <= 0.005) return null;
      const steps = opts.steps || 48;
      const drawn = Math.max(1, Math.floor(steps * prog));
      const color = opts.color || COLORS.gold;
      const lift = opts.lift == null ? 38 : opts.lift;
      const pts = [];
      for (let i = 0; i <= drawn; i++) {
        const u = i / steps;
        const p = map.project(slerpGeo(llA, llB, u));
        pts.push([p.x, p.y - Math.sin(Math.PI * u) * lift]);
      }
      if (prog < 1) {
        const p = map.project(slerpGeo(llA, llB, prog));
        pts.push([p.x, p.y - Math.sin(Math.PI * prog) * lift]);
      }
      ctx.save();
      ctx.globalAlpha = (opts.alpha == null ? 1 : opts.alpha) * 0.24;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.strokeStyle = color;
      ctx.lineWidth = (opts.width || 3.8) * 2.4;
      ctx.beginPath();
      pts.forEach((pt, i) => (i === 0 ? ctx.moveTo(pt[0], pt[1]) : ctx.lineTo(pt[0], pt[1])));
      ctx.stroke();

      ctx.globalAlpha = opts.alpha == null ? 1 : opts.alpha;
      ctx.strokeStyle = color;
      ctx.lineWidth = opts.width || 3.8;
      if (opts.dashed) {
        ctx.setLineDash(opts.dashed);
        if (opts.t) ctx.lineDashOffset = -opts.t * 36;
      }
      ctx.shadowColor = color;
      ctx.shadowBlur = opts.blur == null ? 10 : opts.blur;
      ctx.beginPath();
      pts.forEach((pt, i) => (i === 0 ? ctx.moveTo(pt[0], pt[1]) : ctx.lineTo(pt[0], pt[1])));
      ctx.stroke();
      ctx.setLineDash([]);

      const head = pts[pts.length - 1];
      const prev = pts[Math.max(0, pts.length - 2)];
      const ang = Math.atan2(head[1] - prev[1], head[0] - prev[0]);
      if (opts.comet && prog > 0.02 && prog < 0.995) {
        const g = ctx.createRadialGradient(head[0], head[1], 1, head[0], head[1], 18);
        g.addColorStop(0, "#FFFFFF");
        g.addColorStop(0.35, color);
        g.addColorStop(1, "rgba(0,0,0,0)");
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(head[0], head[1], 18, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
      return { x: head[0], y: head[1], ang };
    }

    function drawPolylineGeo(coords, prog, opts) {
      opts = opts || {};
      prog = clamp(prog, 0, 1);
      if (prog <= 0.005 || coords.length < 2) return null;
      const totalSegs = coords.length - 1;
      const f = prog * totalSegs;
      const maxI = Math.min(totalSegs - 1, Math.floor(f));
      const rem = f - maxI;
      const pts = [];
      for (let i = 0; i <= maxI; i++) {
        const p = map.project(coords[i]);
        pts.push([p.x, p.y]);
      }
      const endLL = [
        lerp(coords[maxI][0], coords[maxI + 1][0], rem),
        lerp(coords[maxI][1], coords[maxI + 1][1], rem),
      ];
      const pe = map.project(endLL);
      pts.push([pe.x, pe.y]);

      const col = opts.color || COLORS.gold;
      ctx.save();
      ctx.globalAlpha = opts.alpha == null ? 1 : opts.alpha;
      ctx.strokeStyle = col;
      ctx.lineWidth = opts.width || 3.4;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      if (opts.dashed) {
        ctx.setLineDash(opts.dashed);
        if (opts.t) ctx.lineDashOffset = -opts.t * 28;
      }
      ctx.shadowColor = col;
      ctx.shadowBlur = opts.blur == null ? 10 : opts.blur;
      ctx.beginPath();
      pts.forEach((pt, idx) => (idx === 0 ? ctx.moveTo(pt[0], pt[1]) : ctx.lineTo(pt[0], pt[1])));
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.restore();
      const head = pts[pts.length - 1];
      const prev = pts[Math.max(0, pts.length - 2)];
      return { x: head[0], y: head[1], ang: Math.atan2(head[1] - prev[1], head[0] - prev[0]) };
    }

    function drawPulse(x, y, color, t, opts) {
      opts = opts || {};
      const maxR = opts.maxR || 46;
      const count = opts.count || 3;
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      ctx.save();
      for (let k = 0; k < count; k++) {
        const ph = (t * (opts.speed || 0.9) + k / count) % 1;
        ctx.globalAlpha = (1 - ph) * 0.85 * alpha;
        ctx.strokeStyle = color;
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        ctx.arc(x, y, 6 + easeOut(ph) * maxR, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.globalAlpha = alpha;
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.arc(x, y, 5.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#FFFFFF";
      ctx.beginPath();
      ctx.arc(x, y, 2.3, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    function drawPill(ax, ay, text, opts) {
      opts = opts || {};
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      if (alpha <= 0.02) return;
      const bg = opts.bg || COLORS.red;
      const fg = opts.color || "#FFFFFF";
      const size = opts.size || 20;
      const sub = opts.sub || "";
      const dx = opts.dx == null ? 20 : opts.dx;
      const dy = opts.dy == null ? -28 : opts.dy;

      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.font = `800 ${size}px ${SANS}`;
      const tw = ctx.measureText(text).width;
      let sw = 0;
      if (sub) {
        ctx.font = `700 14px ${SANS}`;
        sw = ctx.measureText(sub).width;
      }
      const pw = Math.max(tw, sw) + 24;
      const ph = sub ? size + 26 : size + 14;

      let px = ax + dx - (dx < 0 ? pw : 0);
      let py = ay + dy - ph / 2;
      px = clamp(px, SAFE.x0, SAFE.x1 - pw);
      py = clamp(py, SAFE.y0, SAFE.y1 - ph);

      const cx = clamp(ax, px + 8, px + pw - 8);
      const cy = py + (ay > py + ph / 2 ? ph : 0);
      ctx.strokeStyle = bg;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.moveTo(ax, ay);
      ctx.lineTo(cx, cy);
      ctx.stroke();

      ctx.shadowColor = "rgba(0,0,0,0.78)";
      ctx.shadowBlur = 12;
      ctx.fillStyle = bg;
      rr(px, py, pw, ph, 6);
      ctx.fill();
      ctx.shadowBlur = 0;
      ctx.strokeStyle = "rgba(255,255,255,0.32)";
      ctx.lineWidth = 1.2;
      ctx.stroke();

      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillStyle = fg;
      ctx.font = `800 ${size}px ${SANS}`;
      ctx.fillText(text, px + 12, sub ? py + 16 : py + ph / 2 + 0.5);
      if (sub) {
        ctx.fillStyle = "rgba(255,255,255,0.92)";
        ctx.font = `700 14px ${SANS}`;
        ctx.fillText(sub, px + 12, py + ph - 11);
      }
      ctx.restore();
    }

    function drawFrostedCard(x, y, w, h, opts) {
      opts = opts || {};
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      if (alpha <= 0.02) return;
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.shadowColor = "rgba(0, 0, 0, 0.76)";
      ctx.shadowBlur = 24;
      ctx.fillStyle = opts.bg || COLORS.panelBg;
      rr(x, y, w, h, opts.r == null ? 10 : opts.r);
      ctx.fill();
      ctx.shadowBlur = 0;
      ctx.strokeStyle = opts.border || COLORS.panelBorder;
      ctx.lineWidth = opts.lw || 1.6;
      ctx.stroke();
      if (opts.accent) {
        ctx.fillStyle = opts.accent;
        rr(x, y, w, 4, 2);
        ctx.fill();
      }
      ctx.restore();
    }

    function drawStamp(text, cx, cy, opts) {
      opts = opts || {};
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      if (alpha <= 0.02) return;
      const col = opts.color || COLORS.redHi;
      const size = opts.size || 32;
      const rot = opts.rot == null ? -0.07 : opts.rot;
      const sc = opts.scale == null ? 1 : opts.scale;
      const lines = String(text).split("\n");

      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.translate(cx, cy);
      ctx.rotate(rot);
      ctx.scale(sc, sc);
      ctx.font = `900 ${size}px ${SANS}`;
      const maxW = Math.max(...lines.map((l) => ctx.measureText(l).width));
      const padX = 22;
      const padY = 12;
      const lh = size * 1.24;
      const bw = maxW + padX * 2;
      const bh = lines.length * lh + padY * 2 - size * 0.16;

      ctx.fillStyle = opts.fillBg || "rgba(18, 6, 8, 0.86)";
      rr(-bw / 2, -bh / 2, bw, bh, 6);
      ctx.fill();
      ctx.strokeStyle = col;
      ctx.lineWidth = 3.8;
      ctx.shadowColor = col;
      ctx.shadowBlur = 16;
      ctx.stroke();
      ctx.shadowBlur = 0;
      ctx.strokeStyle = "rgba(255,255,255,0.24)";
      ctx.lineWidth = 1.2;
      rr(-bw / 2 + 4, -bh / 2 + 4, bw - 8, bh - 8, 3);
      ctx.stroke();

      ctx.fillStyle = col;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      lines.forEach((line, idx) => {
        const y = -bh / 2 + padY + lh * (idx + 0.48);
        ctx.fillText(line, 0, y);
      });
      ctx.restore();
    }

    function drawStatPopup(val, sub, x, y, opts) {
      opts = opts || {};
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      if (alpha <= 0.02) return;
      const align = opts.align || "left";
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.textAlign = align;
      ctx.textBaseline = "alphabetic";
      ctx.shadowColor = "rgba(0, 0, 0, 0.98)";
      ctx.shadowBlur = 20;
      ctx.font = `900 ${opts.size || 60}px ${SANS}`;
      ctx.fillStyle = opts.color || COLORS.gold;
      ctx.fillText(val, x, y);
      if (sub) {
        ctx.font = `800 ${opts.subSize || 22}px ${SANS}`;
        ctx.fillStyle = "#FFFFFF";
        ctx.fillText(sub, x, y + 32);
      }
      ctx.restore();
    }

    return {
      rr, drawFlag, drawEnclavePoly, drawRegionGlow,
      drawArc, drawPolylineGeo, drawPulse, drawPill,
      drawFrostedCard, drawStamp, drawStatPopup,
    };
  }

  function makeSatStyle(maxz, brightMax, saturation, contrast) {
    return {
      version: 8,
      sources: {
        sat: {
          type: "raster",
          tiles: [
            "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
          ],
          tileSize: 256,
          maxzoom: maxz || 16,
        },
      },
      layers: [
        {
          id: "sat",
          type: "raster",
          source: "sat",
          paint: {
            "raster-fade-duration": 0,
              "raster-brightness-min": 0.06,
            "raster-brightness-max": brightMax == null ? 0.80 : brightMax,
            "raster-saturation": saturation == null ? -0.30 : saturation,
            "raster-contrast": contrast == null ? 0.22 : contrast,
          },
        },
      ],
    };
  }

  function initAffineScene(cfg) {
    const qs = new URLSearchParams(location.search);
    const PAGE_LEN = Number(qs.get("len")) || cfg.defaultLen || 20.0;
    injectChromeDOM(cfg.chapterIdx || 0, cfg.epSub);

    const mapEl = document.getElementById("map");
    const map2El = document.getElementById("map2");
    if (mapEl) mapEl.style.display = "none";
    if (map2El) map2El.style.display = "none";

    const bgCv = document.getElementById("bg-canvas");
    bgCv.style.display = "block";
    const bgCtx = bgCv.getContext("2d");

    const cv = document.getElementById("hud");
    const ctx = cv.getContext("2d");
    const sceneLayer = document.getElementById("scene-layer");
    const brandLayer = document.getElementById("brand-layer");
    const epSubEl = document.getElementById("ep-sub");
    const stageBin = document.getElementById("stage-bin");

    // Supersampled 1920x1080 frozen stage bitmaps + IEEE-754 float affine transform (ZERO 1px raster/polygon jitter!)
    const SRC_W = 1920;
    const SRC_H = 1080;
    const BLEED = cfg.bleed == null ? 1.12 : cfg.bleed;
    const BASE_EFF = (STAGE_H / SRC_H) * BLEED;
    const ZOOM_COMP = Math.log2(1 / BASE_EFF);

    window.__ERR__ = "";
    window.__SIM_LEN__ = PAGE_LEN;
    window.__READY__ = false;

    const stages = [];

    function sampleMeanLuma(canvas) {
      const sCtx = canvas.getContext("2d", { willReadFrequently: true });
      const data = sCtx.getImageData(0, 0, SRC_W, SRC_H).data;
      let sum = 0;
      let cnt = 0;
      for (let y = 120; y < SRC_H - 120; y += 64) {
        for (let x = 120; x < SRC_W - 120; x += 64) {
          const idx = (y * SRC_W + x) * 4;
          sum += 0.299 * data[idx] + 0.587 * data[idx + 1] + 0.114 * data[idx + 2];
          cnt++;
        }
      }
      return cnt ? sum / cnt : 0;
    }

    function waitMs(ms) {
      return new Promise((r) => setTimeout(r, ms));
    }

    function waitRaf() {
      return new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
    }

    async function buildStage(sd, idx) {
      const div = document.createElement("div");
      div.id = `aff-stage-${idx}`;
      div.style.cssText = `position:absolute;left:0;top:0;width:${SRC_W}px;height:${SRC_H}px;`;
      stageBin.appendChild(div);

      const maxz = sd.maxzoom == null ? (cfg.maxzoom == null ? 17 : cfg.maxzoom) : sd.maxzoom;
      const map = new maplibregl.Map({
        container: div,
        interactive: false,
        attributionControl: false,
        fadeDuration: 0,
        preserveDrawingBuffer: true,
        antialias: true,
        style: makeSatStyle(
          maxz,
          sd.brightMax == null ? cfg.brightMax : sd.brightMax,
          sd.saturation == null ? cfg.saturation : sd.saturation,
          sd.contrast == null ? cfg.contrast : sd.contrast
        ),
        center: sd.center,
        zoom: Math.min(maxz - 0.05, sd.zoom + ZOOM_COMP),
        pitch: sd.pitch == null ? 26 : sd.pitch,
        bearing: sd.bearing == null ? 0 : sd.bearing,
      });

      await new Promise((resolve) => {
        if (map.loaded()) return resolve();
        map.once("load", resolve);
        setTimeout(resolve, 15000);
      });

      // Wait until all Esri raster tiles are 100% loaded
      const t0 = performance.now();
      while (performance.now() - t0 < 18000) {
        if (!map.areTilesLoaded || map.areTilesLoaded()) break;
        await waitMs(80);
      }
      await waitMs(450);

      const snap = document.createElement("canvas");
      snap.width = SRC_W;
      snap.height = SRC_H;
      const sCtx = snap.getContext("2d");

      for (let attempt = 0; attempt < 4; attempt++) {
        if (map._render) map._render();
        await waitRaf();
        sCtx.clearRect(0, 0, SRC_W, SRC_H);
        sCtx.drawImage(map.getCanvas(), 0, 0, SRC_W, SRC_H);
        const luma = sampleMeanLuma(snap);
        if (luma >= 10.0) break;
        await waitMs(850);
      }

      const st = {
        idx,
        map,
        snap,
        curEff: BASE_EFF,
        curTx: STAGE_W / 2 - (SRC_W / 2) * BASE_EFF,
        curTy: STAGE_H / 2 - (SRC_H / 2) * BASE_EFF,
        project(ll) {
          const raw = map.project(ll);
          return { x: raw.x * st.curEff + st.curTx, y: raw.y * st.curEff + st.curTy };
        },
      };
      st.kit = makeKit(ctx, st);
      return st;
    }

    function applyAffineState(st, item) {
      const sc = Math.max(1.0, Number(item.scale) || 1.0);
      const eff = BASE_EFF * sc;
      let ax = SRC_W / 2;
      let ay = SRC_H / 2;
      if (item.focusLL) {
        const raw = st.map.project(item.focusLL);
        ax = raw.x;
        ay = raw.y;
      }
      const panX = Number(item.panX) || 0;
      const panY = Number(item.panY) || 0;
      const rawTx = STAGE_W / 2 + panX - ax * eff;
      const rawTy = STAGE_H / 2 + panY - ay * eff;
      // Strict edge clamp guarantees ZERO black margin while keeping full IEEE-754 float precision
      const minTx = STAGE_W - SRC_W * eff;
      const minTy = STAGE_H - SRC_H * eff;
      st.curEff = eff;
      st.curTx = clamp(rawTx, minTx, 0);
      st.curTy = clamp(rawTy, minTy, 0);
    }

    function seek(sec) {
      const t = clamp(Number(sec) || 0, 0, PAGE_LEN);
      try {
        if (window.__READY__) {
          const stateList = cfg.getStageStates(t, PAGE_LEN, qs) || [];
          bgCtx.setTransform(1, 0, 0, 1, 0, 0);
          bgCtx.globalAlpha = 1;
          bgCtx.fillStyle = "#080C14";
          bgCtx.fillRect(0, 0, STAGE_W, STAGE_H);
          bgCtx.imageSmoothingEnabled = true;
          bgCtx.imageSmoothingQuality = "high";

          let primary = stages[0];
          for (let i = 0; i < stateList.length; i++) {
            const item = stateList[i];
            const st = stages[item.idx];
            if (!st) continue;
            applyAffineState(st, item);
            const alpha = clamp(item.alpha == null ? 1 : item.alpha, 0, 1);
            if (alpha > 0.002) {
              bgCtx.setTransform(st.curEff, 0, 0, st.curEff, st.curTx, st.curTy);
              bgCtx.globalAlpha = alpha;
              bgCtx.drawImage(st.snap, 0, 0);
              if (alpha >= 0.5) primary = st;
            }
          }
          bgCtx.setTransform(1, 0, 0, 1, 0, 0);
          bgCtx.globalAlpha = 1;

          ctx.setTransform(1, 0, 0, 1, 0, 0);
          ctx.globalAlpha = 1;
          ctx.clearRect(0, 0, STAGE_W, STAGE_H);
          cfg.draw(t, {
            ctx,
            stages,
            map: primary,
            kit: primary ? primary.kit : null,
            qs,
            PAGE_LEN,
            sceneLayer,
            brandLayer,
            epSubEl,
          });
        }
      } catch (e) {
        window.__ERR__ = String(e && e.stack ? e.stack : e);
      }
    }

    window.seekTo = seek;
    window.__SEEK__ = seek;
    window.__WAIT_TILES__ = () => Promise.resolve(true);

    (async () => {
      try {
        const defs = cfg.stages || [];
        for (let i = 0; i < defs.length; i++) {
          stages.push(await buildStage(defs[i], i));
        }
        window.__READY__ = true;
        seek(0);
      } catch (e) {
        window.__ERR__ = String(e && e.stack ? e.stack : e);
      }
    })();
  }

  function initScene(cfg) {
    const qs = new URLSearchParams(location.search);
    const PAGE_LEN = Number(qs.get("len")) || cfg.defaultLen || 20.0;
    injectChromeDOM(cfg.chapterIdx || 0, cfg.epSub);

    const cv = document.getElementById("hud");
    const ctx = cv.getContext("2d");
    const sceneLayer = document.getElementById("scene-layer");
    const brandLayer = document.getElementById("brand-layer");
    const epSubEl = document.getElementById("ep-sub");

    const map = new maplibregl.Map({
      container: "map",
      interactive: false,
      attributionControl: false,
      fadeDuration: 0,
      style: makeSatStyle(cfg.maxzoom, cfg.brightMax, cfg.saturation, cfg.contrast),
      center: cfg.initCam.center,
      zoom: cfg.initCam.zoom,
      pitch: cfg.initCam.pitch || 26,
      bearing: cfg.initCam.bearing || 0,
    });

    const map2El = document.getElementById("map2");
    let map2 = null;
    let kit2 = null;
    if (cfg.dualMap) {
      const dm = cfg.dualMap;
      map2 = new maplibregl.Map({
        container: "map2",
        interactive: false,
        attributionControl: false,
        fadeDuration: 0,
        style: makeSatStyle(
          dm.maxzoom == null ? cfg.maxzoom : dm.maxzoom,
          dm.brightMax == null ? cfg.brightMax : dm.brightMax,
          dm.saturation == null ? cfg.saturation : dm.saturation,
          dm.contrast == null ? cfg.contrast : dm.contrast
        ),
        center: dm.initCam.center,
        zoom: dm.initCam.zoom,
        pitch: dm.initCam.pitch || 26,
        bearing: dm.initCam.bearing || 0,
      });
      kit2 = makeKit(ctx, map2);
    } else if (map2El) {
      map2El.style.display = "none";
    }

    const kit = makeKit(ctx, map);
    let ready1 = false;
    let ready2 = !map2;
    let ready = false;
    window.__ERR__ = "";
    window.__SIM_LEN__ = PAGE_LEN;

    function seek(sec) {
      const t = clamp(Number(sec) || 0, 0, PAGE_LEN);
      try {
        if (ready) {
          const cam = cfg.getCamera(t, PAGE_LEN, qs);
          map.jumpTo(cam);
          if (map._render) map._render();
          if (map2 && cfg.dualMap) {
            const d2 = cfg.dualMap.getCameraAndOpacity(t, PAGE_LEN, qs);
            map2El.style.opacity = String(clamp(d2.opacity, 0, 1));
            map2.jumpTo(d2.cam);
            if (map2._render) map2._render();
          }
        }
        ctx.setTransform(1, 0, 0, 1, 0, 0);
        ctx.globalAlpha = 1;
        ctx.clearRect(0, 0, STAGE_W, STAGE_H);
        cfg.draw(t, { ctx, map, map2, kit, kit2, qs, PAGE_LEN, sceneLayer, brandLayer, epSubEl });
      } catch (e) {
        window.__ERR__ = String(e && e.stack ? e.stack : e);
      }
    }

    function maybeReady() {
      if (ready1 && ready2 && !ready) {
        ready = true;
        window.__READY__ = true;
        seek(0);
      }
    }

    map.on("load", () => { ready1 = true; maybeReady(); });
    if (map2) map2.on("load", () => { ready2 = true; maybeReady(); });

    window.seekTo = seek;
    window.__SEEK__ = seek;
    window.__WAIT_TILES__ = (ms = 8000) =>
      new Promise((res) => {
        const allLoaded = () =>
          (!map.areTilesLoaded || map.areTilesLoaded()) &&
          (!map2 || !map2.areTilesLoaded || map2.areTilesLoaded());
        if (allLoaded()) return res(true);
        const t0 = performance.now();
        const iv = setInterval(() => {
          if (allLoaded() || performance.now() - t0 > ms) {
            clearInterval(iv);
            res(true);
          }
        }, 60);
      });
  }

  return {
    STAGE_W, STAGE_H, SAFE, COLORS, SANS, MONO,
    clamp, lerp, easeOut, easeInOut, easeOutBack, slerpGeo,
    initScene, initAffineScene,
  };
})();
