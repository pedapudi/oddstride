#!/usr/bin/env python3
"""Brake chopper turn-off ringing: an independent check of brake_edge.py's 77.9 V drain peak (decision P55).

brake_edge.py (electronics/layout/pdn/brake_edge.py, lines 64-95) models Q_CHOP as a hand-set VDMOS, the gate drive
as an ideal 14.3 V step behind 0.7 ohm, and the freewheel diode with an estimated 1.2 nF junction. This script first
re-runs that netlist unchanged (row A, which must give 77.9 V at 27.1 nH and 20 ohm) and then replaces one part at a
time, so each change in the peak has one cause:
  A  brake_edge.py as published
  B  A with the datasheet HYG015N10NS1TA model (hyg015.py; package 0.1 / 2.7 / 0.5 nH plus brake_edge's 1 nH source
     and 5 nH gate wiring kept in total)
  C  B with TI's UCC27517 model as the driver (VDD 14.3 V, VCHOP) in place of the ideal step
  D  C with the freewheel diode's capacitance from the only published figure for this part number (800 pF at 4 V,
     1 MHz; second maker) instead of brake_edge's 400 pF at 4 V; also at x2
  E  D with CHOP_N, the UCC27517's IN-, taken from a run of TI's LM2903B comparator and the 10 k pull-up
     (R_CHOP_PULLUP); the two TI models do not start together in one circuit, so the comparator runs first
Rows C-E simulate the turn-off edge only: with TI's UCC27517 model the following turn-on edge stops on "timestep too
small" under every solver setting tried, so the freewheel diode's reverse peak comes from rows A and B (ideal step).
The driver input has 100 ohm and 10 pF in series (a 1 ns edge; CHOP_N's real edge, through the 10 k pull-up, is
slower), which the model needs to start.
Each row is run at the commutation-loop inductance 27.1 nH (routed estimate) and 0.7, 0.5 and 0.3 times that.
The loop inductance sits in the ground return between the capacitors and Q_CHOP's source pin, which is the circuit's
reference node, as in brake_edge.py (driver returned at the source pin). TI's UCC27517 and LM2903B models refer some
internal sources to node 0, so the source pin has to be node 0 for them to work; brake_edge.py's other nodes are
renamed accordingly, which changes no voltage difference (row A still gives 77.9 V).

Inputs: inputs/brake-inputs.csv. Results: results/brake-crosscheck.json, plots/brake-crosscheck.png.
Run: python sim_brake.py; python sim_brake.py bench (40 V bench prediction)
"""
import csv
import json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import spice
import hyg015
from refs import cite

HERE = Path(__file__).resolve().parent
RAIL, R_DUMP, L_DUMP, RG = 61.4, 2.2 * .95, 5e-6, 20.0
OLD_FET = ('VDMOS(nchan Vto=3.0 Kp=50 Rd=0.9m Rs=0.4m Cgs=12n Cgdmax=2n Cgdmin=0.15n Cjo=27.7n Vj=0.8 m=0.5 '
           'Is=1e-12 Rb=1m Lambda=0.001)')  # brake_edge.py line 30
LOOPS = [27.1e-9 * k for k in (1.0, 0.7, 0.5, 0.3)]

