"""Screen-space audit of the S03 trench ring for every film shot.

All lengths are MODEL METRES (sub hull radius 2.02 m).  Mirrors sim_k129_museum.html:
  k = 2.4/size(16) = 0.15                  -> 1 m = 0.15 world
  camera distance = view.dist * 2.4 world  -> view.dist * 16 metres (slant)
  pos = target + d*(cos(el)sin(az), sin(el), cos(el)cos(az))
  fov = 32 vertical, 9:16 portrait -> horizontal +-9.16 deg
The ring is azimuth-symmetric on purpose: the shots orbit az 28..66 deg, so the height field
may only depend on radius.  Inner radii must stay below the camera's line of sight; the far
wall (r 44..104) supplies the horizon band.
"""
import math

K = 2.4 / 16.0
M = 2.4 / K                      # metres per unit of view.dist  (= 16)
FOV = 32.0
HALF_W = math.degrees(math.atan(math.tan(math.radians(FOV / 2)) * 9 / 16))

R_IN, R_OUT, RING_M = 11.0, 104.0, 34
GY, HN = 0.0, 30.0
U_NEAR, U_FAR = 70.0, 104.0
SUB_HALF, HULL_R, CL = 7.62, 2.02, 2.65

SHOTS = [
    ("t=0.0", 28.0, 21.0, 3.12, (0.0, 2.95, 0.0)),
    ("t=2.4", 40.0, 17.0, 2.97, (0.0, 2.95, 0.0)),
    ("t=5.5", 52.0, 20.0, 2.85, (0.1, 2.85, 0.0)),
    ("t=8.8", 60.0, 21.0, 2.88, (-0.3, 2.80, 0.0)),
    ("t=12.", 66.0, 22.0, 2.94, (-0.1, 2.85, 0.0)),
]


def clamp(x, a=0.0, b=1.0):
    return min(b, max(a, x))


