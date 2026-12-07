#!/usr/bin/env python3
"""Add the six-outlet breakout (D77) copper, rule areas, indicator tracks and silk to the placed board (after gen.py and place.py).

Layers: F.Cu and B.Cu carry VBUS_MOTOR, PWR_GND and the six outlet pours side by side; In1.Cu and In3.Cu are
PWR_GND planes, In2.Cu and In4.Cu VBUS_MOTOR planes. Run from electronics/tools with the tool environment.
"""
import argparse
import math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
TOOLS = HERE.parent.parent / 'tools'
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(TOOLS))
from geometry import *
from common import Contract, LAYERS, nm, mm, vec, fill, render
import pcbnew as pcb
from shapely.geometry import box, Point, Polygon, MultiPolygon, LineString
from shapely.ops import unary_union
from shapely import affinity

GAP = 0.6          # copper gap between different nets on the outer layers (58.8 V)
VIA = (0.8, 0.4)   # MAIN / GNDMAIN via
TRACK = 0.3        # indicator tracks (D76)
FIDUCIALS = ((22.0, 27.0), (85.8, 34.5), (18.0, 64.0))


def mirror(g, c):
    return affinity.scale(g, -1, -1, origin=(c, H / 2))


def regions():
    """Return {net: geometry} for the outer layers, before the gaps are cut."""
    R = {}
    def add(net, g): R[net] = unary_union([R.get(net, Polygon()), g])
    c0 = COLS[0]; xr0 = round((COLS[0] + COLS[1]) / 2, 4)
    # W end and column 0 (both column 0 fuses rot 0; cap SW; PLUS at the S end).
    # W end: GND round P_IN_MINUS stops 7.5 mm below its centre, so VBUS from P_IN_PLUS enters column 0 over a 7.7 mm front.
    # Column 0 features keep their offsets from c0 (163 mm board: c0 33.58); xw is the W-end GND / VBUS line, 8.8 mm east of the link pads.
    xw = LINK['P_IN_MINUS'][0] + 8.8; xa, xb = c0 - 9.08, c0 - 11.75
    add('PWR_GND', unary_union([box(0, 0, xr0, 10.2), box(0, 0, c0 + 1.47, 15.6), box(0, 15.6, xw, 42.0),
                                box(c0 - 1.47, 54.75, xr0, H), box(xb, 58.8, xr0, H)]))
    add('VBUS_MOTOR', unary_union([box(xw, 15.6, c0, 50.3), box(c0, 23.6, xr0, 30.5),
                                   box(0, 42.0, xw, 50.3), box(0, 50.3, xa, 58.8), box(0, 58.8, xb, H)]))
    add('VBUS_X30_1', unary_union([box(c0 + 1.47, 10.2, xr0, 15.6), box(c0, 15.6, xr0, 23.6)]))
    add(f'VBUS_X30_{1 + NCOL}', unary_union([box(c0, 30.5, xr0, 50.3), box(xa, 50.3, xr0, 54.75), box(xa, 54.75, c0 - 1.47, 58.8)]))
    for j in range(1, NCOL):
        c = COLS[j]; xl, xr = round(c - PITCH / 2, 4), round(c + PITCH / 2, 4)
        if j == NCOL - 1: xr = W
        # N band: the indicator group's outlet pads (LED K, D A) sit in the outlet pour, R pad 1 in the VBUS pour.
        gnd = unary_union([box(xl, 0, c + 1.47, 20.0), box(xl, 0, xr, 10.2)])
        add('PWR_GND', gnd); add('PWR_GND', mirror(gnd, c).intersection(box(xl if j < NCOL - 1 else c - PITCH / 2, 0, xr, H)))
        for south, k in ((False, j + 1), (True, j + 1 + NCOL)):
            step = c - 2.6 + (-1 if south else 1) * INDICATOR_SHIFT_X.get(k, 0)
            out = unary_union([box(c + 1.47, 10.2, xr, 31.6), box(c, 22.6, c + 1.47, 31.6),
                               box(step, 20.0, c + 1.47, 23.6)])
            vb = unary_union([box(xl, 22.6, step, H / 2), box(step, 23.6, c, H / 2),
                              box(c, 31.6, xr, H / 2), box(xl, 20.0, step, 22.6)])
            if south:
                clip = box(c - PITCH / 2, 0, xr, H)
                out, vb = mirror(out, c).intersection(clip), mirror(vb, c).intersection(clip)
            add(f'VBUS_X30_{k}', out)
            add('VBUS_MOTOR', vb)
    # Column 0 indicator stacks in the gap x 43.4..47.25: each pad sits in its own net's pour.
    sa, sb = GAP_X - 1.93, GAP_X + 1.92
    S = box(sa, 21.2, sb, 47.3)
    for n in list(R): R[n] = R[n].difference(S)
    add('VBUS_X30_1', box(sa, 21.2, sb, 27.4)); add('VBUS_MOTOR', box(sa, 27.4, sb, 41.4))
    add(f'VBUS_X30_{1 + NCOL}', box(sa, 41.4, sb, 47.3))
    # H_BRK_3 reaches the east board edge. Leave 3.0 mm of outlet copper
    # on its west side at the centreline, including the 0.3 mm erosion in cut().
    hx, hy = HOLES[2]
    shoulder = box(hx - HOLE_KEEP - 3.0 - GAP / 2, hy - 3.3, COLS[-1] + 1.47, 20.0)
    R['PWR_GND'] = R['PWR_GND'].difference(shoulder)
    add('VBUS_X30_3', shoulder)
    return R


