/**
 * 02_blocks/block_25d_terrain.js
 * 《经纬卷宗》V8 可复用积木：2.5D 立体等高线山体 + 激光扫描 + 6 枚多米诺因果脉冲节点
 *  - 2200ms–8500ms 无缝承接 V17 精装翻书穿镜
 *  - 读取 storyboard.json 的 domino_nodes（2450 / 3180 / 3910 / 4640 / 5370 / 6100ms）
 *  - 6100ms 蓄水面积冲破 1,000 km² 触发朱砂红警与金色火花粒子，最终定格 1,350 km²
 */

import * as THREE from "../01_shell/vendor/three.module.min.js";

function saltonHeight(x, z) {
  // 东侧(x>1.4): 科罗拉多河高台(+30m); 西北(x<-0.5, z<-0.3): 索尔顿深盆(-84m); 四周沙漠山脊
  const basinDist = Math.hypot((x + 0.85) * 0.68, (z + 0.15) * 0.56);
  const basin = -1.25 * Math.exp(-basinDist * basinDist * 1.15);
  const eastPlateau = 0.55 * (1 / (1 + Math.exp(-(x - 1.5) * 1.4)));
  const rimNorth = 0.72 * Math.exp(-Math.pow(z + 2.35, 2) * 1.1);
  const rimWest = 0.86 * Math.exp(-Math.pow(x + 3.1, 2) * 0.9);
  const rimSouth = 0.45 * Math.exp(-Math.pow(z - 2.3, 2) * 1.2);
  const detail =
    0.16 * Math.sin(x * 2.3 + 0.4) * Math.cos(z * 1.9) +
    0.09 * Math.sin(x * 5.2 - z * 4.4) +
    0.04 * Math.cos(x * 9.1 + z * 7.8);
  return 0.52 + basin + eastPlateau + rimNorth + rimWest + rimSouth + detail;
}

