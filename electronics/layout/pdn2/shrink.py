#!/usr/bin/env python3
"""Shrink pdn2 from 146 x 76 to 124 x 76 mm; rerunnable from ref-before-shrink/.

Owner (2026-12-06), on the empty upper-right area left when USB-C PD moved to the usbpd board (D95):
"PDN2: yes shrink the space."

Length. Both plugs keep their east-facing mating direction and stack along the new east edge, north of
the rigid output cluster (output switches, shunt, clamp window B.Mask 95.7-119.4 x 51-63, H_THERM_3/4):
XT30 courtyard y 0.1-23.6, XT60 courtyard y 23.75-47.25. The XT60's 23.5 mm service courtyard
(18.6 mm deep from the mating face) must clear U_OVP, whose courtyard ends at x 105.12 above y 46.70:
x_E >= 105.12 + 18.6 + 0.04 (mating face 0.5 mm inside the edge, as before) = 123.76 -> 124.0.
South of the plugs, the logic eFuse moves 1.5 mm west so it sits between the shunt (courtyard to 118.78)
and the new edge with 0.8 mm copper-to-edge, and its output runs north in the 4.7 mm strip east of the
shunt to the XT60 pin. Everything west of x 92.5 is untouched.

Moves: XT30 and XT60 to the new NE column; the 12V EXT eFuse cluster and D_EXT_CLAMP to x 94-106 beside the
XT30 pins; H_MOUNT_5 and H_MOUNT_6 into the column west of the plugs; D_LOGIC_OUT, TP_12V_LOGIC and TP_GND
beside the XT60 pins; logic eFuse support parts south of the eFuse; fiducials 2 and 3.
Copper: the moved parts' local tracks are removed, the +12V_LOGIC, +12V_EXT and east GND pours are
redrawn, the In3 +12V_SUP plane is extended to the 12V EXT eFuse, and the board's finisher router joins
the open items. No circuit or part changes.

usage (from electronics/): tools/.venv/bin/python layout/pdn2/shrink.py
"""
import csv, json, shutil, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(HERE), str(E / 'tools'), str(E / 'pdn2')]
from common import Contract, pcb, hashfile, LAYERS
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union
import route

SRC = E / 'pdn2'
OUT = E / 'tools/out/pdn2'
REF = HERE / 'ref-before-shrink'
WORK = OUT / 'shrink-work'
mm, nm = pcb.ToMM, pcb.FromMM

X_OLD, X_E, H_B = 146.0, 124.0, 76.0
LOGIC_DX = -1.5
# Rerouted whole, pad to pad; the 12V EXT off command keeps its original In1.Cu crossing (placement notes).
REROUTE = {'USB_SEQUENCE_OFF'}
MOVES = {
    # plugs: mating face 0.5 mm inside the east edge, as before
    'J_PDN_EXT_XT30': (X_E - 14.55, 11.85, -90.0),
    'J_UMBILICAL_PDN_XT60': (X_E - 15.85, 35.5, -90.0),
    'H_MOUNT_5': (97.0, 4.5, 0.0),
    'H_MOUNT_6': (98.5, 29.5, 0.0),
    # 12V EXT eFuse cluster between the two holes, its output pour north-east to XT30 pin 1
    'U_USBC_EFUSE': (103.2, 12.8, 0.0),
    'C_USBC_DVDT': (104.6, 15.8, -90.0),
    'R_USBC_ILM': (105.55, 11.75, 90.0),
    'C_USBC_EN': (99.55, 13.3, 90.0),
    'R_USBC_EN_B': (97.95, 13.3, 90.0),
    'R_USBC_EN_T': (99.6, 16.6, 0.0),
    'Q_USB_SEQUENCE_OFF': (102.4, 19.9, 180.0),
    'R_USB_SEQUENCE_PD': (98.9, 21.2, 0.0),
    'D_EXT_CLAMP': (104.8, 3.6, 90.0),
    # logic eFuse and its parts
    'U_LOGIC_EFUSE': (122.5 + LOGIC_DX, 59.65, 0.0),
    'R_LOGIC_ILM': (117.0, 63.4, 0.0),
    'R_LOGIC_ILM_B': (117.0, 64.95, 0.0),
    'C_LOGIC_RTRY': (121.25, 63.75, -90.0),
    'C_LOGIC_DVDT': (122.95, 63.75, -90.0),
    'R_LED_12V': (119.2, 66.6, 0.0),
    'LED_12V': (122.3, 66.6, 180.0),
    # output clamp and test pads beside the XT60 pins
    'D_LOGIC_OUT': (102.6, 40.0, 90.0),
    'TP_12V_LOGIC': (99.6, 37.0, 0.0),
    'TP_GND': (99.6, 41.6, 0.0),
}
FIDUCIALS = {(99.0, 5.0): (93.0, 22.0), (124.5, 70.1): (93.0, 73.0)}
# Old silk text -> new position (centre)
LABELS = {'12V EXT': (113.5, 20.3), '12 V TO LOGIC': (113.5, 23.4), '17.5 A MAX': (113.5, 25.8), '12 V': (119.9, 68.2)}
SMALL = {'12 V'}   # LED label, 1.0 mm text between the LED row and H_MOUNT_4
HOLES = ('H_MOUNT_5', 'H_MOUNT_6')
OLD_LOCAL = [(114.5, 26.0, X_OLD, 49.0), (118.9, 47.3, X_OLD, 76.0), (115.3, 57.0, X_OLD, 68.0)]
NEW_LOCAL = [(92.5, 0.0, X_E, 47.3)]
EDGE_KEEP = X_E - 0.35

