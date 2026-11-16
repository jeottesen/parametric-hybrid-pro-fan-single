"""Airflow comparison from more angles for the Pro, BB Dual and the candidates: (A) 3D streamlines from the mean velocity field (seeded in the fast air near the nozzle, integrated both ways) over translucent geometry, 5 viewpoints; (B) vertical sections across the jet: YZ planes at x = -8, 0, +8 and XZ planes at y = +6, +14 mm from the nozzle axis.
All in the nozzle frame (z from the tip; bed at -0.3), same colour scale (0-6 m/s). usage: python -I duct/render_airflow.py d0 d1 ... -> runs/airflow_streamlines_compare.png, runs/airflow_sections_compare.png"""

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
from mpl_toolkits.mplot3d.art3d import Line3DCollection, Poly3DCollection
from scipy.interpolate import RegularGridInterpolator

from designs import DESIGNS, load_parts

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from geom import paths as PA

names = sys.argv[1:]
S = 75.0
NOZ0 = np.array([325.88, -258.65, 458.45])


def geometry(label):
    """translucent meshes (nozzle-frame, shifted by the design's own tip) + V6"""
    if label == "Pro bracket":
        D = DESIGNS["pro_stock"]
        P = load_parts(D)
        body = [m for n, m in P["body"] if "Bracket" in n]
    elif label.startswith("BB Dual"):
        D = DESIGNS["bbdual_owner7_s3"]
        P = load_parts(D)
        body = [m for n, m in P["body"] if "shroud" in n.lower()]
    else:
        D = DESIGNS["stock_owner7_s0"]
        P = load_parts(D)
        b = trimesh.load("data/alt/split/base_stock.stl")
        d = trimesh.load("duct/out/%s.stl" % label)
        body = [b, d]
    return body, P["v6"]


def field(base):
    M = json.load(open(base + ".json"))
    Z = np.load(base + "_res.npz")
    O = np.array(M["origin"])
    dx = M["dx"]
    sh = Z["solid"].shape
    sp = np.sqrt(Z["ux"] ** 2 + Z["uy"] ** 2 + Z["uz"] ** 2) * S
    sol = Z["solid"]
    nx, ny = M["nozzles"][0]
    tip = M["tip"]
    xs = O[0] + (np.arange(sh[0]) + 0.5) * dx - nx
    ys = O[1] + (np.arange(sh[1]) + 0.5) * dx - ny
    zs = O[2] + (np.arange(sh[2]) + 0.5) * dx - tip
    V = [np.where(sol, 0.0, Z[k] * S) for k in ("ux", "uy", "uz")]
    itp = [RegularGridInterpolator((xs, ys, zs), v, bounds_error=False, fill_value=0.0) for v in V]
    return dict(xs=xs, ys=ys, zs=zs, sp=np.where(sol, np.nan, sp), itp=itp, tipz=tip, nxy=(nx, ny), dx=dx)


def streamlines(F, nseed=110, seed=3):
    rng = np.random.default_rng(seed)
    X, Y, Zg = np.meshgrid(F["xs"], F["ys"], F["zs"], indexing="ij")
    sp = F["sp"]
    ok = np.isfinite(sp) & (sp > 2.0) & (np.abs(X) < 30) & (np.abs(Y) < 40) & (Zg > -0.2) & (Zg < 12)
    idx = np.argwhere(ok)
    if len(idx) == 0:
        return []
    pick = idx[rng.choice(len(idx), size=min(nseed, len(idx)), replace=False)]
    seeds = np.c_[F["xs"][pick[:, 0]], F["ys"][pick[:, 1]], F["zs"][pick[:, 2]]]
    lines = []
    vel = lambda p: np.array([f(p[None])[0] for f in F["itp"]])
    for s in seeds:
        for sgn in (1, -1):
            p = s.copy()
            pts = [p.copy()]
            for _ in range(160):
                v = sgn * vel(p)
                n = np.linalg.norm(v)
                if n < 0.4:
                    break
                h = 0.5 / n
                k2 = sgn * vel(p + 0.5 * h * v)
                k3 = sgn * vel(p + 0.5 * h * k2)
                k4 = sgn * vel(p + h * k3)
                p = p + h / 6 * (v + 2 * k2 + 2 * k3 + k4)
                if p[2] < -0.3 or p[2] > 60 or abs(p[0]) > 60 or abs(p[1]) > 60:
                    break
                pts.append(p.copy())
            if len(pts) > 3:
                lines.append((np.array(pts), sgn))
    return lines


