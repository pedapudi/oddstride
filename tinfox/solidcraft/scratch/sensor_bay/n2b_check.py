"""Check the N2b nose, camera and modified upper-route parts in their posed frames."""
import json
from math import sqrt

import numpy as np

from check import exact_bound, intersection_volume, shape, wedge
from extended import SCAN
from map_e import limb_shapes, states, thigh_meshes
from n2b import DEST, GROUND, LENS_X, LENS_Z, P, RANGE, TILT
from nose_verify import fixed_shapes, sweep
from round_verify import board_clearance
from scallop_verify import rear_thighs, sweep as skin_sweep
from studio import ROOT


def verify():
    kin,refs,limbs=limb_shapes()
    names=('NoseLid','SensorBracket','Camera','Fascia','UsbReserve')
    parts={n:shape(DEST/f'{n}.step') for n in names}
    g={'nose':['NoseLid','SensorBracket'],'camera':['Camera','Fascia','UsbReserve']}
    moving,counts=sweep(kin,refs,limbs,parts,g)
    fixtures=fixed_shapes()
    skins={n:shape(DEST/f'{n}.step') for n in ('Crown','AccessDoor','Pan') if (DEST/f'{n}.step').exists()}
    skin_motion=None
    fittings=None
    fitting_motion=None
    if len(skins)==3:
        fittings={n:shape(DEST/f'{n}.step') for n in ('DoorScrew1','DoorScrew2','CableClip','RollCable')
                  if (DEST/f'{n}.step').exists()}
        thighs={**thigh_meshes(kin,limbs),**rear_thighs(kin)}
        skin_motion=skin_sweep(kin,refs,thighs,{**skins,**{n:s for n,s in fittings.items() if n.startswith('DoorScrew')}})
        front={n:entry for n,entry in limbs.items() if not kin.occ[entry[0]].split(':')[0].endswith('_rollfixed')}
        fitting_motion=sweep(kin,refs,front,{**skins,**fittings},
            {'skins':list(skins),'hardware':list(fittings)}) if fittings else None
    print('moving',moving,'skin',skin_motion,flush=True)
    body=dict(fixed_structure_mm={n:{m:s.distance(v) for m,v in fixtures.items()} for n,s in parts.items()},
         assembly_overlap_mm3={f'{a}/{b}':intersection_volume(parts[a],parts[b]) for a,b in (
             ('NoseLid','SensorBracket'),('NoseLid','Camera'),('NoseLid','Fascia'),('SensorBracket','Camera'))},
         roll_sector_mm={n:[s.distance(wedge(side)) for side in (1,-1)] for n,s in parts.items()},
         board_rack_gaps_mm=board_clearance({'nose':parts['NoseLid']}))
    if fittings:
        body['service_parts_mm3']={f'{n}/{m}':intersection_volume(s,t) for n,s in fittings.items()
                                  for m,t in skins.items() if not n.startswith('DoorScrew')}
        body['door_to_crown_overlap_mm3']=intersection_volume(skins['Crown'],skins['AccessDoor'])
    _,standing=next(iter(states(kin,refs)))
    d=kin.deltas(standing)
    foremost=max(float(np.max(v@d[o][0,:3]+d[o][0,3])) for o,v,_ in limbs.values())
    ground_ahead=sqrt(RANGE**2-(LENS_Z-GROUND)**2)
    fixture_foremost=max(exact_bound(s)[3] for s in fixtures.values())
    camera=dict(lens_xyz_mm=[LENS_X,0,LENS_Z],tilt_deg=TILT,horizontal_fov_deg=87.,vertical_fov_deg=58.,
           foremost_overhang_mm=exact_bound(parts['Fascia'])[3]-P.front,lens_overhang_mm=LENS_X-P.front,
           scan_plane_z_mm=SCAN,scan_gap_mm=SCAN-max(exact_bound(s)[5] for s in parts.values()),
           nearest_ground_slant_mm=RANGE,ground_ahead_of_lens_mm=ground_ahead,
           standing_max_obstacle_x_mm=max(foremost,fixture_foremost),
           camera_fov_clear=(LENS_X>max(foremost,fixture_foremost) and TILT+29<90.))
    result=dict(camera=camera,body=body,moving_clearance_mm=moving,poses_below_5_25=counts,
                side_skin_thigh_clearance=skin_motion,
                side_skin_and_hardware_to_front_movers=fitting_motion,
                crown_handling=json.loads((ROOT/'build/chassis_d_upper_release/crown-section-check.json').read_text())['before'])
    (DEST/'checks.json').write_text(json.dumps(result,indent=2)+'\n')
    print(camera,body['assembly_overlap_mm3'],flush=True)


if __name__=='__main__':
    verify()
