#!/usr/bin/env python3
"""CAN edge simulation for the D74 leg chains (uses libngspice). Each isolated bus leaves this board on its own header (J_CAN_BUS_k, GH3: H, open, L) and
runs as one chain through the motors of a leg; each motor hangs on a short stub (a Y harness or the motor's own wiring); the 240 ohm far end sits
at the last motor. Same sender, line, chip and choke model as sim_can.py; limits 100 ns at 5 Mbit/s, 300 ns at 2 Mbit/s, 600 ns at 1 Mbit/s
(60 % of a bit, as at 2 Mbit/s). Motors are spread evenly along the leg. Joined buses meet on this board, so a joined bus is a star of chains.
Required: every leg 4 m or less, 3 or 5 motors, stubs 0.1 m, in every join setting (the supervisor alone and three joined use the 220 ohm
spare end on this board). Shown, not required: one old motor with a fixed 240 ohm (early RS02 and RS03) in a chain.
Not modelled: cable loss (it would damp the ringing), measured motor capacitance (50 pF taken), chip delays.
Run: python3 sim_chain.py            (exits 1 if a required case fails)
     python3 sim_chain.py MOTORS STUB_M LEG_M[,LEG_M...]   (prints the cases at other lengths)"""
import csv, ctypes as C, re, sys
from pathlib import Path
LG = Path(__file__).resolve().parent
P = {p['ref']: p for p in csv.DictReader(open(LG/'parts.csv'))}
val = lambda r: float(re.match(r'[\d.]+', P[r]['value'])[0])
NEAR = 1/(1/val('R_CAN_TERM_1')+1/val('R_CAN_TERMB_1')); STAR = val('R_CAN_JOINTERM_12'); SP = val('R_CAN_SPARE_12'); FAR = 240.; MPF = 50.
LEG, STUB = 4.0, 0.1
L = C.CDLL('libngspice.so.0'); out = []
class V(C.Structure): _fields_ = [('n', C.c_char_p), ('t', C.c_int), ('f', C.c_short), ('r', C.POINTER(C.c_double)), ('c', C.c_void_p), ('l', C.c_int)]
L.ngGet_Vec_Info.restype = C.POINTER(V)
F = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p); X = C.CFUNCTYPE(C.c_int, C.c_int, C.c_bool, C.c_bool, C.c_int, C.c_void_p)
cb = (F(lambda s, i, u: (out.append(s), 0)[1]), F(lambda s, i, u: 0), X(lambda *a: 0)); L.ngSpice_Init(*cb, None, None, None, None)
def vec(n): v = L.ngGet_Vec_Info(n.encode())[0]; return [v.r[i] for i in range(v.l)]
K = [0]
def line(n, a, b, m):   # 120 ohm, 5 ns/m, 8 sections
    K[0] += 1; k = K[0]; x = a; seg = m*5
    for q in range(8): y = b if q == 7 else f'{b}q{k}_{q}'; n += [f'LT{k}q{q} {x} {y} {seg*120/8}n IC=0', f'CT{k}q{q} {y} 0 {seg/120/8*1e3}p']; x = y
