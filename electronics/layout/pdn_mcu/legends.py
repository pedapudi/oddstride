#!/usr/bin/env python3
"""Move the board's F.Cu-side legends of the routed pdn_mcu board off part outlines and pads.

The legends (plug names, fuse notes) come from the analog core's layout, where they sat in free space. The controller
block put new parts beside some of them, so DRC reports silk overlaps and silk over copper (pad openings clip the
text at fabrication). A legend only has to stay readable beside the thing it names, so each one that touches another
silk item or a pad moves to the nearest spot within MAX mm, same rotation, where its box clears other silk, pads and the
board edge, and enters no part courtyard it was not already in (a right-angle plug or switch body hides text under it;
some legends sit inside their own fuse holder or plug outline by design). A legend with no such spot stays where it is and is reported.
usage (from electronics/tools): .venv/bin/python ../layout/pdn_mcu/legends.py
"""
import json, math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools')]
from common import Contract, pcb, pad_shape, courtyard
from shapely.affinity import translate
from shapely.geometry import box
from shapely.ops import unary_union

mm, nm = pcb.ToMM, pcb.FromMM
MAX, STEP, GAP = 4.0, .25, .15   # reach that still reads as beside its plug; search grid; silk-to-silk gap


def rect(item):
    r = item.GetBoundingBox()
    return box(mm(r.GetLeft()), mm(r.GetTop()), mm(r.GetRight()), mm(r.GetBottom()))


def main():
    c = Contract(E / 'pdn_mcu'); b = pcb.LoadBoard(str(c.pcb))
    texts = [g for g in b.GetDrawings() if isinstance(g, pcb.PCB_TEXT) and g.GetLayer() == pcb.F_SilkS]
    silk = [rect(g) for f in b.GetFootprints() for g in f.GraphicalItems() if g.GetLayer() == pcb.F_SilkS and getattr(g, 'IsVisible', lambda: True)()]
    silk += [rect(f.Reference()) for f in b.GetFootprints() if f.Reference().IsVisible() and f.Reference().GetLayer() == pcb.F_SilkS]
    pads = unary_union([pad_shape(p, pcb.F_Cu) for f in b.GetFootprints() for p in f.Pads() if p.IsOnLayer(pcb.F_Cu)])
    yards = [y for y in (courtyard(f) for f in b.GetFootprints()) if not y.is_empty]
    edge = box(.5, .5, 129.5, 115.5)
    log = []
    for t in texts:
        r0 = rect(t); bodies = unary_union([y for y in yards if not y.intersects(r0)]); others = unary_union(silk + [rect(u) for u in texts if u is not t])
        def bad(r): return not edge.contains(r) or r.buffer(GAP).intersects(others) or r.buffer(.1).intersects(pads) or r.intersects(bodies)
        if not bad(r0): continue
        best = None; n = int(MAX / STEP)
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                d = math.hypot(i * STEP, j * STEP)
                if d > MAX or (best and d >= best[0]): continue
                if not bad(translate(r0, i * STEP, j * STEP)): best = (d, i * STEP, j * STEP)
        if best is None: log.append([t.GetText(), 'no spot']); continue
        _, dx, dy = best; p = t.GetPosition(); t.SetPosition(pcb.VECTOR2I(p.x + nm(dx), p.y + nm(dy)))
        log.append([t.GetText(), round(dx, 2), round(dy, 2)])
    pcb.SaveBoard(str(c.pcb), b)
    print(json.dumps(log))


if __name__ == '__main__':
    main()
