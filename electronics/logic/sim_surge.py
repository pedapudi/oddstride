#!/usr/bin/env python3
"""Finds the largest start-up surge the Jetson limiter passes without cutting the Jetson off. Run: python3 sim_surge.py

Limiter: TPS259814L (SLVSGG6D), conservative 3.93 A model (45 W cap), ITIMER open. Once on, it cuts off when its current stays above the limit for 1.8 us
(typical; the sheet gives no minimum, so 0.9 us is run too) and tries again by itself after a delay the sheet calls fixed but does not give a maximum for.
A: switching on into capacitors. The soft start ramps the output at 3300/C V/ms; its pin current may be 1.4 to 5.7 uA about 3.45 typical. Over the limit the chip
   holds the current at the limit. Heat: the sheet's Figure 6-26 (time to heat shut-off against watts), read from the graph, typical, not guaranteed.
B: a load step while running. The Jetson's own input capacitor covers part of it, through the cable.
Assumed: cable 15 mohm and 0.5 uH, capacitor resistance 20 mohm. The Jetson carrier's real capacitor and surge are not known; measure them."""
import csv, math, pathlib, re
LIM, VS = 3.93, 12.24   # 45 W cap: TPS259814L lowest limit at 1470 ohm
CD = next(float(re.match(r'[\d.]+', p['value'])[0])*1e-9 for p in csv.DictReader(open(pathlib.Path(__file__).resolve().parent/'parts.csv')) if p['ref'] == 'C_ORIN_DVDT')   # nF
TSD = [(5, 10000), (7, 1000), (8, 200), (10, 90), (15, 30), (20, 15), (22, 9), (30, 5), (32, 3.5), (36, 1.1), (45, .7), (60, .4), (80, .25), (100, .18), (145, .12)]   # watts, ms
def tsd(w):
    if w <= TSD[0][0]: return 1e9
    for (a, ta), (b, tb) in zip(TSD, TSD[1:]):
        if w <= b: return ta*(tb/ta)**((w-a)/(b-a))
    return .1
def startup(c, load, k):
    """k: soft-start speed against typical. Returns peak A, ms to reach full voltage, share of the heat limit used (1 = shuts off)"""
    v = t = heat = peak = 0.0; dt = 2e-5; ramp = 0.0; sr = 3300/(CD*1e12)*1e3*k
    while v < VS-.05 and t < 1.0:
        ramp = min(VS, ramp+sr*dt)
        want = c*(ramp-v)/dt+load(v); i = min(max(want, 0), LIM); v = min(VS, max(0, v+(i-load(v))*dt/c)); peak = max(peak, i)
        heat += dt*1e3/tsd((VS-v)*i); t += dt
    return peak, t*1e3, heat if v >= VS-.05 else 9
def step(c, base, extra, dur, resp):
    """True if the limiter passes it"""
    esr, r, l = .020, .015, .5e-6; v = VS-base*r; i = base; t = 0.0; over = 0.0; dt = min(2e-8, l/r/200)
    vc = v
    while t < dur+20e-6:
        load = base+(extra if t < dur else 0)
        vt = vc+esr*(i-load); i += (VS-vt-r*i)/l*dt; vc += (i-load)/c*dt; t += dt
        over = over+dt if i > LIM else 0.0
        if over >= resp: return False
    return True
def main():
    print('A. Switching on. Largest capacitor that starts without heat shut-off (typical graph, so half of it is kept as margin)')
    for nm, load in (('no load', lambda v: 0.0), ('1 A from the start', lambda v: min(1.0, v*2)), ('resistor taking 45 W at 12.24 V', lambda v: v*45/12.24**2)):
        for k, kn in ((1.4/3.45, 'slow'), (1.0, 'typical'), (5.7/3.45, 'fast')):
            best = 0
            for c in (100e-6, 220e-6, 470e-6, 1e-3, 2e-3, 3.3e-3, 4.7e-3, 6.8e-3, 10e-3):
                if startup(c, load, k)[2] < .5: best = c
                else: break
            p, ms, _ = startup(best or 100e-6, load, k); print(f'   {nm:28} soft start {kn:8} up to {best*1e6:6.0f} uF, {p:.2f} A peak, {ms:.0f} ms')
    print('B. Load step while running. Largest extra current that passes (limiter at its lowest limit)')
    print('   running load | Jetson capacitor | step length | passes, 1.8 us | passes, 0.9 us')
    for base in (2.0, 4.0, 5.4):
        for c in (47e-6, 220e-6, 1000e-6):
            for dur in (10e-6, 100e-6, 1e-3):
                out = []
                for resp in (1.8e-6, .9e-6):
                    lo, hi = 0.0, 40.0
                    for _ in range(9):
                        m = (lo+hi)/2; lo, hi = (m, hi) if step(c, base, m, dur, resp) else (lo, m)
                    out.append(lo)
                print(f'   {base:4.1f} A        | {c*1e6:6.0f} uF        | {dur*1e6:6.0f} us   | {out[0]:5.1f} A        | {out[1]:5.1f} A')
    for c in (1e-6, 10e-6, 100e-6): print(f'C. Plugging a {c*1e6:.0f} uF device into the live port: about {VS/math.hypot(.015+.02, 2*math.sqrt(.5e-6/c)/2):.0f} A peak in the cable -> the limiter cuts off, then starts it softly')
if __name__ == '__main__': main()
