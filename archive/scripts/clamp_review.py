"""Rear bearing clamp + fan + shroud: sections through the screw lines, close-up views and the play (how far the fan+shroud can move before it clashes). usage: clamp_review.py"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "sim")); os.chdir(os.path.join(HERE, ".."))
import numpy as np, trimesh
from scipy import ndimage
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.colors import to_rgb
from designs import DESIGNS, fan_frame
A = "data/alt/assembly3/"; Rf, tf = fan_frame(DESIGNS["hybrid_1v6_right_seat"]); X, Y, Z = Rf[:, 0], Rf[:, 1], Rf[:, 2]       # fan local axes in the v2 frame; Z = ear axis (clamp is at -Z, shroud plate at +Z)
M = {n: trimesh.load(A + n + ".stl") for n in ["carriage", "trap_front", "trap_rear", "ir_mount", "shroud_zs-1", "fan_solid_file_model", "V6_break", "V6_block", "V6_sink", "nozzle"]}
print("fan-local axes in the v2 frame: x %s  y(up in the fan's frame) %s  z(ear axis, clamp -> fan -> shroud) %s" % (X.round(2).tolist(), Y.round(2).tolist(), Z.round(2).tolist()))
COL = {"trap_rear": "chocolate", "fan_solid_file_model": "dimgray", "shroud_zs-1": "tab:blue", "carriage": "darkorange", "ir_mount": "tab:green", "trap_front": "peru"}
# ---- sections through the screw lines: plane y_local = 17.7 (top two ears), x_local = 17.7 (right ears) ----
fig, axs = plt.subplots(1, 3, figsize=(24, 9))
for ax, (lab, nrm, a1, a2, off) in zip(axs, (("through the two TOP ears (fan local y = 17.7): horizontal = fan x, vertical = along the screws", Y, X, Z, 17.7 * Y), ("through the RIGHT-hand ears (fan local x = 17.7)", X, Y, Z, 17.7 * X), ("through the LEFT-hand side (x = -17.7): only the top ear has a screw", X, Y, Z, -17.7 * X))):
    o = tf + off
    for n, c in COL.items():
        s = M[n].section(plane_origin=o, plane_normal=nrm)
        if s is None: continue
        for e in s.discrete:
            q = e - tf; ax.plot(q @ a1, q @ a2, color=c, lw=1.2)
    for p in ((-17.7, 17.7), (17.7, 17.7), (17.7, -17.7)):
        h = (p[0] if a1 is X else p[1]); ax.plot([h, h], [-12, 30], "r--", lw=.8)
    ax.axhline(0, color="gray", lw=.5); ax.axhline(20, color="gray", lw=.5); ax.text(-30, 1, "fan z=0 face", fontsize=8); ax.text(-30, 21, "fan z=20 face", fontsize=8)
    ax.set_xlim(-32, 32); ax.set_ylim(-14, 32); ax.set_aspect("equal"); ax.grid(alpha=.3); ax.set_title(lab, fontsize=9); ax.set_ylabel("mm along the screw axis (clamp at the bottom, shroud on top)")
plt.suptitle("rear bearing clamp (dark orange) | fan (grey) | shroud (blue); red dashed = screw lines through the ear holes", fontsize=11); plt.tight_layout(); plt.savefig("runs/clamp_fan_sections.png", dpi=50); plt.close()
# ---- close-up 3D views around the clamp ----
allb = np.vstack([M[n].bounds for n in ("trap_rear", "fan_solid_file_model")]); c0 = tf + 6 * Y + 8 * Z; r = 34
L = np.array([.4, -.5, .8]); L /= np.linalg.norm(L)
fig = plt.figure(figsize=(21, 14)); views = [("from above-front", 35, -70), ("from above-rear", 35, 110), ("from the side (+X)", 10, 0), ("from the side (-X)", 10, 180), ("from the front (fan face)", 5, -90), ("from below", -45, -60)]
for k, (t, el, az) in enumerate(views):
    ax = fig.add_subplot(2, 3, k + 1, projection="3d"); ax.set_axis_off(); ax.set_title(t, fontsize=9)
    for n, c, al in (("trap_rear", "chocolate", 1), ("fan_solid_file_model", "dimgray", .55), ("shroud_zs-1", "tab:blue", .35), ("carriage", "darkorange", .25)):
        m = M[n]; tri = m.vertices[m.faces]; sh = .4 + .6 * np.abs(m.face_normals @ L); fc = np.concatenate([np.array(to_rgb(c))[None] * sh[:, None], np.full((len(tri), 1), al)], 1); ax.add_collection3d(Poly3DCollection(tri, facecolors=fc, edgecolor="none"))
    for p in ((-17.7, 17.7), (17.7, 17.7), (17.7, -17.7)):
        a = tf + p[0] * X + p[1] * Y - 8 * Z; b = tf + p[0] * X + p[1] * Y + 30 * Z; ax.plot(*zip(a, b), color="red", lw=1.5)
    ax.set_xlim(c0[0] - r, c0[0] + r); ax.set_ylim(c0[1] - r, c0[1] + r); ax.set_zlim(c0[2] - r, c0[2] + r); ax.set_box_aspect((1, 1, 1)); ax.view_init(el, az)
plt.suptitle("rear bearing clamp (dark orange, opaque), fan (grey), shroud (blue, see-through), carriage (faint); red = screw lines", fontsize=11); plt.tight_layout(); plt.savefig("runs/clamp_fan_views.png", dpi=50); plt.close()
# ---- play: slide the fan + shroud (rigid unit) and the fan alone, measure clash growth ----
DX = .3; lo = np.vstack([m.bounds[0] for m in M.values()]).min(0) - 12; hi = np.vstack([m.bounds[1] for m in M.values()]).max(0) + 12; shp = np.ceil((hi - lo) / DX).astype(int)
def vox(m):
    p, _ = trimesh.sample.sample_surface(m, int(m.area / (DX * .4) ** 2) + 1000, seed=1); i = np.floor((p - lo) / DX).astype(int); ok = ((i >= 0) & (i < shp)).all(1); g = np.zeros(shp, bool); g[tuple(i[ok].T)] = True; return ndimage.binary_fill_holes(g)
def moved(m, d): o = m.copy(); o.apply_translation(d); return o
fixed = {n: vox(M[n]) for n in ("carriage", "trap_front", "trap_rear", "ir_mount", "V6_break", "V6_block", "V6_sink", "nozzle")}; Fixed = np.zeros(shp, bool); [Fixed.__ior__(v) for v in fixed.values()]
rows = {}
for axn, ax_ in (("fan-local y (up/down in the fan's frame, about 65 deg from the horizontal)", Y), ("world Z (straight up/down)", np.array([0, 0, 1.])), ("fan-local x (side to side, along the clamp)", X)):
    print("\nslide fan + shroud together along", axn)
    for s in (-6, -4, -3, -2, -1, -0.5, 0, 0.5, 1, 2, 3, 4, 6):
        F = vox(moved(M["fan_solid_file_model"], s * ax_)); S = vox(moved(M["shroud_zs-1"], s * ax_)); cf = float((F & Fixed).sum() * DX ** 3); cs = float((S & Fixed).sum() * DX ** 3)
        print("  %+5.1f mm   fan vs rest of the head %5.0f mm3 | shroud vs rest of the head %5.0f mm3" % (s, cf, cs))
