#!/usr/bin/env python3
"""Rev B precharge timing: the TPS2490's power limit at its datasheet corners, with TI's model and a closed form.

Purpose. Sim 7 (../sim7_precharge.py, REPORT.md section 13) found that with PROG on VREF the TPS2490 limits power
whenever more than about 40 V lies across Q_PCH (SLVS503F eq. 2: PLIM = 10 VPROG ILIM). The only published accuracy of
that limit is VCL "with power limiting trip" 17 / 25 / 33 mV (SLVS503F 6.5), i.e. -32 % / +32 %. At -32 % the slowest
58.8 V ramp (5.32 mF, 0.48 A standby) takes about 1.32 s, past rev A's 0.86 s shortest arm window and 1.10 s shortest
fault time. Rev B keeps R_PCH_SENSE_TOP at 47 ohm and lengthens both: R_CW_DIS 150k -> 300k (window 1.58-3.68 s with (R_CW_DIS || R_CW_T) x C_WIN)
and C_PCH_TIMER 22 uF -> 2 x 22 uF (fault time 2.19 s or more). This script checks both corners.

Method. The board's PRECHARGE stage is built from pdn/netlist.csv by ../sim7_precharge.py (TI's TPS2490 model as
tps2490_pwl.lib, Infineon's IPB017N10N5LF level-3 model with its thermal network, Q_PCH case at 90 C). TI's model is
typical-only. A corner is put into it by two substitutions that leave the control law intact:
  - R_PCH_CS is scaled so that the model's 50 mV current limit gives the corner's current limit
    (45 or 55 mV, SENSE bias, shunt, copper and divider tolerances as soft_power.sense_corner);
  - R_PCH_PROG is fed from k x VREF in place of VREF (a controlled source; R_PCH_PROG stays, because an ideal source
    straight on PROG removes the model's limit), so that the corner's power limit appears through the same scaled
    shunt: VPROG_set = gain x VPROG x (50 mV / corner current-limit threshold), k = VPROG_set / 4.0 V.
  - C_PCH_TIMER and C_PCH_TIMER_2 take their effective value at the corner, scaled further by 25 uA / corner timer
    current and the trip voltage over 4.0 V, so the model's typical timer reproduces the corner's fault time.
Independent bound: soft_power.ramp_limited, the same law integrated by Euler with the corner values directly.

Run (from this directory): python precharge.py     Writes results/precharge.json.
"""
import json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import sim7_precharge as s7  # noqa: E402  (the board stage, models, measurement)
import soft_power as sp       # noqa: E402  (imported by sim7 from pdn/)

S = s7.STAGE; VAL = s7.VAL
CS, TOP, BOT, PROG = VAL['R_PCH_CS'], VAL['R_PCH_SENSE_TOP'], VAL['R_PCH_SENSE'], VAL['R_PCH_PROG']
CT = VAL['C_PCH_TIMER'] + VAL.get('C_PCH_TIMER_2', 0.0)
READY_BELOW = sp.READY_BELOW_PACK_V
s7.ready_fraction = lambda pack: (pack - READY_BELOW) / pack   # rev B ready sense (revb.py ready)


def window():
    """Arm window from the parts (pdn/sim.py winT and verify.py TWMAX: 4.75/5.35 V rail, capacitor -30/+20 %)."""
    p = {r: s7._val(s7.PARTS[r]['value']) for r in ('R_CW_DIS', 'R_CW_T', 'C_WIN')}
    def wt(kr, kc, v5, ib, vth):
        r = p['R_CW_DIS'] * kr; rt = p['R_CW_T']; rp = r * rt / (r + rt); vf = v5 * r / (r + rt) + ib * rp
        return rp * p['C_WIN'] * kc * math.log((v5 + ib * rt - vf) / (vth - vf))
    return wt(.99, .7, 4.75, 0, 2.5 * 1.0055 + .009), wt(1.01, 1.2, 5.35, 50e-9, 2.5 * .9945 - .009)


def model_corner(name):
    c = sp.sense_corner(name, CS, TOP, BOT, PROG)
    k = c['top'] / (c['top'] + c['bot']); k0 = TOP / (TOP + BOT)
    rpar = c['top'] * c['bot'] / (c['top'] + c['bot'])
    vcl_eff = c['vcl'] - c['ib'] * rpar + sp.SENSE_BIAS_NOMINAL_A * TOP * BOT / (TOP + BOT)  # model carries typ bias
    cs_scale = (0.050 / vcl_eff) * (c['rcs'] * k) / (CS * k0)
    vprog_set = c['pl'] * c['vprog'] * 0.050 / vcl_eff
    if name == 'slow':   # fastest timer: smallest capacitor, largest current, lowest trip
        t_scale = sp.TIMER_CAP_RATIO[0] * 25e-6 / sp.TIMER_CURRENT_A[1] * 4.0 / sp.TIMER_TRIP_V[0]
    else:
        t_scale = sp.TIMER_CAP_RATIO[1] * 25e-6 / sp.TIMER_CURRENT_A[0] * 4.0 / sp.TIMER_TRIP_V[1]
    return c, cs_scale, vprog_set, t_scale


