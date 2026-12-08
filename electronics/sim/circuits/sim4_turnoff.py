#!/usr/bin/env python3
"""Sim 4: the three parallel main switches (Q_HS_1-3, HYG015N10NS1TA) turning off at the short-circuit trip and at
E-stop: how the current and the switching energy divide between them, the drain-source peak, and gate ringing.

The TPS48111-Q1 pulls HS_GATE_COMMON to its SRC pin (VBUS_MOTOR) through PD; each transistor's gate hangs on that
node through its own gate resistor R_HS_G1-3 (22 ohm as first built; 120 ohm since 2026-12-08, chosen by design()
below). Turn-off at the trip and at E-stop is the same event at different currents: the
trip and INP paths differ only in the delay before PD acts (tSC 1.6 us max, tPD(INP_L) 1 us max), and the current is
held by inductance during that delay. A hard short, where the current keeps rising during the delay, is covered by
electronics/pdn/sim.py and is not repeated here.

Circuit (electronics/pdn/netlist.csv): battery (Rb, Lb) -> VBAT_RAW (two SMDJ60CA, hot clamp as sim.py) -> Q_ID_1-3
on (0.4 mohm) -> VBAT_PROT (C_PROT_BULK, C_PROT_1-4, C_PROT_HF) -> R_SHUNT -> commutation-loop inductance -> the
three drains; sources (package 0.5 nH plus a per-transistor copper share) on VBUS_MOTOR; D_VBUS_NEG (MBRB30150CT)
from ground to VBUS_MOTOR; the motor rail beyond the core links (0.35 uH) as a capacitor carrying the load current.
The loop inductance is the deciding input. main() is the first sweep, at 22 ohm over 5-30 nH (the brake loop's
estimates on the same board), before the loop was extracted. loop_inductance.py has since extracted it from the
copper: 9.4-22.7 nH realistic, 36.0 nH upper bound. design() chooses R_HS_G1-3 at those loops; raised_trip() runs the
chosen value at a 340-469 A trip; bench() gives the bench E-stop prediction for BRINGUP-pdn.md. pins() splits the
loop at the shunt and adds the controller's drain-side pins (VS, CS+, CS-, ISCP: 60 V/us absolute maximum) with the
Kelvin traces, the INA238 filter and the candidate pin filters (decision P58, REPORT.md section 12).

Inputs: inputs/sim4-inputs.csv. Results: results/sim4-turnoff.json, plots/sim4-turnoff.png (main);
results/sim4-design.json, sim4-raised.json, sim4-bench.json, sim4-pins-all.json, sim4-bench-pins.json. Run: python
sim4_turnoff.py [gate | design [R ...] | raised | bench | bench-pins | pins | inputs]
"""
import csv
import itertools
import json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import spice
import hyg015
import tps48111
from refs import cite

HERE = Path(__file__).resolve().parent
T0 = 2e-6  # s, PD command

CASES = {  # threshold (V) and extra source inductance (H) for Q_HS_1, 2, 3
    'typical': ((hyg015.VTO['fig5'],) * 3, (0.0, 0.0, 0.0)),
    'spread': ((2.0, 4.0, 4.0), (0.0, 0.5e-9, 2e-9)),
}
DIODE = 'D(Is=2e-6 N=1.3 Rs=6m Cjo={cjo} Vj=0.5 M=0.5)'  # both halves of the MBRB30150CT

