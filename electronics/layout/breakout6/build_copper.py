#!/usr/bin/env python3
"""Build the four-layer six-outlet breakout (D77, D97) from its outlet cell: outline, placement, copper, silk.

Input: ref-before-motif/breakout6.kicad_pcb, used only for its footprints, nets, schematic links and four-layer stackup.
Everything else (outline, positions, pours, planes, tracks, vias, rule areas, legends) is regenerated here from
geometry.py and place_breakout.py, and the result is written to tools/out/breakout6 with positions.csv.

Layers: F.Cu and B.Cu carry the cell pours (outlet, VBUS_MOTOR, PWR_GND); In1.Cu is a PWR_GND plane and In2.Cu a
VBUS_MOTOR plane. In each north cell (south: turned 180 degrees):
  PWR_GND   the edge band under the plug bodies (y < 10.2) and the plug's ground pin (x' < 1.9, y < 14.6)
  outlet    the + pin, the outlet clip and its blade strip (x' 0.6..11.75); on F.Cu down to the lane bottom, taking in
            the LED; on B.Cu a finger past the lane to the C_OUT + pad
  VBUS      the rail clip half (x' < 0.6) and the band between the north and south cells
Run from electronics/tools with the tool environment (.venv/bin/python ../layout/breakout6/build_copper.py).
"""
import math, shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parent.parent
TOOLS = E / 'tools'
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(TOOLS))
from geometry import *
from place_breakout import placement, main as write_layout
from common import Contract, nm, mm, vec, fill, render
import pcbnew as pcb
from shapely.geometry import box, Point, Polygon, LineString
from shapely.ops import unary_union
from shapely import affinity

BASE = HERE / 'ref-before-motif' / 'breakout6.kicad_pcb'
OUT = TOOLS / 'out' / 'breakout6'
WORK = TOOLS / '.work' / 'breakout6-motif'
CU = (pcb.F_Cu, pcb.In1_Cu, pcb.In2_Cu, pcb.B_Cu)
GAP = 0.6          # copper gap between different nets on the outer layers (58.8 V)
VIA = (0.8, 0.4)   # stitching via
TRACK = 0.3        # indicator tracks (D76)
FIDUCIALS = ((44.0, 6.0), (93.5, 34.5), (18.0, 64.0))
XL = COLS[0] - PITCH / 2          # 20.33: west edge of column 0 (link strip to the west)
XR = COLS[-1] + PITCH / 2         # 90.83: east edge of column 2 (east hole strip to the east)
Y_PLUG, Y_GND = 10.2, 14.6        # edge ground band; plug ground pin band
X_GND, X_OUT = 1.9, 0.6           # ground/outlet split beside the + pin; VBUS/outlet split under the fuse
B_FINGER = (5.5, LANE - 3.8, 30.1)  # B.Cu outlet finger to the C_OUT + pad: x' from, y from, y to
Y_FLED, Y_DA = 26.6, 25.2         # indicator rows: FLED track just below the lane, diode-anode strip inside it
DA_W = 1.0                        # diode-anode link: a 1.0 mm outlet pour strip (the outlet class asks 2.9 mm of any track)
Y_TICK, Y_LIT = 22.95, 24.65      # silk rows in the lane (fuse face 21.25, clip silk 22.1): tick boxes, LIT = FUSE OPEN


def turn(g, c):
    return affinity.rotate(g, 180, origin=(c, MID))


