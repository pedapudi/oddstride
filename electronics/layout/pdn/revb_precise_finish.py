#!/usr/bin/env python3
"""Motor core, P62 (precise guards): second finishing pass on the routed board, after tools/route.py --open-from.

The P62 parts sit in the densest part of the board, and five kinds of join are left after the first finisher pass:
  1. Long joins the finisher gave up on at its search budget (layout.json max_expansions, 16 M): the same finisher
     (route.py route_open) runs again on the pairs still open, with a larger budget. REF25 may use In1 here, as rev
     B's finished board did (CHANGES "Rev B layout").
  2. Ground and VBAT_PROT pads left on F.Cu pour pieces that tracks cut off: each piece gets a via to the In1
     ground plane or the In4 VBAT_PROT pour beside one of its pads (revb_sense.stitch).
  3. Any pad still apart from its net: the shortest track on F.Cu at the net's width to the net's largest piece, or
     to a via site inside its pour (join), clear of every other net by the larger of the two clearances.
  4. (In1 for REF25 from a via in the pad, if F.Cu fails.)
  5. Fixed edits (EDIT_TRACKS, EDIT_VIAS, EDIT_JOINS) found once on the routed board with the same one-layer search:
     REF25 at U_CMP_B pin 6 on In2, TOP_SNS, R_MID_T3's MID_SNS, C_BK pin 2 (boxed in by BK_OUT, as on rev B),
     PRS_G on B.Cu, and R_TOP_E pin 1's VBAT_PROT via. They skip copper already there, so they can be reapplied.

It starts each run from route.py's saved result (tools/out/pdn/best.kicad_pcb), so it can be rerun.

usage (from electronics/): tools/.venv/bin/python layout/pdn/revb_precise_finish.py   (after route.py --open-from)
       tools/.venv/bin/python layout/pdn/revb_precise_finish.py --edits-only   (step 5 alone, on the finished board)
"""
import json, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools'), str(HERE)]
import route                                   # noqa: E402
from common import Contract, pcb, fill, pad_shape, shape, LAYERS, run   # noqa: E402
from revb_sense import stitch, geom            # noqa: E402
from shapely.strtree import STRtree            # noqa: E402
from shapely.geometry import Point             # noqa: E402
from shapely.ops import unary_union            # noqa: E402
from shapely.prepared import prep              # noqa: E402
import heapq, math, re                         # noqa: E402

BUDGET = 150_000_000
IN1 = {'REF25': 47}                            # F.Cu, In1, In2, In3, B.Cu (route.py's default mask 45 plus In1)
POUR = {'PWR_GND': pcb.In1_Cu, 'VBAT_PROT': pcb.In4_Cu}   # the plane or pour each net's island pads reach by a via


