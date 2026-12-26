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
  var IS_ARAL = (cfg.type || "").indexOf("aral_") === 0;
  var IS_KOLA_S2 = (cfg.type || "").indexOf("kola_s2_") === 0;
  var HAS_MAP = typeof maplibregl !== "undefined"; // 全程地图底图：所有镜都建快照
  var IS_MAP = (!!MAP_TYPES[cfg.type] || IS_ARAL || IS_KOLA_S2) && HAS_MAP;
  var GT0 = parseFloat(qs.get("t0") || "0") || 0; // 全局时间偏移：非地图镜相机按全片时间连续漂移，跨镜不跳
  var CUR_SEC = 0; // 当前镜内秒（draw 写入；合并镜 part 切换时底图相机不跳）
  var KOLA = [30.64, 69.38];
  var KOLA_SITE = [30.6086, 69.3961]; // 真实科拉 SG-3 钻井场精确坐标（Esri World Imagery）
  var MS = W / 1080;
  var SNAP_W = Math.round(W * ((IS_ARAL || IS_KOLA_S2) ? 1.65 : 1.5)), SNAP_H = Math.round(H * ((IS_ARAL || IS_KOLA_S2) ? 1.65 : 1.5));
  var BASE_EFF = (W / SNAP_W) * ((IS_ARAL || IS_KOLA_S2) ? 1.42 : 1.24);
  var ZOOM_COMP = Math.log2(1 / BASE_EFF);
  var snaps = [], snapMinZ = 0, curSnap = null, curEff = 1, curTx = 0, curTy = 0;
  var snapReady = false;
  window.__SNAP_INFO__ = "";

  function easeOutCubic(t) { var k = 1 - clamp(t, 0, 1); return 1 - k * k * k; }

  function kolaS2CamAt(type, p) {
    // 第二季镜头四动作（拉远交代 / 推近看细节 / 沿路线平移跟随 / 正俯视特写）：
    // 正射真北(pitch=0,bearing=0)，每镜至多一次单调缓动，72% 处到位停住让观众看清，禁反复缩放进出。
    // 1-1 尾帧与 1-2 首帧严格无缝衔接 (c1,z1 === c0,z0)。
    var S2_CAMS = {
      kola_s2_hook:           { c0: [30.6086, 69.3950], c1: [30.6092, 69.3946], z0: 14.85, z1: 14.15, settle: 0.72 }, // 镜1 正俯视特写
      kola_s2_locate:         { c0: [30.6092, 69.3946], c1: [33.2000, 68.4500], z0: 14.15, z1: 6.45,  settle: 0.78 }, // 镜2 拉远交代
      kola_s2_spud_1970:      { c0: [33.2000, 68.4500], c1: [30.6086, 69.3961], z0: 6.45,  z1: 12.60, settle: 0.72 }, // 镜3 推近看细节
      kola_s2_target_15k:     { c0: [30.6086, 69.3961], c1: [30.6086, 69.3650], z0: 12.60, z1: 12.40, settle: 0.76 }, // 镜4 沿路线平移跟随
      kola_s2_basalt_falsify: { c0: [30.6086, 69.3650], c1: [30.6086, 69.3350], z0: 12.40, z1: 12.15, settle: 0.75 }, // 镜5 沿路线平移跟随
      kola_s2_fossil_6km:     { c0: [30.6086, 69.3350], c1: [30.6086, 69.3420], z0: 12.15, z1: 12.65, settle: 0.70 }, // 镜6 推近看细节
      kola_s2_boiling_mud:    { c0: [30.6086, 69.3961], c1: [30.6090, 69.3961], z0: 14.15, z1: 14.35, settle: 0.68 }, // 镜7 正俯视特写
      kola_s2_record_1979:    { c0: [30.6086, 69.3961], c1: [30.6086, 69.3480], z0: 12.30, z1: 11.95, settle: 0.76 }, // 镜8 沿路线平移跟随
      kola_s2_record_12262:   { c0: [30.6086, 69.3480], c1: [30.6086, 69.3420], z0: 11.95, z1: 12.45, settle: 0.66 }, // 镜9 推近看细节（到位停住落锤）
      kola_s2_heat_180c:      { c0: [30.6086, 69.3420], c1: [30.6086, 69.3400], z0: 12.45, z1: 12.85, settle: 0.70 }, // 镜10 推近看细节
      kola_s2_germany_ktb:    { c0: [24.2000, 63.0000], c1: [21.5000, 60.4000], z0: 4.10,  z1: 3.55,  settle: 0.72 }, // 镜11 拉远交代（欧洲尺度双点同框）
      kola_s2_plastic_rock:   { c0: [30.6086, 69.3961], c1: [30.6086, 69.3955], z0: 13.70, z1: 14.15, settle: 0.70 }, // 镜12 正俯视特写
      kola_s2_pipe_break:     { c0: [30.6086, 69.3400], c1: [30.6086, 69.3760], z0: 12.50, z1: 12.20, settle: 0.74 }, // 镜13 沿路线平移跟随
      kola_s2_gold_cyan:      { c0: [30.6086, 69.3961], c1: [30.6200, 69.3800], z0: 12.10, z1: 10.95, settle: 0.72 }, // 镜14 拉远交代（全剖面金青线）
      kola_s2_qatar_compare:  { c0: [30.6200, 69.3800], c1: [30.6600, 69.3600], z0: 10.95, z1: 10.25, settle: 0.72 }, // 镜15 拉远交代
      kola_s2_crust_third:    { c0: [30.6600, 69.3600], c1: [31.4000, 69.1000], z0: 10.25, z1: 8.60,  settle: 0.72 }, // 镜16 拉远交代
      kola_s2_geothermal:     { c0: [30.6400, 69.3800], c1: [30.6086, 69.3961], z0: 12.10, z1: 13.45, settle: 0.72 }, // 镜17 推近看细节
      kola_s2_closing_loop:   { c0: [30.6086, 69.3961], c1: [30.6180, 69.3860], z0: 12.60, z1: 11.45, settle: 0.70 }  // 镜18 拉远交代（闭环帧）
    };
    var s = S2_CAMS[type] || S2_CAMS.kola_s2_hook;
    var u = easeOutCubic(clamp(p / (s.settle || 0.72), 0, 1));
    return {
      center: [lerp(s.c0[0], s.c1[0], u), lerp(s.c0[1], s.c1[1], u)],
      zoom: lerp(s.z0, s.z1, u),
      pitch: 0,
      bearing: 0
    };
  }

  function aralCamAt(type, u) {
    // 统一推演链连续运镜（返工硬改1）：正射零俯仰(pitch=0,bearing=0)，前后镜(c0,z0)===(上镜c1,z1)无缝衔接，
    // 每镜至多一次恒定缓入缓出微幅推进/平移(|Δz|<=0.30)，彻底消除逐镜重置相机与反复放大缩小。
    // 仅保留有明确叙事推拉/扩张意义的运镜（2-2拉远看两河灌区、2-3推回湖盆、5-1推进聚焦大坝、5-3拉远看南北全景）；
    // 其余所有展示/数据/对比/结尾镜头完全锁定静止(c0===c1,z0===z1)，杜绝无意义晃动感！
    var ARAL_CAMS = {
      aral_ship_hook:           { c0: [59.30, 44.35], c1: [59.30, 44.35], z0: 6.85, z1: 6.85 },
      aral_recede_bill:         { c0: [59.75, 44.85], c1: [59.75, 44.85], z0: 6.60, z1: 6.60 },
      aral_north_tease:         { c0: [60.05, 45.35], c1: [60.05, 45.35], z0: 6.55, z1: 6.55 },
      aral_flyin_origin:        { c0: [60.10, 45.10], c1: [60.10, 45.10], z0: 6.32, z1: 6.32 },
      aral_river_divert:        { c0: [60.10, 45.10], c1: [62.10, 43.45], z0: 6.32, z1: 5.32 },
      aral_ledger_blindspot:    { c0: [62.10, 43.45], c1: [60.15, 44.95], z0: 5.32, z1: 6.35 },
      aral_split_1987:          { c0: [60.10, 45.15], c1: [60.10, 45.15], z0: 6.48, z1: 6.48 },
      aral_collapse_curve:      { c0: [60.20, 45.12], c1: [60.20, 45.12], z0: 6.50, z1: 6.50 },
      aral_dry_2014:            { c0: [60.05, 44.98], c1: [60.05, 44.98], z0: 6.62, z1: 6.62 },
      aral_paradox_question:    { c0: [60.02, 45.25], c1: [60.02, 45.25], z0: 6.60, z1: 6.60 },
      aral_salinity_spike:      { c0: [59.75, 44.80], c1: [59.75, 44.80], z0: 6.68, z1: 6.68 },
      aral_salt_dust:           { c0: [59.60, 44.18], c1: [59.60, 44.18], z0: 6.18, z1: 6.18 },
      aral_ship_graveyard:      { c0: [59.35, 44.38], c1: [59.35, 44.38], z0: 6.75, z1: 6.75 },
      aral_kokaral_dam:         { c0: [59.85, 45.10], c1: [60.62, 46.08], z0: 6.60, z1: 7.20 },
      aral_recovery_trio:       { c0: [60.62, 46.08], c1: [60.62, 46.08], z0: 7.20, z1: 7.20 },
      aral_north_south_verdict: { c0: [60.62, 46.08], c1: [60.02, 45.25], z0: 7.20, z1: 6.50 },
      aral_plan_stamp:          { c0: [60.00, 45.20], c1: [60.00, 45.20], z0: 6.50, z1: 6.50 },
      aral_choice:              { c0: [60.00, 45.20], c1: [60.00, 45.20], z0: 6.50, z1: 6.50 }
    };
    var s = ARAL_CAMS[type] || ARAL_CAMS.aral_flyin_origin;
    return {
      center: [lerp(s.c0[0], s.c1[0], u), lerp(s.c0[1], s.c1[1], u)],
      zoom: lerp(s.z0, s.z1, u),
      pitch: 0,
      bearing: 0
    };
  }

  function camAt(p) {
    if (IS_KOLA_S2) return kolaS2CamAt(cfg.type, p);
    var u = ease(clamp(p, 0, 1));
    if (IS_ARAL) return aralCamAt(cfg.type, u);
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
    // 全局地图底图配色配置化：优先读取 window.EPISODE.map_style（由 registry.json + episode.json 解析注入），
    // 默认兜底为 ep12_natural（不再按集数硬编码分叉）。
    var defaultPaint = {
      "raster-fade-duration": 0,
      "raster-brightness-min": 0.0,
      "raster-brightness-max": 0.96,
      "raster-saturation": 0.08,
      "raster-contrast": 0.14
    };
    var ms = (window.EPISODE && window.EPISODE.map_style) || {};
    var paint = Object.assign({}, defaultPaint, ms.paint || {}, { "raster-fade-duration": 0 });
    var tiles = (ms.tiles && ms.tiles.length)
      ? ms.tiles
      : ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"];
    return { version: 8,
      sources: { sat: { type: "raster", tileSize: 256, maxzoom: 15, tiles: tiles } },
      layers: [{ id: "sat", type: "raster", source: "sat", paint: paint }] };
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
    var center = [0, 0], bearing = 0, pitch = 0;
    inWin.forEach(function (c) { center[0] += c.center[0]; center[1] += c.center[1]; bearing += c.bearing; pitch += (c.pitch != null ? c.pitch : 28); });
    center = [center[0] / inWin.length, center[1] / inWin.length];
    bearing /= inWin.length;
    pitch /= inWin.length;
    var snapZoom = level + ZOOM_COMP;
    var md = document.createElement("div");
    md.style.cssText = "position:absolute;left:0;top:0;width:" + SNAP_W + "px;height:" + SNAP_H + "px;";
    document.body.insertBefore(md, canvas);
    var map = new maplibregl.Map({
      container: md, interactive: false, attributionControl: false, fadeDuration: 0,
      preserveDrawingBuffer: true, antialias: true, style: satStyle(),
      center: center, zoom: snapZoom, pitch: pitch, bearing: bearing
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
              if (luma >= 12 || ++attempt >= 6) {
                var tr = map.transform.clone();
                var projMap = {
                  project: function (ll) { return tr.locationPoint(maplibregl.LngLat.convert(ll)); },
                  getCanvas: function () { return cv; }
                };
                try { map.remove(); } catch (e) {}
                if (md.parentNode) md.parentNode.removeChild(md);
                resolve({ map: projMap, canvas: cv, snapZoom: snapZoom, luma: Math.round(luma) });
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
    // 串行截快照并即刻释放 WebGL 上下文，避免多级大跨度变焦（7~8级）撑爆 Chromium WebGL 上下文上限导致 luma0 黑帧
    var built = [];
    return levels.reduce(function (chain, lv) {
      return chain.then(function () {
        return buildSnap(lv, samples).then(function (s) { built.push(s); });
      });
    }, Promise.resolve()).then(function () {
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

  // ============================================================================
  // EP12 《咸海》纪录片推演返工模块（统一引擎一处实现 · 2026-12-26 老板七项硬改版）
  // 1. 连续统一运镜（aralCamAt） 2. 文字锁整数屏坐标淡入后静止（零抖动）
  // 3. 写实克制小模型（一镜至多一个，删购物袋/卡通船/T恤吊牌/积木坝/粉圈）
  // 4. 亮底深色粗字+轻薄半透明磨砂底条+底部字幕柔暗渐变带（零白字发虚）
  // 5. 卫星实测真实年代岸线多边形（零果冻椭圆） 6. 编号证据节点连线推演链+无框大字
  // 7. 遮挡清零（线不穿主体/章不压字/结尾大安全距）
  // ============================================================================
  function chaikin(pts, iters) {
    var cur = pts.slice();
    for (var it = 0; it < (iters || 1); it++) {
      var nxt = [], n = cur.length;
      for (var i = 0; i < n; i++) {
        var a = cur[i], b = cur[(i + 1) % n];
        nxt.push([0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]]);
        nxt.push([0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1]]);
      }
      cur = nxt;
    }
    return cur;
  }

  // 真实卫星岸线多边形（直接对齐 Esri World Imagery stage_aral_full 实测轮廓）
  var ARAL_GEO = {
    ARAL: [59.85, 45.10],
    MOYNAQ: [59.03, 43.77],
    ARALSK: [61.67, 46.80],
    KOK_A: [60.81, 46.175],
    KOK_B: [60.97, 46.160],
    KOK_MID: [60.89, 46.168],
    NORTH_CENTER: [60.62, 46.45],
    SOUTH_CENTER: [59.55, 44.82],
    EAST_DRY: [60.35, 44.95],
    // 1960 完整湖盆外缘（沿真实古湖盆白灰陡坎逐点描绘）
    SHORE_1960: chaikin([
      [58.38,43.95],[58.26,44.20],[58.18,44.52],[58.20,44.85],[58.34,45.18],
      [58.48,45.52],[58.62,45.88],[58.85,46.08],[59.15,46.12],[59.32,46.28],
      [59.52,46.46],[59.75,46.38],[59.92,46.42],[59.98,46.60],[60.26,46.76],
      [60.50,46.65],[60.62,46.82],[60.86,46.78],[60.96,46.58],[61.26,46.62],
      [61.58,46.80],[61.72,46.72],[61.48,46.46],[61.32,46.30],[61.18,46.10],
      [61.12,45.88],[61.42,45.65],[61.58,45.30],[61.55,44.90],[61.35,44.55],
      [61.00,44.28],[60.62,44.05],[60.25,43.88],[59.88,43.86],[59.55,43.95],
      [59.22,43.92],[58.95,43.82],[58.65,43.85]
    ], 1),
    // 1987 南北分裂岸线
    NORTH_1987: chaikin([
      [59.95,46.58],[59.95,46.43],[60.12,46.33],[60.38,46.36],[60.58,46.26],
      [60.80,46.14],[61.06,46.16],[61.28,46.28],[61.42,46.48],[61.55,46.66],
      [61.30,46.54],[61.05,46.52],[60.84,46.58],[60.82,46.76],[60.54,46.79],
      [60.66,46.65],[60.45,46.62],[60.28,46.72]
    ], 1),
    SOUTH_1987: chaikin([
      [58.38,44.12],[58.23,44.45],[58.20,44.82],[58.36,45.18],[58.50,45.52],
      [58.66,45.86],[58.92,45.98],[59.28,45.96],[59.52,46.30],[59.82,46.28],
      [59.84,46.02],[60.25,45.86],[60.72,45.78],[61.02,45.52],[61.08,45.12],
      [60.95,44.72],[60.68,44.42],[60.25,44.20],[59.82,44.12],[59.42,44.16],
      [59.05,44.12],[58.65,44.10]
    ], 1),
    // 1998 复兴岛半岛显现、东西裂槽收缩
    SOUTH_1998: chaikin([
      [58.28,44.36],[58.22,44.78],[58.36,45.15],[58.52,45.52],[58.68,45.86],
      [58.92,45.92],[59.22,45.85],[59.58,45.72],[59.95,45.65],[60.38,45.52],
      [60.55,45.18],[60.42,44.72],[60.05,44.46],[59.65,44.40],[59.45,44.62],
      [59.35,45.15],[59.18,45.48],[58.98,45.35],[58.85,44.85],[58.68,44.45],
      [58.45,44.32]
    ], 1),
    // 2003 建坝前北咸海枯水期
    NORTH_2003: chaikin([
      [60.04,46.53],[60.04,46.44],[60.20,46.40],[60.45,46.41],[60.64,46.36],
      [60.86,46.27],[61.06,46.28],[61.14,46.39],[60.95,46.44],[60.75,46.48],
      [60.55,46.54],[60.34,46.60],[60.18,46.62]
    ], 1),
    // 2008+ 北咸海（卫星像素级实测提取，严格贴合每一处港湾与科卡拉尔坝南缘）
    NORTH_2008: [
      [59.995,46.564],[59.988,46.455],[60.104,46.370],[60.365,46.405],[60.531,46.310],
      [60.582,46.310],[60.662,46.350],[60.742,46.350],[60.829,46.225],[60.829,46.174],
      [60.952,46.164],[60.959,46.194],[61.046,46.194],[61.097,46.230],[61.169,46.230],
      [61.234,46.310],[61.242,46.390],[61.271,46.395],[61.263,46.470],[61.104,46.450],
      [60.879,46.475],[60.771,46.569],[60.800,46.739],[60.560,46.778],[60.546,46.754],
      [60.669,46.704],[60.734,46.659],[60.734,46.629],[60.611,46.564],[60.459,46.599],
      [60.444,46.550],[60.394,46.545],[60.350,46.649],[60.285,46.699],[60.241,46.699]
    ],
    // 2007/2014 西深水盆地（卫星像素级实测提取）
    WEST_2007: [
      [58.900,45.908],[58.835,45.913],[58.821,45.847],[58.719,45.842],[58.683,45.802],
      [58.640,45.589],[58.574,45.533],[58.553,45.411],[58.415,45.284],[58.379,45.141],
      [58.226,44.890],[58.234,44.782],[58.321,44.633],[58.321,44.576],[58.270,44.565],
      [58.241,44.529],[58.255,44.441],[58.386,44.462],[58.495,44.576],[58.560,44.828],
      [58.531,44.890],[58.560,44.946],[58.538,45.023],[58.661,45.126],[58.661,45.177],
      [58.603,45.238],[58.632,45.442],[58.705,45.503],[58.741,45.589],[58.835,45.650]
    ],
    // 2007 东残水盆地（卫星像素级实测提取）
    EAST_2007: [
      [59.691,45.467],[59.662,45.467],[59.654,45.406],[59.633,45.396],[59.625,45.345],
      [59.589,45.340],[59.575,45.325],[59.575,45.243],[59.538,45.141],[59.531,44.900],
      [59.502,44.838],[59.502,44.802],[59.553,44.797],[59.553,44.751],[59.575,44.741],
      [59.683,44.751],[59.712,44.782],[59.756,44.792],[59.836,44.905],[59.879,45.039],
      [59.872,45.182],[59.886,45.238],[59.850,45.263],[59.828,45.360],[59.807,45.401],
      [59.785,45.411],[59.785,45.437],[59.770,45.447],[59.720,45.447]
    ],
    // 河流与灌溉渠全部收拢在镜头核心视野内（经度 58.6..65.8，纬度 40.9..46.3），严禁跑出屏幕外
    SYR_DARYA: [[65.80,43.80],[64.60,44.70],[63.50,45.55],[62.10,45.95],[61.25,46.18],[60.96,46.30]],
    AMU_DARYA: [[64.60,40.90],[63.20,41.45],[61.80,42.05],[60.50,42.65],[59.55,43.15],[59.18,43.55],[59.05,43.82]],
    CANALS: [
      [[63.20,41.45],[61.80,41.05],[60.20,41.15]],
      [[61.80,42.05],[63.10,42.55],[64.35,42.30]],
      [[60.50,42.65],[59.25,42.35],[58.35,42.55]],
      [[64.60,44.70],[65.50,44.35],[66.15,43.95]],
      [[63.50,45.55],[64.45,46.05],[65.30,46.15]]
    ]
  };

  // 全片统一推演证据节点链（同一卫星地图、同一地理锚点系逐个落点连线生长）
  var ARAL_NODES = [
    { id: "01", ll: [59.03, 43.77], title: "沙漠渔船 · 150km" },   // 0: 1-1
    { id: "02", ll: [59.48, 44.55], title: "退水与棉T账单" },     // 1: 1-2 / 1-3
    { id: "03", ll: [59.85, 45.10], title: "世界第四大湖" },       // 2: 2-1
    { id: "04", ll: [61.75, 43.95], title: "两河改道浇棉" },       // 3: 2-2 / 2-3
    { id: "05", ll: [60.05, 45.35], title: "1987-2014 坍塌" },     // 4: 3-1..3-3
    { id: "06", ll: [60.62, 46.45], title: "北岸为何存活" },       // 5: 3-4
    { id: "07", ll: [59.60, 44.30], title: "盐尘吹回与船坟" },     // 6: 4-1..4-3
    { id: "08", ll: [60.89, 46.168], title: "科卡拉尔坝" },        // 7: 5-1
    { id: "09", ll: [60.58, 46.46], title: "北咸海重生" },         // 8: 5-2 / 5-3
    { id: "10", ll: [59.95, 45.18], title: "计划书与抉择" }        // 9: 6-1 / 6-2
  ];

  // 明亮纪录片深墨配色（严禁亮底白字发虚、严禁白矩形卡、严禁粉圈霓虹色）
  var AK = {
    ink: "#0B192C",
    sub: "#1E293B",
    muted: "#334155",
    amber: "#8A3B08",
    amberLine: "#B45309",
    crimson: "#991B1B",
    crimsonLine: "#B91C1C",
    teal: "#0C5E74",
    blue: "#0369A1",
    halo: "rgba(252,249,242,0.92)",
    hudBg: "rgba(15,23,42,0.84)",
    hudGold: "#FBBF24",
    stripBg: "rgba(250,246,238,0.44)",
    stripBorder: "rgba(15,23,42,0.16)"
  };

  var ARAL_VIG = null;

  // 亮底深色粗字通用描边光晕绘制（无白卡直锚地图，手机端锐利可读）
  function aralHaloText(str, x, y, font, fill, align, baseline, haloW, haloCol) {
    ctx.save();
    ctx.font = font;
    ctx.textAlign = align || "left";
    ctx.textBaseline = baseline || "middle";
    ctx.lineJoin = "round";
    ctx.miterLimit = 2;
    ctx.strokeStyle = haloCol || AK.halo;
    ctx.lineWidth = haloW || 6;
    ctx.strokeText(str, x, y);
    ctx.fillStyle = fill || AK.ink;
    ctx.fillText(str, x, y);
    ctx.restore();
  }

  // 轻薄羽化半透明底条（非白矩形卡：边缘渐隐融入地图，零硬框边线）
  function aralSoftWash(bx, by, bw, bh, peakAlpha, accentCol, side) {
    ctx.save();
    var a = peakAlpha == null ? 0.42 : peakAlpha;
    var g = ctx.createLinearGradient(bx, by, bx + bw, by);
    if (side === "left") {
      g.addColorStop(0, "rgba(248,243,233," + (a * 0.92).toFixed(3) + ")");
      g.addColorStop(0.74, "rgba(248,243,233," + (a * 0.68).toFixed(3) + ")");
      g.addColorStop(1, "rgba(248,243,233,0)");
    } else if (side === "right") {
      g.addColorStop(0, "rgba(248,243,233,0)");
      g.addColorStop(0.26, "rgba(248,243,233," + (a * 0.68).toFixed(3) + ")");
      g.addColorStop(1, "rgba(248,243,233," + (a * 0.92).toFixed(3) + ")");
    } else {
      g.addColorStop(0, "rgba(248,243,233,0)");
      g.addColorStop(0.16, "rgba(248,243,233," + a.toFixed(3) + ")");
      g.addColorStop(0.84, "rgba(248,243,233," + a.toFixed(3) + ")");
      g.addColorStop(1, "rgba(248,243,233,0)");
    }
    ctx.fillStyle = g;
    ctx.fillRect(bx, by, bw, bh);
    if (accentCol) {
      ctx.fillStyle = accentCol;
      if (side === "right") ctx.fillRect(bx + bw - 4, by + 6, 4, bh - 12);
      else if (side === "left") ctx.fillRect(bx, by + 6, 4, bh - 12);
      else ctx.fillRect(bx + Math.round(bw * 0.22), by + bh - 3, Math.round(bw * 0.56), 3);
    }
    ctx.restore();
  }

  function aralVignette() {
    if (!ARAL_VIG) {
      ARAL_VIG = document.createElement("canvas");
      ARAL_VIG.width = W >> 1; ARAL_VIG.height = H >> 1;
      var c = ARAL_VIG.getContext("2d");
      c.setTransform(0.5, 0, 0, 0.5, 0, 0);
      // 中心完全清晰通透（不发灰不洗白），顶部极轻柔收边，底部专设字幕可读柔暗渐变带
      var topG = c.createLinearGradient(0, 0, 0, 112);
      topG.addColorStop(0, "rgba(12,24,40,0.22)");
      topG.addColorStop(1, "rgba(12,24,40,0)");
      // 底部 y=905..1080 专为白色硬字幕(y=990)提供稳定深色柔托，根治沙地字幕发虚
      var botG = c.createLinearGradient(0, H, 0, H - 175);
      botG.addColorStop(0, "rgba(10,18,30,0.74)");
      botG.addColorStop(0.52, "rgba(10,18,30,0.56)");
      botG.addColorStop(0.82, "rgba(10,18,30,0.18)");
      botG.addColorStop(1, "rgba(10,18,30,0)");
      var lftG = c.createLinearGradient(0, 0, 110, 0);
      lftG.addColorStop(0, "rgba(12,24,40,0.16)"); lftG.addColorStop(1, "rgba(12,24,40,0)");
      var rgtG = c.createLinearGradient(W, 0, W - 110, 0);
      rgtG.addColorStop(0, "rgba(12,24,40,0.16)"); rgtG.addColorStop(1, "rgba(12,24,40,0)");
      [topG, botG, lftG, rgtG].forEach(function (g) { c.fillStyle = g; c.fillRect(0, 0, W, H); });
    }
    ctx.drawImage(ARAL_VIG, 0, 0, W, H);
  }

  function aralBg(p, t) {
    drawMapBg(p);
    aralVignette();
    // 极克制测绘经纬细线（不遮挡地形细节）
    ctx.save();
    ctx.strokeStyle = "rgba(15,23,42,0.06)"; ctx.lineWidth = 1;
    for (var gx = 200; gx < W - 120; gx += 240) { ctx.beginPath(); ctx.moveTo(gx, 102); ctx.lineTo(gx, H - 150); ctx.stroke(); }
    for (var gy = 180; gy < H - 150; gy += 200) { ctx.beginPath(); ctx.moveTo(110, gy); ctx.lineTo(W - 110, gy); ctx.stroke(); }
    ctx.restore();
  }

  // 统一高质感白底数据/文字卡片（不透明白底 + 柔和阴影 + 细灰框 + 顶部或左侧色条）
  function aralWhiteCard(x, y, w, h, accentCol, sideBar) {
    ctx.save();
    ctx.shadowColor = "rgba(15,23,42,0.18)";
    ctx.shadowBlur = 22;
    ctx.shadowOffsetY = 8;
    ctx.fillStyle = "rgba(255,255,255,0.96)";
    ctx.beginPath(); ctx.roundRect(x, y, w, h, 8); ctx.fill();
    ctx.shadowBlur = 0; ctx.shadowOffsetY = 0;
    ctx.strokeStyle = "rgba(15,23,42,0.14)"; ctx.lineWidth = 1.2;
    ctx.stroke();
    if (accentCol) {
      ctx.save();
      ctx.beginPath(); ctx.roundRect(x, y, w, h, 8); ctx.clip();
      ctx.fillStyle = accentCol;
      if (sideBar === "left") ctx.fillRect(x, y, 5, h);
      else if (sideBar === "right") ctx.fillRect(x + w - 5, y, 5, h);
      else ctx.fillRect(x, y, w, 5);
      ctx.restore();
    }
    ctx.restore();
  }

  // 精密雷达定位点（替代手绘船：双脉冲环 + 十字准星 + 中心实点）
  function aralRadarPin(ll, accentCol, t, alpha) {
    if (alpha <= 0.02) return null;
    var pt = mapProject(ll);
    var col = accentCol || AK.crimsonLine;
    ctx.save(); ctx.globalAlpha = alpha;
    // 外层慢脉冲环
    var r1 = 16 + ((t * 18) % 28);
    var a1 = Math.max(0, 1 - (r1 - 16) / 28) * 0.55;
    ctx.strokeStyle = col; ctx.lineWidth = 2.0; ctx.globalAlpha = alpha * a1;
    ctx.beginPath(); ctx.arc(pt.x, pt.y, r1, 0, 7); ctx.stroke();
    // 固定外靶环 + 十字准星
    ctx.globalAlpha = alpha;
    ctx.strokeStyle = "rgba(255,255,255,0.92)"; ctx.lineWidth = 4.2;
    ctx.beginPath(); ctx.arc(pt.x, pt.y, 16, 0, 7); ctx.stroke();
    ctx.strokeStyle = col; ctx.lineWidth = 2.2;
    ctx.beginPath(); ctx.arc(pt.x, pt.y, 16, 0, 7); ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(pt.x - 24, pt.y); ctx.lineTo(pt.x - 10, pt.y);
    ctx.moveTo(pt.x + 10, pt.y); ctx.lineTo(pt.x + 24, pt.y);
    ctx.moveTo(pt.x, pt.y - 24); ctx.lineTo(pt.x, pt.y - 10);
    ctx.moveTo(pt.x, pt.y + 10); ctx.lineTo(pt.x, pt.y + 24);
    ctx.stroke();
    ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(pt.x, pt.y, 6.5, 0, 7); ctx.fill();
    ctx.fillStyle = col; ctx.beginPath(); ctx.arc(pt.x, pt.y, 4.2, 0, 7); ctx.fill();
    ctx.restore();
    return pt;
  }

  function aralChrome(chIdx, nodeIdx) {
    // 左上角固定 logo：时空多米诺 · <故事标题>（居中圆点），保留顶部6章节进度条(y=38..64)
    ctx.save();
    var storyTitle = (window.EPISODE && window.EPISODE.title) ? window.EPISODE.title : "咸海消失与北岸重生";
    aralHaloText("时空多米诺 · " + storyTitle, 72, 22, "900 20px " + FONT, AK.ink, "left", "middle", 5);
    aralHaloText("45.00°N  59.00°E · 中亚", W - 72, 22, "800 18px Consolas,monospace", AK.amber, "right", "middle", 5);

    var chapters = ["01 沙漠渔船", "02 两河改道", "03 湖面坍塌", "04 盐尘船坟", "05 北岸重生", "06 计划与抉择"];
    var curCh = clamp(chIdx == null ? 0 : chIdx, 0, chapters.length - 1);
    var barX = 72, barY = 38, barW = W - 144, barH = 26;
    ctx.fillStyle = "rgba(15,23,42,0.82)";
    ctx.beginPath(); ctx.roundRect(barX, barY, barW, barH, 4); ctx.fill();
    var segW = barW / chapters.length;
    for (var i = 0; i < chapters.length; i++) {
      var sx = barX + i * segW;
      var active = i === curCh;
      var passed = i < curCh;
      if (active) {
        ctx.fillStyle = "rgba(251,191,36,0.22)";
        ctx.fillRect(sx + 1, barY + 1, segW - 2, barH - 2);
        ctx.fillStyle = AK.hudGold;
        ctx.fillRect(sx + 1, barY + barH - 3, segW - 2, 3);
      } else if (passed) {
        ctx.fillStyle = "rgba(251,191,36,0.55)";
        ctx.fillRect(sx + 1, barY + barH - 2, segW - 2, 2);
      }
      ctx.font = (active ? "800 16px " : "600 15px ") + FONT;
      ctx.fillStyle = active ? AK.hudGold : (passed ? "rgba(248,250,252,0.84)" : "rgba(203,213,225,0.56)");
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(chapters[i], sx + segW / 2, barY + barH / 2);
    }
    ctx.restore();
  }

  // 克制推演节点提示：只画当前活跃节点与最近1段引导线（严禁把10条历史虚线堆成湖心乱麻）
  function aralChain(activeIdx, growP, activeCol) {
    ctx.save();
    ctx.lineCap = "round"; ctx.lineJoin = "round";
    var col = activeCol || AK.amberLine;
    var gp = ease(clamp(growP == null ? 1 : growP, 0, 1));
    if (activeIdx >= 0 && activeIdx < ARAL_NODES.length && gp > 0.35) {
      var pa = mapProject(ARAL_NODES[activeIdx].ll);
      var ra = seg(gp, 0.35, 1.0);
      ctx.globalAlpha = ra;
      ctx.strokeStyle = "rgba(255,255,255,0.9)"; ctx.lineWidth = 3.2;
      ctx.beginPath(); ctx.arc(pa.x, pa.y, 11, 0, 7); ctx.stroke();
      ctx.strokeStyle = col; ctx.lineWidth = 2.0;
      ctx.beginPath(); ctx.arc(pa.x, pa.y, 11, 0, 7); ctx.stroke();
      ctx.fillStyle = col; ctx.beginPath(); ctx.arc(pa.x, pa.y, 4.5, 0, 7); ctx.fill();
      ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(pa.x, pa.y, 2.0, 0, 7); ctx.fill();
    }
    ctx.restore();
  }

  // 真实岸线多边形绘制（通透水文填色+锐利海岸线，严禁果冻椭圆与几何虚线圈）
  function aralPoly(coords, fill, stroke, lw, dash, alpha) {
    if (!coords || !coords.length) return;
    ctx.save();
    ctx.globalAlpha = alpha == null ? 1 : alpha;
    ctx.beginPath();
    for (var i = 0; i < coords.length; i++) {
      var pt = mapProject(coords[i]);
      if (i === 0) ctx.moveTo(pt.x, pt.y); else ctx.lineTo(pt.x, pt.y);
    }
    ctx.closePath();
    if (fill) { ctx.fillStyle = fill; ctx.fill(); }
    if (stroke) {
      ctx.strokeStyle = stroke; ctx.lineWidth = lw || 2.2;
      ctx.lineJoin = "round";
      ctx.setLineDash(dash || []); ctx.stroke(); ctx.setLineDash([]);
    }
    ctx.restore();
  }

  function aralWaterShore(coords, alpha, mode) {
    // mode: "hist" (1960古湖淡蓝细线), "active" (活水深蓝), "dry" (真实干涸盐漠细实岸线，严禁几何虚线圈/粉圈)
    if (mode === "dry") {
      aralPoly(coords, "rgba(180,83,9,0.11)", "rgba(154,52,18,0.62)", 1.6, null, alpha);
    } else if (mode === "hist") {
      aralPoly(coords, "rgba(14,116,144,0.16)", "rgba(15,23,42,0.52)", 1.6, [6, 5], alpha);
    } else if (mode === "saltbasin") {
      aralPoly(coords, "rgba(235,224,202,0.28)", "rgba(120,98,70,0.48)", 1.5, null, alpha);
    } else {
      aralPoly(coords, "rgba(2,132,199,0.34)", "rgba(3,105,161,0.95)", 2.4, null, alpha);
    }
  }

  // 沿真实水位线动态绕湖划一圈（带白色发光底边+追踪光点，引导观众视线框定海域范围）
  function aralShoreTrace(coords, prog, color, lw, alpha) {
    if (!coords || coords.length < 3 || prog <= 0.01) return;
    var pts = coords.map(mapProject);
    pts.push(pts[0]); // 闭合回起点
    var segs = [], total = 0;
    for (var i = 1; i < pts.length; i++) {
      var d = Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y);
      segs.push(d); total += d;
    }
    var target = total * clamp(prog, 0, 1);
    if (target <= 1) return;
    ctx.save();
    ctx.globalAlpha = alpha == null ? 1 : alpha;
    ctx.lineCap = "round"; ctx.lineJoin = "round";
    var tracePath = function () {
      ctx.beginPath(); ctx.moveTo(pts[0].x, pts[0].y);
      var acc = 0, tip = pts[0];
      for (var j = 0; j < segs.length; j++) {
        if (acc + segs[j] <= target) {
          ctx.lineTo(pts[j + 1].x, pts[j + 1].y);
          tip = pts[j + 1]; acc += segs[j];
        } else {
          var f = (target - acc) / Math.max(0.001, segs[j]);
          tip = { x: lerp(pts[j].x, pts[j + 1].x, f), y: lerp(pts[j].y, pts[j + 1].y, f) };
          ctx.lineTo(tip.x, tip.y);
          break;
        }
      }
      ctx.stroke();
      return tip;
    };
    ctx.strokeStyle = "rgba(255,255,255,0.88)"; ctx.lineWidth = (lw || 3.4) + 3.4;
    tracePath();
    ctx.strokeStyle = color || "#0284C7"; ctx.lineWidth = lw || 3.4;
    var tipPt = tracePath();
    // 划圈过程中的高亮追踪光点（划完后柔和收起）
    if (prog < 0.99) {
      ctx.fillStyle = "rgba(255,255,255,0.95)";
      ctx.beginPath(); ctx.arc(tipPt.x, tipPt.y, 7.5, 0, 7); ctx.fill();
      ctx.fillStyle = color || "#0284C7";
      ctx.beginPath(); ctx.arc(tipPt.x, tipPt.y, 4.5, 0, 7); ctx.fill();
    }
    ctx.restore();
  }

  // 海水随水位真实上涨扩张动画（按水位系数从枯水态向外漫延+岸线水波涟漪）
  function aralRisingWater(coords, centerLL, riseProg, t, alpha) {
    if (!coords || !coords.length) return;
    var rp = ease(clamp(riseProg, 0, 1));
    var sc = lerp(0.60, 1.00, rp);
    var scaled = coords.map(function (c) {
      return [lerp(centerLL[0], c[0], sc), lerp(centerLL[1], c[1], sc)];
    });
    // 动态水位本体
    aralPoly(scaled, "rgba(2,132,199," + (0.28 + 0.16 * rp).toFixed(2) + ")", "rgba(3,105,161,0.96)", 2.8, null, alpha);
    // 水位上涨时的柔和青蓝水波扩散环
    if (rp > 0.05 && rp < 0.98) {
      var wave = (t * 0.85) % 1;
      var wSc = lerp(sc * 0.96, Math.min(1.06, sc * 1.07), wave);
      var waveCoords = coords.map(function (c) {
        return [lerp(centerLL[0], c[0], wSc), lerp(centerLL[1], c[1], wSc)];
      });
      aralPoly(waveCoords, null, "rgba(14,165,233," + ((1 - wave) * 0.65).toFixed(2) + ")", 2.2, null, alpha);
    }
  }

  // 细河流与灌溉渠（去卡通大蓝箭头，改专业地图细水系与小箭羽）
  function aralRiver(coords, prog, color, lw, showArrow) {
    var pts = coords.map(mapProject);
    var total = 0, segs = [];
    for (var i = 1; i < pts.length; i++) {
      var d = Math.hypot(pts[i].x - pts[i - 1].x, pts[i].y - pts[i - 1].y);
      segs.push(d); total += d;
    }
    var target = total * clamp(prog, 0, 1);
    if (target <= 1) return pts[0];
    ctx.save();
    ctx.lineCap = "round"; ctx.lineJoin = "round";
    var trace = function () {
      ctx.beginPath(); ctx.moveTo(pts[0].x, pts[0].y);
      var acc = 0, tip = pts[0], prev = pts[0];
      for (var j = 0; j < segs.length; j++) {
        if (acc + segs[j] <= target) {
          ctx.lineTo(pts[j + 1].x, pts[j + 1].y);
          prev = pts[j]; tip = pts[j + 1]; acc += segs[j];
        } else {
          var f = (target - acc) / Math.max(0.001, segs[j]);
          prev = pts[j];
          tip = { x: lerp(pts[j].x, pts[j + 1].x, f), y: lerp(pts[j].y, pts[j + 1].y, f) };
          ctx.lineTo(tip.x, tip.y);
          break;
        }
      }
      ctx.stroke();
      return { tip: tip, prev: prev };
    };
    ctx.strokeStyle = "rgba(255,255,255,0.68)"; ctx.lineWidth = (lw || 4) + 2.4;
    trace();
    ctx.strokeStyle = color; ctx.lineWidth = lw || 4;
    var res = trace();
    if (showArrow && prog > 0.16) {
      var ang = Math.atan2(res.tip.y - res.prev.y, res.tip.x - res.prev.x);
      var al = 11;
      ctx.strokeStyle = color; ctx.lineWidth = 2.6;
      ctx.beginPath();
      ctx.moveTo(res.tip.x - Math.cos(ang - 0.52) * al, res.tip.y - Math.sin(ang - 0.52) * al);
      ctx.lineTo(res.tip.x, res.tip.y);
      ctx.lineTo(res.tip.x - Math.cos(ang + 0.52) * al, res.tip.y - Math.sin(ang + 0.52) * al);
      ctx.stroke();
    }
    ctx.restore();
    return res.tip;
  }

  // === 零抖动锁屏坐标文字组件（无白卡、大字手机可读、淡入一次后静止） ===
  function aralAnchorTag(ll, boxX, boxY, label, sub, accentCol, alpha, anchorOffset) {
    // R-TYP-13 + 返工硬改2 + 探针收尾1/2：锁整数屏坐标、放大到手机可读(30px/22px)、去白矩形卡改羽化底条+光晕粗字
    if (alpha <= 0.02) return;
    ctx.save(); ctx.globalAlpha = alpha;
    ctx.font = "900 30px " + FONT;
    var w1 = ctx.measureText(label).width;
    ctx.font = "700 22px " + FONT;
    var w2 = sub ? ctx.measureText(sub).width : 0;
    var pw = Math.round(Math.max(w1, w2) + 34);
    var ph = sub ? 78 : 48;
    var bx = Math.round(clamp(boxX, SAFE.x0, SAFE.x1 - pw));
    var by = Math.round(clamp(boxY, 134, 838 - ph));
    var col = accentCol || AK.amberLine;
    var side = "left";

    if (ll) {
      var pt = mapProject(ll);
      if (anchorOffset) { pt = { x: pt.x + anchorOffset[0], y: pt.y + anchorOffset[1] }; }
      side = pt.x > bx + pw * 0.5 ? "right" : "left";
      var edgeX = pt.x < bx ? bx : (pt.x > bx + pw ? bx + pw : bx + pw / 2);
      var edgeY = by + ph / 2;
      var elbowX = pt.x < bx ? bx - 22 : (pt.x > bx + pw ? bx + pw + 22 : pt.x);
      // 细引线（白描边+深色细线，亮沙暗水双清晰）
      ctx.strokeStyle = "rgba(255,255,255,0.84)"; ctx.lineWidth = 4.0;
      ctx.beginPath(); ctx.moveTo(pt.x, pt.y); ctx.lineTo(elbowX, edgeY); ctx.lineTo(edgeX, edgeY); ctx.stroke();
      ctx.strokeStyle = col; ctx.lineWidth = 2.0;
      ctx.beginPath(); ctx.moveTo(pt.x, pt.y); ctx.lineTo(elbowX, edgeY); ctx.lineTo(edgeX, edgeY); ctx.stroke();
      ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(pt.x, pt.y, 5.8, 0, 7); ctx.fill();
      ctx.fillStyle = col; ctx.beginPath(); ctx.arc(pt.x, pt.y, 3.8, 0, 7); ctx.fill();
    }

    // 高清晰白底标牌 + 深色粗字（彻底根治亮底地图糊字）
    aralWhiteCard(bx, by, pw, ph, col, side === "right" ? "right" : "left");
    var tx = side === "right" ? bx + pw - 16 : bx + 16;
    var ta = side === "right" ? "right" : "left";
    ctx.textAlign = ta; ctx.textBaseline = "middle";
    ctx.font = "900 28px " + FONT; ctx.fillStyle = AK.ink;
    ctx.fillText(label, tx, sub ? by + 26 : by + ph / 2 + 1);
    if (sub) {
      ctx.font = "700 21px " + FONT; ctx.fillStyle = AK.muted;
      ctx.fillText(sub, tx, by + 58);
    }
    ctx.restore();
  }

  function aralHeroNum(numStr, unitStr, labelStr, x, y, align, accentCol, alpha, size) {
    // 大字读数：高对比白底轻卡 + 深色/强调色粗字，手机小屏一眼清晰绝不糊底
    if (alpha <= 0.02) return;
    var fs = size || 108;
    var col = accentCol || AK.amber;
    ctx.save(); ctx.globalAlpha = alpha;
    ctx.font = "900 " + fs + "px " + FONT;
    var nw = ctx.measureText(numStr).width;
    ctx.font = "800 " + Math.round(fs * 0.38) + "px " + FONT;
    var uw = unitStr ? ctx.measureText(unitStr).width + 14 : 0;
    ctx.font = "800 28px " + FONT;
    var lw = labelStr ? ctx.measureText(labelStr).width : 0;
    var contentW = Math.max(nw + uw, lw);
    var padX = 28, padTop = 18, padBot = labelStr ? 58 : 20;
    var bw = Math.round(contentW + padX * 2);
    var bh = Math.round(fs * 0.90 + padTop + padBot);
    var bx = align === "center" ? Math.round(x - bw / 2) : (align === "right" ? Math.round(x - bw) : Math.round(x));
    var by = Math.round(y - fs * 0.78 - padTop);
    bx = Math.round(clamp(bx, SAFE.x0, SAFE.x1 - bw));
    by = Math.round(clamp(by, 84, 845 - bh));

    aralWhiteCard(bx, by, bw, bh, col, "top");

    var tx = bx + padX;
    var baseY = by + padTop + Math.round(fs * 0.78);
    ctx.textAlign = "left"; ctx.textBaseline = "alphabetic";
    ctx.font = "900 " + fs + "px " + FONT; ctx.fillStyle = col;
    ctx.fillText(numStr, tx, baseY);
    if (unitStr) {
      ctx.font = "800 " + Math.round(fs * 0.38) + "px " + FONT; ctx.fillStyle = AK.ink;
      ctx.fillText(unitStr, tx + nw + 12, baseY - 4);
    }
    if (labelStr) {
      ctx.fillStyle = col;
      ctx.fillRect(tx, baseY + 12, Math.min(200, Math.round(contentW)), 3.5);
      ctx.font = "800 28px " + FONT; ctx.fillStyle = AK.ink;
      ctx.fillText(labelStr, tx, baseY + 46);
    }
    ctx.restore();
  }

  function aralHeadline(mainStr, subStr, x, y, align, accentCol, alpha, size) {
    // 亮底深色粗字 + 干净白底衬卡（手机小屏极清晰，绝不发虚糊底）
    if (alpha <= 0.02) return;
    var fs = size || 46;
    var col = accentCol || AK.ink;
    ctx.save(); ctx.globalAlpha = alpha;
    ctx.font = "900 " + fs + "px " + FONT;
    var w1 = ctx.measureText(mainStr).width;
    ctx.font = "700 26px " + FONT;
    var w2 = subStr ? ctx.measureText(subStr).width : 0;
    var padX = 28, padY = 18;
    var bw = Math.round(Math.max(w1, w2) + padX * 2);
    var bh = Math.round(subStr ? (fs + 44 + padY * 2) : (fs + padY * 2));
    var bx = align === "center" ? Math.round(x - bw / 2) : (align === "right" ? Math.round(x - bw) : Math.round(x));
    var by = Math.round(y - bh / 2);
    bx = Math.round(clamp(bx, SAFE.x0, SAFE.x1 - bw));
    by = Math.round(clamp(by, 84, 845 - bh));

    var ruleCol = col === AK.ink ? AK.amberLine : col;
    var sideBar = align === "right" ? "right" : (align === "center" ? "top" : "left");
    aralWhiteCard(bx, by, bw, bh, ruleCol, sideBar);

    var ta = align === "right" ? "right" : (align === "center" ? "center" : "left");
    var tx = ta === "right" ? bx + bw - padX : (ta === "center" ? bx + Math.round(bw / 2) : bx + padX);
    var mainY = subStr ? by + padY + Math.round(fs * 0.48) : by + Math.round(bh / 2) + 1;
    ctx.textAlign = ta; ctx.textBaseline = "middle";
    ctx.font = "900 " + fs + "px " + FONT; ctx.fillStyle = col;
    ctx.fillText(mainStr, tx, mainY);
    if (subStr) {
      ctx.font = "700 26px " + FONT; ctx.fillStyle = AK.muted;
      ctx.fillText(subStr, tx, by + padY + fs + 26);
    }
    ctx.restore();
  }

  // === 写实克制小模型库（返工硬改3：一镜至多一个，写实纪录片版画/工程剖面质感） ===
  function drawRealisticTrawler(cx, cy, sc) {
    // 穆伊纳克搁浅锈蚀苏联渔船写实侧视模型（亚像素平滑跟随地图锚点，废除悬空与卡通红白船）
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(sc, sc);
    // 真实沙地投影与干涸盐滩地平线（无土黄大圆饼）
    var sh = ctx.createRadialGradient(0, 34, 16, 0, 34, 148);
    sh.addColorStop(0, "rgba(28,22,16,0.34)");
    sh.addColorStop(0.65, "rgba(28,22,16,0.14)");
    sh.addColorStop(1, "rgba(28,22,16,0)");
    ctx.fillStyle = sh;
    ctx.beginPath(); ctx.ellipse(0, 34, 152, 24, 0, 0, 7); ctx.fill();
    // 细沙脊线
    ctx.strokeStyle = "rgba(120,98,70,0.45)"; ctx.lineWidth = 1.4;
    ctx.beginPath(); ctx.moveTo(-148, 30); ctx.quadraticCurveTo(-50, 22, 48, 32); ctx.quadraticCurveTo(105, 36, 150, 28); ctx.stroke();

    // 微倾搁浅钢质船体（写实铁锈褐渐变+干舷折角+极细钢板缝，无粗黑卡通边）
    ctx.rotate(-0.075);
    var hullG = ctx.createLinearGradient(0, -30, 0, 26);
    hullG.addColorStop(0, "#623D31");
    hullG.addColorStop(0.42, "#4B291E");
    hullG.addColorStop(1, "#2A150F");
    ctx.fillStyle = hullG;
    ctx.strokeStyle = "rgba(30,18,14,0.65)"; ctx.lineWidth = 1.1;
    ctx.beginPath();
    ctx.moveTo(-124, -14);
    ctx.quadraticCurveTo(-18, -4, 114, -24);   // 真实老式渔轮低矮修长舷弧
    ctx.lineTo(132, -30);                      // 锐利船艏柱
    ctx.quadraticCurveTo(110, 6, 90, 22);      // 船底吃水折线
    ctx.lineTo(-102, 24);
    ctx.quadraticCurveTo(-122, 10, -124, -14);
    ctx.closePath();
    ctx.fill(); ctx.stroke();

    // 船壳铁锈斑驳、锚孔与水线氧化带
    ctx.fillStyle = "rgba(146,64,14,0.40)";
    ctx.beginPath();
    ctx.moveTo(-116, 0); ctx.lineTo(108, -8); ctx.lineTo(98, 9); ctx.lineTo(-108, 11); ctx.closePath(); ctx.fill();
    ctx.strokeStyle = "rgba(255,237,213,0.22)"; ctx.lineWidth = 0.9;
    ctx.beginPath(); ctx.moveTo(-118, -10); ctx.quadraticCurveTo(-12, 0, 118, -18); ctx.stroke();
    // 船头锈蚀锚孔与前甲板护栏细柱
    ctx.fillStyle = "#1E120E"; ctx.beginPath(); ctx.arc(106, -15, 2.4, 0, 7); ctx.fill();
    ctx.strokeStyle = "rgba(71,85,105,0.75)"; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(14, -18); ctx.lineTo(118, -32); ctx.stroke();
    for (var rx = 24; rx <= 108; rx += 16) {
      var ry0 = lerp(-12, -24, (rx - 14) / 104);
      ctx.beginPath(); ctx.moveTo(rx, ry0); ctx.lineTo(rx, ry0 - 7); ctx.stroke();
    }
    // 船舷舷窗
    ctx.fillStyle = "#1E293B";
    [-76, -50, -24, 4].forEach(function (px) {
      ctx.beginPath(); ctx.arc(px, -6, 2.5, 0, 7); ctx.fill();
      ctx.strokeStyle = "rgba(148,163,184,0.45)"; ctx.lineWidth = 0.7; ctx.stroke();
    });

    // 风化钢灰上层驾驶室与舱室（写实层次，极细结构线）
    var cabG = ctx.createLinearGradient(-66, -58, -66, -12);
    cabG.addColorStop(0, "#7D8996"); cabG.addColorStop(1, "#475569");
    ctx.fillStyle = cabG; ctx.strokeStyle = "rgba(31,41,55,0.68)"; ctx.lineWidth = 1.1;
    ctx.beginPath();
    ctx.moveTo(-82, -12); ctx.lineTo(-80, -38); ctx.lineTo(-58, -38);
    ctx.lineTo(-54, -58); ctx.lineTo(-12, -58); ctx.lineTo(-6, -36);
    ctx.lineTo(12, -36); ctx.lineTo(14, -12); ctx.closePath();
    ctx.fill(); ctx.stroke();
    // 暗色驾驶窗与锈迹雨檐
    ctx.fillStyle = "#0F172A";
    ctx.fillRect(-48, -51, 11, 9); ctx.fillRect(-33, -51, 13, 9);
    ctx.fillStyle = "#5C3A2E"; ctx.fillRect(-57, -61, 47, 3);
    // 倾斜旧烟囱
    ctx.fillStyle = "#3F2B23"; ctx.strokeStyle = "rgba(31,22,18,0.7)"; ctx.lineWidth = 1.1;
    ctx.beginPath(); ctx.moveTo(-69, -38); ctx.lineTo(-74, -72); ctx.lineTo(-60, -72); ctx.lineTo(-57, -38); ctx.closePath(); ctx.fill(); ctx.stroke();
    // 细钢索主桅杆与渔网吊臂
    ctx.strokeStyle = "#374151"; ctx.lineWidth = 2.2;
    ctx.beginPath(); ctx.moveTo(36, -16); ctx.lineTo(32, -96); ctx.stroke();
    ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.moveTo(34, -82); ctx.lineTo(94, -52); ctx.stroke();
    // 细拉索
    ctx.strokeStyle = "rgba(55,65,81,0.58)"; ctx.lineWidth = 0.9;
    ctx.beginPath();
    ctx.moveTo(32, -94); ctx.lineTo(122, -28);
    ctx.moveTo(32, -94); ctx.lineTo(-18, -58);
    ctx.moveTo(34, -82); ctx.lineTo(86, -20);
    ctx.stroke();
    ctx.restore();
  }

  function drawCottonLedger(cx, cy, sc, p, stamped) {
    // 高质感纯白底账单卡片（底部预留48px宽裕印章区，红章「划掉」绝不擦碰「咸海代价」一行字！）
    ctx.save();
    ctx.translate(Math.round(cx), Math.round(cy));
    ctx.scale(sc, sc);
    aralWhiteCard(-172, -196, 344, 424, stamped ? AK.crimsonLine : AK.amberLine, "top");

    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 24px " + FONT; ctx.fillStyle = AK.ink;
    ctx.fillText(stamped ? "灌溉计划书 · 1960" : "棉花外汇账单 · 1960", -146, -156);
    ctx.font = "700 14px Consolas,monospace"; ctx.fillStyle = AK.amber;
    ctx.fillText("PLAN // WHITE GOLD", -146, -130);

    ctx.strokeStyle = "rgba(15,23,42,0.12)"; ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.moveTo(-146, -110); ctx.lineTo(146, -110); ctx.stroke();

    // 账目四行（y = -76, -24, +28, +80；第4行底线 y=+104，与红章顶部 y=+154 隔出整整50px纯白净空！）
    var rows = [
      { k: "棉花产量", v: "+320%", c: AK.teal },
      { k: "出口外汇", v: "账面盈利", c: AK.teal },
      { k: "棉衣成本", v: "大幅压低", c: AK.amber },
      { k: "咸海代价", v: "未计入账", c: AK.crimson }
    ];
    rows.forEach(function (r, idx) {
      var ry = -76 + idx * 52;
      ctx.strokeStyle = "rgba(100,116,139,0.22)"; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(-146, ry + 24); ctx.lineTo(146, ry + 24); ctx.stroke();
      ctx.font = "700 22px " + FONT; ctx.fillStyle = AK.ink; ctx.textAlign = "left";
      ctx.fillText(r.k, -144, ry);
      ctx.font = "800 22px " + FONT; ctx.fillStyle = r.c; ctx.textAlign = "right";
      ctx.fillText(r.v, 144, ry);
    });

    // 落锤红笔划掉+印章：红线仅划过第4行(y=+80)，印章落在底部专属留白区(y=+176)，与文字彻底分离绝不擦边！
    if (stamped) {
      var sa = ease(seg(p, 0.28, 0.50));
      if (sa > 0.01) {
        ctx.save(); ctx.globalAlpha = sa;
        ctx.strokeStyle = AK.crimsonLine; ctx.lineWidth = 4.2; ctx.lineCap = "round";
        ctx.beginPath();
        ctx.moveTo(-146, 80); ctx.lineTo(lerp(-146, 146, sa), 80);
        ctx.stroke();
        var scS = lerp(1.26, 1.0, ease(seg(p, 0.42, 0.62)));
        ctx.translate(74, 176); ctx.rotate(-0.05); ctx.scale(scS, scS);
        ctx.strokeStyle = AK.crimsonLine; ctx.lineWidth = 3.2;
        ctx.fillStyle = "rgba(254,242,242,0.96)";
        ctx.beginPath(); ctx.roundRect(-62, -20, 124, 40, 5); ctx.fill(); ctx.stroke();
        ctx.font = "900 24px " + FONT; ctx.fillStyle = AK.crimsonLine;
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillText("划 掉", 0, 1);
        ctx.restore();
      }
    }
    ctx.restore();
  }

  function drawDamSection(cx, cy, sc, p, showLevels) {
    // 科卡拉尔坝工程剖面（统一纯白底卡片，与全片风格一致、水位30m→42m清晰锐利）
    ctx.save();
    ctx.translate(Math.round(cx), Math.round(cy));
    ctx.scale(sc, sc);

    aralWhiteCard(-252, -124, 504, 250, AK.amberLine, "top");

    if (showLevels !== false) {
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "900 22px " + FONT; ctx.fillStyle = AK.ink;
      ctx.fillText("科卡拉尔坝 · 工程剖面", -222, -92);
      ctx.textAlign = "right";
      ctx.font = "800 15px Consolas,monospace"; ctx.fillStyle = AK.muted;
      ctx.fillText("ELEVATION (m)", 222, -92);
    }

    // 剖面绘图区 x:-220..220, y:-62..78
    var bedY = 64;
    var y30 = 22, y42 = -36; // 30m 基准线 与 42m 蓄水位线
    var rise = ease(seg(p, 0.12, 0.72));
    var curWaterY = lerp(y30, y42, rise);

    // 左侧北咸海蓄水体（通透真实水色渐变，无白底遮挡）
    var wg = ctx.createLinearGradient(0, curWaterY, 0, bedY);
    wg.addColorStop(0, "rgba(14,165,233,0.44)");
    wg.addColorStop(1, "rgba(3,105,161,0.68)");
    ctx.fillStyle = wg;
    ctx.beginPath();
    ctx.moveTo(-220, curWaterY);
    ctx.lineTo(-26, curWaterY);
    ctx.lineTo(-56, bedY);
    ctx.lineTo(-220, bedY);
    ctx.closePath(); ctx.fill();

    // 42m 动态水面线（带白光描边）
    ctx.strokeStyle = "rgba(255,255,255,0.75)"; ctx.lineWidth = 4.5;
    ctx.beginPath(); ctx.moveTo(-220, curWaterY); ctx.lineTo(-26, curWaterY); ctx.stroke();
    ctx.strokeStyle = AK.blue; ctx.lineWidth = 2.6;
    ctx.beginPath(); ctx.moveTo(-220, curWaterY); ctx.lineTo(-26, curWaterY); ctx.stroke();

    // 30m 原水位细虚标尺线
    ctx.strokeStyle = "rgba(15,23,42,0.55)"; ctx.lineWidth = 1.6; ctx.setLineDash([6, 5]);
    ctx.beginPath(); ctx.moveTo(-220, y30); ctx.lineTo(220, y30); ctx.stroke();
    ctx.setLineDash([]);
    if (showLevels !== false) {
      aralHaloText("42m ↑", -216, y42 - 14, "900 20px Consolas,monospace", AK.blue, "left", "middle", 5);
      aralHaloText("30m 原水位", -216, y30 - 12, "800 18px " + FONT, AK.ink, "left", "middle", 5);
    }

    // 右侧南咸海干涸盐滩基线（纯工程细线）
    ctx.strokeStyle = "#8A5A2B"; ctx.lineWidth = 1.8; ctx.setLineDash([4, 4]);
    ctx.beginPath(); ctx.moveTo(52, 50); ctx.lineTo(220, 50); ctx.stroke();
    ctx.setLineDash([]);

    // 中央梯形土石+混凝土大坝断面（克制写实线条+斜影线，去白卡）
    ctx.fillStyle = "rgba(71,85,105,0.74)"; ctx.strokeStyle = "#0F172A"; ctx.lineWidth = 2.2;
    ctx.beginPath();
    ctx.moveTo(-62, bedY); ctx.lineTo(-22, -52); ctx.lineTo(20, -52); ctx.lineTo(66, bedY);
    ctx.closePath(); ctx.fill(); ctx.stroke();
    // 坝体斜向工程剖面影线
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(-62, bedY); ctx.lineTo(-22, -52); ctx.lineTo(20, -52); ctx.lineTo(66, bedY);
    ctx.closePath(); ctx.clip();
    ctx.strokeStyle = "rgba(248,250,252,0.22)"; ctx.lineWidth = 1.1;
    for (var hx = -90; hx <= 90; hx += 12) {
      ctx.beginPath(); ctx.moveTo(hx, bedY); ctx.lineTo(hx + 34, -56); ctx.stroke();
    }
    ctx.restore();
    // 坝心防渗黏土芯墙线条
    ctx.fillStyle = "rgba(30,41,59,0.68)";
    ctx.beginPath();
    ctx.moveTo(-14, bedY); ctx.lineTo(-7, -50); ctx.lineTo(7, -50); ctx.lineTo(14, bedY);
    ctx.closePath(); ctx.fill();
    // 混凝土溢洪闸墩与升降钢闸门细线
    ctx.fillStyle = "rgba(226,232,240,0.88)"; ctx.strokeStyle = "#0F172A"; ctx.lineWidth = 1.8;
    ctx.fillRect(-10, -64, 20, 22); ctx.strokeRect(-10, -64, 20, 22);
    ctx.strokeStyle = AK.amberLine; ctx.lineWidth = 3.2;
    ctx.beginPath(); ctx.moveTo(0, -68); ctx.lineTo(0, -38); ctx.stroke();

    // 底部工程基岩基准线（纯线条，无灰白底块）
    ctx.strokeStyle = "rgba(255,255,255,0.65)"; ctx.lineWidth = 4.2;
    ctx.beginPath(); ctx.moveTo(-220, bedY); ctx.lineTo(220, bedY); ctx.stroke();
    ctx.strokeStyle = "#1E293B"; ctx.lineWidth = 2.2;
    ctx.beginPath(); ctx.moveTo(-220, bedY); ctx.lineTo(220, bedY); ctx.stroke();

    // 清晰深色无框分区标注（左/中/右拉足间距，绝不贴字撞字）
    var fsB = showLevels !== false ? 19 : 20;
    aralHaloText("北咸海 · 蓄水", -220, 94, "800 " + fsB + "px " + FONT, AK.teal, "left", "middle", 5);
    aralHaloText("13km 坝体", 0, 94, "800 " + fsB + "px " + FONT, AK.ink, "center", "middle", 5);
    aralHaloText("南咸海 · 干涸", 220, 94, "800 " + fsB + "px " + FONT, AK.crimson, "right", "middle", 5);
    ctx.restore();
  }

  function drawSaltStrataPlate(cx, cy, sc, p) {
    // 湖底盐漠地层剖面（统一纯白底卡片，清晰锐利）
    ctx.save();
    ctx.translate(Math.round(cx), Math.round(cy));
    ctx.scale(sc, sc);
    aralWhiteCard(-212, -94, 424, 188, AK.amberLine, "top");
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 23px " + FONT; ctx.fillStyle = AK.ink;
    ctx.fillText("干涸湖底盐漠剖面", -188, -62);

    var layers = [
      { y: -38, h: 26, fill: "rgba(241,245,249,0.88)", stroke: "#64748B", name: "白色盐壳结晶", col: AK.ink },
      { y: -12, h: 32, fill: "rgba(214,197,179,0.88)", stroke: "#92400E", name: "农药残留淤泥", col: AK.crimson },
      { y: 20,  h: 44, fill: "rgba(196,172,138,0.88)", stroke: "#786244", name: "干涸古湖底黏土", col: AK.amber }
    ];
    layers.forEach(function (ly, i) {
      var a = seg(p, 0.1 + i * 0.16, 0.28 + i * 0.16);
      ctx.fillStyle = ly.fill; ctx.fillRect(-190, ly.y, 166, ly.h);
      ctx.strokeStyle = ly.stroke; ctx.lineWidth = 1.4; ctx.strokeRect(-190, ly.y, 166, ly.h);
      if (a > 0.02) {
        ctx.save(); ctx.globalAlpha = a;
        var my = ly.y + ly.h / 2;
        ctx.strokeStyle = "rgba(255,255,255,0.8)"; ctx.lineWidth = 3.5;
        ctx.beginPath(); ctx.moveTo(-24, my); ctx.lineTo(14, my); ctx.stroke();
        ctx.strokeStyle = ly.col; ctx.lineWidth = 1.8;
        ctx.beginPath(); ctx.moveTo(-24, my); ctx.lineTo(14, my); ctx.stroke();
        aralHaloText(ly.name, 22, my + 1, "800 22px " + FONT, ly.col, "left", "middle", 5);
        ctx.restore();
      }
    });
    ctx.restore();
  }

  // ============================================================================
  // 18 个 EP12 返工镜头组件（统一地图+统一锚点系+证据节点连线+无白卡锁屏深色粗字）
  // ============================================================================

  // 精致纪实渔船小角标徽章（仅在第一句说船时锚定穆伊纳克沙地，克制高级、绝不骑压湖岸）
  function drawShipBadge(cx, cy, alpha) {
    if (alpha <= 0.02) return;
    ctx.save(); ctx.globalAlpha = alpha;
    ctx.translate(Math.round(cx), Math.round(cy));
    // 圆形白底徽章 + 轻阴影 + 细金红环
    ctx.shadowColor = "rgba(15,23,42,0.24)"; ctx.shadowBlur = 14; ctx.shadowOffsetY = 5;
    ctx.fillStyle = "rgba(255,255,255,0.97)";
    ctx.beginPath(); ctx.arc(0, 0, 30, 0, 7); ctx.fill();
    ctx.shadowBlur = 0; ctx.shadowOffsetY = 0;
    ctx.strokeStyle = AK.crimsonLine; ctx.lineWidth = 2.4;
    ctx.stroke();
    // 极简纪实渔船侧影图标（深蓝钢灰 + 锈褐船底，干净高级）
    ctx.fillStyle = "#1E293B";
    ctx.beginPath();
    ctx.moveTo(-19, 3); ctx.lineTo(20, 1); ctx.lineTo(14, 12); ctx.lineTo(-14, 12); ctx.closePath();
    ctx.fill();
    ctx.fillStyle = "#9A3412";
    ctx.fillRect(-14, 9, 28, 3.5);
    // 驾驶舱与桅杆
    ctx.fillStyle = "#334155";
    ctx.fillRect(-10, -7, 11, 10);
    ctx.fillStyle = "#FFFFFF";
    ctx.fillRect(-7, -4, 5, 3.5);
    ctx.strokeStyle = "#1E293B"; ctx.lineWidth = 2.0;
    ctx.beginPath(); ctx.moveTo(6, 2); ctx.lineTo(6, -15); ctx.moveTo(6, -12); ctx.lineTo(15, -5); ctx.stroke();
    ctx.restore();
  }

  // 1-1 钩子：沿1960古湖水位线划一圈框定范围 + 穆伊纳克雷达点与精致小船徽章 + 150km 测距
  DRAW.aral_ship_hook = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SHORE_1960, ease(seg(p, 0.25, 0.65)) * 0.78, "hist");
    // 开场沿1960水位线绕湖划一圈，让观众跟着视线看清这片海原来的范围
    aralShoreTrace(ARAL_GEO.SHORE_1960, seg(p, 0.05, 0.54), AK.blue, 3.2, 0.92);
    aralWaterShore(ARAL_GEO.WEST_2007, 0.90, "active");

    // 穆伊纳克雷达定位点 + 第一句说船时的精致小船徽章（位于沙地锚点上方，远离湖岸）
    var ba = ease(seg(p, 0.04, 0.22));
    var mp = aralRadarPin(ARAL_GEO.MOYNAQ, AK.crimsonLine, t, ba);
    if (mp) {
      drawShipBadge(mp.x + 42, mp.y - 42, ba);
    }
    var wp = mapProject([58.52, 44.78]);
    var dp = ease(seg(p, 0.28, 0.56));
    if (mp && dp > 0.02) {
      ctx.save(); ctx.globalAlpha = dp;
      ctx.strokeStyle = "rgba(255,255,255,0.88)"; ctx.lineWidth = 4.5; ctx.setLineDash([8, 6]);
      ctx.beginPath(); ctx.moveTo(mp.x, mp.y); ctx.lineTo(lerp(mp.x, wp.x, dp), lerp(mp.y, wp.y, dp)); ctx.stroke();
      ctx.strokeStyle = AK.crimsonLine; ctx.lineWidth = 2.4;
      ctx.beginPath(); ctx.moveTo(mp.x, mp.y); ctx.lineTo(lerp(mp.x, wp.x, dp), lerp(mp.y, wp.y, dp)); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = AK.blue; ctx.beginPath(); ctx.arc(wp.x, wp.y, 5.5, 0, 7); ctx.fill();
      ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 2; ctx.stroke();
      ctx.restore();
    }

    aralAnchorTag(ARAL_GEO.MOYNAQ, 120, 680, "穆伊纳克 · 沙漠腹地", "昔日咸海南岸第一渔港 · 锈船遗迹", AK.crimsonLine, ease(seg(p, 0.14, 0.34)));

    // cue 2：150 km 高对比白底大字卡
    aralHeroNum("150", "km", "离最近的水面", 1220, 405, "left", AK.amber, ease(seg(p, 0.40, 0.56)), 132);
    aralChrome(0, 0);
  };

  // 1-2 海退走 + 便宜棉T账单（彻底撤掉手绘船 + 白底深字 + 白底账单卡）
  DRAW.aral_recede_bill = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SHORE_1960, 0.85, "hist");
    var rec = ease(seg(p, 0.04, 0.44));
    aralWaterShore(ARAL_GEO.SOUTH_1987, (1 - rec * 0.6) * 0.78, "active");
    aralWaterShore(ARAL_GEO.SOUTH_1998, seg(rec, 0.22, 0.78) * 0.72, "active");
    aralWaterShore(ARAL_GEO.WEST_2007, seg(rec, 0.48, 1.0) * 0.92, "active");
    aralRadarPin(ARAL_GEO.MOYNAQ, AK.amberLine, t, 1 - ease(seg(p, 0.35, 0.50)));

    // 00:08 阶段：深色粗字+白底衬条（手机小屏清晰不糊底）
    var h1 = ease(seg(p, 0.06, 0.20)) * (1 - ease(seg(p, 0.42, 0.52)));
    aralHeadline("海，自己退走了", "1960 → 2007 真实湖岸持续收缩", 130, 390, "left", AK.ink, h1, 46);

    // 00:12-18 阶段：纯白底棉田账单卡 + 清晰深红问句
    var ba = ease(seg(p, 0.44, 0.58));
    if (ba > 0.02) {
      ctx.save(); ctx.globalAlpha = ba;
      drawCottonLedger(1460, 385, 0.96, p, false);
      ctx.restore();
      aralHeadline("便宜棉 T 恤的代价", "这笔账，谁来付？", 1460, 690, "center", AK.crimson, ba, 44);
    }
    aralChrome(0, 1);
  };

  // 1-3 北咸海伏笔
  DRAW.aral_north_tease = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SHORE_1960, 0.75, "hist");
    aralWaterShore(ARAL_GEO.NORTH_2008, ease(seg(p, 0.10, 0.48)), "active");
    aralChain(1, 1.0, AK.teal);
    // 虚线伏笔引向北咸海
    var p0 = mapProject(ARAL_NODES[1].ll), pN = mapProject(ARAL_GEO.NORTH_CENTER);
    var tp = ease(seg(p, 0.14, 0.52));
    ctx.save();
    ctx.strokeStyle = AK.teal; ctx.lineWidth = 2.6; ctx.setLineDash([8, 6]);
    ctx.beginPath(); ctx.moveTo(p0.x, p0.y); ctx.lineTo(lerp(p0.x, pN.x, tp), lerp(p0.y, pN.y, tp)); ctx.stroke();
    ctx.setLineDash([]); ctx.restore();

    aralAnchorTag(ARAL_GEO.NORTH_CENTER, 1260, 215, "北咸海 · 反转伏笔", "几十年后，又活过来了", AK.teal, ease(seg(p, 0.24, 0.48)));
    aralHeadline("同一片海的北边", "为什么几十年后又活过来了？", 960, 745, "center", AK.ink, ease(seg(p, 0.36, 0.60)), 46);
    aralChrome(0, 1);
  };

  // 2-1 世界第四大湖 68,000km² & 三万人饭碗（沿1960水位线绕湖划一圈框定范围）
  DRAW.aral_flyin_origin = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SHORE_1960, ease(seg(p, 0.22, 0.48)), "active");
    // 说到这片海（世界第四大湖）时，沿真实1960水位线绕湖一圈，引导观众视线
    aralShoreTrace(ARAL_GEO.SHORE_1960, seg(p, 0.04, 0.40), "#0284C7", 3.8, 1.0);
    aralChain(2, seg(p, 0.06, 0.30), AK.blue);
    var countryFade = 1 - ease(seg(p, 0.56, 0.64));
    aralAnchorTag([60.6, 47.0], 1320, 155, "哈萨克斯坦", "KAZAKHSTAN", AK.muted, ease(seg(p, 0.08, 0.24)) * countryFade);
    aralAnchorTag([59.2, 43.2], 1320, 695, "乌兹别克斯坦", "UZBEKISTAN", AK.muted, ease(seg(p, 0.14, 0.30)) * countryFade);

    // 阶段1：68,000 km²（清晰白底卡，绝不糊底）
    var a1 = ease(seg(p, 0.28, 0.40)) * (1 - ease(seg(p, 0.58, 0.66)));
    aralHeroNum("68,000", "km²", "世界第四大湖 · 1960", 130, 440, "left", AK.amber, a1, 108);

    // 阶段2：30,000 人 + 南北两港
    var a2 = ease(seg(p, 0.62, 0.74));
    if (a2 > 0.02) {
      aralAnchorTag(ARAL_GEO.ARALSK, 1320, 260, "阿拉尔斯克港", "北岸渔业重镇", AK.blue, a2);
      aralAnchorTag(ARAL_GEO.MOYNAQ, 1320, 590, "穆伊纳克港", "南岸渔业重镇", AK.blue, a2);
      aralHeroNum("30,000", "人", "渔业饭碗 · 约一座县城", 130, 440, "left", AK.teal, a2, 108);
    }
    aralChrome(1, 2);
  };

  // 2-2 两河改道浇棉花（大幅拉远推镜头 + 全水系在视野内 + 改道后自动收起蓝色入湖箭头）
  DRAW.aral_river_divert = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SHORE_1960, 0.82, "hist");
    aralWaterShore(ARAL_GEO.WEST_2007, 0.85, "active");

    // 阶段1 (p < 0.48)：蓝色两河入湖；阶段2 (p >= 0.42)：切换改道抽水，蓝色入湖箭头收起、主干变细变淡表示截流
    var rp = ease(seg(p, 0.02, 0.34));
    var divertFade = ease(seg(p, 0.42, 0.56));
    var showBlueArrow = divertFade < 0.35;
    ctx.save();
    ctx.globalAlpha = lerp(1.0, 0.38, divertFade);
    aralRiver(ARAL_GEO.SYR_DARYA, rp, AK.blue, lerp(4.8, 2.8, divertFade), showBlueArrow);
    aralRiver(ARAL_GEO.AMU_DARYA, rp, AK.blue, lerp(4.8, 2.8, divertFade), showBlueArrow);
    ctx.restore();

    // 河流标签在阶段1快速清晰显现，阶段2改道时淡出，避免与灌区标签挤在一起
    var riverTagA = ease(seg(p, 0.04, 0.16)) * (1 - ease(seg(p, 0.44, 0.56)));
    aralAnchorTag([63.50, 45.55], 1320, 140, "锡尔河 · SYR DARYA", "北侧入湖命脉", AK.blue, riverTagA);
    aralAnchorTag([61.80, 42.05], 1300, 665, "阿姆河 · AMU DARYA", "南侧入湖命脉", AK.blue, riverTagA);

    // 阶段2：改道灌溉渠（全部在视野内，橙色抽水箭头清晰生长）
    var cp = ease(seg(p, 0.40, 0.86));
    if (cp > 0.02) {
      ARAL_GEO.CANALS.forEach(function (cPath) {
        aralRiver(cPath, cp, AK.amberLine, 3.6, true);
      });
      var ma = ease(seg(p, 0.48, 0.64));
      aralHeadline("1960s 两河改道浇棉田", "截断入湖命脉 · 棉花出口换外汇", 130, 330, "left", AK.amber, ma, 44);
      aralAnchorTag([60.50, 42.65], 130, 560, "灌溉总干渠", "河水被抽往中亚棉田", AK.amberLine, ma);
    }
    aralChrome(1, 3);
  };

  // 2-3 账面盈利，计划书没算湖的代价
  DRAW.aral_ledger_blindspot = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SHORE_1960, 0.82, "hist");
    aralWaterShore(ARAL_GEO.SOUTH_1987, 0.72, "active");
    aralChain(3, 1.0, AK.crimsonLine);

    var la = ease(seg(p, 0.05, 0.22));
    ctx.save(); ctx.globalAlpha = la;
    drawCottonLedger(420, 480, 1.08, p, false);
    ctx.restore();

    var da = ease(seg(p, 0.48, 0.68));
    if (da > 0.02) {
      var pt = mapProject(ARAL_GEO.ARAL);
      ctx.save(); ctx.globalAlpha = da;
      ctx.strokeStyle = "rgba(255,255,255,0.8)"; ctx.lineWidth = 4; ctx.setLineDash([8, 6]);
      ctx.beginPath(); ctx.moveTo(600, 588); ctx.lineTo(lerp(600, pt.x, da), lerp(588, pt.y, da)); ctx.stroke();
      ctx.strokeStyle = AK.crimsonLine; ctx.lineWidth = 2.2;
      ctx.beginPath(); ctx.moveTo(600, 588); ctx.lineTo(lerp(600, pt.x, da), lerp(588, pt.y, da)); ctx.stroke();
      ctx.setLineDash([]); ctx.restore();
      aralHeadline("只算了棉花产量", "没算湖的代价", 1420, 455, "center", AK.crimson, da, 48);
    }
    aralChrome(1, 3);
  };

  // 3-1 1987 裂成南北两半
  DRAW.aral_split_1987 = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SHORE_1960, 0.75, "hist");
    aralWaterShore(ARAL_GEO.NORTH_1987, 0.90, "active");
    aralWaterShore(ARAL_GEO.SOUTH_1987, 0.78, "active");
    aralChain(4, seg(p, 0.06, 0.30), AK.crimsonLine);

    var fp = ease(seg(p, 0.22, 0.62));
    var pA = mapProject([59.55, 46.12]), pB = mapProject([61.25, 46.06]);
    ctx.save();
    ctx.strokeStyle = "rgba(255,255,255,0.85)"; ctx.lineWidth = 6; ctx.setLineDash([10, 7]);
    ctx.beginPath(); ctx.moveTo(pA.x, pA.y); ctx.lineTo(lerp(pA.x, pB.x, fp), lerp(pA.y, pB.y, fp)); ctx.stroke();
    ctx.strokeStyle = AK.crimsonLine; ctx.lineWidth = 3.2;
    ctx.beginPath(); ctx.moveTo(pA.x, pA.y); ctx.lineTo(lerp(pA.x, pB.x, fp), lerp(pA.y, pB.y, fp)); ctx.stroke();
    ctx.setLineDash([]); ctx.restore();

    aralHeroNum("1987", "年", "咸海拦腰裂成南北两半", 130, 340, "left", AK.amber, ease(seg(p, 0.06, 0.26)), 118);
    aralAnchorTag(ARAL_GEO.NORTH_CENTER, 1300, 210, "北咸海（小咸海）", "独立于南侧盆地", AK.teal, ease(seg(p, 0.34, 0.56)));
    aralAnchorTag(ARAL_GEO.SOUTH_CENTER, 1300, 610, "南咸海（大咸海）", "继续加速蒸发", AK.crimsonLine, ease(seg(p, 0.42, 0.64)));
    aralChrome(2, 4);
  };

  // 3-2 年表翻牌：1998-2007 跌到不到一成（彻底砍掉PPT白卡！细线直接生长在地图上+年代节点落点）
  DRAW.aral_collapse_curve = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SHORE_1960, 0.78, "hist");
    // 真实年代岸线动画收缩：1987 -> 1998 -> 2007
    if (p < 0.34) {
      aralWaterShore(ARAL_GEO.NORTH_1987, 0.88, "active");
      aralWaterShore(ARAL_GEO.SOUTH_1987, 0.78, "active");
    } else if (p < 0.64) {
      aralWaterShore(ARAL_GEO.NORTH_2003, 0.88, "active");
      aralWaterShore(ARAL_GEO.SOUTH_1998, 0.82, "active");
    } else {
      aralWaterShore(ARAL_GEO.NORTH_2008, 0.90, "active");
      aralWaterShore(ARAL_GEO.WEST_2007, 0.88, "active");
      aralWaterShore(ARAL_GEO.EAST_2007, 0.76, "active");
    }
    aralChain(4, 1.0, AK.crimsonLine);

    // 右侧纯白底数据卡片（恢复上一版高质感白底折线图，绝不透明糊底）
    var ca = ease(seg(p, 0.05, 0.20));
    var cardX = 1045, cardY = 175, cardW = 765, cardH = 575;
    var gx0 = 1140, gx1 = 1755, gy0 = 295, gy1 = 665;
    ctx.save(); ctx.globalAlpha = ca;

    aralWhiteCard(cardX, cardY, cardW, cardH, AK.crimsonLine, "top");

    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 32px " + FONT; ctx.fillStyle = AK.ink;
    ctx.fillText("咸海水面面积坍塌曲线", cardX + 36, cardY + 46);
    ctx.font = "700 20px " + FONT; ctx.fillStyle = AK.muted;
    ctx.fillText("1960 基准 68,000 km² = 100%", cardX + 36, cardY + 80);

    // 细网格线与深色L坐标轴
    ctx.strokeStyle = "rgba(15,23,42,0.12)"; ctx.lineWidth = 1.2; ctx.setLineDash([5, 5]);
    [0, 0.25, 0.5, 0.75, 1].forEach(function (f) {
      var yy = Math.round(lerp(gy1, gy0, f));
      ctx.beginPath(); ctx.moveTo(gx0, yy); ctx.lineTo(gx1, yy); ctx.stroke();
      ctx.textAlign = "right"; ctx.textBaseline = "middle";
      ctx.font = "700 18px Consolas,monospace"; ctx.fillStyle = AK.muted;
      ctx.fillText(Math.round(f * 100) + "%", gx0 - 12, yy + 1);
    });
    ctx.setLineDash([]);
    ctx.strokeStyle = "rgba(15,23,42,0.55)"; ctx.lineWidth = 2.0;
    ctx.beginPath(); ctx.moveTo(gx0, gy0); ctx.lineTo(gx0, gy1); ctx.lineTo(gx1, gy1); ctx.stroke();

    var pts = [
      { u: 0.00, v: 1.00, yr: "1960", lb: "" },
      { u: 0.52, v: 0.62, yr: "1987", lb: "62%" },
      { u: 0.76, v: 0.42, yr: "1998", lb: "42%" },
      { u: 1.00, v: 0.09, yr: "2007", lb: "<10%" }
    ];
    var prog = ease(seg(p, 0.12, 0.80));
    var curPts = [];
    for (var i = 0; i < pts.length; i++) {
      var px = lerp(gx0, gx1, pts[i].u), py = lerp(gy1, gy0, pts[i].v);
      if (pts[i].u <= prog) curPts.push({ x: px, y: py });
      else if (i > 0 && pts[i - 1].u < prog) {
        var f2 = (prog - pts[i - 1].u) / (pts[i].u - pts[i - 1].u);
        curPts.push({ x: lerp(lerp(gx0, gx1, pts[i - 1].u), px, f2), y: lerp(lerp(gy1, gy0, pts[i - 1].v), py, f2) });
        break;
      }
    }
    if (curPts.length >= 2) {
      var ag = ctx.createLinearGradient(0, gy0, 0, gy1);
      ag.addColorStop(0, "rgba(185,28,28,0.22)"); ag.addColorStop(1, "rgba(185,28,28,0.02)");
      ctx.fillStyle = ag; ctx.beginPath();
      ctx.moveTo(curPts[0].x, gy1);
      curPts.forEach(function (q) { ctx.lineTo(q.x, q.y); });
      ctx.lineTo(curPts[curPts.length - 1].x, gy1); ctx.closePath(); ctx.fill();
      // 细线带白光底层，地图上清晰生长
      ctx.strokeStyle = "rgba(255,255,255,0.82)"; ctx.lineWidth = 7.2; ctx.lineCap = "round"; ctx.lineJoin = "round";
      ctx.beginPath();
      curPts.forEach(function (q, idx) { if (idx === 0) ctx.moveTo(q.x, q.y); else ctx.lineTo(q.x, q.y); });
      ctx.stroke();
      ctx.strokeStyle = AK.crimsonLine; ctx.lineWidth = 3.8;
      ctx.beginPath();
      curPts.forEach(function (q, idx) { if (idx === 0) ctx.moveTo(q.x, q.y); else ctx.lineTo(q.x, q.y); });
      ctx.stroke();
    }
    pts.forEach(function (pt) {
      var px = Math.round(lerp(gx0, gx1, pt.u)), py = Math.round(lerp(gy1, gy0, pt.v));
      // 垂直细落点线
      if (prog >= pt.u - 0.01 && pt.u > 0) {
        ctx.strokeStyle = "rgba(15,23,42,0.28)"; ctx.lineWidth = 1.2; ctx.setLineDash([3, 4]);
        ctx.beginPath(); ctx.moveTo(px, py + 8); ctx.lineTo(px, gy1); ctx.stroke();
        ctx.setLineDash([]);
      }
      aralHaloText(pt.yr, px, gy1 + 30, "800 22px Consolas,monospace", AK.ink, "center", "middle", 5);
      if (prog >= pt.u - 0.01) {
        ctx.fillStyle = pt.yr === "2007" ? AK.crimsonLine : AK.amberLine;
        ctx.beginPath(); ctx.arc(px, py, pt.yr === "2007" ? 9 : 6.5, 0, 7); ctx.fill();
        ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 2.6; ctx.stroke();
        if (pt.lb) {
          var isEnd = pt.yr === "2007";
          aralHaloText(
            pt.lb,
            isEnd ? px - 14 : px + 4,
            py - (isEnd ? 36 : 24),
            "900 " + (isEnd ? "40px " : "25px ") + FONT,
            isEnd ? AK.crimson : AK.ink,
            isEnd ? "right" : "center",
            "middle",
            isEnd ? 7 : 5.5
          );
        }
      }
    });
    ctx.restore();
    aralChrome(2, 4);
  };

  // 3-3 2014 东盆地干透 + 60,000km² 咸海沙漠
  DRAW.aral_dry_2014 = function (p, t) {
    aralBg(p, t);
    var splitX = Math.round(lerp(W * 0.72, W * 0.28, ease(seg(p, 0.08, 0.54))));
    ctx.save();
    ctx.beginPath(); ctx.rect(0, 0, splitX, H); ctx.clip();
    aralWaterShore(ARAL_GEO.SHORE_1960, 0.80, "active");
    ctx.restore();
    aralWaterShore(ARAL_GEO.WEST_2007, 0.85, "active");
    aralWaterShore(ARAL_GEO.NORTH_2008, 0.88, "active");
    aralChain(4, 1.0, AK.amberLine);

    // 清晰卷帘细线 + 顶部无白卡深色对比标签
    ctx.save();
    ctx.strokeStyle = "rgba(255,255,255,0.75)"; ctx.lineWidth = 5;
    ctx.beginPath(); ctx.moveTo(splitX, 130); ctx.lineTo(splitX, H - 155); ctx.stroke();
    ctx.strokeStyle = AK.ink; ctx.lineWidth = 2.4;
    ctx.beginPath(); ctx.moveTo(splitX, 130); ctx.lineTo(splitX, H - 155); ctx.stroke();
    aralHaloText("1960 水面", splitX - 16, 168, "900 24px " + FONT, AK.blue, "right", "middle", 5.5);
    aralHaloText("2014 干透盐漠", splitX + 16, 168, "900 24px " + FONT, AK.amber, "left", "middle", 5.5);
    ctx.restore();

    var da = ease(seg(p, 0.46, 0.64));
    if (da > 0.02) {
      aralHeroNum("60,000", "km²", "咸海沙漠 · 2014 东盆地首次干透", 1120, 350, "left", AK.amber, da, 108);
      ctx.save(); ctx.globalAlpha = da;
      drawSaltStrataPlate(1355, 650, 1.05, seg(p, 0.48, 0.92));
      ctx.restore();
    }
    aralChrome(2, 4);
  };

  // 3-4 反直觉问题（沿南北岸线分别划圈框定范围）
  DRAW.aral_paradox_question = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SHORE_1960, 0.65, "hist");
    aralWaterShore(ARAL_GEO.SOUTH_1987, 0.85, "dry");
    aralWaterShore(ARAL_GEO.NORTH_2008, 0.94, "active");
    aralShoreTrace(ARAL_GEO.SOUTH_1987, seg(p, 0.06, 0.42), AK.crimsonLine, 3.0, 0.88);
    aralShoreTrace(ARAL_GEO.NORTH_2008, seg(p, 0.24, 0.62), AK.teal, 3.4, 0.96);

    aralAnchorTag(ARAL_GEO.NORTH_CENTER, 1280, 215, "北咸海", "偏偏被救活了", AK.teal, ease(seg(p, 0.24, 0.46)));
    aralAnchorTag(ARAL_GEO.SOUTH_CENTER, 1280, 610, "南咸海", "继续干涸成沙漠", AK.crimsonLine, ease(seg(p, 0.14, 0.36)));
    aralHeadline("同样被截断了河水", "为什么有人偏偏把其中一半救活了？", 130, 445, "left", AK.ink, ease(seg(p, 0.26, 0.48)), 44);
    aralChrome(2, 5);
  };

  // 4-1 盐度飙升 >100g/L（恢复纯白底数据卡片，清晰锐利绝不透明糊底）
  DRAW.aral_salinity_spike = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SOUTH_1987, 0.85, "dry");
    aralWaterShore(ARAL_GEO.WEST_2007, 0.88, "active");
    aralChain(6, seg(p, 0.06, 0.32), AK.crimsonLine);

    var ca = ease(seg(p, 0.08, 0.24));
    var cx0 = 1145, cy0 = 180, cw = 650, ch = 555;
    ctx.save(); ctx.globalAlpha = ca;
    aralWhiteCard(cx0, cy0, cw, ch, AK.crimsonLine, "top");

    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 32px " + FONT; ctx.fillStyle = AK.ink;
    ctx.fillText("南咸海含盐量飙升", cx0 + 36, cy0 + 48);
    ctx.font = "700 20px " + FONT; ctx.fillStyle = AK.muted;
    ctx.fillText("水体萎缩 · 盐度达到正常海水 3 倍以上", cx0 + 36, cy0 + 82);

    var baseY = cy0 + 412, topY = cy0 + 140, span = baseY - topY;
    var prog = ease(seg(p, 0.16, 0.70));

    var hSea = Math.round(span * 0.32);
    ctx.fillStyle = "#0369A1"; ctx.fillRect(cx0 + 110, baseY - hSea, 130, hSea);
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "900 30px Consolas,monospace"; ctx.fillStyle = AK.blue;
    ctx.fillText("35 g/L", cx0 + 175, baseY - hSea - 24);
    ctx.font = "800 24px " + FONT; ctx.fillStyle = AK.ink;
    ctx.fillText("正常海水", cx0 + 175, baseY + 32);

    var hAral = Math.round(span * lerp(0.10, 0.94, prog));
    ctx.fillStyle = "#B91C1C"; ctx.fillRect(cx0 + 375, baseY - hAral, 130, hAral);
    if (prog > 0.58) {
      ctx.font = "900 38px Consolas,monospace"; ctx.fillStyle = AK.crimson;
      ctx.fillText(">100 g/L", cx0 + 440, baseY - hAral - 26);
    }
    ctx.font = "800 24px " + FONT; ctx.fillStyle = AK.ink;
    ctx.fillText("南咸海（约 3 倍）", cx0 + 440, baseY + 32);

    ctx.strokeStyle = "rgba(15,23,42,0.45)"; ctx.lineWidth = 2.0;
    ctx.beginPath(); ctx.moveTo(cx0 + 52, baseY); ctx.lineTo(cx0 + cw - 52, baseY); ctx.stroke();

    var fa = ease(seg(p, 0.62, 0.78));
    if (fa > 0.02) {
      ctx.globalAlpha = fa;
      ctx.fillStyle = "rgba(254,226,226,0.95)";
      ctx.beginPath(); ctx.roundRect(cx0 + 52, cy0 + 474, cw - 104, 52, 6); ctx.fill();
      ctx.font = "900 26px " + FONT; ctx.fillStyle = AK.crimson;
      ctx.fillText("本土鱼类大批绝迹", cx0 + cw / 2, cy0 + 500);
    }
    ctx.restore();
    aralChrome(3, 6);
  };

  // 4-2 盐尘与农药吹回农田村庄（彻底删除几何虚线圈！改真实湖岸/盐漠范围+风向细线/尘粒沿线吹向农田村庄）
  DRAW.aral_salt_dust = function (p, t) {
    aralBg(p, t);
    // 真实古湖盆干涸盐漠范围（柔和实边非虚线圈）+ 残余真实水体（清晰露出干透盐漠）
    aralWaterShore(ARAL_GEO.SHORE_1960, 0.90, "saltbasin");
    aralWaterShore(ARAL_GEO.WEST_2007, 0.90, "active");
    aralWaterShore(ARAL_GEO.NORTH_2008, 0.90, "active");
    aralChain(6, 1.0, AK.amberLine);

    // 干涸东/南盐漠地表细盐碱颗粒纹理（锚定真实暴露湖底范围，无几何圆罩）
    ctx.save();
    for (var si = 0; si < 42; si++) {
      var slon = 59.35 + rnd(si * 7 + 1) * 1.85;
      var slat = 44.05 + rnd(si * 13 + 3) * 1.55;
      var spt = mapProject([slon, slat]);
      ctx.fillStyle = si % 3 === 0 ? "rgba(255,251,235,0.52)" : "rgba(180,83,9,0.22)";
      ctx.beginPath(); ctx.arc(spt.x, spt.y, 1.6 + rnd(si * 5) * 2.0, 0, 7); ctx.fill();
    }
    ctx.restore();

    // 多股真实风向细曲线 + 沿线飘移盐尘粒子（从暴露盐漠吹向周边农田、牧场、村庄）
    var windStreams = [
      { from: [60.20, 45.35], ctrl: [58.75, 44.65], to: [57.60, 43.45] },
      { from: [59.85, 44.90], ctrl: [58.55, 44.15], to: [57.85, 43.05] },
      { from: [60.45, 44.95], ctrl: [59.85, 43.65], to: [59.15, 42.45] },
      { from: [60.05, 44.50], ctrl: [59.55, 43.40], to: [58.85, 42.55] },
      { from: [60.75, 44.85], ctrl: [61.25, 43.75], to: [61.45, 42.65] },
      { from: [60.40, 44.30], ctrl: [60.85, 43.45], to: [61.15, 42.40] }
    ];
    var wp = ease(seg(p, 0.08, 0.78));
    function quadPt(a, c, b, u) {
      var inv = 1 - u;
      return {
        x: inv * inv * a.x + 2 * inv * u * c.x + u * u * b.x,
        y: inv * inv * a.y + 2 * inv * u * c.y + u * u * b.y
      };
    }
    windStreams.forEach(function (ws, idx) {
      var p0 = mapProject(ws.from), pc = mapProject(ws.ctrl), p1 = mapProject(ws.to);
      var steps = 24, maxS = Math.max(2, Math.floor(steps * wp));
      ctx.save();
      // 柔和盐尘薄烟痕（细轻羽化，不画粗硬管）
      var g = ctx.createLinearGradient(p0.x, p0.y, p1.x, p1.y);
      g.addColorStop(0, "rgba(180,83,9,0.04)");
      g.addColorStop(0.30, "rgba(180,83,9,0.18)");
      g.addColorStop(0.75, "rgba(180,83,9,0.12)");
      g.addColorStop(1, "rgba(180,83,9,0.02)");
      ctx.strokeStyle = g; ctx.lineWidth = 18; ctx.lineCap = "round";
      ctx.beginPath();
      for (var k = 0; k <= maxS; k++) {
        var q = quadPt(p0, pc, p1, (k / steps));
        if (k === 0) ctx.moveTo(q.x, q.y); else ctx.lineTo(q.x, q.y);
      }
      ctx.stroke();

      // 细风向流线
      ctx.strokeStyle = "rgba(138,59,8,0.82)"; ctx.lineWidth = 1.9;
      ctx.beginPath();
      for (var k2 = 0; k2 <= maxS; k2++) {
        var q2 = quadPt(p0, pc, p1, (k2 / steps));
        if (k2 === 0) ctx.moveTo(q2.x, q2.y); else ctx.lineTo(q2.x, q2.y);
      }
      ctx.stroke();

      // 末端克制小风向箭羽
      if (wp > 0.25) {
        var qTip = quadPt(p0, pc, p1, wp);
        var qPre = quadPt(p0, pc, p1, Math.max(0, wp - 0.05));
        var ang = Math.atan2(qTip.y - qPre.y, qTip.x - qPre.x);
        ctx.strokeStyle = AK.amber; ctx.lineWidth = 2.2;
        ctx.beginPath();
        ctx.moveTo(qTip.x - Math.cos(ang - 0.5) * 10, qTip.y - Math.sin(ang - 0.5) * 10);
        ctx.lineTo(qTip.x, qTip.y);
        ctx.lineTo(qTip.x - Math.cos(ang + 0.5) * 10, qTip.y - Math.sin(ang + 0.5) * 10);
        ctx.stroke();
      }

      // 沿风向细线飘移的盐尘微粒（连续流动感）
      for (var d = 0; d < 8; d++) {
        var ph = (t * 0.34 + idx * 0.17 + d / 8) % 1;
        if (ph > wp) continue;
        var dp = quadPt(p0, pc, p1, ph);
        var spread = (rnd(idx * 31 + d * 11) - 0.5) * 18 * (0.3 + ph);
        var alphaD = Math.sin(ph * Math.PI) * 0.85;
        ctx.fillStyle = d % 2 === 0 ? "rgba(255,248,230," + alphaD.toFixed(2) + ")" : "rgba(146,64,14," + (alphaD * 0.82).toFixed(2) + ")";
        ctx.beginPath(); ctx.arc(dp.x + spread, dp.y + spread * 0.5, 2.2 + rnd(d * 7 + idx) * 2.2, 0, 7); ctx.fill();
      }
      ctx.restore();
    });

    // 放大手机可读锁屏标注（安全区内，距底部字幕留足间距）
    var la = ease(seg(wp, 0.38, 0.78));
    aralAnchorTag([57.60, 43.45], 120, 500, "周边牧场绿洲", "盐碱沉积退化", AK.amberLine, la);
    aralAnchorTag([59.15, 42.45], 630, 705, "下游灌溉农田", "农药残留回灌", AK.amberLine, la);
    aralAnchorTag([61.45, 42.65], 1360, 650, "盆地周边村庄", "季风含盐沙尘", AK.amberLine, la);

    // 标题放右上开阔沙地
    aralHeadline("盐尘 + 农药残留", "随季风吹回周边农田与村庄", 1790, 200, "right", AK.ink, ease(seg(p, 0.10, 0.30)), 44);
    aralChrome(3, 6);
  };

  // 4-3 穆伊纳克船坟场（撤掉手绘船，改精密雷达定位点 + 150km 测距虚线 + 白底深字）
  DRAW.aral_ship_graveyard = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SHORE_1960, 0.78, "hist");
    aralWaterShore(ARAL_GEO.WEST_2007, 0.85, "active");

    var ma = ease(seg(p, 0.05, 0.24));
    var mp = aralRadarPin(ARAL_GEO.MOYNAQ, AK.crimsonLine, t, ma);
    var wp = mapProject([58.52, 44.78]);
    if (mp && ma > 0.02) {
      ctx.save(); ctx.globalAlpha = ma;
      ctx.strokeStyle = "rgba(255,255,255,0.88)"; ctx.lineWidth = 4.2; ctx.setLineDash([8, 6]);
      ctx.beginPath(); ctx.moveTo(mp.x, mp.y); ctx.lineTo(wp.x, wp.y); ctx.stroke();
      ctx.strokeStyle = AK.crimsonLine; ctx.lineWidth = 2.2;
      ctx.beginPath(); ctx.moveTo(mp.x, mp.y); ctx.lineTo(wp.x, wp.y); ctx.stroke();
      ctx.setLineDash([]); ctx.restore();
    }

    aralAnchorTag(ARAL_GEO.MOYNAQ, 1180, 195, "穆伊纳克船坟场", "距现今水边 150 km · 三万人失渔", AK.crimsonLine, ease(seg(p, 0.14, 0.34)));

    // cue 39-40 落锤句（清晰白底深红粗字，01:52 手机小屏极清晰）
    aralHeadline("便宜衣服的账", "最后是这些人替所有人付的", 1180, 510, "left", AK.crimson, ease(seg(p, 0.54, 0.72)), 44);
    aralChrome(3, 6);
  };

  // 5-1 科卡拉尔坝（清晰坝址红金雷达提示+引导线连工程剖面+北咸海随筑坝真实涨水扩张）
  DRAW.aral_kokaral_dam = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SHORE_1960, 0.65, "hist");
    aralWaterShore(ARAL_GEO.SOUTH_1987, 0.62, "dry");
    aralWaterShore(ARAL_GEO.NORTH_2003, 0.78, "hist");
    // 筑坝后北咸海水面真实向外漫延涨水
    aralRisingWater(ARAL_GEO.NORTH_2008, ARAL_GEO.NORTH_CENTER, seg(p, 0.16, 0.86), t, 0.96);

    // 真实科卡拉尔坝加粗红金工程线 + 坝址脉冲雷达靶环（一眼锁定大坝位置！）
    var dA = mapProject(ARAL_GEO.KOK_A), dB = mapProject(ARAL_GEO.KOK_B);
    ctx.save();
    ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 11; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(dA.x - 6, dA.y); ctx.lineTo(dB.x + 6, dB.y); ctx.stroke();
    ctx.strokeStyle = AK.crimsonLine; ctx.lineWidth = 6.5;
    ctx.beginPath(); ctx.moveTo(dA.x - 6, dA.y); ctx.lineTo(dB.x + 6, dB.y); ctx.stroke();
    ctx.restore();
    var damPt = aralRadarPin(ARAL_GEO.KOK_MID, AK.amberLine, t, ease(seg(p, 0.06, 0.24)));

    // 金色引导虚线把地图上的大坝直接连到右侧纯白底工程剖面卡
    var ma = ease(seg(p, 0.18, 0.38));
    if (damPt && ma > 0.02) {
      ctx.save(); ctx.globalAlpha = ma;
      ctx.strokeStyle = "rgba(255,255,255,0.88)"; ctx.lineWidth = 4.5; ctx.setLineDash([7, 5]);
      ctx.beginPath(); ctx.moveTo(damPt.x + 18, damPt.y); ctx.lineTo(1165, 490); ctx.stroke();
      ctx.strokeStyle = AK.amberLine; ctx.lineWidth = 2.4;
      ctx.beginPath(); ctx.moveTo(damPt.x + 18, damPt.y); ctx.lineTo(1165, 490); ctx.stroke();
      ctx.setLineDash([]); ctx.restore();
    }

    aralAnchorTag(ARAL_GEO.KOK_MID, 120, 560, "科卡拉尔坝（13km）", "就在南北咸海咽喉处 · 单独围水", AK.crimsonLine, ease(seg(p, 0.12, 0.32)));
    aralHeroNum("2005", "年", "筑起科卡拉尔坝", 120, 325, "left", AK.amber, ease(seg(p, 0.05, 0.22)), 110);

    ctx.save(); ctx.globalAlpha = ma;
    drawDamSection(1475, 490, 1.22, p, true);
    ctx.restore();
    aralChrome(4, 7);
  };

  // 5-2 北咸海三项指标逆转（水面随30m→42m真实上涨扩张 + 水位数字同步滚动上涨 + 三张纯白底卡）
  DRAW.aral_recovery_trio = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.NORTH_2003, 0.80, "hist");
    // 说到海水涨时，北咸海水面随水位30m→42m真实向外漫延扩张并泛起水波
    var riseP = seg(p, 0.04, 0.56);
    aralRisingWater(ARAL_GEO.NORTH_2008, ARAL_GEO.NORTH_CENTER, riseP, t, 0.96);

    // 标出南口大坝位置
    var dA = mapProject(ARAL_GEO.KOK_A), dB = mapProject(ARAL_GEO.KOK_B);
    ctx.save();
    ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 9; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(dA.x - 4, dA.y); ctx.lineTo(dB.x + 4, dB.y); ctx.stroke();
    ctx.strokeStyle = AK.amberLine; ctx.lineWidth = 5;
    ctx.beginPath(); ctx.moveTo(dA.x - 4, dA.y); ctx.lineTo(dB.x + 4, dB.y); ctx.stroke();
    ctx.restore();

    // 顶部简洁锚点说明（绝不压盖北咸海）
    aralAnchorTag(ARAL_GEO.NORTH_CENTER, 1300, 195, "北咸海 · 水位上涨", "30m → 42m 水面持续扩张", AK.teal, ease(seg(p, 0.06, 0.22)));

    // 第1项水位数字随水面扩张同步从 30m 涨到 42m
    var curLevel = Math.round(lerp(30, 42, ease(seg(p, 0.08, 0.42))));
    var items = [
      { a0: 0.04, a1: 0.18, label: "北咸海水位", from: "30m",   to: curLevel + "m", sub: "蓄水回升",   col: AK.blue },
      { a0: 0.34, a1: 0.48, label: "平均含盐度", from: "30g/L", to: "8g/L",         sub: "重回淡水区", col: AK.teal },
      { a0: 0.64, a1: 0.78, label: "本土鱼类",   from: "1种",   to: "20+种",        sub: "渔场重启",   col: AK.amber }
    ];
    var bw = 510, gap = 42, totalW = bw * 3 + gap * 2;
    var x0 = Math.round((W - totalW) / 2), y0 = 565, bh = 235;
    items.forEach(function (it, i) {
      var a = ease(seg(p, it.a0, it.a1));
      if (a <= 0.02) return;
      var bx = x0 + i * (bw + gap);
      ctx.save(); ctx.globalAlpha = a;
      aralWhiteCard(bx, y0, bw, bh, it.col, "top");

      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "900 26px " + FONT; ctx.fillStyle = AK.ink;
      ctx.fillText(it.label, bx + 28, y0 + 38);

      ctx.font = "800 26px " + FONT;
      var fw = ctx.measureText(it.from).width;
      ctx.fillStyle = AK.muted; ctx.fillText(it.from, bx + 28, y0 + 88);
      ctx.font = "900 28px " + FONT; ctx.fillStyle = it.col;
      ctx.fillText("→", bx + 28 + fw + 18, y0 + 88);

      ctx.font = "900 68px " + FONT; ctx.fillStyle = it.col;
      ctx.fillText(it.to, bx + 28, y0 + 154);
      ctx.font = "800 22px " + FONT; ctx.fillStyle = AK.muted;
      ctx.fillText(it.sub, bx + 28, y0 + 206);
      ctx.restore();
    });
    aralChrome(4, 8);
  };

  // 5-3 南死北活落锤句（明确标出中间那座坝的位置 + 北咸海绕岸划圈）
  DRAW.aral_north_south_verdict = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SOUTH_1987, 0.85, "dry");
    aralWaterShore(ARAL_GEO.NORTH_2008, 0.95, "active");
    aralShoreTrace(ARAL_GEO.NORTH_2008, seg(p, 0.14, 0.56), AK.teal, 3.2, 0.96);

    var dA = mapProject(ARAL_GEO.KOK_A), dB = mapProject(ARAL_GEO.KOK_B);
    ctx.save();
    ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 10; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(dA.x - 10, dA.y); ctx.lineTo(dB.x + 10, dB.y); ctx.stroke();
    ctx.strokeStyle = AK.crimsonLine; ctx.lineWidth = 6;
    ctx.beginPath(); ctx.moveTo(dA.x - 10, dA.y); ctx.lineTo(dB.x + 10, dB.y); ctx.stroke();
    ctx.restore();
    aralRadarPin(ARAL_GEO.KOK_MID, AK.crimsonLine, t, ease(seg(p, 0.24, 0.44)));

    // 明确给出中间那座坝的位置提示
    aralAnchorTag(ARAL_GEO.KOK_MID, 130, 210, "科卡拉尔坝 · 就在这里", "拦住北咸海的 13km 关键大坝", AK.crimsonLine, ease(seg(p, 0.26, 0.46)));
    aralAnchorTag(ARAL_GEO.NORTH_CENTER, 1280, 215, "北咸海 · 活成渔场", "科卡拉尔坝以北", AK.teal, ease(seg(p, 0.16, 0.36)));
    aralAnchorTag(ARAL_GEO.SOUTH_CENTER, 1280, 610, "南咸海 · 死成沙漠", "持续枯竭盐漠", AK.crimsonLine, ease(seg(p, 0.10, 0.30)));

    var ha = ease(seg(p, 0.28, 0.50));
    aralHeadline("南边死成沙漠 · 北边活成渔场", "差别，只在这一道坝", 130, 485, "left", AK.ink, ha, 44);
    aralChrome(4, 8);
  };

  // 6-1 计划书划掉（根治02:26红章压出口外汇！红章落在第4行下方留白，零遮挡）
  DRAW.aral_plan_stamp = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SHORE_1960, 0.72, "hist");
    aralWaterShore(ARAL_GEO.NORTH_2008, 0.82, "active");
    aralChain(9, seg(p, 0.06, 0.32), AK.crimsonLine);

    var la = ease(seg(p, 0.04, 0.20));
    ctx.save(); ctx.globalAlpha = la;
    drawCottonLedger(510, 480, 1.14, p, true);
    ctx.restore();

    aralHeadline("不是被大自然收走的", "是被一份计划书划掉的", 1020, 460, "left", AK.ink, ease(seg(p, 0.34, 0.56)), 48);
    aralChrome(5, 9);
  };

  // 6-2 结尾选择（删掉放反的大坝小图，恢复对称双白底选择卡片 + 深色清晰问答与引导）
  DRAW.aral_choice = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SHORE_1960, 0.65, "hist");
    aralWaterShore(ARAL_GEO.SOUTH_1987, 0.78, "dry");
    aralWaterShore(ARAL_GEO.NORTH_2008, 0.90, "active");

    // 顶部问题居中白底衬条（清晰锐利，完整露出背景南北咸海）
    aralHeadline("这闸门，你关还是不关？", "", 960, 175, "center", AK.ink, ease(seg(p, 0.08, 0.24)), 48);

    // 严格水平居中的左右双白底选择卡片
    var ca = ease(seg(p, 0.22, 0.40));
    if (ca > 0.02) {
      var cw = 640, ch = 235, gap = 64, totalW = cw * 2 + gap;
      var xL = Math.round((W - totalW) / 2);
      var xR = xL + cw + gap;
      var cy = 445;

      ctx.save(); ctx.globalAlpha = ca;
      // 左卡：OPTION A 保眼前饭碗
      aralWhiteCard(xL, cy, cw, ch, AK.amberLine, "top");
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.font = "800 20px Consolas,monospace"; ctx.fillStyle = AK.amber;
      ctx.fillText("OPTION A", xL + cw / 2, cy + 46);
      ctx.font = "900 46px " + FONT; ctx.fillStyle = AK.ink;
      ctx.fillText("保眼前饭碗", xL + cw / 2, cy + 114);
      ctx.font = "700 23px " + FONT; ctx.fillStyle = AK.muted;
      ctx.fillText("三万人当下生计 · 五十年后海消失", xL + cw / 2, cy + 178);

      // 右卡：OPTION B 保未来这片海
      aralWhiteCard(xR, cy, cw, ch, AK.teal, "top");
      ctx.font = "800 20px Consolas,monospace"; ctx.fillStyle = AK.teal;
      ctx.fillText("OPTION B", xR + cw / 2, cy + 46);
      ctx.font = "900 46px " + FONT; ctx.fillStyle = AK.ink;
      ctx.fillText("保未来这片海", xR + cw / 2, cy + 114);
      ctx.font = "700 23px " + FONT; ctx.fillStyle = AK.muted;
      ctx.fillText("守住世界第四大湖 · 承受当下阵痛", xR + cw / 2, cy + 178);
      ctx.restore();
    }

    // 底部居中互动引导（深色粗字+白底衬条，y=775 距底部字幕留足安全距，无下期预告）
    aralHeadline("评论区站个队", "", 960, 775, "center", AK.ink, ease(seg(p, 0.58, 0.74)), 38);
    aralChrome(5, 9);
  };

  // ============================================================================
  // S02E01 《科拉超深钻孔》第二季新规则模块（统一引擎一处实现 · 2026-12-26）
  // 2026-12-26 任务15（老板拍板）：底图处理层与标注色板全面对齐 EP12（复用的 aralBg + AK）：
  // 1. 底图与真实地貌不动：沿用 Esri World Imagery + 共用 aralBg（四边柔暗角 aralVignette + 极克制测绘经纬细线）
  // 2. 跟随钻头：全程写实金属钻头 + 金线(已钻进尺 AK.amberLine) + 青线(未达目标15,000m AK.teal)
  //    深度计数常驻左上角(y=72)只出现一次，沿用 AK.hudBg/AK.hudGold，与钻头箭头分离
  // 3. 一屏一标注：细引线 + 圆圈 + EP12式深墨粗字+暖白光晕(aralHaloText)配极轻羽化底雾(aralSoftWash)直接长在地图上
  // 4. 镜头四动作：正射真北单次缓动到位停住，文字锁整数屏坐标零漂移抖动
  // 5. 约束可视化：温度热浪阻挡层、塑性流动挤压井壁、花岗岩证伪划掉直接拍在钻头前方
  // 6. 亮底可读：深色粗字+暖白光晕（EP12式），无白卡/面板/OPTION卡/深底白字pill
  // ============================================================================
  var KS2 = {
    gold: AK.amberLine,          // #B45309 已钻金线主色（对齐 EP12 amberLine）
    goldText: AK.amber,          // #8A3B08 深琥珀强调字（对齐 EP12 amber）
    goldHi: AK.hudGold,          // #FBBF24 暖金芯线/HUD读数金（对齐 EP12 hudGold）
    goldDark: "#78350F",
    cyan: AK.teal,               // #0C5E74 未达目标青线主色（对齐 EP12 teal）
    cyanHi: "#0E7490",           // 深青蓝芯线
    blue: AK.blue,               // #0369A1 辅助深蓝
    crimson: AK.crimsonLine,     // #B91C1C 警示/高温/划掉线（对齐 EP12 crimsonLine）
    crimsonText: AK.crimson,     // #991B1B 暗绯红强调字（对齐 EP12 crimson）
    crimsonHi: "#DC2626",        // 克制暗红高光
    ink: AK.ink,                 // #0B192C 深墨主字
    sub: AK.sub,                 // #1E293B 深灰蓝副字
    muted: AK.muted,             // #334155 辅助深灰字
    hudBg: AK.hudBg,             // rgba(15,23,42,0.84) 常驻一角深度HUD底（对齐 EP12 hudBg）
    hudGold: AK.hudGold,         // #FBBF24 常驻一角HUD读数金
    hudText: "#F8FAFC",          // HUD深底内辅助浅字
    hudMuted: "#CBD5E1",         // HUD深底内副标题
    halo: AK.halo,               // rgba(252,249,242,0.92) 暖白光晕（对齐 EP12 halo）
    lineHalo: "rgba(252,249,242,0.90)"
  };

  function ks2Bg(p, t) {
    // 直接复用 EP12 已验证的 aralBg：真实卫星底图 + 四边柔暗角(aralVignette：顶0.22/左右0.16/底字幕柔暗带) + 极克制测绘经纬细线
    aralBg(p, t);
  }

  function ks2Chrome() {
    // 固定全片水印 top:14px, left:72px（零跨镜跳动），对齐 EP12 深墨粗字+暖白光晕直接长在地图上，右上角坐标仅作画面小字
    ctx.save();
    aralHaloText("异常坐标 · 科拉超深钻孔", 72, 24, "900 20px " + FONT, KS2.ink, "left", "middle", 6.5, KS2.halo);
    aralHaloText("69.38°N, 30.64°E · SG-3", W - 72, 24, "800 18px Consolas,monospace", KS2.goldText, "right", "middle", 6.5, KS2.halo);
    ctx.restore();
  }

  function ks2DepthHud(opts) {
    // 常驻左上角深度计数（严格位于水印下方 y=72 >= 64px，整数屏坐标锁死零漂移，与钻头箭头分离）
    // 对齐 EP12 AK.hudBg + AK.hudGold 沉稳纪录片 HUD 色阶
    // opts: { label, value, sub, progress01, accent, locked, cyanTarget }
    opts = opts || {};
    var x = 72, y = 72;
    var isCrimson = opts.accent === KS2.crimson;
    var isCyan = opts.accent === KS2.cyan;
    var stripeCol = isCrimson ? KS2.crimson : (isCyan ? KS2.cyan : KS2.hudGold);
    var valCol = isCrimson ? "#FCA5A5" : (isCyan ? "#67E8F9" : KS2.hudGold);
    var valStr = opts.value || "";
    var lblStr = opts.label || "当前钻深";
    var subStr = opts.sub || "";
    ctx.save();
    ctx.font = "900 38px Consolas,monospace";
    var vw = ctx.measureText(valStr).width;
    ctx.font = "700 17px " + FONT;
    var lw = ctx.measureText(lblStr).width;
    ctx.font = "600 15px " + FONT;
    var sw = subStr ? ctx.measureText(subStr).width : 0;
    var w = Math.max(220, Math.round(Math.max(vw, lw, sw) + 42));
    var h = subStr ? 104 : 84;

    ctx.fillStyle = KS2.hudBg;
    ctx.beginPath(); ctx.roundRect(x, y, w, h, 5); ctx.fill();
    ctx.fillStyle = stripeCol;
    ctx.fillRect(x, y, 4, h);
    if (opts.locked) {
      ctx.strokeStyle = isCrimson ? "rgba(185,28,28,0.82)" : "rgba(251,191,36,0.72)";
      ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.roundRect(x + 0.8, y + 0.8, w - 1.6, h - 1.6, 5); ctx.stroke();
    }

    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "700 17px " + FONT; ctx.fillStyle = KS2.hudMuted;
    ctx.fillText(lblStr, x + 16, y + 20);

    ctx.font = "900 38px Consolas,monospace"; ctx.fillStyle = valCol;
    ctx.fillText(valStr, x + 16, y + 54);

    // 底部极细金/青进尺进度条（金=已钻，青=未达目标）
    if (opts.progress01 != null) {
      var barX = x + 16, barY = subStr ? y + 78 : y + 74, barW = w - 32;
      ctx.fillStyle = "rgba(12,94,116,0.58)";
      ctx.fillRect(barX, barY, barW, 4);
      ctx.fillStyle = KS2.hudGold;
      ctx.fillRect(barX, barY, Math.round(barW * clamp(opts.progress01, 0, 1)), 4);
    }
    if (subStr) {
      ctx.font = "600 15px " + FONT; ctx.fillStyle = "rgba(203,213,225,0.88)";
      ctx.fillText(subStr, x + 16, y + 93);
    }
    ctx.restore();
  }

  function ks2Callout(anchorPt, boxX, boxY, mainText, subText, accentCol, alpha) {
    // 一屏一标注（EP12式：细引线 + 圆圈 + 深墨粗字+暖白光晕直接长在地图上，配轻薄羽化底雾，无白卡/无深底pill，整数坐标零漂移）
    if (alpha <= 0.02) return;
    var col = accentCol || KS2.gold;
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.font = "900 32px " + FONT;
    var w1 = ctx.measureText(mainText).width;
    ctx.font = "800 20px " + FONT;
    var w2 = subText ? ctx.measureText(subText).width : 0;
    var padX = 22;
    var bw = Math.round(Math.max(w1, w2) + padX * 2 + 10);
    var bh = subText ? 86 : 54;
    var bx = Math.round(clamp(boxX, SAFE.x0, SAFE.x1 - bw));
    var by = Math.round(clamp(boxY, 130, 860 - bh));

    var alignRight = false;
    if (anchorPt) {
      var ax = anchorPt.x, ay = anchorPt.y;
      alignRight = ax > bx + bw * 0.5;
      var edgeX = ax < bx ? bx : (ax > bx + bw ? bx + bw : bx + Math.round(bw / 2));
      var edgeY = by + Math.round(bh / 2);
      var elbowX = ax < bx ? bx - 28 : (ax > bx + bw ? bx + bw + 28 : ax);

      // 细引线（暖白光晕外廓 + EP12深色细线，亮雪暗湖双清晰）
      ctx.lineCap = "round"; ctx.lineJoin = "round";
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 4.8;
      ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(elbowX, edgeY); ctx.lineTo(edgeX, edgeY); ctx.stroke();
      ctx.strokeStyle = col; ctx.lineWidth = 2.4;
      ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(elbowX, edgeY); ctx.lineTo(edgeX, edgeY); ctx.stroke();

      // 定位圆圈（暖白外环 + EP12色圈 + 暖白点心）
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 4.8;
      ctx.beginPath(); ctx.arc(ax, ay, 12, 0, 7); ctx.stroke();
      ctx.strokeStyle = col; ctx.lineWidth = 2.4;
      ctx.beginPath(); ctx.arc(ax, ay, 12, 0, 7); ctx.stroke();
      ctx.fillStyle = "#FCF9F2";
      ctx.beginPath(); ctx.arc(ax, ay, 4.8, 0, 7); ctx.fill();
      ctx.fillStyle = col;
      ctx.beginPath(); ctx.arc(ax, ay, 2.4, 0, 7); ctx.fill();
    }

    // EP12式：深色粗字+暖白光晕直接长在地图上（无白卡、无深底pill、无矩形灰边），仅保留细色竖标与引线呼应
    var barX = alignRight ? bx + bw - 4 : bx;
    ctx.fillStyle = KS2.lineHalo;
    ctx.fillRect(barX - 1.5, by + 4, 7, bh - 8);
    ctx.fillStyle = col;
    ctx.fillRect(barX, by + 6, 4, bh - 12);

    var tx = alignRight ? bx + bw - 18 : bx + 18;
    var ta = alignRight ? "right" : "left";
    aralHaloText(mainText, tx, subText ? by + 30 : by + Math.round(bh / 2) + 1,
                 "900 32px " + FONT, KS2.ink, ta, "middle", 8.0, "rgba(252,249,242,0.95)");
    if (subText) {
      aralHaloText(subText, tx, by + 64, "800 20px " + FONT, KS2.sub, ta, "middle", 6.5, "rgba(252,249,242,0.94)");
    }
    ctx.restore();
  }

  // 写实苏联乌拉尔机械钢架钻塔/井架模型（金属桁架写实线稿，绝非卡通贴纸）
  function ks2Derrick(cx, baseY, sc, alpha) {
    if (alpha != null && alpha <= 0.02) return;
    ctx.save();
    if (alpha != null) ctx.globalAlpha = alpha;
    ctx.translate(cx, baseY);
    ctx.scale(sc, sc);

    // 地表投影与井口混凝土基座
    ctx.fillStyle = "rgba(12,24,40,0.36)";
    ctx.beginPath(); ctx.ellipse(12, 6, 68, 13, 0, 0, 7); ctx.fill();
    ctx.fillStyle = "#334155"; ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 1.6;
    ctx.fillRect(-52, -8, 104, 14); ctx.strokeRect(-52, -8, 104, 14);
    // 井口防喷器与转盘基座
    ctx.fillStyle = "#64748B";
    ctx.fillRect(-16, -22, 32, 16); ctx.strokeRect(-16, -22, 32, 16);

    // 井塔钢结构外框（深色描边+冷钢金属高光，亮暗底图均清晰）
    var drawTruss = function (strokeCol, lw) {
      ctx.strokeStyle = strokeCol; ctx.lineWidth = lw; ctx.lineJoin = "round";
      ctx.beginPath();
      // 左右主立柱
      ctx.moveTo(-40, -8); ctx.lineTo(-11, -172);
      ctx.moveTo(40, -8); ctx.lineTo(11, -172);
      // 顶天车平台
      ctx.moveTo(-16, -172); ctx.lineTo(16, -172);
      ctx.moveTo(-13, -184); ctx.lineTo(13, -184);
      ctx.moveTo(-11, -172); ctx.lineTo(-11, -184);
      ctx.moveTo(11, -172); ctx.lineTo(11, -184);
      // 4 层水平横梁与交叉斜撑
      var ys = [-48, -88, -128, -158];
      var xs = [33, 25.5, 18.5, 13.5];
      var prevY = -8, prevX = 40;
      for (var i = 0; i < ys.length; i++) {
        ctx.moveTo(-xs[i], ys[i]); ctx.lineTo(xs[i], ys[i]);
        ctx.moveTo(-prevX, prevY); ctx.lineTo(xs[i], ys[i]);
        ctx.moveTo(prevX, prevY); ctx.lineTo(-xs[i], ys[i]);
        prevY = ys[i]; prevX = xs[i];
      }
      ctx.stroke();
    };
    drawTruss("rgba(11,25,44,0.84)", 4.6);
    drawTruss("#CBD5E1", 2.0);

    // 中央方钻杆与天车滑轮（对齐 EP12 amberLine + hudGold）
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 4.6;
    ctx.beginPath(); ctx.moveTo(0, -172); ctx.lineTo(0, 4); ctx.stroke();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.8;
    ctx.beginPath(); ctx.moveTo(0, -172); ctx.lineTo(0, 4); ctx.stroke();
    ctx.fillStyle = KS2.goldHi; ctx.beginPath(); ctx.arc(0, -178, 4.5, 0, 7); ctx.fill();
    ctx.restore();
  }

  // 写实三牙轮金属钻头模型（钨钢滚锥+齿脊+金属高光，全程唯一主角）
  function ks2DrillBit(x, y, sc, rotSec, heatGlow) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(sc, sc);

    // 高温/高压约束红热光晕（对齐 EP12 crimsonLine / amberLine 沉稳色阶）
    if (heatGlow && heatGlow > 0.01) {
      var hg = ctx.createRadialGradient(0, 12, 4, 0, 12, 46);
      hg.addColorStop(0, "rgba(185,28,28," + (0.62 * heatGlow).toFixed(2) + ")");
      hg.addColorStop(0.55, "rgba(180,83,9," + (0.32 * heatGlow).toFixed(2) + ")");
      hg.addColorStop(1, "rgba(185,28,28,0)");
      ctx.fillStyle = hg;
      ctx.beginPath(); ctx.arc(0, 12, 46, 0, 7); ctx.fill();
    }

    // 暖白微外环+深底轮廓，确保在暗湖/亮苔原/雪斑上都锐利醒目
    ctx.fillStyle = KS2.lineHalo;
    ctx.beginPath();
    ctx.moveTo(-18, -26); ctx.lineTo(18, -26); ctx.lineTo(24, 5);
    ctx.lineTo(0, 34); ctx.lineTo(-24, 5); ctx.closePath();
    ctx.fill();
    ctx.fillStyle = "rgba(11,25,44,0.90)";
    ctx.beginPath();
    ctx.moveTo(-16, -24); ctx.lineTo(16, -24); ctx.lineTo(22, 4);
    ctx.lineTo(0, 32); ctx.lineTo(-22, 4); ctx.closePath();
    ctx.fill();

    // 上部钻铤接箍（机加工合金钢渐变）
    var shankG = ctx.createLinearGradient(-13, 0, 13, 0);
    shankG.addColorStop(0, "#475569");
    shankG.addColorStop(0.35, "#E2E8F0");
    shankG.addColorStop(0.65, "#94A3B8");
    shankG.addColorStop(1, "#334155");
    ctx.fillStyle = shankG;
    ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 1.4;
    ctx.fillRect(-12, -22, 24, 15); ctx.strokeRect(-12, -22, 24, 15);
    // 接箍螺纹细刻线
    ctx.strokeStyle = "#1E293B"; ctx.lineWidth = 1.1;
    ctx.beginPath();
    ctx.moveTo(-12, -17); ctx.lineTo(12, -17);
    ctx.moveTo(-12, -12); ctx.lineTo(12, -12);
    ctx.stroke();

    // 琥珀金高强合金肩环（呼应金线主角识别色）
    ctx.fillStyle = KS2.gold;
    ctx.fillRect(-15, -7, 30, 6);
    ctx.fillStyle = KS2.goldHi;
    ctx.fillRect(-14, -6, 28, 2);
    ctx.strokeStyle = KS2.goldDark; ctx.lineWidth = 1;
    ctx.strokeRect(-15, -7, 30, 6);

    // 三牙轮滚锥主体（左右双侧锥 + 中央前锥）
    var coneG = ctx.createLinearGradient(-18, -1, 18, 28);
    coneG.addColorStop(0, "#CBD5E1");
    coneG.addColorStop(0.48, "#64748B");
    coneG.addColorStop(1, "#1E293B");
    ctx.fillStyle = coneG;
    ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(-17, -1); ctx.lineTo(17, -1); ctx.lineTo(14, 11);
    ctx.lineTo(0, 28); ctx.lineTo(-14, 11); ctx.closePath();
    ctx.fill(); ctx.stroke();

    // 旋转钨钢齿脊（随 rotSec 平滑滚动，不抖动）
    var phase = ((rotSec || 0) * 1.8) % 1;
    ctx.strokeStyle = "#F8FAFC"; ctx.lineWidth = 1.6;
    for (var i = 0; i < 4; i++) {
      var u = (i / 4 + phase * 0.25) % 1;
      var rx = lerp(-12, 12, u);
      var ryBot = 24 - Math.abs(rx) * 1.1;
      ctx.beginPath();
      ctx.moveTo(rx * 0.9, 1);
      ctx.lineTo(rx * 0.45, ryBot);
      ctx.stroke();
    }
    // 牙轮尖端金点
    ctx.fillStyle = KS2.goldHi;
    ctx.beginPath(); ctx.arc(0, 26, 2.8, 0, 7); ctx.fill();
    ctx.restore();
  }

  // 核心全程路线：金线（已钻进尺 AK.amberLine）+ 青线（未达目标 AK.teal）+ 暖白外廓（亮苔原/雪斑/暗湖均锐利可读）
  function ks2Shaft(x, yTop, yBot, drilledFrac, targetFrac, opts) {
    opts = opts || {};
    var dF = clamp(drilledFrac, 0, 1);
    var tF = clamp(targetFrac == null ? 1 : targetFrac, dF, 1);
    var yBit = lerp(yTop, yBot, dF);
    var yTgt = lerp(yTop, yBot, tF);

    ctx.save();
    ctx.lineCap = "round";
    // 1. 未达目标青线（暖白外廓 + EP12 teal 深青虚线，亮雪暗湖双清晰）
    if (tF > dF + 0.002) {
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 10.2; ctx.setLineDash([12, 9]);
      ctx.beginPath(); ctx.moveTo(x, yBit); ctx.lineTo(x, yTgt); ctx.stroke();
      ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 5.2;
      ctx.beginPath(); ctx.moveTo(x, yBit); ctx.lineTo(x, yTgt); ctx.stroke();
      ctx.strokeStyle = KS2.cyanHi; ctx.lineWidth = 1.8;
      ctx.beginPath(); ctx.moveTo(x, yBit); ctx.lineTo(x, yTgt); ctx.stroke();
      ctx.setLineDash([]);
      // 目标端点细横刻线
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 7.4;
      ctx.beginPath(); ctx.moveTo(x - 22, yTgt); ctx.lineTo(x + 22, yTgt); ctx.stroke();
      ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 3.2;
      ctx.beginPath(); ctx.moveTo(x - 22, yTgt); ctx.lineTo(x + 22, yTgt); ctx.stroke();
    }

    // 2. 已钻进尺金线（暖白外廓 + EP12 amberLine 琥珀金实线 + hudGold 暖金芯线）
    if (dF > 0.001) {
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 11.8;
      ctx.beginPath(); ctx.moveTo(x, yTop); ctx.lineTo(x, yBit); ctx.stroke();
      ctx.strokeStyle = KS2.gold; ctx.lineWidth = 6.6;
      ctx.beginPath(); ctx.moveTo(x, yTop); ctx.lineTo(x, yBit); ctx.stroke();
      ctx.strokeStyle = KS2.goldHi; ctx.lineWidth = 2.2;
      ctx.beginPath(); ctx.moveTo(x, yTop); ctx.lineTo(x, yBit); ctx.stroke();
    }

    // 3. 井口起点圆点
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(x, yTop, 8.0, 0, 7); ctx.fill();
    ctx.fillStyle = KS2.gold; ctx.beginPath(); ctx.arc(x, yTop, 5.2, 0, 7); ctx.fill();
    ctx.fillStyle = KS2.goldHi; ctx.beginPath(); ctx.arc(x, yTop, 2.2, 0, 7); ctx.fill();

    // 4. 钻头主角（或封存止点盖）
    if (opts.sealedCap) {
      ctx.fillStyle = KS2.lineHalo;
      ctx.fillRect(x - 25, yBit - 8, 50, 16);
      ctx.fillStyle = "#1E293B"; ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.6;
      ctx.fillRect(x - 22, yBit - 6, 44, 12); ctx.strokeRect(x - 22, yBit - 6, 44, 12);
    } else if (opts.showBit !== false) {
      ks2DrillBit(x, yBit + 6, opts.bitScale || 1.18, opts.rotSec || 0, opts.heatGlow || 0);
    }
    ctx.restore();
    return { x: x, yTop: yTop, yBot: yBot, yBit: yBit, yTgt: yTgt };
  }

  // ----------------------------------------------------------------------------
  // S02E01 第二季 18 镜组件（严格逐镜对应 02-阿镜分镜表v3音轨.md）
  // ----------------------------------------------------------------------------

  // 镜1（探针1）：异常物开场 0.0-9.9s · 正俯视特写 · 井架/钻头锚定井口 · 金线生长 · 细线问句
  DRAW.kola_s2_hook = function (p, t) {
    ks2Bg(p);
    var site = mapProject(KOLA_SITE);
    // 科拉钻井场在正俯视特写中占满横屏，井架锚定真实井口，金线随口播生长，下方清晰露出青线未达段
    ks2Derrick(site.x, site.y - 6, 0.94, 1.0);
    var grow = easeOutCubic(seg(p, 0.14, 0.72));
    var shaft = ks2Shaft(site.x, site.y, site.y + 410, grow * (12262 / 15000), 1.0, {
      bitScale: 1.24,
      rotSec: p < 0.72 ? t * 2.2 : 0,
      heatGlow: ease(seg(p, 0.68, 0.95)) * 0.85
    });
    // 末段呼应「岩石自己开始流动」：钻头前方轻现高温阻力弧线
    var fa = ease(seg(p, 0.68, 0.92));
    if (fa > 0.02) {
      ctx.save(); ctx.globalAlpha = fa;
      for (var k = 0; k < 3; k++) {
        var dy = 44 + k * 14;
        ctx.strokeStyle = k === 0 ? KS2.crimson : KS2.gold;
        ctx.lineWidth = 3.2 - k * 0.6;
        ctx.beginPath();
        ctx.moveTo(shaft.x - 56, shaft.yBit + dy + Math.sin(t * 2 + k) * 4);
        ctx.quadraticCurveTo(shaft.x, shaft.yBit + dy - 16, shaft.x + 56, shaft.yBit + dy + Math.cos(t * 2 + k) * 4);
        ctx.stroke();
      }
      ctx.restore();
    }

    // 唯一标注（锁屏整数坐标，零漂移；12,262 全屏只在此处出现一次！）
    ks2Callout({ x: site.x, y: site.y }, 1170, 240, "钻到 12,262 米，为什么停下？", "科拉超深钻孔 · SG-3 井场", KS2.gold, ease(seg(p, 0.08, 0.24)));

    // 常驻左上角进度指示（显示目标与进尺百分比，绝不重复 12,262）
    var pct = Math.round(grow * 82);
    ks2DepthHud({
      label: "SG-3 钻探进度",
      value: pct + "%",
      sub: "金线已钻 · 青线未达目标 15,000 m",
      progress01: grow * (12262 / 15000),
      accent: KS2.gold
    });
    ks2Chrome();
  };

  // 镜2：10.1-20.8s · 拉远交代 · 科拉半岛尺度定位 · 金线起点亮起
  DRAW.kola_s2_locate = function (p, t) {
    ks2Bg(p);
    var site = mapProject(KOLA_SITE);
    // 井口脉冲定位圈 + 钻头圆点就位 + 金线起点亮起
    ctx.save();
    for (var i = 0; i < 2; i++) {
      var ph = (t * 0.45 + i * 0.5) % 1;
      ctx.globalAlpha = (1 - ph) * 0.72;
      ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.6;
      ctx.beginPath(); ctx.arc(site.x, site.y, 12 + ph * 46, 0, 7); ctx.stroke();
    }
    ctx.restore();
    ks2Derrick(site.x, site.y - 4, 0.62, ease(seg(p, 0.10, 0.35)));
    ks2Shaft(site.x, site.y, site.y + 200, 0.06 * ease(seg(p, 0.25, 0.65)), 0.46, { bitScale: 0.95, rotSec: t });

    ks2Callout(site, 1180, 260, "科拉半岛 · 北极圈边缘", "69.38°N, 30.64°E · 俄罗斯摩尔曼斯克州", KS2.gold, ease(seg(p, 0.16, 0.36)));
    ks2DepthHud({ label: "当前钻深", value: "0 m", sub: "钻头就位 · 准备下探", progress01: 0, accent: KS2.gold });
    ks2Chrome();
  };

  // 镜3：21.1-30.1s · 推近看细节 · 1970 开钻 · 目标 7,000 米
  DRAW.kola_s2_spud_1970 = function (p, t) {
    ks2Bg(p);
    var site = mapProject(KOLA_SITE);
    var dNow = lerp(0, 2400, easeOutCubic(seg(p, 0.20, 0.85)));
    ks2Derrick(site.x, site.y - 6, 0.86, 1.0);
    var shaft = ks2Shaft(site.x, site.y, site.y + 420, dNow / 15000, 7000 / 15000, { bitScale: 1.15, rotSec: t * 2.0 });

    ks2Callout({ x: shaft.x, y: shaft.yTgt }, 1180, 320, "1970 开钻 · 目标 7,000 米", "1970.05.24 · 井名 SG-3", KS2.cyan, ease(seg(p, 0.15, 0.35)));
    ks2DepthHud({ label: "当前钻深", value: fmt(dNow) + " m", sub: "1970 初期钻进", progress01: dNow / 15000, accent: KS2.gold });
    ks2Chrome();
  };

  // 镜4：30.1-38.7s · 沿路线平移跟随 · 目标抬到 15,000 米
  DRAW.kola_s2_target_15k = function (p, t) {
    ks2Bg(p);
    var x = Math.round(W * 0.48), yTop = 148, yBot = 825;
    var dNow = lerp(2400, 5600, easeOutCubic(seg(p, 0.08, 0.88)));
    var tgt = lerp(7000, 15000, easeOutCubic(seg(p, 0.22, 0.68)));
    ks2Derrick(x, yTop - 2, 0.56, 0.92);
    var shaft = ks2Shaft(x, yTop, yBot, dNow / 15000, tgt / 15000, { bitScale: 1.20, rotSec: t * 2.2 });

    ks2Callout({ x: shaft.x, y: shaft.yTgt }, 1160, 620, "目标抬到 15,000 米", "换装乌拉尔机械 15,000 型专用钻机", KS2.cyan, ease(seg(p, 0.32, 0.52)));
    ks2DepthHud({ label: "当前钻深", value: fmt(dNow) + " m", sub: "金线跟随钻头下探", progress01: dNow / 15000, accent: KS2.gold });
    ks2Chrome();
  };

  // 镜5（探针2）：39.0-49.6s · 沿路线平移跟随 · 玄武岩证伪（7,000米穿过界线，划掉玄武岩→花岗岩）
  DRAW.kola_s2_basalt_falsify = function (p, t) {
    ks2Bg(p);
    var x = Math.round(W * 0.48), yTop = 178, yBot = 845;
    var dNow = lerp(5600, 7450, easeOutCubic(seg(p, 0.06, 0.78)));
    var y7k = lerp(yTop, yBot, 7000 / 15000);

    // 7,000m 预测地层界线（直叠卫星底图，柔和羽化花岗岩晶粒带，无额外卡片框）
    ctx.save();
    var bandA = ease(seg(p, 0.35, 0.62));
    if (bandA > 0.02) {
      var bgG = ctx.createRadialGradient(x, y7k + 78, 30, x, y7k + 78, 280);
      bgG.addColorStop(0, "rgba(15,23,42," + (0.36 * bandA).toFixed(2) + ")");
      bgG.addColorStop(0.65, "rgba(15,23,42," + (0.16 * bandA).toFixed(2) + ")");
      bgG.addColorStop(1, "rgba(15,23,42,0)");
      ctx.fillStyle = bgG;
      ctx.beginPath(); ctx.ellipse(x, y7k + 78, 280, 105, 0, 0, 7); ctx.fill();

      // 细花岗岩矿物晶体斑点（写实纹理提示）
      ctx.globalAlpha = bandA * 0.78;
      for (var gi = 0; gi < 44; gi++) {
        var gx = x - 190 + rnd(gi * 7 + 1) * 380;
        var gy = y7k + 16 + rnd(gi * 13 + 3) * 130;
        ctx.fillStyle = gi % 3 === 0 ? "#FDE68A" : (gi % 3 === 1 ? "#E2E8F0" : "#94A3B8");
        ctx.fillRect(gx, gy, 3.0, 3.0);
      }
      ctx.globalAlpha = 1;
    }

    // 7,000m 水平界线虚线（暖白外廓 + EP12 amberLine）
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 5.0; ctx.setLineDash([12, 8]);
    ctx.beginPath(); ctx.moveTo(x - 320, y7k); ctx.lineTo(x + 320, y7k); ctx.stroke();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.6;
    ctx.beginPath(); ctx.moveTo(x - 320, y7k); ctx.lineTo(x + 320, y7k); ctx.stroke();
    ctx.setLineDash([]);

    // 直接贴在 7,000m 界线左侧地层上的 EP12式无框证伪标注（深墨/琥珀粗字+暖白光晕直接长在地图上）
    var txR = Math.round(x - 52), ty1 = Math.round(y7k + 34), ty2 = Math.round(y7k + 76);
    aralHaloText("教科书预测：玄武岩", txR, ty1, "800 26px " + FONT, KS2.sub, "right", "middle", 7.5, "rgba(252,249,242,0.95)");

    var crossP = ease(seg(p, 0.36, 0.56));
    if (crossP > 0.02) {
      ctx.font = "800 26px " + FONT;
      var tw = ctx.measureText("教科书预测：玄武岩").width;
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 7.2; ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(txR - tw - 6, ty1 + 4);
      ctx.lineTo(lerp(txR - tw - 6, txR + 6, crossP), ty1 - 4);
      ctx.stroke();
      ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 4.2;
      ctx.beginPath();
      ctx.moveTo(txR - tw - 6, ty1 + 4);
      ctx.lineTo(lerp(txR - tw - 6, txR + 6, crossP), ty1 - 4);
      ctx.stroke();
    }
    var corrA = ease(seg(p, 0.48, 0.66));
    if (corrA > 0.02) {
      ctx.globalAlpha = corrA;
      aralHaloText("实测：全是花岗岩", txR, ty2, "900 30px " + FONT, KS2.goldText, "right", "middle", 8.0, "rgba(252,249,242,0.95)");
    }
    ctx.restore();

    ks2Derrick(x, yTop - 2, 0.48, 0.88);
    ks2Shaft(x, yTop, yBot, dNow / 15000, 1.0, { bitScale: 1.22, rotSec: t * 2.2 });

    // 唯一标注（细引线+圆圈锚定 7,000m 穿过点；7,000 全屏只在此处出现一次！）
    ks2Callout({ x: x + 10, y: y7k }, 1185, 415, "7,000 米：没有玄武岩", "钻穿预测界线 · 高压花岗岩变性", KS2.crimson, ease(seg(p, 0.16, 0.36)));
    ks2DepthHud({ label: "当前钻深", value: fmt(dNow) + " m", sub: "已穿过预测分界", progress01: dNow / 15000, accent: KS2.gold });
    ks2Chrome();
  };

  // 镜6：49.6-56.1s · 推近看细节 · 6 公里远古微体化石
  DRAW.kola_s2_fossil_6km = function (p, t) {
    ks2Bg(p);
    var x = Math.round(W * 0.48), yTop = 148, yBot = 825;
    var y6k = lerp(yTop, yBot, 6000 / 15000);
    ks2Shaft(x, yTop, yBot, 7450 / 15000, 1.0, { bitScale: 1.15, rotSec: t });

    // 写实微体浮游生物化石线稿徽章（非卡通贴纸，细科研绘图风格锚定 6km 深度）
    var fa = ease(seg(p, 0.18, 0.45));
    if (fa > 0.02) {
      var fx = x - 160, fy = Math.round(y6k);
      ctx.save(); ctx.globalAlpha = fa;
      ctx.fillStyle = KS2.hudBg;
      ctx.beginPath(); ctx.arc(fx, fy, 56, 0, 7); ctx.fill();
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 4.2; ctx.stroke();
      ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 2.2; ctx.stroke();
      // 对数螺线微体化石科研线稿
      ctx.strokeStyle = KS2.hudGold; ctx.lineWidth = 2.2; ctx.beginPath();
      for (var i = 0; i <= 72; i++) {
        var th = (i / 72) * Math.PI * 5.0;
        var rr = 3 + i * 0.56;
        var px = fx + Math.cos(th) * rr, py = fy + Math.sin(th) * rr;
        if (i === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      }
      ctx.stroke();
      // 细连线至金线 6km 节点
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 4.0; ctx.setLineDash([5, 4]);
      ctx.beginPath(); ctx.moveTo(fx + 56, fy); ctx.lineTo(x - 8, fy); ctx.stroke();
      ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 2.0;
      ctx.beginPath(); ctx.moveTo(fx + 56, fy); ctx.lineTo(x - 8, fy); ctx.stroke();
      ctx.setLineDash([]);
      ctx.restore();
    }

    ks2Callout({ x: x, y: y6k }, 1180, 360, "6 公里 · 远古化石", "约 20 亿年前浮游生物微体化石", KS2.cyan, ease(seg(p, 0.14, 0.34)));
    ks2DepthHud({ label: "当前钻深", value: "7,450 m", sub: "6km 岩芯取样实测", progress01: 7450 / 15000, accent: KS2.gold });
    ks2Chrome();
  };

  // 镜7：56.1-60.2s · 正俯视特写 · 井口返出泥浆带氢气
  DRAW.kola_s2_boiling_mud = function (p, t) {
    ks2Bg(p);
    var site = mapProject(KOLA_SITE);
    ks2Derrick(site.x, site.y - 8, 1.0, 1.0);
    // 井口泥浆返出与氢气上升微泡动效（克制写实，直接锚定井口）
    ctx.save();
    ctx.fillStyle = "rgba(92,64,38,0.72)"; ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.2;
    ctx.beginPath(); ctx.ellipse(site.x, site.y + 18, 84, 24, 0, 0, 7); ctx.fill(); ctx.stroke();
    for (var i = 0; i < 18; i++) {
      var ph = (t * (0.45 + rnd(i) * 0.35) + rnd(i * 7)) % 1;
      var bx = site.x + (rnd(i * 3 + 1) - 0.5) * 124;
      var by = site.y + 16 - ph * 115;
      ctx.strokeStyle = "rgba(252,249,242," + ((1 - ph) * 0.85).toFixed(2) + ")";
      ctx.lineWidth = 3.6;
      ctx.beginPath(); ctx.arc(bx, by, 3.5 + ph * 8.5, 0, 7); ctx.stroke();
      ctx.strokeStyle = "rgba(12,94,116," + ((1 - ph) * 0.92).toFixed(2) + ")";
      ctx.lineWidth = 1.8;
      ctx.beginPath(); ctx.arc(bx, by, 3.5 + ph * 8.5, 0, 7); ctx.stroke();
    }
    ctx.restore();

    ks2Callout({ x: site.x, y: site.y + 12 }, 1180, 320, "泥浆带氢气", "返出泥浆沸腾 · 含异常氢气 H₂", KS2.cyan, ease(seg(p, 0.10, 0.30)));
    ks2DepthHud({ label: "当前钻深", value: "7,800 m", sub: "井口循环泥浆监测", progress01: 7800 / 15000, accent: KS2.gold });
    ks2Chrome();
  };

  // 镜8：60.5-71.9s · 沿路线平移跟随 · 1979 突破 9,583 米世界第一
  DRAW.kola_s2_record_1979 = function (p, t) {
    ks2Bg(p);
    var x = Math.round(W * 0.48), yTop = 148, yBot = 825;
    var dNow = lerp(7800, 9583, easeOutCubic(seg(p, 0.08, 0.80)));
    ks2Derrick(x, yTop - 2, 0.48, 0.85);
    var shaft = ks2Shaft(x, yTop, yBot, dNow / 15000, 1.0, { bitScale: 1.22, rotSec: t * 2.4 });

    ks2Callout({ x: shaft.x, y: shaft.yBit }, 1180, 480, "1979 · 世界第一", "突破原世界最深钻井纪录", KS2.gold, ease(seg(p, 0.35, 0.55)));
    ks2DepthHud({ label: "当前钻深", value: fmt(dNow) + " m", sub: "1979 刷新世界纪录", progress01: dNow / 15000, accent: KS2.gold, locked: p > 0.80 });
    ks2Chrome();
  };

  // 镜9（探针3）：71.9-77.6s · 推近看细节 · 12,262 落锤（金线定格、计数落锤停住、青线仍悬在前方）
  DRAW.kola_s2_record_12262 = function (p, t) {
    ks2Bg(p);
    var x = Math.round(W * 0.48), yTop = 178, yBot = 845;
    var moveP = easeOutCubic(seg(p, 0.04, 0.58));
    var dNow = lerp(9583, 12262, moveP);
    var locked = p >= 0.58;

    ks2Derrick(x, yTop - 2, 0.48, 0.88);
    var shaft = ks2Shaft(x, yTop, yBot, dNow / 15000, 1.0, {
      bitScale: 1.28,
      rotSec: locked ? 0 : t * 2.4
    });

    // 抵达 12,262m 瞬间发出一圈克制金属定格环（对齐 EP12 暖白+琥珀金）
    if (locked) {
      var ringP = easeOutCubic(seg(p, 0.58, 0.88));
      ctx.save();
      ctx.globalAlpha = 1 - ringP * 0.65;
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 5.2;
      ctx.beginPath(); ctx.arc(shaft.x, shaft.yBit + 10, 28 + ringP * 32, 0, 7); ctx.stroke();
      ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.8;
      ctx.beginPath(); ctx.arc(shaft.x, shaft.yBit + 10, 28 + ringP * 32, 0, 7); ctx.stroke();
      ctx.restore();
    }

    // 唯一标注锚定钻头右侧止点（不遮钻头主体，12,262 只在左上角计数落锤出现一次！）
    ks2Callout({ x: shaft.x + 22, y: shaft.yBit + 10 }, 1185, 575, "第三孔定格 · 垂深纪录", "至今无人能破 · 青线仍悬在前方", KS2.gold, ease(seg(p, 0.22, 0.44)));

    // 左上角深度计数落锤定格于 12,262 m
    ks2DepthHud({
      label: locked ? "垂深纪录 · 已定格" : "正在下探",
      value: fmt(dNow) + " m",
      sub: "SG-3 第三孔实测 · 尚余 2,738 m",
      progress01: dNow / 15000,
      accent: KS2.gold,
      locked: locked
    });
    ks2Chrome();
  };

  // 镜10：77.8-85.8s · 推近看细节 · 1992 第四孔 11,882 米 · 180℃ 温度阻挡层显形
  DRAW.kola_s2_heat_180c = function (p, t) {
    ks2Bg(p);
    var x = Math.round(W * 0.48), yTop = 142, yBot = 835;
    var shaft = ks2Shaft(x, yTop, yBot, 11882 / 15000, 1.0, {
      bitScale: 1.28,
      rotSec: t * 0.6,
      heatGlow: ease(seg(p, 0.15, 0.55))
    });

    // 钻头前方温度阻挡层（约束可视化：多层等温热浪弧线直接挡在钻头正前方）
    var ha = ease(seg(p, 0.16, 0.52));
    if (ha > 0.02) {
      ctx.save(); ctx.globalAlpha = ha;
      var yHeat = shaft.yBit + 36;
      var hg = ctx.createRadialGradient(x, yHeat + 26, 16, x, yHeat + 26, 220);
      hg.addColorStop(0, "rgba(185,28,28,0.46)");
      hg.addColorStop(0.55, "rgba(180,83,9,0.22)");
      hg.addColorStop(1, "rgba(185,28,28,0)");
      ctx.fillStyle = hg;
      ctx.beginPath(); ctx.ellipse(x, yHeat + 28, 230, 86, 0, 0, 7); ctx.fill();

      for (var k = 0; k < 4; k++) {
        var yy = yHeat + k * 18;
        ctx.strokeStyle = k < 2 ? KS2.crimson : KS2.gold;
        ctx.lineWidth = 3.6 - k * 0.5;
        ctx.beginPath();
        for (var dx = -170; dx <= 170; dx += 14) {
          var wy = yy + Math.sin(dx * 0.04 + t * 2.6 + k * 1.4) * 5 - Math.cos((dx / 170) * Math.PI * 0.5) * 14;
          if (dx === -170) ctx.moveTo(x + dx, wy); else ctx.lineTo(x + dx, wy);
        }
        ctx.stroke();
      }
      ctx.restore();
    }

    ks2Callout({ x: x, y: shaft.yBit + 42 }, 1180, 560, "180℃ · 远高于预期", "1992 第四孔实测 · 高温阻挡层显形", KS2.crimson, ease(seg(p, 0.20, 0.42)));
    ks2DepthHud({ label: "第四孔钻深", value: "11,882 m", sub: "原预测仅 ~100℃", progress01: 11882 / 15000, accent: KS2.crimson, locked: true });
    ks2Chrome();
  };

  // 镜11：85.8-95.5s · 拉远交代 · 欧洲尺度：科拉与德国 KTB 两点同框对比
  DRAW.kola_s2_germany_ktb = function (p, t) {
    ks2Bg(p);
    var pKola = mapProject(KOLA_SITE);
    var pKtb = mapProject([12.12, 49.82]); // 德国巴伐利亚 Windischeschenbach KTB 超深钻孔

    // 两点细弧连线（状态对比：深≠热）
    var lp = easeOutCubic(seg(p, 0.14, 0.60));
    ctx.save();
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 5.2; ctx.setLineDash([10, 7]);
    ctx.beginPath(); ctx.moveTo(pKola.x, pKola.y); ctx.lineTo(lerp(pKola.x, pKtb.x, lp), lerp(pKola.y, pKtb.y, lp)); ctx.stroke();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.6;
    ctx.beginPath(); ctx.moveTo(pKola.x, pKola.y); ctx.lineTo(lerp(pKola.x, pKtb.x, lp), lerp(pKola.y, pKtb.y, lp)); ctx.stroke();
    ctx.setLineDash([]);
    // 科拉锚点（琥珀金 + 暖白外环）
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pKola.x, pKola.y, 10, 0, 7); ctx.fill();
    ctx.fillStyle = KS2.gold; ctx.beginPath(); ctx.arc(pKola.x, pKola.y, 6.5, 0, 7); ctx.fill();
    // 德国 KTB 锚点（暗绯红 + 暖白外环）
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pKtb.x, pKtb.y, 10, 0, 7); ctx.fill();
    ctx.fillStyle = KS2.crimson; ctx.beginPath(); ctx.arc(pKtb.x, pKtb.y, 6.5, 0, 7); ctx.fill();
    ctx.restore();

    ks2Callout(pKtb, 1120, 560, "德国 9,101 米 · 260℃", "更浅却更热 · 全看地温梯度", KS2.crimson, ease(seg(p, 0.24, 0.44)));
    ks2DepthHud({ label: "对照 · 科拉第四孔", value: "11,882 m", sub: "实测温度 180℃", progress01: 11882 / 15000, accent: KS2.gold });
    ks2Chrome();
  };

  // 镜12（探针4）：95.8-101.6s · 正俯视特写 · 岩石像塑料流动，井壁瞬间回弹合拢（约束拍出来！）
  DRAW.kola_s2_plastic_rock = function (p, t) {
    ks2Bg(p);
    var cx = Math.round(W * 0.48), yTop = 165, yBot = 835;
    var squeeze = easeOutCubic(seg(p, 0.12, 0.78));
    var bitY = 530;

    // 钻孔剖面通道 + 高温高压塑性岩石从两侧向内挤压合拢动画（四周自然羽化融入卫星地貌，零硬切矩形边！）
    ctx.save();
    var wallHalf0 = 96;
    var pinch = lerp(0, 62, squeeze);

    // 两侧径向羽化热塑性流动体（扩宽裁切边界至 440px，确保径向衰减归零无竖向切边）
    [-1, 1].forEach(function (dir) {
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(cx + dir * 440, bitY - 310);
      ctx.lineTo(cx + dir * wallHalf0, bitY - 310);
      ctx.bezierCurveTo(cx + dir * (wallHalf0 - pinch * 0.35), bitY - 115, cx + dir * (wallHalf0 - pinch * 1.15), bitY - 24, cx + dir * (wallHalf0 - pinch), bitY + 24);
      ctx.bezierCurveTo(cx + dir * (wallHalf0 - pinch * 1.15), bitY + 95, cx + dir * (wallHalf0 - pinch * 0.15), bitY + 260, cx + dir * wallHalf0, bitY + 300);
      ctx.lineTo(cx + dir * 440, bitY + 300);
      ctx.closePath();
      ctx.clip();

      var rg = ctx.createRadialGradient(cx + dir * (wallHalf0 - pinch + 24), bitY, 18, cx + dir * (wallHalf0 - pinch + 84), bitY, 275);
      rg.addColorStop(0, "rgba(185,28,28,0.68)");
      rg.addColorStop(0.45, "rgba(180,83,9,0.42)");
      rg.addColorStop(0.82, "rgba(180,83,9,0.12)");
      rg.addColorStop(1, "rgba(180,83,9,0)");
      ctx.fillStyle = rg;
      ctx.fillRect(cx - 450, bitY - 320, 900, 640);
      ctx.restore();
    });

    // 井壁回弹合拢轮廓线（两端渐隐，暖白外廓 + EP12 暗绯红，绝无上下硬切头）
    var drawWall = function (dir, colTop, colMid, lw) {
      var wg = ctx.createLinearGradient(0, bitY - 260, 0, bitY + 250);
      wg.addColorStop(0, colTop); wg.addColorStop(0.22, colMid);
      wg.addColorStop(0.78, colMid); wg.addColorStop(1, colTop);
      ctx.strokeStyle = wg; ctx.lineWidth = lw;
      ctx.beginPath();
      ctx.moveTo(cx + dir * wallHalf0, bitY - 260);
      ctx.bezierCurveTo(cx + dir * (wallHalf0 - pinch * 0.35), bitY - 115, cx + dir * (wallHalf0 - pinch * 1.15), bitY - 24, cx + dir * (wallHalf0 - pinch), bitY + 24);
      ctx.bezierCurveTo(cx + dir * (wallHalf0 - pinch * 1.15), bitY + 95, cx + dir * (wallHalf0 - pinch * 0.15), bitY + 250, cx + dir * wallHalf0, bitY + 250);
      ctx.stroke();
    };
    drawWall(-1, "rgba(252,249,242,0)", "rgba(252,249,242,0.88)", 6.8);
    drawWall(1,  "rgba(252,249,242,0)", "rgba(252,249,242,0.88)", 6.8);
    drawWall(-1, "rgba(185,28,28,0)", KS2.crimson, 3.0);
    drawWall(1,  "rgba(185,28,28,0)", KS2.crimson, 3.0);

    // 塑性岩石挤压流线与向内箭头（直观拍出“像塑料一样流动挤死井壁”，克制暖白+暗绯红）
    for (var row = -2; row <= 2; row++) {
      var ry = bitY + row * 48;
      var flowShift = Math.sin(t * 2.2 + row) * 6;
      [-1, 1].forEach(function (dir) {
        var xStart = cx + dir * 235;
        var xEnd = cx + dir * (wallHalf0 - pinch + 14);
        ctx.strokeStyle = "rgba(252,249,242,0.88)"; ctx.lineWidth = 4.2;
        ctx.beginPath();
        ctx.moveTo(xStart, ry + flowShift);
        ctx.quadraticCurveTo(lerp(xStart, xEnd, 0.5), ry - row * 8, xEnd, ry);
        ctx.stroke();
        ctx.strokeStyle = KS2.crimsonText; ctx.lineWidth = 2.0;
        ctx.beginPath();
        ctx.moveTo(xStart, ry + flowShift);
        ctx.quadraticCurveTo(lerp(xStart, xEnd, 0.5), ry - row * 8, xEnd, ry);
        ctx.stroke();
        // 箭头尖指向钻头中心
        ctx.strokeStyle = "rgba(252,249,242,0.92)"; ctx.lineWidth = 4.2;
        ctx.beginPath();
        ctx.moveTo(xEnd + dir * 10, ry - 6);
        ctx.lineTo(xEnd, ry);
        ctx.lineTo(xEnd + dir * 10, ry + 6);
        ctx.stroke();
        ctx.strokeStyle = KS2.crimsonText; ctx.lineWidth = 2.0;
        ctx.beginPath();
        ctx.moveTo(xEnd + dir * 10, ry - 6);
        ctx.lineTo(xEnd, ry);
        ctx.lineTo(xEnd + dir * 10, ry + 6);
        ctx.stroke();
      });
    }
    ctx.restore();

    // 金线 + 特写放大钻头（被塑性岩壁死死夹住）+ 青线被阻断在前方
    ks2Shaft(cx, yTop, yBot, (bitY - yTop) / (yBot - yTop), 1.0, {
      bitScale: 1.55,
      rotSec: lerp(t * 1.6, 0, squeeze),
      heatGlow: 0.95
    });

    // 唯一标注锚定挤压合拢的井壁处
    ks2Callout({ x: cx + wallHalf0 - pinch, y: bitY + 10 }, 1185, 440, "岩石像塑料流动", "高温高压下井壁瞬间回弹合拢", KS2.crimson, ease(seg(p, 0.14, 0.34)));
    ks2DepthHud({ label: "孔底高压塑性带", value: "12,262 m", sub: "实测温度 ~180℃ · 井壁合拢", progress01: 12262 / 15000, accent: KS2.crimson, locked: true });
    ks2Chrome();
  };

  // 镜13：101.6-111.8s · 沿路线平移跟随 · 1984 咬断 5 公里钻杆，1990 再次断钻
  DRAW.kola_s2_pipe_break = function (p, t) {
    ks2Bg(p);
    var x = Math.round(W * 0.48), yTop = 148, yBot = 825;
    var yBreak = lerp(yTop, yBot, 7000 / 15000);
    var gap = easeOutCubic(seg(p, 0.18, 0.50)) * 22;

    // 断裂金线（上段与下段在 7km 处错位裂开，展示 5km 钻杆被咬断留在孔底）
    ks2Derrick(x, yTop - 2, 0.50, 0.85);
    ks2Shaft(x, yTop, yBreak - gap, 1.0, 1.0, { showBit: false });
    ks2Shaft(x + 8, yBreak + gap, yBot, 0.78, 1.0, { bitScale: 1.15, rotSec: 0, heatGlow: 0.5 });

    // 金属断裂锯齿标记
    var ba = ease(seg(p, 0.22, 0.45));
    if (ba > 0.02) {
      ctx.save(); ctx.globalAlpha = ba;
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 6.8;
      ctx.beginPath(); ctx.moveTo(x - 28, yBreak - 14); ctx.lineTo(x + 28, yBreak + 14); ctx.stroke();
      ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 3.4;
      ctx.beginPath(); ctx.moveTo(x - 28, yBreak - 14); ctx.lineTo(x + 28, yBreak + 14); ctx.stroke();
      ctx.restore();
    }

    ks2Callout({ x: x, y: yBreak }, 1180, 410, "1984 · 咬断 5 公里钻杆", "1990 再次断钻 · 只能侧钻重开", KS2.crimson, ease(seg(p, 0.16, 0.36)));
    ks2DepthHud({ label: "钻杆断裂深度", value: "~7,000 m", sub: "5km 钻杆被塑性岩壁咬死", progress01: 12262 / 15000, accent: KS2.crimson });
    ks2Chrome();
  };

  // 镜14（探针5）：111.8-126.9s · 拉远交代 · 金青线全剖面（金线止于 12,262，青线虚线通向 15,000 无人走完）
  DRAW.kola_s2_gold_cyan = function (p, t) {
    ks2Bg(p);
    var x = Math.round(W * 0.48), yTop = 196, yBot = 845;
    ks2Derrick(x, yTop - 4, 0.68, 1.0);
    var shaft = ks2Shaft(x, yTop, yBot, 12262 / 15000, 1.0, { sealedCap: true });

    // 青线终点极简 EP12式深青粗字+暖白光晕（15,000 m 全屏只出现这一次，直接长在地图上无灰底条）
    ctx.save();
    ctx.globalAlpha = ease(seg(p, 0.24, 0.48));
    aralHaloText("目标 15,000 m（无人走完）", x + 36, yBot, "900 22px Consolas,monospace", KS2.cyan, "left", "middle", 7.2, "rgba(252,249,242,0.95)");
    ctx.restore();

    // 唯一主标注锚定金青交界封存点
    ks2Callout({ x: shaft.x, y: shaft.yBit }, 1185, 560, "金线到此为止", "1994.08 停钻封存 · 青线再没人走完", KS2.gold, ease(seg(p, 0.14, 0.34)));
    ks2DepthHud({ label: "最终止步 · 金线已钻", value: "12,262 m", sub: "1992 停工 · 1994 封存", progress01: 12262 / 15000, accent: KS2.gold, locked: true });
    ks2Chrome();
  };

  // 镜15：126.9-140.4s · 拉远交代 · 卡塔尔水平井（横线）vs 科拉金线（竖线）同框对比
  DRAW.kola_s2_qatar_compare = function (p, t) {
    ks2Bg(p);
    var xKola = 470, yTop = 190, yBot = 820;
    var span = yBot - yTop;
    ks2Derrick(xKola, yTop - 4, 0.62, 1.0);
    ks2Shaft(xKola, yTop, yBot, 1.0, 1.0, { sealedCap: true });

    // 地表细基准线
    ctx.save();
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 4.4;
    ctx.beginPath(); ctx.moveTo(390, yTop); ctx.lineTo(1740, yTop); ctx.stroke();
    ctx.strokeStyle = KS2.sub; ctx.lineWidth = 1.8;
    ctx.beginPath(); ctx.moveTo(390, yTop); ctx.lineTo(1740, yTop); ctx.stroke();

    // 卡塔尔水平井（2008）：先下潜至垂深 1,387m (仅 11.3% 垂深)，再横向延展总长 12,289m
    var qx0 = 670;
    var qy = yTop + span * (1387 / 12262);
    var prog = easeOutCubic(seg(p, 0.14, 0.72));
    var qxEnd = lerp(qx0 + 60, 1690, prog);

    ctx.lineCap = "round"; ctx.lineJoin = "round";
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 10.5;
    ctx.beginPath(); ctx.moveTo(qx0, yTop); ctx.lineTo(qx0, qy - 12);
    ctx.quadraticCurveTo(qx0, qy + 16, qx0 + 42, qy + 16); ctx.lineTo(qxEnd, qy + 16); ctx.stroke();
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 5.5;
    ctx.beginPath(); ctx.moveTo(qx0, yTop); ctx.lineTo(qx0, qy - 12);
    ctx.quadraticCurveTo(qx0, qy + 16, qx0 + 42, qy + 16); ctx.lineTo(qxEnd, qy + 16); ctx.stroke();
    ctx.restore();

    ks2Callout({ x: qxEnd, y: qy + 16 }, 1040, 440, "总长 12,289 · 垂深 1,387", "2008 卡塔尔水平井 · 垂深无人超越科拉", KS2.cyan, ease(seg(p, 0.24, 0.46)));
    ks2DepthHud({ label: "科拉垂直深度", value: "12,262 m", sub: "垂深纪录至今无人超越", progress01: 12262 / 15000, accent: KS2.gold, locked: true });
    ks2Chrome();
  };

  // 镜16：140.4-147.5s · 拉远交代 · 地壳尺度（12km ≈ 地壳 1/3，必须标注压缩比例！）
  DRAW.kola_s2_crust_third = function (p, t) {
    ks2Bg(p);
    var cx = Math.round(W * 0.50);
    var ySurf = 290, crustH = 390; // 约 35km 大陆地壳示意厚带

    ctx.save();
    // 半透明大陆地壳弧层带（保留卫星底图可见，明确标注比例压缩）
    var cg = ctx.createLinearGradient(0, ySurf, 0, ySurf + crustH);
    cg.addColorStop(0, "rgba(15,23,42,0.52)");
    cg.addColorStop(0.75, "rgba(30,41,59,0.58)");
    cg.addColorStop(1, "rgba(180,83,9,0.52)");
    ctx.fillStyle = cg;
    ctx.fillRect(160, ySurf, W - 320, crustH);

    // 地表线与莫霍面（地壳底界）
    ctx.strokeStyle = KS2.goldHi; ctx.lineWidth = 2.6;
    ctx.beginPath(); ctx.moveTo(160, ySurf); ctx.lineTo(W - 160, ySurf); ctx.stroke();
    ctx.strokeStyle = KS2.crimsonHi; ctx.lineWidth = 2.6; ctx.setLineDash([12, 8]);
    ctx.beginPath(); ctx.moveTo(160, ySurf + crustH); ctx.lineTo(W - 160, ySurf + crustH); ctx.stroke();
    ctx.setLineDash([]);

    // 科拉金线仅占约 1/3（12.26 / 35 ≈ 35%）
    var kolaH = Math.round(crustH * (12.262 / 35));
    ks2Derrick(cx, ySurf - 2, 0.52, 1.0);
    ks2Shaft(cx, ySurf, ySurf + kolaH, 1.0, 1.0, { sealedCap: true });

    // 压缩比例说明（第二季原创红线：夸张比例必须画面标注！对齐 EP12 深墨+暖白光晕直接长在地图上）
    aralHaloText("注：地壳纵向比例压缩示意（~35 km）", 174, ySurf + crustH + 31, "800 16px " + FONT, KS2.ink, "left", "middle", 6.2, "rgba(252,249,242,0.95)");
    ctx.restore();

    ks2Callout({ x: cx, y: ySurf + kolaH }, 1140, 370, "只划破地壳约 1/3", "不到地球半径的千分之二", KS2.gold, ease(seg(p, 0.16, 0.36)));
    ks2DepthHud({ label: "科拉垂深", value: "12.26 km", sub: "大陆地壳平均厚 ~35 km", progress01: 12.26 / 35, accent: KS2.gold });
    ks2Chrome();
  };

  // 镜17：147.5-160.6s · 推近看细节 · 地热/深部能源绕不开这道坎
  DRAW.kola_s2_geothermal = function (p, t) {
    ks2Bg(p);
    var site = mapProject(KOLA_SITE);
    ks2Derrick(site.x, site.y - 6, 0.96, 1.0);
    var shaft = ks2Shaft(site.x, site.y, site.y + 340, 12262 / 15000, 1.0, {
      bitScale: 1.18,
      rotSec: 0,
      heatGlow: 0.72
    });
    // 深部地热上升细流线（具象关联地热能源）
    ctx.save();
    for (var i = -1; i <= 1; i += 2) {
      var ph = (t * 0.45) % 1;
      var rx = site.x + i * 44;
      ctx.strokeStyle = "rgba(251,191,36,0.75)"; ctx.lineWidth = 2.4; ctx.setLineDash([8, 6]);
      ctx.beginPath(); ctx.moveTo(rx, shaft.yBit); ctx.lineTo(rx, site.y + 18); ctx.stroke();
      ctx.setLineDash([]);
      var py = lerp(shaft.yBit, site.y + 24, ph);
      ctx.fillStyle = KS2.goldHi; ctx.beginPath(); ctx.arc(rx, py, 4.2, 0, 7); ctx.fill();
    }
    ctx.restore();

    ks2Callout({ x: site.x, y: site.y }, 1180, 310, "地热 · 深部能源绕不开", "越往下，高温高压岩石越不听话", KS2.gold, ease(seg(p, 0.18, 0.38)));
    ks2DepthHud({ label: "深部热阻阈值", value: "180℃+", sub: "现代地热钻探同一道坎", progress01: 12262 / 15000, accent: KS2.gold });
    ks2Chrome();
  };

  // 镜18（探针6）：160.6-177.47s · 拉远交代 · 闭环帧（全程深度剖面+地表井场同框+账单落锤+左右站队锚定，可截图）
  DRAW.kola_s2_closing_loop = function (p, t) {
    ks2Bg(p);
    var cx = Math.round(W * 0.50);
    var yTop = 316, yBot = 845;

    // 1. 地表钻井场（卫星实景）+ 写实井架(顶在 y=195，距顶部账单条留足 50px 净空零重叠！) + 全程深度剖面同框
    ks2Derrick(cx, yTop - 4, 0.66, 1.0);
    var shaft = ks2Shaft(cx, yTop, yBot, 12262 / 15000, 1.0, { sealedCap: true });

    // 2. 账单句落锤（顶部居中 EP12式深墨粗字+暖白光晕直接长在地图上 + 细琥珀底划线，无白卡/无深底pill）
    var billA = ease(seg(p, 0.06, 0.24));
    if (billA > 0.02) {
      ctx.save(); ctx.globalAlpha = billA;
      var billStr = "20 多年 · 一口井 · 账单厚到经费耗尽";
      ctx.font = "900 38px " + FONT;
      var lineW = Math.round(ctx.measureText(billStr).width * 0.72);
      var by = 82;
      aralHaloText(billStr, W / 2, by + 26, "900 38px " + FONT, KS2.ink, "center", "middle", 8.5, "rgba(252,249,242,0.95)");
      ctx.fillStyle = KS2.lineHalo;
      ctx.fillRect(Math.round((W - lineW) / 2) - 2, by + 53, lineW + 4, 6.5);
      ctx.fillStyle = KS2.gold;
      ctx.fillRect(Math.round((W - lineW) / 2), by + 54.5, lineW, 3.5);
      ctx.restore();
    }

    // 3. 左右站队锚定（严格去 OPTION 白卡！左锚未完青线继续下钻，右锚金线止点封存止损，引线零交叉）
    var stA = ease(seg(p, 0.24, 0.46));
    ks2Callout({ x: shaft.x - 10, y: lerp(shaft.yBit, shaft.yBot, 0.55) }, 165, 520, "继续砸钱往下钻", "直面高温失控与频断钻杆", KS2.crimson, stA);
    ks2Callout({ x: shaft.x + 14, y: shaft.yBit }, 1345, 520, "及时封存止损", "1994 封存井口 · 守住垂深纪录", KS2.cyan, stA);

    // 4. 左上角常驻深度计数（12,262 m 全屏只出现这一次！）
    ks2DepthHud({
      label: "SG-3 最终进尺",
      value: "12,262 m",
      sub: "金线止步 · 青线目标 15,000 m",
      progress01: 12262 / 15000,
      accent: KS2.gold,
      locked: true
    });
    ks2Chrome();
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
