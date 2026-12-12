"""Free space about the roll axis. For each (alpha, s) bin:
 core  = max r of the body-fixed roll stack (housing, retainer, motor, boots) - what a fixed lane can ride on;
 obst  = min r (outside the core) of other body-fixed parts;
 legW  = min r of every leg part moving relative to the body, over all 701 configurations (world frame);
 core_c/legC = same for the carrier and for parts moving relative to the carrier, in the carrier frame."""
import sys; sys.path.insert(0,'scratch/delegate/harness-opus2/work')
from loop import *
activate()
from verify import EYE
leg=sys.argv[1]
kin,refs,raw=installed_segments(); w=route.world(kin,raw)
o,ax,u,v=roll_clock_axis(leg); sx,sy=LEGS[leg]
sb=np.arange(60,250,2.); ab=np.arange(-180,184,4.)
rb=np.arange(0,132,2.)
OCC={}
def binit(P,M,mode):
    d=P-o; S=d@ax; Rr=np.hypot(d@u,d@v); A=np.degrees(np.arctan2(d@v,d@u))
    k=(S>=sb[0])&(S<sb[-1])&(Rr<130)
    i=np.clip(np.digitize(A[k],ab)-1,0,len(ab)-2); j=np.digitize(S[k],sb)-1; r=np.digitize(Rr[k],rb)-1
    key=id(M)
    if key not in OCC: OCC[key]=np.zeros((len(ab)-1,len(sb)-1,len(rb)-1),bool)
    OCC[key][i,j,r]=True
    if mode=='max': np.fmax.at(M,(i,j),Rr[k])
    else: np.fmin.at(M,(i,j),Rr[k])
import trimesh
def pts(n,cnt=20000):
    oid,V,F=w[n]; m=trimesh.Trimesh(V,F,process=False)
    P,_=trimesh.sample.sample_surface(m,cnt); return np.vstack([V[::max(1,len(V)//cnt)],P])
car={'FL':'Carrier','FR':'Carrier (2)','RL':'Carrier (3)','RR':'Carrier (4)'}[leg]; cid=w[car][0]
sh=(len(ab)-1,len(sb)-1)
core=np.full(sh,np.nan); obst=np.full(sh,np.nan); legW=np.full(sh,np.nan); legC=np.full(sh,np.nan); core_c=np.full(sh,np.nan)
own=lambda n: leg in n or n in (car,)
for n,(oid,V,F) in w.items():
    if oid==0:
        if any(t in n for t in ('RollHousing','RollRetainer','Roll')) and (('Roll' in n and leg in n) or n.startswith('RollHousing') or n.startswith('RollRetainer')):
            P=pts(n); d=P-o; 
            # only the own corner's housing
            if np.median(d@ax)<0 or abs(np.median(np.hypot(d@u,d@v)))>120: binit(P,obst,'min'); continue
            binit(P,core,'max')
        else: binit(P:=pts(n,8000),obst,'min')
# leg parts
legoids=sorted({oid for n,(oid,V,F) in w.items() if oid!=0 and np.linalg.norm(np.median(V,0)[:2]*[sx,sy]-[221.9,68])<260 and np.median(V,0)[0]*sx>0 and np.median(V,0)[1]*sy>0})
names=[n for n,(oid,V,F) in w.items() if oid in legoids]
print('leg occurrences',legoids,len(names))
P0={n:pts(n,3000) for n in names}
allp=list(poses(kin,refs,True))
for lab,q in allp[::int(sys.argv[2]) if len(sys.argv)>2 else 1]:
    D=kin.deltas(q); Tc=D.get(cid,EYE); Ti=np.linalg.inv(Tc)
    for n in names:
        T=D.get(w[n][0],EYE); P=P0[n]@T[:3,:3].T+T[:3,3]
        binit(P,legW,'min')
        if w[n][0]!=cid:
            Pc=(P-Tc[:3,3])@Tc[:3,:3]   # into carrier frame (installed coordinates)
            binit(Pc,legC,'min')
for n in names:
    if w[n][0]==cid: binit(P0[n],core_c,'max')
np.savez_compressed(f'scratch/delegate/harness-opus2/work/rollspace_{leg}.npz',sb=sb,ab=ab,rb=rb,core=core,obst=obst,legW=legW,legC=legC,core_c=core_c,
  occ_fixed=OCC[id(core)]|OCC.get(id(obst),0), occ_legW=OCC[id(legW)], occ_legC=OCC[id(legC)], occ_car=OCC[id(core_c)])
