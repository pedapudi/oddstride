#!/usr/bin/env python3
"""Check that each TI model loads and behaves as TI's datasheet says, before any simulation relies on it.

The models run unchanged (fetch_vendor.py; hashes in inputs/vendor-manifest.json). Each test sets up the datasheet's
own test condition and compares one printed number or figure:
  LM5050-1 (SNVS629F): Fig. 11 gate charge slope and end level with CGATE 47 nF at VIN 12 V; Fig. 12 / tGATE(REV)
           180 ns typ with 47 nF; VSD(REV) -28 mV typ (-41..-16 mV); Fig. 20 forward regulation with TI's own
           example FET SUM40N15-38 (the FET named on the figure).
  LM2903B  (SLCS005AH 5.7): high-to-low propagation delay, 300 ns for a TTL step against 1.4 V and 1000 ns for a
           100 mV step with 5 mV overdrive (VS 5 V, 5.1 k pull-up, 15 pF).
  UCC27517 (SLUSAY4D 8.6): tR 8 ns, tF 7 ns, tD1 13 ns typ at VDD 12 V, CLOAD 1.8 nF.
Writes results/vendor-validation.json and plots/vendor-validation.png.
"""
import json
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import spice

HERE = Path(__file__).resolve().parent
LM5050 = f".include {spice.lib('LM5050-1_pwl.LIB')}"


def cross(t, y, lev, t0=0.0, up=True):
    k = np.where((t > t0) & ((y >= lev) if up else (y <= lev)))[0]
    return t[k[0]] if len(k) else np.nan


def lm5050_charge():
    """Fig. 11: VIN = VS = 12 V, OUT 175 mV below (forward), 47 nF from GATE to IN; gate released at t = 0."""
    r = spice.robust(f"""fig11
{LM5050}
VIN in 0 12
VOUT out 0 11.825
VOFF off 0 PWL(0 5 1m 5 1.001m 0)
CG gate in 47n
X1 in 0 off in gate out LM5050-1
.tran 10u 35m 0 10u
.end""", ['time', 'v(gate)', 'v(in)'])
    t, vg = r['time'] - 1e-3, r['v(gate)'] - r['v(in)']
    k = (vg > 2) & (vg < 9)
    slope = np.polyfit(t[k], vg[k], 1)[0]
    return dict(t=t, vg=vg, slope_V_per_ms=slope / 1e3, current_uA=slope * 47e-9 * 1e6, final_V=float(vg[-1]))


def lm5050_reverse():
    """Fig. 1 / Fig. 12: gate charged (12 V above IN), VIN - VOUT steps from +200 mV to -500 mV; time until GATE
    falls to VIN + 1 V. CGATE 47 nF."""
    r = spice.robust(f"""fig12
{LM5050}
VIN in 0 12
VOUT out 0 PWL(0 11.8 40m 11.8 40.00001m 12.5)
CG gate in 47n
X1 in 0 0 in gate out LM5050-1
.tran 1u 40.002m 0 2n
.end""", ['time', 'v(gate)', 'v(in)'])
    t, vg = r['time'], r['v(gate)'] - r['v(in)']
    t0 = 40e-3 + 5e-9 * (0.2 / 0.7) * 2  # the step crosses 0 V early in its 10 ns ramp
    return dict(t=(t - 40e-3), vg=vg, t_gate_rev_ns=(cross(t, vg, 1.0, 40e-3, up=False) - 40e-3) * 1e9)


def lm5050_threshold():
    """VSD(REV): OUT ramps from IN - 50 mV to IN + 50 mV in 100 us; the fast reverse comparator collapses the gate
    at VIN - VOUT = VSD(REV). (A slow ramp lets the forward regulator, which sinks up to 50 uA once VIN - VOUT falls
    below 20 mV, pull the gate down first; that is regulation, not the reverse threshold.)"""
    r = spice.robust(f"""vsdrev
{LM5050}
VIN in 0 12
VOUT out 0 PWL(0 11.95 30m 11.95 30.1m 12.05)
CG gate in 10n
X1 in 0 0 in gate out LM5050-1
.tran 2u 30.2m 0 20n
.end""", ['time', 'v(gate)', 'v(in)', 'v(out)'])
    t, vg = r['time'], r['v(gate)'] - r['v(in)']
    k = np.where((t > 30e-3) & (vg < 1.0))[0][0]
    return dict(vsd_rev_mV=float((r['v(in)'][k] - r['v(out)'][k]) * 1e3))


def lm5050_fig20():
    """Fig. 20: VIN 12 V through TI's SUM40N15-38 to a load swept 0-5 A; VGATE - VIN and VIN - VOUT."""
    out = []
    for i in (0.1, 0.25, 0.5, 0.75, 1, 2, 3, 4, 5):
        r = spice.robust(f"""fig20
{LM5050}
.include {spice.lib('lm5050_Example.lib')}
VIN in 0 12
X1 in 0 0 in gate out LM5050-1
XQ out gate in SUM40N15-38
IL out 0 {i}
CO out 0 10u
.tran 50u 60m 0 50u
.end""", ['time', 'v(gate)', 'v(in)', 'v(out)'])
        out.append((i, float(r['v(gate)'][-1] - 12), float((12 - r['v(out)'][-1]) * 1e3)))
    return out


