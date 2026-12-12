"""Where can an axial rolling U-fold (axial_fold) cross the roll axis? Uses the occupancy grids from rollspace.py.
Fixed lane (world) at s_F, moving lane (carrier frame) at s_M = s_F + 2e, both on radius R; lanes run from
their clips at alpha a in direction g (+1/-1). With roll travel +-T and clip land L:
  span of each lane = a .. a + g*(c + T/2), c = T/2 + L; the U adds atan(e/R) beyond its root and rises to sqrt(R^2+e^2).
Rules: lane vs its own body >= 0, vs anything moving relative to it >= 2 mm (+0.35 allowance); bight >= 2 mm from all."""
import sys, math, numpy as np
leg=sys.argv[1]
d=np.load(f'scratch/delegate/harness-opus2/work/rollspace_{leg}.npz')
sb,ab,rb=d['sb'],d['ab'],d['rb']
D=7.22; h=D/2; A=0.35; CL=2.0
T=124.; L=5.; c=T/4+L      # lane wrap at the centre of travel; each lane spans a..a+g*(c+T/4)
na=len(ab)-1
def band(g,r0,r1):
    k=(rb[1:]>r0)&(rb[:-1]<r1)
    return d[g][:,:,k].any(2)
def dil(M,deg):           # dilate in alpha (roll sweep), circular
    n=int(math.ceil(deg/4.)); out=M.copy()
    for k in range(1,n+1): out|=np.roll(M,k,0)|np.roll(M,-k,0)
    return out
def span(a_idx,g,deg):
    n=int(math.ceil(deg/4.))+1
    return [(a_idx+g*k)%na for k in range(n)]
res=[]
for R in np.arange(46.,80.,2.):
    tube=(R-h+.5,R+h+A)            # touching own body allowed (0.5 mm nominal seating)
    gap=(R-h-CL-A,R+h+CL+A)
    fixed_hard=band('occ_fixed',*tube); fixed_gap=band('occ_fixed',*gap)
    legW=band('occ_legW',*gap)
    car_hard=band('occ_car',*tube); car_gap=band('occ_car',*gap); legC=band('occ_legC',*gap)
    fixC=dil(fixed_gap,T/2)          # fixed parts seen from the carrier over the roll range
    freeF=~(fixed_hard|legW)
    freeM=~(car_hard|legC|fixC)
    for e in (13.5,16.,20.,24.,28.,32.):
        top=R+h+CL+A                # Z-fold: two quarter bends + axial run at alpha b, no bulge beyond b
        bF=band('occ_fixed',R-h-CL-A,top)|band('occ_legW',R-h-CL-A,top)
        bC=band('occ_car',R-h-CL-A,top)|band('occ_legC',R-h-CL-A,top)
        ext=c+T/4
        for j in range(len(sb)-1):
            jM=j+int(round(2*e/2.))
            if jM>=len(sb)-1: break
            for g in (1,-1):
                for ai in range(na):
                    sp=span(ai,g,c+T/4+math.degrees(2*h/R))
                    if not freeF[sp,j].all() or not freeM[sp,jM].all(): continue
                    # bight: s between, world alpha a+g*(c-T/2) .. a+g*ext, also in carrier frame same range
                    bs=span((ai+g*int((c-T/4)/4))%na,g,ext-(c-T/4))
                    if bF[np.ix_(bs,range(j,jM+1))].any() or bC[np.ix_(bs,range(j,jM+1))].any(): continue
                    res.append((R,e,sb[j],sb[jM],g,ab[ai]))
print(len(res))
from collections import defaultdict
best=defaultdict(list)
for r in res: best[(r[0],r[1],r[4])].append(r)
for k in sorted(best)[:60]:
    v=best[k]; print('R %.0f e %.1f g %+d: %d sols; s_F %s..%s a %s..%s'%(k[0],k[1],k[2],len(v),min(x[2] for x in v),max(x[2] for x in v),min(x[5] for x in v),max(x[5] for x in v)))
np.save(f'scratch/delegate/harness-opus2/work/rollfeas_{leg}.npy',np.array(res))
