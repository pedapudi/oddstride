#!/usr/bin/env python3
"""Physical envelopes for the robots that have no model yet: the load quadruped, the agile biped and the load
biped (ROBOTS.md). No gait is invented for them; each envelope follows from mass, gravity and the actuators'
published ratings.

1. Descent: the mechanical power a robot gives up walking down a 15 degree slope is m g v sin(theta). All of it
   returned to the bus is the upper bound (copper loss and the computer's load only lower it).
2. Landing from 15 and 30 cm: the energy m g h is absorbed in the landing time t. Tinfox's MuJoCo drops give
   t = 29.5-56.5 ms over the 0.5x-2x gain sets (results/tinfox/checks.json). For a heavier robot whose gains are
   set for the same static sag fraction, leg stiffness k scales with m g / (sag x L) and the landing time
   pi/2 sqrt(m/k) with sqrt(L/g), independent of mass; leg length is taken as 1.0-1.5x Tinfox's (our estimate,
   no CAD yet), so t = 29.5-69 ms. Returned power is a half-sine of peak (pi/2) m g h / t, limited by what the
   joints can return (item 3's peak) and with total energy m g h.
3. Every joint braking at once, at its rated corner (rated torque at the speed the bus voltage allows) and at its
   peak corner, through motor.py at the regen_max end (cold windings, no gear, driver or drag loss): the most
   power the actuators can push back. Held for 0.5 s as a sustained case.
4. Every joint motoring at its rated corner (loss_max end, windings 145 C): pack current against the core's
   60 A continuous, 100 A for 10 s rating (D79) and the TPS48111 overload and short-trip levels.
Each case drives the averaged bus model (bus.py) at the overvoltage corner on a full 10S pair (42 V) and a full
14S pack (58.8 V).
"""
import json, math, pathlib
from dataclasses import replace
import numpy as np
import bus
from motor import Motor

HERE = pathlib.Path(__file__).resolve().parent
G = 9.81
# masses: SIMULATION-PLAN.md section 3 ranges (our estimate; no CAD). Joint lists: ROBOTS.md lines 7-10.
ROBOTS = {
    'load quadruped': dict(mass=(45., 60.), joints={'RS04': 8, 'RS03': 4}),
    'agile biped': dict(mass=(25., 35.), joints={'RS03': 4, 'RS06': 8}),
    'load biped': dict(mass=(40., 55.), joints={'RS04': 6, 'RS03': 4, 'RS02': 2}),
}
# RS02 is not modelled (not validated here); its nameplate power 170 W at 48 V (spec sheet S p10) bounds it.
RS02_BOUND_W = 170.
RATED = {'RS03': (20., 60.), 'RS04': (40., 120.), 'RS06': (11., 36.)}   # rated, peak N m (S p19, p23, p31)
T_LAND = (.0295, .0565)            # Tinfox drop15 / drop30 landing times over the gain sets (checks.json)
LEG_RATIO = (1.0, 1.5)             # heavy leg length over Tinfox's (our estimate)
V_DESC = (.3, 1.)                  # m/s walking speed down the slope (our estimate)
SLOPE = 15.
PACKS = (42., 58.8)
MOTORS = {n: Motor(n) for n in ('RS03', 'RS04', 'RS06')}


def corner_power(name, which, vbus, end, sign):
    """Bus power of one joint at its rated or peak torque, at the highest speed the bus allows (sign -1 braking)."""
    m = MOTORS[name]
    tau = RATED[name][0 if which == 'rated' else 1]
    w = m.max_speed(tau, vbus)
    return float(m.bus_power(np.array(sign * tau), np.array(w), end, vbus=vbus)), tau, w


def joints_power(joints, which, vbus, end, sign):
    P = 0.
    for n, k in joints.items():
        P += k * (sign * RS02_BOUND_W if n == 'RS02' else corner_power(n, which, vbus, end, sign)[0])
    return P


def run_bus(t, Pm, vpack):
    p = bus.corners(vpack)['ov']
    o = bus.simulate(t, Pm, p)
    s = o['summary']
    return dict(v_peak=s['v_bus_peak'], actuator_trip_s=s['actuator_trip_s'], brake_J=s['brake_energy_J'],
                brake_full_on_s=s['brake_full_on_s'], brake_peak_A=s['brake_peak_A'])