# 5. Targeted joins on the finished board, found once on it (one-layer shortest paths, checked against every other net)
#    and fixed here, so reruns from the same routed board give the same copper:
EDIT_TRACKS = [
    # MID_SNS: R_MID_T3 pin 2 to the trio's In2 link (via east of the pad)
    ('MID_SNS', pcb.F_Cu, .2, [(79.825, 84.75), (80.67, 84.75)]),
    ('MID_SNS', pcb.In2_Cu, .2, [(80.67, 84.75), (80.45, 84.75), (79.0, 83.3), (78.45, 83.3), (76.1, 85.65)]),
    # REF25: U_CMP_B pin 6 on In2 to the chain's via at (57.8, 92.45), from a via in the pad as rev B's In1 link was
    ('REF25', pcb.In2_Cu, .2, [(64.475, 92.5), (61.6, 92.5), (61.3, 92.2), (58.05, 92.2), (57.8, 92.45)]),
    # TOP_SNS: C_TOP's via to U_CMP_MID pin 5's via on In2
    ('TOP_SNS', pcb.In2_Cu, .2, [(70.4, 99.65), (69.5, 99.65), (65.25, 103.9), (60.2, 103.9)]),
    # C_BK pin 2 to ground on F.Cu, rev B's track (its pour piece is boxed in by BK_OUT)
    ('PWR_GND', pcb.F_Cu, .25, [(43.0, 101.475), (43.1, 101.475), (43.7, 102.075), (43.8, 102.075), (43.9, 102.175),
                                (44.4, 102.175), (44.5, 102.275), (44.8, 102.275), (45.4, 102.875)]),
    # PRS_G: Q_LWEAK pin 2's via to R_PRS_B's via on B.Cu (30 mm; the only one-layer path left on the routed board)
    ('PRS_G', pcb.B_Cu, .2, [(79.75, 86.5), (79.1, 86.5), (78.2, 87.4), (77.25, 87.4), (76.75, 86.9), (76.75, 84.35),
                             (73.6, 81.2), (73.6, 80.1), (68.95, 75.45), (68.95, 63.4), (69.0, 63.35), (69.0, 61.15),
                             (68.45, 60.6), (68.45, 58.05), (68.65, 57.85)]),
]
EDIT_VIAS = [('MID_SNS', (80.67, 84.75)), ('REF25', (64.475, 92.5)), ('PRS_G', (79.75, 86.5))]
# R_TOP_E pin 1: its F.Cu VBAT_PROT piece is cut off; a via beside it reaches the B.Cu VBAT_PROT pour.
EDIT_JOINS = [('R_TOP_E', '1', pcb.F_Cu, pcb.B_Cu)]


