from common import *
import time
t=time.time(); kin,m=kinematics(); print(len(m),'meshes',time.time()-t)
print(sorted({kin.occ[o] for o,_,_ in m.values()}))
