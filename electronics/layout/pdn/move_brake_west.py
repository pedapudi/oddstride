#!/usr/bin/env python3
"""Move the west brake reservoir group (C_BRAKE_BULK_1, C_BRAKE_BULK_2, J_BRAKE_DUMP) 3.2 mm toward the
board centre (KiCad +y) so the rear breakout's XT30_6 finger lane in the Tinfox two-deck layout clears them (D40).

Why 3.2 mm: the plug's +X finger pad (10 mm) ends 6.82 mm short of the caps' courtyard in the layout's
access model (layout_2deck/layout.py: world X = 94.9 - local y, local y = 116 - KiCad y), so the caps must
move 10 - 6.82 = 3.18 mm, rounded up to the 0.05 grid as 3.2 mm. J_BRAKE_DUMP sits 0.86 mm (courtyard) below
the caps, so it moves with them by the same 3.2 mm, keeping its courtyard gap, driver and wire access,
and its west-edge position. Moved straight down, C_BRAKE_BULK_2's courtyard would run 0.44 mm into
D_BRAKE_FREEWHEEL's, which starts at KiCad y 5.555; so both caps also step 0.55 mm west (KiCad -x, the
0.05 grid step that restores at least their old 0.07 mm gap: 20.795 + 0.07 - 20.355 = 0.51). The
cap-to-cap gap is unchanged and the gap to H_MOUNT_1's courtyard grows. The caps' world -X shift in the
Tinfox layout is along the XT30 plug axis (world Y), away from its finger lane.

Copper that follows the group, each piece keeping its old relation to the pads it serves:
- BRAKE_POS on F.Cu and In3.Cu: the edge facing the drain corridor steps down 3.2 mm west of x = 15
  (J_BRAKE_DUMP courtyard 14.53 + 0.5), so pad 1 keeps its 1.35 mm margin to the plane edge.
- BRAKE_DRAIN B.Cu strip (and its no-track twin): follows pad 2 down by 3.2 mm west of x = 15 and keeps
  its 1.75 mm gap to pad 1 (the pad-1 notch ends at x = 11, 2 mm east of the pad).
- D88 west reservoir on In2.Cu: its first point follows pad 1; the 45-degree leg to C_BRAKE_BULK_3 and
  the gap to that capacitor's ground vias are unchanged.
- Fiducial 1 (inside C_BRAKE_BULK_2's new body) is re-placed by add_fiducials.py's own rule (free point
  nearest its NW target).
No track, via or other part moves. Pours touched by the change are refilled.

usage: move_brake_west.py in.kicad_pcb out.kicad_pcb
"""
import sys, re
from pathlib import Path
import pcbnew as pcb
from shapely.geometry import LineString, Point

HERE = Path(__file__).resolve().parent
DY = 3.2
DX_CAPS = -0.55
GROUP = {'C_BRAKE_BULK_1': (DX_CAPS, DY), 'C_BRAKE_BULK_2': (DX_CAPS, DY), 'J_BRAKE_DUMP': (0.0, DY)}
X_STEP = 15.0
v = lambda x, y: pcb.VECTOR2I(pcb.FromMM(x), pcb.FromMM(y))
mm = pcb.ToMM

# add_fiducials.py's placement rule, without running its main()
_src = (HERE / 'add_fiducials.py').read_text().rsplit('\nmain()', 1)[0]
fid = {'__file__': str(HERE / 'add_fiducials.py'), '__name__': 'add_fiducials'}
exec(compile(_src, 'add_fiducials.py', 'exec'), fid)


def outline(z, pts):
    o = z.Outline(); o.RemoveAllContours(); o.NewOutline()
    for x, y in pts: o.Append(pcb.FromMM(x), pcb.FromMM(y))


def pts_of(z):
    o = z.Outline()
    return [(round(mm(o.CVertex(i).x), 3), round(mm(o.CVertex(i).y), 3)) for i in range(o.TotalVertices())]


def main(src, dst):
    b = pcb.LoadBoard(src)
    for r, (dx, dy) in GROUP.items():
        b.FindFootprintByReference(r).Move(v(dx, dy))

    pos_old = [(53.0, 0.5), (0.5, 0.5), (0.5, 16.6), (44.5, 16.6), (44.5, 11.25), (53.0, 11.25)]
    pos_new = [(53.0, 0.5), (0.5, 0.5), (0.5, 16.6 + DY), (X_STEP, 16.6 + DY), (X_STEP, 16.6),
               (44.5, 16.6), (44.5, 11.25), (53.0, 11.25)]
    strip_old = [(33.0, 17.0), (33.0, 24.5), (4.0, 24.5), (4.0, 17.0)]
    strip_new = [(4.0, 17.0 + DY), (11.0, 17.0 + DY), (11.0, 17.0), (33.0, 17.0), (33.0, 24.5),
                 (X_STEP, 24.5), (X_STEP, 24.5 + DY), (4.0, 24.5 + DY)]
    west = LineString(((7.5, 13.75 + DY), (13.0, 18.0), (19.7, 24.7), (19.7, 27.4))).buffer(2.0)
    done = []
    for z in b.Zones():
        p = pts_of(z)
        if z.GetNetname() == 'BRAKE_POS' and z.GetAssignedPriority() == 3 and p == pos_old:
            outline(z, pos_new); done.append(f'{z.GetZoneName()}')
        elif z.GetZoneName() in ('BRAKE_DRAIN B strip', 'No tracks: brake drain B strip') and p == strip_old:
            outline(z, strip_new); done.append(z.GetZoneName())
        elif z.GetZoneName() == 'D88 local west brake reservoir':
            outline(z, list(west.exterior.coords)[:-1]); done.append(z.GetZoneName())
    assert sorted(done) == sorted(['BRAKE_POS F.Cu', 'BRAKE_POS In3.Cu', 'BRAKE_DRAIN B strip',
                                   'No tracks: brake drain B strip', 'D88 local west brake reservoir']), done

    # Fiducial 1: remove the old mark, re-place it by the original rule
    old = None
    for z in list(b.Zones()):
        if z.GetIsRuleArea() and z.GetZoneName() == 'Fiducial 1 clearance':
            c = z.GetBoundingBox().GetCenter(); old = (mm(c.x), mm(c.y)); b.RemoveNative(z)
    for d in list(b.GetDrawings()):
        if isinstance(d, pcb.PCB_SHAPE) and d.GetShape() == pcb.SHAPE_T_CIRCLE and d.GetLayer() in (pcb.F_Cu, pcb.F_Mask):
            c = d.GetCenter()
            if abs(mm(c.x) - old[0]) < 0.01 and abs(mm(c.y) - old[1]) < 0.01: b.RemoveNative(d)
    (x, y), = fid['find'](b, fid['occupied'](b), 130.0, 116.0, fid['TARGETS']['pdn'][:1])
    fid['add_mark'](b, x, y, 1)
    print('fiducial 1', old, '->', (x, y))

    # refill every pour whose outline reaches the changed area
    area = (0.0, 0.0, 45.0, 40.0)
    hit = [z for z in b.Zones() if not z.GetIsRuleArea() and
           mm(z.GetBoundingBox().GetLeft()) < area[2] and mm(z.GetBoundingBox().GetTop()) < area[3]]
    pcb.ZONE_FILLER(b).Fill(hit)
    print('moved', GROUP, '(KiCad mm); zones', done, '; refilled', len(hit))
    if not pcb.SaveBoard(dst, b): raise OSError(dst)


if __name__ == '__main__':
    main(*sys.argv[1:3])
