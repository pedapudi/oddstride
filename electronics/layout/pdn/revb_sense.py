#!/usr/bin/env python3
"""Rev B sense stages on the motor core (P59; pdn/CHANGES.md "Rev B"; sim/circuits/revb/REPORT.md).

Board changes from pdn/superseded/rev-a/pdn.kicad_pcb:
  - The rev A ratio dividers and the ADR02A go (R_VB_*, R_VP_*, R_VW_*, R_CR_*, C_VB, C_VP, C_VW, C_CR, R_CB_TRIM,
    R_CHOP_REF_ESR, C_CHOP_REFIN); U_CHOP_REF becomes an SOT-23 LM4040A on the ADR02A's site.
  - The new stages sit beside the comparator they feed. Where a new part takes a high-voltage input (VBAT_RAW,
    VBAT_PROT, VBUS_MOTOR, BAT_MID_IN) it sits on a removed divider's site, so its pad 1 lands where the old pad 1 was
    and keeps the existing feed track.
  - P62 (precise guards) adds the REF3425 and the TNPW legs, the upper stage's op amp and supply switch, and Q_LWEAK;
    their sites are in revb_sense_positions.json (revb_place.py --add), hand joins for Q_LWEAK in RESTORE and VIAS.
  - Copper: tracks of nets that no longer exist, and tracks of other nets touching a pad whose net changed or a new
    part's pads, are removed; dangling stubs are pruned; the DRC report of the result drives the finisher
    (tools/route.py --open-from).

usage (from electronics/):
  tools/.venv/bin/python layout/pdn/revb_sense.py            build into tools/out/pdn/revb-work and run DRC
  tools/.venv/bin/python layout/pdn/revb_sense.py --strip    the same without the new parts, for layout/pdn/revb_place.py
  tools/.venv/bin/python layout/pdn/revb_sense.py --adopt    copy the work board, schematic and positions into tools/out/pdn
"""
import copy, csv, json, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE)]
from common import Contract, pcb, dump, pad_shape, shape, fill, LAYERS, courtyard
from gen import schematic
from shapely.geometry import Point, LineString, box

mm, nm = pcb.ToMM, pcb.FromMM
SRC, OUT = E / 'pdn', E / 'tools/out/pdn'
BEFORE = E / 'pdn/superseded/rev-a'
WORK = OUT / 'revb-work'

# ref: [x, y, rotation in degrees], from layout/pdn/revb_place.py
NEW = {} if '--strip' in sys.argv else json.loads((HERE / 'revb_sense_positions.json').read_text())


# Pads that reach their pour on another layer through a via beside the pad: (ref, pad, layer of the pour).
# R_BK_FB.1: VBUS_MOTOR is the B.Cu pour under the brake stage (x 10-25, y 40-75).
STITCH = [('R_BK_FB', '1', pcb.B_Cu),
          # P62: ground and VBAT_PROT pads of the new parts sit in F.Cu pour pieces that the finisher's tracks can cut off
          # from the rest; each takes its own via to the In1 ground plane or the In4 VBAT_PROT pour.
          ('U_TOP', '4', pcb.In1_Cu), ('U_TOP', '5', pcb.In1_Cu), ('Q_TOPG', '2', pcb.In1_Cu), ('R_PRS_B', '2', pcb.In1_Cu),
          ('D_TOP', '2', pcb.In1_Cu), ('R_MID_B2', '2', pcb.In1_Cu), ('C_REF', '2', pcb.In1_Cu),
          ('Q_TOPS', '2', pcb.In4_Cu), ('Q_TOPN', '3', pcb.In4_Cu)]


# Rev A copper put back after pruning. R_OV_TOP.1 took VBAT_PROT on In2 along y 89.35 to the via at (70.15, 90.25);
# the via there reached the bulk feed (In4, via at (74.6, 90.3)) through R_VW_T1's pad, which is gone, so an In2 link
# joins the two vias.
RESTORE = [('VBAT_PROT', pcb.In2_Cu, .3, [(37.9, 93.8), (42.35, 89.35), (67.25, 89.35), (68.25, 88.35), (70.15, 90.25)]),
           ('VBAT_PROT', pcb.In2_Cu, .3, [(70.15, 90.25), (74.6, 90.3)])]
