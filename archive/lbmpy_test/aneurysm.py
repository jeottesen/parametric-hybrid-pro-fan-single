"""OpenLB's aneurysm3d STL example redone in lbmpy (quick and dirty): same STL, units, resolution, boundary types and inflow ramp.
Walls bounce-back, one Poiseuille velocity inlet (circle 3), four pressure (fixed-density) outlets. usage: aneurysm.py <steps> [cumulant|srt] [openmp 0|1]"""
import sys, time, numpy as np, trimesh
from scipy import ndimage
import pystencils as ps
from lbmpy import LBMConfig, Method, LBStencil, Stencil
from lbmpy.lbstep import LatticeBoltzmannStep
from lbmpy.boundaries import NoSlip, UBB, FixedDensity
steps = int(sys.argv[1]); meth = {"cumulant": Method.CUMULANT, "srt": Method.SRT}[sys.argv[2] if len(sys.argv) > 2 else "cumulant"]
STL = "/home/claude/workspace/third_party/openlb-1.9.0/examples/laminar/aneurysm3d/aneurysm3d.stl"
m = trimesh.load(STL); RES = 120; dx = 0.05 / RES; CFL = 0.02; Re = 708.0; dt = CFL * dx / 0.2; nu = 0.2 * 0.05 / Re; nu_lat = nu * dt / dx ** 2; omega = 1.0 / (3 * nu_lat + 0.5); U0 = CFL                # lattice velocity of the characteristic 0.2 m/s
org = m.bounds[0] - 2 * dx; shp = tuple(int(v) for v in np.ceil((m.bounds[1] + 2 * dx - org) / dx))
centers = np.array([[0.005072, 0.034537, -0.020140], [0.032770, 0.018303, 0.014303], [-0.0224, 0.0185, -0.02975], [0.03653, 0.0152, -0.005], [-0.017263, 0.0355, 0.0193]])
normals = np.array([[-0.026646, 0.963492, -0.266408], [0.906283, -0.171557, 0.386290], [-0.159757, 0.968927, -0.18883], [0.994170, -0.101600, -0.036091], [0.02343, 0.98639, -0.1627]])
radii = np.array([0.001111, 0.001421, 0.002200, 0.001394, 0.002518]); normals /= np.linalg.norm(normals, axis=1)[:, None]; ctr = m.centroid
t0 = time.time(); g = np.zeros(shp, bool)
p, _ = trimesh.sample.sample_surface(m, int(m.area / (0.4 * dx) ** 2), seed=1); i = np.floor((p - org) / dx).astype(int); g[tuple(i.T)] = True
# the vessel ends are open: seal them with discs at each circle's plane so the lumen can be filled, and remember the disc cells as inlet / outlet cells
caps = np.zeros((5,) + shp, bool); ax = np.arange(shp[0])[:, None, None] * 0 + 0
X, Y, Z = (org[k] + (np.arange(shp[k]) + 0.5) * dx for k in range(3)); XX, YY, ZZ = np.meshgrid(X, Y, Z, indexing="ij")
for k in range(5):
    d = np.stack([XX - centers[k, 0], YY - centers[k, 1], ZZ - centers[k, 2]], -1); ax_ = d @ normals[k]; rad = np.linalg.norm(d - ax_[..., None] * normals[k], axis=-1)
    caps[k] = (np.abs(ax_) <= 0.75 * dx) & (rad <= radii[k] + 0.5 * dx); g |= (np.abs(ax_) <= 0.75 * dx) & (rad <= radii[k] + 2.5 * dx)
