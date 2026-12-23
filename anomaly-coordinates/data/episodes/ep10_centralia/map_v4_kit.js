/* EP.10 v4 Phase B — Timeline-Driven 6-Layer Tactical Map Kit (16:9 inside 9:16)
 *
 * 5-Chapter Bar: 01 寂静岭原型 | 02 火种入地 | 03 地下迷宫 | 04 地表反扑 | 05 行政抹除
 * Includes dualMap preloaded cross-dissolve support (zero black-ocean/unloaded-tile void).
 */
window.DME10 = (function () {
  "use strict";

  const STAGE_W = 1080;
  const STAGE_H = 608;
  const SAFE = { x0: 40, x1: 916, y0: 36, y1: 520 };

  const COLORS = {
    bg: "#05070B",
    gold: "#F5C542",
    amber: "#FFB800",
    amberHi: "#FFE082",
    ember: "#FF5E1A",
    red: "#D93829",
    redHi: "#FF4238",
    green: "#45C466",
    cyan: "#00E5A8",
    blue: "#38BDF8",
    white: "#FFFFFF",
    muted: "rgba(226, 232, 240, 0.80)",
    panelBg: "rgba(11, 15, 24, 0.88)",
    panelBorder: "rgba(245, 197, 66, 0.48)",
  };

  const SANS = "'Microsoft YaHei', 'PingFang SC', sans-serif";
  const MONO = "'Consolas', 'JetBrains Mono', monospace";
  const CHAPTERS = ["01 寂静岭原型", "02 火种入地", "03 地下迷宫", "04 地表反扑", "05 行政抹除"];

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
      #stage-bin {
        position: absolute; left: 0; top: 0; width: 2160px; height: 1216px;
        z-index: 0; pointer-events: none; overflow: hidden; opacity: 0.001;
      }
      #chrome-cover {
        position: absolute; inset: 0; z-index: 2; background: #05070B;
      }
      #stage-16x9 {
        position: absolute; left: 0; top: 656px; width: 1080px; height: 608px;
        overflow: hidden; background: #0B1018;
        border-top: 1px solid rgba(245, 197, 66, 0.30);
        border-bottom: 1px solid rgba(245, 197, 66, 0.30);
        transform: translate3d(0, 0, 0);
        backface-visibility: hidden;
      }
      #scene-layer {
        position: absolute; inset: 0; width: 1080px; height: 608px;
        transform: translate3d(0, 0, 0) scale(1);
        transform-origin: center center;
        will-change: transform, filter;
        backface-visibility: hidden;
      }
      #bg-canvas {
        position: absolute; inset: 0; width: 1080px; height: 608px;
        z-index: 1; pointer-events: none;
        transform: translate3d(0, 0, 0);
        backface-visibility: hidden;
      }
      .maplibregl-ctrl-attrib, .maplibregl-ctrl-logo { display: none !important; }
      #vignette {
        position: absolute; inset: 0; z-index: 5; pointer-events: none;
        background:
          radial-gradient(98% 92% at 48% 50%, rgba(10,16,26,0.0) 52%, rgba(4,7,12,0.50) 100%),
          linear-gradient(180deg, rgba(5,8,14,0.38) 0%, rgba(5,8,14,0.0) 16%, rgba(5,8,14,0.0) 78%, rgba(5,8,14,0.68) 100%);
      }
      #hud {
        position: absolute; inset: 0; z-index: 12; pointer-events: none;
        transform: translate3d(0, 0, 0);
        will-change: transform;
        backface-visibility: hidden;
      }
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
            <span>经纬卷宗 · 第 10 期</span>
            <span>${epSub || "美国宾州森特勒利亚 · 40.80°N 76.34°W"}</span>
          </div>
          <div id="chapter-bar">${barHtml}</div>
          <div id="stage-16x9">
            <div id="scene-layer">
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
    // Cache integer-locked screen positions for each pill box so text NEVER sub-pixel shimmers while map pans!
    const pillBoxCache = Object.create(null);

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

    function drawRegionGlow(lonLatRing, opts) {
      opts = opts || {};
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      if (alpha <= 0.01) return;
      const pts = lonLatRing.map((ll) => map.project(ll));
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.beginPath();
      pts.forEach((p, idx) => (idx === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
      ctx.closePath();
      ctx.fillStyle = opts.fill || "rgba(245, 197, 66, 0.22)";
      ctx.fill();
      ctx.strokeStyle = opts.stroke || COLORS.gold;
      ctx.lineWidth = opts.lineWidth || 2.8;
      ctx.shadowColor = opts.glow || opts.stroke || COLORS.gold;
      ctx.shadowBlur = opts.blur == null ? 16 : opts.blur;
      ctx.stroke();
      ctx.restore();
    }

    function drawHazardZone(centerLonLat, rxPx, ryPx, opts) {
      opts = opts || {};
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      if (alpha <= 0.01) return;
      const p = map.project(centerLonLat);
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.beginPath();
      ctx.ellipse(p.x, p.y, rxPx, ryPx, opts.rot || 0, 0, Math.PI * 2);
      ctx.fillStyle = opts.fill || "rgba(255, 72, 32, 0.22)";
      ctx.fill();
      ctx.save();
      ctx.clip();
      ctx.strokeStyle = opts.stripe || "rgba(255, 120, 48, 0.34)";
      ctx.lineWidth = 1.6;
      const span = Math.max(rxPx, ryPx) * 2.2;
      for (let d = -span; d <= span; d += 14) {
        ctx.beginPath();
        ctx.moveTo(p.x + d - span, p.y + span);
        ctx.lineTo(p.x + d + span, p.y - span);
        ctx.stroke();
      }
      ctx.restore();
      ctx.beginPath();
      ctx.ellipse(p.x, p.y, rxPx, ryPx, opts.rot || 0, 0, Math.PI * 2);
      ctx.strokeStyle = opts.stroke || "rgba(255, 90, 40, 0.90)";
      ctx.lineWidth = 2.2;
      ctx.setLineDash([7, 6]);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.restore();
    }

    function drawEmberGlow(x, y, rad, alpha, t) {
      if (alpha <= 0.01) return;
      const pulse = 0.88 + 0.12 * Math.sin(t * 5.2 + x * 0.03);
      const r = rad * pulse;
      ctx.save();
      ctx.globalAlpha = alpha;
      const g = ctx.createRadialGradient(x, y, 2, x, y, r);
      g.addColorStop(0, "rgba(255, 224, 130, 0.92)");
      g.addColorStop(0.28, "rgba(255, 94, 26, 0.72)");
      g.addColorStop(0.65, "rgba(217, 56, 41, 0.34)");
      g.addColorStop(1, "rgba(217, 56, 41, 0)");
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    function drawSmokePlume(x, y, h, alpha, t, seed) {
      if (alpha <= 0.01) return;
      seed = seed || 0;
      ctx.save();
      for (let i = 0; i < 6; i++) {
        const ph = (t * 0.34 + i / 6 + seed * 0.17) % 1;
        const px = x + Math.sin(ph * 4.5 + seed) * (8 + ph * 18) + ph * 16;
        const py = y - ph * h;
        const pr = 7 + ph * 26;
        const pa = Math.sin(ph * Math.PI) * 0.34 * alpha;
        const g = ctx.createRadialGradient(px, py, 1, px, py, pr);
        g.addColorStop(0, `rgba(226, 232, 240, ${pa})`);
        g.addColorStop(1, "rgba(226, 232, 240, 0)");
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(px, py, pr, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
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
      ctx.globalAlpha = opts.alpha == null ? 1 : opts.alpha;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.strokeStyle = color;
      ctx.lineWidth = (opts.width || 3.6) * 2.4;
      ctx.globalAlpha *= 0.22;
      ctx.beginPath();
      pts.forEach((pt, i) => (i === 0 ? ctx.moveTo(pt[0], pt[1]) : ctx.lineTo(pt[0], pt[1])));
      ctx.stroke();

      ctx.globalAlpha = opts.alpha == null ? 1 : opts.alpha;
      ctx.strokeStyle = color;
      ctx.lineWidth = opts.width || 3.6;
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

      const col = opts.color || COLORS.ember;
      ctx.save();
      ctx.globalAlpha = opts.alpha == null ? 1 : opts.alpha;
      ctx.strokeStyle = col;
      ctx.lineWidth = opts.width || 3.8;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      if (opts.dashed) {
        ctx.setLineDash(opts.dashed);
        if (opts.t) ctx.lineDashOffset = -opts.t * 28;
      }
      ctx.shadowColor = col;
      ctx.shadowBlur = opts.blur == null ? 12 : opts.blur;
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
      const pw = Math.ceil(Math.max(tw, sw) + 24);
      const ph = Math.ceil(sub ? size + 26 : size + 14);

      // Lock pill box to exact integer screen pixels on first appearance so hinted text NEVER jitters/shimmers;
      // only the thin leader line tip (ax, ay) glides smoothly with the moving map pin!
      const cacheKey = `${text}|${sub}|${dx}|${dy}`;
      let px, py;
      if (pillBoxCache[cacheKey]) {
        px = pillBoxCache[cacheKey].px;
        py = pillBoxCache[cacheKey].py;
      } else {
        px = ax + dx - (dx < 0 ? pw : 0);
        py = ay + dy - ph / 2;
        px = Math.round(clamp(px, SAFE.x0, SAFE.x1 - pw));
        py = Math.round(clamp(py, SAFE.y0, SAFE.y1 - ph));
        pillBoxCache[cacheKey] = { px, py };
      }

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
      ctx.fillText(text, px + 12, Math.round(sub ? py + 16 : py + ph / 2));
      if (sub) {
        ctx.fillStyle = "rgba(255,255,255,0.92)";
        ctx.font = `700 14px ${SANS}`;
        ctx.fillText(sub, px + 12, Math.round(py + ph - 11));
      }
      ctx.restore();
    }

    function drawXBadge(x, y, slamProg, opts) {
      opts = opts || {};
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      const sc = lerp(1.75, 1.0, easeOutBack(clamp(slamProg, 0, 1)));
      const rad = opts.rad || 14;
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.translate(x, y);
      ctx.scale(sc, sc);
      ctx.fillStyle = "rgba(20, 6, 8, 0.92)";
      ctx.strokeStyle = COLORS.redHi;
      ctx.lineWidth = 2.8;
      ctx.shadowColor = COLORS.redHi;
      ctx.shadowBlur = 14;
      ctx.beginPath();
      ctx.arc(0, 0, rad, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.shadowBlur = 0;
      ctx.strokeStyle = "#FFFFFF";
      ctx.lineWidth = 2.6;
      const xr = rad * 0.44;
      ctx.beginPath();
      ctx.moveTo(-xr, -xr); ctx.lineTo(xr, xr);
      ctx.moveTo(xr, -xr); ctx.lineTo(-xr, xr);
      ctx.stroke();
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
      const rot = opts.rot == null ? -0.08 : opts.rot;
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

      ctx.fillStyle = opts.fillBg || "rgba(18, 6, 8, 0.84)";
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
      ctx.font = `900 ${opts.size || 62}px ${SANS}`;
      ctx.fillStyle = opts.color || COLORS.gold;
      ctx.fillText(val, x, y);
      if (sub) {
        ctx.font = `800 ${opts.subSize || 23}px ${SANS}`;
        ctx.fillStyle = "#FFFFFF";
        ctx.fillText(sub, x, y + 32);
      }
      ctx.restore();
    }

    return {
      rr,
      drawRegionGlow,
      drawHazardZone,
      drawEmberGlow,
      drawSmokePlume,
      drawArc,
      drawPolylineGeo,
      drawPulse,
      drawPill,
      drawXBadge,
      drawFrostedCard,
      drawStamp,
      drawStatPopup,
    };
  }

  function initScene(cfg) {
    const qs = new URLSearchParams(location.search);
    const PAGE_LEN = Number(qs.get("len")) || cfg.defaultLen || 20.0;
    injectChromeDOM(cfg.chapterIdx || 0, cfg.epSub);

    const bgCv = document.getElementById("bg-canvas");
    const bgCtx = bgCv.getContext("2d");
    const cv = document.getElementById("hud");
    const ctx = cv.getContext("2d");
    const sceneLayer = document.getElementById("scene-layer");
    const brandLayer = document.getElementById("brand-layer");
    const stageBin = document.getElementById("stage-bin");

    // 2x supersampled offscreen snapshot + continuous floating-point affine transform
    // Completely eliminates MapLibre per-frame jumpTo() tile-snapping micro-jitter!
    const SNAP_W = 2160;
    const SNAP_H = 1216;
    const BLEED = 1.24;
    const BASE_EFF = (STAGE_W / SNAP_W) * BLEED;
    const ZOOM_COMP = Math.log2(1 / BASE_EFF);

    const waitMs = (ms) => new Promise((r) => setTimeout(r, ms));
    const waitRaf = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));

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
            maxzoom: maxz || 14,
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
              "raster-saturation": saturation == null ? -0.32 : saturation,
              "raster-contrast": contrast == null ? 0.22 : contrast,
            },
          },
        ],
      };
    }

    function sampleMeanLuma(canvas) {
      const sCtx = canvas.getContext("2d", { willReadFrequently: true });
      const data = sCtx.getImageData(0, 0, SNAP_W, SNAP_H).data;
      let sum = 0, cnt = 0;
      for (let y = 120; y < SNAP_H - 120; y += 64) {
        for (let x = 120; x < SNAP_W - 120; x += 64) {
          const idx = (y * SNAP_W + x) * 4;
          sum += 0.299 * data[idx] + 0.587 * data[idx + 1] + 0.114 * data[idx + 2];
          cnt++;
        }
      }
      return cnt ? sum / cnt : 0;
    }

    function analyzeCamRange(getCamFn, fallbackCam) {
      let minZ = fallbackCam.zoom;
      let sumLon = 0, sumLat = 0, sumPitch = 0, sumBear = 0, n = 0;
      for (let i = 0; i <= 24; i++) {
        const c = getCamFn((PAGE_LEN * i) / 24);
        if (!c || !c.center) continue;
        minZ = Math.min(minZ, c.zoom);
        sumLon += c.center[0];
        sumLat += c.center[1];
        sumPitch += (c.pitch == null ? (fallbackCam.pitch || 26) : c.pitch);
        sumBear += (c.bearing == null ? (fallbackCam.bearing || 0) : c.bearing);
        n++;
      }
      return {
        minZoom: minZ,
        center: n ? [sumLon / n, sumLat / n] : fallbackCam.center,
        pitch: n ? sumPitch / n : (fallbackCam.pitch || 26),
        bearing: n ? sumBear / n : (fallbackCam.bearing || 0),
      };
    }

    async function buildSnapStage(spec, getCamFn) {
      const stats = analyzeCamRange(getCamFn, spec.initCam);
      const div = document.createElement("div");
      div.style.cssText = `position:absolute;left:0;top:0;width:${SNAP_W}px;height:${SNAP_H}px;`;
      stageBin.appendChild(div);

      const maxz = spec.maxzoom == null ? 14 : spec.maxzoom;
      const snapZoom = Math.min(maxz - 0.05, stats.minZoom + ZOOM_COMP);
      const refMap = new maplibregl.Map({
        container: div,
        interactive: false,
        attributionControl: false,
        fadeDuration: 0,
        antialias: true,
        preserveDrawingBuffer: true,
        style: makeSatStyle(maxz, spec.brightMax, spec.saturation, spec.contrast),
        center: stats.center,
        zoom: snapZoom,
        pitch: stats.pitch,
        bearing: stats.bearing,
      });

      await new Promise((resolve) => {
        if (refMap.loaded()) return resolve();
        refMap.once("load", resolve);
        setTimeout(resolve, 15000);
      });
      const t0 = performance.now();
      while (performance.now() - t0 < 18000) {
        if (!refMap.areTilesLoaded || refMap.areTilesLoaded()) break;
        await waitMs(80);
      }
      await waitMs(350);

      const snap = document.createElement("canvas");
      snap.width = SNAP_W;
      snap.height = SNAP_H;
      const sCtx = snap.getContext("2d");
      for (let attempt = 0; attempt < 4; attempt++) {
        if (refMap._render) refMap._render();
        await waitRaf();
        sCtx.clearRect(0, 0, SNAP_W, SNAP_H);
        sCtx.drawImage(refMap.getCanvas(), 0, 0, SNAP_W, SNAP_H);
        if (sampleMeanLuma(snap) >= 12.0) break;
        await waitMs(650);
      }

      const st = {
        refMap,
        snap,
        snapZoom,
        curEff: BASE_EFF,
        curTx: STAGE_W / 2 - (SNAP_W / 2) * BASE_EFF,
        curTy: STAGE_H / 2 - (SNAP_H / 2) * BASE_EFF,
        applyCam(cam) {
          // Exact floating-point scale from snapZoom to target cam.zoom (zero tile-snapping!)
          const eff = Math.max(STAGE_W / SNAP_W, Math.pow(2, cam.zoom - st.snapZoom));
          const rawC = refMap.project(cam.center);
          st.curEff = eff;
          st.curTx = clamp(STAGE_W / 2 - rawC.x * eff, STAGE_W - SNAP_W * eff, 0);
          st.curTy = clamp(STAGE_H / 2 - rawC.y * eff, STAGE_H - SNAP_H * eff, 0);
        },
      };
      st.proxy = {
        project(ll) {
          const raw = refMap.project(ll);
          return { x: raw.x * st.curEff + st.curTx, y: raw.y * st.curEff + st.curTy };
        },
      };
      st.kit = makeKit(ctx, st.proxy);
      return st;
    }

    let st1 = null;
    let st2 = null;
    let ready = false;
    window.__ERR__ = "";
    window.__SIM_LEN__ = PAGE_LEN;
    window.__READY__ = false;

    function seek(sec) {
      const t = clamp(Number(sec) || 0, 0, PAGE_LEN);
      try {
        if (ready && st1) {
          const cam1 = cfg.getCamera(t, PAGE_LEN, qs);
          st1.applyCam(cam1);

          bgCtx.setTransform(1, 0, 0, 1, 0, 0);
          bgCtx.globalAlpha = 1;
          bgCtx.fillStyle = "#0B1018";
          bgCtx.fillRect(0, 0, STAGE_W, STAGE_H);
          bgCtx.imageSmoothingEnabled = true;
          bgCtx.imageSmoothingQuality = "high";

          let op2 = 0;
          if (st2 && cfg.dualMap) {
            const d2 = cfg.dualMap.getCameraAndOpacity(t, PAGE_LEN, qs);
            op2 = clamp(d2.opacity, 0, 1);
            st2.applyCam(d2.cam);
          }

          if (op2 < 0.998) {
            bgCtx.setTransform(st1.curEff, 0, 0, st1.curEff, st1.curTx, st1.curTy);
            bgCtx.globalAlpha = 1;
            bgCtx.drawImage(st1.snap, 0, 0);
          }
          if (st2 && op2 > 0.002) {
            bgCtx.setTransform(st2.curEff, 0, 0, st2.curEff, st2.curTx, st2.curTy);
            bgCtx.globalAlpha = op2;
            bgCtx.drawImage(st2.snap, 0, 0);
          }
          bgCtx.setTransform(1, 0, 0, 1, 0, 0);
          bgCtx.globalAlpha = 1;

          ctx.setTransform(1, 0, 0, 1, 0, 0);
          ctx.globalAlpha = 1;
          ctx.clearRect(0, 0, STAGE_W, STAGE_H);
          cfg.draw(t, {
            ctx,
            map: st1.proxy,
            map2: st2 ? st2.proxy : null,
            kit: st1.kit,
            kit2: st2 ? st2.kit : null,
            qs,
            PAGE_LEN,
            sceneLayer,
            brandLayer,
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
        st1 = await buildSnapStage(
          {
            initCam: cfg.initCam,
            maxzoom: cfg.maxzoom,
            brightMax: cfg.brightMax,
            saturation: cfg.saturation,
            contrast: cfg.contrast,
          },
          (t) => cfg.getCamera(t, PAGE_LEN, qs)
        );
        if (cfg.dualMap) {
          const dm = cfg.dualMap;
          st2 = await buildSnapStage(
            {
              initCam: dm.initCam,
              maxzoom: dm.maxzoom == null ? cfg.maxzoom : dm.maxzoom,
              brightMax: dm.brightMax == null ? cfg.brightMax : dm.brightMax,
              saturation: dm.saturation == null ? cfg.saturation : dm.saturation,
              contrast: dm.contrast == null ? cfg.contrast : dm.contrast,
            },
            (t) => dm.getCameraAndOpacity(t, PAGE_LEN, qs).cam
          );
        }
        ready = true;
        window.__READY__ = true;
        seek(0);
      } catch (e) {
        window.__ERR__ = String(e && e.stack ? e.stack : e);
      }
    })();
  }

  return {
    STAGE_W, STAGE_H, SAFE, COLORS, SANS, MONO,
    clamp, lerp, easeOut, easeInOut, easeOutBack, slerpGeo,
    initScene,
  };
})();
