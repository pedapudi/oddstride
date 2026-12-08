#!/usr/bin/env python3
"""Simulation 6: does PDN2's 12 V rail hold when the battery-side rail (VBAT_PROT) moves the way the Tinfox
scenarios move it?

Model. The closed-loop averaged state space of electronics/pdn2/buck_loop.py (step_model: inductor with DCR, raw
bank of polymer and liquid capacitors, disconnect path, protected ceramic bank, Type III compensator, Pade(1,1)
half-period modulator delay) is copied here with two changes: every component is a parameter (so the same code
runs TI's application circuit for validation), and the line voltage VIN is a second input.

How VIN enters. The LM5146 is a voltage-mode controller with line feed-forward: the PWM ramp amplitude is VIN/15,
so the average switch-node voltage is d x VIN = 15 x V_COMP whatever VIN is [1, s8.3.8 p22; s9.1.3 p32; kFF in
Table 7.5 p9]. With an ideal ramp the averaged output does not see VIN at all. The residual path is the ramp
lagging VIN. Here the ramp amplitude follows VIN through a first-order lag of one switching period (our bound,
not a TI figure; TI does not publish the ramp generator's bandwidth). Linearised about the operating point the
switch-node error is V_SW0 x (VIN - VIN_lag) / VIN, with V_SW0 = 12 V. Ideal feed-forward (lag 0) gives zero.

Validation. TI's application circuit 1 [1, Figure 9-5 p36, Table 9-6 p37]: 48 V to 5 V, 12 A, 300 kHz, 3.3 uH,
5 x 47 uF 6.3 V X7R 1210, RFB1 23.2 k, RC1 7.5 k, CC1 6.8 nF, CC2 150 pF, RC2 150 ohm, CC3 820 pF, measured load
steps in Figures 9-11 (6 to 12 A) and 9-12 (0 to 12 A) [1, p39-40]. The model runs with those values and the
measured step slew; the output capacitance left at 5 V bias is not given by TI and is bracketed (our estimate).
The figures were read by eye from the PDF at 300 dpi (trace centre, +-10 mV).

Run: /home/sunil/git/oddstride/tinfox/solidcraft/.venv/bin/python pdn2_line.py
Needs results/vbat_prot_*.npz from run_bus.py.

[1] Texas Instruments, LM5146 100-V Synchronous Buck DC/DC Controller With Wide Duty Cycle Range, SNVSBV0A,
    June 2021 (revised June 2021). https://www.ti.com/lit/ds/symlink/lm5146.pdf
"""
import csv, json, pathlib, re, sys
from itertools import product

import numpy as np
from scipy.linalg import expm

HERE = pathlib.Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path.insert(0, str(E / 'pdn2'))
import buck_loop as bl                                   # noqa: E402  (ours: electronics/pdn2/buck_loop.py)
from buck_analysis import FSW, FSW_LO_RATIO, FSW_HI_RATIO, L_TYP, L_TOL, L_DCR   # noqa: E402

KFF = 15.                 # VIN / VRAMP [1, Table 7.5 p9]
VOUT = 12.                # PDN2 setpoint: 0.8 V x (1 + 28k / 2k) (electronics/pdn2/parts.csv R_BUCK_FB_T, R_BUCK_FB_B)
REG_RIPPLE_MAX = 12.29    # V, regulation maximum plus raw-rail ripple (ours: pdn2/verify.py lines 274-284; CHANGES.md:164)
RELEASE_V = .516          # V, full 12.5 A release over all corners (ours: buck_loop.load_release via pdn2/verify.py:283)
OV_TRIP = (12.89, 14.01)  # V on the raw rail (ours: pdn2/verify.py lines 147-158, printed "overvoltage trip 12.89 .. 14.01")
RT6243_VIN = (4.5, 17., 20.)   # V: min, recommended max, absolute max of the logic board's 5 V stages
                               # (Richtek DS6243A/B-01, June 2019, p.8; logic/switch_ratings.csv lines 6-7)