INPUTS = [
    ('VB', 58.8, 'V', cite('SIMPY', 'line 69, highest pack voltage'), 'our-limit', 'high'),
    ('Rb / Lb', '15 mohm / 1.5 uH', '', cite('SIMPY', 'line 125, lowest resistance and highest inductance (most stored '
     'energy)'), 'our-estimate', 'low'),
    ('TVS clamp', '81.1 V + 0.745/2 ohm', '', cite('SIMPY', 'line 99, two SMDJ60CA, hot') + '; ' + cite('NETLIST',
     'parts.csv D_TVS_IN_1: 96.8 V at 31 A'), 'datasheet', 'medium'),
    ('C_PROT_BULK', '176 uF, 30 mohm, 15 nH', '', cite('NETLIST', 'C_PROT_BULK 220 uF -20 %') + '; 15 nH lead '
     'inductance is ours (sim.py line 185)', 'our-estimate', 'medium'),
    ('C_PROT_1-4', '9.4 uF, 2 mohm, 0.5 nH', '', cite('NETLIST', '4 x 4.7 uF 1210, half left at 60 V') + '; ESR and '
     'ESL ours', 'our-estimate', 'medium'),
    ('R_SHUNT', 0.2e-3, 'ohm', cite('NETLIST'), 'datasheet', 'high'),
    ('Commutation loop L', 'main(): 5; 15; 30. design(): 9.4; 22.7; 36.0', 'nH', 'main(): ours, bounded by ' +
     cite('BRAKE', '10 nH copper and 27.1 nH routed estimates for the brake loop') + '. design(): extracted from the '
     'copper by loop_inductance.py (results/loop-inductance.json): 9.4-22.7 nH realistic, 36.0 nH post.py upper '
     'bound', 'our-estimate', 'medium; deciding'),
    ('Source L per transistor', 'package 0.5 nH + 0 / 0.5 / 2 nH copper', 'H', 'Package: ' + cite('IFXLIB',
     'IPT015N10N5_L1 LS 0.5 nH, same TOLL package') + '. Copper share ours: Q_x_3 sits 11.25 mm from Q_x_1 '
     '(' + cite('DEC', 'P51') + ')', 'our-estimate', 'low'),
    ('Threshold', 'typical 3.21 V (model); spread 2.0 / 4.0 / 4.0 V', 'V', cite('HYG', 'p.2 VGS(th) 2 min, 4 max'),
     'datasheet', 'high'),
    ('R_HS_G1-3', 'main(): 22. design(): 22-150. Fitted: 120', 'ohm', cite('NETLIST') + '; 120 ohm chosen by design() '
     '(' + cite('DEC', 'P56') + ')', 'datasheet', 'high'),
    ('R(PD), I(PD)', '0.69 typ, 1.34 max ohm; 4 A', '', cite('TPS4811', 'section 6.5 GATE DRIVER OUTPUTS'),
     'datasheet', 'high'),
    ('V(BST-SRC)', 12.0, 'V', cite('TPS4811', 'section 6.5 test condition; charge pump off at 11.6-13 V'), 'datasheet',
     'high'),
    ('Trip current', '177; 242', 'A', 'tps48111.py from ' + cite('TPS4811', 'eq. 11 and I(ISCP) 13.7-17.6 uA') +
     ' with R_HS_ISCP 2.2 k and 1 % parts', 'datasheet', 'high'),
    ('Bench E-stop current', 20.0, 'A', 'Ours: a current the bench can make with the battery and a 3 ohm load, '
     'for the ring-frequency measurement in BRINGUP-pdn.md', 'our-estimate', 'high'),
    ('E-stop current', 60.0, 'A', cite('DEC', 'P51, 60 A rail budget'), 'our-estimate', 'medium'),
    ('D_VBUS_NEG capacitance', '400; 1600', 'pF at 4 V', cite('MBRB_KEC', 'p.1, 800 pF typical at 4 V, 1 MHz') +
     '; the fitted maker gives none (' + cite('MBRB_BC') + '); swept x0.5 and x2', 'datasheet', 'low'),
    ('D_VBUS_NEG forward', '0.93 V max at 15 A per half', 'V', cite('MBRB_BC', 'p.2 VFM'), 'datasheet', 'medium'),
    ('Core links', 0.35e-6, 'H', 'Ours: ' + 'electronics/layout/pdn/report-4.md line 365 (D86), per link',
     'our-estimate', 'low; not deciding over 10 us'),
    # pins() (decision P58)
    ('Pin slew limit', '60 (ours: 52, 15 % under it)', 'V/us', cite('TPS4811', 'section 6.1, voltage slew rate on '
     'drain side input pins VS, CS+, CS-, ISCP') + '; taken against GND, the reference of the ratings table',
     'datasheet', 'high'),
    ('Supply-side share of the loop', '4.0 (with 9.4 and 22.7); 2.5 (with 14.5); 8.3 (with 42.2 and 36.0)', 'nH',
     'results/loop-inductance.json: input capacitors to the shunt, at return widths x1, x2, x0.5', 'our-estimate',
     'medium; deciding for the as-built slew'),
    ('Kelvin trace L', '10 each (5 and 15 swept)', 'nH', 'Ours: 14-17 mm of 0.2 mm track on In1.Cu over the plane',
     'our-estimate', 'low; not deciding with the filter'),
    ('Pin capacitance', '10 (30 swept)', 'pF', 'Ours; the sheet gives none', 'our-estimate', 'low; not deciding'),
    ('Pin currents', 'ISCP 15.6 uA; CS- 183 uA; VS 0.65 mA', '', cite('TPS4811', 'section 6.5 I(ISCP), I(CS-), '
     'I(Q)'), 'datasheet', 'high'),
    ('R_HS_VS, C_HS_VIN', '100 ohm, 100 nF', '', cite('TPS4811', 'section 9.5 and table 9-3: R_VS about 100 ohm, '
     'C_VS 0.1-10 uF'), 'datasheet', 'high'),
    ('R_HS_KP, R_HS_KN; C_HS_KP, C_HS_KN', '4.7 ohm; 100 nF 100 V X7R, 50-100 nF effective at 58 V', '',
     cite('NETLIST') + '; the DC-bias range is ours (no curve for C28233 in hand)', 'our-estimate',
     'low; deciding for the margin (32 V/us at 50 nF, 22 at 100 nF)'),
    ('C_RAIL', 0.87e-3, 'F', cite('RIPPLE', 'BOARD_NOMINAL 1.084 mF, -20 %'), 'our-estimate', 'medium'),
    ('HYG015 ratings', 'VDSS 100 V, EAS 718 mJ, Tj 175 C, SOA 610 A for 10 us at 60 V', '', cite('HYG', 'p.1-2 and '
     'p.4 Fig. 3'), 'datasheet', 'high'),
]


