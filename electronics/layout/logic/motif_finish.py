"""Clean-up of the routed motif board (after motif_route.py merge).

  python motif_finish.py drops <board> 'x,y;x,y'   move the named plane drops (DRC unconnected) off plane islands
  python motif_finish.py necks <board>    widen router neck-downs to the class track width
  python motif_finish.py unstub <board> <reference board>   remove track ends and vias left dangling, except
                                           those already dangling on the reference board

Plane islands: signal tracks on In3 can enclose a pocket of the 3.3 V plane, so a drop via landing in that
pocket feeds nothing. The drop's via moves to the nearest free point within reach that lies in the plane's
main fill, and its top pour is redrawn as the hull of pin and via ring.
Neck-downs: Freerouting narrows a track near a pin it cannot otherwise reach; the class table sets a minimum
width per net (logic/netclasses.csv), so each narrower segment takes that width back. DRC then judges clearance.
"""
import sys, math
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]/'tools')]
from common import Contract, pcb
from shapely.geometry import Point, Polygon, MultiPoint, LineString
from shapely.ops import unary_union
from motif_power import obstacles, outline, VIA_D, DRILL, CLR, LAYERS
from motif_fanout import REACH

mm = pcb.ToMM
PLANE_LAYER = {'+3V3_CLEAN': pcb.In3_Cu, '+5V_SYS': pcb.B_Cu}

def poly(o):
    return Polygon([(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())])

def main_fill(b, net, layer):
    parts = []
    for z in b.Zones():
        if z.GetNetname() == net and not z.GetIsRuleArea() and z.IsOnLayer(layer):
            fp = z.GetFilledPolysList(layer)
            parts += [poly(fp.Outline(i)) for i in range(fp.OutlineCount())]
    return max(parts, key=lambda p: p.area)

def drops(path, where, avoid_land=''):
    # avoid_land: index into motif_power.LANDINGS; the drop's via moves off that pour. Not used in the final
    # sequence: moving D_XIAO_SUP_VBUS's 5 V drop left it unjoined, and the band's narrow point was its corner.
    # where: 'x,y;x,y' corner points of the drop pours DRC reports as unconnected (their only plane link is an island)
    pts = [Point(float(a), float(c)) for a, c in (q.split(',') for q in where.split(';'))]
    b = pcb.LoadBoard(path)
    vias = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T]
    moved = 0
    for z in list(b.Zones()):
        n = z.GetNetname()
        if not z.GetZoneName().endswith('motif drop') or n not in PLANE_LAYER: continue
        main = main_fill(b, n, PLANE_LAYER[n])
        Z = poly(z.Outline().Outline(0))
        if not any(Z.buffer(.05).contains(q) for q in pts): continue
        v = next(t for t in vias if t.GetNetname() == n and Z.contains(Point(mm(t.GetPosition().x), mm(t.GetPosition().y))))
        vp = Point(mm(v.GetPosition().x), mm(v.GetPosition().y))
        if avoid_land:
            from motif_power import LANDINGS
            avoid = LANDINGS[int(avoid_land)][3].buffer(.5)
            if not avoid.intersects(vp.buffer(VIA_D/2)): print('drop via clear of the land', vp); continue
            main = main.difference(avoid)
        elif main.buffer(-VIA_D/2).contains(vp): print('drop via already on the main fill', n, vp); continue
        pad = next(p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == n and p.IsOnLayer(pcb.F_Cu)
                   and Z.contains(Point(mm(p.GetPosition().x), mm(p.GetPosition().y))))
        s = pcb.SHAPE_POLY_SET(); pad.TransformShapeToPolygon(s, pcb.F_Cu, 0, 2000, pcb.ERROR_INSIDE)
        pp = unary_union([poly(s.Outline(i)) for i in range(s.OutlineCount())])
        c = (mm(pad.GetPosition().x), mm(pad.GetPosition().y))
        cu, holes, novia = obstacles(b, n)
        # the via being moved and its pour are not obstacles to themselves
        own = vp.buffer(VIA_D/2 + .01)
        cu = {l: g.difference(own) for l, g in cu.items()}
        holes = holes.difference(vp.buffer(DRILL/2 + .01))
        inner = main.buffer(-(VIA_D/2 + .05))
        best = None
        for i in range(-26, 27):
            for j in range(-26, 27):
                x, y = round(c[0] + i*.1, 2), round(c[1] + j*.1, 2)
                d = math.dist((x, y), c)
                if d > REACH or (best and d >= best[0]): continue
                q = Point(x, y); vv = q.buffer(VIA_D/2)
                if not inner.contains(q) or pp.buffer(.05).intersects(vv) or novia.intersects(vv): continue
                if any(not cu[l].is_empty and cu[l].distance(q) < VIA_D/2 + CLR for l in LAYERS): continue
                if not holes.is_empty and holes.distance(q) < DRILL/2 + .32: continue
                strap = MultiPoint(list(pp.exterior.coords) + list(vv.exterior.coords)).convex_hull
                if not cu[pcb.F_Cu].is_empty and cu[pcb.F_Cu].distance(strap) < CLR + .02: continue
                best = (d, x, y, strap)
        if not best:
            print('island drop with no other spot', n, round(vp.x, 2), round(vp.y, 2)); continue
        _, x, y, strap = best
        v.SetPosition(pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y)))
        outline(z, strap.simplify(.02)); moved += 1
        print('drop via moved', n, (round(vp.x, 2), round(vp.y, 2)), '->', (x, y))
        pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(path, b)
    print('moved', moved)

