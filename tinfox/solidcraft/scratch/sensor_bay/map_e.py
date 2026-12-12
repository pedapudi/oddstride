"""Map thigh occupancy before defining the extended front wall."""
import json
from collections import defaultdict

import numpy as np

from check import HERE, ROOT, limb_shapes

POSES = ROOT / 'scratch/sweepD/joint_range.json'


def states(kin, references):
    yield 'standing', {leg:kin.sc_values(leg,(0,references['Stand'][leg+'_hip'],references['Stand'][leg+'_knee'])) for leg in kin.legs}
    for angle in (-62,62):
        yield f'tuck {angle:+}', {leg:kin.sc_values(leg,(angle,references['Tuck'][leg+'_hip'],references['Tuck'][leg+'_knee'])) for leg in kin.legs}
    for i,row in enumerate(json.loads(POSES.read_text())['poses']):
        yield i,{leg:kin.clamp(leg,kin.sc_values(leg,row['joints_deg'][leg]))[0] for leg in kin.legs}


def thigh_meshes(kin, limbs):
    return {n:(o,v,f) for n,(o,v,f) in limbs.items()
            if kin.occ[o].split(':')[0].endswith('_thigh')
            and n.startswith(('Thigh','KneeStatorRing','RS02'))}


def map_points(kin, refs, limbs):
    meshes = thigh_meshes(kin,limbs)
    profiles = {'wide ledge': (0,97.4,97,112), 'wide under-lid':(0,97.4,103.8,112),
                'camera':(-65,65,72.5,107.5), 'side USB':(65,90,72.5,107.5),
                'central band':(-50,50,58,107), 'side shoulders':(67,97.4,60,112)}
    result = defaultdict(dict)
    for label,q in states(kin,refs):
        group = 'sweep' if isinstance(label,int) else label
        deltas = kin.deltas(q)
        for name,(oid,vertices,faces) in meshes.items():
            t=deltas[oid]
            p=vertices@t[:3,:3].T+t[:3,3]
            # All exported vertices are in body frame. Consider each side of
            # the rolls, since even symmetric shell pairs can move differently.
            for field,(ylo,yhi,zlo,zhi) in profiles.items():
                for pad in (0,5):
                    for sign in (1,-1):
                        y=p[:,1]*sign
                        mask=(y>=ylo-pad)&(y<=yhi+pad)&(p[:,2]>=zlo-pad)&(p[:,2]<=zhi+pad)
                        if not mask.any():continue
                        target=p[mask]
                        k=f'{field} {pad}'
                        value=[float(target[:,0].min()), name,label,target[target[:,0].argmin()].tolist()]
                        if k not in result[group] or value[0]<result[group][k][0]:
                            result[group][k]=value
    return dict(result)


if __name__=='__main__':
    k,r,m=limb_shapes()
    result=map_points(k,r,m)
    (HERE/'e_free_space_map.json').write_text(json.dumps(result,indent=2)+'\n')
    for group, fields in result.items():
        print(group,{k:(round(v[0],2),v[2],[round(t,1) for t in v[3]]) for k,v in fields.items()},flush=True)
