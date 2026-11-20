import sys, numpy as np, trimesh
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
P={"mount":("data/hybrid_v2/08_Hybrid_v1_1_0_Fan_Mount_v1.stl","tab:blue"),"fan":("data/hybrid_v2/09_4020fan_v1.stl","k"),"v6b":("data/hybrid_v2/01_E3D_V6_Hotend_v1_Heater_Block_E3D_V6_Heater_Block_v5.stl","gray"),"noz":("data/hybrid_v2/03_E3D_V6_Hotend_v1_Nozzle_E3D_V6_Nozzle_v5_Component1.stl","gray")}
M={k:(trimesh.load(f),c) for k,(f,c) in P.items()}
cuts=[("y",-243),("y",-237),("y",-231),("y",-225),("y",-219),("z",462),("z",466),("z",470),("z",475),("z",480),("z",490),("z",505)]
fig,axs=plt.subplots(3,4,figsize=(20,14))
for ax,(a,v) in zip(axs.flat,cuts):
    o=[0,0,0]; n=[0,0,0]; i={"x":0,"y":1,"z":2}[a]; o[i]=v; n[i]=1; ui,vi={"x":(1,2),"y":(0,2),"z":(0,1)}[a]
    for k,(m,c) in M.items():
        s=m.section(plane_origin=o,plane_normal=n)
        if s is None: continue
        for e in s.discrete: ax.plot(e[:,ui],e[:,vi],color=c,lw=1)
    ax.plot(*( (325.9,458.4) if a=="y" else (325.9,-258.7) ),"r+",ms=12) if a!="x" else None
    ax.set_aspect("equal"); ax.set_title(f"{a}={v}"); ax.grid(alpha=.3)
    if a=="y": ax.set_xlim(270,340)
plt.tight_layout(); plt.savefig(sys.argv[1],dpi=55)