def cut(R):
    """Shrink every net by GAP/2 inside the board so different nets keep GAP apart. Regions must not overlap."""
    nets = sorted(R)
    for i, a in enumerate(nets):
        for b_ in nets[i + 1:]:
            ov = R[a].intersection(R[b_]).area
            if ov > 1e-6: raise ValueError(f'regions overlap: {a} / {b_} {ov:.3f} mm2')
    inset = box(0.2, 0.2, W - 0.2, H - 0.2)
    return {net: g.buffer(0.001, join_style=2).intersection(inset).buffer(-GAP / 2 - 0.001, join_style=2) for net, g in R.items()}


def polys(g):
    if g.is_empty: return []
    return [g] if isinstance(g, Polygon) else [p for p in g.geoms if isinstance(p, Polygon) and p.area > 1]


def add_zone(b, net, layer, poly, name, clearance, priority=0):
    z = pcb.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet(net)); z.SetZoneName(name)
    o = z.Outline(); o.NewOutline()
    for x, y in list(poly.exterior.coords)[:-1]: o.Append(nm(x), nm(y))
    for hole in poly.interiors:
        o.NewHole()
        for x, y in list(hole.coords)[:-1]: o.Append(nm(x), nm(y))
    z.SetLocalClearance(nm(clearance)); z.SetMinThickness(nm(0.25)); z.SetAssignedPriority(priority)
    z.SetPadConnection(pcb.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(nm(0.5)); z.SetThermalReliefSpokeWidth(nm(1.0))
    z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
    b.Add(z); return z


def power_joins(board):
    """Use top-side soldering reliefs and direct joins on the other layers."""
    for zone in board.Zones():
        if zone.GetIsRuleArea():
            continue
        top = zone.IsOnLayer(pcb.F_Cu)
        zone.SetPadConnection(pcb.ZONE_CONNECTION_THERMAL if top else pcb.ZONE_CONNECTION_FULL)
        if top:
            zone.SetThermalReliefSpokeWidth(nm(1.5))
    for footprint in board.GetFootprints():
        if not footprint.GetReference().startswith(('XF_X30_', 'J_LIMB_XT30_', 'C_BRK_BULK')):
            continue
        for pad in footprint.Pads():
            if pad.GetNetname().startswith(('VBUS_', 'PWR_GND')):
                pad.SetLocalZoneConnection(pcb.ZONE_CONNECTION_INHERITED)
                pad.SetLocalThermalSpokeWidthOverride(nm(1.5))
                pad.SetThermalGap(nm(0.5))


def rule_area(b, name, poly, layers, tracks=True, vias=True, pour=True):
    z = pcb.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName(name)
    ls = pcb.LSET()
    for l in layers: ls.AddLayer(l)
    z.SetLayerSet(ls); z.SetDoNotAllowTracks(tracks); z.SetDoNotAllowVias(vias); z.SetDoNotAllowCopperPour(pour)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    o = z.Outline(); o.NewOutline()
    for x, y in list(poly.exterior.coords)[:-1]: o.Append(nm(x), nm(y))
    b.Add(z); return z


def pad_xy(b, ref, num):
    f = b.FindFootprintByReference(ref)
    p = [q for q in f.Pads() if q.GetNumber() == str(num)][0]
    return (mm(p.GetPosition().x), mm(p.GetPosition().y))


def track(b, net, pts, width=TRACK, layer=pcb.F_Cu):
    for a, d in zip(pts, pts[1:]):
        t = pcb.PCB_TRACK(b); t.SetStart(vec(*a)); t.SetEnd(vec(*d)); t.SetLayer(layer); t.SetWidth(nm(width))
        t.SetNet(b.FindNet(net)); b.Add(t)


def via(b, net, xy, size=VIA):
    v = pcb.PCB_VIA(b); v.SetPosition(vec(*xy)); v.SetWidth(nm(size[0])); v.SetDrill(nm(size[1]))
    v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); v.SetNet(b.FindNet(net)); b.Add(v); return v


