#!/usr/bin/env python3
"""PDN2 mounted on the machined heatsink: the plate model of layout/copper_weight.py (mounted_pdn2) with the sink
resistance from sink.py in place of the 1.9 K/W plate-to-air budget.

usage (from electronics/):  tools/.venv/bin/python layout/pdn2/heatsink/thermal.py   -> heatsink/thermal.json

Same board solve as copper_weight.run (post.py's routed-copper loss map at the D3 margin current, scaled to each
case by current squared) and the same PlateModel, FET junction terms and heat sources. Two changes, both from the
heatsink design:
- Interface: the gap pad sits on the heatsink's own raised contact face, so the P38 spreader (2.2 mm 6061) and its
  0.1 mm, 2 W/mK bondline to a floor plate drop out; the raised face and base conduction are inside R_sink.
- Plate to air: R_sink from sink.py, recomputed once with the heat split among the four contact windows that the
  first solve gives (the sink's spreading depends on where the heat enters).
The baseline (old impedance, 1.9 K/W) is solved first and must reproduce copper/1-05-vias-mounted.json.
"""
import json, os, sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
E = HERE.parents[2]
TOOLS = E / 'tools'
sys.path[:0] = [str(TOOLS), str(E / 'layout'), str(E / 'layout/pdn2'), str(E / 'pdn2'), str(HERE)]

import sink as S

PCB = Path('/home/sunil/git/oddstride/electronics/tools/out/pdn2/pdn2.kicad_pcb')


def solve_board():
    os.chdir(TOOLS)
    import post
    captured = {}
    unmounted = post.thermal_check

    def capture(board, spec, copper, part_heat):
        captured.update(board=board, spec=spec, copper=copper)
        return unmounted(board, spec, copper, part_heat)
    post.thermal_check = capture
    out = HERE / 'post.json'
    sys.argv = ['post.py', 'out/pdn2', '--spec', str(E / 'layout/pdn2/post-spec.json'), '--out', str(out), '--no-map',
                '--pcb', str(PCB)]
    post.main()
    return captured['board'], captured['spec'], captured['copper'], post.hashfile(PCB)


