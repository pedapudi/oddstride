#!/usr/bin/env python3
"""Logic board copper: planes, local power copper, supply drops, differential pairs and signal routing.

Uses the shared C++ engine and helpers of tools/route.py; the board-specific choices (which
layer carries which supply, where the pours are, which layers signals may use) live here.

usage (from electronics/tools, after gen.py and place.py --no-auto):
    flock <heavy.lock> .venv/bin/python ../layout/logic/route_logic.py [--seconds S] [--stage power|all]
Writes tools/out/logic/logic.kicad_pcb and tools/out/logic/route-logic.json.
"""
from __future__ import annotations
import sys, os, json, math, time, argparse
from pathlib import Path
E = Path('/home/sunil/git/oddstride/electronics')
sys.path.insert(0, str(E/'tools'))
import route as R
from common import *
from shapely.geometry import Polygon, Point, LineString, MultiPolygon
from shapely.ops import unary_union

F, IN1, IN2, IN3, IN4, B = range(6)
GRID = R.GRID
LOGIC = [(0, 0), (88, 0), (88, 102), (90.8, 102), (90.8, 112), (0, 112)]
ISO = [(96, 0), (110, 0), (110, 112), (93.2, 112), (93.2, 102), (96, 102)]
def rect(x0, y0, x1, y1): return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]

# ---------------------------------------------------------------- planes (net, layer, polygon, priority)
# In3 west: the 12 V band carries the whole 14 A only at the inlet (y < 28); south of it about 8.5 A flows to the two
# regulators (bank 2 9 A and bank 1 4.9 A at 5 V, plus the 12 V terminal). IPC-2221 internal, 1 oz, 20 K rise:
# 8.5 A needs 9.8 mm, 14 A 19.5 mm. Band: full 27 mm at the inlet, 11 mm (x 16-27) to the south.
BAND12 = [(0, 0), (27, 0), (27, 104), (16, 104), (16, 28), (0, 28)]
# bank 2 (9 A class) leaves B.Cu in the west: In3 strip x 0-16 (9 A needs 10.6 mm on an inner layer), joined to its
# B.Cu outlet area at the regulator through a via field in the overlap (9 A x 1.25 / 0.5 A per via -> 23 vias)
BANK2_IN3 = rect(0, 28, 16, 104)
BANK2_B = rect(13, 84, 43, 101)
BANK2_BRIDGE = rect(13.3, 84.3, 15.7, 100.7); BANK2_BRIDGE_VIAS = 26
# B.Cu west strip becomes a signal layer over the In4 ground plane
BSIG = [(0, 28), (18.5, 28), (18.5, 84), (13, 84), (13, 101), (18.5, 101), (18.5, 112), (0, 112)]
SYS_B = [tuple(v) for v in list(Polygon(LOGIC).difference(Polygon(BSIG)).exterior.coords)[:-1]]
ZONES = [
    ('LOGIC_GND', IN1, LOGIC, 0), ('LOGIC_GND', IN4, LOGIC, 0),
    ('CAN_ISO_GND', IN1, ISO, 0), ('CAN_ISO_GND', IN4, ISO, 0),
    # bottom: 5 V system over the logic side; bank 2 from its inductor west and north; 12 V at the inlet
    ('+5V_SYS', B, SYS_B, 1),
    ('+5V_USBC_BANK2', B, BANK2_B, 3), ('+5V_USBC_BANK2', IN3, BANK2_IN3, 3),
    ('+12V_LOGIC', B, rect(0, 0, 26.5, 27.5), 3),
    ('+5V_CAN_ISO_BUS', B, ISO, 1),
    # third layer: 12 V band from the inlet to both regulators and the 12 V terminal switch
    ('+12V_LOGIC', IN3, BAND12, 4),   # above the bank 2 strip it abuts
    # fuse blade: only each clip's own net under its tip (top and bottom)
    ('+12V_ORIN_IN', B, rect(26.6, 22.0, 35.6, 27.3), 4),
    # 3.3 V regulator tab spreading copper (notes: 400 mm2 on its tab)
    ('+3V3_CLEAN', B, rect(63, 51, 83, 71), 4),
]
BLADE = [('+12V_LOGIC', rect(16.4, 22.05, 25.6, 27.25)), ('+12V_ORIN_IN', rect(26.4, 22.05, 35.6, 27.25))]
HOLES = {'H_LOGIC_HS_M3_1': (4.2, 107.8), 'H_LOGIC_HS_M3_2': (105.8, 107.8), 'H_LOGIC_HS_M3_3': (27.5, 44), 'H_LOGIC_HS_M3_4': (69, 76),
         'H_LOGIC_HS_M3_5': (102.8, 6.8), 'H_LOGIC_HS_M3_6': (21, 4.5), 'H_LOGIC_HS_M3_7': (19.5, 61.5)}
HOLE_KEEP = 1.6 + 3.0   # notes: mounting holes bare, copper 3 mm from them
PLANE_NETS = {'LOGIC_GND', 'CAN_ISO_GND', '+5V_SYS', '+5V_USBC_BANK2', '+12V_LOGIC', '+5V_CAN_ISO_BUS'}
# signal tracks may not run here (vias may pass)
TRACK_KEEPOUT = [(IN3, rect(0, 0, 27.6, 104.6)),
                 (B, [tuple(v) for v in list(Polygon(rect(0, 0, 110, 112)).difference(Polygon([(-1, 28), (18.5, 28), (18.5, 84), (13, 84), (13, 101), (18.5, 101), (18.5, 113), (-1, 113)]).buffer(-.4, join_style=2)).exterior.coords)[:-1]])]
SIGNAL_LAYERS = (1 << F) | (1 << IN2) | (1 << IN3) | (1 << B)
LOCAL_SPAN = 8.0   # mm (dx+dy of the net's pads): nets routed before the supply drops