# Pours (outline, layer -> polygon). Fill clears other nets; rule areas cut holes.
# F.Cu reaches the eFuse output pins (19-24 north, 17-18 east); the fill clears the other pins.
LOGIC_F = [(98.4, 34.6), (105.4, 34.6), (105.4, 29.6), (123.6, 29.6), (123.6, 59.1), (122.55, 59.1), (122.55, 58.1),
           (119.55, 58.1), (119.55, 57.35), (118.95, 57.35), (118.95, 47.45), (105.4, 47.45), (105.4, 39.4), (98.4, 39.4)]
# B.Cu stays 0.9 mm clear of the output-switch clamp window (B.Mask to x 119.4 for y 51-63).
LOGIC_B = [(98.4, 34.6), (105.4, 34.6), (105.4, 29.6), (123.6, 29.6), (123.6, 57.35), (120.3, 57.35), (120.3, 50.4),
           (118.95, 50.4), (118.95, 47.45), (105.4, 47.45), (105.4, 39.4), (98.4, 39.4)]
# Layer-coupling vias along the eFuse-to-XT60 strip (0.8/0.4 mm, as the board's other power vias).
LOGIC_VIAS = [(x, y) for x in (120.6, 121.8, 123.0) for y in (48.3, 49.6, 50.9, 52.2, 53.5, 54.8, 56.1)]
LOGIC_IN3 = [(105.6, 29.6), (123.6, 29.6), (123.6, 57.35), (118.95, 57.35), (118.95, 41.5), (105.6, 41.5)]
EXT_BODY = [(101.8, 4.9), (106.2, 4.9), (106.2, 6.2), (111.3, 6.2), (111.3, 11.3), (104.0, 11.3), (101.8, 11.3)]
EXT_TONGUE = [(101.8, 4.9), (106.2, 4.9), (106.2, 6.2), (111.3, 6.2), (111.3, 11.3), (103.75, 11.3),
              (103.75, 11.9), (103.15, 11.9), (103.15, 11.3), (101.8, 11.3)]
SUP_IN3 = [(91.0, 5.4), (106.3, 5.4), (106.3, 24.4), (105.2, 24.4), (105.2, 46.5), (91.0, 46.5)]


def drc(path, tag):
    report = WORK / f'drc-{tag}.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all',
                    '-o', str(report), str(path)], check=True, capture_output=True)
    return json.loads(report.read_text())


def summary(rep):
    return (sum(v['severity'] == 'error' for v in rep['violations']), len(rep['unconnected_items']),
            len(rep['schematic_parity']), sum(v['severity'] == 'warning' for v in rep['violations']))


def fill(b):
    pcb.ZONE_FILLER(b).Fill(b.Zones())


def project():
    for n in ('pdn2.kicad_pro', 'pdn2.kicad_dru'): shutil.copy2(REF / n, WORK / n)


def zone(b, net, layer, pts, prio, name, clearance=.2):
    z = pcb.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet(net)); z.SetAssignedPriority(prio); z.SetZoneName(name)
    z.SetLocalClearance(nm(clearance)); z.SetMinThickness(nm(.2)); z.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline(); o.NewOutline()
    for x, y in pts: o.Append(nm(x), nm(y))
    b.Add(z); return z


