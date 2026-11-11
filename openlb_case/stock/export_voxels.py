"""Write the voxel geometry of a finished numba-solver run for the OpenLB case: <out>/geom.bin (uint8, C order x,y,z: 0 fluid, 1 solid, 2 inlet) and <out>/geom.txt.
usage: python -I export_voxels.py <runs/design_dx_gap base> <outdir> ; the inlet speed is Q / area with the same imposed flow as the numba runs (1.428 L/s over the 27 x 18 mm outlet)."""

import json
import os
import sys

import numpy as np

base, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
G = np.load(base + ".npz")
M = json.load(open(base + ".json"))
solid = G["solid"]
inlet = G["inlet"]
dx = float(G["dx"])
org = np.array(G["origin"], float)
cls = np.zeros(solid.shape, np.uint8)
cls[solid] = 1
cls[inlet] = 2
cls.tofile(out + "/geom.bin")
n0 = np.array(M["fan_dir"], float)
area_mm2 = float(M["fan_footprint_mm2"])
Q = 1.428e-3
u = Q / (area_mm2 * 1e-6)  # m/s through the outlet
kb = int(round((M["bed_z"] - org[2]) / dx))
nz_, nxx, nyy = solid.shape[2], solid.shape[0], solid.shape[1]
open(out + "/geom.txt", "w").write(
    "%d %d %d\n%.9g\n%.9g %.9g %.9g\n%.9g %.9g %.9g\n%d\n"
    % (
        solid.shape[0],
        solid.shape[1],
        solid.shape[2],
        dx * 1e-3,
        org[0] * 1e-3,
        org[1] * 1e-3,
        org[2] * 1e-3,
        u * n0[0],
        u * n0[1],
        u * n0[2],
        kb,
    )
)
print(
    "grid",
    solid.shape,
    "dx %.3f mm, solid %.1f%%, inlet cells %d, inlet speed %.3f m/s along %s, bed layer index %d"
    % (dx, 100 * solid.mean(), inlet.sum(), u, n0.round(3).tolist(), kb),
)