# ---------------------------------------------------------------- local power copper
# (net, pads 'REF.PIN' (None = every pad of the net), track widths tried in order, layer mask, vias into the plane)
FONLY = 1 << F
W2 = [2.0, 1.4, 1.0, .6, .3, .2]
# hand-drawn F.Cu copper: (net, polygon, priority, vias into the plane, keep other copper out while routing)
HAND = [
    # switch nodes: strip ends -> under the inductor body -> inductor pad; the smallest shape that carries the current
    ('BUCK5_B1_SW', [(21.9, 74.45), (27.2, 74.45), (31.9, 78.2), (31.9, 82.2), (26.5, 82.2), (26.5, 78.6), (24.8, 75.55), (21.9, 75.55)], 40, 0, True),
    ('BUCK5_B2_SW', [(21.9, 95.35), (30.0, 95.35), (34.2, 99.2), (34.2, 103.1), (28.8, 103.1), (28.8, 99.6), (26.6, 96.45), (21.9, 96.45)], 40, 0, True),
    # power-ground pins of each regulator joined to its input capacitor grounds on the top layer, stitched to In1/In4
    ('LOGIC_GND', rect(20.4, 75.7, 25.6, 79.6), 8, 6, False),
    ('LOGIC_GND', rect(20.4, 70.6, 26.6, 74.3), 8, 4, False),
    ('LOGIC_GND', rect(22.7, 96.6, 28.4, 100.2), 8, 10, False),
    ('LOGIC_GND', rect(22.7, 91.9, 29.0, 95.25), 8, 8, False),
]
FIN2 = [FONLY, FONLY | (1 << IN2)]
GROUPS = [
    ('BUCK5_B1_SW', ['U_BUCK_5V_BANK1.6', 'C_BUCK5_B1_BOOT.2'], [.4, .3, .2], [FONLY], 0),
    ('BUCK5_B2_SW', ['U_BUCK_5V_BANK2.6', 'C_BUCK5_B2_BOOT.2'], [.4, .3, .2], [FONLY], 0),
    # the input hot loop of each regulator on the top layer; the other input capacitors reach 12 V through In3
    ('+12V_LOGIC', ['U_BUCK_5V_BANK1.2', 'U_BUCK_5V_BANK1.11', 'C_BUCK5_B1_IN_HF.1', 'C_BUCK5_B1_IN_HF2.1', 'C_BUCK5_B1_IN1.1'], [1.2, .8, .5, .3, .2], [FONLY], 5),
    ('+12V_LOGIC', ['U_BUCK_5V_BANK2.2', 'U_BUCK_5V_BANK2.11', 'C_BUCK5_B2_IN_HF.1', 'C_BUCK5_B2_IN_HF2.1', 'C_BUCK5_B2_IN1.1'], [1.2, .8, .5, .3, .2], [FONLY], 14),
    # inductor output pad and its nearest capacitors; the plane below carries the rest
    ('+5V_SYS', ['L_BUCK5_B1.2'] + [f'C_BUCK5_B1_OUT{i}.1' for i in range(1, 5)], [1.4, 1.0, .6, .3], [FONLY], 10),
    ('+5V_USBC_BANK2', ['L_BUCK5_B2.2'] + [f'C_BUCK5_B2_OUT{i}.1' for i in range(1, 5)], [2.0, 1.4, 1.0, .6, .3], [FONLY], 26),
    ('+12V_ORIN_IN', None, W2, [FONLY], 0),
    ('+12V_ORIN_SNS', None, W2, [FONLY], 0),
    ('+12V_ORIN_OUT', None, W2, [FONLY], 0),
    ('USBC_DATA_15W_1_VBUS', None, [.8, .6, .4, .3, .2], FIN2, 0),
    ('USBC_DATA_15W_2_VBUS', None, [.8, .6, .4, .3, .2], FIN2, 0),
    ('USB_HOST_VBUS_RAW', None, [1.0, .6, .4, .3, .2], FIN2, 0),
    ('+5V_SBC_HDR', None, [1.0, .6, .4, .3, .2], FIN2, 0),
    ('+12V_SCREW', None, [.8, .5, .3, .2], FIN2, 0),
    ('+5V_AUX', None, [.8, .6, .45, .3], FIN2, 0),
    ('LIPO_IN', None, [.8, .5, .3, .2], FIN2, 0),
    ('LIPO_UPS_VBAT_BUS', None, [.8, .5, .3, .2], FIN2, 0),
]
# pads that get more than one via into their plane
EXTRA_VIAS = {'U_EFUSE_PORT_1.5': 4, 'U_EFUSE_PORT_2.5': 4, 'U_EFUSE_SBC_USB.5': 4, 'U_EFUSE_SBC_HDR.5': 4, 'U_EFUSE_SCREW.5': 2,
              'U_LDO_3V3_CLEAN.3': 2, 'F_AUX_5V.1': 2}


KEEP = []   # python references to zones handed to the board: without them the wrapper frees the zone and the saved fill is garbage


def add_zone(b, c, net, layer, poly, prio, minw=.25):
    geoms = [poly] if isinstance(poly, Polygon) else (list(poly.geoms) if isinstance(poly, MultiPolygon) else [Polygon(poly)])
    geoms = [g for g in geoms if not g.is_empty]
    if len(geoms) > 1:   # one zone per piece: a zone with several outlines filled as one shape and left islands
        return [add_zone(b, c, net, layer, g, prio, minw) for g in geoms]
    z = pcb.ZONE(b); z.SetLayer(R.LAYERS[layer]); z.SetNet(b.FindNet(net)); z.SetZoneName(f'{net} {R.LAYER_NAMES[layer]}')
    o = z.Outline()
    geoms = [poly] if isinstance(poly, Polygon) else (list(poly.geoms) if isinstance(poly, MultiPolygon) else [Polygon(poly)])
    for g in geoms:
        if g.is_empty: continue
        o.NewOutline()
        for x, y in list(g.exterior.coords)[:-1]: o.Append(nm(x), nm(y))
    z.SetLocalClearance(nm(c.classes[net]['clearance'])); z.SetMinThickness(nm(minw))
    z.SetPadConnection(pcb.ZONE_CONNECTION_FULL); z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetAssignedPriority(prio); b.Add(z); KEEP.append(z); return z


def merge_zones(b, c):
    """same net, layer and priority: overlapping copper areas become one zone (KiCad rejects intersecting zones)"""
    groups = {}
    for z in list(b.Zones()):
        if z.GetIsRuleArea(): continue
        ls = [i for i, l in enumerate(LAYERS) if z.IsOnLayer(l)]
        if len(ls) != 1: continue
        o = z.Outline(); g = unary_union([Polygon([(mm(o.COutline(k).CPoint(j).x), mm(o.COutline(k).CPoint(j).y)) for j in range(o.COutline(k).PointCount())]) for k in range(o.OutlineCount())])
        groups.setdefault((z.GetNetname(), ls[0], z.GetAssignedPriority(), mm(z.GetMinThickness())), []).append((z, g))
    n = 0
    for (net, l, pr, minw), zs in groups.items():
        if len(zs) < 2: continue
        u = unary_union([g for _, g in zs])
        if not any(zs[i][1].intersects(zs[j][1]) for i in range(len(zs)) for j in range(i+1, len(zs))): continue
        u = unary_union([g.buffer(.001) for _, g in zs])
        for z, _ in zs: b.Remove(z); KEEP.append(z)
        add_zone(b, c, net, l, u.buffer(0), pr, minw); n += 1
    return n