def regions(layer):
    """{net: geometry} for one outer layer before the gaps are cut; regions touch but do not overlap."""
    R = {}
    def add(net, g): R[net] = unary_union([R.get(net, Polygon()), g])
    front = layer == pcb.F_Cu
    for k, o in outlets().items():
        c = o['c']; south = o['edge'] == 'S'
        b = lambda x0, y0, x1, y1: box(c + x0, y0, c + x1, y1)
        a = PITCH / 2
        gnd = unary_union([b(-a, 0, a, Y_PLUG), b(-a, Y_PLUG, X_GND, Y_GND)])
        if front:
            out = unary_union([b(X_GND, Y_PLUG, a, Y_GND), b(X_OUT, Y_GND, a, LANE)])
            vb = unary_union([b(-a, Y_GND, X_OUT, MID), b(X_OUT, LANE, a, MID)])
        else:
            fx, fy0, fy1 = B_FINGER
            out = unary_union([b(X_GND, Y_PLUG, a, Y_GND), b(X_OUT, Y_GND, a, fy0), b(fx, fy0, a, fy1)])
            vb = unary_union([b(-a, Y_GND, X_OUT, MID), b(X_OUT, fy0, fx, MID), b(fx, fy1, a, MID)])
        if south:
            gnd, out, vb = turn(gnd, c), turn(out, c), turn(vb, c)
        add('PWR_GND', gnd); add(f'VBUS_X30_{k}', out); add('VBUS_MOTOR', vb)
    # Link strip: ground round MINUS_2 and MINUS, the rail round PLUS. The outlet 4 cell closes the strip's east side
    # on the outer layers, so the rail reaches the column 0 middle band through a corridor east of the MINUS land
    # (0.6 mm off it, and east of its centre so the westward lug and cable lie over ground). East strip: edge
    # ground bands, rail between.
    corridor = box(LINK['P_IN_MINUS'][0], MID, XL, 46.0).difference(Point(*LINK['P_IN_MINUS']).buffer(7.0 + GAP / 2, 64))
    add('PWR_GND', box(0, 0, XL, 46.0).difference(corridor)); add('VBUS_MOTOR', unary_union([box(0, 46.0, XL, H), corridor]))
    add('PWR_GND', unary_union([box(XR, 0, W, Y_PLUG), box(XR, H - Y_PLUG, W, H)]))
    add('VBUS_MOTOR', box(XR, Y_PLUG, W, H - Y_PLUG))
    return R


def cut(R):
    """Shrink every net by GAP/2 inside the board so different nets keep GAP apart. Regions must not overlap."""
    nets = sorted(R)
    for i, a in enumerate(nets):
        for b_ in nets[i + 1:]:
            ov = R[a].intersection(R[b_]).area
            if ov > 1e-6: raise ValueError(f'regions overlap: {a} / {b_} {ov:.3f} mm2')
    inset = box(0.2, EDGE + 0.2, W - 0.2, H - EDGE - 0.2)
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
    """Front-side soldering reliefs; direct joins on the other layers (D48)."""
    for zone in board.Zones():
        if zone.GetIsRuleArea(): continue
        top = zone.IsOnLayer(pcb.F_Cu)
        zone.SetPadConnection(pcb.ZONE_CONNECTION_THERMAL if top else pcb.ZONE_CONNECTION_FULL)
        if top: zone.SetThermalReliefSpokeWidth(nm(1.5))
    for f in board.GetFootprints():
        if not f.GetReference().startswith(('XF_X30_', 'J_LIMB_XT30_', 'C_BRK_BULK')) or f.GetReference() == 'C_BRK_BULK_2':
            continue
        for p in f.Pads():
            if p.GetNetname().startswith(('VBUS_', 'PWR_GND')):
                p.SetLocalZoneConnection(pcb.ZONE_CONNECTION_INHERITED)
                p.SetLocalThermalSpokeWidthOverride(nm(1.5)); p.SetThermalGap(nm(0.5))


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
    p = [q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber() == str(num)][0]
    return (mm(p.GetPosition().x), mm(p.GetPosition().y))


def track(b, net, pts, width=TRACK, layer=pcb.F_Cu):
    for a, d in zip(pts, pts[1:]):
        t = pcb.PCB_TRACK(b); t.SetStart(vec(*a)); t.SetEnd(vec(*d)); t.SetLayer(layer); t.SetWidth(nm(width))
        t.SetNet(b.FindNet(net)); b.Add(t)


def via(b, net, xy, size=VIA):
    v = pcb.PCB_VIA(b); v.SetPosition(vec(*xy)); v.SetWidth(nm(size[0])); v.SetDrill(nm(size[1]))
    v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); v.SetNet(b.FindNet(net)); b.Add(v); return v


