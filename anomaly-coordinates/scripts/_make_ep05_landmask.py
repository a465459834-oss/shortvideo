"""EP05 结尾地球页：把 world-atlas 陆地数据栅格化成 2° 点阵（RLE）并回填进 HTML。

流程：
  1. 下载 https://unpkg.com/world-atlas@2/land-110m.json（TopoJSON，约 100KB），缓存到 _landmask_src.json
  2. 解码 TopoJSON 弧段 → 按纬线扫描线填充 → 180x90 的 2° 网格
  3. 逐行 RLE（每行从"水"开始计数，行间用 ';' 分隔）
  4. 写 data/episodes/ep05_operation_mincemeat/_landmask_2deg.txt
  5. 若 sim_ep05_globe.html 里还有 "__LAND_RLE__" 占位符，就地替换成实际数据

用法：python scripts/_make_ep05_landmask.py [--offline]
"""
import json
import os
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EP = os.path.join(ROOT, "data", "episodes", "ep05_operation_mincemeat")
SRC_URL = "https://unpkg.com/world-atlas@2/land-110m.json"
CACHE = os.path.join(ROOT, "_landmask_src.json")
OUT_TXT = os.path.join(EP, "_landmask_2deg.txt")
GLOBE = os.path.join(EP, "sim_ep05_globe.html")
COLS, ROWS, STEP = 180, 90, 2.0


def load_topo(offline):
    if os.path.exists(CACHE):
        with open(CACHE, "r", encoding="utf-8") as fh:
            return json.load(fh)
    if offline:
        raise SystemExit("缺少缓存 %s，且指定了 --offline" % CACHE)
    req = urllib.request.Request(SRC_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        raw = resp.read().decode("utf-8")
    with open(CACHE, "w", encoding="utf-8") as fh:
        fh.write(raw)
    return json.loads(raw)


def build(topo):
    tr = topo.get("transform")
    arcs_raw = topo["arcs"]

    def decode(idx):
        rev = idx < 0
        arc = arcs_raw[~idx if rev else idx]
        pts, x, y = [], 0.0, 0.0
        for dx, dy in arc:
            x += dx
            y += dy
            pts.append((x, y))
        if tr:
            sx, sy = tr["scale"]
            tx, ty = tr["translate"]
            pts = [(tx + px * sx, ty + py * sy) for px, py in pts]
        return pts[::-1] if rev else pts

    polys = []
    for geom in topo["objects"]["land"]["geometries"]:
        if geom["type"] == "Polygon":
            raw_polys = [geom["arcs"]]
        elif geom["type"] == "MultiPolygon":
            raw_polys = geom["arcs"]
        else:
            continue
        for raw in raw_polys:
            rings = []
            for ring_arcs in raw:
                pts = []
                for ai in ring_arcs:
                    seg = decode(ai)
                    pts.extend(seg if not pts else seg[1:])
                if len(pts) >= 3:
                    rings.append(pts)
            if rings:
                polys.append(rings)
    return polys


def rasterize(polys):
    grid = []
    for r in range(ROWS):
        lat = 90.0 - STEP * r - STEP / 2.0
        spans = []
        for rings in polys:
            xs = []
            for ring in rings:
                n = len(ring)
                for k in range(n):
                    x1, y1 = ring[k]
                    x2, y2 = ring[(k + 1) % n]
                    if (y1 > lat) != (y2 > lat):
                        xs.append(x1 + (lat - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                spans.append((xs[k], xs[k + 1]))
        row = bytearray(COLS)
        for c in range(COLS):
            lon = -180.0 + STEP * c + STEP / 2.0
            for a, b in spans:
                if a <= lon <= b:
                    row[c] = 1
                    break
        grid.append(row)
    return grid


def encode(grid):
    rows = []
    for row in grid:
        runs, cur, cnt = [], 0, 0
        for v in row:
            if v == cur:
                cnt += 1
            else:
                runs.append(cnt)
                cur, cnt = v, 1
        runs.append(cnt)
        rows.append(",".join(str(n) for n in runs))
    return ";".join(rows)


def main():
    offline = "--offline" in sys.argv
    topo = load_topo(offline)
    polys = build(topo)
    grid = rasterize(polys)
    rle = encode(grid)
    dots = sum(sum(row) for row in grid)

    with open(OUT_TXT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(rle)

    spliced = False
    if os.path.exists(GLOBE):
        with open(GLOBE, "r", encoding="utf-8") as fh:
            html = fh.read()
        if "__LAND_RLE__" in html:
            with open(GLOBE, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(html.replace("__LAND_RLE__", rle))
            spliced = True

    print("polys=%d dots=%d rle_chars=%d spliced=%s" % (len(polys), dots, len(rle), spliced))


if __name__ == "__main__":
    main()