def run(legs, near, star, drive, bit, leg, motors, stub, old=None):
    n = ['x', f'VG g 0 PULSE(1 0 {bit}n 30n 30n 1 2)', 'RG g 0 1k', 'BD 0 dr I=V(g)*(3.4-V(dr))/40', 'RD dr 0 30k']; nodes = ['dr']; K[0] = 0
    for i in range(legs):
        n += [f'LC{i} c{i} b{i} 100n IC=0', f'RLC{i} c{i} b{i} 2k', f'CC{i} c{i} 0 100p', f'CB{i} b{i} 0 30p']
        if near: n += [f'RN{i} b{i} 0 {near}']
        if legs > 1: n += [f'RJ{i} b{i} star 20m']
        nodes.append(f'c{i}'); prev = f'b{i}'
        for o in range(motors):
            t = f't{i}_{o}'; line(n, prev, t, leg/motors); n += [f'CO{i}_{o} {t} 0 5p']; prev = t
            m = f'm{i}_{o}'; line(n, t, m, stub); n += [f'CM{i}_{o} {m} 0 {MPF}p']; nodes.append(m)
            if i == 0 and o == old: n += [f'ROLD {m} 0 240']
        n += [f'RF{i} m{i}_{motors-1} 0 {FAR}']
    if legs == 1 and star: n += ['RJ0 b0 star 20m']
    if legs > 1 or star: n += ['CS star 0 100p'] + ([f'RS star 0 {star}'] if star else [])
    at = {'near': 'c0', 'star': 'star'}.get(drive, f'm0_{drive}')
    n += [f'RW dr {at} 0.01', f'.tran 0.2n {bit+1800}n 0 0.5n', '.end']
    arr = (C.c_char_p*(len(n)+1))(*[x.encode() for x in n], None); out.clear(); assert L.ngSpice_Circ(arr) == 0, out[-4:]
    L.ngSpice_Command(b'run'); t = vec('time'); worst = 0; amp = 9
    for q in set(nodes):
        v = vec('V('+q+')'); late = [x for x, y in zip(t, v) if x > bit*1e-9 and y > .5]; worst = max(worst, (late[-1] if late else 0)-bit*1e-9)
        hold = [y for x, y in zip(t, v) if bit*.7e-9 < x < bit*1e-9]; amp = min(amp, min(hold))
    L.ngSpice_Command(b'destroy all'); return worst*1e9, amp
def case(legs, near, star, bit, leg, motors, stub, old=None):
    ws = [run(legs, near, star, d, bit, leg, motors, stub, old) for d in ['near']+(['star'] if legs > 1 or star else [])+[0, motors-1]]
    return max(x[0] for x in ws), min(x[1] for x in ws)
REQ = [('5 Mbit/s, separate', 1, NEAR, 0, 200, 100), ('2 Mbit/s, separate', 1, NEAR, 0, 500, 300), ('2 Mbit/s, pair joined', 2, 0, STAR, 500, 300),
       ('2 Mbit/s, all four joined', 4, 0, 0, 500, 300), ('1 Mbit/s, separate', 1, NEAR, 0, 1000, 600), ('1 Mbit/s, all four joined', 4, 0, 0, 1000, 600),
       ('2 Mbit/s, supervisor on one bus, pair end and spare end', 1, 0, 1/(1/STAR+1/SP), 500, 300), ('2 Mbit/s, three joined, spare end', 3, 0, SP, 500, 300)]
INFO = [('5 Mbit/s, separate, one old 240 ohm motor first in the chain', 1, NEAR, 0, 200, 100, 0), ('2 Mbit/s, all four joined, one old 240 ohm motor first in the chain', 4, 0, 0, 500, 300, 0),
        ('2 Mbit/s, supervisor on one bus with its spare end, one old 240 ohm motor first in the chain', 1, 0, 1/(1/STAR+1/SP), 500, 300, 0)]
if len(sys.argv) > 3:
    motors, stub = int(sys.argv[1]), float(sys.argv[2])
    for nm, legs, near, star, bit, lim in REQ:
        print(f'{motors} motors, stub {stub} m, {nm} (limit {lim} ns): ' + '; '.join(f'{leg} m {w:.0f} ns' + ('' if w < lim and a > .9 else ' FAIL') for leg in (float(x) for x in sys.argv[3].split(',')) for w, a in [case(legs, near, star, bit, leg, motors, stub)]), flush=True)
    sys.exit(0)
bad = 0
for motors in (3, 5):
    for nm, legs, near, star, bit, lim in REQ:
        w, a = case(legs, near, star, bit, LEG, motors, STUB); good = w < lim and a > .9; bad += not good
        print(f'required  {motors} motors a leg, {LEG} m, stubs {STUB} m, {nm}: {w:.0f} ns, limit {lim} ns, {a:.2f} V  {"ok" if good else "FAIL"}', flush=True)
for nm, legs, near, star, bit, lim, old in INFO:
    w, a = case(legs, near, star, bit, LEG, 3, STUB, old)
    print(f'shown     3 motors a leg, {LEG} m, {nm}: {w:.0f} ns, limit {lim} ns, {a:.2f} V  {"within" if w < lim and a > .9 else "OVER"}', flush=True)
print('RESULT', 'pass' if not bad else f'{bad} FAILED'); sys.exit(bad > 0)