rows = [
    ("Pro bracket", "runs/pro_stock_isofan_0.5_g0.3"),
    ("BB Dual (semicircle shroud)", "runs/openlb_fan_bbdual_0.5_g0.3"),
] + [(n, PA.run_base(n, "flat")) for n in names]
FIELDS = {lab: field(b) for lab, b in rows}
LINES = {lab: streamlines(FIELDS[lab]) for lab, _ in rows}
VIEWS = [
    ("front (-Y)", 14, -90),
    ("front-left", 28, -135),
    ("right (+X)", 14, 0),
    ("back-right", 28, 45),
    ("top", 85, -90),
]
fig = plt.figure(figsize=(21, 4.2 * len(rows)))
cm = plt.cm.viridis
for r, (lab, _b) in enumerate(rows):
    key = "BB Dual" if lab.startswith("BB Dual") else lab
    body, v6 = geometry(lab if not lab.startswith("BB Dual") else "BB Dual")
    F = FIELDS[lab]
    tip = F["tipz"]
    nx, ny = F["nxy"]
    shift = np.array([nx, ny, tip])
    meshes = [(m, "#c9b48a" if i == 0 else "#d95f02", 0.30) for i, m in enumerate(body)] + [
        (m, "#8a8f98", 0.22) for m in v6
    ]
    for c, (tt, el, az) in enumerate(VIEWS):
        ax = fig.add_subplot(len(rows), len(VIEWS), r * len(VIEWS) + c + 1, projection="3d")
        for m, col, al in meshes:
            mm = m.copy()
            mm.vertices = mm.vertices - shift
            tri = mm.vertices[mm.faces]
            Lm = np.clip(0.5 + 0.5 * (mm.face_normals @ (np.array([0.3, -0.5, 0.8]) / 0.99)), 0.3, 1)
            rgb = np.array(matplotlib.colors.to_rgb(col))
            ax.add_collection3d(
                Poly3DCollection(
                    tri, facecolors=np.c_[rgb[None] * Lm[:, None], np.full(len(Lm), al)], edgecolors="none"
                )
            )
        segs, cols = [], []
        for pts, _sgn in LINES[lab]:
            spd = np.array([np.linalg.norm([f(p[None])[0] for f in F["itp"]]) for p in pts])
            segs.extend(np.stack([pts[:-1], pts[1:]], axis=1))
            cols.extend(cm(np.clip(spd[:-1] / 6.0, 0, 1)))
        if segs:
            ax.add_collection3d(Line3DCollection(segs, colors=cols, linewidths=0.9))
        ax.set_xlim(-40, 30)
        ax.set_ylim(-35, 45)
        ax.set_zlim(-1, 30)
        ax.set_box_aspect((70, 80, 31))
        ax.view_init(el, az)
        ax.set_title("%s: %s" % (lab, tt), fontsize=8)
        ax.tick_params(labelsize=5)
fig.suptitle(
    "Streamlines of the mean flow (colour = speed, 0-6 m/s; seeds in air faster than 2 m/s near the nozzle), over the translucent duct/bracket (tan = mount, orange = new duct) and V6 (grey). Nozzle frame mm, +Y = fan side, front = -Y."
)
plt.tight_layout()
plt.savefig("runs/airflow_streamlines_compare.png", dpi=48)
plt.close()
print("wrote runs/airflow_streamlines_compare.png")
planes = [("YZ", "x", -8.0), ("YZ", "x", 0.0), ("YZ", "x", 8.0), ("XZ", "y", 6.0), ("XZ", "y", 14.0)]
fig, axs = plt.subplots(len(rows), len(planes), figsize=(19, 2.55 * len(rows)))
for r, (lab, _b) in enumerate(rows):
    F = FIELDS[lab]
    for c, (kind, ax_, off) in enumerate(planes):
        ax = axs[r, c]
        if kind == "YZ":
            i = int(np.argmin(np.abs(F["xs"] - off)))
            sl = F["sp"][i, :, :]
            ext = [F["ys"][0], F["ys"][-1], F["zs"][0], F["zs"][-1]]
            xl = (-30, 48)
        else:
            j = int(np.argmin(np.abs(F["ys"] - off)))
            sl = F["sp"][:, j, :]
            ext = [F["xs"][0], F["xs"][-1], F["zs"][0], F["zs"][-1]]
            xl = (-40, 32)
        im = ax.imshow(sl.T, origin="lower", extent=ext, cmap="viridis", vmin=0, vmax=6, aspect="equal")
        ax.set_xlim(*xl)
        ax.set_ylim(-1, 24)
        ax.set_title("%s: %s = %+.0f mm" % (lab, ax_, off), fontsize=7)
        ax.tick_params(labelsize=5)
        if kind == "YZ":
            ax.set_xlabel("y (mm), +y = fan side", fontsize=5)
        else:
            ax.set_xlabel("x (mm)", fontsize=5)
fig.colorbar(im, ax=axs, shrink=0.35, label="air speed m/s")
fig.suptitle("Vertical sections across the jet (grey/blank = solid). z is the height above the tip, bed at -0.3.")
plt.savefig("runs/airflow_sections_compare.png", dpi=55, bbox_inches="tight")
print("wrote runs/airflow_sections_compare.png")
