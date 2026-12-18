/* EP.09 v2 — Douyin Map Explainer 6-Layer Visual Engine (16:9 inside 9:16)
 *
 * Strictly implements skills/15_douyin-map-explainer/SKILL.md:
 *   - 9:16 vertical container (1080 x 1920) with pure dark obsidian letterbox
 *   - Top black zone: thin horizontal chapter progress bar directly above 16:9 frame
 *   - Middle 16:9 stage (1080 x 608 at Y: 656..1264):
 *       L0: Desaturated MapLibre GL JS Esri World_Imagery satellite base map
 *       L1: Region highlight fill + glowing neon-gold border (#F5C542) + vignette
 *       L2: Geodesic curved vector paths (red/gold/green) + ship/geological cutaways
 *       L3: Crisp rounded pill labels (max 2-3 active), ship silhouettes, pulse rings
 *       L4: Dark translucent frosted HUD panels (#11161F @ 82%) & tilted red ink stamps
 *       L5: Subtle top-left watermark, massive gold/amber stat popups, bottom-edge safe subtitles
 */
window.DME = (function () {
  "use strict";

  const STAGE_W = 1080;
  const STAGE_H = 608;
  // Inner 85% safe zone inside 16:9 (leaves right 160px clear of Douyin interaction column & bottom 72px clear for subtitles)
  const SAFE = { x0: 44, x1: 912, y0: 46, y1: 522 };

  const COLORS = {
    bg: "#05070B",
    gold: "#F5C542",
    amber: "#FFB800",
    amberHi: "#FFE082",
    red: "#D93829",
    redHi: "#FF4D42",
    green: "#45C466",
    cyan: "#00E5A8",
    white: "#FFFFFF",
    muted: "rgba(226, 232, 240, 0.72)",
    panelBg: "rgba(17, 22, 31, 0.84)",
    panelBorder: "rgba(245, 197, 66, 0.42)",
  };

  const SANS = "'Microsoft YaHei', 'PingFang SC', sans-serif";
  const MONO = "'Consolas', 'JetBrains Mono', monospace";
  const CHAPTERS = ["引言", "七港拒入", "海地卸灰", "公海归零", "公约闭环"];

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
      /* Top Black Zone: Subtle archive eyebrow + Horizontal Chapter Progress Bar directly above 16:9 */
      #ep-eyebrow {
        position: absolute; top: 562px; left: 44px; right: 44px; height: 26px;
        display: flex; align-items: center; justify-content: space-between;
        font: 600 16px/1 ${MONO}; letter-spacing: 2.2px;
        color: rgba(245, 197, 66, 0.56);
      }
      #chapter-bar {
        position: absolute; top: 600px; left: 36px; right: 36px; height: 46px;
        display: flex; align-items: center; justify-content: space-between;
        padding: 0 10px;
        border-top: 1px solid rgba(255, 255, 255, 0.08);
      }
      .ch-item {
        position: relative; flex: 1; text-align: center;
        font: 700 22px/44px ${SANS}; letter-spacing: 2px;
        color: rgba(255, 255, 255, 0.34);
      }
      .ch-item.past { color: rgba(255, 255, 255, 0.56); }
      .ch-item.active {
        color: #FFFFFF;
        text-shadow: 0 0 14px rgba(245, 197, 66, 0.45);
      }
      .ch-item.active::after {
        content: ""; position: absolute; left: 18%; right: 18%; bottom: 2px; height: 2.5px;
        background: linear-gradient(90deg, rgba(245,197,66,0.1), #F5C542, rgba(245,197,66,0.1));
        border-radius: 2px;
      }
      .ch-sep {
        width: 1px; height: 16px; background: rgba(255, 255, 255, 0.16); flex: 0 0 1px;
      }
      /* Centered 16:9 Cinema Stage */
      #stage-16x9 {
        position: absolute; left: 0; top: 656px; width: 1080px; height: 608px;
        overflow: hidden; background: #0C121B;
        border-top: 1px solid rgba(245, 197, 66, 0.28);
        border-bottom: 1px solid rgba(245, 197, 66, 0.28);
      }
      #scene-layer {
        position: absolute; inset: 0; width: 1080px; height: 608px;
        will-change: filter;
      }
      #map { position: absolute; inset: 0; width: 1080px; height: 608px; z-index: 1; }
      .maplibregl-ctrl-attrib, .maplibregl-ctrl-logo { display: none !important; }
      #vignette {
        position: absolute; inset: 0; z-index: 5; pointer-events: none;
        background:
          radial-gradient(98% 92% at 48% 50%, rgba(10,16,26,0.0) 48%, rgba(4,7,12,0.56) 100%),
          linear-gradient(180deg, rgba(5,8,14,0.44) 0%, rgba(5,8,14,0.0) 16%, rgba(5,8,14,0.0) 78%, rgba(5,8,14,0.68) 100%);
      }
      #hud { position: absolute; inset: 0; z-index: 12; pointer-events: none; }
      #watermark {
        position: absolute; top: 14px; left: 24px; z-index: 18; pointer-events: none;
        font: 700 15px/1 ${SANS}; letter-spacing: 2px;
        color: rgba(255, 255, 255, 0.48);
        text-shadow: 0 1px 6px rgba(0, 0, 0, 0.92);
      }
      #brand-layer {
        position: absolute; inset: 0; z-index: 30; pointer-events: none;
        display: flex; flex-direction: column; align-items: center; justify-content: center;
        opacity: 0;
      }
      .brand-line {
        width: 360px; height: 1.5px;
        background: linear-gradient(90deg, rgba(245,197,66,0), rgba(245,197,66,0.82), rgba(245,197,66,0));
      }
      .brand-title {
        margin: 18px 0 10px;
        font: 900 58px/1.1 ${SANS}; letter-spacing: 12px; padding-left: 12px;
        color: #F5C542;
        text-shadow: 0 4px 24px rgba(0,0,0,0.95), 0 0 22px rgba(245,197,66,0.34);
      }
      .brand-sub {
        margin-bottom: 18px;
        font: 600 16px/1 ${MONO}; letter-spacing: 5px; padding-left: 5px;
        color: rgba(255, 255, 255, 0.62);
      }
      /* Bottom Black Zone stays cleanly empty for Douyin handle/caption/music bar */
    `;
    document.head.appendChild(style);

    const barHtml = CHAPTERS.map((label, idx) => {
      const cls = idx === chapterIdx ? "ch-item active" : idx < chapterIdx ? "ch-item past" : "ch-item";
      return `<div class="${cls}">${label}</div>`;
    }).join('<div class="ch-sep"></div>');

    document.body.innerHTML = `
      <div id="frame-9x16">
        <div id="ep-eyebrow">
          <span>SPACETIME DOMINO // EP.09</span>
          <span>${epSub || "KHIAN SEA · 1986—2002"}</span>
        </div>
        <div id="chapter-bar">${barHtml}</div>
        <div id="stage-16x9">
          <div id="scene-layer">
            <div id="map"></div>
            <div id="vignette"></div>
            <canvas id="hud" width="${STAGE_W}" height="${STAGE_H}"></canvas>
            <div id="watermark">经纬卷宗 · 时空多米诺</div>
          </div>
          <div id="brand-layer">
            <div class="brand-line"></div>
            <div class="brand-title">时空多米诺</div>
            <div class="brand-sub">SPACETIME DOMINO // ARCHIVE 09</div>
            <div class="brand-line"></div>
          </div>
        </div>
      </div>
    `;
  }

  /* ---- Reusable L1..L5 Drawing Primitives on 1080x608 Canvas ---- */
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

    // L1: Project a real lon/lat polygon onto the tilted satellite map with translucent warm fill & glowing gold border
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

    // L1/L2: Striped red hazard corridor projected onto map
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
      ctx.strokeStyle = "rgba(255, 77, 66, 0.28)";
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
      ctx.strokeStyle = opts.stroke || "rgba(255, 77, 66, 0.85)";
      ctx.lineWidth = 2;
      ctx.setLineDash([7, 6]);
      ctx.stroke();
      ctx.setLineDash([]);
      ctx.restore();
    }

    // L2: Curved geodesic arc between two [lon, lat] points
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
        const ll = slerpGeo(llA, llB, u);
        const p = map.project(ll);
        pts.push([p.x, p.y - Math.sin(Math.PI * u) * lift]);
      }
      if (prog < 1) {
        const ll = slerpGeo(llA, llB, prog);
        const p = map.project(ll);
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
      // Outer bloom
      ctx.strokeStyle = color;
      ctx.lineWidth = (opts.width || 3.4) * 2.4;
      ctx.globalAlpha *= 0.22;
      ctx.beginPath();
      pts.forEach((pt, i) => (i === 0 ? ctx.moveTo(pt[0], pt[1]) : ctx.lineTo(pt[0], pt[1])));
      ctx.stroke();

      // Core stroke
      ctx.globalAlpha = opts.alpha == null ? 1 : opts.alpha;
      ctx.strokeStyle = color;
      ctx.lineWidth = opts.width || 3.4;
      if (opts.dashed) {
        ctx.setLineDash(opts.dashed);
        if (opts.t) ctx.lineDashOffset = -opts.t * 34;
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

      if (opts.arrow && prog > 0.15) {
        const hl = opts.arrowSize || 11;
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

    // L3: Minimal cargo ship vector icon
    function drawShipIcon(x, y, ang, opts) {
      opts = opts || {};
      const sc = opts.scale || 1;
      const col = opts.color || COLORS.gold;
      ctx.save();
      ctx.translate(x, y);
      ctx.rotate(ang);
      ctx.scale(sc, sc);
      ctx.fillStyle = "#111827";
      ctx.strokeStyle = col;
      ctx.lineWidth = 2;
      ctx.shadowColor = col;
      ctx.shadowBlur = 10;
      ctx.beginPath();
      ctx.moveTo(-16, -6);
      ctx.lineTo(8, -6);
      ctx.lineTo(18, 0);
      ctx.lineTo(8, 6);
      ctx.lineTo(-16, 6);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.fillStyle = "#E2E8F0";
      ctx.fillRect(-12, -3.5, 5, 7);
      ctx.restore();
    }

    // L3: Concentric pulsing radar / conflict ring
    function drawPulse(x, y, color, t, opts) {
      opts = opts || {};
      const maxR = opts.maxR || 46;
      const count = opts.count || 3;
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      ctx.save();
      for (let k = 0; k < count; k++) {
        const ph = (t * (opts.speed || 0.9) + k / count) % 1;
        ctx.globalAlpha = (1 - ph) * 0.82 * alpha;
        ctx.strokeStyle = color;
        ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.arc(x, y, 6 + easeOut(ph) * maxR, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.globalAlpha = alpha;
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.arc(x, y, 5.2, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = "#FFFFFF";
      ctx.beginPath();
      ctx.arc(x, y, 2.2, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    // L3: Crisp rounded pill label (Douyin Map Explainer signature) — auto-clamped inside safe zone!
    function drawPill(ax, ay, text, opts) {
      opts = opts || {};
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      if (alpha <= 0.02) return;
      const bg = opts.bg || COLORS.red;
      const fg = opts.color || "#FFFFFF";
      const size = opts.size || 18;
      const sub = opts.sub || "";
      const dx = opts.dx == null ? 18 : opts.dx;
      const dy = opts.dy == null ? -26 : opts.dy;

      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.font = `800 ${size}px ${SANS}`;
      const tw = ctx.measureText(text).width;
      let sw = 0;
      if (sub) {
        ctx.font = `600 13px ${MONO}`;
        sw = ctx.measureText(sub).width;
      }
      const pw = Math.max(tw, sw) + 22;
      const ph = sub ? size + 24 : size + 12;

      let px = ax + dx - (dx < 0 ? pw : 0);
      let py = ay + dy - ph / 2;
      px = clamp(px, SAFE.x0, SAFE.x1 - pw);
      py = clamp(py, SAFE.y0, SAFE.y1 - ph);

      // Leader hairline to map anchor
      const cx = clamp(ax, px + 8, px + pw - 8);
      const cy = py + (ay > py + ph / 2 ? ph : 0);
      ctx.strokeStyle = bg;
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.moveTo(ax, ay);
      ctx.lineTo(cx, cy);
      ctx.stroke();

      // Pill body
      ctx.shadowColor = "rgba(0,0,0,0.72)";
      ctx.shadowBlur = 12;
      ctx.fillStyle = bg;
      rr(px, py, pw, ph, 6);
      ctx.fill();
      ctx.shadowBlur = 0;
      ctx.strokeStyle = "rgba(255,255,255,0.28)";
      ctx.lineWidth = 1;
      ctx.stroke();

      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillStyle = fg;
      ctx.font = `800 ${size}px ${SANS}`;
      ctx.fillText(text, px + 11, sub ? py + 15 : py + ph / 2 + 0.5);
      if (sub) {
        ctx.fillStyle = "rgba(255,255,255,0.86)";
        ctx.font = `600 12px ${MONO}`;
        ctx.fillText(sub, px + 11, py + ph - 10);
      }
      ctx.restore();
    }

    // L3: Compact muted X pin for past refused ports (prevents visual clutter!)
    function drawRefusedPin(x, y, label, opts) {
      opts = opts || {};
      const alpha = opts.alpha == null ? 0.85 : opts.alpha;
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.fillStyle = "rgba(17, 22, 31, 0.88)";
      ctx.strokeStyle = COLORS.redHi;
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(x, y, 8.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.strokeStyle = "#FFFFFF";
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.moveTo(x - 3.6, y - 3.6);
      ctx.lineTo(x + 3.6, y + 3.6);
      ctx.moveTo(x + 3.6, y - 3.6);
      ctx.lineTo(x - 3.6, y + 3.6);
      ctx.stroke();
      if (label) {
        ctx.font = `700 13px ${SANS}`;
        ctx.fillStyle = "rgba(255, 210, 204, 0.88)";
        ctx.shadowColor = "rgba(0,0,0,0.95)";
        ctx.shadowBlur = 8;
        ctx.textAlign = opts.align || "left";
        ctx.fillText(label, x + (opts.dx == null ? 12 : opts.dx), y + (opts.dy == null ? 4 : opts.dy));
      }
      ctx.restore();
    }

    // L4: Compact dark translucent frosted HUD panel (#11161F @ 82%)
    function drawFrostedCard(x, y, w, h, opts) {
      opts = opts || {};
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      if (alpha <= 0.02) return;
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.shadowColor = "rgba(0, 0, 0, 0.65)";
      ctx.shadowBlur = 22;
      ctx.fillStyle = opts.bg || COLORS.panelBg;
      rr(x, y, w, h, opts.r == null ? 10 : opts.r);
      ctx.fill();
      ctx.shadowBlur = 0;
      ctx.strokeStyle = opts.border || COLORS.panelBorder;
      ctx.lineWidth = opts.lw || 1.5;
      ctx.stroke();
      // Top accent bar
      if (opts.accent) {
        ctx.fillStyle = opts.accent;
        rr(x, y, w, 3.5, 2);
        ctx.fill();
      }
      ctx.restore();
    }

    // L4: Tilted grunge ink stamp seal (e.g. REFUSED × 7 / 虚假申报 / 10,000 t 消失)
    function drawStamp(text, cx, cy, opts) {
      opts = opts || {};
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      if (alpha <= 0.02) return;
      const col = opts.color || COLORS.redHi;
      const size = opts.size || 28;
      const rot = opts.rot == null ? -0.11 : opts.rot;
      const sc = opts.scale == null ? 1 : opts.scale;
      const lines = String(text).split("\n");

      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.translate(cx, cy);
      ctx.rotate(rot);
      ctx.scale(sc, sc);
      ctx.font = `900 ${size}px ${SANS}`;
      const maxW = Math.max(...lines.map((l) => ctx.measureText(l).width));
      const padX = 18;
      const padY = 10;
      const lh = size * 1.2;
      const bw = maxW + padX * 2;
      const bh = lines.length * lh + padY * 2 - size * 0.18;

      ctx.fillStyle = "rgba(18, 6, 8, 0.72)";
      rr(-bw / 2, -bh / 2, bw, bh, 5);
      ctx.fill();
      ctx.strokeStyle = col;
      ctx.lineWidth = 3.5;
      ctx.shadowColor = col;
      ctx.shadowBlur = 14;
      ctx.stroke();
      ctx.shadowBlur = 0;
      ctx.strokeStyle = "rgba(255,255,255,0.22)";
      ctx.lineWidth = 1;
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

    // L5: Massive gold/amber stat popup (borderless high-contrast typography)
    function drawStatPopup(val, sub, x, y, opts) {
      opts = opts || {};
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      if (alpha <= 0.02) return;
      const align = opts.align || "left";
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.textAlign = align;
      ctx.textBaseline = "alphabetic";
      ctx.shadowColor = "rgba(0, 0, 0, 0.96)";
      ctx.shadowBlur = 18;
      ctx.font = `900 ${opts.size || 52}px ${MONO}`;
      ctx.fillStyle = opts.color || COLORS.gold;
      ctx.fillText(val, x, y);
      if (sub) {
        ctx.font = `700 ${opts.subSize || 17}px ${SANS}`;
        ctx.fillStyle = "#FFFFFF";
        ctx.fillText(sub, x, y + 24);
      }
      ctx.restore();
    }

    // L2: Semi-transparent ship hull & ash hold cutaway with white dimension arrows
    function drawShipCutaway(x, y, w, h, fillRatio, opts) {
      opts = opts || {};
      const alpha = opts.alpha == null ? 1 : opts.alpha;
      if (alpha <= 0.02) return;
      ctx.save();
      ctx.globalAlpha = alpha;
      drawFrostedCard(x, y, w, h, { border: "rgba(245,197,66,0.45)", accent: opts.accent || COLORS.gold });

      // Header
      ctx.font = `700 13px ${MONO}`;
      ctx.fillStyle = COLORS.gold;
      ctx.textAlign = "left";
      ctx.fillText(opts.title || "CARGO HOLD CUTAWAY // 货舱剖面", x + 14, y + 22);

      // Waterline
      const waterY = y + h * 0.62;
      ctx.strokeStyle = "rgba(56, 189, 248, 0.52)";
      ctx.lineWidth = 1.6;
      ctx.setLineDash([6, 4]);
      ctx.beginPath();
      ctx.moveTo(x + 14, waterY);
      ctx.lineTo(x + w - 14, waterY);
      ctx.stroke();
      ctx.setLineDash([]);

      // Hull profile
      const hx0 = x + 24;
      const hx1 = x + w - 24;
      const hw = hx1 - hx0;
      const deckY = y + h * 0.42;
      const keelY = y + h * 0.80;

      ctx.fillStyle = "rgba(14, 22, 34, 0.94)";
      ctx.strokeStyle = COLORS.gold;
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.moveTo(hx0, deckY);
      ctx.lineTo(hx1, deckY);
      ctx.lineTo(hx1 - 24, keelY);
      ctx.lineTo(hx0 + 16, keelY);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();

      // Bridge superstructure at stern (left)
      ctx.fillStyle = "#1E293B";
      ctx.fillRect(hx0 + 14, deckY - 26, 44, 26);
      ctx.strokeStyle = "rgba(245,197,66,0.75)";
      ctx.lineWidth = 1.5;
      ctx.strokeRect(hx0 + 14, deckY - 26, 44, 26);

      // Cargo hold bay interior
      const cx0 = hx0 + 68;
      const cw = hw - 102;
      const cy0 = deckY + 6;
      const ch = keelY - deckY - 12;
      ctx.strokeStyle = "rgba(255, 77, 66, 0.72)";
      ctx.lineWidth = 1.4;
      ctx.setLineDash([5, 4]);
      ctx.strokeRect(cx0, cy0, cw, ch);
      ctx.setLineDash([]);

      if (fillRatio > 0.01) {
        const fh = ch * clamp(fillRatio, 0, 1);
        const topY = cy0 + ch - fh;
        const ashGrad = ctx.createLinearGradient(0, topY, 0, cy0 + ch);
        ashGrad.addColorStop(0, "rgba(180, 184, 190, 0.92)");
        ashGrad.addColorStop(1, "rgba(86, 90, 98, 0.96)");
        ctx.fillStyle = ashGrad;
        ctx.beginPath();
        ctx.moveTo(cx0 + 2, cy0 + ch - 1);
        ctx.lineTo(cx0 + 2, topY + 6);
        ctx.quadraticCurveTo(cx0 + cw * 0.35, topY - 7, cx0 + cw * 0.55, topY + 3);
        ctx.quadraticCurveTo(cx0 + cw * 0.78, topY + 10, cx0 + cw - 2, topY + 1);
        ctx.lineTo(cx0 + cw - 2, cy0 + ch - 1);
        ctx.closePath();
        ctx.fill();
      }

      // White dimension callout line
      const dimY = keelY + 14;
      ctx.strokeStyle = "rgba(255,255,255,0.78)";
      ctx.lineWidth = 1.3;
      ctx.beginPath();
      ctx.moveTo(cx0, dimY);
      ctx.lineTo(cx0 + cw, dimY);
      ctx.moveTo(cx0, dimY - 4);
      ctx.lineTo(cx0, dimY + 4);
      ctx.moveTo(cx0 + cw, dimY - 4);
      ctx.lineTo(cx0 + cw, dimY + 4);
      ctx.stroke();

      ctx.font = `700 13px ${MONO}`;
      ctx.fillStyle = "#FFFFFF";
      ctx.textAlign = "center";
      ctx.fillText(opts.caption || "14,000 t INCINERATOR ASH", cx0 + cw / 2, dimY + 15);
      ctx.restore();
    }

    return {
      rr,
      drawRegionGlow,
      drawHazardZone,
      drawArc,
      drawShipIcon,
      drawPulse,
      drawPill,
      drawRefusedPin,
      drawFrostedCard,
      drawStamp,
      drawStatPopup,
      drawShipCutaway,
    };
  }

  function initScene(cfg) {
    const qs = new URLSearchParams(location.search);
    const PAGE_LEN = Number(qs.get("len")) || cfg.defaultLen || 10.0;
    injectChromeDOM(cfg.chapterIdx || 0, cfg.epSub);

    const cv = document.getElementById("hud");
    const ctx = cv.getContext("2d");
    const sceneLayer = document.getElementById("scene-layer");
    const brandLayer = document.getElementById("brand-layer");

    const map = new maplibregl.Map({
      container: "map",
      interactive: false,
      attributionControl: false,
      fadeDuration: 0,
      style: {
        version: 8,
        sources: {
          sat: {
            type: "raster",
            tiles: [
              "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
            ],
            tileSize: 256,
            maxzoom: cfg.maxzoom || 11,
          },
        },
        layers: [
          {
            id: "sat",
            type: "raster",
            source: "sat",
            paint: {
              "raster-brightness-min": 0.04,
              "raster-brightness-max": cfg.brightMax == null ? 0.72 : cfg.brightMax,
              // Desaturated base map per douyin-map-explainer L0 spec
              "raster-saturation": cfg.saturation == null ? -0.46 : cfg.saturation,
              "raster-contrast": cfg.contrast == null ? 0.24 : cfg.contrast,
            },
          },
        ],
      },
      center: cfg.initCam.center,
      zoom: cfg.initCam.zoom,
      pitch: cfg.initCam.pitch || 24,
      bearing: cfg.initCam.bearing || 0,
    });

    const kit = makeKit(ctx, map);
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
        }
        ctx.setTransform(1, 0, 0, 1, 0, 0);
        ctx.globalAlpha = 1;
        ctx.clearRect(0, 0, STAGE_W, STAGE_H);
        cfg.draw(t, {
          ctx,
          map,
          kit,
          qs,
          PAGE_LEN,
          sceneLayer,
          brandLayer,
        });
      } catch (e) {
        window.__ERR__ = String(e && e.stack ? e.stack : e);
      }
    }

    map.on("load", () => {
      ready = true;
      window.__READY__ = true;
      seek(0);
    });

    window.seekTo = seek;
    window.__SEEK__ = seek;
    window.__WAIT_TILES__ = (ms = 8000) =>
      new Promise((res) => {
        if (map.areTilesLoaded && map.areTilesLoaded()) return res(true);
        const t0 = performance.now();
        const iv = setInterval(() => {
          if ((map.areTilesLoaded && map.areTilesLoaded()) || performance.now() - t0 > ms) {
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
