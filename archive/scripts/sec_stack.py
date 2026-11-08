"""Stack section through the two top screw lines: clamp | fan | shroud (or stock mount), fan at file pose + w mm along the screws. usage: sec_stack.py out.png <design-with-mount: bbdual_owner_s2|stock_owner_s2> w1,w2,..."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "sim")); os.chdir(os.path.join(HERE, ".."))
import numpy as np, trimesh
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from designs import DESIGNS, load_parts
D = DESIGNS[sys.argv[2]]; P = load_parts(dict(D, fan_shift=[0, 0, 0], fan_model="owner")); R0 = np.array(D["fan_R"], float); t0 = np.array(D["fan_t"], float); ax = R0[:, 2]; X, Y = R0[:, 0], R0[:, 1]
mount = [m for n, m in P["body"] if "Fan_Mount" in n or "shroud" in n][0]; clamp = trimesh.load("data/hybrid_v2/06_Hybrid_v1_1_0_Bearing_Trap_Rear_v1.stl")
if "Fan_Mount" in [n for n, m in P["body"]][0] or True: pass
ws = [float(v) for v in sys.argv[3].split(",")]; fig, axs = plt.subplots(1, len(ws), figsize=(8 * len(ws), 8))
for a, w in zip(np.atleast_1d(axs), ws):
    fan = P["fan"].copy(); fan.apply_translation(w * ax)
    o = t0 + 17.0 * Y                      # plane through the top ears (fan-local y = 17.0 + the slot shift already in the design's mount shift)
    o = o + np.array(D.get("mount_shift", [0, 0, 0]))
    for m, c in ((clamp, "chocolate"), (mount, "tab:blue"), (fan, "k")):
        s = m.section(plane_origin=o, plane_normal=Y)
        if s is None: continue
        for e in s.discrete: q = e - t0; a.plot(q @ X, q @ ax, color=c, lw=1.1)
    for xx in (-17.0, 17.7): a.plot([xx, xx], [-12, 32], "r--", lw=.8)
    a.axhline(7.0, color="orange", lw=.6, ls=":"); a.text(-31, 7.4, "clamp ledge w=7.0", fontsize=8, color="darkorange"); a.set_xlim(-34, 34); a.set_ylim(-12, 34); a.set_aspect("equal"); a.grid(alpha=.3)
    a.set_title("fan at file pose %+.1f mm along the screws (clamp brown, fan black, %s blue)" % (w, "shroud" if "bbdual" in sys.argv[2] else "stock mount"), fontsize=9)
plt.tight_layout(); plt.savefig(sys.argv[1], dpi=50)