def zone_area(net):
    """area per layer where this net's plane fill can exist (own polygons minus higher-priority polygons of other nets)"""
    out = {}
    for n, l, poly, pr in ZONES:
        if n != net: continue
        g = Polygon(poly)
        for n2, l2, p2, pr2 in ZONES:
            if l2 == l and n2 != net and pr2 > pr: g = g.difference(Polygon(p2))
        out[l] = unary_union([out[l], g]) if l in out else g
    return out


def pad_xy(p): return mm(p.GetPosition().x), mm(p.GetPosition().y)
def pname(p): return f'{p.GetParentFootprint().GetReference()}.{p.GetNumber()}'


def new_via(b, eng, net, nc, x, y, added):
    v = pcb.PCB_VIA(b); v.SetPosition(vec(x, y)); v.SetWidth(nm(nc['via'])); v.SetDrill(nm(nc['drill'])); v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); v.SetNet(b.FindNet(net))
    b.Add(v); added.append(v); eng.add_track(v); return v


def via_ok(eng, code, nc, x, y): return bool(eng.lib.router_clear_via(eng.ptr, code, nc['via'], nc['clearance'], nc['drill'], x, y))
def snap(v): return round(v/GRID)*GRID


# ---------------------------------------------------------------- search with a larger budget than route.Engine.search
def search(eng, net, nc, sources, targets, mask, deadline=None, secondary=-1, limit=6_000_000, paddings=(2.5, 8, 25)):
    import ctypes as ct
    if not sources or not targets: return None, 'no pad escape cells'
    sa = (ct.c_int*(len(sources)*3))(*[v for p in sorted(sources) for v in p])
    ta = (ct.c_int*(len(targets)*3))(*[v for p in sorted(targets) for v in p])
    result = (ct.c_int*(300000*3))(); expanded = ct.c_int(); count = 0
    for padding in paddings:
        remaining = deadline-time.monotonic() if deadline else 45
        if remaining <= 0: return None, 'board time limit'
        count = eng.lib.router_search(eng.ptr, net, secondary, nc['width'], nc['clearance'], nc['via'], nc['drill'], sa, len(sources), ta, len(targets),
                                      mask, nc.get('via_cost_mm', 2.5), int(limit), min(25, remaining), padding, result, 300000, ct.byref(expanded))
        if count > 0: return [tuple(result[3*i+j] for j in range(3)) for i in range(count)], None
    return None, {0: 'no legal path', -1: 'expansion limit', -2: 'search time limit', -3: 'path capacity'}.get(count, str(count))


# ---------------------------------------------------------------- supply drops
def drop(b, c, eng, pad, added, nvias=1):
    """Short straight F.Cu stub(s) from an SMD pad to via(s) inside its plane; returns the via count."""
    net = pad.GetNetname(); nc = c.classes[net]; code = pad.GetNetCode()
    deep = unary_union([g.buffer(-.6) for l, g in zone_area(net).items() if l != F])
    if deep.is_empty: return 0
    x, y = pad_xy(pad); bb = pad.GetBoundingBox(); sx, sy = mm(bb.GetWidth())/2, mm(bb.GetHeight())/2
    w = max(.2, min(min(2*sx, 2*sy), max(nc['width'], .3), .8))
    placed = 0; tried = set(); spots = []
    for r in (.75, .95, 1.2, 1.5, 1.9, 2.4, 3.0):
        for k in range(32):
            a = 2*math.pi*k/32
            vx = snap(x+(sx+r-.35)*math.cos(a)); vy = snap(y+(sy+r-.35)*math.sin(a))
            if (vx, vy) in tried: continue
            tried.add((vx, vy))
            if not deep.covers(Point(vx, vy)) or any(math.dist((vx, vy), s) < .7 for s in spots): continue
            if not via_ok(eng, code, nc, vx, vy): continue
            if not eng.clear(code, F, w, nc['clearance'], (x, y), (vx, vy)): continue
            R.trace(b, eng, net, {**nc, 'width': w}, F, (x, y), (vx, vy), added)
            new_via(b, eng, net, nc, vx, vy, added); spots.append((vx, vy)); placed += 1
            if placed >= nvias: return placed
    return placed


def drop_search(b, c, eng, pad, added, deadline):
    """Maze escape from a pad to its plane (F.Cu/In2 tracks, then a via); failing that, to a nearby same-net pad."""
    net = pad.GetNetname(); nc = c.classes[net]; code = pad.GetNetCode()
    areas = zone_area(net); x, y = pad_xy(pad)
    bb = pad.GetBoundingBox(); w = .2 if min(mm(bb.GetWidth()), mm(bb.GetHeight())) < .45 else min(.4, nc['width'])
    snc = {**nc, 'width': w}
    for l, g in areas.items():
        if l == F: continue
        safe = g.buffer(-.6)
        targets = set()
        for radius in [.8, 1.2, 1.8, 2.5, 3.5, 5, 7, 10, 14]:
            for i in range(40):
                a = 2*math.pi*i/40; tx, ty = x+radius*math.cos(a), y+radius*math.sin(a)
                if safe.covers(Point(tx, ty)): targets.add((round(tx/GRID), round(ty/GRID), l))
        if not targets: continue
        path, reason = search(eng, code, snc, eng.seeds(pad, FONLY), targets, FONLY | (1 << IN2) | (1 << l), deadline=deadline)
        if path: R.lay(b, eng, net, snc, path, added); return True
    near = [q for f in b.GetFootprints() for q in f.Pads()
            if q.GetNetCode() == code and q is not pad and 0 < math.dist(pad_xy(q), (x, y)) < 30]
    near = sorted(near, key=lambda q: math.dist(pad_xy(q), (x, y)))[:6]
    for m in (FONLY, SIGNAL_LAYERS):
        targets = set().union(*[eng.seeds(q, m) for q in near]) if near else set()
        if targets:
            path, reason = search(eng, code, snc, eng.seeds(pad, m), targets, m, deadline=deadline)
            if path: R.lay(b, eng, net, snc, path, added); return True
    return False


def covered(c, pad):
    net = pad.GetNetname(); x, y = pad_xy(pad)
    if pad.GetAttribute() != pcb.PAD_ATTRIB_PTH: return False
    return any(g.buffer(-.3).covers(Point(x, y)) for l, g in zone_area(net).items())


