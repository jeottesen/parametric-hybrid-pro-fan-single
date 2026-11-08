"""Assembly with the owner's BB Dual fan shroud in the Hybrid v2 frame: carriage + bearing traps + V6 (as in the v2 file) + shroud + blower placed on the shroud's ear holes.
usage: build_alt_assembly.py   -> data/alt/assembly/*.stl + pose.json"""
import os, sys, json, itertools
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.join(HERE, ".."))
import numpy as np, trimesh
from scipy import ndimage
from scipy.spatial import cKDTree
R = np.load("data/alt/ref_to_v2_R.npy"); T = np.load("data/alt/ref_to_v2_t.npy")
sh = trimesh.load("data/alt/BB_Dual_original_Z_Stop_Part_Fan_Shroud.stl")
# ---- ring-plate holes in the shroud's own (ref) frame: sections perpendicular to the ring axis ----
nr = np.array([-0.894, 0, 0.447]); nr /= np.linalg.norm(nr); e1 = np.array([0, 1, 0.]); e2 = np.cross(nr, e1)
holes = []
for off in np.arange(307.0, 313.5, 0.5):
    s = sh.section(plane_origin=nr * off, plane_normal=nr)
    if s is None: continue
    for e in s.discrete:
        uv = np.c_[e @ e1, e @ e2]; c = uv.mean(0); r = np.linalg.norm(uv - c, axis=1)
        if 1.2 < r.mean() < 2.5 and r.std() < .15 and len(e) > 10: holes.append((round(off, 1), c, r.mean()))
cs = np.array([h[1] for h in holes]); cl = np.round(cs / 3).astype(int)
uniq = {tuple(k): cs[(cl == k).all(1)].mean(0) for k in map(tuple, np.unique(cl, axis=0))}
H = np.array(list(uniq.values())); print("lug holes (u=Y, v) mm:", H.round(1).tolist(), " radius %.2f" % np.mean([h[2] for h in holes]))
assert len(H) == 3, "expected three ear holes"
# ---- fan: local frame, ear holes ----
fan_t0 = np.array([302.1119, -232.68016, 499.60655]); R0 = np.array([[-1, 0, 0], [0, 0.42262, 0.90631], [0, 0.90631, -0.42262]])
fan = trimesh.load("data/hybrid_v2/09_4020fan_v1.stl"); fan.vertices = (fan.vertices - fan_t0) @ R0          # local frame, z = thickness 0..20
ear = np.array([[-17.7, 17.7], [17.7, -17.7], [17.7, 17.7]])
# ---- candidates: z sign (fan z along +-nr), 2D rigid match of ears to holes (all permutations); outlet (-y local) must point toward the slab (+v side, up in the lug plot) ----
best = []
for zs in (1, -1):
    for perm in itertools.permutations(range(3)):
        P = ear * np.array([zs, 1.0]); Q = H[list(perm)]                                    # reflection in x when z is flipped (keeps a proper rotation in 3D)
        pc, qc = P.mean(0), Q.mean(0); U, _, Vt = np.linalg.svd((P - pc).T @ (Q - qc)); Rm = (U @ Vt).T
        if np.linalg.det(Rm) < 0: continue
        rms = np.sqrt((((P - pc) @ Rm.T + qc - Q) ** 2).sum(1).mean()); out = Rm @ np.array([0, -1.0]) * 1.0
        best.append((rms, zs, perm, Rm, qc - pc @ Rm.T, out))
best.sort(key=lambda b: b[0]); print("best ear-to-hole matches (rms mm, z sign, outlet direction in the lug plane (u,v)):")
for b in best[:6]: print("  rms %.2f  zs %+d  outlet -> (%.2f, %.2f)" % (b[0], b[1], b[5][0], b[5][1]))
json.dump({"holes_uv": H.tolist()}, open("data/alt/lug_holes.json", "w"))
np.save("data/alt/_best.npy", np.array([0]))
# ---- chosen pose: outlet toward the slab (+v) ----
rms, zs, perm, Rm, shift, out = [b for b in best if b[1] == -1][0]
def fan_to_ref(w0, m=fan):
    xy = np.c_[zs * m.vertices[:, 0], m.vertices[:, 1]] @ Rm.T + shift; w = w0 + zs * m.vertices[:, 2]
    out_ = m.copy(); out_.vertices = xy[:, :1] * e1 + xy[:, 1:2] * e2 + w[:, None] * nr; return out_