# Rev A copper removed by uuid: the PWR_GND stub and via at (73.5, 89.1)-(73.5, 90.05) served R_VW_T1's ground pad,
# which is gone, and sit on the In2 link above.
DROP = {'0be91bed-096f-4486-8e9d-27c0c1611851', '70e90d3d-ff1a-4989-b397-f66bf662e7a0'}

# P62: Q_LWEAK (SOT-363 at (79.75, 88.5), north row 3-2-1, south row 4-5-6) sits between rev A copper that leaves its
# pads no escape for the finisher: its LW_MID pads 1 and 3 straddle PRS_G (pad 2), and vias of BTN_LED_A and DONE_SNS
# sit 1 mm south of MODE14 (pad 5). The joins are drawn here before routing:
#   - FAULT_N (pad 6): a via onto the rev A In1 FAULT_N track that runs under the part along y 89.6.
#   - LW_MID: a loop north of pad 2; PRS_G takes a via inside the loop (the rev A ground via there is dropped).
#   - MODE14 (pad 5): the DONE_SNS via moves 0.75 mm east, toward U_PDN_IO_EXP pin 6, so a via fits between it and the
#     BTN_LED_A via; B.Cu runs from there under U_PDN_IO_EXP to the MODE14 via at (85.75, 91.65).
DROP |= {'c14212ba-a996-4a8c-8ee4-8c956c2d255f',                                         # PWR_GND via (79.45, 86.45)
         '4d6916c2-6ee3-45bb-8377-0a4d99384d8f', '78678706-ac9f-406c-9e45-586002dd20bc',   # DONE_SNS stub and via at 80.35
         '65e30edc-0c25-4af0-b7d4-01a6d39243ec'}                                         # and its In1 run to x 81.65
RESTORE += [('FAULT_N', pcb.F_Cu, .2, [(80.4, 89.6), (80.85, 89.6)]),
            ('LW_MID', pcb.F_Cu, .2, [(79.1, 87.61), (79.1, 85.75), (80.4, 85.75), (80.4, 87.61)]),
            ('PRS_G', pcb.F_Cu, .2, [(79.75, 87.61), (79.75, 86.5)]),
            ('MODE14', pcb.F_Cu, .2, [(79.75, 89.39), (79.75, 90.0), (80.275, 91.0)]),
            ('MODE14', pcb.B_Cu, .2, [(80.275, 91.0), (80.275, 90.3), (84.0, 90.3), (84.35, 91.65), (85.75, 91.65)]),
            ('DONE_SNS', pcb.F_Cu, .2, [(82.14, 90.97), (81.1, 91.0)]),
            ('DONE_SNS', pcb.In1_Cu, .2, [(81.1, 91.0), (81.65, 90.98)])]
# PR_B (rev B, from R_PR_B pin 2 to Q_PR's base) as the rev B board routed it: R_PR_B's only escape is the via at
# (74.2, 84.75), which the P62 MID_T_B joins otherwise take first.
RESTORE += [('PR_B', pcb.F_Cu, .2, [(73.33, 84.75), (74.2, 84.75)]), ('PR_B', pcb.B_Cu, .2, [(74.2, 84.75), (71.65, 82.2)]),
            ('PR_B', pcb.F_Cu, .2, [(71.65, 82.2), (72.75, 82.2), (73.44, 81.95)])]
# MID_T_B from R_MID_T2 (south) to the R_MID_T3/4/5 trio (north) on In3, laid before routing: Q_WIN_END and the
# DONE and WIN_END runs between them leave no outer-layer path.
RESTORE += [('MID_T_B', pcb.F_Cu, .2, [(75.2, 91.42), (75.45, 90.5)]), ('MID_T_B', pcb.F_Cu, .2, [(74.33, 86.5), (75.25, 86.5)]),
            ('MID_T_B', pcb.In3_Cu, .2, [(75.45, 90.5), (75.45, 86.7), (75.25, 86.5)])]
