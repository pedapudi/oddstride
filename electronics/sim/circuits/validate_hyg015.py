#!/usr/bin/env python3
"""Validate hyg015.py against the HYG015N10NS1TA datasheet curves (inputs/hyg015-datasheet.csv) and compare it with
Infineon's own IPT015N10N5 model (same 100 V, 1.5 mohm class, same TOLL package) and with the VDMOS that
layout/pdn/brake_edge.py used for P55.

Runs: Fig. 5 output curves (DC), Rds(on), Fig. 8 body diode at 25 and 175 C (DC), Fig. 9 capacitances (slow drain
ramp: gate current = Crss dV/dt, drain current = Coss dV/dt), Fig. 10 gate charge (3 mA into the gate, 100 A clamped
inductive load from 80 V, as the p.6 test circuit), and the p.3 switching times (50 V, 4 ohm, 100 A, 10 V; the
sheet's switching test circuit is a copy of the gate-charge one, so the load is not stated: indicative only).
Writes results/hyg015-validation.json and plots/hyg015-validation.png.
"""
import json, sys
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import spice, hyg015

HERE = Path(__file__).resolve().parent
IFX = spice.lib('OptiMOS5_100V_Spice.lib')
OLD = ('VDMOS(nchan Vto=3.0 Kp=50 Rd=0.9m Rs=0.4m Cgs=12n Cgdmax=2n Cgdmin=0.15n Cjo=27.7n Vj=0.8 m=0.5 Is=1e-12 '
       'Rb=1m Lambda=0.001)')


def dut(kind):
    """(text to include, instance line template with {d} {g} {s})"""
    if kind in ('fig5', 'fig10'):
        return hyg015.subckt('HYG', kind), 'X{n} {d} {g} {s} HYG'
    if kind == 'ipt015':
        return f'.include {IFX}', 'X{n} {d} {g} {s} IPT015N10N5_L1'
    if kind == 'brake_edge':
        return f'.model OLDM {OLD}', 'M{n} {d} {g} {s} {s} OLDM'


def output_curves(kind):
    inc, inst = dut(kind); res = {}
    for vgs in (5, 6, 10):
        r = spice.robust(f"""out
{inc}
VD d 0 0
VG g 0 {vgs}
{inst.format(n=1, d='d', g='g', s='0')}
.dc VD 0 4 0.05
.end""", ['v(d)', 'i(vd)'])
        res[vgs] = (r['v(d)'], -r['i(vd)'])
    r = spice.robust(f"""ron
{inc}
ID 0 d 100
VG g 0 10
{inst.format(n=1, d='d', g='g', s='0')}
.op
.end""", ['v(d)'])
    return res, r['v(d)'][0] / 100


def diode(kind, temp):
    inc, inst = dut(kind)
    r = spice.robust(f"""diode
{inc}
IS 0 s 1
VG g 0 0
{inst.format(n=1, d='0', g='g', s='s')}
.temp {temp}
.dc IS 0.05 800 0.5
.end""", ['v(s)', 'v-sweep'] if False else ['v(s)'])
    i = np.arange(0.05, 800.0001, 0.5)[:len(r['v(s)'])]
    return r['v(s)'], i


def caps(kind):
    """drain ramp 0 -> 30 V at 1 V/us with gate and source held at 0"""
    inc, inst = dut(kind)
    r = spice.robust(f"""cv
{inc}
VD d 0 PWL(0 -0.3 1u -0.3 31.3u 30)
VG g 0 0
{inst.format(n=1, d='d', g='g', s='0')}
.tran 10n 31u 0 20n
.end""", ['time', 'v(d)', 'i(vg)', 'i(vd)'])
    k = r['time'] > 1.05e-6
    v = r['v(d)'][k]; crss = r['i(vg)'][k] / 1e6; coss = -r['i(vd)'][k] / 1e6
    return v, crss, coss


def gate_charge(kind):
    inc, inst = dut(kind)
    r = spice.robust(f"""qg
{inc}
VDD vdd 0 80
ILOAD vdd d 100
DF d vdd DI
.model DI D(Is=1e-12 N=1 Rs=1m)
IG 0 g PWL(0 0 10n 3m)
RGL g 0 1G
{inst.format(n=1, d='d', g='g', s='0')}
.tran 20n 75u 0 20n
.end""", ['time', 'v(g)', 'v(d)'])
    t = r['time']
    return 3e-3 * np.maximum(t - 5e-9, 0), r['v(g)'], r['v(d)']


