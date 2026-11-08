"""BB Dual shroud placed FROM THE FAN: the fan stays in its seated stock position (ears on the stock mount holes and into the rear bearing clamp), the shroud's ring plate takes the
stock fan mount's place (plate at w 15.5..23.2 mm along the ear axis, ears matched to the three lug holes). Then checks where the shroud's nozzle slot lands and what it clashes with.
usage: build_alt_assembly2.py -> data/alt/assembly2/*.stl + pose2.json"""
import os, sys, json, itertools
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "sim")); os.chdir(os.path.join(HERE, ".."))
import numpy as np, trimesh
from scipy import ndimage
from designs import DESIGNS, fan_frame
sh = trimesh.load("data/alt/BB_Dual_original_Z_Stop_Part_Fan_Shroud.stl"); Rr = np.load("data/alt/ref_to_v2_R.npy"); Tr = np.load("data/alt/ref_to_v2_t.npy")
Rf, tf = fan_frame(DESIGNS["hybrid_1v6_right_seat"])                      # fan local -> v2 (seated on the stock mount holes)
H = np.array(json.load(open("data/alt/lug_holes.json"))["holes_uv"]); nr = np.array([-0.894, 0, 0.447]); nr /= np.linalg.norm(nr); e1 = np.array([0, 1, 0.]); e2 = np.cross(nr, e1)
ear = np.array([[-17.7, 17.7], [17.7, -17.7], [17.7, 17.7]])
PLATE = (306.19, 313.94); MOUNT_W = (15.5, 23.2)                          # plate offsets along the ring axis (shroud frame) and the stock mount's hole range along the ear axis (fan frame)
fan = trimesh.load("data/hybrid_v2/09_4020fan_v1.stl"); R0 = np.array(DESIGNS["hybrid_1v6_right"]["fan_R"], float); t0 = np.array(DESIGNS["hybrid_1v6_right"]["fan_t"], float); fan.vertices = (fan.vertices - t0) @ R0
def affine(zs, Rm, shift, w0):          # fan local -> shroud ref frame
    def f(P): xy = np.c_[zs * P[:, 0], P[:, 1]] @ Rm.T + shift; w = w0 + zs * P[:, 2]; return xy[:, :1] * e1 + xy[:, 1:2] * e2 + w[:, None] * nr
    return f
def solve(zs, perm_best=True):
    out = []
    for perm in itertools.permutations(range(3)):
        P = ear * np.array([zs, 1.0]); Q = H[list(perm)]; pc, qc = P.mean(0), Q.mean(0); U, _, Vt = np.linalg.svd((P - pc).T @ (Q - qc)); Rm = (U @ Vt).T
        if np.linalg.det(Rm) < 0: continue
        out.append((np.sqrt((((P - pc) @ Rm.T + qc - Q) ** 2).sum(1).mean()), Rm, qc - pc @ Rm.T, Rm @ np.array([0, -1.0])))
    return sorted(out, key=lambda o: o[0])[0]
def to_v2_frame_of_fan(f, w0):          # build the rigid map shroud-ref -> v2: v2 = Rf @ local + tf, ref = f(local)  =>  local = f^-1(ref)
    L = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1.]]); Pr = f(L); A = np.c_[Pr, np.ones(4)]; M = np.linalg.solve(A, L)    # ref -> local (affine, rows)
    Rl = M[:3].T; tl = M[3]                                        # local = Rl @ ref + tl
    Rm_ = Rf @ Rl; tm = Rf @ tl + tf; return Rm_, tm              # v2 = Rm_ @ ref + tm
D2 = "data/hybrid_v2/"
head = {"carriage": D2 + "04_Hybrid_v1_1_0_X_Carriage_v1.stl", "trap_front": D2 + "05_Hybrid_v1_1_0_Bearing_Trap_Front_v1.stl", "trap_rear": D2 + "06_Hybrid_v1_1_0_Bearing_Trap_Rear_v1.stl", "ir_mount": D2 + "07_Hybrid_v1_1_0_Ir_Mount_v1.stl",
        "V6_break": D2 + "00_E3D_V6_Hotend_v1_Heat_Break_E3D_V6_Heat_Break_v3.stl", "V6_block": D2 + "01_E3D_V6_Hotend_v1_Heater_Block_E3D_V6_Heater_Block_v5.stl", "V6_sink": D2 + "02_E3D_V6_Hotend_v1_HeatSink_E3D_V6_HeatSink_v4.stl", "nozzle": D2 + "03_E3D_V6_Hotend_v1_Nozzle_E3D_V6_Nozzle_v5_Component1.stl"}
