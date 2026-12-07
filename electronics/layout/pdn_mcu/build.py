#!/usr/bin/env python3
"""Build the controller-version core board (pdn_mcu) from the routed analog core board.

The power path, chopper, precharge, hot-swap, fuses and link keep their placement and copper. The analog sequencer
parts are removed with the copper that served only them; the controller block is placed in the freed strip along the
south edge; the router (route.py --open-from) then joins only what is left open.

  stage A  strip:  remove parts, rename +5V_PRI copper to +5V_SW, retarget pads, prune copper that now dangles or
                   touches a pad of another net
  stage B  place:  add the new footprints at POS
usage (from electronics/tools, with the tools environment): .venv/bin/python ../layout/pdn_mcu/build.py [--strip-only]
"""
import copy, csv, json, math, shutil, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools')]
from common import Contract, LAYERS, pcb, pad_shape, shape, courtyard
from gen import schematic
from shapely.geometry import LineString, Point

mm, nm = pcb.ToMM, pcb.FromMM
SRC_BOARD = E / 'tools/out/pdn/pdn.kicad_pcb'
OUT = E / 'tools/out/pdn_mcu'
WORK = OUT / 'build-work'
TOL = .02

# New parts: positions.json from place_mcu.py, {ref: [x mm, y mm, rotation deg]}, all on the top side.
POS = {r: ((v[0], v[1]), v[2], 'F') for r, v in json.loads((HERE / 'positions.json').read_text()).items()} if (HERE / 'positions.json').exists() else {}
STATS = {}
# Analog parts that stay in the circuit but must move to make room for the module (its west socket row and strap slot
# sit where they were; the test pad would be under the module, out of a probe's reach). They are removed with their copper in stage A and placed again by place_mcu.py.
# Signal copper under and beside the module is taken up so the controller block can be placed and routed as one
# piece; the router joins those nets again. Power, ground, battery and converter copper stays.
RIP_BOX = (45.5, 89.5, 71.0, 110.5)
KEEP_NETS = ('PWR_GND', 'VBAT_', 'VBUS_', 'BRAKE_', 'BUCK5_', '+5V')
RELOCATE = {'U_CHOP_COMP', 'R_CHOP_PULLUP', 'C_MID', 'TP_SYS_PWR_EN'}   # the test pad would sit under the module


def xy(p): return (mm(p.x), mm(p.y))


def track_shape(t):
    if t.Type() == pcb.PCB_VIA_T:
        return Point(xy(t.GetPosition())).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)
    return LineString([xy(t.GetStart()), xy(t.GetEnd())]).buffer(mm(t.GetWidth()) / 2)


def t_layers(t):
    return LAYERS if t.Type() == pcb.PCB_VIA_T else (t.GetLayer(),)


def strip(c, b):
    newparts = set(c.byref)
    gone = [f for f in b.GetFootprints() if f.GetReference() not in newparts or f.GetReference() in RELOCATE]
    keep_handles = []
    for f in gone:
        keep_handles.append(f); b.RemoveNative(f)
    newnets = set(c.nets)
    for n in newnets:
        if not b.FindNet(n): b.Add(pcb.NETINFO_ITEM(b, n))
    sw = b.FindNet('+5V_SW')
    for t in b.GetTracks():
        if t.GetNetname() == '+5V_PRI': t.SetNet(sw)
    # The +5V_PRI plane on In4 under the south strip fed the analog comparators. +5V_SW now feeds a few light loads
    # (about 90 mA), so tracks carry it and In4 there becomes ground pour and a fourth signal layer for the controller.
    for z in list(b.Zones()):
        if z.GetNetname() == '+5V_PRI':
            STATS['zone removed: +5V_PRI ' + ','.join(pcb.BOARD.GetStandardLayerName(l) for l in z.GetLayerSet().Seq())] = 1
            keep_handles.append(z); b.RemoveNative(z)
    # copper of nets that no longer exist
    for t in list(b.GetTracks()):
        if t.GetNetname() and t.GetNetname() not in newnets:
            keep_handles.append(t); b.RemoveNative(t)
    for z in list(b.Zones()):
        if not z.GetIsRuleArea() and z.GetNetname() and z.GetNetname() not in newnets:
            raise ValueError('zone on a removed net: ' + z.GetNetname())
    from shapely.geometry import box as _box
    rip = _box(*RIP_BOX)
    for t in list(b.GetTracks()):
        n = t.GetNetname()
        if n and not n.startswith(KEEP_NETS) and track_shape(t).intersects(rip):
            STATS['rip:' + n] = STATS.get('rip:' + n, 0) + 1
            keep_handles.append(t); b.RemoveNative(t)
    # pads take their new nets
    for f in b.GetFootprints():
        ref = f.GetReference()
        f.SetValue(c.byref[ref]['value'])
        seen = {}
        for p in f.Pads():
            row = c.pins.get((ref, p.GetNumber()))
            if row is None: continue
            p.SetPinFunction(row['pin_name'])
            k = seen[p.GetNumber()] = seen.get(p.GetNumber(), -1) + 1
            p.SetNet(padnet(c, b, ref, p.GetNumber(), k, sum(q.GetNumber() == p.GetNumber() for q in f.Pads())))
    return keep_handles


