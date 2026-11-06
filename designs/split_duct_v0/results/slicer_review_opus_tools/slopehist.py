import sys,json,numpy as np,trimesh
from scipy.spatial import cKDTree
R=sys.argv[1]
up=-np.array(json.load(open(R+'/data/alt/split/cut.json'))['R'])[:,2]; up/=np.linalg.norm(up); z=up; x=np.cross(z,[0.3,0.5,0.8]); x/=np.linalg.norm(x); y=np.cross(z,x); Rm=np.stack([x,y,z])
for dn in sys.argv[2:]:
    m=trimesh.load(R+'/duct/out/%s_print.stl'%dn); m.merge_vertices(); m.vertices=m.vertices@Rm.T
    air=trimesh.load(R+'/duct/out/%s_parts/air.stl'%dn); air.vertices=air.vertices@Rm.T
    n,ar,c=m.face_normals,m.area_faces,m.triangles_center; zmin=m.vertices[:,2].min()
    slope=np.degrees(np.arccos(np.clip(-n[:,2],-1,1))); down=(n[:,2]<0)&(c[:,2]-zmin>0.05)
    pts,_=trimesh.sample.sample_surface(air,int(air.area/0.03),seed=0); d,_=cKDTree(pts).query(c); pas=d<0.3
    bins=[0,5,15,25,35,45]
    for lab,mask in (('passage',pas),('outside',~pas)):
        h=[ar[down&mask&(slope>=bins[i])&(slope<bins[i+1])].sum() for i in range(len(bins)-1)]
        zz=c[down&mask&(slope<45),2]-zmin
        print(dn,lab,' '.join('%d-%d:%.0f'%(bins[i],bins[i+1],h[i]) for i in range(len(h))),'z-range %.1f-%.1f'%(zz.min(),zz.max()) if len(zz) else '')