LM5146_VCC_ABS = 14.      # V, protected rail feeds VCC through a B5819W (ours: pdn2/buck_analysis.py GATE_BIAS)
PDN2_UVLO_OFF = 25.91     # V (ours: inputs/bus.csv pdn2.uvlo_off, from pdn2 DECISIONS.md P45)
DMAX_400K = .90           # minimum maximum duty at 400 kHz [1, Table 7.5 p9]; at 240 kHz it is at least this


def model(L, dcr, poly_c, poly_esr, liq_c, liq_esr, r_ser, prot_c, prot_esr, comp, fb_top, clock, l_ser=5e-9,
          output='protected', vsw0=VOUT, ff_lag=None):
    """buck_loop.step_model with parameters and a line input. States: iL, v_poly, v_liq, i_ser, v_prot, v_cff,
    v_cp, v_cz, pade, v_ramp_lag. Inputs u = (load current from the protected rail, VIN deviation over VIN)."""
    R, Cz, Cp, Rff, Cff = comp
    tau = 1 / (2 * clock)
    tl = ff_lag if ff_lag is not None else 1 / clock

    def f(x, u):
        iL, vp, vl, iser, vpc, vcff, vcp, vcz, z, lag = x
        il, vin = u                                     # vin: relative line deviation dVIN / VIN
        gp, gl = 1 / poly_esr, (1 / liq_esr if liq_c else 0.)
        vraw = (iL - iser + vp * gp + vl * gl) / (gp + gl)
        vsup = vpc - prot_esr * (il - iser)
        iff = (vraw - vcff) / Rff
        iin = vraw / fb_top + iff
        usw = -KFF * vcp                                # feed-forward: 15 x V_COMP, independent of VIN
        line = vsw0 * (vin - lag) if tl > 0 else 0.     # ramp lagging VIN
        return np.array([(-usw + z - dcr * iL - vraw + line) / L, (vraw - vp) * gp / poly_c,
                         (vraw - vl) * gl / liq_c if liq_c else 0., (vraw - r_ser * iser - vsup) / l_ser,
                         (iser - il) / prot_c, iff / Cff, (iin - (vcp - vcz) / R) / Cp, (vcp - vcz) / (R * Cz),
                         (2 / tau) * (2 * usw - z), (vin - lag) / tl if tl > 0 else 0.]), \
            (vraw if output == 'raw' else vsup)
    n = 10
    A = np.array([f(e, (0., 0.))[0] for e in np.eye(n)]).T
    B = np.array([f(np.zeros(n), u)[0] for u in ((1., 0.), (0., 1.))]).T
    C = np.array([f(e, (0., 0.))[1] for e in np.eye(n)])
    D = np.array([f(np.zeros(n), u)[1] for u in ((1., 0.), (0., 1.))])
    return A, B, C, D


def run(sys_, t, u, dt):
    """Zero-order-hold response on a uniform grid t (step dt) to inputs u (len(t) x 2)."""
    A, B, C, D = sys_
    n = len(A)
    M = expm(np.block([[A, B], [np.zeros((2, n + 2))]]) * dt)
    Phi, Gam = M[:n, :n], M[:n, n:]
    x = np.zeros(n); y = np.empty(len(t))
    for k in range(len(t)):
        y[k] = C @ x + D @ u[k]
        x = Phi @ x + Gam @ u[k]
    return y


# ---------------------------------------------------------------- validation against TI application circuit 1
TI = dict(L=3.3e-6, dcr=.006, clock=300e3, fb_top=23.2e3, comp=(7.5e3, 6.8e-9, 150e-12, 150., 820e-12), n_cout=5)
# Read from Figures 9-11 and 9-12 [1, p39-40] (trace centre; 200 mV/div, 40 us/div; +-10 mV, +-3 us):
TI_MEASURED = {'6 to 12 A': dict(step=6., rise_us=15., dip_mV=125., t_min_us=10., recover_us=45.),
               '0 to 12 A': dict(step=12., rise_us=10., dip_mV=320., t_min_us=10., recover_us=40.)}
# Our estimate: 47 uF 6.3 V X7R 1210 keeps 35-60 % at 5 V DC bias; ESR 2-5 mohm per capacitor. TI does not state
# either; these brackets are what the validation band reflects.
TI_BIAS = (.35, .60)
TI_ESR = (.002, .005)


