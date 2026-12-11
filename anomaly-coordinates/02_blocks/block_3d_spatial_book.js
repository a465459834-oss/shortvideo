/**
 * 02_blocks/block_3d_spatial_book.js
 * 《经纬卷宗》V17 开场母版：真 3D 奢华精装卷宗曲面翻书 + 纸面全息地形 + 3D 黄铜钢印穿镜
 *  满足全部 5 条 V17 硬指标：
 *   1) 斜角倒角 ExtrudeGeometry 精装硬壳（深黑曜石小牛皮粗糙 bump + 烫金地球经纬仪 + FILE NO. 003 金属铭牌）
 *   2) 圆弧浮雕书脊（4 道精装古籍凸起书脊棱 + 上下拉丝黄铜包边）
 *   3) 内缩 0.12 书芯（真实书壳飘口 + 烫金切口 + 1980 / 1986 / 1905 阶梯黄铜年份索引标签）
 *   4) 48×24 顶点圆柱面物理翻页 + PCFSoftShadowMap 真实软阴影 + 金色浮尘吹散
 *   5) 1120–1660ms 左页升起活体 3D 卫星地形浮雕 + 右页青色激光扫描 + 1660ms 钢印砸落 + 1750–2200ms 俯冲穿镜
 */

import * as THREE from "../01_shell/vendor/three.module.min.js";
import { createStamper3D } from "./block_stamper_3d.js";

function makeRoundedRectShape(w, h, r) {
  const s = new THREE.Shape();
  const x0 = 0, y0 = -h / 2;
  s.moveTo(x0 + r, y0);
  s.lineTo(x0 + w - r, y0);
  s.quadraticCurveTo(x0 + w, y0, x0 + w, y0 + r);
  s.lineTo(x0 + w, y0 + h - r);
  s.quadraticCurveTo(x0 + w, y0 + h, x0 + w - r, y0 + h);
  s.lineTo(x0 + r, y0 + h);
  s.quadraticCurveTo(x0, y0 + h, x0, y0 + h - r);
  s.lineTo(x0, y0 + r);
  s.quadraticCurveTo(x0, y0, x0 + r, y0);
  return s;
}

function makeLeatherBumpTexture() {
  const c = document.createElement("canvas");
  c.width = 512;
  c.height = 512;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#808080";
  ctx.fillRect(0, 0, 512, 512);
  // 确定性皮革粒面纹理
  for (let i = 0; i < 4800; i++) {
    const x = (i * 197) % 512;
    const y = ((i * 353) + Math.floor(i / 512) * 41) % 512;
    const r = 1.2 + (i % 3) * 0.7;
    const v = 96 + ((i * 29) % 64);
    ctx.fillStyle = `rgb(${v},${v},${v})`;
    ctx.beginPath();
    ctx.arc(x, y, r, 0, Math.PI * 2);
    ctx.fill();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(3, 4);
  return tex;
}

function makeCoverArtTexture(meta) {
  const c = document.createElement("canvas");
  c.width = 1024;
  c.height = 1400;
  const ctx = c.getContext("2d");

  // 深黑曜石精装小牛皮底色
  const bg = ctx.createLinearGradient(0, 0, 1024, 1400);
  bg.addColorStop(0, "#12141c");
  bg.addColorStop(0.5, "#0b0d13");
  bg.addColorStop(1, "#07080c");
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, 1024, 1400);

  // 压印双层烫金边框
  ctx.strokeStyle = "#D4AF37";
  ctx.lineWidth = 6;
  ctx.strokeRect(54, 54, 916, 1292);
  ctx.strokeStyle = "rgba(212, 175, 55, 0.45)";
  ctx.lineWidth = 2;
  ctx.strokeRect(72, 72, 880, 1256);

  // 烫金地球经纬仪徽章（中上部）
  const cx = 512, cy = 470, R = 210;
  ctx.save();
  ctx.strokeStyle = "#D4AF37";
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.arc(cx, cy, R, 0, Math.PI * 2);
  ctx.stroke();
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(cx, cy, R + 22, 0, Math.PI * 2);
  ctx.stroke();
  // 经线椭圆与纬线
  for (const rx of [45, 105, 165]) {
    ctx.beginPath();
    ctx.ellipse(cx, cy, rx, R, 0, 0, Math.PI * 2);
    ctx.stroke();
  }
  for (const dy of [-130, -65, 0, 65, 130]) {
    const hw = Math.sqrt(Math.max(0, R * R - dy * dy));
    ctx.beginPath();
    ctx.moveTo(cx - hw, cy + dy);
    ctx.lineTo(cx + hw, cy + dy);
    ctx.stroke();
  }
  // 中心坐标准星
  ctx.strokeStyle = "#C81E1E";
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.moveTo(cx - 28, cy);
  ctx.lineTo(cx + 28, cy);
  ctx.moveTo(cx, cy - 28);
  ctx.lineTo(cx, cy + 28);
  ctx.stroke();
  ctx.restore();

  // 烫金书名排印
  ctx.fillStyle = "#F0D278";
  ctx.textAlign = "center";
  ctx.font = '800 84px "Songti SC", "SimSun", serif';
  ctx.fillText("经 纬 卷 宗", cx, 825);
  ctx.fillStyle = "rgba(212, 175, 55, 0.85)";
  ctx.font = '700 28px "Consolas", monospace';
  ctx.fillText("SPACETIME DOMINO // ARCHIVE VOL. I", cx, 888);

  // 下方拉丝黄铜铭牌框 FILE NO. 003
  ctx.fillStyle = "#B8912E";
  ctx.fillRect(252, 1020, 520, 128);
  ctx.strokeStyle = "#F7E29B";
  ctx.lineWidth = 4;
  ctx.strokeRect(256, 1024, 512, 120);
  ctx.fillStyle = "#0A0B0F";
  ctx.font = '800 44px "Consolas", monospace';
  ctx.fillText(meta.fileNo || "FILE NO. 003", cx, 1078);
  ctx.font = '700 26px "Microsoft YaHei", sans-serif';
  ctx.fillText(meta.coverSub || "1905 · 加州索尔顿海", cx, 1122);

  const tex = new THREE.CanvasTexture(c);
  tex.anisotropy = 8;
  return tex;
}

