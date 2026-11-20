"""Drawings of the stock Hybrid mount's duct in the NOZZLE frame (origin on the nozzle axis at the tip, +z up, bed 0.3 mm below the tip, +x/+y as in the assembly): horizontal slices at several heights and vertical sections through the nozzle axis.
The duct = the part of the mount below the cut plane (fan-local y = -20.5, data/alt/split/cut.json). V6 parts are drawn in grey, the fan outlet footprint in red. usage: python -I stock_duct/draw_stock2.py"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(ROOT, "sim")); os.chdir(ROOT)
import numpy as np, trimesh
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly
from shapely.geometry import Polygon
from designs import DESIGNS, load_parts, fan_frame, inlet_quad
NOZ = np.array([325.88, -258.65, 458.45]); cut = json.load(open("data/alt/split/cut.json")); PO = np.array(cut["plane_origin"]) - NOZ; PN = np.array(cut["plane_normal"])
D = DESIGNS["stock_owner7_s0"]; P = load_parts(D); R, t = fan_frame(D)
m = [m for n, m in P["body"] if "Fan_Mount" in n][0].copy(); m.vertices = m.vertices - NOZ
duct = trimesh.intersections.slice_mesh_plane(m, -PN, PO, cap=False)
v6 = trimesh.util.concatenate(P["v6"]); v6.vertices = v6.vertices - NOZ
quad = inlet_quad(D)[0] - NOZ
def evenodd(loops):
    mat = None
    for e in loops:
        if len(e) > 3:
            p = Polygon(e).buffer(0); mat = p if mat is None else mat.symmetric_difference(p)
    return mat
def draw(ax, geom, fc, **kw):
    if geom is None or geom.is_empty: return
    for g in (geom.geoms if hasattr(geom, "geoms") else [geom]):
        if g.geom_type != "Polygon": continue
        ax.add_patch(MPoly(np.array(g.exterior.coords), closed=True, fc=fc, ec="k", lw=0.7, **kw))
        for h in g.interiors: ax.add_patch(MPoly(np.array(h.coords), closed=True, fc="white", ec="k", lw=0.7))
def slice_h(mesh, z):
    s = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1]); return evenodd([e[:, :2] for e in s.discrete]) if s is not None else None
def slice_v(mesh, axis, off, a, b):
    nrm = np.zeros(3); nrm[axis] = 1; o = np.zeros(3); o[axis] = off; s = mesh.section(plane_origin=o, plane_normal=nrm); return evenodd([e[:, [a, b]] for e in s.discrete]) if s is not None else None
print("duct bounds in the nozzle frame:", np.round(duct.bounds, 1).tolist())
zs = [-0.2, 1.0, 2.5, 4.0, 6.0, 9.0, 13.0, 18.0]
fig, axs = plt.subplots(2, 4, figsize=(20, 10))
for ax, z in zip(axs.flat, zs):
    draw(ax, slice_h(duct, z), "#c9b48a"); draw(ax, slice_h(v6, z), "#9aa0a8")
    ax.plot(0, 0, "r+", ms=14); ax.set_xlim(-50, 50); ax.set_ylim(-45, 50); ax.set_aspect("equal"); ax.grid(alpha=.3); ax.set_title("z = tip %+.1f mm  (bed at -0.3)" % z, fontsize=10); ax.set_xlabel("x (mm)"); ax.set_ylabel("y (mm)")
fig.suptitle("Stock mount duct, horizontal slices seen from above, nozzle axis at the red + (tan = duct, grey = V6 hotend, white = air). +y points toward the fan side."); plt.tight_layout(); plt.savefig("stock_duct/stock_slices_nozzle_frame.png", dpi=75); plt.close()
fig, axs = plt.subplots(1, 3, figsize=(20, 7))
for ax, (axis, off, a, b, lab, xl) in zip(axs, [(1, 0.0, 0, 2, "plane through the nozzle axis, looking along +y (front view)", "x"), (0, 0.0, 1, 2, "plane through the nozzle axis, looking along -x (side view)", "y"), (1, 0.0, 0, 2, "", "x")][:2]):
    draw(ax, slice_v(duct, axis, off, a, b), "#c9b48a"); draw(ax, slice_v(v6, axis, off, a, b), "#9aa0a8"); ax.plot(0, 0, "r+", ms=14); ax.axhline(-0.3, color="b", lw=1); ax.set_xlim(-50, 50); ax.set_ylim(-3, 45); ax.set_aspect("equal"); ax.grid(alpha=.3); ax.set_title(lab, fontsize=10); ax.set_xlabel(xl + " (mm)"); ax.set_ylabel("z above the tip (mm)")
ax = axs[2]; ax.axis("off"); ax.text(0, 0.5, "Notes\n- tan = stock mount duct, grey = V6, blue line = bed\n- red + = nozzle axis\n- x,y,z are assembly directions\n  (z up), origin at the nozzle tip", fontsize=11, va="center")
plt.tight_layout(); plt.savefig("stock_duct/stock_vertical_sections.png", dpi=75); plt.close(); print("done")
