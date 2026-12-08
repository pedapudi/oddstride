#!/usr/bin/env python3
"""Motor core (pdn): the readiness review's should-fix items and the late fee cuts, one item at a time, after core-cuts.

Each item edits the adopted board (tools/out/pdn/pdn.kicad_pcb), and for footprint items the board's local library
(pdn/lib.pretty and tools/out/pdn/lib.pretty), in a work folder; it is refilled and checked with KiCad DRC and schematic
parity by layout/pdn/core_cuts.py's build, and adopted on its own. Records: pdn/CHANGES.md, "Readiness fixes after
core-cuts (2026-12-08)".

Items:
  xt30   S1: J_LINK_PWR (XT30PW(2+2)-M) signal holes 0.9 -> 1.0 mm. Amass C19268030 p.3 gives the signal pins as
         0.60 x 0.60 mm (0.85 mm diagonal); JLC finishes plated holes +0.13/-0.08 mm, so 1.0 mm is 0.92 mm at worst.
         The pads grow from 1.42 to 1.52 mm, so the ring stays 0.26 mm, over the 0.254 mm of verify.py LAY-3 (JLC's figure
         for 2 oz copper; 0.20 mm for 1 oz), with 0.48 mm between the two pads. The old breakout's copy (pdn/breakout,
         superseded by breakout6) follows, because verify.py D49 keeps the core and breakout copies identical.
  paste  S2: the TOLL drain tab (pad 3) loses its solid paste and takes Infineon's stencil: 42 apertures of 1.0 mm on a
         1.2 mm grid (IPT025N15NM6 datasheet rev 2.0 p.11 Fig. 2, the same PG-HSOF-8-1 land; KiCad's stock footprint
         carries the same pattern). The apertures are F.Paste graphics, not unnumbered pads, which the board tools refuse.
  ep     S3: four 0.6/0.3 mm PWR_GND vias in the LM5017 exposed pad. TI's DDA0008B example grid (1.3 mm pitch) is taken
         by inner tracks that cross under the pad (MASTER_SRC on In1, SYS_PWR_EN on In2, BUCK5_SW and BTN_LED_A on In3);
         the south-east quarter is free of other nets on every layer, and holds a 2 x 2 group at 0.6 mm pitch (0.3 mm
         between holes, over the 0.25 mm hole-to-hole rule), all inside the pad. No track moves.

usage (from electronics/): tools/.venv/bin/python layout/pdn/core_finish.py ITEM [--sources | --adopt]
"""
import math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE)]
import core_cuts as K
from core_cuts import pcb, mm, nm, vec, P

K.ROOT_WORK = K.OUT / '.work' / 'core-finish'          # ignored by git (tools/.gitignore: .work/)
LIBS = [E / 'pdn' / 'lib.pretty', K.OUT / 'lib.pretty']


def lib_edit(name, edit):
    for d in LIBS:
        p = d / f'{name}.kicad_mod'; s = p.read_text(); t = edit(s)
        if t != s: p.write_text(t); print('  edited', p.relative_to(E))


def to_board(f, xy):
    """Footprint-frame point (mm, Y down) to board coordinates, the way KiCad places pads."""
    a = math.radians(f.GetOrientationDegrees()); x, y = xy; o = P(f.GetPosition())
    return (o[0] + x * math.cos(a) + y * math.sin(a), o[1] - x * math.sin(a) + y * math.cos(a))


# ------------------------------------------------------------------------------------------------------------ xt30
XT30_DRILL, XT30_PAD = 1.0, 1.52


def sources_xt30():
    import re
    def edit(s):
        return re.sub(r'(\(pad "[34]" thru_hole circle \(at [^)]*\) )\(size [0-9.]+ [0-9.]+\) \(drill [0-9.]+\)',
                      rf'\g<1>(size {XT30_PAD:g} {XT30_PAD:g}) (drill {XT30_DRILL:g})', s)
    LIBS.append(E / 'pdn' / 'breakout' / 'lib.pretty')
    lib_edit('XT30PW-2P2-M', edit)


def board_xt30(c, b, work):
    f = b.FindFootprintByReference('J_LINK_PWR'); done = []
    for q in f.Pads():
        if q.GetNumber() in ('3', '4'):
            q.SetDrillSize(pcb.VECTOR2I(nm(XT30_DRILL), nm(XT30_DRILL))); q.SetSize(pcb.VECTOR2I(nm(XT30_PAD), nm(XT30_PAD)))
            done.append((q.GetNumber(), mm(q.GetSize().x)))
    print('  J_LINK_PWR drilled', XT30_DRILL, 'mm:', done)
    return dict(pads=done)


# ----------------------------------------------------------------------------------------------------------- paste
TOLL = ['Q_HS_1', 'Q_HS_2', 'Q_HS_3', 'Q_ID_1', 'Q_ID_2', 'Q_ID_3', 'Q_CHOP']
# Infineon PG-HSOF-8 stencil (footprint frame, mm): columns of 1.0 mm apertures at 1.2 mm pitch; the outer three columns
# have 8 rows, the middle three 6 (they stop short of the tab's narrower middle section).
APERTURES = [(x, y) for x in (-0.07, 1.13, 5.93) for y in (-4.2, -3, -1.8, -0.6, .6, 1.8, 3, 4.2)] + \
            [(x, y) for x in (2.33, 3.53, 4.73) for y in (-3, -1.8, -0.6, .6, 1.8, 3)]
APERTURE_D = 1.0