def text(b, s, xy, size=1.0, angle=0, align='left', width=None):
    """Silk text; JLC minimum 1.0 mm high, 0.153 mm stroke."""
    t = pcb.PCB_TEXT(b); t.SetText(s); t.SetLayer(pcb.F_SilkS); t.SetPosition(vec(*xy))
    t.SetTextSize(pcb.VECTOR2I(nm(width or size), nm(size))); t.SetTextThickness(nm(0.16 if size < 1.2 else 0.2))
    t.SetTextAngleDegrees(angle)
    t.SetHorizJustify({'left': pcb.GR_TEXT_H_ALIGN_LEFT, 'right': pcb.GR_TEXT_H_ALIGN_RIGHT, 'center': pcb.GR_TEXT_H_ALIGN_CENTER}[align])
    b.Add(t); return t


def rect(b, x0, y0, x1, y1):
    s = pcb.PCB_SHAPE(b); s.SetShape(pcb.SHAPE_T_RECT); s.SetStart(vec(x0, y0)); s.SetEnd(vec(x1, y1))
    s.SetLayer(pcb.F_SilkS); s.SetWidth(nm(0.16)); b.Add(s); return s


def tickboxes(b, x, y):
    """Two empty tick boxes marked 20 and 40, left edge at x, centre line y (D72)."""
    out = []
    for i, label in enumerate(('20', '40')):
        x0 = x + 4.0 * i
        out += [rect(b, x0, y - 0.65, x0 + 1.3, y + 0.65), text(b, label, (x0 + 1.6, y), 1.0)]
    return out


def fiducial(b, x, y):
    """Board graphics, so the optical marks need no schematic, BOM or position entry."""
    for layer, radius in ((pcb.F_Cu, 0.5), (pcb.F_Mask, 1.0)):
        s = pcb.PCB_SHAPE(b); s.SetShape(pcb.SHAPE_T_CIRCLE); s.SetStart(vec(x, y)); s.SetEnd(vec(x + radius, y))
        s.SetWidth(0); s.SetFilled(True); s.SetLayer(layer); b.Add(s)


def indicator_tracks(b, k, o):
    """D76 in the cell frame: 0.3 mm FLED track LED A -> along the lane bottom -> D K -> R pad 2; the diode anode joins
    the outlet pour through a 1.0 mm outlet strip up into the lane. The LED cathode sits in the outlet pour and R pad 1
    in the VBUS_MOTOR pour. Returns the strip geometry."""
    at = cell(o['c'], o['edge'] == 'S')
    la = pad_xy(b, f'LED_FUSE_X30_{k}', 2); dk = pad_xy(b, f'D_FUSE_X30_{k}', 1); da = pad_xy(b, f'D_FUSE_X30_{k}', 2)
    r2 = pad_xy(b, f'R_FUSE_X30_{k}', 2)
    yf, yd = at(0, Y_FLED)[1], at(0, Y_DA)[1]
    track(b, f'FLED_X30_{k}', [la, (la[0], yf), (dk[0], yf), dk])
    track(b, f'FLED_X30_{k}', [dk, r2])
    strip = LineString([da, (da[0], yd), at(2.0, Y_DA)]).buffer(DA_W / 2, cap_style=3, join_style=2)
    add_zone(b, f'VBUS_X30_{k}', pcb.F_Cu, strip, f'Outlet {k} indicator diode anode', GAP, priority=1)
    return strip


def bounds(item):
    bb = item.GetBoundingBox()
    return box(mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))


