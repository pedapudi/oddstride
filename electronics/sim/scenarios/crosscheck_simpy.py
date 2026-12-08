#!/usr/bin/env python3
"""Cross-check: the averaged bus model (bus.py) against electronics/pdn/sim.py's start-up and precharge results.

The two are independent implementations of the same circuit: sim.py builds ngspice netlists from parts.csv;
bus.py is a hand-written backward-Euler model of the averaged elements. They share only input values.

sim.py results compared (its printed output on this branch, 2026-12-08):
  * slowest regulated precharge including gate delay: 0.6493 s (30 / 42 / 58.8 V packs, 5.316 mF, 0.48 A standby
    ramped in below 12 V, lowest regulated current 0.915 A)
  * largest voltage step at hot-swap turn-on: 4.131 V (58.8 V pack, ready comparator at 0.939 of battery)
  * largest switch-on current: 153.4 A (58.8 V, 20 or 60 mohm, 1 uH, bank 0.4 mF or 5.3 mF, ESR pairs)
A closed-form value is given beside each as a third, independent figure.

Sources: the sim.py figures above are from running electronics/pdn/sim.py at commit ad71dfb (ours). The ready
comparator divider (R_VP_T1, R_VP_T2, R_VP_B against R_VB_T, R_VB_B) is read from electronics/pdn/parts.csv and
sim.py:147-173 (ours); the comparator offset 9 mV is sim.py's OFFV. Capacitor ESRs: C_PROT_BULK 30 mohm and
C_PROT_DAMP 0.11 ohm from electronics/pdn/parts.csv:16-17 (part descriptions); the 0.454 ohm used for the
330 uF electrolytic is sim.py:76's cold value (0.45 ohm at -25 C against 0.11 ohm max at 20 C), the least damping. Neither model is outside truth; the
closed forms are the independent check. The deciding unknown (loop inductance) is settled at the bench
(electronics/reviews/readiness/BRINGUP-pdn.md).
"""
import json, math, pathlib
import numpy as np
from dataclasses import replace
import bus

HERE = pathlib.Path(__file__).resolve().parent
SIMPY = dict(precharge_s=.6493, step_V=4.131, switch_on_A=153.4)
CAP_MAX = 4e-3 + 15e-6 + 1.2 * 1084e-6          # sim.py cap_max: motor bound + d88.BOARD_MAX
I_LO = .915
# ready comparator (sim.py): VBUS_MOTOR divider R_VP_T1 + R_VP_T2 over R_VP_B against the battery divider
# R_VB_T over R_VB_B (pdn/parts.csv), with the comparator's 9 mV offset at the motor-side divider
K_VP = 4.7 / (100 + 6.8 + 4.7)
RATIO = K_VP / (4.7 / (100 + 4.7))
OFFV = lambda v: .009 / (v * K_VP)


def precharge(vpack, ramp_load, bleed=3.4e3):
    p = replace(bus.P(voc=vpack), R_bleed=bleed, C_board=CAP_MAX, C_motor=0., pch_I=I_LO, standby=.48, P_pdn2=0., dt=2e-4,
                pch_ready=RATIO * 1.006 + OFFV(vpack))   # sim.py OFFV: 9 mV at the divider (B2/(T2+B2))
    if ramp_load:   # sim.py's standby shape: 0.48 A x min(1, V/12) instead of on above the 12 V motor trip
        p = replace(p, standby_ramp=True)
    tg = np.array([0., 2.6])
    r = bus.simulate(tg, np.zeros(2), p, events=[(0., 'START'), (.5, 'ARM')], state='OFF')
    done = [a for a, b in r['log'] if b.startswith('precharge done')]
    return (done[0] - .5) if done else math.inf


def precharge_closed_form(vpack):
    """t = delay + integral C dV / (I - I_load(V)), load 0.48 A x min(1, V/12) (sim.py's shape)."""
    v_end = vpack * (RATIO * 1.006) + OFFV(vpack) * vpack
    vs = np.linspace(0, v_end, 20001)
    il = .48 * np.minimum(1, vs / 12)
    return .0164 + float(np.trapezoid(CAP_MAX / (I_LO - il), vs))


