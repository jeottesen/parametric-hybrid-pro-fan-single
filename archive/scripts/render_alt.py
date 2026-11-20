"""Render the BB Dual shroud assembly (data/alt/assembly) from many angles. usage: render_alt.py out.png [fan_file]"""
import os, sys, glob
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(os.path.join(HERE, ".."))
import numpy as np, trimesh
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.colors import to_rgb
fanf = "fan_solid_file_model"; AD = sys.argv[2] if len(sys.argv) > 2 else "assembly2"; SHR = sys.argv[3] if len(sys.argv) > 3 else "shroud_zs-1"
COL = {"carriage": "darkorange", "trap_front": "peru", "trap_rear": "chocolate", "ir_mount": "tab:green", "V6_break": "silver", "V6_block": "silver", "V6_sink": "silver", "nozzle": "gold", SHR: "tab:blue", fanf: "dimgray"}
parts = [(trimesh.load(f"data/alt/{AD}/{n}.stl"), c, n) for n, c in COL.items()]
tip = [m for m, c, n in parts if n == "nozzle"][0].bounds[0, 2]; allv = np.vstack([m.vertices for m, _, _ in parts]); c0 = (allv.min(0) + allv.max(0)) / 2; r = (allv.max(0) - allv.min(0)).max() / 2 * .85
L = np.array([.4, -.5, .8]); L /= np.linalg.norm(L)
views = [("iso front-left", 28, -60), ("iso front-right", 28, -120), ("iso rear-right", 28, 60), ("iso rear-left", 28, 120), ("front", 0, -90), ("side (from +X)", 0, 0), ("side (from -X)", 0, 180), ("top", 90, -90), ("underside", -55, -60)]
fig = plt.figure(figsize=(20, 15)); fig.suptitle("BB Dual fan shroud (blue) in place of the stock fan mount: fan (grey) stays on its stock holes, shroud on its front face, rear bearing clamp (dark orange) behind it; V6 as in the v2 file; bed 0.3 mm under the tip", fontsize=11)
for k, (t, el, az) in enumerate(views):
    ax = fig.add_subplot(3, 3, k + 1, projection="3d"); ax.set_axis_off(); ax.set_title(t, fontsize=9)
    bx = np.array([[c0[0] - r, c0[1] - r], [c0[0] + r, c0[1] - r], [c0[0] + r, c0[1] + r], [c0[0] - r, c0[1] + r]]); ax.add_collection3d(Poly3DCollection([[(x, y, tip - .3) for x, y in bx]], facecolors=(.85, .9, 1, .25), edgecolor="lightgray"))
    for m, c, n in parts:
        tri = m.vertices[m.faces]; sh = .4 + .6 * np.abs(m.face_normals @ L); ax.add_collection3d(Poly3DCollection(tri, facecolors=np.array(to_rgb(c))[None] * sh[:, None], edgecolor="none"))
    ax.set_xlim(c0[0] - r, c0[0] + r); ax.set_ylim(c0[1] - r, c0[1] + r); ax.set_zlim(c0[2] - r, c0[2] + r); ax.set_box_aspect((1, 1, 1)); ax.view_init(el, az)
plt.tight_layout(); plt.savefig(sys.argv[1], dpi=60)