def padnet(c, b, ref, num, k=0, n=1):
    """The board net for a pad: its netlist net, or the generated 'unconnected-(...)' net for a no-connect pin.
    A no-connect number shared by n pads (mounting tabs) gets one net per pad, suffixed _1.._n as gen.py names them."""
    row = c.pins[ref, num]
    name = row['net'] or c.nc_names.get((ref, num), '')
    if name and not row['net'] and n > 1: name += f'_{k + 1}'
    if not name: return pcb.NETINFO_LIST.OrphanedItem()
    n = b.FindNet(name)
    if n is None:
        n = pcb.NETINFO_ITEM(b, name); b.Add(n)
    return n


def place(c, b, path):
    added = []
    if 'U_XIAO' in POS:   # socket rows: assembly references at the centre of each row of seven holes
        (x, y), rot, side = POS['U_XIAO']
        d = 7.62 if rot == 0 else -7.62
        POS['J_SOCKET_XIAO_A'] = ((x, y - d), rot, side)
        POS['J_SOCKET_XIAO_B'] = ((x, y + d), rot, side)
    for ref, (pos, rot, side) in POS.items():
        if b.FindFootprintByReference(ref): continue
        f = c.footprint(c.byref[ref])
        f.SetPosition(pcb.VECTOR2I(nm(pos[0]), nm(pos[1])))
        b.Add(f)
        if side == 'B': f.Flip(f.GetPosition(), False)
        f.SetOrientationDegrees(rot)
        f.SetPath(pcb.KIID_PATH(path(ref)))
        seen = {}
        for p in f.Pads():
            row = c.pins[ref, p.GetNumber()]
            p.SetPinFunction(row['pin_name']); p.SetPinType('passive')
            k = seen[p.GetNumber()] = seen.get(p.GetNumber(), -1) + 1
            p.SetNet(padnet(c, b, ref, p.GetNumber(), k, sum(q.GetNumber() == p.GetNumber() for q in f.Pads())))
        if c.byref[ref]['populate'] == '0': f.SetAttributes(f.GetAttributes() | pcb.FP_DNP)
        added.append(f)
    return added