INPUTS = [
    ('Rail', RAIL, 'V', cite('BRAKE', 'line 26, highest rail at the brake (sim.py)'), 'our-estimate', 'medium'),
    ('Dump load', '2.09 ohm + 5 uH', '', cite('BRAKE', 'line 27, 2.2 ohm - 5 %; 5 uH ours'), 'our-estimate', 'medium'),
    ('Brake bank / HF caps / feed', '176 uF 3 mohm 5 nH; 2 x 2 uF 3 mohm 1 nH; 1.5 uH 4 mohm', '',
     cite('BRAKE', 'lines 68-82') + '; ' + cite('NETLIST', 'C_BRAKE_HF_1/2 4.7 uF 100 V 1210, L_BRAKE_FEED'),
     'our-estimate', 'medium'),
    ('Snubber', '10 ohm + 1 nF, 2 nH', '', cite('NETLIST', 'R_BRAKE_SNUB, C_BRAKE_SNUB') + '; 2 nH ours', 'datasheet',
     'high'),
    ('R_CHOP_G', RG, 'ohm', cite('NETLIST') + '; ' + cite('DEC', 'P55'), 'datasheet', 'high'),
    ('Loop inductance', '27.1 x (1, 0.7, 0.5, 0.3)', 'nH', cite('BRAKE', 'docstring: 10 nH copper estimate; 27.1 nH '
     'routed estimate from layout/pdn/report-4.md'), 'our-estimate', 'low; deciding'),
    ('VCHOP', 14.3, 'V', cite('NETLIST', 'D_VCHOP 15 V zener and Q_VCHOP follower') + '; ' + cite('BRAKE',
     'line 91'), 'our-estimate', 'medium'),
    ('Q_CHOP (A)', OLD_FET, '', cite('BRAKE', 'line 30'), 'our-estimate', 'checked in validate_hyg015.py: Crss -75 % '
     'at 2.5-10 V, Coss +154 % at 0 V'),
    ('Q_CHOP (B-E)', 'hyg015.py fig5 (and fig10)', '', 'Ours: from ' + cite('HYG', 'Figs. 5, 8, 9, 10'), 'datasheet',
     'checked in validate_hyg015.py'),
    ('UCC27517', 'UCC27517_TRANS', '', cite('UCCLIB'), 'vendor-model', 'checked in validate_vendor.py'),
    ('LM2903B', 'LM2903B', '', cite('LM2903BLIB'), 'vendor-model', 'checked in validate_vendor.py; fixed 1 us delay'),
    ('R_CHOP_PULLUP', 10e3, 'ohm', cite('NETLIST'), 'datasheet', 'high'),
    ('Freewheel diode', 'Is 2e-5, N 1.25, Rs 8 mohm, both halves', '', cite('BRAKE', 'line 82') + '; forward drop '
     'checked against ' + cite('MBRB_BC', 'p.2 VFM 0.93 V at 15 A max'), 'our-estimate', 'medium'),
    ('Freewheel diode capacitance', 'Cjo 1.2 nF (A-C); 2.4 nF and 4.8 nF (D, E)', '', 'A-C: ' + cite('BRAKE', 'line 82 '
     '(estimate, 400 pF at 4 V)') + '; D: ' + cite('MBRB_KEC', 'p.1 Ctot 800 pF typ at 4 V, 1 MHz') + '; the fitted '
     'maker publishes none', 'datasheet', 'low'),
]


_EDGE = []


def chopn_edge():
    """CHOP_N as the board makes it: TI's LM2903B (VCC = VCHOP 14.3 V) releases its open-collector output when the
    sensed rail falls 20 mV below the reference at 1 us, and R_CHOP_PULLUP 10 k charges the node (10 pF: the UCC27517
    input and the trace, an estimate). Returned as a PWL string for the driver input of row E; computed once."""
    if not _EDGE:
        r = spice.robust(f"""chopn
.include {spice.lib("lm2903b.lib")}
VDD vdd 0 14.3
VREF ref 0 2.5
VSNS sns 0 PWL(0 2.52 1u 2.52 1.01u 2.48)
XCMP ref sns vdd 0 chopn LM2903B
RPU vdd chopn 10k
CIN chopn 0 10p
.tran 1n 5.9u 0 1n
.end""", ['time', 'v(chopn)'])
        t, v = r['time'], r['v(chopn)']
        k = np.unique(np.searchsorted(t, np.linspace(0, t[-1], 600)).clip(0, len(t) - 1))
        v = np.where(t < 1e-6, 0.0, v)  # the comparator's 0.09 V low level, held at 0 V until the input step: the
        # driver input sees the same logic low, and the driver model starts only from 0 V
        _EDGE.append(' '.join(f'{t[i]:.4e} {v[i]:.4f}' for i in k))
    return _EDGE[0]


def netlist(row, loop, cjo=1.2e-9, variant='fig5', rail=RAIL):
    if row == 'A':
        fet = f'.model MQ {OLD_FET}\nM1 dd gi si si MQ\nLSP si 0 1n'
        drive = f'VG drv 0 PWL(0 14.3 1u 14.3 1.01u 0 6u 0 6.01u 14.3 12u 14.3)\nRG drv g1 {RG + 1.3 + .7}\nLG g1 gi 5n'
    else:
        fet = f'{hyg015.subckt("HYG", variant)}\nX1 dd gi si HYG\nLSP si 0 0.5n'
        if row == 'B':
            drive = (f'VG drv 0 PWL(0 14.3 1u 14.3 1.01u 0 6u 0 6.01u 14.3 12u 14.3)\nRG drv g1 {RG + .7}\n'
                     'LG g1 gi 2.3n')
        else:
            drive = (f'.include {spice.lib("UCC27517_TRANS_pwl.LIB")}\nVDD vdd0 0 14.3\nRVDD vdd0 vdd 0.05\nCDEC vdd 0 100n\n'
                     f'XDRV vdd chopn 0 drv vdd UCC27517_TRANS\nRG drv g1 {RG}\nLG g1 gi 2.3n')
            pwl = chopn_edge() if row == 'E' else '0 0 1u 0 1.01u 14.3'
            drive += f'\nVIN chopx 0 PWL({pwl})\nRIN chopx chopn 100\nCIN chopn 0 10p'
    return f"""brake {row}
VB bus gc {rail}
RF bus bf 4m
LF bf pos 1.5u
CH1 pos h1 2u
RH1 h1 h1b 3m
LH1 h1b gc 1n
CH2 pos h2 2u
RH2 h2 h2b 3m
LH2 h2b gc 1n
CB pos b1 176u
RB b1 b2 3m
LB b2 gc 5n
RD pos dl {R_DUMP}
LD dl drn {L_DUMP}
DF drn pos DX
.model DX D(Is=2e-5 N=1.25 Rs=8m Cjo={cjo} Vj=0.5 M=0.5 BV=150)
VI drn dd 0
{fet}
LS 0 gc {loop}
RSN dd sm 10
LSN sm sm2 2n
CSN sm2 0 1n
{drive}
.tran 0.1n {13e-6 if row in 'AB' else 5.9e-6} 0 0.5n
.end"""


