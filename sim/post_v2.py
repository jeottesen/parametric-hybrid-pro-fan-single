"""v2 metrics for one run, both scenarios (designs/split_duct_v0/DESIGN.md R1, R2). usage (lbm venv): python -I sim/post_v2.py <base> [--fan <fan_state.txt>] [--design stock_owner7_s0]
<base> = runs/<name> with <base>.json (scenario flat: no "scenario" key; cone: "scenario" from openlb_case/stock_stl/make_cone_base.py) and <base>_res.npz. Writes <base>.metrics_v2.json and prints a summary.

Target surface: flat = the bed plane; cone = the truncated cone (top disc, slope) with the lowered bed beyond it. Each fluid cell gets its distance d to the nearest surface and an arc length s along the
surface profile from the nozzle axis (flat: s = horizontal radius). SURFACE BAND = cells with 0.2 <= d <= 1.3 mm (cell centres at 0.25, 0.75, 1.25 mm) and 3 <= s <= 12 mm (flat: the first-layer disc of the old
"layer" metric; cone: the slope under the nozzle).
  cooling_power_p  mean over the band of speed^p (p = 0.6; 0.5 and 0.8 reported to check the ranking does not flip)           [R2]
  sector_speed[8]  band-mean speed in 8 azimuth sectors of 45 deg centred on +X, +X+Y, ...; uniformity8 = weakest / strongest [R1]
  nozzle_wash      mean speed in a shell of 1.5 mm around the nozzle, heat break and heater block (V6 parts 3, 0, 1); ratio to the band mean speed [R1]
  hotend_wash      same shell around ALL four V6 parts incl. the heat sink (3, 0, 1, 2): clogs/heat creep come from air on the hot end, so this is the penalty term (mean speed, mean speed^0.6, ratio to the band);
                   heatsink_wash = the heat-sink-only shell
  aim              share of the toward-nozzle flux through the plane 6 mm from the nozzle axis (middle 28 mm) that is below 2.5 mm above the usual bed plane ("low_share"), and the flux-weighted height of that jet
  radial_aim       for two or more jets (the plane measure above only sees the fan-side jet): inward flow through a ring of radius 6 mm around the nozzle axis, per 45 degree sector (L/s), its share below 2.5 mm above the usual bed plane, and the totals
  front_coverage   weakest three ADJACENT sectors: min over the 8 rolling windows of the mean band cooling power (speed^0.6), and that over the overall mean; a split duct has to lift this, uniformity8 alone only compares extremes
  Q, dP            from fan_state.txt (last line: Q L/s, dP Pa) when given
Speeds in m/s with the project's 75 m/s per lattice unit scale (relative numbers; the bed/cone no-slip layer lowers the lowest cells, so compare designs, not absolutes)."""

import argparse
import glob
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
os.chdir(ROOT)
import numpy as np
from scipy.spatial import cKDTree

