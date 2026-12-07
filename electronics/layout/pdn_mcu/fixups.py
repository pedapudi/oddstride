#!/usr/bin/env python3
"""Close the gaps the router leaves after the controller block is placed (pdn_mcu).

1. Pour pieces cut off by the new parts. For every pour net (ground, precharge drain), the filled pieces on each layer
   are joined through the vias and through-hole pads of that net; a piece not joined to the largest group gets one
   via where the via and its clearance fit inside that piece and inside a piece of the main group on another layer.
2c. Analog copper reused: for each open net, the analog board's copper of that net (or of the analog net it was renamed
    from, REUSE) is copied where it clears other copper; much of it was stripped only because it crossed the module area.
2. Layer changes that lost their via: two tracks of one net on different layers that end at the same point get a via
   there when it clears other copper.
3. Ground pads the router could not reach: a via beside the pad, on the ground plane, joined by a short track.
Every via keeps the net-class size and 0.2 mm (0.5 mm to battery-side copper) from other pads, tracks and vias on all
layers. Pour fills are not obstacles: they refill around a via or a short track, and a hole that size does not split
a pour (measure.py checks the main paths afterwards).
usage (from electronics/tools): .venv/bin/python ../layout/pdn_mcu/fixups.py <drc.json>
"""
import json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools')]
from common import Contract, LAYERS, pcb, pad_shape, shape, fill
from shapely.geometry import LineString, Point
from shapely.ops import unary_union
from shapely.prepared import prep
from shapely.strtree import STRtree

mm, nm = pcb.ToMM, pcb.FromMM
HV = ('VBAT_', 'VBUS_', 'BRAKE_', 'HS_DRAIN', 'PCH_')
# (analog net, pdn_mcu net): U_PCH_LIMIT EN was WIN and is PERMIT; PCH_TIMER moved from U_SOFT_CMP pin 3 to pin 2.
# The core TMP1075 moved to the controller bus: the analog TMP1075-to-INA237 link (box x 30..45, y 45..68) now carries it.
REUSE = [('WIN', 'PERMIT', None), ('PCH_TIMER', 'PCH_TIMER', None),
         ('PDN_PRI_I2C_SDA', 'I2C3_SDA', (30, 45, 45, 68)), ('PDN_PRI_I2C_SCL', 'I2C3_SCL', (30, 45, 45, 68)),
         ('+5V_PRI', '+3V3', (33, 45.5, 40.5, 51))]   # its supply pin and C_TMP, now on +3V3


def copper(b, zones=False):
    """Other-net obstacles per layer: [(net, geometry)]."""
    per = {l: [] for l in LAYERS}
    for f in b.GetFootprints():
        for p in f.Pads():
            for l in LAYERS:
                if p.IsOnLayer(l): per[l].append((p.GetNetname(), pad_shape(p, l)))
            if p.GetAttribute() == pcb.PAD_ATTRIB_NPTH:
                h = Point(mm(p.GetPosition().x), mm(p.GetPosition().y)).buffer(mm(max(p.GetDrillSize().x, p.GetDrillSize().y)) / 2)
                for l in LAYERS: per[l].append(('#hole', h))
    for t in b.GetTracks():
        if t.Type() == pcb.PCB_VIA_T:
            g = Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)
            for l in LAYERS: per[l].append((t.GetNetname(), g))
        else:
            g = LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2)
            per[t.GetLayer()].append((t.GetNetname(), g))
    for z in b.Zones() if zones else []:
        if z.GetIsRuleArea() or not z.GetNetname() or z.GetNetname() == 'PWR_GND': continue   # the ground pour refills around
        for l in LAYERS:
            if z.IsOnLayer(l): per[l].append((z.GetNetname(), shape(z.GetFilledPolysList(l))))
    return {l: (v, STRtree([g for _, g in v])) for l, v in per.items()}


def via_fits(cu, net, x, y, dia, rules, others=False):
    c = Point(x, y).buffer(dia / 2)
    if any(r.intersects(c) for r in rules): return False
    for l, (items, tree) in cu.items():
        for k in tree.query(c.buffer(.5)):
            n, g = items[k]
            if n == net: continue
            gap = .2 if others and n != '#hole' else .5 if n.startswith(HV) else .3 if n == '#hole' else .2
            if g.distance(c) < gap: return False
    return True


