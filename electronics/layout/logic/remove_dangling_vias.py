#!/usr/bin/env python3
"""Remove logic-board vias that join no two layers; rerunnable.

A through via earns its drill only by joining copper on two or more layers (a layer change,
or a stitch tying pours on different layers). For every via this script lists the copper
layers on which it touches its own net: a track, another via, a pad or a filled pour. A via
touching one layer or none is what KiCad reports as via_dangling. Vias tying pours on two or
more layers are never touched.

Two kinds turn up, and each is handled by what the via actually does on its one layer:
- Dead end: one item or none touches it (or the items already touch each other). The via
  goes, and so does every reached track left with a free end (KiCad's rule: the end point lies
  in no other copper), following T-joints along the removed tracks. A via this leaves on one
  layer is handled in the next pass, until no via joins fewer than two layers.
- Same-layer joint: two or more items touch it but not each other, so the via's land is the
  only copper joining them (router leftovers where a track end stops inside the land). The via
  is replaced by short tracks on that layer from its centre to the nearest point of each item,
  at the narrowest touching track width. That copper lies inside the old land plus the items
  themselves, so no clearance gets smaller and the connection stays.

The vias found must equal KiCad's via_dangling list when a DRC report is given.

usage: remove_dangling_vias.py [DRC.json] [--dry]
"""
import json, sys
from pathlib import Path
import pcbnew as pcb
from shapely.geometry import Point, LineString
from shapely.ops import nearest_points

E = Path(__file__).resolve().parents[2]
PCB = E / 'tools/out/logic/logic.kicad_pcb'
mm, nm = pcb.ToMM, pcb.FromMM
TOL = .001


def xy(p):
    return (mm(p.x), mm(p.y))


def key(t):
    return t.m_Uuid.AsString()


def seg(t):
    return LineString([xy(t.GetStart()), xy(t.GetEnd())])


def is_track(t):
    return isinstance(t, pcb.PCB_TRACK) and t.Type() == pcb.PCB_TRACE_T


def vec(p):
    return pcb.VECTOR2I(nm(p[0]), nm(p[1]))


