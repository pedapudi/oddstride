"""Fin inlet that restores a 47.8 C inlet ceiling for pdn2 under the hat.

1. Board: the same bay_thermal.py model as run.log (current board, face h 6.853 W/m2K, max-Miller-charge corner
   cases, pdn2_face.py limits). The model is built once; the plate-to-inlet resistance R is the only quantity
   varied. The ceiling falls monotonically with R, so R* (ceiling = 47.8 C) is the root of one equation.
2. Flow: cooling2.py's own network (VARIANT fix_noopi), imported unchanged, at its fix_noopi solution (gross
   inlet and exhaust, bottom-band and core-web throttles). Only the bay-vent open fraction moves; the fin inlet
   is cooling2's bay share of the inlet, A_in * Q_bay / Q. Root: R_plate(fraction) = R*. cooling2.thermal()
   then gives the logic and core ceilings at that point, with its pdn2 ceiling taken from the live board model.
usage (from electronics/layout/pdn2, PYTHONPATH electronics/pdn2:electronics/tools):
  tools/.venv/bin/python hat_fix.py <board.kicad_pcb>
"""
import io
import json
import os
import sys
from contextlib import redirect_stdout
from functools import cache
from pathlib import Path

from scipy.optimize import brentq

HERE = Path(__file__).resolve().parent
EL = HERE.parents[4]
STUDY = EL.parent / 'tinfox/solidcraft/scratch/layout_2deck'
sys.path[:0] = [str(EL / 'layout/pdn2'), str(EL / 'pdn2'), str(EL / 'tools'), str(STUDY)]
os.environ['VARIANT'] = 'fix_noopi'

import bay_thermal as bt  # noqa: E402
import d84_thermal as thermal  # noqa: E402
import post  # noqa: E402
from protection import PRECISION_STOP_DIVIDER_TOL, brake_thresholds, thresholds  # noqa: E402
import pdn2_face as PF  # noqa: E402
import cooling2 as C2  # noqa: E402

FACE_H = PF.h_still()
R_DESIGN = 1.478
HOT = 47.8


def board_ceiling(model, maps, case_args, damped, R):
    bt.PLATE_TO_BAY_AIR_K_W = R - bt.AIR_RISE_K_W
    with redirect_stdout(io.StringIO()):
        corner, _ = bt.evaluate(model, maps, case_args, slow_miller=True, damped=damped)
    return min((35 + lim - t, name, case) for case in PF.STEADY for name, t, lim in PF.parts(corner[case]))


def flow_state():
    d = json.loads((STUDY / 'cooling2_fix_noopi.json').read_text())
    C2.F.update(f=d['throttle_open_fraction'], c=d['core_sink_open_fraction'], h=d['bay_vent_open_fraction'])
    return d, d['inlet_gross_mm2'] * 1e-6, d['exhaust_gross_mm2'] * 1e-6


def flow_at(s, A_in, A_out, h):
    C2.F['h'] = h
    Q = C2.op_point(s, A_in, A_out)
    q = C2.solve(Q, s, A_in, A_out)[2]
    qH = q[s['H'].name]
    _, qhf = C2.slice_pair(s['hf'], s['hc'], qH)
    R = C2.R_SPREAD + C2.fin_sink(qhf, **C2.PLATE)['R']
    return dict(open_fraction=h, Q_L_s=Q * 1e3, bay_Q_L_s=qH * 1e3, R_plate=R, fin_inlet_mm2=A_in * qH / Q * 1e6), Q, q


def main():
    board_path = Path(sys.argv[1]).resolve()
    resistors = thermal.resistor_values(None)
    trips = thresholds(resistors, stop_divider_tolerance=PRECISION_STOP_DIVIDER_TOL) | brake_thresholds(resistors)
    case_args = bt.scenarios(trips)
    candidate = bt.pcb.LoadBoard(str(board_path))
    reservoir = candidate.FindFootprintByReference('C_BUCK_IN')
    damped = any(p.GetNumber() == '2' and p.GetNetname() == 'BUCK_DAMP_LOW' for p in reservoir.Pads())
    copper = bt.CopperCases(json.loads(Path('post-spec.json').read_text()), case_args, damped)
    post.Network.solve = lambda network, weights, rhs, ground: copper.add(network, weights, rhs, ground)
    post.fill = lambda board: None

    def check(board, spec, q, part_heat):
        post.Network.solve = copper.solve
        mount = dict(spec, thermal=dict(spec['thermal'], h_w_m2k=FACE_H))
        model = bt.PlateModel(board, mount, mask_impedance=bt.WINDOWS, source_pads={'L_BUCK': {'1', '2'}},
                              fet_jc={'Q_OVP': .9})
        model.part_cells = cache(model.part_cells)
        ceiling = lambda R: board_ceiling(model, copper.maps, case_args, damped, R)
        at_design = ceiling(R_DESIGN)
        res = dict(board_sha256=thermal.hashfile(board_path), face_h_w_m2k=FACE_H, plate_design_k_w=R_DESIGN,
                   board_ceiling_at_design=dict(inlet_ceiling_C=at_design[0], binding=at_design[1], case=at_design[2]))
        if at_design[0] >= HOT:
            res['fix'] = None
        else:
            r_star = brentq(lambda R: ceiling(R)[0] - HOT, 0.05, R_DESIGN, xtol=1e-5)
            res['plate_k_w_for_47_8'] = r_star
            res['binding_at_r_star'] = ceiling(r_star)[1:]
            d, A_in, A_out = flow_state()
            s = C2.system()
            base, Q0, q0 = flow_at(s, A_in, A_out, d['bay_vent_open_fraction'])
            res['flow_reproduction'] = dict(base, cooling2_json_R_plate=d['thermal']['pdn2']['R_plate'],
                                            cooling2_json_fin_inlet_mm2=d['bay_vent_share_mm2']['inlet'])
            full, _, _ = flow_at(s, A_in, A_out, 1.0)
            res['bay_vent_fully_open'] = full
            if full['R_plate'] > r_star:
                res['fix'] = 'not reachable by opening the bay vent alone (fully open R_plate above R*)'
            else:
                h = brentq(lambda f: flow_at(s, A_in, A_out, f)[0]['R_plate'] - r_star,
                           d['bay_vent_open_fraction'], 1.0, xtol=1e-6)
                point, Q, qq = flow_at(s, A_in, A_out, h)
                PF.ceiling = lambda R, hf: (lambda c: (c[1], c[2], c[0]))(ceiling(R))
                th = C2.thermal(Q, qq, s)
                res['fix'] = dict(point, fin_inlet_increase_mm2=point['fin_inlet_mm2'] - base['fin_inlet_mm2'],
                                  ceilings_C={k: th[k]['ceiling_C'] for k in ('logic', 'pdn', 'pdn2')},
                                  ceilings_before_C=d['ceilings'])
        (HERE / 'hat_fix.json').write_text(json.dumps(res, indent=1, default=float) + '\n')
        print(json.dumps(res, indent=1, default=float), flush=True)
        raise SystemExit(0)

    post.thermal_check = check
    sys.argv = [sys.argv[0], str(board_path), '--spec', 'post-spec.json', '--out', str(HERE / 'fix-post.json'), '--no-map']
    post.main()


if __name__ == '__main__':
    main()
