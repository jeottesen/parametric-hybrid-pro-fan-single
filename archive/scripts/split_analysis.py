"""Where do the stock mount and the BB Dual shroud split into a common base (ring plate + top bridge + lugs) and a duct? Fan-local frame, corrected pose.
usage: split_analysis.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "sim")); os.chdir(os.path.join(HERE, ".."))
import numpy as np, trimesh, shapely.geometry as g
from shapely.ops import unary_union
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.colors import to_rgb
from designs import DESIGNS, load_parts, fan_frame
M = {}
for key, name in (("stock mount", "stock_owner7_s0"), ("BB Dual shroud", "bbdual_owner7_s0")):
    D = DESIGNS[name]; P = load_parts(D); R, t = fan_frame(D); m = [m for n, m in P["body"] if "Fan_Mount" in n or "shroud" in n][0].copy(); m.vertices = (m.vertices - t) @ R; M[key] = m
def sec(m, y):
    s = m.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0]); return s
def area(s):
    if s is None: return 0.0
    try: return unary_union([g.Polygon(e[:, [0, 2]]).buffer(0) for e in s.discrete if len(e) > 3]).area
    except Exception: return float("nan")
print("fine scan around the transition (section area in mm2 | z extent):")
for y in np.arange(-15, -25.1, -1.0):
    print("  y %+6.1f   " % y + "   ".join("%s %5.0f | z %5.1f..%5.1f" % (k[:5], area(sec(m, y)), np.vstack(sec(m, y).discrete)[:, 2].min() if sec(m, y) else 0, np.vstack(sec(m, y).discrete)[:, 2].max() if sec(m, y) else 0) for k, m in M.items()))
YC = -20.0
# overlay of the two parts' sections at several heights
fig, axs = plt.subplots(1, 5, figsize=(26, 6))
for ax, y in zip(axs, (10.0, -10.0, -19.0, -21.0, -25.0)):
    for (k, m), c in zip(M.items(), ("tab:blue", "tab:orange")):
        s = sec(m, y)
        if s is None: continue
        for e in s.discrete: ax.plot(e[:, 0], e[:, 2], color=c, lw=1.2, label=k)
    ax.add_patch(plt.Rectangle((-19, 0), 28, 20, fill=False, ec="k", ls=":", lw=1)); ax.text(-18, 21.5, "fan outline x -19..9, z 0..20", fontsize=7)
    ax.set_aspect("equal"); ax.grid(alpha=.3); ax.set_title("section at fan-local y = %+.0f (horizontal x, vertical z along the screws)" % y, fontsize=9); ax.set_xlim(-50, 30); ax.set_ylim(-12, 28)
h, l = axs[0].get_legend_handles_labels(); axs[0].legend(dict(zip(l, h)).values(), dict(zip(l, h)).keys(), fontsize=8)
plt.tight_layout(); plt.savefig("runs/split_sections.png", dpi=50); plt.close()
# 3D renders: base (y > YC) vs duct (y < YC), both parts
L = np.array([.4, -.5, .8]); L /= np.linalg.norm(L); fig = plt.figure(figsize=(22, 12))
allv = np.vstack([m.vertices for m in M.values()]); c0 = (allv.min(0) + allv.max(0)) / 2; r = (allv.max(0) - allv.min(0)).max() / 2 * .8
for row, (k, m) in enumerate(M.items()):
    base = m.triangles_center[:, 1] > YC; tri = m.vertices[m.faces]; sh = .4 + .6 * np.abs(m.face_normals @ L)
    col = np.where(base[:, None], np.array(to_rgb("tab:blue"))[None], np.array(to_rgb("darkorange"))[None]) * sh[:, None]
    for i, (el, az) in enumerate(((25, -60), (25, 120), (0, 0), (0, -90))):
        ax = fig.add_subplot(2, 4, row * 4 + i + 1, projection="3d"); ax.set_axis_off(); ax.add_collection3d(Poly3DCollection(tri, facecolors=col, edgecolor="none"))
        ax.set_xlim(c0[0] - r, c0[0] + r); ax.set_ylim(c0[1] - r, c0[1] + r); ax.set_zlim(c0[2] - r, c0[2] + r); ax.set_box_aspect((1, 1, 1)); ax.view_init(el, az); ax.set_title("%s: blue = common base (y > %.0f), orange = duct" % (k, YC), fontsize=9)
plt.tight_layout(); plt.savefig("runs/split_proposal_views.png", dpi=50)
print("base share of the mesh area: " + ", ".join("%s %.0f%%" % (k, 100 * m.area_faces[m.triangles_center[:, 1] > YC].sum() / m.area) for k, m in M.items()))
