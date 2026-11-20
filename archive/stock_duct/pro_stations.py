"""BigBox Pro stock bracket (01_Fan_Bracket_Outlet): section stations along the flow in the fan-local frame (x,y across the fan face, z along the screw axis, outlet at y = -17 flowing toward -y).
Lists, per y, the outer outline and each closed air cell (area, bounds) and the nozzle-frame position of the cell centre. usage: python -I stock_duct/pro_stations.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(ROOT, "sim")); os.chdir(ROOT)
import numpy as np
from shapely.geometry import Polygon
from designs import DESIGNS, load_parts, fan_frame
D = DESIGNS["pro_stock"]; P = load_parts(D); R, t = fan_frame(D); import trimesh; m = trimesh.util.concatenate([m for n, m in P["body"] if "Bracket" in n])           # both clamshell halves (Outlet z -27..-4, Inlet z -4..19.6 in the fan-local frame)
allv = np.vstack([v.vertices for v in P["v6"]]); tip = allv[allv[:, 2] < allv[:, 2].min() + 0.3].mean(0)
m.vertices = (m.vertices - t) @ R; tipl = (tip - t) @ R; print("part bounds fan-local:", np.round(m.bounds, 1).tolist(), "| nozzle tip fan-local:", np.round(tipl, 1), "| nozzle axis dir fan-local:", np.round(R.T @ np.array([0, 0, 1.0]), 3))
def to_n(p): return R @ np.asarray(p, float) + t - tip
print("   y     outline x range      z range     cells: (area | x range | z range | centre in nozzle frame)")
for y in np.arange(-17.5, m.bounds[0][1] - 0.5, -1.5):
    s = m.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
    if s is None: print("%6.1f none" % y); continue
    g = None
    for e in s.discrete:
        if len(e) > 3: p = Polygon(e[:, [0, 2]]).buffer(0); g = p if g is None else g.symmetric_difference(p)
    if g is None: continue
    out = []; ob = []
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        ob.append(p.bounds)
        for h in p.interiors:
            c = Polygon(h)
            if c.area > 2: cn = to_n([c.centroid.x, y, c.centroid.y]); out.append("(%.0f | x %.1f..%.1f | z %.1f..%.1f | (%.1f,%.1f,%.1f))" % (c.area, c.bounds[0], c.bounds[2], c.bounds[1], c.bounds[3], *cn))
    ob = np.array(ob); print("%6.1f  x %.1f..%.1f  z %.1f..%.1f   %s" % (y, ob[:, 0].min(), ob[:, 2].max(), ob[:, 1].min(), ob[:, 3].max(), " ".join(out) or "no closed cells"))
