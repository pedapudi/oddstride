"""Leg/body occupancy about each roll axis at roll_y = 68 + DW (default 78 = +10 per side, all four corners), in the
rollspace.py format of harness-opus2 (alpha 4 deg from outboard toward +Z, s 2 mm along the outboard-longitudinal
axis from the roll-axis origin (0, sy*roll_y, 0), r 2 mm). Same world (loop.py, OPUS2_REAR rear routes), with:
 - roll stacks (housing, retainer, bearings, roll motor, its mates/boots) moved with their axis; housing ears
   (|Y| 7..24.5) and the end-frame web stretched so their centre ends stay put; all other body parts fixed;
 - HeadCradle, PrintBay, LidarPuck, old SensorFascia/Bezel/cameras replaced by the N2b sensor bay + nose
   (scratch/sensor_bay/n2b/module.sc -> nose.stl);
 - legs moved +-DW with their axes; occ_legW / occ_legC / occ_car / core_c are therefore the same as at 68 in the
   leg's own frame; occ_legW_mirror (new) = the opposite-side leg of the same end, over all 701 configurations.
Usage: rollspace78.py LEG [DW]"""
import sys, re, os; sys.path.insert(0,'scratch/delegate/harness-opus2/work')
os.environ.setdefault('OPUS2_REAR','1')
from loop import *
activate()
from verify import EYE
import trimesh
leg=sys.argv[1]; DW=float(sys.argv[2]) if len(sys.argv)>2 else 10.
sx,sy=LEGS[leg]; RY=68.+DW
o=np.array([0.,sy*RY,0.]); ax=np.array([float(sx),0,0]); u=np.array([0.,float(sy),0]); v=np.array([0.,0,1.])
kin,refs,raw=installed_segments(); w=route.world(kin,raw)
sb=np.arange(60,250,2.); ab=np.arange(-180,184,4.); rb=np.arange(0,132,2.)
NA,NS,NR=len(ab)-1,len(sb)-1,len(rb)-1
def binit(P,G,M=None,mode='min'):
    d=P-o; S=d@ax; Rr=np.hypot(d@u,d@v); A=np.degrees(np.arctan2(d@v,d@u))
    k=(S>=sb[0])&(S<sb[-1])&(Rr<rb[-1])
    i=np.clip(np.digitize(A[k],ab)-1,0,NA-1); j=np.digitize(S[k],sb)-1; r=np.digitize(Rr[k],rb)-1
    G[i,j,r]=True
    if M is not None: (np.fmax if mode=='max' else np.fmin).at(M,(i,j),Rr[k])
def pts(V,F,cnt):
    P,_=trimesh.sample.sample_surface(trimesh.Trimesh(V,F,process=False),cnt); return np.vstack([V[::max(1,len(V)//cnt)],P])
STACK=re.compile(r'^(RollHousing|RollRetainer)|rollfixedbrg|^(VendorMotor|Mate|Fixed|Boot)(FL|FR|RL|RR)Roll')
SKIP=('HeadCradle','PrintBay','LidarPuck','SensorFascia','SensorBezel','CamCentre','CamL','CamR')
Z=lambda:np.zeros((NA,NS,NR),bool); sh=(NA,NS)
occ_fixed=Z(); occ_stack=Z(); core=np.full(sh,np.nan); obst=np.full(sh,np.nan)
for n,(oid,V,F) in w.items():
    if oid!=0 or n.startswith(SKIP): continue
    P=pts(V,F,20000); y=P[:,1]
    if STACK.search(n):
        s=np.sign(np.median(y)); t=np.clip((s*y-7)/(24.5-7),0,1) if n.startswith('RollHousing') else 1.
        P[:,1]=y+s*DW*t
        own=s==sy and np.sign(np.median(P[:,0]))==sx
        binit(P,occ_stack if own else occ_fixed,core if own else obst,'max' if own else 'min')
    else:
        if n.startswith('EndFrame'): P[:,1]=y+DW*np.clip(y/25.,-1,1)
        binit(P,occ_fixed,obst)
NP=trimesh.sample.sample_surface(trimesh.load('scratch/delegate/front-inboard/nose.stl'),400000)[0]; binit(NP,occ_fixed,obst)
occ_fixed|=occ_stack
names=lambda L:[(n,oid) for n,(oid,V,F) in w.items() if oid!=0 and kin.occ.get(oid,'').startswith(L+'_')]
mirror=[k for k,(a,b) in LEGS.items() if a==sx and b==-sy][0]
cid=[oid for oid,n in kin.occ.items() if n.startswith(leg+'_carrier')][0]
own=names(leg); oth=names(mirror)
P0={n:pts(w[n][1],w[n][2],3000) for n,_ in own+oth}
legW=np.full(sh,np.nan); legC=np.full(sh,np.nan); core_c=np.full(sh,np.nan)
occ_legW=Z(); occ_legC=Z(); occ_car=Z(); occ_mir=Z()
for lab,q in poses(kin,refs,True):
    D=kin.deltas(q); Tc=D.get(cid,EYE)
    for n,oid in own:
        T=D.get(oid,EYE); P=P0[n]@T[:3,:3].T+T[:3,3]+[0,sy*DW,0]
        binit(P,occ_legW,legW)
        if oid!=cid: binit((P0[n]@T[:3,:3].T+T[:3,3]-Tc[:3,3])@Tc[:3,:3]+[0,sy*DW,0],occ_legC,legC)
    for n,oid in oth:
        T=D.get(oid,EYE); binit(P0[n]@T[:3,:3].T+T[:3,3]-[0,sy*DW,0],occ_mir)
for n,oid in own:
    if oid==cid: binit(P0[n]+[0,sy*DW,0],occ_car,core_c,'max')
np.savez_compressed(f'scratch/delegate/front-inboard/rollspace{int(RY)}_{leg}.npz',sb=sb,ab=ab,rb=rb,roll_y=RY,core=core,obst=obst,legW=legW,legC=legC,core_c=core_c,
    occ_fixed=occ_fixed,occ_stack=occ_stack,occ_legW=occ_legW,occ_legC=occ_legC,occ_car=occ_car,occ_legW_mirror=occ_mir,
    note=np.array(__doc__))
print(leg,'done',occ_fixed.sum(),occ_legW.sum(),occ_legC.sum(),occ_car.sum(),occ_mir.sum())
