/* S02 EP.01 Kola Superdeep Borehole — V14 Anti-PPT Dynamic Stage Kit (16:9 inside 9:16)
 *
 * Strictly enforces:
 *   - Anti-PPT Iron Law: >= 70% of 1080x608 stage is live satellite terrain / dynamic 3D-2.5D geological
 *     cross-section / engineering wireframe model. ZERO pure-black static text cards or static line charts.
 *   - HUD badges are semi-transparent corner callouts with <= 8 Chinese chars (no prose walls).
 *   - All Chinese text explicitly locked to 'Microsoft YaHei', sans-serif.
 *   - MapLibre GL JS 1920x1080 super-sampled affine transform strictly clamped to [STAGE_W - SRC_W*eff, 0]
 *     so edge UV stretching is mathematically impossible.
 */
window.KOLA = (function () {
  "use strict";

  const STAGE_W = 1080;
  const STAGE_H = 608;
  const SAFE = { x0: 32, x1: 936, y0: 28, y1: 548 };

  const COLORS = {
    bg: "#05070B",
    surfaceDeep: "#0B1220",
    surfaceGlass: "rgba(9, 15, 28, 0.72)",
    ink: "#F8FAFC",
    muted: "#CBD5E1",
    soft: "#94A3B8",
    rule: "rgba(248, 250, 252, 0.16)",
    gold: "#FFB800",
    goldDim: "rgba(255, 184, 0, 0.24)",
    red: "#FF3B30",
    redDim: "rgba(255, 59, 48, 0.24)",
    cyan: "#00E5A8",
    cyanDim: "rgba(0, 229, 168, 0.20)",
    blue: "#38BDF8",
    magma: "#FF5A1F",
  };

  const SANS = "'Microsoft YaHei', sans-serif";
  const MONO = "'Consolas', 'Courier New', monospace";

  const CHAPTERS = [
    "01 纵深极限",
    "02 极地钻塔",
    "03 推翻教科书",
    "04 塑性断钻",
    "05 地壳尺度",
  ];

  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;

  const EASE = {
    power2Out: (t) => { t = clamp(t, 0, 1); return 1 - (1 - t) * (1 - t); },
    power2In: (t) => { t = clamp(t, 0, 1); return t * t; },
    power2InOut: (t) => { t = clamp(t, 0, 1); return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; },
    power3Out: (t) => { t = clamp(t, 0, 1); return 1 - Math.pow(1 - t, 3); },
    power3InOut: (t) => { t = clamp(t, 0, 1); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; },
    backOut: (t, s = 1.35) => {
      t = clamp(t, 0, 1);
      const c3 = s + 1;
      return 1 + c3 * Math.pow(t - 1, 3) + s * Math.pow(t - 1, 2);
    },
  };

  // Deterministic pseudo-random for rock grain, fractures & particles
  function hash2(x, y) {
    const n = Math.sin(x * 127.1 + y * 311.7) * 43758.5453123;
    return n - Math.floor(n);
  }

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
      #top-chrome {
        position: absolute; left: 0; top: 0; width: 1080px; height: 656px;
        z-index: 15; pointer-events: none;
      }
      #ep-eyebrow {
        position: absolute; top: 562px; left: 40px; right: 40px; height: 26px;
        display: flex; align-items: center; justify-content: space-between;
        font: 700 16px/1 ${SANS}; letter-spacing: 1.5px;
        color: rgba(255, 184, 0, 0.82);
      }
      #chapter-bar {
        position: absolute; top: 598px; left: 24px; right: 24px; height: 48px;
        display: flex; align-items: center; justify-content: space-between;
        padding: 0 4px;
        border-top: 1px solid rgba(248, 250, 252, 0.14);
      }
      .ch-item {
        position: relative; flex: 1; text-align: center;
        font: 700 20px/46px ${SANS}; letter-spacing: 0.5px;
        color: rgba(248, 250, 252, 0.34);
      }
      .ch-item.past { color: rgba(248, 250, 252, 0.58); }
      .ch-item.active { color: #F8FAFC; }
      .ch-item.active::after {
        content: ""; position: absolute; left: 10%; right: 10%; bottom: 2px; height: 3px;
        background: #FFB800;
      }
      .ch-sep {
        width: 1px; height: 16px; background: rgba(248, 250, 252, 0.14); flex: 0 0 1px;
      }
      #stage-16x9 {
        position: absolute; left: 0; top: 656px; width: 1080px; height: 608px;
        overflow: hidden; background: #0B1220;
        border-top: 1px solid rgba(255, 184, 0, 0.32);
        border-bottom: 1px solid rgba(255, 184, 0, 0.32);
      }
      #scene-layer {
        position: absolute; inset: 0; width: 1080px; height: 608px;
        will-change: filter, opacity;
      }
      #bg-canvas {
        position: absolute; inset: 0; width: 1080px; height: 608px;
        z-index: 3; display: block; pointer-events: none;
      }
      .maplibregl-ctrl-attrib, .maplibregl-ctrl-logo { display: none !important; }
      #vignette {
        position: absolute; inset: 0; z-index: 5; pointer-events: none;
        background:
          radial-gradient(96% 92% at 50% 50%, rgba(11,18,32,0.0) 60%, rgba(5,7,11,0.38) 100%),
          linear-gradient(180deg, rgba(5,7,11,0.22) 0%, rgba(5,7,11,0.0) 14%, rgba(5,7,11,0.0) 84%, rgba(5,7,11,0.42) 100%);
      }
      #hud { position: absolute; inset: 0; z-index: 12; pointer-events: none; }
      #watermark {
        position: absolute; top: 12px; left: 22px; z-index: 18; pointer-events: none;
        font: 700 14px/1 ${SANS}; letter-spacing: 2px;
        color: rgba(248, 250, 252, 0.44);
      }
      #brand-layer {
        position: absolute; inset: 0; z-index: 30; pointer-events: none;
        display: flex; flex-direction: column; align-items: center; justify-content: center;
        opacity: 0;
      }
      .brand-line {
        width: 380px; height: 1.5px;
        background: linear-gradient(90deg, rgba(255,184,0,0), rgba(255,184,0,0.85), rgba(255,184,0,0));
      }
      .brand-title {
        margin: 22px 0;
        font: 900 68px/1.1 ${SANS}; letter-spacing: 14px; padding-left: 14px;
        color: #D4AF37;
      }
      .brand-sub {
        font: 700 18px/1 ${MONO}; letter-spacing: 4px;
        color: rgba(255, 184, 0, 0.88);
        margin-top: 12px;
      }
      .brand-ep-title {
        font: 700 26px/1.2 ${SANS}; letter-spacing: 3px;
        color: #F8FAFC;
        margin-top: 12px;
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
          <div id="top-chrome">
            <div id="ep-eyebrow">
              <span>经纬卷宗 · 第二季 第 01 期</span>
              <span id="ep-sub">${epSub || "科拉超深钻孔 SG-3 · 北极圈科拉半岛"}</span>
            </div>
            <div id="chapter-bar">${barHtml}</div>
          </div>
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
              <div class="brand-sub">SEASON 02 // EP.02</div>
              <div class="brand-ep-title">莫霍计划 · 深海直击地幔</div>
            </div>
          </div>
        </div>
      </div>
    `;
  }

  function makeSatStyle(maxzoom, brightMax, saturation, contrast) {
    return {
      version: 8,
      sources: {
        sat: {
          type: "raster",
          tiles: [
            "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
          ],
          tileSize: 256,
          maxzoom: maxzoom == null ? 15 : maxzoom,
        },
      },
      layers: [
        {
          id: "sat-layer",
          type: "raster",
          source: "sat",
          paint: {
            "raster-brightness-min": 0.14,
            "raster-brightness-max": brightMax == null ? 0.90 : brightMax,
            "raster-saturation": saturation == null ? -0.18 : saturation,
            "raster-contrast": contrast == null ? 0.22 : contrast,
          },
        },
      ],
    };
  }

  function makeKit(ctx, map) {
    // Compact semi-transparent corner HUD badge (Anti-PPT: strictly <= 8 Chinese chars in label!)
    function drawBadge({ x, y, w = 230, h = 76, tag, value, unit = "", accent = COLORS.gold, alpha = 1, fontScale = 1.0 }) {
      if (alpha <= 0.01) return;
      ctx.save();
      ctx.globalAlpha *= alpha;
      const bw = Math.round(w * (fontScale > 1 ? 1 + (fontScale - 1) * 0.75 : 1));
      const bh = Math.round(h * fontScale);
      ctx.fillStyle = "rgba(7, 12, 24, 0.86)";
      ctx.fillRect(x, y, bw, bh);
      ctx.fillStyle = accent;
      ctx.fillRect(x, y, 4.5, bh);
      ctx.strokeStyle = "rgba(248, 250, 252, 0.22)";
      ctx.lineWidth = 1.2;
      ctx.strokeRect(x + 0.5, y + 0.5, bw - 1, bh - 1);

      ctx.textBaseline = "top";
      ctx.textAlign = "left";
      ctx.shadowColor = "rgba(0, 0, 0, 0.85)";
      ctx.shadowBlur = 4;
      ctx.font = `700 ${Math.round(14 * fontScale)}px ${SANS}`;
      ctx.fillStyle = "#E2E8F0";
      ctx.fillText(tag, x + 14, y + Math.round(9 * fontScale));

      const valSize = Math.round(30 * fontScale);
      ctx.font = `800 ${valSize}px ${MONO}`;
      ctx.fillStyle = accent;
      ctx.fillText(value, x + 14, y + Math.round(31 * fontScale));
      if (unit) {
        const vw = ctx.measureText(value).width;
        ctx.font = `700 ${Math.round(16 * fontScale)}px ${SANS}`;
        ctx.fillStyle = COLORS.ink;
        ctx.fillText(unit, x + 18 + vw, y + Math.round(42 * fontScale));
      }
      ctx.shadowBlur = 0;
      ctx.restore();
    }

    // Compact corner pill tag (<= 8 chars, supports mobile +15% fontScale & high contrast)
    function drawPill(x, y, text, accent = COLORS.gold, alpha = 1, fontScale = 1.0) {
      if (alpha <= 0.01) return;
      ctx.save();
      ctx.globalAlpha *= alpha;
      const fs = Math.round(16 * fontScale);
      ctx.font = `700 ${fs}px ${SANS}`;
      const tw = ctx.measureText(text).width;
      const pw = tw + Math.round(24 * fontScale);
      const ph = Math.round(31 * fontScale);
      ctx.fillStyle = "rgba(7, 12, 24, 0.88)";
      ctx.fillRect(x, y, pw, ph);
      ctx.fillStyle = accent;
      ctx.fillRect(x, y, 4, ph);
      ctx.strokeStyle = "rgba(248, 250, 252, 0.18)";
      ctx.lineWidth = 1;
      ctx.strokeRect(x + 0.5, y + 0.5, pw - 1, ph - 1);
      ctx.fillStyle = "#FFFFFF";
      ctx.shadowColor = "rgba(0, 0, 0, 0.85)";
      ctx.shadowBlur = 4;
      ctx.textBaseline = "middle";
      ctx.textAlign = "left";
      ctx.fillText(text, x + Math.round(12 * fontScale), y + ph * 0.5 + 1);
      ctx.shadowBlur = 0;
      ctx.restore();
    }

    // Dual-layer Red/Gold Target Lock Ping (Season 2 Standard Outro)
    function drawTargetPing(x, y, t, alpha = 1, maxR = 68) {
      if (alpha <= 0.01) return;
      ctx.save();
      ctx.globalAlpha *= alpha;
      for (let i = 0; i < 3; i++) {
        const p = (t * 0.72 + i / 3) % 1;
        const r = 8 + p * maxR;
        // Outer red warning ring
        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.strokeStyle = COLORS.red;
        ctx.globalAlpha = alpha * (1 - p) * 0.85;
        ctx.lineWidth = 2.8 - p * 1.4;
        ctx.stroke();
        // Inner gold lock ring
        ctx.beginPath();
        ctx.arc(x, y, r * 0.72, 0, Math.PI * 2);
        ctx.strokeStyle = COLORS.gold;
        ctx.globalAlpha = alpha * (1 - p) * 0.75;
        ctx.lineWidth = 2.0 - p * 0.9;
        ctx.stroke();
      }
      ctx.globalAlpha = alpha;
      ctx.beginPath();
      ctx.arc(x, y, 6.5, 0, Math.PI * 2);
      ctx.fillStyle = COLORS.red;
      ctx.fill();
      ctx.beginPath();
      ctx.arc(x, y, 2.8, 0, Math.PI * 2);
      ctx.fillStyle = "#FFFFFF";
      ctx.fill();
      ctx.restore();
    }

    // Season 2 Standard Ballistic Flight Arc:
    // - Origin golden expanding ripple
    // - Apex Y strictly clamped >= STAGE_H * topSafeFrac (18% top safety margin, ZERO top-edge scraping!)
    // - High-brightness comet head + multi-stop gradient luminous tail
    // - Dual-layer Red/Gold Target Lock Ping upon arrival
    function drawBallisticArc({ origPt, tgtPt, arcU, t, alpha = 1, topSafeFrac = 0.18, arcLift = 118 }) {
      if (alpha <= 0.01) return { headPt: origPt };
      ctx.save();
      ctx.globalAlpha *= alpha;

      // 1) Origin Golden Ripple
      const origA = clamp(1.3 - arcU * 0.8, 0.25, 1);
      drawPulse(origPt.x, origPt.y, t, COLORS.gold, origA, 52);

      // 2) Compute Apex-Clamped Bezier / Parabolic Arc Points
      const minSafeY = STAGE_H * topSafeFrac; // >= 18% from top edge!
      const midX = (origPt.x + tgtPt.x) * 0.5;
      const rawMidY = (origPt.y + tgtPt.y) * 0.5 - arcLift;
      const ctrlY = Math.max(minSafeY, rawMidY);

      const evalArc = (u) => {
        const omt = 1 - u;
        const x = omt * omt * origPt.x + 2 * omt * u * midX + u * u * tgtPt.x;
        const y = Math.max(minSafeY, omt * omt * origPt.y + 2 * omt * u * ctrlY + u * u * tgtPt.y);
        return { x, y };
      };

      const steps = 64;
      const prog = clamp(arcU, 0, 1);
      const maxIdx = Math.floor(steps * prog);
      const headPt = evalArc(prog);

      if (maxIdx >= 2) {
        // Subtle dashed full trajectory guide ahead of comet
        ctx.save();
        ctx.strokeStyle = "rgba(255, 184, 0, 0.16)";
        ctx.lineWidth = 1.4;
        ctx.setLineDash([5, 6]);
        ctx.beginPath();
        for (let i = 0; i <= steps; i++) {
          const pt = evalArc(i / steps);
          if (i === 0) ctx.moveTo(pt.x, pt.y);
          else ctx.lineTo(pt.x, pt.y);
        }
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.restore();

        // Luminous gradient comet tail (last 55% of traveled arc glows intensely!)
        const tailStartU = Math.max(0, prog - 0.58);
        const startIdx = Math.floor(steps * tailStartU);
        const tailStartPt = evalArc(tailStartU);

        // Soft outer glow stroke
        const glowG = ctx.createLinearGradient(tailStartPt.x, tailStartPt.y, headPt.x, headPt.y);
        glowG.addColorStop(0, "rgba(255, 184, 0, 0.0)");
        glowG.addColorStop(0.55, "rgba(255, 184, 0, 0.45)");
        glowG.addColorStop(1, "rgba(255, 236, 153, 0.95)");
        ctx.strokeStyle = glowG;
        ctx.lineWidth = 9.0;
        ctx.lineCap = "round";
        ctx.beginPath();
        for (let i = startIdx; i <= maxIdx; i++) {
          const pt = evalArc(i / steps);
          if (i === startIdx) ctx.moveTo(pt.x, pt.y);
          else ctx.lineTo(pt.x, pt.y);
        }
        ctx.lineTo(headPt.x, headPt.y);
        ctx.stroke();

        // Crisp core beam stroke
        const coreG = ctx.createLinearGradient(origPt.x, origPt.y, headPt.x, headPt.y);
        coreG.addColorStop(0, "rgba(255, 184, 0, 0.28)");
        coreG.addColorStop(0.7, "rgba(255, 184, 0, 0.92)");
        coreG.addColorStop(1, "#FFFFFF");
        ctx.strokeStyle = coreG;
        ctx.lineWidth = 3.2;
        ctx.beginPath();
        for (let i = 0; i <= maxIdx; i++) {
          const pt = evalArc(i / steps);
          if (i === 0) ctx.moveTo(pt.x, pt.y);
          else ctx.lineTo(pt.x, pt.y);
        }
        ctx.lineTo(headPt.x, headPt.y);
        ctx.stroke();

        // High-brightness Comet Head Halo + Core Dot
        const halo = ctx.createRadialGradient(headPt.x, headPt.y, 2, headPt.x, headPt.y, 26);
        halo.addColorStop(0, "rgba(255, 255, 255, 0.98)");
        halo.addColorStop(0.35, "rgba(255, 184, 0, 0.78)");
        halo.addColorStop(1, "rgba(255, 184, 0, 0.0)");
        ctx.fillStyle = halo;
        ctx.beginPath();
        ctx.arc(headPt.x, headPt.y, 26, 0, Math.PI * 2);
        ctx.fill();

        ctx.beginPath();
        ctx.arc(headPt.x, headPt.y, 5.2, 0, Math.PI * 2);
        ctx.fillStyle = "#FFFFFF";
        ctx.fill();
      }

      // 3) Target Arrival Dual-Layer Red/Gold Ping
      if (prog >= 0.88) {
        const pingA = EASE.power3Out(clamp((prog - 0.88) / 0.12, 0, 1));
        drawTargetPing(tgtPt.x, tgtPt.y, t, pingA, 70);
      }

      ctx.restore();
      return { headPt };
    }

    function drawPulse(x, y, t, color = COLORS.red, alpha = 1, maxR = 54) {
      if (alpha <= 0.01) return;
      ctx.save();
      ctx.globalAlpha *= alpha;
      for (let i = 0; i < 3; i++) {
        const p = (t * 0.65 + i / 3) % 1;
        const r = 6 + p * maxR;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.strokeStyle = color;
        ctx.globalAlpha = alpha * (1 - p) * 0.78;
        ctx.lineWidth = 2.2 - p * 1.2;
        ctx.stroke();
      }
      ctx.globalAlpha = alpha;
      ctx.beginPath();
      ctx.arc(x, y, 5.5, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.fill();
      ctx.beginPath();
      ctx.arc(x, y, 2.2, 0, Math.PI * 2);
      ctx.fillStyle = "#FFFFFF";
      ctx.fill();
      ctx.restore();
    }

    // Textured geological rock band helper (rich procedural rock strata, NOT flat black!)
    function drawRockStrata(c, x, y, w, h, baseColor, veinColor, seed, heatGlow = 0) {
      c.save();
      c.fillStyle = baseColor;
      c.fillRect(x, y, w, h);

      // Horizontal sedimentary/metamorphic foliation bands
      const rows = Math.max(4, Math.floor(h / 14));
      for (let i = 0; i < rows; i++) {
        const ry = y + (i / rows) * h;
        const rh = h / rows;
        const n = hash2(seed + i * 1.7, i * 3.1);
        c.fillStyle = n > 0.5 ? "rgba(255,255,255,0.035)" : "rgba(0,0,0,0.08)";
        c.fillRect(x, ry, w, rh * (0.4 + n * 0.5));
      }

      // Diagonal geological bedding lines & fractures
      c.strokeStyle = veinColor;
      c.lineWidth = 1.2;
      const lines = Math.max(5, Math.floor(w / 70));
      for (let i = 0; i < lines; i++) {
        const sx = x + hash2(seed, i * 11.3) * w;
        const sy = y + hash2(i * 5.7, seed) * h;
        const len = 36 + hash2(i, seed + 2.3) * 84;
        const ang = (hash2(seed + 4.1, i) - 0.5) * 0.45;
        c.beginPath();
        c.moveTo(sx, sy);
        c.lineTo(sx + Math.cos(ang) * len, sy + Math.sin(ang) * len);
        c.stroke();
      }

      if (heatGlow > 0.01) {
        const hg = c.createLinearGradient(x, y, x, y + h);
        hg.addColorStop(0, `rgba(255, 72, 24, ${0.06 * heatGlow})`);
        hg.addColorStop(1, `rgba(255, 59, 48, ${0.42 * heatGlow})`);
        c.fillStyle = hg;
        c.fillRect(x, y, w, h);
      }
      c.restore();
    }

    return { drawBadge, drawPill, drawPulse, drawTargetPing, drawBallisticArc, drawRockStrata };
  }

  // Hybrid scene initializer: supports 0, 1, or N MapLibre satellite stages + full-bleed procedural bg-canvas + hud
  function initScene(cfg) {
    const qs = new URLSearchParams(window.location.search);
    const CLIP_LEN = Math.max(0.5, Number(qs.get("len")) || cfg.defaultLen || 20.0);
    const T_BASE = Math.max(0, Number(qs.get("t_base")) || 0);
    const PAGE_LEN = Math.max(CLIP_LEN + T_BASE, Number(qs.get("t_total")) || (CLIP_LEN + T_BASE));

    injectChromeDOM(cfg.chapterIdx || 0, cfg.epSub || "");

    const stageBin = document.getElementById("stage-bin");
    const bgCanvas = document.getElementById("bg-canvas");
    const bgCtx = bgCanvas.getContext("2d");
    const hud = document.getElementById("hud");
    const ctx = hud.getContext("2d");
    const sceneLayer = document.getElementById("scene-layer");
    const brandLayer = document.getElementById("brand-layer");
    const topChrome = document.getElementById("top-chrome");

    const SRC_W = 1920;
    const SRC_H = 1080;
    const BLEED = 1.18;
    const BASE_EFF = (STAGE_H / SRC_H) * BLEED;
    const ZOOM_COMP = Math.log2(1 / BASE_EFF);

    window.__ERR__ = "";
    window.__SIM_LEN__ = PAGE_LEN;
    window.__READY__ = false;

    const stages = [];
    const baseKit = makeKit(ctx, null);

    function sampleMeanLuma(canvas) {
      const sCtx = canvas.getContext("2d", { willReadFrequently: true });
      const data = sCtx.getImageData(0, 0, SRC_W, SRC_H).data;
      let sum = 0, cnt = 0;
      for (let y = 120; y < SRC_H - 120; y += 64) {
        for (let x = 120; x < SRC_W - 120; x += 64) {
          const idx = (y * SRC_W + x) * 4;
          sum += 0.299 * data[idx] + 0.587 * data[idx + 1] + 0.114 * data[idx + 2];
          cnt++;
        }
      }
      return cnt ? sum / cnt : 0;
    }

    const waitMs = (ms) => new Promise((r) => setTimeout(r, ms));
    const waitRaf = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));

    async function buildStage(sd, idx) {
      const div = document.createElement("div");
      div.id = `aff-stage-${idx}`;
      div.style.cssText = `position:absolute;left:0;top:0;width:${SRC_W}px;height:${SRC_H}px;`;
      stageBin.appendChild(div);

      const maxz = sd.maxzoom == null ? (cfg.maxzoom == null ? 15 : cfg.maxzoom) : sd.maxzoom;
      const map = new maplibregl.Map({
        container: div,
        interactive: false,
        attributionControl: false,
        fadeDuration: 0,
        preserveDrawingBuffer: true,
        antialias: true,
        renderWorldCopies: false,
        style: makeSatStyle(
          maxz,
          sd.brightMax == null ? cfg.brightMax : sd.brightMax,
          sd.saturation == null ? cfg.saturation : sd.saturation,
          sd.contrast == null ? cfg.contrast : sd.contrast
        ),
        center: sd.center,
        zoom: Math.min(maxz - 0.05, sd.zoom + ZOOM_COMP),
        pitch: sd.pitch == null ? 38 : sd.pitch,
        bearing: sd.bearing == null ? 0 : sd.bearing,
      });

      await new Promise((resolve) => {
        if (map.loaded()) return resolve();
        map.once("load", resolve);
        setTimeout(resolve, 15000);
      });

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
        if (sampleMeanLuma(snap) >= 12.0) break;
        await waitMs(800);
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
      const minTx = STAGE_W - SRC_W * eff;
      const minTy = STAGE_H - SRC_H * eff;
      st.curEff = eff;
      // Strict clamp guarantees ZERO edge UV stretching!
      st.curTx = clamp(rawTx, minTx, 0);
      st.curTy = clamp(rawTy, minTy, 0);
    }

    function seek(sec) {
      const t = clamp((Number(sec) || 0) + T_BASE, 0, PAGE_LEN);
      try {
        if (window.__READY__) {
          bgCtx.setTransform(1, 0, 0, 1, 0, 0);
          bgCtx.globalAlpha = 1;
          bgCtx.fillStyle = "#0B1220";
          bgCtx.fillRect(0, 0, STAGE_W, STAGE_H);
          bgCtx.imageSmoothingEnabled = true;
          bgCtx.imageSmoothingQuality = "high";

          let primary = stages[0] || null;
          if (cfg.getStageStates && stages.length > 0) {
            const stateList = cfg.getStageStates(t, PAGE_LEN, qs) || [];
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
          }
          bgCtx.setTransform(1, 0, 0, 1, 0, 0);
          bgCtx.globalAlpha = 1;

          ctx.setTransform(1, 0, 0, 1, 0, 0);
          ctx.globalAlpha = 1;
          ctx.clearRect(0, 0, STAGE_W, STAGE_H);
          cfg.draw(t, {
            ctx,
            bgCtx,
            stages,
            map: primary,
            kit: primary ? primary.kit : baseKit,
            qs,
            PAGE_LEN,
            sceneLayer,
            brandLayer,
            topChrome,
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

  return {
    STAGE_W, STAGE_H, SAFE, COLORS, SANS, MONO, EASE,
    clamp, lerp, hash2, slerpGeo, initScene,
  };
})();