def main():
    P = placement()
    write_layout()
    WORK.mkdir(parents=True, exist_ok=True)
    for name in ('breakout6.kicad_pro', 'breakout6.kicad_dru', 'fp-lib-table'):
        shutil.copyfile(OUT / name, WORK / name)
    shutil.copytree(OUT / 'lib.pretty', WORK / 'lib.pretty', dirs_exist_ok=True)
    path = WORK / 'breakout6.kicad_pcb'
    shutil.copyfile(BASE, path)
    brd = pcb.LoadBoard(str(path))
    if brd.GetCopperLayerCount() != 4: raise ValueError('base must be the four-layer board')
    keep = [d.Duplicate() for d in brd.GetDrawings()
            if d.GetClass() == 'PCB_TEXT' and d.GetText() in ('POWER PINS ONLY,', 'NO STOCK 4-WIRE LEADS')]
    if len(keep) != 4: raise ValueError('expected the two POWER PINS ONLY legends in the base board')
    for z in list(brd.Zones()): brd.RemoveNative(z)
    for t in list(brd.GetTracks()): brd.RemoveNative(t)
    for d in list(brd.GetDrawings()): brd.RemoveNative(d)
    # Outline.
    s = pcb.PCB_SHAPE(brd); s.SetShape(pcb.SHAPE_T_RECT); s.SetStart(vec(0, EDGE)); s.SetEnd(vec(W, H - EDGE))
    s.SetLayer(pcb.Edge_Cuts); s.SetWidth(nm(0.1)); brd.Add(s)
    # Placement.
    if set(P) != {f.GetReference() for f in brd.GetFootprints()}: raise ValueError('placement does not cover the 59 footprints')
    for f in brd.GetFootprints():
        x, y, r = P[f.GetReference()]
        f.SetPosition(vec(x, y)); f.SetOrientationDegrees(r)
        if f.GetReference().startswith('J_LIMB'):   # pole mark back to its footprint place beside pad 1
            th = math.radians(r); lx, ly = -6.60, -2.20
            for g in f.GraphicalItems():
                if g.GetClass() == 'PCB_TEXT' and g.GetText() == '+' and g.GetLayer() == pcb.F_SilkS:
                    g.SetPosition(vec(x + lx * math.cos(th) + ly * math.sin(th), y - lx * math.sin(th) + ly * math.cos(th)))
    O = outlets()
    for f in brd.GetFootprints():
        ref = f.GetReference()
        for p in f.Pads():
            if ref.startswith(('R_FUSE', 'LED_FUSE', 'D_FUSE')):   # small spokes: hand soldering (D48)
                solid = ref.startswith('LED_FUSE') or (ref.startswith('D_FUSE') and p.GetNumber() == '2')   # pads fed by a strip: one side only
                p.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL if solid else pcb.ZONE_CONNECTION_THERMAL)
                p.SetLocalThermalSpokeWidthOverride(nm(0.5)); p.SetThermalGap(nm(0.5))
            if ref.startswith(('C_OUT_', 'C_BRK_BULK_2')):
                p.SetLocalThermalSpokeWidthOverride(nm(0.5)); p.SetThermalGap(nm(0.35))
    # Rule areas: hole keep-outs on every layer, fiducial clearance, blade-tip strips (F.Cu: own clip net only).
    keep_out = [Point(x, y).buffer((HOLE_KEEP + 0.002) / math.cos(math.pi / 128), 32) for x, y in HOLES]
    for i, g in enumerate(keep_out, 1): rule_area(brd, f'H_BRK_{i} keep-out', g, CU)
    fid_keep = [Point(x, y).buffer(1.61, 32) for x, y in FIDUCIALS]
    for i, ((x, y), g) in enumerate(zip(FIDUCIALS, fid_keep), 1):
        rule_area(brd, f'Fiducial {i} clearance', g, [pcb.F_Cu]); fiducial(brd, x, y)
    strips = []
    for k, o in O.items():
        x, y, r = o['fuse']
        for side in (-1, 1):
            g = box(min(x + side * 1.5, x + side * 7.9), y - 0.5, max(x + side * 1.5, x + side * 7.9), y + 0.5)
            strips.append(g); rule_area(brd, f'F_X30_{k} blade tip', g, [pcb.F_Cu], tracks=True, vias=True, pour=False)
    # Outer pours and inner planes.
    RL = {}
    for layer in (pcb.F_Cu, pcb.B_Cu):
        RL[layer] = cut(regions(layer))
        for net, g in sorted(RL[layer].items()):
            for i, p in enumerate(polys(g)):
                add_zone(brd, net, layer, p, f'{net} {pcb.BOARD.GetStandardLayerName(layer)} {i + 1}', GAP)
    plane = box(0.5, EDGE + 0.5, W - 0.5, H - EDGE - 0.5)
    for layer, net in ((pcb.In1_Cu, 'PWR_GND'), (pcb.In2_Cu, 'VBUS_MOTOR')):
        add_zone(brd, net, layer, plane, f'{net} plane {pcb.BOARD.GetStandardLayerName(layer)}', 0.5)
    power_joins(brd)
    da_strips = [indicator_tracks(brd, k, o) for k, o in O.items()]
    # Silk, per cell (south cells: the same places turned 180 degrees, text kept upright).
    legends = []
    for k, o in O.items():
        c = o['c']; south = o['edge'] == 'S'; at = cell(c, south)
        legends.append(text(brd, 'XT30', (c + 9.3, H - 6.4) if south else (c - 9.3, 6.4), 1.5, 90, 'center'))
        x0, y0 = at(-3.8 if not south else 3.7, Y_TICK)
        legends += tickboxes(brd, x0, y0)
        legends.append(text(brd, 'LIT = FUSE OPEN', at(9.4, Y_LIT), 1.0, 0, 'left' if south else 'right', width=0.8))
    # Rating legend: column 1 middle, between the north resistor, the south C_OUT and H_BRK_6's 3.5 mm washer radius.
    legend = text(brd, '58 V ONLY.\nRS02 20 A,\nRS03 40 A,\nRS06 40 A,\nRS04 40 A', (COLS[1] + 0.45, MID + 1.8), 1.0, 0, 'right', width=0.7)
    legend.SetVertJustify(pcb.GR_TEXT_V_ALIGN_CENTER); legends.append(legend)
    for t in keep: brd.Add(t); legends.append(t)
    # Stitching vias: outer pours to the inner plane of the same net, on a 4.5 mm grid and a 3 mm grid at the link end.
    pads = [(Point(mm(p.GetPosition().x), mm(p.GetPosition().y)), max(mm(p.GetSize().x), mm(p.GetSize().y)) / 2, p.GetNetname())
            for f in brd.GetFootprints() for p in f.Pads()]
    lines = [LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))])
             for t in brd.GetTracks() if t.Type() == pcb.PCB_TRACE_T]
    blocked = unary_union(keep_out + fid_keep + strips + da_strips + [bounds(t).buffer(0.2) for t in legends]
                          + [Point(*xy).buffer(7.7) for xy in LINK.values()])
    count = {}; placed = []
    grid = [(1.5 + 4.5 * i, 1.5 + 4.5 * j) for i in range(int(W / 4.5) + 1) for j in range(16)]
    grid += [(1.5 + 3.0 * i, 1.5 + 3.0 * j) for i in range(17) for j in range(23)]
    for net in ('PWR_GND', 'VBUS_MOTOR'):
        ok = RL[pcb.F_Cu][net].intersection(RL[pcb.B_Cu][net]).buffer(-(VIA[0] / 2 + 0.3))
        for gx, gy in grid:
            pt = Point(gx, gy)
            if any(abs(gx - x) < 1.6 and abs(gy - y) < 1.6 for x, y in placed): continue
            if not ok.covers(pt) or blocked.distance(pt) < VIA[0] / 2 + 0.3: continue
            if any(pt.distance(q) < rad + VIA[0] / 2 + (0.35 if n == net else 0.7) for q, rad, n in pads): continue
            if any(pt.distance(l) < TRACK / 2 + VIA[0] / 2 + 0.7 for l in lines): continue
            via(brd, net, (gx, gy)); placed.append((gx, gy)); count[net] = count.get(net, 0) + 1
    fill(brd)
    if not pcb.SaveBoard(str(path), brd): raise OSError(path)
    shutil.copyfile(path, OUT / 'breakout6.kicad_pcb')
    rows = ['ref,x,y,rotation,side']
    for f in sorted(brd.GetFootprints(), key=lambda f: f.GetReference()):
        rows.append(f'{f.GetReference()},{round(mm(f.GetPosition().x), 4):g},{round(mm(f.GetPosition().y), 4):g},'
                    f'{f.GetOrientationDegrees():.1f},top')
    (OUT / 'positions.csv').write_bytes(('\r\n'.join(rows) + '\r\n').encode())
    print('stitching vias', count)
    render(Contract(E / 'pdn' / 'breakout6'))


if __name__ == '__main__':
    main()
