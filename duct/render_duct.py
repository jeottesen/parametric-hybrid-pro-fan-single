"""Quick renders of a duct design: base+duct with the nozzle/V6 and fan for context. usage: python -I duct/render_duct.py <name> -> duct/out/<name>_views.png (iso, side, front, from below / bed view)"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
os.chdir(ROOT)
sys.path.insert(0, "sim")
import matplotlib
import numpy as np
import trimesh

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from designs import DESIGNS, load_parts

name = sys.argv[1]
NOZ = np.array([325.88, -258.65, 458.45])
duct = trimesh.load("duct/out/%s.stl" % name)
base = trimesh.load(os.environ.get("BASE", "data/alt/split/base_bbdual.stl"))
D = DESIGNS[os.environ.get("DESIGN", "bbdual_owner7_s0")]
P = load_parts(D)
v6 = trimesh.util.concatenate(P["v6"])
fan = trimesh.load("data/blower/owner_blower.stl")
sys.path.insert(0, "sim")
from designs import fan_frame

Rf, tf = fan_frame(D)
fan.vertices = fan.vertices @ Rf.T + tf
items = [(v6, "#8a8f98", 1.0), (fan, "#4c78a8", 0.18), (base, "#c9b48a", 0.9), (duct, "#d95f02", 1.0)]
fig = plt.figure(figsize=(16, 11))
views = [("iso", 25, -50), ("iso 2", 25, 130), ("front (-Y side)", 8, -90), ("bed view (from below)", -89, -90)]
for i, (t, el, az) in enumerate(views):
    ax = fig.add_subplot(2, 2, i + 1, projection="3d")
    for m, c, a in items:
        mm = m.copy()
        mm.vertices = mm.vertices - NOZ
        tris = mm.vertices[mm.faces]
        n = mm.face_normals
        light = np.clip(0.55 + 0.45 * (n @ np.array([0.3, -0.5, 0.8]) / np.linalg.norm([0.3, -0.5, 0.8])), 0.25, 1)
        base_rgb = np.array(matplotlib.colors.to_rgb(c))
        cols = np.c_[base_rgb[None] * light[:, None], np.full(len(n), a)]
        pc = Poly3DCollection(tris, facecolors=cols, edgecolors="none")
        ax.add_collection3d(pc)
    ax.set_xlim(-45, 45)
    ax.set_ylim(-45, 45)
    ax.set_zlim(-10, 50)
    ax.set_box_aspect((1, 1, 0.6))
    ax.view_init(el, az)
    ax.set_title(t)
    ax.set_xlabel("x")
    ax.set_ylabel("y")
fig.suptitle(
    "%s: orange = parametric duct, tan = fixed base, grey = V6, blue = fan (see-through); axes in mm from the nozzle axis/tip"
    % name
)
plt.tight_layout()
plt.savefig("duct/out/%s_views.png" % name, dpi=90)
print("wrote duct/out/%s_views.png" % name)
