"""Voxelise a cooling design over a simulated print bed for the LBM solver.
usage: python -I sim/build_scene.py <design> <dx mm> [bed gap under the nozzle tip, mm (default 0.3)]  ->  runs/<design>_<dx>_g<gap>.npz (+ .json)
Bodies are surface-sampled into a 0.4*dx-spaced point cloud (chunked), solid bodies are hole-filled per part (so the plenum is never filled by the bed),
the fan is a solid block, and a one-cell velocity-inlet layer is carved just under the fan's outlet face, flowing along the outlet direction.
Same volumetric flow for every design (Q = 3 m/s x 476 mm2 in the earlier runs)."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.chdir(os.path.dirname(HERE))
import memcap

sys.path.insert(0, os.path.join(os.path.dirname(HERE), "duct"))
from geom import paths as PA

memcap.apply()
import numpy as np
import trimesh
from scipy import ndimage

from designs import DESIGNS, OUT_FACE_Y, OUT_X, OUT_Z, fan_frame, load_parts

name, DX = sys.argv[1], float(sys.argv[2])
GAP = float(sys.argv[3]) if len(sys.argv) > 3 else 0.3
D = DESIGNS[name]
P = load_parts(D)
CH = memcap.chunk(200, hi=300_000)
noz_mesh = [m for m in P["v6"] if m.bounds[0, 2] == min(x.bounds[0, 2] for x in P["v6"])][
    0
]  # the nozzle: the lowest V6 solid
tip = float(noz_mesh.bounds[0, 2])
nx0 = float(noz_mesh.bounds[:, 0].mean())
ny0 = float(noz_mesh.bounds[:, 1].mean())
nozzles = [(nx0 + s, ny0) for s in D["v6_shift"]]
X0, X1 = D["x"]
Y0, Y1 = D["y"]
Z0 = tip - GAP - 2.0
Z1 = tip + 38.0
nx, ny, nz = [int(round((b - a) / DX)) for a, b in ((X0, X1), (Y0, Y1), (Z0, Z1))]
org = np.array([X0, Y0, Z0])
memcap.require(nx * ny * nz * (12 + 4 + 4), "voxel grid")
solid = np.zeros((nx, ny, nz), bool)


def surf(m, fill):
    g = np.zeros_like(solid)
    n = int(min(6_000_000, max(30_000, m.area / ((DX * 0.4) ** 2))))
    for c0 in range(0, n, CH):
        p, _ = trimesh.sample.sample_surface(m, min(CH, n - c0), seed=c0)
        i = np.floor((p - org) / DX).astype(int)
        ok = ((i >= 0) & (i < [nx, ny, nz])).all(1)
        i = i[ok]
        g[i[:, 0], i[:, 1], i[:, 2]] = True
    return ndimage.binary_fill_holes(g) if fill else g


body_cells = {}
for fn, m in P["body"]:
    g = surf(m, True)
    body_cells[fn] = int(g.sum())
    solid |= g
for s in D["v6_shift"]:
    for m in P["v6"] + P.get("hot_end_fan", []):
        solid |= surf(m.copy().apply_translation([s, 0, 0]), True)
fan = surf(P["fan"], P["fan_fill"])
solid |= fan
# ---- inlet: one-cell layer just under the fan's outlet face ----
R, tf = fan_frame(D)
n0 = R @ np.array([0.0, -1.0, 0.0])
area = (OUT_X[1] - OUT_X[0]) * (OUT_Z[1] - OUT_Z[0])
gx, gy, gz = np.meshgrid(*(org[k] + (np.arange(s) + 0.5) * DX for k, s in enumerate((nx, ny, nz))), indexing="ij")
loc = np.stack([gx - tf[0], gy - tf[1], gz - tf[2]], -1) @ R  # cell centres in the fan's own frame
inlet = (
    (loc[..., 1] < OUT_FACE_Y - 0.3)
    & (loc[..., 1] >= OUT_FACE_Y - 0.3 - DX)
    & (loc[..., 0] >= OUT_X[0])
    & (loc[..., 0] <= OUT_X[1])
    & (loc[..., 2] >= OUT_Z[0])
    & (loc[..., 2] <= OUT_Z[1])
)
del loc, gx, gy, gz

was_solid = int(solid[inlet].sum())
solid[inlet] = False
# ---- bed ----
kb = int(round((tip - GAP - Z0) / DX))
solid[:, :, :kb] = True
solid[:, :, -1] = True
Qlat = 0.04 * 476.0  # lattice flux of the earlier runs (3 m/s x 476 mm2 at 75 m/s per lattice unit)
uin = Qlat / area
uvec = (n0 * uin).tolist()
# ---- connectivity: can air get from the inlet to each nozzle's surroundings? ----
lab, nl = ndimage.label(~solid)
il = np.unique(lab[inlet])
il = il[il > 0]
reach = np.isin(lab, il)


def idx(x, y, z):
    return int((x - X0) // DX), int((y - Y0) // DX), int((z - Z0) // DX)


conn = []
for xx, yy in nozzles:
    ring = [(xx + 8 * np.cos(a), yy + 8 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 16, endpoint=False)]
    conn.append(int(sum(reach[idx(rx, ry, tip + 3)] for rx, ry in ring)))
open_in = float(reach[:, :, kb:].sum())
meta = dict(
    design=name,
    note=D["note"],
    dx=DX,
    gap=GAP,
    tip=tip,
    nozzles=nozzles,
    bed_z=tip - GAP,
    origin=org.tolist(),
    shape=[nx, ny, nz],
    fan_footprint_mm2=area,
    fan_dir=n0.tolist(),
    uin_lat=uin,
    inlet_cells=int(inlet.sum()),
    inlet_cells_that_were_solid=was_solid,
    ring_cells_reachable_of_16=conn,
    fluid_cells_reachable_from_inlet=open_in,
    solid_fraction=float(solid.mean()),
    body_cells=body_cells,
)
os.makedirs(PA.BASE_DIR, exist_ok=True)
out = f"{PA.BASE_DIR}/{name}_{sys.argv[2]}_g{sys.argv[3] if len(sys.argv) > 3 else 0.3}"
np.savez_compressed(out + ".npz", solid=solid, inlet=inlet, origin=org, dx=DX, uin=uin)
json.dump(meta, open(out + ".json", "w"), indent=1)
print(json.dumps({k: v for k, v in meta.items() if k != "body_cells"}, indent=1))
