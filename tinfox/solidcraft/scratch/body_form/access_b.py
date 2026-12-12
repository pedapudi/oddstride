"""v3 panels-off plug-access screen (owner 2026-12-05: panels may be removed; joints may be turned by hand within their
hard stops). Crown, band and nose skin removed; the sensor plate stays. Extra poses search joint angles for plugs that
fail at Stand0/Service.
Based on: Plug-access screen (scallop_access.py approaches, unchanged code paths) with the body form built at roll_y 68,
the axis the harness world and plug set are modelled at. Writes only to scratch/body_form/acc68."""
import os, sys, json
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; OUT = HERE / 'accB'
SB = HERE.parent / 'sensor_bay'; sys.path[:0] = [str(SB)]
def guard(event, args):
    if event == 'open' and isinstance(args[0], (str, bytes)) and args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT):
        p = Path(os.fsdecode(args[0])).resolve()
        if not (p.is_relative_to(HERE) or str(p).startswith('/tmp')): raise RuntimeError(f'write blocked: {p}')
    if event == 'subprocess.Popen': raise RuntimeError('no subprocess')
import scallop_access as sa
sys.addaudithook(guard)
def world(shared):
    w = dict(shared)
    for n in ('HeadCradle', 'SensorFascia', 'OpticsCarrier', 'PrintBay', 'PrintBay (2)', 'LidarPuck', 'CrownWithTail (2)',
              'NoseLid', 'RoundedShell', 'SensorBracket', 'Neck', 'Camera', 'CameraClamp', 'Fascia', 'UsbReserve', 'CableClip'):
        w.pop(n, None)
    for n in ('CrownWithTail', 'ExtendedPan'): w.pop(n, None)      # panels off
    w['SensorPlate'] = sa.mesh(HERE / 'SensorPlate.step')
    return w
kin, refs, raw = sa.installed_segments(); shared, plugs = sa.prepare(kin, raw)
print('world keys sample', sorted(k for k in shared if not k.startswith(('FL', 'FR', 'RL', 'RR')))[:60], flush=True)
w = world(shared); runs = sa.access.static_segments(kin); data = {}
import os
POSES = [('Service', {leg: (0., 60., -110.) for leg in sa.LEGS})]
for r_, h_, k_ in ((30., 60., -150.), (60., 60., -150.), (30., -60., -100.), (-20., 0., -60.), (0., 120., -150.)):
    POSES.append((f'r{r_:+.0f}_h{h_:+.0f}_k{k_:+.0f}', {leg: (r_, h_, k_) for leg in sa.LEGS}))
for label, q in POSES:
    try:
        D, scene, assigned = sa.access.body_scene(kin, w, q, plugs)
    except Exception as ex:
        print(label, 'HARNESS MODEL DOES NOT SOLVE at this pose:', repr(ex)[:120], flush=True); continue
    floor = min(b.a[2] for b in scene if b.n.startswith('Foot')) if label == 'Stand0' else None
    shoulders = {p.name: sa.inspect(p, kin, q, scene, assigned, floor, seated=True) for p in plugs if p.name in sa.DRIVES}
    cams = {p.name: p for p in plugs if p.family == 'logic'}
    rows = {}
    for p in plugs:
        others = scene + [part for n, bodies in shoulders.items() if n != p.name for part in bodies]
        low = np.array([o.a for o in others]); high = np.array([o.b for o in others])
        if p.family == 'outlet':
            rows[p.name] = dict(access='Open'); continue
        row = sa.access.inspect_one(p, D, others, assigned, (low, high, low.min(0), high.max(0), floor))
        if p.name[-5:-1] == 'Knee':
            try: row['tail_draw'] = sa.knee_draw(p, kin, q, D, others, runs, row['options'])
            except Exception as ex: row['tail_draw'] = repr(ex)
        if p.name in sa.DRIVES:
            row['shoulder_tool'] = sa.inspect(p, kin, q, others, assigned, floor)
        if p.family == 'logic':
            n = int(p.name[-1]); side = 1. if n <= 2 else -1.
            _, trials, _, _ = sa.shapes(p, side, cams['LogicCAN1' if side > 0 else 'LogicCAN4']) if n in (2, 3) else sa.straight(p, side)
            hits = set(row['stroke_obstacles'])
            for stage, clip in trials:
                for body in others:
                    if body.n not in ('CrownWithTail', 'ExtendedPan', 'NoseLid'): continue
                    if np.any(body.a > clip.b + .09) or np.any(body.b < clip.a - .09): continue
                    if sa.signed_gap(clip, body) < .09: hits.add(body.n)
            rows[p.name] = dict(access='A' if not hits else 'B' if hits == {'CrownWithTail'} else 'Open', hits=sorted(hits))
        else:
            tag, detail = sa.approach(row)
            rows[p.name] = dict(access=tag, choice=detail, stroke=row['stroke_obstacles'], options=row['options'], shoulder_tool=row.get('shoulder_tool'),
                                tail_draw=row.get('tail_draw'))
    data[label] = rows
    print(label, {n: r['access'] for n, r in rows.items()}, flush=True)
    for n in [n for n in rows if 'Knee' in n and n.startswith('Mate')]:
        td = rows[n].get('tail_draw') or {}
        print('  ', n, str(rows[n].get('choice'))[:80], 'draw hits', str(td.get('hits') if isinstance(td, dict) else td)[:160],
              'grip', str(list((td.get('grip_hits') or {}).keys()) if isinstance(td, dict) else '')[:160], flush=True)
    (OUT / f'access_{label}.json').write_text(json.dumps(rows, indent=1, default=str))
overall = {p.name: min((data[l][p.name]['access'] for l in data), key=('A', 'B', 'Open').index) for p in plugs}
best = {p.name: [l for l in data if data[l][p.name]['access'] == 'A'] for p in plugs}
(OUT / 'access.json').write_text(json.dumps(dict(overall=overall, passing_poses=best, poses=data), indent=2, default=str) + '\n')
print('overall', overall)
