"""Rotate the V6 about its vertical (nozzle) axis in the BB Dual shroud assembly (data/alt/assembly2) and report clashes per angle. usage: rotate_v6.py [angle to write]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.join(HERE, ".."))
import numpy as np, trimesh
from scipy import ndimage
A = "data/alt/assembly2/"; names = ["V6_break", "V6_block", "V6_sink", "nozzle"]; V6 = {n: trimesh.load(A + n + ".stl") for n in names}
other = {n: trimesh.load(A + n + ".stl") for n in ["carriage", "trap_front", "trap_rear", "ir_mount", "shroud_zs-1", "fan_solid_file_model"]}
nz = V6["nozzle"].bounds; cx, cy = nz[:, 0].mean(), nz[:, 1].mean(); print("nozzle axis x %.2f y %.2f" % (cx, cy))
def rot(m, deg):
    a = np.radians(deg); c, s = np.cos(a), np.sin(a); o = m.copy(); d = o.vertices - [cx, cy, 0]; o.vertices = np.c_[d[:, 0] * c - d[:, 1] * s + cx, d[:, 0] * s + d[:, 1] * c + cy, o.vertices[:, 2]]; return o
DX = .3; allb = np.vstack([m.bounds for m in list(V6.values()) + list(other.values())]); lo = allb.min(0) - 5; hi = allb.max(0) + 5; shp = np.ceil((hi - lo) / DX).astype(int)
def vox(m):
    p, _ = trimesh.sample.sample_surface(m, int(m.area / (DX * .4) ** 2) + 1000, seed=1); i = np.floor((p - lo) / DX).astype(int); g = np.zeros(shp, bool); g[tuple(i.T)] = True; return ndimage.binary_fill_holes(g)
O = {k: vox(m) for k, m in other.items()}
rows = []
for deg in range(0, 360, 5):
    B = vox(rot(V6["V6_block"], deg)); N = vox(rot(V6["nozzle"], deg)); tot = {k: float(((B | N) & v).sum() * DX ** 3) for k, v in O.items()}
    rows.append((deg, tot)); print("%3d deg  " % deg + "  ".join("%s %3.0f" % (k.replace("_zs-1", "").replace("_solid_file_model", ""), v) for k, v in tot.items() if v > 0.5) + ("  <- clear" if all(v < 0.5 for v in tot.values()) else ""))
if len(sys.argv) > 1:
    d = float(sys.argv[1]); os.makedirs(A + "../assembly3", exist_ok=True)
    for n in names: rot(V6[n], d).export("data/alt/assembly3/%s.stl" % n)
    print("wrote rotated V6 at", d)