ap = argparse.ArgumentParser()
ap.add_argument("base")
ap.add_argument("--fan")
ap.add_argument("--design", default="stock_owner7_s0")
ap.add_argument(
    "--shift", default="0,0,0", help="mount slot shift (x,y,z mm) of the duct mesh, for the duct-in-grid check"
)
ap.add_argument(
    "--shell-zmax",
    type=float,
    default=None,
    help="evaluate the hot-end shells only below this height above the tip (mm), written to <base>.metrics_v2_zmax<h>.json: comparable between a full and a cropped run (a window clips the heat-sink shell)",
)
ap.add_argument(
    "--design-id",
    help="geometry identity from duct/geom/spec.py, stored in the metrics so the score can refuse a result that belongs to another build",
)
ap.add_argument(
    "--duct-mesh",
    help="<design dir>/duct_mesh.npz (exact mesh of the duct ALONE, not the fused print: the base props the fraction up): checks that the duct is solid in the grid the solver used",
)
ap.add_argument(
    "--air-mesh",
    help="<design dir>/parts/air_mesh.npz with --spec <design dir>/spec.json: flow through the duct passage at stations along the path (sim/duct_flow.py) and the mass-balance check against the fan flow",
)
ap.add_argument("--spec")
ap.add_argument(
    "--hot-end-dir",
    help="folder of the four hot end STL files (heat break, heater block, heat sink, nozzle, in that file order) instead of the design's own hot end (tests use stand-ins: the real model is a third-party file that is not in the repository)",
)
ap.add_argument(
    "--inlet-dx", type=float, help="cropped run: grid spacing of the full run that gave the inlet profile (recorded)"
)
ap.add_argument("--nu", type=float, help="viscosity the solver ran with (recorded)")
ap.add_argument(
    "--platform",
    choices=("cpu", "gpu"),
    default="cpu",
    help="where the solver ran (recorded): the CPU and GPU builds give different jet splits, so results of the two are not interchangeable",
)
ap.add_argument(
    "--precision",
    choices=("double", "float"),
    help="lattice precision the solver ran with (recorded; results that lack it come from older builds)",
)
ap.add_argument(
    "--fan-model",
    type=int,
    default=1,
    help="fan model the run was made with (sim/designs.py; recorded, and it sets the share of the fan flow the duct must carry)",
)
a = ap.parse_args()
B = a.base
M = json.load(open(B + ".json"))
R = np.load(B + "_res.npz")
S = 75.0
SHELL_LOW_MM = 22.0
BAND_D = (0.2, 1.3)
S_RANGE = (3.0, 12.0)
WASH_MM = 1.5
WASH_PARTS = (3, 0, 1)  # V6 parts: 3 nozzle, 0 heat break, 1 heater block (2 = heat sink, not counted)
ux, uy, uz, solid = R["ux"], R["uy"], R["uz"], R["solid"]
dx = M["dx"]
O = np.array(M["origin"])
nx, ny, nz = solid.shape
sp = np.sqrt(ux**2 + uy**2 + uz**2) * S
sp[solid] = np.nan
nxx, nyy = M["nozzles"][0]
bed = M["bed_z"]
sc = M.get("scenario")
X = O[0] + (np.arange(nx) + 0.5) * dx
Y = O[1] + (np.arange(ny) + 0.5) * dx
Z = O[2] + (np.arange(nz) + 0.5) * dx
# window around the nozzle axis (the band lies within 12 mm of the axis along the surface; the cone slope at 45 deg is within ~12 mm horizontally)
w = 16.0
ix = np.where(np.abs(X - nxx) <= w)[0]
iy = np.where(np.abs(Y - nyy) <= w)[0]
XX, YY, ZZ = np.meshgrid(X[ix], Y[iy], Z, indexing="ij")
rho = np.hypot(XX - nxx, YY - nyy)
zz = ZZ
# surface profile in the (rho, z) half plane as segments (p0, p1, s at p0)
if sc:
    zt, R0, zb = sc["top_z"], sc["top_r_mm"], bed
    L = (zt - zb) / math.tan(math.radians(sc["slope_deg"]))
    seglen = math.hypot(L, zt - zb)
    segs = [((0.0, zt), (R0, zt), 0.0), ((R0, zt), (R0 + L, zb), R0), ((R0 + L, zb), (200.0, zb), R0 + seglen)]
else:
    segs = [((0.0, bed), (200.0, bed), 0.0)]
dist = np.full(rho.shape, np.inf)
sarc = np.zeros(rho.shape)
for p0, p1, s0 in segs:
    p0, p1 = np.array(p0), np.array(p1)
    v = p1 - p0
    l2 = v @ v
    tt = np.clip(((rho - p0[0]) * v[0] + (zz - p0[1]) * v[1]) / l2, 0, 1)
    dd = np.hypot(rho - (p0[0] + tt * v[0]), zz - (p0[1] + tt * v[1]))
    better = dd < dist
    dist = np.where(better, dd, dist)
    sarc = np.where(better, s0 + tt * math.sqrt(l2), sarc)
