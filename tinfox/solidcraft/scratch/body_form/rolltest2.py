import numpy as np, fcl, cadquery as cq
from common import *
import fastcheck as fc
kin, meshes = kinematics()
s=cq.importers.importStep(str(ROOT/'build/step/chassis_d_end_frame.step')).val()
v,f=s.tessellate(.05,.1); V=np.array([p.toTuple() for p in v]); F=np.array(f,dtype=np.int32)
ef=fcl.CollisionObject(fc.K.bvh(V,F))
sel={n:(o,fcl.CollisionObject(fc.K.bvh(Vv,Ff))) for n,(o,Vv,Ff) in meshes.items() if kin.occ[o].startswith('FL_') and ('Thigh' in n)}
for roll in list(range(0,63,6))+[62,-30,-62]:
    D=kin.deltas({'FL':kin.sc_values('FL',(roll,80,-150))})
    out=[]
    for n,(o,ob) in sel.items():
        T=D[o]; ob.setTransform(fcl.Transform(T[:3,:3],T[:3,3]))
        r=fcl.DistanceResult(); d=fcl.distance(ef,ob,fcl.DistanceRequest(True),r); out.append((round(d,2),n,np.round(r.nearest_points[0],1).tolist()))
    print(roll,sorted(out)[:2])