# ---------------------------------------------------------------- local power copper
def route_group(b, c, eng, net, pads, widths, masks, added, deadline):
    """Connect the pads (a spanning tree) trying each width in turn per connection; returns (failed, tracks)"""
    nc = c.classes[net]; code = b.FindNet(net).GetNetCode(); start = len(added)
    unique = []
    for p in pads:
        if not any(p.GetPosition() == q.GetPosition() and p.GetLayerSet() == q.GetLayerSet() for q in unique): unique.append(p)
    if len(unique) < 2: return [], []
    big = max(unique, key=lambda p: mm(p.GetBoundingBox().GetWidth())*mm(p.GetBoundingBox().GetHeight()))
    mask = masks[-1]; tree = set(eng.seeds(big, mask)); left = [p for p in unique if p is not big]; points = [big.GetPosition()]; failed = []
    while left:
        p = min(left, key=lambda p: min(math.hypot(p.GetPosition().x-t.x, p.GetPosition().y-t.y) for t in points)); left.remove(p)
        done = False
        for m in masks:
            for w in widths:
                snc = {**nc, 'width': w}
                path, reason = search(eng, code, snc, eng.seeds(p, m), {t for t in tree if m & (1 << t[2])}, m, deadline=deadline)
                if path:
                    R.lay(b, eng, net, snc, path, added); tree.update(path); tree.update(eng.seeds(p, mask)); points.append(p.GetPosition()); done = True; break
            if done: break
        if not done: failed.append(dict(net=net, ref=p.GetParentFootprint().GetReference(), pad=p.GetNumber(), reason=reason))
    return failed, added[start:]


def via_field(b, c, eng, net, tracks, n, added):
    """Up to n vias placed on the given same-net tracks (centre inside the track copper) and inside the plane."""
    if n <= 0: return 0
    nc = c.classes[net]; code = b.FindNet(net).GetNetCode()
    deep = unary_union([g.buffer(-.5) for l, g in zone_area(net).items() if l != F])
    cands = []
    for t in tracks:
        if t.Type() == pcb.PCB_VIA_T or t.GetLayer() != pcb.F_Cu: continue
        a, d = t.GetStart(), t.GetEnd(); w = mm(t.GetWidth()); A = (mm(a.x), mm(a.y)); D = (mm(d.x), mm(d.y)); L = math.dist(A, D)
        if w < .5: continue
        off = [0.0] if w < 1.3 else [-(w/2-.3), w/2-.3]
        steps = max(1, int(L/.7))
        for i in range(steps+1):
            px, py = A[0]+(D[0]-A[0])*i/steps, A[1]+(D[1]-A[1])*i/steps
            nx, ny = ((-(D[1]-A[1])/L, (D[0]-A[0])/L) if L > 1e-6 else (0, 0))
            for o in off: cands.append((snap(px+nx*o), snap(py+ny*o)))
    placed = []
    for x, y in cands:
        if len(placed) >= n: break
        if any(math.dist((x, y), q) < .7 for q in placed) or not deep.covers(Point(x, y)): continue
        if via_ok(eng, code, nc, x, y): new_via(b, eng, net, nc, x, y, added); placed.append((x, y))
    return len(placed)


def via_field2(b, c, eng, net, region, n, near, added):
    """Up to n vias on a 0.75 mm lattice inside region (a planned same-net F.Cu pour), nearest `near` first."""
    if n <= 0 or region.is_empty: return 0
    nc = c.classes[net]; code = b.FindNet(net).GetNetCode()
    deep = unary_union([g.buffer(-.5) for l, g in zone_area(net).items() if l != F]).intersection(region.buffer(-.45))
    if deep.is_empty: return 0
    x0, y0, x1, y1 = deep.bounds; cands = []
    yy = y0
    while yy <= y1:
        xx = x0
        while xx <= x1:
            if deep.covers(Point(xx, yy)): cands.append((snap(xx), snap(yy)))
            xx += .75
        yy += .75
    cands.sort(key=lambda q: math.dist(q, near)); placed = []
    for x, y in cands:
        if len(placed) >= n: break
        if any(math.dist((x, y), q) < .7 for q in placed): continue
        if via_ok(eng, code, nc, x, y): new_via(b, eng, net, nc, x, y, added); placed.append((x, y))
    return len(placed)


def track_zone(c, net, tracks, extra):
    """outline of a local pour: the net's F.Cu tracks widened to (class width/2 + extra)"""
    w = c.classes[net]['width']
    segs = []
    for t in tracks:
        if t.Type() == pcb.PCB_VIA_T or t.GetLayer() != pcb.F_Cu: continue
        a, d = t.GetStart(), t.GetEnd(); A = (mm(a.x), mm(a.y)); D = (mm(d.x), mm(d.y))
        segs.append((LineString([A, D]) if math.dist(A, D) > 1e-6 else Point(A)).buffer(max(w, mm(t.GetWidth()))/2+extra, join_style=2, cap_style=2 if math.dist(A, D) > 1e-6 else 1))
    g = unary_union(segs).simplify(.05) if segs else Polygon()
    return g.intersection(Polygon(LOGIC).union(Polygon(ISO)))


# ---------------------------------------------------------------- signals
def connect(c, b, eng, name, pads, added, deadline, escapes, mask=SIGNAL_LAYERS):
    nc = c.classes[name]
    unique = []
    for p in pads:
        if not any(p.GetPosition() == q.GetPosition() and p.GetLayerSet() == q.GetLayerSet() for q in unique): unique.append(p)
    if len(unique) < 2: return []
    center = (sum(mm(p.GetPosition().x) for p in unique)/len(unique), sum(mm(p.GetPosition().y) for p in unique)/len(unique))
    first = min(unique, key=lambda p: math.dist(center, pad_xy(p)))
    tree = set(escapes.get(first.m_Uuid.AsString(), eng.seeds(first, mask))); left = [p for p in unique if p is not first]; points = [first.GetPosition()]; failed = []
    while left:
        p = min(left, key=lambda p: min(math.hypot(p.GetPosition().x-t.x, p.GetPosition().y-t.y) for t in points)); left.remove(p)
        sources = escapes.get(p.m_Uuid.AsString(), eng.seeds(p, mask))
        path, reason = search(eng, b.FindNet(name).GetNetCode(), nc, sources, tree, mask, deadline=deadline)
        if path is None:
            failed.append(dict(net=name, ref=p.GetParentFootprint().GetReference(), pad=p.GetNumber(), reason=reason)); continue
        R.lay(b, eng, name, nc, path, added); tree.update(path); tree.update(sources); points.append(p.GetPosition())
    return failed


# ---------------------------------------------------------------- 480 Mbit/s pairs: short single-track stubs from the pads to a coupled section
class FakePad:
    def __init__(self, x, y): self.p = vec(x, y)
    def GetPosition(self): return self.p
    def IsOnLayer(self, l): return l == pcb.F_Cu


def route_usb_pair(c, b, eng, pr, byn, added, deadline):
    r = None
    for out in (.9, 1.6, 2.4):
        r = route_usb_pair1(c, b, eng, pr, byn, added, deadline, out)
        if r['ok']: r['breakout_mm'] = out; return r
    return r