export function createTerrain25D(dominoNodes = [], overlayEl = null) {
  const group = new THREE.Group();

  // 1) 高密度 2.5D 立体等高线地形（128×96 几何 + 1024×768 像素级锐利琥珀金等高线纹理）
  const W = 7.6, D = 5.4;
  const geo = new THREE.PlaneGeometry(W, D, 128, 96);
  geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    pos.setY(i, saltonHeight(pos.getX(i), pos.getZ(i)));
  }
  geo.computeVertexNormals();

  // 像素级锐利等高线纹理（Johnny Harris / Vox 风格极细琥珀金等高线！）
  const tc = document.createElement("canvas");
  const tw = 1024, th = 768;
  tc.width = tw; tc.height = th;
  const tctx = tc.getContext("2d");
  const imgData = tctx.createImageData(tw, th);
  const data = imgData.data;
  for (let py = 0; py < th; py++) {
    const z = (py / (th - 1) - 0.5) * D;
    for (let px = 0; px < tw; px++) {
      const x = (px / (tw - 1) - 0.5) * W;
      const h = saltonHeight(x, z);
      const frac = ((h * 9.5) % 1 + 1) % 1;
      const dLine = Math.min(frac, 1 - frac);
      const majorFrac = ((h * 3.166) % 1 + 1) % 1;
      const dMajor = Math.min(majorFrac, 1 - majorFrac);
      const idx = (py * tw + px) * 4;
      if (dMajor < 0.032) {
        data[idx] = 228; data[idx + 1] = 186; data[idx + 2] = 66; data[idx + 3] = 255;
      } else if (dLine < 0.042) {
        data[idx] = 132; data[idx + 1] = 106; data[idx + 2] = 42; data[idx + 3] = 255;
      } else {
        const s = Math.max(12, Math.min(54, Math.round(16 + (h + 0.6) * 22)));
        data[idx] = Math.round(s * 1.15);
        data[idx + 1] = Math.round(s * 1.02);
        data[idx + 2] = Math.round(s * 0.88);
        data[idx + 3] = 255;
      }
    }
  }
  tctx.putImageData(imgData, 0, 0);
  const contourTex = new THREE.CanvasTexture(tc);
  contourTex.anisotropy = 8;

  const terrainMat = new THREE.MeshStandardMaterial({
    map: contourTex,
    roughness: 0.86,
    metalness: 0.14,
  });
  const terrainMesh = new THREE.Mesh(geo, terrainMat);
  terrainMesh.receiveShadow = true;
  group.add(terrainMesh);

  // 2) 动态蓄水上涨的索尔顿海发光水体（y 从 -0.58 上涨至 +0.18）
  const waterGeo = new THREE.PlaneGeometry(4.2, 3.6, 32, 32);
  waterGeo.rotateX(-Math.PI / 2);
  const waterMat = new THREE.MeshStandardMaterial({
    color: 0x0f766e,
    emissive: 0x14b8a6,
    emissiveIntensity: 0.45,
    roughness: 0.22,
    metalness: 0.35,
    transparent: true,
    opacity: 0.78,
  });
  const waterMesh = new THREE.Mesh(waterGeo, waterMat);
  waterMesh.position.set(-0.85, -0.62, -0.15);
  group.add(waterMesh);

  // 3) 青色/琥珀激光雷达扫描面（每 3 秒横扫整个盆地）
  const scanGeo = new THREE.PlaneGeometry(0.18, D);
  scanGeo.rotateX(-Math.PI / 2);
  const scanMat = new THREE.MeshBasicMaterial({
    color: 0x38bdf8,
    transparent: true,
    opacity: 0.42,
    side: THREE.DoubleSide,
    depthWrite: false,
  });
  const scanPlane = new THREE.Mesh(scanGeo, scanMat);
  scanPlane.position.y = 1.18;
  group.add(scanPlane);

  // 4) 6 枚多米诺因果连线 + 脉冲柱体 + 扩散环 + 2D 浮空遥测卡片
  const nodeObjs = [];
  const linePts = [];
  const defaultCoords = [
    [2.55, 0.95],  // 01 泥沙淤塞主渠
    [1.82, 1.18],  // 02 临时引水口切开
    [1.05, 0.82],  // 03 春汛洪水倒灌
    [0.28, 0.45],  // 04 堤坝彻底决口
    [-0.32, 0.08], // 05 南太平洋铁路五次迫迁
    [-0.95, -0.22] // 06 盆地蓄水成湖 (1350 km²)
  ];

  const calloutEls = [];
  if (overlayEl) overlayEl.innerHTML = "";

  dominoNodes.forEach((n, idx) => {
    const [nx, nz] = n.pos || defaultCoords[idx] || [0, 0];
    const ny = saltonHeight(nx, nz) + 0.06;
    const v = new THREE.Vector3(nx, ny, nz);
    linePts.push(v);

    const col = n.red_alert ? 0xc81e1e : 0xd4af37;
    const beacon = new THREE.Mesh(
      new THREE.CylinderGeometry(0.035, 0.055, 0.42, 16),
      new THREE.MeshBasicMaterial({ color: col, transparent: true, opacity: 0 })
    );
    beacon.position.set(nx, ny + 0.21, nz);
    group.add(beacon);

    const ring = new THREE.Mesh(
      new THREE.RingGeometry(0.10, 0.145, 36),
      new THREE.MeshBasicMaterial({ color: col, side: THREE.DoubleSide, transparent: true, opacity: 0, depthWrite: false })
    );
    ring.rotation.x = -Math.PI / 2;
    ring.position.set(nx, ny + 0.03, nz);
    group.add(ring);

    let domEl = null;
    if (overlayEl) {
      domEl = document.createElement("div");
      domEl.className = `domino-callout${n.red_alert ? " alert" : ""}`;
      domEl.innerHTML = `
        <div class="dot"></div>
        <div class="stem"></div>
        <div class="card">
          <div class="code">DOMINO ${n.code} // ${n.tag || ""}</div>
          <div class="title">${n.title}</div>
          <div class="sub">${n.sub || ""}</div>
        </div>
      `;
      overlayEl.appendChild(domEl);
      calloutEls.push(domEl);
    }

    nodeObjs.push({ def: n, pos: v, beacon, ring, domEl });
  });

  // 连接 6 枚多米诺的发光因果管道
  const conduitCurve = new THREE.CatmullRomCurve3(linePts.length >= 2 ? linePts : [new THREE.Vector3(2, 0.6, 1), new THREE.Vector3(-1, 0, 0)]);
  const conduitPoints = conduitCurve.getPoints(90);
  const conduitGeo = new THREE.BufferGeometry().setFromPoints(conduitPoints);
  const conduitMat = new THREE.LineBasicMaterial({ color: 0xf5d77a, transparent: true, opacity: 0.92 });
  const conduitLine = new THREE.Line(conduitGeo, conduitMat);
  conduitGeo.setDrawRange(0, 0);
  group.add(conduitLine);

  // 5) 突破 1,000 km² 红警触发的 180 枚金色/朱砂火花粒子
  const sparkCount = 180;
  const sparkGeo = new THREE.BufferGeometry();
  const sparkPos = new Float32Array(sparkCount * 3);
  const sparkVel = [];
  for (let i = 0; i < sparkCount; i++) {
    const ang = ((i * 137.5) % 360) * (Math.PI / 180);
    const spd = 0.6 + ((i * 31) % 100) / 55;
    const vy = 0.8 + ((i * 19) % 100) / 60;
    sparkVel.push([Math.cos(ang) * spd, vy, Math.sin(ang) * spd]);
  }
  sparkGeo.setAttribute("position", new THREE.BufferAttribute(sparkPos, 3));
  const sparkMat = new THREE.PointsMaterial({
    color: 0xffb347,
    size: 0.065,
    transparent: true,
    opacity: 0,
  });
  const sparks = new THREE.Points(sparkGeo, sparkMat);
  group.add(sparks);

  const tmpVec = new THREE.Vector3();

  function update(ms, camera, shell, viewportW = 1080, viewportH = 608) {
    const localMs = Math.max(0, ms - 2200);
    const totalSpan = 6300; // 2200ms -> 8500ms
    const p = Math.min(1, localMs / totalSpan);

    // 摄像机顺着科罗拉多河东侧向索尔顿深盆平滑俯冲并缓慢环绕
    const camX = THREE.MathUtils.lerp(2.25, -0.35, p);
    const camY = THREE.MathUtils.lerp(2.95, 2.52, p) + Math.sin(p * Math.PI) * 0.25;
    const camZ = THREE.MathUtils.lerp(3.55, 2.75, p);
    camera.position.set(camX, camY, camZ);
    camera.lookAt(THREE.MathUtils.lerp(1.15, -0.78, p), 0.15, THREE.MathUtils.lerp(0.55, -0.12, p));

    // 激光雷达往复扫过山体
    const scanPhase = (localMs / 2600) % 1;
    scanPlane.position.x = THREE.MathUtils.lerp(3.6, -3.6, scanPhase);

    // 多米诺连线按时间进度逐步点亮
    const drawN = Math.floor(Math.min(1, (ms - 2350) / 3900) * (conduitPoints.length));
    conduitGeo.setDrawRange(0, Math.max(0, drawN));

    // 水位与面积计算（6100ms 冲破 1,000 km² 红警，7800ms 定格 1,350 km²）
    const floodP = Math.max(0, Math.min(1, (ms - 3750) / 4150));
    const areaKm2 = Math.pow(floodP, 1.38) * 1350;
    waterMesh.position.y = THREE.MathUtils.lerp(-0.62, 0.22, floodP);
    if (areaKm2 >= 1000) {
      waterMat.emissive.setHex(0xc81e1e);
      waterMat.emissiveIntensity = 0.42 + 0.18 * Math.sin(ms * 0.018);
      conduitMat.color.setHex(0xef4444);
    } else {
      waterMat.emissive.setHex(0x14b8a6);
      waterMat.emissiveIntensity = 0.48;
      conduitMat.color.setHex(0xf5d77a);
    }

    if (shell) {
      shell.updateAreaChart(areaKm2, floodP, ms >= 3600, 1000);
    }

    // 6 枚多米诺脉冲柱、扩散环与 2D 卡片投影（只高亮最近激活的 2 枚避免卡片堆叠！）
    let latestIdx = -1;
    nodeObjs.forEach((o, i) => {
      if (ms >= o.def.time_ms) latestIdx = i;
    });

    nodeObjs.forEach((o, idx) => {
      const dt = ms - o.def.time_ms;
      if (dt < 0) {
        o.beacon.material.opacity = 0;
        o.ring.material.opacity = 0;
        if (o.domEl) o.domEl.style.opacity = "0";
        return;
      }
      const appear = Math.min(1, dt / 240);
      o.beacon.material.opacity = 0.92 * appear;
      const pulse = (dt / 800) % 1;
      const rs = 1.0 + pulse * 3.0;
      o.ring.scale.set(rs, rs, 1);
      o.ring.material.opacity = (1 - pulse) * 0.85;

      if (o.domEl) {
        // 仅展示当前与上一枚核心卡片，确保画面瑞士级极简绝不堆叠
        const keep = idx === latestIdx || (idx === latestIdx - 1 && latestIdx < 5);
        const fadeOut = keep ? 1 : Math.max(0, 1 - (ms - (nodeObjs[idx + 1]?.def.time_ms || ms)) / 320);
        const alpha = appear * (keep ? (idx === latestIdx ? 1.0 : 0.45) : fadeOut * 0.3);
        tmpVec.copy(o.pos).project(camera);
        const sx = (tmpVec.x * 0.5 + 0.5) * viewportW;
        const sy = (-tmpVec.y * 0.5 + 0.5) * viewportH;
        o.domEl.classList.toggle("flip-left", sx > viewportW * 0.58);
        o.domEl.style.opacity = alpha.toFixed(3);
        o.domEl.style.transform = `translate3d(${sx.toFixed(1)}px, ${sy.toFixed(1)}px, 0)`;
      }
    });

    // 红警火花粒子爆发（从 6100ms 持续喷发至 8500ms）
    const alertDt = (ms - 6100) / 1000;
    if (alertDt > 0) {
      sparkMat.opacity = Math.min(0.95, alertDt * 2.2) * Math.max(0.25, 1 - alertDt * 0.25);
      const sp = sparkGeo.attributes.position;
      const ox = -0.95, oy = 0.26, oz = -0.22;
      for (let i = 0; i < sparkCount; i++) {
        const [vx, vy, vz] = sparkVel[i];
        const lt = (alertDt + (i % 13) * 0.08) % 1.45;
        const px = ox + vx * lt;
        const py = Math.max(0.05, oy + vy * lt - 1.25 * lt * lt);
        const pz = oz + vz * lt;
        sp.setXYZ(i, px, py, pz);
      }
      sp.needsUpdate = true;
    } else {
      sparkMat.opacity = 0;
    }
  }

  return { group, update };
}
