"""Closed STL of the FLUID domain of the stock-mount case (domain box minus all solids), so OpenLB can treat 'inside the STL' as fluid and put Bouzidi curved walls on its surface.
Solids: stock Hybrid fan mount, carriage, bearing traps, IR mount, V6 (4 parts), the file's solid 4020 fan block in the corrected pose (back face on the clamp ledge), bed plane, lid.
usage: python -I build_fluid_stl.py <outdir>  -> fluid.stl (mm), inlet.txt, geom_stl.txt
Scenario B (env SCENARIO=cone; BED_DROP 12 mm, CONE_SLOPE 45 deg, CONE_TOP_R 2.5 mm): the bed is lowered BED_DROP below the usual bed plane, the domain is extended down by the same amount (so the grid gets BED_DROP/dx more layers),
and a truncated cone stands on the lowered bed with its flat top (radius CONE_TOP_R) at the usual 0.3 mm under the tip. Needs runs/<design>_cone<drop>_0.5.json from openlb_case/stock_stl/make_cone_base.py for the post-processing.
Needs the lbmpy venv (trimesh, manifold3d, pymeshfix)."""

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "sim"))
os.chdir(ROOT)
import manifold3d as m3
import numpy as np
import trimesh
from pymeshfix import MeshFix

from designs import DESIGNS, OUT_FACE_Y, fan_frame, fan_model, fan_slab, load_parts

sys.path.insert(0, os.path.join(ROOT, "duct"))
from geom import paths as PA

OUT_X, OUT_Z = fan_slab()  # the actuator slab's box for FAN_MODEL (sim/designs.py; default 2 = the whole spout section)
out = sys.argv[1]
FAN = sys.argv[2] if len(sys.argv) > 2 else "solid"
DESIGN = sys.argv[3] if len(sys.argv) > 3 else "stock_owner7_s0"
os.makedirs(out, exist_ok=True)  # FAN: solid | hollow | hollow_capped | housing
D = dict(DESIGNS[DESIGN])
D.pop("fan_model", None)  # load_parts then returns the file's solid fan block (closed solid)
P = load_parts(D)
if os.environ.get(
    "DUCT_STL"
):  # parametric duct (base + duct fused, the builder's *_print.stl, built at slot 0) replaces the shroud; shifted with the design's slot travel
    DUCT_MESH = None
    dm = trimesh.load(os.environ["DUCT_STL"])
    comps = dm.split(only_watertight=False)
    if len(comps) > 1:
        dm = max(comps, key=lambda q: len(q.faces))
        print("duct STL: kept the largest of %d components (zero-area fragments dropped)" % len(comps))
    DUCT_MESH = os.environ["DUCT_STL"][:-4] + "_mesh.npz"
    DUCT_MESH = (
        DUCT_MESH if os.path.exists(DUCT_MESH) else None
    )  # exact manifold mesh written by duct/build_stock_like.py (preferred over the STL)
    dm.apply_translation(np.array(D.get("mount_shift", [0, 0, 0]), float))
    P["body"] = [(n, m) for n, m in P["body"] if "shroud" not in n.lower() and "fan_mount" not in n.lower()] + [
        ("param_duct", dm)
    ]
    print("shroud replaced by", os.environ["DUCT_STL"])
parts = (
    [(n, m) for n, m in P["body"]]
    + [("v6_%d" % i, m) for i, m in enumerate(P["v6"])]
    + [("hot_end_fan_%d" % i, m) for i, m in enumerate(P.get("hot_end_fan", []))]
)
Rf, tf_ = fan_frame(D)
if FAN == "solid":
    parts.append(("fan", P["fan"]))
else:  # the owner's hollow 4020 blower: two closed solids (housing, impeller), placed with the same pose
    for i, lm in enumerate(
        trimesh.load("data/blower/owner_blower.stl").split(only_watertight=False)
    ):  # tessellation of the owner's two closed solids (housing, impeller), then the same pose as the solid block
        if FAN == "housing" and abs(abs(lm.volume) - 6029) > 300:
            continue  # housing only: the impeller is replaced by the actuator slab in the case file
        lm = lm.copy()
        lm.vertices = lm.vertices @ Rf.T + tf_
        parts.append(("blower_solid_%d" % i, lm))


def manifold_of(m):
    return m3.Manifold(
        m3.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32))
    )


