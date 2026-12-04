"""Combine the solids of a stock-style duct (fan-local STLs from duct/stock_like_cq.py) with manifold3d: duct = outer - (air - fins); pose it with the stock design's fan frame; fuse with the stock base.
usage (lbm venv): python -I duct/build_stock_like.py <name>            -> duct/out/<name>.stl (duct only) and <name>_print.stl (base + duct, ONE part)   [frozen flat layout, used by quick_stock.sh]
       python -I duct/build_stock_like.py <name> --dir D     -> D/duct.stl, D/print.stl (+ _mesh.npz, invariants.json, stage_bool.json); parts read from D/parts (exact *_mesh.npz preferred over STL)   [duct/geom/paths.py layout, used by quick_v2.sh]"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "sim"))
os.chdir(ROOT)
import manifold3d as m3
import mount_base
import numpy as np
import trimesh
from pymeshfix import MeshFix

from designs import DESIGNS, fan_frame

sys.path.insert(0, os.path.join(HERE))
from geom import invariants as INV
from geom import paths as _PA

VIOL = []  # stage invariants (duct/geom/invariants.py): collected, printed, written to duct/out/<name>_invariants.json; a violation stops the run unless ALLOW_INVALID=1
_a = [x for x in sys.argv[1:] if not x.startswith("--")]
name = _a[0]
DIR = sys.argv[sys.argv.index("--dir") + 1] if "--dir" in sys.argv else None
pd = os.path.join(DIR, "parts") if DIR else os.path.join(_PA.OUT, "%s_parts" % name)
R, t = fan_frame(DESIGNS["stock_owner7_s0"])
OUT = lambda new, legacy: (
    os.path.join(DIR, new) if DIR else os.path.join(_PA.OUT, "%s%s" % (name, legacy))
)  # output path in the design directory or the frozen flat layout
import time as _time

_T0 = _time.time()
ASSEMBLY = os.path.exists(pd + "/assembly_frame")  # parts already in the assembly frame (duct/pro_like_cq.py)


def man(path, pose=False):
    if path.endswith(".stl") and os.path.exists(
        path[:-4] + "_mesh.npz"
    ):  # exact mesh from duct/mesh_build.py: straight into manifold3d, no STL, no repair
        z = np.load(path[:-4] + "_mesh.npz")
        x = m3.Manifold(m3.Mesh(vert_properties=z["v"].astype(np.float32), tri_verts=z["f"].astype(np.uint32)))
        if x.status() != m3.Error.NoError or x.is_empty():
            raise ValueError(path + " (exact mesh) is not a valid manifold")
        return x
    m = trimesh.load(path)
    m.merge_vertices()
    trimesh.repair.fix_normals(m)
    trimesh.repair.fill_holes(m)
    if not m.is_watertight:
        mf = MeshFix(np.asarray(m.vertices, float), np.asarray(m.faces, int))
        mf.repair()
        m = trimesh.Trimesh(mf.points, np.asarray(mf.faces).reshape(-1, 3))
    if pose and not ASSEMBLY:
        m.vertices = m.vertices @ R.T + t
    x = m3.Manifold(
        m3.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32))
    )
    if x.status() != m3.Error.NoError or x.is_empty():
        raise ValueError(path + " is not a valid manifold")
    return x


def drop_slivers(x, name, min_mm3=1.0):
    """remove zero-volume sheet components (left by tessellated twisted lofts) so the body count reflects real solids. A dropped component with a non-negligible SIGNED volume (for example an inverted body) is a violation, not a sliver."""
    parts = x.decompose()
    keep = [c for c in parts if c.volume() >= min_mm3]
    if len(keep) == len(parts):
        return x
    for c in parts:
        if c.volume() < min_mm3:
            VIOL.extend(INV.dropped_component(c.volume(), name))
    print("%s: dropped %d sliver component(s) under %.0f mm3" % (name, len(parts) - len(keep), min_mm3))
    return m3.Manifold.batch_boolean(keep, m3.OpType.Add) if len(keep) > 1 else keep[0]


def save(x, path):
    me = x.to_mesh()
    tm = trimesh.Trimesh(me.vert_properties[:, :3].astype(float), me.tri_verts, process=False)
    comps = tm.split(only_watertight=False)
    if len(comps) > 1:
        big = max(comps, key=lambda q: len(q.faces))
        for q in comps:  # only zero-volume fragments may be left out here; a second real body (a detached arm) used to be dropped without a word, and the later volume guard compared two numbers taken after the drop
            if q is not big:
                VIOL.extend(
                    INV.dropped_component(
                        float(q.volume), "%s mesh component (%d faces)" % (os.path.basename(path), len(q.faces))
                    )
                )
        tm = big
        print(
            "%s: kept the largest of %d mesh components (%d faces; the rest are zero-area fragments)"
            % (os.path.basename(path), len(comps), len(tm.faces))
        )  # the fragments make the later mesh repair keep the wrong piece
    tm.export(path)
    np.savez_compressed(
        path[:-4] + "_mesh.npz", v=me.vert_properties[:, :3].astype(np.float32), f=me.tri_verts.astype(np.uint32)
    )
    return (
        tm  # exact manifold topology next to the STL (the STL round trip merges coincident vertices and can break it)
    )


for k in (
    "outer",
    "air",
):  # self-intersection / inversion check on the raw lofted shells (signed volume hides a folded loft)
    if os.path.exists("%s/%s_mesh.npz" % (pd, k)):
        z_ = np.load("%s/%s_mesh.npz" % (pd, k))
        Vk, Fk = z_["v"].astype(float), z_["f"].astype(int)
    else:
        mt = trimesh.load("%s/%s.stl" % (pd, k))
        mt.merge_vertices()
        Vk, Fk = mt.vertices, mt.faces
    v_, vs_, vo_ = INV.occupied_vs_signed(Vk, Fk, k)
    VIOL.extend(v_)
    print("%s shell: signed %.0f mm3, even-odd occupied %.0f mm3" % (k, vs_, vo_))
outer, air = man(pd + "/outer.stl", True), man(pd + "/air.stl", True)
if os.path.exists(pd + "/fins.stl") or os.path.exists(pd + "/fins_mesh.npz"):
    air = air - man(pd + "/fins.stl", True)
duct = drop_slivers(outer - air, "duct")
v_air_in = (outer ^ air).volume()
td = save(duct, OUT("duct.stl", ".stl"))
print("duct: watertight %s volume %.0f mm3 triangles %d" % (td.is_watertight, abs(td.volume), len(td.faces)))
base = man(str(mount_base.ensure()))
fused = drop_slivers(base + duct, "base+duct")
v_ov = (base ^ duct).volume()
VIOL.extend(INV.balance(outer.volume(), v_air_in, duct.volume(), base.volume(), v_ov, fused.volume()))
tp = save(fused, OUT("print.stl", "_print.stl"))
ncomp = len(fused.decompose())
VIOL.extend(INV.one_body(len(duct.decompose()), "duct") + INV.one_body(ncomp, "base+duct"))
print(
    "base+duct: watertight %s volume %.0f mm3, real bodies (manifold components) %d, overlap volume duct x base %.1f mm3"
    % (tp.is_watertight, abs(tp.volume), ncomp, (base ^ duct).volume())
)
print(
    "component volumes:",
    sorted(round(c.volume()) for c in fused.decompose()),
    "| base alone:",
    sorted(round(c.volume()) for c in base.decompose()),
    "| duct alone:",
    sorted(round(c.volume()) for c in duct.decompose()),
)

import json as _json

_up = -np.array(_json.load(open("data/alt/split/cut.json"))["R"])[:, 2]
_dm = duct.to_mesh()
VIOL.extend(
    INV.below_plate(_dm.vert_properties[:, :3], base.to_mesh().vert_properties[:, :3], _up)
)  # print frame: ring plate flat
mz = fused.to_mesh()
bz = base.to_mesh()
MET = INV.thick_material(mz.vert_properties[:, :3], mz.tri_verts, bz.vert_properties[:, :3], bz.tri_verts)
MET["overlap_mm3"] = v_ov
MET["print_mm3"] = fused.volume()
print("material audit: duct %.0f mm3, thick (>= 3 mm regions) %.0f mm3" % (MET["duct_mm3"], MET["thick_mm3"]))
from geom import spec as _SPEC

_ID = _SPEC.design_id(
    _json.load(open("duct/params/%s.json" % name))
)  # identity of the geometry that was built (sha1 of the canonical spec without name/note)
_json.dump(
    {"design_id": _ID, "violations": [{"code": v.code, "message": v.message} for v in VIOL], "metrics": MET},
    open(OUT("invariants.json", "_invariants.json"), "w"),
    indent=1,
)
for v in VIOL:
    print("INVARIANT VIOLATION %s: %s" % (v.code, v.message))
print(
    "invariants: %s"
    % ("all hold" if not VIOL else "%d violation(s): %s" % (len(VIOL), ", ".join(sorted({v.code for v in VIOL}))))
)
if DIR:
    from geom import paths as _PA

    _PA.write_stage(
        DIR,
        "bool",
        "reject" if VIOL else "ok",
        reason=",".join(sorted({v.code for v in VIOL})) or None,
        wall_s=round(_time.time() - _T0, 2),
        duct_mm3=MET["duct_mm3"],
        print_mm3=MET["print_mm3"],
        bond_mm3=MET["overlap_mm3"],
        thick_mm3=MET["thick_mm3"],
    )
if VIOL and not os.environ.get("ALLOW_INVALID"):
    sys.exit(3)
