"""Render the support material Orca actually generated: part mesh (grey, translucent) + support extrusion moves from the G-code (red = support, orange = support interface).
usage (herome venv): python -I duct/render_supports.py <orca/out/dir> <title> <out.png>"""

import os
import re
import sys

import matplotlib
import trimesh

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Line3DCollection, Poly3DCollection

d, title, out = sys.argv[1:4]
gc = [f for f in os.listdir(d) if f.endswith(".gcode")][0]
x = y = z = 0.0
typ = ""
rel = True
segs = {"Support": [], "Support interface": []}
pe = 0.0
for line in open(os.path.join(d, gc), errors="ignore"):
    if line.startswith(";TYPE:"):
        typ = line[6:].strip()
        continue
    if line.startswith("M82"):
        rel = False
    elif line.startswith("M83"):
        rel = True
    if not line.startswith(("G0", "G1")):
        continue
    nx = re.search(r" X(-?[\d.]+)", line)
    ny = re.search(r" Y(-?[\d.]+)", line)
    nz = re.search(r" Z(-?[\d.]+)", line)
    ne = re.search(r" E(-?[\d.]+)", line)
    X = float(nx.group(1)) if nx else x
    Y = float(ny.group(1)) if ny else y
    Z = float(nz.group(1)) if nz else z
    ext = False
    if ne:
        e = float(ne.group(1))
        ext = (e > 0) if rel else (e > pe)
        pe = e if not rel else pe
    if ext and typ in segs and (nx or ny):
        segs[typ].append([(x, y, z), (X, Y, Z)])
    x, y, z = X, Y, Z
m = trimesh.load(os.path.join(d, "part.stl"))
tri = m.triangles
c = m.bounds.mean(0)
r = m.extents.max() / 2 * 1.05
fig = plt.figure(figsize=(15, 5.2))
for i, (el, az, t) in enumerate([(25, -60, "3/4 view"), (0, -90, "side (looking along +Y)"), (90, -90, "top")]):
    ax = fig.add_subplot(1, 3, i + 1, projection="3d")
    ax.add_collection3d(Poly3DCollection(tri, facecolors=(0.7, 0.72, 0.76, 0.18), edgecolor="none"))
    for k, col in (("Support", "#d62728"), ("Support interface", "#ff9900")):
        if segs[k]:
            ax.add_collection3d(Line3DCollection(segs[k], colors=col, linewidths=0.5))
    ax.set_xlim(c[0] - r, c[0] + r)
    ax.set_ylim(c[1] - r, c[1] + r)
    ax.set_zlim(0, 2 * r)
    ax.set_box_aspect((1, 1, 1))
    ax.view_init(el, az)
    ax.set_title(t, fontsize=9)
    if el == 90:
        ax.set_zticks([])
n = {k: len(v) for k, v in segs.items()}
fig.suptitle(
    "%s | slicer overhang threshold 45 deg | red = support, orange = support interface (%d + %d moves) | grey = part"
    % (title, n["Support"], n["Support interface"]),
    fontsize=10,
)
fig.tight_layout()
fig.savefig(out, dpi=90)
print(out, n)