# MID_SNS: the trio's and R_MID_B2's sense ends joined on In2 and taken to U_CMP_MID pin 3 on B.Cu and In3, laid
# before routing (rev B's MID_SNS run left from R_MID_T pin 2, which is MID_T_A now, and was pruned with it).
RESTORE += [('MID_SNS', pcb.F_Cu, .2, [(72.67, 86.5), (72.95, 86.78), (72.95, 87.55)]),
            ('MID_SNS', pcb.F_Cu, .2, [(73.75, 87.925), (73.33, 87.925), (72.95, 87.55)]),
            ('MID_SNS', pcb.F_Cu, .2, [(76.83, 85.0), (76.1, 85.65)]),
            ('MID_SNS', pcb.In2_Cu, .2, [(72.95, 87.55), (74.85, 85.65), (76.1, 85.65)]),
            ('MID_SNS', pcb.B_Cu, .2, [(72.95, 87.55), (70.9, 89.6), (70.9, 94.45), (68.35, 97.0), (67.2, 97.0),
                                       (64.65, 99.55), (64.0, 99.55)]),
            ('MID_SNS', pcb.In3_Cu, .2, [(64.0, 99.55), (61.87, 99.55), (60.62, 100.8), (58.57, 100.8), (58.42, 100.65)]),
            ('MID_SNS', pcb.F_Cu, .2, [(57.52, 100.64), (58.42, 100.65)])]
VIAS = [('MID_SNS', (72.95, 87.55)), ('MID_SNS', (76.1, 85.65)), ('MID_SNS', (64.0, 99.55)), ('MID_SNS', (58.42, 100.65)),
        ('MID_T_B', (75.45, 90.5)), ('MID_T_B', (75.25, 86.5)), ('PR_B', (74.2, 84.75)), ('PR_B', (71.65, 82.2)), ('FAULT_N', (80.85, 89.6)), ('PRS_G', (79.75, 86.5)), ('MODE14', (80.275, 91.0)), ('DONE_SNS', (81.1, 91.0))]
ISLAND_NETS = ('PWR_GND', 'VBAT_PROT', 'VBAT_RAW', 'VBUS_MOTOR')


