"""Recheck the report 13 service approaches with the private nose and skins."""
import json
import os
from pathlib import Path
import sys

import numpy as np

from check import CHORD, shape
from studio import HERE, ROOT


os.environ['CABLE_DESIGN']='window'
os.environ['TINFOX_STOCK_KNEE_PORTS']='1'
sys.path[:0]=[str(ROOT/'build/chassis_d_upper_release'),str(ROOT/'scratch/topD/port_harness')]
from service_check import access, knee_draw
from grip import DRIVES, inspect, prepare
from logic_approach import shapes, straight
from release_report import approach
from route import installed_segments, poses, static, LEGS
from motion_check import signed_gap


def prohibit_external_writes(event,args):
    if event=='open' and isinstance(args[0],(str,bytes)) and args[2] & (os.O_WRONLY|os.O_RDWR|os.O_CREAT):
        path=Path(os.fsdecode(args[0])).resolve()
        if not path.is_relative_to(HERE):
            raise RuntimeError(f'Unexpected harness checker write to {path}')
    if event=='subprocess.Popen':
        raise RuntimeError('The harness check must use its cached geometry')


def mesh(path):
    v,f=shape(path).tessellate(.09,.1)
    return 0,np.array([p.toTuple() for p in v]),np.array(f,dtype=np.int32)


def variant_world(world,name):
    skins=HERE/name
    fixed=skins if name=='n2b' else HERE/'n2'
    outputs=dict(world)
    for n in ('HeadCradle','SensorFascia','OpticsCarrier','PrintBay','PrintBay (2)','LidarPuck'):
        outputs.pop(n,None)
    for target,file in [('CrownWithTail','Crown'),('CrownWithTail (2)','AccessDoor'),('ExtendedPan','Pan')]:
        path=skins/f'{file}.step'
        if not path.exists() and name=='n2b':path=HERE/'scallop_two'/path.name
        outputs[target]=mesh(path)
    for n in ('NoseLid','RoundedShell','SensorBracket','Neck','Camera','CameraClamp','Fascia','UsbReserve','CableClip'):
        path=fixed/f'{n}.step'
        if path.exists():outputs[n]=mesh(path)
    return outputs


def check(name):
    kin,refs,raw=installed_segments()
    shared,plugs=prepare(kin,raw)
    w=shared if name=='scallops' else variant_world(shared,name)
    if name=='n2b':
        from n2b_cable import fixed_runs
        access.static_segments=fixed_runs
    runs=access.static_segments(kin)
    data={}
    for label,q in (next(poses(kin,refs,False)),('Service',{leg:(0.,60.,-110.) for leg in LEGS})):
        D,scene,assigned=access.body_scene(kin,w,q,plugs)
        floor=min(b.a[2] for b in scene if b.n.startswith('Foot')) if label=='Stand0' else None
        shoulders={p.name:inspect(p,kin,q,scene,assigned,floor,seated=True) for p in plugs if p.name in DRIVES}
        cams={p.name:p for p in plugs if p.family=='logic'}
        rows={}
        for p in plugs:
            others=scene+[part for n,bodies in shoulders.items() if n!=p.name for part in bodies]
            low=np.array([o.a for o in others]);high=np.array([o.b for o in others])
            if p.family=='outlet':
                rows[p.name]=dict(access='Open',pcb_gap_mm=.35)
                continue
            row=access.inspect_one(p,D,others,assigned,(low,high,low.min(0),high.max(0),floor))
            if p.name[-5:-1]=='Knee':
                row['tail_draw']=knee_draw(p,kin,q,D,others,runs,row['options'])
            if p.name in DRIVES:
                row['shoulder_tool']=inspect(p,kin,q,others,assigned,floor)
            if p.family=='logic':
                n=int(p.name[-1]);side=1. if n<=2 else -1.
                _,trials,_,_=shapes(p,side,cams['LogicCAN1' if side>0 else 'LogicCAN4']) if n in (2,3) else straight(p,side)
                baseline_logic=next(s.name for s in runs if s.leg==p.leg and s.start=='LogicHeader')
                changed={'RoundedShell','NoseLid','SensorBracket','Neck','Camera','CameraClamp','Fascia','ExtendedPan'}
                hits=set(row['stroke_obstacles'])
                for stage,clip in trials:
                    for body in others:
                        if body.n not in changed or body.n==baseline_logic:continue
                        if np.any(body.a>clip.b+.09) or np.any(body.b<clip.a-.09):continue
                        if signed_gap(clip,body)<.09:hits.add(body.n)
                tag='A' if not hits else 'B' if hits=={'CrownWithTail'} else 'Open'
                rows[p.name]=dict(access=tag,hits=sorted(hits))
            else:
                tag,detail=approach(row)
                rows[p.name]=dict(access=tag,choice=detail,stroke=row['stroke_obstacles'],
                                  options=row['options'],shoulder_tool=row.get('shoulder_tool'))
        data[label]=rows
        print(name,label,{n:r['access'] for n,r in rows.items()},flush=True)
    overall={p.name:min((data[l][p.name]['access'] for l in data),key=('A','B','Open').index) for p in plugs}
    (HERE/name/'access.json').write_text(json.dumps(dict(overall=overall,poses=data),indent=2)+'\n')


if __name__=='__main__':
    sys.addaudithook(prohibit_external_writes)
    for v in sys.argv[1:]:check(v)
