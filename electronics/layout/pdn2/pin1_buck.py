#!/usr/bin/env python3
"""Pin-1 marks for U_BUCK (LM5146, VQFN-20 RGY) on silk and fab; rerunnable.

Pin 1 is EN/UVLO (TI LM5146 datasheet, pin functions; pdn2/netlist.csv), the west pin of the
north short side in TI's RGY land pattern (pins 1 and 20 north, 2-9 west, 10/11 south, 12-19 east).
The footprint itself carries only a body rectangle on F.Fab and a courtyard. As for the MPQ4242B dots
(layout/pdn2/superseded/finish_pdn2.py), the marks are board graphics, so the footprint stays equal
to its library:
- F.SilkS: filled dot, radius 0.20 mm, at the package's north-west corner, outside the body:
  1.35 mm west and 0.35 mm north of the pad-1 centre. That keeps 0.43 mm to pad 2, 1.0 mm to
  pad 1 and 0.16 mm to the BUCK_RT via (tented).
- F.Fab: a 0.5 mm chamfer line across the pin-1 corner of the body outline.

usage: pin1_buck.py [--dry] [board.kicad_pcb]
"""
import sys
from pathlib import Path
import pcbnew as pcb

E = Path(__file__).resolve().parents[2]
PCB = next((Path(a) for a in sys.argv[1:] if a.endswith('.kicad_pcb')), E / 'tools/out/pdn2/pdn2.kicad_pcb')
mm, nm = pcb.ToMM, pcb.FromMM
DOT = (-1.35, -0.35, 0.20)      # dx, dy from pad 1, radius
CHAMFER = 0.5


def v(x, y):
    return pcb.VECTOR2I(nm(x), nm(y))


def same(a, b):
    return abs(a[0] - b[0]) < .01 and abs(a[1] - b[1]) < .01


def main():
    b = pcb.LoadBoard(str(PCB))
    f = b.FindFootprintByReference('U_BUCK')
    assert f.GetOrientationDegrees() == 0 and f.GetLayer() == pcb.F_Cu
    p1 = f.FindPadByNumber('1')
    if p1.GetNetname() != 'BUCK_EN':
        raise ValueError('U_BUCK pad 1 is not EN/UVLO')
    x1, y1 = mm(p1.GetPosition().x), mm(p1.GetPosition().y)
    dot = (round(x1 + DOT[0], 3), round(y1 + DOT[1], 3))
    fab = [g for g in f.GraphicalItems() if g.GetLayer() == pcb.F_Fab]
    left = min(mm(g.GetBoundingBox().GetLeft()) for g in fab) + .05     # 0.10 mm line
    top = min(mm(g.GetBoundingBox().GetTop()) for g in fab) + .05
    chamfer = ((round(left, 3), round(top + CHAMFER, 3)), (round(left + CHAMFER, 3), round(top, 3)))
    have = [d for d in b.GetDrawings() if d.GetClass() == 'PCB_SHAPE' and (
        d.GetLayer() == pcb.F_SilkS and d.GetShape() == pcb.SHAPE_T_CIRCLE and
        same((mm(d.GetStart().x), mm(d.GetStart().y)), dot) or
        d.GetLayer() == pcb.F_Fab and d.GetShape() == pcb.SHAPE_T_SEGMENT and
        same((mm(d.GetStart().x), mm(d.GetStart().y)), chamfer[0]))]
    if have:
        print('U_BUCK pin-1 marks present; nothing to do'); return
    c = pcb.PCB_SHAPE(b); c.SetShape(pcb.SHAPE_T_CIRCLE); c.SetLayer(pcb.F_SilkS)
    c.SetStart(v(*dot)); c.SetEnd(v(dot[0] + DOT[2], dot[1])); c.SetWidth(0); c.SetFilled(True)
    s = pcb.PCB_SHAPE(b); s.SetShape(pcb.SHAPE_T_SEGMENT); s.SetLayer(pcb.F_Fab)
    s.SetStart(v(*chamfer[0])); s.SetEnd(v(*chamfer[1])); s.SetWidth(nm(.1))
    print('silk dot', dot, 'fab chamfer', chamfer)
    if '--dry' in sys.argv:
        return
    b.Add(c); b.Add(s)
    if not pcb.SaveBoard(str(PCB), b):
        raise OSError(f'cannot save {PCB}')


main()
