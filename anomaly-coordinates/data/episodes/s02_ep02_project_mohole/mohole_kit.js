/* S02 EP.02 Project Mohole — V13 Tactical Map & Magazine Infographic Kit (16:9 inside 9:16)
 *
 * Self-contained episode kit (ZERO edits to global shared files).
 * Strictly enforces:
 *   - All Chinese text locked to 'Microsoft YaHei' (NEVER Consolas for Chinese!)
 *   - Consoles/Mono ONLY for pure ASCII numbers/years/coordinates
 *   - V13 Graphite Dark tokens, borderless callouts (3px semantic bar, ZERO box-shadow)
 *   - GSAP-equivalent physics easing (power3Out, power2In, power2InOut, backOut(1.4))
 *   - Super-sampled 1920x1080 IEEE-754 float affine transform (ZERO 1px jitter)
 *   - Douyin 9:16 safe zone (stage 1080x608 at top:656px, safe x:[36,924], y:[36,520])
 */
window.MOHOLE = (function () {
  "use strict";

  const STAGE_W = 1080;
  const STAGE_H = 608;
  const SAFE = { x0: 36, x1: 924, y0: 36, y1: 520 };

  const COLORS = {
    bg: "#05070B",
    surfaceDeep: "#0B1220",
    surfaceGlass: "rgba(11, 18, 32, 0.76)",
    ink: "#F8FAFC",
    muted: "#CBD5E1",
    soft: "#94A3B8",
    rule: "rgba(248, 250, 252, 0.14)",
    gold: "#FFB800",
    goldDim: "rgba(255, 184, 0, 0.22)",
    red: "#FF3B30",
    redDim: "rgba(255, 59, 48, 0.20)",
    cyan: "#00E5A8",
    cyanDim: "rgba(0, 229, 168, 0.18)",
    oceanBlue: "#38BDF8",
  };

  // STRICT FONT LOCK: Chinese MUST use Microsoft YaHei; MONO ONLY for pure ASCII numbers/codes
  const SANS = "'Microsoft YaHei', sans-serif";
  const MONO = "'Consolas', 'Courier New', monospace";

  const CHAPTERS = [
    "01 地幔赌局",
    "02 悬空下钻",
    "03 深海取芯",
    "04 预算崩盘",
    "05 遗产坐标",
  ];

  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;

  // V13 GSAP-equivalent physics easing (ZERO linear)
  const EASE = {
    power2Out: (t) => {
      t = clamp(t, 0, 1);
      return 1 - (1 - t) * (1 - t);
    },
    power2In: (t) => {
      t = clamp(t, 0, 1);
      return t * t;
    },
    power2InOut: (t) => {
      t = clamp(t, 0, 1);
      return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
    },
    power3Out: (t) => {
      t = clamp(t, 0, 1);
      return 1 - Math.pow(1 - t, 3);
    },
    power3InOut: (t) => {
      t = clamp(t, 0, 1);
      return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
    },
    backOut: (t, s = 1.4) => {
      t = clamp(t, 0, 1);
      const c3 = s + 1;
      return 1 + c3 * Math.pow(t - 1, 3) + s * Math.pow(t - 1, 2);
    },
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
      #top-chrome {
        position: absolute; left: 0; top: 0; width: 1080px; height: 656px;
        z-index: 15; pointer-events: none;
      }
      #ep-eyebrow {
        position: absolute; top: 562px; left: 40px; right: 40px; height: 26px;
        display: flex; align-items: center; justify-content: space-between;
        font: 700 16px/1 ${SANS}; letter-spacing: 1.5px;
        color: rgba(255, 184, 0, 0.78);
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
      .ch-item.past { color: rgba(248, 250, 252, 0.56); }
      .ch-item.active {
        color: #F8FAFC;
      }
      .ch-item.active::after {
        content: ""; position: absolute; left: 10%; right: 10%; bottom: 2px; height: 3px;
        background: #FFB800;
      }
      .ch-sep {
        width: 1px; height: 16px; background: rgba(248, 250, 252, 0.14); flex: 0 0 1px;
      }
      #stage-16x9 {
        position: absolute; left: 0; top: 656px; width: 1080px; height: 608px;
        overflow: hidden; background: #05070B;
        border-top: 1px solid rgba(255, 184, 0, 0.28);
        border-bottom: 1px solid rgba(255, 184, 0, 0.28);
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
          radial-gradient(96% 90% at 48% 50%, rgba(11,18,32,0.0) 56%, rgba(5,7,11,0.44) 100%),
          linear-gradient(180deg, rgba(5,7,11,0.32) 0%, rgba(5,7,11,0.0) 16%, rgba(5,7,11,0.0) 80%, rgba(5,7,11,0.56) 100%);
      }
      #hud { position: absolute; inset: 0; z-index: 12; pointer-events: none; }
      #watermark {
        position: absolute; top: 12px; left: 22px; z-index: 18; pointer-events: none;
        font: 700 15px/1 ${SANS}; letter-spacing: 2px;
        color: rgba(248, 250, 252, 0.42);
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
              <span>经纬卷宗 · 第二季 第 02 期</span>
              <span id="ep-sub">${epSub || "莫霍计划 · 太平洋瓜达卢佩岛外海"}</span>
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
            "raster-brightness-min": 0.11,
            "raster-brightness-max": brightMax == null ? 0.86 : brightMax,
            "raster-saturation": saturation == null ? -0.24 : saturation,
            "raster-contrast": contrast == null ? 0.24 : contrast,
          },
        },
      ],
    };
  }

  function makeKit(ctx, map) {
    function drawGrid(t, alpha = 0.16) {
      ctx.save();
      ctx.strokeStyle = `rgba(148, 163, 184, ${alpha})`;
      ctx.lineWidth = 1;
      for (let x = 80; x < STAGE_W; x += 120) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, STAGE_H);
        ctx.stroke();
      }
      for (let y = 76; y < STAGE_H; y += 110) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(STAGE_W, y);
        ctx.stroke();
      }
      // Subtle animated bathymetric scanline
      const scanY = ((t * 42) % (STAGE_H + 80)) - 40;
      const g = ctx.createLinearGradient(0, scanY - 24, 0, scanY + 24);
      g.addColorStop(0, "rgba(0, 229, 168, 0)");
      g.addColorStop(0.5, "rgba(0, 229, 168, 0.08)");
      g.addColorStop(1, "rgba(0, 229, 168, 0)");
      ctx.fillStyle = g;
      ctx.fillRect(0, scanY - 24, STAGE_W, 48);
      ctx.restore();
    }

    // Tabular-nums fixed-slot ASCII number drawer (ZERO horizontal jitter)
    function drawTabularNumber(text, x, y, fontSize, color, align = "left", weight = 700) {
      ctx.save();
      ctx.font = `${weight} ${fontSize}px ${MONO}`;
      ctx.fillStyle = color;
      ctx.textBaseline = "top";
      ctx.textAlign = "left";
      const digitW = ctx.measureText("0").width;
      const items = [];
      let totalW = 0;
      for (const ch of String(text)) {
        const isD = /[0-9]/.test(ch);
        const w = isD ? digitW : ctx.measureText(ch).width;
        items.push({ ch, w, isD });
        totalW += w;
      }
      let cx = align === "right" ? x - totalW : align === "center" ? x - totalW * 0.5 : x;
      for (const it of items) {
        if (it.isD) {
          const rw = ctx.measureText(it.ch).width;
          ctx.fillText(it.ch, cx + (it.w - rw) * 0.5, y);
        } else {
          ctx.fillText(it.ch, cx, y);
        }
        cx += it.w;
      }
      ctx.restore();
      return totalW;
    }

    // V13 Borderless Magazine Callout: 3px semantic left bar + soft glass backing + 3-tier hierarchy
    // ZERO box-shadow, ZERO thick black border! Chinese text ALWAYS uses Microsoft YaHei!
    function drawCallout(opts) {
      const {
        x, y, w = 290, h = 116,
        eyebrow = "",
        hero = "",
        heroUnit = "",
        verdict = "",
        accent = COLORS.gold,
        heroColor = null,
        progress = 1,
        fadeOut = 0,
        align = "left",
      } = opts;
      const p = EASE.power3Out(clamp(progress, 0, 1));
      const fo = EASE.power2In(clamp(fadeOut, 0, 1));
      const alpha = p * (1 - fo);
      if (alpha <= 0.01) return;

      const dy = (1 - p) * 18 - fo * 10;
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.translate(x, y + dy);

      // Soft translucent graphite backdrop (NO box-shadow, NO heavy border)
      ctx.fillStyle = COLORS.surfaceGlass;
      ctx.fillRect(0, 0, w, h);

      // Hairline 1px semantic rule at bottom
      ctx.fillStyle = COLORS.rule;
      ctx.fillRect(0, h - 1, w, 1);

      // 3px left semantic accent bar
      ctx.fillStyle = accent;
      ctx.fillRect(0, 0, 3, h);

      const padX = 16;
      let curY = 12;

      // Tier 1: Eyebrow (pure ASCII -> MONO, or Chinese -> SANS)
      if (eyebrow) {
        const hasZh = /[\u4e00-\u9fff]/.test(eyebrow);
        ctx.font = hasZh ? `700 18px ${SANS}` : `700 17px ${MONO}`;
        ctx.fillStyle = COLORS.soft;
        ctx.textBaseline = "top";
        ctx.textAlign = "left";
        ctx.fillText(eyebrow, padX, curY);
        curY += 24;
      }

      // Tier 2: Hero Metric (tabular-nums)
      if (hero) {
        const hCol = heroColor || accent;
        const hasZh = /[\u4e00-\u9fff]/.test(hero);
        if (hasZh) {
          ctx.font = `700 40px ${SANS}`;
          ctx.fillStyle = hCol;
          ctx.textBaseline = "top";
          ctx.textAlign = "left";
          ctx.fillText(hero, padX, curY);
        } else {
          const nw = drawTabularNumber(hero, padX, curY, 44, hCol, "left", 700);
          if (heroUnit) {
            const uZh = /[\u4e00-\u9fff]/.test(heroUnit);
            ctx.font = uZh ? `700 22px ${SANS}` : `700 22px ${MONO}`;
            ctx.fillStyle = COLORS.muted;
            ctx.textBaseline = "top";
            ctx.fillText(heroUnit, padX + nw + 6, curY + 18);
          }
        }
        curY += 50;
      }

      // Tier 3: Single-line Chinese verdict (>= 22px Microsoft YaHei)
      if (verdict) {
        ctx.font = `700 22px ${SANS}`;
        ctx.fillStyle = COLORS.ink;
        ctx.textBaseline = "top";
        ctx.textAlign = "left";
        ctx.fillText(verdict, padX, curY);
      }
      ctx.restore();
    }

    // Orthogonal leader line (drawn BEFORE callout!)
    function drawLeader(ax, ay, attachX, attachY, prog, color = COLORS.gold) {
      const p = EASE.power2InOut(clamp(prog, 0, 1));
      if (p <= 0.01) return;
      const elbowX = ax;
      const elbowY = attachY;
      const d1 = Math.hypot(elbowX - ax, elbowY - ay);
      const d2 = Math.hypot(attachX - elbowX, attachY - elbowY);
      const tot = Math.max(1, d1 + d2);
      const cur = tot * p;

      ctx.save();
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(ax, ay);
      if (cur <= d1) {
        const u = cur / Math.max(1, d1);
        ctx.lineTo(lerp(ax, elbowX, u), lerp(ay, elbowY, u));
      } else {
        ctx.lineTo(elbowX, elbowY);
        const u = (cur - d1) / Math.max(1, d2);
        ctx.lineTo(lerp(elbowX, attachX, u), lerp(elbowY, attachY, u));
      }
      ctx.stroke();

      // Anchor dot
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.arc(ax, ay, 4.5, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();
    }

    // Radar lock 3-ring pulse
    function drawPulse(x, y, t, color = COLORS.cyan, alpha = 1, maxR = 46) {
      if (alpha <= 0.01) return;
      ctx.save();
      for (let i = 0; i < 3; i++) {
        const ph = (t * 0.65 + i / 3) % 1;
        const r = lerp(6, maxR, EASE.power2Out(ph));
        ctx.globalAlpha = alpha * (1 - ph) * 0.85;
        ctx.strokeStyle = color;
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(x, y, r, 0, Math.PI * 2);
        ctx.stroke();
      }
      ctx.globalAlpha = alpha;
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.arc(x, y, 5, 0, Math.PI * 2);
      ctx.fill();
      ctx.strokeStyle = "#F8FAFC";
      ctx.lineWidth = 1.5;
      ctx.stroke();
      ctx.restore();
    }

    // Minimalist geo pill tag (Microsoft YaHei, zero box-shadow)
    function drawPill(x, y, text, color = COLORS.ink, accent = COLORS.gold, alpha = 1) {
      if (alpha <= 0.01) return;
      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.font = `700 21px ${SANS}`;
      const tw = ctx.measureText(text).width;
      const pw = tw + 28;
      const ph = 36;
      const px = clamp(x - pw * 0.5, SAFE.x0, SAFE.x1 - pw);
      const py = clamp(y - ph * 0.5, SAFE.y0, SAFE.y1 - ph);
      ctx.fillStyle = "rgba(11, 18, 32, 0.82)";
      ctx.fillRect(px, py, pw, ph);
      ctx.fillStyle = accent;
      ctx.fillRect(px, py, 3, ph);
      ctx.fillStyle = color;
      ctx.textBaseline = "middle";
      ctx.textAlign = "left";
      ctx.fillText(text, px + 14, py + ph * 0.5 + 1);
      ctx.restore();
    }

    // Physics backOut(1.4) stamp (no fake seal, crisp tactical alert badge)
    function drawStamp(x, y, title, sub, prog, color = COLORS.red, alpha = 1) {
      if (prog <= 0.01 || alpha <= 0.01) return;
      const sc = lerp(1.38, 1.0, EASE.backOut(clamp(prog, 0, 1), 1.4));
      const a = alpha * clamp(prog * 2.5, 0, 1);
      ctx.save();
      ctx.globalAlpha = a;
      ctx.translate(x, y);
      ctx.scale(sc, sc);
      ctx.font = `900 32px ${SANS}`;
      const tw1 = ctx.measureText(title).width;
      ctx.font = `700 18px ${SANS}`;
      const tw2 = sub ? ctx.measureText(sub).width : 0;
      const bw = Math.max(tw1, tw2) + 44;
      const bh = sub ? 78 : 54;
      ctx.fillStyle = "rgba(11, 18, 32, 0.88)";
      ctx.fillRect(-bw * 0.5, -bh * 0.5, bw, bh);
      ctx.strokeStyle = color;
      ctx.lineWidth = 2.5;
      ctx.strokeRect(-bw * 0.5, -bh * 0.5, bw, bh);
      ctx.fillStyle = color;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.font = `900 32px ${SANS}`;
      ctx.fillText(title, 0, sub ? -12 : 1);
      if (sub) {
        ctx.font = `700 18px ${SANS}`;
        ctx.fillStyle = COLORS.ink;
        ctx.fillText(sub, 0, 20);
      }
      ctx.restore();
    }

    // Great-circle Domino Arc with comet head
    function drawArc(llA, llB, prog, opts = {}) {
      prog = clamp(prog, 0, 1);
      if (prog <= 0.005) return null;
      const steps = opts.steps || 56;
      const drawn = Math.max(1, Math.floor(steps * prog));
      const color = opts.color || COLORS.gold;
      const lift = opts.lift == null ? 68 : opts.lift;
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
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      // Soft wide glow stroke
      ctx.globalAlpha = (opts.alpha == null ? 1 : opts.alpha) * 0.25;
      ctx.strokeStyle = color;
      ctx.lineWidth = (opts.width || 4) * 2.6;
      ctx.beginPath();
      pts.forEach((pt, i) => (i === 0 ? ctx.moveTo(pt[0], pt[1]) : ctx.lineTo(pt[0], pt[1])));
      ctx.stroke();

      // Core arc stroke
      ctx.globalAlpha = opts.alpha == null ? 1 : opts.alpha;
      ctx.strokeStyle = color;
      ctx.lineWidth = opts.width || 4;
      ctx.beginPath();
      pts.forEach((pt, i) => (i === 0 ? ctx.moveTo(pt[0], pt[1]) : ctx.lineTo(pt[0], pt[1])));
      ctx.stroke();

      const head = pts[pts.length - 1];
      if (opts.comet && prog > 0.02 && prog < 0.995) {
        const g = ctx.createRadialGradient(head[0], head[1], 1, head[0], head[1], 18);
        g.addColorStop(0, "#FFFFFF");
        g.addColorStop(0.4, color);
        g.addColorStop(1, "rgba(0,0,0,0)");
        ctx.fillStyle = g;
        ctx.beginPath();
        ctx.arc(head[0], head[1], 18, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.restore();
      return { x: head[0], y: head[1] };
    }

    return {
      drawGrid,
      drawTabularNumber,
      drawCallout,
      drawLeader,
      drawPulse,
      drawPill,
      drawStamp,
      drawArc,
    };
  }

  function initAffineScene(cfg) {
    const qs = new URLSearchParams(location.search);
    const PAGE_LEN = Number(qs.get("len")) || cfg.defaultLen || 16.0;
    injectChromeDOM(cfg.chapterIdx || 0, cfg.epSub);

    const bgCv = document.getElementById("bg-canvas");
    const bgCtx = bgCv.getContext("2d");
    const cv = document.getElementById("hud");
    const ctx = cv.getContext("2d");
    const sceneLayer = document.getElementById("scene-layer");
    const brandLayer = document.getElementById("brand-layer");
    const topChrome = document.getElementById("top-chrome");
    const epSubEl = document.getElementById("ep-sub");
    const stageBin = document.getElementById("stage-bin");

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
        style: makeSatStyle(
          maxz,
          sd.brightMax == null ? cfg.brightMax : sd.brightMax,
          sd.saturation == null ? cfg.saturation : sd.saturation,
          sd.contrast == null ? cfg.contrast : sd.contrast
        ),
        center: sd.center,
        zoom: Math.min(maxz - 0.05, sd.zoom + ZOOM_COMP),
        pitch: sd.pitch == null ? 36 : sd.pitch,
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
          bgCtx.fillStyle = "#0B1220";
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
            topChrome,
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

  return {
    STAGE_W, STAGE_H, SAFE, COLORS, SANS, MONO, EASE,
    clamp, lerp, slerpGeo, initAffineScene,
  };
})();

