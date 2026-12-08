#!/usr/bin/env python3
"""Pack current against jump height for Tinfox, from a gentle hop to the scripted crouch-jump.

The jump is the crouch-jump of tinfox_scenarios.py (crouch 85 mm in 0.6 s, then extend 115 mm). Only the time
the push-off reference takes is varied, from 400 ms (a gentle hop) to 60 ms (the scripted jump). The actuators
are torque-limited by the RS06 torque-speed envelope at 36 V and nothing else (no artificial cap, decision D42).

For each run:
  * jump height (base apex above the standing height) and take-off speed (largest upward base speed), with the
    ballistic check h = v^2 / 2g;
  * pack current from the bus model at 36 V, with the hot-swap trips and the undervoltage cutoff disarmed so the
    whole demand is seen, at two ends: windings 25 C with full regeneration sharing and a 15 mohm pack
    ('cool'), windings 145 C with no regeneration and a 60 mohm pack ('hot');
  * how long the pack current stays above 60 A, 100 A, 112 A (lowest overload level) and 177 A (lowest short
    trip), and which joints carry the peak;
  * an independent sum at the peak instant: for each joint, mechanical power tau x omega plus the copper loss
    1.5 x Ipk^2 x R_phase with Ipk read from RobStride's own torque-current points (no-load, rated, peak), divided
    by the bus voltage. It uses the maker's numbers directly instead of motor.py's bus_power.
"""
import json, math, pathlib
from dataclasses import replace
import numpy as np
import bus
import tinfox_scenarios as ts
from motor import Motor
from run_bus import joint_power

HERE = pathlib.Path(__file__).resolve().parent
RS06 = Motor('RS06')
EXT_MS = (400, 300, 200, 150, 140, 130, 120, 110, 100, 80, 60)
GAINS = (1., 2.)
# end: (motor.py loss end, regen fraction, pack resistance, actuator capacitance, winding C, current factor, R factor)
ENDS = {'cool': ('regen_max', 1., .015, 4e-3, 25., .9, .9), 'hot15': ('loss_max', 0., .015, 0., 145., 1.1, 1.1),
        'hot60': ('loss_max', 0., .060, 0., 145., 1.1, 1.1)}
V = 36.
JOINTS = [f'{l}_{j}' for l in ts.LEGS for j in ('roll', 'hip', 'knee')]
# RobStride RS06 torque-current points (output N m, phase A peak): no-load 0.98 Arms, rated 11 N m at 14.3 Apk,
# peak 36 N m at 57 Apk (CN RS06 manual 2026-10-23 p7-8; spec sheet 2026-10-09 p31). Line resistance 0.23 ohm (S p31).
TAU_PTS, IPK_PTS = (0., 11., 36.), (.98 * math.sqrt(2), 14.3, 57.)
R_PH = .23 / 2


def hand_power(tau, w, T, fi, fr):
    """Joint bus power from the maker's points with the same current and resistance tolerance as the end, but
    no gear, driver or drag loss (copper temperature coefficient 0.00393 /K)."""
    ipk = fi * np.interp(np.abs(tau), TAU_PTS, IPK_PTS)
    return tau * w + 1.5 * ipk ** 2 * fr * R_PH * (1 + .00393 * (T - 25))


