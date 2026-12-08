#!/usr/bin/env python3
"""Simulation 1: averaged motor-core bus model with the POWER-SEQUENCE.md state machine.

Circuit (inputs/bus.csv names in brackets), averaged over the brake's ~10 kHz switching:

  pack Voc --R_int--L_loop--> [ideal diode, LM5050 + 3 HYG015] --> VBAT_PROT (C_prot + C_pdn2, PDN2 150 W)
     VBAT_PROT --[shunt + 3 HYG015, TPS48111]--> VBUS_MOTOR (C_board + C_motor, ESR) --> motors (power P/V),
     bleed, brake chopper (comparator with hysteresis, 2.2 ohm dump), precharge current source when arming.

Each step (backward Euler, 0.1 ms) solves the node voltage(s) with the constant-power loads at the new voltage.
The ideal diode conducts forward (R_on), blocks reverse (current held at zero) and after a block re-enhances its
gate for `id_reenhance` seconds, conducting through the body diode meanwhile. The brake is averaged: its duty is
the position of the rail inside the hysteresis band, 0 below (V_on - hys) and 1 above V_on, which keeps the rail
in the band while the returned current is below V/R and lets it rise once the brake is fully on. The TPS48111
timer charges at I_tmr against R_tmr while the shunt current exceeds I_oc, trips at V_tmr_oc, and between
overloads discharges through R_tmr alone (slow bound) or resets at once (fast bound). A shunt current over I_sc
latches the hot-swap off at once.

State machine (POWER-SEQUENCE.md): OFF -> STARTING (PDN2 load on) -> PRECHARGE (on the arm event, after the
16.4 ms gate delay; regulated current until the ready comparator) -> RUN (hot-swap on) -> DISARMED (E-stop,
P0 or a hot-swap trip opens the hot-swap at once; the motor rail is then fed by nothing) -> OFF (AUX off).
A core undervoltage cutoff (uv_cut, the 10S 27.83-29.84 V comparator of electronics/pdn/verify.py:97-99) turns
the motors off when VBAT_PROT, as the comparator sees it, falls below it. Without a filter the model applies it on
the 0.1 ms step; uv_tau gives the first-order filter of C_UV_FILT on the comparator node HS_UVLO_NODE.

Sources (full entries in inputs/sources.csv; every value's source is in inputs/bus.csv):
  [TI-TPS4811] SLUSEE5E (revised April 2026): overload and short-trip thresholds, timer current and threshold,
  timer discharge (section 8.3.3.1). [TI-LM5050] SNVS629F: reverse-current turn-off. [HY-HYG015] V1.0:
  RDS(on), body diode. [ADI-ADR02] Rev. R and [TI-LM2903B] SLCS005AH: brake thresholds through
  electronics/pdn/verify.py:342-358 (ours). Board values (capacitors, resistors, fuse): electronics/pdn/parts.csv
  (ours). State machine: electronics/POWER-SEQUENCE.md (ours). Battery resistance and loop inductance are our
  estimates (inputs/bus.csv pack.R_int, pack.L_loop).
"""
import csv, math, pathlib
from dataclasses import dataclass, field, replace
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent


@dataclass
class P:
    voc: float = 36.0
    R_int: float = .030
    L_loop: float = 1e-6
    id_R: float = .5e-3
    id_reenhance: float = .010
    id_body: float = .8
    hs_R: float = .9e-3
    I_oc: float = 127.
    I_sc: float = 210.
    I_tmr: float = 82e-6
    V_tmr_oc: float = 1.2
    C_tmr: float = 188e-6
    R_tmr: float = 39e3
    tmr_reset: str = 'slow'        # 'slow' = bleeder only, 'fast' = instant reset
    C_board: float = 1084e-6
    C_motor: float = 2e-3
    C_prot: float = 550e-6
    C_pdn2: float = 280e-6
    R_bleed: float = 3.4e3
    k_track: float = 1.02
    V_fixed: float = 59.55
    hys: float = .26
    R_dump: float = 2.2
    R_bpath: float = .011
    P_pdn2: float = 150.
    pdn2_uvlo: tuple = (27.75, 29.0)    # highest falling corner (pdn2/CHANGES.md:169) and that plus the 1.25 V nominal hysteresis
    trip_V: float = 60.0
    uv_cut: float = 0.             # core undervoltage cutoff on the battery side (FAULT_N; verify.py 10S 27.83-29.84 V)
    uv_tau: float = 0.             # time constant of the cutoff's sense filter (C_UV_FILT on HS_UVLO_NODE); 0 = none
    uv_V: float = 12.0
    standby: float = 12 * .018
    standby_ramp: bool = False      # sim.py's shape: standby x min(1, V/12)
    pch_I: float = 1.106
    pch_ready: float = .939 * 1.006
    pch_delay: float = .0164
    pch_R: float = 1.0 * 1.017 + .01   # compliance: R_PCH_CS (sim.py)
    dt: float = 1e-4


