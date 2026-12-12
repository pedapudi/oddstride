"""Clearance of an inboard fold placement on the real checker geometry over standing, both tucks and the 698 poses.
FL fold and its mirror (FR) at each leg's own roll. Gaps are surface gaps (centreline distance - D/2), from sampled
surfaces (about 1 mm sampling error). Widening d: front legs and roll stacks move +-d, housing ears and the end-frame
web stretch (maps.py rule), centre parts and the N2b nose stay."""
import sys, json, math; sys.path.insert(0,'scratch/delegate/harness-opus2/work'); sys.path.insert(0,'scratch/delegate/front-inboard')
from loop import *
activate()
from verify import EYE
import trimesh
from scipy.spatial import cKDTree
from foldgeo import fold
import foldgeo
D=7.22; h=D/2
P=json.loads(sys.argv[1]); dw=float(P.get('d',0)); foldgeo.Q=P.get('Q',62.)
SX=-1 if P.get('end')=='rear' else 1; LL,LR=('RL','RR') if SX<0 else ('FL','FR')
kin,refs,raw=installed_segments(); w=route.world(kin,raw)
def samp(V,F,c):
    m=trimesh.Trimesh(V,F,process=False); S,_=trimesh.sample.sample_surface(m,c); return np.vstack([V,S])
import re
STACKRE=re.compile(r'^(RollHousing|RollRetainer)|rollfixedbrg|^(VendorMotor|Mate|Fixed|Boot)(FL|FR|RL|RR)Roll')
SKIP=('HeadCradle','LidarPuck','PrintBay')
body={}
for n,(oid,V,F) in w.items():
    if oid!=0 or (SX*V[:,0]).max()<100 or n.startswith(SKIP): continue
    Pp=samp(V,F,40000); Pp=Pp[(SX*Pp[:,0]>100)&(SX*Pp[:,0]<320)]
    if not len(Pp): continue
    y=Pp[:,1].copy()
    if STACKRE.search(n):
        sd=np.sign(np.median(y)); t=np.clip((sd*y-7)/(24.5-7),0,1) if n.startswith('RollHousing') else 1.; y=y+sd*dw*t
    elif n=='EndFrame': y=y+dw*np.clip(y/25.,-1,1)
    Pp[:,1]=y; body[n]=cKDTree(Pp)
nm=trimesh.load('scratch/delegate/front-inboard/nose.stl'); body['Nose']=cKDTree(trimesh.sample.sample_surface(nm,400000)[0])
cid={LL:[o for o,nm in kin.occ.items() if nm.startswith(LL+'_carrier')][0],LR:[o for o,nm in kin.occ.items() if nm.startswith(LR+'_carrier')][0]}
legs={LL:{},LR:{}}
for n,(oid,V,F) in w.items():
    if oid==0: continue
    c=np.median(V,0)
    if SX*c[0]<=0: continue
    legs[LL if c[1]>0 else LR][n]=(oid,cKDTree(samp(V,F,15000)))
def phi(T,side):
    u=np.array([0,side,0.]); v=np.array([0,0,1.]); r=T[:3,:3]@u; return math.degrees(math.atan2(r@v,r@u))
best={}
LOW={}; ENV=[0.,-1e9]
from port_layout import layout, toolboxes
PORTS=[(f'{LL}Hip{i}',p) for i,p in enumerate(layout()[LL+'Hip'][3],1)]
def boxgap(X,p,T,box):
    _,t0,t1,wd,ht=box
    R_=T[:3,:3]; o=R_@p.mouth+T[:3,3]; A_=np.stack([R_@p.outward,R_@p.tangent,R_@p.axial],1)
    Lc=(X-np.array([0,dw,0])-o)@A_
    lo=np.array([t0,-wd/2,-ht/2]); hi=np.array([t1,wd/2,ht/2]); c=(lo+hi)/2; hw=(hi-lo)/2
    dq=np.abs(Lc-c)-hw; out=np.linalg.norm(np.maximum(dq,0),axis=1); inside=np.minimum(dq.max(1),0)
    return out+inside-h
def note(key,gap,lab,where):
    if key not in best or gap<best[key][0]: best[key]=(round(float(gap),2),lab,np.round(where,1).tolist())
for lab,q in poses(kin,refs,True):
    Dl=kin.deltas(q)
    F={}
    for leg,sd in ((LL,1),(LR,-1)):
        F[leg]=fold(P if leg==LL else P.get('PR',P),phi(Dl.get(cid[leg],EYE),sd),dw,sd,sx=SX)
        Xa=np.vstack(list(F[leg].values()))
        if Xa[:,2].min()-h<LOW.get(leg,(1e9,))[0]: LOW[leg]=(float(Xa[:,2].min()-h),lab)
        ENV[0]=max(ENV[0],float(np.abs(Xa[:,1]).max()+h)); ENV[1]=max(ENV[1],float(Xa[:,2].max()+h))
    for leg,sd in ((LL,1),):            # FR is the mirror image; its own leg/body checks are symmetric
        for mem,X in F[leg].items():
            for n,t in body.items():
                dd,_=t.query(X); j=dd.argmin(); note((mem,'body:'+n),dd[j]-h,lab,X[j])
            for other in (LL,LR):
                for n,(oid,t) in legs[other].items():
                    T=Dl.get(oid,EYE); sh=np.array([0,dw if other==LL else -dw,0])
                    Xl=(X-sh-T[:3,3])@T[:3,:3]
                    dd,_=t.query(Xl); j=dd.argmin()
                    cls='carrier' if oid==cid[other] else 'leg'
                    note((mem,f'{other}{cls}:'+n),dd[j]-h,lab,X[j])
            if lab=='Stand0':
                for pn,p in PORTS:
                    for box in toolboxes(p):
                        g_=boxgap(X,p,Dl.get(cid[LL],EYE),box); j=g_.argmin(); note((mem,f'access:{pn}:{box[0]}'),g_[j],lab,X[j])
            for m2,Y in F[LR].items():
                dd,_=cKDTree(Y).query(X); j=dd.argmin(); note((mem,'FRfold-'+m2),dd[j]-D,lab,X[j])
out={f'{a}|{b}':v for (a,b),v in sorted(best.items(),key=lambda kv:kv[1][0])}
print('lowest tube bottom per leg',LOW,'envelope |y|max, zmax',ENV)
json.dump(dict(placement=P,gaps=out,lowest=LOW,envelope=ENV),open(f"scratch/delegate/front-inboard/check_{P['tag']}.json",'w'),indent=0)
for k,v in list(out.items())[:25]: print(k,v)
