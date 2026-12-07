#!/usr/bin/env python3
"""Hand-laid copper where the A* finisher cannot find its way: the RT6243B control pins (2026-12-07).

The TPS56C215 left EN open (internal pull-up). The RT6243B pulls EN low, so pin 15 of each converter needs a wire,
and its neighbours FB (13), SS (14) and PGOOD (16) already filled the 0.5 mm-pitch fan-out. Each change below makes
room for the EN escape; the coordinates come from the converters' pads (Richtek land, 0.5 mm pitch) and keep the
board's 0.16 mm clearance.

Bank 1 (U_BUCK_5V_BANK1, pins at x 20.85):
  - the power-good via beside pin 16 and its inner-layer branch east (it ended open at 31.6, 84.6) go; pin 16 keeps
    its top-layer run west to the via at (15.0, 95.75). The supervisor's expander reaches power-good by a new run.
  - EN leaves pin 15 west at y 96.5, between the soft-start via and the power-good run, to a via at (17.2, 96.25).
  - the divider node reaches the 100 ohm FB resistor along y 94.6, under the soft-start capacitor.
Bank 2 (U_BUCK_5V_BANK2, pins at x 18.35):
  - the soft-start capacitor turns to lie along pin 14's row (buck_rt6243.py places it), so SS is one straight run;
    its old runs and ground via go.
  - the AGND run from pin 12 to the divider's ground pad becomes a short run to a ground via at (17.9, 76.85); the
    planes carry the return.
  - FB runs west along y 77.45 to the 100 ohm resistor beside the divider; the divider node joins it.
  - EN leaves pin 15 west along y 78.95 to a via at (14.75, 79.25), clear of the soft-start capacitor's ground pad;
    power-good leaves pin 16 along y 79.3 to a via
    at (16.3, 79.6) and joins its inner-layer run.
  - EN from bank 2 to the divider runs on the bottom layer along x 15.2 (under the gap-pad land, beneath the mask, so
    the sink's 1 mm gap pad still insulates it) to a via at (15.7, 84.6), clear of the
    power-good run on In2; a top run reaches R_BUCK5_EN_T pad 2 through the 0.74 mm gap between the corners of
    R_BUCK5_B2_MODE_L and C_BUCK5_B2_IN3 (0.27 mm each side).
  - R_BUCK5_EN_T pad 1 reaches the top-layer 12 V pour by a short stub to the south-east, clear of its own pad 2.
U_LOGIC_TEMP: the 3.3 V drops the fan-out laid land in bank 2's 5 V pour on In3, not the 3.3 V plane; they go, and
  pin 8 and the capacitor are joined on top for a routed run to the I2C pull-up's 3.3 V pad. The A0 strap (pin 7 to
  pin 8, address 0x49) is a small pour over the two pads: a track at the 3.3 V class width of 0.55 mm would come
  within 0.15 mm of pin 6 (ground) at the 0.65 mm pitch, and the pour's fill keeps its clearance by construction.
U_RECOVERY pad 2 (A1 strap, now the clean 3.3 V): its old escape under the package body, ending in a plane via.
U_RECOVERY pad 11 (P6, the 5 V power-good): boxed in by P5 and P7 on the outside, it escapes under the package body
  to a via at (57.75, 83.58), clear of SCL on In3; the router takes it from there.
Ground islands cut off by the rerouted runs: C_BUCK5_B1_VREG5 pad 2 is joined to its ground via; C_USB_HUB2_V5_HF
  pad 2, whose pour neck the XIAO4 D- run crosses, gets its own ground via; the top ground pour west of bank 1, cut
  off by the power-good run, gets a stitching via at (5, 96), 3.7 mm from any other net's copper; the pour piece
  holding C_BUCK5_B1_IN4's ground pad, cut off the same way, gets a via at its pad's north edge (12.7, 97.1).

usage (from electronics/): tools/.venv/bin/python layout/logic/any_xiao_links.py <board>
"""
import math, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1] / 'tools')]
from common import pcb, nm, mm

W = .16   # signal width of the board's control nets


def track(b, net, pts, w=W, layer=None):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        t = pcb.PCB_TRACK(b); t.SetStart(pcb.VECTOR2I(nm(x0), nm(y0))); t.SetEnd(pcb.VECTOR2I(nm(x1), nm(y1)))
        t.SetWidth(nm(w)); t.SetLayer(pcb.F_Cu if layer is None else layer); t.SetNet(b.FindNet(net)); b.Add(t)


