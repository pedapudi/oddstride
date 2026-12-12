"""Private assembly clearance screens for the nose, support, and camera."""
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from math import radians
import json
import sys
import numpy as np
import fcl

from check import CHORD,exact_bound,intersection_volume,object_for,shape,wedge
from extended import LAYOUT
from map_e import limb_shapes,states
from nose import CAM_X,CAM_Z,TILT,NAMES,HERE,SEAT,box
from round_verify import board_clearance
from studio import h2,run
from verify_extended import fc


def objects(grouped):
    by_occ=defaultdict(list)
    for body,(o,v,f) in grouped.items():by_occ[o].append((v,f))
    result={}
    for o,parts in by_occ.items():
        vertices=[];faces=[];shift=0
        for v,f in parts:
            vertices.append(v);faces.append(f+shift);shift+=len(v)
        v=np.vstack(vertices);f=np.vstack(faces)
        lo,hi=np.min(v,axis=0),np.max(v,axis=0)
        corners=np.array([[x,y,z] for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])])
        result[o]=(fcl.CollisionObject(fc.K.bvh(v,f)),corners)
    return result


def sweep(kin,refs,limbs,bodies,groups=None):
    moving=objects(limbs)
    fixed={n:(object_for(s),np.reshape(exact_bound(s),(2,3))) for n,s in bodies.items()}
    if groups is None:
        groups={'nose':['NoseLid','SensorBracket'],'neck':['Neck','Camera','CameraClamp','Fascia','USB']}
    minima={label:{} for label in groups}
    pose_failures={label:0 for label in groups}
    for label,q in states(kin,refs):
        stage='698 sweep' if isinstance(label,int) else label
        D=kin.deltas(q)
        candidates={g:[] for g in groups}
        for oid,(obj,corners) in moving.items():
            t=D[oid];pos=corners@t[:3,:3].T+t[:3,3]
            a,b=pos.min(0),pos.max(0)
            obj.setTransform(fcl.Transform(t[:3,:3],t[:3,3]))
            for g,names in groups.items():
                for n in names:
                    lookup,(lo,hi)=fixed[n]
                    lb=np.linalg.norm(np.maximum(0,np.maximum(a-hi,lo-b)))
                    candidates[g].append((lb,n,oid,obj,lookup))
        for g,pairs in candidates.items():
            best=(float('inf'),)
            for lb,n,oid,mover,fix in sorted(pairs,key=lambda v:v[0]):
                if lb>best[0]:break
                value,points=fc.K.dist(mover,fix)
                if value<best[0]:
                    best=(value,n,kin.occ[oid],label,None if value==0 else np.round(points.nearest_points,3).tolist())
                    if value==0:break
            if minima[g].get(stage,(float('inf'),))[0]>best[0]:minima[g][stage]=best
            if best[0]<5.25:pose_failures[g]+=1
    return minima,pose_failures


def fixed_shapes():
    folder=HERE/'nose_a'
    source=HERE/'round/tinfox.sc'
    names=['EndFrame','RollHousing','RollHousing (2)','RollRetainer','RollRetainer (2)','CrownWithTail']
    files={n:folder/f'fixed_{i}.step' for i,n in enumerate(names)}
    todo=[h2.cmd('file.export',path=str(p),bodies=[n]) for n,p in files.items() if not p.exists()]
    if todo:
        recipe=folder/'fixed_export.json';recipe.write_text(json.dumps(dict(commands=todo)))
        run('nose_fixed_export','run',recipe,'--in',source,'--quiet')
    return {n:shape(p) for n,p in files.items()}


def verify(n,kin,refs,limbs,fixtures):
    folder=HERE/n
    names=('NoseLid','SensorBracket','Neck','Camera','CameraClamp','Fascia')
    parts={t:shape(folder/f'{t}.step') for t in names}
    parts['USB']=box(-24.,50.,-7.,14.,20.,14.).rotate((0,0,0),(0,1,0),TILT).translate((CAM_X,0,CAM_Z))
    clear={}
    for name,p in parts.items():
        clear[name]={n:(q.distance(p),intersection_volume(q,p)) for n,q in fixtures.items()}
    roll_gap={n:tuple(p.distance(wedge(i)) for i in (-1,1)) for n,p in parts.items()}
    internal={f'{a}/{b}':intersection_volume(parts[a],parts[b]) for a,b in
              [('NoseLid','SensorBracket'),('NoseLid','Neck'),('Neck','SensorBracket'),('Neck','CameraClamp'),
               ('Camera','CameraClamp'),('Camera','Fascia')]}
    motion,counts=sweep(kin,refs,limbs,parts)
    record=json.loads((folder/'numbers.json').read_text())
    _,standing=next(iter(states(kin,refs)))
    transforms=kin.deltas(standing)
    foremost=max(float(np.max(v@transforms[o][0,:3]+transforms[o][0,3])) for o,v,f in limbs.values())
    toe=max(float(np.max(v@transforms[o][0,:3]+transforms[o][0,3])) for body,(o,v,f) in limbs.items() if body.startswith('Foot'))
    record['standing_camera_view']=dict(leg_foremost_x_mm=foremost,front_toe_x_mm=toe,
                             ground_ahead_of_toes_mm=record['camera_neck']['standing_ground_x_mm']-toe,
                             roll_or_leg_occlusion=foremost>=CAM_X,nearest_ground_slant_mm=390.,
                             horizontal_fov_degrees=87.,vertical_fov_degrees=58.)
    record['board_rack_gaps_mm']=board_clearance({'nose cover':parts['NoseLid']})
    record['lidar_seat_to_cover_mm']=SEAT-exact_bound(parts['NoseLid'])[5]
    record.update(fixed_structure_mm_and_overlap_mm3=clear,roll_sector_mm=roll_gap,motion=motion,
                  pose_failures_below_5_25=counts,new_component_overlap_mm3=internal,
                  assembly_sha256=fc.sha(folder/'tinfox.sc'))
    (folder/'checks.json').write_text(json.dumps(record,indent=2)+'\n')
    print(n,'motion',motion,'internal',internal,'fixed',min((d,i,b,x) for i,v in clear.items() for b,(d,x) in v.items()),flush=True)


if __name__=='__main__':
    k,r,l=limb_shapes();fix=fixed_shapes()
    for n in sys.argv[1:] or NAMES:verify(n,k,r,l,fix)