function makePaperPageTexture(title, subtitle, coords, bullets, isArchivalTurn = false) {
  const c = document.createElement("canvas");
  c.width = 1024;
  c.height = 1400;
  const ctx = c.getContext("2d");

  // 300g 哑光棉浆纸 / 深暗房卷宗双质感（暗调奢华档案馆纸面，保证发光地形极强反差）
  const bg = ctx.createLinearGradient(0, 0, 1024, 1400);
  if (isArchivalTurn) {
    bg.addColorStop(0, "#e8dfcd");
    bg.addColorStop(1, "#d8cbb3");
  } else {
    bg.addColorStop(0, "#151820");
    bg.addColorStop(1, "#0d1016");
  }
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, 1024, 1400);

  // 细微网格测绘线
  ctx.strokeStyle = isArchivalTurn ? "rgba(40,32,20,0.08)" : "rgba(212,175,55,0.09)";
  ctx.lineWidth = 1.5;
  for (let x = 64; x < 1024; x += 64) {
    ctx.beginPath(); ctx.moveTo(x, 60); ctx.lineTo(x, 1340); ctx.stroke();
  }
  for (let y = 64; y < 1400; y += 64) {
    ctx.beginPath(); ctx.moveTo(60, y); ctx.lineTo(964, y); ctx.stroke();
  }

  // 瑞士编辑级排印
  const fg = isArchivalTurn ? "#1a1815" : "#f4f1ea";
  const accent = isArchivalTurn ? "#991b1b" : "#D4AF37";
  const subCol = isArchivalTurn ? "#475569" : "#94a3b8";

  ctx.fillStyle = accent;
  ctx.font = '700 26px "Consolas", monospace';
  ctx.fillText(coords, 84, 130);

  ctx.strokeStyle = accent;
  ctx.lineWidth = 4;
  ctx.beginPath(); ctx.moveTo(84, 152); ctx.lineTo(930, 152); ctx.stroke();

  ctx.fillStyle = fg;
  ctx.font = '900 66px "Microsoft YaHei", sans-serif';
  ctx.fillText(title, 84, 248);

  ctx.fillStyle = subCol;
  ctx.font = '700 32px "Microsoft YaHei", sans-serif';
  ctx.fillText(subtitle, 84, 308);

  // 关键数据条目
  let y = 430;
  for (const [k, v] of bullets) {
    ctx.fillStyle = accent;
    ctx.font = '700 24px "Consolas", monospace';
    ctx.fillText(k, 84, y);
    ctx.fillStyle = fg;
    ctx.font = '800 40px "Microsoft YaHei", sans-serif';
    ctx.fillText(v, 84, y + 48);
    ctx.strokeStyle = isArchivalTurn ? "rgba(40,32,20,0.16)" : "rgba(148,163,184,0.18)";
    ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.moveTo(84, y + 78); ctx.lineTo(920, y + 78); ctx.stroke();
    y += 148;
  }

  // 右下角钢印预留框
  ctx.strokeStyle = isArchivalTurn ? "rgba(153,27,27,0.35)" : "rgba(200,30,30,0.45)";
  ctx.setLineDash([8, 6]);
  ctx.lineWidth = 2.5;
  ctx.strokeRect(660, 1080, 240, 240);
  ctx.setLineDash([]);
  ctx.fillStyle = isArchivalTurn ? "rgba(153,27,27,0.5)" : "rgba(200,30,30,0.6)";
  ctx.font = '700 20px "Consolas", monospace';
  ctx.fillText("SEAL ZONE", 720, 1210);

  const tex = new THREE.CanvasTexture(c);
  tex.anisotropy = 8;
  return tex;
}

