#!/usr/bin/env python3
"""Re-base the bay thermal design on a 35 C outside-air inlet (owner, 2026-12-05).

Owner: "95F is 35C which is hotter than most days the robot will experience. outside air will likely be cooler
than that still." Bay air is no longer a fixed 55 C (D75 keeps 55 C only as the measured-air revisit trigger):

  bay air = inlet + P_bay / (rho c Q_bay)        P_bay = 56 W (logic 16.6 + pdn 20.8 + pdn2 ~19, airflow.md)

Every board is judged at that bay air (the mixed outlet temperature, so the board furthest downstream is covered).
Q_bay is the logic stream: air speed v over a 110 mm-wide stack with 30 mm total free height (airflow.md).

Same models as before, nothing refitted:
  logic, no sink : airflow.py sheet (h = 10 and 40 solves, theta_i = a_i/h + b_i), check solve at the result;
  logic, sink    : land_thermal.py (plate solves at theta_p = 0 and 10 K per air speed; linear, so exact) with
                   its fin_sink() at the same speed;
  board h(v)     : tripped flat plate Nu = 0.037 Re^0.8 Pr^1/3, L = 0.110 m, 70 C film (airflow.md);
  pdn            : peak = air + 10.52 K + 15.6 W x R_sink (layout/pdn/NOTES.md 60 A: 38.6 K at 1.8 K/W), whole
                   board <= 85 C (X5R anywhere); half-brick sink fin_sink(base 61 x 58 mm, 21 mm fins), R x 1.25
                   for bypass and contact;
  pdn2           : MOSFET = air + 75.46 K + 17.7 W x (R_plate - 1.9 K/W) (report-noiso.md, 42 V 20 A before
                   shed, 125 C), R_plate(Q) = 1/(0.613 (Q/1.68 L/s)^0.8) + 1/(2 rho c Q) (airflow.md).
Orin blade: the clip sites XF_ORIN_1/2 are reported for the F_ORIN rerating (10 A x 0.75 x 0.80 at <= 65 C).
Ambient ceiling: the inlet at which each board's binding part reaches its rating with the cooling as specified
(logic 3 m/s + sink; pdn 1.5 m/s through its fins; pdn2 2.1 L/s), i.e. inlet + its margin at 35 C.

usage (from electronics/): tools/.venv/bin/python layout/logic/inlet_rebase.py   (writes inlet-rebase.json)
"""
import json, math, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import airflow as af                       # sets paths and cwd (layout/logic)
import land_thermal as lt
import buck_thermal as bt

af.POWER = Path('rebase-checks/power.json')      # copper cases after F_LIPO removal and the 45 W Orin cap

INLET = 35.0
P_BAY = 56.0
RHO, CP = 1.127, 1007.0                    # air at 40 C
A_CH = 0.110 * 0.030                       # m2
OLD_AIR = 55.0
SPEEDS = (1.5, 2.0, 2.5, 3.0)              # m/s, logic stream, sink cases
DESIGN_V = 3.0


def h_air(v, L=0.110, k=0.0293, nu=1.995e-5, pr=0.70):
    return 0.037 * (v * L / nu) ** 0.8 * pr ** (1 / 3) * k / L


def bay_air(q_m3s, inlet=INLET):
    return inlet + P_BAY / (RHO * CP * q_m3s)


def v_for_h(h):
    return 3.0 * (h / h_air(3.0)) ** 1.25