def run(i_load, lloop, case, rpd, cjo=1.2e-9, vb=58.8, rb=0.015, lb=1.5e-6, t_end=60e-6, rg=22.0, bench=None, pins=None):
    """bench=(R, L): the bench E-stop instead of the robot rail: no motor-rail capacitors (C_VBUS_BULK not yet fitted,
    about 1 nF of clamps on VBUS_MOTOR) and a load of R ohm in series with L henry; i_load is then V/R.
    pins: a dict of PIN_BUILT's keys; splits the loop at the shunt and adds the controller's sense and supply pins
    (pin_network() below), whose waveforms are then returned under 'pins'."""
    if case == 'ipt015':  # Infineon's own model for the same class of part, typical threshold (cross-check)
        vto, lsx = (3.0,) * 3, (0.0, 0.0, 0.0)
        subs = f'.include {spice.lib("OptiMOS5_100V_Spice.lib")}'
        fets = '\n'.join(f'VD{n} dn d{n} 0\nX{n} d{n} g{n} s{n} IPT015N10N5_L1\nLS{n} s{n} src 1e-12\nRG{n} gate g{n} {rg}'
                         for n in (1, 2, 3))
    else:
        vto, lsx = CASES[case]
        subs = '\n'.join(hyg015.subckt(f'Q{n}', 'fig5', vto=v) for n, v in zip((1, 2, 3), vto))
        fets = '\n'.join(f'VD{n} dn d{n} 0\nX{n} d{n} g{n} s{n} Q{n}\nLS{n} s{n} src {l + 1e-12}\nRG{n} gate g{n} {rg}'
                         for n, l in zip((1, 2, 3), lsx))
    vprot = vb - i_load * (rb + 0.4e-3)
    load = (f'CR rail 0 0.87m\nIL rail 0 {i_load}' if bench is None else
            f'CR rail 0 1n\nRLD rail ld {bench[0]}\nLLD ld 0 {bench[1]}')
    net = f"""sim4
{subs}
{tps48111.gate_stage(rpd=rpd)}
VB pack 0 {vb}
RB pack b1 {rb}
LB b1 raw {lb}
CRAW raw 0 100n
BTV raw 0 I={{V(raw) > 81.1 ? (V(raw) - 81.1) / 0.3725 : 0}}
RID raw prot 0.4m
CPB prot cpb 176u
RPB cpb lpb 30m
LPB lpb 0 15n
CPC prot cpc 9.4u
RPC cpc lpc 2m
LPC lpc 0 0.5n
CHF prot 0 100n
{pin_network(lloop, pins) if pins is not None else f'RSH prot sh 0.2m{chr(10)}LLP sh dn {lloop}'}
{fets}
VCMD cmd 0 PWL(0 1 {T0} 1 {T0 + 10e-9} 0)
XDRV cmd gate src TPS48111_GATE
DNEG 0 src DNEG
.model DNEG {DIODE.format(cjo=cjo)}
CTVS src 0 1n
LOUT src rail 0.35u
RLOUT src rail 100
{load}
.tran 0.2n {t_end} 0 0.5n
.end"""
    r = spice.robust(net, ['time', 'v(dn)', 'v(src)', 'v(prot)', 'v(gate)'] + [f'v(d{n})' for n in (1, 2, 3)]
                     + ([f'v({n})' for n in PIN_NODES] if pins is not None else [])
                     + [f'v(s{n})' for n in (1, 2, 3)] + [f'v(g{n})' for n in (1, 2, 3)] + [f'i(vd{n})' for n in (1, 2, 3)])
    t = r['time']
    vds = np.array([r[f'v(d{n})'] - r[f'v(s{n})'] for n in (1, 2, 3)])
    vgs = np.array([r[f'v(g{n})'] - r[f'v(s{n})'] for n in (1, 2, 3)])
    ids = np.array([r[f'i(vd{n})'] for n in (1, 2, 3)])
    w = (t > T0) & (t < T0 + 8e-6)
    e = [float(np.trapezoid(np.where(w, vds[n] * ids[n], 0), t)) for n in range(3)]
    # gate ringing: after a transistor's gate first falls below its threshold, how far it comes back up
    bounce = []
    for n in range(3):
        k = np.where(w & (vgs[n] < vto[n]))[0]
        bounce.append(float(vgs[n][k[0]:].max() - vto[n]) if len(k) else float('nan'))
    pre = t < T0
    # ring frequency of the drain node after the peak
    vd = r['v(dn)']; k = np.argmax(np.where(w, vd, -1e9))
    ring = spice.ring_frequency(t, vd, k) / 1e6
    # SOA: the 10 us single-pulse line of Fig. 3 [HYG] (1200 A up to 33 V, then about 40 kW / V to 380 A at 100 V),
    # derated linearly from Tc 25 C to a 90 C case (sim.py's start temperature, ours): ratio = max Id / I_SOA(Vds).
    vv = np.maximum(vds[:, w], 1e-3)
    isoa = np.minimum(1200.0, 1200.0 * 33.0 / vv) * (175 - 90) / 150
    soa = float(np.max(np.abs(ids[:, w]) / isoa))
    tot = np.sum(ids, axis=0); k0 = np.where(w & (tot < 0.05 * i_load))[0]
    t_off = float(t[k0[0]] - T0) if len(k0) else float('nan')   # PD command to current below 5 %
    kp_ = np.argmax(np.where(w, vds.max(axis=0), -1e9))
    dvdt = np.gradient(r['v(dn)'], t)
    return dict(ring_MHz=ring, rg=rg, i_load=i_load, loop_nH=lloop * 1e9, case=case, rpd=rpd, cjo_nF=cjo * 1e9,
                soa_ratio_10us_90C=soa, t_off_us=t_off * 1e6, t_peak_us=float(t[kp_] - T0) * 1e6,
                drain_dvdt_max_V_per_us=float(np.max(dvdt[w])) * 1e-6,
                share_before_A=[float(ids[n][pre][-1]) for n in range(3)], peak_id_A=[float(ids[n][w].max()) for n in range(3)],
                e_fet_mJ=[x * 1e3 for x in e], peak_vds_V=float(vds[:, w].max()), peak_drain_node_V=float(r['v(dn)'][w].max()),
                min_vbus_V=float(r['v(src)'][w].min()), peak_vprot_V=float(r['v(prot)'].max()), vprot0_V=vprot,
                gate_bounce_above_vth_V=bounce, solver=spice.used[-1],
                wave=dict(t=t, vds=vds, vgs=vgs, ids=ids, prot=r['v(prot)']),
                pins=pin_slew(t, r, w) if pins is not None else None)


