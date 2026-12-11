/**
 * 02_blocks/block_fluid_breach.js
 * 《经纬卷宗》V8 可复用积木：3D 堤坝决口流体漫灌 + 24m 溯源瀑布 + 面积红警组件
 *  - 融合 teardown 爆炸遥测引线 + machine-skill 流体剖面仿真（暗黑换肤锁）
 *  - 900 枚确定性 3D 流体与水雾粒子沿 114m 海拔滑梯俯冲、冲刷逆流退缩的 24m 瀑布
 *  - 面积突破 1,000 km² 触发朱砂红警与火花粒子，峰值定格 1,350 km²
 *  - 完全由 window.seekTo(ms) 确定性驱动（0–15000ms）
 */

import * as THREE from "../01_shell/vendor/three.module.min.js";

export function createFluidBreach3D(overlayEl = null) {
  const group = new THREE.Group();

  // 1) 地质剖面基座（暗黑黑曜石岩层 + 琥珀金测绘网格底面）
  const gridHelper = new THREE.GridHelper(11, 22, 0xd4af37, 0x26231d);
  gridHelper.position.y = -1.35;
  group.add(gridHelper);

  const rockMat = new THREE.MeshStandardMaterial({
    color: 0x1b1713,
    roughness: 0.88,
    metalness: 0.12,
  });
  const sandMat = new THREE.MeshStandardMaterial({
    color: 0x3b2c1d,
    roughness: 0.85,
    metalness: 0.08,
  });
  const brassMat = new THREE.MeshStandardMaterial({
    color: 0xd4af37,
    metalness: 0.82,
    roughness: 0.25,
  });

  // 左侧高台：科罗拉多河河床 (+30m)
  const leftBank = new THREE.Mesh(new THREE.BoxGeometry(2.6, 2.35, 3.2), rockMat);
  leftBank.position.set(-3.3, -0.18, 0);
  group.add(leftBank);

  // 河堤与撕裂的无闸豁口（前后两段保留堤墙，中间留出 0.95 宽决口）
  const leveeFront = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.72, 1.05), sandMat);
  leveeFront.position.set(-2.05, 1.24, 1.08);
  const leveeBack = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.72, 1.05), sandMat);
  leveeBack.position.set(-2.05, 1.24, -1.08);
  group.add(leveeFront, leveeBack);

  // 豁口警示闪烁红框
  const breachGlow = new THREE.Mesh(
    new THREE.BoxGeometry(0.48, 0.65, 1.05),
    new THREE.MeshBasicMaterial({ color: 0xc81e1e, wireframe: true, transparent: true, opacity: 0.85 })
  );
  breachGlow.position.set(-2.05, 1.22, 0);
  group.add(breachGlow);

  // 左侧高水位科罗拉多河水体
  const riverWater = new THREE.Mesh(
    new THREE.BoxGeometry(2.45, 0.36, 3.05),
    new THREE.MeshStandardMaterial({
      color: 0x0e7490,
      emissive: 0x14b8a6,
      emissiveIntensity: 0.42,
      roughness: 0.2,
      transparent: true,
      opacity: 0.84,
    })
  );
  riverWater.position.set(-3.35, 1.15, 0);
  group.add(riverWater);

  // 中段可动态退缩的 24m 瀑布悬崖平台（模拟溯源侵蚀一路向左啃噬主河道！）
  const shelfGeo = new THREE.BoxGeometry(3.4, 1.65, 3.2);
  const erodeShelf = new THREE.Mesh(shelfGeo, sandMat);
  erodeShelf.position.set(-0.3, -0.52, 0);
  group.add(erodeShelf);

  // 瀑布崖顶亮红侵蚀监测线
  const cliffEdgeLine = new THREE.Mesh(
    new THREE.BoxGeometry(0.08, 0.08, 3.24),
    new THREE.MeshBasicMaterial({ color: 0xef4444 })
  );
  cliffEdgeLine.position.set(1.38, 0.31, 0);
  group.add(cliffEdgeLine);

  // 右侧低洼：索尔顿盆地底床 (-84m)
  const basinFloor = new THREE.Mesh(new THREE.BoxGeometry(4.2, 0.42, 3.2), rockMat);
  basinFloor.position.set(2.85, -1.14, 0);
  group.add(basinFloor);

  const rightWall = new THREE.Mesh(new THREE.BoxGeometry(0.55, 1.85, 3.2), rockMat);
  rightWall.position.set(4.8, -0.42, 0);
  group.add(rightWall);

  // 盆地蓄水上升水体（从薄层涨满整个 -84m 深盆）
  const seaMat = new THREE.MeshStandardMaterial({
    color: 0x0f766e,
    emissive: 0x14b8a6,
    emissiveIntensity: 0.5,
    roughness: 0.18,
    metalness: 0.3,
    transparent: true,
    opacity: 0.82,
  });
  const basinSea = new THREE.Mesh(new THREE.BoxGeometry(4.4, 1.0, 3.06), seaMat);
  basinSea.position.set(2.55, -0.92, 0);
  basinSea.scale.y = 0.05;
  group.add(basinSea);

  // 0m 海平面参考线（琥珀虚线感）
  const seaLevelPlane = new THREE.Mesh(
    new THREE.PlaneGeometry(9.6, 3.3),
    new THREE.MeshBasicMaterial({ color: 0xd4af37, wireframe: true, transparent: true, opacity: 0.14 })
  );
  seaLevelPlane.rotation.x = -Math.PI / 2;
  seaLevelPlane.position.set(0.5, 0.35, 0);
  group.add(seaLevelPlane);

  // 2) 900 枚确定性 3D 流体与瀑布飞沫粒子
  const pCount = 900;
  const pGeo = new THREE.BufferGeometry();
  const pPos = new Float32Array(pCount * 3);
  const pCol = new Float32Array(pCount * 3);
  const pSeeds = [];
  for (let i = 0; i < pCount; i++) {
    pSeeds.push({
      phase: (i * 0.6180339) % 1,
      zOff: (((i * 73) % 100) / 100 - 0.5) * 0.92,
      speed: 0.85 + ((i * 29) % 100) / 220,
      jitter: (((i * 47) % 100) / 100 - 0.5) * 0.14,
    });
    // 碧蓝与白色飞沫混色
    const isFoam = i % 4 === 0;
    pCol[i * 3] = isFoam ? 0.94 : 0.16;
    pCol[i * 3 + 1] = isFoam ? 0.98 : 0.82;
    pCol[i * 3 + 2] = isFoam ? 1.0 : 0.78;
  }
  pGeo.setAttribute("position", new THREE.BufferAttribute(pPos, 3));
  pGeo.setAttribute("color", new THREE.BufferAttribute(pCol, 3));
  const fluidPoints = new THREE.Points(
    pGeo,
    new THREE.PointsMaterial({ vertexColors: true, size: 0.095, transparent: true, opacity: 0.92 })
  );
  group.add(fluidPoints);

  // 3) 4 枚 teardown 风格 3D 遥测标注卡片（错开纵横位置与时间段，绝不互相遮挡）
  const calloutDefs = [
    { id: "c1", code: "ELEV +30m", title: "科罗拉多河床", sub: "100% 主河道改线", pos: new THREE.Vector3(-3.3, 1.35, 0.5), alert: false, at: 0.02, off: 0.24 },
    { id: "c2", code: "BREACH 3m", title: "无闸临时豁口", sub: "防洪闸门缺失 · 全面撕裂", pos: new THREE.Vector3(-2.05, 1.52, -0.35), alert: true, at: 0.20, off: 0.52 },
    { id: "c3", code: "EROSION 24m", title: "24m 沙漠大瀑布", sub: "顺渠道逆流疯狂啃噬主河", pos: new THREE.Vector3(0.4, 0.55, 0), alert: true, at: 0.46, off: 1.01 },
    { id: "c4", code: "BASIN -84m", title: "索尔顿深盆蓄水", sub: "突破 1,000 km² → 峰值 1,350 km²", pos: new THREE.Vector3(2.8, 0.25, 0), alert: true, at: 0.62, off: 1.01 },
  ];
  const calloutEls = [];
  if (overlayEl) {
    overlayEl.innerHTML = "";
    calloutDefs.forEach((c) => {
      const el = document.createElement("div");
      el.className = `domino-callout${c.alert ? " alert" : ""}`;
      el.innerHTML = `
        <div class="dot"></div>
        <div class="stem"></div>
        <div class="card">
          <div class="code">${c.code}</div>
          <div class="title">${c.title}</div>
          <div class="sub">${c.sub}</div>
        </div>
      `;
      overlayEl.appendChild(el);
      calloutEls.push({ def: c, el });
    });
  }

  const tmpVec = new THREE.Vector3();

  function update(ms, camera, shell, viewportW = 1080, viewportH = 608) {
    const dur = 14800;
    const t = Math.max(0, Math.min(1, ms / dur));

    // 1) 24m 瀑布悬崖随时间向左逆流退缩（x 从 +1.45 退缩至 -1.15！）
    const cliffX = THREE.MathUtils.lerp(1.45, -1.15, t);
    const shelfWidth = Math.max(0.6, cliffX - (-2.0));
    erodeShelf.scale.x = shelfWidth / 3.4;
    erodeShelf.position.x = -2.0 + shelfWidth * 0.5;
    cliffEdgeLine.position.x = cliffX;
    calloutDefs[2].pos.set(cliffX, 0.55, 0);

    // 2) 索尔顿深盆水位快速上涨（0 → 1,350 km²，在 t=0.66 突破 1,000 km² 红警！）
    const areaKm2 = Math.pow(t, 1.18) * 1350;
    const seaH = 0.06 + t * 1.18;
    basinSea.scale.y = seaH;
    basinSea.position.y = -0.92 + seaH * 0.5;
    const seaTopY = -0.92 + seaH;

    if (areaKm2 >= 1000) {
      seaMat.emissive.setHex(0xc81e1e);
      seaMat.emissiveIntensity = 0.45 + 0.16 * Math.sin(ms * 0.02);
    } else {
      seaMat.emissive.setHex(0x14b8a6);
      seaMat.emissiveIntensity = 0.52;
    }

    if (shell) {
      shell.updateAreaChart(areaKm2, t, true, 1000);
    }

    // 3) 900 枚 3D 流体粒子沿河道→无闸豁口→退缩瀑布→盆地飞溅奔涌
    const posAttr = pGeo.attributes.position;
    const timeSec = ms / 1000;
    for (let i = 0; i < pCount; i++) {
      const s = pSeeds[i];
      const u = (s.phase + timeSec * 0.42 * s.speed) % 1;
      let px, py, pz;
      if (u < 0.22) {
        // 高水位汇入无闸豁口
        const k = u / 0.22;
        px = THREE.MathUtils.lerp(-3.8, -2.05, k);
        py = 1.24 + Math.sin(k * 12 + i) * 0.05;
        pz = s.zOff * (1.8 - k * 0.9);
      } else if (u < 0.55) {
        // 冲过无闸豁口奔向瀑布崖顶
        const k = (u - 0.22) / 0.33;
        px = THREE.MathUtils.lerp(-2.05, cliffX, k);
        py = THREE.MathUtils.lerp(1.18, 0.38, k) + Math.abs(Math.sin(k * 9 + i)) * 0.08;
        pz = s.zOff * (0.95 + k * 0.45);
      } else if (u < 0.76) {
        // 24m 瀑布垂直下坠抛物线！
        const k = (u - 0.55) / 0.21;
        px = cliffX + k * 0.65;
        py = THREE.MathUtils.lerp(0.38, seaTopY, k * k);
        pz = s.zOff * (1.4 + k * 0.4);
      } else {
        // 冲入盆地水面激起扩散水浪
        const k = (u - 0.76) / 0.24;
        px = THREE.MathUtils.lerp(cliffX + 0.65, 4.45, k);
        py = seaTopY + Math.sin(k * Math.PI) * 0.22 + s.jitter;
        pz = s.zOff * (1.8 + k * 1.1);
      }
      posAttr.setXYZ(i, px, py, pz);
    }
    posAttr.needsUpdate = true;

    // 4) 摄像机电影级三轴缓推环绕（满足 3 秒视觉刷新！）
    const angle = THREE.MathUtils.lerp(-0.34, 0.26, t);
    const radius = THREE.MathUtils.lerp(7.6, 6.4, t);
    camera.position.set(Math.sin(angle) * radius, THREE.MathUtils.lerp(2.75, 2.25, t), Math.cos(angle) * radius);
    camera.lookAt(THREE.MathUtils.lerp(-0.8, 0.65, t), 0.15, 0);

    // 5) 投影 3D teardown 卡片（严格按时段交替显隐，零重叠！）
    calloutEls.forEach(({ def, el }) => {
      const fadeIn = Math.max(0, Math.min(1, (t - def.at) / 0.06));
      const fadeOut = t <= def.off ? 1 : Math.max(0, 1 - (t - def.off) / 0.06);
      const localA = fadeIn * fadeOut;
      tmpVec.copy(def.pos).project(camera);
      const sx = (tmpVec.x * 0.5 + 0.5) * viewportW;
      const sy = (-tmpVec.y * 0.5 + 0.5) * viewportH;
      el.classList.toggle("flip-left", sx > viewportW * 0.56);
      el.style.opacity = localA.toFixed(3);
      el.style.transform = `translate3d(${sx.toFixed(1)}px, ${sy.toFixed(1)}px, 0)`;
    });
  }

  return { group, update };
}
