/**
 * 02_blocks/block_stamper_3d.js
 * 《经纬卷宗》V8 可复用积木：真 3D 拉丝黄铜机械钢印落印组件
 *  - LatheGeometry 车削拉丝黄铜手柄 + 八角斜切黄铜底座 + 徕卡朱砂红橡皮印面
 *  - 1480ms–1660ms 斜角高速飞入砸落，1660ms 触发纸面朱砂印记、冲击波环与镜头微震
 *  - 1660ms–1850ms 机械回弹退出
 */

import * as THREE from "../01_shell/vendor/three.module.min.js";

function makeBrushedBrassTexture() {
  const c = document.createElement("canvas");
  c.width = 256;
  c.height = 256;
  const ctx = c.getContext("2d");
  const g = ctx.createLinearGradient(0, 0, 256, 256);
  g.addColorStop(0, "#b8902a");
  g.addColorStop(0.45, "#e6c667");
  g.addColorStop(0.7, "#a67f20");
  g.addColorStop(1, "#d8b44a");
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 256, 256);
  for (let y = 0; y < 256; y += 2) {
    const a = 0.05 + ((Math.sin(y * 1.7) + 1) * 0.04);
    ctx.fillStyle = y % 4 === 0 ? `rgba(255,245,210,${a})` : `rgba(40,28,8,${a})`;
    ctx.fillRect(0, y, 256, 1);
  }
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  return tex;
}

export function makeVermilionSealTexture(chars = ["经", "纬", "卷", "宗"]) {
  const c = document.createElement("canvas");
  c.width = 256;
  c.height = 256;
  const ctx = c.getContext("2d");
  ctx.clearRect(0, 0, 256, 256);

  // 朱砂印泥质感底框
  ctx.fillStyle = "rgba(200, 30, 30, 0.14)";
  ctx.fillRect(14, 14, 228, 228);
  ctx.strokeStyle = "#C81E1E";
  ctx.lineWidth = 14;
  ctx.strokeRect(18, 18, 220, 220);

  // 细内框
  ctx.lineWidth = 3;
  ctx.strokeRect(32, 32, 192, 192);

  // 四字宋体印章
  ctx.fillStyle = "#C81E1E";
  ctx.font = '900 76px "Songti SC", "SimSun", "STSong", serif';
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(chars[0], 84, 86);
  ctx.fillText(chars[1], 172, 86);
  ctx.fillText(chars[2], 84, 174);
  ctx.fillText(chars[3], 172, 174);

  // 轻微金石印泥斑驳肌理（确定性伪随机）
  ctx.globalCompositeOperation = "destination-out";
  for (let i = 0; i < 160; i++) {
    const px = ((i * 73) % 220) + 18;
    const py = ((i * 137) % 220) + 18;
    const r = (i % 3) + 0.8;
    ctx.beginPath();
    ctx.arc(px, py, r, 0, Math.PI * 2);
    ctx.fillStyle = "rgba(0,0,0,0.22)";
    ctx.fill();
  }
  const tex = new THREE.CanvasTexture(c);
  tex.needsUpdate = true;
  return tex;
}