def corners(vpack):
    """Named corners of the declared ranges (inputs/bus.csv)."""
    base = P(voc=vpack)
    return {
        # least capacitance, most returned power absorbed by nothing else: overvoltage stress
        'ov': replace(base, R_int=.060, uv_cut=27.83 if vpack < 43 else 40.95, C_board=1084e-6 * .8, C_motor=0., C_prot=550e-6 * .8, C_pdn2=253e-6,
                      P_pdn2=15., k_track=1.0276, V_fixed=59.92, id_reenhance=.020),
        # stiffest supply is not worst here; highest resistance and slowest timer reset: current and sag stress
        'stress': replace(base, R_int=.060, L_loop=2e-6, uv_cut=29.84 if vpack < 43 else 44.03, id_R=.85e-3, hs_R=1.1e-3, I_oc=112., I_sc=177.,
                          I_tmr=91e-6, V_tmr_oc=1.112, C_tmr=188e-6 * .62, R_tmr=39e3 * 1.021,
                          tmr_reset='slow', C_motor=4e-3, P_pdn2=150., id_reenhance=.020),
        # least current: stiff pack, nominal trip levels, timer reset at once, lowest cutoff
        'light': replace(base, R_int=.015, L_loop=.5e-6, tmr_reset='fast', uv_cut=27.83 if vpack < 43 else 40.95,
                         C_motor=4e-3, P_pdn2=150.),
        'nominal': base,
    }


