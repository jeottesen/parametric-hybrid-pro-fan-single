"""Straight edges (length >= 3 mm: angle, endpoints) and arcs of the BigBox Pro bracket in the plan slice z = 9 and in the section x = -20 (nozzle frame). usage: python -I stock_duct/pro_edges.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(ROOT, "sim")); os.chdir(ROOT)
import numpy as np, trimesh
from shapely.geometry import Polygon
from designs import DESIGNS, load_parts
D = DESIGNS["pro_stock"]; P = load_parts(D); m = trimesh.util.concatenate([m for n, m in P["body"] if "Bracket" in n])
allv = np.vstack([v.vertices for v in P["v6"]]); tip = allv[allv[:, 2] < allv[:, 2].min() + 0.3].mean(0); m.vertices = m.vertices - tip
def edges(ring, label):
    print("=== %s" % label); P_ = ring[:-1] if np.allclose(ring[0], ring[-1]) else ring; n = len(P_)
    for i in range(n):
        a, b = P_[i], P_[(i + 1) % n]; L = np.hypot(*(b - a))
        if L >= 3.0: d = b - a; print("   edge len %5.1f angle %6.1f  (%.1f,%.1f)->(%.1f,%.1f)" % (L, np.degrees(np.arctan2(d[1], d[0])) % 180, *a, *b))
def rings(normal, off, cols, minarea=5):
    n = np.zeros(3); n[normal] = 1; o = np.zeros(3); o[normal] = off; s = m.section(plane_origin=o, plane_normal=n); return [np.asarray(e)[:, cols] for e in s.discrete if len(e) > 3 and Polygon(np.asarray(e)[:, cols]).buffer(0).area > minarea]
for k, r in enumerate(rings(2, 9.0, [0, 1])): edges(r, "plan slice z = 9 (x,y), loop %d, area %.0f" % (k, Polygon(r).buffer(0).area))
for k, r in enumerate(rings(0, -20.0, [1, 2])): edges(r, "section x = -20 (y,z), loop %d, area %.0f" % (k, Polygon(r).buffer(0).area))
# wall thickness: plan slice at z=9, distance across the outer wall at y = +-23 and inner arm walls
s = m.section(plane_origin=[0, 0, 9.0], plane_normal=[0, 0, 1]); from shapely.geometry import LineString
g = None
for e in s.discrete:
    if len(e) > 3: p = Polygon(e[:, :2]).buffer(0); g = p if g is None else g.symmetric_difference(p)
for x in (-45.0, -35.0, -28.0, -22.0):
    ln = LineString([(x, -30), (x, 30)]); it = g.intersection(ln); segs = sorted([(round(c.bounds[1], 1), round(c.bounds[3], 1)) for c in (it.geoms if hasattr(it, "geoms") else [it]) if c.length > 0.2]); print("plan z=9, material along y at x = %.0f: %s" % (x, segs))
