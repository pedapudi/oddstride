#!/usr/bin/env python3
"""Motor core after the Neon pin-by-pin review (2026-12-09; reviews/neon-pinreview/REVIEW-pdn.md R1a, R2, R4b).

Value-only change (same 0603 land, no copper change):
    C_REF      100 nF X7R (CC0603KRX7R9BB104) -> 1 uF 50 V X5R (CL10A105KB8NNNC, C15849, Basic). The REF3425 is stable
               with 0.1 to 10 uF on OUT (SBAS804G 6.5, ZHCSGP2A 7.3); 100 nF -10 % X7R falls below 0.1 uF.

New parts (both types already on this board, so no new order line):
    D_ID_IN    BAT46W (C7420332, SOD-123, Preferred, as D_PCH_OUT): anode ID_GND, cathode VBAT_RAW. TI's D1 in
               LM5050-1 SNVS629F Figure 31 (p.20): with the battery reversed it carries C_ID_VS's charge (58.8 V /
               100 ohm = 0.59 A, 10 us, 5.9 uC) and the IC's bias current (about 3 mA) from the IC ground to IN, around
               the IC. The SS210 (SMA) asked for does not fit: its courtyard (7.1 x 3.6 mm) cannot clear Q_ID_2's
               courtyard (to y 80.55), Q_PR's (from x 70.53) and the LM5050 IN track (y 83.04) at once, and no other
               site joins VBAT_RAW and ID_GND without moving parts or cutting the VBAT_RAW pours. BAT46W: 100 V (above
               the 96.8 V input clamp; a 60 V part would break down on plug-in peaks into ID_GND), IFSM 0.75 A for
               8.3 ms against the 10 us pulse, IFRM 0.35 A, VF 0.45 V at 10 mA (the bias current), 1.0 V at 250 mA; IR
               2 uA at 75 V, which matters for the always-on drain (SS210: 0.3 mA at 100 V).
               Placed on the VBAT_RAW pour's east edge beside the LM5050: cathode on the F.Cu VBAT_RAW pour, anode by a
               via and an In4 run to the ID_GND via at U_IDEAL_DIODE pin 3. The four pour stitching vias at and beside
               the cathode pad go, so no open via sits in a solder joint.
    D_VCHOP_EB 1N4148W (C81598, SOD-123): anode VCHOP (Q_VCHOP emitter), cathode VCHOP_Z (base). Holds the BCP56-16's
               emitter-base reverse voltage near 0.7 V (V_EBO 5 V) when VBUS collapses faster than C_VCHOP. West of
               R_VZ2's base end: cathode into the VCHOP_Z track at x 22.2, anode to the emitter pad. VCHOP_Z's diagonal
               to its via at (24.2, 46.8) becomes a vertical and a horizontal, to clear the anode pad.

usage (from electronics/): tools/.venv/bin/python layout/pdn/neon_pinreview.py [--adopt]
  Builds tools/out/pdn/finish-work/pdn.kicad_pcb from the committed board (boards_finish.add_parts), refills and runs
  DRC with parity; --adopt then keeps the previous board in tools/out/pdn/superseded/before-neon-pinreview/.
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(E / 'layout'), str(HERE)]
import boards_finish as bf
from common import Contract, pcb, dump
from finish_pdn import Copper

bf.SRC['pdn'] = E / 'pdn'
TAG = 'neon-pinreview'
mm, nm = pcb.ToMM, pcb.FromMM
FALLBACK = {'BAT46W': 'Fallback (JLC catalog 2026-12-07, not in PARTS-ALTERNATIVES.csv): C83152 BAT46W-7-F (Extended, 29,538 in stock; same SOD-123 land, 100 V; drop-in)',
            '1N4148W': 'Fallback (PARTS-ALTERNATIVES.csv): C917030 1N4148W (Extended, 1,483,281 in stock; 1N4148W other maker: same SOD-123)'}
PARTS = [
    dict(ref='D_ID_IN', value='BAT46W 100V Schottky', mpn='BAT46W', lcsc='C7420332', footprint='Diode_SMD:D_SOD-123',
         subsystem='BATIN', populate='1', class_='Preferred',
         notes='LM5050 GND-to-IN Schottky, TI D1 (SNVS629F Fig. 31 p.20): carries the reversed-battery charge pulse '
               '(0.59 A, 10 us; IFSM 0.75 A at 8.3 ms) and the IC bias current around the IC. 100 V for the 96.8 V input '
               'clamp; IR 2 uA at 75 V counts in G9. SOD-123 because an SMA SS210 has no site here (Neon pin review R1a). '
               + FALLBACK['BAT46W']),
    dict(ref='D_VCHOP_EB', value='1N4148W', mpn='1N4148W', lcsc='C81598', footprint='Diode_SMD:D_SOD-123', subsystem='CHOPPER',
         populate='1', class_='Basic',
         notes='Q_VCHOP emitter-base clamp: holds V_EB near 0.7 V (BCP56-16 V_EBO 5 V) when VBUS collapses faster than '
               'C_VCHOP on a loaded E-stop or trip; peak about 0.1 A. ' + FALLBACK['1N4148W']),
]
PINS = [('D_ID_IN', '1', 'K', 'VBAT_RAW'), ('D_ID_IN', '2', 'A', 'ID_GND'),
        ('D_VCHOP_EB', '1', 'K', 'VCHOP_Z'), ('D_VCHOP_EB', '2', 'A', 'VCHOP')]
# Centre and rotation: rotation 0 puts pad 1 (cathode) west.
PLACES = [('D_ID_IN', 67.8, 81.9, 0), ('D_VCHOP_EB', 21.35, 45.13, 0)]
# VBAT_RAW stitching vias on or within 0.05 mm of D_ID_IN's cathode pad (65.7-66.6 x 81.3-82.5 mm).
DROP_VIAS = [(x, y) for x in (65.95, 66.95) for y in (81.65, 82.65)]
# VCHOP_Z diagonal that passes 0.06 mm from D_VCHOP_EB's anode pad.
DROP_TRACKS = [('VCHOP_Z', 'F.Cu', (22.2, 45.6), (23.4, 46.8))]
C_REF_NEW = dict(value='1uF 50V X5R', mpn='CL10A105KB8NNNC', lcsc='C15849', class_='Basic',
                 notes='U_REF output capacitor; the REF3425 is stable with 0.1-10 uF on OUT (ZHCSGP2A 7.3, SBAS804G 6.5). '
                       '1 uF X5R stays 0.65-1.1 uF over tolerance, temperature and 2.5 V bias; 100 nF X7R fell below 0.1 uF '
                       '(Neon pin review R2, 2026-12-09)')


def near(p, q, d=.02): return abs(p[0] - q[0]) < d and abs(p[1] - q[1]) < d


def contract_rows():
    """C_REF value swap, then the new parts and pins (add_parts replaces rows of the same refs, so this reruns)."""
    src = bf.SRC['pdn']; rows = bf.rcsv(src / 'parts.csv'); fields = list(rows[0])
    for r in rows:
        if r['ref'] == 'C_REF':
            r.update({k.rstrip('_'): v for k, v in C_REF_NEW.items()})
    bf.wcsv(src / 'parts.csv', rows, fields)
    return [{k.rstrip('_'): v for k, v in p.items()} for p in PARTS]


def build():
    parts = contract_rows()
    b, path = bf.add_parts('pdn', parts, PINS, PLACES)
    c = Contract(bf.SRC['pdn']); c.out = path.parent
    b.FindFootprintByReference('C_REF').SetValue(c.byref['C_REF']['value'])
    for t in list(b.GetTracks()):
        p = (mm(t.GetPosition().x), mm(t.GetPosition().y))
        if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == 'VBAT_RAW' and any(near(p, q) for q in DROP_VIAS):
            b.RemoveNative(t)
        elif t.Type() != pcb.PCB_VIA_T:
            s, e = (mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))
            for net, layer, a, z in DROP_TRACKS:
                if t.GetNetname() == net and b.GetLayerName(t.GetLayer()) == layer and (
                        (near(s, a) and near(e, z)) or (near(s, z) and near(e, a))):
                    b.RemoveNative(t)
    left = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == 'VBAT_RAW'
            and any(near((mm(t.GetPosition().x), mm(t.GetPosition().y)), q) for q in DROP_VIAS)]
    assert not left, 'stitching vias left under D_ID_IN'
    cu = Copper(c, b); at = cu.at
    # D_ID_IN anode: a via north of the pad, clear of DONE on B.Cu (x 68.35) and R_PR_E, then In4 straight to the
    # ID_GND via beside U_IDEAL_DIODE pin 3 (In3 is crossed by five signal runs here; In1 and In2 stay whole).
    va = (69.45, 80.15)
    cu.via('ID_GND', va)
    cu.track('ID_GND', 0, [at('D_ID_IN', 2), va])
    cu.track('ID_GND', 4, [va, (75.45, 78.95)])
    # D_VCHOP_EB: cathode east into the VCHOP_Z run at x 22.2; anode east to Q_VCHOP's emitter pad.
    cu.track('VCHOP_Z', 0, [(22.2, 45.6), (22.2, 46.8), (23.4, 46.8)])
    cu.track('VCHOP_Z', 0, [at('D_VCHOP_EB', 1), (22.2, 45.13)])
    cu.track('VCHOP', 0, [at('D_VCHOP_EB', 2), at('Q_VCHOP', 3)])
    return bf.save(b, path)


def adopt():
    bf.adopt('pdn', TAG)
    c = Contract(bf.SRC['pdn']); m = json.loads(c.manifest.read_text())
    m.update(inputs=c.input_hashes(), parts=len(c.parts), pins=len(c.pins), nets=len(c.nets)); dump(c.manifest, m)
    out = E / 'tools/out/pdn'   # adopt() ran DRC on the work board it copied; keep that report as the board's
    (out / 'checks-drc.json').write_bytes((out / 'finish-work' / 'drc.json').read_bytes())


if __name__ == '__main__':
    adopt() if '--adopt' in sys.argv else build()
