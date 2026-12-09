#!/usr/bin/env python3
"""Sim 2: the ideal-diode stage (LM5050-1 and three HYG015N10NS1TA, Q_ID_1-3) when braking turns into motoring.

While the motors return energy, VBAT_PROT rises above the battery and the LM5050-1 turns the three transistors off
(gates to their sources). When the motors draw again, VBAT_PROT falls below the battery and the motor current flows
through the three body diodes until the controller's charge pump (32 uA typical, 20 uA minimum) has charged the three
gates past threshold. This script measures that interval, the heat it puts into each transistor and the extra rail
sag, and judges the heat against the transistor's thermal impedance for one event and for repeated events.

Circuit (electronics/pdn/netlist.csv): battery (Rb, Lb) -> VBAT_RAW (C_RAW_HF) -> Q_ID_1-3 (source on VBAT_RAW,
drain on VBAT_PROT, 10 ohm each from ID_GATE) -> VBAT_PROT (C_PROT_BULK, C_PROT_1-4) -> R_SHUNT and Q_HS_1-3 (on;
0.6 mohm together) -> motor rail (board polymer capacitance) with the brake as a clamp and the motors as a current
source: -15 A (returning) until 1 ms, then +60 or +100 A within 100 us. LM5050-1 is TI's model, unchanged (32 uA),
or a copy with its charge-pump source set to the datasheet minimum 20 uA (the only edit). VS from VBAT_PROT through
R_ID_VS 100 ohm and C_ID_VS 100 nF; GND through D_ID_GND (SS210) to ground; OFF tied to GND.

Inputs and their sources: inputs/sim2-inputs.csv (written by this script). Results: results/sim2-reversal.json,
plots/sim2-reversal.png.  Run: python sim2_reversal.py; python sim2_reversal.py bench (bench prediction)
"""
import csv
import json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import spice
import hyg015
from validate_hyg015 import dut
from refs import cite

HERE = Path(__file__).resolve().parent
LIB = spice.lib('LM5050-1_pwl.LIB')

