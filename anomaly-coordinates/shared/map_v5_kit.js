/* 《经纬卷宗 · 时空多米诺》V5 公共战术地图与立体剖面套件（shared/map_v5_kit.js）
 *
 * 硬编码架构约束（消灭 PPT 站桩感）：
 *  1. 强制持续相机缓动：每镜自动驱动超采样 1920x1080 浮点仿射相机（推进/拉远/平移）+ 实时雷达/等深线扫描，
 *     保证任意 3 秒内均有肉眼可见的连续空间运动；
 *  2. 强制 HUD 浮窗约束：单侧悬浮、最大宽度严格锁死 <= 画面宽度 35%（378px），
 *     严禁横排三列并排卡片或占满全屏的静态折线图页面；
 *  3. 强制中文字体锁定 Microsoft YaHei（严禁 Consolas 渲染中文）；
 *  4. 尾帧零黑屏裁切：配合 Phase A/B 严格锁定 total_sec = last_vo_end + 0.35s。
 */
window.MAP_V5 = (function () {
  "use strict";

  const STAGE_W = 1080;
  const STAGE_H = 608;
  const MAX_HUD_W = Math.floor(STAGE_W * 0.35); // 378px hard cap (<= 35% width)
  // Watermark box: x:[72..310], y:[12..30] -> y0=54 guarantees >=22px clearance below watermark!
  // Strict Douyin 9:16 safe zone: left x>=72px, ordinary top text x<=1008px, mid-lower HUD/labels x<=880px!
  // Bottom subtitle clearance: subtitles at y:[544..600] -> y1=520 (>=24px margin)!
  const WM_BOX = { x0: 66, y0: 8, x1: 316, y1: 50 };
  const SAFE = { x0: 72, x1: 880, y0: 54, y1: 520 };
  const _URL_QS = new URLSearchParams(window.location.search);
  const IS_LANDSCAPE_16X9 = _URL_QS.get("aspect") === "16x9";
  const TAIL_LOCK_SEC = 0.50;

  // 3 套官方视觉主题（通过 ?theme=navy|archival|editorial 切换，仅调整色板/滤镜，不新增瓦片源）
  const THEMES = {
    navy: {
      bg: "#05070B",
      surfaceDeep: "#0B1220",
      surfaceGlass: "rgba(11, 18, 32, 0.78)",
      ink: "#F8FAFC",
      muted: "#CBD5E1",
      soft: "#94A3B8",
      rule: "rgba(248, 250, 252, 0.16)",
      gold: "#FFB800",
      goldDim: "rgba(255, 184, 0, 0.22)",
      red: "#FF3B30",
      redDim: "rgba(255, 59, 48, 0.22)",
      cyan: "#00E5A8",
      cyanDim: "rgba(0, 229, 168, 0.20)",
      oceanBlue: "#38BDF8",
      canvasFilter: "none",
      watermarkColor: "rgba(248, 250, 252, 0.44)",
      eyebrowColor: "rgba(255, 184, 0, 0.86)",
      chapterBarBg: "rgba(5, 7, 11, 0.62)",
      chapterInactive: "rgba(248, 250, 252, 0.36)",
      chapterPast: "rgba(248, 250, 252, 0.58)",
      stageBorder: "rgba(255, 184, 0, 0.30)",
      vignetteBg:
        "radial-gradient(96% 90% at 48% 50%, rgba(11,18,32,0.0) 56%, rgba(5,7,11,0.44) 100%), " +
        "linear-gradient(180deg, rgba(5,7,11,0.30) 0%, rgba(5,7,11,0.0) 16%, rgba(5,7,11,0.0) 80%, rgba(5,7,11,0.54) 100%)",
    },
    archival: {
      bg: "#14100B",
      surfaceDeep: "#1E1810",
      surfaceGlass: "rgba(28, 22, 14, 0.84)",
      ink: "#F5ECD7",
      muted: "#D6C7A9",
      soft: "#A89878",
      rule: "rgba(245, 236, 215, 0.18)",
      gold: "#D49B38",
      goldDim: "rgba(212, 155, 56, 0.24)",
      red: "#C84B31",
      redDim: "rgba(200, 75, 49, 0.24)",
      cyan: "#5B9A8B",
      cyanDim: "rgba(91, 154, 139, 0.22)",
      oceanBlue: "#6E98A8",
      canvasFilter: "sepia(0.42) contrast(1.06) brightness(0.92)",
      watermarkColor: "rgba(245, 236, 215, 0.46)",
      eyebrowColor: "rgba(212, 155, 56, 0.90)",
      chapterBarBg: "rgba(20, 16, 11, 0.72)",
      chapterInactive: "rgba(245, 236, 215, 0.38)",
      chapterPast: "rgba(245, 236, 215, 0.62)",
      stageBorder: "rgba(212, 155, 56, 0.34)",
      vignetteBg:
        "radial-gradient(96% 90% at 48% 50%, rgba(30,24,16,0.0) 54%, rgba(20,16,11,0.48) 100%), " +
        "linear-gradient(180deg, rgba(20,16,11,0.34) 0%, rgba(20,16,11,0.0) 16%, rgba(20,16,11,0.0) 80%, rgba(20,16,11,0.56) 100%)",
    },
    editorial: {
      bg: "#F4F6F9",
      surfaceDeep: "#FFFFFF",
      surfaceGlass: "rgba(255, 255, 255, 0.88)",
      ink: "#0F172A",
      muted: "#334155",
      soft: "#64748B",
      rule: "rgba(15, 23, 42, 0.14)",
      gold: "#B45309",
      goldDim: "rgba(180, 83, 9, 0.16)",
      red: "#DC2626",
      redDim: "rgba(220, 38, 38, 0.16)",
      cyan: "#0F766E",
      cyanDim: "rgba(15, 118, 110, 0.16)",
      oceanBlue: "#0284C7",
      canvasFilter: "grayscale(0.26) brightness(1.16) contrast(0.95)",
      watermarkColor: "rgba(15, 23, 42, 0.45)",
      eyebrowColor: "rgba(180, 83, 9, 0.92)",
      chapterBarBg: "rgba(255, 255, 255, 0.84)",
      chapterInactive: "rgba(15, 23, 42, 0.40)",
      chapterPast: "rgba(15, 23, 42, 0.64)",
      stageBorder: "rgba(15, 23, 42, 0.18)",
      vignetteBg:
        "radial-gradient(96% 90% at 48% 50%, rgba(244,246,249,0.0) 64%, rgba(15,23,42,0.12) 100%), " +
        "linear-gradient(180deg, rgba(244,246,249,0.28) 0%, rgba(244,246,249,0.0) 14%, rgba(244,246,249,0.0) 84%, rgba(244,246,249,0.34) 100%)",
    },
  };
  const _RAW_THEME = (_URL_QS.get("theme") || "navy").toLowerCase();
  const THEME_NAME = Object.prototype.hasOwnProperty.call(THEMES, _RAW_THEME) ? _RAW_THEME : "navy";
  const ACTIVE_THEME = THEMES[THEME_NAME];

  const COLORS = {
    bg: ACTIVE_THEME.bg,
    surfaceDeep: ACTIVE_THEME.surfaceDeep,
    surfaceGlass: ACTIVE_THEME.surfaceGlass,
    ink: ACTIVE_THEME.ink,
    muted: ACTIVE_THEME.muted,
    soft: ACTIVE_THEME.soft,
    rule: ACTIVE_THEME.rule,
    gold: ACTIVE_THEME.gold,
    goldDim: ACTIVE_THEME.goldDim,
    red: ACTIVE_THEME.red,
    redDim: ACTIVE_THEME.redDim,
    cyan: ACTIVE_THEME.cyan,
    cyanDim: ACTIVE_THEME.cyanDim,
    oceanBlue: ACTIVE_THEME.oceanBlue,
  };

  // STRICT CHINESE FONT LOCK
  const SANS = "'Microsoft YaHei', sans-serif";
  const MONO = "'Consolas', 'Courier New', monospace";

  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;

  const EASE = {
    power2Out: (t) => { t = clamp(t, 0, 1); return 1 - (1 - t) * (1 - t); },
    power2In: (t) => { t = clamp(t, 0, 1); return t * t; },
    power2InOut: (t) => { t = clamp(t, 0, 1); return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; },
    power3Out: (t) => { t = clamp(t, 0, 1); return 1 - Math.pow(1 - t, 3); },
    power3InOut: (t) => { t = clamp(t, 0, 1); return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2; },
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

  function injectChromeDOM(cfg) {
    const chapters = cfg.chapters || ["01 开篇", "02 定位", "03 取芯", "04 停摆", "05 遗产"];
    const chapterIdx = clamp(cfg.chapterIdx || 0, 0, chapters.length - 1);
    const epTag = cfg.epTag || "经纬卷宗 · 第二季 第 02 期";
    const epSub = cfg.epSub || "莫霍计划 · 28.88°N 118.28°W";

    const style = document.createElement("style");
    style.textContent = `
      * { box-sizing: border-box; margin: 0; padding: 0; }
      html, body {
        width: ${IS_LANDSCAPE_16X9 ? "1920px" : "1080px"};
        height: ${IS_LANDSCAPE_16X9 ? "1080px" : "1920px"};
        overflow: hidden;
        background: ${ACTIVE_THEME.bg}; font-family: ${SANS};
      }
      #frame-9x16 {
        position: relative;
        width: ${IS_LANDSCAPE_16X9 ? "1920px" : "1080px"};
        height: ${IS_LANDSCAPE_16X9 ? "1080px" : "1920px"};
        overflow: hidden;
        background: ${ACTIVE_THEME.bg};
      }
      #stage-bin {
        position: absolute; left: 0; top: 0; width: 1920px; height: 1080px;
        z-index: 0; pointer-events: none; overflow: hidden;
      }
      #chrome-cover {
        position: absolute; inset: 0; z-index: 2; background: ${ACTIVE_THEME.bg};
      }
      #ep-eyebrow {
        position: absolute;
        top: ${IS_LANDSCAPE_16X9 ? "14px" : "562px"};
        left: 72px; right: 72px; height: 26px;
        z-index: 20;
        display: flex; align-items: center; justify-content: space-between;
        font: 700 16px/1 ${SANS}; letter-spacing: 1.5px;
        color: ${ACTIVE_THEME.eyebrowColor};
      }
      #chapter-bar {
        position: absolute;
        top: ${IS_LANDSCAPE_16X9 ? "44px" : "598px"};
        left: 72px; right: 72px; height: 48px;
        z-index: 20;
        display: flex; align-items: center; justify-content: space-between;
        padding: 0 4px;
        border-top: 1px solid ${ACTIVE_THEME.rule};
        ${IS_LANDSCAPE_16X9 ? `background: ${ACTIVE_THEME.chapterBarBg}; border-radius: 6px;` : ""}
      }
      .ch-item {
        position: relative; flex: 1; text-align: center;
        font: 700 19px/46px ${SANS}; letter-spacing: 0.4px;
        color: ${ACTIVE_THEME.chapterInactive};
      }
      .ch-item.past { color: ${ACTIVE_THEME.chapterPast}; }
      .ch-item.active { color: ${ACTIVE_THEME.ink}; }
      .ch-item.active::after {
        content: ""; position: absolute; left: 10%; right: 10%; bottom: 2px; height: 3px;
        background: ${ACTIVE_THEME.gold};
      }
      .ch-sep {
        width: 1px; height: 16px; background: ${ACTIVE_THEME.rule}; flex: 0 0 1px;
      }
      #stage-16x9 {
        position: absolute;
        left: 0;
        top: ${IS_LANDSCAPE_16X9 ? "0px" : "666px"};
        width: 1080px; height: 608px;
        transform-origin: ${IS_LANDSCAPE_16X9 ? "top left" : "top center"};
        transform: ${IS_LANDSCAPE_16X9 ? "scale(1.777778)" : "scale(0.896296)"};
        overflow: hidden; background: ${ACTIVE_THEME.bg};
        border-top: 1px solid ${ACTIVE_THEME.stageBorder};
        border-bottom: 1px solid ${ACTIVE_THEME.stageBorder};
      }
      #bg-canvas, #hud {
        position: absolute; inset: 0; width: 1080px; height: 608px; pointer-events: none;
      }
      #bg-canvas { z-index: 3; filter: ${ACTIVE_THEME.canvasFilter}; }
      #hud { z-index: 12; }
      .maplibregl-ctrl-attrib, .maplibregl-ctrl-logo { display: none !important; }
      #vignette {
        position: absolute; inset: 0; z-index: 5; pointer-events: none;
        background: ${ACTIVE_THEME.vignetteBg};
      }
      #watermark {
        position: absolute; top: 12px; left: 72px; z-index: 18; pointer-events: none;
        font: 700 15px/1 ${SANS}; letter-spacing: 2px;
        color: ${ACTIVE_THEME.watermarkColor};
      }
    `;
    document.head.appendChild(style);

    const barHtml = chapters.map((label, idx) => {
      const cls = idx === chapterIdx ? "ch-item active" : idx < chapterIdx ? "ch-item past" : "ch-item";
      return `<div class="${cls}">${label}</div>`;
    }).join('<div class="ch-sep"></div>');

    document.body.innerHTML = `
      <div id="frame-9x16">
        <div id="stage-bin"></div>
        <div id="chrome-cover">
          <div id="ep-eyebrow">
            <span>${epTag}</span>
            <span id="ep-sub">${epSub}</span>
          </div>
          <div id="chapter-bar">${barHtml}</div>
          <div id="stage-16x9">
            <canvas id="bg-canvas" width="${STAGE_W}" height="${STAGE_H}"></canvas>
            <div id="vignette"></div>
            <canvas id="hud" width="${STAGE_W}" height="${STAGE_H}"></canvas>
            <div id="watermark">经纬卷宗 · 时空多米诺</div>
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
            "raster-fade-duration": 0,
            "raster-brightness-min": 0.12,
            "raster-brightness-max": brightMax == null ? 0.88 : brightMax,
            "raster-saturation": saturation == null ? -0.22 : saturation,
            "raster-contrast": contrast == null ? 0.25 : contrast,
          },
        },
      ],
    };
  }

  function makeKit(ctx, map) {
    // Subtle live tactical grid + moving sonar scanline
    function drawTacticalGrid(t) {
      ctx.save();
      ctx.strokeStyle = "rgba(148, 163, 184, 0.13)";
      ctx.lineWidth = 1;
      for (let x = 90; x < STAGE_W; x += 120) {
        ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, STAGE_H); ctx.stroke();
      }
      for (let y = 80; y < STAGE_H; y += 110) {
        ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(STAGE_W, y); ctx.stroke();
      }
      const sy = ((t * 58) % (STAGE_H + 60)) - 30;
      const g = ctx.createLinearGradient(0, sy - 22, 0, sy + 22);
      g.addColorStop(0, "rgba(0,229,168,0)");
      g.addColorStop(0.5, "rgba(0,229,168,0.10)");
      g.addColorStop(1, "rgba(0,229,168,0)");
      ctx.fillStyle = g;
      ctx.fillRect(0, sy - 22, STAGE_W, 44);
      ctx.restore();
    }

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

    // HARD-CAPPED Single-Side Floating Tactical HUD Card (width <= 35% = 378px, ZERO box-shadow, Microsoft YaHei)
    function drawHudCard(opts) {
      const side = opts.side === "right" ? "right" : "left";
      const w = Math.min(MAX_HUD_W, opts.w || 336);
      const h = opts.h || 114;
      const x = side === "left" ? SAFE.x0 + 4 : SAFE.x1 - w;
      const y = clamp(opts.y == null ? 44 : opts.y, SAFE.y0, SAFE.y1 - h);
      const accent = opts.accent || COLORS.gold;
      const p = EASE.power3Out(clamp(opts.progress == null ? 1 : opts.progress, 0, 1));
      if (p <= 0.01) return;

      const dx = side === "left" ? (1 - p) * -22 : (1 - p) * 22;
      ctx.save();
      ctx.globalAlpha = p;
      ctx.translate(x + dx, y);

      ctx.fillStyle = COLORS.surfaceGlass;
      ctx.fillRect(0, 0, w, h);
      ctx.fillStyle = COLORS.rule;
      ctx.fillRect(0, h - 1, w, 1);
      ctx.fillStyle = accent;
      ctx.fillRect(0, 0, 3, h);

      let cy = 12;
      if (opts.eyebrow) {
        const hasZh = /[\u4e00-\u9fff]/.test(opts.eyebrow);
        ctx.font = hasZh ? `700 17px ${SANS}` : `700 16px ${MONO}`;
        ctx.fillStyle = COLORS.soft;
        ctx.textBaseline = "top";
        ctx.fillText(opts.eyebrow, 16, cy);
        cy += 22;
      }
      if (opts.hero) {
        const hCol = opts.heroColor || accent;
        const hasZh = /[\u4e00-\u9fff]/.test(opts.hero);
        if (hasZh) {
          ctx.font = `900 38px ${SANS}`;
          ctx.fillStyle = hCol;
          ctx.textBaseline = "top";
          ctx.fillText(opts.hero, 16, cy);
        } else {
          const nw = drawTabularNumber(opts.hero, 16, cy, 42, hCol, "left", 700);
          if (opts.unit) {
            const uZh = /[\u4e00-\u9fff]/.test(opts.unit);
            ctx.font = uZh ? `700 22px ${SANS}` : `700 22px ${MONO}`;
            ctx.fillStyle = COLORS.muted;
            ctx.textBaseline = "top";
            ctx.fillText(opts.unit, 16 + nw + 6, cy + 16);
          }
        }
        cy += 48;
      }
      if (opts.label) {
        ctx.font = `700 22px ${SANS}`;
        ctx.fillStyle = COLORS.ink;
        ctx.textBaseline = "top";
        ctx.fillText(opts.label, 16, cy);
      }
      ctx.restore();
    }

    // Compact Single-Side Depth / Stratigraphy Cutaway (<= 35% width, floats on one side of live map!)
    function drawCompactCutaway(opts) {
      const side = opts.side === "left" ? "left" : "right";
      const w = Math.min(MAX_HUD_W, opts.w || 350);
      const h = opts.h || 336;
      const x = side === "left" ? SAFE.x0 + 4 : SAFE.x1 - w;
      const y = clamp(opts.y == null ? 168 : opts.y, SAFE.y0, SAFE.y1 - h);
      const p = EASE.power3Out(clamp(opts.progress == null ? 1 : opts.progress, 0, 1));
      if (p <= 0.01) return;

      ctx.save();
      ctx.globalAlpha = p;
      ctx.fillStyle = COLORS.surfaceGlass;
      ctx.fillRect(x, y, w, h);
      ctx.fillStyle = opts.accent || COLORS.cyan;
      ctx.fillRect(x, y, 3, h);

      ctx.font = `700 18px ${SANS}`;
      ctx.fillStyle = COLORS.soft;
      ctx.textBaseline = "top";
      ctx.fillText(opts.title || "剖面对比", x + 16, y + 12);

      const bars = opts.bars || [];
      const barTop = y + 52;
      const maxH = h - 92;
      const colW = Math.floor((w - 52) / Math.max(1, bars.length));
      bars.forEach((b, i) => {
        const bx = x + 20 + i * (colW + 12);
        const bh = Math.max(16, maxH * clamp(b.ratio || 0.2, 0.05, 1) * p);
        const by = opts.fromTop ? barTop : (barTop + maxH - bh);
        ctx.fillStyle = b.fill || COLORS.cyanDim;
        ctx.fillRect(bx, by, colW, bh);
        ctx.strokeStyle = b.color || COLORS.cyan;
        ctx.lineWidth = 2;
        ctx.strokeRect(bx, by, colW, bh);

        ctx.font = `700 20px ${SANS}`;
        ctx.fillStyle = b.color || COLORS.ink;
        ctx.fillText(b.val || "", bx + 6, opts.fromTop ? by + 8 : by - 26);

        ctx.font = `700 17px ${SANS}`;
        ctx.fillStyle = COLORS.muted;
        ctx.fillText(b.name || "", bx + 4, y + h - 28);
      });
      ctx.restore();
    }

    // Compact Single-Side Trend Sparkline (<= 35% width, never full-screen static chart!)
    function drawCompactSparkline(opts) {
      const side = opts.side === "left" ? "left" : "right";
      const w = Math.min(MAX_HUD_W, opts.w || 356);
      const h = opts.h || 236;
      const x = side === "left" ? SAFE.x0 + 4 : SAFE.x1 - w;
      const y = clamp(opts.y == null ? 210 : opts.y, SAFE.y0, SAFE.y1 - h);
      const prog = EASE.power2InOut(clamp(opts.progress == null ? 1 : opts.progress, 0, 1));
      if (prog <= 0.01) return;

      ctx.save();
      ctx.fillStyle = COLORS.surfaceGlass;
      ctx.fillRect(x, y, w, h);
      ctx.fillStyle = opts.color || COLORS.red;
      ctx.fillRect(x, y, 3, h);

      ctx.font = `700 18px ${SANS}`;
      ctx.fillStyle = COLORS.soft;
      ctx.textBaseline = "top";
      ctx.fillText(opts.title || "预算曲线", x + 16, y + 12);

      const ax0 = x + 22, ax1 = x + w - 22;
      const ay0 = y + h - 42, ay1 = y + 56;
      ctx.strokeStyle = COLORS.rule;
      ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(ax0, ay1); ctx.lineTo(ax0, ay0); ctx.lineTo(ax1, ay0); ctx.stroke();

      const steps = 36;
      const maxI = Math.max(1, Math.floor(steps * prog));
      const pts = [];
      for (let i = 0; i <= maxI; i++) {
        const u = i / steps;
        pts.push([lerp(ax0, ax1, u), lerp(ay0 - 8, ay1 + 8, Math.pow(u, 2.2))]);
      }
      ctx.strokeStyle = opts.color || COLORS.red;
      ctx.lineWidth = 3.2;
      ctx.beginPath();
      pts.forEach((pt, idx) => (idx === 0 ? ctx.moveTo(pt[0], pt[1]) : ctx.lineTo(pt[0], pt[1])));
      ctx.stroke();

      const last = pts[pts.length - 1];
      ctx.fillStyle = COLORS.ink;
      ctx.beginPath(); ctx.arc(last[0], last[1], 4.5, 0, Math.PI * 2); ctx.fill();

      ctx.font = `700 16px ${MONO}`;
      ctx.fillStyle = COLORS.soft;
      ctx.fillText(opts.startTag || "1958", ax0, ay0 + 10);
      ctx.textAlign = "right";
      ctx.fillText(opts.endTag || "1966", ax1, ay0 + 10);
      ctx.textAlign = "left";
      ctx.restore();
    }

    function drawPulse(x, y, t, color = COLORS.cyan, alpha = 1, maxR = 48) {
      if (alpha <= 0.01) return;
      ctx.save();
      for (let i = 0; i < 3; i++) {
        const ph = (t * 0.78 + i / 3) % 1;
        const r = lerp(6, maxR, EASE.power2Out(ph));
        ctx.globalAlpha = alpha * (1 - ph) * 0.88;
        ctx.strokeStyle = color;
        ctx.lineWidth = 2.2;
        ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.stroke();
      }
      ctx.globalAlpha = alpha;
      ctx.fillStyle = color;
      ctx.beginPath(); ctx.arc(x, y, 5.5, 0, Math.PI * 2); ctx.fill();
      ctx.strokeStyle = "#F8FAFC"; ctx.lineWidth = 1.5; ctx.stroke();
      ctx.restore();
    }

    function drawTargetPing(x, y, t, alpha = 1, maxR = 68) {
      if (alpha <= 0.01) return;
      ctx.save();
      for (let i = 0; i < 3; i++) {
        const ph = (t * 0.72 + i / 3) % 1;
        const r = lerp(8, maxR, EASE.power2Out(ph));
        ctx.globalAlpha = alpha * (1 - ph) * 0.86;
        ctx.strokeStyle = COLORS.red;
        ctx.lineWidth = 2.8 - ph * 1.3;
        ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2); ctx.stroke();

        ctx.globalAlpha = alpha * (1 - ph) * 0.76;
        ctx.strokeStyle = COLORS.gold;
        ctx.lineWidth = 2.0 - ph * 0.9;
        ctx.beginPath(); ctx.arc(x, y, r * 0.72, 0, Math.PI * 2); ctx.stroke();
      }
      ctx.globalAlpha = alpha;
      ctx.fillStyle = COLORS.red;
      ctx.beginPath(); ctx.arc(x, y, 6.2, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#FFFFFF";
      ctx.beginPath(); ctx.arc(x, y, 2.6, 0, Math.PI * 2); ctx.fill();
      ctx.restore();
    }

    const pillBoxCache = new Map();
    function drawPill(x, y, text, accentOrOpts = COLORS.gold, alpha = 1) {
      const isObj = accentOrOpts && typeof accentOrOpts === "object";
      const accent = isObj ? (accentOrOpts.bg || accentOrOpts.accent || COLORS.gold) : (accentOrOpts || COLORS.gold);
      const a = isObj && accentOrOpts.alpha != null ? accentOrOpts.alpha : alpha;
      const dx = isObj && accentOrOpts.dx != null ? accentOrOpts.dx : 0;
      const dy = isObj && accentOrOpts.dy != null ? accentOrOpts.dy : 0;
      const fontSize = isObj && accentOrOpts.size != null ? accentOrOpts.size : 22;
      if (a <= 0.01) return;
      ctx.save();
      ctx.globalAlpha = a;
      ctx.font = `700 ${fontSize}px ${SANS}`;
      const tw = ctx.measureText(text).width;
      const pw = Math.ceil(tw + 28);
      const ph = Math.max(36, fontSize + 16);
      const cacheKey = `${text}|${pw}|${ph}`;
      let locked = pillBoxCache.get(cacheKey);
      if (!locked) {
        const pos = resolveCollision(Math.round(x + dx - pw * 0.5), Math.round(y + dy - ph * 0.5), pw, ph);
        locked = { x: Math.round(pos.x), y: Math.round(pos.y) };
        pillBoxCache.set(cacheKey, locked);
      }
      const px = locked.x;
      const py = locked.y;
      if (dx !== 0 || dy !== 0) {
        ctx.strokeStyle = accent;
        ctx.lineWidth = 1.6;
        ctx.beginPath();
        ctx.moveTo(x, y);
        ctx.lineTo(px + (x < px ? 0 : (x > px + pw ? pw : pw * 0.5)), py + ph * 0.5);
        ctx.stroke();
      }
      ctx.fillStyle = "rgba(7, 12, 24, 0.84)";
      ctx.fillRect(px, py, pw, ph);
      ctx.fillStyle = accent;
      ctx.fillRect(px, py, 4, ph);
      ctx.strokeStyle = "rgba(248, 250, 252, 0.18)";
      ctx.lineWidth = 1;
      ctx.strokeRect(px + 0.5, py + 0.5, pw - 1, ph - 1);
      ctx.fillStyle = "#FFFFFF";
      ctx.shadowColor = "rgba(0, 0, 0, 0.85)";
      ctx.shadowBlur = 4;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(text, px + 14, py + Math.round(ph * 0.5) + 1);
      ctx.shadowBlur = 0;
      ctx.restore();
    }

    function drawStamp(x, y, title, prog, color = COLORS.red) {
      if (prog <= 0.01) return;
      const sc = lerp(1.36, 1.0, EASE.backOut(clamp(prog, 0, 1), 1.4));
      const a = clamp(prog * 2.5, 0, 1);
      ctx.save();
      ctx.globalAlpha = a;
      ctx.translate(x, y);
      ctx.scale(sc, sc);
      ctx.font = `900 30px ${SANS}`;
      const tw = ctx.measureText(title).width;
      const bw = tw + 36;
      const bh = 52;
      ctx.fillStyle = "rgba(11, 18, 32, 0.90)";
      ctx.fillRect(-bw * 0.5, -bh * 0.5, bw, bh);
      ctx.strokeStyle = color;
      ctx.lineWidth = 2.5;
      ctx.strokeRect(-bw * 0.5, -bh * 0.5, bw, bh);
      ctx.fillStyle = color;
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";
      ctx.fillText(title, 0, 1);
      ctx.restore();
    }

    // Season 2 Standard Ballistic Arc:
    // - Apex Y strictly clamped >= STAGE_H * topSafeFrac (default 18% top safety margin)
    // - Multi-stop gradient luminous comet tail + high-brightness comet head halo
    function drawArc(llA, llB, prog, opts = {}) {
      prog = clamp(prog, 0, 1);
      if (prog <= 0.005) return null;
      const steps = opts.steps || 64;
      const drawn = Math.max(1, Math.floor(steps * prog));
      const color = opts.color || COLORS.gold;
      const lift = opts.lift == null ? 78 : opts.lift;
      const minSafeY = STAGE_H * (opts.topSafeFrac == null ? 0.18 : opts.topSafeFrac);
      const pts = [];
      for (let i = 0; i <= drawn; i++) {
        const u = i / steps;
        const p = map.project(slerpGeo(llA, llB, u));
        pts.push([p.x, Math.max(minSafeY, p.y - Math.sin(Math.PI * u) * lift)]);
      }
      const head = pts[pts.length - 1];
      const tailIdx = Math.max(0, Math.floor(pts.length * 0.38));
      const tailStart = pts[tailIdx];
      const orig = pts[0];

      ctx.save();
      ctx.lineCap = "round"; ctx.lineJoin = "round";

      // Luminous gradient comet tail glow
      const glowG = ctx.createLinearGradient(tailStart[0], tailStart[1], head[0], head[1]);
      glowG.addColorStop(0, "rgba(255, 184, 0, 0.0)");
      glowG.addColorStop(0.55, "rgba(255, 184, 0, 0.45)");
      glowG.addColorStop(1, "rgba(255, 236, 153, 0.95)");
      ctx.strokeStyle = glowG;
      ctx.lineWidth = (opts.width || 4.0) * 2.3;
      ctx.beginPath();
      for (let i = tailIdx; i < pts.length; i++) {
        if (i === tailIdx) ctx.moveTo(pts[i][0], pts[i][1]);
        else ctx.lineTo(pts[i][0], pts[i][1]);
      }
      ctx.stroke();

      // Core gradient beam
      const coreG = ctx.createLinearGradient(orig[0], orig[1], head[0], head[1]);
      coreG.addColorStop(0, "rgba(255, 184, 0, 0.28)");
      coreG.addColorStop(0.7, color);
      coreG.addColorStop(1, "#FFFFFF");
      ctx.strokeStyle = coreG;
      ctx.lineWidth = opts.width || 3.6;
      ctx.beginPath();
      pts.forEach((pt, i) => (i === 0 ? ctx.moveTo(pt[0], pt[1]) : ctx.lineTo(pt[0], pt[1])));
      ctx.stroke();

      // High-brightness Comet Head Halo + Core Dot
      if (prog > 0.02) {
        const g = ctx.createRadialGradient(head[0], head[1], 2, head[0], head[1], 24);
        g.addColorStop(0, "#FFFFFF");
        g.addColorStop(0.38, color);
        g.addColorStop(1, "rgba(0,0,0,0)");
        ctx.fillStyle = g;
        ctx.beginPath(); ctx.arc(head[0], head[1], 24, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = "#FFFFFF";
        ctx.beginPath(); ctx.arc(head[0], head[1], 4.8, 0, Math.PI * 2); ctx.fill();
      }
      ctx.restore();
      return { x: head[0], y: head[1] };
    }

    const placedBoxes = [];
    function beginFrame() {
      placedBoxes.length = 0;
    }
    function boxesOverlap(a, b, pad = 6) {
      return !(a.x1 + pad <= b.x0 || b.x1 + pad <= a.x0 || a.y1 + pad <= b.y0 || b.y1 + pad <= a.y0);
    }
    function resolveCollision(x, y, w, h) {
      let rx = clamp(x, SAFE.x0, SAFE.x1 - w);
      let ry = clamp(y, 34, SAFE.y1 - h);
      if (rx < WM_BOX.x1 + 6 && ry < SAFE.y0) ry = SAFE.y0;
      for (let pass = 0; pass < 4; pass++) {
        let moved = false;
        const cur = { x0: rx, y0: ry, x1: rx + w, y1: ry + h };
        for (let i = 0; i < placedBoxes.length; i++) {
          const b = placedBoxes[i];
          if (boxesOverlap(cur, b, 6)) {
            if (b.y1 + 10 + h <= SAFE.y1) {
              ry = b.y1 + 10;
            } else if (b.y0 - 10 - h >= SAFE.y0) {
              ry = b.y0 - 10 - h;
            }
            cur.y0 = ry; cur.y1 = ry + h;
            moved = true;
          }
        }
        if (!moved) break;
      }
      if (rx < WM_BOX.x1 + 6 && ry < SAFE.y0) ry = SAFE.y0;
      ry = clamp(ry, 34, SAFE.y1 - h);
      placedBoxes.push({ x0: rx, y0: ry, x1: rx + w, y1: ry + h });
      return { x: rx, y: ry };
    }

    // Lightweight darkened satellite tint (NEVER opaque black/blue PPT!)
    function drawSatelliteTint(alpha = 0.28) {
      const a = clamp(alpha, 0.12, 0.36);
      ctx.save();
      ctx.fillStyle = `rgba(6, 13, 26, ${a})`;
      ctx.fillRect(0, 0, STAGE_W, STAGE_H);
      ctx.restore();
    }

    // Frosted Semi-Transparent HUD Card (+15-20% mobile font size, strict Douyin safe zone x:[72..880], y:[54..520])
    function drawEnclosedCard(x, y, w, title, rows, accent = COLORS.gold, alpha = 1) {
      if (alpha <= 0.01) return 0;
      const padX = 20, padTop = 14, padBot = 16, rowH = 34;
      ctx.save();
      ctx.font = `700 19px ${SANS}`;
      let maxTW = ctx.measureText(title || "").width;
      ctx.font = `700 22px ${SANS}`;
      for (const r of (rows || [])) {
        const txt = typeof r === "string" ? r : (r.text || "");
        maxTW = Math.max(maxTW, ctx.measureText(txt).width);
      }
      ctx.restore();
      const cw = Math.min(SAFE.x1 - SAFE.x0, Math.max(w, Math.ceil(maxTW) + padX * 2 + 12));
      const h = padTop + 28 + rows.length * rowH + padBot;
      const pos = resolveCollision(x, y, cw, h);
      const rx = pos.x, ry = pos.y;

      ctx.save();
      ctx.globalAlpha = clamp(alpha, 0, 1);
      ctx.fillStyle = "rgba(8, 15, 28, 0.84)";
      ctx.strokeStyle = accent;
      ctx.lineWidth = 1.8;
      ctx.beginPath(); ctx.roundRect(rx, ry, cw, h, 8); ctx.fill(); ctx.stroke();

      ctx.fillStyle = accent;
      ctx.fillRect(rx, ry + 6, 4, h - 12);

      ctx.font = `700 19px ${SANS}`;
      ctx.fillStyle = accent;
      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      ctx.fillText(title, rx + padX, ry + padTop);

      rows.forEach((r, idx) => {
        const lineY = ry + padTop + 30 + idx * rowH;
        const sz = Math.max(22, Math.round((r.size || 20) * 1.15));
        ctx.font = `700 ${sz}px ${SANS}`;
        ctx.fillStyle = r.color || COLORS.ink;
        ctx.fillText(r.text, rx + padX, lineY);
      });
      ctx.restore();
      return h;
    }

    // Frosted Callout Pill with Thin Leader Line (auto-avoids watermark, HUD cards, right 15%, and subtitles)
    function drawLeaderCallout(tx, ty, lx, ly, text, color = COLORS.cyan, align = "left", alpha = 1) {
      if (alpha <= 0.01) return;
      ctx.save();
      ctx.globalAlpha = clamp(alpha, 0, 1);
      ctx.font = `700 19px ${SANS}`;
      const tw = ctx.measureText(text).width + 22;
      const bh = 32;
      const rawBx = align === "right" ? lx - tw - 4 : lx + 4;
      const rawBy = ly - bh * 0.5;
      const pos = resolveCollision(rawBx, rawBy, tw, bh);
      const bx = pos.x, by = pos.y;
      const anchorX = tx < bx ? bx : (tx > bx + tw ? bx + tw : bx + tw * 0.5);
      const anchorY = by + bh * 0.5;

      ctx.strokeStyle = color;
      ctx.lineWidth = 1.8;
      ctx.beginPath(); ctx.moveTo(tx, ty); ctx.lineTo(anchorX, anchorY); ctx.stroke();
      ctx.fillStyle = color;
      ctx.beginPath(); ctx.arc(tx, ty, 4, 0, Math.PI * 2); ctx.fill();

      ctx.fillStyle = "rgba(8, 15, 28, 0.82)";
      ctx.strokeStyle = color;
      ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.roundRect(bx, by, tw, bh, 5); ctx.fill(); ctx.stroke();

      ctx.fillStyle = COLORS.ink;
      ctx.textAlign = "left";
      ctx.textBaseline = "middle";
      ctx.fillText(text, bx + 11, by + bh * 0.5 + 1);
      ctx.restore();
    }

    // Large bold cartographic territory / strait label (projected directly onto landmasses & waterways)
    function drawGeoLabel(x, y, zh, en, opts) {
      opts = opts || {};
      const isWater = !!opts.isWater;
      const size = opts.size || (isWater ? 26 : 32);
      const angle = opts.angle || 0;
      const alpha = opts.alpha != null ? opts.alpha : (isWater ? 0.88 : 0.96);
      const col = opts.color || (isWater ? "#7dd3fc" : "#f8fafc");
      const accent = opts.accent || (isWater ? "#38bdf8" : COLORS.gold);

      ctx.save();
      ctx.font = `900 ${size}px ${SANS}`;
      const halfW = Math.max(50, ctx.measureText(zh || "").width * 0.5 + 14);
      ctx.restore();
      const cx = clamp(x, SAFE.x0 + halfW, SAFE.x1 - halfW);
      const cy = clamp(y, SAFE.y0 + 18, SAFE.y1 - 24);

      ctx.save();
      ctx.globalAlpha = alpha;
      ctx.translate(cx, cy);
      if (angle) ctx.rotate(angle);
      ctx.textAlign = "center";
      ctx.textBaseline = "middle";

      // Main big bold Chinese territory/strait name
      ctx.font = `900 ${size}px ${SANS}`;
      ctx.lineJoin = "round";
      ctx.strokeStyle = "rgba(4, 10, 22, 0.88)";
      ctx.lineWidth = 6;
      ctx.strokeText(zh, 0, 0);
      ctx.fillStyle = col;
      ctx.fillText(zh, 0, 0);

      // Subtle accent rule + English/sub-label
      if (en) {
        const subY = size * 0.62 + 6;
        ctx.font = `700 ${Math.max(12, Math.round(size * 0.42))}px ${MONO}`;
        ctx.strokeStyle = "rgba(4, 10, 22, 0.88)";
        ctx.lineWidth = 4;
        ctx.strokeText(en, 0, subY);
        ctx.fillStyle = accent;
        ctx.fillText(en, 0, subY);
      }
      ctx.restore();
    }

    // Highlight a country/region territory polygon on the live satellite map (projected [lng,lat] ring)
    function drawTerritoryOutline(llPts, color, opts) {
      if (!llPts || llPts.length < 3) return;
      opts = opts || {};
      const fillAlpha = opts.fillAlpha != null ? opts.fillAlpha : 0.13;
      const strokeAlpha = opts.strokeAlpha != null ? opts.strokeAlpha : 0.82;
      const lw = opts.width || 2.6;
      const pts = llPts.map(ll => map.project(ll));
      ctx.save();
      ctx.beginPath();
      pts.forEach((p, i) => (i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
      ctx.closePath();
      ctx.globalAlpha = fillAlpha;
      ctx.fillStyle = color;
      ctx.fill();
      ctx.globalAlpha = strokeAlpha;
      ctx.strokeStyle = color;
      ctx.lineWidth = lw;
      if (opts.dash) ctx.setLineDash(opts.dash);
      ctx.shadowColor = color;
      ctx.shadowBlur = 10;
      ctx.stroke();
      ctx.restore();
    }

    // Draw a glowing river/strait waterway with animated directional flow chevrons ([lng,lat] polyline)
    function drawRiverFlow(llPts, color, t, opts) {
      if (!llPts || llPts.length < 2) return;
      opts = opts || {};
      const lw = opts.width || 4.5;
      const speed = opts.speed || 0.28;
      const count = opts.arrows || 5;
      const pts = llPts.map(ll => map.project(ll));
      // Cumulative segment lengths
      const lens = [0];
      let total = 0;
      for (let i = 1; i < pts.length; i++) {
        total += Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y);
        lens.push(total);
      }
      if (total < 10) return;

      ctx.save();
      ctx.strokeStyle = color;
      ctx.globalAlpha = 0.55;
      ctx.lineWidth = lw;
      ctx.lineCap = "round";
      ctx.lineJoin = "round";
      ctx.shadowColor = color;
      ctx.shadowBlur = 10;
      ctx.beginPath();
      pts.forEach((p, i) => (i === 0 ? ctx.moveTo(p.x, p.y) : ctx.lineTo(p.x, p.y)));
      ctx.stroke();
      ctx.shadowBlur = 0;

      // Animated directional chevron arrowheads gliding downstream
      ctx.globalAlpha = 0.96;
      ctx.strokeStyle = "#e0f2fe";
      ctx.lineWidth = 2.6;
      for (let k = 0; k < count; k++) {
        const d = ((t * speed + k / count) % 1) * total;
        let seg = 0;
        while (seg < lens.length - 2 && lens[seg + 1] < d) seg++;
        const segLen = Math.max(1, lens[seg + 1] - lens[seg]);
        const f = (d - lens[seg]) / segLen;
        const px = lerp(pts[seg].x, pts[seg + 1].x, f);
        const py = lerp(pts[seg].y, pts[seg + 1].y, f);
        const ang = Math.atan2(pts[seg + 1].y - pts[seg].y, pts[seg + 1].x - pts[seg].x);
        const sz = 9;
        ctx.beginPath();
        ctx.moveTo(px - Math.cos(ang - 0.55) * sz, py - Math.sin(ang - 0.55) * sz);
        ctx.lineTo(px, py);
        ctx.lineTo(px - Math.cos(ang + 0.55) * sz, py - Math.sin(ang + 0.55) * sz);
        ctx.stroke();
      }
      ctx.restore();
    }

    // =========================================================================
    // V2.0 NARRATIVE MOTION COMPONENTS (Domino-Gate 2026-12-24 Upgrade)
    // Pure-code documentary graphics: Red-Pen Strike/Split Reveal + Wargame Tokens
    // Supports 4 unified action primitives: "slide" | "stamp" | "clash" | "split"
    // =========================================================================
    function drawRedStrikeReveal(x, y, w, opts = {}) {
      const progress = clamp(Number(opts.progress) || 0, 0, 1); // 0..0.45 official claim, 0.45..1.0 red strike + truth reveal
      const action = opts.action || "split"; // "split" | "stamp" | "slide" | "clash"
      const claim = opts.claim || "官方口径";
      const truth = opts.truth || "真实账本";
      const kicker = opts.kicker || "ARCHIVE // 反转核验";
      const alpha = opts.alpha == null ? 1 : clamp(opts.alpha, 0, 1);
      if (alpha <= 0.01) return 0;

      const cw = Math.min(SAFE.x1 - SAFE.x0, Math.max(300, Math.round(w || 420)));
      const ch = 132;
      const pos = resolveCollision(Math.round(x), Math.round(y), cw, ch);
      const rx = Math.round(pos.x);
      const ry = Math.round(pos.y);

      const strikeP = EASE.power2Out(clamp((progress - 0.32) / 0.28, 0, 1));
      const revealP = EASE.power2Out(clamp((progress - 0.55) / 0.35, 0, 1));
      const slideDx = action === "slide" ? Math.round((1 - EASE.power2Out(clamp(progress / 0.25, 0, 1))) * -48) : 0;
      const splitGap = action === "split" ? Math.round(revealP * 14) : 0;

      ctx.save();
      ctx.globalAlpha = alpha;
      const bx = rx + slideDx;

      // Top half (Official Claim) — shifts slightly up when split
      const topY = ry - Math.round(splitGap * 0.4);
      ctx.fillStyle = COLORS.panelBg || "rgba(8, 15, 28, 0.88)";
      ctx.strokeStyle = strikeP > 0.05 ? COLORS.red : COLORS.gold;
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.roundRect(bx, topY, cw, 64, 7);
      ctx.fill();
      ctx.stroke();

      ctx.font = `700 15px ${MONO}`;
      ctx.fillStyle = COLORS.gold;
      ctx.textAlign = "left";
      ctx.textBaseline = "top";
      ctx.fillText(kicker, bx + 16, topY + 10);

      ctx.font = `800 22px ${SANS}`;
      ctx.fillStyle = strikeP > 0.4 ? "rgba(180, 190, 205, 0.58)" : COLORS.ink;
      ctx.fillText(claim, bx + 16, topY + 32);

      // Animated crimson red-pen strike-through slashing across claim
      if (strikeP > 0.01) {
        ctx.save();
        ctx.strokeStyle = COLORS.red;
        ctx.lineWidth = 4.2;
        ctx.lineCap = "round";
        ctx.shadowColor = COLORS.red;
        ctx.shadowBlur = 10;
        const sx0 = bx + 14;
        const sx1 = lerp(sx0, bx + cw - 18, strikeP);
        ctx.beginPath();
        ctx.moveTo(sx0, topY + 46);
        ctx.lineTo(sx1, topY + 41);
        ctx.stroke();
        ctx.restore();
      }

      // Bottom half (Truth Ledger) — splits open or stamps in below
      if (revealP > 0.01) {
        const botY = ry + 66 + Math.round(splitGap * 0.6);
        const sc = action === "stamp" ? lerp(1.18, 1.0, EASE.backOut(revealP)) : 1.0;
        ctx.save();
        ctx.globalAlpha = alpha * revealP;
        ctx.translate(bx + cw / 2, botY + 32);
        ctx.scale(sc, sc);
        ctx.translate(-(bx + cw / 2), -(botY + 32));
        ctx.fillStyle = "rgba(127, 29, 29, 0.90)";
        ctx.strokeStyle = COLORS.red;
        ctx.lineWidth = 2.0;
        ctx.beginPath();
        ctx.roundRect(bx, botY, cw, 62, 7);
        ctx.fill();
        ctx.stroke();
        ctx.fillStyle = COLORS.red;
        ctx.fillRect(bx, botY + 6, 5, 50);
        ctx.font = `900 22px ${SANS}`;
        ctx.fillStyle = "#FFFFFF";
        ctx.fillText(truth, bx + 18, botY + 19);
        ctx.restore();
      }
      ctx.restore();
      return ch + splitGap;
    }

    function drawWargameToken(llA, llB, opts = {}) {
      const kind = opts.kind || "ship"; // "ship" | "dam" | "pipeline" | "blockade" | "chevron"
      const action = opts.action || "slide"; // "slide" | "clash" | "split" | "stamp"
      const prog = clamp(Number(opts.progress) || 0, 0, 1);
      const color = opts.color || COLORS.gold;
      const label = opts.label || "";
      const alpha = opts.alpha == null ? 1 : clamp(opts.alpha, 0, 1);
      if (alpha <= 0.01) return null;

      const pA = map.project(llA);
      const pB = llB ? map.project(llB) : pA;
      const u = action === "slide" ? EASE.power2InOut(prog) : (action === "clash" ? EASE.power2Out(Math.min(1, prog * 1.4)) : 1);
      const px = lerp(pA.x, pB.x, u);
      const py = lerp(pA.y, pB.y, u);
      const ang = llB ? Math.atan2(pB.y - pA.y, pB.x - pA.x) : 0;

      ctx.save();
      ctx.globalAlpha = alpha;

      // Tactical dashed trail behind sliding wargame unit
      if (llB && u > 0.02) {
        ctx.strokeStyle = color;
        ctx.lineWidth = 2.4;
        ctx.setLineDash([7, 5]);
        ctx.beginPath();
        ctx.moveTo(pA.x, pA.y);
        ctx.lineTo(px, py);
        ctx.stroke();
        ctx.setLineDash([]);
      }

      // Draw crisp monochrome military/wargame vector silhouette
      ctx.save();
      ctx.translate(px, py);
      if (action === "stamp") {
        const sc = lerp(1.6, 1.0, EASE.backOut(prog));
        ctx.scale(sc, sc);
      }
      if (kind === "blockade") {
        ctx.strokeStyle = COLORS.red;
        ctx.lineWidth = 2.6;
        ctx.setLineDash([8, 6]);
        ctx.beginPath();
        ctx.arc(0, 0, 26 + prog * 10, 0, Math.PI * 2);
        ctx.stroke();
        ctx.setLineDash([]);
        ctx.beginPath();
        ctx.moveTo(-10, -10); ctx.lineTo(10, 10);
        ctx.moveTo(10, -10); ctx.lineTo(-10, 10);
        ctx.stroke();
      } else if (kind === "dam") {
        ctx.rotate(ang);
        ctx.fillStyle = color;
        ctx.strokeStyle = "#FFFFFF";
        ctx.lineWidth = 2.0;
        ctx.beginPath();
        ctx.moveTo(-6, -20); ctx.lineTo(6, -16); ctx.lineTo(6, 16); ctx.lineTo(-6, 20);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
      } else if (kind === "pipeline") {
        ctx.fillStyle = color;
        ctx.beginPath(); ctx.arc(0, 0, 9, 0, Math.PI * 2); ctx.fill();
        ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 2; ctx.stroke();
      } else {
        // Default "ship" / "chevron" tactical arrow token
        ctx.rotate(ang);
        ctx.fillStyle = color;
        ctx.strokeStyle = "#FFFFFF";
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.moveTo(16, 0); ctx.lineTo(-12, -10); ctx.lineTo(-7, 0); ctx.lineTo(-12, 10);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();
      }
      ctx.restore();

      // Clash shockwave spark at impact point
      if (action === "clash" && prog > 0.65) {
        const sp = clamp((prog - 0.65) / 0.35, 0, 1);
        ctx.strokeStyle = COLORS.red;
        ctx.lineWidth = 2.4;
        ctx.globalAlpha = alpha * (1 - sp);
        ctx.beginPath();
        ctx.arc(px, py, 12 + sp * 32, 0, Math.PI * 2);
        ctx.stroke();
      }

      if (label) {
        drawPill(px, py, label, { bg: color, dx: 22, dy: -26, size: 17, alpha });
      }
      ctx.restore();
      return { x: px, y: py };
    }

    return {
      beginFrame,
      drawSatelliteTint,
      drawEnclosedCard,
      drawLeaderCallout,
      drawGeoLabel,
      drawTerritoryOutline,
      drawRiverFlow,
      drawTacticalGrid,
      drawTabularNumber,
      drawHudCard,
      drawCompactCutaway,
      drawCompactSparkline,
      drawPulse,
      drawTargetPing,
      drawPill,
      drawStamp,
      drawArc,
      drawRedStrikeReveal,
      drawWargameToken,
    };
  }

  function initTacticalScene(cfg) {
    const qs = new URLSearchParams(location.search);
    const PAGE_LEN = Number(qs.get("len")) || cfg.defaultLen || 6.5;
    injectChromeDOM(cfg);

    const bgCv = document.getElementById("bg-canvas");
    const bgCtx = bgCv.getContext("2d");
    const cv = document.getElementById("hud");
    const ctx = cv.getContext("2d");
    const stageBin = document.getElementById("stage-bin");

    const SRC_W = 1920;
    const SRC_H = 1080;
    const BLEED = cfg.bleed == null ? 1.18 : cfg.bleed;
    const BASE_EFF = (STAGE_H / SRC_H) * BLEED;
    const ZOOM_COMP = Math.log2(1 / BASE_EFF);

    window.__ERR__ = "";
    window.__SIM_LEN__ = PAGE_LEN;
    window.__READY__ = false;

    const stages = [];
    const waitMs = (ms) => new Promise((r) => setTimeout(r, ms));
    const waitRaf = () => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));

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

    async function buildStage(sd, idx) {
      const div = document.createElement("div");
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
        style: makeSatStyle(maxz, sd.brightMax || cfg.brightMax, sd.saturation || cfg.saturation, sd.contrast || cfg.contrast),
        center: sd.center,
        zoom: Math.min(maxz - 0.05, sd.zoom + ZOOM_COMP),
        pitch: sd.pitch == null ? 40 : sd.pitch,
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
      await waitMs(400);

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
        await waitMs(700);
      }

      const st = {
        idx, map, snap,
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
      let ax = SRC_W / 2, ay = SRC_H / 2;
      if (item.focusLL) {
        const raw = st.map.project(item.focusLL);
        ax = raw.x; ay = raw.y;
      }
      const rawTx = STAGE_W / 2 + (Number(item.panX) || 0) - ax * eff;
      const rawTy = STAGE_H / 2 + (Number(item.panY) || 0) - ay * eff;
      st.curEff = eff;
      st.curTx = clamp(rawTx, STAGE_W - SRC_W * eff, 0);
      st.curTy = clamp(rawTy, STAGE_H - SRC_H * eff, 0);
    }

    // Default mandatory continuous camera motion (zoom + pan) so ZERO static PPT frames can ever occur!
    function defaultMotion(t, L) {
      const u = EASE.power2InOut(clamp(t / Math.max(1, L), 0, 1));
      const mode = cfg.motion || "zoomIn";
      if (mode === "zoomOut") {
        return [{ idx: 0, alpha: 1, scale: lerp(1.28, 1.00, u), panX: lerp(36, -36, u), panY: lerp(-18, 18, u) }];
      }
      if (mode === "panRight") {
        return [{ idx: 0, alpha: 1, scale: lerp(1.06, 1.24, u), panX: lerp(-58, 58, u), panY: lerp(14, -14, u) }];
      }
      if (mode === "panLeft") {
        return [{ idx: 0, alpha: 1, scale: lerp(1.06, 1.24, u), panX: lerp(58, -58, u), panY: lerp(-14, 14, u) }];
      }
      return [{ idx: 0, alpha: 1, scale: lerp(1.00, 1.28, u), panX: lerp(-34, 34, u), panY: lerp(16, -16, u) }];
    }

    function seek(sec) {
      const t = clamp(Number(sec) || 0, 0, PAGE_LEN);
      try {
        if (window.__READY__) {
          const stateList = (cfg.getStageStates ? cfg.getStageStates(t, PAGE_LEN, qs) : defaultMotion(t, PAGE_LEN)) || [];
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
          primary.kit.beginFrame();
          primary.kit.drawTacticalGrid(t);
          if (cfg.draw) {
            cfg.draw(t, { ctx, stages, map: primary, kit: primary.kit, qs, PAGE_LEN });
          }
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
        const defs = cfg.stages || [{ center: [-118.28, 28.88], zoom: 6.5, pitch: 40, bearing: -8 }];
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
    STAGE_W, STAGE_H, MAX_HUD_W, SAFE, TAIL_LOCK_SEC,
    THEME_NAME, THEMES,
    COLORS, SANS, MONO, EASE, clamp, lerp, slerpGeo, initTacticalScene,
  };
})();
