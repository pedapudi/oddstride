"""Power landings for the parts the module-cell motif moved (run after motif_prep.py, before routing).

  python motif_power.py <board.kicad_pcb>      (edits in place)

Each landing is a top pour on the part's pins plus a via field into the plane that carries the net.
Via counts follow the board rule ceil(1.25 x amperes / 0.5 A) for 0.30 mm drills (NOTES.md):
  3.3 V regulator tab, 1.7 A fault model        -> 5 vias to the In3 3.3 V plane (6 placed)
  3.3 V regulator input, same current on 5 V     -> 5 vias to the 5 V planes
  RGB fuse input, 3 A trip current                -> 8 vias to the 5 V planes
  supervisor battery contact, 1.98 A cut-out      -> 5 vias to an In3 battery pour that joins the existing In3 feed
Ground pins get the same count as their supply partner.
"""
import sys, math
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]/'tools')]
from common import pcb
from shapely.geometry import Polygon, Point, LineString, box
from shapely.ops import unary_union

mm = pcb.ToMM
LAYERS = (pcb.F_Cu, pcb.In1_Cu, pcb.In2_Cu, pcb.In3_Cu, pcb.In4_Cu, pcb.B_Cu)
VIA_D, DRILL, CLR, PITCH = .6, .3, .17, .8

def vias_needed(amps): return math.ceil(1.25*amps/.5)

# net, layer, priority, outline (mm), vias, the pin the vias gather around
LANDINGS = [
    # tab and west pin 2 joined under the body, so the output capacitor sits on the same land
    ('+3V3_CLEAN', pcb.F_Cu, 300, unary_union([box(57.9, 94.0, 62.3, 101.4), box(50.9, 96.35, 58.0, 98.05)]), vias_needed(1.7) + 1, (59.65, 97.2)),
    # regulator input: 0.2 A, fed on top from the bank-1 output capacitor C_BUCK5_B1_OUT7 (the B.Cu pour here is ground)
    ('+5V_SYS',    pcb.F_Cu, 302, unary_union([box(50.9, 98.65, 54.6, 104.6), box(46.6, 103.0, 54.6, 104.6)]), 0, None),
    ('LOGIC_GND',  pcb.F_Cu, 303, unary_union([box(48.6, 93.6, 54.6, 95.75), box(48.6, 93.6, 50.2, 102.3)]), vias_needed(1.7), (51.0, 94.9)),
    ('+5V_SYS',    pcb.F_Cu, 304, box(50.45, 9.4, 54.4, 15.2), vias_needed(3.0), (51.14, 12.5)),
    # the light's 12 V resistor lands on the existing 12 V via at (43.52, 10.62)
    ('+12V_LOGIC', pcb.F_Cu, 308, box(42.95, 7.8, 44.1, 11.2), 0, None),
    ('+5V_AUX',    pcb.F_Cu, 305, Polygon([(45.4, 10.5), (48.3, 10.5), (48.3, 15.5), (48.75, 16.2), (48.75, 18.6), (45.4, 18.6)]), 0, None),
    # reaches y 58.1 for two more vias: power_check.py found 0.45 A in the busiest of the first five at 1.98 A
    ('LIPO_UPS_VBAT_BUS', pcb.F_Cu, 306, box(52.9, 53.15, 56.3, 58.1), vias_needed(1.98), (54.27, 55.98)),
    # In3 band from the existing battery pour (it reaches x 48 at y 61) to the landing, clear of D_XIAO_SUP_VBUS's 5 V drop via: 2.6 mm wide, as power_check.py found the
    # first 1.6 mm band 21.9 C over its IPC-2221 rise at the 1.98 A cut-out current
    ('LIPO_UPS_VBAT_BUS', pcb.In3_Cu, 307, unary_union([LineString([(47.3, 60.9), (48.4, 60.5), (52.75, 56.7), (54.4, 55.2)]).buffer(1.3, join_style=2),
                                                        box(52.6, 53.15, 56.3, 57.4)]), 0, None),
]

def outline(z, P):
    o = z.Outline(); o.NewOutline()
    for x, y in list(P.exterior.coords)[:-1]: o.Append(pcb.FromMM(x), pcb.FromMM(y))

