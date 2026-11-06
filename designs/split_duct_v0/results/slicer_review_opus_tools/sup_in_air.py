# usage: sup_in_air.py <worktree> <design dN> <label> [<label>...]: share of support extrusion (by volume) whose midpoint lies inside the air passage solid
import sys, os, re, json, math, numpy as np, trimesh
TYP=os.environ.get('TYP','upport'); R=sys.argv[1]; dn=sys.argv[2]; labels=sys.argv[3:]
up=-np.array(json.load(open(R+'/data/alt/split/cut.json'))['R'])[:,2]; up/=np.linalg.norm(up); z=up; x=np.cross(z,[0.3,0.5,0.8]); x/=np.linalg.norm(x); y=np.cross(z,x); Rm=np.stack([x,y,z])
pm=trimesh.load(R+'/duct/out/%s_print.stl'%dn); pm.vertices=pm.vertices@Rm.T
air=trimesh.load(R+'/duct/out/%s_parts/air.stl'%dn); air.vertices=air.vertices@Rm.T
def winding(m,P):
    T=m.triangles; out=np.zeros(len(P))
    for i in range(0,len(P),500):
        p=P[i:i+500][:,None,None,:]; v=T[None]-p; n=np.linalg.norm(v,axis=3)
        a,b,c=v[...,0,:],v[...,1,:],v[...,2,:]; la,lb,lc=n[...,0],n[...,1],n[...,2]
        num=np.einsum('ijk,ijk->ij',a,np.cross(b,c)); den=la*lb*lc+np.einsum('ijk,ijk->ij',a,b)*lc+np.einsum('ijk,ijk->ij',b,c)*la+np.einsum('ijk,ijk->ij',c,a)*lb
        out[i:i+500]=2*np.arctan2(num,den).sum(1)/(4*np.pi)
    return np.abs(out)
area=math.pi*(1.75/2)**2
for lab in labels:
    part=trimesh.load(R+'/orca/out/%s/part.stl'%lab); off=part.bounds[0]-pm.bounds[0]
    a2=air.copy(); a2.vertices=a2.vertices+off
    segs=[]; typ=''; X=Y=Z=0.0
    for line in open(R+'/orca/out/%s/plate_1.gcode'%lab,errors='ignore'):
        if line.startswith(';TYPE:'): typ=line[6:].strip(); continue
        if line.startswith(('G1','G0')):
            mx=re.search(r' X(-?[\d.]+)',line); my=re.search(r' Y(-?[\d.]+)',line); mz=re.search(r' Z(-?[\d.]+)',line); me=re.search(r' E(-?[\d.]+)',line)
            nx=float(mx.group(1)) if mx else X; ny=float(my.group(1)) if my else Y; nz=float(mz.group(1)) if mz else Z
            if me and float(me.group(1))>0 and (mx or my) and TYP in typ: segs.append(((X+nx)/2,(Y+ny)/2,nz-0.15,float(me.group(1))*area))
            X,Y,Z=nx,ny,nz
    if not segs: print(lab,'no support'); continue
    s=np.array(segs); inside=winding(a2,s[:,:3])>0.5
    print('%-26s support %6.0f mm3, inside air passage %6.0f mm3 (%.0f%%), air watertight=%s, n=%d'%(lab,s[:,3].sum(),s[inside,3].sum(),100*s[inside,3].sum()/s[:,3].sum(),a2.is_watertight,len(s)))
