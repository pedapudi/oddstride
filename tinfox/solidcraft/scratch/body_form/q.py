import numpy as np, sys
from sweptdist import swept
RY=float(sys.argv[1]); pts=np.array(eval(sys.argv[2]),float)
for p,d in zip(pts,swept(pts,ry=RY)): print(p,round(float(d),2))
