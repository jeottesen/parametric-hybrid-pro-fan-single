"""STEP export of a base_v2 design as true B-rep, assembly frame mm (the coordinates of the STEP files in data/hybrid_v2): the duct alone, and the printed part = the stock mount's base (mount cut at fan-local y = BASE_CUT_Y) fused with the duct.
usage (herome venv, CadQuery): python -I duct/export_step_v2.py <name> <outdir>   -> <outdir>/<name>_duct_only.step, <outdir>/<name>_print_part.step
Checks before writing: solids valid, one solid, and the B-rep volumes against the meshes the simulations used (duct.stl, print.stl of the design directory) within 1.5 %: the mesh pipeline and the B-rep builder are two implementations of the same part."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
os.chdir(ROOT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "sim"))
import base_v2_cq
import cadquery as cq
import numpy as np
import trimesh
from geom import paths as PA
from geom import spec as SPEC

from designs import BASE_CUT_Y, DESIGNS, fan_frame

name, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
P = base_v2_cq.resolve_placement(SPEC.load_spec("duct/params/%s.json" % name))
parts = base_v2_cq.build(P)
duct = parts["outer"].cut(parts["air"])
D = PA.design_dir(name, create=False)


def report(label, wp, mesh_file):
    s = wp.val()
    n = len(wp.solids().vals())
    v = s.Volume()
    mv = abs(trimesh.load(mesh_file).volume)
    d = (v - mv) / mv
    print(
        "%-10s valid %s solids %d B-rep %.0f mm3 | mesh %.0f mm3 (%+.2f %%)" % (label, s.isValid(), n, v, mv, 100 * d)
    )
    return s.isValid() and n == 1 and abs(d) < 0.015


ok = report("duct", duct, D + "/duct.stl")
R, t = fan_frame(DESIGNS["stock_owner7_s0"])
R = np.asarray(R, float)
t = np.asarray(t, float)
mount = cq.importers.importStep(
    "data/hybrid_v2/08_Hybrid_v1_1_0_Fan_Mount_v1.step"
)  # the stock mount in the assembly frame
plane = cq.Plane(
    origin=tuple(t), xDir=tuple(R[:, 0]), normal=tuple(R[:, 2])
)  # the fan frame: local x, z axes; y = z cross x
half = (
    cq.Workplane(plane).transformed(offset=(-80, BASE_CUT_Y, -60)).box(160, 120, 140, centered=False)
)  # everything with fan-local y > BASE_CUT_Y
base = mount.intersect(half)
bv = base.val().Volume()
print(
    "base       valid %s solids %d B-rep %.0f mm3 (mesh base 5894)"
    % (base.val().isValid(), len(base.solids().vals()), bv)
)
part = base.union(duct)
ok2 = report("print part", part, D + "/print.stl")
if ok and ok2:
    cq.exporters.export(duct, os.path.join(out, "%s_duct_only.step" % name))
    cq.exporters.export(part, os.path.join(out, "%s_print_part.step" % name))
    print("wrote", out)
else:
    print("NOT WRITTEN: a check failed")
    sys.exit(1)
