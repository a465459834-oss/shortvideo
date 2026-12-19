/**
 * 《经纬卷宗 · 时空多米诺》WebGL / Canvas 共享信息图与物理阻尼 HUD 组件库
 * 严格遵循 docs/MAP_INFOGRAPHIC_RULES.md（V13）：
 *  - GSAP 物理阻尼曲线（禁 linear：power3.out / back.out(1.4) / power2.inOut / power2.out）
 *  - 暗色杂志级语义色板（Graphite Dark + 单帧 <=2 焦点色，禁用 box-shadow）
 *  - 三层文字锚点（Eyebrow / Hero tabular-nums / Verdict）
 *  - 8 象限防遮挡引出线求解器（Anti-Occlusion LayoutSolver）
 *  - 抖音 9:16（居中 16:9 舞台 & 全屏舞台）安全区硬参数
 */
(function (global) {
  'use strict';

  // 1. 语义色板（与 infographic_hud_py.py 100% 对齐）
  const TOKENS = {
    surfaceDeep: '#0B1220',
    surfaceGlass: 'rgba(11, 18, 32, 0.72)',
    ink: '#F8FAFC',
    muted: '#CBD5E1',
    soft: '#94A3B8',
    rule: 'rgba(248, 250, 252, 0.14)',
    accentGold: '#FFB800',
    alertRed: '#FF3B30',
    tacticalCyan: '#00E5A8',
    fontSans: "'Noto Sans SC', 'PingFang SC', 'Microsoft YaHei', sans-serif",
    fontMono: "'JetBrains Mono', 'Consolas', 'Courier New', monospace",
  };

  // 2. 抖音安全区硬参数（4px 网格）
  const SAFE_ZONES = {
    stage16x9: { x0: 36, y0: 40, x1: 924, y1: 520, width: 1080, height: 608 },
    full9x16:  { x0: 44, y0: 220, x1: 916, y1: 1460, width: 1080, height: 1920 },
  };

  // 3. GSAP 等价物理阻尼曲线（严禁 linear）
  function clamp01(t) {
    return t <= 0 ? 0 : t >= 1 ? 1 : t;
  }

  const EASE = {
    power2Out(t) {
      t = clamp01(t);
      return 1 - (1 - t) * (1 - t);
    },
    power2In(t) {
      t = clamp01(t);
      return t * t;
    },
    power2InOut(t) {
      t = clamp01(t);
      return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
    },
    power3Out(t) {
      t = clamp01(t);
      return 1 - Math.pow(1 - t, 3);
    },
    power3InOut(t) {
      t = clamp01(t);
      return t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
    },
    backOut(t, overshoot = 1.4) {
      t = clamp01(t);
      const c1 = overshoot;
      const c3 = c1 + 1;
      return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2);
    },
  };

  function snap4(v) {
    return Math.round(v / 4) * 4;
  }

  // 4. 几何碰撞辅助函数
  function rectsOverlap(a, b, pad = 12) {
    return !(
      a.x + a.w + pad <= b.x ||
      b.x + b.w + pad <= a.x ||
      a.y + a.h + pad <= b.y ||
      b.y + b.h + pad <= a.y
    );
  }

  function segIntersectsRect(x1, y1, x2, y2, r) {
    const minX = Math.min(x1, x2);
    const maxX = Math.max(x1, x2);
    const minY = Math.min(y1, y2);
    const maxY = Math.max(y1, y2);
    return !(maxX < r.x || minX > r.x + r.w || maxY < r.y || minY > r.y + r.h);
  }

  // 5. 8 象限防遮挡引出线布局求解器
  class LayoutSolver {
    constructor(safeZone = SAFE_ZONES.stage16x9) {
      this.safe = safeZone;
      this.placed = [];
      this.pins = [];
    }

    reset() {
      this.placed = [];
      this.pins = [];
    }

    registerPin(ax, ay, radius = 28) {
      this.pins.push({ x: ax - radius, y: ay - radius, w: radius * 2, h: radius * 2 });
    }

    registerObstacle(x, y, w, h) {
      this.placed.push({ x, y, w, h });
    }

    /**
     * 为地理锚点 (ax, ay) 求解最优无遮挡浮窗坐标与正交折线路径
     */
    place(ax, ay, w, h, offset = 64) {
      const dirs = [
        [ 1, -1], [-1, -1], [ 1,  1], [-1,  1],
        [ 1,  0], [-1,  0], [ 0, -1], [ 0,  1],
      ];
      const cx = (this.safe.x0 + this.safe.x1) * 0.5;
      const cy = (this.safe.y0 + this.safe.y1) * 0.5;
      let best = null;
      let bestScore = Infinity;

      for (const scale of [1.0, 1.35, 1.75]) {
        const d = offset * scale;
        for (const [dx, dy] of dirs) {
          let bx = dx > 0 ? ax + d : dx < 0 ? ax - d - w : ax - w * 0.5;
          let by = dy > 0 ? ay + d * 0.75 : dy < 0 ? ay - d * 0.75 - h : ay - h * 0.5;
          bx = snap4(Math.max(this.safe.x0, Math.min(this.safe.x1 - w, bx)));
          by = snap4(Math.max(this.safe.y0, Math.min(this.safe.y1 - h, by)));
          const cand = { x: bx, y: by, w, h };

          // 折线肘点（正交两段：先竖向或先横向）
          const attachX = bx + w * 0.5 >= ax ? bx - 6 : bx + w + 6;
          const attachY = by + h * 0.5;
          const elbowX = ax;
          const elbowY = attachY;

          let score = 0;
          // 惩罚：与已有浮窗重叠
          for (const box of this.placed) {
            if (rectsOverlap(cand, box, 12)) score += 10000;
            if (
              segIntersectsRect(ax, ay, elbowX, elbowY, box) ||
              segIntersectsRect(elbowX, elbowY, attachX, attachY, box)
            ) {
              score += 5000;
            }
          }
          // 惩罚：压盖地标锚点
          for (const pin of this.pins) {
            if (rectsOverlap(cand, pin, 6)) score += 10000;
          }
          // 轻微偏好：离中心焦点区略远、引出线更紧凑
          const distCenter = Math.hypot(bx + w * 0.5 - cx, by + h * 0.5 - cy);
          if (distCenter < 110) score += 300;
          score += Math.hypot(attachX - ax, attachY - ay) * 0.5;

          if (score < bestScore) {
            bestScore = score;
            best = {
              x: bx, y: by, w, h,
              anchor: { x: ax, y: ay },
              elbow: { x: elbowX, y: elbowY },
              attach: { x: attachX, y: attachY },
              score,
            };
          }
        }
      }
      this.placed.push({ x: best.x, y: best.y, w: best.w, h: best.h });
      return best;
    }
  }

  // 6. 杂志级无边框三层锚点浮窗绘制（Canvas 2D）
  function drawTabularText(ctx, text, x, y, fontSize, color, align = 'left') {
    ctx.save();
    ctx.fillStyle = color;
    ctx.textBaseline = 'top';
    ctx.textAlign = 'left';
    const digitW = ctx.measureText('0').width;
    let totalW = 0;
    const widths = [];
    for (const ch of String(text)) {
      const w = /[0-9]/.test(ch) ? digitW : ctx.measureText(ch).width;
      widths.push({ ch, w, isDigit: /[0-9]/.test(ch) });
      totalW += w;
    }
    let curX = align === 'right' ? x - totalW : align === 'center' ? x - totalW * 0.5 : x;
    for (const item of widths) {
      if (item.isDigit) {
        const realW = ctx.measureText(item.ch).width;
        ctx.fillText(item.ch, curX + (item.w - realW) * 0.5, y);
      } else {
        ctx.fillText(item.ch, curX, y);
      }
      curX += item.w;
    }
    ctx.restore();
  }

  function drawOrthogonalLeader(ctx, placement, color, progress = 1.0) {
    const p = EASE.power2InOut(progress);
    if (p <= 0.001) return;
    const { anchor, elbow, attach } = placement;
    const d1 = Math.hypot(elbow.x - anchor.x, elbow.y - anchor.y);
    const d2 = Math.hypot(attach.x - elbow.x, attach.y - elbow.y);
    const total = Math.max(1, d1 + d2);
    const cur = total * p;

    ctx.save();
    // 锚点实心圆 + 呼吸环
    ctx.beginPath();
    ctx.arc(anchor.x, anchor.y, 4, 0, Math.PI * 2);
    ctx.fillStyle = color;
    ctx.fill();
    ctx.beginPath();
    ctx.arc(anchor.x, anchor.y, 9 + 3 * p, 0, Math.PI * 2);
    ctx.strokeStyle = color;
    ctx.globalAlpha = 0.45 * p;
    ctx.lineWidth = 1.2;
    ctx.stroke();

    // 正交圆角引出线
    ctx.globalAlpha = 0.92;
    ctx.strokeStyle = color;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(anchor.x, anchor.y);
    if (cur <= d1) {
      const r = d1 > 0 ? cur / d1 : 1;
      ctx.lineTo(anchor.x + (elbow.x - anchor.x) * r, anchor.y + (elbow.y - anchor.y) * r);
    } else {
      const r = d2 > 0 ? (cur - d1) / d2 : 1;
      ctx.lineTo(elbow.x, elbow.y);
      ctx.lineTo(elbow.x + (attach.x - elbow.x) * r, elbow.y + (attach.y - elbow.y) * r);
    }
    ctx.stroke();
    ctx.restore();
  }

  /**
   * 绘制三层锚点无边框浮窗（禁用 box-shadow，使用 power3.out 物理阻尼入场）
   */
  function drawInfographicCallout(ctx, opts) {
    const {
      placement,
      eyebrow = '',
      hero = '',
      verdict = '',
      accent = TOKENS.accentGold,
      progress = 1.0,
      glassBackdrop = true,
    } = opts;

    const p = EASE.power3Out(progress);
    if (p <= 0.001) return;
    const slideY = (1 - p) * 18;
    const { x, y, w, h } = placement;

    ctx.save();
    ctx.globalAlpha = p;
    ctx.translate(0, slideY);

    if (glassBackdrop) {
      ctx.fillStyle = TOKENS.surfaceGlass;
      ctx.fillRect(x, y, w, h);
      ctx.strokeStyle = TOKENS.rule;
      ctx.lineWidth = 1;
      ctx.strokeRect(x + 0.5, y + 0.5, w - 1, h - 1);
    }

    // 左侧 3px 语义色竖条
    ctx.fillStyle = accent;
    ctx.fillRect(x, y, 3, h);

    const tx = x + 14;
    let ty = y + 10;

    // Tier 1: Eyebrow (Mono)
    if (eyebrow) {
      ctx.font = `500 18px ${TOKENS.fontMono}`;
      ctx.fillStyle = TOKENS.soft;
      ctx.textBaseline = 'top';
      ctx.fillText(eyebrow.toUpperCase(), tx, ty);
      ty += 24;
    }

    // Tier 2: Hero Metric (tabular-nums)
    if (hero) {
      ctx.font = `700 44px ${TOKENS.fontSans}`;
      drawTabularText(ctx, hero, tx, ty, 44, accent, 'left');
      ty += 52;
    }

    // Tier 3: Verdict (Single-line <= 12 chars)
    if (verdict) {
      ctx.font = `500 24px ${TOKENS.fontSans}`;
      ctx.fillStyle = TOKENS.ink;
      ctx.textBaseline = 'top';
      ctx.fillText(verdict, tx, ty);
    }

    ctx.restore();
  }

  /**
   * 警报钢印（强制 back.out(1.4) 物理过冲回弹）
   */
  function drawTacticalStamp(ctx, text, cx, cy, color = TOKENS.alertRed, progress = 1.0) {
    const p = clamp01(progress);
    if (p <= 0.001) return;
    const scale = 1.35 - 0.35 * EASE.backOut(p, 1.4);
    ctx.save();
    ctx.translate(cx, cy);
    ctx.scale(scale, scale);
    ctx.globalAlpha = Math.min(1, p * 1.6);
    ctx.font = `700 30px ${TOKENS.fontSans}`;
    const tw = ctx.measureText(text).width;
    const pw = tw + 28;
    const ph = 46;
    ctx.fillStyle = 'rgba(11, 18, 32, 0.84)';
    ctx.fillRect(-pw * 0.5, -ph * 0.5, pw, ph);
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.strokeRect(-pw * 0.5, -ph * 0.5, pw, ph);
    ctx.fillStyle = color;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, 0, 1);
    ctx.restore();
  }

  global.InfographicHUD = {
    TOKENS,
    SAFE_ZONES,
    EASE,
    snap4,
    LayoutSolver,
    drawTabularText,
    drawOrthogonalLeader,
    drawInfographicCallout,
    drawTacticalStamp,
  };
})(typeof window !== 'undefined' ? window : globalThis);
