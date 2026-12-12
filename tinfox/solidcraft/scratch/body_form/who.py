import numpy as np, sys
from common import *
kin, meshes = kinematics()
car=[o for o in kin.occ if kin.occ[o]=='FL_carrier:1'][0]
sel={n:(o,V) for n,(o,V,F) in meshes.items() if kin.occ[o].startswith('FL_')}
s0,s1,r0,r1,a0,a1=[float(v) for v in sys.argv[1:7]]
hits={}
for lab,q in poses(kin):
    D=kin.deltas(q); Tc=D[car]
    for n,(o,V) in sel.items():
        T=D[o]; Q=V@T[:3,:3].T+T[:3,3]; Pc=(Q-Tc[:3,3])@Tc[:3,:3]
        u=Pc[:,1]-68; v=Pc[:,2]; r=np.hypot(u,v); a=np.degrees(np.arctan2(v,u))
        k=(Pc[:,0]>=s0)&(Pc[:,0]<=s1)&(r>=r0)&(r<=r1)&(a>=a0)&(a<=a1)
        if k.any():
            hits.setdefault(n,[]).append((lab,round(float(a[k].max()),1), [round(float(x),1) for x in q['FL']]))
for n,l in hits.items(): print(n,len(l),l[:4], max(l,key=lambda t:t[1]))
