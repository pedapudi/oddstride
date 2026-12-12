"""Swept clearance field: for grid points rigid with one frame of a leg (body/carrier/thigh),
the minimum signed surface distance over standing, both tucks and the 698 poses to every solid
that moves relative to that frame. Analysis of the motion envelope only (no route is fitted).
usage: field.py LEG FRAME AXIS OUT.npz  r0:r1:dr  a0:a1:da  s0:s1:ds
  AXIS roll|pitch: cylindrical grid about that joint axis, angle from the outboard horizontal
  toward +Z (degrees), s = body X (roll) or body Y (pitch) in mm (FL-mirrored sign handled)."""
import sys,math,time
sys.path.insert(0,'build/chassis_d_upper_release')
import candidate, route
from datum import *
from segment_check import installed_segments, poses
from verify import frame_id, EYE
import trimesh
from scipy.spatial import cKDTree
kin,refs,raw=installed_segments(); w=route.world(kin,raw)
leg,frame,axis,out=sys.argv[1:5]
rr,aa,ss=[np.arange(*map(float,a.split(':'))) for a in sys.argv[5:8]]
sx=1. if leg[0]=='F' else -1.; sy=1. if leg[1]=='L' else -1.
if axis=='roll':
    o=np.array([0.,sy*68.,0.]); R,A,S=np.meshgrid(rr,np.radians(aa),ss,indexing='ij')
    pts=np.stack([sx*S, o[1]+sy*R*np.cos(A), R*np.sin(A)],-1)
else:
    o=np.array([sx*221.9,0.,0.]); R,A,S=np.meshgrid(rr,np.radians(aa),ss,indexing='ij')
    pts=np.stack([o[0]+sx*R*np.cos(A), sy*S, R*np.sin(A)],-1)
shape=pts.shape[:3]; P=pts.reshape(-1,3)
fid=0 if frame=='body' else frame_id(kin,leg,frame)
def occ_frame(o):
    return o
items=[]
lo,hi=P.min(0)-90,P.max(0)+90
for n,(oc,v,f) in w.items():
    if n.startswith(('Mate','Fixed','PdnLinkFixed')): continue
    if oc==fid: continue
    import os
    if any(n.startswith(x) for x in os.environ.get('FIELD_EXCLUDE','').split(',') if x): continue
    mesh=trimesh.Trimesh(v,f,process=False)
    pts_s,fi=trimesh.sample.sample_surface_even(mesh,int(max(200,mesh.area/0.5)),radius=0.6)
    items.append((n,oc,cKDTree(pts_s),pts_s,mesh.face_normals[fi],v.min(0),v.max(0)))
best=np.full(len(P),np.inf); arg=np.zeros(len(P),int); who=np.zeros(len(P),int)
PL=list(poses(kin,refs,True))
t0=time.time()
for k,(lab,q) in enumerate(PL):
    D=kin.deltas(q); Tg=D.get(fid,EYE) if fid else EYE
    W=P@Tg[:3,:3].T+Tg[:3,3]
    for j,(n,oc,tree,sp,sn,a,b) in enumerate(items):
        Tp=D.get(oc,EYE) if oc else EYE
        L=(W-Tp[:3,3])@Tp[:3,:3]
        m=np.all((L>a-25)&(L<b+25),1)
        if not m.any(): continue
        idx=np.flatnonzero(m)
        d,i=tree.query(L[idx],k=8,distance_upper_bound=25,workers=-1)
        ok=np.isfinite(d[:,0])
        if not ok.any(): continue
        idx=idx[ok];d=d[ok];i=i[ok]
        # Inside test by majority of the eight nearest surface normals, near the surface only.
        ii=np.where(np.isfinite(d),i,i[:,:1])
        votes=np.einsum('ikj,ikj->ik',L[idx][:,None,:]-sp[ii],sn[ii])
        inside=(np.sum(votes<0,1)>=6)&(d[:,0]<6.)
        d=np.where(inside,-d[:,0],d[:,0])
        better=d<best[idx]
        best[idx[better]]=d[better];arg[idx[better]]=k;who[idx[better]]=j
    if k%100==0: print(k,round(time.time()-t0,1),flush=True)
np.savez(out,pts=pts,best=best.reshape(shape),arg=arg.reshape(shape),who=who.reshape(shape),
         names=np.array([i[0] for i in items]),labels=np.array([str(l) for l,_ in PL]),rr=rr,aa=aa,ss=ss)
print('done',out)