def simulate(t_grid, p_motor, p, events=(), state='RUN', v0=None, p_pdn2=None):
    """Run the bus. p_motor: total actuator battery-side power (W, negative = returned) on t_grid.
    events: [(t, name)] with name in ARM, ESTOP, DISARM, AUX_OFF, START. Returns a dict of traces and a summary."""
    dt = p.dt
    n = int(round((t_grid[-1] - t_grid[0]) / dt)) + 1
    t = t_grid[0] + dt * np.arange(n)
    Pm = np.interp(t, t_grid, p_motor)
    Pp = np.full(n, p.P_pdn2) if p_pdn2 is None else np.interp(t, t_grid, p_pdn2)
    ev = sorted(events)
    Cp = p.C_prot + p.C_pdn2
    Cm = p.C_board + p.C_motor
    Gd = 1 / (p.R_dump + p.R_bpath)
    vm = vp = (p.voc if v0 is None else v0)
    if state in ('OFF',):
        vm = 0.; vp = p.voc
    vc = vm
    ib = 0.
    vt = 0.
    vf = vp                      # the cutoff comparator's filtered view of VBAT_PROT
    diode = 'on'; d_since = 0.
    pdn2_on = state in ('RUN', 'STARTING', 'DISARMED', 'PRECHARGE')
    pch_t0 = None
    motors_tripped = None
    out = {k: np.zeros(n) for k in ('vm', 'vp', 'ib', 'ish', 'ibr', 'duty', 'vt', 'pqid', 'pqhs', 'pshunt',
                                     'pchop', 'pres', 'pm_eff')}
    st_code = np.zeros(n, int)
    codes = {'OFF': 0, 'STARTING': 1, 'PRECHARGE': 2, 'RUN': 3, 'DISARMED': 4, 'LATCHED': 5}
    log = []
    ei = 0
    for k in range(n):
        tk = t[k]
        while ei < len(ev) and ev[ei][0] <= tk + 1e-12:
            name = ev[ei][1]; ei += 1
            if name == 'START' and state == 'OFF':
                state = 'STARTING'; pdn2_on = True
            elif name == 'ARM' and state in ('STARTING', 'DISARMED'):
                state = 'PRECHARGE'; pch_t0 = tk
            elif name in ('ESTOP', 'DISARM') and state in ('RUN', 'PRECHARGE'):
                state = 'DISARMED'; log.append((tk, name))
            elif name == 'AUX_OFF':
                pdn2_on = False
                if state not in ('RUN', 'PRECHARGE'):
                    state = 'OFF'
            log.append((tk, 'event ' + name))
        vraw_prev = p.voc - p.R_int * ib
        v_on = min(p.V_fixed, p.k_track * vraw_prev)
        v_off = v_on - p.hys
        # actuator power: off below the motors' undervoltage trip or after an overvoltage trip
        pm = Pm[k] if (vm > p.uv_V and motors_tripped is None) else 0.
        stdby = p.standby * min(1., vm / p.uv_V) if p.standby_ramp else (p.standby if vm > p.uv_V else 0.)
        # PDN2 load with its UVLO hysteresis on VBAT_AUX
        if pdn2_on and vp < p.pdn2_uvlo[0]:
            pdn2_on_now = False
        else:
            pdn2_on_now = pdn2_on
        pp = Pp[k] if pdn2_on_now else 0.

        # --- battery branch, linear in the node voltage: ib' = a - b * v
        Lr = p.L_loop / dt
        if diode == 'body':
            drop, Rd = p.id_body, p.id_R
        else:
            drop, Rd = 0., p.id_R
        den = Lr + p.R_int + Rd

        def ibat(v):
            if diode == 'off':
                return 0.
            return max(0., (Lr * ib + p.voc - drop - v) / den)

        def brake(v):
            d = min(1., max(0., (v - v_off) / p.hys)) if v > 12 else 0.
            return d * v * Gd, d

        if state == 'RUN':
            # merged node: vp = vm = v (hot-swap path resistance folded into the shunt current only)
            C = Cm + Cp

            def f(v):
                return C * (v - vc) / dt - ibat(v) + (pm + pp) / max(v, 1.) + brake(v)[0] + v / p.R_bleed + stdby
            v = _solve(f, vc)
            ic_m = Cm * (v - vc) / dt
            vc = v
            vm = vp = v
            ib_new = ibat(v)
            ibr, d = brake(v)
            ish = pm / max(v, 1.) + ibr + v / p.R_bleed + stdby + ic_m
        else:
            # separate nodes
            ipch = 0.
            if state == 'PRECHARGE' and tk - pch_t0 >= p.pch_delay:
                ipch = min(p.pch_I, max(0., (vp - vm) / p.pch_R))

            def fp(v):
                return Cp * (v - vp) / dt - ibat(v) + pp / max(v, 1.) + ipch
            vp_new = _solve(fp, vp)

            def fm(v):
                return Cm * (v - vm) / dt - ipch + pm / max(v, 1.) + brake(v)[0] + v / p.R_bleed + stdby
            vm_new = _solve(fm, vm)
            ib_new = ibat(vp_new)
            vp, vm, vc = vp_new, vm_new, vm_new
            ibr, d = brake(vm)
            ish = 0.
            if state == 'PRECHARGE':
                if vm >= p.pch_ready * vraw_prev:
                    state = 'RUN'; log.append((tk, 'precharge done, hot-swap on'))
                    vc = (Cm * vm + Cp * vp) / (Cm + Cp)     # the two banks share charge through the switch
                elif tk - pch_t0 > 1.906:
                    state = 'DISARMED'; log.append((tk, 'arm window expired'))
        # ideal diode state
        if diode != 'off' and ib_new <= 0. and p.voc - vp < 0:
            diode = 'off'; d_since = tk
        elif diode == 'off' and p.voc - vp > .03:
            diode = 'body'; d_since = tk
        elif diode == 'body' and tk - d_since >= p.id_reenhance:
            diode = 'on'
        ib = ib_new
        # TPS48111 timer and fast trip
        if state == 'RUN':
            if ish > p.I_sc:
                state = 'LATCHED'; log.append((tk, f'short-circuit trip at {ish:.0f} A'))
            elif ish > p.I_oc:
                vt += dt * (p.I_tmr - vt / p.R_tmr) / p.C_tmr
                if vt >= p.V_tmr_oc:
                    state = 'LATCHED'; log.append((tk, 'overload timer trip'))
            else:
                vt = 0. if p.tmr_reset == 'fast' else vt * math.exp(-dt / (p.R_tmr * p.C_tmr))
        else:
            vt = 0. if state in ('OFF', 'DISARMED') else vt
        # undervoltage cutoff: the comparator sees VBAT_PROT through the loop divider; with C_UV_FILT that view is
        # low-pass filtered with time constant uv_tau (a linear divider below the 15 V loop clamp)
        vf = vp if p.uv_tau <= 0 else vf + (vp - vf) * (1 - math.exp(-dt / p.uv_tau))
        if state == 'RUN' and p.uv_cut and vf < p.uv_cut:
            state = 'DISARMED'; log.append((tk, f'undervoltage cutoff, VBAT_PROT {vp:.2f} V, filtered {vf:.2f} V'))
        if motors_tripped is None and vm >= p.trip_V:
            motors_tripped = tk; log.append((tk, f'actuator overvoltage trip at {vm:.2f} V'))
        # losses for the thermal models (per transistor: three in parallel, equal share here)
        out['vm'][k] = vm; out['vp'][k] = vp; out['ib'][k] = ib; out['ish'][k] = ish
        out['ibr'][k] = ibr; out['duty'][k] = d; out['vt'][k] = vt; out['pm_eff'][k] = pm
        out['pqid'][k] = (ib * p.id_body if diode == 'body' else ib ** 2 * p.id_R * 3) / 3
        out['pqhs'][k] = max(ish, 0) ** 2 * (p.hs_R - .2e-3) * 3 / 3
        out['pshunt'][k] = ish ** 2 * .2e-3
        out['pres'][k] = ibr ** 2 * p.R_dump
        out['pchop'][k] = d * (vm * Gd) ** 2 * .0026 + (_sw_loss(vm, d) if 0 < d < 1 else 0.)
        st_code[k] = codes['LATCHED' if state == 'LATCHED' else state]
    out['t'] = t
    out['state'] = st_code
    out['log'] = log
    out['summary'] = summarize(out, p, motors_tripped)
    return out


