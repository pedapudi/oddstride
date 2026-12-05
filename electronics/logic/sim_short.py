#!/usr/bin/env python3
"""Simulates a dead short on the 12 V wiring and shows the current the 12 V supply sees. Run: python3 sim_short.py

Question: does the Jetson limiter (TPS259814A) cut off before the supply (Murata MPQ0125V3NBC) passes the 26 A where it may shut off?
Model: 12.24 V supply behind a series R and L, 528 uF (-20 %) at its output, cable R and L, this board's input capacitors,
the limiter as a switch that opens after its response time, then the short's own R and L.
Datasheet (SLVSGG6D 6.5, 6.6): limit 5.73 to 7.02 A with our resistors; fast trip 170 to 242 % of it; 640 ns response is TYPICAL, no maximum is given.
Assumed, not measured: cable, short, and how fast the supply's own regulator answers (its L). The supply counts as shut off the moment it passes 26 A;
its real trip time is not published. Copper, part saturation and the diode clamp are left out."""
import itertools, sys
VS, COUT, ESR, CIN, TRIP, DT = 12.24, 528e-6*.8, .006, 25e-6, 26.0, 4e-9   # CIN: 80 uF of ceramics at about a third of their value at 12 V
SLOW = float(sys.argv[sys.argv.index('--slow')+1]) if '--slow' in sys.argv else 1.0   # for testing the checker: makes the limiter slower
def run(lcab, rcab, lsh, rsh, board, other, resp, trip, lsup, closed=True, tmax=60e-6):
    """peak supply current, peak limiter current. board: other load on this board; other: fans and USB-C, straight from the supply"""
    vc = VS-.004*(board+other); vin = vc-rcab*board; isrc, icab, ish = board+other, board, 0.0
    t = 0.0; over = None; opened = None; pk = pkl = 0.0
    while t < tmax:
        vout = vc+ESR*(isrc-icab-other)
        isrc += (VS-vout-.004*isrc)/lsup*DT
        vc += (isrc-icab-other)/COUT*DT
        icab += (vout-vin-icab*rcab)/lcab*DT
        vin += (icab-board-ish)/CIN*DT
        if opened is None:
            ish += (vin-ish*rsh)/lsh*DT; pkl = max(pkl, ish)
            if closed:
                if over is None and ish > trip: over = t
                if over is not None and t-over >= resp: opened = t
        else: ish = 0.0
        pk = max(pk, isrc); t += DT
    return pk, pkl
# Required: the limiter answers in its datasheet time (a typical figure; none else is published). Such a case must stay under 26 A, or the run exits with an error.
# Exploratory: a guessed answer three times slower. Reported, never counted as a pass. A short before the limiter is exploratory too: nothing can open it.
def status(cases): return 1 if any(k == 'required' and pk >= TRIP for k, _, pk in cases) else 0
def main():
    print('A. Dead short on the Jetson output (after the limiter). Highest current the supply sees; 26 A may shut it off')
    print('   other load | limiter response | supply answers slowly (10 uH) | supply answers fast (2 uH)')
    cases = []
    for board, other, nm in ((1, 0, '1 A (idle robot)'), (6.5, 2, '8.5 A (typical)'), (6.5, 12.0, '18.5 A (everything at maximum)')):
        for resp, rn, kind in ((.64e-6*SLOW, 'typical 0.64 us', 'required'), (1.92e-6*SLOW, 'three times typical', 'exploratory')):
            out = []
            for lsup in (10e-6, 2e-6):
                pk = max(run(lc, rc, ls, rs, board, other, resp, tr, lsup)[0] for lc, rc in ((.25e-6, .006), (.6e-6, .012)) for ls, rs in itertools.product((.05e-6, .2e-6, 1e-6), (.002, .02, .1)) for tr in (6.97*1.7, 7.02*2.42))
                cases.append((kind, f'Jetson, {nm}', pk)); out.append(f'{pk:5.1f} A {"stays on" if pk < TRIP else "MAY SHUT OFF"}')
            print(f'   {nm:28} | {rn:19} | {out[0]:24} | {out[1]}')
    i2t = max(run(.25e-6, .006, ls, rs, 6.5, 12.0, 1.92e-6, 7.02*2.42, 2e-6)[1]**2*(1.92e-6+.5e-6) for ls, rs in itertools.product((.05e-6, .2e-6, 1e-6), (.002, .02, .1)))
    print(f'   Backup fuse F_ORIN (limit 26.5 A2s, the old Nano2 melting figure, kept: the 10 A ATO blade figure is not read): one such short puts at most {i2t:.3f} A2s through it. A 10000 uF Jetson dumping back into a shorted 12 V rail: at most {.5*10000e-6*VS**2/.040:.1f} A2s')
    print('A2. Dead short on the 12 V screw terminal, behind its TPS259470A (limit 0.54 to 0.76 A, trips above twice that in 0.5 us typical; no maximum given)')
    for board, other, nm in ((1, 0, '1 A (idle robot)'), (6.5, 2, '8.5 A (typical)'), (12.8, 11.2, '24 A (everything else at maximum)')):
        for resp, rn, kind in ((.5e-6*SLOW, 'typical 0.5 us', 'required'), (1.5e-6*SLOW, 'three times typical', 'exploratory')):
            out = []
            for lsup in (10e-6, 2e-6):
                pk = max(run(lc, rc, ls, rs, board, other, resp, .76*2.01, lsup)[0] for lc, rc in ((.25e-6, .006), (.6e-6, .012)) for ls, rs in itertools.product((.1e-6, .5e-6, 1.5e-6), (.01, .03, .1)))
                cases.append((kind, f'12 V terminal, {nm}', pk)); out.append(f'{pk:5.1f} A {"stays on" if pk < TRIP else "MAY SHUT OFF"}')
            print(f'   {nm:34} | {rn:19} | {out[0]:24} | {out[1]}')
    pk, _ = run(.25e-6, .006, .2e-6, .01, 1, 0, 1, 1, 10e-6, closed=False, tmax=200e-6)
    print(f'B. Short on the 12 V input of this board, before the limiter: nothing opens it. Supply passes 26 A within microseconds (model: {pk:.0f} A) -> shuts off and stays off')
    for k in ('required', 'exploratory'):
        q = [c for c in cases if c[0] == k]; over = [c for c in q if c[2] >= TRIP]; print(f'{k}: {len(q)} cases, {len(over)} over 26 A'+(' (not a pass; OPEN for the bench)' if over and k == 'exploratory' else '')+''.join(f'; {c[1]} {c[2]:.1f} A' for c in over))
    if i2t >= 26.5: cases.append(('required', 'fuse F_ORIN melts', 99.0))
    return status(cases)
if __name__ == '__main__': sys.exit(main())
