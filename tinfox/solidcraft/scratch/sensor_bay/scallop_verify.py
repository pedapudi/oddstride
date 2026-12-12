"""Evaluate the two side-skin layouts against all four installed thighs."""
import json
import sys

import numpy as np

from check import CHORD, exact_bound, limb_shapes, shape
from map_e import states, thigh_meshes
from scallops import DEST, SCALLOPS, STEMS
from studio import HERE, h2, run
from verify_extended import fc, make_scene


def rear_thighs(kin):
    tree=json.loads((HERE/'limbs/tree.json').read_text())[-2]
    by_name={v:k for k,v in kin.occ.items()}
    names={}
    for component in tree['components']:
        for occ in component['occurrences']:
            if occ['name'] not in ('RL_thigh:1','RR_thigh:1'):
                continue
            for body in component['bodies']:
                if body.startswith(('Thigh','KneeStatorRing','RS02')):
                    names[body]=by_name[occ['name']]
    paths={n:DEST/f'thigh_{i}.stl' for i,n in enumerate(names)}
    missing={n:p for n,p in paths.items() if not p.exists()}
    if missing:
        recipe=DEST/'rear_export.json'
        recipe.write_text(json.dumps(dict(commands=[h2.cmd('file.export',path=str(p),bodies=[n],chord=CHORD)
                                                    for n,p in missing.items()])))
        run('scallop_thigh_export','run',recipe,'--in',HERE/'n2/tinfox.sc','--quiet')
    return {n:(o,*fc.read_stl(paths[n])) for n,o in names.items()}


def sweep(kin,refs,thighs,skins):
    meshes={}
    for part,s in skins.items():
        v,f=s.tessellate(CHORD,.08)
        meshes[part]=(np.array([p.toTuple() for p in v]),np.array(f,dtype=np.int32))
    scene=make_scene(kin,meshes,thighs)
    sizes=len(meshes)
    result={};contacts=0
    for pose,angles in states(kin,refs):
        transforms=kin.deltas(angles)
        stage='698 sweep' if isinstance(pose,int) else pose
        pairs=[]
        for i in range(sizes,len(scene.names)):
            t=transforms[scene.occ[i]]
            lo,hi=scene.aabb(i,t)
            gap=np.linalg.norm(np.maximum(0,np.maximum(lo-scene.hi[:sizes],scene.lo[:sizes]-hi)),axis=1)
            pairs.extend((d,i,j,t) for j,d in enumerate(gap))
        best=(float('inf'),)
        for lower,i,j,t in sorted(pairs,key=lambda x:x[0]):
            if lower>best[0]:break
            gap,points=scene.pair(i,j,t,np.eye(4))
            if gap<best[0]:
                best=(gap,scene.names[i],scene.names[j],pose,points)
                if gap==0:break
        if result.get(stage,(float('inf'),))[0]>best[0]:result[stage]=best
        contacts+=best[0]==0
    return result,contacts


def verify(names):
    kin,refs,limbs=limb_shapes()
    thighs={**thigh_meshes(kin,limbs),**rear_thighs(kin)}
    for n in names:
        folder=HERE/n
        skins={part:shape(folder/f'{part}.step') for part in STEMS}
        # The legacy handling load acts at the crown shoulder strip within
        # |Y| 7–67 mm. The outside panel tooling never reaches this section.
        baseline=json.loads((HERE.parents[1]/'build/chassis_d_upper_release/crown-section-check.json').read_text())['before']
        result,contacts=sweep(kin,refs,thighs,skins)
        data=dict(thigh_clearance_mm=result,poses_with_contact=contacts,
                  crown_handling_reference=baseline,section_load_N=40.,
                  printed_side_minimum_nominal_mm=2.4-.63-.05,
                  assembly_sha256=fc.sha(folder/'tinfox.sc'))
        (folder/'clearance.json').write_text(json.dumps(data,indent=2)+'\n')
        print(n,result,contacts,flush=True)


if __name__=='__main__':
    verify(sys.argv[1:] or SCALLOPS)