spw = sp[np.ix_(ix, iy, np.arange(nz))]
ok = np.isfinite(spw)
band = ok & (dist >= BAND_D[0]) & (dist <= BAND_D[1]) & (sarc >= S_RANGE[0]) & (sarc <= S_RANGE[1]) & (zz > bed - 0.01)
ang = np.degrees(np.arctan2(YY - nyy, XX - nxx)) % 360.0
sec = (((ang + 22.5) // 45) % 8).astype(int)
out = {
    "base": B,
    "scenario": "cone" if sc else "flat",
    "band": {"d_mm": BAND_D, "s_mm": S_RANGE, "cells": int(band.sum())},
}
v = spw[band]
out["band_mean_speed"] = float(v.mean())
for pw in (0.5, 0.6, 0.8):
    out["cooling_power_%.1f" % pw] = float((v**pw).mean())
ss = [float(spw[band & (sec == k)].mean()) if (band & (sec == k)).any() else float("nan") for k in range(8)]
out["sector_speed"] = ss
sp6 = [float((spw[band & (sec == k)] ** 0.6).mean()) if (band & (sec == k)).any() else float("nan") for k in range(8)]
out["sector_cp06"] = sp6
out["uniformity8"] = float(np.nanmin(ss) / np.nanmax(ss)) if np.nanmax(ss) > 0 else 0.0
out["uniformity8_cp06"] = float(np.nanmin(sp6) / np.nanmax(sp6)) if np.nanmax(sp6) > 0 else 0.0
# nozzle wash: shell around the V6 nozzle, heat break and heater block (fluid cells within WASH_MM of their surface)
import trimesh

from designs import DESIGNS, load_parts

if a.hot_end_dir:
    hot_end_files = sorted(glob.glob(os.path.join(a.hot_end_dir, "*.stl")))
    if len(hot_end_files) != 4:
        sys.exit(
            "--hot-end-dir %s must hold exactly four STL files (heat break, heater block, heat sink, nozzle, in that name order), found %d"
            % (a.hot_end_dir, len(hot_end_files))
        )
    P = {"v6": [trimesh.load(f) for f in hot_end_files]}
else:
    P = load_parts(dict(DESIGNS[a.design]))
surf = {i: trimesh.sample.sample_surface(P["v6"][i], 40000, seed=0)[0] for i in (0, 1, 2, 3)}
pts = np.vstack([surf[i] for i in WASH_PARTS])
if a.shell_zmax is not None:
    surf = {i: q[q[:, 2] <= 458.45 + a.shell_zmax] for i, q in surf.items()}
    pts = np.vstack([surf[i] for i in WASH_PARTS])  # the nozzle tip is at assembly z 458.45
cx, cy, cz = [X[ix], Y[iy], Z]
XXf = np.stack([XX.ravel(), YY.ravel(), ZZ.ravel()], 1)
sel = np.isfinite(spw.ravel())
d_v6 = np.full(len(XXf), np.inf)
d_v6[sel] = cKDTree(pts).query(XXf[sel])[0]
shell = (d_v6 <= WASH_MM).reshape(spw.shape)
sw = spw[shell]
out["nozzle_wash"] = {
    "cells": int(shell.sum()),
    "mean_speed": float(sw.mean()),
    "mean_cp06": float((sw**0.6).mean()),
    "ratio_to_band": float(sw.mean() / v.mean()),
}


def shell_of(parts):
    pp = np.vstack([surf[i] for i in parts])
    d = np.full(len(XXf), np.inf)
    d[sel] = cKDTree(pp).query(XXf[sel])[0]
    return (d <= WASH_MM).reshape(spw.shape)


for key, parts in (("hotend_wash", (3, 0, 1, 2)), ("heatsink_wash", (2,))):
    sh = shell_of(parts)
    sv = spw[sh]
    out[key] = {
        "cells": int(sh.sum()),
        "mean_speed": float(sv.mean()),
        "mean_cp06": float((sv**0.6).mean()),
        "ratio_to_band": float(sv.mean() / v.mean()),
    }
if (
    a.shell_zmax is None
):  # the same hot-end shell below SHELL_LOW_MM above the tip: what the score uses since 2026-11-10 (the heat-sink part of the shell sees about 0.04 m/s in every run and only dilutes the mean; a cropped window clips it)
    _all = surf
    surf = {i: q[q[:, 2] <= 458.45 + SHELL_LOW_MM] for i, q in _all.items()}
    sh = shell_of((3, 0, 1, 2))
    sv = spw[sh]
    surf = _all
    out["hotend_wash_z%g" % SHELL_LOW_MM] = {
        "zmax_mm": SHELL_LOW_MM,
        "cells": int(sh.sum()),
        "mean_speed": float(sv.mean()),
        "mean_cp06": float((sv**0.6).mean()),
        "ratio_to_band": float(sv.mean() / v.mean()),
    }
# aim: flux through the plane y = nozzle + 6 mm, toward the nozzle, by height above the usual bed plane (the print-top level)
bedf = M.get("bed_z_flat", bed)
j = int(np.argmin(abs(Y - (nyy + 6.0))))
ii = np.abs(X - nxx) <= 14
F = np.where(solid[ii][:, j, :], 0.0, -(uy[ii][:, j, :] * S))
F = np.where(F > 0, F, 0.0)
zz1 = Z - bedf
out["aim"] = {
    "low_share": float(F[:, zz1 < 2.5].sum() / F.sum()),
    "flux_height_mm": float((F * zz1[None, :]).sum() / F.sum()),
    "plane_y_mm": 6.0,
}
# ring measure (two or more jets): inward flux through the cylinder r = 6 mm about the nozzle axis, by azimuth sector
RR = 6.0
th = np.radians(np.arange(0, 360, 360 / 128.0))
xi = np.clip(np.rint((nxx + RR * np.cos(th) - X[0]) / dx).astype(int), 0, nx - 1)
yi = np.clip(np.rint((nyy + RR * np.sin(th) - Y[0]) / dx).astype(int), 0, ny - 1)
ur = -(ux[xi, yi, :] * np.cos(th)[:, None] + uy[xi, yi, :] * np.sin(th)[:, None]) * S
ur = np.where(solid[xi, yi, :], 0.0, np.maximum(ur, 0.0))
cell = dx * (RR * math.radians(360 / 128.0)) * 1e-3  # mm2 x m/s x 1e-3 = L/s
secr = (((np.degrees(th) + 22.5) // 45) % 8).astype(int)
low = (Z - bedf) < 2.5
flux = [float(ur[secr == k].sum() * cell) for k in range(8)]
lowf = [float(ur[secr == k][:, low].sum() * cell) for k in range(8)]
out["radial_aim"] = {
    "ring_mm": RR,
    "sector_inward_flux_L_s": flux,
    "sector_low_share": [lf / f if f > 0 else 0.0 for lf, f in zip(lowf, flux)],
    "total_inward_flux_L_s": float(sum(flux)),
    "low_share_total": float(sum(lowf) / max(sum(flux), 1e-12)),
}
win = [float(np.mean([sp6[(k + j) % 8] for j in range(3)])) for k in range(8)]
allm = float(np.nanmean(sp6))
out["front_coverage"] = {
    "weakest3_cp06": float(np.nanmin(win)),
    "weakest3_start_sector": int(np.nanargmin(win)),
    "over_mean": float(np.nanmin(win) / allm),
}
if a.fan and os.path.exists(a.fan):
    try:
        q = [l for l in open(a.fan).read().split("\n") if l.strip()][-1].split()
        out["fan"] = {"Q_L_s": float(q[0]), "dP_Pa": float(q[1])}
    except (IndexError, ValueError):
        out["fan"] = {"Q_L_s": float("nan"), "dP_Pa": float("nan")}
sys.path.insert(0, os.path.join(ROOT, "duct"))
from geom import invariants as INV

viol = []
SHIFT = np.array([float(x) for x in a.shift.split(",")])
if a.duct_mesh and os.path.exists(
    a.duct_mesh
):  # the geometry the CFD really used: rasterise the duct on the solver grid and require its cells to be solid there
    z_ = np.load(a.duct_mesh)
    vi, frac, ncell, wslice = INV.duct_cells_in_grid(z_["v"].astype(float) + SHIFT, z_["f"].astype(int), solid, O, dx)
    viol += vi
    out["duct_in_grid"] = {"fraction_solid": frac, "cells": ncell, "weakest_slice": wslice}
if a.fan and "fan" not in out:
    viol.append(INV.Violation("SIM_NO_FAN", "no fan state file %s: the solver did not finish" % a.fan))
if "fan" in out:
    viol += INV.sim_valid(out["fan"]["Q_L_s"], out["fan"]["dP_Pa"])
if (
    a.air_mesh and a.spec and os.path.exists(a.air_mesh)
):  # flow the duct really carries (the fan figure is the slab's): stations along the path, frames from the builder
    import base_v2_cq as _b
    import duct_flow as DF

    P_ = _b.resolve_placement(json.load(open(a.spec)))
    fr = [(t, np.asarray(_b.frame_at(P_, t)[0], float) + _b.NOZ + SHIFT, _b.frame_at(P_, t)[1]) for t in DF.STATIONS]
    z_ = np.load(a.air_mesh)
    am, _, _ = INV.raster_occupied(z_["v"].astype(float) + SHIFT, z_["f"].astype(int), dx, O, solid.shape)
    out["duct_flow"] = DF.duct_flow(ux, uy, uz, solid, O, dx, am, fr)
    if "fan" in out:
        out["duct_flow"]["share_of_fan"] = (
            out["duct_flow"]["Q_L_s"] / out["fan"]["Q_L_s"] if out["fan"]["Q_L_s"] else float("nan")
        )
        viol += INV.mass_balance(
            out["duct_flow"]["Q_L_s"], out["fan"]["Q_L_s"], out["duct_flow"]["spread"], INV.MIN_DUCT_SHARE[a.fan_model]
        )
out["run"] = {
    "dx": dx,
    "inlet_dx": a.inlet_dx,
    "nu": a.nu,
    "fan_model": a.fan_model,
    "platform": a.platform,
    "precision": a.precision,
}  # what the numbers were made with: a cropped run takes its inlet from a full run of another grid, and the viscosity changes with the grid
out["design_id"] = a.design_id
out["invalid"] = [{"code": v.code, "message": v.message} for v in viol]
json.dump(
    out,
    open(B + (".metrics_v2.json" if a.shell_zmax is None else ".metrics_v2_zmax%g.json" % a.shell_zmax), "w"),
    indent=1,
)
for v in viol:
    print("INVALID RESULT %s: %s" % (v.code, v.message))
if os.environ.get("STAGE_DIR"):
    from geom import paths as _PA

    _PA.write_stage(
        os.environ["STAGE_DIR"],
        "sim_post",
        "invalid" if viol else "ok",
        reason=",".join(sorted({v.code for v in viol})) or None,
        band_mean_speed=out["band_mean_speed"],
        cooling_power_06=out["cooling_power_0.6"],
        uniformity8=out["uniformity8"],
    )
print(
    "%s [%s]: band %d cells | mean speed %.2f m/s | cooling power p0.5 %.3f p0.6 %.3f p0.8 %.3f | uniformity8 %.2f (cp0.6 %.2f) | nozzle wash %.2f m/s (%.2f x band)%s"
    % (
        os.path.basename(B),
        out["scenario"],
        out["band"]["cells"],
        out["band_mean_speed"],
        out["cooling_power_0.5"],
        out["cooling_power_0.6"],
        out["cooling_power_0.8"],
        out["uniformity8"],
        out["uniformity8_cp06"],
        out["nozzle_wash"]["mean_speed"],
        out["nozzle_wash"]["ratio_to_band"],
        (" | Q %.2f L/s @ %.0f Pa" % (out["fan"]["Q_L_s"], out["fan"]["dP_Pa"])) if "fan" in out else "",
    )
)
if "duct_flow" in out:
    print(
        "duct flow %.3f L/s (%s of the fan flow; stations differ by %.1f %%)"
        % (
            out["duct_flow"]["Q_L_s"],
            "%.0f %%" % (100 * out["duct_flow"]["share_of_fan"]) if "share_of_fan" in out["duct_flow"] else "n/a",
            100 * out["duct_flow"]["spread"],
        )
    )
print(
    "ring r=6: inward flow %.2f L/s, %.0f %% of it below 2.5 mm | weakest 3 adjacent sectors: cp0.6 %.2f (%.2f x mean, sectors starting at %d x 45 deg)"
    % (
        out["radial_aim"]["total_inward_flux_L_s"],
        100 * out["radial_aim"]["low_share_total"],
        out["front_coverage"]["weakest3_cp06"],
        out["front_coverage"]["over_mean"],
        out["front_coverage"]["weakest3_start_sector"],
    )
)
print(
    "hotend wash (nozzle+break+block+heat sink): %.2f m/s, cp0.6 %.3f, %.2f x band | heat sink alone %.2f m/s | jet at 6 mm: %.0f %% below 2.5 mm, flux height %.1f mm"
    % (
        out["hotend_wash"]["mean_speed"],
        out["hotend_wash"]["mean_cp06"],
        out["hotend_wash"]["ratio_to_band"],
        out["heatsink_wash"]["mean_speed"],
        100 * out["aim"]["low_share"],
        out["aim"]["flux_height_mm"],
    )
)
print("sector speeds (+X, +X+Y, +Y, ... counter-clockwise from +X):", " ".join("%.2f" % s for s in ss))
