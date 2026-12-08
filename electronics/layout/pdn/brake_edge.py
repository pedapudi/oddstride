#!/usr/bin/env python3
"""Brake chopper switching edges in ngspice, with the fitted parts around Q_CHOP.

Question (owner, 2026-12-08: "I don't understand why you wouldn't just populate it and use a more commodity 100V part
though"): can Q_CHOP be the board's own 100 V HYG015N10NS1TA in place of the 150 V IPT025N15NM6?

The circuit, as fitted:
  bus (the rail at its brake-time peak) -> L_BRAKE_FEED 1.5 uH -> BRAKE_POS, held by the ten 22 uF brake polymers
  (176 uF at -20 %, 3 mohm and 5 nH as a bank) and locally by C_BRAKE_HF_1/2 (2 x 4.7 uF 100 V X7R 1210; about
  2 uF each left at 60 V, 3 mohm, 1 nH each)
  BRAKE_POS -> external dump load 2.09 ohm (2.2 ohm - 5 %) and 5 uH -> BRAKE_DRAIN
  D_BRAKE_FREEWHEEL, MBRB30150CT, both halves: BRAKE_DRAIN (anodes) -> BRAKE_POS (cathode)
  Q_CHOP drain on BRAKE_DRAIN, source on ground; R_BRAKE_SNUB 10 ohm + C_BRAKE_SNUB 1 nF across it (2 nH)
  gate: UCC27517 (0.7 ohm sink, 2 ohm source, 10 ns edges, 14.3 V) -> R_CHOP_G -> the transistor's own gate resistance
The commutation loop (HF capacitors, diode, transistor, ground return) is one series inductance between the
transistor's source pin and the capacitors' ground; the driver returns at the source pin, so only the package's 1 nH
is common to the gate loop (5 nH of gate loop besides). Board estimate: 10 nH (F.Cu over the In1 ground at 0.19 mm, about 35 mm
of 6-9 mm wide path: 1.4 nH; the diode's D2PAK leads and bond wires about 5-7 nH; TOLL about 1 nH; the two 1210 caps
and vias about 1 nH). report-4.md's routed-loop estimate, 27.1 nH, is the pessimistic case.

Transistors (VDMOS, datasheet values; capacitance-voltage shapes are estimates fitted to the one tabulated point):
  HYG015N10NS1TA (Huayi sheet): Vth 2-4 V (3 typ), 1.5 mohm max, Rg 1.3 ohm, Ciss 12.3 nF, Coss 5.12 nF and Crss
    250 pF at 25 V, Qg 205 nC, Qgs 60 nC, Qgd 50 nC at 80 V, BVDSS 100 V, EAS 718 mJ.
  IPT025N15NM6 (LCSC summary): Vth 3.5 V, 2.5 mohm, Ciss 7.5 nF, Coss 2.3 nF, Crss 25 pF, Qg 105 nC; Rg 1.59 ohm.
The diode is the sim.py DX shape, two halves, with an estimated 1.2 nF junction at 0 V.

Reports the worst drain-source peak at the die, the diode reverse peak at turn-on, and the turn-off and turn-on
energies (integrated V x I), for each transistor, loop and gate resistor.
usage: brake_edge.py [--json OUT]   (sim.py reads tools/out/pdn/brake-edge.json, the default)
"""
import argparse, ctypes as C, json, math, sys
from pathlib import Path

RAIL = 61.4        # V, highest rail at the brake in sim.py (61.37 V, main switch off, 13.5 A back)
R_DUMP, L_DUMP = 2.2 * .95, 5e-6
FETS = {
    'HYG015N10NS1TA': dict(model='VDMOS(nchan Vto=3.0 Kp=50 Rd=0.9m Rs=0.4m Cgs=12n Cgdmax=2n Cgdmin=0.15n '
                                 'Cjo=27.7n Vj=0.8 m=0.5 Is=1e-12 Rb=1m Lambda=0.001)', rg=1.3, vmax=100),
    'IPT025N15NM6': dict(model='VDMOS(nchan Vto=3.5 Kp=100 Rd=1.6m Rs=0.6m Cgs=7.5n Cgdmax=1.5n Cgdmin=0.025n '
                               'Cjo=22.5n Vj=0.8 m=0.5 Is=1e-12 Rb=1m Lambda=0.001)', rg=1.59, vmax=150),
}

L = C.CDLL('libngspice.so.0')
class V(C.Structure): _fields_ = [('n', C.c_char_p), ('t', C.c_int), ('f', C.c_short), ('r', C.POINTER(C.c_double)),
                                  ('c', C.c_void_p), ('l', C.c_int)]
