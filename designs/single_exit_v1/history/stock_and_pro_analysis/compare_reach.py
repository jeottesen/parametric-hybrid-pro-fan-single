"""How far does each duct reach and how close does it come to the hot parts? Stock Hybrid (our branch), BigBox Pro stock bracket, and our s0 duct, all in the nozzle frame (origin on the nozzle axis at the tip, +z up).
Metrics from surface samples: bounds, closest horizontal distance of duct material to the nozzle axis in several height bands, closest 3D distance to the heater block and to the nozzle, exit (lowest 2 mm band) position, and the path length from the fan outlet centre to the exit.
usage: python -I stock_duct/compare_reach.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(ROOT, "sim")); os.chdir(ROOT)
import numpy as np, trimesh
from scipy.spatial import cKDTree
from designs import DESIGNS, load_parts, fan_frame
def samples(m, n=150000):
    p, _ = trimesh.sample.sample_surface(m, n); return p
def analyse(label, D, duct_mesh, v6, R, t, local_filter=None):
    allv = np.vstack([m.vertices for m in v6]); tip = allv[allv[:, 2] < allv[:, 2].min() + 0.3].mean(0)
    P = samples(duct_mesh) - tip
    if local_filter is not None:
        loc = (P + tip - t) @ R; P = P[local_filter(loc)]
    hb = [m for m in v6 if 3000 < abs(m.volume) < 3300]; block = hb[0] if hb else v6[0]                            # heater block (about 3107 mm3)
    B = samples(block, 60000) - tip; Nz = samples(min(v6, key=lambda m: abs(m.volume)), 20000) - tip
    r = np.hypot(P[:, 0], P[:, 1]); print("=== %s" % label)
    print("  nozzle tip (assembly) %s" % np.round(tip, 1)); print("  duct bounds in nozzle frame: x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f" % (P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max(), P[:, 2].min(), P[:, 2].max()))
    for lo, hi in ((-1, 3), (3, 8), (8, 14), (14, 20), (20, 40)):
        s = (P[:, 2] >= lo) & (P[:, 2] < hi); print("  closest horizontal distance of duct material to the nozzle axis, z %2d..%2d mm: %s" % (lo, hi, ("%.1f mm (at x %.1f, y %.1f)" % (r[s].min(), *P[s][r[s].argmin()][:2])) if s.any() else "no material"))
    tr = cKDTree(B); d, i = tr.query(P); print("  closest 3D distance duct -> heater block: %.1f mm" % d.min()); d2, _ = cKDTree(Nz).query(P); print("  closest 3D distance duct -> nozzle part: %.1f mm" % d2.min())
    low = P[P[:, 2] < P[:, 2].min() + 2.0]; c = low.mean(0); print("  lowest 2 mm band of the duct: centroid (%.1f, %.1f, %.1f), horizontal distance from the nozzle axis %.1f mm, height above the bed %.1f mm" % (*c, np.hypot(c[0], c[1]), P[:, 2].min() + 0.3))
    fo = (R @ np.array([-5.0, -17.0, 10.0]) + t) - tip; print("  fan outlet centre (nozzle frame) (%.1f, %.1f, %.1f); straight distance to the nozzle tip %.1f mm; to the lowest-band centroid %.1f mm" % (*fo, np.linalg.norm(fo), np.linalg.norm(c - fo)))
    return dict(r=r, P=P)
# stock Hybrid: the duct part (y_local < -20.5) of the mount, our branch only (x_local < -5.1)
D = DESIGNS["stock_owner7_s0"]; Pp = load_parts(D); R, t = fan_frame(D); mount = [m for n, m in Pp["body"] if "Fan_Mount" in n][0]
analyse("stock Hybrid mount, our branch (x_local < -5.1, y_local < -20.5)", D, mount, Pp["v6"], R, t, local_filter=lambda l: (l[:, 1] < -20.5) & (l[:, 0] < -5.1))
analyse("stock Hybrid mount, whole duct part (both branches)", D, mount, Pp["v6"], R, t, local_filter=lambda l: l[:, 1] < -20.5)
# Pro stock bracket: outlet bracket part (the duct), and inlet part for reference
D = DESIGNS["pro_stock"]; Pp = load_parts(D); R, t = fan_frame(D); print("pro body parts:", [(n[:34], round(abs(m.volume))) for n, m in Pp["body"]])
for n, m in Pp["body"]:
    if "Outlet" in n: analyse("BigBox Pro bracket: %s" % n[:30], D, m, Pp["v6"], R, t)
# our s0 duct (duct only)
D = DESIGNS["stock_owner7_s0"]; Pp = load_parts(D); R, t = fan_frame(D); s0 = trimesh.load("duct/out/s0.stl"); analyse("our s0 duct", D, s0, Pp["v6"], R, t)