def route_usb_pair1(c, b, eng, pr, byn, added, deadline, out):
    names = pr['nets']; nc = c.classes[names[0]]; sep = nc['width'] + pr.get('gap_mm', .2)
    ends = {}
    for n in names:
        for p in byn[n]: ends.setdefault(p.GetParentFootprint().GetReference(), {})[n] = p
    if len(ends) != 2 or any(len(v) != 2 for v in ends.values()): return dict(name=names, ok=False, reason='pair pads not two per end')
    refs = list(ends); fake = {n: [] for n in names}; stubs = []
    centres = {r: tuple(sum(pad_xy(ends[r][n])[k] for n in names)/2 for k in (0, 1)) for r in refs}
    for r, other in ((refs[0], refs[1]), (refs[1], refs[0])):
        fp = ends[r][names[0]].GetParentFootprint(); fc = (mm(fp.GetPosition().x), mm(fp.GetPosition().y)); m = centres[r]
        bb = ends[r][names[0]].GetBoundingBox()   # outward along the pads' long axis, away from the package centre
        if mm(bb.GetWidth()) >= mm(bb.GetHeight()): ox, oy = (1.0 if m[0] > fc[0] else -1.0), 0.0
        else: ox, oy = 0.0, (1.0 if m[1] > fc[1] else -1.0)
        reach = max(abs((pad_xy(ends[r][n])[0]-m[0])*ox+(pad_xy(ends[r][n])[1]-m[1])*oy)+max(mm(ends[r][n].GetBoundingBox().GetWidth()), mm(ends[r][n].GetBoundingBox().GetHeight()))/2 for n in names)
        cx, cy = snap(m[0]+ox*(reach+out)), snap(m[1]+oy*(reach+out)); px, py = -oy, ox   # gap 0.25 + width 0.25: both lanes land on the 0.05 grid
        side = {n: ((pad_xy(ends[r][n])[0]-m[0])*px+(pad_xy(ends[r][n])[1]-m[1])*py) for n in names}
        for n in names:
            sgn = 1 if side[n] >= side[[q for q in names if q != n][0]] else -1
            e = (snap(cx+sgn*px*sep/2), snap(cy+sgn*py*sep/2)); fake[n].append(FakePad(*e)); stubs.append((n, ends[r][n], e))
    start = len(added)
    def attempt(fk, st, masks=(FONLY, FONLY | (1 << IN2))):
        r = None
        for launch in (.8, .5, 1.2, .3, 1.6):
            r = R.route_pair(c, b, eng, {**pr, 'launch_mm': launch}, fk, added, deadline)
            if os.environ.get('PAIRDBG'): print('   pair', names[0], launch, r.get('ok'), r.get('reason'), [[(round(mm(q.GetPosition().x), 2), round(mm(q.GetPosition().y), 2)) for q in fk[n]] for n in names])
            if r['ok']: break
        if not r['ok']: return r
        for t in added[start:]:   # lanes were checked with the partner net as 'own': they must also clear the partner's pads
            if t.Type() == pcb.PCB_VIA_T: continue
            A = (mm(t.GetStart().x), mm(t.GetStart().y)); D = (mm(t.GetEnd().x), mm(t.GetEnd().y))
            if not eng.clear(t.GetNetCode(), F, mm(t.GetWidth()), nc['clearance'], A, D): return dict(name=names, ok=False, reason='lane touches the partner pad')
        for n, p, e in st:   # stubs after the coupled section, so the lanes are obstacles; a polarity crossing may use In2
            code = b.FindNet(n).GetNetCode(); path = None
            for m in masks:
                path, reason = search(eng, code, nc, eng.seeds(p, m), {(round(e[0]/GRID), round(e[1]/GRID), F)}, m, deadline=deadline, paddings=(1.5, 3))
                if path: break
            if not path: return dict(name=names, ok=False, reason=f'stub {n} at {p.GetParentFootprint().GetReference()}: {reason}')
            R.lay(b, eng, n, nc, path, added)
        return r
    r = attempt(fake, stubs)
    if not r['ok']:   # swap the two lane ends at the second package
        for t in added[start:]: b.RemoveNative(t)
        del added[start:]
        f2 = {names[0]: [fake[names[0]][0], fake[names[1]][1]], names[1]: [fake[names[1]][0], fake[names[0]][1]]}
        e1 = {n: e for n, p, e in stubs[2:]}
        s2 = stubs[:2] + [(names[0], stubs[2][1] if stubs[2][0] == names[0] else stubs[3][1], e1[names[1]]), (names[1], stubs[2][1] if stubs[2][0] == names[1] else stubs[3][1], e1[names[0]])]
        r = attempt(f2, s2, masks=(FONLY | (1 << IN2),))
        if not r['ok']:
            for t in added[start:]: b.RemoveNative(t)
            del added[start:]
            r = attempt(f2, s2)
    if not r['ok']:
        for t in added[start:]: b.RemoveNative(t)
        del added[start:]; return r
    def lens(): return {n: sum(mm(t.GetLength()) for t in added[start:] if t.Type() != pcb.PCB_VIA_T and t.GetNetname() == n) for n in names}
    L = lens()
    if abs(L[names[0]]-L[names[1]]) > pr.get('tolerance_mm', .1) and 'f2' in dir():
        pass
    if abs(L[names[0]]-L[names[1]]) > pr.get('tolerance_mm', .1):   # long detour for the polarity crossing: try a via crossing instead
        keep = list(added[start:])
        for t in keep: b.RemoveNative(t)
        del added[start:]
        r2 = attempt(f2 if 'f2' in dir() else fake, s2 if 's2' in dir() else stubs, masks=(FONLY | (1 << IN2),))
        L2 = lens() if r2['ok'] else None
        if not r2['ok'] or abs(L2[names[0]]-L2[names[1]]) >= abs(L[names[0]]-L[names[1]]):
            for t in added[start:]: b.RemoveNative(t)
            del added[start:]
            for t in keep: b.Add(t); added.append(t)
        else: r = r2
    stub_len = {n: sum(math.dist((mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))) for t in added[start:] if t.Type() != pcb.PCB_VIA_T and t.GetNetname() == n) for n in names}
    r['total_lengths_mm'] = stub_len
    if r['ok']: r['total_skew_mm'] = abs(stub_len[names[0]]-stub_len[names[1]])
    return r