def restore(b):
    for t in list(b.GetTracks()):
        if t.m_Uuid.AsString() in DROP: b.RemoveNative(t)
    have = {(t.GetNetname(), t.GetLayer(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)
            for t in b.GetTracks() if t.Type() != pcb.PCB_VIA_T}
    for net, layer, w, pts in RESTORE:
        n = b.FindNet(net)
        if n is None or n.GetNetCode() <= 0: continue   # --strip: the P62 nets are not on the board
        for a, d in zip(pts, pts[1:]):
            A, D = vec(a), vec(d)
            if {(net, layer, A.x, A.y, D.x, D.y), (net, layer, D.x, D.y, A.x, A.y)} & have: continue   # survived pruning
            t = pcb.PCB_TRACK(b); t.SetStart(vec(a)); t.SetEnd(vec(d)); t.SetWidth(nm(w)); t.SetLayer(layer); t.SetNet(n); b.Add(t)
    for net, p in VIAS:
        if b.FindNet(net) is None or b.FindNet(net).GetNetCode() <= 0: continue
        v = pcb.PCB_VIA(b); v.SetPosition(vec(p)); v.SetWidth(nm(.6)); v.SetDrill(nm(.3)); v.SetNet(b.FindNet(net)); b.Add(v)


def stitch_islands(b):
    """A via in each outer-layer pour piece of ISLAND_NETS that has no via or through-hole pad of its net, where the
    via also lands in the same net's pour on another layer and clears other-net copper by 0.3 mm."""
    added = []
    other = {}
    for g in b.GetFootprints():
        for q in g.Pads():
            for L in LAYERS:
                if q.IsOnLayer(L): other.setdefault(L, []).append((q.GetNetname(), pad_shape(q, L)))
    for t in b.GetTracks():
        for L in LAYERS:
            if t.Type() == pcb.PCB_VIA_T or t.GetLayer() == L: other.setdefault(L, []).append((t.GetNetname(), geom(t)))
    fills = {}
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() not in ISLAND_NETS: continue
        for L in LAYERS:
            if z.IsOnLayer(L): fills.setdefault((z.GetNetname(), L), []).append(shape(z.GetFilledPolysList(L)))
    for (n, L), parts in fills.items():
        if L not in (pcb.F_Cu, pcb.B_Cu): continue
        for f in parts:
            for piece in getattr(f, 'geoms', [f]):
                if piece.is_empty: continue
                if any(t.Type() == pcb.PCB_VIA_T and t.GetNetname() == n and piece.intersects(geom(t)) for t in b.GetTracks()): continue
                if any(q.GetNetname() == n and q.GetAttribute() == pcb.PAD_ATTRIB_PTH and piece.intersects(pad_shape(q, L))
                       for g in b.GetFootprints() for q in g.Pads()): continue
                core = piece.buffer(-.45)
                if core.is_empty: continue
                cands = [core.representative_point()] + [Point(x, y) for x, y in list(getattr(core, 'exterior', core.geoms[0].exterior if hasattr(core, 'geoms') else core).coords)[::3]]
                for pt in cands:
                    v = pt.buffer(.3)
                    if not any(any(g.contains(pt) for g in fills.get((n, M), [])) for M in LAYERS if M != L): continue
                    if any(on != n and o.distance(v) < .3 for M in LAYERS for on, o in other.get(M, [])): continue
                    via = pcb.PCB_VIA(b); via.SetPosition(vec((pt.x, pt.y))); via.SetWidth(nm(.6)); via.SetDrill(nm(.3))
                    via.SetNet(b.FindNet(n)); b.Add(via); added.append((n, round(pt.x, 2), round(pt.y, 2)))
                    for M in LAYERS: other.setdefault(M, []).append((n, v))
                    break
    return added


def stitch(b, f, num, layer):
    """Via and track from a pad to the same net's pour on layer, at the nearest clear spot 1-3 mm from the pad."""
    import math
    p = next(q for q in f.Pads() if q.GetNumber() == num); n = p.GetNetname()
    c0 = p.GetPosition(); x0, y0 = mm(c0.x), mm(c0.y)
    pour = [shape(z.GetFilledPolysList(layer)) for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == n and z.IsOnLayer(layer)]
    other = [pad_shape(q, L) for g in b.GetFootprints() for q in g.Pads() if q.GetNetname() != n for L in LAYERS if q.IsOnLayer(L)]
    other += [geom(t) for t in b.GetTracks() if t.GetNetname() != n]
    for r in (1.2, 1.5, 1.8, 2.1, 2.4, 2.7, 3.0):
        for k in range(24):
            x, y = x0 + r * math.cos(k * math.pi / 12), y0 + r * math.sin(k * math.pi / 12)
            v = Point(x, y).buffer(.3)
            if not any(z.buffer(-.4).contains(Point(x, y)) for z in pour): continue
            if any(o.distance(v) < .3 for o in other): continue
            t = LineString([(x0, y0), (x, y)]).buffer(.15)
            if any(o.distance(t) < .25 for o in other if not o.contains(Point(x0, y0))): continue
            via = pcb.PCB_VIA(b); via.SetPosition(vec((x, y))); via.SetWidth(nm(.6)); via.SetDrill(nm(.3)); via.SetNet(p.GetNet()); b.Add(via)
            tr = pcb.PCB_TRACK(b); tr.SetStart(c0); tr.SetEnd(vec((x, y))); tr.SetWidth(nm(.3)); tr.SetLayer(pcb.F_Cu); tr.SetNet(p.GetNet()); b.Add(tr)
            return (round(x, 2), round(y, 2))
    inside = [round(sum(1 for z in pour if z.buffer(-.4).contains(Point(x0 + r * math.cos(k * math.pi / 12), y0 + r * math.sin(k * math.pi / 12)))), 0) for r in (1.2, 2.1, 3.0) for k in range(24)]
    return (f'NONE: no via site beside {f.GetReference()}.{num} at ({x0:.2f}, {y0:.2f}); pours {len(pour)}, ring points inside a pour {sum(inside)}')


def vec(p): return pcb.VECTOR2I(nm(p[0]), nm(p[1]))


def drc(board):
    report = board.with_suffix('.drc.json')
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all',
                    '-o', str(report), str(board)], check=True, capture_output=True)
    return json.loads(report.read_text())


def summary(rep):
    return (sum(v['severity'] == 'error' for v in rep['violations']), len(rep['unconnected_items']),
            len(rep['schematic_parity']), sum(v['severity'] == 'warning' for v in rep['violations']))


