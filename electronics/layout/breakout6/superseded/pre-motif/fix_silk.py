#!/usr/bin/env python3
"""Move breakout6 board legends off pads, off other silk and inside the outline; rerunnable.

Each entry names a board text or tick box by its content and the position build_copper.py
(or this script) left it at, and gives the target. Items already at the target are left alone.

| Legend | Problem (KiCad DRC) | Move |
|---|---|---|
| "58 V ONLY. ..." rating legend | crosses D_FUSE_X30_3 pad 2 and its body silk | three lines left of the D column, in the free band between the clip rows |
| "POWER PINS ONLY," / "NO STOCK 4-WIRE LEADS", north and south | runs past the y = 1 / y = 68 outline; north line 2 crosses the XT30_1 body | x 4.0, glyphs 0.37 mm inside the outline, ends 2.2 mm short of the XT30 bodies |
| LIT/FUSE/OPEN stack at x 79.45 | 'FUSE' and 'OPEN' touch the C_OUT_3 outline circle | x 80.15 and 0.8 mm glyph width (as the rating legend), so the stack ends 3.7 mm from H_BRK_3 against the 3.5 mm washer radius in measure.py |
| LIT/FUSE/OPEN stack at x 55.85 | 'LIT =' 1.05 mm right of and 1.1 mm above 'FUSE', strokes overlap | 'FUSE' and 'OPEN' aligned under 'LIT =' at x 56.9, 1.2 mm pitch ('LIT =' stays clear of the D_FUSE_X30_5 body) |
| 20/40 tick row at y 47.1 | left box 0.05 mm onto R_FUSE_X30_5 pad 1 | right 0.15 mm (the clip silk above and the next row to the right bound it) |
| 20/40 tick row at y 21.9 | '40' on R_FUSE_X30_3 pad 2 | left 0.4 mm (C_OUT_1 outline is directly above) |
| J_LIMB_XT30_2P2_2 '+' | sits on its own body line (moved there earlier to clear C_OUT_1) | inside the body, 0.6 mm right of pad 1 |

Left as they are: the six XT30 body rectangles. They are library footprint graphics that show
the true body, which overhangs the board edge by 0.5 mm by design; tools/fab.py exports the
legend with --subtract-soldermask, so no ink lands on the pads, and ink past the outline is
routed off with the board edge.

usage: fix_silk.py [--dry]
"""
import sys
from pathlib import Path
import pcbnew as pcb

E = Path(__file__).resolve().parents[2]
PCB = E / 'tools/out/breakout6/breakout6.kicad_pcb'
LEGEND = '58 V ONLY. RS02 20 A, RS03 40 A, RS06 40 A, RS04 40 A'
LEGEND_LINES = '58 V ONLY.\nRS02 20 A, RS03 40 A,\nRS06 40 A, RS04 40 A'
mm, nm = pcb.ToMM, pcb.FromMM

# (text, from (x, y), to (x, y)); positions are the text anchors
TEXT = [
    ('POWER PINS ONLY,', (10.8, 1.35), (4.0, 1.95)),
    ('NO STOCK 4-WIRE LEADS', (10.8, 2.7), (4.0, 3.3)),
    ('POWER PINS ONLY,', (10.8, 66.25), (4.0, 65.7)),
    ('NO STOCK 4-WIRE LEADS', (10.8, 67.6), (4.0, 67.05)),
    ('LIT =', (79.45, 16.1), (80.15, 16.1)),
    ('FUSE', (79.45, 17.45), (80.15, 17.45)),
    ('OPEN', (79.45, 18.8), (80.15, 18.8)),
    ('FUSE', (55.85, 53.0), (56.9, 53.1)),
    ('OPEN', (55.85, 54.2), (56.9, 54.3)),
    ('20', (62.18, 47.1), (62.33, 47.1)),
    ('40', (66.18, 47.1), (66.33, 47.1)),
    ('20', (61.1, 21.9), (60.7, 21.9)),
    ('40', (65.1, 21.9), (64.7, 21.9)),
]
# footprint '+' marks: (ref, from, to)
PLUS = [('J_LIMB_XT30_2P2_2', (62.2, 13.55), (62.55, 12.2))]
# tick boxes: (from top-left, to top-left); 1.3 x 1.3 mm
BOXES = [((60.58, 46.45), (60.73, 46.45)), ((64.58, 46.45), (64.73, 46.45)),
         ((59.5, 21.25), (59.1, 21.25)), ((63.5, 21.25), (63.1, 21.25))]