def no_sink(parts):
    """airflow.py method: a_i, b_i per site from h = 10 and 40 solves."""
    from power_check import LDO_LOAD
    runs = {h: af.solve(h) for h in (10.0, 40.0)}
    S = {h: af.sites(T) for h, (r, T) in runs.items()}
    rows = []
    for ref, (t10, val) in S[10.0].items():
        t40 = S[40.0][ref][0]
        a = (t10 - t40) / (1 / 10 - 1 / 40); b0 = t10 - a / 10
        mpn = (parts.get(ref, {}).get('mpn') or '') + ' ' + (parts.get(ref, {}).get('value') or val)
        lim = None; add = 0.0
        for pat, w, psi, tj, s in af.JUNCTION:
            if re.search(pat, ref):
                w = LDO_LOAD * (5.223 - 3.3) if w is None else w
                lim, add = tj, psi * w
        if lim is None:
            for pat, l, kind, s in af.RATINGS:
                if re.search(pat, mpn):
                    lim = l; break
        if lim is not None:
            rows.append((ref, lim, add, a, b0))
    for k in (0, 1):
        t10, t40 = runs[10.0][0]['banks'][k]['board_rise_K'], runs[40.0][0]['banks'][k]['board_rise_K']
        a = (t10 - t40) / (1 / 10 - 1 / 40)
        rows.append((f'U_BUCK_5V_BANK{k+1}', 125, 8.6 * runs[10.0][0]['banks'][k]['ic_W'], a, t10 - a / 10))
    return rows


def margin_no_sink(rows, h, air):
    return min(((lim - add - air - (a / h + b)), ref) for ref, lim, add, a, b in rows)


def sink_case(v, g, M, lim):
    h = h_air(v)
    (rA, TA, PA), (rB, TB, PB) = lt.run(h, g, 0.0), lt.run(h, g, 10.0)
    sA, sB = lt.site_temps(TA, M), lt.site_temps(TB, M)
    for k in (0, 1):
        sA[f'U_BUCK_5V_BANK{k+1}'] = rA['banks'][k]['board_rise_K']; sB[f'U_BUCK_5V_BANK{k+1}'] = rB['banks'][k]['board_rise_K']
    w = (PA - PB) / 10
    sink = lt.fin_sink(v)
    tp = sink['R_K_W'] * PA / (1 + sink['R_K_W'] * w)          # plate on the fin sink, rise above air
    site = {r: sA[r] + (sB[r] - sA[r]) / 10 * tp for r in lim if r in sA}
    rows = sorted((lim[r][0] - lim[r][1] - site[r], r) for r in site)   # margin = this - air
    return dict(v=v, h=round(h, 1), sink_R=sink['R_K_W'], plate_rise_K=round(tp, 1), plate_W=round(PA - w * tp, 2),
                room=[(round(m, 2), r) for m, r in rows[:5]], J_LIPO_rise_K=round(site['J_LIPO_UPS_BACKUP'], 1),
                J_EXP_B_4_rise_K=round(site['J_EXP_B_4'], 1),
                XF_ORIN_rise_K=round(max(site['XF_ORIN_1'], site['XF_ORIN_2']), 1))


def pdn(air):
    r_req = (85 - 10.52 - air) / 15.6
    v = next(x / 100 for x in range(20, 1000) if 1.25 * lt.fin_sink(x / 100, (61e-3, 58e-3), 21e-3)['R_K_W'] <= r_req)
    return r_req, v


def pdn2_R(q_ls):
    return 1 / (0.613 * (q_ls / 1.68) ** 0.8) + 1 / (2 * RHO * CP * q_ls * 1e-3)


def pdn2(air):
    r_req = 1.9 + (125 - 75.46 - air) / 17.7
    q = next(x / 100 for x in range(30, 3000) if pdn2_R(x / 100) <= r_req)
    return r_req, q