def switching(kind):
    inc, inst = dut(kind)
    r = spice.robust(f"""sw
{inc}
VDD vdd 0 50
ILOAD vdd d 100
DF d vdd DI
.model DI D(Is=1e-12 N=1 Rs=1m)
VG gd 0 PWL(0 0 0.5u 0 0.502u 10 3u 10 3.002u 0)
RGX gd g 4
{inst.format(n=1, d='d', g='g', s='0')}
.tran 1n 6u 0 1n
.end""", ['time', 'v(g)', 'v(d)', 'v(gd)'])
    t, vg, vd = r['time'], r['v(g)'], r['v(d)']
    def cross(t0, y, lev, up):
        k = np.where((t > t0) & ((y >= lev) if up else (y <= lev)))[0]
        return t[k[0]] if len(k) else np.nan
    # standard 10 % / 90 % definitions on the gate drive and the drain voltage
    td_on = cross(0.5e-6, vd, 45, False) - (0.501e-6)
    tr = cross(0.5e-6, vd, 5, False) - cross(0.5e-6, vd, 45, False)
    td_off = cross(3e-6, vd, 5, True) - 3.001e-6
    tf = cross(3e-6, vd, 45, True) - cross(3e-6, vd, 5, True)
    return dict(td_on=td_on * 1e9, tr=tr * 1e9, td_off=td_off * 1e9, tf=tf * 1e9)


