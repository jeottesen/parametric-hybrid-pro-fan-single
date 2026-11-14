"""Airflow and blower-to-duct joint renders of one design from a stored run (herome venv: matplotlib, trimesh, scipy).
usage: python -I duct/render_flow_joint.py <name> [<run dir name>=cone12_f2_t060]  -> <design dir>/renders/airflow.png and joint.png
airflow.png: speed (m/s, 0-6) with streamlines in the vertical plane through the nozzle, the vertical plane through the mouth centre, and the horizontal plane 0.5 mm above the tip; outlines of the duct+base (orange) and the hot end (blue). Nozzle frame mm (z above the tip, +Y = fan side, front of the printer = -Y).
joint.png: the blower spout (grey) meeting the duct (orange) and the base (tan), in the FAN frame (y = flow direction out of the blower, spout ends at y = -20.0, the duct starts at -20.5): speed along the flow in the plane x = -5 through the middle, and across the flow at y = -19.0 (inside the spout), -20.25 (the gap between spout end and base cut) and -21.5 (inside the duct entry)."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
os.chdir(ROOT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "sim"))
import matplotlib
import numpy as np
import trimesh

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from geom import paths as PA
from scipy.ndimage import map_coordinates

from designs import DESIGNS, fan_frame, load_parts

name = sys.argv[1]
run = sys.argv[2] if len(sys.argv) > 2 else "cone12_f2_t060"
D = PA.design_dir(name, create=False)
R_ = D + "/sim/" + run
M = json.load(open(R_ + "/res.json"))
Z = np.load(R_ + "/res_res.npz")
S = 75.0
dx = M["dx"]
O = np.array(M["origin"])
solid = Z["solid"]
U = np.stack([Z["ux"], Z["uy"], Z["uz"]], -1) * S
U[solid] = np.nan
sp = np.linalg.norm(U, axis=-1)
Rm, t = fan_frame(DESIGNS["stock_owner7_s0"])
Rm = np.asarray(Rm, float)
t = np.asarray(t, float)
nxx, nyy = M["nozzles"][0]
P = load_parts(dict(DESIGNS["stock_owner7_s0"]))
tip = np.vstack([m.vertices for m in P["v6"]])[:, 2].min()
NOZ = np.array([nxx, nyy, tip])
VMAX = 6.0
print_m = trimesh.load(D + "/print.stl")
duct_m = trimesh.load(D + "/duct.stl")
base_m = trimesh.load("data/alt/split/base_stock.stl")
blow_loc = trimesh.load("data/blower/owner_blower.stl")


def outlines(mesh, origin, normal, frame):
    """polylines of the section of `mesh` (already in the plotting frame) by a plane"""
    s = mesh.section(plane_origin=origin, plane_normal=normal)
    return [] if s is None else s.discrete


def draw(ax, lines, ix, color, lw=1.1):
    for L in lines:
        ax.plot(L[:, ix[0]], L[:, ix[1]], color=color, lw=lw)


def sample(pts_world):
    idx = ((pts_world - O) / dx - 0.5).T
    v = map_coordinates(sp, idx, order=1, mode="nearest", cval=np.nan)
    m = map_coordinates(solid.astype(float), idx, order=1, mode="nearest")
    v[m > 0.5] = np.nan
    return v


cm = matplotlib.colormaps["inferno"].copy()
cm.set_bad("#9aa3ad")
# ------------------------------------------------------------------ airflow (nozzle frame)
fig, axs = plt.subplots(1, 3, figsize=(21, 6.4))
wm = trimesh.util.concatenate(list(P["v6"]))
ex = json.load(open(D + "/spec.json"))["exit"]["x_center"]
for ax, (xw, title) in zip(
    axs[:2],
    (
        (nxx, "vertical plane through the nozzle (x = 0)"),
        (nxx + ex, "vertical plane through the mouth (x = %.1f)" % ex),
    ),
):
    ix = int(round((xw - O[0]) / dx - 0.5))
    y = O[1] + (np.arange(sp.shape[1]) + 0.5) * dx - nyy
    z = O[2] + (np.arange(sp.shape[2]) + 0.5) * dx - tip
    sl = sp[ix]
    ax.imshow(
        np.ma.masked_invalid(sl).T,
        origin="lower",
        extent=[y[0] - dx / 2, y[-1] + dx / 2, z[0] - dx / 2, z[-1] + dx / 2],
        cmap=cm,
        vmin=0,
        vmax=VMAX,
        aspect="equal",
    )
    uy, uz = np.nan_to_num(U[ix, :, :, 1]).T, np.nan_to_num(U[ix, :, :, 2]).T
    ax.streamplot(y, z, uy, uz, color="white", linewidth=0.6, density=2.2, arrowsize=0.7)
    draw(
        ax,
        [np.c_[l[:, 0] * 0, l[:, 1] - nyy, l[:, 2] - tip] for l in outlines(print_m, [xw, 0, 0], [1, 0, 0], 0)],
        (1, 2),
        "#ff9a3c",
        1.6,
    )
    draw(
        ax,
        [np.c_[l[:, 0] * 0, l[:, 1] - nyy, l[:, 2] - tip] for l in outlines(wm, [xw, 0, 0], [1, 0, 0], 0)],
        (1, 2),
        "#4aa3ff",
        1.4,
    )
    ax.set_xlim(-26, 22)
    ax.set_ylim(-14, 26)
    ax.set_title(title)
    ax.set_xlabel("y from the nozzle axis (mm), fan side to the right")
    ax.set_ylabel("z above the tip (mm)")
ax = axs[2]
zq = tip + 0.5
xs = O[0] + (np.arange(sp.shape[0]) + 0.5) * dx - nxx
ys = O[1] + (np.arange(sp.shape[1]) + 0.5) * dx - nyy
kz = int(round((zq - O[2]) / dx - 0.5))
ax.imshow(
    np.ma.masked_invalid(sp[:, :, kz]).T,
    origin="lower",
    extent=[xs[0] - dx / 2, xs[-1] + dx / 2, ys[0] - dx / 2, ys[-1] + dx / 2],
    cmap=cm,
    vmin=0,
    vmax=VMAX,
    aspect="equal",
)
ax.streamplot(
    xs,
    ys,
    np.nan_to_num(U[:, :, kz, 0]).T,
    np.nan_to_num(U[:, :, kz, 1]).T,
    color="white",
    linewidth=0.6,
    density=2.2,
    arrowsize=0.7,
)
draw(ax, [l - np.r_[nxx, nyy, 0] for l in outlines(print_m, [0, 0, zq], [0, 0, 1], 0)], (0, 1), "#ff9a3c", 1.6)
draw(ax, [l - np.r_[nxx, nyy, 0] for l in outlines(wm, [0, 0, zq], [0, 0, 1], 0)], (0, 1), "#4aa3ff", 1.4)
ax.set_xlim(-26, 22)
ax.set_ylim(-26, 24)
ax.set_title("horizontal plane 0.5 mm above the nozzle tip (front of the printer is down)")
ax.set_xlabel("x (mm)")
ax.set_ylabel("y (mm)")
sm = plt.cm.ScalarMappable(cmap=cm, norm=plt.Normalize(0, VMAX))
fig.colorbar(sm, ax=axs, shrink=0.8, label="air speed m/s (relative: raised viscosity, fan model 2)")
fig.suptitle(
    "%s: airflow (cone scenario, run %s); orange = duct + base, blue = hot end, grey = solid" % (name, run), fontsize=13
)
os.makedirs(D + "/renders", exist_ok=True)
fig.savefig(D + "/renders/airflow.png", dpi=110, bbox_inches="tight")
plt.close(fig)
# ------------------------------------------------------------------ joint (fan frame)
to_loc = lambda m: trimesh.Trimesh((m.vertices - t) @ Rm, m.faces, process=False)
duct_l, base_l = to_loc(duct_m), to_loc(base_m)
fig, axs = plt.subplots(1, 4, figsize=(24, 7.2), gridspec_kw={"width_ratios": [1.5, 1, 1, 1]})


def local_plane(ax, axes, fixed, ranges, title, norm):
    (a0, a1), (r0, r1) = axes, ranges
    g0 = np.arange(r0[0], r0[1], 0.1)
    g1 = np.arange(r1[0], r1[1], 0.1)
    G0, G1 = np.meshgrid(g0, g1, indexing="ij")
    L = np.zeros(G0.shape + (3,))
    L[..., a0] = G0
    L[..., a1] = G1
    L[..., 3 - a0 - a1] = fixed
    pw = L.reshape(-1, 3) @ Rm.T + t
    v = sample(pw).reshape(G0.shape)
    ax.imshow(
        np.ma.masked_invalid(v).T,
        origin="lower",
        extent=[r0[0], r0[1], r1[0], r1[1]],
        cmap=cm,
        vmin=0,
        vmax=VMAX,
        aspect="equal",
    )
    o = np.zeros(3)
    o[3 - a0 - a1] = fixed
    n = np.zeros(3)
    n[3 - a0 - a1] = 1
    for m, c, lw in ((blow_loc, "#d0d0d0", 1.3), (base_l, "#d9b77a", 1.2), (duct_l, "#ff9a3c", 1.8)):
        draw(ax, outlines(m, o, n, 0), (a0, a1), c, lw)
    ax.set_title(title, fontsize=10)
    ax.set_xlabel("fan-frame %s (mm)" % "xyz"[a0])
    ax.set_ylabel("fan-frame %s (mm)" % "xyz"[a1])


local_plane(
    axs[0],
    (1, 2),
    -5.0,
    ((-30, -12), (-3, 23)),
    "ALONG the flow (plane x = -5), flow goes left:\nblower spout (grey) into the duct (orange);\nspout wall ends at y = -20.0, base cut at -20.5",
    None,
)
for ax, y in zip(axs[1:], (-19.0, -20.25, -21.5)):
    local_plane(
        ax,
        (0, 2),
        y,
        ((-24, 14), (-3, 23)),
        "ACROSS the flow at y = %.2f\n%s"
        % (y, {-19.0: "inside the spout", -20.25: "between spout end and base cut", -21.5: "inside the duct entry"}[y]),
        None,
    )
sm = plt.cm.ScalarMappable(cmap=cm, norm=plt.Normalize(0, VMAX))
fig.colorbar(sm, ax=axs, shrink=0.8, label="air speed m/s")
fig.suptitle(
    "%s: blower-to-duct joint (grey outline = blower housing, tan = base, orange = duct; flow leaves the blower toward -y)"
    % name,
    fontsize=13,
    y=1.02,
)
fig.savefig(D + "/renders/joint.png", dpi=110, bbox_inches="tight")
print("wrote", D + "/renders/{airflow,joint}.png")