def main():
    from d84_thermal import PlateModel
    from replace_150w import CONTACTS as ON_BOARD
    assert tuple(ON_BOARD) == S.BOARD_CONTACTS
    from buck_analysis import losses
    from ramped_input import input_heat
    board, spec, copper, sha = solve_board()
    pad = .41*.0254**2 - .001016*.90/5 + .001016*.90/10          # TGP 10000ULM at 10 %, TGP 5000 contact term
    old = pad + .0001/2 + .0022/167                               # + bondline + P38 spreader
    margin_amps = next(p['amps'] for n in spec['dc'] if n['net'] == 'BUCK_RAW' for p in n['paths'])

    def model(impedance, rects=ON_BOARD, fet2=False):
        m = PlateModel(board, spec, mask_impedance=[(r, impedance) for r in rects])
        m.fet_jc = {'Q_BUCK_HS': 1.5, 'Q_BUCK_LS': .7, 'Q_OVP_FWD': .7} | ({'Q_OVP_FWD_2': .7} if fet2 else {})
        m.rects = rects
        return m

    def loads(vin, amps, second_fet=False):
        logic = 7.69 * amps / 12.5; ext = 55 / 11.53 * amps / 12.5   # outlets share the load as at the rating
        h = losses(amps, vin, slow_miller=True, winding_c=115) | input_heat(vin, amps)
        h.update(U_LOGIC_EFUSE=logic**2*.0045, U_USBC_EFUSE=ext**2*.0045, C_RAW_2=.1)
        if second_fet:   # two BSC070N10NS5 in parallel (Q_OVP_FWD, Q_OVP_FWD_2): each carries half the current, a
            h['Q_OVP_FWD'] /= 4   # quarter of one device's loss, so the pair dissipates half
            h['Q_OVP_FWD_2'] = h['Q_OVP_FWD']
        return h, copper * (amps / margin_amps)**2

    def run(m, R, ambient, heat_parts, q):
        heat = m.source(heat_parts, q)
        cold = m.solver.solve(heat)
        g = m.plate_g @ (1 - m.plate_fraction)
        plate_rise = R * (m.plate_g @ cold) / (1 + R * g)
        rise = cold + m.plate_fraction * plate_rise
        t = ambient + rise
        # heat into each contact window (bottom layer cells to the plate)
        flow = m.plate_g[-m.n:] * (rise[-m.n:] - plate_rise)
        per = []
        taken = np.zeros(m.n, bool)
        ys, xs = np.nonzero(m.domain)
        for r in m.rects:
            inside = np.zeros(m.n, bool)
            for k, (iy, ix) in enumerate(zip(ys, xs)):
                x, y = board.xy_of(iy, ix, m.h)
                inside[k] = r[0] <= x <= r[2] and r[1] <= y <= r[3]
            inside &= ~taken; taken |= inside
            per.append(float(flow[inside].sum()))

        def land(ref):
            cover, _ = m.part_cells(ref)
            return float(max(t[:m.n][cover > 0]))
        return dict(ambient_c=ambient, heat_w=float(heat.sum()), plate_heat_w=float(flow.sum()), window_heat_w=per,
                    contact_face_c=ambient + float(plate_rise), board_peak_c=float(t.max()),
                    fet_junctions_c=m.junctions(t, heat_parts), winding_c=land('L_BUCK') + 18 * heat_parts['L_BUCK'],
                    reservoir_land_c=land('C_BUCK_IN'), raw_cap_land_c=max(land(f'C_RAW_{i}') for i in (1, 2, 3)),
                    tmp1075_land_c=land('U_BUCK_TEMP'))

    res = dict(board=str(PCB), board_sha256=sha, copper_loss_margin_w=float(copper.sum()), margin_amps=margin_amps)
    base = model(old)
    h, q = loads(58.8, 12.5)
    res['baseline_1.9_K_W'] = {a: run(base, 1.9, a, h, q) for a in (40, 50.3)}

    imp = pad + S.RAISE * 1e-3 / S.K_AL
    new = model(imp, fet2=True)                          # the board as merged: four windows, Q_OVP_FWD_2 without one
    sk = S.Sink(*S.CHOSEN, **S.BUILT)       # the part as built (rails 6 and 5 mm, 10 interior fins)
    op = S.operating_point(sk)
    r0 = S.resistance(sk, op)['R_sink']
    h2, q2 = loads(58.8, 12.5, True)
    first = run(new, r0, 40, h2, q2)
    w = [x / sum(first['window_heat_w']) for x in first['window_heat_w']]
    R = S.resistance(sk, op, w)['R_sink']
    # alternative: a window under Q_OVP_FWD_2 too, added in memory to the B.Mask layer (the model takes its contact
    # from the mask openings over back copper). Under it the model sees the existing GND pour, joined to the drain's
    # 16 vias only through the FR-4, not a BUCK_RAW island, so this case understates such a window somewhat.
    import pcbnew
    sh = pcbnew.PCB_SHAPE(board.b); sh.SetShape(pcbnew.SHAPE_T_RECT)
    x0, y0, x1, y1 = S.WINDOW_FWD2
    sh.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(x0 + .2), pcbnew.FromMM(y0 + .4)))
    sh.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(x1 - .2), pcbnew.FromMM(y1 - .4)))
    sh.SetLayer(pcbnew.B_Mask); sh.SetFilled(True); board.b.Add(sh)
    win5 = model(imp, S.BOARD_CONTACTS + (S.WINDOW_FWD2,), fet2=True)
    S.CONTACTS = S.BOARD_CONTACTS + (S.WINDOW_FWD2,)
    f5 = run(win5, r0, 40, h2, q2)
    R5 = S.resistance(sk, op, [x / sum(f5['window_heat_w']) for x in f5['window_heat_w']])['R_sink']
    S.CONTACTS = S.BOARD_CONTACTS
    res['sink'] = dict(R_uniform_K_W=r0, R_K_W=R, window_share=w, R_with_fwd2_window_K_W=R5, fan_flow_L_s=op['Q'] * 1e3, fin_flow_L_s=op['Q_fins'] * 1e3)
    # the 20 %-weak-fan resistance for the sensitivity row
    fp = S.fan_p
    S.fan_p = lambda Q: fp(Q / 0.8)
    R_weak = S.resistance(sk, S.operating_point(sk), w)['R_sink']
    S.fan_p = fp
    res['sink']['R_fan_20pct_weak_K_W'] = R_weak

    cases = {}
    for name, (vin, amps, second, ambients) in {
            'full 150 W, 58.8 V, two disconnect FETs': (58.8, 12.5, True, (40, 50.3)),
            'Tinfox 100 W, 42 V': (42.0, 100 / 12, True, (37, 40)),
            'Tinfox 50 W, 42 V': (42.0, 50 / 12, True, (37, 40))}.items():
        h, q = loads(vin, amps, second)
        cases[name] = {a: run(new, R, a, h, q) for a in ambients}
        cases[name]['part_heat_w'] = float(sum(h.values()))
    h, q = loads(58.8, 12.5, True)
    cases['full 150 W, with a Q_OVP_FWD_2 window (not adopted)'] = {a: run(win5, R5, a, h, q) for a in (40, 50.3)}
    cases['full 150 W, two FETs, fan 20 % weak'] = {50.3: run(new, R_weak, 50.3, h, q)}
    # bound: a perfect sink (contact face held at the air temperature) shows what the board itself costs
    cases['full 150 W, two FETs, ideal sink R = 0'] = {40: run(new, 1e-6, 40, h, q)}
    res['cases'] = cases
    (HERE / 'thermal.json').write_text(json.dumps(res, indent=1, default=float) + '\n')

    def row(r):
        j = r['fet_junctions_c']
        return (f"HS {j['Q_BUCK_HS']:.1f}  LS {j['Q_BUCK_LS']:.1f}  OVP {j['Q_OVP_FWD']:.1f}/{j.get('Q_OVP_FWD_2', float('nan')):.1f}  surface {r['board_peak_c']:.1f}  "
                f"winding {r['winding_c']:.1f}  tmp {r['tmp1075_land_c']:.1f}  face {r['contact_face_c']:.1f}  heat {r['heat_w']:.2f}/{r['plate_heat_w']:.2f}")
    for a, r in res['baseline_1.9_K_W'].items():
        print('baseline', a, row(r))
    print('sink', res['sink'])
    for n, c in cases.items():
        for a, r in c.items():
            if isinstance(r, dict):
                print(n, a, row(r))


if __name__ == '__main__':
    main()