sol = []
for n, m in parts:
    if n == "param_duct" and DUCT_MESH:  # exact topology from the boolean step: no repair, no STL round trip
        z = np.load(DUCT_MESH)
        vv = z["v"].astype(np.float32) + np.asarray(D.get("mount_shift", [0, 0, 0]), np.float32)
        man = m3.Manifold(m3.Mesh(vert_properties=vv, tri_verts=z["f"]))
        if man.status() != m3.Error.NoError or man.is_empty():
            raise ValueError("duct mesh npz not manifold")
        print(
            "%-45s exact mesh from %s manifold True volume %.0f mm3"
            % ("param_duct", os.path.basename(DUCT_MESH), man.volume())
        )
        sol.append(man)
        continue
    mm = m.copy()
    mm.merge_vertices()
    mm.remove_unreferenced_vertices()
    how = "as is"
    direct = None
    if (
        n == "param_duct"
    ):  # the duct STL came out of a manifold3d boolean, so manifold3d accepts it as is; trimesh's watertight test can fail on a few zero-area triangles and the repair below then keeps only a fragment (seen on the aimed bezier3d ducts)
        for cand in (mm, trimesh.Trimesh(mm.vertices, mm.faces[mm.area_faces > 1e-10], process=False)):
            try:
                man0 = manifold_of(cand)
            except Exception:  # noqa: S112 - try the next candidate mesh
                continue
            if (
                man0.status() == m3.Error.NoError
                and not man0.is_empty()
                and abs(man0.volume() - abs(mm.volume)) < 0.02 * abs(mm.volume)
            ):
                direct = (cand, man0)
                break
    if direct:
        mm, man, how = direct[0], direct[1], "direct (manifold3d accepts the mesh as is)"
    else:
        trimesh.repair.fix_normals(mm)
        trimesh.repair.fill_holes(mm)
    if not direct and not mm.is_watertight:
        mf = MeshFix(np.asarray(mm.vertices, float), np.asarray(mm.faces, int))
        mf.repair()
        mm = trimesh.Trimesh(mf.points, np.asarray(mf.faces).reshape(-1, 3), process=True)
        trimesh.repair.fix_normals(mm)
        how = "pymeshfix"
    if not direct:
        man = manifold_of(mm)
    ok = man.status() == m3.Error.NoError and not man.is_empty()
    print("%-45s watertight %s (%s) manifold %s volume %.0f mm3" % (n[:45], mm.is_watertight, how, ok, abs(mm.volume)))
    if not ok:
        raise ValueError("could not make %s manifold" % n)
    sol.append(man)
DXT = os.environ.get(
    "DX", "0.5"
)  # DX: grid spacing in mm (default 0.5; the base grid runs/<design>_<DX>_g0.3 comes from sim/build_scene.py)
dxm = float(DXT)
B = json.load(open("%s/%s_%s_g0.3.json" % (PA.BASE_DIR, DESIGN, DXT)))
org = np.array(B["origin"], float)
nx, ny, nz = B["shape"]
bed = float(B["bed_z"])
CONE = os.environ.get("SCENARIO", "flat") == "cone"
bed_flat = bed
if CONE:
    DROP = float(os.environ.get("BED_DROP", 12.0))
    SLOPE = float(os.environ.get("CONE_SLOPE", 45.0))
    R0 = float(os.environ.get("CONE_TOP_R", 2.5))
    if abs(DROP / dxm - round(DROP / dxm)) >= 1e-9:
        raise ValueError("BED_DROP must be a multiple of dx")
    org[2] -= DROP
    nz += int(round(DROP / dxm))
    bed -= DROP
    print("scenario B: bed lowered %.1f mm, domain nz %d, cone top r %.1f, slope %.0f deg" % (DROP, nz, R0, SLOPE))
CROP = os.environ.get(
    "CROP", ""
)  # CROP='x0,x1,y0,y1,z0,z1' (nozzle frame mm): simulate only this window and cut the domain at the blower's outlet (see duct/geom/crop.py, openlb_case/stock_crop)
if CROP:
    sys.path.insert(0, os.path.join(ROOT, "duct"))
    from geom import crop as CR

    i0, i1 = CR.window(org, (nx, ny, nz), dxm, CROP)
    org = org + i0 * dxm
    nx, ny, nz = [int(v) for v in (i1 - i0)]
    print("crop window %s: grid %d x %d x %d, origin %s" % (CROP, nx, ny, nz, org.round(2).tolist()))
