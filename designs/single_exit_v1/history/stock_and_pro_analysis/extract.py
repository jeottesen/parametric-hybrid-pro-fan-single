"""Cut the stock Hybrid mount's duct away from its base at fan-local y = -20.5 and write both in the fan-local frame (x,y across the fan face, z along the screw axis; the fan outlet faces -y).
usage: python -I stock_duct/extract.py -> printed section table"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(ROOT, "sim")); os.chdir(ROOT)
import numpy as np, trimesh
from designs import DESIGNS, load_parts, fan_frame
D = DESIGNS["stock_owner7_s0"]; P = load_parts(D); R, t = fan_frame(D)
m = [m for n, m in P["body"] if "Fan_Mount" in n][0].copy(); m.vertices = (m.vertices - t) @ R
print("stock mount in fan-local frame: bounds", np.round(m.bounds, 1).tolist(), "volume %.0f" % abs(m.volume), "watertight", m.is_watertight)
d = m          # sections only; no capping needed (rtree is not installed), the duct is whatever lies below y = -20.5
print("sections of the duct (loops: x range, z range, area):")
from shapely.geometry import Polygon
from shapely.ops import unary_union
for y in (-21, -23, -26, -29, -32, -35, -38, -41, -44, -47, -50, -53, -56):
    s = d.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
    if s is None: print("y %4d none" % y); continue
    loops = [e for e in s.discrete if len(e) > 3]; print("y %4d  %d loops: " % (y, len(loops)) + "; ".join("x %.1f..%.1f z %.1f..%.1f A %.0f" % (e[:, 0].min(), e[:, 0].max(), e[:, 2].min(), e[:, 2].max(), abs(Polygon(e[:, [0, 2]]).area)) for e in loops))
