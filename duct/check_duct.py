"""Fit check of a parametric duct STL against the fixed assembly: overlap volume with the V6 parts, the base, the fan housing and the bed; also compares to the original BB Dual duct.
usage: python -I duct/check_duct.py duct/out/<name>.stl"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "sim"))
os.chdir(ROOT)
import manifold3d as m3
import numpy as np
import trimesh

from designs import DESIGNS, load_parts


def man(m):
    m = m.copy()
    m.merge_vertices()
    trimesh.repair.fix_normals(m)
    return m3.Manifold(
        m3.Mesh(vert_properties=np.asarray(m.vertices, np.float32), tri_verts=np.asarray(m.faces, np.uint32))
    )


d = trimesh.load(sys.argv[1])
D = DESIGNS[os.environ.get("DESIGN", "bbdual_owner7_s0")]
P = load_parts(D)
sh = D.get("mount_shift")
if sh:
    d = d.copy()
    d.apply_translation(
        sh
    )  # the duct is fused to the mount: it moves with the slot travel (hot end, nozzle and bed stay)
md = man(d)
print("duct volume %.0f mm3 (watertight %s)" % (abs(d.volume), d.is_watertight))
o = trimesh.load("data/alt/split/duct_bbdual_original.stl")
print("original BB Dual duct volume %.0f mm3" % abs(o.volume))
base = trimesh.load(os.environ.get("BASE", "data/alt/split/base_bbdual.stl"))
if sh:
    base = base.copy()
    base.apply_translation(sh)
items = (
    [("v6_%d" % i, m) for i, m in enumerate(P["v6"])]
    + [("base", base)]
    + [(n, m) for n, m in P["body"] if "shroud" not in n.lower()]
    + ([("fan_housing", P["fan"])] if P.get("fan") is not None else [])
    + [("hot_end_fan_%d" % i, m) for i, m in enumerate(P.get("hot_end_fan", []))]
)  # the blower was named in the docstring but not in this list: a duct pushed 1.3 mm into its spout passed (external review 2026-11-10)
sys.path.insert(0, HERE)
from geom import limits as LIM

CLASH_MM3, CLEAR_MM, LOW_MM = (
    LIM.CLASH_MAX_MM3,
    LIM.CLEAR_MIN_MM,
    LIM.TIP_MIN_MM,
)  # limits: overlap with any part but the base, clearance to the heater block, lowest point above the tip (duct/geom/limits.py)
OVL = {}
for n, m in items:
    try:
        v = (md ^ man(m)).volume()
    except Exception as e:
        v = float("nan")
        print("%-50s overlap could not be computed: %s" % (n[:50], e))
    OVL[n] = v
    print("%-50s overlap %.1f mm3" % (n[:50], v))
print("duct z min %.2f (tip 458.45, bed 458.15)" % d.bounds[0][2])

# clearance to the hot parts (hard limit: never closer than 3 mm to the heater block; the BigBox Pro stock bracket is 0.9 mm, the stock Hybrid duct 4.5 mm)
from scipy.spatial import cKDTree

hb = [m for m in P["v6"] if 3000 < abs(m.volume) < 3300]
hb = hb[0] if hb else P["v6"][0]
nz = min(P["v6"], key=lambda m: abs(m.volume))
S = lambda m, n: trimesh.sample.sample_surface(m, n, seed=0)[
    0
]  # seeded: the same design gives the same clearance every run (it varied by about 0.02 mm)
dp = S(d, 150000)
c_hb = cKDTree(S(hb, 60000)).query(dp)[0].min()
c_nz = cKDTree(S(nz, 20000)).query(dp)[0].min()
print(
    "clearance duct -> heater block %.1f mm, duct -> nozzle part %.1f mm (limit 3.0 to the heater block; Pro stock 0.9, Hybrid stock 4.5) %s"
    % (c_hb, c_nz, "OK" if c_hb >= CLEAR_MM else "TOO CLOSE")
)

tipz = np.vstack([m.vertices for m in P["v6"]])[:, 2].min()
low = d.bounds[0][2] - tipz
print(
    "duct lowest point %.2f mm above the nozzle tip (must stay >= %.2f so it cannot hit a print) %s"
    % (low, LOW_MM, "OK" if low >= LOW_MM else "TOO LOW")
)

VIOLS = (
    ["CLASH:%s" % n for n, v in OVL.items() if n != "base" and v == v and v > CLASH_MM3]
    + ["CLASH_UNKNOWN:%s" % n for n, v in OVL.items() if v != v]
    + (["CLEARANCE"] if c_hb < CLEAR_MM else [])
    + (["LOW"] if low < LOW_MM else [])
)
print("fit: %s" % ("ok" if not VIOLS else "REJECT " + " ".join(VIOLS)))
if os.environ.get("FIT_JSON"):  # machine-readable result (full precision) so nothing has to regex the printed text
    import json as _j

    _j.dump(
        {
            "clearance_heater_block_mm": float(c_hb),
            "clearance_nozzle_mm": float(c_nz),
            "lowest_above_tip_mm": float(low),
            "limits": {"tip_min_mm": LOW_MM, "clearance_min_mm": CLEAR_MM, "clash_max_mm3": CLASH_MM3},
            "overlaps_mm3": {k: (None if v != v else float(v)) for k, v in OVL.items()},
            "violations": [v.replace(" ", "_") for v in VIOLS],
        },
        open(os.environ["FIT_JSON"], "w"),
        indent=1,
    )

if os.environ.get("STAGE_DIR"):
    sys.path.insert(0, os.path.join(ROOT, "duct"))
    from geom import paths as _PA

    _PA.write_stage(
        os.environ["STAGE_DIR"],
        "fit",
        "reject" if VIOLS else "ok",
        reason=",".join(VIOLS) or None,
        clearance_heater_block_mm=float(c_hb),
        clearance_nozzle_mm=float(c_nz),
        lowest_above_tip_mm=float(low),
    )
