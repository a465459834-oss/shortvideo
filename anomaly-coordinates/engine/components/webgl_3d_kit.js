/* 零外部依赖原生 WebGL1 电影级 3D 工程渲染组件库（完全离线兼容 Playwright / SwiftShader / ANGLE）
 * v2.0 Shader 级精修版：
 *   1. 压暗北海深夜曝光（主体暗部灰度 10-30）+ 冷青蓝月光侧逆轮廓光 + 暖琥珀钠灯 + 爆炸高衰减橙红点光(#ff6a18, decay 2.2) + FogExp2(#0c1726) + 暗角/胶片颗粒
 *   2. 离屏 Canvas 程序化贴图：瓦楞钢板拼缝/凹凸AO、水线锈蚀粗糙度、内凹窗框随机冷暖亮暗舷窗（坍塌时半熄闪烁）
 *   3. 16 段光滑管汇 + 法兰盘 + 螺栓圈 + 管道加强筋 + 暗缝 AO（告别低模积木）
 *   4. Gerstner 顶点波 + 3 层高频滚动 FBM 法线海面（粗糙度 0.08-0.18）+ pow(dot(R,L), 48) 碎光镜面 + 浪峰/导管架腿部噪点白沫
 *   5. 相机朝向 Quad 广告牌 + FBM 锐利撕裂火舌（白炽核心->橙红火舌）+ Alpha 遮挡纯炭黑浓烟(#0b0c10) + 速度拉伸细火星 + 垂直水花喷柱
 *   6. 低机位贴海面 3/4 斜仰拍（FOV 45°）巨物压迫构图 + 断裂钢梁 + 随风拉扯火炬尾焰
 */