def add_via(b, net, x, y, nc):
    v = pcb.PCB_VIA(b); v.SetPosition(pcb.VECTOR2I(nm(x), nm(y)))
    v.SetWidth(nm(nc['via'])); v.SetDrill(nm(nc['drill'])); v.SetNet(b.FindNet(net)); v.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
    b.Add(v); return v


def add_track(b, net, a, z, layer, w):
    t = pcb.PCB_TRACK(b); t.SetStart(pcb.VECTOR2I(nm(a[0]), nm(a[1]))); t.SetEnd(pcb.VECTOR2I(nm(z[0]), nm(z[1])))
    t.SetLayer(layer); t.SetWidth(nm(w)); t.SetNet(b.FindNet(net)); b.Add(t)


def pieces(b, net):
    out = []
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() != net: continue
        for l in LAYERS:
            if not z.IsOnLayer(l): continue
            g = shape(z.GetFilledPolysList(l))
            for p in getattr(g, 'geoms', [g]):
                if not p.is_empty: out.append((l, p))
    return out


def stitch(c, b, net, rules):
    nc = c.classes[net]
    ps = pieces(b, net)
    joins = [Point(mm(t.GetPosition().x), mm(t.GetPosition().y)) for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == net]
    joins += [Point(mm(p.GetPosition().x), mm(p.GetPosition().y)) for f in b.GetFootprints() for p in f.Pads()
              if p.GetNetname() == net and p.GetDrillSize().x and p.GetAttribute() != pcb.PAD_ATTRIB_NPTH]
    parent = list(range(len(ps)))
    def root(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    tree = STRtree([p for _, p in ps])
    for j in joins:
        hit = [k for k in tree.query(j) if ps[k][1].contains(j)]
        for k in hit[1:]: parent[root(k)] = root(hit[0])
    groups = {}
    for i in range(len(ps)): groups.setdefault(root(i), []).append(i)
    main = max(groups.values(), key=lambda g: sum(ps[i][1].area for i in g))
    mainu = {l: unary_union([ps[i][1] for i in main if ps[i][0] == l]) for l in LAYERS}
    r = nc['via'] / 2
    nvias = [(mm(t.GetPosition().x), mm(t.GetPosition().y)) for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == net]
    npads = [pd for f in b.GetFootprints() for pd in f.Pads() if pd.GetNetname() == net]
    inside = {l: prep(mainu[l].buffer(-(r + .1))) for l in LAYERS}   # via sites that land on the main pour of a layer
    added = 0; left = []
    cu = copper(b)
    r = nc['via'] / 2
    for g in groups.values():
        if g is main: continue
        done = False
        for i in g:
            l, p = ps[i]
            inner = p.buffer(-(r + .25))
            if inner.is_empty: continue
            x0, y0, x1, y1 = inner.bounds
            pts = [inner.representative_point()] + [Point(x0 + (x1 - x0) * u / 8, y0 + (y1 - y0) * v / 8) for u in range(9) for v in range(9)]
            for pt in pts:
                if not inner.contains(pt): continue
                if not any(ll != l and inside[ll].contains(pt) for ll in LAYERS): continue
                if via_fits(cu, net, pt.x, pt.y, nc['via'], rules):
                    add_via(b, net, pt.x, pt.y, nc); added += 1; done = True; cu = copper(b); break
            if done: break
        if not done:
            # No via room inside the piece: a dogbone from a pad of the net in it to a via site over the main pour.
            for i in g:
                l, p = ps[i]
                for pd in npads:
                        if done or not pd.IsOnLayer(l) or not pad_shape(pd, l).intersects(p): continue
                        px, py = mm(pd.GetPosition().x), mm(pd.GetPosition().y)
                        # first a straight stub to an existing via of the net (no new hole)
                        for vx, vy in sorted(nvias, key=lambda v: math.dist(v, (px, py))):
                            if math.dist((vx, vy), (px, py)) > 3.6: break
                            if p.buffer(.01).contains(Point(vx, vy)): continue   # already in this piece
                            seg = LineString([(px, py), (vx, vy)]).buffer(.15)
                            items, tree = cu[l]
                            if any(items[q][0] != net and items[q][1].distance(seg) < .2 for q in tree.query(seg.buffer(.3))): continue
                            add_track(b, net, (px, py), (vx, vy), l, .3); added += 1; done = True; cu = copper(b); break
                        for rr in (.9, 1.2, 1.5, 1.9, 2.4, 3.0) if not done else ():
                            for k in range(48):
                                a = 2 * math.pi * k / 48; pt = Point(px + rr * math.cos(a), py + rr * math.sin(a))
                                if not any(ll != l and inside[ll].contains(pt) for ll in LAYERS): continue
                                if not via_fits(cu, net, pt.x, pt.y, nc['via'], rules): continue
                                seg = LineString([(px, py), (pt.x, pt.y)]).buffer(.15)
                                items, tree = cu[l]
                                if any(items[q][0] != net and items[q][1].distance(seg) < .2 for q in tree.query(seg.buffer(.3))): continue
                                add_via(b, net, pt.x, pt.y, nc); add_track(b, net, (px, py), (pt.x, pt.y), l, .3); added += 1; done = True
                                cu = copper(b); break
                            if done: break
                if done: break
        if not done: left.append((pcb.BOARD.GetStandardLayerName(ps[g[0]][0]), [round(v, 1) for v in ps[g[0]][1].bounds]))
    return added, left


def main():
    c = Contract(E / 'pdn_mcu')
    rep = json.loads(Path(sys.argv[1]).read_text())
    b = pcb.LoadBoard(str(c.pcb))
    classes = {n: dict(via=float(v['via']), drill=float(v['drill'])) for n, v in c.classes.items()}
    c.classes = {n: {**v, **classes[n]} for n, v in c.classes.items()}
    rules = [shape(z.Outline()) for z in b.Zones() if z.GetIsRuleArea() and z.GetDoNotAllowVias()]
    log = {}
    # 0. duplicate tracks (same net, layer and ends) left by earlier passes
    seen = set()
    for t in list(b.GetTracks()):
        if t.Type() == pcb.PCB_VIA_T:
            k = (t.GetNetname(), 'via', round(mm(t.GetPosition().x), 3), round(mm(t.GetPosition().y), 3))
            if k in seen: b.RemoveNative(t); log['duplicate tracks removed'] = log.get('duplicate tracks removed', 0) + 1
            else: seen.add(k)
            continue
        ends = sorted([(round(mm(t.GetStart().x), 3), round(mm(t.GetStart().y), 3)), (round(mm(t.GetEnd().x), 3), round(mm(t.GetEnd().y), 3))])
        k = (t.GetNetname(), t.GetLayer(), *ends)
        if k in seen: b.RemoveNative(t); log['duplicate tracks removed'] = log.get('duplicate tracks removed', 0) + 1
        else: seen.add(k)
    # 0b. Solid plane joints for plated pins whose thermal spokes the surrounding lanes leave starved (the analog
    # board does the same for J_LINK 12 and the switch shields). U_XIAO 13 is the module ground pin in the socket
    # row: the pins either side take the north and south spokes and the south-strip lanes the diagonal ones. The
    # socket pin is soldered by the assembler's THT process, which handles plane-joined connector grounds.
    SOLID = [('U_XIAO', '13')]
    for r, n in SOLID:
        for p in b.FindFootprintByReference(r).Pads():
            if p.GetNumber() == n: p.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
    # 0c. Reference designators off the silkscreen, as on the analog board (its 289 are all hidden): among the
    # module and the fine-pitch logic they overlap pads and each other; the assembly drawing carries them.
    for f in b.GetFootprints(): f.Reference().SetVisible(False)
    # 2. lost layer changes
    tracks = [t for t in b.GetTracks() if t.Type() != pcb.PCB_VIA_T]
    ends = {}
    for t in tracks:
        for p in (t.GetStart(), t.GetEnd()): ends.setdefault((t.GetNetname(), round(mm(p.x), 3), round(mm(p.y), 3)), set()).add(t.GetLayer())
    vias = {(t.GetNetname(), round(mm(t.GetPosition().x), 3), round(mm(t.GetPosition().y), 3)) for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T}
    open_nets = {i['description'].split('[')[1].split(']')[0] for u in rep['unconnected_items'] for i in u['items'] if '[' in i['description']}
    cu = copper(b)
    for (net, x, y), layers in ends.items():
        if net in open_nets and len(layers) > 1 and (net, x, y) not in vias and via_fits(cu, net, x, y, c.classes[net]['via'], rules):
            add_via(b, net, x, y, c.classes[net]); log.setdefault('layer-change vias', []).append([net, x, y]); cu = copper(b)
    # 2b. a track end left open beside a via of its own net (within 1 mm): join it on its layer
    for u in rep['unconnected_items']:
        for i in u['items']:
            if not i['description'].startswith('Track'): continue
            t = next((q for q in b.GetTracks() if q.m_Uuid.AsString() == i['uuid']), None)
            if t is None: continue
            net = t.GetNetname(); w = mm(t.GetWidth())
            for e in (t.GetStart(), t.GetEnd()):
                ex, ey = mm(e.x), mm(e.y)
                if any(q is not t and q.GetNetname() == net and (q.Type() == pcb.PCB_VIA_T or q.GetLayer() == t.GetLayer())
                       and any(math.dist((ex, ey), (mm(pp.x), mm(pp.y))) < .05 for pp in
                               ((q.GetPosition(),) if q.Type() == pcb.PCB_VIA_T else (q.GetStart(), q.GetEnd())))
                       for q in b.GetTracks()): continue   # this end already meets copper of its own net
                vs = [v for v in b.GetTracks() if v.Type() == pcb.PCB_VIA_T and v.GetNetname() == net
                      and 0.05 < math.dist((ex, ey), (mm(v.GetPosition().x), mm(v.GetPosition().y))) < 1.0]
                if not vs: continue
                v = min(vs, key=lambda v: math.dist((ex, ey), (mm(v.GetPosition().x), mm(v.GetPosition().y))))
                vx, vy = mm(v.GetPosition().x), mm(v.GetPosition().y)
                seg = LineString([(ex, ey), (vx, vy)]).buffer(w / 2)
                items, tree = cu[t.GetLayer()]
                if any(items[q][0] != net and items[q][1].distance(seg) < .2 for q in tree.query(seg.buffer(.3))): continue
                add_track(b, net, (ex, ey), (vx, vy), t.GetLayer(), w); log.setdefault('ends joined to a via', []).append([net, round(ex, 2), round(ey, 2)])
                cu = copper(b); break
    # 2c. analog escapes reused: where a net of the analog core only changed its name or one end, its copper there is
    # still a good path (it was laid out with the power pours). Copy each analog track and via of the listed net when it
    # clears every other-net pad, track and via by 0.2 mm (pours refill around it).
    A = pcb.LoadBoard(str(E / 'tools/out/pdn/pdn.kicad_pcb'))
    def akey(t):
        if t.Type() == pcb.PCB_VIA_T: return ('via', round(mm(t.GetPosition().x), 2), round(mm(t.GetPosition().y), 2))
        return (t.GetLayer(), *sorted([(round(mm(t.GetStart().x), 2), round(mm(t.GetStart().y), 2)), (round(mm(t.GetEnd().x), 2), round(mm(t.GetEnd().y), 2))]))
    analog_geo = {akey(t) for t in A.GetTracks()}

    def blockers(g, layer):
        """New (non-analog) signal copper within 0.2 mm of g on layer (every layer when None). Analog copper comes first:
        it was laid out with the power pours, and ripped copper of it is never ripped again, so this converges."""
        out = []
        for q in b.GetTracks():
            if q.GetNetname() == new_net or c.classes.get(q.GetNetname(), {}).get('method') in ('pour', 'plane') or akey(q) in analog_geo: continue
            if q.Type() == pcb.PCB_VIA_T: qg = Point(mm(q.GetPosition().x), mm(q.GetPosition().y)).buffer(mm(q.GetWidth(pcb.F_Cu)) / 2)
            elif layer is None or q.GetLayer() == layer: qg = LineString([(mm(q.GetStart().x), mm(q.GetStart().y)), (mm(q.GetEnd().x), mm(q.GetEnd().y))]).buffer(mm(q.GetWidth()) / 2)
            else: continue
            if qg.distance(g) < .2: out.append(q)
        return out
    same = {n for n in open_nets if A.FindNet(n)} - {'PWR_GND'} - {r[1] for r in REUSE}   # unrenamed nets: their own analog copper
    for old_net, new_net, bx in REUSE + [(n, n, None) for n in sorted(same)]:
        if new_net not in open_nets: continue
        cu0 = copper(b, zones=False); n = 0
        have = {(t.GetNetname(), t.Type() == pcb.PCB_VIA_T or t.GetLayer(), round(mm(t.GetStart().x), 2), round(mm(t.GetStart().y), 2),
                 round(mm(t.GetEnd().x), 2), round(mm(t.GetEnd().y), 2)) for t in b.GetTracks()}
        # Copy whole analog chains (tracks and vias joined end to end) or nothing: a partial copy leaves fragments the
        # finisher must then join where they lie, which closed fewer links than it opened (passes 22 to 25).
        mine = [t for t in A.GetTracks() if t.GetNetname() == old_net and not (bx and not all(
            bx[0] <= mm(q.x) <= bx[2] and bx[1] <= mm(q.y) <= bx[3] for q in (t.GetStart(), t.GetEnd())))]
        def pts(t): return [(round(mm(q.x), 2), round(mm(q.y), 2)) for q in ((t.GetPosition(),) if t.Type() == pcb.PCB_VIA_T else (t.GetStart(), t.GetEnd()))]
        par = list(range(len(mine))); at = {}
        def root(i):
            while par[i] != i: i = par[i]
            return i
        for i, t in enumerate(mine):
            for p in pts(t):
                if p in at: par[root(i)] = root(at[p])
                else: at[p] = i
        chains = {}
        for i in range(len(mine)): chains.setdefault(root(i), []).append(mine[i])
        for chain in chains.values():
            todo = [t for t in chain if (new_net, t.Type() == pcb.PCB_VIA_T or t.GetLayer(), round(mm(t.GetStart().x), 2), round(mm(t.GetStart().y), 2),
                    round(mm(t.GetEnd().x), 2), round(mm(t.GetEnd().y), 2)) not in have]
            if not todo: continue
            geo = []
            for t in todo:
                if t.Type() == pcb.PCB_VIA_T: geo.append((None, Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2), t))
                else: geo.append((t.GetLayer(), LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2), t))
            def fits(l, g, t):
                if l is None: return via_fits(cu0, new_net, mm(t.GetPosition().x), mm(t.GetPosition().y), mm(t.GetWidth(pcb.F_Cu)), rules, others=True)
                items, tree = cu0[l]
                return not any(items[q][0] != new_net and items[q][1].distance(g) < .2 for q in tree.query(g.buffer(.3)))
            if not all(fits(*e) for e in geo):
                # Analog copper of a main-path net (a sense tap of the motor rail or battery) comes first: new signal
                # tracks and vias in its way are removed and routed again; pads or analog copper in the way still block it.
                # Only for those nets: giving every reused signal net this priority ripped 93 new tracks and left more
                # links open than it closed (pass 24).
                if c.classes[new_net]['method'] != 'pour': continue
                rip = {q.m_Uuid.AsString(): q for l, g, t in geo for q in blockers(g, l)}
                if any(not fits(l, g, t) and not blockers(g, l) for l, g, t in geo): continue   # a pad or analog copper blocks it
                for q in rip.values(): log.setdefault('ripped for analog copper', []).append(q.GetNetname()); b.RemoveNative(q)
                cu0 = copper(b)
                if not all(fits(*e) for e in geo): continue
            for l, g, t in geo:
                if l is None: add_via(b, new_net, mm(t.GetPosition().x), mm(t.GetPosition().y), dict(via=mm(t.GetWidth(pcb.F_Cu)), drill=mm(t.GetDrillValue())))
                else: add_track(b, new_net, (mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y)), l, mm(t.GetWidth()))
                n += 1
            cu0 = copper(b)
        log.setdefault('analog copper reused', []).append([old_net, new_net, n])
    # 2d. Floating fragments of open signal nets (copper joined to no pad of its net, left by earlier partial copies
    # and rips) are removed: the finisher would otherwise have to join them where they lie, and they carry nothing.
    for net in sorted(open_nets):
        if c.classes.get(net, {}).get('method') not in ('track', 'pour'): continue
        its = []
        for z in b.Zones():   # pour fills join copper too
            if z.GetIsRuleArea() or z.GetNetname() != net: continue
            for l in LAYERS:
                if z.IsOnLayer(l):
                    zg = shape(z.GetFilledPolysList(l))
                    for zp in getattr(zg, 'geoms', [zg]):
                        if not zp.is_empty: its.append(('pad', None, {l: zp}))   # a fill counts as an anchor, like a pad
        for f in b.GetFootprints():
            for p in f.Pads():
                if p.GetNetname() == net: its.append(('pad', None, {l: pad_shape(p, l) for l in LAYERS if p.IsOnLayer(l)}))
        for t in b.GetTracks():
            if t.GetNetname() != net: continue
            if t.Type() == pcb.PCB_VIA_T: g = Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2); its.append(('cu', t, {l: g for l in LAYERS}))
            else: its.append(('cu', t, {t.GetLayer(): LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2)}))
        par = list(range(len(its)))
        def root(i):
            while par[i] != i: i = par[i]
            return i
        for i in range(len(its)):
            for j in range(i):
                if any(l in its[j][2] and its[i][2][l].distance(its[j][2][l]) < .001 for l in its[i][2]): par[root(i)] = root(j)
        grp = {}
        for i in range(len(its)): grp.setdefault(root(i), []).append(i)
        for g in grp.values():
            if any(its[i][0] == 'pad' for i in g): continue
            for i in g: b.RemoveNative(its[i][1])
            log.setdefault('floating fragments removed', []).append([net, len(g)])
    cu = copper(b)
    # 3. Pads the finisher could not reach: a via beside the pad, joined by a short F.Cu stub (a dogbone), so the
    # link can come in on any layer. Ground pads go straight to the planes this way. Signal pads get one only when
    # they are surface pads boxed in on F.Cu (the expander's middle pins, resistors among the module's lanes).
    for u in rep['unconnected_items']:
        for i in u['items']:
            d = i['description']
            if not d.startswith('Pad') or '[' not in d: continue
            net = d.split('[')[1].split(']')[0]
            if net != 'PWR_GND' and c.classes.get(net, {}).get('method') != 'track': continue
            ref = d.split(' of ')[1].split(' ')[0]; num = d.split(' ')[1]
            f = b.FindFootprintByReference(ref)
            p = next((q for q in f.Pads() if q.GetNumber() == num), None)
            if p is None or (net != 'PWR_GND' and p.GetDrillSize().x): continue
            px, py = mm(p.GetPosition().x), mm(p.GetPosition().y)
            nc = c.classes[net]; best = None
            for rr in (.9, 1.2, 1.5, 1.9, 2.4, 3.0, 3.6):
                for k in range(48):
                    a = 2 * math.pi * k / 48; x, y = px + rr * math.cos(a), py + rr * math.sin(a)
                    if not via_fits(cu, net, x, y, nc['via'], rules): continue
                    seg = LineString([(px, py), (x, y)]).buffer(max(.15, nc['width'] / 2))
                    items, tree = cu[pcb.F_Cu]
                    if any(items[q][0] != net and items[q][1].distance(seg) < .2 for q in tree.query(seg.buffer(.3))): continue
                    best = (x, y); break
                if best: break
            if best:
                add_via(b, net, *best, nc); add_track(b, net, (px, py), best, pcb.F_Cu, max(.3 if net == 'PWR_GND' else nc['width'], nc['width']))
                log.setdefault('pad escape vias', []).append([ref, num]); cu = copper(b)
            else: log.setdefault('pads not escaped', []).append([ref, num])
    fill(b)
    # 1. cut-off pour pieces
    for net in ('PWR_GND', 'PCH_DRAIN'):
        n, left = stitch(c, b, net, rules)
        log[f'{net} stitching vias'] = n
        if left: log[f'{net} pieces left'] = left
        fill(b)
    pcb.SaveBoard(str(c.pcb), b)
    print(json.dumps(log, indent=1))


if __name__ == '__main__':
    main()
