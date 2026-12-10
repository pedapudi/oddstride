#!/usr/bin/env python3
"""Logic-board inlet ceiling and minimum air speed with the makers' contact ratings (Neon review R5, 2026-12-09).

What changed from inlet_rebase.py (2026-12-05):
  - ratings (airflow.RATINGS): spring contacts YZ02615125R-01 70 C (Xinyangze drawing A.0 note 5, -20..70 C) and
    USB-C receptacles TYPE-C-31-M-12 80 C (HRO drawing rev A note 5, -30..80 C); both were 85 C, "assumed";
  - heat: the model is the current mounted one (copper_weight.mounted_logic, as curve_thermal.py ran it on
    2026-12-09), not inlet_rebase's sheet. Its sources are post-spec.json's: all three TPS25810 switches at their
    margin current (ports 1 and 2, the Orange Pi's U_USBC_UP_CC; inlet_rebase charged the last 37 mW), the RT6243B
    dies from Richtek's efficiency curve (curve_thermal.die_w; inlet_rebase used the TPS56C215 at a flat 91 %),
    the XIAO module watts spread over each module body, and post.py's copper loss map;
  - air speed: mounted_logic holds h = 20.7 W/m2K and the 3.67 K/W fin sink of 3 m/s. Here both follow the speed
    with inlet_rebase's own relations (tripped flat plate h(v); land_thermal.fin_sink(v)), and the bay air is
    inlet + P_bay / (rho c Q) with P_bay = 56 W less the 16.6 W logic share it was built on plus this model's
    logic heat. The model is linear and convection-only, so every rise is independent of the inlet: the ceiling at a
    speed is 35 C + the smallest margin there.
Fitted parts only (populate 1): J_USBC_SUP is not fitted.

usage (from electronics/tools): ../layout/logic/neon_thermal.py   writes layout/logic/copper/neon-r5-*.json
       ../layout/logic/neon_thermal.py --cached   rejudges existing solves after the spring-contact rating change
"""
import csv, hashlib, json, re, sys
from pathlib import Path
E = Path.cwd().parent; sys.path[:0] = [str(E / 'tools'), str(E / 'layout'), str(E / 'layout/logic')]
import numpy as np
import curve_thermal as ct            # module level: copper_weight, post, the digitised RT6243B curve
import post

OUT = E / 'layout/logic/copper'; TAG = 'neon-r5'
INLET, P_BAY_0, LOGIC_0 = 35.0, 56.0, 16.6       # inlet_rebase.py
RHO, CP, A_CH = 1.127, 1007.0, 0.110 * 0.030
SPEEDS = (1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 5.0, 6.0)
POGO = r'YZ02615125R|YZ113915125R'


def h_air(v, L=0.110, k=0.0293, nu=1.995e-5, pr=0.70):          # inlet_rebase.h_air
    return 0.037 * (v * L / nu) ** 0.8 * pr ** (1 / 3) * k / L


def spec_with_curve():
    spec = json.loads((E / 'layout/logic/post-spec.json').read_text())
    loads = {k: sum(p['amps'] for n in spec['dc'] if n['net'] == net for p in n['paths']) for k, net in ((1, '+5V_SYS'), (2, '+5V_USBC_BANK2'))}
    for s in spec['thermal']['sources']:
        for k in (1, 2):
            if s['ref'] == f'U_BUCK_5V_BANK{k}': s['w'] = round(ct.die_w(loads[k])[3], 5)
    return spec


def judge_cached():
    """Change just the pogo limit, using each group's hottest site from the mounted solve."""
    import airflow

    saved = json.loads((OUT / f'{TAG}-speeds.json').read_text())
    with (E / 'logic/parts.csv').open() as stream:
        contacts = {r['mpn'] for r in csv.DictReader(stream)
                    if r['populate'] == '1' and r['ref'].startswith('POGO_XIAO')}
    mpn, = contacts
    limit = next(limit for pattern, limit, _, _ in airflow.RATINGS if re.search(pattern, mpn))
    for case in saved['cases']:
        pogo = dict(case['worst_pogo'], mpn=mpn, limit_c=limit)
        pogo['margin_k'] = round(limit - pogo['temperature_c'], 2)
        binding = min((pogo, case['worst_usbc'], case['worst_other']), key=lambda row: row['margin_k'])
        print(json.dumps(dict(v_m_s=case['v_m_s'], worst_pogo=pogo, binding=binding,
                              ceiling_inlet_c=round(saved['inlet_c'] + binding['margin_k'], 1))))


