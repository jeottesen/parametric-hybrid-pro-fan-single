"""Horizontal slices (nozzle frame, z = height above the tip) of the BigBox Pro stock bracket (both clamshell halves): outer outline, closed air cells, and the opening of the cells toward the bed. Text only.
usage: python -I stock_duct/pro_slices.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(ROOT, "sim")); os.chdir(ROOT)
import numpy as np, trimesh
from shapely.geometry import Polygon
from designs import DESIGNS, load_parts
D = DESIGNS["pro_stock"]; P = load_parts(D); m = trimesh.util.concatenate([m for n, m in P["body"] if "Bracket" in n])
allv = np.vstack([v.vertices for v in P["v6"]]); tip = allv[allv[:, 2] < allv[:, 2].min() + 0.3].mean(0); m.vertices = m.vertices - tip
print("Pro bracket in nozzle frame: x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f" % (*m.bounds[:, 0], *m.bounds[:, 1], *m.bounds[:, 2]))
print("(+x is toward the assembly +X; the Pro fan sits on the -x side. Cells = closed holes; 'open' = notch in the outline)")
for z in (0.0, 1.0, 2.0, 3.0, 4.5, 6.0, 8.0, 10.0, 13.0, 16.0, 20.0, 25.0, 30.0, 40.0, 50.0):
    s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if s is None: print("z %4.1f  none" % z); continue
    g = None
    for e in s.discrete:
        if len(e) > 3: p = Polygon(e[:, :2]).buffer(0); g = p if g is None else g.symmetric_difference(p)
    if g is None: continue
    parts = []
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        b = p.bounds; r = np.hypot(*np.array(p.exterior.coords).T); rin = None
        cells = ["cell %.0f mm2 x %.1f..%.1f y %.1f..%.1f" % (Polygon(h).area, *np.array(Polygon(h).bounds)[[0, 2]], *np.array(Polygon(h).bounds)[[1, 3]]) for h in p.interiors if Polygon(h).area > 3]
        parts.append("solid x %.1f..%.1f y %.1f..%.1f area %.0f, nearest outline point to the axis %.1f mm%s" % (b[0], b[2], b[1], b[3], p.area, p.distance(__import__('shapely').geometry.Point(0, 0)), ("; " + "; ".join(cells)) if cells else ""))
    print("z %4.1f  %s" % (z, " | ".join(parts)))
