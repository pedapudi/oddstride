#!/usr/bin/env python3
"""Run the requested fixture pipelines and focused manual-placement/export checks."""
import math, time
from common import *


def main():
    started=time.monotonic();results=[]
    for script in ['fixtures.py','extra_fixtures.py']: print(run([sys.executable,ROOT/script]),end='')
    for name in ['sixlayer','small','pitch04','pairturn','automatic','nc']:
        before=time.monotonic();source=ROOT/'fixtures'/name
        if name in ('automatic','nc'): write_csv(ROOT/'out'/name/'positions.csv',['ref','x','y','rotation','side'],[])
        print(run([sys.executable,ROOT/'gen.py',source]),end='',flush=True)
        print(run([sys.executable,ROOT/'place.py',source]),end='',flush=True)
        cmd=[sys.executable,ROOT/'route.py',source,'--attempts','4']
        if name=='pitch04': cmd+=['--grid','.025']
        print(run(cmd),end='',flush=True)
        print(run([sys.executable,ROOT/'check.py',source]),end='',flush=True)
        print(run([sys.executable,ROOT/'fab.py',source]),end='',flush=True)
        c=Contract(source);r=json.loads((c.out/'routing.json').read_text());checks=json.loads((c.out/'checks.json').read_text())
        results.append(dict(fixture=name,parts=len(c.parts),nets=len(c.nets),routed_percent=100 if checks['unconnected']==0 else None,
            drc_errors=checks['drc_errors'],drc_warnings=checks['drc_warnings'],unconnected=checks['unconnected'],parity_issues=checks['schematic_parity_issues'],
            route_seconds=r['seconds'],pipeline_seconds=round(time.monotonic()-before,3),pairs=r['pairs']))
    # One explicit bottom-side placement must override the automatic placement.
    source=ROOT/'fixtures/automatic';c=Contract(source)
    write_csv(c.out/'positions.csv',['ref','x','y','rotation','side'],[['R1',19,15,90,'bottom']])
    print(run([sys.executable,ROOT/'place.py',source]),end='')
    b=c.board();fp=b.FindFootprintByReference('R1')
    assert fp.GetPosition()==vec(19,15) and abs(fp.GetOrientationDegrees()-90)<1e-6 and fp.IsFlipped()
    for script in ['route.py','check.py','fab.py']: print(run([sys.executable,ROOT/script,source]),end='')
    pos=next(r for r in rows(c.out/'fab/automatic-cpl.csv') if r['Designator']=='R1')
    assert pos['Layer']=='Bottom' and float(pos['Rotation'])==180 and pos['Mid X']=='19.0000mm' and pos['Mid Y']=='-15.0000mm',pos
    from place import attach_rigid,rigid_xy,evaluate
    c.config['rigid']={'R1':{'R2':[4,2]}}
    b=c.board();fps={f.GetReference():f for f in b.GetFootprints()};baseline=hashfile(c.pcb)
    attach_rigid(c,fps,manual={'R1'})
    assert fps['R2'].GetPosition()==vec(17,11) and fps['R2'].IsFlipped()
    fps['R2'].SetPosition(vec(21,11));attach_rigid(c,fps,manual={'R1','R2'})
    assert fps['R2'].GetPosition()==vec(21,11) and any('rigid placement R2' in e for e in evaluate(c,b)['errors'])
    native=pcb.BOARD();native.SetCopperLayerCount(6)
    probe=pcb.FootprintLoad('/usr/share/kicad/footprints/Package_SO.pretty','SOIC-8_3.9x4.9mm_P1.27mm');native.Add(probe)
    pad=next(p for p in probe.Pads() if p.GetNumber()=='1');offset=(mm(pad.GetPosition().x),mm(pad.GetPosition().y))
    probe.Flip(vec(0,0),False);probe.SetOrientationDegrees(90);probe.SetPosition(vec(19,15))
    assert math.dist(rigid_xy(probe,offset),(mm(pad.GetPosition().x),mm(pad.GetPosition().y)))<1e-6
    assert baseline==hashfile(c.pcb)
    dump(ROOT/'out/fixture-results.json',dict(fixtures=results,manual_override_and_bottom_rotation=True,seconds=round(time.monotonic()-started,3)))
    print(run([sys.executable,ROOT/'test_faults.py']),end='')
    print('All fixture pipelines, manual-position/rotation checks and fault tests passed.')

if __name__=='__main__':main()
