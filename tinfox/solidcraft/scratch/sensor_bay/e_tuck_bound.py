"""Certify the full-roll interval at the tucked pitch pose."""
import json
from math import radians
import sys

import numpy as np

from verify_extended import CHORD, HERE, LAYOUT, fc, limb_shapes, make_scene, thigh_meshes


def run(name='e'):
    k,refs,limbs=limb_shapes()
    folder=HERE/name
    if name=='round':
        from round_bay import usb_elbow
        names=('RoundedShell','RoundedLid','Fascia','Camera','Bracket','LidarPuck')
        prefix,usb='world',usb_elbow()
    else:
        names=('PrintBay','Lid','Fascia','Bracket','Camera','LidarPuck')
        prefix,usb='fixed',LAYOUT[name].usb
    fixed={n:fc.read_stl(folder/f'{prefix}_{i}.stl') for i,n in enumerate(names)}
    v,f=usb.tessellate(CHORD,.08)
    fixed['USB reserve']=(np.array([x.toTuple() for x in v]),np.asarray(f))
    moving=thigh_meshes(k,limbs)
    scene=make_scene(k,fixed,moving)
    count=len(fixed)
    def transform(angle):
        return k.deltas({l:k.sc_values(l,(angle,refs['Tuck'][l+'_hip'],refs['Tuck'][l+'_knee'])) for l in k.legs})
    normal=transform(0)
    radius=0.
    for oid,v,f in moving.values():
        t=normal[oid]
        w=v@t[:3,:3].T+t[:3,3]
        centre=np.asarray(k.J[k.occ[oid][:2]+'_roll']['origin'])
        radius=max(radius,np.linalg.norm(w[:,1:]-centre[1:],axis=1).max())
    identity=np.eye(4)
    def distance(angle):
        tt=transform(angle)
        candidate=[]
        for i in range(count,len(scene.names)):
            t=tt[scene.occ[i]]
            lo,hi=scene.aabb(i,t)
            d=np.linalg.norm(np.maximum(0,np.maximum(lo-scene.hi[:count],scene.lo[:count]-hi)),axis=1)
            candidate.extend((value,i,j,t) for j,value in enumerate(d))
        best=np.inf
        for delta,i,j,t in sorted(candidate,key=lambda row:row[0]):
            if delta>best:
                break
            best=min(best,scene.pair(i,j,t,identity)[0])
        return float(best)
    measurements={a:distance(a) for a in (-62.,62.)}
    intervals=[(-62.,62.)]
    bounds=[]
    while intervals:
        a,b=intervals.pop()
        lower=min(measurements[a],measurements[b])-.5*radius*radians(b-a)-2*CHORD
        lower=max(lower,.5*(measurements[a]+measurements[b]-radius*radians(b-a))-2*CHORD)
        if lower>=4.90:
            bounds.append(lower)
            continue
        if min(measurements[a],measurements[b])-2*CHORD<4.90:
            raise ValueError(f'Tuck interval falls below clearance at {a} or {b}')
        m=(a+b)/2
        measurements[m]=distance(m)
        intervals.extend(((a,m),(m,b)))
    summary=dict(angle_interval_deg=[-62,62],samples=len(measurements),guarded_min_mm=min(bounds),
                 min_sample_mm=min(measurements.values()),motion_radius_mm=radius)
    path=folder/'checks.json'
    result=json.loads(path.read_text())
    result['continuous_tuck_roll']=summary
    path.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(summary),flush=True)


if __name__=='__main__':
    run(sys.argv[1] if len(sys.argv)>1 else 'e')