def main():
    kinds = ['fig5', 'fig10', 'ipt015', 'brake_edge']
    out = {}; fig, ax = plt.subplots(2, 3, figsize=(16, 9.5))
    style = {'fig5': ('C0', '-'), 'fig10': ('C1', '--'), 'ipt015': ('C2', ':'), 'brake_edge': ('C3', '-.')}
    label = {'fig5': 'HYG015 model (Vto 3.08 V, Fig. 5)', 'fig10': 'HYG015 model (Vto 3.89 V, Fig. 10 plateau)',
             'ipt015': 'Infineon IPT015N10N5_L1 (vendor)', 'brake_edge': 'brake_edge.py VDMOS (P55)'}
    for k in kinds:
        c, ls = style[k]; o = out[k] = {}
        curves, ron = output_curves(k); o['rds_on_10V_100A_mohm'] = ron * 1e3
        err5 = []
        for vgs in (5, 6):
            x, y = hyg015.sheet('fig5', f'Vgs={vgs}V')
            m = np.interp(x, *curves[vgs]); err5 += list((m - y) / y)
            o[f'fig5_{vgs}V_errors_pct'] = {f'{a:g} V': round(100 * (b - c_) / c_, 1) for a, b, c_ in zip(x, m, y)}
            ax[0, 0].plot(*curves[vgs], color=c, ls=ls, label=label[k] if vgs == 5 else None)
            if k == 'fig5': ax[0, 0].plot(x, y, 'ko', ms=4)
        ax[0, 0].plot(*curves[10], color=c, ls=ls, lw=0.8)
        o['fig5_max_error_pct'] = 100 * max(abs(e) for e in err5)
        for temp in (25, 175):
            v, i = diode(k, temp)
            x, y = hyg015.sheet('fig8', f'Tj={temp}C')
            vm = np.interp(y, i, v); sel = y <= 300   # the board's currents per transistor stay under 300 A
            o[f'fig8_{temp}C_max_error_mV'] = 1e3 * max(abs(vm - x)[sel])
            o[f'fig8_{temp}C_errors_mV'] = {f'{a:g} A': round(1e3 * (b - c_), 0) for a, b, c_ in zip(y, vm, x)}
            ax[0, 1].semilogy(v, i, color=c, ls=ls)
            if k == 'fig5': ax[0, 1].semilogy(x, y, 'ko', ms=4)
        v, crss, coss = caps(k)
        for name, arr in (('Crss', crss), ('Coss', coss), ('Ciss', None)):
            x, y = hyg015.sheet('fig9', name)
            if name == 'Ciss':
                if k in ('fig5', 'fig10'): arr = crss + hyg015.CGS
                elif k == 'brake_edge': arr = crss + 12e-9
                else: continue
            m = np.interp(x, v, arr) * 1e12
            sel = x > 0.5
            o[f'fig9_{name}_errors_pct'] = {f'{a:g} V': round(100 * (b - cc) / cc, 1) for a, b, cc in zip(x, m, y)}
            ax[0, 2].plot(v, arr * 1e12, color=c, ls=ls)
            if k == 'fig5': ax[0, 2].plot(x, y, 'ko', ms=4)
        q, vg, vd = gate_charge(k)
        ax[1, 0].plot(q * 1e9, vg, color=c, ls=ls)
        qp = [np.interp(lev, vg[:np.argmax(vg > lev - 1e-3) + 1], q[:np.argmax(vg > lev - 1e-3) + 1]) for lev in (2.5,)]
        q10 = q[np.argmax(vg >= 10)] if (vg >= 10).any() else np.nan
        plateau = np.median(vg[(vd > 5) & (vd < 75)]) if ((vd > 5) & (vd < 75)).any() else np.nan
        k_start = np.argmax(vd < 79.5); k_end = np.argmax(vd < 1.0)
        o['fig10'] = dict(plateau_V=float(plateau), Q_plateau_start_nC=float(q[k_start] * 1e9),
                          Q_plateau_end_nC=float(q[k_end] * 1e9), Qg_10V_nC=float(q10 * 1e9))
        o['switching_ns'] = switching(k)
    x, y = hyg015.sheet('fig10'); ax[1, 0].plot(x, y, 'ko', ms=4)
    ax[0, 0].set(xlabel='Vds (V)', ylabel='Id (A)', title='Fig. 5 output, Vgs 5 / 6 / 10 V, 25 C', ylim=(0, 800), xlim=(0, 4))
    ax[0, 1].set(xlabel='Vsd (V)', ylabel='Is (A)', title='Fig. 8 body diode, 25 and 175 C', ylim=(0.1, 1000), xlim=(0.3, 1.2))
    ax[0, 2].set(xlabel='Vds (V)', ylabel='pF', title='Fig. 9 Ciss / Coss / Crss, Vgs 0', yscale='log', ylim=(50, 30000))
    ax[1, 0].set(xlabel='Qg (nC)', ylabel='Vgs (V)', title='Fig. 10 gate charge, 80 V, 100 A', xlim=(0, 220), ylim=(0, 11))
    ax[0, 0].legend(fontsize=8)
    ax[1, 1].axis('off'); ax[1, 2].axis('off')
    rows = [['', 'sheet'] + [label[k].split(' (')[0].replace('HYG015 model', 'HYG') + (' ' + k if k.startswith('fig') else '') for k in kinds]]
    rows.append(['Rds(on) 10 V 100 A, mohm', '1.2'] + [f"{out[k]['rds_on_10V_100A_mohm']:.2f}" for k in kinds])
    rows.append(['plateau at 100 A, V', '5.0'] + [f"{out[k]['fig10']['plateau_V']:.2f}" for k in kinds])
    rows.append(['Qgs (plateau start), nC', '60'] + [f"{out[k]['fig10']['Q_plateau_start_nC']:.0f}" for k in kinds])
    rows.append(['Q at plateau end, nC', '111'] + [f"{out[k]['fig10']['Q_plateau_end_nC']:.0f}" for k in kinds])
    rows.append(['Qg at 10 V, nC', '205'] + [f"{out[k]['fig10']['Qg_10V_nC']:.0f}" for k in kinds])
    for s, ref in (('td_on', 40), ('tr', 110), ('td_off', 110), ('tf', 135)):
        rows.append([f'{s}, ns (indicative)', str(ref)] + [f"{out[k]['switching_ns'][s]:.0f}" for k in kinds])
    rows.append(['Fig. 5 worst error, %', ''] + [f"{out[k]['fig5_max_error_pct']:.0f}" for k in kinds])
    rows.append(['Fig. 8 worst error 25 C, mV, to 300 A', ''] + [f"{out[k]['fig8_25C_max_error_mV']:.0f}" for k in kinds])
    rows.append(['Fig. 8 worst error 175 C, mV, to 300 A', ''] + [f"{out[k]['fig8_175C_max_error_mV']:.0f}" for k in kinds])
    for nm in ('Crss', 'Coss'):
        rows.append([f'Fig. 9 {nm} worst error, %', ''] + [f"{max(map(abs, out[k][f'fig9_{nm}_errors_pct'].values())):.0f}" for k in kinds])
    tb = ax[1, 1].table(cellText=rows, loc='center', cellLoc='center'); tb.auto_set_font_size(False); tb.set_fontsize(8)
    tb.scale(2.1, 1.35)
    fig.suptitle('HYG015N10NS1TA model against its datasheet (black points) and Infineon\'s IPT015N10N5 model')
    fig.tight_layout(); fig.savefig(HERE / 'plots' / 'hyg015-validation.png', dpi=110)
    (HERE / 'results' / 'hyg015-validation.json').write_text(json.dumps(out, indent=1, default=float) + '\n')
    for r in rows: print(' | '.join(f'{c:>18s}' for c in r))
    for k in kinds:
        print(k)
        for key in ('fig5_5V_errors_pct', 'fig5_6V_errors_pct', 'fig8_25C_errors_mV', 'fig8_175C_errors_mV', 'fig9_Crss_errors_pct', 'fig9_Coss_errors_pct', 'fig9_Ciss_errors_pct'):
            if key in out[k]: print('  ', key, {a: float(b) for a, b in out[k][key].items()})


if __name__ == '__main__':
    main()
