"""Closed STL of the FLUID domain of the stock-mount case (domain box minus all solids), so OpenLB can treat 'inside the STL' as fluid and put Bouzidi curved walls on its surface.
Solids: stock Hybrid fan mount, carriage, bearing traps, IR mount, V6 (4 parts), the file's solid 4020 fan block in the corrected pose (back face on the clamp ledge), bed plane, lid.
usage: python -I build_fluid_stl.py <outdir>  -> fluid.stl (mm), inlet.txt, geom_stl.txt
Needs the lbmpy venv (trimesh, manifold3d, pymeshfix)."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", "..")); sys.path.insert(0, os.path.join(ROOT, "sim")); os.chdir(ROOT)
import numpy as np, trimesh, manifold3d as m3
from pymeshfix import MeshFix
from designs import DESIGNS, load_parts, fan_frame, OUT_FACE_Y, OUT_X, OUT_Z
out = sys.argv[1]; FAN = sys.argv[2] if len(sys.argv) > 2 else "solid"; DESIGN = sys.argv[3] if len(sys.argv) > 3 else "stock_owner7_s0"; os.makedirs(out, exist_ok=True)      # FAN: solid | hollow | hollow_capped | housing
D = dict(DESIGNS[DESIGN]); D.pop("fan_model", None)            # load_parts then returns the file's solid fan block (closed solid)
P = load_parts(D); parts = [(n, m) for n, m in P["body"]] + [("v6_%d" % i, m) for i, m in enumerate(P["v6"])]
Rf, tf_ = fan_frame(D)
if FAN == "solid": parts.append(("fan", P["fan"]))
else:                                                                         # the owner's hollow 4020 blower: two closed solids (housing, impeller), placed with the same pose
    for i, lm in enumerate(trimesh.load("data/blower/owner_blower.stl").split(only_watertight=False)):      # tessellation of the owner's two closed solids (housing, impeller), then the same pose as the solid block
        if FAN == "housing" and abs(abs(lm.volume) - 6029) > 300: continue                       # housing only: the impeller is replaced by the actuator slab in the case file
        lm = lm.copy(); lm.vertices = lm.vertices @ Rf.T + tf_; parts.append(("blower_solid_%d" % i, lm))
def manifold_of(m):
    return m3.Manifold(m3.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32)))
sol = []
for n, m in parts:
    mm = m.copy(); mm.merge_vertices(); mm.remove_unreferenced_vertices(); trimesh.repair.fix_normals(mm); trimesh.repair.fill_holes(mm); how = "as is"
    if not mm.is_watertight:
        mf = MeshFix(np.asarray(mm.vertices, float), np.asarray(mm.faces, int)); mf.repair(); mm = trimesh.Trimesh(mf.points, np.asarray(mf.faces).reshape(-1, 3), process=True); trimesh.repair.fix_normals(mm); how = "pymeshfix"
    man = manifold_of(mm); ok = man.status() == m3.Error.NoError and not man.is_empty()
    print("%-45s watertight %s (%s) manifold %s volume %.0f mm3" % (n[:45], mm.is_watertight, how, ok, abs(mm.volume))); assert ok, "could not make %s manifold" % n
    sol.append(man)
dxm = 0.5; B = json.load(open("runs/%s_0.5_g0.3.json" % DESIGN)); org = np.array(B["origin"], float); nx, ny, nz = B["shape"]; bed = float(B["bed_z"])
big = 6.0
bedbox = m3.Manifold.cube([nx * dxm + 2 * big, ny * dxm + 2 * big, 8.0], center=False).translate([org[0] - big, org[1] - big, bed - 0.001 - 8.0])             # bed top just below the first fluid layer
lidbox = m3.Manifold.cube([nx * dxm + 2 * big, ny * dxm + 2 * big, 8.0], center=False).translate([org[0] - big, org[1] - big, org[2] + (nz - 1.5) * dxm])      # lid: top node layer is solid
extra = []
if FAN == "hollow_capped":                                                   # plug the round intake bore (centre (0,0), radius 13.49 mm, housing top wall z 18.4..20) so the housing has no leak path to ambient
    cap = m3.Manifold.cylinder(1.5, 13.9, 13.9, 96); Mx = np.hstack([Rf, (tf_ + Rf @ np.array([0.0, 0.0, 18.5]))[:, None]]); extra.append(cap.transform(Mx.tolist())); print("intake bore capped")
solid = m3.Manifold.batch_boolean(sol + extra + [bedbox, lidbox], m3.OpType.Add)
domain = m3.Manifold.cube([(nx + 1) * dxm + 2.0, (ny + 1) * dxm + 2.0, (nz + 1) * dxm + 2.0], center=False).translate([org[0] - dxm - 1.0, org[1] - dxm - 1.0, org[2] - dxm - 1.0])
fluid = domain - solid; me = fluid.to_mesh(); V = me.vert_properties[:, :3].astype(float); F = me.tri_verts
t = trimesh.Trimesh(V, F, process=False); t.export(out + "/fluid.stl"); print("fluid STL: %d triangles, watertight %s, volume %.0f mm3 (domain %.0f)" % (len(F), t.is_watertight, abs(t.volume), (nx + 1) * (ny + 1) * (nz + 1) * dxm ** 3))
R, tf = fan_frame(D); n0 = R @ np.array([0.0, -1.0, 0.0]); area = (OUT_X[1] - OUT_X[0]) * (OUT_Z[1] - OUT_Z[0]); u = 1.428e-3 / (area * 1e-6)
with open(out + "/inlet.txt", "w") as f:
    f.write(" ".join("%.9g" % v for v in R.flatten()) + "\n" + " ".join("%.9g" % (v * 1e-3) for v in tf) + "\n")
    f.write("%.9g %.9g %.9g %.9g %.9g %.9g\n" % ((OUT_FACE_Y - 0.3) * 1e-3, dxm * 1e-3, OUT_X[0] * 1e-3, OUT_X[1] * 1e-3, OUT_Z[0] * 1e-3, OUT_Z[1] * 1e-3))
open(out + "/geom_stl.txt", "w").write("%d %d %d\n%.9g\n%.9g %.9g %.9g\n%.9g %.9g %.9g\n%d\n" % (nx, ny, nz, dxm * 1e-3, org[0] * 1e-3, org[1] * 1e-3, org[2] * 1e-3, u * n0[0], u * n0[1], u * n0[2], int(round((bed - org[2]) / dxm))))
print("inlet speed %.3f m/s along %s" % (u, n0.round(3).tolist()))