def via(b, net, x, y):
    from motif_power import VIA_D, DRILL
    v = pcb.PCB_VIA(b); v.SetPosition(pcb.VECTOR2I(nm(x), nm(y))); v.SetWidth(nm(VIA_D)); v.SetDrill(nm(DRILL))
    v.SetLayerPair(pcb.F_Cu, pcb.B_Cu); v.SetNet(b.FindNet(net)); b.Add(v)


def pad(b, ref, n):
    p = next(q for q in b.FindFootprintByReference(ref).Pads() if q.GetNumber() == n).GetPosition(); return mm(p.x), mm(p.y)


def cut(b, net, test, kinds=('track', 'via')):
    """Remove the net's tracks (both ends pass test) and vias (centre passes test)."""
    n = 0
    for t in list(b.GetTracks()):
        if t.GetNetname() != net: continue
        if t.Type() == pcb.PCB_VIA_T:
            if 'via' in kinds and test(mm(t.GetPosition().x), mm(t.GetPosition().y)): b.RemoveNative(t); n += 1
        elif 'track' in kinds and test(mm(t.GetStart().x), mm(t.GetStart().y)) and test(mm(t.GetEnd().x), mm(t.GetEnd().y)):
            b.RemoveNative(t); n += 1
    return n


def box(x0, y0, x1, y1): return lambda x, y: x0 <= x <= x1 and y0 <= y <= y1
def at(x, y, r=.05): return lambda u, v: math.dist((u, v), (x, y)) < r