def ti_step(step, rise_us, bias, esr, dt=.05e-6, t_end=300e-6):
    cout = TI['n_cout'] * 47e-6 * bias
    s = model(TI['L'], TI['dcr'], cout, esr / TI['n_cout'], 0., 1., 1e-4, 1e-9, 1e-4, TI['comp'], TI['fb_top'],
              TI['clock'], l_ser=1e-10, output='raw', vsw0=5.)
    t = np.arange(0, t_end, dt)
    il = step * np.clip(t / (rise_us * 1e-6), 0, 1)
    y = run(s, t, np.c_[il, np.zeros_like(t)], dt)
    k = int(np.argmin(y))
    dip = -y[k]
    rec = t[np.flatnonzero((np.abs(y) > .02) & (t > t[k]))[-1]] if dip > .02 else 0.   # back inside +-20 mV (the scope trace's ripple band)
    return t, y, dict(dip_mV=round(1e3 * dip, 1), t_min_us=round(t[k] * 1e6, 1), recover_us=round(rec * 1e6, 1))


def validate():
    out = {}
    curves = {}
    for name, m in TI_MEASURED.items():
        rows = []
        for bias, esr in product(TI_BIAS, TI_ESR):
            t, y, r = ti_step(m['step'], m['rise_us'], bias, esr)
            r.update(bias=bias, esr_ohm=esr); rows.append(r)
            curves[(name, bias, esr)] = (t, y)
        lo, hi = min(r['dip_mV'] for r in rows), max(r['dip_mV'] for r in rows)
        out[name] = dict(measured=m, model=rows, model_dip_mV=(lo, hi),
                         error_pct=(round(100 * (lo / m['dip_mV'] - 1), 1), round(100 * (hi / m['dip_mV'] - 1), 1)),
                         closed_form_mV=round(1e3 * m['step'] / (2 * np.pi * 40e3 * TI['n_cout'] * 47e-6 * np.mean(TI_BIAS)), 0))
    return out, curves


