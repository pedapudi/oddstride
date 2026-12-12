"""Front-view (y, z) occupancy at the front roll housings, from the checker world used by harness-opus2.
Body-fixed parts: labelled point sets in x slabs. Front legs (FL, FR): occupancy over standing, both tucks and the
698 poses, recorded per (y, z) cell with the x extent reached. Output: section.npz."""
import sys; sys.path.insert(0,'scratch/delegate/harness-opus2/work')
from loop import *
activate()
from verify import EYE
import trimesh
kin,refs,raw=installed_segments(); w=route.world(kin,raw)
def pts(n,cnt):
    oid,V,F=w[n]; m=trimesh.Trimesh(V,F,process=False)
    P,_=trimesh.sample.sample_surface(m,cnt); return np.vstack([V[::max(1,len(V)//cnt)],P])
body={}
for n,(oid,V,F) in w.items():
    if oid!=0: continue
    if V[:,0].max()<90: continue
    P=pts(n,30000); k=(P[:,0]>90)&(P[:,0]<300)&(np.abs(P[:,1])<160)&(P[:,2]>-90)&(P[:,2]<160)
    if k.any(): body[n]=P[k].astype(np.float32)
print('body parts',sorted(body))
legn=[n for n,(oid,V,F) in w.items() if oid!=0 and np.median(V,0)[0]>0]
print('front leg parts',len(legn))
P0={n:pts(n,3000) for n in legn}
yb=np.arange(-160,161,2.); zb=np.arange(-90,161,2.)
xb=np.arange(100,304,4.)
OCC=np.zeros((len(yb)-1,len(zb)-1,len(xb)-1),bool); TUCK=np.zeros_like(OCC); CAR=np.zeros_like(OCC)
xmin=np.full((len(yb)-1,len(zb)-1),np.inf); xmax=np.full_like(xmin,-np.inf)
# carrier-only occupancy (moving with roll only) kept separately
cars={n for n in legn if n.startswith('Carrier')}
for lab,q in poses(kin,refs,True):
    D=kin.deltas(q)
    for n in legn:
        T=D.get(w[n][0],EYE); P=P0[n]@T[:3,:3].T+T[:3,3]
        k=(P[:,1]>yb[0])&(P[:,1]<yb[-1])&(P[:,2]>zb[0])&(P[:,2]<zb[-1])
        i=np.digitize(P[k,1],yb)-1; j=np.digitize(P[k,2],zb)-1
        np.fmin.at(xmin,(i,j),P[k,0]); np.fmax.at(xmax,(i,j),P[k,0])
        kk=k&(P[:,0]>xb[0])&(P[:,0]<xb[-1]); i=np.digitize(P[kk,1],yb)-1; j=np.digitize(P[kk,2],zb)-1; l=np.digitize(P[kk,0],xb)-1
        OCC[i,j,l]=True
        if isinstance(lab,str) and 'uck' in lab: TUCK[i,j,l]=True
        if n in cars: CAR[i,j,l]=True
    if isinstance(lab,str): print('pose label',lab)
np.savez_compressed('scratch/delegate/front-inboard/section.npz',yb=yb,zb=zb,xmin=xmin,xmax=xmax,xb=xb,OCC=OCC,TUCK=TUCK,CAR=CAR,legnames=np.array(legn),
    names=np.array(sorted(body)),**{'b_'+n:body[n] for n in body})