big = 6.0
bedbox = m3.Manifold.cube([nx * dxm + 2 * big, ny * dxm + 2 * big, 8.0], center=False).translate(
    [org[0] - big, org[1] - big, bed - 0.001 - 8.0]
)  # bed top just below the first fluid layer
lidbox = m3.Manifold.cube([nx * dxm + 2 * big, ny * dxm + 2 * big, 8.0], center=False).translate(
    [org[0] - big, org[1] - big, org[2] + (nz - 1.5) * dxm]
)  # lid: top node layer is solid
extra = []
if CONE:  # truncated cone on the lowered bed; top just below the usual bed plane (same 0.3 mm gap to the tip), centred on the nozzle axis
    z_s = bed - 0.3
    hgt = (bed_flat - 0.001) - z_s
    cone = m3.Manifold.cylinder(hgt, R0 + hgt / math.tan(math.radians(SLOPE)), R0, 128).translate(
        [B["nozzles"][0][0], B["nozzles"][0][1], z_s]
    )
    extra.append(cone)
    print(
        "cone: base r %.2f mm at z %.2f, top r %.2f at z %.3f"
        % (R0 + hgt / math.tan(math.radians(SLOPE)), z_s, R0, bed_flat - 0.001)
    )
if (
    FAN == "hollow_capped"
):  # plug the round intake bore (centre (0,0), radius 13.49 mm, housing top wall z 18.4..20) so the housing has no leak path to ambient
    cap = m3.Manifold.cylinder(1.5, 13.9, 13.9, 96)
    Mx = np.hstack([Rf, (tf_ + Rf @ np.array([0.0, 0.0, 18.5]))[:, None]])
    extra.append(cap.transform(Mx.tolist()))
    print("intake bore capped")
solid = m3.Manifold.batch_boolean(sol + extra + [bedbox, lidbox], m3.OpType.Add)
domain = m3.Manifold.cube([(nx + 1) * dxm + 2.0, (ny + 1) * dxm + 2.0, (nz + 1) * dxm + 2.0], center=False).translate(
    [org[0] - dxm - 1.0, org[1] - dxm - 1.0, org[2] - dxm - 1.0]
)
fluid = domain - solid
if (
    CROP
):  # the blower is not simulated: everything upstream of the actuator slab (fan-local y > outlet face - 0.3 mm) is wall
    Rc, tc = fan_frame(D)
    inYc = OUT_FACE_Y - 0.3 + float(os.environ.get("INLET_SHIFT", 0.0)) + float(os.environ.get("CUT_OFFSET", 0.0))
    cutter = m3.Manifold.cube([400.0, 400.0, 400.0], center=True).translate([0.0, inYc + 200.0, 0.0])
    fluid = fluid - cutter.transform(np.hstack([np.asarray(Rc, float), np.asarray(tc, float)[:, None]]).tolist())
    print("cut: everything beyond fan-local y = %.2f mm is wall" % inYc)
me = fluid.to_mesh()
V = me.vert_properties[:, :3].astype(float)
F = me.tri_verts
t = trimesh.Trimesh(V, F, process=False)
t.export(out + "/fluid.stl")
print(
    "fluid STL: %d triangles, watertight %s, volume %.0f mm3 (domain %.0f)"
    % (len(F), t.is_watertight, abs(t.volume), (nx + 1) * (ny + 1) * (nz + 1) * dxm**3)
)
R, tf = fan_frame(D)
n0 = R @ np.array([0.0, -1.0, 0.0])
area = (OUT_X[1] - OUT_X[0]) * (OUT_Z[1] - OUT_Z[0])
u = 1.428e-3 / (area * 1e-6)
with open(out + "/inlet.txt", "w") as f:
    f.write(" ".join("%.9g" % v for v in R.flatten()) + "\n" + " ".join("%.9g" % (v * 1e-3) for v in tf) + "\n")
    f.write(
        "%.9g %.9g %.9g %.9g %.9g %.9g\n"
        % (
            (OUT_FACE_Y - 0.3 + float(os.environ.get("INLET_SHIFT", 0.0))) * 1e-3,
            dxm * 1e-3,
            OUT_X[0] * 1e-3,
            OUT_X[1] * 1e-3,
            OUT_Z[0] * 1e-3,
            OUT_Z[1] * 1e-3,
        )
    )
open(out + "/geom_stl.txt", "w").write(
    "%d %d %d\n%.9g\n%.9g %.9g %.9g\n%.9g %.9g %.9g\n%d\n"
    % (
        nx,
        ny,
        nz,
        dxm * 1e-3,
        org[0] * 1e-3,
        org[1] * 1e-3,
        org[2] * 1e-3,
        u * n0[0],
        u * n0[1],
        u * n0[2],
        int(round((bed - org[2]) / dxm)),
    )
)
print(
    "inlet speed %.3f m/s along %s | fan model %d: slab box x %.2f..%.2f z %.2f..%.2f"
    % (u, n0.round(3).tolist(), fan_model(), OUT_X[0], OUT_X[1], OUT_Z[0], OUT_Z[1])
)
