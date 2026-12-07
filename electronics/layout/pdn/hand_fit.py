#!/usr/bin/env python3
"""Fewer JLC loading fees on the motor core (pdn, the analog version), 2026-12-07.

Owner: "The extended parts loading fees dominate the costs. This is untenable." and "I can't hand solder most SMD
parts." JLC charges $3 for each Extended part type per order, whatever the quantity. A through-hole part with few
joints can be soldered by the owner, so JLC never loads its type (pdn/HAND-FIT.md); a type merged into one the board
already uses, or into a Basic part, costs nothing after the change.

Sources (pdn/parts.csv)
  hand    C_PROT_BULK, C_PROT_DAMP, C_VBUS_BULK_1/2 (PA100V47), R_PCH_CS (PAC05), SW_ONBOARD_ARM and
          SW_ONBOARD_MASTER_PWR (SK12D07), J_LINK_PWR (XT30 2+2), XF_AUX_1/2 and XF_BRAKE_1/2 (T508 clips),
          J_BRAKE_DUMP (KF950): 13 parts, 8 types, 34 joints. populate 0, ', user fitted' on the value, the hand-fit
          note in front of the old one. The LCSC codes stay so the owner can buy them in the same cart.
  merge   MERGE below (value, part number and class only; the footprint is unchanged). Empty: the one merge
          tried, R_CHOP_HYS 10M, was reverted.

Board (from pdn/superseded/before-jlc-fees/pdn.kicad_pcb into tools/out/pdn/handfit-work/)
  - Hand-fitted footprints get the DNP and exclude-from-position attributes, as the user-fitted fuses.
  - Low-current hand-fit pads (C_PROT_BULK, C_PROT_DAMP, R_PCH_CS, both slide switches) join the pours through
    0.6 mm thermal-relief spokes with a 0.5 mm gap, so an iron can heat them. Their currents are 3.9 A ripple or less
    (the PAC05's precharge pulse needs 0.8 mm of copper, adiabatic); the spokes give 2.4 mm equivalent or more
    (hand-fit-pads.json). The 30 A pads (brake terminal, fuse clips, link plug) stay solid: their spokes would have to
    total 10.7 mm of 2 oz equivalent, the whole joint, and a relieved trial cut the brake and link paths below the
    D3 width. The 47 uF cans' + pin joins one 1 oz inner pour only and is left alone. HAND-FIT.md has the soldering
    advice for the solid pads.
  - Same-net vias on a relieved pad (two in R_PCH_CS pin 1, one in C_PROT_DAMP pin 1) joined only that pad once the
    relief gap opened round it (KiCad: dangling via), so they go.
  - Brake path to the D3 30 A width (10.73 mm, measure.py; 27.3 A at 60 V into 2.2 ohm plus 10 %). It was 10.2 mm
    fuse to terminal (neck between H_MOUNT_6's 4.6 mm keep-out and C_BRAKE_HF's ground pads), 9.8 mm terminal to
    Q_CHOP and 10.6 mm choke to fuse. The 60 A return to P_BAT_MINUS has two cuts of exactly 28.0 mm, one under the
    clip column at x 51..53 that uses the B.Cu and In4 ground of the brake corner, so the extra brake copper avoids
    them:
      BRAKE_POS gets an In4 strip (x 22.5..47.5, y 7..10, and up to y 4.4 over its via cluster at x 23..28) from
        XF_BRAKE_2 pad 1 to the vias, under the In1 and In3 pours; a B.Cu band or a bay up to the board edge cost
        the return 0.9 to 7 mm (measured, rejected).
      the BRAKE_POS via at (52.95, 10.55), in the clip column's ground lane, goes: XF_BRAKE_2 pad 2, 5.1 mm away,
        joins the same layers. Ground there gains what the In4 strip took.
      BRAKE_DRAIN's B.Cu strip reaches east over x 33..36.5, y 17..23 to meet the Q_CHOP drain field over 6 mm
        instead of 1.7 mm.
      three PWR_GND stitch vias inside the brake feed neck at (61..62, 13..14) go; the inner ground planes keep the
        stitches round them, and the return stays 28.0.
    No part or track moves.
  - Link feed (XF_AUX_2 -> J_LINK_PWR pin 1): the PWR_GND stitch via at (112.95, 96.95) inside the VBAT_AUX pour,
    beside C_PROT_DAMP's ground pin, cut it to 8.1 mm against 10.7 mm; the via goes (the ground planes keep the
    neighbouring stitches).
  - The slide switches' ground pins may resolve one inner spoke (DRU below).

usage (from electronics/): tools/.venv/bin/python layout/pdn/hand_fit.py [--sources] [--adopt]
  --sources  apply the parts.csv edits (idempotent); the build reads parts.csv as it stands
  (none)     build the board in tools/out/pdn/handfit-work/ and run DRC with schematic parity
  --adopt    copy the work board, sheets and nets into tools/out/pdn/ (needs DRC 0/0/0)
"""
import copy, csv, json, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE)]
from common import Contract, pcb, dump, pad_shape, shape, LAYERS, LAYER_NAMES
from gen import schematic
from shapely.geometry import box, Point
from shapely.ops import unary_union