export function createStamper3D(targetPos = new THREE.Vector3(1.18, 0.24, 0.82)) {
  const root = new THREE.Group();
  const brassTex = makeBrushedBrassTexture();
  const brassMat = new THREE.MeshStandardMaterial({
    map: brassTex,
    metalness: 0.86,
    roughness: 0.24,
    color: 0xe3c368,
  });
  const darkMetalMat = new THREE.MeshStandardMaterial({
    color: 0x1e2028,
    metalness: 0.72,
    roughness: 0.34,
  });
  const rubberMat = new THREE.MeshStandardMaterial({
    color: 0xb91c1c,
    roughness: 0.65,
    metalness: 0.1,
  });

  const stamperRig = new THREE.Group();

  // 1) 车削黄铜机械手柄
  const pts = [
    new THREE.Vector2(0.0, 0.22),
    new THREE.Vector2(0.18, 0.22),
    new THREE.Vector2(0.16, 0.34),
    new THREE.Vector2(0.11, 0.48),
    new THREE.Vector2(0.13, 0.72),
    new THREE.Vector2(0.21, 0.96),
    new THREE.Vector2(0.22, 1.12),
    new THREE.Vector2(0.15, 1.24),
    new THREE.Vector2(0.0, 1.27),
  ];
  const handleGeo = new THREE.LatheGeometry(pts, 32);
  const handle = new THREE.Mesh(handleGeo, brassMat);
  handle.castShadow = true;
  stamperRig.add(handle);

  // 2) 黑曜石防滑机械环
  const ring = new THREE.Mesh(new THREE.CylinderGeometry(0.175, 0.175, 0.08, 24), darkMetalMat);
  ring.position.y = 0.28;
  stamperRig.add(ring);

  // 3) 斜角矩形黄铜印座（ExtrudeGeometry 倒角）
  const baseShape = new THREE.Shape();
  const s = 0.26;
  const r = 0.04;
  baseShape.moveTo(-s + r, -s);
  baseShape.lineTo(s - r, -s);
  baseShape.quadraticCurveTo(s, -s, s, -s + r);
  baseShape.lineTo(s, s - r);
  baseShape.quadraticCurveTo(s, s, s - r, s);
  baseShape.lineTo(-s + r, s);
  baseShape.quadraticCurveTo(-s, s, -s, s - r);
  baseShape.lineTo(-s, -s + r);
  baseShape.quadraticCurveTo(-s, -s, -s + r, -s);

  const headGeo = new THREE.ExtrudeGeometry(baseShape, {
    depth: 0.16,
    bevelEnabled: true,
    bevelThickness: 0.025,
    bevelSize: 0.025,
    bevelSegments: 4,
  });
  headGeo.rotateX(Math.PI / 2);
  const head = new THREE.Mesh(headGeo, brassMat);
  head.position.y = 0.20;
  head.castShadow = true;
  stamperRig.add(head);

  // 4) 底部朱砂红印面
  const die = new THREE.Mesh(new THREE.BoxGeometry(0.46, 0.04, 0.46), rubberMat);
  die.position.y = 0.02;
  stamperRig.add(die);

  root.add(stamperRig);

  // 5) 落在书页上的朱砂印记平面（1660ms 显现）
  const sealTex = makeVermilionSealTexture(["经", "纬", "卷", "宗"]);
  const imprint = new THREE.Mesh(
    new THREE.PlaneGeometry(0.56, 0.56),
    new THREE.MeshBasicMaterial({ map: sealTex, transparent: true, opacity: 0, depthWrite: false })
  );
  imprint.rotation.x = -Math.PI / 2;
  imprint.position.set(targetPos.x, targetPos.y + 0.015, targetPos.z);
  root.add(imprint);

  // 6) 砸落瞬间扩散的冲击波双环
  const shockMat = new THREE.MeshBasicMaterial({
    color: 0xd4af37,
    transparent: true,
    opacity: 0,
    side: THREE.DoubleSide,
    depthWrite: false,
  });
  const shockRing = new THREE.Mesh(new THREE.RingGeometry(0.28, 0.34, 48), shockMat);
  shockRing.rotation.x = -Math.PI / 2;
  shockRing.position.set(targetPos.x, targetPos.y + 0.022, targetPos.z);
  root.add(shockRing);

  const redRingMat = new THREE.MeshBasicMaterial({
    color: 0xc81e1e,
    transparent: true,
    opacity: 0,
    side: THREE.DoubleSide,
    depthWrite: false,
  });
  const redRing = new THREE.Mesh(new THREE.RingGeometry(0.22, 0.27, 48), redRingMat);
  redRing.rotation.x = -Math.PI / 2;
  redRing.position.set(targetPos.x, targetPos.y + 0.024, targetPos.z);
  root.add(redRing);

  function update(ms) {
    // 1480ms–1660ms 猛烈砸落；1660ms–1880ms 机械回弹退出
    if (ms < 1460 || ms > 1920) {
      stamperRig.visible = false;
    } else if (ms <= 1660) {
      stamperRig.visible = true;
      const p = (ms - 1460) / 200;
      const easeIn = p * p * p; // 加速砸落重力感
      stamperRig.position.set(
        THREE.MathUtils.lerp(targetPos.x + 1.55, targetPos.x, easeIn),
        THREE.MathUtils.lerp(targetPos.y + 2.35, targetPos.y + 0.01, easeIn),
        THREE.MathUtils.lerp(targetPos.z + 1.15, targetPos.z, easeIn)
      );
      stamperRig.rotation.set(
        THREE.MathUtils.lerp(0.42, 0.0, easeIn),
        0.08,
        THREE.MathUtils.lerp(-0.48, 0.0, easeIn)
      );
    } else {
      stamperRig.visible = true;
      const p = Math.min(1, (ms - 1660) / 230);
      // 极短暂压实停顿（30ms），再干脆弹起离场
      const lift = Math.max(0, (p - 0.14) / 0.86);
      const easeOut = 1 - Math.pow(1 - lift, 2);
      stamperRig.position.set(
        THREE.MathUtils.lerp(targetPos.x, targetPos.x + 1.85, easeOut),
        THREE.MathUtils.lerp(targetPos.y + 0.01, targetPos.y + 2.6, easeOut),
        THREE.MathUtils.lerp(targetPos.z, targetPos.z + 1.2, easeOut)
      );
      stamperRig.rotation.set(0.32 * easeOut, 0.08, -0.38 * easeOut);
    }

    // 纸面朱砂印记（1660ms 瞬间压印永久留存）
    if (ms >= 1660) {
      const fadeIn = Math.min(1, (ms - 1660) / 55);
      imprint.material.opacity = 0.94 * fadeIn;
      // 1660–1980ms 冲击波环扩散消散
      const sp = Math.min(1, (ms - 1660) / 320);
      const scaleA = 1.0 + sp * 3.1;
      shockRing.scale.set(scaleA, scaleA, 1);
      shockMat.opacity = (1 - sp) * 0.85;
      const scaleB = 1.0 + sp * 2.1;
      redRing.scale.set(scaleB, scaleB, 1);
      redRingMat.opacity = (1 - sp) * 0.92;
    } else {
      imprint.material.opacity = 0;
      shockMat.opacity = 0;
      redRingMat.opacity = 0;
    }
  }

  function getShake(ms) {
    if (ms < 1660 || ms > 1840) return { x: 0, y: 0 };
    const t = (ms - 1660) / 180;
    const amp = (1 - t) * (1 - t) * 0.11;
    return {
      x: Math.sin(t * 48) * amp,
      y: Math.cos(t * 62) * amp * 0.8,
    };
  }

  return { group: root, update, getShake };
}
