"""Slot linkage for the BB Dual shroud: fan + shroud + three M3 rods move as ONE rigid unit along the clamp's slots (fan-local y), everything else fixed.
Slots (from the clamp CAD): x -17.0 and +17.7, y 17.0..23.0 (6.0 mm, 3.4 wide); at rest the screws sit at the bottom of the slots (y 17.0), where the stock mount and the shroud lug holes also sit.
usage: linkage.py        -> data/alt/linkage/s<mm>/*.stl, runs/linkage_table.txt, runs/linkage_views.png"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "sim")); os.chdir(os.path.join(HERE, ".."))
import numpy as np, trimesh
from scipy import ndimage
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.colors import to_rgb
from designs import DESIGNS
R0 = np.array(DESIGNS["hybrid_1v6_right"]["fan_R"], float); t0 = np.array(DESIGNS["hybrid_1v6_right"]["fan_t"], float); X, Y, Z = R0[:, 0], R0[:, 1], R0[:, 2]
A = "data/alt/assembly3/"; SLOT_LEN = 6.0; SLOT_X = (-17.0, 17.7); REST_Y = 17.0
fixed = {n: trimesh.load(A + n + ".stl") for n in ["carriage", "trap_front", "trap_rear", "ir_mount", "V6_break", "V6_block", "V6_sink", "nozzle"]}
shroud = trimesh.load(A + "shroud_zs-1.stl")
fan = trimesh.load("data/hybrid_v2/09_4020fan_v1.stl"); fan.apply_translation(0.23 * X - 0.47 * Y)       # file pose, nudged so the fan's ear holes straddle the rods (file ears are 0.7 mm wider than the clamp's slot pitch)
def rod(x, y, w0, w1, r):
    c = trimesh.creation.cylinder(radius=r, height=w1 - w0, sections=24); c.apply_transform(trimesh.geometry.align_vectors([0, 0, 1], Z)); c.apply_translation(t0 + x * X + y * Y + (w0 + w1) / 2 * Z); return c
def rods():
    parts = []
    for x in SLOT_X: parts += [rod(x, REST_Y, -3.0, 27.7, 1.45), rod(x, REST_Y, 27.7, 30.5, 2.75)]                       # shank through clamp slot, ear and shroud plate + head
    parts += [rod(17.71, -17.68, 6.0, 27.7, 1.45), rod(17.71, -17.68, 27.7, 30.5, 2.75)]                                    # third screw: shroud plate + fan ear only (no slot in the clamp there)
    return trimesh.util.concatenate(parts)
rd = rods(); tip = fixed["nozzle"].bounds[0, 2]; bed = tip - 0.3
DX = .3; allb = np.vstack([m.bounds for m in list(fixed.values()) + [shroud, fan, rd]]); lo = allb.min(0) - 8; hi = allb.max(0) + 14; shp = np.ceil((hi - lo) / DX).astype(int)
def vox(m, fill=True):
    p, _ = trimesh.sample.sample_surface(m, int(m.area / (DX * .4) ** 2) + 1000, seed=1); i = np.floor((p - lo) / DX).astype(int); ok = ((i >= 0) & (i < shp)).all(1); g = np.zeros(shp, bool); g[tuple(i[ok].T)] = True
    return ndimage.binary_fill_holes(g) if fill else g
FV = {k: vox(m) for k, m in fixed.items()}
def moved(m, s): o = m.copy(); o.apply_translation(s * Y); return o
lines = ["slot travel s (mm along fan-local y = up; 0 = screws at the bottom of the slots = file/stock position; max %.1f)" % SLOT_LEN,
         " s     height gained   shroud lowest z   shroud bottom above bed   clash with fixed parts (mm3): shroud | fan | rods   (clamp, carriage, traps, IR, V6)"]
base = {}
for s in (0, 1, 2, 3, 4, 5, 6):
    sh, fa, ro = moved(shroud, s), moved(fan, s), moved(rd, s); Sv, Fv, Rv = vox(sh), vox(fa), vox(ro)
    cl = lambda G: {k: float((G & v).sum() * DX ** 3) for k, v in FV.items()}; cs, cf, cr = cl(Sv), cl(Fv), cl(Rv)
    if s == 0: base = (sum(cs.values()), sum(cf.values()), sum(cr.values()))
    lines.append("%4.1f   %5.2f mm        %6.2f            %5.2f mm                 %4.0f | %4.0f | %4.0f   worst single part: shroud %s %.0f" % (s, s * Z[2] * 0 + s * Y[2], sh.bounds[0, 2], sh.bounds[0, 2] - bed, sum(cs.values()), sum(cf.values()), sum(cr.values()), max(cs, key=cs.get), max(cs.values())))
    d = f"data/alt/linkage/s{s}"; os.makedirs(d, exist_ok=True); sh.export(d + "/shroud.stl"); fa.export(d + "/fan.stl"); ro.export(d + "/rods.stl")
open("runs/linkage_table.txt", "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
# ---- renders at s = 0, 3, 6 ----
COL = {"carriage": "darkorange", "trap_front": "peru", "trap_rear": "chocolate", "ir_mount": "tab:green", "V6_break": "silver", "V6_block": "silver", "V6_sink": "silver", "nozzle": "gold"}
L = np.array([.4, -.5, .8]); L /= np.linalg.norm(L); allv = np.vstack([m.vertices for m in list(fixed.values()) + [shroud]]); c0 = (allv.min(0) + allv.max(0)) / 2; r = (allv.max(0) - allv.min(0)).max() / 2 * .8
fig = plt.figure(figsize=(21, 20)); views = [("iso front-left", 28, -60), ("side (from +X)", 0, 0), ("front", 0, -90)]
for row, s in enumerate((0, 3, 6)):
    d = f"data/alt/linkage/s{s}"; items = [(m, COL[n]) for n, m in fixed.items()] + [(trimesh.load(d + "/shroud.stl"), "tab:blue"), (trimesh.load(d + "/fan.stl"), "dimgray"), (trimesh.load(d + "/rods.stl"), "red")]
    for col, (t, el, az) in enumerate(views):
        ax = fig.add_subplot(3, 3, row * 3 + col + 1, projection="3d"); ax.set_axis_off(); ax.set_title(f"slot travel s = {s} mm ({s * Y[2]:.1f} mm higher) - {t}", fontsize=9)
        bx = np.array([[c0[0] - r, c0[1] - r], [c0[0] + r, c0[1] - r], [c0[0] + r, c0[1] + r], [c0[0] - r, c0[1] + r]]); ax.add_collection3d(Poly3DCollection([[(x, y, bed) for x, y in bx]], facecolors=(.85, .9, 1, .3), edgecolor="lightgray"))
        for m, c in items:
            tri = m.vertices[m.faces]; sh_ = .4 + .6 * np.abs(m.face_normals @ L); ax.add_collection3d(Poly3DCollection(tri, facecolors=np.array(to_rgb(c))[None] * sh_[:, None], edgecolor="none"))
        ax.set_xlim(c0[0] - r, c0[0] + r); ax.set_ylim(c0[1] - r, c0[1] + r); ax.set_zlim(c0[2] - r, c0[2] + r); ax.set_box_aspect((1, 1, 1)); ax.view_init(el, az)
plt.suptitle("BB Dual shroud + fan + 3 rods (red) sliding as one unit in the clamp's slots; V6, clamp, carriage fixed; bed plane 0.3 mm under the tip", fontsize=11); plt.tight_layout(); plt.savefig("runs/linkage_views.png", dpi=50)
