#!/usr/bin/env python3
"""Sim 7: the motor core's precharge with TI's TPS2490 model and Infineon's IPB017N10N5LF model.

Purpose. The precharge (decisions P39 and P47) charges the motor rail VBUS_MOTOR from VBAT_PROT through the 1 ohm
pulse shunt R_PCH_CS and the linear transistor Q_PCH, regulated by U_PCH_LIMIT, a TPS2490. Until this run it was
checked only by our own constant-current model (pdn/sim.py, pdn/soft_power.py). This script checks it against the
makers' models and the TPS2490 datasheet.

Circuit. Built from electronics/pdn/netlist.csv and parts.csv: every part of subsystem PRECHARGE plus R_PCH_CS,
connected by the board's nets. Outside the stage: VBAT_PROT is an ideal pack source (the precharge draws about 1 A),
WIN (TPS2490 EN) steps to 5 V through R_WIN_PU, VBUS_MOTOR carries the rail capacitance and the standby load, or a
short. PWR_GND is node 0, because TI's model refers internal sources to node 0. Q_PCH is Infineon's level-3 model with
its thermal network: Tcase is held at 90 C and Zthtype=1 gives the datasheet's maximum RthJC (0.4 K/W).

Method.
  validate   TI's model at the TPS2490 datasheet's test conditions (SLVS503F sections 6.5 and 6.6), its start-up
             time against the datasheet's own design example (equation 18), and Infineon's model against the
             IPB017N10N5LF datasheet (Table 4, Diagram 4).
  scenarios  The board circuit at packs of 30, 42 and 58.8 V, standby loads of 0 and 0.48 A, rail capacitances of
             0.336 mF (core alone), 1.084 mF (core and both breakouts) and 5.32 mF (with the motor allowance), and a
             shorted rail. TI's model is typical-only, so tolerance corners come from the closed form below, which
             the typical runs check.
Independent bound. A closed form of the TPS2490's control law from the datasheet: the sense voltage is limited to the
smaller of 50 mV and VPROG / (2 VDS) (equations 1 and 2: PLIM = 10 VPROG ILIM), so with PROG tied to VREF the part
is in power limit whenever VDS exceeds 40 V; the rail then charges at dV/dt = (I - I_load) / C. The fault timer is
C * 4 V / 25 uA. Each figure is also compared with our constant-current model (pdn/soft_power.py, pdn/sim.py lines
183-197).

Inputs: inputs/sim7-inputs.csv. Results: results/sim7-validation.json, results/sim7-precharge.json,
plots/sim7-validation.png, plots/sim7-precharge.png.
Run: python sim7_precharge.py [validate | scenarios]   (both by default)
"""
import csv
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

import spice
from refs import cite

HERE = Path(__file__).resolve().parent
PDN = HERE.parent.parent / 'pdn'
sys.path.insert(0, str(PDN))
import soft_power  # noqa: E402  (ours: the predictions being checked)
from soft_power_round2 import START_DELAY_S, ARM_LIMIT_S  # noqa: E402

TI = spice.lib('tps2490_pwl.lib')
IFX = spice.lib('OptiMOS5_LinearFET_1st_gen_100V.lib')
TPS_PINS = ('VREF', 'EN', 'PG', 'GATE', 'PROG', 'TIMER', 'VCC', 'SENSE', 'OUT', 'GND')  # TI's subcircuit order

# ---------------------------------------------------------------- datasheet values
# TPS2490 SLVS503F section 6.5 (min, typ, max)
DS = {
    'VSENSE current limit (mV), VPROG 4 V, VSENSE = VOUT': (45, 50, 55),
    'VCL power limit (mV), VPROG 2.4 V, VOUT 0 V, VCC 48 V': (17, 25, 33),
    'VCL power limit (mV), VPROG 0.9 V, VOUT 30 V, VCC 48 V': (17, 25, 33),
    'TIMER charge (uA), VTIMER 0 V': (15, 25, 34),
    'TIMER discharge (uA), VTIMER 5 V': (1.5, 2.5, 3.7),
    'TIMER upper threshold (V)': (3.9, 4.0, 4.1),
    'GATE source (uA), V(GATE-OUT) 7 V': (15, 22, 35),
    'GATE output V(GATE-OUT) (V)': (12, None, 16),
    'VREF (V)': (3.9, 4.0, 4.1),
    'EN rising threshold (V)': (1.32, 1.35, 1.38),
    'tD_ON EN to GATE (us), section 6.6': (None, 25, 40),
}
IPROG_MAX = 5e-6          # PROG bias, sourcing or sinking, section 6.5
ISENSE = (7.5e-6, 20e-6)  # SENSE bias typ, max, section 6.5
# IPB017N10N5LF Rev. 2.3 Table 4 and 3
IFX_DS = {'RDS(on) (mohm), VGS 10 V, ID 100 A': (None, 1.5, 1.7), 'VGS(th) (V), VDS = VGS, ID 270 uA': (2.5, 3.3, 4.1),
          'gfs (S), ID 100 A': (32, 63, None), 'RthJC max (K/W)': (None, 0.4, None)}
# Diagram 4, single pulse, read from the PDF rendered at 220 dpi (curve pixels against the grid; +-5 %)
ZTH_DS = [(1e-4, .030), (3e-4, .054), (1e-3, .103), (3e-3, .150), (1e-2, .198), (3e-2, .282), (1e-1, .379),
          (3e-1, .395), (1.0, .400), (10.0, .400)]
# Diagram 3, DC line at Tc 25 C, lower edge of the drawn line (same rendering). The 10 ms line read the same way gives
# 11.1-11.6 A at 56 V against the 10.2 A of the datasheet's Table 1, so the figure may read up to 10 % high.
SOA_DC = [(10, 30.1), (20, 15.1), (30, 9.75), (40, 6.14), (42, 5.77), (50, 4.38), (56, 3.58), (58.8, 3.37),
          (60, 3.20), (70, 2.49), (80, 2.04)]
TJ_MAX, CASE_C = 150.0, 90.0   # IPB017 Tj max (Table 2); case before a start (ours, P47)
PAC_P25, PAC_ZERO_C = 5.0, 275.0  # PAC05 rated power at 25 C, linear derating to zero at 275 C (PAC datasheet p.1, 6)
PAC_PULSE_I2T = 16.0  # A^2 s at 1 ohm, 25 C, from the AC05 pulse curve (ours, layout/pdn/report-4.md)

PACKS = (30.0, 42.0, 58.8)
LOADS = (0.0, 0.48)
WINDOW = (0.86, 1.90)      # arm window, s (P47; pdn/sim.py winT)
TIMER_RATIO = soft_power.TIMER_CAP_RATIO   # C_PCH_TIMER effective / nominal: (0.436, 1.155), ours
PL_TOL = (17 / 25, 33 / 25)  # power-limit threshold tolerance, datasheet's VCL band scaled to VPROG 4 V (extrapolated)