# ---------------------------------------------------------------- scripted 480 Mbit/s pairs (geometry by intent)
# centreline waypoints; 'left' = net on the left of the direction of travel at the start; optional crossover
# (hub-to-hub cascade: both hubs' pins face east, so D+/D- must swap once: one line dips to In2 through two vias,
#  a ground via beside each, about 2.6 mm uncoupled)
SCRIPTED = {
    ('HUB_CASCADE2_DM', 'HUB_CASCADE2_DP'): dict(left='HUB_CASCADE2_DP', parts=[
        [(28.35, 39.2), (35.15, 39.2), (35.65, 39.7), (35.65, 40.2)],
        # east of the LED_STRIP_LOGIC_8 pads, west along y 49.7 between the LED and the module diode, south past the hub 2 crystal
        [(35.65, 42.8), (35.65, 49.45), (35.4, 49.7), (34.45, 49.7), (34.0, 50.15), (34.0, 56.65), (33.5, 57.15), (31.95, 57.15)]],
        cross=dict(x=35.65, y0=40.2, y1=42.8, spread=.45, via_y=(40.8, 42.2), gnd=((34.3, 40.8), (37.0, 42.2)))),
    ('USB_EXP1_DM', 'USB_EXP1_DP'): dict(left='USB_EXP1_DP', parts=[
        [(23.25, 55.25), (16.85, 55.25), (16.35, 55.75), (16.35, 71.5), (15.85, 72.0), (15.6, 72.0)]]),
}


def script_pair(c, b, eng, pr, byn, added, deadline):
    names = sorted(pr['nets']); spec = SCRIPTED[tuple(names)]; nc = c.classes[names[0]]; w = nc['width']; h = (w + pr.get('gap_mm', .25))/2
    L0 = spec['left']; R0 = [n for n in names if n != L0][0]
    segs = []   # (net, layer, a, b)
    def poly(net, layer, pts): segs.extend((net, layer, pts[i], pts[i+1]) for i in range(len(pts)-1))
    lane_end = {}
    for k, cl in enumerate(spec['parts']):
        line = LineString(cl)
        left, right = (L0, R0) if k == 0 else (R0, L0)   # after the crossover the nets change sides
        for net, d in ((left, -h), (right, h)):   # board y points down: shapely's left (+d) is the screen's right
            pts = [(round(x, 3), round(y, 3)) for x, y in line.offset_curve(d, join_style=2).coords]
            poly(net, F, pts)
            if k == 0: lane_end.setdefault(net, [None, None])[0] = pts[0]
            if k == len(spec['parts'])-1: lane_end.setdefault(net, [None, None])[1] = pts[-1]
    vias = []
    if 'cross' in spec:
        x = spec['cross']['x']; y0, y1 = spec['cross']['y0'], spec['cross']['y1']; e = spec['cross']['spread']; va, vb = spec['cross']['via_y']
        # heading south: left = east. Net on the east before the crossover stays on F and moves west; the west net dips to In2
        east, west = (L0, R0)
        poly(east, F, [(x+h, y0), (x+e, y0+.2), (x+e, va), (x-e, vb), (x-e, y1-.2), (x-h, y1)])
        poly(west, F, [(x-h, y0), (x-e, y0+.2), (x-e, va)]); poly(west, IN2, [(x-e, va), (x+e, vb)]); poly(west, F, [(x+e, vb), (x+e, y1-.2), (x+h, y1)])
        vias = [(west, x-e, va), (west, x+e, vb)] + [('LOGIC_GND', gx, gy) for gx, gy in spec['cross']['gnd']]
    for net, l, a, d in segs:
        if math.dist(a, d) > 1e-6 and not eng.clear(b.FindNet(net).GetNetCode(), l, w, nc['clearance'], a, d):
            return dict(name=pr.get('name'), nets=names, ok=False, reason=f'scripted {net} {LAYER_NAMES[l]} {a}-{d} blocked')
    for net, vx, vy in vias:
        k = c.classes[net]
        if not eng.lib.router_clear_via(eng.ptr, b.FindNet(net).GetNetCode(), k['via'], k['clearance'], k['drill'], vx, vy):
            return dict(name=pr.get('name'), nets=names, ok=False, reason=f'scripted via {net} at {vx},{vy} blocked')
    start = len(added)
    for net, l, a, d in segs:
        if math.dist(a, d) < 1e-6: continue
        t = pcb.PCB_TRACK(b); t.SetStart(vec(*a)); t.SetEnd(vec(*d)); t.SetLayer(LAYERS[l]); t.SetWidth(nm(w)); t.SetNet(b.FindNet(net))
        b.Add(t); added.append(t); eng.add_track(t)
    for net, vx, vy in vias: new_via(b, eng, net, c.classes[net], vx, vy, added)
    # stubs: pad -> lane end on F (end 0 = first pad group, end 1 = last), nearest pad of the net to each lane end
    for net in names:
        for e in lane_end[net]:
            p = min(byn[net], key=lambda q: math.dist(pad_xy(q), e))
            path, reason = search(eng, b.FindNet(net).GetNetCode(), nc, eng.seeds(p, FONLY), {(round(e[0]/GRID), round(e[1]/GRID), F)}, FONLY, deadline=deadline, paddings=(1.5, 3))
            if not path: return dict(name=pr.get('name'), nets=names, ok=False, reason=f'scripted stub {net} at {pname(p)}: {reason}', partial=True)
            R.lay(b, eng, net, nc, path, added)
    ln = {n: sum(mm(t.GetLength()) for t in added[start:] if t.Type() != pcb.PCB_VIA_T and t.GetNetname() == n) for n in names}
    unc = spec['cross']['y1']-spec['cross']['y0'] if 'cross' in spec else 0
    return dict(name=pr.get('name'), nets=names, ok=True, reason=None, total_lengths_mm=ln, total_skew_mm=abs(ln[names[0]]-ln[names[1]]), uncoupled_mm=unc, scripted=True)


