#!/usr/bin/env python3
"""Floor sheet plan outlines for the stiffness model (floor_fe.py) and the plan plot (plan.py).

old: the round-2 E floor (one 116 x 90 opening, R8, and the core-cap notch).
new: the access-window floor; its window list is the one gen.py cuts (FLOOR_WINDOWS there).
"""
import sys, pathlib
from shapely.geometry import box, Point
from shapely.ops import unary_union
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

FO, HW = 173.8, 64.0


def rbox(x0, x1, y0, y1, r):
    return box(x0 + r, y0 + r, x1 - r, y1 - r).buffer(r, quad_segs=8) if r > 0 else box(x0, y0, x1, y1)


def floor(name):
    plate = rbox(-FO, FO, -HW, HW, 3.5)
    if name == "old":
        cuts = [rbox(-58, 58, -45, 45, 8), rbox(34.5 - 7.75, 34.5 + 7.75, -42.5 - 7.25, -42.5 + 5, 3.5)]
    else:
        import gen
        cuts = [rbox(*w[1:5], 3.5) for w in gen.FLOOR_WINDOWS] + [Point(x, y).buffer(1.7) for x, y in gen.CORE_MOUNTS]
    return plate.difference(unary_union(cuts))
