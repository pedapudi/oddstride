#!/usr/bin/env python3
"""Board 1 motor core: power copper. Run after place.py and before route.py (layout.json keep_tracks).
Adds per-layer pour zones, ground slots, fuse-blade keepouts, via fields (thermal and current) and the
short FET gate tracks. All coordinates mm, origin NW, y down.

Layer roles
  F.Cu, In3.Cu, B.Cu : positive power pours by region (B.Cu NW is ground), ground fill elsewhere.
  In1.Cu, In2.Cu, In4.Cu : ground planes; positive islands only under the FET block via fields
                           (In2 also carries VBAT_RAW in the SW battery region).
FET block bands (all six layers, joined by via fields): VBUS sources, HS_DRAIN tabs, VBAT_PROT tabs,
VBAT_RAW sources. The return current runs E -> N band -> W to P_BAT_MINUS; the S band is a ground
peninsula (slot on every layer) fed only from the W column."""
import sys, math
from pathlib import Path
E = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(E / 'tools')); sys.path.insert(0, str(Path(__file__).parent))
from common import *  # noqa
from shapely.geometry import box, Point, LineString, Polygon, MultiPolygon
from shapely.ops import unary_union
from shapely.strtree import STRtree
import place_pdn as PP

F, I1, I2, I3, I4, B = range(6)
ALL = [F, I1, I2, I3, I4, B]
POS = [F, I3, B]
U = unary_union

# ---------------------------------------------------------------- regions ----
# Block 4 mm E of the heatsink centre (x 37.5..74.5) so the SW heatsink hole clears the VBAT_RAW entry.
# CHAN: 2.8 mm signal channel between the HS and ID halves on In2/In3 (the D/P boundary; no main current
# crosses it: VBAT_PROT reaches HS_DRAIN only through the shunt).
CHAN = box(51.5, 59.6, 68.0, 62.4)
# D79 2+2 block: FETs at x 49.75 / 61.25 about the shunt; block E edge 68.0. x 68..74.5 (y 39.35..90) is a
# N-S signal column on In1/In2/In4; on F/In3/B it carries VBAT_PROT (P_e) and VBUS (V_e) to the E side.
XE = 68.0
V_band = box(37.5, 39.35, XE, 44.2)
D_blk = U([box(37.5, 44.2, XE, 54.2), box(51.5, 54.2, XE, 60.0)])
P_blk = U([box(51.5, 60.0, XE, 66.4), box(37.5, 66.4, XE, 75.2)])
R_blk = box(37.5, 75.2, XE, 90.0)
BD_chop = box(32.8, 22.8, 44.3, 33.0)
R_ws = U([box(0.5, 69.0, 37.5, 90.0), box(0.5, 90.0, 21.5, 101.0)])
V_e = U([box(56.0, 22.8, 74.5, 44.2), box(48.8, 33.6, 56.0, 39.35), box(74.5, 22.8, 93.5, 44.2), box(62.0, 0.5, 129.5, 22.8), box(93.5, 22.8, 112.0, 31.8)])
V_e_B = V_e.difference(box(56.0, 0.0, 104.0, 9.0))
V_bf = box(45.0, 13.75, 62.0, 22.8)
P_e = U([box(XE, 44.2, 104.0, 79.0), box(88.0, 79.0, 104.5, 87.5)])
P_cor = U([box(90.9, 85.0, 93.7, 101.5), box(90.9, 99.2, 105.2, 101.5), box(102.4, 99.2, 105.2, 113.0), box(98.0, 108.2, 105.2, 113.0)])
PCH = U([box(93.5, 33.3, 110.9, 50.5), box(104.6, 33.3, 110.9, 78.6)])   # widened S of Q_PCH: neck 17 mm on F
A = U([box(94.2, 90.6, 104.6, 98.4), box(104.6, 79.3, 117.6, 93.6)])       # covers both XF_AUX_2 pins on In3/B
A_JUNCTION = box(104.6, 90.6, 108.0, 98.4)                                 # AUX: XF_AUX_2 to the J_LINK pin block, 7.8 mm tall on F/In3/B
# The clip approaches the J_LINK power rows through an 8.4 mm tall corridor.
# Leave an opening on the SW edge for the existing low-current buck takeoff.
AUX_APPROACH = box(93.95, 90.5, 108.5, 98.9).union(box(101.2, 88.25, 108.5, 91.0))
AUX_TAP = box(92.0, 97.2, 95.2, 99.5)
AUX_NO_TRACK = AUX_APPROACH.union(box(104.6, 84.0, 117.6, 93.6)).difference(AUX_TAP)
BD_B = box(4.0, 17.0, 33.0, 24.5)                                          # brake drain on B past the freewheel legs / heatsink hole neck
PE_LANE = box(29.0, 69.0, 30.2, 77.5)                                      # In2 lane: CHASSIS_PE out of H_HEATSINK_M3_3
RAW_ENTRY = box(21.0, 69.0, 37.5, 90.0)
S_BAND = box(23.0, 92.0, 89.0, 114.0)                                      # no ground stitch grid inside (logic channels)
V5S = box(22.0, 90.6, 89.5, 115.5)                                          # +5V_PRI pour on In4 under the S band
# no-track areas over the main-path junctions (layers where the power net owns the copper)
KEEP = [(RAW_ENTRY, [l for l in ALL if l != I2], 'VBAT_RAW entry'), (RAW_ENTRY.difference(PE_LANE), [I2], 'VBAT_RAW entry'),
        (BD_B, [B], 'brake drain B strip'),
        (box(56.0, 24.0, 78.0, 36.3), [F, I3, B], 'VBUS: V band to NE'),
        (U([box(0.5, 17.0, 22.5, 32.5), box(22.5, 21.5, 32.8, 32.5)]), [F, I3], 'brake drain corridor')]
