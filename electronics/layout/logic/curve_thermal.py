#!/usr/bin/env python3
"""Sensitivity: the mounted logic model with RT6243B die heat from Richtek's efficiency curve instead of the flat 91 %.
Curve: DS6243A/B-01 p.14, VIN 12 V, VOUT 5.5 V, FPWM, 400 kHz (dark red), read by eye: 96.3 % at 3.7 A, 96.1 % at
9.9 A (+-0.3 %, low-moderate confidence). All of the curve's stage loss is charged to the die (its 3.3 uH inductor's
copper is not subtracted), plus 40 % of the typical conduction loss for a hot die (RDS(on) 9.8/4.5 mohm typical at
25 C, p.6). The SRP1265A winding keeps the spec's own figure. Everything else is copper_weight.py's logic model.
usage (from electronics/tools): ../layout/logic/curve_thermal.py OUTDIR TAG   writes TAG-curve-{spec,post,mounted}.json
L79 (2026-12-09): run on the board with USB-C port 1 on bank 2, TAG port1-bank2."""
import sys, json, os, math
from pathlib import Path
E = Path.cwd().parent; sys.path[:0] = [str(E / 'tools'), str(E / 'layout')]
import copper_weight as cw, post
spec = json.loads((E / 'layout/logic/post-spec.json').read_text())
loads = {1: sum(p['amps'] for n in spec['dc'] if n['net'] == '+5V_SYS' for p in n['paths']),
         2: sum(p['amps'] for n in spec['dc'] if n['net'] == '+5V_USBC_BANK2' for p in n['paths'])}
eta = {1: .963, 2: .961}; v = 5.223; D = v / 12.0
for s in spec['thermal']['sources']:
    for k in (1, 2):
        if s['ref'] == f'U_BUCK_5V_BANK{k}':
            I = loads[k]; curve = v * I * (1 / eta[k] - 1); hot = .4 * I * I * (D * 9.8e-3 + (1 - D) * 4.5e-3)
            print(f'bank {k}: {I:.2f} A, spec die {s["w"]:.2f} W -> curve {curve:.2f} + hot {hot:.2f} = {curve + hot:.2f} W')
            s['w'] = round(curve + hot, 5)
out = Path(sys.argv[1]); tag = sys.argv[2]; sp = out / f'{tag}-curve-spec.json'; sp.write_text(json.dumps(spec, indent=1))
cap = {}
orig = post.thermal_check
def capture(board, spec_, copper, part_heat):
    cap.update(board=board, spec=spec_, copper=copper); return orig(board, spec_, copper, part_heat)
post.thermal_check = capture
sys.argv = ['post.py', 'out/logic', '--spec', str(sp), '--out', str(out / f'{tag}-curve-post.json'), '--no-map']
post.main()
dc = json.loads((out / f'{tag}-curve-post.json').read_text())['dc']
m = cw.mounted_logic(cap['board'], cap['spec'], cap['copper'], dc)
(out / f'{tag}-curve-mounted.json').write_text(json.dumps(m, indent=1, default=float))
print('peak', round(m['peak_c'], 1))
for r in m['rated_sites'][:10]: print(r)
