#!/usr/bin/env python3
"""PDN2 review items adopted (2026-12-07): two Extended types fewer, and a second output disconnect MOSFET.

Owner (2026-12-07): "yes adopt pdn2 review items as recommended. PDN2 temperature sensor should stay." and
"a second disconnect transistor seems fine."

1  Protected-rail cans. C_12V_B, C_12V_C and C_12V_D (220 uF polymer, C46550469) leave. C_12V_1 and C_12V_2
   (22 uF X5R, Basic) move from the middle of the rail to the two eFuse inputs, where they are the local charge
   for an eFuse fast trip. buck_loop.py checks the loop and the load step with them alone.
2  Valley-limit resistor: not adopted on the board. Three 2k 0.1 % in parallel pass electrically (12.53 A,
   28.29 A first pulse), but the low-side gate run passes under R_BUCK_ILIM between its pads, so two more parts
   cannot join both nodes without a 20 mm detour of the Kelvin sense or moving the gate run. R_BUCK_ILIM stays.
3  Feed-forward capacitor. C_BUCK_FF becomes 6.8 nF X7R (C1631, Basic) on its 0603 pad with C_BUCK_FF_2 2.2 nF
   C0G 0805 (C28260, Basic) beside it, in place of 8.2 nF C0G (C162249).
D  Second disconnect MOSFET. Q_OVP_FWD_2 (BSC070N10NS5, the type already fitted) in parallel with Q_OVP_FWD,
   on the freed C_12V_D site at the eFuse end of the rail, away from the buck switches. Its drain reaches the
   In2 BUCK_RAW plane and its source the In3 +12V_SUP plane through the same via pattern as Q_OVP_FWD. Its gate
   takes OVP_GATE through R_OVP_G2 (10 ohm, the R_OVP_DAMP type), which damps the loop between the two gates.

usage (from electronics/): tools/.venv/bin/python layout/pdn2/review_adopt.py sources|board|route|adopt
Replaced sources go to pdn2/superseded/before-review-adopt/, replaced outputs to
tools/out/pdn2/superseded/before-review-adopt/.
"""
import csv, json, shutil, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE), str(E / 'layout/logic')]
from common import Contract, pcb, dump
from gen import schematic
from shapely.geometry import box

mm, nm = pcb.ToMM, pcb.FromMM
NAME = 'pdn2'
SRC, OUT = E / NAME, E / 'tools/out' / NAME
KEEP_SRC, KEEP_OUT = SRC / 'superseded/before-review-adopt', OUT / 'superseded/before-review-adopt'
WORK = OUT / 'review-work'

GONE = ('C_12V_B', 'C_12V_C', 'C_12V_D')
FALLBACK_22U = ('Fallback: CGA1206X5R226M250NT (C6119968, Same value, size, tolerance and dielectric; drop-in); '
                'TCC1206X5R226K250HT (C5448922, Same value, size, tolerance and dielectric; drop-in)')
FF = ('Feed-forward pair with {o}: 6.8 nF X7R + 2.2 nF C0G, 9.0 nF nominal, 6.77-10.92 nF over X7R tolerance, '
      'temperature, bias and ageing (buck_loop.py: 48.96 deg worst). Replaces 8.2 nF C0G (C162249, 2026-12-07). ')
