/* 组件层 scene_kit：程序化场景组件库（明亮 navy 调色）；镜头数据由 episode.json 生成 shots.js 注入
 * 渲染契约：window.__READY__ / __SEEK__(sec) / __WAIT_TILES__ / __ERR__
 * 全程地图底图（2026-12-26 老板令）：非地图镜也叠卫星地图底图，剖面/曲线/面板半透明；
 * 快照仿射（ep10 map_v4_kit 做法）逐帧不等瓦片；sequence 组件支持 parts 合并镜。
 * URL 参数：?shot=1-1&aspect=16x9&len=场景秒数&theme=bright|navy（默认 bright 明亮，六条之一）
 * 安全区：竖屏关键信息避右侧按钮列与底部 22% 字幕区；横屏避底部 15%。
 * 全部 Canvas 程序化绘制，无外部素材。持续相机缓动防 PPT 站桩感。
 */
(function () {
  "use strict";
  var qs = new URLSearchParams(location.search);
  var shotId = qs.get("shot") || "1-1";
  var aspect = qs.get("aspect") || "16x9";
  var LEN = parseFloat(qs.get("len") || "5") || 5;
  var cfg = (window.SHOTS || {})[shotId] || { type: "profile", title: shotId };
  var canvas = document.getElementById("stage");
  canvas.style.cssText = "position:absolute;inset:0;z-index:10;";
  var ctx = canvas.getContext("2d");
  var W = aspect === "16x9" ? 1920 : 1080;
  var H = aspect === "16x9" ? 1080 : 1920;
  canvas.width = W; canvas.height = H;
  var LAND = aspect === "16x9";
  // 安全区（像素）
  var SAFE = LAND
    ? { x0: 110, x1: W - 110, y0: 70, y1: H * 0.84 }
    : { x0: 72, x1: 880, y0: 90, y1: H * 0.76 };
  // 明亮调色（2026-12-26 老板六条之一：明亮；只调色不改结构）
  var THEME = qs.get("theme") || "bright"; // 默认明亮，与 PROJECT_RULES 一致；navy 仅显式 --theme navy
  var THEMES = {
    bright: { bg: "#EEF3F8", deep: "#DCE7F2", ink: "#12263F", muted: "#33506E",
      soft: "#5B7A99", gold: "#D97706", red: "#DC2626", cyan: "#0D9488",
      blue: "#0284C7", rule: "rgba(18,38,63,0.22)" },
    navy: { bg: "#10233C", deep: "#1B3350", ink: "#F8FAFC", muted: "#D7E3F2",
      soft: "#A9BED6", gold: "#FFB800", red: "#FF3B30", cyan: "#00E5A8",
      blue: "#38BDF8", rule: "rgba(248,250,252,0.22)" }
  };
  var C = THEMES[THEME] || THEMES.bright;
  var ACCENT = { red: C.red, gold: C.gold, cyan: C.cyan, blue: C.blue };
  var accent = ACCENT[cfg.accent] || C.gold;
  // === 地图模式：快照仿射（照第一季 ep10 map_v4_kit，2026-12-26 统一引擎改造）===
  // 瓦片预热后按变焦阶梯（每 1 级 zoom 一张）快照，逐帧 drawImage 仿射变换，不等瓦片；
  // 相邻阶梯交叉淡化。标注经快照 map.project 代理，与地图严格对位。
  // 明亮调色：brightness 0.20-0.98 / saturation -0.06 / contrast 0.10（原 0.12-0.88/-0.22/0.25）
  var MAP_TYPES = { map: 1, map_rig: 1, choice: 1 };
  var HAS_MAP = typeof maplibregl !== "undefined"; // 全程地图底图：所有镜都建快照
  var IS_MAP = !!MAP_TYPES[cfg.type] && HAS_MAP;
  var GT0 = parseFloat(qs.get("t0") || "0") || 0; // 全局时间偏移：非地图镜相机按全片时间连续漂移，跨镜不跳
  var CUR_SEC = 0; // 当前镜内秒（draw 写入；合并镜 part 切换时底图相机不跳）
  var KOLA = [30.64, 69.38];
  var MS = W / 1080;
  var SNAP_W = Math.round(W * 1.5), SNAP_H = Math.round(H * 1.5);
  var BASE_EFF = (W / SNAP_W) * 1.24;
  var ZOOM_COMP = Math.log2(1 / BASE_EFF);
  var snaps = [], snapMinZ = 0, curSnap = null, curEff = 1, curTx = 0, curTy = 0;
  var snapReady = false;
  window.__SNAP_INFO__ = "";

  function camAt(p) {
    var u = ease(clamp(p, 0, 1));
    if (cfg.type === "map")
      return { center: [lerp(24, KOLA[0], u), lerp(71.5, KOLA[1], u)],
               zoom: lerp(5.4, 8.8, u), pitch: 28, bearing: lerp(-10, -8, u) };
    if (cfg.type === "map_rig")
      return { center: KOLA.slice(), zoom: lerp(8.8, 11.3, u), pitch: 28, bearing: -6 };
    if (cfg.type === "choice")
      return { center: [lerp(KOLA[0], 26, u), lerp(KOLA[1], 70.6, u)],
               zoom: lerp(10.8, 6.2, u), pitch: 28, bearing: lerp(-6, -10, u) };
    // 非地图镜底图相机：绕科拉慢漂移+呼吸变焦（全局时间连续）；单镜变焦跨度<1级，只建1张快照
    var gt = GT0 + CUR_SEC;
    return { center: [KOLA[0] + 0.55 * Math.sin(gt / 55), KOLA[1] + 0.28 * Math.cos(gt / 47)],
             zoom: 9.6 + 0.85 * Math.sin(gt / 38), pitch: 28, bearing: -8 + 3 * Math.sin(gt / 60) };
  }
  function satStyle() {
    return { version: 8,
      sources: { sat: { type: "raster", tileSize: 256, maxzoom: 15,
        tiles: ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"] } },
      layers: [{ id: "sat", type: "raster", source: "sat",
        paint: { "raster-fade-duration": 0, "raster-brightness-min": 0.20, "raster-brightness-max": 0.98,
                 "raster-saturation": -0.06, "raster-contrast": 0.10 } }] };
  }
  function waitTiles(map, ms) {
    // 轮询 areTilesLoaded 封顶等待（照 ep10 buildSnapStage），idle 可能迟迟不触发
    return new Promise(function (resolve) {
      var t0 = Date.now(), cap = ms || 12000;
      (function poll() {
        if (!map || (map.areTilesLoaded && map.areTilesLoaded()) ||
            Date.now() - t0 > cap) return resolve(true);
        setTimeout(poll, 100);
      })();
    });
  }
  function snapLuma(cv) {
    var c = cv.getContext("2d", { willReadFrequently: true });
    var d = c.getImageData(0, 0, SNAP_W, SNAP_H).data, sum = 0, n = 0;
    for (var y = 120; y < SNAP_H - 120; y += 64)
      for (var x = 120; x < SNAP_W - 120; x += 64) {
        var i = (y * SNAP_W + x) * 4;
        sum += 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2]; n++;
      }
    return n ? sum / n : 0;
  }
  function buildSnap(level, samples) {
    var inWin = samples.filter(function (c) { return c.zoom >= level - 0.25 && c.zoom <= level + 1.25; });
    if (!inWin.length) inWin = samples;
    var center = [0, 0], bearing = 0;
    inWin.forEach(function (c) { center[0] += c.center[0]; center[1] += c.center[1]; bearing += c.bearing; });
    center = [center[0] / inWin.length, center[1] / inWin.length];
    bearing /= inWin.length;
    var snapZoom = level + ZOOM_COMP;
    var md = document.createElement("div");
    md.style.cssText = "position:absolute;left:0;top:0;width:" + SNAP_W + "px;height:" + SNAP_H + "px;";
    document.body.insertBefore(md, canvas);
    var map = new maplibregl.Map({
      container: md, interactive: false, attributionControl: false, fadeDuration: 0,
      preserveDrawingBuffer: true, antialias: true, style: satStyle(),
      center: center, zoom: snapZoom, pitch: 28, bearing: bearing
    });
    return new Promise(function (resolve) {
      var loaded = false;
      map.on("load", function () { loaded = true; });
      setTimeout(function () { loaded = true; }, 8000);
      var iv = setInterval(function () {
        if (!loaded) return;
        clearInterval(iv);
        waitTiles(map, 12000).then(function () {
          return new Promise(function (r) { setTimeout(r, 300); });
        }).then(function () {
          var cv = document.createElement("canvas");
          cv.width = SNAP_W; cv.height = SNAP_H;
          var c2 = cv.getContext("2d");
          var attempt = 0;
          (function grab() {
            if (map._render) map._render();
            setTimeout(function () {
              c2.clearRect(0, 0, SNAP_W, SNAP_H);
              c2.drawImage(map.getCanvas(), 0, 0, SNAP_W, SNAP_H);
              var luma = snapLuma(cv);
              if (luma >= 12 || ++attempt >= 4) {
                md.style.left = "-10000px"; // 移出屏外但保持尺寸：display:none 会触发 MapLibre resize 到 400x300，project 坐标失效
                resolve({ map: map, canvas: cv, snapZoom: snapZoom, luma: Math.round(luma) });
              } else setTimeout(grab, 650);
            }, 60);
          })();
        });
      }, 100);
    });
  }
  function buildSnaps() {
    var samples = [], minZ = 1e9, maxZ = -1e9, i, c;
    for (i = 0; i <= 48; i++) {
      CUR_SEC = (i / 48) * LEN; // 预热采样覆盖全镜时间点（照 ep10 多时间点预热）
      c = camAt(i / 48); samples.push(c);
      minZ = Math.min(minZ, c.zoom); maxZ = Math.max(maxZ, c.zoom);
    }
    CUR_SEC = 0;
    snapMinZ = minZ;
    var levels = [];
    for (var z = minZ; z < maxZ - 0.001; z += 1) levels.push(z);
    if (!levels.length) levels = [minZ];
    return Promise.all(levels.map(function (lv) {
      return buildSnap(lv, samples);
    })).then(function (built) {
      snaps = built;
      snapReady = snaps.length > 0;
      window.__SNAP_INFO__ = snaps.map(function (s) {
        return "z" + s.snapZoom.toFixed(2) + "/luma" + s.luma;
      }).join(" ");
    });
  }
  function snapTransform(snap, cam) {
    var eff = Math.pow(2, cam.zoom - snap.snapZoom);
    var rawC = snap.map.project(cam.center);
    return { eff: eff,
             tx: clamp(W / 2 - rawC.x * eff, W - SNAP_W * eff, 0),
             ty: clamp(H / 2 - rawC.y * eff, H - SNAP_H * eff, 0) };
  }
  function drawMapBg(p) {
    ctx.fillStyle = C.deep; ctx.fillRect(0, 0, W, H);
    if (!snapReady) return;
    var cam = camAt(p);
    var k = clamp(Math.floor(cam.zoom - snapMinZ), 0, snaps.length - 1);
    var snap = snaps[k], tr = snapTransform(snap, cam);
    curSnap = snap; curEff = tr.eff; curTx = tr.tx; curTy = tr.ty;
    ctx.save();
    ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high";
    ctx.setTransform(tr.eff, 0, 0, tr.eff, tr.tx, tr.ty);
    ctx.drawImage(snap.canvas, 0, 0);
    var frac = cam.zoom - (snapMinZ + k);
    if (frac > 0.85 && k + 1 < snaps.length) {
      var tr2 = snapTransform(snaps[k + 1], cam);
      ctx.globalAlpha = (frac - 0.85) / 0.15;
      ctx.setTransform(tr2.eff, 0, 0, tr2.eff, tr2.tx, tr2.ty);
      ctx.drawImage(snaps[k + 1].canvas, 0, 0);
    }
    ctx.restore();
  }
  window.__DEBUG_CAM__ = function (p) {
    var cam = camAt(p);
    var k = clamp(Math.floor(cam.zoom - snapMinZ), 0, snaps.length - 1);
    var tr = snaps.length ? snapTransform(snaps[k], cam) : null;
    var rawC = snaps.length ? snaps[k].map.project(cam.center) : null;
    var rawK = snaps.length ? snaps[k].map.project(KOLA) : null;
    return JSON.stringify({ cam: cam, k: k, tr: tr, rawC: rawC, rawK: rawK,
      snapZoom: snaps.length ? snaps[k].snapZoom : null,
      canvasSize: snaps.length ? [snaps[k].map.getCanvas().width, snaps[k].map.getCanvas().height] : null });
  };
  function mapProject(ll) {
    if (!curSnap) return { x: W / 2, y: H / 2 };
    var raw = curSnap.map.project(ll);
    return { x: raw.x * curEff + curTx, y: raw.y * curEff + curTy };
  }
  function geoLabel(x, y, zh, en, size, isWater, alpha) {
    ctx.save(); ctx.globalAlpha = alpha == null ? 0.96 : alpha;
    ctx.textAlign = "center"; ctx.textBaseline = "middle"; ctx.lineJoin = "round";
    ctx.font = "900 " + size + "px " + FONT;
    ctx.strokeStyle = "rgba(4,10,22,0.88)"; ctx.lineWidth = 6 * MS;
    ctx.strokeText(zh, x, y);
    ctx.fillStyle = isWater ? "#7dd3fc" : "#f8fafc"; ctx.fillText(zh, x, y);
    if (en) {
      var subY = y + size * 0.62 + 6 * MS;
      ctx.font = "700 " + Math.max(12 * MS, Math.round(size * 0.42)) + "px Consolas,monospace";
      ctx.lineWidth = 4 * MS; ctx.strokeText(en, x, subY);
      ctx.fillStyle = isWater ? "#38bdf8" : C.gold; ctx.fillText(en, x, subY);
    }
    ctx.restore();
  }
  function targetPing(x, y, t, alpha) {
    if (alpha <= 0.01) return;
    var maxR = 68 * MS;
    ctx.save();
    for (var i = 0; i < 3; i++) {
      var ph = (t * 0.72 + i / 3) % 1;
      var r = lerp(8 * MS, maxR, 1 - (1 - ph) * (1 - ph));
      ctx.globalAlpha = alpha * (1 - ph) * 0.86;
      ctx.strokeStyle = C.red; ctx.lineWidth = (2.8 - ph * 1.3) * MS;
      ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.stroke();
      ctx.globalAlpha = alpha * (1 - ph) * 0.76;
      ctx.strokeStyle = C.gold; ctx.lineWidth = (2.0 - ph * 0.9) * MS;
      ctx.beginPath(); ctx.arc(x, y, r * 0.72, 0, 7); ctx.stroke();
    }
    ctx.globalAlpha = alpha;
    ctx.fillStyle = C.red; ctx.beginPath(); ctx.arc(x, y, 6.2 * MS, 0, 7); ctx.fill();
    ctx.fillStyle = "#fff"; ctx.beginPath(); ctx.arc(x, y, 2.6 * MS, 0, 7); ctx.fill();
    ctx.restore();
  }
  function pill(x, y, str, accent, alpha) {
    if (alpha <= 0.01) return;
    var fs = 22 * MS;
    ctx.save(); ctx.globalAlpha = alpha;
    ctx.font = "700 " + fs + "px " + FONT;
    var pw = Math.ceil(ctx.measureText(str).width + 28 * MS), ph = Math.max(36 * MS, fs + 16 * MS);
    var px = clamp(x - pw / 2, SAFE.x0, SAFE.x1 - pw), py = y - ph / 2;
    ctx.fillStyle = "rgba(10,24,44,0.78)"; ctx.fillRect(px, py, pw, ph);
    ctx.fillStyle = accent; ctx.fillRect(px, py, 4 * MS, ph);
    ctx.strokeStyle = "rgba(248,250,252,0.18)"; ctx.lineWidth = 1;
    ctx.strokeRect(px + 0.5, py + 0.5, pw - 1, ph - 1);
    ctx.fillStyle = "#fff"; ctx.shadowColor = "rgba(0,0,0,0.85)"; ctx.shadowBlur = 4;
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.fillText(str, px + 14 * MS, py + ph / 2 + 1);
    ctx.restore();
  }
  function enclosedCard(x, y, title, rows, accent, alpha) {
    if (alpha <= 0.01) return;
    var padX = 20 * MS, rowH = 34 * MS;
    ctx.save();
    ctx.font = "700 " + 22 * MS + "px " + FONT;
    var maxTW = ctx.measureText(title).width;
    rows.forEach(function (r) { maxTW = Math.max(maxTW, ctx.measureText(r.text).width); });
    var cw = Math.min(W * 0.35, Math.ceil(maxTW) + padX * 2 + 12 * MS);
    var h = 14 * MS + 28 * MS + rows.length * rowH + 16 * MS;
    var rx = clamp(x, SAFE.x0, SAFE.x1 - cw), ry = y;
    ctx.globalAlpha = alpha;
    ctx.fillStyle = "rgba(10,24,44,0.78)"; ctx.strokeStyle = accent; ctx.lineWidth = 1.8;
    ctx.beginPath(); ctx.roundRect(rx, ry, cw, h, 8 * MS); ctx.fill(); ctx.stroke();
    ctx.fillStyle = accent; ctx.fillRect(rx, ry + 6 * MS, 4 * MS, h - 12 * MS);
    ctx.font = "700 " + 19 * MS + "px " + FONT; ctx.fillStyle = accent;
    ctx.textAlign = "left"; ctx.textBaseline = "top";
    ctx.fillText(title, rx + padX, ry + 14 * MS);
    rows.forEach(function (r, i) {
      ctx.font = "700 " + 23 * MS + "px " + FONT; ctx.fillStyle = r.color || C.ink;
      ctx.fillText(r.text, rx + padX, ry + 44 * MS + i * rowH);
    });
    ctx.restore();
  }
  function mapChrome() {
    var chapters = ["01 地狱之门", "02 定位科拉", "03 正式开钻", "04 岩石流动", "05 封存抉择"];
    var idx = cfg.type === "map" ? 1 : cfg.type === "map_rig" ? 2 : 4;
    ctx.save();
    ctx.textBaseline = "middle";
    ctx.font = "700 " + 16 * MS + "px " + FONT;
    ctx.fillStyle = "rgba(255,184,0,0.86)"; ctx.textAlign = "left";
    ctx.fillText("经纬卷宗 · 第二季 第 01 期", SAFE.x0, 30 * MS);
    ctx.textAlign = "right";
    ctx.fillText("69.38°N 30.64°E · SG-3 · 12,262m", SAFE.x1, 30 * MS);
    var barY = 52 * MS, bw = (SAFE.x1 - SAFE.x0) / chapters.length;
    ctx.fillStyle = "rgba(10,24,44,0.55)"; ctx.fillRect(SAFE.x0, barY, SAFE.x1 - SAFE.x0, 40 * MS);
    ctx.strokeStyle = C.rule; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(SAFE.x0, barY); ctx.lineTo(SAFE.x1, barY); ctx.stroke();
    chapters.forEach(function (c, i) {
      ctx.font = (i === idx ? "800 " : "600 ") + 17 * MS + "px " + FONT;
      ctx.fillStyle = i === idx ? C.gold : i < idx ? "rgba(248,250,252,0.58)" : "rgba(248,250,252,0.36)";
      ctx.textAlign = "center";
      ctx.fillText(c, SAFE.x0 + bw * (i + 0.5), barY + 20 * MS);
      if (i === idx) { ctx.fillStyle = C.gold; ctx.fillRect(SAFE.x0 + bw * i + bw * 0.2, barY + 36 * MS, bw * 0.6, 3 * MS); }
    });
    ctx.font = "700 " + 15 * MS + "px " + FONT;
    ctx.fillStyle = "rgba(248,250,252,0.44)"; ctx.textAlign = "left";
    ctx.fillText("经纬卷宗 · 时空多米诺", SAFE.x0, H - 26 * MS);
    ctx.restore();
  }
  function mapOverlay(p, t, withRig) {
    // 薄纱+四边暗角已由 bg() 全程统一绘制，此处不再叠加（防地图镜双重压暗）
    ctx.save();
    ctx.strokeStyle = "rgba(148,163,184,0.13)"; ctx.lineWidth = 1;
    for (var gx = 90 * MS; gx < W; gx += 120 * MS) { ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, H); ctx.stroke(); }
    for (var gy = 80 * MS; gy < H; gy += 110 * MS) { ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(W, gy); ctx.stroke(); }
    var sy = ((t * 58 * MS) % (H + 60 * MS)) - 30 * MS;
    var sg = ctx.createLinearGradient(0, sy - 22 * MS, 0, sy + 22 * MS);
    sg.addColorStop(0, "rgba(0,229,168,0)"); sg.addColorStop(0.5, "rgba(0,229,168,0.10)"); sg.addColorStop(1, "rgba(0,229,168,0)");
    ctx.fillStyle = sg; ctx.fillRect(0, sy - 22 * MS, W, 44 * MS);
    ctx.restore();
    var pt = mapProject(KOLA), ax = pt.x, ay = pt.y;
    var a = seg(p, 0.25, 0.55);
    if (cfg.type === "map") {
      var ga = seg(p, 0.05, 0.3) * (1 - seg(p, 0.6, 0.9));
      var pSea = mapProject([24, 72.2]), pPen = mapProject([35.5, 67.6]);
      geoLabel(clamp(pSea.x, SAFE.x0 + 120, SAFE.x1 - 120), clamp(pSea.y, H * 0.2, H * 0.5),
               "巴 伦 支 海", "BARENTS SEA", 32 * MS, true, ga * 0.94);
      geoLabel(clamp(pPen.x, SAFE.x0 + 140, SAFE.x1 - 140), clamp(pPen.y, H * 0.45, H * 0.78),
               "科 拉 半 岛", "KOLA PENINSULA · 北极圈以北", 32 * MS, false, ga);
    }
    if (a > 0) {
      targetPing(ax, ay, t, a);
      if (cfg.type !== "choice")
        pill(ax, ay + 38 * MS, "SG-3 科拉超深钻孔 · 69.38°N, 30.64°E", C.gold, a);
      if (withRig) rig(ax, ay + 150 * MS, 0.55 * ease(seg(p, 0.45, 0.85)) + 0.001, true);
    }
    var ca = seg(p, 0.35, 0.6);
    if (cfg.type === "map")
      enclosedCard(SAFE.x1, 120 * MS, "超级坐标 // 科拉超深钻孔", [
        { text: "人类钻得最深的一口井", color: C.gold },
        { text: "垂深 12,262 米 · 至今无人能破", color: C.cyan }], C.gold, ca);
    else if (cfg.type === "map_rig")
      enclosedCard(SAFE.x1, 120 * MS, "井场 // SG-3", [
        { text: "1970 年 5 月 24 日正式开钻", color: C.gold },
        { text: "北极圈以北 · 科拉半岛", color: C.cyan }], C.gold, ca);
    mapChrome();
  }
  var FONT = '"Microsoft YaHei","PingFang SC","Noto Sans CJK SC",sans-serif';

  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function ease(t) { return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; }
  function seg(p, a, b) { return clamp((p - a) / (b - a), 0, 1); }
  function rnd(seed) { var x = Math.sin(seed * 127.1) * 43758.5453; return x - Math.floor(x); }
  function fmt(n) { return Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, ","); }

  function text(str, x, y, size, color, align, weight) {
    ctx.fillStyle = color; ctx.textAlign = align || "left"; ctx.textBaseline = "middle";
    ctx.font = (weight || 700) + " " + size + "px " + FONT;
    ctx.fillText(str, x, y);
  }
  function line(x1, y1, x2, y2, color, w, dash) {
    ctx.strokeStyle = color; ctx.lineWidth = w || 2;
    ctx.setLineDash(dash || []); ctx.beginPath();
    ctx.moveTo(x1, y1); ctx.lineTo(x2, y2); ctx.stroke(); ctx.setLineDash([]);
  }
  function rect(x, y, w, h, fill, stroke) {
    if (fill) { ctx.fillStyle = fill; ctx.fillRect(x, y, w, h); }
    if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = 2; ctx.strokeRect(x, y, w, h); }
  }

  // 数据面板区（2026-12-26 老板选定）：面板底更实更干净，地图只在面板外透出；
  // 剖面/曲线/计数器/大字都在面板区内，防地图纹理花字。alpha 0.46->0.68
  function panel(cx, cy, w, h, alpha) {
    var x = clamp(cx - w / 2, SAFE.x0, SAFE.x1 - w), y = cy - h / 2, r = 28;
    ctx.save(); ctx.globalAlpha = alpha === undefined ? 1 : alpha;
    ctx.fillStyle = "rgba(18,48,80,0.68)"; ctx.strokeStyle = "rgba(248,250,252,0.28)"; ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(x + r, y); ctx.lineTo(x + w - r, y); ctx.arcTo(x + w, y, x + w, y + r, r);
    ctx.lineTo(x + w, y + h - r); ctx.arcTo(x + w, y + h, x + w - r, y + h, r);
    ctx.lineTo(x + r, y + h); ctx.arcTo(x, y + h, x, y + h - r, r);
    ctx.lineTo(x, y + r); ctx.arcTo(x, y, x + r, y, r); ctx.closePath();
    ctx.fill(); ctx.stroke(); ctx.restore();
    return { x: x, y: y, w: w, h: h };
  }
  function textW(str, size, weight) {
    ctx.font = (weight || 700) + " " + size + "px " + FONT;
    return ctx.measureText(str).width;
  }

  // 四边暗角（2026-12-26 老板选定）：边缘/四角压暗收视线，中心与数据区保持明亮清晰；
  // 径向 max 0.30 + 四边线性 0.16-0.22，角部叠加约 0.42，地图仍透出、非黑底。渐变缓存逐帧复用。
  var VIG = null;
  function vignette() {
    if (!VIG) {
      // 预渲染半分辨率离屏画布，逐帧一次 drawImage（五层全屏渐变逐帧填会拖慢渲染 2 倍+，实测）
      VIG = document.createElement("canvas"); VIG.width = W >> 1; VIG.height = H >> 1;
      var c = VIG.getContext("2d"); c.setTransform(0.5, 0, 0, 0.5, 0, 0);
      var rg = c.createRadialGradient(W * 0.5, H * 0.46, H * 0.40, W * 0.5, H * 0.46, W * 0.72);
      rg.addColorStop(0, "rgba(8,20,36,0)"); rg.addColorStop(0.55, "rgba(8,20,36,0.04)");
      rg.addColorStop(0.78, "rgba(8,20,36,0.16)"); rg.addColorStop(1, "rgba(8,20,36,0.30)");
      var top = c.createLinearGradient(0, 0, 0, H * 0.20);
      top.addColorStop(0, "rgba(8,20,36,0.20)"); top.addColorStop(1, "rgba(8,20,36,0)");
      var bot = c.createLinearGradient(0, H, 0, H * 0.78);
      bot.addColorStop(0, "rgba(8,20,36,0.22)"); bot.addColorStop(1, "rgba(8,20,36,0)");
      var lft = c.createLinearGradient(0, 0, W * 0.14, 0);
      lft.addColorStop(0, "rgba(8,20,36,0.16)"); lft.addColorStop(1, "rgba(8,20,36,0)");
      var rgt = c.createLinearGradient(W, 0, W * 0.86, 0);
      rgt.addColorStop(0, "rgba(8,20,36,0.16)"); rgt.addColorStop(1, "rgba(8,20,36,0)");
      [rg, top, bot, lft, rgt].forEach(function (g) { c.fillStyle = g; c.fillRect(0, 0, W, H); });
    }
    ctx.drawImage(VIG, 0, 0, W, H);
  }
  // 数据区背板：剖面等大面积数据区先铺一层干净底，再叠岩层，地图纹理不再花字
  function dataBacking(x, y, w, h) {
    var r = 24;
    ctx.save();
    ctx.fillStyle = "rgba(16,44,74,0.50)"; ctx.strokeStyle = "rgba(248,250,252,0.22)"; ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(x + r, y); ctx.lineTo(x + w - r, y); ctx.arcTo(x + w, y, x + w, y + r, r);
    ctx.lineTo(x + w, y + h - r); ctx.arcTo(x + w, y + h, x + w - r, y + h, r);
    ctx.lineTo(x + r, y + h); ctx.arcTo(x, y + h, x, y + h - r, r);
    ctx.lineTo(x, y + r); ctx.arcTo(x, y, x + r, y, r); ctx.closePath();
    ctx.fill(); ctx.stroke(); ctx.restore();
  }

  function bg(p, t, redMode) {
    if (HAS_MAP) {
      drawMapBg(p);
      // 明亮薄纱 0.16->0.10（暗角+面板区接管压暗，中心更亮）；地图仍是主舞台（非黑底）
      ctx.fillStyle = redMode ? "rgba(90,16,24,0.22)" : "rgba(10,24,44,0.10)";
      ctx.fillRect(0, 0, W, H);
      vignette();
      if (IS_MAP) return;
      ctx.save(); ctx.shadowColor = "rgba(0,0,0,0.85)"; ctx.shadowBlur = 6;
      text("异常坐标 · S02E01", SAFE.x0, SAFE.y0 - 34, 26, "rgba(248,250,252,0.85)", "left", 600);
      text("69.38, 30.64", SAFE.x1, SAFE.y0 - 34, 24, "rgba(255,184,0,0.9)", "right", 600);
      ctx.restore();
      return;
    }
    var g = ctx.createLinearGradient(0, 0, 0, H);
    if (redMode) { g.addColorStop(0, "#2A1016"); g.addColorStop(1, "#10233C"); }
    else { g.addColorStop(0, "#1E3A5C"); g.addColorStop(0.55, "#10233C"); g.addColorStop(1, "#10233C"); }
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    // 经纬网格（持续缓慢漂移 = 相机运动感）
    ctx.strokeStyle = "rgba(56,189,248,0.09)"; ctx.lineWidth = 1;
    var step = 90, off = (t * 6) % step;
    for (var x = -step + off; x < W; x += step) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke(); }
    for (var y = 0; y < H; y += step) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }
    // 扫描线
    var sy = ((t * 0.07) % 1.2 - 0.1) * H;
    var sg = ctx.createLinearGradient(0, sy - 60, 0, sy + 60);
    sg.addColorStop(0, "rgba(56,189,248,0)"); sg.addColorStop(0.5, "rgba(56,189,248,0.08)");
    sg.addColorStop(1, "rgba(56,189,248,0)");
    ctx.fillStyle = sg; ctx.fillRect(0, sy - 60, W, 120);
    // 水印/眉题
    text("异常坐标 · S02E01", SAFE.x0, SAFE.y0 - 34, 26, "rgba(248,250,252,0.62)", "left", 600);
    text("69.38, 30.64", SAFE.x1, SAFE.y0 - 34, 24, "rgba(255,184,0,0.7)", "right", 600);
  }

  function header(p) {
    var a = seg(p, 0, 0.12);
    ctx.save(); ctx.globalAlpha = a;
    var size = LAND ? 54 : 58;
    var hy = IS_MAP ? 150 * MS : SAFE.y0 + 40; // 地图镜标题下移避 map_v5 章节条
    ctx.shadowColor = "rgba(0,0,0,0.85)"; ctx.shadowBlur = 8;
    text(cfg.title, SAFE.x0, hy, size, C.ink, "left", 800);
    rect(SAFE.x0, hy + 42, 120 * ease(a), 5, accent);
    if (cfg.sub) text(cfg.sub, SAFE.x0, hy + 82, 32, C.muted, "left", 600);
    ctx.restore();
  }

  function alphaHex(hex, a) {
    if (!hex || hex[0] !== "#" || hex.length !== 7) return hex;
    var n = parseInt(hex.slice(1), 16);
    return "rgba(" + (n >> 16) + "," + ((n >> 8) & 255) + "," + (n & 255) + "," + a + ")";
  }
  // 地质剖面：岩层带 + 中央钻孔 + 钻杆下潜深度 depth01
  function profile(p, t, opt) {
    opt = opt || {};
    var x0 = SAFE.x0, x1 = SAFE.x1, y0 = SAFE.y0 + 190, y1 = SAFE.y1 - 40;
    var layers = opt.layers || [
      ["#2A5A8A", "沉积层"], ["#35689C", "花岗岩"], ["#3E74AC", "花岗岩"],
      ["#5A4E8C", "高压变质带"], ["#7A4462", "塑性流动带"]
    ];
    var lh = (y1 - y0) / layers.length;
    dataBacking(x0 - 18, y0 - 18, x1 - x0 + 36, y1 - y0 + 36); // 剖面整区入面板：局部压暗/干净底
    for (var i = 0; i < layers.length; i++) {
      rect(x0, y0 + i * lh, x1 - x0, lh - 3, alphaHex(layers[i][0], 0.70)); // 岩层更实(0.58->0.70)，地图只在面板外透出
      // 岩层波纹（流动感，振幅随深度增大）
      ctx.strokeStyle = "rgba(248,250,252,0.10)"; ctx.lineWidth = 2; ctx.beginPath();
      for (var x = x0; x <= x1; x += 14) {
        var yy = y0 + i * lh + lh * 0.55 + Math.sin(x * 0.012 + t * (0.6 + i * 0.35) + i * 2) * (3 + i * 3.2);
        if (x === x0) ctx.moveTo(x, yy); else ctx.lineTo(x, yy);
      }
      ctx.stroke();
      if (opt.labels !== false) text(layers[i][1], x0 + 18, y0 + i * lh + 30, 26, "rgba(240,246,255,0.92)", "left", 700);
    }
    var cx = (x0 + x1) / 2;
    var depth = opt.depth !== undefined ? opt.depth : ease(seg(p, 0.05, 0.9));
    var tipY = lerp(y0 + 10, y1 - 26, depth);
    // 井壁（流动合拢：下部井壁向内挤压）
    var squeeze = opt.squeeze || 0;
    ctx.fillStyle = "rgba(10,22,38," + (opt.shaftAlpha === undefined ? 0.5 : opt.shaftAlpha) + ")";
    ctx.beginPath();
    ctx.moveTo(cx - 26, y0); ctx.lineTo(cx + 26, y0);
    ctx.lineTo(cx + 26 - squeeze * 20, y1); ctx.lineTo(cx - 26 + squeeze * 20, y1);
    ctx.closePath(); ctx.fill();
    // 钻杆（rodAlpha<1 时淡出避让大字，如落锤镜）
    ctx.save(); ctx.globalAlpha = opt.rodAlpha === undefined ? 1 : opt.rodAlpha;
    line(cx, y0 - 70, cx, tipY, C.gold, 7);
    ctx.fillStyle = C.gold; ctx.beginPath();
    ctx.moveTo(cx - 18, tipY); ctx.lineTo(cx + 18, tipY); ctx.lineTo(cx, tipY + 34);
    ctx.closePath(); ctx.fill(); ctx.restore();
    // 深度刻度
    // 信息只出现一次：计数器终值不再在刻度重复标注
    var marks = (opt.marks || [7000, 9583, 12262]).filter(function (m) { return m !== cfg.countTo; });
    marks.forEach(function (m) {
      var my = y0 + (m / 15000) * (y1 - y0);
      if (my > y1 - 8) return;
      line(x1 - 130, my, x1, my, "rgba(255,184,0,0.55)", 2, [7, 6]);
      text(fmt(m) + "m", x1, my - 24, 26, "rgba(255,184,0,0.9)", "right", 700);
    });
    return { cx: cx, tipY: tipY, x0: x0, x1: x1, y0: y0, y1: y1 };
  }

  function bigText(p, str, y, size, color, withPanel) {
    var a = ease(seg(p, 0.04, 0.2));
    var lines = str.split("\n");
    if (withPanel) {
      var mw = 0;
      lines.forEach(function (ln) { mw = Math.max(mw, textW(ln, size, 900)); });
      var pw = Math.min(mw + 110, SAFE.x1 - SAFE.x0);
      var ph = lines.length * size * 1.25 + 70;
      panel((SAFE.x0 + SAFE.x1) / 2, y + (lines.length - 1) * size * 1.25 / 2, pw, ph, a);
    }
    ctx.save(); ctx.globalAlpha = a; ctx.shadowColor = "rgba(0,0,0,0.85)"; ctx.shadowBlur = 10;
    lines.forEach(function (ln, i) {
      text(ln, (SAFE.x0 + SAFE.x1) / 2, y + i * size * 1.25, size, color || C.ink, "center", 900);
    });
    ctx.restore();
  }

  function counter(p, y) {
    var v = (cfg.countTo || 0) * ease(seg(p, 0.08, 0.85));
    var rodX = (SAFE.x0 + SAFE.x1) / 2;
    var size = LAND ? 150 : 168;
    // 数字与钻杆箭头分离：计数面板整体左移，右缘避开中轴钻杆；背板半透明
    var numW = textW(fmt(cfg.countTo || 0), size, 900);
    var unitW = cfg.unit ? textW(cfg.unit, 52, 700) + 24 : 0;
    var pw = Math.min(numW + unitW + 110, SAFE.x1 - SAFE.x0);
    var cx = LAND ? rodX - pw / 2 - 50 : rodX;
    var box = panel(cx, y + 10, pw, size + 76);
    var numCx = box.x + box.w / 2 - unitW / 2;
    ctx.save(); ctx.shadowColor = "rgba(0,0,0,0.7)"; ctx.shadowBlur = 6;
    text(fmt(v), numCx, y, size, C.gold, "center", 900);
    if (cfg.unit) text(cfg.unit, numCx + textW(fmt(v), size, 900) / 2 + 24, y + 42, 52, C.muted, "left", 700);
    ctx.restore();
  }

  function rig(cx, groundY, s, lit) {
    ctx.strokeStyle = lit ? C.ink : C.soft; ctx.lineWidth = 6;
    ctx.beginPath();
    ctx.moveTo(cx - 90 * s, groundY); ctx.lineTo(cx, groundY - 300 * s); ctx.lineTo(cx + 90 * s, groundY);
    ctx.moveTo(cx - 58 * s, groundY - 110 * s); ctx.lineTo(cx + 58 * s, groundY - 110 * s);
    ctx.moveTo(cx - 32 * s, groundY - 205 * s); ctx.lineTo(cx + 32 * s, groundY - 205 * s);
    ctx.moveTo(cx - 90 * s, groundY); ctx.lineTo(cx + 58 * s, groundY - 110 * s);
    ctx.moveTo(cx + 90 * s, groundY); ctx.lineTo(cx - 58 * s, groundY - 110 * s);
    ctx.stroke();
    line(cx - 150 * s, groundY, cx + 150 * s, groundY, C.rule, 4);
    if (lit) { ctx.fillStyle = C.red; ctx.beginPath(); ctx.arc(cx, groundY - 312 * s, 9, 0, 7); ctx.fill(); }
  }

  function mapView(p, t, withRig) {
    var x0 = SAFE.x0, x1 = SAFE.x1, y0 = SAFE.y0 + 200, y1 = SAFE.y1 - 60;
    // 示意海岸线（程序化多边形，非真实地图瓦片）
    ctx.fillStyle = "#1D3A5C"; ctx.strokeStyle = "rgba(56,189,248,0.6)"; ctx.lineWidth = 3;
    ctx.beginPath();
    var pts = [[0.05,0.55],[0.16,0.38],[0.30,0.42],[0.38,0.26],[0.52,0.30],[0.60,0.16],
               [0.74,0.20],[0.82,0.34],[0.95,0.30],[0.97,0.62],[0.84,0.78],[0.62,0.72],
               [0.45,0.86],[0.24,0.80],[0.08,0.72]];
    pts.forEach(function (pt, i) {
      var x = lerp(x0, x1, pt[0]), y = lerp(y0, y1, pt[1]);
      if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
    });
    ctx.closePath(); ctx.fill(); ctx.stroke();
    text("巴伦支海", lerp(x0, x1, 0.5), lerp(y0, y1, 0.08), 30, "rgba(56,189,248,0.8)", "center", 600);
    text("科拉半岛（示意）", lerp(x0, x1, 0.62), lerp(y0, y1, 0.55), 30, C.muted, "center", 600);
    // 北极圈弧线
    ctx.strokeStyle = "rgba(0,229,168,0.5)"; ctx.setLineDash([10, 8]); ctx.lineWidth = 2.5;
    ctx.beginPath(); ctx.arc((x0 + x1) / 2, y1 + (y1 - y0) * 0.9, (y1 - y0) * 1.25, Math.PI * 1.18, Math.PI * 1.82);
    ctx.stroke(); ctx.setLineDash([]);
    text("北极圈", x0 + 70, lerp(y0, y1, 0.2), 28, "rgba(0,229,168,0.9)", "left", 600);
    // 坐标锚点脉冲
    var ax = lerp(x0, x1, 0.60), ay = lerp(y0, y1, 0.38);
    var zoom = ease(seg(p, 0, 0.7));
    for (var i = 0; i < 3; i++) {
      var rr = ((t * 0.5 + i / 3) % 1) * 130;
      ctx.strokeStyle = "rgba(255,59,48," + (0.75 * (1 - rr / 130)) + ")"; ctx.lineWidth = 3;
      ctx.beginPath(); ctx.arc(ax, ay, 14 + rr, 0, 7); ctx.stroke();
    }
    ctx.fillStyle = C.red; ctx.beginPath(); ctx.arc(ax, ay, 13, 0, 7); ctx.fill();
    ctx.strokeStyle = "#fff"; ctx.lineWidth = 3; ctx.stroke();
    // 十字准星随推近收拢
    var cr = lerp(260, 90, zoom);
    line(ax - cr, ay, ax - 30, ay, C.gold, 3); line(ax + 30, ay, ax + cr, ay, C.gold, 3);
    line(ax, ay - cr, ax, ay - 30, C.gold, 3); line(ax, ay + 30, ax, ay + cr, C.gold, 3);
    if (withRig) rig(ax, ay + 190, 0.62 * ease(seg(p, 0.35, 0.8)) + 0.001, true);
  }

  function curve(p, opt) {
    opt = opt || {};
    var x0 = SAFE.x0 + 90, x1 = SAFE.x1 - 40, y0 = SAFE.y0 + 300, y1 = SAFE.y1 - 170;
    panel((x0 + x1) / 2, (y0 + y1) / 2 + 10, x1 - x0 + 170, y1 - y0 + 150); // 曲线入数据面板区，地图在面板外透出
    line(x0, y0, x0, y1, C.rule, 3); line(x0, y1, x1, y1, C.rule, 3);
    text(opt.yLabel || "温度", x0 - 16, y0 - 36, 28, C.soft, "right", 600);
    text(opt.xLabel || "深度 →", x1, y1 + 44, 28, C.soft, "right", 600);
    function plot(fn, color, dash, upto) {
      ctx.strokeStyle = color; ctx.lineWidth = 5; ctx.setLineDash(dash || []);
      ctx.beginPath();
      var n = 80;
      for (var i = 0; i <= n * upto; i++) {
        var u = i / n, x = lerp(x0, x1, u), y = lerp(y1, y0, clamp(fn(u), 0, 1));
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.stroke(); ctx.setLineDash([]);
      return { x: lerp(x0, x1, upto), y: lerp(y1, y0, clamp(fn(upto), 0, 1)) };
    }
    var prog = ease(seg(p, 0.08, 0.88));
    if (opt.predict) plot(function (u) { return 0.12 + u * 0.42; }, C.soft, [12, 10], 1);
    var end = plot(opt.fn || function (u) { return 0.1 + Math.pow(u, 1.7) * 0.82; },
                   opt.color || C.red, null, prog);
    ctx.fillStyle = opt.color || C.red; ctx.beginPath(); ctx.arc(end.x, end.y, 12, 0, 7); ctx.fill();
    if (opt.endLabel && prog > 0.75)
      text(opt.endLabel, clamp(end.x - 30, x0, x1 - 190), end.y - 52, 44, opt.color || C.red, "center", 900);
    if (opt.predict) text("预测", x1 - 60, lerp(y1, y0, 0.62), 30, C.soft, "center", 600);
    return end;
  }

  function bars(p, items) {
    var x0 = SAFE.x0 + 60, x1 = SAFE.x1 - 60, base = SAFE.y1 - 160, top = SAFE.y0 + 330;
    panel((x0 + x1) / 2, (top + base) / 2 + 20, x1 - x0 + 80, base - top + 190);
    var bw = (x1 - x0) / items.length;
    items.forEach(function (it, i) {
      var h = (base - top) * it.v * ease(seg(p, 0.1 + i * 0.12, 0.75 + i * 0.12));
      var x = x0 + i * bw + bw * 0.18;
      rect(x, base - h, bw * 0.64, h, alphaHex(it.color, 0.78));
      text(it.label, x + bw * 0.32, base + 46, 32, C.muted, "center", 700);
      text(it.value, x + bw * 0.32, base - h - 42, 44, it.color, "center", 900);
    });
    line(x0 - 30, base, x1 + 30, base, C.rule, 3);
  }

  var DRAW = {
    crack: function (p, t) {
      bg(p, t, true);
      var cx = W / 2, zoom = 1 + ease(seg(p, 0, 0.75)) * 0.55;
      ctx.save(); ctx.translate(cx, H * 0.42); ctx.scale(zoom, zoom); ctx.translate(-cx, -H * 0.42);
      // 暗红裂缝
      ctx.strokeStyle = C.red; ctx.lineWidth = 10; ctx.shadowColor = C.red; ctx.shadowBlur = 46;
      ctx.beginPath();
      var y = H * 0.16;
      ctx.moveTo(cx, y);
      for (var i = 1; i <= 9; i++) {
        y += H * 0.055;
        ctx.lineTo(cx + Math.sin(i * 2.4) * 66 * (i / 9), y);
      }
      ctx.stroke(); ctx.shadowBlur = 0;
      ctx.fillStyle = "rgba(0,0,0,0.55)"; ctx.beginPath(); ctx.ellipse(cx, H * 0.42, 120, 210, 0, 0, 7); ctx.fill();
      ctx.strokeStyle = "rgba(255,59,48,0.85)"; ctx.lineWidth = 5; ctx.stroke();
      ctx.restore();
      bigText(p, cfg.big, H * 0.20, LAND ? 120 : 132, C.ink);
    },
    negation: function (p, t) {
      bg(p, t, false);
      // 裂缝变地质线框，红光熄灭
      var cx = W / 2, fade = 1 - seg(p, 0, 0.45);
      ctx.strokeStyle = "rgba(255,59,48," + (0.85 * fade) + ")"; ctx.lineWidth = 8;
      ctx.beginPath(); ctx.moveTo(cx, H * 0.18);
      for (var i = 1; i <= 8; i++) ctx.lineTo(cx + Math.sin(i * 2.4) * 50, H * 0.18 + i * H * 0.05);
      ctx.stroke();
      ctx.strokeStyle = "rgba(56,189,248,0.55)"; ctx.lineWidth = 3;
      for (var j = 0; j < 5; j++) {
        var yy = H * (0.30 + j * 0.09);
        line(SAFE.x0, yy, SAFE.x1, yy + Math.sin(j * 2 + t) * 8, "rgba(56,189,248,0.35)", 2.5);
      }
      bigText(p, cfg.big, H * 0.24, LAND ? 150 : 170, C.cyan);
    },
    dive: function (p, t) { bg(p, t); header(p); profile(p, t, { depth: ease(seg(p, 0.05, 0.92)) * 0.88 }); counter(p, SAFE.y0 + 300); },
    flow: function (p, t) {
      bg(p, t); header(p);
      profile(p, t, { depth: 0.88, squeeze: ease(seg(p, 0.25, 0.9)) });
      bigText(p, cfg.big, SAFE.y1 - 96, LAND ? 64 : 72, C.gold);
    },
    map: function (p, t) { bg(p, t); if (IS_MAP) mapOverlay(p, t, false); else mapView(p, t, false); header(p); },
    map_rig: function (p, t) { bg(p, t); if (IS_MAP) mapOverlay(p, t, true); else mapView(p, t, true); header(p); },
    rig: function (p, t) {
      bg(p, t); header(p);
      var gy = SAFE.y1 - 240;
      rig((SAFE.x0 + SAFE.x1) / 2, gy, LAND ? 1.15 : 1.35, true);
      // 钻头特写圈 + 对勾
      var cx = (SAFE.x0 + SAFE.x1) / 2;
      ctx.strokeStyle = C.cyan; ctx.lineWidth = 5;
      ctx.beginPath(); ctx.arc(cx + 250, gy - 120, 86, 0, 7); ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(cx + 208, gy - 118); ctx.lineTo(cx + 240, gy - 84); ctx.lineTo(cx + 298, gy - 160);
      ctx.stroke();
      text("钻头完好", cx + 250, gy + 26, 34, C.cyan, "center", 800);
      profile(p, t, { depth: 0.35, labels: false });
    },
    strata_curve: function (p, t) {
      bg(p, t); header(p);
      curve(p, { predict: true, endLabel: "实测", fn: function (u) { return 0.1 + Math.pow(u, 1.8) * 0.85; } });
    },
    scale: function (p, t) {
      bg(p, t); header(p);
      profile(p, t, { depth: (7000 / 15000) * ease(seg(p, 0.1, 0.85)), marks: [7000, 15000] });
      counter(p, SAFE.y0 + 300);
    },
    rig_upgrade: function (p, t) {
      bg(p, t); header(p);
      profile(p, t, { depth: ease(seg(p, 0.35, 0.95)), marks: [7000, 15000] });
      counter(p, SAFE.y0 + 300);
      var s = lerp(0.7, 1.05, ease(seg(p, 0, 0.4)));
      rig(SAFE.x0 + 170, SAFE.y0 + 560, s, true);
    },
    crust: function (p, t) {
      bg(p, t); header(p);
      profile(p, t, { depth: 0.55, marks: [7000, 12262],
        layers: [["#1D3A5C","沉积层"],["#274A73","花岗岩"],["#2F5A8A","花岗岩"],["#453A6E","大陆地壳下部"],["#17414F","地壳底界（未钻穿）"]] });
    },
    strata_predict: function (p, t) {
      bg(p, t); header(p);
      var r = profile(p, t, { depth: ease(seg(p, 0.05, 0.9)) * 0.62, marks: [7000],
        layers: [["#1D3A5C","沉积层"],["#274A73","花岗岩"],["#2F5A8A","花岗岩"],["#5C4426","玄武岩？（预测）"],["#453A6E","深部"]] });
      var my = r.y0 + (7000 / 15000) * (r.y1 - r.y0);
      line(r.x0, my, r.x1, my, C.gold, 4, [14, 10]);
      text("7,000m 分界（预测）", r.x1, my - 34, 32, C.gold, "right", 800);
    },
    strata_cross: function (p, t) {
      bg(p, t); header(p);
      var r = profile(p, t, { depth: 0.72, marks: [7000],
        layers: [["#1D3A5C","沉积层"],["#274A73","花岗岩"],["#2F5A8A","花岗岩"],["#2F5A8A","还是花岗岩"],["#453A6E","花岗岩"]] });
      var a = ease(seg(p, 0.45, 0.7));
      if (a > 0) {
        ctx.save(); ctx.globalAlpha = a;
        var cx = (r.x0 + r.x1) / 2, cy = lerp(r.y0, r.y1, 0.66), s = 120;
        ctx.strokeStyle = C.red; ctx.lineWidth = 16; ctx.lineCap = "round";
        ctx.beginPath();
        ctx.moveTo(cx - s, cy - s); ctx.lineTo(cx + s, cy + s);
        ctx.moveTo(cx + s, cy - s); ctx.lineTo(cx - s, cy + s);
        ctx.stroke(); ctx.restore();
      }
      bigText(p, cfg.big, SAFE.y1 - 90, LAND ? 66 : 76, C.red);
    },
    lattice: function (p, t) {
      bg(p, t); header(p);
      var x0 = SAFE.x0 + 40, x1 = SAFE.x1 - 40, y0 = SAFE.y0 + 280, y1 = SAFE.y1 - 120;
      var comp = ease(seg(p, 0.1, 0.85));
      for (var i = 0; i <= 8; i++) for (var j = 0; j <= 6; j++) {
        var x = lerp(x0, x1, i / 8), y = lerp(y0, y1, j / 6);
        var dx = Math.sin(j * 1.7 + t * 1.4) * 26 * comp, dy = Math.cos(i * 1.5 + t) * 18 * comp;
        ctx.fillStyle = i % 2 ? C.blue : C.gold;
        ctx.beginPath(); ctx.arc(x + dx, y + dy, 13, 0, 7); ctx.fill();
        if (i < 8) line(x + dx, y + dy, lerp(x0, x1, (i + 1) / 8) + Math.sin(j * 1.7 + t * 1.4) * 26 * comp,
                        y + Math.cos((i + 1) * 1.5 + t) * 18 * comp, "rgba(248,250,252,0.25)", 2.5);
      }
      text("高压 → 晶格形变", (x0 + x1) / 2, y1 + 70, 38, C.muted, "center", 800);
    },
    fossil: function (p, t) {
      bg(p, t); header(p);
      var r = profile(p, t, { depth: 0.42, marks: [6000, 12262] });
      var fy = r.y0 + (6000 / 15000) * (r.y1 - r.y0);
      var fx = r.cx + 230, a = ease(seg(p, 0.3, 0.65));
      ctx.save(); ctx.globalAlpha = a;
      ctx.strokeStyle = C.cyan; ctx.lineWidth = 6; ctx.beginPath();
      for (var i = 0; i <= 90; i++) {
        var th = i / 90 * Math.PI * 5.2, rr = 8 + i * 1.15;
        var x = fx + Math.cos(th) * rr, y = fy + Math.sin(th) * rr;
        if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
      }
      ctx.stroke();
      text("微体化石", fx, fy + 150, 34, C.cyan, "center", 800);
      ctx.restore();
    },
    mud: function (p, t) {
      bg(p, t); header(p);
      var cx = (SAFE.x0 + SAFE.x1) / 2, gy = SAFE.y1 - 330;
      rig(cx, gy, 1.0, true);
      // 井口泥浆池 + 气泡
      ctx.fillStyle = "#5C4426";
      ctx.beginPath(); ctx.ellipse(cx, gy + 60, 300, 66, 0, 0, 7); ctx.fill();
      ctx.strokeStyle = C.gold; ctx.lineWidth = 3; ctx.stroke();
      for (var i = 0; i < 26; i++) {
        var bx = cx + (rnd(i * 3 + 1) - 0.5) * 520;
        var ph = (t * (0.25 + rnd(i) * 0.3) + rnd(i * 7)) % 1;
        var by = gy + 60 - ph * 190;
        ctx.strokeStyle = "rgba(255,184,0," + (0.9 * (1 - ph)) + ")"; ctx.lineWidth = 3;
        ctx.beginPath(); ctx.arc(bx, by, 7 + rnd(i * 5) * 15 * ph, 0, 7); ctx.stroke();
      }
      text("H₂", cx + 330, gy - 130, 58, C.cyan, "center", 900);
      text("沸腾的泥浆", cx, gy + 190, 40, C.gold, "center", 800);
    },
    temp_curve: function (p, t) {
      bg(p, t); header(p);
      curve(p, { endLabel: "失控 ↑", fn: function (u) { return 0.08 + Math.pow(u, 2.1) * 0.88; } });
    },
    cost: function (p, t) {
      bg(p, t); header(p);
      var items = [];
      for (var i = 0; i < 6; i++)
        items.push({ label: (i + 1) + "km", value: "¥".repeat(1), v: 0.22 + i * 0.15, color: i > 3 ? C.red : C.gold });
      bars(p, items);
      bigText(p, cfg.big, SAFE.y0 + 260, LAND ? 62 : 70, C.gold);
    },
    stairs1: function (p, t) {
      bg(p, t); header(p);
      profile(p, t, { depth: (9583 / 15000) * ease(seg(p, 0.05, 0.85)), marks: [9583, 12262] });
      counter(p, SAFE.y0 + 300);
      text("★ 世界第一", (SAFE.x0 + SAFE.x1) / 2, SAFE.y1 - 90, 52, C.gold, "center", 900);
    },
    stairs2: function (p, t) {
      bg(p, t); header(p);
      profile(p, t, { depth: (12262 / 15000) * ease(seg(p, 0.05, 0.8)), marks: [9583, 12262] });
      counter(p, SAFE.y0 + 300);
      if (p > 0.8) text("垂深纪录 · 至今无人能破", (SAFE.x0 + SAFE.x1) / 2, SAFE.y1 - 90, 46, C.cyan, "center", 900);
    },
    dual_curve: function (p, t) {
      bg(p, t); header(p);
      // 180℃ 只出现一次（大字），曲线端点不再重复标注；11,882 只在副题出现一次
      curve(p, { predict: true, xLabel: "深度 →",
                 fn: function (u) { return 0.1 + Math.pow(u, 1.9) * 0.86; } });
      bigText(p, cfg.big, SAFE.y0 + 365, LAND ? 96 : 110, C.red);
    },
    compare_bars: function (p, t) {
      bg(p, t); header(p);
      bars(p, [
        { label: "科拉 11,882m", value: "180℃", v: 0.62, color: C.blue },
        { label: "德国 KTB 9,101m", value: ">260℃", v: 0.95, color: C.red }
      ]);
      text("更浅，却更热", (SAFE.x0 + SAFE.x1) / 2, SAFE.y0 + 270, 48, C.ink, "center", 900);
    },
    gradient: function (p, t) {
      bg(p, t); header(p);
      var x0 = SAFE.x0 + 90, x1 = SAFE.x1 - 40, y0 = SAFE.y0 + 320, y1 = SAFE.y1 - 170;
      panel((x0 + x1) / 2, (y0 + y1) / 2 + 10, x1 - x0 + 170, y1 - y0 + 150); // 梯度曲线同入数据面板区
      line(x0, y0, x0, y1, C.rule, 3); line(x0, y1, x1, y1, C.rule, 3);
      text("温度", x0 - 16, y0 - 36, 28, C.soft, "right", 600);
      text("深度 →", x1, y1 + 44, 28, C.soft, "right", 600);
      var prog = ease(seg(p, 0.08, 0.85));
      line(x0, y1, lerp(x0, x1, prog), lerp(y1, y0 + (y1 - y0) * 0.45, prog), C.blue, 6);
      line(x0, y1, lerp(x0, x1, prog * 0.72), lerp(y1, y0, prog), C.red, 6);
      text("科拉：缓", x1 - 120, y0 + (y1 - y0) * 0.42, 36, C.blue, "center", 800);
      text("KTB：陡", lerp(x0, x1, 0.62), y0 + 60, 36, C.red, "center", 800);
    },
    flow_close: function (p, t) {
      bg(p, t); header(p);
      profile(p, t, { depth: 0.86, squeeze: ease(seg(p, 0.15, 0.85)) });
      text("刚钻开的井壁，瞬间合拢", (SAFE.x0 + SAFE.x1) / 2, SAFE.y1 - 90, 44, C.gold, "center", 900);
    },
    break: function (p, t) {
      bg(p, t); header(p);
      var r = profile(p, t, { depth: 0.8, marks: [5000, 12262] });
      // 两次断点闪红（每次 ≤0.2s 等效进度窗，防光敏）
      [[0.32, "1984"], [0.68, "1990"]].forEach(function (ev, i) {
        var local = seg(p, ev[0], ev[0] + 0.3);
        if (local <= 0) return;
        var by = lerp(r.y0, r.y1, 0.38 + i * 0.3);
        var flash = p > ev[0] && p < ev[0] + 0.035;
        ctx.strokeStyle = flash ? "#FFFFFF" : C.red; ctx.lineWidth = 9; ctx.lineCap = "round";
        ctx.beginPath();
        ctx.moveTo(r.cx - 46, by - 30); ctx.lineTo(r.cx - 8, by + 6); ctx.lineTo(r.cx + 14, by - 14);
        ctx.lineTo(r.cx + 50, by + 34); ctx.stroke();
        text(ev[1] + " 断钻", r.cx + 210, by, 40, C.red, "left", 900);
      });
    },
    peak: function (p, t) {
      bg(p, t);
      // 落锤镜钻杆随大字入场淡出至 0.12，避让文字区
      profile(p, t, { depth: 0.88, squeeze: 0.55, labels: false, marks: [], shaftAlpha: 0.12, rodAlpha: 1 - 0.88 * ease(seg(p, 0.04, 0.25)) });
      // 落锤大字 + 末段静止留白（动画在 p>0.82 后冻结）
      var fp = Math.min(p, 0.82);
      bigText(fp, cfg.big, LAND ? H * 0.30 : H * 0.26, LAND ? 88 : 84, C.ink, true);
      var w = 340 * ease(seg(fp, 0.3, 0.6));
      rect((W - w) / 2, (LAND ? H * 0.30 : H * 0.26) + 190, w, 6, C.gold);
    },
    seal: function (p, t) {
      bg(p, t); header(p);
      var cx = (SAFE.x0 + SAFE.x1) / 2, gy = SAFE.y1 - 420;
      var lit = p < 0.45;
      rig(cx, gy, 1.15, lit);
      // 封存盖板合拢（普通盖板，不做焊死特写）
      var close = ease(seg(p, 0.5, 0.9));
      rect(cx - 190 * close, gy + 46, 380 * close, 26, "#2F5A8A", C.soft);
      // 双节点时间轴
      var ty = SAFE.y1 - 150, x0 = SAFE.x0 + 60, x1 = SAFE.x1 - 60;
      line(x0, ty, x1, ty, C.rule, 4);
      [["1992 高温停工", 0.18], ["1994.08 停钻封存", 0.82]].forEach(function (ev) {
        var x = lerp(x0, x1, ev[1]);
        ctx.fillStyle = C.gold; ctx.beginPath(); ctx.arc(x, ty, 13, 0, 7); ctx.fill();
        text(ev[0], x, ty + 56, 34, C.muted, "center", 800);
      });
    },
    horizontal: function (p, t) {
      bg(p, t); header(p);
      var x0 = SAFE.x0 + 40, x1 = SAFE.x1 - 40, y0 = SAFE.y0 + 330, y1 = SAFE.y1 - 140;
      // 科拉垂线
      var kx = x0 + 130;
      line(kx, y0, kx, y1, C.cyan, 8);
      text("科拉垂深", kx, y0 - 44, 34, C.cyan, "center", 800);
      text("12,262m", kx, y1 + 52, 38, C.cyan, "center", 900);
      // 卡塔尔水平轨迹
      var prog = ease(seg(p, 0.1, 0.9));
      ctx.strokeStyle = C.gold; ctx.lineWidth = 8; ctx.beginPath();
      var hx = x0 + 330, hy = y0 + (y1 - y0) * (1387 / 12262);
      ctx.moveTo(hx, y0); ctx.lineTo(hx, hy);
      ctx.quadraticCurveTo(hx + 60, hy + 40, lerp(hx, x1, prog), hy + 40);
      ctx.stroke();
      text("卡塔尔水平井 总长 12,289m", (hx + x1) / 2, hy - 56, 38, C.gold, "center", 900);
      text("垂深只有 1,387m", (hx + x1) / 2, hy + 116, 36, C.muted, "center", 800);
      line(x0, y0, x1, y0, C.rule, 3);
      text("地表", x1, y0 - 36, 28, C.soft, "right", 600);
    },
    vertical_record: function (p, t) {
      bg(p, t); header(p);
      profile(p, t, { depth: 12262 / 15000, marks: [12262] });
      bigText(p, cfg.big, SAFE.y0 + 300, LAND ? 76 : 80, C.cyan);
    },
    earth_arc: function (p, t) {
      bg(p, t); header(p);
      var cx = (SAFE.x0 + SAFE.x1) / 2, cy = SAFE.y1 + (LAND ? 520 : 760);
      var R = LAND ? 900 : 1080;
      var zoom = lerp(1.25, 1.0, ease(seg(p, 0, 0.85)));
      ctx.save(); ctx.translate(cx, cy); ctx.scale(zoom, zoom); ctx.translate(-cx, -cy);
      // 地球弧面 + 地壳层
      ctx.fillStyle = "#1D3A5C"; ctx.beginPath(); ctx.arc(cx, cy, R, 0, 7); ctx.fill();
      ctx.strokeStyle = C.blue; ctx.lineWidth = 5; ctx.stroke();
      ctx.strokeStyle = "rgba(255,184,0,0.85)"; ctx.lineWidth = 26;
      ctx.beginPath(); ctx.arc(cx, cy, R - 30, Math.PI * 1.32, Math.PI * 1.68); ctx.stroke();
      // 钻孔（地壳三分之一高亮）
      var topY = cy - R;
      line(cx, topY - 60, cx, topY + 26, C.gold, 7);
      ctx.fillStyle = C.red; ctx.beginPath(); ctx.arc(cx, topY + 26, 11, 0, 7); ctx.fill();
      ctx.restore();
      text("地壳层（放大示意）", cx, SAFE.y1 - 210, 36, C.gold, "center", 800);
      text("12km ≈ 地壳 1/3 · < 地球半径 2‰", cx, SAFE.y1 - 140, 40, C.ink, "center", 900);
    },
    split_space: function (p, t) {
      bg(p, t); header(p);
      var midY = (SAFE.y0 + SAFE.y1) / 2 + 60;
      // 上：星空 + 探测器轨迹
      for (var i = 0; i < 90; i++) {
        var sx = SAFE.x0 + rnd(i * 3) * (SAFE.x1 - SAFE.x0);
        var sy = SAFE.y0 + 200 + rnd(i * 7) * (midY - SAFE.y0 - 260);
        ctx.fillStyle = "rgba(248,250,252," + (0.35 + rnd(i) * 0.6) + ")";
        ctx.beginPath(); ctx.arc(sx, sy, 2 + rnd(i * 11) * 2.5, 0, 7); ctx.fill();
      }
      var prog = ease(seg(p, 0.05, 0.9));
      var px = lerp(SAFE.x0 + 90, SAFE.x1 - 130, prog);
      var py = lerp(midY - 90, SAFE.y0 + 300, prog);
      ctx.strokeStyle = "rgba(56,189,248,0.6)"; ctx.lineWidth = 3; ctx.setLineDash([8, 8]);
      ctx.beginPath(); ctx.moveTo(SAFE.x0 + 90, midY - 90);
      ctx.quadraticCurveTo((SAFE.x0 + SAFE.x1) / 2, SAFE.y0 + 260, px, py); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = C.blue; ctx.beginPath(); ctx.arc(px, py, 13, 0, 7); ctx.fill();
      line(px - 52, py, px + 52, py, C.blue, 5);
      text("星际空间", SAFE.x1 - 110, SAFE.y0 + 250, 36, C.blue, "center", 800);
      line(SAFE.x0, midY, SAFE.x1, midY, C.rule, 3);
      // 下：钻杆
      var cx = (SAFE.x0 + SAFE.x1) / 2;
      rig(cx, midY + 210, 0.62, true);
      line(cx, midY + 210, cx, SAFE.y1 - 70, C.gold, 7);
      text("脚下几十公里岩石", cx, SAFE.y1 - 26, 38, C.gold, "center", 900);
    },
    choice: function (p, t) {
      bg(p, t); if (IS_MAP) mapOverlay(p, t, false); header(p);
      var cx = (SAFE.x0 + SAFE.x1) / 2;
      rig(cx, SAFE.y0 + 620, 0.95, true);
      line(cx, SAFE.y0 + 620, cx, SAFE.y1 - 330, C.gold, 7);
      var a = ease(seg(p, 0.18, 0.45));
      var cw = (SAFE.x1 - SAFE.x0 - 60) / 2, ch = LAND ? 200 : 240, cy = SAFE.y1 - ch - 30;
      ctx.save(); ctx.globalAlpha = a;
      rect(SAFE.x0, cy, cw, ch, "rgba(255,59,48,0.14)", C.red);
      text("A", SAFE.x0 + cw / 2, cy + 56, 44, C.red, "center", 900);
      text("继续砸钱往下钻", SAFE.x0 + cw / 2, cy + ch / 2 + 26, LAND ? 44 : 42, C.ink, "center", 900);
      rect(SAFE.x0 + cw + 60, cy, cw, ch, "rgba(0,229,168,0.12)", C.cyan);
      text("B", SAFE.x0 + cw + 60 + cw / 2, cy + 56, 44, C.cyan, "center", 900);
      text("及时封存止损", SAFE.x0 + cw + 60 + cw / 2, cy + ch / 2 + 26, LAND ? 44 : 42, C.ink, "center", 900);
      ctx.restore();
      // 结尾收黑：末 12% 渐黑（提问即收，无片尾预告）
      var black = seg(p, 0.88, 1.0);
      if (black > 0) { ctx.fillStyle = "rgba(10,22,38," + black + ")"; ctx.fillRect(0, 0, W, H); }
    }
  };

  var cfg0 = cfg, accent0 = accent;
  function draw(sec) {
    CUR_SEC = sec;
    try {
      if (cfg0.parts && cfg0.parts.length) {
        // 合并镜：parts 依次播放，各 part 用自己的 p/t/cfg（与原逐镜渲染等价）
        var acc = 0, part = cfg0.parts[cfg0.parts.length - 1], local = part.dur;
        for (var i = 0; i < cfg0.parts.length; i++) {
          if (sec < acc + cfg0.parts[i].dur || i === cfg0.parts.length - 1) {
            part = cfg0.parts[i]; local = clamp(sec - acc, 0, part.dur); break;
          }
          acc += cfg0.parts[i].dur;
        }
        cfg = part; accent = ACCENT[part.accent] || C.gold;
        (DRAW[part.type] || DRAW.flow)(clamp(local / part.dur, 0, 1), local);
        cfg = cfg0; accent = accent0;
      } else {
        var p = clamp(sec / LEN, 0, 1);
        (DRAW[cfg.type] || DRAW.flow)(p, sec);
      }
      window.__ERR__ = "";
    } catch (e) {
      window.__ERR__ = String(e && e.stack || e);
    }
  }
  // 快照仿射后逐帧不等瓦片（照 ep10：__WAIT_TILES__ 空操作）
  window.__WAIT_TILES__ = function () { return Promise.resolve(true); };
  window.__SEEK__ = function (sec) { draw(sec); return Promise.resolve(true); };
  draw(0);
  if (HAS_MAP) {
    buildSnaps().then(function () { draw(0); window.__READY__ = true; });
    setTimeout(function () { window.__READY__ = true; }, 60000); // 瓦片超时兜底不挂死
  } else window.__READY__ = true;
})();