mm, nm = pcb.ToMM, pcb.FromMM
SRC, OUT = E / 'pdn', E / 'tools/out/pdn'
BEFORE = SRC / 'superseded/before-jlc-fees'
WORK = OUT / 'handfit-work'

HAND_NOTE = ('User fitted, through-hole, hand solder (2026-12-07): removes a JLC Extended loading fee; see HAND-FIT.md. '
             'Fallback: back to populate 1 (JLC fits it). ')
# ref -> spoke width (mm) for its pour-connected pads. None: pads left as they were (solid to the power pours, ground
# planes' own 0.6 mm relief). The 30 A pads (brake terminal, fuse clips, link plug) stay solid: four spokes would have
# to total 10.7 mm of 2 oz equivalent to carry 30 A at the D3 margin, which is the pad's full joint, and relieving them
# cut the brake and link paths below that (measure.py, 2026-12-07). They get soldering advice in HAND-FIT.md instead.
# The 47 uF cans' + pin joins one 1 oz inner pour only, so it already solders easily.
HAND = {'C_PROT_BULK': .6, 'C_PROT_DAMP': .6, 'C_VBUS_BULK_1': None, 'C_VBUS_BULK_2': None, 'R_PCH_CS': .6,
        'SW_ONBOARD_ARM': .6, 'SW_ONBOARD_MASTER_PWR': .6, 'J_LINK_PWR': None,
        'XF_AUX_1': None, 'XF_AUX_2': None, 'XF_BRAKE_1': None, 'XF_BRAKE_2': None, 'J_BRAKE_DUMP': None}
GAP = .5
# current each pad (or clip, both pins together) carries at the D3 margin, A, for the connection check
AMPS = {'J_BRAKE_DUMP': 30, 'XF_BRAKE_1': 30, 'XF_BRAKE_2': 30, 'XF_AUX_1': 30, 'XF_AUX_2': 30, 'J_LINK_PWR': 30,
        'C_PROT_BULK': 3.85, 'C_VBUS_BULK_1': 3.2, 'C_VBUS_BULK_2': 3.2, 'C_PROT_DAMP': 1.5, 'R_PCH_CS': 1.65}
# R_CHOP_HYS 6.2M -> Basic 10M passed every check but was reverted on 2026-12-07 (coordinator): $3 per order against a
# brake-level margin of 0.01 V instead of 0.04 V on the worst-case stack and 3 W more in the hottest chopper case.
MERGE = {}
IN4_POS = unary_union([box(22.5, 4.4, 29.0, 10.0), box(22.5, 7.0, 47.5, 10.0)])
# BRAKE_DRAIN B strip: was x 4..33, y 17..24.5; now also east to x 36.5 for y 17..23 into the Q_CHOP drain field
B_STRIP = ((4.0, 17.0), (36.5, 17.0), (36.5, 23.0), (33.0, 23.0), (33.0, 24.5), (4.0, 24.5))
LINK_VIA = (112.95, 96.95)
CLIP_VIA = (52.95, 10.55)
FEED_VIAS = [(60.95, 12.95), (61.0, 13.95), (62.0, 12.95)]
# The slide switches' ground pins carry signal current only. Tracks on In2 and In4 leave room for one 0.6 mm spoke there
# (the other layers take two to four), which is enough; KiCad's default asks for two on every layer.
DRU = ('(rule "hand-fit slide switch ground pins: one inner spoke carries their signal current"\n'
       '  (condition "A.memberOfFootprint(\'SW_ONBOARD_*\') || B.memberOfFootprint(\'SW_ONBOARD_*\')")\n'
       '  (constraint min_resolved_spokes 1))\n')


def ipc_width(amps, temp=20):
    area = (amps / (.048 * temp ** .44)) ** (1 / .725)
    return area / (2 * 1.378) * .0254


