"""One side (branch) of the stock Hybrid mount's duct: the half with x_local < -5.1 (the divider), the one whose exit pocket is nearest our single nozzle (nozzle-frame x 0..10).
Air cells = the closed holes of the duct's cross-section polygons (fan-local frame, flow toward -y). Writes stock_duct/branch_*.png, branch_stations.csv and prints a table.
usage: python -I stock_duct/draw_branch.py"""
import os, sys, csv
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(ROOT, "sim")); os.chdir(ROOT)
import numpy as np, trimesh
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon as MPoly, Rectangle
from shapely.geometry import Polygon, box
from designs import DESIGNS, load_parts, fan_frame
D = DESIGNS["stock_owner7_s0"]; P = load_parts(D); R, t = fan_frame(D)
m = [m for n, m in P["body"] if "Fan_Mount" in n][0].copy(); m.vertices = (m.vertices - t) @ R
XD = -5.1                                                                            # divider plane between the two branches
def mat_at(y):
    s = m.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0])
    if s is None: return None
    g = None
    for e in s.discrete:
        if len(e) > 3: p = Polygon(e[:, [0, 2]]).buffer(0); g = p if g is None else g.symmetric_difference(p)
    return g
def air_cells(y):
    g = mat_at(y); out = []
    if g is None: return out
    for p in (g.geoms if hasattr(g, "geoms") else [g]):
        for h in p.interiors:
            c = Polygon(h)
            if c.area > 3: out.append(c)
    return out
ys = np.arange(-21.5, -40.6, -0.5); rows = []; cells_by_y = {}
for y in ys:
    cells = [c for c in air_cells(y) if c.centroid.x < XD]; cells_by_y[y] = cells
    if not cells: continue
    A = sum(c.area for c in cells); cx = sum(c.centroid.x * c.area for c in cells) / A; cz = sum(c.centroid.y * c.area for c in cells) / A
    xs = [c.bounds[0] for c in cells] + [c.bounds[2] for c in cells]; zs = [c.bounds[1] for c in cells] + [c.bounds[3] for c in cells]
    rows.append((y, len(cells), A, cx, cz, min(xs), max(xs), min(zs), max(zs)))
with open("stock_duct/branch_stations.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow("y n_cells air_area_mm2 centroid_x centroid_z x_min x_max z_min z_max".split()); w.writerows([["%.1f" % r[0], r[1]] + ["%.1f" % v for v in r[2:]] for r in rows])
print("branch (x < -5.1) air cells by y station (fan-local frame):")
print("   y    cells  area mm2  centroid(x,z)     x range        z range")
for r in rows[::2]: print("%6.1f  %3d  %8.0f   (%6.1f,%5.1f)  %6.1f..%6.1f  %5.1f..%5.1f" % r)
R_ = np.array(rows)
fig = plt.figure(figsize=(20, 11)); gs = fig.add_gridspec(2, 4)
# (a) cross-section outlines overlaid, coloured by station
ax = fig.add_subplot(gs[0, 0:2]); cm = plt.cm.viridis
st = [-22, -24, -27, -30, -33, -36, -38]
for i, y in enumerate(st):
    for c in air_cells(y):
        if c.centroid.x < XD: ax.add_patch(MPoly(np.array(c.exterior.coords), closed=True, fill=False, ec=cm(i / (len(st) - 1)), lw=1.8, label="y %.0f" % y if c is air_cells(y)[0] else None))
ax.add_patch(Rectangle((-18.5, 1), 13.4, 18, fill=False, ec="r", ls="--", lw=1.5)); ax.text(-18, 19.6, "this side of the fan outlet (13.4 x 18)", color="r", fontsize=8)
ax.set_xlim(-38, -2); ax.set_ylim(-4, 22); ax.set_aspect("equal"); ax.grid(alpha=.3); ax.set_xlabel("x (mm)"); ax.set_ylabel("z (mm)"); ax.set_title("(a) Air cross-sections of one branch at y = -22 ... -38 (looking along -y, same view as the fan outlet)", fontsize=10)
h, l = ax.get_legend_handles_labels(); ax.legend(dict(zip(l, h)).values(), dict(zip(l, h)).keys(), fontsize=8, ncol=4, loc="lower left")
# (b) individual stations, material shown
for k, y in enumerate([-23, -29, -33, -37]):
    ax = fig.add_subplot(gs[1, k]); g = mat_at(y)
    if g is not None:
        for p in (g.geoms if hasattr(g, "geoms") else [g]):
            if p.centroid.x > 5: continue
            ax.add_patch(MPoly(np.array(p.exterior.coords), closed=True, fc="#c9b48a", ec="k", lw=.8))
            for hh in p.interiors: ax.add_patch(MPoly(np.array(hh.coords), closed=True, fc="white", ec="k", lw=.8))
    ax.axvline(XD, color="b", ls=":", lw=1); ax.set_xlim(-38, 3); ax.set_ylim(-5, 22); ax.set_aspect("equal"); ax.grid(alpha=.3); ax.set_title("(b) section at y = %.0f (blue dotted = divider, x = -5.1)" % y, fontsize=9); ax.set_xlabel("x"); ax.set_ylabel("z")
# (c) area and centreline versus y
ax = fig.add_subplot(gs[0, 2]); ax.plot(-R_[:, 0], R_[:, 2], "k-o", ms=3); ax.axhline(13.4 * 18, color="r", ls="--"); ax.text(1, 13.4 * 18 + 6, "half of the fan outlet = 241 mm2", color="r", fontsize=8)
ax.set_xlabel("distance from the fan-outlet plane, -y - 20.5  (mm)"); ax.set_ylabel("air area of this branch (mm2)"); ax.grid(alpha=.3); ax.set_title("(c) air area along the branch", fontsize=10)
ax = fig.add_subplot(gs[0, 3]); ax.plot(-R_[:, 0], R_[:, 3], "b-", label="centroid x"); ax.plot(-R_[:, 0], R_[:, 4], "g-", label="centroid z"); ax.legend(); ax.set_xlabel("distance along -y from y = -20.5 (mm)"); ax.set_ylabel("mm"); ax.grid(alpha=.3); ax.set_title("(d) centre of the air path (fan-local x, z)", fontsize=10)
fig.suptitle("Stock Hybrid mount duct, one side (the branch serving our nozzle). Fan-local frame; the air flows toward -y (to the left in the long sections)."); plt.tight_layout(); plt.savefig("stock_duct/branch_sheet.png", dpi=70); plt.close()
print("wrote stock_duct/branch_sheet.png and branch_stations.csv")
