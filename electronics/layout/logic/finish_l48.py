"""Apply verified service silk and merge coincident ground-plane definitions."""
from __future__ import annotations

import json
from pathlib import Path
import re

from route_logic import E, pcb, Contract, LAYERS, KEEP, R, add_zone, mm, nm, vec
from shapely.geometry import Polygon
from shapely.ops import unary_union

OUT = E / 'tools/out/logic'
SRC = E / 'logic'


def outline(zone):
    shape = zone.Outline()
    polygons = []
    for index in range(shape.OutlineCount()):
        ring = shape.COutline(index)
        polygons.append(Polygon([(mm(ring.CPoint(i).x), mm(ring.CPoint(i).y))
                                 for i in range(ring.PointCount())]))
    return unary_union(polygons)


def merge_ground(c, b):
    for net in ('LOGIC_GND','CAN_ISO_GND'):
        for layer in (pcb.In1_Cu,pcb.In4_Cu):
            zones = [z for z in b.Zones() if not z.GetIsRuleArea()
                     and z.GetNetname()==net and z.IsOnLayer(layer) and z.GetAssignedPriority()==0]
            if len(zones)<=1:
                continue
            area=unary_union([outline(z) for z in zones])
            minimum=max(mm(z.GetMinThickness()) for z in zones)
            for z in zones:
                b.Remove(z)
                KEEP.append(z)
            add_zone(b,c,net,LAYERS.index(layer),area,0,minw=minimum)


def silk(b):
    source=(SRC/'placement_notes.md').read_text()
    notes=json.loads(re.search(r'```json\s*\n(.*?)```',source,re.S)[1])['service']
    front=[row for ref,row in notes['labels'].items() if not ref.startswith('J_EXP_')]
    front.extend(notes['marks'].values())
    front.extend(notes['shunts']['JP_CAN_JOIN_ALL'])
    for fp in list(b.GetFootprints()):
        ref=fp.GetReference()
        if ref.startswith('J_EXP_'):
            name=ref.removeprefix('J_EXP_').replace('_','')
            row=notes['labels'][ref]
            for art in fp.GraphicalItems():
                if isinstance(art,pcb.PCB_TEXT) and art.GetLayer()==pcb.F_SilkS and art.GetText()==name:
                    art.SetPosition(vec(row['x'],row['y']))
                    art.SetTextAngleDegrees(row.get('rot',0))
    for row in front:
        t=pcb.PCB_TEXT(b)
        t.SetText(row['text'])
        t.SetLayer(pcb.F_SilkS)
        t.SetPosition(vec(row['x'],row['y']))
        t.SetTextAngleDegrees(row.get('rot',0))
        h=row['h_mm']
        width=min(h,.82*row['w_mm']/len(row['text']))
        t.SetTextSize(vec(width,h))
        t.SetTextThickness(nm(min(.2,h*.14)))
        b.Add(t)
    return len(front)


def main():
    if not (OUT/'single-route.json').is_file():
        raise ValueError('No completed routing pass')
    c=Contract(SRC);b=c.board()
    before={t.m_Uuid.AsString() for t in b.GetTracks()}
    count=silk(b)
    merge_ground(c,b)
    R.fill(b)
    assert before=={t.m_Uuid.AsString() for t in b.GetTracks()}
    pcb.SaveBoard(str(OUT/'logic.kicad_pcb'),b)
    print(f'{count} source-defined front silk labels and markers. Trace and via IDs unchanged.')


if __name__=='__main__':
    main()
