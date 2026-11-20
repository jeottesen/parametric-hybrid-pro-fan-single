"""Robust cavity test with manifold3d booleans (no polygon fill): cut the stock mount at fan-local y = -23.6, plug that plane, subtract the mount from a box and split the remaining fluid into connected components.
A closed pocket appears as its own small component; anything connected to the outside is part of the big one. usage (lbm venv): python -I stock_duct/cavity.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(ROOT, "sim")); os.chdir(ROOT)
import numpy as np, trimesh, manifold3d as m3
from pymeshfix import MeshFix
from designs import DESIGNS, load_parts, fan_frame
D = DESIGNS["stock_owner7_s0"]; P = load_parts(D); R, t = fan_frame(D)
m = [m for n, m in P["body"] if "Fan_Mount" in n][0].copy(); m.merge_vertices(); trimesh.repair.fill_holes(m)
if not m.is_watertight: mf = MeshFix(np.asarray(m.vertices, float), np.asarray(m.faces, int)); mf.repair(); m = trimesh.Trimesh(mf.points, np.asarray(mf.faces).reshape(-1, 3))
m.vertices = (m.vertices - t) @ R
X = m3.Manifold(m3.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32))); print("mount manifold ok:", X.status() == m3.Error.NoError)
for ycut in (-23.6, -26.0, -29.0):
    low = X.trim_by_plane([0, -1, 0], 0 - (-ycut) * 0 + ycut * -1 * -1) if False else X.trim_by_plane([0, -1, 0], -ycut)    # keep y <= ycut  (n.p >= offset with n = -y: -y >= -ycut)
    plug = m3.Manifold.cube([80, 1.0, 40], center=True).translate([-12, ycut + 0.5, 8])
    dom = m3.Manifold.cube([80, 30, 40], center=True).translate([-12, ycut - 15 + 1.0, 8]); fluid = dom - (low + plug)
    comps = fluid.decompose(); print("cut y = %.1f: %d fluid components" % (ycut, len(comps)))
    for c in sorted(comps, key=lambda c: c.volume()):
        bb = c.bounding_box(); print("   volume %9.0f mm3  x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f" % (c.volume(), bb[0], bb[3], bb[1], bb[4], bb[2], bb[5]))