def sources_paste():
    import re, uuid
    circles = ''.join(f'\t(fp_circle\n\t\t(center {x:g} {y:g})\n\t\t(end {x + APERTURE_D / 2:g} {y:g})\n'
                      f'\t\t(stroke\n\t\t\t(width 0)\n\t\t\t(type solid)\n\t\t)\n\t\t(fill yes)\n\t\t(layer "F.Paste")\n'
                      f'\t\t(uuid "{uuid.uuid5(uuid.NAMESPACE_URL, f"toll-paste-{x}-{y}")}")\n\t)\n' for x, y in APERTURES)
    def edit(s):
        if '(layer "F.Paste")' in s: return s
        i = s.index('(pad "3" smd custom'); j = s.index('(zone_connect', i)
        head = s[i:j].replace('(layers "F.Cu" "F.Mask" "F.Paste")', '(layers "F.Cu" "F.Mask")')
        head = re.sub(r'\s*\(solder_paste_margin -?[0-9.]+\)', '', head)
        s = s[:i] + head + s[j:]
        k = s.index('\t(pad "1"')
        return s[:k] + circles + s[k:]
    lib_edit('Infineon_PG-HSOF-8-1', edit)


def board_paste(c, b, work):
    """Pad 3 and the paste graphics take the library footprint's (sources_paste), so DRC's library comparison holds."""
    out = {}
    for ref in TOLL:
        f = b.FindFootprintByReference(ref)
        q = f.FindPadByNumber('3')
        ls = q.GetLayerSet(); ls.RemoveLayer(pcb.F_Paste); q.SetLayerSet(ls); q.SetLocalSolderPasteMargin(None)
        for g in list(f.GraphicalItems()):
            if g.GetLayer() == pcb.F_Paste: f.Remove(g)
        lib = pcb.FootprintLoad(str(K.OUT / 'lib.pretty'), 'Infineon_PG-HSOF-8-1')
        lib.SetPosition(f.GetPosition()); lib.SetOrientation(f.GetOrientation())
        for g in [g for g in lib.GraphicalItems() if g.GetLayer() == pcb.F_Paste]:
            d = g.Duplicate(); d.SetParent(f); f.Add(d)
        # the placement is checked against the pad itself: each aperture centre, taken back to the footprint frame,
        # is an APERTURES point (pad 3's anchor (3.8, 0) gives the same transform)
        assert math.dist(to_board(f, (3.8, 0)), P(q.GetPosition())) < 1e-3, ref
        got = sorted((round(x, 2), round(y, 2)) for x, y in (to_board(f, a) for a in APERTURES))
        have = sorted((round(mm(g.GetCenter().x), 2), round(mm(g.GetCenter().y), 2)) for g in f.GraphicalItems() if g.GetLayer() == pcb.F_Paste)
        assert got == have, (ref, got[:3], have[:3])
        out[ref] = len(have)
    print('  paste apertures:', out)
    return out


# -------------------------------------------------------------------------------------------------------------- ep
EP_SITES = [(.2, .6), (.8, .6), (.2, 1.2), (.8, 1.2)]                   # footprint frame; the pad is 2.29 x 3.0 mm
VIA_D, VIA_DRILL = .6, .3


def board_ep(c, b, work):
    from shapely.geometry import Point, LineString
    from common import pad_shape
    f = b.FindFootprintByReference('U_BUCK_5V'); ep = f.FindPadByNumber('9'); assert ep.GetNetname() == 'PWR_GND'
    layers = [pcb.F_Cu, pcb.In1_Cu, pcb.In2_Cu, pcb.In3_Cu, pcb.In4_Cu, pcb.B_Cu]
    others = []                                                     # (geometry, net clearance) of other nets' copper
    for t in b.GetTracks():
        if t.GetNetname() == 'PWR_GND': continue
        if t.Type() == pcb.PCB_VIA_T: g = Point(*P(t.GetPosition())).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)
        else: g = LineString([P(t.GetStart()), P(t.GetEnd())]).buffer(mm(t.GetWidth()) / 2)
        others.append((g, .2))
    for g in b.GetFootprints():
        for q in g.Pads():
            if q.GetNetname() == 'PWR_GND': continue
            for l in layers:
                if q.IsOnLayer(l): others.append((pad_shape(q, l), .2))
    placed = []
    for xy in EP_SITES:
        at = to_board(f, xy); v = Point(*at).buffer(VIA_D / 2)
        hit = [g for g, cl in others if v.distance(g) < cl]          # the board's 0.2 mm clearance rule
        if hit: print('  EP site', xy, 'skipped: other-net copper within 0.2 mm'); continue
        via = pcb.PCB_VIA(b); via.SetPosition(vec(at)); via.SetWidth(nm(VIA_D)); via.SetDrill(nm(VIA_DRILL))
        via.SetNet(b.FindNet('PWR_GND')); via.SetViaType(pcb.VIATYPE_THROUGH); b.Add(via); placed.append(at)
    print('  EP vias:', len(placed), placed)
    if len(placed) != len(EP_SITES): raise SystemExit(f'EP vias {len(placed)} of {len(EP_SITES)}')
    return dict(vias=placed)


K.ITEMS.update({
    'xt30': dict(sources=sources_xt30, board=board_xt30),
    'paste': dict(sources=sources_paste, board=board_paste),
    'ep': dict(sources=lambda: None, board=board_ep),
})

if __name__ == '__main__':
    item = sys.argv[1]
    if '--sources' in sys.argv: K.ITEMS[item]['sources']()
    elif '--adopt' in sys.argv: K.adopt(item)
    else: K.build(item)
