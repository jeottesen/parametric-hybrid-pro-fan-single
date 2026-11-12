"""Split the stock Hybrid fan mount at fan-local y = BASE_CUT_Y (-20.5, sim/designs.py) with manifold3d and keep the base (y > -20.5) in the assembly frame: data/alt/split/base_stock.stl (design stock_owner7_s0 pose).
The base is a fixed INPUT of every build (boolean, fit, plate height), so it is tracked in data/ and not kept in the ignored duct/out/ (it was until 2026-11-10).
usage (lbm venv): python -I duct/make_stock_base.py"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "sim"))
os.chdir(ROOT)
import manifold3d as m3
import numpy as np
import trimesh
from pymeshfix import MeshFix

from designs import BASE_CUT_Y, DESIGNS, fan_frame, load_parts

D = DESIGNS["stock_owner7_s0"]
P = load_parts(D)
R, t = fan_frame(D)
m = [m for n, m in P["body"] if "Fan_Mount" in n][0].copy()
m.merge_vertices()
trimesh.repair.fill_holes(m)
if not m.is_watertight:
    mf = MeshFix(np.asarray(m.vertices, float), np.asarray(m.faces, int))
    mf.repair()
    m = trimesh.Trimesh(mf.points, np.asarray(mf.faces).reshape(-1, 3))
print("stock mount watertight %s volume %.0f" % (m.is_watertight, abs(m.volume)))
loc = m.copy()
loc.vertices = (loc.vertices - t) @ R  # fan-local
X = m3.Manifold(
    m3.Mesh(vert_properties=np.asarray(loc.vertices, np.float32), tri_verts=np.asarray(loc.faces, np.uint32))
)
if X.status() != m3.Error.NoError:
    raise ValueError("the local stock mesh is not a valid manifold")
base = X.trim_by_plane(
    [0, -1, 0], 20.5
)  # keeps points with n.x >= offset  ->  -y >= 20.5 -> y <= -20.5 ; we want y > -20.5, so flip below
base = X.trim_by_plane([0, 1, 0], BASE_CUT_Y)
me = base.to_mesh()
b = trimesh.Trimesh(me.vert_properties[:, :3].astype(float), me.tri_verts, process=False)
b.vertices = b.vertices @ R.T + t
b.export(sys.argv[1] if len(sys.argv) > 1 else "data/alt/split/base_stock.stl")
print(
    "base (y > -20.5): watertight %s volume %.0f mm3, bounds(fan-local) y %.1f..%.1f"
    % (b.is_watertight, abs(b.volume), ((b.vertices - t) @ R)[:, 1].min(), ((b.vertices - t) @ R)[:, 1].max())
)