def tinfox_return_fraction():
    """Share of m g h that came back to the bus in Tinfox's 30 cm drop at the regen_max end (bus model)."""
    b = json.loads((HERE / 'results' / 'bus_scenarios.json').read_text())
    c = json.loads((HERE / 'results' / 'tinfox' / 'checks.json').read_text())
    m = c['static_support']['mass_kg']
    return b['drop30']['OV-42']['returned_J'] / (m * G * .30)


def main():
    p = bus.corners(42.)['ov']
    P_HOLD = 60. ** 2 / (p.R_dump + p.R_bpath) + p.P_pdn2   # brake fully on at the 60 V trip, plus the light PDN2 load
    f_tin = tinfox_return_fraction()
    out = dict(brake_hold_W_at_60V=round(P_HOLD), tinfox_drop30_return_fraction=round(f_tin, 3))
    print(f'brake holds {P_HOLD:.0f} W at 60 V; Tinfox returned {f_tin:.2f} of m g h in its 30 cm drop')
    for rname, r in ROBOTS.items():
        res = out[rname] = {}
        for vpack in PACKS:
            key = f'{vpack:g} V'
            res[key] = {}
            # 3: all joints braking
            for which in ('rated', 'peak'):
                P = -joints_power(r['joints'], which, vpack, 'regen_max', -1)
                t = np.array([0., .05, .0501, .55, .5501, 1.])
                Pm = np.array([0., 0., -P, -P, 0., 0.])
                res[key][f'all_braking_{which}'] = dict(returned_W=round(P), **run_bus(t, Pm, vpack))
            P_cap = -joints_power(r['joints'], 'peak', vpack, 'regen_max', -1)
            # 1: descent
            for m in r['mass']:
                for v in V_DESC:
                    P = m * G * v * math.sin(math.radians(SLOPE))
                    t = np.array([0., .05, .0501, 4.])
                    res[key][f'descent_{m:g}kg_{v:g}mps'] = dict(returned_W=round(P), **run_bus(t, np.array([0, 0, -P, -P]), vpack))
            # 2: landing
            for m in r['mass']:
                for h in (.15, .30):
                    for tl in (T_LAND[0] * math.sqrt(LEG_RATIO[0]), T_LAND[1] * math.sqrt(LEG_RATIO[1])):
                        E = m * G * h
                        Ppk = math.pi / 2 * E / tl
                        t = np.linspace(0, .05 + tl * 4, 4001)
                        s = np.clip((t - .05) / tl, 0, None)
                        prof = np.where((s > 0) & (s < 1), np.sin(np.pi * np.clip(s, 0, 1)), 0.) * Ppk
                        prof = np.minimum(prof, P_cap)
                        # spread any energy the joint limit clipped over the rest of the stroke, keeping m g h
                        e = np.trapezoid(prof, t)
                        tail = (t >= .05 + tl) & (t < .05 + tl + max(0., (E - e)) / P_cap)
                        prof[tail] = P_cap
                        res[key][f'landing_{m:g}kg_{h * 100:.0f}cm_{tl * 1e3:.0f}ms'] = dict(
                            E_J=round(E), P_peak_W=round(min(Ppk, P_cap)), joint_limited=Ppk > P_cap,
                            held_return_fraction=round(min(1., P_HOLD / min(Ppk, P_cap)), 2),
                            held_at_tinfox_fraction=bool(f_tin * min(Ppk, P_cap) <= P_HOLD),
                            **run_bus(t, -prof, vpack))
            # 4: all joints motoring at the rated corner, hot
            P = joints_power(r['joints'], 'rated', vpack, 'loss_max', +1)
            res[key]['all_motoring_rated_hot'] = dict(bus_W=round(P), pack_A=round(P / vpack, 1))
        print(rname)
        for key, v in res.items():
            for case, d in v.items():
                print(f'  {key:7s} {case:34s}', {k: d[k] for k in d if k in ('returned_W', 'P_peak_W', 'v_peak', 'actuator_trip_s',
                                                                         'brake_J', 'pack_A', 'joint_limited', 'held_return_fraction', 'held_at_tinfox_fraction')})
    (HERE / 'results' / 'heavy.json').write_text(json.dumps(out, indent=1) + '\n')


if __name__ == '__main__':
    main()
