/**
 * 01_shell/channel_shell.js
 * 《经纬卷宗 // 时空多米诺》V8 固定频道外壳驱动：
 *  - 自动响应式缩放 1080×1920 舞台（?clean=1 时 1:1 像素精准无损输出）
 *  - 解析 URL 参数：?clean=1（隐控）、?mode=hero|breach（切换模块）
 *  - 暴露全局确定性主时钟 window.seekTo(ms) 供 Playwright 60fps 逐帧截取
 *  - 统一驱动安全区字幕、朱砂方印锁止、多米诺进度条与面积红警微件
 */

export function initChannelShell(config = {}) {
  const params = new URLSearchParams(window.location.search);
  const isClean = params.get("clean") === "1";
  const mode = params.get("mode") || config.defaultMode || "hero";

  if (isClean) {
    document.body.classList.add("clean-mode");
  }

  const stage = document.getElementById("stage-9x16");

  function fitStage() {
    if (isClean) {
      stage.style.transform = "scale(1)";
      return;
    }
    const vw = window.innerWidth;
    const vh = window.innerHeight - 72;
    const s = Math.min(vw / 1080, vh / 1920, 1);
    stage.style.transform = `scale(${s.toFixed(4)})`;
  }
  window.addEventListener("resize", fitStage);
  fitStage();

  const sealEl = document.getElementById("vermilion-seal");
  const subEl = document.getElementById("safe-subtitle");
  const hudTagEl = document.getElementById("hud-scene-tag");
  const hudTcEl = document.getElementById("hud-timecode");
  const headerPhaseEl = document.getElementById("header-phase");
  const dominoStripEl = document.getElementById("domino-strip");
  const telBoxEl = document.getElementById("area-telemetry");
  const telValEl = document.getElementById("tel-val");
  const telSvgEl = document.getElementById("tel-svg");

  function formatTC(ms) {
    const clamped = Math.max(0, Math.round(ms));
    const sec = Math.floor(clamped / 1000);
    const f = Math.floor(((clamped % 1000) / 1000) * 60);
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}:${String(f).padStart(2, "0")}`;
  }

  function updateSeal(ms, alwaysLocked = false) {
    if (!sealEl) return;
    if (alwaysLocked || ms >= 1660) {
      const p = alwaysLocked ? 1 : Math.min(1, Math.max(0, (ms - 1660) / 180));
      const scale = 1.45 - 0.45 * (1 - Math.pow(1 - p, 3));
      sealEl.style.opacity = String(0.96 * Math.min(1, p * 1.4));
      sealEl.style.transform = `scale(${scale.toFixed(4)})`;
      if (p >= 1) sealEl.classList.add("locked");
    } else {
      sealEl.style.opacity = "0";
      sealEl.classList.remove("locked");
    }
  }

  function updateAreaChart(areaKm2, progress01, visible, redThreshold = 1000) {
    if (!telBoxEl) return;
    if (!visible) {
      telBoxEl.style.opacity = "0";
      return;
    }
    telBoxEl.style.opacity = "1";
    const isAlert = areaKm2 >= redThreshold;
    telBoxEl.classList.toggle("red-alert", isAlert);
    if (telValEl) {
      telValEl.textContent = `${Math.round(areaKm2).toLocaleString("en-US")} km²`;
    }
    if (telSvgEl) {
      const W = 284, H = 56, maxV = 1400;
      const steps = 28;
      const count = Math.max(2, Math.round(steps * Math.max(0.05, Math.min(1, progress01))));
      const pts = [];
      for (let i = 0; i <= count; i++) {
        const u = i / steps;
        // 指数加速洪峰曲线
        const v = Math.pow(u, 1.55) * 1350;
        const x = 4 + u * (W - 10);
        const y = H - 6 - (Math.min(maxV, v) / maxV) * (H - 12);
        pts.push([x, y]);
      }
      const lineD = pts.map((p, idx) => `${idx === 0 ? "M" : "L"} ${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(" ");
      const last = pts[pts.length - 1];
      const areaD = `${lineD} L ${last[0].toFixed(1)} ${H - 6} L ${pts[0][0].toFixed(1)} ${H - 6} Z`;
      const threshY = (H - 6 - (redThreshold / maxV) * (H - 12)).toFixed(1);
      const stroke = isAlert ? "#ef4444" : "#d4af37";
      const fill = isAlert ? "rgba(200,30,30,0.34)" : "rgba(212,175,55,0.28)";
      telSvgEl.innerHTML = `
        <line x1="4" y1="${threshY}" x2="${W - 4}" y2="${threshY}" stroke="rgba(200,30,30,0.65)" stroke-dasharray="4 4" stroke-width="1.2" />
        <text x="${W - 76}" y="${Number(threshY) - 4}" fill="rgba(252,165,165,0.85)" font-size="10" font-family="Consolas, monospace">1000 RED</text>
        <path d="${areaD}" fill="${fill}" />
        <path d="${lineD}" fill="none" stroke="${stroke}" stroke-width="2.6" stroke-linecap="round" />
        <circle cx="${last[0].toFixed(1)}" cy="${last[1].toFixed(1)}" r="4.5" fill="#fff" stroke="${stroke}" stroke-width="2.4" />
      `;
    }
  }

  function buildDominoStrip(nodes) {
    if (!dominoStripEl || !nodes) return;
    dominoStripEl.innerHTML = nodes
      .map(
        (n, idx) => `
      <div class="d-pill" data-idx="${idx}">
        <div class="d-num">${n.code}</div>
        <div class="d-txt">${n.short || n.title}</div>
      </div>`
      )
      .join("");
  }

  function updateDominoStrip(ms, nodes, visible) {
    if (!dominoStripEl) return;
    dominoStripEl.style.opacity = visible ? "1" : "0";
    if (!visible || !nodes) return;
    const pills = dominoStripEl.querySelectorAll(".d-pill");
    nodes.forEach((n, idx) => {
      const el = pills[idx];
      if (!el) return;
      const on = ms >= n.time_ms;
      el.classList.toggle("active", on && !n.red_alert);
      el.classList.toggle("alert", on && Boolean(n.red_alert));
    });
  }

  function setSubtitle(text) {
    if (!subEl) return;
    subEl.textContent = text || "";
  }

  function setHud(tag, ms, phase) {
    if (hudTagEl && tag) hudTagEl.textContent = tag;
    if (hudTcEl) hudTcEl.textContent = formatTC(ms);
    if (headerPhaseEl && phase) headerPhaseEl.textContent = phase;
  }

  return {
    isClean,
    mode,
    updateSeal,
    updateAreaChart,
    buildDominoStrip,
    updateDominoStrip,
    setSubtitle,
    setHud,
  };
}
