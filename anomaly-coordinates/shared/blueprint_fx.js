/*
 * 《经纬卷宗 · 时空多米诺》高精工程蓝图动效库 (blueprint_fx.js)
 * Broadcast / National Geographic tactical blueprint renderer for Canvas 2D (60fps, deterministic t).
 * All drawing stays inside the caller-provided viewport (typically x:[44..904], y:[195..505])
 * so it NEVER overlaps the top-left watermark, HUD card, right 15% Douyin bar, or bottom subtitles.
 */
(function (global) {
  "use strict";

  function clamp(v, lo, hi) { return v < lo ? lo : (v > hi ? hi : v); }
  function lerp(a, b, t) { return a + (b - a) * clamp(t, 0, 1); }

  function viewport(ctx, x, y, w, h, title, badge) {
    ctx.save();
    // Frosted glass engineering frame (satellite map remains visible around and subtly behind)
    ctx.fillStyle = "rgba(6, 13, 26, 0.76)";
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(x, y, w, h, 8);
    else ctx.rect(x, y, w, h);
    ctx.fill();

    // Subtle millimeter CAD grid
    ctx.save();
    ctx.beginPath();
    ctx.rect(x + 2, y + 2, w - 4, h - 4);
    ctx.clip();
    ctx.strokeStyle = "rgba(103, 232, 249, 0.065)";
    ctx.lineWidth = 1;
    for (let gx = x + 24; gx < x + w; gx += 24) {
      ctx.beginPath(); ctx.moveTo(gx, y); ctx.lineTo(gx, y + h); ctx.stroke();
    }
    for (let gy = y + 24; gy < y + h; gy += 24) {
      ctx.beginPath(); ctx.moveTo(x, gy); ctx.lineTo(x + w, gy); ctx.stroke();
    }
    ctx.restore();

    // Outer hairline border
    ctx.strokeStyle = "rgba(56, 189, 248, 0.34)";
    ctx.lineWidth = 1.2;
    ctx.beginPath();
    if (ctx.roundRect) ctx.roundRect(x, y, w, h, 8);
    else ctx.rect(x, y, w, h);
    ctx.stroke();

    // Corner precision L-brackets
    const b = 14;
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 2.4;
    const corners = [
      [x, y + b, x, y, x + b, y],
      [x + w - b, y, x + w, y, x + w, y + b],
      [x, y + h - b, x, y + h, x + b, y + h],
      [x + w - b, y + h, x + w, y + h, x + w, y + h - b],
    ];
    for (const c of corners) {
      ctx.beginPath(); ctx.moveTo(c[0], c[1]); ctx.lineTo(c[2], c[3]); ctx.lineTo(c[4], c[5]); ctx.stroke();
    }

    // Header strip inside viewport
    if (title || badge) {
      ctx.fillStyle = "rgba(14, 28, 52, 0.85)";
      ctx.fillRect(x + 1, y + 1, w - 2, 24);
      ctx.strokeStyle = "rgba(56, 189, 248, 0.25)";
      ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(x, y + 25); ctx.lineTo(x + w, y + 25); ctx.stroke();
      if (title) {
        ctx.font = "700 12px 'Microsoft YaHei', sans-serif";
        ctx.fillStyle = "#7dd3fc";
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText(title, x + 12, y + 13);
      }
      if (badge) {
        ctx.font = "700 11px 'JetBrains Mono', 'Microsoft YaHei', monospace";
        ctx.fillStyle = "#fbbf24";
        ctx.textAlign = "right";
        ctx.textBaseline = "middle";
        ctx.fillText(badge, x + w - 12, y + 13);
      }
    }
    ctx.restore();
  }

  function fillWater(ctx, x, y, w, h, t, opts) {
    opts = opts || {};
    const amp = opts.amp !== undefined ? opts.amp : 3.0;
    const colTop = opts.colTop || "rgba(14, 165, 233, 0.42)";
    const colBot = opts.colBot || "rgba(3, 37, 76, 0.78)";
    ctx.save();
    const grad = ctx.createLinearGradient(0, y, 0, y + h);
    grad.addColorStop(0, colTop);
    grad.addColorStop(1, colBot);
    ctx.beginPath();
    ctx.moveTo(x, y + h);
    for (let px = 0; px <= w; px += 8) {
      const wy = y + Math.sin(px * 0.045 + t * 3.4) * amp + Math.cos(px * 0.09 - t * 2.1) * (amp * 0.4);
      ctx.lineTo(x + px, wy);
    }
    ctx.lineTo(x + w, y + h);
    ctx.closePath();
    ctx.fillStyle = grad;
    ctx.fill();

    // Glowing wave crest
    ctx.beginPath();
    for (let px = 0; px <= w; px += 8) {
      const wy = y + Math.sin(px * 0.045 + t * 3.4) * amp + Math.cos(px * 0.09 - t * 2.1) * (amp * 0.4);
      if (px === 0) ctx.moveTo(x + px, wy); else ctx.lineTo(x + px, wy);
    }
    ctx.strokeStyle = "rgba(125, 211, 252, 0.88)";
    ctx.lineWidth = 2;
    ctx.stroke();

    // Subtle current streamlines
    ctx.strokeStyle = "rgba(186, 230, 253, 0.22)";
    ctx.lineWidth = 1.2;
    for (let i = 0; i < 4; i++) {
      const sy = y + h * (0.22 + i * 0.2);
      const sx = x + ((t * 55 + i * 97) % Math.max(40, w - 40));
      ctx.beginPath();
      ctx.moveTo(sx, sy);
      ctx.lineTo(Math.min(x + w - 4, sx + 34), sy);
      ctx.stroke();
    }
    ctx.restore();
  }

  function fillConcrete(ctx, pts, opts) {
    opts = opts || {};
    ctx.save();
    ctx.beginPath();
    pts.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
    ctx.closePath();

    let minY = 1e9, maxY = -1e9, minX = 1e9, maxX = -1e9;
    pts.forEach(p => { minX = Math.min(minX, p[0]); maxX = Math.max(maxX, p[0]); minY = Math.min(minY, p[1]); maxY = Math.max(maxY, p[1]); });
    const g = ctx.createLinearGradient(minX, minY, maxX, maxY);
    g.addColorStop(0, opts.c0 || "#64748b");
    g.addColorStop(0.5, opts.c1 || "#475569");
    g.addColorStop(1, opts.c2 || "#334155");
    ctx.fillStyle = g;
    ctx.fill();

    // Diagonal CAD hatching inside concrete
    ctx.save();
    ctx.clip();
    ctx.strokeStyle = "rgba(226, 232, 240, 0.16)";
    ctx.lineWidth = 1;
    const step = 10;
    for (let d = minX - (maxY - minY); d < maxX + (maxY - minY); d += step) {
      ctx.beginPath(); ctx.moveTo(d, minY); ctx.lineTo(d + (maxY - minY), maxY); ctx.stroke();
    }
    ctx.restore();

    ctx.beginPath();
    pts.forEach((p, i) => (i === 0 ? ctx.moveTo(p[0], p[1]) : ctx.lineTo(p[0], p[1])));
    ctx.closePath();
    ctx.strokeStyle = opts.stroke || "#cbd5e1";
    ctx.lineWidth = 2;
    ctx.stroke();
    ctx.restore();
  }

  function fillBedrock(ctx, x, y, w, h, color) {
    ctx.save();
    const g = ctx.createLinearGradient(0, y, 0, y + h);
    g.addColorStop(0, color || "#3b322c");
    g.addColorStop(1, "#1c1917");
    ctx.fillStyle = g;
    ctx.fillRect(x, y, w, h);
    ctx.strokeStyle = "rgba(214, 211, 209, 0.18)";
    ctx.lineWidth = 1;
    for (let gx = x + 12; gx < x + w; gx += 26) {
      ctx.beginPath();
      ctx.moveTo(gx, y + 4);
      ctx.lineTo(gx - 8, y + h * 0.5);
      ctx.lineTo(gx + 6, y + h - 4);
      ctx.stroke();
    }
    ctx.strokeStyle = "#a8a29e";
    ctx.lineWidth = 1.6;
    ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x + w, y); ctx.stroke();
    ctx.restore();
  }

  function drawForceArrow(ctx, x1, y1, x2, y2, color, label, t, opts) {
    opts = opts || {};
    const lw = opts.lw || 3.2;
    const ang = Math.atan2(y2 - y1, x2 - x1);
    const len = Math.hypot(x2 - x1, y2 - y1);
    ctx.save();
    ctx.shadowColor = color;
    ctx.shadowBlur = 10;
    ctx.strokeStyle = color;
    ctx.lineWidth = lw;
    ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();

    // Animated pulse dot traveling along arrow
    if (len > 24) {
      const f = ((t * 1.4) % 1);
      const px = lerp(x1, x2, f), py = lerp(y1, y2, f);
      ctx.fillStyle = "#ffffff";
      ctx.beginPath(); ctx.arc(px, py, 3.2, 0, Math.PI * 2); ctx.fill();
    }

    // Crisp filled arrowhead
    const ah = opts.ah || 11;
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.moveTo(x2, y2);
    ctx.lineTo(x2 - ah * Math.cos(ang - 0.42), y2 - ah * Math.sin(ang - 0.42));
    ctx.lineTo(x2 - ah * Math.cos(ang + 0.42), y2 - ah * Math.sin(ang + 0.42));
    ctx.closePath();
    ctx.fill();
    ctx.shadowBlur = 0;

    if (label) {
      const lx = opts.lx !== undefined ? opts.lx : (x1 + x2) * 0.5;
      const ly = opts.ly !== undefined ? opts.ly : (y1 + y2) * 0.5 - 14;
      ctx.font = "700 12px 'Microsoft YaHei', sans-serif";
      const tw = ctx.measureText(label).width;
      ctx.fillStyle = "rgba(6, 13, 26, 0.88)";
      ctx.fillRect(lx - tw / 2 - 6, ly - 10, tw + 12, 20);
      ctx.strokeStyle = color;
      ctx.lineWidth = 1;
      ctx.strokeRect(lx - tw / 2 - 6, ly - 10, tw + 12, 20);
      ctx.fillStyle = "#f8fafc";
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(label, lx, ly);
    }
    ctx.restore();
  }

  function drawDimension(ctx, x1, y1, x2, y2, label, color) {
    color = color || "#94a3b8";
    ctx.save();
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.2;
    ctx.setLineDash([4, 3]);
    ctx.beginPath(); ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke();
    ctx.setLineDash([]);
    const ang = Math.atan2(y2 - y1, x2 - x1) + Math.PI / 2;
    const tk = 6;
    for (const [px, py] of [[x1, y1], [x2, y2]]) {
      ctx.beginPath();
      ctx.moveTo(px - Math.cos(ang) * tk, py - Math.sin(ang) * tk);
      ctx.lineTo(px + Math.cos(ang) * tk, py + Math.sin(ang) * tk);
      ctx.stroke();
    }
    if (label) {
      const mx = (x1 + x2) / 2, my = (y1 + y2) / 2;
      ctx.font = "700 11px 'JetBrains Mono', 'Microsoft YaHei', monospace";
      const tw = ctx.measureText(label).width;
      ctx.fillStyle = "rgba(6, 13, 26, 0.9)";
      ctx.fillRect(mx - tw / 2 - 5, my - 9, tw + 10, 18);
      ctx.fillStyle = color;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(label, mx, my);
    }
    ctx.restore();
  }

  function drawShipSilhouette(ctx, cx, cy, scale, color) {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(scale, scale);
    ctx.fillStyle = color || "#f8fafc";
    // Hull
    ctx.beginPath();
    ctx.moveTo(-34, 0); ctx.lineTo(36, 0); ctx.lineTo(28, 12); ctx.lineTo(-28, 12);
    ctx.closePath(); ctx.fill();
    // Red keel stripe
    ctx.fillStyle = "#ef4444";
    ctx.fillRect(-27, 8, 54, 4);
    // Bridge / containers
    ctx.fillStyle = "#cbd5e1";
    ctx.fillRect(-22, -10, 14, 10);
    ctx.fillStyle = "#38bdf8";
    ctx.fillRect(-4, -8, 12, 8);
    ctx.fillStyle = "#f59e0b";
    ctx.fillRect(10, -8, 12, 8);
    ctx.restore();
  }

  /* ── MODULE 1: EP03 Curie-point Mid-Atlantic Ridge Magnetic Tape (Rich Layered v2) ── */
  function drawCurieRidge(ctx, x, y, w, h, t, mode) {
    const isStripes = (mode === "stripes");
    viewport(ctx, x, y, w, h,
      isStripes ? "对称磁条带 × 船载磁力仪实测曲线 // MAGNETIC STRIPES" : "居里点热剩磁机制 × 地幔对流剖面 // CURIE-POINT 580°C",
      isStripes ? "SYMMETRIC +nT / -nT" : "1200°C → 580°C LOCK");
    const ix = x + 12, iy = y + 30, iw = w - 24, ih = h - 38;
    const cx = ix + iw * 0.5;

    // Layout bands (fills 100% of viewport with rich geophysical layers — ZERO empty void!)
    const oceanTop = iy;
    const ridgePeakY = iy + ih * 0.34;
    const crustTopBase = iy + ih * 0.42;
    const crustH = ih * 0.27;
    const mantleTop = crustTopBase + crustH;
    const mantleH = iy + ih - mantleTop;

    // 1. Deep Ocean Layer
    fillWater(ctx, ix, oceanTop, iw, crustTopBase - oceanTop + 16, t, { amp: 2.2 });

    // 2. Asthenosphere / Upper Mantle glowing thermal layer (fills entire bottom!)
    ctx.save();
    const mGrad = ctx.createLinearGradient(0, mantleTop - 10, 0, iy + ih);
    mGrad.addColorStop(0, "#451a03");
    mGrad.addColorStop(0.35, "#7c2d12");
    mGrad.addColorStop(0.75, "#991b1b");
    mGrad.addColorStop(1, "#450a0a");
    ctx.fillStyle = mGrad;
    ctx.fillRect(ix, mantleTop - 6, iw, mantleH + 6);

    // Mantle convection cells (glowing curved thermal circulation arrows on left & right)
    ctx.strokeStyle = "rgba(251, 146, 60, 0.38)";
    ctx.lineWidth = 2.2;
    for (const side of [-1, 1]) {
      for (let ring = 0; ring < 2; ring++) {
        const rx = cx + side * (115 + ring * 135);
        const ry = mantleTop + mantleH * 0.54;
        const rw = 82 + ring * 18, rh = mantleH * 0.34;
        ctx.beginPath();
        ctx.ellipse(rx, ry, rw, rh, 0, 0, Math.PI * 2);
        ctx.stroke();
        // Moving magma heat packet along convection loop
        const ang = (side > 0 ? 1 : -1) * (t * 1.4 + ring * 1.8);
        const px = rx + Math.cos(ang) * rw;
        const py = ry + Math.sin(ang) * rh;
        ctx.fillStyle = "#fde047";
        ctx.beginPath(); ctx.arc(px, py, 3.6, 0, Math.PI * 2); ctx.fill();
      }
    }
    ctx.restore();

    // 3. Elevated Mid-Atlantic Ridge Topography + Spreading Oceanic Crust Magnetic Zebra Stripes
    const stripeW = 46;
    const shift = (t * 18) % (stripeW * 2);
    function ridgeSurfY(px) {
      const d = Math.abs(px - cx);
      // Realistic central rift valley notch + elevated volcanic ridge flanks tapering down to abyssal plain
      if (d < 16) return ridgePeakY + 12 - (d / 16) * 12;
      const flank = Math.exp(-Math.pow((d - 16) / 145, 1.4));
      return crustTopBase - flank * (crustTopBase - ridgePeakY);
    }

    ctx.save();
    // Clip crust polygon to real bathymetry ridge profile!
    ctx.beginPath();
    ctx.moveTo(ix, mantleTop);
    for (let px = ix; px <= ix + iw; px += 8) ctx.lineTo(px, ridgeSurfY(px));
    ctx.lineTo(ix + iw, mantleTop);
    ctx.closePath();
    ctx.clip();

    for (const side of [-1, 1]) {
      for (let i = -2; i < 12; i++) {
        const d0 = i * stripeW + shift;
        const bx = side > 0 ? (cx + d0) : (cx - d0 - stripeW);
        const normal = ((i % 2) === 0);
        const cg = ctx.createLinearGradient(0, ridgePeakY, 0, mantleTop);
        if (normal) {
          cg.addColorStop(0, "rgba(251, 191, 36, 0.88)");
          cg.addColorStop(1, "rgba(180, 83, 9, 0.82)");
        } else {
          cg.addColorStop(0, "rgba(37, 99, 235, 0.86)");
          cg.addColorStop(1, "rgba(30, 58, 138, 0.90)");
        }
        ctx.fillStyle = cg;
        ctx.fillRect(bx, ridgePeakY - 6, stripeW, mantleTop - ridgePeakY + 12);
        ctx.strokeStyle = "rgba(15, 23, 42, 0.55)";
        ctx.lineWidth = 1.2;
        ctx.strokeRect(bx, ridgePeakY - 6, stripeW, mantleTop - ridgePeakY + 12);

        // Basalt rock stipple texture
        ctx.fillStyle = "rgba(255,255,255,0.12)";
        ctx.fillRect(bx + 8, crustTopBase + 8, 5, 2);
        ctx.fillRect(bx + 26, crustTopBase + 26, 6, 2);

        // Frozen N/S magnetic dipole arrow + polarity badge (+ / -)
        const mx = bx + stripeW * 0.5;
        const my = crustTopBase + crustH * 0.44;
        const dir = normal ? -1 : 1;
        ctx.strokeStyle = normal ? "#fef9c3" : "#dbeafe";
        ctx.lineWidth = 2.4;
        ctx.beginPath(); ctx.moveTo(mx, my - dir * 15); ctx.lineTo(mx, my + dir * 15); ctx.stroke();
        ctx.fillStyle = normal ? "#fef9c3" : "#dbeafe";
        ctx.beginPath();
        ctx.moveTo(mx, my + dir * 15);
        ctx.lineTo(mx - 5.5, my + dir * 7);
        ctx.lineTo(mx + 5.5, my + dir * 7);
        ctx.closePath(); ctx.fill();

        ctx.font = "700 11px 'Consolas', monospace";
        ctx.fillStyle = normal ? "#451a03" : "#bfdbfe";
        ctx.textAlign = "center";
        ctx.fillText(normal ? "N+" : "S-", mx, my + 28);
      }
    }
    ctx.restore();

    // Crisp seafloor basalt outline along ridge topography
    ctx.save();
    ctx.beginPath();
    for (let px = ix; px <= ix + iw; px += 6) {
      const sy = ridgeSurfY(px);
      if (px === ix) ctx.moveTo(px, sy); else ctx.lineTo(px, sy);
    }
    ctx.strokeStyle = "#e2e8f0"; ctx.lineWidth = 2.0; ctx.stroke();

    // 4. Central Glowing Magma Conduit + Disordered Spinning Dipoles (> 580°C)
    const mg = ctx.createRadialGradient(cx, iy + ih - 8, 8, cx, ridgePeakY + 24, 96);
    mg.addColorStop(0, "rgba(254, 249, 195, 0.98)");
    mg.addColorStop(0.32, "rgba(249, 115, 22, 0.92)");
    mg.addColorStop(0.68, "rgba(220, 38, 38, 0.78)");
    mg.addColorStop(1, "rgba(127, 29, 29, 0.0)");
    ctx.fillStyle = mg;
    ctx.beginPath();
    ctx.moveTo(cx - 64, iy + ih);
    ctx.quadraticCurveTo(cx - 22, mantleTop - 10, cx - 12, ridgePeakY + 10);
    ctx.lineTo(cx + 12, ridgePeakY + 10);
    ctx.quadraticCurveTo(cx + 22, mantleTop - 10, cx + 64, iy + ih);
    ctx.closePath();
    ctx.fill();

    // Disordered spinning magnetic dipoles inside hot magma (> 580°C)
    for (let k = 0; k < 7; k++) {
      const dx = cx + Math.sin(k * 2.1 + t * 1.6) * (10 + (k % 3) * 8);
      const dy = mantleTop + 14 + (k * 10);
      const spin = t * 5.2 + k * 1.3;
      ctx.strokeStyle = "#fef08a"; ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.moveTo(dx - Math.cos(spin) * 6, dy - Math.sin(spin) * 6);
      ctx.lineTo(dx + Math.cos(spin) * 6, dy + Math.sin(spin) * 6);
      ctx.stroke();
    }

    // 580°C Curie Isotherm Glowing Dashed Boundary Line!
    ctx.strokeStyle = "#f97316";
    ctx.lineWidth = 2.2;
    ctx.setLineDash([7, 5]);
    ctx.beginPath();
    ctx.moveTo(ix, mantleTop);
    ctx.lineTo(cx - 32, mantleTop);
    ctx.quadraticCurveTo(cx, ridgePeakY + 26, cx + 32, mantleTop);
    ctx.lineTo(ix + iw, mantleTop);
    ctx.stroke();
    ctx.setLineDash([]);

    // 5. TOP OCEAN OVERLAY: Live Symmetric Magnetic Anomaly Curve (+nT / -nT) + Survey Ship!
    const waveBaseY = oceanTop + (ridgePeakY - oceanTop) * 0.56;
    ctx.strokeStyle = "rgba(103, 232, 249, 0.30)";
    ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(ix + 8, waveBaseY); ctx.lineTo(ix + iw - 8, waveBaseY); ctx.stroke();

    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 2.6;
    ctx.shadowColor = "#38bdf8"; ctx.shadowBlur = 8;
    ctx.beginPath();
    for (let px = ix + 8; px <= ix + iw - 8; px += 4) {
      const dist = Math.abs(px - cx);
      const phase = ((dist - shift) / stripeW) * Math.PI;
      const amp = 22 * Math.cos(phase) * (0.75 + 0.25 * Math.cos(dist * 0.01));
      const py = waveBaseY - amp;
      if (px === ix + 8) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    ctx.stroke();
    ctx.shadowBlur = 0;

    // Survey ship towing magnetometer across ocean surface (stays right of top-left label!)
    const shipX = ix + 310 + ((t * 48) % Math.max(120, iw - 370));
    drawShipSilhouette(ctx, shipX, oceanTop + 14, 0.62, "#f8fafc");
    ctx.strokeStyle = "#fbbf24"; ctx.lineWidth = 1.4; ctx.setLineDash([3, 3]);
    ctx.beginPath(); ctx.moveTo(shipX - 18, oceanTop + 20); ctx.lineTo(shipX - 52, waveBaseY); ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = "#fbbf24"; ctx.beginPath(); ctx.arc(shipX - 52, waveBaseY, 4.5, 0, Math.PI * 2); ctx.fill();

    // 6. Clean, Readable Labels (12-13px, zero clutter)
    ctx.font = "700 12px 'Microsoft YaHei', sans-serif";
    ctx.fillStyle = "#7dd3fc"; ctx.textAlign = "left";
    ctx.fillText("船载磁力仪实测曲线 (+nT / -nT 镜像对称)", ix + 10, oceanTop + 16);

    // Spreading force arrows on left & right of rift valley
    drawForceArrow(ctx, cx - 22, ridgePeakY + 8, cx - 128, ridgePeakY + 8, "#fbbf24", "向西扩张", t, { ly: ridgePeakY - 12 });
    drawForceArrow(ctx, cx + 22, ridgePeakY + 8, cx + 128, ridgePeakY + 8, "#fbbf24", "向东扩张", t, { ly: ridgePeakY - 12 });

    // Mantle & Curie isotherm tags (bottom band — rich & informative!)
    ctx.fillStyle = "rgba(6, 13, 26, 0.82)";
    ctx.fillRect(ix + 10, iy + ih - 28, 224, 22);
    ctx.strokeStyle = "#f97316"; ctx.lineWidth = 1.2; ctx.strokeRect(ix + 10, iy + ih - 28, 224, 22);
    ctx.font = "700 12px 'Microsoft YaHei', sans-serif";
    ctx.fillStyle = "#fdba74"; ctx.textAlign = "left";
    ctx.fillText("— 居里点 580°C 等温线 · 过线即锁磁", ix + 16, iy + ih - 13);

    ctx.fillStyle = "rgba(6, 13, 26, 0.82)";
    ctx.fillRect(cx - 88, iy + ih - 28, 176, 22);
    ctx.strokeStyle = "#ef4444"; ctx.strokeRect(cx - 88, iy + ih - 28, 176, 22);
    ctx.fillStyle = "#fef08a"; ctx.textAlign = "center";
    ctx.fillText("1200°C 地幔岩浆上涌", cx, iy + ih - 13);

    ctx.fillStyle = "rgba(6, 13, 26, 0.82)";
    ctx.fillRect(ix + iw - 226, iy + ih - 28, 216, 22);
    ctx.strokeStyle = "#38bdf8"; ctx.strokeRect(ix + iw - 226, iy + ih - 28, 216, 22);
    ctx.fillStyle = "#bae6fd"; ctx.textAlign = "right";
    ctx.fillText("0 Ma → 2 Ma → 4 Ma 越远越古老", ix + iw - 16, iy + ih - 13);
    ctx.restore();
  }

  /* ── MODULE 2: EP03 Glomar Challenger DP Sonar & 4-Thruster Closed Loop ── */
  function drawDrillShip(ctx, x, y, w, h, t, mode) {
    viewport(ctx, x, y, w, h, mode === "thruster" ? "四推进器动力定位闭环 // DYNAMIC POSITIONING" : "6000m 深海声呐信标定位 // ACOUSTIC BEACON", "NO ANCHOR // DP");
    const ix = x + 16, iy = y + 34, iw = w - 32, ih = h - 46;
    const wy = iy + 54, seaBedY = iy + ih - 32;
    fillWater(ctx, ix, wy, iw, seaBedY - wy, t, { amp: 3.2 });
    fillBedrock(ctx, ix, seaBedY, iw, 32, "#292524");

    const cx = ix + iw * 0.5;
    const drift = mode === "thruster" ? Math.sin(t * 2.6) * 4 : Math.sin(t * 1.8) * 9;
    const sx = cx + drift;

    // Hull + Derrick Tower
    ctx.save();
    ctx.fillStyle = "#e2e8f0";
    ctx.beginPath();
    ctx.moveTo(sx - 68, wy - 6); ctx.lineTo(sx + 74, wy - 6);
    ctx.lineTo(sx + 60, wy + 12); ctx.lineTo(sx - 58, wy + 12);
    ctx.closePath(); ctx.fill();
    ctx.fillStyle = "#ef4444"; ctx.fillRect(sx - 56, wy + 6, 114, 6);
    // Bridge
    ctx.fillStyle = "#94a3b8"; ctx.fillRect(sx - 50, wy - 22, 26, 16);
    // Tall lattice derrick
    ctx.strokeStyle = "#f8fafc"; ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(sx - 10, wy - 6); ctx.lineTo(sx - 3, wy - 44);
    ctx.lineTo(sx + 3, wy - 44); ctx.lineTo(sx + 10, wy - 6);
    ctx.moveTo(sx - 8, wy - 18); ctx.lineTo(sx + 8, wy - 18);
    ctx.moveTo(sx - 6, wy - 30); ctx.lineTo(sx + 6, wy - 30);
    ctx.stroke();

    // 6000m Drill Pipe descending to seafloor
    ctx.strokeStyle = "#f59e0b"; ctx.lineWidth = 2.6;
    ctx.beginPath(); ctx.moveTo(sx, wy - 42); ctx.lineTo(cx, seaBedY + 12); ctx.stroke();

    // Seafloor acoustic beacon + pulsing sonar rings
    const bx = cx + 82, by = seaBedY - 4;
    ctx.fillStyle = "#22d3ee";
    ctx.beginPath(); ctx.arc(bx, by, 6, 0, Math.PI * 2); ctx.fill();
    for (let k = 0; k < 4; k++) {
      const r = ((t * 70 + k * 45) % 180);
      const a = Math.max(0, 1 - r / 180) * 0.7;
      ctx.strokeStyle = `rgba(34, 211, 238, ${a.toFixed(2)})`;
      ctx.lineWidth = 1.6;
      ctx.beginPath(); ctx.arc(bx, by, r, Math.PI, Math.PI * 2); ctx.stroke();
    }
    // Acoustic signal line to hull hydrophone
    ctx.strokeStyle = "rgba(34, 211, 238, 0.75)";
    ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.moveTo(bx, by); ctx.lineTo(sx + 18, wy + 12); ctx.stroke();
    ctx.setLineDash([]);

    // 4 Lateral Thruster plumes
    if (mode === "thruster") {
      drawForceArrow(ctx, sx - 135, wy - 16, sx - 76, wy - 16, "#ef4444", "海浪/洋流推力", t, { ly: wy - 34 });
      drawForceArrow(ctx, sx + 78, wy + 22, sx + 145, wy + 22, "#22c55e", "四推进器反向顶流", t, { ly: wy + 44 });
      for (const tx of [sx - 46, sx - 28, sx + 28, sx + 46]) {
        const jet = 14 + Math.sin(t * 14 + tx) * 5;
        ctx.fillStyle = "rgba(56, 189, 248, 0.78)";
        ctx.beginPath();
        ctx.moveTo(tx, wy + 14); ctx.lineTo(tx + jet, wy + 10); ctx.lineTo(tx + jet, wy + 18);
        ctx.closePath(); ctx.fill();
      }
    }
    drawDimension(ctx, cx - 140, wy + 12, cx - 140, seaBedY, "水深 ~6,000 m", "#7dd3fc");
    ctx.restore();
  }

  /* ── MODULE 3: EP04 Laser Theodolite + Hydraulic Jack Steering (Crystal-Clear Causal Cutaway!) ── */
  function drawTBMGuide(ctx, x, y, w, h, t, mode, dur) {
    dur = Math.max(4.0, Number(dur) || 9.0);
    if (mode === "slurry") {
      viewport(ctx, x, y, w, h, "14.14m 泥水加压盾构 · 膨润土泥膜闭环 // SLURRY TBM", "Ø 14.14 m");
      const ix = x + 16, iy = y + 34, iw = w - 32, ih = h - 46;
      const midY = iy + ih * 0.54;
      fillBedrock(ctx, ix, iy, iw, ih, "#26333d");
      ctx.fillStyle = "#0b1320"; ctx.fillRect(ix, midY - 56, iw * 0.68, 112);
      for (let rx = ix + 10; rx < ix + iw * 0.54; rx += 26) {
        ctx.strokeStyle = "rgba(148,163,184,0.45)"; ctx.lineWidth = 2;
        ctx.strokeRect(rx, midY - 56, 24, 10); ctx.strokeRect(rx, midY + 46, 24, 10);
      }
      const tx = ix + iw * 0.64;
      ctx.save(); ctx.translate(tx, midY);
      const sg = ctx.createLinearGradient(0, -48, 0, 48);
      sg.addColorStop(0, "#94a3b8"); sg.addColorStop(0.5, "#475569"); sg.addColorStop(1, "#1e293b");
      ctx.fillStyle = sg; ctx.fillRect(-82, -46, 152, 92);
      ctx.strokeStyle = "#e2e8f0"; ctx.lineWidth = 2; ctx.strokeRect(-82, -46, 152, 92);
      ctx.fillStyle = "#f59e0b";
      for (let k = -36; k <= 36; k += 14) ctx.fillRect(70, k + Math.sin(t * 8 + k) * 3 - 4, 12, 8);
      ctx.fillStyle = "rgba(217,119,6,0.58)"; ctx.fillRect(82, -48, 16, 96);
      ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 5; ctx.beginPath(); ctx.moveTo(-260, -16); ctx.lineTo(68, -16); ctx.stroke();
      ctx.strokeStyle = "#d97706"; ctx.lineWidth = 5; ctx.beginPath(); ctx.moveTo(68, 16); ctx.lineTo(-260, 16); ctx.stroke();
      for (let i = 0; i < 6; i++) {
        const px1 = -240 + ((t * 90 + i * 52) % 300);
        const px2 = 60 - ((t * 90 + i * 52) % 300);
        ctx.fillStyle = "#bae6fd"; ctx.beginPath(); ctx.arc(px1, -16, 3.2, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = "#fde68a"; ctx.beginPath(); ctx.arc(px2, 16, 3.5, 0, Math.PI * 2); ctx.fill();
      }
      ctx.restore();
      drawForceArrow(ctx, tx + 96, midY - 22, tx + 130, midY - 22, "#f59e0b", "膨润土泥浆膜平衡水土压", t, { lx: tx + 40, ly: iy + 22 });
      return;
    }

    const isJack = (mode === "jack");
    viewport(ctx, x, y, w, h,
      isJack ? "千斤顶差动纠偏原理：下排加压 → 把偏航刀盘抬回中线" : "无卫星信号怎么定向？地面垂准入井 + 激光基准线",
      isJack ? "DIFF-THRUST STEERING" : "LASER ALIGNMENT");
    const ix = x + 14, iy = y + 32, iw = w - 28, ih = h - 42;
    const uAll = clamp(t / Math.max(1.0, dur - 0.4), 0, 1);

    // Split layout: Left 68% = Underground Cutaway | Right 30% = Magnified Optical Target Reticle Inset!
    const cutW = iw * 0.67;
    const insetX = ix + cutW + 14, insetW = iw - cutW - 14;
    const midY = iy + ih * 0.62;

    // 1. Rock cutaway background
    fillBedrock(ctx, ix, iy + 36, cutW, ih - 36, "#2c3540");
    // Surface ground strip at very top (for laser vertical shaft mode)
    ctx.fillStyle = "#1e293b"; ctx.fillRect(ix, iy, cutW, 36);
    ctx.strokeStyle = "#64748b"; ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.moveTo(ix, iy + 36); ctx.lineTo(ix + cutW, iy + 36); ctx.stroke();

    // Vertical control shaft on far left bringing surface coordinates underground!
    const shaftX = ix + 56;
    ctx.fillStyle = "#090f1c"; ctx.fillRect(shaftX - 18, iy + 36, 36, midY + 46 - (iy + 36));
    ctx.strokeStyle = "#94a3b8"; ctx.lineWidth = 1.6;
    ctx.strokeRect(shaftX - 18, iy + 36, 36, midY + 46 - (iy + 36));
    // Surface GPS/control tower
    ctx.fillStyle = "#22c55e"; ctx.fillRect(shaftX - 14, iy + 12, 28, 22);
    ctx.font = "700 11px 'Microsoft YaHei', sans-serif"; ctx.fillStyle = "#86efac"; ctx.textAlign = "left";
    ctx.fillText("① 地面控制网", shaftX + 20, iy + 24);
    // Green vertical plumb laser down the shaft
    ctx.save(); ctx.strokeStyle = "#22c55e"; ctx.lineWidth = 2.4; ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.moveTo(shaftX, iy + 34); ctx.lineTo(shaftX, midY); ctx.stroke();
    ctx.setLineDash([]); ctx.restore();

    // Horizontal excavated tunnel behind TBM
    ctx.fillStyle = "#090f1c"; ctx.fillRect(shaftX + 18, midY - 46, cutW - (shaftX - ix) - 68, 92);
    for (let rx = shaftX + 24; rx < ix + cutW - 180; rx += 24) {
      ctx.strokeStyle = "rgba(148,163,184,0.42)"; ctx.lineWidth = 1.8;
      ctx.strokeRect(rx, midY - 46, 22, 9); ctx.strokeRect(rx, midY + 37, 22, 9);
    }

    // Laser theodolite mounted at tunnel wall shooting red reference beam!
    ctx.fillStyle = "#ef4444"; ctx.fillRect(shaftX - 8, midY - 8, 18, 16);
    const beamLen = isJack ? (cutW - 140) : lerp(40, cutW - 140, clamp(uAll * 1.6, 0, 1));
    ctx.save();
    ctx.strokeStyle = "#ef4444"; ctx.lineWidth = 2.6;
    ctx.shadowColor = "#ef4444"; ctx.shadowBlur = 10;
    ctx.beginPath(); ctx.moveTo(shaftX + 10, midY); ctx.lineTo(shaftX + 10 + beamLen, midY); ctx.stroke();
    ctx.restore();

    // Compute ONE-WAY drift & correction curve in 'jack' mode!
    // [0..0.32]: visibly pitches DOWN (-0.14 rad, drift -18mm)
    // [0.32..0.72]: bottom jacks extend strongly, smoothly lifting nose back to 0.00!
    // [0.72..1.00]: locked cleanly on centerline (0.0mm)
    let pitchRad = 0, driftMm = 0, botPush = 24, topPush = 24, statusTxt = "轴线对齐 · 偏差 0.0 mm", statusCol = "#22c55e";
    if (isJack) {
      if (uAll < 0.30) {
        const p = clamp(uAll / 0.28, 0, 1);
        pitchRad = lerp(0, 0.14, p);
        driftMm = Math.round(lerp(0, -18, p));
        statusTxt = `检测到偏航 ${driftMm} mm！`; statusCol = "#ef4444";
      } else if (uAll < 0.76) {
        const p = clamp((uAll - 0.30) / 0.44, 0, 1);
        pitchRad = lerp(0.14, 0, p);
        driftMm = Math.round(lerp(-18, 0, p));
        botPush = 48; topPush = 16; // Bottom hydraulic jacks visibly push HARDER to steer nose UP!
        statusTxt = "下排千斤顶加压 → 抬回中线"; statusCol = "#38bdf8";
      } else {
        pitchRad = 0; driftMm = 0; botPush = 28; topPush = 28;
        statusTxt = "纠偏完成 · 偏差 < 1 mm ✓"; statusCol = "#22c55e";
      }
    }

    // TBM body
    const tx = ix + cutW - 115;
    ctx.save();
    ctx.translate(tx, midY + driftMm * 0.55);
    ctx.rotate(pitchRad);
    const sg = ctx.createLinearGradient(0, -40, 0, 40);
    sg.addColorStop(0, "#94a3b8"); sg.addColorStop(0.5, "#475569"); sg.addColorStop(1, "#1e293b");
    ctx.fillStyle = sg; ctx.fillRect(-58, -38, 116, 76);
    ctx.strokeStyle = "#e2e8f0"; ctx.lineWidth = 2; ctx.strokeRect(-58, -38, 116, 76);
    // Rotating cutterhead teeth
    ctx.fillStyle = "#f59e0b";
    for (let k = -30; k <= 30; k += 12) ctx.fillRect(58, k + Math.sin(t * 9 + k) * 2 - 4, 10, 8);
    // Top & Bottom Hydraulic Jacks (clearly labeled!)
    ctx.fillStyle = topPush > 32 ? "#38bdf8" : "#64748b";
    ctx.fillRect(-58 - topPush, -30, topPush, 12);
    ctx.fillStyle = botPush > 32 ? "#38bdf8" : "#64748b";
    if (botPush > 32) { ctx.shadowColor = "#38bdf8"; ctx.shadowBlur = 14; }
    ctx.fillRect(-58 - botPush, 18, botPush, 12);
    ctx.shadowBlur = 0;
    ctx.restore();

    // Clear step labels inside cutaway
    ctx.font = "700 12px 'Microsoft YaHei', sans-serif"; ctx.textAlign = "left";
    ctx.fillStyle = "#fca5a5"; ctx.fillText("② 激光经纬仪射出基准红线", shaftX + 26, midY - 14);
    if (isJack) {
      ctx.fillStyle = botPush > 32 ? "#7dd3fc" : "#94a3b8";
      ctx.fillText(botPush > 32 ? "下排千斤顶加大推力 6000t →" : "分组液压千斤顶", tx - 210, midY + 56);
    }

    // 2. RIGHT PANEL: Magnified Optical Target Reticle Inset (光敏靶放大特写!)
    ctx.save();
    ctx.fillStyle = "rgba(9, 18, 34, 0.92)";
    ctx.fillRect(insetX, iy, insetW, ih);
    ctx.strokeStyle = statusCol; ctx.lineWidth = 2;
    ctx.strokeRect(insetX, iy, insetW, ih);

    ctx.font = "700 12px 'Microsoft YaHei', sans-serif";
    ctx.fillStyle = "#e2e8f0"; ctx.textAlign = "center";
    ctx.fillText("③ 盾构尾光敏靶 (放大特写)", insetX + insetW * 0.5, iy + 20);

    const rcx = insetX + insetW * 0.5, rcy = iy + ih * 0.50;
    for (const r of [64, 42, 20]) {
      ctx.strokeStyle = "rgba(56,189,248,0.45)"; ctx.lineWidth = 1.4;
      ctx.beginPath(); ctx.arc(rcx, rcy, r, 0, Math.PI * 2); ctx.stroke();
    }
    ctx.strokeStyle = "rgba(148,163,184,0.5)"; ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.moveTo(rcx - 72, rcy); ctx.lineTo(rcx + 72, rcy); ctx.moveTo(rcx, rcy - 72); ctx.lineTo(rcx, rcy + 72); ctx.stroke();

    // Glowing red laser dot moving visibly OFF-CENTER when drifting, then sliding RIGHT BACK to bullseye!
    const dotY = rcy - driftMm * 2.2;
    ctx.fillStyle = "#ef4444"; ctx.shadowColor = "#ef4444"; ctx.shadowBlur = 14;
    ctx.beginPath(); ctx.arc(rcx, dotY, 7, 0, Math.PI * 2); ctx.fill();
    ctx.shadowBlur = 0;

    // Live status pill at bottom of reticle inset
    ctx.fillStyle = statusCol;
    ctx.font = "700 13px 'Microsoft YaHei', sans-serif";
    ctx.fillText(statusTxt, rcx, iy + ih - 22);
    ctx.restore();
  }

  /* ── MODULE 3B: EP04 English Channel Geology Split (UK Chalk Marl vs France 15m Fault Seepage) ── */
  function drawChannelGeology(ctx, x, y, w, h, t) {
    viewport(ctx, x, y, w, h, "英吉利海峡海底地质纵剖面 // 英国致密白垩岩 vs 法国 15m 断层渗水", "15 m FAULT STEP");
    const ix = x + 14, iy = y + 32, iw = w - 28, ih = h - 42;
    const seaH = ih * 0.28, seaBot = iy + seaH;
    const midX = ix + iw * 0.54;

    fillWater(ctx, ix, iy, iw, seaH, t, { amp: 2.2 });

    // Left (UK): Smooth intact Chalk Marl (impermeable blue-grey!)
    ctx.fillStyle = "#334155"; ctx.fillRect(ix, seaBot, midX - ix, ih - seaH);
    ctx.fillStyle = "#475569"; ctx.fillRect(ix, seaBot + 36, midX - ix, ih - seaH - 64); // Chalk marl band

    // Right (France): Fractured chalk dropped 15m by jagged vertical fault!
    ctx.fillStyle = "#292524"; ctx.fillRect(midX, seaBot, ix + iw - midX, ih - seaH);
    ctx.fillStyle = "#475569"; ctx.fillRect(midX, seaBot + 78, ix + iw - midX, ih - seaH - 86); // Dropped 15m!

    // Jagged fault line + high-pressure blue seawater pouring down cracks on French side!
    ctx.save();
    ctx.strokeStyle = "#ef4444"; ctx.lineWidth = 3.2;
    ctx.beginPath();
    ctx.moveTo(midX, seaBot); ctx.lineTo(midX - 8, seaBot + 48); ctx.lineTo(midX + 10, seaBot + 104); ctx.lineTo(midX - 4, iy + ih);
    ctx.stroke();
    // Animated blue seepage streaks along French fractures
    for (let k = 0; k < 5; k++) {
      const fx = midX + 34 + k * 66;
      ctx.strokeStyle = "rgba(56, 189, 248, 0.72)"; ctx.lineWidth = 2.2; ctx.setLineDash([6, 6]);
      ctx.beginPath(); ctx.moveTo(fx, seaBot); ctx.lineTo(fx - 12, seaBot + 96); ctx.stroke();
      const dropY = seaBot + ((t * 65 + k * 23) % 92);
      ctx.fillStyle = "#7dd3fc"; ctx.beginPath(); ctx.arc(fx - (dropY - seaBot) * 0.12, dropY, 3.2, 0, Math.PI * 2); ctx.fill();
    }
    ctx.setLineDash([]);

    // Tunnel path boring smoothly on UK side vs hitting water fractures on French side
    const tunY = seaBot + 66;
    ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 8;
    ctx.beginPath(); ctx.moveTo(ix + 10, tunY); ctx.lineTo(midX - 18, tunY); ctx.stroke();
    ctx.strokeStyle = "#f59e0b"; ctx.lineWidth = 8;
    ctx.beginPath(); ctx.moveTo(ix + iw - 10, tunY + 26); ctx.lineTo(midX + 18, tunY + 26); ctx.stroke();

    drawDimension(ctx, midX + 20, seaBot + 36, midX + 20, seaBot + 78, "断层错位 15m", "#ef4444");
    ctx.font = "700 13px 'Microsoft YaHei', sans-serif"; ctx.textAlign = "left";
    ctx.fillStyle = "#bae6fd"; ctx.fillText("英国侧：致密白垩泥灰岩（几乎不渗水，掘进极快）", ix + 16, seaBot + 24);
    ctx.fillStyle = "#fca5a5"; ctx.fillText("法国侧：岩层断裂渗水，必须换特种盾构！", midX + 32, seaBot + 24);
    ctx.restore();
  }

  /* ── MODULE 3C: EP04 Earth Pressure Balance TBM (EPB-TBM) Dedicated Cutaway ── */
  function drawEPBShield(ctx, x, y, w, h, t) {
    viewport(ctx, x, y, w, h, "法国侧破局原理：土压平衡盾构机 // EPB-TBM SEALED CHAMBER", "11 BAR SEALED");
    const ix = x + 14, iy = y + 32, iw = w - 28, ih = h - 42;
    const midY = iy + ih * 0.56;
    fillBedrock(ctx, ix, iy, iw, ih, "#292524");

    // Fractured water-bearing rock on the right
    ctx.fillStyle = "rgba(14, 165, 233, 0.28)";
    ctx.fillRect(ix + iw * 0.66, iy, iw * 0.34, ih);
    // Completed concrete-lined tunnel on the left
    ctx.fillStyle = "#090f1c"; ctx.fillRect(ix, midY - 58, iw * 0.56, 116);
    for (let rx = ix + 12; rx < ix + iw * 0.48; rx += 26) {
      ctx.strokeStyle = "#94a3b8"; ctx.lineWidth = 2;
      ctx.strokeRect(rx, midY - 58, 24, 12); ctx.strokeRect(rx, midY + 46, 24, 12);
    }

    // EPB Shield body + Pressurized Muck Chamber (密闭土舱!)
    const sx = ix + iw * 0.48;
    ctx.fillStyle = "#475569"; ctx.fillRect(sx, midY - 50, 146, 100);
    ctx.strokeStyle = "#e2e8f0"; ctx.lineWidth = 2.2; ctx.strokeRect(sx, midY - 50, 146, 100);
    // Sealed pressurized earth chamber at front of shield (filled with amber/brown pressurized muck!)
    ctx.fillStyle = "rgba(217, 119, 6, 0.72)"; ctx.fillRect(sx + 92, midY - 48, 52, 96);
    ctx.strokeStyle = "#fde047"; ctx.lineWidth = 2; ctx.strokeRect(sx + 92, midY - 48, 52, 96);
    // Cutterhead
    ctx.fillStyle = "#f59e0b";
    for (let k = -40; k <= 40; k += 16) ctx.fillRect(sx + 146, midY + k + Math.sin(t * 8 + k) * 3 - 5, 12, 10);

    // Sealed Screw Conveyor (螺旋出土机) extracting muck slowly without losing pressure!
    ctx.save();
    ctx.strokeStyle = "#cbd5e1"; ctx.lineWidth = 14;
    ctx.beginPath(); ctx.moveTo(sx + 114, midY + 28); ctx.lineTo(sx - 96, midY - 12); ctx.stroke();
    ctx.strokeStyle = "#f59e0b"; ctx.lineWidth = 4; ctx.setLineDash([8, 8]);
    ctx.lineDashOffset = t * 40;
    ctx.beginPath(); ctx.moveTo(sx + 110, midY + 27); ctx.lineTo(sx - 92, midY - 11); ctx.stroke();
    ctx.setLineDash([]);
    ctx.restore();

    // Opposing pressure balance arrows at excavation face!
    drawForceArrow(ctx, sx + 104, midY - 18, sx + 148, midY - 18, "#fbbf24", "① 密闭土舱内压 (11 bar) →", t, { lx: sx + 22, ly: iy + 26 });
    drawForceArrow(ctx, sx + 240, midY - 18, sx + 164, midY - 18, "#38bdf8", "← 外部高压裂隙水 (11 bar)", t, { lx: sx + 250, ly: iy + 26 });
    ctx.font = "700 12px 'Microsoft YaHei', sans-serif"; ctx.fillStyle = "#fde68a"; ctx.textAlign = "left";
    ctx.fillText("② 螺旋出土机带压排渣", sx - 160, midY - 30);
    ctx.fillStyle = "#bae6fd";
    ctx.fillText("③ 后方管片立刻拼装防水成环", ix + 18, midY + 76);
  }

  /* ── MODULE 4: EP04 Three-Bore Parallel Tunnel + Piston-Relief Ducts ── */
  function drawThreeBores(ctx, x, y, w, h, t) {
    viewport(ctx, x, y, w, h, "两主一服三洞并联 × 活塞风泄压管 // 3-BORE RELIEF", "375 m INTERVAL");
    const ix = x + 16, iy = y + 34, iw = w - 32, ih = h - 46;
    fillBedrock(ctx, ix, iy, iw, ih, "#2d3748");

    const cy = iy + ih * 0.58;
    const cL = ix + iw * 0.24, cM = ix + iw * 0.5, cR = ix + iw * 0.76;

    // Overhead arched piston-relief duct
    ctx.save();
    ctx.strokeStyle = "#38bdf8";
    ctx.lineWidth = 10;
    ctx.beginPath();
    ctx.moveTo(cL, cy - 42);
    ctx.quadraticCurveTo(cM, iy + 20, cR, cy - 42);
    ctx.stroke();
    ctx.strokeStyle = "#082f49";
    ctx.lineWidth = 6;
    ctx.stroke();
    // Animated pressure pulse packets moving through relief duct
    for (let i = 0; i < 5; i++) {
      const u = (t * 0.65 + i * 0.2) % 1;
      const px = (1 - u) * (1 - u) * cL + 2 * (1 - u) * u * cM + u * u * cR;
      const py = (1 - u) * (1 - u) * (cy - 42) + 2 * (1 - u) * u * (iy + 20) + u * u * (cy - 42);
      ctx.fillStyle = "#67e8f9";
      ctx.shadowColor = "#22d3ee"; ctx.shadowBlur = 8;
      ctx.beginPath(); ctx.arc(px, py, 4.5, 0, Math.PI * 2); ctx.fill();
    }
    ctx.shadowBlur = 0;

    // Horizontal cross-passageways to central service tunnel
    ctx.fillStyle = "#0f172a";
    ctx.fillRect(cL + 40, cy - 8, cR - cL - 80, 16);
    ctx.strokeStyle = "#fbbf24"; ctx.lineWidth = 1.6;
    ctx.strokeRect(cL + 40, cy - 8, cR - cL - 80, 16);

    // Three circular lined bores
    const bores = [
      { cx: cL, r: 44, col: "#38bdf8", lbl: "北行主洞 Ø7.6m" },
      { cx: cM, r: 28, col: "#fbbf24", lbl: "中央服务洞 Ø4.8m" },
      { cx: cR, r: 44, col: "#38bdf8", lbl: "南行主洞 Ø7.6m" },
    ];
    for (const b of bores) {
      ctx.fillStyle = "#475569";
      ctx.beginPath(); ctx.arc(b.cx, cy, b.r + 7, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#060c18";
      ctx.beginPath(); ctx.arc(b.cx, cy, b.r, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = b.col; ctx.lineWidth = 2.4;
      ctx.stroke();
      ctx.font = "700 12px 'Microsoft YaHei', sans-serif";
      ctx.fillStyle = "#e2e8f0"; ctx.textAlign = "center";
      ctx.fillText(b.lbl, b.cx, cy + b.r + 22);
    }
    // High-speed train headlight in left bore
    ctx.fillStyle = "#e2e8f0";
    ctx.beginPath(); ctx.roundRect(cL - 18, cy - 12, 36, 26, 6); ctx.fill();
    ctx.fillStyle = "#fef08a";
    ctx.beginPath(); ctx.arc(cL - 9, cy + 4, 3.5, 0, Math.PI * 2); ctx.arc(cL + 9, cy + 4, 3.5, 0, Math.PI * 2); ctx.fill();

    ctx.font = "700 12px 'Microsoft YaHei', sans-serif";
    ctx.fillStyle = "#67e8f9"; ctx.textAlign = "center";
    ctx.fillText("活塞风泄压管 · 瞬间分流高铁气压波", cM, iy + 18);
    ctx.restore();
  }

  /* ── MODULE 5: EP05 Pilot Bore Probe & Two-Liquid Grouting Shell ── */
  function drawPilotGrouting(ctx, x, y, w, h, t, mode) {
    viewport(ctx, x, y, w, h,
      mode === "grout" ? "水泥 + 水玻璃双液高压注浆止水壳 // TWO-LIQUID GROUT" : "下方先导洞超前水平探水 // PILOT BORE PROBE",
      "24 BAR HYDRO");
    const ix = x + 16, iy = y + 34, iw = w - 32, ih = h - 46;
    fillBedrock(ctx, ix, iy, iw, ih, "#2c2a35");

    // Inclined fault fracture zone with high-pressure water pocket
    const fx = ix + iw * 0.68;
    ctx.save();
    ctx.fillStyle = "rgba(14, 165, 233, 0.35)";
    ctx.beginPath();
    ctx.moveTo(fx - 26, iy); ctx.lineTo(fx + 36, iy);
    ctx.lineTo(fx + 10, iy + ih); ctx.lineTo(fx - 52, iy + ih);
    ctx.closePath(); ctx.fill();
    ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 1.6; ctx.setLineDash([5, 4]); ctx.stroke(); ctx.setLineDash([]);

    // Main tunnel (upper) & Pilot bore (lower)
    const mainY = iy + ih * 0.38, pilotY = iy + ih * 0.74;
    if (mode === "grout") {
      // Expanding radial dual-liquid waterproof shell around main tunnel ahead of face
      const p = clamp(t / 4.2, 0.15, 1.0);
      const rad = 76 * p;
      const gx = ix + iw * 0.56;
      const g = ctx.createRadialGradient(gx, mainY, 16, gx, mainY, rad + 26);
      g.addColorStop(0, "rgba(251, 191, 36, 0.85)");
      g.addColorStop(0.6, "rgba(56, 189, 248, 0.55)");
      g.addColorStop(1, "rgba(56, 189, 248, 0.0)");
      ctx.fillStyle = g;
      ctx.beginPath(); ctx.arc(gx, mainY, rad + 26, 0, Math.PI * 2); ctx.fill();
      // Radial injection jets
      for (let a = -1.2; a <= 1.2; a += 0.3) {
        ctx.strokeStyle = a % 0.6 === 0 ? "#fbbf24" : "#e2e8f0";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(gx, mainY);
        ctx.lineTo(gx + Math.cos(a) * rad, mainY + Math.sin(a) * rad);
        ctx.stroke();
      }
    }

    // Tunnel excavations
    ctx.fillStyle = "#090f1d";
    ctx.fillRect(ix, mainY - 22, iw * 0.52, 44);
    ctx.strokeStyle = "#f59e0b"; ctx.lineWidth = 2.2;
    ctx.strokeRect(ix, mainY - 22, iw * 0.52, 44);

    ctx.fillStyle = "#090f1d";
    ctx.fillRect(ix, pilotY - 12, iw * 0.58, 24);
    ctx.strokeStyle = "#22d3ee"; ctx.lineWidth = 2;
    ctx.strokeRect(ix, pilotY - 12, iw * 0.58, 24);

    // Horizontal probe drill ahead from pilot bore
    const probeLen = 90 + Math.sin(t * 2.5) * 18;
    ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 3;
    ctx.beginPath(); ctx.moveTo(ix + iw * 0.58, pilotY); ctx.lineTo(ix + iw * 0.58 + probeLen, pilotY); ctx.stroke();
    // Radar cone
    ctx.fillStyle = "rgba(34, 211, 238, 0.20)";
    ctx.beginPath();
    ctx.moveTo(ix + iw * 0.58 + probeLen, pilotY);
    ctx.arc(ix + iw * 0.58 + probeLen, pilotY, 54, -0.45, 0.45);
    ctx.closePath(); ctx.fill();

    ctx.font = "700 12px 'Microsoft YaHei', sans-serif";
    ctx.fillStyle = "#fde68a"; ctx.fillText("主铁路洞", ix + 18, mainY + 4);
    ctx.fillStyle = "#67e8f9"; ctx.fillText("超前先导洞 + 水平探水孔", ix + 18, pilotY + 4);
    ctx.fillStyle = "#7dd3fc"; ctx.fillText("高压断层水囊", fx - 24, iy + 22);
    ctx.restore();
  }

  /* ── MODULE 6: EP06 Umihotaru Revetment & Flexible Seismic Seam ── */
  function drawUmihotaruCutaway(ctx, x, y, w, h, t, mode) {
    viewport(ctx, x, y, w, h,
      mode === "seismic" ? "沉箱基座柔性抗震防水接缝 // SEISMIC BELLOWS" : "海萤人工岛斜坡防撞护岸 × 桥转隧 // UMIHOTARU",
      "650 m ISLAND");
    const ix = x + 16, iy = y + 34, iw = w - 32, ih = h - 46;
    const wy = iy + ih * 0.36, bedY = iy + ih * 0.72;
    fillWater(ctx, ix, wy, iw, bedY - wy, t, { amp: 2.5 });
    fillBedrock(ctx, ix, bedY, iw, iy + ih - bedY, "#28313b");

    const cx = ix + iw * 0.52;
    // Artificial Island sloped concrete caisson & armor revetment
    fillConcrete(ctx, [
      [cx - 150, bedY + 12], [cx - 95, wy - 26], [cx + 95, wy - 26], [cx + 150, bedY + 12]
    ], { c0: "#64748b", c1: "#475569", c2: "#334155", stroke: "#cbd5e1" });

    // Highway bridge deck descending smoothly from right into island & subsea tunnel on left
    ctx.save();
    ctx.strokeStyle = "#f59e0b"; ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.moveTo(ix + iw - 10, wy - 38);
    ctx.lineTo(cx + 60, wy - 26);
    ctx.quadraticCurveTo(cx - 20, wy - 22, cx - 95, bedY + 20);
    ctx.lineTo(ix + 10, bedY + 20);
    ctx.stroke();

    if (mode === "seismic") {
      // Glowing flexing accordion rubber-steel seismic joint at tunnel-caisson interface
      const jx = cx - 108, jy = bedY + 20;
      const flex = Math.sin(t * 5.2) * 5;
      ctx.strokeStyle = "#22d3ee"; ctx.lineWidth = 3;
      ctx.shadowColor = "#22d3ee"; ctx.shadowBlur = 10;
      ctx.beginPath();
      for (let k = -2; k <= 2; k++) {
        ctx.moveTo(jx + k * 7 + flex * (k * 0.25), jy - 16);
        ctx.lineTo(jx + k * 7 + 3.5 + flex * (k * 0.25), jy + 16);
      }
      ctx.stroke();
      ctx.shadowBlur = 0;
      drawForceArrow(ctx, jx - 70, jy - 24, jx - 16, jy - 8, "#22d3ee", "柔性抗震防水接缝 · 消化强震位移", t, { lx: jx - 40, ly: jy - 36 });
    } else {
      // Approaching cargo ship deflected by sloped armor revetment
      drawShipSilhouette(ctx, cx - 205 + Math.sin(t * 1.8) * 14, wy - 4, 0.95, "#e2e8f0");
      drawForceArrow(ctx, cx - 150, wy - 8, cx - 110, wy - 28, "#ef4444", "斜坡护岸缓冲万吨巨轮撞击", t, { lx: cx - 150, ly: wy - 42 });
    }
    ctx.restore();
  }

  /* ── MODULE 7: EP07 Three Gorges Gravity Dam Forces & Ski-Jump Spillway (Voice-Synced Spotlight!) ──
   * opts: { mode: "force"|"spillway", focus: "all"|"pressure"|"weight"|"friction"|"resultant"|"flow"|"bucket"|"mist" }
   */
  function drawGravityDam(ctx, x, y, w, h, t, opts) {
    if (typeof opts === "string") opts = { mode: opts };
    opts = opts || {};
    const mode = opts.mode || "force";
    const focus = opts.focus || "all";
    const isLit = (key) => (focus === "all" || focus === key);
    const isPulse = (key) => (focus === key);
    const pulse = 0.65 + 0.35 * Math.sin(t * 9.0);
    const alphaOf = (key) => isLit(key) ? 1.0 : 0.82;

    viewport(ctx, x, y, w, h,
      mode === "spillway" ? "三峡深孔/表孔鼻坎挑流消能 // SKI-JUMP SPILLWAY" : "混凝土重力坝力学平衡 × 花岗岩基岩锁止 // GRAVITY DAM",
      mode === "spillway" ? "ENERGY DISSIPATION" : "185 m DAM");
    const ix = x + 16, iy = y + 34, iw = w - 32, ih = h - 46;
    const baseY = iy + ih * 0.78;
    const damL = ix + iw * 0.44, damTopW = 28, damBotW = 132, damTopY = iy + 24;

    // Granite bedrock foundation (glows bright amber border when focus === "resultant" or "friction")
    fillBedrock(ctx, ix, baseY, iw, iy + ih - baseY, "#3f3833");
    if (focus === "resultant" || focus === "friction") {
      ctx.save();
      ctx.strokeStyle = "#fbbf24"; ctx.lineWidth = 2.6;
      ctx.shadowColor = "#fbbf24"; ctx.shadowBlur = 12;
      ctx.strokeRect(damL - 10, baseY + 2, damBotW + 50, iy + ih - baseY - 6);
      ctx.restore();
    }

    // Upstream 175m Reservoir Water
    const waterY = damTopY + 18;
    fillWater(ctx, ix, waterY, damL - ix + 6, baseY - waterY, t, { amp: 2.6 });

    // Downstream tailwater
    const tailY = baseY - 36;
    fillWater(ctx, damL + damBotW - 6, tailY, ix + iw - (damL + damBotW - 6), baseY - tailY, t, { amp: 3.4, colTop: "rgba(56,189,248,0.48)" });

    // Trapezoidal Concrete Gravity Dam with CAD hatching
    fillConcrete(ctx, [
      [damL, baseY],
      [damL, damTopY],
      [damL + damTopW, damTopY],
      [damL + damBotW, baseY],
    ], { c0: "#94a3b8", c1: "#64748b", c2: "#334155", stroke: focus === "weight" ? "#fde047" : "#f8fafc" });

    if (mode === "spillway") {
      const sx = damL + 42, sy = damTopY + 72;
      // 1. Parabolic jet stream
      ctx.save();
      ctx.globalAlpha = (focus === "all" || focus === "flow" || focus === "bucket" || focus === "mist") ? 1.0 : 0.25;
      ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 7;
      ctx.shadowColor = "#38bdf8"; ctx.shadowBlur = 12;
      ctx.beginPath();
      ctx.moveTo(damL, sy - 6);
      ctx.quadraticCurveTo(sx + 48, sy + 14, sx + 86, sy - 10);
      if (focus !== "flow") {
        ctx.quadraticCurveTo(sx + 190, sy - 76, sx + 286, tailY + 6);
      }
      ctx.stroke();
      ctx.shadowBlur = 0;

      // 2. Flip-bucket spotlight ring when narrator says "鼻坎"!
      if (focus === "bucket" || focus === "all") {
        ctx.strokeStyle = "#fbbf24"; ctx.lineWidth = 2.8;
        ctx.shadowColor = "#fbbf24"; ctx.shadowBlur = 14;
        ctx.beginPath(); ctx.arc(sx + 76, sy - 4, 24 + Math.sin(t * 6) * 3, 0, Math.PI * 2); ctx.stroke();
        ctx.shadowBlur = 0;
        ctx.font = "700 13px 'Microsoft YaHei', sans-serif";
        ctx.fillStyle = "#fde047";
        ctx.fillText("向上翘起的鼻坎", sx + 18, sy + 36);
      }

      // 3. Animated mist/foam spray particles when narrator says "水雾 / 消能"!
      if (focus === "mist" || focus === "all") {
        for (let i = 0; i < 32; i++) {
          const u = ((t * 0.9 + i * 0.031) % 1);
          const px = (1 - u) * (1 - u) * (sx + 86) + 2 * (1 - u) * u * (sx + 190) + u * u * (sx + 286);
          const py = (1 - u) * (1 - u) * (sy - 10) + 2 * (1 - u) * u * (sy - 76) + u * u * (tailY + 6);
          const spread = Math.sin(i * 12.7 + t * 5) * (7 + u * 18);
          ctx.fillStyle = `rgba(224, 242, 254, ${(0.90 - u * 0.40).toFixed(2)})`;
          ctx.beginPath(); ctx.arc(px + spread * 0.4, py + spread, 2.5 + u * 3.8, 0, Math.PI * 2); ctx.fill();
        }
        ctx.font = "700 13px 'Microsoft YaHei', sans-serif";
        ctx.fillStyle = "#bae6fd";
        ctx.fillText("化作漫天水雾 · 空中耗散动能", sx + 100, sy - 58);
      }
      ctx.restore();
    } else {
      // 1. Hydrostatic pressure arrows (always clear; pulses bright on "pressure")
      ctx.save(); ctx.globalAlpha = alphaOf("pressure");
      if (isPulse("pressure")) { ctx.shadowColor = "#38bdf8"; ctx.shadowBlur = 18 * pulse; }
      for (let k = 1; k <= 4; k++) {
        const py = lerp(waterY + 12, baseY - 12, k / 4.4);
        const len = 34 + k * 24;
        drawForceArrow(ctx, damL - len, py, damL - 4, py, isPulse("pressure") ? "#7dd3fc" : "#38bdf8",
          k === 2 ? "静水压力 P (随深度递增)" : "", t,
          { lw: isPulse("pressure") ? 3.8 : 2.4, ah: 9, lx: damL - 128, ly: py - 18 });
      }
      ctx.restore();

      // 2. Concrete self-weight G downward (always clear; pulses bright on "weight")
      ctx.save(); ctx.globalAlpha = alphaOf("weight");
      if (isPulse("weight")) { ctx.shadowColor = "#fde047"; ctx.shadowBlur = 20 * pulse; }
      drawForceArrow(ctx, damL + 44, damTopY + 34, damL + 44, baseY - 26, isPulse("weight") ? "#fef08a" : "#fbbf24",
        "2,720万方混凝土自重 G ↓", t,
        { lw: isPulse("weight") ? 5.6 : 3.6, lx: damL + 132, ly: damTopY + 52 });
      ctx.restore();

      // 3. Resultant force R locking into granite bedrock (always clear; pulses bright on "resultant")
      ctx.save(); ctx.globalAlpha = alphaOf("resultant");
      if (isPulse("resultant")) { ctx.shadowColor = "#ef4444"; ctx.shadowBlur = 20 * pulse; }
      drawForceArrow(ctx, damL + 44, baseY - 22, damL + 114, baseY + 36, isPulse("resultant") ? "#fca5a5" : "#ef4444",
        "斜向合力压入花岗岩基岩", t,
        { lw: isPulse("resultant") ? 5.0 : 3.2, lx: damL + 190, ly: baseY + 26 });
      ctx.restore();

      // 4. Friction f along bedrock (always clear; pulses bright on "friction")
      ctx.save(); ctx.globalAlpha = alphaOf("friction");
      if (isPulse("friction")) { ctx.shadowColor = "#22c55e"; ctx.shadowBlur = 20 * pulse; }
      drawForceArrow(ctx, damL + 126, baseY + 8, damL + 18, baseY + 8, isPulse("friction") ? "#86efac" : "#22c55e",
        "基岩底面抗滑摩擦力 f ←", t,
        { lw: isPulse("friction") ? 4.8 : 3.0, lx: damL - 72, ly: baseY + 26 });
      ctx.restore();
    }
    drawDimension(ctx, ix + 18, damTopY, ix + 18, baseY, "185m", "#cbd5e1");
  }

  /* ── MODULE 8: EP07 Double-Lane 5-Stage Ship Lock (STRICT ONE-WAY STEP-BY-STEP, ZERO LOOPING!) ──
   * opts: { dir: "up"|"down", startStage: 0..4, endStage: 0..4, dur: PAGE_LEN, exitAtEnd: bool }
   * Each stage transition strictly follows physical sequence:
   *   [0.00..0.48]: gates CLOSED -> culvert glows -> active chamber water rises/drops ONCE to match target chamber (ship rides water!)
   *   [0.48..0.60]: gate between active & target OPENS (turns bright green)
   *   [0.60..1.00]: ship sails smoothly across into next chamber
   */
  function drawFiveStageLock(ctx, x, y, w, h, t, opts) {
    if (typeof opts === "string") opts = { dir: opts };
    opts = opts || {};
    const isUp = (opts.dir !== "down");
    const dur = Math.max(3.0, Number(opts.dur) || 10.0);
    const s0 = opts.startStage != null ? opts.startStage : (isUp ? 0 : 4);
    const s1 = opts.endStage != null ? opts.endStage : (isUp ? 4 : 0);
    const exitAtEnd = opts.exitAtEnd !== false;

    const title = isUp
      ? (s1 <= 2 ? "双线五级船闸 · 上行第 1→3 级逐级充水抬船 // LOCK UP (1→3)"
                 : "双线五级船闸 · 上行第 3→5 级登顶驶入 175m 库区 // LOCK UP (3→5)")
      : "双线五级船闸 · 下行第 5→1 级逐级泄水降船 // LOCK DOWN (5→1)";
    viewport(ctx, x, y, w, h, title, isUp ? `STAGE ${s0 + 1} → ${s1 + 1}` : "STAGE 5 → 1");

    const ix = x + 16, iy = y + 34, iw = w - 32, ih = h - 46;
    const baseY = iy + ih - 24;
    const n = 5;
    const cw = iw / n;
    const stageH = [42, 72, 102, 132, 162];

    // Strict one-way normalized timeline [0..1] — NEVER loops!
    const uAll = clamp(t / Math.max(1.0, dur - 0.35), 0, 1);
    const steps = Math.max(1, Math.abs(s1 - s0));
    const totalPhases = steps + (exitAtEnd ? 0.45 : 0.0);
    const phasePos = uAll * totalPhases;

    let activeStage = s0;
    let waterLevels = stageH.slice();
    let openGateIdx = -1;
    let culvertActive = false;
    let shipX = ix + (s0 + 0.54) * cw;
    let shipWaterH = stageH[s0];
    let statusBadge = isUp ? "连通器充水平水" : "输水廊道泄水平水";

    if (phasePos < steps) {
      const k = Math.min(steps - 1, Math.floor(phasePos));
      const f = phasePos - k;
      const cur = isUp ? (s0 + k) : (s0 - k);
      const nxt = isUp ? (cur + 1) : (cur - 1);
      activeStage = cur;

      // Chambers already passed stay at their natural level; active chamber equalizes ONCE toward nxt
      if (f < 0.50) {
        // Phase A: Gates CLOSED, culvert filling/draining ONCE!
        const eq = clamp(f / 0.48, 0, 1);
        const hNow = lerp(stageH[cur], stageH[nxt], eq);
        waterLevels[cur] = hNow;
        culvertActive = true;
        shipX = ix + (cur + 0.54) * cw;
        shipWaterH = hNow;
        statusBadge = isUp
          ? `第 ${cur + 1} 级关门充水 → 与第 ${nxt + 1} 级持平`
          : `第 ${cur + 1} 级关门泄水 → 与第 ${nxt + 1} 级持平`;
      } else if (f < 0.62) {
        // Phase B: Equalized! Gate opens!
        waterLevels[cur] = stageH[nxt];
        openGateIdx = isUp ? nxt : cur;
        shipX = ix + (cur + 0.54) * cw;
        shipWaterH = stageH[nxt];
        statusBadge = `水位持平 · 打开第 ${Math.max(cur, nxt) + 1} 级人字门`;
      } else {
        // Phase C: Ship sails smoothly into next chamber!
        const sail = clamp((f - 0.62) / 0.36, 0, 1);
        waterLevels[cur] = stageH[nxt];
        openGateIdx = isUp ? nxt : cur;
        shipX = ix + (lerp(cur, nxt, sail) + 0.54) * cw;
        shipWaterH = stageH[nxt];
        statusBadge = isUp ? `船体平稳驶入第 ${nxt + 1} 级闸室` : `船体平稳驶入第 ${nxt + 1} 级闸室`;
      }
    } else {
      // Final hold or clean exit into upstream reservoir / downstream river
      activeStage = s1;
      const ex = clamp((phasePos - steps) / 0.45, 0, 1);
      if (exitAtEnd) {
        openGateIdx = isUp ? 5 : 0;
        shipX = ix + (isUp ? lerp(s1 + 0.54, n - 0.08, ex) : lerp(s1 + 0.54, 0.14, ex)) * cw;
        shipWaterH = stageH[s1];
        statusBadge = isUp ? "登顶第 5 级 · 稳步驶入 175m 上游库区" : "降至第 1 级 · 平稳驶出下游江面";
      } else {
        shipX = ix + (s1 + 0.54) * cw;
        shipWaterH = stageH[s1];
        statusBadge = `抵达第 ${s1 + 1} 级闸室 · 准备继续抬升`;
      }
    }

    // Draw all 5 chambers
    for (let i = 0; i < n; i++) {
      const cx = ix + i * cw;
      const wallH = stageH[i] + 18;
      fillConcrete(ctx, [[cx + 2, baseY], [cx + 2, baseY - wallH], [cx + 10, baseY - wallH], [cx + 10, baseY]], { stroke: "#94a3b8" });
      fillWater(ctx, cx + 10, baseY - waterLevels[i], cw - 12, waterLevels[i], t, { amp: 1.5 });

      // Miter gate on left boundary of chamber i
      const isOpen = (openGateIdx === i);
      ctx.save();
      ctx.strokeStyle = isOpen ? "#22c55e" : "#fbbf24";
      ctx.lineWidth = isOpen ? 2.4 : 4.0;
      if (isOpen) ctx.setLineDash([4, 4]);
      ctx.beginPath(); ctx.moveTo(cx + 6, baseY - wallH + 4); ctx.lineTo(cx + 6, baseY); ctx.stroke();
      ctx.restore();

      // Stage number label
      ctx.font = "700 12px 'Microsoft YaHei', sans-serif";
      ctx.fillStyle = (i === activeStage) ? "#fde047" : "#cbd5e1";
      ctx.textAlign = "center";
      ctx.fillText(`第 ${i + 1} 级`, cx + cw * 0.54, baseY + 15);
    }

    // Underground communicating-vessels culvert pipe (glows bright cyan ONLY while filling/draining!)
    ctx.save();
    ctx.strokeStyle = culvertActive ? "#38bdf8" : "rgba(56, 189, 248, 0.28)";
    ctx.lineWidth = culvertActive ? 6 : 4;
    if (culvertActive) { ctx.shadowColor = "#38bdf8"; ctx.shadowBlur = 12; }
    ctx.beginPath(); ctx.moveTo(ix + 20, baseY + 1); ctx.lineTo(ix + iw - 20, baseY + 1); ctx.stroke();
    ctx.shadowBlur = 0;
    ctx.restore();

    // Ship silhouette riding the exact water level of its chamber!
    drawShipSilhouette(ctx, shipX, baseY - shipWaterH - 6, 0.85, "#fef08a");

    // Live step status badge (top-left inside blueprint)
    ctx.save();
    ctx.font = "700 12px 'Microsoft YaHei', sans-serif";
    const tw = ctx.measureText(statusBadge).width + 20;
    ctx.fillStyle = "rgba(6, 13, 26, 0.88)";
    ctx.fillRect(ix + 8, iy + 6, tw, 24);
    ctx.strokeStyle = culvertActive ? "#38bdf8" : "#22c55e";
    ctx.lineWidth = 1.4;
    ctx.strokeRect(ix + 8, iy + 6, tw, 24);
    ctx.fillStyle = "#f8fafc";
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.fillText(statusBadge, ix + 18, iy + 18);
    ctx.restore();

    drawDimension(ctx, ix + iw - 12, baseY - 162, ix + iw - 12, baseY - 42, "113m", "#fbbf24");
  }

  /* ── MODULE 9: EP07 Vertical Ship Lift (STRICT ONE-WAY ASCENT + VOICE-SYNCED SPOTLIGHT!) ── */
  function drawVerticalShipLift(ctx, x, y, w, h, t, opts) {
    opts = opts || {};
    const mode = opts.mode || "lift"; // "entry" (ship enters & locks) or "lift" (0%->100% one-way climb)
    const focus = opts.focus || "all"; // "all" | "chamber" | "counterweight" | "gears"
    const dur = Math.max(3.0, Number(opts.dur) || 10.0);
    const isLit = (k) => (focus === "all" || focus === k);
    viewport(ctx, x, y, w, h,
      mode === "entry" ? "垂直升船机 · 进厢配平原理 // SHIP LIFT ENTRY & BALANCE"
                       : "垂直升船机 · 40 分钟单程直达 113m // ONE-WAY LIFT",
      "3,000 T // 40 MIN");
    const ix = x + 16, iy = y + 34, iw = w - 32, ih = h - 46;
    const cx = ix + iw * 0.5;
    const topY = iy + 18, botY = iy + ih - 14;

    // Twin concrete tower pylons + top bridge beam
    fillConcrete(ctx, [[cx - 145, botY], [cx - 145, topY], [cx - 110, topY], [cx - 110, botY]]);
    fillConcrete(ctx, [[cx + 110, botY], [cx + 110, topY], [cx + 145, topY], [cx + 145, botY]]);
    fillConcrete(ctx, [[cx - 145, topY], [cx + 145, topY], [cx + 145, topY + 20], [cx - 145, topY + 20]]);

    const uAll = clamp(t / Math.max(1.0, dur - 0.35), 0, 1);
    let liftFrac = 0;
    let shipOffsetX = 0;
    if (mode === "entry") {
      liftFrac = 0.0;
      shipOffsetX = lerp(-150, 0, clamp(uAll / 0.55, 0, 1));
    } else {
      liftFrac = clamp(uAll / 0.78, 0, 1);
      shipOffsetX = uAll > 0.80 ? lerp(0, 130, clamp((uAll - 0.80) / 0.20, 0, 1)) : 0;
    }

    const chamberY = lerp(botY - 52, topY + 44, liftFrac);
    const cwY = lerp(topY + 44, botY - 52, liftFrac);

    // Steel suspension cables over top pulleys (always clear; bright gold pulse on "counterweight")
    const pulse = 0.65 + 0.35 * Math.sin(t * 9.0);
    ctx.save();
    ctx.strokeStyle = isLit("counterweight") ? "#fde047" : "#cbd5e1";
    ctx.lineWidth = focus === "counterweight" ? 3.2 : 2.2;
    ctx.beginPath();
    ctx.moveTo(cx - 168, cwY); ctx.lineTo(cx - 168, topY + 8); ctx.lineTo(cx - 88, topY + 8); ctx.lineTo(cx - 88, chamberY);
    ctx.moveTo(cx + 168, cwY); ctx.lineTo(cx + 168, topY + 8); ctx.lineTo(cx + 88, topY + 8); ctx.lineTo(cx + 88, chamberY);
    ctx.stroke();

    // Twin golden counterweights (always visible; bright flash pulse on "counterweight")
    ctx.save();
    ctx.globalAlpha = isLit("counterweight") ? 1.0 : 0.85;
    if (focus === "counterweight") { ctx.shadowColor = "#fde047"; ctx.shadowBlur = 22 * pulse; }
    ctx.fillStyle = focus === "counterweight" ? "#fbbf24" : "#f59e0b";
    ctx.fillRect(cx - 186, cwY, 36, 42);
    ctx.fillRect(cx + 150, cwY, 36, 42);
    ctx.strokeStyle = "#fef3c7"; ctx.lineWidth = focus === "counterweight" ? 2.6 : 1.6;
    ctx.strokeRect(cx - 186, cwY, 36, 42);
    ctx.strokeRect(cx + 150, cwY, 36, 42);
    ctx.restore();

    // Water-filled steel ship chamber (always visible; bright flash pulse on "chamber")
    ctx.save();
    ctx.globalAlpha = 1.0;
    if (focus === "chamber") { ctx.shadowColor = "#38bdf8"; ctx.shadowBlur = 22 * pulse; }
    ctx.fillStyle = "#334155";
    ctx.fillRect(cx - 94, chamberY, 188, 36);
    fillWater(ctx, cx - 88, chamberY + 6, 176, 24, t, { amp: 1.0 });
    drawShipSilhouette(ctx, cx + shipOffsetX, chamberY + 4, 1.02, "#fef08a");
    ctx.strokeStyle = focus === "chamber" ? "#7dd3fc" : "#38bdf8"; ctx.lineWidth = focus === "chamber" ? 3.2 : 2.4;
    ctx.strokeRect(cx - 94, chamberY, 188, 36);
    ctx.restore();

    // Rotating rack-and-pinion gears (always visible; bright flash pulse on "gears")
    for (const gx of [cx - 102, cx + 102]) {
      ctx.save();
      ctx.globalAlpha = isLit("gears") ? 1.0 : 0.85;
      if (focus === "gears") { ctx.shadowColor = "#22d3ee"; ctx.shadowBlur = 20 * pulse; }
      ctx.translate(gx, chamberY + 18); ctx.rotate(liftFrac * Math.PI * 10);
      ctx.strokeStyle = "#22d3ee"; ctx.lineWidth = focus === "gears" ? 3.0 : 2.0;
      ctx.beginPath(); ctx.arc(0, 0, 8, 0, Math.PI * 2); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(-10, 0); ctx.lineTo(10, 0); ctx.moveTo(0, -10); ctx.lineTo(0, 10); ctx.stroke();
      ctx.restore();
    }

    const elevM = Math.round(62 + liftFrac * 113);
    drawForceArrow(ctx, cx + 210, chamberY + 34, cx + 210, chamberY - 22, "#22c55e",
      focus === "gears" ? "齿轮齿条驱动攀升 ↑" : `承船厢高程 ${elevM}m ↑`, t, { lx: cx + 266, ly: chamberY + 6 });
    drawForceArrow(ctx, cx - 210, cwY, cx - 210, cwY + 48, "#fbbf24", "平衡重等重配平 ↓", t, { lx: cx - 266, ly: cwY + 24 });
    ctx.restore();
  }

  /* ── MODULE 10: EP08 50Hz -> 600kV HVDC -> 60Hz Conversion & Francis Turbine ── */
  function drawHVDCGrid(ctx, x, y, w, h, t) {
    viewport(ctx, x, y, w, h, "跨国双频换流原理 // 50Hz → ±600kV HVDC → 60Hz", "800 km LOW LOSS");
    const ix = x + 16, iy = y + 34, iw = w - 32, ih = h - 46;
    const midY = iy + ih * 0.54;

    // 3 substations: 50Hz AC -> Rectifier -> 600kV HVDC -> Inverter -> 60Hz AC
    const x1 = ix + 110, x2 = ix + iw * 0.34, x3 = ix + iw * 0.68, x4 = ix + iw - 110;

    // Left 50Hz AC Cyan Wave
    ctx.save();
    ctx.strokeStyle = "#22d3ee"; ctx.lineWidth = 2.6;
    ctx.beginPath();
    for (let px = ix + 10; px <= x2 - 42; px += 3) {
      const py = midY + Math.sin(px * 0.085 - t * 5.0) * 28;
      if (px === ix + 10) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    ctx.stroke();

    // Right 60Hz AC Amber Wave (higher frequency!)
    ctx.strokeStyle = "#f59e0b"; ctx.lineWidth = 2.6;
    ctx.beginPath();
    for (let px = x3 + 42; px <= ix + iw - 10; px += 3) {
      const py = midY + Math.sin(px * 0.115 - t * 6.0) * 28;
      if (px === x3 + 42) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    ctx.stroke();

    // Twin ±600kV HVDC Transmission Lines with traveling energy packets
    for (const dy of [-14, 14]) {
      ctx.strokeStyle = "#fde047"; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(x2 + 42, midY + dy); ctx.lineTo(x3 - 42, midY + dy); ctx.stroke();
      for (let k = 0; k < 4; k++) {
        const px = lerp(x2 + 46, x3 - 46, ((t * 0.9 + k * 0.25) % 1));
        ctx.fillStyle = "#ffffff"; ctx.shadowColor = "#facc15"; ctx.shadowBlur = 10;
        ctx.beginPath(); ctx.arc(px, midY + dy, 4.2, 0, Math.PI * 2); ctx.fill();
      }
    }
    ctx.shadowBlur = 0;

    // Rectifier & Inverter Stations
    for (const [bx, lbl, sub, col] of [
      [x2, "整流站", "AC → DC", "#22d3ee"],
      [x3, "圣保罗逆变站", "DC → 60Hz", "#f59e0b"],
    ]) {
      ctx.fillStyle = "rgba(15, 23, 42, 0.92)";
      ctx.fillRect(bx - 42, midY - 34, 84, 68);
      ctx.strokeStyle = col; ctx.lineWidth = 2.2;
      ctx.strokeRect(bx - 42, midY - 34, 84, 68);
      ctx.font = "700 12px 'Microsoft YaHei', sans-serif";
      ctx.fillStyle = "#f8fafc"; ctx.textAlign = "center";
      ctx.fillText(lbl, bx, midY - 6);
      ctx.font = "700 11px 'JetBrains Mono', monospace";
      ctx.fillStyle = col;
      ctx.fillText(sub, bx, midY + 14);
    }

    ctx.font = "700 12px 'Microsoft YaHei', sans-serif";
    ctx.fillStyle = "#67e8f9"; ctx.textAlign = "center";
    ctx.fillText("巴拉圭 50Hz 交流", ix + 82, midY - 46);
    ctx.fillStyle = "#fde047";
    ctx.fillText("±600kV 高压直流 · 800 km 低损跨省输电", (x2 + x3) * 0.5, midY - 46);
    ctx.fillStyle = "#fbbf24";
    ctx.fillText("巴西 60Hz 交流并网", ix + iw - 82, midY - 46);
    ctx.restore();
  }

  function drawFrancisTurbine(ctx, x, y, w, h, t) {
    viewport(ctx, x, y, w, h, "118m 水头混流式水轮机 // FRANCIS TURBINE 700MW", "Ø 8.6 m RUNNER");
    const ix = x + 16, iy = y + 34, iw = w - 32, ih = h - 46;
    const cx = ix + iw * 0.56, cy = iy + ih * 0.62;

    // Steel penstock pipe feeding from upper left
    ctx.save();
    ctx.strokeStyle = "#475569"; ctx.lineWidth = 34;
    ctx.beginPath(); ctx.moveTo(ix + 30, iy + 24); ctx.quadraticCurveTo(cx - 120, iy + 24, cx - 50, cy); ctx.stroke();
    ctx.strokeStyle = "#0ea5e9"; ctx.lineWidth = 24;
    ctx.stroke();

    // Animated water velocity dots in penstock
    for (let i = 0; i < 6; i++) {
      const u = (t * 1.1 + i * 0.167) % 1;
      const px = (1 - u) * (1 - u) * (ix + 30) + 2 * (1 - u) * u * (cx - 120) + u * u * (cx - 50);
      const py = (1 - u) * (1 - u) * (iy + 24) + 2 * (1 - u) * u * (iy + 24) + u * u * cy;
      ctx.fillStyle = "#e0f2fe";
      ctx.beginPath(); ctx.arc(px, py, 4, 0, Math.PI * 2); ctx.fill();
    }

    // Spiral scroll case & spinning 12-blade Francis runner
    ctx.fillStyle = "#1e293b";
    ctx.beginPath(); ctx.arc(cx, cy, 56, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 3; ctx.stroke();

    ctx.save(); ctx.translate(cx, cy); ctx.rotate(t * 4.5);
    for (let b = 0; b < 12; b++) {
      ctx.rotate(Math.PI / 6);
      ctx.strokeStyle = "#fbbf24"; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.moveTo(10, 0); ctx.quadraticCurveTo(26, 10, 44, 4); ctx.stroke();
    }
    ctx.fillStyle = "#f8fafc"; ctx.beginPath(); ctx.arc(0, 0, 12, 0, Math.PI * 2); ctx.fill();
    ctx.restore();

    // Shaft & Generator Rotor above
    ctx.fillStyle = "#94a3b8"; ctx.fillRect(cx - 7, iy + 20, 14, cy - iy - 20);
    ctx.fillStyle = "#b45309"; ctx.fillRect(cx - 52, iy + 16, 104, 34);
    ctx.strokeStyle = "#fde047"; ctx.lineWidth = 2.2; ctx.strokeRect(cx - 52, iy + 16, 104, 34);
    ctx.font = "700 12px 'Microsoft YaHei', sans-serif";
    ctx.fillStyle = "#fef3c7"; ctx.textAlign = "center";
    ctx.fillText("700MW 发电机转子", cx, iy + 37);

    drawDimension(ctx, ix + 18, iy + 24, ix + 18, cy, "118m 水头", "#7dd3fc");
    ctx.restore();
  }

  /* ── MODULE 11: EP05 Train 12‰ Slope Limit (Steep Slip ✕ vs Gentle 30km Approach ✓) ── */
  function drawTrainSlopeLimit(ctx, x, y, w, h, t, dur) {
    dur = Math.max(4.0, Number(dur) || 10.0);
    viewport(ctx, x, y, w, h, "为什么青函总长 53.85km 但海底只有 23.3km？铁路 12‰ 爬坡极限！", "MAX SLOPE 12‰");
    const ix = x + 14, iy = y + 32, iw = w - 28, ih = h - 42;
    const uAll = clamp(t / Math.max(1.0, dur - 0.4), 0, 1);
    const leftW = iw * 0.45, rightX = ix + leftW + 16, rightW = iw - leftW - 16;

    // Left Box: Steep slope -> steel train wheels slip with red sparks ✕
    ctx.save();
    ctx.fillStyle = "rgba(30, 15, 22, 0.72)"; ctx.fillRect(ix, iy, leftW, ih);
    ctx.strokeStyle = "#ef4444"; ctx.lineWidth = 1.8; ctx.strokeRect(ix, iy, leftW, ih);
    ctx.strokeStyle = "#94a3b8"; ctx.lineWidth = 5;
    ctx.beginPath(); ctx.moveTo(ix + 24, iy + ih - 32); ctx.lineTo(ix + leftW - 24, iy + 46); ctx.stroke();
    // Slipping train body halfway up steep slope
    const slip = Math.sin(t * 14) * 4;
    ctx.save(); ctx.translate(ix + leftW * 0.48 + slip, iy + ih * 0.56 - slip * 0.6); ctx.rotate(-0.56);
    ctx.fillStyle = "#e2e8f0"; ctx.fillRect(-34, -18, 68, 18);
    ctx.fillStyle = "#ef4444"; ctx.beginPath(); ctx.arc(-18, 2, 5, 0, Math.PI * 2); ctx.arc(18, 2, 5, 0, Math.PI * 2); ctx.fill();
    ctx.restore();
    ctx.font = "900 16px 'Microsoft YaHei', sans-serif"; ctx.fillStyle = "#fca5a5"; ctx.textAlign = "center";
    ctx.fillText("✕ 陡坡铁轮打滑 · 爬不出 -240m 深坑", ix + leftW * 0.5, iy + 26);

    // Right Box: Gentle 12‰ slope -> train climbs smoothly, requiring 30.5km land approaches!
    ctx.fillStyle = "rgba(8, 28, 42, 0.72)"; ctx.fillRect(rightX, iy, rightW, ih);
    ctx.strokeStyle = "#22c55e"; ctx.lineWidth = 1.8; ctx.strokeRect(rightX, iy, rightW, ih);
    const p1 = [rightX + 20, iy + ih - 36], p2 = [rightX + rightW - 24, iy + 78];
    ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 5;
    ctx.beginPath(); ctx.moveTo(p1[0], p1[1]); ctx.lineTo(p2[0], p2[1]); ctx.stroke();
    const tx = lerp(p1[0] + 36, p2[0] - 36, uAll);
    const ty = lerp(p1[1] - 6, p2[1] - 6, uAll);
    ctx.save(); ctx.translate(tx, ty); ctx.rotate(-0.26);
    ctx.fillStyle = "#fde047"; ctx.fillRect(-38, -18, 76, 18);
    ctx.restore();
    ctx.font = "900 16px 'Microsoft YaHei', sans-serif"; ctx.fillStyle = "#86efac"; ctx.textAlign = "center";
    ctx.fillText("✓ 拉长至 12‰ 缓坡 → 两岸被迫建 30.5km 引洞", rightX + rightW * 0.5, iy + 26);
    ctx.font = "700 13px 'Microsoft YaHei', sans-serif"; ctx.fillStyle = "#bae6fd";
    ctx.fillText("每前进 1 公里最多爬升 12 米", rightX + rightW * 0.5, iy + ih - 14);
    ctx.restore();
  }

  /* ── MODULE 12: EP06 Tokyo Bay Dual Deadlock (Mega Ship Below + Haneda Jet Height Limit Above) ── */
  function drawTokyoBayDeadlock(ctx, x, y, w, h, t, dur) {
    dur = Math.max(4.0, Number(dur) || 10.0);
    viewport(ctx, x, y, w, h, "西侧为什么不能架桥？万吨巨轮主航道 × 羽田机场航线双重限高！", "DUAL DEADLOCK");
    const ix = x + 14, iy = y + 32, iw = w - 28, ih = h - 42;
    const uAll = clamp(t / Math.max(1.0, dur - 0.4), 0, 1);
    const wy = iy + ih * 0.64;
    fillWater(ctx, ix, wy, iw, iy + ih - wy, t, { amp: 2.4 });

    // Top: Haneda Airport descending passenger jet + red height limit slope!
    const jetX = lerp(ix + iw - 60, ix + 110, uAll);
    const jetY = lerp(iy + 24, iy + 84, uAll);
    ctx.save();
    ctx.strokeStyle = "#ef4444"; ctx.lineWidth = 2.6; ctx.setLineDash([8, 6]);
    ctx.beginPath(); ctx.moveTo(ix + 10, iy + 96); ctx.lineTo(ix + iw - 10, iy + 30); ctx.stroke();
    ctx.setLineDash([]);
    // Jet silhouette
    ctx.fillStyle = "#f8fafc";
    ctx.beginPath(); ctx.moveTo(jetX - 24, jetY); ctx.lineTo(jetX + 26, jetY - 6); ctx.lineTo(jetX + 20, jetY + 5); ctx.closePath(); ctx.fill();
    ctx.font = "700 13px 'Microsoft YaHei', sans-serif"; ctx.fillStyle = "#fca5a5"; ctx.textAlign = "left";
    ctx.fillText("① 羽田机场起降限高红线（桥塔太高会撞飞机！）", ix + 16, iy + 22);

    // Bottom: Mega container ship sailing under shipping channel
    const shipX = lerp(ix + 90, ix + iw - 110, uAll);
    drawShipSilhouette(ctx, shipX, wy - 8, 1.35, "#e2e8f0");
    // Tall mast/crane height
    ctx.strokeStyle = "#38bdf8"; ctx.lineWidth = 2.4;
    ctx.beginPath(); ctx.moveTo(shipX, wy - 20); ctx.lineTo(shipX, wy - 64); ctx.stroke();
    ctx.font = "700 13px 'Microsoft YaHei', sans-serif"; ctx.fillStyle = "#7dd3fc"; ctx.textAlign = "right";
    ctx.fillText("② 万吨巨轮主航道（桥太低会撞船！）", ix + iw - 16, wy + 26);

    // Center: Attempted bridge pylon colliding with red limit line -> RED X!
    const bx = ix + iw * 0.5;
    ctx.strokeStyle = "rgba(239, 68, 68, 0.72)"; ctx.lineWidth = 4;
    ctx.beginPath(); ctx.moveTo(bx, wy + 20); ctx.lineTo(bx, iy + 52); ctx.stroke();
    ctx.font = "900 26px 'Microsoft YaHei', sans-serif"; ctx.fillStyle = "#ef4444"; ctx.textAlign = "center";
    ctx.fillText("✕ 高桥撞限高 · 必须钻海底！", bx, iy + ih * 0.44);
    ctx.restore();
  }

  /* ── MODULE 13: EP08 50Hz vs 60Hz Direct Connection Crash ✕ ── */
  function drawFreqClash(ctx, x, y, w, h, t) {
    viewport(ctx, x, y, w, h, "跨国死局：巴拉圭 50Hz 与巴西 60Hz 电网直接相连 → 相位冲突瞬间炸机！", "50Hz ✕ 60Hz");
    const ix = x + 14, iy = y + 32, iw = w - 28, ih = h - 42;
    const midY = iy + ih * 0.54, cx = ix + iw * 0.5;

    ctx.save();
    // Left 50Hz cyan wave
    ctx.strokeStyle = "#22d3ee"; ctx.lineWidth = 3.2; ctx.beginPath();
    for (let px = ix + 16; px <= cx - 20; px += 3) {
      const py = midY + Math.sin(px * 0.065 - t * 5.0) * 42;
      if (px === ix + 16) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    ctx.stroke();
    // Right 60Hz amber wave
    ctx.strokeStyle = "#f59e0b"; ctx.lineWidth = 3.2; ctx.beginPath();
    for (let px = cx + 20; px <= ix + iw - 16; px += 3) {
      const py = midY + Math.sin(px * 0.095 + t * 6.0) * 42;
      if (px === cx + 20) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    ctx.stroke();

    // Red collision sparks at center junction
    const r = 24 + Math.sin(t * 16) * 8;
    ctx.fillStyle = "rgba(239, 68, 68, 0.35)"; ctx.beginPath(); ctx.arc(cx, midY, r + 14, 0, Math.PI * 2); ctx.fill();
    ctx.strokeStyle = "#ef4444"; ctx.lineWidth = 3.5; ctx.beginPath(); ctx.arc(cx, midY, r, 0, Math.PI * 2); ctx.stroke();
    ctx.font = "900 28px 'Microsoft YaHei', sans-serif"; ctx.fillStyle = "#fef08a"; ctx.textAlign = "center";
    ctx.fillText("✕", cx, midY + 9);

    ctx.font = "700 14px 'Microsoft YaHei', sans-serif";
    ctx.fillStyle = "#67e8f9"; ctx.fillText("巴拉圭电网：50 赫兹", ix + iw * 0.23, iy + 28);
    ctx.fillStyle = "#fbbf24"; ctx.fillText("巴西电网：60 赫兹", ix + iw * 0.77, iy + 28);
    ctx.fillStyle = "#fca5a5"; ctx.fillText("频率不同步 · 直接并网会瞬间烧毁发电机与变压器！", cx, iy + ih - 16);
    ctx.restore();
  }

  /* ── MODULE 14: EP08 Guaíra Falls Submersion & Fish Barrier Removal (One-Way!) ── */
  function drawGuairaFlood(ctx, x, y, w, h, t, dur) {
    dur = Math.max(4.0, Number(dur) || 9.0);
    viewport(ctx, x, y, w, h, "1982 蓄水生态剧变：瓜伊拉瀑布天然屏障淹没 → 上下游鱼群跨界混流", "ECOLOGICAL SHIFT");
    const ix = x + 14, iy = y + 32, iw = w - 28, ih = h - 42;
    const uAll = clamp(t / Math.max(1.0, dur - 0.4), 0, 1);
    const stepX = ix + iw * 0.48, topStepY = iy + ih * 0.46, botStepY = iy + ih * 0.78;

    // Rocky river step (Guaíra Falls cliff)
    fillBedrock(ctx, ix, topStepY, stepX - ix, iy + ih - topStepY, "#3f3833");
    fillBedrock(ctx, stepX, botStepY, ix + iw - stepX, iy + ih - botStepY, "#292524");

    // Reservoir water rises ONE-WAY from botStepY up past topStepY, submerging the waterfall!
    const waterY = lerp(botStepY - 22, topStepY - 46, uAll);
    fillWater(ctx, ix, Math.min(waterY, topStepY - 24), stepX - ix + 6, topStepY - Math.min(waterY, topStepY - 24), t, { amp: 2.0 });
    fillWater(ctx, stepX - 4, waterY, ix + iw - stepX + 4, botStepY - waterY, t, { amp: 2.6 });

    ctx.save();
    ctx.font = "700 13px 'Microsoft YaHei', sans-serif"; ctx.textAlign = "center";
    if (uAll < 0.45) {
      ctx.fillStyle = "#fca5a5"; ctx.fillText("原瓜伊拉瀑布悬崖：隔绝上下游鱼群百万年", stepX, topStepY - 42);
    } else {
      drawForceArrow(ctx, stepX - 140, waterY + 28, stepX + 140, waterY + 28, "#22c55e", "上游鱼群越过淹没瀑布 →", t, { ly: waterY + 10 });
      drawForceArrow(ctx, stepX + 140, waterY + 62, stepX - 140, waterY + 62, "#f59e0b", "← 下游鱼群逆流侵入上游", t, { ly: waterY + 82 });
    }
    ctx.restore();
  }

  global.BlueprintFX = {
    viewport, fillWater, fillConcrete, fillBedrock, drawForceArrow, drawDimension, drawShipSilhouette,
    drawCurieRidge, drawDrillShip, drawTBMGuide, drawChannelGeology, drawEPBShield, drawThreeBores, drawPilotGrouting,
    drawUmihotaruCutaway, drawGravityDam, drawFiveStageLock, drawVerticalShipLift,
    drawHVDCGrid, drawFrancisTurbine, drawTrainSlopeLimit, drawTokyoBayDeadlock, drawFreqClash, drawGuairaFlood,
  };
})(window);