def sm(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def ridge_amp(r):
    return (0.5 + 2.5 * clamp((r - 14) / 26) + 30.0 * math.pow(clamp((r - 46) / 50), 1.2))


def ridge_h(a, r):
    n = (0.72 + 0.30 * math.sin(a * 2.0 + 0.7) + 0.15 * math.sin(a * 5.0 - 1.3)
         + 0.08 * math.sin(a * 11.0 + 2.2) + 0.04 * math.sin(a * 23.0 + 0.4))
    return max(0.05, n * ridge_amp(r) * clamp((r - R_IN) / 1.6))


def alpha(h, r):
    return sm(0.03, 0.20, clamp((h - GY) / HN)) * (1.0 - 0.50 * sm(U_NEAR, U_FAR, r))


class Cam:
    def __init__(self, az, el, dist, tgt):
        d = dist * M
        a, e = math.radians(az), math.radians(el)
        self.p = (tgt[0] + d * math.cos(e) * math.sin(a), tgt[1] + d * math.sin(e),
                  tgt[2] + d * math.cos(e) * math.cos(a))
        f = (tgt[0] - self.p[0], tgt[1] - self.p[1], tgt[2] - self.p[2])
        n = math.sqrt(sum(c * c for c in f))
        self.f = tuple(c / n for c in f)
        r = (self.f[1] * 0.0 - self.f[2], 0.0, self.f[0])          # f x up(0,1,0)
        n = math.sqrt(sum(c * c for c in r))
        self.r = tuple(c / n for c in r)
        u = (r[1] * self.f[2] - r[2] * self.f[1], r[2] * self.f[0] - r[0] * self.f[2],
             r[0] * self.f[1] - r[1] * self.f[0])
        n = math.sqrt(sum(c * c for c in u))
        self.u = tuple(c / n for c in u)
        self.slant = d

    def project(self, x, y, z):
        v = (x - self.p[0], y - self.p[1], z - self.p[2])
        f = sum(a * b for a, b in zip(v, self.f))
        s = sum(a * b for a, b in zip(v, self.r))
        up = sum(a * b for a, b in zip(v, self.u))
        if f <= 0.05:
            return None
        return (math.degrees(math.atan2(s, f)), math.degrees(math.atan2(up, f)), f)


print(f"k={K:.3f}  1 dist-unit = {M:.1f} m   frame u +-{HALF_W:.2f} deg, v -16..+16 deg")
print(f"ring r {R_IN}..{R_OUT} m, {RING_M} rows (240 segs) = {RING_M * 240} quads")
print()

for name, az, el, dist, tgt in SHOTS:
    cam = Cam(az, el, dist, tgt)
    hor = math.hypot(cam.p[0], cam.p[2])
    hit_v, near_hits = set(), []
    for j in range(RING_M + 1):
        r = R_IN + (R_OUT - R_IN) * (j / RING_M) ** 0.85
        for i in range(0, 1440, 2):
            a = math.radians(i * 0.25)
            x, z = math.cos(a) * r, math.sin(a) * r
            p0 = cam.project(x, GY, z)
            if p0 is None or abs(p0[0]) > HALF_W:
                continue
            p1 = cam.project(x, GY + ridge_h(a, r), z)
            if p1 is None:
                continue
            lo, hi = min(p0[1], p1[1]), max(p0[1], p1[1])
            if hi < -16.0 or lo > 16.0:
                continue
            for k in range(-64, 65):
                if lo <= k / 4 <= hi:
                    hit_v.add(k)
            if p0[2] < 30.0:
                near_hits.append((p0[2], r, math.degrees(a), p0[0], hi))
    apex = cam.project(0.0, CL + HULL_R, 0.0)[1]
    kv = sorted(hit_v)
    gaps = []
    for a0, b0 in zip(kv, kv[1:]):
        if b0 - a0 > 1:
            gaps.append((a0 / 4, b0 / 4))
    low = kv[0] / 4 if kv else 0
    band = "contiguous" if not gaps else "gaps: " + ", ".join(
        f"{a:+.1f}..{b:+.1f}" for a, b in gaps)
    print(f"{name} az={az:.0f} el={el:.0f} d={dist:.2f} -> cam r={hor:.1f} m y={cam.p[1]:.1f} m "
          f"slant={cam.slant:.1f} m")
    print(f"      ridge covers {len(hit_v) / 129 * 100:5.1f}% of the height, v {low:+.1f}.."
          f"{kv[-1] / 4:+.1f}  ({band});  hull apex v={apex:+.1f}")
    if near_hits:
        near_hits.sort()
        d0, r0, a0, u0, v0 = near_hits[0]
        print(f"      in-frame terrain {d0:.1f} m away at r={r0:.1f} m az={a0:.0f} deg "
              f"(u={u0:+.1f}, v up to {v0:+.1f})")
    else:
        print("      no in-frame terrain closer than 30 m -> hull cannot be occluded")
    print()

cam_all = [Cam(*s[1:]) for s in SHOTS]
print("beams (screen u / v of the two ends, exact rotation.z):")
for bx, bz, tilt, rTop, rBot, hgt, baseY in [
    (-17.3, -10.0, 0.16, 0.6, 3.6, 81.0, -30.0),
    (-14.9, -13.4, -0.12, 0.5, 3.0, 96.0, -38.0),
    (-11.8, -16.2, 0.06, 0.7, 4.2, 88.0, -34.0),
]:
    # CylinderGeometry: 底在局部 -y, 顶在 +y；rotation.z 把 +y 转到 (-sin, cos)
    b = (bx + hgt / 2 * math.sin(tilt), baseY, bz)
    t = (bx - hgt / 2 * math.sin(tilt), baseY + hgt, bz)
    line = f"  base {b[0]:+6.1f} {b[2]:+6.1f} top y={t[1]:5.1f}"
    for i, c in enumerate(cam_all):
        pb, pt = c.project(*b), c.project(*t)
        line += (f" | {SHOTS[i][0]} u={pb[0]:+5.1f} v={pb[1]:+6.1f}->{pt[1]:+5.1f}"
                 if pb else f" | {SHOTS[i][0]} off-screen")
    print(line)

print()
print("snow field visibility (560 pts, seed 20250809, r 3..27 m, y 0..30 m):")
_s = 20250809


def _rnd():
    global _s
    _s = (_s * 16807) % 2147483647
    return _s / 2147483647


pts = []
for _ in range(560):
    ang = _rnd() * math.pi * 2
    rr = 3.0 + _rnd() * 24.0
    pts.append((math.cos(ang) * rr, _rnd() * 30.0, math.sin(ang) * rr))
for tag, c in (("t=0  ", cam_all[0]), ("t=2.4", cam_all[1]), ("t=12 ", cam_all[-1])):
    inside = sum(1 for x, y, z in pts
                 if (lambda p: p and abs(p[0]) <= HALF_W and abs(p[1]) <= 16.0)(c.project(x, y, z)))
    print(f"   {tag}: {inside}/560 particles inside the frame")