BP = U([box(0.5, 0.5, 53.0, 11.25), box(0.5, 0.5, 44.5, 16.6)])
BD = box(0.5, 16.6, 44.8, 33.0)
BLADE = {  # fuse: (centre, own-net strips) ; strips 1.5..7.9 mm from the centre along the fuse axis
    'F_BRAKE': ((49.0, 12.75), [('BRAKE_POS', box(45.5, 4.85, 52.5, 11.25)), ('VBUS_MOTOR', box(45.5, 14.25, 52.5, 20.65))]),
    'F_AUX': ((97.45, 89.0), [('VBAT_PROT', box(93.95, 81.1, 100.95, 87.5)), ('VBAT_AUX', box(93.95, 90.5, 100.95, 96.9))]),
}
GAPS = [box(45.5, 11.25, 52.5, 14.25), box(93.95, 87.5, 100.95, 90.5)]
# S-band ground peninsula: one tap at the SE (x > 90, y > 98), since the SW carries VBAT_RAW on all layers
SLOT = LineString([(71.5, 84.6), (90.0, 84.6), (90.0, 98.1)]).buffer(0.4, cap_style=2, join_style=2)

# (net, polygon, layers, priority)
ZONES = [
    ('VBUS_MOTOR', V_band, ALL, 6),
    ('HS_DRAIN_NODE', D_blk, [F, I1, I4, B], 7), ('HS_DRAIN_NODE', D_blk.difference(CHAN), [I2, I3], 7),
    ('VBAT_PROT', P_blk, [F, I1, I4, B], 8), ('VBAT_PROT', P_blk.difference(CHAN), [I2, I3], 8),
    ('VBAT_RAW', R_blk, ALL, 9), ('BRAKE_DRAIN', BD_chop, ALL, 6),
    ('VBAT_RAW', R_ws, ALL, 2),
    ('VBUS_MOTOR', V_e, [F, I3], 3), ('VBUS_MOTOR', V_e_B, [B], 3), ('VBUS_MOTOR', V_bf, [F, I3], 4),
    ('VBAT_PROT', P_e, POS, 2), ('VBAT_PROT', P_cor, [I3, B], 1),
    ('PCH_DRAIN', PCH, [F], 4), ('VBAT_AUX', A, POS, 5), ('VBAT_AUX', A_JUNCTION, POS, 6), ('BRAKE_DRAIN', BD_B, [B], 2), ('+5V_PRI', V5S, [I4], 3),
    ('BRAKE_POS', BP, [F, I3], 3), ('BRAKE_DRAIN', BD, [F, I3], 2),
]
for name, (centre, strips) in BLADE.items():
    for net, poly in strips: ZONES.append((net, poly, [F], 10))


