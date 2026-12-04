"""STEP export of a base_v2 design as true B-rep, assembly frame mm (the coordinates of the STEP files in data/hybrid_v2): the duct alone, and the printed part = the stock mount's base (mount cut at fan-local y = BASE_CUT_Y) fused with the duct.
usage (herome venv, CadQuery): python -I duct/export_step_v2.py <name> <outdir> [--print-frame]   -> <outdir>/<name>_duct_only.step, <outdir>/<name>_print_part.step
--print-frame moves both solids rigidly into the print frame of the mount piece (geom/printframe.py: across, along, height from its back-left corner on the bed) after the checks, so the files sit on the bed as printed.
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
import mount_base
import trimesh
from geom import paths as PA
from geom import printframe as PF
from geom import spec as SPEC

args = [a for a in sys.argv[1:] if a != "--print-frame"]
print_frame = len(args) != len(sys.argv) - 1
name, out = args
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
base = mount_base.base_solid()  # the fetched stock mount cut at BASE_CUT_Y (sim/mount_base.py)
bv = base.val().Volume()
print(
    "base       valid %s solids %d B-rep %.0f mm3 (mesh base 5894)"
    % (base.val().isValid(), len(base.solids().vals()), bv)
)
part = base.union(duct)
ok2 = report("print part", part, D + "/print.stl")
if ok and ok2:
    if print_frame:
        # rigid (det +1), so volumes and validity are those just checked
        matrix, offset = PF.assembly_to_print(*base_v2_cq.fan_pose())
        # a Plane whose axes are the matrix columns carries x -> matrix @ x + offset; OCC's gp_Trsf refuses a raw 3x4 matrix as "non-orthogonal" at float precision
        print_plane = cq.Plane(origin=tuple(offset), xDir=tuple(matrix[:, 0]), normal=tuple(matrix[:, 2]))
        to_print = cq.Matrix(cq.Location(print_plane).wrapped.Transformation())
        duct = duct.newObject([duct.val().transformShape(to_print)])
        part = part.newObject([part.val().transformShape(to_print)])
    cq.exporters.export(duct, os.path.join(out, "%s_duct_only.step" % name))
    cq.exporters.export(part, os.path.join(out, "%s_print_part.step" % name))
    print("wrote", out)
else:
    print("NOT WRITTEN: a check failed")
    sys.exit(1)
