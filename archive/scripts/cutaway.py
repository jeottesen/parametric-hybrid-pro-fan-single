"""Cutaway (filled sections) through the Hybrid head at several X planes, fan seated on the mount holes, file position of the fan dashed.
usage: cutaway.py out.png"""
import sys, numpy as np, trimesh
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
D = "data/hybrid_v2/"; SEAT = np.array([-0.23, 3.9, -2.3])
P = [("carriage", "04_Hybrid_v1_1_0_X_Carriage_v1", "darkorange"), ("trap front", "05_Hybrid_v1_1_0_Bearing_Trap_Front_v1", "peru"), ("trap rear", "06_Hybrid_v1_1_0_Bearing_Trap_Rear_v1", "peru"),
     ("IR mount", "07_Hybrid_v1_1_0_Ir_Mount_v1", "tab:green"), ("fan mount", "08_Hybrid_v1_1_0_Fan_Mount_v1", "tab:blue"), ("V6 break", "00_E3D_V6_Hotend_v1_Heat_Break_E3D_V6_Heat_Break_v3", "silver"),
     ("V6 block", "01_E3D_V6_Hotend_v1_Heater_Block_E3D_V6_Heater_Block_v5", "silver"), ("V6 sink", "02_E3D_V6_Hotend_v1_HeatSink_E3D_V6_HeatSink_v4", "silver"), ("nozzle", "03_E3D_V6_Hotend_v1_Nozzle_E3D_V6_Nozzle_v5_Component1", "gold")]
M = {n: (trimesh.load(D + f + ".stl"), c) for n, f, c in P}; fan = trimesh.load(D + "09_4020fan_v1.stl"); fan_s = fan.copy(); fan_s.apply_translation(SEAT)
def draw(ax, mesh, x, color, fill=True, ls="-", lw=.6, alpha=1):
    s = mesh.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0])
    if s is None: return
    p2, T = s.to_2D(to_2D=np.array([[0, 1, 0, 0], [0, 0, 1, 0], [1, 0, 0, 0], [0, 0, 0, 1]], float))   # 2D coords = (y, z)
    if fill:
        try:
            for poly in p2.polygons_full:
                ax.add_patch(Polygon(np.array(poly.exterior.coords), closed=True, fc=color, ec="k", lw=lw, alpha=alpha))
                for h in poly.interiors: ax.add_patch(Polygon(np.array(h.coords), closed=True, fc="white", ec="k", lw=lw))
            return
        except Exception: pass
    for e in p2.discrete: ax.plot(e[:, 0], e[:, 1], color="k" if color is None else color, lw=lw, ls=ls)
xs = [(288.0, "left channel (x 288)"), (302.0, "fan centre (x 302)"), (321.0, "right channel (x 321)"), (325.9, "right nozzle axis (x 325.9)")]
fig, axs = plt.subplots(1, 4, figsize=(22, 8.5))
for ax, (x, lab) in zip(axs, xs):
    ax.axhline(458.15, color="lightblue", lw=3); ax.text(-300, 456.8, "bed (0.3 mm under tip)", fontsize=7, color="steelblue")
    for n, (m, c) in M.items(): draw(ax, m, x, c)
    draw(ax, fan_s, x, "dimgray", alpha=.9); draw(ax, fan, x, None, fill=False, ls="--", lw=.8)
    ax.set_xlim(-305, -190); ax.set_ylim(455, 525); ax.set_aspect("equal"); ax.set_title(lab + "\nfan seated (grey), file position dashed", fontsize=10); ax.grid(alpha=.3); ax.set_xlabel("Y (mm)"); ax.set_ylabel("Z (mm)")
plt.tight_layout(); plt.savefig(sys.argv[1], dpi=55)