def at(item, xy, tol=0.03):
    p = item.GetPosition()
    return abs(mm(p.x) - xy[0]) < tol and abs(mm(p.y) - xy[1]) < tol


def main():
    b = pcb.LoadBoard(str(PCB))
    done = []
    texts = [d for d in b.GetDrawings() if d.GetClass() == 'PCB_TEXT' and d.GetLayer() == pcb.F_SilkS]
    for s, old, new in TEXT:
        hit = [t for t in texts if t.GetText() == s and (at(t, old) or at(t, new))]
        assert len(hit) == 1, (s, old, len(hit))
        if at(hit[0], old):
            hit[0].SetPosition(pcb.VECTOR2I(nm(new[0]), nm(new[1]))); done.append((s, old, new))
    legend = [t for t in texts if t.GetText() in (LEGEND, LEGEND_LINES)]
    assert len(legend) == 1
    if legend[0].GetText() == LEGEND:
        legend[0].SetText(LEGEND_LINES)
        legend[0].SetPosition(pcb.VECTOR2I(nm(47.5), nm(34.5)))     # centre line; band y 30.5-38.5
        legend[0].SetVertJustify(pcb.GR_TEXT_V_ALIGN_CENTER)
        legend[0].SetLineSpacing(1.2)
        done.append(('legend', 'one line', 'three lines'))
    for t in texts:                                      # narrower glyphs beside H_BRK_3
        if t.GetText() in ('LIT =', 'FUSE', 'OPEN') and abs(mm(t.GetPosition().x) - 80.15) < .03 \
                and mm(t.GetTextWidth()) > .81:
            t.SetTextWidth(nm(.8)); done.append((t.GetText(), 'width 1.0', 'width 0.8'))
    for ref, old, new in PLUS:
        t = [g for g in b.FindFootprintByReference(ref).GraphicalItems() if g.GetClass() == 'PCB_TEXT' and g.GetText() == '+']
        assert len(t) == 1 and (at(t[0], old) or at(t[0], new)), ref
        if at(t[0], old):
            t[0].SetPosition(pcb.VECTOR2I(nm(new[0]), nm(new[1]))); done.append((ref + ' +', old, new))
    rects = [d for d in b.GetDrawings() if d.GetClass() == 'PCB_SHAPE' and d.GetLayer() == pcb.F_SilkS
             and d.GetShape() == pcb.SHAPE_T_RECT]
    for old, new in BOXES:
        def tl(r): return (min(mm(r.GetStart().x), mm(r.GetEnd().x)), min(mm(r.GetStart().y), mm(r.GetEnd().y)))
        hit = [r for r in rects if max(abs(a - c) for a, c in zip(tl(r), old)) < .03 or
               max(abs(a - c) for a, c in zip(tl(r), new)) < .03]
        assert len(hit) == 1, (old, len(hit))
        if max(abs(a - c) for a, c in zip(tl(hit[0]), old)) < .03:
            hit[0].Move(pcb.VECTOR2I(nm(new[0] - old[0]), nm(new[1] - old[1]))); done.append(('box', old, new))
    for d in done:
        print('moved', d)
    if not done:
        print('nothing to do')
    if done and '--dry' not in sys.argv and not pcb.SaveBoard(str(PCB), b):
        raise OSError(f'cannot save {PCB}')


main()
