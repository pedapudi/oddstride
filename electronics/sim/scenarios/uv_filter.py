#!/usr/bin/env python3
"""Undervoltage cutoff with a sense filter: does Tinfox still ride through its load sags, and does a low pack still
turn the motors off?

Purpose of the cutoff: it protects the cells from over-discharge, which builds up as charge is drawn below the
cell's lower voltage limit, over minutes. A sag under a millisecond-scale load peak is resistance drop, not a
discharged cell, and does no harm. Battery-management chips therefore delay their undervoltage response: TI's
bq76920 family offers 1, 4, 8 or 16 s (PROTECT3 UV_DELAY) [BQ76920]. A first-order filter of 10-50 ms on the
board's cutoff sense is far inside that, so it gives up nothing the cutoff exists for.

Method: bus.py at the HOT-36 corner (36 V, 60 mohm, windings 145 C, highest cutoff 29.84 V, PDN2 at 150 W) and at
the COOL-36 corner, for every scenario and gain, with the cutoff filter time constant uv_tau = 0 (the board before
this change), 10, 20 and 21 ms (either side of the shortest that rides through every case), and 20.5, 35 and 39 ms,
the lowest, nominal and highest values of the fitted C_UV_FILT with a 10S pack (4.7 uF 25 V X5R on HS_UVLO_NODE
through 7.52 kohm; 2.7-5.2 uF effective; pdn/CHANGES.md). Each run is done twice: as the board is (short trip 177 A at the HOT corner), and
with the short trip disarmed, so that the cutoff's own behaviour is visible when a jump crosses the short trip.

Low-pack checks (the cutoff must still act):
  * the trot on a pack 0.5 V above the cutoff in open circuit (its sag takes it well below): time to cut off;
  * a ramp: the open-circuit voltage falling through the cutoff at 1 V/s (far faster than a real discharge): the
    cutoff's lag behind the crossing, which a first-order filter makes equal to uv_tau.

Independent bound: a first-order filter driven by a sag of depth d below the threshold, starting a margin m above it,
trips only if the sag lasts longer than uv_tau ln((m + d) / d) (closed form for a step). Each scenario's longest
continuous stretch below the cutoff is compared with this.

Writes results/uv_filter.json.
"""
import json, math, pathlib
from dataclasses import replace
import numpy as np
import bus
from run_bus import joint_power, load, ENDS
from tinfox_scenarios import GAINS, SCENARIOS

HERE = pathlib.Path(__file__).resolve().parent
TAUS = (0.0, 0.010, 0.020, 0.0205, 0.021, 0.035, 0.039)   # none; the brief's low end; below and at the ride-through need with the fitted lowest between; C_UV_FILT nominal and highest (10S)
NAMES = [n for n in SCENARIOS if n not in ('stand_up', 'shutdown_after_descent', 'estop_trot')]


def longest_below(t, v, level):
    below = v < level; best = run = 0.0
    for k in range(1, len(t)):
        run = run + (t[k] - t[k - 1]) if below[k] else 0.0
        best = max(best, run)
    return best


def scenario_runs():
    out = {}
    for end in ('HOT-36', 'COOL-36'):
        mend, regen, corner, vpack = ENDS[end]
        for name in NAMES:
            for tau in TAUS:
                for trip in ('board', 'disarmed'):
                    rows = []
                    for g in GAINS:
                        t, tq, w = load(name, g)
                        Pm = joint_power(tq, w, mend, regen, vpack)
                        p = replace(bus.corners(vpack)[corner], uv_tau=tau)
                        if trip == 'disarmed':
                            p = replace(p, I_sc=1e9, V_tmr_oc=1e9)
                        o = bus.simulate(t, Pm, p)
                        # the unfiltered sag, with the cutoff off, for the bound
                        q = replace(p, uv_cut=0., I_sc=1e9, V_tmr_oc=1e9)
                        o2 = bus.simulate(t, Pm, q)
                        below = longest_below(o2['t'], o2['vp'], p.uv_cut)
                        depth = max(0.0, p.uv_cut - float(o2['vp'].min()))
                        margin = float(o2['vp'][0]) - p.uv_cut
                        bound = (tau * math.log((margin + depth) / depth) if depth > 0 and tau > 0 else 0.0)
                        s = o['summary']
                        rows.append(dict(gain=g, uv_cutoff=s['uv_cutoff'], latched=s['latched'], vprot_min=s['v_prot_min'],
                                         shunt_peak_A=s['shunt_peak_A'], longest_below_cutoff_ms=round(below * 1e3, 1),
                                         sag_depth_below_cutoff_V=round(depth, 2),
                                         closed_form_needs_ms=round(bound * 1e3, 1), log=s['log'][:3]))
                    key = f'{end} {name} tau={tau * 1e3:g}ms trip={trip}'
                    out[key] = rows
                    print(f"{key:58s} cutoff {[r['gain'] for r in rows if r['uv_cutoff']]} latch "
                          f"{[r['gain'] for r in rows if r['latched']]} below {max(r['longest_below_cutoff_ms'] for r in rows):5.1f} ms "
                          f"(depth {max(r['sag_depth_below_cutoff_V'] for r in rows):.2f} V; a step that deep trips after "
                          f"{max(r['closed_form_needs_ms'] for r in rows):.1f} ms)", flush=True)
    return out


def low_pack():
    out = {}
    base = bus.corners(36.)['stress']
    cut = base.uv_cut
    for tau in TAUS:
        r = {}
        # trot on a pack 0.5 V above the cutoff
        t, tq, w = load('trot_fwd', 1.0)
        Pm = joint_power(tq, w, 'loss_max', 0., 36.)
        p = replace(base, voc=cut + 0.5, uv_tau=tau, I_sc=1e9)
        o = bus.simulate(t, Pm, p)
        hit = [a for a, b in o['summary']['log'] if 'undervoltage' in b]
        r['trot_on_low_pack_ms'] = round(hit[0] * 1e3, 1) if hit else None
        # ramp of the open-circuit voltage through the cutoff at 1 V/s: lag after the crossing
        dt = base.dt; T = 3.0; n = int(T / dt)
        tt = np.arange(n) * dt
        v = cut + 1.0 - 1.0 * tt
        vf = v[0]; tcut = None
        for k in range(n):
            vf = v[k] if tau <= 0 else vf + (v[k] - vf) * (1 - math.exp(-dt / tau))
            if vf < cut:
                tcut = tt[k]; break
        r['ramp_lag_ms'] = round((tcut - 1.0) * 1e3, 1)
        out[f'tau={tau * 1e3:g}ms'] = r
        print(f'low pack, tau {tau * 1e3:3.0f} ms: {r}', flush=True)
    return out


def main():
    res = dict(scenarios=scenario_runs(), low_pack=low_pack())
    (HERE / 'results' / 'uv_filter.json').write_text(json.dumps(res, indent=1, default=str) + '\n')


if __name__ == '__main__':
    main()
