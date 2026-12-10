#!/usr/bin/env python3
"""Convection the logic board needs so every part stays inside its rating at 55 C air.

Model: buck_thermal.evaluate() on the fitted board (same heat sources: both TPS56C215 stages at
the 91 % budget efficiency, eFuses, LDO, hubs, CAN, modules, copper loss at each case), with
radiation off (bay walls near air temperature; this leaves radiation as margin) and a uniform
convection coefficient h on both faces. Convection-only makes the rise independent of the air
temperature, so each site is 55 C + rise.

Method, from the structure of the sheet equation (K + h S) theta = q:
  the board-mean rise is Q / (2 A h); the local excess of a site over the mean comes from lateral
  spreading and changes slowly with h. So each site follows theta_i(h) ~ a_i / h + b_i.
  Two solves (h = 10 and 40 W/m2K) give a_i and b_i; each site's rating gives
  h_i = a_i / (limit_i - 55 - b_i); the board needs max h_i. A third solve at that h checks it.

Site temperature: hottest 0.5 mm cell under the part's pads. Junction parts add psi_JB x P.

usage (from electronics/): tools/.venv/bin/python layout/logic/airflow.py   (writes airflow.json; about 10 min)
"""
import json, os, re, sys
from pathlib import Path
E = Path(__file__).resolve().parents[2]
for p in (E / 'layout/logic', E / 'tools', E / 'logic'):
    sys.path.insert(0, str(p))
os.chdir(E / 'layout/logic')
import numpy as np
from shapely.ops import unary_union
import buck_thermal as bt, thermal_sheet as ts
from finish_layout import pad_shape, F

AIR = 55.0                      # D75 body-air bound
BOARD = E / 'tools/out/logic/logic.kicad_pcb'
POWER = Path('bank-balance/confirmed/power.json')
# (pattern on MPN or value, limit at the part, kind, source)
RATINGS = [
    (r'GHS-TBT', 85, 'site', 'JST GH, -25..85 C including current self-heating'),
    (r'TYPE-C-31-M-12', 80, 'site', 'HRO TYPE-C-31-M-12 drawing (LCSC C165948, rev A) note 5: -30..80 C'),
    (r'^CH334R', 85, 'site', 'WCH CH334, TA -40..85 C'),
    (r'^TCA9534', 85, 'site', 'TI TCA9534, TA -40..85 C'),
    (r'X322512MSB4SI', 85, 'site', 'YXC crystal, -40..85 C'),
    (r'TJ-S1615', 85, 'site', 'status LED, -40..85 C'),
    (r'^CL(10|21|31)A', 85, 'site', 'Samsung X5R MLCC, -55..85 C'),
    (r'YZ02615125R', 70, 'site', 'Xinyangze YZ02615125R-01 drawing (A.0, 2025-09-23) note 5: -20..70 C'),
    (r'YZ113915125R', 85, 'site', 'Xinyangze YZ113915125R-01 drawing (A.0, 2018-01-18) p. 3 note 5: -40..85 C'),
    (r'TS-1187A', 85, 'site', 'XKB switch, -30..85 C'),
    (r'BSMD1812', 85, 'site', 'BHFUSE PTC, -40..85 C ambient'),
    (r'PM2.54|PZ2.54', 105, 'site', 'pin header/socket housing, 105 C class'),
    (r'XT60', 120, 'site', 'Amass XT60, -20..120 C'),
    (r'T508', 105, 'site', 'blade clip; fuse rerating separate (D75)'),
    (r'TCAN1042HGV|LVC1G17Q|USBLC6-2SC6Y|SN74LV1T34|TJA1051', 125, 'site', 'TA -40..125 C'),
    (r'X7R|^CL10B|^CL21B', 125, 'site', 'X7R MLCC, 125 C'),
    (r'SRP1265A', 125, 'site', 'Bourns SRP1265A, -55..125 C incl. self-heating'),
    (r'B5819W|AO340|BSS138|0603WAF|1206W4F|RT0603', 125, 'site', 'junction/film 125 C or higher, negligible loss'),
]
# junction parts: (ref pattern, watts, psi_JB K/W, TJ limit, source)
JUNCTION = [
    (r'U_EFUSE_FAN_\d$', 2**2*.045, 40, 125, 'TPS259470A fan eFuse at the D84 2 A, 45 mOhm; psi_JB screen 40 K/W'),
    (r'U_USBC_PORT_\d$', 3**2*.055, 40, 125, 'TPS25810 OUT switch at 3 A, 55 mOhm max at TJ <= 125 C; psi_JB screen 40 K/W'),
    (r'U_EFUSE_ORIN$', 3.91**2*.0084, 40, 125, 'TPS259814L at 3.91 A (45 W); psi_JB screen 40 K/W'),
    (r'U_LDO_3V3_CLEAN$', None, 15, 125, 'TLV1117LV SOT-223; psi_JB screen 15 K/W'),
    (r'U_USBC_UP_CC$', 3**2*.055, 40, 125, 'TPS25810 OUT switch for the Orange Pi at 3 A, 55 mOhm max (2026-12-07); psi_JB screen 40 K/W'),
]