# ---------------------------------------------------------------- board parts and nets
def _val(s):
    m = re.match(r'([\d.]+)\s*(p|n|u|m|k|M)?', s.replace('ohm', ''))
    return float(m[1]) * {'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'm': 1e-3, 'k': 1e3, 'M': 1e6, None: 1}[m[2]]


PARTS = {p['ref']: p for p in csv.DictReader(open(PDN / 'parts.csv'))}
NETS = {}
for row in csv.DictReader(open(PDN / 'netlist.csv')):
    NETS.setdefault(row['ref'], []).append(row)
STAGE = sorted(r for r, p in PARTS.items() if p['subsystem'] == 'PRECHARGE')
assert 'R_PCH_CS' in STAGE, 'R_PCH_CS is expected in subsystem PRECHARGE'
VAL = {r: _val(PARTS[r]['value']) for r in STAGE if r[0] in 'RC'}
OUTSIDE = {'VBAT_PROT': 'vbat', 'VBUS_MOTOR': 'rail', 'WIN': 'win', 'PWR_GND': '0'}


def node(net):
    return OUTSIDE.get(net, net.lower() if net else None)


def pins(ref):
    """{pin name or pad: node} for one part; parallel pads of one pin must share a net."""
    out = {}
    for row in NETS[ref]:
        key = row['pin_name'] or row['pad']
        n = node(row['net']) or f'{ref.lower()}_{key.lower()}_nc'
        assert out.get(key, n) == n, f'{ref} {key} on two nets'
        out[key] = n
    return out


def board_stage(timer_ratio=1.0, cs_scale=1.0, top=None):
    """The precharge stage's SPICE lines from the netlist. timer_ratio scales C_PCH_TIMER to an effective value."""
    lines = []
    for ref in STAGE:
        p = pins(ref)
        if ref == 'U_PCH_LIMIT':
            assert PARTS[ref]['mpn'] == 'TPS2490DGSR'
            assert p['GND'] == '0'
            lines.append(f'XU_PCH_LIMIT ' + ' '.join(p[k] for k in TPS_PINS) + ' TPS2490')
            lines.append(f'RPG_NC {p["PG"]} 0 10meg')  # PG is open on the board
        elif ref == 'Q_PCH':
            assert PARTS[ref]['mpn'].startswith('IPB017N10N5LF')
            lines.append(f'XQ_PCH {p["D"]} {p["G"]} {p["S"]} tj tcase IPB017N10N5LF Zthtype=1')
        elif ref == 'D_PCH_OUT':
            assert PARTS[ref]['mpn'] == 'BAT46W'
            lines.append(f'DD_PCH_OUT {p["A"]} {p["K"]} BAT46W')  # TI ships a BAT46W model in tps2490.lib
        elif ref[0] in 'RC':
            a, b = p['1'], p['2']
            v = VAL[ref]
            if ref == 'C_PCH_TIMER':
                v *= timer_ratio
            if ref == 'R_PCH_CS':
                v *= cs_scale
            if ref == 'R_PCH_SENSE_TOP' and top:
                v = top
            lines.append(f'{ref} {a} {b} {v:.6g}')
        else:
            raise ValueError(f'no model for {ref}')
    return lines


R_CS, R_TOP, R_BOT = VAL['R_PCH_CS'], VAL['R_PCH_SENSE_TOP'], VAL['R_PCH_SENSE']


def ready_fraction(pack):
    """Ready comparator threshold as a fraction of the pack, latest edge (pdn/sim.py lines 163-164 and 194)."""
    v = lambda r: _val(PARTS[r]['value'])
    t1, b1 = v('R_VB_T'), v('R_VB_B')
    t2, b2 = v('R_VP_T1') + v('R_VP_T2'), v('R_VP_B')
    ratio = (b2 / (t2 + b2)) / (b1 / (t1 + b1))
    return ratio * 1.006 + .009 / (pack * b2 / (t2 + b2))


def rail_caps():
    import distributed_ripple as d88
    core = sum(d88.CORE_CAN) + d88.BRAKE_COUNT * d88.CAN_C
    return {'core alone': core, 'core and both breakouts': d88.BOARD_NOMINAL,
            'with motors, maximum': d88.ALLOWANCE_MOTORS + d88.BOARD_MAX}


# ---------------------------------------------------------------- closed form
def corner(name, top=None):
    """Sense-network and controller values at a tolerance corner: typ, slow (least current) or fast (most)."""
    top = top or R_TOP
    if name == 'typ':
        return dict(vcl=.050, ib=ISENSE[0], vprog=4.0, pl=1.0, rcs=R_CS, top=top, bot=R_BOT, delay=None)
    if name == 'slow':  # the tolerances of soft_power.regulated_current, plus VPROG and the power limit
        return dict(vcl=.045, ib=ISENSE[1], vprog=3.9 - R_PROG * IPROG_MAX, pl=PL_TOL[0],
                    rcs=R_CS * (1 + soft_power.SHUNT_TOL) + soft_power.COPPER_UNSHARED_OHM,
                    top=top * (1 + soft_power.DIV_TOP_TOL), bot=R_BOT * (1 - soft_power.DIV_BOTTOM_TOL),
                    delay=START_DELAY_S)
    if name == 'fast':
        return dict(vcl=.055, ib=0.0, vprog=4.1 + R_PROG * IPROG_MAX, pl=PL_TOL[1],
                    rcs=R_CS * (1 - soft_power.SHUNT_TOL), top=top * (1 - soft_power.DIV_TOP_TOL),
                    bot=R_BOT * (1 + soft_power.DIV_BOTTOM_TOL), delay=0.0)
    raise ValueError(name)


R_PROG = VAL['R_PCH_PROG']


def limit_current(c, vds):
    """Drain current the TPS2490 allows at a given VDS (datasheet equations 1 and 2, divided sense)."""
    k = c['top'] / (c['top'] + c['bot'])
    rpar = c['top'] * c['bot'] / (c['top'] + c['bot'])
    vs = min(c['vcl'], c['pl'] * c['vprog'] / (2 * max(vds, 1e-3)))
    return max(0.0, (vs - c['ib'] * rpar) / (c['rcs'] * k))


def closed_ramp(pack, cap, load, c, tmax=5.0, dt=2e-5):
    """Euler integration of the closed form; load rises with the rail up to 12 V as in pdn/sim.py line 190."""
    ready = ready_fraction(pack) * pack
    v, t, e_q, e_r, imax = 0.0, 0.0, 0.0, 0.0, 0.0
    ts, vs, iss = [0.0], [0.0], [0.0]
    while v < ready and t < tmax:
        i = min(limit_current(c, pack - v), (pack - v) / c['rcs'])
        il = load * min(1.0, v / 12)
        e_q += dt * i * (pack - v - i * c['rcs']); e_r += dt * i * i * c['rcs']
        v += dt * (i - il) / cap; t += dt; imax = max(imax, i)
        if len(ts) < 2 or t - ts[-1] > 2e-3:
            ts.append(t); vs.append(v); iss.append(i)
    return dict(t=t + (c['delay'] or 0.0), done=v >= ready, energy_q=e_q, energy_r=e_r, imax=imax,
                trace=(np.array(ts), np.array(vs), np.array(iss)))


def ours_ramp(pack, cap, load, current, delay):
    """Our model as pdn/sim.py pcharge(): constant current, compliance at the shunt, same load and threshold."""
    ready = ready_fraction(pack) * pack
    rp = R_CS * 1.017 + .01
    v, t, dt = 0.0, 0.0, 2e-5
    while v < ready and t < 5:
        v += dt * (min(current, (pack - v) / rp) - load * min(1, v / 12)) / cap; t += dt
    return t + delay


def soa_dc(vds, case_c=CASE_C):
    """Hot DC SOA current (A) at vds: Diagram 3 DC line, derated linearly to Tj max (as soft_power.py does)."""
    x = [math.log(v) for v, _ in SOA_DC]; y = [math.log(i) for _, i in SOA_DC]
    return math.exp(np.interp(math.log(vds), x, y)) * (TJ_MAX - case_c) / (TJ_MAX - 25)


def zth(t):
    x = [math.log(a) for a, _ in ZTH_DS]; y = [math.log(b) for _, b in ZTH_DS]
    return math.exp(np.interp(math.log(max(t, ZTH_DS[0][0])), x, y))


def tj_superposed(t, p, n=400):
    """Junction rise from a power trace by superposing Diagram 4's single-pulse curve (onsemi AN569 method)."""
    tg = np.linspace(t[0], t[-1], n + 1)
    pg = np.interp(0.5 * (tg[1:] + tg[:-1]), t, p)
    steps = np.diff(np.concatenate([[0.0], pg]))
    rise = [sum(s * zth(tk - tg[j]) for j, s in enumerate(steps[:k + 1]) if tk > tg[j]) for k, tk in enumerate(tg[1:])]
    return float(max(rise))


# ---------------------------------------------------------------- SPICE helpers
def xtps(**pins_):
    return 'XU ' + ' '.join(pins_[k.lower()] for k in TPS_PINS) + ' TPS2490'


def first_cross(t, y, level, rising=True, after=0.0):
    k = np.where((t > after) & ((y >= level) if rising else (y <= level)))[0]
    return float(t[k[0]]) if len(k) else float('nan')


# ---------------------------------------------------------------- validation
def validate():
    res, rows = {}, []

    def rec(name, model, ds=None, note=''):
        mn, ty, mx = ds or DS.get(name, (None, None, None))
        ok = (mn is None or model >= mn) and (mx is None or model <= mx)
        err = None if not ty else 100 * (model - ty) / ty
        res[name] = dict(model=model, datasheet=dict(min=mn, typ=ty, max=mx), error_pct=err, within=ok, note=note)
        rows.append((name, mn, ty, mx, model, err, ok))
        print(f'{"ok " if ok else "OUT"} {name}: model {model:.4g}; datasheet {mn}/{ty}/{mx}'
              + (f' ({err:+.1f} %)' if err is not None else ''))

    head = f'* sim7 validation\n.include {TI}\n'
    # 1. current-limit threshold and TIMER charge current: VSENSE = VOUT, GATE held 7 V above OUT, TIMER held at 0 V
    net = head + f"""* threshold
VCC vcc 0 48
EX sense vcc vx 0 -1
VX vx 0 PWL(0 0 2m 0 2.001m 0.040 22m 0.060)
VG gx sense 7
VAM gate gx 0
VEN en 0 5
RP vref prog {R_PROG}
VT timer 0 0
{xtps(vref='vref', en='en', pg='pg', gate='gate', prog='prog', timer='timer', vcc='vcc', sense='sense', out='sense', gnd='0')}
RPG pg 0 10meg
.tran 2u 22m 0 5u
.end"""
    r = spice.robust(net, ['time', 'i(vam)', 'v(vx)', 'i(vt)', 'v(vref)', 'v(prog)'])
    t = r['time']; ig = r['i(vam)']
    k = np.where((t > 2.1e-3) & (ig < 0))[0][0]
    rec('VSENSE current limit (mV), VPROG 4 V, VSENSE = VOUT', 1e3 * r['v(vx)'][k],
        note='sense step where GATE turns from sourcing to sinking, slow ramp')
    rec('GATE source (uA), V(GATE-OUT) 7 V', 1e6 * ig[np.searchsorted(t, 2.5e-3)])
    rec('VREF (V)', r['v(vref)'][np.searchsorted(t, 2.5e-3)])
    res['VPROG with 47 kohm from VREF (V)'] = float(r['v(prog)'][np.searchsorted(t, 2.5e-3)])
    rec('TIMER charge (uA), VTIMER 0 V', 1e6 * r['i(vt)'][np.searchsorted(t, 21e-3)],
        note='TIMER held at 0 V while limiting')
    # 2. power-limit threshold at the two datasheet conditions
    for vprog, vout, name in ((2.4, 0.0, 'VCL power limit (mV), VPROG 2.4 V, VOUT 0 V, VCC 48 V'),
                              (0.9, 30.0, 'VCL power limit (mV), VPROG 0.9 V, VOUT 30 V, VCC 48 V')):
        net = head + f"""* power limit
VCC vcc 0 48
EX sense vcc vx 0 -1
VX vx 0 PWL(0 0 2m 0 2.001m 0.015 22m 0.035)
VO out 0 {vout}
VG gx out 7
VAM gate gx 0
VEN en 0 5
VPR prog 0 {vprog}
VT timer 0 0
{xtps(vref='vref', en='en', pg='pg', gate='gate', prog='prog', timer='timer', vcc='vcc', sense='sense', out='out', gnd='0')}
RPG pg 0 10meg
RVR vref 0 1meg
.tran 2u 22m 0 5u
.end"""
        r = spice.robust(net, ['time', 'i(vam)', 'v(vx)'])
        k = np.where((r['time'] > 2.1e-3) & (r['i(vam)'] < 0))[0][0]
        rec(name, 1e3 * r['v(vx)'][k])
    # 3. TIMER discharge at 5 V (not limiting), threshold and fault time with 100 nF, GATE output voltage, tD_ON
    net = head + f"""* timer discharge
VCC vcc 0 48
VEN en 0 5
RP vref prog {R_PROG}
VT timer 0 5
{xtps(vref='vref', en='en', pg='pg', gate='gate', prog='prog', timer='timer', vcc='vcc', sense='vcc', out='vcc', gnd='0')}
VGG gate vcc 7
RPG pg 0 10meg
.tran 2u 3m
.end"""
    r = spice.robust(net, ['time', 'i(vt)'])
    rec('TIMER discharge (uA), VTIMER 5 V', -1e6 * r['i(vt)'][np.searchsorted(r['time'], 2e-3)])
    ct = 100e-9
    net = head + f"""* timer threshold
VCC vcc 0 48
EX sense vcc vx 0 -1
VX vx 0 PWL(0 0 2m 0 2.001m 0.060)
VG gx sense 7
VAM gate gx 0
VEN en 0 5
RP vref prog {R_PROG}
CT timer 0 {ct}
{xtps(vref='vref', en='en', pg='pg', gate='gate', prog='prog', timer='timer', vcc='vcc', sense='sense', out='sense', gnd='0')}
RPG pg 0 10meg
.tran 2u 30m 0 5u
.end"""
    r = spice.robust(net, ['time', 'v(timer)', 'i(vam)', 'v(prog)'])
    t = r['time']
    rec('TIMER upper threshold (V)', float(r['v(timer)'].max()))
    t_off = first_cross(t, r['v(prog)'], 1.0, rising=False, after=2.1e-3)
    res['fault time, 100 nF (ms)'] = dict(model=1e3 * (t_off - 2.001e-3), closed_form=1e3 * ct * 4.0 / 25e-6,
                                          note='PROG pulled low marks the latch; closed form C x 4 V / 25 uA')
    print(f'    fault time with 100 nF: model {1e3 * (t_off - 2.001e-3):.2f} ms, C x 4 V / 25 uA = 16.00 ms')
    net = head + f"""* gate output and turn-on delay
VCC vcc 0 48
VEN en 0 PWL(0 0 2m 0 2.0001m 2.5)
RP vref prog {R_PROG}
CT timer 0 1u
{xtps(vref='vref', en='en', pg='pg', gate='gate', prog='prog', timer='timer', vcc='vcc', sense='vcc', out='vcc', gnd='0')}
RGO gate vcc 1meg
CGO gate vcc 10p
RPG pg 0 10meg
.tran 0.2u 4m 0 0.5u
.end"""
    r = spice.robust(net, ['time', 'v(gate)'])
    t = r['time']; vg = r['v(gate)'] - 48
    rec('GATE output V(GATE-OUT) (V)', float(vg[-1]), note='1 Mohm and 10 pF (a probe) GATE to OUT, as the tD_ON test; 22 uA x 1 Mohm reaches the clamp')
    rec('tD_ON EN to GATE (us), section 6.6', 1e6 * (first_cross(t, vg, 0.5 * vg[-1], after=2e-3) - 2.00005e-3))
    net = head + f"""* enable threshold
VCC vcc 0 48
VEN en 0 PWL(0 1.2 2m 1.2 22m 1.5)
RP vref prog {R_PROG}
VG gx vcc 7
VAM gate gx 0
CT timer 0 1u
{xtps(vref='vref', en='en', pg='pg', gate='gate', prog='prog', timer='timer', vcc='vcc', sense='vcc', out='vcc', gnd='0')}
RPG pg 0 10meg
.tran 2u 22m 0 5u
.end"""
    r = spice.robust(net, ['time', 'v(en)', 'i(vam)'])
    k = np.where((r['time'] > 2e-3) & (r['i(vam)'] > 10e-6))[0][0]
    rec('EN rising threshold (V)', float(r['v(en)'][k]))

    # 4. the datasheet's design example (section 8.2.2): 30 V, 330 uF, 4 mohm, R3 41.2 k / R4 4.64 k, 33 nF
    vin, cout, rs = 30.0, 330e-6, 4e-3
    vprog = 4.0 * 4.64e3 / (41.2e3 + 4.64e3)
    plim, ilim = 10 * vprog * (0.05 / rs), 0.05 / rs
    t18 = cout / 2 * (vin ** 2 / plim + plim / ilim ** 2)
    net = head + f""".include {IFX}
* design example
VIN vin 0 {vin}
RS vin drain {rs}
RR3 vref prog 41.2k
RR4 prog 0 4.64k
CT timer 0 33n
VEN en 0 PWL(0 0 1m 0 1.001m 5)
RG gate gq 10
XQ drain gq out tj tc IPB017N10N5LF Zthtype=1
VTC tc 0 25
CO out 0 {cout}
{xtps(vref='vref', en='en', pg='pg', gate='gate', prog='prog', timer='timer', vcc='vin', sense='drain', out='out', gnd='0')}
RPG pg 0 10meg
.tran 5u 12m 0 10u
.end"""
    r = spice.robust(net, ['time', 'v(out)', 'i(vin)', 'v(timer)'])
    t, vo, i = r['time'], r['v(out)'], -r['i(vin)']
    t0 = first_cross(t, i, 0.5)
    t_end = first_cross(t, vo, vin - 0.1)
    p0 = float(np.median(((vin - vo) * i)[(t > t0 + 0.2e-3) & (t < t0 + 0.6e-3)]))
    res['design example start time (ms)'] = dict(
        model=1e3 * (t_end - t0), datasheet_eq18=1e3 * t18, plim_set_W=plim, model_initial_power_W=p0,
        timer_peak_V=float(r['v(timer)'].max()),
        note='SLVS503F eq. 18 (start in power limit, then current limit); TI notes the real start is slightly longer')
    print(f'    design example: start {1e3 * (t_end - t0):.2f} ms (eq. 18 {1e3 * t18:.2f} ms), initial power '
          f'{p0:.1f} W (set {plim:.1f} W), timer peak {r["v(timer)"].max():.2f} V')
    demo = dict(t=t - t0, vo=vo, i=i)

    # 5. Infineon IPB017N10N5LF against its datasheet
    head_f = f'* sim7 validation\n.include {IFX}\n'
    net = head_f + """* rdson
VD d 0 PWL(0 0 20u 0.3)
VG g 0 10
XQ d g 0 tj tc IPB017N10N5LF Zthtype=1
VTC tc 0 25
.tran 0.1u 20u
.end"""
    r = spice.robust(net, ['time', 'v(d)', 'i(vd)'])
    idr = -r['i(vd)']; k = np.searchsorted(idr, 100.0)
    rec('RDS(on) (mohm), VGS 10 V, ID 100 A', 1e3 * r['v(d)'][k] / idr[k], IFX_DS['RDS(on) (mohm), VGS 10 V, ID 100 A'])
    net = head_f + """* vth
VG g 0 PWL(0 2 2m 5)
XQ g g 0 tj tc IPB017N10N5LF Zthtype=1
VTC tc 0 25
.tran 1u 2m
.end"""
    r = spice.robust(net, ['time', 'v(g)', 'i(vg)'])
    k = np.searchsorted(-r['i(vg)'], 270e-6)
    rec('VGS(th) (V), VDS = VGS, ID 270 uA', float(r['v(g)'][k]), IFX_DS['VGS(th) (V), VDS = VGS, ID 270 uA'])
    net = head_f + """* gfs
VD d 0 5
VG g 0 PWL(0 4 20u 8)
XQ d g 0 tj tc IPB017N10N5LF Zthtype=1
VTC tc 0 25
.tran 0.02u 20u
.end"""
    r = spice.robust(net, ['time', 'v(g)', 'i(vd)'])
    idr = -r['i(vd)']; k = np.searchsorted(idr, 100.0)
    gfs = (idr[k + 5] - idr[k - 5]) / (r['v(g)'][k + 5] - r['v(g)'][k - 5])
    rec('gfs (S), ID 100 A', float(gfs), IFX_DS['gfs (S), ID 100 A'], note='dID/dVGS at VDS 5 V, 20 us ramp')
    # thermal impedance: drain-gate tied, 5 A forced; Zth = (Tj - Tcase) / P with the model's own power
    net = head_f + """* zth
I1 0 d PWL(0 0 1u 5)
XQ d d 0 tj tc IPB017N10N5LF Zthtype=1
VTC tc 0 25
.tran 10u 2 0 2m
.end"""
    r = spice.robust(net, ['time', 'v(d)', 'v(tj)'])
    t, p, tj = r['time'], 5.0 * r['v(d)'], r['v(tj)']
    zrows = []
    for tp, zd in ZTH_DS[:-1]:
        k = np.searchsorted(t, tp + 1e-6)
        zm = (tj[k] - 25.0) / float(np.mean(p[1:k + 1]))
        zrows.append(dict(tp=tp, datasheet=zd, model=zm, error_pct=100 * (zm - zd) / zd))
        print(f'    Zth {tp:g} s: model {zm:.4f} K/W, Diagram 4 {zd:.3f} ({100 * (zm - zd) / zd:+.0f} %)')
    res['Zth single pulse (K/W), Zthtype=1'] = zrows
    rec('RthJC max (K/W)', zrows[-1]['model'], IFX_DS['RthJC max (K/W)'],
        note='Zth at 1 s; Zthtype=1 selects the maximum network (datasheet max 0.4, typ 0.25)')
    res['solver settings used'] = sorted(set(spice.used))
    (HERE / 'results' / 'sim7-validation.json').write_text(json.dumps(res, indent=1, default=float) + '\n')
    _plot_validation(rows, demo, vin, t18, zrows)
    return res


def _plot_validation(rows, demo, vin, t18, zrows):
    fig, ax = plt.subplots(1, 3, figsize=(16, 5.2))
    a = ax[0]
    for j, (name, mn, ty, mx, model, err, ok) in enumerate(rows):
        lo = mn if mn is not None else (ty if ty else model)
        hi = mx if mx is not None else (ty if ty else model)
        ref = ty if ty else 0.5 * (lo + hi)
        a.plot([lo / ref, hi / ref], [j, j], color='0.6', lw=6, solid_capstyle='butt')
        if ty:
            a.plot([1, 1], [j - .3, j + .3], color='k', lw=1)
        a.plot(model / ref, j, 'o', color='C0' if ok else 'C3')
    a.set_yticks(range(len(rows))); a.set_yticklabels([r[0] for r in rows], fontsize=7); a.invert_yaxis()
    a.set_xlabel('value / datasheet typical (grey: datasheet min-max)')
    a.set_title('TI TPS2490 and Infineon IPB017N10N5LF models\nat their datasheet test conditions', fontsize=10)
    a = ax[1]
    a.plot(1e3 * demo['t'], demo['vo'], label='VOUT, TI model')
    a2 = a.twinx(); a2.plot(1e3 * demo['t'], demo['i'], color='C1', label='input current'); a2.set_ylabel('A')
    a.axvline(1e3 * t18, color='k', ls='--', lw=1, label='eq. 18 start time')
    a.set_xlim(-0.2, 6); a.set_xlabel('ms'); a.set_ylabel('V'); a.legend(loc='center right', fontsize=8)
    a.set_title(f'SLVS503F design example: {vin:.0f} V into 330 uF, 50 W power\nlimit then 12.5 A current limit (orange: input current, right)',
                fontsize=10)
    a = ax[2]
    tp = [z['tp'] for z in zrows]
    a.loglog(tp, [z['datasheet'] for z in zrows], 'ks', label='Diagram 4, single pulse (read)')
    a.loglog(tp, [z['model'] for z in zrows], 'o-', label='Infineon model, Zthtype=1')
    a.set_xlabel('tp (s)'); a.set_ylabel('ZthJC (K/W)'); a.legend(fontsize=8); a.grid(True, which='both', lw=.3)
    a.set_title('IPB017N10N5LF thermal impedance', fontsize=10)
    fig.tight_layout(); fig.savefig(HERE / 'plots' / 'sim7-validation.png', dpi=110)


# ---------------------------------------------------------------- board scenarios
# Solver settings tried in turn for the board runs (spice.FALLBACKS first). Infineon's LinearFET model stops on
# "timestep too small" at the end of some ramps, where Q_PCH comes out of regulation; these change only the solver.
SOLVE = [(f'.tran 50u {{t}} 0 1m', None)] + [(f'.tran 50u {{t}} 0 1m\n.options {o}', o) for o in spice.FALLBACKS] + [
    ('.tran 50u {t} 0 1m\n.options rshunt=1e9 method=gear reltol=1e-3', 'rshunt=1e9 method=gear reltol=1e-3, 1 ms'),
    ('.tran 10u {t} 0 50u\n.options method=gear', 'method=gear, 50 us max step'),
    ('.tran 10u {t} 0 50u\n.options rshunt=1e9 method=gear reltol=2e-3 abstol=1e-7', 'rshunt gear, 50 us')]


def solve(net, t_stop, vectors):
    err = None
    for tran, label in SOLVE:
        try:
            r = spice.run(net + tran.format(t=t_stop) + '\n.end', vectors)
            spice.used.append(label or 'default'); return r
        except RuntimeError as e:
            err = e
            spice.cmd('destroy all'); spice.cmd('remcirc')
    raise err


def board_run(pack, cap, load, timer_ratio, t_stop, short=False, win_off=None):
    en = f'PWL(0 0 1m 0 1.001m 5' + (f' {win_off} 5 {win_off + 1e-6} 0' if win_off else '') + ')'
    rail = 'RSHORT rail 0 5m' if short else f'CRAIL rail 0 {cap}\nBLOAD rail 0 I={load}*min(1,max(0,V(rail)/12))'
    net = f"""* precharge {pack} V
.include {TI}
.include {IFX}
VB vbat 0 {pack}
VEN win0 0 {en}
RWIN win0 win {_val(PARTS['R_WIN_PU']['value'])}
VTC tcase 0 {CASE_C}
{rail}
""" + '\n'.join(board_stage(timer_ratio)) + '\n'
    r = solve(net, t_stop, ['time', 'v(rail)', 'i(vb)', 'v(pch_drain)', 'v(pch_timer)', 'v(tj)', 'v(pch_gate_q)'])
    r['i'] = -r['i(vb)']
    return r


def measure(r, pack, ton=1.001e-3):
    t, v, i, d = r['time'], r['v(rail)'], r['i'], r['v(pch_drain)']
    pq = np.maximum(0, (d - v) * i)
    pr = i ** 2 * R_CS
    ready_v = ready_fraction(pack) * pack
    t_ready = first_cross(t, v, ready_v)
    t_start = first_cross(t, i, 0.05)
    end = t_ready if math.isfinite(t_ready) else t[-1]
    w = t <= end
    tri = np.trapezoid
    latched_at = first_cross(t, r['v(pch_gate_q)'] - v, 0.5, rising=False, after=t_start + 1e-3) \
        if math.isfinite(t_start) else float('nan')
    vds = np.maximum(d - v, 0)
    m = (t > t_start + 2e-3) & w & (i > .05)
    soa_margin = float(min(soa_dc(max(x, 10)) / y for x, y in zip(vds[m], i[m]))) if m.any() else float('nan')
    first = (t > t_start + 2e-3) & (t < t_start + 6e-3)
    return dict(
        t_ready=t_ready - ton, gate_delay=t_start - ton, ready_V=ready_v,
        i_initial=float(np.median(i[first])) if first.any() else float('nan'),
        i_max=float(i[w].max()), p_max=float(pq[w].max()),
        energy_q=float(tri(pq[w], t[w])), energy_r=float(tri(pr[w], t[w])), i2t_r=float(tri((i ** 2)[w], t[w])),
        tj_max=float(r['v(tj)'].max()), tj_rise_superposed=tj_superposed(t[w], pq[w]),
        timer_at_ready=float(np.interp(end, t, r['v(pch_timer)'])), timer_max=float(r['v(pch_timer)'].max()),
        latched=float(latched_at - ton) if math.isfinite(latched_at) and latched_at < end else None,
        soa_margin_hot_dc=soa_margin)


def scenarios():
    caps = rail_caps()
    i_lo, i_nom, i_hi = soft_power.regulated_current(R_CS, R_TOP, R_BOT)
    f_lo, f_hi = soft_power.fault_timer_s(VAL['C_PCH_TIMER'])
    out = dict(rail_capacitance_F=caps, ours=dict(i_lo=i_lo, i_nom=i_nom, i_hi=i_hi, fault_timer_s=[f_lo, f_hi],
                                                  start_delay_s=START_DELAY_S, arm_allowance_s=ARM_LIMIT_S),
               window_s=WINDOW, runs=[], shorts=[], corners=[], solver=[])
    t_min_timer = VAL['C_PCH_TIMER'] * TIMER_RATIO[0]
    print(f'Our model: {i_lo:.3f} / {i_nom:.3f} / {i_hi:.3f} A; fault timer {f_lo:.2f}-{f_hi:.2f} s')
    print('-- TI and Infineon models, typical; C_PCH_TIMER at its smallest effective value '
          f'({1e6 * t_min_timer:.2f} uF)')
    traces = {}
    for (cname, cap), pack, load in ((c, p, l) for c in caps.items() for p in PACKS for l in LOADS):
        cf = closed_ramp(pack, cap, load, corner('typ'))
        # stop shortly after ready: the LinearFET model can stall where Q_PCH leaves regulation at the ramp's end
        # (VDS near zero); stop when the closed form has charged a further 1 % of the pack past ready
        extra = 0.01 * pack * cap / (limit_current(corner('typ'), 3.0) - load)
        r = board_run(pack, cap, load, TIMER_RATIO[0], t_stop=1.001e-3 + cf['t'] + extra)
        m = measure(r, pack)
        cf['t'] += m['gate_delay']
        ours_typ = ours_ramp(pack, cap, load, i_nom, 246e-9 / 22e-6)
        row = dict(pack=pack, cap=cap, cap_name=cname, load=load, model=m, closed_form_typ_s=cf['t'],
                   ours_typ_s=ours_typ, closed_form_energy_q=cf['energy_q'], solver=spice.used[-1])
        out['runs'].append(row)
        print(f'{pack:5.1f} V {1e3 * cap:5.3f} mF {load:.2f} A: ready {m["t_ready"]:.3f} s (closed form '
              f'{cf["t"]:.3f}, ours {ours_typ:.3f}); I {m["i_initial"]:.3f} -> {m["i_max"]:.3f} A; '
              f'P {m["p_max"]:.1f} W; Q {m["energy_q"]:.2f} J; Tj {m["tj_max"]:.1f} C; timer {m["timer_at_ready"]:.2f} V'
              + (f'; LATCHED at {m["latched"]:.3f} s' if m['latched'] else ''))
        if cap > 2e-3 and pack == 58.8:
            traces[load] = (r['time'] - 1.001e-3, r['v(rail)'], r['i'], cf['trace'])
    print('-- shorted rail: window ends it (timer at its largest value), or the fault timer (smallest)')
    shorts = {}
    for pack in PACKS:
        # the window case stops at the window's end (the turn-off edge itself stalls the LinearFET model)
        for label, ratio, stop in (('window max 1.90 s', TIMER_RATIO[1], WINDOW[1] + 1.001e-3),
                                   ('fault timer, smallest C', TIMER_RATIO[0], 2.0)):
            try:
                r = board_run(pack, 0, 0, ratio, t_stop=stop, short=True)
                stalled = None
            except RuntimeError as e:  # the latch's turn-off edge stalls the LinearFET model: end the run just before
                stalled = float(re.search(r'time = ([\d.e+-]+)', str(e))[1])
                r = board_run(pack, 0, 0, ratio, t_stop=stalled - 2e-4, short=True)
            t, i, d = r['time'], r['i'], r['v(pch_drain)']
            pq = np.maximum(0, (d - r['v(rail)']) * i)
            on = i > 0.05
            t_on = first_cross(t, i, 0.05)
            t_end = float(t[on][-1]) if on.any() else float('nan')
            mid = (t > t_on + 0.05) & (t < t_end - 0.01)
            row = dict(pack=pack, case=label, duration=t_end - t_on, i_reg=float(np.median(i[mid])),
                       p_reg=float(np.median(pq[mid])), energy_q=float(np.trapezoid(pq, t)),
                       energy_r=float(np.trapezoid(i ** 2 * R_CS, t)), tj_max=float(r['v(tj)'].max()),
                       tj_rise_superposed=tj_superposed(t[t <= t_end + .01], pq[t <= t_end + .01]),
                       soa_margin_hot_dc=soa_dc(pack - float(np.median(i[mid])) * R_CS) / float(np.median(i[mid])),
                       timer_max=float(r['v(pch_timer)'].max()), solver=spice.used[-1],
                       stalled_at_turn_off=None if stalled is None else stalled - 1.001e-3)
            if stalled is not None:
                row['duration'] = stalled - 1.001e-3 - (t_on - 1.001e-3)
            out['shorts'].append(row)
            shorts[(pack, label)] = (t - 1.001e-3, r['v(tj)'])
            print(f'{pack:5.1f} V short, {label}: {row["duration"]:.3f} s at {row["i_reg"]:.3f} A, '
                  f'{row["p_reg"]:.1f} W, {row["energy_q"]:.0f} J in Q_PCH, {row["energy_r"]:.2f} J in R_PCH_CS, '
                  f'Tj {row["tj_max"]:.1f} C (Diagram 4 superposed {CASE_C + row["tj_rise_superposed"]:.1f}), '
                  f'hot DC SOA margin {row["soa_margin_hot_dc"]:.2f}x')
    out['solver'] = sorted(set(spice.used))
    out['corners'] = corners_table(caps)
    (HERE / 'results' / 'sim7-precharge.json').write_text(json.dumps(out, indent=1, default=float) + '\n')
    _plot_scenarios(traces, shorts)
    return out


def corners_table(caps, tops=None):
    """Closed form at the tolerance corners, the binding checks and our model's figures for the same cases."""
    rows = []
    cmax = caps['with motors, maximum']
    i_lo, _, i_hi = soft_power.regulated_current(R_CS, R_TOP, R_BOT)
    f_lo, f_hi = soft_power.fault_timer_s(VAL['C_PCH_TIMER'])
    print('-- closed form at the tolerance corners (5.32 mF, 0.48 A standby unless shown)')
    for top in (tops or (R_TOP, 43.0, 39.0)):
        for pack in PACKS:
            s = closed_ramp(pack, cmax, 0.48, corner('slow', top))
            f = corner('fast', top)
            vds = pack - limit_current(f, pack) * f['rcs']
            i_short = limit_current(f, vds)
            p_short = i_short * vds
            ilim_hi = limit_current(f, 1.0)
            # the hottest point of a normal ramp or short: SOA margin over all VDS up to the pack
            soa = min(soa_dc(max(x, 10)) / limit_current(f, x) for x in np.linspace(5, pack, 60))
            ours_slow = ours_ramp(pack, cmax, 0.48, soft_power.regulated_current(R_CS, top, R_BOT)[0], START_DELAY_S)
            i_lo_top = soft_power.regulated_current(R_CS, top, R_BOT)[0]
            ours_p47 = soft_power.ramp_duration(pack, cmax, 0.48, i_lo_top)  # constant 0.48 A: P47's 0.70 s figure
            row = dict(top=top, pack=pack, slow_ready_s=s['t'], slow_done=s['done'], ours_slow_s=ours_slow,
                       ours_slow_constant_load_s=ours_p47,
                       fault_timer_min_s=f_lo, timer_margin=f_lo / s['t'], window_min_s=WINDOW[0],
                       fast_short_A=i_short, fast_short_W=p_short, fast_ilim_A=ilim_hi,
                       short_energy_window_J=p_short * WINDOW[1], hot_dc_soa_margin=soa,
                       tj_short_C=CASE_C + p_short * zth(WINDOW[1]))
            rows.append(row)
            print(f'top {top:4.0f} ohm {pack:5.1f} V: slow ramp {s["t"]:.3f} s (ours {ours_slow:.3f}, '
                  f'constant load {ours_p47:.3f}); timer '
                  f'{f_lo:.2f} s = {row["timer_margin"]:.2f}x; fast short {i_short:.3f} A {p_short:.1f} W, '
                  f'{row["short_energy_window_J"]:.0f} J/1.90 s, Tj {row["tj_short_C"]:.0f} C; '
                  f'hot DC SOA margin {soa:.2f}x; current limit {ilim_hi:.2f} A')
    # where the slow ramp's lost time comes from, 58.8 V
    base = corner('slow')
    for label, change in (('power limit at the typical gain', dict(pl=1.0)),
                          ('VPROG at 4.0 V', dict(vprog=4.0)),
                          ('no power limit (our model)', dict(pl=100.0))):
        c = dict(base, **change)
        print(f'   58.8 V slow corner with {label}: {closed_ramp(58.8, cmax, .48, c)["t"]:.3f} s')
        rows.append(dict(top=R_TOP, pack=58.8, sensitivity=label, slow_ready_s=closed_ramp(58.8, cmax, .48, c)['t']))
    # the smallest power-limit gain (fraction of typical) at which the 47 ohm slow corner still meets each limit,
    # and the current into a shorted rail from a 48 V bench supply that shows it (the slow corner's current there)
    need = {}
    for label, limit in (('arm allowance', ARM_LIMIT_S), ('arm window', WINDOW[0]),
                         ('fault timer 1.2x', soft_power.fault_timer_s(VAL['C_PCH_TIMER'])[0] / 1.2)):
        lo, hi = PL_TOL[0], 1.5
        for _ in range(30):
            mid = 0.5 * (lo + hi)
            if closed_ramp(58.8, cmax, .48, dict(corner('slow'), pl=mid))['t'] <= limit:
                hi = mid
            else:
                lo = mid
        c = dict(corner('slow'), pl=hi)  # a board that measures at least this has gain x VPROG / R good enough
        i48 = limit_current(c, 48.0 - limit_current(c, 47.0) * c['rcs'])
        need[label] = dict(limit_s=limit, power_limit_gain=hi, short_current_48V_A=i48)
        print(f'   47 ohm, 58.8 V slow corner meets the {label} ({limit:.3f} s) at a power-limit gain of {hi:.3f} x '
              f'typical: {i48:.3f} A into a shorted rail from 48 V (typical {limit_current(corner("typ"), 47.0):.3f} A)')
    rows.append(dict(power_limit_needed=need))
    return rows


def _plot_scenarios(traces, shorts):
    fig, ax = plt.subplots(1, 3, figsize=(16, 5))
    a = ax[0]
    for j, (load, (t, v, i, cf)) in enumerate(sorted(traces.items())):
        a.plot(t, v, color=f'C{j}', label=f'TI + Infineon models, {load:.2f} A standby')
        a.plot(cf[0], cf[1], color=f'C{j}', ls='--', lw=1, label=f'closed form, typical, {load:.2f} A')
        s = closed_ramp(58.8, 5.3158e-3, load, corner('slow'))['trace']
        a.plot(s[0] + START_DELAY_S, s[1], color=f'C{j}', ls=':', lw=1, label=f'closed form, slow corner, {load:.2f} A')
    a.axhline(ready_fraction(58.8) * 58.8, color='k', lw=.6)
    a.axvline(WINDOW[0], color='C3', lw=.8); a.text(WINDOW[0], 45, ' arm window,\n earliest end', color='C3', fontsize=8)
    a.set_xlim(0, 1.6); a.set_xlabel('s'); a.set_ylabel('VBUS_MOTOR (V)'); a.legend(fontsize=7, loc='lower right')
    a.set_title('58.8 V pack into 5.32 mF', fontsize=10)
    a = ax[1]
    vds = np.linspace(1, 58.8, 200)
    for name, ls in (('typ', '-'), ('slow', ':'), ('fast', '--')):
        a.plot(vds, [limit_current(corner(name), x) for x in vds], 'k', ls=ls, lw=1, label=f'TPS2490 limit, {name}')
    i_lo, i_nom, i_hi = soft_power.regulated_current(R_CS, R_TOP, R_BOT)
    a.fill_between(vds, i_lo, i_hi, color='C2', alpha=.2, label='our model: constant 0.92-1.30 A')
    for j, (load, (t, v, i, cf)) in enumerate(sorted(traces.items())):
        k = (t > .01) & (v < 56)
        a.plot(58.8 - v[k] - i[k] * R_CS, i[k], color=f'C{j}', lw=2, alpha=.7, label=f'TI model run, {load:.2f} A')
    a.plot(vds, [soa_dc(max(x, 10)) for x in vds], 'C3', label='hot DC SOA (Diagram 3 at 90 C case)')
    a.set_ylim(0, 2); a.set_xlabel('VDS of Q_PCH (V)'); a.set_ylabel('A'); a.legend(fontsize=7)
    a.set_title('Current against VDS: power limit above 40 V', fontsize=10)
    a = ax[2]
    for j, pack in enumerate(PACKS):
        t, tj = shorts[(pack, 'window max 1.90 s')]
        a.plot(t, tj, color=f'C{j}', label=f'{pack} V, window ends it (1.90 s)')
        t, tj = shorts[(pack, 'fault timer, smallest C')]
        a.plot(t, tj, color=f'C{j}', ls='--', lw=1, label=f'{pack} V, fault timer ends it')
    a.set_xlabel('s'); a.set_ylabel('Q_PCH junction (C), case held at 90 C'); a.legend(fontsize=7)
    a.set_title('Shorted rail: Infineon thermal network (max Zth)', fontsize=10)
    fig.tight_layout(); fig.savefig(HERE / 'plots' / 'sim7-precharge.png', dpi=110)


# ---------------------------------------------------------------- inputs table
def write_inputs():
    caps = rail_caps()
    D, NL = 'datasheet', cite('NETLIST')
    rows = [
        ('U_PCH_LIMIT model', 'TPS2490 transient, typical', '', cite('TPS2490LIB', 'run through tps2490_pwl.lib '
         '(PARAMS typo and TABLE syntax only; fetch_vendor.py)'), 'vendor-model', 'medium'),
        ('Q_PCH model', 'IPB017N10N5LF level 3, Zthtype=1', '', cite('IFXLF'), 'vendor-model', 'high'),
        ('D_PCH_OUT model', 'BAT46W', '', cite('TPS2490LIB', 'the BAT46W model shipped in tps2490.lib'),
         'vendor-model', 'medium'),
        ('R_PCH_CS', R_CS, 'ohm', NL + ', 1 % PAC05', D, 'high'),
        ('R_PCH_SENSE_TOP / R_PCH_SENSE', f'{R_TOP:g} / {R_BOT:g}', 'ohm', NL + ', 1 %', D, 'high'),
        ('R_PCH_PROG (VREF to PROG)', R_PROG, 'ohm', NL + '; ' + cite('TPS2490', 'p.12, 7.3.7'), D, 'high'),
        ('C_PCH_TIMER', f'{VAL["C_PCH_TIMER"]:g} x {TIMER_RATIO[0]:.3f} to {TIMER_RATIO[1]:.3f}', 'F',
         NL + '; effective range ' + cite('SOFT', 'soft_power.py TIMER_CAP_RATIO (bias derating our estimate)'),
         'our-estimate', 'medium'),
        ('R_PCH_G, R_PCH_OUT, C_PCH_IN', f'{VAL["R_PCH_G"]:g} ohm, {VAL["R_PCH_OUT"]:g} ohm, {VAL["C_PCH_IN"]:g} F',
         '', NL, D, 'high'),
        ('Packs', '30, 42, 58.8', 'V', cite('DEC', 'P39, P47 (58.8 V = 14S full)'), 'our-limit', 'high'),
        ('Standby load', '0, 0.48 (rising with the rail to 12 V)', 'A',
         cite('DEC', 'P39, P47') + '; ' + cite('SIMPY', 'line 190'), 'our-estimate', 'medium'),
        ('Rail capacitance', ', '.join(f'{k} {1e3 * v:.3f} mF' for k, v in caps.items()), '',
         cite('RIPPLE', 'CORE_CAN, BRAKE_COUNT, BOARD_NOMINAL, BOARD_MAX, ALLOWANCE_MOTORS (4 mF ours)'),
         'our-estimate', 'medium'),
        ('Ready threshold', f'{ready_fraction(58.8):.4f} of the pack at 58.8 V', '',
         cite('SIMPY', 'lines 163-164, 194: R_VB/R_VP dividers, +0.6 % and 9 mV'), 'our-limit', 'high'),
        ('Arm window', f'{WINDOW[0]}-{WINDOW[1]}', 's', cite('DEC', 'P47'), 'our-estimate', 'high'),
        ('Arm allowance', ARM_LIMIT_S, 's', cite('SOFT', 'soft_power_round2.py ARM_LIMIT_S'), 'our-limit', 'high'),
        ('Gate delay, slow corner', START_DELAY_S, 's', cite('SOFT', 'START_DELAY_S, 246 nC at 15 uA'),
         'our-estimate', 'medium'),
        ('Q_PCH case before a start', CASE_C, 'C', cite('DEC', 'P47'), 'our-limit', 'medium'),
        ('VSENSE current limit', '45 / 50 / 55', 'mV', cite('TPS2490', 'p.6'), D, 'high'),
        ('VCL with power limiting', '17 / 25 / 33', 'mV', cite('TPS2490', 'p.6, at VPROG 2.4 V and 0.9 V'), D, 'high'),
        ('Power-limit tolerance at VPROG 4 V', f'{PL_TOL[0]:.2f}-{PL_TOL[1]:.2f} x typical', '',
         'the VCL band above applied as a ratio at VPROG 4 V; no datasheet figure at 4 V', 'our-estimate', 'low'),
        ('PLIM = 10 VPROG ILIM', 'eq. 2', '', cite('TPS2490', 'p.12, eq. 2; p.21 eq. 14'), D, 'high'),
        ('VREF, IPROG', '3.9-4.1 V, 5 uA max', '', cite('TPS2490', 'p.6'), D, 'high'),
        ('SENSE bias', '7.5 typ, 20 max', 'uA', cite('TPS2490', 'p.6'), D, 'high'),
        ('TIMER', '15-34 uA charge, 4 V trip, 2.5 uA discharge', '', cite('TPS2490', 'p.6'), D, 'high'),
        ('Sense and copper tolerances', 'shunt 1.7 %, top 2.4 %, bottom 1.7 %, 10 mohm copper', '',
         cite('SOFT', 'soft_power.py'), 'our-estimate', 'medium'),
        ('IPB017N10N5LF Zth single pulse', '; '.join(f'{a:g} s {b}' for a, b in ZTH_DS), 'K/W',
         cite('IPB017', 'p.6 Diagram 4, read from a 220 dpi rendering'), D, 'medium'),
        ('IPB017N10N5LF DC SOA at 25 C case', '; '.join(f'{a:g} V {b} A' for a, b in SOA_DC), '',
         cite('IPB017', 'p.6 Diagram 3, lower edge of the line; may read 10 % high (10 ms line vs Table 1)'),
         D, 'medium'),
        ('IPB017N10N5LF Tj max', TJ_MAX, 'C', cite('IPB017', 'p.3 Table 2'), D, 'high'),
        ('SOA derating with case temperature', '(150 - Tc) / 125', '', cite('TPS2490', 'p.23 eq. 25'), 'physics',
         'medium'),
        ('PAC05 rating', f'{PAC_P25} W at 25 C, zero at {PAC_ZERO_C} C', '', cite('PAC', 'p.1 and p.6 derating'), D,
         'high'),
        ('PAC05 pulse allowance', PAC_PULSE_I2T, 'A2s', 'Ours: electronics/layout/pdn/report-4.md (AC05 pulse curve)',
         'our-estimate', 'medium'),
    ]
    with open(HERE / 'inputs' / 'sim7-inputs.csv', 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['name', 'value', 'unit', 'source', 'kind', 'confidence']); w.writerows(rows)


if __name__ == '__main__':
    what = sys.argv[1:] or ['validate', 'scenarios']
    write_inputs()
    if 'validate' in what:
        validate()
    if 'scenarios' in what:
        scenarios()
    if 'corners' in what:
        corners_table(rail_caps())
