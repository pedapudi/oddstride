"""Plug and cell labels on the logic board's top silk: report what each one touches, and move named ones.

  python label_spots.py <board.kicad_pcb>                         report
  python label_spots.py <board.kicad_pcb> 'TEXT@x,y[,rot];..'      move each named label to the nearest clear place
                                                                   to (x, y), then report; edits the board in place

A label is clear when verify.py's label box (text height by the longer of the glyph run and 0.8 x height per
character) crosses no courtyard bounding box (verify.py D40: hands and plugs hide a label inside one), and its glyphs touch no pad or via (silk does not print on bare copper and a via hole breaks the glyphs), no
other top-silk text and no board edge. A moved label tries its target point outward on a 0.1 mm grid, first at the
asked rotation, then turned 90 degrees, within 6 mm. After moving, update placement_notes.md with motif_silk.py --notes.
"""
import sys, math
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1]/'tools')]
from common import pcb, pad_shape
from shapely.geometry import box, Point
from shapely.ops import unary_union
import free_spot as fs

mm = pcb.ToMM
W, H = 110, 112

def ink(d):
    # the glyphs: KiCad's text box carries about 0.45 mm of margin round them (verify.py takes 0.9 off its width)
    bb = d.GetBoundingBox(); return box(mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())).buffer(-.35, join_style=2)

def tbox(d):
    # the box verify.py D40 tests against courtyard boxes: text height across, and along it the glyph run (KiCad's box less its 0.45 mm
    # margins) or 0.8 x height per character, whichever is longer
    bb = d.GetBoundingBox(); x0, y0, x1, y1 = mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())
    up = round(d.GetTextAngleDegrees()) % 180 == 90; h = mm(d.GetTextHeight())
    run = max((y1 - y0 if up else x1 - x0) - .9, .8*h*len(d.GetText()))
    w, t = (h, run) if up else (run, h); cx, cy = mm(d.GetPosition().x), mm(d.GetPosition().y)   # verify centres it on the text position
    return box(cx - w/2, cy - t/2, cx + w/2, cy + t/2)

def world(b):
    cy = [(f.GetReference(), fs.courtyard(f).envelope) for f in b.GetFootprints()]   # verify.py D40 tests courtyard bounding boxes
    cu = [p for f in b.GetFootprints() for p in f.Pads() if p.IsOnLayer(pcb.F_Cu) or p.GetAttribute() in (pcb.PAD_ATTRIB_PTH, pcb.PAD_ATTRIB_NPTH)]
    cu = unary_union([pad_shape(p, pcb.F_Cu) if p.IsOnLayer(pcb.F_Cu) else Point(mm(p.GetPosition().x), mm(p.GetPosition().y)).buffer(mm(p.GetDrillSize().x)/2) for p in cu] +
                     [Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu))/2) for t in b.GetTracks() if t.Type() == pcb.PCB_VIA_T])
    texts = [d for d in b.GetDrawings() if isinstance(d, pcb.PCB_TEXT) and d.GetLayer() == pcb.F_SilkS]
    fptext = unary_union([ink(g) for f in b.GetFootprints() for g in f.GraphicalItems() if isinstance(g, pcb.PCB_TEXT) and g.GetLayer() == pcb.F_SilkS and g.IsVisible()])
    return cy, cu, texts, fptext

def hits(d, cy, cu, texts, fptext):
    g = ink(d); out = [r for r, c in cy if c.intersects(tbox(d).buffer(.1, join_style=2))]   # 0.1 mm: verify's library courtyards differ from the board's by up to 0.05
    if cu.intersects(g): out.append('copper')
    out += [repr(t.GetText()) for t in texts if t is not d and ink(t).intersects(g)]
    if fptext.intersects(g): out.append('part text')
    if not box(.3, .3, W - .3, H - .3).contains(g): out.append('edge')
    return out

def report(b):
    cy, cu, texts, fptext = world(b)
    for d in texts:
        h = hits(d, cy, cu, texts, fptext)
        if h: print(f'{d.GetText()!r:16s} ({mm(d.GetPosition().x):.2f}, {mm(d.GetPosition().y):.2f}) touches {h}')

def move(b, spec):
    cy, cu, texts, fptext = world(b)
    for item in spec.split(';'):
        text, at = item.split('@'); v = [float(x) for x in at.split(',')]
        x0, y0 = v[0], v[1]; rot = v[2] if len(v) > 2 else None
        d = min((t for t in texts if t.GetText() == text), key=lambda t: math.dist((mm(t.GetPosition().x), mm(t.GetPosition().y)), (x0, y0)))   # nearest of that text
        r0 = d.GetTextAngleDegrees() if rot is None else rot
        pts = sorted(((i*.1, j*.1) for i in range(-60, 61) for j in range(-60, 61) if math.hypot(i, j) <= 60), key=lambda q: math.hypot(*q))
        done = None
        for r in (r0, (r0 + 90) % 180):
            d.SetTextAngleDegrees(r)
            for dx, dy in pts:
                d.SetPosition(pcb.VECTOR2I(pcb.FromMM(x0 + dx), pcb.FromMM(y0 + dy)))
                if not hits(d, cy, cu, texts, fptext): done = (round(x0 + dx, 2), round(y0 + dy, 2), r); break
            if done: break
        if not done:   # put it back where it was
            d.SetTextAngleDegrees(r0); d.SetPosition(pcb.VECTOR2I(pcb.FromMM(x0), pcb.FromMM(y0))); print('no clear place for', text); continue
        d.SetPosition(pcb.VECTOR2I(pcb.FromMM(done[0]), pcb.FromMM(done[1]))); d.SetTextAngleDegrees(done[2])
        print('moved', repr(text), 'to', done)

if __name__ == '__main__':
    b = pcb.LoadBoard(sys.argv[1])
    if len(sys.argv) > 2 and sys.argv[2]: move(b, sys.argv[2]); pcb.SaveBoard(sys.argv[1], b)
    report(b)