class Copper:
    def __init__(self, b):
        self.b = b
        self.cu = list(b.GetEnabledLayers().CuStack())
        self.tracks = [t for t in b.GetTracks() if t.Type() != pcb.PCB_VIA_T]
        self.vias = [t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T]
        self.pads = [p for f in b.GetFootprints() for p in f.Pads()]
        self.zones = [z for z in b.Zones() if not z.GetIsRuleArea()]
        self.gone = set()

    def touches(self, net, layer, pt, r, skip=()):
        """Copper of `net` on `layer` within r of point pt, other than the items in skip."""
        P = Point(pt)
        for t in self.tracks:
            if key(t) in self.gone or key(t) in skip or t.GetNetname() != net or t.GetLayer() != layer:
                continue
            if seg(t).distance(P) <= r + mm(t.GetWidth()) / 2 - TOL:
                yield t
        for v in self.vias:
            if key(v) in self.gone or key(v) in skip or v.GetNetname() != net:
                continue
            if Point(xy(v.GetPosition())).distance(P) <= r + mm(v.GetWidth(layer)) / 2 - TOL:
                yield v
        for p in self.pads:
            if p.GetNetname() == net and p.IsOnLayer(layer) and p.FlashLayer(layer) and \
                    p.HitTest(vec(pt), nm(r)):
                yield p
        for z in self.zones:
            if z.GetNetname() == net and z.IsOnLayer(layer) and z.HitTestFilledArea(layer, vec(pt), nm(r)):
                yield z

    def items(self, v):
        """{layer: [items touching via v]} for the layers where it touches anything."""
        pt, net, out = xy(v.GetPosition()), v.GetNetname(), {}
        for L in self.cu:
            hit = list(self.touches(net, L, pt, mm(v.GetWidth(L)) / 2, skip={key(v)}))
            if hit:
                out[L] = hit
        return out

    def joined(self, a, b_, layer):
        """True if items a and b_ touch each other on `layer` without the via."""
        if is_track(a):
            return any(key(x) == key(b_) for e in (xy(a.GetStart()), xy(a.GetEnd()))
                       for x in self.touches(a.GetNetname(), layer, e, mm(a.GetWidth()) / 2, skip={key(a)}))
        if is_track(b_):
            return self.joined(b_, a, layer)
        return False            # pad/pour pairs: bridge them to be safe

    def free_end(self, t):
        """True if either end point of track t lies inside no other copper of its net
        (KiCad's dangling rule: overlapping copper alone does not count)."""
        return any(not any(True for _ in self.touches(t.GetNetname(), t.GetLayer(), e, 0, skip={key(t)}))
                   for e in (xy(t.GetStart()), xy(t.GetEnd())))

    def along(self, t):
        """Tracks and vias of t's net touching track t anywhere along its length on its layer."""
        g, net, L, w = seg(t), t.GetNetname(), t.GetLayer(), mm(t.GetWidth()) / 2
        out = [o for o in self.tracks if key(o) not in self.gone and key(o) != key(t) and o.GetNetname() == net
               and o.GetLayer() == L and seg(o).distance(g) <= w + mm(o.GetWidth()) / 2 - TOL]
        out += [v for v in self.vias if key(v) not in self.gone and v.GetNetname() == net
                and Point(xy(v.GetPosition())).distance(g) <= w + mm(v.GetWidth(L)) / 2 - TOL]
        return out

    def remove_stubs(self, start):
        """Remove the tracks reached from `start` that have a free end, until none is left.
        Vias that this leaves on one layer are caught by the next pass in main()."""
        removed, work = [], list(start)
        while work:
            t = work.pop()
            if key(t) in self.gone:
                continue
            if is_track(t):
                if not self.free_end(t):
                    continue
                self.gone.add(key(t)); removed.append(t)
                work += [o for o in self.along(t) if is_track(o)]   # T-joints anywhere on it
        return removed

    def nearest(self, item, layer, pt):
        if is_track(item):
            return nearest_points(seg(item), Point(pt))[0].coords[0]
        if isinstance(item, pcb.PAD):
            poly = item.GetEffectivePolygon(layer)
            o = poly.Outline(0)
            from shapely.geometry import Polygon
            g = Polygon([xy(o.CPoint(k)) for k in range(o.PointCount())])
            return pt if g.contains(Point(pt)) else nearest_points(g.exterior, Point(pt))[0].coords[0]
        return pt


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    b = pcb.LoadBoard(str(PCB))
    c = Copper(b)
    def scan():
        out = [(v, c.items(v)) for v in c.vias if key(v) not in c.gone]
        return [(v, it) for v, it in out if len(it) <= 1]
    dead = scan()
    if args:
        drc = json.loads(Path(args[0]).read_text())
        want = sorted((round(i['pos']['x'], 2), round(i['pos']['y'], 2)) for x in drc['violations']
                      if x['type'] == 'via_dangling' for i in x['items'])
        have = sorted((round(xy(v.GetPosition())[0], 2), round(xy(v.GetPosition())[1], 2)) for v, _ in dead)
        assert have == want, ('geometric rule and KiCad disagree', set(have) ^ set(want))
    adds, n, npass = [], 0, 0
    while dead:                 # removing stubs can leave a further via on one layer
        npass += 1
        for v, it in dead:
            pt, net = xy(v.GetPosition()), v.GetNetname()
            L, hit = next(iter(it.items()), (None, []))
            c.gone.add(key(v)); n += 1
            joint = len(hit) >= 2 and not all(c.joined(a, b_, L) for i, a in enumerate(hit) for b_ in hit[i + 1:])
            if joint:
                w = min([mm(t.GetWidth()) for t in hit if is_track(t)] or [mm(v.GetWidth(L))])
                new = []
                for item in hit:
                    q = c.nearest(item, L, pt)
                    if Point(q).distance(Point(pt)) > TOL:
                        t = pcb.PCB_TRACK(b); t.SetLayer(L); t.SetNet(v.GetNet()); t.SetWidth(nm(w))
                        t.SetStart(vec(pt)); t.SetEnd(vec(q)); new.append(t)
                adds += new; c.tracks += new
                what = f'joint on {b.GetLayerName(L)}: {len(hit)} items, {len(new)} bridge tracks of {w} mm'
            else:
                stubs = c.remove_stubs([t for t in hit if is_track(t)])
                what = (f'dead end on {b.GetLayerName(L)}' if L is not None else 'touches nothing') + \
                    f', {len(stubs)} stub tracks ({sum(seg(s).length for s in stubs):.2f} mm) removed'
            print(f'pass {npass}  {net:26s} ({pt[0]:.3f}, {pt[1]:.3f})  {what}')
        dead = scan()
    print(n, 'vias removed;', len(adds), 'bridge tracks added;',
          sum(1 for t in c.tracks if key(t) in c.gone), 'stub tracks removed')
    if not n or '--dry' in sys.argv:
        return
    for t in c.tracks + c.vias:
        if key(t) in c.gone:
            b.RemoveNative(t)
    for t in adds:
        b.Add(t)
    if not pcb.SaveBoard(str(PCB), b):
        raise OSError(f'cannot save {PCB}')


main()
