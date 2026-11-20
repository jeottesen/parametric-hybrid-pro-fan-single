"""Drawings of the stock Hybrid mount's duct (everything below fan-local y = -20.5): 3D views, cross-sections along the duct (x-z planes), and long sections through the left and right branch (y-z planes).
Fan-local frame: x,y across the fan face, z along the screw axis; the fan outlet is the rectangle x -18.5..8.5, z 1..19 at y = -17 (air flows toward -y). usage: python -I stock_duct/draw_stock.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(ROOT, "sim")); os.chdir(ROOT)
import numpy as np, trimesh
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Rectangle
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from shapely.geometry import Polygon
from designs import DESIGNS, load_parts, fan_frame
D = DESIGNS["stock_owner7_s0"]; P = load_parts(D); R, t = fan_frame(D)
m = [m for n, m in P["body"] if "Fan_Mount" in n][0].copy(); m.vertices = (m.vertices - t) @ R
duct = trimesh.intersections.slice_mesh_plane(m, [0, -1, 0], [0, -20.5, 0], cap=False)
NOZ = (R.T @ (np.array([325.88, -258.65, 458.45]) - t))          # nozzle tip in the fan-local frame
print("nozzle tip in fan-local frame:", np.round(NOZ, 1), " nozzle axis direction (local):", np.round(R.T @ np.array([0, 0, 1.0]), 3))

def evenodd(loops):
    polys = [Polygon(e).buffer(0) for e in loops if len(e) > 3]; mat = None
    for p in polys: mat = p if mat is None else mat.symmetric_difference(p)
    return mat
def draw_poly(ax, geom, **kw):
    if geom is None or geom.is_empty: return
    for g in (geom.geoms if hasattr(geom, "geoms") else [geom]):
        ext = np.array(g.exterior.coords); ax.add_patch(MPoly(ext, closed=True, fc="#c9b48a", ec="k", lw=0.8, **kw))
        for hole in g.interiors: ax.add_patch(MPoly(np.array(hole.coords), closed=True, fc="white", ec="k", lw=0.8))

# --- figure 1: 3D views
fig = plt.figure(figsize=(16, 9)); views = [("from the front-left", 22, -35), ("from the front-right", 22, 215), ("from below (bed side)", -80, -90), ("from the fan side (above)", 60, -90)]
for i, (tt, el, az) in enumerate(views):
    ax = fig.add_subplot(2, 2, i + 1, projection="3d"); tris = duct.vertices[duct.faces]; n = duct.face_normals; L = np.clip(0.55 + 0.45 * (n @ np.array([0.3, -0.5, 0.8]) / 0.99), 0.3, 1)
    ax.add_collection3d(Poly3DCollection(tris, facecolors=np.c_[np.array([0.85, 0.7, 0.45])[None] * L[:, None], np.ones(len(L))], edgecolors="none"))
    ox = [-18.5, 8.5, 8.5, -18.5, -18.5]; oz = [1, 1, 19, 19, 1]; ax.plot(ox, [-17] * 5, oz, "r-", lw=2)
    ax.scatter(*NOZ, c="k", s=30); ax.text(*NOZ, "  nozzle tip", fontsize=8)
    ax.set_xlim(-40, 30); ax.set_ylim(-45, -15); ax.set_zlim(-8, 25); ax.set_box_aspect((70, 30, 33)); ax.view_init(el, az); ax.set_title(tt, fontsize=9); ax.set_xlabel("x"); ax.set_ylabel("y"); ax.set_zlabel("z")
fig.suptitle("Stock Hybrid mount, duct part only (below fan-local y = -20.5). Red rectangle = fan outlet 27 x 18 mm at y = -17. Black dot = nozzle tip."); plt.tight_layout(); plt.savefig("stock_duct/stock_3d_views.png", dpi=85); plt.close()

# --- figure 2: cross-sections
ys = [-21, -23, -26, -29, -32, -35, -38, -40.5]
fig, axs = plt.subplots(2, 4, figsize=(18, 8))
for ax, y in zip(axs.flat, ys):
    s = duct.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0]); draw_poly(ax, evenodd([e[:, [0, 2]] for e in s.discrete]) if s is not None else None)
    ax.add_patch(Rectangle((-18.5, 1), 27, 18, fill=False, ec="r", ls="--", lw=1)); ax.plot([NOZ[0]], [NOZ[2]], "k+", ms=10)
    ax.set_xlim(-38, 28); ax.set_ylim(-8, 24); ax.set_aspect("equal"); ax.set_title("y = %.1f  (view from the fan, along -y)" % y, fontsize=9); ax.set_xlabel("x (mm)"); ax.set_ylabel("z (mm)"); ax.grid(alpha=.3)
fig.suptitle("Stock mount duct cross-sections (tan = material, white = air). Dashed red = fan outlet footprint; + = nozzle axis position."); plt.tight_layout(); plt.savefig("stock_duct/stock_cross_sections.png", dpi=85); plt.close()

# --- figure 3: long sections (y-z planes) through the middle of each branch and through the divider
xs = [(-12.4, "left branch centre"), (2.5, "right branch centre"), (-5.1, "divider between the branches")]
fig, axs = plt.subplots(1, 3, figsize=(18, 6))
for ax, (x, nm) in zip(axs, xs):
    s = duct.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0]); draw_poly(ax, evenodd([e[:, [1, 2]] for e in s.discrete]) if s is not None else None)
    ax.plot([-17, -17], [1, 19], "r-", lw=2); ax.plot([NOZ[1]], [NOZ[2]], "k+", ms=10)
    ax.set_xlim(-46, -15); ax.set_ylim(-8, 24); ax.set_aspect("equal"); ax.set_title("x = %.1f  (%s)" % (x, nm), fontsize=9); ax.set_xlabel("y (mm)  <- flow direction, fan outlet at the right"); ax.set_ylabel("z (mm)"); ax.grid(alpha=.3)
fig.suptitle("Stock mount duct long sections (y-z planes). Red line = fan outlet plane."); plt.tight_layout(); plt.savefig("stock_duct/stock_long_sections.png", dpi=85); plt.close()
print("wrote stock_duct/stock_3d_views.png, stock_cross_sections.png, stock_long_sections.png")
