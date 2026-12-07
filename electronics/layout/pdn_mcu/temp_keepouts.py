#!/usr/bin/env python3
"""Temporary router keepouts for pdn_mcu (add before a route.py --open-from pass, remove after it).

  add     put a no-tracks, no-vias rule area named 'TEMP ...' on each listed layer and box, and delete the given net's
          tracks and vias that lie inside it, so the router finds another way
  remove  delete every 'TEMP ...' rule area and refill
Boxes (mm), with the reason each exists:
  - F.Cu 86.8..89.0 x 36.3..41.0: the neck of the precharge drain pour north of U_PCH_LIMIT. Pin 6 (RAIL_READY, a
    no-connect in the analog core) must not leave northward through it, or the pour piece by R_PCH_SENSE is cut off.
usage (from electronics/tools): .venv/bin/python ../layout/pdn_mcu/temp_keepouts.py add|remove
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools')]
from common import Contract, pcb, fill
from shapely.geometry import box, LineString, Point

mm, nm = pcb.ToMM, pcb.FromMM
BOXES = [('TEMP precharge drain neck', pcb.F_Cu, (86.8, 36.3, 89.0, 41.0), 'RAIL_READY')]


def main(mode):
    c = Contract(E / 'pdn_mcu'); b = pcb.LoadBoard(str(c.pcb))
    if mode == 'add':
        for name, layer, bx, net in BOXES:
            z = pcb.ZONE(b); z.SetIsRuleArea(True); z.SetZoneName(name); z.SetLayer(layer)
            z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True); z.SetDoNotAllowFootprints(False); z.SetDoNotAllowPads(False)
            z.SetDoNotAllowZoneFills(False) if hasattr(z, 'SetDoNotAllowZoneFills') else z.SetDoNotAllowCopperPour(False)
            o = z.Outline(); o.NewOutline()
            for x, y in ((bx[0], bx[1]), (bx[2], bx[1]), (bx[2], bx[3]), (bx[0], bx[3])): o.Append(nm(x), nm(y))
            b.Add(z)
            g = box(*bx); n = 0
            for t in list(b.GetTracks()):
                if t.GetNetname() != net: continue
                s = Point(mm(t.GetPosition().x), mm(t.GetPosition().y)) if t.Type() == pcb.PCB_VIA_T else \
                    LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))])
                if s.intersects(g): b.RemoveNative(t); n += 1
            print(name, 'removed', n, net, 'items')
    else:
        for z in list(b.Zones()):
            if z.GetIsRuleArea() and z.GetZoneName().startswith('TEMP '): b.RemoveNative(z); print('removed', z.GetZoneName() if False else 'TEMP area')
    fill(b); pcb.SaveBoard(str(c.pcb), b)


if __name__ == '__main__':
    main(sys.argv[1])
