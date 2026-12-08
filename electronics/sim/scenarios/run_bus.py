#!/usr/bin/env python3
"""Tinfox scenarios through the actuator model (motor.py) and the averaged bus (bus.py), at both ends of the
deciding unknowns.

Ends (inputs/bus.csv, inputs/motors.csv):
  OV-42   overvoltage end, full M18 pair (42 V): actuators return every braking watt at the regen_max loss end
          (regen fraction 1), least bus capacitance (no actuator capacitance), PDN2 light (15 W), highest brake
          thresholds, slowest ideal-diode re-enhancement.
  OV-58.8 the same on a full 14S pack: the brake's fixed 59.16-59.92 V level is then the only clamp before 60 V.
  HOT-36  current end, 36 V pack (half charge) at 60 mohm: actuators at the loss_max end (windings 145 C) and
          return nothing (regen fraction 0), lowest overload level (112 A) and short trip (177 A), fastest timer
          charge, timer discharged by the 39 k bleeder only, PDN2 at 150 W, highest undervoltage cutoff 29.84 V.
  COOL-36 the other end: 36 V at 15 mohm, windings 25 C at the regen_max loss end with full regen sharing,
          nominal trip levels, timer reset at once, lowest cutoff 27.83 V.
Each scenario is run at the three PD gain sets; the table reports the worst gain for each quantity.
After an E-stop the actuators keep drawing their pre-stop power until the isolated rail falls below their 12 V
trip (they do not see the E-stop), which is the hard case for the brake; the MuJoCo side models them as shorted
windings after the stop, which return nothing to a collapsed rail (back-EMF checked below).
"""
import json, math, pathlib
from dataclasses import replace
import numpy as np
import bus
from motor import Motor
from tinfox_scenarios import SCENARIOS, GAINS, OUT as TIN

HERE = pathlib.Path(__file__).resolve().parent
RS06 = Motor('RS06')
ENDS = {'OV-42': ('regen_max', 1., 'ov', 42.), 'OV-58.8': ('regen_max', 1., 'ov', 58.8),
        'HOT-36': ('loss_max', 0., 'stress', 36.), 'COOL-36': ('regen_max', 1., 'light', 36.)}


def joint_power(tau, w, end, regen, vbus):
    P = RS06.bus_power(tau, w, end, vbus=vbus)
    if regen == 0.:
        P = np.maximum(P, 0.)
    return P.sum(axis=1)


def load(name, g):
    z = np.load(TIN / f'{name}_g{g}.npz', allow_pickle=True)
    return z['t'], z['tau'], z['w']


def bus_case(name, g, end_name):
    mend, regen, corner, vpack = ENDS[end_name]
    p = bus.corners(vpack)[corner]
    if name == 'estop_trot':
        t, tau, w = load('trot_fwd', g)           # actuators keep their pre-stop draw (see docstring)
        t2, tau2, w2 = load('estop_trot', g)
        T_end = t2[-1]
        Pm = joint_power(tau, w, mend, regen, vpack)
        Pm = np.interp(t2, t, Pm, right=Pm[-1])
        t = t2
        events = [(2.0, 'ESTOP')]
    elif name == 'shutdown_after_descent':
        t, tau, w = load(name, g)
        Pm = joint_power(tau, w, mend, regen, vpack)
        Pm[t >= 5.0] = 0.                          # zero current commanded; standby stays in bus.py
        t = np.r_[t, 8.0]; Pm = np.r_[Pm, 0.]
        events = [(5.1, 'DISARM'), (7.5, 'AUX_OFF')]
    elif name == 'stand_up':                       # start-up: button, arm, precharge, then the motion
        t, tau, w = load(name, g)
        Pm = joint_power(tau, w, mend, regen, vpack)
        shift = 1.2
        t = np.r_[0., shift - 1e-3, t + shift]; Pm = np.r_[0., 0., Pm]
        events = [(0., 'START'), (.3, 'ARM')]
        return bus.simulate(t, Pm, p, events=events, state='OFF')
    else:
        t, tau, w = load(name, g)
        Pm = joint_power(tau, w, mend, regen, vpack)
        events = []
    return bus.simulate(t, Pm, p, events=events)


