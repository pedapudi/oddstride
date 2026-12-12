"""Verify the rounded E enclosure against the installed board and limb meshes."""
import json
import sys

import numpy as np

from check import CHORD, exact_bound, intersection_volume, shape
from extended import LAYOUT
from map_e import limb_shapes
from round_bay import DEST
from studio import HERE, ROOT, h2, run
from verify_extended import cad_run, fc, sweep


def board_sources():
    measured=json.loads((ROOT/'scratch/fascia_high/measure_a.json').read_text())['bodies']
    names=[x['name'] for x in measured if x['name']=='ServiceRack' or
           (x['name'].startswith('DF') and x['bbox']['max'][2]>=42.)]
    folder=DEST/'boards'
    folder.mkdir(exist_ok=True)
    files={name:folder/f'{i}.step' for i,name in enumerate(names)}
    unmatched={n:p for n,p in files.items() if not p.exists()}
    if unmatched:
        recipe=folder/'export.json'
        recipe.write_text(json.dumps({'commands':[h2.cmd('file.export',path=str(path),bodies=[n])
                                                   for n,path in unmatched.items()]}))
        run('round_boards','run',recipe,'--in',HERE/'e/tinfox.sc','--quiet')
    return {n:shape(path) for n,path in files.items()}


def board_clearance(solids):
    values=[]
    for n,p in board_sources().items():
        for label,s in solids.items():
            d=p.distance(s)
            overlap=intersection_volume(p,s) if d<1.e-5 else 0.
            values.append((float(d),n,label,float(overlap)))
    return sorted(values)


def exported():
    cmd=h2.cmd
    names=('RoundedShell','RoundedLid','Fascia','Camera','Bracket','LidarPuck')
    files={n:DEST/f'world_{i}.stl' for i,n in enumerate(names)}
    cad_run('round',[cmd('file.export',path=str(p),bodies=[n],chord=CHORD) for n,p in files.items()])
    ktable,=cad_run('round',[cmd('joint.list')],DEST/'joint_table.json')
    original=json.loads((HERE/'limbs/tree.json').read_text())[-1]
    def frames(t):return {j['name']:(j['frame_a'],j['frame_b'],j['values']) for j in t['joints']}
    assert frames(ktable)==frames(original)
    return {n:fc.read_stl(p) for n,p in files.items()}


def local():
    sides={name:shape(DEST/f'{name}.step') for name in ('RoundedShell','RoundedLid','Fascia')}
    optics={'Camera':shape(HERE/'e/Camera.step'),'Bracket':shape(DEST/'Bracket.step')}
    closest=board_clearance(sides)
    fit={f'{n}/{m}':intersection_volume(p,s) for n,p in sides.items() for m,s in optics.items()}
    print('board / rack',closest[:18],flush=True)
    print('sensor fit',fit,flush=True)
    return sides,closest,fit


def verify():
    from round_bay import usb_elbow
    s,clear,fit=local()
    fixed=exported()
    usb=usb_elbow()
    v,f=usb.tessellate(CHORD,.08)
    fixed['USB elbow']=(np.array([p.toTuple() for p in v]),np.asarray(f,dtype=np.int32))
    k,r,l=limb_shapes()
    result=dict(assembly_sha256=fc.sha(DEST/'tinfox.sc'),mesh_chord_mm=CHORD,
                sweep=sweep(k,r,l,fixed),board_rack_gaps_mm=clear,
                printed_shell_sensor_overlaps_mm3=fit,
                shell_usb_overlap_mm3={n:intersection_volume(p,usb) for n,p in s.items()},
                upper_shell_z_mm=exact_bound(s['RoundedLid'])[5],
                print_orientation={'lower':'inverted, split face on bed','lid':'split face on bed',
                                   'fascia':'face down',
                                   'support':'keep supports off exterior; check bridging or support the inner crown only'})
    (DEST/'checks.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['sweep'],flush=True)


if __name__=='__main__':
    if sys.argv[1]=='boards':
        print([(n,exact_bound(s)) for n,s in board_sources().items()],flush=True)
    elif sys.argv[1]=='fit':
        local()
    else:
        verify()