def sources():
    path = SRC / 'parts.csv'
    rows = list(csv.DictReader(path.open(newline=''))); head = list(rows[0])
    for r in rows:
        if r['ref'] in HAND and r['populate'] != '0':
            r['populate'] = '0'; r['value'] += ', user fitted'; r['notes'] = HAND_NOTE + r['notes']
        if r['ref'] in MERGE:
            m = MERGE[r['ref']]; r.update(value=m['value'], mpn=m['mpn'], lcsc=m['lcsc'], notes=m['notes']); r['class'] = m['klass']
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, head, lineterminator='\n'); w.writeheader(); w.writerows(rows)
    print('sources: hand', len(HAND), 'merge', sorted(MERGE))


def drc(tag):
    report = WORK / f'drc-{tag}.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all',
                    '-o', str(report), str(WORK / 'pdn.kicad_pcb')], check=True, capture_output=True)
    return json.loads(report.read_text())


def summary(rep):
    return (sum(v['severity'] == 'error' for v in rep['violations']), len(rep['unconnected_items']),
            len(rep['schematic_parity']), sum(v['severity'] == 'warning' for v in rep['violations']))


def zone(b, net, poly, layer, prio, name):
    z = pcb.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet(net)); z.SetZoneName(name); z.SetAssignedPriority(prio)
    ref = next(q for q in b.Zones() if not q.GetIsRuleArea() and q.GetNetname() == net)   # same net, any layer
    for k in ('PadConnection', 'ThermalReliefGap', 'ThermalReliefSpokeWidth', 'MinThickness', 'LocalClearance',
              'IslandRemovalMode', 'MinIslandArea'):
        getattr(z, 'Set' + k)(getattr(ref, 'Get' + k)())
    o = z.Outline(); o.NewOutline()
    for x, y in list(poly.exterior.coords)[:-1]: o.Append(nm(x), nm(y))
    b.Add(z)
    return z


def pad_connections(b):
    """Width of own-net copper crossed by a loop 0.25 mm outside each hand-fit pad (inside the relief gap), per layer,
    and its 2 oz equivalent; for the fuse clips both pins together carry the clip's current."""
    cu, out = {}, {}
    for r in HAND:
        f = b.FindFootprintByReference(r); rows = []
        for p in f.Pads():
            n = p.GetNetname()
            if not n or n.startswith('unconnected'): continue
            per = []
            for li, l in enumerate(LAYERS):
                if (n, li) not in cu:
                    g = [shape(z.GetFilledPolysList(l)) for z in b.Zones()
                         if not z.GetIsRuleArea() and z.GetNetname() == n and z.IsOnLayer(l)]
                    cu[n, li] = unary_union([x for x in g if not x.is_empty]) if g else None
                c = cu[n, li]; loop = pad_shape(p, l).buffer(.25).exterior.buffer(.005)
                per.append(0. if c is None or c.is_empty else round(c.intersection(loop).area / .01, 2))
            rows.append(dict(pad=p.GetNumber(), net=n, by_layer=dict(zip(LAYER_NAMES, per)),
                             equivalent_2oz_mm=round(sum(w * (1 if li in (0, 5) else .5) for li, w in enumerate(per)), 2)))
        out[r] = rows
    return out


