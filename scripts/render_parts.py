"""Shaded multi-view render of selected STLs (for checking geometry). usage: render_parts.py out.png file.stl[:colour] ... [--views name,...]"""
import sys, numpy as np, trimesh
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
args=[a for a in sys.argv[2:]]; ms=[]
for a in args:
    f,_,c=a.partition(":"); m=trimesh.load(f); ms.append((m,c or "tab:gray"))
from matplotlib.colors import to_rgb
allv=np.vstack([m.vertices for m,_ in ms]); c0=(allv.min(0)+allv.max(0))/2; r=(allv.max(0)-allv.min(0)).max()/2
L=np.array([.4,-.5,.8]); L/=np.linalg.norm(L)
V=[(25,-60),(25,120),(0,-90),(0,0),(90,-90),(-60,-60)]
fig=plt.figure(figsize=(15,10))
for k,(el,az) in enumerate(V):
    ax=fig.add_subplot(2,3,k+1,projection="3d"); ax.set_axis_off()
    for m,c in ms:
        t=m.vertices[m.faces]; n=m.face_normals; sh=.4+.6*np.abs(n@L)
        ax.add_collection3d(Poly3DCollection(t,facecolors=np.array(to_rgb(c))[None]*sh[:,None],edgecolor="none"))
    ax.set_xlim(c0[0]-r,c0[0]+r); ax.set_ylim(c0[1]-r,c0[1]+r); ax.set_zlim(c0[2]-r,c0[2]+r); ax.set_box_aspect((1,1,1)); ax.view_init(el,az)
plt.tight_layout(); plt.savefig(sys.argv[1],dpi=60)