def text(b, s, xy, size=1.0, angle=0, align='left', layer=pcb.F_SilkS, width=None):
    """Silk text; JLC minimum 1.0 mm high, 0.153 mm stroke."""
    t = pcb.PCB_TEXT(b); t.SetText(s); t.SetLayer(layer); t.SetPosition(vec(*xy))
    t.SetTextSize(pcb.VECTOR2I(nm(width or size), nm(size))); t.SetTextThickness(nm(0.16 if size < 1.2 else 0.2))
    t.SetTextAngleDegrees(angle)
    t.SetHorizJustify({'left': pcb.GR_TEXT_H_ALIGN_LEFT, 'right': pcb.GR_TEXT_H_ALIGN_RIGHT, 'center': pcb.GR_TEXT_H_ALIGN_CENTER}[align])
    b.Add(t); return t


def rect(b, x0, y0, x1, y1, layer=pcb.F_SilkS):
    s = pcb.PCB_SHAPE(b); s.SetShape(pcb.SHAPE_T_RECT); s.SetStart(vec(x0, y0)); s.SetEnd(vec(x1, y1))
    s.SetLayer(layer); s.SetWidth(nm(0.16)); b.Add(s)


def tickboxes(b, x, y):
    """Two empty tick boxes marked 20 and 40, left edge at x, centre line y."""
    for i, label in enumerate(('20', '40')):
        x0 = x + 4.0 * i
        rect(b, x0, y - 0.65, x0 + 1.3, y + 0.65); text(b, label, (x0 + 1.6, y), 1.0)


def fiducial(b, x, y):
    # The contract requires a parts.csv entry for every footprint. Use board
    # graphics so the optical marks have no schematic, BOM or position entries.
    for layer, radius in ((pcb.F_Cu, 0.5), (pcb.F_Mask, 1.0)):
        circle = pcb.PCB_SHAPE(b)
        circle.SetShape(pcb.SHAPE_T_CIRCLE)
        circle.SetStart(vec(x, y)); circle.SetEnd(vec(x + radius, y))
        circle.SetWidth(0); circle.SetFilled(True); circle.SetLayer(layer)
        b.Add(circle)


