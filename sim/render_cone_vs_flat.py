"""Side-by-side pictures of a flat-bed run and a cone run (same design). usage (herome venv, has matplotlib): python -I sim/render_cone_vs_flat.py <flat base> <cone base> <out.png>
Row 1: vertical section through the nozzle axis (plane x = nozzle x), speed in m/s, white = solid, cone outline in black. Row 2: top view of the band-mean speed (cells 0.2-1.3 mm from the surface) with the 3-12 mm ring and the 8 sector
boundaries. Row 3: sector speeds (45 degrees each from +X counter-clockwise), from <base>.metrics_v2.json."""

import json
import math
import sys

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

S = 75.0


def load(b):
    M = json.load(open(b + ".json"))
    R = np.load(b + "_res.npz")
    m = json.load(open(b + ".metrics_v2.json"))
    sol = R["solid"]
    sp = np.sqrt(R["ux"] ** 2 + R["uy"] ** 2 + R["uz"] ** 2) * S
    sp[sol] = np.nan
    O = np.array(M["origin"])
    dx = M["dx"]
    nx, ny, nz = sol.shape
    return M, m, sp, sol, O, dx, (nx, ny, nz)


fig, axs = plt.subplots(3, 2, figsize=(13, 17), gridspec_kw={"height_ratios": [1.25, 1.0, 0.7]})


def _t(b):
    sc = json.load(open(b + ".json")).get("scenario")
    return "flat bed" if not sc else "cone %g deg, top r %g mm" % (sc["slope_deg"], sc["top_r_mm"])


for c, (b, title) in enumerate(((sys.argv[1], _t(sys.argv[1])), (sys.argv[2], _t(sys.argv[2])))):
    M, m, sp, sol, O, dx, (nx, ny, nz) = load(b)
    nxx, nyy = M["nozzles"][0]
    bed = M["bed_z"]
    X = O[0] + (np.arange(nx) + 0.5) * dx
    Y = O[1] + (np.arange(ny) + 0.5) * dx
    Z = O[2] + (np.arange(nz) + 0.5) * dx
    i = int(np.argmin(abs(X - nxx)))
    sec = sp[i]
    ext = (
        O[1] - nyy,
        O[1] + ny * dx - nyy,
        O[2] - M.get("bed_z_flat", bed),
        O[2] + nz * dx - M.get("bed_z_flat", bed),
    )  # axes: y rel. to the nozzle, z rel. to the flat-bed plane (0 = the usual bed, tip at +0.3)
    ax = axs[0, c]
    im = ax.imshow(np.where(np.isnan(sec), np.nan, sec).T, origin="lower", extent=ext, cmap="viridis", vmin=0, vmax=8)
    ax.set_facecolor("white")
    ax.set_xlim(-30, 30)
    ax.set_ylim(-14 if c else -2, 22)
    ax.set_title(
        "%s: speed (m/s) in the plane x = nozzle\n(duct/fan side +Y on the right, front -Y on the left)" % title,
        fontsize=9,
    )
    ax.set_xlabel("y - nozzle y (mm)")
    ax.set_ylabel("z - usual bed plane (mm)")
    plt.colorbar(im, ax=ax, fraction=0.035)
    # top view of the band
    sc = M.get("scenario")
    X2, Y2 = np.meshgrid(X, Y, indexing="ij")
    rho_ = np.hypot(X2 - nxx, Y2 - nyy)
    colmean = np.full((nx, ny), np.nan)
    if sc:
        zt, R0, L = sc["top_z"], sc["top_r_mm"], (sc["top_z"] - bed) / math.tan(math.radians(sc["slope_deg"]))
        zs = np.where(
            rho_ <= R0, zt, np.where(rho_ <= R0 + L, zt - (rho_ - R0) * math.tan(math.radians(sc["slope_deg"])), bed)
        )
    else:
        zs = np.full((nx, ny), bed)
    dz = Z[None, None, :] - zs[:, :, None]
    band = (dz >= 0.2) & (dz <= 1.3) & np.isfinite(sp)
    cnt = band.sum(2)
    tot = np.where(band, sp, 0).sum(2)
    colmean[cnt > 0] = (
        tot[cnt > 0] / cnt[cnt > 0]
    )  # vertical band, close to the normal band on the top disc and the 45 deg slope
    ax = axs[1, c]
    w = 30
    ax.imshow(
        colmean.T,
        origin="lower",
        extent=(O[0] - nxx, O[0] + nx * dx - nxx, O[1] - nyy, O[1] + ny * dx - nyy),
        cmap="viridis",
        vmin=0,
        vmax=6,
    )
    ax.set_xlim(-w, w)
    ax.set_ylim(-w, w)
    for r in (3, 12):
        ax.add_patch(plt.Circle((0, 0), r, fill=False, ec="w", lw=0.8, ls="--"))
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        ax.plot([0, 14 * math.cos(a)], [0, 14 * math.sin(a)], "w:", lw=0.6)
    ax.plot(0, 0, "r+", ms=12)
    ax.set_title(
        "%s: band-mean speed, top view (+X right, +Y up)\nrings r = 3, 12 mm; dotted = sector edges (vertical-column band: poor on steep slopes)"
        % title,
        fontsize=9,
    )
    ax.set_aspect("equal")
    ax = axs[2, c]
    ss = m["sector_speed"]
    ax.bar(
        range(8),
        ss,
        color=[
            "tab:blue" if s > 1.2 * np.nanmean(ss) else ("tab:red" if s < 0.6 * np.nanmean(ss) else "tab:gray")
            for s in ss
        ],
    )
    ax.set_xticks(range(8))
    ax.set_xticklabels(["+X", "+X+Y", "+Y", "-X+Y", "-X", "-X-Y", "-Y", "+X-Y"], fontsize=8)
    ax.set_ylim(0, 3.6)
    ax.set_ylabel("m/s")
    ax.set_title(
        "sector speeds: uniformity8 %.2f, cooling power(0.6) %.3f, wash ratio %.2f"
        % (m["uniformity8"], m["cooling_power_0.6"], m["nozzle_wash"]["ratio_to_band"]),
        fontsize=9,
    )
plt.tight_layout()
plt.savefig(sys.argv[3], dpi=70)
print("wrote", sys.argv[3])
