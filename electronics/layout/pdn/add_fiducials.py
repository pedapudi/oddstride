#!/usr/bin/env python3
"""Add three top-side optical fiducials to a board (pdn or logic); rerunnable.

Mark = pdn2's: board graphics (not footprints, so parts.csv stays complete),
filled 1.0 mm copper dot on F.Cu, 2.0 mm mask opening on F.Mask, and a rule
area "Fiducial n clearance" on F.Cu (no tracks, vias or pours) of radius 1.25 mm.
All SMT parts of both boards are on the top side, so three marks on F.Cu suffice.

Placement: the free point nearest each of three target points that lie near three
different corners at different insets (asymmetric, so a rotated panel is detected).
A point is free when it is EDGE from the outline and CLEAR from every F.Cu track,
via, pad, hole, footprint box, rule area and board drawing. Pours are not obstacles:
the rule area clips them, and the saved fills are cut by the same 1.25 mm circle so
no refill is needed (the other fills stay as they are).

usage: add_fiducials.py pdn|logic [--dry]
"""
import re, sys, uuid, math
from pathlib import Path
import pcbnew as pcb
from shapely.geometry import Point, LineString, Polygon, box
from shapely.ops import unary_union, nearest_points

E = Path(__file__).resolve().parents[2]
EDGE = 4.0        # mm, mark centre to outline (pdn2 uses 5.0, breakout6 4.0)
CLEAR = 1.25 + 0.6  # rule-area radius plus copper/hole clearance margin
R_CU, R_MASK, R_KEEP = 0.5, 1.0, 1.25
# target (x_frac of width from W, inset mm, y inset mm): corner, then offsets chosen to differ
TARGETS = {
    'pdn':   [(0, 0, 9.0, 5.0), (1, 0, 14.0, 5.0), (1, 1, 5.0, 8.0)],   # NW, NE, SE
    'logic': [(0, 0, 8.0, 5.0), (1, 0, 5.0, 12.0), (0, 1, 15.0, 5.0)],  # NW, NE, SW
}
mm = pcb.ToMM


def sh(poly_set):
    out = []
    for i in range(poly_set.OutlineCount()):
        o = poly_set.Outline(i)
        ring = [(mm(o.CPoint(k).x), mm(o.CPoint(k).y)) for k in range(o.PointCount())]
        holes = []
        for h in range(poly_set.HoleCount(i)):
            ho = poly_set.Hole(i, h)
            holes.append([(mm(ho.CPoint(k).x), mm(ho.CPoint(k).y)) for k in range(ho.PointCount())])
        out.append(Polygon(ring, holes).buffer(0))
    return unary_union(out)


def bbox(r):
    return box(mm(r.GetLeft()), mm(r.GetTop()), mm(r.GetRight()), mm(r.GetBottom()))


def occupied(b):
    g = []
    for f in b.GetFootprints():
        g.append(bbox(f.GetBoundingBox(True)))        # pads, courtyard-free bbox incl. text
        for p in f.Pads():
            if p.GetAttribute() in (pcb.PAD_ATTRIB_NPTH, pcb.PAD_ATTRIB_PTH):
                g.append(Point(mm(p.GetPosition().x), mm(p.GetPosition().y)).buffer(max(mm(p.GetDrillSize().x), mm(p.GetSize().x)) / 2))
    for t in b.GetTracks():
        if t.Type() == pcb.PCB_VIA_T:
            g.append(Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2))
        elif t.IsOnLayer(pcb.F_Cu):
            g.append(LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2))
    for z in b.Zones():
        if z.IsOnLayer(pcb.F_Cu):
            if z.GetIsRuleArea():
                g.append(bbox(z.GetBoundingBox()))
    for d in b.GetDrawings():
        if d.GetLayer() != pcb.Edge_Cuts:
            g.append(bbox(d.GetBoundingBox()))
    return unary_union(g)


def find(b, occ, W, H, targets):
    free_area = box(EDGE, EDGE, W - EDGE, H - EDGE).difference(occ.buffer(CLEAR))
    marks = []
    for ex, ey, dx, dy in targets:
        tx, ty = (W - dx if ex else dx), (H - dy if ey else dy)
        pts = free_area.geoms if hasattr(free_area, 'geoms') else [free_area]
        best = None
        for poly in pts:

            q = nearest_points(poly, Point(tx, ty))[0]
            d = q.distance(Point(tx, ty))
            if best is None or d < best[0]:
                best = (d, q)
        x, y = round(best[1].x / 0.05) * 0.05, round(best[1].y / 0.05) * 0.05
        # snapping may step into the margin by < 0.05 mm; verify
        assert not occ.buffer(CLEAR - 0.06).contains(Point(x, y)), (x, y)
        marks.append((round(x, 2), round(y, 2)))
    return marks


def disc(x, y, r, n=32):
    return [(x + r * math.cos(2 * math.pi * k / n), y + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def add_mark(b, x, y, n):
    v = lambda px, py: pcb.VECTOR2I(pcb.FromMM(px), pcb.FromMM(py))
    for layer, r in ((pcb.F_Cu, R_CU), (pcb.F_Mask, R_MASK)):
        c = pcb.PCB_SHAPE(b)
        c.SetShape(pcb.SHAPE_T_CIRCLE)
        c.SetStart(v(x, y)); c.SetEnd(v(x + r, y))
        c.SetWidth(0); c.SetFilled(True); c.SetLayer(layer)
        b.Add(c)
    ring = disc(x, y, R_KEEP)
    k = pcb.ZONE(b)
    k.SetLayer(pcb.F_Cu); k.SetIsRuleArea(True); k.SetZoneName(f'Fiducial {n} clearance')
    k.SetDoNotAllowCopperPour(True); k.SetDoNotAllowVias(True); k.SetDoNotAllowTracks(True)
    k.SetDoNotAllowPads(False); k.SetDoNotAllowFootprints(False)
    o = k.Outline(); o.NewOutline()
    for px, py in ring: o.Append(pcb.FromMM(px), pcb.FromMM(py))
    b.Add(k)


def refill(b, marks):
    """Refill only the F.Cu pours whose outline reaches a mark; other fills stay as saved."""
    hit = [z for z in b.Zones() if z.IsOnLayer(pcb.F_Cu) and not z.GetIsRuleArea()
           and any(sh(z.GetFilledPolysList(pcb.F_Cu)).distance(Point(x, y)) < R_KEEP for x, y in marks)]
    pcb.ZONE_FILLER(b).Fill(hit)
    return [z.GetZoneName() or z.GetNetname() for z in hit]


def main():
    name = sys.argv[1]
    path = E / 'tools/out' / name / f'{name}.kicad_pcb'
    text = path.read_text()
    if 'Fiducial 1 clearance' in text:
        print(name, 'already has fiducials; nothing to do'); return
    b = pcb.LoadBoard(str(path))
    edge = [d for d in b.GetDrawings() if d.GetLayer() == pcb.Edge_Cuts]
    xs = [mm(v) for d in edge for v in (d.GetStart().x, d.GetEnd().x)]
    ys = [mm(v) for d in edge for v in (d.GetStart().y, d.GetEnd().y)]
    assert min(xs) == 0 and min(ys) == 0, 'outline must start at the origin'
    W, H = max(xs), max(ys)
    marks = find(b, occupied(b), W, H, TARGETS[name])
    print(name, f'{W:g} x {H:g} mm', marks)
    if '--dry' in sys.argv: return
    for n, (x, y) in enumerate(marks, 1): add_mark(b, x, y, n)
    print('refilled', refill(b, marks))
    if not pcb.SaveBoard(str(path), b): raise OSError(f'cannot save {path}')


main()
