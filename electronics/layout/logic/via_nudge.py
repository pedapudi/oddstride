"""Move named stitching vias a short way inside their own pour (run from electronics/), then refill.

  python via_nudge.py <board> 'x,y>x2,y2;..'

Used where a plug label has no clear place without them (USB 2 over the bank-2 via rows north of
J_USBC_DATA_15W_2). A via moves only if no track ends on it, its new place lies inside a filled pour of its
own net on every layer it had one, and it keeps 0.2 mm (the board's copper clearance) from other nets' pads,
tracks and vias and 0.25 mm hole to hole; otherwise it stays and the script says why.
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]/'tools')]
from common import pcb, LAYERS, pad_shape
from shapely.geometry import Point
from xt30_board import item_shape

mm, nm = pcb.ToMM, pcb.FromMM

def main(path, spec):
    b = pcb.LoadBoard(path)
    for item in spec.split(';'):
        a, e = item.split('>'); x, y = map(float, a.split(',')); x2, y2 = map(float, e.split(','))
        v = min((t for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T), key=lambda t: (mm(t.GetPosition().x)-x)**2+(mm(t.GetPosition().y)-y)**2)
        p = v.GetPosition(); n = v.GetNetname(); r = mm(v.GetWidth(pcb.F_Cu))/2
        if abs(mm(p.x)-x) > .05 or abs(mm(p.y)-y) > .05: print('no via at', a); continue
        if any(t.Type() != pcb.PCB_VIA_T and (t.GetStart() == p or t.GetEnd() == p) for t in b.GetTracks()): print('track on', a); continue
        new = Point(x2, y2).buffer(r)
        bad = [t.GetNetname() for t in b.GetTracks() if t is not v and (t.GetNetname() != n or t.Type() == pcb.PCB_VIA_T)
               and item_shape(t).distance(new) < (.2 if t.GetNetname() != n else .25 - 2*(r - .15))]   # same net: holes 0.25 apart
        bad += [f.GetReference() for f in b.GetFootprints() for q in f.Pads() for l in LAYERS
                if q.IsOnLayer(l) and q.GetNetname() != n and pad_shape(q, l).distance(new) < .2]
        pour = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == n and any(z.IsOnLayer(l) for l in LAYERS)
                and z.Outline().Contains(pcb.VECTOR2I(nm(x2), nm(y2)))]
        if bad or not pour: print('stays', a, sorted(set(bad))[:4], 'no pour' if not pour else ''); continue
        v.SetPosition(pcb.VECTOR2I(nm(x2), nm(y2))); print('moved', n, a, '->', e)
    b.BuildConnectivity(); pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(path, b)

if __name__ == '__main__':
    main(*sys.argv[1:3])
