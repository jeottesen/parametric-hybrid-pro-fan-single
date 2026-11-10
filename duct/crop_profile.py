"""Inlet profile of a cropped simulation: the time-averaged velocity of a FULL-domain run in the cells of the plane that cuts the domain (two layers, INLET_SHIFT mm from the actuator slab; the whole plane inside the window), written for the cropped solver (openlb_case/stock_crop).
usage (herome or lbm venv): python -I duct/crop_profile.py <full run prefix, e.g. <run dir>/res> <full run fan_state.txt> <out file>
Output: line 1 'Q_L_s dP_Pa count', line 2 'dx_mm ox oy oz' (the full run's grid spacing and origin, m), then one line per slab cell 'x y z ux uy uz p' (m, m/s, Pa gauge: both velocity and pressure of the full run are imposed, so the cropped run sees the same boundary data). OpenLB nodes sit at origin + i dx. The profile (and Q) belong to the design they were taken from."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..")); sys.path.insert(0, os.path.join(ROOT, "sim")); os.chdir(ROOT)
import numpy as np
from designs import DESIGNS, fan_frame, OUT_FACE_Y, fan_slab
OUT_X, OUT_Z = fan_slab()
run, fan_state, out = sys.argv[1:4]; M = json.load(open(run + ".json")); R = np.load(run + "_res.npz"); dx = float(M["dx"]); org = np.array(M["origin"], float); nx, ny, nz = R["solid"].shape
Rm, t = fan_frame(dict(DESIGNS["stock_owner7_s0"])); Rm = np.asarray(Rm, float); t = np.asarray(t, float); inY = OUT_FACE_Y - 0.3 + float(os.environ.get("INLET_SHIFT", 0.0)); th = 2.0 * dx                      # the slab as build_fluid_stl.py / the solver define it, in mm
spec = os.environ.get("CROP", ""); sys.path.insert(0, HERE)                                                                                   # the whole cut plane inside the window, not only the outlet rectangle: air also reaches the duct entrance from the sides of the notch
if spec:
    from geom import crop as CR; lo, hi = CR.window(org, (nx, ny, nz), dx, spec)
else: lo, hi = np.zeros(3, int), np.array([nx, ny, nz])
ii, jj, kk = np.meshgrid(*[np.arange(lo[a], hi[a]) for a in range(3)], indexing="ij"); P = org + np.stack([ii, jj, kk], -1) * dx; L = (P - t) @ Rm                       # local = R^T (p - t)
m = (L[..., 1] <= inY + 1e-9) & (L[..., 1] > inY - th - 1e-9)
ix, iy, iz = ii[m], jj[m], kk[m]; S = 75.0; U = np.stack([R["ux"][ix, iy, iz], R["uy"][ix, iy, iz], R["uz"][ix, iy, iz]], -1) * S; X = (org + np.stack([ix, iy, iz], -1) * dx) * 1e-3; PR = (R["rho"][ix, iy, iz].astype(float) - 1.0) * 2250.0                      # gauge pressure in Pa (post-processing stores rho = 1 + p / 2250)
n = -Rm[:, 1]; rect = (L[m][:, 0] >= OUT_X[0]) & (L[m][:, 0] <= OUT_X[1]) & (L[m][:, 2] >= OUT_Z[0]) & (L[m][:, 2] <= OUT_Z[1]); Q = float((U[rect] @ n).sum() * (dx * 1e-3) ** 3 / (th * 1e-3)) * 1e3; q0, dp0, _ = [float(v) for v in open(fan_state).read().split()[:3]]
Qall = float((U @ n).sum() * (dx * 1e-3) ** 3 / (th * 1e-3)) * 1e3
print("plane cells %d (outlet rectangle %d) | pressure in the rectangle %.1f Pa | normal flow through the rectangle %.3f L/s, through the whole plane %.3f L/s, Q of the full run %.3f L/s" % (len(ix), int(rect.sum()), float(PR[rect].mean()), Q, Qall, q0))
with open(out, "w") as f:
    f.write("%.6f %.4f %d\n%.6f %.9g %.9g %.9g\n" % (q0, dp0, len(ix), dx, org[0] * 1e-3, org[1] * 1e-3, org[2] * 1e-3))
    for p, u, q in zip(X, U, PR): f.write("%.7g %.7g %.7g %.6g %.6g %.6g %.5g\n" % (p[0], p[1], p[2], u[0], u[1], u[2], q))