function makeGildedEdgeTexture() {
  const c = document.createElement("canvas");
  c.width = 256;
  c.height = 128;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#d9c598";
  ctx.fillRect(0, 0, 256, 128);
  for (let y = 0; y < 128; y += 2) {
    ctx.fillStyle = y % 4 === 0 ? "rgba(248, 232, 184, 0.85)" : "rgba(120, 96, 48, 0.45)";
    ctx.fillRect(0, y, 256, 1);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  return tex;
}

export function createSpatialBookV17(meta = {}) {
  const group = new THREE.Group();
  const bookW = 2.15;
  const bookH = 2.86;
  const coverThick = 0.085;
  const blockH = 0.24;

  const leatherBump = makeLeatherBumpTexture();
  const leatherMat = new THREE.MeshStandardMaterial({
    color: 0x0d1017,
    roughness: 0.78,
    metalness: 0.14,
    bumpMap: leatherBump,
    bumpScale: 0.018,
  });
  const coverArtMat = new THREE.MeshStandardMaterial({
    map: makeCoverArtTexture(meta),
    roughness: 0.62,
    metalness: 0.26,
    bumpMap: leatherBump,
    bumpScale: 0.012,
  });
  const brassMat = new THREE.MeshStandardMaterial({
    color: 0xd9b34a,
    metalness: 0.88,
    roughness: 0.22,
  });

  // 1) 斜角倒角封底硬壳（ExtrudeGeometry，绝不用直角 BoxGeometry）
  const boardShape = makeRoundedRectShape(bookW, bookH, 0.07);
  const boardGeo = new THREE.ExtrudeGeometry(boardShape, {
    depth: coverThick,
    bevelEnabled: true,
    bevelThickness: 0.018,
    bevelSize: 0.018,
    bevelSegments: 4,
  });
  boardGeo.rotateX(Math.PI / 2);

  const backBoard = new THREE.Mesh(boardGeo, leatherMat);
  backBoard.position.set(0, 0.02, 0);
  backBoard.receiveShadow = true;
  group.add(backBoard);

  // 2) 圆弧浮雕书脊（半圆柱弧形 + 4 道经典横向凸起书脊棱 + 上下拉丝黄铜包边）
  const spineGroup = new THREE.Group();
  const spineR = (blockH + coverThick * 1.8) * 0.52;
  const spineGeo = new THREE.CylinderGeometry(spineR, spineR, bookH + 0.02, 24, 1, true, Math.PI * 0.5, Math.PI);
  spineGeo.rotateX(Math.PI / 2);
  const spineMesh = new THREE.Mesh(spineGeo, leatherMat);
  spineMesh.position.set(0, blockH * 0.5 + 0.01, 0);
  spineMesh.castShadow = true;
  spineGroup.add(spineMesh);

  // 4 道精装古籍凸起书脊棱（Raised Spine Hubs）
  for (const zOff of [-0.95, -0.32, 0.32, 0.95]) {
    const hub = new THREE.Mesh(
      new THREE.TorusGeometry(spineR + 0.008, 0.022, 12, 28, Math.PI),
      leatherMat
    );
    hub.rotation.z = Math.PI * 0.5;
    hub.position.set(0, blockH * 0.5 + 0.01, zOff);
    spineGroup.add(hub);
  }
  // 上下拉丝黄铜书脊包边
  for (const zEnd of [-bookH * 0.5, bookH * 0.5]) {
    const band = new THREE.Mesh(
      new THREE.TorusGeometry(spineR + 0.01, 0.018, 12, 24, Math.PI),
      brassMat
    );
    band.rotation.z = Math.PI * 0.5;
    band.position.set(0, blockH * 0.5 + 0.01, zEnd);
    spineGroup.add(band);
  }
  group.add(spineGroup);

  // 3) 内缩 0.12 书芯（真实书壳飘口 + 烫金切口 + 1980 / 1986 / 1905 阶梯黄铜年份索引）
  const overhang = 0.12;
  const pgW = bookW - overhang;
  const pgH = bookH - overhang * 2;
  const edgeTex = makeGildedEdgeTexture();
  const edgeMat = new THREE.MeshStandardMaterial({
    map: edgeTex,
    roughness: 0.42,
    metalness: 0.32,
  });

  // 右侧静止书芯（EP 03 档案右页）
  const ep03RightTex = makePaperPageTexture(
    "索尔顿海决口",
    "1905 CALIFORNIA · SALTON SEA",
    "FILE NO. 003 // 33.32°N, 115.84°W",
    [
      ["ELEVATION TRAP / 海拔落差", "+30m 科罗拉多河 → -84m 盆地"],
      ["FLOOD DURATION / 失控倒灌", "18 MONTHS · 1,350 km² 峰值"],
      ["CLOSURE / 铁路强行合龙", "3,000+ 车巨石 · 1907.02.11"],
    ],
    false
  );
  const rightBlock = new THREE.Mesh(
    new THREE.BoxGeometry(pgW, blockH, pgH),
    [edgeMat, edgeMat, new THREE.MeshStandardMaterial({ map: ep03RightTex, roughness: 0.82 }), edgeMat, edgeMat, edgeMat]
  );
  rightBlock.position.set(pgW * 0.5 + 0.02, blockH * 0.5, 0);
  rightBlock.receiveShadow = true;
  group.add(rightBlock);

  // 左侧翻开后的底页（暗房全息地形承载底板）
  const leftBaseTex = makePaperPageTexture(
    "地形高程投影",
    "HOLOGRAPHIC RELIEF · SALTON TROUGH",
    "LIDAR SCAN // -84m ENDORHEIC BASIN",
    [],
    false
  );
  const leftBlock = new THREE.Mesh(
    new THREE.BoxGeometry(pgW, blockH * 0.72, pgH),
    [edgeMat, edgeMat, new THREE.MeshStandardMaterial({ map: leftBaseTex, roughness: 0.85 }), edgeMat, edgeMat, edgeMat]
  );
  leftBlock.position.set(-pgW * 0.5 - 0.02, blockH * 0.36, 0);
  leftBlock.receiveShadow = true;
  leftBlock.visible = false;
  group.add(leftBlock);

  // 阶梯式拉丝黄铜年份索引标签（1980 / 1986 / 1905）
  const years = [
    { txt: "1980", z: -0.78, y: blockH * 0.78 },
    { txt: "1986", z: -0.22, y: blockH * 0.60 },
    { txt: "1905", z: 0.34, y: blockH * 0.42 },
  ];
  years.forEach((yr) => {
    const tc = document.createElement("canvas");
    tc.width = 128; tc.height = 64;
    const tx = tc.getContext("2d");
    tx.fillStyle = "#d4af37";
    tx.fillRect(0, 0, 128, 64);
    tx.fillStyle = "#090a0f";
    tx.font = '800 32px "Consolas", monospace';
    tx.textAlign = "center";
    tx.textBaseline = "middle";
    tx.fillText(yr.txt, 64, 34);
    const tabTex = new THREE.CanvasTexture(tc);
    const tab = new THREE.Mesh(
      new THREE.BoxGeometry(0.18, 0.024, 0.38),
      [brassMat, brassMat, new THREE.MeshStandardMaterial({ map: tabTex, metalness: 0.65, roughness: 0.28 }), brassMat, brassMat, brassMat]
    );
    tab.position.set(pgW + 0.09, yr.y, yr.z);
    group.add(tab);
  });

  // 4) 精装封面枢轴（绕书脊旋转 175°）+ 黄铜护角 + 弹开书扣
  const frontPivot = new THREE.Group();
  frontPivot.position.set(0, blockH + 0.02, 0);
  const frontBoard = new THREE.Mesh(boardGeo, leatherMat);
  frontBoard.position.y = coverThick;
  frontBoard.castShadow = true;
  frontPivot.add(frontBoard);

  // 烫金封面艺术贴片
  const coverPlate = new THREE.Mesh(
    new THREE.PlaneGeometry(bookW - 0.08, bookH - 0.08),
    coverArtMat
  );
  coverPlate.rotation.x = -Math.PI / 2;
  coverPlate.position.set(bookW * 0.5, coverThick + 0.022, 0);
  frontPivot.add(coverPlate);

  // 拉丝黄铜书扣（0–220ms 弹开）
  const clasp = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.06, 0.34), brassMat);
  clasp.position.set(bookW + 0.03, 0.01, 0);
  frontPivot.add(clasp);
  group.add(frontPivot);

  // 5) 两页物理圆柱面卷曲翻页（48×24 细分网格）
  function createCurledPage(title, sub, coords, bullets) {
    const geo = new THREE.PlaneGeometry(pgW, pgH, 48, 24);
    geo.rotateX(-Math.PI / 2);
    geo.translate(pgW * 0.5, 0, 0);
    const basePos = new Float32Array(geo.attributes.position.array);
    const tex = makePaperPageTexture(title, sub, coords, bullets, true);
    const mat = new THREE.MeshStandardMaterial({
      map: tex,
      roughness: 0.68,
      metalness: 0.04,
      side: THREE.DoubleSide,
    });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.position.set(0.02, blockH + 0.015, 0);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    mesh.visible = false;
    group.add(mesh);

    function setCurl(p01) {
      if (p01 <= 0 || p01 >= 1) {
        mesh.visible = false;
        return;
      }
      mesh.visible = true;
      const theta = p01 * Math.PI * 0.98;
      const archAmp = Math.sin(p01 * Math.PI) * 0.48;
      const pos = geo.attributes.position;
      for (let i = 0; i < pos.count; i++) {
        const bx = basePos[i * 3];
        const bz = basePos[i * 3 + 2];
        const u = bx / pgW; // 0 在书脊，1 在页边
        // 物理圆柱面翻页：页边微滞后形成自然 S 弧拱起
        const localAngle = Math.max(0, Math.min(Math.PI, theta - (1 - u) * 0.24 * Math.sin(p01 * Math.PI)));
        const arch = Math.sin(u * Math.PI) * archAmp;
        const nx = Math.cos(localAngle) * bx;
        const ny = Math.sin(localAngle) * bx + arch * 0.55;
        // 纸角轻微卷曲感
        const cornerLift = (bz / (pgH * 0.5)) * 0.06 * Math.sin(p01 * Math.PI) * u;
        pos.setXYZ(i, nx, ny + cornerLift, bz);
      }
      pos.needsUpdate = true;
      geo.computeVertexNormals();
    }
    return { mesh, setCurl };
  }

  const page1980 = createCurledPage(
    "佩尼厄湖倒流",
    "1980 LOUISIANA · LAKE PEIGNEUR",
    "FILE NO. 001 // 29.98°N, 91.97°W",
    [["DRILL OFFSET", "35cm 钻头击穿 -374m 盐矿"], ["VORTEX", "吞噬 11 艘船 · 运河倒流 50m"]]
  );
  const page1986 = createCurledPage(
    "尼奥斯湖无声之夜",
    "1986 CAMEROON · LAKE NYOS",
    "FILE NO. 002 // 6.44°N, 10.30°E",
    [["LIMNIC ERUPTION", "160 万吨 CO2 沿谷底蔓延 25km"], ["ENGINEERING", "3 根虹吸脱气管永久泄压"]]
  );

  // 6) 左页活体 3D 卫星地形浮雕（1120–1660ms 纸面升起，稳稳立于翻开的左书页正上方！）
  const holoGroup = new THREE.Group();
  holoGroup.position.set(-pgW * 0.5 - 0.02, blockH * 0.76, 0);
  const hGeo = new THREE.PlaneGeometry(pgW * 0.84, pgH * 0.78, 56, 56);
  hGeo.rotateX(-Math.PI / 2);
  const hPos = hGeo.attributes.position;
  const hColors = new Float32Array(hPos.count * 3);
  const hHeights = new Float32Array(hPos.count);
  for (let i = 0; i < hPos.count; i++) {
    const x = hPos.getX(i);
    const z = hPos.getZ(i);
    // 真实地形意象：四周山脊高耸 + 中央索尔顿盆地低洼 + 右下科罗拉多河走廊
    const basinDist = Math.hypot((x + 0.08) * 1.35, (z + 0.05) * 0.82);
    const ridge = 0.24 * Math.sin(x * 3.1 + 0.6) * Math.cos(z * 2.4) + 0.14 * Math.sin(x * 7.0 - z * 5.2) * 0.35;
    const basin = -0.34 * Math.exp(-basinDist * basinDist * 3.4);
    const h = Math.max(0.02, 0.26 + ridge + basin);
    hHeights[i] = h;
    hPos.setY(i, h);
    const isWater = basinDist < 0.42;
    const col = isWater
      ? new THREE.Color(0x14b8a6)
      : new THREE.Color().setHSL(0.11, 0.55, 0.14 + h * 0.72);
    hColors[i * 3] = col.r;
    hColors[i * 3 + 1] = col.g;
    hColors[i * 3 + 2] = col.b;
  }
  hGeo.setAttribute("color", new THREE.BufferAttribute(hColors, 3));
  hGeo.computeVertexNormals();

  const holoMesh = new THREE.Mesh(
    hGeo,
    new THREE.MeshStandardMaterial({
      vertexColors: true,
      roughness: 0.55,
      metalness: 0.25,
      emissive: 0x0b2a2e,
      emissiveIntensity: 0.65,
    })
  );
  const holoWire = new THREE.Mesh(
    hGeo,
    new THREE.MeshBasicMaterial({
      color: 0xd4af37,
      wireframe: true,
      transparent: true,
      opacity: 0.22,
    })
  );
  holoGroup.add(holoMesh, holoWire);

  // 活体发光水文脉动环
  const waterPulse = new THREE.Mesh(
    new THREE.RingGeometry(0.14, 0.18, 36),
    new THREE.MeshBasicMaterial({ color: 0x38bdf8, side: THREE.DoubleSide, transparent: true, opacity: 0.85 })
  );
  waterPulse.rotation.x = -Math.PI / 2;
  waterPulse.position.set(-0.08, 0.14, -0.05);
  holoGroup.add(waterPulse);
  holoGroup.scale.set(1, 0.001, 1);
  holoGroup.visible = false;
  group.add(holoGroup);

  // 右页青色精密激光扫描线（1150–1640ms）
  const laserBar = new THREE.Mesh(
    new THREE.PlaneGeometry(pgW * 0.92, 0.06),
    new THREE.MeshBasicMaterial({ color: 0x38bdf8, transparent: true, opacity: 0, side: THREE.DoubleSide })
  );
  laserBar.rotation.x = -Math.PI / 2;
  laserBar.position.set(pgW * 0.5 + 0.02, blockH + 0.02, -1.0);
  group.add(laserBar);

  // 7) 金色悬浮尘埃粒子（随翻页气流吹散）
  const dustCount = 120;
  const dustGeo = new THREE.BufferGeometry();
  const dustPos = new Float32Array(dustCount * 3);
  const dustSeed = [];
  for (let i = 0; i < dustCount; i++) {
    const sx = ((i * 97 % 100) / 100 - 0.5) * 6.0;
    const sy = 0.2 + ((i * 53 % 100) / 100) * 2.2;
    const sz = ((i * 71 % 100) / 100 - 0.5) * 4.2;
    dustSeed.push([sx, sy, sz]);
    dustPos[i * 3] = sx; dustPos[i * 3 + 1] = sy; dustPos[i * 3 + 2] = sz;
  }
  dustGeo.setAttribute("position", new THREE.BufferAttribute(dustPos, 3));
  const dustPoints = new THREE.Points(
    dustGeo,
    new THREE.PointsMaterial({ color: 0xf5d77a, size: 0.032, transparent: true, opacity: 0.55 })
  );
  group.add(dustPoints);

  // 8) 3D 黄铜机械钢印（落于右页右下角预留框）
  const stamper = createStamper3D(new THREE.Vector3(pgW * 0.75, blockH, pgH * 0.34));
  group.add(stamper.group);

  function update(ms, camera) {
    // 0–620ms：硬壳封面平稳翻开 175° 并随书脊自然贴合桌面，绝不穿模遮挡左页全息地形
    const openP = Math.max(0, Math.min(1, ms / 620));
    const openEase = 1 - Math.pow(1 - openP, 3);
    frontPivot.rotation.z = openEase * Math.PI * 0.99;
    frontPivot.position.y = THREE.MathUtils.lerp(blockH + 0.02, 0.04, openEase);
    clasp.rotation.z = -Math.min(1, ms / 180) * 1.4;
    leftBlock.visible = openP > 0.32;

    // 540–940ms 与 760–1180ms：两页物理圆柱曲面高速左翻
    page1980.setCurl((ms - 540) / 400);
    page1986.setCurl((ms - 760) / 420);

    // 1120–1660ms：左页活体 3D 地形浮雕隆起 + 右页青色激光扫描
    if (ms >= 1080) {
      holoGroup.visible = true;
      const hp = Math.max(0, Math.min(1, (ms - 1080) / 460));
      const he = 1 - Math.pow(1 - hp, 3);
      holoGroup.scale.set(1, Math.max(0.01, he * 1.35), 1);
      const pulsePhase = ((ms - 1080) / 550) % 1;
      const ps = 0.8 + pulsePhase * 2.1;
      waterPulse.scale.set(ps, ps, 1);
      waterPulse.material.opacity = (1 - pulsePhase) * 0.85;
    } else {
      holoGroup.visible = false;
    }

    if (ms >= 1150 && ms <= 1650) {
      const lp = (ms - 1150) / 500;
      laserBar.position.z = THREE.MathUtils.lerp(-pgH * 0.44, pgH * 0.44, lp);
      laserBar.material.opacity = Math.sin(lp * Math.PI) * 0.82;
    } else {
      laserBar.material.opacity = 0;
    }

    // 1480–1880ms：黄铜机械钢印落印
    stamper.update(ms);

    // 金色浮尘随翻页微风向左上飘散
    const gust = Math.max(0, Math.min(1, (ms - 500) / 700));
    const dp = dustGeo.attributes.position;
    for (let i = 0; i < dustCount; i++) {
      const [sx, sy, sz] = dustSeed[i];
      dp.setXYZ(
        i,
        sx - gust * (0.45 + (i % 5) * 0.14),
        sy + Math.sin(ms * 0.002 + i) * 0.08 + gust * 0.18,
        sz + Math.cos(ms * 0.0018 + i) * 0.06
      );
    }
    dp.needsUpdate = true;

    // 卷宗整体悬浮微动 + 1750–2200ms 俯冲穿镜运镜
    const shake = stamper.getShake(ms);
    if (ms < 1750) {
      const t0 = Math.min(1, ms / 1750);
      // 从斜侧凝视封面向正上方双跨页平缓过渡
      const cx = THREE.MathUtils.lerp(1.1, 0.08, t0) + shake.x;
      const cy = THREE.MathUtils.lerp(3.55, 3.85, t0) + shake.y;
      const cz = THREE.MathUtils.lerp(2.75, 2.25, t0);
      camera.position.set(cx, cy, cz);
      camera.lookAt(THREE.MathUtils.lerp(0.85, 0.05, t0), 0.16, 0.05);
    } else {
      // 1750–2200ms 指数级俯冲穿入左页 3D 地形！
      const dp01 = Math.max(0, Math.min(1, (ms - 1750) / 450));
      const dive = dp01 * dp01 * dp01;
      camera.position.set(
        THREE.MathUtils.lerp(0.08, -1.05, dive),
        THREE.MathUtils.lerp(3.85, 0.42, dive),
        THREE.MathUtils.lerp(2.25, 0.18, dive)
      );
      camera.lookAt(THREE.MathUtils.lerp(0.05, -1.08, dive), 0.14, THREE.MathUtils.lerp(0.05, -0.05, dive));
    }
  }

  return { group, update };
}
