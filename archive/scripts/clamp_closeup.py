"""Clean close-up: rear bearing clamp (opaque) + fan (see-through) + screw lines. usage: clamp_closeup.py out.png [with_shroud]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "sim")); os.chdir(os.path.join(HERE, ".."))
import numpy as np, trimesh
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.colors import to_rgb
from designs import DESIGNS, fan_frame
A = "data/alt/assembly3/"; Rf, tf = fan_frame(DESIGNS["hybrid_1v6_right_seat"]); X, Y, Z = Rf[:, 0], Rf[:, 1], Rf[:, 2]
parts = [("trap_rear", "chocolate", 1.0), ("fan_solid_file_model", "dimgray", .45)] + ([("shroud_zs-1", "tab:blue", .30)] if len(sys.argv) > 2 else [])
M = {n: trimesh.load(A + n + ".stl") for n, _, _ in parts}; L = np.array([.4, -.5, .8]); L /= np.linalg.norm(L)
c0 = tf + 10 * Y + 4 * Z; r = 30
fig = plt.figure(figsize=(21, 14)); views = [("from above, front", 40, -70), ("from above, rear", 40, 110), ("from the side (+X)", 8, 0), ("from the side (-X)", 8, 180), ("from the fan face (looking along the screws)", 0, -90), ("from below", -50, -60)]
for k, (t, el, az) in enumerate(views):
    ax = fig.add_subplot(2, 3, k + 1, projection="3d"); ax.set_axis_off(); ax.set_title(t, fontsize=10)
    for n, c, al in parts:
        m = M[n]; tri = m.vertices[m.faces]; sh = .4 + .6 * np.abs(m.face_normals @ L); fc = np.concatenate([np.array(to_rgb(c))[None] * sh[:, None], np.full((len(tri), 1), al)], 1); ax.add_collection3d(Poly3DCollection(tri, facecolors=fc, edgecolor="none"))
    for p, col in (((-17.7, 17.7), "red"), ((17.7, 17.7), "red"), ((17.7, -17.7), "magenta")):
        a = tf + p[0] * X + p[1] * Y - 12 * Z; b = tf + p[0] * X + p[1] * Y + 30 * Z; ax.plot(*zip(a, b), color=col, lw=2)
    ax.set_xlim(c0[0] - r, c0[0] + r); ax.set_ylim(c0[1] - r, c0[1] + r); ax.set_zlim(c0[2] - r, c0[2] + r); ax.set_box_aspect((1, 1, 1)); ax.view_init(el, az)
plt.suptitle("rear bearing clamp (dark orange) holds the fan (grey, see-through) with two screws at the top ears (red lines); the third ear (magenta) has a hole in the mount but none in the clamp", fontsize=11)
plt.tight_layout(); plt.savefig(sys.argv[1], dpi=55)