(function (global) {
  "use strict";

  // =========================================================================
  // 1. 轻量数学与矩阵工具（列主序 Float32Array，零外部依赖）
  // =========================================================================
  function clamp(v, a, b) { return v < a ? a : (v > b ? b : v); }
  function lerp(a, b, t) { return a + (b - a) * t; }
  function smoothstep(a, b, x) {
    var t = clamp((x - a) / (b - a), 0, 1);
    return t * t * (3 - 2 * t);
  }
  function hash11(n) {
    var s = Math.sin(n * 127.1 + 311.7) * 43758.5453123;
    return s - Math.floor(s);
  }

  var Mat4 = {
    identity: function () {
      var m = new Float32Array(16);
      m[0] = m[5] = m[10] = m[15] = 1;
      return m;
    },
    multiply: function (a, b) {
      var out = new Float32Array(16);
      for (var c = 0; c < 4; c++) {
        var b0 = b[c * 4], b1 = b[c * 4 + 1], b2 = b[c * 4 + 2], b3 = b[c * 4 + 3];
        out[c * 4]     = a[0] * b0 + a[4] * b1 + a[8]  * b2 + a[12] * b3;
        out[c * 4 + 1] = a[1] * b0 + a[5] * b1 + a[9]  * b2 + a[13] * b3;
        out[c * 4 + 2] = a[2] * b0 + a[6] * b1 + a[10] * b2 + a[14] * b3;
        out[c * 4 + 3] = a[3] * b0 + a[7] * b1 + a[11] * b2 + a[15] * b3;
      }
      return out;
    },
    perspective: function (fovRad, aspect, near, far) {
      var f = 1.0 / Math.tan(fovRad * 0.5);
      var nf = 1.0 / (near - far);
      var m = new Float32Array(16);
      m[0] = f / aspect;
      m[5] = f;
      m[10] = (far + near) * nf;
      m[11] = -1;
      m[14] = (2 * far * near) * nf;
      return m;
    },
    lookAt: function (eye, center, up) {
      var zx = eye[0] - center[0], zy = eye[1] - center[1], zz = eye[2] - center[2];
      var zl = Math.hypot(zx, zy, zz) || 1;
      zx /= zl; zy /= zl; zz /= zl;
      var xx = up[1] * zz - up[2] * zy;
      var xy = up[2] * zx - up[0] * zz;
      var xz = up[0] * zy - up[1] * zx;
      var xl = Math.hypot(xx, xy, xz) || 1;
      xx /= xl; xy /= xl; xz /= xl;
      var yx = zy * xz - zz * xy;
      var yy = zz * xx - zx * xz;
      var yz = zx * xy - zy * xx;
      var m = new Float32Array(16);
      m[0] = xx; m[1] = yx; m[2]  = zx; m[3]  = 0;
      m[4] = xy; m[5] = yy; m[6]  = zy; m[7]  = 0;
      m[8] = xz; m[9] = yz; m[10] = zz; m[11] = 0;
      m[12] = -(xx * eye[0] + xy * eye[1] + xz * eye[2]);
      m[13] = -(yx * eye[0] + yy * eye[1] + yz * eye[2]);
      m[14] = -(zx * eye[0] + zy * eye[1] + zz * eye[2]);
      m[15] = 1;
      return { mat: m, right: [xx, xy, xz], up: [yx, yy, yz], fwd: [-zx, -zy, -zz] };
    },
    translate: function (x, y, z) {
      var m = Mat4.identity();
      m[12] = x; m[13] = y; m[14] = z;
      return m;
    },
    rotateZ: function (rad) {
      var m = Mat4.identity();
      var c = Math.cos(rad), s = Math.sin(rad);
      m[0] = c; m[1] = s; m[4] = -s; m[5] = c;
      return m;
    },
    rotateX: function (rad) {
      var m = Mat4.identity();
      var c = Math.cos(rad), s = Math.sin(rad);
      m[5] = c; m[6] = s; m[9] = -s; m[10] = c;
      return m;
    },
    pivotTransform: function (pivot, rotZ, rotX, shift) {
      var tBack = Mat4.translate(-pivot[0], -pivot[1], -pivot[2]);
      var rz = Mat4.rotateZ(rotZ);
      var rx = Mat4.rotateX(rotX);
      var tFwd = Mat4.translate(pivot[0] + shift[0], pivot[1] + shift[1], pivot[2] + shift[2]);
      return Mat4.multiply(tFwd, Mat4.multiply(rx, Mat4.multiply(rz, tBack)));
    }
  };

  // =========================================================================
  // 2. 离屏 Canvas 程序化贴图生成器（3 张轻量工业贴图：瓦楞钢板 / 水线锈蚀 / 舷窗）
  // =========================================================================
  function uploadCanvasTexture(gl, canvas, repeat) {
    var tex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, canvas);
    var wrap = repeat ? gl.REPEAT : gl.CLAMP_TO_EDGE;
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, wrap);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, wrap);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.generateMipmap(gl.TEXTURE_2D);
    return tex;
  }

  // 贴图 1：瓦楞钢板拼缝 / 铆钉 / 暗缝 AO / 垂直凹凸高度（存入 RGB=反照与AO, A=凹凸高度）
  function createCorrugatedSteelTexture(gl) {
    var sz = 512;
    var c = document.createElement("canvas");
    c.width = sz; c.height = sz;
    var g = c.getContext("2d");
    g.fillStyle = "#7c8794";
    g.fillRect(0, 0, sz, sz);

    // 垂直瓦楞肋条（明暗交替 + 边缘高光）
    var ribW = 16;
    for (var x = 0; x < sz; x += ribW) {
      var grad = g.createLinearGradient(x, 0, x + ribW, 0);
      grad.addColorStop(0.00, "rgba(28,34,42,0.72)");
      grad.addColorStop(0.18, "rgba(182,196,210,0.45)");
      grad.addColorStop(0.50, "rgba(115,128,142,0.18)");
      grad.addColorStop(0.82, "rgba(38,46,56,0.55)");
      grad.addColorStop(1.00, "rgba(18,22,28,0.82)");
      g.fillStyle = grad;
      g.fillRect(x, 0, ribW, sz);
    }
    // 水平钢板拼缝 + 暗缝 AO + 铆钉点阵
    for (var y = 0; y < sz; y += 128) {
      g.fillStyle = "rgba(8,12,18,0.88)";
      g.fillRect(0, y, sz, 4);
      g.fillStyle = "rgba(190,205,220,0.32)";
      g.fillRect(0, y + 4, sz, 2);
      // 上下暗缝污渍流痕
      var stain = g.createLinearGradient(0, y + 4, 0, y + 36);
      stain.addColorStop(0, "rgba(24,20,16,0.48)");
      stain.addColorStop(1, "rgba(24,20,16,0.0)");
      g.fillStyle = stain;
      g.fillRect(0, y + 4, sz, 32);
      // 铆钉
      for (var rx = 8; rx < sz; rx += 32) {
        g.fillStyle = "rgba(20,26,32,0.85)";
        g.beginPath(); g.arc(rx, y + 12, 2.5, 0, 7); g.fill();
        g.fillStyle = "rgba(205,215,225,0.5)";
        g.beginPath(); g.arc(rx - 0.8, y + 11.2, 1.1, 0, 7); g.fill();
      }
    }
    // 细微工业铁锈与盐雾斑驳
    for (var i = 0; i < 420; i++) {
      var px = hash11(i * 11.3) * sz;
      var py = hash11(i * 29.7 + 4.1) * sz;
      var rw = 4 + hash11(i * 7.1) * 18;
      var rh = 12 + hash11(i * 19.9) * 58;
      g.fillStyle = i % 3 === 0 ? "rgba(82,38,18,0.20)" : "rgba(16,22,30,0.22)";
      g.fillRect(px, py, rw, rh);
    }
    return uploadCanvasTexture(gl, c, true);
  }

  // 贴图 2：水线锈蚀与湿滑粗糙度（导管架腿、主梁与老旧钢结构）
  function createRustWeatherTexture(gl) {
    var sz = 512;
    var c = document.createElement("canvas");
    c.width = sz; c.height = sz;
    var g = c.getContext("2d");
    g.fillStyle = "#5c6670";
    g.fillRect(0, 0, sz, sz);

    // 纵向锈水条纹 + 焊缝箍环
    for (var i = 0; i < 650; i++) {
      var px = hash11(i * 13.7 + 1.9) * sz;
      var py = hash11(i * 37.3 + 2.3) * sz;
      var w = 3 + hash11(i * 5.9) * 20;
      var h = 18 + hash11(i * 41.1) * 90;
      var t = hash11(i * 73.1);
      if (t < 0.45) {
        g.fillStyle = "rgba(116, 48, 20, 0.34)"; // 深氧化铁锈
      } else if (t < 0.72) {
        g.fillStyle = "rgba(74, 34, 16, 0.38)";  // 湿暗褐锈
      } else {
        g.fillStyle = "rgba(18, 26, 34, 0.35)";  // 湿暗油垢/海苔
      }
      g.fillRect(px, py, w, h);
    }
    // 横向管道/导管架环焊缝与螺栓加强箍
    for (var y = 0; y < sz; y += 64) {
      g.fillStyle = "rgba(12, 16, 22, 0.85)";
      g.fillRect(0, y, sz, 3);
      g.fillStyle = "rgba(165, 178, 192, 0.30)";
      g.fillRect(0, y + 3, sz, 2);
    }
    return uploadCanvasTexture(gl, c, true);
  }

  // 贴图 3：带内凹窗框与冷暖随机亮暗的 D 模块舷窗贴图（RGB=墙体与窗框，A=窗灯自发光强度）
  function createCabinWindowTexture(gl) {
    var sz = 512;
    var c = document.createElement("canvas");
    c.width = sz; c.height = sz;
    var g = c.getContext("2d");
    // 钢板外墙底色（alpha=0 表示非发光墙体）
    g.clearRect(0, 0, sz, sz);
    g.fillStyle = "rgba(52, 64, 78, 1.0)";
    g.fillRect(0, 0, sz, sz);
    // 外墙接缝与暗条
    for (var s = 0; s < sz; s += 32) {
      g.fillStyle = "rgba(18, 24, 32, 0.45)";
      g.fillRect(s, 0, 2, sz);
    }

    var cols = 8, rows = 4;
    var cellW = sz / cols, cellH = sz / rows;
    // 在 Canvas 像素级精确写入 alpha（发光强度：0=墙体, >0.5=窗灯）
    var img = g.getImageData(0, 0, sz, sz);
    var d = img.data;
    // 先把所有墙体像素 alpha 设为 10（代表非自发光墙体）
    for (var p = 0; p < d.length; p += 4) {
      d[p + 3] = 10;
    }

    for (var r = 0; r < rows; r++) {
      for (var k = 0; k < cols; k++) {
        var seed = r * 19.3 + k * 7.7 + 3.1;
        var rnd = hash11(seed);
        var x0 = Math.floor(k * cellW + 10);
        var y0 = Math.floor(r * cellH + 26);
        var ww = Math.floor(cellW - 20);
        var wh = Math.floor(cellH - 52);

        // 1) 内凹深色金属窗框（4px 外框 + 窗台高光）
        for (var yy = y0 - 5; yy < y0 + wh + 5; yy++) {
          for (var xx = x0 - 5; xx < x0 + ww + 5; xx++) {
            if (xx < 0 || xx >= sz || yy < 0 || yy >= sz) continue;
            var idx = (yy * sz + xx) * 4;
            var isInner = (xx >= x0 && xx < x0 + ww && yy >= y0 && yy < y0 + wh);
            if (!isInner) {
              // 顶部深阴影、底部金属窗台反光
              var isSill = (yy >= y0 + wh);
              d[idx]     = isSill ? 88 : 14;
              d[idx + 1] = isSill ? 98 : 18;
              d[idx + 2] = isSill ? 110 : 24;
              d[idx + 3] = 10;
            } else {
              // 窗户玻璃内部：随机熄灭 / 暖琥珀 / 偏冷荧光灯 + 窗格竖条
              var isMullion = Math.abs(xx - (x0 + ww * 0.5)) < 1.8;
              var gradV = 1.0 - ((yy - y0) / wh) * 0.35; // 上亮下略暗（室内顶灯）
              if (isMullion) {
                d[idx] = 18; d[idx + 1] = 22; d[idx + 2] = 28; d[idx + 3] = 10;
              } else if (rnd < 0.24) {
                // 熄灯暗窗
                d[idx] = 16; d[idx + 1] = 24; d[idx + 2] = 36; d[idx + 3] = 10;
              } else if (rnd < 0.78) {
                // 暖琥珀生活区灯（亮度随机）
                var br = (0.55 + hash11(seed + 11.1) * 0.45) * gradV;
                d[idx]     = Math.min(255, Math.floor(255 * br));
                d[idx + 1] = Math.min(255, Math.floor(178 * br));
                d[idx + 2] = Math.min(255, Math.floor(82 * br));
                d[idx + 3] = Math.floor(140 + 115 * br); // >128 表示发光窗
              } else {
                // 冷白/青白工作舱日光灯
                var bc = (0.50 + hash11(seed + 23.7) * 0.45) * gradV;
                d[idx]     = Math.min(255, Math.floor(185 * bc));
                d[idx + 1] = Math.min(255, Math.floor(225 * bc));
                d[idx + 2] = Math.min(255, Math.floor(255 * bc));
                d[idx + 3] = Math.floor(135 + 110 * bc);
              }
            }
          }
        }
      }
    }
    g.putImageData(img, 0, 0);
    return uploadCanvasTexture(gl, c, true);
  }

  // =========================================================================
  // 3. WebGL1 Shader 编译工具与带 UV/材质ID 的高精度几何构建器
  // =========================================================================
  function compileShader(gl, type, src) {
    var sh = gl.createShader(type);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      var log = gl.getShaderInfoLog(sh) || "unknown shader error";
      gl.deleteShader(sh);
      throw new Error("WebGL shader compile failed: " + log);
    }
    return sh;
  }

  function createProgram(gl, vsSrc, fsSrc) {
    var vs = compileShader(gl, gl.VERTEX_SHADER, vsSrc);
    var fs = compileShader(gl, gl.FRAGMENT_SHADER, fsSrc);
    var prog = gl.createProgram();
    gl.attachShader(prog, vs);
    gl.attachShader(prog, fs);
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
      var log = gl.getProgramInfoLog(prog) || "unknown link error";
      throw new Error("WebGL program link failed: " + log);
    }
    return prog;
  }

  // 每顶点 15 float = pos(3) + normal(3) + color(3) + emissive(3) + uv(2) + matId(1)
  // matId: 0=瓦楞钢板(texSteel), 1=水线锈蚀钢(texRust), 2=D生活舱舷窗(texWindow), 3=纯色/自发光(停机坪标线/灯珠)
  function MeshBuilder() {
    this.data = [];
    this.count = 0;
  }

  MeshBuilder.prototype.pushTri = function (p0, p1, p2, n, col, em, uv0, uv1, uv2, matId) {
    var e = em || [0, 0, 0];
    var m = matId != null ? matId : 0;
    var u0 = uv0 || [0, 0], u1 = uv1 || [1, 0], u2 = uv2 || [1, 1];
    var d = this.data;
    d.push(
      p0[0], p0[1], p0[2], n[0], n[1], n[2], col[0], col[1], col[2], e[0], e[1], e[2], u0[0], u0[1], m,
      p1[0], p1[1], p1[2], n[0], n[1], n[2], col[0], col[1], col[2], e[0], e[1], e[2], u1[0], u1[1], m,
      p2[0], p2[1], p2[2], n[0], n[1], n[2], col[0], col[1], col[2], e[0], e[1], e[2], u2[0], u2[1], m
    );
    this.count += 3;
  };

  MeshBuilder.prototype.pushQuad = function (p0, p1, p2, p3, n, col, em, uSpan, vSpan, matId) {
    var us = uSpan || 1, vs = vSpan || 1;
    this.pushTri(p0, p1, p2, n, col, em, [0, 0], [us, 0], [us, vs], matId);
    this.pushTri(p0, p2, p3, n, col, em, [0, 0], [us, vs], [0, vs], matId);
  };

  MeshBuilder.prototype.addBox = function (cx, cy, cz, sx, sy, sz, col, em, matId, uvScale) {
    var hx = sx * 0.5, hy = sy * 0.5, hz = sz * 0.5;
    var x0 = cx - hx, x1 = cx + hx, y0 = cy - hy, y1 = cy + hy, z0 = cz - hz, z1 = cz + hz;
    var k = uvScale || 0.22;
    var m = matId != null ? matId : 0;
    // +Z front
    this.pushQuad([x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1], [0, 0, 1], col, em, sx * k, sy * k, m);
    // -Z back
    this.pushQuad([x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0], [0, 0, -1], col, em, sx * k, sy * k, m);
    // +X right
    this.pushQuad([x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1], [1, 0, 0], col, em, sz * k, sy * k, m);
    // -X left
    this.pushQuad([x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0], [-1, 0, 0], col, em, sz * k, sy * k, m);
    // +Y top
    this.pushQuad([x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0], [0, 1, 0], col, em, sx * k, sz * k, m === 2 ? 0 : m);
    // -Y bottom
    this.pushQuad([x0, y0, z0], [x1, y0, z0], [x1, y0, z1], [x0, y0, z1], [0, -1, 0], col, em, sx * k, sz * k, m === 2 ? 0 : m);
  };

  // 光滑圆柱/钢杆/管道（支持 16 段高模平滑法线 + 端盖）
  MeshBuilder.prototype.addStrut = function (a, b, r0, r1, segs, col, em, matId, capEnds) {
    var dx = b[0] - a[0], dy = b[1] - a[1], dz = b[2] - a[2];
    var len = Math.hypot(dx, dy, dz);
    if (len < 1e-4) return;
    var ux = dx / len, uy = dy / len, uz = dz / len;
    var ref = Math.abs(uy) < 0.9 ? [0, 1, 0] : [1, 0, 0];
    var t1x = uy * ref[2] - uz * ref[1];
    var t1y = uz * ref[0] - ux * ref[2];
    var t1z = ux * ref[1] - uy * ref[0];
    var t1l = Math.hypot(t1x, t1y, t1z) || 1;
    t1x /= t1l; t1y /= t1l; t1z /= t1l;
    var t2x = uy * t1z - uz * t1y;
    var t2y = uz * t1x - ux * t1z;
    var t2z = ux * t1y - uy * t1x;

    var n = segs || 10;
    var m = matId != null ? matId : 1;
    var ringA = [], ringB = [], norms = [];
    for (var i = 0; i <= n; i++) {
      var ang = (i / n) * Math.PI * 2;
      var ca = Math.cos(ang), sa = Math.sin(ang);
      var nx = t1x * ca + t2x * sa;
      var ny = t1y * ca + t2y * sa;
      var nz = t1z * ca + t2z * sa;
      norms.push([nx, ny, nz]);
      ringA.push([a[0] + nx * r0, a[1] + ny * r0, a[2] + nz * r0]);
      ringB.push([b[0] + nx * r1, b[1] + ny * r1, b[2] + nz * r1]);
    }
    var vSpan = Math.max(0.5, len * 0.25);
    for (var j = 0; j < n; j++) {
      var u0 = j / n, u1 = (j + 1) / n;
      var nm = [
        (norms[j][0] + norms[j + 1][0]) * 0.5,
        (norms[j][1] + norms[j + 1][1]) * 0.5,
        (norms[j][2] + norms[j + 1][2]) * 0.5
      ];
      this.pushTri(ringA[j], ringA[j + 1], ringB[j + 1], nm, col, em, [u0, 0], [u1, 0], [u1, vSpan], m);
      this.pushTri(ringA[j], ringB[j + 1], ringB[j], nm, col, em, [u0, 0], [u1, vSpan], [u0, vSpan], m);
      if (capEnds) {
        var capCol = [col[0] * 0.22, col[1] * 0.24, col[2] * 0.27];
        this.pushTri(a, ringA[j + 1], ringA[j], [-ux, -uy, -uz], capCol, null, [0.5, 0.5], [0.5, 0.5], [0.5, 0.5], 3);
        this.pushTri(b, ringB[j], ringB[j + 1], [ux, uy, uz], capCol, null, [0.5, 0.5], [0.5, 0.5], [0.5, 0.5], 3);
      }
    }
  };

  // 高精度带螺栓圈的法兰盘（专供 2_1 近景与高压管汇，杜绝光秃秃低模圆柱）
  MeshBuilder.prototype.addFlange = function (center, axisDir, pipeR, flangeR, thick, col, boltCol) {
    var ax = axisDir[0], ay = axisDir[1], az = axisDir[2];
    var al = Math.hypot(ax, ay, az) || 1;
    ax /= al; ay /= al; az /= al;
    var p0 = [center[0] - ax * thick * 0.5, center[1] - ay * thick * 0.5, center[2] - az * thick * 0.5];
    var p1 = [center[0] + ax * thick * 0.5, center[1] + ay * thick * 0.5, center[2] + az * thick * 0.5];
    // 主法兰盘（16 段光滑 + 端盖）
    this.addStrut(p0, p1, flangeR, flangeR, 16, col, null, 1, true);
    // 暗缝密封垫圈槽
    var g0 = [center[0] - ax * 0.03, center[1] - ay * 0.03, center[2] - az * 0.03];
    var g1 = [center[0] + ax * 0.03, center[1] + ay * 0.03, center[2] + az * 0.03];
    this.addStrut(g0, g1, flangeR * 1.03, flangeR * 1.03, 16, [0.06, 0.07, 0.09], null, 3, false);
    // 8 颗环绕螺栓（螺栓圈）
    var ref = Math.abs(ay) < 0.9 ? [0, 1, 0] : [1, 0, 0];
    var t1x = ay * ref[2] - az * ref[1], t1y = az * ref[0] - ax * ref[2], t1z = ax * ref[1] - ay * ref[0];
    var t1l = Math.hypot(t1x, t1y, t1z) || 1;
    t1x /= t1l; t1y /= t1l; t1z /= t1l;
    var t2x = ay * t1z - az * t1y, t2y = az * t1x - ax * t1z, t2z = ax * t1y - ay * t1x;
    var br = (pipeR + flangeR) * 0.54;
    for (var i = 0; i < 8; i++) {
      var ang = (i / 8) * Math.PI * 2;
      var bx = center[0] + (t1x * Math.cos(ang) + t2x * Math.sin(ang)) * br;
      var by = center[1] + (t1y * Math.cos(ang) + t2y * Math.sin(ang)) * br;
      var bz = center[2] + (t1z * Math.cos(ang) + t2z * Math.sin(ang)) * br;
      var ba = [bx - ax * (thick * 0.72), by - ay * (thick * 0.72), bz - az * (thick * 0.72)];
      var bb = [bx + ax * (thick * 0.72), by + ay * (thick * 0.72), bz + az * (thick * 0.72)];
      this.addStrut(ba, bb, 0.065, 0.065, 6, boltCol || [0.46, 0.42, 0.36], null, 1, true);
    }
  };

  MeshBuilder.prototype.upload = function (gl) {
    var buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(this.data), gl.STATIC_DRAW);
    return { buffer: buf, count: this.count };
  };

  // =========================================================================
  // 4. GLSL Shaders（严格 WebGL1 + 压暗曝光/冷暖极比 + 程序化纹理 + FBM海面 + FBM撕裂火烟）
  // =========================================================================
  var SKY_VS = [
    "attribute vec2 aPos;",
    "varying vec2 vUv;",
    "void main() {",
    "  vUv = aPos * 0.5 + 0.5;",
    "  gl_Position = vec4(aPos, 0.999, 1.0);",
    "}"
  ].join("\n");

  var SKY_FS = [
    "precision mediump float;",
    "varying vec2 vUv;",
    "uniform float uFireGlow;",
    "uniform float uAlarmGlow;",
    "uniform float uTime;",
    "float hash21(vec2 p) {",
    "  p = fract(p * vec2(123.34, 456.21));",
    "  p += dot(p, p + 45.32);",
    "  return fract(p.x * p.y);",
    "}",
    "vec3 aces(vec3 x) {",
    "  return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);",
    "}",
    "void main() {",
    "  float y = clamp(vUv.y, 0.0, 1.0);",
    "  // 压暗深夜北海雾气天幕（FogExp2 #0c1726 对应线性底色）",
    "  vec3 zenith = vec3(0.0025, 0.0055, 0.012);",
    "  vec3 horizon = vec3(0.012, 0.028, 0.052);",
    "  vec3 col = mix(horizon, zenith, pow(clamp((y - 0.34) / 0.66, 0.0, 1.0), 0.62));",
    "  // 低空冷灰蓝雨夜海雾带",
    "  float mist = exp(-pow((y - 0.42) * 7.0, 2.0));",
    "  col += vec3(0.010, 0.022, 0.038) * mist;",
    "  // 远海地平线隐约可见邻近平台微弱灯点（提前埋下邻台管网伏笔）",
    "  float horBand = exp(-pow((y - 0.435) * 48.0, 2.0));",
    "  float n1 = exp(-pow((vUv.x - 0.14) * 210.0, 2.0)) * horBand;",
    "  float n2 = exp(-pow((vUv.x - 0.87) * 230.0, 2.0)) * horBand;",
    "  float n3 = exp(-pow((vUv.x - 0.06) * 260.0, 2.0)) * horBand;",
    "  float twinkle = 0.72 + 0.28 * sin(uTime * 3.1 + vUv.x * 40.0);",
    "  col += vec3(0.95, 0.56, 0.18) * (n1 + n2 * 0.85 + n3 * 0.6) * twinkle * 1.15;",
    "  // 爆炸火光在云底的局域暗橙散射（绝不洗白整片天空）",
    "  float cx = abs(vUv.x - 0.5);",
    "  float fireScatter = exp(-cx * 4.2) * exp(-pow((y - 0.50) * 4.5, 2.0)) * uFireGlow;",
    "  col += vec3(0.55, 0.14, 0.02) * fireScatter * 0.48;",
    "  col += vec3(0.35, 0.015, 0.015) * exp(-cx * 5.0) * mist * uAlarmGlow * 0.28;",
    "  // 轻微暗角 + 细胶片颗粒",
    "  vec2 dv = vUv - 0.5;",
    "  col *= clamp(1.0 - dot(dv, dv) * 0.72, 0.55, 1.0);",
    "  float grain = (hash21(vUv * 960.0 + uTime * 13.7) - 0.5) * 0.014;",
    "  col = pow(aces(col), vec3(1.0 / 2.2)) + vec3(grain);",
    "  gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);",
    "}"
  ].join("\n");

  var SOLID_VS = [
    "attribute vec3 aPos;",
    "attribute vec3 aNormal;",
    "attribute vec3 aColor;",
    "attribute vec3 aEmissive;",
    "attribute vec2 aUv;",
    "attribute float aMatId;",
    "uniform mat4 uMVP;",
    "uniform mat4 uModel;",
    "varying vec3 vWorldPos;",
    "varying vec3 vNormal;",
    "varying vec3 vColor;",
    "varying vec3 vEmissive;",
    "varying vec2 vUv;",
    "varying float vMatId;",
    "void main() {",
    "  vec4 wp = uModel * vec4(aPos, 1.0);",
    "  vWorldPos = wp.xyz;",
    "  vNormal = normalize((uModel * vec4(aNormal, 0.0)).xyz);",
    "  vColor = aColor;",
    "  vEmissive = aEmissive;",
    "  vUv = aUv;",
    "  vMatId = aMatId;",
    "  gl_Position = uMVP * vec4(aPos, 1.0);",
    "}"
  ].join("\n");

  var SOLID_FS = [
    "precision highp float;",
    "varying vec3 vWorldPos;",
    "varying vec3 vNormal;",
    "varying vec3 vColor;",
    "varying vec3 vEmissive;",
    "varying vec2 vUv;",
    "varying float vMatId;",
    "uniform vec3 uCamPos;",
    "uniform vec3 uFogColor;",
    "uniform float uFogDensity;",
    "uniform float uTime;",
    "uniform float uWindowFlicker;",
    "uniform sampler2D uTexSteel;",
    "uniform sampler2D uTexRust;",
    "uniform sampler2D uTexWindow;",
    "uniform vec3 uLightPos[4];",
    "uniform vec3 uLightCol[4];",
    "uniform float uLightRadius[4];",
    "uniform float uLightDecay[4];",
    "float hash21(vec2 p) {",
    "  p = fract(p * vec2(123.34, 456.21));",
    "  p += dot(p, p + 45.32);",
    "  return fract(p.x * p.y);",
    "}",
    "vec3 aces(vec3 x) {",
    "  return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);",
    "}",
    "void main() {",
    "  vec3 N = normalize(vNormal);",
    "  vec3 V = normalize(uCamPos - vWorldPos);",
    "  vec3 baseCol = vColor;",
    "  vec3 emCol = vEmissive;",
    "  float rough = 0.42;",
    "  float ao = 1.0;",
    "  // 按材质 ID 采样程序化工业贴图（瓦楞钢板 / 水线锈蚀 / 内凹舷窗）",
    "  if (vMatId < 0.5) {",
    "    vec4 st = texture2D(uTexSteel, vUv);",
    "    baseCol *= (0.35 + st.rgb * 1.15);",
    "    ao = clamp(dot(st.rgb, vec3(0.33)) * 1.45, 0.25, 1.0);",
    "    rough = mix(0.28, 0.62, 1.0 - ao);",
    "    // 轻量瓦楞法线微扰",
    "    float dRib = texture2D(uTexSteel, vUv + vec2(0.012, 0.0)).r - st.r;",
    "    N = normalize(N + vec3(dRib * 0.55, 0.0, dRib * 0.35));",
    "  } else if (vMatId < 1.5) {",
    "    vec4 rs = texture2D(uTexRust, vUv);",
    "    // 水线附近（y < 3.5）强化暗湿锈蚀与低粗糙度湿反光",
    "    float wet = 1.0 - smoothstep(-0.5, 4.2, vWorldPos.y);",
    "    baseCol = mix(baseCol * (0.45 + rs.rgb * 0.95), vec3(0.14, 0.07, 0.04) * (0.6 + rs.rgb), wet * 0.65);",
    "    ao = clamp(dot(rs.rgb, vec3(0.33)) * 1.35, 0.28, 1.0);",
    "    rough = mix(0.52, 0.18, wet);",
    "  } else if (vMatId < 2.5) {",
    "    vec4 wn = texture2D(uTexWindow, vUv);",
    "    if (wn.a > 0.45) {",
    "      // 舷窗自发光：坍塌阶段（uWindowFlicker > 0）半熄闪烁",
    "      vec2 cellId = floor(vUv * vec2(8.0, 4.0));",
    "      float wRnd = hash21(cellId + 1.7);",
    "      float alive = 1.0;",
    "      if (uWindowFlicker > 0.99) {",
    "        alive = 0.0;",
    "      } else if (uWindowFlicker > 0.01) {",
    "        float deadCut = smoothstep(0.0, 1.0, uWindowFlicker) * 0.72;",
    "        float flk = step(0.42, hash21(cellId + floor(uTime * 12.0) * 0.17));",
    "        alive = (wRnd < deadCut) ? 0.0 : mix(1.0, flk, uWindowFlicker * 0.80);",
    "      }",
    "      baseCol = wn.rgb * 0.35;",
    "      emCol += wn.rgb * (2.6 * wn.a) * alive;",
    "      rough = 0.14;",
    "    } else {",
    "      vec4 st2 = texture2D(uTexSteel, vUv * 2.0);",
    "      baseCol = wn.rgb * (0.55 + st2.rgb * 0.65);",
    "      ao = clamp(dot(st2.rgb, vec3(0.33)) * 1.3, 0.3, 1.0);",
    "      rough = 0.48;",
    "    }",
    "  }",
    "  // 压低深夜北海环境光，暗部落在 sRGB 灰度 10-30（绝不发灰发粉）",
    "  vec3 amb = vec3(0.008, 0.016, 0.028) * ao * (0.45 + 0.55 * clamp(N.y * 0.5 + 0.5, 0.0, 1.0));",
    "  // 主光：冷青蓝月光斜侧勾勒钢架轮廓",
    "  vec3 moonDir = normalize(vec3(-0.74, 0.48, -0.46));",
    "  float moonDiff = max(dot(N, moonDir), 0.0);",
    "  vec3 Hm = normalize(moonDir + V);",
    "  float moonSpec = pow(max(dot(N, Hm), 0.0), mix(64.0, 18.0, rough)) * 0.55;",
    "  vec3 lit = baseCol * (amb + vec3(0.065, 0.135, 0.225) * moonDiff * ao) + vec3(0.14, 0.28, 0.45) * moonSpec;",
    "  // 强烈冷青蓝侧逆轮廓光（rim light）勾勒深夜钢桁架剪影",
    "  float ndv = max(dot(N, V), 0.0);",
    "  float rim = pow(1.0 - ndv, 3.0) * (0.35 + 0.65 * max(dot(N, normalize(vec3(-0.6, 0.5, -0.5))), 0.0));",
    "  lit += vec3(0.10, 0.25, 0.42) * rim;",
    "  // 4 盏局域高衰减点光源（0: 暖琥珀钠灯, 1: 火炬尾焰, 2: C模块深红警报, 3: 爆炸橙红 #ff6a18 decay 2.2）",
    "  float shininess = mix(96.0, 16.0, rough);",
    "  for (int i = 0; i < 4; i++) {",
    "    vec3 Lvec = uLightPos[i] - vWorldPos;",
    "    float d = length(Lvec);",
    "    vec3 L = Lvec / max(d, 0.001);",
    "    float rad = max(uLightRadius[i], 1.0);",
    "    float atten = 1.0 / (1.0 + pow(d / rad, uLightDecay[i]));",
    "    float ndl = max(dot(N, L), 0.0);",
    "    vec3 H = normalize(L + V);",
    "    float spec = pow(max(dot(N, H), 0.0), shininess) * mix(1.35, 0.35, rough);",
    "    lit += (baseCol * ndl * ao + vec3(spec)) * uLightCol[i] * atten;",
    "  }",
    "  lit += emCol;",
    "  // 指数海雾 FogExp2 (#0c1726)",
    "  float dist = length(uCamPos - vWorldPos);",
    "  float fog = 1.0 - exp(-pow(dist * uFogDensity, 2.0));",
    "  vec3 finalCol = mix(lit, uFogColor, clamp(fog, 0.0, 0.96));",
    "  finalCol = pow(aces(finalCol), vec3(1.0 / 2.2));",
    "  gl_FragColor = vec4(finalCol, 1.0);",
    "}"
  ].join("\n");

  var OCEAN_VS = [
    "attribute vec2 aGrid;",
    "uniform mat4 uVP;",
    "uniform float uTime;",
    "uniform float uWaveScale;",
    "varying vec3 vWorldPos;",
    "varying vec3 vNormal;",
    "varying float vFoam;",
    "void addGerstner(vec2 pos, vec2 dir, float steep, float wl, float spd, inout vec3 disp, inout vec3 T, inout vec3 B) {",
    "  float k = 6.2831853 / wl;",
    "  float f = k * (dot(dir, pos) - spd * uTime);",
    "  float a = (steep / k) * uWaveScale;",
    "  float cf = cos(f), sf = sin(f);",
    "  disp.x += dir.x * (a * cf);",
    "  disp.y += a * sf;",
    "  disp.z += dir.y * (a * cf);",
    "  float wa = k * a;",
    "  T += vec3(-dir.x * dir.x * wa * sf, dir.x * wa * cf, -dir.x * dir.y * wa * sf);",
    "  B += vec3(-dir.x * dir.y * wa * sf, dir.y * wa * cf, -dir.y * dir.y * wa * sf);",
    "}",
    "void main() {",
    "  vec2 xz = aGrid;",
    "  vec3 disp = vec3(0.0);",
    "  vec3 T = vec3(1.0, 0.0, 0.0);",
    "  vec3 B = vec3(0.0, 0.0, 1.0);",
    "  addGerstner(xz, normalize(vec2( 0.86,  0.51)), 0.19, 26.0, 5.4, disp, T, B);",
    "  addGerstner(xz, normalize(vec2(-0.60,  0.80)), 0.16, 16.0, 4.3, disp, T, B);",
    "  addGerstner(xz, normalize(vec2( 0.28, -0.96)), 0.14,  9.5, 3.4, disp, T, B);",
    "  addGerstner(xz, normalize(vec2(-0.91, -0.41)), 0.11,  5.6, 2.8, disp, T, B);",
    "  addGerstner(xz, normalize(vec2( 0.52,  0.85)), 0.09,  3.2, 2.2, disp, T, B);",
    "  vec3 wp = vec3(xz.x + disp.x, disp.y, xz.y + disp.z);",
    "  vWorldPos = wp;",
    "  vNormal = normalize(cross(B, T));",
    "  vFoam = clamp((disp.y - 0.55) * 1.35, 0.0, 1.0);",
    "  gl_Position = uVP * vec4(wp, 1.0);",
    "}"
  ].join("\n");

  var OCEAN_FS = [
    "precision highp float;",
    "varying vec3 vWorldPos;",
    "varying vec3 vNormal;",
    "varying float vFoam;",
    "uniform vec3 uCamPos;",
    "uniform vec3 uFogColor;",
    "uniform float uFogDensity;",
    "uniform float uTime;",
    "uniform float uShowLegs;",
    "uniform vec3 uLightPos[4];",
    "uniform vec3 uLightCol[4];",
    "uniform float uLightRadius[4];",
    "uniform float uLightDecay[4];",
    "float hash21(vec2 p) {",
    "  p = fract(p * vec2(127.1, 311.7));",
    "  p += dot(p, p + 34.23);",
    "  return fract(p.x * p.y);",
    "}",
    "float vnoise(vec2 p) {",
    "  vec2 i = floor(p);",
    "  vec2 f = fract(p);",
    "  vec2 u = f * f * (3.0 - 2.0 * f);",
    "  return mix(mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x),",
    "             mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x), u.y);",
    "}",
    "float fbm3(vec2 p) {",
    "  float v = 0.0, a = 0.52;",
    "  mat2 rot = mat2(0.80, -0.60, 0.60, 0.80);",
    "  for (int i = 0; i < 3; i++) {",
    "    v += a * vnoise(p);",
    "    p = rot * p * 2.18;",
    "    a *= 0.48;",
    "  }",
    "  return v;",
    "}",
    "vec3 aces(vec3 x) {",
    "  return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);",
    "}",
    "void main() {",
    "  // 3 层高频滚动 FBM 法线扰动（粗糙度压低到 0.08-0.18，打造破碎镜面碎光）",
    "  vec2 p1 = vWorldPos.xz * 0.58 + vec2(uTime * 0.65, -uTime * 0.42);",
    "  vec2 p2 = vWorldPos.xz * 1.45 + vec2(-uTime * 0.92, uTime * 0.74);",
    "  float h0 = fbm3(p1) * 0.65 + fbm3(p2) * 0.35;",
    "  float hx = fbm3(p1 + vec2(0.14, 0.0)) * 0.65 + fbm3(p2 + vec2(0.14, 0.0)) * 0.35;",
    "  float hz = fbm3(p1 + vec2(0.0, 0.14)) * 0.65 + fbm3(p2 + vec2(0.0, 0.14)) * 0.35;",
    "  vec3 N = normalize(vNormal + vec3((h0 - hx) * 1.45, 0.0, (h0 - hz) * 1.45));",
    "  vec3 V = normalize(uCamPos - vWorldPos);",
    "  vec3 R = reflect(-V, N);",
    "  float ndv = max(dot(N, V), 0.0);",
    "  float fresnel = 0.03 + 0.97 * pow(1.0 - ndv, 4.6);",
    "  // 深邃冷黑蓝北海海水（彻底杜绝发粉泥汤面）",
    "  vec3 deepSea = vec3(0.003, 0.010, 0.022);",
    "  vec3 skyRefl = vec3(0.020, 0.048, 0.088);",
    "  vec3 col = mix(deepSea, skyRefl, fresnel);",
    "  // 冷青月光碎光高光",
    "  vec3 moonDir = normalize(vec3(-0.74, 0.48, -0.46));",
    "  col += vec3(0.18, 0.34, 0.52) * pow(max(dot(R, moonDir), 0.0), 64.0) * 0.65;",
    "  // 4 盏动态点光源的锐利高次镜面碎光反射（pow(dot(R, L), 48) + 140 核心碎金）",
    "  for (int i = 0; i < 4; i++) {",
    "    vec3 Lvec = uLightPos[i] - vWorldPos;",
    "    float d = length(Lvec);",
    "    vec3 L = Lvec / max(d, 0.001);",
    "    float rad = max(uLightRadius[i], 1.0);",
    "    float atten = 1.0 / (1.0 + pow(d / (rad * 1.15), uLightDecay[i]));",
    "    float rdl = max(dot(R, L), 0.0);",
    "    float specShard = pow(rdl, 48.0) * 2.6 + pow(rdl, 160.0) * 5.2;",
    "    float wetDiff = max(dot(N, L), 0.0) * 0.04;",
    "    col += uLightCol[i] * (specShard + wetDiff) * atten * (0.35 + 0.65 * fresnel);",
    "  }",
    "  // 浪峰噪点白沫 + 8 根导管架腿部交界白沫环",
    "  float foamNoise = fbm3(vWorldPos.xz * 1.15 + vec2(uTime * 0.35, -uTime * 0.25));",
    "  float crestFoam = smoothstep(0.48, 0.78, vFoam * 0.85 + foamNoise * 0.48) * vFoam;",
    "  float legFoam = 0.0;",
    "  if (uShowLegs > 0.5) {",
    "    // 对称计算最近钢腿距离（x = +-15.3 / +-5.1, z = +-7.5）",
    "    vec2 axz = abs(vWorldPos.xz);",
    "    float dxOut = abs(axz.x - 15.4);",
    "    float dxIn  = abs(axz.x - 5.1);",
    "    float dzLeg = abs(axz.y - 7.5);",
    "    float dLeg = min(length(vec2(dxOut, dzLeg)), length(vec2(dxIn, dzLeg)));",
    "    float ring = exp(-pow(max(0.0, dLeg - 0.85) * 0.95, 2.0));",
    "    legFoam = smoothstep(0.28, 0.68, ring * (0.55 + foamNoise * 0.95));",
    "  }",
    "  float totalFoam = clamp(crestFoam * 0.75 + legFoam * 0.85, 0.0, 1.0);",
    "  // 白沫受月光与近处火光照亮，而非死白",
    "  vec3 foamTint = vec3(0.22, 0.32, 0.42) + uLightCol[3] * (0.045 / (1.0 + dot(vWorldPos.xz, vWorldPos.xz) * 0.0025));",
    "  col = mix(col, foamTint, totalFoam * 0.72);",
    "  // FogExp2 (#0c1726)",
    "  float dist = length(uCamPos - vWorldPos);",
    "  float fog = 1.0 - exp(-pow(dist * uFogDensity, 2.0));",
    "  col = mix(col, uFogColor, clamp(fog, 0.0, 0.97));",
    "  col = pow(aces(col), vec3(1.0 / 2.2));",
    "  gl_FragColor = vec4(col, 1.0);",
    "}"
  ].join("\n");

  // 相机朝向 Quad 广告牌粒子 Shader（FBM 锐利撕裂火舌 / 纯黑遮挡浓烟 / 速度拉伸细火星 / 水花喷柱）
  var BILLBOARD_VS = [
    "attribute vec3 aPos;",
    "attribute vec2 aCorner;",
    "attribute vec4 aColor;",
    "attribute vec3 aMeta;", // x=seed, y=kind(0 fire, 1 smoke, 2 spark, 3 splash), z=age01
    "uniform mat4 uVP;",
    "varying vec2 vUv;",
    "varying vec4 vColor;",
    "varying vec3 vMeta;",
    "void main() {",
    "  vUv = aCorner;",
    "  vColor = aColor;",
    "  vMeta = aMeta;",
    "  gl_Position = uVP * vec4(aPos, 1.0);",
    "}"
  ].join("\n");

  var BILLBOARD_FS = [
    "precision mediump float;",
    "varying vec2 vUv;",
    "varying vec4 vColor;",
    "varying vec3 vMeta;",
    "uniform float uTime;",
    "float hash21(vec2 p) {",
    "  p = fract(p * vec2(127.1, 311.7));",
    "  p += dot(p, p + 34.23);",
    "  return fract(p.x * p.y);",
    "}",
    "float vnoise(vec2 p) {",
    "  vec2 i = floor(p);",
    "  vec2 f = fract(p);",
    "  vec2 u = f * f * (3.0 - 2.0 * f);",
    "  return mix(mix(hash21(i), hash21(i + vec2(1.0, 0.0)), u.x),",
    "             mix(hash21(i + vec2(0.0, 1.0)), hash21(i + vec2(1.0, 1.0)), u.x), u.y);",
    "}",
    "float fbm3(vec2 p) {",
    "  float v = 0.0, a = 0.54;",
    "  mat2 r = mat2(0.8, -0.6, 0.6, 0.8);",
    "  for (int i = 0; i < 3; i++) {",
    "    v += a * vnoise(p);",
    "    p = r * p * 2.15;",
    "    a *= 0.48;",
    "  }",
    "  return v;",
    "}",
    "void main() {",
    "  float seed = vMeta.x;",
    "  float kind = vMeta.y;",
    "  float age = vMeta.z;",
    "  vec2 uv = vUv;",
    "  float r = length(uv);",
    "  if (kind < 0.5) {",
    "    // === 0: FBM 锐利撕裂火舌（底部小面积白炽核心 -> 中层橙红火舌 -> 暗红锯齿边缘）===",
    "    vec2 fuv = vec2(uv.x * 2.6, uv.y * 1.9 - uTime * 3.4) + vec2(seed * 3.7, seed * 1.9);",
    "    float n = fbm3(fuv);",
    "    float n2 = fbm3(fuv * 2.1 + vec2(4.2, -uTime * 2.8));",
    "    // 火焰上尖下宽的锥形撕裂包络",
    "    float taper = mix(0.82, 1.35, clamp(uv.y * 0.5 + 0.5, 0.0, 1.0));",
    "    float shape = 1.0 - length(vec2(uv.x * taper, uv.y * 0.92));",
    "    float field = shape + (n * 0.72 + n2 * 0.38 - 0.52);",
    "    float mask = smoothstep(0.06, 0.24, field);",
    "    if (mask < 0.02) discard;",
    "    // 温度梯度：底部中心极亮白炽 -> 中部高饱和 #ff6a18 -> 边缘赤红",
    "    float heat = clamp(field * 1.45 - (uv.y * 0.42 + 0.15) - age * 0.45, 0.0, 1.0);",
    "    vec3 colTip  = vec3(0.75, 0.08, 0.01);",
    "    vec3 colMid  = vec3(1.00, 0.36, 0.04);",
    "    vec3 colCore = vec3(1.00, 0.95, 0.80);",
    "    vec3 c = mix(colTip, colMid, smoothstep(0.12, 0.55, heat));",
    "    c = mix(c, colCore, smoothstep(0.62, 0.95, heat));",
    "    gl_FragColor = vec4(c * vColor.rgb, mask * vColor.a);",
    "  } else if (kind < 1.5) {",
    "    // === 1: 普通 Alpha 遮挡混合的纯炭黑浓烟柱（#0b0c10，压暗右上塔架凸显火亮）===",
    "    vec2 suv = uv * 2.3 + vec2(seed * 5.1, -uTime * 0.95);",
    "    float n = fbm3(suv);",
    "    float shape = 1.0 - r * 0.95;",
    "    float field = shape + (n - 0.48) * 0.85;",
    "    float mask = smoothstep(0.08, 0.34, field);",
    "    if (mask < 0.02) discard;",
    "    // 炭黑本体 #0b0c10，仅最底部极薄边缘受下层火光微弱反照",
    "    vec3 soot = vec3(0.043, 0.047, 0.063);",
    "    float underLit = smoothstep(0.15, -0.85, uv.y) * smoothstep(0.45, 0.05, field) * vColor.r;",
    "    vec3 c = soot + vec3(0.58, 0.16, 0.02) * underLit * (1.0 - age * 0.8);",
    "    gl_FragColor = vec4(c, mask * vColor.a);",
    "  } else if (kind < 2.5) {",
    "    // === 2: 速度拉伸细长火星（stretched sparks，彻底消除圆形 bokeh）===",
    "    float line = exp(-abs(uv.y) * 7.5) * exp(-uv.x * uv.x * 2.2);",
    "    if (line < 0.04) discard;",
    "    gl_FragColor = vec4(vColor.rgb, line * vColor.a);",
    "  } else {",
    "    // === 3: 碎裂高频水花喷柱（多层高频噪点打碎边缘，消除竖条纱帘感）===",
    "    vec2 wuv1 = vec2(uv.x * 4.2, uv.y * 3.1 - uTime * 3.8) + vec2(seed * 4.3, seed * 2.1);",
    "    vec2 wuv2 = vec2(uv.x * 11.5, uv.y * 9.0 - uTime * 6.4) + vec2(seed * 7.1, -seed * 3.7);",
    "    float nMacro = fbm3(wuv1);",
    "    float nMicro = fbm3(wuv2);",
    "    float droplets = vnoise(uv * 24.0 + vec2(seed * 11.3, -uTime * 8.5));",
    "    float topPinch = mix(0.85, 1.65, clamp(uv.y * 0.5 + 0.5, 0.0, 1.0));",
    "    float env = 1.0 - length(vec2(uv.x * topPinch, uv.y * 0.96));",
    "    float field = env + (nMacro - 0.48) * 0.92 + (nMicro - 0.50) * 0.52;",
    "    float sprayMask = smoothstep(0.16, 0.44, field);",
    "    float edgeBreak = smoothstep(0.28, 0.72, droplets * 0.65 + nMicro * 0.55);",
    "    float mask = sprayMask * mix(edgeBreak, 1.0, smoothstep(0.32, 0.62, field));",
    "    if (mask < 0.04) discard;",
    "    vec3 sprayCol = vColor.rgb * (0.68 + 0.48 * nMicro + 0.25 * droplets);",
    "    gl_FragColor = vec4(sprayCol, mask * vColor.a);",
    "  }",
    "}"
  ].join("\n");

  // =========================================================================
  // 5. 高精度 3D 派珀·阿尔法建模（含瓦楞钢板/锈蚀/舷窗纹理 + 2_1 高精度法兰螺栓管汇 + 4_2 断裂钢梁）
  // =========================================================================
  function buildPiperAlphaMeshes(gl) {
    var colSteelDark = [0.24, 0.28, 0.34];
    var colSteelMid  = [0.36, 0.42, 0.48];
    var colSteelLite = [0.52, 0.58, 0.65];
    var colYellow    = [0.68, 0.48, 0.14];
    var colRedSteel  = [0.52, 0.14, 0.11];
    var colPipe      = [0.58, 0.63, 0.68];
    var colModC      = [0.36, 0.32, 0.28];
    var colHeli      = [0.14, 0.28, 0.20];
    var emDeckLamp   = [3.6, 2.2, 0.75];
    var emHeliGreen  = [0.25, 2.2, 0.72];
    var emHeliWhite  = [1.1, 1.15, 1.2];
    var emRedBeacon  = [4.2, 0.18, 0.10];

    // --- A. 下部 8 腿钢导管架 + X 型交叉钢桁架（matId=1 水线锈蚀）---
    var jb = new MeshBuilder();
    var legXs = [-14.5, -4.8, 4.8, 14.5];
    var legZs = [-6.8, 6.8];
    var yBot = -13.0, yMid = 0.0, yTop = 5.4;

    for (var ix = 0; ix < 4; ix++) {
      for (var iz = 0; iz < 2; iz++) {
        var bx = legXs[ix] * 1.12, bz = legZs[iz] * 1.18;
        var tx = legXs[ix], tz = legZs[iz];
        jb.addStrut([bx, yBot, bz], [tx, yTop, tz], 0.85, 0.70, 14, colSteelDark, null, 1, false);
        jb.addStrut([lerp(bx, tx, 0.56), -2.4, lerp(bz, tz, 0.56)],
                    [lerp(bx, tx, 0.78),  1.9, lerp(bz, tz, 0.78)], 0.94, 0.90, 14, colYellow, null, 1, true);
      }
    }
    var levels = [[yBot + 2.0, yMid], [yMid, yTop - 0.3]];
    for (var lv = 0; lv < levels.length; lv++) {
      var ya = levels[lv][0], yb = levels[lv][1];
      var fa = (ya - yBot) / (yTop - yBot), fb = (yb - yBot) / (yTop - yBot);
      for (var iz2 = 0; iz2 < 2; iz2++) {
        var za = lerp(legZs[iz2] * 1.18, legZs[iz2], fa);
        var zb = lerp(legZs[iz2] * 1.18, legZs[iz2], fb);
        for (var k = 0; k < 3; k++) {
          var xa0 = lerp(legXs[k] * 1.12, legXs[k], fa);
          var xa1 = lerp(legXs[k + 1] * 1.12, legXs[k + 1], fa);
          var xb0 = lerp(legXs[k] * 1.12, legXs[k], fb);
          var xb1 = lerp(legXs[k + 1] * 1.12, legXs[k + 1], fb);
          jb.addStrut([xa0, ya, za], [xa1, ya, za], 0.30, 0.30, 8, colSteelMid, null, 1, false);
          jb.addStrut([xb0, yb, zb], [xb1, yb, zb], 0.32, 0.32, 8, colSteelMid, null, 1, false);
          jb.addStrut([xa0, ya, za], [xb1, yb, zb], 0.25, 0.25, 8, colSteelDark, null, 1, false);
          jb.addStrut([xa1, ya, za], [xb0, yb, zb], 0.25, 0.25, 8, colSteelDark, null, 1, false);
        }
      }
      for (var kx = 0; kx < 4; kx++) {
        var xA = lerp(legXs[kx] * 1.12, legXs[kx], fa);
        var xB = lerp(legXs[kx] * 1.12, legXs[kx], fb);
        var z0a = lerp(-6.8 * 1.18, -6.8, fa), z1a = lerp(6.8 * 1.18, 6.8, fa);
        var z0b = lerp(-6.8 * 1.18, -6.8, fb), z1b = lerp(6.8 * 1.18, 6.8, fb);
        jb.addStrut([xA, ya, z0a], [xA, ya, z1a], 0.26, 0.26, 8, colSteelMid, null, 1, false);
        jb.addStrut([xA, ya, z0a], [xB, yb, z1b], 0.23, 0.23, 8, colSteelDark, null, 1, false);
        jb.addStrut([xA, ya, z1a], [xB, yb, z0b], 0.23, 0.23, 8, colSteelDark, null, 1, false);
      }
    }
    // 三条海底高压立管（带法兰箍环）
    var risers = [[-2.2, colYellow], [-0.8, colPipe], [0.6, colYellow]];
    for (var ri = 0; ri < risers.length; ri++) {
      jb.addStrut([risers[ri][0], -12.0, 5.2], [risers[ri][0], 6.0, 5.2], 0.34, 0.34, 12, risers[ri][1], null, 1, false);
      jb.addFlange([risers[ri][0], 3.2, 5.2], [0, 1, 0], 0.34, 0.54, 0.24, colSteelLite, colYellow);
    }

    // --- B. 主甲板 + A/B/C 生产模块（瓦楞钢板 matId=0）+ 高精度法兰/螺栓/加强筋管汇 ---
    var sb = new MeshBuilder();
    sb.addBox(1.5, 5.6, 0, 34.0, 0.78, 16.2, colSteelDark, null, 1, 0.16);
    sb.addBox(1.5, 8.4, 0, 35.4, 0.68, 16.8, colSteelMid, null, 0, 0.18);
    // 甲板边缘桁架立柱与斜撑
    for (var px = -14.5; px <= 16.5; px += 3.8) {
      sb.addBox(px, 7.0,  7.8, 0.44, 2.6, 0.44, colSteelLite, null, 1, 0.35);
      sb.addBox(px, 7.0, -7.8, 0.44, 2.6, 0.44, colSteelLite, null, 1, 0.35);
    }
    sb.addBox(1.5, 9.25,  8.3, 35.4, 0.16, 0.14, colYellow, null, 1, 0.2);
    sb.addBox(1.5, 9.25, -8.3, 35.4, 0.16, 0.14, colYellow, null, 1, 0.2);

    // C 模块（气体压缩模块：瓦楞钢墙 + 内凹暗缝框架 + 高精度法兰管汇，专供 2_1 近景！）
    sb.addBox(-1.8, 10.6, -0.6, 7.2, 3.8, 11.4, colModC, null, 0, 0.28);
    sb.addBox(-1.8, 12.8, -0.4, 7.6, 0.48, 12.2, colSteelDark, null, 1, 0.22);
    // 暗缝 AO 边框柱（C 模块正面工业钢构骨架）
    sb.addBox(-5.3, 10.6, 5.2, 0.38, 4.0, 0.45, colSteelDark, null, 1, 0.4);
    sb.addBox( 1.7, 10.6, 5.2, 0.38, 4.0, 0.45, colSteelDark, null, 1, 0.4);
    sb.addBox(-1.8, 10.6, 5.2, 0.28, 4.0, 0.32, colSteelDark, null, 1, 0.4);
    // 排气烟囱（16 段光滑圆柱 + 法兰环）
    sb.addStrut([-4.4, 12.8, -3.2], [-4.4, 16.4, -3.2], 0.48, 0.42, 16, colSteelLite, null, 1, true);
    sb.addStrut([-2.6, 12.8, -3.2], [-2.6, 16.4, -3.2], 0.48, 0.42, 16, colSteelLite, null, 1, true);
    sb.addFlange([-4.4, 14.5, -3.2], [0, 1, 0], 0.45, 0.66, 0.22, colSteelDark, colPipe);

    // 【2_1 视觉核心】凝析油泵 A 主管汇 + 双螺栓法兰盘 + 管道加强筋 + 松盖盲法兰！
    sb.addStrut([-4.8, 9.65, 6.4], [1.4, 9.65, 6.4], 0.36, 0.36, 16, colPipe, null, 1, true);
    sb.addStrut([-4.8, 10.85, 5.7], [1.4, 10.85, 5.7], 0.26, 0.26, 16, colSteelMid, null, 1, true);
    // 垂直支管（拆走安全阀后的盲法兰接口）
    sb.addStrut([-3.2, 9.65, 6.4], [-3.2, 11.45, 6.4], 0.30, 0.30, 16, colYellow, null, 1, true);
    // 顶部松盖盲法兰（带 8 颗螺栓圈与暗缝垫圈）
    sb.addFlange([-3.2, 11.45, 6.4], [0, 1, 0], 0.30, 0.56, 0.28, colYellow, colSteelLite);
    // 主管汇左右法兰盘 + 管道加强筋支座
    sb.addFlange([-4.3, 9.65, 6.4], [1, 0, 0], 0.36, 0.62, 0.26, colSteelLite, colYellow);
    sb.addFlange([-1.6, 9.65, 6.4], [1, 0, 0], 0.36, 0.62, 0.26, colSteelLite, colYellow);
    sb.addFlange([ 0.8, 9.65, 6.4], [1, 0, 0], 0.36, 0.62, 0.26, colSteelLite, colYellow);
    // 管道加强筋卡箍（支架落地）
    var clamps = [-3.9, -2.2, -0.3];
    for (var cl = 0; cl < clamps.length; cl++) {
      sb.addBox(clamps[cl], 9.15, 6.4, 0.22, 0.95, 0.86, colSteelDark, null, 1, 0.5);
    }
    // C 模块顶部红色警报灯罩
    sb.addBox(-3.5, 13.45, 5.6, 0.58, 0.58, 0.58, colRedSteel, emRedBeacon, 3);
    // 防火墙（C 与 D 之间）
    sb.addBox(-5.65, 11.0, 0.0, 0.38, 4.6, 13.4, colRedSteel, null, 0, 0.25);

    // B 模块（油气分离模块：16 段卧式压力分离罐 + 法兰封头 + 加强筋鞍座 + 贯通管廊）
    sb.addBox(6.0, 10.2, -1.5, 6.8, 3.0, 10.2, colSteelMid, null, 0, 0.26);
    sb.addStrut([3.0, 12.4, -3.2], [9.0, 12.4, -3.2], 0.85, 0.85, 16, colSteelLite, null, 1, true);
    sb.addStrut([3.0, 12.4,  0.2], [9.0, 12.4,  0.2], 0.85, 0.85, 16, colSteelLite, null, 1, true);
    sb.addStrut([3.0, 10.4,  5.0], [9.0, 10.4,  5.0], 0.65, 0.65, 16, colYellow, null, 1, true);
    // 分离罐加强筋箍环与法兰
    sb.addFlange([4.6, 10.4, 5.0], [1, 0, 0], 0.65, 0.82, 0.22, colSteelDark, colPipe);
    sb.addFlange([7.4, 10.4, 5.0], [1, 0, 0], 0.65, 0.82, 0.22, colSteelDark, colPipe);
    // 贯通 A-B-C 的高架管廊
    for (var pr = 0; pr < 3; pr++) {
      var pz = 2.6 + pr * 1.1;
      sb.addStrut([-5.0, 13.4, pz], [15.0, 13.4, pz], 0.22, 0.22, 10, colPipe, null, 1, false);
    }
    for (var rx = -4.0; rx <= 14.0; rx += 4.5) {
      sb.addStrut([rx, 8.7, 2.0], [rx, 13.8, 2.0], 0.18, 0.18, 8, colSteelDark, null, 1, false);
      sb.addStrut([rx, 8.7, 5.5], [rx, 13.8, 5.5], 0.18, 0.18, 8, colSteelDark, null, 1, false);
      sb.addStrut([rx, 13.7, 1.9], [rx, 13.7, 5.6], 0.18, 0.18, 8, colSteelDark, null, 1, false);
    }

    // A 模块 + 钻井塔
    sb.addBox(13.5, 10.5, 0.0, 6.2, 3.6, 12.2, colSteelDark, null, 0, 0.26);
    var dBase = 2.6, dTop = 0.85, dx0 = 13.5, dz0 = -0.8, dy0 = 12.3, dy1 = 29.8;
    var corners = [[-1, -1], [1, -1], [1, 1], [-1, 1]];
    for (var c = 0; c < 4; c++) {
      sb.addStrut([dx0 + corners[c][0] * dBase, dy0, dz0 + corners[c][1] * dBase],
                  [dx0 + corners[c][0] * dTop,  dy1, dz0 + corners[c][1] * dTop], 0.22, 0.14, 8, colSteelLite, null, 1, false);
    }
    for (var bay = 0; bay < 5; bay++) {
      var f0 = bay / 5, f1 = (bay + 1) / 5;
      var by0 = lerp(dy0, dy1, f0), by1 = lerp(dy0, dy1, f1);
      var r0 = lerp(dBase, dTop, f0), r1 = lerp(dBase, dTop, f1);
      for (var s = 0; s < 4; s++) {
        var c0 = corners[s], c1 = corners[(s + 1) % 4];
        var q0 = [dx0 + c0[0] * r0, by0, dz0 + c0[1] * r0];
        var q1 = [dx0 + c1[0] * r0, by0, dz0 + c1[1] * r0];
        var q2 = [dx0 + c1[0] * r1, by1, dz0 + c1[1] * r1];
        var q3 = [dx0 + c0[0] * r1, by1, dz0 + c0[1] * r1];
        sb.addStrut(q0, q1, 0.11, 0.11, 6, colSteelMid, null, 1, false);
        sb.addStrut(q0, q2, 0.09, 0.09, 6, colSteelMid, null, 1, false);
        sb.addStrut(q1, q3, 0.09, 0.09, 6, colSteelMid, null, 1, false);
      }
    }
    sb.addBox(dx0, dy1 + 0.4, dz0, 2.1, 0.8, 2.1, colYellow, null, 1, 0.3);
    sb.addBox(dx0, dy1 + 1.15, dz0, 0.52, 0.52, 0.52, colRedSteel, emRedBeacon, 3);

    // 两台甲板起重机
    var cranes = [
      { base: [10.5, 8.7, 7.2], tip: [18.8, 20.5, 12.2] },
      { base: [-3.2, 8.7, -7.2], tip: [3.2, 19.6, -13.0] }
    ];
    for (var cr = 0; cr < cranes.length; cr++) {
      var bP = cranes[cr].base, tP = cranes[cr].tip;
      sb.addStrut(bP, [bP[0], bP[1] + 4.4, bP[2]], 0.72, 0.65, 12, colYellow, null, 1, true);
      sb.addBox(bP[0], bP[1] + 5.0, bP[2], 2.1, 1.5, 1.8, colYellow, null, 0, 0.35);
      var piv = [bP[0], bP[1] + 5.2, bP[2]];
      sb.addStrut(piv, tP, 0.24, 0.14, 8, colYellow, null, 1, false);
      sb.addStrut([piv[0], piv[1] + 1.2, piv[2]], tP, 0.08, 0.08, 6, colSteelLite, null, 1, false);
      sb.addStrut(tP, [tP[0], tP[1] - 5.5, tP[2]], 0.05, 0.05, 6, colSteelLite, null, 1, false);
    }

    // 斜伸火炬臂
    var fStartA = [16.8, 9.2, -2.0], fStartB = [16.8, 9.2, 2.0], fStartT = [16.8, 12.2, 0.0];
    var fTip = [34.8, 22.0, 0.0];
    sb.addStrut(fStartA, fTip, 0.24, 0.14, 8, colSteelLite, null, 1, false);
    sb.addStrut(fStartB, fTip, 0.24, 0.14, 8, colSteelLite, null, 1, false);
    sb.addStrut(fStartT, fTip, 0.24, 0.14, 8, colSteelLite, null, 1, false);
    for (var fb = 1; fb <= 5; fb++) {
      var u = fb / 6;
      var pa = [lerp(fStartA[0], fTip[0], u), lerp(fStartA[1], fTip[1], u), lerp(fStartA[2], fTip[2], u)];
      var pb = [lerp(fStartB[0], fTip[0], u), lerp(fStartB[1], fTip[1], u), lerp(fStartB[2], fTip[2], u)];
      var pt = [lerp(fStartT[0], fTip[0], u), lerp(fStartT[1], fTip[1], u), lerp(fStartT[2], fTip[2], u)];
      sb.addStrut(pa, pb, 0.10, 0.10, 6, colSteelMid, null, 1, false);
      sb.addStrut(pa, pt, 0.10, 0.10, 6, colSteelMid, null, 1, false);
      sb.addStrut(pb, pt, 0.10, 0.10, 6, colSteelMid, null, 1, false);
    }
    sb.addStrut(fTip, [fTip[0] + 0.6, fTip[1] + 1.5, fTip[2]], 0.28, 0.22, 10, colSteelDark, null, 1, true);

    // 平台局域暖琥珀钠灯灯珠
    var lamps = [
      [-4.8, 12.6, 6.8], [0.5, 12.6, 6.8], [6.2, 12.2, 6.8], [12.8, 12.6, 6.8],
      [-4.8, 12.6, -6.8], [6.2, 12.2, -6.8], [12.8, 12.6, -6.8]
    ];
    for (var lm = 0; lm < lamps.length; lm++) {
      sb.addBox(lamps[lm][0], lamps[lm][1], lamps[lm][2], 0.72, 0.28, 0.28, colYellow, emDeckLamp, 3);
    }

    // --- C. D 生活模块（采用程序化内凹窗框舷窗贴图 matId=2！）+ 停机坪（圆圈+H）---
    var db = new MeshBuilder();
    // D 模块主体（四面 UV 严格映射到 texWindow，展现内凹窗框与随机冷暖亮暗舷窗！）
    db.addBox(-10.8, 12.25, 0.0, 9.0, 7.1, 13.6, [0.85, 0.90, 0.96], null, 2, 0.115);
    // 顶部设备舱与通讯桅杆
    db.addBox(-10.8, 16.3, 0.0, 6.2, 1.0, 8.6, colSteelDark, null, 0, 0.22);
    db.addStrut([-9.5, 16.8, -2.0], [-9.5, 22.0, -2.0], 0.16, 0.10, 8, colSteelLite, null, 1, false);
    db.addBox(-9.5, 22.3, -2.0, 0.45, 0.45, 0.45, colRedSteel, emRedBeacon, 3);

    // 悬挑直升机停机坪（西侧 x = -19.8, y = 16.2）
    var hx = -19.8, hy = 16.2, hz = 0.0, hr = 5.0;
    db.addBox(hx, hy, hz, hr * 2.0, 0.45, hr * 2.0, colHeli, null, 0, 0.20);
    db.addStrut([-15.2, 9.5, -4.0], [hx - 2.8, hy - 0.2, -3.6], 0.28, 0.22, 8, colSteelLite, null, 1, false);
    db.addStrut([-15.2, 9.5,  4.0], [hx - 2.8, hy - 0.2,  3.6], 0.28, 0.22, 8, colSteelLite, null, 1, false);
    var topY = hy + 0.28;
    var segC = 24;
    for (var ci = 0; ci < segC; ci++) {
      var a0 = (ci / segC) * Math.PI * 2, a1 = ((ci + 1) / segC) * Math.PI * 2;
      db.addStrut([hx + Math.cos(a0) * 3.7, topY, hz + Math.sin(a0) * 3.7],
                  [hx + Math.cos(a1) * 3.7, topY, hz + Math.sin(a1) * 3.7],
                  0.14, 0.14, 6, [0.95, 0.78, 0.2], [1.2, 0.92, 0.2], 3, false);
    }
    db.addBox(hx - 1.25, topY, hz, 0.42, 0.10, 3.8, [1, 1, 1], emHeliWhite, 3);
    db.addBox(hx + 1.25, topY, hz, 0.42, 0.10, 3.8, [1, 1, 1], emHeliWhite, 3);
    db.addBox(hx,        topY, hz, 2.50, 0.10, 0.42, [1, 1, 1], emHeliWhite, 3);
    for (var hl = 0; hl < 8; hl++) {
      var ha = (hl / 8) * Math.PI * 2;
      db.addBox(hx + Math.cos(ha) * 4.7, topY + 0.12, hz + Math.sin(ha) * 4.7,
                0.34, 0.26, 0.34, [0.3, 1.0, 0.5], emHeliGreen, 3);
    }

    // --- D. 4_2 坍塌专用断裂钢梁与扭曲桁架（D 模块滑落后在西侧切口暴露）---
    var bb = new MeshBuilder();
    var brokenBeams = [
      [[-5.8, 8.6,  5.5], [-10.4, 6.2,  6.2]],
      [[-5.8, 8.6,  1.2], [-11.2, 5.1,  0.5]],
      [[-5.8, 8.6, -3.6], [ -9.8, 6.8, -4.4]],
      [[-5.8, 5.8,  4.2], [-10.8, 3.2,  4.9]],
      [[-5.8, 5.8, -2.5], [-10.2, 3.8, -1.8]],
      [[-5.8, 12.6, 2.8], [ -8.9, 10.9, 3.4]]
    ];
    for (var bi = 0; bi < brokenBeams.length; bi++) {
      bb.addStrut(brokenBeams[bi][0], brokenBeams[bi][1], 0.26, 0.18, 6, colSteelDark, null, 1, true);
    }

    return {
      jacket: jb.upload(gl),
      superstructure: sb.upload(gl),
      moduleD: db.upload(gl),
      brokenBeams: bb.upload(gl),
      flareTip: [fTip[0] + 0.6, fTip[1] + 1.8, fTip[2]]
    };
  }

  function buildOceanMesh(gl) {
    var N = 112;
    var span = 460.0;
    var verts = [];
    var indices = [];
    for (var iz = 0; iz <= N; iz++) {
      var vz = (iz / N) * 2.0 - 1.0;
      var z = Math.sign(vz) * Math.pow(Math.abs(vz), 1.42) * (span * 0.5);
      for (var ix = 0; ix <= N; ix++) {
        var vx = (ix / N) * 2.0 - 1.0;
        var x = Math.sign(vx) * Math.pow(Math.abs(vx), 1.42) * (span * 0.5);
        verts.push(x, z);
      }
    }
    var stride = N + 1;
    for (var j = 0; j < N; j++) {
      for (var i = 0; i < N; i++) {
        var i0 = j * stride + i;
        var i1 = i0 + 1;
        var i2 = i0 + stride;
        var i3 = i2 + 1;
        indices.push(i0, i2, i1, i1, i2, i3);
      }
    }
    var vb = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, vb);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(verts), gl.STATIC_DRAW);
    var ib = gl.createBuffer();
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(indices), gl.STATIC_DRAW);
    return { vbo: vb, ibo: ib, indexCount: indices.length };
  }

  // =========================================================================
  // 6. 广告牌 Quad 粒子生成器（FBM 撕裂火舌 + Alpha 纯黑浓烟 + 拉伸火星 + 垂直水花喷柱）
  // =========================================================================
  function pushQuadBillboard(out, center, rightVec, upVec, wHalf, hHalf, col, seed, kind, age) {
    var rx = rightVec[0] * wHalf, ry = rightVec[1] * wHalf, rz = rightVec[2] * wHalf;
    var ux = upVec[0] * hHalf,    uy = upVec[1] * hHalf,    uz = upVec[2] * hHalf;
    var p0 = [center[0] - rx - ux, center[1] - ry - uy, center[2] - rz - uz];
    var p1 = [center[0] + rx - ux, center[1] + ry - uy, center[2] + rz - uz];
    var p2 = [center[0] + rx + ux, center[1] + ry + uy, center[2] + rz + uz];
    var p3 = [center[0] - rx + ux, center[1] - ry + uy, center[2] - rz + uz];
    // 2 triangles × 3 verts × 12 floats = pos(3) + corner(2) + color(4) + meta(3)
    var r = col[0], g = col[1], b = col[2], a = col[3];
    out.push(
      p0[0], p0[1], p0[2], -1, -1, r, g, b, a, seed, kind, age,
      p1[0], p1[1], p1[2],  1, -1, r, g, b, a, seed, kind, age,
      p2[0], p2[1], p2[2],  1,  1, r, g, b, a, seed, kind, age,
      p0[0], p0[1], p0[2], -1, -1, r, g, b, a, seed, kind, age,
      p2[0], p2[1], p2[2],  1,  1, r, g, b, a, seed, kind, age,
      p3[0], p3[1], p3[2], -1,  1, r, g, b, a, seed, kind, age
    );
  }

  function buildVolumetricParticles(tSec, cam, flareTip, fireLevel, blastAge, smokeLevel, spreadLevel, splashLevel) {
    var fireVerts = [];   // additive: FBM torn flames + stretched sparks
    var smokeVerts = [];  // alpha occlusion: deep charcoal-black smoke (#0b0c10) + water splash plumes
    var R = cam.right, U = cam.up;

    // 1. 随风拉扯的火炬尾焰（多段向右后方拉扯的 FBM 撕裂火舌，告别小圆滴）
    var flareAlive = clamp(1.0 - smoothstep(56.5, 61.5, tSec), 0.15, 1.0);
    for (var f = 0; f < 14; f++) {
      var seed = f * 11.3 + 2.1;
      var lf = (tSec * (1.8 + hash11(seed) * 0.7) + hash11(seed + 4.2)) % 1.0;
      var windX = lf * 7.8 + Math.sin(tSec * 9.0 + f) * 0.65 * lf;
      var riseY = lf * 3.2 - lf * lf * 0.8;
      var driftZ = -lf * 2.2 + (hash11(seed + 8.1) - 0.5) * 0.9 * lf;
      var pos = [flareTip[0] + windX, flareTip[1] + riseY, flareTip[2] + driftZ];
      var wh = (1.1 + (1.0 - lf) * 1.45) * flareAlive;
      var hh = (1.6 + (1.0 - lf) * 2.1) * flareAlive;
      pushQuadBillboard(fireVerts, pos, R, U, wh, hh, [1.0, 0.92, 0.82, (1.0 - lf) * 0.95 * flareAlive], seed, 0, lf);
    }

    // 2. 爆炸与蔓延大火（00:34.5–00:42.9 严格分三步逐块起火：①泵区喷火 -> ②C压缩模块爆燃 -> ③控制室断电，不糊全屏！）
    if (fireLevel > 0.01) {
      var isSeqPhase = (tSec >= 34.5 && tSec < 43.0);
      var stage2On = smoothstep(36.2, 37.4, tSec);
      var centers = isSeqPhase ? [
        [-3.2, 11.4, 6.2, 0.85],                         // ① 泵 A 阀口先喷火
        [-1.6, 11.8, 0.2, 0.95 * stage2On]               // ② 相邻 C 气体压缩模块随后爆燃扩张
      ] : [
        [-2.0, 11.2, 2.0, 1.0],
        [ 1.2, 11.8, -0.8, 0.82 * spreadLevel],
        [ 6.2, 11.4,  2.2, 0.88 * spreadLevel],
        [11.2, 12.2,  0.2, 0.72 * spreadLevel]
      ];

      // 2a) 顶部纯炭黑浓烟柱（Alpha 遮挡混合，斜俯视阶段收束体量避免糊住模块层次）
      var smokeScale = isSeqPhase ? 0.62 : 1.0;
      for (var ci = 0; ci < centers.length; ci++) {
        var c = centers[ci];
        var str = c[3] * fireLevel;
        if (str <= 0.02) continue;
        var nSmoke = isSeqPhase ? 22 : (ci === 0 ? 42 : 20);
        for (var sm = 0; sm < nSmoke; sm++) {
          var ss = ci * 200 + sm * 19.7;
          var sl = (tSec * (0.20 + hash11(ss) * 0.14) + hash11(ss + 3.1)) % 1.0;
          var sx = c[0] + (hash11(ss + 6.7) - 0.35) * (3.5 + sl * 9.0) * smokeScale + sl * 12.0 * smokeScale;
          var sy = c[1] + 4.5 + sl * 24.0 * smokeScale;
          var sz = c[2] + (hash11(ss + 11.3) - 0.5) * (3.5 + sl * 8.0) * smokeScale - sl * 3.5;
          var sRad = (3.2 + sl * 7.8) * smokeScale * (0.8 + 0.3 * smokeLevel);
          var alpha = Math.sin(sl * Math.PI) * 0.88 * clamp(smokeLevel, 0.35, 1.0) * clamp(str, 0.5, 1.0);
          pushQuadBillboard(smokeVerts, [sx, sy, sz], R, U, sRad * 1.12, sRad, [fireLevel, 0, 0, alpha], ss, 1, sl);
        }
      }

      // 2b) 底部小面积白炽核心 + 中层 FBM 撕裂橙红火舌（斜俯视阶段精准局限在泵区与 C 模块）
      if (blastAge >= 0 && blastAge < 3.2) {
        var burst = Math.exp(-blastAge * 0.75);
        for (var b = 0; b < 18; b++) {
          var bs = b * 17.3 + 4.1;
          var ang = hash11(bs) * Math.PI * 2;
          var rad = Math.pow(blastAge + 0.05, 0.52) * (1.8 + hash11(bs + 3.3) * 3.6);
          var bx = -2.8 + Math.cos(ang) * rad;
          var by = 11.4 + Math.abs(Math.sin(ang)) * rad * 0.75 + blastAge * 1.8;
          var bz =  4.8 + Math.sin(ang) * rad * 0.6;
          var bw = (1.8 + hash11(bs + 7.1) * 2.2) * (0.65 + 0.45 * burst);
          var bh = bw * 1.38;
          pushQuadBillboard(fireVerts, [bx, by, bz], R, U, bw, bh, [1.0, 0.95, 0.88, clamp(0.92 * burst + 0.22, 0, 1)], bs, 0, clamp(blastAge * 0.25, 0, 0.7));
        }
      }
      var flameScale = isSeqPhase ? 0.68 : 1.0;
      for (var fi = 0; fi < centers.length; fi++) {
        var fc = centers[fi];
        var fstr = fc[3] * fireLevel;
        if (fstr <= 0.02) continue;
        var nFlame = isSeqPhase ? 22 : (fi === 0 ? 32 : 16);
        for (var k = 0; k < nFlame; k++) {
          var ks = fi * 150 + k * 13.9;
          var lf2 = (tSec * (0.68 + hash11(ks) * 0.52) + hash11(ks + 2.9)) % 1.0;
          var fx = fc[0] + (hash11(ks + 5.1) - 0.5) * 3.6 * flameScale * (0.5 + lf2) + lf2 * 2.6 * flameScale;
          var fy = fc[1] + lf2 * (9.5 + 3.5 * fstr) * flameScale;
          var fz = fc[2] + (hash11(ks + 9.3) - 0.5) * 3.4 * flameScale * (0.5 + lf2);
          var fw = (1.8 + (1.0 - lf2) * 2.6) * flameScale * (0.72 + 0.3 * fstr);
          var fh = fw * 1.55;
          pushQuadBillboard(fireVerts, [fx, fy, fz], R, U, fw, fh, [1.0, 0.92, 0.80, (1.0 - lf2) * 0.88 * fstr], ks, 0, lf2);
        }
      }

      // 2c) 速度拉伸细长火星（沿运动速度方向拉伸的纤细亮条）
      for (var sp = 0; sp < 52; sp++) {
        var sps = sp * 29.7 + 7.3;
        var slf = (tSec * (1.1 + hash11(sps) * 0.8) + hash11(sps + 1.9)) % 1.0;
        var aSp = hash11(sps + 3.9) * Math.PI * 2;
        var spdH = 12.0 + hash11(sps + 6.1) * 18.0;
        var spdY = 14.0 + hash11(sps + 8.3) * 14.0;
        var vx = Math.cos(aSp) * spdH + 6.0;
        var vy = spdY - 18.0 * slf;
        var vz = Math.sin(aSp) * spdH;
        var vl = Math.hypot(vx, vy, vz) || 1;
        var dir = [vx / vl, vy / vl, vz / vl];
        // 垂直于速度与视线的细边向量
        var sideX = dir[1] * cam.fwd[2] - dir[2] * cam.fwd[1];
        var sideY = dir[2] * cam.fwd[0] - dir[0] * cam.fwd[2];
        var sideZ = dir[0] * cam.fwd[1] - dir[1] * cam.fwd[0];
        var sideL = Math.hypot(sideX, sideY, sideZ) || 1;
        var side = [sideX / sideL, sideY / sideL, sideZ / sideL];

        var spx = -1.8 + vx * slf * 0.85;
        var spy = 11.4 + spdY * slf * 0.72 - 7.5 * slf * slf;
        var spz =  1.8 + vz * slf * 0.85;
        var streakLen = 0.75 + hash11(sps + 12.1) * 1.15;
        pushQuadBillboard(fireVerts, [spx, spy, spz], dir, side, streakLen, 0.085, [1.0, 0.72, 0.25, (1.0 - slf) * 0.95 * fireLevel], sps, 2, slf);
      }
    }

    // 3. 4_2 终局沉海低位暗蓝白雾化浪花（贴近水线横向翻涌，绝不竖直遮挡停机坪 H 标）
    if (splashLevel > 0.02) {
      for (var w = 0; w < 26; w++) {
        var ws = w * 23.1 + 8.9;
        var wlf = (tSec * (0.85 + hash11(ws) * 0.55) + hash11(ws + 2.7)) % 1.0;
        var wx = -15.5 + (hash11(ws + 4.3) - 0.5) * 12.0 + (hash11(ws + 1.1) - 0.5) * wlf * 4.0;
        var wz = (hash11(ws + 6.9) - 0.5) * 11.0;
        var wy = 0.25 + wlf * 3.2 - wlf * wlf * 1.8;
        var ww = (2.2 + wlf * 2.8) * (0.70 + 0.45 * splashLevel);
        var wh = ww * 0.72;
        var wa = Math.sin(wlf * Math.PI) * 0.44 * splashLevel;
        pushQuadBillboard(smokeVerts, [wx, wy, wz], R, U, ww, wh, [0.34, 0.46, 0.58, wa], ws, 3, wlf);
      }
    }

    return {
      smoke: new Float32Array(smokeVerts),
      smokeCount: smokeVerts.length / 12,
      fire: new Float32Array(fireVerts),
      fireCount: fireVerts.length / 12
    };
  }

  // =========================================================================
  // 7. 派珀·阿尔法 81s 电影级 3D 场景控制器（renderAt(tSec, mode)）
  // =========================================================================
  function createPiperAlphaScene(opts) {
    opts = opts || {};
    var width = opts.width || 1920;
    var height = opts.height || 1080;
    var canvas = document.createElement("canvas");
    canvas.width = width;
    canvas.height = height;

    var gl = canvas.getContext("webgl", {
      alpha: false, antialias: true, depth: true, preserveDrawingBuffer: true
    }) || canvas.getContext("experimental-webgl", {
      alpha: false, antialias: true, depth: true, preserveDrawingBuffer: true
    });
    if (!gl) throw new Error("WebGL1 context unavailable");

    var skyProg = createProgram(gl, SKY_VS, SKY_FS);
    var solidProg = createProgram(gl, SOLID_VS, SOLID_FS);
    var oceanProg = createProgram(gl, OCEAN_VS, OCEAN_FS);
    var bbProg = createProgram(gl, BILLBOARD_VS, BILLBOARD_FS);

    var texSteel = createCorrugatedSteelTexture(gl);
    var texRust = createRustWeatherTexture(gl);
    var texWindow = createCabinWindowTexture(gl);

    var skyBuf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, skyBuf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);

    var rig = buildPiperAlphaMeshes(gl);
    var ocean = buildOceanMesh(gl);
    var bbBuf = gl.createBuffer();

    var locSky = {
      aPos: gl.getAttribLocation(skyProg, "aPos"),
      uFireGlow: gl.getUniformLocation(skyProg, "uFireGlow"),
      uAlarmGlow: gl.getUniformLocation(skyProg, "uAlarmGlow"),
      uTime: gl.getUniformLocation(skyProg, "uTime")
    };
    var locSolid = {
      aPos: gl.getAttribLocation(solidProg, "aPos"),
      aNormal: gl.getAttribLocation(solidProg, "aNormal"),
      aColor: gl.getAttribLocation(solidProg, "aColor"),
      aEmissive: gl.getAttribLocation(solidProg, "aEmissive"),
      aUv: gl.getAttribLocation(solidProg, "aUv"),
      aMatId: gl.getAttribLocation(solidProg, "aMatId"),
      uMVP: gl.getUniformLocation(solidProg, "uMVP"),
      uModel: gl.getUniformLocation(solidProg, "uModel"),
      uCamPos: gl.getUniformLocation(solidProg, "uCamPos"),
      uFogColor: gl.getUniformLocation(solidProg, "uFogColor"),
      uFogDensity: gl.getUniformLocation(solidProg, "uFogDensity"),
      uTime: gl.getUniformLocation(solidProg, "uTime"),
      uWindowFlicker: gl.getUniformLocation(solidProg, "uWindowFlicker"),
      uTexSteel: gl.getUniformLocation(solidProg, "uTexSteel"),
      uTexRust: gl.getUniformLocation(solidProg, "uTexRust"),
      uTexWindow: gl.getUniformLocation(solidProg, "uTexWindow"),
      uLightPos: gl.getUniformLocation(solidProg, "uLightPos"),
      uLightCol: gl.getUniformLocation(solidProg, "uLightCol"),
      uLightRadius: gl.getUniformLocation(solidProg, "uLightRadius"),
      uLightDecay: gl.getUniformLocation(solidProg, "uLightDecay")
    };
    var locOcean = {
      aGrid: gl.getAttribLocation(oceanProg, "aGrid"),
      uVP: gl.getUniformLocation(oceanProg, "uVP"),
      uTime: gl.getUniformLocation(oceanProg, "uTime"),
      uWaveScale: gl.getUniformLocation(oceanProg, "uWaveScale"),
      uCamPos: gl.getUniformLocation(oceanProg, "uCamPos"),
      uFogColor: gl.getUniformLocation(oceanProg, "uFogColor"),
      uFogDensity: gl.getUniformLocation(oceanProg, "uFogDensity"),
      uShowLegs: gl.getUniformLocation(oceanProg, "uShowLegs"),
      uLightPos: gl.getUniformLocation(oceanProg, "uLightPos"),
      uLightCol: gl.getUniformLocation(oceanProg, "uLightCol"),
      uLightRadius: gl.getUniformLocation(oceanProg, "uLightRadius"),
      uLightDecay: gl.getUniformLocation(oceanProg, "uLightDecay")
    };
    var locBB = {
      aPos: gl.getAttribLocation(bbProg, "aPos"),
      aCorner: gl.getAttribLocation(bbProg, "aCorner"),
      aColor: gl.getAttribLocation(bbProg, "aColor"),
      aMeta: gl.getAttribLocation(bbProg, "aMeta"),
      uVP: gl.getUniformLocation(bbProg, "uVP"),
      uTime: gl.getUniformLocation(bbProg, "uTime")
    };

    function screenShake3D(dt, amp) {
      if (dt < 0 || dt > 0.28) return [0, 0, 0];
      var d = Math.exp(-dt * 13.5) * amp;
      return [
        Math.sin(dt * 165.0) * d,
        Math.cos(dt * 218.0 + 0.7) * d * 0.8,
        Math.sin(dt * 143.0 + 1.4) * d * 0.6
      ];
    }

    function drawSolidMesh(mesh, modelMat, vpMat) {
      var mvp = Mat4.multiply(vpMat, modelMat);
      gl.uniformMatrix4fv(locSolid.uModel, false, modelMat);
      gl.uniformMatrix4fv(locSolid.uMVP, false, mvp);
      gl.bindBuffer(gl.ARRAY_BUFFER, mesh.buffer);
      var stride = 15 * 4;
      gl.enableVertexAttribArray(locSolid.aPos);
      gl.vertexAttribPointer(locSolid.aPos, 3, gl.FLOAT, false, stride, 0);
      gl.enableVertexAttribArray(locSolid.aNormal);
      gl.vertexAttribPointer(locSolid.aNormal, 3, gl.FLOAT, false, stride, 12);
      gl.enableVertexAttribArray(locSolid.aColor);
      gl.vertexAttribPointer(locSolid.aColor, 3, gl.FLOAT, false, stride, 24);
      gl.enableVertexAttribArray(locSolid.aEmissive);
      gl.vertexAttribPointer(locSolid.aEmissive, 3, gl.FLOAT, false, stride, 36);
      gl.enableVertexAttribArray(locSolid.aUv);
      gl.vertexAttribPointer(locSolid.aUv, 2, gl.FLOAT, false, stride, 48);
      gl.enableVertexAttribArray(locSolid.aMatId);
      gl.vertexAttribPointer(locSolid.aMatId, 1, gl.FLOAT, false, stride, 56);
      gl.drawArrays(gl.TRIANGLES, 0, mesh.count);
      gl.disableVertexAttribArray(locSolid.aPos);
      gl.disableVertexAttribArray(locSolid.aNormal);
      gl.disableVertexAttribArray(locSolid.aColor);
      gl.disableVertexAttribArray(locSolid.aEmissive);
      gl.disableVertexAttribArray(locSolid.aUv);
      gl.disableVertexAttribArray(locSolid.aMatId);
    }

    function drawBillboards(arr, vertCount, vpMat, vpTime, additive) {
      if (vertCount <= 0) return;
      gl.useProgram(bbProg);
      gl.uniformMatrix4fv(locBB.uVP, false, vpMat);
      gl.uniform1f(locBB.uTime, vpTime);
      gl.bindBuffer(gl.ARRAY_BUFFER, bbBuf);
      gl.bufferData(gl.ARRAY_BUFFER, arr, gl.DYNAMIC_DRAW);
      var stride = 12 * 4;
      gl.enableVertexAttribArray(locBB.aPos);
      gl.vertexAttribPointer(locBB.aPos, 3, gl.FLOAT, false, stride, 0);
      gl.enableVertexAttribArray(locBB.aCorner);
      gl.vertexAttribPointer(locBB.aCorner, 2, gl.FLOAT, false, stride, 12);
      gl.enableVertexAttribArray(locBB.aColor);
      gl.vertexAttribPointer(locBB.aColor, 4, gl.FLOAT, false, stride, 20);
      gl.enableVertexAttribArray(locBB.aMeta);
      gl.vertexAttribPointer(locBB.aMeta, 3, gl.FLOAT, false, stride, 36);

      gl.depthMask(false);
      gl.enable(gl.BLEND);
      if (additive) {
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE);
      } else {
        gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA);
      }
      gl.drawArrays(gl.TRIANGLES, 0, vertCount);
      gl.disable(gl.BLEND);
      gl.depthMask(true);
      gl.disableVertexAttribArray(locBB.aPos);
      gl.disableVertexAttribArray(locBB.aCorner);
      gl.disableVertexAttribArray(locBB.aColor);
      gl.disableVertexAttribArray(locBB.aMeta);
    }

    var lastVP = null;
    function projectPoint(wp) {
      if (!lastVP) return { x: width * 0.5, y: height * 0.5, z: 0.5, visible: false };
      var m = lastVP;
      var x = wp[0], y = wp[1], z = wp[2];
      var cx = m[0] * x + m[4] * y + m[8]  * z + m[12];
      var cy = m[1] * x + m[5] * y + m[9]  * z + m[13];
      var cz = m[2] * x + m[6] * y + m[10] * z + m[14];
      var cw = m[3] * x + m[7] * y + m[11] * z + m[15];
      if (cw <= 0.001) return { x: -999, y: -999, z: 2, visible: false };
      var ndcX = cx / cw, ndcY = cy / cw;
      return {
        x: (ndcX * 0.5 + 0.5) * width,
        y: (0.5 - ndcY * 0.5) * height,
        z: cz / cw,
        visible: true
      };
    }

    function renderAt(tSec, mode) {
      gl.viewport(0, 0, width, height);
      gl.clearColor(0.015, 0.032, 0.058, 1.0);
      gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

      var calmEnding = (mode === "calm_sea");
      var eye, target, fovDeg = 45.0;

      if (calmEnding) {
        var angE = 0.25 + (tSec - 63.5) * 0.015;
        eye = [Math.sin(angE) * 56, 8.5, Math.cos(angE) * 56];
        target = [0, 1.8, -36.0];
        fovDeg = 44.0;
      } else if (tSec < 13.835) {
        // 1_1（00:00–00:13.835）：贴近海面低机位 3/4 斜仰拍（FOV 45°），拉出钢铁巨物压迫感
        var u1 = clamp(tSec / 11.2, 0, 1);
        var orbitAng = lerp(-0.56, 0.08, smoothstep(0, 1, u1));
        var dist1 = lerp(42.0, 36.0, u1);
        var eOrbit = [Math.sin(orbitAng) * dist1 - 2.0, lerp(3.8, 5.4, u1), Math.cos(orbitAng) * dist1];
        var tOrbit = [2.0, 13.5, 0.0]; // 斜仰拍抬高视线中心，凸显导管架与钻塔高耸感
        var uPush = smoothstep(11.0, 13.835, tSec);
        eye = [lerp(eOrbit[0], -5.2, uPush), lerp(eOrbit[1], 10.6, uPush), lerp(eOrbit[2], 16.5, uPush)];
        target = [lerp(tOrbit[0], -3.0, uPush), lerp(tOrbit[1], 10.8, uPush), lerp(tOrbit[2], 5.4, uPush)];
      } else if (tSec < 27.040) {
        // 2_1（00:13.835–00:27.040）：斜侧特写紧盯 C 模块高精度法兰/螺栓圈/加强筋管汇 + 局部红光频闪
        var u2 = smoothstep(13.835, 27.040, tSec);
        eye = [lerp(-5.2, -6.4, u2), lerp(10.6, 11.2, u2), lerp(16.5, 12.6, u2)];
        target = [lerp(-3.0, -2.6, u2), lerp(10.8, 10.6, u2), lerp(5.4, 5.6, u2)];
        fovDeg = 42.0;
      } else if (tSec < 42.988) {
        // 3_1（00:34.5–00:42.988 · 斜俯视剖面层）：爆炸瞬间镜头拉高至 ~40° 斜俯视，让 D/C/B/A 模块层次分明
        var uOblique = smoothstep(34.5, 42.988, tSec);
        eye = [
          lerp(-14.0, -18.5, uOblique),
          lerp(33.5, 36.5, uOblique),
          lerp(37.0, 39.5, uOblique)
        ];
        target = [-1.5, 10.8, 0.5];
        fovDeg = 42.0;
      } else if (tSec < 55.0) {
        // 4_1 / 4_2 前段（宏观海图由 2D 接管，3D 保持稳定）
        eye = [-18.5, 36.5, 39.5];
        target = [-1.5, 10.8, 0.5];
        fovDeg = 42.0;
      } else {
        // 终局沉海（00:55.0–01:01.535 · 23:50）：急速切回低角度 3D 夜海，凝视左侧 D 生活模块与停机坪倾斜沉海
        var u5 = smoothstep(55.0, 61.535, tSec);
        eye = [lerp(-24.0, -33.0, u5), lerp(8.2, 6.0, u5), lerp(39.0, 34.5, u5)];
        target = [lerp(-7.5, -11.5, u5), lerp(11.5, 8.8, u5), 0.0];
        fovDeg = 45.0;
      }

      // 200ms 衰减震屏
      var sh = [0, 0, 0];
      if (!calmEnding) {
        var shakes = [
          screenShake3D(tSec - 0.0, 0.45),
          screenShake3D(tSec - 34.5, 1.65),
          screenShake3D(tSec - 34.88, 1.05),
          screenShake3D(tSec - 43.2, 1.25),
          screenShake3D(tSec - 50.5, 1.35)
        ];
        for (var si = 0; si < shakes.length; si++) {
          sh[0] += shakes[si][0]; sh[1] += shakes[si][1]; sh[2] += shakes[si][2];
        }
      }
      eye = [eye[0] + sh[0], eye[1] + sh[1], eye[2] + sh[2]];
      target = [target[0] + sh[0] * 0.35, target[1] + sh[1] * 0.35, target[2] + sh[2] * 0.35];

      var proj = Mat4.perspective(fovDeg * Math.PI / 180, width / height, 0.5, 440.0);
      var cam = Mat4.lookAt(eye, target, [0, 1, 0]);
      var vp = Mat4.multiply(proj, cam.mat);
      lastVP = vp;

      // 严控冷暖极比光照（不打粉白平光！）
      var alarmActive = !calmEnding && (tSec >= 13.8 && tSec < 34.6);
      var alarmRate = tSec >= 27.0 ? 15.0 : 7.0;
      var alarmPulse = alarmActive ? (0.35 + 0.65 * Math.pow(Math.max(0, Math.sin(tSec * alarmRate)), 2.0)) : 0.0;
      var blastAge = tSec - 34.5;
      var fireLevel = (!calmEnding && tSec >= 34.5) ? clamp(0.95 + 0.55 * Math.exp(-blastAge * 0.55), 0.78, 1.50) : 0.0;
      var spreadLevel = (!calmEnding && tSec >= 43.0) ? smoothstep(43.0, 50.5, tSec) : 0.0;
      var smokeLevel = (!calmEnding && tSec >= 34.55) ? smoothstep(34.55, 36.2, tSec) : 0.0;
      var flicker = 0.88 + 0.12 * Math.sin(tSec * 21.3) * Math.cos(tSec * 12.7);
      var slipP = (!calmEnding && tSec >= 55.0) ? smoothstep(55.0, 61.4, tSec) : 0.0;
      var splashLevel = smoothstep(0.10, 0.45, slipP);
      // 22:00 ③ 控制室失效（37.6s 起 D 模块窗灯骤灭变黑）；沉海阶段保持暗熄闪烁
      var winBlackout = (!calmEnding && tSec >= 37.6 && tSec < 55.0) ? 1.0 : slipP;

      // 4 盏局域高衰减点光源（爆炸点 #ff6a18 = [1.0, 0.415, 0.094], decay = 2.2）
      var lightPos = new Float32Array([
        -1.5, 14.5,  7.2,                                        // 0: 局域暖琥珀钠灯
        rig.flareTip[0] + 3.5, rig.flareTip[1] + 2.2, rig.flareTip[2], // 1: 火炬尾焰
        -3.5, 13.4,  6.1,                                        // 2: C 模块深红报警灯（强衰减局域红光）
        -1.8, 13.5 + Math.sin(tSec * 9.0) * 0.5, 2.2             // 3: 爆炸橙红点光 (#ff6a18, decay 2.2)
      ]);
      var deckWarm = calmEnding ? 0.0 : clamp(1.0 - smoothstep(53.0, 61.5, tSec), 0.18, 1.0);
      var fireStr = fireLevel * flicker;
      var lightCol = new Float32Array([
        1.15 * deckWarm,  0.62 * deckWarm, 0.20 * deckWarm,      // 暖琥珀钠灯（压暗避免发粉）
        2.80 * deckWarm,  1.05 * deckWarm, 0.16 * deckWarm,      // 火炬尾焰
        3.20 * alarmPulse, 0.05 * alarmPulse, 0.03 * alarmPulse, // 深红警报（纯红不泛白粉）
        8.80 * fireStr,   3.65 * fireStr,  0.82 * fireStr        // #ff6a18 爆炸橙红火光
      ]);
      var lightRadius = new Float32Array([
        14.0,
        20.0,
        8.5,
        24.0 + 10.0 * smoothstep(34.5, 35.5, tSec)
      ]);
      var lightDecay = new Float32Array([2.2, 2.0, 2.4, 2.2]);

      // FogExp2 #0c1726 对应线性雾色
      var fogCol = [0.008, 0.019, 0.038];
      var fogDensity = calmEnding ? 0.0110 : 0.0076;

      // 1) 深夜雾气天空
      gl.disable(gl.DEPTH_TEST);
      gl.useProgram(skyProg);
      gl.uniform1f(locSky.uFireGlow, fireLevel);
      gl.uniform1f(locSky.uAlarmGlow, alarmPulse);
      gl.uniform1f(locSky.uTime, tSec);
      gl.bindBuffer(gl.ARRAY_BUFFER, skyBuf);
      gl.enableVertexAttribArray(locSky.aPos);
      gl.vertexAttribPointer(locSky.aPos, 2, gl.FLOAT, false, 0, 0);
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      gl.disableVertexAttribArray(locSky.aPos);

      // 2) Gerstner + 3 层 FBM 高频碎光海面 + 腿部白沫
      gl.enable(gl.DEPTH_TEST);
      gl.depthFunc(gl.LEQUAL);
      gl.useProgram(oceanProg);
      gl.uniformMatrix4fv(locOcean.uVP, false, vp);
      gl.uniform1f(locOcean.uTime, tSec);
      gl.uniform1f(locOcean.uWaveScale, calmEnding ? 0.55 : 1.0);
      gl.uniform3fv(locOcean.uCamPos, eye);
      gl.uniform3fv(locOcean.uFogColor, fogCol);
      gl.uniform1f(locOcean.uFogDensity, fogDensity);
      gl.uniform1f(locOcean.uShowLegs, calmEnding ? 0.0 : 1.0);
      gl.uniform3fv(locOcean.uLightPos, lightPos);
      gl.uniform3fv(locOcean.uLightCol, lightCol);
      gl.uniform1fv(locOcean.uLightRadius, lightRadius);
      gl.uniform1fv(locOcean.uLightDecay, lightDecay);
      gl.bindBuffer(gl.ARRAY_BUFFER, ocean.vbo);
      gl.enableVertexAttribArray(locOcean.aGrid);
      gl.vertexAttribPointer(locOcean.aGrid, 2, gl.FLOAT, false, 0, 0);
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ocean.ibo);
      gl.drawElements(gl.TRIANGLES, ocean.indexCount, gl.UNSIGNED_SHORT, 0);
      gl.disableVertexAttribArray(locOcean.aGrid);

      if (calmEnding) return canvas;

      // 3) 3D 平台主体（绑定 3 张程序化工业贴图）
      gl.useProgram(solidProg);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, texSteel);  gl.uniform1i(locSolid.uTexSteel, 0);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, texRust);   gl.uniform1i(locSolid.uTexRust, 1);
      gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, texWindow); gl.uniform1i(locSolid.uTexWindow, 2);
      gl.uniform3fv(locSolid.uCamPos, eye);
      gl.uniform3fv(locSolid.uFogColor, fogCol);
      gl.uniform1f(locSolid.uFogDensity, fogDensity);
      gl.uniform1f(locSolid.uTime, tSec);
      gl.uniform1f(locSolid.uWindowFlicker, winBlackout);
      gl.uniform3fv(locSolid.uLightPos, lightPos);
      gl.uniform3fv(locSolid.uLightCol, lightCol);
      gl.uniform1fv(locSolid.uLightRadius, lightRadius);
      gl.uniform1fv(locSolid.uLightDecay, lightDecay);

      var idMat = Mat4.identity();
      var listP = smoothstep(50.5, 61.5, tSec);
      var superMat = listP > 0.001
        ? Mat4.pivotTransform([0, 4.0, 0], listP * 0.14, listP * 0.05, [0, -listP * 2.2, 0])
        : idMat;
      var modDMat = slipP > 0.001
        ? Mat4.pivotTransform([-11.0, 8.5, 0], slipP * 0.65, slipP * 0.18, [-slipP * 5.8, -slipP * 11.8, slipP * 1.5])
        : superMat;

      drawSolidMesh(rig.jacket, idMat, vp);
      drawSolidMesh(rig.superstructure, superMat, vp);
      drawSolidMesh(rig.moduleD, modDMat, vp);
      if (slipP > 0.05) {
        drawSolidMesh(rig.brokenBeams, superMat, vp);
      }

      // 4) 体积广告牌粒子层：先画 FBM 撕裂火焰与拉伸火星（additive），再画顶部 Alpha 遮挡纯炭黑浓烟与垂直水花
      // 注意：先画黑烟再画前层火舌，或按高度自然遮挡右上塔架！这里把黑烟放前面以 Alpha 压暗右上塔架，再叠前景炽白火舌！
      var parts = buildVolumetricParticles(tSec, cam, rig.flareTip, fireLevel, blastAge, smokeLevel, spreadLevel, splashLevel);
      drawBillboards(parts.smoke, parts.smokeCount, vp, tSec, false);
      drawBillboards(parts.fire, parts.fireCount, vp, tSec, true);

      return canvas;
    }

    return {
      canvas: canvas,
      renderAt: renderAt,
      projectPoint: projectPoint,
      destroy: function () {}
    };
  }

  global.WebGL3DKit = {
    version: "2.0.0",
    Mat4: Mat4,
    MeshBuilder: MeshBuilder,
    createPiperAlphaScene: createPiperAlphaScene
  };
})(window);