def clean(b, keep):
    """Remove copper touching a pad of another net (0.2 mm), then prune dangling ends until nothing changes."""
    pads = []
    for f in b.GetFootprints():
        for p in f.Pads():
            for li, layer in enumerate(LAYERS):
                if p.IsOnLayer(layer): pads.append((layer, p.GetNetname(), pad_shape(p, layer)))
    # unplated holes (socket locating pegs): copper keeps 0.35 mm from the hole edge (board edge-clearance 0.3 mm)
    npth = [Point(mm(p.GetPosition().x), mm(p.GetPosition().y)).buffer(mm(p.GetDrillSize().x) / 2)
            for f in b.GetFootprints() for p in f.Pads() if p.GetAttribute() == pcb.PAD_ATTRIB_NPTH]
    removed = 0
    for t in list(b.GetTracks()):
        g = track_shape(t); L = t_layers(t)
        if any(h.distance(g) < .35 for h in npth) or \
           any(layer in L and net != t.GetNetname() and poly.distance(g) < .2 for layer, net, poly in pads):
            STATS['short:' + t.GetNetname()] = STATS.get('short:' + t.GetNetname(), 0) + 1
            keep.append(t); b.RemoveNative(t); removed += 1
    zones = {}
    for z in b.Zones():
        if z.GetIsRuleArea() or not z.GetNetname(): continue
        for layer in LAYERS:
            if z.IsOnLayer(layer):
                zones.setdefault((z.GetNetname(), layer), []).append(shape(z.GetFilledPolysList(layer)))
    padnet = {}
    for layer, net, poly in pads: padnet.setdefault((net, layer), []).append(poly)
    while True:
        tr = [t for t in b.GetTracks() if t.Type() != pcb.PCB_VIA_T]
        vi = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T]
        def touches(net, layer, pt, me):
            P_ = Point(pt)
            if any(poly.distance(P_) < TOL for poly in padnet.get((net, layer), [])): return True
            if any(poly.contains(P_) for poly in zones.get((net, layer), [])): return True
            if any(v.GetNetname() == net and math.dist(xy(v.GetPosition()), pt) < mm(v.GetWidth(pcb.F_Cu)) / 2 for v in vi): return True
            for o in tr:
                if o is me or o.GetNetname() != net or o.GetLayer() != layer: continue
                if LineString([xy(o.GetStart()), xy(o.GetEnd())]).distance(P_) < TOL: return True
            return False
        dead = [t for t in tr if not (touches(t.GetNetname(), t.GetLayer(), xy(t.GetStart()), t) and touches(t.GetNetname(), t.GetLayer(), xy(t.GetEnd()), t))]
        for v in vi:
            net = v.GetNetname(); pt = xy(v.GetPosition()); r = mm(v.GetWidth(pcb.F_Cu)) / 2
            links = sum(1 for o in tr if o.GetNetname() == net and o not in dead and LineString([xy(o.GetStart()), xy(o.GetEnd())]).distance(Point(pt)) < r)
            anchored = sum(any(poly.distance(Point(pt)) < TOL for poly in padnet.get((net, layer), [])) or
                           any(poly.contains(Point(pt)) for poly in zones.get((net, layer), [])) for layer in LAYERS)
            if links + anchored < 2: dead.append(v)
        if not dead: break
        for t in dead:
            STATS[t.GetNetname()] = STATS.get(t.GetNetname(), 0) + 1
            keep.append(t); b.RemoveNative(t); removed += 1
    return removed


def drc(board_path, tag):
    report = WORK / f'drc-{tag}.json'
    subprocess.run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all',
                    '-o', str(report), str(board_path)], check=True, capture_output=True)
    return json.loads(report.read_text())


def summary(rep):
    return (sum(v['severity'] == 'error' for v in rep['violations']), len(rep['unconnected_items']),
            len(rep['schematic_parity']), sum(v['severity'] == 'warning' for v in rep['violations']))


def build(strip_only=False):
    WORK.mkdir(exist_ok=True)
    c = Contract(E / 'pdn_mcu'); draft = copy.copy(c); draft.out = WORK
    root, meta = schematic(draft)
    path = lambda ref: '/' + root + '/' + meta[ref]['sheet'] + '/' + meta[ref]['uuid']
    b = pcb.LoadBoard(str(SRC_BOARD))
    keep = strip(c, b)
    for f in b.GetFootprints(): f.SetPath(pcb.KIID_PATH(path(f.GetReference())))
    if not strip_only: keep += place(c, b, path)
    n = clean(b, keep)
    print('pruned', n, 'copper items', sorted(STATS.items(), key=lambda kv: -kv[1])[:40], flush=True)
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    target = WORK / ('stripped.kicad_pcb' if strip_only else 'pdn_mcu.kicad_pcb')
    pcb.SaveBoard(str(target), b)
    if strip_only: return target
    missing = sorted(set(c.byref) - {f.GetReference() for f in b.GetFootprints()})
    if missing: raise SystemExit(f'not placed: {missing}')
    # install as the routed board of the contract (the generated, unplaced board is kept in WORK)
    gen_copy = WORK / 'gen-unplaced.kicad_pcb'
    if not gen_copy.exists(): shutil.copy2(OUT / 'pdn_mcu.kicad_pcb', gen_copy)
    shutil.copy2(target, OUT / 'pdn_mcu.kicad_pcb')
    from common import overlaps
    ov = overlaps(b)
    (OUT / 'placement.json').write_text(json.dumps(dict(ok=not ov, errors=[], close=[], overlaps=ov, manual_positions=len(c.byref),
                                                       automatic_placement_warnings=[]), indent=1))
    rep = drc(OUT / 'pdn_mcu.kicad_pcb', 'placed')
    print('placed: errors %d, unconnected %d, parity %d, warnings %d' % summary(rep), 'overlaps', ov, flush=True)
    return target


if __name__ == '__main__':
    print(build('--strip-only' in sys.argv))