def region_net(layer, x, y):
    """Highest-priority net whose region covers (x, y) on a layer; PWR_GND otherwise."""
    p = Point(x, y); best = ('PWR_GND', -1)
    for net, poly, layers, prio in ZONES:
        if layer in layers and prio > best[1] and poly.covers(p): best = (net, prio)
    return best[0]


def add_zone(b, net, poly, layer, prio, name, clearance=0.5, connect=pcb.ZONE_CONNECTION_FULL, minw=0.25):
    geoms = [poly] if poly.geom_type == 'Polygon' else list(poly.geoms)
    for g in geoms:
        g = g.simplify(0.01)
        z = pcb.ZONE(b); z.SetLayer(LAYERS[layer]); z.SetNet(b.FindNet(net)); z.SetZoneName(name)
        o = z.Outline(); o.NewOutline()
        for x, y in list(g.exterior.coords)[:-1]: o.Append(nm(x), nm(y))
        for hole in g.interiors:
            o.NewHole()
            for x, y in list(hole.coords)[:-1]: o.Append(nm(x), nm(y))
        z.SetAssignedPriority(prio); z.SetLocalClearance(nm(clearance)); z.SetMinThickness(nm(minw))
        z.SetPadConnection(connect); z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetThermalReliefGap(nm(0.5)); z.SetThermalReliefSpokeWidth(nm(0.6))
        b.Add(z)


def add_rule_area(b, poly, layers, name, tracks=False, vias=False, pour=False):
    z = pcb.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName(name)
    ls = pcb.LSET()
    for l in layers: ls.AddLayer(LAYERS[l])
    z.SetLayerSet(ls); z.SetDoNotAllowTracks(tracks); z.SetDoNotAllowVias(vias); z.SetDoNotAllowCopperPour(pour)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    o = z.Outline(); o.NewOutline()
    for x, y in list(poly.exterior.coords)[:-1]: o.Append(nm(x), nm(y))
    b.Add(z)


def protect_aux(board):
    """Reserve the link fuse-to-connector approach on the three pour layers."""
    for layer in POS:
        add_zone(board, 'VBAT_AUX', AUX_APPROACH, layer, 7, 'VBAT_AUX clip approach')
    add_rule_area(board, AUX_NO_TRACK, POS, 'No tracks: VBAT_AUX approach', tracks=True)