# ---------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--seconds', type=float, default=1500); ap.add_argument('--stage', default='all')
    ap.add_argument('--first', default='', help='route-logic.json of an earlier run: its failed nets are routed first')
    a = ap.parse_args(); t0 = time.monotonic(); deadline = t0+a.seconds
    c = Contract(E/'logic'); b = c.board()
    for t in list(b.GetTracks()): b.RemoveNative(t)
    for z in list(b.Zones()):
        if not z.GetIsRuleArea() or z.GetZoneName().endswith('copper keepout'): b.RemoveNative(z)
    eng = R.Engine(c, b); added = []
    for l, poly in TRACK_KEEPOUT: eng.poly(Polygon(poly), -1, l, 0, kind=4)
    fps = {f.GetReference(): f for f in b.GetFootprints()}; hole_keep = {}
    for ref in HOLES:
        hx, hy = mm(fps[ref].GetPosition().x), mm(fps[ref].GetPosition().y)
        # full 3 mm ring unless a placed pad is already closer (reported as a weak spot)
        near = min([pad_shape(p).distance(Point(hx, hy)) for f in b.GetFootprints() if f.GetReference() != ref for p in f.Pads() if not pad_shape(p).is_empty and p.GetNetname() and not p.GetNetname().startswith('unconnected')] + [9.0])   # unnetted mounting pads carry no track
        hole_keep[ref] = min(HOLE_KEEP, round(near - .2, 2)); circ = Point(hx, hy).buffer(hole_keep[ref], 32)
        for l in range(6): eng.poly(circ, -1, l, 0, kind=3)
        k = pcb.ZONE(b); k.SetIsRuleArea(True); k.SetZoneName(f'{ref} copper keepout'); k.SetLayerSet(pcb.LSET.AllCuMask())
        k.SetDoNotAllowTracks(True); k.SetDoNotAllowVias(True); k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False)
        (k.SetDoNotAllowZoneFills if hasattr(k, 'SetDoNotAllowZoneFills') else k.SetDoNotAllowCopperPour)(True)
        o = k.Outline(); o.NewOutline()
        for x, y in list(circ.exterior.coords)[:-1]: o.Append(nm(x), nm(y))
        b.Add(k); KEEP.append(k)
    for net, poly in BLADE: eng.poly(Polygon(poly), b.FindNet(net).GetNetCode(), F, .16)
    byn = {}
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() in c.classes: byn.setdefault(p.GetNetname(), []).append(p)
    bypin = {pname(p): p for ps in byn.values() for p in ps}
    report = dict(stage=a.stage, groups=[], hand=[], hole_keepout_radius_mm=hole_keep)
    for net, poly, pr, nv, reserve in HAND:
        if reserve: eng.poly(Polygon(poly), b.FindNet(net).GetNetCode(), F, c.classes[net]['clearance'])
    # ---- 480 Mbit/s pairs first: they need straight room on the top layer over the In1 ground plane
    pairs = []; pair_failed = []
    for pr in c.pairs:
        r = script_pair(c, b, eng, pr, byn, added, deadline) if tuple(sorted(pr['nets'])) in SCRIPTED else None
        if r is not None: print('scripted pair', r.get('nets'), r['ok'], r.get('reason'), r.get('total_skew_mm'), flush=True)
        if r is None or (not r['ok'] and not r.get('partial')): r = route_usb_pair(c, b, eng, pr, byn, added, deadline)
        pairs.append(r)
        if not r['ok']: pair_failed.append(dict(net=pr['nets'], reason='pair: '+r['reason']))
    report['pairs'] = pairs
    print('pairs', [(p.get('name'), p['ok'], p.get('reason'), p.get('total_skew_mm')) for p in pairs], flush=True)
    for net, poly, pr, nv, reserve in HAND:
        P = Polygon(poly); n = via_field2(b, c, eng, net, P, nv, P.centroid.coords[0], added)
        report['hand'].append(dict(net=net, vias=n, target=nv))
    # ---- local power copper (F.Cu first, before anything can fence it in)
    local_tracks = {}; failed = []; hub_nets = set(); group_failed = []
    for net, pins, widths, mask, nv in GROUPS:
        pads = byn[net] if pins is None else [bypin[k] for k in pins]
        f, tr = route_group(b, c, eng, net, pads, widths, mask, added, deadline)
        nvia = via_field(b, c, eng, net, tr, nv, added)
        if nvia < nv:
            big = max(pads, key=lambda p: mm(p.GetBoundingBox().GetWidth())*mm(p.GetBoundingBox().GetHeight()))
            nvia += via_field2(b, c, eng, net, track_zone(c, net, tr, 2.0), nv-nvia, pad_xy(big), added)
        if nv: hub_nets.add(net)
        if nv and nvia < nv:   # too few field vias: every pad of the group also drops into the plane
            for p in pads: nvia += drop(b, c, eng, p, added, 2 if nvia < nv/2 else 1)
        local_tracks.setdefault(net, []).extend(tr); group_failed += f
        wmin = min((mm(t.GetWidth()) for t in tr if t.Type() != pcb.PCB_VIA_T), default=0)
        report['groups'].append(dict(net=net, pads=len(pads), failed=len(f), min_width=wmin, vias=nvia, via_target=nv))
        print(f'{net}: {len(pads)} pads, {len(f)} failed, min width {wmin}, {nvia}/{nv} field vias', flush=True)
    # ---- supply and ground pins of the ICs (eFuses, regulators, hubs, crystals) get their plane vias before any signal
    grouped = {k for net, pins, *_ in GROUPS if pins for k in pins}
    lost = []; dropped = set()
    ic_pads = [p for net in PLANE_NETS for p in byn.get(net, []) if p.GetParentFootprint().GetReference()[:2] in ('U_', 'Y_')
               and p.GetAttribute() != pcb.PAD_ATTRIB_PTH and (pname(p) not in grouped or pname(p) in EXTRA_VIAS)]
    for p in sorted(ic_pads, key=lambda p: (min(mm(p.GetBoundingBox().GetWidth()), mm(p.GetBoundingBox().GetHeight())), pname(p))):
        n = drop(b, c, eng, p, added, EXTRA_VIAS.get(pname(p), 1))
        if not n and not drop_search(b, c, eng, p, added, deadline): lost.append(pname(p))
        dropped.add(pname(p))
    print(f'IC supply pins first: {len(ic_pads)} pins, {len(lost)} without a via', flush=True)
    # ---- bank 2 bridge: B.Cu outlet area to the In3 west strip
    nb2 = via_field2(b, c, eng, '+5V_USBC_BANK2', Polygon(BANK2_BRIDGE), BANK2_BRIDGE_VIAS, Polygon(BANK2_BRIDGE).centroid.coords[0], added)
    report['bank2_bridge_vias'] = nb2; print(f'bank 2 bridge vias {nb2}/{BANK2_BRIDGE_VIAS}', flush=True)
    # ---- short local signal nets next (feedback, soft-start, current-limit, references): supply vias must not fence them in
    done0 = PLANE_NETS | {g[0] for g in GROUPS if g[1] is None} | {'BUCK5_B1_SW', 'BUCK5_B2_SW'} | {n for p in c.pairs for n in p['nets']}
    def span0(n):
        pts = [pad_xy(p) for p in byn.get(n, [])]
        return (max(x for x, _ in pts)-min(x for x, _ in pts)+max(y for _, y in pts)-min(y for _, y in pts)) if len(pts) > 1 else 0
    local = sorted([n for n in c.nets if n not in done0 and n in byn and 0 < span0(n) <= LOCAL_SPAN], key=span0)
    local_fail = []
    if a.stage != 'power':
        for n in local: local_fail += connect(c, b, eng, n, byn.get(n, []), added, deadline, {})
    report['local_first'] = dict(nets=len(local), failed=len(local_fail))
    print(f'local nets first: {len(local)} nets, {len(local_fail)} open', flush=True)
    # ---- supply drops: every SMD pad of a plane net gets a via (or several) into its plane
    for p in sorted([p for net in PLANE_NETS for p in byn.get(net, [])], key=lambda p: (min(mm(p.GetBoundingBox().GetWidth()), mm(p.GetBoundingBox().GetHeight())), pname(p))):
        net = p.GetNetname()
        if True:
            if p.GetAttribute() == pcb.PAD_ATTRIB_PTH:
                if not covered(c, p): lost.append(pname(p)+' (through-hole outside its plane)')
                continue
            if pname(p) in grouped and pname(p) not in EXTRA_VIAS: continue
            if pname(p) in dropped: continue
            n = drop(b, c, eng, p, added, EXTRA_VIAS.get(pname(p), 1))
            if not n and not drop_search(b, c, eng, p, added, deadline): lost.append(pname(p))
    for k, n in (('U_LDO_3V3_CLEAN.2', 6),):
        for p in [q for q in byn['+3V3_CLEAN'] if pname(q) == k]:
            if not drop(b, c, eng, p, added, n if mm(p.GetSize().y) > 3 else 1): lost.append(pname(p))
    report['drops_failed'] = lost
    print(f'drops: {sum(t.Type()==pcb.PCB_VIA_T for t in added)} vias so far, {len(lost)} pads without a drop: {lost}', flush=True)
    failed += [dict(net=k, reason='no drop') for k in lost]
    if a.stage != 'power':
        failed += pair_failed
        paired = {n for p in c.pairs for n in p['nets'] if any(q['ok'] and set(q['nets']) == set(p['nets']) for q in pairs if 'nets' in q)}
        done = PLANE_NETS | {g[0] for g in GROUPS if g[1] is None} | {'BUCK5_B1_SW', 'BUCK5_B2_SW'}
        okl = set(local) - {f['net'] for f in local_fail}
        sig = [n for n in c.nets if n not in done and n not in paired and n in byn and n not in okl]
        def span(n):
            pts = [pad_xy(p) for p in byn.get(n, [])]
            return (max(x for x, _ in pts)-min(x for x, _ in pts)+max(y for _, y in pts)-min(y for _, y in pts)) if pts else 0
        first = set()
        if a.first:
            first = {f['net'] for f in json.load(open(a.first))['failed'] if isinstance(f.get('net'), str)}
        sig.sort(key=lambda n: (n not in first, span(n), n))
        escapes, warn = R.fanout(c, b, eng, added, paired | done)
        sigfail = []
        for i, n in enumerate(sig):
            sigfail += connect(c, b, eng, n, byn.get(n, []), added, deadline, escapes)
            if i % 40 == 0: print(f'{i}/{len(sig)} nets, {len(sigfail)} failed, {time.monotonic()-t0:.0f} s', flush=True)
        # leftovers: one more search per connection with the larger budget (bottom layer stays a plane)
        print(f'{len(sigfail)} signal connections left for the second pass', flush=True)
        for f in sigfail:
            net = f['net']; p = bypin[f"{f['ref']}.{f['pad']}"]
            others = [q for q in byn[net] if q is not p]
            tree = set()
            for t in added:
                if t.GetNetname() == net and t.Type() != pcb.PCB_VIA_T:
                    for e in (t.GetStart(), t.GetEnd()): tree.add((round(mm(e.x)/GRID), round(mm(e.y)/GRID), LAYERS.index(t.GetLayer())))
            for q in others: tree.update(eng.seeds(q, SIGNAL_LAYERS))
            path, reason = search(eng, b.FindNet(net).GetNetCode(), c.classes[net], eng.seeds(p, SIGNAL_LAYERS), tree, SIGNAL_LAYERS, deadline=deadline)
            if path: R.lay(b, eng, net, c.classes[net], path, added)
            else: failed.append({**f, 'reason': reason})
        # power connections the top layer could not take: retry on the signal layers
        for f in group_failed:
            net = f['net']; p = bypin[f"{f['ref']}.{f['pad']}"]
            others = [q for q in byn[net] if q is not p]
            fl = connect(c, b, eng, net, [p] + sorted(others, key=lambda q: math.dist(pad_xy(q), pad_xy(p)))[:1], added, deadline, {})
            failed += fl
        group_failed = []
        for t in added:
            if t.GetNetname() == '+3V3_CLEAN': local_tracks.setdefault('+3V3_CLEAN', []).append(t)
    # ---- planes and local pours
    for n, l, poly, pr in ZONES: add_zone(b, c, n, l, poly, pr)
    for net, poly, pr, nv, reserve in HAND: add_zone(b, c, net, F, Polygon(poly), pr)
    for net, poly in BLADE: add_zone(b, c, net, F, Polygon(poly), 30)
    prio = 10
    for net, tr in local_tracks.items():
        g = track_zone(c, net, tr, 2.0 if net in hub_nets else .8)
        if not g.is_empty: add_zone(b, c, net, F, g, prio); prio += 1
    # ---- supply tracks narrower than their class (pad necks, fine-pitch escapes) become copper areas of the same shape
    necks = {}
    for t in list(b.GetTracks()):
        if t.Type() == pcb.PCB_VIA_T: continue
        nc = c.classes.get(t.GetNetname())
        if not nc or nc['method'] not in ('pour', 'plane') or mm(t.GetWidth()) >= nc['width'] - 1e-6: continue
        A = (mm(t.GetStart().x), mm(t.GetStart().y)); D = (mm(t.GetEnd().x), mm(t.GetEnd().y))
        necks.setdefault((t.GetNetname(), LAYERS.index(t.GetLayer())), []).append((LineString([A, D]) if math.dist(A, D) > 1e-6 else Point(A)).buffer(mm(t.GetWidth())/2, 16))
        b.RemoveNative(t)
    for (net, l), g in necks.items():
        add_zone(b, c, net, l, unary_union(g), 50, minw=.16)
    report['neck_areas'] = {f'{n} {LAYER_NAMES[l]}': len(g) for (n, l), g in necks.items()}
    failed += group_failed
    report.update(failed=failed, seconds=round(time.monotonic()-t0, 1))
    report['merged_zone_groups'] = merge_zones(b, c)
    data, removed = R.finish_copper(c, b)   # fill, save, DRC with parity, drop vias that ended up dangling
    import collections
    report['drc'] = dict(removed_dangling_vias=removed, violations=dict(collections.Counter(v['type'] for v in data['violations'])),
                         unconnected=len(data.get('unconnected_items', [])), parity=len(data.get('schematic_parity', [])))
    print('DRC', report['drc'], flush=True)
    json.dump(report, open(c.out/'route-logic.json', 'w'), indent=1, default=str)
    print(f'{len(failed)} failed connections; {sum(t.Type()==pcb.PCB_VIA_T for t in b.GetTracks())} vias; {time.monotonic()-t0:.0f} s')


if __name__ == '__main__': main()
