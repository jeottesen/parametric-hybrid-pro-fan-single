"""Close-up sections of the seated fan outlet over the mount tray, with the simulated inlet (red) and its flow direction. usage: outlet_closeup.py <design> out.png"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "sim")); os.chdir(os.path.join(HERE, ".."))
import numpy as np, trimesh
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from designs import DESIGNS, load_parts, inlet_quad
D = DESIGNS[sys.argv[1]]; P = load_parts(D); mount = [m for n, m in P["body"] if "Fan_Mount" in n or "shroud" in n][0]; fan = P["fan"]; q, n0, _ = inlet_quad(D)
fig, axs = plt.subplots(1, 4, figsize=(24, 7))
for ax, x in zip(axs, tuple(float(v) for v in sys.argv[3].split(",")) if len(sys.argv) > 3 else (289.0, 298.0, 307.0, 316.0)):
    for m, c, lw in ((mount, "tab:blue", 1.1), (fan, "k", 1.0)):
        s = m.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0])
        if s is not None:
            for e in s.discrete: ax.plot(e[:, 1], e[:, 2], color=c, lw=lw)
    y0, z0 = q[:, 1].mean(), q[:, 2].mean(); ya, za = q[:2, 1].mean(), q[:2, 2].mean(); yb, zb = q[2:, 1].mean(), q[2:, 2].mean()   # the rectangle seen edge-on: a line in the Y-Z plane
    ax.plot([ya, yb], [za, zb], color="red", lw=4, label="simulated inlet"); ax.annotate("", xy=(y0 + n0[1] * 14, z0 + n0[2] * 14), xytext=(y0, z0), arrowprops=dict(arrowstyle="->", color="red", lw=2))
    ax.set_xlim(-262, -195); ax.set_ylim(455, 500); ax.set_aspect("equal"); ax.grid(alpha=.3); ax.set_title(f"x = {x} (fan black, mount blue)", fontsize=10); ax.set_xlabel("Y"); ax.set_ylabel("Z")
axs[0].legend(loc="upper left"); plt.tight_layout(); plt.savefig(sys.argv[2], dpi=55)