def bound(i_load, lloop, rpd, vprot, kp, vth):
    """Hand estimate from datasheet charges, independent of the SPICE run. Per transistor Id = I/3; plateau
    Vpl = Vth + sqrt(2 Id / Kp) (square law); plateau gate current Ig = Vpl / (22 + 1.3 + 3 R(PD)) (three gates share
    PD); voltage rise t_v = Qgd / Ig (Qgd 50 nC, p.2); current fall t_i = Cgs (Vpl - Vth) / Ig_mean with Cgs = 12 nF
    (Qgs 60 nC at the 5 V plateau). Peak drain-source = VBAT_PROT + 1 V (D_VBUS_NEG) + L I / t_i. Energy per
    transistor = (I/3) (VBAT_PROT + 1 V) (t_v + t_i) / 2 with equal sharing, three times that when the
    lowest-threshold transistor takes the whole current before the voltage rises.
    The sheet gives two transfer slopes: Kp 50 A/V^2 from Fig. 10 (5 V plateau at 100 A) with the 3 V typical
    threshold, and Kp 206 A/V^2 from the Fig. 5 output curves (hyg015.py). The steeper one gives the faster fall."""
    vpl = vth + np.sqrt(2 * i_load / 3 / kp)
    ig = vpl / (23.3 + 3 * rpd)
    tv = 50e-9 / ig
    ti = 12e-9 * (vpl - vth) / (ig * (vpl + vth) / 2 / vpl)
    v = vprot + 1.0
    return dict(kp=kp, vpl_V=vpl, t_v_ns=tv * 1e9, t_i_ns=ti * 1e9, peak_vds_V=v + lloop * i_load / ti,
                e_fet_mJ=i_load / 3 * v * (tv + ti) / 2 * 1e3, e_one_takes_all_mJ=i_load * v * (tv + ti) / 2 * 1e3)


def gate_resistor():
    """The cheapest change if the loop proves long: larger R_HS_G1-3 (same 0603/0805 footprint, Basic parts). Typical
    thresholds, 242 A and 177 A, loops 15 and 30 nH, 22 / 33 / 47 ohm. Writes results/sim4-gate-resistor.json."""
    out = []
    for i, l, rg in itertools.product((177.0, 242.0), (15e-9, 30e-9), (22.0, 33.0, 47.0)):
        r = run(i, l, 'typical', 1.34, t_end=12e-6, rg=rg); r.pop('wave'); out.append(r)
        print(f"{i:5.0f} A loop {l * 1e9:4.0f} nH R_HS_G {rg:4.0f}: peak Vds {r['peak_vds_V']:6.1f} V, E "
              f"{max(r['e_fet_mJ']):.2f} mJ per transistor", flush=True)
    (HERE / 'results' / 'sim4-gate-resistor.json').write_text(json.dumps(out, indent=1) + '\n')