CHANGED = {
    'C_12V_1': dict(notes='Protected-rail ceramic at the logic eFuse input (moved there when the polymer cans left, '
                          '2026-12-07): local charge for an eFuse fast trip; with C_12V_2 the protected bank of the '
                          'loop and load-step checks (buck_loop.py). ' + FALLBACK_22U),
    'C_12V_2': dict(notes='Protected-rail ceramic at the 12V EXT eFuse input (moved there when the polymer cans left, '
                          '2026-12-07): local charge for an eFuse fast trip; with C_12V_1 the protected bank of the '
                          'loop and load-step checks (buck_loop.py). ' + FALLBACK_22U),
    'C_BUCK_FF': dict(value='6.8nF 50V X7R', mpn='0603B682K500NT', lcsc='C1631', **{'class': 'Basic'},
                      notes=FF.format(o='C_BUCK_FF_2') + 'Fallback: CC0603KRX7R9BB682 (C107097, Same value, size, tolerance and dielectric; drop-in)'),
    'C_OVP_BST': dict(notes='TPS48111 charge-pump store: over both disconnect MOSFETs\' Qg (2 x 38 nC) + 10 x C_OVP_SLEW. '
                            'Fallback: CC0603KRX7R8BB474 (C326058, Same value, size, tolerance and dielectric; drop-in); '
                            'TCC0603X7R474K250CT (C376838, Same value, size, tolerance and dielectric; drop-in)'),
    'Q_OVP_FWD': dict(notes='Output disconnect, one of two in parallel with Q_OVP_FWD_2 (2026-12-07): opens on raw-rail '
                            'overvoltage, enable or the temperature cutoff. Fallback: BSC070N10NS3G (C501502, same '
                            'TDSON land, 7 mohm; check gate charge in the LM5146 loss model); BSC070N10SD(KTP) '
                            '(C54430196, BSC070N10SD: 6.9 mohm 50 A; check SOA and loss)'),
}
NEW_PARTS = [
    dict(ref='C_BUCK_FF_2', value='2.2nF 50V C0G', mpn='CL21C222JBFNNNE', lcsc='C28260',
         footprint='Capacitor_SMD:C_0805_2012Metric', subsystem='POWER', populate='1', **{'class': 'Basic'},
         notes=FF.format(o='C_BUCK_FF') + 'Fallback: CC0805JKNPO9BN222 (C107103, Same value, size, tolerance and dielectric; drop-in)'),
    dict(ref='Q_OVP_FWD_2', value='BSC070N10NS5 100V', mpn='BSC070N10NS5', lcsc='C534364',
         footprint='Package_SON:Infineon_PG-TDSON-8_6.15x5.15mm', subsystem='POWER', populate='1', **{'class': 'Extended'},
         notes='Second output disconnect MOSFET in parallel with Q_OVP_FWD (owner, 2026-12-07): halves the conduction '
               'heat (each about 0.47 W hot at 12.5 A); at the eFuse end of the rail, away from the buck switches. Gate '
               'through R_OVP_G2. Fallback: as Q_OVP_FWD'),
    dict(ref='R_OVP_G2', value='10ohm 1%', mpn='0603WAF100JT5E', lcsc='C22859',
         footprint='Resistor_SMD:R_0603_1608Metric', subsystem='POWER', populate='1', **{'class': 'Basic'},
         notes='Q_OVP_FWD_2 gate resistor: damps the loop between the two paralleled gates (the second MOSFET sits '
               'away from the first); the R_OVP_DAMP type. Fallback: RC0603FR-0710RL (C109318, Same value, size, '
               'tolerance and dielectric; drop-in)'),
]
NEW_PINS = [dict(ref='C_BUCK_FF_2', pad='1', pin_name='1', net='BUCK_FF'), dict(ref='C_BUCK_FF_2', pad='2', pin_name='2', net='BUCK_FB')]
NEW_PINS += [dict(ref='Q_OVP_FWD_2', pad=p, pin_name=f, net=n) for p, f, n in
             (('1', 'S', '+12V_SUP'), ('2', 'S', '+12V_SUP'), ('3', 'S', '+12V_SUP'), ('4', 'G', 'OVP_GATE_2'),
              ('5', 'D', 'BUCK_RAW'), ('', 'Paste', ''))]
NEW_PINS += [dict(ref='R_OVP_G2', pad='1', pin_name='1', net='OVP_GATE'), dict(ref='R_OVP_G2', pad='2', pin_name='2', net='OVP_GATE_2')]
# Target spots: beside the eFuse inputs, beside the parts each new one joins, and the freed can site.
# The In3 +12V_SUP plane starts at x 60.6: each ceramic sits over it, below its eFuse's passives, so its via drops
# straight into the plane the eFuse inputs share.
MOVE = {'C_12V_1': (83.9, 20.9), 'C_12V_2': (64.5, 27.0)}
NEAR = {'C_BUCK_FF_2': (3.0, 51.3)}
Q2_AT = (80.9, 33.2, 270)          # source pins north (toward the eFuses), drain south, gate at the west end
SR_Q = dict(i_cont_a='6.25', margin='12.800', heat_w='0.47',
            heat_note='7.0 mOhm x 1.7 hot at 6.25 A (half of 12.5 A; equal share fully enhanced)')


