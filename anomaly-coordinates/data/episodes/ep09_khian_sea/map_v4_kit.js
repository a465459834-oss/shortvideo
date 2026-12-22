/* EP.09 v4 Phase B — Timeline-Driven 6-Layer Map Kit (16:9 inside 9:16)
 *
 * Upgraded per final visual spec:
 *   - 5-chapter top navigation bar: 01 毒灰死账 | 02 七港封锁 | 03 海地破防 | 04 公海盲区 | 05 规则补丁
 *   - Zero decorative English filler in tactical cards; 1.4x larger Chinese numbers & verdicts
 *   - 100% driven by ep09_timeline.json trigger timestamps injected via URL params
 *   - Strict inner 85% safe zone (X: 40..915, Y: 36..522) above single-line bottom subtitles
 */
window.DME4 = (function () {
  "use strict";

  const STAGE_W = 1080;
  const STAGE_H = 608;
  const SAFE = { x0: 72, x1: 900, y0: 64, y1: 520 };

  const COLORS = {
    bg: "#05070B",
    gold: "#F5C542",
    amber: "#FFB800",
    amberHi: "#FFE082",
    red: "#D93829",
    redHi: "#FF4238",
    green: "#45C466",
    cyan: "#00E5A8",
    blue: "#38BDF8",
    white: "#FFFFFF",
    muted: "rgba(226, 232, 240, 0.78)",
    panelBg: "rgba(13, 18, 28, 0.86)",
    panelBorder: "rgba(245, 197, 66, 0.48)",
  };

  const SANS = "'Microsoft YaHei', 'PingFang SC', sans-serif";
  const MONO = "'Consolas', 'JetBrains Mono', monospace";
  const CHAPTERS = ["01 毒灰死账", "02 七港封锁", "03 海地破防", "04 公海盲区", "05 规则补丁"];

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
        color: rgba(245, 197, 66, 0.65);
      }
      #chapter-bar {
        position: absolute; top: 598px; left: 72px; right: 72px; height: 48px;
        display: flex; align-items: center; justify-content: space-between;
        padding: 0 6px;
        border-top: 1px solid rgba(255, 255, 255, 0.10);
      }
      .ch-item {
        position: relative; flex: 1; text-align: center;
        font: 700 21px/46px ${SANS}; letter-spacing: 1px;
        color: rgba(255, 255, 255, 0.34);
      }
      .ch-item.past { color: rgba(255, 255, 255, 0.56); }
      .ch-item.active {
        color: #FFFFFF;
        text-shadow: 0 0 16px rgba(245, 197, 66, 0.55);
      }
      .ch-item.active::after {
        content: ""; position: absolute; left: 10%; right: 10%; bottom: 2px; height: 3px;
        background: linear-gradient(90deg, rgba(245,197,66,0.12), #F5C542, rgba(245,197,66,0.12));
        border-radius: 2px;
      }
      .ch-sep {
        width: 1px; height: 16px; background: rgba(255, 255, 255, 0.16); flex: 0 0 1px;
      }
      #stage-16x9 {
        position: absolute; left: 0; top: 656px; width: 1080px; height: 608px;
        overflow: hidden; background: #091019;
        border-top: 1px solid rgba(245, 197, 66, 0.30);
        border-bottom: 1px solid rgba(245, 197, 66, 0.30);
      }
      #scene-layer {
        position: absolute; inset: 0; width: 1080px; height: 608px;
        transform: translate3d(0, 0, 0);
        will-change: transform, filter;
      }
      #map, #map2 {
        position: absolute; inset: 0; width: 1080px; height: 608px;
        transform: translate3d(0, 0, 0);
      }
      #map { z-index: 1; }
      #map2 { z-index: 2; opacity: 0; pointer-events: none; }
      .maplibregl-ctrl-attrib, .maplibregl-ctrl-logo { display: none !important; }
      #vignette {
        position: absolute; inset: 0; z-index: 5; pointer-events: none;
        background:
          radial-gradient(98% 92% at 48% 50%, rgba(10,16,26,0.0) 48%, rgba(4,7,12,0.56) 100%),
          linear-gradient(180deg, rgba(5,8,14,0.42) 0%, rgba(5,8,14,0.0) 15%, rgba(5,8,14,0.0) 78%, rgba(5,8,14,0.68) 100%);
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
        <div id="ep-eyebrow">
          <span>经纬卷宗 · 第 09 期</span>
          <span>${epSub || "基安海号 · 1986—2002"}</span>
        </div>
        <div id="chapter-bar">${barHtml}</div>
        <div id="stage-16x9">
          <div id="scene-layer">
            <div id="map"></div>
            <div id="map2"></div>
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
      ctx.fillStyle = opts.fill || "rgba(245, 197, 66, 0.24)";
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
      ctx.fillStyle = opts.fill || "rgba(217, 56, 41, 0.16)";
      ctx.fill();
      ctx.save();
      ctx.clip();
      ctx.strokeStyle = opts.stripe || "rgba(255, 66, 56, 0.28)";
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
      ctx.strokeStyle = opts.stroke || "rgba(255, 66, 56, 0.88)";
      ctx.lineWidth = 2.2;
      ctx.setLineDash([7, 6]);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.restore();
    }

    function drawArc(llA, llB, prog, opts) {
      opts = opts || {};
      prog = clamp(prog, 0, 1);
      if (prog <= 0.005) return null;
      const steps = opts.steps || 48;
      const drawn = Math.max(1, Math.floor(steps * prog));
      const color = opts.color || COLORS.gold;
      const lift = opts.lift == null ? 36 : opts.lift;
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
      if (opts.groundShadow) {
        ctx.save();
        ctx.strokeStyle = "rgba(0, 229, 168, 0.28)";
        ctx.lineWidth = 1.6;
        ctx.setLineDash([5, 6]);
        ctx.beginPath();
        for (let i = 0; i <= drawn; i++) {
          const p = map.project(slerpGeo(llA, llB, i / steps));
          i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y);
        }
        ctx.stroke();
        ctx.restore();
      }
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

      if (opts.arrow && prog > 0.12) {
        const hl = opts.arrowSize || 12;
        ctx.fillStyle = color;
        ctx.beginPath();
        ctx.moveTo(head[0], head[1]);
        ctx.lineTo(head[0] - hl * Math.cos(ang - 0.42), head[1] - hl * Math.sin(ang - 0.42));
        ctx.lineTo(head[0] - hl * Math.cos(ang + 0.42), head[1] - hl * Math.sin(ang + 0.42));
        ctx.closePath();
        ctx.fill();
      }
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

      const col = opts.color || COLORS.blue;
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

    function drawShipIcon(x, y, ang, opts) {
      opts = opts || {};
      const sc = opts.scale || 1;
      const col = opts.color || COLORS.gold;
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(ang);
      ctx.scale(sc, sc);
      ctx.fillStyle = "#0F172A";
      ctx.strokeStyle = col;
      ctx.lineWidth = 2.2;
      ctx.shadowColor = col;
      ctx.shadowBlur = 12;
      ctx.beginPath();
      ctx.moveTo(-17, -6.5);
      ctx.lineTo(9, -6.5);
      ctx.lineTo(19, 0);
      ctx.lineTo(9, 6.5);
      ctx.lineTo(-17, 6.5);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#E2E8F0";
      ctx.fillRect(-13, -3.5, 5, 7);
      ctx.restore();
    }

    function drawPulse(x, y, color, t, opts) {
      opts = opts || {};
      const maxR = opts.maxR || 48;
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

      ctx.shadowColor = "rgba(0,0,0,0.75)";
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
        ctx.fillStyle = "rgba(255,255,255,0.90)";
        ctx.font = `700 14px ${SANS}`;
        ctx.fillText(sub, px + 12, py + ph - 11);
      }
      ctx.restore();
    }

    function drawPortBlockadeStamp(x, y, name, slamProg, opts) {
      opts = opts || {};
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      const sc = lerp(1.75, 1.0, easeOutBack(clamp(slamProg, 0, 1)));
      const compact = !!opts.compact;
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.translate(x, y);
      ctx.scale(sc, sc);
      ctx.fillStyle = "rgba(18, 6, 8, 0.90)";
      ctx.strokeStyle = COLORS.redHi;
      ctx.lineWidth = compact ? 2.2 : 3.0;
      ctx.shadowColor = COLORS.redHi;
      ctx.shadowBlur = compact ? 8 : 16;
      const rad = compact ? 10 : 14;
      ctx.beginPath();
      ctx.arc(0, 0, rad, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.shadowBlur = 0;
      ctx.strokeStyle = "#FFFFFF";
      ctx.lineWidth = compact ? 2.0 : 2.6;
      const xr = compact ? 4.2 : 5.6;
      ctx.beginPath();
      ctx.moveTo(-xr, -xr); ctx.lineTo(xr, xr);
      ctx.moveTo(xr, -xr); ctx.lineTo(-xr, xr);
      ctx.stroke();
      ctx.restore();

      if (name) {
        ctx.save();
        ctx.globalAlpha = alpha;
        ctx.font = `800 ${compact ? 16 : 20}px ${SANS}`;
        ctx.fillStyle = compact ? "rgba(255, 220, 214, 0.92)" : "#FFFFFF";
        ctx.shadowColor = "rgba(0,0,0,0.98)";
        ctx.shadowBlur = 10;
        ctx.textAlign = opts.align || "left";
        ctx.fillText(name, x + (opts.dx == null ? 16 : opts.dx), y + (opts.dy == null ? 6 : opts.dy));
        ctx.restore();
      }
    }

    function drawFrostedCard(x, y, w, h, opts) {
      opts = opts || {};
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      if (alpha <= 0.02) return;
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.shadowColor = "rgba(0, 0, 0, 0.72)";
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
      const rot = opts.rot == null ? -0.09 : opts.rot;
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

      ctx.fillStyle = opts.fillBg || "rgba(18, 6, 8, 0.80)";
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
      drawArc,
      drawPolylineGeo,
      drawShipIcon,
      drawPulse,
      drawPill,
      drawPortBlockadeStamp,
      drawFrostedCard,
      drawStamp,
      drawStatPopup,
    };
  }

  function initScene(cfg) {
    const qs = new URLSearchParams(location.search);
    const PAGE_LEN = Number(qs.get("len")) || cfg.defaultLen || 20.0;
    injectChromeDOM(cfg.chapterIdx || 0, cfg.epSub);

    const cv = document.getElementById("hud");
    const ctx = cv.getContext("2d");
    const sceneLayer = document.getElementById("scene-layer");
    const brandLayer = document.getElementById("brand-layer");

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
            maxzoom: maxz || 11,
          },
        },
        layers: [
          {
            id: "sat",
            type: "raster",
            source: "sat",
            paint: {
              "raster-fade-duration": 0,
              "raster-brightness-min": 0.04,
              "raster-brightness-max": brightMax == null ? 0.74 : brightMax,
              "raster-saturation": saturation == null ? -0.44 : saturation,
              "raster-contrast": contrast == null ? 0.24 : contrast,
            },
          },
        ],
      };
    }

    const map = new maplibregl.Map({
      container: "map",
      interactive: false,
      attributionControl: false,
      fadeDuration: 0,
      style: makeSatStyle(cfg.maxzoom, cfg.brightMax, cfg.saturation, cfg.contrast),
      center: cfg.initCam.center,
      zoom: cfg.initCam.zoom,
      pitch: cfg.initCam.pitch || 24,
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
        pitch: dm.initCam.pitch || 24,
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
        cfg.draw(t, { ctx, map, map2, kit, kit2, qs, PAGE_LEN, sceneLayer, brandLayer });
        // Continuous subtle sonar telemetry pulse so no scene ever stalls into duplicate freeze frames
        ctx.save();
        const progX = 72 + ((t * 48) % (STAGE_W - 144));
        const g = ctx.createLinearGradient(progX - 36, 0, progX + 36, 0);
        g.addColorStop(0, "rgba(245, 197, 66, 0)");
        g.addColorStop(0.5, "rgba(245, 197, 66, 0.42)");
        g.addColorStop(1, "rgba(245, 197, 66, 0)");
        ctx.fillStyle = g;
        ctx.fillRect(progX - 36, STAGE_H - 4, 72, 3);
        ctx.restore();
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

    map.on("load", () => {
      ready1 = true;
      maybeReady();
    });
    if (map2) {
      map2.on("load", () => {
        ready2 = true;
        maybeReady();
      });
    }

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
    STAGE_W,
    STAGE_H,
    SAFE,
    COLORS,
    SANS,
    MONO,
    clamp,
    lerp,
    easeOut,
    easeInOut,
    easeOutBack,
    slerpGeo,
    initScene,
  };
})();
