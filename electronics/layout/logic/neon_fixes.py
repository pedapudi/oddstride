#!/usr/bin/env python3
"""Logic-board fixes from the Neon pin-by-pin review (reviews/neon-pinreview/REVIEW-logic.md), 2026-12-09.

R2: an input capacitor at each fan eFuse. TI SLVSFC9C (rev. May 2026) 8.4.1: "For all applications, TI recommends a
    ceramic decoupling capacitor of 0.1 uF or greater between the IN terminal and GND terminal ... closest to the IN
    and GND terminals"; 8.3.1: "Use a low-value ceramic capacitor CIN = 1 uF to absorb the energy and dampen the
    transients", rated at least twice the input voltage. The nearest capacitor on +12V_LOGIC was the bank input
    group about 60 mm south, so a fast trip (2 x ILIM, 5.6-6.2 A, 500 ns) left the IN pin with only that copper's
    inductance against the 100 V/us rising and 10 V/us falling input slew limits (6.1). One 1 uF 50 V X5R 0603
    (CL10A105KB8NNNC, C15849, Basic, already on the board) per eFuse:
      C_FAN1_IN: straight below U_EFUSE_FAN_1's IN pad (pad 1 0.6 mm from it), turned upright so its ground pad sits
        south of the 12 V band that also feeds fan 2; the ground pad joins In1/In4 through a new via and the LED's
        ground drop via beside it.
      C_FAN2_IN: upright below R_FAN2_EN (the only free place south of the IN pad; the J_ARGB pin labels hold the
        ground east of it), its 12 V pad strapped up to the band by
        a 1.2 mm track (the +12V_LOGIC class width), its ground pad on a new via.
    The output Schottky TI also recommends for inductive loads is not fitted here: see logic/CHANGES.md.
R6: a 470 ohm series resistor between U_RGB_BUF's output and J_ARGB DATA, beside the buffer (0603WAF4700T5E, C23179,
    Basic, already on the board). It limits a DATA short, or an unpowered strip's input clamp, to about 10 mA against
    the SN74LV1T34's 25 mA continuous output rating (SCLS743E 6.1). The buffer's Y pin loses its via-in-pad: Y goes
    up on F.Cu to the resistor, the resistor's far pad drops to the existing In2 route by a new via.
    The buffer runs from +5V_SYS, not the LED 5 V: the parts.csv note is corrected.

usage (from electronics/): tools/.venv/bin/python layout/logic/neon_fixes.py [--adopt]
"""
import json, re, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import boards_finish as bf
from boards_finish import pcb, mm, nm, v, track, rcsv, wcsv

BOARD = 'logic'; TAG = 'neon-fixes'
SRC = bf.SRC[BOARD]
C6, R6 = 'Capacitor_SMD:C_0603_1608Metric', 'Resistor_SMD:R_0603_1608Metric'
CIN_NOTE = ('Fan eFuse input capacitor at IN (pin 5) and GND: TI SLVSFC9C 8.4.1 asks for 0.1 uF or more at IN/GND in '
            'every application and 8.3.1 gives CIN = 1 uF rated at least 2x VIN, to absorb the input inductance at a fast '
            'trip (IN slew 100 V/us rising, 10 V/us falling, 6.1). Alternative: CSA0603X5R105K500JT C20070310 (Extended); '
            'TCC0603X5R105M500CT C20539427 (Extended)')
RSER_NOTE = ('ARGB DATA series resistor beside U_RGB_BUF Y: a DATA short to GND or 5 V, or a strip unpowered behind a '
             'tripped F_AUX_5V, draws about 10 mA (TI SCLS743E 6.1: 25 mA continuous); 470 ohm x 100 pF of lead is 47 ns '
             'against the WS2812 400 ns T0H. Alternative: RC0603FR-07470RL C114669 (Extended)')
