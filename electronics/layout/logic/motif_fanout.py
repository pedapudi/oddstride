"""Plane drops for the moved parts' supply and ground pins (run after motif_power.py, before routing).

  python motif_fanout.py <board.kicad_pcb> [REF,REF..]     (edits in place)

With refs, only those parts' pins are dropped (D103: the parts the XT30 plugs displaced).

Each surface supply or ground pin of a moved part that no landing pour already covers gets one via into
the plane of its net (ground: In1/In4; 3.3 V: In3; 5 V: B.Cu and the In2 pour), joined to the pin by a
small top pour (the hull of pin and via ring), the board's existing "pad connection" construction. The
via sits at the nearest free point outside the pin, so no via lands in a pad. Through-hole pins already
meet the planes. The router then handles only the signal nets.
"""
import sys, math
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]/'tools')]
from common import pcb
from shapely.geometry import Point, Polygon, MultiPoint
from shapely.ops import unary_union
import place_motif
from motif_power import obstacles, outline, VIA_D, DRILL, CLR, LAYERS

mm = pcb.ToMM
PLANE = {'LOGIC_GND', '+3V3_CLEAN', '+5V_SYS'}
EXTRA = {'TP_5V_SYS'}   # unmoved test point whose 5 V feed crossed a moved pad and was lifted by motif_prep.py
REACH = 2.6   # mm from the pin centre; beyond this the pin is reported for the router

def pad_poly(p):
    s = pcb.SHAPE_POLY_SET(); p.TransformShapeToPolygon(s, pcb.F_Cu, 0, 2000, pcb.ERROR_INSIDE)
    return unary_union([Polygon([(mm(s.Outline(i).CPoint(j).x), mm(s.Outline(i).CPoint(j).y))
                                 for j in range(s.Outline(i).PointCount())]) for i in range(s.OutlineCount())])

def main(path, refs=None):
    b = pcb.LoadBoard(path)
    moved = set(refs.split(',')) if refs else set(place_motif.plan()) | EXTRA
    landed = {}
    for z in b.Zones():
        if z.GetZoneName().endswith(('motif landing', 'motif drop')) and z.IsOnLayer(pcb.F_Cu):
            o = z.Outline().Outline(0)
            landed.setdefault(z.GetNetname(), []).append(Polygon([(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())]))
    todo = []
    for f in b.GetFootprints():
        if f.GetReference() not in moved: continue
        for p in f.Pads():
            n = p.GetNetname()
            if n not in PLANE or p.GetDrillSize().x > 0 or not p.IsOnLayer(pcb.F_Cu): continue
            pp = pad_poly(p)
            if any(L.intersects(pp) for L in landed.get(n, [])): continue
            todo.append((f.GetReference(), p.GetNumber(), n, pp, (mm(p.GetPosition().x), mm(p.GetPosition().y))))
    cache = {}; prio = 320 if not refs else 1 + max(z.GetAssignedPriority() for z in b.Zones()); done = missed = 0
    for ref, num, n, pp, c in todo:
        if n not in cache: cache[n] = obstacles(b, n)
        cu, holes, novia = cache[n]
        best = None
        for i in range(-26, 27):
            for j in range(-26, 27):
                x, y = round(c[0] + i*.1, 2), round(c[1] + j*.1, 2)
                d = math.dist((x, y), c)
                if d > REACH or (best and d >= best[0]): continue
                v = Point(x, y).buffer(VIA_D/2)
                if pp.buffer(.05).intersects(v) or novia.intersects(v): continue
                if any(not cu[l].is_empty and cu[l].distance(Point(x, y)) < VIA_D/2 + CLR for l in LAYERS): continue
                if not holes.is_empty and holes.distance(Point(x, y)) < DRILL/2 + .32: continue
                strap = MultiPoint(list(pp.exterior.coords) + list(v.exterior.coords)).convex_hull
                if not cu[pcb.F_Cu].is_empty and cu[pcb.F_Cu].distance(strap) < CLR + .02: continue
                best = (d, x, y, strap)
        if not best:
            print('no drop for', ref, num, n); missed += 1; continue
        _, x, y, strap = best
        via = pcb.PCB_VIA(b); via.SetPosition(pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y)))
        via.SetWidth(pcb.FromMM(VIA_D)); via.SetDrill(pcb.FromMM(DRILL)); via.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
        via.SetNet(b.FindNet(n)); via.SetLocked(True); b.Add(via)
        z = pcb.ZONE(b); z.SetLayer(pcb.F_Cu); z.SetNet(b.FindNet(n)); z.SetAssignedPriority(prio); prio += 1
        z.SetZoneName(f'{n} motif drop'); z.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
        z.SetMinThickness(pcb.FromMM(.16)); z.SetLocalClearance(pcb.FromMM(.2)); z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
        outline(z, strap.simplify(.02)); b.Add(z)
        # the new via and pour are obstacles for the next pins of other nets
        for k2, (cu2, h2, nv2) in list(cache.items()):
            if k2 != n:
                cu2 = {l: unary_union([g, Point(x, y).buffer(VIA_D/2)]) for l, g in cu2.items()}
                cu2[pcb.F_Cu] = unary_union([cu2[pcb.F_Cu], strap])
            cache[k2] = (cu2, unary_union([h2, Point(x, y).buffer(DRILL/2)]), nv2)
        done += 1
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(path, b)
    print('drops', done, 'missed', missed)

if __name__ == '__main__':
    main(*sys.argv[1:3])
