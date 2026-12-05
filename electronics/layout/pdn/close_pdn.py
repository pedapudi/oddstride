#!/usr/bin/env python3
"""Board 1 motor core: closing pass on the routed board (cause fixes before the one finisher run).
- U_BAT_MON (+ C_BATMON) leaves the U_IDEAL_DIODE pocket for the E column freed by the 2+2 block: its VBUS pin
  lands on the VBAT_PROT F pour, GND drops to the In1/In2/In4 ground there, I2C and +5V leave on inner layers.
- Ground stitch vias with no track inside the S band are removed: they fenced the logic routing channels on
  F/In2/In3/B; In1 stays the continuous ground reference and every ground pad keeps or gets its own drop.
- VBAT_AUX junction (XF_AUX_2 -> J_LINK pins) widened on F/In3/B; brake drain gets a B strip under the
  freewheel/heatsink-hole neck; a 1.2 mm In2 lane lets CHASSIS_PE leave H_HEATSINK_M3_3 through the
  VBAT_RAW entry keep-out.
- Tracks of other nets under moved pads are removed, then dangling stubs are pruned; the DRC report of the
  result drives the finisher (route.py --open-from)."""
import sys
from pathlib import Path
E = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(E / 'tools')); sys.path.insert(0, str(Path(__file__).parent))
from common import *  # noqa
from shapely.geometry import box, Point, LineString
import copper as cp

MOVES = {'U_BAT_MON': (71.25, 74.5, 90), 'C_BATMON': (71.25, 79.3, 0)}
S_BAND = cp.S_BAND


def main():
    c = Contract(E / 'pdn'); b = pcb.LoadBoard(str(c.pcb))
    fps = {f.GetReference(): f for f in b.GetFootprints()}
    for r, (x, y, a) in MOVES.items():
        fps[r].SetPosition(vec(x, y)); fps[r].SetOrientationDegrees(a)
    tracks = list(b.GetTracks())
    def geom(t):
        if t.Type() == pcb.PCB_VIA_T:
            p = t.GetPosition(); return Point(mm(p.x), mm(p.y)).buffer(mm(t.GetWidth(pcb.F_Cu)) / 2)
        a, d = t.GetStart(), t.GetEnd(); return LineString([(mm(a.x), mm(a.y)), (mm(d.x), mm(d.y))]).buffer(mm(t.GetWidth()) / 2)
    gone = set()
    # 1. other-net copper under the moved pads
    for r in MOVES:
        for p in fps[r].Pads():
            ps = pad_shape(p, pcb.F_Cu).buffer(0.25)
            for t in tracks:
                if t.GetNetname() != p.GetNetname() and (t.Type() == pcb.PCB_VIA_T or t.GetLayer() == pcb.F_Cu) and geom(t).intersects(ps):
                    gone.add(t)
    # 2. S-band stitch vias (ground, no track ending on them)
    ends = {}
    for t in tracks:
        if t.Type() != pcb.PCB_VIA_T:
            for q in (t.GetStart(), t.GetEnd()): ends.setdefault(t.GetNetname(), []).append((mm(q.x), mm(q.y)))
    for t in tracks:
        if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == 'PWR_GND':
            p = t.GetPosition(); x, y = mm(p.x), mm(p.y)
            if S_BAND.contains(Point(x, y)) and not any(abs(x - u) < .35 and abs(y - v) < .35 for u, v in ends.get('PWR_GND', [])):
                gone.add(t)
    # 3. B tracks inside the new brake-drain B strip
    for t in tracks:
        if t.Type() != pcb.PCB_VIA_T and t.GetLayer() == pcb.B_Cu and t.GetNetname() != 'BRAKE_DRAIN' and geom(t).intersects(cp.BD_B):
            gone.add(t)
    n_s = sum(1 for t in gone if t.Type() == pcb.PCB_VIA_T and t.GetNetname() == 'PWR_GND')
    for t in gone: b.RemoveNative(t)
    print(f'removed {len(gone)} items ({n_s} S-band ground stitch vias)')
    # 4. zones and rule areas
    for li in (cp.F, cp.I3, cp.B):
        cp.add_zone(b, 'VBAT_AUX', cp.A_JUNCTION, li, 6, 'VBAT_AUX junction')
    cp.add_zone(b, 'BRAKE_DRAIN', cp.BD_B, cp.B, 2, 'BRAKE_DRAIN B strip')
    cp.add_rule_area(b, cp.BD_B, [cp.B], 'No tracks: brake drain B strip', tracks=True)
    for z in list(b.Zones()):
        if z.GetIsRuleArea() and z.GetZoneName() == 'No tracks: VBAT_RAW entry':
            b.RemoveNative(z)
    for poly, layers, name in cp.KEEP[:2]:
        cp.add_rule_area(b, poly, layers, f'No tracks: {name}', tracks=True)
    # 5. prune dangling track stubs (repeat until stable); a stub end is live on a same-net pad, via,
    #    track end/segment or zone fill
    fill(b)
    while True:
        cut = 0
        live = {}
        for fp in b.GetFootprints():
            for p in fp.Pads():
                for L in (pcb.F_Cu, pcb.B_Cu, pcb.In1_Cu, pcb.In2_Cu, pcb.In3_Cu, pcb.In4_Cu):
                    if p.IsOnLayer(L): live.setdefault((p.GetNetname(), L), []).append(pad_shape(p, L))
        for z in b.Zones():
            if z.GetIsRuleArea(): continue
            for L in LAYERS:
                if z.IsOnLayer(L): live.setdefault((z.GetNetname(), L), []).append(shape(z.GetFilledPolysList(L)))
        ts = list(b.GetTracks()); segs = {}
        for t in ts:
            if t.Type() == pcb.PCB_VIA_T:
                for L in LAYERS: live.setdefault((t.GetNetname(), L), []).append(geom(t))
            else: segs.setdefault((t.GetNetname(), t.GetLayer()), []).append((t, geom(t)))
        for t in ts:
            if t.Type() == pcb.PCB_VIA_T: continue
            k = (t.GetNetname(), t.GetLayer())
            cand = live.get(k, []) + [g for u, g in segs[k] if u is not t]
            for q in (t.GetStart(), t.GetEnd()):
                pt = Point(mm(q.x), mm(q.y))
                if not any(g.distance(pt) < 0.01 for g in cand):
                    b.RemoveNative(t); cut += 1; break
        if not cut: break
        print('pruned', cut)
    fill(b); pcb.SaveBoard(str(c.pcb), b); print('saved')


if __name__ == '__main__':
    main()
