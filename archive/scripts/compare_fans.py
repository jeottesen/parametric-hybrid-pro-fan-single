"""Compare the file's solid 4020fan with the owner's hollow blower (data/blower/owner_blower.stl, same local frame) against the Hybrid fan mount, in three poses
(file position, seated on the ear holes, snug = outlet flush on the channel rims). usage: compare_fans.py outprefix"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "sim")); os.chdir(os.path.join(HERE, ".."))
import numpy as np, trimesh
from scipy import ndimage
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from designs import DESIGNS, fan_frame
mount = trimesh.load("data/hybrid_v2/08_Hybrid_v1_1_0_Fan_Mount_v1.stl"); filef = trimesh.load("data/hybrid_v2/09_4020fan_v1.stl"); own = trimesh.load("data/blower/owner_blower.stl")
R0, t0 = fan_frame(DESIGNS["hybrid_1v6_right"]); filef_local = filef.copy(); filef_local.vertices = (filef.vertices - t0) @ R0
poses = {"file position": "hybrid_1v6_right", "seated on ear holes": "hybrid_1v6_right_seat", "snug (outlet on channel rims)": "hybrid_1v6_right_snug"}
def placed(local, D): R, t = fan_frame(D); m = local.copy(); m.vertices = m.vertices @ R.T + t; return m
DX = .4; lo = mount.bounds[0] - 2; hi = mount.bounds[1] + 2; shp = np.ceil((hi - lo) / DX).astype(int)
def vox(m, fill):
    p, _ = trimesh.sample.sample_surface(m, int(m.area / (DX * .4) ** 2) + 1000, seed=1); i = np.floor((p - lo) / DX).astype(int); ok = ((i >= 0) & (i < shp)).all(1); g = np.zeros(shp, bool); g[tuple(i[ok].T)] = True
    return ndimage.binary_fill_holes(g) if fill else g
M = vox(mount, True)
print("material volume: file fan (solid block) %.0f mm3, owner blower %.0f mm3 (two parts: housing + impeller)" % (abs(filef.volume), abs(own.volume)))
fig, axs = plt.subplots(3, 3, figsize=(21, 18))
for r, (lab, key) in enumerate(poses.items()):
    D = DESIGNS[key]; F = placed(filef_local, D); O = placed(own, D)
    cf = (vox(F, True) & M).sum() * DX ** 3; co = (vox(O, False) & M).sum() * DX ** 3
    print("%-32s clip with the mount: file fan %4.0f mm3 | owner blower walls %4.0f mm3" % (lab, cf, co))
    for c, x in enumerate((298.0, 307.0, 316.0)):
        ax = axs[r, c]
        for m, col, lw, ls in ((mount, "tab:blue", 1.2, "-"), (F, "k", 1.0, "--"), (O, "tab:green", 1.2, "-")):
            s = m.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0])
            if s is not None:
                for e in s.discrete: ax.plot(e[:, 1], e[:, 2], color=col, lw=lw, ls=ls)
        ax.set_xlim(-250, -200); ax.set_ylim(455, 515); ax.set_aspect("equal"); ax.grid(alpha=.3); ax.set_title(f"{lab}, x = {x}: mount blue, file fan black dashed, owner blower green", fontsize=9)
plt.tight_layout(); plt.savefig(sys.argv[1] + "_sections.png", dpi=50)
