"""Outlet geometry of the stock duct's outer cell A: long sections (y-z) through the cell at x_local = -26, -28.3, -30.5, listing the polygon vertices below y = -34 (floor, ceiling and the lip end faces), plus a mapping of the opening to the nozzle frame and where its centre line meets the bed.
usage: python -I stock_duct/outlet.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(ROOT, "sim")); os.chdir(ROOT)
import numpy as np
from designs import DESIGNS, load_parts, fan_frame
D = DESIGNS["stock_owner7_s0"]; P = load_parts(D); R, t = fan_frame(D)
m = [m for n, m in P["body"] if "Fan_Mount" in n][0].copy(); m.vertices = (m.vertices - t) @ R
NOZ = np.array([325.88, -258.65, 458.45])
def to_n(p): return R @ np.asarray(p, float) + t - NOZ
for x in (-26.0, -28.3, -30.5):
    s = m.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0]); print("=== long section x_local = %.1f: loops (y,z), vertices with y < -33, rounded to 0.1" % x)
    for li, e in enumerate(s.discrete):
        e = np.asarray(e)[:, [1, 2]]; sel = e[e[:, 0] < -33]
        if len(sel) == 0: continue
        # simplify: drop near-duplicate and collinear points
        pts = [sel[0]]
        for p in sel[1:]:
            if np.hypot(*(p - pts[-1])) > 0.35: pts.append(p)
        print("  loop %d (%d verts, %d kept): " % (li, len(sel), len(pts)) + " ".join("(%.1f,%.1f)" % tuple(p) for p in pts[:60]))
# outlet opening: mid-point of the opening in fan-local and the nozzle frame, and the direction of the passage's end (floor and ceiling lines)
c = np.array([-28.3, -40.2, 0.1]); print("opening centre guess fan-local", c, "-> nozzle frame", np.round(to_n(c), 1))
for nm, d in (("local -y", [0, -1, 0]), ("local (-0.26,-1,-0.76) normalised (centroid drift of A over y -34.5..-39.5)", np.array([-0.26, -1, -0.76]) / np.linalg.norm([-0.26, -1, -0.76]))):
    dn = R @ np.asarray(d, float); p0 = to_n(c); tt = (-0.3 - p0[2]) / dn[2] if dn[2] < 0 else float("nan")
    print("direction %-70s -> nozzle-frame direction %s; centre line meets the bed (z = -0.3) at nozzle-frame (x %.1f, y %.1f), i.e. %.1f mm from the nozzle axis" % (nm, np.round(dn, 2), *(p0 + tt * dn)[:2], np.hypot(*(p0 + tt * dn)[:2])))