def one(ext, g):
    name = f'crouch_jump_ext{ext}'
    r = ts.run(name, g)
    c = ts.checks(name, g, r)
    dt = r['t'][1] - r['t'][0]
    vz = np.gradient(r['z'], dt)
    k_apex = int(np.argmax(r['z']))
    v_to = float(vz[:k_apex + 1].max())
    row = dict(push_ms=ext, gain=g, jump_height_m=c['jump_height_m'], takeoff_mps=round(v_to, 2),
               ballistic_height_m=round(v_to ** 2 / (2 * 9.81), 3), peak_tau=c['peak_tau'], energy_ok=c['energy_ok'])
    for end, (mend, regen, R, Cm, T, fi, fr) in ENDS.items():
        Pm = joint_power(r['tau'], r['w'], mend, regen, V)
        p = replace(bus.P(voc=V), R_int=R, uv_cut=0., I_sc=1e9, I_oc=1e9, V_tmr_oc=1e9, P_pdn2=150., C_motor=Cm)
        o = bus.simulate(r['t'], Pm, p)
        ib = o['ib']
        kb = int(np.argmax(ib))
        k = min(int(np.searchsorted(r['t'], o['t'][kb])), len(r['t']) - 1)   # MuJoCo sample at the bus peak
        hand = hand_power(r['tau'][k], r['w'][k], T, fi, fr)
        if float(o['vm'].min()) < V / 2:     # past the pack's maximum-power point V^2/4R: no operating point
            row[end] = dict(collapse=True, demand_peak_kW=round(float(Pm.max() + 150) / 1e3, 2),
                            pack_max_kW=round(V ** 2 / (4 * R) / 1e3, 2))
            continue
        hand_I = float(np.sum(hand if regen else np.maximum(hand, 0)) / o['vm'][kb]) + 150. / o['vp'][kb]   # + PDN2 150 W
        big = np.argsort(-np.abs(r['tau'][k]))[:8]
        row[end] = dict(
            collapse=False, pack_peak_A=round(float(ib.max()), 1), t_peak_s=round(float(o['t'][kb]), 3),
            demand_peak_kW=round(float(Pm.max() + 150) / 1e3, 2),
            ms_over={a: round(float(np.sum(ib > a) * p.dt * 1e3), 1) for a in (60, 100, 112, 142, 177, 242)},
            longest_ms_over_112=round(float(_longest(ib > 112) * p.dt * 1e3), 1),
            hand_sum_A=round(hand_I, 1),
            pack_min_V=round(float(V - R * ib.max()), 2),
            joints_at_peak={JOINTS[j]: (round(float(r['tau'][k][j]), 1), round(float(r['w'][k][j]), 1)) for j in big
                            if abs(r['tau'][k][j]) > 5})
    return row, r


def _longest(mask):
    best = cur = 0
    for m in mask:
        cur = cur + 1 if m else 0
        best = max(best, cur)
    return best


def plot(rows):
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    for g, mk in ((1., 'o'), (2., 's')):
        rr = sorted((x for x in rows if x['gain'] == g), key=lambda x: x['jump_height_m'])
        h = [x['jump_height_m'] * 100 for x in rr]
        for end, col, ls in (('hot15', '#c0392b', '-'), ('cool', '#2471a3', '--')):
            ax.plot(h, [x[end].get('pack_peak_A', np.nan) for x in rr], mk + ls, color=col,
                    label=f'{"windings 145 C, no regen" if end == "hot15" else "windings 25 C, full regen"}, gain x{g:g}')
    ax.axhline(60, color='0.3', lw=1); ax.text(.3, 62, '60 A continuous (D79)', fontsize=8)
    ax.axhline(100, color='0.3', lw=1, ls=':'); ax.text(.3, 102, '100 A for 10 s (D79)', fontsize=8)
    ax.axhspan(112, 142, color='#f5b041', alpha=.25); ax.text(.3, 125, 'overload level 112-142 A (timer 1.55-6.18 s)', fontsize=8)
    ax.axhspan(177, 242, color='#e74c3c', alpha=.2); ax.text(.3, 205, 'short trip 177-242 A (acts in microseconds)', fontsize=8)
    ax.set_xlabel('jump height, cm (base apex above standing height)'); ax.set_ylabel('peak pack current, A (36 V, 15 mohm pack)')
    ax.set_xlim(left=0); ax.set_ylim(0, max(320, max(x['hot15'].get('pack_peak_A', 0) for x in rows) * 1.05))
    ax.legend(fontsize=7, loc='lower right'); ax.grid(alpha=.3)
    fig.tight_layout(); fig.savefig(HERE / 'figures' / 'jump_current.png', dpi=130)


def main():
    rows = []
    for g in GAINS:
        for ext in EXT_MS:
            row, _ = one(ext, g)
            rows.append(row)
            print(row['push_ms'], row['gain'], row['jump_height_m'], row['takeoff_mps'], row['ballistic_height_m'],
                  *[(e, row[e].get('pack_peak_A'), row[e].get('hand_sum_A'), row[e].get('t_peak_s'), row[e]['demand_peak_kW'],
                     row[e].get('ms_over'), row[e].get('joints_at_peak') if e == 'hot15' and g == 1 else '') for e in ENDS])
    (HERE / 'results' / 'jump_sweep.json').write_text(json.dumps(rows, indent=1) + '\n')
    plot(rows)


if __name__ == '__main__':
    main()