def write_inputs():
    with open(HERE / 'inputs' / 'sim4-inputs.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['name', 'value', 'unit', 'source', 'kind', 'confidence']); w.writerows(INPUTS)


def main():
    write_inputs()
    res = []
    grid = [(20.0, l, 'typical', 1.34, 1.2e-9) for l in (5e-9, 15e-9, 30e-9)]  # bench E-stop (BRINGUP-pdn.md)
    grid += list(itertools.product((60.0, 177.0, 242.0), (5e-9, 15e-9, 30e-9), ('typical', 'spread'), (1.34,), (1.2e-9,)))
    grid += [(242.0, 15e-9, 'ipt015', 1.34, 1.2e-9), (242.0, 30e-9, 'spread', 0.69, 1.2e-9), (242.0, 30e-9, 'spread', 1.34, 0.6e-9), (242.0, 30e-9, 'spread', 1.34, 4.8e-9)]
    for i, l, c, rpd, cjo in grid:
        r = run(i, l, c, rpd, cjo)
        b = bound(i, l, rpd, r['vprot0_V'], 50.0, 3.0); b2 = bound(i, l, rpd, r['vprot0_V'], hyg015.KP, hyg015.VTO['fig5'])
        r['bound'] = b; r['bound_fig5_slope'] = b2
        e = max(r['e_fet_mJ']); tw = (b['t_v_ns'] + b['t_i_ns']) * 1e-9
        r['rise_busiest_K'] = e * 1e-3 / tw * hyg015.zth(tw)
        # The model has no avalanche breakdown. Where the peak passes 100 V (BVDSS minimum, p.2) a real part clamps
        # there; the loop energy it then absorbs, all in one transistor, is 1/2 L I^2 BV / (BV - V):
        v = r['vprot0_V'] + 1.0
        r['avalanche_mJ_at_100V'] = 0.5 * l * i ** 2 * 100 / (100 - v) * 1e3 if r['peak_vds_V'] > 100 else 0.0
        res.append(r)
        print(f"{i:5.0f} A loop {l * 1e9:4.0f} nH {c:8s} R(PD) {rpd:4.2f} Cj0 {cjo * 1e9:.1f} nF: share "
              f"{[round(x) for x in r['share_before_A']]} A, E {[round(x, 3) for x in r['e_fet_mJ']]} mJ "
              f"(bound {b['e_fet_mJ']:.2f} shared, {b['e_one_takes_all_mJ']:.2f} one), peak Vds {r['peak_vds_V']:6.1f} V (hand "
              f"{b['peak_vds_V']:6.1f} Fig. 10 slope, {b2['peak_vds_V']:6.1f} Fig. 5 slope), drain node "
              f"{r['peak_drain_node_V']:6.1f}, VBUS min {r['min_vbus_V']:5.1f}, VBAT_PROT peak {r['peak_vprot_V']:5.1f}, "
              f"ring {r['ring_MHz']:.0f} MHz, gate bounce {[round(x, 2) for x in r['gate_bounce_above_vth_V']]} V, dTj {r['rise_busiest_K']:.1f} K; "
              f"{r['solver']}", flush=True)
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.4))
    pick = [r for r in res if r['i_load'] == 242 and r['case'] == 'spread' and r['rpd'] == 1.34 and r['cjo_nF'] == 1.2]
    for r in pick:
        w = r['wave']; tt = (w['t'] - T0) * 1e9
        for n, ls in zip(range(3), ('-', '--', ':')):
            ax[0].plot(tt, w['ids'][n], ls, label=f"Q_HS_{n + 1}, loop {r['loop_nH']:.0f} nH" if r['loop_nH'] in (5, 30) else None)
        ax[1].plot(tt, w['vds'][0], label=f"loop {r['loop_nH']:.0f} nH")
        ax[2].plot(tt, w['vgs'][0], label=f"Q_HS_1, loop {r['loop_nH']:.0f} nH")
    ax[0].set(xlim=(-50, 1500), xlabel='ns after the PD command', ylabel='drain current (A)',
              title='242 A trip, thresholds 2.0 / 4.0 / 4.0 V'); ax[0].legend(fontsize=7)
    ax[1].axhline(100, color='k', lw=0.6); ax[1].set(xlim=(-50, 1500), xlabel='ns', ylabel='Q_HS_1 VDS at the die (V)',
                                                       title='Drain-source voltage (VDSS 100 V)'); ax[1].legend(fontsize=7)
    ax[2].set(xlim=(-50, 1500), xlabel='ns', ylabel='VGS (V)', title='Gate of the 2.0 V transistor'); ax[2].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(HERE / 'plots' / 'sim4-turnoff.png', dpi=110)
    for r in res:
        r.pop('wave')
    (HERE / 'results' / 'sim4-turnoff.json').write_text(json.dumps(res, indent=1) + '\n')


LOOPS_DESIGN = {  # H; electronics/sim/circuits/results/loop-inductance.json (loop_inductance.py)
    'realistic low': 9.4e-9, 'realistic high': 22.7e-9, 'post.py bound': 36.0e-9}
RG_DESIGN = (22.0, 47.0, 68.0, 82.0, 100.0, 120.0, 150.0)
I_DESIGN = (20.0, 60.0, 177.0, 242.0, 340.0, 370.0)


def _design_one(args):
    i, l, case, rg = args
    try:
        r = run(i, l, case, 1.34, t_end=12e-6 if rg < 120 else 16e-6, rg=rg)
    except Exception as e:  # noqa: BLE001  (recorded, not hidden)
        return dict(i_load=i, loop_nH=l * 1e9, case=case, rg=rg, error=str(e)[:200])
    r.pop('wave')
    v = r['vprot0_V'] + 1.0
    e = max(r['e_fet_mJ']); tw = max(r['t_off_us'], 0.05) * 1e-6
    r['rise_busiest_K'] = e * 1e-3 / tw * hyg015.zth(tw)
    r['avalanche_mJ_at_100V'] = 0.5 * l * i ** 2 * 100 / (100 - v) * 1e3 if r['peak_vds_V'] > 100 else 0.0
    return r


def design(only=None):
    """Gate-resistor choice at the extracted loop inductance: R_HS_G1-3 over 22-150 ohm, loops from
    loop_inductance.py, currents from the 20 A bench E-stop through the 177-242 A trip to a raised 340-370 A trip,
    with the datasheet HYG015 model (matched and spread thresholds) and Infineon's IPT015N10N5 (shallower transfer
    slope). Writes results/sim4-design.json. only: gate resistances to run, merged into the
    existing results (the others are kept). Runs in three processes."""
    import multiprocessing as mp
    rgs = only or RG_DESIGN
    jobs = [(i, l, c, rg) for rg in rgs for l in LOOPS_DESIGN.values() for i in I_DESIGN
            for c in ('typical', 'spread')]
    jobs += [(i, l, 'ipt015', rg) for rg in rgs for l in LOOPS_DESIGN.values() for i in (60.0, 177.0, 242.0, 370.0)]
    with mp.get_context('spawn').Pool(3) as pool:
        out = []
        for r in pool.imap_unordered(_design_one, jobs):
            out.append(r)
            if 'error' in r:
                print('no solution', r, flush=True); continue
            print(f"R {r['rg']:5.0f} L {r['loop_nH']:5.1f} I {r['i_load']:5.0f} {r['case']:8s}: peak {r['peak_vds_V']:6.1f} V "
                  f"(drain node {r['peak_drain_node_V']:6.1f}), E max {max(r['e_fet_mJ']):5.2f} mJ, off {r['t_off_us']:.2f} us, "
                  f"SOA {r['soa_ratio_10us_90C']:.2f}, dV/dt {r['drain_dvdt_max_V_per_us']:.0f} V/us", flush=True)
    path = HERE / 'results' / 'sim4-design.json'
    if only and path.exists():
        out += [r for r in json.loads(path.read_text()) if r['rg'] not in rgs]
    out.sort(key=lambda r: (r['rg'], r['loop_nH'], r['i_load'], r['case']))
    path.write_text(json.dumps(out, indent=1) + '\n')


