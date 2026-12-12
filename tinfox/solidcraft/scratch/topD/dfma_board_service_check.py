"""Continuous straight board service paths against non-guide hardware."""
import json
import math
import sys
import numpy as np
import fcl

from pan_verify import native_data,geometry
from study import HERE

PARTS=("DfmaBoardCore","DfmaBoardLogic","DfmaBoardPower",
       "DfmaBoardFront","DfmaBoardRear","DfmaBridge","DfmaHead",
       "DfmaBay","DfmaBayLid","DfmaUpper","DfmaPan","DfmaHat","DfmaClosure")
TESTS=(
    ("DfmaBoardCore",(0,136,0),("DfmaUpper",)),
    ("DfmaBoardLogic",(0,132,0),("DfmaUpper",)),
    ("DfmaBoardPower",(0,0,100),("DfmaBayLid",)),
    ("DfmaBoardFront",(0,0,-52),("DfmaPan",)),
    ("DfmaBoardRear",(0,0,-52),("DfmaPan",)),
)

def run():
    meshes={}
    for n in PARTS:
        v,f=native_data(n)
        meshes[n]=(v.min(axis=0),v.max(axis=0),fcl.CollisionObject(geometry(v,f)))
    data={}
    for name,delta,omit in TESTS:
        d=np.array(delta,float)
        lo,hi,part=meshes[name]
        spanlo=np.minimum(lo,lo+d)
        spanhi=np.maximum(hi,hi+d)
        obstacles={n:o for n,(a,b,o) in meshes.items()
                   if n not in (*omit,name) and np.all(spanhi>=a-3) and np.all(spanlo<=b+3)}
        hits=[]
        gaps=[]
        for other,ob in obstacles.items():
            def dist(t):
                part.setTranslation(t*d)
                return max(0.,fcl.distance(part,ob,fcl.DistanceRequest(),fcl.DistanceResult()))-.09
            a,b=dist(0),dist(1)
            scale=float(np.linalg.norm(d))
            tasks=[(0,1,a,b)]
            bound=math.inf
            sample=min(a,b)
            while tasks:
                l,h,x,y=tasks.pop()
                k=min(x,y,(x+y-(h-l)*scale)/2)
                if sample<0 or k>=.75 or (h-l)*scale<=.10:
                    bound=min(bound,k)
                    continue
                m=(l+h)/2
                z=dist(m)
                sample=min(sample,z)
                tasks.extend(((l,m,x,z),(m,h,z,y)))
            if sample<0:
                hits.append(other)
            else:
                gaps.append([other,bound])
        part.setTranslation(np.zeros(3))
        data[name]={"service_vector_mm":delta,"cover_removed":omit,"surface_contacts":hits,
                    "lower_bounds_mm":sorted(gaps,key=lambda r:r[1])}
    (HERE/"DfmaBoardServicePaths.json").write_text(json.dumps(data,indent=1)+"\n")
    print({n:(r["surface_contacts"],r["lower_bounds_mm"][:2]) for n,r in data.items()})

if __name__=="__main__":
    run()
