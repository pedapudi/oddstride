#!/usr/bin/env python3
"""CAN edge simulation for every way of joining the motor buses (uses libngspice). Run: python3 sim_can.py

Model: one sender (3.4 V behind 40 ohm, 2.0 V into 60 ohm, 30 ns to let go), 120 ohm line at 5 ns per metre (LC sections of 62 mm), legs of 4 m (the D74 chain limit) with three
or five motors on a daisy chain (50 pF each, or the second option, STUB metres of stub), 100 pF at each chip, the choke as 100 nH leakage. Resistors come from parts.csv.
Result: time after the sender lets go until the bus stays below 0.5 V at every node. Motors hold no resistor (D36).
Not modelled: real cable, chip delays, two outlets used on one bus. Options: python3 sim_can.py [stub metres] [motor pF]."""
import csv, ctypes as C, math, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
P = {p['ref']: p for p in csv.DictReader(open(HERE/'parts.csv'))}
val = lambda r: float(re.match(r'[\d.]+', P[r]['value'])[0])
NEAR = 1/(1/val('R_CAN_TERM_1')+1/val('R_CAN_TERMB_1')); STAR = val('R_CAN_JOINTERM_12'); SP = val('R_CAN_SPARE_12'); FAR = 240.
STUB = float(sys.argv[1]) if len(sys.argv) > 1 else .05; MOTOR_PF = float(sys.argv[2]) if len(sys.argv) > 2 else 50.
L = C.CDLL('libngspice.so.0'); out = []
class V(C.Structure): _fields_ = [('n', C.c_char_p), ('t', C.c_int), ('f', C.c_short), ('r', C.POINTER(C.c_double)), ('c', C.c_void_p), ('l', C.c_int)]
L.ngGet_Vec_Info.restype = C.POINTER(V)
F = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p); S = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p); X = C.CFUNCTYPE(C.c_int, C.c_int, C.c_bool, C.c_bool, C.c_int, C.c_void_p)
cb = (F(lambda s, i, u: (out.append(s), 0)[1]), S(lambda s, i, u: 0), X(lambda *a: 0)); L.ngSpice_Init(*cb, None, None, None, None)
def vec(n): v = L.ngGet_Vec_Info(n.encode())[0]; return [v.r[i] for i in range(v.l)]
def run(legs, near, star, far, drive, bit, motors=3, leg=4.0):
    n = ['x', f'VG g 0 PULSE(1 0 {bit}n 30n 30n 1 2)', 'RG g 0 1k', 'BD 0 dr I=V(g)*(3.4-V(dr))/40', 'RD dr 0 30k']
    nodes = ['dr']; k = 0
    # drive = 'near' (module at the board end of leg 0), 'star' (supervisor), or a motor number on leg 0
    for i in range(legs):
        n += [f'LC{i} c{i} b{i} 100n IC=0', f'RLC{i} c{i} b{i} 2k', f'CC{i} c{i} 0 100p', f'CB{i} b{i} 0 30p']
        if near: n += [f'RN{i} b{i} 0 {near}']
        if legs > 1: n += [f'RJ{i} b{i} star 20m']
        a = f'b{i}'; nodes.append(f'c{i}')
        for m in range(motors):
            k += 1; b = f'm{i}_{m}'; seg = leg/motors*5
            x = a
            for q in range(8): y = b if q == 7 else f'{b}q{q}'; n += [f'LT{k}q{q} {x} {y} {seg*120/8}n IC=0', f'CT{k}q{q} {y} 0 {seg/120/8*1e3}p']; x = y
            n += [f'LS{k} {b} {b}s {STUB*600}n IC=0', f'RLS{k} {b} {b}s 500', f'CM{k} {b}s 0 {MOTOR_PF+STUB*41.7}p']; nodes.append(b+'s'); a = b
        n += [f'RF{i} {a} 0 {far[i] if far[i] else 1e6}']
    if legs == 1 and star: n += [f'RJ0 b0 star 20m']
    if legs > 1 or star: n += ['CS star 0 100p'] + ([f'RS star 0 {star}'] if star else [])
    at = {'near': 'c0', 'star': 'star'}.get(drive, f'm0_{drive}s')
    n += [f'RW dr {at} 0.01', f'.tran 0.2n {bit+900}n 0 0.5n', '.end']
    n = [x for x in n]; arr = (C.c_char_p*(len(n)+1))(*[x.encode() for x in n], None); out.clear()
    assert L.ngSpice_Circ(arr) == 0, out[-4:]
    L.ngSpice_Command(b'run'); t = vec('time'); worst = 0; amp = 9
    for q in set(nodes):
        v = vec('V('+q+')'); assert len(v) == len(t), q
        late = [x for x, y in zip(t, v) if x > bit*1e-9 and y > .5]; worst = max(worst, (late[-1] if late else 0)-bit*1e-9)
        hold = [y for x, y in zip(t, v) if bit*.7e-9 < x < bit*1e-9]; amp = min(amp, min(hold))
    L.ngSpice_Command(b'destroy all')
    return worst*1e9, amp
F120, F240 = 120., FAR
CASES = [('plain CAN: 120 ohm both ends', 1, 120, 0, [120], 200, 'base'), ('four controllers, separate', 1, NEAR, 0, [F240], 200, 5),
         ('pair joined', 2, 0, STAR, [F240]*2, 500, 2), ('all four joined', 4, 0, 0, [F240]*4, 500, 2),
         ('G8 supervisor on one bus, spare end on this board', 1, 0, 1/(1/STAR+1/SP), [F240], 500, 2), ('G8 three joined, spare end on this board', 3, 0, SP, [F240]*3, 500, 2),
         ('three joined, no spare plug (80 ohm)', 3, 0, 0, [F240]*3, 500, 'base'), ('one bus on the supervisor, no spare plug (80 ohm)', 1, 0, STAR, [F240], 500, 'base'),
         ('old scheme: all joined, two far ends removed', 4, 0, 0, [120, 120, 0, 0], 500, 'base')]
bad = 0
for M in (3, 5):
    for nm, legs, near, star, far, bit, rate in CASES:
        for d in (['near']+(['star'] if legs > 1 or star else [])+list(range(M))):
            w, a = run(legs, near, star, far, d, bit, motors=M)
            lim = {5: 100, 2: 300, 'base': 1e9}[rate]   # half a bit at 5 Mbit/s; 60% of a bit at 2 Mbit/s
            good = w < lim and a > .9; bad += (not good and rate != 'base')
            print(f"{('ok  ' if good else 'FAIL') if rate != 'base' else 'ref '} {nm}, {M} motors a bus, sender {d}: below 0.5 V after {w:.0f} ns"+('' if rate == 'base' else f' (limit {lim} at {rate} Mbit/s)')+f', lowest high level {a:.2f} V')
print('RESULT', 'pass' if not bad else f'{bad} FAILED'); sys.exit(bad > 0)