def necks(path):
    b = pcb.LoadBoard(path)
    c = Contract(HERE.parents[1]/'logic')
    k = 0
    for t in b.GetTracks():
        if t.Type() == pcb.PCB_VIA_T: continue
        w = c.classes.get(t.GetNetname(), {}).get('width')
        if w and mm(t.GetWidth()) < float(w) - 1e-4:
            t.SetWidth(pcb.FromMM(float(w))); k += 1
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(path, b)
    print('widened', k)

def dangling_keys(b):
    b.BuildConnectivity(); cn = b.GetConnectivity()
    key = lambda t: (t.GetNetname(), t.GetLayer(), t.GetStart().x, t.GetStart().y, t.GetEnd().x, t.GetEnd().y)
    return {key(t) for t in b.GetTracks() if cn.TestTrackEndpointDangling(t, False)}, key

def unstub(path, ref, keep=''):
    # keep: comma list of nets left alone (KiCad's end test calls some zone-fed track ends dangling; removing
    # those chains opened SUP_I2C_SDA and XIAO_SUP_3V3_LOCAL)
    keep = set(keep.split(','))
    base, key = dangling_keys(pcb.LoadBoard(ref))
    b = pcb.LoadBoard(path); total = 0
    while True:
        now, _ = dangling_keys(b)
        dead = [t for t in b.GetTracks() if key(t) in now - base and t.GetNetname() not in keep]
        if not dead: break
        for t in dead: b.RemoveNative(t)
        total += len(dead)
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(path, b)
    print('dangling items removed', total)

def zone_copper(b, net, layer):
    """Filled copper of other nets' pours on one layer."""
    out = []
    for z in b.Zones():
        if z.GetIsRuleArea() or z.GetNetname() == net or not z.IsOnLayer(layer): continue
        fp = z.GetFilledPolysList(layer)
        out += [poly(fp.Outline(i)) for i in range(fp.OutlineCount())]
    return unary_union(out)

