#!/usr/bin/env python3
"""The Jetson current sensor: trip range, trip delay, and what happens on an overload. Run: python3 sim_limit.py

INA301A1 (sheet SBOS713A) reads a shunt. Above its limit it pulls R_ORIN_ALERT, which drains C_ORIN_EN until the switch TPS259814A turns off. It is self-resetting:
the switch restarts softly. Worst case counts: limit current 79.2 to 80.8 uA, limit resistors 1 % and 100 ppm, comparator 3.5 mV, offset 125 uV plus 0.5 uV per degree,
gain 0.1 % plus 10 ppm, 22 uV for common-mode and supply change, shunt 0.5 %, 50 ppm and 0.3 % from soldering (MCSF2512 sheet: the maximum for soldering heat).
60 degrees from 25 C, shunt 25 hotter. The sheet's aging limits (0.5 % at full 3 W for 2000 h; ours carries 0.4 W) are not counted.
Solder and pad resistance: with the maker's four pads it carries no measured current, so it counts as zero. With two pads it adds up to 0.2 mohm (a typical figure, not measured).
The switch's heat curve comes from the sheet's Figure 6-26, typical only (see sim_surge.py). Not modelled: cable, real Jetson behaviour."""
import csv, math, pathlib, re, sys
P = {p['ref']: p for p in csv.DictReader(open(pathlib.Path(__file__).resolve().parent/'parts.csv'))}
MUL = {'':1, 'k':1e3, 'M':1e6, 'R':1, 'nF':1e-9, 'uF':1e-6, 'pF':1e-12, 'mohm':1e-3}
def val(r): m = re.match(r'([\d.]+)\s*(mohm|nF|uF|pF|k|M|R)', P[r]['value']); return float(m[1])*MUL[m[2]]
PAD = {'four': 0.0, 'two': 0.2e-3}
def kelvin(pin, parts):
    """does the shunt use the maker's four pads, with the sense wires going only to the sensor?"""
    s = {k: pin.get(('R_ORIN_SNS', k)) for k in '1234'}
    only = lambda n: n and sorted(r for (r, p), x in pin.items() if x == n) == ['R_ORIN_SNS', 'U_ORIN_MON']
    return 'four' if parts['R_ORIN_SNS']['footprint'] == 'board:R_2512_MCSF_4Pad' and only(s['3']) and only(s['4']) and len(set(s.values())) == 4 else 'two'
def trip(rs, rl, dT=60, dsh=85, worst=1, sol=.003, pads='four'):
    out = []
    for s in (-worst, worst):
        vl = 80e-6*(1+s*.01)*rl*(1+s*(.01+100e-6*dT))+s*3.5e-3+s*20*(125e-6+.5e-6*dT+22e-6)
        out.append(vl/(20*(1-s*(.001+10e-6*dT))*(rs*(1-s*(.005+50e-6*dsh+sol))+(PAD[pads] if s < 0 else 0))))
    return out
RS = lambda: val('R_ORIN_SNS'); RL = lambda: val('R_ORIN_LIM_A')
def delay(vin=12.0):
    """shortest and longest time from overload to switch-off, s. EN falls from its divider voltage to 1.073-1.116 V; ALERT pulls to 0.3 V at most"""
    t, b, r, c = val('R_ORIN_EN_T'), val('R_ORIN_EN_B'), val('R_ORIN_ALERT'), val('C_ORIN_EN')
    v0 = lambda k: vin*b/(t+b)*k
    res = []
    for k, vl, vth, cc in ((.97, 0.0, 1.116, .76), (1.03, .3, 1.073, 1.28)):   # capacitor 10 % and 15 % over temperature, resistors 1 %
        rth = t*b/(t+b)
        vinf = (v0(k)/rth+vl/r)/(1/rth+1/r); tau = c*cc/(1/rth+1/r); res.append(tau*math.log((v0(k)-vinf)/(vth-vinf)) if vth > vinf else 9.0)   # 9 s: it never gets there
    return min(res), max(res)
def overload(load, lim, tdel, cycles=6):
    """soft ramp, trip, wait, again. load(v) amps. Returns seconds, average amps, outcome, trips so far. No cooling is counted between restarts"""
    import sim_surge as ss
    sr = 3300/(ss.CD*1e12)*1e3; vs = 12.24; dt = 2e-5; t = hot = 0.0; ncyc = 0; v = 0.0; ov = 0.0; off = 0.0; ramp = 0.0
    r, c = val('R_ORIN_EN_T')*val('R_ORIN_EN_B')/(val('R_ORIN_EN_T')+val('R_ORIN_EN_B')), val('C_ORIN_EN')
    wait = r*c*math.log((2.13-1.07)/(2.13-1.22))*1.05   # EN climbs back from the turn-off point to the turn-on point
    charge = 0.0
    while ncyc < cycles and t < 2.0:
        if off > 0: off -= dt; v = 0.0; ramp = 0.0; t += dt; continue
        ramp = min(vs, ramp+sr*dt); v = ramp; i = min(load(v), 7.02); hot += dt*1e3/ss.tsd((vs-v)*i); charge += i*dt
        ov = ov+dt if i > lim else 0.0; t += dt
        if ov >= tdel: ncyc += 1; off = wait; ov = 0.0
        if hot >= 1: return t, charge/t, 'switch shuts off on heat by itself, then waits 105 ms', ncyc
    return t, charge/t, 'restarts', ncyc
if __name__ == '__main__':
    lo, hi = trip(RS(), RL()); d = delay(11.4), delay(12.24)
    print(f'A. Trip {lo:.3f} to {hi:.3f} A (nominal {80e-6*RL()/(20*RS()):.3f})')
    print(f'B. Trip delay {d[1][0]*1e3:.2f} to {d[1][1]*1e3:.2f} ms at 12.24 V, {d[0][0]*1e3:.2f} to {d[0][1]*1e3:.2f} ms at 11.4 V')
    for nm, ld in (('resistor 1.8 ohm (6.8 A)', lambda v: v/1.8), ('resistor 1.5 ohm (over the limiter)', lambda v: v/1.5), ('steady 6.5 A from 5 V up', lambda v: 6.5 if v > 5 else 0)):
        print(f'C. overload, {nm}: {overload(ld, lo, d[1][1])[2]}')
    import sim_surge as ss
    for c, ld, nm in ((1000e-6, 1.0, '1000 uF and 1 A'), (470e-6, 4.0, '470 uF and 4 A')):
        i = c*3300/(ss.CD*1e12)*1e3*5.7/3.45+ld; print(f'D. normal start, {nm}: {i:.2f} A at the fastest soft start, trip is at {lo:.2f} A or more: {"no trip" if i < lo else "TRIPS"}')