RG_CHOSEN = 120.0   # R_HS_G1-3 from design() (pdn/parts.csv, decision P56, 2026-12-08): the smallest value whose
# 242 A peak at the realistic-high 22.7 nH loop, worst of the HYG015 and IPT015N10N5 models, stays 20 % under 100 V


def iscp_trip(r_iscp):
    """Short-trip range (A) for R_HS_ISCP with 1 % parts: TPS48111 eq. 11, I(ISCP) 13.7-17.6 uA [TPS4811]."""
    rs = 0.2e-3
    return (tps48111.I_ISCP[0] * (r_iscp * .99 + 464) / (rs * 1.01 * 1.012),
            tps48111.I_ISCP[2] * (r_iscp * 1.01 + 464) / (rs * .99 * .988))


def raised_trip():
    """The peak with the chosen gate resistors if the short trip were raised to 340-370 A (owner's decision; R_HS_ISCP
    is not changed here). The upper ends 432 A and 469 A are the highest trips of the 4.3 k and 4.7 k R_HS_ISCP
    values that would centre the trip near 370 A or keep its lowest end above 340 A. Writes results/sim4-raised.json."""
    import multiprocessing as mp
    jobs = [(i, l, c, RG_CHOSEN) for l in LOOPS_DESIGN.values() for i in (340.0, 370.0, 432.0, 469.0)
            for c in ('typical', 'spread', 'ipt015')]
    with mp.get_context('spawn').Pool(3) as pool:
        out = list(pool.imap_unordered(_design_one, jobs))
    out.sort(key=lambda r: (r['loop_nH'], r['i_load'], r['case']))
    for r in out:
        if 'error' not in r:
            print(f"L {r['loop_nH']:5.1f} I {r['i_load']:5.0f} {r['case']:8s}: peak {r['peak_vds_V']:6.1f} V, SOA "
                  f"{r['soa_ratio_10us_90C']:.2f}, E max {max(r['e_fet_mJ']):5.2f} mJ, rise {r['rise_busiest_K']:.1f} K")
    res = dict(rg=RG_CHOSEN, iscp={str(r): iscp_trip(r) for r in (2200, 3900, 4300, 4700)}, runs=out)
    (HERE / 'results' / 'sim4-raised.json').write_text(json.dumps(res, indent=1) + '\n')


def _bench_one(args):
    l, lead, case = args
    r = run(20.0, l, case, 1.34, t_end=16e-6, rg=RG_CHOSEN, bench=(3.0, lead))
    w = r.pop('wave')
    return dict(loop_nH=l * 1e9, lead_uH=lead * 1e6, case=case, rg=RG_CHOSEN, ring_MHz=r['ring_MHz'],
                overshoot_V=r['peak_vds_V'] - r['vprot0_V'], peak_vds_V=r['peak_vds_V'], vprot0_V=r['vprot0_V'],
                t_off_us=r['t_off_us'])


def bench():
    """The bench E-stop of BRINGUP-pdn.md step 7 with the fitted gate resistors: 20 A into a 3 ohm resistor on leads
    of 1 uH (or through a 50 uH choke, which holds the current like the robot's rail), C_VBUS_BULK not fitted, at each
    extracted loop. Writes results/sim4-bench.json."""
    import multiprocessing as mp
    jobs = [(l, lead, c) for l in LOOPS_DESIGN.values() for lead in (1e-6, 50e-6) for c in ('typical', 'spread')]
    with mp.get_context('spawn').Pool(3) as pool:
        out = sorted(pool.imap_unordered(_bench_one, jobs), key=lambda r: (r['loop_nH'], r['lead_uH'], r['case']))
    for r in out:
        print(f"L {r['loop_nH']:5.1f} lead {r['lead_uH']:4.0f} uH {r['case']:8s}: overshoot {r['overshoot_V']:5.2f} V, "
              f"ring {r['ring_MHz']} MHz, off {r['t_off_us']:.2f} us", flush=True)
    (HERE / 'results' / 'sim4-bench.json').write_text(json.dumps(out, indent=1) + '\n')


