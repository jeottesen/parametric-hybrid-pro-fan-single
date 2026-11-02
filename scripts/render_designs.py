"""Shaded 6-view renders of each simulated design (head parts, V6 copies, bed square under the nozzle). usage: render_designs.py  -> runs/render_<design>.png"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "sim")); os.chdir(os.path.join(HERE, ".."))
import numpy as np, trimesh
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from matplotlib.colors import to_rgb
from designs import DESIGNS, load_parts, inlet_rect
COL = {"Fan_Mount": "tab:blue", "Fan_Bracket": "tab:blue", "Carriage": "darkorange", "Bearing_Trap": "peru", "Ir_Mount": "tab:green"}
V = [("iso front", 25, -60), ("iso rear", 25, 120), ("front (-Y)", 0, -90), ("side", 0, 0), ("top", 90, -90), ("underside", -60, -60)]
L = np.array([.4, -.5, .8]); L /= np.linalg.norm(L)
for name, D in DESIGNS.items():
    P = load_parts(D); items = [(m, next((c for k, c in COL.items() if k in n), "gray")) for n, m in P["body"]] + [(P["fan"], "dimgray")]
    for s in D["v6_shift"]: items += [(m.copy().apply_translation([s, 0, 0]), "silver") for m in P["v6"]]
    tip = min(m.bounds[0, 2] for m in P["v6"]); allb = np.vstack([m.bounds for m, _ in items]); c0 = (allb.min(0) + allb.max(0)) / 2; r = (allb.max(0) - allb.min(0)).max() / 2
    nz = [m for m in P["v6"] if m.bounds[0, 2] == tip][0]; nx, ny = nz.bounds[:, 0].mean(), nz.bounds[:, 1].mean()
    quad, n0 = inlet_rect(P["fan"], D); ctr = quad.mean(0)
    fig = plt.figure(figsize=(16, 10.5)); fig.suptitle(f"{name}: {D['note']}\nbed plane (light) 0.3 mm under the nozzle tip; red = air inlet layer under the fan outlet (the only added block) and its flow direction", fontsize=11)
    for k, (t, el, az) in enumerate(V):
        ax = fig.add_subplot(2, 3, k + 1, projection="3d"); ax.set_axis_off(); ax.set_title(t, fontsize=9)
        bx = np.array([[c0[0] - r, c0[1] - r], [c0[0] + r, c0[1] - r], [c0[0] + r, c0[1] + r], [c0[0] - r, c0[1] + r]])
        ax.add_collection3d(Poly3DCollection([[(x, y, tip - .3) for x, y in bx]], facecolors=(.85, .9, 1, .25), edgecolor="lightgray"))
        for m, c in items:
            tri = m.vertices[m.faces]; sh = .4 + .6 * np.abs(m.face_normals @ L)
            ax.add_collection3d(Poly3DCollection(tri, facecolors=np.array(to_rgb(c))[None] * sh[:, None], edgecolor="none"))
        ax.add_collection3d(Poly3DCollection([quad], facecolors=(1, 0, 0, 1), edgecolor="red")); ax.quiver(*ctr, *(n0 * 14), color="red", linewidth=2)
        ax.set_xlim(c0[0] - r, c0[0] + r); ax.set_ylim(c0[1] - r, c0[1] + r); ax.set_zlim(c0[2] - r, c0[2] + r); ax.set_box_aspect((1, 1, 1)); ax.view_init(el, az)
    plt.tight_layout(); plt.savefig(f"runs/render_{name}.png", dpi=60); plt.close(fig); print(name)
