/* EP.08 Marine Engineering Radar & Fluid Dynamics Visual Kit (Zero Black Boxes!)
 * Palette:
 *   - Deep-sea night-vision radar blue: #06101D
 *   - Laser cyan channel flow:          #00E5FF
 *   - Container safety orange:          #FF6B00
 *   - Alert crimson:                    #FF2A4B
 *   - Reopen emerald-cyan:              #00E5A8
 */
window.SuezRadar = (function () {
  "use strict";

  const STAGE_W = 1080;
  const STAGE_H = 608;
  const SAFE = { x0: 38, x1: 920, y0: 36, y1: 520 };

  const COLORS = {
    bg: "#040A14",
    radarBg: "#06101D",
    cyan: "#00E5FF",
    emerald: "#00E5A8",
    orange: "#FF6B00",
    amber: "#FFB800",
    crimson: "#FF2A4B",
    white: "#FFFFFF",
    ice: "rgba(210, 238, 255, 0.86)",
  };

  const SANS = "'Microsoft YaHei', 'PingFang SC', sans-serif";
  const MONO = "'Consolas', 'JetBrains Mono', monospace";
  const CHAPTERS = ["01 锁死全球", "02 咽喉死穴", "03 岸壁鬼尾", "04 全球瘫痪", "05 四重物理破局"];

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
        background: #040A14; font-family: ${SANS};
      }
      #frame-9x16 {
        position: relative; width: 1080px; height: 1920px; overflow: hidden;
        background: #040A14;
      }
      #ep-eyebrow {
        position: absolute; top: 562px; left: 40px; right: 40px; height: 26px;
        display: flex; align-items: center; justify-content: space-between;
        font: 700 16px/1 ${SANS}; letter-spacing: 2px;
        color: rgba(0, 229, 255, 0.78);
      }
      #chapter-bar {
        position: absolute; top: 598px; left: 24px; right: 24px; height: 48px;
        display: flex; align-items: center; justify-content: space-between;
        padding: 0 4px;
        border-top: 1px solid rgba(0, 229, 255, 0.16);
      }
      .ch-item {
        position: relative; flex: 1; text-align: center;
        font: 700 20px/46px ${SANS}; letter-spacing: 0.5px;
        color: rgba(180, 220, 245, 0.34);
      }
      .ch-item.past { color: rgba(180, 220, 245, 0.56); }
      .ch-item.active {
        color: #00E5FF;
        text-shadow: 0 0 18px rgba(0, 229, 255, 0.65);
      }
      .ch-item.active::after {
        content: ""; position: absolute; left: 8%; right: 8%; bottom: 2px; height: 3px;
        background: linear-gradient(90deg, rgba(0,229,255,0.1), #00E5FF, rgba(0,229,255,0.1));
        border-radius: 2px;
      }
      .ch-sep { width: 1px; height: 16px; background: rgba(0, 229, 255, 0.18); flex: 0 0 1px; }
      #stage-16x9 {
        position: absolute; left: 0; top: 656px; width: 1080px; height: 608px;
        overflow: hidden; background: #06101D;
        border-top: 1px solid rgba(0, 229, 255, 0.38);
        border-bottom: 1px solid rgba(0, 229, 255, 0.38);
      }
      #scene-layer {
        position: absolute; inset: 0; width: 1080px; height: 608px;
        will-change: filter;
      }
      /* 暖沙蓝海高对比海洋工程调色：深邃海军蓝水域 (#0B1E38) + 暖棕金暗调地形 (#3E3224)，告别死灰雪原感 */
      #map, #map2 {
        position: absolute; inset: 0; width: 1080px; height: 608px;
        filter: saturate(0.95) contrast(1.22) brightness(0.76) sepia(0.12);
      }
      #map { z-index: 1; }
      #map2 { z-index: 2; opacity: 0; pointer-events: none; }
      .maplibregl-ctrl-attrib, .maplibregl-ctrl-logo { display: none !important; }
      #radar-tint {
        position: absolute; inset: 0; z-index: 4; pointer-events: none;
        background:
          linear-gradient(180deg, rgba(11, 30, 56, 0.34) 0%, rgba(11, 30, 56, 0.08) 45%, rgba(6, 16, 29, 0.56) 100%),
          radial-gradient(96% 90% at 50% 50%, rgba(0, 229, 255, 0.0) 48%, rgba(4, 10, 20, 0.62) 100%);
      }
      #hud { position: absolute; inset: 0; z-index: 12; pointer-events: none; }
      #watermark {
        position: absolute; top: 12px; left: 22px; z-index: 18; pointer-events: none;
        font: 700 15px/1 ${SANS}; letter-spacing: 2px;
        color: rgba(0, 229, 255, 0.45);
        text-shadow: 0 1px 6px rgba(0, 0, 0, 0.95);
      }
      #brand-layer {
        position: absolute; inset: 0; z-index: 30; pointer-events: none;
        display: flex; flex-direction: column; align-items: center; justify-content: center;
        opacity: 0;
      }
      .brand-line {
        width: 460px; height: 2px;
        background: linear-gradient(90deg, rgba(212,175,55,0), rgba(212,175,55,0.92), rgba(212,175,55,0));
      }
      .brand-title {
        margin: 24px 0;
        font: 900 96px/1.1 ${SANS}; letter-spacing: 18px; padding-left: 18px;
        color: #D4AF37;
        text-shadow: 0 4px 32px rgba(0,0,0,0.98), 0 0 38px rgba(245,197,66,0.48), 0 0 14px rgba(255,224,130,0.30);
      }
    `;
    document.head.appendChild(style);

    const barHtml = CHAPTERS.map((label, idx) => {
      const cls = chapterIdx < 0 ? "ch-item" : (idx === chapterIdx ? "ch-item active" : idx < chapterIdx ? "ch-item past" : "ch-item");
      return `<div class="${cls}" data-ch="${idx}">${label}</div>`;
    }).join('<div class="ch-sep"></div>');

    document.body.innerHTML = `
      <div id="frame-9x16">
        <div id="ep-eyebrow">
          <span>经纬卷宗 · 第 08 期</span>
          <span id="ep-sub">${epSub || "苏伊士运河 · 30.02°N 32.58°E"}</span>
        </div>
        <div id="chapter-bar">${barHtml}</div>
        <div id="stage-16x9">
          <div id="scene-layer">
            <div id="map"></div>
            <div id="map2"></div>
            <div id="radar-tint"></div>
            <canvas id="hud" width="${STAGE_W}" height="${STAGE_H}"></canvas>
            <div id="watermark">经纬卷宗 · 海洋工程雷达</div>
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

  function setChapterActive(activeIdx) {
    document.querySelectorAll(".ch-item").forEach((el) => {
      const idx = Number(el.getAttribute("data-ch"));
      el.className = activeIdx < 0 ? "ch-item" : (idx === activeIdx ? "ch-item active" : idx < activeIdx ? "ch-item past" : "ch-item");
    });
  }

  function setChromeOpacity(a) {
    const s = String(clamp(a, 0, 1));
    const cb = document.getElementById("chapter-bar");
    const eb = document.getElementById("ep-eyebrow");
    const wm = document.getElementById("watermark");
    if (cb) cb.style.opacity = s;
    if (eb) eb.style.opacity = s;
    if (wm) wm.style.opacity = s;
  }

  function setSubText(txt) {
    const el = document.getElementById("ep-sub");
    if (el) el.textContent = txt;
  }

  function makeKit(ctx, map) {
    // Subtle marine radar HUD grid + rotating sweep + hydrodynamic micro-ripples
    function drawRadarBackdrop(t, opts) {
      opts = opts || {};
      const cx = opts.cx == null ? STAGE_W * 0.5 : opts.cx;
      const cy = opts.cy == null ? STAGE_H * 0.5 : opts.cy;
      const alpha = opts.alpha == null ? 0.22 : opts.alpha;
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.strokeStyle = "rgba(0, 229, 255, 0.24)";
      ctx.lineWidth = 1.0;
      for (let r = 110; r <= 440; r += 110) {
        ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.stroke();
      }
      // Subtle animated sonar sweep ray
      const ang = (t * 0.55) % (Math.PI * 2);
      const grad = ctx.createRadialGradient(cx, cy, 8, cx, cy, 420);
      grad.addColorStop(0, "rgba(0, 229, 255, 0.22)");
      grad.addColorStop(1, "rgba(0, 229, 255, 0.0)");
      ctx.fillStyle = grad;
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.arc(cx, cy, 420, ang - 0.22, ang);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    }

    // Borderless large neon stat + crisp subtitle (ZERO black boxes!)
    function drawNeonStat(val, sub, x, y, opts) {
      opts = opts || {};
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      if (alpha <= 0.02) return;
      const align = opts.align || "left";
      const col = opts.color || COLORS.cyan;
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.textAlign = align;
      ctx.textBaseline = "alphabetic";
      // Strong dark readability halo + neon glow
      ctx.shadowColor = "rgba(2, 8, 16, 0.98)";
      ctx.shadowBlur = 22;
      ctx.font = `900 ${opts.size || 56}px ${SANS}`;
      ctx.lineWidth = 5;
      ctx.strokeStyle = "rgba(4, 10, 20, 0.85)";
      ctx.strokeText(val, x, y);
      ctx.shadowColor = col;
      ctx.shadowBlur = 14;
      ctx.fillStyle = col;
      ctx.fillText(val, x, y);
      if (sub) {
        ctx.shadowColor = "rgba(2, 8, 16, 0.98)";
        ctx.shadowBlur = 14;
        ctx.font = `800 ${opts.subSize || 22}px ${SANS}`;
        ctx.lineWidth = 3.5;
        ctx.strokeStyle = "rgba(4, 10, 20, 0.88)";
        ctx.strokeText(sub, x, y + (opts.gap || 32));
        ctx.fillStyle = opts.subColor || "#FFFFFF";
        ctx.fillText(sub, x, y + (opts.gap || 32));
      }
      ctx.restore();
    }

    // Ultra-thin laser callout leader line + borderless glowing text (ZERO boxes!)
    function drawCallout(ax, ay, tx, ty, title, sub, opts) {
      opts = opts || {};
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      if (alpha <= 0.02) return;
      const col = opts.color || COLORS.cyan;
      const align = opts.align || (tx >= ax ? "left" : "right");
      const mx = lerp(ax, tx, 0.45);
      ctx.save();
      ctx.globalAlpha = alpha;
      // Anchor dot
      ctx.fillStyle = col;
      ctx.shadowColor = col; ctx.shadowBlur = 10;
      ctx.beginPath(); ctx.arc(ax, ay, 4.5, 0, Math.PI * 2); ctx.fill();
      // Ultra-thin laser leader line
      ctx.strokeStyle = col; ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(ax, ay);
      ctx.lineTo(mx, ty);
      ctx.lineTo(tx, ty);
      ctx.stroke();
      // Borderless text
      const pad = align === "left" ? 8 : -8;
      ctx.textAlign = align;
      ctx.textBaseline = "alphabetic";
      ctx.shadowColor = "rgba(2, 8, 16, 0.98)"; ctx.shadowBlur = 14;
      ctx.font = `900 ${opts.size || 24}px ${SANS}`;
      ctx.lineWidth = 4; ctx.strokeStyle = "rgba(4, 10, 20, 0.92)";
      ctx.strokeText(title, tx + pad, ty - 6);
      ctx.fillStyle = opts.textColor || "#FFFFFF";
      ctx.fillText(title, tx + pad, ty - 6);
      if (sub) {
        ctx.font = `700 ${opts.subSize || 17}px ${SANS}`;
        ctx.lineWidth = 3;
        ctx.strokeText(sub, tx + pad, ty + 18);
        ctx.fillStyle = col;
        ctx.fillText(sub, tx + pad, ty + 18);
      }
      ctx.restore();
    }

    // Safety-orange (#FF6B00) Ever Given container ship top-down CAD model
    function drawContainerShip(cx, cy, len, wid, rot, opts) {
      opts = opts || {};
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      if (alpha <= 0.01) return;
      const hullStroke = opts.stroke || COLORS.orange;
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.translate(cx, cy);
      ctx.rotate(rot || 0);
      // Wake / shadow
      ctx.fillStyle = "rgba(0, 0, 0, 0.55)";
      ctx.beginPath();
      ctx.moveTo(-wid * 0.48 + 4, len * 0.50 + 6);
      ctx.lineTo(-wid * 0.48 + 4, -len * 0.36 + 6);
      ctx.lineTo(4, -len * 0.54 + 6);
      ctx.lineTo(wid * 0.48 + 4, -len * 0.36 + 6);
      ctx.lineTo(wid * 0.48 + 4, len * 0.50 + 6);
      ctx.closePath(); ctx.fill();
      // Dark naval hull + safety-orange glow rim
      ctx.fillStyle = "#0F1E30";
      ctx.strokeStyle = hullStroke;
      ctx.lineWidth = opts.lw || 2.6;
      ctx.shadowColor = hullStroke; ctx.shadowBlur = 16;
      ctx.beginPath();
      ctx.moveTo(-wid * 0.48, len * 0.50);
      ctx.lineTo(-wid * 0.48, -len * 0.36);
      ctx.lineTo(0, -len * 0.54);
      ctx.lineTo(wid * 0.48, -len * 0.36);
      ctx.lineTo(wid * 0.48, len * 0.50);
      ctx.closePath();
      ctx.fill(); ctx.stroke();
      // Safety-orange container stacks
      ctx.shadowBlur = 0;
      const bays = 8;
      for (let i = 0; i < bays; i++) {
        const y0 = -len * 0.32 + (i / bays) * (len * 0.72);
        const bh = (len * 0.72) / bays - 2.2;
        if (i === 5) {
          // White bridge superstructure
          ctx.fillStyle = "#E2F4FF";
          ctx.fillRect(-wid * 0.40, y0, wid * 0.80, bh);
        } else {
          ctx.fillStyle = i % 2 === 0 ? "rgba(255, 107, 0, 0.88)" : "rgba(0, 229, 255, 0.55)";
          ctx.fillRect(-wid * 0.38, y0, wid * 0.76, bh);
        }
      }
      ctx.restore();
    }

    function drawSonarPulse(x, y, color, t, opts) {
      opts = opts || {};
      const maxR = opts.maxR || 54;
      const count = opts.count || 3;
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      ctx.save();
      for (let k = 0; k < count; k++) {
        const ph = (t * (opts.speed || 0.92) + k / count) % 1;
        ctx.globalAlpha = (1 - ph) * 0.86 * alpha;
        ctx.strokeStyle = color;
        ctx.lineWidth = 2.4;
        ctx.beginPath(); ctx.arc(x, y, 6 + easeOut(ph) * maxR, 0, Math.PI * 2); ctx.stroke();
      }
      ctx.globalAlpha = alpha;
      ctx.fillStyle = color;
      ctx.beginPath(); ctx.arc(x, y, 5.5, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#FFFFFF";
      ctx.beginPath(); ctx.arc(x, y, 2.2, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
    }

    function drawGeoFlow(coords, prog, opts) {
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

      const col = opts.color || COLORS.cyan;
      ctx.save();
      ctx.globalAlpha = (opts.alpha == null ? 1 : opts.alpha) * 0.28;
      ctx.strokeStyle = col;
      ctx.lineWidth = (opts.width || 3.8) * 2.6;
      ctx.lineCap = "round"; ctx.lineJoin = "round";
      ctx.beginPath();
      pts.forEach((pt, idx) => (idx === 0 ? ctx.moveTo(pt[0], pt[1]) : ctx.lineTo(pt[0], pt[1])));
      ctx.stroke();

      ctx.globalAlpha = opts.alpha == null ? 1 : opts.alpha;
      ctx.strokeStyle = col;
      ctx.lineWidth = opts.width || 3.8;
      if (opts.dashed) {
        ctx.setLineDash(opts.dashed);
        if (opts.t) ctx.lineDashOffset = -opts.t * (opts.speed || 38);
      }
      ctx.shadowColor = col; ctx.shadowBlur = 12;
      ctx.beginPath();
      pts.forEach((pt, idx) => (idx === 0 ? ctx.moveTo(pt[0], pt[1]) : ctx.lineTo(pt[0], pt[1])));
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.restore();
      const head = pts[pts.length - 1];
      return { x: head[0], y: head[1] };
    }

    function drawGeoArc(llA, llB, prog, opts) {
      opts = opts || {};
      prog = clamp(prog, 0, 1);
      const startU = clamp(opts.startU == null ? 0 : opts.startU, 0, 1);
      if (prog <= startU + 0.005) return null;
      const steps = opts.steps || 56;
      const i0 = Math.floor(steps * startU);
      const i1 = Math.max(i0 + 1, Math.floor(steps * prog));
      const color = opts.color || COLORS.amber;
      const lift = opts.lift == null ? 52 : opts.lift;
      const pts = [];
      for (let i = i0; i <= i1; i++) {
        const u = clamp(i / steps, startU, prog);
        const p = map.project(slerpGeo(llA, llB, u));
        pts.push([p.x, p.y - Math.sin(Math.PI * u) * lift]);
      }
      const pEnd = map.project(slerpGeo(llA, llB, prog));
      pts.push([pEnd.x, pEnd.y - Math.sin(Math.PI * prog) * lift]);

      ctx.save();
      ctx.globalAlpha = (opts.alpha == null ? 1 : opts.alpha) * 0.25;
      ctx.strokeStyle = color; ctx.lineWidth = (opts.width || 4.0) * 2.5;
      ctx.lineCap = "round"; ctx.lineJoin = "round";
      ctx.beginPath();
      pts.forEach((pt, i) => (i === 0 ? ctx.moveTo(pt[0], pt[1]) : ctx.lineTo(pt[0], pt[1])));
      ctx.stroke();

      ctx.globalAlpha = opts.alpha == null ? 1 : opts.alpha;
      ctx.strokeStyle = color; ctx.lineWidth = opts.width || 4.0;
      ctx.shadowColor = color; ctx.shadowBlur = 14;
      ctx.beginPath();
      pts.forEach((pt, i) => (i === 0 ? ctx.moveTo(pt[0], pt[1]) : ctx.lineTo(pt[0], pt[1])));
      ctx.stroke();

      const head = pts[pts.length - 1];
      if (opts.comet && prog > 0.02 && prog < 0.995) {
        const g = ctx.createRadialGradient(head[0], head[1], 1, head[0], head[1], 18);
        g.addColorStop(0, "#FFFFFF"); g.addColorStop(0.35, color); g.addColorStop(1, "rgba(0,0,0,0)");
        ctx.fillStyle = g;
        ctx.beginPath(); ctx.arc(head[0], head[1], 18, 0, Math.PI * 2); ctx.fill();
      }
      ctx.restore();
      return { x: head[0], y: head[1] };
    }

    // 平滑二次贝塞尔外海大圆曲线（绝不出现生硬折线或斜穿内陆）
    function drawSmoothGeoCurve(coords, prog, opts) {
      opts = opts || {};
      prog = clamp(prog, 0, 1);
      if (prog <= 0.005 || coords.length < 3) return null;
      const proj = coords.map((ll) => map.project(ll));
      // 用二次贝塞尔中点插值将控制点细分为平滑高密曲线
      const dense = [];
      const sub = 10;
      for (let i = 0; i < proj.length - 1; i++) {
        const p0 = i === 0 ? proj[0] : { x: (proj[i - 1].x + proj[i].x) * 0.5, y: (proj[i - 1].y + proj[i].y) * 0.5 };
        const p1 = proj[i];
        const p2 = i === proj.length - 2 ? proj[proj.length - 1] : { x: (proj[i].x + proj[i + 1].x) * 0.5, y: (proj[i].y + proj[i + 1].y) * 0.5 };
        for (let s = 0; s < sub; s++) {
          const u = s / sub;
          const mu = 1 - u;
          dense.push([
            mu * mu * p0.x + 2 * mu * u * p1.x + u * u * p2.x,
            mu * mu * p0.y + 2 * mu * u * p1.y + u * u * p2.y,
          ]);
        }
      }
      dense.push([proj[proj.length - 1].x, proj[proj.length - 1].y]);
      const maxIdx = Math.max(1, Math.floor((dense.length - 1) * prog));
      const col = opts.color || COLORS.orange;
      ctx.save();
      ctx.globalAlpha = (opts.alpha == null ? 1 : opts.alpha) * 0.28;
      ctx.strokeStyle = col; ctx.lineWidth = (opts.width || 4.4) * 2.5;
      ctx.lineCap = "round"; ctx.lineJoin = "round";
      ctx.beginPath();
      for (let i = 0; i <= maxIdx; i++) i === 0 ? ctx.moveTo(dense[i][0], dense[i][1]) : ctx.lineTo(dense[i][0], dense[i][1]);
      ctx.stroke();

      ctx.globalAlpha = opts.alpha == null ? 1 : opts.alpha;
      ctx.strokeStyle = col; ctx.lineWidth = opts.width || 4.4;
      ctx.shadowColor = col; ctx.shadowBlur = 14;
      ctx.beginPath();
      for (let i = 0; i <= maxIdx; i++) i === 0 ? ctx.moveTo(dense[i][0], dense[i][1]) : ctx.lineTo(dense[i][0], dense[i][1]);
      ctx.stroke();
      ctx.restore();
      return { x: dense[maxIdx][0], y: dense[maxIdx][1] };
    }

    function drawStamp(text, cx, cy, opts) {
      opts = opts || {};
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      if (alpha <= 0.02) return;
      const col = opts.color || COLORS.crimson;
      const size = opts.size || 30;
      const rot = opts.rot == null ? -0.07 : opts.rot;
      const sc = opts.scale == null ? 1 : opts.scale;
      const lines = String(text).split("\n");
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.translate(cx, cy); ctx.rotate(rot); ctx.scale(sc, sc);
      ctx.font = `900 ${size}px ${SANS}`;
      const maxW = Math.max(...lines.map((l) => ctx.measureText(l).width));
      const bw = maxW + 36, lh = size * 1.24, bh = lines.length * lh + 18;
      // Transparent neon-rimmed radar stamp (NO opaque black fill!)
      ctx.strokeStyle = col; ctx.lineWidth = 3.2;
      ctx.shadowColor = col; ctx.shadowBlur = 18;
      ctx.strokeRect(-bw / 2, -bh / 2, bw, bh);
      ctx.fillStyle = col; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      lines.forEach((l, idx) => ctx.fillText(l, 0, -bh / 2 + 9 + lh * (idx + 0.5)));
      ctx.restore();
    }

    return {
      drawRadarBackdrop, drawNeonStat, drawCallout,
      drawContainerShip, drawSonarPulse, drawGeoFlow, drawGeoArc, drawSmoothGeoCurve, drawStamp,
    };
  }

  function initScene(cfg) {
    const qs = new URLSearchParams(location.search);
    const PAGE_LEN = Number(qs.get("len")) || cfg.defaultLen || 20.0;
    injectChromeDOM(cfg.chapterIdx == null ? 0 : cfg.chapterIdx, cfg.epSub);

    const cv = document.getElementById("hud");
    const ctx = cv.getContext("2d");
    const sceneLayer = document.getElementById("scene-layer");
    const brandLayer = document.getElementById("brand-layer");

    function makeSatStyle(maxz, brightMax, minz) {
      return {
        version: 8,
        sources: {
          sat: {
            type: "raster",
            tiles: ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"],
            tileSize: 256,
            minzoom: minz == null ? 0 : minz,
            maxzoom: maxz || 10,
          },
        },
        layers: [{
          id: "sat", type: "raster", source: "sat",
          paint: {
            "raster-brightness-min": 0.04,
            "raster-brightness-max": brightMax == null ? 0.84 : brightMax,
            "raster-saturation": -0.05,
            "raster-contrast": 0.24,
            "raster-fade-duration": 0,
          },
        }],
      };
    }

    const map = new maplibregl.Map({
      container: "map", interactive: false, attributionControl: false, fadeDuration: 0,
      style: makeSatStyle(cfg.maxzoom, cfg.brightMax, cfg.minzoom),
      center: cfg.initCam.center, zoom: cfg.initCam.zoom,
      pitch: cfg.initCam.pitch || 26, bearing: cfg.initCam.bearing || 0,
    });

    const map2El = document.getElementById("map2");
    let map2 = null, kit2 = null;
    if (cfg.dualMap) {
      const dm = cfg.dualMap;
      map2 = new maplibregl.Map({
        container: "map2", interactive: false, attributionControl: false, fadeDuration: 0,
        style: makeSatStyle(dm.maxzoom || cfg.maxzoom, dm.brightMax || cfg.brightMax, dm.minzoom),
        center: dm.initCam.center, zoom: dm.initCam.zoom,
        pitch: dm.initCam.pitch || 22, bearing: dm.initCam.bearing || 0,
      });
      kit2 = makeKit(ctx, map2);
    } else if (map2El) {
      map2El.style.display = "none";
    }

    const kit = makeKit(ctx, map);
    let ready1 = false, ready2 = !map2, ready = false;
    window.__ERR__ = "";
    window.__SIM_LEN__ = PAGE_LEN;

    function seek(sec) {
      const t = clamp(Number(sec) || 0, 0, PAGE_LEN);
      try {
        if (ready) {
          map.jumpTo(cfg.getCamera(t, PAGE_LEN, qs));
          if (map.triggerRepaint) map.triggerRepaint();
          if (map._render) map._render();
          if (map2 && cfg.dualMap) {
            const d2 = cfg.dualMap.getCameraAndOpacity(t, PAGE_LEN, qs);
            map2El.style.opacity = String(clamp(d2.opacity, 0, 1));
            map2.jumpTo(d2.cam);
            if (map2.triggerRepaint) map2.triggerRepaint();
            if (map2._render) map2._render();
          }
        }
        ctx.setTransform(1, 0, 0, 1, 0, 0);
        ctx.globalAlpha = 1;
        ctx.clearRect(0, 0, STAGE_W, STAGE_H);
        cfg.draw(t, { ctx, map, map2, kit, kit2, qs, PAGE_LEN, sceneLayer, brandLayer });
      } catch (e) {
        window.__ERR__ = String(e && e.stack ? e.stack : e);
      }
    }

    function maybeReady() {
      if (ready1 && ready2 && !ready) {
        ready = true; window.__READY__ = true; seek(0);
      }
    }
    map.on("load", () => { ready1 = true; maybeReady(); });
    if (map2) map2.on("load", () => { ready2 = true; maybeReady(); });

    window.seekTo = seek;
    window.__SEEK__ = seek;
    window.__WAIT_TILES__ = (ms = 8000) => new Promise((res) => {
      const allLoaded = () =>
        (!map.areTilesLoaded || map.areTilesLoaded()) &&
        (!map2 || !map2.areTilesLoaded || map2.areTilesLoaded());
      if (allLoaded()) return res(true);
      const t0 = performance.now();
      const iv = setInterval(() => {
        if (allLoaded() || performance.now() - t0 > ms) { clearInterval(iv); res(true); }
      }, 60);
    });
  }

  return {
    STAGE_W, STAGE_H, SAFE, COLORS, SANS, MONO,
    clamp, lerp, easeOut, easeInOut, easeOutBack, slerpGeo,
    setChapterActive, setChromeOpacity, setSubText, initScene,
  };
})();