def stitch(path, where):
    """Join a plane drop that sits on a plane island to the plane's main fill: a new via on the main fill and a
    short strap pour (no width rule applies to pours) from the island via to it, on In2 or the top layer,
    clear of every other net's copper including their pours."""
    pts = [Point(float(a), float(c)) for a, c in (q.split(',') for q in where.split(';'))]
    b = pcb.LoadBoard(path); done = 0; prio = 480
    for z in list(b.Zones()):
        n = z.GetNetname()
        if not z.GetZoneName().endswith('motif drop') or n not in PLANE_LAYER: continue
        Z = poly(z.Outline().Outline(0))
        if not any(Z.buffer(.05).contains(q) for q in pts): continue
        vias = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T]
        v = next(t for t in vias if t.GetNetname() == n and Z.contains(Point(mm(t.GetPosition().x), mm(t.GetPosition().y))))
        vp = Point(mm(v.GetPosition().x), mm(v.GetPosition().y))
        main = main_fill(b, n, PLANE_LAYER[n]); inner = main.buffer(-(VIA_D/2 + .05))
        cu, holes, novia = obstacles(b, n)
        best = None
        mains = [Point(mm(t.GetPosition().x), mm(t.GetPosition().y)) for t in vias if t.GetNetname() == n]
        mains = [q for q in mains if inner.contains(q) and 0 < q.distance(vp) <= 4.0]
        for L, pours in ((pcb.In2_Cu, True), (pcb.F_Cu, True), (pcb.In2_Cu, False), (pcb.F_Cu, False)):
            # first clear of other nets' pours too; failing that, let those pours yield (DRC then checks for a split)
            other = unary_union([cu[L], zone_copper(b, n, L)]) if pours else cu[L]
            for q in sorted(mains, key=vp.distance):
                strap = LineString([(vp.x, vp.y), (q.x, q.y)]).buffer(.3)
                if other.distance(strap) >= .22:
                    best = (vp.distance(q), q.x, q.y, L, strap, 'existing'); break
            if best: break
            for i in range(-40, 41):
                for j in range(-40, 41):
                    x, y = round(vp.x + i*.1, 2), round(vp.y + j*.1, 2)
                    d = math.dist((x, y), (vp.x, vp.y))
                    if d < VIA_D or d > 4.0 or (best and d >= best[0]): continue
                    q = Point(x, y); vv = q.buffer(VIA_D/2)
                    if not inner.contains(q) or novia.intersects(vv): continue
                    if any(not cu[l].is_empty and cu[l].distance(q) < VIA_D/2 + CLR for l in LAYERS): continue
                    if not holes.is_empty and holes.distance(q) < DRILL/2 + .32: continue
                    strap = LineString([(vp.x, vp.y), (x, y)]).buffer(.3)
                    if other.distance(strap) < .2 + .02: continue
                    best = (d, x, y, L, strap, 'new')
            if best: break
        if not best:
            print('no stitch for', n, round(vp.x, 2), round(vp.y, 2)); continue
        d, x, y, L, strap, kind = best
        if kind == 'new':
          nv = pcb.PCB_VIA(b); nv.SetPosition(pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y)))
          nv.SetWidth(pcb.FromMM(VIA_D)); nv.SetDrill(pcb.FromMM(DRILL)); nv.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
          nv.SetNet(b.FindNet(n)); nv.SetLocked(True); b.Add(nv)
        sz = pcb.ZONE(b); sz.SetLayer(L); sz.SetNet(b.FindNet(n)); sz.SetAssignedPriority(prio); prio += 1
        sz.SetZoneName(f'{n} motif stitch'); sz.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
        sz.SetMinThickness(pcb.FromMM(.16)); sz.SetLocalClearance(pcb.FromMM(.2)); sz.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
        outline(sz, strap.simplify(.02)); b.Add(sz); done += 1
        print('stitched', n, (round(vp.x, 2), round(vp.y, 2)), '->', kind, (x, y), 'on', b.GetLayerName(L), f'{d:.2f} mm')
    pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(path, b); print('stitches', done)