def main():
    spec = spec_with_curve(); sp = OUT / f'{TAG}-spec.json'; sp.write_text(json.dumps(spec, indent=1))
    cap = {}; orig = post.thermal_check
    def capture(board, spec_, copper, part_heat):
        cap.update(board=board, spec=spec_, copper=copper); return orig(board, spec_, copper, part_heat)
    post.thermal_check = capture
    sys.argv = ['post.py', 'out/logic', '--spec', str(sp), '--out', str(OUT / f'{TAG}-post.json'), '--no-map']
    post.main()
    board, spec, copper = cap['board'], cap['spec'], cap['copper']
    import land_thermal as land                     # imports airflow (RATINGS), which changes the working directory
    fitted = {r['ref']: r for r in csv.DictReader((E / 'logic/parts.csv').open()) if r['populate'] == '1'}
    # copper_weight.mounted_logic, with h and the sink resistance as arguments
    g, _, area = land.g_land(board)
    ny, nx = (int(np.ceil(n * board.h / .5)) for n in copper.shape)
    q = np.zeros((ny, nx)); i, j = np.indices(copper.shape)
    np.add.at(q, (((i + .5) * board.h / .5).astype(int), ((j + .5) * board.h / .5).astype(int)), copper)
    sources = []
    for s in spec['thermal']['sources']:
        if s['ref'].startswith('U_XIAO_'):
            fp = board.b.FindFootprintByReference(s['ref'])
            body = next(it.GetBoundingBox() for it in fp.GraphicalItems() if it.GetLayer() == post.pcb.F_Fab)
            sources.append(dict(rect_mm=[post.mm(x) for x in (body.GetLeft(), body.GetTop(), body.GetRight(), body.GetBottom())], w=s['w']))
        else:
            sources.append(s)
    power = {s['ref']: s['w'] for s in spec['thermal']['sources']}
    ratings = {r: x for r, x in land.limits({r: p['mpn'] for r, p in fitted.items()}).items()}
    for ref in list(ratings) + [r for r in power if r.startswith('U_BUCK_5V_BANK')]:
        for pattern, _, psi, tj, basis in land.af.JUNCTION:
            if re.search(pattern, ref) and ref in power: ratings[ref] = (tj, psi * power[ref], basis)
        if ref.startswith('U_BUCK_5V_BANK'): ratings[ref] = (125, 8.6 * power[ref], 'RT6243B, estimated junction-to-board')
    M = land.masks(board)

    def at_speed(v):
        h = h_air(v); R = land.fin_sink(v)['R_K_W']
        land.STATE.update(g=g, theta_p=0.); land.solve_land(board, sources, 0., h, copper_w=q); p0 = land.STATE['plate_W']
        land.STATE['theta_p'] = 10.; land.solve_land(board, sources, 0., h, copper_w=q)
        cond = (p0 - land.STATE['plate_W']) / 10; plate = R * p0 / (1 + R * cond)
        land.STATE['theta_p'] = plate; bal, rise = land.solve_land(board, sources, 0., h, copper_w=q)
        heat = bal['total_heat_w']; air = INLET + (P_BAY_0 - LOGIC_0 + heat) / (RHO * CP * v * A_CH)
        sites = land.site_temps(rise, M)
        rows = sorted((dict(ref=r, mpn=fitted.get(r, {}).get('mpn', 'RT6243BGQVF'), limit_c=lim,
                            temperature_c=round(air + sites[r] + add, 2), margin_k=round(lim - air - sites[r] - add, 2))
                       for r, (lim, add, _) in ratings.items() if r in sites), key=lambda x: x['margin_k'])
        worst = lambda pat: next(x for x in rows if re.search(pat, x['mpn']))
        out = dict(v_m_s=v, h_w_m2k=round(h, 1), sink_K_W=R, heat_w=round(heat, 2), bay_air_c=round(air, 2),
                   plate_c=round(air + plate, 1), margin_k=rows[0]['margin_k'], binding=rows[0]['ref'],
                   ceiling_inlet_c=round(INLET + rows[0]['margin_k'], 1),
                   worst_pogo=worst(POGO), worst_usbc=worst('TYPE-C-31-M-12'),
                   worst_other=next(x for x in rows if not re.search(POGO + '|TYPE-C-31-M-12', x['mpn'])), tightest=rows[:12])
        print(json.dumps({k: out[k] for k in ('v_m_s', 'bay_air_c', 'plate_c', 'margin_k', 'binding', 'ceiling_inlet_c')}),
              'pogo', out['worst_pogo']['ref'], out['worst_pogo']['temperature_c'], 'usbc', out['worst_usbc']['ref'],
              out['worst_usbc']['temperature_c'], 'other', out['worst_other']['ref'], out['worst_other']['temperature_c'], flush=True)
        return out

    cases = [at_speed(v) for v in SPEEDS]
    v_min = None
    for a, b in zip(cases, cases[1:]):
        if a['margin_k'] < 0 <= b['margin_k']:
            v_min = round(a['v_m_s'] + (b['v_m_s'] - a['v_m_s']) * -a['margin_k'] / (b['margin_k'] - a['margin_k']), 2)
    if cases[0]['margin_k'] >= 0: v_min = f"<= {cases[0]['v_m_s']}"
    res = dict(inlet_c=INLET, board_sha256=hashlib.sha256((E / 'tools/out/logic/logic.kicad_pcb').read_bytes()).hexdigest(), model='copper_weight.mounted_logic at h(v) and fin_sink(v)',
               v_min_m_s_at_35c_inlet=v_min, cases=cases)
    (OUT / f'{TAG}-speeds.json').write_text(json.dumps(res, indent=1, default=float) + '\n')
    print('minimum air speed at a 35 C inlet:', v_min)


if __name__ == '__main__':
    judge_cached() if sys.argv[1:] == ['--cached'] else main()