def run(row, loop, cjo=1.2e-9, variant='fig5', rail=RAIL):
    r = spice.robust(netlist(row, loop, cjo, variant, rail), ['time', 'v(dd)', 'v(pos)', 'v(drn)', 'i(vi)'])
    t = r['time']; vds = r['v(dd)']; p = vds * r['i(vi)']
    off = (t > 1e-6) & (t < 5.9e-6); on = (t > 6e-6) & (t < 12.9e-6)
    k = np.argmax(np.where(off, vds, -1e9))
    f = spice.ring_frequency(t, vds, k)
    return dict(rail_V=rail, row=row, loop_nH=loop * 1e9, cjo_nF=cjo * 1e9, variant=variant, peak_vds_V=float(vds[k]),
                ring_MHz=f / 1e6,
                diode_reverse_V=float(np.max(np.where(on, r['v(pos)'] - r['v(drn)'], -1e9))) if on.any() else None,
                e_off_uJ=float(np.trapezoid(np.where(off, p, 0), t) * 1e6), current_A=float(r['i(vi)'][t < 1e-6][-1]),
                solver=spice.used[-1], wave=dict(t=t[off], vds=vds[off]))


def bound(loop, kp, vth, i=RAIL / R_DUMP):
    """Hand estimate: the current falls in t_i = Cgs (Vpl - Vth) / Ig_mean, with Vpl = Vth + sqrt(2 I / Kp) and
    Ig = Vpl / (20 + 1.3 + 0.7 ohm); the overshoot above rail + diode drop is the smaller of L I / t_i and the undamped
    I sqrt(L / Coss); ring frequency 1 / (2 pi sqrt(L (Coss + Csnub))) at the rail, Coss(61 V) from hyg015.py's
    capacitance curves (the sheet stops at 30 V; above it they follow a square-root law, an estimate). Kp 50 A/V^2
    (Fig. 10 plateau with the 3 V typical threshold) and Kp 206 A/V^2 (Fig. 5) are the sheet's two slopes."""
    vpl = vth + np.sqrt(2 * i / kp)
    ig = vpl / 22.0
    ti = 12e-9 * (vpl - vth) / (ig * (vpl + vth) / 2 / vpl)
    gv, gc, _ = hyg015.cgd_curve(); dv, dc = hyg015.cds_curve()
    coss = hyg015.c_of(gv, gc, RAIL) + hyg015.c_of(dv, dc, RAIL)
    dv_ = min(loop * i / ti, i * np.sqrt(loop / coss))
    return dict(kp=kp, t_i_ns=ti * 1e9, peak_vds_V=RAIL + 1.0 + dv_, coss_nF=coss * 1e9,
                ring_MHz_fet=1 / (2 * np.pi * np.sqrt(loop * coss)) / 1e6,
                ring_MHz_fet_snub=1 / (2 * np.pi * np.sqrt(loop * (coss + 1e-9))) / 1e6)


def bench():
    """Bench prediction (BRINGUP-pdn.md step 4): the brake bank at 40 V switching the 2.2 ohm dump resistor (about
    19 A). Rows B and E with both transistor variants (row E gives the same peak as B within 0.3 V at 61.4 V), loops 8.1-27.1 nH. Writes results/brake-bench.json."""
    out = []
    for row, v, l in [(r_, v_, l_) for r_ in 'BE' for v_ in ('fig5', 'fig10') for l_ in LOOPS]:
        try:
            r = run(row, l, 2.4e-9, v, rail=40.0); r.pop('wave'); out.append(r)
        except RuntimeError as e:  # recorded, not hidden: some starts fail under every solver setting
            out.append(dict(rail_V=40.0, row=row, variant=v, loop_nH=l * 1e9, error=str(e)[:120]))
            print(f'bench {row} {v} loop {l * 1e9:5.1f} nH: no solution ({str(e)[:60]})', flush=True); continue
        print(f"bench {row} {v} loop {l * 1e9:5.1f} nH: peak {r['peak_vds_V']:.1f} V, ring {r['ring_MHz']:.1f} MHz, "
              f"I {r['current_A']:.1f} A", flush=True)
    (HERE / 'results' / 'brake-bench.json').write_text(json.dumps(out, indent=1) + '\n')