def main(path):
    b = pcb.LoadBoard(path); log = []
    # U_RECOVERY pad 2
    x, y = pad(b, 'U_RECOVERY', '2')
    track(b, '+3V3_CLEAN', [(x, y), (x + .77, y), (55.2, 80.2)]); via(b, '+3V3_CLEAN', 55.2, 80.2)

    # ---- bank 1
    log.append(cut(b, 'LOGIC_5V_PGOOD', at(20.1, 96.8), ('via',)))
    log.append(cut(b, 'LOGIC_5V_PGOOD', box(20.05, 82.0, 31.65, 96.81)))      # In2 branch east and the via's stub
    log.append(cut(b, 'LOGIC_5V_PGOOD', at(31.6, 82.1), ('via',)))
    log.append(cut(b, 'LOGIC_5V_PGOOD', lambda x, y: at(20.4, 96.8)(x, y) or at(20.55, 96.95)(x, y), ('track',)))
    track(b, 'BUCK5_EN', [pad(b, 'U_BUCK_5V_BANK1', '15'), (20.85, 96.5), (17.45, 96.5), (17.2, 96.25)])
    via(b, 'BUCK5_EN', 17.2, 96.25)
    track(b, 'BUCK5_B1_FB', [pad(b, 'R_BUCK5_B1_FB_RT', '2'), pad(b, 'U_BUCK_5V_BANK1', '13')])
    track(b, 'BUCK5_B1_FB_DIV', [pad(b, 'R_BUCK5_B1_FB_BOT', '1'), (15.25, 94.6), (18.2, 94.6), pad(b, 'R_BUCK5_B1_FB_RT', '1')])

    # ---- bank 2
    log.append(cut(b, 'BUCK5_B2_SS', box(15.5, 77.5, 18.5, 81.0), ('track',)))
    log.append(cut(b, 'LOGIC_GND', at(16.65, 77.22), ('via',)))
    log.append(cut(b, 'LOGIC_GND', box(14.2, 76.2, 19.2, 77.5), ('track',)))
    track(b, 'LOGIC_GND', [pad(b, 'U_BUCK_5V_BANK2', '12'), (17.9, 76.85)], w=.25); via(b, 'LOGIC_GND', 17.9, 76.85)
    track(b, 'BUCK5_B2_SS', [pad(b, 'U_BUCK_5V_BANK2', '14'), pad(b, 'C_BUCK5_B2_SS', '1')])
    p13 = pad(b, 'U_BUCK_5V_BANK2', '13')
    track(b, 'BUCK5_B2_FB', [p13, (17.95, 77.45), pad(b, 'R_BUCK5_B2_FB_RT', '2')])
    track(b, 'BUCK5_B2_FB_DIV', [pad(b, 'R_BUCK5_B2_FB_RT', '1'), (13.2, 77.35), (12.5, 76.65), pad(b, 'R_BUCK5_B2_FB_BOT', '1')])
    log.append(cut(b, 'LOGIC_5V_PGOOD', at(17.6, 79.25), ('via',)))
    log.append(cut(b, 'LOGIC_5V_PGOOD', box(17.5, 79.2, 18.1, 79.3), ('track',)))
    log.append(cut(b, 'LOGIC_5V_PGOOD', box(17.55, 79.2, 17.65, 81.95), ('track',)))   # In2 piece down from that via
    track(b, 'BUCK5_EN', [pad(b, 'U_BUCK_5V_BANK2', '15'), (17.95, 78.75), (17.75, 78.95), (15.0, 78.95), (14.75, 79.25)])
    via(b, 'BUCK5_EN', 14.75, 79.25)
    track(b, 'LOGIC_5V_PGOOD', [pad(b, 'U_BUCK_5V_BANK2', '16'), (18.0, 79.3), (16.5, 79.3), (16.3, 79.6)]); via(b, 'LOGIC_5V_PGOOD', 16.3, 79.6)
    track(b, 'LOGIC_5V_PGOOD', [(16.3, 79.6), (16.3, 80.6), (17.6, 81.9)], layer=pcb.In2_Cu)
    track(b, 'BUCK5_EN', [(14.75, 79.25), (15.2, 79.7), (15.2, 84.1), (15.7, 84.6)], layer=pcb.B_Cu)
    via(b, 'BUCK5_EN', 15.7, 84.6); track(b, 'BUCK5_EN', [(15.7, 84.6), (15.16, 85.36), pad(b, 'R_BUCK5_EN_T', '2')])
    x, y = pad(b, 'R_BUCK5_EN_T', '1'); track(b, '+12V_LOGIC', [(x, y + .19), (x + 1.3, y + .59)], w=.5)

    # ---- expander P6 and the two ground islands
    track(b, 'LOGIC_5V_PGOOD', [pad(b, 'U_RECOVERY', '11'), (57.75, 83.58)]); via(b, 'LOGIC_5V_PGOOD', 57.75, 83.58)
    track(b, 'LOGIC_GND', [pad(b, 'C_BUCK5_B1_VREG5', '2'), (16.62, 98.3)], w=.3)
    track(b, 'LOGIC_GND', [pad(b, 'C_USB_HUB2_V5_HF', '2'), (32.3, 60.2)], w=.3); via(b, 'LOGIC_GND', 32.3, 60.2)
    via(b, 'LOGIC_GND', 5.0, 96.0); via(b, 'LOGIC_GND', 12.7, 97.1)

    # ---- U_LOGIC_TEMP 3.3 V
    tx, ty = pad(b, 'U_LOGIC_TEMP', '8')
    for z in list(b.Zones()):
        c = z.GetBoundingBox().GetCenter()
        if z.GetNetname() == '+3V3_CLEAN' and 'drop' in z.GetZoneName() and math.dist((mm(c.x), mm(c.y)), (tx, ty)) < 4: b.RemoveNative(z)
    log.append(cut(b, '+3V3_CLEAN', box(tx - 2, ty - 3.5, tx + 2, ty + 1), ('via', 'track')))
    track(b, '+3V3_CLEAN', [(tx, ty), (tx, ty - .9), pad(b, 'C_LOGIC_TEMP', '1')], w=.25)
    bb = [q.GetBoundingBox() for q in b.FindFootprintByReference('U_LOGIC_TEMP').Pads() if q.GetNumber() in ('7', '8')]
    x0, y0 = min(mm(r.GetLeft()) for r in bb), min(mm(r.GetTop()) for r in bb)
    x1, y1 = max(mm(r.GetRight()) for r in bb), max(mm(r.GetBottom()) for r in bb)
    z = pcb.ZONE(b); z.SetNet(b.FindNet('+3V3_CLEAN')); z.SetLayer(pcb.F_Cu); z.SetAssignedPriority(150)
    z.SetLocalClearance(nm(.16)); z.SetMinThickness(nm(.16)); z.SetPadConnection(pcb.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(pcb.ISLAND_REMOVAL_MODE_ALWAYS); z.SetZoneName('+3V3_CLEAN pad connection')
    o = z.Outline(); o.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): o.Append(nm(x), nm(y))
    b.Add(z)
    pcb.ZONE_FILLER(b).Fill(b.Zones()); pcb.SaveBoard(path, b); print('links laid; removed', log)


if __name__ == '__main__':
    main(sys.argv[1])
