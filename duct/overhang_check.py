"""Print-frame overhang check (no slicing, seconds per design).
usage (lbm venv): python -I duct/overhang_check.py <name> [--print STL] [--air STL] [--up x,y,z] [--angles 30,45] [--json OUT]
Rotates the one-piece print STL (duct/out/<name>_print.stl) into the print frame exactly as orca/slice.py does (default --up = ring plate flat, "- ear axis"),
takes every triangle whose normal points down, and sums the area whose slope from horizontal is shallower than each threshold (Orca's support_threshold_angle
convention: slope angle from the horizontal below which support is generated; larger threshold = stricter). Triangles resting on the bed (z < 0.05 mm) are not overhangs.
Each overhang triangle is classed PASSAGE (lies on the air solid duct/out/<name>_parts/air.stl, so support there could not be removed) or OUTSIDE.
The pass/fail rule of designs/split_duct_v0/DESIGN.md R5.2: passage area at 45 deg must be 0 (hard), outside area is the objective (minimise)."""

import argparse
import json
import os
import sys

import numpy as np
import trimesh
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, HERE)
from geom import paths as _PA

ap = argparse.ArgumentParser()
ap.add_argument("name")
ap.add_argument("--print", dest="stl")
ap.add_argument("--air")
ap.add_argument("--up", default=None)
ap.add_argument("--angles", default="30,45")
ap.add_argument("--json")
ap.add_argument("--tol", type=float, default=0.3, help="mm: max distance to the air surface for a PASSAGE face")
a = ap.parse_args()
stl = a.stl or os.path.join(_PA.OUT, "%s_print.stl" % a.name)
airf = a.air or os.path.join(_PA.OUT, "%s_parts/air.stl" % a.name)
if a.up:
    up = np.array([float(v) for v in a.up.split(",")])
else:
    up = -np.array(json.load(open(os.path.join(ROOT, "data/alt/split/cut.json")))["R"])[
        :, 2
    ]  # "- ear axis" = ring plate flat (best orientation)
up /= np.linalg.norm(up)
z = up
x = np.cross(z, [0.3, 0.5, 0.8])
x /= np.linalg.norm(x)
y = np.cross(z, x)
Rm = np.stack([x, y, z])  # same frame as orca/slice.py


def load(f):
    m = trimesh.load(f)
    m.merge_vertices()
    m.vertices = m.vertices @ Rm.T
    return m


m = load(stl)
air = None if airf == "none" else load(airf)
zmin = m.vertices[:, 2].min()
n, ar, cen = m.face_normals, m.area_faces, m.triangles_center
slope = np.degrees(np.arccos(np.clip(-n[:, 2], -1, 1)))  # 0 = horizontal ceiling, 90 = vertical wall
down = n[:, 2] < 0
on_bed = cen[:, 2] - zmin < 0.05
# passage test: dense samples of the air surface, nearest-sample distance (plus the face being almost parallel to the sample's face is implied by the tolerance)
np.random.seed(0)
pts, fid = (
    trimesh.sample.sample_surface(air, int(air.area / 0.03) if air is not None else 0, seed=0)
    if air is not None
    else (np.full((1, 3), 1e6), None)
)
d, _ = cKDTree(pts).query(cen, k=1)
passage = d < a.tol
res = dict(
    name=a.name,
    print_stl=os.path.relpath(stl, ROOT),
    up=[round(float(v), 5) for v in up],
    part_area_mm2=round(float(ar.sum()), 1),
    overhang={},
)
for ang in [float(s) for s in a.angles.split(",")]:
    ov = down & ~on_bed & (slope < ang)
    res["overhang"][str(int(ang))] = dict(
        passage_mm2=round(float(ar[ov & passage].sum()), 2),
        outside_mm2=round(float(ar[ov & ~passage].sum()), 2),
        passage_tris=int((ov & passage).sum()),
        outside_tris=int((ov & ~passage).sum()),
    )
# where is the outside overhang: height range in the print frame, for orientation advice
ov45 = down & ~on_bed & (slope < 45) & ~passage
if ov45.any():
    res["outside45_zrange_mm"] = [
        round(float(cen[ov45, 2].min() - zmin), 1),
        round(float(cen[ov45, 2].max() - zmin), 1),
    ]
if a.json:
    json.dump(res, open(a.json, "w"), indent=1)
print(json.dumps(res))
if os.environ.get("STAGE_DIR"):
    sys.path.insert(0, os.path.join(ROOT, "duct"))
    _PA.write_stage(
        os.environ["STAGE_DIR"],
        "overhang",
        "ok",
        **{"passage%s_mm2" % k: v["passage_mm2"] for k, v in res["overhang"].items()},
        **{"outside%s_mm2" % k: v["outside_mm2"] for k, v in res["overhang"].items()},
    )
print(
    "%-4s up=(%s) | " % (a.name, ",".join("%.2f" % v for v in up))
    + " | ".join(
        "%s deg: passage %.1f, outside %.1f mm2" % (k, v["passage_mm2"], v["outside_mm2"])
        for k, v in res["overhang"].items()
    )
)