def main():
    with open(HERE / 'inputs' / 'brake-inputs.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['name', 'value', 'unit', 'source', 'kind', 'confidence']); w.writerows(INPUTS)
    res = []
    plan = [(row, l, 1.2e-9, 'fig5') for row in 'ABC' for l in LOOPS]
    plan += [('D', l, c, 'fig5') for l in LOOPS for c in (2.4e-9, 4.8e-9)]
    plan += [('E', l, 2.4e-9, v) for l in LOOPS for v in ('fig5', 'fig10')]
    for row, l, c, v in plan:
        try:
            r = run(row, l, c, v)
        except RuntimeError as e:  # recorded in the results, not hidden
            res.append(dict(row=row, loop_nH=l * 1e9, cjo_nF=c * 1e9, variant=v, error=str(e)[:120]))
            print(f'{row} loop {l * 1e9:5.1f} nH Cj0 {c * 1e9:.1f} nF {v:5s}: no solution', flush=True); continue
        r['bound'] = bound(l, 50.0, 3.0); r['bound_fig5_slope'] = bound(l, hyg015.KP, hyg015.VTO['fig5'])
        res.append(r)
        print(f"{row} loop {l * 1e9:5.1f} nH Cj0 {c * 1e9:.1f} nF {v:5s}: peak {r['peak_vds_V']:6.2f} V (hand bound "
              f"{r['bound']['peak_vds_V']:6.1f} Fig. 10 slope, {r['bound_fig5_slope']['peak_vds_V']:6.1f} Fig. 5 slope), ring {r['ring_MHz']:5.1f} MHz (LC {r['bound']['ring_MHz_fet']:5.1f}-"
              f"{r['bound']['ring_MHz_fet_snub']:5.1f}), diode reverse {r['diode_reverse_V'] or float('nan'):6.1f} V, E_off "
              f"{r['e_off_uJ']:6.1f} uJ, I {r['current_A']:.1f} A; {r['solver']}", flush=True)
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.4))
    ok = [r for r in res if 'error' not in r]
    for r in ok:
        if r['loop_nH'] > 27 and (r['row'] in 'ABC' or (r['row'] in 'DE' and r['cjo_nF'] == 2.4 and r['variant'] == 'fig5')):
            w = r['wave']; t0 = w['t'][np.argmax(w['vds'] > RAIL / 2)]
            ax[0].plot((w['t'] - t0) * 1e9, w['vds'], label=f"{r['row']}: peak {r['peak_vds_V']:.1f} V")
    ax[0].set(xlim=(-100, 400), xlabel='ns from VDS crossing 30.7 V', ylabel='Q_CHOP VDS at the pins (V)',
              title='Turn-off at 29.4 A, loop 27.1 nH, R_CHOP_G 20 ohm'); ax[0].legend(fontsize=8)
    for row, mk in zip('ABCDE', 'osv^d'):
        s = [r for r in ok if r['row'] == row and r['variant'] == 'fig5' and r['cjo_nF'] in (1.2, 2.4)]
        ax[1].plot([r['loop_nH'] for r in s], [r['peak_vds_V'] for r in s], mk + '-', label=row)
    s = [r for r in ok if r['row'] == 'A']
    ax[1].plot([r['loop_nH'] for r in s], [r['bound']['peak_vds_V'] for r in s], 'k:', label='hand, Fig. 10 slope')
    ax[1].plot([r['loop_nH'] for r in s], [r['bound_fig5_slope']['peak_vds_V'] for r in s], 'k--', label='hand, Fig. 5 slope')
    ax[1].axhline(100, color='r', lw=0.6); ax[1].axhline(77.9, color='gray', lw=0.6, ls=':')
    ax[1].set(xlabel='commutation-loop inductance (nH)', ylabel='peak VDS (V)', title='Peak against loop inductance')
    ax[1].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(HERE / 'plots' / 'brake-crosscheck.png', dpi=110)
    for r in ok:
        r.pop('wave')
    (HERE / 'results' / 'brake-crosscheck.json').write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    import sys
    bench() if 'bench' in sys.argv[1:] else main()
