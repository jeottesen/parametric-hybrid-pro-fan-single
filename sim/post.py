"""Metrics and maps for one run. usage: python -I sim/post.py runs/<design>_<dx>_g<gap>   (reads <base>.json and <base>_res.npz)
Speeds in m/s use the earlier runs' scale: 75 m/s per lattice unit (3 m/s through 476 mm2 = the 'same flow' for every design). Relative numbers only."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import memcap

memcap.apply()
import matplotlib
import numpy as np
from scipy import ndimage

matplotlib.use("Agg")
import matplotlib.pyplot as plt

B = sys.argv[1]
M = json.load(open(B + ".json"))
R = np.load(B + "_res.npz")
S = 75.0
ux, uy, uz, rho, solid = R["ux"], R["uy"], R["uz"], R["rho"], R["solid"]
dx = M["dx"]
O = np.array(M["origin"])
nx, ny, nz = solid.shape
BED = M["bed_z"]
sp = np.sqrt(ux**2 + uy**2 + uz**2) * S
sp[solid] = np.nan
X = O[0] + (np.arange(nx) + 0.5) * dx
Y = O[1] + (np.arange(ny) + 0.5) * dx
Z = O[2] + (np.arange(nz) + 0.5) * dx
XX, YY = np.meshgrid(X, Y, indexing="ij")
out = {"design": M["design"], "dx": dx, "gap": M["gap"], "nozzles": []}
lines = [f"{M['design']}  dx {dx} mm  bed {M['gap']} mm under the tip  ({M['note']})"]
fl_rho = rho[~solid]
lines.append(
    "peak density - 1 in the fluid = %.4f lattice (about %.0f Pa-equivalent; fan loading, relative only); mean over the 1000 highest cells %.4f"
    % (fl_rho.max() - 1, (fl_rho.max() - 1) * 2250, np.sort(fl_rho)[-1000:].mean() - 1)
)


def mean(mask3):
    v = sp[mask3]
    v = v[np.isfinite(v)]
    return float(v.mean()) if v.size else float("nan")


for k, (nxx, nyy) in enumerate(M["nozzles"]):
    rr = np.sqrt((XX - nxx) ** 2 + (YY - nyy) ** 2)
    ang = np.degrees(np.arctan2(YY - nyy, XX - nxx))
    r = {}
    zs = (Z >= BED + 0.3) & (Z < BED + 3.3)
    for nm, msk in (
        ("+X", (ang >= -45) & (ang < 45)),
        ("+Y", (ang >= 45) & (ang < 135)),
        ("-X", (ang >= 135) | (ang < -135)),
        ("-Y", (ang >= -135) & (ang < -45)),
    ):
        m = np.zeros(solid.shape, bool)
        m[:, :, zs] = (msk & (rr < 20) & (rr > 3))[:, :, None]
        r[nm] = mean(m)
    m = np.zeros(solid.shape, bool)
    m[:, :, (Z >= BED + 0.3) & (Z < BED + 2.3)] = (rr < 8)[:, :, None]
    r["tip8"] = mean(m)
    m = np.zeros(solid.shape, bool)
    m[:, :, zs] = ((rr < 20) & (rr > 3))[:, :, None]
    r["ring"] = mean(m)
    zl = (Z >= BED) & (Z < BED + 1.0)
    lay = {}  # first-layer band: the two grid layers just above the bed (0-1 mm), r 3-12 mm
    for nm, msk in (
        ("+X", (ang >= -45) & (ang < 45)),
        ("+Y", (ang >= 45) & (ang < 135)),
        ("-X", (ang >= 135) | (ang < -135)),
        ("-Y", (ang >= -135) & (ang < -45)),
    ):
        m = np.zeros(solid.shape, bool)
        m[:, :, zl] = (msk & (rr < 12) & (rr > 3))[:, :, None]
        lay[nm] = mean(m)
    m = np.zeros(solid.shape, bool)
    m[:, :, zl] = ((rr < 12) & (rr > 3))[:, :, None]
    r["layer"] = mean(m)
    r["layer_sectors"] = lay
    lv = np.array(list(lay.values()))
    r["layer_min_over_max"] = float(np.nanmin(lv) / np.nanmax(lv)) if np.nanmax(lv) > 0 else 0.0
    v = np.array([r[s] for s in ("+X", "+Y", "-X", "-Y")])
    r["min_over_max"] = float(np.nanmin(v) / np.nanmax(v)) if np.nanmax(v) > 0 else 0.0
    out["nozzles"].append(r)
    lines.append(
        f" nozzle {k} at x {nxx:.1f}: sectors (0.3-3.3 mm above bed, r 3-20)  +X %.2f  +Y %.2f  -X %.2f  -Y %.2f m/s | ring mean %.2f | within 8 mm of axis, 0.3-2.3 mm: %.2f | weakest/strongest side %.2f"
        % (r["+X"], r["+Y"], r["-X"], r["-Y"], r["ring"], r["tip8"], r["min_over_max"])
    )
# where the air leaves the domain (mass flux through the four open side faces)
fl = {"-X face": -ux[0].sum(), "+X face": ux[-1].sum(), "-Y face": -uy[:, 0].sum(), "+Y face": uy[:, -1].sum()}
tot = sum(max(v, 0) for v in fl.values())
out["outflow_share"] = {k: float(max(v, 0) / tot) if tot > 0 else 0 for k, v in fl.items()}
lines.append(
    " outflow through the open sides: " + ", ".join("%s %.0f%%" % (k, 100 * v) for k, v in out["outflow_share"].items())
)
# air that actually goes along the bed (0.3-3.3 mm) vs the whole flow: mean speed over the whole bed layer within 30 mm of any nozzle
# ---- numbers that line up with the plan (probe box, flow rate, pressure drop); definitions in sim/probe.json ----
PB = json.load(open(os.path.join(HERE, "probe.json")))
hw = PB["half_width_mm"]
zlo, zhi = BED + PB["z_above_bed_mm"][0], BED + PB["z_above_bed_mm"][1]
nxx, nyy = M["nozzles"][0]
bx = (
    ((np.abs(X - nxx) <= hw)[:, None, None])
    & ((np.abs(Y - nyy) <= hw)[None, :, None])
    & ((zlo <= Z) & (zhi >= Z))[None, None, :]
    & ~solid
)
spd = np.sqrt(ux**2 + uy**2 + uz**2) * S
hsp = np.sqrt(ux**2 + uy**2) * S
inl = np.load(B + ".npz")["inlet"]
QL = (
    float(M.get("flow_lattice", 0.04 * 476.0)) * S * 1e-3
)  # lattice flux (mm2) x speed scale (m/s) = mm2 m/s -> x1e-3 = L/s
near = ndimage.binary_dilation(inl, iterations=max(1, int(round(6.0 / dx)))) & ~inl & ~solid
dp = float(
    (np.percentile(rho[near], 95) - 1) * 2250
)  # plenum static pressure: 95th percentile of density within 6 mm of the inlet, x rho_air x S^2 / 3 (Pa-equivalent, relative; the velocity-inlet cells themselves are overwritten each step)
out["probe_box"] = {
    "half_width_mm": hw,
    "z_above_bed_mm": PB["z_above_bed_mm"],
    "cells": int(bx.sum()),
    "mean_speed_ms": round(float(spd[bx].mean()), 3),
    "mean_horizontal_speed_ms": round(float(hsp[bx].mean()), 3),
    "mean_uz_ms": round(float((uz * S)[bx].mean()), 3),
}
out["flow_rate_L_s_imposed"] = round(QL, 3)
out["pressure_drop_Pa_relative"] = round(dp, 1)
lines.append(
    " probe box (+-%.0f mm about the nozzle axis, %.1f-%.1f mm above the bed): mean speed %.2f m/s (horizontal %.2f, vertical %.2f) | imposed flow %.2f L/s | plenum pressure %.0f Pa-equivalent (relative)"
    % (
        hw,
        *PB["z_above_bed_mm"],
        out["probe_box"]["mean_speed_ms"],
        out["probe_box"]["mean_horizontal_speed_ms"],
        out["probe_box"]["mean_uz_ms"],
        out["flow_rate_L_s_imposed"],
        dp,
    )
)
json.dump(out, open(B + ".metrics.json", "w"), indent=1)
open(B + ".post.txt", "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
# maps
fig, axs = plt.subplots(1, 2, figsize=(15, 6.5))
k = int(np.floor((BED + 1.3 - O[2]) / dx))
im = axs[0].imshow(
    sp[:, :, k].T, origin="lower", extent=(O[0], O[0] + nx * dx, O[1], O[1] + ny * dx), cmap="viridis", vmin=0, vmax=5
)
for nxx, nyy in M["nozzles"]:
    axs[0].plot(nxx, nyy, "r+", ms=14)
axs[0].set_title(f"{M['design']}: air speed 1.3 mm above the bed (m/s)")
axs[0].set_aspect("equal")
plt.colorbar(im, ax=axs[0], fraction=0.04)
nxx, nyy = M["nozzles"][0]
i = int((nxx - O[0]) // dx)
sec = sp[i, :, :]
im = axs[1].imshow(
    sec.T, origin="lower", extent=(O[1], O[1] + ny * dx, O[2], O[2] + nz * dx), cmap="viridis", vmin=0, vmax=5
)
sub = 4
yy_, zz_ = np.meshgrid(Y[::sub], Z[::sub], indexing="ij")
axs[1].quiver(yy_, zz_, (uy[i] * S)[::sub, ::sub], (uz[i] * S)[::sub, ::sub], color="w", scale=120, width=0.002)
axs[1].set_title(f"vertical section through nozzle 0 (x = {nxx:.1f}): Y-Z, arrows = in-plane flow")
axs[1].set_aspect("equal")
plt.tight_layout()
plt.savefig(B + ".png", dpi=65)
