"""Bound available GH8 centres under the frozen D40 hand-space and 26 mm proximity rules."""
import csv
import math
import sys
from pathlib import Path

import pcbnew as k
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(root / 'logic'))
from verify import HGT, footprint

before = root / 'layout/logic/ref-before-group1'
board = k.LoadBoard(str(before / 'kicad/logic.kicad_pcb'))
parts = {r['ref']: r for r in csv.DictReader((before / 'parts.csv').open())}
refs = {f.GetReference(): f for f in board.GetFootprints()}
ignored = ('J_LIMB_SWD_', 'J_XIAO_', 'J_QWIIC_I2C_', 'LED_STRIP_', 'C_LED_STRIP_',
           'J_CAN_BUS_', 'J_CAN5V_IN', 'R_', 'C_', 'D_', 'Q_', 'POGO_')
obstacles = []
for ref, f in refs.items():
    tall = HGT.get(parts[ref]['footprint'].split(':')[-1], 99) > 5 or (ref.startswith('J_') and 'USBC' not in ref)
    if ref.startswith(ignored) or not tall:
        continue
    f.BuildCourtyardCaches()
    poly = f.GetCourtyard(k.F_CrtYd)
    if ref == 'F_ORIN':
        b = f.GetBoundingBox(False)
        obstacles.append((ref, box(b.GetLeft()/1e6,b.GetTop()/1e6,b.GetRight()/1e6,b.GetBottom()/1e6)))
        continue
    polygons = []
    for j in range(poly.OutlineCount()):
        if poly.HoleCount(j):
            continue
        ring = poly.Outline(j)
        polygons.append(Polygon([(ring.CPoint(i).x/1e6, ring.CPoint(i).y/1e6) for i in range(ring.PointCount())]))
    if polygons:
        shape = unary_union(polygons)
        # Each installed module spans the space between its two upright socket rows.
        if ref.startswith('U_XIAO'):
            x,y = f.GetPosition().x/1e6,f.GetPosition().y/1e6
            shape = shape.union(box(x-8.5,y-8.5,x+8.5,y+8.5))
        obstacles.append((ref, shape))

# Every rotation of the GH8 courtyard contains its centred disk of radius 2.24 mm.
# Omit all movable and low obstacles. Erode by 0.003 mm to keep the fit and
# hand-check tolerances. The resulting remaining area is an upper bound.
physical = unary_union([g.buffer(2.237, quad_segs=32) for _, g in obstacles])
xiao = refs['U_XIAO_2'].GetPosition()
center = Point(xiao.x/1e6, xiao.y/1e6)
radius = 26 / math.cos(math.pi/512)
initial = center.buffer(radius, quad_segs=128).intersection(box(0, 0, 88, 112)).difference(physical)

gh = footprint('Connector_JST:JST_GH_BM08B-GHS-TBT_1x08-1MP_P1.25mm_Vertical')
gh.BuildCourtyardCaches()
ring = gh.GetCourtyard(k.F_CrtYd).Outline(0)
vertices = [(ring.CPoint(i).x/1e6,ring.CPoint(i).y/1e6) for i in range(ring.PointCount())]

def extent_bounds(vertices, lo, hi):
    # Every vertex moves by at most radius * half interval in radians.
    # The same Lipschitz bound applies to the extreme vertex coordinate.
    mid = (lo+hi)/2
    offsets = [x*math.cos(mid)-y*math.sin(mid) for x,y in vertices]
    error = max(math.hypot(x,y) for x,y in vertices) * (hi-lo)/2 + .003
    a,b = min(offsets),max(offsets)
    return a-error,a+error,b-error,b+error

def room(lo, hi, horizontal):
    xa,xb,xc,xd = extent_bounds(vertices,lo,hi)
    ya,yb,yc,yd = extent_bounds([(y,-x) for x,y in vertices],lo,hi)
    if (horizontal and yc-yb > xd-xa) or (not horizontal and xc-xb > yd-ya):
        return Polygon()
    area = initial.intersection(box(-xb,-yb,88-xc,112-yc))
    for _, g in obstacles:
        x1,y1,x2,y2 = g.bounds
        if horizontal:
            strips = [box(x1-xc,y1-yc-9.996,x2-xb,y2-yd),
                      box(x1-xc,y1-ya,x2-xb,y2-yb+9.996)]

        else:
            strips = [box(x1-xc-9.996,y1-yc,x2-xd,y2-yb),
                      box(x1-xa,y1-yc,x2-xb+9.996,y2-yb)]
        area = area.difference(unary_union(strips))
    return area

# These closed angular intervals
# cover the continuum, including the grip-axis change near 45 degrees.
possible = unary_union([room(math.radians(lo), math.radians(lo+1), axis)
                        for lo in range(0,360,1) for axis in (False,True)])
print(f'Limb 2 centre ({center.x:g}, {center.y:g}) mm, radius 26 mm, fixed tall obstacles {len(obstacles)}')
print(f'Upper bound on legal GH8 centre area {possible.area:.6f} mm2; empty={possible.is_empty}')
if not possible.is_empty:
    print('Remaining bounds', possible.bounds)
