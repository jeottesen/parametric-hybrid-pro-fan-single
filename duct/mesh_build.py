"""Mesh stage without OpenCascade: builds the outer / air (/ fins) shells of a base_v2 design directly (duct/geom/mesher.py) and writes them to the design directory (duct/geom/paths.py): parts/outer_mesh.npz, air_mesh.npz, fins_mesh.npz (exact meshes, authoritative),
parts/outer.stl, air.stl (for tools such as the overhang check), parts/assembly_frame, mesh.json (volumes, triangle counts, even-odd check) and stage_mesh.json. Runs in the lbm venv (no CadQuery). The spec must validate (duct/geom/spec.py).
usage: python -I duct/mesh_build.py <name>      (CadQuery remains available for STEP export and for smooth_loft designs: python -I duct/base_v2_cq.py)"""

import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
os.chdir(ROOT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "sim"))
import numpy as np
from geom import invariants as I
from geom import mesher as M
from geom import paths as PA
from geom import spec as SPEC

name = sys.argv[1]
t0 = time.time()
P = SPEC.load_spec("duct/params/%s.json" % name)
if P.get("smooth_loft"):
    print("smooth_loft designs need the CadQuery builder (python -I duct/base_v2_cq.py)")
    sys.exit(2)
D = PA.design_dir(name, P=P)
pd = os.path.join(D, "parts")  # the id comes from the spec as written
import base_v2_cq as _b

P = _b.resolve_placement(P)  # exit.place solved (cached) before meshing
for f in (
    "outer.stl",
    "air.stl",
    "fins.stl",
    "outer_mesh.npz",
    "air_mesh.npz",
    "fins_mesh.npz",
):  # no stale parts from another build
    if os.path.exists(os.path.join(pd, f)):
        os.remove(os.path.join(pd, f))
sh = M.shells(P)
info = {}
viol = []
import trimesh

for k, (V, F) in sh.items():
    np.savez_compressed(os.path.join(pd, k + "_mesh.npz"), v=V.astype(np.float32), f=F.astype(np.uint32))
    if k != "fins":
        trimesh.Trimesh(V, F, process=False).export(os.path.join(pd, k + ".stl"))
    out, vs, vo = I.occupied_vs_signed(V, F, k)
    viol += out
    info[k] = {"triangles": int(len(F)), "signed_mm3": vs, "occupied_mm3": vo}
    print("%s: %d triangles, signed volume %.0f mm3 (even-odd %.0f)" % (k, len(F), vs, vo))
open(os.path.join(pd, "assembly_frame"), "w").write("1")
with open(os.path.join(D, "mesh.json"), "w") as f:
    json.dump(
        {"design_id": os.path.basename(D), "shells": info, "violations": [v._asdict() for v in viol]}, f, indent=1
    )
PA.write_stage(
    D,
    "mesh",
    "reject" if viol else "ok",
    reason=",".join(sorted({v.code for v in viol})) or None,
    wall_s=round(time.time() - t0, 2),
    **{k: v["signed_mm3"] for k, v in info.items()},
)
for v in viol:
    print("INVARIANT VIOLATION %s: %s" % (v.code, v.message))
print("mesh stage: %s in %.2f s -> %s" % ("rejected" if viol else "ok", time.time() - t0, D))
sys.exit(3 if viol and not os.environ.get("ALLOW_INVALID") else 0)