# --- Controller pins (TPS48111-Q1 decision P58) ------------------------------------------------------------------------
# The controller's drain-side inputs VS, CS+, CS- and ISCP have an absolute maximum slew of 60 V/us [TPS4811 section 6.1].
# They all hang on the shunt, at the supply end of the commutation loop, so they see only the part of the loop
# inductance between the input capacitors and the shunt, plus whatever their own traces and filters add.
# Node 0 is the ground plane under the shunt and the controller (loop_inductance.py: the plane runs under both; the hole
# without a plane starts at the shunt's drain end).
PIN_BUILT = dict(  # as built (pdn/netlist.csv, board 0770a6a0)
    lsup=4.0e-9,     # H, input capacitors to the shunt: the hole C_PROT -> R_SHUNT, 3.85 nH, plus 0.07 nH and a share of
                     # the 0.35 nH over-plane run (results/loop-inductance.json, return width x1)
    lk=10e-9,        # H, each Kelvin trace, shunt to the controller (17 mm and 14 mm of 0.2 mm track on In1.Cu, ours)
    rvs=0.0,         # ohm, in series with VS ahead of C_HS_VIN (none fitted)
    cvs=100e-9,      # F, C_HS_VIN, on VS
    rk=0.0,          # ohm, in series with each Kelvin line after the VS and INA238 taps, ahead of R_HS_SET, R_HS_ISCP, CS-
    ck=0.0,          # F, from each filtered Kelvin node to ground (effective value at the DC bias)
    cpin=10e-12)     # F, each pin's own capacitance (ours; the sheet gives none)
PIN_NODES = ('sa', 'sb', 'vs', 'csp', 'csn', 'iscp', 'kv')


def pin_network(lloop, p):
    """The loop split at the shunt (lsup ahead of it, the rest behind); the two Kelvin traces; VS and C_HS_VIN; the
    INA238 filter (R_INA_FILT_P/N 10 ohm, C_INA_DIFF 100 nF) bridging the Kelvin nets; then an optional RC on each
    Kelvin line (rk, ck) feeding R_HS_SET to CS+, R_HS_ISCP to ISCP, and CS-. Pin currents [TPS4811 section 6.5]:
    ISCP 15.6 uA, CS- 183 uA, supply 0.65 mA; the CS+ current (VSNS / R_SET, under 0.5 mA) is left out."""
    q = dict(PIN_BUILT); q.update(p)
    ck = (f"CKP kpf ckp {q['ck']}\nRCKP ckp lckp 10m\nLCKP lckp 0 0.6n\nCKN csn ckn {q['ck']}\nRCKN ckn lckn 10m\n"
          f"LCKN lckn 0 0.6n" if q['ck'] else '')
    return f"""LLS prot sa {q['lsup']}
RSH sa sb 0.2m
LLP sb dn {lloop - q['lsup']}
LKP sa kv {q['lk']}
LKN sb kn {q['lk']}
RVS kv vs {max(q['rvs'], 1e-3)}
CVS vs cvs1 {q['cvs']}
RCVS cvs1 cvs2 10m
LCVS cvs2 0 0.6n
CPVS vs 0 {q['cpin']}
IVS vs 0 0.65m
RIP kv ip 10
RIN kn in 10
CINA ip in 100n
RKP kv kpf {max(q['rk'], 1e-3)}
RKN kn csn {max(q['rk'], 1e-3)}
{ck}
RSET kpf csp 100
CCSP csp 0 {q['cpin']}
RISC kpf iscp 2.2k
CISC iscp 0 {q['cpin']}
IISC iscp 0 15.6u
CCSN csn 0 {q['cpin']}
ICSN csn 0 183u"""


SLEW_WINDOW = 5e-9   # s: slew is the largest change over any 5 ns, so solver steps do not read as slew (ours)


def pin_slew(t, r, w):
    """Per pin: the largest |dV/dt| against ground (node 0) and against SRC over the turn-off window, and the
    differential ISCP - CS- and CS+ - CS- excursions from their values before the trip."""
    tu = np.arange(t[w][0], t[w][-1], 0.5e-9); k = int(round(SLEW_WINDOW / 0.5e-9))
    src = np.interp(tu, t, r['v(src)'])
    out = {}
    for n in ('sa', 'sb', 'vs', 'csp', 'csn', 'iscp'):
        v = np.interp(tu, t, r[f'v({n})'])
        out[n] = dict(gnd=float(np.max(np.abs(v[k:] - v[:-k]))) / SLEW_WINDOW * 1e-6,
                      src=float(np.max(np.abs((v - src)[k:] - (v - src)[:-k]))) / SLEW_WINDOW * 1e-6,
                      peak_V=float(v.max()), min_V=float(v.min()))
    pre = t < T0
    for name, a, b in (('iscp_csn', 'iscp', 'csn'), ('csp_csn', 'csp', 'csn')):
        d = r[f'v({a})'] - r[f'v({b})']; d0 = float(d[pre][-1])
        out[name] = dict(before_mV=d0 * 1e3, max_mV=float(d[w].max()) * 1e3, min_mV=float(d[w].min()) * 1e3)
    return out


PIN_LOOPS = (  # (total loop, supply-side share) in H, consistent pairs from results/loop-inductance.json
    ('realistic low, return x1', 9.4e-9, 4.0e-9), ('realistic high, return x1', 22.7e-9, 4.0e-9),
    ('return x2', 14.5e-9, 2.5e-9), ('return x0.5', 42.2e-9, 8.3e-9), ('post.py bound', 36.0e-9, 8.3e-9))


def _pins_one(args):
    label, lt, ls, i, case, filt = args
    p = dict(filt[1]); p['lsup'] = ls
    try:
        r = run(i, lt, case, 1.34, t_end=12e-6, rg=RG_CHOSEN, pins=p)
    except Exception as e:  # noqa: BLE001  (recorded, not hidden)
        return dict(loops=label, i_load=i, case=case, filter=filt[0], error=str(e)[:200])
    return dict(loops=label, loop_nH=lt * 1e9, lsup_nH=ls * 1e9, i_load=i, case=case, filter=filt[0],
                drain_dvdt_V_per_us=r['drain_dvdt_max_V_per_us'], peak_vds_V=r['peak_vds_V'], t_off_us=r['t_off_us'],
                pins=r['pins'])


