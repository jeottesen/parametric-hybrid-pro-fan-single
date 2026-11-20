"""One sheet for the BigBox Pro stock bracket (both clamshell halves) in the nozzle frame: vertical sections through the nozzle axis (x-z at y = 0, y-z at x = -20), plan slices at several heights, and 3D views. usage: python -I stock_duct/draw_pro.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(ROOT, "sim")); os.chdir(ROOT)
import numpy as np, trimesh
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from shapely.geometry import Polygon
from designs import DESIGNS, load_parts
D = DESIGNS["pro_stock"]; P = load_parts(D); m = trimesh.util.concatenate([m for n, m in P["body"] if "Bracket" in n])
allv = np.vstack([v.vertices for v in P["v6"]]); tip = allv[allv[:, 2] < allv[:, 2].min() + 0.3].mean(0); m.vertices = m.vertices - tip
v6 = trimesh.util.concatenate(P["v6"]); v6.vertices = v6.vertices - tip
def eo(loops):
    g = None
    for e in loops:
        if len(e) > 3: p = Polygon(e).buffer(0); g = p if g is None else g.symmetric_difference(p)
    return g
def draw(ax, g, fc):
    if g is None: return
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        if p.geom_type != "Polygon": continue
        ax.add_patch(MPoly(np.array(p.exterior.coords), closed=True, fc=fc, ec="k", lw=.6))
        for h in p.interiors: ax.add_patch(MPoly(np.array(h.coords), closed=True, fc="white", ec="k", lw=.6))
def sec(mesh, normal, off, cols):
    n = np.zeros(3); n[normal] = 1; o = np.zeros(3); o[normal] = off; s = mesh.section(plane_origin=o, plane_normal=n); return eo([e[:, cols] for e in s.discrete]) if s is not None else None
fig = plt.figure(figsize=(20, 12)); 
ax = fig.add_subplot(2, 4, 1); draw(ax, sec(m, 1, 0.0, [0, 2]), "#c9b48a"); draw(ax, sec(v6, 1, 0.0, [0, 2]), "#9aa0a8"); ax.plot(0, 0, "r+", ms=14); ax.axhline(-0.3, color="b"); ax.set_xlim(-60, 20); ax.set_ylim(-3, 60); ax.set_aspect("equal"); ax.grid(alpha=.3); ax.set_title("section y = 0 (through the nozzle axis), looking along +y", fontsize=9); ax.set_xlabel("x (mm)"); ax.set_ylabel("z above the tip (mm)")
ax = fig.add_subplot(2, 4, 2); draw(ax, sec(m, 0, -20.0, [1, 2]), "#c9b48a"); draw(ax, sec(v6, 0, 0.0, [1, 2]), "#9aa0a8"); ax.plot(0, 0, "r+", ms=14); ax.axhline(-0.3, color="b"); ax.set_xlim(-30, 30); ax.set_ylim(-3, 60); ax.set_aspect("equal"); ax.grid(alpha=.3); ax.set_title("section x = -20 (bracket) / x = 0 (V6), looking along -x", fontsize=9); ax.set_xlabel("y (mm)")
for k, z in enumerate((3.0, 6.0, 9.0)):
    ax = fig.add_subplot(2, 4, 3 + k if k < 2 else 5); draw(ax, sec(m, 2, z, [0, 1]), "#c9b48a"); draw(ax, sec(v6, 2, z, [0, 1]), "#9aa0a8"); ax.plot(0, 0, "r+", ms=14); ax.set_xlim(-60, 20); ax.set_ylim(-30, 30); ax.set_aspect("equal"); ax.grid(alpha=.3); ax.set_title("plan slice z = %.0f mm above the tip" % z, fontsize=9); ax.set_xlabel("x"); ax.set_ylabel("y")
for k, (tt, el, az) in enumerate((("3D from the front-left", 25, -60), ("3D from below (bed side)", -60, -90), ("3D from the right (+x)", 15, 30))):
    ax = fig.add_subplot(2, 4, 6 + k, projection="3d")
    for mesh, col in ((m, (0.85, 0.7, 0.45)), (v6, (0.55, 0.58, 0.62))):
        tri = mesh.vertices[mesh.faces]; nrm = mesh.face_normals; L = np.clip(0.55 + 0.45 * (nrm @ np.array([0.3, -0.5, 0.8]) / 0.99), 0.3, 1); ax.add_collection3d(Poly3DCollection(tri, facecolors=np.c_[np.array(col)[None] * L[:, None], np.ones(len(L))], edgecolors="none"))
    ax.set_xlim(-60, 20); ax.set_ylim(-30, 30); ax.set_zlim(0, 60); ax.set_box_aspect((80, 60, 60)); ax.view_init(el, az); ax.set_title(tt, fontsize=9)
fig.suptitle("BigBox Pro stock bracket (tan) with the V6 (grey), nozzle frame: red + = nozzle axis, blue line = bed. +x is toward assembly +X; the Pro fan is on the -x side."); plt.tight_layout(); plt.savefig("stock_duct/pro_sheet.png", dpi=70); print("wrote stock_duct/pro_sheet.png")
