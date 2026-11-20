"""Where does the inner air cell (cell B, next to the divider) of the x_local < -5.1 half go between y = -33 and -35? Fine y scan: cells (bounds, area) and the full material outline bounds in the x < -5.1 half. usage: python -I stock_duct/cellB.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(ROOT, "sim")); os.chdir(ROOT)
import numpy as np
from shapely.geometry import Polygon, box
from designs import DESIGNS, load_parts, fan_frame
D = DESIGNS["stock_owner7_s0"]; P = load_parts(D); R, t = fan_frame(D)
m = [m for n, m in P["body"] if "Fan_Mount" in n][0].copy(); m.vertices = (m.vertices - t) @ R
for y in list(np.arange(-33.0, -35.01, -0.25)):
    s = m.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0]); g = None
    for e in s.discrete:
        if len(e) > 3: p = Polygon(e[:, [0, 2]]).buffer(0); g = p if g is None else g.symmetric_difference(p)
    cells = []; ext = []
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        ext.append(p.exterior.bounds)
        for h in p.interiors:
            c = Polygon(h)
            if c.area > 1 and c.centroid.x < -5.1: cells.append("x %.1f..%.1f z %.1f..%.1f A %.0f" % (c.bounds[0], c.bounds[2], c.bounds[1], c.bounds[3], c.area))
    left = g.intersection(box(-40, -10, -5.1, 30)); print("y %6.2f  cells(x<-5.1): %s | material in x<-5.1: z %.1f..%.1f area %.0f" % (y, "; ".join(cells) or "none", left.bounds[1], left.bounds[3], left.area))
