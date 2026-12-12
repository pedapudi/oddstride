"""Derive a conservative camera placement from the private front leg poses."""
import json
from collections import defaultdict
from pathlib import Path
from math import asin,degrees
import numpy as np
from scipy.spatial import ConvexHull
from map_e import limb_shapes, states
from studio import HERE

Z_LENS=63.0
GROUND=-297.39429
TARGET=390.
TILT=degrees(asin((Z_LENS-GROUND)/TARGET))-29


def clip_edges(points, faces, limits):
    # Clipping an actual triangle against Y/Z planes avoids treating the empty
    # corners of a convex hull as occupied space.
    out=[]
    for p in points[faces]:
        for coord,bound,sign in limits:
            if len(p)==0:break
            q=np.roll(p,-1,axis=0)
            d=(p[:,coord]-bound)*sign
            ds=(q[:,coord]-bound)*sign
            hits=(d>=0)!=(ds>=0)
            new=[]
            for i in range(len(p)):
                if d[i]>=0:new.append(p[i])
                if hits[i]:new.append(p[i]+(q[i]-p[i])*d[i]/(d[i]-ds[i]))
            p=np.asarray(new)
        if len(p):out.append(p[:,0].max())
    return max(out,default=-999.)


def support():
    k,r,l=limb_shapes()
    parts=defaultdict(list)
    for n,(oid,v,f) in l.items():parts[oid].append(v)
    hulls={}
    for oid,v in parts.items():
        pts=np.vstack(v)
        g=ConvexHull(pts)
        hulls[oid]=(pts[g.vertices], g.simplices,pts)
    limit=((1,-75.5,1),(1,75.5,-1),(2,43.,1),(2,103.,-1))
    best={}
    for label,q in states(k,r):
        D=k.deltas(q)
        group='sweep' if isinstance(label,int) else label
        record=best.get(group,(-999.,None,None))
        for oid,(extreme,faces,source) in hulls.items():
            t=D[oid]
            v=extreme@t[:3,:3].T+t[:3,3]
            if (v[:,0].max()<=record[0] or v[:,1].min()>75.5 or v[:,1].max()<-75.5
                or v[:,2].min()>103 or v[:,2].max()<43):continue
            used=np.unique(faces)
            v2=source[used]@t[:3,:3].T+t[:3,3]
            f2=np.searchsorted(used,faces)
            tv=v2[f2]
            hit=(tv[:,:,1].min(1)<=75.5)&(tv[:,:,1].max(1)>=-75.5)&(tv[:,:,2].min(1)<=103)&(tv[:,:,2].max(1)>=43)
            support=clip_edges(v2,f2[hit],limit)
            if support>record[0]:record=(float(support),k.occ[oid],label)
        best[group]=record
    result=dict(tilt_deg=TILT,ground=GROUND,x_limits_mm=best,guarded_yz_slab=[-75.5,75.5,43,103])
    (HERE/'nose_a'/'camera_support.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result,flush=True)

if __name__=='__main__':support()
