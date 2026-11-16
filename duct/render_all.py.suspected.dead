"""Renders for the finished candidates: (1) part only (base + duct) from 8 sides, (2) assembly (part + V6 + fan + bed plane) from 6 sides, (3) bed-layer airflow slices (z = 0.75, 1.75, 3.25 mm above the bed) for the Pro, BB Dual and every candidate. All in the nozzle frame, +Y = fan side, front of the printer = -Y (assumed).
usage: python -I duct/render_all.py <name> ...   -> <design dir>/renders/{part_views,assembly_views}.png (frozen d0-d4: duct/out/<name>_*.png) and runs/layer_slices_compare.png (flat-bed slices of the newest run of each design: 0.06 s, else 0.036 s)"""

import json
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

from designs import DESIGNS, fan_frame, load_parts

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geom import paths as PA

NOZ = np.array([325.88, -258.65, 458.45])
names = sys.argv[1:]
D = DESIGNS["stock_owner7_s0"]
P = load_parts(D)
v6 = trimesh.util.concatenate(P["v6"])
v6.vertices = v6.vertices - NOZ
R, t = fan_frame(D)
fan = trimesh.load("data/blower/owner_blower.stl")
fan.vertices = fan.vertices @ R.T + t - NOZ
base = trimesh.load("data/alt/split/base_stock.stl")
base.vertices = base.vertices - NOZ
LIGHT = np.array([0.3, -0.5, 0.8]) / np.linalg.norm([0.3, -0.5, 0.8])


def add(ax, m, col, alpha=1.0):
    tri = m.vertices[m.faces]
    L = np.clip(0.5 + 0.5 * (m.face_normals @ LIGHT), 0.25, 1.0)
    rgb = np.array(matplotlib.colors.to_rgb(col))
    ax.add_collection3d(
        Poly3DCollection(tri, facecolors=np.c_[rgb[None] * L[:, None], np.full(len(L), alpha)], edgecolors="none")
    )


def box(ax, lo, hi, el, az, title):
    ax.set_xlim(lo[0], hi[0])
    ax.set_ylim(lo[1], hi[1])
    ax.set_zlim(lo[2], hi[2])
    ax.set_box_aspect(tuple(np.array(hi) - np.array(lo)))
    ax.view_init(el, az)
    ax.set_title(title, fontsize=9)
    ax.tick_params(labelsize=6)


