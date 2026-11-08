"""Text measurements of the stock duct's one branch (x_local < -5.1): straight edges (angle, length, position), circular arcs (radius, centre), fin thickness and where the fin starts and ends along y.
Fan-local frame; section plane y = const shows (x, z). Angles of section edges are measured from the +x axis in the x-z plane. usage: python -I stock_duct/measure.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(ROOT, "sim")); os.chdir(ROOT)
import numpy as np, trimesh
from shapely.geometry import Polygon
from designs import DESIGNS, load_parts, fan_frame
D = DESIGNS["stock_owner7_s0"]; P = load_parts(D); R, t = fan_frame(D)
m = [m for n, m in P["body"] if "Fan_Mount" in n][0].copy(); m.vertices = (m.vertices - t) @ R
def polys(m, plane_o, plane_n, cols):
    s = m.section(plane_origin=plane_o, plane_normal=plane_n); out = []
    for e in (s.discrete if s is not None else []):
        if len(e) > 3: out.append(np.asarray(e)[:, cols])
    return out
def simplify(ring, tol=0.02):
    p = Polygon(ring).buffer(0).simplify(tol); return np.array(p.exterior.coords) if p.geom_type == "Polygon" else ring
def edges(ring):
    """merge consecutive collinear points into straight edges; the rest are arc vertices"""
    P_ = ring[:-1] if np.allclose(ring[0], ring[-1]) else ring; n = len(P_); segs = []
    for i in range(n):
        a, b = P_[i], P_[(i + 1) % n]; segs.append((a, b, np.hypot(*(b - a))))
    return P_, segs
def fit_circle(pts):
    """least-squares circle (Kasa) through the points -> radius, centre, rms error"""
    x, y = pts[:, 0], pts[:, 1]; A = np.c_[2 * x, 2 * y, np.ones(len(x))]; sol = np.linalg.lstsq(A, x**2 + y**2, rcond=None)[0]; cx, cy = sol[0], sol[1]; r = np.sqrt(sol[2] + cx**2 + cy**2)
    return r, (cx, cy), float(np.sqrt(np.mean((np.hypot(x - cx, y - cy) - r) ** 2)))
def analyse(rings, xmax, label, names=("x", "z")):
    print("=== %s" % label)
    for k, ring in enumerate(rings):
        poly = Polygon(ring).buffer(0)
        if poly.bounds[0] > xmax: continue
        P_ = ring[:-1] if np.allclose(ring[0], ring[-1]) else ring; n = len(P_); L = [np.hypot(*(P_[(i + 1) % n] - P_[i])) for i in range(n)]
        for i in range(n):                                                 # straight edges: single long segments
            if L[i] >= 2.0:
                d = P_[(i + 1) % n] - P_[i]; print("  ring %d straight  len %5.1f  angle %6.1f deg  (%.1f,%.1f) -> (%.1f,%.1f)" % (k, L[i], np.degrees(np.arctan2(d[1], d[0])) % 180, *P_[i], *P_[(i + 1) % n]))
        i = 0; seen = 0                                                      # arcs: runs of >= 4 short segments
        short = [L[j] < 1.6 for j in range(n)]; start = next((j for j in range(n) if not short[j - 1]), 0); run = []
        for q in range(n + 1):
            j = (start + q) % n
            if q < n and short[j]: run.append(j)
            else:
                if len(run) >= 4:
                    pts = np.array([P_[v] for v in run] + [P_[(run[-1] + 1) % n]]); r, c, e = fit_circle(pts); chord = np.hypot(*(pts[-1] - pts[0])); ang = 2 * np.degrees(np.arcsin(min(1, chord / (2 * r))))
                    if r < 60 and e < 0.15: print("  ring %d arc       radius %5.1f  centre (%.1f,%.1f)  sweep ~%3.0f deg  (fit rms %.2f)" % (k, r, c[0], c[1], ang, e))
                run = []

for y in (-23, -26, -29, -32):
    rings = polys(m, [0, y, 0], [0, 1, 0], [0, 2]); analyse(rings, -5.1, "section y = %d (x,z), branch side only" % y)
# fin: gap between the two cells at the entry, thickness and extent along y
print("=== fin thickness and extent (distance between the two cells of the branch, measured along x at mid height z = 9..10)")
def cells(y):
    s = polys(m, [0, y, 0], [0, 1, 0], [0, 2]); g = None
    for e in s: p = Polygon(e).buffer(0); g = p if g is None else g.symmetric_difference(p)
    out = []
    for p in (g.geoms if hasattr(g, "geoms") else [g]) if g is not None else []:
        for h in p.interiors:
            c = Polygon(h)
            if c.area > 3 and c.centroid.x < -5.1: out.append(c)
    return sorted(out, key=lambda c: c.centroid.x)
for y in np.arange(-21.5, -36, -1.0):
    c = cells(y)
    if len(c) == 2:
        from shapely.geometry import LineString
        ln = LineString([(-40, 9.5), (0, 9.5)]); xs = []
        for cc in c:
            it = cc.intersection(ln); xs.append((it.bounds[0], it.bounds[2]) if not it.is_empty else None)
        gap = (xs[1][0] - xs[0][1]) if xs[0] and xs[1] else float("nan")
        print("  y %6.1f  cells %d  at z=9.5: cell A x %.1f..%.1f, cell B x %.1f..%.1f, fin thickness (x) %.2f -> normal thickness %.2f" % (y, len(c), *xs[0], *xs[1], gap, gap * np.sin(np.radians(62))))
    else: print("  y %6.1f  cells %d" % (y, len(c)))
# long-section radii (y,z) on the top arc and the bottom wedge at the branch centre x = -12.4 and at x = -25
for x in (-12.4,):
    rings = polys(m, [x, 0, 0], [1, 0, 0], [1, 2]); analyse([r for r in rings], 99, "long section x = %.1f (columns are y,z; angle is from +y)" % x)