# name, value, unit, source, kind, confidence
INPUTS = [
    ('VB', 42.0, 'V', cite('SIMPY', 'line 69, VB = [30, 42, 58.8]; middle value. The gate-charge time does not depend on it '
                       'within the LM5050-1 IGATE(ON) test range 12-75 V'), 'our-estimate', 'pack range 30-58.8 V'),
    ('Rb', 0.015, 'ohm', cite('SIMPY', 'line 125, 15-60 mohm battery and cable; lower end gives the fastest rail fall'),
     'our-estimate', 'low'),
    ('Lb', 1.0e-6, 'H', cite('SIMPY', 'line 125, 0.5-1.5 uH'), 'our-estimate', 'low'),
    ('C_RAW_HF', 100e-9, 'F', cite('NETLIST', 'C_RAW_HF 100 nF 100 V X7R'), 'datasheet', 'high'),
    ('C_PROT_BULK', 176e-6, 'F', cite('NETLIST', 'C_PROT_BULK 220 uF polymer, user fitted; -20 %'), 'datasheet',
     'medium'),
    ('ESR_PROT_BULK', 0.030, 'ohm', cite('NETLIST', 'parts.csv C_PROT_BULK "30mohm"'), 'datasheet', 'medium'),
    ('C_PROT_1_4', 9.4e-6, 'F', cite('NETLIST', 'C_PROT_1-4 4 x 4.7 uF 100 V X7R 1210, half left at 42 V DC bias'),
     'our-estimate', 'medium'),
    ('R_HS_PATH', 0.6e-3, 'ohm', cite('NETLIST', 'R_SHUNT 0.2 mohm + Q_HS_1-3 at 1.2 mohm each in parallel') + '; '
     + cite('HYG', 'p.2 RDS(on) 1.2 mohm typ at 10 V'), 'datasheet', 'high'),
    ('C_RAIL', 0.8 * 1.084e-3, 'F', cite('RIPPLE', 'BOARD_NOMINAL 1.084 mF, -20 %'), 'our-estimate', 'medium'),
    ('V_BRAKE', 42.0 * 1.0187, 'V', cite('SIMPY', 'line 452: brake starts at 1.0187 x battery'), 'our-limit', 'high'),
    ('I_RETURN', 15.0, 'A', 'Ours: below the 16.7 A a 2.2 ohm brake takes at 36 V (SIMULATION-PLAN.md section 7); '
     'sets only the starting state', 'our-estimate', 'low'),
    ('I_MOTOR', '60; 100', 'A', cite('DEC', 'P51: 60 A rail budget') + '; 100 A from SIMULATION-PLAN.md row 2 as an upper case',
     'our-estimate', 'medium'),
    ('T_RAMP', 100e-6, 's', 'Ours: motor current reversal time; the result does not depend on it while it is short '
     'against the 5-15 ms gate charge', 'our-estimate', 'low'),
    ('R_ID_G', 10.0, 'ohm', cite('NETLIST', 'R_ID_G1-3'), 'datasheet', 'high'),
    ('R_ID_VS / C_ID_VS', '100 ohm / 100 nF', '', cite('NETLIST', 'R_ID_VS, C_ID_VS'), 'datasheet', 'high'),
    ('IGATE(ON)', '20 min / 32 typ / 41 max', 'uA', cite('LM5050', 'p.5 Electrical Characteristics, VIN 12-75 V'),
     'datasheet', 'high'),
    ('LM5050-1 model', 'LM5050-1.LIB (as LM5050-1_pwl.LIB), I1 = 32 uA', '', cite('LM5050LIB', 'line 56 I1 IN GATE DC 32u'), 'vendor-model',
     'checked in validate_vendor.py'),
    ('HYG015 model', 'fig5 and fig10 variants', '', 'Ours: hyg015.py, from ' + cite('HYG', 'Figs. 5, 8, 9, 10'),
     'datasheet', 'checked in validate_hyg015.py'),
    ('IPT015N10N5_L1', 'cross-check transistor', '', cite('IFXLIB'), 'vendor-model', 'reproduces its own datasheet'),
    ('Body diode VSD', '0.71 V at 10 A, 0.82 V at 100 A, 25 C', 'V', cite('HYG', 'p.5 Fig. 8'), 'datasheet', 'high'),
    ('VSD max', 1.2, 'V', cite('HYG', 'p.2 VSD max at 100 A'), 'datasheet', 'high'),
    ('Gate capacitance at VDS ~ 0', 19e-9, 'F', cite('HYG', 'p.5 Fig. 10, slope above the plateau: (205-111) nC / 5 V'),
     'datasheet', 'medium'),
    ('Vth', '2 / 3 / 4', 'V', cite('HYG', 'p.2 VGS(th)'), 'datasheet', 'high'),
    ('Zth', 'Fig. 4 x 0.35 K/W', 'K/W', cite('HYG', 'p.4 Fig. 4 and p.2 RthJC'), 'datasheet', 'medium'),
    ('Reversal rate', '2-10', '1/s', 'Ours: at most one bus reversal per foot strike; Tinfox walks at about 2 strides/s '
     'with four feet; no gait data in this repository', 'our-estimate', 'low'),
    ('Threshold spread case', '2.0 / 4.0 / 4.0', 'V', cite('HYG', 'p.2 VGS(th) min and max') + '; the one low part '
     'takes the current alone first', 'datasheet', 'high'),
]


def lm5050_lib(igate):
    """TI's file, or a copy whose only change is the charge-pump current (I1) set to igate."""
    if abs(igate - 32e-6) < 1e-9:
        return LIB
    src = Path(LIB).read_text()
    assert src.count('I1         IN GATE DC 32u') == 1
    out = HERE / 'models' / f'LM5050-1_I1_{igate * 1e6:.0f}u.LIB'
    out.parent.mkdir(exist_ok=True)
    out.write_text(f'* Copy of TI LM5050-1.LIB (SNVM010), TABLEs as exact pwl() (fetch_vendor.py), with I1 set to the datasheet minimum {igate * 1e6:.0f} uA '
                   '(SNVS629F p.5 IGATE(ON) min). No other change.\n'
                   + src.replace('I1         IN GATE DC 32u', f'I1         IN GATE DC {igate * 1e6:.0f}u'))
    return str(out)


SPREAD = (2.0, 4.0, 4.0)  # V: one transistor at the datasheet minimum threshold, two at the maximum


