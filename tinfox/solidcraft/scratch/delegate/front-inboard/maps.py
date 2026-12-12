"""Occupancy about the FL roll axis (alpha from outboard toward up, s = x, r) for the inboard fold, at widening d per side.
Body-fixed parts from section.npz (HeadCradle excluded: the swan neck is being removed); roll stack moves with the axis,
housing ears and end-frame web stretch (their centre ends stay at |y| 7 / 0), centre parts stay. Front legs (FL+FR) from
section.npz world occupancy over all 701 configurations, each moved with its axis. Carrier-frame grids from rollspace_FL."""
import numpy as np, sys
W='scratch/delegate/front-inboard/'
d=np.load(W+'section.npz'); rs=np.load('scratch/delegate/harness-opus2/work/rollspace_FL.npz')
ab,sb,rb=rs['ab'],rs['sb'],rs['rb']; NA,NS,NR=len(ab)-1,len(sb)-1,len(rb)-1
STACK=('RollHousing','RollRetainer','FLrollfixed','FRrollfixed','VendorMotorF','MateFLRoll','MateFRRoll')
def grid(Y,Z,X):
    S=X; R=np.hypot(Y,Z); A=np.degrees(np.arctan2(Z,Y))
    k=(S>=sb[0])&(S<sb[-1])&(R<rb[-1])
    G=np.zeros((NA,NS,NR),bool)
    G[np.clip(np.digitize(A[k],ab)-1,0,NA-1),np.digitize(S[k],sb)-1,np.digitize(R[k],rb)-1]=True
    return G
import trimesh
NOSE=trimesh.sample.sample_surface(trimesh.load(W+'nose.stl'),400000)[0]
def body(dw,skip=('HeadCradle','LidarPuck','PrintBay','PrintBay (2)')):
    out={}
    for n in d['names']:
        if n in skip: continue
        P=d['b_'+n].astype(float); y=P[:,1].copy()
        if n.startswith(STACK):
            side=np.sign(np.median(y))
            # ears inboard of the barrel (|y|<24.5) stretch toward their fixed tips at |y| 7
            t=np.clip((side*y-7)/(24.5-7),0,1) if n.startswith('RollHousing') else 1.
            y=y+side*dw*t
        elif n=='EndFrame':
            y=y+dw*np.clip(y/25.,-1,1)
        out[n]=grid(y-(68+dw),P[:,2],P[:,0])
    out['Nose']=grid(NOSE[:,1]-(68+dw),NOSE[:,2],NOSE[:,0])     # N2b sensor bay + nose (scratch/sensor_bay/n2b/module.sc), fixed width
    return out
yb,zb,xb=d['yb'],d['zb'],d['xb']
I=np.argwhere(d['OCC']); yc=(yb[I[:,0]]+1); zc=(zb[I[:,1]]+1); xc=xb[I[:,2]]+2
It=np.argwhere(d['TUCK'])
def legs(dw,occ='OCC',side=0):
    I=np.argwhere(d[occ])
    if side: I=I[np.sign(yb[I[:,0]]+1)==side]
    yc=(yb[I[:,0]]+1); zc=(zb[I[:,1]]+1); xc=xb[I[:,2]]
    yc=yc+dw*np.sign(yc)
    G=np.zeros((NA,NS,NR),bool)
    for dx in (0.5,1.5,2.5,3.5): G|=grid(yc-(68+dw),zc,xc+dx)
    return G
if __name__=='__main__':
    for dw in (map(int,sys.argv[1:]) if len(sys.argv)>1 else (0,10,20,30)):
        B=body(dw); L=legs(dw,side=1); LR=legs(dw,side=-1); T=legs(dw,'TUCK',1); TR=legs(dw,'TUCK',-1)
        np.savez_compressed(W+f'maps_{dw}.npz',ab=ab,sb=sb,rb=rb,legs=L,legsR=LR,tuck=T,tuckR=TR,names=np.array(list(B)),**{'b_'+k:v for k,v in B.items()})
        print(dw,'done')
