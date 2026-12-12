"""Finish the new cable aperture and retained or relocated service lands."""
import json
from pathlib import Path
import sys

from check import exact_bound, intersection_volume, shape
from extended import step
from geometry import box, cylinder
from n2b import DEST
from studio import HERE, ROOT


def clean_part(s,name):
    solid=sorted(s.Solids(),key=lambda v:-v.Volume())
    if len(solid)>1 and sum(v.Volume() for v in solid[1:])>1.:
        raise ValueError(f'{name} changed connectivity')
    return solid[0].clean()


DOOR_X=(50.,62.)
DOOR_Z=41.7
JAMB_Y=75.5


def door_joint(part,name):
    result=part
    for x in DOOR_X:
        if name=='Crown':
            land=box(x-3.7,68.7,38.5,7.4,JAMB_Y-68.7,7.7)
            hole=cylinder(x,70.,DOOR_Z,1.25,5.7,(0,1,0))
        else:
            land=box(x-3.7,JAMB_Y,38.5,7.4,5.5,6.7)
            hole=cylinder(x,JAMB_Y-.1,DOOR_Z,1.7,8.,(0,1,0))
        result=result.fuse(land).cut(hole)
    return result


def finish():
    reserve=shape(DEST/'CableReserve.step')
    pilot=cylinder(93.8,-66.2,41.1,1.65,4.,(1,0,0))
    report={}
    for n in ('Crown','Pan','AccessDoor'):
        target=DEST/f'{n}.step'
        source=DEST/f'{n}_relief.step'
        if not source.exists():source.write_bytes(target.read_bytes())
        before=shape(source)
        after=before.cut(reserve)
        if n=='Crown':after=after.cut(pilot)
        if n in ('Crown','AccessDoor'):after=door_joint(after,n)
        after=clean_part(after,n)
        step(n,after,DEST)
        report[n]=dict(volume_delta_mm3=after.Volume()-before.Volume(),
                       cable_reserve_overlap_mm3=intersection_volume(reserve,after))
    for i,x in enumerate(DOOR_X,1):
        screw=cylinder(x,73.4,DOOR_Z,1.5,7.7,(0,1,0)).fuse(
            cylinder(x,81.0,DOOR_Z,2.75,3.,(0,1,0))).clean()
        step(f'DoorScrew{i}',screw,DEST)
    # Published holding section is inside the affected side surfaces.
    base=shape(HERE/'scallops/CrownRef.step')
    current=shape(DEST/'Crown.step')
    region=box(68.79,7.,42.5,1.80,60.,5.5)
    ref_strip=base.intersect(region)
    new_strip=current.intersect(region)
    reference=ref_strip.Volume()
    present=new_strip.Volume()
    report['handling_section']=dict(reference_volume_mm3=reference,revised_volume_mm3=present,
        geometry_delta_mm3=ref_strip.cut(new_strip).Volume(),
        stress_mpa=21.8088019435,allowable_mpa=27.)
    report['door_jamb']=dict(aft_fasteners='original lands',forward_m3_x_mm=DOOR_X,
                             forward_m3_z_mm=DOOR_Z,seating_plane_y_mm=JAMB_Y)
    (DEST/'features.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report,flush=True)


if __name__=='__main__':finish()