def _sw_loss(v, d):
    """Q_CHOP switching loss while modulating: 7.8 W nominal held at the 20 A fuse level (pdn CHANGES.md P55,
    brake_edge.py charge estimate) scaled by rail voltage; 11.0 W with the upper gate charge. Upper value used."""
    return 11.0 * (v / 59.5)


def _solve(f, x0):
    """Scalar root by secant from x0 with a bisection fallback on [0, 120]."""
    a, b = x0, x0 + 1e-3
    fa, fb = f(a), f(b)
    for _ in range(30):
        if fb == fa:
            break
        c = b - fb * (b - a) / (fb - fa)
        a, fa = b, fb
        b, fb = c, f(c)
        if abs(fb) < 1e-9 or abs(b - a) < 1e-9:
            return b
    lo, hi = 0., 120.
    for _ in range(80):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if f(m) < 0 else (lo, m)
    return (lo + hi) / 2


def summarize(o, p, tripped):
    t, dt = o['t'], p.dt
    run = o['state'] == 3
    E_brake = float(np.sum(o['pres']) * dt)
    sat = float(np.sum(o['duty'] >= .999) * dt)
    i_rms_brake = float(math.sqrt(np.mean(o['ibr'] ** 2))) if len(t) else 0.
    return dict(
        v_bus_peak=round(float(o['vm'].max()), 3),
        v_bus_min_running=round(float(o['vm'][run].min()), 2) if run.any() else None,
        v_prot_min=round(float(o['vp'].min()), 2),
        actuator_trip_s=None if tripped is None else round(tripped, 4),
        brake_energy_J=round(E_brake, 1),
        brake_peak_A=round(float(o['ibr'].max()), 1),
        brake_full_on_s=round(sat, 4),
        brake_fuse_I2t_A2s=round(float(np.sum(o['ibr'] ** 2) * dt), 1),
        returned_energy_J=round(float(-np.sum(np.minimum(o['pm_eff'], 0)) * dt), 1),
        shunt_peak_A=round(float(o['ish'].max()), 1),
        battery_peak_A=round(float(o['ib'].max()), 1),
        timer_peak_frac=round(float(o['vt'].max() / p.V_tmr_oc), 3),
        latched=bool((o['state'] == 5).any()),
        uv_cutoff=any('undervoltage' in b for _, b in o['log']),
        pdn2_off_s=round(float(np.sum(o['vp'] < p.pdn2_uvlo[0]) * dt), 4),
        battery_min_V=round(float(np.min(p.voc - p.R_int * o['ib'])), 2),
        diode_blocks=int(np.sum(np.diff((o['ib'] > 0).astype(int)) < 0)),
        qid_body_J=round(float(np.sum(o['pqid'][o['pqid'] > 0]) * dt), 2),
        log=[(round(a, 4), b) for a, b in o['log'] if not b.startswith('event')][:12],
    )


if __name__ == '__main__':
    # smoke test: a 30 A regen burst for 0.2 s at 42 V
    tg = np.array([0, .1, .1001, .3, .3001, .5])
    pm = np.array([200, 200, -30 * 42, -30 * 42, 200, 200.])
    r = simulate(tg, pm, corners(42.)['ov'])
    print(r['summary'])
