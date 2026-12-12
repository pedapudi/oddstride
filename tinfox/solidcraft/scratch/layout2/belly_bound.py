"""Conservative longitudinal bound from native leg tessellation in two guard strips."""
from model import D
from pathlib import Path
import numpy as np

zone = ((-40,40,-88,-51),(-45,45,-77,-61))
extrema=[{} for _ in zone]
name=""
first=0
count=0
vertices=[]
faces=[]
def collect():
    if not name.startswith(("Carrier","Thigh","Roll")) or not faces:
        return
    triangles=np.asarray(vertices)[np.asarray(faces)-first-1,:]
    low,high=triangles.min(axis=1),triangles.max(axis=1)
    for (y0,y1,z0,z1),dest in zip(zone,extrema):
        through=(low[:,1]<=y1)&(high[:,1]>=y0)&(low[:,2]<=z1)&(high[:,2]>=z0)
        if through.any():
            dest[name]=(float(low[through,0].min()),float(high[through,0].max()))
with (D / "static_belly.obj").open() as f:
    for line in f:
        if line.startswith("o "):
            collect()
            name=line[2:].strip()
            first=count
            vertices=[]
            faces=[]
        elif line.startswith("v "):
            count+=1
            vertices.append(tuple(map(float,line.split()[1:])))
        elif line.startswith("f ") and name.startswith(("Carrier","Thigh","Roll")):
            faces.append(tuple(int(part.split("/")[0]) for part in line.split()[1:]))
    collect()
for i,result in enumerate(extrema):
    print(i,sorted([(k,*v) for k,v in result.items() if v[1]>0],key=lambda x:x[1])[:20])
