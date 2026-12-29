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
  var IS_MOHOLE_S2 = (cfg.type || "").indexOf("mohole_s2_") === 0;
  var IS_DSDP_S2 = (cfg.type || "").indexOf("dsdp_s2_") === 0;
  var IS_CHUNNEL_S2 = (cfg.type || "").indexOf("chunnel_s2_") === 0;
  var IS_SEIKAN_S2 = (cfg.type || "").indexOf("seikan_s2_") === 0;
  var IS_AQUA_S2 = (cfg.type || "").indexOf("aqua_s2_") === 0;
  var IS_TGD_S2 = (cfg.type || "").indexOf("tgd_s2_") === 0;
  var IS_ITAIPU_S2 = (cfg.type || "").indexOf("itaipu_s2_") === 0;
  var IS_ASWAN_S2 = (cfg.type || "").indexOf("aswan_s2_") === 0;
  var IS_PIPER_S2 = (cfg.type || "").indexOf("piper_s2_") === 0;
  var IS_PIPER_AB = (cfg.type || "").indexOf("piper_ab_") === 0;
  var IS_DEEPWATER_S2 = (cfg.type || "").indexOf("deepwater_s2_") === 0;
  var IS_BRENT_S2 = (cfg.type || "").indexOf("brent_s2_") === 0;
  var IS_S2_DOC = IS_ARAL || IS_KOLA_S2 || IS_MOHOLE_S2 || IS_DSDP_S2 || IS_CHUNNEL_S2 || IS_SEIKAN_S2 || IS_AQUA_S2 || IS_TGD_S2 || IS_ITAIPU_S2 || IS_ASWAN_S2 || IS_PIPER_S2 || IS_DEEPWATER_S2 || IS_BRENT_S2;
  // 全片统一真卫星地图打底（S02E01 全面对齐 EP12 v4 亮色真卫星地图 + 悬浮圆角剖面窗）
  var HAS_MAP = typeof maplibregl !== "undefined";
  var NEED_MAP = HAS_MAP;
  var IS_MAP = (!!MAP_TYPES[cfg.type] || IS_S2_DOC) && NEED_MAP;
  var GT0 = parseFloat(qs.get("t0") || "0") || 0; // 全局时间偏移：非地图镜相机按全片时间连续漂移，跨镜不跳
  var CUR_SEC = 0; // 当前镜内秒（draw 写入；合并镜 part 切换时底图相机不跳）
  var KOLA = [30.64, 69.38];
  var KOLA_SITE = [30.6086, 69.3961]; // 真实科拉 SG-3 钻井场精确坐标（Esri World Imagery）
  var MOHOLE_GUAD = [-118.28, 28.88]; // 墨西哥瓜达卢佩岛外海（1961 CUSS I 试钻点）
  var MOHOLE_LAJOLLA = [-117.25, 32.87]; // 美国圣地亚哥/斯克里普斯（1957 提案与起航点）
  var MOHOLE_DC = [-77.04, 38.90]; // 华盛顿特区（NSF 美国国家科学基金会拨款起点）
  var MOHOLE_MAUI = [-156.10, 22.30]; // 夏威夷毛伊岛以北（1965 二期正式选址）
  var MOHOLE_CUSS_IMG = null;
  var MOHOLE_IMG_READY = (cfg.type === "mohole_s2_core_183m")
    ? new Promise(function (resolve) {
        var img = new Image();
        img.onload = function () { MOHOLE_CUSS_IMG = img; resolve(true); };
        img.onerror = function () { resolve(false); };
        img.src = "cuss_i_1961.png";
      })
    : Promise.resolve(true);
  var DSDP_CORE_IMG = null;
  var DSDP_IMG_READY = (cfg.type === "dsdp_s2_core_fossil")
    ? new Promise(function (resolve) {
        var img = new Image();
        img.onload = function () { DSDP_CORE_IMG = img; resolve(true); };
        img.onerror = function () { resolve(false); };
        img.src = "south_atlantic_core_awi.jpg";
      })
    : Promise.resolve(true);
  var SEIKAN_TOYA_IMG = null;
  var SEIKAN_IMG_READY = (cfg.type === "seikan_s2_toyamaru_1954")
    ? new Promise(function (resolve) {
        var img = new Image();
        img.onload = function () { SEIKAN_TOYA_IMG = img; resolve(true); };
        img.onerror = function () { resolve(false); };
        img.src = "toya_maru_1954.jpg";
      })
    : Promise.resolve(true);
  var AQUA_UMI_IMG = null;
  var AQUA_IMG_READY = (cfg.type === "aqua_s2_umihotaru_650")
    ? new Promise(function (resolve) {
        var img = new Image();
        img.onload = function () { AQUA_UMI_IMG = img; resolve(true); };
        img.onerror = function () { resolve(false); };
        img.src = "umihotaru_aerial.jpg";
      })
    : Promise.resolve(true);
  var TGD_LIFT_IMG = null;
  var TGD_IMG_READY = (cfg.type === "tgd_s2_shiplift")
    ? new Promise(function (resolve) {
        var img = new Image();
        img.onload = function () { TGD_LIFT_IMG = img; resolve(true); };
        img.onerror = function () { resolve(false); };
        img.src = "tgd_shiplift_real.jpg";
      })
    : Promise.resolve(true);
  var ITAIPU_FALLS_IMG = null;
  var ITAIPU_IMG_READY = (cfg.type === "itaipu_s2_guaira_1982")
    ? new Promise(function (resolve) {
        var img = new Image();
        img.onload = function () { ITAIPU_FALLS_IMG = img; resolve(true); };
        img.onerror = function () { resolve(false); };
        img.src = "guaira_falls_archival.jpg";
      })
    : Promise.resolve(true);
  var ASWAN_ABU_IMG = null;
  var ASWAN_IMG_READY = (cfg.type === "aswan_s2_abu_simbel")
    ? new Promise(function (resolve) {
        var img = new Image();
        img.onload = function () { ASWAN_ABU_IMG = img; resolve(true); };
        img.onerror = function () { resolve(false); };
        img.src = "abu_simbel_relocation.jpg";
      })
    : Promise.resolve(true);
  var PIPER_CONN_IMG = null;
  var PIPER_IMG_READY = (cfg.type === "piper_s2_subsea_network")
    ? new Promise(function (resolve) {
        var img = new Image();
        img.onload = function () { PIPER_CONN_IMG = img; resolve(true); };
        img.onerror = function () { resolve(false); };
        img.src = "piper_connections_blueprint.jpg";
      })
    : Promise.resolve(true);
  var DWH_MODIS_IMG = null;
  var DWH_IMG_READY = (cfg.type === "deepwater_s2_total_490m")
    ? new Promise(function (resolve) {
        var img = new Image();
        img.onload = function () { DWH_MODIS_IMG = img; resolve(true); };
        img.onerror = function () { resolve(false); };
        img.src = "dwh_modis_20100524.jpg";
      })
    : Promise.resolve(true);
  var BRENT_OCC_IMG = null;
  var BRENT_IMG_READY = (cfg.type === "brent_s2_occupy_1995")
    ? new Promise(function (resolve) {
        var img = new Image();
        img.onload = function () { BRENT_OCC_IMG = img; resolve(true); };
        img.onerror = function () { resolve(false); };
        img.src = "brent_spar_1995_occupation.jpg";
      })
    : Promise.resolve(true);
  var MS = W / 1080;
  var EP_SNAP_SCALE = (window.EPISODE && window.EPISODE.snap_scale) ? Number(window.EPISODE.snap_scale) : (IS_S2_DOC ? 1.65 : 1.5);
  var SNAP_W = Math.round(W * EP_SNAP_SCALE), SNAP_H = Math.round(H * EP_SNAP_SCALE);
  var BASE_EFF = (W / SNAP_W) * (IS_S2_DOC ? 1.42 : 1.24);
  var ZOOM_COMP = Math.log2(1 / BASE_EFF);
  var snaps = [], snapMinZ = 0, curSnap = null, curEff = 1, curTx = 0, curTy = 0;
  var snapReady = false;
  window.__SNAP_INFO__ = "";

  function easeOutCubic(t) { var k = 1 - clamp(t, 0, 1); return 1 - k * k * k; }

  function kolaS2CamAt(type, p) {
    // 复刻 EP12 v4 地理呼吸感：科拉机位拉远至 z=6.80（[32.90, 69.10]），完整露出巴伦支海海岸线与科拉半岛轮廓，
    // SG-3 红点钉在半岛边缘左中区 (x≈600)，右侧深色磨砂剖面窗 (x=1010..1790) 绝不盖死红点；
    // 结尾双卡居中 [30.6086, 69.10] (z=6.80)；卡塔尔机位 [54.40, 25.60] 完整露出波斯湾与卡塔尔半岛。
    var KOLA_LEFT_ANCHOR = [32.9000, 69.1000];
    var S2_CAMS = {
      kola_s2_hook:           { c0: KOLA_LEFT_ANCHOR, c1: KOLA_LEFT_ANCHOR, z0: 6.80, z1: 6.80 },
      kola_s2_heat_squeeze:   { c0: KOLA_LEFT_ANCHOR, c1: KOLA_LEFT_ANCHOR, z0: 6.80, z1: 6.80 },
      kola_s2_geothermal:     { c0: KOLA_LEFT_ANCHOR, c1: [31.2000, 69.3200], z0: 6.80, z1: 7.45, settle: 0.82 },
      kola_s2_locate:         { c0: [35.2000, 67.1500], c1: KOLA_LEFT_ANCHOR, z0: 4.80, z1: 6.80, settle: 0.78 },
      kola_s2_spud_1970:      { c0: KOLA_LEFT_ANCHOR, c1: KOLA_LEFT_ANCHOR, z0: 6.80, z1: 6.80 },
      kola_s2_target_15k:     { c0: KOLA_LEFT_ANCHOR, c1: KOLA_LEFT_ANCHOR, z0: 6.80, z1: 6.80 },
      kola_s2_basalt_falsify: { c0: KOLA_LEFT_ANCHOR, c1: KOLA_LEFT_ANCHOR, z0: 6.80, z1: 6.80 },
      kola_s2_crust_third:    { c0: KOLA_LEFT_ANCHOR, c1: KOLA_LEFT_ANCHOR, z0: 6.80, z1: 6.80 },
      kola_s2_fossil_6km:     { c0: KOLA_LEFT_ANCHOR, c1: KOLA_LEFT_ANCHOR, z0: 6.80, z1: 6.80 },
      kola_s2_boiling_mud:    { c0: KOLA_LEFT_ANCHOR, c1: KOLA_LEFT_ANCHOR, z0: 6.80, z1: 6.80 },
      kola_s2_record_1979:    { c0: KOLA_LEFT_ANCHOR, c1: KOLA_LEFT_ANCHOR, z0: 6.80, z1: 6.80 },
      kola_s2_record_12262:   { c0: KOLA_LEFT_ANCHOR, c1: KOLA_LEFT_ANCHOR, z0: 6.80, z1: 6.80 },
      kola_s2_deep_fluid:     { c0: KOLA_LEFT_ANCHOR, c1: KOLA_LEFT_ANCHOR, z0: 6.80, z1: 6.80 },
      kola_s2_heat_180c:      { c0: KOLA_LEFT_ANCHOR, c1: KOLA_LEFT_ANCHOR, z0: 6.80, z1: 6.80 },
      kola_s2_germany_ktb:    { c0: [24.5000, 61.5000], c1: [21.5000, 58.2000], z0: 4.10, z1: 3.75, settle: 0.72 },
      kola_s2_gradient_home:  { c0: KOLA_LEFT_ANCHOR, c1: KOLA_LEFT_ANCHOR, z0: 6.80, z1: 6.80 },
      kola_s2_plastic_rock:   { c0: KOLA_LEFT_ANCHOR, c1: KOLA_LEFT_ANCHOR, z0: 6.80, z1: 6.80 },
      kola_s2_pipe_break:     { c0: KOLA_LEFT_ANCHOR, c1: KOLA_LEFT_ANCHOR, z0: 6.80, z1: 6.80 },
      kola_s2_gold_cyan:      { c0: KOLA_LEFT_ANCHOR, c1: KOLA_LEFT_ANCHOR, z0: 6.80, z1: 6.80 },
      kola_s2_qatar_compare:  { c0: [51.8000, 26.4000], c1: [54.4000, 25.6000], z0: 5.40, z1: 6.10, settle: 0.68 },
      kola_s2_three_barriers: { c0: KOLA_LEFT_ANCHOR, c1: KOLA_LEFT_ANCHOR, z0: 6.80, z1: 6.80 },
      kola_s2_closing_loop:   { c0: [30.6086, 69.1000], c1: [30.6086, 69.1000], z0: 6.80, z1: 6.80 }
    };
    var s = S2_CAMS[type] || S2_CAMS.kola_s2_hook;
    var k = s.settle ? ease(clamp(p / s.settle, 0, 1)) : clamp(p, 0, 1);
    return {
      center: [lerp(s.c0[0], s.c1[0], k), lerp(s.c0[1], s.c1[1], k)],
      zoom: lerp(s.z0, s.z1, k),
      pitch: 0,
      bearing: 0
    };
  }

  function aralCamAt(type, u) {
    // 统一推演链连续运镜（返工硬改1）：正射零俯仰(pitch=0,bearing=0)，前后镜(c0,z0)===(上镜c1,z1)无缝衔接，
    // 每镜至多一次恒定缓入缓出微幅推进/平移(|Δz|<=0.30)，彻底消除逐镜重置相机与反复放大缩小。
    // 全片 18 镜 17 个切点 100% 首尾咬合（每相邻两镜 prev.c1===next.c0 且 prev.z1===next.z0），
    // 彻底消除 0:24 / 0:58 / 1:36 / 1:43 / 1:57 五处机位断层闪烁；
    // 叙事推拉镜（2-2/2-3/4-2/4-3/5-1/5-3）丝滑提拉到位后停稳，静态展示镜完全锁定不晃。
    var ARAL_CAMS = {
      aral_ship_hook:           { c0: [60.10, 45.10], c1: [60.10, 45.10], z0: 6.48, z1: 6.48 },
      aral_recede_bill:         { c0: [60.10, 45.10], c1: [60.10, 45.10], z0: 6.48, z1: 6.48 },
      aral_north_tease:         { c0: [60.10, 45.10], c1: [60.10, 45.10], z0: 6.48, z1: 6.48 },
      aral_flyin_origin:        { c0: [60.10, 45.10], c1: [60.10, 45.10], z0: 6.48, z1: 6.48 },
      aral_river_divert:        { c0: [60.10, 45.10], c1: [62.10, 43.45], z0: 6.48, z1: 5.32, settle: 0.78 },
      aral_ledger_blindspot:    { c0: [62.10, 43.45], c1: [60.10, 45.10], z0: 5.32, z1: 6.48, settle: 0.55 },
      aral_split_1987:          { c0: [60.10, 45.10], c1: [60.10, 45.10], z0: 6.48, z1: 6.48 },
      aral_collapse_curve:      { c0: [60.10, 45.10], c1: [60.10, 45.10], z0: 6.48, z1: 6.48 },
      aral_dry_2014:            { c0: [60.10, 45.10], c1: [60.10, 45.10], z0: 6.48, z1: 6.48 },
      aral_paradox_question:    { c0: [60.10, 45.10], c1: [60.10, 45.10], z0: 6.48, z1: 6.48 },
      aral_salinity_spike:      { c0: [60.10, 45.10], c1: [60.10, 45.10], z0: 6.48, z1: 6.48 },
      aral_salt_dust:           { c0: [60.10, 45.10], c1: [59.60, 44.20], z0: 6.48, z1: 6.18, settle: 0.42 },
      aral_ship_graveyard:      { c0: [59.60, 44.20], c1: [60.10, 45.10], z0: 6.18, z1: 6.48, settle: 0.36 },
      aral_kokaral_dam:         { c0: [60.10, 45.10], c1: [60.62, 46.15], z0: 6.48, z1: 7.15, settle: 0.72 },
      aral_recovery_trio:       { c0: [60.62, 46.15], c1: [60.62, 46.15], z0: 7.15, z1: 7.15 },
      aral_north_south_verdict: { c0: [60.62, 46.15], c1: [60.10, 45.10], z0: 7.15, z1: 6.48, settle: 0.52 },
      aral_plan_stamp:          { c0: [60.10, 45.10], c1: [60.10, 45.10], z0: 6.48, z1: 6.48 },
      aral_choice:              { c0: [60.10, 45.10], c1: [60.10, 45.10], z0: 6.48, z1: 6.48 }
    };
    var s = ARAL_CAMS[type] || ARAL_CAMS.aral_flyin_origin;
    var k = s.settle ? ease(clamp(u / s.settle, 0, 1)) : u;
    return {
      center: [lerp(s.c0[0], s.c1[0], k), lerp(s.c0[1], s.c1[1], k)],
      zoom: lerp(s.z0, s.z1, k),
      pitch: 0,
      bearing: 0
    };
  }

  function moholeS2CamAt(type, p) {
    // S02E02 莫霍计划 · 第二季四动作连续运镜：正射真北(pitch=0,bearing=0)，C∞单调缓动，零死帧零反复缩放；
    // Esri World Imagery 在太平洋深海区 z>=9.5 会切暗海瓦片，故洋面近景统一锚定 z=6.2~8.4 明亮海底地形/海岛同框段，
    // 并将船位放于瓜达卢佩岛东侧开阔洋面（不压在岛屿陆地上）。
    var MH_CAMS = {
      mohole_s2_hook:           { c0: [-117.60, 29.05], c1: [-117.35, 28.95], z0: 7.75, z1: 7.45 }, // 镜1 正俯视特写（瓜达卢佩岛+顺滑太平洋洋面+下加利福尼亚海岸）
      mohole_s2_target_crust:   { c0: [-117.35, 28.95], c1: [-117.55, 28.98], z0: 7.45, z1: 7.80 }, // 镜2 推近看细节
      mohole_s2_crust_compare:  { c0: [-116.80, 29.40], c1: [-116.10, 29.10], z0: 6.90, z1: 6.25 }, // 镜3 拉远交代（左太平洋/右下加利福尼亚陆海交界）
      mohole_s2_moho_1909:      { c0: [-117.45, 29.25], c1: [-117.60, 28.65], z0: 7.75, z1: 7.45 }, // 镜4 沿路线平移跟随
      mohole_s2_nsf_1957:       { c0: [-92.00, 36.20],  c1: [-102.50, 33.40], z0: 3.35, z1: 3.65 }, // 镜5 跨北美飞线（华盛顿 NSF → 瓜达卢佩外海）
      mohole_s2_guadalupe_1961: { c0: [-117.30, 31.60], c1: [-117.65, 29.02], z0: 6.40, z1: 7.55 }, // 镜6 沿路线平移跟随（圣地亚哥→瓜达卢佩外海）
      mohole_s2_dynamic_pos:    { c0: [-117.62, 29.06], c1: [-117.48, 28.96], z0: 7.55, z1: 7.85 }, // 镜7 推近看细节（无锚动力定位）
      mohole_s2_pipe_bend:      { c0: [-117.52, 29.02], c1: [-117.38, 28.94], z0: 7.55, z1: 7.45 }, // 镜11 侧视钻杆S形弯曲剖面（不复用俯视图）
      mohole_s2_core_183m:      { c0: [-117.55, 29.04], c1: [-117.30, 28.92], z0: 7.85, z1: 7.45 }, // 镜8 正俯视特写（CUSS I 实拍+183m落锤）
      mohole_s2_jfk_150w:       { c0: [-117.30, 28.92], c1: [-116.70, 28.75], z0: 7.45, z1: 6.85 }, // 镜9 拉远交代（183m vs 莫霍面反差）
      mohole_s2_barrier_rock:   { c0: [-117.20, 29.05], c1: [-117.60, 28.95], z0: 7.45, z1: 7.80 }, // 镜10 推近看细节（海水+硬岩阻挡层）
      mohole_s2_maui_1965:      { c0: [-138.00, 25.40], c1: [-155.90, 21.80], z0: 4.15, z1: 5.75 }, // 镜11 沿路线平移跟随（跨太平洋→夏威夷毛伊以北）
      mohole_s2_budget_surge:   { c0: [-155.90, 21.80], c1: [-156.10, 21.55], z0: 5.75, z1: 6.30 }, // 镜12 推近看细节（毛伊岛以北·预算失控）
      mohole_s2_cancel_1966:    { c0: [-156.10, 21.55], c1: [-156.25, 22.05], z0: 6.30, z1: 5.80 }, // 镜13 拉远交代（保持毛伊岛以北地理一致，不跳回下加利福尼亚）
      mohole_s2_tech_handoff:   { c0: [-117.55, 29.00], c1: [-115.20, 27.10], z0: 7.65, z1: 6.75 }, // 镜14 沿路线平移跟随（技术转交DSDP）
      mohole_s2_glomar_1968:    { c0: [-78.00, 22.00],  c1: [-48.00, 18.00],  z0: 2.75, z1: 2.15 }, // 镜15 拉远交代（全球大洋钻芯）
      mohole_s2_today_stakes:   { c0: [-116.90, 29.15], c1: [-117.55, 28.98], z0: 7.35, z1: 8.10 }, // 镜16 推近看细节（地震/资源/能源）
      mohole_s2_unbroken_moho:  { c0: [-117.60, 29.05], c1: [-117.40, 28.95], z0: 7.90, z1: 8.30 }, // 镜17 正俯视特写（至今没人钻穿）
      mohole_s2_closing_loop:   { c0: [-117.40, 28.95], c1: [-116.85, 28.88], z0: 7.95, z1: 7.10 }  // 镜18 拉远交代（闭环站队帧）
    };
    var s = MH_CAMS[type] || MH_CAMS.mohole_s2_hook;
    var t01 = clamp(p, 0, 1);
    var u = 0.68 * easeOutCubic(t01) + 0.32 * t01;
    return {
      center: [lerp(s.c0[0], s.c1[0], u), lerp(s.c0[1], s.c1[1], u)],
      zoom: lerp(s.z0, s.z1, u),
      pitch: 0,
      bearing: 0
    };
  }

  function dsdpS2CamAt(type, p) {
    // S02E03 深海钻探 · 第二季四动作正射真北运镜（Esri 明亮海底地形/陆海同框段 z=2.0~6.2，杜绝深海暗瓦片）
    var CAMS = {
      dsdp_s2_hook:           { c0: [-15.5, -24.0], c1: [-14.0, -25.5], z0: 3.10, z1: 2.85 }, // 镜1 正俯视特写（南大西洋两岸+洋中脊）
      dsdp_s2_wegener_1912:   { c0: [-14.0, -25.5], c1: [-14.5, -20.0], z0: 2.85, z1: 2.35 }, // 镜2 拉远交代（南美东岸与非洲西岸拼图）
      dsdp_s2_no_mechanism:   { c0: [-14.5, -20.0], c1: [-14.0, -24.0], z0: 2.45, z1: 3.35 }, // 镜3 推近看细节（两岸之间大洋）
      dsdp_s2_mag_stripes:    { c0: [-13.8, -16.0], c1: [-14.2, -31.0], z0: 3.65, z1: 3.85 }, // 镜4 沿路线平移跟随（沿洋中脊平移）
      dsdp_s2_ridge_1963:     { c0: [-14.2, -28.0], c1: [-14.0, -29.5], z0: 4.10, z1: 4.35 }, // 镜5 正俯视特写（洋中脊新地壳诞生）
      dsdp_s2_predict_chain:  { c0: [-14.0, -29.5], c1: [-16.0, -28.0], z0: 3.55, z1: 2.65 }, // 镜6 拉远交代（南大西洋预测待钻点位）
      dsdp_s2_leg3_1968:      { c0: [-19.5, -14.0], c1: [-24.0, -27.5], z0: 3.35, z1: 3.15 }, // 镜7 沿路线平移跟随（达喀尔→里约横穿洋中脊）
      dsdp_s2_core_fossil:    { c0: [-14.5, -28.5], c1: [-14.0, -29.2], z0: 3.65, z1: 4.15 }, // 镜8 推近看细节（真实岩芯+化石定年龄）
      dsdp_s2_symmetry_match: { c0: [-14.0, -29.2], c1: [-15.5, -28.0], z0: 3.60, z1: 2.85 }, // 镜9 拉远交代（左右对称青转金）
      dsdp_s2_age_200ma:      { c0: [-18.0, -10.0], c1: [-10.0,   4.0], z0: 2.15, z1: 1.85 }, // 镜10 拉远交代（全球大洋年龄≤2亿年）
      dsdp_s2_spread_quakes:  { c0: [-22.0, -12.0], c1: [-14.0,  -4.0], z0: 2.65, z1: 2.35 }, // 镜11 沿路线平移跟随（大西洋变宽+推挤带）
      dsdp_s2_dsdp_ledger:    { c0: [-12.0,   8.0], c1: [  6.0,   4.0], z0: 1.95, z1: 1.78 }, // 镜12 拉远交代（全球624站位）
      dsdp_s2_scs_1998:       { c0: [106.0,  16.0], c1: [115.2,  16.8], z0: 4.15, z1: 5.15 }, // 镜13 沿路线平移跟随（决心号进南海）
      dsdp_s2_climate_layers: { c0: [115.2,  16.8], c1: [115.6,  17.2], z0: 5.15, z1: 5.55 }, // 镜14 正俯视特写（南海沉积层气候账本）
      dsdp_s2_reentry_5980:   { c0: [115.4,  14.2], c1: [115.8,  13.8], z0: 5.55, z1: 5.95 }, // 镜15 推近看细节（5980m深水重返原孔，开阔南海海域）
      dsdp_s2_retire_2024:    { c0: [-18.0, -18.0], c1: [-28.0,  10.0], z0: 2.75, z1: 2.20 }, // 镜16 拉远交代（2024退役+7200万/年）
      dsdp_s2_total_400km:    { c0: [-16.0,   5.0], c1: [ -4.0,   2.0], z0: 2.05, z1: 1.80 }, // 镜17 拉远交代（400+公里岩芯 vs 遥测）
      dsdp_s2_closing_loop:   { c0: [-14.5, -26.5], c1: [-15.2, -24.0], z0: 3.10, z1: 2.60 }  // 镜18 拉远交代（南大西洋横剖面闭环帧）
    };
    var s = CAMS[type] || CAMS.dsdp_s2_hook;
    var t01 = clamp(p, 0, 1);
    var u = 0.68 * easeOutCubic(t01) + 0.32 * t01;
    return { center: [lerp(s.c0[0], s.c1[0], u), lerp(s.c0[1], s.c1[1], u)], zoom: lerp(s.z0, s.z1, u), pitch: 0, bearing: 0 };
  }

  function chunnelS2CamAt(type, p) {
    // S02E04 英吉利海峡隧道 · 第二季四动作正射真北运镜（多佛海峡亮绿陆海同框 z=6.2~11.2，左英→右法统一）
    var CAMS = {
      chunnel_s2_hook:           { c0: [1.46, 51.02], c1: [1.50, 51.01], z0: 10.15, z1: 9.75 }, // 镜1 正俯视特写（多佛海峡占满横屏）
      chunnel_s2_uk_to_fr:       { c0: [1.50, 51.01], c1: [1.52, 51.00], z0: 9.75,  z1: 8.95 }, // 镜2 拉远交代（英国→法国两岸全景）
      chunnel_s2_1802_dream:     { c0: [1.52, 51.00], c1: [1.66, 50.96], z0: 9.10,  z1: 9.85 }, // 镜3 推近看细节（法国加来+人工岛）
      chunnel_s2_security_block: { c0: [1.66, 50.96], c1: [1.48, 51.02], z0: 9.65,  z1: 8.85 }, // 镜4 拉远交代（两岸对峙国家安全阻断）
      chunnel_s2_chalk_marl:     { c0: [1.48, 51.02], c1: [1.44, 51.04], z0: 9.20,  z1: 10.10 }, // 镜5 推近看细节（海底白垩泥灰岩带）
      chunnel_s2_tightrope:      { c0: [1.28, 51.08], c1: [1.56, 51.00], z0: 10.15, z1: 10.05 }, // 镜6 沿路线平移跟随（贴窄岩带走钢丝）
      chunnel_s2_tbm_1988:       { c0: [1.14, 51.10], c1: [1.34, 51.06], z0: 9.60,  z1: 10.15 }, // 镜7 推近看细节（英国端11台盾构机列阵）
      chunnel_s2_three_tunnels:  { c0: [1.38, 51.04], c1: [1.50, 51.01], z0: 10.05, z1: 9.30 }, // 镜8 拉远交代（三条平行隧道）
      chunnel_s2_two_methods:    { c0: [1.72, 50.94], c1: [1.26, 51.08], z0: 9.60,  z1: 9.45 }, // 镜9 沿路线平移跟随（法密封加压→英敞开）
      chunnel_s2_service_379:    { c0: [1.22, 51.08], c1: [1.58, 50.99], z0: 9.65,  z1: 9.55 }, // 镜10 沿路线平移跟随（37.9公里海底段）
      chunnel_s2_laser_gyro:     { c0: [1.50, 51.01], c1: [1.55, 50.99], z0: 9.85,  z1: 10.55 }, // 镜11 推近看细节（卫星+激光陀螺纠偏）
      chunnel_s2_probe_358mm:    { c0: [1.56, 50.99], c1: [1.58, 50.98], z0: 10.55, z1: 10.85 }, // 镜12 正俯视特写（探孔横差358mm）
      chunnel_s2_breakthrough:   { c0: [1.58, 50.98], c1: [1.56, 50.99], z0: 10.85, z1: 10.20 }, // 镜13 推近看细节（1990.12.1贯通青转金）
      chunnel_s2_asymmetric:     { c0: [1.56, 50.99], c1: [1.48, 51.01], z0: 10.00, z1: 9.05 }, // 镜14 拉远交代（相遇点偏法国侧22.3/15.6）
      chunnel_s2_eurostar_1994:  { c0: [0.35, 51.28], c1: [2.10, 49.45], z0: 7.45,  z1: 6.45 }, // 镜15 沿路线平移跟随（伦敦—巴黎高铁）
      chunnel_s2_cost_bill:      { c0: [1.52, 51.00], c1: [1.48, 51.01], z0: 9.55,  z1: 8.90 }, // 镜16 拉远交代（46.5亿英镑·超支约八成）
      chunnel_s2_200yr_arc:      { c0: [1.48, 51.01], c1: [1.50, 51.00], z0: 9.35,  z1: 8.85 }, // 镜17 拉远交代（1802马车梦vs现代金线）
      chunnel_s2_closing_loop:   { c0: [1.50, 51.00], c1: [1.48, 51.02], z0: 9.35,  z1: 8.80 }  // 镜18 拉远交代（多佛海峡全景闭环帧）
    };
    var s = CAMS[type] || CAMS.chunnel_s2_hook;
    var t01 = clamp(p, 0, 1);
    var u = 0.68 * easeOutCubic(t01) + 0.32 * t01;
    return { center: [lerp(s.c0[0], s.c1[0], u), lerp(s.c0[1], s.c1[1], u)], zoom: lerp(s.z0, s.z1, u), pitch: 0, bearing: 0 };
  }

  function seikanS2CamAt(type, p) {
    // S02E05 青函隧道 · 第二季四动作正射真北运镜（津轻海峡 Esri 明亮 z=7.3~8.6 陆海同框段，避免 z>=10 暗海瓦片；全期南→北）
    var CAMS = {
      seikan_s2_hook:            { c0: [140.42, 41.34], c1: [140.45, 41.36], z0: 8.35, z1: 7.95 }, // 镜1 正俯视特写（津轻海峡）
      seikan_s2_overview_5385:   { c0: [140.45, 41.36], c1: [140.48, 41.37], z0: 7.95, z1: 7.45 }, // 镜2 拉远交代（53.85km全线）
      seikan_s2_plane_steal:     { c0: [140.48, 41.28], c1: [140.44, 41.40], z0: 7.65, z1: 7.95 }, // 镜3 沿路线平移跟随（飞机掠过/沉入工作面）
      seikan_s2_ferry_4h:        { c0: [140.58, 41.28], c1: [140.58, 41.35], z0: 7.85, z1: 7.45 }, // 镜4 拉远交代（青森—函馆渡轮4小时）
      seikan_s2_toyamaru_1954:   { c0: [140.66, 41.68], c1: [140.70, 41.76], z0: 8.15, z1: 8.55 }, // 镜5 推近看细节（函馆湾洞爷丸+台风）
      seikan_s2_shaft_1964:      { c0: [140.42, 41.35], c1: [140.34, 41.44], z0: 8.05, z1: 8.45 }, // 镜6 沿路线平移跟随（北海道吉冈侧斜坑）
      seikan_s2_undersea_233:    { c0: [140.42, 41.34], c1: [140.44, 41.36], z0: 8.20, z1: 8.45 }, // 镜7 正俯视特写（23.3km海底剖面）
      seikan_s2_pilot_grout:     { c0: [140.40, 41.28], c1: [140.34, 41.40], z0: 8.25, z1: 8.50 }, // 镜8 沿路线平移跟随（小导坑探路+注浆）
      seikan_s2_fault_pressure:  { c0: [140.40, 41.34], c1: [140.38, 41.36], z0: 8.35, z1: 8.60 }, // 镜9 正俯视特写（断裂带水压）
      seikan_s2_flood_1976:      { c0: [140.34, 41.38], c1: [140.30, 41.43], z0: 8.25, z1: 8.55 }, // 镜10 推近看细节（1976大涌水）
      seikan_s2_memorial_34:     { c0: [140.38, 41.24], c1: [140.35, 41.26], z0: 8.30, z1: 8.65 }, // 镜11 推近看细节（龙飞崎34名殉职工人）
      seikan_s2_open_1988:       { c0: [140.44, 41.35], c1: [140.48, 41.38], z0: 8.05, z1: 7.50 }, // 镜12 拉远交代（贯通转金+9000亿）
      seikan_s2_peak_1978:       { c0: [140.55, 41.26], c1: [140.62, 41.44], z0: 7.75, z1: 7.40 }, // 镜13 沿路线平移跟随（1978客流见顶）
      seikan_s2_tokyo_sapporo:   { c0: [140.50, 39.20], c1: [140.60, 39.55], z0: 5.35, z1: 5.05 }, // 镜14 拉远交代（东京—札幌8h vs 1h45m）
      seikan_s2_shinkansen_2016: { c0: [140.46, 41.36], c1: [140.42, 41.48], z0: 7.80, z1: 8.30 }, // 镜15 推近看细节（2016新干线进隧道）
      seikan_s2_freight_50:      { c0: [140.42, 41.28], c1: [140.36, 41.42], z0: 8.15, z1: 8.40 }, // 镜16 沿路线平移跟随（共线限速+50列货车）
      seikan_s2_ledger_bill:     { c0: [140.48, 41.36], c1: [140.52, 41.38], z0: 7.85, z1: 7.45 }, // 镜17 拉远交代（账单落锤三线同框）
      seikan_s2_closing_loop:    { c0: [140.50, 41.36], c1: [140.52, 41.38], z0: 7.75, z1: 7.35 }  // 镜18 拉远交代（津轻海峡闭环站队帧）
    };
    var s = CAMS[type] || CAMS.seikan_s2_hook;
    var t01 = clamp(p, 0, 1);
    var u = 0.68 * easeOutCubic(t01) + 0.32 * t01;
    return { center: [lerp(s.c0[0], s.c1[0], u), lerp(s.c0[1], s.c1[1], u)], zoom: lerp(s.z0, s.z1, u), pitch: 0, bearing: 0 };
  }

  function aquaS2CamAt(type, p) {
    // S02E06 东京湾跨海公路 · 第二季四动作正射真北运镜（Esri 明亮东京湾段 z=9.1~11.1，实测 luma 42~49，严格避开 z>=12 暗海瓦片；西→东左→右）
    var CAMS = {
      aqua_s2_hook_island:    { c0: [139.874, 35.464], c1: [139.872, 35.466], z0: 11.05, z1: 10.75 }, // 镜1 正俯视特写（海萤人工岛）
      aqua_s2_hook_split:     { c0: [139.872, 35.466], c1: [139.862, 35.474], z0: 10.75, z1: 10.35 }, // 镜2 正俯视特写（桥金线与隧道青线两端分开）
      aqua_s2_overview_151:   { c0: [139.862, 35.474], c1: [139.865, 35.485], z0: 10.35, z1: 9.65 },  // 镜3 拉远交代（川崎↔木更津15.1km）
      aqua_s2_shortcut_80km:  { c0: [139.890, 35.535], c1: [139.920, 35.545], z0: 9.45,  z1: 9.15 },  // 镜4 沿路线平移跟随（绕湾灰线vs跨海直线）
      aqua_s2_ship_channel:   { c0: [139.830, 35.490], c1: [139.825, 35.480], z0: 10.25, z1: 10.65 }, // 镜5 推近看细节（西半边大船航道挡桥）
      aqua_s2_haneda_split:   { c0: [139.825, 35.500], c1: [139.855, 35.485], z0: 10.35, z1: 9.85 },  // 镜6 拉远交代（羽田航线+西隧东桥定型）
      aqua_s2_depth_60m:      { c0: [139.835, 35.490], c1: [139.840, 35.488], z0: 10.50, z1: 10.75 }, // 镜7 推近看细节（海面下60米剖面）
      aqua_s2_tbm_1414:       { c0: [139.820, 35.502], c1: [139.835, 35.492], z0: 10.60, z1: 10.85 }, // 镜8 推近看细节（八台盾构14.14米3200吨）
      aqua_s2_dual_dig:       { c0: [139.815, 35.504], c1: [139.852, 35.478], z0: 10.55, z1: 10.65 }, // 镜9 沿路线平移跟随（岸边与人工岛对挖接头）
      aqua_s2_slurry_press:   { c0: [139.842, 35.486], c1: [139.848, 35.482], z0: 10.70, z1: 10.95 }, // 镜10 推近看细节（刀盘前泥浆顶压软泥海水）
      aqua_s2_kaze_tower:     { c0: [139.839, 35.489], c1: [139.842, 35.487], z0: 10.60, z1: 10.95 }, // 镜11 推近看细节（风之塔换气）
      aqua_s2_umihotaru_650:  { c0: [139.865, 35.470], c1: [139.876, 35.463], z0: 10.65, z1: 10.95 }, // 镜12 沿路线平移跟随（登上海萤+航拍实拍一插）
      aqua_s2_bridge_44:      { c0: [139.878, 35.462], c1: [139.908, 35.444], z0: 10.65, z1: 10.75 }, // 镜13 沿路线平移跟随（4.4公里大桥展开）
      aqua_s2_kisarazu_end:   { c0: [139.905, 35.446], c1: [139.865, 35.476], z0: 10.45, z1: 9.75 },  // 镜14 拉远交代（接上木更津+全线雏形）
      aqua_s2_cost_144t:      { c0: [139.874, 35.470], c1: [139.895, 35.510], z0: 9.85,  z1: 9.35 },  // 镜15 推近看细节（1.44万亿+5050日元绕路）
      aqua_s2_toll_800:       { c0: [139.865, 35.470], c1: [139.895, 35.452], z0: 10.35, z1: 10.55 }, // 镜16 沿路线平移跟随（800日元后周末堵）
      aqua_s2_handshake_bill: { c0: [139.872, 35.472], c1: [139.868, 35.478], z0: 10.10, z1: 9.65 },  // 镜17 拉远交代（账单落锤）
      aqua_s2_closing_loop:   { c0: [139.870, 35.478], c1: [139.874, 35.484], z0: 9.75,  z1: 9.45 }   // 镜18 拉远交代（东京湾闭环站队帧）
    };
    var s = CAMS[type] || CAMS.aqua_s2_hook_island;
    var t01 = clamp(p, 0, 1);
    var u = 0.68 * easeOutCubic(t01) + 0.32 * t01;
    return { center: [lerp(s.c0[0], s.c1[0], u), lerp(s.c0[1], s.c1[1], u)], zoom: lerp(s.z0, s.z1, u), pitch: 0, bearing: 0 };
  }

  function tgdS2CamAt(type, p) {
    // S02E07 三峡大坝 · 第二季四动作正射真北运镜（湖北宜昌三斗坪长江内陆高清卫星段 z=9.4~14.2，下游右→上游左全期统一）
    var CAMS = {
      tgd_s2_hook:          { c0: [111.008, 30.824], c1: [111.005, 30.825], z0: 14.05, z1: 13.70 }, // 镜1 正俯视特写（坝墙占满横屏+下游船就位）
      tgd_s2_no_ramp:       { c0: [111.005, 30.825], c1: [111.004, 30.824], z0: 13.70, z1: 14.20 }, // 镜2 推近看细节（无坡道约束）
      tgd_s2_sandouping:    { c0: [111.015, 30.820], c1: [111.060, 30.800], z0: 12.60, z1: 10.65 }, // 镜3 拉远交代（三斗坪+西陵峡+宜昌锚点）
      tgd_s2_elevation_185: { c0: [111.005, 30.824], c1: [111.003, 30.823], z0: 13.30, z1: 13.85 }, // 镜4 推近看细节（185高程/181坝高/113落差剖面）
      tgd_s2_lock_step1:    { c0: [111.024, 30.835], c1: [111.016, 30.838], z0: 13.95, z1: 14.20 }, // 镜5 沿路线平移跟随（第一级闸室充水）
      tgd_s2_five_locks:    { c0: [111.020, 30.837], c1: [111.006, 30.841], z0: 13.55, z1: 13.45 }, // 镜6 沿路线平移跟随（五级船闸逐级爬升）
      tgd_s2_shiplift:      { c0: [111.014, 30.829], c1: [111.009, 30.831], z0: 13.85, z1: 14.25 }, // 镜7 推近看细节（升船机实拍一插）
      tgd_s2_lift_vs_lock:  { c0: [111.012, 30.835], c1: [111.014, 30.835], z0: 13.65, z1: 13.10 }, // 镜8 拉远交代（升船机vs五级船闸同框对比）
      tgd_s2_flood_cap:     { c0: [110.970, 30.835], c1: [110.890, 30.855], z0: 11.45, z1: 10.25 }, // 镜9 拉远交代（上游水库防洪库容221.5亿）
      tgd_s2_drawdown_145:  { c0: [110.945, 30.838], c1: [110.985, 30.828], z0: 11.70, z1: 11.95 }, // 镜10 沿路线平移跟随（汛前145米腾空拦洪）
      tgd_s2_power_2250:    { c0: [111.005, 30.823], c1: [111.003, 30.822], z0: 13.60, z1: 14.05 }, // 镜11 推近看细节（防洪发电抢水位+2250万千瓦）
      tgd_s2_2003_impound:  { c0: [110.995, 30.828], c1: [110.940, 30.840], z0: 12.20, z1: 11.15 }, // 镜12 拉远交代（2003蓄水通航发电）
      tgd_s2_2009_finish:   { c0: [110.960, 30.834], c1: [111.002, 30.826], z0: 11.55, z1: 12.25 }, // 镜13 拉远交代（2006主体完工+2009三期收尾）
      tgd_s2_cost_2078:     { c0: [111.006, 30.825], c1: [111.003, 30.824], z0: 13.15, z1: 13.65 }, // 镜14 推近看细节（审计决算2078.73亿）
      tgd_s2_relocate_129:  { c0: [110.920, 30.850], c1: [110.820, 30.875], z0: 10.65, z1: 9.75 },  // 镜15 拉远交代（库区两岸搬迁建房129.64万）
      tgd_s2_ship_exit:     { c0: [111.008, 30.841], c1: [110.988, 30.846], z0: 13.45, z1: 13.25 }, // 镜16 沿路线平移跟随（船出第五级进上游水库）
      tgd_s2_three_ledgers: { c0: [111.006, 30.832], c1: [111.010, 30.832], z0: 12.95, z1: 12.35 }, // 镜17 拉远交代（三本账没有哪一栏是零）
      tgd_s2_closing_loop:  { c0: [111.010, 30.832], c1: [111.008, 30.832], z0: 12.55, z1: 12.20 }  // 镜18 拉远交代（全程闭环+中立站队帧）
    };
    var s = CAMS[type] || CAMS.tgd_s2_hook;
    var t01 = clamp(p, 0, 1);
    var u = 0.68 * easeOutCubic(t01) + 0.32 * t01;
    return { center: [lerp(s.c0[0], s.c1[0], u), lerp(s.c0[1], s.c1[1], u)], zoom: lerp(s.z0, s.z1, u), pitch: 0, bearing: 0 };
  }

  function itaipuS2CamAt(type, p) {
    // S02E08 伊泰普大坝 · 第二季四动作正射真北运镜（巴西/巴拉圭边境巴拉那河高清卫星段 z=8.1~13.8，北上游→南下游）
    var CAMS = {
      itaipu_s2_hook:          { c0: [-54.589, -25.408], c1: [-54.589, -25.408], z0: 13.55, z1: 13.15 }, // 镜1 正俯视特写（坝墙横跨河道占满横屏）
      itaipu_s2_two_nations:   { c0: [-54.589, -25.408], c1: [-54.590, -25.412], z0: 13.05, z1: 11.75 }, // 镜2 拉远交代（左巴拉圭/右巴西国境线压河中）
      itaipu_s2_follow_water:  { c0: [-54.572, -25.310], c1: [-54.589, -25.415], z0: 11.45, z1: 11.85 }, // 镜3 沿路线平移跟随（上游水库→坝身）
      itaipu_s2_iguazu_anchor: { c0: [-54.590, -25.460], c1: [-54.575, -25.515], z0: 11.35, z1: 10.65 }, // 镜4 拉远交代（伊瓜苏河汇口参照锚点）
      itaipu_s2_length_7919:   { c0: [-54.610, -25.412], c1: [-54.572, -25.403], z0: 12.75, z1: 12.60 }, // 镜5 沿路线平移跟随（沿7919米坝顶横移）
      itaipu_s2_height_196:    { c0: [-54.591, -25.409], c1: [-54.588, -25.407], z0: 13.20, z1: 13.70 }, // 镜6 推近看细节（196米坝高+水库与混凝土小字）
      itaipu_s2_turbines_20:   { c0: [-54.589, -25.408], c1: [-54.589, -25.409], z0: 13.55, z1: 13.90 }, // 镜7 正俯视特写（厂房20台机组1400万千瓦）
      itaipu_s2_1984_largest:  { c0: [-54.589, -25.408], c1: [-54.589, -25.408], z0: 13.25, z1: 12.35 }, // 镜8 拉远交代（1984首台发电全景）
      itaipu_s2_treaty_1973:   { c0: [-54.589, -25.408], c1: [-54.589, -25.409], z0: 12.85, z1: 12.50 }, // 镜9 正俯视特写（1973条约一人一半金线分叉）
      itaipu_s2_surplus_lock:  { c0: [-54.615, -25.425], c1: [-54.565, -25.425], z0: 11.65, z1: 11.45 }, // 镜10 沿路线平移跟随（巴拉圭余电折回巴西）
      itaipu_s2_freq_50_60:    { c0: [-54.589, -25.408], c1: [-54.589, -25.408], z0: 13.30, z1: 13.75 }, // 镜11 推近看细节（50Hz vs 60Hz两队机组）
      itaipu_s2_two_grids:     { c0: [-54.592, -25.412], c1: [-54.585, -25.435], z0: 11.85, z1: 11.15 }, // 镜12 沿路线平移跟随（同一厂房两种电各走一岸）
      itaipu_s2_guaira_loc:    { c0: [-54.440, -24.720], c1: [-54.265, -24.100], z0: 9.25,  z1: 10.35 }, // 镜13 拉远交代（沿水库北上至淹没瓜伊拉瀑布）
      itaipu_s2_guaira_1982:   { c0: [-54.260, -24.085], c1: [-54.252, -24.072], z0: 10.65, z1: 11.35 }, // 镜14 推近看细节（瓜伊拉瀑布档案实拍→平静湖面）
      itaipu_s2_tariff_bill:   { c0: [-54.605, -25.445], c1: [-54.575, -25.480], z0: 11.35, z1: 10.85 }, // 镜15 沿路线平移跟随（送电金线入两岸城镇电费账）
      itaipu_s2_price_dispute: { c0: [-54.590, -25.435], c1: [-54.590, -25.450], z0: 11.15, z1: 10.55 }, // 镜16 拉远交代（余电价格吵了几十年）
      itaipu_s2_full_loop:     { c0: [-54.520, -25.050], c1: [-54.460, -24.820], z0: 8.65,  z1: 8.15 },  // 镜17 拉远交代（水库+瓜伊拉+大坝+两国电网全景）
      itaipu_s2_closing_loop:  { c0: [-54.589, -25.418], c1: [-54.589, -25.424], z0: 11.85, z1: 11.55 }  // 镜18 正俯视特写（闭环定格站队帧）
    };
    var s = CAMS[type] || CAMS.itaipu_s2_hook;
    var t01 = clamp(p, 0, 1);
    var u = 0.68 * easeOutCubic(t01) + 0.32 * t01;
    return { center: [lerp(s.c0[0], s.c1[0], u), lerp(s.c0[1], s.c1[1], u)], zoom: lerp(s.z0, s.z1, u), pitch: 0, bearing: 0 };
  }

  function aswanS2CamAt(type, p) {
    // S02E09 阿斯旺高坝 · 第二季四动作正射真北运镜（埃及阿斯旺尼罗河谷与纳赛尔湖高清卫星段 z=5.3~13.8，全期南→北下→上统一）
    var CAMS = {
      aswan_s2_hook:               { c0: [32.878, 23.971], c1: [32.878, 23.972], z0: 13.75, z1: 13.45 }, // 镜1 正俯视特写（高坝占满横屏）
      aswan_s2_silt_stop:          { c0: [32.878, 23.968], c1: [32.878, 23.970], z0: 13.45, z1: 13.85 }, // 镜2 推近看细节（泥沙抵坝沉底）
      aswan_s2_ancient_flood:      { c0: [32.885, 24.300], c1: [32.680, 25.450], z0: 8.60,  z1: 8.40 },  // 镜3 沿路线平移跟随（尼罗河谷南→北泛滥肥田）
      aswan_s2_flood_gamble:       { c0: [32.650, 25.550], c1: [32.450, 25.750], z0: 8.95,  z1: 8.15 },  // 镜4 拉远交代（泛滥平原两态对比）
      aswan_s2_suez_1956:          { c0: [32.650, 25.800], c1: [32.350, 29.850], z0: 6.20,  z1: 6.45 },  // 镜5 沿路线平移跟随（阿斯旺北上至苏伊士运河）
      aswan_s2_soviet_1960:        { c0: [32.888, 24.020], c1: [32.880, 23.978], z0: 11.45, z1: 12.65 }, // 镜6 推近看细节（阿斯旺城锚定推近坝址）
      aswan_s2_embankment_980:     { c0: [32.878, 23.971], c1: [32.878, 23.971], z0: 13.65, z1: 13.95 }, // 镜7 正俯视特写（坝底宽980米岩石黏土巨堤）
      aswan_s2_diversion_1964:     { c0: [32.874, 23.952], c1: [32.882, 23.978], z0: 13.20, z1: 13.45 }, // 镜8 沿路线平移跟随（1964改道蓄水·金青分叉）
      aswan_s2_nasser_500km:       { c0: [32.550, 23.400], c1: [32.000, 22.700], z0: 7.45,  z1: 6.55 },  // 镜9 拉远交代（纳赛尔湖伸进苏丹约500公里）
      aswan_s2_power_100b:         { c0: [32.884, 23.972], c1: [32.886, 23.973], z0: 13.60, z1: 14.05 }, // 镜10 推近看细节（东岸电站12台机组）
      aswan_s2_lights_grid:        { c0: [32.890, 24.150], c1: [32.520, 26.200], z0: 8.10,  z1: 7.45 },  // 镜11 沿路线平移跟随（北上送电点亮沿岸城镇）
      aswan_s2_irrigation_drought: { c0: [32.720, 24.700], c1: [32.200, 26.050], z0: 7.65,  z1: 6.95 },  // 镜12 拉远交代（湖水保灌绿带展开）
      aswan_s2_silt_delta:         { c0: [31.500, 29.850], c1: [31.150, 31.050], z0: 7.35,  z1: 7.75 },  // 镜13 沿路线平移跟随（开罗→三角洲海岸侵蚀）
      aswan_s2_evaporation:        { c0: [32.520, 23.250], c1: [32.420, 23.100], z0: 8.35,  z1: 8.05 },  // 镜14 正俯视特写（沙漠湖面年蒸发）
      aswan_s2_nubia_relocate:     { c0: [32.420, 23.150], c1: [32.150, 22.850], z0: 7.20,  z1: 6.60 },  // 镜15 拉远交代（努比亚村庄淹没与搬迁）
      aswan_s2_abu_simbel:         { c0: [31.650, 22.345], c1: [31.626, 22.337], z0: 11.40, z1: 12.60 }, // 镜16 推近看细节（阿布辛贝神庙搬迁实拍）
      aswan_s2_ledger_bill:        { c0: [32.100, 25.800], c1: [31.900, 26.500], z0: 5.75,  z1: 5.45 },  // 镜17 拉远交代（全尼罗河路线一次看全）
      aswan_s2_closing_loop:       { c0: [32.878, 23.972], c1: [32.876, 23.975], z0: 12.35, z1: 11.85 }  // 镜18 拉远交代（高坝+纳赛尔湖+金青闭环站队帧）
    };
    var s = CAMS[type] || CAMS.aswan_s2_hook;
    var t01 = clamp(p, 0, 1);
    var u = 0.68 * easeOutCubic(t01) + 0.32 * t01;
    return { center: [lerp(s.c0[0], s.c1[0], u), lerp(s.c0[1], s.c1[1], u)], zoom: lerp(s.z0, s.z1, u), pitch: 0, bearing: 0 };
  }

  function piperS2CamAt(type, p) {
    // S02E10 派珀·阿尔法平台 · 第二季四动作正射真北运镜
    // 严格把北海卫星缩放锚定在 z=5.5~7.8 明亮海底地形+苏格兰/奥克尼海岸同框段，杜绝深海暗瓦片与缺图块
    var CAMS = {
      piper_s2_hook:            { c0: [-0.25, 58.35], c1: [-0.15, 58.40], z0: 7.45, z1: 7.25 }, // 镜1 正俯视特写（平台写实小模型占满视野）
      piper_s2_aberdeen_190:    { c0: [-0.40, 58.25], c1: [-0.95, 57.85], z0: 7.15, z1: 6.35 }, // 镜2 拉远交代（阿伯丁东北190公里锚定）
      piper_s2_follow_gas:      { c0: [-0.20, 58.45], c1: [-1.10, 58.62], z0: 7.25, z1: 6.85 }, // 镜3 沿路线平移跟随（正常外输青线与法兰偏离）
      piper_s2_1976_tenth:      { c0: [-0.30, 58.45], c1: [-0.55, 58.35], z0: 6.85, z1: 6.15 }, // 镜4 拉远交代（北海平台群与十分之一产量）
      piper_s2_module_layout:   { c0: [-0.55, 58.20], c1: [-0.45, 58.25], z0: 6.75, z1: 6.95 }, // 镜5 推近看细节（油转气模块紧挨控制室状态对比，带苏格兰明亮海岸）
      piper_s2_two_permits:     { c0: [-0.55, 58.22], c1: [-0.45, 58.26], z0: 6.80, z1: 7.00 }, // 镜6 正俯视特写（泵A安全阀拆下与两张许可证）
      piper_s2_handover_gap:    { c0: [-0.50, 58.24], c1: [-0.42, 58.28], z0: 6.85, z1: 7.05 }, // 镜7 推近看细节（夜班交接盲区）
      piper_s2_2145_pump_a:     { c0: [-0.55, 58.25], c1: [-0.40, 58.30], z0: 6.80, z1: 7.00 }, // 镜8 沿路线平移跟随（21:45重启泵A，时间轴启动）
      piper_s2_2200_ignition:   { c0: [-0.50, 58.25], c1: [-0.40, 58.28], z0: 6.85, z1: 7.05 }, // 镜9 推近看细节（约22:00法兰泄漏点燃，克制轮廓推演）
      piper_s2_firepump_manual: { c0: [-0.50, 58.26], c1: [-0.62, 58.20], z0: 6.95, z1: 6.65 }, // 镜10 拉远交代（柴油消防泵手动档+潜水员约束）
      piper_s2_subsea_network:  { c0: [-0.25, 58.50], c1: [-0.55, 58.48], z0: 6.95, z1: 6.45 }, // 镜11 拉远交代（真实管网蓝图原图+三条青线管网）
      piper_s2_2220_tartan:     { c0: [-0.05, 58.36], c1: [ 0.20, 58.45], z0: 7.25, z1: 7.50 }, // 镜12 沿路线平移跟随（22:20塔坦管线破裂转金线）
      piper_s2_2250_2320_lines: { c0: [-0.30, 58.65], c1: [ 0.10, 58.46], z0: 7.05, z1: 7.35 }, // 镜13 沿路线平移跟随（22:50 MCP-01 / 23:20 克莱莫破裂）
      piper_s2_2350_collapse:   { c0: [-0.45, 58.26], c1: [-0.65, 58.18], z0: 6.95, z1: 6.55 }, // 镜14 拉远交代（23:50生活模块滑入海中，克制轮廓）
      piper_s2_casualties_167:  { c0: [-0.40, 58.28], c1: [-0.52, 58.22], z0: 6.85, z1: 6.55 }, // 镜15 正俯视特写（平静海面原址圆圈·严肃伤亡数字）
      piper_s2_cullen_106:      { c0: [-1.40, 57.60], c1: [-1.85, 57.28], z0: 6.55, z1: 7.05 }, // 镜16 推近看细节（阿伯丁听证180天·库伦报告106条建议）
      piper_s2_safety_case:     { c0: [-0.65, 58.35], c1: [-0.35, 58.48], z0: 6.45, z1: 6.15 }, // 镜17 拉远交代（HSE独立监管与安全案例制度）
      piper_s2_closing_loop:    { c0: [-0.75, 58.05], c1: [-0.85, 58.00], z0: 6.25, z1: 6.05 }, // 镜18 拉远交代
      piper_ab_hook:            { c0: [-0.25, 58.35], c1: [-0.10, 58.42], z0: 7.45, z1: 7.15 },
      piper_ab_permits:         { c0: [-0.55, 58.22], c1: [-0.42, 58.28], z0: 6.80, z1: 7.05 },
      piper_ab_explosion:       { c0: [-0.50, 58.25], c1: [-0.36, 58.30], z0: 6.90, z1: 7.20 },
      piper_ab_tartan:          { c0: [-0.05, 58.36], c1: [ 0.22, 58.46], z0: 7.20, z1: 7.50 },
      piper_ab_collapse:        { c0: [-0.35, 58.58], c1: [ 0.05, 58.42], z0: 7.00, z1: 7.25 },
      piper_ab_silence:         { c0: [ 0.25, 58.467], c1: [ 0.25, 58.467], z0: 7.00, z1: 7.00 },
      piper_ab_closing:         { c0: [-0.75, 58.05], c1: [-0.85, 58.00], z0: 6.25, z1: 6.05 } // AB 闭环站队帧
    };
    var s = CAMS[type] || CAMS.piper_s2_hook;
    var t01 = clamp(p, 0, 1);
    var u = 0.68 * easeOutCubic(t01) + 0.32 * t01;
    return { center: [lerp(s.c0[0], s.c1[0], u), lerp(s.c0[1], s.c1[1], u)], zoom: lerp(s.z0, s.z1, u), pitch: 0, bearing: 0 };
  }

  function deepwaterS2CamAt(type, p) {
    // S02E11 深水地平线 · 第二季四动作正射真北运镜
    // 严格锚定密西西比河三角洲与墨西哥湾北岸明亮陆海同框段（z=5.7~7.2，北移纳入亮绿路易斯安那/密西西比海岸，提亮底图至 luma 46~64）
    var CAMS = {
      deepwater_s2_hook:            { c0: [-89.10, 29.42], c1: [-88.95, 29.46], z0: 6.95, z1: 6.65 }, // 镜1 正俯视特写（海底井口喷油柱+明亮三角洲海岸）
      deepwater_s2_macondo_66km:    { c0: [-88.95, 29.46], c1: [-89.15, 29.38], z0: 6.75, z1: 6.45 }, // 镜2 拉远交代（路易斯安那海岸外约66公里）
      deepwater_s2_rig_2010:        { c0: [-89.15, 29.38], c1: [-89.02, 29.45], z0: 6.65, z1: 6.95 }, // 镜3 推近看细节（深水地平线平台准备封井）
      deepwater_s2_blowout_apr20:   { c0: [-89.02, 29.45], c1: [-89.12, 29.50], z0: 6.95, z1: 6.70 }, // 镜4 沿路线平移跟随（井底水泥失效→甲烷冲上平台）
      deepwater_s2_bop_fail:        { c0: [-89.12, 29.50], c1: [-89.00, 29.44], z0: 6.70, z1: 6.95 }, // 镜5 推近看细节（防喷器剪切闸板约束可视化）
      deepwater_s2_est_1000:        { c0: [-89.00, 29.44], c1: [-89.10, 29.36], z0: 6.85, z1: 6.50 }, // 镜6 沿路线平移跟随（原油浮上海面摊成油膜）
      deepwater_s2_flow_62000:      { c0: [-89.10, 29.48], c1: [-88.98, 29.44], z0: 6.75, z1: 6.95 }, // 镜7 正俯视特写（1,000 vs 62,000 桶/天油柱对比）
      deepwater_s2_total_490m:      { c0: [-88.85, 29.22], c1: [-88.55, 29.32], z0: 6.75, z1: 6.35 }, // 镜8 拉远交代（NASA MODIS 卫星油膜实拍+490万桶）
      deepwater_s2_landfall_4states:{ c0: [-88.80, 29.22], c1: [-87.85, 29.68], z0: 6.65, z1: 6.25 }, // 镜9 沿路线平移跟随（4月底三角洲→6月初四州海岸）
      deepwater_s2_coast_2113km:    { c0: [-88.20, 29.55], c1: [-87.90, 29.40], z0: 6.25, z1: 5.75 }, // 镜10 拉远交代（2,113公里海岸线+联邦渔业禁区）
      deepwater_s2_rov_pressure:    { c0: [-89.10, 29.46], c1: [-88.98, 29.42], z0: 6.75, z1: 6.95 }, // 镜11 推近看细节（水下无人·ROV机械臂+高压外冲）
      deepwater_s2_dome_topkill:    { c0: [-88.98, 29.42], c1: [-89.10, 29.48], z0: 6.95, z1: 6.70 }, // 镜12 正俯视特写（收集罩水合物堵死·顶部压井失败）
      deepwater_s2_relief_wells:    { c0: [-89.10, 29.48], c1: [-88.96, 29.44], z0: 6.70, z1: 6.95 }, // 镜13 沿路线平移跟随（收集帽+两口救援井斜钻）
      deepwater_s2_cap_jul15:       { c0: [-88.96, 29.44], c1: [-89.08, 29.48], z0: 6.95, z1: 6.70 }, // 镜14 推近看细节（7月15日封井停喷·第87天定格）
      deepwater_s2_cement_root:     { c0: [-89.08, 29.48], c1: [-89.18, 29.52], z0: 6.80, z1: 6.50 }, // 镜15 拉远交代（水泥缺陷主因三方责任推演）
      deepwater_s2_bill_208b:       { c0: [-88.60, 29.18], c1: [-88.15, 29.58], z0: 6.55, z1: 6.15 }, // 镜16 沿路线平移跟随（井口→海岸和解208亿/540亿美元）
      deepwater_s2_full_trace:      { c0: [-88.35, 29.42], c1: [-88.10, 29.48], z0: 6.20, z1: 5.85 }, // 镜17 拉远交代（井底5,600米→2,113公里海岸全程闭环）
      deepwater_s2_closing_loop:    { c0: [-88.10, 29.48], c1: [-88.25, 29.42], z0: 5.95, z1: 6.15 }  // 镜18 正俯视特写（闭环站队帧：严查防线 / 少钻深海）
    };
    var s = CAMS[type] || CAMS.deepwater_s2_hook;
    var t01 = clamp(p, 0, 1);
    var u = 0.68 * easeOutCubic(t01) + 0.32 * t01;
    return { center: [lerp(s.c0[0], s.c1[0], u), lerp(s.c0[1], s.c1[1], u)], zoom: lerp(s.z0, s.z1, u), pitch: 0, bearing: 0 };
  }

  function brentS2CamAt(type, p) {
    // S02E12 布伦特斯帕 · 第二季四动作正射真北运镜
    // 严格锚定设得兰/苏格兰/挪威峡湾/欧洲大陆明亮陆海同框段（z=4.2~7.4），彻底杜绝深海暗瓦片与反复缩放
    var CAMS = {
      brent_s2_hook:         { c0: [ 1.05, 60.82], c1: [ 0.75, 60.75], z0: 7.05, z1: 6.75 }, // 镜1 正俯视特写（147米浮筒+设得兰/挪威海岸同框）
      brent_s2_drivers_stop: { c0: [ 1.80, 58.60], c1: [ 3.20, 56.20], z0: 5.45, z1: 4.65 }, // 镜2 拉远交代（北海→欧洲大陆尺度）
      brent_s2_buoy_1976:    { c0: [ 0.90, 60.75], c1: [ 1.15, 60.88], z0: 6.75, z1: 7.15 }, // 镜3 推近看细节（布伦特油田与A平台2公里）
      brent_s2_retire_1991:  { c0: [ 1.00, 60.85], c1: [ 0.25, 60.65], z0: 7.05, z1: 6.55 }, // 镜4 拉远交代（管道通往设得兰萨洛姆沃）
      brent_s2_two_options:  { c0: [-0.40, 60.20], c1: [-1.80, 59.50], z0: 5.85, z1: 5.25 }, // 镜5 沿路线平移跟随（上岸拆解 vs 深海沉海分叉）
      brent_s2_north_feni:   { c0: [-2.80, 59.60], c1: [-6.60, 58.30], z0: 5.45, z1: 5.15 }, // 镜6 沿路线平移跟随（向西拖往苏格兰外海北费尼海脊）
      brent_s2_uk_approve:   { c0: [-6.40, 58.20], c1: [-5.60, 57.90], z0: 5.35, z1: 5.75 }, // 镜7 推近看细节（北费尼海脊+英国政府1994.12批准）
      brent_s2_occupy_1995:  { c0: [ 0.95, 60.75], c1: [ 1.15, 60.85], z0: 6.85, z1: 7.05 }, // 镜8 正俯视特写（1995.4.30绿色和平登筒实拍一插）
      brent_s2_not_dustbin:  { c0: [ 1.60, 59.60], c1: [ 1.80, 58.40], z0: 5.75, z1: 5.05 }, // 镜9 拉远交代（北海其他退役设施先例推演）
      brent_s2_germany_g7:   { c0: [ 3.20, 57.20], c1: [ 5.80, 54.40], z0: 5.05, z1: 4.75 }, // 镜10 沿路线平移跟随（德国政府5月9日正式抗议+G7施压）
      brent_s2_boycott_gas:  { c0: [ 6.80, 53.60], c1: [ 8.60, 52.10], z0: 5.25, z1: 5.75 }, // 镜11 推近看细节（欧洲/德国加油站抵制与销量下滑）
      brent_s2_tow_june:     { c0: [ 0.40, 60.65], c1: [-3.20, 59.70], z0: 5.75, z1: 5.35 }, // 镜12 沿路线平移跟随（6月拖船出发沿青线西行）
      brent_s2_uturn_jun20:  { c0: [-3.00, 59.70], c1: [ 1.60, 59.55], z0: 5.45, z1: 5.25 }, // 镜13 沿路线平移跟随（6月20日掉头转金线驶向挪威峡湾）
      brent_s2_oil_dispute:  { c0: [ 5.65, 59.32], c1: [ 5.85, 59.36], z0: 6.75, z1: 7.05 }, // 镜14 推近看细节（埃尔峡湾停泊·残油5,500吨 vs 50吨双口径）
      brent_s2_dnv_audit:    { c0: [ 5.85, 59.36], c1: [ 5.95, 59.34], z0: 7.05, z1: 7.35 }, // 镜15 正俯视特写（DNV独立审计75-100吨·9月道歉）
      brent_s2_ospar_1998:   { c0: [ 1.20, 59.10], c1: [-1.40, 58.60], z0: 5.15, z1: 4.55 }, // 镜16 拉远交代（1998 OSPAR公约覆盖东北大西洋）
      brent_s2_quay_1999:    { c0: [ 5.85, 59.32], c1: [ 5.65, 59.04], z0: 6.85, z1: 7.45 }, // 镜17 沿路线平移跟随（1999切钢环成斯塔万格梅克亚维克码头）
      brent_s2_closing_loop: { c0: [-1.10, 59.40], c1: [-1.40, 59.30], z0: 4.95, z1: 4.70 }  // 镜18 拉远交代（全程金青线+浮筒同框+账单闭环站队帧）
    };
    var s = CAMS[type] || CAMS.brent_s2_hook;
    var t01 = clamp(p, 0, 1);
    var u = 0.68 * easeOutCubic(t01) + 0.32 * t01;
    return { center: [lerp(s.c0[0], s.c1[0], u), lerp(s.c0[1], s.c1[1], u)], zoom: lerp(s.z0, s.z1, u), pitch: 0, bearing: 0 };
  }

  function camAt(p) {
    if (IS_KOLA_S2) return kolaS2CamAt(cfg.type, p);
    if (IS_MOHOLE_S2) return moholeS2CamAt(cfg.type, p);
    if (IS_DSDP_S2) return dsdpS2CamAt(cfg.type, p);
    if (IS_CHUNNEL_S2) return chunnelS2CamAt(cfg.type, p);
    if (IS_SEIKAN_S2) return seikanS2CamAt(cfg.type, p);
    if (IS_AQUA_S2) return aquaS2CamAt(cfg.type, p);
    if (IS_TGD_S2) return tgdS2CamAt(cfg.type, p);
    if (IS_ITAIPU_S2) return itaipuS2CamAt(cfg.type, p);
    if (IS_ASWAN_S2) return aswanS2CamAt(cfg.type, p);
    if (IS_PIPER_S2) return piperS2CamAt(cfg.type, p);
    if (IS_DEEPWATER_S2) return deepwaterS2CamAt(cfg.type, p);
    if (IS_BRENT_S2) return brentS2CamAt(cfg.type, p);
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
    var tileBase = qs.get("tile_base");
    var tiles = tileBase
      ? [tileBase]
      : ((ms.tiles && ms.tiles.length)
        ? ms.tiles
        : ["https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"]);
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
  function snapStats(cv) {
    // 同时采样亮度均值、灰度标准差、非空像素占比与灰白回退占比，彻底拦截纯灰白/纯蓝灰掉底图空帧
    var c = cv.getContext("2d", { willReadFrequently: true });
    var d = c.getImageData(0, 0, SNAP_W, SNAP_H).data;
    var vals = [], nonEmpty = 0, gwCount = 0, total = 0;
    for (var y = 120; y < SNAP_H - 120; y += 64)
      for (var x = 120; x < SNAP_W - 120; x += 64) {
        var i = (y * SNAP_W + x) * 4;
        var r = d[i], g = d[i + 1], b = d[i + 2];
        var lum = 0.299 * r + 0.587 * g + 0.114 * b;
        total++;
        if (d[i + 3] > 10) nonEmpty++;
        if (lum >= 205 && (Math.max(r, g, b) - Math.min(r, g, b)) <= 28) gwCount++;
        vals.push(lum);
      }
    if (!vals.length) return { luma: 0, std: 0, nonEmpty: 0, gwRatio: 1 };
    var mean = vals.reduce(function (a, b) { return a + b; }, 0) / vals.length;
    var varSum = vals.reduce(function (a, b) { return a + (b - mean) * (b - mean); }, 0) / vals.length;
    return { luma: mean, std: Math.sqrt(varSum), nonEmpty: nonEmpty / total, gwRatio: gwCount / total };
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
      var isLocalProxy = !!qs.get("tile_base");
      var waitCap = isLocalProxy ? 6000 : 12000;
      var retryWaitCap = isLocalProxy ? 1500 : 3500;
      var retryDelay = isLocalProxy ? 300 : 650;
      var maxGrabAttempts = isLocalProxy ? 5 : 8;
      var loaded = false;
      map.on("load", function () { loaded = true; });
      setTimeout(function () { loaded = true; }, isLocalProxy ? 4500 : 8000);
      var iv = setInterval(function () {
        if (!loaded) return;
        clearInterval(iv);
        waitTiles(map, waitCap).then(function () {
          return new Promise(function (r) { setTimeout(r, isLocalProxy ? 150 : 300); });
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
              var st = snapStats(cv);
              var isDeepOcean = st.luma >= 18 && st.luma <= 55 && st.std >= 4 && st.gwRatio <= 0.15;
              var ok = st.luma >= 18 && st.luma <= 240 && (st.std >= 12 || isDeepOcean) && st.nonEmpty >= 0.85 && st.gwRatio <= 0.70;
              if (ok || ++attempt >= maxGrabAttempts) {
                var tr = map.transform.clone();
                var projMap = {
                  project: function (ll) { return tr.locationPoint(maplibregl.LngLat.convert(ll)); },
                  getCanvas: function () { return cv; }
                };
                try { map.remove(); } catch (e) {}
                if (md.parentNode) md.parentNode.removeChild(md);
                resolve({
                  map: projMap, canvas: cv, snapZoom: snapZoom,
                  luma: Math.round(st.luma), std: Math.round(st.std), ok: ok
                });
              } else {
                waitTiles(map, retryWaitCap).then(function () { setTimeout(grab, retryDelay); });
              }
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
      window.__SNAP_OK__ = snaps.length > 0 && snaps.every(function (s) { return s.ok; });
      window.__SNAP_INFO__ = snaps.map(function (s) {
        return "z" + s.snapZoom.toFixed(2) + "/luma" + s.luma + "/std" + s.std;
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
    // 顶部进度条最底沿 2px 全片连续时间细线（地图完全静止不晃，同时保证逐帧平滑推进无重复帧假告警）
    var totalProg = clamp((GT0 + CUR_SEC) / 170.89, 0, 1);
    ctx.fillStyle = "rgba(251,191,36,0.90)";
    ctx.fillRect(barX, barY + barH - 2, barW * totalProg, 2);
    ctx.restore();
  }

  // 已移除无标签孤立节点圆点，保持地图画面干净聚焦
  function aralChain(activeIdx, growP, activeCol) {}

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
        var scS = lerp(1.24, 1.0, ease(seg(p, 0.42, 0.62)));
        ctx.translate(74, 184); ctx.rotate(-0.04); ctx.scale(scS, scS);
        ctx.strokeStyle = AK.crimsonLine; ctx.lineWidth = 3.2;
        ctx.fillStyle = "rgba(254,242,242,0.96)";
        ctx.beginPath(); ctx.roundRect(-60, -19, 120, 38, 5); ctx.fill(); ctx.stroke();
        ctx.font = "900 23px " + FONT; ctx.fillStyle = AK.crimsonLine;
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

  // 1-1 钩子：常驻1960古湖轮廓不闪空底 + 沿水位线划圈 + 穆伊纳克雷达点与精致小船徽章 + 就近短引线（无悬空红虚线）
  DRAW.aral_ship_hook = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SHORE_1960, 0.78, "hist");
    aralShoreTrace(ARAL_GEO.SHORE_1960, seg(p, 0.05, 0.54), AK.blue, 3.2, 0.92);
    aralWaterShore(ARAL_GEO.WEST_2007, 0.90, "active");

    var ba = ease(seg(p, 0.04, 0.22));
    var mp = aralRadarPin(ARAL_GEO.MOYNAQ, AK.crimsonLine, t, ba);
    if (mp) {
      drawShipBadge(mp.x + 42, mp.y - 42, ba);
    }

    aralAnchorTag(ARAL_GEO.MOYNAQ, 260, 635, "穆伊纳克 · 沙漠腹地", "昔日咸海南岸第一渔港 · 锈船遗迹", AK.crimsonLine, ease(seg(p, 0.14, 0.34)));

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

  // 1-3 北咸海伏笔（常驻轮廓连续，删掉无标签青色悬空虚线）
  DRAW.aral_north_tease = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SHORE_1960, 0.78, "hist");
    aralWaterShore(ARAL_GEO.WEST_2007, 0.85, "active");
    aralWaterShore(ARAL_GEO.NORTH_2008, 0.94, "active");
    aralShoreTrace(ARAL_GEO.NORTH_2008, seg(p, 0.10, 0.55), AK.teal, 3.2, 0.95);

    aralAnchorTag(ARAL_GEO.NORTH_CENTER, 1260, 215, "北咸海 · 反转伏笔", "几十年后，又活过来了", AK.teal, ease(seg(p, 0.24, 0.48)));
    aralHeadline("同一片海的北边", "为什么几十年后又活过来了？", 960, 745, "center", AK.ink, ease(seg(p, 0.36, 0.60)), 46);
    aralChrome(0, 1);
  };

  // 2-1 世界第四大湖 68,000km² & 三万人饭碗（1960完整水面常驻连续 + 沿水位线划一圈框定范围）
  DRAW.aral_flyin_origin = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SHORE_1960, 0.86, "active");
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

  // 2-3 账面盈利，计划书没算湖的代价（删掉无标签悬空红虚线）
  DRAW.aral_ledger_blindspot = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SHORE_1960, 0.82, "hist");
    aralWaterShore(ARAL_GEO.SOUTH_1987, 0.72, "active");

    var la = ease(seg(p, 0.05, 0.22));
    ctx.save(); ctx.globalAlpha = la;
    drawCottonLedger(420, 480, 1.04, p, false);
    ctx.restore();

    var da = ease(seg(p, 0.48, 0.68));
    if (da > 0.02) {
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

  // 4-3 穆伊纳克船坟场（删掉无标签红虚线 + 卡片移到红点旁就近短引线，绝不斜拉长红线穿湖盆）
  DRAW.aral_ship_graveyard = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SHORE_1960, 0.78, "hist");
    aralWaterShore(ARAL_GEO.WEST_2007, 0.85, "active");

    var ma = ease(seg(p, 0.05, 0.24));
    aralRadarPin(ARAL_GEO.MOYNAQ, AK.crimsonLine, t, ma);

    // 「穆伊纳克船坟场」紧贴穆伊纳克红点左下方就近短引线标注，不穿越干涸湖盆
    aralAnchorTag(ARAL_GEO.MOYNAQ, 220, 610, "穆伊纳克船坟场", "距现今水边 150 km · 三万人失渔", AK.crimsonLine, ease(seg(p, 0.14, 0.34)));

    // cue 39-40 落锤句（清晰白底深红粗字）
    aralHeadline("便宜衣服的账", "最后是这些人替所有人付的", 1220, 460, "left", AK.crimson, ease(seg(p, 0.54, 0.72)), 44);
    aralChrome(3, 6);
  };

  // 5-1 科卡拉尔坝（清晰坝址红金靶环+就近短引线标牌+北咸海随筑坝真实涨水，删掉无标签悬空虚线）
  DRAW.aral_kokaral_dam = function (p, t) {
    aralBg(p, t);
    aralWaterShore(ARAL_GEO.SHORE_1960, 0.65, "hist");
    aralWaterShore(ARAL_GEO.SOUTH_1987, 0.62, "dry");
    aralWaterShore(ARAL_GEO.NORTH_2003, 0.78, "hist");
    aralRisingWater(ARAL_GEO.NORTH_2008, ARAL_GEO.NORTH_CENTER, seg(p, 0.16, 0.86), t, 0.96);

    var dA = mapProject(ARAL_GEO.KOK_A), dB = mapProject(ARAL_GEO.KOK_B);
    ctx.save();
    ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 11; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(dA.x - 6, dA.y); ctx.lineTo(dB.x + 6, dB.y); ctx.stroke();
    ctx.strokeStyle = AK.crimsonLine; ctx.lineWidth = 6.5;
    ctx.beginPath(); ctx.moveTo(dA.x - 6, dA.y); ctx.lineTo(dB.x + 6, dB.y); ctx.stroke();
    ctx.restore();
    aralRadarPin(ARAL_GEO.KOK_MID, AK.amberLine, t, ease(seg(p, 0.06, 0.24)));

    aralAnchorTag(ARAL_GEO.KOK_MID, 420, 560, "科卡拉尔坝（13km）", "就在南北咸海咽喉处 · 单独围水", AK.crimsonLine, ease(seg(p, 0.12, 0.32)));
    aralHeroNum("2005", "年", "筑起科卡拉尔坝", 120, 325, "left", AK.amber, ease(seg(p, 0.05, 0.22)), 110);

    var ma = ease(seg(p, 0.18, 0.38));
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
    aralHaloText("超级工程 · 科拉超深钻孔", 72, 24, "900 20px " + FONT, KS2.ink, "left", "middle", 6.5, KS2.halo);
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
  // EP12 标准模板统一可复用白底深字卡与深色地质分层剖面组件（统一引擎一处实现 · 2026-12-27）
  // 直接复用 aralWhiteCard / aralHeadline / aralRadarPin / AK 色板，零改动 EP12 aral_* 渲染
  // ----------------------------------------------------------------------------

  // 统一 EP12 白底深字指标卡（常驻左上角 y=72 >= 64px，宽 <= 360px，整数像素锁屏零抖动）
  function ep12MetricCard(opts) {
    opts = opts || {};
    var x = 72, y = 72;
    var isCrimson = opts.accent === KS2.crimson || opts.accent === AK.crimsonLine;
    var isCyan = opts.accent === KS2.cyan || opts.accent === AK.teal;
    var stripeCol = isCrimson ? AK.crimsonLine : (isCyan ? AK.teal : AK.amberLine);
    var valCol = isCrimson ? AK.crimson : (isCyan ? AK.teal : AK.amber);
    var valStr = opts.value || "";
    var lblStr = opts.label || "当前钻深";
    var subStr = opts.sub || "";

    ctx.save();
    ctx.font = "900 40px Consolas,monospace";
    var vw = ctx.measureText(valStr).width;
    ctx.font = "800 18px " + FONT;
    var lw = ctx.measureText(lblStr).width;
    ctx.font = "700 17px " + FONT;
    var sw = subStr ? ctx.measureText(subStr).width : 0;
    var w = Math.min(368, Math.max(248, Math.round(Math.max(vw, lw, sw) + 46)));
    var h = subStr ? 116 : 92;

    aralWhiteCard(x, y, w, h, stripeCol, "top");

    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "800 18px " + FONT; ctx.fillStyle = AK.muted;
    ctx.fillText(lblStr, x + 22, y + 26);

    ctx.font = "900 40px Consolas,monospace"; ctx.fillStyle = valCol;
    ctx.fillText(valStr, x + 22, y + 62);

    if (opts.progress01 != null) {
      var barX = x + 22, barY = y + 86, barW = w - 44;
      ctx.fillStyle = "rgba(12,94,116,0.18)";
      ctx.fillRect(barX, barY, barW, 5);
      ctx.fillStyle = stripeCol;
      ctx.fillRect(barX, barY, Math.round(barW * clamp(opts.progress01, 0, 1)), 5);
    }
    if (subStr) {
      ctx.font = "700 17px " + FONT; ctx.fillStyle = AK.muted;
      ctx.fillText(subStr, x + 22, y + 104);
    }
    ctx.restore();
  }

  // 统一 EP12 白底深字锚点标注卡（复用 aralWhiteCard，细引线+圆圈，严格整数像素锁屏防抖动）
  function ep12CardCallout(anchorPt, boxX, boxY, mainText, subText, accentCol, alpha, opts) {
    if (alpha <= 0.02) return;
    opts = opts || {};
    var col = accentCol || AK.amberLine;
    var mainFs = opts.mainFs || 30;
    var subFs = opts.subFs || 21;
    var padX = 24;
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.font = "900 " + mainFs + "px " + FONT;
    var w1 = ctx.measureText(mainText).width;
    ctx.font = "700 " + subFs + "px " + FONT;
    var w2 = subText ? ctx.measureText(subText).width : 0;
    var kicker = opts.kicker || "";
    ctx.font = "800 16px Consolas,monospace";
    var w0 = kicker ? ctx.measureText(kicker).width : 0;
    var bw = Math.round(Math.max(w0, w1, w2) + padX * 2 + 6);
    var bh = Math.round((kicker ? 24 : 0) + (subText ? (mainFs + subFs + 40) : (mainFs + 30)));
    var bx = Math.round(clamp(boxX, SAFE.x0, SAFE.x1 - bw));
    var by = Math.round(clamp(boxY, 84, 845 - bh));

    var side = "left";
    if (anchorPt) {
      var ax = anchorPt.x, ay = anchorPt.y;
      side = ax > bx + bw * 0.5 ? "right" : "left";
      var edgeX = ax < bx ? bx : (ax > bx + bw ? bx + bw : bx + Math.round(bw / 2));
      var edgeY = by + Math.round(bh / 2);
      var elbowX = ax < bx ? bx - 26 : (ax > bx + bw ? bx + bw + 26 : ax);
      var lineCol = (col === AK.crimsonLine || col === AK.crimson) ? "#FB7185" : ((col === AK.teal) ? "#38BDF8" : "#FBBF24");
      ctx.lineCap = "round"; ctx.lineJoin = "round";
      ctx.strokeStyle = "rgba(8,15,26,0.55)"; ctx.lineWidth = 4.0;
      ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(elbowX, edgeY); ctx.lineTo(edgeX, edgeY); ctx.stroke();
      ctx.strokeStyle = lineCol; ctx.lineWidth = 2.0;
      ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(elbowX, edgeY); ctx.lineTo(edgeX, edgeY); ctx.stroke();
    }

    var darkAccent = (col === AK.crimsonLine || col === AK.crimson) ? "#FB7185" : ((col === AK.teal) ? "#38BDF8" : "#FBBF24");
    kolaFrostedPanel(bx, by, bw, bh, { mode: "dark", alpha: 0.60, blur: 10, radius: 12, accentCol: darkAccent, sideBar: opts.sideBar || side });
    var alignR = (opts.sideBar || side) === "right";
    var tx = alignR ? bx + bw - padX : bx + padX;
    var ta = alignR ? "right" : "left";
    ctx.textAlign = ta; ctx.textBaseline = "middle";
    var curY = by + 18;
    if (kicker) {
      ctx.font = "800 16px Consolas,monospace"; ctx.fillStyle = darkAccent;
      ctx.fillText(kicker, tx, curY + 6);
      curY += 24;
    }
    ctx.font = "900 " + mainFs + "px " + FONT; ctx.fillStyle = "#F8FAFC";
    ctx.fillText(mainText, tx, subText ? curY + Math.round(mainFs * 0.52) : by + Math.round(bh / 2) + 1);
    if (subText) {
      ctx.font = "700 " + subFs + "px " + FONT; ctx.fillStyle = "#CBD5E1";
      ctx.fillText(subText, tx, curY + mainFs + 22);
    }
    ctx.restore();
  }

  // 统一结局对称双深色磨砂选择卡 + 底部居中深色磨砂评论站队引导（与全片深色磨砂玻璃完全统一）
  function ep12ChoiceCards(opts) {
    opts = opts || {};
    var ca = opts.cardAlpha != null ? opts.cardAlpha : 1;
    var caL = opts.leftAlpha != null ? opts.leftAlpha : ca;
    var caR = opts.rightAlpha != null ? opts.rightAlpha : ca;
    var ctaA = opts.ctaAlpha != null ? opts.ctaAlpha : 1;
    var titleFs = opts.titleFs || 44;
    if (caL > 0.02 || caR > 0.02) {
      var cw = opts.cw || 620, ch = opts.ch || 226, gap = opts.gap || 64;
      var totalW = cw * 2 + gap;
      var xL = Math.round((W - totalW) / 2);
      var xR = xL + cw + gap;
      var cy = opts.y != null ? opts.y : 432;
      if (caL > 0.02) {
        ctx.save(); ctx.globalAlpha = caL;
        kolaFrostedPanel(xL, cy, cw, ch, { mode: "dark", alpha: 0.62, blur: 10, radius: 14, accentCol: "#FF7A90", sideBar: "top", heatGlow: 0.22 });
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.font = "800 22px " + FONT; ctx.fillStyle = "#FF7A90";
        ctx.fillText(opts.leftKicker || "继续下探", xL + cw / 2, cy + 44);
        ctx.font = "900 " + titleFs + "px " + FONT; ctx.fillStyle = "#FFFFFF";
        ctx.fillText(opts.leftTitle || "", xL + cw / 2, cy + Math.round(ch * 0.50));
        ctx.font = "700 23px " + FONT; ctx.fillStyle = "#E2E8F0";
        ctx.fillText(opts.leftSub || "", xL + cw / 2, cy + ch - 44);
        ctx.restore();
      }
      if (caR > 0.02) {
        ctx.save(); ctx.globalAlpha = caR;
        kolaFrostedPanel(xR, cy, cw, ch, { mode: "dark", alpha: 0.62, blur: 10, radius: 14, accentCol: "#67E8F9", sideBar: "top", heatGlow: 0.10 });
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.font = "800 22px " + FONT; ctx.fillStyle = "#67E8F9";
        ctx.fillText(opts.rightKicker || "封存止损", xR + cw / 2, cy + 44);
        ctx.font = "900 " + titleFs + "px " + FONT; ctx.fillStyle = "#FFFFFF";
        ctx.fillText(opts.rightTitle || "", xR + cw / 2, cy + Math.round(ch * 0.50));
        ctx.font = "700 23px " + FONT; ctx.fillStyle = "#E2E8F0";
        ctx.fillText(opts.rightSub || "", xR + cw / 2, cy + ch - 44);
        ctx.restore();
      }
    }
    if (opts.ctaText && ctaA > 0.02) {
      ctx.save(); ctx.globalAlpha = ctaA;
      ctx.font = "900 32px " + FONT;
      var tw = Math.round(ctx.measureText(opts.ctaText).width + 72);
      var bx = Math.round((W - tw) / 2), by = (opts.ctaY || 748) - 34;
      kolaFrostedPanel(bx, by, tw, 68, { mode: "dark", alpha: 0.64, blur: 10, radius: 12, accentCol: "#FDE047", sideBar: "top" });
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillStyle = "#FFFFFF";
      ctx.fillText(opts.ctaText, W / 2, by + 36);
      ctx.restore();
    }
  }

  // 真实 Canvas 2D 磨砂玻璃面板辅助器（离屏采样当前卫星底图做 blur，再叠加半透明深/浅磨砂层与 1px 高光边）
  var _GLASS_BUF = null;
  function kolaFrostedPanel(x, y, w, h, opts) {
    opts = opts || {};
    var r = opts.radius != null ? opts.radius : 12;
    var blurPx = opts.blur != null ? opts.blur : 10;
    var isDark = opts.mode !== "light";
    var alpha = opts.alpha != null ? opts.alpha : (isDark ? 0.58 : 0.84);
    var pad = blurPx * 2;
    var sx = Math.max(0, Math.floor(x - pad));
    var sy = Math.max(0, Math.floor(y - pad));
    var sw = Math.min(W - sx, Math.ceil(w + pad * 2));
    var sh = Math.min(H - sy, Math.ceil(h + pad * 2));

    if (!_GLASS_BUF) _GLASS_BUF = document.createElement("canvas");
    var bw = Math.max(2, Math.round(sw * 0.5));
    var bh = Math.max(2, Math.round(sh * 0.5));
    if (_GLASS_BUF.width !== bw || _GLASS_BUF.height !== bh) {
      _GLASS_BUF.width = bw;
      _GLASS_BUF.height = bh;
    }
    var gctx = _GLASS_BUF.getContext("2d");
    gctx.clearRect(0, 0, bw, bh);
    gctx.drawImage(ctx.canvas, sx, sy, sw, sh, 0, 0, bw, bh);

    ctx.save();
    // 1. 柔和外部投影
    ctx.shadowColor = isDark ? "rgba(4,10,20,0.42)" : "rgba(15,23,42,0.20)";
    ctx.shadowBlur = isDark ? 30 : 22;
    ctx.shadowOffsetY = isDark ? 12 : 8;
    ctx.fillStyle = isDark ? "rgba(14,22,34,0.35)" : "rgba(255,255,255,0.35)";
    ctx.beginPath(); ctx.roundRect(x, y, w, h, r); ctx.fill();
    ctx.shadowBlur = 0; ctx.shadowOffsetY = 0;

    // 2. 裁切圆角并叠加真实高斯模糊卫星底图 + 半透明磨砂底色
    ctx.save();
    ctx.beginPath(); ctx.roundRect(x, y, w, h, r); ctx.clip();
    ctx.filter = "blur(" + blurPx + "px)";
    ctx.drawImage(_GLASS_BUF, 0, 0, bw, bh, sx, sy, sw, sh);
    ctx.filter = "none";

    if (isDark) {
      var dg = ctx.createLinearGradient(x, y, x, y + h);
      dg.addColorStop(0, "rgba(14,22,34," + alpha.toFixed(2) + ")");
      dg.addColorStop(0.68, "rgba(14,22,34," + Math.min(0.72, alpha + 0.04).toFixed(2) + ")");
      var heatA = opts.heatGlow ? Math.min(0.26, 0.08 + opts.heatGlow * 0.16) : 0.08;
      dg.addColorStop(1, "rgba(68,24,22," + (alpha + heatA * 0.35).toFixed(2) + ")");
      ctx.fillStyle = dg;
      ctx.fillRect(x, y, w, h);
      if (opts.heatGlow) {
        var hg = ctx.createLinearGradient(0, y + h * 0.62, 0, y + h);
        hg.addColorStop(0, "rgba(220,38,38,0)");
        hg.addColorStop(1, "rgba(220,38,38," + heatA.toFixed(3) + ")");
        ctx.fillStyle = hg;
        ctx.fillRect(x, y, w, h);
      }
    } else {
      ctx.fillStyle = "rgba(255,255,255," + alpha.toFixed(2) + ")";
      ctx.fillRect(x, y, w, h);
    }

    // 强调色条
    if (opts.accentCol) {
      ctx.fillStyle = opts.accentCol;
      if (opts.sideBar === "left") ctx.fillRect(x, y, 5, h);
      else if (opts.sideBar === "right") ctx.fillRect(x + w - 5, y, 5, h);
      else ctx.fillRect(x, y, w, 4);
    }
    ctx.restore();

    // 3. 1px 细高光边
    ctx.strokeStyle = isDark ? "rgba(255,255,255,0.22)" : "rgba(255,255,255,0.72)";
    ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.roundRect(x, y, w, h, r); ctx.stroke();
    ctx.restore();
  }

  // S02E01 统一顶部水印与连续细进度条（支持按镜头切换右上真实地理坐标，防穿帮）
  function kolaEp12Chrome(isDark, coordText) {
    ctx.save();
    var storyTitle = (window.EPISODE && window.EPISODE.title) ? window.EPISODE.title : "科拉超深钻孔";
    aralHaloText("超级工程 · " + storyTitle, 72, 24, "900 20px " + FONT, AK.ink, "left", "middle", 6.5, KS2.halo);
    aralHaloText(coordText || "69.38°N, 30.64°E · SG-3", W - 72, 24, "800 18px Consolas,monospace", AK.amber, "right", "middle", 6.5, KS2.halo);
    // 顶部极克制连续时间细线（y=48 在 HUD y=72 上方，兼顾全片进度感与逐帧平滑推进零死帧）
    var barX = 72, barY = 48, barW = W - 144;
    ctx.fillStyle = "rgba(15,23,42,0.20)";
    ctx.fillRect(barX, barY, barW, 3);
    var totalDur = (window.EPISODE && window.EPISODE.total_duration_s) || 178.39;
    var prog = clamp((GT0 + CUR_SEC) / totalDur, 0, 1);
    ctx.fillStyle = AK.hudGold;
    ctx.fillRect(barX, barY, barW * prog, 3);
    ctx.restore();
  }

  // 开场地图定位镜精致钻头工程放大镜徽章（对应 EP12 1-1 渔船徽章：不把钻杆硬贴在俯视森林上！）
  function kolaDrillBitBadge(cx, cy, rotSec, heatGlow, alpha) {
    if (alpha <= 0.02) return;
    ctx.save(); ctx.globalAlpha = alpha;
    ctx.translate(Math.round(cx), Math.round(cy));
    ctx.shadowColor = "rgba(15,23,42,0.34)"; ctx.shadowBlur = 20; ctx.shadowOffsetY = 6;
    ctx.fillStyle = "#0F172A";
    ctx.beginPath(); ctx.arc(0, 0, 56, 0, 7); ctx.fill();
    ctx.shadowBlur = 0; ctx.shadowOffsetY = 0;
    ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 5; ctx.stroke();
    ctx.strokeStyle = AK.amberLine; ctx.lineWidth = 2.6; ctx.stroke();
    // 细十字刻度线
    ctx.strokeStyle = "rgba(148,163,184,0.28)"; ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(-42, 0); ctx.lineTo(42, 0);
    ctx.moveTo(0, -42); ctx.lineTo(0, 42);
    ctx.stroke();
    ks2DrillBit(0, -4, 1.32, rotSec || 0, heatGlow || 0);
    ctx.restore();
  }

  // ============================================================================
  // EP12 风格亮色悬浮圆角地质剖面窗（左地图 SG-3 红点锚定 + 右悬浮窗，浅灰→浅米褐→极淡暖红岩石层级质感）
  // ============================================================================
  function kolaDarkProfileBg(opts, t) {
    opts = opts || {};
    var pVal = opts.p != null ? opts.p : 0;
    if (!opts.skipMapBg) {
      aralBg(pVal, t);
    }
    var sitePt = mapProject(KOLA_SITE);

    var ySurf = opts.ySurf != null ? opts.ySurf : 225;
    var yBot = opts.yBot != null ? opts.yBot : 820;
    var maxDepthKm = opts.maxDepthKm || 15;
    var heatGlow = opts.heatGlow || 0;
    var showRuler = opts.showRuler !== false;
    var crustMode = !!opts.crustMode;

    // 默认排布在右半屏（x=1010..1790，宽 780px ≈ 40.6% 屏宽），确保左侧 SG-3 红点完整露在窗外！
    var wx = opts.winX != null ? opts.winX : 1010;
    var wy = opts.winY != null ? opts.winY : 112;
    var ww = opts.winW != null ? opts.winW : 780;
    var wh = opts.winH != null ? opts.winH : (yBot - wy + 34);
    var accentCol = opts.accent || (heatGlow > 0.65 ? AK.crimsonLine : AK.amberLine);

    // 2. 地图 SG-3 红靶点 + 干净细引线直连悬浮窗左边缘（去掉突兀的空心小白点）
    if (opts.anchorToMap !== false && sitePt) {
      aralRadarPin(KOLA_SITE, AK.crimsonLine, t || 0, 1.0);
      var edgeX = sitePt.x < wx ? wx : (sitePt.x > wx + ww ? wx + ww : wx);
      var edgeY = clamp(sitePt.y, wy + 50, wy + wh - 50);
      if (Math.hypot(sitePt.x - edgeX, sitePt.y - edgeY) > 18) {
        ctx.save();
        ctx.strokeStyle = "rgba(8,15,26,0.55)"; ctx.lineWidth = 4.0; ctx.lineCap = "round";
        ctx.beginPath(); ctx.moveTo(sitePt.x, sitePt.y); ctx.lineTo(edgeX, edgeY); ctx.stroke();
        ctx.strokeStyle = "#FB7185"; ctx.lineWidth = 2.0;
        ctx.beginPath(); ctx.moveTo(sitePt.x, sitePt.y); ctx.lineTo(edgeX, edgeY); ctx.stroke();
        ctx.restore();
      }
      if (sitePt.x < wx - 35) {
        aralHaloText("SG-3 科拉超深孔", sitePt.x, sitePt.y + 34, "800 18px " + FONT, "#F8FAFC", "center", "middle", 5.5, "rgba(10,18,30,0.82)");
      }
    }

    ctx.save();
    // 3. 半透明深色磨砂玻璃面板（rgba(14,22,34,0.58) + blur(10px) + 1px 细高光边 + 底部极淡暖红热力渐变）
    var breath = 0.88 + 0.12 * Math.sin((t || 0) * 1.4);
    kolaFrostedPanel(wx, wy, ww, wh, {
      mode: "dark",
      alpha: 0.58,
      blur: 10,
      radius: 14,
      accentCol: accentCol,
      sideBar: "top",
      heatGlow: Math.max(0.18, heatGlow) * breath
    });

    // 悬浮窗中文标题眉（去装饰性英文，清晰简短高对比）+ 右上状态胶囊
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 21px " + FONT; ctx.fillStyle = "#F8FAFC";
    ctx.fillText(opts.winTitle || (crustMode ? "大陆地壳深度剖面（0–35 km）" : "科拉 SG-3 垂深剖面"), wx + 24, wy + 34);

    if (opts.statusText) {
      var stCol = opts.statusAccent || accentCol;
      var stInk = (stCol === AK.crimson || stCol === AK.crimsonLine) ? "#FF7A90" : ((stCol === AK.teal) ? "#67E8F9" : "#FDE047");
      ctx.font = "800 16px " + FONT;
      var stW = Math.round(ctx.measureText(opts.statusText).width + 28);
      var stX = wx + ww - stW - 22, stY = wy + 19;
      ctx.fillStyle = "rgba(15,23,42,0.62)";
      ctx.strokeStyle = stInk; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.roundRect(stX, stY, stW, 30, 15); ctx.fill(); ctx.stroke();
      ctx.fillStyle = stInk; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(opts.statusText, stX + stW / 2, stY + 15.5);
    }

    // 内部剖面绘图区（左侧 116px 刻度区防放大后裁切，右侧有温度条时留足 144px 确保 20px 180℃ 宽松不贴边）
    var innerX = wx + (showRuler ? 116 : 24);
    var innerW = wx + ww - innerX - (opts.showTempBar ? 144 : 26);
    var span = yBot - ySurf;
    var kmToY = function (km) { return ySurf + (km / maxDepthKm) * span; };

    // 4. 极淡半透明内部地层分区（让底下模糊卫星地形隐约透出，底部保留极淡暖红热力）
    ctx.save();
    ctx.beginPath(); ctx.roundRect(innerX, ySurf, innerW, span, 8); ctx.clip();
    var innerBg = ctx.createLinearGradient(0, ySurf, 0, yBot);
    innerBg.addColorStop(0, "rgba(8,15,26,0.22)");
    innerBg.addColorStop(0.62, "rgba(12,20,32,0.26)");
    innerBg.addColorStop(1, "rgba(127,29,29," + (0.14 + 0.16 * Math.max(0.15, heatGlow) * breath).toFixed(3) + ")");
    ctx.fillStyle = innerBg;
    ctx.fillRect(innerX, ySurf, innerW, span);

    // 柔和地层分界细线
    var layerMarks = crustMode ? [7, 20, 35] : [2.0, 7.0, 12.2];
    ctx.strokeStyle = "rgba(255,255,255,0.12)"; ctx.lineWidth = 1.0;
    layerMarks.forEach(function (km) {
      var ly = Math.round(kmToY(km));
      if (ly > ySurf + 8 && ly < yBot - 8) {
        ctx.beginPath(); ctx.moveTo(innerX, ly); ctx.lineTo(innerX + innerW, ly); ctx.stroke();
      }
    });
    ctx.restore();

    // 剖面区细高光框 + 反白地表基准线
    ctx.strokeStyle = "rgba(255,255,255,0.20)"; ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.roundRect(innerX, ySurf, innerW, span, 8); ctx.stroke();
    ctx.strokeStyle = "rgba(255,255,255,0.88)"; ctx.lineWidth = 2.2;
    ctx.beginPath(); ctx.moveTo(innerX, ySurf); ctx.lineTo(innerX + innerW, ySurf); ctx.stroke();

    // 5. 左侧反白深度刻度尺（提亮至 #FFFFFF + 放大至 18px，116px 安全内边距确保绝不裁切）
    if (showRuler) {
      var rulerX = innerX - 10;
      var ticks = opts.rulerTicks || (crustMode ? [0, 10, 20, 35] : [0, 3.0, 7.0, 10.0, 12.0, 15.0]);
      ctx.font = "800 18px Consolas,monospace";
      ctx.textAlign = "right"; ctx.textBaseline = "middle";
      ticks.forEach(function (km) {
        var ty = Math.round(kmToY(km));
        ctx.strokeStyle = "rgba(255,255,255,0.68)"; ctx.lineWidth = 1.6;
        ctx.beginPath(); ctx.moveTo(innerX - 7, ty); ctx.lineTo(innerX + 4, ty); ctx.stroke();
        ctx.strokeStyle = "rgba(255,255,255,0.12)"; ctx.lineWidth = 1.0; ctx.setLineDash([4, 5]);
        ctx.beginPath(); ctx.moveTo(innerX + 6, ty); ctx.lineTo(innerX + innerW - 6, ty); ctx.stroke();
        ctx.setLineDash([]);
        ctx.fillStyle = "#FFFFFF";
        var lbl = (km === 0 || crustMode) ? (km + " km") : (km.toFixed(1) + " km");
        ctx.fillText(lbl, rulerX, ty + 1);
      });
    }

    // 6. 可选右侧内置 180℃ 温度条（放大提亮至 20px #FF7A90，左移留足 >=36px 右内边距不贴边）
    if (opts.showTempBar) {
      var barX = innerX + innerW + 22;
      var barW = 15;
      var tProg = opts.tempProg != null ? clamp(opts.tempProg, 0, 1) : 1.0;
      var tg = ctx.createLinearGradient(0, ySurf, 0, yBot);
      tg.addColorStop(0, "#67E8F9");
      tg.addColorStop(0.55, "#FDE047");
      tg.addColorStop(1, "#FF6B81");
      ctx.fillStyle = "rgba(255,255,255,0.14)";
      ctx.beginPath(); ctx.roundRect(barX, ySurf, barW, span, 7); ctx.fill();
      var fillH = Math.round(span * (11882 / 15000) * tProg);
      ctx.fillStyle = tg;
      ctx.beginPath(); ctx.roundRect(barX, ySurf, barW, fillH, 7); ctx.fill();
      ctx.strokeStyle = "rgba(255,255,255,0.40)"; ctx.lineWidth = 1.3;
      ctx.beginPath(); ctx.roundRect(barX, ySurf, barW, span, 7); ctx.stroke();
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.font = "800 16px Consolas,monospace"; ctx.fillStyle = "#F1F5F9";
      ctx.fillText("0℃", barX + barW / 2, ySurf - 18);
      var y180 = Math.round(ySurf + span * (11882 / 15000));
      ctx.strokeStyle = "#FF7A90"; ctx.lineWidth = 2.4;
      ctx.beginPath(); ctx.moveTo(barX - 4, y180); ctx.lineTo(barX + barW + 6, y180); ctx.stroke();
      ctx.textAlign = "left";
      ctx.font = "900 20px Consolas,monospace"; ctx.fillStyle = "#FF7A90";
      ctx.fillText("180℃", barX + barW + 10, y180 + 1);
    }

    ctx.restore();
    return { wx: wx, wy: wy, ww: ww, wh: wh, innerX: innerX, innerW: innerW, ySurf: ySurf, yBot: yBot };
  }

  // 统一钻井坐标系单一参数源（所有直管剖面镜全程锁死 0–15 km、固定顶底与管径，杜绝切镜跳动与粗细变化）
  var KOLA_SHAFT_SPEC = {
    maxDepthKm: 15.0,
    topY: 225,
    bottomY: 820,
    rigScale: 0.45,
    pipeHalf: 11,
    bitScale: 1.16,
    centerShaftX: 960,
    rightShaftX: 1410
  };

  // 居中大画幅主舞台（宽 1480px ≈ 77% 屏宽，垫轻度压暗的同源卫星底图，打破全集右小窗单调）
  function kolaCenterStageBg(opts, t) {
    opts = opts || {};
    var pVal = opts.p != null ? opts.p : 0;
    if (!opts.skipMapBg) {
      aralBg(pVal, t);
    }
    ctx.save();
    ctx.fillStyle = "rgba(6,12,22,0.34)";
    ctx.fillRect(0, 0, W, H);
    ctx.restore();

    var wx = opts.winX != null ? opts.winX : 220;
    var wy = opts.winY != null ? opts.winY : 104;
    var ww = opts.winW != null ? opts.winW : 1480;
    var ySurf = opts.ySurf != null ? opts.ySurf : KOLA_SHAFT_SPEC.topY;
    var yBot = opts.yBot != null ? opts.yBot : KOLA_SHAFT_SPEC.bottomY;
    var wh = opts.winH != null ? opts.winH : (yBot - wy + 34);
    var heatGlow = opts.heatGlow || 0;
    var showRuler = opts.showRuler !== false;
    var showTempBar = !!opts.showTempBar;
    var accentCol = opts.accent || (heatGlow > 0.65 ? "#FF7A90" : "#FDE047");

    ctx.save();
    var breath = 0.88 + 0.12 * Math.sin((t || 0) * 1.4);
    kolaFrostedPanel(wx, wy, ww, wh, {
      mode: "dark",
      alpha: 0.62,
      blur: 12,
      radius: 16,
      accentCol: accentCol,
      sideBar: "top",
      heatGlow: Math.max(0.16, heatGlow) * breath
    });

    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 22px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText(opts.winTitle || "科拉 SG-3 垂深剖面", wx + 28, wy + 34);

    if (opts.statusText) {
      var stCol = opts.statusAccent || accentCol;
      var stInk = (stCol === AK.crimson || stCol === AK.crimsonLine || stCol === "#FF7A90") ? "#FF7A90" : ((stCol === AK.teal || stCol === "#67E8F9") ? "#67E8F9" : "#FDE047");
      ctx.font = "800 17px " + FONT;
      var stW = Math.round(ctx.measureText(opts.statusText).width + 30);
      var stX = wx + ww - stW - 26, stY = wy + 19;
      ctx.fillStyle = "rgba(15,23,42,0.65)";
      ctx.strokeStyle = stInk; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.roundRect(stX, stY, stW, 30, 15); ctx.fill(); ctx.stroke();
      ctx.fillStyle = stInk; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(opts.statusText, stX + stW / 2, stY + 15.5);
    }

    var innerX = wx + (showRuler ? 118 : 28);
    var innerW = wx + ww - innerX - (showTempBar ? 148 : 28);
    var span = yBot - ySurf;
    var maxDepthKm = KOLA_SHAFT_SPEC.maxDepthKm;
    var kmToY = function (km) { return ySurf + (km / maxDepthKm) * span; };

    if (!opts.customInterior) {
      ctx.save();
      ctx.beginPath(); ctx.roundRect(innerX, ySurf, innerW, span, 10); ctx.clip();
      var innerBg = ctx.createLinearGradient(0, ySurf, 0, yBot);
      innerBg.addColorStop(0, "rgba(8,15,26,0.26)");
      innerBg.addColorStop(0.62, "rgba(12,20,32,0.30)");
      innerBg.addColorStop(1, "rgba(127,29,29," + (0.14 + 0.18 * Math.max(0.15, heatGlow) * breath).toFixed(3) + ")");
      ctx.fillStyle = innerBg;
      ctx.fillRect(innerX, ySurf, innerW, span);

      ctx.strokeStyle = "rgba(255,255,255,0.12)"; ctx.lineWidth = 1.0;
      [2.0, 7.0, 12.2].forEach(function (km) {
        var ly = Math.round(kmToY(km));
        ctx.beginPath(); ctx.moveTo(innerX, ly); ctx.lineTo(innerX + innerW, ly); ctx.stroke();
      });
      ctx.restore();

      ctx.strokeStyle = "rgba(255,255,255,0.20)"; ctx.lineWidth = 1.2;
      ctx.beginPath(); ctx.roundRect(innerX, ySurf, innerW, span, 10); ctx.stroke();
      ctx.strokeStyle = "rgba(255,255,255,0.88)"; ctx.lineWidth = 2.2;
      ctx.beginPath(); ctx.moveTo(innerX, ySurf); ctx.lineTo(innerX + innerW, ySurf); ctx.stroke();

      if (showRuler) {
        var rulerX = innerX - 10;
        ctx.font = "800 18px Consolas,monospace";
        ctx.textAlign = "right"; ctx.textBaseline = "middle";
        [0, 3.0, 7.0, 10.0, 12.0, 15.0].forEach(function (km) {
          var ty = Math.round(kmToY(km));
          ctx.strokeStyle = "rgba(255,255,255,0.68)"; ctx.lineWidth = 1.6;
          ctx.beginPath(); ctx.moveTo(innerX - 7, ty); ctx.lineTo(innerX + 4, ty); ctx.stroke();
          ctx.strokeStyle = "rgba(255,255,255,0.10)"; ctx.lineWidth = 1.0; ctx.setLineDash([4, 5]);
          ctx.beginPath(); ctx.moveTo(innerX + 6, ty); ctx.lineTo(innerX + innerW - 6, ty); ctx.stroke();
          ctx.setLineDash([]);
          ctx.fillStyle = "#FFFFFF";
          ctx.fillText(km === 0 ? "0 km" : (km.toFixed(1) + " km"), rulerX, ty + 1);
        });
      }

      if (showTempBar) {
        var barX = innerX + innerW + 24;
        var barW = 16;
        var tProg = opts.tempProg != null ? clamp(opts.tempProg, 0, 1) : 1.0;
        var tg = ctx.createLinearGradient(0, ySurf, 0, yBot);
        tg.addColorStop(0, "#67E8F9");
        tg.addColorStop(0.55, "#FDE047");
        tg.addColorStop(1, "#FF6B81");
        ctx.fillStyle = "rgba(255,255,255,0.14)";
        ctx.beginPath(); ctx.roundRect(barX, ySurf, barW, span, 8); ctx.fill();
        var fillH = Math.round(span * (11882 / 15000) * tProg);
        ctx.fillStyle = tg;
        ctx.beginPath(); ctx.roundRect(barX, ySurf, barW, fillH, 8); ctx.fill();
        ctx.strokeStyle = "rgba(255,255,255,0.40)"; ctx.lineWidth = 1.3;
        ctx.beginPath(); ctx.roundRect(barX, ySurf, barW, span, 8); ctx.stroke();
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.font = "800 16px Consolas,monospace"; ctx.fillStyle = "#F1F5F9";
        ctx.fillText("0℃", barX + barW / 2, ySurf - 18);
        var y180 = Math.round(ySurf + span * (11882 / 15000));
        ctx.strokeStyle = "#FF7A90"; ctx.lineWidth = 2.4;
        ctx.beginPath(); ctx.moveTo(barX - 4, y180); ctx.lineTo(barX + barW + 6, y180); ctx.stroke();
        ctx.textAlign = "left";
        ctx.font = "900 20px Consolas,monospace"; ctx.fillStyle = "#FF7A90";
        ctx.fillText("180℃", barX + barW + 10, y180 + 1);
      }
    }

    ctx.restore();
    return { wx: wx, wy: wy, ww: ww, wh: wh, innerX: innerX, innerW: innerW, ySurf: ySurf, yBot: yBot, shaftX: KOLA_SHAFT_SPEC.centerShaftX };
  }

  // 复用 map_v4_s05.html 的「地球弧面 1/3 地壳切面」组件（零莫霍字样，清晰标注 1.92‰ / 约 0.19%，几何与文字锁死整数坐标防抖）
  function kolaEarthArcCutaway(win, p, t) {
    var x0 = Math.round(win.wx + 28), y0 = Math.round(win.wy + 68);
    var w0 = Math.round(win.ww - 56), h0 = Math.round(win.wh - 96);
    var arcCx = Math.round(x0 + w0 * 0.50);
    var arcR = 1420;
    var surfaceTopY = Math.round(y0 + 136);
    var arcCy = surfaceTopY + arcR;
    var crustThickPx = 156; // 固定整数像素，代表 35 km 大陆地壳（杜绝逐帧亚像素微移引发中文抖动）

    ctx.save();
    ctx.beginPath(); ctx.roundRect(x0, y0, w0, h0, 12); ctx.clip();

    // 深空微星背景
    var spG = ctx.createLinearGradient(0, y0, 0, y0 + h0);
    spG.addColorStop(0, "rgba(6,13,28,0.82)");
    spG.addColorStop(1, "rgba(15,27,48,0.86)");
    ctx.fillStyle = spG;
    ctx.fillRect(x0, y0, w0, h0);

    for (var i = 0; i < 42; i++) {
      var sx = x0 + rnd(i * 11 + 3) * w0;
      var sy = y0 + rnd(i * 17 + 7) * (h0 * 0.45);
      var sr = 0.9 + rnd(i * 23 + 1) * 1.5;
      var tw = 0.72 + 0.28 * Math.sin(t * (1.2 + rnd(i * 3) * 1.4) + i);
      ctx.fillStyle = "rgba(226,232,240," + ((0.28 + 0.44 * rnd(i * 5 + 2)) * tw).toFixed(2) + ")";
      ctx.beginPath(); ctx.arc(sx, sy, sr, 0, 7); ctx.fill();
    }

    // 外层大气蓝光弧边
    ctx.beginPath();
    ctx.arc(arcCx, arcCy, arcR + 18, Math.PI * 1.18, Math.PI * 1.82);
    ctx.strokeStyle = "rgba(103,232,249,0.34)";
    ctx.lineWidth = 26;
    ctx.stroke();

    // 35 km 大陆地壳弧形岩壳
    ctx.beginPath();
    ctx.arc(arcCx, arcCy, arcR, Math.PI * 1.16, Math.PI * 1.84);
    ctx.arc(arcCx, arcCy, arcR - crustThickPx, Math.PI * 1.84, Math.PI * 1.16, true);
    ctx.closePath();
    var crustG = ctx.createRadialGradient(arcCx, arcCy, arcR - crustThickPx, arcCx, arcCy, arcR);
    crustG.addColorStop(0, "#4B302C");
    crustG.addColorStop(0.55, "#334155");
    crustG.addColorStop(1, "#1E3A5F");
    ctx.fillStyle = crustG;
    ctx.fill();
    ctx.strokeStyle = "rgba(103,232,249,0.72)"; ctx.lineWidth = 2.2;
    ctx.stroke();

    // 35 km 以下炽热橙红上地幔（热辐射平滑呼吸）
    var glowR = Math.round(122 + 12 * Math.sin(t * 1.8));
    ctx.beginPath();
    ctx.arc(arcCx, arcCy, arcR - crustThickPx, Math.PI * 1.16, Math.PI * 1.84);
    ctx.lineTo(arcCx, arcCy);
    ctx.closePath();
    var mantleG = ctx.createRadialGradient(arcCx, arcCy, arcR - crustThickPx - 280, arcCx, arcCy, arcR - crustThickPx);
    mantleG.addColorStop(0, "rgb(255," + glowR + ",26)");
    mantleG.addColorStop(0.62, "#C8281E");
    mantleG.addColorStop(1, "#7A1618");
    ctx.fillStyle = mantleG;
    ctx.fill();

    // 地壳 / 地幔分界发光金虚线（绝无莫霍字样）
    ctx.beginPath();
    ctx.arc(arcCx, arcCy, arcR - crustThickPx, Math.PI * 1.20, Math.PI * 1.80);
    ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 2.4; ctx.setLineDash([10, 7]);
    ctx.stroke(); ctx.setLineDash([]);

    // 科拉 12,262 m 金针：从地表平滑下扎至 35 km 地壳的 1/3 后定格
    var needleFull = Math.round(crustThickPx * (12.262 / 35.0));
    var needleLen = needleFull * easeOutCubic(seg(p, 0.04, 0.34));
    ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 5.2; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(arcCx, surfaceTopY); ctx.lineTo(arcCx, surfaceTopY + needleLen); ctx.stroke();
    // 尖端微光脉冲
    var pulse = (t * 0.65) % 1;
    ctx.strokeStyle = "rgba(253,224,71," + ((1 - pulse) * 0.85).toFixed(2) + ")"; ctx.lineWidth = 2.2;
    ctx.beginPath(); ctx.arc(arcCx, surfaceTopY + needleLen, 8 + pulse * 26, 0, 7); ctx.stroke();
    ctx.fillStyle = "#FFFFFF";
    ctx.beginPath(); ctx.arc(arcCx, surfaceTopY + needleLen, 4.5, 0, 7); ctx.fill();

    // 弧面内清晰中文层级标注：全部锁死固定整数坐标（零位移、零亚像素微颤）
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 20px " + FONT; ctx.fillStyle = "#FDE047";
    ctx.fillText("科拉 12,262 m（仅划破地壳约 1/3）", arcCx + 28, surfaceTopY + needleFull);

    ctx.textAlign = "right";
    ctx.font = "800 18px " + FONT; ctx.fillStyle = "#E2E8F0";
    ctx.fillText("大陆地壳厚约 35 km", arcCx - 42, surfaceTopY + Math.round(crustThickPx * 0.52));

    ctx.textAlign = "center";
    ctx.font = "900 20px " + FONT; ctx.fillStyle = "#FDE047";
    ctx.fillText("地壳 / 地幔界线（~35 km）", arcCx, surfaceTopY + crustThickPx - 20);

    ctx.font = "900 24px " + FONT; ctx.fillStyle = "#FFE4E6";
    ctx.fillText("炽热地幔 · 人类至今从未触达", arcCx, surfaceTopY + crustThickPx + 82);

    // 右上角醒目比例卡片（1.92‰ / 约 0.19%，锁死整数像素）
    var bx = Math.round(x0 + w0 - 448), by = Math.round(y0 + 24), bw = 420, bh = 112;
    ctx.fillStyle = "rgba(10,18,30,0.78)";
    ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 1.6;
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 12); ctx.fill(); ctx.stroke();
    ctx.textAlign = "left";
    ctx.font = "900 30px " + FONT; ctx.fillStyle = "#FDE047";
    ctx.fillText("1.92‰（约 0.19%）", bx + 24, by + 42);
    ctx.font = "700 19px " + FONT; ctx.fillStyle = "#E2E8F0";
    ctx.fillText("不到地球半径（6,371 km）千分之二", bx + 24, by + 82);

    ctx.restore();
    ctx.save();
    ctx.strokeStyle = "rgba(255,255,255,0.20)"; ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.roundRect(x0, y0, w0, h0, 12); ctx.stroke();
    ctx.restore();
  }

  // 复用 map_v4_s03.html 的「显微放大镜 + 浮游微体化石与气泡动画」（支持自定义底标，供 S02E01/E03 复用）
  function kolaFossilMagnifier(srcX, srcY, cx, cy, r, t, alpha, caption) {
    if (alpha <= 0.02) return;
    ctx.save();
    ctx.globalAlpha = clamp(alpha, 0, 1);
    // 虚线引线从 6.0 km 井壁连向显微放大镜
    ctx.strokeStyle = "#67E8F9"; ctx.lineWidth = 2.0; ctx.setLineDash([6, 4]);
    ctx.beginPath(); ctx.moveTo(srcX, srcY); ctx.lineTo(cx - r, cy); ctx.stroke();
    ctx.setLineDash([]);

    // 圆形显微镜视野底色
    ctx.beginPath(); ctx.arc(cx, cy, r, 0, 7);
    ctx.fillStyle = "#071C24"; ctx.fill();
    ctx.save(); ctx.clip();

    // 显微镜十字刻度网格
    ctx.strokeStyle = "rgba(103,232,249,0.18)"; ctx.lineWidth = 1.1;
    for (var g = -100; g <= 100; g += 28) {
      ctx.beginPath(); ctx.moveTo(cx + g, cy - r); ctx.lineTo(cx + g, cy + r); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(cx - r, cy + g); ctx.lineTo(cx + r, cy + g); ctx.stroke();
    }

    // 9 颗动态飘动的远古浮游微体化石（带细胞核高光）+ 上升氢气微泡
    for (var i = 0; i < 9; i++) {
      var ang = rnd(i * 13 + 2) * Math.PI * 2 + t * 0.32 * (i % 2 ? 1 : -1);
      var dist = 18 + rnd(i * 19 + 5) * (r * 0.62);
      var mx = cx + Math.cos(ang) * dist;
      var my = cy + Math.sin(ang) * dist;
      var mr = 8 + rnd(i * 29 + 1) * 10;
      ctx.beginPath(); ctx.arc(mx, my, mr, 0, 7);
      ctx.fillStyle = i % 2 === 0 ? "rgba(103,232,249,0.34)" : "rgba(253,224,71,0.30)";
      ctx.fill();
      ctx.strokeStyle = i % 2 === 0 ? "#67E8F9" : "#FDE047"; ctx.lineWidth = 1.6;
      ctx.stroke();
      ctx.beginPath(); ctx.arc(mx + mr * 0.2, my - mr * 0.15, mr * 0.28, 0, 7);
      ctx.fillStyle = "#FFFFFF"; ctx.fill();
    }
    for (var b = 0; b < 8; b++) {
      var bp = (t * (0.45 + rnd(b * 7) * 0.35) + rnd(b * 11)) % 1;
      var bx = cx + (rnd(b * 5 + 3) - 0.5) * r * 1.25;
      var by = lerp(cy + r, cy - r, bp);
      ctx.strokeStyle = "rgba(103,232,249," + ((1 - bp) * 0.85).toFixed(2) + ")"; ctx.lineWidth = 1.6;
      ctx.beginPath(); ctx.arc(bx, by, 3 + bp * 5, 0, 7); ctx.stroke();
    }
    ctx.restore();

    // 显微镜镜框环 + 下方清晰中文标签
    ctx.beginPath(); ctx.arc(cx, cy, r, 0, 7);
    ctx.strokeStyle = "#67E8F9"; ctx.lineWidth = 3.2; ctx.stroke();
    ctx.font = "900 20px " + FONT; ctx.fillStyle = "#67E8F9"; ctx.textAlign = "center";
    ctx.fillText(caption || "6 km 微体化石 + 异常氢气", cx, cy + r + 26);
    ctx.restore();
  }

  // 深色地质剖面专用井眼+钻杆+金青线+三牙轮钻头（立体岩石井壁套管 + 高对比金青双线）
  function kolaProfileShaft(x, yTop, yBot, drilledFrac, targetFrac, opts) {
    opts = opts || {};
    var dF = clamp(drilledFrac, 0, 1);
    var tF = clamp(targetFrac == null ? 1 : targetFrac, dF, 1);
    var yBit = lerp(yTop, yBot, dF);
    var yTgt = lerp(yTop, yBot, tF);
    var boreHalf = opts.boreHalf || 16;

    ctx.save();
    // 1. 已钻井眼开挖空腔（暗岩壁套管立体质感）
    if (dF > 0.002) {
      ctx.fillStyle = "rgba(6,10,18,0.88)";
      ctx.fillRect(x - boreHalf, yTop, boreHalf * 2, Math.max(4, yBit - yTop));
      ctx.strokeStyle = "rgba(148,163,184,0.42)"; ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(x - boreHalf, yTop); ctx.lineTo(x - boreHalf, yBit);
      ctx.moveTo(x + boreHalf, yTop); ctx.lineTo(x + boreHalf, yBit);
      ctx.stroke();
    }

    // 2. 未达目标青色虚线（手机端高对比亮青白 #67E8F9）
    if (tF > dF + 0.002) {
      ctx.lineCap = "round";
      ctx.strokeStyle = "rgba(103,232,249,0.28)"; ctx.lineWidth = 10; ctx.setLineDash([10, 8]);
      ctx.beginPath(); ctx.moveTo(x, yBit); ctx.lineTo(x, yTgt); ctx.stroke();
      ctx.strokeStyle = "#67E8F9"; ctx.lineWidth = 4.8;
      ctx.beginPath(); ctx.moveTo(x, yBit); ctx.lineTo(x, yTgt); ctx.stroke();
      ctx.setLineDash([]);
      ctx.strokeStyle = "#67E8F9"; ctx.lineWidth = 3.2;
      ctx.beginPath(); ctx.moveTo(x - 26, yTgt); ctx.lineTo(x + 26, yTgt); ctx.stroke();
    }

    // 3. 已钻金线 + 中央钢质钻杆高光
    if (dF > 0.001) {
      ctx.lineCap = "round";
      ctx.strokeStyle = "rgba(251,191,36,0.28)"; ctx.lineWidth = 13;
      ctx.beginPath(); ctx.moveTo(x, yTop); ctx.lineTo(x, yBit); ctx.stroke();
      ctx.strokeStyle = "#F59E0B"; ctx.lineWidth = 6.2;
      ctx.beginPath(); ctx.moveTo(x, yTop); ctx.lineTo(x, yBit); ctx.stroke();
      ctx.strokeStyle = "#FEF3C7"; ctx.lineWidth = 2.0;
      ctx.beginPath(); ctx.moveTo(x, yTop); ctx.lineTo(x, yBit); ctx.stroke();
    }

    // 4. 井口钢套管法兰
    ctx.fillStyle = "#E2E8F0"; ctx.strokeStyle = "#0F172A"; ctx.lineWidth = 2;
    ctx.fillRect(x - 22, yTop - 4, 44, 9); ctx.strokeRect(x - 22, yTop - 4, 44, 9);

    // 5. 钻头或封存铁盖
    if (opts.sealedCap) {
      ctx.fillStyle = "#334155"; ctx.strokeStyle = "#FBBF24"; ctx.lineWidth = 2.8;
      ctx.fillRect(x - 24, yBit - 7, 48, 14); ctx.strokeRect(x - 24, yBit - 7, 48, 14);
      // 螺栓细节
      ctx.fillStyle = "#F8FAFC";
      [-14, 0, 14].forEach(function (dx) { ctx.beginPath(); ctx.arc(x + dx, yBit, 2.2, 0, 7); ctx.fill(); });
    } else if (opts.showBit !== false) {
      ks2DrillBit(x, yBit + 6, opts.bitScale || 1.24, opts.rotSec || 0, opts.heatGlow || 0);
    }
    ctx.restore();
    return { x: x, yTop: yTop, yBot: yBot, yBit: yBit, yTgt: yTgt };
  }

  // ----------------------------------------------------------------------------
  // S02E01 定稿 18 镜组件（EP12 v4 亮色真卫星地图 + 悬浮圆角白底剖面窗 + 白底深字卡）
  // ----------------------------------------------------------------------------

  // 镜1（0.0–5.1s）：前 3 秒居中强聚焦（快速下扎 12,262 m + 大字）→ 00:03.2–00:05.1 平滑收敛为「左地图锚点 + 右悬浮窗」
  DRAW.kola_s2_hook = function (p, t) {
    var plunge = easeOutCubic(seg(p, 0.02, 0.42));
    var conv = easeOutCubic(seg(p, 0.62, 0.96));
    var dNow = lerp(1200, 12262, plunge);

    aralBg(p, t);
    // 前 3 秒居中强聚焦时轻压暗四周底图，收敛时自然亮出完整巴伦支海海岸线与 SG-3 红点
    if (conv < 0.99) {
      ctx.save();
      ctx.fillStyle = "rgba(6,12,22," + (0.34 * (1 - conv)).toFixed(3) + ")";
      ctx.fillRect(0, 0, W, H);
      ctx.restore();
    }

    var wx = Math.round(lerp(220, 1010, conv));
    var wy = Math.round(lerp(104, 112, conv));
    var ww = Math.round(lerp(1480, 780, conv));
    var yTop = KOLA_SHAFT_SPEC.topY, yBot = KOLA_SHAFT_SPEC.bottomY;
    var sx = Math.round(lerp(KOLA_SHAFT_SPEC.centerShaftX, KOLA_SHAFT_SPEC.rightShaftX, conv));

    var win = kolaDarkProfileBg({
      p: p,
      skipMapBg: true,
      anchorToMap: conv > 0.35,
      winX: wx, winY: wy, winW: ww,
      ySurf: yTop, yBot: yBot,
      maxDepthKm: KOLA_SHAFT_SPEC.maxDepthKm,
      heatGlow: 0.52 + 0.25 * plunge,
      showRuler: true,
      winTitle: "科拉 SG-3 垂深剖面",
      statusText: "垂深进度 82%",
      statusAccent: AK.amber
    }, t);

    var yBit = Math.round(lerp(yTop, yBot, dNow / 15000));
    var yEverest = Math.round(lerp(yTop, yBot, 8848 / 15000));

    ctx.save();
    ctx.beginPath(); ctx.roundRect(win.innerX, yTop, win.innerW, yBot - yTop, 8); ctx.clip();
    var barX = Math.round(lerp(win.innerX + 240, win.innerX + 150, conv));
    ctx.font = "800 16px " + FONT; ctx.fillStyle = "#F1F5F9"; ctx.textAlign = "left";
    ctx.fillText("海平面 / 地表 0 m", win.innerX + 14, yTop + 20);

    ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 2.2;
    ctx.beginPath(); ctx.moveTo(barX, yTop + 4); ctx.lineTo(barX, yEverest); ctx.stroke();
    ctx.beginPath();
    ctx.moveTo(barX - 11, yTop + 4); ctx.lineTo(barX + 11, yTop + 4);
    ctx.moveTo(barX - 16, yEverest); ctx.lineTo(barX + 16, yEverest);
    ctx.stroke();
    ctx.strokeStyle = "rgba(255,255,255,0.44)"; ctx.lineWidth = 1.6; ctx.setLineDash([5, 5]);
    ctx.beginPath(); ctx.moveTo(barX + 18, yEverest); ctx.lineTo(sx - 20, yEverest); ctx.stroke();
    ctx.setLineDash([]);
    ctx.font = "900 19px " + FONT; ctx.fillStyle = "#FFFFFF"; ctx.textAlign = "center";
    ctx.fillText("珠峰 8,848 m 对比线", barX, yEverest + 28);

    // 钻头周围克制细环脉冲 + 暖色微光（无尖刺线）
    var glowR = ctx.createRadialGradient(sx, yBit, 8, sx, yBit, 82);
    glowR.addColorStop(0, "rgba(253,224,71,0.40)");
    glowR.addColorStop(0.55, "rgba(239,68,68,0.22)");
    glowR.addColorStop(1, "rgba(239,68,68,0)");
    ctx.fillStyle = glowR;
    ctx.beginPath(); ctx.arc(sx, yBit, 82, 0, 7); ctx.fill();
    for (var ring = 0; ring < 2; ring++) {
      var rp = (t * 0.55 + ring * 0.5) % 1;
      ctx.strokeStyle = "rgba(255,122,144," + ((1 - rp) * 0.62).toFixed(2) + ")";
      ctx.lineWidth = 2.0;
      ctx.beginPath(); ctx.arc(sx, yBit + 4, 24 + rp * 44, 0, 7); ctx.stroke();
    }
    ctx.restore();

    ks2Derrick(sx, yTop - 2, KOLA_SHAFT_SPEC.rigScale, 1.0);
    var shaft = kolaProfileShaft(sx, yTop, yBot, dNow / 15000, 1.0, {
      bitScale: KOLA_SHAFT_SPEC.bitScale,
      rotSec: lerp(t * 2.4, 0, plunge),
      heatGlow: 0.78,
      boreHalf: KOLA_SHAFT_SPEC.pipeHalf
    });
    ctx.save();
    ctx.font = "900 20px Consolas,monospace"; ctx.fillStyle = "#FDE047"; ctx.textAlign = "left";
    ctx.fillText(fmt(dNow) + " m", sx + 38, shaft.yBit - 2);
    ctx.restore();

    // 大字卡随收敛平滑从居中偏右过渡到左侧 SG-3 锚点旁
    var cardX = Math.round(lerp(1060, 135, conv));
    var cardY = Math.round(lerp(360, 336, conv));
    var sitePt = mapProject(KOLA_SITE);
    ep12CardCallout(conv > 0.55 ? sitePt : null, cardX, cardY, "12,262米 · 石头堵洞", "流动岩层向内合拢 · 钻头被活活夹住", AK.amberLine, ease(seg(p, 0.04, 0.16)), {
      kicker: "",
      mainFs: 34,
      subFs: 20
    });
    kolaEp12Chrome(false);
  };

  // 镜2（5.1–15.3s · 左地图+右小窗 #1/2）：无红色挤压箭头（去重：挤压箭头仅留 6-1 高潮），专注深部热色带渐深
  DRAW.kola_s2_heat_squeeze = function (p, t) {
    var heatLvl = lerp(0.45, 0.98, ease(seg(p, 0.12, 0.80)));
    var yTop = KOLA_SHAFT_SPEC.topY, yBot = KOLA_SHAFT_SPEC.bottomY;
    var sx = KOLA_SHAFT_SPEC.rightShaftX;
    var win = kolaDarkProfileBg({
      p: p,
      winX: 1010, winY: 112, winW: 780,
      ySurf: yTop, yBot: yBot,
      maxDepthKm: KOLA_SHAFT_SPEC.maxDepthKm,
      heatGlow: heatLvl,
      showRuler: true,
      winTitle: "深部高温岩层软化",
      statusText: "高温软化",
      statusAccent: AK.crimsonLine
    }, t);
    var yHot0 = Math.round(lerp(yTop, yBot, 8500 / 15000));
    var yBit = Math.round(lerp(yTop, yBot, 12262 / 15000));

    ctx.save();
    ctx.beginPath(); ctx.roundRect(win.innerX, yTop, win.innerW, yBot - yTop, 8); ctx.clip();
    var hotG = ctx.createLinearGradient(0, yHot0, 0, yBot);
    hotG.addColorStop(0, "rgba(220,38,38,0)");
    hotG.addColorStop(0.55, "rgba(220,38,38," + (0.28 * heatLvl).toFixed(2) + ")");
    hotG.addColorStop(1, "rgba(251,146,60," + (0.34 * heatLvl).toFixed(2) + ")");
    ctx.fillStyle = hotG;
    ctx.fillRect(win.innerX, yHot0, win.innerW, yBot - yHot0);
    // 柔和热力等温光环（不画红色挤压箭头，避免与 6-1 重复）
    for (var ring = 0; ring < 3; ring++) {
      var rp = (t * 0.45 + ring * 0.33) % 1;
      ctx.strokeStyle = "rgba(255,122,144," + ((1 - rp) * 0.48).toFixed(2) + ")";
      ctx.lineWidth = 1.8;
      ctx.beginPath(); ctx.arc(sx, yBit, 24 + rp * 75, 0, 7); ctx.stroke();
    }
    ctx.restore();

    ks2Derrick(sx, yTop - 2, KOLA_SHAFT_SPEC.rigScale, 1.0);
    kolaProfileShaft(sx, yTop, yBot, 12262 / 15000, 1.0, {
      bitScale: KOLA_SHAFT_SPEC.bitScale,
      rotSec: lerp(t * 1.2, 0, ease(seg(p, 0.25, 0.85))),
      heatGlow: heatLvl,
      boreHalf: KOLA_SHAFT_SPEC.pipeHalf
    });

    var sitePt = mapProject(KOLA_SITE);
    ep12CardCallout(sitePt, 125, 330, "太热太挤", "不是钻头不够硬 · 石头软得像面团夹住钻头", AK.crimsonLine, ease(seg(p, 0.10, 0.28)), {
      kicker: "",
      mainFs: 36,
      subFs: 20
    });
    kolaEp12Chrome(false);
  };

  // 镜3（15.3–20.5s · 全屏真地图）：推进巴伦支海海岸线 + 180℃ 数字跳升（去重：温度曲线只在 01:47 出现）
  DRAW.kola_s2_geothermal = function (p, t) {
    aralBg(p, t);
    var sitePt = mapProject(KOLA_SITE);
    aralRadarPin(KOLA_SITE, AK.crimsonLine, t, 1.0);
    aralHaloText("SG-3 科拉超深孔", sitePt.x, sitePt.y + 34, "800 18px " + FONT, "#F8FAFC", "center", "middle", 5.5, "rgba(10,18,30,0.82)");

    // 右侧醒目 180℃ 跳升数字磨砂卡（无折线图，防与 5-2 重复）
    var tempVal = Math.round(lerp(40, 180, easeOutCubic(seg(p, 0.08, 0.72))));
    var ca = ease(seg(p, 0.08, 0.24));
    if (ca > 0.02) {
      var bx = 1160, by = 290, bw = 540, bh = 230;
      ctx.save(); ctx.globalAlpha = ca;
      kolaFrostedPanel(bx, by, bw, bh, { mode: "dark", alpha: 0.62, blur: 10, radius: 14, accentCol: "#FF7A90", sideBar: "top", heatGlow: 0.45 });
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.font = "900 84px Consolas,monospace"; ctx.fillStyle = "#FF7A90";
      ctx.fillText(tempVal + "℃", bx + bw / 2, by + 92);
      ctx.font = "900 28px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("挖地下热水先算温度", bx + bw / 2, by + 162);
      ctx.font = "700 19px " + FONT; ctx.fillStyle = "#CBD5E1";
      ctx.fillText("深部地热与能源开发，绕不过这道热阻红线", bx + bw / 2, by + 198);
      ctx.restore();
    }
    kolaEp12Chrome(false);
  };

  // 镜4（20.5–28.1s · 全屏真地图）：北极圈 → 科拉半岛 → SG-3 井场锚点
  DRAW.kola_s2_locate = function (p, t) {
    aralBg(p, t);

    ctx.save();
    ctx.strokeStyle = "rgba(10,18,30,0.65)"; ctx.lineWidth = 5.0; ctx.setLineDash([12, 8]);
    ctx.beginPath();
    for (var lon = 14; lon <= 48; lon += 2) {
      var ap = mapProject([lon, 66.56]);
      if (lon === 14) ctx.moveTo(ap.x, ap.y); else ctx.lineTo(ap.x, ap.y);
    }
    ctx.stroke();
    ctx.strokeStyle = "#67E8F9"; ctx.lineWidth = 2.6;
    ctx.stroke();
    ctx.setLineDash([]);
    var arcMid = mapProject([34.5, 66.56]);
    if (arcMid.y > 110 && arcMid.y < 830 && arcMid.x > 120 && arcMid.x < 1780) {
      aralHaloText("北极圈 66.56°N", arcMid.x, arcMid.y - 20, "800 20px " + FONT, "#67E8F9", "center", "middle", 5.5, "rgba(10,18,30,0.82)");
    }

    var pArc = mapProject([33.2, 66.56]);
    var site = mapProject(KOLA_SITE);
    var routeP = easeOutCubic(seg(p, 0.08, 0.56));
    var rx = lerp(pArc.x, site.x, routeP), ry = lerp(pArc.y, site.y, routeP);
    ctx.strokeStyle = "rgba(10,18,30,0.65)"; ctx.lineWidth = 5.4;
    ctx.beginPath(); ctx.moveTo(pArc.x, pArc.y); ctx.lineTo(rx, ry); ctx.stroke();
    ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 3.0;
    ctx.beginPath(); ctx.moveTo(pArc.x, pArc.y); ctx.lineTo(rx, ry); ctx.stroke();
    ctx.restore();

    aralRadarPin(KOLA_SITE, AK.crimsonLine, t, ease(seg(p, 0.16, 0.36)));
    ks2Derrick(site.x, site.y - 4, lerp(0.42, 0.62, ease(seg(p, 0.25, 0.80))), ease(seg(p, 0.25, 0.45)));

    ep12CardCallout(site, 1140, 260, "科拉半岛 SG-3", "1970.05.24 开钻 · 北极圈边缘", AK.amberLine, ease(seg(p, 0.16, 0.36)), {
      kicker: "",
      mainFs: 34,
      subFs: 20
    });
    kolaEp12Chrome(false);
  };

  // 镜5（28.1–39.5s · 居中大画幅主舞台）：连续下钻 0 → 5,800 m，统一 0–15 km 坐标系
  DRAW.kola_s2_target_15k = function (p, t) {
    var dNow = lerp(0, 5800, easeOutCubic(seg(p, 0.06, 0.90)));
    var tgt = lerp(7000, 15000, easeOutCubic(seg(p, 0.32, 0.72)));
    var win = kolaCenterStageBg({
      p: p,
      heatGlow: 0.22,
      winTitle: "1974 目标升级 · 15,000 m",
      statusText: "当前钻深 " + fmt(dNow) + " m",
      statusAccent: "#FDE047"
    }, t);
    var sx = win.shaftX, yTop = win.ySurf, yBot = win.yBot;
    var y7k = Math.round(lerp(yTop, yBot, 7000 / 15000));

    ctx.save();
    ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 2.2; ctx.setLineDash([8, 6]);
    ctx.beginPath(); ctx.moveTo(win.innerX + 12, y7k); ctx.lineTo(win.innerX + win.innerW - 12, y7k); ctx.stroke();
    ctx.setLineDash([]);
    ctx.font = "900 19px Consolas,monospace"; ctx.fillStyle = "#FDE047"; ctx.textAlign = "right";
    ctx.fillText("初期目标 7,000 m", win.innerX + win.innerW - 18, y7k - 18);
    ctx.restore();

    ks2Derrick(sx, yTop - 2, KOLA_SHAFT_SPEC.rigScale, 1.0);
    kolaProfileShaft(sx, yTop, yBot, dNow / 15000, tgt / 15000, { bitScale: KOLA_SHAFT_SPEC.bitScale, rotSec: t * 2.3, boreHalf: KOLA_SHAFT_SPEC.pipeHalf });

    var ca = ease(seg(p, 0.34, 0.54));
    if (ca > 0.02) {
      var bx = 1135, by = 520, bw = 490, bh = 144;
      ctx.save(); ctx.globalAlpha = ca;
      kolaFrostedPanel(bx, by, bw, bh, { mode: "dark", alpha: 0.68, blur: 8, radius: 12, accentCol: "#67E8F9", sideBar: "left" });
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "900 34px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("目标 15,000 米", bx + 26, by + 52);
      ctx.font = "700 20px " + FONT; ctx.fillStyle = "#E2E8F0";
      ctx.fillText("换装乌拉尔 15,000 型钻机 · 誓穿大陆地壳", bx + 26, by + 102);
      ctx.restore();
    }
    kolaEp12Chrome(false);
  };

  // 镜6（39.5–54.3s · 居中大画幅主舞台）：连续下钻 5,800 → 7,600 m，7.0 km 地震波折返 + 左右双卡零遮挡
  DRAW.kola_s2_basalt_falsify = function (p, t) {
    var dNow = lerp(5800, 7600, easeOutCubic(seg(p, 0.06, 0.86)));
    var win = kolaCenterStageBg({
      p: p,
      heatGlow: 0.24,
      winTitle: "7.0 km 地震波折返实测",
      statusText: "当前钻深 " + fmt(dNow) + " m",
      statusAccent: "#FDE047"
    }, t);
    var sx = win.shaftX, yTop = win.ySurf, yBot = win.yBot;
    var y7k = Math.round(lerp(yTop, yBot, 7000 / 15000));

    ctx.save();
    ctx.beginPath(); ctx.roundRect(win.innerX, yTop, win.innerW, yBot - yTop, 10); ctx.clip();
    ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 2.8; ctx.setLineDash([8, 6]);
    ctx.beginPath(); ctx.moveTo(win.innerX + 10, y7k); ctx.lineTo(win.innerX + win.innerW - 10, y7k); ctx.stroke();
    ctx.setLineDash([]);
    for (var w = 0; w < 3; w++) {
      var wp = (t * 0.65 + w * 0.33) % 1;
      var rad = 28 + wp * 165;
      ctx.strokeStyle = "rgba(103,232,249," + ((1 - wp) * 0.78).toFixed(2) + ")";
      ctx.lineWidth = 2.6;
      ctx.beginPath(); ctx.arc(sx, y7k, rad, Math.PI * 1.12, Math.PI * 1.88); ctx.stroke();
    }
    ctx.font = "900 20px " + FONT; ctx.fillStyle = "#67E8F9"; ctx.textAlign = "right";
    ctx.fillText("地震波折返线 7.0 km", win.innerX + win.innerW - 18, y7k - 18);
    ctx.restore();

    ks2Derrick(sx, yTop - 2, KOLA_SHAFT_SPEC.rigScale, 1.0);
    kolaProfileShaft(sx, yTop, yBot, dNow / 15000, 1.0, { bitScale: KOLA_SHAFT_SPEC.bitScale, rotSec: t * 2.2, boreHalf: KOLA_SHAFT_SPEC.pipeHalf });

    // 左卡（舞台左区，远离中心井筒）：预期：玄武岩 + 右上角「实测证伪」红印章
    var leftA = ease(seg(p, 0.05, 0.16));
    var stampP = ease(seg(p, 0.34, 0.44));
    if (leftA > 0.02) {
      var lx = 395, ly = 330, lw = 430, lh = 148;
      ctx.save(); ctx.globalAlpha = leftA;
      kolaFrostedPanel(lx, ly, lw, lh, { mode: "dark", alpha: 0.72, blur: 8, radius: 12, accentCol: stampP > 0.1 ? "#FF7A90" : "#FDE047", sideBar: "left" });
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "900 34px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("预期：玄武岩", lx + 26, ly + 56);
      ctx.font = "700 20px " + FONT; ctx.fillStyle = "#E2E8F0";
      ctx.fillText("书上预测 7 公里下切换岩层", lx + 26, ly + 106);
      if (stampP > 0.02) {
        ctx.save();
        ctx.translate(lx + lw - 68, ly + 42);
        ctx.rotate(-0.14);
        ctx.scale(lerp(1.35, 1.0, stampP), lerp(1.35, 1.0, stampP));
        ctx.globalAlpha = leftA * stampP;
        ctx.fillStyle = "rgba(127,29,29,0.86)";
        ctx.strokeStyle = "#FF7A90"; ctx.lineWidth = 2.0;
        ctx.beginPath(); ctx.roundRect(-48, -16, 96, 32, 6); ctx.fill(); ctx.stroke();
        ctx.font = "900 16px " + FONT; ctx.fillStyle = "#FFE4E6";
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillText("实测证伪", 0, 1);
        ctx.restore();
      }
      ctx.restore();
    }

    // 右卡（舞台右区，对称错落）：实测：花岗岩
    var rightA = ease(seg(p, 0.45, 0.56));
    if (rightA > 0.02) {
      var rx = 1135, ry = 550, rw = 460, rh = 148;
      ctx.save(); ctx.globalAlpha = rightA;
      kolaFrostedPanel(rx, ry, rw, rh, { mode: "dark", alpha: 0.72, blur: 8, radius: 12, accentCol: "#FDE047", sideBar: "left" });
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "900 34px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("实测：花岗岩", rx + 26, ry + 56);
      ctx.font = "700 20px " + FONT; ctx.fillStyle = "#E2E8F0";
      ctx.fillText("钻头扎穿界线 · 高压变性未现玄武岩", rx + 26, ry + 106);
      ctx.restore();
    }
    kolaEp12Chrome(false);
  };

  // 镜7（54.3–61.7s · 居中大画幅主舞台）：地球弧面 1/3 切面（复用 map_v4_s05.html，1.92‰ / 约 0.19%，无莫霍）
  DRAW.kola_s2_crust_third = function (p, t) {
    var win = kolaCenterStageBg({
      p: p,
      customInterior: true,
      showRuler: false,
      heatGlow: 0.55,
      winTitle: "地球弧面尺度 · 只划破地壳约 1/3",
      statusText: "不到地球半径 1.92‰（约 0.19%）",
      statusAccent: "#FDE047"
    }, t);
    kolaEarthArcCutaway(win, p, t);
    kolaEp12Chrome(false);
  };

  // 镜8（61.7–71.7s · 居中大画幅主舞台）：连续下钻 7,600 → 8,400 m + map_v4_s03.html 6km 显微放大镜气泡动画
  DRAW.kola_s2_fossil_6km = function (p, t) {
    var dNow = lerp(7600, 8400, easeOutCubic(seg(p, 0.06, 0.88)));
    var win = kolaCenterStageBg({
      p: p,
      heatGlow: 0.30,
      winTitle: "6.0 km 深部微体化石与异常氢气",
      statusText: "当前钻深 " + fmt(dNow) + " m",
      statusAccent: "#67E8F9"
    }, t);
    var sx = win.shaftX, yTop = win.ySurf, yBot = win.yBot;
    var y6k = Math.round(lerp(yTop, yBot, 6000 / 15000));

    ks2Derrick(sx, yTop - 2, KOLA_SHAFT_SPEC.rigScale, 1.0);
    kolaProfileShaft(sx, yTop, yBot, dNow / 15000, 1.0, { bitScale: KOLA_SHAFT_SPEC.bitScale, rotSec: t * 1.6, boreHalf: KOLA_SHAFT_SPEC.pipeHalf });

    ctx.save();
    ctx.strokeStyle = "#67E8F9"; ctx.lineWidth = 2.8;
    ctx.beginPath(); ctx.arc(sx, y6k, 16 + Math.sin(t * 3.0) * 3.5, 0, 7); ctx.stroke();
    for (var b = 0; b < 18; b++) {
      var ph = (t * (0.45 + rnd(b) * 0.35) + rnd(b * 7)) % 1;
      var bx = sx + (rnd(b * 3 + 1) - 0.5) * 24;
      var by = lerp(y6k + 16, yTop - 10, ph);
      ctx.strokeStyle = "rgba(103,232,249," + ((1 - ph) * 0.92).toFixed(2) + ")";
      ctx.lineWidth = 2.0;
      ctx.beginPath(); ctx.arc(bx, by, 2.8 + ph * 5.0, 0, 7); ctx.stroke();
    }
    ctx.restore();

    // 复用 map_v4_s03.html 显微放大镜 + 动态浮游微体化石与上升气泡（替换旧小旋涡）
    var magA = ease(seg(p, 0.12, 0.34));
    kolaFossilMagnifier(sx + 20, y6k, 1345, 495, 114, t, magA);

    // 左侧简短结论卡（零遮挡）
    var ca = ease(seg(p, 0.16, 0.34));
    if (ca > 0.02) {
      var lx = 395, ly = 415, lw = 435, lh = 148;
      ctx.save(); ctx.globalAlpha = ca;
      kolaFrostedPanel(lx, ly, lw, lh, { mode: "dark", alpha: 0.72, blur: 8, radius: 12, accentCol: "#67E8F9", sideBar: "left" });
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "900 32px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("6公里 · 化石+氢气", lx + 26, ly + 56);
      ctx.font = "700 20px " + FONT; ctx.fillStyle = "#E2E8F0";
      ctx.fillText("远古浮游微体化石 · 泥浆沸腾带氢气", lx + 26, ly + 106);
      ctx.restore();
    }
    kolaEp12Chrome(false);
  };

  // 镜9（71.7–82.0s · 居中大画幅主舞台）：连续下钻 8,400 → 12,262 m 定格（零重置、零跳动）
  DRAW.kola_s2_record_12262 = function (p, t) {
    var moveP = easeOutCubic(seg(p, 0.04, 0.68));
    var dNow = lerp(8400, 12262, moveP);
    var locked = p >= 0.68;
    var win = kolaCenterStageBg({
      p: p,
      heatGlow: 0.55,
      winTitle: "1979–1989 垂深世界纪录",
      statusText: locked ? "定格 12,262 m" : ("下探 " + fmt(dNow) + " m"),
      statusAccent: "#FDE047"
    }, t);
    var sx = win.shaftX, yTop = win.ySurf, yBot = win.yBot;

    var y9583 = Math.round(lerp(yTop, yBot, 9583 / 15000));
    if (dNow >= 9200) {
      ctx.save();
      ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 2.2; ctx.setLineDash([7, 5]);
      ctx.beginPath(); ctx.moveTo(win.innerX + 12, y9583); ctx.lineTo(win.innerX + win.innerW - 12, y9583); ctx.stroke();
      ctx.setLineDash([]);
      ctx.font = "900 19px Consolas,monospace"; ctx.fillStyle = "#FDE047"; ctx.textAlign = "right";
      ctx.fillText("1979 破 9,583 m 世界第一", win.innerX + win.innerW - 18, y9583 - 18);
      ctx.restore();
    }

    ks2Derrick(sx, yTop - 2, KOLA_SHAFT_SPEC.rigScale, 1.0);
    var shaft = kolaProfileShaft(sx, yTop, yBot, dNow / 15000, 1.0, { bitScale: KOLA_SHAFT_SPEC.bitScale, rotSec: locked ? 0 : t * 2.4, boreHalf: KOLA_SHAFT_SPEC.pipeHalf });

    if (locked) {
      var ringP = easeOutCubic(seg(p, 0.68, 0.94));
      ctx.save();
      ctx.globalAlpha = 1 - ringP * 0.55;
      ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 3.2;
      ctx.beginPath(); ctx.arc(shaft.x, shaft.yBit + 10, 22 + ringP * 38, 0, 7); ctx.stroke();
      ctx.restore();
    }

    // 左侧大号独立滚动计数面板
    var lx = 395, ly = 395, lw = 440, lh = 175;
    ctx.save();
    kolaFrostedPanel(lx, ly, lw, lh, { mode: "dark", alpha: 0.72, blur: 8, radius: 12, accentCol: "#FDE047", sideBar: "left" });
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 54px Consolas,monospace"; ctx.fillStyle = "#FDE047";
    ctx.fillText(fmt(dNow) + " m", lx + 26, ly + 66);
    ctx.font = "900 26px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText(locked ? "第三孔垂深 · 锁定终深" : "金线持续下探中", lx + 26, ly + 128);
    ctx.restore();
    kolaEp12Chrome(false);
  };

  // 镜10（82.0–91.5s · 居中大画幅主舞台）：稳停 12,262 m，宽幅深部裂隙流体网络
  DRAW.kola_s2_deep_fluid = function (p, t) {
    var win = kolaCenterStageBg({
      p: p,
      heatGlow: 0.42,
      winTitle: "深部岩层裂隙流体通道",
      statusText: "回连 6 km 实证",
      statusAccent: "#67E8F9"
    }, t);
    var sx = win.shaftX, yTop = win.ySurf, yBot = win.yBot;
    var y6k = Math.round(lerp(yTop, yBot, 6000 / 15000));

    var fa = ease(seg(p, 0.08, 0.34));
    ctx.save();
    ctx.beginPath(); ctx.roundRect(win.innerX, yTop, win.innerW, yBot - yTop, 10); ctx.clip();
    ctx.globalAlpha = fa;
    var xL = win.innerX + 20, xR = win.innerX + win.innerW - 20;
    var channels = [
      [[xL, y6k - 26], [lerp(xL, sx, 0.48), y6k - 8], [sx, y6k]],
      [[sx, y6k], [lerp(sx, xR, 0.52), y6k + 20], [xR, y6k - 12]],
      [[xL + 24, y6k + 98], [lerp(xL, sx, 0.55), y6k + 72], [sx, y6k + 82]],
      [[sx, y6k + 138], [lerp(sx, xR, 0.48), y6k + 116], [xR - 14, y6k + 150]]
    ];
    channels.forEach(function (pts, idx) {
      ctx.strokeStyle = "rgba(103,232,249,0.24)"; ctx.lineWidth = 8; ctx.lineCap = "round"; ctx.lineJoin = "round";
      ctx.beginPath();
      pts.forEach(function (pt, k) { if (k === 0) ctx.moveTo(pt[0], pt[1]); else ctx.lineTo(pt[0], pt[1]); });
      ctx.stroke();
      ctx.strokeStyle = idx % 2 === 0 ? "#67E8F9" : "#2DD4BF"; ctx.lineWidth = 2.8;
      ctx.stroke();
      for (var m = 0; m < 4; m++) {
        var u = (t * 0.28 + idx * 0.19 + m * 0.25) % 1;
        var segIdx = Math.min(pts.length - 2, Math.floor(u * (pts.length - 1)));
        var localU = u * (pts.length - 1) - segIdx;
        var px = lerp(pts[segIdx][0], pts[segIdx + 1][0], localU);
        var py = lerp(pts[segIdx][1], pts[segIdx + 1][1], localU);
        ctx.fillStyle = "#FFFFFF";
        ctx.beginPath(); ctx.arc(px, py, 4.5, 0, 7); ctx.fill();
      }
    });
    ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 2.8;
    ctx.beginPath(); ctx.arc(sx, y6k, 18 + Math.sin(t * 2.8) * 3.5, 0, 7); ctx.stroke();
    ctx.restore();

    ks2Derrick(sx, yTop - 2, KOLA_SHAFT_SPEC.rigScale, 1.0);
    kolaProfileShaft(sx, yTop, yBot, 12262 / 15000, 1.0, { bitScale: KOLA_SHAFT_SPEC.bitScale, rotSec: t * 0.8, boreHalf: KOLA_SHAFT_SPEC.pipeHalf });

    var ca = ease(seg(p, 0.14, 0.34));
    if (ca > 0.02) {
      var rx = 1135, ry = 310, rw = 460, rh = 148;
      ctx.save(); ctx.globalAlpha = ca;
      kolaFrostedPanel(rx, ry, rw, rh, { mode: "dark", alpha: 0.72, blur: 8, radius: 12, accentCol: "#67E8F9", sideBar: "left" });
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "900 34px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("深部不是死石头", rx + 26, ry + 56);
      ctx.font = "700 20px " + FONT; ctx.fillStyle = "#E2E8F0";
      ctx.fillText("裂隙流体与生命痕迹 · 能藏到几公里深处", rx + 26, ry + 106);
      ctx.restore();
    }
    kolaEp12Chrome(false);
  };

  // 镜11（91.5–99.6s · 居中大画幅主舞台）：稳停 12,262 m 坐标系 + 高亮 11,882 m 180℃ 温度条
  DRAW.kola_s2_heat_180c = function (p, t) {
    var ha = ease(seg(p, 0.12, 0.52));
    var mercP = easeOutCubic(seg(p, 0.14, 0.72));
    var win = kolaCenterStageBg({
      p: p,
      heatGlow: 0.45 + 0.55 * ha,
      showTempBar: true,
      tempProg: mercP,
      winTitle: "1992 第四孔实测高温 · 180℃",
      statusText: "温度失控",
      statusAccent: "#FF7A90"
    }, t);
    var sx = win.shaftX, yTop = win.ySurf, yBot = win.yBot;
    var y11882 = Math.round(lerp(yTop, yBot, 11882 / 15000));

    ctx.save();
    ctx.beginPath(); ctx.roundRect(win.innerX, yTop, win.innerW, yBot - yTop, 10); ctx.clip();
    ctx.globalAlpha = ha;
    var yExp = Math.round(lerp(yTop, yBot, 9600 / 15000));
    ctx.strokeStyle = "rgba(226,232,240,0.65)"; ctx.lineWidth = 2.0; ctx.setLineDash([7, 5]);
    ctx.beginPath(); ctx.moveTo(win.innerX + 12, yExp); ctx.lineTo(win.innerX + win.innerW - 12, yExp); ctx.stroke();
    ctx.setLineDash([]);
    ctx.font = "800 18px Consolas,monospace"; ctx.fillStyle = "#E2E8F0"; ctx.textAlign = "right";
    ctx.fillText("原模型预期 ~100℃", win.innerX + win.innerW - 18, yExp - 16);

    for (var k = 0; k < 3; k++) {
      var yy = y11882 + 12 + k * 15;
      ctx.strokeStyle = k < 2 ? "#FF7A90" : "#FDE047";
      ctx.lineWidth = 2.8 - k * 0.4;
      ctx.beginPath();
      for (var dx = -160; dx <= 160; dx += 12) {
        var wy = yy + Math.sin(dx * 0.05 + t * 2.8 + k * 1.2) * 3.8;
        if (dx === -160) ctx.moveTo(sx + dx, wy); else ctx.lineTo(sx + dx, wy);
      }
      ctx.stroke();
    }
    ctx.restore();

    ks2Derrick(sx, yTop - 2, KOLA_SHAFT_SPEC.rigScale, 1.0);
    kolaProfileShaft(sx, yTop, yBot, 12262 / 15000, 1.0, { bitScale: KOLA_SHAFT_SPEC.bitScale, rotSec: t * 0.6, heatGlow: ha, boreHalf: KOLA_SHAFT_SPEC.pipeHalf });

    var ca = ease(seg(p, 0.20, 0.40));
    if (ca > 0.02) {
      var lx = 395, ly = 440, lw = 450, lh = 148;
      ctx.save(); ctx.globalAlpha = ca;
      kolaFrostedPanel(lx, ly, lw, lh, { mode: "dark", alpha: 0.72, blur: 8, radius: 12, accentCol: "#FF7A90", sideBar: "left" });
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "900 34px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("11,882米 · 180度", lx + 26, ly + 56);
      ctx.font = "700 20px " + FONT; ctx.fillStyle = "#E2E8F0";
      ctx.fillText("1992 第四孔实测温度 · 远超设计预期", lx + 26, ly + 106);
      ctx.restore();
    }
    kolaEp12Chrome(false);
  };

  // 镜12（99.6–106.8s）：地图飞德国定位转场 → 德国剖面与科拉深色磨砂并置对比
  DRAW.kola_s2_germany_ktb = function (p, t) {
    aralBg(p, t);
    var pKola = mapProject(KOLA_SITE);
    var pKtb = mapProject([12.12, 49.82]);

    var lp = easeOutCubic(seg(p, 0.08, 0.48));
    var qx = lerp(pKola.x, pKtb.x, lp), qy = lerp(pKola.y, pKtb.y, lp);
    ctx.save();
    ctx.strokeStyle = "rgba(10,18,30,0.65)"; ctx.lineWidth = 5.6; ctx.setLineDash([11, 7]);
    ctx.beginPath(); ctx.moveTo(pKola.x, pKola.y); ctx.lineTo(qx, qy); ctx.stroke();
    ctx.strokeStyle = "#FF7A90"; ctx.lineWidth = 3.0;
    ctx.beginPath(); ctx.moveTo(pKola.x, pKola.y); ctx.lineTo(qx, qy); ctx.stroke();
    ctx.setLineDash([]);
    ctx.restore();

    aralRadarPin(KOLA_SITE, AK.amberLine, t, 1.0);
    aralRadarPin([12.12, 49.82], AK.crimsonLine, t, ease(seg(p, 0.14, 0.34)));

    if (pKtb.x < 960) {
      aralHaloText("德国 KTB", pKtb.x, pKtb.y + 34, "900 20px " + FONT, "#FFFFFF", "center", "middle", 6, "rgba(10,18,30,0.82)");
    }
    if (pKola.x < 960) {
      aralHaloText("科拉 SG-3", pKola.x, pKola.y - 32, "900 20px " + FONT, "#FDE047", "center", "middle", 6, "rgba(10,18,30,0.82)");
    }

    var ca = ease(seg(p, 0.18, 0.38));
    if (ca > 0.02) {
      var cx0 = 1010, cy0 = 155, cw = 780, ch = 590;
      ctx.save(); ctx.globalAlpha = ca;
      kolaFrostedPanel(cx0, cy0, cw, ch, { mode: "dark", alpha: 0.58, blur: 10, radius: 14, accentCol: "#FF7A90", sideBar: "top", heatGlow: 0.35 });
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "800 18px " + FONT; ctx.fillStyle = "#FF7A90";
      ctx.fillText("德国 KTB vs 科拉 SG-3", cx0 + 34, cy0 + 34);
      ctx.font = "900 34px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("德国 9,101米 · 超260度", cx0 + 34, cy0 + 78);
      ctx.font = "700 20px " + FONT; ctx.fillStyle = "#E2E8F0";
      ctx.fillText("更浅却更热 · 井深并非决定温度的唯一因素", cx0 + 34, cy0 + 116);

      var ySurf = cy0 + 178, yMax = cy0 + 495, span = yMax - ySurf;
      ctx.strokeStyle = "rgba(255,255,255,0.82)"; ctx.lineWidth = 2.2;
      ctx.beginPath(); ctx.moveTo(cx0 + 46, ySurf); ctx.lineTo(cx0 + cw - 46, ySurf); ctx.stroke();
      ctx.font = "800 16px Consolas,monospace"; ctx.fillStyle = "#F1F5F9";
      ctx.fillText("地表 0 m", cx0 + 48, ySurf - 18);

      var xK = cx0 + 215, yKBot = ySurf + span * (11882 / 12500);
      ctx.fillStyle = "rgba(253,224,71,0.16)";
      ctx.fillRect(xK - 44, ySurf, 88, yKBot - ySurf);
      ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 8; ctx.lineCap = "round";
      ctx.beginPath(); ctx.moveTo(xK, ySurf); ctx.lineTo(xK, yKBot); ctx.stroke();
      ctx.fillStyle = "#FDE047"; ctx.beginPath(); ctx.arc(xK, yKBot, 7, 0, 7); ctx.fill();
      ctx.textAlign = "center";
      ctx.font = "900 22px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("科拉第四孔", xK, yMax + 28);
      ctx.font = "800 20px Consolas,monospace"; ctx.fillStyle = "#FDE047";
      ctx.fillText("11,882 m · 180℃", xK, yMax + 58);

      var xG = cx0 + 555, yGBot = ySurf + span * (9101 / 12500);
      var progG = easeOutCubic(seg(p, 0.22, 0.68));
      var curYG = lerp(ySurf + 20, yGBot, progG);
      ctx.fillStyle = "rgba(255,122,144,0.20)";
      ctx.fillRect(xG - 44, ySurf, 88, curYG - ySurf);
      ctx.strokeStyle = "#FF7A90"; ctx.lineWidth = 8;
      ctx.beginPath(); ctx.moveTo(xG, ySurf); ctx.lineTo(xG, curYG); ctx.stroke();
      ctx.fillStyle = "#FF7A90"; ctx.beginPath(); ctx.arc(xG, curYG, 7, 0, 7); ctx.fill();
      ctx.font = "900 22px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("德国超深孔 KTB", xG, yMax + 28);
      ctx.font = "800 20px Consolas,monospace"; ctx.fillStyle = "#FF7A90";
      ctx.fillText("更浅 2.7 km · 却高 80℃+", xG, yMax + 58);
      ctx.restore();
    }
    kolaEp12Chrome(false, "49.82°N, 12.12°E · KTB");
  };

  // 镜13（106.8–111.2s · 居中大画幅主舞台）：全片唯一的温度梯度曲线图（越深不一定越划算）
  DRAW.kola_s2_gradient_home = function (p, t) {
    var win = kolaCenterStageBg({
      p: p,
      customInterior: true,
      showRuler: false,
      heatGlow: 0.48,
      winTitle: "不同地区地温梯度对比 · 越深不一定越划算",
      statusText: "高梯度 vs 低梯度",
      statusAccent: "#FF7A90"
    }, t);

    var px0 = win.wx + 125, py0 = win.wy + 125, pw = win.ww - 210, ph = win.wh - 205;
    ctx.save();
    ctx.strokeStyle = "rgba(255,255,255,0.12)"; ctx.lineWidth = 1.2;
    for (var r = 0; r <= 4; r++) {
      var gy = py0 + (ph * r) / 4;
      ctx.beginPath(); ctx.moveTo(px0, gy); ctx.lineTo(px0 + pw, gy); ctx.stroke();
    }
    for (var c = 0; c <= 4; c++) {
      var gxx = px0 + (pw * c) / 4;
      ctx.beginPath(); ctx.moveTo(gxx, py0); ctx.lineTo(gxx, py0 + ph); ctx.stroke();
    }
    ctx.strokeStyle = "rgba(255,255,255,0.68)"; ctx.lineWidth = 2.2;
    ctx.beginPath(); ctx.moveTo(px0, py0); ctx.lineTo(px0, py0 + ph); ctx.lineTo(px0 + pw, py0 + ph); ctx.stroke();

    ctx.font = "800 18px Consolas,monospace"; ctx.fillStyle = "#FFFFFF";
    ctx.textAlign = "right";
    ["280℃", "210℃", "140℃", "70℃", "0℃"].forEach(function (lb, idx) {
      ctx.fillText(lb, px0 - 14, py0 + (ph * idx) / 4);
    });
    ctx.textAlign = "center";
    ["0 km", "2.5 km", "5.0 km", "7.5 km", "10.0 km"].forEach(function (lb, idx) {
      ctx.fillText(lb, px0 + (pw * idx) / 4, py0 + ph + 32);
    });

    var drawP = easeOutCubic(seg(p, 0.12, 0.78));
    var steepPts = [[0, 0.05], [0.25, 0.28], [0.50, 0.56], [0.75, 0.80], [0.92, 0.96]];
    var mildPts  = [[0, 0.05], [0.25, 0.16], [0.50, 0.28], [0.75, 0.42], [1.0,  0.58]];

    ctx.save();
    ctx.beginPath(); ctx.rect(px0, py0 - 8, pw * drawP + 4, ph + 16); ctx.clip();
    ctx.beginPath(); ctx.moveTo(px0, py0 + ph);
    steepPts.forEach(function (pt) { ctx.lineTo(px0 + pt[0] * pw, py0 + ph - pt[1] * ph); });
    ctx.lineTo(px0 + 0.92 * pw, py0 + ph); ctx.closePath();
    var gFill = ctx.createLinearGradient(0, py0, 0, py0 + ph);
    gFill.addColorStop(0, "rgba(255,107,129,0.34)");
    gFill.addColorStop(1, "rgba(255,107,129,0.02)");
    ctx.fillStyle = gFill; ctx.fill();

    ctx.strokeStyle = "#67E8F9"; ctx.lineWidth = 4.0; ctx.setLineDash([9, 6]);
    ctx.beginPath();
    mildPts.forEach(function (pt, idx) {
      var xx = px0 + pt[0] * pw, yy = py0 + ph - pt[1] * ph;
      if (idx === 0) ctx.moveTo(xx, yy); else ctx.lineTo(xx, yy);
    });
    ctx.stroke(); ctx.setLineDash([]);

    ctx.strokeStyle = "#FF7A90"; ctx.lineWidth = 5.2;
    ctx.beginPath();
    steepPts.forEach(function (pt, idx) {
      var xx = px0 + pt[0] * pw, yy = py0 + ph - pt[1] * ph;
      if (idx === 0) ctx.moveTo(xx, yy); else ctx.lineTo(xx, yy);
    });
    ctx.stroke();
    ctx.restore();

    steepPts.forEach(function (pt) {
      var xx = px0 + pt[0] * pw, yy = py0 + ph - pt[1] * ph;
      if (xx <= px0 + pw * drawP + 4) {
        ctx.fillStyle = "#0F172A"; ctx.beginPath(); ctx.arc(xx, yy, 7, 0, 7); ctx.fill();
        ctx.strokeStyle = "#FF7A90"; ctx.lineWidth = 3.0; ctx.stroke();
      }
    });
    ctx.textAlign = "left";
    ctx.font = "900 22px " + FONT; ctx.fillStyle = "#FF7A90";
    ctx.fillText("高地温梯度（升温陡峭 · 如德国 KTB）", px0 + 32, py0 + 34);
    ctx.fillStyle = "#67E8F9";
    ctx.fillText("低地温梯度（升温平缓 · 同样深度温度更低）", px0 + 32, py0 + 70);
    ctx.restore();
    kolaEp12Chrome(false);
  };

  // 镜14（111.2–126.8s · 居中大画幅高潮爆点）：S形弯曲 + 全片唯一红色挤压箭头 + 轻微震动/红闪 + 「咬断」倾角红印章
  DRAW.kola_s2_pipe_break = function (p, t) {
    var squeeze = easeOutCubic(seg(p, 0.10, 0.56));
    // 1984 (p=0.36..0.44) 与 1990 (p=0.66..0.74) 断钻瞬间轻微震动 + 暗红警报闪
    var hit1 = (p >= 0.36 && p <= 0.44) ? (1 - (p - 0.36) / 0.08) : 0;
    var hit2 = (p >= 0.66 && p <= 0.74) ? (1 - (p - 0.66) / 0.08) : 0;
    var hit = Math.max(hit1, hit2);
    var shakeX = hit > 0 ? Math.round(Math.sin(t * 58) * 6 * hit) : 0;
    var shakeY = hit > 0 ? Math.round(Math.cos(t * 47) * 4 * hit) : 0;

    ctx.save();
    ctx.translate(shakeX, shakeY);
    var win = kolaCenterStageBg({
      p: p,
      heatGlow: 0.88,
      winTitle: "井壁塑性合拢 · 钻杆被活活咬断",
      statusText: "1984 / 1990 两次断钻",
      statusAccent: "#FF7A90"
    }, t);
    var sx = win.shaftX, yTop = win.ySurf, yBot = win.yBot;
    var yBreak1 = Math.round(lerp(yTop, yBot, 7000 / 15000));
    var yBreak2 = Math.round(lerp(yTop, yBot, 10800 / 15000));
    var gap1 = easeOutCubic(seg(p, 0.36, 0.56)) * 20;
    var break2A = ease(seg(p, 0.66, 0.82));

    ctx.save();
    ctx.beginPath(); ctx.roundRect(win.innerX, yTop, win.innerW, yBot - yTop, 10); ctx.clip();
    // S 形塑性岩壁向内合拢曲线 + 全片唯一的红色向心挤压箭头
    var bend = lerp(0, 34, squeeze);
    [-1, 1].forEach(function (dir) {
      ctx.strokeStyle = "rgba(255,107,129,0.85)"; ctx.lineWidth = 3.0;
      ctx.beginPath();
      ctx.moveTo(sx + dir * 72, yBreak1 - 110);
      ctx.bezierCurveTo(sx + dir * (72 - bend * 0.5), yBreak1 - 40, sx + dir * (72 - bend * 1.35), yBreak1 - 8, sx + dir * (72 - bend * 1.1), yBreak1 + 26);
      ctx.bezierCurveTo(sx + dir * (72 - bend * 0.8), yBreak1 + 90, sx + dir * (72 - bend * 1.4), yBreak2 - 20, sx + dir * (72 - bend), yBreak2 + 40);
      ctx.stroke();
    });
    for (var row = -1; row <= 3; row++) {
      var ry = yBreak1 - 20 + row * 62;
      var sh = Math.sin(t * 2.6 + row) * 3.5;
      [-1, 1].forEach(function (dir) {
        var xA = sx + dir * 185;
        var xB = sx + dir * lerp(74, 34, squeeze);
        ctx.strokeStyle = "rgba(255,107,129," + (0.48 + 0.48 * squeeze).toFixed(2) + ")";
        ctx.lineWidth = 2.8;
        ctx.beginPath(); ctx.moveTo(xA, ry + sh); ctx.lineTo(xB, ry); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(xB + dir * 10, ry - 5); ctx.lineTo(xB, ry); ctx.lineTo(xB + dir * 10, ry + 5); ctx.stroke();
      });
    }
    ctx.restore();

    ks2Derrick(sx, yTop - 2, KOLA_SHAFT_SPEC.rigScale, 1.0);
    kolaProfileShaft(sx, yTop, yBreak1 - gap1, 1.0, 1.0, { showBit: false, boreHalf: KOLA_SHAFT_SPEC.pipeHalf });
    kolaProfileShaft(sx + 10, yBreak1 + gap1, yBot, (12262 - 7000) / (15000 - 7000), 1.0, { bitScale: KOLA_SHAFT_SPEC.bitScale, rotSec: 0, heatGlow: 0.82, boreHalf: KOLA_SHAFT_SPEC.pipeHalf });

    // 侧钻分支虚线
    var sideP = ease(seg(p, 0.52, 0.80));
    if (sideP > 0.02) {
      ctx.save();
      ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 3.2; ctx.setLineDash([7, 5]);
      ctx.beginPath();
      ctx.moveTo(sx, yBreak1 - 24);
      ctx.quadraticCurveTo(sx - 48, yBreak1 + 70, lerp(sx, sx - 58, sideP), lerp(yBreak1 - 24, yBot - 95, sideP));
      ctx.stroke(); ctx.setLineDash([]);
      ctx.restore();
    }

    var ba1 = ease(seg(p, 0.36, 0.48));
    if (ba1 > 0.02) {
      ctx.save(); ctx.globalAlpha = ba1;
      ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 6.5;
      ctx.beginPath(); ctx.moveTo(sx - 28, yBreak1 - 12); ctx.lineTo(sx + 30, yBreak1 + 12); ctx.stroke();
      ctx.strokeStyle = "#FF4D6D"; ctx.lineWidth = 3.4;
      ctx.beginPath(); ctx.moveTo(sx - 28, yBreak1 - 12); ctx.lineTo(sx + 30, yBreak1 + 12); ctx.stroke();
      ctx.font = "900 19px Consolas,monospace"; ctx.fillStyle = "#FF7A90"; ctx.textAlign = "right";
      ctx.fillText("1984 咬断 5 公里钻杆", sx - 205, yBreak1 - 6);
      ctx.restore();
    }
    if (break2A > 0.02) {
      ctx.save(); ctx.globalAlpha = break2A;
      ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 6.0;
      ctx.beginPath(); ctx.moveTo(sx - 74, yBreak2 - 10); ctx.lineTo(sx - 32, yBreak2 + 10); ctx.stroke();
      ctx.strokeStyle = "#FF4D6D"; ctx.lineWidth = 3.2;
      ctx.beginPath(); ctx.moveTo(sx - 74, yBreak2 - 10); ctx.lineTo(sx - 32, yBreak2 + 10); ctx.stroke();
      ctx.font = "900 19px Consolas,monospace"; ctx.fillStyle = "#FF7A90"; ctx.textAlign = "right";
      ctx.fillText("1990 再次断钻", sx - 205, yBreak2 + 4);
      ctx.restore();
    }

    // 醒目倾角红色「咬断」印章（严格落在右侧空白区，绝不遮挡井筒与文字！）
    var stampA = easeOutCubic(seg(p, 0.38, 0.50));
    if (stampA > 0.02) {
      ctx.save();
      ctx.translate(1390, 455);
      ctx.rotate(-0.18);
      ctx.scale(lerp(1.55, 1.0, stampA), lerp(1.55, 1.0, stampA));
      ctx.globalAlpha = stampA;
      ctx.fillStyle = "rgba(127,29,29,0.82)";
      ctx.strokeStyle = "#FF6B81"; ctx.lineWidth = 4.2;
      ctx.beginPath(); ctx.roundRect(-108, -46, 216, 92, 12); ctx.fill(); ctx.stroke();
      ctx.font = "900 52px " + FONT; ctx.fillStyle = "#FFE4E6";
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText("咬断", 0, 2);
      ctx.restore();
    }

    // 瞬时红闪叠加（克制 0.18 不刺眼）
    if (hit > 0.02) {
      ctx.fillStyle = "rgba(220,38,38," + (0.18 * hit).toFixed(3) + ")";
      ctx.fillRect(0, 0, W, H);
    }
    ctx.restore();
    kolaEp12Chrome(false);
  };

  // 镜15（126.8–141.8s · 左地图+右小窗 #2/2）：全片唯一「金线 12,262 m / 青线 15,000 m / 180℃」终局收藏帧
  DRAW.kola_s2_gold_cyan = function (p, t) {
    var yTop = KOLA_SHAFT_SPEC.topY, yBot = KOLA_SHAFT_SPEC.bottomY;
    var sx = KOLA_SHAFT_SPEC.rightShaftX;
    var win = kolaDarkProfileBg({
      p: p,
      winX: 1010, winY: 112, winW: 780,
      ySurf: yTop, yBot: yBot,
      maxDepthKm: KOLA_SHAFT_SPEC.maxDepthKm,
      heatGlow: 0.65,
      showRuler: true,
      showTempBar: true,
      tempProg: 1.0,
      winTitle: "SG-3 终局剖面 · 180℃",
      statusText: "井口封存 · 1994.08",
      statusAccent: AK.amber
    }, t);
    var capDrop = easeOutCubic(seg(p, 0.24, 0.56));

    ks2Derrick(sx, yTop - 2, KOLA_SHAFT_SPEC.rigScale, 1 - capDrop * 0.55);
    var shaft = kolaProfileShaft(sx, yTop, yBot, 12262 / 15000, 1.0, { sealedCap: true, boreHalf: KOLA_SHAFT_SPEC.pipeHalf });

    ctx.save();
    ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 2.4; ctx.setLineDash([6, 4]);
    ctx.beginPath(); ctx.moveTo(sx + 26, shaft.yBit); ctx.lineTo(win.innerX + win.innerW - 10, shaft.yBit); ctx.stroke();
    ctx.setLineDash([]);
    ctx.font = "900 20px Consolas,monospace"; ctx.fillStyle = "#FDE047"; ctx.textAlign = "right";
    ctx.fillText("金线 12,262 m", win.innerX + win.innerW - 10, shaft.yBit - 18);

    ctx.strokeStyle = "#67E8F9"; ctx.lineWidth = 2.4; ctx.setLineDash([6, 4]);
    ctx.beginPath(); ctx.moveTo(sx + 26, shaft.yTgt); ctx.lineTo(win.innerX + win.innerW - 10, shaft.yTgt); ctx.stroke();
    ctx.setLineDash([]);
    ctx.font = "900 20px Consolas,monospace"; ctx.fillStyle = "#67E8F9"; ctx.textAlign = "right";
    ctx.fillText("青线 15,000 m", win.innerX + win.innerW - 10, shaft.yTgt - 18);

    var capY = Math.round(lerp(yTop - 58, yTop - 9, capDrop));
    ctx.fillStyle = "#334155"; ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 2.6;
    ctx.fillRect(sx - 30, capY, 60, 14); ctx.strokeRect(sx - 30, capY, 60, 14);
    ctx.fillStyle = "#F8FAFC";
    [-18, 0, 18].forEach(function (dx) { ctx.beginPath(); ctx.arc(sx + dx, capY + 7, 2.4, 0, 7); ctx.fill(); });
    ctx.restore();

    var sitePt = mapProject(KOLA_SITE);
    ep12CardCallout(sitePt, 125, 320, "金线12,262 / 青线15,000", "孔底 180℃ 停工 · 1994.08 经费耗尽封存", AK.amberLine, ease(seg(p, 0.14, 0.34)), {
      kicker: "",
      mainFs: 32,
      subFs: 20
    });
    kolaEp12Chrome(false);
  };

  // 镜16（141.8–150.3s）：去英文降噪 + 统一深色磨砂玻璃 + 亮青/亮金高对比 + 右上真实波斯湾坐标
  DRAW.kola_s2_qatar_compare = function (p, t) {
    aralBg(p, t);
    var QATAR_SITE = [51.20, 25.55];
    var pQatar = mapProject(QATAR_SITE);
    aralRadarPin(QATAR_SITE, AK.crimsonLine, t, ease(seg(p, 0.08, 0.28)));
    aralHaloText("卡塔尔 BD-04A", pQatar.x, pQatar.y + 34, "800 18px " + FONT, "#F8FAFC", "center", "middle", 5.5, "rgba(10,18,30,0.82)");

    ep12CardCallout(pQatar, 84, 635, "卡塔尔 · 水平井", "2008 BD-04A · 波斯湾阿肖辛油田", AK.teal, ease(seg(p, 0.12, 0.32)), {
      kicker: "",
      mainFs: 32,
      subFs: 20
    });

    var ca = ease(seg(p, 0.16, 0.36));
    if (ca > 0.02) {
      var cx0 = 1010, cy0 = 138, cw = 790, ch = 648;
      ctx.save(); ctx.globalAlpha = ca;
      kolaFrostedPanel(cx0, cy0, cw, ch, {
        mode: "dark",
        alpha: 0.58,
        blur: 10,
        radius: 14,
        accentCol: "#67E8F9",
        sideBar: "top",
        heatGlow: 0.18
      });

      // 纯中文标题区 + 右上状态胶囊（去英文降噪）
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "800 18px " + FONT; ctx.fillStyle = "#67E8F9";
      ctx.fillText("水平井 vs 垂直深钻（1:1 比例尺）", cx0 + 32, cy0 + 34);

      ctx.font = "800 16px " + FONT;
      var badgeTxt = "垂直深钻纪录 · 无人超越";
      var bw = Math.round(ctx.measureText(badgeTxt).width + 28);
      ctx.fillStyle = "rgba(15,23,42,0.62)"; ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.roundRect(cx0 + cw - bw - 28, cy0 + 19, bw, 30, 15); ctx.fill(); ctx.stroke();
      ctx.fillStyle = "#FDE047"; ctx.textAlign = "center";
      ctx.fillText(badgeTxt, cx0 + cw - bw / 2 - 28, cy0 + 34.5);

      ctx.textAlign = "left";
      ctx.font = "900 34px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("总长 12,289 m · 垂深仅 1,387 m", cx0 + 32, cy0 + 78);
      ctx.font = "700 19px " + FONT; ctx.fillStyle = "#E2E8F0";
      ctx.fillText("2008 卡塔尔水平井 vs 科拉垂直深钻", cx0 + 32, cy0 + 114);

      // 内嵌极淡半透明深色比例尺绘图区
      var px0 = cx0 + 32, py0 = cy0 + 148, pw = cw - 64, ph = ch - 178;
      ctx.fillStyle = "rgba(8,15,26,0.28)";
      ctx.beginPath(); ctx.roundRect(px0, py0, pw, ph, 10); ctx.fill();
      ctx.strokeStyle = "rgba(255,255,255,0.18)"; ctx.lineWidth = 1.2; ctx.stroke();

      var ySurf = py0 + 48, yMax = py0 + ph - 52, span = yMax - ySurf;
      ctx.strokeStyle = "rgba(255,255,255,0.10)"; ctx.lineWidth = 1.0; ctx.setLineDash([4, 5]);
      [0.25, 0.5, 0.75, 1.0].forEach(function (fr) {
        var gy = Math.round(ySurf + span * fr);
        ctx.beginPath(); ctx.moveTo(px0 + 18, gy); ctx.lineTo(px0 + pw - 18, gy); ctx.stroke();
      });
      ctx.setLineDash([]);

      ctx.strokeStyle = "rgba(255,255,255,0.88)"; ctx.lineWidth = 2.2;
      ctx.beginPath(); ctx.moveTo(px0 + 18, ySurf); ctx.lineTo(px0 + pw - 18, ySurf); ctx.stroke();
      ctx.font = "800 16px Consolas,monospace"; ctx.fillStyle = "#F1F5F9"; ctx.textAlign = "left";
      ctx.fillText("地表 0 m", px0 + 22, ySurf - 18);

      // 1. 左：科拉垂直金线（垂深 12,262 m）
      var xK = px0 + 112;
      ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 7.5; ctx.lineCap = "round";
      ctx.beginPath(); ctx.moveTo(xK, ySurf); ctx.lineTo(xK, yMax); ctx.stroke();
      ctx.fillStyle = "#FDE047"; ctx.beginPath(); ctx.arc(xK, yMax, 6.5, 0, 7); ctx.fill();
      ctx.strokeStyle = "rgba(253,224,71,0.62)"; ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.moveTo(xK + 18, ySurf + 4); ctx.lineTo(xK + 26, ySurf + 4);
      ctx.lineTo(xK + 26, yMax); ctx.lineTo(xK + 18, yMax);
      ctx.stroke();
      ctx.textAlign = "left";
      ctx.font = "900 21px " + FONT; ctx.fillStyle = "#FDE047";
      ctx.fillText("科拉 SG-3", xK + 36, Math.round((ySurf + yMax) * 0.5) - 15);
      ctx.font = "900 23px Consolas,monospace"; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("垂深 12,262 m", xK + 36, Math.round((ySurf + yMax) * 0.5) + 17);

      // 2. 右：卡塔尔 L 形水平亮青白线（#67E8F9）
      var qx0 = px0 + 275;
      var qy = Math.round(ySurf + span * (1387 / 12262));
      var prog = easeOutCubic(seg(p, 0.20, 0.72));
      var qxEnd = lerp(qx0 + 48, px0 + pw - 36, prog);
      ctx.strokeStyle = "#67E8F9"; ctx.lineWidth = 7.2; ctx.lineJoin = "round";
      ctx.beginPath();
      ctx.moveTo(qx0, ySurf); ctx.lineTo(qx0, qy - 6);
      ctx.quadraticCurveTo(qx0, qy + 12, qx0 + 26, qy + 12);
      ctx.lineTo(qxEnd, qy + 12);
      ctx.stroke();
      ctx.fillStyle = "#67E8F9"; ctx.beginPath(); ctx.arc(qxEnd, qy + 12, 6.5, 0, 7); ctx.fill();

      ctx.strokeStyle = "rgba(103,232,249,0.62)"; ctx.lineWidth = 1.6; ctx.setLineDash([4, 4]);
      ctx.beginPath(); ctx.moveTo(qx0 + 18, qy + 12); ctx.lineTo(qx0 + 18, ySurf); ctx.stroke();
      ctx.setLineDash([]);

      ctx.textAlign = "left";
      ctx.font = "900 22px " + FONT; ctx.fillStyle = "#67E8F9";
      ctx.fillText("卡塔尔 BD-04A · 总长 12,289 m", qx0 + 22, qy + 52);
      ctx.font = "900 21px " + FONT; ctx.fillStyle = "#FF7A90";
      ctx.fillText("垂深仅 1,387 m（约科拉 1/9）", qx0 + 22, qy + 86);
      ctx.font = "700 18px " + FONT; ctx.fillStyle = "#E2E8F0";
      ctx.fillText("靠横向水平延伸破总长，并非垂直下探地壳", qx0 + 22, qy + 118);
      ctx.restore();
    }

    kolaEp12Chrome(false, "25.55°N, 51.99°E · BD-04A");
  };

  // 镜17（150.3–158.2s · 居中大画幅主舞台）：统一 0–15 km 居中封存井筒 + 三道难题卡片对称排布零遮挡
  DRAW.kola_s2_three_barriers = function (p, t) {
    var win = kolaCenterStageBg({
      p: p,
      heatGlow: 0.80,
      winTitle: "深钻三道难题仍在",
      statusText: "井口已封存",
      statusAccent: "#FF7A90"
    }, t);
    var sx = win.shaftX, yTop = win.ySurf, yBot = win.yBot;

    kolaProfileShaft(sx, yTop, yBot, 12262 / 15000, 1.0, { sealedCap: true, boreHalf: KOLA_SHAFT_SPEC.pipeHalf });
    ctx.save();
    ctx.fillStyle = "#334155"; ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 2.6;
    ctx.fillRect(sx - 30, yTop - 9, 60, 14); ctx.strokeRect(sx - 30, yTop - 9, 60, 14);
    ctx.restore();

    var cards = [
      { t0: 0.10, t1: 0.24, x: 395, y: 270, num: "01", title: "温度", sub: "180℃+ 孔底失控高温 · 远超设计预期", col: "#FF7A90" },
      { t0: 0.34, t1: 0.48, x: 395, y: 490, num: "02", title: "压力", sub: "深部岩层围压剧增 · 钻具承压见顶", col: "#FDE047" },
      { t0: 0.58, t1: 0.72, x: 1135, y: 380, num: "03", title: "岩石流动", sub: "塑性井壁回弹合拢 · 下一个钻深的人绕不过", col: "#FF7A90" }
    ];
    cards.forEach(function (cd) {
      var a = ease(seg(p, cd.t0, cd.t1));
      if (a <= 0.02) return;
      var bw = 450, bh = 152;
      ctx.save(); ctx.globalAlpha = a;
      kolaFrostedPanel(cd.x, cd.y, bw, bh, { mode: "dark", alpha: 0.72, blur: 8, radius: 12, accentCol: cd.col, sideBar: "left" });
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "900 32px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText(cd.num + " · " + cd.title, cd.x + 26, cd.y + 54);
      ctx.font = "700 19px " + FONT; ctx.fillStyle = "#E2E8F0";
      ctx.fillText(cd.sub, cd.x + 26, cd.y + 104);
      ctx.restore();
    });
    kolaEp12Chrome(false);
  };

  // 镜18（158.2–178.4s）：前段（02:38–02:48）居中大画幅地球弧面 1/3 切面（1.92‰ / 约 0.19%）→ 后段（02:48–02:58）全屏巴伦支海地图 + 对称深色磨砂「钻」/「停」双卡
  DRAW.kola_s2_closing_loop = function (p, t) {
    aralBg(p, t);
    aralRadarPin(KOLA_SITE, AK.crimsonLine, t, 1.0);

    // 阶段1（0.0–10.5s）：居中大画幅地球弧面 1/3 切面（不重复 6-2 金青线，在双卡入场前优雅退场）
    var phase1A = ease(seg(p, 0.03, 0.14)) * (1 - ease(seg(p, 0.46, 0.55)));
    if (phase1A > 0.02) {
      ctx.save(); ctx.globalAlpha = phase1A;
      var win = kolaCenterStageBg({
        p: p,
        skipMapBg: true,
        customInterior: true,
        showRuler: false,
        heatGlow: 0.60,
        winTitle: "只划破地壳约 1/3 · 凿不穿脚下岩石",
        statusText: "不到地球半径 1.92‰（约 0.19%）",
        statusAccent: "#FDE047"
      }, t);
      kolaEarthArcCutaway(win, clamp(p / 0.52, 0, 1), t);
      ctx.restore();
    }

    // 阶段2（10.9–20.19s）：全套深色磨砂玻璃结尾（顶部提问条 + 对称「钻」vs「停」双卡 + 底部评论站队，去英文降噪）
    var qA = ease(seg(p, 0.54, 0.62));
    if (qA > 0.02) {
      ctx.save(); ctx.globalAlpha = qA;
      var qTxt = "换作你拍板：温度失控、钻杆频断";
      ctx.font = "900 38px " + FONT;
      var qw = Math.round(ctx.measureText(qTxt).width + 76);
      var qx = Math.round((W - qw) / 2), qy = 128;
      kolaFrostedPanel(qx, qy, qw, 74, { mode: "dark", alpha: 0.64, blur: 10, radius: 12, accentCol: "#FDE047", sideBar: "top" });
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillStyle = "#FFFFFF";
      ctx.fillText(qTxt, W / 2, qy + 39);
      ctx.restore();
    }

    ep12ChoiceCards({
      leftAlpha: ease(seg(p, 0.62, 0.71)),
      rightAlpha: ease(seg(p, 0.68, 0.77)),
      ctaAlpha: ease(seg(p, 0.74, 0.82)),
      y: 365,
      cw: 560,
      ch: 262,
      gap: 72,
      titleFs: 74,
      leftKicker: "继续下探",
      leftTitle: "「钻」",
      leftSub: "直面高温断杆 · 死磕地壳底界",
      rightKicker: "封存止损",
      rightTitle: "「停」",
      rightSub: "守住 12,262 米垂深纪录 · 及时止损",
      ctaText: "评论区站队：只打一字「钻」或「停」",
      ctaY: 748
    });
    kolaEp12Chrome(false);
  };

  // ============================================================================
  // S02E02 《莫霍计划 Project Mohole》全面对齐 S02E01 v5（f8c62ac）深色磨砂烟熏玻璃皮肤
  // 统一水印「超级工程 · 莫霍计划」、动态右上角真实地理坐标、亮青 #67E8F9 / 暖金 #FDE047 提亮、
  // 消除海面方形接缝与硬切框、毛伊岛地理一致、对称烟熏玻璃结尾双卡。
  // ============================================================================
  var MH_COL = {
    cyan: "#67E8F9",
    gold: "#FDE047",
    red: "#FF7A90",
    ink: "#F8FAFC",
    sub: "#CBD5E1"
  };

  function mhBg(p, t) {
    // 真实卫星底图 + 柔暗角（不画硬经纬网格线，避免穿透船体与钻塔产生方形亮暗接缝）
    drawMapBg(p);
    aralVignette();
  }

  function mhChrome(coordLabel) {
    // 与 S02E01 v5 (kolaEp12Chrome) 完全对齐：顶部水印 + 连续金进度细线 + 按镜切换真实地理坐标
    ctx.save();
    aralHaloText("超级工程 · 莫霍计划", 72, 24, "900 20px " + FONT, AK.ink, "left", "middle", 6.5, KS2.halo);
    aralHaloText(coordLabel || "28.88°N, 118.28°W · CUSS I", W - 72, 24, "800 18px Consolas,monospace", AK.amber, "right", "middle", 6.5, KS2.halo);
    var barX = 72, barY = 48, barW = W - 144;
    ctx.fillStyle = "rgba(15,23,42,0.22)";
    ctx.fillRect(barX, barY, barW, 3);
    var totalDur = (window.EPISODE && window.EPISODE.total_duration_s) || 178.55;
    var prog = clamp((GT0 + CUR_SEC) / totalDur, 0, 1);
    ctx.fillStyle = AK.hudGold;
    ctx.fillRect(barX, barY, barW * prog, 3);
    ctx.restore();
  }

  function mhAccentColor(accent) {
    if (accent === KS2.crimson || accent === MH_COL.red || accent === "red") return MH_COL.red;
    if (accent === KS2.cyan || accent === MH_COL.cyan || accent === "cyan") return MH_COL.cyan;
    return MH_COL.gold;
  }

  function mhFrostedHud(opts) {
    // 深色磨砂烟熏玻璃左上状态卡（取代旧版 1px 细线暗底小框）
    opts = opts || {};
    var x = 72, y = 72;
    var accent = mhAccentColor(opts.accent);
    var valStr = opts.value || "";
    var lblStr = opts.label || "莫霍计划";
    var subStr = opts.sub || "";
    ctx.save();
    ctx.font = "900 34px " + FONT;
    var vw = ctx.measureText(valStr).width;
    ctx.font = "800 16px " + FONT;
    var lw = ctx.measureText(lblStr).width;
    ctx.font = "700 15px " + FONT;
    var sw = subStr ? ctx.measureText(subStr).width : 0;
    var w = Math.max(246, Math.round(Math.max(vw, lw, sw) + 46));
    var h = subStr ? 108 : 86;

    kolaFrostedPanel(x, y, w, h, {
      mode: "dark", alpha: 0.64, blur: 10, radius: 12,
      accentCol: accent, sideBar: "left",
      heatGlow: accent === MH_COL.red ? 0.25 : 0
    });

    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "800 16px " + FONT; ctx.fillStyle = "#CBD5E1";
    ctx.fillText(lblStr, x + 20, y + 22);

    ctx.font = "900 34px " + FONT; ctx.fillStyle = accent;
    ctx.fillText(valStr, x + 20, y + 56);

    if (opts.progress01 != null) {
      var barX = x + 20, barY = subStr ? y + 80 : y + 74, barW = w - 40;
      ctx.fillStyle = "rgba(103,232,249,0.22)";
      ctx.beginPath(); ctx.roundRect(barX, barY, barW, 4, 2); ctx.fill();
      ctx.fillStyle = accent;
      ctx.beginPath(); ctx.roundRect(barX, barY, Math.max(6, Math.round(barW * clamp(opts.progress01, 0, 1))), 4, 2); ctx.fill();
    }
    if (subStr) {
      ctx.font = "700 15px " + FONT; ctx.fillStyle = "#E2E8F0";
      ctx.fillText(subStr, x + 20, y + 95);
    }
    ctx.restore();
  }

  function mhFrostedCallout(anchorPt, boxX, boxY, mainText, subText, accentCol, alpha) {
    // 深色磨砂烟熏玻璃标注卡 + 柔和引线（全面替代旧版裸白描边字）
    if (alpha <= 0.02) return;
    var col = mhAccentColor(accentCol);
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.font = "900 28px " + FONT;
    var w1 = ctx.measureText(mainText).width;
    ctx.font = "700 19px " + FONT;
    var w2 = subText ? ctx.measureText(subText).width : 0;
    var padX = 24;
    var bw = Math.round(Math.max(w1, w2) + padX * 2 + 8);
    var bh = subText ? 94 : 60;
    var bx = Math.round(clamp(boxX, SAFE.x0, SAFE.x1 - bw));
    var by = Math.round(clamp(boxY, 130, 860 - bh));

    if (anchorPt) {
      var ax = anchorPt.x, ay = anchorPt.y;
      var edgeX = ax < bx ? bx : (ax > bx + bw ? bx + bw : bx + Math.round(bw / 2));
      var edgeY = by + Math.round(bh / 2);
      var elbowX = ax < bx ? bx - 24 : (ax > bx + bw ? bx + bw + 24 : ax);
      ctx.lineCap = "round"; ctx.lineJoin = "round";
      ctx.strokeStyle = "rgba(8,15,28,0.55)"; ctx.lineWidth = 5.0;
      ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(elbowX, edgeY); ctx.lineTo(edgeX, edgeY); ctx.stroke();
      ctx.strokeStyle = col; ctx.lineWidth = 2.4;
      ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(elbowX, edgeY); ctx.lineTo(edgeX, edgeY); ctx.stroke();

      ctx.fillStyle = "rgba(8,15,28,0.72)"; ctx.beginPath(); ctx.arc(ax, ay, 8.5, 0, 7); ctx.fill();
      ctx.strokeStyle = col; ctx.lineWidth = 2.4; ctx.beginPath(); ctx.arc(ax, ay, 8.5, 0, 7); ctx.stroke();
      ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(ax, ay, 3.2, 0, 7); ctx.fill();
    }

    kolaFrostedPanel(bx, by, bw, bh, {
      mode: "dark", alpha: 0.66, blur: 10, radius: 12,
      accentCol: col, sideBar: "left",
      heatGlow: col === MH_COL.red ? 0.22 : 0
    });

    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 28px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText(mainText, bx + 22, subText ? by + 32 : by + Math.round(bh / 2) + 1);
    if (subText) {
      ctx.font = "700 19px " + FONT; ctx.fillStyle = col === MH_COL.cyan ? "#BAE6FD" : (col === MH_COL.red ? "#FECDD3" : "#E2E8F0");
      ctx.fillText(subText, bx + 22, by + 68);
    }
    ctx.restore();
  }

  function mhTagPill(text, x, y, accentCol, align) {
    // 轻薄深色磨砂小标签（替代裸白描边小字，整数坐标锁死防抖）
    var col = mhAccentColor(accentCol);
    ctx.save();
    ctx.font = "800 19px " + FONT;
    var tw = Math.round(ctx.measureText(text).width);
    var pw = tw + 26, ph = 34;
    var px = Math.round(align === "right" ? x - pw : (align === "center" ? x - pw / 2 : x));
    var py = Math.round(y - ph / 2);
    ctx.fillStyle = "rgba(10,18,30,0.72)";
    ctx.strokeStyle = "rgba(255,255,255,0.20)"; ctx.lineWidth = 1.1;
    ctx.beginPath(); ctx.roundRect(px, py, pw, ph, 8); ctx.fill(); ctx.stroke();
    ctx.fillStyle = col;
    ctx.beginPath(); ctx.roundRect(px, py + 5, 3.5, ph - 10, 2); ctx.fill();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.fillStyle = col;
    ctx.fillText(text, px + 14, py + ph / 2 + 1);
    ctx.restore();
  }

  // 写实钻探船 CUSS I 侧面工程小模型（柔和径向水影，彻底消除钻塔/船体后方形亮暗拼接边）
  function mhShipProfile(cx, waterY, sc, opts) {
    opts = opts || {};
    ctx.save();
    ctx.translate(Math.round(cx), Math.round(waterY));
    ctx.scale(sc, sc);
    // 柔和径向海面托影（纯径向渐变淡出至 0，无任何方形外框）
    var softHalo = ctx.createRadialGradient(0, -18, 12, 0, -18, 195);
    softHalo.addColorStop(0, "rgba(7,16,30,0.34)");
    softHalo.addColorStop(0.58, "rgba(7,16,30,0.12)");
    softHalo.addColorStop(1, "rgba(7,16,30,0)");
    ctx.fillStyle = softHalo;
    ctx.beginPath(); ctx.arc(0, -18, 195, 0, 7); ctx.fill();

    // 水线柔和波光（无硬截断实线）
    var wlG = ctx.createLinearGradient(-155, 0, 155, 0);
    wlG.addColorStop(0, "rgba(103,232,249,0)");
    wlG.addColorStop(0.22, "rgba(103,232,249,0.52)");
    wlG.addColorStop(0.78, "rgba(103,232,249,0.52)");
    wlG.addColorStop(1, "rgba(103,232,249,0)");
    ctx.strokeStyle = wlG; ctx.lineWidth = 2.0;
    ctx.beginPath(); ctx.moveTo(-155, 8); ctx.lineTo(155, 8); ctx.stroke();

    // 船体钢壳（细腻深海轮廓 + 钢灰船壳 + 吃水暗红水线带）
    ctx.fillStyle = "#334155"; ctx.strokeStyle = "rgba(226,232,240,0.72)"; ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(-120, -16); ctx.lineTo(122, -16); ctx.lineTo(135, -5);
    ctx.lineTo(120, 7); ctx.lineTo(-118, 7); ctx.lineTo(-130, -4);
    ctx.closePath(); ctx.fill(); ctx.stroke();

    // 暗红水线底漆带
    ctx.fillStyle = "#991B1B";
    ctx.fillRect(-116, 1, 234, 5.5);
    // 舰桥/甲板室（船艏侧）与停机甲板（船艉侧）
    ctx.fillStyle = "#E2E8F0"; ctx.strokeStyle = "#0F172A"; ctx.lineWidth = 1.3;
    ctx.fillRect(62, -38, 44, 22); ctx.strokeRect(62, -38, 44, 22);
    ctx.fillStyle = "#1E293B"; ctx.fillRect(72, -32, 24, 6);
    ctx.fillStyle = "#94A3B8"; ctx.fillRect(-108, -26, 48, 10); ctx.strokeRect(-108, -26, 48, 10);
    // 船艏/船艉舷外推进器吊舱（亮青脉冲）
    [-112, 108].forEach(function (tx) {
      ctx.fillStyle = MH_COL.cyan; ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 1.4;
      ctx.fillRect(tx - 6, 4, 12, 14); ctx.strokeRect(tx - 6, 4, 12, 14);
      if (opts.thrusterPulse) {
        var ph = ((opts.t || 0) * 1.4) % 1;
        ctx.strokeStyle = "rgba(103,232,249," + (0.68 * (1 - ph)).toFixed(2) + ")";
        ctx.lineWidth = 2.0;
        ctx.beginPath(); ctx.arc(tx, 16, 6 + ph * 20, 0, 7); ctx.stroke();
      }
    });
    // 中央钻探井架（柔和金属桁架）
    ks2Derrick(0, -14, 0.72, 1.0);
    var shipLabel = (opts.shipName !== undefined) ? opts.shipName : "CUSS I";
    if (shipLabel) {
      ctx.font = "800 11px Consolas,monospace"; ctx.fillStyle = "#F8FAFC";
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(shipLabel, -56, -6);
    }
    ctx.restore();
  }

  // 写实钻探船 CUSS I 俯视甲板模型 + 四角推进器柔羽化尾流（彻底消除四周方形亮暗拼接边）
  function mhShipTopDown(cx, cy, sc, t, driftX, driftY) {
    ctx.save();
    ctx.translate(cx + (driftX || 0), cy + (driftY || 0));
    ctx.scale(sc, sc);

    // 柔和圆形海面暗影（淡出至 0，无任何方形叠层）
    var hullShadow = ctx.createRadialGradient(0, 0, 26, 0, 0, 165);
    hullShadow.addColorStop(0, "rgba(4,12,24,0.42)");
    hullShadow.addColorStop(0.65, "rgba(4,12,24,0.14)");
    hullShadow.addColorStop(1, "rgba(4,12,24,0)");
    ctx.fillStyle = hullShadow;
    ctx.beginPath(); ctx.arc(0, 0, 165, 0, 7); ctx.fill();

    // 钢灰甲板 + 细亮边
    ctx.fillStyle = "#334155"; ctx.strokeStyle = "rgba(226,232,240,0.85)"; ctx.lineWidth = 2.0;
    ctx.beginPath();
    ctx.moveTo(-108, -24); ctx.lineTo(84, -24); ctx.lineTo(113, 0);
    ctx.lineTo(84, 24); ctx.lineTo(-108, 24); ctx.closePath(); ctx.fill(); ctx.stroke();

    // 甲板舱盖与船艏驾驶台
    ctx.fillStyle = "#CBD5E1"; ctx.strokeStyle = "#0F172A"; ctx.lineWidth = 1.2;
    ctx.fillRect(-94, -15, 56, 30); ctx.strokeRect(-94, -15, 56, 30);
    ctx.fillRect(46, -14, 34, 28); ctx.strokeRect(46, -14, 34, 28);
    // 中央月池与钻塔顶视钢桁架
    ctx.fillStyle = "#0F172A"; ctx.fillRect(-20, -16, 40, 32);
    ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 2.2;
    ctx.strokeRect(-18, -14, 36, 28);
    ctx.beginPath();
    ctx.moveTo(-18, -14); ctx.lineTo(18, 14);
    ctx.moveTo(18, -14); ctx.lineTo(-18, 14);
    ctx.stroke();
    ctx.fillStyle = MH_COL.gold; ctx.beginPath(); ctx.arc(0, 0, 5.5, 0, 7); ctx.fill();

    // 四台大型舷外推进器 + 柔弧形亮青喷流波纹（纯弧线无矩形块）
    var pods = [[-86, -27, -1], [-86, 27, 1], [66, -27, -1], [66, 27, 1]];
    pods.forEach(function (pd, idx) {
      var px = pd[0], py = pd[1], dy = pd[2];
      ctx.fillStyle = MH_COL.cyan; ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 1.4;
      ctx.beginPath(); ctx.roundRect(px - 8, py - 5, 16, 10, 3); ctx.fill(); ctx.stroke();
      for (var k = 0; k < 3; k++) {
        var ph = ((t * 1.15 + idx * 0.22 + k * 0.33) % 1);
        var rad = 10 + ph * 34;
        var a0 = dy < 0 ? Math.PI * 1.18 : Math.PI * 0.18;
        var a1 = dy < 0 ? Math.PI * 1.82 : Math.PI * 0.82;
        ctx.strokeStyle = "rgba(103,232,249," + (0.78 * (1 - ph)).toFixed(2) + ")";
        ctx.lineWidth = 2.2;
        ctx.beginPath(); ctx.arc(px, py + dy * 4, rad, a0, a1); ctx.stroke();
      }
    });
    ctx.restore();
  }

  // 二期未建成巨型双浮筒半潜式钻探平台虚线轮廓（镜10/12/13专用）
  function mhPlatformDashed(cx, baseY, sc, alpha, canceled) {
    if (alpha <= 0.02) return;
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.translate(Math.round(cx), Math.round(baseY));
    ctx.scale(sc, sc);
    var col = canceled ? MH_COL.red : MH_COL.cyan;
    var drawOutline = function (c, lw) {
      ctx.strokeStyle = c; ctx.lineWidth = lw; ctx.setLineDash([10, 7]);
      ctx.strokeRect(-140, 26, 280, 22);
      [-110, 0, 110].forEach(function (px) { ctx.strokeRect(px - 14, -46, 28, 72); });
      ctx.strokeRect(-132, -80, 264, 34);
      ctx.beginPath();
      ctx.moveTo(-26, -80); ctx.lineTo(-8, -210); ctx.lineTo(8, -210); ctx.lineTo(26, -80);
      ctx.stroke();
      ctx.setLineDash([]);
    };
    drawOutline("rgba(8,15,28,0.65)", 5.2);
    drawOutline(col, 2.5);
    if (canceled) {
      ctx.strokeStyle = "rgba(8,15,28,0.72)"; ctx.lineWidth = 8.0;
      ctx.beginPath(); ctx.moveTo(-138, -170); ctx.lineTo(138, 42); ctx.stroke();
      ctx.strokeStyle = MH_COL.red; ctx.lineWidth = 4.2;
      ctx.beginPath(); ctx.moveTo(-138, -170); ctx.lineTo(138, 42); ctx.stroke();
    }
    ctx.restore();
  }

  // ----------------------------------------------------------------------------
  // S02E02 第二季高密度视觉重构（v3 · 彻底告别「黑海 + 细竖线」，全面拉齐并超越 S02E01 v5）
  // 公共舞台与地质分层纹理引擎：模糊压暗卫星底 + 居中烟熏玻璃主舞台 + 动态海浪/水深标尺/沉积泥层/玄武岩纹理/地幔微光
  // ----------------------------------------------------------------------------
  function mhStageBg(p, t, dimAlpha) {
    mhBg(p, t);
    var da = dimAlpha != null ? dimAlpha : 0.36;
    ctx.save();
    var rg = ctx.createRadialGradient(W * 0.50, H * 0.50, 120, W * 0.50, H * 0.50, W * 0.68);
    rg.addColorStop(0, "rgba(6,13,26," + (da * 0.72).toFixed(2) + ")");
    rg.addColorStop(1, "rgba(4,10,20," + Math.min(0.68, da + 0.22).toFixed(2) + ")");
    ctx.fillStyle = rg;
    ctx.fillRect(0, 0, W, H);
    ctx.restore();
  }

  // 确定性地质分层纹理绘制器（零闪烁）：海面波浪 + 蓝绿海水带 + 沉积泥点纹 + 灰黑玄武岩斜纹/颗粒 + 橙红地幔微光
  function mhGeoLayers(x, y, w, h, opts, t) {
    opts = opts || {};
    var ySea = Math.round(y + h * (opts.seaFrac != null ? opts.seaFrac : 0.16));
    var ySed = Math.round(y + h * (opts.sedFrac != null ? opts.sedFrac : 0.54));
    var yBas = Math.round(y + h * (opts.basFrac != null ? opts.basFrac : 0.65));
    var yMoho = Math.round(y + h * (opts.mohoFrac != null ? opts.mohoFrac : 0.83));

    ctx.save();
    ctx.beginPath(); ctx.roundRect(x, y, w, h, 10); ctx.clip();

    // 1. 天空/海面上方微光带
    var skyG = ctx.createLinearGradient(0, y, 0, ySea);
    skyG.addColorStop(0, "rgba(10,22,40,0.72)");
    skyG.addColorStop(1, "rgba(15,38,62,0.58)");
    ctx.fillStyle = skyG; ctx.fillRect(x, y, w, ySea - y);

    // 2. 蓝绿渐变海水带（带柔和深水光照束）
    var seaG = ctx.createLinearGradient(0, ySea, 0, ySed);
    seaG.addColorStop(0, "rgba(14,116,144,0.62)");
    seaG.addColorStop(0.55, "rgba(12,74,110,0.72)");
    seaG.addColorStop(1, "rgba(8,47,73,0.84)");
    ctx.fillStyle = seaG; ctx.fillRect(x, ySea, w, ySed - ySea);

    // 海面动态波浪线
    ctx.strokeStyle = "rgba(103,232,249,0.82)"; ctx.lineWidth = 2.6;
    ctx.beginPath();
    for (var dx = 0; dx <= w; dx += 12) {
      var wy = ySea + Math.sin(dx * 0.032 + t * 2.4) * 3.8 + Math.cos(dx * 0.017 - t * 1.6) * 2.0;
      if (dx === 0) ctx.moveTo(x + dx, wy); else ctx.lineTo(x + dx, wy);
    }
    ctx.stroke();

    // 3. 海底沉积泥层（暖棕灰渐变 + 确定性颗粒点纹）
    var sedG = ctx.createLinearGradient(0, ySed, 0, yBas);
    sedG.addColorStop(0, "#4B4237");
    sedG.addColorStop(1, "#3B342D");
    ctx.fillStyle = sedG; ctx.fillRect(x, ySed, w, yBas - ySed);
    for (var s = 0; s < 95; s++) {
      var sx = x + rnd(s * 13 + 7) * w;
      var sy = ySed + 4 + rnd(s * 19 + 3) * Math.max(4, yBas - ySed - 8);
      ctx.fillStyle = s % 2 === 0 ? "rgba(214,195,165,0.22)" : "rgba(15,23,42,0.34)";
      ctx.beginPath(); ctx.arc(sx, sy, 1.2 + rnd(s * 7) * 1.8, 0, 7); ctx.fill();
    }
    ctx.strokeStyle = "rgba(214,195,165,0.45)"; ctx.lineWidth = 1.6;
    ctx.beginPath(); ctx.moveTo(x, ySed); ctx.lineTo(x + w, ySed); ctx.stroke();

    // 4. 灰黑玄武岩洋壳层（深石板灰 + 斜向晶理纹理 + 矿粒斑点）
    var basG = ctx.createLinearGradient(0, yBas, 0, yMoho);
    basG.addColorStop(0, "#2B3544");
    basG.addColorStop(0.65, "#1E293B");
    basG.addColorStop(1, "#3B2428");
    ctx.fillStyle = basG; ctx.fillRect(x, yBas, w, yMoho - yBas);
    ctx.strokeStyle = "rgba(148,163,184,0.12)"; ctx.lineWidth = 1.2;
    for (var hx = -h; hx < w + h; hx += 26) {
      ctx.beginPath(); ctx.moveTo(x + hx, yBas); ctx.lineTo(x + hx - (yMoho - yBas) * 0.65, yMoho); ctx.stroke();
    }
    for (var b = 0; b < 85; b++) {
      var bx = x + rnd(b * 23 + 11) * w;
      var by = yBas + 4 + rnd(b * 29 + 5) * Math.max(4, yMoho - yBas - 8);
      ctx.fillStyle = b % 3 === 0 ? "rgba(103,232,249,0.14)" : "rgba(226,232,240,0.14)";
      ctx.fillRect(bx, by, 2.2, 2.2);
    }
    ctx.strokeStyle = "rgba(148,163,184,0.42)"; ctx.lineWidth = 1.4; ctx.setLineDash([6, 4]);
    ctx.beginPath(); ctx.moveTo(x, yBas); ctx.lineTo(x + w, yBas); ctx.stroke();
    ctx.setLineDash([]);

    // 5. 底部橙红微光地幔带 + 发光莫霍面界线
    var manG = ctx.createLinearGradient(0, yMoho, 0, y + h);
    manG.addColorStop(0, "#B91C1C");
    manG.addColorStop(0.45, "#DC2626");
    manG.addColorStop(1, "#EA580C");
    ctx.fillStyle = manG; ctx.fillRect(x, yMoho, w, y + h - yMoho);
    var glowA = 0.24 + 0.08 * Math.sin(t * 2.0);
    var mg = ctx.createLinearGradient(0, yMoho - 28, 0, yMoho + 28);
    mg.addColorStop(0, "rgba(251,146,60,0)");
    mg.addColorStop(0.5, "rgba(251,146,60," + glowA.toFixed(2) + ")");
    mg.addColorStop(1, "rgba(251,146,60,0)");
    ctx.fillStyle = mg; ctx.fillRect(x, yMoho - 28, w, 56);

    ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 2.8; ctx.setLineDash([12, 7]);
    ctx.beginPath(); ctx.moveTo(x, yMoho); ctx.lineTo(x + w, yMoho); ctx.stroke();
    ctx.setLineDash([]);

    // 6. 左侧水深/深度标尺（0m -> 3,570m -> 莫霍面，清晰可读不裁切）
    if (opts.showRuler !== false) {
      var rx = x + 16;
      ctx.strokeStyle = "rgba(226,232,240,0.38)"; ctx.lineWidth = 1.4;
      ctx.beginPath(); ctx.moveTo(rx, ySea); ctx.lineTo(rx, yMoho); ctx.stroke();
      var ticks = [
        { yy: ySea, txt: "0 m 海面", col: "#BAE6FD" },
        { yy: Math.round(lerp(ySea, ySed, 0.5)), txt: "1,800 m", col: "rgba(186,230,253,0.75)" },
        { yy: ySed, txt: "3,570 m 海底", col: "#FDE047" },
        { yy: yMoho, txt: "莫霍面", col: "#FDE047" }
      ];
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ticks.forEach(function (tk) {
        ctx.strokeStyle = tk.col; ctx.lineWidth = 1.8;
        ctx.beginPath(); ctx.moveTo(rx, tk.yy); ctx.lineTo(rx + 10, tk.yy); ctx.stroke();
        ctx.font = "800 15px " + FONT; ctx.fillStyle = tk.col;
        ctx.fillText(tk.txt, rx + 15, tk.yy);
      });
    }

    // 右下层级小标
    if (opts.showLayerNames !== false) {
      ctx.textAlign = "right"; ctx.textBaseline = "middle";
      ctx.font = "700 16px " + FONT;
      ctx.fillStyle = "rgba(186,230,253,0.88)"; ctx.fillText("深海水层（3,570 m）", x + w - 18, Math.round((ySea + ySed) * 0.5));
      ctx.fillStyle = "#E7D5BA"; ctx.fillText("海底沉积泥层", x + w - 18, Math.round((ySed + yBas) * 0.5));
      ctx.fillStyle = "#CBD5E1"; ctx.fillText("致密玄武岩洋壳", x + w - 18, Math.round((yBas + yMoho) * 0.5));
      ctx.font = "900 18px " + FONT; ctx.fillStyle = "#FEF08A";
      ctx.fillText("炽热地幔（人类从未触达）", x + w - 18, Math.round((yMoho + y + h) * 0.52));
    }

    ctx.restore();
    ctx.save();
    ctx.strokeStyle = "rgba(255,255,255,0.20)"; ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.roundRect(x, y, w, h, 10); ctx.stroke();
    ctx.restore();

    return { ySea: ySea, ySed: ySed, yBas: yBas, yMoho: yMoho };
  }

  // ============================================================================
  // 镜1（1_1 · 00:00-00:05.57）：黄金 3 秒满屏反差暴击 → 急速切进 CUSS I
  // ============================================================================
  DRAW.mohole_s2_hook = function (p, t) {
    mhStageBg(p, t, p < 0.56 ? 0.52 : 0.34);

    // 00:00-00:03.2（p < 0.58）：居中双大块冲击排版（总宽 78%）
    var phase1A = 1 - ease(seg(p, 0.54, 0.64));
    if (phase1A > 0.02) {
      ctx.save(); ctx.globalAlpha = phase1A;
      var cw = 720, ch = 460, gap = 56;
      var xL = Math.round((W - (cw * 2 + gap)) / 2), xR = xL + cw + gap, cy = 240;

      // 顶部冲击眉标
      var topW = 640, topX = Math.round((W - topW) / 2);
      kolaFrostedPanel(topX, 118, topW, 66, { mode: "dark", alpha: 0.72, blur: 10, radius: 12, accentCol: MH_COL.gold, sideBar: "top" });
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.font = "900 28px " + FONT; ctx.fillStyle = "#F8FAFC";
      ctx.fillText("1961 · 人类首次深海穿透地壳计划", W / 2, 152);

      // 左卡：红金巨型滚动数字「5,700 万美元」+ 预算满格红金条
      var rollMoney = Math.round(lerp(0, 5700, easeOutCubic(seg(p, 0.04, 0.38))));
      kolaFrostedPanel(xL, cy, cw, ch, { mode: "dark", alpha: 0.72, blur: 12, radius: 16, accentCol: MH_COL.red, sideBar: "top", heatGlow: 0.48 });
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "800 24px " + FONT; ctx.fillStyle = "#FCA5A5";
      ctx.fillText("实际烧掉经费", xL + 44, cy + 56);
      ctx.font = "900 84px " + FONT; ctx.fillStyle = "#FDE047";
      ctx.fillText(fmt(rollMoney) + " 万", xL + 44, cy + 168);
      ctx.font = "900 40px " + FONT; ctx.fillStyle = "#FCA5A5";
      ctx.fillText("美元（1960s 巨资）", xL + 44, cy + 242);

      // 满格预算红金进度条
      var bx = xL + 44, by = cy + 312, bw = cw - 88, bh = 34;
      ctx.fillStyle = "rgba(255,255,255,0.10)";
      ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 8); ctx.fill();
      var barFill = bw * easeOutCubic(seg(p, 0.05, 0.42));
      var bg = ctx.createLinearGradient(bx, 0, bx + bw, 0);
      bg.addColorStop(0, "#F59E0B"); bg.addColorStop(1, "#EF4444");
      ctx.fillStyle = bg;
      ctx.beginPath(); ctx.roundRect(bx, by, Math.max(12, barFill), bh, 8); ctx.fill();
      ctx.font = "800 20px " + FONT; ctx.fillStyle = "#FEF08A";
      ctx.fillText("预算爆表 · 国会最终叫停", bx, by + 64);

      // 右卡：亮青对比「海底仅 183 米」+ 几乎为 0% 的进度条 + 红圈局部放大那米粒大一截！
      var rollDepth = Math.round(lerp(0, 183, easeOutCubic(seg(p, 0.14, 0.46))));
      kolaFrostedPanel(xR, cy, cw, ch, { mode: "dark", alpha: 0.72, blur: 12, radius: 16, accentCol: MH_COL.cyan, sideBar: "top", heatGlow: 0.10 });
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "800 24px " + FONT; ctx.fillStyle = MH_COL.cyan;
      ctx.fillText("留下的实际钻深", xR + 44, cy + 56);
      ctx.font = "900 84px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("仅 " + fmt(rollDepth) + " 米", xR + 44, cy + 168);
      ctx.font = "800 26px " + FONT; ctx.fillStyle = "#BAE6FD";
      ctx.fillText("距地幔莫霍面（5,000–10,000 m）还差 >95%", xR + 44, cy + 242);

      // 几乎为 0% 的极细金点 + 红色放大镜圈特写那米粒大一截
      var rbx = xR + 44, rby = cy + 312, rbw = cw - 88, rbh = 34;
      ctx.fillStyle = "rgba(103,232,249,0.14)";
      ctx.beginPath(); ctx.roundRect(rbx, rby, rbw, rbh, 8); ctx.fill();
      ctx.strokeStyle = "rgba(103,232,249,0.35)"; ctx.lineWidth = 1.4; ctx.stroke();
      // 真实比例 183 / 7000 ≈ 2.6%
      var sliverW = Math.max(8, Math.round(rbw * 0.026));
      ctx.fillStyle = "#FDE047";
      ctx.beginPath(); ctx.roundRect(rbx, rby, sliverW, rbh, 4); ctx.fill();
      // 局部红圈放大脉冲锁死在米粒大一截上
      var pulse = (t * 1.4) % 1;
      ctx.strokeStyle = "#FF4D6D"; ctx.lineWidth = 3.2;
      ctx.beginPath(); ctx.arc(rbx + sliverW * 0.5, rby + rbh * 0.5, 28, 0, 7); ctx.stroke();
      ctx.strokeStyle = "rgba(255,77,109," + (0.75 * (1 - pulse)).toFixed(2) + ")"; ctx.lineWidth = 2.0;
      ctx.beginPath(); ctx.arc(rbx + sliverW * 0.5, rby + rbh * 0.5, 28 + pulse * 26, 0, 7); ctx.stroke();
      ctx.font = "900 20px " + FONT; ctx.fillStyle = "#FCA5A5";
      ctx.fillText("← 只钻进米粒大一截（< 3%）", rbx + 44, rby + rbh * 0.5);
      ctx.font = "800 20px " + FONT; ctx.fillStyle = "#E2E8F0";
      ctx.fillText("目标：钻穿整层大洋地壳", rbx, rby + 64);

      ctx.restore();
    }

    // 00:03.2-00:05.57（p >= 0.56）：急速拉远切进 CUSS I 作业船 + 完整分层剖面 + 右下角提问磨砂卡
    var phase2A = ease(seg(p, 0.56, 0.72));
    if (phase2A > 0.02) {
      ctx.save(); ctx.globalAlpha = phase2A;
      var wx = 170, wy = 112, ww = 1580, wh = 760;
      kolaFrostedPanel(wx, wy, ww, wh, { mode: "dark", alpha: 0.64, blur: 10, radius: 14, accentCol: MH_COL.gold, sideBar: "top" });
      var geo = mhGeoLayers(wx + 24, wy + 24, ww - 48, wh - 48, { seaFrac: 0.24, sedFrac: 0.62, basFrac: 0.74, mohoFrac: 0.88 }, t);
      var shipX = Math.round(wx + ww * 0.44);
      mhShipProfile(shipX, geo.ySea - 4, 1.32, { thrusterPulse: true, t: t });
      var dive = easeOutCubic(seg(p, 0.62, 0.96));
      ks2Shaft(shipX, geo.ySea + 6, geo.yMoho, lerp(0.20, 0.62, dive), 1.0, { bitScale: 1.18, rotSec: t * 2.2 });
      mhFrostedCallout({ x: shipX + 110, y: geo.ySea - 20 }, 1045, 595, "不下锚的船，凭什么停在 3,570 米深海？", "无锚悬停 · 钻头只钻进海底 183 米", MH_COL.gold, phase2A);
      ctx.restore();
    }

    mhChrome();
  };

  // ============================================================================
  // 镜2（1_2 · 00:05.57-00:13.74）& 镜3（2_1 · 00:13.74-00:18.34）：
  // 占屏 65% 深色磨砂垂直地质剖面窗 + 尺度参照（约 60 层楼）+ 右侧 3 枚依次点亮的高对比标签卡
  // ============================================================================
  function mhVerticalGeoStage(p, t, opts) {
    mhStageBg(p, t, 0.36);
    var wx = 96, wy = 112, ww = 1220, wh = 770; // 占屏宽 63.5%
    kolaFrostedPanel(wx, wy, ww, wh, { mode: "dark", alpha: 0.66, blur: 10, radius: 14, accentCol: MH_COL.cyan, sideBar: "top", heatGlow: 0.16 });

    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 24px " + FONT; ctx.fillStyle = "#F8FAFC";
    ctx.fillText(opts.winTitle || "大洋深钻垂直地质剖面", wx + 26, wy + 34);
    ctx.textAlign = "right";
    ctx.font = "800 18px " + FONT; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText(opts.winSub || "目标：穿透洋壳 · 触达莫霍面", wx + ww - 26, wy + 34);
    ctx.restore();

    var geo = mhGeoLayers(wx + 22, wy + 62, ww - 44, wh - 84, { seaFrac: 0.19, sedFrac: 0.56, basFrac: 0.68, mohoFrac: 0.85 }, t);
    var sx = Math.round(wx + ww * 0.48);
    mhShipProfile(sx, geo.ySea - 4, 0.96, { thrusterPulse: true, t: t });
    var drillFrac = opts.drillFrac != null ? opts.drillFrac : lerp(0.45, 0.62, easeOutCubic(seg(p, 0.10, 0.82)));
    var shaft = ks2Shaft(sx, geo.ySea + 6, geo.yMoho, drillFrac, 1.0, { bitScale: 1.16, rotSec: t * 2.0 });

    // 尺度小参照：183 m ≈ 约 60 层楼
    var refY = Math.round(geo.ySed + 34);
    ctx.save();
    ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 2.0; ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.moveTo(sx + 24, refY); ctx.lineTo(sx + 105, refY); ctx.stroke();
    ctx.setLineDash([]);
    ctx.restore();
    mhTagPill("实钻 183 m ≈ 约 60 层楼高", sx + 108, refY, MH_COL.gold, "left");

    // 右侧 3 枚按旁白节奏依次点亮的高对比磨砂标签卡（绝不在空海面飘细线！）
    var cx = wx + ww + 28, cw = W - cx - 72;
    var cards = opts.cards || [
      { num: "01", title: "地震波断层", sub: "大地震源头压在这层壳下", col: MH_COL.red, t0: 0.06 },
      { num: "02", title: "海底找油找矿", sub: "深海油气与矿产全在洋壳", col: MH_COL.gold, t0: 0.34 },
      { num: "03", title: "地壳下界线", sub: "穿透地壳 · 直抵地幔莫霍面", col: MH_COL.cyan, t0: 0.62 }
    ];
    cards.forEach(function (cd, idx) {
      var cy = wy + 34 + idx * 246;
      var ch = 216;
      var active = opts.allLit ? 1.0 : ease(seg(p, cd.t0, cd.t0 + 0.18));
      var alpha = 0.28 + 0.72 * active;
      ctx.save(); ctx.globalAlpha = alpha;
      kolaFrostedPanel(cx, cy, cw, ch, {
        mode: "dark", alpha: 0.70, blur: 10, radius: 14,
        accentCol: cd.col, sideBar: "left",
        heatGlow: cd.col === MH_COL.red ? 0.28 : 0.06
      });
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "900 18px Consolas,monospace"; ctx.fillStyle = cd.col;
      ctx.fillText("FOCUS // " + cd.num, cx + 26, cy + 40);
      ctx.font = "900 32px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText(cd.title, cx + 26, cy + 96);
      ctx.font = "700 20px " + FONT; ctx.fillStyle = "#CBD5E1";
      ctx.fillText(cd.sub, cx + 26, cy + 154);
      ctx.restore();
    });

    mhChrome();
  }

  DRAW.mohole_s2_target_crust = function (p, t) {
    mhVerticalGeoStage(p, t, {
      winTitle: "人类想看清地球内部 · 目标直指莫霍面",
      winSub: "大船未建 · 钱已花光 · 里面仍未看到",
      cards: [
        { num: "01", title: "钱已花光", sub: "二期经费失控 · 巨型船未建成", col: MH_COL.red, t0: 0.08 },
        { num: "02", title: "深海实钻", sub: "仅留下海底 183 m 试验岩芯", col: MH_COL.gold, t0: 0.36 },
        { num: "03", title: "地壳下界线", sub: "地幔至今未被人类钻头触达", col: MH_COL.cyan, t0: 0.62 }
      ]
    });
  };

  DRAW.mohole_s2_today_stakes = function (p, t) {
    mhVerticalGeoStage(p, t, {
      winTitle: "地震 · 油气 · 矿产 — 全压在脚下这层壳上",
      winSub: "三道现实硬题绕不开地壳探测",
      drillFrac: 0.60,
      allLit: false,
      cards: [
        { num: "01", title: "地震波断层", sub: "地震机理与板块俯冲压在壳底", col: MH_COL.red, t0: 0.04 },
        { num: "02", title: "海底找油找矿", sub: "深海能源与矿床分布取决于洋壳", col: MH_COL.gold, t0: 0.28 },
        { num: "03", title: "地壳下界线", sub: "摸清莫霍面，才算读懂地球外壳", col: MH_COL.cyan, t0: 0.56 }
      ]
    });
  };

  // ============================================================================
  // 镜4（2_2 · 00:18.34-00:28.30）：大洋 vs 大陆地壳对比（加厚岩层颗粒/斜线纹理 + 中间「3–6 倍」动态厚度对比箭头）
  // ============================================================================
  DRAW.mohole_s2_crust_compare = function (p, t) {
    mhStageBg(p, t, 0.30);
    var a1 = ease(seg(p, 0.04, 0.24));
    var a2 = ease(seg(p, 0.22, 0.44));
    var aMid = ease(seg(p, 0.38, 0.62));

    // 左卡：大洋地壳 5–10 km（带完整海水/泥层/玄武岩斜纹/地幔热流）
    var lx = 88, ly = 138, lw = 680, lh = 610;
    if (a2 > 0.02) {
      ctx.save(); ctx.globalAlpha = a2;
      kolaFrostedPanel(lx, ly, lw, lh, { mode: "dark", alpha: 0.68, blur: 10, radius: 14, accentCol: MH_COL.cyan, sideBar: "top", heatGlow: 0.14 });
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "900 26px " + FONT; ctx.fillStyle = MH_COL.cyan;
      ctx.fillText("大洋地壳 · 最薄 5–10 km", lx + 26, ly + 36);
      var lgeo = mhGeoLayers(lx + 22, ly + 64, lw - 44, lh - 86, { seaFrac: 0.16, sedFrac: 0.42, basFrac: 0.50, mohoFrac: 0.64, showRuler: false }, t);
      var xShip = lx + 170;
      mhShipProfile(xShip, lgeo.ySea - 4, 0.64, { thrusterPulse: true, t: t });
      var dive = easeOutCubic(seg(p, 0.35, 0.85));
      ks2Shaft(xShip, lgeo.ySea + 4, lgeo.yMoho + 18, lerp(0.18, 0.68, dive), 1.0, { bitScale: 1.02, rotSec: t * 2.0 });
      ctx.restore();
    }

    // 右卡：大陆地壳 35 km（带斜线花岗岩/变质岩厚层纹理 + 底部炽热地幔微光）
    var rx = 1152, ry = 138, rw = 680, rh = 610;
    if (a1 > 0.02) {
      ctx.save(); ctx.globalAlpha = a1;
      kolaFrostedPanel(rx, ry, rw, rh, { mode: "dark", alpha: 0.68, blur: 10, radius: 14, accentCol: MH_COL.gold, sideBar: "top", heatGlow: 0.24 });
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "900 26px " + FONT; ctx.fillStyle = MH_COL.gold;
      ctx.fillText("大陆地壳 · 厚约 35 km", rx + 26, ry + 36);

      var rix = rx + 22, riy = ry + 64, riw = rw - 44, rih = rh - 86;
      var rySurf = riy + 24, ryMoho = riy + Math.round(rih * 0.82);
      ctx.save();
      ctx.beginPath(); ctx.roundRect(rix, riy, riw, rih, 10); ctx.clip();
      var lcg = ctx.createLinearGradient(0, rySurf, 0, ryMoho);
      lcg.addColorStop(0, "#475569"); lcg.addColorStop(0.55, "#334155"); lcg.addColorStop(1, "#5C2D22");
      ctx.fillStyle = lcg; ctx.fillRect(rix, rySurf, riw, ryMoho - rySurf);
      // 大陆岩壳斜向岩理 + 粗颗粒纹理
      ctx.strokeStyle = "rgba(226,232,240,0.11)"; ctx.lineWidth = 1.4;
      for (var hx = -rih; hx < riw + rih; hx += 22) {
        ctx.beginPath(); ctx.moveTo(rix + hx, rySurf); ctx.lineTo(rix + hx - (ryMoho - rySurf) * 0.55, ryMoho); ctx.stroke();
      }
      for (var g = 0; g < 110; g++) {
        ctx.fillStyle = g % 2 === 0 ? "rgba(253,224,71,0.14)" : "rgba(15,23,42,0.28)";
        ctx.fillRect(rix + rnd(g * 17) * riw, rySurf + 6 + rnd(g * 23) * (ryMoho - rySurf - 12), 2.5, 2.5);
      }
      // 底部炽热红橙地幔
      var lmg = ctx.createLinearGradient(0, ryMoho, 0, riy + rih);
      lmg.addColorStop(0, "#B91C1C"); lmg.addColorStop(1, "#EA580C");
      ctx.fillStyle = lmg; ctx.fillRect(rix, ryMoho, riw, riy + rih - ryMoho);
      ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 2.6;
      ctx.beginPath(); ctx.moveTo(rix, rySurf); ctx.lineTo(rix + riw, rySurf); ctx.stroke();
      ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 2.8; ctx.setLineDash([12, 7]);
      ctx.beginPath(); ctx.moveTo(rix, ryMoho); ctx.lineTo(rix + riw, ryMoho); ctx.stroke();
      ctx.setLineDash([]);
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.font = "900 28px " + FONT; ctx.fillStyle = "#F8FAFC";
      ctx.fillText("厚重大陆岩壳（约 35 公里）", rix + riw / 2, Math.round((rySurf + ryMoho) * 0.46));
      ctx.font = "700 20px " + FONT; ctx.fillStyle = "#E2E8F0";
      ctx.fillText("从陆地直钻地幔，难度与成本成倍飙升", rix + riw / 2, Math.round((rySurf + ryMoho) * 0.60));
      ctx.font = "900 21px " + FONT; ctx.fillStyle = "#FEF08A";
      ctx.fillText("地幔（深埋地下 ~35 km）", rix + riw / 2, Math.round((ryMoho + riy + rih) * 0.54));
      ctx.restore();
      ctx.restore();
    }

    // 中间动态「3–6 倍」厚度对比双箭头 + 发光徽章，填满卡片间空白！
    if (aMid > 0.02) {
      var mx = W / 2, myTop = 300, myBot = 620;
      var growM = easeOutCubic(seg(p, 0.40, 0.72));
      var curBot = lerp(myTop + 40, myBot, growM);
      ctx.save(); ctx.globalAlpha = aMid;
      // 左侧薄壳参考虚线 & 右侧厚壳参考虚线汇聚到中轴
      ctx.strokeStyle = MH_COL.cyan; ctx.lineWidth = 2.2; ctx.setLineDash([6, 5]);
      ctx.beginPath(); ctx.moveTo(lx + lw, 460); ctx.lineTo(mx - 12, 460); ctx.stroke();
      ctx.strokeStyle = MH_COL.gold;
      ctx.beginPath(); ctx.moveTo(rx, curBot); ctx.lineTo(mx + 12, curBot); ctx.stroke();
      ctx.setLineDash([]);
      // 垂直双向粗箭头
      ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 4.2;
      ctx.beginPath(); ctx.moveTo(mx, myTop); ctx.lineTo(mx, curBot); ctx.stroke();
      ctx.fillStyle = "#FDE047";
      ctx.beginPath(); ctx.moveTo(mx, myTop - 10); ctx.lineTo(mx - 11, myTop + 10); ctx.lineTo(mx + 11, myTop + 10); ctx.closePath(); ctx.fill();
      ctx.beginPath(); ctx.moveTo(mx, curBot + 10); ctx.lineTo(mx - 11, curBot - 10); ctx.lineTo(mx + 11, curBot - 10); ctx.closePath(); ctx.fill();

      // 居中「3–6 倍」磨砂发光徽章
      var bw = 276, bh = 114, bx = Math.round(mx - bw / 2), by = 385;
      kolaFrostedPanel(bx, by, bw, bh, { mode: "dark", alpha: 0.82, blur: 10, radius: 14, accentCol: MH_COL.gold, sideBar: "top", heatGlow: 0.22 });
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.font = "900 44px " + FONT; ctx.fillStyle = "#FDE047";
      ctx.fillText("厚 3–6 倍", mx, by + 46);
      ctx.font = "800 18px " + FONT; ctx.fillStyle = "#67E8F9";
      ctx.fillText("从海里挖最划算", mx, by + 88);
      ctx.restore();
    }

    mhFrostedCallout(null, 520, 778, "陆地 35 公里 / 大洋 5–10 公里", "想摸到地幔，从海里下手最划算 · 注：纵向比例压缩示意", MH_COL.cyan, ease(seg(p, 0.20, 0.42)));
    mhChrome();
  };

  // ============================================================================
  // 镜5（2_3 · 00:28.30-00:39.51）：横向宽幅 75% 地质剖面 · 1909 地震波折射加速「听出莫霍面」
  // ============================================================================
  DRAW.mohole_s2_moho_1909 = function (p, t) {
    mhStageBg(p, t, 0.40);
    var ww = 1480, wh = 730, wx = Math.round((W - ww) / 2), wy = 128; // 占屏宽 77%
    kolaFrostedPanel(wx, wy, ww, wh, { mode: "dark", alpha: 0.68, blur: 10, radius: 14, accentCol: MH_COL.cyan, sideBar: "top", heatGlow: 0.18 });

    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 26px " + FONT; ctx.fillStyle = "#F8FAFC";
    ctx.fillText("1909 · 地震波折射加速「听出」莫霍面", wx + 28, wy + 38);
    ctx.textAlign = "right";
    ctx.font = "800 20px Consolas,monospace"; ctx.fillStyle = MH_COL.gold;
    ctx.fillText("Vp: ~6.5 km/s → 8.1 km/s", wx + ww - 28, wy + 38);
    ctx.restore();

    var ix = wx + 24, iy = wy + 68, iw = ww - 48, ih = wh - 92;
    var geo = mhGeoLayers(ix, iy, iw, ih, { seaFrac: 0.12, sedFrac: 0.24, basFrac: 0.34, mohoFrac: 0.66, showRuler: false, showLayerNames: false }, t);

    ctx.save();
    ctx.beginPath(); ctx.roundRect(ix, iy, iw, ih, 10); ctx.clip();

    // 左侧震源脉冲点 + 监测台站
    var epiX = ix + 150, epiY = geo.yBas + 40;
    var staX = ix + iw - 170, staY = geo.ySea + 10;
    var refX1 = ix + 480, refX2 = ix + iw - 420, mohoY = geo.yMoho;

    // 1. 震源慢速蓝弧（地壳内直达波 ~6.5 km/s）
    for (var i = 0; i < 5; i++) {
      var ph = (t * 0.42 + i * 0.20) % 1;
      var rr = 22 + ph * 430;
      ctx.strokeStyle = "rgba(103,232,249," + (0.72 * (1 - ph)).toFixed(2) + ")";
      ctx.lineWidth = 2.6;
      ctx.beginPath(); ctx.arc(epiX, epiY, rr, -0.35, Math.PI * 0.48); ctx.stroke();
    }

    // 2. 穿过地壳直达波路径（慢速青蓝虚线）
    var wProg = easeOutCubic(seg(p, 0.08, 0.78));
    ctx.strokeStyle = "#67E8F9"; ctx.lineWidth = 3.2; ctx.setLineDash([8, 6]);
    ctx.beginPath(); ctx.moveTo(epiX, epiY);
    ctx.lineTo(lerp(epiX, staX, Math.min(1, wProg * 0.85)), lerp(epiY, staY, Math.min(1, wProg * 0.85)));
    ctx.stroke(); ctx.setLineDash([]);

    // 3. 莫霍面折射加速路径（接触界线瞬间提速，亮金橙高能波弧 ~8.1 km/s！）
    var s1 = clamp(wProg * 3.0, 0, 1);
    var s2 = clamp(wProg * 3.0 - 1.0, 0, 1);
    var s3 = clamp(wProg * 3.0 - 2.0, 0, 1);
    ctx.lineCap = "round"; ctx.lineJoin = "round";
    ctx.strokeStyle = "rgba(253,224,71,0.35)"; ctx.lineWidth = 10.0;
    ctx.beginPath();
    ctx.moveTo(epiX, epiY);
    ctx.lineTo(lerp(epiX, refX1, s1), lerp(epiY, mohoY, s1));
    if (s2 > 0) ctx.lineTo(lerp(refX1, refX2, s2), mohoY);
    if (s3 > 0) ctx.lineTo(lerp(refX2, staX, s3), lerp(mohoY, staY, s3));
    ctx.stroke();

    ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 4.2;
    ctx.stroke();

    // 沿莫霍面高速奔跑的金橙波前脉冲
    if (s2 > 0.05) {
      for (var k = 0; k < 4; k++) {
        var fp = (t * 0.85 + k * 0.25) % 1;
        var fx = lerp(refX1, refX2, fp);
        ctx.strokeStyle = "rgba(251,146,60," + (0.85 * (1 - fp * 0.5)).toFixed(2) + ")";
        ctx.lineWidth = 3.0;
        ctx.beginPath(); ctx.arc(fx, mohoY, 16 + (fp * 28), -Math.PI * 0.85, -Math.PI * 0.15); ctx.stroke();
      }
    }

    // 震源红点 + 接收台站青点
    ctx.fillStyle = "#FF4D6D"; ctx.beginPath(); ctx.arc(epiX, epiY, 11, 0, 7); ctx.fill();
    ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 2.6; ctx.stroke();
    ctx.fillStyle = "#67E8F9"; ctx.beginPath(); ctx.arc(staX, staY, 10, 0, 7); ctx.fill();
    ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 2.4; ctx.stroke();

    // 清晰中文注释（锁死整数坐标）
    mhTagPill("地震波震源", epiX, epiY - 36, MH_COL.red, "center");
    mhTagPill("地表地震仪（先收到折射快波）", staX - 18, staY + 34, MH_COL.cyan, "right");
    mhTagPill("地壳慢波 · ~6.5 km/s", Math.round((epiX + staX) * 0.48), geo.yBas + 68, MH_COL.cyan, "center");
    mhTagPill("莫霍面瞬间加速折射 · ~8.1 km/s", Math.round((refX1 + refX2) * 0.5), mohoY - 34, MH_COL.gold, "center");
    mhTagPill("地幔岩石 · 1909 至今从未摸过实物", Math.round(ix + iw * 0.5), Math.round((mohoY + iy + ih) * 0.56), MH_COL.red, "center");

    ctx.restore();
    mhChrome();
  };

  // ============================================================================
  // 镜6（3_1 · 00:39.51-00:49.68）：1957 华盛顿 NSF 拨款 $15,000 → 跨北美飞线至瓜达卢佩岛
  // ============================================================================
  DRAW.mohole_s2_nsf_1957 = function (p, t) {
    mhBg(p, t);
    var pDC = mapProject(MOHOLE_DC);
    var pGuad = mapProject(MOHOLE_GUAD);
    var lp = easeOutCubic(seg(p, 0.14, 0.80));
    var ctrlX = (pDC.x + pGuad.x) * 0.5, ctrlY = Math.min(pDC.y, pGuad.y) - 135;

    ctx.save();
    // 起点华盛顿脉冲
    for (var i = 0; i < 2; i++) {
      var ph = (t * 0.5 + i * 0.5) % 1;
      ctx.globalAlpha = (1 - ph) * 0.82;
      ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 2.8;
      ctx.beginPath(); ctx.arc(pDC.x, pDC.y, 12 + ph * 46, 0, 7); ctx.stroke();
    }
    ctx.globalAlpha = 1;

    // 跨北美抛物飞线（华盛顿 NSF → 瓜达卢佩外海）
    var steps = 40;
    var nEnd = Math.max(2, Math.round(lp * steps));
    var drawArc = function (col, lw, dash) {
      ctx.strokeStyle = col; ctx.lineWidth = lw;
      if (dash) ctx.setLineDash(dash); else ctx.setLineDash([]);
      ctx.beginPath();
      for (var k = 0; k <= nEnd; k++) {
        var u = k / steps;
        var ax = (1 - u) * (1 - u) * pDC.x + 2 * (1 - u) * u * ctrlX + u * u * pGuad.x;
        var ay = (1 - u) * (1 - u) * pDC.y + 2 * (1 - u) * u * ctrlY + u * u * pGuad.y;
        if (k === 0) ctx.moveTo(ax, ay); else ctx.lineTo(ax, ay);
      }
      ctx.stroke();
      ctx.setLineDash([]);
    };
    drawArc("rgba(8,15,28,0.68)", 9.0, null);
    drawArc(MH_COL.gold, 4.2, [12, 7]);

    // 飞线前沿亮点
    var uNow = nEnd / steps;
    var curX = (1 - uNow) * (1 - uNow) * pDC.x + 2 * (1 - uNow) * uNow * ctrlX + uNow * uNow * pGuad.x;
    var curY = (1 - uNow) * (1 - uNow) * pDC.y + 2 * (1 - uNow) * uNow * ctrlY + uNow * uNow * pGuad.y;
    ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(curX, curY, 8.5, 0, 7); ctx.fill();
    ctx.fillStyle = MH_COL.cyan; ctx.beginPath(); ctx.arc(curX, curY, 4.8, 0, 7); ctx.fill();

    ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(pDC.x, pDC.y, 10, 0, 7); ctx.fill();
    ctx.fillStyle = MH_COL.gold; ctx.beginPath(); ctx.arc(pDC.x, pDC.y, 6.2, 0, 7); ctx.fill();
    ctx.restore();

    mhTagPill("华盛顿 · NSF 首笔拨款 $15,000", pDC.x - 16, pDC.y - 34, MH_COL.gold, "right");
    if (lp > 0.72) mhTagPill("瓜达卢佩外海目标点", pGuad.x + 18, pGuad.y + 28, MH_COL.cyan, "left");

    mhFrostedCallout(pDC, 1140, 620, "1957 · 先给 15,000 美元", "美国国家科学基金会启动莫霍计划可行性研究", MH_COL.gold, ease(seg(p, 0.10, 0.30)));
    mhFrostedHud({ label: "项目提案 · 1957", value: "$15,000", sub: "小钱起步 · 跨北美奔赴太平洋", progress01: lp, accent: MH_COL.gold });
    mhChrome("38.90°N, 77.04°W → 28.88°N, 118.28°W");
  };

  // ============================================================================
  // 镜7（3_2 · 00:49.68-00:57.03）：1961 抵达瓜达卢佩岛 + 雷达脉冲环 + 右侧磨砂任务简报卡
  // ============================================================================
  DRAW.mohole_s2_guadalupe_1961 = function (p, t) {
    mhBg(p, t);
    var pStart = mapProject(MOHOLE_LAJOLLA);
    var pSite = mapProject(MOHOLE_GUAD);
    var u = easeOutCubic(seg(p, 0.06, 0.68));
    var sx = lerp(pStart.x, pSite.x, u), sy = lerp(pStart.y, pSite.y, u);

    ctx.save();
    ctx.lineCap = "round";
    ctx.strokeStyle = "rgba(8,15,28,0.68)"; ctx.lineWidth = 9.0;
    ctx.beginPath(); ctx.moveTo(pStart.x, pStart.y); ctx.lineTo(sx, sy); ctx.stroke();
    ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 4.6;
    ctx.beginPath(); ctx.moveTo(pStart.x, pStart.y); ctx.lineTo(sx, sy); ctx.stroke();

    // 瓜达卢佩岛落地多环雷达脉冲
    for (var i = 0; i < 3; i++) {
      var ph = (t * 0.55 + i * 0.33) % 1;
      ctx.globalAlpha = (1 - ph) * 0.82;
      ctx.strokeStyle = MH_COL.cyan; ctx.lineWidth = 2.6;
      ctx.beginPath(); ctx.arc(pSite.x, pSite.y, 14 + ph * 96, 0, 7); ctx.stroke();
    }
    ctx.globalAlpha = 1;
    ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(pSite.x, pSite.y, 9, 0, 7); ctx.fill();
    ctx.fillStyle = MH_COL.red; ctx.beginPath(); ctx.arc(pSite.x, pSite.y, 5.2, 0, 7); ctx.fill();
    ctx.restore();
    mhShipProfile(sx, sy - 8, 0.78, { thrusterPulse: true, t: t });

    // 右侧大号磨砂任务简报卡（时间 / 水深 3,570 m / 无锚船 CUSS I）
    var bx = 1190, by = 188, bw = 640, bh = 410;
    var ba = ease(seg(p, 0.14, 0.34));
    ctx.save(); ctx.globalAlpha = ba;
    kolaFrostedPanel(bx, by, bw, bh, { mode: "dark", alpha: 0.72, blur: 10, radius: 14, accentCol: MH_COL.gold, sideBar: "top" });
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "800 18px Consolas,monospace"; ctx.fillStyle = MH_COL.gold;
    ctx.fillText("MISSION BRIEF // 1961 SPRING", bx + 32, by + 40);
    ctx.font = "900 34px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("瓜达卢佩岛外海就位", bx + 32, by + 92);
    var rows = [
      ["作业坐标", "28.88°N, 118.28°W（太平洋）", MH_COL.cyan],
      ["实测水深", "3,570 米（完全无法抛锚）", MH_COL.gold],
      ["作业平台", "改装钻探驳船 CUSS I", "#FFFFFF"],
      ["核心任务", "验证无锚深海钻探可行性", "#BAE6FD"]
    ];
    rows.forEach(function (rw, idx) {
      var ry = by + 162 + idx * 58;
      ctx.strokeStyle = "rgba(255,255,255,0.10)"; ctx.lineWidth = 1.0;
      ctx.beginPath(); ctx.moveTo(bx + 32, ry - 26); ctx.lineTo(bx + bw - 32, ry - 26); ctx.stroke();
      ctx.font = "700 20px " + FONT; ctx.fillStyle = "#94A3B8";
      ctx.fillText(rw[0], bx + 32, ry);
      ctx.font = "900 22px " + FONT; ctx.fillStyle = rw[2];
      ctx.fillText(rw[1], bx + 156, ry);
    });
    ctx.restore();

    mhFrostedHud({ label: "证据点 02 · 就位", value: "3,570 m", sub: "墨西哥太平洋外海深水区", progress01: u, accent: MH_COL.gold });
    mhChrome();
  };

  // ============================================================================
  // 镜8（3_3 · 00:57.03-01:08.07）：二期门槛工程对比舞台（左 CUSS I vs 中双层障碍墙 vs 右巨型平台蓝图）
  // ============================================================================
  DRAW.mohole_s2_barrier_rock = function (p, t) {
    mhStageBg(p, t, 0.42);
    var ww = 1560, wh = 735, wx = Math.round((W - ww) / 2), wy = 122; // 占屏宽 81%
    kolaFrostedPanel(wx, wy, ww, wh, { mode: "dark", alpha: 0.68, blur: 10, radius: 14, accentCol: MH_COL.red, sideBar: "top", heatGlow: 0.22 });

    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 26px " + FONT; ctx.fillStyle = "#F8FAFC";
    ctx.fillText("从试验到实战：横在眼前的深海与硬岩双门槛", wx + 28, wy + 38);
    ctx.textAlign = "right";
    ctx.font = "800 18px " + FONT; ctx.fillStyle = MH_COL.red;
    ctx.fillText("想拿地幔样品 · 必须跨过整层大洋壳", wx + ww - 28, wy + 38);
    ctx.restore();

    var iy = wy + 74, ih = wh - 102;
    // 左栏：一期试验船 CUSS I（已完成 183m）
    var c1x = wx + 26, c1w = 430;
    kolaFrostedPanel(c1x, iy, c1w, ih, { mode: "dark", alpha: 0.56, blur: 6, radius: 12, accentCol: MH_COL.gold, sideBar: "top" });
    ctx.save();
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "900 22px " + FONT; ctx.fillStyle = MH_COL.gold;
    ctx.fillText("一期试验船 · CUSS I", c1x + c1w / 2, iy + 36);
    ctx.font = "700 17px " + FONT; ctx.fillStyle = "#CBD5E1";
    ctx.fillText("已完成深海验货：183 m", c1x + c1w / 2, iy + 68);
    ctx.restore();
    mhShipProfile(c1x + c1w / 2, iy + 225, 0.88, { thrusterPulse: true, t: t });
    ks2Shaft(c1x + c1w / 2, iy + 235, iy + ih - 50, 0.24, 1.0, { bitScale: 1.05, rotSec: t * 1.8 });
    mhTagPill("已验证 · 183 m 样品", c1x + c1w / 2, iy + ih - 32, MH_COL.gold, "center");

    // 中栏：数公里深海高压 + 坚硬玄武岩双层障碍墙 + 压力/温度上升提示
    var c2x = c1x + c1w + 22, c2w = 576;
    var geo = mhGeoLayers(c2x, iy, c2w, ih, { seaFrac: 0.14, sedFrac: 0.48, basFrac: 0.56, mohoFrac: 0.86, showRuler: false, showLayerNames: false }, t);
    ctx.save();
    // 深水高压双向挤压箭头 + 高阻玄武岩锯齿防线
    for (var k = 0; k < 3; k++) {
      var wyLine = Math.round(lerp(geo.ySea + 38, geo.ySed - 28, k / 2));
      ctx.strokeStyle = "rgba(103,232,249,0.68)"; ctx.lineWidth = 2.4;
      ctx.beginPath(); ctx.moveTo(c2x + 30, wyLine); ctx.lineTo(c2x + c2w - 30, wyLine); ctx.stroke();
    }
    mhTagPill("障碍 1 · 数公里深海高压水柱", c2x + c2w / 2, Math.round((geo.ySea + geo.ySed) * 0.5), MH_COL.cyan, "center");
    for (var r = 0; r < 3; r++) {
      var ryLine = Math.round(lerp(geo.yBas + 28, geo.yMoho - 28, r / 2));
      ctx.strokeStyle = "rgba(255,122,144,0.82)"; ctx.lineWidth = 2.8;
      ctx.beginPath();
      ctx.moveTo(c2x + 36, ryLine); ctx.lineTo(c2x + c2w * 0.35, ryLine - 12);
      ctx.lineTo(c2x + c2w * 0.65, ryLine + 12); ctx.lineTo(c2x + c2w - 36, ryLine);
      ctx.stroke();
    }
    mhTagPill("障碍 2 · 数公里致密玄武岩硬岩", c2x + c2w / 2, Math.round((geo.yBas + geo.yMoho) * 0.48), MH_COL.red, "center");
    // 底部压力 & 温度上升双仪条
    var gx0 = c2x + 24, gy0 = geo.yMoho + 22, gbw = Math.round((c2w - 64) / 2);
    var pRise = easeOutCubic(seg(p, 0.16, 0.72));
    [["深水/岩层压力 ↑", MH_COL.cyan, gx0], ["地层温度飙升 ↑", MH_COL.red, gx0 + gbw + 16]].forEach(function (gItem) {
      ctx.fillStyle = "rgba(10,18,30,0.78)";
      ctx.beginPath(); ctx.roundRect(gItem[2], gy0, gbw, 48, 8); ctx.fill();
      ctx.fillStyle = gItem[1];
      ctx.beginPath(); ctx.roundRect(gItem[2] + 10, gy0 + 32, Math.round((gbw - 20) * (0.25 + 0.70 * pRise)), 7, 3); ctx.fill();
      ctx.font = "800 15px " + FONT; ctx.fillStyle = "#F8FAFC"; ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.fillText(gItem[0], gItem[2] + 10, gy0 + 16);
    });
    ctx.restore();

    // 右栏：二期规划巨型钻探平台（虚线蓝图态 + 造价暴涨标牌）
    var c3x = c2x + c2w + 22, c3w = wx + ww - 26 - c3x;
    kolaFrostedPanel(c3x, iy, c3w, ih, { mode: "dark", alpha: 0.56, blur: 6, radius: 12, accentCol: MH_COL.red, sideBar: "top", heatGlow: 0.26 });
    ctx.save();
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "900 22px " + FONT; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("二期巨型钻探平台", c3x + c3w / 2, iy + 36);
    ctx.font = "700 17px " + FONT; ctx.fillStyle = "#FCA5A5";
    ctx.fillText("仅停留在虚线蓝图态", c3x + c3w / 2, iy + 68);
    ctx.restore();
    mhPlatformDashed(c3x + c3w / 2, iy + 325, 0.88, ease(seg(p, 0.14, 0.42)), false);
    // 造价暴涨红金标牌
    var tbx = c3x + 28, tby = iy + ih - 122, tbw = c3w - 56, tbh = 94;
    kolaFrostedPanel(tbx, tby, tbw, tbh, { mode: "dark", alpha: 0.80, blur: 6, radius: 10, accentCol: MH_COL.red, sideBar: "left" });
    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "800 17px " + FONT; ctx.fillStyle = "#FCA5A5";
    ctx.fillText("工程造价预警", tbx + 20, tby + 28);
    ctx.font = "900 26px " + FONT; ctx.fillStyle = "#FDE047";
    ctx.fillText("预算一路暴涨近十倍", tbx + 20, tby + 64);
    ctx.restore();

    mhChrome();
  };

  // ============================================================================
  // 镜9（4_1 · 01:08.07-01:17.09）：俯视动力定位放大至占屏 60% + 海流箭头 + 声呐回波 + 实时偏移仪表
  // ============================================================================
  DRAW.mohole_s2_dynamic_pos = function (p, t) {
    mhStageBg(p, t, 0.34);
    var ww = 1160, wh = 750, wx = Math.round((W - ww) / 2) - 120, wy = 118; // 占屏宽 60.4%
    kolaFrostedPanel(wx, wy, ww, wh, { mode: "dark", alpha: 0.60, blur: 10, radius: 16, accentCol: MH_COL.cyan, sideBar: "top" });

    var cx = Math.round(wx + ww * 0.50), cy = Math.round(wy + wh * 0.53);
    var R = 258; // 放大后的 180m 定位圆圈

    ctx.save();
    ctx.beginPath(); ctx.roundRect(wx + 16, wy + 58, ww - 32, wh - 74, 10); ctx.clip();
    // 柔和海面雷达同心网格
    var radBg = ctx.createRadialGradient(cx, cy, 30, cx, cy, R + 120);
    radBg.addColorStop(0, "rgba(14,116,144,0.22)");
    radBg.addColorStop(0.75, "rgba(10,25,44,0.12)");
    radBg.addColorStop(1, "rgba(10,25,44,0)");
    ctx.fillStyle = radBg; ctx.fillRect(wx, wy, ww, wh);

    // 1. 半透明海流动态箭头（自左上向右下持续冲击船体）
    for (var fi = 0; fi < 6; fi++) {
      var fp = (t * 0.38 + fi * 0.17) % 1;
      var fx = lerp(wx + 40, wx + ww - 60, fp);
      var fy = wy + 120 + (fi % 3) * 210 + Math.sin(fp * 6 + fi) * 18;
      ctx.strokeStyle = "rgba(186,230,253," + (0.34 * Math.sin(fp * Math.PI)).toFixed(2) + ")";
      ctx.lineWidth = 3.0;
      ctx.beginPath(); ctx.moveTo(fx - 46, fy - 12); ctx.lineTo(fx, fy); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(fx - 12, fy - 10); ctx.lineTo(fx, fy); ctx.lineTo(fx - 10, fy + 8); ctx.stroke();
    }

    // 2. 180 米允许漂移边界圆 + 十字雷达线
    ctx.strokeStyle = "rgba(103,232,249,0.22)"; ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.arc(cx, cy, R * 0.5, 0, 7); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(cx - R - 30, cy); ctx.lineTo(cx + R + 30, cy); ctx.moveTo(cx, cy - R - 30); ctx.lineTo(cx, cy + R + 30); ctx.stroke();

    ctx.strokeStyle = MH_COL.cyan; ctx.lineWidth = 3.2; ctx.setLineDash([12, 8]);
    ctx.beginPath(); ctx.arc(cx, cy, R, 0, 7); ctx.stroke();
    ctx.setLineDash([]);

    // 3. 四角海底声呐浮标 + 实时打回船底的声呐波束线与回波圆环
    var driftX = Math.sin(t * 1.25) * 32;
    var driftY = Math.cos(t * 0.92) * 22;
    var shipX = cx + driftX, shipY = cy + driftY;
    var buoys = [[cx - 320, cy - 210], [cx + 320, cy - 210], [cx - 320, cy + 210], [cx + 320, cy + 210]];
    buoys.forEach(function (b, idx) {
      // 声呐打回船底的亮青波束虚线
      ctx.strokeStyle = "rgba(103,232,249,0.34)"; ctx.lineWidth = 1.8; ctx.setLineDash([6, 6]);
      ctx.beginPath(); ctx.moveTo(b[0], b[1]); ctx.lineTo(shipX, shipY); ctx.stroke();
      ctx.setLineDash([]);
      for (var k = 0; k < 2; k++) {
        var ph = (t * 0.62 + idx * 0.25 + k * 0.5) % 1;
        ctx.strokeStyle = "rgba(103,232,249," + (0.76 * (1 - ph)).toFixed(2) + ")";
        ctx.lineWidth = 2.4;
        ctx.beginPath(); ctx.arc(b[0], b[1], 10 + ph * 96, 0, 7); ctx.stroke();
      }
      ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(b[0], b[1], 9, 0, 7); ctx.fill();
      ctx.fillStyle = MH_COL.cyan; ctx.beginPath(); ctx.arc(b[0], b[1], 5.5, 0, 7); ctx.fill();
    });
    ctx.restore();

    // 标题栏
    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 24px " + FONT; ctx.fillStyle = "#F8FAFC";
    ctx.fillText("全球首套无锚动力定位 · 四推进器实时纠偏", wx + 28, wy + 34);
    ctx.textAlign = "right";
    ctx.font = "800 18px " + FONT; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("海流冲击 ↔ 四角反推喷流", wx + ww - 28, wy + 34);
    ctx.restore();

    // 放大至 1.48x 的俯视 CUSS I
    mhShipTopDown(cx, cy, 1.48, t, driftX, driftY);

    // 右侧实时跳动偏移仪表卡
    var rx = wx + ww + 26, ry = 188, rw = W - rx - 72;
    var curDriftM = Math.round(118 + 38 * Math.abs(Math.sin(t * 1.25)));
    kolaFrostedPanel(rx, ry, rw, 230, { mode: "dark", alpha: 0.72, blur: 10, radius: 14, accentCol: MH_COL.cyan, sideBar: "top" });
    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "800 18px " + FONT; ctx.fillStyle = "#94A3B8";
    ctx.fillText("实时偏移监测", rx + 26, ry + 38);
    ctx.font = "900 44px Consolas,monospace"; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("≤ 180 m", rx + 26, ry + 96);
    ctx.font = "800 20px Consolas,monospace"; ctx.fillStyle = "#FDE047";
    ctx.fillText("当前偏移：" + curDriftM + " m", rx + 26, ry + 150);
    ctx.font = "700 17px " + FONT; ctx.fillStyle = "#CBD5E1";
    ctx.fillText("四台大型舷外推进器 + 水下声呐", rx + 26, ry + 194);
    ctx.restore();

    mhFrostedCallout({ x: cx + R, y: cy }, rx, 465, "不抛锚也能钉在深海", "四推进器实时反推抵消风浪漂移", MH_COL.gold, ease(seg(p, 0.14, 0.34)));
    mhChrome();
  };

  // ============================================================================
  // 镜10（4_2 · 01:17.09-01:25.89）：第一大记忆点！居中大幅 CUSS I 实拍档案展板（Ken Burns 缓慢推镜）+ 右侧 5 孔/183m/13m 玄武岩芯卡
  // ============================================================================
  DRAW.mohole_s2_core_183m = function (p, t) {
    mhStageBg(p, t, 0.44);
    var grow = easeOutCubic(seg(p, 0.08, 0.76));
    var kbScale = lerp(1.00, 1.09, easeOutCubic(seg(p, 0.0, 1.0)));

    // 左侧/居中大幅磨砂展板（占屏宽 57%）
    var fx = 88, fy = 118, fw = 1090, fh = 745;
    kolaFrostedPanel(fx, fy, fw, fh, { mode: "dark", alpha: 0.72, blur: 12, radius: 16, accentCol: MH_COL.gold, sideBar: "top" });

    var px = fx + 22, py = fy + 22, pw = fw - 44, ph = fh - 86;
    if (MOHOLE_CUSS_IMG) {
      ctx.save();
      ctx.beginPath(); ctx.roundRect(px, py, pw, ph, 10); ctx.clip();
      // 深色档案底衬 + contain 完整保留原图比例（绝不裁切钻塔顶部，温和 Ken Burns 推镜）
      ctx.fillStyle = "#09111E";
      ctx.fillRect(px, py, pw, ph);
      var kbContain = lerp(1.00, 1.04, easeOutCubic(seg(p, 0.0, 1.0)));
      var fitScale = Math.min(pw / MOHOLE_CUSS_IMG.width, ph / MOHOLE_CUSS_IMG.height) * kbContain;
      var dw = MOHOLE_CUSS_IMG.width * fitScale;
      var dh = MOHOLE_CUSS_IMG.height * fitScale;
      var dx = px + (pw - dw) * 0.5;
      var dy = py + (ph - dh) * 0.5;
      ctx.drawImage(MOHOLE_CUSS_IMG, dx, dy, dw, dh);
      // 底部轻暗渐变托起角标文字
      var capG = ctx.createLinearGradient(0, py + ph - 72, 0, py + ph);
      capG.addColorStop(0, "rgba(8,15,28,0)"); capG.addColorStop(1, "rgba(8,15,28,0.72)");
      ctx.fillStyle = capG; ctx.fillRect(px, py + ph - 72, pw, 72);
      ctx.restore();
      ctx.save();
      ctx.strokeStyle = "rgba(255,255,255,0.22)"; ctx.lineWidth = 1.2;
      ctx.beginPath(); ctx.roundRect(px, py, pw, ph, 10); ctx.stroke();
      ctx.restore();
    }
    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 22px " + FONT; ctx.fillStyle = "#F8FAFC";
    ctx.fillText("实拍：CUSS I（1961 · NSF / NAS 档案）", px + 8, fy + fh - 32);
    ctx.textAlign = "right";
    ctx.font = "800 18px Consolas,monospace"; ctx.fillStyle = MH_COL.gold;
    ctx.fillText("GUADALUPE SITE · 3,570 m", px + pw - 8, fy + fh - 32);
    ctx.restore();

    // 右侧竖排紧凑数据卡（5 口试验孔进度槽 + 最深 183 m + 最后 13 m 玄武岩岩芯圆柱示意）
    var rx = fx + fw + 28, rw = W - rx - 72;

    // 卡 1：5 口试验孔进度槽依次点亮
    kolaFrostedPanel(rx, fy, rw, 210, { mode: "dark", alpha: 0.70, blur: 10, radius: 14, accentCol: MH_COL.cyan, sideBar: "left" });
    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "800 18px " + FONT; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("一期试钻进展", rx + 26, fy + 36);
    ctx.font = "900 32px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("5 口试验孔全部达标", rx + 26, fy + 82);
    var litCount = Math.min(5, Math.max(1, Math.ceil(grow * 5)));
    var slotW = Math.round((rw - 52 - 4 * 12) / 5);
    for (var s = 0; s < 5; s++) {
      var sx = rx + 26 + s * (slotW + 12), sy = fy + 126;
      var isLit = s < litCount;
      ctx.fillStyle = isLit ? (s === 4 ? MH_COL.gold : MH_COL.cyan) : "rgba(255,255,255,0.12)";
      ctx.beginPath(); ctx.roundRect(sx, sy, slotW, 44, 8); ctx.fill();
      ctx.textAlign = "center"; ctx.font = "900 18px Consolas,monospace";
      ctx.fillStyle = isLit ? "#0F172A" : "#94A3B8";
      ctx.fillText("EM-" + (s + 1), sx + slotW / 2, sy + 23);
    }
    ctx.restore();

    // 卡 2：最深 183 m
    var c2y = fy + 234;
    kolaFrostedPanel(rx, c2y, rw, 200, { mode: "dark", alpha: 0.70, blur: 10, radius: 14, accentCol: MH_COL.gold, sideBar: "left" });
    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "800 18px " + FONT; ctx.fillStyle = "#CBD5E1";
    ctx.fillText("海底以下最深进尺", rx + 26, c2y + 38);
    ctx.font = "900 62px " + FONT; ctx.fillStyle = MH_COL.gold;
    ctx.fillText(Math.round(lerp(0, 183, grow)) + " 米", rx + 26, c2y + 106);
    ctx.font = "700 19px " + FONT; ctx.fillStyle = "#E2E8F0";
    ctx.fillText("首次穿透 170 m 远古深海沉积物", rx + 26, c2y + 164);
    ctx.restore();

    // 卡 3：最后 13 m 玄武岩岩芯（带写实岩芯圆柱示意）
    var c3y = c2y + 224, c3h = fy + fh - c3y;
    kolaFrostedPanel(rx, c3y, rw, c3h, { mode: "dark", alpha: 0.72, blur: 10, radius: 14, accentCol: MH_COL.red, sideBar: "left", heatGlow: 0.22 });
    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "800 18px " + FONT; ctx.fillStyle = "#FCA5A5";
    ctx.fillText("底部硬岩突破", rx + 26, c3y + 38);
    ctx.font = "900 38px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("最后 13 米玄武岩", rx + 26, c3y + 88);
    ctx.font = "700 18px " + FONT; ctx.fillStyle = "#CBD5E1";
    ctx.fillText("人类首次在大洋深底钻出洋壳岩芯", rx + 26, c3y + 136);
    // 写实岩芯圆柱水平示意图（沉积物段 + 深灰玄武岩硬芯段）
    var crx = rx + 26, cry = c3y + 182, crw = rw - 52, crh = 54;
    var splitX = crx + Math.round(crw * 0.62);
    var cg1 = ctx.createLinearGradient(0, cry, 0, cry + crh);
    cg1.addColorStop(0, "#78716C"); cg1.addColorStop(0.5, "#A8A29E"); cg1.addColorStop(1, "#44403C");
    ctx.fillStyle = cg1; ctx.beginPath(); ctx.roundRect(crx, cry, splitX - crx, crh, [10, 0, 0, 10]); ctx.fill();
    var cg2 = ctx.createLinearGradient(0, cry, 0, cry + crh);
    cg2.addColorStop(0, "#334155"); cg2.addColorStop(0.45, "#64748B"); cg2.addColorStop(1, "#0F172A");
    ctx.fillStyle = cg2; ctx.beginPath(); ctx.roundRect(splitX, cry, crx + crw - splitX, crh, [0, 10, 10, 0]); ctx.fill();
    ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 2.2;
    ctx.beginPath(); ctx.roundRect(crx, cry, crw, crh, 10); ctx.stroke();
    ctx.textAlign = "center"; ctx.font = "800 16px " + FONT; ctx.fillStyle = "#0F172A";
    ctx.fillText("沉积物 170 m", (crx + splitX) / 2, cry + crh / 2 + 1);
    ctx.fillStyle = "#FDE047";
    ctx.fillText("玄武岩 13 m", (splitX + crx + crw) / 2, cry + crh / 2 + 1);
    ctx.restore();

    mhChrome();
  };

  // ============================================================================
  // 镜11（4_3 · 01:25.89-01:35.39 · 全新组件）：占屏 72% 动态侧视剖面「船在晃，钻杆就弯」（严禁复用俯视图！）
  // ============================================================================
  DRAW.mohole_s2_pipe_bend = function (p, t) {
    mhStageBg(p, t, 0.38);
    var ww = 1380, wh = 755, wx = Math.round((W - ww) / 2), wy = 114; // 占屏宽 71.9%
    kolaFrostedPanel(wx, wy, ww, wh, { mode: "dark", alpha: 0.68, blur: 10, radius: 14, accentCol: MH_COL.red, sideBar: "top", heatGlow: 0.16 });

    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 26px " + FONT; ctx.fillStyle = "#F8FAFC";
    ctx.fillText("动力定位为什么是突破：海面差一米 · 海底难对准", wx + 28, wy + 36);
    ctx.textAlign = "right";
    ctx.font = "800 18px " + FONT; ctx.fillStyle = MH_COL.red;
    ctx.fillText("3,570 米超长钻杆柔性弯曲风险", wx + ww - 28, wy + 36);
    ctx.restore();

    var ix = wx + 24, iy = wy + 64, iw = ww - 48, ih = wh - 86;
    var geo = mhGeoLayers(ix, iy, iw, ih, { seaFrac: 0.21, sedFrac: 0.78, basFrac: 0.87, mohoFrac: 0.96, showLayerNames: false }, t);

    // 顶部海浪带动 CUSS I 左右摇晃（平滑正弦低频摇摆）
    var holeX = Math.round(ix + iw * 0.48);
    var sway = Math.sin(t * 2.1) * 74;
    var shipX = holeX + sway;
    var yTop = geo.ySea + 6, yBed = geo.ySed;

    // 船身摇晃双向红色偏移警示箭头
    ctx.save();
    ctx.strokeStyle = "#FF4D6D"; ctx.lineWidth = 3.0;
    ctx.beginPath(); ctx.moveTo(holeX - 110, geo.ySea - 62); ctx.lineTo(holeX + 110, geo.ySea - 62); ctx.stroke();
    ctx.fillStyle = "#FF4D6D";
    ctx.beginPath(); ctx.moveTo(holeX - 122, geo.ySea - 62); ctx.lineTo(holeX - 104, geo.ySea - 70); ctx.lineTo(holeX - 104, geo.ySea - 54); ctx.closePath(); ctx.fill();
    ctx.beginPath(); ctx.moveTo(holeX + 122, geo.ySea - 62); ctx.lineTo(holeX + 104, geo.ySea - 70); ctx.lineTo(holeX + 104, geo.ySea - 54); ctx.closePath(); ctx.fill();
    mhTagPill("风浪摇晃偏移", holeX, geo.ySea - 94, MH_COL.red, "center");

    // 基准垂直参考线（理想无偏移轴线）
    ctx.strokeStyle = "rgba(103,232,249,0.34)"; ctx.lineWidth = 1.6; ctx.setLineDash([6, 6]);
    ctx.beginPath(); ctx.moveTo(holeX, yTop); ctx.lineTo(holeX, yBed); ctx.stroke();
    ctx.setLineDash([]);

    // 3,570 米超长钻杆明显的柔和 S 形弯曲摆动（贝塞尔三次曲线）
    var cp1x = shipX + sway * 0.28, cp1y = lerp(yTop, yBed, 0.34);
    var cp2x = holeX - sway * 0.22, cp2y = lerp(yTop, yBed, 0.68);
    ctx.lineCap = "round";
    ctx.strokeStyle = "rgba(255,77,109,0.32)"; ctx.lineWidth = 16;
    ctx.beginPath(); ctx.moveTo(shipX, yTop); ctx.bezierCurveTo(cp1x, cp1y, cp2x, cp2y, holeX, yBed + 38); ctx.stroke();
    ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 6.2;
    ctx.beginPath(); ctx.moveTo(shipX, yTop); ctx.bezierCurveTo(cp1x, cp1y, cp2x, cp2y, holeX, yBed + 38); ctx.stroke();

    // 钻杆中段受力弯曲警示标注（无孤立无标签短红线）
    var midY = Math.round(lerp(yTop, yBed, 0.46));
    mhTagPill("3,570 m 钻杆受弯 · 随时折断", ix + iw - 36, midY, MH_COL.red, "right");

    // 底部海底极小目标孔 + 右下局部放大镜特写圈！
    ctx.fillStyle = "#0F172A"; ctx.beginPath(); ctx.ellipse(holeX, yBed + 2, 16, 6, 0, 0, 7); ctx.fill();
    ctx.strokeStyle = "#67E8F9"; ctx.lineWidth = 2.6; ctx.stroke();

    // 放大镜圆框（居中偏右下方）
    var magX = ix + iw - 230, magY = yBed - 66, magR = 104;
    ctx.strokeStyle = "#67E8F9"; ctx.lineWidth = 2.2; ctx.setLineDash([5, 4]);
    ctx.beginPath(); ctx.moveTo(holeX + 18, yBed); ctx.lineTo(magX - magR, magY); ctx.stroke();
    ctx.setLineDash([]);

    ctx.save();
    ctx.beginPath(); ctx.arc(magX, magY, magR, 0, 7); ctx.fillStyle = "#0B1628"; ctx.fill(); ctx.clip();
    // 放大镜内海底孔口 + 轻微倾斜对准的钻杆
    ctx.fillStyle = "#3B342D"; ctx.fillRect(magX - magR, magY + 18, magR * 2, magR);
    ctx.fillStyle = "#0F172A"; ctx.fillRect(magX - 18, magY + 18, 36, magR);
    ctx.strokeStyle = "#67E8F9"; ctx.lineWidth = 2.6;
    ctx.strokeRect(magX - 18, magY + 18, 36, magR);
    // 倾斜钻杆插入孔口
    ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 8.5;
    ctx.beginPath(); ctx.moveTo(magX + sway * 0.25, magY - magR); ctx.lineTo(magX, magY + 54); ctx.stroke();
    ctx.strokeStyle = "#FF4D6D"; ctx.lineWidth = 2.4; ctx.setLineDash([4, 3]);
    ctx.beginPath(); ctx.moveTo(magX, magY - magR); ctx.lineTo(magX, magY + 54); ctx.stroke();
    ctx.setLineDash([]);
    ctx.restore();
    ctx.strokeStyle = "#67E8F9"; ctx.lineWidth = 3.2;
    ctx.beginPath(); ctx.arc(magX, magY, magR, 0, 7); ctx.stroke();
    mhTagPill("海底极小孔口特写", magX, magY + magR + 22, MH_COL.cyan, "center");

    ctx.restore();
    // 摇摆的 CUSS I 船体
    mhShipProfile(shipX, geo.ySea - 4, 1.05, { thrusterPulse: true, t: t });
    mhChrome();
  };

  // ============================================================================
  // 镜12（5_1 · 01:35.39-01:42.51）：150 万美元 · 肯尼迪复古电报/公文质感磨砂卡
  // ============================================================================
  DRAW.mohole_s2_jfk_150w = function (p, t) {
    mhStageBg(p, t, 0.36);
    // 左半屏：183 m / 3,570 m 成果紧凑小柱卡
    var lx = 96, ly = 148, lw = 520, lh = 660;
    kolaFrostedPanel(lx, ly, lw, lh, { mode: "dark", alpha: 0.68, blur: 10, radius: 14, accentCol: MH_COL.cyan, sideBar: "top" });
    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 24px " + FONT; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("一期试钻成果", lx + 26, ly + 38);
    ctx.restore();
    var geo = mhGeoLayers(lx + 22, ly + 66, lw - 44, lh - 88, { seaFrac: 0.22, sedFrac: 0.66, basFrac: 0.78, mohoFrac: 0.90, showLayerNames: false }, t);
    var sx = Math.round(lx + lw * 0.54);
    mhShipProfile(sx, geo.ySea - 4, 0.72, { t: t });
    ks2Shaft(sx, geo.ySea + 6, geo.yMoho, 0.66, 1.0, { sealedCap: true });
    mhTagPill("已钻 183 m", sx + 22, geo.yBas - 4, MH_COL.gold, "left");

    // 右半屏：大号复古电报/白宫公文质感磨砂卡（情绪抬高一格，为预算爆炸蓄力！）
    var rx = 665, ry = 148, rw = 1155, rh = 660;
    var aTele = ease(seg(p, 0.08, 0.32));
    ctx.save(); ctx.globalAlpha = aTele;
    kolaFrostedPanel(rx, ry, rw, rh, { mode: "dark", alpha: 0.76, blur: 12, radius: 16, accentCol: MH_COL.gold, sideBar: "top", heatGlow: 0.14 });
    // 复古电报双线内边框
    ctx.strokeStyle = "rgba(253,224,71,0.36)"; ctx.lineWidth = 1.6;
    ctx.beginPath(); ctx.roundRect(rx + 24, ry + 26, rw - 48, rh - 52, 10); ctx.stroke();

    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "800 18px Consolas,monospace"; ctx.fillStyle = "#FDE047";
    ctx.fillText("THE WHITE HOUSE · WESTERN UNION TELEGRAM · APRIL 1961", rx + 56, ry + 68);
    ctx.strokeStyle = "rgba(253,224,71,0.28)"; ctx.lineWidth = 1.2;
    ctx.beginPath(); ctx.moveTo(rx + 56, ry + 94); ctx.lineTo(rx + rw - 56, ry + 94); ctx.stroke();

    ctx.font = "900 46px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("1961.04 美国总统肯尼迪贺电", rx + 56, ry + 162);

    // 复古引文条
    ctx.fillStyle = "rgba(253,224,71,0.12)";
    ctx.beginPath(); ctx.roundRect(rx + 56, ry + 224, rw - 112, 134, 10); ctx.fill();
    ctx.fillStyle = MH_COL.gold;
    ctx.fillRect(rx + 56, ry + 224, 6, 134);
    ctx.font = "900 34px " + FONT; ctx.fillStyle = "#FEF08A";
    ctx.fillText("「深海钻探的历史性科学里程碑」", rx + 88, ry + 276);
    ctx.font = "700 22px " + FONT; ctx.fillStyle = "#E2E8F0";
    ctx.fillText("证明人类首次能在 3,570 米无锚深海稳定取芯", rx + 88, ry + 324);

    // 底部亮眼低成本反差标牌
    ctx.font = "800 22px " + FONT; ctx.fillStyle = "#94A3B8";
    ctx.fillText("一期全部花费", rx + 56, ry + 430);
    ctx.font = "900 72px " + FONT; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("仅约 150 万美元", rx + 56, ry + 516);
    ctx.font = "800 22px " + FONT; ctx.fillStyle = "#BAE6FD";
    ctx.fillText("花小钱办大事 · 但正式工程放大后，画风彻底反转 →", rx + 56, ry + 586);
    ctx.restore();

    mhChrome();
  };

  // ============================================================================
  // 镜13（5_2 · 01:42.51-01:55.37）：占屏 72% 同尺对比「0 口穿透」· 183m vs 5,000-10,000m（差距 >95%）
  // ============================================================================
  DRAW.mohole_s2_unbroken_moho = function (p, t) {
    mhStageBg(p, t, 0.40);
    var ww = 1380, wh = 755, wx = Math.round((W - ww) / 2), wy = 114;
    kolaFrostedPanel(wx, wy, ww, wh, { mode: "dark", alpha: 0.68, blur: 10, radius: 14, accentCol: MH_COL.gold, sideBar: "top", heatGlow: 0.20 });

    // 顶部冷峻大字印记「0 口穿透」
    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 26px " + FONT; ctx.fillStyle = "#F8FAFC";
    ctx.fillText("183 米只是样品，不是终点 · 同比例尺真实差距", wx + 28, wy + 38);
    // 右上冷峻印章
    var sx0 = wx + ww - 228, sy0 = wy + 14;
    ctx.fillStyle = "rgba(185,28,28,0.28)";
    ctx.strokeStyle = "#FF4D6D"; ctx.lineWidth = 2.4;
    ctx.beginPath(); ctx.roundRect(sx0, sy0, 200, 48, 8); ctx.fill(); ctx.stroke();
    ctx.textAlign = "center"; ctx.font = "900 28px " + FONT; ctx.fillStyle = "#FCA5A5";
    ctx.fillText("0 口穿透", sx0 + 100, sy0 + 25);
    ctx.restore();

    var ix = wx + 24, iy = wy + 72, iw = ww - 48, ih = wh - 96;
    var geo = mhGeoLayers(ix, iy, iw, ih, { seaFrac: 0.16, sedFrac: 0.28, basFrac: 0.34, mohoFrac: 0.86, showRuler: false, showLayerNames: false }, t);

    // 同一把垂直标尺：海底 0 m → 实际 183 m（真实极小金段）→ 5,000-10,000 m 莫霍面！
    var axisX = Math.round(ix + iw * 0.34);
    var y0 = geo.ySed, yTarget = geo.yMoho;
    var y183 = y0 + 22; // 真实比例下仅占 3% 的极小一截
    mhShipProfile(axisX, geo.ySea - 4, 0.78, { t: t });

    // 钻杆金线只走过极小一截 183m，下方漫长青线直抵莫霍面
    ks2Shaft(axisX, geo.ySea + 6, yTarget, (y183 - geo.ySea) / (yTarget - geo.ySea), 1.0, { bitScale: 1.05, rotSec: 0 });

    // 左侧真实刻度标尺（0m / 183m / 5,000m / 10,000m）
    ctx.save();
    var rX = ix + 48;
    ctx.strokeStyle = "rgba(226,232,240,0.45)"; ctx.lineWidth = 2.0;
    ctx.beginPath(); ctx.moveTo(rX, y0); ctx.lineTo(rX, yTarget); ctx.stroke();
    [[y0, "0 m 海底", "#BAE6FD", 0], [y183, "183 m（实钻终点）", "#FDE047", 0], [Math.round(lerp(y0, yTarget, 0.5)), "5,000 m", "#CBD5E1", 0], [yTarget, "5,000–10,000 m 莫霍面", "#FF7A90", -18]].forEach(function (tk) {
      ctx.strokeStyle = tk[2]; ctx.lineWidth = 2.2;
      ctx.beginPath(); ctx.moveTo(rX, tk[0]); ctx.lineTo(rX + 14, tk[0]); ctx.stroke();
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "800 18px " + FONT; ctx.fillStyle = tk[2];
      ctx.fillText(tk[1], rX + 20, tk[0] + tk[3]);
    });

    // 右侧红色虚线大框：标注「未达莫霍面（差距 >95%）」
    var boxX = axisX + 95, boxY = y183 + 10, boxW = ix + iw - boxX - 36, boxH = yTarget - y183 - 18;
    ctx.fillStyle = "rgba(185,28,28,0.16)";
    ctx.strokeStyle = "#FF4D6D"; ctx.lineWidth = 2.8; ctx.setLineDash([10, 7]);
    ctx.beginPath(); ctx.roundRect(boxX, boxY, boxW, boxH, 12); ctx.fill(); ctx.stroke();
    ctx.setLineDash([]);

    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "900 44px " + FONT; ctx.fillStyle = "#FCA5A5";
    ctx.fillText("未达莫霍面", boxX + boxW / 2, boxY + boxH * 0.36);
    ctx.font = "900 54px " + FONT; ctx.fillStyle = "#FDE047";
    ctx.fillText("差距 > 95%", boxX + boxW / 2, boxY + boxH * 0.56);
    ctx.font = "800 22px " + FONT; ctx.fillStyle = "#E2E8F0";
    ctx.fillText("先验一孔再扩，是探矿也是工程的铁律", boxX + boxW / 2, boxY + boxH * 0.76);
    ctx.restore();

    mhChrome();
  };

  // ============================================================================
  // 镜14（5_3 · 01:55.37-02:01.74）：跨太平洋飞线至夏威夷毛伊岛以北（22.30°N, 156.10°W）
  // ============================================================================
  DRAW.mohole_s2_maui_1965 = function (p, t) {
    mhBg(p, t);
    var pGuad = mapProject(MOHOLE_GUAD);
    var pMaui = mapProject(MOHOLE_MAUI);
    var lp = easeOutCubic(seg(p, 0.08, 0.72));
    var mx = lerp(pGuad.x, pMaui.x, lp), my = lerp(pGuad.y, pMaui.y, lp);

    ctx.save();
    ctx.lineCap = "round";
    ctx.strokeStyle = "rgba(8,15,28,0.68)"; ctx.lineWidth = 9.0; ctx.setLineDash([14, 9]);
    ctx.beginPath(); ctx.moveTo(pGuad.x, pGuad.y); ctx.lineTo(mx, my); ctx.stroke();
    ctx.strokeStyle = MH_COL.cyan; ctx.lineWidth = 4.2;
    ctx.beginPath(); ctx.moveTo(pGuad.x, pGuad.y); ctx.lineTo(mx, my); ctx.stroke();
    ctx.setLineDash([]);

    for (var i = 0; i < 3; i++) {
      var ph = (t * 0.55 + i * 0.33) % 1;
      ctx.globalAlpha = (1 - ph) * 0.82;
      ctx.strokeStyle = MH_COL.cyan; ctx.lineWidth = 2.8;
      ctx.beginPath(); ctx.arc(pMaui.x, pMaui.y, 14 + ph * 86, 0, 7); ctx.stroke();
    }
    ctx.globalAlpha = 1;
    ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(pMaui.x, pMaui.y, 10, 0, 7); ctx.fill();
    ctx.fillStyle = MH_COL.red; ctx.beginPath(); ctx.arc(pMaui.x, pMaui.y, 6, 0, 7); ctx.fill();
    ctx.restore();

    mhFrostedCallout(pMaui, 1130, 260, "1965 · 选址夏威夷毛伊岛以北", "正式工程一放大 · 图纸与预算瞬间失控", MH_COL.cyan, ease(seg(p, 0.14, 0.36)));
    mhFrostedHud({ label: "二期正式选址", value: "毛伊岛以北", sub: "22.30°N, 156.10°W · 夏威夷外海", progress01: lp, accent: MH_COL.cyan });
    mhChrome("22.30°N, 156.10°W · 毛伊岛以北");
  };

  // ============================================================================
  // 镜15（6_1 · 02:01.74-02:10.30）：预算失控满屏主角（左面积图拉满+高速滚动暴涨 vs 右 0% 死锁红条+放大蓝图）
  // ============================================================================
  DRAW.mohole_s2_budget_surge = function (p, t) {
    mhStageBg(p, t, 0.42);
    var lp = easeOutCubic(seg(p, 0.08, 0.72));

    // 左大卡：面积图拉满 + 顶部高速滚动暴涨计数器（1,400万 → 5,700万 → 1.2亿）
    var gx = 84, gy = 118, gw = 1110, gh = 750;
    kolaFrostedPanel(gx, gy, gw, gh, { mode: "dark", alpha: 0.72, blur: 10, radius: 16, accentCol: MH_COL.red, sideBar: "top", heatGlow: 0.36 });

    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "800 20px " + FONT; ctx.fillStyle = "#FCA5A5";
    ctx.fillText("二期工程预算暴涨曲线（美元）", gx + 32, gy + 38);

    // 顶部高速滚动暴涨数字
    var curBudget = lp < 0.5 ? lerp(1400, 5700, lp * 2) : lerp(5700, 12000, (lp - 0.5) * 2);
    var budgetStr = curBudget >= 10000 ? ("超 " + (curBudget / 10000).toFixed(1) + " 亿美元") : ("约 " + fmt(Math.round(curBudget)) + " 万美元");
    ctx.font = "900 58px " + FONT; ctx.fillStyle = lp > 0.5 ? "#FF4D6D" : "#FDE047";
    ctx.fillText(budgetStr, gx + 32, gy + 98);

    // 面积折线图区
    var xL = gx + 68, xR = gx + gw - 62, yB = gy + gh - 74, yT = gy + 168;
    ctx.strokeStyle = "rgba(255,255,255,0.10)"; ctx.lineWidth = 1.2;
    for (var gi = 0; gi <= 4; gi++) {
      var gyLine = Math.round(lerp(yB, yT, gi / 4));
      ctx.beginPath(); ctx.moveTo(xL, gyLine); ctx.lineTo(xR, gyLine); ctx.stroke();
    }

    var nodes = [
      { x: Math.round(lerp(xL, xR, 0.08)), y: Math.round(lerp(yB, yT, 0.12)), lbl: "最初估算", val: "约 1,400 万", col: MH_COL.gold, t0: 0.06, t1: 0.20, ox: 0, oy: -44 },
      { x: Math.round(lerp(xL, xR, 0.50)), y: Math.round(lerp(yB, yT, 0.48)), lbl: "船未造已花", val: "约 5,700 万", col: MH_COL.red, t0: 0.34, t1: 0.50, ox: 120, oy: 44 },
      { x: Math.round(lerp(xL, xR, 0.90)), y: Math.round(lerp(yB, yT, 0.92)), lbl: "后期估算飙至", val: "超 1.2 亿美元", col: MH_COL.red, t0: 0.56, t1: 0.72, ox: -86, oy: -12 }
    ];
    var seg1 = clamp(lp * 2, 0, 1), seg2 = clamp(lp * 2 - 1, 0, 1);
    var p1x = lerp(nodes[0].x, nodes[1].x, seg1), p1y = lerp(nodes[0].y, nodes[1].y, seg1);
    var p2x = lerp(nodes[1].x, nodes[2].x, seg2), p2y = lerp(nodes[1].y, nodes[2].y, seg2);

    if (lp > 0.02) {
      var areaG = ctx.createLinearGradient(0, yT, 0, yB);
      areaG.addColorStop(0, "rgba(239,68,68,0.42)");
      areaG.addColorStop(1, "rgba(239,68,68,0.04)");
      ctx.fillStyle = areaG;
      ctx.beginPath();
      ctx.moveTo(nodes[0].x, yB); ctx.lineTo(nodes[0].x, nodes[0].y); ctx.lineTo(p1x, p1y);
      if (seg2 > 0.01) { ctx.lineTo(p2x, p2y); ctx.lineTo(p2x, yB); } else { ctx.lineTo(p1x, yB); }
      ctx.closePath(); ctx.fill();
    }

    ctx.lineCap = "round"; ctx.lineJoin = "round";
    ctx.strokeStyle = "#FF4D6D"; ctx.lineWidth = 5.4;
    ctx.beginPath(); ctx.moveTo(nodes[0].x, nodes[0].y); ctx.lineTo(p1x, p1y);
    if (seg2 > 0.01) ctx.lineTo(p2x, p2y);
    ctx.stroke();

    nodes.forEach(function (nd) {
      var a = ease(seg(p, nd.t0, nd.t1));
      if (a <= 0.02) return;
      ctx.save(); ctx.globalAlpha = a;
      if (Math.abs(nd.ox) > 20 || Math.abs(nd.oy) > 36) {
        ctx.strokeStyle = "rgba(255,255,255,0.36)"; ctx.lineWidth = 1.5; ctx.setLineDash([4, 4]);
        ctx.beginPath(); ctx.moveTo(nd.x, nd.y); ctx.lineTo(nd.x + nd.ox * 0.55, nd.y + nd.oy * 0.65); ctx.stroke();
        ctx.setLineDash([]);
      }
      ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(nd.x, nd.y, 11, 0, 7); ctx.fill();
      ctx.fillStyle = nd.col; ctx.beginPath(); ctx.arc(nd.x, nd.y, 6.8, 0, 7); ctx.fill();
      var tx = Math.round(nd.x + nd.ox), ty = Math.round(nd.y + nd.oy);
      ctx.textAlign = nd.ox < -20 ? "right" : (nd.ox > 20 ? "left" : "center");
      ctx.textBaseline = "middle";
      ctx.font = "900 32px " + FONT; ctx.fillStyle = nd.col;
      ctx.fillText(nd.val, tx, ty - 16);
      ctx.font = "800 19px " + FONT; ctx.fillStyle = "#E2E8F0";
      ctx.fillText(nd.lbl, tx, ty + 18);
      ctx.restore();
    });
    ctx.restore();

    // 右侧大卡：「船体建造进度：0%」死锁红条 + 放大蓝图线框
    var rx = gx + gw + 28, rw = W - rx - 72;
    kolaFrostedPanel(rx, gy, rw, gh, { mode: "dark", alpha: 0.72, blur: 10, radius: 16, accentCol: MH_COL.red, sideBar: "top", heatGlow: 0.34 });
    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "800 20px " + FONT; ctx.fillStyle = "#FCA5A5";
    ctx.fillText("巨型平台实建进度", rx + 32, gy + 42);
    ctx.font = "900 72px Consolas,monospace"; ctx.fillStyle = "#FF4D6D";
    ctx.fillText("0%", rx + 32, gy + 114);
    // 死锁红条
    ctx.fillStyle = "rgba(255,77,109,0.16)";
    ctx.strokeStyle = "#FF4D6D"; ctx.lineWidth = 2.0;
    ctx.beginPath(); ctx.roundRect(rx + 32, gy + 170, rw - 64, 34, 8); ctx.fill(); ctx.stroke();
    ctx.textAlign = "center"; ctx.font = "900 18px " + FONT; ctx.fillStyle = "#FCA5A5";
    ctx.fillText("LOCKED · 船体未下水", rx + rw / 2, gy + 188);
    ctx.restore();

    // 放大蓝图线框
    mhPlatformDashed(rx + rw / 2, gy + 540, 1.18, 0.92, false);
    mhTagPill("毛伊岛以北 · 蓝图空转", rx + rw / 2, gy + gh - 42, MH_COL.cyan, "center");

    mhChrome("22.30°N, 156.10°W · 毛伊岛以北");
  };

  // ============================================================================
  // 镜16（6_2 · 02:10.30-02:14.39）：1966 终止瞬间！倾斜大红章「叫停 · 停供」伴随微震砸在正中，对比 5,700 万 / 183 m
  // ============================================================================
  DRAW.mohole_s2_cancel_1966 = function (p, t) {
    var slam = seg(p, 0.22, 0.36);
    var shakeMag = (p >= 0.22 && p <= 0.44) ? (1 - (p - 0.22) / 0.22) * 7.5 : 0;
    var shX = Math.round(Math.sin(t * 72) * shakeMag);
    var shY = Math.round(Math.cos(t * 64) * shakeMag * 0.7);

    ctx.save();
    ctx.translate(shX, shY);
    mhStageBg(p, t, 0.46);

    // 居中高潮痛感对比主舞台
    var ww = 1440, wh = 680, wx = Math.round((W - ww) / 2), wy = 148;
    kolaFrostedPanel(wx, wy, ww, wh, { mode: "dark", alpha: 0.74, blur: 12, radius: 16, accentCol: MH_COL.red, sideBar: "top", heatGlow: 0.44 });

    ctx.save();
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "800 22px " + FONT; ctx.fillStyle = "#FCA5A5";
    ctx.fillText("1966 · 美国国会正式拒绝继续拨款", W / 2, wy + 52);

    // 左右强烈对比账单（向两侧拉开，为下方正中红章留足呼吸空间，零压字）
    var mid = W / 2;
    ctx.font = "800 24px " + FONT; ctx.fillStyle = "#CBD5E1";
    ctx.fillText("累计已花", mid - 410, wy + 150);
    ctx.font = "900 78px " + FONT; ctx.fillStyle = "#FDE047";
    ctx.fillText("5,700 万", mid - 410, wy + 236);
    ctx.font = "800 24px " + FONT; ctx.fillStyle = "#FCA5A5";
    ctx.fillText("美元（巨型船仍未建成）", mid - 410, wy + 304);

    ctx.strokeStyle = "rgba(255,255,255,0.18)"; ctx.lineWidth = 2.0;
    ctx.beginPath(); ctx.moveTo(mid, wy + 115); ctx.lineTo(mid, wy + 340); ctx.stroke();

    ctx.font = "800 24px " + FONT; ctx.fillStyle = "#CBD5E1";
    ctx.fillText("最终实钻深度", mid + 410, wy + 150);
    ctx.font = "900 78px " + FONT; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("183 米", mid + 410, wy + 236);
    ctx.font = "800 24px " + FONT; ctx.fillStyle = "#BAE6FD";
    ctx.fillText("地幔莫霍面未能触达", mid + 410, wy + 304);
    ctx.restore();

    // 底部消散的虚线平台轮廓（极淡 0.18 透明度，确保正中红章干净无杂乱）
    mhPlatformDashed(W / 2, wy + 575, 0.85, 0.18, true);

    // 砸落红闪
    if (p >= 0.22 && p <= 0.42) {
      var flashA = 0.24 * (1 - (p - 0.22) / 0.20);
      ctx.fillStyle = "rgba(239,68,68," + flashA.toFixed(2) + ")";
      ctx.fillRect(0, 0, W, H);
    }

    // 正中偏下倾斜大红章「国会停供 · 叫停」砸落（与上方 5,700 万 / 183 米 彻底零遮挡！）
    if (p >= 0.20) {
      var stScale = lerp(2.15, 1.0, easeOutCubic(slam));
      var stA = clamp((p - 0.20) / 0.08, 0, 1);
      ctx.save();
      ctx.globalAlpha = stA;
      ctx.translate(W / 2, wy + 480);
      ctx.rotate(-0.10);
      ctx.scale(stScale, stScale);
      ctx.fillStyle = "rgba(127,29,29,0.92)";
      ctx.strokeStyle = "#FF4D6D"; ctx.lineWidth = 7.0;
      ctx.beginPath(); ctx.roundRect(-245, -72, 490, 144, 14); ctx.fill(); ctx.stroke();
      ctx.strokeStyle = "rgba(254,202,202,0.75)"; ctx.lineWidth = 2.2;
      ctx.beginPath(); ctx.roundRect(-231, -58, 462, 116, 8); ctx.stroke();
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.font = "900 62px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("国会停供 · 叫停", 0, -4);
      ctx.font = "800 19px Consolas,monospace"; ctx.fillStyle = "#FECACA";
      ctx.fillText("PROJECT MOHOLE TERMINATED · 1966", 0, 42);
      ctx.restore();
    }

    ctx.restore();
    mhChrome("22.30°N, 156.10°W · 毛伊岛以北");
  };

  // ============================================================================
  // 镜17（6_3 · 02:14.39-02:25.49）：1968 格洛玛挑战者号全球取芯（纯海面经巴拿马运河绕行，绝不斜穿南美大陆，避开左下成果卡）
  // ============================================================================
  DRAW.mohole_s2_glomar_1968 = function (p, t) {
    mhBg(p, t);
    // 主线：大西洋深海取芯（墨西哥湾 → 西大西洋 → 大西洋中脊 → 佛得角海盆 → 南大西洋扩张带）
    var atlSites = [
      { ll: [-91.0, 24.8], name: "墨西哥湾 · 航次 1", align: "right", ox: -14, oy: -26 },
      { ll: [-73.5, 27.5], name: "西大西洋" },
      { ll: [-45.0, 26.0], name: "大西洋中脊", align: "left", ox: 16, oy: -22, cyan: true },
      { ll: [-30.0, 12.0], name: "佛得角海盆" },
      { ll: [-22.0, -14.0], name: "南大西洋扩张带", align: "left", ox: 16, oy: 0 }
    ];
    // 太平洋支线：自加勒比海经巴拿马运河纯海面进入东太平洋/中太平洋（所有航点严格在卡片上方 y<540，绝不穿陆地、绝不被卡片压住！）
    var pacSites = [
      { ll: [-91.0, 24.8] },
      { ll: [-82.5, 19.0] },
      { ll: [-79.9, 9.0], name: "巴拿马运河", align: "left", ox: 14, oy: 24 },
      { ll: [-98.0, 14.5], name: "东太平洋洋隆", align: "left", ox: 14, oy: -26 },
      { ll: [-122.0, 24.0], name: "中太平洋取芯", align: "right", ox: -16, oy: -22, cyan: true }
    ];
    var atlPts = atlSites.map(function (s) { return { pt: mapProject(s.ll), s: s }; });
    var pacPts = pacSites.map(function (s) { return { pt: mapProject(s.ll), s: s }; });
    var prog = easeOutCubic(seg(p, 0.06, 0.80));
    var nAtl = Math.max(1, Math.ceil(prog * atlPts.length));
    var nPac = Math.max(1, Math.ceil(clamp((prog - 0.18) / 0.82, 0, 1) * pacPts.length));

    function drawOceanTrack(arr, count, col) {
      if (count < 2) return;
      ctx.save();
      ctx.lineCap = "round"; ctx.lineJoin = "round";
      ctx.strokeStyle = "rgba(8,15,28,0.68)"; ctx.lineWidth = 8.4;
      ctx.beginPath(); ctx.moveTo(arr[0].pt.x, arr[0].pt.y);
      for (var i = 1; i < count; i++) ctx.lineTo(arr[i].pt.x, arr[i].pt.y);
      ctx.stroke();
      ctx.strokeStyle = col; ctx.lineWidth = 4.0;
      ctx.stroke();
      ctx.restore();
    }

    drawOceanTrack(atlPts, nAtl, MH_COL.gold);
    drawOceanTrack(pacPts, nPac, MH_COL.cyan);

    function drawNodes(arr, count, dotCol) {
      ctx.save();
      for (var j = 0; j < count; j++) {
        var it = arr[j];
        if (j === count - 1) {
          var ph = (t * 0.7) % 1;
          ctx.strokeStyle = "rgba(103,232,249," + (0.85 * (1 - ph)).toFixed(2) + ")"; ctx.lineWidth = 2.6;
          ctx.beginPath(); ctx.arc(it.pt.x, it.pt.y, 12 + ph * 34, 0, 7); ctx.stroke();
        }
        ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(it.pt.x, it.pt.y, 9.0, 0, 7); ctx.fill();
        ctx.fillStyle = dotCol; ctx.beginPath(); ctx.arc(it.pt.x, it.pt.y, 5.6, 0, 7); ctx.fill();
        if (it.s.name && it.s.align) {
          mhTagPill(it.s.name, it.pt.x + (it.s.ox || 0), it.pt.y + (it.s.oy || 0), it.s.cyan ? MH_COL.cyan : MH_COL.gold, it.s.align);
        }
      }
      ctx.restore();
    }
    drawNodes(atlPts, nAtl, MH_COL.gold);
    if (prog > 0.20) drawNodes(pacPts, nPac, MH_COL.cyan);

    // 左下角简洁成果磨砂卡（y=615..855，与太平洋航点 y<520 彻底错开零压盖）
    var bx = 84, by = 615, bw = 580, bh = 236;
    kolaFrostedPanel(bx, by, bw, bh, { mode: "dark", alpha: 0.74, blur: 10, radius: 14, accentCol: MH_COL.gold, sideBar: "left" });
    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "800 18px " + FONT; ctx.fillStyle = MH_COL.gold;
    ctx.fillText("DSDP 全球深海钻探成果", bx + 28, by + 36);
    ctx.font = "900 30px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("1968 · 格洛玛挑战者号接棒", bx + 28, by + 84);
    ctx.font = "800 21px " + FONT; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("✓ 全球大洋钻取海底岩芯", bx + 28, by + 142);
    ctx.font = "800 21px " + FONT; ctx.fillStyle = "#FEF08A";
    ctx.fillText("✓ 直接验证海底扩张与板块构造", bx + 28, by + 190);
    ctx.restore();

    mhFrostedHud({ label: "深海钻探计划", value: "全球取芯", sub: "动力定位与深海钻探活了下来", progress01: prog, accent: MH_COL.gold });
    mhChrome("大西洋 / 太平洋 · DSDP 全球航迹");
  };

  // ============================================================================
  // 镜18（6_4 · 02:25.49-02:40.21）：双节点传承连线舞台（左莫霍计划 1961 → 金色能量流 → 右 DSDP 1968）
  // ============================================================================
  DRAW.mohole_s2_tech_handoff = function (p, t) {
    mhStageBg(p, t, 0.42);
    var ww = 1520, wh = 680, wx = Math.round((W - ww) / 2), wy = 148;
    kolaFrostedPanel(wx, wy, ww, wh, { mode: "dark", alpha: 0.68, blur: 12, radius: 16, accentCol: MH_COL.gold, sideBar: "top" });

    ctx.save();
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "900 34px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("莫霍面至今没穿过，不等于白花钱", W / 2, wy + 56);
    ctx.restore();

    // 左节点：莫霍计划（1961 · 动力定位 + 深海钻探）
    var cw = 520, ch = 350, cy = wy + 132;
    var xL = wx + 56, xR = wx + ww - 56 - cw;
    kolaFrostedPanel(xL, cy, cw, ch, { mode: "dark", alpha: 0.72, blur: 8, radius: 14, accentCol: MH_COL.gold, sideBar: "top" });
    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "800 18px Consolas,monospace"; ctx.fillStyle = MH_COL.gold;
    ctx.fillText("1961 · PHASE 1 LEGACY", xL + 30, cy + 40);
    ctx.font = "900 34px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("莫霍计划", xL + 30, cy + 92);
    ctx.font = "800 22px " + FONT; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("• 全球首套无锚动力定位", xL + 30, cy + 166);
    ctx.font = "800 22px " + FONT; ctx.fillStyle = "#FEF08A";
    ctx.fillText("• 3,570 m 深海钻探与取芯", xL + 30, cy + 216);
    ctx.font = "700 19px " + FONT; ctx.fillStyle = "#CBD5E1";
    ctx.fillText("一期验证仅花约 150 万美元", xL + 30, cy + 286);
    ctx.restore();

    // 右节点：深海钻探计划（DSDP · 1968 格洛玛挑战者号）
    var rA = ease(seg(p, 0.24, 0.48));
    ctx.save(); ctx.globalAlpha = 0.25 + 0.75 * rA;
    kolaFrostedPanel(xR, cy, cw, ch, { mode: "dark", alpha: 0.72, blur: 8, radius: 14, accentCol: MH_COL.cyan, sideBar: "top" });
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "800 18px Consolas,monospace"; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("1968 · DEEP SEA DRILLING", xR + 30, cy + 40);
    ctx.font = "900 34px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("深海钻探计划 DSDP", xR + 30, cy + 92);
    ctx.font = "800 22px " + FONT; ctx.fillStyle = MH_COL.gold;
    ctx.fillText("• 格洛玛挑战者号全球取芯", xR + 30, cy + 166);
    ctx.font = "800 22px " + FONT; ctx.fillStyle = "#BAE6FD";
    ctx.fillText("• 完整拼出海底扩张证据链", xR + 30, cy + 216);
    ctx.font = "700 19px " + FONT; ctx.fillStyle = "#CBD5E1";
    ctx.fillText("改写现代板块构造与地球科学", xR + 30, cy + 286);
    ctx.restore();

    // 中间金色能量传承流线 + 奔跑粒子
    var fx0 = xL + cw + 12, fx1 = xR - 12, fy = cy + ch / 2;
    var fp = easeOutCubic(seg(p, 0.12, 0.56));
    ctx.save();
    ctx.strokeStyle = "rgba(253,224,71,0.28)"; ctx.lineWidth = 14; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(fx0, fy); ctx.lineTo(lerp(fx0, fx1, fp), fy); ctx.stroke();
    ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 4.6;
    ctx.beginPath(); ctx.moveTo(fx0, fy); ctx.lineTo(lerp(fx0, fx1, fp), fy); ctx.stroke();
    // 箭头
    if (fp > 0.88) {
      ctx.fillStyle = MH_COL.gold;
      ctx.beginPath(); ctx.moveTo(fx1 + 4, fy); ctx.lineTo(fx1 - 16, fy - 12); ctx.lineTo(fx1 - 16, fy + 12); ctx.closePath(); ctx.fill();
    }
    // 动态金色能量粒子
    for (var k = 0; k < 5; k++) {
      var u = (t * 0.72 + k * 0.20) % 1;
      if (u <= fp) {
        var px = lerp(fx0, fx1, u);
        ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(px, fy, 6.2, 0, 7); ctx.fill();
        ctx.fillStyle = MH_COL.gold; ctx.beginPath(); ctx.arc(px, fy, 11, 0, 7); ctx.globalAlpha = 0.35; ctx.fill(); ctx.globalAlpha = 1;
      }
    }
    mhTagPill("核心技术直接继承", (fx0 + fx1) / 2, fy - 42, MH_COL.gold, "center");
    ctx.restore();

    // 底部结论磨砂横条：验证一孔 vs 建成巨型平台是两笔钱
    var bW = ww - 112, bX = wx + 56, bY = cy + ch + 38;
    kolaFrostedPanel(bX, bY, bW, 96, { mode: "dark", alpha: 0.76, blur: 8, radius: 12, accentCol: MH_COL.red, sideBar: "left" });
    ctx.save();
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "900 28px " + FONT; ctx.fillStyle = "#FEF08A";
    ctx.fillText("验证一孔（150 万）与建成巨型平台（5,700 万+）是两笔钱，混在一起必然失控", W / 2, bY + 49);
    ctx.restore();

    mhChrome();
  };

  // ============================================================================
  // 镜19（7_1 · 02:40.21-02:54.04）：结尾双选 CTA（对称深色磨砂烟熏玻璃卡，总宽拉大至 78% 压得住屏）
  // ============================================================================
  DRAW.mohole_s2_closing_loop = function (p, t) {
    mhStageBg(p, t, 0.32);
    aralRadarPin(MOHOLE_GUAD, AK.crimsonLine, t, 1.0);

    var billA = ease(seg(p, 0.05, 0.20));
    if (billA > 0.02) {
      ctx.save(); ctx.globalAlpha = billA;
      var qTxt = "六十多年没有一口钻孔穿过莫霍面 · 换作你拍板";
      ctx.font = "900 36px " + FONT;
      var qw = Math.round(ctx.measureText(qTxt).width + 92);
      var qx = Math.round((W - qw) / 2), qy = 118;
      kolaFrostedPanel(qx, qy, qw, 78, { mode: "dark", alpha: 0.70, blur: 10, radius: 14, accentCol: MH_COL.gold, sideBar: "top" });
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillStyle = "#FFFFFF";
      ctx.fillText(qTxt, W / 2, qy + 40);
      ctx.restore();
    }

    // 总宽 710*2 + 76 = 1496 px（占 1920 的 77.9%！）
    ep12ChoiceCards({
      leftAlpha: ease(seg(p, 0.18, 0.34)),
      rightAlpha: ease(seg(p, 0.26, 0.42)),
      ctaAlpha: ease(seg(p, 0.36, 0.52)),
      y: 315,
      cw: 710,
      ch: 300,
      gap: 76,
      titleFs: 86,
      leftKicker: "砸钱摸地幔",
      leftTitle: "「穿」",
      leftSub: "直面数亿预算 · 死磕穿透莫霍面",
      rightKicker: "见效更快的深海钻探",
      rightTitle: "「探」",
      rightSub: "先拿全球岩芯 · 读懂海底扩张",
      ctaText: "钻「穿」还是先钻「探」· 评论只打一字",
      ctaY: 745
    });

    mhChrome();
  };

  // ============================================================================
  // S02E03 《深海钻探 Deep Sea Drilling》第二季新规则模块（统一引擎一处实现 · 2026-12-27）
  // 跟随主角：岩芯（钻探船为载体，金线=已钻站位/实测证据链，青线=水下/磁条带推测）
  // ============================================================================
  var DSDP_GEO = {
    // 南美洲东岸（巴西-乌拉圭）与非洲西岸（喀麦隆-纳米比亚）典型海岸拼合线
    SA_COAST: [[-35.0, -5.8], [-34.8, -8.2], [-38.5, -13.0], [-39.0, -18.5], [-41.0, -22.9], [-48.5, -27.5], [-53.5, -34.8]],
    AF_COAST: [[9.5, 4.0], [9.0, -1.0], [12.0, -6.0], [13.2, -12.5], [12.2, -18.0], [14.5, -23.0], [16.5, -28.8], [18.4, -34.0]],
    // 南大西洋中脊走向
    MID_RIDGE: [[-14.8, -5.0], [-13.6, -12.0], [-13.4, -19.5], [-13.8, -26.5], [-14.2, -33.0], [-15.2, -40.0]],
    // DSDP Leg 3（1968.12-1969.01 达喀尔→里约，横穿南大西洋中脊两侧对称站位，从西到东横排）
    LEG3_STATIONS: [
      { ll: [-35.2, -29.8], age: 67, side: "W", name: "21" },
      { ll: [-28.5, -29.2], age: 49, side: "W", name: "20" },
      { ll: [-22.6, -28.6], age: 39, side: "W", name: "19" },
      { ll: [-17.5, -28.2], age: 24, side: "W", name: "14" },
      { ll: [-14.1, -28.0], age: 9,  side: "C", name: "16" },
      { ll: [-10.8, -28.4], age: 21, side: "E", name: "15" },
      { ll: [ -5.8, -28.9], age: 36, side: "E", name: "17" },
      { ll: [ -0.6, -29.4], age: 48, side: "E", name: "18" }
    ],
    DAKAR: [-17.45, 14.69],
    RIO: [-43.17, -22.91],
    SCS_SITES: [[115.4, 18.9], [116.2, 18.2], [114.6, 17.5], [115.8, 16.4], [113.8, 15.1], [111.9, 12.6]]
  };

  // ============================================================================
  // 第二季通用视听升级组件（对齐 Azureolith 拆解指南：冷底暖光晕 + 动态粒子层 + 轻震屏红章 + 档案大图 2s 呼吸口）
  // 供 S02E03–S02E12 统一复用
  // ============================================================================
  function s2ColdMapBg(p, t, dimAlpha) {
    // 真实卫星底图 + 冷灰蓝高对比压暗径向光晕（低饱和冷底，让暖金/亮青/警报红视觉重心一眼炸出）
    drawMapBg(p);
    aralVignette();
    var da = dimAlpha != null ? dimAlpha : 0.34;
    ctx.save();
    // 轻度冷蓝电影色罩
    ctx.fillStyle = "rgba(8,22,42," + (da * 0.55).toFixed(2) + ")";
    ctx.fillRect(0, 0, W, H);
    var rg = ctx.createRadialGradient(W * 0.50, H * 0.50, 120, W * 0.50, H * 0.50, W * 0.68);
    rg.addColorStop(0, "rgba(6,14,28," + (da * 0.48).toFixed(2) + ")");
    rg.addColorStop(1, "rgba(4,10,22," + Math.min(0.68, da + 0.24).toFixed(2) + ")");
    ctx.fillStyle = rg;
    ctx.fillRect(0, 0, W, H);
    ctx.restore();
  }

  // 轻量确定性 Canvas 动态粒子层（零内存开销、零闪烁、不拖慢 60fps）
  // mode: "bubbles" | "magma" | "currents" | "sparks"
  function s2Particles(mode, x, y, w, h, t, count) {
    var n = count || 28;
    ctx.save();
    ctx.beginPath(); ctx.rect(x, y, w, h); ctx.clip();
    for (var i = 0; i < n; i++) {
      var seed = i * 17 + 5;
      var spd = 0.22 + rnd(seed + 1) * 0.38;
      var phase = (t * spd + rnd(seed + 2)) % 1;
      if (mode === "bubbles") {
        var bx = x + rnd(seed + 3) * w + Math.sin(t * 1.8 + i) * 10;
        var by = lerp(y + h, y, phase);
        var br = 2.0 + rnd(seed + 4) * 4.5;
        ctx.strokeStyle = "rgba(103,232,249," + (0.62 * Math.sin(phase * Math.PI)).toFixed(2) + ")";
        ctx.lineWidth = 1.4;
        ctx.beginPath(); ctx.arc(bx, by, br, 0, 7); ctx.stroke();
      } else if (mode === "magma") {
        var mx = x + w * 0.5 + (rnd(seed + 3) - 0.5) * w * (0.25 + phase * 0.65);
        var my = lerp(y + h, y, phase);
        var mr = 2.2 + rnd(seed + 4) * 3.8;
        ctx.fillStyle = "rgba(251,146,60," + (0.78 * (1 - phase)).toFixed(2) + ")";
        ctx.beginPath(); ctx.arc(mx, my, mr, 0, 7); ctx.fill();
      } else if (mode === "currents") {
        var cx = lerp(x, x + w, phase);
        var cy = y + rnd(seed + 3) * h + Math.sin(phase * 6.2 + i) * 12;
        ctx.strokeStyle = "rgba(186,230,253," + (0.38 * Math.sin(phase * Math.PI)).toFixed(2) + ")";
        ctx.lineWidth = 2.2;
        ctx.beginPath(); ctx.moveTo(cx - 34, cy); ctx.lineTo(cx, cy); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(cx - 9, cy - 5); ctx.lineTo(cx, cy); ctx.lineTo(cx - 9, cy + 5); ctx.stroke();
      } else if (mode === "sparks") {
        var ang = rnd(seed + 3) * Math.PI * 2;
        var dist = phase * Math.min(w, h) * 0.45;
        var sx = x + w * 0.5 + Math.cos(ang) * dist;
        var sy = y + h * 0.5 + Math.sin(ang) * dist;
        ctx.fillStyle = "rgba(253,224,71," + (0.85 * (1 - phase)).toFixed(2) + ")";
        ctx.beginPath(); ctx.arc(sx, sy, 2.2 + (1 - phase) * 2.5, 0, 7); ctx.fill();
      }
    }
    ctx.restore();
  }

  // 高潮红章砸落 + 轻震屏偏移计算器（杜绝过度晃动，衰减干净利落）
  function s2ShakeOffset(p, t, slamStart, dur, maxPx) {
    var d = dur || 0.20, amp = maxPx || 7.0;
    if (p < slamStart || p > slamStart + d) return { x: 0, y: 0, flash: 0 };
    var decay = 1 - (p - slamStart) / d;
    return {
      x: Math.round(Math.sin(t * 74) * amp * decay),
      y: Math.round(Math.cos(t * 62) * amp * 0.72 * decay),
      flash: 0.22 * decay
    };
  }

  function s2ShockStamp(cx, cy, mainTxt, subTxt, p, slamStart, angleRad, accentHex) {
    if (p < slamStart - 0.02) return;
    var u = seg(p, slamStart, slamStart + 0.14);
    var sc = lerp(2.05, 1.0, easeOutCubic(u));
    var al = clamp((p - (slamStart - 0.02)) / 0.07, 0, 1);
    var col = accentHex || "#FF4D6D";
    ctx.save();
    ctx.globalAlpha = al;
    ctx.translate(Math.round(cx), Math.round(cy));
    ctx.rotate(angleRad != null ? angleRad : -0.10);
    ctx.scale(sc, sc);
    ctx.font = "900 54px " + FONT;
    var tw = Math.max(380, Math.round(ctx.measureText(mainTxt).width + 86));
    var th = subTxt ? 132 : 96;
    ctx.fillStyle = "rgba(127,29,29,0.92)";
    ctx.strokeStyle = col; ctx.lineWidth = 6.2;
    ctx.beginPath(); ctx.roundRect(-tw / 2, -th / 2, tw, th, 14); ctx.fill(); ctx.stroke();
    ctx.strokeStyle = "rgba(254,202,202,0.75)"; ctx.lineWidth = 2.0;
    ctx.beginPath(); ctx.roundRect(-tw / 2 + 12, -th / 2 + 12, tw - 24, th - 24, 8); ctx.stroke();
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "900 54px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText(mainTxt, 0, subTxt ? -12 : 2);
    if (subTxt) {
      ctx.font = "800 18px Consolas,monospace"; ctx.fillStyle = "#FECACA";
      ctx.fillText(subTxt, 0, 36);
    }
    ctx.restore();
  }

  // 情绪骤停档案大图模板（contain 保全构图 + 极微弱 Ken Burns 1.00→1.03 防 Domino-Gate 重复帧红线）
  function s2ArchiveHero(img, x, y, w, h, caption, badge, p, accentCol) {
    kolaFrostedPanel(x, y, w, h, { mode: "dark", alpha: 0.74, blur: 12, radius: 16, accentCol: accentCol || MH_COL.gold, sideBar: "top" });
    var px = x + 22, py = y + 22, pw = w - 44, ph = h - 84;
    if (img) {
      ctx.save();
      ctx.beginPath(); ctx.roundRect(px, py, pw, ph, 10); ctx.clip();
      ctx.fillStyle = "#08101C"; ctx.fillRect(px, py, pw, ph);
      var kb = lerp(1.00, 1.035, easeOutCubic(clamp(p, 0, 1)));
      var sc = Math.min(pw / img.width, ph / img.height) * kb;
      var dw = img.width * sc, dh = img.height * sc;
      ctx.drawImage(img, px + (pw - dw) * 0.5, py + (ph - dh) * 0.5, dw, dh);
      var cg = ctx.createLinearGradient(0, py + ph - 64, 0, py + ph);
      cg.addColorStop(0, "rgba(8,15,28,0)"); cg.addColorStop(1, "rgba(8,15,28,0.72)");
      ctx.fillStyle = cg; ctx.fillRect(px, py + ph - 64, pw, 64);
      ctx.restore();
      ctx.save();
      ctx.strokeStyle = "rgba(255,255,255,0.22)"; ctx.lineWidth = 1.2;
      ctx.beginPath(); ctx.roundRect(px, py, pw, ph, 10); ctx.stroke();
      ctx.restore();
    }
    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 21px " + FONT; ctx.fillStyle = "#F8FAFC";
    ctx.fillText(caption || "", px + 6, y + h - 30);
    if (badge) {
      ctx.textAlign = "right";
      ctx.font = "800 17px Consolas,monospace"; ctx.fillStyle = accentCol || MH_COL.gold;
      ctx.fillText(badge, px + pw - 6, y + h - 30);
    }
    ctx.restore();
  }

  // ============================================================================
  // S02E03 《深海钻探 Deep Sea Drilling》v3 高密度烟熏玻璃 + Azureolith 视听升级版
  // ============================================================================
  function dsdpChrome(coordLabel) {
    ctx.save();
    aralHaloText("超级工程 · 深海钻探", 72, 24, "900 20px " + FONT, AK.ink, "left", "middle", 6.5, KS2.halo);
    aralHaloText(coordLabel || "30.0°S, 14.0°W · DSDP LEG 3", W - 72, 24, "800 18px Consolas,monospace", AK.amber, "right", "middle", 6.5, KS2.halo);
    var barX = 72, barY = 48, barW = W - 144;
    ctx.fillStyle = "rgba(15,23,42,0.22)";
    ctx.fillRect(barX, barY, barW, 3);
    var totalDur = (window.EPISODE && window.EPISODE.total_duration_s) || 174.83;
    var prog = clamp((GT0 + CUR_SEC) / totalDur, 0, 1);
    ctx.fillStyle = AK.hudGold;
    ctx.fillRect(barX, barY, barW * prog, 3);
    ctx.restore();
  }

  function dsdpDrawGeoPolyline(coords, prog, col, lw, dash) {
    if (!coords || coords.length < 2 || prog <= 0.005) return;
    var pts = coords.map(function (ll) { return mapProject(ll); });
    var totalSegs = pts.length - 1;
    var exact = clamp(prog, 0, 1) * totalSegs;
    var full = Math.floor(exact), frac = exact - full;
    var drawPass = function (strokeCol, width) {
      ctx.strokeStyle = strokeCol; ctx.lineWidth = width;
      ctx.lineCap = "round"; ctx.lineJoin = "round";
      ctx.setLineDash(dash || []);
      ctx.beginPath();
      ctx.moveTo(pts[0].x, pts[0].y);
      for (var i = 1; i <= full && i < pts.length; i++) ctx.lineTo(pts[i].x, pts[i].y);
      if (full < totalSegs && frac > 0.001) {
        ctx.lineTo(lerp(pts[full].x, pts[full + 1].x, frac), lerp(pts[full].y, pts[full + 1].y, frac));
      }
      ctx.stroke();
      ctx.setLineDash([]);
    };
    ctx.save();
    drawPass("rgba(6,13,26,0.72)", lw + 4.8);
    drawPass(col, lw);
    ctx.restore();
  }

  // 写实不锈钢深海岩芯筒+层状沉积岩芯模型
  function dsdpCoreBarrel(cx, cy, sc, opts) {
    opts = opts || {};
    var h = opts.height || 360, w = opts.width || 62;
    var hiBase = opts.highlightBase || 0;
    var layerLit = opts.layerLit == null ? 1 : opts.layerLit;
    ctx.save();
    ctx.translate(Math.round(cx), Math.round(cy));
    ctx.scale(sc, sc);
    var halo = ctx.createRadialGradient(0, 0, 20, 0, 0, h * 0.65);
    halo.addColorStop(0, "rgba(6,13,26,0.45)"); halo.addColorStop(1, "rgba(6,13,26,0)");
    ctx.fillStyle = halo; ctx.beginPath(); ctx.arc(0, 0, h * 0.65, 0, 7); ctx.fill();

    var casingG = ctx.createLinearGradient(-w / 2, 0, w / 2, 0);
    casingG.addColorStop(0, "#334155"); casingG.addColorStop(0.28, "#CBD5E1");
    casingG.addColorStop(0.55, "#64748B"); casingG.addColorStop(1, "#1E293B");
    ctx.fillStyle = casingG; ctx.strokeStyle = "rgba(226,232,240,0.72)"; ctx.lineWidth = 1.8;
    ctx.beginPath(); ctx.roundRect(-w / 2, -h / 2, w, h, 12); ctx.fill(); ctx.stroke();

    var ix = -w * 0.36, iw = w * 0.72, iy = -h * 0.42, ih = h * 0.84;
    var strata = [
      { f: 0.14, c: "#C7BEB0" }, { f: 0.15, c: "#9B9387" },
      { f: 0.16, c: "#D4C6A8" }, { f: 0.15, c: "#7B8279" },
      { f: 0.14, c: "#A89274" }, { f: 0.13, c: "#6E5D4B" },
      { f: 0.13, c: "#43382E" }
    ];
    var curY = iy;
    strata.forEach(function (st, idx) {
      var sh = ih * st.f;
      ctx.fillStyle = st.c; ctx.fillRect(ix, curY, iw, sh + 0.6);
      ctx.strokeStyle = "rgba(15,23,42,0.22)"; ctx.lineWidth = 1;
      ctx.beginPath(); ctx.moveTo(ix, curY + sh * 0.5); ctx.lineTo(ix + iw, curY + sh * 0.5); ctx.stroke();
      if (layerLit > idx / strata.length && opts.climatePulse) {
        ctx.fillStyle = idx % 2 === 0 ? "rgba(253,224,71,0.26)" : "rgba(103,232,249,0.28)";
        ctx.fillRect(ix, curY, iw, sh);
      }
      curY += sh;
    });
    if (hiBase > 0.02) {
      var by = iy + ih * 0.85, bh = ih * 0.15;
      ctx.fillStyle = "rgba(253,224,71," + (0.48 * hiBase).toFixed(2) + ")";
      ctx.fillRect(ix, by, iw, bh);
      ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 2.6;
      ctx.strokeRect(ix - 2, by - 1, iw + 4, bh + 2);
    }
    ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 1.6;
    ctx.strokeRect(ix, iy, iw, ih);
    ctx.fillStyle = MH_COL.gold; ctx.fillRect(-w * 0.42, -h / 2 + 5, w * 0.84, 7);
    ctx.fillStyle = MH_COL.gold; ctx.fillRect(-w * 0.42, h / 2 - 12, w * 0.84, 7);
    ctx.restore();
  }

  // ----------------------------------------------------------------------------
  // 镜1（1_1 · 00:00-00:06.29）：黄金 3 秒反差暴击「你指甲长多少，大陆就漂多少 · 约 2.5 厘米/年」
  // ----------------------------------------------------------------------------
  DRAW.dsdp_s2_hook = function (p, t) {
    s2ColdMapBg(p, t, p < 0.54 ? 0.44 : 0.26);
    var prog = easeOutCubic(seg(p, 0.04, 0.85));
    var p2A = ease(seg(p, 0.58, 0.74));
    // 前半程全屏双卡层下隐藏地图折线与虚线，避免穿卡；后半程切入全图时平滑浮现
    if (p2A > 0.02) {
      ctx.save(); ctx.globalAlpha = p2A;
      dsdpDrawGeoPolyline(DSDP_GEO.SA_COAST, prog, MH_COL.gold, 4.0);
      dsdpDrawGeoPolyline(DSDP_GEO.AF_COAST, prog, MH_COL.gold, 4.0);
      dsdpDrawGeoPolyline(DSDP_GEO.MID_RIDGE, prog, MH_COL.cyan, 3.4, [10, 7]);
      ctx.restore();
    }

    // 前 3.4 秒居中强聚焦双卡暴击（占屏 78%）
    var p1A = 1 - ease(seg(p, 0.56, 0.68));
    if (p1A > 0.02) {
      ctx.save(); ctx.globalAlpha = p1A;
      var topW = 700, topX = Math.round((W - topW) / 2);
      kolaFrostedPanel(topX, 118, topW, 66, { mode: "dark", alpha: 0.74, blur: 10, radius: 12, accentCol: MH_COL.gold, sideBar: "top" });
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.font = "900 30px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("你指甲长多少，大陆就漂多少", W / 2, 152);

      var cw = 700, ch = 415, gap = 56;
      var xL = Math.round((W - (cw * 2 + gap)) / 2), xR = xL + cw + gap, cy = 248;

      // 左卡：大西洋每年变宽约 2.5 厘米
      var valNow = lerp(0, 2.5, easeOutCubic(seg(p, 0.06, 0.42)));
      kolaFrostedPanel(xL, cy, cw, ch, { mode: "dark", alpha: 0.72, blur: 12, radius: 16, accentCol: MH_COL.gold, sideBar: "top", heatGlow: 0.22 });
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "800 22px " + FONT; ctx.fillStyle = MH_COL.gold;
      ctx.fillText("南大西洋扩张实测速率", xL + 42, cy + 54);
      ctx.font = "900 84px " + FONT; ctx.fillStyle = "#FDE047";
      ctx.fillText("约 " + valNow.toFixed(1) + " 厘米", xL + 42, cy + 164);
      ctx.font = "900 34px " + FONT; ctx.fillStyle = "#E2E8F0";
      ctx.fillText("每年变宽（≈ 指甲生长速度）", xL + 42, cy + 236);
      // 双向扩张标尺动画条
      var bx = xL + 42, by = cy + 308, bw = cw - 84;
      ctx.fillStyle = "rgba(255,255,255,0.10)"; ctx.beginPath(); ctx.roundRect(bx, by, bw, 28, 6); ctx.fill();
      var halfFill = Math.round((bw * 0.46) * easeOutCubic(seg(p, 0.08, 0.48)));
      ctx.fillStyle = MH_COL.gold;
      ctx.beginPath(); ctx.roundRect(bx + bw / 2 - halfFill, by, halfFill * 2, 28, 6); ctx.fill();
      ctx.font = "800 18px " + FONT; ctx.fillStyle = "#FEF08A";
      ctx.fillText("← 南美洲西移                 非洲东移 →", bx + 20, by + 56);

      // 右卡：翻案铁证（海底一根石头芯）
      kolaFrostedPanel(xR, cy, cw, ch, { mode: "dark", alpha: 0.72, blur: 12, radius: 16, accentCol: MH_COL.cyan, sideBar: "top" });
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "800 22px " + FONT; ctx.fillStyle = MH_COL.cyan;
      ctx.fillText("被嘲笑几十年的假说如何翻案？", xR + 42, cy + 54);
      ctx.font = "900 54px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("靠海底一根石头芯", xR + 42, cy + 160);
      ctx.font = "800 24px " + FONT; ctx.fillStyle = "#BAE6FD";
      ctx.fillText("1968 格洛玛·挑战者号 · 南大西洋实钻", xR + 42, cy + 232);
      ctx.font = "700 20px " + FONT; ctx.fillStyle = "#CBD5E1";
      ctx.fillText("把「大陆漂移」从拼图猜想变成铁板实测", xR + 42, cy + 318);
      ctx.restore();
    }

    // 后半程迅速切入南大西洋全图 + 洋中脊双向外移脉冲
    if (p2A > 0.02) {
      var midPt = mapProject([-14.0, -28.0]);
      ctx.save(); ctx.globalAlpha = p2A;
      s2Particles("currents", 420, 200, 1080, 620, t, 22);
      ctx.strokeStyle = MH_COL.cyan; ctx.lineWidth = 4.2;
      ctx.beginPath(); ctx.moveTo(midPt.x - 16, midPt.y); ctx.lineTo(midPt.x - 125, midPt.y);
      ctx.moveTo(midPt.x + 16, midPt.y); ctx.lineTo(midPt.x + 125, midPt.y); ctx.stroke();
      mhFrostedCallout(midPt, 1140, 290, "大西洋每年变宽约 2.5 厘米", "洋中脊持续向外扩张", MH_COL.gold, p2A);
      ctx.restore();
    }

    dsdpChrome();
  };

  // ----------------------------------------------------------------------------
  // 镜4（2_1 · 00:17.1-00:23.9）：1912 魏格纳拼图（冷底高对比海岸线 + 跨洋化石对应连线 + 右侧简报卡）
  // ----------------------------------------------------------------------------
  DRAW.dsdp_s2_wegener_1912 = function (p, t) {
    s2ColdMapBg(p, t, 0.24);
    var u = easeOutCubic(seg(p, 0.06, 0.72));
    dsdpDrawGeoPolyline(DSDP_GEO.SA_COAST, u, MH_COL.cyan, 4.8);
    dsdpDrawGeoPolyline(DSDP_GEO.AF_COAST, u, MH_COL.cyan, 4.8);

    // 3 组跨南大西洋古生物化石对应连线
    var pairs = [
      [[-36.5, -9.5], [10.0, -1.5]],
      [[-40.5, -21.0], [13.2, -12.5]],
      [[-51.5, -31.5], [16.8, -26.5]]
    ];
    var lp = easeOutCubic(seg(p, 0.24, 0.80));
    ctx.save();
    pairs.forEach(function (pr, idx) {
      var a = mapProject(pr[0]), b = mapProject(pr[1]);
      var ex = lerp(a.x, b.x, lp), ey = lerp(a.y, b.y, lp);
      ctx.strokeStyle = "rgba(6,13,26,0.65)"; ctx.lineWidth = 6.2; ctx.setLineDash([10, 7]);
      ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(ex, ey); ctx.stroke();
      ctx.strokeStyle = idx === 1 ? MH_COL.gold : MH_COL.cyan; ctx.lineWidth = 2.8;
      ctx.stroke(); ctx.setLineDash([]);
      [a, b].forEach(function (pt) {
        ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(pt.x, pt.y, 8, 0, 7); ctx.fill();
        ctx.fillStyle = MH_COL.gold; ctx.beginPath(); ctx.arc(pt.x, pt.y, 4.8, 0, 7); ctx.fill();
      });
    });
    ctx.restore();

    mhFrostedCallout(mapProject([-14.0, -16.0]), 1140, 210, "1912 · 魏格纳大陆漂移说", "南美与非洲海岸线严丝合缝 · 化石也对得上", MH_COL.cyan, ease(seg(p, 0.12, 0.34)));
    mhFrostedHud({ label: "证据起点 · 1912", value: "海岸拼图", sub: "但还拿不出推动大陆的物理机制", progress01: u, accent: MH_COL.cyan });
    dsdpChrome();
  };

  // ----------------------------------------------------------------------------
  // 镜5（2_2 · 00:23.9-00:30.7）：缺少机制（干净冷底地图 + 居中缺失推力警示）
  // ----------------------------------------------------------------------------
  DRAW.dsdp_s2_no_mechanism = function (p, t) {
    s2ColdMapBg(p, t, 0.36);

    var wx = 420, wy = 240, ww = 1080, wh = 460;
    kolaFrostedPanel(wx, wy, ww, wh, { mode: "dark", alpha: 0.70, blur: 10, radius: 16, accentCol: MH_COL.red, sideBar: "top", heatGlow: 0.24 });
    ctx.save();
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "800 20px Consolas,monospace"; ctx.fillStyle = MH_COL.red;
    ctx.fillText("MECHANISM MISSING · 1912–1950s", W / 2, wy + 52);
    ctx.font = "900 46px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("说不清什么力量推动大陆", W / 2, wy + 138);
    ctx.font = "800 26px " + FONT; ctx.fillStyle = "#FCA5A5";
    ctx.fillText("没有动力机制 · 拼图被学界晾了几十年", W / 2, wy + 210);
    // 中央消散的虚线推力箭头 + 大问号
    var fade = 0.35 + 0.45 * Math.abs(Math.sin(t * 2.0));
    ctx.globalAlpha = fade;
    ctx.strokeStyle = MH_COL.cyan; ctx.lineWidth = 3.6; ctx.setLineDash([8, 6]);
    ctx.beginPath(); ctx.moveTo(W / 2 - 220, wy + 335); ctx.lineTo(W / 2 - 75, wy + 335);
    ctx.moveTo(W / 2 + 75, wy + 335); ctx.lineTo(W / 2 + 220, wy + 335); ctx.stroke();
    ctx.setLineDash([]);
    ctx.globalAlpha = 1;
    ctx.font = "900 68px " + FONT; ctx.fillStyle = MH_COL.gold;
    ctx.fillText("？", W / 2, wy + 338);
    ctx.restore();

    dsdpChrome();
  };

  // ----------------------------------------------------------------------------
  // 镜6（2_3 · 00:30.7-00:37.6）& 镜11（4_1 · 01:10.2-01:25.3）：
  // 2_3：占屏 76% 宽幅深海磁条带对称剖面；4_1：俯视南大西洋卫星图直叠平行磁条带 + 右侧磁场翻转解码卡（去重！）
  // ----------------------------------------------------------------------------
  DRAW.dsdp_s2_mag_stripes = function (p, t) {
    if (shotId === "4-1") {
      s2ColdMapBg(p, t, 0.24);
      // 在南大西洋卫星海面直接绘制沿洋中脊对称展开的平行磁条带俯视图
      var ridgePts = DSDP_GEO.MID_RIDGE.map(function (ll) { return mapProject(ll); });
      var spread = easeOutCubic(seg(p, 0.06, 0.80));
      ctx.save();
      ctx.lineCap = "round"; ctx.lineJoin = "round";
      var offsets = [-135, -96, -58, -24, 24, 58, 96, 135];
      offsets.forEach(function (dx, idx) {
        var isPos = (idx % 2 === 0);
        var ox = dx * spread;
        ctx.strokeStyle = isPos ? "rgba(253,224,71,0.58)" : "rgba(56,189,248,0.44)";
        ctx.lineWidth = isPos ? 16 : 12;
        ctx.beginPath();
        ridgePts.forEach(function (pt, k) {
          if (k === 0) ctx.moveTo(pt.x + ox, pt.y); else ctx.lineTo(pt.x + ox, pt.y);
        });
        ctx.stroke();
      });
      // 中央洋中脊火红裂谷线
      ctx.strokeStyle = MH_COL.red; ctx.lineWidth = 4.2; ctx.setLineDash([12, 7]);
      ctx.beginPath();
      ridgePts.forEach(function (pt, k) { if (k === 0) ctx.moveTo(pt.x, pt.y); else ctx.lineTo(pt.x, pt.y); });
      ctx.stroke(); ctx.setLineDash([]);
      ctx.restore();

      // 右侧磨砂解码卡（地磁翻转条形码原理）
      var rx = 1140, ry = 152, rw = 690, rh = 650;
      kolaFrostedPanel(rx, ry, rw, rh, { mode: "dark", alpha: 0.74, blur: 12, radius: 16, accentCol: MH_COL.cyan, sideBar: "top", heatGlow: 0.20 });
      ctx.save();
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "800 18px " + FONT; ctx.fillStyle = MH_COL.cyan;
      ctx.fillText("海底磁异常俯视扫描 · BARCODE", rx + 32, ry + 42);
      ctx.font = "900 34px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("地球磁场每隔几十万年翻转", rx + 32, ry + 94);
      ctx.font = "700 21px " + FONT; ctx.fillStyle = "#CBD5E1";
      ctx.fillText("新岩浆冷却瞬间把当时的南北极「焊死」在岩石里", rx + 32, ry + 148);

      // 地磁翻转时间轴迷你条形码
      var bx = rx + 32, by = ry + 206, bw = rw - 64, bh = 86;
      var bands = [1, 0, 1, 1, 0, 1, 0, 0, 1, 0, 1];
      var segW = bw / bands.length;
      bands.forEach(function (b, bi) {
        ctx.fillStyle = b ? "rgba(253,224,71,0.85)" : "rgba(15,35,62,0.92)";
        ctx.fillRect(bx + bi * segW, by, segW - 2, bh);
        ctx.font = "900 16px Consolas,monospace"; ctx.textAlign = "center";
        ctx.fillStyle = b ? "#0F172A" : "#67E8F9";
        ctx.fillText(b ? "N" : "S", bx + bi * segW + segW * 0.5, by + bh * 0.5);
      });
      ctx.textAlign = "left";
      ctx.font = "800 18px " + FONT; ctx.fillStyle = "#FEF08A";
      ctx.fillText("← 更古老（远离洋脊）                    最新（洋脊中心）→", bx, by + bh + 28);

      var bullets = [
        ["正反条带成对出现", "洋脊左右两边像镜像一样严丝合缝", MH_COL.gold],
        ["天然地质时钟", "按磁极倒转年表可直接推算海底年龄", MH_COL.cyan],
        ["只差最后一步", "钻出最底层岩石，看实测年龄是否吻合", MH_COL.red]
      ];
      bullets.forEach(function (it, idx) {
        var iy = ry + 382 + idx * 82;
        ctx.fillStyle = it[2]; ctx.fillRect(rx + 32, iy - 14, 5, 36);
        ctx.font = "900 22px " + FONT; ctx.fillStyle = it[2]; ctx.fillText(it[0], rx + 50, iy - 2);
        ctx.font = "700 19px " + FONT; ctx.fillStyle = "#E2E8F0"; ctx.fillText(it[1], rx + 50, iy + 26);
      });
      ctx.restore();
      mhFrostedHud({ label: "海底条形码", value: "磁场翻转", sub: "洋中脊两侧镜像对称分布", progress01: spread, accent: MH_COL.cyan });
      dsdpChrome();
      return;
    }

    s2ColdMapBg(p, t, 0.40);
    var ww = 1480, wh = 735, wx = Math.round((W - ww) / 2), wy = 122;
    kolaFrostedPanel(wx, wy, ww, wh, { mode: "dark", alpha: 0.70, blur: 10, radius: 16, accentCol: MH_COL.cyan, sideBar: "top", heatGlow: 0.24 });

    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 26px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("海底磁性条带 · 像一盘从洋中脊拉开的对称磁带", wx + 28, wy + 38);
    ctx.textAlign = "right";
    ctx.font = "800 18px " + FONT; ctx.fillStyle = MH_COL.gold;
    ctx.fillText("正向磁场（金亮） / 反向磁场（深蓝）镜像对称", wx + ww - 28, wy + 38);
    ctx.restore();

    var ix = wx + 24, iy = wy + 70, iw = ww - 48, ih = wh - 94;
    var midX = Math.round(ix + iw * 0.50);
    var ySea = iy + 64, yCrustTop = iy + 220, yCrustBot = iy + 455;

    ctx.save();
    ctx.beginPath(); ctx.roundRect(ix, iy, iw, ih, 10); ctx.clip();
    // 深海海水层
    var seaG = ctx.createLinearGradient(0, iy, 0, yCrustTop);
    seaG.addColorStop(0, "rgba(10,32,56,0.75)"); seaG.addColorStop(1, "rgba(8,47,73,0.88)");
    ctx.fillStyle = seaG; ctx.fillRect(ix, iy, iw, yCrustTop - iy);
    // 底部炽热地幔
    var manG = ctx.createLinearGradient(0, yCrustBot, 0, iy + ih);
    manG.addColorStop(0, "#B91C1C"); manG.addColorStop(1, "#EA580C");
    ctx.fillStyle = manG; ctx.fillRect(ix, yCrustBot, iw, iy + ih - yCrustBot);

    // 镜像对称磁性条带（随时间自洋中脊向两侧同步平推展开！）
    var spread = easeOutCubic(seg(p, 0.04, 0.85));
    var stripeW = 58;
    var nBands = 11;
    var drift = (t * 22) % (stripeW * 2);
    for (var s = 0; s < nBands; s++) {
      var dist0 = s * stripeW * spread;
      var bw = stripeW * spread;
      var isNormal = (s % 2 === 0);
      var col = isNormal ? "rgba(253,224,71,0.82)" : "rgba(15,35,62,0.92)";
      var strokeC = isNormal ? "rgba(254,240,138,0.9)" : "rgba(103,232,249,0.45)";
      // 左侧条带
      ctx.fillStyle = col; ctx.fillRect(midX - dist0 - bw, yCrustTop, bw, yCrustBot - yCrustTop);
      ctx.strokeStyle = strokeC; ctx.lineWidth = 1.2; ctx.strokeRect(midX - dist0 - bw, yCrustTop, bw, yCrustBot - yCrustTop);
      // 右侧对称镜像条带
      ctx.fillStyle = col; ctx.fillRect(midX + dist0, yCrustTop, bw, yCrustBot - yCrustTop);
      ctx.strokeRect(midX + dist0, yCrustTop, bw, yCrustBot - yCrustTop);

      // 磁极小箭头（N↑ / S↓）
      if (bw > 28 && s < 7) {
        ctx.font = "900 18px Consolas,monospace"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillStyle = isNormal ? "#0F172A" : "#67E8F9";
        var sym = isNormal ? "N↑" : "S↓";
        ctx.fillText(sym, midX - dist0 - bw * 0.5, (yCrustTop + yCrustBot) * 0.5);
        ctx.fillText(sym, midX + dist0 + bw * 0.5, (yCrustTop + yCrustBot) * 0.5);
      }
    }

    // 中央洋中脊火山岩浆上涌口 + 炽热岩浆粒子（缩窄下移尖端，避免压住两侧 N↑ 黄条底边）
    var plumeG = ctx.createRadialGradient(midX, yCrustBot + 24, 6, midX, yCrustBot - 18, 76);
    plumeG.addColorStop(0, "rgba(253,224,71,0.92)");
    plumeG.addColorStop(0.48, "rgba(239,68,68,0.80)");
    plumeG.addColorStop(1, "rgba(239,68,68,0)");
    ctx.fillStyle = plumeG;
    ctx.beginPath(); ctx.moveTo(midX - 24, yCrustBot + 22); ctx.lineTo(midX - 8, yCrustTop + 34);
    ctx.lineTo(midX + 8, yCrustTop + 34); ctx.lineTo(midX + 24, yCrustBot + 22); ctx.closePath(); ctx.fill();
    s2Particles("magma", midX - 80, yCrustTop + 10, 160, yCrustBot - yCrustTop + 30, t, 24);
    s2Particles("bubbles", ix, iy, iw, yCrustTop - iy, t, 22);

    // 两侧扩张粗箭头
    ctx.strokeStyle = "#FFFFFF"; ctx.lineWidth = 4.0;
    ctx.beginPath(); ctx.moveTo(midX - 55, yCrustTop - 48); ctx.lineTo(midX - 240, yCrustTop - 48);
    ctx.moveTo(midX + 55, yCrustTop - 48); ctx.lineTo(midX + 240, yCrustTop - 48); ctx.stroke();
    ctx.fillStyle = "#FFFFFF";
    ctx.beginPath(); ctx.moveTo(midX - 256, yCrustTop - 48); ctx.lineTo(midX - 234, yCrustTop - 58); ctx.lineTo(midX - 234, yCrustTop - 38); ctx.closePath(); ctx.fill();
    ctx.beginPath(); ctx.moveTo(midX + 256, yCrustTop - 48); ctx.lineTo(midX + 234, yCrustTop - 58); ctx.lineTo(midX + 234, yCrustTop - 38); ctx.closePath(); ctx.fill();

    mhTagPill("洋中脊裂谷 · 新岩浆上涌冷却", midX, yCrustTop - 94, MH_COL.red, "center");
    mhTagPill("← 向西推开（左镜像）", midX - 310, yCrustTop - 48, MH_COL.cyan, "right");
    mhTagPill("向东推开（右镜像）→", midX + 310, yCrustTop - 48, MH_COL.cyan, "left");
    mhTagPill("炽热软流圈岩浆持续补给", midX, Math.round((yCrustBot + iy + ih) * 0.54), MH_COL.gold, "center");
    ctx.restore();

    dsdpChrome();
  };

  // ----------------------------------------------------------------------------
  // 镜7（2_4 · 00:37.6-00:46.3）：1963 Vine–Matthews 假说三步推演（岩浆上涌→冷却锁磁→推向两侧，与 2_3 彻底区分且零压字）
  // ----------------------------------------------------------------------------
  DRAW.dsdp_s2_ridge_1963 = function (p, t) {
    s2ColdMapBg(p, t, 0.38);
    var ww = 1480, wh = 720, wx = Math.round((W - ww) / 2), wy = 130;
    kolaFrostedPanel(wx, wy, ww, wh, { mode: "dark", alpha: 0.72, blur: 12, radius: 16, accentCol: MH_COL.cyan, sideBar: "top", heatGlow: 0.22 });

    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 28px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("1963 理论突破：海底是一台天然「磁带录音机」", wx + 32, wy + 44);
    ctx.textAlign = "right";
    ctx.font = "800 18px Consolas,monospace"; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("VINE–MATTHEWS HYPOTHESIS · 1963", wx + ww - 32, wy + 44);

    // 三张横向递进步骤卡（依次点亮）
    var prog = easeOutCubic(seg(p, 0.06, 0.84));
    var steps = [
      { n: "01", title: "岩浆涌出裂谷", sub: "1200℃ 炽热玄武岩浆\n从洋中脊海底裂口上涌", col: MH_COL.red, icon: "▲" },
      { n: "02", title: "冷却锁住磁场", sub: "温度降过居里点瞬间\n铁磁性矿物对齐当年地磁极", col: MH_COL.gold, icon: "N↑" },
      { n: "03", title: "同步推向两边", sub: "后续新岩浆不断挤入\n旧地壳像磁带向东西两侧平移", col: MH_COL.cyan, icon: "⇄" }
    ];
    var gap = 36, cw = Math.round((ww - 64 - gap * 2) / 3), ch = 430, cy = wy + 108;
    steps.forEach(function (st, idx) {
      var cx = wx + 32 + idx * (cw + gap);
      var lit = ease(seg(prog, idx * 0.24, idx * 0.24 + 0.30));
      kolaFrostedPanel(cx, cy, cw, ch, { mode: "dark", alpha: 0.62, blur: 6, radius: 14, accentCol: st.col, sideBar: "top", heatGlow: idx === 0 ? 0.26 : 0.10 });
      ctx.save();
      ctx.globalAlpha = lerp(0.38, 1.0, lit);
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "900 20px Consolas,monospace"; ctx.fillStyle = st.col;
      ctx.fillText("STEP " + st.n, cx + 28, cy + 40);
      // 中央视觉徽标圆
      ctx.fillStyle = "rgba(15,23,42,0.85)"; ctx.strokeStyle = st.col; ctx.lineWidth = 3.0;
      ctx.beginPath(); ctx.arc(cx + cw / 2, cy + 160, 62, 0, 7); ctx.fill(); ctx.stroke();
      ctx.textAlign = "center";
      ctx.font = "900 44px " + FONT; ctx.fillStyle = st.col;
      ctx.fillText(st.icon, cx + cw / 2, cy + 162);
      ctx.font = "900 30px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText(st.title, cx + cw / 2, cy + 276);
      var lines = st.sub.split("\n");
      ctx.font = "700 21px " + FONT; ctx.fillStyle = "#CBD5E1";
      lines.forEach(function (ln, li) { ctx.fillText(ln, cx + cw / 2, cy + 332 + li * 34); });
      ctx.restore();
      if (idx < 2) {
        ctx.fillStyle = MH_COL.gold; ctx.font = "900 28px " + FONT; ctx.textAlign = "center";
        ctx.fillText("→", cx + cw + gap / 2, cy + 160);
      }
    });

    // 底部总结条
    s2Particles("magma", wx + 180, wy + wh - 135, ww - 360, 90, t, 18);
    mhTagPill("推论：只要海底在扩张，对称磁条带就必然对应对称的岩石年龄", W / 2, wy + wh - 72, MH_COL.gold, "center");
    ctx.restore();
    dsdpChrome();
  };

  // ----------------------------------------------------------------------------
  // 镜8/9（3_1/3_2 · 00:46.3-01:02.4）：可检验预测「离洋中脊越远，海底越老」
  // 3_1：横向对称年龄光谱卡；3_2：南大西洋卫星实图辐射待钻靶点 + 右侧预测卡（彻底打破连镜重复！）
  // ----------------------------------------------------------------------------
  DRAW.dsdp_s2_predict_chain = function (p, t) {
    if (shotId === "3-2") {
      s2ColdMapBg(p, t, 0.24);
      dsdpDrawGeoPolyline(DSDP_GEO.MID_RIDGE, 1, MH_COL.red, 3.8, [10, 6]);
      var prog2 = easeOutCubic(seg(p, 0.06, 0.80));
      var targets = [
        { ll: [-14.0, -29.5], lbl: "0 Ma · 裂谷中心", col: MH_COL.red,  dy:  48 },
        { ll: [-21.5, -29.0], lbl: "~20 Ma",         col: MH_COL.gold, dy: -40 },
        { ll: [ -6.5, -29.0], lbl: "~20 Ma",         col: MH_COL.gold, dy: -40 },
        { ll: [-31.0, -28.5], lbl: "~50 Ma（更老）",  col: MH_COL.cyan, dy:  44 },
        { ll: [  3.0, -28.5], lbl: "~50 Ma（更老）",  col: MH_COL.cyan, dy:  44 }
      ];
      var nT = Math.max(1, Math.ceil(prog2 * targets.length));
      ctx.save();
      for (var ti = 0; ti < nT; ti++) {
        var tp = mapProject(targets[ti].ll);
        var ph = (t * 0.9 + ti * 0.2) % 1;
        ctx.strokeStyle = targets[ti].col; ctx.lineWidth = 2.6;
        ctx.beginPath(); ctx.arc(tp.x, tp.y, 12 + ph * 22, 0, 7); ctx.stroke();
        ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(tp.x, tp.y, 8.5, 0, 7); ctx.fill();
        ctx.fillStyle = targets[ti].col; ctx.beginPath(); ctx.arc(tp.x, tp.y, 5.2, 0, 7); ctx.fill();
        mhTagPill(targets[ti].lbl, tp.x, tp.y + targets[ti].dy, targets[ti].col, "center");
      }
      ctx.restore();

      mhFrostedCallout(mapProject([-14.0, -29.5]), 1140, 210, "离洋中脊越远，海底必须越老", "一旦实钻年龄对称递增，大陆漂移就成铁板事实", MH_COL.cyan, ease(seg(p, 0.10, 0.32)));
      mhFrostedHud({ label: "关键检验 · PREDICTION", value: "对称变老", sub: "沿南纬 30° 东西两侧同步取芯", progress01: prog2, accent: MH_COL.cyan });
      dsdpChrome();
      return;
    }

    s2ColdMapBg(p, t, 0.36);
    var ww = 1460, wh = 700, wx = Math.round((W - ww) / 2), wy = 138;
    kolaFrostedPanel(wx, wy, ww, wh, { mode: "dark", alpha: 0.70, blur: 10, radius: 16, accentCol: MH_COL.cyan, sideBar: "top" });

    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 28px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("最硬的可检验预测：离洋中脊越远，海底越老", wx + 32, wy + 44);
    ctx.textAlign = "right";
    ctx.font = "800 18px " + FONT; ctx.fillStyle = MH_COL.gold;
    ctx.fillText("只差下钻取芯实测验证", wx + ww - 32, wy + 44);

    // 渐变年龄色带（中脊 0 Ma → 两侧 20 Ma → 40 Ma → 70 Ma）
    var xL = wx + 70, xR = wx + ww - 70, mid = W / 2, yBar = wy + 340, bh = 88;
    var gL = ctx.createLinearGradient(mid, 0, xL, 0);
    gL.addColorStop(0, "#EF4444"); gL.addColorStop(0.35, "#F59E0B"); gL.addColorStop(0.7, "#0EA5E9"); gL.addColorStop(1, "#1E3A8A");
    ctx.fillStyle = gL; ctx.beginPath(); ctx.roundRect(xL, yBar, mid - xL, bh, [10, 0, 0, 10]); ctx.fill();
    var gR = ctx.createLinearGradient(mid, 0, xR, 0);
    gR.addColorStop(0, "#EF4444"); gR.addColorStop(0.35, "#F59E0B"); gR.addColorStop(0.7, "#0EA5E9"); gR.addColorStop(1, "#1E3A8A");
    ctx.fillStyle = gR; ctx.beginPath(); ctx.roundRect(mid, yBar, xR - mid, bh, [0, 10, 10, 0]); ctx.fill();

    // 洋中脊中心线 + 预测刻度点（中心虚线避开 0 Ma 胶囊，零压字）
    ctx.strokeStyle = "#FDE047"; ctx.lineWidth = 3.4; ctx.setLineDash([10, 6]);
    ctx.beginPath();
    ctx.moveTo(mid, wy + 115); ctx.lineTo(mid, yBar - 58);
    ctx.moveTo(mid, yBar + bh + 12); ctx.lineTo(mid, wy + wh - 65);
    ctx.stroke();
    ctx.setLineDash([]);

    var prog = easeOutCubic(seg(p, 0.10, 0.80));
    var ticks = [
      { f: 0.0, txt: "0 Ma（最新）" },
      { f: 0.30, txt: "~20 Ma" },
      { f: 0.62, txt: "~45 Ma" },
      { f: 0.92, txt: "~70 Ma（最老？）" }
    ];
    ticks.forEach(function (tk) {
      if (tk.f > prog + 0.05) return;
      [mid - tk.f * (mid - xL), mid + tk.f * (xR - mid)].forEach(function (tx, side) {
        if (tk.f === 0 && side === 1) return;
        ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(tx, yBar + bh / 2, 9, 0, 7); ctx.fill();
        ctx.fillStyle = MH_COL.cyan; ctx.beginPath(); ctx.arc(tx, yBar + bh / 2, 5, 0, 7); ctx.fill();
        if (tk.f === 0) {
          mhTagPill(tk.txt, tx, yBar - 32, MH_COL.red, "center");
        } else {
          ctx.textAlign = "center"; ctx.font = "900 22px Consolas,monospace"; ctx.fillStyle = "#F8FAFC";
          ctx.fillText(tk.txt, tx, yBar - 28);
        }
      });
    });

    // 底部结论双卡
    mhTagPill("← 魏格纳拼图（无机制：巧合？）", wx + 44, wy + wh - 54, MH_COL.red, "left");
    mhTagPill("磁条带预测 + 岩芯实测 = 铁证闭环 →", wx + ww - 44, wy + wh - 54, MH_COL.gold, "right");
    ctx.restore();

    dsdpChrome();
  };

  // ----------------------------------------------------------------------------
  // 镜10（3_3 · 01:02.4-01:10.2）：莫霍没走通换打法「不求一口最深，一排孔排成证据链」
  // ----------------------------------------------------------------------------
  DRAW.dsdp_s2_reentry_5980 = function (p, t) {
    s2ColdMapBg(p, t, 0.38);
    var ww = 1480, wh = 735, wx = Math.round((W - ww) / 2), wy = 122;
    kolaFrostedPanel(wx, wy, ww, wh, { mode: "dark", alpha: 0.68, blur: 10, radius: 16, accentCol: MH_COL.gold, sideBar: "top" });

    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 26px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("换打法：不求一口钻穿地壳，横向一排孔排成证据链", wx + 28, wy + 38);
    ctx.textAlign = "right";
    ctx.font = "800 18px " + FONT; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("深海钻探计划 DSDP 新战略", wx + ww - 28, wy + 38);
    ctx.restore();

    var ix = wx + 24, iy = wy + 70, iw = ww - 48, ih = wh - 94;
    var geo = mhGeoLayers(ix, iy, iw, ih, { seaFrac: 0.20, sedFrac: 0.56, basFrac: 0.70, mohoFrac: 0.88, showRuler: false, showLayerNames: false }, t);
    s2Particles("bubbles", ix, geo.ySea, iw, geo.ySed - geo.ySea, t, 26);

    // 左侧消散的旧策略：单口深钻莫霍面（灰暗虚线打叉）
    var oldX = ix + 185;
    ctx.save();
    ctx.globalAlpha = 0.45;
    ctx.strokeStyle = MH_COL.red; ctx.lineWidth = 3.2; ctx.setLineDash([8, 6]);
    ctx.beginPath(); ctx.moveTo(oldX, geo.ySea + 12); ctx.lineTo(oldX, geo.yMoho); ctx.stroke();
    ctx.setLineDash([]);
    ctx.restore();
    mhTagPill("旧思路：单孔直穿地幔（叫停）", oldX, geo.ySea - 30, MH_COL.red, "center");

    // 右侧新策略：横向 7 口连续钻孔依次点亮连成金色证据链！
    var prog = easeOutCubic(seg(p, 0.10, 0.82));
    var nHoles = 7;
    var lit = Math.max(1, Math.ceil(prog * nHoles));
    var x0 = ix + 450, x1 = ix + iw - 90;
    ctx.save();
    for (var h = 0; h < nHoles; h++) {
      var hx = Math.round(lerp(x0, x1, h / (nHoles - 1)));
      var isLit = h < lit;
      var hBot = geo.yBas + 24;
      ctx.strokeStyle = isLit ? MH_COL.gold : "rgba(103,232,249,0.28)";
      ctx.lineWidth = isLit ? 4.4 : 2.2;
      ctx.beginPath(); ctx.moveTo(hx, geo.ySea + 8); ctx.lineTo(hx, hBot); ctx.stroke();
      if (isLit) {
        ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(hx, hBot, 7.5, 0, 7); ctx.fill();
        ctx.fillStyle = MH_COL.gold; ctx.beginPath(); ctx.arc(hx, hBot, 4.5, 0, 7); ctx.fill();
      }
    }
    // 顶部移动的钻探船 + 连接海底所有取芯点的金色证据链
    var shipX = lerp(x0, x1, prog);
    mhShipProfile(shipX, geo.ySea - 4, 0.68, { thrusterPulse: true, t: t, shipName: "GLOMAR" });
    if (lit >= 2) {
      ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 3.2;
      ctx.beginPath(); ctx.moveTo(x0, geo.yBas + 24);
      ctx.lineTo(lerp(x0, x1, (lit - 1) / (nHoles - 1)), geo.yBas + 24); ctx.stroke();
    }
    mhTagPill("新打法：横跨洋中脊一排钻孔 → 完整年龄证据链", Math.round((x0 + x1) * 0.5), geo.yMoho - 34, MH_COL.gold, "center");
    ctx.restore();

    dsdpChrome();
  };

  // ----------------------------------------------------------------------------
  // 镜12（4_2 · 01:25.3-01:33.0）：1968 格洛玛·挑战者号横穿南大西洋洋中脊，一站站下钻
  // ----------------------------------------------------------------------------
  DRAW.dsdp_s2_leg3_1968 = function (p, t) {
    s2ColdMapBg(p, t, 0.24);
    dsdpDrawGeoPolyline(DSDP_GEO.MID_RIDGE, 1, MH_COL.red, 3.6, [12, 7]);
    var pts = DSDP_GEO.LEG3_STATIONS.map(function (s) { return { pt: mapProject(s.ll), s: s }; });
    var prog = easeOutCubic(seg(p, 0.08, 0.84));
    var nShow = Math.max(1, Math.ceil(prog * pts.length));

    ctx.save();
    ctx.lineCap = "round"; ctx.lineJoin = "round";
    if (nShow >= 2) {
      ctx.strokeStyle = "rgba(6,13,26,0.72)"; ctx.lineWidth = 9.0;
      ctx.beginPath(); ctx.moveTo(pts[0].pt.x, pts[0].pt.y);
      for (var i = 1; i < nShow; i++) ctx.lineTo(pts[i].pt.x, pts[i].pt.y);
      ctx.stroke();
      ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 4.4;
      ctx.stroke();
    }
    for (var j = 0; j < nShow; j++) {
      var it = pts[j];
      ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(it.pt.x, it.pt.y, 9.5, 0, 7); ctx.fill();
      ctx.fillStyle = MH_COL.gold; ctx.beginPath(); ctx.arc(it.pt.x, it.pt.y, 5.8, 0, 7); ctx.fill();
      if (j === 0 || j === 3 || j === pts.length - 1) {
        mhTagPill("站位 " + it.s.name + " · " + it.s.age + " Ma", it.pt.x, it.pt.y + (j === 0 ? -32 : 36), MH_COL.gold, "center");
      }
    }
    ctx.restore();

    var curIdx = Math.min(pts.length - 1, nShow - 1);
    mhShipProfile(pts[curIdx].pt.x, pts[curIdx].pt.y - 16, 0.66, { thrusterPulse: true, t: t, shipName: "GLOMAR" });

    mhFrostedCallout(pts[3].pt, 1140, 210, "1968 · 格洛玛·挑战者号", "Leg 3 航次横穿南大西洋洋中脊 · 一站站下钻", MH_COL.gold, ease(seg(p, 0.14, 0.34)));
    mhFrostedHud({ label: "DSDP 第 3 航次", value: "1968 实钻", sub: "南纬 30° 横穿大西洋中脊", progress01: prog, accent: MH_COL.gold });
    dsdpChrome();
  };

  // ----------------------------------------------------------------------------
  // 镜3（1_3 · 00:11.6-00:17.1）& 镜13（4_3 · 01:33.0-01:38.8）：
  // 1_3：开篇悬念「翻案靠海底一根石头芯」（写实岩芯筒 + 3 步悬念预告，不提前剧透 4_3 真实档案照！）
  // 4_3：情绪骤停 2 秒档案大图（AWI 南大西洋真实岩芯照 + 微体化石显微镜放大镜 + 实测年龄梯度）
  // ----------------------------------------------------------------------------
  DRAW.dsdp_s2_core_fossil = function (p, t) {
    if (shotId === "1-3") {
      s2ColdMapBg(p, t, 0.42);
      var ww = 1380, wh = 680, wx = Math.round((W - ww) / 2), wy = 148;
      kolaFrostedPanel(wx, wy, ww, wh, { mode: "dark", alpha: 0.72, blur: 12, radius: 16, accentCol: MH_COL.gold, sideBar: "top", heatGlow: 0.20 });

      // 左侧：发光深海岩芯样本柱 + 气泡粒子
      s2Particles("bubbles", wx + 40, wy + 70, 380, wh - 110, t, 22);
      dsdpCoreBarrel(wx + 235, wy + 365, 1.48, { height: 390, width: 82, climatePulse: true, layerLit: easeOutCubic(seg(p, 0.08, 0.85)) });
      mhTagPill("海底沉积岩芯样本", wx + 235, wy + wh - 46, MH_COL.gold, "center");

      // 右侧：开篇三步翻案悬念卡
      var rx = wx + 460, rw = ww - 500;
      ctx.save();
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "800 20px " + FONT; ctx.fillStyle = MH_COL.gold;
      ctx.fillText("半个世纪的科学悬案", rx, wy + 68);
      ctx.font = "900 46px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("翻案靠海底一根石头芯", rx, wy + 132);

      var items = [
        { yr: "1912", t: "魏格纳提出大陆漂移", d: "被主流学界当成「天方夜谭」晾了半世纪", c: "#94A3B8" },
        { yr: "1968", t: "格洛玛·挑战者号深海下钻", d: "横穿南大西洋中脊，从海底抓出一排沉积岩芯", c: MH_COL.cyan },
        { yr: "铁证", t: "微体化石锁死海底年龄", d: "离洋中脊越远越老，板块构造一锤定音", c: MH_COL.gold }
      ];
      items.forEach(function (it, idx) {
        var iy = wy + 228 + idx * 136;
        var a = ease(seg(p, 0.08 + idx * 0.16, 0.28 + idx * 0.16));
        ctx.save(); ctx.globalAlpha = lerp(0.32, 1.0, a);
        kolaFrostedPanel(rx, iy, rw, 108, { mode: "dark", alpha: 0.62, blur: 6, radius: 12, accentCol: it.c, sideBar: "left" });
        ctx.font = "900 28px Consolas,monospace"; ctx.fillStyle = it.c; ctx.fillText(it.yr, rx + 26, iy + 54);
        ctx.font = "900 26px " + FONT; ctx.fillStyle = "#FFFFFF"; ctx.fillText(it.t, rx + 132, iy + 36);
        ctx.font = "700 19px " + FONT; ctx.fillStyle = "#CBD5E1"; ctx.fillText(it.d, rx + 132, iy + 74);
        ctx.restore();
      });
      ctx.restore();
      dsdpChrome();
      return;
    }

    s2ColdMapBg(p, t, 0.48);

    // 左侧大幅高清档案展板（占屏宽 57%）
    var fx = 84, fy = 116, fw = 1090, fh = 748;
    s2ArchiveHero(
      DSDP_CORE_IMG, fx, fy, fw, fh,
      "实拍：南大西洋洋壳沉积岩芯（AWI · H. Grobe · CC BY 3.0）",
      "DSDP LEG 3 · CORE ARCHIVE",
      p, MH_COL.gold
    );

    // 右侧：写实微体化石显微镜放大镜（复用高质量浮游微体化石与气泡动画，彻底替代简陋小旋涡！）+ 年龄递增卡
    var rx = fx + fw + 28, rw = W - rx - 72;
    kolaFrostedPanel(rx, fy, rw, 430, { mode: "dark", alpha: 0.72, blur: 10, radius: 16, accentCol: MH_COL.cyan, sideBar: "top" });
    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "800 18px " + FONT; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("岩芯最底层微体化石定年", rx + 26, fy + 36);
    ctx.font = "900 28px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("离脊越远，化石越古老", rx + 26, fy + 80);
    ctx.restore();
    // 显微放大镜视野（居中于右卡下半区）
    kolaFossilMagnifier(fx + fw - 40, fy + fh - 160, Math.round(rx + rw * 0.50), fy + 266, 128, t, ease(seg(p, 0.08, 0.32)), "海底底层微体化石定年");

    // 右下年龄实测阶梯卡
    var c2y = fy + 454, c2h = fy + fh - c2y;
    kolaFrostedPanel(rx, c2y, rw, c2h, { mode: "dark", alpha: 0.72, blur: 10, radius: 16, accentCol: MH_COL.gold, sideBar: "left" });
    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "800 18px " + FONT; ctx.fillStyle = MH_COL.gold;
    ctx.fillText("南大西洋实测年龄梯度", rx + 26, c2y + 38);
    var rows = [
      ["洋中脊中心", "0–11 Ma（极年轻）", MH_COL.red],
      ["中脊中段", "24–39 Ma（对称递增）", MH_COL.gold],
      ["远离洋中脊", "48–67 Ma（显著变老）", MH_COL.cyan]
    ];
    rows.forEach(function (rwItem, idx) {
      var ry = c2y + 96 + idx * 62;
      ctx.font = "700 20px " + FONT; ctx.fillStyle = "#CBD5E1";
      ctx.fillText(rwItem[0], rx + 26, ry);
      ctx.font = "900 22px " + FONT; ctx.fillStyle = rwItem[2];
      ctx.fillText(rwItem[1], rx + 168, ry);
    });
    ctx.restore();

    dsdpChrome();
  };

  // ----------------------------------------------------------------------------
  // 镜15（5_2 · 01:52.7-02:01.6）：全场高潮收藏闭环帧！
  // 左右两侧岩芯年龄对称重合（青线预测转金线实测）+ 轻震屏砸落大红章「实测证实 · 海底扩张」
  // ----------------------------------------------------------------------------
  DRAW.dsdp_s2_symmetry_match = function (p, t) {
    var shk = s2ShakeOffset(p, t, 0.56, 0.22, 7.0);
    ctx.save();
    ctx.translate(shk.x, shk.y);
    s2ColdMapBg(p, t, 0.42);

    var ww = 1500, wh = 735, wx = Math.round((W - ww) / 2), wy = 122;
    kolaFrostedPanel(wx, wy, ww, wh, { mode: "dark", alpha: 0.72, blur: 12, radius: 16, accentCol: MH_COL.gold, sideBar: "top", heatGlow: 0.26 });

    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 28px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("左右对称重合：海底扩张从推测变成实测", wx + 32, wy + 42);
    ctx.textAlign = "right";
    ctx.font = "800 19px " + FONT; ctx.fillStyle = MH_COL.gold;
    ctx.fillText("青线（磁条带预测） ≡ 金线（岩芯实测年龄）", wx + ww - 32, wy + 42);

    // 对称 V 型实测年龄图（横轴：距洋中脊距离 km；纵轴：底层化石年龄 Ma）
    var gx0 = wx + 86, gx1 = wx + ww - 86, gyTop = wy + 110, gyBot = wy + wh - 110;
    var midX = Math.round((gx0 + gx1) * 0.5);
    ctx.strokeStyle = "rgba(255,255,255,0.12)"; ctx.lineWidth = 1.2;
    for (var g = 0; g <= 4; g++) {
      var yy = Math.round(lerp(gyBot, gyTop, g / 4));
      ctx.beginPath(); ctx.moveTo(gx0, yy); ctx.lineTo(gx1, yy); ctx.stroke();
      ctx.textAlign = "right"; ctx.font = "700 16px Consolas,monospace"; ctx.fillStyle = "#94A3B8";
      ctx.fillText((g * 20) + " Ma", gx0 - 12, yy);
    }
    // 洋中脊对称中轴
    ctx.strokeStyle = "#FF4D6D"; ctx.lineWidth = 3.0; ctx.setLineDash([10, 6]);
    ctx.beginPath(); ctx.moveTo(midX, gyTop); ctx.lineTo(midX, gyBot); ctx.stroke();
    ctx.setLineDash([]);
    mhTagPill("洋中脊对称轴（0 Ma）", midX, gyBot + 36, MH_COL.red, "center");

    // 磁条带青色理论预测 V 线
    ctx.strokeStyle = "rgba(103,232,249,0.55)"; ctx.lineWidth = 5.0; ctx.setLineDash([12, 8]);
    ctx.beginPath(); ctx.moveTo(gx0 + 30, gyTop + 26); ctx.lineTo(midX, gyBot - 12); ctx.lineTo(gx1 - 30, gyTop + 26); ctx.stroke();
    ctx.setLineDash([]);

    // 7 组真实 Leg 3 岩芯实测金点沿对称 V 线逐个落点重合！
    var pts = [
      { f: -0.88, age: 67, lbl: "Site 21 · 67Ma" },
      { f: -0.56, age: 40, lbl: "Site 20 · 40Ma" },
      { f: -0.26, age: 24, lbl: "Site 19 · 24Ma" },
      { f: 0.0,   age: 11, lbl: "Site 16 · 11Ma" },
      { f: 0.26,  age: 24, lbl: "Site 15 · 24Ma" },
      { f: 0.56,  age: 39, lbl: "Site 14 · 39Ma" },
      { f: 0.88,  age: 66, lbl: "Site 18 · 66Ma" }
    ];
    var prog = easeOutCubic(seg(p, 0.06, 0.54));
    var coords = pts.map(function (pt) {
      return {
        x: Math.round(midX + pt.f * (midX - gx0 - 30)),
        y: Math.round(lerp(gyBot - 12, gyTop + 26, pt.age / 72)),
        lbl: pt.lbl
      };
    });
    // 金线连结实测点
    var nShow = Math.max(1, Math.ceil(prog * coords.length));
    if (nShow >= 2) {
      ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 5.4;
      ctx.beginPath(); ctx.moveTo(coords[0].x, coords[0].y);
      for (var i = 1; i < nShow; i++) ctx.lineTo(coords[i].x, coords[i].y);
      ctx.stroke();
    }
    for (var j = 0; j < nShow; j++) {
      var c = coords[j];
      ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(c.x, c.y, 11, 0, 7); ctx.fill();
      ctx.fillStyle = MH_COL.gold; ctx.beginPath(); ctx.arc(c.x, c.y, 6.8, 0, 7); ctx.fill();
      if (j === 0) {
        mhTagPill(c.lbl, c.x + 8, c.y - 38, MH_COL.gold, "center");
      } else if (j === 2) {
        mhTagPill(c.lbl, c.x - 24, c.y + 36, MH_COL.gold, "right");
      } else if (j === 4) {
        mhTagPill(c.lbl, c.x + 24, c.y + 36, MH_COL.gold, "left");
      } else if (j === 6) {
        mhTagPill(c.lbl, c.x - 8, c.y - 38, MH_COL.gold, "center");
      }
    }
    ctx.restore();

    if (shk.flash > 0.01) {
      ctx.fillStyle = "rgba(239,68,68," + shk.flash.toFixed(2) + ")";
      ctx.fillRect(0, 0, W, H);
    }
    s2ShockStamp(W / 2, wy + 245, "实测证实 · 海底扩张", "MAGNETIC PREDICTION = CORE AGE", p, 0.56, -0.08, "#FF4D6D");

    ctx.restore();
    dsdpChrome();
  };

  // ----------------------------------------------------------------------------
  // 镜16（5_3 · 02:01.6-02:08.9）：大洋地壳没有一块超过约 2 亿年（海底循环翻新）
  // ----------------------------------------------------------------------------
  DRAW.dsdp_s2_age_200ma = function (p, t) {
    s2ColdMapBg(p, t, 0.36);
    var ww = 1460, wh = 680, wx = Math.round((W - ww) / 2), wy = 148;
    kolaFrostedPanel(wx, wy, ww, wh, { mode: "dark", alpha: 0.70, blur: 10, radius: 16, accentCol: MH_COL.gold, sideBar: "top", heatGlow: 0.18 });
    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 30px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("大洋地壳 ≤ 约 2 亿年 · 海底像传送带持续翻新", wx + 32, wy + 46);

    var bx = wx + 64, bw = ww - 128;
    // 大陆地壳 ~40 亿年 vs 大洋地壳 ≤ 2 亿年 强烈柱状反差
    var grow = easeOutCubic(seg(p, 0.08, 0.64));
    ctx.font = "800 22px " + FONT; ctx.fillStyle = "#CBD5E1";
    ctx.fillText("大陆古老地壳（最老可达 ~40 亿年）", bx, wy + 145);
    ctx.fillStyle = "rgba(255,255,255,0.10)"; ctx.beginPath(); ctx.roundRect(bx, wy + 175, bw, 56, 10); ctx.fill();
    ctx.fillStyle = "#475569"; ctx.beginPath(); ctx.roundRect(bx, wy + 175, Math.round(bw * grow), 56, 10); ctx.fill();
    ctx.font = "900 26px " + FONT; ctx.fillStyle = "#F8FAFC"; ctx.fillText("~40 亿年", bx + 24, wy + 204);

    ctx.font = "800 22px " + FONT; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("全部大洋地壳（无一超过约 2 亿年 · 仅大陆 1/20！）", bx, wy + 305);
    ctx.fillStyle = "rgba(103,232,249,0.12)"; ctx.beginPath(); ctx.roundRect(bx, wy + 335, bw, 56, 10); ctx.fill();
    var ocW = Math.max(110, Math.round(bw * 0.08 * grow));
    ctx.fillStyle = MH_COL.gold; ctx.beginPath(); ctx.roundRect(bx, wy + 335, ocW, 56, 10); ctx.fill();
    ctx.font = "900 26px " + FONT; ctx.fillStyle = "#FDE047"; ctx.fillText("≤ 约 2 亿年（海沟俯冲回收）", bx + ocW + 24, wy + 364);

    // 底部传送带循环示意图
    var cy = wy + 525;
    s2Particles("currents", bx, cy - 35, bw, 70, t, 20);
    mhTagPill("洋中脊不断诞生新壳 →", bx, cy, MH_COL.red, "left");
    mhTagPill("← 旧洋壳在海沟俯冲回地幔", bx + bw, cy, MH_COL.cyan, "right");
    ctx.restore();
    dsdpChrome();
  };

  // ----------------------------------------------------------------------------
  // 镜2（1_2）& 镜14（5_1）：
  // 1_2：居中地震波脉冲卡（去掉底部穿出黄虚线）；5_1：左地图实景双向扩张箭头 + 右传送带速率卡（彻底去重！）
  // ----------------------------------------------------------------------------
  DRAW.dsdp_s2_spread_quakes = function (p, t) {
    if (shotId === "5-1") {
      s2ColdMapBg(p, t, 0.24);
      dsdpDrawGeoPolyline(DSDP_GEO.MID_RIDGE, 1, MH_COL.red, 3.8, [12, 7]);
      s2Particles("currents", 120, 160, 1000, 740, t, 24);
      var prog5 = easeOutCubic(seg(p, 0.06, 0.78));
      // 在大西洋中脊两侧绘制醒目双向拉裂箭头
      var midA = mapProject([-14.0, -18.0]), midB = mapProject([-14.0, -32.0]);
      ctx.save();
      [midA, midB].forEach(function (mp) {
        var len = Math.round(108 * prog5);
        ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 4.6;
        ctx.beginPath(); ctx.moveTo(mp.x - 16, mp.y); ctx.lineTo(mp.x - 16 - len, mp.y);
        ctx.moveTo(mp.x + 16, mp.y); ctx.lineTo(mp.x + 16 + len, mp.y); ctx.stroke();
        if (len > 30) {
          ctx.fillStyle = MH_COL.gold;
          ctx.beginPath(); ctx.moveTo(mp.x - 32 - len, mp.y); ctx.lineTo(mp.x - 12 - len, mp.y - 10); ctx.lineTo(mp.x - 12 - len, mp.y + 10); ctx.closePath(); ctx.fill();
          ctx.beginPath(); ctx.moveTo(mp.x + 32 + len, mp.y); ctx.lineTo(mp.x + 12 + len, mp.y - 10); ctx.lineTo(mp.x + 12 + len, mp.y + 10); ctx.closePath(); ctx.fill();
        }
      });
      ctx.restore();
      mhTagPill("← 南美板块西移", midA.x - 125, midA.y - 34, MH_COL.cyan, "center");
      mhTagPill("非洲板块东移 →", midA.x + 102, midA.y - 34, MH_COL.cyan, "center");

      // 右侧磨砂大洋传送带速率卡
      var rx = 1196, ry = 175, rw = 644, rh = 580;
      kolaFrostedPanel(rx, ry, rw, rh, { mode: "dark", alpha: 0.74, blur: 12, radius: 16, accentCol: MH_COL.gold, sideBar: "top", heatGlow: 0.22 });
      ctx.save();
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "800 18px " + FONT; ctx.fillStyle = MH_COL.cyan;
      ctx.fillText("实测海底扩张速率 · 大洋传送带", rx + 34, ry + 44);
      ctx.font = "900 72px " + FONT; ctx.fillStyle = "#FDE047";
      ctx.fillText("约 2.5 厘米/年", rx + 34, ry + 136);
      ctx.font = "800 24px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("单看像指甲生长，乘上几千万年就是整片大洋", rx + 34, ry + 214);
      var rows5 = [
        ["100 年", "拉开约 2.5 米", MH_COL.cyan],
        ["100 万年", "拉开约 25 公里", MH_COL.gold],
        ["1 亿年", "撕出 2,500 公里宽南大西洋", MH_COL.red]
      ];
      rows5.forEach(function (r5, idx) {
        var yy = ry + 302 + idx * 82;
        ctx.fillStyle = r5[2]; ctx.fillRect(rx + 34, yy - 14, 5, 32);
        ctx.font = "900 24px Consolas,monospace"; ctx.fillStyle = r5[2]; ctx.fillText(r5[0], rx + 52, yy + 2);
        ctx.font = "800 24px " + FONT; ctx.fillStyle = "#E2E8F0"; ctx.fillText(r5[1], rx + 210, yy + 2);
      });
      ctx.restore();
      mhFrostedHud({ label: "板块传送带", value: "2.5 cm/年", sub: "南大西洋持续向外扩张", progress01: prog5, accent: MH_COL.gold });
      dsdpChrome();
      return;
    }

    s2ColdMapBg(p, t, 0.36);
    s2Particles("currents", 160, 180, 1600, 700, t, 26);

    var wx = 260, wy = 195, ww = 1400, wh = 560;
    kolaFrostedPanel(wx, wy, ww, wh, { mode: "dark", alpha: 0.68, blur: 10, radius: 16, accentCol: MH_COL.gold, sideBar: "top", heatGlow: 0.20 });
    ctx.save();
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "800 20px Consolas,monospace"; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("TECTONIC CONVEYOR BELT · 2.5 CM / YEAR", W / 2, wy + 52);
    ctx.font = "900 48px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("脚下地面不是静止舞台，而是慢速传送带", W / 2, wy + 135);
    ctx.font = "900 62px " + FONT; ctx.fillStyle = "#FDE047";
    ctx.fillText("2.5 厘米/年 × 几千万年 = 整片大洋", W / 2, wy + 255);
    ctx.font = "800 28px " + FONT; ctx.fillStyle = "#FCA5A5";
    ctx.fillText("板块边缘偶尔卡住再猛地错动 → 就是地震与海啸", W / 2, wy + 365);
    // 震波脉冲圆
    for (var i = 0; i < 3; i++) {
      var ph = (t * 0.8 + i * 0.33) % 1;
      ctx.strokeStyle = "rgba(255,77,109," + (0.75 * (1 - ph)).toFixed(2) + ")"; ctx.lineWidth = 2.6;
      ctx.beginPath(); ctx.arc(W / 2, wy + 465, 14 + ph * 95, 0, 7); ctx.stroke();
    }
    ctx.fillStyle = "#FF4D6D"; ctx.beginPath(); ctx.arc(W / 2, wy + 465, 9, 0, 7); ctx.fill();
    ctx.restore();
    dsdpChrome();
  };

  // ----------------------------------------------------------------------------
  // 镜17（6_1 · 02:08.9-02:17.2）：15 年 624 站位 1,092 孔 97 公里岩芯（全球站位网 + 底部大号账单卡）
  // ----------------------------------------------------------------------------
  DRAW.dsdp_s2_dsdp_ledger = function (p, t) {
    s2ColdMapBg(p, t, 0.24);
    var globalSites = [
      [-91, 25], [-73, 28], [-45, 26], [-24, -12], [-14, -30],
      [62, 10], [88, -8], [116, 18], [142, 32], [-156, 22], [-105, 14], [-135, -18]
    ];
    var prog = easeOutCubic(seg(p, 0.06, 0.78));
    var nShow = Math.max(1, Math.ceil(prog * globalSites.length));
    ctx.save();
    for (var i = 0; i < nShow; i++) {
      var pt = mapProject(globalSites[i]);
      ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(pt.x, pt.y, 8.5, 0, 7); ctx.fill();
      ctx.fillStyle = MH_COL.gold; ctx.beginPath(); ctx.arc(pt.x, pt.y, 5.2, 0, 7); ctx.fill();
      if (i === nShow - 1) {
        var ph = (t * 0.8) % 1;
        ctx.strokeStyle = "rgba(103,232,249," + (0.85 * (1 - ph)).toFixed(2) + ")"; ctx.lineWidth = 2.4;
        ctx.beginPath(); ctx.arc(pt.x, pt.y, 10 + ph * 34, 0, 7); ctx.stroke();
      }
    }
    // 补 3 个主要大洋地名（深海暗描边 + 浅青字，避开底部 4 格账单卡）
    [
      { ll: [-34, 22], txt: "大 西 洋" },
      { ll: [-142, 4], txt: "太 平 洋" },
      { ll: [76, 4],   txt: "印 度 洋" }
    ].forEach(function (oc) {
      var op = mapProject(oc.ll);
      if (op.x > 90 && op.x < W - 90 && op.y > 90 && op.y < 595) {
        aralHaloText(oc.txt, op.x, op.y, "800 22px " + FONT, "rgba(186,230,253,0.88)", "center", "middle", 5.0, "rgba(6,13,26,0.88)");
      }
    });
    ctx.restore();

    // 底部横向 4 格大号磨砂成绩单（占屏 84%，数字依次滚动点亮）
    var bw = 1600, bh = 210, bx = Math.round((W - bw) / 2), by = 640;
    kolaFrostedPanel(bx, by, bw, bh, { mode: "dark", alpha: 0.76, blur: 12, radius: 16, accentCol: MH_COL.gold, sideBar: "top" });
    var cols = [
      { k: "持续作业", v: Math.round(lerp(0, 15, prog)) + " 年", sub: "1968–1983", col: MH_COL.cyan },
      { k: "全球钻探站位", v: fmt(Math.round(lerp(0, 624, prog))) + " 个", sub: "覆盖各大洋盆", col: MH_COL.gold },
      { k: "累计钻孔", v: fmt(Math.round(lerp(0, 1092, prog))) + " 口", sub: "系统性取芯链", col: "#FFFFFF" },
      { k: "取回岩芯总长", v: Math.round(lerp(0, 97, prog)) + " 公里+", sub: "写进地球史教科书", col: MH_COL.gold }
    ];
    ctx.save();
    var colW = bw / 4;
    cols.forEach(function (c, idx) {
      var cx = Math.round(bx + colW * idx + colW * 0.5);
      if (idx > 0) {
        ctx.strokeStyle = "rgba(255,255,255,0.14)"; ctx.lineWidth = 1.4;
        ctx.beginPath(); ctx.moveTo(bx + colW * idx, by + 34); ctx.lineTo(bx + colW * idx, by + bh - 34); ctx.stroke();
      }
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.font = "800 18px " + FONT; ctx.fillStyle = "#CBD5E1"; ctx.fillText(c.k, cx, by + 48);
      ctx.font = "900 50px " + FONT; ctx.fillStyle = c.col; ctx.fillText(c.v, cx, by + 112);
      ctx.font = "700 17px " + FONT; ctx.fillStyle = "#94A3B8"; ctx.fillText(c.sub, cx, by + 168);
    });
    ctx.restore();

    dsdpChrome("全球大洋 · DSDP 15 年钻探网");
  };

  // ----------------------------------------------------------------------------
  // 镜18（6_2 · 02:17.2-02:25.5）：1985 乔迪斯·决心号接棒，1998 开进南海中国加入（真实南海坐标！）
  // ----------------------------------------------------------------------------
  DRAW.dsdp_s2_scs_1998 = function (p, t) {
    s2ColdMapBg(p, t, 0.22);
    var pts = DSDP_GEO.SCS_SITES.map(function (ll) { return mapProject(ll); });
    var prog = easeOutCubic(seg(p, 0.08, 0.78));
    var nShow = Math.max(1, Math.ceil(prog * pts.length));
    ctx.save();
    if (nShow >= 2) {
      ctx.strokeStyle = "rgba(6,13,26,0.70)"; ctx.lineWidth = 8.4;
      ctx.beginPath(); ctx.moveTo(pts[0].x, pts[0].y);
      for (var i = 1; i < nShow; i++) ctx.lineTo(pts[i].x, pts[i].y);
      ctx.stroke();
      ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 4.2; ctx.stroke();
    }
    for (var j = 0; j < nShow; j++) {
      ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(pts[j].x, pts[j].y, 9, 0, 7); ctx.fill();
      ctx.fillStyle = MH_COL.gold; ctx.beginPath(); ctx.arc(pts[j].x, pts[j].y, 5.5, 0, 7); ctx.fill();
    }
    ctx.restore();
    mhShipProfile(pts[nShow - 1].x, pts[nShow - 1].y - 16, 0.68, { thrusterPulse: true, t: t, shipName: "JOIDES" });

    mhFrostedCallout(pts[0], 1120, 220, "1998 · 决心号开进南海", "1985 乔迪斯·决心号接棒 · 中国正式加入 ODP", MH_COL.gold, ease(seg(p, 0.12, 0.34)));
    mhFrostedHud({ label: "ODP 184 航次", value: "1998 南海", sub: "中国科学家主导南海首次深海钻探", progress01: prog, accent: MH_COL.gold });
    dsdpChrome("18.5°N, 115.8°E · 南海 ODP 184");
  };

  // ----------------------------------------------------------------------------
  // 镜19（6_3 · 02:25.5-02:36.8）：南海岩芯读远古气候（占屏 74% 磨砂沉积层气候剖面 + 真实南海坐标！）
  // ----------------------------------------------------------------------------
  DRAW.dsdp_s2_climate_layers = function (p, t) {
    s2ColdMapBg(p, t, 0.36);
    var ww = 1420, wh = 730, wx = Math.round((W - ww) / 2), wy = 122;
    kolaFrostedPanel(wx, wy, ww, wh, { mode: "dark", alpha: 0.70, blur: 12, radius: 16, accentCol: MH_COL.cyan, sideBar: "top" });

    ctx.save();
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 26px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("深海岩芯里的「远古气候账本」", wx + 32, wy + 40);
    ctx.textAlign = "right";
    ctx.font = "800 18px " + FONT; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("沉积层微体化石 + 氧同位素化学信号", wx + ww - 32, wy + 40);
    ctx.restore();

    // 左侧放大写实岩芯筒 + 动态气泡
    var coreX = wx + 220, coreY = wy + 405;
    s2Particles("bubbles", wx + 40, wy + 90, 360, 600, t, 20);
    dsdpCoreBarrel(coreX, coreY, 1.42, { height: 390, width: 78, climatePulse: true, layerLit: easeOutCubic(seg(p, 0.08, 0.80)) });

    // 右侧远古海温 & 海平面波动曲线卡片
    var gx = wx + 430, gy = wy + 96, gw = ww - 470, gh = 590;
    kolaFrostedPanel(gx, gy, gw, gh, { mode: "dark", alpha: 0.56, blur: 6, radius: 14, accentCol: MH_COL.gold, sideBar: "left" });
    ctx.save();
    var cProg = easeOutCubic(seg(p, 0.10, 0.82));
    var x0 = gx + 54, x1 = gx + gw - 46, yMid = gy + 240;
    ctx.strokeStyle = "rgba(255,255,255,0.12)"; ctx.lineWidth = 1.2;
    for (var gi = -2; gi <= 2; gi++) {
      ctx.beginPath(); ctx.moveTo(x0, yMid + gi * 56); ctx.lineTo(x1, yMid + gi * 56); ctx.stroke();
    }
    // 冰期-间冰期古海温/海平面波浪曲线
    ctx.strokeStyle = MH_COL.cyan; ctx.lineWidth = 4.2;
    ctx.beginPath();
    var steps = 60, nEnd = Math.max(2, Math.round(steps * cProg));
    for (var k = 0; k <= nEnd; k++) {
      var u = k / steps;
      var px = lerp(x0, x1, u);
      var py = yMid - Math.sin(u * Math.PI * 5.2) * 74 - Math.cos(u * Math.PI * 2.1) * 26;
      if (k === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
    }
    ctx.stroke();

    // 3 组层级解码指标卡
    var cards = [
      { t: "暖期 · 海平面上升", d: "氧同位素偏轻 · 冰川融化", c: MH_COL.red },
      { t: "冰期 · 海平面下降", d: "微体化石喜冷种爆发", c: MH_COL.cyan },
      { t: "季风与碳循环", d: "南海百万年气候连续档案", c: MH_COL.gold }
    ];
    cards.forEach(function (cd, idx) {
      var cy = gy + 410 + idx * 54;
      ctx.fillStyle = cd.c; ctx.fillRect(x0, cy - 12, 5, 24);
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "900 22px " + FONT; ctx.fillStyle = cd.c; ctx.fillText(cd.t, x0 + 18, cy);
      ctx.font = "700 19px " + FONT; ctx.fillStyle = "#CBD5E1"; ctx.fillText(cd.d, x0 + 248, cy);
    });
    ctx.restore();

    dsdpChrome("18.5°N, 115.8°E · 南海 ODP 184");
  };

  // ----------------------------------------------------------------------------
  // 兼容旧组件名：retire_2024 / total_400km
  // ----------------------------------------------------------------------------
  DRAW.dsdp_s2_retire_2024 = function (p, t) { DRAW.dsdp_s2_closing_loop(p, t); };
  DRAW.dsdp_s2_total_400km = function (p, t) { DRAW.dsdp_s2_dsdp_ledger(p, t); };

  // ----------------------------------------------------------------------------
  // 镜20（7_1 · 02:36.8-02:54.8）：2024 决心号退役 · 每年 7,200 万美元 · 占屏 78% 对称烟熏玻璃「养」/「停」双卡
  // ----------------------------------------------------------------------------
  DRAW.dsdp_s2_closing_loop = function (p, t) {
    s2ColdMapBg(p, t, 0.36);

    var topA = ease(seg(p, 0.05, 0.20));
    if (topA > 0.02) {
      ctx.save(); ctx.globalAlpha = topA;
      var qTxt = "2024 决心号退役 · 每年 7,200 万美元 · 换作你拍板";
      ctx.font = "900 34px " + FONT;
      var qw = Math.round(ctx.measureText(qTxt).width + 88);
      var qx = Math.round((W - qw) / 2), qy = 116;
      kolaFrostedPanel(qx, qy, qw, 76, { mode: "dark", alpha: 0.72, blur: 10, radius: 14, accentCol: MH_COL.gold, sideBar: "top" });
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillStyle = "#FFFFFF";
      ctx.fillText(qTxt, W / 2, qy + 39);
      ctx.restore();
    }

    // 占屏 78% 对称深色磨砂烟熏玻璃双卡（严格对齐分镜表：养船还是停船 · 评论只打一字）
    ep12ChoiceCards({
      leftAlpha: ease(seg(p, 0.16, 0.32)),
      rightAlpha: ease(seg(p, 0.24, 0.40)),
      ctaAlpha: ease(seg(p, 0.34, 0.50)),
      y: 312,
      cw: 710,
      ch: 300,
      gap: 76,
      titleFs: 86,
      leftKicker: "继续下钻读海底",
      leftTitle: "「养」",
      leftSub: "每年 7,200 万美元 · 拿一手海底岩芯",
      rightKicker: "靠卫星遥测省钱",
      rightTitle: "「停」",
      rightSub: "省下高额船费 · 但卫星读不到海底年龄",
      ctaText: "继续「养」船还是「停」船 · 评论只打一字",
      ctaY: 742
    });

    dsdpChrome();
  };

  // ============================================================================
  // S02E04 《英吉利海峡隧道 Channel Tunnel》第二季新规则模块（统一引擎一处实现 · 2026-12-27）
  // 跟随主角：盾构机 TBM（英国左 → 法国右全期统一，青线=海底掘进中，金线=贯通/通车）
  // ============================================================================
  var CHUNNEL_GEO = {
    UK_PORTAL: [1.148, 51.097],   // Folkestone / Shakespeare Cliff (UK left)
    MEET_PT:   [1.548, 50.992],   // 1990.12.1 Breakthrough point (22.3km UK / 15.6km FR)
    FR_PORTAL: [1.812, 50.922],   // Sangatte / Coquelles (FR right)
    LONDON:    [-0.126, 51.531],  // St Pancras
    PARIS:     [2.355, 48.881],   // Gare du Nord
    ROUTE:     [[1.148, 51.097], [1.310, 51.062], [1.455, 51.022], [1.548, 50.992], [1.685, 50.955], [1.812, 50.922]],
    EUROSTAR:  [[-0.126, 51.531], [0.550, 51.280], [1.148, 51.097], [1.548, 50.992], [1.812, 50.922], [2.520, 50.360], [2.355, 48.881]]
  };

  function chunnelChrome(coordLabel) {
    ctx.save();
    aralHaloText("超级工程 · 英吉利海峡隧道", 72, 24, "900 20px " + FONT, AK.ink, "left", "middle", 6.5, KS2.halo);
    aralHaloText(coordLabel || "51.01°N, 1.50°E · CHANNEL TUNNEL", W - 72, 24, "800 18px Consolas,monospace", AK.amber, "right", "middle", 6.5, KS2.halo);
    var barX = 72, barY = 48, barW = W - 144;
    ctx.fillStyle = "rgba(15,23,42,0.22)";
    ctx.fillRect(barX, barY, barW, 3);
    var totalDur = (window.EPISODE && window.EPISODE.total_duration_s) || 170.33;
    var prog = clamp((GT0 + CUR_SEC) / totalDur, 0, 1);
    ctx.fillStyle = AK.hudGold;
    ctx.fillRect(barX, barY, barW * prog, 3);
    ctx.restore();
  }

  // S02E04 统一深色磨砂单焦点卡（手机横看大字高对比，无碎字、无杂线穿卡）
  function chunnelFocusCard(x, y, w, h, opts) {
    opts = opts || {};
    var al = opts.alpha != null ? clamp(opts.alpha, 0, 1) : 1;
    if (al <= 0.02) return;
    var col = opts.accent || MH_COL.cyan;
    ctx.save();
    ctx.globalAlpha = al;
    kolaFrostedPanel(Math.round(x), Math.round(y), Math.round(w), Math.round(h), {
      mode: "dark",
      alpha: opts.bgAlpha != null ? opts.bgAlpha : 0.78,
      blur: 10,
      radius: 16,
      accentCol: col,
      sideBar: opts.sideBar || "left",
      heatGlow: opts.heatGlow || 0
    });
    var cx = opts.center ? Math.round(x + w / 2) : Math.round(x + 32);
    var ta = opts.center ? "center" : "left";
    ctx.textAlign = ta;
    ctx.textBaseline = "middle";
    var curY = Math.round(y + 34);
    if (opts.kicker) {
      ctx.font = "800 20px " + FONT;
      ctx.fillStyle = col;
      ctx.fillText(opts.kicker, cx, curY);
      curY += 44;
    }
    if (opts.title) {
      ctx.font = "900 " + (opts.titleFs || 44) + "px " + FONT;
      ctx.fillStyle = "#FFFFFF";
      ctx.fillText(opts.title, cx, curY + (opts.titleFs ? (opts.titleFs - 44) * 0.25 : 0));
      curY += (opts.titleFs || 44) + 14;
    }
    if (opts.sub) {
      ctx.font = "700 " + (opts.subFs || 24) + "px " + FONT;
      ctx.fillStyle = "#CBD5E1";
      ctx.fillText(opts.sub, cx, curY);
    }
    ctx.restore();
  }

  // 写实盾构机 TBM 侧剖小模型（dir=+1 向右掘进 / dir=-1 向左掘进，支持 opts.angle 切线旋转且自动防倒立）
  function chunnelTbm(cx, cy, sc, dir, rotSec, opts) {
    opts = opts || {};
    var sealed = !!opts.sealed;
    var d = dir || 1;
    var ang = opts.angle || 0;
    // 归一化角度到 (-PI/2, PI/2] 并同步翻转水平方向，保证无论左→右还是右→左均正向不倒立
    while (ang > Math.PI) ang -= Math.PI * 2;
    while (ang < -Math.PI) ang += Math.PI * 2;
    if (ang > Math.PI * 0.5) { ang -= Math.PI; d = -d; }
    else if (ang < -Math.PI * 0.5) { ang += Math.PI; d = -d; }
    ctx.save();
    ctx.translate(cx, cy);
    if (ang) ctx.rotate(ang);
    ctx.scale(sc * d, sc);

    // 柔投影 + 暖白外廓
    ctx.fillStyle = "rgba(4,10,22,0.52)";
    ctx.beginPath(); ctx.roundRect(-84, -22, 168, 52, 8); ctx.fill();
    ctx.fillStyle = "rgba(226,232,240,0.85)";
    ctx.beginPath(); ctx.roundRect(-88, -32, 176, 64, 10); ctx.fill();

    // 后部混凝土管片与后配套拖车骨架
    ctx.fillStyle = "#64748B"; ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 1.6;
    ctx.fillRect(-82, -24, 62, 48); ctx.strokeRect(-82, -24, 62, 48);
    ctx.strokeStyle = "#CBD5E1"; ctx.lineWidth = 1.2;
    for (var rx = -70; rx <= -32; rx += 12) {
      ctx.beginPath(); ctx.moveTo(rx, -24); ctx.lineTo(rx, 24); ctx.stroke();
    }

    // 盾体钢壳
    var bodyG = ctx.createLinearGradient(0, -28, 0, 28);
    bodyG.addColorStop(0, "#E2E8F0"); bodyG.addColorStop(0.45, "#64748B"); bodyG.addColorStop(1, "#1E293B");
    ctx.fillStyle = bodyG; ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 1.8;
    ctx.fillRect(-20, -26, 78, 52); ctx.strokeRect(-20, -26, 78, 52);

    if (sealed) {
      ctx.fillStyle = "#38BDF8"; ctx.fillRect(28, -26, 16, 52);
      ctx.strokeStyle = "#0B192C"; ctx.strokeRect(28, -26, 16, 52);
    } else {
      ctx.fillStyle = "#1E293B"; ctx.fillRect(-10, -14, 48, 28);
      ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 2.6;
      ctx.beginPath(); ctx.moveTo(-8, -6); ctx.lineTo(36, -6); ctx.moveTo(-8, 6); ctx.lineTo(36, 6); ctx.stroke();
    }

    // 前部旋转金属刀盘
    ctx.fillStyle = "#334155"; ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 1.8;
    ctx.fillRect(58, -28, 18, 56); ctx.strokeRect(58, -28, 18, 56);
    ctx.fillStyle = "#F59E0B"; ctx.fillRect(72, -26, 8, 52);
    var ph = ((rotSec || 0) * 2.2) % 1;
    ctx.strokeStyle = "#F8FAFC"; ctx.lineWidth = 2.2;
    for (var i = 0; i < 5; i++) {
      var yy = lerp(-24, 24, (i / 5 + ph * 0.2) % 1);
      ctx.beginPath(); ctx.moveTo(64, yy); ctx.lineTo(84, yy); ctx.stroke();
    }
    ctx.restore();
  }

  // 写实高速列车（欧洲之星侧影小模型，非卡通）
  function chunnelTrain(cx, cy, sc, angleRad) {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(angleRad || 0);
    ctx.scale(sc, sc);
    ctx.fillStyle = "rgba(252,249,242,0.90)";
    ctx.beginPath(); ctx.roundRect(-84, -17, 168, 34, 14); ctx.fill();
    ctx.fillStyle = "#F8FAFC"; ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.moveTo(-78, -12); ctx.lineTo(54, -12); ctx.quadraticCurveTo(80, -10, 82, 2);
    ctx.lineTo(78, 12); ctx.lineTo(-78, 12); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#F59E0B"; ctx.fillRect(-76, 4, 148, 5);
    ctx.fillStyle = "#1E293B"; ctx.fillRect(36, -9, 26, 7);
    for (var wx = -64; wx <= 18; wx += 22) ctx.fillRect(wx, -8, 14, 6);
    ctx.restore();
  }

  // 镜1（1-1）：开场钩子 · 黑底左右盾构机逼近撞面 + 错位缝高亮 + 「差 36 厘米」大字 + A4 纸日常尺度锚定
  DRAW.chunnel_s2_hook = function (p, t) {
    s2ColdMapBg(p, t, 0.62);

    // 居中深色磨砂主舞台（无地图杂线穿卡，1 个绝对视觉焦点）
    var sx = 170, sy = 112, sw = 1580, sh = 740;
    kolaFrostedPanel(sx, sy, sw, sh, { mode: "dark", alpha: 0.84, blur: 12, radius: 18, accentCol: MH_COL.gold, sideBar: "top" });

    var approach = easeOutCubic(seg(p, 0.04, 0.44));
    var impact = easeOutCubic(seg(p, 0.40, 0.62));
    var cx = Math.round(W * 0.50);
    var rockY = 478;

    // 黑底海底岩层掘进槽
    ctx.save();
    ctx.fillStyle = "rgba(6,12,24,0.86)";
    ctx.beginPath(); ctx.roundRect(sx + 48, rockY - 96, sw - 96, 192, 14); ctx.fill();
    ctx.strokeStyle = "rgba(103,232,249,0.28)"; ctx.lineWidth = 1.6;
    ctx.stroke();

    // 左右已掘进光带
    var xL = lerp(sx + 190, cx - 122, approach);
    var xR = lerp(sx + sw - 190, cx + 122, approach);
    ctx.strokeStyle = "rgba(103,232,249,0.55)"; ctx.lineWidth = 10; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(sx + 80, rockY - 12); ctx.lineTo(xL, rockY - 12); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(sx + sw - 80, rockY + 12); ctx.lineTo(xR, rockY + 12); ctx.stroke();

    // 左右两台盾构机黑底逼近（故意留出清晰错位高度差，撞面瞬间高亮错位缝）
    chunnelTbm(xL, rockY - 12, 1.32, 1, t, { sealed: false });
    chunnelTbm(xR, rockY + 12, 1.32, -1, t, { sealed: true });

    // 撞面瞬间高亮错位缝 + 金色火花
    if (impact > 0.02) {
      var seamGlow = ctx.createRadialGradient(cx, rockY, 4, cx, rockY, 128 * impact);
      seamGlow.addColorStop(0, "rgba(253,224,71," + (0.92 * impact).toFixed(2) + ")");
      seamGlow.addColorStop(0.42, "rgba(245,158,11," + (0.45 * impact).toFixed(2) + ")");
      seamGlow.addColorStop(1, "rgba(245,158,11,0)");
      ctx.fillStyle = seamGlow;
      ctx.beginPath(); ctx.arc(cx, rockY, 128 * impact, 0, 7); ctx.fill();

      // 错位缝红金双标尺线
      ctx.strokeStyle = "#FF4D6D"; ctx.lineWidth = 4.5;
      ctx.beginPath(); ctx.moveTo(cx, rockY - 62); ctx.lineTo(cx, rockY + 62); ctx.stroke();
      ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 3.2;
      ctx.beginPath();
      ctx.moveTo(cx - 28, rockY - 12); ctx.lineTo(cx + 28, rockY - 12);
      ctx.moveTo(cx - 28, rockY + 12); ctx.lineTo(cx + 28, rockY + 12);
      ctx.stroke();

      s2Particles("sparks", cx - 140, rockY - 110, 280, 220, t, 26);
    }

    // 顶部大标题：差 36 厘米（手机端一眼炸出）
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "800 24px " + FONT; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("海底 40 米 · 两头各挖 30+ 公里", cx, sy + 56);

    ctx.font = "900 94px " + FONT; ctx.fillStyle = MH_COL.gold;
    ctx.fillText("差 36 厘米", cx, sy + 148);

    ctx.font = "800 28px " + FONT; ctx.fillStyle = "#F8FAFC";
    ctx.fillText("两头挖的洞，差一点就擦肩错过", cx, sy + 224);

    // 底部日常尺度锚定徽章：差 35.8 厘米 ≈ 一张 A4 纸略长（附简明 A4 纸轮廓图标）
    var pillA = ease(seg(p, 0.24, 0.48));
    if (pillA > 0.02) {
      ctx.save(); ctx.globalAlpha = pillA;
      var pw = 860, ph = 96, px = Math.round(cx - pw / 2), py = sy + sh - 134;
      ctx.fillStyle = "rgba(15,23,42,0.92)";
      ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 2.6;
      ctx.beginPath(); ctx.roundRect(px, py, pw, ph, 14); ctx.fill(); ctx.stroke();

      // A4 纸简明图标（29.7cm 对比 35.8cm）
      var ax = px + 44, ay = py + 18;
      ctx.fillStyle = "#F8FAFC";
      ctx.beginPath(); ctx.roundRect(ax, ay, 42, 58, 4); ctx.fill();
      ctx.fillStyle = "#0F172A"; ctx.font = "900 16px Consolas,monospace";
      ctx.fillText("A4", ax + 21, ay + 30);

      ctx.textAlign = "left";
      ctx.font = "900 34px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText("差 35.8 厘米  ≈  一张 A4 纸略长", ax + 68, py + 49);
      ctx.restore();
    }

    // 左右岸极简端标
    ctx.font = "800 22px " + FONT; ctx.fillStyle = "#94A3B8";
    ctx.textAlign = "left"; ctx.fillText("英国端 →", sx + 68, rockY - 64);
    ctx.textAlign = "right"; ctx.fillText("← 法国端", sx + sw - 68, rockY - 64);
    ctx.restore();

    chunnelChrome();
  };

  // 镜2（1-2）：通车 2 小时 16 分 + 几十年票价还债 · 英国→法国海峡地图推演 + 单深色磨砂卡
  DRAW.chunnel_s2_uk_to_fr = function (p, t) {
    s2ColdMapBg(p, t, 0.34);
    var pUK = mapProject(CHUNNEL_GEO.UK_PORTAL), pFR = mapProject(CHUNNEL_GEO.FR_PORTAL);
    var prog = easeOutCubic(seg(p, 0.08, 0.72));
    dsdpDrawGeoPolyline(CHUNNEL_GEO.ROUTE, prog, MH_COL.gold, 5.8);

    ctx.save();
    for (var i = 0; i < 2; i++) {
      var ph = (t * 0.5 + i * 0.5) % 1;
      ctx.globalAlpha = (1 - ph) * 0.85;
      ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 3.0;
      ctx.beginPath(); ctx.arc(pUK.x, pUK.y, 12 + ph * 46, 0, 7); ctx.stroke();
    }
    ctx.globalAlpha = 1;
    aralHaloText("英国 · 福克斯通", pUK.x - 18, pUK.y - 36, "900 24px " + FONT, "#FFFFFF", "right", "middle", 6.5, "rgba(6,13,26,0.92)");
    aralHaloText("法国 · 加来", pFR.x + 18, pFR.y + 36, "900 24px " + FONT, "#FFFFFF", "left", "middle", 6.5, "rgba(6,13,26,0.92)");
    ctx.restore();

    var tx = lerp(pUK.x, pFR.x, prog), ty = lerp(pUK.y, pFR.y, prog);
    var ang = Math.atan2(pFR.y - pUK.y, pFR.x - pUK.x);
    chunnelTrain(tx, ty, 0.82, ang);

    chunnelFocusCard(1140, 124, 680, 186, {
      kicker: "伦敦 → 巴黎 直达",
      title: "只要 2 小时 16 分",
      sub: "代价：车票要还几十年超支的钱",
      accent: MH_COL.gold,
      alpha: ease(seg(p, 0.08, 0.24))
    });
    chunnelChrome();
  };

  // 镜3（2-1）：1802 法国工程师马车隧道 + 人工岛换马
  DRAW.chunnel_s2_1802_dream = function (p, t) {
    s2ColdMapBg(p, t, 0.36);
    var pMid = mapProject([1.50, 51.01]);
    var prog = easeOutCubic(seg(p, 0.08, 0.72));
    dsdpDrawGeoPolyline(CHUNNEL_GEO.ROUTE, prog, MH_COL.cyan, 4.6, [12, 9]);

    var ia = ease(seg(p, 0.24, 0.52));
    if (ia > 0.02) {
      ctx.save(); ctx.globalAlpha = ia; ctx.translate(pMid.x, pMid.y);
      ctx.fillStyle = "rgba(6,13,26,0.75)";
      ctx.beginPath(); ctx.ellipse(0, 0, 74, 38, 0, 0, 7); ctx.fill();
      ctx.fillStyle = "#94A3B8"; ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 2.6;
      ctx.beginPath(); ctx.ellipse(0, 0, 64, 30, 0, 0, 7); ctx.fill(); ctx.stroke();
      ctx.fillStyle = "#334155"; ctx.fillRect(-20, -28, 14, 28); ctx.fillRect(6, -32, 14, 32);
      ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 2.0; ctx.strokeRect(-20, -28, 14, 28); ctx.strokeRect(6, -32, 14, 32);
      aralHaloText("设想：海峡人工换马岛", 0, 54, "900 22px " + FONT, "#FFFFFF", "center", "middle", 6.5, "rgba(6,13,26,0.92)");
      ctx.restore();
    }

    chunnelFocusCard(1140, 124, 680, 186, {
      kicker: "1802 · 最初设想",
      title: "油灯照明 · 马车过海",
      sub: "法国工程师提出 · 中间造岛换马",
      accent: MH_COL.cyan,
      alpha: ease(seg(p, 0.08, 0.24))
    });
    chunnelChrome();
  };

  // 镜4（2-2）：英国怕隧道变入侵通道，一等一百多年
  DRAW.chunnel_s2_security_block = function (p, t) {
    s2ColdMapBg(p, t, 0.40);
    var pMid = mapProject([1.48, 51.01]);
    dsdpDrawGeoPolyline([CHUNNEL_GEO.UK_PORTAL, [1.45, 51.018]], 1.0, MH_COL.cyan, 4.4, [10, 8]);
    dsdpDrawGeoPolyline([[1.51, 51.002], CHUNNEL_GEO.FR_PORTAL], 1.0, MH_COL.cyan, 4.4, [10, 8]);

    var ba = easeOutCubic(seg(p, 0.10, 0.50));
    ctx.save(); ctx.globalAlpha = ba;
    ctx.strokeStyle = "rgba(6,13,26,0.82)"; ctx.lineWidth = 12.0;
    ctx.beginPath(); ctx.moveTo(pMid.x - 46, pMid.y - 180); ctx.lineTo(pMid.x + 46, pMid.y + 180); ctx.stroke();
    ctx.strokeStyle = "#FF4D6D"; ctx.lineWidth = 6.0; ctx.stroke();
    ctx.strokeStyle = "rgba(6,13,26,0.85)"; ctx.lineWidth = 10.0;
    ctx.beginPath(); ctx.moveTo(pMid.x - 30, pMid.y - 30); ctx.lineTo(pMid.x + 30, pMid.y + 30);
    ctx.moveTo(pMid.x + 30, pMid.y - 30); ctx.lineTo(pMid.x - 30, pMid.y + 30); ctx.stroke();
    ctx.strokeStyle = "#FF4D6D"; ctx.lineWidth = 5.0; ctx.stroke();
    ctx.restore();

    chunnelFocusCard(1140, 124, 680, 186, {
      kicker: "缺的是信任",
      title: "英国怕变入侵通道",
      sub: "方案反复叫停 · 一等一百多年",
      accent: MH_COL.red,
      heatGlow: 0.35,
      alpha: ease(seg(p, 0.10, 0.26))
    });
    chunnelChrome();
  };

  // 镜5（2-3）：白垩泥灰岩 · “生死窄缝”（顶部深蓝海峡海水动画 + 上方透水易塌 / 中间极窄绿带 / 下方硬岩卡死）
  DRAW.chunnel_s2_chalk_marl = function (p, t) {
    s2ColdMapBg(p, t, 0.52);

    var sx = 140, sy = 108, sw = 1640, sh = 748;
    kolaFrostedPanel(sx, sy, sw, sh, { mode: "dark", alpha: 0.84, blur: 12, radius: 18, accentCol: "#34D399", sideBar: "top" });

    var ix = sx + 44, iw = sw - 88;
    var ySea = sy + 96, hSea = 128;
    var yTopHaz = ySea + hSea, hTopHaz = 154;
    var ySafe = yTopHaz + hTopHaz, hSafe = 114;
    var yBotHaz = ySafe + hSafe, hBotHaz = 168;
    var prog = easeOutCubic(seg(p, 0.08, 0.84));

    ctx.save();
    // 顶部大标题（单一核心焦点）
    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 42px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("海底生死窄缝", ix, sy + 52);
    ctx.textAlign = "right";
    ctx.font = "900 28px " + FONT; ctx.fillStyle = "#FF7A90";
    ctx.fillText("偏一点就进水 · 唯一安全走廊仅 20–30 米", ix + iw, sy + 52);

    // 1. 顶部深蓝海峡海水动画层
    var seaG = ctx.createLinearGradient(0, ySea, 0, ySea + hSea);
    seaG.addColorStop(0, "rgba(2,132,199,0.72)");
    seaG.addColorStop(1, "rgba(12,74,110,0.92)");
    ctx.fillStyle = seaG;
    ctx.beginPath(); ctx.roundRect(ix, ySea, iw, hSea, [12, 12, 0, 0]); ctx.fill();
    s2Particles("currents", ix, ySea, iw, hSea, t, 22);
    // 顶部水波动态曲线
    ctx.strokeStyle = "rgba(125,211,252,0.80)"; ctx.lineWidth = 3.0;
    ctx.beginPath();
    for (var wx = ix; wx <= ix + iw; wx += 20) {
      var wy = ySea + 26 + Math.sin(wx * 0.025 + t * 3.2) * 7;
      if (wx === ix) ctx.moveTo(wx, wy); else ctx.lineTo(wx, wy);
    }
    ctx.stroke();
    ctx.textAlign = "center"; ctx.font = "900 28px " + FONT; ctx.fillStyle = "#E0F2FE";
    ctx.fillText("▼  深蓝海峡海水高压下压  ▼", W / 2, ySea + hSea * 0.62);

    // 2. 上方危险层：透水易塌（红警示 + 裂隙渗水动画）
    ctx.fillStyle = "rgba(153,27,27,0.42)";
    ctx.fillRect(ix, yTopHaz, iw, hTopHaz);
    for (var i = 0; i < 9; i++) {
      var lx = ix + 110 + i * 168;
      var dropY = lerp(yTopHaz + 12, ySafe - 10, (t * 0.85 + i * 0.17) % 1);
      ctx.strokeStyle = "rgba(255,122,144,0.65)"; ctx.lineWidth = 2.4;
      ctx.beginPath(); ctx.moveTo(lx, yTopHaz); ctx.lineTo(lx + 10, yTopHaz + 65); ctx.lineTo(lx - 6, ySafe - 4); ctx.stroke();
      ctx.fillStyle = "#38BDF8"; ctx.beginPath(); ctx.arc(lx, dropY, 5.2, 0, 7); ctx.fill();
    }
    ctx.textAlign = "left";
    ctx.font = "900 34px " + FONT; ctx.fillStyle = "#FCA5A5";
    ctx.fillText("▲ 上方：透水易塌", ix + 34, yTopHaz + hTopHaz * 0.50);
    ctx.textAlign = "right";
    ctx.font = "800 24px " + FONT; ctx.fillStyle = "#FECACA";
    ctx.fillText("岩层破碎 · 往上挖立刻漏水", ix + iw - 34, yTopHaz + hTopHaz * 0.50);

    // 3. 中间极窄绿色安全走廊（白垩泥灰岩）
    var safeG = ctx.createLinearGradient(0, ySafe, 0, ySafe + hSafe);
    safeG.addColorStop(0, "rgba(16,185,129,0.48)");
    safeG.addColorStop(0.5, "rgba(5,150,105,0.62)");
    safeG.addColorStop(1, "rgba(16,185,129,0.48)");
    ctx.fillStyle = safeG;
    ctx.fillRect(ix, ySafe, iw, hSafe);
    ctx.strokeStyle = "#34D399"; ctx.lineWidth = 3.6;
    ctx.beginPath();
    ctx.moveTo(ix, ySafe); ctx.lineTo(ix + iw, ySafe);
    ctx.moveTo(ix, ySafe + hSafe); ctx.lineTo(ix + iw, ySafe + hSafe);
    ctx.stroke();

    // 盾构机在极窄绿色安全走廊里推进（右侧留足净空，绝不压盖「安全走廊」大字）
    var tx = lerp(ix + 160, ix + iw - 560, prog);
    var ty = ySafe + hSafe * 0.5;
    ctx.strokeStyle = "#A7F3D0"; ctx.lineWidth = 8.0; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(ix + 40, ty); ctx.lineTo(tx, ty); ctx.stroke();
    chunnelTbm(tx, ty, 0.92, 1, t, { sealed: false });

    ctx.textAlign = "right";
    ctx.font = "900 32px " + FONT; ctx.fillStyle = "#ECFDF5";
    ctx.fillText("安全走廊 · 能切能站不漏水", ix + iw - 34, ty);

    // 4. 下方危险层：硬岩卡死 / 下层失稳
    ctx.fillStyle = "rgba(146,64,14,0.40)";
    ctx.beginPath(); ctx.roundRect(ix, yBotHaz, iw, hBotHaz, [0, 0, 12, 12]); ctx.fill();
    ctx.textAlign = "left";
    ctx.font = "900 34px " + FONT; ctx.fillStyle = "#FDE047";
    ctx.fillText("▼ 下方：硬岩卡死 / 岩层变弱", ix + 34, yBotHaz + hBotHaz * 0.50);
    ctx.textAlign = "right";
    ctx.font = "800 24px " + FONT; ctx.fillStyle = "#FEF08A";
    ctx.fillText("往下偏就挖不动或塌软", ix + iw - 34, yBotHaz + hBotHaz * 0.50);

    ctx.restore();
    chunnelChrome();
  };

  // 镜6（3-1 · 00:49-01:04）：白垩泥灰岩高对比三步卡 + 窄带走钢丝（砍掉学术词堆砌）
  DRAW.chunnel_s2_tightrope = function (p, t) {
    s2ColdMapBg(p, t, 0.50);

    // 顶部居中深色磨砂主标题横幅
    var topW = 1120, topX = Math.round((W - topW) / 2), topY = 104;
    kolaFrostedPanel(topX, topY, topW, 82, { mode: "dark", alpha: 0.80, blur: 10, radius: 14, accentCol: "#34D399", sideBar: "top" });
    ctx.save();
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "900 38px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("生死窄缝：为什么只能从这里穿？", W / 2, topY + 42);
    ctx.restore();

    // 三列高对比深色磨砂步骤卡（严格水平居中）
    var cards = [
      { step: "✕ 往上偏", title: "透水易塌", sub: "海水倒灌 · 风险致命", col: MH_COL.red, heat: 0.35, a: ease(seg(p, 0.06, 0.24)) },
      { step: "✕ 往下偏", title: "硬岩卡死", sub: "挖不动或软层失稳", col: MH_COL.gold, heat: 0.12, a: ease(seg(p, 0.18, 0.36)) },
      { step: "✓ 中间绿带", title: "唯一活路", sub: "能切 · 能站 · 少漏水", col: "#34D399", heat: 0, a: ease(seg(p, 0.32, 0.52)), hi: true }
    ];
    var cw = 492, ch = 264, gap = 34;
    var totalW = cw * 3 + gap * 2;
    var startX = Math.round((W - totalW) / 2), cy = 228;

    cards.forEach(function (c, idx) {
      if (c.a <= 0.02) return;
      var cx = startX + idx * (cw + gap);
      ctx.save(); ctx.globalAlpha = c.a;
      kolaFrostedPanel(cx, cy, cw, ch, {
        mode: "dark", alpha: c.hi ? 0.86 : 0.78, blur: 10, radius: 16,
        accentCol: c.col, sideBar: "top", heatGlow: c.heat
      });
      if (c.hi) {
        ctx.strokeStyle = "#34D399"; ctx.lineWidth = 3.2;
        ctx.beginPath(); ctx.roundRect(cx + 1.5, cy + 1.5, cw - 3, ch - 3, 16); ctx.stroke();
      }
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.font = "900 24px " + FONT; ctx.fillStyle = c.col;
      ctx.fillText(c.step, cx + cw / 2, cy + 54);
      ctx.font = "900 50px " + FONT; ctx.fillStyle = "#FFFFFF";
      ctx.fillText(c.title, cx + cw / 2, cy + 136);
      ctx.font = "700 24px " + FONT; ctx.fillStyle = "#CBD5E1";
      ctx.fillText(c.sub, cx + cw / 2, cy + 206);
      ctx.restore();
    });

    // 底部深蓝海水压顶 + 极窄绿色走廊实时走钢丝动画
    var bx = startX, by = 532, bw = totalW, bh = 310;
    kolaFrostedPanel(bx, by, bw, bh, { mode: "dark", alpha: 0.82, blur: 10, radius: 16, accentCol: "#38BDF8", sideBar: "left" });
    var ix = bx + 32, iw = bw - 64;
    ctx.save();
    // 深蓝海水条
    ctx.fillStyle = "rgba(2,132,199,0.68)";
    ctx.beginPath(); ctx.roundRect(ix, by + 22, iw, 68, 8); ctx.fill();
    s2Particles("currents", ix, by + 22, iw, 68, t, 18);
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "800 22px " + FONT; ctx.fillStyle = "#E0F2FE";
    ctx.fillText("深蓝海峡海水压顶 · 偏一点就进水", W / 2, by + 56);

    // 极窄绿色安全走廊
    var gY = by + 132, gH = 92;
    ctx.fillStyle = "rgba(16,185,129,0.42)";
    ctx.fillRect(ix, gY, iw, gH);
    ctx.strokeStyle = "#34D399"; ctx.lineWidth = 3.0;
    ctx.beginPath(); ctx.moveTo(ix, gY); ctx.lineTo(ix + iw, gY); ctx.moveTo(ix, gY + gH); ctx.lineTo(ix + iw, gY + gH); ctx.stroke();

    var prog = easeOutCubic(seg(p, 0.08, 0.88));
    var tx = lerp(ix + 120, ix + iw - 140, prog);
    var ty = gY + gH / 2 + Math.sin(t * 2.2) * 4;
    ctx.strokeStyle = "#A7F3D0"; ctx.lineWidth = 7.0; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(ix + 24, gY + gH / 2); ctx.lineTo(tx, ty); ctx.stroke();
    chunnelTbm(tx, ty, 0.84, 1, t, { sealed: false });

    ctx.font = "800 22px " + FONT; ctx.fillStyle = "#FDE047";
    ctx.fillText("盾构机贴着 20–30 米窄带一路走钢丝", W / 2, by + 266);
    ctx.restore();

    chunnelChrome();
  };

  // 镜7（3-2）：1988 两端开工，11 台盾构机下海（英 6 法 5 · 沿隧道斜线切线对齐相向推进）
  DRAW.chunnel_s2_tbm_1988 = function (p, t) {
    s2ColdMapBg(p, t, 0.36);
    var pUK = mapProject(CHUNNEL_GEO.UK_PORTAL), pFR = mapProject(CHUNNEL_GEO.FR_PORTAL);
    var prog = easeOutCubic(seg(p, 0.08, 0.80));
    var ang = Math.atan2(pFR.y - pUK.y, pFR.x - pUK.x);
    var nx = -Math.sin(ang), ny = Math.cos(ang);

    var uEnd = { x: lerp(pUK.x, pFR.x, 0.36 * prog), y: lerp(pUK.y, pFR.y, 0.36 * prog) };
    var fEnd = { x: lerp(pFR.x, pUK.x, 0.30 * prog), y: lerp(pFR.y, pUK.y, 0.30 * prog) };
    ctx.save(); ctx.lineCap = "round";
    for (var j = -1; j <= 1; j++) {
      var off = j * 48;
      var lw = j === 0 ? 5.2 : 3.2;
      [[pUK, uEnd], [pFR, fEnd]].forEach(function (pair) {
        var x0 = pair[0].x + nx * off, y0 = pair[0].y + ny * off;
        var x1 = pair[1].x + nx * off, y1 = pair[1].y + ny * off;
        ctx.strokeStyle = "rgba(6,13,26,0.72)"; ctx.lineWidth = lw + 4.4;
        ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x1, y1); ctx.stroke();
        ctx.strokeStyle = j === 0 ? MH_COL.cyan : "rgba(103,232,249,0.72)"; ctx.lineWidth = lw; ctx.stroke();
      });
    }
    ctx.restore();

    for (var i = -1; i <= 1; i++) {
      var off2 = i * 48;
      chunnelTbm(uEnd.x + nx * off2, uEnd.y + ny * off2, 0.58, 1, t, { sealed: false, angle: ang });
      chunnelTbm(fEnd.x + nx * off2, fEnd.y + ny * off2, 0.54, -1, t, { sealed: true, angle: ang });
    }

    chunnelFocusCard(1140, 124, 680, 186, {
      kicker: "1988 · 两端同时开工",
      title: "11 台盾构机下海",
      sub: "英国 6 台 · 法国 5 台 相向对挖",
      accent: MH_COL.cyan,
      alpha: ease(seg(p, 0.08, 0.24))
    });
    chunnelChrome();
  };

  // 镜8（3-3 · 01:11-01:29）：服务隧道段 · “救命通道”（红线警示主洞起火 + 中间小洞高对比步骤卡）
  DRAW.chunnel_s2_three_tunnels = function (p, t) {
    s2ColdMapBg(p, t, 0.52);

    var sx = 140, sy = 104, sw = 1640, sh = 758;
    kolaFrostedPanel(sx, sy, sw, sh, { mode: "dark", alpha: 0.84, blur: 12, radius: 18, accentCol: MH_COL.gold, sideBar: "top" });

    var cx = Math.round(W / 2);
    var firePulse = 0.55 + 0.45 * Math.sin(t * 7.5);
    var evacProg = (t * 0.65) % 1;

    ctx.save();
    // 顶部唯一核心标题
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "900 44px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("三条平行隧道：中间小洞是救命通道", cx, sy + 54);

    // 上半区：三洞横断面 + 主洞起火红线警示 + 逃生箭头指向中间小洞
    var dY = sy + 266;
    var leftX = cx - 410, midX = cx, rightX = cx + 410;
    var bigR = 112, midR = 76;

    // 逃生联络横通道（左主洞 → 中间救命小洞）
    ctx.fillStyle = "rgba(16,185,129,0.28)";
    ctx.fillRect(leftX + bigR - 14, dY - 24, (midX - midR) - (leftX + bigR) + 28, 48);
    ctx.strokeStyle = "#34D399"; ctx.lineWidth = 3.2;
    ctx.beginPath();
    ctx.moveTo(leftX + bigR - 8, dY - 24); ctx.lineTo(midX - midR + 8, dY - 24);
    ctx.moveTo(leftX + bigR - 8, dY + 24); ctx.lineTo(midX - midR + 8, dY + 24);
    ctx.stroke();

    // 右侧普通联络通道
    ctx.fillStyle = "rgba(103,232,249,0.16)";
    ctx.fillRect(midX + midR - 10, dY - 20, (rightX - bigR) - (midX + midR) + 20, 40);

    // 动态绿色逃生箭头（从起火主洞跑向中间小洞）
    for (var k = 0; k < 3; k++) {
      var ap = (evacProg + k * 0.33) % 1;
      var ax = lerp(leftX + bigR + 14, midX - midR - 14, ap);
      ctx.globalAlpha = Math.sin(ap * Math.PI);
      ctx.fillStyle = "#34D399";
      ctx.beginPath(); ctx.moveTo(ax + 14, dY); ctx.lineTo(ax - 8, dY - 13); ctx.lineTo(ax - 8, dY + 13); ctx.closePath(); ctx.fill();
    }
    ctx.globalAlpha = 1;

    // 左主洞：模拟主洞起火（脉冲红线警示 + 火焰感光晕）
    var fg = ctx.createRadialGradient(leftX, dY, 16, leftX, dY, bigR + 42);
    fg.addColorStop(0, "rgba(239,68,68," + (0.62 * firePulse).toFixed(2) + ")");
    fg.addColorStop(0.65, "rgba(220,38,38," + (0.28 * firePulse).toFixed(2) + ")");
    fg.addColorStop(1, "rgba(220,38,38,0)");
    ctx.fillStyle = fg; ctx.beginPath(); ctx.arc(leftX, dY, bigR + 42, 0, 7); ctx.fill();

    ctx.fillStyle = "rgba(45,12,18,0.92)";
    ctx.strokeStyle = "#FF4D6D"; ctx.lineWidth = 6.0;
    ctx.beginPath(); ctx.arc(leftX, dY, bigR, 0, 7); ctx.fill(); ctx.stroke();
    ctx.font = "900 34px " + FONT; ctx.fillStyle = "#FF7A90";
    ctx.fillText("主洞起火", leftX, dY - 12);
    ctx.font = "800 20px " + FONT; ctx.fillStyle = "#FECACA";
    ctx.fillText("海底不能开窗通风", leftX, dY + 28);

    // 中间小洞：高亮救命通道（暖金+翠绿双环）
    var mg = ctx.createRadialGradient(midX, dY, 10, midX, dY, midR + 46);
    mg.addColorStop(0, "rgba(52,211,153,0.45)"); mg.addColorStop(1, "rgba(52,211,153,0)");
    ctx.fillStyle = mg; ctx.beginPath(); ctx.arc(midX, dY, midR + 46, 0, 7); ctx.fill();

    ctx.fillStyle = "rgba(6,44,36,0.94)";
    ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 6.2;
    ctx.beginPath(); ctx.arc(midX, dY, midR, 0, 7); ctx.fill(); ctx.stroke();
    ctx.font = "900 30px " + FONT; ctx.fillStyle = MH_COL.gold;
    ctx.fillText("救命小洞", midX, dY - 10);
    ctx.font = "800 18px " + FONT; ctx.fillStyle = "#A7F3D0";
    ctx.fillText("服务隧道", midX, dY + 22);

    // 右主洞：正常火车主洞
    ctx.fillStyle = "rgba(12,24,42,0.92)";
    ctx.strokeStyle = MH_COL.cyan; ctx.lineWidth = 4.6;
    ctx.beginPath(); ctx.arc(rightX, dY, bigR, 0, 7); ctx.fill(); ctx.stroke();
    ctx.font = "900 30px " + FONT; ctx.fillStyle = "#E0F2FE";
    ctx.fillText("主洞 · 走火车", rightX, dY);

    // 逃生方向强标注
    ctx.font = "900 24px " + FONT; ctx.fillStyle = "#34D399";
    ctx.fillText("真起火时往这跑 →", Math.round((leftX + midX) / 2), dY - 52);

    // 下半区：高对比两步步骤卡（先探路 → 真起火时往这跑）
    var cardY = sy + 466, cardH = 236, cardW = 720, gap = 64;
    var c1x = cx - cardW - gap / 2, c2x = cx + gap / 2;

    kolaFrostedPanel(c1x, cardY, cardW, cardH, { mode: "dark", alpha: 0.80, blur: 8, radius: 14, accentCol: MH_COL.cyan, sideBar: "left" });
    ctx.textAlign = "left";
    ctx.font = "900 24px " + FONT; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("STEP 01 · 开工先挖", c1x + 36, cardY + 52);
    ctx.font = "900 44px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("先探路", c1x + 36, cardY + 122);
    ctx.font = "700 24px " + FONT; ctx.fillStyle = "#CBD5E1";
    ctx.fillText("走在两边主洞前面 · 先探地质和渗水", c1x + 36, cardY + 186);

    kolaFrostedPanel(c2x, cardY, cardW, cardH, { mode: "dark", alpha: 0.86, blur: 8, radius: 14, accentCol: MH_COL.gold, sideBar: "left", heatGlow: 0.14 });
    ctx.font = "900 24px " + FONT; ctx.fillStyle = MH_COL.gold;
    ctx.fillText("STEP 02 · 通车保命", c2x + 36, cardY + 52);
    ctx.font = "900 44px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("真起火时往这跑", c2x + 36, cardY + 122);
    ctx.font = "700 24px " + FONT; ctx.fillStyle = "#A7F3D0";
    ctx.fillText("独立加压新风 · 逃生 + 救援安全冗余", c2x + 36, cardY + 186);

    ctx.restore();
    chunnelChrome();
  };

  // 镜9（4-1）：两岸地层状态对比（法密封加压 vs 英敞开掘进）
  DRAW.chunnel_s2_two_methods = function (p, t) {
    s2ColdMapBg(p, t, 0.44);

    // 顶部居中标题横幅
    var topW = 920, topX = Math.round((W - topW) / 2), topY = 104;
    kolaFrostedPanel(topX, topY, topW, 82, { mode: "dark", alpha: 0.80, blur: 10, radius: 14, accentCol: MH_COL.cyan, sideBar: "top" });
    ctx.save();
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "900 38px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("同一条隧道 · 两端打法完全不同", W / 2, topY + 42);
    ctx.restore();

    // 左右对称深色磨砂对比卡（零杂线穿卡）
    var cw = 720, ch = 530, gap = 68;
    var lx = Math.round(W / 2 - cw - gap / 2), rx = Math.round(W / 2 + gap / 2), cy = 232;

    kolaFrostedPanel(lx, cy, cw, ch, { mode: "dark", alpha: 0.80, blur: 10, radius: 16, accentCol: MH_COL.gold, sideBar: "top" });
    kolaFrostedPanel(rx, cy, cw, ch, { mode: "dark", alpha: 0.80, blur: 10, radius: 16, accentCol: MH_COL.cyan, sideBar: "top" });

    ctx.save();
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    // 英国侧
    ctx.font = "900 26px " + FONT; ctx.fillStyle = MH_COL.gold;
    ctx.fillText("英国侧 · 地层较稳", lx + cw / 2, cy + 56);
    ctx.font = "900 54px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("敞开掘进", lx + cw / 2, cy + 132);
    chunnelTbm(lx + cw / 2, cy + 298, 1.38, 1, t, { sealed: false });
    ctx.font = "700 26px " + FONT; ctx.fillStyle = "#CBD5E1";
    ctx.fillText("少水好挖 · 推进更快", lx + cw / 2, cy + 452);

    // 法国侧
    ctx.font = "900 26px " + FONT; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("法国侧 · 破碎多水", rx + cw / 2, cy + 56);
    ctx.font = "900 54px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("密封加压", rx + cw / 2, cy + 132);
    s2Particles("bubbles", rx + 60, cy + 190, cw - 120, 210, t, 20);
    chunnelTbm(rx + cw / 2, cy + 298, 1.38, -1, t, { sealed: true });
    ctx.font = "700 26px " + FONT; ctx.fillStyle = "#CBD5E1";
    ctx.fillText("抗住高压海水 · 步步紧盯进度", rx + cw / 2, cy + 452);
    ctx.restore();

    chunnelChrome();
  };

  // 镜10（5-4）：服务隧道全长 50.45km / 37.9km 海底（盾构机沿曲线切线角实时贴合推进）
  DRAW.chunnel_s2_service_379 = function (p, t) {
    s2ColdMapBg(p, t, 0.34);
    var pts = CHUNNEL_GEO.ROUTE.map(function (ll) { return mapProject(ll); });
    var prog = easeOutCubic(seg(p, 0.08, 0.84));
    var totalSeg = pts.length - 1, exact = prog * totalSeg, full = Math.floor(exact), frac = exact - full;
    var tx = full < totalSeg ? lerp(pts[full].x, pts[full + 1].x, frac) : pts[totalSeg].x;
    var ty = full < totalSeg ? lerp(pts[full].y, pts[full + 1].y, frac) : pts[totalSeg].y;
    var pNext = pts[Math.min(full + 1, totalSeg)], pPrev = pts[Math.max(full < totalSeg ? full : totalSeg - 1, 0)];
    var ang = Math.atan2(pNext.y - pPrev.y, pNext.x - pPrev.x);

    dsdpDrawGeoPolyline(CHUNNEL_GEO.ROUTE, prog, MH_COL.cyan, 6.0);
    chunnelTbm(tx, ty, 0.86, 1, t, { sealed: false, angle: ang });

    chunnelFocusCard(1120, 124, 700, 194, {
      kicker: "平均海床下 40 米",
      title: "37.9 公里在海底",
      sub: "全长 50.45 公里 · 世界最长海底段",
      accent: MH_COL.cyan,
      alpha: ease(seg(p, 0.08, 0.24))
    });
    chunnelChrome();
  };

  // 镜11（5-5）：两岸卫星钉位置 + 激光陀螺仪纠偏（盾构机与激光束沿海峡隧道真实切线角微调归零）
  DRAW.chunnel_s2_laser_gyro = function (p, t) {
    s2ColdMapBg(p, t, 0.44);
    var pUK = mapProject(CHUNNEL_GEO.UK_PORTAL), pFR = mapProject(CHUNNEL_GEO.FR_PORTAL);
    var baseAng = Math.atan2(pFR.y - pUK.y, pFR.x - pUK.x);
    var cx = Math.round(W * 0.44), cy = 536;
    var a1 = ease(seg(p, 0.06, 0.32));

    ctx.save(); ctx.globalAlpha = a1;
    [[340, 150], [1010, 150]].forEach(function (sat) {
      ctx.strokeStyle = "rgba(6,13,26,0.75)"; ctx.lineWidth = 5.0; ctx.setLineDash([8, 6]);
      ctx.beginPath(); ctx.moveTo(sat[0], sat[1]); ctx.lineTo(cx, cy); ctx.stroke();
      ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 2.4; ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = "#0F172A"; ctx.beginPath(); ctx.arc(sat[0], sat[1], 16, 0, 7); ctx.fill();
      ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 2.6; ctx.stroke();
    });
    aralHaloText("两岸卫星先钉死位置", 675, 150, "900 24px " + FONT, MH_COL.gold, "center", "middle", 6.5, "rgba(6,13,26,0.92)");

    var devAng = Math.sin(t * 2.2) * (1 - ease(seg(p, 0.30, 0.85))) * 0.075;
    var beamAng = baseAng + devAng;
    var bx0 = cx + Math.cos(beamAng) * 95, by0 = cy + Math.sin(beamAng) * 95;
    var bx1 = cx + Math.cos(beamAng) * 430, by1 = cy + Math.sin(beamAng) * 430;
    ctx.strokeStyle = "rgba(6,13,26,0.75)"; ctx.lineWidth = 7.0;
    ctx.beginPath(); ctx.moveTo(bx0, by0); ctx.lineTo(bx1, by1); ctx.stroke();
    ctx.strokeStyle = "#FF4D6D"; ctx.lineWidth = 3.2; ctx.stroke();

    ctx.strokeStyle = MH_COL.cyan; ctx.lineWidth = 2.8;
    ctx.beginPath(); ctx.arc(cx, cy, 128, 0, 7); ctx.stroke();
    ctx.restore();

    chunnelTbm(cx, cy, 1.32, 1, t, { sealed: false, angle: baseAng + devAng * 0.6 });

    chunnelFocusCard(1140, 124, 680, 186, {
      kicker: "海底没有路标",
      title: "激光 + 陀螺仪纠偏",
      sub: "卫星钉基准 · 才对得这么准",
      accent: MH_COL.cyan,
      alpha: ease(seg(p, 0.08, 0.24))
    });
    chunnelChrome();
  };

  // 镜12（5-1）：1990.10 探孔穿通 · 横差 358 毫米 · 竖差 58 毫米
  DRAW.chunnel_s2_probe_358mm = function (p, t) {
    s2ColdMapBg(p, t, 0.56);

    var sx = 170, sy = 112, sw = 1580, sh = 736;
    kolaFrostedPanel(sx, sy, sw, sh, { mode: "dark", alpha: 0.84, blur: 12, radius: 18, accentCol: MH_COL.gold, sideBar: "top" });

    var cx = Math.round(W * 0.50), cy = 534;
    var probeP = easeOutCubic(seg(p, 0.08, 0.64));
    var xL = cx - 290, xR = cx + 290;

    chunnelTbm(xL, cy - 8, 1.24, 1, t * 0.4, { sealed: false });
    chunnelTbm(xR, cy + 8, 1.24, -1, t * 0.4, { sealed: true });

    ctx.save();
    var xTip = lerp(xL + 96, xR - 96, probeP);
    ctx.strokeStyle = "rgba(253,224,71,0.35)"; ctx.lineWidth = 14; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(xL + 96, cy - 2); ctx.lineTo(xTip, cy + 2); ctx.stroke();
    ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 5.0; ctx.stroke();

    if (probeP > 0.85) {
      var rp = easeOutCubic(seg(p, 0.58, 0.90));
      ctx.globalAlpha = 1 - rp * 0.55;
      ctx.strokeStyle = MH_COL.gold; ctx.lineWidth = 4.0;
      ctx.beginPath(); ctx.arc(cx, cy, 22 + rp * 54, 0, 7); ctx.stroke();
      ctx.globalAlpha = 1;
      s2Particles("sparks", cx - 120, cy - 100, 240, 200, t, 20);
    }

    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "800 24px " + FONT; ctx.fillStyle = MH_COL.cyan;
    ctx.fillText("1990 年 10 月 · 探孔率先穿通", cx, sy + 56);

    ctx.font = "900 76px " + FONT; ctx.fillStyle = MH_COL.gold;
    ctx.fillText("横差 358 毫米 · 竖差 58 毫米", cx, sy + 154);

    ctx.font = "700 28px " + FONT; ctx.fillStyle = "#E2E8F0";
    ctx.fillText("海底盲掘三十多公里 · 几乎丝毫不差", cx, sy + 236);
    ctx.restore();

    chunnelChrome();
  };

  // 镜13（5-2）：1990.12.1 破壁握手 · 117.0-119.5s 骤停静默后从冷蓝深海切最强暖金贯通光！
  DRAW.chunnel_s2_breakthrough = function (p, t) {
    // 117.47s–122.27s（4.80s）：119.5s 约在 p=0.42 处！前半冷蓝蓄力，破壁瞬间爆发最强暖金光！
    var burst = easeOutCubic(seg(p, 0.34, 0.64));
    s2ColdMapBg(p, t, lerp(0.64, 0.24, burst));

    // 暖金贯通光全屏破壁对比（从冷蓝深海切暖金贯通光）
    if (burst > 0.01) {
      ctx.save();
      var cxG = Math.round(W * 0.50), cyG = 468;
      var bigGlow = ctx.createRadialGradient(cxG, cyG, 18, cxG, cyG, lerp(160, 1180, burst));
      bigGlow.addColorStop(0, "rgba(255,251,235," + (0.95 * burst).toFixed(2) + ")");
      bigGlow.addColorStop(0.24, "rgba(253,224,71," + (0.72 * burst).toFixed(2) + ")");
      bigGlow.addColorStop(0.58, "rgba(245,158,11," + (0.36 * burst).toFixed(2) + ")");
      bigGlow.addColorStop(1, "rgba(180,83,9,0)");
      ctx.fillStyle = bigGlow;
      ctx.fillRect(0, 0, W, H);
      ctx.restore();
    }

    // 隧道线路从冷青瞬间点亮为耀眼暖金
    if (burst < 0.95) {
      ctx.save(); ctx.globalAlpha = 1 - burst;
      dsdpDrawGeoPolyline(CHUNNEL_GEO.ROUTE, 1.0, MH_COL.cyan, 5.4);
      ctx.restore();
    }
    if (burst > 0.05) {
      ctx.save(); ctx.globalAlpha = burst;
      dsdpDrawGeoPolyline(CHUNNEL_GEO.ROUTE, 1.0, MH_COL.gold, 7.2);
      ctx.restore();
    }

    // 中央破壁隧道环 + 光束交汇握手节点
    var cx = Math.round(W * 0.50), cy = 446;
    ctx.save();
    ctx.fillStyle = "rgba(10,18,32,0.86)";
    ctx.beginPath(); ctx.arc(cx, cy, 178, 0, 7); ctx.fill();
    ctx.strokeStyle = burst > 0.3 ? MH_COL.gold : MH_COL.cyan;
    ctx.lineWidth = 6.5; ctx.stroke();

    ctx.strokeStyle = "#CBD5E1"; ctx.lineWidth = 6;
    ctx.beginPath(); ctx.arc(cx, cy, 136, 0, 7); ctx.stroke();

    var openR = lerp(14, 118, burst);
    var bg = ctx.createRadialGradient(cx, cy, 6, cx, cy, openR);
    bg.addColorStop(0, "#FFFFFF");
    bg.addColorStop(0.45, burst > 0.2 ? "rgba(253,224,71,0.92)" : "rgba(103,232,249,0.55)");
    bg.addColorStop(1, "rgba(245,158,11,0)");
    ctx.fillStyle = bg; ctx.beginPath(); ctx.arc(cx, cy, openR, 0, 7); ctx.fill();

    // 英法两侧隧道轴线穿透交汇
    ctx.strokeStyle = burst > 0.2 ? "#FEF08A" : MH_COL.cyan;
    ctx.lineWidth = 6.0; ctx.lineCap = "round";
    ctx.beginPath();
    ctx.moveTo(cx - 126, cy); ctx.lineTo(cx - lerp(28, 8, burst), cy);
    ctx.moveTo(cx + lerp(28, 8, burst), cy); ctx.lineTo(cx + 126, cy);
    ctx.stroke();

    ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(cx, cy, lerp(6, 16, burst), 0, 7); ctx.fill();
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "900 34px " + FONT; ctx.fillStyle = MH_COL.gold;
    ctx.fillText("英", cx - 84, cy - 42);
    ctx.fillText("法", cx + 84, cy - 42);
    ctx.restore();

    if (burst > 0.25) {
      s2Particles("sparks", cx - 320, cy - 220, 640, 440, t, 36);
    }

    // 底部居中高对比磨砂标题卡
    var cw = 1040, ch = 152, bx = Math.round((W - cw) / 2), by = 682;
    chunnelFocusCard(bx, by, cw, ch, {
      kicker: "1990 年 12 月 1 日 · 全线贯通",
      title: "最后岩壁敲开 · 英法工人隔洞握手",
      accent: MH_COL.gold,
      center: true,
      sideBar: "top",
      titleFs: 46,
      alpha: ease(seg(p, 0.14, 0.38))
    });
    chunnelChrome();
  };

  // 镜14（5-3）：相遇点不在正中间（英 22.3km / 法 15.6km）
  DRAW.chunnel_s2_asymmetric = function (p, t) {
    s2ColdMapBg(p, t, 0.36);
    var pUK = mapProject(CHUNNEL_GEO.UK_PORTAL), pMeet = mapProject(CHUNNEL_GEO.MEET_PT), pFR = mapProject(CHUNNEL_GEO.FR_PORTAL);
    var pGeoMid = { x: (pUK.x + pFR.x) / 2, y: (pUK.y + pFR.y) / 2 };
    dsdpDrawGeoPolyline(CHUNNEL_GEO.ROUTE, 1.0, MH_COL.gold, 6.4);

    ctx.save();
    ctx.strokeStyle = "rgba(6,13,26,0.82)"; ctx.lineWidth = 5.4; ctx.setLineDash([8, 6]);
    ctx.beginPath(); ctx.moveTo(pGeoMid.x, pGeoMid.y - 78); ctx.lineTo(pGeoMid.x, pGeoMid.y + 78); ctx.stroke();
    ctx.strokeStyle = "#CBD5E1"; ctx.lineWidth = 2.6; ctx.stroke();
    ctx.setLineDash([]);
    aralHaloText("海峡中点", pGeoMid.x, pGeoMid.y - 96, "800 22px " + FONT, "#E2E8F0", "center", "middle", 6.5, "rgba(6,13,26,0.92)");

    ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(pMeet.x, pMeet.y, 16, 0, 7); ctx.fill();
    ctx.strokeStyle = "#FF4D6D"; ctx.lineWidth = 4.6; ctx.stroke();
    ctx.fillStyle = MH_COL.gold; ctx.beginPath(); ctx.arc(pMeet.x, pMeet.y, 8, 0, 7); ctx.fill();
    ctx.restore();

    // 顶部居中唯一核心标题
    var topW = 940, topX = Math.round((W - topW) / 2);
    chunnelFocusCard(topX, 108, topW, 134, {
      kicker: "实际贯通点偏向法国侧",
      title: "英国 22.3 km  vs  法国 15.6 km",
      accent: MH_COL.gold,
      center: true,
      sideBar: "top",
      titleFs: 46,
      alpha: ease(seg(p, 0.06, 0.22))
    });
    chunnelChrome();
  };

  // 镜15（6-2）：1994 通车，洞内 160 / 出洞 300
  DRAW.chunnel_s2_eurostar_1994 = function (p, t) {
    s2ColdMapBg(p, t, 0.34);
    var pts = CHUNNEL_GEO.EUROSTAR.map(function (ll) { return mapProject(ll); });
    var prog = easeOutCubic(seg(p, 0.06, 0.86));
    dsdpDrawGeoPolyline(CHUNNEL_GEO.EUROSTAR, 1.0, MH_COL.gold, 5.8);

    var totalSeg = pts.length - 1, exact = prog * totalSeg, full = Math.floor(exact), frac = exact - full;
    var tx = full < totalSeg ? lerp(pts[full].x, pts[full + 1].x, frac) : pts[totalSeg].x;
    var ty = full < totalSeg ? lerp(pts[full].y, pts[full + 1].y, frac) : pts[totalSeg].y;
    var pNext = pts[Math.min(full + 1, totalSeg)], pPrev = pts[Math.max(full, 0)];
    var ang = Math.atan2(pNext.y - pPrev.y, pNext.x - pPrev.x);
    if (ang > Math.PI * 0.5) ang -= Math.PI;
    if (ang < -Math.PI * 0.5) ang += Math.PI;

    ctx.save();
    aralHaloText("伦敦", pts[0].x - 18, pts[0].y - 24, "900 28px " + FONT, "#FFFFFF", "right", "middle", 7.0, "rgba(6,13,26,0.92)");
    aralHaloText("巴黎", pts[totalSeg].x + 18, pts[totalSeg].y + 24, "900 28px " + FONT, "#FFFFFF", "left", "middle", 7.0, "rgba(6,13,26,0.92)");
    ctx.restore();
    chunnelTrain(tx, ty, 0.82, ang);

    chunnelFocusCard(1100, 124, 720, 194, {
      kicker: "1994 年正式通车",
      title: "洞内 160 · 出洞 300",
      sub: "公里/小时 · 首都之间变陆路直达",
      accent: MH_COL.gold,
      alpha: ease(seg(p, 0.06, 0.22))
    });
    chunnelChrome();
  };

  // 镜16（6-3）：超支账单 · 切警示暗红，直接把情绪推向结尾「早挖 vs 等等」
  DRAW.chunnel_s2_cost_bill = function (p, t) {
    s2ColdMapBg(p, t, 0.56);

    // 警示暗红全屏情绪色罩
    ctx.save();
    var rg = ctx.createRadialGradient(W * 0.5, H * 0.5, 80, W * 0.5, H * 0.5, W * 0.72);
    rg.addColorStop(0, "rgba(127,29,29,0.48)");
    rg.addColorStop(1, "rgba(45,6,12,0.78)");
    ctx.fillStyle = rg; ctx.fillRect(0, 0, W, H);
    ctx.restore();

    var cw = 1360, ch = 560, cx = Math.round((W - cw) / 2), cy = 190;
    kolaFrostedPanel(cx, cy, cw, ch, {
      mode: "dark", alpha: 0.86, blur: 12, radius: 18,
      accentCol: "#FF4D6D", sideBar: "top", heatGlow: 0.65
    });

    ctx.save();
    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "900 26px " + FONT; ctx.fillStyle = "#FF7A90";
    ctx.fillText("建造造价账单 · 警示", W / 2, cy + 72);

    ctx.font = "900 104px Consolas,monospace"; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("46.5 亿英镑", W / 2, cy + 206);

    // 警示暗红超支徽章
    var bw = 540, bh = 88, bx = Math.round(W / 2 - bw / 2), by = cy + 306;
    ctx.fillStyle = "rgba(185,28,28,0.88)";
    ctx.strokeStyle = "#FCA5A5"; ctx.lineWidth = 3.2;
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 12); ctx.fill(); ctx.stroke();
    ctx.font = "900 44px " + FONT; ctx.fillStyle = "#FFFFFF";
    ctx.fillText("超预算约 80%", W / 2, by + 46);

    ctx.font = "800 30px " + FONT; ctx.fillStyle = "#FECACA";
    ctx.fillText("特许经营排到 2086 年 · 几十年的账慢慢还", W / 2, cy + 474);
    ctx.restore();

    chunnelChrome();
  };

  // 镜17（6-1）：超支八成为什么还值得？海峡天气再差，火车照走，首都之间变陆路
  DRAW.chunnel_s2_200yr_arc = function (p, t) {
    s2ColdMapBg(p, t, 0.36);
    var pUK = mapProject(CHUNNEL_GEO.UK_PORTAL), pFR = mapProject(CHUNNEL_GEO.FR_PORTAL);
    var pMid = mapProject(CHUNNEL_GEO.MEET_PT);
    dsdpDrawGeoPolyline(CHUNNEL_GEO.ROUTE, 1.0, MH_COL.gold, 6.4);

    // 海峡风浪动态细纹（对比海底稳稳通车）
    s2Particles("currents", pMid.x - 280, pMid.y - 180, 560, 140, t, 18);
    chunnelTrain(pMid.x, pMid.y, 0.86, Math.atan2(pFR.y - pUK.y, pFR.x - pUK.x));

    chunnelFocusCard(1080, 124, 740, 194, {
      kicker: "超支八成为何还值得？",
      title: "天气再差 · 火车照走",
      sub: "伦敦与巴黎之间彻底变成陆路",
      accent: MH_COL.gold,
      alpha: ease(seg(p, 0.08, 0.24))
    });
    chunnelChrome();
  };

  // 镜18（7-1）：结尾二选一 CTA · 「早挖」vs「等等」（纯冷底卫星图 + 深色磨砂双卡，零杂线穿卡）
  DRAW.chunnel_s2_closing_loop = function (p, t) {
    s2ColdMapBg(p, t, 0.44);

    var topA = ease(seg(p, 0.04, 0.18));
    if (topA > 0.02) {
      ctx.save(); ctx.globalAlpha = topA;
      var qTxt = "超支八成 · 等了近两百年 · 换作你拍板";
      ctx.font = "900 36px " + FONT;
      var qw = Math.round(ctx.measureText(qTxt).width + 96);
      var qx = Math.round((W - qw) / 2), qy = 112;
      kolaFrostedPanel(qx, qy, qw, 78, { mode: "dark", alpha: 0.78, blur: 10, radius: 14, accentCol: MH_COL.gold, sideBar: "top" });
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillStyle = "#FFFFFF";
      ctx.fillText(qTxt, W / 2, qy + 40);
      ctx.restore();
    }

    // 对称深色磨砂双卡（背景零杂线穿卡）
    ep12ChoiceCards({
      leftAlpha: ease(seg(p, 0.14, 0.30)),
      rightAlpha: ease(seg(p, 0.22, 0.38)),
      ctaAlpha: ease(seg(p, 0.32, 0.48)),
      y: 306,
      cw: 710,
      ch: 304,
      gap: 76,
      titleFs: 84,
      leftKicker: "顶住风险与超支",
      leftTitle: "「早挖」",
      leftSub: "抢先连通英法两岸 · 早通车几十年",
      rightKicker: "等技术与信任到位",
      rightTitle: "「等等」",
      rightSub: "盾构与激光成熟 · 稳妥一次打通",
      ctaText: "评论打两字：「早挖」还是「等等」？",
      ctaY: 738
    });

    chunnelChrome();
  };

  // ============================================================================
  // S02E05 《青函隧道 Seikan Tunnel》第二季新规则模块（统一引擎一处实现 · 2026-12-27）
  // 跟随主角：掘进工作面（镜1-12）→ 列车（镜13-18），方向全期统一南→北（下→上）
  // 状态色线：金线=地面已证实路径（渡轮航线/陆上段/已贯通线路），青线=地下/海底段
  // ============================================================================
  var SEIKAN_GEO = {
    AOMORI:    [140.740, 40.824],
    S_PORTAL:  [140.422, 41.158], // 本州端入口（今别/浜名）
    TAPPI:     [140.343, 41.258], // 龙飞崎（入海点/殉职者碑）
    MID_DEEP:  [140.328, 41.345], // 海面下240m最深点
    YOSHIOKA:  [140.245, 41.440], // 北海道吉冈（调查斜坑/入海点）
    N_PORTAL:  [140.312, 41.588], // 北海道端出口（知内/汤之里）
    HAKODATE:  [140.729, 41.769],
    SHIN_HAK:  [140.648, 41.905], // 新函馆北斗
    NANAEHAMA: [140.695, 41.805], // 七重滨（1954洞爷丸海域）
    TOKYO:     [139.767, 35.681],
    SAPPORO:   [141.351, 43.069],
    LAND_S:    [[140.740, 40.824], [140.620, 40.960], [140.510, 41.075], [140.422, 41.158]],
    TUNNEL_S:  [[140.422, 41.158], [140.382, 41.208], [140.343, 41.258]],
    UNDERSEA:  [[140.343, 41.258], [140.335, 41.300], [140.328, 41.345], [140.290, 41.395], [140.245, 41.440]],
    TUNNEL_N:  [[140.245, 41.440], [140.275, 41.515], [140.312, 41.588]],
    LAND_N:    [[140.312, 41.588], [140.440, 41.685], [140.560, 41.795], [140.648, 41.905]],
    FULL_TUN:  [[140.422, 41.158], [140.382, 41.208], [140.343, 41.258], [140.335, 41.300], [140.328, 41.345], [140.290, 41.395], [140.245, 41.440], [140.275, 41.515], [140.312, 41.588]],
    FERRY:     [[140.740, 40.824], [140.715, 41.080], [140.690, 41.340], [140.695, 41.580], [140.729, 41.769]],
    RAIL_TS:   [[139.767, 35.681], [140.880, 38.260], [141.150, 39.700], [140.740, 40.824], [140.328, 41.345], [140.648, 41.905], [140.980, 42.340], [141.351, 43.069]],
    AIR_TS:    [[139.767, 35.681], [140.200, 37.800], [140.650, 39.800], [141.050, 41.500], [141.351, 43.069]]
  };

  function seikanChrome() {
    ctx.save();
    aralHaloText("超级工程 · 青函隧道", 72, 24, "900 20px " + FONT, KS2.ink, "left", "middle", 6.5, KS2.halo);
    aralHaloText("41.32°N, 140.33°E · SEIKAN TUNNEL", W - 72, 24, "800 18px Consolas,monospace", KS2.goldText, "right", "middle", 6.5, KS2.halo);
    ctx.restore();
  }

  function seikanInterpGeo(coords, prog) {
    var pts = coords.map(function (ll) { return mapProject(ll); });
    var totalSeg = pts.length - 1;
    var exact = clamp(prog, 0, 1) * totalSeg;
    var full = Math.min(Math.floor(exact), totalSeg - 1);
    var frac = exact - full;
    var p0 = pts[full], p1 = pts[full + 1];
    return {
      x: lerp(p0.x, p1.x, frac),
      y: lerp(p0.y, p1.y, frac),
      ang: Math.atan2(p1.y - p0.y, p1.x - p0.x),
      pts: pts
    };
  }

  // 写实青函联络船（火车渡轮）小模型（非卡通）
  function seikanFerry(cx, cy, sc, tiltRad, opts) {
    opts = opts || {};
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(tiltRad || 0);
    ctx.scale(sc, sc);
    // 暖白外廓
    ctx.fillStyle = KS2.lineHalo;
    ctx.beginPath(); ctx.roundRect(-72, -32, 144, 56, 12); ctx.fill();
    // 船体（深海钢壳+红水线）
    ctx.fillStyle = "#1E293B"; ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.moveTo(-62, 16); ctx.lineTo(54, 16); ctx.lineTo(66, -2); ctx.lineTo(-66, -2); ctx.closePath();
    ctx.fill(); ctx.stroke();
    ctx.fillStyle = "#991B1B"; ctx.fillRect(-60, 11, 114, 5);
    // 上层客舱与铁路甲板结构
    ctx.fillStyle = "#F8FAFC"; ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 1.5;
    ctx.fillRect(-52, -16, 94, 14); ctx.strokeRect(-52, -16, 94, 14);
    ctx.fillStyle = "#334155";
    for (var wx = -44; wx <= 28; wx += 14) ctx.fillRect(wx, -13, 8, 5);
    // 双烟囱（国铁青函联络船标志轮廓）
    ctx.fillStyle = "#475569"; ctx.fillRect(-18, -28, 12, 12); ctx.fillRect(6, -28, 12, 12);
    ctx.fillStyle = KS2.gold; ctx.fillRect(-18, -25, 12, 4); ctx.fillRect(6, -25, 12, 4);
    if (opts.trainOnDeck) {
      // 甲板车厢轮廓示意“火车开上渡轮”
      ctx.fillStyle = KS2.gold; ctx.fillRect(-50, -3, 38, 6);
    }
    ctx.restore();
  }

  // 写实客机顶视金属剪影小模型（非卡通）
  function seikanPlane(cx, cy, sc, angleRad) {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(angleRad || 0);
    ctx.scale(sc, sc);
    // 暖白外廓投影
    ctx.fillStyle = KS2.lineHalo;
    ctx.beginPath();
    ctx.moveTo(46, 0); ctx.lineTo(14, -7); ctx.lineTo(-14, -42); ctx.lineTo(-24, -40);
    ctx.lineTo(-6, -7); ctx.lineTo(-36, -6); ctx.lineTo(-46, -18); ctx.lineTo(-52, -16);
    ctx.lineTo(-46, 0); ctx.lineTo(-52, 16); ctx.lineTo(-46, 18); ctx.lineTo(-36, 6);
    ctx.lineTo(-6, 7); ctx.lineTo(-24, 40); ctx.lineTo(-14, 42); ctx.lineTo(14, 7);
    ctx.closePath(); ctx.fill();
    // 机身与后掠机翼
    ctx.fillStyle = "#F8FAFC"; ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.moveTo(42, 0); ctx.quadraticCurveTo(32, -5, 12, -5);
    ctx.lineTo(-12, -37); ctx.lineTo(-20, -35); ctx.lineTo(-6, -5);
    ctx.lineTo(-34, -4); ctx.lineTo(-43, -15); ctx.lineTo(-48, -13); ctx.lineTo(-42, 0);
    ctx.lineTo(-48, 13); ctx.lineTo(-43, 15); ctx.lineTo(-34, 4);
    ctx.lineTo(-6, 5); ctx.lineTo(-20, 35); ctx.lineTo(-12, 37);
    ctx.lineTo(12, 5); ctx.quadraticCurveTo(32, 5, 42, 0);
    ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.fillStyle = KS2.gold; ctx.fillRect(-30, -1.6, 54, 3.2);
    ctx.restore();
  }

  // 写实集装箱货运列车小模型（机车+三节集装箱平板车）
  function seikanFreightTrain(cx, cy, sc, angleRad) {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(angleRad || 0);
    ctx.scale(sc, sc);
    ctx.fillStyle = KS2.lineHalo;
    ctx.beginPath(); ctx.roundRect(-88, -16, 176, 32, 6); ctx.fill();
    // 电力机车头（深红褐 JR 货运风格）
    ctx.fillStyle = "#991B1B"; ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 1.6;
    ctx.fillRect(42, -11, 40, 22); ctx.strokeRect(42, -11, 40, 22);
    ctx.fillStyle = "#E2E8F0"; ctx.fillRect(68, -8, 10, 16);
    // 三节集装箱货车
    var cols = ["#0F766E", "#B45309", "#334155"];
    for (var i = 0; i < 3; i++) {
      var bx = -82 + i * 41;
      ctx.fillStyle = cols[i]; ctx.fillRect(bx, -10, 36, 20);
      ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 1.4; ctx.strokeRect(bx, -10, 36, 20);
      ctx.strokeStyle = "rgba(255,255,255,0.35)"; ctx.lineWidth = 1.0;
      ctx.beginPath(); ctx.moveTo(bx + 12, -10); ctx.lineTo(bx + 12, 10);
      ctx.moveTo(bx + 24, -10); ctx.lineTo(bx + 24, 10); ctx.stroke();
    }
    ctx.restore();
  }

  // 写实钻爆掘进工作面圆点标记（钢拱架+钻杆前进脉冲）
  function seikanHeadingDot(cx, cy, sc, col, t) {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(sc || 1, sc || 1);
    var ph = (t * 0.8) % 1;
    ctx.globalAlpha = (1 - ph) * 0.72;
    ctx.strokeStyle = col || KS2.cyan; ctx.lineWidth = 2.6;
    ctx.beginPath(); ctx.arc(0, 0, 12 + ph * 26, 0, 7); ctx.stroke();
    ctx.globalAlpha = 1;
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(0, 0, 13, 0, 7); ctx.fill();
    ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 2.2; ctx.stroke();
    ctx.fillStyle = col || KS2.cyan; ctx.beginPath(); ctx.arc(0, 0, 8, 0, 7); ctx.fill();
    ctx.fillStyle = "#FFFFFF"; ctx.beginPath(); ctx.arc(0, 0, 3, 0, 7); ctx.fill();
    ctx.restore();
  }

  // 镜1（探针1）：0.0-7.03s · 正俯视特写 · 异常物开场：海面下240米的列车穿行津轻海峡
  DRAW.seikan_s2_hook = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.06, 0.85));
    // 陆上金线 + 海底青线横贯津轻海峡（南→北）
    dsdpDrawGeoPolyline(SEIKAN_GEO.TUNNEL_S, 1.0, KS2.gold, 4.8);
    dsdpDrawGeoPolyline(SEIKAN_GEO.UNDERSEA, 1.0, KS2.cyan, 5.8, [14, 8]);
    dsdpDrawGeoPolyline(SEIKAN_GEO.TUNNEL_N, 1.0, KS2.gold, 4.8);

    var pos = seikanInterpGeo(SEIKAN_GEO.UNDERSEA, lerp(0.18, 0.76, prog));
    var ang = pos.ang;
    if (ang > Math.PI * 0.5) ang -= Math.PI;
    if (ang < -Math.PI * 0.5) ang += Math.PI;
    chunnelTrain(pos.x, pos.y, 0.78, ang);
    seikanHeadingDot(pos.x, pos.y, 0.9, KS2.cyan, t);

    // 240米与24年问句只在此明确落点
    ks2Callout({ x: pos.x, y: pos.y }, 1140, 235, "挖了 24 年，为什么输给飞机？", "海面下 240 米 · 津轻海峡海底穿行", KS2.cyan, ease(seg(p, 0.04, 0.18)));
    ks2DepthHud({ label: "津轻海峡 · 海底追踪", value: "青函隧道", sub: "青线：海底段 · 南本州→北海岛", progress01: prog * 0.55, accent: KS2.cyan });
    seikanChrome();
  };

  // 镜2：7.03-12.07s · 拉远交代 · 全长53.85公里（陆上金线+海底青线一次看全）
  DRAW.seikan_s2_overview_5385 = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.05, 0.78));
    dsdpDrawGeoPolyline(SEIKAN_GEO.LAND_S, 1.0, KS2.gold, 4.8);
    dsdpDrawGeoPolyline(SEIKAN_GEO.TUNNEL_S, prog, KS2.gold, 5.2);
    dsdpDrawGeoPolyline(SEIKAN_GEO.UNDERSEA, prog, KS2.cyan, 6.0);
    dsdpDrawGeoPolyline(SEIKAN_GEO.TUNNEL_N, prog, KS2.gold, 5.2);
    dsdpDrawGeoPolyline(SEIKAN_GEO.LAND_N, 1.0, KS2.gold, 4.8);

    var pS = mapProject(SEIKAN_GEO.S_PORTAL), pN = mapProject(SEIKAN_GEO.N_PORTAL), pM = mapProject(SEIKAN_GEO.MID_DEEP);
    ctx.save();
    aralHaloText("本州 · 青森侧", pS.x + 28, pS.y + 34, "900 22px " + FONT, KS2.ink, "left", "middle", 6.8, KS2.halo);
    aralHaloText("北海道 · 知内侧", pN.x + 28, pN.y - 24, "900 22px " + FONT, KS2.ink, "left", "middle", 6.8, KS2.halo);
    aralHaloText("注：世界全长最长海底隧道（出处：JR北海道）", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    var kmNow = (prog * 53.85).toFixed(1);
    ks2Callout(pM, 1170, 250, "全长 53.85 公里", "陆上金线 + 海底青线全貌 · 历时 24 年", KS2.gold, ease(seg(p, 0.06, 0.22)));
    ks2DepthHud({ label: "隧道里程进度", value: kmNow + " km", sub: "本州今别 → 北海道知内", progress01: prog, accent: KS2.gold });
    seikanChrome();
  };

  // 镜3：12.07-21.85s · 沿路线平移跟随 · 飞机沿金线飞过，镜头下沉跟随掘进工作面进入青线
  DRAW.seikan_s2_plane_steal = function (p, t) {
    ks2Bg(p);
    dsdpDrawGeoPolyline(SEIKAN_GEO.UNDERSEA, 1.0, KS2.cyan, 5.4, [12, 8]);
    // 空中客机金线由南向北快速掠过海峡上空
    var airP = easeOutCubic(seg(p, 0.06, 0.56));
    var airRoute = [[140.66, 40.98], [140.60, 41.35], [140.55, 41.74]];
    dsdpDrawGeoPolyline(airRoute, airP, KS2.gold, 4.4);
    var aPos = seikanInterpGeo(airRoute, airP);
    seikanPlane(aPos.x, aPos.y, 0.88, aPos.ang);

    // 主角工作面圆点进入海峡海底青线
    var faceP = easeOutCubic(seg(p, 0.36, 0.90));
    var fPos = seikanInterpGeo(SEIKAN_GEO.UNDERSEA, lerp(0.08, 0.42, faceP));
    seikanHeadingDot(fPos.x, fPos.y, 1.08, KS2.cyan, t);

    ks2Callout({ x: aPos.x, y: aPos.y }, 1150, 260, "乘客先被飞机抢走", "跟着掘进工作面走：输掉的不是工程，是时间", KS2.gold, ease(seg(p, 0.08, 0.24)));
    ks2DepthHud({ label: "状态对比", value: "空中 vs 海底", sub: "飞机先行 · 工作面沉入海床", progress01: 0.15, accent: KS2.cyan });
    seikanChrome();
  };

  // 镜4：21.85-31.37s · 拉远交代 · 青森—函馆渡轮金线约4小时，火车开上渡轮，青线虚线预示隧道
  DRAW.seikan_s2_ferry_4h = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.08, 0.80));
    // 西侧海峡海底虚线预示未来隧道，东侧青森—函馆渡轮金线亮起
    dsdpDrawGeoPolyline(SEIKAN_GEO.UNDERSEA, 1.0, KS2.cyan, 3.6, [8, 10]);
    dsdpDrawGeoPolyline(SEIKAN_GEO.FERRY, prog, KS2.gold, 5.4);

    var fPos = seikanInterpGeo(SEIKAN_GEO.FERRY, prog);
    seikanFerry(fPos.x, fPos.y, 0.78, Math.sin(t * 2.4) * 0.05, { trainOnDeck: true });

    var pAom = mapProject(SEIKAN_GEO.AOMORI), pHak = mapProject(SEIKAN_GEO.HAKODATE);
    ctx.save();
    aralHaloText("青森港", pAom.x + 24, pAom.y + 12, "900 22px " + FONT, KS2.ink, "left", "middle", 6.5, KS2.halo);
    aralHaloText("函馆港", pHak.x + 24, pHak.y - 12, "900 22px " + FONT, KS2.ink, "left", "middle", 6.5, KS2.halo);
    ctx.restore();

    ks2Callout({ x: fPos.x, y: fPos.y }, 1150, 250, "渡轮渡海约 4 小时", "火车开上青函联络船 · 天气一变整条线停摆", KS2.gold, ease(seg(p, 0.08, 0.24)));
    ks2DepthHud({ label: "隧道之前", value: "青函联络船", sub: "本州与北海道唯一海上铁路衔接", progress01: prog, accent: KS2.gold });
    seikanChrome();
  };

  // 镜5（探针2）：31.37-44.82s · 推近看细节 · 1954.9.26 洞爷丸沉没 1,155 人（台风约束+真实历史影像一插）
  DRAW.seikan_s2_toyamaru_1954 = function (p, t) {
    ks2Bg(p);
    var pNan = mapProject(SEIKAN_GEO.NANAEHAMA);
    // 渡轮金线随台风冲击由金转暗熄灭
    var fadeFerry = 1 - ease(seg(p, 0.35, 0.78)) * 0.72;
    ctx.save(); ctx.globalAlpha = fadeFerry;
    dsdpDrawGeoPolyline(SEIKAN_GEO.FERRY, 1.0, KS2.gold, 4.6, [10, 8]);
    ctx.restore();

    // 台风约束可视化（写实气旋风带曲线从西南压向函馆湾，绝非卡通图标）
    var stormA = ease(seg(p, 0.06, 0.30));
    ctx.save(); ctx.globalAlpha = stormA;
    for (var k = 0; k < 4; k++) {
      var r = 68 + k * 42;
      var a0 = -Math.PI * 0.65 + (t * 0.9 + k * 0.4);
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 5.4;
      ctx.beginPath(); ctx.arc(pNan.x, pNan.y, r, a0, a0 + 1.45); ctx.stroke();
      ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 2.6; ctx.stroke();
    }
    ctx.restore();
    // 倾覆联络船剪影锚定七重滨外海
    seikanFerry(pNan.x - 10, pNan.y + 18, 0.72, lerp(0.05, 0.46, ease(seg(p, 0.20, 0.56))), {});

    // 真实历史影像一插（1954 洞爷丸公有领域档案照，清晰标注来源，左下方避开 HUD 与字幕）
    var pa = ease(seg(p, 0.04, 0.16));
    if (pa > 0.02 && SEIKAN_TOYA_IMG) {
      var px = 112, py = 390, pw = 450, ph = Math.round(pw * (SEIKAN_TOYA_IMG.height / SEIKAN_TOYA_IMG.width));
      ctx.save(); ctx.globalAlpha = pa;
      ctx.fillStyle = "rgba(11,25,44,0.90)";
      ctx.fillRect(px - 6, py - 6, pw + 12, ph + 44);
      ctx.drawImage(SEIKAN_TOYA_IMG, px, py, pw, ph);
      ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 2.6;
      ctx.strokeRect(px - 6, py - 6, pw + 12, ph + 44);
      ctx.font = "700 15px " + FONT; ctx.fillStyle = "#F8FAFC";
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.fillText("历史影像：1954 洞爷丸海难（Wikimedia · 公有领域）", px + 4, py + ph + 19);
      ctx.restore();
    }

    // 1,155 与 1,430 只在此处出现
    ks2Callout(pNan, 1140, 240, "1954 · 洞爷丸 1,155 人", "台风掀翻五船 · 共 1,430 人丧生 · 渡轮线熄灭", KS2.crimson, ease(seg(p, 0.04, 0.18)));
    ks2DepthHud({ label: "气象约束 · 转折点", value: "1954.9.26", sub: "十五号台风重创函馆湾", progress01: 0.12, accent: KS2.crimson, locked: true });
    seikanChrome();
  };

  // 镜6：44.82-54.79s · 沿路线平移跟随 · 1964 北海道侧先挖调查斜坑，1971 本坑开挖
  DRAW.seikan_s2_shaft_1964 = function (p, t) {
    ks2Bg(p);
    var pYos = mapProject(SEIKAN_GEO.YOSHIOKA), pTap = mapProject(SEIKAN_GEO.TAPPI);
    var prog1 = easeOutCubic(seg(p, 0.06, 0.50));
    var prog2 = easeOutCubic(seg(p, 0.45, 0.90));

    // 北海道侧调查斜坑先行下探（青线），随后本州+北海道两端向中点生长
    dsdpDrawGeoPolyline([[140.245, 41.440], [140.290, 41.395], [140.320, 41.360]], prog1, KS2.cyan, 5.4);
    if (prog2 > 0.01) {
      dsdpDrawGeoPolyline([[140.343, 41.258], [140.335, 41.300], [140.330, 41.335]], prog2, KS2.cyan, 5.4);
    }
    var headN = seikanInterpGeo([[140.245, 41.440], [140.290, 41.395], [140.320, 41.360]], prog1);
    seikanHeadingDot(headN.x, headN.y, 1.08, KS2.cyan, t);
    if (prog2 > 0.05) {
      var headS = seikanInterpGeo([[140.343, 41.258], [140.335, 41.300], [140.330, 41.335]], prog2);
      seikanHeadingDot(headS.x, headS.y, 0.96, KS2.cyan, t);
    }
    ctx.save();
    aralHaloText("吉冈（北海道侧）", pYos.x - 24, pYos.y - 16, "900 22px " + FONT, KS2.ink, "right", "middle", 6.8, KS2.halo);
    aralHaloText("龙飞（本州侧）", pTap.x + 24, pTap.y + 18, "900 22px " + FONT, KS2.ink, "left", "middle", 6.8, KS2.halo);
    ctx.restore();

    ks2Callout(pYos, 1140, 250, "1964 先挖调查斜坑", "先摸清海底脾气 · 1971 本坑正式开挖", KS2.cyan, ease(seg(p, 0.08, 0.24)));
    ks2DepthHud({ label: "掘进启动", value: "1964 → 1971", sub: "斜坑先行 · 双端对进", progress01: 0.24, accent: KS2.cyan });
    seikanChrome();
  };

  // 镜7（探针3）：54.79-63.13s · 正俯视特写 · 海峡三层剖面（海面—海床—青线，23.3公里海底段，海床下约100米）
  DRAW.seikan_s2_undersea_233 = function (p, t) {
    ks2Bg(p);
    var ySea = 285, yBed = 495, yTun = 660;
    var prog = easeOutCubic(seg(p, 0.06, 0.78));

    ctx.save();
    // 轻透三层纵剖（透出明亮津轻海峡卫星底图，严格注明比例压缩）
    ctx.fillStyle = "rgba(3,105,161,0.22)"; ctx.fillRect(150, ySea, W - 300, yBed - ySea);
    ctx.fillStyle = "rgba(30,41,59,0.26)";  ctx.fillRect(150, yBed, W - 300, 260);

    // 海面线 + 海床曲线
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 5.0;
    ctx.beginPath(); ctx.moveTo(150, ySea); ctx.lineTo(W - 150, ySea); ctx.stroke();
    ctx.strokeStyle = "#0284C7"; ctx.lineWidth = 2.6; ctx.stroke();

    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 5.4;
    ctx.beginPath();
    ctx.moveTo(150, ySea + 40);
    ctx.quadraticCurveTo(380, yBed - 20, W * 0.5, yBed);
    ctx.quadraticCurveTo(W - 380, yBed - 20, W - 150, ySea + 40);
    ctx.stroke();
    ctx.strokeStyle = "#64748B"; ctx.lineWidth = 2.8; ctx.stroke();

    // 青线海底隧道随进度展开（南左→北右剖面展平，与海床保持约100米岩柱）
    var x0 = 240, x1 = lerp(240, W - 240, prog);
    ctx.lineCap = "round";
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 10.8;
    ctx.beginPath(); ctx.moveTo(x0, yTun); ctx.lineTo(x1, yTun); ctx.stroke();
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 5.6; ctx.stroke();

    // 深度标尺（严格按分镜只标海床下约100米一处，不重复240米！）
    var mx = Math.round(W * 0.48);
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 4.6;
    ctx.beginPath(); ctx.moveTo(mx, yBed + 6); ctx.lineTo(mx, yTun - 6); ctx.stroke();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.4; ctx.stroke();
    aralHaloText("海床下约 100 米", mx + 20, (yBed + yTun) / 2, "900 24px " + FONT, KS2.goldText, "left", "middle", 7.0, KS2.halo);
    aralHaloText("津轻海峡海面", 180, ySea - 22, "800 20px " + FONT, KS2.ink, "left", "middle", 6.2, KS2.halo);
    aralHaloText("海峡海床", 180, yBed - 22, "800 20px " + FONT, KS2.ink, "left", "middle", 6.2, KS2.halo);
    aralHaloText("注：海面—海床—隧道纵向比例压缩示意", 155, 790, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    seikanHeadingDot(x1, yTun, 1.05, KS2.cyan, t);
    ks2Callout({ x: mx, y: yTun }, 1140, 225, "海底段 23.3 公里", "头顶百米海水与百米海底岩层", KS2.cyan, ease(seg(p, 0.04, 0.18)));
    ks2DepthHud({ label: "证据点 03 · 剖面", value: "三层海下", sub: "海面 · 海床 · 隧道青线", progress01: 0.34, accent: KS2.cyan });
    seikanChrome();
  };

  // 镜8：63.13-71.75s · 沿路线平移跟随 · 小导坑先探路、注浆封堵、主洞跟上
  DRAW.seikan_s2_pilot_grout = function (p, t) {
    ks2Bg(p);
    var pTap = mapProject(SEIKAN_GEO.TAPPI), pYos = mapProject(SEIKAN_GEO.YOSHIOKA);
    var pilotP = easeOutCubic(seg(p, 0.06, 0.80));
    var mainP = easeOutCubic(seg(p, 0.24, 0.90));
    var ang = Math.atan2(pYos.y - pTap.y, pYos.x - pTap.x);
    var nx = -Math.sin(ang), ny = Math.cos(ang);

    // 平行双线：左侧小导坑青线超前探路，右侧主洞金线已挖段随后跟进
    var offP = -34, offM = 28;
    var px1 = lerp(pTap.x + nx * offP, pYos.x + nx * offP, pilotP);
    var py1 = lerp(pTap.y + ny * offP, pYos.y + ny * offP, pilotP);
    var mx1 = lerp(pTap.x + nx * offM, pYos.x + nx * offM, mainP * 0.72);
    var my1 = lerp(pTap.y + ny * offM, pYos.y + ny * offM, mainP * 0.72);

    ctx.save(); ctx.lineCap = "round";
    // 小导坑青线
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 8.4; ctx.setLineDash([10, 6]);
    ctx.beginPath(); ctx.moveTo(pTap.x + nx * offP, pTap.y + ny * offP); ctx.lineTo(px1, py1); ctx.stroke();
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 4.2; ctx.stroke(); ctx.setLineDash([]);
    // 主洞金线跟随
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 10.6;
    ctx.beginPath(); ctx.moveTo(pTap.x + nx * offM, pTap.y + ny * offM); ctx.lineTo(mx1, my1); ctx.stroke();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 5.6; ctx.stroke();

    // 断层注浆封堵扇形加固圈（探到水脉先注浆）
    var groutA = ease(seg(p, 0.34, 0.66));
    if (groutA > 0.02) {
      ctx.globalAlpha = groutA;
      var gx = lerp(pTap.x, pYos.x, 0.62), gy = lerp(pTap.y, pYos.y, 0.62);
      ctx.fillStyle = "rgba(180,83,9,0.34)";
      ctx.beginPath(); ctx.arc(gx, gy, 54, 0, 7); ctx.fill();
      ctx.strokeStyle = KS2.gold; ctx.lineWidth = 3.0; ctx.stroke();
      aralHaloText("注浆封堵水脉", gx - 68, gy, "800 20px " + FONT, KS2.goldText, "right", "middle", 6.5, KS2.halo);
    }
    ctx.restore();

    seikanHeadingDot(px1, py1, 0.96, KS2.cyan, t);
    seikanHeadingDot(mx1, my1, 1.06, KS2.gold, t);

    ks2Callout({ x: px1, y: py1 }, 1150, 250, "小导坑先探路", "探到断层先注浆止水 · 主洞不敢盲冲", KS2.cyan, ease(seg(p, 0.08, 0.24)));
    ks2DepthHud({ label: "工法推导", value: "先探后掘", sub: "步步注浆 · 决定 24 年慢节奏", progress01: 0.44, accent: KS2.cyan });
    seikanChrome();
  };

  // 镜9：71.75-81.32s · 正俯视特写 · 火山岩/沉积层/断裂带搅在一起，裂缝连着大海，水压直压工作面
  DRAW.seikan_s2_fault_pressure = function (p, t) {
    ks2Bg(p);
    var cx = Math.round(W * 0.48), cy = 530;
    var reveal = easeOutCubic(seg(p, 0.06, 0.56));

    ctx.save();
    // 工作面隧道青线由下向上推进至断裂带前沿
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 11.0; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(cx, 820); ctx.lineTo(cx, cy); ctx.stroke();
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 6.0; ctx.stroke();

    // 交错断裂带裂缝连向大海（斜向锯齿红青裂隙 + 动态高压水流箭头压向工作面）
    ctx.globalAlpha = reveal;
    var faults = [
      [[cx - 320, 260], [cx - 120, 380], [cx + 20, 470], [cx + 280, 390]],
      [[cx - 240, 310], [cx - 40, 445], [cx + 140, 520], [cx + 340, 460]],
      [[cx - 160, 230], [cx + 10, 370], [cx - 15, 490]]
    ];
    faults.forEach(function (f) {
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 6.2;
      ctx.beginPath(); f.forEach(function (pt, i) { if (i === 0) ctx.moveTo(pt[0], pt[1]); else ctx.lineTo(pt[0], pt[1]); }); ctx.stroke();
      ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 3.0; ctx.stroke();
    });
    // 高压水流脉冲沿裂缝直压工作面
    for (var i = 0; i < 6; i++) {
      var ph = (t * 0.85 + i * 0.17) % 1;
      var sx = lerp(cx - 160 + i * 65, cx, ph);
      var sy = lerp(280, cy - 18, ph);
      ctx.fillStyle = "#38BDF8"; ctx.beginPath(); ctx.arc(sx, sy, 5.2, 0, 7); ctx.fill();
    }
    aralHaloText("火山岩 · 沉积层 · 断裂带交错", cx - 320, 430, "900 22px " + FONT, KS2.ink, "left", "middle", 6.8, KS2.halo);
    aralHaloText("高压海水直压工作面 ↓", cx, 355, "900 24px " + FONT, KS2.crimsonText, "center", "middle", 7.0, KS2.halo);
    ctx.restore();

    seikanHeadingDot(cx, cy, 1.24, KS2.crimson, t);
    ks2Callout({ x: cx + 16, y: cy - 12 }, 1160, 260, "断裂带连着大海", "海底不是整块石头 · 水压直顶工作面", KS2.crimson, ease(seg(p, 0.08, 0.24)));
    ks2DepthHud({ label: "地质约束", value: "高压断层", sub: "多条海底断裂带直通海水", progress01: 0.54, accent: KS2.crimson });
    seikanChrome();
  };

  // 镜10（探针4）：81.32-94.18s · 推近看细节 · 1976.5 大涌水（每分钟70立方米，淹约3公里，修五个多月）
  DRAW.seikan_s2_flood_1976 = function (p, t) {
    ks2Bg(p);
    var segCoords = [[140.245, 41.440], [140.275, 41.410], [140.305, 41.375], [140.328, 41.345]];
    var pts = segCoords.map(function (ll) { return mapProject(ll); });
    dsdpDrawGeoPolyline(segCoords, 1.0, KS2.cyan, 6.2);

    // 涌水动画：前段淹没 3 公里作业坑（深蓝高对比水涌覆盖），尾段抽排修复恢复
    var surge = p < 0.65 ? easeOutCubic(seg(p, 0.08, 0.58)) : lerp(1.0, 0.35, ease(seg(p, 0.66, 0.92)));
    var floodPt = seikanInterpGeo(segCoords, 0.72);
    ctx.save();
    // 涌水波纹与被淹段粗高亮水带
    for (var k = 0; k < 3; k++) {
      var ph = (t * 0.7 + k * 0.33) % 1;
      ctx.globalAlpha = (1 - ph) * 0.75 * surge;
      ctx.strokeStyle = "#0284C7"; ctx.lineWidth = 3.4;
      ctx.beginPath(); ctx.arc(floodPt.x, floodPt.y, 16 + ph * 86, 0, 7); ctx.stroke();
    }
    ctx.globalAlpha = 0.88;
    var fEnd = seikanInterpGeo(segCoords, lerp(0.72, 0.05, surge));
    ctx.strokeStyle = "rgba(2,132,199,0.45)"; ctx.lineWidth = 26; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(floodPt.x, floodPt.y); ctx.lineTo(fEnd.x, fEnd.y); ctx.stroke();
    ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 5.0;
    ctx.beginPath(); ctx.moveTo(floodPt.x, floodPt.y); ctx.lineTo(fEnd.x, fEnd.y); ctx.stroke();
    aralHaloText("约 3 公里作业坑被淹 · 修复五个多月", floodPt.x - 36, floodPt.y + 62, "900 22px " + FONT, KS2.crimsonText, "right", "middle", 7.0, KS2.halo);
    ctx.restore();

    seikanHeadingDot(floodPt.x, floodPt.y, 1.15, KS2.crimson, t);
    // 70 立方米全屏只在此出现一次！
    ks2Callout({ x: floodPt.x, y: floodPt.y }, 1130, 240, "1976 · 每分钟 70 立方米", "施工共四次大涌水 · 1976.5 北海道侧最险", KS2.crimson, ease(seg(p, 0.04, 0.18)));
    ks2DepthHud({ label: "涌水事故", value: p < 0.65 ? "作业坑被淹" : "抽排修复", sub: "四次大涌水险象环生", progress01: 0.62, accent: KS2.crimson });
    seikanChrome();
  };

  // 镜11：94.18-98.14s · 推近看细节 · 34名工人没能回家（龙飞崎纪念碑地图锚点静默一拍）
  DRAW.seikan_s2_memorial_34 = function (p, t) {
    ks2Bg(p);
    var pTap = mapProject(SEIKAN_GEO.TAPPI);
    dsdpDrawGeoPolyline(SEIKAN_GEO.TUNNEL_S, 1.0, KS2.cyan, 4.8);
    dsdpDrawGeoPolyline(SEIKAN_GEO.UNDERSEA, 0.45, KS2.cyan, 4.8);

    // 静默停住的工作面圆点 + 龙飞崎纪念碑极克制双环锚点
    ctx.save();
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pTap.x, pTap.y, 16, 0, 7); ctx.fill();
    ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 4.0; ctx.stroke();
    ctx.fillStyle = KS2.ink; ctx.beginPath(); ctx.arc(pTap.x, pTap.y, 6.5, 0, 7); ctx.fill();
    aralHaloText("龙飞崎 · 青函隧道殉职者碑", pTap.x, pTap.y + 42, "800 20px " + FONT, KS2.ink, "center", "middle", 6.5, KS2.halo);
    ctx.restore();

    ks2Callout(pTap, 1140, 260, "34 名工人没能回家", "二十四年海底掘进背后的生命代价", KS2.crimson, ease(seg(p, 0.06, 0.24)));
    ks2DepthHud({ label: "工程代价", value: "龙飞崎碑", sub: "工作面静默致敬", progress01: 0.70, accent: KS2.crimson, locked: true });
    seikanChrome();
  };

  // 镜12（探针5）：98.14-112.56s · 拉远交代 · 1985贯通 1988通车，青线转金，本体7,455亿/含两端线路约9,000亿
  DRAW.seikan_s2_open_1988 = function (p, t) {
    ks2Bg(p);
    var turnGold = easeOutCubic(seg(p, 0.14, 0.56));
    dsdpDrawGeoPolyline(SEIKAN_GEO.LAND_S, 1.0, KS2.gold, 5.0);
    dsdpDrawGeoPolyline(SEIKAN_GEO.LAND_N, 1.0, KS2.gold, 5.0);
    if (turnGold < 0.98) {
      ctx.save(); ctx.globalAlpha = 1 - turnGold;
      dsdpDrawGeoPolyline(SEIKAN_GEO.FULL_TUN, 1.0, KS2.cyan, 5.8);
      ctx.restore();
    }
    ctx.save(); ctx.globalAlpha = turnGold;
    dsdpDrawGeoPolyline(SEIKAN_GEO.FULL_TUN, 1.0, KS2.gold, 6.2);
    ctx.restore();

    var pMid = mapProject(SEIKAN_GEO.MID_DEEP);
    if (turnGold > 0.35) {
      var rp = easeOutCubic(seg(p, 0.30, 0.72));
      ctx.save(); ctx.globalAlpha = 1 - rp * 0.55;
      ctx.strokeStyle = KS2.goldHi; ctx.lineWidth = 3.4;
      ctx.beginPath(); ctx.arc(pMid.x, pMid.y, 16 + rp * 54, 0, 7); ctx.stroke();
      ctx.restore();
    }
    ctx.save();
    aralHaloText("1985.3.10 本坑贯通 · 1988.3.13 正式通车", W * 0.5, 780, "900 26px " + FONT, KS2.ink, "center", "middle", 7.2, KS2.halo);
    aralHaloText("注：只算隧道本体 7,455 亿日元；含两端线路约 9,000 亿日元", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pMid, 1110, 240, "含两端线路约 9,000 亿日元", "两端汇合贯通 · 全线转为金色通车路径", KS2.gold, ease(seg(p, 0.04, 0.18)));
    ks2DepthHud({ label: "全线贯通", value: "1988 通车", sub: "两端接通 · 青线转金", progress01: 1.0, accent: KS2.gold, locked: true });
    seikanChrome();
  };

  // 镜13：112.56-123.20s · 沿路线平移跟随 · 渡轮客流1978见顶下滑，约九成乘客改坐飞机
  DRAW.seikan_s2_peak_1978 = function (p, t) {
    ks2Bg(p);
    // 地图背景上直接叠加克制无白卡的 1978 客流见顶回落折线 + 升起接走客流的飞机金线
    dsdpDrawGeoPolyline(SEIKAN_GEO.FULL_TUN, 1.0, KS2.gold, 4.2, [10, 8]);
    var prog = easeOutCubic(seg(p, 0.08, 0.80));

    // 客流曲线坐标（直接长在地图中左，暖白光晕+红/金折线，无白卡面板）
    var pts = [[260, 620], [430, 510], [590, 395], [760, 495], [940, 635]];
    var airPts = [[260, 665], [460, 590], [640, 470], [820, 355], [980, 265]];
    ctx.save(); ctx.lineCap = "round"; ctx.lineJoin = "round";
    // 渡轮/铁路客流 1978 见顶回落线
    var drawCurve = function (arr, col, lw, frac) {
      var n = arr.length - 1, ex = frac * n, fl = Math.min(Math.floor(ex), n - 1), fr = ex - fl;
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = lw + 5.0;
      ctx.beginPath(); ctx.moveTo(arr[0][0], arr[0][1]);
      for (var i = 1; i <= fl; i++) ctx.lineTo(arr[i][0], arr[i][1]);
      ctx.lineTo(lerp(arr[fl][0], arr[fl + 1][0], fr), lerp(arr[fl][1], arr[fl + 1][1], fr));
      ctx.stroke();
      ctx.strokeStyle = col; ctx.lineWidth = lw; ctx.stroke();
    };
    drawCurve(pts, KS2.crimson, 4.8, prog);
    drawCurve(airPts, KS2.gold, 5.2, prog);

    if (prog > 0.45) {
      ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pts[2][0], pts[2][1], 11, 0, 7); ctx.fill();
      ctx.fillStyle = KS2.crimson; ctx.beginPath(); ctx.arc(pts[2][0], pts[2][1], 6.5, 0, 7); ctx.fill();
      aralHaloText("1978 渡轮客流见顶", pts[2][0], pts[2][1] - 32, "900 22px " + FONT, KS2.crimsonText, "center", "middle", 7.0, KS2.halo);
    }
    if (prog > 0.68) {
      aralHaloText("约九成乘客改坐飞机 ↗", airPts[4][0] - 20, airPts[4][1] - 34, "900 24px " + FONT, KS2.goldText, "center", "middle", 7.2, KS2.halo);
    }
    ctx.restore();
    seikanPlane(lerp(airPts[0][0], airPts[4][0], prog), lerp(airPts[0][1], airPts[4][1], prog), 0.78, -0.52);

    ks2Callout({ x: pts[2][0], y: pts[2][1] }, 1170, 260, "1978 客流见顶", "预测高峰落空 · 通车时九成乘客已飞走", KS2.crimson, ease(seg(p, 0.08, 0.24)));
    ks2DepthHud({ label: "假设证伪", value: "客流逆转", sub: "航空取代成为跨海客运主流", progress01: prog, accent: KS2.crimson });
    seikanChrome();
  };

  // 镜14：123.20-135.31s · 拉远交代 · 东京—札幌火车约8小时 vs 飞机1小时45分
  DRAW.seikan_s2_tokyo_sapporo = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.06, 0.82));
    // 两条线同框对比：地面铁路金线沿东北绕行 vs 空中直线快速直达
    dsdpDrawGeoPolyline(SEIKAN_GEO.RAIL_TS, prog * 0.62, KS2.cyan, 5.2);
    dsdpDrawGeoPolyline(SEIKAN_GEO.AIR_TS, Math.min(1, prog * 1.35), KS2.gold, 5.4, [14, 8]);

    var rPos = seikanInterpGeo(SEIKAN_GEO.RAIL_TS, prog * 0.62);
    var aPos = seikanInterpGeo(SEIKAN_GEO.AIR_TS, Math.min(1, prog * 1.35));
    var rAng = rPos.ang;
    if (rAng > Math.PI * 0.5) rAng -= Math.PI;
    if (rAng < -Math.PI * 0.5) rAng += Math.PI;
    chunnelTrain(rPos.x, rPos.y, 0.62, rAng);
    seikanPlane(aPos.x, aPos.y, 0.80, aPos.ang);

    var pTok = mapProject(SEIKAN_GEO.TOKYO), pSap = mapProject(SEIKAN_GEO.SAPPORO);
    ctx.save();
    aralHaloText("东京", pTok.x + 22, pTok.y + 8, "900 24px " + FONT, KS2.ink, "left", "middle", 7.0, KS2.halo);
    aralHaloText("札幌", pSap.x + 22, pSap.y - 8, "900 24px " + FONT, KS2.ink, "left", "middle", 7.0, KS2.halo);
    ctx.restore();

    ks2Callout({ x: aPos.x, y: aPos.y }, 1090, 240, "火车约 8 小时 · 飞机 1 小时 45 分", "出门选飞机省半天 · 可货车不能飞", KS2.gold, ease(seg(p, 0.06, 0.22)));
    ks2DepthHud({ label: "时间账本", value: "省下半天", sub: "客运看时间 · 货运看通道", progress01: prog, accent: KS2.gold });
    seikanChrome();
  };

  // 镜15：135.31-142.99s · 推近看细节 · 2016.3.26 北海道新干线开进隧道，东京—新函馆北斗约4小时
  DRAW.seikan_s2_shinkansen_2016 = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.06, 0.84));
    dsdpDrawGeoPolyline(SEIKAN_GEO.TUNNEL_S, 1.0, KS2.gold, 5.0);
    dsdpDrawGeoPolyline(SEIKAN_GEO.UNDERSEA, 1.0, KS2.cyan, 6.0);
    dsdpDrawGeoPolyline(SEIKAN_GEO.TUNNEL_N, 1.0, KS2.gold, 5.0);
    dsdpDrawGeoPolyline(SEIKAN_GEO.LAND_N, 1.0, KS2.gold, 5.0);

    var tPos = seikanInterpGeo(SEIKAN_GEO.FULL_TUN, prog);
    var ang = tPos.ang;
    if (ang > Math.PI * 0.5) ang -= Math.PI;
    if (ang < -Math.PI * 0.5) ang += Math.PI;
    chunnelTrain(tPos.x, tPos.y, 0.82, ang);

    var pSH = mapProject(SEIKAN_GEO.SHIN_HAK);
    ctx.save();
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pSH.x, pSH.y, 10, 0, 7); ctx.fill();
    ctx.fillStyle = KS2.gold; ctx.beginPath(); ctx.arc(pSH.x, pSH.y, 6, 0, 7); ctx.fill();
    aralHaloText("新函馆北斗", pSH.x + 20, pSH.y, "900 22px " + FONT, KS2.ink, "left", "middle", 6.8, KS2.halo);
    ctx.restore();

    ks2Callout({ x: tPos.x, y: tPos.y }, 1140, 240, "2016 新干线进隧道", "北海道新干线开通 · 东京至新函馆北斗约 4 小时", KS2.cyan, ease(seg(p, 0.06, 0.22)));
    ks2DepthHud({ label: "高速接续", value: "2016.3.26", sub: "主角列车穿过青函海底段", progress01: prog, accent: KS2.cyan });
    seikanChrome();
  };

  // 镜16：142.99-149.69s · 沿路线平移跟随 · 与货运共用轨道只能限速，每天约50列货车
  DRAW.seikan_s2_freight_50 = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.06, 0.86));
    dsdpDrawGeoPolyline(SEIKAN_GEO.FULL_TUN, 1.0, KS2.cyan, 6.2);

    // 同轨交会/限速示意：新干线向北、集装箱货车向南共线穿行海底隧道
    var sPos = seikanInterpGeo(SEIKAN_GEO.UNDERSEA, lerp(0.18, 0.78, prog));
    var fPos = seikanInterpGeo(SEIKAN_GEO.UNDERSEA, lerp(0.84, 0.24, prog));
    var ang = sPos.ang;
    if (ang > Math.PI * 0.5) ang -= Math.PI;
    if (ang < -Math.PI * 0.5) ang += Math.PI;
    chunnelTrain(sPos.x - 24, sPos.y, 0.68, ang);
    seikanFreightTrain(fPos.x + 28, fPos.y, 0.74, ang);

    ctx.save();
    aralHaloText("注：共线段隧道内限速 160 km/h（2019 年起）", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout({ x: fPos.x + 28, y: fPos.y }, 1150, 240, "每天约 50 列货车", "新干线与货运共线运行 · 隧道内只能限速", KS2.gold, ease(seg(p, 0.06, 0.22)));
    ks2DepthHud({ label: "共线约束", value: "客货混跑", sub: "本州↔北海道货运生命线", progress01: prog, accent: KS2.gold });
    seikanChrome();
  };

  // 镜17：149.69-162.15s · 拉远交代 · 账单句落锤：三线同框（陆上金线+海底青线+海面飞机线）
  DRAW.seikan_s2_ledger_bill = function (p, t) {
    ks2Bg(p);
    dsdpDrawGeoPolyline(SEIKAN_GEO.LAND_S, 1.0, KS2.gold, 5.0);
    dsdpDrawGeoPolyline(SEIKAN_GEO.UNDERSEA, 1.0, KS2.cyan, 6.0);
    dsdpDrawGeoPolyline(SEIKAN_GEO.LAND_N, 1.0, KS2.gold, 5.0);
    var airSeg = [[140.72, 40.86], [140.69, 41.34], [140.66, 41.80]];
    dsdpDrawGeoPolyline(airSeg, 1.0, KS2.gold, 3.8, [12, 8]);

    var pMid = mapProject(SEIKAN_GEO.MID_DEEP);
    var aPos = seikanInterpGeo(airSeg, easeOutCubic(seg(p, 0.08, 0.84)));
    seikanPlane(aPos.x, aPos.y, 0.70, aPos.ang);
    seikanFreightTrain(pMid.x, pMid.y, 0.72, -1.35);

    // 顶部居中无卡账单落锤
    var ba = ease(seg(p, 0.08, 0.26));
    if (ba > 0.02) {
      ctx.save(); ctx.globalAlpha = ba;
      var billStr = "24 年 · 约 9,000 亿日元 · 34 条命";
      ctx.font = "900 36px " + FONT;
      var lw = Math.round(ctx.measureText(billStr).width * 0.76);
      aralHaloText(billStr, W / 2, 108, "900 36px " + FONT, KS2.ink, "center", "middle", 8.5, "rgba(252,249,242,0.95)");
      ctx.fillStyle = KS2.lineHalo; ctx.fillRect(Math.round((W - lw) / 2) - 2, 134, lw + 4, 6.5);
      ctx.fillStyle = KS2.gold; ctx.fillRect(Math.round((W - lw) / 2), 135.5, lw, 3.5);
      ctx.restore();
    }

    ks2Callout(pMid, 1140, 260, "不看台风脸色的陆路命脉", "这笔账要分开算：不是最快客运，而是全天候走廊", KS2.gold, ease(seg(p, 0.10, 0.28)));
    ks2DepthHud({ label: "账单落锤", value: "三线同框", sub: "客走天上 · 货穿海底", progress01: 1.0, accent: KS2.gold, locked: true });
    seikanChrome();
  };

  // 镜18（探针6）：162.15-172.69s · 拉远交代 · 闭环站队帧（本州—青线海底—北海道+飞机线+货车圆点+左右锚定）
  DRAW.seikan_s2_closing_loop = function (p, t) {
    ks2Bg(p);
    dsdpDrawGeoPolyline(SEIKAN_GEO.LAND_S, 1.0, KS2.gold, 5.2);
    dsdpDrawGeoPolyline(SEIKAN_GEO.TUNNEL_S, 1.0, KS2.gold, 5.2);
    dsdpDrawGeoPolyline(SEIKAN_GEO.UNDERSEA, 1.0, KS2.cyan, 6.2);
    dsdpDrawGeoPolyline(SEIKAN_GEO.TUNNEL_N, 1.0, KS2.gold, 5.2);
    dsdpDrawGeoPolyline(SEIKAN_GEO.LAND_N, 1.0, KS2.gold, 5.2);
    var airSeg = [[140.76, 40.92], [140.72, 41.36], [140.68, 41.80]];
    dsdpDrawGeoPolyline(airSeg, 1.0, KS2.gold, 3.8, [12, 8]);

    var pMid = mapProject(SEIKAN_GEO.MID_DEEP);
    var pAir = seikanInterpGeo(airSeg, 0.62);
    seikanPlane(pAir.x, pAir.y, 0.68, pAir.ang);
    seikanHeadingDot(pMid.x, pMid.y, 1.05, KS2.cyan, t);

    // 顶部居中无卡终局问句
    var qa = ease(seg(p, 0.03, 0.14));
    if (qa > 0.02) {
      ctx.save(); ctx.globalAlpha = qa;
      var qStr = "乘客归飞机 · 货物穿海底 · 你怎么算这笔账？";
      ctx.font = "900 36px " + FONT;
      var lw = Math.round(ctx.measureText(qStr).width * 0.74);
      aralHaloText(qStr, W / 2, 108, "900 36px " + FONT, KS2.ink, "center", "middle", 8.5, "rgba(252,249,242,0.95)");
      ctx.fillStyle = KS2.lineHalo; ctx.fillRect(Math.round((W - lw) / 2) - 2, 134, lw + 4, 6.5);
      ctx.fillStyle = KS2.gold; ctx.fillRect(Math.round((W - lw) / 2), 135.5, lw, 3.5);
      ctx.restore();
    }

    // 左右站队锚定（去白卡/OPTION卡，引线零交叉）
    var stA = ease(seg(p, 0.06, 0.20));
    ks2Callout(pMid, 140, 560, "生不逢时", "挖了 24 年 · 客流已被航空抢走", KS2.crimson, stA);
    ks2Callout({ x: pAir.x, y: pAir.y }, 1330, 560, "国家的保险", "不看台风脸色 · 每天扛起岛链货运", KS2.cyan, stA);

    ks2DepthHud({ label: "青函隧道闭环", value: "客空货海", sub: "津轻海峡全线一图看全", progress01: 1.0, accent: KS2.gold, locked: true });
    seikanChrome();
  };

  // ============================================================================
  // S02E06 《东京湾跨海公路 Aqua-Line》第二季新规则模块（统一引擎一处实现 · 2026-12-27）
  // 跟随主角：汽车（川崎→木更津，西→东左→右全期统一），中段盾构机接棒讲隧道施工
  // 状态色线：青线=9.6km海底隧道，金线=4.4km跨海大桥/已走完路径；海萤为两线交接点
  // ============================================================================
  var AQUA_GEO = {
    KAWASAKI:   [139.794, 35.518], // 川崎端浮岛入口
    KAZE:       [139.839, 35.489], // 风之塔（川崎人工岛）
    UMIHOTARU:  [139.874, 35.464], // 海萤人工岛（650m×100m）
    KISARAZU:   [139.923, 35.434], // 木更津金田东岸
    HANEDA:     [139.779, 35.549], // 羽田机场
    TUNNEL:     [[139.794, 35.518], [139.816, 35.504], [139.839, 35.489], [139.856, 35.477], [139.874, 35.464]],
    BRIDGE:     [[139.874, 35.464], [139.890, 35.454], [139.906, 35.444], [139.923, 35.434]],
    FULL:       [[139.794, 35.518], [139.816, 35.504], [139.839, 35.489], [139.856, 35.477], [139.874, 35.464], [139.890, 35.454], [139.906, 35.444], [139.923, 35.434]],
    OLD_BAY:    [[139.794, 35.518], [139.772, 35.610], [139.855, 35.650], [140.005, 35.655], [140.105, 35.595], [140.035, 35.500], [139.923, 35.434]],
    SHIP_LANE:  [[139.808, 35.355], [139.825, 35.435], [139.820, 35.505], [139.802, 35.580]],
    HANEDA_ARC: [[139.725, 35.575], [139.779, 35.549], [139.845, 35.524], [139.905, 35.505]]
  };

  function aquaChrome() {
    ctx.save();
    aralHaloText("超级工程 · 东京湾跨海公路", 72, 24, "900 20px " + FONT, KS2.ink, "left", "middle", 6.5, KS2.halo);
    aralHaloText("35.46°N, 139.87°E · TOKYO BAY AQUA-LINE", W - 72, 24, "800 18px Consolas,monospace", KS2.goldText, "right", "middle", 6.5, KS2.halo);
    ctx.restore();
  }

  // 写实通勤轿车顶视小模型（非卡通）
  function aquaCar(cx, cy, sc, angleRad, bodyCol) {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(angleRad || 0);
    ctx.scale(sc, sc);
    // 暖白外廓
    ctx.fillStyle = KS2.lineHalo;
    ctx.beginPath(); ctx.roundRect(-30, -16, 60, 32, 9); ctx.fill();
    // 车身（银白/琥珀金属漆+深色边线）
    ctx.fillStyle = bodyCol || "#F8FAFC"; ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 1.8;
    ctx.beginPath(); ctx.roundRect(-25, -11, 50, 22, 6); ctx.fill(); ctx.stroke();
    // 前挡风玻璃+后风挡+车顶线
    ctx.fillStyle = "#1E293B";
    ctx.beginPath(); ctx.roundRect(4, -8.5, 11, 17, 3); ctx.fill();
    ctx.beginPath(); ctx.roundRect(-16, -8, 8, 16, 2); ctx.fill();
    // 前车灯琥珀高光点
    ctx.fillStyle = KS2.goldHi;
    ctx.fillRect(22, -9, 3, 4); ctx.fillRect(22, 5, 3, 4);
    ctx.restore();
  }

  // 写实大型集装箱货轮顶视小模型（非卡通）
  function aquaCargoShip(cx, cy, sc, angleRad) {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(angleRad || 0);
    ctx.scale(sc, sc);
    ctx.fillStyle = KS2.lineHalo;
    ctx.beginPath();
    ctx.moveTo(64, 0); ctx.lineTo(42, -19); ctx.lineTo(-62, -19); ctx.lineTo(-62, 19); ctx.lineTo(42, 19);
    ctx.closePath(); ctx.fill();
    // 钢壳船体
    ctx.fillStyle = "#334155"; ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.moveTo(58, 0); ctx.lineTo(38, -14); ctx.lineTo(-56, -14); ctx.lineTo(-56, 14); ctx.lineTo(38, 14);
    ctx.closePath(); ctx.fill(); ctx.stroke();
    // 船尾白色驾驶台
    ctx.fillStyle = "#F8FAFC"; ctx.fillRect(-52, -11, 12, 22); ctx.strokeRect(-52, -11, 12, 22);
    // 集装箱货舱阵列
    var cols = ["#B45309", "#0F766E", "#991B1B", "#475569"];
    for (var i = 0; i < 4; i++) {
      ctx.fillStyle = cols[i];
      ctx.fillRect(-34 + i * 17, -10, 14, 9);
      ctx.fillStyle = cols[(i + 2) % 4];
      ctx.fillRect(-34 + i * 17, 1, 14, 9);
    }
    ctx.restore();
  }

  // 海萤人工岛写实定位锚点环
  function aquaUmiNode(pt, label) {
    ctx.save();
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pt.x, pt.y, 13, 0, 7); ctx.fill();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 3.6; ctx.stroke();
    ctx.fillStyle = KS2.cyan; ctx.beginPath(); ctx.arc(pt.x, pt.y, 6, 0, 7); ctx.fill();
    if (label) aralHaloText(label, pt.x, pt.y + 30, "900 20px " + FONT, KS2.ink, "center", "middle", 6.5, KS2.halo);
    ctx.restore();
  }

  // 镜1（探针1）：0.0-6.26s · 正俯视特写 · 异常物开场：海中央的人工岛海萤
  DRAW.aqua_s2_hook_island = function (p, t) {
    ks2Bg(p);
    var pUmi = mapProject(AQUA_GEO.UMIHOTARU);
    dsdpDrawGeoPolyline(AQUA_GEO.TUNNEL, 1.0, KS2.cyan, 5.2, [12, 8]);
    dsdpDrawGeoPolyline(AQUA_GEO.BRIDGE, 1.0, KS2.gold, 5.6);

    // 聚焦海萤人工岛脉冲环
    ctx.save();
    for (var i = 0; i < 2; i++) {
      var ph = (t * 0.55 + i * 0.5) % 1;
      ctx.globalAlpha = (1 - ph) * 0.85;
      ctx.strokeStyle = KS2.gold; ctx.lineWidth = 3.0;
      ctx.beginPath(); ctx.arc(pUmi.x, pUmi.y, 18 + ph * 56, 0, 7); ctx.stroke();
    }
    ctx.restore();
    aquaUmiNode(pUmi, "海萤人工岛");

    ks2Callout(pUmi, 1140, 235, "海中央的人工岛", "不是天然长出来的 · 是人硬填出来的", KS2.gold, ease(seg(p, 0.04, 0.18)));
    ks2DepthHud({ label: "东京湾中央", value: "人工岛海萤", sub: "35.46°N, 139.87°E", progress01: 0.64, accent: KS2.gold });
    aquaChrome();
  };

  // 镜2：6.26-15.45s · 正俯视特写 · 汽车驶过桥隧交接点：为什么先钻海底再上桥？
  DRAW.aqua_s2_hook_split = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.06, 0.86));
    dsdpDrawGeoPolyline(AQUA_GEO.TUNNEL, 1.0, KS2.cyan, 5.8, [14, 8]);
    dsdpDrawGeoPolyline(AQUA_GEO.BRIDGE, 1.0, KS2.gold, 6.0);

    var cPos = seikanInterpGeo(AQUA_GEO.FULL, lerp(0.28, 0.86, prog));
    aquaUmiNode(mapProject(AQUA_GEO.UMIHOTARU), "海萤");
    aquaCar(cPos.x, cPos.y, 0.96, cPos.ang);

    var pUmi = mapProject(AQUA_GEO.UMIHOTARU);
    ks2Callout(pUmi, 1130, 235, "海中央的人工岛，为什么？", "一半路在海底青线 · 一半路在桥面金线", KS2.cyan, ease(seg(p, 0.04, 0.18)));
    ks2DepthHud({ label: "路线状态", value: prog < 0.50 ? "海底隧道段" : "跨海大桥段", sub: "西青隧道 · 东金大桥", progress01: lerp(0.28, 0.86, prog), accent: prog < 0.50 ? KS2.cyan : KS2.gold });
    aquaChrome();
  };

  // 镜3：15.45-29.88s · 拉远交代 · 东京湾全景：川崎→木更津 15.1 公里 · 1997.12.18 通车
  DRAW.aqua_s2_overview_151 = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.06, 0.78));
    dsdpDrawGeoPolyline(AQUA_GEO.TUNNEL, Math.min(1, prog * 1.55), KS2.cyan, 5.6);
    if (prog > 0.55) {
      dsdpDrawGeoPolyline(AQUA_GEO.BRIDGE, (prog - 0.55) / 0.45, KS2.gold, 5.8);
    }
    var pKaw = mapProject(AQUA_GEO.KAWASAKI), pKis = mapProject(AQUA_GEO.KISARAZU), pUmi = mapProject(AQUA_GEO.UMIHOTARU);
    var cPos = seikanInterpGeo(AQUA_GEO.FULL, prog * 0.25);
    aquaCar(cPos.x, cPos.y, 0.84, cPos.ang);
    aquaUmiNode(pUmi, "");

    ctx.save();
    aralHaloText("川崎（神奈川）", pKaw.x - 20, pKaw.y - 26, "900 22px " + FONT, KS2.ink, "right", "middle", 6.8, KS2.halo);
    aralHaloText("木更津（千叶）", pKis.x + 20, pKis.y + 26, "900 22px " + FONT, KS2.ink, "left", "middle", 6.8, KS2.halo);
    aralHaloText("注：15.1 公里为跨海段口径（含两岸接线全线 23.7 公里）", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    var kmNow = (prog * 15.1).toFixed(1);
    ks2Callout(pUmi, 1110, 240, "川崎 → 木更津 · 15.1 公里", "1997.12.18 通车 · 直穿东京湾", KS2.gold, ease(seg(p, 0.06, 0.22)));
    ks2DepthHud({ label: "跨海里程", value: kmNow + " km", sub: "主角汽车川崎端起步", progress01: prog, accent: KS2.gold });
    aquaChrome();
  };

  // 镜4：29.88-41.34s · 沿路线平移跟随 · 状态对比：绕湾旧路灰线(+80km) vs 跨海直线(约15分钟)
  DRAW.aqua_s2_shortcut_80km = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.06, 0.84));
    // 北岸绕湾旧路灰虚线 vs 直线跨海青金线同框对比
    dsdpDrawGeoPolyline(AQUA_GEO.OLD_BAY, 1.0, "#64748B", 4.6, [12, 8]);
    dsdpDrawGeoPolyline(AQUA_GEO.TUNNEL, 1.0, KS2.cyan, 5.6);
    dsdpDrawGeoPolyline(AQUA_GEO.BRIDGE, 1.0, KS2.gold, 5.6);

    var cFast = seikanInterpGeo(AQUA_GEO.FULL, prog);
    var cSlow = seikanInterpGeo(AQUA_GEO.OLD_BAY, prog * 0.42);
    aquaCar(cFast.x, cFast.y, 0.86, cFast.ang, "#FBBF24");
    aquaCar(cSlow.x, cSlow.y, 0.72, cSlow.ang, "#94A3B8");

    var pTop = mapProject([139.94, 35.655]);
    ctx.save();
    aralHaloText("旧路绕湾 · 多跑约 80 公里", pTop.x, pTop.y - 26, "900 22px " + FONT, KS2.sub, "center", "middle", 6.8, KS2.halo);
    ctx.restore();

    ks2Callout({ x: cFast.x, y: cFast.y }, 1140, 240, "少跑约 80 公里", "穿湾只要约 15 分钟 · 千叶↔东京通勤线", KS2.gold, ease(seg(p, 0.06, 0.22)));
    ks2DepthHud({ label: "通勤对比", value: "约 15 分钟", sub: "直线穿湾 vs 绕行北岸", progress01: prog, accent: KS2.gold });
    aquaChrome();
  };

  // 镜5（探针2）：41.34-51.95s · 推近看细节 · 约束可视化：西半边大船航道挡桥，假想全桥虚影被撤掉
  DRAW.aqua_s2_ship_channel = function (p, t) {
    ks2Bg(p);
    var shipP = easeOutCubic(seg(p, 0.06, 0.85));
    // 西侧东京湾大船主航道暗红亮起
    dsdpDrawGeoPolyline(AQUA_GEO.SHIP_LANE, 1.0, KS2.crimson, 5.2, [14, 8]);
    // 假想全桥虚影前半段出现，被巨轮穿越后淡出撤掉，青线隧道在下方浮现
    var bridgeFade = 1 - ease(seg(p, 0.42, 0.76));
    if (bridgeFade > 0.02) {
      ctx.save(); ctx.globalAlpha = bridgeFade * 0.82;
      dsdpDrawGeoPolyline(AQUA_GEO.TUNNEL, 1.0, "#94A3B8", 6.0, [8, 8]);
      var pMid = mapProject([139.824, 35.498]);
      // 阻断红叉
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 8.4;
      ctx.beginPath(); ctx.moveTo(pMid.x - 24, pMid.y - 24); ctx.lineTo(pMid.x + 24, pMid.y + 24);
      ctx.moveTo(pMid.x + 24, pMid.y - 24); ctx.lineTo(pMid.x - 24, pMid.y + 24); ctx.stroke();
      ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 4.2; ctx.stroke();
      aralHaloText("假想全桥（挡航道被否）", pMid.x - 28, pMid.y + 46, "800 20px " + FONT, KS2.crimsonText, "right", "middle", 6.5, KS2.halo);
      ctx.restore();
    }
    // 青线改走水下
    var tunA = ease(seg(p, 0.48, 0.82));
    if (tunA > 0.02) {
      ctx.save(); ctx.globalAlpha = tunA;
      dsdpDrawGeoPolyline(AQUA_GEO.TUNNEL, 1.0, KS2.cyan, 5.8);
      ctx.restore();
    }
    var sPos = seikanInterpGeo(AQUA_GEO.SHIP_LANE, shipP);
    aquaCargoShip(sPos.x, sPos.y, 0.96, sPos.ang);

    ks2Callout({ x: sPos.x, y: sPos.y }, 1140, 240, "大船航道", "西半边进出港口船流密集 · 桥墩会卡死航道", KS2.crimson, ease(seg(p, 0.04, 0.18)));
    ks2DepthHud({ label: "空间约束 01", value: "禁修全桥", sub: "西侧航道迫使公路潜入海底", progress01: 0.30, accent: KS2.crimson });
    aquaChrome();
  };

  // 镜6：51.95-61.66s · 拉远交代 · 羽田航线限高 + 西隧东桥分工定型
  DRAW.aqua_s2_haneda_split = function (p, t) {
    ks2Bg(p);
    var airP = easeOutCubic(seg(p, 0.06, 0.78));
    dsdpDrawGeoPolyline(AQUA_GEO.TUNNEL, 1.0, KS2.cyan, 6.0);
    dsdpDrawGeoPolyline(AQUA_GEO.BRIDGE, 1.0, KS2.gold, 6.0);
    dsdpDrawGeoPolyline(AQUA_GEO.HANEDA_ARC, 1.0, KS2.crimson, 3.8, [12, 8]);

    var aPos = seikanInterpGeo(AQUA_GEO.HANEDA_ARC, airP);
    seikanPlane(aPos.x, aPos.y, 0.82, aPos.ang);
    var pHan = mapProject(AQUA_GEO.HANEDA), pUmi = mapProject(AQUA_GEO.UMIHOTARU);
    aquaUmiNode(pUmi, "海萤分界");
    ctx.save();
    aralHaloText("羽田机场航线限高", pHan.x + 18, pHan.y - 26, "900 20px " + FONT, KS2.crimsonText, "left", "middle", 6.5, KS2.halo);
    aralHaloText("西：水深船密 → 海底隧道", mapProject(AQUA_GEO.KAZE).x - 24, mapProject(AQUA_GEO.KAZE).y + 52, "900 22px " + FONT, KS2.cyan, "right", "middle", 6.8, KS2.halo);
    aralHaloText("东：水浅船少 → 跨海大桥", mapProject(AQUA_GEO.KISARAZU).x - 16, mapProject(AQUA_GEO.KISARAZU).y + 46, "900 22px " + FONT, KS2.goldText, "center", "middle", 6.8, KS2.halo);
    ctx.restore();

    ks2Callout(pUmi, 1140, 240, "西隧 · 东桥", "船与飞机共同画出的工程边界", KS2.cyan, ease(seg(p, 0.06, 0.22)));
    ks2DepthHud({ label: "方案定型", value: "西潜东架", sub: "9.6km 隧道 + 4.4km 大桥", progress01: 0.42, accent: KS2.cyan });
    aquaChrome();
  };

  // 镜7：61.66-66.75s · 推近看细节 · 剖面推演：最深处在海面下约60米，盾构机接棒主角
  DRAW.aqua_s2_depth_60m = function (p, t) {
    ks2Bg(p);
    var ySea = 290, yBed = 465, yTun = 635;
    var prog = easeOutCubic(seg(p, 0.06, 0.84));
    ctx.save();
    ctx.fillStyle = "rgba(3,105,161,0.22)"; ctx.fillRect(150, ySea, W - 300, yBed - ySea);
    ctx.fillStyle = "rgba(71,85,105,0.26)"; ctx.fillRect(150, yBed, W - 300, 240);
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 4.8;
    ctx.beginPath(); ctx.moveTo(150, ySea); ctx.lineTo(W - 150, ySea); ctx.stroke();
    ctx.strokeStyle = "#0284C7"; ctx.lineWidth = 2.4; ctx.stroke();
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 4.8;
    ctx.beginPath(); ctx.moveTo(150, yBed); ctx.lineTo(W - 150, yBed); ctx.stroke();
    ctx.strokeStyle = "#64748B"; ctx.lineWidth = 2.4; ctx.stroke();

    var xEnd = lerp(260, 1180, prog);
    ctx.lineCap = "round";
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 11.0;
    ctx.beginPath(); ctx.moveTo(220, yTun); ctx.lineTo(xEnd, yTun); ctx.stroke();
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 5.6; ctx.stroke();

    // 60米深度标尺全屏只出现这一次！
    var mx = 540;
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 4.6;
    ctx.beginPath(); ctx.moveTo(mx, ySea + 6); ctx.lineTo(mx, yTun - 6); ctx.stroke();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.4; ctx.stroke();
    aralHaloText("海面下约 60 米", mx + 20, (ySea + yTun) / 2, "900 24px " + FONT, KS2.goldText, "left", "middle", 7.0, KS2.halo);
    aralHaloText("东京湾海面", 180, ySea - 22, "800 20px " + FONT, KS2.ink, "left", "middle", 6.2, KS2.halo);
    aralHaloText("海床软泥层", 180, yBed + 28, "800 20px " + FONT, KS2.ink, "left", "middle", 6.2, KS2.halo);
    aralHaloText("注：海面—海床—隧道纵向比例压缩示意", 155, 790, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    chunnelTbm(xEnd, yTun, 0.90, 1, t, { sealed: true });
    ks2Callout({ x: mx, y: yTun }, 1140, 225, "海面下约 60 米", "盾构机接棒主角 · 潜入东京湾底软泥", KS2.cyan, ease(seg(p, 0.04, 0.18)));
    ks2DepthHud({ label: "隧道埋深", value: "约 60 m", sub: "海面至隧道最深处", progress01: 0.48, accent: KS2.cyan });
    aquaChrome();
  };

  // 镜8：66.75-74.20s · 推近看细节 · 八台超大直径盾构机（刀盘14.14米，每台重约3200吨）
  DRAW.aqua_s2_tbm_1414 = function (p, t) {
    ks2Bg(p);
    var cx = Math.round(W * 0.46), cy = 530;
    chunnelTbm(cx, cy, 1.52, 1, t, { sealed: true });

    // 刀盘直径 14.14m 标尺细线锚定刀盘高度
    var a = ease(seg(p, 0.08, 0.30));
    ctx.save(); ctx.globalAlpha = a;
    var rx = cx + 150;
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 4.6;
    ctx.beginPath(); ctx.moveTo(rx, cy - 44); ctx.lineTo(rx, cy + 44);
    ctx.moveTo(rx - 10, cy - 44); ctx.lineTo(rx + 10, cy - 44);
    ctx.moveTo(rx - 10, cy + 44); ctx.lineTo(rx + 10, cy + 44); ctx.stroke();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.4; ctx.stroke();
    aralHaloText("刀盘直径 14.14 米 · 单台约 3,200 吨", rx + 22, cy, "900 24px " + FONT, KS2.goldText, "left", "middle", 7.0, KS2.halo);
    ctx.restore();

    ks2Callout({ x: cx + 95, y: cy - 38 }, 1130, 240, "八台盾构 · 直径 14.14 米", "当时世界最大级泥水加压盾构机", KS2.cyan, ease(seg(p, 0.06, 0.22)));
    ks2DepthHud({ label: "掘进装备", value: "8 台盾构", sub: "单台重约 3,200 吨", progress01: 0.52, accent: KS2.cyan });
    aquaChrome();
  };

  // 镜9（探针3）：74.20-81.04s · 沿路线平移跟随 · 八台盾构从岸边和人工岛相向对挖接头
  DRAW.aqua_s2_dual_dig = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.06, 0.84));
    var pKaw = mapProject(AQUA_GEO.KAWASAKI), pKaz = mapProject(AQUA_GEO.KAZE), pUmi = mapProject(AQUA_GEO.UMIHOTARU);

    // 三点出发（川崎岸边、风之塔人工岛双向、海萤人工岛向西），相向生长至中点接头
    var pairs = [
      [pKaw, { x: lerp(pKaw.x, pKaz.x, 0.50 * prog), y: lerp(pKaw.y, pKaz.y, 0.50 * prog) }, 1],
      [pKaz, { x: lerp(pKaz.x, pKaw.x, 0.50 * prog), y: lerp(pKaz.y, pKaw.y, 0.50 * prog) }, -1],
      [pKaz, { x: lerp(pKaz.x, pUmi.x, 0.50 * prog), y: lerp(pKaz.y, pUmi.y, 0.50 * prog) }, 1],
      [pUmi, { x: lerp(pUmi.x, pKaz.x, 0.50 * prog), y: lerp(pUmi.y, pKaz.y, 0.50 * prog) }, -1]
    ];
    dsdpDrawGeoPolyline(AQUA_GEO.TUNNEL, 1.0, KS2.cyan, 4.0, [10, 8]);
    ctx.save(); ctx.lineCap = "round";
    pairs.forEach(function (pr) {
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 10.0;
      ctx.beginPath(); ctx.moveTo(pr[0].x, pr[0].y); ctx.lineTo(pr[1].x, pr[1].y); ctx.stroke();
      ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 5.2; ctx.stroke();
    });
    ctx.restore();
    // 绘出相向推进的两组主力盾构机（上方微偏留足净空，与下方岛屿标注零重叠）
    chunnelTbm(pairs[0][1].x - 10, pairs[0][1].y - 26, 0.48, 1, t, { sealed: true });
    chunnelTbm(pairs[3][1].x + 14, pairs[3][1].y - 24, 0.48, -1, t, { sealed: true });

    aquaUmiNode(pKaz, "");
    aquaUmiNode(pUmi, "");
    ctx.save();
    aralHaloText("风之塔岛", pKaz.x - 14, pKaz.y + 38, "900 20px " + FONT, KS2.ink, "right", "middle", 6.5, KS2.halo);
    aralHaloText("海萤岛", pUmi.x + 14, pUmi.y + 38, "900 20px " + FONT, KS2.ink, "left", "middle", 6.5, KS2.halo);
    ctx.restore();

    ks2Callout(pKaz, 1140, 235, "八台盾构对挖", "岸边 + 两座人工岛同时出发 · 海底接上头", KS2.cyan, ease(seg(p, 0.04, 0.18)));
    ks2DepthHud({ label: "隧道施工", value: "多点对挖", sub: "双向掘进 · 海底精准合龙", progress01: lerp(0.52, 0.62, prog), accent: KS2.cyan });
    aquaChrome();
  };

  // 镜10：81.04-86.73s · 推近看细节 · 约束可视化：软泥撑不住+海水往里压，刀盘前泥浆顶压层显形
  DRAW.aqua_s2_slurry_press = function (p, t) {
    ks2Bg(p);
    var cx = Math.round(W * 0.44), cy = 530;
    chunnelTbm(cx, cy, 1.38, 1, t, { sealed: true });

    // 刀盘前方泥水加压平衡室（青金泥浆承压弧）vs 外部软泥海水向内压箭头
    var ba = ease(seg(p, 0.06, 0.36));
    ctx.save(); ctx.globalAlpha = ba;
    var px = cx + 116;
    // 泥浆加压柱状顶压层
    var sg = ctx.createLinearGradient(px, cy, px + 95, cy);
    sg.addColorStop(0, "rgba(180,83,9,0.72)"); sg.addColorStop(1, "rgba(180,83,9,0.08)");
    ctx.fillStyle = sg;
    ctx.beginPath(); ctx.roundRect(px, cy - 52, 96, 104, 14); ctx.fill();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 3.2; ctx.stroke();

    // 外部海水高压箭头从右侧压向泥浆层
    for (var i = -1; i <= 1; i++) {
      var yy = cy + i * 34;
      var shift = ((t * 48) % 28);
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 5.4;
      ctx.beginPath(); ctx.moveTo(px + 230 - shift, yy); ctx.lineTo(px + 118 - shift * 0.3, yy); ctx.stroke();
      ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 2.8; ctx.stroke();
    }
    aralHaloText("泥浆加压顶住 →", px + 48, cy - 72, "900 20px " + FONT, KS2.goldText, "center", "middle", 6.5, KS2.halo);
    aralHaloText("← 软泥与海水压力", px + 245, cy, "900 22px " + FONT, KS2.crimsonText, "left", "middle", 6.8, KS2.halo);
    ctx.restore();

    ks2Callout({ x: px + 48, y: cy - 28 }, 1130, 235, "泥浆顶住软泥与海压", "泥水加压盾构平衡地层水压 · 防塌防涌", KS2.crimson, ease(seg(p, 0.06, 0.22)));
    ks2DepthHud({ label: "地质约束 02", value: "泥水平衡", sub: "软泥撑不住 · 靠压力顶住压力", progress01: 0.64, accent: KS2.crimson });
    aquaChrome();
  };

  // 镜11：86.73-99.81s · 推近看细节 · 风之塔（川崎人工岛）：给9.6公里隧道换气的肺
  DRAW.aqua_s2_kaze_tower = function (p, t) {
    ks2Bg(p);
    var pKaz = mapProject(AQUA_GEO.KAZE);
    dsdpDrawGeoPolyline(AQUA_GEO.TUNNEL, 1.0, KS2.cyan, 6.0);

    // 写实风之塔帆形双通风塔剖面徽章（大小双风帆塔+竖井连线接青线+气流上下交换箭头）
    ctx.save();
    ctx.translate(pKaz.x, pKaz.y);
    // 圆形人工岛混凝土护岸
    ctx.fillStyle = KS2.lineHalo; ctx.beginPath(); ctx.arc(0, 0, 44, 0, 7); ctx.fill();
    ctx.fillStyle = "#94A3B8"; ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 2.2;
    ctx.beginPath(); ctx.arc(0, 0, 38, 0, 7); ctx.fill(); ctx.stroke();
    // 标志性大风帆(90m)与小风帆(75m)通风塔剪影
    ctx.fillStyle = "#F8FAFC"; ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 1.8;
    ctx.beginPath(); ctx.moveTo(-20, 6); ctx.quadraticCurveTo(-18, -68, -4, -76); ctx.lineTo(2, 6); ctx.closePath(); ctx.fill(); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(6, 6); ctx.quadraticCurveTo(10, -48, 22, -54); ctx.lineTo(24, 6); ctx.closePath(); ctx.fill(); ctx.stroke();

    // 上下动态换气气流箭头（进鲜风青色向下 / 排尾气金色向上）
    for (var k = 0; k < 3; k++) {
      var ph = (t * 0.75 + k * 0.33) % 1;
      var yUp = lerp(-10, -125, ph);
      var yDn = lerp(-125, -10, ph);
      ctx.globalAlpha = 1 - Math.abs(ph - 0.5) * 1.8;
      ctx.fillStyle = KS2.goldHi; ctx.beginPath(); ctx.arc(-10, yUp, 5.0, 0, 7); ctx.fill();
      ctx.fillStyle = "#38BDF8"; ctx.beginPath(); ctx.arc(16, yDn, 5.0, 0, 7); ctx.fill();
    }
    ctx.globalAlpha = 1;
    aralHaloText("排尾气 ↑   ↓ 进新风", 2, -104, "900 20px " + FONT, KS2.ink, "center", "middle", 6.5, KS2.halo);
    ctx.restore();

    ks2Callout(pKaz, 1140, 240, "风之塔 · 换气", "不是观光塔 · 9.6 公里海底隧道的肺", KS2.cyan, ease(seg(p, 0.06, 0.22)));
    ks2DepthHud({ label: "隧道中段", value: "9.6 km 隧道", sub: "川崎人工岛通风竖井", progress01: 0.66, accent: KS2.cyan });
    aquaChrome();
  };

  // 镜12（探针4）：99.81-110.89s · 沿路线平移跟随 · 登上海萤（650×100米，桥隧换班 + 航拍实拍一插！）
  DRAW.aqua_s2_umihotaru_650 = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.06, 0.84));
    dsdpDrawGeoPolyline(AQUA_GEO.TUNNEL, 1.0, KS2.cyan, 6.0);
    dsdpDrawGeoPolyline(AQUA_GEO.BRIDGE, 1.0, KS2.gold, 6.0);

    var pUmi = mapProject(AQUA_GEO.UMIHOTARU);
    var cPos = seikanInterpGeo(AQUA_GEO.FULL, lerp(0.46, 0.72, prog));
    aquaUmiNode(pUmi, "");
    aquaCar(cPos.x, cPos.y, 0.94, cPos.ang, "#FBBF24");

    // 真实影像一插：海萤人工岛实拍航拍照（Wikimedia CC BY 4.0，清晰标注作者与协议，左侧避开字幕和HUD）
    var pa = ease(seg(p, 0.03, 0.15));
    if (pa > 0.02 && AQUA_UMI_IMG) {
      var px = 112, py = 395, pw = 490, ph = Math.round(pw * (AQUA_UMI_IMG.height / AQUA_UMI_IMG.width));
      ctx.save(); ctx.globalAlpha = pa;
      ctx.fillStyle = "rgba(11,25,44,0.90)";
      ctx.fillRect(px - 6, py - 6, pw + 12, ph + 44);
      ctx.drawImage(AQUA_UMI_IMG, px, py, pw, ph);
      ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.6;
      ctx.strokeRect(px - 6, py - 6, pw + 12, ph + 44);
      ctx.font = "700 15px " + FONT; ctx.fillStyle = "#F8FAFC";
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.fillText("实拍：海萤人工岛（Chihaya Sta · CC BY 4.0）", px + 4, py + ph + 19);
      ctx.restore();
    }

    ks2Callout(pUmi, 1140, 235, "海萤 · 桥隧换班", "长 650 米 · 宽 100 米 · 桥隧交接 + 海上服务区", KS2.gold, ease(seg(p, 0.04, 0.18)));
    ks2DepthHud({ label: "出海登岛", value: "青隧 → 金桥", sub: "主角汽车钻出海面驶上海萤", progress01: 0.72, accent: KS2.gold });
    aquaChrome();
  };

  // 镜13：110.89-122.77s · 沿路线平移跟随 · 4.4公里大桥展开，头顶海水变脚下海浪
  DRAW.aqua_s2_bridge_44 = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.06, 0.86));
    dsdpDrawGeoPolyline(AQUA_GEO.TUNNEL, 1.0, KS2.cyan, 4.8);
    dsdpDrawGeoPolyline(AQUA_GEO.BRIDGE, 1.0, KS2.gold, 6.4);

    var cPos = seikanInterpGeo(AQUA_GEO.BRIDGE, prog);
    // 桥下柔和海浪波纹提示（头顶海水变脚下海浪）
    ctx.save();
    for (var w = 0; w < 3; w++) {
      var wy = cPos.y + 42 + w * 18;
      ctx.strokeStyle = "rgba(252,249,242,0.65)"; ctx.lineWidth = 2.4;
      ctx.beginPath();
      ctx.moveTo(cPos.x - 70, wy + Math.sin(t * 2.5 + w) * 3);
      ctx.quadraticCurveTo(cPos.x, wy - 6, cPos.x + 70, wy + Math.cos(t * 2.5 + w) * 3);
      ctx.stroke();
    }
    ctx.restore();
    aquaCar(cPos.x, cPos.y, 0.96, cPos.ang, "#FBBF24");

    var kmNow = (9.6 + prog * 4.4).toFixed(1);
    ks2Callout({ x: cPos.x, y: cPos.y }, 1140, 235, "4.4 公里大桥", "头顶海水变脚下海浪 · 远眺整片东京湾", KS2.gold, ease(seg(p, 0.06, 0.22)));
    ks2DepthHud({ label: "跨海桥段", value: kmNow + " km", sub: "东侧水浅船少 · 桥面凌空展开", progress01: lerp(0.72, 0.95, prog), accent: KS2.gold });
    aquaChrome();
  };

  // 镜14：122.77-131.93s · 拉远交代 · 接上木更津陆地，里程走满15.1km，被船和飞机逼出来的
  DRAW.aqua_s2_kisarazu_end = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.06, 0.72));
    dsdpDrawGeoPolyline(AQUA_GEO.TUNNEL, 1.0, KS2.cyan, 5.8);
    dsdpDrawGeoPolyline(AQUA_GEO.BRIDGE, 1.0, KS2.gold, 5.8);
    dsdpDrawGeoPolyline(AQUA_GEO.SHIP_LANE, 1.0, KS2.crimson, 3.2, [10, 8]);
    dsdpDrawGeoPolyline(AQUA_GEO.HANEDA_ARC, 1.0, KS2.crimson, 3.2, [10, 8]);

    var pKis = mapProject(AQUA_GEO.KISARAZU), pUmi = mapProject(AQUA_GEO.UMIHOTARU);
    var cPos = seikanInterpGeo(AQUA_GEO.BRIDGE, lerp(0.65, 1.0, prog));
    aquaCar(cPos.x, cPos.y, 0.88, cPos.ang, "#FBBF24");
    aquaUmiNode(pUmi, "海萤");
    ctx.save();
    aralHaloText("木更津登陆", pKis.x + 22, pKis.y + 12, "900 22px " + FONT, KS2.goldText, "left", "middle", 6.8, KS2.halo);
    ctx.restore();

    ks2Callout(pKis, 1130, 235, "被船和飞机逼出来的", "一条路两种走法 · 不是炫技是空间约束", KS2.gold, ease(seg(p, 0.06, 0.22)));
    ks2DepthHud({ label: "全程抵达", value: "15.1 km", sub: "川崎 → 海萤 → 木更津全线走通", progress01: 1.0, accent: KS2.gold, locked: true });
    aquaChrome();
  };

  // 镜15（探针5）：131.93-142.76s · 推近看细节 · 造价约1.44万亿日元 · 开业单程5050日元贵到绕路
  DRAW.aqua_s2_cost_144t = function (p, t) {
    ks2Bg(p);
    // 绕湾灰线回亮示意“贵得很多人宁可绕路”
    var bayA = ease(seg(p, 0.24, 0.62));
    ctx.save(); ctx.globalAlpha = 0.35 + bayA * 0.65;
    dsdpDrawGeoPolyline(AQUA_GEO.OLD_BAY, 1.0, KS2.crimson, 4.6, [12, 8]);
    ctx.restore();
    dsdpDrawGeoPolyline(AQUA_GEO.TUNNEL, 1.0, KS2.cyan, 5.4);
    dsdpDrawGeoPolyline(AQUA_GEO.BRIDGE, 1.0, KS2.gold, 5.4);

    var pUmi = mapProject(AQUA_GEO.UMIHOTARU);
    aquaUmiNode(pUmi, "");
    var cOld = seikanInterpGeo(AQUA_GEO.OLD_BAY, easeOutCubic(seg(p, 0.20, 0.88)));
    aquaCar(cOld.x, cOld.y, 0.80, cOld.ang, "#94A3B8");

    ctx.save();
    aralHaloText("开业单程 5,050 日元 · 许多人宁可绕湾", W * 0.5, 785, "900 26px " + FONT, KS2.crimsonText, "center", "middle", 7.2, KS2.halo);
    aralHaloText("注：约 1.44 万亿日元含建设费口径（出处：MLIT / NEXCO）", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pUmi, 1130, 235, "造价约 1.44 万亿日元", "刚通车时小汽车单程 5,050 日元", KS2.crimson, ease(seg(p, 0.04, 0.18)));
    ks2DepthHud({ label: "账单证据点", value: "高价冷清", sub: "过海费太贵倒逼车流绕湾", progress01: 1.0, accent: KS2.crimson, locked: true });
    aquaChrome();
  };

  // 镜16：142.76-153.72s · 沿路线平移跟随 · 电子收费降到800日元，车流密度陡增周末拥堵
  DRAW.aqua_s2_toll_800 = function (p, t) {
    ks2Bg(p);
    dsdpDrawGeoPolyline(AQUA_GEO.TUNNEL, 1.0, KS2.cyan, 5.8);
    dsdpDrawGeoPolyline(AQUA_GEO.BRIDGE, 1.0, KS2.gold, 6.4);

    // 车流密度陡增：6 辆小车密集涌入跨海线（呈现周末拥堵）
    var dens = ease(seg(p, 0.08, 0.45));
    var nCars = Math.max(2, Math.round(2 + dens * 5));
    for (var i = 0; i < nCars; i++) {
      var u = (0.38 + i * 0.085 + p * 0.16) % 0.94;
      var pos = seikanInterpGeo(AQUA_GEO.FULL, u);
      aquaCar(pos.x, pos.y, 0.74, pos.ang, i % 2 === 0 ? "#FBBF24" : "#F8FAFC");
    }
    var pUmi = mapProject(AQUA_GEO.UMIHOTARU);
    aquaUmiNode(pUmi, "");
    ctx.save();
    aralHaloText("5,050 日元 → 800 日元（车流猛增）", W * 0.5, 785, "900 28px " + FONT, KS2.goldText, "center", "middle", 7.4, KS2.halo);
    aralHaloText("注：2009 年起 ETC 普通车 800 日元口径（现行周末分时收费另计）", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pUmi, 1140, 235, "800 日元后，周末堵", "电子收费大降价 · 这笔账要一辆车一辆车慢慢还", KS2.gold, ease(seg(p, 0.06, 0.22)));
    ks2DepthHud({ label: "定价转折", value: "周末拥堵", sub: "低价引流 · 车队排满海萤", progress01: 1.0, accent: KS2.gold });
    aquaChrome();
  };

  // 镜17：153.72-164.06s · 拉远交代 · 桥和隧道被迫握手的地方，省下时间留下几十年账单
  DRAW.aqua_s2_handshake_bill = function (p, t) {
    ks2Bg(p);
    dsdpDrawGeoPolyline(AQUA_GEO.OLD_BAY, 1.0, "#64748B", 3.6, [10, 8]);
    dsdpDrawGeoPolyline(AQUA_GEO.TUNNEL, 1.0, KS2.cyan, 6.0);
    dsdpDrawGeoPolyline(AQUA_GEO.BRIDGE, 1.0, KS2.gold, 6.0);

    var pUmi = mapProject(AQUA_GEO.UMIHOTARU);
    aquaUmiNode(pUmi, "海萤");

    var ba = ease(seg(p, 0.06, 0.22));
    if (ba > 0.02) {
      ctx.save(); ctx.globalAlpha = ba;
      var billStr = "省下绕湾时间 · 留下几十年通行费账单";
      ctx.font = "900 36px " + FONT;
      var lw = Math.round(ctx.measureText(billStr).width * 0.76);
      aralHaloText(billStr, W / 2, 108, "900 36px " + FONT, KS2.ink, "center", "middle", 8.5, "rgba(252,249,242,0.95)");
      ctx.fillStyle = KS2.lineHalo; ctx.fillRect(Math.round((W - lw) / 2) - 2, 134, lw + 4, 6.5);
      ctx.fillStyle = KS2.gold; ctx.fillRect(Math.round((W - lw) / 2), 135.5, lw, 3.5);
      ctx.restore();
    }

    ks2Callout(pUmi, 1130, 260, "桥和隧道被迫握手的地方", "这座岛不是奇观摆设 · 是工程妥协的支点", KS2.gold, ease(seg(p, 0.08, 0.24)));
    ks2DepthHud({ label: "账单落锤", value: "时间换费", sub: "西青隧道 · 海萤 · 东金大桥", progress01: 1.0, accent: KS2.gold, locked: true });
    aquaChrome();
  };

  // 镜18（探针6）：164.06-171.37s · 拉远交代 · 闭环站队帧（东京湾全景+青隧金桥+海萤居中+左右站队）
  DRAW.aqua_s2_closing_loop = function (p, t) {
    ks2Bg(p);
    dsdpDrawGeoPolyline(AQUA_GEO.OLD_BAY, 1.0, "#64748B", 3.8, [10, 8]);
    dsdpDrawGeoPolyline(AQUA_GEO.TUNNEL, 1.0, KS2.cyan, 6.2);
    dsdpDrawGeoPolyline(AQUA_GEO.BRIDGE, 1.0, KS2.gold, 6.2);

    var pKaw = mapProject(AQUA_GEO.KAWASAKI), pUmi = mapProject(AQUA_GEO.UMIHOTARU), pKis = mapProject(AQUA_GEO.KISARAZU);
    aquaUmiNode(pUmi, "海萤");

    var qa = ease(seg(p, 0.03, 0.14));
    if (qa > 0.02) {
      ctx.save(); ctx.globalAlpha = qa;
      var qStr = "每天通勤 · 你愿付费少跑 80 公里，还是绕路省钱？";
      ctx.font = "900 36px " + FONT;
      var lw = Math.round(ctx.measureText(qStr).width * 0.72);
      aralHaloText(qStr, W / 2, 108, "900 36px " + FONT, KS2.ink, "center", "middle", 8.5, "rgba(252,249,242,0.95)");
      ctx.fillStyle = KS2.lineHalo; ctx.fillRect(Math.round((W - lw) / 2) - 2, 134, lw + 4, 6.5);
      ctx.fillStyle = KS2.gold; ctx.fillRect(Math.round((W - lw) / 2), 135.5, lw, 3.5);
      ctx.restore();
    }

    var stA = ease(seg(p, 0.06, 0.20));
    ks2Callout(pUmi, 140, 560, "付费穿湾", "每天省下绕湾时间 · 直穿东京湾", KS2.cyan, stA);
    ks2Callout(mapProject([140.04, 35.55]), 1330, 560, "绕路省钱", "宁可多跑一段 · 把过海费省下来", KS2.crimson, stA);

    ks2DepthHud({ label: "东京湾闭环", value: "桥隧同框", sub: "青隧 · 海萤 · 金桥一图看全", progress01: 1.0, accent: KS2.gold, locked: true });
    aquaChrome();
  };

  // ============================================================================
  // S02E07 《三峡大坝 Three Gorges Dam》第二季新规则模块（统一引擎一处实现 · 2026-12-27）
  // 跟随主角：逆流而上的船（下游→上游，地图上右→左全期统一，地理真实方向不翻转）
  // 状态色线：金线=船已爬升的已证实路线；青线=水下路径（闸室充水、防洪水位带、水流进机组）
  // 进度指示：落差进度（0→113米）常驻左上角 HUD（y=72）只出现一次，与船体分离
  // ============================================================================
  var TGD_GEO = {
    // 严格对位 Esri 真实卫星影像中的三峡大坝轴线（NE→SW）、北岸双线五级船闸与左岸升船机真址！
    DAM_N:      [111.0102, 30.8296],
    DAM_MID:    [111.0033, 30.8231],
    DAM_S:      [110.9964, 30.8168],
    DAM_AXIS:   [[111.0102, 30.8296], [111.0033, 30.8231], [110.9964, 30.8168]],
    // 五级双线船闸路线（北岸真实山体开凿双线航槽，下游右 → 上游左）
    LOCK_ROUTE: [
      [111.0390, 30.8315],
      [111.0285, 30.8325],
      [111.0218, 30.8354], // 第1级（东端）
      [111.0180, 30.8371], // 第2级
      [111.0142, 30.8388], // 第3级
      [111.0104, 30.8405], // 第4级
      [111.0066, 30.8422], // 第5级（西端）
      [110.9985, 30.8458],
      [110.9860, 30.8480]
    ],
    LOCK_STEPS: [
      [111.0218, 30.8354],
      [111.0180, 30.8371],
      [111.0142, 30.8388],
      [111.0104, 30.8405],
      [111.0066, 30.8422]
    ],
    // 升船机路线（紧邻左岸大坝北端，下游SE → 上游NW真实直道）
    LIFT_ROUTE: [
      [111.0255, 30.8240],
      [111.0170, 30.8270],
      [111.0112, 30.8300], // 升船机承船厢塔楼真址
      [111.0065, 30.8328],
      [110.9960, 30.8365]
    ],
    LIFT_TOWER: [111.0112, 30.8300],
    DOWNSTREAM: [[111.0550, 30.8180], [111.0340, 30.8210], [111.0165, 30.8195], [111.0045, 30.8225]],
    UPSTREAM:   [[111.0010, 30.8238], [110.9780, 30.8360], [110.9350, 30.8400], [110.8800, 30.8550], [110.8000, 30.8750], [110.7100, 30.9000]],
    TURBINE_FLOW: [
      [[110.9940, 30.8265], [111.0048, 30.8256], [111.0160, 30.8246]],
      [[110.9910, 30.8220], [111.0025, 30.8215], [111.0140, 30.8210]],
      [[110.9890, 30.8180], [111.0002, 30.8178], [111.0115, 30.8175]]
    ],
    YICHANG:    [111.2750, 30.7100],
    XILING:     [110.9150, 30.8460],
    ZIGUI:      [110.9760, 30.8280]
  };

  function tgdChrome() {
    ctx.save();
    aralHaloText("超级工程 · 三峡大坝", 72, 24, "900 20px " + FONT, KS2.ink, "left", "middle", 6.5, KS2.halo);
    aralHaloText("30.823°N, 111.003°E · THREE GORGES DAM", W - 72, 24, "800 18px Consolas,monospace", KS2.goldText, "right", "middle", 6.5, KS2.halo);
    ctx.restore();
  }

  // 写实内河货轮/客船顶视小模型（非卡通，默认船头朝左逆流）
  function tgdShip(cx, cy, sc, angleRad, isSmall) {
    ctx.save();
    ctx.translate(cx, cy);
    ctx.rotate(angleRad != null ? angleRad : Math.PI);
    ctx.scale(sc, sc);
    var len = isSmall ? 34 : 52;
    var hw = isSmall ? 10 : 14;
    // 暖白外廓防融底图
    ctx.fillStyle = KS2.lineHalo;
    ctx.beginPath();
    ctx.moveTo(len + 6, 0); ctx.lineTo(len * 0.55, -(hw + 4)); ctx.lineTo(-len - 4, -(hw + 4));
    ctx.lineTo(-len - 4, hw + 4); ctx.lineTo(len * 0.55, hw + 4); ctx.closePath(); ctx.fill();
    // 钢壳船体
    ctx.fillStyle = isSmall ? "#0F766E" : "#334155";
    ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 1.8;
    ctx.beginPath();
    ctx.moveTo(len, 0); ctx.lineTo(len * 0.52, -hw); ctx.lineTo(-len, -hw);
    ctx.lineTo(-len, hw); ctx.lineTo(len * 0.52, hw); ctx.closePath(); ctx.fill(); ctx.stroke();
    // 船尾白色上层建筑驾驶台
    ctx.fillStyle = "#F8FAFC";
    ctx.fillRect(-len + 4, -(hw - 3), isSmall ? 12 : 16, (hw - 3) * 2);
    ctx.strokeRect(-len + 4, -(hw - 3), isSmall ? 12 : 16, (hw - 3) * 2);
    // 货舱盖（金色强调货船质感）
    if (!isSmall) {
      ctx.fillStyle = "#B45309";
      ctx.fillRect(-len + 24, -(hw - 4), 22, (hw - 4) * 2);
      ctx.fillStyle = "#D97706";
      ctx.fillRect(-len + 50, -(hw - 4), 20, (hw - 4) * 2);
    } else {
      ctx.fillStyle = "#E2E8F0";
      ctx.fillRect(-len + 20, -(hw - 3.5), 24, (hw - 3.5) * 2);
    }
    ctx.restore();
  }

  function tgdDrawDamHighlight(lw) {
    dsdpDrawGeoPolyline(TGD_GEO.DAM_AXIS, 1.0, "#F8FAFC", (lw || 7) + 4);
    dsdpDrawGeoPolyline(TGD_GEO.DAM_AXIS, 1.0, "#334155", lw || 7);
  }

  // 镜1（探针1）：0.0-8.65s · 正俯视特写 · 异常物开场：船面对坝墙，问句「船如何爬上40层楼？」
  DRAW.tgd_s2_hook = function (p, t) {
    ks2Bg(p);
    tgdDrawDamHighlight(6);
    var pDam = mapProject(TGD_GEO.DAM_MID);
    var pEntry = mapProject([111.0155, 30.8195]);
    var pStart = mapProject([111.0225, 30.8195]);
    // 金线起点亮起（下游开阔江面右端出发，指向大坝方向）
    var gProg = easeOutCubic(seg(p, 0.12, 0.72));
    dsdpDrawGeoPolyline([[111.0245, 30.8195], [111.0155, 30.8195]], gProg, KS2.gold, 5.5);

    // 船圆点脉冲+写实船体在下游开阔江面就位（船头朝左面对坝墙）
    ctx.save();
    for (var i = 0; i < 2; i++) {
      var ph = (t * 0.6 + i * 0.5) % 1;
      ctx.globalAlpha = (1 - ph) * 0.80;
      ctx.strokeStyle = KS2.gold; ctx.lineWidth = 3.0;
      ctx.beginPath(); ctx.arc(pEntry.x, pEntry.y, 18 + ph * 48, 0, 7); ctx.stroke();
    }
    ctx.restore();
    tgdShip(lerp(pStart.x, pEntry.x, gProg), lerp(pStart.y, pEntry.y, gProg), 1.05, Math.PI, false);

    ks2Callout(pDam, 1140, 235, "船如何爬上 40 层楼？", "前方是一堵横在长江上的混凝土墙", KS2.gold, ease(seg(p, 0.05, 0.22)));
    ks2DepthHud({ label: "落差进度", value: "0 m", sub: "下游江面就位 · 面向坝墙", progress01: 0.0, accent: KS2.gold });
    tgdChrome();
  };

  // 镜2：8.65-15.28s · 推近看细节 · 无坡道 · 不能绕行（约束先行）
  DRAW.tgd_s2_no_ramp = function (p, t) {
    ks2Bg(p);
    tgdDrawDamHighlight(7);
    var pDam = mapProject(TGD_GEO.DAM_MID);
    var pShip = mapProject([111.0135, 30.8195]);
    tgdShip(pShip.x, pShip.y, 1.10, Math.PI, false);

    // 约束可视化：船前方被大坝红线截停（无坡道 / 不能绕行）
    var ca = ease(seg(p, 0.08, 0.30));
    if (ca > 0.02) {
      ctx.save(); ctx.globalAlpha = ca;
      var pN = mapProject(TGD_GEO.DAM_N), pS = mapProject(TGD_GEO.DAM_S);
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 10; ctx.lineCap = "round";
      ctx.beginPath(); ctx.moveTo(pN.x, pN.y); ctx.lineTo(pS.x, pS.y); ctx.stroke();
      ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 4.6; ctx.setLineDash([14, 9]);
      ctx.beginPath(); ctx.moveTo(pN.x, pN.y); ctx.lineTo(pS.x, pS.y); ctx.stroke();
      ctx.setLineDash([]);
      var bx1 = pDam.x + 25, by1 = pDam.y - 125;
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 8;
      ctx.beginPath(); ctx.moveTo(bx1 - 14, by1 - 14); ctx.lineTo(bx1 + 14, by1 + 14);
      ctx.moveTo(bx1 + 14, by1 - 14); ctx.lineTo(bx1 - 14, by1 + 14); ctx.stroke();
      ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 4;
      ctx.beginPath(); ctx.moveTo(bx1 - 14, by1 - 14); ctx.lineTo(bx1 + 14, by1 + 14);
      ctx.moveTo(bx1 + 14, by1 - 14); ctx.lineTo(bx1 - 14, by1 + 14); ctx.stroke();
      ctx.restore();
    }

    ks2Callout(pDam, 1140, 240, "无坡道 · 不能绕行", "船要去上游 · 只能一级一级升上去", KS2.crimson, ease(seg(p, 0.06, 0.22)));
    ks2DepthHud({ label: "落差进度", value: "0 / 113 m", sub: "大坝阻断直行航道", progress01: 0.0, accent: KS2.crimson });
    tgdChrome();
  };

  // 镜3：15.28-27.98s · 拉远交代 · 湖北宜昌三斗坪，全长2335米（宜昌/西陵峡锚点）
  DRAW.tgd_s2_sandouping = function (p, t) {
    ks2Bg(p);
    dsdpDrawGeoPolyline(TGD_GEO.UPSTREAM, 1.0, KS2.cyan, 4.5);
    dsdpDrawGeoPolyline(TGD_GEO.DOWNSTREAM, 1.0, KS2.gold, 4.5);
    tgdDrawDamHighlight(7);

    var pDam = mapProject(TGD_GEO.DAM_MID);
    var pXil = mapProject(TGD_GEO.XILING);
    var pYic = mapProject(TGD_GEO.YICHANG);
    ctx.save();
    aralHaloText("← 上游 · 西陵峡", clamp(pXil.x, 180, 760), clamp(pXil.y - 36, 200, 740), "900 22px " + FONT, KS2.cyanHi, "center", "middle", 7.0, KS2.halo);
    aralHaloText("下游 · 宜昌 →", clamp(pYic.x, 1160, 1720), clamp(pYic.y - 24, 240, 780), "900 22px " + FONT, KS2.goldText, "center", "middle", 7.0, KS2.halo);
    aralHaloText("湖北宜昌三斗坪 · 混凝土重力坝", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    tgdShip(pDam.x + 88, pDam.y + 8, 0.85, Math.PI, false);
    ks2Callout(pDam, 1130, 235, "三斗坪 · 全长 2335 米", "混凝土重力坝横贯长江 · 切开上下游", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "落差进度", value: "0 m", sub: "宜昌三斗坪定位", progress01: 0.02, accent: KS2.gold });
    tgdChrome();
  };

  // 镜4（探针2）：27.98-40.78s · 推近看细节 · 185是高程 · 坝高181米 · 最大落差113米（右→左同向剖面示意）
  DRAW.tgd_s2_elevation_185 = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.04, 0.52));

    // 清晰无白卡剖面示意（方向与地图严格统一：左=上游水库175m，中=混凝土大坝185m高程/181m坝高，右=下游江面62m）
    var baseX0 = 260, baseX1 = 1660, seaY = 790;
    var damX = 960, damW = 110;
    var yCrest = 365;  // 185m 海拔高程
    var yBase = 776;   // 坝基 4m 海拔（坝高181m）
    var yUp = 398;     // 上游正常蓄水位 175m
    var yDn = 655;     // 下游江面 62m（最大落差113m）

    ctx.save();
    // 极轻半透明暗雾衬底（仅在剖面带，透出真实卫星底图，绝非白卡）
    ctx.fillStyle = "rgba(11,25,44,0.34)";
    ctx.beginPath(); ctx.roundRect(220, 320, 1480, 505, 10); ctx.fill();

    // 海平面基准虚线
    ctx.strokeStyle = "rgba(248,250,252,0.75)"; ctx.lineWidth = 2.2; ctx.setLineDash([10, 8]);
    ctx.beginPath(); ctx.moveTo(baseX0, seaY); ctx.lineTo(baseX1, seaY); ctx.stroke();
    ctx.setLineDash([]);
    aralHaloText("海平面基准（0 m）", baseX0 + 16, seaY - 18, "800 18px " + FONT, KS2.ink, "left", "middle", 6.5, KS2.halo);

    // 左侧上游水库水体（青蓝半透）
    ctx.fillStyle = "rgba(12,94,116,0.52)";
    ctx.fillRect(baseX0, yUp, damX - damW * 0.5 - baseX0, seaY - yUp);
    ctx.strokeStyle = "#38BDF8"; ctx.lineWidth = 4.0;
    ctx.beginPath(); ctx.moveTo(baseX0, yUp); ctx.lineTo(damX - damW * 0.5, yUp); ctx.stroke();
    aralHaloText("上游水库", baseX0 + 230, yUp - 24, "900 24px " + FONT, KS2.ink, "center", "middle", 7.0, KS2.halo);

    // 右侧下游江面（琥珀/暖蓝对比）
    ctx.fillStyle = "rgba(3,105,161,0.44)";
    ctx.fillRect(damX + damW * 0.5, yDn, baseX1 - (damX + damW * 0.5), seaY - yDn);
    ctx.strokeStyle = KS2.goldHi; ctx.lineWidth = 4.0;
    ctx.beginPath(); ctx.moveTo(damX + damW * 0.5, yDn); ctx.lineTo(baseX1, yDn); ctx.stroke();
    aralHaloText("下游江面", baseX1 - 240, yDn - 24, "900 24px " + FONT, KS2.ink, "center", "middle", 7.0, KS2.halo);

    // 中央混凝土重力坝梯形剖面
    ctx.fillStyle = "#CBD5E1"; ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 2.6;
    ctx.beginPath();
    ctx.moveTo(damX - 30, yCrest); ctx.lineTo(damX + 26, yCrest);
    ctx.lineTo(damX + 76, yBase); ctx.lineTo(damX - 58, yBase);
    ctx.closePath(); ctx.fill(); ctx.stroke();

    // 竖向标尺：左侧坝高 181m，右侧最大落差 113m
    var drawDim = function (x, y1, y2, col, txt, align) {
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 6;
      ctx.beginPath(); ctx.moveTo(x, y1); ctx.lineTo(x, y2); ctx.stroke();
      ctx.strokeStyle = col; ctx.lineWidth = 3.2;
      ctx.beginPath(); ctx.moveTo(x, y1); ctx.lineTo(x, y2); ctx.stroke();
      ctx.beginPath(); ctx.moveTo(x - 10, y1); ctx.lineTo(x + 10, y1);
      ctx.moveTo(x - 10, y2); ctx.lineTo(x + 10, y2); ctx.stroke();
      aralHaloText(txt, align === "left" ? x + 16 : x - 16, (y1 + y2) * 0.5, "900 24px " + FONT, col === KS2.crimson ? KS2.crimsonText : KS2.ink, align, "middle", 7.2, KS2.halo);
    };
    if (prog > 0.12) drawDim(damX - 96, yCrest, yBase, KS2.cyan, "最大坝高 181 米", "right");
    if (prog > 0.26) drawDim(damX + 115, yUp, yDn, KS2.crimson, "最大落差 113 米", "left");

    // 坝顶 185 米高程横标
    aralHaloText("坝顶高程 185 米（海拔）", damX, yCrest - 26, "900 24px " + FONT, KS2.goldText, "center", "middle", 7.2, KS2.halo);
    aralHaloText("注：剖面示意，非实测比例 · 出处：界面新闻/三峡工程公开数据", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    // 右侧下游画主角船头朝左面对113米落差
    tgdShip(baseX1 - 170, yDn - 4, 0.85, Math.PI, false);

    ks2Callout({ x: damX, y: yCrest }, 1130, 170, "185 是高程 · 坝高 181 米", "185 离海平面 · 上下游最大落差 113 米", KS2.cyan, ease(seg(p, 0.04, 0.18)));
    ks2DepthHud({ label: "目标落差", value: "113 m", sub: "约 40 层楼高度差", progress01: 0.0, accent: KS2.cyan });
    tgdChrome();
  };

  // 镜5：40.78-50.81s · 沿路线平移跟随 · 第一级闸室关门充水，船被托高
  DRAW.tgd_s2_lock_step1 = function (p, t) {
    ks2Bg(p);
    var enterP = easeOutCubic(seg(p, 0.04, 0.42));
    var fillP = easeOutCubic(seg(p, 0.40, 0.88));
    // 船从下游驶入第一级闸室
    var route1 = [TGD_GEO.LOCK_ROUTE[0], TGD_GEO.LOCK_ROUTE[1], TGD_GEO.LOCK_ROUTE[2]];
    dsdpDrawGeoPolyline(route1, enterP, KS2.gold, 5.6);
    var pL1 = mapProject(TGD_GEO.LOCK_STEPS[0]);
    var sPos = seikanInterpGeo(route1, enterP);

    // 闸室框体 + 水下青线充水脉动
    ctx.save();
    ctx.translate(pL1.x, pL1.y);
    // 闸室轮廓（平行航道）
    ctx.fillStyle = "rgba(12,94,116," + (0.28 + 0.42 * fillP).toFixed(2) + ")";
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 5;
    ctx.strokeRect(-72, -26, 144, 52);
    ctx.fillRect(-72, -26, 144, 52);
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 2.6;
    ctx.strokeRect(-72, -26, 144, 52);
    // 充水水下青线波纹（从左侧高位灌入）
    if (fillP > 0.05) {
      for (var k = 0; k < 3; k++) {
        var ph = (t * 0.9 + k * 0.33) % 1;
        var wx = lerp(-66, 54, ph);
        ctx.globalAlpha = (1 - Math.abs(ph - 0.5) * 1.8) * 0.9;
        ctx.fillStyle = "#38BDF8";
        ctx.beginPath(); ctx.arc(wx, -8 + (k % 2) * 16, 4.5, 0, 7); ctx.fill();
      }
      ctx.globalAlpha = 1;
      // 关门标志（右侧下游闸门合拢）
      ctx.strokeStyle = KS2.goldHi; ctx.lineWidth = 5;
      ctx.beginPath(); ctx.moveTo(72, -26); ctx.lineTo(72, 26); ctx.stroke();
    }
    ctx.restore();

    // 船在闸室内随充水微微抬升感（放大 1.0 → 1.12 表现水涨船高）
    tgdShip(sPos.x, sPos.y, lerp(0.88, 1.04, fillP), Math.PI, false);

    var curM = Math.round(lerp(0, 22, fillP));
    ks2Callout(pL1, 1130, 240, "第一级闸室 · 充水", "关门开阀 · 水位涨多少，船就被托高多少", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "落差进度", value: curM + " / 113 m", sub: "第 1 级闸室充水抬升", progress01: curM / 113, accent: KS2.cyan });
    tgdChrome();
  };

  // 镜6（探针3）：50.81-61.02s · 沿路线平移跟随 · 五级船闸连排像楼梯，2–3小时，金线逐级生长
  DRAW.tgd_s2_five_locks = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.05, 0.88));
    // 五级船闸底轨（青线未到 + 金线已爬升）
    dsdpDrawGeoPolyline(TGD_GEO.LOCK_ROUTE, 1.0, KS2.cyan, 4.4, [8, 7]);
    dsdpDrawGeoPolyline(TGD_GEO.LOCK_ROUTE, lerp(0.24, 0.88, prog), KS2.gold, 6.2);

    // 五级闸室逐级点亮
    for (var i = 0; i < TGD_GEO.LOCK_STEPS.length; i++) {
      var pt = mapProject(TGD_GEO.LOCK_STEPS[i]);
      var lit = prog >= i * 0.20;
      ctx.save();
      ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pt.x, pt.y, 13, 0, 7); ctx.fill();
      ctx.fillStyle = lit ? KS2.gold : KS2.cyan;
      ctx.beginPath(); ctx.arc(pt.x, pt.y, 8, 0, 7); ctx.fill();
      aralHaloText((i + 1) + "级", pt.x, pt.y - 26, "900 18px " + FONT, lit ? KS2.goldText : KS2.cyanHi, "center", "middle", 6.0, KS2.halo);
      ctx.restore();
    }

    var sPos = seikanInterpGeo(TGD_GEO.LOCK_ROUTE, lerp(0.24, 0.86, prog));
    tgdShip(sPos.x, sPos.y, 0.92, Math.PI, false);

    ctx.save();
    aralHaloText("注：双线五级船闸全长 6.4 公里（主体 1.6 公里），单个闸室 280×34 米", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    var curM = Math.round(lerp(22, 102, prog));
    ks2Callout({ x: sPos.x, y: sPos.y }, 1130, 235, "五级船闸 · 约 2–3 小时", "五级闸室连排 · 船像走楼梯逐级跨过落差", KS2.gold, ease(seg(p, 0.04, 0.18)));
    ks2DepthHud({ label: "落差进度", value: curM + " / 113 m", sub: "五级船闸逐级爬升中", progress01: curM / 113, accent: KS2.gold });
    tgdChrome();
  };

  // 镜7：61.02-72.59s · 推近看细节 · 升船机像电梯，连船带水托起（真实影像一插）
  DRAW.tgd_s2_shiplift = function (p, t) {
    ks2Bg(p);
    tgdDrawDamHighlight(7);
    dsdpDrawGeoPolyline(TGD_GEO.LIFT_ROUTE, 1.0, KS2.cyan, 5.4);
    var pLift = mapProject(TGD_GEO.LIFT_TOWER);

    // 真实影像一插：三峡升船机实拍（Wikimedia CC BY-SA 4.0，清晰标注作者与协议，左侧避开字幕与HUD）
    var pa = ease(seg(p, 0.03, 0.15));
    if (pa > 0.02 && TGD_LIFT_IMG) {
      var px = 112, py = 365, pw = 480, ph = Math.round(pw * (TGD_LIFT_IMG.height / TGD_LIFT_IMG.width));
      ctx.save(); ctx.globalAlpha = pa;
      ctx.fillStyle = "rgba(11,25,44,0.90)";
      ctx.fillRect(px - 6, py - 6, pw + 12, ph + 44);
      ctx.drawImage(TGD_LIFT_IMG, px, py, pw, ph);
      ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 2.6;
      ctx.strokeRect(px - 6, py - 6, pw + 12, ph + 44);
      ctx.font = "700 15px " + FONT; ctx.fillStyle = "#F8FAFC";
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.fillText("实拍：三峡升船机（risastla · CC BY-SA 4.0）", px + 4, py + ph + 19);
      ctx.restore();
    }

    // 升船机定位环 + 小船（3000吨级）
    var sPos = seikanInterpGeo(TGD_GEO.LIFT_ROUTE, lerp(0.18, 0.60, easeOutCubic(seg(p, 0.08, 0.85))));
    tgdShip(sPos.x, sPos.y, 0.90, Math.PI, true);

    ctx.save();
    aralHaloText("注：2016 年 9 月 18 日试通航 · 承船厢加水总重约 1.55 万吨", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pLift, 1130, 235, "升船机 · 连船带水", "像一部巨型电梯 · 3000 吨级船舶直提过坝", KS2.cyan, ease(seg(p, 0.04, 0.18)));
    ks2DepthHud({ label: "垂直提升", value: "最高 113 m", sub: "3000 吨级船舶电梯方案", progress01: 0.92, accent: KS2.cyan });
    tgdChrome();
  };

  // 镜8（探针4）：72.59-84.34s · 拉远交代 · 电梯40分钟 / 楼梯2–3小时（承船厢上限拍成约束）
  DRAW.tgd_s2_lift_vs_lock = function (p, t) {
    ks2Bg(p);
    tgdDrawDamHighlight(6);
    var prog = easeOutCubic(seg(p, 0.06, 0.86));
    // 上方五级船闸金线 vs 下方升船机青线同框
    dsdpDrawGeoPolyline(TGD_GEO.LOCK_ROUTE, 1.0, KS2.gold, 5.8);
    dsdpDrawGeoPolyline(TGD_GEO.LIFT_ROUTE, 1.0, KS2.cyan, 5.2);

    // 小船快速通过升船机
    var smallPos = seikanInterpGeo(TGD_GEO.LIFT_ROUTE, Math.min(1.0, prog * 1.35));
    tgdShip(smallPos.x, smallPos.y, 0.82, Math.PI, true);

    // 大船受承船厢上限约束（红叉挡在升船机入口），被引回北侧五级船闸金线
    var bigPos = seikanInterpGeo(TGD_GEO.LOCK_ROUTE, lerp(0.10, 0.56, prog));
    tgdShip(bigPos.x, bigPos.y, 0.98, Math.PI, false);

    var pLiftIn = mapProject(TGD_GEO.LIFT_ROUTE[1]);
    ctx.save();
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 7;
    ctx.beginPath(); ctx.moveTo(pLiftIn.x - 11, pLiftIn.y - 11); ctx.lineTo(pLiftIn.x + 11, pLiftIn.y + 11);
    ctx.moveTo(pLiftIn.x + 11, pLiftIn.y - 11); ctx.lineTo(pLiftIn.x - 11, pLiftIn.y + 11); ctx.stroke();
    ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 3.6;
    ctx.beginPath(); ctx.moveTo(pLiftIn.x - 11, pLiftIn.y - 11); ctx.lineTo(pLiftIn.x + 11, pLiftIn.y + 11);
    ctx.moveTo(pLiftIn.x + 11, pLiftIn.y - 11); ctx.lineTo(pLiftIn.x - 11, pLiftIn.y + 11); ctx.stroke();
    aralHaloText("承船厢有限 · 大船退回船闸", pLiftIn.x + 16, pLiftIn.y + 42, "900 20px " + FONT, KS2.crimsonText, "left", "middle", 6.8, KS2.halo);
    aralHaloText("五级船闸 · 约 2–3 小时", bigPos.x, bigPos.y - 44, "900 21px " + FONT, KS2.goldText, "center", "middle", 6.8, KS2.halo);
    ctx.restore();

    ks2Callout(mapProject(TGD_GEO.LIFT_TOWER), 1120, 225, "电梯 40 分钟 / 楼梯 2–3 小时", "时间，就是航运先付的账", KS2.gold, ease(seg(p, 0.05, 0.18)));
    ks2DepthHud({ label: "航运约束", value: "大船爬楼", sub: "小船走电梯 · 大船队走五级闸", progress01: 0.72, accent: KS2.gold });
    tgdChrome();
  };

  // 镜9：84.34-94.49s · 拉远交代 · 正常蓄水位175米，库容393亿，防洪库容221.5亿
  DRAW.tgd_s2_flood_cap = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.06, 0.84));
    // 上游水库青线水位带随库容高亮扩展
    dsdpDrawGeoPolyline(TGD_GEO.UPSTREAM, prog, "#0284C7", 18.0);
    dsdpDrawGeoPolyline(TGD_GEO.UPSTREAM, prog, KS2.cyan, 6.0);
    tgdDrawDamHighlight(7);

    var pRes = mapProject([110.900, 30.848]);
    ctx.save();
    aralHaloText("正常蓄水位 175 米 · 总库容 393 亿立方米", W * 0.5, 780, "900 26px " + FONT, KS2.ink, "center", "middle", 7.2, KS2.halo);
    aralHaloText("出处：中国工程院三峡水利枢纽公开水文口径", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pRes, 1110, 235, "防洪库容 221.5 亿立方米", "占总库容过半 · 专留给长江汛期削峰", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "蓄水尺度", value: "175 m", sub: "上游水库正常蓄水位", progress01: 0.85, accent: KS2.cyan });
    tgdChrome();
  };

  // 镜10（探针5）：94.49-104.98s · 沿路线平移跟随 · 汛前降到145米先腾空，拦蓄削峰
  DRAW.tgd_s2_drawdown_145 = function (p, t) {
    ks2Bg(p);
    var dropP = easeOutCubic(seg(p, 0.08, 0.58));
    var floodP = easeOutCubic(seg(p, 0.55, 0.92));

    // 清晰水位回落剖面示意（左上游 → 右大坝，175m 降到 145m 腾出空房间，再拦住上游洪水波）
    var bx = 340, bw = 1140, y175 = 430, y145 = 585, yBot = 735;
    var curWaterY = lerp(y175, y145, dropP);
    ctx.save();
    ctx.fillStyle = "rgba(11,25,44,0.38)";
    ctx.beginPath(); ctx.roundRect(bx - 30, 380, bw + 120, 395, 10); ctx.fill();

    // 腾出的「空房间」虚线框（175m ~ 145m）
    ctx.fillStyle = "rgba(251,191,36," + (0.14 + 0.14 * dropP).toFixed(2) + ")";
    ctx.fillRect(bx, y175, bw - 80, y145 - y175);
    ctx.strokeStyle = KS2.goldHi; ctx.lineWidth = 2.6; ctx.setLineDash([10, 7]);
    ctx.strokeRect(bx, y175, bw - 80, y145 - y175);
    ctx.setLineDash([]);
    if (dropP > 0.45) {
      aralHaloText("腾出的防洪「空房间」（145–175 米）", bx + (bw - 80) * 0.5, (y175 + y145) * 0.5, "900 24px " + FONT, KS2.goldText, "center", "middle", 7.2, KS2.halo);
    }

    // 当前水体
    ctx.fillStyle = "rgba(12,94,116,0.58)";
    ctx.fillRect(bx, curWaterY, bw - 80, yBot - curWaterY);
    ctx.strokeStyle = "#38BDF8"; ctx.lineWidth = 4.0;
    ctx.beginPath(); ctx.moveTo(bx, curWaterY); ctx.lineTo(bx + bw - 80, curWaterY); ctx.stroke();

    // 洪水波从左侧冲向大坝并被拦在坝前
    if (floodP > 0.05) {
      var fx = lerp(bx + 40, bx + bw - 120, floodP);
      ctx.strokeStyle = "#38BDF8"; ctx.lineWidth = 6.0;
      ctx.beginPath(); ctx.moveTo(bx, y145 - 32); ctx.quadraticCurveTo(fx * 0.7, y145 - 64, fx, y145 - 12); ctx.stroke();
      aralHaloText("洪水来时拦蓄削峰 →", Math.min(fx - 10, bx + bw - 280), y145 - 70, "900 20px " + FONT, KS2.ink, "center", "middle", 6.8, KS2.halo);
    }

    // 右侧大坝挡墙
    ctx.fillStyle = "#CBD5E1"; ctx.strokeStyle = "#0B192C"; ctx.lineWidth = 2.4;
    ctx.fillRect(bx + bw - 80, y175 - 26, 70, yBot - y175 + 26);
    ctx.strokeRect(bx + bw - 80, y175 - 26, 70, yBot - y175 + 26);

    aralHaloText("175 m", bx - 12, y175, "900 20px Consolas,monospace", KS2.goldText, "right", "middle", 6.2, KS2.halo);
    aralHaloText("145 m", bx - 12, y145, "900 20px Consolas,monospace", KS2.cyanHi, "right", "middle", 6.2, KS2.halo);
    aralHaloText("注：剖面示意，非实测比例", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    var lv = Math.round(lerp(175, 145, dropP));
    ks2Callout({ x: bx + bw - 80, y: y145 }, 1130, 210, "汛前 145 米 · 先腾空", "先降水位腾出空房间 · 等洪水来时拦蓄削峰", KS2.cyan, ease(seg(p, 0.04, 0.18)));
    ks2DepthHud({ label: "汛期调度", value: lv + " m", sub: "175m 降至 145m 防洪限制水位", progress01: (lv - 145) / 30, accent: KS2.cyan });
    tgdChrome();
  };

  // 镜11：104.98-116.80s · 推近看细节 · 防洪和发电抢水位 + 总装机2250万千瓦 + 882亿千瓦时
  DRAW.tgd_s2_power_2250 = function (p, t) {
    ks2Bg(p);
    tgdDrawDamHighlight(8);
    // 青线水流穿过坝下发电机组
    for (var i = 0; i < TGD_GEO.TURBINE_FLOW.length; i++) {
      dsdpDrawGeoPolyline(TGD_GEO.TURBINE_FLOW[i], 1.0, KS2.cyan, 5.4);
      var pt = seikanInterpGeo(TGD_GEO.TURBINE_FLOW[i], (t * 0.65 + i * 0.31) % 1);
      ctx.save();
      ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pt.x, pt.y, 7.5, 0, 7); ctx.fill();
      ctx.fillStyle = KS2.goldHi; ctx.beginPath(); ctx.arc(pt.x, pt.y, 4.2, 0, 7); ctx.fill();
      ctx.restore();
    }

    var pDam = mapProject(TGD_GEO.DAM_MID);
    // 水位拉锯天平示意（左侧留空防洪 vs 右侧蓄高发电）
    ctx.save();
    aralHaloText("汛前留空（防洪）  ⇄  平时蓄高（发电）", W * 0.5, 780, "900 26px " + FONT, KS2.ink, "center", "middle", 7.4, KS2.halo);
    aralHaloText("多年平均发电 882 亿千瓦时 · 出处：界面新闻/三峡机组公开口径", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pDam, 1130, 235, "总装机 2250 万千瓦", "同一库水 · 防洪和发电抢的是同一个水位", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "水电出力", value: "2250 万 kW", sub: "水流穿坝推动机组发电", progress01: 0.90, accent: KS2.gold });
    tgdChrome();
  };

  // 镜12：116.80-125.00s · 拉远交代 · 2003年6月蓄水、永久船闸通航、首批机组发电
  DRAW.tgd_s2_2003_impound = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.06, 0.86));
    dsdpDrawGeoPolyline(TGD_GEO.UPSTREAM, prog, "#0284C7", 14.0);
    dsdpDrawGeoPolyline(TGD_GEO.LOCK_ROUTE, prog, KS2.gold, 5.2);
    tgdDrawDamHighlight(7);

    var pDam = mapProject(TGD_GEO.DAM_MID);
    ctx.save();
    aralHaloText("2003.6 蓄水  ·  永久船闸通航  ·  首批机组发电", W * 0.5, 785, "900 26px " + FONT, KS2.ink, "center", "middle", 7.2, KS2.halo);
    ctx.restore();

    ks2Callout(pDam, 1130, 235, "2003 蓄水 · 通航发电", "大坝开始拦蓄长江 · 首批功能同步投运", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "建设节点", value: "2003.6", sub: "下闸蓄水 · 通航发电", progress01: 0.45, accent: KS2.gold });
    tgdChrome();
  };

  // 镜13：125.00-130.70s · 拉远交代 · 2006大坝主体完工，2009年底三期工程收尾
  DRAW.tgd_s2_2009_finish = function (p, t) {
    ks2Bg(p);
    dsdpDrawGeoPolyline(TGD_GEO.UPSTREAM, 1.0, KS2.cyan, 6.0);
    dsdpDrawGeoPolyline(TGD_GEO.LOCK_ROUTE, 1.0, KS2.gold, 5.4);
    tgdDrawDamHighlight(8);

    // 简洁底图时间轴节点（无白卡，深墨暖白字+金线）
    var prog = easeOutCubic(seg(p, 0.06, 0.80));
    var x0 = 440, x1 = 960, x2 = 1480, yy = 750;
    ctx.save();
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 8;
    ctx.beginPath(); ctx.moveTo(x0, yy); ctx.lineTo(lerp(x0, x2, prog), yy); ctx.stroke();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 4;
    ctx.beginPath(); ctx.moveTo(x0, yy); ctx.lineTo(lerp(x0, x2, prog), yy); ctx.stroke();
    var nodes = [[x0, "2003.6", "蓄水通航"], [x1, "2006.5", "大坝主体完工"], [x2, "2009 底", "三期工程收尾"]];
    for (var i = 0; i < nodes.length; i++) {
      if (prog < i * 0.35) continue;
      ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(nodes[i][0], yy, 11, 0, 7); ctx.fill();
      ctx.fillStyle = KS2.gold; ctx.beginPath(); ctx.arc(nodes[i][0], yy, 6.5, 0, 7); ctx.fill();
      aralHaloText(nodes[i][1] + " " + nodes[i][2], nodes[i][0], yy - 32, "900 22px " + FONT, KS2.ink, "center", "middle", 7.0, KS2.halo);
    }
    aralHaloText("注：地下电站 2012 年投产，升船机 2016 年试通航", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(mapProject(TGD_GEO.DAM_MID), 1130, 235, "2006 主体 · 2009 三期收尾", "这堵横在长江上的墙，不是一天立起来的", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "建设节点", value: "2009 底", sub: "三期工程收尾", progress01: 1.0, accent: KS2.gold, locked: true });
    tgdChrome();
  };

  // 镜14：130.70-140.34s · 推近看细节 · 审计决算2078.73亿元，建设基金1615.87亿元
  DRAW.tgd_s2_cost_2078 = function (p, t) {
    ks2Bg(p);
    tgdDrawDamHighlight(8);
    var prog = easeOutCubic(seg(p, 0.08, 0.78));

    // 金线资金构成条（只亮建设基金一栏，无白卡面板）
    var bx = 360, by = 710, bw = 1200, bh = 28;
    var fundFrac = 1615.87 / 2078.73; // 77.7%
    ctx.save();
    ctx.fillStyle = KS2.lineHalo;
    ctx.beginPath(); ctx.roundRect(bx - 4, by - 4, bw + 8, bh + 8, 6); ctx.fill();
    ctx.fillStyle = "rgba(51,65,85,0.78)";
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 4); ctx.fill();
    ctx.fillStyle = KS2.gold;
    ctx.beginPath(); ctx.roundRect(bx, by, Math.round(bw * fundFrac * prog), bh, 4); ctx.fill();

    aralHaloText("三峡工程建设基金 1615.87 亿元（主要来源）", bx + Math.round(bw * fundFrac * 0.5), by - 28, "900 24px " + FONT, KS2.goldText, "center", "middle", 7.2, KS2.halo);
    aralHaloText("其余资金", bx + Math.round(bw * (fundFrac + (1 - fundFrac) * 0.5)), by - 28, "800 20px " + FONT, KS2.ink, "center", "middle", 6.5, KS2.halo);
    aralHaloText("注：审计署 2013 年公告竣工财务决算草案总金额口径", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(mapProject(TGD_GEO.DAM_MID), 1120, 235, "决算 2078.73 亿元", "其中三峡工程建设基金 1615.87 亿元", KS2.crimson, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "资金账本", value: "2078.73 亿", sub: "审计决算草案总金额", progress01: fundFrac, accent: KS2.crimson });
    tgdChrome();
  };

  // 镜15：140.34-149.99s · 拉远交代 · 实际搬迁建房人口129.64万（库区两岸迁移示意）
  DRAW.tgd_s2_relocate_129 = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.08, 0.84));
    dsdpDrawGeoPolyline(TGD_GEO.UPSTREAM, 1.0, KS2.cyan, 8.5);
    tgdDrawDamHighlight(6);

    // 库区两岸居民点圆点从江边迁向高处新址（克制示意点+细箭头）
    var migs = [
      [[110.970, 30.834], [110.965, 30.895]],
      [[110.910, 30.848], [110.895, 30.920]],
      [[110.835, 30.868], [110.820, 30.942]],
      [[110.945, 30.830], [110.935, 30.768]],
      [[110.870, 30.852], [110.855, 30.782]],
      [[110.785, 30.878], [110.770, 30.805]]
    ];
    ctx.save();
    for (var i = 0; i < migs.length; i++) {
      var p0 = mapProject(migs[i][0]), p1 = mapProject(migs[i][1]);
      var cx = lerp(p0.x, p1.x, prog), cy = lerp(p0.y, p1.y, prog);
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 4.5;
      ctx.beginPath(); ctx.moveTo(p0.x, p0.y); ctx.lineTo(cx, cy); ctx.stroke();
      ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 2.2; ctx.setLineDash([6, 5]);
      ctx.beginPath(); ctx.moveTo(p0.x, p0.y); ctx.lineTo(cx, cy); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(cx, cy, 8.5, 0, 7); ctx.fill();
      ctx.fillStyle = KS2.crimson; ctx.beginPath(); ctx.arc(cx, cy, 5.0, 0, 7); ctx.fill();
    }
    aralHaloText("注：审计署截至 2011 年底实际搬迁建房人口口径 · 迁移箭头为库区示意", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(mapProject([110.870, 30.855]), 1110, 235, "搬迁建房 129.64 万人", "收益摊在很多人身上 · 搬家代价落在一百多万人身上", KS2.crimson, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "库区搬迁", value: "129.64 万人", sub: "实际搬迁建房人口", progress01: prog, accent: KS2.crimson });
    tgdChrome();
  };

  // 镜16：150.00-160.25s · 沿路线平移跟随 · 船走出第五级进入上游水库，金线连通，落差到达113米
  DRAW.tgd_s2_ship_exit = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.06, 0.86));
    tgdDrawDamHighlight(7);
    dsdpDrawGeoPolyline(TGD_GEO.LOCK_ROUTE, 1.0, KS2.gold, 6.2);
    dsdpDrawGeoPolyline(TGD_GEO.UPSTREAM, 0.35, KS2.cyan, 4.8);

    // 主角船走出第5级闸室驶入上游水库（金线全程连通）
    var sPos = seikanInterpGeo(TGD_GEO.LOCK_ROUTE, lerp(0.72, 1.0, prog));
    tgdShip(sPos.x, sPos.y, 0.96, Math.PI, false);

    // 落差完成脉冲
    if (prog > 0.65) {
      var rp = (t * 0.7) % 1;
      ctx.save(); ctx.globalAlpha = (1 - rp) * 0.75;
      ctx.strokeStyle = KS2.goldHi; ctx.lineWidth = 3.2;
      ctx.beginPath(); ctx.arc(sPos.x, sPos.y, 20 + rp * 52, 0, 7); ctx.stroke();
      ctx.restore();
    }

    var curM = Math.round(lerp(102, 113, prog));
    ks2Callout({ x: sPos.x, y: sPos.y }, 1130, 235, "防洪 · 发电 · 航运", "船驶入上游水库 · 跨过的不只是 40 层楼", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "落差进度", value: curM + " / 113 m", sub: "进入上游水库 · 金线贯通", progress01: curM / 113, accent: KS2.gold, locked: curM >= 113 });
    tgdChrome();
  };

  // 镜17：160.25-169.94s · 拉远交代 · 三本账落锤：没有哪一栏是零
  DRAW.tgd_s2_three_ledgers = function (p, t) {
    ks2Bg(p);
    tgdDrawDamHighlight(7);
    dsdpDrawGeoPolyline(TGD_GEO.LOCK_ROUTE, 1.0, KS2.gold, 5.8);
    dsdpDrawGeoPolyline(TGD_GEO.LIFT_ROUTE, 1.0, KS2.cyan, 4.4);
    dsdpDrawGeoPolyline(TGD_GEO.UPSTREAM, 0.45, KS2.cyan, 5.0);

    var pEnd = mapProject(TGD_GEO.LOCK_ROUTE[TGD_GEO.LOCK_ROUTE.length - 1]);
    tgdShip(pEnd.x, pEnd.y, 0.85, Math.PI, false);

    // 顶部居中无卡账单落锤
    var ba = ease(seg(p, 0.06, 0.22));
    if (ba > 0.02) {
      ctx.save(); ctx.globalAlpha = ba;
      var billStr = "下游减洪 · 电网增电 · 航运耗时 · 百万搬迁";
      ctx.font = "900 36px " + FONT;
      var lw = Math.round(ctx.measureText(billStr).width * 0.76);
      aralHaloText(billStr, W / 2, 108, "900 36px " + FONT, KS2.ink, "center", "middle", 8.5, "rgba(252,249,242,0.95)");
      ctx.fillStyle = KS2.lineHalo; ctx.fillRect(Math.round((W - lw) / 2) - 2, 134, lw + 4, 6.5);
      ctx.fillStyle = KS2.gold; ctx.fillRect(Math.round((W - lw) / 2), 135.5, lw, 3.5);
      ctx.restore();
    }

    ks2Callout(mapProject(TGD_GEO.DAM_MID), 1130, 260, "没有哪一栏是零", "防洪、发电、航运与搬迁代价同在一张账上", KS2.gold, ease(seg(p, 0.08, 0.24)));
    ks2DepthHud({ label: "账单落锤", value: "113 m", sub: "全程爬升完成", progress01: 1.0, accent: KS2.gold, locked: true });
    tgdChrome();
  };

  // 镜18（探针6）：169.94-178.30s · 拉远交代 · 闭环站队帧（下游→五级闸室→坝体→上游水库一次看全）
  DRAW.tgd_s2_closing_loop = function (p, t) {
    ks2Bg(p);
    tgdDrawDamHighlight(7);
    dsdpDrawGeoPolyline(TGD_GEO.DOWNSTREAM, 1.0, KS2.gold, 4.6);
    dsdpDrawGeoPolyline(TGD_GEO.LOCK_ROUTE, 1.0, KS2.gold, 6.2);
    dsdpDrawGeoPolyline(TGD_GEO.LIFT_ROUTE, 1.0, KS2.cyan, 4.4);
    dsdpDrawGeoPolyline(TGD_GEO.UPSTREAM, 0.50, KS2.cyan, 5.2);

    var pDam = mapProject(TGD_GEO.DAM_MID);
    var pUp = mapProject([110.975, 30.834]);
    tgdShip(pUp.x, pUp.y, 0.84, Math.PI, false);

    // 顶部居中无卡终局问句
    var qa = ease(seg(p, 0.03, 0.14));
    if (qa > 0.02) {
      ctx.save(); ctx.globalAlpha = qa;
      var qStr = "账算到这里 · 你更看重哪一栏？";
      ctx.font = "900 36px " + FONT;
      var lw = Math.round(ctx.measureText(qStr).width * 0.78);
      aralHaloText(qStr, W / 2, 108, "900 36px " + FONT, KS2.ink, "center", "middle", 8.5, "rgba(252,249,242,0.95)");
      ctx.fillStyle = KS2.lineHalo; ctx.fillRect(Math.round((W - lw) / 2) - 2, 134, lw + 4, 6.5);
      ctx.fillStyle = KS2.gold; ctx.fillRect(Math.round((W - lw) / 2), 135.5, lw, 3.5);
      ctx.restore();
    }

    // 左右中立站队锚定（去白卡/OPTION卡，引线零交叉）
    var stA = ease(seg(p, 0.06, 0.20));
    ks2Callout(pUp, 140, 560, "搬迁代价", "库区一百多万人换了家园", KS2.crimson, stA);
    ks2Callout(pDam, 1320, 560, "长期收益", "下游防洪削峰 · 电网稳定供电", KS2.cyan, stA);

    ks2DepthHud({ label: "三峡闭环", value: "113 m", sub: "下游 → 五级船闸 → 上游水库", progress01: 1.0, accent: KS2.gold, locked: true });
    tgdChrome();
  };

  // ============================================================================
  // S02E08 《伊泰普大坝 Itaipu Dam》第二季新规则模块（统一引擎一处实现 · 2026-12-27）
  // 跟随主角：巴拉那河水流（上游水库北 → 穿坝 → 机组 → 两国电网）
  // 状态色线：金线=已证实水流/送电路径；青线=水下已淹没瓜伊拉瀑布与 50Hz 巴拉圭线路
  // 进度指示：「水流进度」常驻左上角 HUD（y=72）只出现一次
  // ============================================================================
  var ITAIPU_GEO = {
    // 严格对位 Esri 真实卫星影像中的伊泰普大坝弧形坝轴（西巴拉圭溢洪道→中央主厂房→东巴西弧形土石坝）与巴拉那河峡谷真址！
    DAM_MID:    [-54.5889, -25.4081],
    DAM_CREST:  [
      [-54.6075, -25.4170],
      [-54.6010, -25.4148],
      [-54.5968, -25.4118],
      [-54.5934, -25.4074],
      [-54.5889, -25.4081],
      [-54.5830, -25.4094],
      [-54.5768, -25.4128],
      [-54.5720, -25.4182],
      [-54.5680, -25.4248]
    ],
    BORDER:     [[-54.250, -24.072], [-54.340, -24.480], [-54.450, -24.880], [-54.530, -25.180], [-54.583, -25.340], [-54.5889, -25.4081], [-54.5938, -25.4215], [-54.5985, -25.4420], [-54.6020, -25.515], [-54.590, -25.565], [-54.588, -25.592]],
    UPSTREAM:   [[-54.255, -24.072], [-54.340, -24.480], [-54.450, -24.880], [-54.530, -25.180], [-54.583, -25.340], [-54.5889, -25.4081]],
    FLOW_NEAR:  [[-54.565, -25.275], [-54.578, -25.335], [-54.586, -25.380], [-54.5889, -25.4081], [-54.5955, -25.4420]],
    DOWNSTREAM: [[-54.5889, -25.4081], [-54.5938, -25.4215], [-54.5985, -25.4420], [-54.6020, -25.515], [-54.590, -25.565], [-54.588, -25.592]],
    IGUAZU:     [[-54.430, -25.625], [-54.510, -25.605], [-54.588, -25.592]],
    CONFLUENCE: [-54.588, -25.592],
    GUAIRA:     [-54.255, -24.072],
    GRID_PY:    [[-54.593, -25.408], [-54.635, -25.430], [-54.685, -25.468], [-54.760, -25.505]],
    GRID_BR:    [[-54.585, -25.408], [-54.540, -25.425], [-54.480, -25.465], [-54.400, -25.495]],
    SURPLUS_RET:[[-54.642, -25.434], [-54.618, -25.475], [-54.572, -25.472], [-54.525, -25.435]],
    CITY_CDE:   [-54.618, -25.508], // 巴拉圭东方市
    CITY_FOZ:   [-54.558, -25.516]  // 巴西伊瓜苏市
  };

  function itaipuChrome() {
    ctx.save();
    aralHaloText("超级工程 · 伊泰普大坝", 72, 24, "900 20px " + FONT, KS2.ink, "left", "middle", 6.5, KS2.halo);
    aralHaloText("25.408°S, 54.589°W · ITAIPU DAM", W - 72, 24, "800 18px Consolas,monospace", KS2.goldText, "right", "middle", 6.5, KS2.halo);
    ctx.restore();
  }

  // 主角水流圆点/能量团（写实水电指示点，非卡通）
  function itaipuWaterNode(x, y, sc, col, t) {
    ctx.save();
    var c = col || KS2.gold;
    var ph = (t * 0.9) % 1;
    ctx.globalAlpha = (1 - ph) * 0.72;
    ctx.strokeStyle = c; ctx.lineWidth = 2.8;
    ctx.beginPath(); ctx.arc(x, y, (11 + ph * 26) * (sc || 1), 0, 7); ctx.stroke();
    ctx.globalAlpha = 1;
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(x, y, 12 * (sc || 1), 0, 7); ctx.fill();
    ctx.fillStyle = c; ctx.beginPath(); ctx.arc(x, y, 7.5 * (sc || 1), 0, 7); ctx.fill();
    ctx.restore();
  }

  function itaipuDrawDam(lw) {
    dsdpDrawGeoPolyline(ITAIPU_GEO.DAM_CREST, 1.0, "#F8FAFC", (lw || 7) + 4);
    dsdpDrawGeoPolyline(ITAIPU_GEO.DAM_CREST, 1.0, "#334155", lw || 7);
  }

  // 镜1（探针1）：0.0-9.07s · 正俯视特写 · 坝体占满横屏，国境线压河中，问句「这座坝，归谁？」
  DRAW.itaipu_s2_hook = function (p, t) {
    ks2Bg(p);
    itaipuDrawDam(8);
    // 河道中央国境虚线
    dsdpDrawGeoPolyline(ITAIPU_GEO.BORDER, 1.0, KS2.crimson, 3.6, [12, 8]);
    var pDam = mapProject(ITAIPU_GEO.DAM_MID);
    itaipuWaterNode(pDam.x, pDam.y, 1.15, KS2.gold, t);

    ks2Callout(pDam, 1150, 235, "这座坝，归谁？", "国境线压在河道中央 · 两国共用同一堵墙", KS2.gold, ease(seg(p, 0.05, 0.22)));
    ks2DepthHud({ label: "水流进度", value: "跨国大坝", sub: "巴拉那河国境线中央", progress01: 0.05, accent: KS2.gold });
    itaipuChrome();
  };

  // 镜2：9.07-16.51s · 拉远交代 · 巴西｜巴拉圭沿河排字，国境线压河道中央
  DRAW.itaipu_s2_two_nations = function (p, t) {
    ks2Bg(p);
    dsdpDrawGeoPolyline(ITAIPU_GEO.BORDER, 1.0, KS2.crimson, 4.0, [12, 8]);
    itaipuDrawDam(7);
    var pDam = mapProject(ITAIPU_GEO.DAM_MID);

    ctx.save();
    aralHaloText("巴拉圭（西岸）", pDam.x - 240, pDam.y + 42, "900 30px " + FONT, KS2.cyanHi, "right", "middle", 7.8, KS2.halo);
    aralHaloText("巴西（东岸）", pDam.x + 240, pDam.y + 42, "900 30px " + FONT, KS2.goldText, "left", "middle", 7.8, KS2.halo);
    ctx.restore();

    ks2Callout(pDam, 1140, 235, "巴西 ｜ 巴拉圭", "发出来的电，又该怎么分？", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "水流进度", value: "一河两国", sub: "国境线压在巴拉那河中央", progress01: 0.12, accent: KS2.gold });
    itaipuChrome();
  };

  // 镜3：16.51-28.52s · 沿路线平移跟随 · 金线随水流自上游水库向坝身生长，圆点=水流位置
  DRAW.itaipu_s2_follow_water = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.05, 0.88));
    itaipuDrawDam(7);
    dsdpDrawGeoPolyline(ITAIPU_GEO.FLOW_NEAR, prog, KS2.gold, 6.2);
    var wPos = seikanInterpGeo(ITAIPU_GEO.FLOW_NEAR, prog);
    itaipuWaterNode(wPos.x, wPos.y, 1.10, KS2.gold, t);

    // 穿坝后电往两边送的微光预告
    if (prog > 0.72) {
      var ep = ease(seg(prog, 0.72, 1.0));
      dsdpDrawGeoPolyline(ITAIPU_GEO.GRID_PY, ep * 0.45, KS2.cyan, 4.2);
      dsdpDrawGeoPolyline(ITAIPU_GEO.GRID_BR, ep * 0.45, KS2.gold, 4.2);
    }

    ks2Callout({ x: wPos.x, y: wPos.y }, 1150, 235, "跟着水走", "上游水库 → 穿坝推动机组 → 送进两国电网", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "水流进度", value: "水库 → 大坝", sub: "看这股水在哪一步被分开", progress01: lerp(0.12, 0.32, prog), accent: KS2.gold });
    itaipuChrome();
  };

  // 镜4：28.52-37.16s · 拉远交代 · 伊瓜苏河汇口参照锚点
  DRAW.itaipu_s2_iguazu_anchor = function (p, t) {
    ks2Bg(p);
    itaipuDrawDam(7);
    dsdpDrawGeoPolyline(ITAIPU_GEO.DOWNSTREAM, 1.0, KS2.gold, 5.2);
    dsdpDrawGeoPolyline(ITAIPU_GEO.IGUAZU, easeOutCubic(seg(p, 0.08, 0.75)), KS2.cyan, 5.4);
    var pDam = mapProject(ITAIPU_GEO.DAM_MID);
    var pConf = mapProject(ITAIPU_GEO.CONFLUENCE);

    ctx.save();
    aralHaloText("伊泰普大坝", pDam.x + 28, pDam.y - 24, "900 22px " + FONT, KS2.ink, "left", "middle", 7.0, KS2.halo);
    aralHaloText("伊瓜苏河 →", pConf.x + 115, pConf.y + 38, "900 21px " + FONT, KS2.cyanHi, "left", "middle", 6.8, KS2.halo);
    ctx.restore();

    ks2Callout(pConf, 1140, 240, "伊瓜苏河汇口", "大坝就在伊瓜苏河汇入巴拉那河的不远处", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "地理定位", value: "汇口北侧", sub: "巴拉那河 × 伊瓜苏河参照锚点", progress01: 0.35, accent: KS2.cyan });
    itaipuChrome();
  };

  // 镜5（探针2）：37.16-46.64s · 沿路线平移跟随 · 沿坝顶横移，全长 7919 米
  DRAW.itaipu_s2_length_7919 = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.06, 0.86));
    itaipuDrawDam(8);
    dsdpDrawGeoPolyline(ITAIPU_GEO.DAM_CREST, prog, KS2.gold, 6.6);
    var dPos = seikanInterpGeo(ITAIPU_GEO.DAM_CREST, prog);
    itaipuWaterNode(dPos.x, dPos.y, 1.0, KS2.gold, t);

    ctx.save();
    aralHaloText("出处：Itaipu Binacional / Wikipedia 公开工程数据", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout({ x: dPos.x, y: dPos.y }, 1140, 235, "全长 7919 米", "横跨巴拉那河谷 · 一眼望不到边", KS2.gold, ease(seg(p, 0.05, 0.18)));
    ks2DepthHud({ label: "坝体尺度", value: "7919 m", sub: "沿坝顶从西岸向东岸横移", progress01: prog, accent: KS2.gold });
    itaipuChrome();
  };

  // 镜6：46.64-57.03s · 推近看细节 · 最高 196 米（水库 1350 平方公里与混凝土 1230 万立方米小字带过）
  DRAW.itaipu_s2_height_196 = function (p, t) {
    ks2Bg(p);
    itaipuDrawDam(9);
    var pDam = mapProject(ITAIPU_GEO.DAM_MID);
    // 坝高竖标示意（直接长在坝身旁，无白卡）
    var hProg = easeOutCubic(seg(p, 0.08, 0.65));
    var yTop = pDam.y - 120 * hProg, yBot = pDam.y + 90 * hProg;
    ctx.save();
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 7;
    ctx.beginPath(); ctx.moveTo(pDam.x - 130, yTop); ctx.lineTo(pDam.x - 130, yBot); ctx.stroke();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 3.6;
    ctx.beginPath(); ctx.moveTo(pDam.x - 130, yTop); ctx.lineTo(pDam.x - 130, yBot); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(pDam.x - 142, yTop); ctx.lineTo(pDam.x - 118, yTop);
    ctx.moveTo(pDam.x - 142, yBot); ctx.lineTo(pDam.x - 118, yBot); ctx.stroke();
    aralHaloText("196 m", pDam.x - 152, (yTop + yBot) * 0.5, "900 26px Consolas,monospace", KS2.goldText, "right", "middle", 7.2, KS2.halo);
    aralHaloText("注：坝后水库面积 1350 平方公里 · 混凝土用量 1230 万立方米", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pDam, 1140, 235, "最高 196 米", "横跨国境的人造山脊", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "水流进度", value: "坝前蓄高", sub: "196 米坝体拦出大湖", progress01: 0.42, accent: KS2.gold });
    itaipuChrome();
  };

  // 镜7：57.03-63.90s · 正俯视特写 · 20 台机组 · 1400 万千瓦
  DRAW.itaipu_s2_turbines_20 = function (p, t) {
    ks2Bg(p);
    itaipuDrawDam(9);
    var pDam = mapProject(ITAIPU_GEO.DAM_MID);
    var litN = Math.min(20, Math.floor(easeOutCubic(seg(p, 0.06, 0.80)) * 20) + 1);

    // 沿主厂房排布 20 个写实机组节点圆环（紧密贴合中央混凝土坝体厂房段）
    ctx.save();
    for (var i = 0; i < 20; i++) {
      var frac = (i - 9.5) / 10;
      var ux = pDam.x + frac * 175;
      var uy = pDam.y + frac * 22;
      var on = i < litN;
      ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(ux, uy, 7.5, 0, 7); ctx.fill();
      ctx.fillStyle = on ? KS2.gold : "#64748B";
      ctx.beginPath(); ctx.arc(ux, uy, 4.6, 0, 7); ctx.fill();
    }
    aralHaloText("每台 70 万千瓦 × 20 台 · 出处：Itaipu 官方装机口径", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pDam, 1120, 235, "20 台机组 · 1400 万千瓦", "河水穿坝而过 · 推动 20 台巨型发电机组", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "穿坝发电", value: litN + " / 20 台", sub: "单台 70 万千瓦机组阵列", progress01: litN / 20, accent: KS2.gold });
    itaipuChrome();
  };

  // 镜8：63.90-75.19s · 拉远交代 · 1984 首台发电，曾是世界最大水电站
  DRAW.itaipu_s2_1984_largest = function (p, t) {
    ks2Bg(p);
    itaipuDrawDam(7);
    dsdpDrawGeoPolyline(ITAIPU_GEO.FLOW_NEAR, 1.0, KS2.gold, 5.6);
    var pDam = mapProject(ITAIPU_GEO.DAM_MID);
    itaipuWaterNode(pDam.x, pDam.y, 1.15, KS2.gold, t);

    ctx.save();
    aralHaloText("1984.5.5 首台机组运行 · 曾居世界第一（后被中国三峡超过）", W * 0.5, 785, "900 25px " + FONT, KS2.ink, "center", "middle", 7.2, KS2.halo);
    aralHaloText("出处：IEEE Milestones / Itaipu 官方记录（20 台至 2007 年补齐）", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pDam, 1140, 235, "1984 首台发电", "名次退了一位 · 体量依然惊人", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "水流进度", value: "1984 投运", sub: "机组一台台补齐", progress01: 0.52, accent: KS2.gold });
    itaipuChrome();
  };

  // 镜9（探针3）：75.19-85.01s · 正俯视特写 · 1973 条约：一人一半（金线分叉）
  DRAW.itaipu_s2_treaty_1973 = function (p, t) {
    ks2Bg(p);
    itaipuDrawDam(8);
    dsdpDrawGeoPolyline(ITAIPU_GEO.BORDER, 1.0, KS2.crimson, 4.0, [10, 7]);
    var sp = easeOutCubic(seg(p, 0.08, 0.80));
    dsdpDrawGeoPolyline(ITAIPU_GEO.GRID_PY, sp * 0.65, KS2.gold, 6.0);
    dsdpDrawGeoPolyline(ITAIPU_GEO.GRID_BR, sp * 0.65, KS2.gold, 6.0);

    var pDam = mapProject(ITAIPU_GEO.DAM_MID);
    ctx.save();
    aralHaloText("巴拉圭 · 50%", pDam.x - 240, pDam.y + 85, "900 28px " + FONT, KS2.goldText, "right", "middle", 7.5, KS2.halo);
    aralHaloText("巴西 · 50%", pDam.x + 240, pDam.y + 85, "900 28px " + FONT, KS2.goldText, "left", "middle", 7.5, KS2.halo);
    aralHaloText("出处：1973 年 4 月 26 日《伊泰普条约》", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pDam, 1130, 230, "1973 条约：一人一半", "大坝一人一半 · 发出来的电也一人一半", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "分电规则", value: "50% ｜ 50%", sub: "两国共有公司按半分配", progress01: 0.60, accent: KS2.gold });
    itaipuChrome();
  };

  // 镜10（探针4）：85.01-96.52s · 沿路线平移跟随 · 余电只能卖给巴西（约束可视化：巴拉圭侧金线折回巴西+红叉挡第三方）
  DRAW.itaipu_s2_surplus_lock = function (p, t) {
    ks2Bg(p);
    itaipuDrawDam(7);
    dsdpDrawGeoPolyline(ITAIPU_GEO.BORDER, 1.0, KS2.crimson, 3.2, [10, 8]);
    dsdpDrawGeoPolyline(ITAIPU_GEO.GRID_PY, 0.55, KS2.gold, 5.2);
    dsdpDrawGeoPolyline(ITAIPU_GEO.GRID_BR, 1.0, KS2.gold, 5.6);

    // 约束可视化：巴拉圭用不完的余电沿折返金线跨河倒流给巴西，西向第三方出口打红叉！
    var retP = easeOutCubic(seg(p, 0.12, 0.86));
    dsdpDrawGeoPolyline(ITAIPU_GEO.SURPLUS_RET, retP, KS2.crimson, 6.2);
    var rPos = seikanInterpGeo(ITAIPU_GEO.SURPLUS_RET, retP);
    itaipuWaterNode(rPos.x, rPos.y, 1.05, KS2.crimson, t);

    var pThird = mapProject([-54.685, -25.468]);
    ctx.save();
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 8;
    ctx.beginPath(); ctx.moveTo(pThird.x - 15, pThird.y - 15); ctx.lineTo(pThird.x + 15, pThird.y + 15);
    ctx.moveTo(pThird.x + 15, pThird.y - 15); ctx.lineTo(pThird.x - 15, pThird.y + 15); ctx.stroke();
    ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 4.0;
    ctx.beginPath(); ctx.moveTo(pThird.x - 15, pThird.y - 15); ctx.lineTo(pThird.x + 15, pThird.y + 15);
    ctx.moveTo(pThird.x + 15, pThird.y - 15); ctx.lineTo(pThird.x - 15, pThird.y + 15); ctx.stroke();
    aralHaloText("禁止卖给第三方", pThird.x - 22, pThird.y + 42, "900 20px " + FONT, KS2.crimsonText, "center", "middle", 6.8, KS2.halo);
    aralHaloText("余电折回巴西 →", rPos.x + 16, rPos.y + 44, "900 21px " + FONT, KS2.crimsonText, "left", "middle", 6.8, KS2.halo);
    ctx.restore();

    ks2Callout({ x: rPos.x, y: rPos.y }, 1130, 235, "余电只能卖给巴西", "巴拉圭用不完的一半 · 按条约不能另找买家", KS2.crimson, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "条约约束", value: "余电折回", sub: "不得转卖第三方买家", progress01: 0.68, accent: KS2.crimson });
    itaipuChrome();
  };

  // 镜11（探针5）：96.52-105.00s · 推近看细节 · 50Hz｜60Hz 两队分色（厂房特写+频率波形）
  DRAW.itaipu_s2_freq_50_60 = function (p, t) {
    ks2Bg(p);
    itaipuDrawDam(9);
    var pDam = mapProject(ITAIPU_GEO.DAM_MID);

    // 20 台机组一分为二：左 10 台青色 50Hz（巴拉圭），右 10 台金色 60Hz（巴西），紧贴主厂房坝段
    ctx.save();
    for (var i = 0; i < 20; i++) {
      var frac = (i - 9.5) / 10;
      var ux = pDam.x + frac * 175;
      var uy = pDam.y + frac * 22;
      var isPy = i < 10;
      ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(ux, uy, 7.8, 0, 7); ctx.fill();
      ctx.fillStyle = isPy ? KS2.cyan : KS2.gold;
      ctx.beginPath(); ctx.arc(ux, uy, 4.8, 0, 7); ctx.fill();
    }

    // 极克制正弦频率波对比（左 50Hz 疏波青线，右 60Hz 密波金线，无白卡）
    var drawWave = function (cx, cy, freq, col, label) {
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 7.0;
      ctx.beginPath();
      for (var dx = -120; dx <= 120; dx += 4) {
        var wy = cy + Math.sin((dx / 120) * Math.PI * freq + t * 5) * 22;
        if (dx === -120) ctx.moveTo(cx + dx, wy); else ctx.lineTo(cx + dx, wy);
      }
      ctx.stroke();
      ctx.strokeStyle = col; ctx.lineWidth = 3.4; ctx.stroke();
      aralHaloText(label, cx, cy - 48, "900 24px " + FONT, col === KS2.cyan ? KS2.cyanHi : KS2.goldText, "center", "middle", 7.2, KS2.halo);
    };
    drawWave(pDam.x - 240, pDam.y + 150, 3.2, KS2.cyan, "巴拉圭 · 10 台 50Hz");
    drawWave(pDam.x + 240, pDam.y + 150, 4.4, KS2.gold, "巴西 · 10 台 60Hz");
    ctx.restore();

    ks2Callout(pDam, 1140, 230, "50Hz ｜ 60Hz", "两国电网标准不统一 · 机组硬分成两队", KS2.cyan, ease(seg(p, 0.05, 0.18)));
    ks2DepthHud({ label: "频率约束", value: "50 / 60 Hz", sub: "10 台发 50Hz · 10 台发 60Hz", progress01: 0.74, accent: KS2.cyan });
    itaipuChrome();
  };

  // 镜12：105.00-113.84s · 沿路线平移跟随 · 同一厂房，两种电，各走各的线路
  DRAW.itaipu_s2_two_grids = function (p, t) {
    ks2Bg(p);
    itaipuDrawDam(7);
    var prog = easeOutCubic(seg(p, 0.06, 0.86));
    dsdpDrawGeoPolyline(ITAIPU_GEO.GRID_PY, prog, KS2.cyan, 6.0);
    dsdpDrawGeoPolyline(ITAIPU_GEO.GRID_BR, prog, KS2.gold, 6.0);
    var pPy = seikanInterpGeo(ITAIPU_GEO.GRID_PY, prog);
    var pBr = seikanInterpGeo(ITAIPU_GEO.GRID_BR, prog);
    itaipuWaterNode(pPy.x, pPy.y, 0.95, KS2.cyan, t);
    itaipuWaterNode(pBr.x, pBr.y, 0.95, KS2.gold, t);

    ctx.save();
    aralHaloText("← 50Hz 送往巴拉圭", pPy.x - 24, pPy.y + 38, "900 22px " + FONT, KS2.cyanHi, "right", "middle", 7.0, KS2.halo);
    aralHaloText("60Hz 送往巴西 →", pBr.x + 24, pBr.y + 38, "900 22px " + FONT, KS2.goldText, "left", "middle", 7.0, KS2.halo);
    ctx.restore();

    ks2Callout(mapProject(ITAIPU_GEO.DAM_MID), 1140, 235, "同一厂房，两种电", "各走各的输电线路 · 分送两岸电网", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "水流进度", value: "双网分送", sub: "50Hz 青线 · 60Hz 金线", progress01: 0.80, accent: KS2.cyan });
    itaipuChrome();
  };

  // 镜13：113.84-123.92s · 拉远交代 · 沿水库北上至瓜伊拉瀑布（已淹没，青线圈出水下瀑布）
  DRAW.itaipu_s2_guaira_loc = function (p, t) {
    ks2Bg(p);
    dsdpDrawGeoPolyline(ITAIPU_GEO.UPSTREAM, 1.0, KS2.cyan, 5.0, [10, 8]);
    var pGua = mapProject(ITAIPU_GEO.GUAIRA);

    // 青线水下淹没瀑布脉冲圈
    ctx.save();
    for (var i = 0; i < 3; i++) {
      var ph = (t * 0.55 + i * 0.33) % 1;
      ctx.globalAlpha = (1 - ph) * 0.82;
      ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 3.2;
      ctx.beginPath(); ctx.arc(pGua.x, pGua.y, 18 + ph * 64, 0, 7); ctx.stroke();
    }
    ctx.globalAlpha = 1;
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pGua.x, pGua.y, 12, 0, 7); ctx.fill();
    ctx.fillStyle = KS2.cyan; ctx.beginPath(); ctx.arc(pGua.x, pGua.y, 7, 0, 7); ctx.fill();
    aralHaloText("18 道瀑布分 7 组（Sete Quedas）· 已沉于水库之下", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pGua, 1130, 235, "瓜伊拉瀑布（已淹没）", "大坝上游曾有声势浩大的七组瀑布", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "上游代价", value: "水下遗迹", sub: "青线标出已淹没的瓜伊拉瀑布", progress01: 0.84, accent: KS2.cyan });
    itaipuChrome();
  };

  // 镜14：123.92-132.67s · 推近看细节 · 1982 · 14 天沉没（瓜伊拉瀑布档案实拍一插→渐隐回今日湖面）
  DRAW.itaipu_s2_guaira_1982 = function (p, t) {
    ks2Bg(p);
    var pGua = mapProject(ITAIPU_GEO.GUAIRA);

    // 档案实拍一插：前 62% 清晰呈现 1982 淹没前实拍，后段随「14天沉没」平滑沉隐露回今日平静湖面！
    var imgA = p < 0.62 ? ease(seg(p, 0.03, 0.14)) : lerp(1.0, 0.16, ease(seg(p, 0.62, 0.90)));
    if (imgA > 0.02 && ITAIPU_FALLS_IMG) {
      var px = 112, py = 375, pw = 510, ph = Math.round(pw * (ITAIPU_FALLS_IMG.height / ITAIPU_FALLS_IMG.width));
      ctx.save(); ctx.globalAlpha = imgA;
      ctx.fillStyle = "rgba(11,25,44,0.90)";
      ctx.fillRect(px - 6, py - 6, pw + 12, ph + 44);
      ctx.drawImage(ITAIPU_FALLS_IMG, px, py, pw, ph);
      ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 2.6;
      ctx.strokeRect(px - 6, py - 6, pw + 12, ph + 44);
      ctx.font = "700 15px " + FONT; ctx.fillStyle = "#F8FAFC";
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.fillText("档案实拍：瓜伊拉瀑布（1982 年淹没前 · Public domain）", px + 4, py + ph + 19);
      ctx.restore();
    }

    // 湖面涟漪（今日平静湖面）
    ctx.save();
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 2.6; ctx.setLineDash([8, 6]);
    ctx.beginPath(); ctx.arc(pGua.x, pGua.y, 44, 0, 7); ctx.stroke();
    ctx.setLineDash([]);
    ctx.restore();

    var dayN = Math.min(14, Math.max(1, Math.round(lerp(1, 14, easeOutCubic(seg(p, 0.12, 0.78))))));
    ks2Callout(pGua, 1130, 235, "1982 · 14 天沉没", "水库蓄水仅 14 天 · 整座瀑布沉入平静湖面", KS2.cyan, ease(seg(p, 0.04, 0.18)));
    ks2DepthHud({ label: "1982.10 蓄水", value: "第 " + dayN + " / 14 天", sub: p > 0.65 ? "只剩湖面一片平静" : "瀑布正在沉入水下", progress01: dayN / 14, accent: KS2.cyan });
    itaipuChrome();
  };

  // 镜15：132.67-144.26s · 沿路线平移跟随 · 送电金线入两岸城镇，标注「电费账」
  DRAW.itaipu_s2_tariff_bill = function (p, t) {
    ks2Bg(p);
    itaipuDrawDam(7);
    var prog = easeOutCubic(seg(p, 0.06, 0.85));
    dsdpDrawGeoPolyline(ITAIPU_GEO.GRID_PY, prog, KS2.cyan, 5.4);
    dsdpDrawGeoPolyline(ITAIPU_GEO.GRID_BR, prog, KS2.gold, 5.8);

    var pCde = mapProject(ITAIPU_GEO.CITY_CDE), pFoz = mapProject(ITAIPU_GEO.CITY_FOZ);
    ctx.save();
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pCde.x, pCde.y, 10, 0, 7); ctx.fill();
    ctx.fillStyle = KS2.cyan; ctx.beginPath(); ctx.arc(pCde.x, pCde.y, 6, 0, 7); ctx.fill();
    aralHaloText("东方市（巴拉圭）", pCde.x - 18, pCde.y + 34, "900 21px " + FONT, KS2.cyanHi, "right", "middle", 6.8, KS2.halo);

    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pFoz.x, pFoz.y, 10, 0, 7); ctx.fill();
    ctx.fillStyle = KS2.gold; ctx.beginPath(); ctx.arc(pFoz.x, pFoz.y, 6, 0, 7); ctx.fill();
    aralHaloText("伊瓜苏市（巴西）", pFoz.x + 18, pFoz.y + 34, "900 21px " + FONT, KS2.goldText, "left", "middle", 6.8, KS2.halo);
    ctx.restore();

    ks2Callout(mapProject(ITAIPU_GEO.DAM_MID), 1140, 235, "电费账", "坝谁出钱 · 电谁来用 · 余电卖什么价", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "水流进度", value: "进两岸电网", sub: "电费与国库收入都在这张账上", progress01: 0.90, accent: KS2.gold });
    itaipuChrome();
  };

  // 镜16：144.26-155.48s · 拉远交代 · 余电价格，吵了几十年
  DRAW.itaipu_s2_price_dispute = function (p, t) {
    ks2Bg(p);
    itaipuDrawDam(7);
    dsdpDrawGeoPolyline(ITAIPU_GEO.GRID_PY, 1.0, KS2.cyan, 4.8);
    dsdpDrawGeoPolyline(ITAIPU_GEO.GRID_BR, 1.0, KS2.gold, 5.2);
    dsdpDrawGeoPolyline(ITAIPU_GEO.SURPLUS_RET, 1.0, KS2.crimson, 5.6, [10, 7]);

    var pDam = mapProject(ITAIPU_GEO.DAM_MID);
    var rPos = seikanInterpGeo(ITAIPU_GEO.SURPLUS_RET, (t * 0.45) % 1);
    itaipuWaterNode(rPos.x, rPos.y, 0.95, KS2.crimson, t);

    ctx.save();
    aralHaloText("电价这件事，从来不只是技术问题", W * 0.5, 785, "900 26px " + FONT, KS2.ink, "center", "middle", 7.4, KS2.halo);
    ctx.restore();

    ks2Callout(pDam, 1130, 235, "余电价格，吵了几十年", "巴拉圭守着一半大坝 · 却只能把余电卖给邻居", KS2.crimson, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "博弈焦点", value: "定价拉锯", sub: "半个大坝的长期议价权", progress01: 0.95, accent: KS2.crimson });
    itaipuChrome();
  };

  // 镜17：155.48-166.62s · 拉远交代 · 闭环全景：水库+瓜伊拉青点+大坝+两岸送电金线一次看全
  DRAW.itaipu_s2_full_loop = function (p, t) {
    ks2Bg(p);
    dsdpDrawGeoPolyline(ITAIPU_GEO.UPSTREAM, 1.0, KS2.gold, 5.6);
    dsdpDrawGeoPolyline(ITAIPU_GEO.GRID_PY, 1.0, KS2.cyan, 5.4);
    dsdpDrawGeoPolyline(ITAIPU_GEO.GRID_BR, 1.0, KS2.gold, 5.4);
    itaipuDrawDam(6);

    var pGua = mapProject(ITAIPU_GEO.GUAIRA);
    var pDam = mapProject(ITAIPU_GEO.DAM_MID);
    ctx.save();
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pGua.x, pGua.y, 11, 0, 7); ctx.fill();
    ctx.fillStyle = KS2.cyan; ctx.beginPath(); ctx.arc(pGua.x, pGua.y, 6.5, 0, 7); ctx.fill();
    aralHaloText("瓜伊拉瀑布（已淹没）", pGua.x + 20, pGua.y, "900 20px " + FONT, KS2.cyanHi, "left", "middle", 6.8, KS2.halo);
    ctx.restore();

    // 顶部居中无卡账单落锤
    var ba = ease(seg(p, 0.06, 0.22));
    if (ba > 0.02) {
      ctx.save(); ctx.globalAlpha = ba;
      var billStr = "水从中间穿过 · 电往两边送走 · 余电锁给对方";
      ctx.font = "900 36px " + FONT;
      var lw = Math.round(ctx.measureText(billStr).width * 0.76);
      aralHaloText(billStr, W / 2, 108, "900 36px " + FONT, KS2.ink, "center", "middle", 8.5, "rgba(252,249,242,0.95)");
      ctx.fillStyle = KS2.lineHalo; ctx.fillRect(Math.round((W - lw) / 2) - 2, 134, lw + 4, 6.5);
      ctx.fillStyle = KS2.gold; ctx.fillRect(Math.round((W - lw) / 2), 135.5, lw, 3.5);
      ctx.restore();
    }

    ks2Callout(pDam, 1140, 260, "水库 → 大坝 → 两国电网", "河还是那条河 · 坝横在国境线上", KS2.gold, ease(seg(p, 0.08, 0.24)));
    ks2DepthHud({ label: "水流进度", value: "全线闭环", sub: "瓜伊拉 · 伊泰普 · 两国电网", progress01: 1.0, accent: KS2.gold, locked: true });
    itaipuChrome();
  };

  // 镜18（探针6）：166.62-175.70s · 正俯视特写 · 闭环站队帧（公平，还是被绑住？）
  DRAW.itaipu_s2_closing_loop = function (p, t) {
    ks2Bg(p);
    itaipuDrawDam(8);
    dsdpDrawGeoPolyline(ITAIPU_GEO.BORDER, 1.0, KS2.crimson, 3.8, [10, 8]);
    dsdpDrawGeoPolyline(ITAIPU_GEO.GRID_PY, 1.0, KS2.cyan, 5.8);
    dsdpDrawGeoPolyline(ITAIPU_GEO.GRID_BR, 1.0, KS2.gold, 5.8);
    dsdpDrawGeoPolyline(ITAIPU_GEO.SURPLUS_RET, 1.0, KS2.crimson, 4.4, [8, 6]);

    var pDam = mapProject(ITAIPU_GEO.DAM_MID);
    var pLeft = mapProject([-54.635, -25.430]);
    var pRight = mapProject([-54.540, -25.425]);

    // 顶部居中无卡终局问句
    var qa = ease(seg(p, 0.03, 0.14));
    if (qa > 0.02) {
      ctx.save(); ctx.globalAlpha = qa;
      var qStr = "签下这份一人一半的条约 · 算公平，还是算被绑住了？";
      ctx.font = "900 36px " + FONT;
      var lw = Math.round(ctx.measureText(qStr).width * 0.74);
      aralHaloText(qStr, W / 2, 108, "900 36px " + FONT, KS2.ink, "center", "middle", 8.5, "rgba(252,249,242,0.95)");
      ctx.fillStyle = KS2.lineHalo; ctx.fillRect(Math.round((W - lw) / 2) - 2, 134, lw + 4, 6.5);
      ctx.fillStyle = KS2.gold; ctx.fillRect(Math.round((W - lw) / 2), 135.5, lw, 3.5);
      ctx.restore();
    }

    // 左右中立站队锚定（去白卡/OPTION卡，引线零交叉）
    var stA = ease(seg(p, 0.06, 0.20));
    ks2Callout(pLeft, 140, 560, "算被绑住了", "用不完的余电 · 只能卖给对方", KS2.crimson, stA);
    ks2Callout(pRight, 1330, 560, "算公平", "一人一半产权 · 换来全国稳定电源", KS2.cyan, stA);

    ks2DepthHud({ label: "伊泰普闭环", value: "50% ｜ 50%", sub: "跨国大坝与分电条约", progress01: 1.0, accent: KS2.gold, locked: true });
    itaipuChrome();
  };

  // ============================================================================
  // S02E09 《阿斯旺高坝 Aswan High Dam》第二季新规则模块（统一引擎一处实现 · 2026-12-27）
  // 跟随主角：一粒顺流北上的尼罗河泥沙（全期路线方向严格统一：南→北 / 下→上）
  // 状态色线：金线=已证实路径（水流北上发电浇地、1956运河筹资线）；青线=水下/被截断路径（泥沙沉入纳赛尔湖底、农田与三角洲断供旧路）
  // 进度指示：「泥沙旅程」常驻左上角 HUD（y=72）只出现一次，与泥沙主角分离
  // ============================================================================
  var ASWAN_GEO = {
    DAM_MID:      [32.8777, 23.9707],
    DAM_POWER:    [32.8855, 23.9718], // 东岸导流渠与12台机组厂房
    DAM_CREST:    [
      [32.8662, 23.9695], [32.8725, 23.9701], [32.8777, 23.9707],
      [32.8855, 23.9715], [32.8930, 23.9721]
    ],
    ASWAN_CITY:   [32.8998, 24.0889],
    KOM_OMBO:     [32.9460, 24.4760],
    LUXOR:        [32.6396, 25.6872],
    QENA:         [32.7160, 26.1550],
    ASYUT:        [31.1830, 27.1810],
    CAIRO:        [31.2357, 30.0444],
    ABU_SIMBEL:   [31.6258, 22.3372],
    WADI_HALFA:   [31.3500, 21.8000],
    SUEZ_PORT:    [32.5500, 29.9670],
    SUEZ_MID:     [32.2720, 30.5960],
    PORT_SAID:    [32.3020, 31.2650],
    // 坝前近景南→北水流（用于镜1/2/8/10）
    FLOW_NEAR_S:  [[32.8740, 23.9420], [32.8758, 23.9540], [32.8770, 23.9640], [32.8777, 23.9692]],
    FLOW_BYPASS:  [[32.8777, 23.9692], [32.8835, 23.9685], [32.8855, 23.9718], [32.8842, 23.9820], [32.8795, 23.9940]],
    // 纳赛尔湖全程（苏丹南端→阿斯旺高坝，约500公里）
    LAKE_NASSER:  [
      [30.55, 20.85], [30.95, 21.30], [31.35, 21.80], [31.63, 22.34],
      [32.15, 22.68], [32.62, 22.98], [32.83, 23.38], [32.86, 23.75], [32.8777, 23.9707]
    ],
    // 下游尼罗河谷（阿斯旺→卢克索→基纳弯→阿斯尤特→开罗，精细贴合真实河谷曲线）
    NILE_VALLEY:  [
      [32.8777, 23.9707], [32.8998, 24.0889], [32.9460, 24.4760], [32.8750, 24.9800],
      [32.5550, 25.3000], [32.6396, 25.6872], [32.7850, 25.9100], [32.7160, 26.1550],
      [32.2400, 26.0500], [31.9500, 26.2500], [31.7000, 26.5500], [31.1830, 27.1810],
      [30.7500, 28.1090], [31.1000, 29.0500], [31.2357, 30.0444]
    ],
    // 尼罗河三角洲两主支（开罗→地中海海岸）
    DELTA_WEST:   [[31.2357, 30.0444], [30.86, 30.75], [30.42, 31.44]],
    DELTA_EAST:   [[31.2357, 30.0444], [31.25, 30.72], [31.82, 31.52]],
    SUEZ_CANAL:   [[32.550, 29.967], [32.350, 30.320], [32.272, 30.596], [32.302, 31.265]],
    SUEZ_FUND:    [[32.8777, 23.9707], [32.750, 25.600], [32.620, 27.900], [32.550, 29.967], [32.302, 31.265]]
  };

  function aswanChrome() {
    ctx.save();
    aralHaloText("超级工程 · 阿斯旺高坝", 72, 24, "900 20px " + FONT, KS2.ink, "left", "middle", 6.5, KS2.halo);
    aralHaloText("23.971°N, 32.878°E · ASWAN HIGH DAM", W - 72, 24, "800 18px Consolas,monospace", KS2.goldText, "right", "middle", 6.5, KS2.halo);
    ctx.restore();
  }

  function aswanDrawDam(lw) {
    dsdpDrawGeoPolyline(ASWAN_GEO.DAM_CREST, 1.0, "#FCF9F2", (lw || 8) + 4.5);
    dsdpDrawGeoPolyline(ASWAN_GEO.DAM_CREST, 1.0, "#475569", lw || 8);
  }

  // 主角写实小模型：一粒顺流北上的尼罗河泥沙（暖赭金岩屑微粒+水波尾迹，沉底态切深青环）
  function aswanSiltGrain(x, y, sc, sunk, t) {
    ctx.save();
    var s = sc || 1;
    var col = sunk ? KS2.cyan : KS2.gold;
    var ph = (t * 0.85) % 1;
    ctx.globalAlpha = (1 - ph) * 0.72;
    ctx.strokeStyle = col; ctx.lineWidth = 2.6;
    ctx.beginPath(); ctx.arc(x, y, (11 + ph * 24) * s, 0, 7); ctx.stroke();
    ctx.globalAlpha = 1;
    ctx.translate(x, y);
    ctx.scale(s, s);
    // 暖白描边底圈保证暗水/亮沙双背景清晰
    ctx.fillStyle = "#FCF9F2";
    ctx.beginPath(); ctx.arc(0, 0, 12.5, 0, 7); ctx.fill();
    // 写实不规则矿物泥沙粒多面体（非卡通）
    ctx.fillStyle = sunk ? "#0E7490" : "#B45309";
    ctx.beginPath();
    ctx.moveTo(-8, -3); ctx.lineTo(-2, -8.5); ctx.lineTo(7, -5);
    ctx.lineTo(8.5, 3); ctx.lineTo(2, 8.5); ctx.lineTo(-6.5, 6); ctx.closePath();
    ctx.fill();
    ctx.fillStyle = sunk ? "#67E8F9" : "#F59E0B";
    ctx.beginPath();
    ctx.moveTo(-4, -3); ctx.lineTo(0, -6); ctx.lineTo(4.5, -2.5); ctx.lineTo(1, 2); ctx.closePath();
    ctx.fill();
    ctx.restore();
  }

  // 镜1（探针1）：0.0–6.38s · 正俯视特写 · 异常物开场：横断尼罗河的墙（长3830m高111m），金线水流自南抵坝
  DRAW.aswan_s2_hook = function (p, t) {
    ks2Bg(p);
    var flowP = easeOutCubic(seg(p, 0.05, 0.82));
    aswanDrawDam(10);
    dsdpDrawGeoPolyline(ASWAN_GEO.FLOW_NEAR_S, flowP, KS2.gold, 6.2);
    var gPos = seikanInterpGeo(ASWAN_GEO.FLOW_NEAR_S, flowP);
    aswanSiltGrain(gPos.x, gPos.y, 1.15, false, t);

    var pDam = mapProject(ASWAN_GEO.DAM_MID);
    ctx.save();
    aralHaloText("长 3,830 米 · 高 111 米", pDam.x, pDam.y - 42, "900 26px " + FONT, KS2.goldText, "center", "middle", 7.4, KS2.halo);
    aralHaloText("出处：埃及水利部 / Wikipedia 阿斯旺高坝工程参数", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pDam, 1120, 225, "横断尼罗河的墙，为什么在这里？", "一堵 3.8 公里宽的巨堤拦住大河", KS2.gold, ease(seg(p, 0.06, 0.22)));
    ks2DepthHud({ label: "泥沙旅程", value: "抵近大坝", sub: "自南向北顺流而下", progress01: 0.08, accent: KS2.gold });
    aswanChrome();
  };

  // 镜2：6.38–11.03s · 推近看细节 · 一粒顺流北上的泥沙到了这里再也过不去（泥沙圆点停住，青线沉底）
  DRAW.aswan_s2_silt_stop = function (p, t) {
    ks2Bg(p);
    aswanDrawDam(11);
    dsdpDrawGeoPolyline(ASWAN_GEO.FLOW_NEAR_S, 1.0, KS2.gold, 5.8);
    var pStop = mapProject(ASWAN_GEO.FLOW_NEAR_S[ASWAN_GEO.FLOW_NEAR_S.length - 1]);
    var sinkP = easeOutCubic(seg(p, 0.16, 0.88));

    // 青线自阻停点向下沉入湖底
    var sx = pStop.x, sy0 = pStop.y, sy1 = pStop.y + 135 * sinkP;
    ctx.save();
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 7.5;
    ctx.beginPath(); ctx.moveTo(sx, sy0); ctx.lineTo(sx, sy1); ctx.stroke();
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 4.0; ctx.setLineDash([8, 6]);
    ctx.beginPath(); ctx.moveTo(sx, sy0); ctx.lineTo(sx, sy1); ctx.stroke();
    ctx.setLineDash([]);
    // 湖底沉积涟漪
    if (sinkP > 0.45) {
      ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 2.6;
      ctx.beginPath(); ctx.ellipse(sx, sy1 + 10, 44 * sinkP, 13 * sinkP, 0, 0, 7); ctx.stroke();
      aralHaloText("沉入湖底", sx + 62, sy1 + 10, "900 22px " + FONT, KS2.cyanHi, "left", "middle", 7.0, KS2.halo);
    }
    ctx.restore();
    aswanSiltGrain(sx, sy1, 1.15, sinkP > 0.35, t);

    ks2Callout({ x: sx, y: sy0 }, 1150, 230, "泥沙，过不去了", "北上通道在坝前截断 · 泥沙开始下沉", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "泥沙旅程", value: "被墙拦住", sub: "主角：一粒尼罗河泥沙", progress01: 0.14, accent: KS2.cyan });
    aswanChrome();
  };

  // 镜3：11.03–21.22s · 沿路线平移跟随 · 几千年每年泛滥，把上游泥沙铺进农田，土地肥一层（证据点1）
  DRAW.aswan_s2_ancient_flood = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.05, 0.86));
    var valleySeg = ASWAN_GEO.NILE_VALLEY.slice(0, 6); // 阿斯旺→卢克索→基纳
    dsdpDrawGeoPolyline(valleySeg, prog, KS2.gold, 6.4);
    var gPos = seikanInterpGeo(valleySeg, prog);

    // 泛滥平原两岸肥沃农田柔和暖金扩散带
    ctx.save();
    for (var i = 1; i <= 4; i++) {
      var fp = i * 0.22;
      if (prog < fp) continue;
      var pt = seikanInterpGeo(valleySeg, fp);
      var a = ease(seg(prog, fp, fp + 0.16));
      ctx.globalAlpha = a * 0.42;
      ctx.fillStyle = "#15803D";
      ctx.beginPath(); ctx.ellipse(pt.x - 24, pt.y, 34, 18, -0.3, 0, 7); ctx.fill();
      ctx.beginPath(); ctx.ellipse(pt.x + 24, pt.y, 34, 18, -0.3, 0, 7); ctx.fill();
      ctx.globalAlpha = a;
      ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pt.x, pt.y, 7.5, 0, 7); ctx.fill();
      ctx.fillStyle = KS2.gold; ctx.beginPath(); ctx.arc(pt.x, pt.y, 4.5, 0, 7); ctx.fill();
    }
    ctx.restore();
    aswanSiltGrain(gPos.x, gPos.y, 1.10, false, t);

    ks2Callout({ x: gPos.x, y: gPos.y }, 1140, 235, "年年泛滥，年年肥田", "上游营养泥沙铺满两岸农田 · 持续数千年", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "历史回看", value: "天然肥田", sub: "南 → 北沿河泛滥平原", progress01: 0.20, accent: KS2.gold });
    aswanChrome();
  };

  // 镜4（探针2）：21.22–30.42s · 拉远交代 · 状态对比：水大了淹村庄 / 水小了闹饥荒（两态交替同框）
  DRAW.aswan_s2_flood_gamble = function (p, t) {
    ks2Bg(p);
    var valleySeg = ASWAN_GEO.NILE_VALLEY.slice(3, 11);
    // 前半场高水位洪灾（暗蓝扩张+红警），后半场低水位干旱（枯褐收缩）
    var phase = clamp(seg(p, 0.42, 0.56), 0, 1);
    var isDrought = p >= 0.48;
    var pLuxor = mapProject(ASWAN_GEO.LUXOR);

    ctx.save();
    // 高水位淹没宽带 vs 低水位窄线
    var riverW = lerp(34, 4.5, phase);
    dsdpDrawGeoPolyline(valleySeg, 1.0, isDrought ? "#92400E" : "#0369A1", riverW);
    dsdpDrawGeoPolyline(valleySeg, 1.0, isDrought ? KS2.crimson : KS2.cyan, 4.0);

    // 左右状态标尺直接长在地图上（无白卡）
    var xL = 380, xR = 1520, yy = 760;
    aralHaloText("高水位：洪水漫岸 · 淹没村庄", xL, yy, "900 24px " + FONT, !isDrought ? KS2.crimsonText : KS2.muted, "center", "middle", 7.2, KS2.halo);
    aralHaloText("低水位：河床干瘦 · 农田饥荒", xR, yy, "900 24px " + FONT, isDrought ? KS2.crimsonText : KS2.muted, "center", "middle", 7.2, KS2.halo);
    // 高亮当前状态底划线
    var ux = isDrought ? xR : xL;
    ctx.fillStyle = KS2.lineHalo; ctx.fillRect(ux - 145, yy + 20, 290, 6);
    ctx.fillStyle = KS2.crimson; ctx.fillRect(ux - 143, yy + 21.5, 286, 3);
    ctx.restore();

    ks2Callout(pLuxor, 1130, 235, "水大水小，都是灾", "埃及人种地 · 等于每年跟尼罗河赌大小", KS2.crimson, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "状态对比", value: isDrought ? "低水 · 饥荒" : "高水 · 淹村", sub: "没有蓄水调节的旧尼罗河", progress01: 0.26, accent: KS2.crimson });
    aswanChrome();
  };

  // 镜5：30.42–47.90s · 沿路线平移跟随 · 1956美英撤援，纳赛尔将苏伊士运河收归国有筹资修坝（证据点2）
  DRAW.aswan_s2_suez_1956 = function (p, t) {
    ks2Bg(p);
    var upP = easeOutCubic(seg(p, 0.05, 0.60));
    var backP = easeOutCubic(seg(p, 0.62, 0.92));
    dsdpDrawGeoPolyline(ASWAN_GEO.NILE_VALLEY, 1.0, KS2.cyan, 4.2);
    dsdpDrawGeoPolyline(ASWAN_GEO.SUEZ_FUND, upP, KS2.gold, 5.8);
    if (upP > 0.72) {
      dsdpDrawGeoPolyline(ASWAN_GEO.SUEZ_CANAL, ease(seg(upP, 0.72, 1.0)), KS2.goldHi, 7.2);
    }
    var pDam = mapProject(ASWAN_GEO.DAM_MID);
    var pSuez = mapProject(ASWAN_GEO.SUEZ_MID);
    var pCairo = mapProject(ASWAN_GEO.CAIRO);

    // 资金线折返示意（运河收入回流修坝）
    if (backP > 0.02) {
      var rev = ASWAN_GEO.SUEZ_FUND.slice().reverse();
      dsdpDrawGeoPolyline(rev, backP, KS2.crimson, 4.4, [10, 7]);
    }
    ctx.save();
    // 关键地标
    var pts = [[pDam, "阿斯旺坝址", KS2.goldText], [pCairo, "开罗", KS2.ink], [pSuez, "苏伊士运河（1956.7.26 国有化）", KS2.crimsonText]];
    for (var i = 0; i < pts.length; i++) {
      ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pts[i][0].x, pts[i][0].y, 9, 0, 7); ctx.fill();
      ctx.fillStyle = KS2.gold; ctx.beginPath(); ctx.arc(pts[i][0].x, pts[i][0].y, 5.2, 0, 7); ctx.fill();
      aralHaloText(pts[i][1], pts[i][0].x + 18, pts[i][0].y, "900 20px " + FONT, pts[i][2], "left", "middle", 6.8, KS2.halo);
    }
    aralHaloText("1956.7.19–20 美英撤回援助 → 7.26 运河国有化筹资", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pSuez, 1100, 230, "1956 · 撤援与运河国有化", "坝还没动工 · 先搅动整个中东", KS2.gold, ease(seg(p, 0.06, 0.20)));
    ks2DepthHud({ label: "资金链条", value: "1956.7", sub: "美英撤援 → 运河筹资", progress01: 0.34, accent: KS2.gold });
    aswanChrome();
  };

  // 镜6：47.90–56.59s · 推近看细节 · 苏联接手，1960年1月开工，参照系锚定阿斯旺城
  DRAW.aswan_s2_soviet_1960 = function (p, t) {
    ks2Bg(p);
    aswanDrawDam(8);
    var pDam = mapProject(ASWAN_GEO.DAM_MID);
    var pCity = mapProject(ASWAN_GEO.ASWAN_CITY);
    var buildP = easeOutCubic(seg(p, 0.12, 0.84));

    ctx.save();
    // 锚定阿斯旺城与上游高坝施工面
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pCity.x, pCity.y, 10, 0, 7); ctx.fill();
    ctx.fillStyle = KS2.ink; ctx.beginPath(); ctx.arc(pCity.x, pCity.y, 5.5, 0, 7); ctx.fill();
    aralHaloText("阿斯旺城（下游锚点）", pCity.x + 20, pCity.y, "900 21px " + FONT, KS2.ink, "left", "middle", 6.8, KS2.halo);
    // 施工展开脉冲环
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 3.2; ctx.setLineDash([8, 6]);
    ctx.beginPath(); ctx.arc(pDam.x, pDam.y, 26 + buildP * 44, 0, 7); ctx.stroke();
    ctx.setLineDash([]);
    aralHaloText("苏联提供贷款、莫斯科水电设计院方案与重型设备 · 1960.1.9 一期开工", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pDam, 1130, 235, "1960 · 苏联接手开工", "出钱、出工程师、出设备 · 高坝正式动工", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "建设节点", value: "1960.1", sub: "阿斯旺高坝正式开工", progress01: 0.40, accent: KS2.gold });
    aswanChrome();
  };

  // 镜7（探针3）：56.59–65.14s · 正俯视特写 · 约束可视化：岩石黏土巨堤剖面模型（坝底宽980m，填料约4300万m³）
  DRAW.aswan_s2_embankment_980 = function (p, t) {
    ks2Bg(p);
    aswanDrawDam(10);
    var pDam = mapProject(ASWAN_GEO.DAM_MID);
    var scP = easeOutCubic(seg(p, 0.08, 0.72));

    // 写实梯形堆石黏土心墙剖面小模型（深色半透明底带贴于画面下方，无白卡！）
    ctx.save();
    var bx = 460, by = 782, bw = 1000, bh = 148;
    // 底部极克制暗半透衬带保障堆石剖面锐利度
    ctx.fillStyle = "rgba(11,25,44,0.82)";
    ctx.beginPath(); ctx.roundRect(bx - 30, by - bh - 56, bw + 60, bh + 94, 8); ctx.fill();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.0;
    ctx.strokeRect(bx - 30, by - bh - 56, bw + 60, bh + 94);

    // 堆石梯形主体（宽底980m vs 窄顶40m 真实比例感）
    var topW = 64, baseW = Math.round(bw * 0.88 * scP);
    var cx = bx + bw * 0.5;
    ctx.fillStyle = "#78716C"; // 岩石堆填
    ctx.beginPath();
    ctx.moveTo(cx - baseW * 0.5, by);
    ctx.lineTo(cx - topW * 0.5, by - bh);
    ctx.lineTo(cx + topW * 0.5, by - bh);
    ctx.lineTo(cx + baseW * 0.5, by);
    ctx.closePath(); ctx.fill();
    // 黏土防渗心墙
    ctx.fillStyle = "#B45309";
    ctx.beginPath();
    ctx.moveTo(cx - baseW * 0.14, by);
    ctx.lineTo(cx - topW * 0.30, by - bh + 8);
    ctx.lineTo(cx + topW * 0.30, by - bh + 8);
    ctx.lineTo(cx + baseW * 0.14, by);
    ctx.closePath(); ctx.fill();
    ctx.strokeStyle = "#FCF9F2"; ctx.lineWidth = 2.4;
    ctx.beginPath();
    ctx.moveTo(cx - baseW * 0.5, by); ctx.lineTo(cx - topW * 0.5, by - bh);
    ctx.lineTo(cx + topW * 0.5, by - bh); ctx.lineTo(cx + baseW * 0.5, by); ctx.stroke();

    // 尺度标尺（底宽980m / 顶宽40m / 填料4300万m³）
    ctx.fillStyle = "#F8FAFC"; ctx.font = "800 18px " + FONT; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText("黏土防渗心墙 + 岩石堆填巨堤（顶宽 40 米）", cx, by - bh - 24);
    ctx.fillStyle = KS2.hudGold; ctx.font = "900 22px Consolas,monospace";
    ctx.fillText("◄──────────── 坝底宽 980 米 · 填料约 4,300 万立方米 ────────────►", cx, by + 20);
    aralHaloText("出处：埃及水利部（MWRI）高坝堆石结构参数", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pDam, 1130, 225, "坝底宽 980 米的巨堤", "不是混凝土薄墙 · 是岩石黏土堆起的人造山体", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "结构约束", value: "堆石巨堤", sub: "岩石 + 黏土防渗心墙", progress01: 0.46, accent: KS2.gold });
    aswanChrome();
  };

  // 镜8（探针4）：65.14–74.33s · 沿路线平移跟随 · 1964改道蓄水，泥沙撞墙沉底（青线沉底 + 金线水流绕东岸北上分叉，证据点3）
  DRAW.aswan_s2_diversion_1964 = function (p, t) {
    ks2Bg(p);
    aswanDrawDam(9);
    var inP = easeOutCubic(seg(p, 0.04, 0.46));
    var splitP = easeOutCubic(seg(p, 0.46, 0.90));
    dsdpDrawGeoPolyline(ASWAN_GEO.FLOW_NEAR_S, inP, KS2.gold, 6.0);
    // 金线水流经东岸导流渠继续北上
    if (splitP > 0.02) {
      dsdpDrawGeoPolyline(ASWAN_GEO.FLOW_BYPASS, splitP, KS2.gold, 5.8);
    }
    // 泥沙抵坝后沿青线沉入湖底
    var pHit = mapProject(ASWAN_GEO.FLOW_NEAR_S[ASWAN_GEO.FLOW_NEAR_S.length - 1]);
    var gPos = inP < 1 ? seikanInterpGeo(ASWAN_GEO.FLOW_NEAR_S, inP) : { x: pHit.x - 45 * splitP, y: pHit.y + 72 * splitP };
    if (splitP > 0.02) {
      ctx.save();
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 7.0;
      ctx.beginPath(); ctx.moveTo(pHit.x, pHit.y); ctx.lineTo(gPos.x, gPos.y); ctx.stroke();
      ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 3.8; ctx.setLineDash([7, 5]);
      ctx.beginPath(); ctx.moveTo(pHit.x, pHit.y); ctx.lineTo(gPos.x, gPos.y); ctx.stroke();
      ctx.setLineDash([]);
      aralHaloText("泥沙沉入湖底", gPos.x - 18, gPos.y + 28, "900 20px " + FONT, KS2.cyanHi, "right", "middle", 6.8, KS2.halo);
      var wPos = seikanInterpGeo(ASWAN_GEO.FLOW_BYPASS, splitP);
      aralHaloText("清水绕坝北上 ↑", wPos.x - 24, wPos.y - 18, "900 20px " + FONT, KS2.goldText, "right", "middle", 6.8, KS2.halo);
      ctx.restore();
    }
    aswanSiltGrain(gPos.x, gPos.y, 1.15, splitP > 0.15, t);

    ks2Callout(pHit, 1180, 210, "1964 · 泥沙沉底", "尼罗河改道蓄水 · 清水北上，泥沙留下", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "泥沙旅程", value: "1964 截流", sub: "金线水北上 · 青线沙沉底", progress01: 0.52, accent: KS2.cyan });
    aswanChrome();
  };

  // 镜9：74.33–83.37s · 拉远交代 · 纳赛尔湖向南伸进苏丹，长约500公里，最高水位总库容约1690亿立方米
  DRAW.aswan_s2_nasser_500km = function (p, t) {
    ks2Bg(p);
    var lakeP = easeOutCubic(seg(p, 0.06, 0.85));
    // 自坝向南点亮500公里长湖
    var revLake = ASWAN_GEO.LAKE_NASSER.slice().reverse();
    dsdpDrawGeoPolyline(revLake, lakeP, KS2.cyan, 8.5);
    dsdpDrawGeoPolyline(revLake, lakeP, KS2.goldHi, 3.2);
    aswanDrawDam(6);

    var pDam = mapProject(ASWAN_GEO.DAM_MID);
    var pSudan = mapProject(ASWAN_GEO.WADI_HALFA);
    ctx.save();
    // 埃及/苏丹22°N国界参考虚线
    var bL = mapProject([30.20, 22.00]), bR = mapProject([33.80, 22.00]);
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 5;
    ctx.beginPath(); ctx.moveTo(bL.x, bL.y); ctx.lineTo(bR.x, bR.y); ctx.stroke();
    ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 2.2; ctx.setLineDash([10, 7]);
    ctx.beginPath(); ctx.moveTo(bL.x, bL.y); ctx.lineTo(bR.x, bR.y); ctx.stroke();
    ctx.setLineDash([]);
    aralHaloText("埃及", bR.x - 120, bR.y - 22, "900 20px " + FONT, KS2.ink, "right", "middle", 6.5, KS2.halo);
    aralHaloText("苏丹", bR.x - 120, bR.y + 24, "900 20px " + FONT, KS2.ink, "right", "middle", 6.5, KS2.halo);
    aralHaloText("最高水位总库容约 1,690 亿立方米（埃及水利部 183m 最高水位口径）", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pDam, 1130, 230, "纳赛尔湖 · 约 500 公里", "坝后大湖向南伸进苏丹境内", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "库区尺度", value: "500 km", sub: "跨埃及与苏丹巨型水库", progress01: 0.58, accent: KS2.cyan });
    aswanChrome();
  };

  // 镜10：83.37–93.58s · 推近看细节 · 1970建成约10亿美元，12台水轮机装机210万千瓦，年发电约100亿度（证据点4）
  DRAW.aswan_s2_power_100b = function (p, t) {
    ks2Bg(p);
    aswanDrawDam(9);
    dsdpDrawGeoPolyline(ASWAN_GEO.FLOW_BYPASS, easeOutCubic(seg(p, 0.06, 0.80)), KS2.gold, 6.2);
    var pPow = mapProject(ASWAN_GEO.DAM_POWER);
    var litN = Math.min(12, Math.floor(easeOutCubic(seg(p, 0.08, 0.80)) * 12) + 1);

    // 东岸厂房 12 台水轮机节点紧贴真实发电厂位置
    ctx.save();
    for (var i = 0; i < 12; i++) {
      var frac = (i - 5.5) / 6;
      var ux = pPow.x + frac * 110;
      var uy = pPow.y + frac * 16;
      ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(ux, uy, 8.2, 0, 7); ctx.fill();
      ctx.fillStyle = i < litN ? KS2.gold : "#64748B";
      ctx.beginPath(); ctx.arc(ux, uy, 5.0, 0, 7); ctx.fill();
    }
    aralHaloText("1970 年建成 · 造价约 10 亿美元 · 装机 210 万千瓦（12×175 MW）", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pPow, 1080, 230, "12 台机组 · 年发电约 100 亿度", "东岸水轮机把尼罗河落差变成电流", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "发电投产", value: litN + " / 12 台", sub: "1970 建成 · 造价约 10 亿美元", progress01: litN / 12, accent: KS2.gold });
    aswanChrome();
  };

  // 镜11：93.58–102.16s · 沿路线平移跟随 · 装机超1960全国总量两倍，灯能亮、工厂能转、电费有了着落
  DRAW.aswan_s2_lights_grid = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.05, 0.86));
    var valleySeg = ASWAN_GEO.NILE_VALLEY.slice(0, 8);
    dsdpDrawGeoPolyline(valleySeg, prog, KS2.gold, 6.2);

    // 沿岸城镇节点逐个亮起金光
    var towns = [
      { pt: ASWAN_GEO.ASWAN_CITY, name: "阿斯旺", at: 0.10 },
      { pt: ASWAN_GEO.KOM_OMBO,   name: "科姆翁布", at: 0.28 },
      { pt: ASWAN_GEO.LUXOR,      name: "卢克索", at: 0.50 },
      { pt: ASWAN_GEO.QENA,       name: "基纳", at: 0.66 },
      { pt: ASWAN_GEO.ASYUT,      name: "阿斯尤特", at: 0.82 }
    ];
    ctx.save();
    for (var i = 0; i < towns.length; i++) {
      if (prog < towns[i].at) continue;
      var tp = mapProject(towns[i].pt);
      var a = ease(seg(prog, towns[i].at, towns[i].at + 0.14));
      ctx.globalAlpha = a * 0.65;
      ctx.strokeStyle = KS2.goldHi; ctx.lineWidth = 3.0;
      ctx.beginPath(); ctx.arc(tp.x, tp.y, 18, 0, 7); ctx.stroke();
      ctx.globalAlpha = a;
      ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(tp.x, tp.y, 9.5, 0, 7); ctx.fill();
      ctx.fillStyle = KS2.gold; ctx.beginPath(); ctx.arc(tp.x, tp.y, 5.5, 0, 7); ctx.fill();
      aralHaloText(towns[i].name, tp.x + 18, tp.y, "900 19px " + FONT, KS2.goldText, "left", "middle", 6.5, KS2.halo);
    }
    aralHaloText("建成初期装机超过 1960 年埃及全国总量的两倍", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    var curPos = seikanInterpGeo(valleySeg, prog);
    ks2Callout({ x: curPos.x, y: curPos.y }, 1140, 235, "灯能亮，工厂能转", "沿河城镇接入稳定电源 · 电费有了着落", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "全国电网", value: "> 2× 1960", sub: "沿尼罗河谷向北送电", progress01: 0.66, accent: KS2.gold });
    aswanChrome();
  };

  // 镜12：102.16–116.89s · 拉远交代 · 灌溉面积增加约三分之一，一年两三茬，七八十年代干旱顶住（证据点5）
  DRAW.aswan_s2_irrigation_drought = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.06, 0.85));
    var valleySeg = ASWAN_GEO.NILE_VALLEY.slice(0, 8);
    // 沿河常年绿带在沙漠背景中铺展
    ctx.save();
    ctx.globalAlpha = 0.42 * prog;
    dsdpDrawGeoPolyline(valleySeg, prog, "#16A34A", 28);
    ctx.restore();
    dsdpDrawGeoPolyline(valleySeg, prog, KS2.gold, 5.6);

    var pMid = mapProject(ASWAN_GEO.LUXOR);
    ctx.save();
    aralHaloText("常年灌溉：一熟 → 一年两三茬 · 1970s–80s 连年干旱未断水", W * 0.5, 785, "900 25px " + FONT, KS2.ink, "center", "middle", 7.4, KS2.halo);
    aralHaloText("出处：Britannica / Wikipedia（新垦约 84 万公顷，顶住 1972–73 与 1983–87 干旱）", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pMid, 1130, 235, "灌溉面积 +约三分之一", "湖里存的水顶住连年干旱 · 农田城市不断水", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "保灌抗旱", value: "两三茬 / 年", sub: "1970s–80s 干旱不断水", progress01: 0.72, accent: KS2.gold });
    aswanChrome();
  };

  // 镜13：116.89–131.91s · 沿路线平移跟随 · 约1亿吨泥沙沉湖底，田里买化肥，三角洲海岸被海水啃掉
  DRAW.aswan_s2_silt_delta = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.06, 0.86));
    // 清水金线抵达开罗，泥沙旧路以青色虚线延伸至三角洲断裂
    var northSeg = ASWAN_GEO.NILE_VALLEY.slice(8);
    dsdpDrawGeoPolyline(northSeg, 1.0, KS2.gold, 5.2);
    dsdpDrawGeoPolyline(ASWAN_GEO.DELTA_WEST, prog, KS2.cyan, 5.2, [10, 8]);
    dsdpDrawGeoPolyline(ASWAN_GEO.DELTA_EAST, prog, KS2.cyan, 5.2, [10, 8]);

    // 三角洲海岸线侵蚀警示点（拉希德/达米埃塔河口）
    var e1 = mapProject(ASWAN_GEO.DELTA_WEST[2]), e2 = mapProject(ASWAN_GEO.DELTA_EAST[2]);
    if (prog > 0.55) {
      var ea = ease(seg(prog, 0.55, 0.85));
      ctx.save(); ctx.globalAlpha = ea;
      var erodes = [[e1, "拉希德河口 · 海岸侵蚀"], [e2, "达米埃塔河口 · 海岸侵蚀"]];
      for (var i = 0; i < erodes.length; i++) {
        ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 3.2;
        ctx.beginPath(); ctx.arc(erodes[i][0].x, erodes[i][0].y, 20, 0, 7); ctx.stroke();
        aralHaloText(erodes[i][1], erodes[i][0].x, erodes[i][0].y - 34, "900 19px " + FONT, KS2.crimsonText, "center", "middle", 6.8, KS2.halo);
      }
      ctx.restore();
    }
    ctx.save();
    aralHaloText("过去每年约 1 亿吨泥沙入下游（原沉积约 1.2–1.3 亿吨）· 如今绝大部分沉湖底", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(mapProject(ASWAN_GEO.CAIRO), 1130, 235, "泥沙到不了田里了", "农田依赖化肥 · 三角洲海岸被海水啃蚀", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "泥沙代价", value: "断供下游", sub: "化肥账单 + 三角洲侵蚀", progress01: 0.78, accent: KS2.cyan });
    aswanChrome();
  };

  // 镜14：131.91–140.72s · 正俯视特写 · 约束可视化：沙漠湖面年蒸发约100亿至150亿立方米水
  DRAW.aswan_s2_evaporation = function (p, t) {
    ks2Bg(p);
    var pLake = mapProject([32.50, 23.18]);
    // 沙漠湖面写实上升水汽流线（极克制细青线向上升腾，非卡通云朵）
    ctx.save();
    var cols = [-170, -85, 0, 85, 170];
    for (var i = 0; i < cols.length; i++) {
      var bx = pLake.x + cols[i];
      var by0 = pLake.y + 70 + (i % 2) * 26;
      var ph = (t * 0.55 + i * 0.21) % 1;
      var curY = by0 - ph * 165;
      ctx.globalAlpha = Math.sin(ph * Math.PI) * 0.88;
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 6.2;
      ctx.beginPath();
      for (var dy = 0; dy <= 70; dy += 7) {
        var wx = bx + Math.sin((dy * 0.11) + t * 3 + i) * 9;
        if (dy === 0) ctx.moveTo(wx, curY + dy); else ctx.lineTo(wx, curY + dy);
      }
      ctx.stroke();
      ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 3.0; ctx.stroke();
      // 细上行箭头
      ctx.beginPath(); ctx.moveTo(bx - 7, curY + 10); ctx.lineTo(bx, curY - 2); ctx.lineTo(bx + 7, curY + 10); ctx.stroke();
    }
    ctx.globalAlpha = 1;
    aralHaloText("年蒸发约 100 亿至 150 亿立方米水（设计预期 100 亿 · 实测区间 100–150 亿）", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pLake, 1130, 230, "防旱的湖，天天漏水", "湖面摊在撒哈拉烈日下 · 每年大量蒸发", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "沙漠蒸发", value: "100–150 亿m³", sub: "每年蒸发损水区间", progress01: 0.84, accent: KS2.cyan });
    aswanChrome();
  };

  // 镜15（探针5）：140.72–150.35s · 拉远交代 · 努比亚村庄被淹，埃及和苏丹约10万人搬家（口径9–12万，证据点6）
  DRAW.aswan_s2_nubia_relocate = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.08, 0.84));
    dsdpDrawGeoPolyline(ASWAN_GEO.LAKE_NASSER, 1.0, KS2.cyan, 7.2);

    // 淹没的努比亚村庄点 → 新安置区青线/红线迁移示意
    var migs = [
      [[32.60, 23.05], [32.95, 24.48], "迁至科姆翁布（埃及侧）"],
      [[32.30, 22.72], [32.85, 24.30], ""],
      [[31.35, 21.80], [32.35, 21.35], "瓦迪哈勒法 → 新哈勒法（苏丹侧）"]
    ];
    ctx.save();
    for (var i = 0; i < migs.length; i++) {
      var p0 = mapProject(migs[i][0]), p1 = mapProject(migs[i][1]);
      var cx = lerp(p0.x, p1.x, prog), cy = lerp(p0.y, p1.y, prog);
      // 淹没原村青圈
      ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 2.6;
      ctx.beginPath(); ctx.arc(p0.x, p0.y, 14, 0, 7); ctx.stroke();
      // 迁移虚线
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 5.0;
      ctx.beginPath(); ctx.moveTo(p0.x, p0.y); ctx.lineTo(cx, cy); ctx.stroke();
      ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 2.6; ctx.setLineDash([7, 5]);
      ctx.beginPath(); ctx.moveTo(p0.x, p0.y); ctx.lineTo(cx, cy); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(cx, cy, 8.5, 0, 7); ctx.fill();
      ctx.fillStyle = KS2.crimson; ctx.beginPath(); ctx.arc(cx, cy, 5.0, 0, 7); ctx.fill();
      if (migs[i][2] && prog > 0.55) {
        var alignLeft = i === 0;
        aralHaloText(migs[i][2], alignLeft ? p1.x - 18 : p1.x + 18, p1.y, "900 19px " + FONT, KS2.crimsonText, alignLeft ? "right" : "left", "middle", 6.5, KS2.halo);
      }
    }
    aralHaloText("口径说明：各权威研究估计 9 万至 12 万余人（埃及侧与苏丹侧各约 5 万人）", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(mapProject([32.30, 22.72]), 1110, 195, "约 10 万人搬家（口径 9–12 万）", "湖水淹没努比亚村庄 · 代价落在人身上", KS2.crimson, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "库区移民", value: "9–12 万人", sub: "埃及与苏丹努比亚搬迁", progress01: 0.88, accent: KS2.crimson });
    aswanChrome();
  };

  // 镜16：150.35–159.50s · 推近看细节 · 真实影像一插：阿布辛贝神庙切成1035块抬高60多米，22处古迹搬高处
  DRAW.aswan_s2_abu_simbel = function (p, t) {
    ks2Bg(p);
    var pAbu = mapProject(ASWAN_GEO.ABU_SIMBEL);
    var imgA = ease(seg(p, 0.04, 0.16));

    // UNESCO 真实历史影像一插（深底装裱无白卡，标注来源与 CC BY-SA 3.0 igo）
    if (imgA > 0.02 && ASWAN_ABU_IMG) {
      var px = 112, py = 345, pw = 490, ph = Math.round(pw * (ASWAN_ABU_IMG.height / ASWAN_ABU_IMG.width));
      ctx.save(); ctx.globalAlpha = imgA;
      ctx.fillStyle = "rgba(11,25,44,0.92)";
      ctx.fillRect(px - 6, py - 6, pw + 12, ph + 44);
      ctx.drawImage(ASWAN_ABU_IMG, px, py, pw, ph);
      ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.6;
      ctx.strokeRect(px - 6, py - 6, pw + 12, ph + 44);
      ctx.font = "700 16px " + FONT; ctx.fillStyle = "#F8FAFC";
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.fillText("档案实拍：阿布辛贝切割吊装（UNESCO · CC BY-SA 3.0 igo）", px + 4, py + ph + 19);
      ctx.restore();
    }

    // 抬高 60+ 米细箭头示意
    var liftP = easeOutCubic(seg(p, 0.14, 0.80));
    ctx.save();
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 6.5;
    ctx.beginPath(); ctx.moveTo(pAbu.x, pAbu.y + 40); ctx.lineTo(pAbu.x, pAbu.y + 40 - 95 * liftP); ctx.stroke();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 3.2;
    ctx.beginPath(); ctx.moveTo(pAbu.x, pAbu.y + 40); ctx.lineTo(pAbu.x, pAbu.y + 40 - 95 * liftP); ctx.stroke();
    aralHaloText("抬高 60 多米 ↑", pAbu.x + 18, pAbu.y - 25, "900 22px " + FONT, KS2.goldText, "left", "middle", 7.0, KS2.halo);
    aralHaloText("UNESCO 努比亚抢救行动（1964–1968）：共迁 22 处古迹", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pAbu, 1110, 230, "神庙切成 1,035 块搬家", "阿布辛贝抬高重组 · 22 处古迹抢救至高处", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "古迹抢救", value: "22 处古迹", sub: "阿布辛贝切块整体抬高", progress01: 0.93, accent: KS2.gold });
    aswanChrome();
  };

  // 镜17：159.50–171.68s · 拉远交代 · 全程路线一次看全：金线水流北上发电浇地，青线泥沙止于湖底，账单落锤
  DRAW.aswan_s2_ledger_bill = function (p, t) {
    ks2Bg(p);
    dsdpDrawGeoPolyline(ASWAN_GEO.LAKE_NASSER, 1.0, KS2.cyan, 6.2);
    dsdpDrawGeoPolyline(ASWAN_GEO.NILE_VALLEY, 1.0, KS2.gold, 5.8);
    dsdpDrawGeoPolyline(ASWAN_GEO.DELTA_WEST, 1.0, KS2.cyan, 4.4, [8, 6]);
    dsdpDrawGeoPolyline(ASWAN_GEO.DELTA_EAST, 1.0, KS2.cyan, 4.4, [8, 6]);
    aswanDrawDam(6);

    var pDam = mapProject(ASWAN_GEO.DAM_MID);
    aswanSiltGrain(pDam.x, pDam.y + 18, 0.95, true, t);

    // 顶部居中无卡账单落锤
    var ba = ease(seg(p, 0.06, 0.22));
    if (ba > 0.02) {
      ctx.save(); ctx.globalAlpha = ba;
      var billStr = "洪水听话 · 电灯长明 · 化肥账单 · 搬走的村庄";
      ctx.font = "900 36px " + FONT;
      var lw = Math.round(ctx.measureText(billStr).width * 0.78);
      aralHaloText(billStr, W / 2, 108, "900 36px " + FONT, KS2.ink, "center", "middle", 8.5, "rgba(252,249,242,0.95)");
      ctx.fillStyle = KS2.lineHalo; ctx.fillRect(Math.round((W - lw) / 2) - 2, 134, lw + 4, 6.5);
      ctx.fillStyle = KS2.gold; ctx.fillRect(Math.round((W - lw) / 2), 135.5, lw, 3.5);
      ctx.restore();
    }

    ks2Callout(pDam, 1120, 260, "约 10 亿美元，换来什么", "泥沙沉在湖底 · 水继续北上发电浇地", KS2.gold, ease(seg(p, 0.08, 0.24)));
    ks2DepthHud({ label: "账单落锤", value: "全线闭环", sub: "金线水流北上 · 青线泥沙沉底", progress01: 0.98, accent: KS2.gold });
    aswanChrome();
  };

  // 镜18（探针6）：171.68–178.85s · 拉远交代 · 闭环站队帧（高坝+纳赛尔湖+北上金线+湖底青线同框，修这座坝 / 年年赌命）
  DRAW.aswan_s2_closing_loop = function (p, t) {
    ks2Bg(p);
    aswanDrawDam(9);
    dsdpDrawGeoPolyline(ASWAN_GEO.FLOW_NEAR_S, 1.0, KS2.cyan, 6.2);
    dsdpDrawGeoPolyline(ASWAN_GEO.FLOW_BYPASS, 1.0, KS2.gold, 6.4);
    var pDam = mapProject(ASWAN_GEO.DAM_MID);
    var pSouth = mapProject([32.8755, 23.9520]);
    var pNorth = mapProject([32.8842, 23.9840]);
    aswanSiltGrain(pSouth.x, pSouth.y, 1.05, true, t);

    // 顶部居中无卡终局问句
    var qa = ease(seg(p, 0.03, 0.16));
    if (qa > 0.02) {
      ctx.save(); ctx.globalAlpha = qa;
      var qStr = "如果是你 · 会修这座坝，还是让尼罗河继续年年赌命？";
      ctx.font = "900 35px " + FONT;
      var lw = Math.round(ctx.measureText(qStr).width * 0.76);
      aralHaloText(qStr, W / 2, 108, "900 35px " + FONT, KS2.ink, "center", "middle", 8.5, "rgba(252,249,242,0.95)");
      ctx.fillStyle = KS2.lineHalo; ctx.fillRect(Math.round((W - lw) / 2) - 2, 134, lw + 4, 6.5);
      ctx.fillStyle = KS2.gold; ctx.fillRect(Math.round((W - lw) / 2), 135.5, lw, 3.5);
      ctx.restore();
    }

    // 左右中立站队锚定（去白卡/OPTION卡，引线零交叉）
    var stA = ease(seg(p, 0.06, 0.22));
    ks2Callout(pSouth, 140, 560, "修这座坝", "洪水听话 · 电灯长明 · 干旱不断水", KS2.gold, stA);
    ks2Callout(pNorth, 1310, 560, "年年赌命", "留住天然泥沙肥田与努比亚家园", KS2.cyan, stA);

    ks2DepthHud({ label: "阿斯旺闭环", value: "泥沙止步", sub: "纳赛尔湖 · 高坝 · 尼罗河", progress01: 1.0, accent: KS2.gold, locked: true });
    aswanChrome();
  };

  // ============================================================================
  // S02E10 《派珀·阿尔法平台 Piper Alpha》第二季新规则模块（统一引擎一处实现 · 2026-12-27）
  // 跟随主角：一股凝析气（写实气团/压力节点，非卡通）
  // 状态色线：金线=已证实路径（泵A法兰泄漏→气体压缩模块→管线破裂供气）；青线=水下路径（塔坦/MCP-01/克莱莫三条海底输气管及正常外输弗洛塔路线）
  // 进度指示：时间进度（21:45 → 23:50）常驻左上角 HUD（y=72）只出现一次，与凝析气主角分离
  // 严肃克制铁律：严禁火场惨状与血腥特写，爆炸与崩塌全用工程模块轮廓与矢量金线推演；伤亡精确区分 165+2=167
  // ============================================================================
  var PIPER_GEO = {
    PIPER:      [ 0.250, 58.467], // 派珀·阿尔法平台 58°28'N 0°15'E
    TARTAN:     [ 0.075, 58.368], // 塔坦平台（18" 气管 12 miles）
    CLAYMORE:   [-0.255, 58.449], // 克莱莫平台（16" 气管 22 miles）
    MCP01:      [-0.323, 58.859], // MCP-01 增压站（18" 气管 34 miles）
    ABERDEEN:   [-2.094, 57.150], // 阿伯丁（西南约190公里）
    ST_FERGUS:  [-1.835, 57.580], // 圣弗格斯气站
    FLOTTA:     [-3.120, 58.835], // 奥克尼群岛弗洛塔油站（30" 主输油管 128 miles）
    ABER_LINE:  [[-2.094, 57.150], [-1.100, 57.750], [-0.350, 58.150], [0.250, 58.467]],
    EXPORT_OIL: [[0.250, 58.467], [-0.450, 58.560], [-1.500, 58.690], [-2.400, 58.780], [-3.120, 58.835]],
    PIPE_TARTAN:[[0.075, 58.368], [0.165, 58.415], [0.250, 58.467]],
    PIPE_MCP01: [[-0.323, 58.859], [-0.050, 58.680], [0.250, 58.467]],
    PIPE_CLAY:  [[-0.255, 58.449], [0.000, 58.458], [0.250, 58.467]]
  };

  function piperChrome() {
    ctx.save();
    aralHaloText("超级工程 · 派珀·阿尔法平台", 72, 24, "900 20px " + FONT, KS2.ink, "left", "middle", 6.5, KS2.halo);
    aralHaloText("58.467°N, 0.250°E · PIPER ALPHA", W - 72, 24, "800 18px Consolas,monospace", KS2.goldText, "right", "middle", 6.5, KS2.halo);
    ctx.restore();
  }

  // 主角写实小模型：一股凝析气（压力脉冲环 + 半透明气态微粒团，非卡通）
  function piperGasNode(x, y, sc, isHazard, t) {
    ctx.save();
    var s = sc || 1;
    var col = isHazard ? KS2.gold : KS2.cyan;
    var ph = (t * 1.0) % 1;
    ctx.globalAlpha = (1 - ph) * 0.78;
    ctx.strokeStyle = col; ctx.lineWidth = 2.6;
    ctx.beginPath(); ctx.arc(x, y, (12 + ph * 28) * s, 0, 7); ctx.stroke();
    ctx.globalAlpha = 1;
    // 暖白衬圈 + 精密气态压力核心
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(x, y, 11.5 * s, 0, 7); ctx.fill();
    ctx.fillStyle = col; ctx.beginPath(); ctx.arc(x, y, 7.2 * s, 0, 7); ctx.fill();
    ctx.fillStyle = "#FEF3C7"; ctx.beginPath(); ctx.arc(x - 2 * s, y - 2 * s, 2.5 * s, 0, 7); ctx.fill();
    ctx.restore();
  }

  // 写实北海钢铁钻采平台俯视/等轴工程模型（非卡通，桁架钢甲板+直升机坪+井架+四模块轮廓；文字严格按屏幕像素绘制，零溢出零重叠）
  function piperPlatformModel(cx, cy, sc, opts) {
    opts = opts || {};
    var s = sc || 1;
    var showLabels = s >= 0.9;
    ctx.save();
    ctx.translate(cx, cy);
    // 钢甲板几何按屏幕缩放计算（避免缩放文字导致模块字溢出！）
    var deckW = 460 * s, deckH = 190 * s;
    // 深海投影
    ctx.fillStyle = "rgba(11,25,44,0.62)";
    ctx.fillRect(-deckW * 0.5 + 8 * s, -deckH * 0.5 + 8 * s, deckW, deckH);
    // 主钢甲板底座与桁架边沿
    ctx.fillStyle = "#334155";
    ctx.strokeStyle = "#F8FAFC"; ctx.lineWidth = Math.max(2.0, 2.8 * Math.min(s, 1.3));
    ctx.fillRect(-deckW * 0.5, -deckH * 0.5, deckW, deckH);
    ctx.strokeRect(-deckW * 0.5, -deckH * 0.5, deckW, deckH);
    // 四大工程模块分区（D生活/控制 | C气体压缩 | B油气分离 | A井口）
    var pad = 10 * s, gap = 8 * s;
    var mw = (deckW - pad * 2 - gap * 3) / 4;
    var mh = deckH - pad * 2;
    var mods = [
      { idx: 0, lbl: "D 模块", name: "控制/生活", col: opts.hlD ? "#B91C1C" : "#1E293B" },
      { idx: 1, lbl: "C 模块", name: "气体压缩",  col: opts.hlC ? "#D97706" : "#1E3A5F" },
      { idx: 2, lbl: "B 模块", name: "油气分离",  col: "#1E293B" },
      { idx: 3, lbl: "A 模块", name: "井口作业",  col: "#1E293B" }
    ];
    for (var i = 0; i < mods.length; i++) {
      var m = mods[i];
      if (opts.dropD && i === 0) continue;
      var mx = -deckW * 0.5 + pad + i * (mw + gap);
      var my = -mh * 0.5;
      ctx.fillStyle = m.col;
      ctx.fillRect(mx, my, mw, mh);
      ctx.strokeStyle = "#94A3B8"; ctx.lineWidth = Math.max(1.2, 1.8 * Math.min(s, 1.2));
      ctx.strokeRect(mx, my, mw, mh);
      if (showLabels) {
        ctx.fillStyle = "#F8FAFC"; ctx.font = "900 22px Consolas,monospace";
        ctx.textAlign = "center"; ctx.textBaseline = "middle";
        ctx.fillText(m.lbl, mx + mw * 0.5, my + mh * 0.30);
        ctx.font = "700 17px " + FONT; ctx.fillStyle = "#E2E8F0";
        ctx.fillText(m.name, mx + mw * 0.5, my + mh * 0.53);
      }
    }
    // 西侧直升机坪标记（仅大比例模型绘制，非生活模块沉降态）
    if (showLabels && !opts.dropD) {
      ctx.strokeStyle = "rgba(248,250,252,0.45)"; ctx.lineWidth = 1.6;
      ctx.beginPath(); ctx.arc(-deckW * 0.5 - 26 * s, 0, 22 * s, 0, 7); ctx.stroke();
    }
    // 东侧火炬臂（细钢桁架线）
    ctx.strokeStyle = "#E2E8F0"; ctx.lineWidth = Math.max(1.8, 2.4 * Math.min(s, 1.2));
    ctx.beginPath();
    ctx.moveTo(deckW * 0.5, -14 * s); ctx.lineTo(deckW * 0.5 + 72 * s, -36 * s);
    ctx.moveTo(deckW * 0.5,  14 * s); ctx.lineTo(deckW * 0.5 + 72 * s, -36 * s);
    ctx.stroke();
    // 缺阀点位圆圈（C模块内部泵A法兰处）
    if (opts.showValve) {
      var vx = -deckW * 0.5 + pad + 1 * (mw + gap) + mw * 0.5;
      var vy = mh * 0.34;
      ctx.strokeStyle = "#FBBF24"; ctx.lineWidth = 3.0;
      ctx.beginPath(); ctx.arc(vx, vy, 16, 0, 7); ctx.stroke();
    }
    ctx.restore();
  }

  function piperDrawSubseaNet(progTartan, progMcp, progClay, colTartan, colMcp, colClay) {
    dsdpDrawGeoPolyline(PIPER_GEO.PIPE_TARTAN, progTartan, colTartan || KS2.cyan, 5.4);
    dsdpDrawGeoPolyline(PIPER_GEO.PIPE_MCP01,  progMcp,    colMcp    || KS2.cyan, 5.4);
    dsdpDrawGeoPolyline(PIPER_GEO.PIPE_CLAY,   progClay,   colClay   || KS2.cyan, 5.4);
  }

  // 镜1（探针1）：0.0–1.94s · 正俯视特写 · 异常物开场：平台写实模型占满横屏，安全阀位置细线问句
  DRAW.piper_s2_hook = function (p, t) {
    ks2Bg(p);
    // 平台写实大比例工程模型居中偏左，横跨主视野（宽度约 760px，模块文字零溢出）
    var cx = W * 0.45, cy = H * 0.56, sc = 1.55;
    piperPlatformModel(cx, cy, sc, { hlC: true, showValve: true });
    var valvePt = { x: cx - 54.5 * sc, y: cy + 58 * sc };
    piperGasNode(valvePt.x, valvePt.y, 1.15, true, t);

    ks2Callout(valvePt, 1130, 225, "一只安全阀不见了，为什么？", "北海派珀·阿尔法平台 · 1988 年 7 月 6 日夜", KS2.gold, ease(seg(p, 0.02, 0.25)));
    ks2DepthHud({ label: "北海平台", value: "PIPER ALPHA", sub: "凝析油泵 A 缺阀待启", progress01: 0.05, accent: KS2.gold });
    piperChrome();
  };

  // 镜2：1.94–12.60s · 拉远交代 · 阿伯丁东北约190公里，226人在上面，安全阀等着被重启（证据点1）
  DRAW.piper_s2_aberdeen_190 = function (p, t) {
    ks2Bg(p);
    var lineP = easeOutCubic(seg(p, 0.06, 0.80));
    dsdpDrawGeoPolyline(PIPER_GEO.ABER_LINE, lineP, KS2.gold, 5.8);
    var pAber = mapProject(PIPER_GEO.ABERDEEN);
    var pSite = mapProject(PIPER_GEO.PIPER);

    ctx.save();
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pAber.x, pAber.y, 10, 0, 7); ctx.fill();
    ctx.fillStyle = KS2.ink; ctx.beginPath(); ctx.arc(pAber.x, pAber.y, 6, 0, 7); ctx.fill();
    aralHaloText("阿伯丁（苏格兰）", pAber.x - 16, pAber.y + 34, "900 22px " + FONT, KS2.ink, "center", "middle", 7.0, KS2.halo);
    aralHaloText("约 190 公里", (pAber.x + pSite.x) * 0.5 + 14, (pAber.y + pSite.y) * 0.5 + 26, "900 22px " + FONT, KS2.goldText, "left", "middle", 7.0, KS2.halo);
    aralHaloText("坐标 58.47°N, 0.25°E · 1988 年 7 月 6 日夜 226 人在平台上", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();
    piperPlatformModel(pSite.x, pSite.y, 0.42, { hlC: true });

    ks2Callout(pSite, 1110, 230, "阿伯丁东北约 190 公里 · 226 人", "一只被拆走的安全阀 · 正等着被重新启动", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "地理定位", value: "190 km", sub: "1988.7.6 夜 · 226 人在岗", progress01: 0.12, accent: KS2.gold });
    piperChrome();
  };

  // 镜3：12.60–23.17s · 沿路线平移跟随 · 跟随一股凝析气：本该压回输油管送往陆地（青线），却从法兰漏出
  DRAW.piper_s2_follow_gas = function (p, t) {
    ks2Bg(p);
    var expP = easeOutCubic(seg(p, 0.05, 0.72));
    var devP = easeOutCubic(seg(p, 0.52, 0.90));
    dsdpDrawGeoPolyline(PIPER_GEO.EXPORT_OIL, expP, KS2.cyan, 5.8, [10, 7]);
    var pSite = mapProject(PIPER_GEO.PIPER);
    var pFlotta = mapProject(PIPER_GEO.FLOTTA);

    // 主角凝析气偏离正常外输路线，在平台法兰处逸出转金线
    var gx = lerp(pSite.x, pSite.x + 86, devP), gy = lerp(pSite.y, pSite.y + 68, devP);
    if (devP > 0.02) {
      ctx.save();
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 7;
      ctx.beginPath(); ctx.moveTo(pSite.x, pSite.y); ctx.lineTo(gx, gy); ctx.stroke();
      ctx.strokeStyle = KS2.gold; ctx.lineWidth = 4.2;
      ctx.beginPath(); ctx.moveTo(pSite.x, pSite.y); ctx.lineTo(gx, gy); ctx.stroke();
      aralHaloText("未拧紧的盲法兰泄漏", gx + 20, gy + 18, "900 20px " + FONT, KS2.goldText, "left", "middle", 6.8, KS2.halo);
      ctx.restore();
    }
    ctx.save();
    aralHaloText("正常外输路线 → 弗洛塔陆地终端", (pSite.x + pFlotta.x) * 0.5, (pSite.y + pFlotta.y) * 0.5 - 32, "900 20px " + FONT, KS2.cyanHi, "center", "middle", 6.8, KS2.halo);
    ctx.restore();
    piperGasNode(gx, gy, 1.15, devP > 0.15, t);

    ks2Callout({ x: gx, y: gy }, 1130, 230, "跟随：一股凝析气", "本该送往陆地变成能源 · 却从法兰漏出", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "主角追踪", value: "一股凝析气", sub: "青线外输 · 金线泄漏", progress01: 0.18, accent: KS2.cyan });
    piperChrome();
  };

  // 镜4：23.17–34.63s · 拉远交代 · 1976投产，原油改油气兼产，到1988约占北海油气产量十分之一（证据点2）
  DRAW.piper_s2_1976_tenth = function (p, t) {
    ks2Bg(p);
    var pSite = mapProject(PIPER_GEO.PIPER);
    var pTar = mapProject(PIPER_GEO.TARTAN);
    var pClay = mapProject(PIPER_GEO.CLAYMORE);
    var pMcp = mapProject(PIPER_GEO.MCP01);
    piperDrawSubseaNet(easeOutCubic(seg(p, 0.08, 0.72)), easeOutCubic(seg(p, 0.14, 0.78)), easeOutCubic(seg(p, 0.18, 0.82)));

    // 邻近平台群节点
    ctx.save();
    var pals = [[pTar, "塔坦平台"], [pClay, "克莱莫平台"], [pMcp, "MCP-01 增压站"]];
    for (var i = 0; i < pals.length; i++) {
      ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pals[i][0].x, pals[i][0].y, 9, 0, 7); ctx.fill();
      ctx.fillStyle = KS2.cyan; ctx.beginPath(); ctx.arc(pals[i][0].x, pals[i][0].y, 5.2, 0, 7); ctx.fill();
      aralHaloText(pals[i][1], pals[i][0].x - 16, pals[i][0].y + 24, "900 19px " + FONT, KS2.ink, "right", "middle", 6.5, KS2.halo);
    }
    // 产量占比环贴于派珀坐标旁（1/10 弧段高亮，无白卡）
    var ang = Math.PI * 2 * 0.10 * easeOutCubic(seg(p, 0.25, 0.82));
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 10;
    ctx.beginPath(); ctx.arc(pSite.x, pSite.y, 44, -Math.PI / 2, -Math.PI / 2 + ang); ctx.stroke();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 5.5;
    ctx.beginPath(); ctx.arc(pSite.x, pSite.y, 44, -Math.PI / 2, -Math.PI / 2 + ang); ctx.stroke();
    aralHaloText("1976 年 12 月投产（纯原油）→ 1978 年改造为油气兼产 · 1988 年约占北海油气产量 10%", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();
    piperPlatformModel(pSite.x, pSite.y, 0.36, { hlC: true });

    ks2Callout(pSite, 1100, 230, "1976 投产 · 约占北海十分之一", "纯油平台改产天然气 · 成为管网核心枢纽", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "平台背景", value: "约 1 / 10", sub: "1976 原油 → 油气兼产", progress01: 0.24, accent: KS2.gold });
    piperChrome();
  };

  // 镜5（探针2）：34.63–45.45s · 推近看细节 · 状态对比：油平台原安全分区 vs 改造后气体压缩模块紧挨控制室（只隔防火墙）
  DRAW.piper_s2_module_layout = function (p, t) {
    ks2Bg(p);
    var morph = easeOutCubic(seg(p, 0.38, 0.68));
    var isAfter = p >= 0.45;
    // 深海工程剖面框（深蓝工程板，严禁白卡）
    var bx = 360, by = 370, bw = 1180, bh = 370;
    ctx.save();
    ctx.fillStyle = "rgba(11,25,44,0.86)";
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 8); ctx.fill();
    ctx.strokeStyle = isAfter ? KS2.crimson : KS2.cyan; ctx.lineWidth = 2.6;
    ctx.strokeRect(bx, by, bw, bh);

    // 四个模块：D控制室/生活区 | C气体压缩 | B油气分离 | A井口
    var my = by + 95, mh = 185, mw = 250;
    var xD = bx + 60, xC = bx + 335, xB = bx + 610, xA = bx + 885;
    var drawMod = function (x, lbl, title, fill, stroke) {
      ctx.fillStyle = fill; ctx.fillRect(x, my, mw, mh);
      ctx.strokeStyle = stroke; ctx.lineWidth = 2.6; ctx.strokeRect(x, my, mw, mh);
      ctx.fillStyle = "#F8FAFC"; ctx.font = "900 22px " + FONT; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(lbl, x + mw * 0.5, my + 65);
      ctx.font = "700 18px " + FONT; ctx.fillStyle = "#CBD5E1";
      ctx.fillText(title, x + mw * 0.5, my + 115);
    };
    drawMod(xD, "D 模块", "控制室 · 生活区", "#1E293B", "#94A3B8");
    drawMod(xC, "C 模块", isAfter ? "新增：高压气体压缩" : "原设计：低风险辅助区", isAfter ? "rgba(185,28,28,0.55)" : "#1E3A5F", isAfter ? "#F87171" : "#38BDF8");
    drawMod(xB, "B 模块", "原油分离", "#1E293B", "#94A3B8");
    drawMod(xA, "A 模块", "油井作业区", "#1E293B", "#94A3B8");

    // 改造前后危险距离指示
    if (!isAfter) {
      ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 3.6;
      ctx.beginPath(); ctx.moveTo(xD + mw, my - 28); ctx.lineTo(xA, my - 28); ctx.stroke();
      ctx.fillStyle = "#67E8F9"; ctx.font = "900 20px " + FONT; ctx.textAlign = "center";
      ctx.fillText("改造前（纯原油）：危险作业远离人员区（隔开两个缓冲模块）", bx + bw * 0.5, my - 52);
    } else {
      // 防火墙（不防爆）红线竖在 D 与 C 之间
      var wx = xC - 12;
      ctx.strokeStyle = "#EF4444"; ctx.lineWidth = 6.0; ctx.setLineDash([10, 6]);
      ctx.beginPath(); ctx.moveTo(wx, my - 18); ctx.lineTo(wx, my + mh + 18); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = "#FCA5A5"; ctx.font = "900 21px " + FONT; ctx.textAlign = "center";
      ctx.fillText("改造后（油气兼产）：高压气体压缩紧挨控制室 · 只隔一道防火墙（非防爆墙）", bx + bw * 0.5, my - 52);
    }
    ctx.fillStyle = "#CBD5E1"; ctx.font = "700 17px " + FONT; ctx.textAlign = "center";
    ctx.fillText("依据：库伦调查报告模块布局图（D 控制室 ｜ C 气体压缩 ｜ B 油气分离 ｜ A 井口）", bx + bw * 0.5, by + bh - 26);
    ctx.restore();

    ks2Callout({ x: xC - 12, y: my + mh * 0.5 }, 1110, 220, "气体压缩模块紧挨控制室", "油转气改造打破安全分区 · 只隔一道防火墙", KS2.crimson, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "隐患对比", value: isAfter ? "紧挨控制室" : "原安全分区", sub: "1978 油转气改造布局", progress01: 0.30, accent: isAfter ? KS2.crimson : KS2.cyan });
    piperChrome();
  };

  // 镜6（探针3）：45.45–56.25s · 正俯视特写 · 约束可视化：泵A安全阀拆下、盲法兰松盖、两张检修许可证分开存放
  DRAW.piper_s2_two_permits = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.08, 0.78));
    var bx = 360, by = 370, bw = 1180, bh = 370;
    ctx.save();
    ctx.fillStyle = "rgba(11,25,44,0.88)";
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 8); ctx.fill();
    ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 2.6;
    ctx.strokeRect(bx, by, bw, bh);

    // 左侧：凝析油泵 A + 拆下安全阀后的松配盲法兰工程简图
    var px = bx + 170, py = by + 205;
    ctx.fillStyle = "#334155"; ctx.strokeStyle = "#CBD5E1"; ctx.lineWidth = 2.4;
    ctx.fillRect(px - 75, py - 45, 150, 90); ctx.strokeRect(px - 75, py - 45, 150, 90);
    ctx.fillStyle = "#F8FAFC"; ctx.font = "900 22px " + FONT; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText("凝析油泵 A", px, py);
    // 向上管口与拆走的安全阀虚线轮廓
    ctx.strokeStyle = "#94A3B8"; ctx.lineWidth = 4;
    ctx.beginPath(); ctx.moveTo(px, py - 45); ctx.lineTo(px, py - 105); ctx.stroke();
    // 松松盖住的盲法兰（微倾带间隙）
    ctx.strokeStyle = KS2.hudGold; ctx.lineWidth = 5;
    ctx.beginPath(); ctx.moveTo(px - 36, py - 108); ctx.lineTo(px + 36, py - 102); ctx.stroke();
    ctx.fillStyle = "#FBBF24"; ctx.font = "800 17px " + FONT; ctx.textAlign = "center";
    ctx.fillText("盲法兰手拧松盖（未测漏）", px, py - 144);
    // 被拆走的安全阀虚线框（右移留足60px间距，零重叠）
    ctx.strokeStyle = "#EF4444"; ctx.lineWidth = 2.2; ctx.setLineDash([6, 4]);
    ctx.strokeRect(px + 150, py - 106, 140, 56); ctx.setLineDash([]);
    ctx.fillStyle = "#FCA5A5"; ctx.font = "800 17px " + FONT;
    ctx.fillText("安全阀已拆下", px + 220, py - 78);

    // 右侧：两张检修许可证分开存放（泵A一张，阀门一张）
    var drawPermit = function (x, y, title, sub, col) {
      ctx.fillStyle = "#1E293B"; ctx.fillRect(x, y, 250, 118);
      ctx.strokeStyle = col; ctx.lineWidth = 2.4; ctx.strokeRect(x, y, 250, 118);
      ctx.fillStyle = col; ctx.fillRect(x, y, 250, 8);
      ctx.fillStyle = "#F8FAFC"; ctx.font = "900 20px " + FONT; ctx.textAlign = "left";
      ctx.fillText(title, x + 16, y + 42);
      ctx.fillStyle = "#CBD5E1"; ctx.font = "700 16px " + FONT;
      ctx.fillText(sub, x + 16, y + 82);
    };
    drawPermit(bx + 610, by + 65, "许可证 #1：泵 A", "停机检修 · 放于一处", KS2.hudGold);
    drawPermit(bx + 890, by + 185, "许可证 #2：安全阀", "阀门拆校 · 存于另一处", "#F87171");
    // 分离虚线
    if (prog > 0.3) {
      ctx.strokeStyle = "#EF4444"; ctx.lineWidth = 2.6; ctx.setLineDash([7, 5]);
      ctx.beginPath(); ctx.moveTo(bx + 860, by + 125); ctx.lineTo(bx + 890, by + 235); ctx.stroke();
      ctx.setLineDash([]);
      ctx.fillStyle = "#FCA5A5"; ctx.font = "800 17px " + FONT; ctx.textAlign = "center";
      ctx.fillText("泵与阀门各办一证 · 彼此未关联", bx + 860, by + 332);
    }
    ctx.restore();

    ks2Callout({ x: px, y: py - 105 }, 1110, 220, "安全阀拆下 · 两张许可证", "7 月 6 日白天检修 · 原处只用盲法兰松盖", KS2.crimson, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "流程漏洞", value: "两张许可证", sub: "泵与阀分开办理存放", progress01: 0.36, accent: KS2.crimson });
    piperChrome();
  };

  // 镜7：56.25–63.05s · 推近看细节 · 夜班交接没说清，许可证没找到，没人知道阀不在（证据点3）
  DRAW.piper_s2_handover_gap = function (p, t) {
    ks2Bg(p);
    var pSite = mapProject(PIPER_GEO.PIPER);
    var breakP = easeOutCubic(seg(p, 0.14, 0.80));

    // 金线在白班→夜班交接处断开，许可证存放格为空位
    var yMid = 560, xL = 420, xMid = 940, xR = 1480;
    ctx.save();
    ctx.fillStyle = "rgba(11,25,44,0.84)";
    ctx.beginPath(); ctx.roundRect(350, 420, 1200, 270, 8); ctx.fill();
    ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 2.4;
    ctx.strokeRect(350, 420, 1200, 270);

    // 白班已知金线
    ctx.strokeStyle = KS2.hudGold; ctx.lineWidth = 5;
    ctx.beginPath(); ctx.moveTo(xL, yMid); ctx.lineTo(xMid - 95, yMid); ctx.stroke();
    // 交接断裂空位（许可证未找到）
    ctx.strokeStyle = "#EF4444"; ctx.lineWidth = 2.8; ctx.setLineDash([8, 6]);
    ctx.strokeRect(xMid - 85, yMid - 42, 170, 84); ctx.setLineDash([]);
    ctx.fillStyle = "#FCA5A5"; ctx.font = "900 20px " + FONT; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText("许可证空位", xMid, yMid - 10);
    ctx.font = "700 16px " + FONT; ctx.fillText("未被找到", xMid, yMid + 20);
    // 夜班盲区断线
    ctx.strokeStyle = "#64748B"; ctx.lineWidth = 4; ctx.setLineDash([6, 6]);
    ctx.beginPath(); ctx.moveTo(xMid + 95, yMid); ctx.lineTo(lerp(xMid + 95, xR, breakP), yMid); ctx.stroke();
    ctx.setLineDash([]);

    ctx.fillStyle = "#F8FAFC"; ctx.font = "900 22px " + FONT;
    ctx.fillText("白班：拆下泵 A 安全阀", xL + 130, yMid - 72);
    ctx.fillText("夜班：不知阀门缺失", xR - 140, yMid - 72);
    ctx.restore();

    ks2Callout({ x: xMid, y: yMid - 42 }, 1130, 225, "夜班没人知道", "交接未说清 · 许可证未被找到", KS2.crimson, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "交接断链", value: "18:00 换班", sub: "阀门缺失信息中断", progress01: 0.42, accent: KS2.crimson });
    piperChrome();
  };

  // 镜8：63.05–70.99s · 沿路线平移跟随 · 21:45泵B停，夜班决定重启泵A，时间进度指示启动
  DRAW.piper_s2_2145_pump_a = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.08, 0.86));
    var cx = W * 0.46, cy = H * 0.56, sc = 1.48;
    piperPlatformModel(cx, cy, sc, { hlC: true, showValve: true });

    // 金线从跳停的泵B转向重启的泵A
    var pB = { x: cx + 54.5 * sc, y: cy + 58 * sc }, pA = { x: cx - 54.5 * sc, y: cy + 58 * sc };
    var gx = lerp(pB.x, pA.x, prog), gy = lerp(pB.y, pA.y, prog);
    ctx.save();
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 7.5;
    ctx.beginPath(); ctx.moveTo(pB.x, pB.y); ctx.lineTo(gx, gy); ctx.stroke();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 4.2;
    ctx.beginPath(); ctx.moveTo(pB.x, pB.y); ctx.lineTo(gx, gy); ctx.stroke();
    aralHaloText("泵 B 跳停", pB.x + 28, pB.y + 44, "900 21px " + FONT, KS2.crimsonText, "left", "middle", 7.0, KS2.halo);
    aralHaloText("重启备用泵 A", pA.x - 28, pA.y + 44, "900 21px " + FONT, KS2.goldText, "right", "middle", 7.0, KS2.halo);
    ctx.restore();
    piperGasNode(gx, gy, 1.15, true, t);

    ks2Callout(pA, 1130, 225, "21:45 · 重启泵 A", "泵 B 停机 · 夜班为恢复生产启动备用泵 A", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "事故时间轴", value: "21:45", sub: "21:45 → 23:50 推演启动", progress01: 0.12, accent: KS2.gold });
    piperChrome();
  };

  // 镜9（探针4）：70.99–80.91s · 推近看细节 · 约22:00法兰泄漏点燃，C模块爆炸，控制室失去作用（克制轮廓推演，无惨状，证据点4）
  DRAW.piper_s2_2200_ignition = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.06, 0.84));
    var cx = W * 0.45, cy = H * 0.56, sc = 1.50;
    piperPlatformModel(cx, cy, sc, { hlC: true, hlD: prog > 0.52, showValve: true });

    // 克制矢量推演：金线自泵A法兰冲入C气体压缩模块并波及紧邻D控制室（绝无火焰血腥渲染）
    var pFlange = { x: cx - 54.5 * sc, y: cy + 58 * sc };
    var pModC   = { x: cx - 54.5 * sc, y: cy - 6 };
    var pCtrlD  = { x: cx - 165 * sc, y: cy - 6 };
    ctx.save();
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 8;
    ctx.beginPath(); ctx.moveTo(pFlange.x, pFlange.y);
    ctx.lineTo(lerp(pFlange.x, pModC.x, clamp(prog * 1.8, 0, 1)), lerp(pFlange.y, pModC.y, clamp(prog * 1.8, 0, 1)));
    if (prog > 0.48) {
      var dp = clamp((prog - 0.48) / 0.42, 0, 1);
      ctx.lineTo(lerp(pModC.x, pCtrlD.x, dp), lerp(pModC.y, pCtrlD.y, dp));
    }
    ctx.stroke();
    ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 4.4; ctx.stroke();

    // 克制冲击波轮廓环（仅C模块几何外圈）
    var r1 = 22 + prog * 95;
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 3.2; ctx.setLineDash([10, 6]);
    ctx.beginPath(); ctx.arc(pModC.x, pModC.y, r1, 0, 7); ctx.stroke();
    ctx.setLineDash([]);
    if (prog > 0.55) {
      aralHaloText("控制室失去作用", pCtrlD.x, pCtrlD.y - 165, "900 23px " + FONT, KS2.crimsonText, "center", "middle", 7.2, KS2.halo);
    }
    aralHaloText("注：具体点火源未定论 · 约 22:00 气体压缩模块爆炸，22:04 控制室瘫痪", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();
    piperGasNode(pModC.x, pModC.y, 1.20, true, t);

    ks2Callout(pModC, 1130, 225, "约 22:00 · 法兰泄漏点燃", "C 模块爆炸 · 紧挨着的控制室很快失灵", KS2.crimson, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "事故时间轴", value: "22:00", sub: "法兰泄漏 → C 模块爆炸", progress01: 0.25, accent: KS2.crimson });
    piperChrome();
  };

  // 镜10：80.91–89.57s · 拉远交代 · 约束可视化：柴油消防泵切手动保护水下潜水员，火起后未能自动启动
  DRAW.piper_s2_firepump_manual = function (p, t) {
    ks2Bg(p);
    var bx = 380, by = 380, bw = 1140, bh = 350;
    ctx.save();
    ctx.fillStyle = "rgba(11,25,44,0.88)";
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 8); ctx.fill();
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 2.6;
    ctx.strokeRect(bx, by, bw, bh);

    // 左侧：柴油消防泵挡位开关模型（AUTO 暗灰 / MANUAL 红框锁定）
    var sx = bx + 110, sy = by + 70;
    ctx.fillStyle = "#F8FAFC"; ctx.font = "900 22px " + FONT; ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.fillText("柴油消防泵控制挡位", sx, sy);
    // AUTO 熄灭
    ctx.fillStyle = "#1E293B"; ctx.fillRect(sx, sy + 42, 185, 74);
    ctx.strokeStyle = "#475569"; ctx.lineWidth = 2; ctx.strokeRect(sx, sy + 42, 185, 74);
    ctx.fillStyle = "#64748B"; ctx.font = "800 20px Consolas,monospace"; ctx.textAlign = "center";
    ctx.fillText("AUTO 自动（未亮）", sx + 92, sy + 79);
    // MANUAL 锁定
    ctx.fillStyle = "rgba(185,28,28,0.48)"; ctx.fillRect(sx + 215, sy + 42, 185, 74);
    ctx.strokeStyle = "#EF4444"; ctx.lineWidth = 3; ctx.strokeRect(sx + 215, sy + 42, 185, 74);
    ctx.fillStyle = "#FCA5A5"; ctx.font = "900 20px Consolas,monospace";
    ctx.fillText("MANUAL 手动", sx + 307, sy + 79);

    // 右侧：水下进水口与潜水员作业安全规程约束
    var dx = bx + 650, dy = by + 165;
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 2.6; ctx.setLineDash([8, 6]);
    ctx.beginPath(); ctx.arc(dx + 160, dy, 66, 0, 7); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = "#67E8F9"; ctx.font = "900 20px " + FONT; ctx.textAlign = "center";
    ctx.fillText("水下潜水员作业区", dx + 160, dy - 14);
    ctx.font = "700 17px " + FONT; ctx.fillStyle = "#CBD5E1";
    ctx.fillText("防止自动抽水吸入伤人", dx + 160, dy + 18);
    // 连接原因箭头
    ctx.strokeStyle = "#FBBF24"; ctx.lineWidth = 2.8;
    ctx.beginPath(); ctx.moveTo(dx + 84, dy); ctx.lineTo(sx + 412, sy + 79); ctx.stroke();
    ctx.fillStyle = "#CBD5E1"; ctx.font = "700 17px " + FONT; ctx.textAlign = "center";
    ctx.fillText("电动消防泵被爆炸损毁 · 柴油消防泵因切至手动挡未能自动启动", bx + bw * 0.5, by + bh - 34);
    ctx.restore();

    ks2Callout({ x: sx + 307, y: sy + 42 }, 1130, 225, "消防泵在手动档", "为保护水下潜水员切手动 · 火灾爆发无法自启", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "事故时间轴", value: "22:04", sub: "消防水系统失灵", progress01: 0.34, accent: KS2.cyan });
    piperChrome();
  };

  // 镜11（探针5）：89.57–97.84s · 拉远交代 · 真实管网蓝图原图一插（F.K. Crawley CC BY 2.5）+ 青线三条海底管线全亮
  DRAW.piper_s2_subsea_network = function (p, t) {
    ks2Bg(p);
    var netP = easeOutCubic(seg(p, 0.06, 0.78));
    piperDrawSubseaNet(netP, netP, netP, KS2.cyan, KS2.cyan, KS2.cyan);
    var pSite = mapProject(PIPER_GEO.PIPER);
    piperPlatformModel(pSite.x, pSite.y, 0.42, { hlC: true });

    // 真实管网原图一插（深海工程蓝图，无白卡，标注作者与 CC BY 2.5）
    var imgA = ease(seg(p, 0.04, 0.16));
    if (imgA > 0.02 && PIPER_CONN_IMG) {
      var px = 112, py = 360, pw = 510, ph = Math.round(pw * (PIPER_CONN_IMG.height / PIPER_CONN_IMG.width));
      ctx.save(); ctx.globalAlpha = imgA;
      ctx.fillStyle = "rgba(11,25,44,0.94)";
      ctx.fillRect(px - 6, py - 6, pw + 12, ph + 44);
      ctx.drawImage(PIPER_CONN_IMG, px, py, pw, ph);
      ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 2.6;
      ctx.strokeRect(px - 6, py - 6, pw + 12, ph + 44);
      ctx.font = "700 16px " + FONT; ctx.fillStyle = "#F8FAFC";
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.fillText("管网原图：派珀·阿尔法海底管网（F.K. Crawley · CC BY 2.5）", px + 4, py + ph + 19);
      ctx.restore();
    }

    ks2Callout(pSite, 1130, 230, "海底管网还在供气", "平台停了 · 连着邻台的高压输气管不会立刻停", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "事故时间轴", value: "22:10", sub: "三条海底高压气管相连", progress01: 0.42, accent: KS2.cyan });
    piperChrome();
  };

  // 镜12：97.84–106.69s · 沿路线平移跟随 · 22:20塔坦输气管破裂，高压气涌入火场（青线转金线，证据点5）
  DRAW.piper_s2_2220_tartan = function (p, t) {
    ks2Bg(p);
    var surgeP = easeOutCubic(seg(p, 0.08, 0.86));
    piperDrawSubseaNet(1.0, 1.0, 1.0, KS2.cyan, KS2.cyan, KS2.cyan);
    // 塔坦输气管青线转金线涌向派珀
    dsdpDrawGeoPolyline(PIPER_GEO.PIPE_TARTAN, surgeP, KS2.gold, 7.2);
    var gPos = seikanInterpGeo(PIPER_GEO.PIPE_TARTAN, surgeP);
    piperGasNode(gPos.x, gPos.y, 1.20, true, t);

    var pTar = mapProject(PIPER_GEO.TARTAN), pSite = mapProject(PIPER_GEO.PIPER);
    ctx.save();
    aralHaloText("塔坦平台（Tartan）", pTar.x - 16, pTar.y + 34, "900 22px " + FONT, KS2.goldText, "right", "middle", 7.0, KS2.halo);
    aralHaloText("高压输气管 18\" × 12 英里", (pTar.x + pSite.x) * 0.5 + 24, (pTar.y + pSite.y) * 0.5 + 34, "900 20px " + FONT, KS2.crimsonText, "left", "middle", 6.8, KS2.halo);
    ctx.restore();
    piperPlatformModel(pSite.x, pSite.y, 0.44, { hlC: true, hlD: true });

    ks2Callout(pSite, 1130, 230, "22:20 · 塔坦管线破裂", "高压气涌入平台 · 事故扩大成整张管网", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "事故时间轴", value: "22:20", sub: "塔坦输气管破裂供气", progress01: 0.58, accent: KS2.gold });
    piperChrome();
  };

  // 镜13：106.69–117.31s · 沿路线平移跟随 · 22:50 MCP-01管线破裂、23:20克莱莫管线破裂，救援船外圈受阻
  DRAW.piper_s2_2250_2320_lines = function (p, t) {
    ks2Bg(p);
    var pMcpRun = easeOutCubic(seg(p, 0.06, 0.46));
    var pClayRun = easeOutCubic(seg(p, 0.48, 0.88));
    piperDrawSubseaNet(1.0, 1.0, 1.0, KS2.gold, KS2.cyan, KS2.cyan);
    dsdpDrawGeoPolyline(PIPER_GEO.PIPE_MCP01, pMcpRun, KS2.gold, 6.8);
    if (pClayRun > 0.02) dsdpDrawGeoPolyline(PIPER_GEO.PIPE_CLAY, pClayRun, KS2.gold, 6.8);

    var pSite = mapProject(PIPER_GEO.PIPER);
    var pMcp = mapProject(PIPER_GEO.MCP01);
    var pClay = mapProject(PIPER_GEO.CLAYMORE);
    // 救援船航线在外圈止步（热辐射阻挡示意圈）
    ctx.save();
    ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 2.8; ctx.setLineDash([8, 6]);
    ctx.beginPath(); ctx.arc(pSite.x, pSite.y, 92, 0, 7); ctx.stroke(); ctx.setLineDash([]);
    aralHaloText("MCP-01（22:50 破裂）", pMcp.x + 18, pMcp.y - 16, "900 20px " + FONT, KS2.goldText, "left", "middle", 6.8, KS2.halo);
    aralHaloText("克莱莫（23:20 破裂）", pClay.x - 18, pClay.y + 30, "900 20px " + FONT, KS2.goldText, "right", "middle", 6.8, KS2.halo);
    aralHaloText("救援船在外圈难以靠近", pSite.x + 106, pSite.y + 68, "900 19px " + FONT, KS2.crimsonText, "left", "middle", 6.8, KS2.halo);
    ctx.restore();
    piperPlatformModel(pSite.x, pSite.y, 0.42, { hlC: true, hlD: true });

    var curTime = p < 0.48 ? "22:50" : "23:20";
    ks2Callout(pSite, 1080, 230, "22:50 / 23:20 · 两条管线相继破裂", "三条高压管网全部汇入 · 救援船无法靠近", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "事故时间轴", value: curTime, sub: p < 0.48 ? "MCP-01 管线破裂" : "克莱莫管线破裂", progress01: p < 0.48 ? 0.72 : 0.86, accent: KS2.gold });
    piperChrome();
  };

  // 镜14：117.31–126.86s · 拉远交代 · 23:50生活模块滑入海中，次日凌晨大部沉没（克制轮廓沉降推演，无惨状）
  DRAW.piper_s2_2350_collapse = function (p, t) {
    ks2Bg(p);
    var slipP = easeOutCubic(seg(p, 0.10, 0.85));
    var cx = W * 0.48, cy = H * 0.55, sc = 1.25;
    // 主平台去掉 D 生活模块（生活模块轮廓缓缓向海面下沉淡出，克制工程表达）
    piperPlatformModel(cx, cy, sc, { hlC: true, dropD: true });
    var deckW = 460 * sc, deckH = 190 * sc, pad = 10 * sc, gap = 8 * sc;
    var mw = (deckW - pad * 2 - gap * 3) / 4, mh = deckH - pad * 2;
    ctx.save();
    ctx.globalAlpha = lerp(0.92, 0.22, slipP);
    ctx.translate(cx - deckW * 0.5 + pad - slipP * 44, cy + slipP * 115);
    ctx.rotate(-0.22 * slipP);
    ctx.fillStyle = "#1E293B"; ctx.strokeStyle = "#FCA5A5"; ctx.lineWidth = 2.6;
    ctx.fillRect(0, -mh * 0.5, mw, mh);
    ctx.strokeRect(0, -mh * 0.5, mw, mh);
    ctx.fillStyle = "#F8FAFC"; ctx.font = "900 20px " + FONT; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText("D 生活模块", mw * 0.5, 0);
    ctx.restore();
    ctx.save();
    aralHaloText("23:50 生活模块滑入北海 · 次日 00:45 平台大部沉没，仅余局部残骸", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout({ x: cx - deckW * 0.42, y: cy + 60 }, 1110, 225, "23:50 · 生活模块滑入海中", "结构相继失稳 · 至次日凌晨平台大部沉没", KS2.crimson, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "事故时间轴", value: "23:50", sub: "21:45 → 23:50 时间轴走完", progress01: 1.0, accent: KS2.crimson, locked: true });
    piperChrome();
  };

  // 镜15：126.86–137.18s · 正俯视特写 · 严肃伤亡记录：平台165人+2名救援人员=167人遇难，61人逃生，30人遗体未寻回
  DRAW.piper_s2_casualties_167 = function (p, t) {
    ks2Bg(p);
    var pSite = mapProject(PIPER_GEO.PIPER);
    // 平静北海海面与平台原址肃穆圆圈（无煽情、无惨状）
    ctx.save();
    var rp = (t * 0.38) % 1;
    ctx.globalAlpha = (1 - rp) * 0.55;
    ctx.strokeStyle = "#CBD5E1"; ctx.lineWidth = 2.4;
    ctx.beginPath(); ctx.arc(pSite.x, pSite.y, 26 + rp * 70, 0, 7); ctx.stroke();
    ctx.globalAlpha = 1;
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 6.0;
    ctx.beginPath(); ctx.arc(pSite.x, pSite.y, 20, 0, 7); ctx.stroke();
    ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 2.8;
    ctx.beginPath(); ctx.arc(pSite.x, pSite.y, 20, 0, 7); ctx.stroke();

    // 肃穆居中事实数字行（深墨暖白光晕直写地图，数字只出现一次，精准区分 165+2）
    aralHaloText("平台 165 人遇难  +  2 名救援人员遇难  ·  61 人逃生  ·  30 人遗体未寻回", W * 0.5, 765, "900 26px " + FONT, KS2.ink, "center", "middle", 7.8, KS2.halo);
    aralHaloText("出处：1990 年库伦公共调查报告（Lord Cullen Inquiry）正式统计口径", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pSite, 1130, 230, "167 人遇难 · 61 人逃生", "平台 165 人与 2 名救援人员 · 派珀原址海面", KS2.crimson, ease(seg(p, 0.05, 0.22)));
    ks2DepthHud({ label: "1988.7.6 夜", value: "沉静纪念", sub: "58.47°N, 0.25°E 平台原址", progress01: 1.0, accent: KS2.crimson, locked: true });
    piperChrome();
  };

  // 镜16：137.18–148.12s · 推近看细节 · 调查听证180天，1990年库伦报告提出106条建议（证据点6）
  DRAW.piper_s2_cullen_106 = function (p, t) {
    ks2Bg(p);
    var pAber = mapProject(PIPER_GEO.ABERDEEN);
    var docA = ease(seg(p, 0.05, 0.18));

    // 深色档案卷宗式库伦报告文件示意（非白卡，清晰注明报告出处与核心结论）
    if (docA > 0.02) {
      var dx = 112, dy = 355, dw = 500, dh = 360;
      ctx.save(); ctx.globalAlpha = docA;
      ctx.fillStyle = "rgba(15,23,42,0.92)";
      ctx.fillRect(dx, dy, dw, dh);
      ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.6;
      ctx.strokeRect(dx, dy, dw, dh);
      ctx.fillStyle = KS2.gold; ctx.fillRect(dx, dy, dw, 8);
      ctx.fillStyle = KS2.hudGold; ctx.font = "800 16px Consolas,monospace"; ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.fillText("UK PARLIAMENT · CM 1310 · NOV 1990", dx + 24, dy + 42);
      ctx.fillStyle = "#F8FAFC"; ctx.font = "900 26px " + FONT;
      ctx.fillText("库伦公共调查报告（Cullen Report）", dx + 24, dy + 88);
      ctx.strokeStyle = "rgba(251,191,36,0.45)"; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.moveTo(dx + 24, dy + 120); ctx.lineTo(dx + dw - 24, dy + 120); ctx.stroke();
      var lines = [
        "• 调查听证持续：180 天（阿伯丁举行）",
        "• 正式整改建议：106 条（全部被采纳）",
        "• 核心归因：检修许可、交接与安全管理层层失效",
        "• 制度转折：终结能源部既管开发又管安全"
      ];
      ctx.font = "700 18px " + FONT; ctx.fillStyle = "#E2E8F0";
      for (var i = 0; i < lines.length; i++) {
        ctx.fillText(lines[i], dx + 24, dy + 162 + i * 44);
      }
      ctx.restore();
    }
    ctx.save();
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pAber.x, pAber.y, 10, 0, 7); ctx.fill();
    ctx.fillStyle = KS2.gold; ctx.beginPath(); ctx.arc(pAber.x, pAber.y, 6, 0, 7); ctx.fill();
    aralHaloText("阿伯丁听证现场", pAber.x + 18, pAber.y, "900 21px " + FONT, KS2.goldText, "left", "middle", 7.0, KS2.halo);
    ctx.restore();

    ks2Callout(pAber, 1120, 230, "库伦报告 · 106 条建议", "180 天公开听证 · 直指管理体系层层失效", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "调查追责", value: "1990.11", sub: "库伦报告正式发布", progress01: 0.90, accent: KS2.gold });
    piperChrome();
  };

  // 镜17：148.12–158.04s · 拉远交代 · 海上安全监管移出能源部门，平台必须先交安全案例才能开工
  DRAW.piper_s2_safety_case = function (p, t) {
    ks2Bg(p);
    var netP = easeOutCubic(seg(p, 0.06, 0.80));
    piperDrawSubseaNet(1.0, 1.0, 1.0, KS2.cyan, KS2.cyan, KS2.cyan);
    dsdpDrawGeoPolyline(PIPER_GEO.EXPORT_OIL, netP, KS2.cyan, 5.4);
    var pSite = mapProject(PIPER_GEO.PIPER);

    // 北海平台群恢复正常外输，原址保留警示环
    ctx.save();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 3.2;
    ctx.beginPath(); ctx.arc(pSite.x, pSite.y, 24, 0, 7); ctx.stroke();
    aralHaloText("监管移交英国健康与安全执行局（HSE）· 强制实行安全案例（Safety Case）制度", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pSite, 1110, 230, "先交安全案例，才能开工", "监管移出能源部门 · 须先证明重大风险受控", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "制度改写", value: "独立监管", sub: "HSE 安全案例强制准入", progress01: 0.95, accent: KS2.cyan });
    piperChrome();
  };

  // 镜18（探针6）：158.04–175.43s · 拉远交代 · 闭环站队帧：保险17亿英镑（2024约46亿）+燃气账单安全成本+先关阀停产 / 等命令再关
  DRAW.piper_s2_closing_loop = function (p, t) {
    ks2Bg(p);
    dsdpDrawGeoPolyline(PIPER_GEO.ABER_LINE, 1.0, KS2.gold, 4.6);
    piperDrawSubseaNet(1.0, 1.0, 1.0, KS2.cyan, KS2.cyan, KS2.cyan);
    var pSite = mapProject(PIPER_GEO.PIPER);
    var pAber = mapProject(PIPER_GEO.ABERDEEN);
    var pTar  = mapProject(PIPER_GEO.TARTAN);

    ctx.save();
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pAber.x, pAber.y, 9, 0, 7); ctx.fill();
    ctx.fillStyle = KS2.ink; ctx.beginPath(); ctx.arc(pAber.x, pAber.y, 5.2, 0, 7); ctx.fill();
    aralHaloText("阿伯丁", pAber.x - 16, pAber.y + 30, "900 20px " + FONT, KS2.ink, "center", "middle", 6.8, KS2.halo);
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 3.2;
    ctx.beginPath(); ctx.arc(pSite.x, pSite.y, 20, 0, 7); ctx.stroke();
    ctx.restore();

    // 前42%：保险损失账单落锤；后58%：平滑切至终局站队问句与左右锚定
    var isStance = p >= 0.42;
    if (!isStance) {
      var ba = ease(seg(p, 0.04, 0.14));
      ctx.save(); ctx.globalAlpha = ba;
      var billStr = "保险损失约 17 亿英镑 · 折合 2024 年约 46 亿英镑";
      ctx.font = "900 35px " + FONT;
      var lw = Math.round(ctx.measureText(billStr).width * 0.78);
      aralHaloText(billStr, W / 2, 108, "900 35px " + FONT, KS2.ink, "center", "middle", 8.5, "rgba(252,249,242,0.95)");
      ctx.fillStyle = KS2.lineHalo; ctx.fillRect(Math.round((W - lw) / 2) - 2, 134, lw + 4, 6.5);
      ctx.fillStyle = KS2.gold; ctx.fillRect(Math.round((W - lw) / 2), 135.5, lw, 3.5);
      ctx.restore();
      ks2Callout(pSite, 1110, 260, "燃气账单里的安全成本", "海上油气安全规则 · 正是这样改出来的", KS2.gold, ease(seg(p, 0.06, 0.18)));
    } else {
      var qa = ease(seg(p, 0.42, 0.52));
      ctx.save(); ctx.globalAlpha = qa;
      var qStr = "如果邻台起火 · 你会先关阀停产，还是等命令再关？";
      ctx.font = "900 35px " + FONT;
      var lw = Math.round(ctx.measureText(qStr).width * 0.78);
      aralHaloText(qStr, W / 2, 108, "900 35px " + FONT, KS2.ink, "center", "middle", 8.5, "rgba(252,249,242,0.95)");
      ctx.fillStyle = KS2.lineHalo; ctx.fillRect(Math.round((W - lw) / 2) - 2, 134, lw + 4, 6.5);
      ctx.fillStyle = KS2.gold; ctx.fillRect(Math.round((W - lw) / 2), 135.5, lw, 3.5);
      ctx.restore();
      var stA = ease(seg(p, 0.45, 0.58));
      ks2Callout(pTar, 140, 515, "先关阀停产", "第一时间切断高压供气 · 承担停产损失", KS2.gold, stA);
      ks2Callout(pSite, 1310, 515, "等命令再关", "按既定指令流程 · 避免误停产追责", KS2.cyan, stA);
    }

    ks2DepthHud({ label: "派珀闭环", value: isStance ? "安全抉择" : "46 亿英镑", sub: "阿伯丁 · 派珀原址 · 三条管网", progress01: 1.0, accent: KS2.gold, locked: true });
    piperChrome();
  };

  // =========================================================================
  // S02E10 81s 悬疑实验版（build_tag: s02e10_ab_81s）原生 WebGL 3D 渲染与极简 HUD
  // 零外部 CDN 依赖：直接驱动 window.WebGL3DKit.createPiperAlphaScene().renderAt(tSec)
  // =========================================================================
  var PIPER_AB_3D = null;
  function getPiperAb3D() {
    if (!PIPER_AB_3D && window.WebGL3DKit) {
      PIPER_AB_3D = window.WebGL3DKit.createPiperAlphaScene({ width: W, height: H });
    }
    return PIPER_AB_3D;
  }

  function piperAbChrome() {
    // HUD 克制原则：3D 主镜头期间仅保留极小左上水印与右上坐标时间戳，严禁大块磨砂框遮挡中央 3D 主角
    ctx.save();
    aralHaloText("超级工程 · 派珀·阿尔法", 44, 30, "800 18px " + FONT, "rgba(248,250,252,0.90)", "left", "middle", 4.5, "rgba(4,10,20,0.82)");
    aralHaloText("58.467°N, 0.250°E", W - 44, 30, "700 17px Consolas,monospace", "rgba(251,191,36,0.88)", "right", "middle", 4.5, "rgba(4,10,20,0.82)");
    ctx.restore();
  }

  function piperAbDraw3D(tGlobal, mode) {
    var scene = getPiperAb3D();
    if (!scene) {
      ctx.fillStyle = "#08121E";
      ctx.fillRect(0, 0, W, H);
      return;
    }
    var glCanvas = scene.renderAt(tGlobal, mode);
    ctx.drawImage(glCanvas, 0, 0, W, H);
  }

  function piperAbSmokedCard(x, y, w, h, opts) {
    opts = opts || {};
    var ix = Math.round(x), iy = Math.round(y), iw = Math.round(w), ih = Math.round(h);
    var accentCol = opts.accent || "#F59E0B";
    ctx.save();
    ctx.fillStyle = opts.bg || "rgba(10, 20, 35, 0.84)";
    ctx.beginPath(); ctx.roundRect(ix, iy, iw, ih, opts.radius || 8); ctx.fill();
    ctx.strokeStyle = opts.border || "rgba(148, 163, 184, 0.28)";
    ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.roundRect(ix + 0.75, iy + 0.75, iw - 1.5, ih - 1.5, opts.radius || 8); ctx.stroke();
    if (!opts.noStripe) {
      ctx.fillStyle = accentCol;
      ctx.fillRect(ix, iy + 6, 4.5, ih - 12);
    }
    ctx.restore();
  }

  function piperAbScreenShake2D(dtSec, maxPx) {
    if (dtSec < 0 || dtSec > 0.28) return { dx: 0, dy: 0 };
    var amp = (maxPx || 10) * Math.exp(-dtSec * 14.0);
    return { dx: Math.sin(dtSec * 170.0) * amp, dy: Math.cos(dtSec * 224.0) * amp * 0.8 };
  }

  // =========================================================================
  // S02E10 81s 纪录片镜头语言重构（00:00–01:01）：
  //   - 无边框暗底磨砂短词 + 细引线 + 关键数字放大（彻底删除纸片人/粗边框/英文碎字）
  //   - 顶部居中极简细线时间轴（高度 < 8%，22:00 后切警示暗红，跳时微闪+微震）
  //   - 三层景深：远景夜海邻台灯点 -> 微距双泵拆阀/红斜线交班/误启白雾 -> 40°斜俯视①②③顺序起火 -> 宏观等深线海图三线倒灌 -> 低角度沉海
  // =========================================================================
  var PIPER_AB_TIMELINE = [
    { t: 13.835, time: "18:00", sub: "白班拆阀" },
    { t: 26.850, time: "21:45", sub: "B停误开A" },
    { t: 34.500, time: "22:00", sub: "+0m 爆燃" },
    { t: 42.988, time: "22:20", sub: "+20m 塔坦管破" },
    { t: 50.347, time: "22:50", sub: "+50m 二次破裂" },
    { t: 53.000, time: "23:20", sub: "+80m 三次破裂" },
    { t: 55.000, time: "23:50", sub: "+110m 沉海" }
  ];

  function piperAbJumpShake(tG) {
    var jumps = [42.988, 50.347, 53.000, 55.000];
    var dx = 0, dy = 0;
    for (var i = 0; i < jumps.length; i++) {
      var dt = tG - jumps[i];
      if (dt >= 0 && dt < 0.11) { // 2-3 帧微震（30fps 下 0.10s = 3 帧）
        var amp = 7.5 * (1.0 - dt / 0.11);
        dx += Math.sin(dt * 190.0 + i) * amp;
        dy += Math.cos(dt * 240.0 + i) * amp * 0.7;
      }
    }
    return { dx: dx, dy: dy };
  }

  function piperAbTopTimeline(tG) {
    if (tG >= 61.535) return;
    var isRed = tG >= 34.50;
    var activeIdx = -1;
    for (var i = 0; i < PIPER_AB_TIMELINE.length; i++) {
      if (tG >= PIPER_AB_TIMELINE[i].t) activeIdx = i;
    }
    var mainCol = isRed ? "#EF4444" : "#F59E0B";
    var glowCol = isRed ? "rgba(239, 68, 68, 0.75)" : "rgba(245, 158, 11, 0.72)";

    // 顶部居中细线时间轴（高度 70px = 6.5% < 8%，无边框暗半透明底）
    var bw = 1120, bh = 70;
    var bx = Math.round((W - bw) * 0.5), by = 12;
    ctx.save();
    ctx.fillStyle = "rgba(6, 12, 22, 0.74)";
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 8); ctx.fill();

    var padX = 76;
    var x0 = bx + padX, x1 = bx + bw - padX;
    var lineY = by + 26;
    var n = PIPER_AB_TIMELINE.length;
    var stepX = (x1 - x0) / (n - 1);

    // 底层细轨
    ctx.strokeStyle = "rgba(148, 163, 184, 0.28)";
    ctx.lineWidth = 2.0;
    ctx.beginPath(); ctx.moveTo(x0, lineY); ctx.lineTo(x1, lineY); ctx.stroke();

    // 已推进高亮细轨
    if (activeIdx >= 0) {
      var curX = x0 + activeIdx * stepX;
      ctx.strokeStyle = mainCol;
      ctx.lineWidth = 2.6;
      ctx.beginPath(); ctx.moveTo(x0, lineY); ctx.lineTo(curX, lineY); ctx.stroke();
    }

    // 7 个关键时间节点
    for (var k = 0; k < n; k++) {
      var nd = PIPER_AB_TIMELINE[k];
      var nx = x0 + k * stepX;
      var isPast = k < activeIdx;
      var isCur = k === activeIdx;
      var dtJump = isCur ? (tG - nd.t) : 9.9;
      var flash = (dtJump >= 0 && dtJump < 0.45) ? Math.exp(-dtJump * 6.0) : 0.0;

      if (isCur) {
        ctx.save();
        ctx.shadowColor = glowCol;
        ctx.shadowBlur = 12 + flash * 16;
        ctx.fillStyle = mainCol;
        ctx.beginPath(); ctx.arc(nx, lineY, 5.5 + flash * 3.5, 0, Math.PI * 2); ctx.fill();
        if (flash > 0.05) {
          ctx.strokeStyle = mainCol;
          ctx.globalAlpha = flash * 0.85;
          ctx.lineWidth = 2.0;
          ctx.beginPath(); ctx.arc(nx, lineY, 10 + (1 - flash) * 14, 0, Math.PI * 2); ctx.stroke();
        }
        ctx.restore();
      } else {
        ctx.fillStyle = isPast ? mainCol : "rgba(148, 163, 184, 0.45)";
        ctx.beginPath(); ctx.arc(nx, lineY, isPast ? 3.8 : 3.0, 0, Math.PI * 2); ctx.fill();
      }

      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.font = isCur ? "900 17px Consolas,monospace" : "700 14px Consolas,monospace";
      ctx.fillStyle = isCur ? "#FFFFFF" : (isPast ? "rgba(226, 232, 240, 0.78)" : "rgba(148, 163, 184, 0.52)");
      ctx.fillText(nd.time, nx, lineY - 14);

      ctx.font = isCur ? "800 15px " + FONT : "600 12px " + FONT;
      ctx.fillStyle = isCur ? (isRed ? "#FCA5A5" : "#FDE68A") : (isPast ? "rgba(203, 213, 225, 0.62)" : "rgba(148, 163, 184, 0.42)");
      ctx.fillText(nd.sub, nx, lineY + 24);
    }
    ctx.restore();
  }

  // 无边框暗底磨砂短词 + 细引线 + 大字主标（彻底告别粗边框荧光矩形）
  function piperAbCleanCallout(anchorPt, lx, ly, bigText, subText, accentCol, alpha) {
    if (alpha <= 0.02) return;
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.font = "900 32px " + FONT;
    var w1 = ctx.measureText(bigText).width;
    ctx.font = "700 18px " + FONT;
    var w2 = subText ? ctx.measureText(subText).width : 0;
    var bw = Math.round(Math.max(w1, w2) + 38);
    var bh = subText ? 78 : 50;
    var bx = Math.round(clamp(lx, 80, W - 80 - bw));
    var by = Math.round(clamp(ly, 98, 860 - bh));

    if (anchorPt && anchorPt.visible !== false) {
      var ax = anchorPt.x, ay = anchorPt.y;
      var ex = ax < bx ? bx : (ax > bx + bw ? bx + bw : bx + bw * 0.5);
      var ey = by + bh * 0.5;
      var mx = ax < bx ? bx - 24 : (ax > bx + bw ? bx + bw + 24 : ax);
      ctx.strokeStyle = accentCol || "#F59E0B";
      ctx.lineWidth = 1.6;
      ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(mx, ey); ctx.lineTo(ex, ey); ctx.stroke();
      ctx.fillStyle = accentCol || "#F59E0B";
      ctx.beginPath(); ctx.arc(ax, ay, 4.2, 0, Math.PI * 2); ctx.fill();
    }

    // 纯无边框暗底磨砂短词（左端极细 3px 引导色条）
    ctx.fillStyle = "rgba(6, 13, 24, 0.80)";
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 6); ctx.fill();
    ctx.fillStyle = accentCol || "#F59E0B";
    ctx.fillRect(bx, by + 8, 3, bh - 16);

    ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.font = "900 32px " + FONT; ctx.fillStyle = "#F8FAFC";
    ctx.fillText(bigText, bx + 18, subText ? by + 28 : by + bh * 0.5 + 1);
    if (subText) {
      ctx.font = "700 18px " + FONT; ctx.fillStyle = "#CBD5E1";
      ctx.fillText(subText, bx + 18, by + 58);
    }
    ctx.restore();
  }

  // 1. 开场前景暗浪花与水雾暗角（强化远/中/近三层纵深）
  function piperAbForegroundSeaMist(tG) {
    ctx.save();
    // 底部与四角冷暗水雾暗角
    var botG = ctx.createLinearGradient(0, H * 0.72, 0, H);
    botG.addColorStop(0, "rgba(4, 10, 18, 0)");
    botG.addColorStop(1, "rgba(3, 8, 16, 0.78)");
    ctx.fillStyle = botG;
    ctx.fillRect(0, H * 0.72, W, H * 0.28);

    // 前景暗色滚浪剪影（左下与右下缓慢起伏，拉出近景纵深）
    ctx.fillStyle = "rgba(5, 13, 24, 0.68)";
    ctx.beginPath();
    ctx.moveTo(0, H);
    for (var x = 0; x <= W; x += 48) {
      var wave = Math.sin(x * 0.0045 + tG * 1.6) * 22 + Math.cos(x * 0.011 - tG * 2.1) * 10;
      var edgeLift = Math.pow(Math.abs((x / W) - 0.5) * 2.0, 1.8) * 62;
      ctx.lineTo(x, H - 36 - edgeLift + wave);
    }
    ctx.lineTo(W, H);
    ctx.closePath();
    ctx.fill();
    ctx.restore();
  }

  // 2. 微距层（00:13.835–00:34.50）：双泵并排（泵B运行 / 泵A备用）+ 实体安全阀升起移走与松盖 + 极简工单红斜线 + 误启喷雾
  function piperAbDrawMacroPumps(tG) {
    // 压暗 3D 钢构背景作为纵深底图
    piperAbDraw3D(14.5);
    ctx.save();
    ctx.fillStyle = "rgba(5, 11, 20, 0.72)";
    ctx.fillRect(0, 0, W, H);
    ctx.restore();

    var isHandover = (tG >= 20.95 && tG < 26.85);
    var isPumpBStop = (tG >= 26.85);
    var isPumpAStart = (tG >= 30.65);
    var isSpray = (tG >= 31.40 && tG < 34.50);

    // 18:00 拆阀微推镜头（13.835 -> 20.95 缓慢推近泵 A 顶部阀口）
    var push = (tG < 20.95) ? easeOutCubic(clamp((tG - 13.835) / 5.5, 0, 1)) : (isPumpAStart ? 0.55 : 0.0);
    var camScale = lerp(1.0, 1.15, push);
    var camTx = lerp(0, 130, push);
    var camTy = lerp(0, 38, push);

    ctx.save();
    ctx.translate(W * 0.5 + camTx, H * 0.52 + camTy);
    ctx.scale(camScale, camScale);
    ctx.translate(-W * 0.5, -H * 0.52);

    // 地面钢甲板透视横梁
    ctx.fillStyle = "#0F1A29";
    ctx.fillRect(0, 690, W, 390);
    ctx.fillStyle = "#1E2D40";
    ctx.fillRect(0, 684, W, 8);

    // 泵 A（左：x = 640）与泵 B（右：x = 1280）共用的底部主进出总管
    var pipeGrad = ctx.createLinearGradient(0, 610, 0, 668);
    pipeGrad.addColorStop(0, "#1E293B");
    pipeGrad.addColorStop(0.35, "#475569");
    pipeGrad.addColorStop(0.75, "#1E293B");
    pipeGrad.addColorStop(1, "#0B1220");
    ctx.fillStyle = pipeGrad;
    ctx.fillRect(280, 618, 1360, 48);

    // 辅助函数：绘制高精度工业凝析油泵（带加强筋、法兰与状态灯）
    function drawPumpUnit(cx, label, statusTxt, statusCol, isRunning, vibPx, dimFactor) {
      var vx = vibPx ? Math.sin(tG * 95.0) * vibPx : 0;
      var vy = vibPx ? Math.cos(tG * 121.0) * vibPx * 0.65 : 0;
      ctx.save();
      ctx.translate(cx + vx, 560 + vy);
      if (dimFactor < 1.0) ctx.globalAlpha = dimFactor;

      // 泵体底座支架
      ctx.fillStyle = "#131F2F";
      ctx.fillRect(-150, 96, 300, 32);
      ctx.fillRect(-125, 45, 36, 55);
      ctx.fillRect(89, 45, 36, 55);

      // 主泵缸体（金属圆柱渐变）
      var bodyG = ctx.createLinearGradient(0, -68, 0, 68);
      bodyG.addColorStop(0, "#334155");
      bodyG.addColorStop(0.28, "#64748B");
      bodyG.addColorStop(0.65, "#263345");
      bodyG.addColorStop(1, "#0F172A");
      ctx.fillStyle = bodyG;
      ctx.beginPath(); ctx.roundRect(-145, -62, 290, 124, 14); ctx.fill();

      // 加强筋箍环与左右法兰盘
      ctx.fillStyle = "#1E293B";
      ctx.fillRect(-162, -74, 24, 148);
      ctx.fillRect(138, -74, 24, 148);
      ctx.fillStyle = "#475569";
      for (var bi = -58; bi <= 58; bi += 29) {
        ctx.fillRect(-167, bi - 5, 34, 10);
        ctx.fillRect(133, bi - 5, 34, 10);
      }

      // 顶部压力出口立管（y = -62 -> -148）
      var rG = ctx.createLinearGradient(-34, 0, 34, 0);
      rG.addColorStop(0, "#1E293B");
      rG.addColorStop(0.4, "#64748B");
      rG.addColorStop(1, "#0F172A");
      ctx.fillStyle = rG;
      ctx.fillRect(-30, -148, 60, 88);
      // 顶部法兰盘座
      ctx.fillStyle = "#475569";
      ctx.fillRect(-54, -158, 108, 16);

      // 泵体大字标识与状态指示灯（无粗框，干净高对比）
      ctx.save();
      if (isRunning) {
        ctx.shadowColor = statusCol;
        ctx.shadowBlur = 20;
      }
      ctx.fillStyle = statusCol;
      ctx.beginPath(); ctx.arc(-96, 0, 12, 0, Math.PI * 2); ctx.fill();
      ctx.restore();

      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "900 36px " + FONT; ctx.fillStyle = "#F8FAFC";
      ctx.fillText(label, -72, -10);
      ctx.font = "800 22px " + FONT; ctx.fillStyle = statusCol;
      ctx.fillText(statusTxt, -72, 26);

      // 运行态冷青流动脉冲条
      if (isRunning) {
        var fp = (tG * 1.4) % 1.0;
        ctx.fillStyle = "rgba(34, 211, 238, 0.55)";
        ctx.fillRect(-120 + fp * 210, 46, 36, 4);
      }
      ctx.restore();
    }

    // 绘制泵 B（右侧：18:00 期间冷青常亮运行，21:45 熄灭变暗红「停机」）
    var pumpBDim = isHandover ? 0.30 : (tG < 20.95 ? 0.45 : (isPumpAStart ? 0.35 : 1.0));
    drawPumpUnit(
      1280, "泵 B",
      isPumpBStop ? "停机" : "运行中",
      isPumpBStop ? "#DC2626" : "#22D3EE",
      !isPumpBStop, 0, pumpBDim
    );
    // 泵 B 顶部完整完好的安全阀
    ctx.save();
    ctx.globalAlpha = pumpBDim;
    ctx.fillStyle = "#64748B";
    ctx.fillRect(1280 - 24, 560 - 228, 48, 70);
    ctx.fillStyle = "#94A3B8";
    ctx.fillRect(1280 - 38, 560 - 238, 76, 16);
    ctx.restore();

    // 绘制泵 A（左侧：18:00 备用暗态 -> 21:45 误启动亮起剧震）
    var pumpADim = isHandover ? 0.30 : (isPumpBStop && !isPumpAStart ? 0.40 : 1.0);
    drawPumpUnit(
      640, "泵 A",
      isPumpAStart ? "误启动" : "备用",
      isPumpAStart ? "#EF4444" : "#64748B",
      isPumpAStart, isPumpAStart ? 6.5 : 0, pumpADim
    );

    // === 泵 A 顶部核心机械动画：安全阀实体升起移走 -> 留下空口 -> 扣上未拧紧薄金属盖板（微缝红闪）===
    var portX = 640, portY = 560 - 158;
    var liftP = easeOutCubic(clamp((tG - 14.2) / 2.0, 0, 1));
    var capDropP = easeOutCubic(clamp((tG - 16.0) / 1.1, 0, 1));

    // 安全阀实体升起并向右上方淡出移走（13.8–16.6s）
    if (liftP < 0.99) {
      ctx.save();
      ctx.globalAlpha = (1.0 - ease(seg(liftP, 0.65, 1.0))) * pumpADim;
      ctx.translate(portX + liftP * 95, portY - liftP * 135);
      ctx.fillStyle = "#D97706";
      ctx.fillRect(-26, -72, 52, 72);
      ctx.fillStyle = "#F59E0B";
      ctx.fillRect(-40, -84, 80, 16);
      ctx.fillStyle = "#1E293B";
      ctx.fillRect(-36, -12, 72, 12);
      ctx.restore();
    }

    // 留下暗黑空口 + 扣上未拧紧的薄金属盲盖板（微倾留缝 + 红光泄漏闪烁）
    if (liftP > 0.15) {
      ctx.save();
      ctx.globalAlpha = pumpADim;
      // 空口暗槽
      ctx.fillStyle = "#030712";
      ctx.fillRect(portX - 28, portY - 4, 56, 10);

      if (capDropP > 0.01) {
        var capY = lerp(portY - 95, portY - 12, capDropP);
        // 盖板微倾 4.5 度，清晰可见右侧未拧紧缝隙！
        ctx.save();
        ctx.translate(portX, capY);
        ctx.rotate(-0.085);
        ctx.fillStyle = "#CBD5E1";
        ctx.fillRect(-52, -7, 104, 12);
        ctx.fillStyle = "#64748B";
        ctx.fillRect(-52, 2, 104, 3);
        ctx.restore();

        // 微缝红闪警示光（盖松后持续微闪，误启动后剧烈爆闪）
        if (capDropP > 0.85 && !isHandover) {
          var fl = 0.45 + 0.55 * Math.sin(tG * (isPumpAStart ? 18.0 : 6.5));
          ctx.save();
          ctx.shadowColor = "#EF4444";
          ctx.shadowBlur = 18;
          ctx.fillStyle = "rgba(239, 68, 68, " + (0.65 * fl).toFixed(3) + ")";
          ctx.fillRect(portX - 38, portY - 10, 76, 6);
          ctx.restore();
        }
      }
      ctx.restore();
    }

    // 误启动高压白色气雾从松盖板缝隙猛烈喷出（31.4s–34.5s）
    if (isSpray) {
      var spA = clamp((tG - 31.40) / 0.35, 0, 1);
      ctx.save();
      ctx.globalAlpha = spA;
      for (var si = 0; si < 36; si++) {
        var sSeed = si * 19.7 + 3.1;
        var sLife = (tG * 4.2 + (Math.sin(sSeed) * 0.5 + 0.5)) % 1.0;
        var spread = (Math.sin(sSeed * 3.1) * 0.5) * (26 + sLife * 170);
        var rise = sLife * 240 + 8;
        var sx = portX + spread + 10;
        var sy = portY - 10 - rise;
        var sRad = 12 + sLife * 46;
        var g = ctx.createRadialGradient(sx, sy, 2, sx, sy, sRad);
        g.addColorStop(0, "rgba(248, 250, 252, " + ((1 - sLife) * 0.82).toFixed(3) + ")");
        g.addColorStop(0.5, "rgba(203, 224, 242, " + ((1 - sLife) * 0.38).toFixed(3) + ")");
        g.addColorStop(1, "rgba(203, 224, 242, 0)");
        ctx.fillStyle = g;
        ctx.beginPath(); ctx.arc(sx, sy, sRad, 0, Math.PI * 2); ctx.fill();
      }
      ctx.restore();
    }

    ctx.restore(); // end macro camera transform

    // 前景压暗管架景深遮挡（左右两侧暗色近景钢梁，拉出前后景空间层次）
    ctx.save();
    ctx.fillStyle = "rgba(4, 9, 16, 0.88)";
    ctx.fillRect(0, 0, 68, H);
    ctx.fillRect(W - 68, 0, 68, H);
    ctx.fillRect(0, 92, 160, 26);
    ctx.fillRect(W - 160, 92, 160, 26);
    ctx.restore();

    // === 阶段短词标注（同一时刻仅 1 个清晰主焦点，无纸片人）===
    if (tG >= 15.8 && tG < 20.95) {
      // 18:00 拆阀 · 盖松（00:17 验收帧）
      var aVal = clamp((tG - 15.8) / 0.25, 0, 1);
      piperAbCleanCallout({ x: 805, y: 405, visible: true }, 960, 265, "拆阀 · 盖松", "安全阀拆走 · 薄盖板未拧紧", "#EF4444", aVal);
    } else if (isHandover) {
      // 21:45 交班断档（00:24 验收帧）：左右景深叠层工单 + 中间干脆的红斜线切开，不画小人
      var aHo = clamp((tG - 20.95) / 0.22, 0, 1) * clamp((26.85 - tG) / 0.22, 0, 1);
      ctx.save();
      ctx.globalAlpha = aHo;
      ctx.fillStyle = "rgba(4, 9, 18, 0.56)";
      ctx.fillRect(0, 0, W, H);

      var cw = 490, ch = 220, cy = 365;
      var lx = 385, rx = W - 385 - cw;
      // 左工单：18:00 拆阀单已收走
      ctx.fillStyle = "rgba(10, 19, 34, 0.90)";
      ctx.beginPath(); ctx.roundRect(lx, cy, cw, ch, 10); ctx.fill();
      ctx.fillStyle = "#F59E0B"; ctx.fillRect(lx, cy, cw, 5);
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "900 44px Consolas,monospace"; ctx.fillStyle = "#F59E0B";
      ctx.fillText("18:00", lx + 34, cy + 58);
      ctx.font = "900 36px " + FONT; ctx.fillStyle = "#F8FAFC";
      ctx.fillText("拆阀单已收走", lx + 34, cy + 122);
      ctx.font = "700 20px " + FONT; ctx.fillStyle = "#94A3B8";
      ctx.fillText("白班拆下安全阀 · 工单带离现场", lx + 34, cy + 174);

      // 右工单：21:45 检修单无记录
      ctx.fillStyle = "rgba(10, 19, 34, 0.90)";
      ctx.beginPath(); ctx.roundRect(rx, cy, cw, ch, 10); ctx.fill();
      ctx.fillStyle = "#38BDF8"; ctx.fillRect(rx, cy, cw, 5);
      ctx.font = "900 44px Consolas,monospace"; ctx.fillStyle = "#38BDF8";
      ctx.fillText("21:45", rx + 34, cy + 58);
      ctx.font = "900 36px " + FONT; ctx.fillStyle = "#F8FAFC";
      ctx.fillText("检修单无记录", rx + 34, cy + 122);
      ctx.font = "700 20px " + FONT; ctx.fillStyle = "#94A3B8";
      ctx.fillText("夜班接手 · 无人知晓阀门缺失", rx + 34, cy + 174);

      // 中间一道干脆的红斜线切开
      ctx.shadowColor = "rgba(239, 68, 68, 0.85)";
      ctx.shadowBlur = 18;
      ctx.strokeStyle = "#EF4444";
      ctx.lineWidth = 7.0;
      ctx.lineCap = "round";
      ctx.beginPath();
      ctx.moveTo(W * 0.5 + 36, cy - 34);
      ctx.lineTo(W * 0.5 - 36, cy + ch + 34);
      ctx.stroke();
      ctx.shadowBlur = 0;

      // 底部极简大字结论
      ctx.fillStyle = "rgba(6, 12, 22, 0.82)";
      ctx.beginPath(); ctx.roundRect(W * 0.5 - 120, cy + ch + 46, 240, 48, 6); ctx.fill();
      ctx.textAlign = "center"; ctx.font = "900 26px " + FONT; ctx.fillStyle = "#FCA5A5";
      ctx.fillText("交接断档", W * 0.5, cy + ch + 70);
      ctx.restore();
    } else if (tG >= 26.85 && tG < 30.65) {
      // 泵 B 停机
      var aB = clamp((tG - 26.85) / 0.20, 0, 1);
      piperAbCleanCallout({ x: 1280, y: 490, visible: true }, 1180, 245, "泵 B 停机", "21:45 运行泵突然跳停", "#EF4444", aB);
    } else if (tG >= 30.65 && tG < 34.50) {
      // 误启泵 A + 高压白雾猛烈喷出（00:33 验收帧）
      var aA = clamp((tG - 30.65) / 0.20, 0, 1);
      piperAbCleanCallout(
        { x: 740, y: 405, visible: true }, 960, 245,
        isSpray ? "高压气雾喷出" : "误启泵 A",
        isSpray ? "凝析气冲破松盖板缝隙" : "夜班重启无安全阀备用泵",
        "#EF4444", aA
      );
    }
  }

  // 3. 斜俯视剖面层标注（00:34.5–00:42.988 · 00:38 验收帧）：① 泵区喷火 -> ② 压缩模块爆燃 -> ③ 控制室失效
  function piperAbObliqueCallouts(tG) {
    var scene = getPiperAb3D();
    if (!scene || !scene.projectPoint) return;
    var pPump = scene.projectPoint([-3.2, 11.4, 6.4]);
    var pComp = scene.projectPoint([-1.5, 13.8, 0.0]);
    var pCtrl = scene.projectPoint([-11.2, 13.2, 4.5]);

    var a1 = clamp((tG - 34.60) / 0.22, 0, 1);
    var a2 = clamp((tG - 36.25) / 0.22, 0, 1);
    var a3 = clamp((tG - 37.55) / 0.22, 0, 1);

    piperAbCleanCallout(pPump, 1180, 620, "① 泵区喷火", "法兰泄漏瞬间点燃", "#F59E0B", a1);
    piperAbCleanCallout(pComp, 1220, 260, "② 压缩模块爆燃", "高压气爆闪扩张", "#EF4444", a2);
    piperAbCleanCallout(pCtrl, 130, 320, "③ 控制室失效", "窗灯骤灭 · 指挥瘫痪", "#EF4444", a3);
  }

  // 4. 宏观海图层（00:42.988–00:55.0 · 22:20–23:20 · 00:46 & 00:52 验收帧）：
  //    暗色北海等深线海图 + 派珀中心火点逐级放大 + 三条海底管线依次爆红 + 高密度发光箭头倒灌
  function piperAbDrawSeaChart(tG) {
    var sh = piperAbJumpShake(tG);
    ctx.save();
    ctx.translate(sh.dx, sh.dy);

    // 1) 暗色北海深海渐变底图
    var bgG = ctx.createRadialGradient(W * 0.56, H * 0.50, 60, W * 0.56, H * 0.50, W * 0.72);
    bgG.addColorStop(0, "#0C1E33");
    bgG.addColorStop(0.55, "#071322");
    bgG.addColorStop(1, "#040A14");
    ctx.fillStyle = bgG;
    ctx.fillRect(-20, -20, W + 40, H + 40);

    // 2) 北海海图等深线（多层柔细闭环等深线，拉出海图层次感）
    ctx.save();
    ctx.strokeStyle = "rgba(56, 189, 248, 0.11)";
    ctx.lineWidth = 1.2;
    for (var b = 0; b < 7; b++) {
      var rx = 180 + b * 115, ry = 120 + b * 78;
      ctx.beginPath();
      for (var a = 0; a <= 64; a++) {
        var ang = (a / 64) * Math.PI * 2;
        var wob = 1.0 + 0.08 * Math.sin(ang * 3.0 + b) + 0.05 * Math.cos(ang * 5.0 - b * 1.7);
        var px = W * 0.56 + Math.cos(ang) * rx * wob;
        var py = H * 0.50 + Math.sin(ang) * ry * wob;
        if (a === 0) ctx.moveTo(px, py); else ctx.lineTo(px, py);
      }
      ctx.closePath();
      ctx.stroke();
    }
    // 经纬细网格
    ctx.strokeStyle = "rgba(148, 163, 184, 0.07)";
    ctx.lineWidth = 1.0;
    for (var gx = 160; gx < W; gx += 200) {
      ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, H); ctx.stroke();
    }
    for (var gy = 140; gy < H; gy += 180) {
      ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(W, gy); ctx.stroke();
    }
    // 西南角苏格兰陆地暗色轮廓与阿伯丁坐标锚点
    ctx.fillStyle = "#0F1D2C";
    ctx.strokeStyle = "rgba(100, 140, 175, 0.28)";
    ctx.lineWidth = 1.6;
    ctx.beginPath();
    ctx.moveTo(0, H);
    ctx.lineTo(0, 620);
    ctx.lineTo(145, 650);
    ctx.lineTo(250, 745);
    ctx.lineTo(315, 860);
    ctx.lineTo(290, H);
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
    ctx.fillStyle = "rgba(148, 163, 184, 0.55)";
    ctx.font = "700 18px " + FONT; ctx.textAlign = "left";
    ctx.fillText("苏格兰 · 阿伯丁", 48, 825);
    ctx.restore();

    // 3) 中心派珀·阿尔法与 3 座相连邻台坐标
    var pPiper = { x: W * 0.56, y: H * 0.50 };
    var pTartan = { x: W * 0.34, y: H * 0.72 };
    var pMcp01  = { x: W * 0.33, y: H * 0.25 };
    var pClay   = { x: W * 0.22, y: H * 0.50 };

    var tartanOn = tG >= 42.988; // 22:20 [+20m]
    var mcpOn    = tG >= 50.347; // 22:50 [+50m]
    var clayOn   = tG >= 53.000; // 23:20 [+80m]
    var activeLines = (tartanOn ? 1 : 0) + (mcpOn ? 1 : 0) + (clayOn ? 1 : 0);

    // 绘制海底输气管线 + 高密度发光脉冲倒灌箭头（从邻台高速涌向派珀中心！）
    function drawPipeline(src, dst, isRed, name, timeTag) {
      var dx = dst.x - src.x, dy = dst.y - src.y;
      var len = Math.hypot(dx, dy) || 1;
      var ux = dx / len, uy = dy / len;
      var nx = -uy, ny = ux;

      ctx.save();
      if (isRed) {
        ctx.shadowColor = "rgba(239, 68, 68, 0.90)";
        ctx.shadowBlur = 18;
        ctx.strokeStyle = "#EF4444";
        ctx.lineWidth = 6.5;
      } else {
        ctx.strokeStyle = "rgba(56, 189, 248, 0.42)";
        ctx.lineWidth = 3.2;
        ctx.setLineDash([10, 8]);
      }
      ctx.beginPath(); ctx.moveTo(src.x, src.y); ctx.lineTo(dst.x, dst.y); ctx.stroke();
      ctx.setLineDash([]);
      ctx.restore();

      // 高密度发光脉冲倒灌箭头（持续高速从邻台冲向派珀中心火点）
      if (isRed) {
        ctx.save();
        var numArrows = 9;
        for (var ai = 0; ai < numArrows; ai++) {
          var u = ((tG * 0.85 + ai / numArrows) % 1.0);
          var px = lerp(src.x, dst.x, u);
          var py = lerp(src.y, dst.y, u);
          var fade = Math.sin(u * Math.PI);
          ctx.strokeStyle = "rgba(254, 240, 138, " + (0.95 * fade).toFixed(3) + ")";
          ctx.lineWidth = 3.4;
          ctx.lineCap = "round"; ctx.lineJoin = "round";
          ctx.beginPath();
          ctx.moveTo(px - ux * 13 + nx * 10, py - uy * 13 + ny * 10);
          ctx.lineTo(px + ux * 5, py + uy * 5);
          ctx.lineTo(px - ux * 13 - nx * 10, py - uy * 13 - ny * 10);
          ctx.stroke();
        }
        ctx.restore();
      }

      // 邻台节点与极简无边框标注
      ctx.save();
      ctx.fillStyle = isRed ? "#EF4444" : "#38BDF8";
      ctx.beginPath(); ctx.arc(src.x, src.y, isRed ? 10 : 7, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = "#F8FAFC";
      ctx.beginPath(); ctx.arc(src.x, src.y, 4, 0, Math.PI * 2); ctx.fill();
      ctx.restore();

      piperAbCleanCallout(
        null, src.x - 195, src.y - 34,
        name, isRed ? (timeTag + " · 高压倒灌") : "相连输气管线",
        isRed ? "#EF4444" : "#38BDF8", 1.0
      );
    }

    drawPipeline(pTartan, pPiper, tartanOn, "塔坦", "22:20 破裂");
    drawPipeline(pMcp01,  pPiper, mcpOn,    "MCP-01", "22:50 破裂");
    drawPipeline(pClay,   pPiper, clayOn,   "克莱莫", "23:20 破裂");

    // 4) 派珀·阿尔法中心燃烧火点（随 1/2/3 条管线倒灌逐级放大！）
    var fireScale = 0.72 + activeLines * 0.42;
    var pulse = 0.92 + 0.14 * Math.sin(tG * 13.0);
    var rFire = 88 * fireScale * pulse;
    ctx.save();
    var fg = ctx.createRadialGradient(pPiper.x, pPiper.y, 6, pPiper.x, pPiper.y, rFire);
    fg.addColorStop(0.0, "rgba(255, 250, 220, 0.98)");
    fg.addColorStop(0.24, "rgba(255, 115, 24, 0.88)");
    fg.addColorStop(0.58, "rgba(220, 38, 38, 0.46)");
    fg.addColorStop(1.0, "rgba(220, 38, 38, 0)");
    ctx.fillStyle = fg;
    ctx.beginPath(); ctx.arc(pPiper.x, pPiper.y, rFire, 0, Math.PI * 2); ctx.fill();

    // 扩散警示脉冲环
    var rp = (tG * 0.9) % 1.0;
    ctx.strokeStyle = "rgba(239, 68, 68, " + ((1 - rp) * 0.75).toFixed(3) + ")";
    ctx.lineWidth = 2.6;
    ctx.beginPath(); ctx.arc(pPiper.x, pPiper.y, 30 + rp * (90 + activeLines * 45), 0, Math.PI * 2); ctx.stroke();
    ctx.restore();

    // 中心派珀主标（右侧留白处，不挡管线）
    var statusTitle = activeLines === 1 ? "塔坦管线倒灌" : (activeLines === 2 ? "双线高压倒灌" : "三线燃料失控");
    piperAbCleanCallout(
      { x: pPiper.x + 24, y: pPiper.y - 18, visible: true },
      pPiper.x + 160, pPiper.y - 95,
      "派珀·阿尔法", statusTitle, "#EF4444", 1.0
    );

    ctx.restore();
  }

  // =========================================================================
  // 5 镜重构入口（00:00–01:01.535；01:02 静音卡与 01:04 结尾双选保持原样不动）
  // =========================================================================
  // AB 镜1（00:00.0–00:13.835 · 远景纵深开场：低角度夜海+前景暗浪+中景火炬平台+远景邻台灯点）
  DRAW.piper_ab_hook = function (p, t) {
    var tG = 0.0 + t;
    piperAbDraw3D(tG);
    piperAbForegroundSeaMist(tG);
    piperAbTopTimeline(tG);
    piperAbChrome();
  };

  // AB 镜2（00:13.835–00:27.040 · 微距层：双泵并排 -> 18:00 拆阀盖松 -> 21:45 工单红斜线交班断档）
  DRAW.piper_ab_permits = function (p, t) {
    var tG = 13.835 + t;
    piperAbDrawMacroPumps(tG);
    piperAbTopTimeline(tG);
    piperAbChrome();
  };

  // AB 镜3（00:27.040–00:42.988 · 27.0–34.5 泵B停机/误启泵A喷白雾 -> 34.5–43.0 40°斜俯视①②③顺序起火）
  DRAW.piper_ab_explosion = function (p, t) {
    var tG = 27.040 + t;
    if (tG < 34.50) {
      piperAbDrawMacroPumps(tG);
    } else {
      piperAbDraw3D(tG);
      piperAbObliqueCallouts(tG);
    }
    piperAbTopTimeline(tG);
    piperAbChrome();
  };

  // AB 镜4（00:42.988–00:50.347 · 宏观海图层：22:20 [+20m] 塔坦管线爆红倒灌）
  DRAW.piper_ab_tartan = function (p, t) {
    var tG = 42.988 + t;
    piperAbDrawSeaChart(tG);
    piperAbTopTimeline(tG);
    piperAbChrome();
  };

  // AB 镜5（00:50.347–01:01.535 · 50.35–55.0 22:50/23:20 三线倒灌 -> 55.0–61.535 切回低角度3D沉海 -> 急黑入静音卡）
  DRAW.piper_ab_collapse = function (p, t) {
    var tG = 50.347 + t;
    if (tG < 55.00) {
      piperAbDrawSeaChart(tG);
    } else {
      var sh = piperAbJumpShake(tG);
      ctx.save();
      ctx.translate(sh.dx, sh.dy);
      piperAbDraw3D(tG);
      ctx.restore();
      // 01:01.35–01:01.535 急暗切入 2 秒静默留白卡（保留 22% 暗部轮廓防末帧触发平帧拦截）
      if (tG > 61.30) {
        var bk = clamp((tG - 61.30) / 0.22, 0, 1) * 0.76;
        ctx.fillStyle = "rgba(6, 10, 18, " + bk.toFixed(3) + ")";
        ctx.fillRect(0, 0, W, H);
      }
    }
    piperAbTopTimeline(tG);
    piperAbChrome();
  };

  // AB 镜6（01:01.535–01:03.535 · 2s 绝对静音骤停留白：清除 3D 噪点与 HUD，纯暗底居中大字）
  DRAW.piper_ab_silence = function (p, t) {
    ctx.save();
    var rg = ctx.createRadialGradient(W * 0.5, H * 0.48, 40, W * 0.5, H * 0.48, W * 0.62);
    rg.addColorStop(0, "#142033");
    rg.addColorStop(0.55, "#0B1320");
    rg.addColorStop(1, "#060A12");
    ctx.fillStyle = rg;
    ctx.fillRect(0, 0, W, H);

    ctx.fillStyle = "rgba(245, 158, 11, 0.72)";
    ctx.fillRect(W * 0.5 - 120, H * 0.5 - 82, 240, 2.5);
    ctx.fillRect(W * 0.5 - 120, H * 0.5 + 72, 240, 2.5);

    ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.font = "900 74px " + FONT;
    ctx.fillStyle = "#F8FAFC";
    ctx.fillText("167 人遇难 · 61 人逃生", W * 0.5, H * 0.5 - 6);

    ctx.font = "700 22px " + FONT;
    ctx.fillStyle = "#94A3B8";
    ctx.fillText("1988.7.6 · 北海派珀·阿尔法平台", W * 0.5, H * 0.5 + 112);
    ctx.restore();
  };

  // AB 镜7（01:03.535–01:21.147 · 结尾双选：极简暗海背景 + 居中放大对称磨砂卡「关阀」vs「等令」）
  DRAW.piper_ab_closing = function (p, t) {
    piperAbDraw3D(63.535 + t, "calm_sea");
    // 极简暗海轻压暗，确保双选磨砂卡通透锐利
    ctx.save();
    ctx.fillStyle = "rgba(6, 14, 26, 0.34)";
    ctx.fillRect(0, 0, W, H);
    ctx.restore();

    var cullenA = 1.0 - ease(seg(p, 0.44, 0.50));
    var choiceA = ease(seg(p, 0.46, 0.53));
    if (cullenA > 0.02) {
      var cw = 1140, ch = 340, cx = Math.round((W - cw) / 2), cy = 290;
      ctx.save();
      ctx.globalAlpha = cullenA;
      piperAbSmokedCard(cx, cy, cw, ch, { accent: "#F59E0B", bg: "rgba(9, 18, 32, 0.84)" });
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.font = "800 18px Consolas,monospace"; ctx.fillStyle = "#FBBF24";
      ctx.fillText("LORD CULLEN INQUIRY · 1990 · CM 1310", cx + 36, cy + 44);
      ctx.font = "900 34px " + FONT; ctx.fillStyle = "#F8FAFC";
      ctx.fillText("165 名平台人员 + 2 名救援人员遇难 · 61 人逃生", cx + 36, cy + 102);
      ctx.strokeStyle = "rgba(148, 163, 184, 0.24)"; ctx.lineWidth = 1.5;
      ctx.beginPath(); ctx.moveTo(cx + 36, cy + 144); ctx.lineTo(cx + cw - 36, cy + 144); ctx.stroke();
      ctx.font = "800 26px " + FONT; ctx.fillStyle = "#E2E8F0";
      ctx.fillText("• 库伦报告提出 106 条安全整改建议，监管移出能源部门", cx + 36, cy + 198);
      ctx.fillText("• 保险损失约 17 亿英镑（折合当代约 46 亿英镑）", cx + 36, cy + 258);
      ctx.restore();
    }
    if (choiceA > 0.02) {
      var ca = choiceA;
      var shEnd = piperAbScreenShake2D(t - 14.96, 9); // 01:18.5 重拍 thud
      ctx.save();
      ctx.globalAlpha = ca;
      ctx.translate(shEnd.dx, shEnd.dy);

      // 顶部居中主横幅（宽 1180px，严格居中）
      var bw = 1180, bh = 100, bx = Math.round((W - bw) / 2), by = 148;
      piperAbSmokedCard(bx, by, bw, bh, { accent: "#F59E0B", bg: "rgba(9, 18, 32, 0.86)" });
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.font = "900 38px " + FONT; ctx.fillStyle = "#F8FAFC";
      ctx.fillText("邻台起火命令未到 · 评论打两字", W * 0.5, by + 50);

      // 居中放大对称磨砂卡「关阀」vs「等令」
      var cardW = 560, cardH = 380, gap = 60;
      var lx = Math.round((W - (cardW * 2 + gap)) / 2);
      var rx = lx + cardW + gap;
      var cardY = 296;

      piperAbSmokedCard(lx, cardY, cardW, cardH, {
        accent: "#F59E0B", bg: "rgba(14, 24, 42, 0.86)", border: "rgba(245, 158, 11, 0.72)", radius: 14, noStripe: true
      });
      ctx.fillStyle = "#F59E0B"; ctx.fillRect(lx, cardY, cardW, 8);
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.font = "800 22px " + FONT; ctx.fillStyle = "#FBBF24";
      ctx.fillText("选项 A · 立即切断", lx + cardW * 0.5, cardY + 64);
      ctx.font = "900 108px " + FONT; ctx.fillStyle = "#F8FAFC";
      ctx.fillText("关阀", lx + cardW * 0.5, cardY + 188);
      ctx.font = "700 22px " + FONT; ctx.fillStyle = "#CBD5E1";
      ctx.fillText("先停产保命 · 承担误停产损失", lx + cardW * 0.5, cardY + 310);

      piperAbSmokedCard(rx, cardY, cardW, cardH, {
        accent: "#38BDF8", bg: "rgba(14, 24, 42, 0.86)", border: "rgba(56, 189, 248, 0.72)", radius: 14, noStripe: true
      });
      ctx.fillStyle = "#38BDF8"; ctx.fillRect(rx, cardY, cardW, 8);
      ctx.font = "800 22px " + FONT; ctx.fillStyle = "#7DD3FC";
      ctx.fillText("选项 B · 遵守流程", rx + cardW * 0.5, cardY + 64);
      ctx.font = "900 108px " + FONT; ctx.fillStyle = "#F8FAFC";
      ctx.fillText("等令", rx + cardW * 0.5, cardY + 188);
      ctx.font = "700 22px " + FONT; ctx.fillStyle = "#CBD5E1";
      ctx.fillText("按规程等指令 · 避免越权追责", rx + cardW * 0.5, cardY + 310);

      ctx.fillStyle = "#0F172A"; ctx.beginPath(); ctx.arc(W * 0.5, cardY + cardH * 0.5, 36, 0, 7); ctx.fill();
      ctx.strokeStyle = "#F59E0B"; ctx.lineWidth = 2.6;
      ctx.beginPath(); ctx.arc(W * 0.5, cardY + cardH * 0.5, 36, 0, 7); ctx.stroke();
      ctx.font = "900 24px Consolas,monospace"; ctx.fillStyle = "#F8FAFC";
      ctx.fillText("VS", W * 0.5, cardY + cardH * 0.5 + 1);
      ctx.restore();
    }
    piperAbChrome();
  };

  // ============================================================================
  // S02E11 《深水地平线 Deepwater Horizon》第二季新规则模块（统一引擎一处实现 · 2026-12-27）
  // 跟随主角：一股原油（井底5,600m→穿防喷器→浮上海面→漂到路易斯安那等四州海岸）
  // 状态色线：金线=已证实路径（原油实际走过的路线）；青线=地下/水下路径（井筒、防喷器、救援井未钻通段）
  // 进度指示：「第 X 天 / 87 天」常驻左上角 HUD（y=72）只出现一次，与原油主角分离
  // ============================================================================
  var DWH_GEO = {
    WELL:        [-88.366, 28.738], // 马孔多探井 MC252（28°44'17"N, 88°21'58"W）
    DELTA:       [-89.150, 29.150], // 密西西比河三角洲（路易斯安那海岸，约66km西北）
    VENICE:      [-89.355, 29.277], // 威尼斯港（路易斯安那）
    GRAND_ISLE:  [-89.987, 29.237], // 格兰德艾尔（路易斯安那西翼）
    BILOXI:      [-88.885, 30.396], // 密西西比州比洛克西海岸
    MOBILE:      [-88.040, 30.250], // 阿拉巴马州多芬岛/莫比尔湾
    PENSACOLA:   [-87.217, 30.330], // 佛罗里达狭长地带彭萨科拉海岸
    PANAMA_CITY: [-85.750, 30.150], // 佛罗里达狭长地带东延
    SHORE_DIST:  [[-89.150, 29.150], [-88.780, 28.950], [-88.366, 28.738]],
    DRIFT_DELTA: [[-88.366, 28.738], [-88.680, 28.880], [-88.940, 29.020], [-89.150, 29.150]],
    DRIFT_MS:    [[-88.366, 28.738], [-88.580, 29.320], [-88.760, 29.880], [-88.885, 30.396]],
    DRIFT_AL:    [[-88.366, 28.738], [-88.240, 29.350], [-88.120, 29.850], [-88.040, 30.250]],
    DRIFT_FL:    [[-88.366, 28.738], [-87.980, 29.320], [-87.580, 29.860], [-87.217, 30.330]],
    COAST_4ST:   [
      [-90.450, 29.120], [-89.987, 29.237], [-89.355, 29.277], [-89.150, 29.150],
      [-89.220, 29.750], [-88.885, 30.396], [-88.450, 30.340], [-88.040, 30.250],
      [-87.620, 30.280], [-87.217, 30.330], [-86.450, 30.380], [-85.750, 30.150]
    ]
  };

  function dwhChrome() {
    ctx.save();
    aralHaloText("超级工程 · 深水地平线", 72, 24, "900 20px " + FONT, KS2.ink, "left", "middle", 6.5, KS2.halo);
    aralHaloText("28.738°N, 88.366°W · MACONDO MC252", W - 72, 24, "800 18px Consolas,monospace", KS2.goldText, "right", "middle", 6.5, KS2.halo);
    ctx.restore();
  }

  // 主角写实小模型：一股原油（琥珀暗油核 + 暖白衬圈 + 油膜涟漪，非卡通）
  function dwhOilNode(x, y, sc, isSubsea, t) {
    ctx.save();
    var s = sc || 1;
    var col = isSubsea ? KS2.cyan : KS2.gold;
    var ph = (t * 0.92) % 1;
    ctx.globalAlpha = (1 - ph) * 0.78;
    ctx.strokeStyle = col; ctx.lineWidth = 2.6;
    ctx.beginPath(); ctx.arc(x, y, (12 + ph * 26) * s, 0, 7); ctx.stroke();
    ctx.globalAlpha = 1;
    ctx.translate(x, y); ctx.scale(s, s);
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(0, 0, 12.5, 0, 7); ctx.fill();
    // 写实原油滴/流核心（深褐黑油核 + 暖金边）
    ctx.fillStyle = isSubsea ? "#0E7490" : "#1C1917";
    ctx.beginPath(); ctx.arc(0, 0, 8.8, 0, 7); ctx.fill();
    ctx.strokeStyle = isSubsea ? "#67E8F9" : "#F59E0B"; ctx.lineWidth = 2.4;
    ctx.beginPath(); ctx.arc(0, 0, 8.8, 0, 7); ctx.stroke();
    ctx.fillStyle = isSubsea ? "#A5F3FC" : "#FBBF24";
    ctx.beginPath(); ctx.arc(-2.6, -2.6, 2.4, 0, 7); ctx.fill();
    ctx.restore();
  }

  // 写实半潜式深水钻井平台工程小模型（双浮箱+四立柱+主甲板+井架+直升机坪，支持正常/沉没残骸轮廓）
  function dwhRigModel(cx, cy, sc, opts) {
    opts = opts || {};
    var s = sc || 1;
    ctx.save();
    ctx.translate(cx, cy);
    if (opts.tilt) ctx.rotate(opts.tilt);
    ctx.globalAlpha = opts.alpha != null ? opts.alpha : 1;
    var w = 156 * s, h = 64 * s;
    // 双浮箱底架
    ctx.fillStyle = opts.sunk ? "rgba(71,85,105,0.55)" : "#1E293B";
    ctx.strokeStyle = opts.sunk ? "#94A3B8" : "#F8FAFC";
    ctx.lineWidth = Math.max(1.6, 2.2 * s);
    if (opts.sunk) ctx.setLineDash([7, 5]);
    ctx.fillRect(-w * 0.56, h * 0.34, w * 1.12, 16 * s);
    ctx.strokeRect(-w * 0.56, h * 0.34, w * 1.12, 16 * s);
    // 四立柱支撑
    var cols = [-w * 0.40, -w * 0.16, w * 0.16, w * 0.40];
    for (var i = 0; i < cols.length; i++) {
      ctx.fillStyle = opts.sunk ? "rgba(100,116,139,0.55)" : "#334155";
      ctx.fillRect(cols[i] - 7 * s, -h * 0.16, 14 * s, h * 0.50);
      ctx.strokeRect(cols[i] - 7 * s, -h * 0.16, 14 * s, h * 0.50);
    }
    // 主钢甲板
    ctx.fillStyle = opts.sunk ? "rgba(51,65,85,0.60)" : "#475569";
    ctx.fillRect(-w * 0.50, -h * 0.38, w, h * 0.28);
    ctx.strokeRect(-w * 0.50, -h * 0.38, w, h * 0.28);
    // 钢桁架钻井井架
    ctx.strokeStyle = opts.sunk ? "#CBD5E1" : "#F8FAFC";
    ctx.lineWidth = Math.max(1.8, 2.4 * s);
    ctx.beginPath();
    ctx.moveTo(-22 * s, -h * 0.38); ctx.lineTo(-7 * s, -h * 1.35);
    ctx.lineTo(7 * s, -h * 1.35); ctx.lineTo(22 * s, -h * 0.38);
    ctx.moveTo(-16 * s, -h * 0.72); ctx.lineTo(16 * s, -h * 0.72);
    ctx.moveTo(-11 * s, -h * 1.04); ctx.lineTo(11 * s, -h * 1.04);
    ctx.stroke();
    // 左侧直升机坪
    ctx.strokeStyle = opts.sunk ? "#94A3B8" : KS2.hudGold;
    ctx.beginPath(); ctx.moveTo(-w * 0.50, -h * 0.30); ctx.lineTo(-w * 0.72, -h * 0.38); ctx.stroke();
    ctx.setLineDash([]);
    ctx.restore();
  }

  // 镜1（探针1）：0.00–8.50s · 正俯视特写 · 异常物开场：平台已沉，海底井口还在喷油，一喷87天
  DRAW.deepwater_s2_hook = function (p, t) {
    ks2Bg(p);
    var plumeP = easeOutCubic(seg(p, 0.04, 0.85));
    // 深海工程剖面底框占满横屏主视野（>=60%宽，深蓝工程板非白卡）
    var bx = 330, by = 325, bw = 1260, bh = 465;
    var wellX = bx + bw * 0.44, bedY = by + bh - 62, seaY = by + 76;
    ctx.save();
    ctx.fillStyle = "rgba(11,25,44,0.82)";
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 8); ctx.fill();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.4;
    ctx.strokeRect(bx, by, bw, bh);

    // 海平面与海床线
    ctx.strokeStyle = "#38BDF8"; ctx.lineWidth = 2.6;
    ctx.beginPath(); ctx.moveTo(bx + 24, seaY); ctx.lineTo(bx + bw - 24, seaY); ctx.stroke();
    ctx.fillStyle = "#BAE6FD"; ctx.font = "800 17px " + FONT; ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.fillText("墨西哥湾海面（平台已沉没）", bx + 36, seaY - 22);
    ctx.fillStyle = "rgba(71,85,105,0.45)";
    ctx.fillRect(bx + 2, bedY, bw - 4, bh - (bedY - by) - 2);
    ctx.strokeStyle = "#94A3B8"; ctx.lineWidth = 2.4;
    ctx.beginPath(); ctx.moveTo(bx + 24, bedY); ctx.lineTo(bx + bw - 24, bedY); ctx.stroke();
    ctx.fillStyle = "#CBD5E1"; ctx.fillText("海床（水深约 1,500 米）", bx + 36, bedY + 26);

    // 海面虚线平台原址 + 海床右侧沉没平台轮廓
    dwhRigModel(wellX, seaY + 2, 0.72, { sunk: true, alpha: 0.36 });
    dwhRigModel(bx + bw * 0.74, bedY - 22, 0.88, { sunk: true, tilt: 0.24, alpha: 0.85 });
    ctx.fillStyle = "#CBD5E1"; ctx.font = "800 17px " + FONT; ctx.textAlign = "center";
    ctx.fillText("沉没的钻井平台残骸", bx + bw * 0.74, bedY + 26);

    // 海底防喷器与喷涌金线油柱
    ctx.fillStyle = "#334155"; ctx.strokeStyle = "#F8FAFC"; ctx.lineWidth = 2.2;
    ctx.fillRect(wellX - 24, bedY - 52, 48, 52); ctx.strokeRect(wellX - 24, bedY - 52, 48, 52);
    // 地下井筒青线
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 5; ctx.setLineDash([7, 5]);
    ctx.beginPath(); ctx.moveTo(wellX, bedY); ctx.lineTo(wellX, by + bh - 6); ctx.stroke(); ctx.setLineDash([]);
    // 金线油柱自井口喷涌直冲海面
    var topY = lerp(bedY - 52, seaY + 4, plumeP);
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 18;
    ctx.beginPath(); ctx.moveTo(wellX, bedY - 52); ctx.lineTo(wellX, topY); ctx.stroke();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 11;
    ctx.beginPath(); ctx.moveTo(wellX, bedY - 52); ctx.lineTo(wellX, topY); ctx.stroke();
    // 脉动喷油颗粒
    for (var i = 0; i < 6; i++) {
      var ph = (t * 0.85 + i / 6) % 1;
      var py = lerp(bedY - 55, topY + 6, ph);
      var px = wellX + Math.sin(ph * 9 + i) * 7;
      ctx.fillStyle = "#FBBF24"; ctx.beginPath(); ctx.arc(px, py, 3.6, 0, 7); ctx.fill();
    }
    ctx.restore();
    dwhOilNode(wellX, topY, 1.20, false, t);

    ks2Callout({ x: wellX, y: bedY - 52 }, 1090, 200, "平台沉了，为什么还在喷？", "海底井口持续失控喷涌不止", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "漏油计时", value: "第 1 天 / 87 天", sub: "墨西哥湾海底失控井口", progress01: 0.03, accent: KS2.gold });
    dwhChrome();
  };

  // 镜2：8.50–19.77s · 拉远交代 · 距路易斯安那海岸约66公里，水深约1,500米，井底约5,600米（证据点1）
  DRAW.deepwater_s2_macondo_66km = function (p, t) {
    ks2Bg(p);
    var lineP = easeOutCubic(seg(p, 0.06, 0.72));
    var depthP = easeOutCubic(seg(p, 0.35, 0.90));
    dsdpDrawGeoPolyline(DWH_GEO.SHORE_DIST, lineP, KS2.gold, 5.6);
    var pDelta = mapProject(DWH_GEO.DELTA);
    var pWell  = mapProject(DWH_GEO.WELL);

    // 井口向下垂直青线剖面（海面→水深1,500m→井底5,600m）
    var ySea = pWell.y, yBed = pWell.y + 82 * depthP, yBot = pWell.y + 225 * depthP;
    ctx.save();
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pDelta.x, pDelta.y, 9.5, 0, 7); ctx.fill();
    ctx.fillStyle = KS2.ink; ctx.beginPath(); ctx.arc(pDelta.x, pDelta.y, 5.5, 0, 7); ctx.fill();
    aralHaloText("路易斯安那海岸（密西西比河三角洲）", pDelta.x - 18, pDelta.y - 26, "900 20px " + FONT, KS2.ink, "right", "middle", 6.8, KS2.halo);
    aralHaloText("约 66 公里", (pDelta.x + pWell.x) * 0.5 + 16, (pDelta.y + pWell.y) * 0.5 - 24, "900 21px " + FONT, KS2.goldText, "left", "middle", 6.8, KS2.halo);

    // 青线井筒垂向延伸
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 8;
    ctx.beginPath(); ctx.moveTo(pWell.x, ySea); ctx.lineTo(pWell.x, yBot); ctx.stroke();
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 4.4; ctx.setLineDash([9, 6]);
    ctx.beginPath(); ctx.moveTo(pWell.x, ySea); ctx.lineTo(pWell.x, yBot); ctx.stroke(); ctx.setLineDash([]);
    if (depthP > 0.35) {
      aralHaloText("水深约 1,500 米（海床）", pWell.x + 22, yBed, "900 19px " + FONT, KS2.cyanHi, "left", "middle", 6.5, KS2.halo);
    }
    if (depthP > 0.72) {
      aralHaloText("井底：海平面下约 5,600 米（MC252）", pWell.x + 22, yBot, "900 20px " + FONT, KS2.ink, "left", "middle", 6.8, KS2.halo);
    }
    aralHaloText("坐标 28.74°N, 88.37°W · 马孔多探井（MC252）· 出处：DOI / BP 调查报告", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();
    dwhOilNode(pWell.x, yBot, 1.15, true, t);

    ks2Callout(pWell, 1080, 225, "跟着这股原油往回走", "马孔多探井 · 原油主角在深井底就位", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "原油起点", value: "井底就位", sub: "路易斯安那外海探井", progress01: 0.06, accent: KS2.cyan });
    dwhChrome();
  };

  // 镜3：19.77–29.71s · 推近看细节 · 深水地平线平台，越洋钻探运营、BP租用，2010钻探已完准备封井撤离
  DRAW.deepwater_s2_rig_2010 = function (p, t) {
    ks2Bg(p);
    var pWell = mapProject(DWH_GEO.WELL);
    var rigX = W * 0.44, rigY = H * 0.43;
    var pipeP = easeOutCubic(seg(p, 0.08, 0.78));

    // 青线隔水管从平台井架垂直连到海底防喷器
    var bopY = rigY + 255;
    ctx.save();
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 8.5;
    ctx.beginPath(); ctx.moveTo(rigX, rigY + 22); ctx.lineTo(rigX, lerp(rigY + 22, bopY, pipeP)); ctx.stroke();
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 4.6;
    ctx.beginPath(); ctx.moveTo(rigX, rigY + 22); ctx.lineTo(rigX, lerp(rigY + 22, bopY, pipeP)); ctx.stroke();
    // 海底防喷器基座
    ctx.fillStyle = "#1E293B"; ctx.strokeStyle = "#F8FAFC"; ctx.lineWidth = 2.4;
    ctx.fillRect(rigX - 28, bopY, 56, 48); ctx.strokeRect(rigX - 28, bopY, 56, 48);
    aralHaloText("海底防喷器（BOP）", rigX + 42, bopY + 24, "900 20px " + FONT, KS2.cyanHi, "left", "middle", 6.8, KS2.halo);
    aralHaloText("越洋钻探（Transocean）运营 · BP 租用 · 状态：钻探已完，准备临时封井撤离", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();
    dwhRigModel(rigX, rigY, 1.45, {});

    ks2Callout({ x: rigX, y: rigY - 40 }, 1110, 225, "2010 · 准备封井撤离", "深水地平线半潜平台 · 钻探即将完工", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "作业状态", value: "2010.04", sub: "准备临时封井撤离", progress01: 0.08, accent: KS2.cyan });
    dwhChrome();
  };

  // 镜4：29.71–40.58s · 沿路线平移跟随 · 水泥没封住、负压测试误判，4月20日晚甲烷冲上平台爆炸，11遇难17伤（证据点2）
  DRAW.deepwater_s2_blowout_apr20 = function (p, t) {
    ks2Bg(p);
    var surgeP = easeOutCubic(seg(p, 0.10, 0.82));
    var bx = 370, by = 340, bw = 1160, bh = 440;
    var wellX = bx + 330, yBot = by + bh - 48, yTop = by + 76;
    ctx.save();
    ctx.fillStyle = "rgba(11,25,44,0.88)";
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 8); ctx.fill();
    ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 2.6;
    ctx.strokeRect(bx, by, bw, bh);

    // 井筒纵剖面（底部水泥屏障裂缝 → 甲烷沿井筒上冲平台）
    ctx.strokeStyle = "#64748B"; ctx.lineWidth = 14;
    ctx.beginPath(); ctx.moveTo(wellX, yTop); ctx.lineTo(wellX, yBot); ctx.stroke();
    // 井底水泥封固断点
    ctx.fillStyle = "#94A3B8"; ctx.fillRect(wellX - 38, yBot - 26, 30, 26); ctx.fillRect(wellX + 8, yBot - 26, 30, 26);
    ctx.strokeStyle = "#EF4444"; ctx.lineWidth = 3.2;
    ctx.beginPath(); ctx.arc(wellX, yBot - 13, 24, 0, 7); ctx.stroke();
    ctx.fillStyle = "#FCA5A5"; ctx.font = "900 19px " + FONT; ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.fillText("① 井底水泥未封住油气", wellX + 46, yBot - 14);
    ctx.fillText("② 负压测试误判通过（异常高压读数被忽略）", wellX + 46, (yTop + yBot) * 0.52);

    // 甲烷/油气沿井筒高速上冲（青线转红金线）
    var curY = lerp(yBot - 12, yTop + 14, surgeP);
    ctx.strokeStyle = "#F59E0B"; ctx.lineWidth = 7;
    ctx.beginPath(); ctx.moveTo(wellX, yBot - 12); ctx.lineTo(wellX, curY); ctx.stroke();
    // 顶部平台轮廓与克制冲击波圆环（零血腥惨状）
    dwhRigModel(wellX, yTop - 6, 0.72, {});
    if (surgeP > 0.72) {
      var ba = ease(seg(surgeP, 0.72, 0.96));
      ctx.globalAlpha = ba;
      ctx.strokeStyle = "#EF4444"; ctx.lineWidth = 3.2; ctx.setLineDash([8, 5]);
      ctx.beginPath(); ctx.arc(wellX, yTop - 6, 44 + ba * 28, 0, 7); ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle = "#F8FAFC"; ctx.font = "900 22px " + FONT;
      ctx.fillText("③ 4 月 20 日晚：甲烷冲上平台点燃爆炸", wellX + 82, yTop + 2);
      ctx.fillStyle = "#FCA5A5"; ctx.font = "800 19px " + FONT;
      ctx.fillText("11 名工人遇难 · 17 人受伤（官方调查口径）", wellX + 82, yTop + 36);
    }
    ctx.restore();
    dwhOilNode(wellX, curY, 1.10, false, t);

    ks2Callout({ x: wellX, y: yBot - 13 }, 1110, 210, "4 月 20 日 · 11 人遇难", "井底水泥失效 + 负压测试误判 → 甲烷上冲爆炸", KS2.crimson, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "漏油计时", value: "第 1 天 / 87 天", sub: "2010.04.20 井喷失控", progress01: 0.02, accent: KS2.crimson });
    dwhChrome();
  };

  // 镜5（探针2）：40.58–50.99s · 推近看细节 · 约束可视化：平台沉没、隔水管倒海床、防喷器剪切闸板没封住钻杆
  DRAW.deepwater_s2_bop_fail = function (p, t) {
    ks2Bg(p);
    var leakP = easeOutCubic(seg(p, 0.14, 0.88));
    var bx = 350, by = 340, bw = 1200, bh = 440;
    var bopX = bx + 420, bopY = by + 235;
    ctx.save();
    ctx.fillStyle = "rgba(11,25,44,0.88)";
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 8); ctx.fill();
    ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 2.6;
    ctx.strokeRect(bx, by, bw, bh);

    // 写实海底防喷器（BOP）剖面工程图
    ctx.fillStyle = "#1E293B"; ctx.strokeStyle = "#CBD5E1"; ctx.lineWidth = 2.6;
    ctx.fillRect(bopX - 96, bopY - 115, 192, 230); ctx.strokeRect(bopX - 96, bopY - 115, 192, 230);
    // 弯曲卡位的钻杆（导致盲剪闸板无法完全合拢）
    ctx.strokeStyle = "#94A3B8"; ctx.lineWidth = 12;
    ctx.beginPath(); ctx.moveTo(bopX, bopY + 145); ctx.quadraticCurveTo(bopX + 26, bopY, bopX + 4, bopY - 135); ctx.stroke();
    // 两侧盲剪闸板向中间合拢但被偏心弯曲钻杆卡住留缝
    var jaw = lerp(0, 34, clamp(leakP * 1.6, 0, 1));
    ctx.fillStyle = "#DC2626"; ctx.strokeStyle = "#FCA5A5"; ctx.lineWidth = 2;
    ctx.fillRect(bopX - 88, bopY - 22, 46 + jaw, 44); ctx.strokeRect(bopX - 88, bopY - 22, 46 + jaw, 44);
    ctx.fillRect(bopX + 42 - jaw, bopY - 22, 46 + jaw, 44); ctx.strokeRect(bopX + 42 - jaw, bopY - 22, 46 + jaw, 44);
    // 倒塌在海床的隔水管（向右弯折）
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 6;
    ctx.beginPath(); ctx.moveTo(bopX + 4, bopY - 115); ctx.quadraticCurveTo(bopX + 18, bopY - 158, bopX + 260, bopY - 130); ctx.stroke();

    // 青线油气从闸板缝隙漏出转为金线直奔大海
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 5; ctx.setLineDash([7, 5]);
    ctx.beginPath(); ctx.moveTo(bopX, bopY + 145); ctx.lineTo(bopX + 10, bopY); ctx.stroke(); ctx.setLineDash([]);
    var outX = lerp(bopX + 12, bx + bw - 95, leakP), outY = lerp(bopY - 12, by + 95, leakP);
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 10;
    ctx.beginPath(); ctx.moveTo(bopX + 12, bopY - 12); ctx.quadraticCurveTo(bopX + 160, bopY - 140, outX, outY); ctx.stroke();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 6;
    ctx.beginPath(); ctx.moveTo(bopX + 12, bopY - 12); ctx.quadraticCurveTo(bopX + 160, bopY - 140, outX, outY); ctx.stroke();

    // 右侧清晰工程注释（零重叠）
    ctx.fillStyle = "#F8FAFC"; ctx.font = "900 22px " + FONT; ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.fillText("海底防喷器（BOP）剪切闸板", bx + 600, by + 165);
    ctx.fillStyle = "#FCA5A5"; ctx.font = "800 18px " + FONT;
    ctx.fillText("• 4 月 22 日平台沉没，隔水管倒在海床", bx + 600, by + 215);
    ctx.fillText("• 盲剪闸板未能切断并封住偏位钻杆", bx + 600, by + 255);
    ctx.fillStyle = KS2.hudGold;
    ctx.fillText("• 原油从缝隙改道 → 转金线直奔墨西哥湾", bx + 600, by + 295);
    ctx.restore();
    dwhOilNode(outX, outY, 1.18, false, t);

    ks2Callout({ x: bopX, y: bopY - 22 }, 1090, 210, "最后一道防线，没封住", "防喷器未切断钻杆 · 原油改道直奔大海", KS2.crimson, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "漏油计时", value: "第 3 天 / 87 天", sub: "2010.04.22 平台沉没", progress01: 3 / 87, accent: KS2.crimson });
    dwhChrome();
  };

  // 镜6：50.99–59.71s · 沿路线平移跟随 · 浮上海面摊成油膜，最初估计每天1,000桶，几天后改口5,000桶
  DRAW.deepwater_s2_est_1000 = function (p, t) {
    ks2Bg(p);
    var spreadP = easeOutCubic(seg(p, 0.06, 0.86));
    var pWell = mapProject(DWH_GEO.WELL);
    dsdpDrawGeoPolyline(DWH_GEO.DRIFT_DELTA, spreadP * 0.45, KS2.gold, 6.0);
    var cur = seikanInterpGeo(DWH_GEO.DRIFT_DELTA, spreadP * 0.45);

    // 海面油膜柔和琥珀扩散区
    ctx.save();
    ctx.globalAlpha = 0.34 * spreadP;
    ctx.fillStyle = "#92400E";
    ctx.beginPath(); ctx.ellipse(pWell.x - 24 * spreadP, pWell.y - 16 * spreadP, 95 * spreadP + 20, 62 * spreadP + 15, -0.4, 0, 7); ctx.fill();
    ctx.globalAlpha = 1;
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.6; ctx.setLineDash([8, 6]);
    ctx.beginPath(); ctx.ellipse(pWell.x - 24 * spreadP, pWell.y - 16 * spreadP, 95 * spreadP + 20, 62 * spreadP + 15, -0.4, 0, 7); ctx.stroke(); ctx.setLineDash([]);
    if (p > 0.56) {
      aralHaloText("几天后改口：5,000 桶/天（4 月 29 日官方/BP 估算）", W * 0.5, 780, "900 23px " + FONT, KS2.goldText, "center", "middle", 7.2, KS2.halo);
    }
    aralHaloText("出处：2010 年 4 月 24 日 / 4 月 29 日官方与 BP 初期对外估算口径", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();
    dwhOilNode(cur.x, cur.y, 1.15, false, t);

    var dayN = Math.round(lerp(5, 10, spreadP));
    ks2Callout(pWell, 1110, 225, "最初估计：1,000 桶/天", "原油浮上海面摊开油膜 · 初期估量严重偏低", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "漏油计时", value: "第 " + dayN + " 天 / 87 天", sub: "海面油膜开始扩散", progress01: dayN / 87, accent: KS2.gold });
    dwhChrome();
  };

  // 镜7（探针3）：59.71–70.91s · 正俯视特写 · 状态对比：1,000 桶/天 vs 实测 62,000 桶/天（两条油柱粗细同框对比，证据点3）
  DRAW.deepwater_s2_flow_62000 = function (p, t) {
    ks2Bg(p);
    var growP = easeOutCubic(seg(p, 0.08, 0.74));
    var bx = 340, by = 345, bw = 1220, bh = 430;
    ctx.save();
    ctx.fillStyle = "rgba(11,25,44,0.88)";
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 8); ctx.fill();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.6;
    ctx.strokeRect(bx, by, bw, bh);

    // 左侧：最初估计 1,000 桶/天（极细柱） vs 右侧：FRTG 实测 62,000 桶/天（巨粗金油柱，相差 62 倍！）
    var baseY = by + bh - 86, maxH = 240;
    var x1 = bx + 310, x2 = bx + 830;
    // 细柱 1,000 桶/天（宽 8px）
    var h1 = Math.max(24, maxH * 0.16 * growP);
    ctx.fillStyle = "#94A3B8"; ctx.fillRect(x1 - 5, baseY - h1, 10, h1);
    ctx.fillStyle = "#CBD5E1"; ctx.font = "900 22px " + FONT; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText("初期对外估计", x1, baseY + 28);
    ctx.font = "900 26px Consolas,monospace"; ctx.fillStyle = "#94A3B8";
    ctx.fillText("1,000 桶/天", x1, baseY - h1 - 26);

    // 粗油柱 62,000 桶/天（宽 190px，视觉冲击直给几十倍差距）
    var h2 = maxH * growP;
    var grd = ctx.createLinearGradient(x2 - 95, 0, x2 + 95, 0);
    grd.addColorStop(0, "#78350F"); grd.addColorStop(0.5, "#D97706"); grd.addColorStop(1, "#78350F");
    ctx.fillStyle = grd; ctx.fillRect(x2 - 95, baseY - h2, 190, h2);
    ctx.strokeStyle = "#FBBF24"; ctx.lineWidth = 2.6; ctx.strokeRect(x2 - 95, baseY - h2, 190, h2);
    ctx.fillStyle = "#F8FAFC"; ctx.font = "900 22px " + FONT;
    ctx.fillText("联邦流量技术组（FRTG）实测", x2, baseY + 28);
    ctx.font = "900 32px Consolas,monospace"; ctx.fillStyle = KS2.hudGold;
    ctx.fillText("62,000 桶/天", x2, baseY - h2 - 30);

    // 封井前仍约 53,000 桶/天副说明
    ctx.fillStyle = "#CBD5E1"; ctx.font = "700 17px " + FONT;
    ctx.fillText("账本相差几十倍（封井前仍约 53,000 桶/天，±10%）· 出处：U.S. DOI / FRTG 2010", bx + bw * 0.5, by + bh - 24);
    ctx.restore();

    ks2Callout({ x: x2 + 95, y: baseY - h2 * 0.55 }, 1180, 210, "账本差了几十倍", "实测远超初期估算 · 堵漏打法一开始就对不上", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "流量对比", value: "62× 差距", sub: "初期估算 vs 实测流量", progress01: 0.26, accent: KS2.gold });
    dwhChrome();
  };

  // 镜8（探针4）：70.91–80.68s · 拉远交代 · 真实影像一插：NASA Terra MODIS 2010-05-24 卫星油膜实拍 + 490万桶/80万桶回收
  DRAW.deepwater_s2_total_490m = function (p, t) {
    ks2Bg(p);
    var pWell = mapProject(DWH_GEO.WELL);
    dsdpDrawGeoPolyline(DWH_GEO.DRIFT_DELTA, 1.0, KS2.gold, 5.8);
    var imgA = ease(seg(p, 0.04, 0.16));

    // NASA MODIS 真实卫星实拍（Public Domain，深底装裱无白卡，清晰注明来源与日期）
    if (imgA > 0.02 && DWH_MODIS_IMG) {
      var px = 112, py = 330, pw = 510, ph = Math.round(pw * (DWH_MODIS_IMG.height / DWH_MODIS_IMG.width));
      ctx.save(); ctx.globalAlpha = imgA;
      ctx.fillStyle = "rgba(11,25,44,0.92)";
      ctx.fillRect(px - 6, py - 6, pw + 12, ph + 44);
      ctx.drawImage(DWH_MODIS_IMG, px, py, pw, ph);
      ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.6;
      ctx.strokeRect(px - 6, py - 6, pw + 12, ph + 44);
      ctx.font = "700 15px " + FONT; ctx.fillStyle = "#F8FAFC";
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.fillText("真实卫星实拍：2010.5.24 油膜（NASA Terra MODIS · Public domain）", px + 4, py + ph + 19);
      ctx.restore();
    }

    ctx.save();
    aralHaloText("美国水域史上最大海上漏油 · 联邦流量技术组估算口径（含回收量，±10%）", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();
    dwhOilNode(pWell.x, pWell.y, 1.15, false, t);

    ks2Callout(pWell, 1080, 225, "约 490 万桶 · 约 80 万桶回收", "持续喷涌近三个月 · 其余大多进入墨西哥湾", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "漏油计时", value: "第 34 天 / 87 天", sub: "2010.05.24 卫星实拍", progress01: 34 / 87, accent: KS2.gold });
    dwhChrome();
  };

  // 镜9：80.68–88.98s · 沿路线平移跟随 · 油膜顺风洋流靠岸：4月底密西西比河三角洲，6月初四个州海岸（证据点4）
  DRAW.deepwater_s2_landfall_4states = function (p, t) {
    ks2Bg(p);
    var p1 = easeOutCubic(seg(p, 0.05, 0.42));
    var p2 = easeOutCubic(seg(p, 0.36, 0.88));
    dsdpDrawGeoPolyline(DWH_GEO.DRIFT_DELTA, p1, KS2.gold, 6.2);
    if (p2 > 0.02) {
      dsdpDrawGeoPolyline(DWH_GEO.DRIFT_MS, p2, KS2.gold, 5.4);
      dsdpDrawGeoPolyline(DWH_GEO.DRIFT_AL, p2, KS2.gold, 5.4);
      dsdpDrawGeoPolyline(DWH_GEO.DRIFT_FL, p2, KS2.gold, 5.4);
    }

    var stops = [
      { ll: DWH_GEO.DELTA,     lbl: "路易斯安那（4 月底登陆）", at: 0.36, dx: -18, dy: 24, align: "right" },
      { ll: DWH_GEO.BILOXI,    lbl: "密西西比州",              at: 0.62, dx: -14, dy: -22, align: "right" },
      { ll: DWH_GEO.MOBILE,    lbl: "阿拉巴马州",              at: 0.72, dx:   0, dy: -28, align: "center" },
      { ll: DWH_GEO.PENSACOLA, lbl: "佛罗里达州（6 月初）",    at: 0.80, dx:  16, dy: -20, align: "left" }
    ];
    ctx.save();
    for (var i = 0; i < stops.length; i++) {
      if (p < stops[i].at) continue;
      var pt = mapProject(stops[i].ll);
      var a = ease(seg(p, stops[i].at, stops[i].at + 0.12));
      ctx.globalAlpha = a;
      ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pt.x, pt.y, 9.5, 0, 7); ctx.fill();
      ctx.fillStyle = KS2.crimson; ctx.beginPath(); ctx.arc(pt.x, pt.y, 5.6, 0, 7); ctx.fill();
      aralHaloText(stops[i].lbl, pt.x + stops[i].dx, pt.y + stops[i].dy, "900 19px " + FONT, KS2.ink, stops[i].align, "middle", 6.8, KS2.halo);
    }
    ctx.restore();
    var oilPos = p < 0.42 ? seikanInterpGeo(DWH_GEO.DRIFT_DELTA, p1) : seikanInterpGeo(DWH_GEO.DRIFT_FL, p2);
    dwhOilNode(oilPos.x, oilPos.y, 1.12, false, t);

    var dayN = Math.round(lerp(11, 46, easeOutCubic(p)));
    ks2Callout(mapProject(DWH_GEO.DELTA), 1100, 225, "4 月底登陆 · 6 月初四州", "油膜顺风和洋流靠岸 · 扩散至墨西哥湾四州", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "漏油计时", value: "第 " + dayN + " 天 / 87 天", sub: "LA → MS → AL → FL", progress01: dayN / 87, accent: KS2.gold });
    dwhChrome();
  };

  // 镜10（探针5）：88.98–100.49s · 拉远交代 · 2,113公里海岸线污染，渔业禁区超联邦水域三分之一，海鲜与旅游停摆
  DRAW.deepwater_s2_coast_2113km = function (p, t) {
    ks2Bg(p);
    var coastP = easeOutCubic(seg(p, 0.05, 0.82));
    var zoneA  = ease(seg(p, 0.25, 0.65));
    // 联邦水域禁渔区轮廓（一笔勾出，峰值 36.6% 联邦水域）
    var pWell = mapProject(DWH_GEO.WELL);
    if (zoneA > 0.02) {
      ctx.save(); ctx.globalAlpha = zoneA;
      ctx.fillStyle = "rgba(185,28,28,0.20)";
      ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 3.0; ctx.setLineDash([10, 7]);
      ctx.beginPath(); ctx.ellipse(pWell.x + 12, pWell.y - 36, 285, 138, -0.14, 0, 7); ctx.fill(); ctx.stroke();
      ctx.setLineDash([]);
      aralHaloText("联邦渔业禁区（峰值占联邦水域 36.6%）", pWell.x + 12, pWell.y + 42, "900 20px " + FONT, KS2.crimsonText, "center", "middle", 7.0, KS2.halo);
      ctx.restore();
    }
    // 金线沿四州污染海岸展开
    dsdpDrawGeoPolyline(DWH_GEO.COAST_4ST, coastP, KS2.gold, 7.0);
    var cPos = seikanInterpGeo(DWH_GEO.COAST_4ST, coastP);
    dwhOilNode(cPos.x, cPos.y, 1.05, false, t);

    ctx.save();
    aralHaloText("虾船停航 · 牡蛎床关闭 · 海滩旅游停摆（出处：Nixon et al. 2016 / NOAA 渔业禁区统计）", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(mapProject(DWH_GEO.MOBILE), 1120, 225, "2,113 公里海岸线", "渔业禁区超联邦水域三分之一 · 渔业旅游停摆", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "漏油计时", value: "第 63 天 / 87 天", sub: "2010.06.22 禁渔区峰值", progress01: 63 / 87, accent: KS2.crimson });
    dwhChrome();
  };

  // 镜11：100.49–110.69s · 推近看细节 · 约束可视化：水下1,500m无人只能遥控机器人（ROV）+ 高压外冲盖不住
  DRAW.deepwater_s2_rov_pressure = function (p, t) {
    ks2Bg(p);
    var bx = 350, by = 340, bw = 1200, bh = 440;
    var wellX = bx + 560, bedY = by + bh - 64;
    ctx.save();
    ctx.fillStyle = "rgba(11,25,44,0.88)";
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 8); ctx.fill();
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 2.6;
    ctx.strokeRect(bx, by, bw, bh);

    // 井口与高压外冲箭束
    ctx.fillStyle = "#334155"; ctx.strokeStyle = "#CBD5E1"; ctx.lineWidth = 2.4;
    ctx.fillRect(wellX - 34, bedY - 62, 68, 62); ctx.strokeRect(wellX - 34, bedY - 62, 68, 62);
    // 向上喷射的高压箭束（脉动）
    for (var i = -1; i <= 1; i++) {
      var ax = wellX + i * 24;
      var ph = (t * 1.1 + (i + 1) * 0.25) % 1;
      var y0 = bedY - 70, y1 = by + 85;
      ctx.strokeStyle = KS2.hudGold; ctx.lineWidth = 5;
      ctx.beginPath(); ctx.moveTo(ax, y0); ctx.lineTo(ax, y1); ctx.stroke();
      var py = lerp(y0, y1, ph);
      ctx.fillStyle = "#FEF3C7";
      ctx.beginPath(); ctx.moveTo(ax, py - 12); ctx.lineTo(ax - 8, py + 4); ctx.lineTo(ax + 8, py + 4); ctx.closePath(); ctx.fill();
    }

    // 左侧写实水下遥控机器人（ROV）与机械臂工程简图
    var rovX = bx + 225, rovY = by + 205;
    ctx.fillStyle = "#B45309"; ctx.strokeStyle = "#FDE68A"; ctx.lineWidth = 2.4;
    ctx.fillRect(rovX - 64, rovY - 36, 128, 72); ctx.strokeRect(rovX - 64, rovY - 36, 128, 72);
    ctx.fillStyle = "#0F172A"; ctx.fillRect(rovX - 42, rovY - 18, 84, 36);
    ctx.fillStyle = "#F8FAFC"; ctx.font = "900 18px Consolas,monospace"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText("ROV 机器人", rovX, rovY);
    // 脐带缆向上 + 机械臂伸向井口阀门
    ctx.strokeStyle = "#38BDF8"; ctx.lineWidth = 2.6; ctx.setLineDash([6, 4]);
    ctx.beginPath(); ctx.moveTo(rovX, rovY - 36); ctx.lineTo(rovX - 24, by + 18); ctx.stroke(); ctx.setLineDash([]);
    ctx.strokeStyle = "#E2E8F0"; ctx.lineWidth = 5;
    ctx.beginPath(); ctx.moveTo(rovX + 64, rovY + 6); ctx.lineTo(rovX + 165, rovY + 34); ctx.lineTo(wellX - 42, bedY - 38); ctx.stroke();

    // 右侧约束要点
    ctx.fillStyle = "#F8FAFC"; ctx.font = "900 22px " + FONT; ctx.textAlign = "left";
    ctx.fillText("为什么关不上？两大物理约束", bx + 700, by + 135);
    ctx.fillStyle = "#67E8F9"; ctx.font = "800 18px " + FONT;
    ctx.fillText("① 水深约 1,500 米：潜水员下不去", bx + 700, by + 190);
    ctx.fillText("    所有操作只能靠水下遥控机器人（ROV）", bx + 700, by + 224);
    ctx.fillStyle = KS2.hudGold;
    ctx.fillText("② 油气高压外冲：盖子扣不严、泥浆压不回", bx + 700, by + 276);
    ctx.restore();

    ks2Callout({ x: wellX, y: bedY - 62 }, 1110, 210, "人下不去 · 高压外冲", "全靠水下遥控机器人 · 高压油流顶回封堵", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "物理约束", value: "深水无人", sub: "ROV 遥控 + 高压外冲", progress01: 0.45, accent: KS2.cyan });
    dwhChrome();
  };

  // 镜12：110.69–118.94s · 正俯视特写 · 5月收集罩被天然气水合物堵死；月底顶部压井重泥浆被顶回（证据点5）
  DRAW.deepwater_s2_dome_topkill = function (p, t) {
    ks2Bg(p);
    var fail2 = p >= 0.50;
    var subP = easeOutCubic(fail2 ? seg(p, 0.50, 0.90) : seg(p, 0.06, 0.46));
    var bx = 350, by = 345, bw = 1200, bh = 435;
    ctx.save();
    ctx.fillStyle = "rgba(11,25,44,0.88)";
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 8); ctx.fill();
    ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 2.6;
    ctx.strokeRect(bx, by, bw, bh);

    // 左半：5月收集罩（水合物结晶堵死顶部出口）
    var lx = bx + 300, cy = by + 255;
    ctx.strokeStyle = !fail2 ? "#38BDF8" : "#64748B"; ctx.lineWidth = 3.2;
    ctx.beginPath();
    ctx.moveTo(lx - 90, cy + 75); ctx.lineTo(lx - 72, cy - 65); ctx.lineTo(lx + 72, cy - 65); ctx.lineTo(lx + 90, cy + 75);
    ctx.closePath(); ctx.stroke();
    // 罩内冰晶水合物块
    ctx.fillStyle = "rgba(125,211,252,0.72)";
    ctx.beginPath();
    ctx.moveTo(lx - 44, cy - 62); ctx.lineTo(lx + 44, cy - 62); ctx.lineTo(lx + 30, cy - 10); ctx.lineTo(lx - 32, cy - 12);
    ctx.closePath(); ctx.fill();
    ctx.fillStyle = "#F8FAFC"; ctx.font = "900 20px " + FONT; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText("5 月初：巨型收集罩", lx, by + 72);
    ctx.fillStyle = "#7DD3FC"; ctx.font = "800 17px " + FONT;
    ctx.fillText("天然气水合物结冰堵死出口", lx, cy - 36);
    ctx.fillStyle = "#FCA5A5"; ctx.fillText("× 失效撤除（5 月 6–8 日）", lx, by + bh - 34);

    // 右半：5月底顶部压井（Top Kill，重泥浆被油流顶回）
    var rx = bx + 880;
    ctx.fillStyle = "#334155"; ctx.strokeStyle = fail2 ? "#F87171" : "#64748B"; ctx.lineWidth = 2.6;
    ctx.fillRect(rx - 42, cy - 22, 84, 96); ctx.strokeRect(rx - 42, cy - 22, 84, 96);
    // 重泥浆下灌箭头 vs 金线油流上顶箭头
    ctx.strokeStyle = "#94A3B8"; ctx.lineWidth = 5;
    ctx.beginPath(); ctx.moveTo(rx - 82, cy - 72); ctx.lineTo(rx - 22, cy - 26); ctx.stroke();
    ctx.strokeStyle = KS2.hudGold; ctx.lineWidth = 7;
    ctx.beginPath(); ctx.moveTo(rx, cy + 74); ctx.lineTo(rx, cy - 95 * (fail2 ? subP : 0.6)); ctx.stroke();
    ctx.fillStyle = "#F8FAFC"; ctx.font = "900 20px " + FONT;
    ctx.fillText("5 月底：顶部压井（Top Kill）", rx, by + 72);
    ctx.fillStyle = KS2.hudGold; ctx.font = "800 17px " + FONT;
    ctx.fillText("猛灌重泥浆仍被高压油流顶回", rx, cy - 110);
    ctx.fillStyle = "#FCA5A5"; ctx.fillText("× 宣告失败（5 月 26–28 日）", rx, by + bh - 34);
    ctx.restore();

    ks2Callout({ x: fail2 ? rx : lx, y: by + 72 }, 1100, 210, "收集罩堵死 · 压井失败", "两次正面封堵受挫 · 原油绕开继续上涌", KS2.crimson, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "漏油计时", value: fail2 ? "第 39 天 / 87 天" : "第 18 天 / 87 天", sub: fail2 ? "5 月底顶部压井失败" : "5 月初收集罩堵死", progress01: fail2 ? 39 / 87 : 18 / 87, accent: KS2.crimson });
    dwhChrome();
  };

  // 镜13：118.94–127.12s · 沿路线平移跟随 · 6月临时收集帽接走一部分原油；两口救援井从5月初斜钻
  DRAW.deepwater_s2_relief_wells = function (p, t) {
    ks2Bg(p);
    var drillP = easeOutCubic(seg(p, 0.06, 0.88));
    var bx = 350, by = 340, bw = 1200, bh = 440;
    var wellX = bx + 600, seaY = by + 72, bedY = by + 180, botY = by + bh - 44;
    ctx.save();
    ctx.fillStyle = "rgba(11,25,44,0.88)";
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 8); ctx.fill();
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 2.6;
    ctx.strokeRect(bx, by, bw, bh);

    // 海平面与海床
    ctx.strokeStyle = "#38BDF8"; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(bx + 24, seaY); ctx.lineTo(bx + bw - 24, seaY); ctx.stroke();
    ctx.strokeStyle = "#94A3B8"; ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(bx + 24, bedY); ctx.lineTo(bx + bw - 24, bedY); ctx.stroke();

    // 失控主井筒
    ctx.strokeStyle = KS2.hudGold; ctx.lineWidth = 6;
    ctx.beginPath(); ctx.moveTo(wellX, botY); ctx.lineTo(wellX, bedY - 20); ctx.stroke();
    // 6月临时收集帽（LMRP Cap）接走一股金线送往海面油船
    ctx.strokeStyle = KS2.hudGold; ctx.lineWidth = 4.5;
    ctx.beginPath(); ctx.moveTo(wellX, bedY - 20); ctx.quadraticCurveTo(wellX + 80, seaY + 35, wellX + 210, seaY); ctx.stroke();
    ctx.fillStyle = KS2.hudGold; ctx.font = "800 17px " + FONT; ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.fillText("6 月临时收集帽 → 分走一部分原油", wellX + 220, seaY + 14);

    // 两口斜钻救援井（青线自海面向失控井底斜进，未钻通段青色虚线）
    var r1x = bx + 260, r2x = bx + 940;
    var cur1x = lerp(r1x, wellX - 18, drillP), cur1y = lerp(bedY, botY - 12, drillP);
    var cur2x = lerp(r2x, wellX + 24, drillP * 0.78), cur2y = lerp(bedY, botY - 38, drillP * 0.78);
    // 已钻青实线
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 5;
    ctx.beginPath(); ctx.moveTo(r1x, seaY); ctx.lineTo(r1x, bedY); ctx.lineTo(cur1x, cur1y); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(r2x, seaY); ctx.lineTo(r2x, bedY); ctx.lineTo(cur2x, cur2y); ctx.stroke();
    // 未钻通段青色虚线
    ctx.strokeStyle = "#67E8F9"; ctx.lineWidth = 3; ctx.setLineDash([7, 6]);
    ctx.beginPath(); ctx.moveTo(cur1x, cur1y); ctx.lineTo(wellX, botY - 6); ctx.stroke();
    ctx.beginPath(); ctx.moveTo(cur2x, cur2y); ctx.lineTo(wellX, botY - 6); ctx.stroke();
    ctx.setLineDash([]);

    ctx.fillStyle = "#67E8F9"; ctx.font = "900 19px " + FONT; ctx.textAlign = "center";
    ctx.fillText("救援井 #1（5 月 2 日开钻）", r1x, seaY - 22);
    ctx.fillText("救援井 #2（5 月 16 日开钻）", r2x, seaY - 22);
    ctx.fillStyle = "#CBD5E1"; ctx.font = "700 17px " + FONT;
    ctx.fillText("从数公里深地层斜钻精确截击失控井筒 · 需数月工期", bx + bw * 0.5, by + bh - 18);
    ctx.restore();
    dwhOilNode(cur1x, cur1y, 1.0, true, t);

    ks2Callout({ x: cur1x, y: cur1y }, 1110, 210, "救援井斜钻中", "临时收集帽分流原油 · 两口救援井向下斜钻", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "漏油计时", value: "第 55 天 / 87 天", sub: "6 月双线并行抢险", progress01: 55 / 87, accent: KS2.cyan });
    dwhChrome();
  };

  // 镜14：127.12–136.50s · 推近看细节 · 7月15日新封井装置扣紧阀门油停了，8月注水泥，9月19日正式封死（证据点6）
  DRAW.deepwater_s2_cap_jul15 = function (p, t) {
    ks2Bg(p);
    var closeP = easeOutCubic(seg(p, 0.12, 0.64));
    var bx = 360, by = 345, bw = 1180, bh = 435;
    var wellX = bx + 420, capY = by + 230;
    ctx.save();
    ctx.fillStyle = "rgba(11,25,44,0.88)";
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 8); ctx.fill();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.6;
    ctx.strokeRect(bx, by, bw, bh);

    // 新封井装置（Capping Stack）扣在井口，阀门随 closeP 旋转合紧，上方金线油柱收细至断
    ctx.fillStyle = "#334155"; ctx.strokeStyle = "#F8FAFC"; ctx.lineWidth = 2.6;
    ctx.fillRect(wellX - 58, capY - 68, 116, 136); ctx.strokeRect(wellX - 58, capY - 68, 116, 136);
    // 阀门转盘
    ctx.strokeStyle = closeP > 0.92 ? "#22C55E" : KS2.hudGold; ctx.lineWidth = 5;
    ctx.beginPath(); ctx.arc(wellX, capY, 28, 0, 7); ctx.stroke();
    var ang = lerp(0, Math.PI * 0.5, closeP);
    ctx.beginPath();
    ctx.moveTo(wellX - Math.cos(ang) * 26, capY - Math.sin(ang) * 26);
    ctx.lineTo(wellX + Math.cos(ang) * 26, capY + Math.sin(ang) * 26);
    ctx.stroke();

    // 上方喷油柱由粗收细至 0（油第一次停了！）
    var jetW = Math.max(0, (1 - closeP) * 14);
    if (jetW > 0.5) {
      ctx.strokeStyle = KS2.hudGold; ctx.lineWidth = jetW;
      ctx.beginPath(); ctx.moveTo(wellX, capY - 68); ctx.lineTo(wellX, by + 40); ctx.stroke();
    } else {
      ctx.fillStyle = "#4ADE80"; ctx.font = "900 22px " + FONT; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText("✓ 阀门锁紧 · 井口止喷", wellX, by + 95);
    }

    // 右侧三节点封井里程碑（时间线清晰递进）
    ctx.textAlign = "left";
    ctx.fillStyle = "#F8FAFC"; ctx.font = "900 22px " + FONT;
    ctx.fillText("7 月 15 日：新封井装置扣紧阀门", bx + 575, by + 135);
    ctx.fillStyle = "#4ADE80"; ctx.font = "800 18px " + FONT;
    ctx.fillText("喷油持续 87 天后首次停止", bx + 575, by + 170);
    ctx.fillStyle = p > 0.52 ? "#F8FAFC" : "#94A3B8"; ctx.font = "900 20px " + FONT;
    ctx.fillText("8 月：静态压井注入泥浆与水泥", bx + 575, by + 232);
    ctx.fillStyle = p > 0.72 ? KS2.hudGold : "#94A3B8"; ctx.font = "900 20px " + FONT;
    ctx.fillText("9 月 19 日：救援井注水泥 · 正式宣告封死", bx + 575, by + 292);
    ctx.restore();

    ks2Callout({ x: wellX, y: capY - 68 }, 1110, 210, "7 月 15 日 · 油停了", "8 月注水泥 · 9 月 19 日这口井正式封死", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "漏油计时", value: "第 87 天 / 87 天", sub: "2010.07.15 首次止喷", progress01: 1.0, accent: KS2.gold, locked: true });
    dwhChrome();
  };

  // 镜15：136.50–148.01s · 拉远交代 · 水泥封固缺陷是主因，BP主责，越洋钻探与哈里伯顿各有过失
  DRAW.deepwater_s2_cement_root = function (p, t) {
    ks2Bg(p);
    var pWell = mapProject(DWH_GEO.WELL);
    var prog = easeOutCubic(seg(p, 0.06, 0.80));
    // 三处责任链条直接连线推导（无白卡，深色工程链框）
    var bx = 360, by = 360, bw = 1180, bh = 400;
    ctx.save();
    ctx.fillStyle = "rgba(11,25,44,0.86)";
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 8); ctx.fill();
    ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 2.4;
    ctx.strokeRect(bx, by, bw, bh);

    var nodes = [
      { x: bx + 205, y: by + 185, title: "井底水泥封固缺陷", sub: "哈里伯顿 · 水泥浆配方与测试失守", col: "#EF4444" },
      { x: bx + 590, y: by + 185, title: "负压测试误判 + 省时省钱决策", sub: "BP（主要责任）· 叠加多重风险", col: KS2.hudGold },
      { x: bx + 975, y: by + 185, title: "平台监测与防喷器失效", sub: "越洋钻探 · 最后防线未封住", col: "#38BDF8" }
    ];
    // 连线推导
    ctx.strokeStyle = KS2.hudGold; ctx.lineWidth = 3.6;
    ctx.beginPath(); ctx.moveTo(nodes[0].x + 130, nodes[0].y); ctx.lineTo(lerp(nodes[0].x + 130, nodes[2].x - 130, prog), nodes[0].y); ctx.stroke();

    for (var i = 0; i < nodes.length; i++) {
      var nd = nodes[i];
      ctx.fillStyle = "#1E293B"; ctx.fillRect(nd.x - 155, nd.y - 68, 310, 136);
      ctx.strokeStyle = nd.col; ctx.lineWidth = 2.6; ctx.strokeRect(nd.x - 155, nd.y - 68, 310, 136);
      ctx.fillStyle = nd.col; ctx.fillRect(nd.x - 155, nd.y - 68, 310, 8);
      ctx.fillStyle = "#F8FAFC"; ctx.font = "900 19px " + FONT; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(nd.title, nd.x, nd.y - 12);
      ctx.fillStyle = "#CBD5E1"; ctx.font = "700 16px " + FONT;
      ctx.fillText(nd.sub, nd.x, nd.y + 30);
    }
    ctx.fillStyle = "#CBD5E1"; ctx.font = "700 17px " + FONT; ctx.textAlign = "center";
    ctx.fillText("出处：2011 年 9 月美国政府联合调查报告 / 国家总统委员会报告", bx + bw * 0.5, by + bh - 34);
    ctx.restore();

    ks2Callout({ x: nodes[0].x, y: nodes[0].y - 68 }, 1110, 215, "水泥缺陷是主因", "BP 负主要责任 · 越洋钻探与哈里伯顿各有过失", KS2.crimson, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "调查结论", value: "三方叠险", sub: "省钱省时决定叠高风险", progress01: 1.0, accent: KS2.crimson, locked: true });
    dwhChrome();
  };

  // 镜16：148.01–159.44s · 沿路线平移跟随 · 账单落锤：和解208亿美元，清理赔偿罚款总成本计提超540亿美元
  DRAW.deepwater_s2_bill_208b = function (p, t) {
    ks2Bg(p);
    var traceP = easeOutCubic(seg(p, 0.05, 0.80));
    dsdpDrawGeoPolyline(DWH_GEO.DRIFT_DELTA, 1.0, KS2.gold, 5.4);
    dsdpDrawGeoPolyline(DWH_GEO.DRIFT_AL, traceP, KS2.gold, 5.4);
    dsdpDrawGeoPolyline(DWH_GEO.COAST_4ST, traceP, KS2.gold, 6.4);
    var cur = seikanInterpGeo(DWH_GEO.COAST_4ST, traceP);
    dwhOilNode(cur.x, cur.y, 1.05, false, t);

    // 顶部居中无卡账单落锤
    var ba = ease(seg(p, 0.08, 0.24));
    if (ba > 0.02) {
      ctx.save(); ctx.globalAlpha = ba;
      var billStr = "政府及各州和解 208 亿美元 · 总成本计提超 540 亿美元";
      ctx.font = "900 35px " + FONT;
      var lw = Math.round(ctx.measureText(billStr).width * 0.78);
      aralHaloText(billStr, W / 2, 108, "900 35px " + FONT, KS2.ink, "center", "middle", 8.5, "rgba(252,249,242,0.95)");
      ctx.fillStyle = KS2.lineHalo; ctx.fillRect(Math.round((W - lw) / 2) - 2, 134, lw + 4, 6.5);
      ctx.fillStyle = KS2.gold; ctx.fillRect(Math.round((W - lw) / 2), 135.5, lw, 3.5);
      ctx.restore();
    }
    ctx.save();
    aralHaloText("出处：2016 年 4 月法院批准 NOAA 和解协议 · BP 2016Q2 税前总成本财报计提", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(mapProject(DWH_GEO.MOBILE), 1120, 260, "美国史上最大单体和解", "BP 与政府及沿岸各州达成环境赔偿协议", KS2.gold, ease(seg(p, 0.06, 0.22)));
    ks2DepthHud({ label: "账单落锤", value: "巨额赔偿", sub: "清理 · 赔偿 · 罚款落锤", progress01: 1.0, accent: KS2.gold, locked: true });
    dwhChrome();
  };

  // 镜17：159.44–168.39s · 拉远交代 · 全程闭环前半：一股原油从5,600米井底走到2,113公里海岸
  DRAW.deepwater_s2_full_trace = function (p, t) {
    ks2Bg(p);
    var pWell = mapProject(DWH_GEO.WELL);
    dsdpDrawGeoPolyline(DWH_GEO.DRIFT_DELTA, 1.0, KS2.gold, 5.2);
    dsdpDrawGeoPolyline(DWH_GEO.DRIFT_MS,    1.0, KS2.gold, 4.6);
    dsdpDrawGeoPolyline(DWH_GEO.DRIFT_AL,    1.0, KS2.gold, 4.6);
    dsdpDrawGeoPolyline(DWH_GEO.DRIFT_FL,    1.0, KS2.gold, 4.6);
    dsdpDrawGeoPolyline(DWH_GEO.COAST_4ST,   1.0, KS2.gold, 6.8);

    // 井口向下青线井筒与海面金线同框
    ctx.save();
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 7.5;
    ctx.beginPath(); ctx.moveTo(pWell.x, pWell.y); ctx.lineTo(pWell.x, pWell.y + 115); ctx.stroke();
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 4.2; ctx.setLineDash([7, 5]);
    ctx.beginPath(); ctx.moveTo(pWell.x, pWell.y); ctx.lineTo(pWell.x, pWell.y + 115); ctx.stroke(); ctx.setLineDash([]);
    aralHaloText("青线：井底约 5,600 米", pWell.x + 18, pWell.y + 106, "900 19px " + FONT, KS2.cyanHi, "left", "middle", 6.8, KS2.halo);
    ctx.restore();
    dwhOilNode(pWell.x, pWell.y, 1.08, false, t);

    ks2Callout(mapProject(DWH_GEO.DELTA), 1100, 230, "井底 → 2,113 公里海岸", "一股原油走过 87 天 · 账单 208 亿美元起步", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "原油全程", value: "全线闭环", sub: "青线井筒 + 金线四州海岸", progress01: 1.0, accent: KS2.gold, locked: true });
    dwhChrome();
  };

  // 镜18（探针6）：168.39–177.01s · 正俯视特写 · 闭环站队帧：严查水泥防喷器 / 少钻深海多付油价
  DRAW.deepwater_s2_closing_loop = function (p, t) {
    ks2Bg(p);
    var pWell = mapProject(DWH_GEO.WELL);
    var pDelta = mapProject(DWH_GEO.DELTA);
    var pFl = mapProject(DWH_GEO.PENSACOLA);
    dsdpDrawGeoPolyline(DWH_GEO.DRIFT_DELTA, 1.0, KS2.gold, 5.2);
    dsdpDrawGeoPolyline(DWH_GEO.DRIFT_AL,    1.0, KS2.gold, 4.6);
    dsdpDrawGeoPolyline(DWH_GEO.DRIFT_FL,    1.0, KS2.gold, 4.6);
    dsdpDrawGeoPolyline(DWH_GEO.COAST_4ST,   1.0, KS2.gold, 6.6);
    ctx.save();
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 4.2; ctx.setLineDash([7, 5]);
    ctx.beginPath(); ctx.moveTo(pWell.x, pWell.y); ctx.lineTo(pWell.x, pWell.y + 95); ctx.stroke(); ctx.setLineDash([]);
    ctx.restore();
    dwhOilNode(pWell.x, pWell.y, 1.05, false, t);

    // 顶部居中无卡终局问句
    var qa = ease(seg(p, 0.03, 0.16));
    if (qa > 0.02) {
      ctx.save(); ctx.globalAlpha = qa;
      var qStr = "如果是你批这口井 · 先砸钱严查防线，还是少钻深海多付油价？";
      ctx.font = "900 32px " + FONT;
      var lw = Math.round(ctx.measureText(qStr).width * 0.78);
      aralHaloText(qStr, W / 2 + 40, 104, "900 32px " + FONT, KS2.ink, "center", "middle", 8.5, "rgba(252,249,242,0.95)");
      ctx.fillStyle = KS2.lineHalo; ctx.fillRect(Math.round((W - lw) / 2) + 38, 130, lw + 4, 6.5);
      ctx.fillStyle = KS2.gold; ctx.fillRect(Math.round((W - lw) / 2) + 40, 131.5, lw, 3.5);
      ctx.restore();
    }

    // 左右中立站队锚定（无白卡/OPTION卡，引线零交叉）
    var stA = ease(seg(p, 0.06, 0.22));
    ks2Callout(pDelta, 140, 520, "严查水泥和防喷器", "砸钱加严多重防线 · 继续开发深海油气", KS2.gold, stA);
    ks2Callout(pFl, 1300, 520, "少钻深海多付油价", "把高风险深水区留在海底 · 承担更高油价", KS2.cyan, stA);

    ks2DepthHud({ label: "深水闭环", value: "深水抉择", sub: "马孔多探井 · 墨西哥湾四州", progress01: 1.0, accent: KS2.gold, locked: true });
    dwhChrome();
  };

  // ============================================================================
  // S02E12 《布伦特斯帕 Brent Spar》第二季新规则模块（统一引擎一处实现 · 2026-12-27）
  // 跟随主角：布伦特斯帕储油浮筒本身（高147米，北海布伦特油田→向大西洋拖行→6月20日掉头→挪威峡湾→斯塔万格码头）
  // 状态色线：金线=已证实实际拖行路线；青线=原定深海沉海路线/水下沉没段（未走完）
  // 进度指示：拖行进度常驻左上角 HUD（y=72）只出现一次，与浮筒主角分离
  // 双口径铁律：残油争议并列标注 绿色和平宣称 >5,500 吨 vs 壳牌估算约 50 吨，再给 DNV 独立审计 75–100 吨，中立不站队
  // ============================================================================
  var BRENT_GEO = {
    SPAR:        [ 1.733, 61.033], // 布伦特斯帕原位（61°02'N, 1°44'E）
    BRENT_A:     [ 1.705, 61.055], // 布伦特 A 平台（相距约 2 公里）
    SHETLAND:    [-1.280, 60.450], // 设得兰萨洛姆沃管道终端（Sullom Voe）
    NORTH_FENI:  [-9.500, 58.350], // 北费尼海脊沉海点（苏格兰以西约250公里，水深约2,500米）
    TURN_PT:     [-4.800, 59.850], // 6月20日拖行中途掉头点（未走到沉海点）
    ERFJORD:     [ 6.180, 59.350], // 挪威埃尔峡湾（Erfjord 临时停泊）
    MEKJARVIK:   [ 5.610, 59.020], // 挪威斯塔万格附近梅克亚维克渡轮码头（Mekjarvik）
    UK_SHORE:    [-2.094, 57.150], // 苏格兰阿伯丁（上岸拆解参照）
    LONDON:      [-0.128, 51.507], // 伦敦
    BONN:        [ 7.098, 50.737], // 德国波恩/莱茵区
    HAMBURG:     [ 9.993, 53.551], // 德国汉堡（加油站抵制中心之一）
    PIPE_SHET:   [[1.733, 61.033], [0.650, 60.820], [-0.350, 60.620], [-1.280, 60.450]],
    OPT_SHORE:   [[1.733, 61.033], [0.550, 59.650], [-0.850, 58.350], [-2.094, 57.150]],
    PLAN_DUMP:   [[1.733, 61.033], [-0.800, 60.550], [-3.200, 60.100], [-4.800, 59.850], [-7.200, 59.100], [-9.500, 58.350]],
    TOW_WEST:    [[1.733, 61.033], [-0.800, 60.550], [-3.200, 60.100], [-4.800, 59.850]],
    DUMP_REMAIN: [[-4.800, 59.850], [-7.200, 59.100], [-9.500, 58.350]],
    TOW_UTURN:   [[-4.800, 59.850], [-2.200, 59.600], [ 1.200, 59.450], [ 4.100, 59.400], [ 6.180, 59.350]],
    TOW_QUAY:    [[ 6.180, 59.350], [ 5.880, 59.180], [ 5.610, 59.020]],
    PRESSURE_DE: [[ 1.733, 61.033], [ 3.800, 58.400], [ 6.200, 55.600], [ 8.800, 53.200], [ 7.098, 50.737]]
  };

  function brentChrome() {
    ctx.save();
    aralHaloText("超级工程 · 布伦特斯帕", 72, 24, "900 20px " + FONT, KS2.ink, "left", "middle", 6.5, KS2.halo);
    aralHaloText("61.033°N, 1.733°E · BRENT SPAR", W - 72, 24, "800 18px Consolas,monospace", KS2.goldText, "right", "middle", 6.5, KS2.halo);
    ctx.restore();
  }

  // 主角写实小模型：布伦特斯帕储油浮筒（红上领+黄下筒+顶部直升机坪+系泊塔，支持立面大剖面或地图追踪态）
  function brentBuoyModel(cx, cy, sc, opts) {
    opts = opts || {};
    var s = sc || 1;
    ctx.save();
    ctx.translate(cx, cy);
    if (opts.pulse) {
      var ph = ((opts.t || 0) * 0.85) % 1;
      ctx.globalAlpha = (1 - ph) * 0.72;
      ctx.strokeStyle = opts.cyan ? KS2.cyan : KS2.gold; ctx.lineWidth = 2.6;
      ctx.beginPath(); ctx.arc(0, 0, (24 + ph * 34) * s, 0, 7); ctx.stroke();
      ctx.globalAlpha = 1;
    }
    if (opts.profile) {
      // 高比例工程立面模型（总高 147m：水上约 38m + 水下约 109m，直径 29m）
      var bw = 54 * s, bh = 240 * s, wl = -bh * 0.26;
      // 水下储油大圆筒（黄褐钢铁筒体）
      ctx.fillStyle = "#CA8A04"; ctx.strokeStyle = "#FCF9F2"; ctx.lineWidth = 2.4;
      ctx.fillRect(-bw * 0.5, wl, bw, bh * 0.74);
      ctx.strokeRect(-bw * 0.5, wl, bw, bh * 0.74);
      // 吃水线上红壳上部结构 + 顶部直升机坪与吊臂
      ctx.fillStyle = "#B91C1C";
      ctx.fillRect(-bw * 0.44, wl - bh * 0.18, bw * 0.88, bh * 0.18);
      ctx.strokeRect(-bw * 0.44, wl - bh * 0.18, bw * 0.88, bh * 0.18);
      // 顶部圆盘直升机坪
      ctx.fillStyle = "#334155";
      ctx.fillRect(-bw * 0.62, wl - bh * 0.24, bw * 1.24, bh * 0.06);
      ctx.strokeRect(-bw * 0.62, wl - bh * 0.24, bw * 1.24, bh * 0.06);
      // 细吊机塔架
      ctx.strokeStyle = "#F8FAFC"; ctx.lineWidth = 2.2;
      ctx.beginPath(); ctx.moveTo(0, wl - bh * 0.24); ctx.lineTo(0, wl - bh * 0.34); ctx.lineTo(26 * s, wl - bh * 0.40); ctx.stroke();
      // 水线标识
      ctx.strokeStyle = "#38BDF8"; ctx.lineWidth = 2.8; ctx.setLineDash([8, 5]);
      ctx.beginPath(); ctx.moveTo(-bw * 1.6, wl); ctx.lineTo(bw * 1.6, wl); ctx.stroke(); ctx.setLineDash([]);
    } else {
      // 地图追踪俯视/等轴写实浮筒圆标（暖白描边底圈 + 红圈黄芯 + 直升机坪 H 细刻）
      ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(0, 0, 17 * s, 0, 7); ctx.fill();
      ctx.fillStyle = "#B91C1C"; ctx.beginPath(); ctx.arc(0, 0, 13.5 * s, 0, 7); ctx.fill();
      ctx.fillStyle = "#EAB308"; ctx.beginPath(); ctx.arc(0, 0, 9.2 * s, 0, 7); ctx.fill();
      ctx.fillStyle = "#1E293B"; ctx.beginPath(); ctx.arc(0, 0, 5.2 * s, 0, 7); ctx.fill();
    }
    ctx.restore();
  }

  // 镜1（探针1）：0.00–7.63s · 正俯视特写 · 异常物开场：147米浮筒占满横屏主视野，青线向西预演沉海路线
  DRAW.brent_s2_hook = function (p, t) {
    ks2Bg(p);
    var pSpar = mapProject(BRENT_GEO.SPAR);
    var preP = easeOutCubic(seg(p, 0.10, 0.85));
    // 青线自浮筒向西预演原定大西洋沉海方向
    dsdpDrawGeoPolyline(BRENT_GEO.PLAN_DUMP.slice(0, 3), preP, KS2.cyan, 5.6, [10, 7]);

    // 写实 147 米浮筒立面剖面框（深海工程板，横跨主视野）
    var bx = 370, by = 335, bw = 1140, bh = 440;
    ctx.save();
    ctx.fillStyle = "rgba(11,25,44,0.84)";
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 8); ctx.fill();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.4;
    ctx.strokeRect(bx, by, bw, bh);
    // 147米标尺线
    var mx = bx + 340, my = by + 232;
    brentBuoyModel(mx, my, 1.22, { profile: true });
    ctx.strokeStyle = KS2.hudGold; ctx.lineWidth = 2.2;
    ctx.beginPath();
    ctx.moveTo(mx - 120, my - 110); ctx.lineTo(mx - 120, my + 148);
    ctx.moveTo(mx - 130, my - 110); ctx.lineTo(mx - 110, my - 110);
    ctx.moveTo(mx - 130, my + 148); ctx.lineTo(mx - 110, my + 148);
    ctx.stroke();
    ctx.fillStyle = KS2.hudGold; ctx.font = "900 22px " + FONT; ctx.textAlign = "right"; ctx.textBaseline = "middle";
    ctx.fillText("≈ 40 层楼高", mx - 138, my + 18);

    ctx.fillStyle = "#F8FAFC"; ctx.font = "900 24px " + FONT; ctx.textAlign = "left";
    ctx.fillText("布伦特斯帕储油浮筒（北海）", bx + 510, by + 135);
    ctx.fillStyle = "#CBD5E1"; ctx.font = "800 18px " + FONT;
    ctx.fillText("• 直径 29 米 · 排水量约 66,000 吨", bx + 510, by + 188);
    ctx.fillText("• 巨型钢铁筒体大半没于水下直立漂浮", bx + 510, by + 228);
    ctx.fillStyle = "#67E8F9";
    ctx.fillText("• 原计划：拖进大西洋深处炸沉（青线）", bx + 510, by + 272);
    ctx.restore();

    ks2Callout({ x: mx, y: my - 80 }, 1090, 210, "147 米的浮筒，为什么没沉下去？", "本该被拖进大西洋深处炸沉 · 却半路掉了头", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "拖行进度", value: "布伦特油田", sub: "主角：北海储油浮筒", progress01: 0.05, accent: KS2.gold });
    brentChrome();
  };

  // 镜2：7.63–11.35s · 拉远交代 · 最后拦下它的，是欧洲加油站排队的司机
  DRAW.brent_s2_drivers_stop = function (p, t) {
    ks2Bg(p);
    var pSpar = mapProject(BRENT_GEO.SPAR);
    var pHam  = mapProject(BRENT_GEO.HAMBURG);
    var prog = easeOutCubic(seg(p, 0.06, 0.85));
    dsdpDrawGeoPolyline(BRENT_GEO.PRESSURE_DE, prog, KS2.gold, 5.8);
    brentBuoyModel(pSpar.x, pSpar.y, 1.05, { pulse: true, t: t });

    ctx.save();
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pHam.x, pHam.y, 10, 0, 7); ctx.fill();
    ctx.fillStyle = KS2.crimson; ctx.beginPath(); ctx.arc(pHam.x, pHam.y, 6, 0, 7); ctx.fill();
    aralHaloText("欧洲大陆加油站", pHam.x + 18, pHam.y, "900 22px " + FONT, KS2.crimsonText, "left", "middle", 7.0, KS2.halo);
    ctx.restore();

    ks2Callout(pHam, 1090, 225, "拦下它的，是加油站的司机", "北海一座退役浮筒 · 结局却在欧洲公路旁改写", KS2.gold, ease(seg(p, 0.05, 0.22)));
    ks2DepthHud({ label: "拖行进度", value: "悬念锚点", sub: "北海油田 ↔ 欧洲大陆", progress01: 0.08, accent: KS2.gold });
    brentChrome();
  };

  // 镜3：11.35–22.05s · 推近看细节 · 1976建成，储油浮筒能装30万桶，离布伦特A平台2公里（证据点1）
  DRAW.brent_s2_buoy_1976 = function (p, t) {
    ks2Bg(p);
    var pSpar = mapProject(BRENT_GEO.SPAR);
    var pA    = mapProject(BRENT_GEO.BRENT_A);
    var linkP = easeOutCubic(seg(p, 0.12, 0.78));

    // 布伦特斯帕与布伦特 A 平台 2 公里短连线放大展示
    var ax = pSpar.x - 135, ay = pSpar.y - 68;
    ctx.save();
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 7.5;
    ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(lerp(ax, pSpar.x, linkP), lerp(ay, pSpar.y, linkP)); ctx.stroke();
    ctx.strokeStyle = KS2.gold; ctx.lineWidth = 4.2;
    ctx.beginPath(); ctx.moveTo(ax, ay); ctx.lineTo(lerp(ax, pSpar.x, linkP), lerp(ay, pSpar.y, linkP)); ctx.stroke();
    // 布伦特 A 平台小标
    ctx.fillStyle = "#1E293B"; ctx.strokeStyle = "#FCF9F2"; ctx.lineWidth = 2.4;
    ctx.fillRect(ax - 16, ay - 16, 32, 32); ctx.strokeRect(ax - 16, ay - 16, 32, 32);
    aralHaloText("布伦特 A 平台", ax - 24, ay, "900 21px " + FONT, KS2.ink, "right", "middle", 7.0, KS2.halo);
    aralHaloText("距离仅 2 公里", (ax + pSpar.x) * 0.5 + 10, (ay + pSpar.y) * 0.5 - 24, "900 20px " + FONT, KS2.goldText, "left", "middle", 6.8, KS2.halo);
    aralHaloText("坐标 61.03°N, 1.73°E · 1976 年建成 · 壳牌英国运营", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();
    brentBuoyModel(pSpar.x, pSpar.y, 1.30, { pulse: true, t: t });

    ks2Callout(pSpar, 1100, 225, "布伦特斯帕 · 30 万桶", "海上储油浮筒 · 紧邻布伦特 A 平台", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "拖行进度", value: "建成投用", sub: "布伦特油田储油装船", progress01: 0.14, accent: KS2.gold });
    brentChrome();
  };

  // 镜4：22.05–32.64s · 拉远交代 · 管道通设得兰后闲置，1991年退役，这么大钢铁往哪儿放？
  DRAW.brent_s2_retire_1991 = function (p, t) {
    ks2Bg(p);
    var pipeP = easeOutCubic(seg(p, 0.06, 0.78));
    dsdpDrawGeoPolyline(BRENT_GEO.PIPE_SHET, pipeP, KS2.cyan, 6.2);
    var pSpar = mapProject(BRENT_GEO.SPAR);
    var pShet = mapProject(BRENT_GEO.SHETLAND);

    ctx.save();
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pShet.x, pShet.y, 10, 0, 7); ctx.fill();
    ctx.fillStyle = KS2.cyan; ctx.beginPath(); ctx.arc(pShet.x, pShet.y, 6, 0, 7); ctx.fill();
    aralHaloText("设得兰（萨洛姆沃管道终端）", pShet.x - 18, pShet.y + 32, "900 20px " + FONT, KS2.cyanHi, "center", "middle", 6.8, KS2.halo);
    aralHaloText("海底输油管道直通陆地 → 储油浮筒闲置退役（1991 年）", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();
    brentBuoyModel(pSpar.x, pSpar.y, 1.15, { pulse: false, t: t });

    ks2Callout(pSpar, 1100, 225, "1991 · 退役，往哪儿放？", "管道通往设得兰后浮筒闲置 · 巨型钢铁面临处置", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "拖行进度", value: "1991 退役", sub: "布伦特油田原地闲置", progress01: 0.20, accent: KS2.gold });
    brentChrome();
  };

  // 镜5（探针2）：32.64–43.08s · 沿路线平移跟随 · 状态对比：陆上拆解约4,100万英镑 vs 深海炸沉约1,700万–2,000万英镑
  DRAW.brent_s2_two_options = function (p, t) {
    ks2Bg(p);
    var p1 = easeOutCubic(seg(p, 0.08, 0.56));
    var p2 = easeOutCubic(seg(p, 0.42, 0.90));
    dsdpDrawGeoPolyline(BRENT_GEO.OPT_SHORE, p1, KS2.gold, 5.8);
    dsdpDrawGeoPolyline(BRENT_GEO.PLAN_DUMP.slice(0, 4), p2, KS2.cyan, 5.8, [10, 7]);
    var pSpar = mapProject(BRENT_GEO.SPAR);
    var pShore = mapProject(BRENT_GEO.UK_SHORE);
    var pWest = mapProject(BRENT_GEO.PLAN_DUMP[3]);
    brentBuoyModel(pSpar.x, pSpar.y, 1.10, { pulse: true, t: t });

    ctx.save();
    if (p1 > 0.45) {
      aralHaloText("方案一：拖上岸拆解", pShore.x + 18, pShore.y - 16, "900 22px " + FONT, KS2.goldText, "left", "middle", 7.0, KS2.halo);
      aralHaloText("估算约 4,100 万英镑", pShore.x + 18, pShore.y + 18, "900 26px Consolas,monospace", KS2.ink, "left", "middle", 7.2, KS2.halo);
    }
    if (p2 > 0.45) {
      aralHaloText("方案二：拖到深海炸沉", pWest.x, pWest.y - 44, "900 22px " + FONT, KS2.cyanHi, "center", "middle", 7.0, KS2.halo);
      aralHaloText("约 1,700 万–2,000 万英镑", pWest.x, pWest.y - 10, "900 25px Consolas,monospace", KS2.ink, "center", "middle", 7.2, KS2.halo);
    }
    aralHaloText("出处：壳牌官方档案 / 英国政府 BPEO 评估口径（估算价差超过一倍）", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pSpar, 1100, 225, "两个选项摆在桌上", "拖上岸拆解 vs 拖到深海炸沉 · 价差超一倍", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "方案对比", value: "成本分叉", sub: "陆上拆解 vs 深海沉海", progress01: 0.26, accent: KS2.gold });
    brentChrome();
  };

  // 镜6：43.08–55.07s · 沿路线平移跟随 · 壳牌选沉海：苏格兰以西约250公里北费尼海脊，水深约2,500米（证据点2）
  DRAW.brent_s2_north_feni = function (p, t) {
    ks2Bg(p);
    var planP = easeOutCubic(seg(p, 0.06, 0.78));
    var sinkP = easeOutCubic(seg(p, 0.56, 0.92));
    dsdpDrawGeoPolyline(BRENT_GEO.PLAN_DUMP, planP, KS2.cyan, 6.0, [10, 7]);
    var pFeni = mapProject(BRENT_GEO.NORTH_FENI);
    var pSpar = mapProject(BRENT_GEO.SPAR);
    brentBuoyModel(pSpar.x, pSpar.y, 0.95, { t: t });

    ctx.save();
    if (planP > 0.75) {
      // 沉海点靶圈 + 水下 2,500m 垂直下沉剖面青线
      ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 3.0;
      ctx.beginPath(); ctx.arc(pFeni.x, pFeni.y, 24, 0, 7); ctx.stroke();
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 7;
      ctx.beginPath(); ctx.moveTo(pFeni.x, pFeni.y); ctx.lineTo(pFeni.x, pFeni.y + 150 * sinkP); ctx.stroke();
      ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 4; ctx.setLineDash([7, 5]);
      ctx.beginPath(); ctx.moveTo(pFeni.x, pFeni.y); ctx.lineTo(pFeni.x, pFeni.y + 150 * sinkP); ctx.stroke(); ctx.setLineDash([]);
      aralHaloText("北费尼海脊（North Feni Ridge）", pFeni.x + 28, pFeni.y - 14, "900 20px " + FONT, KS2.cyanHi, "left", "middle", 6.8, KS2.halo);
      aralHaloText("苏格兰以西约 250 公里 · 水深约 2,500 米", pFeni.x + 28, pFeni.y + 22, "900 19px " + FONT, KS2.ink, "left", "middle", 6.8, KS2.halo);
      if (sinkP > 0.5) {
        aralHaloText("计划炸开筒体沉底 ↓", pFeni.x + 20, pFeni.y + 135 * sinkP, "900 19px " + FONT, KS2.cyanHi, "left", "middle", 6.5, KS2.halo);
      }
    }
    ctx.restore();

    ks2Callout(pFeni, 1100, 225, "壳牌选定北费尼海脊", "原定青线沉海方案 · 炸开筒体沉入深海", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "原定方案", value: "大西洋深海", sub: "北费尼海脊沉海点", progress01: 0.32, accent: KS2.cyan });
    brentChrome();
  };

  // 镜7：55.07–63.88s · 推近看细节 · 壳牌理由更安全污染有限，英国政府1994年12月批准方案
  DRAW.brent_s2_uk_approve = function (p, t) {
    ks2Bg(p);
    dsdpDrawGeoPolyline(BRENT_GEO.PLAN_DUMP, 1.0, KS2.cyan, 5.4, [10, 7]);
    var pFeni = mapProject(BRENT_GEO.NORTH_FENI);
    var stampA = ease(seg(p, 0.20, 0.52));

    // 深色公文批文框（无白卡，呈现合法性一侧约束）
    var dx = 112, dy = 365, dw = 500, dh = 290;
    ctx.save(); ctx.globalAlpha = ease(seg(p, 0.04, 0.16));
    ctx.fillStyle = "rgba(15,23,42,0.92)";
    ctx.fillRect(dx, dy, dw, dh);
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 2.6;
    ctx.strokeRect(dx, dy, dw, dh);
    ctx.fillStyle = KS2.cyan; ctx.fillRect(dx, dy, dw, 8);
    ctx.fillStyle = "#67E8F9"; ctx.font = "800 16px Consolas,monospace"; ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.fillText("UK GOV · DECOMMISSIONING PERMIT", dx + 22, dy + 36);
    ctx.fillStyle = "#F8FAFC"; ctx.font = "900 23px " + FONT;
    ctx.fillText("英国政府正式签发弃置许可", dx + 22, dy + 84);
    ctx.fillStyle = "#CBD5E1"; ctx.font = "700 18px " + FONT;
    ctx.fillText("• 壳牌评估：深海沉海对拆解工人更安全", dx + 22, dy + 140);
    ctx.fillText("• 评估认为深海局部污染范围有限", dx + 22, dy + 178);
    ctx.fillText("• 合法获批北费尼海脊深海弃置方案", dx + 22, dy + 216);
    if (stampA > 0.05) {
      ctx.globalAlpha = stampA;
      ctx.strokeStyle = "#4ADE80"; ctx.lineWidth = 3.2;
      ctx.strokeRect(dx + 320, dy + 226, 152, 42);
      ctx.fillStyle = "#4ADE80"; ctx.font = "900 19px Consolas,monospace"; ctx.textAlign = "center";
      ctx.fillText("APPROVED", dx + 396, dy + 247);
    }
    ctx.restore();

    ks2Callout(pFeni, 1100, 225, "1994 年 12 月 · 政府批准", "程序合法已获许可 · 阻力却才刚刚开始", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "审批节点", value: "获批许可", sub: "英国政府批准沉海方案", progress01: 0.38, accent: KS2.cyan });
    brentChrome();
  };

  // 镜8（探针3）：63.88–74.07s · 正俯视特写 · 真实影像一插：1995年4月30日绿色和平登筒占据实拍（CC BY-SA 4.0，证据点3）
  DRAW.brent_s2_occupy_1995 = function (p, t) {
    ks2Bg(p);
    var pSpar = mapProject(BRENT_GEO.SPAR);
    var imgA = ease(seg(p, 0.04, 0.16));

    // 1995 占据布伦特斯帕真实档案实拍（Greenpeace / Harald Zindler · CC BY-SA 4.0）
    if (imgA > 0.02 && BRENT_OCC_IMG) {
      var px = 112, py = 340, pw = 540, ph = Math.round(pw * (BRENT_OCC_IMG.height / BRENT_OCC_IMG.width));
      ctx.save(); ctx.globalAlpha = imgA;
      ctx.fillStyle = "rgba(11,25,44,0.94)";
      ctx.fillRect(px - 6, py - 6, pw + 12, ph + 44);
      ctx.drawImage(BRENT_OCC_IMG, px, py, pw, ph);
      ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.6;
      ctx.strokeRect(px - 6, py - 6, pw + 12, ph + 44);
      ctx.font = "700 15px " + FONT; ctx.fillStyle = "#F8FAFC";
      ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.fillText("1995 实拍：登筒占据现场（Greenpeace / H. Zindler · CC BY-SA 4.0）", px + 4, py + ph + 19);
      ctx.restore();
    }

    ctx.save();
    aralHaloText("消息迅速传遍欧洲 · 引发跨国环保抗议浪潮", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();
    brentBuoyModel(pSpar.x, pSpar.y, 1.25, { pulse: true, t: t });

    ks2Callout(pSpar, 1080, 225, "1995 年 4 月 30 日 · 登筒占据", "绿色和平前后 25 人参与 · 占据三周多", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "舆论爆发", value: "登筒占据", sub: "海上僵持持续三周多", progress01: 0.44, accent: KS2.gold });
    brentChrome();
  };

  // 镜9：74.07–82.80s · 拉远交代 · 大海不是垃圾桶，北海其他退役设施点位逐个亮起，反对开先例
  DRAW.brent_s2_not_dustbin = function (p, t) {
    ks2Bg(p);
    var pSpar = mapProject(BRENT_GEO.SPAR);
    var prog = easeOutCubic(seg(p, 0.08, 0.86));
    // 北海其余代表性油气设施群点位逐个微亮，示意先例连锁效应
    var rigs = [
      [1.73, 61.03], [1.90, 61.25], [1.55, 60.85], [1.45, 60.55],
      [0.95, 59.95], [1.35, 59.55], [0.25, 58.47], [1.80, 58.30],
      [1.15, 57.75], [2.25, 57.15], [3.20, 56.55], [2.45, 59.20]
    ];
    ctx.save();
    for (var i = 0; i < rigs.length; i++) {
      var at = i / rigs.length;
      if (prog < at) continue;
      var pt = mapProject(rigs[i]);
      var a = ease(seg(prog, at, at + 0.14));
      ctx.globalAlpha = a;
      ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 2.4; ctx.setLineDash([6, 5]);
      ctx.beginPath(); ctx.moveTo(pSpar.x, pSpar.y); ctx.lineTo(pt.x, pt.y); ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pt.x, pt.y, 7.5, 0, 7); ctx.fill();
      ctx.fillStyle = KS2.crimson; ctx.beginPath(); ctx.arc(pt.x, pt.y, 4.5, 0, 7); ctx.fill();
    }
    aralHaloText("反对核心：一旦布伦特斯帕开了沉海先例，北海数百座退役设施都会效仿", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();
    brentBuoyModel(pSpar.x, pSpar.y, 1.15, { pulse: true, t: t });

    ks2Callout(pSpar, 1110, 225, "大海不是垃圾桶", "反对的不只是这一座 · 而是怕开沉海先例", KS2.crimson, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "争议核心", value: "拒绝先例", sub: "北海其余退役设施连锁", progress01: 0.50, accent: KS2.crimson });
    brentChrome();
  };

  // 镜10：82.80–90.98s · 沿路线平移跟随 · 5月9日德国政府正式抗议，科尔总理在G7峰会向梅杰首相施压（证据点4）
  DRAW.brent_s2_germany_g7 = function (p, t) {
    ks2Bg(p);
    var prog = easeOutCubic(seg(p, 0.06, 0.85));
    dsdpDrawGeoPolyline(BRENT_GEO.PRESSURE_DE, prog, KS2.gold, 5.8);
    var pBonn = mapProject(BRENT_GEO.BONN);
    var pLon  = mapProject(BRENT_GEO.LONDON);

    // 德国→英国外交施压虚线
    if (prog > 0.50) {
      var dp = ease(seg(prog, 0.50, 0.90));
      ctx.save();
      ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 7;
      ctx.beginPath(); ctx.moveTo(pBonn.x, pBonn.y); ctx.lineTo(lerp(pBonn.x, pLon.x, dp), lerp(pBonn.y, pLon.y, dp)); ctx.stroke();
      ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 4; ctx.setLineDash([9, 6]);
      ctx.beginPath(); ctx.moveTo(pBonn.x, pBonn.y); ctx.lineTo(lerp(pBonn.x, pLon.x, dp), lerp(pBonn.y, pLon.y, dp)); ctx.stroke(); ctx.setLineDash([]);
      ctx.restore();
    }
    ctx.save();
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pBonn.x, pBonn.y, 10, 0, 7); ctx.fill();
    ctx.fillStyle = KS2.crimson; ctx.beginPath(); ctx.arc(pBonn.x, pBonn.y, 6, 0, 7); ctx.fill();
    aralHaloText("德国政府", pBonn.x + 18, pBonn.y, "900 20px " + FONT, KS2.crimsonText, "left", "middle", 6.8, KS2.halo);
    ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pLon.x, pLon.y, 9.5, 0, 7); ctx.fill();
    ctx.fillStyle = KS2.ink; ctx.beginPath(); ctx.arc(pLon.x, pLon.y, 5.5, 0, 7); ctx.fill();
    aralHaloText("英国", pLon.x - 18, pLon.y, "900 20px " + FONT, KS2.ink, "right", "middle", 6.8, KS2.halo);
    aralHaloText("科尔总理在七国集团（G7）峰会上直接向英国梅杰首相施压", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pBonn, 1090, 225, "5 月 9 日 · 德国正式抗议", "政府间外交施压升级 · 跨海争端摆上峰会桌", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "外交施压", value: "外交抗议", sub: "德国向英国正式施压", progress01: 0.56, accent: KS2.gold });
    brentChrome();
  };

  // 镜11：90.98–100.42s · 推近看细节 · 约束可视化：真正的战场在加油站，德国销量跌两三成，还有纵火
  DRAW.brent_s2_boycott_gas = function (p, t) {
    ks2Bg(p);
    var spreadP = easeOutCubic(seg(p, 0.08, 0.84));
    // 欧洲/德国多城加油站抵制圈在卫星地图上逐点扩散
    var cities = [
      { ll: [9.993, 53.551], name: "汉堡" },
      { ll: [6.960, 50.937], name: "科隆" },
      { ll: [8.682, 50.110], name: "法兰克福" },
      { ll: [4.904, 52.367], name: "阿姆斯特丹" }
    ];
    ctx.save();
    for (var i = 0; i < cities.length; i++) {
      var pt = mapProject(cities[i].ll);
      var ph = clamp((spreadP - i * 0.14) * 1.8, 0, 1);
      if (ph <= 0.02) continue;
      ctx.globalAlpha = ph * 0.26;
      ctx.fillStyle = KS2.crimson; ctx.beginPath(); ctx.arc(pt.x, pt.y, 18 + ph * 58, 0, 7); ctx.fill();
      ctx.globalAlpha = ph;
      ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 2.6;
      ctx.beginPath(); ctx.arc(pt.x, pt.y, 18 + ph * 58, 0, 7); ctx.stroke();
      ctx.fillStyle = "#FCF9F2"; ctx.beginPath(); ctx.arc(pt.x, pt.y, 8, 0, 7); ctx.fill();
      ctx.fillStyle = KS2.crimson; ctx.beginPath(); ctx.arc(pt.x, pt.y, 4.8, 0, 7); ctx.fill();
      aralHaloText(cities[i].name, pt.x + 16, pt.y - 16, "900 19px " + FONT, KS2.ink, "left", "middle", 6.5, KS2.halo);
    }
    ctx.globalAlpha = 1;
    aralHaloText("欧洲司机抵制壳牌加油站 · 个别站点遭到纵火（各源口径销量跌幅 20%–30%）", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(mapProject([9.993, 53.551]), 1110, 225, "德国销量跌去两三成", "欧洲司机用脚投票 · 加油站成为真正战场", KS2.crimson, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "商业压力", value: "加油站抵制", sub: "欧洲司机集体拒加壳牌", progress01: 0.62, accent: KS2.crimson });
    brentChrome();
  };

  // 镜12：100.42–108.51s · 沿路线平移跟随 · 6月拖船出发沿青线拖向沉海点，金线同步记录实际位置（证据点5）
  DRAW.brent_s2_tow_june = function (p, t) {
    ks2Bg(p);
    var towP = easeOutCubic(seg(p, 0.06, 0.90));
    // 整条原定沉海青线虚线铺出
    dsdpDrawGeoPolyline(BRENT_GEO.PLAN_DUMP, 1.0, KS2.cyan, 4.6, [10, 8]);
    // 金线跟随浮筒向西实际拖行至掉头点
    dsdpDrawGeoPolyline(BRENT_GEO.TOW_WEST, towP, KS2.gold, 6.6);
    var bPos = seikanInterpGeo(BRENT_GEO.TOW_WEST, towP);
    brentBuoyModel(bPos.x, bPos.y, 1.25, { pulse: true, t: t });

    ctx.save();
    aralHaloText("6 月拖船起航 · 原定青线沉海路线，它没能走完", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout({ x: bPos.x, y: bPos.y }, 1110, 225, "6 月 · 拖向沉海点", "拖船拉着浮筒向大西洋西行 · 实际轨迹转金线", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "拖行进度", value: "拖向大西洋", sub: "1995.06 向北费尼海脊", progress01: 0.68, accent: KS2.cyan });
    brentChrome();
  };

  // 镜13（探针4）：108.51–119.60s · 沿路线平移跟随 · 全片转折：6月20日壳牌放弃沉海，浮筒掉头进挪威峡湾，青线余段熄灭
  DRAW.brent_s2_uturn_jun20 = function (p, t) {
    ks2Bg(p);
    var uturnP = easeOutCubic(seg(p, 0.14, 0.90));
    // 已走西段金线
    dsdpDrawGeoPolyline(BRENT_GEO.TOW_WEST, 1.0, KS2.gold, 6.0);
    // 原定剩余青线随掉头渐隐熄灭并画止步斜杠
    ctx.save();
    ctx.globalAlpha = lerp(0.88, 0.28, uturnP);
    dsdpDrawGeoPolyline(BRENT_GEO.DUMP_REMAIN, 1.0, KS2.cyan, 4.4, [8, 8]);
    ctx.restore();
    // 掉头后金线折向东北进挪威埃尔峡湾
    dsdpDrawGeoPolyline(BRENT_GEO.TOW_UTURN, uturnP, KS2.gold, 6.8);
    var pTurn = mapProject(BRENT_GEO.TURN_PT);
    var pFjord = mapProject(BRENT_GEO.ERFJORD);
    var bPos = seikanInterpGeo(BRENT_GEO.TOW_UTURN, uturnP);

    ctx.save();
    // 掉头点醒目止步与折返圆标（标签放于圆圈上方空海处，零压线！）
    ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 3.2;
    ctx.beginPath(); ctx.arc(pTurn.x, pTurn.y, 20, 0, 7); ctx.stroke();
    aralHaloText("停止沉海 · 折返点", pTurn.x, pTurn.y - 42, "900 20px " + FONT, KS2.crimsonText, "center", "middle", 6.8, KS2.halo);
    if (uturnP > 0.65) {
      aralHaloText("挪威埃尔峡湾（临时停泊）", pFjord.x - 16, pFjord.y + 36, "900 20px " + FONT, KS2.goldText, "right", "middle", 6.8, KS2.halo);
    }
    ctx.restore();
    brentBuoyModel(bPos.x, bPos.y, 1.25, { pulse: true, t: t });

    ks2Callout(pTurn, 1100, 225, "6 月 20 日 · 掉头", "壳牌宣布放弃沉海 · 公众舆论把浮筒拖回挪威峡湾", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "拖行进度", value: "半路掉头", sub: "大西洋折返挪威峡湾", progress01: 0.78, accent: KS2.gold });
    brentChrome();
  };

  // 镜14（探针5）：119.60–130.25s · 推近看细节 · 状态对比：残油双口径并列（绿色和平 >5,500吨 vs 壳牌约 50吨），中立不站队
  DRAW.brent_s2_oil_dispute = function (p, t) {
    ks2Bg(p);
    var fillP = easeOutCubic(seg(p, 0.08, 0.78));
    var bx = 340, by = 345, bw = 1220, bh = 435;
    ctx.save();
    ctx.fillStyle = "rgba(11,25,44,0.88)";
    ctx.beginPath(); ctx.roundRect(bx, by, bw, bh, 8); ctx.fill();
    ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 2.6;
    ctx.strokeRect(bx, by, bw, bh);

    // 并列两座同尺寸浮筒剖面：左=绿色和平口径 (>5,500吨) vs 右=壳牌口径 (~50吨)
    var drawTank = function (cx, label, numStr, fillFrac, col, sub) {
      var tw = 150, th = 225, ty = by + 108;
      ctx.fillStyle = "#1E293B"; ctx.strokeStyle = "#CBD5E1"; ctx.lineWidth = 2.4;
      ctx.fillRect(cx - tw * 0.5, ty, tw, th); ctx.strokeRect(cx - tw * 0.5, ty, tw, th);
      var fh = Math.max(8, th * fillFrac * fillP);
      ctx.fillStyle = col;
      ctx.fillRect(cx - tw * 0.5 + 3, ty + th - fh - 2, tw - 6, fh);
      ctx.fillStyle = "#F8FAFC"; ctx.font = "900 20px " + FONT; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(label, cx, ty - 26);
      ctx.fillStyle = col === "#D97706" ? KS2.hudGold : "#67E8F9"; ctx.font = "900 28px Consolas,monospace";
      ctx.fillText(numStr, cx, ty + th + 32);
      ctx.fillStyle = "#CBD5E1"; ctx.font = "700 16px " + FONT;
      ctx.fillText(sub, cx, ty + th + 62);
    };
    drawTank(bx + 330, "绿色和平采样宣称", "> 5,500 吨", 0.76, "#D97706", "声称筒内残留大量原油");
    drawTank(bx + 880, "壳牌官方清单估算", "约 50 吨", 0.04, "#0EA5E9", "原清单估算约 53 吨（24–76 吨）");

    // 中间百倍差异标示
    ctx.fillStyle = "#FCA5A5"; ctx.font = "900 24px " + FONT; ctx.textAlign = "center"; ctx.textBaseline = "middle";
    ctx.fillText("相差 100+ 倍", bx + bw * 0.5, by + 218);
    ctx.fillStyle = "#CBD5E1"; ctx.font = "700 16px " + FONT;
    ctx.fillText("双方口径并列呈现 · 待独立机构实测审计", bx + bw * 0.5, by + 252);
    ctx.restore();

    ks2Callout({ x: bx + bw * 0.5, y: by + 108 }, 1050, 210, "残油量：双方口径相差百倍", "故事还有下半场 · 双方核心估算悬殊", KS2.crimson, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "残油争议", value: "双口径并列", sub: "挪威峡湾复核前争议", progress01: 0.84, accent: KS2.crimson });
    brentChrome();
  };

  // 镜15：130.25–141.74s · 正俯视特写 · 挪威船级社（DNV）独立审计75–100吨，1995年9月绿色和平承认数字不准道歉（证据点6）
  DRAW.brent_s2_dnv_audit = function (p, t) {
    ks2Bg(p);
    var pFjord = mapProject(BRENT_GEO.ERFJORD);
    brentBuoyModel(pFjord.x, pFjord.y, 1.30, { pulse: true, cyan: true, t: t });

    // 深色独立审计报告框（无白卡，口径收束）
    var dx = 112, dy = 365, dw = 515, dh = 295;
    ctx.save(); ctx.globalAlpha = ease(seg(p, 0.04, 0.16));
    ctx.fillStyle = "rgba(15,23,42,0.92)";
    ctx.fillRect(dx, dy, dw, dh);
    ctx.strokeStyle = KS2.cyan; ctx.lineWidth = 2.6;
    ctx.strokeRect(dx, dy, dw, dh);
    ctx.fillStyle = KS2.cyan; ctx.fillRect(dx, dy, dw, 8);
    ctx.fillStyle = "#67E8F9"; ctx.font = "800 16px Consolas,monospace"; ctx.textAlign = "left"; ctx.textBaseline = "middle";
    ctx.fillText("INDEPENDENT AUDIT · DNV (1995)", dx + 22, dy + 36);
    ctx.fillStyle = "#F8FAFC"; ctx.font = "900 24px " + FONT;
    ctx.fillText("独立审计：最可能 75–100 吨", dx + 22, dy + 88);
    ctx.fillStyle = "#CBD5E1"; ctx.font = "700 18px " + FONT;
    ctx.fillText("• 挪威船级社（DNV）实测总体支持壳牌清单", dx + 22, dy + 144);
    ctx.fillText("• 绿色和平 5,500 吨采样位置存在误差", dx + 22, dy + 184);
    ctx.fillStyle = KS2.hudGold; ctx.font = "800 18px " + FONT;
    ctx.fillText("• 1995 年 9 月：绿色和平公开承认不准并道歉", dx + 22, dy + 234);
    ctx.restore();

    ks2Callout(pFjord, 1080, 225, "独立审计落锤 · 绿色和平道歉", "峡湾停泊实测复核 · 残油争议数字落定", KS2.cyan, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "拖行进度", value: "挪威峡湾", sub: "DNV 独立机构实测复核", progress01: 0.88, accent: KS2.cyan });
    brentChrome();
  };

  // 镜16：141.74–151.94s · 拉远交代 · 数字错了规则却变了，1998年OSPAR公约决定退役海上设施原则上不许再沉海
  DRAW.brent_s2_ospar_1998 = function (p, t) {
    ks2Bg(p);
    var barP = easeOutCubic(seg(p, 0.14, 0.80));
    dsdpDrawGeoPolyline(BRENT_GEO.TOW_WEST,  1.0, KS2.gold, 4.8);
    dsdpDrawGeoPolyline(BRENT_GEO.TOW_UTURN, 1.0, KS2.gold, 4.8);
    // 原定青线沉海路线被红线划止
    ctx.save(); ctx.globalAlpha = 0.45;
    dsdpDrawGeoPolyline(BRENT_GEO.DUMP_REMAIN, 1.0, KS2.cyan, 4.5, [8, 6]);
    ctx.restore();

    var pMid = mapProject([-7.10, 59.10]);
    var pFeni = mapProject(BRENT_GEO.NORTH_FENI);
    ctx.save();
    // 东北大西洋规则禁倾海区边界线 + 沉海路线划止红叉
    var r = 28 * barP;
    ctx.strokeStyle = KS2.lineHalo; ctx.lineWidth = 9;
    ctx.beginPath(); ctx.moveTo(pMid.x - r, pMid.y - r); ctx.lineTo(pMid.x + r, pMid.y + r);
    ctx.moveTo(pMid.x + r, pMid.y - r); ctx.lineTo(pMid.x - r, pMid.y + r); ctx.stroke();
    ctx.strokeStyle = KS2.crimson; ctx.lineWidth = 5;
    ctx.beginPath(); ctx.moveTo(pMid.x - r, pMid.y - r); ctx.lineTo(pMid.x + r, pMid.y + r);
    ctx.moveTo(pMid.x + r, pMid.y - r); ctx.lineTo(pMid.x - r, pMid.y + r); ctx.stroke();
    aralHaloText("OSPAR 第 98/3 号决定：东北大西洋退役海上设施原则上禁止沉海", 110, 855, "800 17px " + FONT, KS2.ink, "left", "middle", 6.0, KS2.halo);
    ctx.restore();

    ks2Callout(pMid, 1080, 225, "1998 · 不许再往海里扔", "数字错了，规则却变了 · 公约改写行业底线", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "规则改写", value: "公约生效", sub: "退役设施原则上禁沉海", progress01: 0.93, accent: KS2.gold });
    brentChrome();
  };

  // 镜17：151.94–160.18s · 沿路线平移跟随 · 1999年浮筒切成钢环，沉到斯塔万格梅克亚维克码头边成渡轮码头基础（证据点7）
  DRAW.brent_s2_quay_1999 = function (p, t) {
    ks2Bg(p);
    var segP = easeOutCubic(seg(p, 0.06, 0.78));
    dsdpDrawGeoPolyline(BRENT_GEO.TOW_QUAY, segP, KS2.gold, 6.4);
    var pQuay = mapProject(BRENT_GEO.MEKJARVIK);
    var bPos = seikanInterpGeo(BRENT_GEO.TOW_QUAY, segP);
    brentBuoyModel(bPos.x, bPos.y, 1.15, { pulse: true, t: t });

    // 切段钢环排布成渡轮码头基础小模型（深色框无白卡）
    var ringA = ease(seg(p, 0.34, 0.72));
    if (ringA > 0.02) {
      var rx = 112, ry = 535, rw = 460, rh = 200;
      ctx.save(); ctx.globalAlpha = ringA;
      ctx.fillStyle = "rgba(15,23,42,0.90)";
      ctx.fillRect(rx, ry, rw, rh);
      ctx.strokeStyle = KS2.gold; ctx.lineWidth = 2.4; ctx.strokeRect(rx, ry, rw, rh);
      ctx.fillStyle = "#F8FAFC"; ctx.font = "900 18px " + FONT; ctx.textAlign = "left"; ctx.textBaseline = "middle";
      ctx.fillText("切段钢环 → 渡轮码头基础", rx + 18, ry + 32);
      // 6 个并排切段钢环示意
      for (var i = 0; i < 6; i++) {
        var cx = rx + 52 + i * 70, cy = ry + 112;
        ctx.fillStyle = "#CA8A04"; ctx.strokeStyle = "#FCF9F2"; ctx.lineWidth = 2;
        ctx.beginPath(); ctx.ellipse(cx, cy, 26, 36, 0, 0, 7); ctx.fill(); ctx.stroke();
        ctx.fillStyle = "#334155";
        ctx.beginPath(); ctx.ellipse(cx, cy, 15, 22, 0, 0, 7); ctx.fill();
      }
      ctx.fillStyle = "#CBD5E1"; ctx.font = "700 15px " + FONT;
      ctx.fillText("挪威斯塔万格附近梅克亚维克（Mekjarvik）码头", rx + 18, ry + 174);
      ctx.restore();
    }

    ks2Callout(pQuay, 1080, 225, "1999 · 成了码头地基", "巨筒切成钢环 · 化作斯塔万格渡轮码头的一部分", KS2.gold, ease(seg(p, 0.05, 0.20)));
    ks2DepthHud({ label: "拖行终点", value: "斯塔万格", sub: "梅克亚维克渡轮码头", progress01: 1.0, accent: KS2.gold, locked: true });
    brentChrome();
  };

  // 镜18（探针6）：160.18–171.71s · 拉远交代 · 闭环站队帧：全程金青线+浮筒同框，总账6,000万/1亿英镑，继续沉海省钱 / 上岸拆解买单
  DRAW.brent_s2_closing_loop = function (p, t) {
    ks2Bg(p);
    dsdpDrawGeoPolyline(BRENT_GEO.TOW_WEST,    1.0, KS2.gold, 5.8);
    dsdpDrawGeoPolyline(BRENT_GEO.TOW_UTURN,   1.0, KS2.gold, 5.8);
    dsdpDrawGeoPolyline(BRENT_GEO.TOW_QUAY,    1.0, KS2.gold, 5.8);
    ctx.save(); ctx.globalAlpha = 0.65;
    dsdpDrawGeoPolyline(BRENT_GEO.DUMP_REMAIN, 1.0, KS2.cyan, 4.6, [8, 7]);
    ctx.restore();

    var pSpar = mapProject(BRENT_GEO.SPAR);
    var pFeni = mapProject(BRENT_GEO.NORTH_FENI);
    var pQuay = mapProject(BRENT_GEO.MEKJARVIK);
    brentBuoyModel(pQuay.x, pQuay.y, 1.12, { pulse: true, t: t });

    var isStance = p >= 0.44;
    if (!isStance) {
      var ba = ease(seg(p, 0.04, 0.16));
      ctx.save(); ctx.globalAlpha = ba;
      var billStr = "总退役账约 6,000 万英镑 · 算上销量损失最高约 1 亿英镑";
      ctx.font = "900 34px " + FONT;
      var lw = Math.round(ctx.measureText(billStr).width * 0.78);
      aralHaloText(billStr, W / 2, 108, "900 34px " + FONT, KS2.ink, "center", "middle", 8.5, "rgba(252,249,242,0.95)");
      ctx.fillStyle = KS2.lineHalo; ctx.fillRect(Math.round((W - lw) / 2) - 2, 134, lw + 4, 6.5);
      ctx.fillStyle = KS2.gold; ctx.fillRect(Math.round((W - lw) / 2), 135.5, lw, 3.5);
      ctx.restore();
      ks2Callout(pSpar, 1080, 260, "金线走完 · 青线止步", "从北海油田到大西洋掉头，最后落成挪威码头", KS2.gold, ease(seg(p, 0.06, 0.18)));
    } else {
      var qa = ease(seg(p, 0.44, 0.56));
      ctx.save(); ctx.globalAlpha = qa;
      var qStr = "这笔环保账 · 值不值得由加油的人来分摊？";
      ctx.font = "900 35px " + FONT;
      var lw = Math.round(ctx.measureText(qStr).width * 0.78);
      aralHaloText(qStr, W / 2, 108, "900 35px " + FONT, KS2.ink, "center", "middle", 8.5, "rgba(252,249,242,0.95)");
      ctx.fillStyle = KS2.lineHalo; ctx.fillRect(Math.round((W - lw) / 2) - 2, 134, lw + 4, 6.5);
      ctx.fillStyle = KS2.gold; ctx.fillRect(Math.round((W - lw) / 2), 135.5, lw, 3.5);
      ctx.restore();
      var stA = ease(seg(p, 0.47, 0.60));
      ks2Callout(pFeni, 140, 520, "继续沉海省钱", "按科学审计评估 · 控制能源与拆解成本", KS2.cyan, stA);
      ks2Callout(pQuay, 1300, 520, "上岸拆解买单", "守住海洋不倾倒底线 · 愿分摊更高油价", KS2.gold, stA);
    }

    ks2DepthHud({ label: "斯帕闭环", value: isStance ? "环保抉择" : "账单落锤", sub: "布伦特 → 掉头 → 斯塔万格", progress01: 1.0, accent: KS2.gold, locked: true });
    brentChrome();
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
  if (NEED_MAP) {
    var snapDone = false;
    Promise.all([buildSnaps(), MOHOLE_IMG_READY, DSDP_IMG_READY, SEIKAN_IMG_READY, AQUA_IMG_READY, TGD_IMG_READY, ITAIPU_IMG_READY, ASWAN_IMG_READY, PIPER_IMG_READY, DWH_IMG_READY, BRENT_IMG_READY]).then(function () {
      snapDone = true;
      draw(0);
      window.__READY__ = true;
    });
    // 超时兜底严禁伪造成功：明确标记 __SNAP_OK__=false 让 pipeline 立即触发重载重试，彻底堵死灰白底放行
    setTimeout(function () {
      if (!snapDone) {
        window.__SNAP_OK__ = false;
        window.__SNAP_INFO__ = (window.__SNAP_INFO__ || "") + " SNAP_TIMEOUT";
        window.__READY__ = true;
      }
    }, 165000);
  } else {
    window.__SNAP_OK__ = true;
    window.__SNAP_INFO__ = "dark_geo_profile(no_map)";
    Promise.all([MOHOLE_IMG_READY, DSDP_IMG_READY, SEIKAN_IMG_READY, AQUA_IMG_READY, TGD_IMG_READY, ITAIPU_IMG_READY, ASWAN_IMG_READY, PIPER_IMG_READY, DWH_IMG_READY, BRENT_IMG_READY]).then(function () { draw(0); window.__READY__ = true; });
  }
})();
