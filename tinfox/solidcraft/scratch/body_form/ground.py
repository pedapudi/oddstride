import numpy as np
from common import *
kin,m=kinematics()
lab,q=next(poses(kin)); D=kin.deltas(q)
zmin=1e9; xs=[]
for n,(o,V,F) in m.items():
    T=D[o]; Q=V@T[:3,:3].T+T[:3,3]
    if Q[:,2].min()<zmin: zmin=Q[:,2].min(); w=(n,Q[Q[:,2].argmin()])
    if kin.occ[o].startswith('F'): xs.append(Q[:,0].max())
print('standing ground Z',zmin,w,' front leg max X standing',max(xs))
for z0 in (60,80,100,120):
    best=-1e9
    for n,(o,V,F) in m.items():
        if not kin.occ[o].startswith('F'): continue
        T=D[o]; Q=V@T[:3,:3].T+T[:3,3]; k=Q[:,2]>z0
        if k.any(): best=max(best,Q[k,0].max())
    print('front leg max X above Z',z0,best)