L.ngGet_Vec_Info.restype = C.POINTER(V); out = []
F = C.CFUNCTYPE(C.c_int, C.c_char_p, C.c_int, C.c_void_p); X = C.CFUNCTYPE(C.c_int, C.c_int, C.c_bool, C.c_bool, C.c_int, C.c_void_p)
_pr = F(lambda s, i, u: (out.append(s.decode(errors='replace')), 0)[1]); _st = F(lambda s, i, u: 0); _ex = X(lambda *a: 0)
L.ngSpice_Init(_pr, _st, _ex, None, None, None, None)


def run(net):
    out.clear(); ls = net.strip().split('\n'); a = (C.c_char_p * (len(ls) + 1))(*[x.encode() for x in ls], None)
    assert L.ngSpice_Circ(a) == 0, out[-6:]
    L.ngSpice_Command(b'run')
    err = [o for o in out if 'Timestep too small' in o or 'aborted' in o or o.startswith('stderr Error:')]
    if err: raise RuntimeError(err[0])


def vec(n):
    p = L.ngGet_Vec_Info(n.encode()); v = p.contents; return [v.r[i] for i in range(v.l)]


def edge(fet, loop, rgate):
    f = FETS[fet]; i0 = RAIL / R_DUMP
    run(f"""brake edge
VB bus 0 {RAIL}
RF bus bf 4m
LF bf pos 1.5u
CH1 pos h1 2u
RH1 h1 h1b 3m
LH1 h1b 0 1n
CH2 pos h2 2u
RH2 h2 h2b 3m
LH2 h2b 0 1n
CB pos b1 176u
RB b1 b2 3m
LB b2 0 5n
RD pos dl {R_DUMP}
LD dl drn {L_DUMP}
DF drn pos DX
.model DX D(Is=2e-5 N=1.25 Rs=8m Cjo=1.2n Vj=0.5 M=0.5 BV=150)
VI drn dd 0
M1 dd gi si si MQ
LSP si src 1n
.model MQ {f['model']}
LS src 0 {loop}
RSN dd sm 10
LSN sm sm2 2n
CSN sm2 src 1n
VG drv src PWL(0 14.3 1u 14.3 1.01u 0 6u 0 6.01u 14.3 12u 14.3)
RG drv g1 {rgate + f['rg'] + .7}
LG g1 gi 5n
.options reltol=1e-3 gmin=1e-9 abstol=1e-8 chgtol=1e-12
.tran 0.1n 12u 0 0.5n
.end""")
    t, vd, vs, vp, vdr, id_ = (vec(n) for n in ('time', 'dd', 'src', 'pos', 'drn', 'i(vi)'))
    L.ngSpice_Command(b'destroy all'); L.ngSpice_Command(b'remcirc')
    vds = [a - b for a, b in zip(vd, vs)]
    p = [a * b for a, b in zip(vds, id_)]
    def energy(t0, t1):
        return sum((p[k] + p[k - 1]) / 2 * (t[k] - t[k - 1]) for k in range(1, len(t)) if t0 <= t[k] <= t1)
    off = [k for k in range(len(t)) if 1e-6 <= t[k] <= 5e-6]
    on = [k for k in range(len(t)) if 6e-6 <= t[k] <= 11e-6]
    return dict(fet=fet, loop_nH=round(loop * 1e9, 1), r_chop_g=rgate, peak_vds=round(max(vds[k] for k in off), 2),
                diode_reverse=round(max(vp[k] - vdr[k] for k in on), 2),
                e_off_uJ=round(energy(1e-6, 5e-6) * 1e6, 1), e_on_uJ=round(energy(6e-6, 11e-6) * 1e6, 1),
                current_a=round(i0, 1), rating_v=f['vmax'])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--json', default=str(Path(__file__).resolve().parents[2] / 'tools/out/pdn/brake-edge.json')); a = ap.parse_args()
    res = []
    for fet in FETS:
        for loop in (10e-9, 27.1e-9):
            for rg in (10, 20, 47):
                r = edge(fet, loop, rg); res.append(r)
                print(f"{fet:15s} loop {r['loop_nH']:5.1f} nH  R_CHOP_G {rg:3d} ohm: drain peak {r['peak_vds']:6.2f} V "
                      f"({r['peak_vds'] / r['rating_v'] * 100:4.1f} % of {r['rating_v']} V), diode reverse {r['diode_reverse']:6.2f} V, "
                      f"E_off {r['e_off_uJ']:6.1f} uJ, E_on {r['e_on_uJ']:6.1f} uJ", flush=True)
    if a.json: open(a.json, 'w').write(json.dumps(dict(rail_v=RAIL, cases=res), indent=1) + '\n')


if __name__ == '__main__':
    main()