def back_emf_after_stop(g):
    """Largest rectified back-EMF (line-line peak) of any joint after the E-stop, against the 12 V motor trip."""
    z = np.load(TIN / f'estop_trot_g{g}.npz', allow_pickle=True)
    k = z['t'] > 2.0
    wmax = float(np.abs(z['w'][k]).max())
    return round(math.sqrt(3) * RS06.ke_ph * RS06.N * wmax, 2), round(wmax, 2)


def main():
    res = {}
    traces = {}
    for name in SCENARIOS:
        res[name] = {}
        for end in ENDS:
            rows = []
            for g in GAINS:
                o = bus_case(name, g, end)
                s = o['summary']; s['gain'] = g
                rows.append(s)
                key = (name, end, g)
                traces[key] = o
            worst = dict(
                v_bus_peak=max(r['v_bus_peak'] for r in rows),
                v_bus_min_running=min((r['v_bus_min_running'] for r in rows if r['v_bus_min_running'] is not None), default=None),
                v_prot_min=min(r['v_prot_min'] for r in rows),
                actuator_trip=[r['gain'] for r in rows if r['actuator_trip_s'] is not None],
                brake_energy_J=max(r['brake_energy_J'] for r in rows),
                brake_full_on_s=max(r['brake_full_on_s'] for r in rows),
                brake_peak_A=max(r['brake_peak_A'] for r in rows),
                returned_J=max(r['returned_energy_J'] for r in rows),
                shunt_peak_A=max(r['shunt_peak_A'] for r in rows),
                timer_peak_frac=max(r['timer_peak_frac'] for r in rows),
                latched=[r['gain'] for r in rows if r['latched']],
                uv_cutoff=[r['gain'] for r in rows if r['uv_cutoff']],
                battery_min_V=min(r['battery_min_V'] for r in rows),
                pdn2_off_s=max(r['pdn2_off_s'] for r in rows),
                per_gain=rows)
            res[name][end] = worst
            print(f"{name:24s} {end:8s} Vpk {worst['v_bus_peak']:6.2f}  Vmin {worst['v_bus_min_running']}  "
                  f"Vprot_min {worst['v_prot_min']:6.2f}  brake {worst['brake_energy_J']:7.1f} J full-on "
                  f"{worst['brake_full_on_s']:.3f} s  pk {worst['brake_peak_A']:5.1f} A  shunt {worst['shunt_peak_A']:6.1f} A  "
                  f"timer {worst['timer_peak_frac']:.2f}  trip {worst['actuator_trip']} latch {worst['latched']} "
                  f"uv {worst['uv_cutoff']} batmin {worst['battery_min_V']}")
    res['estop_back_emf'] = {g: back_emf_after_stop(g) for g in GAINS}
    (HERE / 'results' / 'bus_scenarios.json').write_text(json.dumps(res, indent=1, default=str) + '\n')
    # keep the loss traces of the hardest current case and the hardest braking case for the thermal step
    stress = max(((k, o) for k, o in traces.items() if k[1] == 'HOT-36'), key=lambda kv: float(np.sum(kv[1]['pqhs'])))
    brake = max(((k, o) for k, o in traces.items() if k[1].startswith('OV')), key=lambda kv: float(np.sum(kv[1]['pres'])))
    for tag, (k, o) in (('stress', stress), ('brake', brake)):
        np.savez_compressed(HERE / 'results' / f'losses_{tag}.npz', key=np.array(k, dtype=object), t=o['t'],
                            pqid=o['pqid'], pqhs=o['pqhs'], pshunt=o['pshunt'], pchop=o['pchop'], pres=o['pres'],
                            vm=o['vm'], vp=o['vp'], ish=o['ish'], ibr=o['ibr'])
        print('loss trace', tag, k)
    # bus waveforms for PDN2 (simulation 6): the largest and fastest VBAT_PROT swings
    swing = max(((k, o) for k, o in traces.items()), key=lambda kv: float(np.max(np.abs(np.diff(kv[1]['vp'])))))
    hi = max(((k, o) for k, o in traces.items()), key=lambda kv: float(kv[1]['vp'].max() - kv[1]['vp'][0]))
    for tag, (k, o) in (('fastest', swing), ('highest', hi)):
        np.savez_compressed(HERE / 'results' / f'vbat_prot_{tag}.npz', key=np.array(k, dtype=object), t=o['t'], vp=o['vp'])
        print('VBAT_PROT trace', tag, k)


if __name__ == '__main__':
    main()