PARTS = [
    dict(ref='C_FAN1_IN', value='1uF 50V X5R', mpn='CL10A105KB8NNNC', lcsc='C15849', footprint=C6, subsystem='FANS',
         populate='1', notes=CIN_NOTE, **{'class': 'Basic'}),
    dict(ref='C_FAN2_IN', value='1uF 50V X5R', mpn='CL10A105KB8NNNC', lcsc='C15849', footprint=C6, subsystem='FANS',
         populate='1', notes=CIN_NOTE, **{'class': 'Basic'}),
    dict(ref='R_ARGB_DATA', value='470R 1%', mpn='0603WAF4700T5E', lcsc='C23179', footprint=R6, subsystem='RGB',
         populate='1', notes=RSER_NOTE, **{'class': 'Basic'}),
]
Y_NET = 'RGB_BUF_Y'                                   # buffer output, between U_RGB_BUF.4 and R_ARGB_DATA.1
PINS = [('C_FAN1_IN', '1', '1', '+12V_LOGIC'), ('C_FAN1_IN', '2', '2', 'LOGIC_GND'),
        ('C_FAN2_IN', '1', '1', '+12V_LOGIC'), ('C_FAN2_IN', '2', '2', 'LOGIC_GND'),
        ('R_ARGB_DATA', '1', '1', Y_NET), ('R_ARGB_DATA', '2', '2', 'SUP_WS2812_EXT_CHAIN')]
# 0603 pads sit 0.775 mm from the centre; rotation 270 puts pad 1 north, 180 puts pad 1 east (+x).
PLACES = [('C_FAN1_IN', 29.25, 15.35, 270.0),        # pad 1 (29.25, 14.575) under IN (29.14, 11.1-13.5); pad 2 (29.25, 16.125)
          ('C_FAN2_IN', 43.15, 17.25, 270.0),        # pad 1 (43.15, 16.475) under R_FAN2_EN.1 (43.075, 14.9); pad 2 (43.15, 18.025)
          ('R_ARGB_DATA', 55.4, 18.2, 180.0)]        # pad 1 (56.175, 18.2) above U_RGB_BUF.4 (56.15, 20.113); pad 2 (54.625, 18.2)
CLOSE = [dict(ref='C_FAN1_IN', target='U_EFUSE_FAN_1', pad='5', max_mm=3,
              reason='TI SLVSFC9C 8.4.1: input capacitor closest to IN and GND'),
         dict(ref='C_FAN2_IN', target='U_EFUSE_FAN_2', pad='5', max_mm=3,
              reason='TI SLVSFC9C 8.4.1: input capacitor closest to IN and GND; R_FAN2_EN holds the place under IN'),
         dict(ref='R_ARGB_DATA', target='U_RGB_BUF', pad='4', max_mm=2,
              reason='series resistor at the source, so the buffer pin never sees the cable')]
BUF_NOTE_OLD = 'Runs from the LED 5 V.'
BUF_NOTE_NEW = ('Runs from +5V_SYS (bank 1), not the LED 5 V (+5V_AUX behind F_AUX_5V); with the strip unpowered or '
                'F_AUX_5V tripped it drives the strip input clamp through R_ARGB_DATA, about 10 mA.')


def contract_edits():
    rows = rcsv(SRC / 'parts.csv')
    for r in rows:
        if r['ref'] == 'U_RGB_BUF' and BUF_NOTE_OLD in r['notes']: r['notes'] = r['notes'].replace(BUF_NOTE_OLD, BUF_NOTE_NEW)
    wcsv(SRC / 'parts.csv', rows, list(rows[0]))
    rows = rcsv(SRC / 'netlist.csv')
    for r in rows:
        if r['ref'] == 'U_RGB_BUF' and r['pad'] == '4': r['net'] = Y_NET
    wcsv(SRC / 'netlist.csv', rows, list(rows[0]))
    notes = SRC / 'placement_notes.md'; t = notes.read_text()
    anchor = '  {\n   "ref": "C_RGB_BUF",'
    if '"ref": "C_FAN1_IN"' not in t:
        assert t.count(anchor) == 1
        add = ''.join('  {\n' + ',\n'.join(f'   "{k}": {json.dumps(x)}' for k, x in rule.items()) + '\n  },\n' for rule in CLOSE)
        notes.write_text(t.replace(anchor, add + anchor, 1))


def via(b, net, x, y):
    t = pcb.PCB_VIA(b); t.SetPosition(v(x, y)); t.SetWidth(nm(0.6)); t.SetDrill(nm(0.3)); t.SetNet(b.FindNet(net)); b.Add(t)