def solve(h):
    cap = {}
    def wrap(*a, **k):
        cap['r'] = ts.solve_sheet(*a, **k); return cap['r']
    bt.solve_sheet = wrap
    r = bt.evaluate(BOARD, POWER, efficiency=.91, radiation=False, convection=h)
    return r, cap['r'][1]


def sites(T):
    b = bt.geometry(BOARD)
    out = {}
    for f in b.b.GetFootprints():
        pads = [p for p in f.Pads()]
        if not pads:
            continue
        geom = unary_union([pad_shape(p, F) for p in pads if not pad_shape(p, F).is_empty] or
                           [pad_shape(pads[0], pads[0].GetLayer())])
        m = b.raster([], [geom], h=.5, holes=False) > 0
        v = T[m[:T.shape[0], :T.shape[1]]] if m.any() else np.array([])
        v = v[~np.isnan(v)]
        if v.size:
            out[f.GetReference()] = (float(v.max()), f.GetValue())
    return out


def main():
    import csv
    parts = {r['ref']: r for r in csv.DictReader(open(E / 'logic/parts.csv'))}
    hs = (10.0, 40.0)
    runs = {h: solve(h) for h in hs}
    S = {h: sites(T) for h, (r, T) in runs.items()}
    from power_check import LDO_LOAD
    rows = []
    for ref, (t10, val) in S[10.0].items():
        t40 = S[40.0][ref][0]
        a = (t10 - t40) / (1 / 10 - 1 / 40); b0 = t10 - a / 10
        mpn = (parts.get(ref, {}).get('mpn') or '') + ' ' + (parts.get(ref, {}).get('value') or val)
        lim = add = None; src = ''
        for pat, w, psi, tj, s in JUNCTION:
            if re.search(pat, ref):
                w = LDO_LOAD * (5.223 - 3.3) if w is None else w
                lim, add, src = tj, psi * w, s
        if lim is None:
            for pat, l, kind, s in RATINGS:
                if re.search(pat, mpn):
                    lim, add, src = l, 0.0, s; break
        if lim is None:
            continue
        room = lim - AIR - add - b0
        need = a / room if room > 0 else float('inf')
        rows.append(dict(ref=ref, mpn=mpn.strip(), limit=lim, rise10=round(t10, 1), rise40=round(t40, 1),
                         a=round(a, 1), b=round(b0, 2), self_K=round(add, 1), h_need=round(need, 1), source=src))
    # TPS56C215 junctions: board within 1 mm of the body (buck_thermal) + 8.6 K/W x IC watts; limit 125 C (150 C max)
    for k in (0, 1):
        r10, r40 = runs[10.0][0]['banks'][k], runs[40.0][0]['banks'][k]
        t10, t40 = r10['board_rise_K'], r40['board_rise_K']
        a = (t10 - t40) / (1 / 10 - 1 / 40); b0 = t10 - a / 10
        add = 8.6 * r10['ic_W']
        rows.append(dict(ref=f'U_BUCK_5V_BANK{k+1}', mpn='TPS56C215', limit=125, rise10=t10, rise40=t40, a=round(a, 1),
                         b=round(b0, 2), self_K=round(add, 1), h_need=round(a / (125 - AIR - add - b0), 1),
                         source='TI TPS56C215 TJ 150 C max; 125 C design limit; psi_JB 8.6 K/W'))
    rows.sort(key=lambda r: -r['h_need'])
    h_req = rows[0]['h_need']
    r, T = solve(h_req)
    chk = sites(T)
    worst = []
    for row in rows[:12]:
        if row['ref'].startswith('U_BUCK'):
            k = int(row['ref'][-1]) - 1
            t = AIR + r['banks'][k]['board_rise_K'] + row['self_K']
        else:
            t = AIR + chk[row['ref']][0] + row['self_K']
        worst.append(dict(row, at_h_req_C=round(t, 1)))
    out = dict(air_C=AIR, model='buck_thermal sheet, 91 % buck efficiency, convection only, both faces',
               total_W=r['total_W'], h_required_W_m2K=h_req, binding=worst,
               J_LIPO_site_C=round(AIR + chk['J_LIPO_UPS_BACKUP'][0], 1), all_rows=rows)
    Path('airflow.json').write_text(json.dumps(out, indent=1) + '\n')
    print('total heat', round(r['total_W'], 2), 'W; required h', h_req, 'W/m2K per face')
    for w in worst:
        print(f"  {w['ref']:22s} {w['mpn'][:24]:24s} lim {w['limit']} C  need h {w['h_need']}  at h_req {w['at_h_req_C']} C")
    print('J_LIPO site', out['J_LIPO_site_C'], 'C')


if __name__ == '__main__':
    main()
