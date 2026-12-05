#!/usr/bin/env python3
"""Board 1 motor core: silkscreen legends (placement_notes: fuse legend, LED legend, terminal names)."""
import sys
from pathlib import Path
E = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(E / 'tools'))
from common import *  # noqa

TEXTS = [  # text, x, y, size mm, angle deg
    ('58 V ONLY. LINK 20 A, BRAKE 30 A', 78.0, 92.5, 1.0, 0),
    ('LIT = FUSE OPEN', 58.4, 22.6, 0.9, 0),
    ('BRAKE FUSE', 56.0, 2.2, 0.9, 0), ('LINK FUSE', 97.45, 79.4, 0.9, 0),
    ('BRAKE R', 7.5, 29.8, 1.0, 0),
    ('BAT -', 9.0, 30.2, 1.2, 0), ('BAT +', 9.0, 75.2, 1.2, 0),
    ('OUT +', 104.5, 15.0, 1.2, 90), ('OUT -', 104.5, 38.0, 1.2, 90), ('OUT -', 104.5, 61.0, 1.2, 90),
    ('LINK', 112.5, 113.5, 1.0, 0),
    ('BAT MID', 13.0, 107.6, 0.9, 0), ('E-STOP', 22.0, 107.6, 0.9, 0), ('ARM', 33.0, 109.4, 0.9, 0),
    ('MASTER', 54.0, 109.4, 0.9, 0), ('MASTER PWR', 64.5, 107.6, 0.9, 0),
]


def can5_positive_position(footprint):
    pin1 = next(p for p in footprint.Pads() if p.GetNumber() == '1')
    p = pin1.GetPosition()
    return mm(p.x) - 1.35, mm(p.y) + .95


def main():
    c = Contract(E / 'pdn'); b = pcb.LoadBoard(str(c.pcb))
    for d in list(b.GetDrawings()):
        if d.Type() == pcb.PCB_TEXT_T and d.GetLayer() == pcb.F_SilkS: b.RemoveNative(d)
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    items = list(TEXTS)
    if 'J_CAN5V_OUT' in fps:
        items.append(('CAN 5V', 124.0, 66.5, 0.9, 0))
        items.append(('+', *can5_positive_position(fps['J_CAN5V_OUT']), 1.2, 0))
    for s, x, y, h, a in items:
        t = pcb.PCB_TEXT(b); t.SetText(s); t.SetLayer(pcb.F_SilkS); t.SetPosition(vec(x, y))
        t.SetTextSize(pcb.VECTOR2I(nm(h), nm(h))); t.SetTextThickness(nm(max(0.15, h * 0.15))); t.SetTextAngleDegrees(a)
        b.Add(t)
    pcb.SaveBoard(str(c.pcb), b); print('silk texts', len(items))


if __name__ == '__main__':
    main()