def rows(path):
    with path.open(newline='') as f: return list(csv.DictReader(f))


def write(path, rs, head):
    with path.open('w', newline='') as f:
        w = csv.DictWriter(f, head, lineterminator='\n'); w.writeheader(); w.writerows(rs)


def backup():
    KEEP_SRC.mkdir(parents=True, exist_ok=True); KEEP_OUT.mkdir(parents=True, exist_ok=True)
    for n in ('parts.csv', 'netlist.csv', 'switch_ratings.csv', 'verify.py', 'buck_analysis.py', 'buck_loop.py',
              'power_sequence.py', 'sim.py', 'CHANGES.md', 'DECISIONS.md'):
        if not (KEEP_SRC / n).exists(): shutil.copy2(SRC / n, KEEP_SRC / n)
    for p in [OUT / f'{NAME}.kicad_pcb', OUT / 'positions.csv', *OUT.glob('*.kicad_sch'), OUT / 'schematic.net',
              OUT / 'nc-map.json', OUT / 'schematic-check.json', OUT / 'manifest.json', OUT / 'top.png', OUT / 'bottom.png']:
        if p.exists() and not (KEEP_OUT / p.name).exists(): shutil.copy2(p, KEEP_OUT / p.name)
    if not (KEEP_OUT / 'layout-positions.csv').exists(): shutil.copy2(E / 'layout/pdn2/positions.csv', KEEP_OUT / 'layout-positions.csv')


def sources():
    """Edit the contract from the kept copies, so a second run gives the same result."""
    backup()
    P = rows(KEEP_SRC / 'parts.csv'); head = list(P[0])
    assert set(GONE) <= {p['ref'] for p in P}
    P = [p for p in P if p['ref'] not in GONE]
    for p in P: p.update(CHANGED.get(p['ref'], {}))
    order = {r: i for i, r in enumerate(p['ref'] for p in P)}
    after = {'C_BUCK_FF_2': 'C_BUCK_FF',
             'Q_OVP_FWD_2': 'Q_OVP_FWD', 'R_OVP_G2': 'R_OVP_DAMP'}
    out = []
    for p in P:
        out.append(p)
        out += [q for q in NEW_PARTS if after[q['ref']] == p['ref']]
    write(SRC / 'parts.csv', out, head)
    N = rows(KEEP_SRC / 'netlist.csv'); head = list(N[0])
    N = [n for n in N if n['ref'] not in GONE]
    out = []
    for i, n in enumerate(N):
        out.append(n)
        if i + 1 == len(N) or N[i + 1]['ref'] != n['ref']:
            out += [q for q in NEW_PINS if after[q['ref']] == n['ref']]
    write(SRC / 'netlist.csv', out, head)
    S = rows(KEEP_SRC / 'switch_ratings.csv'); head = list(S[0])
    for s in S:
        if s['ref'] == 'Q_OVP_FWD': s.update(SR_Q)
    q2 = dict(next(s for s in S if s['ref'] == 'Q_OVP_FWD'), ref='Q_OVP_FWD_2')
    write(SRC / 'switch_ratings.csv', [x for s in S for x in ([s, q2] if s['ref'] == 'Q_OVP_FWD' else [s])], head)
    c = Contract(SRC); root, meta = schematic(c)       # sheets, schematic.net and its check into tools/out/pdn2
    (OUT / 'review-meta.json').write_text(json.dumps({'root': root, 'meta': meta}))
    print('sources: parts', len(c.parts), 'pins', len(c.pins), 'nets', len(c.nets))