def main():
    c = Contract(E / 'pdn'); b = c.board()
    for z in list(b.Zones()): b.RemoveNative(z)
    for t in list(b.GetTracks()): b.RemoveNative(t)
    W, H = c.config['size_mm']
    board_poly = box(0.3, 0.3, W - 0.3, H - 0.3)
    for net, poly, layers, prio in ZONES:
        for l in layers:
            add_zone(b, net, poly.intersection(board_poly), l, prio, f'{net} {LAYER_NAMES[l]}')
    for l in ALL:
        add_zone(b, 'PWR_GND', board_poly, l, 0, f'PWR_GND {LAYER_NAMES[l]}', connect=pcb.ZONE_CONNECTION_THT_THERMAL)
    add_rule_area(b, SLOT, ALL, 'Ground slot: S-band peninsula', pour=True)
    for poly, layers, name in KEEP:
        for g in ([poly] if poly.geom_type == 'Polygon' else list(poly.geoms)):
            add_rule_area(b, g, layers, f'No tracks: {name}', tracks=True)
    # THT power pins join their pours solid (board-level pad override; the library keeps its thermal default)
    for fp in b.GetFootprints():
        r = fp.GetReference()
        for p in fp.Pads():
            if (r.startswith(('XF_AUX', 'XF_BRAKE', 'J_BRAKE_DUMP')) or
                    (r == 'J_LINK' and p.GetNetname() in ('VBAT_AUX', 'PWR_GND'))):
                p.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
    for i, g in enumerate(GAPS):
        add_rule_area(b, g, [F], f'Fuse blade gap {i+1}', pour=True)
    for name, (centre, strips) in BLADE.items():
        add_rule_area(b, U([s for _, s in strips]).envelope, [F], f'{name} blade strips: no vias, no tracks', tracks=True, vias=True)

    # ------------------------------------------------------------ obstacles ----
    pads = []
    for fp in b.GetFootprints():
        for p in fp.Pads():
            for li, l in enumerate(LAYERS):
                if p.IsOnLayer(l):
                    pads.append((li, p.GetNetname(), pad_shape(p, l), fp.GetReference(), p))
    holes = []
    for fp in b.GetFootprints():
        for p in fp.Pads():
            d = p.GetDrillSize()
            if d.x: holes.append(Point(mm(p.GetPosition().x), mm(p.GetPosition().y)).buffer(mm(max(d.x, d.y)) / 2))
    via_ok_pads = set()
    for fp in b.GetFootprints():
        r = fp.GetReference()
        if r.startswith(('Q_ID_', 'Q_HS_')):
            for p in fp.Pads():
                if p.GetNumber() in ('2', '3'): via_ok_pads.add((r, p.GetNumber()))
        if r == 'R_SHUNT':
            for p in fp.Pads():
                if p.GetNumber() in ('1', '4'): via_ok_pads.add((r, p.GetNumber()))
        if r == 'Q_CHOP':
            for p in fp.Pads():
                if p.GetNumber() in ('2', '3'): via_ok_pads.add((r, p.GetNumber()))
        if r == 'Q_PCH':
            for p in fp.Pads():
                if p.GetNumber() == '8': via_ok_pads.add((r, '8'))
        if r in ('D_BRAKE_FREEWHEEL', 'D_VBUS_NEG'):
            for p in fp.Pads():
                if p.GetNumber() == '2' and mm(p.GetSize().x) > 5: via_ok_pads.add((r, '2'))
    tree = STRtree([g for _, _, g, _, _ in pads])
    hole_tree = STRtree(holes)
    no_via = [U([s for _, s in strips]).envelope for (cc, strips) in BLADE.values()] + [SLOT]
    no_via += [box(28.0, 36.6, 78.0, 38.4), CHAN]               # In2 HS_GATE_COMMON run; block signal channel
    vias = []
    via_tree_pts = []

    def ok(net, x, y, r=0.3):
        pt = Point(x, y)
        if not board_poly.buffer(-0.35).covers(pt.buffer(r)): return False
        if any(g.intersects(pt) for g in no_via): return False
        for i in tree.query(pt.buffer(r + 0.3)):
            li, n, g, ref, p = pads[i]
            d = g.distance(pt)
            if n == net and (ref, p.GetNumber()) in via_ok_pads: continue
            if n == net and d >= r + 0.05 and p.GetAttribute() != pcb.PAD_ATTRIB_SMD: continue
            if d < r + 0.3: return False
        for i in hole_tree.query(pt.buffer(r + 0.6)):
            if holes[i].distance(pt) < r + 0.55: return False
        return True

    def add_via(net, x, y, size=0.6, drill=0.3):
        v = pcb.PCB_VIA(b); v.SetPosition(vec(x, y)); v.SetWidth(nm(size)); v.SetDrill(nm(drill))
        v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); v.SetNet(b.FindNet(net)); b.Add(v); vias.append((net, x, y))

    def field(net, poly, pitch, layers_needed=None, inset=0.45, label=''):
        poly = poly.buffer(-inset)
        if poly.is_empty: return 0
        x0, y0, x1, y1 = poly.bounds; n = 0
        y = y0
        while y <= y1 + 1e-9:
            x = x0
            while x <= x1 + 1e-9:
                if poly.covers(Point(x, y)) and ok(net, x, y):
                    if layers_needed is None or all(region_net(l, x, y) == net for l in layers_needed):
                        if not any(abs(px - x) < pitch * 0.9 and abs(py - y) < pitch * 0.9 for _, px, py in vias_near(x, y)):
                            add_via(net, round(x, 3), round(y, 3)); n += 1
                x += pitch
            y += pitch
        print(f'field {label or net}: {n} vias')
        return n

    grid = {}
    def vias_near(x, y):
        out = []
        gx, gy = int(x // 2), int(y // 2)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                out += grid.get((gx + dx, gy + dy), [])
        return out
    _add = add_via
    def add_via(net, x, y, size=0.6, drill=0.3):  # noqa: F811
        _add(net, x, y, size, drill); grid.setdefault((int(x // 2), int(y // 2)), []).append((net, x, y))

    # ------------------------------------------------------ hand gate tracks ----
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    def padxy(ref, num):
        p = max([q for q in fps[ref].Pads() if q.GetNumber() == num], key=lambda q: q.GetSize().x * q.GetSize().y)
        v = p.GetPosition(); return mm(v.x), mm(v.y), p
    def track(net, pts, width=0.3, layer=pcb.F_Cu):
        for a, d in zip(pts, pts[1:]):
            t = pcb.PCB_TRACK(b); t.SetStart(vec(*a)); t.SetEnd(vec(*d)); t.SetLayer(layer); t.SetWidth(nm(width))
            t.SetNet(b.FindNet(net)); b.Add(t)
            no_via.append(LineString([a, d]).buffer(width / 2 + 0.55))
    for i in (1, 2):
        gx, gy, gp = padxy(f'Q_ID_{i}', '1'); rx, ry, rp = padxy(f'R_ID_G{i}', '2')
        track(gp.GetNetname(), [(gx, gy), (gx, ry)] if abs(gx - rx) < 0.01 else [(gx, gy), (rx, gy), (rx, ry)])
        gx, gy, gp = padxy(f'Q_HS_{i}', '1'); rx, ry, rp = padxy(f'R_HS_G{i}', '2')
        track(gp.GetNetname(), [(gx, gy), (gx, ry + 0.6), (rx, ry)])
        # keep the HS gate pad's north escape and the ID gate's south escape free of field vias
        no_via.append(box(gx - 0.9, ry - 1.2, rx + 0.9, gy))
    # Critical nets routed by intent before the router (pad positions read from the board):
    #   ID_GATE: U_IDEAL_DIODE sits E of the block; GATE runs S then W along y 84 inside the R band (vias there
    #            are the R-band field; nothing crosses the VBAT_RAW entry W of the block).
    #   Kelvin pair: on In1 (S-) and In4 (S+) from vias beside the shunt Kelvin pads to vias W of U_HOTSWAP
    #            (rot 180, pins 17/20 on its W side); the control pins on its E side escape on F into CHAN.
    #   HS_GATE_COMMON: pins 14/15 -> via -> In2 up the W column and E along y 37.4 to vias beside R_HS_G pad 1
    #            (off F, where it split the VBUS copper).
    #   VBUS sense (pin 13): via -> In2 up the W column into the V band W end.
    vx = lambda ref, num: padxy(ref, num)[:2]
    scripted, vias_s = [], []
    p5 = vx('U_IDEAL_DIODE', '5'); g = [vx(f'R_ID_G{i}', '1') for i in (1, 2)]
    scripted.append(('ID_GATE', pcb.F_Cu, 0.3, [p5, (p5[0], 84.35), (g[0][0], 84.35)]))
    for gx_, gy_ in g: scripted.append(('ID_GATE', pcb.F_Cu, 0.3, [(gx_, gy_), (gx_, 84.35)]))
    s3, s2 = vx('R_SHUNT', '3'), vx('R_SHUNT', '2'); h17, h20 = vx('U_HOTSWAP', '17'), vx('U_HOTSWAP', '20')
    ks, kv = (s3[0], s3[1] - 2.05), (s2[0], s2[1] + 2.05)   # vias beyond the Kelvin pad ends
    hs, hv = (h17[0] - 1.7, h17[1]), (h20[0] - 1.7, h20[1] + 0.55)
    scripted += [('HS_SENSE_KELVIN', pcb.F_Cu, 0.25, [s3, ks]), ('HS_SENSE_KELVIN', pcb.In1_Cu, 0.25, [ks, (ks[0] - 5.0, ks[1]), hs]),
                 ('HS_SENSE_KELVIN', pcb.F_Cu, 0.25, [h17, hs]),
                 ('HS_VIN_KELVIN', pcb.F_Cu, 0.25, [s2, kv]), ('HS_VIN_KELVIN', pcb.In4_Cu, 0.25, [kv, (kv[0] - 5.0, kv[1]), hv]),
                 ('HS_VIN_KELVIN', pcb.F_Cu, 0.25, [h20, (h20[0] - 0.5, h20[1]), hv])]
    vias_s += [('HS_SENSE_KELVIN', ks), ('HS_SENSE_KELVIN', hs), ('HS_VIN_KELVIN', kv), ('HS_VIN_KELVIN', hv)]
    h13, h14, h15 = vx('U_HOTSWAP', '13'), vx('U_HOTSWAP', '14'), vx('U_HOTSWAP', '15')
    end = h14[0] - 0.725                                   # W pad ends
    vg, vb = (end - 1.8, h15[1]), (end - 1.0, h13[1])
    rg = [vx(f'R_HS_G{i}', '1') for i in (1, 2)]; YG = rg[0][1]
    scripted += [('HS_GATE_COMMON', pcb.F_Cu, 0.2, [(end, h14[1]), (end, h15[1])]),
                 ('HS_GATE_COMMON', pcb.F_Cu, 0.25, [(end, h15[1]), vg]),
                 ('HS_GATE_COMMON', pcb.In2_Cu, 0.3, [vg, (34.9, vg[1]), (34.9, YG), (rg[-1][0] + 1.1, YG)])]
    for rx_, ry_ in rg: scripted.append(('HS_GATE_COMMON', pcb.F_Cu, 0.3, [(rx_, ry_), (rx_ + 1.1, ry_)])); vias_s.append(('HS_GATE_COMMON', (rx_ + 1.1, ry_)))
    vias_s.append(('HS_GATE_COMMON', vg))
    scripted += [('VBUS_MOTOR', pcb.F_Cu, 0.3, [(end, h13[1]), vb]),
                 ('VBUS_MOTOR', pcb.In2_Cu, 0.3, [vb, (35.7, vb[1]), (35.7, 42.0), (38.2, 42.0)])]
    vias_s.append(('VBUS_MOTOR', vb))
    for net, L, w, pts in scripted:
        track(net, pts, w, L)
        ln = LineString(pts).buffer(w / 2)
        near = min(((pad_shape(p, L).distance(ln), r, p.GetNumber()) for r, f in fps.items() for p in f.Pads()
                    if p.GetNetname() != net and p.IsOnLayer(L)), default=None)
        if near and near[0] < 0.2:
            print(f'scripted {net} {LAYER_NAMES[LAYERS.index(L)]}: nearest other-net pad {near[0]:.2f} mm ({near[1]}.{near[2]})')
    for net, (x, y) in vias_s: add_via(net, x, y)
    no_via.append(box(38.0, 83.6, 78.0, 85.1))

    # ------------------------------------------------------------ via fields ----
    n = {}
    n['Q_HS sources (VBUS)'] = field('VBUS_MOTOR', V_band, 1.0, ALL, label='Q_HS sources VBUS')
    n['Q_HS tabs (HS_DRAIN)'] = field('HS_DRAIN_NODE', D_blk, 1.0, ALL, label='Q_HS tabs HS_DRAIN')
    n['Q_ID tabs (VBAT_PROT)'] = field('VBAT_PROT', P_blk, 1.0, ALL, label='Q_ID tabs VBAT_PROT')
    n['Q_ID sources (VBAT_RAW)'] = field('VBAT_RAW', R_blk, 1.0, ALL, label='Q_ID sources VBAT_RAW')
    n['Q_CHOP tab (BRAKE_DRAIN)'] = field('BRAKE_DRAIN', BD_chop, 1.0, ALL, label='Q_CHOP tab')
    qx, qy, _ = padxy('Q_CHOP', '2')
    # vias in the outer part of the shunt current pads (away from the Kelvin pads) so the 100 A reaches all layers there
    for num, net in (('4', 'HS_DRAIN_NODE'), ('1', 'VBAT_PROT')):
        sx, sy, sp = padxy('R_SHUNT', num)
        n[f'R_SHUNT pad {num}'] = field(net, box(sx - 0.6, sy - 1.0, sx + 2.4, sy + 1.0), 1.0, None, inset=0, label=f'R_SHUNT pad {num}')
    n['Q_CHOP source (PWR_GND)'] = field('PWR_GND', box(qx - 4.5, qy - 1.8, qx + 4.5, qy + 1.6), 1.0, label='Q_CHOP source GND')
    for ref, net in [('P_BAT_PLUS', 'VBAT_RAW'), ('P_BAT_MINUS', 'PWR_GND'), ('P_OUT_PLUS', 'VBUS_MOTOR'),
                     ('P_OUT_MINUS', 'PWR_GND'), ('P_OUT_MINUS_2', 'PWR_GND')]:
        x, y = mm(fps[ref].GetPosition().x), mm(fps[ref].GetPosition().y)
        ring = Point(x, y).buffer(9.8).difference(Point(x, y).buffer(7.75))  # 2 rows (60 A; burst via current checked in post.py)
        need = [l for l in ALL if region_net(l, x + 9, y) == net] or POS
        n[f'{ref} ring'] = field(net, ring, 1.0, None, inset=0, label=f'{ref} ring')
    dx, dy, _ = padxy('D_BRAKE_FREEWHEEL', '2')
    # small cluster only: the inner/B ground return to P_BAT_MINUS passes this diode
    n['D_BRAKE_FREEWHEEL tab'] = field('BRAKE_POS', box(dx - 3.5, dy - 6.0, dx + 2.5, dy - 3.0), 1.2, [F, I3], label='freewheel tab')
    # Layer joins elsewhere are the THT pins themselves (posts, clips, J_BRAKE_DUMP, J_LINK, R_PCH,
    # C_PROT_BULK, bulk caps). Extra grids would punch the In1/In2/In4 return corridor, so only the SMD
    # brake-diode anodes get a small stitch field.
    n['stitch VBAT_AUX'] = field('VBAT_AUX', A, 2.0, POS, label='stitch VBAT_AUX')  # also tap points for the buck input track
    # VBAT_RAW entry: spread the layer transfer ahead of the R-band field (its W-edge vias carried up to 9 A)
    n['VBAT_RAW entry field'] = field('VBAT_RAW', box(22.0, 72.0, 37.5, 90.0), 1.5, ALL, label='VBAT_RAW entry')
    n['stitch PWR_GND'] = field('PWR_GND', box(0.5, 0.5, W - 0.5, H - 0.5).difference(S_BAND), 4.0, ALL, label='stitch GND')
    pcb.SaveBoard(str(c.pcb), b)
    print('vias total', len(vias))
    (Path(__file__).parent / 'copper-vias.json').write_text(json.dumps(n, indent=1))


if __name__ == '__main__':
    main()