def pieces(b, net):
    """The net's copper in connected pieces (pour fills, tracks, vias, pads, joined where they touch on a shared
    layer): a list of pieces, largest first, each a list of (layers, shape, pad or None)."""
    items = []
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != net: continue
        for L in LAYERS:
            if z.IsOnLayer(L):
                f = shape(z.GetFilledPolysList(L))
                items += [({L}, g, None) for g in getattr(f, 'geoms', [f]) if not g.is_empty]
    for t in b.GetTracks():
        if t.GetNetname() == net:
            items.append((set(LAYERS) if t.Type() == pcb.PCB_VIA_T else {t.GetLayer()}, geom(t).buffer(.01), None))
    for f in b.GetFootprints():
        for p in f.Pads():
            ls = {L for L in LAYERS if p.IsOnLayer(L)}
            if p.GetNetname() == net and ls:   # one item per pad, on all its layers (a through-hole pad joins them)
                items.append((ls, pad_shape(p, min(ls)).buffer(.01), p))
    parent = list(range(len(items)))
    def find(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    tree = STRtree([g for _, g, _ in items])
    for i, (ls, g, _) in enumerate(items):
        for j in tree.query(g):
            j = int(j)
            if j > i and ls & items[j][0] and g.intersects(items[j][1]): parent[find(i)] = find(j)
    groups = {}
    for i in range(len(items)): groups.setdefault(find(i), []).append(i)
    return sorted(([items[i] for i in g] for g in groups.values()), key=len, reverse=True)


def island_pads(b, net):
    """One pad from each piece of net's copper other than the largest."""
    return [next(p for _, _, p in g if p) for g in pieces(b, net)[1:] if any(p for _, _, p in g)]


def rules(c):
    """Track width and clearance minimums per net from the board's rules file (pdn.kicad_dru); default 0.2 mm."""
    W, C = {}, {}
    for net, body in re.findall(r"A\.NetName == '([^']+)'\"\)\s*(.*?)\)\s*$", (c.out / 'pdn.kicad_dru').read_text(), re.M):
        if m := re.search(r'track_width \(min ([\d.]+)mm', body): W[net] = float(m[1])
        if m := re.search(r'clearance \(min ([\d.]+)mm', body): C[net] = float(m[1])
    return W, C


def join(b, pad, layer, R, via=False, pour=None, margin=6.0, G=.05):
    """Shortest track on layer (the net's minimum width) from pad to the net's largest piece, or, with pour, to the
    nearest spot where a via lands inside the net's pour on that layer; 8-way on a G grid, clear of other-net copper
    by the larger of the two nets' clearances (other-net vias and through pads block every layer). With via, the
    track starts from a via at the pad's centre (rev B's REF25 link). Adds the copper; returns the end point or None."""
    W, C = R; net = pad.GetNetname(); w = W.get(net, .2)
    x0, y0 = pad.GetPosition().x / 1e6, pad.GetPosition().y / 1e6
    obs, every = [], []
    for f in b.GetFootprints():
        for q in f.Pads():
            if q.GetNetname() == net: continue
            for L in LAYERS:
                if q.IsOnLayer(L):
                    g = pad_shape(q, L).buffer(max(.2, C.get(q.GetNetname(), .2)))
                    every.append(g)
                    if L == layer: obs.append(g)
    for t in b.GetTracks():
        if t.GetNetname() == net: continue
        g = geom(t).buffer(max(.2, C.get(t.GetNetname(), .2)))
        every.append(g)
        if t.Type() == pcb.PCB_VIA_T or t.GetLayer() == layer: obs.append(g)
    E = unary_union(every)
    if pour is None:
        goal = unary_union([g for ls, g, _ in pieces(b, net)[0] if layer in ls])
    else:   # via sites: inside the pour on pour by 0.4 mm, clear of everything by the via's radius
        goal = unary_union([shape(z.GetFilledPolysList(pour)) for z in b.Zones()
                            if not z.GetIsRuleArea() and z.GetNetname() == net and z.IsOnLayer(pour)]).buffer(-.4)
        goal = goal.difference(E.buffer(.31))
    if goal.is_empty: return None
    if via and E.distance(Point(x0, y0)) < .31: return None   # no room for the via on the other layers
    blk = prep(unary_union(obs).buffer(w / 2 + .01)); gl = prep(goal)
    own = prep(pad_shape(pad, layer) if not via else Point(x0, y0).buffer(.3))   # a track may start anywhere on it
    q = [(0, (0, 0))]; came = {(0, 0): None}; cost = {(0, 0): 0}; n = int(margin / G); end = None
    while q:
        c0, c = heapq.heappop(q)
        if c0 > cost[c]: continue
        pt = Point(x0 + c[0] * G, y0 + c[1] * G)
        if gl.contains(pt) and not own.contains(pt): end = c; break
        for d in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            m = (c[0] + d[0], c[1] + d[1])
            if abs(m[0]) > n or abs(m[1]) > n: continue
            pm = Point(x0 + m[0] * G, y0 + m[1] * G)
            if blk.contains(pm) and not own.contains(pm): continue
            turn = .5 if came[c] is not None and (c[0] - came[c][0], c[1] - came[c][1]) != d else 0
            k = c0 + math.hypot(*d) + turn
            if k < cost.get(m, 1e18): cost[m] = k; came[m] = c; heapq.heappush(q, (k, m))
    if end is None: return None
    path = [end]
    while came[path[-1]] is not None: path.append(came[path[-1]])
    path = path[::-1]
    corners = [path[0]] + [p for a, p, z in zip(path, path[1:], path[2:]) if (p[0]-a[0], p[1]-a[1]) != (z[0]-p[0], z[1]-p[1])] + [path[-1]]
    pts = [pcb.VECTOR2I(round((x0 + i * G) * 1e6), round((y0 + j * G) * 1e6)) for i, j in corners]
    pts[0] = pad.GetPosition()
    for a, z in zip(pts, pts[1:]):
        t = pcb.PCB_TRACK(b); t.SetStart(a); t.SetEnd(z); t.SetWidth(round(w * 1e6)); t.SetLayer(layer); t.SetNet(pad.GetNet()); b.Add(t)
    for at in ([pad.GetPosition()] if via else []) + ([pts[-1]] if pour is not None else []):
        v = pcb.PCB_VIA(b); v.SetPosition(at); v.SetWidth(600000); v.SetDrill(300000); v.SetNet(pad.GetNet()); b.Add(v)
    return (round(mm_(pts[-1].x), 2), round(mm_(pts[-1].y), 2))


def mm_(v): return v / 1e6


def edits(b, R):
    """Step 5: EDIT_TRACKS, EDIT_VIAS and EDIT_JOINS, skipping copper already there, so it can be applied again."""
    v = lambda p: pcb.VECTOR2I(round(p[0] * 1e6), round(p[1] * 1e6))
    have = {(t.GetNetname(), t.GetLayer(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y) for t in b.GetTracks()}
    for net, layer, w, pts in EDIT_TRACKS:
        for a, z in zip(pts, pts[1:]):
            A, Z = v(a), v(z)
            if {(net, layer, A.x, A.y, Z.x, Z.y), (net, layer, Z.x, Z.y, A.x, A.y)} & have: continue
            t = pcb.PCB_TRACK(b); t.SetStart(A); t.SetEnd(Z); t.SetWidth(round(w * 1e6)); t.SetLayer(layer)
            t.SetNet(b.FindNet(net)); b.Add(t)
    vias = {(t.GetNetname(), t.GetPosition().x, t.GetPosition().y) for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T}
    for net, p in EDIT_VIAS:
        if (net, v(p).x, v(p).y) in vias: continue
        t = pcb.PCB_VIA(b); t.SetPosition(v(p)); t.SetWidth(600000); t.SetDrill(300000); t.SetNet(b.FindNet(net)); b.Add(t)
    fill(b)
    for ref, num, layer, pour in EDIT_JOINS:
        p = next(q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber() == num)
        if p in island_pads(b, p.GetNetname()):
            print(f'{ref}.{num}: joined at', join(b, p, layer, R, pour=pour)); fill(b)


def main():
    c = Contract(E / 'pdn'); c.config['max_expansions'] = BUDGET
    if '--edits-only' in sys.argv:   # step 5 alone, on the finished board
        b = c.board(); edits(b, rules(c)); report(route.finish_copper(c, b)[0]); return
    c.config['net_layer_masks'] = {**c.config.get('net_layer_masks', {}), **IN1}
    # Start from route.py's own result (best.kicad_pcb, saved before its copper finish), never from this script's
    # output, so a rerun gives the same board instead of adding its joins and vias a second time.
    b = pcb.LoadBoard(str(c.out / 'best.kicad_pcb')); fill(b); pcb.SaveBoard(str(c.pcb), b)
    rep = c.out / 'routing-drc.json'
    run(['kicad-cli', 'pcb', 'drc', '--format', 'json', '--schematic-parity', '--severity-all', '-o', str(rep), str(c.pcb)])
    opened = json.loads(rep.read_text())
    b = pcb.LoadBoard(str(c.pcb))
    R = rules(c)
    eng = route.Engine(c, b); added = []
    failed = route.route_open(c, b, eng, opened, time.monotonic() + 1200, added); eng.close()
    print('finisher, larger budget:', len(added), 'items added; open:', [f for f in failed if f['ref'] != '-'])
    fill(b)
    for net, layer in POUR.items():
        for p in island_pads(b, net):
            f = p.GetParentFootprint()
            print(f'{f.GetReference()}.{p.GetNumber()} ({net}): via to its pour at', stitch(b, f, p.GetNumber(), layer))
        fill(b)
    for net in sorted({f['net'] for f in failed if f['ref'] != '-'} | set(POUR)):
        for p in island_pads(b, net):
            f = p.GetParentFootprint(); r = join(b, p, pcb.F_Cu, R)
            if r is None and net in POUR: r = join(b, p, pcb.F_Cu, R, pour=POUR[net])
            if r is None and net in IN1: r = join(b, p, pcb.In1_Cu, R, via=True)
            print(f'{f.GetReference()}.{p.GetNumber()} ({net}): joined at', r); fill(b)
    edits(b, R)
    report(route.finish_copper(c, b)[0])


def report(drc):
    print('DRC: errors %d, unconnected %d, parity %d' % (sum(v['severity'] == 'error' for v in drc['violations']),
                                                        len(drc['unconnected_items']), len(drc['schematic_parity'])))


if __name__ == '__main__':
    main()
