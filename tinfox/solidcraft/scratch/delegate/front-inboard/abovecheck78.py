"""Z-fold (rear.py geometry) feasibility with every lane and the axial run inside alpha 0..180 (above the roll axis),
from the saved occupancy maps. Usage: abovecheck.py LEG"""
import sys, math, os, numpy as np
path=sys.argv[1]; leg=path; d=np.load(path); RY=float(d['roll_y']) if 'roll_y' in d else 68.; MIR=os.environ.get('MIR')=='1'; sb,ab,rb=d['sb'],d['ab'],d['rb']
h=7.22/2; A_=.35; CL=2.; rho=13.6; land=2.5; na=len(ab)-1
def band(M,r0,r1):
    k=(rb[1:]>r0)&(rb[:-1]<r1); return M[:,:,k].any(2)
def dil(M,deg):
    n=int(math.ceil(deg/4.)); out=M.copy()
    for k in range(1,n+1): out|=np.roll(M,k,0)|np.roll(M,-k,0)
    return out
PAIR=len(sys.argv)>2 and sys.argv[2]=="pair"
LW=d['occ_legW']|(d['occ_legW_mirror'] if MIR else False); BELOW=len(sys.argv)>2 and sys.argv[2]=="below"
O=d["occ_fixed"]; best=None; fits=[]
for R in np.arange(52.,92.,2.):
    span=62+math.degrees((rho+land)/R)+2*math.degrees(h/R)
    tube=(R-h+.5,R+h+A_); gap=(R-h-CL-A_,R+h+CL+A_)
    freeF=~(band(O,*tube)|band(LW,*gap)); freeM=~(band(d['occ_car'],*tube)|band(d['occ_legC'],*gap)|dil(band(O,*gap)|(band(d['occ_legW_mirror'],*gap) if MIR else False),62))
    bB=~(band(O,*gap)|band(LW,*gap)); bC=~(band(d['occ_car'],*gap)|band(d['occ_legC'],*gap))
    for j in range(len(sb)-1):
        for jM in range(j+14,min(j+40,len(sb)-1)):
            ok=freeF[:,j]&freeM[:,jM]&bB[:,j:jM+1].all(1)&bC[:,j:jM+1].all(1)
            run=0
            for i2 in range(2*na if BELOW else na):
                i=i2%na
                amax=math.degrees(math.acos(max(-1.,-(RY-h-1.-.35)/(R+h)))) if PAIR else 180
                if BELOW:
                    lo_z=min(R*math.sin(math.radians(ab[i])),R*math.sin(math.radians(ab[i]+4)))-h
                    if lo_z< -69.06+.35: run=0; continue
                elif not (0<=ab[i] and ab[i]+4<=min(180,amax)): run=0; continue
                run=run+1 if ok[i] else 0
                m=run*4-span
                if best is None or m>best[0]: best=(m,R,sb[j],sb[jM],ab[i]-run*4+4,ab[i]+4,span)
                if BELOW and m>=0: fits.append((R,sb[j],sb[jM],ab[i]-run*4+4,ab[i]+4))
m,R,sF,sM,a0,a1,span=best
print('%s: best common free arc above axis %.0f deg (alpha %.0f..%.0f) at R %.0f s_F %.0f s_M %.0f; needs %.0f -> %s'%(leg,a1-a0,a0,a1,R,sF,sM,span,'FITS' if m>=0 else 'short %.0f'%-m))

if BELOW:
    from collections import Counter
    print(len(fits), Counter((f[0],f[1],f[2]) for f in fits).most_common(10))
    print(sorted(set((f[3],f[4]) for f in fits))[:20])
