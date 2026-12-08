#!/usr/bin/env python3
"""Read the backside features of the current PDN2 board that the heatsink must match: mounting and clamp holes,
the B.Mask copper windows (merged per contact rectangle), the through-hole tails, and the copper near each clamp hole.

usage (from electronics/):  tools/.venv/bin/python layout/pdn2/heatsink/board_features.py  -> board_features.json
Coordinates: mm from the board outline's upper-left corner, y down (KiCad), as in replace_150w.CONTACTS.
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
E = HERE.parents[2]
sys.path[:0] = [str(E / 'tools'), str(E / 'layout/pdn2')]
import pcbnew
from shapely.geometry import Point, LineString, box
from shapely.ops import unary_union
from common import pad_shape
from replace_150w import CONTACTS

PCB = Path('/home/sunil/git/oddstride/electronics/tools/out/pdn2/pdn2.kicad_pcb')
mm = pcbnew.ToMM
LAYERS = [(pcbnew.F_Cu, 'F.Cu'), (pcbnew.In1_Cu, 'In1.Cu'), (pcbnew.In2_Cu, 'In2.Cu'), (pcbnew.In3_Cu, 'In3.Cu'),
          (pcbnew.In4_Cu, 'In4.Cu'), (pcbnew.B_Cu, 'B.Cu')]


def main():
    b = pcbnew.LoadBoard(str(PCB))
    bb = b.GetBoardEdgesBoundingBox()
    out = dict(board=str(PCB), outline_mm=[round(mm(v), 3) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())])
    holes, tht = {}, []
    for f in b.GetFootprints():
        r = f.GetReference()
        if r.startswith('H_'):
            p = next(iter(f.Pads()))
            holes[r] = dict(x=round(mm(f.GetPosition().x), 4), y=round(mm(f.GetPosition().y), 4),
                            drill=round(mm(p.GetDrillSize().x), 3), value=f.GetValue())
            continue
        for p in f.Pads():
            if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                tht.append(dict(ref=r, pad=p.GetNumber(), x=round(mm(p.GetPosition().x), 3), y=round(mm(p.GetPosition().y), 3),
                                size=round(max(mm(p.GetSize().x), mm(p.GetSize().y)), 3), drill=round(mm(p.GetDrillSize().x), 3),
                                plated=p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH))
    out['holes'] = holes
    out['tht_pads'] = tht

    rects = []
    for d in b.GetDrawings():
        if d.GetLayer() == pcbnew.B_Mask and d.IsFilled():
            s, e = d.GetStart(), d.GetEnd()
            rects.append(box(min(mm(s.x), mm(e.x)), min(mm(s.y), mm(e.y)), max(mm(s.x), mm(e.x)), max(mm(s.y), mm(e.y))))
    windows = unary_union(rects)
    out['contact_rectangles'] = [list(r) for r in CONTACTS]
    per = []
    for i, r in enumerate(CONTACTS):
        w = windows.intersection(box(*r))
        per.append(dict(rectangle=list(r), exposed_area_mm2=round(w.area, 2),
                        exposed_bounds=[round(v, 2) for v in w.bounds] if not w.is_empty else None))
    out['windows'] = per
    out['window_area_mm2'] = round(windows.area, 2)
    # copper items (pads, tracks, vias; pours excluded, they refill around keep-outs) near each hole, per layer
    items = []
    for f in b.GetFootprints():
        if f.GetReference().startswith('H_'):
            continue
        for p in f.Pads():
            for lid, ln in LAYERS:
                if p.IsOnLayer(lid):
                    items.append((ln, f'{f.GetReference()}.{p.GetNumber()} ({p.GetNetname()})', pad_shape(p, lid)))
    for t in b.GetTracks():
        if t.GetClass() == 'PCB_VIA':
            items.append(('via', f'via ({t.GetNetname()})', Point(mm(t.GetPosition().x), mm(t.GetPosition().y)).buffer(mm(t.GetWidth(pcbnew.F_Cu)) / 2)))
            continue
        for lid, ln in LAYERS:
            if t.GetLayer() == lid:
                items.append((ln, f'track ({t.GetNetname()})', LineString([(mm(t.GetStart().x), mm(t.GetStart().y)),
                                                                         (mm(t.GetEnd().x), mm(t.GetEnd().y))]).buffer(mm(t.GetWidth()) / 2)))
    bodies = []
    for f in b.GetFootprints():
        c = f.GetCourtyard(pcbnew.F_CrtYd)
        if c.OutlineCount() and not f.GetReference().startswith('H_'):
            q = c.BBox()
            bodies.append((f.GetReference(), box(mm(q.GetLeft()), mm(q.GetTop()), mm(q.GetRight()), mm(q.GetBottom()))))
    near = {}
    for h, v in holes.items():
        P = Point(v['x'], v['y'])
        row = {}
        for ln, name, g in items:
            d = g.distance(P)
            if d < 6 and (ln not in row or d < row[ln]['mm']):
                row[ln] = dict(mm=round(d, 2), item=name)
        row['nearest_window_mm'] = round(windows.distance(P), 2)
        row['courtyards_within_4mm'] = {r: round(g.distance(P), 2) for r, g in bodies if g.distance(P) < 4}
        near[h] = row
    out['copper_near_holes'] = near
    (HERE / 'board_features.json').write_text(json.dumps(out, indent=1) + '\n')
    print(json.dumps({k: out[k] for k in ('outline_mm', 'holes', 'windows', 'window_area_mm2')}, indent=1))


if __name__ == '__main__':
    main()