def lm2903b(step, vref):
    """VS 5 V, 5.1 k pull-up to 5 V, 15 pF; IN+ steps from below to above... measured high-to-low at the output:
    IN- carries the step, IN+ the reference (output falls when IN- rises above IN+)."""
    lo, hi = step
    r = spice.robust(f"""lm2903b
.include {spice.lib('lm2903b.lib')}
VS vcc 0 5
VREF ref 0 {vref}
VIN inn 0 PWL(0 {lo} 10u {lo} 10.001u {hi} 30u {hi})
RP out vcc 5.1k
CL out 0 15p
X1 ref inn vcc 0 out LM2903B
.tran 1n 30u 0 2n
.end""", ['time', 'v(out)'])
    t, v = r['time'], r['v(out)']
    return (cross(t, v, 1.4, 10.0005e-6, up=False) - 10.0005e-6) * 1e9


def ucc27517():
    r = spice.robust(f"""ucc
.include {spice.lib('UCC27517_TRANS_pwl.LIB')}
VDD vdd 0 12
VIN inp 0 PWL(0 0 2u 0 2.001u 5 3u 5 3.001u 0)
X1 inp 0 0 out vdd UCC27517_TRANS
CL out 0 1.8n
.tran 0.1n 5u 0 0.1n
.end""", ['time', 'v(out)'])
    t, v = r['time'], r['v(out)']
    tr = cross(t, v, 10.8, 2e-6) - cross(t, v, 1.2, 2e-6)
    tf = cross(t, v, 1.2, 3e-6, up=False) - cross(t, v, 10.8, 3e-6, up=False)
    td1 = cross(t, v, 1.2, 2e-6) - 2.0005e-6
    return dict(t=t, v=v, tr_ns=tr * 1e9, tf_ns=tf * 1e9, td1_ns=td1 * 1e9)


def main():
    res = {}
    c = lm5050_charge(); r = lm5050_reverse(); th = lm5050_threshold(); f20 = lm5050_fig20()
    res['LM5050-1'] = dict(
        fig11_gate_current_uA=dict(model=c['current_uA'], sheet_fig11=47e-9 * 0.57e3 * 1e6, sheet_table_typ=32,
                                   sheet_table_min=20, sheet_table_max=41),
        fig11_final_V=dict(model=c['final_V'], sheet_fig11=11.9, sheet_table='12 typ (9-14)'),
        t_gate_rev_ns=dict(model=r['t_gate_rev_ns'], sheet_table_typ=180, sheet_table_max=350, sheet_fig12=155),
        vsd_rev_mV=dict(model=th['vsd_rev_mV'], sheet_typ=-28, sheet_range=[-41, -16]),
        fig20=dict(model=[dict(load_A=i, vgate_minus_vin=g, vin_minus_vout_mV=d) for i, g, d in f20],
                   sheet_read='Fig. 20: VIN - VOUT about 20 mV to 1 A then rising to about 155 mV at 5 A; '
                              'VGATE - VIN about 4.5 V at light load, 11.7 V from about 1 A'))
    ttl = lm2903b((0.0, 3.0), 1.4); od5 = lm2903b((-0.095, 0.005), 0.0)
    res['LM2903B'] = dict(tpd_TTL_ns=dict(model=ttl, sheet_typ=300), tpd_5mV_overdrive_ns=dict(model=od5, sheet_typ=1000))
    u = ucc27517()
    res['UCC27517'] = dict(tr_ns=dict(model=u['tr_ns'], sheet_typ=8, sheet_max=12), tf_ns=dict(model=u['tf_ns'], sheet_typ=7, sheet_max=11),
                           td1_ns=dict(model=u['td1_ns'], sheet_typ=13, sheet_range=[4, 23]))
    fig, ax = plt.subplots(1, 4, figsize=(18, 4.2))
    ax[0].plot(c['t'] * 1e3, c['vg'], label='TI LM5050-1 model'); ax[0].plot([0, 5, 10, 15, 20, 25, 30], [0, 3, 6, 8.5, 11, 11.6, 11.9], 'ko', label='SNVS629F Fig. 11 (read by eye)')
    ax[0].set(xlabel='ms', ylabel='VGATE - VIN (V)', title='LM5050-1 gate charge, 47 nF, VIN 12 V', xlim=(-2, 32)); ax[0].legend(fontsize=8)
    ax[1].plot(r['t'] * 1e9, r['vg']); ax[1].axhline(1, color='k', lw=0.6); ax[1].axvline(180, color='k', ls='--', lw=0.6)
    ax[1].set(xlabel='ns after VOUT steps above VIN', ylabel='VGATE - VIN (V)', title='LM5050-1 reverse turn-off, 47 nF (180 ns typ)', xlim=(-50, 400))
    ax[2].plot([x[0] for x in f20], [x[2] for x in f20], 'o-', label='VIN - VOUT (mV), model')
    ax[2].plot([0, 1, 2, 3, 4, 5], [20, 20, 55, 88, 118, 155], 'ks', label='VIN - VOUT, Fig. 20 (read)')
    ax2 = ax[2].twinx(); ax2.plot([x[0] for x in f20], [x[1] for x in f20], 'r^-', label='VGATE - VIN, model'); ax2.set_ylabel('VGATE - VIN (V)', color='r')
    ax[2].set(xlabel='load (A)', ylabel='mV', title='LM5050-1 + SUM40N15-38 (Fig. 20)'); ax[2].legend(fontsize=7, loc='upper left')
    ax[3].plot(u['t'] * 1e9 - 2000, u['v']); ax[3].set(xlim=(-10, 60), xlabel='ns after IN+ rises', ylabel='OUT (V)', title='UCC27517 into 1.8 nF, VDD 12 V')
    fig.tight_layout(); fig.savefig(HERE / 'plots' / 'vendor-validation.png', dpi=110)
    (HERE / 'results' / 'vendor-validation.json').write_text(json.dumps(res, indent=1, default=float) + '\n')
    print(json.dumps(res, indent=1, default=lambda x: round(float(x), 2)))


if __name__ == '__main__':
    main()