def run(kind, igate, imot, vb=42.0, rb=0.015, lb=1e-6, t_end=41e-3):
    if kind == 'spread':  # the fig5 model with its threshold moved; RDS(on) at 10 V stays 1.2 mohm
        inc = '\n'.join(hyg015.subckt(f'HYG{n}', 'fig5', vto=v) for n, v in zip((1, 2, 3), SPREAD))
        inst = 'X{n} {d} {g} {s} HYG{n}'
    else:
        inc, inst = dut(kind)
    fets = '\n'.join(f'VD{n} prot d{n} 0\nRG{n} gate g{n} 10\n' + inst.format(n=n, d=f'd{n}', g=f'g{n}', s='raw')
                     for n in (1, 2, 3))
    von = vb * 1.0187
    net = f"""sim2
.include {lm5050_lib(igate)}
{inc}
VB pack 0 {vb}
RB pack b1 {rb}
LB b1 raw {lb}
CRAW raw 0 100n
{fets}
XU vs idg idg raw gate prot LM5050-1
RVS prot vs 100
CVS vs idg 100n
DG idg 0 DSS
.model DSS D(Is=1e-5 N=1.3 Rs=0.05)
CPB prot cpb 176u
RPB cpb 0 30m
CPC prot 0 9.4u
RHS prot bus 0.6m
CR bus 0 {0.8 * 1.084e-3}
BBR bus 0 I={{V(bus) > {von} ? (V(bus) - {von}) / 0.01 : 0}}
IL bus 0 PWL(0 -15 1m -15 1.1m {imot})
.tran 2u {t_end} 0 5u
.end"""
    r = spice.robust(net, ['time', 'v(raw)', 'v(prot)', 'v(gate)', 'v(g1)', 'i(vd1)', 'i(vd2)', 'i(vd3)', 'v(bus)',
                           'i(vb)'])
    t = r['time']
    vsd = r['v(raw)'] - r['v(prot)']
    isd = -np.array([r[f'i(vd{n})'] for n in (1, 2, 3)])
    p = vsd * isd
    k = t > 1e-3
    # Event: from the motor step until VBAT_RAW - VBAT_PROT has fallen below 0.1 V (the channel carries the current;
    # a body diode carries under 0.1 A below 0.59 V, Fig. 8)
    on = k & (vsd > 0.1)
    t0 = t[np.argmax(on)]; t1 = t[len(t) - 1 - np.argmax(on[::-1])]
    e = np.array([np.trapezoid(np.where(on, p[n], 0), t) for n in range(3)])
    vgs_end = float(np.interp(t1, t, r['v(g1)'] - r['v(raw)']))
    return dict(kind=kind, igate_uA=igate * 1e6, imot_A=imot, t_event_ms=(t1 - t0) * 1e3,
                e_fet_J=e.tolist(), e_total_J=float(e.sum()), peak_vsd_V=float(vsd[k].max()),
                peak_p_fet_W=float(p[:, k].max()), vgs_at_end_V=vgs_end, solver=spice.used[-1],
                wave=dict(t=t, vsd=vsd, vgs=r['v(g1)'] - r['v(raw)'], i1=isd[0], prot=r['v(prot)'], raw=r['v(raw)']))


def bound(igate, imot, vth=4.0, vgs_full=None):
    """Closed form from datasheet numbers alone: the three gates (19 nF each at VDS ~ 0, Fig. 10) charge at igate to
    the voltage where one transistor's channel carries imot/3 below 0.5 V. Fig. 5 (typical part, Vth about 3.2 V)
    carries 110 A at VGS 5 V and VDS 0.25 V, so 5 V plus the 0.8 V to the 4 V maximum threshold is enough for 33 A.
    Energy is at most VSD(I/3) x I x t with VSD from Fig. 8 at 25 C (the hot curve is lower)."""
    vgs_full = 5.0 + (vth - 3.2) if vgs_full is None else vgs_full
    t = 3 * 19e-9 * vgs_full / igate
    x, y = hyg015.sheet('fig8', 'Tj=25C'); o = np.argsort(y)
    vf = float(np.interp(np.log(imot / 3), np.log(y[o]), x[o]))
    return dict(t_bound_ms=t * 1e3, vf_V=vf, e_bound_total_J=vf * imot * t, e_bound_fet_J=vf * imot / 3 * t)


