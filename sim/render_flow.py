"""Standard airflow renders: bed view (XY, 1.3 mm above the bed), side view (YZ through the nozzle, looking along X), front view (XZ through the nozzle, looking along Y).
Same windows (nozzle +-45 mm, bed to bed+45 mm) and colour scale for every design. usage: render_flow.py out_prefix  <base1> <base2> ...   (base = runs/<design>_<dx>_g<gap>)"""

import json
import sys

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

S = 75.0
VMAX = 6.0
W = 45.0
H = 45.0


def load(b):
    M = json.load(open(b + ".json"))
    R = np.load(b + "_res.npz")
    met = json.load(open(b + ".metrics.json"))
    return M, R, met


def panels(b, axs):
    M, R, met = load(b)
    solid = R["solid"]
    ux, uy, uz = R["ux"] * S, R["uy"] * S, R["uz"] * S
    dx = M["dx"]
    O = np.array(M["origin"])
    nx, ny, nz = solid.shape
    sp = np.sqrt(ux**2 + uy**2 + uz**2)
    sp[solid] = np.nan
    X = O[0] + (np.arange(nx) + 0.5) * dx
    Y = O[1] + (np.arange(ny) + 0.5) * dx
    Z = O[2] + (np.arange(nz) + 0.5) * dx
    nxx, nyy = M["nozzles"][0]
    bed = M["bed_z"]
    cm = plt.get_cmap("viridis").copy()
    cm.set_bad("#3a3a3a")
    k = int((bed + 1.3 - O[2]) // dx)
    i = int((nxx - O[0]) // dx)
    j = int((nyy - O[1]) // dx)
    q = max(1, int(round(3.0 / dx)))

    def draw(ax, A, ext, u, v, hx, hy, title, mark):
        im = ax.imshow(A.T, origin="lower", extent=ext, cmap=cm, vmin=0, vmax=VMAX, interpolation="nearest")
        h, w = np.meshgrid(hx[::q], hy[::q], indexing="ij")
        ax.quiver(h, w, u[::q, ::q], v[::q, ::q], color="w", scale=150, width=0.0018)
        ax.plot(*mark, "r+", ms=14, mew=2)
        ax.set_aspect("equal")
        ax.set_title(title, fontsize=9)
        return im

    t = f"{M['design']}   ring mean {met['nozzles'][0]['ring']:.2f} m/s, within 8 mm {met['nozzles'][0]['tip8']:.2f} m/s"
    im = draw(
        axs[0],
        sp[:, :, k],
        (O[0], O[0] + nx * dx, O[1], O[1] + ny * dx),
        ux[:, :, k],
        uy[:, :, k],
        X,
        Y,
        "bed view (XY, 1.3 mm above the bed)\n" + t,
        (nxx, nyy),
    )
    axs[0].set_xlim(nxx - W, nxx + W)
    axs[0].set_ylim(nyy - W, nyy + W)
    draw(
        axs[1],
        sp[i],
        (O[1], O[1] + ny * dx, O[2], O[2] + nz * dx),
        uy[i],
        uz[i],
        Y,
        Z,
        f"side view (YZ through the nozzle, x = {nxx:.1f}; fan side +Y on the right)",
        (nyy, M["tip"]),
    )
    axs[1].set_xlim(nyy - W, nyy + W)
    axs[1].set_ylim(bed - 1, bed + H)
    draw(
        axs[2],
        sp[:, j],
        (O[0], O[0] + nx * dx, O[2], O[2] + nz * dx),
        ux[:, j],
        uz[:, j],
        X,
        Z,
        f"front view (XZ through the nozzle, y = {nyy:.1f}; looking from +Y toward the front)",
        (nxx, M["tip"]),
    )
    axs[2].set_xlim(nxx - W, nxx + W)
    axs[2].set_ylim(bed - 1, bed + H)
    return im


out, bases = sys.argv[1], sys.argv[2:]
for b in bases:
    fig, axs = plt.subplots(1, 3, figsize=(21, 6.5))
    im = panels(b, axs)
    fig.colorbar(im, ax=axs, fraction=0.015, label="air speed, m/s (same scale on every render)")
    plt.savefig(f"{b}.flow.png", dpi=55, bbox_inches="tight")
    plt.close(fig)
fig, axs = plt.subplots(len(bases), 3, figsize=(21, 6.2 * len(bases)))
for r, b in enumerate(bases):
    im = panels(b, axs[r])
fig.colorbar(im, ax=axs, fraction=0.012, label="air speed, m/s")
plt.savefig(out, dpi=50, bbox_inches="tight")