def indicator_tracks(b, k, o):
    """0.3 mm FLED_X30_k tracks joining R pad 2, LED anode and D cathode; the other pads sit in their pours."""
    R, L, D = f'R_FUSE_X30_{k}', f'LED_FUSE_X30_{k}', f'D_FUSE_X30_{k}'
    fled, outn = f'FLED_X30_{k}', f'VBUS_X30_{k}'
    r1, r2 = pad_xy(b, R, 1), pad_xy(b, R, 2); lk, la = pad_xy(b, L, 1), pad_xy(b, L, 2)
    dk, da = pad_xy(b, D, 1), pad_xy(b, D, 2)
    if o['col'] == 0:
        if o['edge'] == 'N':
            x = GAP_X + 1.5
            track(b, fled, [la, (x - 0.38, la[1]), (x, la[1] + 0.38), (x, dk[1]), dk])
        else:
            # The front-side path would divide the outlet pour between the
            # diode and H_BRK_6. Cross on the back between two off-pad vias.
            d_via = (dk[0], 40.4)
            l_via = (39.75, la[1])
            track(b, fled, [dk, d_via])
            track(b, fled, [la, l_via])
            track(b, fled, [d_via, (l_via[0], d_via[1] + d_via[0] - l_via[0]), l_via], layer=pcb.B_Cu)
            for point in (d_via, l_via):
                via(b, fled, point, (0.6, 0.3))
        track(b, fled, [dk, r2])
        return
    track(b, fled, [r2, la, dk])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--joins-only', type=Path, metavar='PCB', help='update and refill the power joins in an existing board')
    args = parser.parse_args()
    if args.joins_only:
        board = pcb.LoadBoard(str(args.joins_only))
        power_joins(board)
        fill(board)
        if not pcb.SaveBoard(str(args.joins_only), board):
            raise OSError(f'Could not save {args.joins_only}')
        return
    c = Contract(TOOLS / '..' / 'pdn' / 'breakout6'); brd = c.board()
    for z in list(brd.Zones()): brd.RemoveNative(z)
    for t in list(brd.GetTracks()): brd.RemoveNative(t)
    for d in list(brd.GetDrawings()):
        if d.GetLayer() != pcb.Edge_Cuts: brd.RemoveNative(d)
    O = outlets()
    # Indicator pads use 0.5 mm spokes where accessible from the top (D48).
    for f in brd.GetFootprints():
        ref = f.GetReference()
        for p in f.Pads():
            if ref.startswith(('R_FUSE', 'LED_FUSE', 'D_FUSE')):   # small spokes: hand soldering (D48), even reflow heating
                p.SetLocalZoneConnection(pcb.ZONE_CONNECTION_THERMAL); p.SetLocalThermalSpokeWidthOverride(nm(0.5)); p.SetThermalGap(nm(0.5))
                if ref.startswith('LED_FUSE'): p.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)   # boxed in by R and D: one spoke only
    # Rule areas.
    # Circumscribe the radius so polygon chords stay outside it.
    keep = [Point(x, y).buffer((HOLE_KEEP + 0.002) / math.cos(math.pi / 128), 32) for x, y in HOLES]
    for i, g in enumerate(keep, 1): rule_area(brd, f'H_BRK_{i} keep-out', g, LAYERS)
    fid_keep = [Point(x, y).buffer(1.61, 32) for x, y in FIDUCIALS]
    for i, ((x, y), g) in enumerate(zip(FIDUCIALS, fid_keep), 1):
        rule_area(brd, f'Fiducial {i} clearance', g, [pcb.F_Cu])
        fiducial(brd, x, y)
    strips = []
    for k, o in O.items():
        x, y, r = o['fuse']
        for side in (-1, 1):
            g = box(min(x + side * 1.5, x + side * 7.9), y - 0.5, max(x + side * 1.5, x + side * 7.9), y + 0.5)
            strips.append(g); rule_area(brd, f'F_X30_{k} blade tip', g, [pcb.F_Cu], tracks=True, vias=True, pour=False)
    # Outer-layer pours.
    R = cut(regions())
    for li, layer in ((0, pcb.F_Cu), (5, pcb.B_Cu)):
        for net, g in sorted(R.items()):
            for i, p in enumerate(polys(g)): add_zone(brd, net, layer, p, f'{net} {pcb.BOARD.GetStandardLayerName(layer)} {i + 1}', GAP)
    # Inner planes.
    plane = box(0.5, EDGE + 0.5, W - 0.5, H - EDGE - 0.5)
    for layer, net in ((pcb.In1_Cu, 'PWR_GND'), (pcb.In2_Cu, 'VBUS_MOTOR'), (pcb.In3_Cu, 'PWR_GND'), (pcb.In4_Cu, 'VBUS_MOTOR')):
        add_zone(brd, net, layer, plane, f'{net} plane {pcb.BOARD.GetStandardLayerName(layer)}', 0.5)
    power_joins(brd)
    # Indicator tracks.
    for k, o in O.items(): indicator_tracks(brd, k, o)
    # Stitching vias: outer pours to the inner planes of the same net.
    pads = [(Point(mm(p.GetPosition().x), mm(p.GetPosition().y)), max(mm(p.GetSize().x), mm(p.GetSize().y)) / 2, p.GetNetname())
            for f in brd.GetFootprints() for p in f.Pads()]
    tracks = [(LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]), t.GetNetname())
              for t in brd.GetTracks() if t.Type() == pcb.PCB_TRACE_T]
    legend = box(GAP_X + 3.2, H / 2 - 1.2, W - 0.5, H / 2 + 1.2)
    blocked = unary_union(keep + fid_keep + strips + [legend] + [Point(*xy).buffer(7.7) for xy in LINK.values()])
    count = {}
    placed = [(mm(t.GetPosition().x), mm(t.GetPosition().y)) for t in brd.GetTracks() if t.Type() == pcb.PCB_VIA_T]
    for net in ('PWR_GND', 'VBUS_MOTOR'):
        ok = R[net].buffer(-(VIA[0] / 2 + 0.3))
        # 4.5 mm grid over the board, 3 mm grid in the link end and column 0 (x < 48) where all 100 A changes layers.
        grid = [(1.5 + 4.5 * i, 1.5 + 4.5 * j) for i in range(36) for j in range(15)]
        grid += [(1.5 + 3.0 * i, 1.5 + 3.0 * j) for i in range(16) for j in range(23)]
        grid += [(36.0 + DX + 1.8 * i, 23.4 + 1.8 * j) for i in range(7) for j in range(5)]   # column 0 to 1 transfer (post.py: 3.0 A via)
        for gx, gy in grid:
                pt = Point(gx, gy)
                if any(abs(gx - x) < 1.6 and abs(gy - y) < 1.6 for x, y in placed): continue
                if not (EDGE + 0.7 <= gy <= H - EDGE - 0.7) or not ok.covers(pt) or blocked.distance(pt) < VIA[0] / 2 + 0.3: continue
                if any(pt.distance(q) < rad + VIA[0] / 2 + (0.35 if n == net else 0.7) for q, rad, n in pads): continue
                if any(pt.distance(l) < TRACK / 2 + VIA[0] / 2 + 0.7 for l, n in tracks): continue
                via(brd, net, (gx, gy)); placed.append((gx, gy)); count[net] = count.get(net, 0) + 1
    # Silk.
    for k, o in O.items():
        cx = o['c']
        if o['edge'] == 'N': text(brd, 'XT30', (cx - 9.3, 6.4), 1.5, 90, 'center')
        else: text(brd, 'XT30', (cx + 9.3, H - 6.4), 1.5, 90, 'center')
        if o['col'] == 0:
            if o['edge'] == 'N':
                text(brd, 'LIT = FUSE OPEN', (43.2 + DX, 23.7), 1.0, 0, 'right'); tickboxes(brd, 30.0 + DX, 25.6)
            else:
                for i, w in enumerate(('LIT =', 'FUSE', 'OPEN')): text(brd, w, (38.95, 44.2 + 1.25 * i), 1.0, 0, 'right')
                tickboxes(brd, 30.0 + DX, 28.0)
            continue
        if o['col'] == NCOL - 1:
            north = o['edge'] == 'N'
            for i, word in enumerate(('LIT =', 'FUSE', 'OPEN')):
                text(brd, word, (79.4, (15.3 if north else 51.75) + 1.30 * i), 1.0)
            tickboxes(brd, 80.6 if north else 68.6, 22.40 if north else 46.75)
        elif o['edge'] == 'N':
            tx = cx + 3.92
            text(brd, 'LIT =', (tx, 17.9), 1.0); text(brd, 'FUSE OPEN', (tx, 19.3), 1.0); tickboxes(brd, tx, 21.9)
        else:
            tx = cx + 5.0
            tickboxes(brd, tx, H - 21.9); text(brd, 'LIT =', (tx, H - 19.3), 1.0); text(brd, 'FUSE OPEN', (tx, H - 17.9), 1.0)
    text(brd, 'POWER PINS ONLY,', (50.20, 14.65), 1.0, width=0.75)
    text(brd, 'NO STOCK 4-WIRE LEADS', (51.20, 16.15), 1.0, width=0.90)
    cw = COLS[WARN_S_COL]
    text(brd, 'POWER PINS ONLY,', (cw - 2.58, 53.2), 1.0, width=0.9); text(brd, 'NO STOCK 4-WIRE LEADS', (cw - 2.58, 54.45), 1.0, width=0.9)
    text(brd, '58 V ONLY. RS02 20 A, RS03 40 A, RS06 40 A, RS04 40 A', (GAP_X + 3.67, H / 2), 1.0, width=0.8)
    fill(brd); pcb.SaveBoard(str(c.pcb), brd)
    print('stitching vias', count)
    render(c)


if __name__ == '__main__':
    main()