VIEWS8 = [
    ("front (-Y)", 12, -90),
    ("front-left", 28, -135),
    ("left (-X)", 12, 180),
    ("back-left", 28, 135),
    ("back (+Y)", 12, 90),
    ("back-right", 28, 45),
    ("right (+X)", 12, 0),
    ("front-right", 28, -45),
]
VIEWS6 = [
    ("front (-Y)", 12, -90),
    ("front-left", 28, -135),
    ("front-right", 28, -45),
    ("right (+X)", 12, 0),
    ("back-right", 28, 45),
    ("from below", -70, -90),
]
for nm in names:
    try:
        DD = PA.design_dir(nm, create=False)
        dp = os.path.join(DD, "duct.stl")
        RD = os.path.join(DD, "renders")
        os.makedirs(RD, exist_ok=True)
    except Exception:
        dp = None
    if not dp or not os.path.exists(dp):
        dp = "duct/out/%s.stl" % nm
        RD = None  # frozen d0-d4: flat files
    duct = trimesh.load(dp)
    duct.vertices = duct.vertices - NOZ
    P_ = json.load(open("duct/params/%s.json" % nm))
    e = P_["exit"]
    where = (
        ("%.1f mm from the nozzle axis in y" % e["y"])
        if "y" in e
        else ("exit placed for %.1f mm heater-block clearance" % e["place"]["clearance_mm"])
    )
    allm = trimesh.util.concatenate([base, duct])
    lo = allm.bounds[0] - 3
    hi = allm.bounds[1] + 3
    fig = plt.figure(figsize=(20, 9))
    for i, (tt, el, az) in enumerate(VIEWS8 + [("from below", -75, -90), ("from above", 80, -90)]):
        ax = fig.add_subplot(2, 5, i + 1, projection="3d")
        add(ax, base, "#c9b48a")
        add(ax, duct, "#d95f02")
        box(ax, lo, hi, el, az, tt)
    fig.suptitle(
        "%s part only (orange = new duct, tan = fixed mount base). Nozzle frame mm: x,y,z from the nozzle tip; +Y is the fan side, front of printer = -Y. Exit %.0f x %.1f mm, %s."
        % (nm, e["w"], e["h"], where)
    )
    plt.tight_layout()
    plt.savefig((RD + "/part_views.png") if RD else "duct/out/%s_part_views.png" % nm, dpi=62)
    plt.close()
    lo2 = np.array([-50, -32, -4])
    hi2 = np.array([35, 62, 58])
    fig = plt.figure(figsize=(18, 11))
    for i, (tt, el, az) in enumerate(VIEWS6):
        ax = fig.add_subplot(2, 3, i + 1, projection="3d")
        add(ax, v6, "#8a8f98")
        add(ax, fan, "#4c78a8", 0.16)
        add(ax, base, "#c9b48a")
        add(ax, duct, "#d95f02")
        xx, yy = np.meshgrid([-50, 35], [-32, 62])
        ax.plot_surface(xx, yy, np.full_like(xx, -0.3, dtype=float), color="#9ecae1", alpha=0.18, shade=False)
        box(ax, lo2, hi2, el, az, tt)
    fig.suptitle(
        "%s assembly: orange = new duct, tan = mount base, grey = V6 hotend, blue (see-through) = 4020 blower, pale blue plane = bed (0.3 mm under the tip)"
        % nm
    )
    plt.tight_layout()
    plt.savefig((RD + "/assembly_views.png") if RD else "duct/out/%s_assembly_views.png" % nm, dpi=60)
    plt.close()
    print("wrote", RD or "duct/out", nm, "part_views / assembly_views")


# airflow: bed-layer slices for Pro, BB Dual and every candidate
def _fid(n):
    return (
        "0.06" if os.path.exists(PA.run_base(n, "flat", 0.06) + ".json") else "0.036"
    )  # newest settled run of the design


rows = [
    ("Pro bracket", "runs/pro_stock_isofan_0.5_g0.3"),
    ("BB Dual (semicircle shroud)", "runs/openlb_fan_bbdual_0.5_g0.3"),
] + [(n + " (" + _fid(n) + " s)", PA.run_base(n, "flat", float(_fid(n)))) for n in names]
heights = (0.75, 1.75, 3.25)
fig, axs = plt.subplots(len(rows), 3, figsize=(11, 3.55 * len(rows)))
for r, (lab, b) in enumerate(rows):
    M = json.load(open(b + ".json"))
    Z = np.load(b + "_res.npz")
    S = 75.0
    sp = np.sqrt(Z["ux"] ** 2 + Z["uy"] ** 2 + Z["uz"] ** 2) * S
    sp[Z["solid"]] = np.nan
    O = np.array(M["origin"])
    dx = M["dx"]
    BED = M["bed_z"]
    nx, ny = M["nozzles"][0]
    for c, h in enumerate(heights):
        k = int(np.floor((BED + h - O[2]) / dx))
        sl = sp[:, :, k]
        ax = axs[r, c]
        ext = [O[0] - nx, O[0] + sl.shape[0] * dx - nx, O[1] - ny, O[1] + sl.shape[1] * dx - ny]
        im = ax.imshow(sl.T, origin="lower", extent=ext, cmap="viridis", vmin=0, vmax=6)
        ax.plot(0, 0, "r+", ms=12)
        ax.set_xlim(-35, 35)
        ax.set_ylim(-35, 35)
        ax.set_aspect("equal")
        ax.set_title("%s  %.2f mm above the bed" % (lab, h), fontsize=8)
        ax.tick_params(labelsize=6)
fig.colorbar(im, ax=axs, shrink=0.4, label="air speed m/s")
fig.suptitle("Airflow in the bed layer (plan view, nozzle at the red +; +Y up = fan side; grey/blank = solid)")
plt.savefig("runs/layer_slices_compare.png", dpi=55, bbox_inches="tight")
print("wrote runs/layer_slices_compare.png")