def obstacles(b, net):
    """Other-net copper per layer, holes, and no-via areas."""
    cu = {l: [] for l in LAYERS}; holes = []; novia = []; own = []
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetDrillSize().x > 0:
                holes.append(Point(mm(p.GetPosition().x), mm(p.GetPosition().y)).buffer(mm(p.GetDrillSize().x)/2))
            if p.GetNetname() == net:   # no via in a pad: keep the barrel off its own pins too
                if p.GetDrillSize().x == 0:
                    s = pcb.SHAPE_POLY_SET(); p.TransformShapeToPolygon(s, pcb.F_Cu, 0, 2000, pcb.ERROR_INSIDE)
                    for i in range(s.OutlineCount()):
                        o = s.Outline(i); own.append(Polygon([(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())]))
                continue
            for l in LAYERS:
                if p.IsOnLayer(l):
                    s = pcb.SHAPE_POLY_SET(); p.TransformShapeToPolygon(s, l, 0, 2000, pcb.ERROR_INSIDE)
                    for i in range(s.OutlineCount()):
                        o = s.Outline(i); cu[l].append(Polygon([(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())]))
    for t in b.GetTracks():
        if t.Type() == pcb.PCB_VIA_T:
            sh = Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu))/2)
            holes.append(Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetDrillValue())/2))
            if t.GetNetname() != net:
                for l in LAYERS: cu[l].append(sh)
        elif t.GetNetname() != net:
            cu[t.GetLayer()].append(LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth())/2))
    for z in b.Zones():
        if z.GetIsRuleArea() and z.GetDoNotAllowVias():
            o = z.Outline()
            for i in range(o.OutlineCount()):
                c = o.Outline(i); novia.append(Polygon([(mm(c.CPoint(j).x), mm(c.CPoint(j).y)) for j in range(c.PointCount())]))
    from route_cuts import shield_for
    novia.append(shield_for(b))
    novia.append(unary_union(own).buffer(.05))
    return {l: unary_union(v) for l, v in cu.items()}, unary_union(holes), unary_union(novia)

def add_vias(b, net, region, count, near, placed_all):
    cu, holes, novia = obstacles(b, net)
    area = region.buffer(-(VIA_D/2 + .05))
    x0, y0, x1, y1 = area.bounds
    pts = [(round(x0 + i*.2, 2), round(y0 + j*.2, 2)) for i in range(int((x1-x0)/.2)+1) for j in range(int((y1-y0)/.2)+1)]
    placed = []
    for x, y in sorted(pts, key=lambda q: math.dist(q, near)):
        if len(placed) == count: break
        c = Point(x, y)
        if not area.covers(c) or novia.intersects(c.buffer(VIA_D/2)): continue
        if any(cu[l].distance(c) < VIA_D/2 + CLR for l in LAYERS if not cu[l].is_empty): continue
        if not holes.is_empty and holes.distance(c) < DRILL/2 + .32: continue
        if any(math.dist((x, y), q) < PITCH for q in placed + placed_all): continue
        v = pcb.PCB_VIA(b); v.SetPosition(pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y)))
        v.SetWidth(pcb.FromMM(VIA_D)); v.SetDrill(pcb.FromMM(DRILL)); v.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
        v.SetNet(b.FindNet(net)); v.SetLocked(True); b.Add(v)
        placed.append((x, y))
    return placed

def main(path):
    b = pcb.LoadBoard(path)
    placed_all = []
    for net, layer, prio, P, count, near in LANDINGS:
        z = pcb.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet(net)); z.SetAssignedPriority(prio)
        z.SetZoneName(f'{net} motif landing'); z.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
        z.SetMinThickness(pcb.FromMM(.16)); z.SetLocalClearance(pcb.FromMM(.2)); z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS)
        outline(z, P); b.Add(z)
        if count:
            got = add_vias(b, net, P, count, near, placed_all); placed_all += got
            print(f'{net:18s} {b.GetLayerName(layer)} vias {len(got)}/{count}', got)
    pcb.ZONE_FILLER(b).Fill(b.Zones())
    pcb.SaveBoard(path, b)

if __name__ == '__main__':
    main(sys.argv[1])
