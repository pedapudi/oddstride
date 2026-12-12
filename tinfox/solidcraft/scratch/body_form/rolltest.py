import numpy as np
from common import *
kin, meshes = kinematics()
sel={n:(o,V) for n,(o,V,F) in meshes.items() if kin.occ[o].startswith('FL_')}
for roll in range(0,63,6):
    q={'FL':kin.sc_values('FL',(roll,80,-150))}; D=kin.deltas(q)
    best=[]
    for n,(o,V) in sel.items():
        T=D[o]; Q=V@T[:3,:3].T+T[:3,3]
        k=(Q[:,0]>130)&(Q[:,0]<146)
        if not k.any(): continue
        P=Q[k]; # distance to the flange box Y 25..97, Z 40..49.3
        dy=np.maximum(0,np.maximum(25-P[:,1],P[:,1]-97)); dz=np.maximum(0,np.maximum(40-P[:,2],P[:,2]-49.3))
        d=np.hypot(dy,dz); best.append((round(float(d.min()),1),n))
    print(roll, sorted(best)[:2])
