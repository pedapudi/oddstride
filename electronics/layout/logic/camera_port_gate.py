#!/usr/bin/env python3
"""Gate for removing the camera-port eFuses (owner decision #4, 2026-12-05).

Question: can each TPS25810's own OUT switch carry the D29 camera load, 5 V 3 A on both ports at
once, at the board's hot condition?  Datasheet (TI SLVSCR1C): OUT source current 3 A (ROC);
IOS 3.16-3.64 A with CHG = CHG_HI = AUX over -40 <= TJ <= 125 C; RDS(on) 46 mOhm max at TJ <= 85 C,
55 mOhm max at TJ <= 125 C; theta_JB 13 K/W; current-limit thermal shutdown 135 C minimum.

Method: the committed inlet_rebase.py sink model (land_thermal plate solves at theta_p = 0 and
10 K, fin sink at 3 m/s, bay air = inlet + P_bay/(rho c Q)) on the fitted board, with one change to
the heat sources: the TPS259470A port losses (3 A^2 x 45 mOhm) and the two 10k bleed resistors are
removed and each TPS25810 takes 3 A^2 x 55 mOhm (the TJ <= 125 C maximum, so the result does not
depend on the temperature it is trying to find). Nothing else changes. Junction = hottest cell under
the pads + theta_JB x P (datasheet), with the model's 40 K/W screen reported alongside.

usage (from electronics/): tools/.venv/bin/python layout/logic/camera_port_gate.py
writes layout/logic/camera-port-checks/gate.json
"""
import csv, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import inlet_rebase as ir                 # sets paths, cwd (layout/logic), POWER = rebase-checks/power.json
import land_thermal as lt
import buck_thermal as bt
af = ir.af

R_HOT, R_85 = 0.055, 0.046                # TPS25810 RDS(on) max, TJ <= 125 C / <= 85 C
I_PORT = 3.0                              # D29
P_SW = I_PORT ** 2 * R_HOT
THETA_JB, PSI_SCREEN = 13.0, 40.0
CEILING_INLET = 55.5                      # logic ceiling with the sink at 3 m/s (airflow.md)
_solve = lt.solve_land


def moved(board, sources, emissivity, convection):
    out = []
    for s in sources:
        ref = s.get('ref', '')
        if ref in ('R_PORT1_BLEED', 'R_PORT2_BLEED'):
            continue
        if ref.startswith('U_EFUSE_PORT_'):
            out.append({'ref': 'U_USBC_PORT_' + ref[-1], 'w': P_SW})
            continue
        out.append(s)
    return _solve(board, out, emissivity, convection)


def main():
    parts = {r['ref']: r for r in csv.DictReader(open(af.E / 'logic/parts.csv'))}
    b = bt.geometry(af.BOARD)
    lim = lt.limits({k: (v.get('mpn') or '') + ' ' + (v.get('value') or '') for k, v in parts.items()})
    lim['U_BUCK_5V_BANK1'] = (125, 8.6 * 2.43, 'TPS56C215 psi_JB'); lim['U_BUCK_5V_BANK2'] = (125, 8.6 * 2.81, 'TPS56C215 psi_JB')
    for k in (1, 2):
        lim.pop(f'U_EFUSE_PORT_{k}', None); lim.pop(f'R_PORT{k}_BLEED', None)
        lim[f'U_USBC_PORT_{k}'] = (125, THETA_JB * P_SW, 'TPS25810 3 A x 55 mOhm, theta_JB 13 K/W')
    M = lt.masks(b); g = lt.g_land(b)[0]
    lt.solve_land = moved
    v = ir.DESIGN_V; h = ir.h_air(v)
    (rA, TA, PA), (rB, TB, PB) = lt.run(h, g, 0.0), lt.run(h, g, 10.0)
    sA, sB = lt.site_temps(TA, M), lt.site_temps(TB, M)
    for k in (0, 1):
        sA[f'U_BUCK_5V_BANK{k+1}'] = rA['banks'][k]['board_rise_K']; sB[f'U_BUCK_5V_BANK{k+1}'] = rB['banks'][k]['board_rise_K']
    w = (PA - PB) / 10
    sink = lt.fin_sink(v)
    tp = sink['R_K_W'] * PA / (1 + sink['R_K_W'] * w)
    site = {r: sA[r] + (sB[r] - sA[r]) / 10 * tp for r in sA}
    rows = sorted((lim[r][0] - lim[r][1] - site[r], r) for r in lim if r in site)
    air = ir.bay_air(v * ir.A_CH)
    air_ceiling = ir.bay_air(v * ir.A_CH, CEILING_INLET)
    ports = {}
    for k in (1, 2):
        ref = f'U_USBC_PORT_{k}'
        rise = site[ref]
        ports[ref] = dict(
            P_W=round(P_SW, 3), board_rise_K=round(rise, 2),
            TJ_design_C=round(air + rise + THETA_JB * P_SW, 1),
            TJ_design_screen40_C=round(air + rise + PSI_SCREEN * P_SW, 1),
            TJ_at_55p5_inlet_C=round(air_ceiling + rise + THETA_JB * P_SW, 1),
            TJ_at_55p5_inlet_screen40_C=round(air_ceiling + rise + PSI_SCREEN * P_SW, 1))
    margin = rows[0][0] - air
    out = dict(
        basis='inlet_rebase.py sink model at 3 m/s, sources moved from U_EFUSE_PORT_* to U_USBC_PORT_*',
        I_port_A=I_PORT, RDS_on_max_ohm=R_HOT, theta_JB=THETA_JB, total_W=round(rA['total_W'], 3),
        bay_air_C=round(air, 1), bay_air_at_55p5_inlet_C=round(air_ceiling, 1), plate_rise_K=round(tp, 1),
        ports=ports, tightest=[dict(ref=r, margin_K=round(m - air, 2)) for m, r in rows[:6]],
        logic_ceiling_inlet_C=round(ir.INLET + margin, 1))
    d = Path('camera-port-checks'); d.mkdir(exist_ok=True)
    (d / 'gate.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