def via(b, net, x, y, d=.8, drill=.4):
    drill = min(drill, d / 2)
    v = pcb.PCB_VIA(b); v.SetPosition(pcb.VECTOR2I(nm(x), nm(y))); v.SetWidth(nm(d)); v.SetDrill(nm(drill))
    v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); v.SetNet(b.FindNet(net)); b.Add(v); return v


def stitch(b, region, pitch=2.5, d=.8, pours_ok=False, limit=999):
    """GND vias on a grid inside region where every layer at the via is GND fill (or a plane), with 0.3 mm to other copper."""
    b.BuildConnectivity()
    gnd, other = {}, {}
    for li, l in enumerate(LAYERS):
        g = [shape_of(z.GetFilledPolysList(l)) for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(l) and z.GetNetname() == 'GND']
        gnd[li] = unary_union(g)
        o = [shape_of(z.GetFilledPolysList(l)) for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(l) and z.GetNetname() != 'GND'
             and not (pours_ok and l != pcb.F_Cu)]
        o += [item_shape(t) for t in b.GetTracks() if t.GetNetname() != 'GND' and (t.Type() == pcb.PCB_VIA_T or t.GetLayer() == l)]
        o += [pad_box(p) for f in b.GetFootprints() for p in f.Pads() if p.IsOnLayer(l) and p.GetNetname() != 'GND']
        o += [Point(mm(p.GetPosition().x), mm(p.GetPosition().y)).buffer(mm(p.GetDrillSize().x) / 2 + .1) for f in b.GetFootprints() for p in f.Pads() if p.GetDrillSize().x]
        other[li] = unary_union(o)
    keep = unary_union([shape_of(z.Outline()) for z in b.Zones() if z.GetIsRuleArea()])
    vias = unary_union([item_shape(t) for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T])
    x0, y0, x1, y1 = region; n = 0
    y = y0
    while y <= y1:
        x = x0
        while x <= x1:
            c = Point(x, y).buffer(d / 2 + .3)
            if n < limit and ((gnd[0].contains(Point(x, y).buffer(d / 2)) if pours_ok else all(gnd[li].contains(Point(x, y).buffer(d / 2)) for li in gnd if not gnd[li].is_empty)) and not any(c.intersects(other[li]) for li in other)
                    and not c.intersects(keep) and not Point(x, y).buffer(d / 2 + .6).intersects(vias)):
                v = via(b, 'GND', x, y); vias = vias.union(item_shape(v)); n += 1
            x += pitch
        y += pitch
    return n


def shape_of(poly):
    out = []
    for i in range(poly.OutlineCount()):
        o = poly.Outline(i); pts = [(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]
        if len(pts) > 2: out.append(Polygon(pts).buffer(0))
    return unary_union(out) if out else Polygon()


def pad_box(p):
    bb = p.GetBoundingBox(); return box(mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))


def outline(z):
    o = z.Outline(); return [(mm(o.CVertex(i).x), mm(o.CVertex(i).y)) for i in range(o.TotalVertices())]


def set_outline(z, pts):
    o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
    for x, y in pts: o.Append(nm(x), nm(y))


def inside(x, y, rects):
    return any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in rects)