def edit():
    contract_edits()
    b, path = bf.add_parts(BOARD, PARTS, PINS, PLACES, SRC / 'positions.csv')
    # add_parts names every no-connect spanning two pads of one number name_1, name_2. The eFuses' split corner pads
    # (one pin drawn as two shapes) carried one name on this board, as check.py's pad parity expects, so a pad goes
    # back to the plain name where the board already had it; separate pads such as the XT30 pegs keep _1/_2.
    for f in b.GetFootprints():
        for p in f.Pads():
            m = re.fullmatch(r'(unconnected-\(.*\))_\d+', p.GetNetname())
            if m and b.FindNet(m[1]) is not None: p.SetNet(b.FindNet(m[1]))
    # R2 fan 1: ground pad 2 -> new via south of it, and a strap to the LED_LOGIC_12V ground drop via (30.75, 16.45)
    via(b, 'LOGIC_GND', 29.25, 17.0)
    track(b, 'LOGIC_GND', [(29.25, 16.125), (29.25, 17.0)], 0.4)
    track(b, 'LOGIC_GND', [(29.25, 16.125), (30.75, 16.45)], 0.3)
    # R2 fan 2: 12 V strap from R_FAN2_EN pad 1 (in the band) to pad 1; ground pad 2 -> new via south of it
    track(b, '+12V_LOGIC', [(43.075, 14.9), (43.15, 16.475)], 1.2)   # +12V_LOGIC class minimum
    via(b, 'LOGIC_GND', 42.55, 18.75)                  # west of the J_ARGB 'DATA' label, 1.1 mm from the FAN2_TACH via
    track(b, 'LOGIC_GND', [(43.15, 18.025), (42.55, 18.75)], 0.4)
    # R6: U_RGB_BUF.4 loses its via-in-pad and the In2 dog-leg; Y goes north on F.Cu to R_ARGB_DATA.1, and pad 2 drops
    # to the In2 route by a new via at (53.7, 18.2), which joins the route 45 degrees at (53.065, 18.835).
    chain = b.FindNet('SUP_WS2812_EXT_CHAIN'); gone = 0
    for t in list(b.GetTracks()):
        if t.GetNetCode() != chain.GetNetCode(): continue
        if t.GetClass() == 'PCB_VIA' and abs(mm(t.GetPosition().x) - 56.15) < .01 and abs(mm(t.GetPosition().y) - 20.113) < .01:
            b.Remove(t); gone += 1
        elif t.GetClass() == 'PCB_TRACK' and t.GetLayer() == pcb.In2_Cu:
            ends = {(round(mm(p.x), 3), round(mm(p.y), 3)) for p in (t.GetStart(), t.GetEnd())}
            if ends == {(54.873, 18.835), (56.15, 20.113)}: b.Remove(t); gone += 1
            elif ends == {(48.895, 18.835), (54.873, 18.835)}:
                (t.SetEnd if round(mm(t.GetEnd().x), 3) == 54.873 else t.SetStart)(v(53.065, 18.835)); gone += 1
    assert gone == 3, gone
    track(b, Y_NET, [(56.15, 20.113), (56.15, 18.2)], 0.2)
    track(b, 'SUP_WS2812_EXT_CHAIN', [(54.625, 18.2), (53.7, 18.2)], 0.2)
    via(b, 'SUP_WS2812_EXT_CHAIN', 53.7, 18.2)
    track(b, 'SUP_WS2812_EXT_CHAIN', [(53.7, 18.2), (53.065, 18.835)], 0.16, pcb.In2_Cu)
    for r, *_ in PLACES:
        f = b.FindFootprintByReference(r)
        print(f'  {r}: ({mm(f.GetPosition().x):.3f}, {mm(f.GetPosition().y):.3f}) {f.GetOrientationDegrees():.0f}',
              [(p.GetNumber(), p.GetNetname(), round(mm(p.GetPosition().x), 3), round(mm(p.GetPosition().y), 3)) for p in f.Pads()])
    if not pcb.SaveBoard(str(path), b): raise OSError('save failed')
    bf.refill(path)                                    # fresh-process refill and DRC, as boards_finish does after moves


if __name__ == '__main__':
    bf.adopt(BOARD, TAG) if '--adopt' in sys.argv else edit()
