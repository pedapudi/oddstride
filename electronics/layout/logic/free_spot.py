"""Nearest free place for one footprint on a loaded board.

A place is free when the part's courtyard, grown by a small gap, touches no other courtyard, no rule area that
keeps footprints out, no hole, no board-edge margin and no board text on the top silk, and its pads, grown by the
0.2 mm copper clearance, touch no via or top-layer track of another net (KiCad would otherwise hand that copper the
pad's net when it propagates connectivity); candidates are tried
outward from a target point on a 0.1 mm grid, at each allowed rotation. Used for the few parts that the XT30
plugs and the cell labels displace, so each lands beside its own nets instead of in a fixed table.
"""
import math
from common import pcb
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely import affinity

mm = pcb.ToMM

def poly_set(s):
    out = []
    for i in range(s.OutlineCount()):
        o = s.Outline(i); out.append(Polygon([(mm(o.CPoint(j).x), mm(o.CPoint(j).y)) for j in range(o.PointCount())]))
    return unary_union(out)

def courtyard(f):
    c = f.GetCourtyard(pcb.F_CrtYd)
    if c.OutlineCount(): return poly_set(c)
    bb = f.GetBoundingBox(False); return box(mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))

def blocked(b, skip, texts=True):
    g = [courtyard(f) for f in b.GetFootprints() if f.GetReference() not in skip]
    for z in b.Zones():
        # a keep-out only bars top-side parts when it is on the top layer (the bottom sink land is B.Cu only)
        if z.GetIsRuleArea() and z.GetDoNotAllowFootprints() and z.IsOnLayer(pcb.F_Cu): g.append(poly_set(z.Outline()))
    if texts:   # board labels and the other parts' visible marks (a plug's + and -), which a part would hide
        marks = [d for d in b.GetDrawings() if isinstance(d, pcb.PCB_TEXT) and d.GetLayer() == pcb.F_SilkS]
        marks += [t for f in b.GetFootprints() if f.GetReference() not in skip for t in f.GraphicalItems()
                  if isinstance(t, pcb.PCB_TEXT) and t.GetLayer() == pcb.F_SilkS and t.IsVisible()]
        for d in marks:
            bb = d.GetBoundingBox(); g.append(box(mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())))
    return unary_union(g)

def copper(b):
    """(net, shape) of every via and top-layer track."""
    from shapely.geometry import Point, LineString
    g = []
    for t in b.GetTracks():
        if t.Type() == pcb.PCB_VIA_T:
            p = t.GetPosition(); g.append((t.GetNetname(), Point(mm(p.x), mm(p.y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)))
        elif t.GetLayer() == pcb.F_Cu:
            a, e = t.GetStart(), t.GetEnd(); g.append((t.GetNetname(), LineString([(mm(a.x), mm(a.y)), (mm(e.x), mm(e.y))]).buffer(mm(t.GetWidth()) / 2)))
    return g

def find(b, ref, near, reach=15.0, rots=(0, 90, 180, 270), gap=.15, edge=.5, size=(110, 112), skip=(), clear=.2, keep=None):
    # keep(x, y): a placement rule the spot must meet as well (e.g. L50, wire taps within 4 mm of an edge)
    from common import pad_shape
    f = b.FindFootprintByReference(ref)
    p0 = f.GetPosition(); a0 = f.GetOrientationDegrees()
    home = lambda g: affinity.rotate(affinity.translate(g, -mm(p0.x), -mm(p0.y)), a0, origin=(0, 0))   # KiCad angles are clockwise in y-down: undo, then re-apply below
    base = home(courtyard(f))
    pads = [(p.GetNetname(), home(pad_shape(p, pcb.F_Cu)).buffer(clear)) for p in f.Pads() if p.IsOnLayer(pcb.F_Cu)]
    wall = blocked(b, {ref, *skip}); cus = copper(b)
    cu = {n: unary_union([g for m, g in cus if m != n]) for n in {n for n, _ in pads}}   # other nets' copper, per pad net
    inside = box(edge, edge, size[0] - edge, size[1] - edge)
    best = None
    n = int(reach / .1)
    pts = sorted(((i*.1, j*.1) for i in range(-n, n+1) for j in range(-n, n+1) if math.hypot(i, j)*.1 <= reach), key=lambda q: math.hypot(*q))
    for dx, dy in pts:
        x, y = round(near[0] + dx, 2), round(near[1] + dy, 2)
        if keep and not keep(x, y): continue
        for r in rots:
            c = affinity.translate(affinity.rotate(base, -r, origin=(0, 0)), x, y).buffer(gap)
            if inside.contains(c) and not wall.intersects(c) and \
               not any(cu[n].intersects(affinity.translate(affinity.rotate(g, -r, origin=(0, 0)), x, y)) for n, g in pads):
                best = (x, y, r); break
        if best: break
    return best

def move(b, ref, xyr):
    f = b.FindFootprintByReference(ref)
    f.SetPosition(pcb.VECTOR2I(pcb.FromMM(xyr[0]), pcb.FromMM(xyr[1]))); f.SetOrientationDegrees(xyr[2])