H3 = {k: trimesh.load(v) for k, v in head.items()}; noz_v2 = H3["nozzle"].bounds.mean(0) * [1, 1, 0] + [0, 0, H3["nozzle"].bounds[0, 2]]; noz_ref = np.array([-62.4, 308.0, 635.6])
DX = .4; allb = np.vstack([m.bounds for m in H3.values()]); lo = allb.min(0) - 60; hi = allb.max(0) + 60; shp = np.ceil((hi - lo) / DX).astype(int)
def vox(m, fill):
    p, _ = trimesh.sample.sample_surface(m, int(m.area / (DX * .4) ** 2) + 1000, seed=1); i = np.floor((p - lo) / DX).astype(int); ok = ((i >= 0) & (i < shp)).all(1); g = np.zeros(shp, bool); g[tuple(i[ok].T)] = True
    return ndimage.binary_fill_holes(g) if fill else g
V = {k: vox(m, True) for k, m in H3.items()}; Vf = vox(trimesh.Trimesh(fan.vertices @ Rf.T + tf, fan.faces), True)
results = []
for zs in (-1, 1):
    rms, Rm, shift, out = solve(zs)
    for lab, w0 in (("plate on the fan's z=20 face side (stock mount side)", PLATE[1] + 20 - (MOUNT_W[1] - 20) - 0 if False else None), ):
        pass
    # plate must sit where the stock mount plate is: along the ear axis w' in MOUNT_W. With w_ref = w0 + zs*z (z = fan local z = w'), the plate offsets map to w' = zs*(w_ref - w0)
    for lab, w0 in (("plate at the stock mount's place (w' 15.5..23.2)", (PLATE[0] + MOUNT_W[1]) if zs == -1 else (PLATE[0] - MOUNT_W[0])),):
        f = affine(zs, Rm, shift, w0); Rm_, tm = to_v2_frame_of_fan(f, w0)
        shr = sh.copy(); shr.vertices = sh.vertices @ Rm_.T + tm
        # check the plate really maps to the mount's w range
        pl = np.array([nr * PLATE[0] + e1 * H[0][0] + e2 * H[0][1], nr * PLATE[1] + e1 * H[0][0] + e2 * H[0][1]]); w = ((pl @ Rm_.T + tm - tf) @ (Rf @ np.array([0, 0, 1.])))
        nz = noz_ref @ Rm_.T + tm; S = vox(shr, True)
        cl = {k: round(float((S & V[k]).sum() * DX ** 3)) for k in V}; cl["fan"] = round(float((S & Vf).sum() * DX ** 3))
        results.append((zs, w0, rms, Rm_, tm, shr)); print("zs %+d: ear-hole fit rms %.2f mm | plate maps to w' %.1f..%.1f | outlet dir in lug plane (%.2f,%.2f)" % (zs, rms, w[0], w[1], out[0], out[1]))
        print("      shroud nozzle point lands at %s vs the v2 nozzle %s -> offset %.1f mm | shroud lowest z %.1f (v2 tip %.1f)" % (nz.round(1).tolist(), noz_v2.round(1).tolist(), np.linalg.norm(nz - noz_v2), shr.bounds[0, 2], noz_v2[2]))
        print("      clash with:", cl)
json.dump([{"zs": r[0], "w0": r[1], "rms": r[2], "R": r[3].tolist(), "t": r[4].tolist()} for r in results], open("data/alt/pose2.json", "w"), indent=1)
os.makedirs("data/alt/assembly2", exist_ok=True)
for k, m in H3.items(): m.export("data/alt/assembly2/%s.stl" % k)
for i, r in enumerate(results): r[5].export("data/alt/assembly2/shroud_zs%+d.stl" % r[0])
fm = trimesh.Trimesh(fan.vertices @ Rf.T + tf, fan.faces); fm.export("data/alt/assembly2/fan_solid_file_model.stl")
own = trimesh.load("data/blower/owner_blower.stl"); trimesh.Trimesh(own.vertices @ Rf.T + tf, own.faces).export("data/alt/assembly2/fan_owner_blower.stl")
