"""Turn the OpenLB VTK dumps (time average of the last quarter) into the same *_res.npz layout as the numba solver, so sim/post.py gives identical metrics (sector speeds, probe box, plenum pressure).
usage: postprocess.py <run dir with tmp/vtkData> <numba base, e.g. runs/stock_owner7_s0_0.5_g0.3> <new base, e.g. runs/openlb_stock_owner7_s0>"""

import glob
import json
import os
import shutil
import sys

import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy

run, nb, out = sys.argv[1:4]
G = np.load(nb + ".npz")
M = json.load(open(nb + ".json"))
solid = G["solid"]
nx, ny, nz = solid.shape
files = sorted(glob.glob(run + "/tmp/vtkData/data/stock_iT*iC*.vti"))  # noqa: S108 - tmp/ inside the run directory
print(len(files), "dumps to average")
U = np.zeros((nx, ny, nz, 3))
P = np.zeros((nx, ny, nz))
n = 0
for f in files:
    r = vtk.vtkXMLImageDataReader()
    r.SetFileName(f)
    r.Update()
    d = r.GetOutput()
    ext = d.GetExtent()
    dims = d.GetDimensions()
    pd = d.GetPointData()
    u = vtk_to_numpy(pd.GetArray("physVelocity")).reshape(dims[2], dims[1], dims[0], 3).transpose(2, 1, 0, 3)
    p = vtk_to_numpy(pd.GetArray("physPressure")).reshape(dims[2], dims[1], dims[0]).transpose(2, 1, 0)
    sl = tuple(slice(0 - e0, 0 - e0 + s) for e0, s in zip((ext[0], ext[2], ext[4]), (nx, ny, nz)))
    U += u[sl]
    P += p[sl]
    n += 1
U /= n
P /= n
S = 75.0
if os.environ.get("SOLID_FROM_VTK"):
    solid = (
        np.abs(U).sum(-1) == 0.0
    )  # geometry differs from the numba run (parametric duct): solid = exactly zero velocity in the OpenLB average                                       # post.py works in lattice units of 75 m/s per unit
ux, uy, uz = (U[..., k] / S for k in range(3))
rho = 1.0 + P / 2250.0  # same Pa <-> density scale post.py uses for the plenum estimate (p = (rho-1) x 2250)
shutil.copy(nb + ".json", out + ".json")
shutil.copy(nb + ".npz", out + ".npz")
np.savez_compressed(
    out + "_res.npz",
    ux=ux.astype(np.float32),
    uy=uy.astype(np.float32),
    uz=uz.astype(np.float32),
    rho=rho.astype(np.float32),
    solid=solid,
    dx=float(G["dx"]),
    origin=G["origin"],
    uin=0.0,
)
print(
    "wrote",
    out + "_res.npz",
    "| max speed %.2f m/s, mean fluid speed %.3f m/s"
    % (np.sqrt((U**2).sum(-1))[~solid].max(), np.sqrt((U**2).sum(-1))[~solid].mean()),
)
