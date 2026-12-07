#!/usr/bin/env python3
"""Move one placed part of the routed pdn_mcu board to the nearest free spot by a target, without re-placing the rest.

The spot must keep the part's courtyard 0.1 mm from every other courtyard and inside the board, and its pads 0.25 mm
from other-net copper on F.Cu (tracks, vias, pads, and pour fills of battery-side nets). Tracks and vias that met the
part's old pads are removed, positions.json is updated (so build.py reproduces it), and route.py --open-from joins it.
usage (from electronics/tools): .venv/bin/python ../layout/pdn_mcu/move_part.py REF X Y [RADIUS]
"""
import json, math, subprocess, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
E = HERE.parents[1]
sys.path[:0] = [str(E / 'tools')]
from common import Contract, pcb, pad_shape, shape, courtyard, fill
from shapely.affinity import translate, rotate
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

mm, nm = pcb.ToMM, pcb.FromMM
HV = ('VBAT_', 'VBUS_', 'BRAKE_', 'HS_DRAIN', 'PCH_')


def main():
    ref, tx, ty = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); rad = float(sys.argv[4]) if len(sys.argv) > 4 else 8
    c = Contract(E / 'pdn_mcu'); b = pcb.LoadBoard(str(c.pcb)); f = b.FindFootprintByReference(ref)
    x0, y0, r0 = mm(f.GetPosition().x), mm(f.GetPosition().y), f.GetOrientationDegrees()
    old = [(p.GetNetname(), pad_shape(p, pcb.F_Cu)) for p in f.Pads()]
    for t in list(b.GetTracks()):   # copper on the old pads goes with the part
        g = Point(mm(t.GetPosition().x), mm(t.GetPosition().y)) if t.Type() == pcb.PCB_VIA_T else \
            LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))])
        if (t.Type() == pcb.PCB_VIA_T or t.GetLayer() == pcb.F_Cu) and any(n == t.GetNetname() and s.distance(g) < .01 for n, s in old):
            b.RemoveNative(t)
    others = [courtyard(g).buffer(.1) for g in b.GetFootprints() if g.GetReference() != ref and not courtyard(g).is_empty]
    cu = [(p.GetNetname(), pad_shape(p, pcb.F_Cu)) for g in b.GetFootprints() if g.GetReference() != ref for p in g.Pads() if p.IsOnLayer(pcb.F_Cu)]
    for t in b.GetTracks():
        if t.Type() == pcb.PCB_VIA_T: cu.append((t.GetNetname(), Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)))
        elif t.GetLayer() == pcb.F_Cu: cu.append((t.GetNetname(), LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2)))
    # AVOID=net,...: keep off the analog core's copper of those nets (a route the analog layout already proved)
    import os
    av = [n for n in os.environ.get('AVOID', '').split(',') if n]
    if av:
        A = pcb.LoadBoard(str(E / 'tools/out/pdn/pdn.kicad_pcb'))
        for t in A.GetTracks():
            if t.GetNetname() not in av: continue
            if t.Type() == pcb.PCB_VIA_T: cu.append(('#avoid', Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)))
            elif t.GetLayer() == pcb.F_Cu: cu.append(('#avoid', LineString([(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2)))
    hv = unary_union([shape(z.GetFilledPolysList(pcb.F_Cu)) for z in b.Zones() if not z.GetIsRuleArea() and z.IsOnLayer(pcb.F_Cu) and z.GetNetname().startswith(HV)])
    edge = box(.5, .5, 129.5, 115.5); best = None
    for rot in (0, 90, 180, 270):
        f.SetOrientationDegrees(rot); f.SetPosition(pcb.VECTOR2I(nm(tx), nm(ty)))
        cy0 = translate(courtyard(f), -tx, -ty); pads0 = [(p.GetNetname(), translate(pad_shape(p, pcb.F_Cu), -tx, -ty)) for p in f.Pads()]
        st = .25; n = int(rad / st)
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                x, y = tx + i * st, ty + j * st; d = math.hypot(x - tx, y - ty)
                if d > rad or (best and d >= best[0]): continue
                cy = translate(cy0, x, y)
                if not edge.contains(cy) or any(o.intersects(cy) for o in others) or hv.intersects(cy.buffer(.5)): continue
                if any(net != n2 and translate(g0, x, y).distance(s) < .25 for net, g0 in pads0 for n2, s in cu): continue
                best = (d, x, y, rot)
    if best is None: raise SystemExit(f'no free spot for {ref} within {rad} mm of ({tx}, {ty})')
    _, x, y, rot = best
    f.SetOrientationDegrees(rot); f.SetPosition(pcb.VECTOR2I(nm(x), nm(y)))
    fill(b); pcb.SaveBoard(str(c.pcb), b)
    pj = HERE / 'positions.json'; pos = json.loads(pj.read_text()); pos[ref] = [round(x, 3), round(y, 3), rot]; pj.write_text(json.dumps(pos, indent=1) + '\n')
    print(f'{ref}: ({x0:.2f}, {y0:.2f}, {r0:.0f}) -> ({x:.2f}, {y:.2f}, {rot})')


if __name__ == '__main__':
    main()
