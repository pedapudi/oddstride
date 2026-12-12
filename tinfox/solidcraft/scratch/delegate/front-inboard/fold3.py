"""Inboard rolling U-fold search on a rollspace<roll_y>_<LEG>.npz map (any corner). Member kinematics and rules as fold2.py:
fixed lane (world) clear of body (tube) and of own + mirror legs (2.35 mm); moving lane (carrier frame) clear of carrier
(tube) and relative parts; its world sweep clear of body and mirror leg; bight clear in both frames; mirror plane y=0
(1.175 mm). Usage: fold3.py MAP [zmin] [Q]"""
import sys, math, json, numpy as np
sys.path.insert(0,'scratch/delegate/front-inboard')
import fold2
from fold2 import members, cells, sdil, D, h, A, CL, L
def bands(d,R,e):
    rb=d['rb']; ac=np.radians(d['ab'][:-1]+2); ns=len(d['sb'])-1; RY=float(d['roll_y'])
    def band(G,r0,r1): k=(rb[1:]>r0)&(rb[:-1]<r1); return G[:,:,k].any(2)
    cen=lambda Rr: np.repeat((RY+Rr*np.cos(ac)-h<1.175)[:,None],ns,1)
    tube=(R-h+.5,R+h+A); gap=(R-h-CL-A,R+h+CL+A); Rb=math.hypot(R,e); bg=(R-h-CL-A,Rb+h+CL+A); g=CL+A+h
    O=d['occ_fixed']; M=d['occ_legW_mirror']
    return dict(F=sdil(band(O,*tube),h)|sdil(band(d['occ_legW'],*gap)|band(M,*gap),g)|cen(R),
                MC=sdil(band(d['occ_car'],*tube),h)|sdil(band(d['occ_legC'],*gap),g),
                MW=sdil(band(O,*gap)|band(M,*gap),g)|cen(R),
                BW=sdil(band(O,*bg)|band(M,*bg),g)|cen(Rb),
                BC=sdil(band(d['occ_car'],*bg)|band(d['occ_legC'],*bg),g))
def search(d,zmin=-1e9,Q=62.,sM_min=175.,Rs=np.arange(50.,92.,2.),es=(13.35,16.,20.)):
    fold2.Q=Q; sb=d['sb']; res=[]
    for R in Rs:
        for e in es:
            bd=bands(d,R,e); n=int(math.ceil(e))
            for jF in range(len(sb)-1-n):
                jM=jF+n
                if sb[jF]<100 or sb[jM]+1<sM_min: continue
                for g in (1,-1):
                    for B0 in np.arange(-180,180,4.):
                        mb=members(R,e,B0,g,Q)
                        if bd['F'][cells(*mb['F']),jF].any() or bd['MC'][cells(*mb['MC']),jM].any() or bd['MW'][cells(*mb['MW']),jM].any(): continue
                        c=cells(*mb['B'])
                        if bd['BW'][c,jF:jM+1].any() or bd['BC'][c,jF:jM+1].any(): continue
                        lo=min(mb['F']+mb['B']); hi=max(mb['F']+mb['B'])
                        bz=min(R*math.sin(math.radians(a)) for a in np.arange(*sorted(mb['B']),1.))
                        lz=min(R*math.sin(math.radians(a)) for a in np.arange(lo,hi+.1,1))
                        mz=min(R*math.sin(math.radians(a)) for a in np.arange(*sorted(mb['MW']),1.))
                        if bz<zmin: continue
                        res.append(dict(R=float(R),e=e,sF=float(sb[jF]+1),sM=float(sb[jM]+1),g=g,B0=float(B0),bight_z=bz,fixed_bight_z=lz,moving_z=mz))
    return res
if __name__=='__main__':
    d=np.load(sys.argv[1]); zmin=float(sys.argv[2]) if len(sys.argv)>2 else 0.
    res=search(d,zmin)
    print(sys.argv[1],'feasible (bight above Z %.0f):'%zmin,len(res))
    for key in ('R','moving_z'):
        for r in sorted(res,key=lambda r:(r['R'],-r['moving_z']) if key=='R' else -r['moving_z'])[:4]: print('  ',{k:(round(v,1) if isinstance(v,float) else v) for k,v in r.items()})
    json.dump(res,open(sys.argv[1].replace('.npz','_fold3.json'),'w'))