def main():
    import csv
    parts = {r['ref']: r for r in csv.DictReader(open(af.E / 'logic/parts.csv'))}
    out = dict(inlet_C=INLET, P_bay_W=P_BAY, rho_c=RHO * CP, channel_m2=A_CH)
    q3 = DESIGN_V * A_CH
    air3 = bay_air(q3)
    out['bay_air_at_3m_s_C'] = round(air3, 1)

    # logic, no sink
    rows = no_sink(parts)
    lo, hi = 0.5, 30.0
    for _ in range(60):                                    # smallest v whose h covers the bay air it creates
        v = (lo + hi) / 2
        if margin_no_sink(rows, h_air(v), bay_air(v * A_CH))[0] >= 0: hi = v
        else: lo = v
    v_ns = hi; h_ns = h_air(v_ns); air_ns = bay_air(v_ns * A_CH)
    r, T = af.solve(h_ns); chk = af.sites(T)               # check solve at the result
    worst = margin_no_sink(rows, h_ns, air_ns)
    m3 = margin_no_sink(rows, h_air(DESIGN_V), air3)
    out['logic_no_sink'] = dict(v_req=round(v_ns, 2), h_req=round(h_ns, 1), Q_L_s=round(v_ns * A_CH * 1e3, 1),
                                bay_air_C=round(air_ns, 1), binding=worst[1],
                                check_site_C=round(air_ns + chk[worst[1]][0], 1) if worst[1] in chk else None,
                                at_3m_s=dict(margin_K=round(m3[0], 1), binding=m3[1], ceiling_inlet_C=round(INLET + m3[0], 1)),
                                old_55C=dict(h_req=54.4, v_req=10.0))

    # logic, conducted land + fin sink
    b = bt.geometry(af.BOARD)
    lim = lt.limits({k: (v.get('mpn') or '') + ' ' + (v.get('value') or '') for k, v in parts.items()})
    lim['U_BUCK_5V_BANK1'] = (125, 8.6 * 2.43, 'TPS56C215 psi_JB'); lim['U_BUCK_5V_BANK2'] = (125, 8.6 * 2.81, 'TPS56C215 psi_JB')
    M = lt.masks(b); g = lt.g_land(b)[0]
    cases = []
    for v in SPEEDS:
        c = sink_case(v, g, M, lim)
        c['bay_air_C'] = round(bay_air(v * A_CH), 1)
        c['margin_K'] = round(c['room'][0][0] - c['bay_air_C'], 2)
        c['ceiling_inlet_C'] = round(INLET + c['margin_K'], 1)
        c['J_LIPO_C'] = round(c['bay_air_C'] + c['J_LIPO_rise_K'], 1)
        c['XF_ORIN_C'] = round(c['bay_air_C'] + c['XF_ORIN_rise_K'], 1)
        cases.append(c); print(json.dumps(c), flush=True)
    req = None
    for c0, c1 in zip(cases, cases[1:]):
        if c0['margin_K'] < 0 <= c1['margin_K']:
            req = c0['v'] + (c1['v'] - c0['v']) * -c0['margin_K'] / (c1['margin_K'] - c0['margin_K'])
    if cases[0]['margin_K'] >= 0:
        req = f"<= {cases[0]['v']}"
    out['logic_sink'] = dict(cases=cases, v_req=req if isinstance(req, str) else round(req, 2), old_55C=dict(v_req=3.0, R_allowed=3.67))

    # pdn and pdn2 at the 3 m/s bay air (whole-bay flow 9.9 L/s)
    rp, vp = pdn(air3)
    rq, qq = pdn2(air3)
    r_pdn = 1.25 * lt.fin_sink(1.5, (61e-3, 58e-3), 21e-3)['R_K_W']
    out['pdn'] = dict(R_req=round(rp, 2), v_fins_req=vp, Q_fins_L_s=round(lt.fin_sink(vp, (61e-3, 58e-3), 21e-3)['flow_L_s'], 2),
                      ceiling_inlet_C=round(INLET + (85 - 10.52 - air3 - 15.6 * r_pdn), 1), binding='whole board 85 C (X5R)',
                      old_55C=dict(R_req=1.24, v_fins_req=1.5))
    out['pdn2'] = dict(R_req=round(rq, 2), Q_req_L_s=qq, ceiling_inlet_C=round(INLET + (125 - 75.46 - air3 - 17.7 * (pdn2_R(2.1) - 1.9)), 1),
                       binding='hottest MOSFET 125 C', old_55C=dict(R_req=1.59, Q_req_L_s=2.1))
    # whole bay: flow that keeps bay air at the 55 C the boards were sized for, and the flow the logic stream gives
    out['bay'] = dict(Q_for_old_55C_L_s=round(P_BAY / (RHO * CP * (OLD_AIR - INLET)) * 1e3, 2), Q_at_3m_s_L_s=round(q3 * 1e3, 1),
                      rise_at_3m_s_K=round(air3 - INLET, 1))
    Path('inlet-rebase.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'logic_sink'}, indent=1))


if __name__ == '__main__':
    main()
