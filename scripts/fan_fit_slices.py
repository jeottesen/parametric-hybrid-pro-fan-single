"""Mount pocket vs fan in the FAN's own frame (x,y across the 40 mm face, z = thickness 0..20), seated and as in the file. usage: fan_fit_slices.py out.png"""
import sys, numpy as np, trimesh
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = np.array([[-1, 0, 0], [0, 0.42262, 0.90631], [0, 0.90631, -0.42262]]); t0 = np.array([302.1119, -232.68016, 499.60655]); SEAT = np.array([-0.23, 3.9, -2.3])
fan = trimesh.load("data/hybrid_v2/09_4020fan_v1.stl"); mt = trimesh.load("data/hybrid_v2/08_Hybrid_v1_1_0_Fan_Mount_v1.stl")
fig, axs = plt.subplots(2, 6, figsize=(24, 8.5)); zs = [-3, 1, 6, 12, 19, 23]
for row, (lab, t) in enumerate((("as in file", t0), ("seated", t0 + SEAT))):
    f = fan.copy(); f.vertices = (f.vertices - t0) @ R; m = mt.copy(); m.vertices = (m.vertices - t) @ R     # fan stays in its local frame; the mount is expressed relative to the (moved) fan
    for ax, z in zip(axs[row], zs):
        for mesh, col in ((m, "tab:blue"), (f, "k")):
            s = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
            if s is not None:
                for e in s.discrete: ax.plot(e[:, 0], e[:, 1], color=col, lw=.9)
        ax.set_xlim(-32, 32); ax.set_ylim(-32, 32); ax.set_aspect("equal"); ax.grid(alpha=.3); ax.set_title(f"{lab}: z={z} (fan thickness 0..20)", fontsize=9)
plt.tight_layout(); plt.savefig(sys.argv[1], dpi=50)
# mount pocket extent along the fan axis, seated
t = t0 + SEAT; m = mt.copy(); m.vertices = (m.vertices - t) @ R
print("mount extent in fan frame (seated): x %.1f..%.1f  y %.1f..%.1f  z %.1f..%.1f" % tuple(m.bounds.T.flatten()))
