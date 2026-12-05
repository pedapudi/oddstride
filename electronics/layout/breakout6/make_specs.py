#!/usr/bin/env python3
"""Write post-spec-{even30,far30,even50}.json for breakout6: derived from the old board's spec schema, six outlets."""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
base = json.load(open(HERE.parent / 'breakout' / 'post-spec-even.json'))
def spec(name, amps):          # amps: outlet k -> A (k = 1..6); main nets carry the sum
    dc = []
    ks = [k for k in amps if amps[k] > 0]
    dc.append(dict(net='VBUS_MOTOR', paths=[dict(name=f'bus-to-fuse-{k}', source=['P_IN_PLUS.*'], sink=[f'XF_X30_{k}_1.*'], amps=amps[k]) for k in ks]))
    dc.append(dict(net='PWR_GND', paths=[dict(name=f'return-{k}', source=[f'J_LIMB_XT30_2P2_{k}.2'], sink=['P_IN_MINUS.*', 'P_IN_MINUS_2.*'], amps=amps[k]) for k in ks]))
    for k in ks:
        dc.append(dict(net=f'VBUS_X30_{k}', paths=[dict(name=f'outlet-{k}', source=[f'XF_X30_{k}_2.*'], sink=[f'J_LIMB_XT30_2P2_{k}.1'], amps=amps[k])]))
    s = {k: v for k, v in base.items() if k != 'dc'}; s['dc'] = dc
    (HERE / f'post-spec-{name}.json').write_text(json.dumps(s, indent=1) + '\n')
spec('even30', {k: 5.0 for k in range(1, 7)})
spec('far30', {k: (15.0 if k in (3, 6) else 0) for k in range(1, 7)})   # J3, J6: x 79.08, farthest from the link pads (x 12.6)
spec('even50', {k: 50 / 6 for k in range(1, 7)})
