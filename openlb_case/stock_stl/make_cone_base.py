"""Base files for the cone scenario (scenario B, see build_fluid_stl.py): runs/<design>_cone<drop>_0.5.{json,npz} = the flat-bed base padded downwards by `drop` mm, so postprocess.py can map the OpenLB dump onto the taller grid.
Adds the scenario description to the json (used by sim/post_v2.py). usage: python -I make_cone_base.py [design=stock_owner7_s0] [drop=12] [slope=45] [top_r=2.5] [tag=cone<drop>]   (tag names the files, e.g. spire12 for a thin 75 deg spire)"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
os.chdir(ROOT)
sys.path.insert(0, os.path.join(ROOT, "duct"))
import numpy as np
from geom import paths as PA

design = sys.argv[1] if len(sys.argv) > 1 else "stock_owner7_s0"
drop = float(sys.argv[2]) if len(sys.argv) > 2 else 12.0
slope = float(sys.argv[3]) if len(sys.argv) > 3 else 45.0
r0 = float(sys.argv[4]) if len(sys.argv) > 4 else 2.5
tag = sys.argv[5] if len(sys.argv) > 5 else "cone%d" % round(drop)
DXT = os.environ.get("DX", "0.5")
src = "%s/%s_%s_g0.3" % (PA.BASE_DIR, design, DXT)
dst = "%s/%s_%s_%s" % (PA.BASE_DIR, design, tag, DXT)
M = json.load(open(src + ".json"))
G = np.load(src + ".npz")
k = int(round(drop / M["dx"]))
pad = lambda a: np.concatenate([np.zeros(a.shape[:2] + (k,), a.dtype), a], axis=2)
out = {n: G[n] for n in G.files}
out["solid"] = pad(G["solid"])
out["inlet"] = pad(G["inlet"])
out["origin"] = np.array(G["origin"], float) - [0, 0, drop]
np.savez_compressed(dst + ".npz", **out)
M["origin"] = [M["origin"][0], M["origin"][1], M["origin"][2] - drop]
M["shape"] = [M["shape"][0], M["shape"][1], M["shape"][2] + k]
M["bed_z_flat"] = M["bed_z"]
M["bed_z"] = M["bed_z"] - drop
M["scenario"] = {"name": "cone", "bed_drop_mm": drop, "slope_deg": slope, "top_r_mm": r0, "top_z": M["bed_z_flat"]}
M["note"] += " | scenario B: bed lowered %g mm, cone slope %g deg, top r %g mm" % (drop, slope, r0)
json.dump(M, open(dst + ".json", "w"), indent=1)
print("wrote", dst + ".json/.npz", "shape", M["shape"], "origin z %.2f" % M["origin"][2])