def add_part(b, c, root, meta, ref):
    f = c.footprint(c.byref[ref]); f.SetPosition(pcb.VECTOR2I(nm(150), nm(150)))
    f.SetPath(pcb.KIID_PATH('/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']))
    f.Reference().SetVisible(False); f.Value().SetVisible(False); b.Add(f)
    for p in f.Pads():
        if not p.GetNumber(): continue
        row = c.pins[ref, p.GetNumber()]; p.SetPinFunction(row['pin_name']); p.SetPinType('passive')
        p.SetNet(b.FindNet(row['net']))
    return f


def placement(f):
    """(dx, dy) -> board point for a footprint's local frame (KiCad: clockwise-positive angles in y-down)."""
    import math
    p = f.GetPosition(); a = math.radians(f.GetOrientationDegrees()); x0, y0 = mm(p.x), mm(p.y)
    fwd = lambda dx, dy: (x0 + dx * math.cos(a) + dy * math.sin(a), y0 - dx * math.sin(a) + dy * math.cos(a))
    inv = lambda x, y: ((x - x0) * math.cos(a) - (y - y0) * math.sin(a), (x - x0) * math.sin(a) + (y - y0) * math.cos(a))
    return fwd, inv


def pad_via(b, ref, num, gap=.25):
    """A 0.6/0.3 mm via of the pad's net beside a pad, joined by a 0.5 mm stub: the ceramic's own short path into the
    inner plane (the +12V_SUP plane on In3, ground on In1 and In4). Tried 1.0-1.6 mm out from the pad centre, beside
    and beyond the pad, clear of other nets' copper on every layer and of the plate-contact mask windows."""
    import math
    from common import pad_shape, LAYERS
    from shapely.geometry import Point, LineString
    from shapely.ops import unary_union
    f = b.FindFootprintByReference(ref); p = next(q for q in f.Pads() if q.GetNumber() == num)
    net = p.GetNetname(); px, py = mm(p.GetPosition().x), mm(p.GetPosition().y)
    other = []
    for g in b.GetFootprints():
        for q in g.Pads():
            if q.GetNetname() != net: other += [pad_shape(q, l) for l in LAYERS if q.IsOnLayer(l)]
    for t in b.GetTracks():
        if t.GetNetname() == net: continue
        if t.Type() == pcb.PCB_VIA_T:
            other.append(Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2))
        else:
            other.append(LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2))
    for d in b.GetDrawings():
        if d.GetLayer() == pcb.B_Mask:
            bb = d.GetBoundingBox(); other.append(box(mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())))
    other = unary_union(other)
    plane = [z for z in b.Zones() if z.GetNetname() == net and not z.GetIsRuleArea() and any(z.IsOnLayer(l) for l in (pcb.In1_Cu, pcb.In3_Cu, pcb.In4_Cu))]
    cx, cy = mm(f.GetPosition().x), mm(f.GetPosition().y)
    out = math.atan2(py - cy, px - cx)          # outward first, then round the pad: never under the part
    angles = sorted(range(0, 360, 15), key=lambda a: -math.cos(math.radians(a) - out))
    angles = [a for a in angles if math.cos(math.radians(a) - out) > -.2]
    for r in (1.0, 1.2, 1.4, 1.6):
        for a in angles:
            x, y = px + r * math.cos(math.radians(a)), py + r * math.sin(math.radians(a))
            via = Point(x, y).buffer(.3 + gap); stub = LineString([(px, py), (x, y)]).buffer(.25 + gap)
            if via.intersects(other) or stub.difference(pad_shape(p, pcb.F_Cu).buffer(gap)).intersects(other): continue
            if not any(z.Outline().Contains(pcb.VECTOR2I(nm(x), nm(y))) for z in plane): continue
            v = pcb.PCB_VIA(b); v.SetPosition(pcb.VECTOR2I(nm(x), nm(y))); v.SetWidth(nm(.6)); v.SetDrill(nm(.3))
            v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); v.SetNet(b.FindNet(net)); b.Add(v)
            t = pcb.PCB_TRACK(b); t.SetStart(p.GetPosition()); t.SetEnd(pcb.VECTOR2I(nm(x), nm(y)))
            t.SetWidth(nm(.5)); t.SetLayer(pcb.F_Cu); t.SetNet(b.FindNet(net)); b.Add(t)
            return round(x, 2), round(y, 2)
    raise SystemExit(f'no via place beside {ref}.{num}')


