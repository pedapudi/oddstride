"""Audit the original puller and jaw paths against N2b geometry."""
from dataclasses import replace
import json
from functools import lru_cache
import sys

import numpy as np

from check import shape
from n2b import DEST
from scallop_access import (access, approach, DRIVES, inspect, installed_segments, LEGS,
                            poses, prepare, prohibit_external_writes, static, variant_world)
from route import endpoints, station_samples


TARGETS={'MateFLHip2','MateFRHip2','MateFRRoll1'}


def show_path(revised=False):
    k,r,raw=installed_segments()
    prepared,plugs=prepare(k,raw)
    if revised:
        from n2b_cable import fixed_runs
        access.static_segments=fixed_runs
    runs=access.static_segments(k)
    for s in runs:
        if s.leg=='FR' and (s.start=='Comb2' or s.end=='Comb2'):
            print(s.name,s.envelope_diameter,s.required_radius,station_samples(s.sections)[::5].round(2).tolist(),flush=True)
    for label,q in (next(poses(k,r,False)),('Service',{leg:(0.,60.,-110.) for leg in LEGS})):
        D,scene,assigned=access.body_scene(k,variant_world(prepared,'n2b'),q,plugs)
        floor=min(b.a[2] for b in scene if b.n.startswith('Foot')) if label=='Stand0' else None
        shoulders={p.name:inspect(p,k,q,scene,assigned,floor,seated=True) for p in plugs if p.name in DRIVES}
        for p in plugs:
            if p.name not in TARGETS:continue
            others=scene+[part for n,bodies in shoulders.items() if n!=p.name for part in bodies]
            low=np.array([o.a for o in others]);high=np.array([o.b for o in others])
            row=access.inspect_one(p,D,others,assigned,(low,high,low.min(0),high.max(0),floor))
            match={m['method']+str(m['entry'])+str(m['pinch_axis']):m['obstacles'] for m in row['paths']}
            row['obstacle_sets']=sorted(match.items(),key=lambda t:len(t[1]))
            if p.name in DRIVES:row['shoulder_tool']=inspect(p,k,q,others,assigned,floor)
            if p.name=='MateFRRoll1':
                T=D.get(p.group,np.eye(4));face=T[:3,:3]@p.face+T[:3,3];basis=T[:3,:3]@p.axes
                tag,i,sign,axis,pieces=next(x for x in access.service_tools(p) if x[:4]==('side -tangent',1,-1,1))
                row['puller_sweep']=[dict(label=label,lo=lo.tolist(),hi=hi.tolist(),
                                          face=face.tolist(),basis=basis.tolist(),stroke=p.stroke)
                                     for label,lo,hi in pieces]
            print(label,p.name,approach(row),row['obstacle_sets'][:8],row.get('shoulder_tool',{}).get('hits'),flush=True)
            (DEST/f'{label}_{p.name}.json').write_text(json.dumps(row,indent=2)+'\n')


def cable_witness():
    k,r,raw=installed_segments()
    prepared,plugs=prepare(k,raw)
    s=next(s for s in static(k) if s.name=='FRComb2ToRollFixed')
    for label,q in (next(poses(k,r,False)),('Service',{leg:(0.,60.,-110.) for leg in LEGS})):
        data=json.loads((DEST/f'{label}_MateFRRoll1.json').read_text())
        _,scene,_=access.body_scene(k,prepared,q,plugs)
        wire=next(b for b in scene if b.n==s.name)
        pts=station_samples(s.sections)@wire.t[:3,:3].T+wire.t[:3,3]
        print(label,'cable frame',wire.t.tolist(),flush=True)
        for clip in data['puller_sweep']:
            lo=np.array(clip['lo']);hi=np.array(clip['hi']);lo[1]-=300.;hi[0]+=clip['stroke']
            frame=np.array(clip['basis']);face=np.array(clip['face'])
            q=(pts-face)@frame
            d=np.linalg.norm(np.maximum(0.,np.maximum(lo-q,q-hi)),axis=1)
            hits=access.box_contacts(lo,hi,frame,face,[wire],np.array([wire.a]),np.array([wire.b]),set(),margin=.09)
            print(clip['label'],min(d),pts[d.argmin()],q[d.argmin()],hits,flush=True)
    print('components',[(type(section).__name__,getattr(section,'radius',None),endpoints((section,))) for section in s.sections],flush=True)


if __name__=='__main__':
    sys.addaudithook(prohibit_external_writes)
    if len(sys.argv)>1 and sys.argv[1]=='witness':cable_witness()
    else:show_path(len(sys.argv)>1 and sys.argv[1]=='revised')
