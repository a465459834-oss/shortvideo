import { writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import * as k from "../../../skills/04_anatomy/kit/iso-kit.mjs";
import { kitScript } from "../../../skills/04_anatomy/scripts/inline-kit.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
// Extended drill pipe & centered projection for 9:16 framing
const WIDTH = 540;
const HEIGHT = 660;

// Vessel hull cutaway flanking the central Moon Pool well
const HULL_L = { x: -136, y: -64, w: 86, d: 128, r: 4 };
const HULL_R = { x: 50, y: -64, w: 86, d: 128, r: 4 };
const WATER_BED = { x: -56, y: -56, w: 112, d: 112, r: 2 };

const P = k.fitProjection(
  [
    ...k.boxCorners({ x: -136, y: -64, w: 272, d: 128 }, -115, 195),
    [-142, -68, -118],
    [142, 68, 88],
  ],
  WIDTH,
  HEIGHT,
  { pad: 22, azimuth: 42 },
);

const at = (pt) => k.iso(pt, P);
const S = (paths, style) => k.solidSvg(paths, style);
const L = (d, style) => k.lineSvg(d, style);
const D = (pts, style) => k.dotsSvg(pts, style);

function buildShipAndMoonPool() {
  const out = [];

  // Deep abyssal drill pipe extending down beneath Moon Pool (-115 .. +8)
  out.push(S(k.cylinder(0, 0, 5.2, -112, 112, P, 36), { tone: "mid", crease: "none" }));
  for (const pz of [-102, -82, -62, -42, -22, -4]) {
    out.push(S(k.cylinder(0, 0, 7.0, pz, 5, P, 36, 0.7), { tone: "hi", crease: "lo" }));
    out.push(L(k.sideArc(0, 0, 7.0, pz + 2.5, P, 24), { tone: "lo" }));
  }

  // Water surface meniscus plane inside Moon Pool well
  out.push(S(k.slabOf(WATER_BED, -6, 6, P, 4), { tone: "faint" }));
  for (let wy = -38; wy <= 38; wy += 19) {
    out.push(L(k.lineOnTop([-44, wy], [44, wy], 0.2, P), { tone: "lo" }));
  }

  // Back cutaway bulkheads framing Moon Pool (y = -62..-48)
  out.push(S(k.slabOf({ x: -132, y: -62, w: 264, d: 14, r: 2 }, -16, 40, P, 4, 1.2), { tone: "lo" }));
  out.push(L(k.planOutline({ x: -126, y: -59, w: 252, d: 8, r: 1 }, 24, P), { tone: "faint" }));

  // Port & Starboard ballast hull slabs (creating open center well x = -50..+50)
  for (const h of [HULL_L, HULL_R]) {
    out.push(S(k.slabOf(h, -18, 42, P, 6, 1.8), { tone: "mid" }));
    out.push(L(k.planOutline(k.insetPlan(h, 5), 24, P), { tone: "faint" }));
    const bolts = [
      [h.x + 8, h.y + 8],
      [h.x + h.w - 8, h.y + 8],
      [h.x + 8, h.y + h.d - 8],
      [h.x + h.w - 8, h.y + h.d - 8],
    ];
    out.push(D(bolts.map(([x, y]) => at([x, y, 24])), { size: 0.6 }));
  }

  // Moon Pool sliding heavy-steel hatch rails (x = -120..+120)
  for (const ry of [-40, 36]) {
    out.push(S(k.slabOf({ x: -122, y: ry, w: 244, d: 4, r: 0.8 }, 24, 3.2, P, 3, 0.4), { tone: "hi" }));
  }

  // Depth ruler strip on starboard side (-88..24 along Z edge)
  const scaleSlab = { x: 118, y: 42, w: 12, d: 14, r: 1.5 };
  out.push(S(k.slabOf(scaleSlab, -82, 106, P, 4, 0.6), { tone: "lo" }));
  for (let tz = -74; tz <= 16; tz += 10) {
    const major = tz % 20 === 0;
    out.push(L(k.lineOnTop([118, 44], [118, major ? 54 : 50], tz, P), { tone: major ? "hi" : "mid" }));
  }

  // Twin Derrick A-Frame Trunnion Towers on flanking decks
  for (const tx of [-58, 46]) {
    out.push(S(k.slabOf({ x: tx, y: -12, w: 12, d: 24, r: 2 }, 24, 48, P, 4, 0.8), { tone: "mid" }));
    out.push(D([at([tx + 6, -6, 72]), at([tx + 6, 6, 72])], { size: 0.65 }));
  }
  // Overhead Derrick Crown Beam
  out.push(S(k.slabOf({ x: -64, y: -10, w: 128, d: 20, r: 2.5 }, 72, 10, P, 4, 1.0), { tone: "hi" }));
  out.push(L(k.planOutline({ x: -58, y: -6, w: 116, d: 12, r: 1 }, 82, P), { tone: "lo" }));

  return out.join("");
}

function buildMoonDoor(side) {
  // Sliding armored bay door on left/right of moon pool
  const w = 44;
  const x0 = side < 0 ? -46 : 2;
  const out = [];
  out.push(S(k.slabOf({ x: x0, y: -34, w, d: 68, r: 2 }, 24.5, 4.5, P, 4, 0.7), { tone: "hi" }));
  for (let y = -22; y <= 22; y += 22) {
    out.push(L(k.lineOnTop([x0 + 6, y], [x0 + w - 6, y], 29, P), { tone: "lo" }));
  }
  return out.join("");
}

function buildGimbalAndCore() {
  const out = [];
  // Outer gimbal cardan ring (lit accent!)
  out.push(S(k.cylinder(0, 0, 32, 34, 6, P, 48, 1.0), { tone: "hi", lit: true }));
  out.push(S(k.cylinder(0, 0, 22, 34, 6.2, P, 48, 0.6), { tone: "lo" }));
  out.push(L(k.ring(0, 0, 27, 40.2, P, 48), { tone: "hi" }));
  out.push(D([[-27, 0], [27, 0], [0, -27], [0, 27]].map(([x, y]) => at([x, y, 40.2])), { size: 0.75, tone: "lit" }));

  // Vertical upper drill pipe anchored inside gimbal (20 .. 76)
  out.push(S(k.cylinder(0, 0, 5.2, 8, 64, P, 36), { tone: "hi", crease: "none", lit: true }));
  for (const pz of [16, 36, 56]) {
    out.push(S(k.cylinder(0, 0, 7.2, pz, 4.5, P, 36, 0.7), { tone: "hi", lit: true }));
  }
  return out.join("");
}

const svg = k.figureSvg({
  width: WIDTH,
  height: HEIGHT,
  label: "Isometric cutaway of Hughes Glomar Explorer's central Moon Pool, retractable bay doors, and active heave-compensation gimbal holding the 5-kilometer vertical drill string steady against ocean swells.",
  body: [
    buildShipAndMoonPool(),
    `<g data-part="door-l" transform="${k.translateAlong(P, [-52, 0, 0])}">${buildMoonDoor(-1)}</g>`,
    `<g data-part="door-r" transform="${k.translateAlong(P, [52, 0, 0])}">${buildMoonDoor(1)}</g>`,
    `<g data-part="gimbal" transform="${k.translateAlong(P, [0, 0, 0])}">${buildGimbalAndCore()}</g>`,
  ],
});

const live = `
const P = ${JSON.stringify(P)};
const stage = document.querySelector(".iso-stage");
const svg = stage.querySelector("svg");
const doorL = svg.querySelector('[data-part="door-l"]');
const doorR = svg.querySelector('[data-part="door-r"]');
const gimbal = svg.querySelector('[data-part="gimbal"]');
const readout = document.querySelector("[data-readout]");

let t = 0, last = 0, visible = true;
function renderAt(sec) {
  const easeIo = (x) => { const c = Math.max(0, Math.min(1, x)); return c < 0.5 ? 4 * c * c * c : 1 - Math.pow(-2 * c + 2, 3) / 2; };
  const open = easeIo(sec / 2.6);
  const dx = 4 + 44 * open;
  const heave = Math.sin(sec * 2.4) * 5.2;
  const deckHeave = Math.sin(sec * 2.4) * 2.2;
  doorL.setAttribute("transform", translateAlong(P, [-dx, 0, 0]));
  doorR.setAttribute("transform", translateAlong(P, [dx, 0, 0]));
  gimbal.setAttribute("transform", translateAlong(P, [0, 0, heave]));
  svg.style.transform = "translateY(" + (deckHeave * 0.6).toFixed(2) + "px)";
  const pitchStr = (Math.sin(sec * 2.4) * 2.8).toFixed(1);
  const openPct = Math.round(open * 100);
  if (readout) {
    readout.textContent = "moon pool " + openPct + "% · heave comp " + pitchStr + "° · pipe -5,000 m";
  }
  const ch = document.getElementById("iso-cine-hud");
  if (ch) {
    document.getElementById("ich-door").textContent = openPct + "% OPEN";
    document.getElementById("ich-heave").textContent = (Number(pitchStr) >= 0 ? "+" : "") + pitchStr + "°";
  }
}
function tick(now) {
  const dt = last ? Math.min((now - last) / 1000, 0.05) : 0.016;
  last = now;
  t += dt;
  renderAt(t);
  if (visible) requestAnimationFrame(tick);
}
window.setIsoTime = (sec) => { t = sec; renderAt(t); };
renderAt(1.8);
if (!new URLSearchParams(location.search).has("static")) requestAnimationFrame(tick);
`;

const body = k.plateHtml({
  fig: "Fig 04-A",
  title: "Glomar Explorer · Moon Pool & Heave Gimbal",
  hint: "Live heave compensation · 5,000 m drill column",
  readout: "moon pool open · heave comp 0.0° · pipe -5,000 m",
  keys: [
    { mark: "lit", label: "Active dual-axis gimbal & vertical 5 km drill pipe" },
    { mark: "raised", label: "Retractable center-well armored bay doors" },
  ],
  caption:
    "Cutaway view across Hughes Glomar Explorer's central wet well (Moon Pool): heavy steel bay doors retract along machined deck rails while an active gimbal decouples the 5,000 m pipe column from Pacific wave heave.",
  body: `<div class="iso-stage">${svg}</div>`,
});

const cleanStyle = `<style>
body.iso {
  --anatomy-page: #070a10;
  --anatomy-card: #0c1119;
  --anatomy-paper: #0f1520;
  --anatomy-face: #17202e;
  --anatomy-top: #263549;
  --anatomy-shade-0: #101722;
  --anatomy-shade-1: #16202e;
  --anatomy-shade-2: #1c293a;
  --anatomy-shade-3: #223246;
  --anatomy-lit-top: #d8b24c;
  --anatomy-lit-shade: #9b7a24;
  --anatomy-hi: #dce6f4;
  --anatomy-mid: #7d92ad;
  --anatomy-lo: #4a5d75;
  --anatomy-faint: #2b3848;
  --anatomy-lit: #f4d36a;
  --anatomy-dot: #f0d888;
}
.iso-svg { overflow: hidden; }
.iso-page { margin: 18px auto 24px !important; }
html.clean-mode body { background: #070a10 !important; margin: 0; overflow: hidden; display: flex; align-items: center; justify-content: center; min-height: 100vh; }
html.clean-mode .iso-page { width: 98vw !important; margin: 0 auto !important; }
html.clean-mode .iso-head,
html.clean-mode .iso-keys,
html.clean-mode .iso-legend,
html.clean-mode .iso-plate-corners,
html.clean-mode .iso-foot,
html.clean-mode .iso-cap,
html.clean-mode .iso-note { display: none !important; }
html.clean-mode .iso-plate { border: none !important; background: transparent !important; box-shadow: none !important; padding: 0 !important; max-width: 100% !important; }
.iso-cine-hud {
  position: fixed; top: 248px; left: 50%; transform: translateX(-50%);
  display: none; align-items: center; gap: 18px;
  padding: 12px 24px; border-radius: 8px;
  background: rgba(8, 12, 18, 0.72); border: 1px solid rgba(212, 175, 55, 0.38);
  font-family: ui-monospace, Consolas, monospace; color: #ece6d8;
  font-size: 20px; letter-spacing: 0.06em; z-index: 40; white-space: nowrap;
}
.iso-cine-hud.on { display: flex; }
.iso-cine-hud .sep { color: rgba(212, 175, 55, 0.55); }
.iso-cine-hud .val { color: #e2be58; font-weight: 700; }
</style>
<script>
const _iq = new URLSearchParams(location.search);
if (_iq.has("clean")) document.documentElement.classList.add("clean-mode");
window.addEventListener("DOMContentLoaded", () => {
  if (_iq.has("hud")) {
    const h = document.createElement("div");
    h.id = "iso-cine-hud";
    h.className = "iso-cine-hud on";
    h.innerHTML = '<span>MOON POOL <b class="val" id="ich-door">0% OPEN</b></span><span class="sep">|</span><span>HEAVE COMP <b class="val" id="ich-heave">+0.0°</b></span><span class="sep">|</span><span>PIPE <b class="val">-5,000m</b></span>';
    document.body.appendChild(h);
  }
});
</script>`;

const html = k.pageHtml({
  title: "Glomar Explorer Moon Pool Cutaway",
  theme: "dark",
  width: 720,
  body,
  script: kitScript() + live,
}).replace("</head>", `${cleanStyle}\n</head>`);

const outPath = join(HERE, "iso_moonpool_gimbal.html");
writeFileSync(outPath, html, "utf8");
console.log("Wrote dark isometric cutaway ->", outPath);
