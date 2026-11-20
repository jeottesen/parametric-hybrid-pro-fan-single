"""3D check of the stock duct's air passages: rasterise the mount (fan-local frame, y < -20.5) on a 0.25 mm grid from even-odd section polygons, then label connected air regions.
Questions: (1) does the inner cell B (x_local < -5.1 half, e.g. seed x -10, z 9 at y = -28) connect to the outside anywhere (leak), or only upstream? (2) where is the true outlet face of the outer cell A: its position, area, normal and where the jet line meets the bed, in the nozzle frame.
usage: python -I stock_duct/flood.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(ROOT, "sim")); os.chdir(ROOT)
import numpy as np, shapely
from shapely.geometry import Polygon
from scipy import ndimage as ndi
from designs import DESIGNS, load_parts, fan_frame
D = DESIGNS["stock_owner7_s0"]; P = load_parts(D); R, t = fan_frame(D)
m = [m for n, m in P["body"] if "Fan_Mount" in n][0].copy(); m.vertices = (m.vertices - t) @ R
NOZ = np.array([325.88, -258.65, 458.45]); dx = 0.25
xs = np.arange(-42, 8, dx); zs = np.arange(-8, 24, dx); ys = np.arange(-20.6, -46, -dx); X, Z = np.meshgrid(xs, zs, indexing="ij")
solid = np.zeros((len(xs), len(ys), len(zs)), bool)
for k, y in enumerate(ys):
    s = m.section(plane_origin=[0, y, 0], plane_normal=[0, 1, 0]); g = None
    if s is not None:
        for e in s.discrete:
            if len(e) > 3: p = Polygon(e[:, [0, 2]]).buffer(0); g = p if g is None else g.symmetric_difference(p)
    if g is not None: solid[:, k, :] = shapely.contains_xy(g, X, Z)
air = ~solid; print("grid", solid.shape, "solid fraction %.3f" % solid.mean())
def idx(x, y, z): return int(round((x - xs[0]) / dx)), int(round((-20.6 - y) / dx)), int(round((z - zs[0]) / dx))
def boundary_touch(lab, l):
    f = []; mk = lab == l
    if mk[0].any() or mk[-1].any(): f.append("x faces")
    if mk[:, :, 0].any() or mk[:, :, -1].any(): f.append("z faces")
    if mk[:, -1, :].any(): f.append("y_min (open end)")
    return f
# (1) leak test for B: cut the air at y = -23.5 (downstream of the entry) and label what lies below
kcut = int(round((-20.6 + 23.5) / dx)); down = air.copy(); down[:, :kcut, :] = False; lab, n = ndi.label(down)
for name, seed in (("B (inner cell, seed x -10, y -28, z 9)", (-10, -28, 9)), ("A (outer cell, seed x -22, y -28, z 14)", (-22, -28, 14))):
    i, j, k = idx(*seed); l = lab[i, j, k]
    if l == 0: print(name, ": seed is not in air"); continue
    mk = lab == l; yy = np.where(mk.any(axis=(0, 2)))[0]
    print("%s: region volume %.0f mm3, y from %.1f to %.1f, touches the domain boundary at: %s" % (name, mk.sum() * dx ** 3, ys[yy.min()], ys[yy.max()], ", ".join(boundary_touch(lab, l)) or "nothing (closed below y = -23.5)"))
la = lab[idx(-22, -28, 14)]; lb = lab[idx(-10, -28, 9)]; print("A and B are the same region below y -23.5:", la == lb and la != 0)
# (2) outlet face of A: voxels of A adjacent to the outside region
outside_labels = set(np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, :, 0].ravel(), lab[:, :, -1].ravel(), lab[:, -1, :].ravel()])) ) - {0}
A = lab == la
if la in outside_labels or True:
    dil = ndi.binary_dilation(A, structure=ndi.generate_binary_structure(3, 1)); skin = dil & ~A & air & down       # air voxels touching A that are not A: none if A is simply connected to outside; so use A's own end instead
    yA = np.where(A.any(axis=(0, 2)))[0]; print("region A spans y %.2f .. %.2f (grid end -46)" % (ys[yA.min()], ys[yA.max()]))
    # A's air section area per y near the end: shows where the pocket opens into the outside
    for y in np.arange(-38.0, -43.01, -0.5):
        j = int(round((-20.6 - y) / dx)); sl = A[:, j, :]
        if sl.any(): ii, kk = np.where(sl); print("  y %6.2f  A voxels %4d  area %.1f mm2  x %.1f..%.1f z %.1f..%.1f" % (y, sl.sum(), sl.sum() * dx * dx, xs[ii.min()], xs[ii.max()], zs[kk.min()], zs[kk.max()]))