# ---- everything into the v2 frame, then check each candidate seat of the fan (front = +ring-axis side, rear = -ring-axis side) against the rest of the head ----
def to_v2(m): o = m.copy(); o.vertices = o.vertices @ R.T + T; return o
D2 = "data/hybrid_v2/"; head = {"carriage": D2 + "04_Hybrid_v1_1_0_X_Carriage_v1.stl", "trap front": D2 + "05_Hybrid_v1_1_0_Bearing_Trap_Front_v1.stl", "trap rear": D2 + "06_Hybrid_v1_1_0_Bearing_Trap_Rear_v1.stl",
        "V6 break": D2 + "00_E3D_V6_Hotend_v1_Heat_Break_E3D_V6_Heat_Break_v3.stl", "V6 block": D2 + "01_E3D_V6_Hotend_v1_Heater_Block_E3D_V6_Heater_Block_v5.stl", "V6 sink": D2 + "02_E3D_V6_Hotend_v1_HeatSink_E3D_V6_HeatSink_v4.stl", "nozzle": D2 + "03_E3D_V6_Hotend_v1_Nozzle_E3D_V6_Nozzle_v5_Component1.stl"}
H3 = {k: trimesh.load(v) for k, v in head.items()}; shr = to_v2(sh)
DX = .4; allb = np.vstack([m.bounds for m in list(H3.values()) + [shr]]); lo = allb.min(0) - 30; hi = allb.max(0) + 30; shp = np.ceil((hi - lo) / DX).astype(int)
def vox(m, fill):
    p, _ = trimesh.sample.sample_surface(m, int(m.area / (DX * .4) ** 2) + 1000, seed=1); i = np.floor((p - lo) / DX).astype(int); ok = ((i >= 0) & (i < shp)).all(1); g = np.zeros(shp, bool); g[tuple(i[ok].T)] = True
    return ndimage.binary_fill_holes(g) if fill else g
V = {k: vox(m, True) for k, m in H3.items()}; V["shroud"] = vox(shr, True)
print("shroud vs the v2 head parts (clash, mm3):", {k: round(float((V["shroud"] & V[k]).sum() * DX ** 3)) for k in H3})
cand = {"front side (fan on the carriage side of the ring)": 334.5, "rear side (fan outboard of the ring)": 304.5}
for lab, w0 in cand.items():
    F = vox(to_v2(fan_to_ref(w0)), True); print("%-52s clash: shroud %3.0f | " % (lab, (F & V["shroud"]).sum() * DX ** 3) + " | ".join("%s %.0f" % (k, (F & V[k]).sum() * DX ** 3) for k in H3))
json.dump({"R_ref_to_v2": R.tolist(), "T_ref_to_v2": T.tolist(), "lug_holes_uv": H.tolist(), "fan_zs": zs, "Rm": Rm.tolist(), "shift": shift.tolist(), "candidates_w0": cand}, open("data/alt/pose.json", "w"), indent=1)
# ---- write the assembly (rear/outboard seat; the only clash-free one) ----
os.makedirs("data/alt/assembly", exist_ok=True)
for k, m in H3.items(): m.export("data/alt/assembly/%s.stl" % k.replace(" ", "_"))
shr.export("data/alt/assembly/shroud.stl"); W0 = cand["rear side (fan outboard of the ring)"]
to_v2(fan_to_ref(W0)).export("data/alt/assembly/fan_solid_file_model.stl")
own = trimesh.load("data/blower/owner_blower.stl"); to_v2(fan_to_ref(W0, own)).export("data/alt/assembly/fan_owner_blower.stl")
print("wrote data/alt/assembly (fan at ring-axis offset w0 = %.1f; ear-hole fit rms %.2f mm)" % (W0, rms))