def switch_on(vpack, Rb, cbank, esr_bank, esr_prot, L_link=0., dt=2e-8, T=2e-4):
    """Hot-swap closing onto the precharged bank: battery R-L, ideal diode, prot bank (220 uF polymer with ESR,
    330 uF x0.8 electrolytic with 0.454 ohm, 9.4 uF ceramic), shunt + 3 FETs, motor bank with ESR.
    Backward Euler at 20 ns; the switch closes at once (sim.py ramps a gate, so this is the upper bound)."""
    step = vpack * (1 - (RATIO * .994 - OFFV(vpack)))
    L, Rd, Rl = 1e-6, .5e-3, .2e-3 + .5e-3
    caps = [(220e-6, esr_prot), (.8 * 330e-6, .454), (9.4e-6, .004)]
    vcs = [vpack] * 3
    vb_c = vpack - step
    ib, ipk, il = 0., 0., 0.
    for _ in range(int(T / dt)):
        # unknowns: node voltage at prot side vn, motor-side cap voltage; solve 2x2 linear (all elements linear)
        # prot node KCL: ib' + sum (vc_i - vn)/(esr_i) ... use companion models: cap i -> conductance g_i=1/(esr_i+dt/C_i)
        g = [1 / (e + dt / c) for c, e in caps]
        Ieq = [gi * vc for gi, vc in zip(g, vcs)]
        gb = 1 / (esr_bank + dt / cbank); Ib_eq = gb * vb_c
        Lr = L / dt
        gbat = 1 / (Lr + Rb + Rd); Ibat_eq = gbat * (Lr * ib + vpack)
        gl = 1 / (Rl + L_link / dt); Il_eq = gl * (L_link / dt) * il    # link R-L companion model
        A = np.array([[gbat + sum(g) + gl, -gl], [-gl, gl + gb]])
        bvec = np.array([Ibat_eq + sum(Ieq) - Il_eq, Ib_eq + Il_eq])
        vn, vm = np.linalg.solve(A, bvec)
        ib = max(0., (Lr * ib + vpack - vn) / (Lr + Rb + Rd))
        il = (vn - vm) * gl + Il_eq
        ipk = max(ipk, il)
        vcs = [vc + dt / c * gi * (vn - vc) for (c, e), gi, vc in zip(caps, g, vcs)]
        vb_c = vb_c + dt / cbank * gb * (vm - vb_c)
    return step, ipk


def closed_form_switch_on(vpack, Rb, esr_bank, esr_prot):
    """Initial current at t=0+: the step divided by the loop through the stiffest source on the protected side
    (the 220 uF polymer, in parallel with the battery branch, which carries nothing at t=0+ because of L)."""
    step = vpack * (1 - (RATIO * .994 - OFFV(vpack)))
    r_src = 1 / (1 / esr_prot + 1 / .454 + 1 / .004)
    return step / (r_src + .7e-3 + esr_bank)


def main():
    out = {}
    rows = []
    for v in (30., 42., 58.8):
        rows.append(dict(pack_V=v, bus_py_step_load=round(precharge(v, False) + .0, 4),
                         bus_py_ramp_load=round(precharge(v, True), 4),
                         bus_py_ramp_load_no_bleed=round(precharge(v, True, 1e12), 4),
                         closed_form=round(precharge_closed_form(v), 4)))
    out['precharge_s'] = dict(rows=rows, sim_py_slowest=SIMPY['precharge_s'],
                              bus_py_slowest=max(r['bus_py_step_load'] for r in rows))
    worst = (0, None)
    cases = []
    for Rb in (.02, .06):
        for cb in (.4e-3, CAP_MAX):
            for esr_b, esr_p in ((.02, .03), (.005, .015)):
                st, ipk = switch_on(58.8, Rb, cb, esr_b, esr_p)
                st, ipk_l = switch_on(58.8, Rb, cb, esr_b, esr_p, L_link=30e-9)
                cases.append(dict(Rb=Rb, C_bank=cb, esr_bank=esr_b, esr_prot=esr_p, peak_A=round(ipk, 1),
                                  peak_A_with_30nH=round(ipk_l, 1),
                                  closed_form_t0_A=round(closed_form_switch_on(58.8, Rb, esr_b, esr_p), 1)))
                if ipk_l > worst[0]:
                    worst = (ipk_l, cases[-1])
    out['switch_on'] = dict(step_V=round(st, 3), sim_py_step_V=SIMPY['step_V'], cases=cases,
                            bus_py_peak_A_30nH=round(worst[0], 1), bus_py_peak_A_no_L=max(c['peak_A'] for c in cases), sim_py_peak_A=SIMPY['switch_on_A'])
    (HERE / 'results' / 'crosscheck_simpy.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
