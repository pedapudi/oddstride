"""Front roll crossing what-ifs from the free-space maps. Body-fixed occupancy about the FL roll axis is recomputed
per scenario (the corner's own roll stack moves with the axis; everything else body-fixed stays); leg/carrier
occupancy (rollspace_FL.npz, all 701 configurations) moves with the axis and is reused.
Fold above the axis: a rolling Z-fold with lanes on radius R needs, in the body frame at one station, a contiguous
free arc of 62 deg (half of +-62 travel ... see rear.py) + (rho + land)/R + tube, entirely within alpha 0..180."""
import sys, math; sys.path.insert(0,'scratch/delegate/harness-opus2/work')
import loop; loop.activate()
from loop import *
import trimesh
kin,refs,raw=installed_segments(); w=route.world(kin,raw)
leg='FL'; o,ax,u,v=roll_clock_axis(leg)
d=np.load('scratch/delegate/harness-opus2/work/rollspace_FL.npz'); sb,ab,rb=d['sb'],d['ab'],d['rb']
stack=lambda n: ('FLRoll' in n) or ((n.startswith('RollHousing') or n.startswith('RollRetainer') or n.startswith('Brg')) and np.median(w[n][1][:,1])>0 and np.median(w[n][1][:,0])>0)
P={}
for n,(oid,V,F) in w.items():
    if oid!=0: continue
    m=trimesh.Trimesh(V,F,process=False); S,_=trimesh.sample.sample_surface(m,40000); P[n]=np.vstack([V,S])
FRONT_GROUP=('EndFrame','HeadCradle','SensorFascia','SensorBezel','Cam')   # moves with the front legs in (d)
def occ(shift_u=0., shift_s=0., drop=()):
    O=np.zeros((len(ab)-1,len(sb)-1,len(rb)-1),bool)
    for n,X in P.items():
        if any(n.startswith(x) for x in drop): continue
        dd=X-o; S=dd@ax; U=dd@u; W=dd@v
        if not stack(n):
            U=U-shift_u
            if not (n.startswith(FRONT_GROUP) and np.median(w[n][1][:,0])>0): S=S-shift_s
        Rr=np.hypot(U,W); A=np.degrees(np.arctan2(W,U))
        k=(S>=sb[0])&(S<sb[-1])&(Rr<130)
        O[np.clip(np.digitize(A[k],ab)-1,0,len(ab)-2),np.digitize(S[k],sb)-1,np.digitize(Rr[k],rb)-1]=True
    return O
def band(M,r0,r1):
    k=(rb[1:]>r0)&(rb[:-1]<r1); return M[:,:,k].any(2)
h=diameter(ROLL_CORES)/2; A_=.35; CL=2.; rho=13.6; land=2.5
top=[i for i in range(len(ab)-1) if 0<=ab[i] and ab[i]+4<=180]
na=len(ab)-1
def dil(M,deg):
    n=int(math.ceil(deg/4.)); out=M.copy()
    for k in range(1,n+1): out|=np.roll(M,k,0)|np.roll(M,-k,0)
    return out
def best(O):
    """Full Z-fold (rear.py geometry): fixed lane at s_F (body frame), moving lane at s_M = s_F + gap (carrier frame),
    axial run between them at alpha b in both frames; every lane and the run inside alpha 0..180 (above the axis).
    Returns the largest number of free degrees left over (margin) and where; margin < 0 = does not fit."""
    out=None
    for R in np.arange(56.,81.,2.):
        span=62+math.degrees((rho+land)/R)+2*math.degrees(h/R)
        tube=(R-h+.5,R+h+A_); gap=(R-h-CL-A_,R+h+CL+A_)
        freeF=~(band(O,*tube)|band(d['occ_legW'],*gap))
        freeM=~(band(d['occ_car'],*tube)|band(d['occ_legC'],*gap)|dil(band(O,*gap),62))
        bB=~(band(O,*gap)|band(d['occ_legW'],*gap))
        bC=~(band(d['occ_car'],*gap)|band(d['occ_legC'],*gap))
        for j in range(len(sb)-1):
            for jM in range(j+14,min(j+40,len(sb)-1)):          # s_M - s_F >= 2 rho
                rows=range(j,jM+1)
                okF=freeF[:,j]; okM=freeM[:,jM]
                okB=bB[:,list(rows)].all(1)&bC[:,list(rows)].all(1)
                ok=okF&okM&okB
                run=0
                for i in range(na):
                    if not (0<=ab[i] and ab[i]+4<=180): run=0; continue
                    run=run+1 if ok[i] else 0
                    m=run*4-span
                    if out is None or m>out[0]: out=(m,R,sb[j],sb[jM],ab[i]-run*4+4,ab[i]+4,span)
    return out
for name,kw in (('as is',{}),('(a) axis +10 outboard',dict(shift_u=10.)),('(b) no head-cradle swan neck',dict(drop=('HeadCradle',))),
                ('(c) a+b',dict(shift_u=10.,drop=('HeadCradle',))),('(d) front group +20 forward',dict(shift_s=20.)),('(d)+b',dict(shift_s=20.,drop=('HeadCradle',)))):
    m,R,sF,sM,a0,a1,span=best(occ(**kw))
    print('%-30s best common free arc above axis %3.0f deg (alpha %.0f..%.0f) at R %.0f, s_F %.0f, s_M %.0f; fold needs %.0f: %s'%(name,a1-a0,a0,a1,R,sF,sM,span,'FITS' if m>=0 else 'short %.0f deg'%-m))
