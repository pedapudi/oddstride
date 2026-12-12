"""Inboard rolling U-fold about the FL roll axis, members tracked exactly over roll q in [-62, 62]
(harness_crossings.axial_fold kinematics: bight at B0 + q/2 in the world, B0 - q/2 in the carrier frame).
Lanes run from their clips toward the bight in direction g. With land L at each clip:
  fixed lane (world)          alpha in B0 - g(31+L) .. B0 + g31
  moving lane (carrier frame) alpha in B0 - g(31+L) .. B0 + g31
  moving lane (world sweep)   alpha in B0 - g(93+L) .. B0 + g31
  bight (both frames)         alpha in B0 - 31 .. B0 + 31, plus atan(e/R) beyond on the g side; rises to sqrt(R^2+e^2)
Each member also takes D/2 of arc at its ends. Obstacles and clearances as fold.py (masks), incl. the mirror plane y=0
(the FR fold is the mirror image, so each fold keeps 1.175 mm from y=0)."""
import numpy as np, math, sys, json
sys.path.insert(0,'scratch/delegate/front-inboard')
from fold import grids, sdil, rs, D, h, A, CL, L
W='scratch/delegate/front-inboard/'
def bands(m,body,R,e,dw,ymin=1.175,extra=None):
    rb=m['rb']; ac=np.radians(m['ab'][:-1]+2); ns=len(m['sb'])-1
    def band(G,r0,r1): k=(rb[1:]>r0)&(rb[:-1]<r1); return G[:,:,k].any(2)
    cen=lambda Rr: np.repeat(((68+dw)+Rr*np.cos(ac)-h<ymin)[:,None],ns,1)
    if extra is not None: body=body|extra
    tube=(R-h+.5,R+h+A); gap=(R-h-CL-A,R+h+CL+A); Rb=math.hypot(R,e); bg=(R-h-CL-A,Rb+h+CL+A)
    g=CL+A+h
    return dict(
      F =sdil(band(body,*tube),h)|sdil(band(m['legs'],*gap)|band(m['legsR'],*gap),g)|cen(R),
      MC=sdil(band(rs['occ_car'],*tube),h)|sdil(band(rs['occ_legC'],*gap),g),
      MW=sdil(band(body,*gap)|band(m['legsR'],*gap),g)|cen(R),
      BW=sdil(band(body,*bg)|band(m['legsR'],*bg),g)|cen(Rb),
      BC=sdil(band(rs['occ_car'],*bg)|band(rs['occ_legC'],*bg),g))
def cells(a0,a1):
    lo,hi=min(a0,a1),max(a0,a1)
    return sorted({int(((a+180)%360)//4) for a in np.arange(lo,hi+1e-6,1.)})
Q=62.   # roll travel each way
def members(R,e,B0,g,Q=None):
    Q=Q or globals()['Q']; q=Q/2
    t=math.degrees(h/R); u=math.degrees(math.atan(e/R))
    return dict(F=(B0-g*(q+L+t),B0+g*(q+t)), MC=(B0-g*(q+L+t),B0+g*(q+t)), MW=(B0-g*(Q+q+L+t),B0+g*(q+t)),
                B=(B0-q-(u+t if g<0 else t), B0+q+(u+t if g>0 else t)))
def check(m,bd,R,e,B0,g,jF,jM):
    mb=members(R,e,B0,g); bad={}
    bad['F']=bd['F'][cells(*mb['F']),jF].any()
    bad['MC']=bd['MC'][cells(*mb['MC']),jM].any()
    bad['MW']=bd['MW'][cells(*mb['MW']),jM].any()
    c=cells(*mb['B']); bad['BW']=bd['BW'][c,jF:jM+1].any(); bad['BC']=bd['BC'][c,jF:jM+1].any()
    return bad
def search(dw,Rs=np.arange(50.,90.,2.),es=(13.35,16.,20.),extra=None,skip=(),sM_min=175.,first=False,zmin=-1e9):
    m,body=grids(dw,skip); sb=m['sb']; res=[]
    for R in Rs:
        for e in es:
            bd=bands(m,body,R,e,dw,extra=extra); n=int(math.ceil(2*e/2.))
            for jF in range(len(sb)-1-n):
                if sb[jF]<110: continue
                jM=jF+n
                if sb[jM]+1<sM_min: continue
                for g in (1,-1):
                    for B0 in np.arange(90,272,4.):
                        bad=check(m,bd,R,e,B0,g,jF,jM)
                        if not any(bad.values()):
                            mb=members(R,e,B0,g); lo=min(mb['F']+mb['B']); hi=max(mb['F']+mb['B'])
                            lz=min(R*math.sin(math.radians(a)) for a in np.arange(lo,hi+.1,1))
                            if lz<zmin: continue
                            res.append(dict(R=float(R),e=e,sF=float(sb[jF]+1),sM=float(sb[jM]+1),g=g,B0=float(B0),lo=lo,hi=hi,
                                            above=bool(lo>=90 and hi<=180), low_z=float(min(R*math.sin(math.radians(a)) for a in np.arange(lo,hi+.1,1)))))
                            if first: return m,res
    return m,res
if __name__=='__main__':
    allr={}
    for dw in map(int,sys.argv[1:]):
        m,res=search(dw); allr[dw]=res
        ab=[r for r in res if r['above']]
        print(f'd {dw}: feasible {len(res)}, fully above axis {len(ab)}')
        best=sorted(res,key=lambda r:-r['low_z'])[:4]
        for r in best: print('   highest', {k:(round(v,1) if isinstance(v,float) else v) for k,v in r.items()})
    json.dump({str(k):v for k,v in allr.items()},open(W+'fold2_'+'_'.join(sys.argv[1:])+'.json','w'))
