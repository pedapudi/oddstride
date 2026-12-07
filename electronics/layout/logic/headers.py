#!/usr/bin/env python3
"""Sync and ARGB headers with a printed name at every pin (2026-12-07).

Owner: "update the silkscreen for the sync header to label what each of the pins are (like on computer
motherboards whose headers show power switch, hdd light, network lights, etc)", and the RGB header becomes the
standard motherboard 5 V addressable-RGB header so off-the-shelf strips and fans plug in.

Owner: "less reliance on extended parts is important". The sync header and the ARGB 5V/DATA pair share one type,
the 1x2 2.54 mm header HX PZ2.54-1x2P ZZ (C32713268, 138,349 in stock); the 2x3 type both old headers used leaves.
The ARGB ground is a 1x1 pin (C81276): a second 1x2 there would put its spare pin on the 1 mm +5V_SYS run on In2
at y 28.

Sync: the 2x3 header carried only sync and ground (three of six pins open). It becomes J_SBC_SYNC, a 1x2 wired
ground / sync, printed at each pin as on a motherboard front-panel header.

ARGB: the standard plug is a four-way housing with position 3 blocked (5V, DATA, key, GND). No 1x4 header with
pin 3 left out is stocked, so the header is two 1x2 parts on one 2.54 mm line: J_ARGB at positions 1-2 and
J_ARGB_GND, a 1x1, at position 4. Position 3 has no pin and no hole. The spare D2 pin is dropped (D2 stays on J_EXP_SUP pin 5).

usage (from electronics/, after any_xiao.py and buck_rt6243.py): tools/.venv/bin/python layout/logic/headers.py
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(HERE), str(E / 'tools'), str(E / 'logic')]
from common import pcb, nm, mm
from any_xiao import SRC, OUT, WORK, edit_csv, regenerate_schematic, add_part, nets_from_contract, NEW_REFS

HDR = 'Connector_PinHeader_2.54mm:PinHeader_1x0{}_P2.54mm_Vertical'
ARGB_I = 0.8   # A, continuous budget of the ARGB header; reasons in placement_notes.md "ARGB header"
GONE = ('J_SBC_GPIO_5V', 'J_SUP_RGB_GPIO')
NEW_PARTS = [
    ['J_SBC_SYNC', '1x2 header (SYNC)', 'HX PZ2.54-1x2P ZZ', 'C32713268', HDR.format(2), 'USB_UP', '1', 'Extended',
     'Orange Pi sync input. Pin 1 ground, pin 2 sync (1 kHz, 3.3 V)'],
    ['J_ARGB', '1x2 header (ARGB 5V, DATA)', 'HX PZ2.54-1x2P ZZ', 'C32713268', HDR.format(2), 'SUPERVISOR', '1',
     'Extended', 'Standard 5 V ARGB header positions 1-2 (5V, DATA); position 3 is the key (no pin); '
     'J_ARGB_GND is position 4. Factory fitted, through-hole (D64)'],
    ['J_ARGB_GND', '1x1 header (ARGB GND)', '2.54-1*1PPin', 'C81276', HDR.format(1), 'SUPERVISOR', '1', 'Extended',
     'Standard 5 V ARGB header position 4 (GND), 7.62 mm from J_ARGB pin 1 on the same line'],
]
NEW_PINS = [
    ['J_SBC_SYNC', '1', 'GND', 'LOGIC_GND'], ['J_SBC_SYNC', '2', 'SYNC_IN', 'SBC_SYNC_RAW'],
    ['J_ARGB', '1', '5V', '+5V_AUX'], ['J_ARGB', '2', 'DATA', 'SUP_WS2812_EXT_CHAIN'],
    ['J_ARGB_GND', '1', 'GND', 'LOGIC_GND'],
]
# pin 1 of each header (footprint origin). Sync: a west-to-east row (rotation 90) in the old header's place, between
# the 5 V output capacitors (north, y <= 104.61), the board edge (y 112), the 5 V wire tap (west) and the last
# output capacitor (east): 6.9 mm of height leaves no room for a north-south column of three, so the ground names
# go above their pins and the sync name below its pin. ARGB: on the old header's odd-pin line, so 5V and DATA keep
# their copper; the ground pin goes one position past the key.
PLACE = {'J_SBC_SYNC': (40.0, 107.6, 90), 'J_ARGB': (47.73, 17.46, 0), 'J_ARGB_GND': (47.73, 25.08, 0)}
PITCH = 2.54
# (text, x, y, height, horizontal justification) on the front silk; 1.0 mm text with 0.15 mm stroke is the
# smallest the board uses for legends and stays legible at JLC's silk process
TXT = 1.0
OLD_TEXT = ('SYNC', 'RGB IO', 'BAT')   # old board labels; BAT named the removed LiPo plug


def labels():
    sx, sy, _ = PLACE['J_SBC_SYNC']; ax, ay, _ = PLACE['J_ARGB']
    L = 'left'; R = 'right'
    return [
        ('GND', sx, sy - 2.0, TXT, 'center'), ('SYNC 1kHz IN', sx + PITCH + .6, sy + 2.4, TXT, 'center'),
        ('5V', ax - 1.8, ay, TXT, R), ('DATA', ax - 1.8, ay + PITCH, TXT, R), ('KEY', ax - 1.8, ay + 2 * PITCH, .8, R),
        ('GND', ax - 1.8, ay + 3 * PITCH, TXT, R),
    ]


def sources():
    def parts(rows):
        for r in rows:
            if r[0] == 'F_AUX_5V': r[8] = f'ARGB header only; {ARGB_I:g} A continuous budget'
        return [r for r in rows if r[0] not in GONE] + NEW_PARTS
    def netlist(rows): return [r for r in rows if r[0] not in GONE] + NEW_PINS
    edit_csv(SRC / 'parts.csv', parts); edit_csv(SRC / 'netlist.csv', netlist)


def silk_text(b, text, x, y, h, just, rot=0):
    t = pcb.PCB_TEXT(b); t.SetText(text); t.SetLayer(pcb.F_SilkS)
    t.SetTextSize(pcb.VECTOR2I(nm(h), nm(h))); t.SetTextThickness(nm(.15 if h < 1.5 else .2))
    t.SetHorizJustify(pcb.GR_TEXT_H_ALIGN_LEFT if just == 'left' else pcb.GR_TEXT_H_ALIGN_RIGHT if just == 'right' else pcb.GR_TEXT_H_ALIGN_CENTER)
    t.SetPosition(pcb.VECTOR2I(nm(x), nm(y))); t.SetTextAngleDegrees(rot); b.Add(t); return t


def pin1_mark(b, x, y, left):
    """A filled silk triangle pointing at pin 1 from the side away from its name."""
    s = -1 if left else 1; d = 1.75   # tip 0.4 mm outside the header's own outline (1.33 mm from the pin)
    p = pcb.PCB_SHAPE(b); p.SetShape(pcb.SHAPE_T_POLY); p.SetLayer(pcb.F_SilkS); p.SetFilled(True); p.SetWidth(nm(.1))
    pts = [(x + s * d, y), (x + s * (d + .8), y - .45), (x + s * (d + .8), y + .45)]
    p.SetPolyPoints([pcb.VECTOR2I(nm(a), nm(c)) for a, c in pts]); b.Add(p)


def board(c, root, meta):
    path = lambda ref: '/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']
    W = WORK / 'logic.kicad_pcb'
    b = pcb.LoadBoard(str(W))
    for ref in GONE:
        f = b.FindFootprintByReference(ref)
        if f: b.RemoveNative(f)
    for d in list(b.GetDrawings()):
        if isinstance(d, pcb.PCB_TEXT) and d.GetText() in OLD_TEXT: b.RemoveNative(d)
    # the old sync pin's stub: the track that ended on old pin 5 (45.58, 109) is re-laid to the new pin
    # (the top-layer run from the pull-down down to old pin 5 would cross the new pin 3; it is laid again)
    inside = lambda p: 38 <= mm(p.x) <= 47.6 and 101.5 <= mm(p.y) <= 111
    for t in list(b.GetTracks()):
        if t.GetNetname() == 'SBC_SYNC_RAW' and t.Type() != pcb.PCB_VIA_T and t.GetLayer() == pcb.F_Cu and inside(t.GetStart()) and inside(t.GetEnd()):
            b.RemoveNative(t)
    NEW_REFS.update(PLACE)
    for ref, xyr in PLACE.items(): add_part(c, b, ref, xyr, path(ref))
    nets_from_contract(c, b)
    out = []
    for text, x, y, h, just in labels(): out.append(silk_text(b, text, x, y, h, just))
    ax, ay, _ = PLACE['J_ARGB']; out.append(silk_text(b, '5V ARGB', ax + 3.55, ay + 1.5 * PITCH, 1.5, 'center', 90))
    sx, sy, _ = PLACE['J_SBC_SYNC']
    # the header's name stands on end east of the row, in the 1.9 mm strip between the last output capacitor and
    # the ground wire tap
    out.append(silk_text(b, 'SBC SYNC', 50.32, 106.1, 1.5, 'center', 90))
    pin1_mark(b, sx, sy, left=True); pin1_mark(b, ax, ay, left=False)
    def pos(rows):
        return [r for r in rows if r[0] not in GONE and r[0] not in PLACE] + [[k, f'{x:g}', f'{y:g}', f'{a:g}', 'top'] for k, (x, y, a) in PLACE.items()]
    edit_csv(SRC / 'positions.csv', pos); edit_csv(OUT / 'positions.csv', pos)
    pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(str(W), b)
    from common import overlaps
    print('courtyard overlaps', [o for o in overlaps(b) if any(r in PLACE for r in o)])
    # silk over another part's courtyard or pad would be hidden or clipped
    from shapely.geometry import box
    import free_spot as fs
    cy = {f.GetReference(): fs.courtyard(f) for f in b.GetFootprints()}
    for t in out:
        bb = t.GetEffectiveTextShape().BBox(); g = box(mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
        hit = [r for r, p in cy.items() if p.intersects(g) and r not in PLACE]
        print(f'label {t.GetText()!r}: {mm(bb.GetLeft()):.2f},{mm(bb.GetTop()):.2f} to {mm(bb.GetRight()):.2f},{mm(bb.GetBottom()):.2f}', 'over', hit)


def main():
    sources()
    c, root, meta = regenerate_schematic()
    board(c, root, meta)


if __name__ == '__main__':
    main()