def signal(path, nets, keep=''):
    """Route the named open signal nets with the board's A* finisher (tools/route.py), on the top layer and
    In2 first, then B.Cu, never In3 (the 3.3 V plane, where a run cuts a pocket). Other nets' small pours
    are obstacles, so a run cannot split them."""
    import json, subprocess, time, route
    from common import LAYERS as RL
    c = Contract(HERE.parents[1]/'logic'); c.config['max_expansions'] = 80_000_000
    b = pcb.LoadBoard(path); eng = route.Engine(c, b)
    for z in b.Zones():
        # the motif's own lands, drops and stitches are kept whole; the board's other pours reflow around a new
        # run, and DRC afterwards shows whether one was split
        # keep: nets whose every pour is an obstacle too, where a run through them would split them (D103 pass:
        # LOGIC_5V_PGOOD between the bank-1 input pours)
        if z.GetIsRuleArea(): continue
        if not (z.GetZoneName().startswith(tuple(f'{n} motif' for n in ('+3V3_CLEAN', '+5V_SYS', 'LOGIC_GND', '+5V_AUX', 'LIPO_UPS_VBAT_BUS', '+12V_LOGIC')))
                or z.GetNetname() in keep.split(',')): continue
        for li, l in enumerate(RL):
            if z.IsOnLayer(l):
                fp = z.GetFilledPolysList(l)
                for i in range(fp.OutlineCount()): eng.poly(poly(fp.Outline(i)), z.GetNetCode(), li, .2)
    added = []
    for spec in nets.split(','):   # net:REF.pad:REF.pad, the two items DRC names as unconnected
        name, ea, eo = spec.split(':')
        pad = lambda e: next(q for q in b.FindFootprintByReference(e.split('.')[0]).Pads() if q.GetNumber() == e.split('.')[1])
        def ends(e, mask):
            # REF.pad, or @x/y: an existing through via of the net (its centre cell on every allowed layer)
            if e.startswith('@'):
                x, y = (float(v) for v in e[1:].split('/'))
                return {(round(x/route.GRID), round(y/route.GRID), li) for li in range(len(RL)) if mask & (1 << li)}
            return eng.seeds(pad(e), mask)
        nc = c.classes[name]; code = b.FindNet(name).GetNetCode()
        for mask in (1 | 4, 1 | 4 | 32, 1 | 4 | 8 | 32):
            path_, why = eng.search(code, nc, ends(ea, mask), ends(eo, mask), mask, deadline=time.monotonic() + float(__import__('os').environ.get('ROUTE_DEADLINE', 120)))   # seconds per try; raise it on a loaded machine
            if path_: route.lay(b, eng, name, nc, path_, added); print('routed', name, 'layers mask', mask, len(path_), 'cells'); break
        else: print('no path', name, why)
    eng.close(); pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(path, b); print('items added', len(added))

def dropvia(path, net, x, y):
    """Remove one via (a ground via 0.47 mm from the supervisor module's ground pin 13, under the 0.5 mm hole-to-hole
    spacing; the pin itself already reaches every ground plane)."""
    b = pcb.LoadBoard(path); x, y = float(x), float(y)
    v = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == net
         and math.dist((mm(t.GetPosition().x), mm(t.GetPosition().y)), (x, y)) < .05]
    assert len(v) == 1, v
    b.RemoveNative(v[0]); pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(path, b); print('via removed', net, x, y)

def reland(path, index):
    """Redraw one motif_power.py landing pour from its current outline in LANDINGS."""
    from motif_power import LANDINGS
    net, layer, prio, P, _, _ = LANDINGS[int(index)]
    b = pcb.LoadBoard(path)
    z, = [z for z in b.Zones() if z.GetNetname() == net and z.GetZoneName().endswith('motif landing') and z.IsOnLayer(layer) and z.GetAssignedPriority() == prio]
    o = z.Outline(); o.RemoveAllContours(); outline(z, P.simplify(.01))
    pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(path, b); print('landing redrawn', net, b.GetLayerName(layer), round(P.area, 1), 'mm2')

def vias(path, net, x0, y0, x1, y1, count, nx, ny):
    """Add plane vias of one net inside a box, nearest a point first (motif_power.add_vias rules: free of other
    copper on every layer, 0.8 mm pitch, off pads). Used where power_check.py finds vias over 0.5 A each."""
    from motif_power import add_vias
    b = pcb.LoadBoard(path)
    have = [(mm(t.GetPosition().x), mm(t.GetPosition().y)) for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T]
    from shapely.geometry import box as B_
    placed = add_vias(b, net, B_(float(x0), float(y0), float(x1), float(y1)), int(count), (float(nx), float(ny)), have)
    pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(path, b); print('vias added', net, placed)

if __name__ == '__main__':
    {'vias': vias, 'reland': reland, 'dropvia': dropvia, 'stitch': stitch, 'signal': signal, 'drops': drops, 'necks': necks, 'unstub': unstub}[sys.argv[1]](*sys.argv[2:])