def bench():
    """Bench prediction (BRINGUP-pdn.md step 4): the second supply has pushed VBAT_PROT above VBAT_RAW, then a 2 A
    load draws from the rail. Predicts the gate ramp of Q_ID (VGS from 1 V to 3 V, set only by IGATE(ON) and the gate
    capacitance at VDS near -0.7 V) and the time until the channel carries the current. Written to
    results/sim2-bench.json."""
    out = []
    for kind in ('fig5', 'fig10'):
        for ig in (20e-6, 32e-6, 41e-6):
            r = run(kind, ig, 2.0, t_end=31e-3); w = r['wave']; k = w['t'] > 1e-3
            t1 = w['t'][k][np.argmax(w['vgs'][k] > 1.0)]; t3 = w['t'][k][np.argmax(w['vgs'][k] > 3.0)]
            out.append(dict(kind=kind, igate_uA=ig * 1e6, ramp_V_per_ms=2.0 / (t3 - t1) / 1e3,
                            t_event_ms=r['t_event_ms'], vgs_at_end_V=r['vgs_at_end_V'],
                            hand_ramp_V_per_ms=ig / (3 * 19e-9) / 1e3))
            print('bench', {k_: (round(v, 3) if isinstance(v, float) else v) for k_, v in out[-1].items()}, flush=True)
    (HERE / 'results' / 'sim2-bench.json').write_text(json.dumps(out, indent=1, default=float) + '\n')


def main():
    with open(HERE / 'inputs' / 'sim2-inputs.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['name', 'value', 'unit', 'source', 'kind', 'confidence']); w.writerows(INPUTS)
    res = []
    for kind in ('fig5', 'fig10', 'spread', 'ipt015'):
        for igate in (32e-6, 20e-6):
            for imot in (60.0, 100.0):
                r = run(kind, igate, imot); b = bound(igate, imot); r.update(b)
                # with a threshold spread one transistor can carry the whole current: bound it by the total
                r['e_bound_busiest_J'] = b['e_bound_total_J'] if kind == 'spread' else b['e_bound_fet_J']
                # Thermal: the event as a rectangular pulse of its mean power in the busiest transistor
                ef = max(r['e_fet_J']); tp = r['t_event_ms'] * 1e-3; pf = ef / tp
                r['rise_single_K'] = pf * hyg015.zth(tp)
                r['rise_repeat_K'] = {f'{f} /s': hyg015.repeated_rise(pf, tp, 1 / f) for f in (2, 5, 10)}
                r['mean_power_fet_W'] = {f'{f} /s': ef * f for f in (2, 5, 10)}
                res.append(r)
                print(f"{kind:6s} {igate * 1e6:3.0f} uA {imot:5.0f} A: event {r['t_event_ms']:5.2f} ms (bound "
                      f"{b['t_bound_ms']:5.2f}), energy {r['e_total_J']:.3f} J total, busiest {ef:.3f} J (bound "
                      f"{r['e_bound_busiest_J']:.3f}), split {[round(x, 3) for x in r['e_fet_J']]}, peak VSD "
                      f"{r['peak_vsd_V']:.2f} V, rise {r['rise_single_K']:.1f} K single, "
                      f"{r['rise_repeat_K']['10 /s']:.1f} K at 10/s; {r['solver']}", flush=True)
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.4))
    for r in res:
        if r['imot_A'] != 100:
            continue
        w = r['wave']; ls = '-' if r['igate_uA'] > 25 else '--'
        lab = f"{r['kind']}, {r['igate_uA']:.0f} uA"
        ax[0].plot((w['t'] - 1e-3) * 1e3, w['vgs'], ls, label=lab)
        ax[1].plot((w['t'] - 1e-3) * 1e3, w['vsd'], ls, label=lab)
        ax[2].plot((w['t'] - 1e-3) * 1e3, w['i1'], ls, label=lab)
    ax[0].set(xlabel='ms after the motors start drawing', ylabel='VGS of Q_ID_1 (V)', title='Gate recovery, 100 A', xlim=(-1, 40))
    ax[1].set(xlabel='ms', ylabel='VBAT_RAW - VBAT_PROT (V)', title='Drop across the ideal diode (rail sag)', xlim=(-1, 40))
    ax[2].set(xlabel='ms', ylabel='A', title='Current in Q_ID_1 (source to drain)', xlim=(-1, 40))
    ax[0].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(HERE / 'plots' / 'sim2-reversal.png', dpi=110)
    for r in res:
        r.pop('wave')
    (HERE / 'results' / 'sim2-reversal.json').write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    import sys
    bench() if 'bench' in sys.argv[1:] else main()
