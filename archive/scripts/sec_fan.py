import sys, trimesh, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
files=[("data/pro/03_4020fan_v1.stl","tab:red"),("data/pro/01_Fan_Bracket_Outlet_v1.stl","tab:blue"),("data/pro/02_Fan_Bracket_Inlet_v1.stl","tab:cyan"),("data/pro/00_X_Carriage_v1.stl","tab:orange")]
M=[(trimesh.load(f),c) for f,c in files]
fig,axs=plt.subplots(2,3,figsize=(18,12))
cuts=[("x",250),("x",262),("x",276),("y",-258),("y",-248),("z",490)]
for ax,(a,v) in zip(axs.flat,cuts):
    i={"x":0,"y":1,"z":2}[a]; o=[0,0,0]; n=[0,0,0]; o[i]=v; n[i]=1; ui,vi={"x":(1,2),"y":(0,2),"z":(0,1)}[a]
    for m,c in M:
        s=m.section(plane_origin=o,plane_normal=n)
        if s is None: continue
        for e in s.discrete: ax.plot(e[:,ui],e[:,vi],color=c,lw=1)
    ax.set_aspect("equal"); ax.set_title(f"{a}={v}"); ax.grid(alpha=.3)
plt.tight_layout(); plt.savefig("runs/sec_pro.png",dpi=50)