# ---------------------------------------------------------------- PDN2 design
def pdn2_parts():
    """Component values from electronics/pdn2/parts.csv, parsed as pdn2/verify.py does (lines 21-25)."""
    P = {r['ref']: r for r in csv.DictReader(open(E / 'pdn2' / 'parts.csv'))}

    def val(ref):
        s = P[ref]['value'].replace('ohm', '').replace(',', '')
        m = re.match(r'([\d.]+)\s*(p|n|u|m|k|M)?', s)
        return float(m[1]) * {'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'm': 1e-3, 'k': 1e3, 'M': 1e6, None: 1}[m[2]]
    return val


def pdn2_corners():
    val = pdn2_parts()
    comp, _ = bl.compensation(val, val)
    for L, clock, p, ep, liquid, o, eo, rs in product(
            (L_TYP * (1 - L_TOL), L_TYP * (1 + L_TOL)), (FSW * FSW_LO_RATIO, FSW * FSW_HI_RATIO), bl.CAP_TOL, bl.POLY_ESR,
            ((.8 * bl.LIQUID, .047), (1.2 * bl.LIQUID, .047), (.8 * bl.LIQUID, 5 * .047), (0., 0.)), bl.PROT_TOL,
            bl.PROT_ESR, bl.DISCONNECT_R):
        yield dict(L=L, clock=clock, poly=p * bl.POLY, poly_esr=max(ep, 1e-4) / bl.POLY_COUNT, liq_c=liquid[0],
                   liq_esr=liquid[1] or 1e-4, r_ser=rs, prot_c=o * bl.PROTECTED, prot_esr=max(eo, 1e-4) / bl.PROTECTED_COUNT,
                   comp=comp)


def pdn2_sys(c, output, ff_lag=None):
    return model(c['L'], L_DCR, c['poly'], c['poly_esr'], c['liq_c'], c['liq_esr'], c['r_ser'], c['prot_c'], c['prot_esr'],
                 c['comp'], bl.FB_TOP, c['clock'], output=output, ff_lag=ff_lag)


def identity_check():
    """Our copy with the line input off must give buck_loop.load_step's worst 1 A excursion (same code path)."""
    val = pdn2_parts()
    ref = bl.load_step(val, val, 1.)
    worst = 0.
    dt = .5e-6
    t = np.arange(0, 1e-3, dt)
    for c in pdn2_corners():
        y = run(pdn2_sys(c, 'protected', ff_lag=0.), t, np.c_[np.ones_like(t), np.zeros_like(t)], dt)
        worst = min(worst, y.min())
    return dict(buck_loop_V_per_A=round(ref, 5), this_model_V_per_A=round(worst, 5))


def windows(t, v, n=3, span=1e-3):
    """The n steepest moments of a trace, at least `span` apart: each gives a window from 0.1 ms before to 0.9 ms
    after. The line-to-output path is high-pass (only VIN minus the lagging ramp drives it, and the loop integrator
    removes any constant offset), so its response to a 100 us bus-model segment has settled well within 1 ms
    (checked: the synthetic step settles inside the window) and earlier slopes do not add to a window's peak."""
    slew = np.abs(np.diff(v) / np.diff(t))
    picked = []
    for k in np.argsort(slew)[::-1]:
        if all(abs(t[k] - t[j]) > span for j in picked):
            picked.append(k)
        if len(picked) == n:
            break
    return [(t[k] - 1e-4, t[k] + 9e-4) for k in picked]


def line_case(t, vin, wins=None, dt=.5e-6):
    """Worst raw-rail and protected-rail excursions over the corners for a VIN waveform, inside each window."""
    res = dict(raw_rise_mV=0., raw_fall_mV=0., prot_rise_mV=0., prot_fall_mV=0.)
    wins = wins or [(t[0], t[-1])]
    systems = [(pdn2_sys(c, 'raw'), pdn2_sys(c, 'protected')) for c in pdn2_corners()]
    for a, b in wins:
        tt = np.arange(max(a, t[0]), min(b, t[-1]), dt)
        v = np.interp(tt, t, vin)
        rel = (v - v[0]) / v                            # dVIN / VIN about the window's starting point
        u = np.c_[np.zeros_like(tt), rel]
        for sraw, sprot in systems:
            for key, s_ in (('raw', sraw), ('prot', sprot)):
                y = run(s_, tt, u, dt)
                res[f'{key}_rise_mV'] = max(res[f'{key}_rise_mV'], 1e3 * float(y.max()))
                res[f'{key}_fall_mV'] = max(res[f'{key}_fall_mV'], -1e3 * float(y.min()))
    return {k: round(v_, 3) for k, v_ in res.items()}


def main():
    import matplotlib; matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    out = {}
    val_res, curves = validate()
    out['validation_ti_circuit1'] = val_res
    out['identity_check'] = identity_check()
    print('validation', json.dumps(val_res, indent=1)); print('identity', out['identity_check'])

    fig, axs = plt.subplots(1, 2, figsize=(10, 3.6))
    for ax, (name, m) in zip(axs, TI_MEASURED.items()):
        for (n_, bias, esr), (t, y) in curves.items():
            if n_ != name: continue
            ax.plot(t * 1e6, y * 1e3, lw=1, label=f'model, {bias:.0%} C left, ESR {esr * 1e3:.0f} mohm')
        ax.errorbar([m['t_min_us']], [-m['dip_mV']], yerr=10, xerr=3, fmt='ko', label='TI measured (read from figure)')
        ax.axhline(0, color='0.7', lw=.5)
        ax.set_title(f'{name} step, VIN 48 V'); ax.set_xlabel('time from start of step (us)'); ax.set_ylabel('VOUT deviation (mV)')
        ax.set_xlim(0, 150)
    axs[0].legend(fontsize=6)
    fig.tight_layout(); fig.savefig(HERE / 'figures' / 'pdn2_buck_validation.png', dpi=130); plt.close(fig)

    traces = {}
    for tag in ('fastest', 'highest'):
        z = np.load(HERE / 'results' / f'vbat_prot_{tag}.npz', allow_pickle=True)
        t, v = z['t'], z['vp']
        slew = np.diff(v) / np.diff(t)
        traces[tag] = (t, v)
        r = line_case(t, v, windows(t, v))
        r.update(source=' '.join(map(str, z['key'])), vin_min=round(float(v.min()), 2), vin_max=round(float(v.max()), 2),
                 max_slew_V_per_ms=round(float(np.abs(slew).max()) / 1e3, 1))
        out[f'trace_{tag}'] = r
        print(tag, r)
    # the crouch-jump sag at both current ends (the pack falls furthest there), worst gain by lowest VBAT_PROT
    import run_bus
    from tinfox_scenarios import GAINS
    for end in ('HOT-36', 'COOL-36'):
        o = min((run_bus.bus_case('crouch_jump', g, end) for g in GAINS), key=lambda o: float(o['vp'].min()))
        t, v = o['t'], o['vp']
        traces[f'crouch_jump {end}'] = (t, v)
        r = line_case(t, v, windows(t, v))
        r.update(source=f'crouch_jump {end}', vin_min=round(float(v.min()), 2), vin_max=round(float(v.max()), 2),
                 max_slew_V_per_ms=round(float(np.abs(np.diff(v) / np.diff(t)).max()) / 1e3, 1))
        out[f'trace_crouch_jump_{end}'] = r
        print(end, r)
    # synthetic: the largest swing in either trace applied as an ideal step from the trace's lowest voltage
    swing = max(float(v.max() - v.min()) for _, v in traces.values())
    vlow = min(float(v.min()) for _, v in traces.values())
    ts = np.array([0., 1e-5, 1e-5 + 1e-9, 2e-3]); vs = np.array([vlow, vlow, vlow + swing, vlow + swing])
    r = line_case(ts, vs); r.update(step_V=round(swing, 2), from_V=round(vlow, 2))
    out['synthetic_step'] = r
    print('synthetic step', r)
    # ideal feed-forward (no ramp lag): zero by construction; report the bound with the lag instead
    worst_rise = max(out[k]['raw_rise_mV'] for k in out if k.startswith(('trace_', 'synthetic')))
    worst_prot = max(out[k]['prot_rise_mV'] for k in out if k.startswith(('trace_', 'synthetic')))
    out['verdict'] = dict(
        raw_rail_peak_line_only_V=round(REG_RIPPLE_MAX + worst_rise / 1e3, 3),
        raw_rail_peak_line_plus_full_release_V=round(REG_RIPPLE_MAX + RELEASE_V + worst_rise / 1e3, 3),
        ov_trip_min_V=OV_TRIP[0], protected_rail_peak_V=round(REG_RIPPLE_MAX + worst_prot / 1e3, 3),
        rt6243_recommended_max_V=RT6243_VIN[1], lm5146_vcc_abs_V=LM5146_VCC_ABS,
        lowest_vin_for_regulation_V=round((VOUT + 12.5 * (L_DCR + .0066)) / DMAX_400K, 2), pdn2_uvlo_off_V=PDN2_UVLO_OFF)
    bus = json.loads((HERE / 'results' / 'bus_scenarios.json').read_text())
    out['pdn2_uvlo'] = {f'{n} {e}': dict(v_prot_min=w['v_prot_min'], pdn2_off_s=w['pdn2_off_s'])
                        for n, v in bus.items() if n != 'estop_back_emf' for e, w in v.items()
                        if w['v_prot_min'] < PDN2_UVLO_OFF + 2}
    print('verdict', out['verdict']); print('uvlo near/below', out['pdn2_uvlo'])

    fig, axs = plt.subplots(len(traces), 1, figsize=(8, 2.2 * len(traces)), sharex=False)
    for ax, (tag, (t, v)) in zip(axs, traces.items()):
        ax.plot(t * 1e3, v, lw=1)
        ax.set_ylabel('VBAT_PROT (V)'); ax.set_title(tag if tag.startswith('crouch') else f'{tag}: {out["trace_" + tag]["source"]}', fontsize=9)
        ax.axhline(PDN2_UVLO_OFF, color='r', ls='--', lw=.8, label='PDN2 UVLO off 25.91 V')
        ax.legend(fontsize=7)
    axs[-1].set_xlabel('time (ms)')
    fig.tight_layout(); fig.savefig(HERE / 'figures' / 'pdn2_vbat_prot_inputs.png', dpi=130); plt.close(fig)
    (HERE / 'results' / 'pdn2_line.json').write_text(json.dumps(out, indent=1, default=str) + '\n')


if __name__ == '__main__':
    main()