def board():
    from link_xt30 import dangling, fill
    import free_spot as fs
    c = Contract(SRC); m = json.loads((OUT / 'review-meta.json').read_text()); root, meta = m['root'], m['meta']
    WORK.mkdir(exist_ok=True)
    for n in (f'{NAME}.kicad_pro', f'{NAME}.kicad_dru', 'fp-lib-table'):
        shutil.copy2(OUT / n, WORK / n)
    shutil.copy2(KEEP_OUT / f'{NAME}.kicad_pcb', WORK / f'{NAME}.kicad_pcb')
    b = pcb.LoadBoard(str(WORK / f'{NAME}.kicad_pcb'))
    base = dangling(b)
    net = pcb.NETINFO_ITEM(b, 'OVP_GATE_2', max(b.GetNetsByNetcode().keys()) + 1); b.Add(net)
    # 1: the cans go with the copper that only served them (their own short stubs)
    for ref in GONE: b.RemoveNative(b.FindFootprintByReference(ref))
    k = 0
    while True:
        dead = [t for t in b.GetTracks() if t.m_Uuid.AsString() in dangling(b) - base]
        if not dead: break
        for t in dead: b.RemoveNative(t)
        k += len(dead)
    print('stubs removed', k)
    # 1: the two ceramics to the eFuse inputs; their old tracks go
    size = tuple(c.config['size_mm'])
    for ref, near in MOVE.items():
        f = b.FindFootprintByReference(ref)
        pads = list(f.Pads())
        from circuit_cuts import touching
        for p in pads:
            for t in touching(b, p, p.GetNetname()):
                if t.Type() != pcb.PCB_VIA_T: b.RemoveNative(t)
        spot = fs.find(b, ref, near, reach=8, size=size, keep=lambda x, y: x >= 62.5); assert spot, ref
        fs.move(b, ref, spot); print('moved', ref, spot)
    k = 0
    while True:
        dead = [t for t in b.GetTracks() if t.m_Uuid.AsString() in dangling(b) - base]
        if not dead: break
        for t in dead: b.RemoveNative(t)
        k += len(dead)
    print('old ceramic stubs removed', k)
    for ref in MOVE: print('vias at', ref, [pad_via(b, ref, n) for n in ('1', '2')])
    # D: second disconnect MOSFET on the can site, with Q_OVP_FWD's via pattern and source pour
    q1 = b.FindFootprintByReference('Q_OVP_FWD')
    q2 = add_part(b, c, root, meta, 'Q_OVP_FWD_2')
    q2.SetPosition(pcb.VECTOR2I(nm(Q2_AT[0]), nm(Q2_AT[1]))); q2.SetOrientationDegrees(Q2_AT[2])
    _, inv1 = placement(q1); fwd2, _ = placement(q2)
    court = fs.courtyard(q2).buffer(1.2)
    from shapely.geometry import Point
    cleared = 0
    for t in list(b.GetTracks()):         # leftover stitching vias and runs under the new part
        if t.Type() == pcb.PCB_VIA_T:
            p = t.GetPosition()
            if court.contains(Point(mm(p.x), mm(p.y))): b.RemoveNative(t); cleared += 1
    print('vias cleared under Q_OVP_FWD_2', cleared)
    vias = []
    for t in b.GetTracks():
        if t.Type() != pcb.PCB_VIA_T or t.GetNetname() not in ('BUCK_RAW', '+12V_SUP'): continue
        p = t.GetPosition(); dx, dy = inv1(mm(p.x), mm(p.y))
        if abs(dx) < 5.2 and abs(dy) < 3.4: vias.append((t.GetNetname(), dx, dy, t.GetWidth(pcb.F_Cu), t.GetDrill()))
    for n, dx, dy, w, d in vias:
        x, y = fwd2(dx, dy)
        v = pcb.PCB_VIA(b); v.SetPosition(pcb.VECTOR2I(nm(x), nm(y))); v.SetWidth(w); v.SetDrill(d)
        v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); v.SetNet(b.FindNet(n)); b.Add(v)
    print('vias copied', len(vias))
    src = next(z for z in b.Zones() if z.GetNetname() == '+12V_SUP' and z.IsOnLayer(pcb.F_Cu)
               and abs(mm(z.GetBoundingBox().Centre().x) - 67.25) < 1.5 and mm(z.GetBoundingBox().GetTop()) > 50)
    z = src.Duplicate(); o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
    so = src.Outline()
    for i in range(so.TotalVertices()):
        x, y = fwd2(*inv1(mm(so.CVertex(i).x), mm(so.CVertex(i).y))); o.Append(nm(x), nm(y))
    b.Add(z)
    # The In2 BUCK_RAW plane reached y 41 at this x; its notch grows north over the new drain land so the drain vias
    # land in it (In2 is otherwise ground there; In1 and In4 stay whole ground planes).
    d = next(p for p in q2.Pads() if p.GetNumber() == '5' and p.GetSize().x > nm(3))
    bb = d.GetBoundingBox(); x0, y0, x1 = mm(bb.GetLeft()) - .8, mm(bb.GetTop()) - .8, mm(bb.GetRight()) + .8
    raw = next(z for z in b.Zones() if z.GetNetname() == 'BUCK_RAW' and z.IsOnLayer(pcb.In2_Cu) and not z.GetIsRuleArea())
    o = raw.Outline(); pts = [(round(mm(o.CVertex(i).x), 2), round(mm(o.CVertex(i).y), 2)) for i in range(o.TotalVertices())]
    k = pts.index((80.5, 51.8)); assert pts[k + 1] == (80.5, 41.0) and pts[k + 2] == (73.5, 41.0) and 73.5 < x0 < 80.5
    pts[k:k + 2] = [(round(x1, 2), 51.8), (round(x1, 2), round(y0, 2)), (round(x0, 2), round(y0, 2)), (round(x0, 2), 41.0)]
    o.RemoveAllContours(); o.NewOutline()
    for x, y in pts: o.Append(nm(x), nm(y))
    print('In2 BUCK_RAW notch now', [round(v, 2) for v in (x0, y0, x1)])
    # D: the gate resistor beside Q_OVP_FWD_2's gate
    g = next(p for p in q2.Pads() if p.GetNumber() == '4'); gx, gy = mm(g.GetPosition().x), mm(g.GetPosition().y)
    r = add_part(b, c, root, meta, 'R_OVP_G2')
    spot = fs.find(b, 'R_OVP_G2', (gx - 1.6, gy), reach=5, size=size); assert spot
    fs.move(b, 'R_OVP_G2', spot); print('placed R_OVP_G2', spot, 'gate pad', (round(gx, 2), round(gy, 2)))
    # 2, 3: the new small parts beside the parts they join
    for ref, near in NEAR.items():
        add_part(b, c, root, meta, ref)
        spot = fs.find(b, ref, near, reach=6, size=size); assert spot, ref
        fs.move(b, ref, spot); print('placed', ref, spot)
    for f in b.GetFootprints():      # values from the contract
        rr = c.byref.get(f.GetReference())
        if rr and f.GetValue() != rr['value']: f.SetValue(rr['value'])
    from common import overlaps
    new = set(NEAR) | set(MOVE) | {'Q_OVP_FWD_2', 'R_OVP_G2'}
    print('courtyard overlaps', [o for o in overlaps(b) if set(o) & new])
    fill(b); pcb.SaveBoard(str(WORK / f'{NAME}.kicad_pcb'), b)
    for p in OUT.glob('*.kicad_sch'): shutil.copy2(p, WORK / p.name)
    if not (WORK / 'lib.pretty').exists(): shutil.copytree(OUT / 'lib.pretty', WORK / 'lib.pretty')
    (WORK / 'base-dangling.json').write_text(json.dumps(sorted(base)))