def geom(t):
    if t.Type() == pcb.PCB_VIA_T:
        p = t.GetPosition(); return Point(mm(p.x), mm(p.y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)
    a, d = t.GetStart(), t.GetEnd()
    return LineString([(mm(a.x), mm(a.y)), (mm(d.x), mm(d.y))]).buffer(mm(t.GetWidth()) / 2)


def dangling(b):
    """Tracks with an end on no same-net copper, and vias touching nothing of their net."""
    live = {}
    for fp in b.GetFootprints():
        for p in fp.Pads():
            for L in LAYERS:
                if p.IsOnLayer(L): live.setdefault((p.GetNetname(), L), []).append(pad_shape(p, L))
    for z in b.Zones():
        if z.GetIsRuleArea(): continue
        for L in LAYERS:
            if z.IsOnLayer(L): live.setdefault((z.GetNetname(), L), []).append(shape(z.GetFilledPolysList(L)))
    ts = list(b.GetTracks()); segs = {}
    for t in ts:
        if t.Type() == pcb.PCB_VIA_T:
            for L in LAYERS: live.setdefault((t.GetNetname(), L), []).append(geom(t))
        else: segs.setdefault((t.GetNetname(), t.GetLayer()), []).append((t, geom(t)))
    out = []
    for t in ts:
        if t.Type() == pcb.PCB_VIA_T:
            n = t.GetNetname(); g = geom(t)
            if not any(u is not t and u.GetNetname() == n and geom(u).intersects(g) for u in ts) and \
               not any(x.intersects(g) for L in LAYERS for x in live.get((n, L), []) if x is not None and not x.equals(g)):
                out.append(t)
            continue
        k = (t.GetNetname(), t.GetLayer())
        cand = live.get(k, []) + [g for u, g in segs[k] if u is not t]
        if any(not any(g.distance(Point(mm(q.x), mm(q.y))) < 0.01 for g in cand) for q in (t.GetStart(), t.GetEnd())):
            out.append(t)
    return out


def prune(b, keep):
    """Remove copper that dangles after the edits, until none is left. Items that already dangled on the board before
    (keep, by uuid) stay: removing a stub that a live track meets mid-segment would cut that track's connection."""
    total = 0
    while True:
        cut = [t for t in dangling(b) if t.m_Uuid.AsString() not in keep]
        if not cut: return total
        for t in cut: b.RemoveNative(t)
        total += len(cut)
        fill(b)


def build():
    WORK.mkdir(exist_ok=True)
    shutil.copy2(OUT / 'fp-lib-table', WORK / 'fp-lib-table')
    if (WORK / 'lib.pretty').exists(): shutil.rmtree(WORK / 'lib.pretty')
    shutil.copytree(OUT / 'lib.pretty', WORK / 'lib.pretty')
    c = Contract(SRC); draft = copy.copy(c); draft.out = WORK
    root, meta = schematic(draft)
    for n in ('pdn.kicad_pro', 'pdn.kicad_dru'): shutil.copy2(OUT / n, WORK / n)   # the board's rules, after the generator
    nc = {(r['ref'], r['pad']): r['kicad_net'] for r in json.loads((WORK / 'nc-map.json').read_text())}
    path = lambda ref: '/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']
    shutil.copy2(BEFORE / 'pdn.kicad_pcb', WORK / 'pdn.kicad_pcb')   # loaded beside the project so its rules apply
    b = pcb.LoadBoard(str(WORK / 'pdn.kicad_pcb'))
    keep = {t.m_Uuid.AsString() for t in dangling(b)}
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    # 1. parts that leave, or change footprint
    for r, f in list(fps.items()):
        if r not in c.byref or f.GetFPID().GetLibItemName().wx_str() != c.byref[r]['footprint'].split(':', 1)[1]:
            b.RemoveNative(f); del fps[r]
    # 2. nets
    def net(name):
        n = b.FindNet(name)
        if n is None or n.GetNetCode() <= 0 and name:
            n = pcb.NETINFO_ITEM(b, name); b.Add(n)
        return n
    changed = []
    for r, f in fps.items():
        f.SetValue(c.byref[r]['value'])
        for p in f.Pads():
            nc_keep = p.GetNetname() if p.GetNetname().startswith('unconnected-') else ''   # pads sharing a number keep _1/_2
            want = c.pins.get((r, p.GetNumber()), {}).get('net', '') or nc_keep or nc.get((r, p.GetNumber()), '')
            if want and p.GetNetname() != want:
                changed.append(p); p.SetNet(net(want))
    # 3. new parts
    for ref in sorted(c.byref):
        if ref in fps or ref not in NEW: continue
        x, y, rot = NEW[ref]
        f = c.footprint(c.byref[ref]); f.SetPosition(vec((x, y))); f.SetOrientationDegrees(rot)
        f.SetPath(pcb.KIID_PATH(path(ref))); f.Reference().SetVisible(False); f.Value().SetVisible(False)
        b.Add(f); fps[ref] = f
        for p in f.Pads():
            row = c.pins.get((ref, p.GetNumber()))
            p.SetPinFunction(row['pin_name'] if row else ''); p.SetPinType('passive')
            want = (row['net'] if row else '') or nc.get((ref, p.GetNumber()), '')
            if want: p.SetNet(net(want))
            changed.append(p)
    missing = sorted(r for r in c.byref if r not in fps and c.byref[r].get('populate', '1') != '0')
    # 4. copper: dead nets, then other-net copper on changed or new pads (pad plus 0.2 mm), then stubs
    live_nets = {row['net'] for row in c.pins.values()}
    gone = 0
    for t in list(b.GetTracks()):
        if t.GetNetname() and t.GetNetname() not in live_nets:
            b.RemoveNative(t); gone += 1
    areas = [(p.GetNetname(), L, pad_shape(p, L).buffer(.2)) for p in changed for L in LAYERS if p.IsOnLayer(L)]
    for t in list(b.GetTracks()):
        g = geom(t)
        for n, L, a in areas:
            if t.GetNetname() != n and (t.Type() == pcb.PCB_VIA_T or t.GetLayer() == L) and g.intersects(a):
                b.RemoveNative(t); gone += 1; break
    for z in list(b.Zones()):
        if not z.GetIsRuleArea() and z.GetNetname() and z.GetNetname() not in live_nets: b.RemoveNative(z)
    fill(b)
    pruned = prune(b, keep)
    restore(b); fill(b)   # before the stitches, so their via sites see the restored copper
    for ref, num, layer in [x for x in STITCH if x[0] in fps]:
        print(f'{ref}.{num}: via to its pour at', stitch(b, fps[ref], num, layer))
    fill(b)
    print('island vias:', stitch_islands(b))
    fill(b)
    nets = {t.m_Uuid.AsString(): t.GetNetname() for t in b.GetTracks()}
    pcb.SaveBoard(str(WORK / 'pdn.kicad_pcb'), b)
    # Saving propagates nets through touching copper, which hides a short as a renamed item: report any.
    moved = [(u, nets[u], t.GetNetname()) for t in pcb.LoadBoard(str(WORK / 'pdn.kicad_pcb')).GetTracks()
             if (u := t.m_Uuid.AsString()) in nets and nets[u] != t.GetNetname()]
    if moved: print('NET CHANGED ON SAVE (touching copper of two nets):', moved)
    rep = drc(WORK / 'pdn.kicad_pcb')
    print(f'removed {gone} copper items, pruned {pruned}; not yet placed: {missing}')
    print('DRC: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), flush=True)
    return rep


def adopt():
    rep = json.loads((WORK / 'pdn.drc.json').read_text())
    for src in [WORK / 'pdn.kicad_pcb', *WORK.glob('*.kicad_sch'), WORK / 'schematic.net', WORK / 'nc-map.json',
                WORK / 'schematic-check.json']:
        if src.exists(): shutil.copy2(src, OUT / src.name)
    b = pcb.LoadBoard(str(OUT / 'pdn.kicad_pcb'))
    rows = [dict(ref=f.GetReference(), x=round(mm(f.GetPosition().x), 3), y=round(mm(f.GetPosition().y), 3),
                 rotation=f.GetOrientationDegrees(), side='top' if f.GetSide() == 0 else 'bottom') for f in b.GetFootprints()]
    order = [r['ref'] for r in csv.DictReader((OUT / 'positions.csv').open(newline=''))]
    rows.sort(key=lambda r: (order.index(r['ref']) if r['ref'] in order else len(order), r['ref']))
    with (OUT / 'positions.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, ['ref', 'x', 'y', 'rotation', 'side'], lineterminator='\n'); w.writeheader(); w.writerows(rows)
    c = Contract(SRC)
    m = json.loads(c.manifest.read_text())
    m.update(inputs=c.input_hashes(), parts=len(c.parts), pins=len(c.pins), nets=len(c.nets))
    dump(c.manifest, m)
    print('pdn adopted; DRC of the work board: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep))


if __name__ == '__main__':
    adopt() if '--adopt' in sys.argv else build()
