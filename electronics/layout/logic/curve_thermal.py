#!/usr/bin/env python3
"""Bank heat from Richtek's measured efficiency instead of copper_weight.py's flat 91 %, then the mounted logic model.

Die loss at a bank's margin load I (the spec's own currents, +10 % on the USB ports):
  stage loss  = 5.5 V x I x (1/eta - 1), eta from rt6243b-efficiency.csv (DS6243A/B-01 p.17, 12 V to 5.5 V, 400 kHz,
                FPWM, the plotted line digitised from the PDF's vector path). The absolute loss at a given current is
                taken as the same at our 5.15-5.22 V: switching and gate drive follow VIN and I, conduction I and RDS(on).
  - Richtek's inductor: I^2 x 5.9 mohm (WE-744325330, Table 5 p.13, 25 C) plus its ripple term. Its core loss is not
                given there and stays charged to the die, as do the evaluation board's capacitor and copper losses.
  + hot die:  40 % of the switches' typical conduction at 25 C, I^2 (D 9.8 + (1-D) 4.5) mohm (p.6), with D = 5.22/12.
                The curve's die already ran near 25 C + 28 K/W x 1.5 W = 68 C, so this also covers part-to-part spread
                (no maximum RDS(on) is given). Low-moderate confidence in the allowance; the curve itself is typical.
Our inductor's winding heat (SRP1265A) is the spec's own figure, applied at the inductor, not the die.
usage (from electronics/tools): ../layout/logic/curve_thermal.py OUTDIR TAG   writes TAG-curve-{spec,post,mounted}.json
"""
import sys, json, csv
from pathlib import Path
E = Path.cwd().parent; sys.path[:0] = [str(E / 'tools'), str(E / 'layout')]
import copper_weight as cw, post
HERE = E / 'layout/logic'
pts = [(float(r['output_a']), float(r['efficiency_pct'])) for r in csv.DictReader(l for l in open(HERE / 'rt6243b-efficiency.csv') if not l.startswith('#'))]
pts = [p for p in pts if p[0] > .5]


def eta(i):
    a = max((p for p in pts if p[0] <= i), key=lambda p: p[0]); b = min((p for p in pts if p[0] >= i), key=lambda p: p[0])
    return (a[1] if b[0] == a[0] else a[1] + (b[1] - a[1]) * (i - a[0]) / (b[0] - a[0])) / 100


def die_w(i, vo=5.5, vin=12.0, v=5.223, dcr=5.9e-3, l=3.3e-6, f=400e3):
    ripple = (vin - vo) * vo / (vin * l * f)
    stage = vo * i * (1 / eta(i) - 1); coil = dcr * (i * i + ripple**2 / 12); d = v / vin
    hot = .4 * i * i * (d * 9.8e-3 + (1 - d) * 4.5e-3)
    return stage, coil, hot, stage - coil + hot


if __name__ == '__main__':
    spec = json.loads((E / 'layout/logic/post-spec.json').read_text())
    loads = {k: sum(p['amps'] for n in spec['dc'] if n['net'] == net for p in n['paths']) for k, net in ((1, '+5V_SYS'), (2, '+5V_USBC_BANK2'))}
    for s in spec['thermal']['sources']:
        for k in (1, 2):
            if s['ref'] == f'U_BUCK_5V_BANK{k}':
                st, coil, hot, die = die_w(loads[k])
                print(f'bank {k}: {loads[k]:.2f} A, eta {eta(loads[k])*100:.2f} %, stage {st:.3f} W - inductor {coil:.3f} W + hot {hot:.3f} W'
                      f' = die {die:.3f} W (flat 91 %: {s["w"]:.3f} W)')
                s['w'] = round(die, 5)
    out = Path(sys.argv[1]).resolve(); tag = sys.argv[2]; sp = out / f'{tag}-curve-spec.json'; sp.write_text(json.dumps(spec, indent=1))
    cap = {}; orig = post.thermal_check
    def capture(board, spec_, copper, part_heat):
        cap.update(board=board, spec=spec_, copper=copper); return orig(board, spec_, copper, part_heat)
    post.thermal_check = capture
    sys.argv = ['post.py', 'out/logic', '--spec', str(sp), '--out', str(out / f'{tag}-curve-post.json'), '--no-map']
    post.main()
    dc = json.loads((out / f'{tag}-curve-post.json').read_text())['dc']
    m = cw.mounted_logic(cap['board'], cap['spec'], cap['copper'], dc)
    (out / f'{tag}-curve-mounted.json').write_text(json.dumps(m, indent=1, default=float))
    print('peak', round(m['peak_c'], 1))
    for r in m['rated_sites'][:12]: print(r)