PIN_FILTERS = (  # rk, ck: the Kelvin RC; ck at its effective value, 50 nF being C28233's 100 nF derated at 58 V (ours)
    ('as built', {}), ('VS RC only', dict(rvs=100.0)),
    ('2.2R 50nF', dict(rvs=100.0, rk=2.2, ck=50e-9)), ('2.2R 100nF', dict(rvs=100.0, rk=2.2, ck=100e-9)),
    ('4.7R 50nF', dict(rvs=100.0, rk=4.7, ck=50e-9)), ('4.7R 100nF', dict(rvs=100.0, rk=4.7, ck=100e-9)))


PIN_FITTED = dict(rvs=100.0, rk=4.7, ck=100e-9)   # R_HS_VS, R_HS_KP/KN, C_HS_KP/KN as fitted (decision P58)
PIN_LSUP = {9.4e-9: 4.0e-9, 22.7e-9: 4.0e-9, 36.0e-9: 8.3e-9}   # supply-side share paired with each design loop


def _bench_pins_one(args):
    l, lead, case, ck = args
    r = run(20.0, l, case, 1.34, t_end=16e-6, rg=RG_CHOSEN, bench=(3.0, lead),
            pins=dict(PIN_FITTED, ck=ck, lsup=PIN_LSUP[l]))
    q = r['pins']
    return dict(loop_nH=l * 1e9, lead_uH=lead * 1e6, case=case, ck_nF=ck * 1e9,
                slew_V_per_us={n: q[n]['gnd'] for n in ('sa', 'sb', 'vs', 'csp', 'csn', 'iscp')})


def bench_pins():
    """The bench E-stop of bench() with the fitted pin filters, for the pin-slew step in BRINGUP-pdn.md: slew against
    ground at the shunt pads and the four pins, capacitors at 100 nF and at 50 nF effective. Writes
    results/sim4-bench-pins.json."""
    import multiprocessing as mp
    jobs = [(l, lead, c, ck) for l in LOOPS_DESIGN.values() for lead in (1e-6, 50e-6) for c in ('typical', 'spread')
            for ck in (100e-9, 50e-9)]
    with mp.get_context('spawn').Pool(3) as pool:
        out = sorted(pool.imap_unordered(_bench_pins_one, jobs),
                     key=lambda r: (r['loop_nH'], r['lead_uH'], r['case'], r['ck_nF']))
    for r in out:
        print(f"L {r['loop_nH']:5.1f} lead {r['lead_uH']:4.0f} uH {r['case']:8s} {r['ck_nF']:4.0f} nF: "
              + ' '.join(f"{n} {v:5.1f}" for n, v in r['slew_V_per_us'].items()) + ' V/us', flush=True)
    (HERE / 'results' / 'sim4-bench-pins.json').write_text(json.dumps(out, indent=1) + '\n')


def pins(filters=PIN_FILTERS, tag='all'):
    """Slew at the controller's pins during the main switch's turn-off, at 60 A (E-stop) and 242 A (top of the short
    trip), each loop pair, and the HYG015 (matched, spread) and IPT015N10N5 models. filters: (name, dict) pairs
    overriding PIN_BUILT. Writes results/sim4-pins-<tag>.json."""
    import multiprocessing as mp
    jobs = [(lab, lt, ls, i, c, f) for f in filters for lab, lt, ls in PIN_LOOPS for i in (60.0, 242.0)
            for c in ('typical', 'spread', 'ipt015')]
    with mp.get_context('spawn').Pool(3) as pool:
        out = []
        for r in pool.imap_unordered(_pins_one, jobs):
            out.append(r)
            if 'error' in r:
                print('no solution', r, flush=True); continue
            q = r['pins']
            print(f"{r['filter']:11s} {r['loops']:26s} {r['i_load']:4.0f} A {r['case']:8s}: drain {r['drain_dvdt_V_per_us']:4.0f} | "
                  + ' '.join(f"{n} {q[n]['gnd']:5.0f}" for n in ('sa', 'sb', 'vs', 'csp', 'csn', 'iscp'))
                  + f" V/us | ISCP-CS- {q['iscp_csn']['min_mV']:.0f}..{q['iscp_csn']['max_mV']:.0f} mV "
                  f"(before {q['iscp_csn']['before_mV']:.1f})", flush=True)
    out.sort(key=lambda r: (r['filter'], r['loops'], r['i_load'], r['case']))
    (HERE / 'results' / f'sim4-pins-{tag}.json').write_text(json.dumps(out, indent=1) + '\n')
    return out


if __name__ == '__main__':
    import sys
    if 'gate' in sys.argv[1:]:
        gate_resistor()
    elif 'design' in sys.argv[1:]:
        design(tuple(float(a) for a in sys.argv[2:]) or None)
    elif 'raised' in sys.argv[1:]:
        raised_trip()
    elif 'bench-pins' in sys.argv[1:]:
        bench_pins()
    elif 'pins' in sys.argv[1:]:
        pins()
    elif 'inputs' in sys.argv[1:]:
        write_inputs()
    elif 'bench' in sys.argv[1:]:
        bench()
    else:
        main()
