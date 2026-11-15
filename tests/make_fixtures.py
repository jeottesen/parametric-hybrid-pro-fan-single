"""Makes the committed test fixtures from a local stored run (the run itself is too big for git: grids of 40 MB). usage (lbm venv): python -I tests/make_fixtures.py
Source: duct/out/d/<fl05 id>/sim/cone12_t060 (v2_fs_t35_fl05, cone, 0.5 mm, 0.06 s, fan model 1, made 2026-11-09). Writes tests/fixtures/fl05_cone12_t060/:
  res.json res.metrics_v2.json res.metrics_v2_zmax22.json run.json fan_state.txt   the small result files (tests copy them into the run directory when it is missing: tests/helpers.stored_run)
  duct_window.npz                                                                    ux uy uz (float32, lattice units) and solid of the grid cut to the duct's bounding box plus 3 mm, with its origin and dx: the part of the field the duct-flow measure and the duct-in-grid guard read
The double precision GPU baseline (tests/fixtures/fl05_cone12_f2_gpu_t060: res.json, res.metrics_v2.json, run.json, fan_state.txt, from `python3 -I duct/pipeline.py run v2_fs_t35_fl05 --platform gpu --phys-t 0.06`, run on 2026-11-15) was copied by hand from its run directory.
Regenerating needs the stored run (SCENARIO=cone PHYS_T=0.06 FAN_MODEL=1 duct/quick_v2.sh v2_fs_t35_fl05) or the fixtures already in git."""

import json
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "duct"))
import numpy as np
from geom import paths as PA

D = PA.design_dir("v2_fs_t35_fl05", create=False)
R = D + "/sim/cone12_t060"
O = os.path.join(HERE, "fixtures", "fl05_cone12_t060")
os.makedirs(O, exist_ok=True)
for f in ("res.json", "res.metrics_v2.json", "res.metrics_v2_zmax22.json", "run.json"):
    shutil.copy(os.path.join(R, f), os.path.join(O, f))
shutil.copy(R + "/solver/fan_state.txt", O + "/fan_state.txt")
M = json.load(open(R + "/res.json"))
Z = np.load(R + "/res_res.npz")
org = np.array(M["origin"])
dx = M["dx"]
z = np.load(D + "/duct_mesh.npz")
V = z["v"].astype(float)
lo = np.maximum(0, np.floor((V.min(0) - 3.0 - org) / dx).astype(int))
hi = np.minimum(Z["solid"].shape, np.ceil((V.max(0) + 3.0 - org) / dx).astype(int))
sl = tuple(slice(a, b) for a, b in zip(lo, hi))
np.savez_compressed(
    O + "/duct_window.npz",
    ux=Z["ux"][sl].astype(np.float32),
    uy=Z["uy"][sl].astype(np.float32),
    uz=Z["uz"][sl].astype(np.float32),
    solid=Z["solid"][sl],
    origin=org + lo * dx,
    dx=np.float64(dx),
)
print("wrote", O, {f: os.path.getsize(os.path.join(O, f)) for f in sorted(os.listdir(O))})