def item_shape(t):
    if t.Type() == pcb.PCB_VIA_T:
        p = t.GetPosition(); return Point(mm(p.x), mm(p.y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)
    a, e = t.GetStart(), t.GetEnd()
    return LineString([(mm(a.x), mm(a.y)), (mm(e.x), mm(e.y))]).buffer(mm(t.GetWidth()) / 2)


def update_layout_files():
    for path in (HERE / 'layout.json', OUT / 'layout.json'):
        cfg = json.loads(path.read_text()); cfg['size_mm'] = [X_E, H_B]
        for k in cfg['keepouts']:
            ref = k['name'].split(' ')[0]
            if ref in HOLES:
                x, y, _ = MOVES[ref]; k['rect_mm'] = [x - 4.6, y - 4.6, x + 4.6, y + 4.6]
        path.write_text(json.dumps(cfg, indent=2) + '\n')
    for path in (HERE / 'positions.csv', OUT / 'positions.csv'):
        with path.open(newline='') as f: rows = list(csv.DictReader(f))
        for r in rows:
            if r['ref'] in MOVES:
                x, y, a = MOVES[r['ref']]; r.update(x=round(x, 4), y=round(y, 4), rotation=a)
        with path.open('w', newline='') as f:
            w = csv.DictWriter(f, ['ref', 'x', 'y', 'rotation', 'side'], lineterminator='\n'); w.writeheader(); w.writerows(rows)


def place(b):
    old = {}
    for ref, (x, y, a) in MOVES.items():
        f = b.FindFootprintByReference(ref); p = f.GetPosition()
        old[ref] = (mm(p.x), mm(p.y))
        f.SetOrientationDegrees(a); f.SetPosition(pcb.VECTOR2I(nm(x), nm(y)))
    # Hole rule areas travel with their holes.
    for z in b.Zones():
        name = z.GetZoneName()
        for ref in HOLES:
            if name.startswith(ref + ' '):
                dx = MOVES[ref][0] - old[ref][0]; dy = MOVES[ref][1] - old[ref][1]
                z.Move(pcb.VECTOR2I(nm(dx), nm(dy)))
    # Fiducials: the F.Cu dot, its F.Mask opening and the clearance rule area.
    for (ox, oy), (nx, ny) in FIDUCIALS.items():
        d = pcb.VECTOR2I(nm(nx - ox), nm(ny - oy))
        for g in list(b.GetDrawings()):
            c = g.GetBoundingBox().GetCenter()
            if g.GetLayer() in (pcb.F_Cu, pcb.F_Mask) and abs(mm(c.x) - ox) < .3 and abs(mm(c.y) - oy) < .3: g.Move(d)
        for z in b.Zones():
            c = z.GetBoundingBox().GetCenter()
            if z.GetIsRuleArea() and z.GetZoneName().startswith('Fiducial') and abs(mm(c.x) - ox) < .3 and abs(mm(c.y) - oy) < .3:
                z.Move(d)
    for g in list(b.GetDrawings()):
        if isinstance(g, pcb.PCB_TEXT) and g.GetText() in LABELS and g.GetLayer() == pcb.F_SilkS:
            x, y = LABELS[g.GetText()]; g.SetTextAngleDegrees(0)
            g.SetHorizJustify(pcb.GR_TEXT_H_ALIGN_CENTER); g.SetVertJustify(pcb.GR_TEXT_V_ALIGN_CENTER)
            g.SetPosition(pcb.VECTOR2I(nm(x), nm(y)))
            if g.GetText() in SMALL: g.SetTextSize(pcb.VECTOR2I(nm(1.0), nm(1.0))); g.SetTextThickness(nm(.15))
    # Outline.
    for g in b.GetDrawings():
        if g.GetLayer() != pcb.Edge_Cuts: continue
        s, e = g.GetStart(), g.GetEnd()
        if abs(mm(s.x) - X_OLD) < .01: s = pcb.VECTOR2I(nm(X_E), s.y)
        if abs(mm(e.x) - X_OLD) < .01: e = pcb.VECTOR2I(nm(X_E), e.y)
        g.SetStart(s); g.SetEnd(e)
    return old


def rip(b, old):
    moved = {r for r in MOVES}
    local = set(); shared = set()
    pads_of = {}
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname(): pads_of.setdefault(p.GetNetname(), set()).add(f.GetReference())
    for n, refs in pads_of.items():
        if n in ('GND', '') or n.startswith('unconnected-'): continue
        if refs & moved: (local if refs <= moved else shared).add(n)
    regions = OLD_LOCAL + NEW_LOCAL
    # Geometric conflicts with the new placement: pads (+0.25), hole keepouts, beyond the edge.
    blocks = {li: [] for li in range(len(LAYERS))}
    for ref in moved:
        f = b.FindFootprintByReference(ref)
        for p in f.Pads():
            for li, layer in enumerate(LAYERS):
                if p.IsOnLayer(layer):
                    bb = p.GetBoundingBox(); blocks[li].append(box(mm(bb.GetLeft()) - .3, mm(bb.GetTop()) - .3, mm(bb.GetRight()) + .3, mm(bb.GetBottom()) + .3))
    for z in b.Zones():
        if z.GetIsRuleArea() and (z.GetZoneName().split(' ')[0] in HOLES or z.GetZoneName().startswith('Fiducial')):
            bb = z.GetBoundingBox(); r = box(mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
            for li in blocks: blocks[li].append(r)
    blocks = {li: unary_union(v) for li, v in blocks.items()}
    pours = {pcb.F_Cu: Polygon(LOGIC_F).union(Polygon(EXT_BODY)), pcb.B_Cu: Polygon(LOGIC_F).union(Polygon(EXT_BODY)),
             pcb.In3_Cu: Polygon(LOGIC_IN3).union(Polygon(SUP_IN3))}
    n = 0
    for t in list(b.GetTracks()):
        net = t.GetNetname(); s, e = t.GetStart(), t.GetEnd()
        ends = [(mm(s.x), mm(s.y)), (mm(e.x), mm(e.y))]
        kill = net in local or net in REROUTE
        if net in shared and net not in REROUTE:
            kill = any(inside(x, y, regions) for x, y in ends)
        if net == '+12V_SUP':
            kill = any(inside(x, y, [(113.0, 0, X_OLD, 50.7), (119.0, 56.8, X_OLD, 68.0), (92.5, 0, X_OLD, 41.5)]) for x, y in ends)
        if not kill:
            g = item_shape(t)
            if g.bounds[2] > EDGE_KEEP: kill = True
            elif t.Type() == pcb.PCB_VIA_T:
                kill = any(g.intersects(blocks[li]) for li in blocks) or (net == 'GND' and any(g.intersects(p) for p in pours.values()))
            else:
                li = LAYERS.index(t.GetLayer())
                kill = g.intersects(blocks[li]) or (net == 'GND' and t.GetLayer() in pours and g.intersects(pours[t.GetLayer()]))
                if not kill and net == 'GND' and inside(*ends[0], NEW_LOCAL) and inside(*ends[1], NEW_LOCAL): kill = True
        if kill: b.RemoveNative(t); n += 1
    return n, local, shared


def zones(b):
    prio = {}
    for z in list(b.Zones()):
        if z.GetIsRuleArea(): continue
        net, name = z.GetNetname(), z.GetZoneName()
        if net in ('+12V_LOGIC', '+12V_EXT'):
            prio[net] = max(prio.get(net, 0), z.GetAssignedPriority()); b.RemoveNative(z); continue
        pts = outline(z); x1 = max(x for x, _ in pts)
        x0 = min(x for x, _ in pts)
        # The old 12V EXT eFuse via landing. Keep the In3 tongue from the shunt (x 113.3-118.5): it is the
        # only In3 link from the shunt output to the y 41.8-46.5 band that feeds the fans and the outlet.
        if net == '+12V_SUP' and name == '+12V_SUP U_USBC_EFUSE via landing':
            b.RemoveNative(z); continue
        if net == '+12V_SUP' and x1 > 119.0:
            set_outline(z, [(x + LOGIC_DX if x > 119.0 else x, y) for x, y in pts]); continue
        if x1 > EDGE_KEEP:
            set_outline(z, [(min(x, X_E - .5), y) for x, y in pts])
    pl = prio.get('+12V_LOGIC', 30); pe = prio.get('+12V_EXT', 40)
    zone(b, '+12V_LOGIC', pcb.F_Cu, LOGIC_F, pl, '+12V_LOGIC F.Cu')
    zone(b, '+12V_LOGIC', pcb.B_Cu, LOGIC_B, pl, '+12V_LOGIC B.Cu')
    for x, y in LOGIC_VIAS: via(b, '+12V_LOGIC', x, y)
    zone(b, '+12V_LOGIC', pcb.In3_Cu, LOGIC_IN3, pl, '+12V_LOGIC In3.Cu')
    zone(b, '+12V_EXT', pcb.F_Cu, EXT_TONGUE, pe, '+12V_EXT F.Cu')
    zone(b, '+12V_EXT', pcb.B_Cu, EXT_BODY, pe, '+12V_EXT B.Cu')
    # 12V EXT eFuse input: the via landing south of pad 5, as before the move, onto the In3 feed.
    ex, ey = MOVES['U_USBC_EFUSE'][:2]
    # Pad 5 can only be fed from its south end (the +12V_EXT pour lies north), so all 5.17 A drops to the
    # In3 feed here: four 0.8/0.4 vias (3 A limit each) carry about 1.3 A each.
    land = [(ex - 1.7, ey + 1.03), (ex + .17, ey + 1.03), (ex + .17, ey + 4.2), (ex - 1.7, ey + 4.2)]
    zone(b, '+12V_SUP', pcb.F_Cu, land, pe, '+12V_SUP U_USBC_EFUSE via landing')
    for dx in (-1.25, -.25):
        for dy in (2.5, 3.55): via(b, '+12V_SUP', ex + dx, ey + dy)
    # ILM pin 9 runs straight east to R_USBC_ILM pad 1, level with it.
    a = [q for q in b.FindFootprintByReference('U_USBC_EFUSE').Pads() if q.GetNumber() == '9'][0].GetPosition()
    e = [q for q in b.FindFootprintByReference('R_USBC_ILM').Pads() if q.GetNumber() == '1'][0].GetPosition()
    t = pcb.PCB_TRACK(b); t.SetStart(a); t.SetEnd(pcb.VECTOR2I(e.x, a.y)); t.SetLayer(pcb.F_Cu); t.SetWidth(nm(.2))
    t.SetNet(b.FindNet('USBC_ILM')); b.Add(t)
    # GND pin 2 to its own via 0.9 mm west, as before the move (pin 8 joins the pour east of the package).
    a = [q for q in b.FindFootprintByReference('U_USBC_EFUSE').Pads() if q.GetNumber() == '2'][0].GetPosition()
    v = via(b, 'GND', mm(a.x) - 1.1, mm(a.y), .6, .3)
    t = pcb.PCB_TRACK(b); t.SetStart(a); t.SetEnd(v.GetPosition()); t.SetLayer(pcb.F_Cu); t.SetWidth(nm(.25))
    t.SetNet(b.FindNet('GND')); b.Add(t)
    sup = [z for z in b.Zones() if z.GetNetname() == '+12V_SUP' and z.IsOnLayer(pcb.In3_Cu) and not z.GetIsRuleArea()]
    zone(b, '+12V_SUP', pcb.In3_Cu, SUP_IN3, max(z.GetAssignedPriority() for z in sup), '+12V_SUP In3.Cu 12V EXT feed')


def window_keepouts(b):
    """Temporary B.Cu track and via keep-outs over the plate contact windows, for the finisher only."""
    from bay_board import CONTACTS
    out = []
    for x0, y0, x1, y1 in CONTACTS[:4]:
        z = pcb.ZONE(b); z.SetIsRuleArea(True); z.SetLayer(pcb.B_Cu); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
        z.SetDoNotAllowCopperPour(False); z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
        o = z.Outline(); o.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): o.Append(nm(x), nm(y))
        b.Add(z); out.append(z)
    return out


def remask_output_window(b):
    """Regenerate the B.Mask strips of the output-switch window from the current copper (d84_board.mask_windows rule)."""
    import d84_board
    from bay_board import CONTACTS
    rect = CONTACTS[3]
    for g in list(b.GetDrawings()):
        if g.GetLayer() == pcb.B_Mask and isinstance(g, pcb.PCB_SHAPE) and g.IsFilled():
            bb = g.GetBoundingBox()
            if mm(bb.GetLeft()) >= rect[0] - .01 and mm(bb.GetRight()) <= rect[2] + .01 and mm(bb.GetTop()) >= rect[1] - .01 and mm(bb.GetBottom()) <= rect[3] + .01:
                b.RemoveNative(g)
    saved = d84_board.PLATE_WINDOWS; d84_board.PLATE_WINDOWS = (rect,)
    try: d84_board.mask_windows(b)
    finally: d84_board.PLATE_WINDOWS = saved


def gnd_islands(b):
    b.BuildConnectivity()
    anchors = [Point(mm(t.GetPosition().x), mm(t.GetPosition().y)) for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == 'GND']
    anchors += [Point(mm(p.GetPosition().x), mm(p.GetPosition().y)) for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == 'GND' and p.GetDrillSize().x]
    out = []
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != 'GND': continue
        for l in (pcb.F_Cu, pcb.B_Cu):
            if not z.IsOnLayer(l): continue
            g = shape_of(z.GetFilledPolysList(l))
            for part in getattr(g, 'geoms', [g]):
                if not part.is_empty and not any(part.contains(a) for a in anchors):
                    out.append((b.GetLayerName(l), round(part.centroid.x, 2), round(part.centroid.y, 2), round(part.area, 2)))
    return out


def unstub(b, base):
    k = 0
    while True:
        now = dangling(b) - base; dead = [t for t in b.GetTracks() if t.m_Uuid.AsString() in now]
        if not dead: return k
        for t in dead: b.RemoveNative(t)
        k += len(dead)


def dangling(board):
    board.BuildConnectivity(); cn = board.GetConnectivity()
    return {t.m_Uuid.AsString() for t in board.GetTracks() if cn.TestTrackEndpointDangling(t, False)}


def main():
    WORK.mkdir(exist_ok=True)
    for n in ('fp-lib-table',): shutil.copy2(OUT / n, WORK / n)
    if (WORK / 'lib.pretty').exists(): shutil.rmtree(WORK / 'lib.pretty')
    shutil.copytree(OUT / 'lib.pretty', WORK / 'lib.pretty')
    shutil.copy2(REF / 'layout.json', HERE / 'layout.json'); shutil.copy2(REF / 'layout.json', OUT / 'layout.json')
    shutil.copy2(REF / 'positions.csv', HERE / 'positions.csv'); shutil.copy2(REF / 'positions.csv', OUT / 'positions.csv')
    update_layout_files()
    b = pcb.LoadBoard(str(REF / 'pdn2.kicad_pcb'))
    base = dangling(b)
    old = place(b)
    n, local, shared = rip(b, old)
    print('removed', n, 'tracks and vias; local nets', sorted(local), 'shared nets', sorted(shared))
    zones(b); fill(b)
    print('GND stitching vias', stitch(b, (93.5, 1.0, X_E - 1.0, 29.0), pitch=3.0), stitch(b, (104.0, 47.4, 119.5, 50.0), pitch=.5, pours_ok=True, limit=1)); fill(b)
    tmp = WORK / 'pdn2.kicad_pcb'; pcb.SaveBoard(str(tmp), b); project()
    rep = drc(tmp, 'placed'); print('placed: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep))
    if '--place-only' in sys.argv: return
    c = Contract(SRC); c.out = OUT; c.config['max_expansions'] = 30_000_000
    for attempt in range(3):
        if not rep['unconnected_items']: break
        b = pcb.LoadBoard(str(tmp)); temp = window_keepouts(b)
        for n_ in REROUTE: c.classes[n_] = dict(c.classes[n_], method='plane')
        eng = route.Engine(c, b); added = []
        failed = route.route_open(c, b, eng, rep, time.monotonic() + 400, added); eng.close()
        for z in temp: b.RemoveNative(z)
        print('finisher pass', attempt + 1, 'added', len(added), 'items; failed', len(failed), failed, flush=True)
        fill(b); pcb.SaveBoard(str(tmp), b); project()
        rep = drc(tmp, f'routed{attempt}'); print('routed: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep))
    # Stubs left dangling by the rip-up (not dangling at the start) are removed.
    b = pcb.LoadBoard(str(tmp)); print('stubs removed', unstub(b, base))
    # OVP_FAULT_N has no pad east of x 105 (U_OVP, R_OVP_FAULT_PU, U_USB_IOX); the orphan end of its old route
    # (a via dangling before the shrink, and its In3 stub) now sits under the XT60 and is removed.
    for t in list(b.GetTracks()):
        if t.GetNetname() == 'OVP_FAULT_N' and max(mm(t.GetStart().x), mm(t.GetEnd().x)) > 106.0: b.RemoveNative(t)
    while True:   # and the rest of that dead branch back to the live route
        now = dangling(b); dead = [t for t in b.GetTracks() if t.GetNetname() == 'OVP_FAULT_N' and t.m_Uuid.AsString() in now]
        if not dead: break
        for t in dead: b.RemoveNative(t)
    # U_OUT_SENSE GND pins 1-2 and their F.Cu island (south of PROT_5V) lost their via with the old 12 V pours.
    via(b, 'GND', 116.0, 51.6, .6, .3)
    fill(b); remask_output_window(b); print('GND islands without a via', gnd_islands(b))
    pcb.SaveBoard(str(tmp), b); project()
    rep = drc(tmp, 'final')
    old = {i['uuid'] for v in json.loads((REF / 'routing-drc.json').read_text())['violations'] if 'dangling' in v['type'] for i in v['items']}
    dead = {i['uuid'] for v in rep['violations'] if v['type'] in ('via_dangling', 'track_dangling') for i in v['items']} - old
    if dead:
        b = pcb.LoadBoard(str(tmp))
        for t in list(b.GetTracks()):
            if t.m_Uuid.AsString() in dead: b.RemoveNative(t)
        fill(b); pcb.SaveBoard(str(tmp), b); project(); rep = drc(tmp, 'final'); print('dangling vias removed', len(dead))
    print('final: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep))


if __name__ == '__main__':
    main()
