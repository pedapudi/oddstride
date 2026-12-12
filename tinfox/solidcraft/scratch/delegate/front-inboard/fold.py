"""Inboard rolling U-fold about the FL roll axis at widening d per side (maps_<d>.npz from maps.py).
For every (R, s_F, s_M = s_F + 2e) the alpha cells free for all three members are intersected and the longest
contiguous run inside a sector is the free arc available; the fold needs 62 + 5 (land) + D/R (tube) deg.
Rules as harness-opus2 rollfeas, plus the lane's axial width (s +- D/2, +- D/2 + 2.35 for the gap):
 fixed lane (world): body tube band clear (seating contact allowed), FL and FR legs (all configurations) >= 2.35 mm;
 moving lane (carrier frame): carrier body tube band clear, parts moving relative to the carrier >= 2.35 mm,
   body and FR legs >= 2.35 mm over +-62 roll;
 bight (flat U radius e, rises to sqrt(R^2+e^2)): body + FR legs (world) and carrier + relative parts (carrier frame)."""
import numpy as np, math, sys, json
W='scratch/delegate/front-inboard/'
rs=np.load('scratch/delegate/harness-opus2/work/rollspace_FL.npz')
D=7.22; h=D/2; A=.35; CL=2.; T=124.; L=5.
def sdil(M,mm):
    n=int(math.ceil(mm/2.)); out=M.copy()
    for k in range(1,n+1): out[:,k:]|=M[:,:-k]; out[:,:-k]|=M[:,k:]
    return out
def adil(M,deg):
    n=int(math.ceil(deg/4.)); out=M.copy()
    for k in range(1,n+1): out|=np.roll(M,k,0)|np.roll(M,-k,0)
    return out
def grids(dw, skip=()):
    m=np.load(W+f'maps_{dw}.npz'); rb=m['rb']
    body=np.zeros_like(m['legs'])
    for n in m['names']:
        if n not in skip: body|=m['b_'+n]
    return m,body
def masks(m,body,R,e,dw=0,ymin=1.175):
    rb=m['rb']; ac=np.radians(m['ab'][:-1]+2); ns=len(m['sb'])-1
    cen=lambda Rr: np.repeat(((68+dw)+Rr*np.cos(ac)-h<ymin)[:,None],ns,1)   # mirror FR fold: stay on own side of y=0
    def band(G,r0,r1): k=(rb[1:]>r0)&(rb[:-1]<r1); return G[:,:,k].any(2)
    tube=(R-h+.5,R+h+A); gap=(R-h-CL-A,R+h+CL+A); bg=(R-h-CL-A,math.hypot(R,e)+h+CL+A)
    blkF=sdil(band(body,*tube),h)|sdil(band(m['legs'],*gap)|band(m['legsR'],*gap),h+CL+A)
    blkM=sdil(band(rs['occ_car'],*tube),h)|sdil(band(rs['occ_legC'],*gap)|adil(band(body,*gap)|band(m['legsR'],*gap),T/2),h+CL+A)
    blkB=sdil(band(body,*bg)|band(m['legsR'],*bg)|band(rs['occ_car'],*bg)|band(rs['occ_legC'],*bg),h+CL+A)
    blkF|=cen(R); blkM|=adil(cen(R),T/2); blkB|=cen(math.hypot(R,e))
    return blkF,blkM,blkB
def longest(free,a,lo,hi):
    o=np.argsort(a); best=(0,None); run=0
    for i in o:
        if lo<=a[i]<hi and free[i]: run+=4
        else: run=0
        if run>best[0]: best=(run,a[i]+2-run)
    return best
def search(dw, sector=(90,270), skip=(), Rs=np.arange(50.,84.,2.), es=(13.35,16.,20.,24.)):
    m,body=grids(dw,skip); ab,sb=m['ab'],m['sb']; a=(ab[:-1]+2)%360
    res=[]
    for R in Rs:
        for e in es:
            blkF,blkM,blkB=masks(m,body,R,e,dw); n=int(math.ceil(2*e/2.))
            for j in range(len(sb)-1-n):
                if sb[j]<110: continue
                jM=j+n
                free=~blkF[:,j]&~blkM[:,jM]&~blkB[:,j:jM+1].any(1)
                w,a0=longest(free,a,*sector)
                res.append((w,R,e,sb[j]+1,sb[jM]+1,a0))
    res.sort(key=lambda x:-x[0]); return res
if __name__=='__main__':
    out={}
    for dw in map(int,sys.argv[1:]):
        for name,sec in (('inboard',(90,270)),('above',(90,181))):
            r=search(dw,sec); need=lambda R:62+L+math.degrees(D/R)
            ok=[x for x in r if x[0]>=need(x[1])]
            print(f'd {dw} {name}: best arc {r[0][0]:.0f} deg at R {r[0][1]:.0f} e {r[0][2]} s_F {r[0][3]:.0f} s_M {r[0][4]:.0f} alpha {r[0][5]:.0f}..; need {need(r[0][1]):.0f}; feasible placements {len(ok)}')
            for x in ok[:5]: print('   ok',x)
            out[f'{dw}_{name}']=dict(best=[float(v) for v in r[0]],feasible=[[float(v) for v in x] for x in ok[:40]])
    json.dump(out,open(W+'fold_'+'_'.join(sys.argv[1:])+'.json','w'),indent=0)