gd = ndimage.binary_dilation(g, iterations=1); filled = ndimage.binary_erosion(ndimage.binary_fill_holes(gd), iterations=1); lumen = filled & ~g
cap_in = caps[2]; cap_out = caps[0] | caps[1] | caps[3] | caps[4]; lumen &= ~(cap_in | cap_out)
print("grid %s = %.2fM cells, lumen (fluid) cells %d (%.1f%%), inlet cap cells %d, outlet cap cells %d; voxelised in %.1fs" % (shp, np.prod(shp) / 1e6, lumen.sum(), 100 * lumen.mean(), cap_in.sum(), cap_out.sum(), time.time() - t0))
sgn = np.sign((ctr - centers[2]) @ normals[2]); flow_dir = sgn * normals[2]; Rin = radii[2]
cfg = LBMConfig(stencil=LBStencil(Stencil.D3Q19), method=meth, relaxation_rate=omega, compressible=(meth == Method.CUMULANT))
kc = ps.CreateKernelConfig(target=ps.Target.CurrentCPU); kc.cpu.openmp.enable = bool(int(sys.argv[3])) if len(sys.argv) > 3 else True; kc.cpu.vectorize.enable = True; kc.cpu.vectorize.assume_inner_stride_one = True
ramp = {"f": 0.0}
def inflow(boundary_data, **_):                                # Poiseuille profile on the inlet cap, scaled by the start-up ramp (lattice units); positions are cell-centre coordinates in cell units
    P = np.stack([org[k] + boundary_data.boundary_cell_positions(k) * dx for k in range(3)], -1) - centers[2]
    r = np.sqrt(np.maximum((P ** 2).sum(-1) - (P @ normals[2]) ** 2, 0)); prof = np.clip(1 - (r / Rin) ** 2, 0, None)
    for k in range(3): boundary_data["vel_%d" % k] = 2.25 * U0 * ramp["f"] * prof * flow_dir[k]
t0 = time.time(); step = LatticeBoltzmannStep(domain_size=shp, lbm_config=cfg, periodicity=False, config=kc); bh = step.boundary_handling
def mask_of(arr): return lambda x, y, z: arr[np.clip(np.floor(x).astype(int), 0, shp[0] - 1), np.clip(np.floor(y).astype(int), 0, shp[1] - 1), np.clip(np.floor(z).astype(int), 0, shp[2] - 1)]
bh.set_boundary(NoSlip(), mask_callback=mask_of(~lumen & ~cap_in & ~cap_out)); bh.set_boundary(UBB(inflow, dim=3), mask_callback=mask_of(cap_in)); bh.set_boundary(FixedDensity(1.0), mask_callback=mask_of(cap_out))
print("lbmpy setup (code generation + boundary kernels) %.1fs, omega %.4f, nu_lat %.3e" % (time.time() - t0, omega, nu_lat))
step.run(1); tstart = int(0.4 * steps); done = 0; upd = 30; t_ramp = 0.0; t_steady = 0.0; n_ramp = 0; n_steady = 0
def stats(tag):
    rho = step.density_slice(ps.make_slice[:, :, :]); vel = step.velocity_slice(ps.make_slice[:, :, :]); fl = lumen[1:-1, 1:-1, 1:-1] if rho.shape != lumen.shape else lumen
    sp = np.sqrt((vel ** 2).sum(-1)); print("STATS %s (lattice units): avgRho %.5f | avgEnergy %.3e | max |u| (CFL) %.4f | physical max speed %.3f m/s" % (tag, rho[fl].mean(), (0.5 * rho[fl] * sp[fl] ** 2).mean(), sp[fl].max(), sp[fl].max() * dx / dt), flush=True)
while done < steps:
    n = min(upd, steps - done); x = min(1.0, done / max(1, tstart)); ramp["f"] = (x ** 3 * (6 * x ** 2 - 15 * x + 10)) if done <= tstart else 1.0; t0 = time.time()
    if done % upd == 0 and done <= tstart: bh.trigger_reinitialization_of_boundary_data()
    step.run(n); dtt = time.time() - t0; done += n
    if done <= tstart: t_ramp += dtt; n_ramp += n
    else: t_steady += dtt; n_steady += n
    if done == int(0.8 * steps) // upd * upd: stats("at physT=0.4 (step %d)" % done)
dt_run = t_ramp + t_steady; name = sys.argv[2] if len(sys.argv) > 2 else "cumulant"
print("RESULT lbmpy %s: %d steps in %.1f s = %.1f steps/s overall | ramp phase (inflow re-set every %d steps) %.1f steps/s | steady phase %.1f steps/s = %.1f MLUPS over all %.2fM cells, %.2f MLUPS over the %d fluid cells" % (name, steps, dt_run, steps / dt_run, upd, n_ramp / max(t_ramp, 1e-9), n_steady / max(t_steady, 1e-9), n_steady * np.prod(shp) / max(t_steady, 1e-9) / 1e6, np.prod(shp) / 1e6, n_steady * lumen.sum() / max(t_steady, 1e-9) / 1e6, lumen.sum()))
stats("final (step %d)" % steps)
