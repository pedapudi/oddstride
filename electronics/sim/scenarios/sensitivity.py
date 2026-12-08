#!/usr/bin/env python3
"""Which unknowns decide pass or fail for Tinfox's current-side results.

For the scenarios that draw the most (trot, crouch-jump, drops, downhill), run the bus with the undervoltage
cutoff and the hot-swap trips disarmed (so the waveform is not cut short) and read:
  * battery sag dV = Voc - lowest battery terminal voltage -> the lowest pack voltage at which the scenario runs
    without the core's 10S cutoff (27.83-29.84 V, verify.py) or PDN2's UVLO (25.91 V on VBAT_AUX)
  * peak shunt current against the TPS48111 short trip (177-242 A) and time above the overload level (112 A)
over pack resistance 15 / 30 / 60 mohm and the two actuator loss ends (windings 25 C regen_max with full regen
sharing; windings 145 C loss_max with no regen), worst PD gain.
"""
import json, pathlib
from dataclasses import replace
import numpy as np
import bus
from run_bus import joint_power, load
from tinfox_scenarios import GAINS

HERE = pathlib.Path(__file__).resolve().parent
CASES = ('trot_fwd', 'crouch_jump', 'drop30', 'downhill15')
MOTOR = {'cool': ('regen_max', 1.), 'hot': ('loss_max', 0.)}


def main():
    out = {}
    for name in CASES:
        for mk, (mend, regen) in MOTOR.items():
            for R in (.015, .030, .060):
                worst = dict(sag_V=0., shunt_peak_A=0., ms_over_112A=0., battery_peak_A=0.)
                for g in GAINS:
                    t, tau, w = load(name, g)
                    Pm = joint_power(tau, w, mend, regen, 36.)
                    p = replace(bus.P(voc=36.), R_int=R, uv_cut=0., I_sc=1e9, I_oc=112., V_tmr_oc=1e9, P_pdn2=150.,
                                C_motor=0. if mk == 'hot' else 4e-3)
                    o = bus.simulate(t, Pm, p)
                    vb = 36. - R * o['ib']
                    worst['sag_V'] = max(worst['sag_V'], round(float(36. - vb.min()), 2))
                    worst['shunt_peak_A'] = max(worst['shunt_peak_A'], round(float(o['ish'].max()), 1))
                    worst['battery_peak_A'] = max(worst['battery_peak_A'], round(float(o['ib'].max()), 1))
                    worst['ms_over_112A'] = max(worst['ms_over_112A'], round(float(np.sum(o['ish'] > 112) * p.dt * 1e3), 1))
                if worst['sag_V'] > 18:     # demand above the pack's maximum power Voc^2 / 4R: no operating point
                    worst = dict(collapse=f'demand exceeds Voc^2/4R = {36 ** 2 / (4 * R) / 1e3:.1f} kW; the rail collapses',
                                 sag_V=None, shunt_peak_A=None, battery_peak_A=None, ms_over_112A=None,
                                 short_trip='n/a', **{'min_pack_V_for_cutoff_29.84': None, 'min_pack_V_for_cutoff_27.83': None})
                    out[f'{name} {mk} R={R * 1e3:.0f}mohm'] = worst
                    print(f'{name:12s} {mk:4s} R {R * 1e3:3.0f} mohm: {worst["collapse"]}')
                    continue
                worst['min_pack_V_for_cutoff_29.84'] = round(29.84 + worst['sag_V'], 1)
                worst['min_pack_V_for_cutoff_27.83'] = round(27.83 + worst['sag_V'], 1)
                worst['short_trip'] = ('above 242 A' if worst['shunt_peak_A'] > 242 else 'between 177 and 242 A'
                                       if worst['shunt_peak_A'] > 177 else 'below 177 A')
                out[f'{name} {mk} R={R * 1e3:.0f}mohm'] = worst
                print(f'{name:12s} {mk:4s} R {R * 1e3:3.0f} mohm: sag {worst["sag_V"]:5.2f} V, battery {worst["battery_peak_A"]:6.1f} A, '
                      f'shunt {worst["shunt_peak_A"]:6.1f} A ({worst["short_trip"]}), {worst["ms_over_112A"]:5.1f} ms > 112 A, '
                      f'pack must be >= {worst["min_pack_V_for_cutoff_29.84"]} V (cutoff high end)')
    (HERE / 'results' / 'sensitivity.json').write_text(json.dumps(out, indent=1) + '\n')


if __name__ == '__main__':
    main()