def build():
    WORK.mkdir(exist_ok=True)
    shutil.copy2(OUT / 'fp-lib-table', WORK / 'fp-lib-table')
    if (WORK / 'lib.pretty').exists(): shutil.rmtree(WORK / 'lib.pretty')
    shutil.copytree(OUT / 'lib.pretty', WORK / 'lib.pretty')
    for n in ('pdn.kicad_pro', 'pdn.kicad_dru'): shutil.copy2(BEFORE / n, WORK / n)
    with (WORK / 'pdn.kicad_dru').open('a') as f: f.write(DRU)
    c = Contract(SRC); draft = copy.copy(c); draft.out = WORK
    schematic(draft)
    b = pcb.LoadBoard(str(BEFORE / 'pdn.kicad_pcb'))
    for ref, row in c.byref.items():
        if ref not in HAND and ref not in MERGE: continue
        f = b.FindFootprintByReference(ref); f.SetValue(row['value'])
        if row['populate'] == '0':
            f.SetAttributes(f.GetAttributes() | pcb.FP_DNP | pcb.FP_EXCLUDE_FROM_POS_FILES)
    for ref, spec in HAND.items():
        if spec is None: continue
        for p in b.FindFootprintByReference(ref).Pads():
            if p.GetAttribute() != pcb.PAD_ATTRIB_PTH: continue
            w = spec.get(p.GetNumber(), .6) if isinstance(spec, dict) else spec
            if ref.startswith('SW_'): p.SetThermalSpokeAngleDegrees(90)   # square spokes land between the In3 tracks
            p.SetLocalZoneConnection(pcb.ZONE_CONNECTION_THERMAL)
            p.SetLocalThermalSpokeWidthOverride(nm(w)); p.SetThermalGap(nm(GAP))
    # A same-net via on a relieved pad touched the pour only through the pad's old solid joint; lying within the pad
    # and its relief gap it joins nothing but the pad itself (KiCad: dangling via), so it goes.
    relieved = [(p, pad_shape(p, pcb.F_Cu)) for ref, spec in HAND.items() if spec is not None
                for p in b.FindFootprintByReference(ref).Pads() if p.GetAttribute() == pcb.PAD_ATTRIB_PTH]
    in_pad = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and any(
        t.GetNetname() == p.GetNetname() and g.buffer(GAP + .01).contains(
            Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)) for p, g in relieved)]
    print('vias inside relieved pads removed:', [(t.GetNetname(), round(mm(t.GetPosition().x), 2), round(mm(t.GetPosition().y), 2)) for t in in_pad])
    for t in in_pad: b.RemoveNative(t)
    zone(b, 'BRAKE_POS', IN4_POS, pcb.In4_Cu, 5, 'BRAKE_POS In4.Cu: fuse feed beside the north reservoir')
    for z in b.Zones():
        if z.GetZoneName() in ('BRAKE_DRAIN B strip', 'No tracks: brake drain B strip') and z.IsOnLayer(pcb.B_Cu):
            o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
            for x, y in B_STRIP: o.Append(nm(x), nm(y))
    gone = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and any(
            t.GetNetname() == n and abs(mm(t.GetPosition().x) - x) < .02 and abs(mm(t.GetPosition().y) - y) < .02
            for n, (x, y) in [('PWR_GND', LINK_VIA), ('BRAKE_POS', CLIP_VIA)] + [('PWR_GND', v) for v in FEED_VIAS])]
    assert len(gone) == 2 + len(FEED_VIAS), gone
    for t in gone: b.RemoveNative(t)
    pcb.SaveBoard(str(WORK / 'pdn.kicad_pcb'), b)
    b = pcb.LoadBoard(str(WORK / 'pdn.kicad_pcb'))   # fill from a fresh load: filling the edited board in place left
    pcb.ZONE_FILLER(b).Fill(b.Zones())                # one stale via knock-out in the reshaped B strip
    pcb.SaveBoard(str(WORK / 'pdn.kicad_pcb'), b)
    conn = pad_connections(b)
    for r, rows in conn.items():
        need = ipc_width(AMPS[r]) if r in AMPS else None
        tot = sum(x['equivalent_2oz_mm'] for x in rows if x['net'] != 'PWR_GND' or r == 'J_LINK_PWR')
        print(f'{r:22s} need {need or 0:5.2f} mm  ' + '  '.join(f"{x['pad']}:{x['net'][:10]} {x['equivalent_2oz_mm']}" for x in rows))
    dump(WORK / 'hand-fit-pads.json', dict(spoke_gap_mm=GAP, amps=AMPS, need_mm={r: round(ipc_width(a), 2) for r, a in AMPS.items()}, pads=conn))
    rep = drc('final'); print('final: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    for v in rep['violations']:
        if v['severity'] == 'error': print(v['type'], v['description'], [i['description'] for i in v['items']])
    return rep


def adopt():
    rep = json.loads((WORK / 'drc-final.json').read_text())
    if summary(rep)[:3] != (0, 0, 0): raise SystemExit(f'not adopted: final DRC {summary(rep)}')
    for src in [WORK / 'pdn.kicad_pcb', WORK / 'pdn.kicad_dru', *WORK.glob('*.kicad_sch'), WORK / 'schematic.net', WORK / 'nc-map.json',
                WORK / 'schematic-check.json', WORK / 'hand-fit-pads.json']:
        shutil.copy2(src, OUT / src.name)
    shutil.copy2(WORK / 'drc-final.json', OUT / 'checks-drc.json')
    c = Contract(SRC)
    m = json.loads(c.manifest.read_text())
    m.update(inputs=c.input_hashes(), parts=len(c.parts), pins=len(c.pins), nets=len(c.nets))
    dump(c.manifest, m)
    print('pdn adopted')


if __name__ == '__main__':
    if '--sources' in sys.argv: sources()
    elif '--adopt' in sys.argv: adopt()
    else: build()
