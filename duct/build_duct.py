"""LEGACY: retired, kept for old results only (see duct/LEGACY.md). Combine the CadQuery solids of one duct (duct/out/<name>_parts) with manifold3d into a watertight duct STL, and fuse it with the fixed base for the printability check.
usage (lbm venv): python -I duct/build_duct.py <name>  -> duct/out/<name>.stl (duct only, for the sims) and duct/out/<name>_print.stl (base + duct as ONE part, for Orca)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..")); os.chdir(ROOT)
import numpy as np, trimesh, manifold3d as m3
from pymeshfix import MeshFix
name = sys.argv[1]; pd = "duct/out/%s_parts" % name
def man(path):
    m = trimesh.load(path); m.merge_vertices(); trimesh.repair.fix_normals(m); trimesh.repair.fill_holes(m)
    if not m.is_watertight:
        mf = MeshFix(np.asarray(m.vertices, float), np.asarray(m.faces, int)); mf.repair(); m = trimesh.Trimesh(mf.points, np.asarray(mf.faces).reshape(-1, 3))
    x = m3.Manifold(m3.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32))); assert x.status() == m3.Error.NoError and not x.is_empty(), path; return x
def save(x, path):
    me = x.to_mesh(); t = trimesh.Trimesh(me.vert_properties[:, :3].astype(float), me.tri_verts, process=False); t.export(path); return t
ring, air, arm_out, arm_air, bore = (man("%s/%s.stl" % (pd, k)) for k in ("ring_out", "air", "arm_out", "arm_air", "bore"))
body = ((ring + (arm_out - bore)) - air) - (arm_air - bore)
t = save(body, "duct/out/%s.stl" % name); print("duct: watertight %s volume %.0f mm3 triangles %d" % (t.is_watertight, abs(t.volume), len(t.faces)))
base = man("data/alt/split/base_bbdual.stl"); fused = base + body                      # touching faces at the interface; the fuse needs overlap or contact
t2 = save(fused, "duct/out/%s_print.stl" % name); print("base+duct: watertight %s volume %.0f mm3, bodies %d" % (t2.is_watertight, abs(t2.volume), len(t2.split(only_watertight=False))))
