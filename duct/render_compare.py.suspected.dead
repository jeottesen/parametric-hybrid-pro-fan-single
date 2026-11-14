"""Side-by-side renders of two ducts (for example the starting design d0 and a search result).
usage (herome venv, has matplotlib, trimesh, shapely): python -I duct/render_compare.py <name_a> <name_b> <out_prefix>
  -> <out_prefix>_parts.png        both ducts on the fixed mount base, five views each, same bounds (orange = duct, tan = base)
     <out_prefix>_silhouettes.png  the two ducts projected onto the side (y-z), top (x-y) and front (x-z) planes, one over the other, with the hot end and the bed
Nozzle frame mm (x, y, z from the nozzle tip), +Y = fan side, front of the printer = -Y. A duct STL is read from the design directory (duct.stl) or, for the frozen designs d0-d4, from duct/out/<name>.stl."""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "sim"))
sys.path.insert(0, HERE)
import matplotlib
import numpy as np
import trimesh

matplotlib.use("Agg")
import matplotlib.colors
import matplotlib.pyplot as plt
from geom import paths as PA
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from shapely.geometry import Polygon
from shapely.ops import unary_union

from designs import DESIGNS, load_parts

A, B, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
NOZ = np.array([325.88, -258.65, 458.45])
LIGHT = np.array([0.3, -0.5, 0.8]) / np.linalg.norm([0.3, -0.5, 0.8])


def duct(nm):
    try:
        p = os.path.join(PA.design_dir(nm, create=False), "duct.stl")
    except Exception:
        p = None
    if not p or not os.path.exists(p):
        p = "duct/out/%s.stl" % nm
    m = trimesh.load(p)
    m.vertices = m.vertices - NOZ
    return m


base = trimesh.load("data/alt/split/base_stock.stl")
base.vertices = base.vertices - NOZ
V6 = [m.copy() for m in load_parts(dict(DESIGNS["stock_owner7_s0"]))["v6"]]
for m in V6:
    m.vertices = m.vertices - NOZ
da, db = duct(A), duct(B)
COL = {"a": "#7f7f7f", "b": "#d95f02"}


def add(ax, m, col, alpha=1.0):
    tri = m.vertices[m.faces]
    L = np.clip(0.5 + 0.5 * (m.face_normals @ LIGHT), 0.25, 1.0)
    rgb = np.array(matplotlib.colors.to_rgb(col))
    ax.add_collection3d(
        Poly3DCollection(tri, facecolors=np.c_[rgb[None] * L[:, None], np.full(len(L), alpha)], edgecolors="none")
    )


allm = trimesh.util.concatenate([base, da, db])
lo = allm.bounds[0] - 3
hi = allm.bounds[1] + 3
VIEWS = [
    ("front-left", 28, -135),
    ("left (-X)", 12, 180),
    ("back-right", 28, 45),
    ("from below", -75, -90),
    ("from above", 80, -90),
]
fig = plt.figure(figsize=(20, 8.6))
for r, (nm, d, col) in enumerate(((A, da, COL["a"]), (B, db, COL["b"]))):
    for i, (tt, el, az) in enumerate(VIEWS):
        ax = fig.add_subplot(2, 5, r * 5 + i + 1, projection="3d")
        add(ax, base, "#c9b48a")
        add(ax, d, col)
        ax.set_xlim(lo[0], hi[0])
        ax.set_ylim(lo[1], hi[1])
        ax.set_zlim(lo[2], hi[2])
        ax.set_box_aspect(tuple(hi - lo))
        ax.view_init(el, az)
        ax.tick_params(labelsize=6)
        ax.set_title(("%s: " % nm if i == 0 else "") + tt, fontsize=10)
fig.suptitle(
    "%s (grey) and %s (orange) on the same mount base (tan); nozzle-frame mm, +Y = fan side, front of the printer = -Y"
    % (A, B)
)
plt.tight_layout(rect=[0, 0, 1, 0.94])
plt.savefig(OUT + "_parts.png", dpi=62)
plt.close()


def sil(m, a, b):
    v = m.vertices[:, [a, b]]
    tri = [Polygon(v[f]).buffer(0.02) for f in m.faces if Polygon(v[f]).area > 1e-9]
    return unary_union(tri)


def draw(ax, g, col, label):
    for p in g.geoms if g.geom_type == "MultiPolygon" else [g]:
        x, y = p.exterior.xy
        ax.fill(x, y, color=col, alpha=0.28, lw=0)
        ax.plot(x, y, color=col, lw=1.6, label=label if label else None)
        label = None


fig, axs = plt.subplots(1, 3, figsize=(20, 7.2))
panels = [
    ("side (y, z): fan side to the right", 1, 2, "y (mm)", "z above the tip (mm)"),
    ("top (x, y): front of the printer at the bottom", 0, 1, "x (mm)", "y (mm)"),
    ("front (x, z): seen from the front", 0, 2, "x (mm)", "z above the tip (mm)"),
]
for ax, (tt, a, b, xl, yl) in zip(axs, panels):
    for m in V6:
        g = sil(m, a, b)
        gg = g.geoms if g.geom_type == "MultiPolygon" else [g]
        for p in gg:
            x, y = p.exterior.xy
            ax.plot(x, y, color="#999999", lw=0.8)
    draw(ax, sil(da, a, b), COL["a"], A)
    draw(ax, sil(db, a, b), COL["b"], B)
    ax.plot(0, 0, "k+", ms=12)
    ax.set_aspect("equal")
    ax.set_title(tt, fontsize=11)
    ax.set_xlabel(xl)
    ax.set_ylabel(yl)
    ax.grid(alpha=0.25)
    if b == 2:
        ax.axhline(-0.3, color="#6baed6", lw=1.2)
        ax.set_ylim(-3, 40)
    if a == 1 and b == 2:
        ax.set_xlim(-14, 46)
axs[0].legend(loc="upper left", fontsize=10)
fig.suptitle(
    "Silhouettes of %s and %s over the hot end (grey outlines) and the bed (blue line); + = nozzle tip" % (A, B)
)
plt.tight_layout()
plt.savefig(OUT + "_silhouettes.png", dpi=62)
plt.close()
print("wrote", OUT + "_parts.png", OUT + "_silhouettes.png")
