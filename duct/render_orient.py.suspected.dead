"""Render a part in its print frame (bed = grey plane, up = +Z), faces coloured by overhang: red = outside overhang < 45 deg, orange = passage overhang < 45 deg, blue = overhang < 30 deg only shown darker, grey = fine.
usage (herome venv): python -I duct/render_orient.py <label> <stl> <up x,y,z> <out.png> [air.stl|none]   (same rotation as orca/slice.py and duct/overhang_check.py)"""

import sys

import matplotlib
import numpy as np
import trimesh

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from scipy.spatial import cKDTree

label, stl, up, out = sys.argv[1:5]
airf = sys.argv[5] if len(sys.argv) > 5 else "none"
z = np.array([float(v) for v in up.split(",")])
z /= np.linalg.norm(z)
x = np.cross(z, [0.3, 0.5, 0.8])
x /= np.linalg.norm(x)
y = np.cross(z, x)
R = np.stack([x, y, z])


def load(f):
    m = trimesh.load(f)
    m.merge_vertices()
    m.vertices = m.vertices @ R.T
    return m


m = load(stl)
m.vertices -= [m.vertices[:, 0].mean(), m.vertices[:, 1].mean(), m.vertices[:, 2].min()]
n, cen = m.face_normals, m.triangles_center
slope = np.degrees(np.arccos(np.clip(-n[:, 2], -1, 1)))
ov = (n[:, 2] < 0) & (cen[:, 2] > 0.05)
if airf != "none":
    a = load(airf)
    a.vertices -= [0, 0, 0]
    pts, _ = trimesh.sample.sample_surface(a, int(a.area / 0.03), seed=0)
    # air was shifted by the part's own offset: recompute with the same offset
    off = load(stl).vertices
    off = [off[:, 0].mean(), off[:, 1].mean(), off[:, 2].min()]
    pts = pts - off
    passage = cKDTree(pts).query(cen)[0] < 0.3
else:
    passage = np.zeros(len(cen), bool)
col = np.tile([0.72, 0.74, 0.78], (len(cen), 1))
shade = 0.55 + 0.45 * np.clip(n @ np.array([0.3, -0.5, 0.8]) / 1.0, 0, 1)
col *= shade[:, None]
col[ov & (slope < 45) & ~passage] = [0.85, 0.15, 0.15]
col[ov & (slope < 45) & passage] = [1.0, 0.6, 0.0]
tri = m.triangles
ext = m.extents
c = m.bounds.mean(0)
r = ext.max() / 2 * 1.05
fig = plt.figure(figsize=(15, 5.2))
for i, (el, az, t) in enumerate([(25, -60, "3/4 view"), (0, -90, "side (looking along +Y)"), (90, -90, "top")]):
    ax = fig.add_subplot(1, 3, i + 1, projection="3d")
    pc = Poly3DCollection(tri, facecolors=col, edgecolor="none")
    ax.add_collection3d(pc)
    gx = np.array([[c[0] - r, c[1] - r], [c[0] + r, c[1] - r], [c[0] + r, c[1] + r], [c[0] - r, c[1] + r]])
    ax.add_collection3d(
        Poly3DCollection([[(p[0], p[1], 0) for p in gx]], facecolors=[(0.3, 0.6, 0.3, 0.25)], edgecolor="g")
    )
    ax.set_xlim(c[0] - r, c[0] + r)
    ax.set_ylim(c[1] - r, c[1] + r)
    ax.set_zlim(0, 2 * r)
    ax.set_box_aspect((1, 1, 1))
    ax.view_init(el, az)
    ax.set_title(t, fontsize=9)
    ax.set_xlabel("x")
    ax.set_ylabel("y")
    ax.set_zlabel("z (up, mm)")
    if el == 90:
        ax.set_zticks([])
fig.suptitle(
    "%s  |  up=(%s)  |  height %.1f mm  |  red = outside overhang <45 deg, orange = inside passage <45 deg, green = bed"
    % (label, up, ext[2]),
    fontsize=10,
)
fig.tight_layout()
fig.savefig(out, dpi=90)
print(out, "height", round(float(ext[2]), 1))
