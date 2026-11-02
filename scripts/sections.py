"""Cross-sections of the cooling parts through the nozzle axis, to see ducts and the fan interface. usage: sections.py out.png"""
import sys, glob, numpy as np, trimesh
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
NOZ=(325.9,-258.7)
parts={"fan mount":"data/hybrid_v2/08_Hybrid_v1_1_0_Fan_Mount_v1.stl","4020fan":"data/hybrid_v2/09_4020fan_v1.stl","V6 block":"data/hybrid_v2/01_E3D_V6_Hotend_v1_Heater_Block_E3D_V6_Heater_Block_v5.stl","V6 sink":"data/hybrid_v2/02_E3D_V6_Hotend_v1_HeatSink_E3D_V6_HeatSink_v4.stl","nozzle":"data/hybrid_v2/03_E3D_V6_Hotend_v1_Nozzle_E3D_V6_Nozzle_v5_Component1.stl","carriage":"data/hybrid_v2/04_Hybrid_v1_1_0_X_Carriage_v1.stl"}
col={"fan mount":"tab:blue","4020fan":"k","V6 block":"gray","V6 sink":"gray","nozzle":"gray","carriage":"tab:orange"}
M={k:trimesh.load(v) for k,v in parts.items()}
fig,axs=plt.subplots(2,3,figsize=(15,10))
cuts=[("x",NOZ[0]-12),("x",NOZ[0]),("x",NOZ[0]+12),("y",NOZ[1]-12),("y",NOZ[1]),("y",NOZ[1]+12)]
for ax,(a,v) in zip(axs.flat,cuts):
    o=[0,0,0]; n=[0,0,0]
    if a=="x": n[0]=1; o[0]=v; ui,vi=1,2
    else: n[1]=1; o[1]=v; ui,vi=0,2
    for k,m in M.items():
        try: s=m.section(plane_origin=o,plane_normal=n)
        except Exception: s=None
        if s is None: continue
        for e in s.discrete: ax.plot(e[:,ui],e[:,vi],color=col[k],lw=.8)
    ax.set_aspect("equal"); ax.set_title(f"{a} = {v:.1f}"); ax.axhline(458.4,color="r",lw=.4); ax.grid(alpha=.3)
    ax.set_xlabel("y" if a=="x" else "x"); ax.set_ylabel("z")
plt.tight_layout(); plt.savefig(sys.argv[1],dpi=70)
