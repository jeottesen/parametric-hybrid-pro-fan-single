"""Crop a base grid (runs/<design>_<DX>_g0.3 or the cone base runs/<design>_<tag>_<DX>) to a window, for the post-processing of a cropped simulation.
usage (lbm venv): python -I duct/crop_base.py <base prefix> "<x0,x1,y0,y1,z0,z1>" <out prefix>     (spec: see duct/geom/crop.py). Arrays with the grid shape are sliced, origin and shape in the json follow; everything else is copied."""

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from geom import crop as CR

src, spec, dst = sys.argv[1:4]
M = json.load(open(src + ".json"))
G = np.load(src + ".npz")
shape = tuple(M["shape"])
dx = float(M["dx"])
i0, i1 = CR.window(M["origin"], shape, dx, spec)
sl = tuple(slice(a, b) for a, b in zip(i0, i1))
out = {}
for k in G.files:
    a = G[k]
    out[k] = a[sl] if a.ndim >= 3 and tuple(a.shape[:3]) == shape else a
np.savez_compressed(dst + ".npz", **out)
M["origin"] = [float(M["origin"][j]) + int(i0[j]) * dx for j in range(3)]
M["shape"] = [int(i1[j] - i0[j]) for j in range(3)]
M["crop"] = {"spec": spec, "from": os.path.basename(src), "i0": i0.tolist(), "i1": i1.tolist()}
M["note"] = M.get("note", "") + " | cropped to the window %s (nozzle frame mm)" % spec
json.dump(M, open(dst + ".json", "w"), indent=1)
print(
    "cropped %s -> %s: shape %s -> %s, origin %s"
    % (os.path.basename(src), os.path.basename(dst), list(shape), M["shape"], [round(x, 2) for x in M["origin"]])
)
