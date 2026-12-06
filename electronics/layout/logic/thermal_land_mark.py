#!/usr/bin/env python3
"""Mark the bottom thermal-pad land on the logic board (no copper change).

The land is the 41.5 x 38.5 mm rectangle under both buck stages and J_EXP_B_4 (land_thermal.py LAND). It
stays under solder mask: the 25 um mask adds 1e-4 m2K/W against 1.28e-3 m2K/W for board + pad, so exposing
copper over the mixed power pours would gain about 8 % and expose several nets. The existing 198 vias in the
land (1.53 W/K of barrel) carry the heat; the binding parts at 3 m/s are board-air limited, so added vias buy
nothing. What the board needs is to keep the land free: a B-side footprint keep-out and a B.Fab outline for
the pad and the sink face. Rerunnable: removes its own items first.

usage (from electronics/): tools/.venv/bin/python layout/logic/thermal_land_mark.py
"""
import shutil, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(HERE), str(E / 'tools')]
from common import pcb, vec, nm

OUT = E / 'tools/out/logic'
LAND = (11.5, 66.0, 53.0, 104.5)
NAME = 'Thermal pad land (no bottom parts)'
TEXT = 'THERMAL PAD 41.5 x 38.5, 1.0 mm GAP PAD'


def main():
    keep = {n: (OUT / n).read_bytes() for n in ('logic.kicad_pro', 'logic.kicad_dru')}
    b = pcb.LoadBoard(str(OUT / 'logic.kicad_pcb'))
    for z in list(b.Zones()):
        if z.GetIsRuleArea() and z.GetZoneName() == NAME:
            b.RemoveNative(z)
    for d in list(b.GetDrawings()):
        if d.GetLayer() == pcb.B_Fab and (d.GetClass() == 'PCB_TEXT' and d.GetText() == TEXT or
                                          d.GetClass() == 'PCB_SHAPE' and d.GetShape() == pcb.SHAPE_T_RECT):
            b.RemoveNative(d)
    x0, y0, x1, y1 = LAND
    z = pcb.ZONE(b); z.SetIsRuleArea(True); z.SetLayer(pcb.B_Cu); z.SetZoneName(NAME)
    z.SetDoNotAllowFootprints(True); z.SetDoNotAllowTracks(False); z.SetDoNotAllowVias(False)
    z.SetDoNotAllowPads(False)
    o = z.Outline(); o.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        o.Append(nm(x), nm(y))
    b.Add(z)
    r = pcb.PCB_SHAPE(b); r.SetShape(pcb.SHAPE_T_RECT); r.SetLayer(pcb.B_Fab); r.SetWidth(nm(.1))
    r.SetStart(vec(x0, y0)); r.SetEnd(vec(x1, y1)); b.Add(r)
    t = pcb.PCB_TEXT(b); t.SetText(TEXT); t.SetLayer(pcb.B_Fab); t.SetMirrored(True)
    t.SetTextSize(pcb.VECTOR2I(nm(1), nm(1))); t.SetPosition(vec((x0 + x1) / 2, (y0 + y1) / 2)); b.Add(t)
    pcb.SaveBoard(str(OUT / 'logic.kicad_pcb'), b)
    for n, data in keep.items():                       # SaveBoard rewrites the project file
        (OUT / n).write_bytes(data)


if __name__ == '__main__':
    main()