def route_stage():
    import route
    from link_xt30 import drc, summary, unstub, fill, island_vias
    c = Contract(SRC); c.out = WORK; c.pcb = WORK / f'{NAME}.kicad_pcb'; c.config['max_expansions'] = 80_000_000
    c.classes['VBAT_AUX']['clearance'] = .61      # outer-layer battery spacing (pdn2.kicad_dru), held on every layer here
    # signal runs on F.Cu, In2 and In3 only: B.Cu carries the plate-contact copper under the B.Mask windows
    c.config['track_layer_mask'] = 1 | 4 | 8
    tmp = WORK / f'{NAME}.kicad_pcb'
    rep = drc(WORK, NAME, 'start'); print('start: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    base = set(json.loads((WORK / 'base-dangling.json').read_text()))
    for attempt in range(4):
        if not rep['unconnected_items']: break
        b = pcb.LoadBoard(str(tmp)); eng = route.Engine(c, b); added = []
        for d in b.GetDrawings():
            if d.GetLayer() == pcb.B_Mask:
                bb = d.GetBoundingBox()
                eng.poly(box(mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())), -1, 5, .2)
        failed = route.route_open(c, b, eng, rep, time.monotonic() + 600, added); eng.close()
        print('finisher pass', attempt + 1, 'added', len(added), 'failed', failed[:8], flush=True)
        if not added: break
        fill(b); pcb.SaveBoard(str(tmp), b)
        rep = drc(WORK, NAME, f'routed{attempt}'); print('routed: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    b = pcb.LoadBoard(str(tmp)); print('stubs removed', unstub(b, base)); fill(b)
    print('ground island vias', island_vias(b)); fill(b); pcb.SaveBoard(str(tmp), b)
    rep = drc(WORK, NAME, 'final'); print('final: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    for v in rep['violations']:
        if v['severity'] == 'error': print('E', v['type'], [(i['description'][:70], round(i['pos']['x'], 2), round(i['pos']['y'], 2)) for i in v['items']])
    for u in rep['unconnected_items']: print('U', [(i['description'][:70], round(i['pos']['x'], 2), round(i['pos']['y'], 2)) for i in u['items']])
    for u in rep['schematic_parity']: print('P', u['description'], [i['description'][:60] for i in u['items']])


def adopt():
    from link_xt30 import summary
    rep = json.loads((WORK / 'drc-final.json').read_text())
    s = summary(rep)
    if s[:3] != (0, 0, 0): raise SystemExit(f'not adopted: DRC {s}')
    shutil.copy2(WORK / f'{NAME}.kicad_pcb', OUT / f'{NAME}.kicad_pcb')
    b = pcb.LoadBoard(str(OUT / f'{NAME}.kicad_pcb'))
    placed = set(NEAR) | set(MOVE) | {'Q_OVP_FWD_2', 'R_OVP_G2'}
    for path in (OUT / 'positions.csv', E / 'layout/pdn2/positions.csv'):
        rs = [r for r in rows(path) if r['ref'] not in GONE]; have = {r['ref'] for r in rs}
        for ref in sorted(placed - have): rs.append(dict(ref=ref, x=0, y=0, rotation=0, side='top'))
        for r in rs:
            if r['ref'] not in placed: continue
            f = b.FindFootprintByReference(r['ref']); q = f.GetPosition(); a = round(f.GetOrientationDegrees(), 3) % 360
            r.update(x=round(mm(q.x), 3), y=round(mm(q.y), 3), rotation=float(a))
        write(path, rs, ['ref', 'x', 'y', 'rotation', 'side'])
    c = Contract(SRC); mf = json.loads(c.manifest.read_text())
    mf.update(inputs=c.input_hashes(), parts=len(c.parts), pins=len(c.pins), nets=len(c.nets)); dump(c.manifest, mf)
    print('adopted; DRC', s)


if __name__ == '__main__':
    {'sources': sources, 'board': board, 'route': route_stage, 'adopt': adopt}[sys.argv[1]]()