_stage = s7.board_stage
def stage_at(timer_ratio=1.0, cs_scale=1.0, top=None, vprog=None):
    lines = []
    prog = s7.pins('U_PCH_LIMIT')['PROG']
    for ln in _stage(timer_ratio, cs_scale, top):
        ref = ln.split()[0]
        if ref == 'C_PCH_TIMER_2':
            a, b, v = ln.split()[1:4]; ln = f'{ref} {a} {b} {float(v) * timer_ratio:.6g}'
        if ref == 'R_PCH_PROG' and vprog is not None:
            # keep the 47k from a VREF-referenced source: the model's PROG needs its source resistance (an ideal
            # source on PROG removes the limit altogether); VPROG = k x VREF less the same IPROG drop as the board
            a, b, v = ln.split()[1:4]
            vref = a if b == prog else b
            ln = f'EPROG_SET prog_src 0 {vref} 0 {vprog / 4.0:.6g}\n{ref} prog_src {prog} {v}'
        lines.append(ln)
    return lines


def run(name, pack, cap, load, short=False, t_stop=None, win_off=None):
    c, cs_scale, vprog_set, t_scale = model_corner(name)
    s7.board_stage = lambda timer_ratio=1.0, cs=1.0, top=None: stage_at(t_scale, cs_scale, None, vprog_set)
    try:
        r = s7.board_run(pack, cap, load, 1.0, t_stop=t_stop, short=short, win_off=win_off)
    finally:
        s7.board_stage = _stage
    return r, c


def main():
    w = window(); cmax = s7.rail_caps()['with motors, maximum']
    f_lo, f_hi = sp.fault_timer_s(CT)
    out = dict(window_s=w, fault_timer_s=[f_lo, f_hi], timer_F=CT, ready_below_pack_V=READY_BELOW, ramps=[], shorts=[])
    print(f'window {w[0]:.3f}-{w[1]:.3f} s; fault timer {f_lo:.2f}-{f_hi:.2f} s; arm allowance {s7.ARM_LIMIT_S} s')
    for name in ('slow', 'typ', 'fast'):
        c = sp.sense_corner(name, CS, TOP, BOT, PROG)
        cf = sp.ramp_limited(58.8, cmax, 0.48, c, READY_BELOW)
        stop = 1.001e-3 + cf * 1.1 + 0.05
        r, _ = run(name, 58.8, cmax, 0.48, t_stop=stop)
        m = s7.measure(r, 58.8)
        t_model = m['t_ready'] + (sp.START_DELAY_S if name == 'slow' else 0.0)   # model gate delay is 0.1 ms
        row = dict(corner=name, pack=58.8, cap=cmax, load=0.48, ready_model_s=t_model, ready_closed_form_s=cf,
                   i_initial=m['i_initial'], p_max=m['p_max'], energy_q=m['energy_q'], tj_max=m['tj_max'],
                   timer_at_ready=m['timer_at_ready'], latched=m['latched'],
                   margin_window=w[0] / t_model, margin_timer=f_lo / t_model if name == 'slow' else None)
        out['ramps'].append(row)
        print(f'{name:4s} 58.8 V, 5.32 mF, 0.48 A: ready {t_model:.3f} s (closed form {cf:.3f}); I0 {m["i_initial"]:.3f} A; '
              f'P {m["p_max"]:.1f} W; Tj {m["tj_max"]:.1f} C; timer at ready {m["timer_at_ready"]:.2f} V of 4.0'
              + (f'; LATCHED at {m["latched"]:.3f} s' if m['latched'] else ''))
    # shorted rail: fast corner, ended by the window's latest end (the timer at its slowest outlasts it)
    for name, pack, stop in (('fast', 58.8, w[1]), ('slow', 48.0, 0.3), ('typ', 48.0, 0.3)):
        r, c = run(name, pack, 0, 0, short=True, t_stop=1.001e-3 + stop)
        t, i, d = r['time'], r['i'], r['v(pch_drain)']
        pq = [max(0.0, (a - b) * x) for a, b, x in zip(d, r['v(rail)'], i)]
        mid = [k for k, x in enumerate(t) if x > 0.05 and x < stop - 0.01]
        i_reg = sorted(i[k] for k in mid)[len(mid) // 2]
        p_reg = sorted(pq[k] for k in mid)[len(mid) // 2]
        e = float(sum(0.5 * (pq[k] + pq[k - 1]) * (t[k] - t[k - 1]) for k in range(1, len(t))))
        row = dict(corner=name, pack=pack, duration=stop, i_reg=i_reg, p_reg=p_reg, energy_q=e,
                   tj_max=float(max(r['v(tj)'])), closed_form_i=sp.short_current(c, pack),
                   soa_margin_hot_dc=s7.soa_dc(pack - i_reg * CS) / i_reg)
        out['shorts'].append(row)
        print(f'short {name:4s} {pack} V for {stop:.2f} s: {i_reg:.3f} A (closed form {row["closed_form_i"]:.3f}), '
              f'{p_reg:.1f} W, {e:.0f} J, Tj {row["tj_max"]:.1f} C, hot DC SOA margin {row["soa_margin_hot_dc"]:.2f}x')
    (HERE / 'results' / 'precharge.json').write_text(json.dumps(out, indent=1, default=float) + '\n')


if __name__ == '__main__':
    main()
