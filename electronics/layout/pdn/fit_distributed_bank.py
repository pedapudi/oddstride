#!/usr/bin/env python3
"""Fit the D88 bulk reservoirs on the core and six-outlet breakout."""
import argparse
from pathlib import Path

from common import Contract, nm, pcb, shape, vec
from copper import add_zone
from finish_pdn import Copper, fill, xy
from gen import schematic
from shapely.geometry import LineString, Point, Polygon, box
from soft_adopt import update_parts


def radial(center, angle=0, pitch=2.5):
    """The standard radial footprint is anchored at its positive lead."""
    x, y = center
    dx, dy = {0: (-pitch / 2, 0), 90: (0, pitch / 2),
              180: (pitch / 2, 0), 270: (0, -pitch / 2)}[angle]
    return x + dx, y + dy, angle


BRAKE_CENTERS = ((10.45, 3.75), (17.4, 3.75), (19.7, 26.15),
                 (77, 3.9), (84, 3.9), (91, 3.9), (98, 3.9),
                 (77, 11.45), (84, 11.45), (91, 11.45))

CORE = {
    'L_BRAKE_FEED': (66.75, 7.9, 270),
    'R_BRAKE_DAMP': (61.75, 18.55, 90),
    'R_CORE_DAMP': (96.3, 15.3, 0),
    'C_VBUS_BULK_1': radial((91.5, 25.9), 180, 3.5),
    'C_VBUS_BULK_2': radial((97.82, 32.30), 90, 3.5),
    'C_VBUS_BULK_3': radial((100.65, 11.2), 180),
    **{f'C_BRAKE_BULK_{i}': radial(point, angle)
       for i, (point, angle) in enumerate(zip(BRAKE_CENTERS,
                                               (0, 0, 90, 90, 90, 90, 90, 270, 270, 270)), 1)},
}

BREAKOUT = {
    'C_BRK_BULK': radial((28.0, 48.3), 0, 5),
    'C_BRK_BULK_2': radial((50.65, 51.35), 180),
    'C_OUT_1': radial((62.0, 17.6), 180),
    'C_OUT_2': radial((69.4, 18.25), 180),
    'C_OUT_3': radial((76.6, 18.35), 180),
    'C_OUT_4': radial((37.8, 45.42), 0),
    'C_OUT_5': radial((64.3, 51.35), 0),
    'C_OUT_6': radial((71.6, 50.65), 0),
    'R_FUSE_X30_3': (67.70, 24.1, 90),
    'LED_FUSE_X30_3': (67.60, 32.0, 90),
    'D_FUSE_X30_3': (67.60, 36.20, 90),
    'LED_FUSE_X30_4': (43.0, 45.0, 0),
    'R_FUSE_X30_5': (59.68, 49, 270),
    'LED_FUSE_X30_5': (57.48, 49, 270),
    'D_FUSE_X30_5': (55.33, 49, 90),
}


def footprint_id(footprint):
    identifier = footprint.GetFPID()
    return f'{identifier.GetLibNickname()}:{identifier.GetLibItemName()}'


def prepare(source, contract, placement, target):
    board = pcb.LoadBoard(str(source.resolve()))
    for fp in list(board.GetFootprints()):
        part = contract.byref.get(fp.GetReference())
        if part and footprint_id(fp) != part['footprint']:
            board.RemoveNative(fp)
    contract.out = target.resolve().parent
    tree, symbols = schematic(contract)
    update_parts(board, contract, placement, tree, symbols, contract.nc_names)
    for fp in board.GetFootprints():
        if fp.GetReference() in placement:
            x, y, angle = placement[fp.GetReference()]
            fp.SetPosition(vec(x, y))
            fp.SetOrientationDegrees(angle)
    return board


def relocate_legend(board, positions):
    for text in board.GetDrawings():
        if isinstance(text, pcb.PCB_TEXT):
            key = (text.GetText(), *map(lambda p: round(p, 2), xy(text.GetPosition())))
            if key in positions:
                text.SetPosition(vec(*positions[key]))


def core_copper(board, contract):
    relocate_legend(board, {('BRAKE FUSE', 56.0, 2.2): (48.8, 1.55)})
    for text in board.GetDrawings():
        if isinstance(text, pcb.PCB_TEXT) and text.GetText() == '58 V ONLY. LINK 20 A, BRAKE 30 A':
            warning = text.Duplicate()
            warning.SetText('58 V ONLY')
            warning.SetPosition(vec(26.6, 1.45))
            board.Add(warning)
            text.SetLayer(pcb.B_SilkS)
            text.SetMirrored(True)
            text.SetPosition(vec(43.5, 13.5))
            break
    fuse_supply = {(58.4, 20.0125), (59.25, 19.65), (59.65, 19.25),
                   (47.8, 20.8), (51.2, 20.8)}
    ground_vias = {(96.95, 32.95): (95.05, 31.1), (96.95, 33.95): (97.9, 29.05),
                   (97.95, 32.95): (99.3, 32.5),
                   (96.75, 6.65): (89.3, 2.0), (97.5, 7.75): (89.3, 3.4),
                   (98.25, 6.55): (93.1, 2.0), (99.0, 7.5): (93.1, 3.4),
                   (99.75, 6.55): (89.3, 12.7), (100.5, 7.75): (89.3, 13.9),
                   (101.25, 6.65): (93.1, 12.7)}
    for tr in list(board.GetTracks()):
        if tr.GetNetname() == 'VBUS_MOTOR' and fuse_supply.intersection(
                xy(p) for p in (tr.GetStart(), tr.GetEnd())):
            board.RemoveNative(tr)
        elif tr.GetNetname() == 'PWR_GND' and isinstance(tr, pcb.PCB_VIA):
            if new := ground_vias.get(xy(tr.GetPosition())):
                tr.SetPosition(vec(*new))
                tr.SetIsFree(False)
            if xy(tr.GetPosition()) == (32.60, 39.23):
                tr.SetWidth(nm(.8))
                tr.SetDrill(nm(.4))
        elif (tr.GetNetname() == 'VBUS_MOTOR' and isinstance(tr, pcb.PCB_VIA)
              and xy(tr.GetPosition()) == (88.45, 37.90)):
            tr.SetWidth(nm(.8))
            tr.SetDrill(nm(.4))
    for z in board.Zones():
        if (z.GetNetname() == 'VBUS_MOTOR' and z.GetAssignedPriority() in (4, 10)
                and shape(z.Outline()).covers(Point(47.3, 19.5))):
            z.SetNet(board.FindNet('BRAKE_FEED'))
            z.SetZoneName('Brake choke to fuse')
    core_return = board.FindFootprintByReference('C_VBUS_BULK_3')
    next(p for p in core_return.Pads() if p.GetNumber() == '2').SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)

    feed = Polygon(((45, 13.75), (56, 13.75), (60.5, 9.8), (70.25, 9.8),
                    (70.25, 16.10), (63.50, 16.10), (63.50, 22.8), (45, 22.8)))
    for layer in (0, 3, 5):
        add_zone(board, 'BRAKE_FEED', feed, layer, 6, 'D88 choke downstream feed')
    # The inner feed and adjacent ground carry the long bypass connection.
    # The existing two ceramics still close the high-frequency switch loop.
    bank = Polygon(((47, 2.55), (60.5, 2.55), (63.25, 5.30), (72.55, 5.30),
                    (74.15, 4.65), (99.8, 4.65), (99.8, 10.7), (74.6, 10.7),
                    (72.7, 8.8), (63.9, 8.8), (60.5, 12.45), (47, 12.45)))
    for layer in (1, 4):
        add_zone(board, 'BRAKE_POS', bank, layer, 6, 'D88 north brake reservoir')
    close_cap = LineString(((7.5, 13.75), (13.0, 18.0), (19.7, 24.7),
                            (19.7, 27.4))).buffer(2.0)
    add_zone(board, 'BRAKE_POS', close_cap, 2, 7, 'D88 local west brake reservoir')
    # The motor rail remains continuous. Only the three reservoir cans
    # connect through the 50 mΩ damper to suppress the D54 cable mode.
    core = LineString(((101.90, 11.2), (98.70, 14.4), (98.70, 19.3),
                       (93.25, 24.75), (93.25, 25.9), (97.82, 34.05))).buffer(.95)
    add_zone(board, 'CORE_CAP_DAMPED', core, 1, 6, 'D88 damped core reservoirs')
    supply = LineString(((66.2, 23.3), (62.55, 23.3), (61.75, 22.50))).buffer(.85)
    # Keep the damping branch bypass separate from the fuse feed on F.Cu.
    add_zone(board, 'VBUS_MOTOR', supply, 2, 7, 'D88 damper input supply')
    copper = Copper(contract, board)
    copper.via('VBUS_MOTOR', (66.2, 23.3), .8)
    rail = Polygon(((81.0, .6), (105.6, .6), (106.2, 7.5), (103.6, 14.0),
                    (103.6, 20.0), (92.8, 20.0), (92.8, 10.0), (81.0, 10.0)))
    add_zone(board, 'VBUS_MOTOR', rail, 5, 5, 'D88 north rail bypass')
    add_zone(board, 'VBUS_MOTOR', box(94.8, 11.95, 108.3, 19.3), 4, 5, 'D88 inner rail bypass')
    for point in ((87.9, 24.1), (90.6, 23.9), (85.4, 28.8), (87.9, 28.8),
                  (60.0, 1.4), (61.5, 1.4), (64.0, 9.8),
                  (63.5, 24), (64.6, 24.6), (64.6, 25.8),
                  (17.1, 25.0), (17.1, 26.2), (21.6, 24.9),
                  (75.8, 1.4), (77.0, 1.32), (78.15, 1.45),
                  (28.95, 41.85), (33.5, 39.2),
                  (20.0, 36.95), (20.95, 36.0), (20.95, 37.9)):
        copper.via('PWR_GND', point, .8)
    return_via = next(tr for tr in board.GetTracks() if isinstance(tr, pcb.PCB_VIA)
                      and xy(tr.GetPosition()) == (21.6, 24.9))
    return_via.SetDrill(nm(.4))
    for point in ((94.4, 1.45), (95.6, 1.45), (97.0, 1.45),
                  (81.0, 1.6), (82.2, 1.6), (81.0, 3.0),
                  (101.0, 3.4), (102.35, 3.4), (103.7, 3.4),
                  (95.5, 13.25), (95.5, 14.5), (95.5, 15.75),
                  (105.0, 15.0), (105.0, 16.3), (105.0, 17.6), (106.3, 17.6)):
        copper.via('VBUS_MOTOR', point, .8)
    for point in ((63.65, 12.0), (63.65, 13.4), (63.65, 14.8), (65.4, 15.65),
                  (67, 15.65), (68.5, 15.65), (69.95, 12.0), (69.95, 13.4)):
        copper.via('BRAKE_FEED', point, .8)
    for point in ((63.65, 1.7), (63.65, 3.0), (69.95, 1.7), (69.95, 3.0)):
        copper.via('VBUS_MOTOR', point, .8)
    copper.stub('R_BRAKE_DAMP', '1', (61.75, 22.50))
    copper.stub('R_CORE_DAMP', '2', (98.70, 15.30))


def branch_zone(board, net, layer, points, width, name, thermal=False):
    connect = pcb.ZONE_CONNECTION_THERMAL if thermal else pcb.ZONE_CONNECTION_FULL
    add_zone(board, net, LineString(points).buffer(width / 2), layer, 6,
             name, clearance=.6 if layer in (0, 5) else .5, connect=connect)


def breakout_copper(board, contract):
    relocate_legend(board, {
        ('POWER PINS ONLY,', 50.2, 14.65): (10.8, 1.35),
        ('NO STOCK 4-WIRE LEADS', 51.2, 16.15): (10.8, 2.70),
        ('POWER PINS ONLY,', 53.0, 53.2): (10.8, 66.25),
        ('NO STOCK 4-WIRE LEADS', 53.0, 54.45): (10.8, 67.60),
        ('LIT =', 59.5, 17.9): (51.45, 14.35), ('FUSE OPEN', 59.5, 19.3): (51.45, 15.55),
        ('LIT =', 79.4, 15.3): (79.45, 16.1), ('FUSE', 79.4, 16.6): (79.45, 17.45),
        ('OPEN', 79.4, 17.9): (79.45, 18.8),
        ('LIT =', 38.95, 44.2): (39.6, 50.0), ('FUSE', 38.95, 45.45): (39.6, 51.45),
        ('OPEN', 38.95, 46.7): (39.6, 52.9),
        ('LIT =', 60.58, 49.7): (56.9, 51.9), ('FUSE OPEN', 60.58, 51.1): (55.85, 53.0),
    })
    for legend in list(board.GetDrawings()):
        if not isinstance(legend, pcb.PCB_TEXT) or legend.GetText() != 'FUSE OPEN':
            continue
        x, y = xy(legend.GetPosition())
        if (x, y) not in ((51.45, 15.55), (55.85, 53.0)):
            continue
        last = legend.Duplicate()
        last.SetText('OPEN')
        last.SetPosition(vec(x, y + 1.2))
        board.Add(last)
        legend.SetText('FUSE')
    for ref, place in (('J_LIMB_XT30_2P2_2', (62.2, 13.55)),
                       ('J_LIMB_XT30_2P2_5', (47.6, 54.2))):
        plug = board.FindFootprintByReference(ref)
        pole = next(item for item in plug.GraphicalItems() if isinstance(item, pcb.PCB_TEXT)
                    and item.GetText() == '+' and item.GetLayer() == pcb.F_SilkS)
        pole.SetPosition(vec(*place))
    shift = {'PWR_GND': {(64.5, 51.0): (65.0, 52.4)},
             'VBUS_MOTOR': {(69.0, 24.0): (69.3, 24.0), (69.0, 28.5): (69.8, 28.8)}}
    led5 = []
    for t in list(board.GetTracks()):
        net = t.GetNetname()
        if net == 'FLED_X30_4':
            if {(40.88, 46.3575), (39.75, 46.3575), (39.75, 44.48)}.intersection(
                    xy(p) for p in (t.GetStart(), t.GetEnd())) or (
                        t.GetLayer() == pcb.B_Cu and (43.83, 40.4) in (xy(t.GetStart()), xy(t.GetEnd()))):
                board.RemoveNative(t)
        elif isinstance(t, pcb.PCB_VIA):
            if end := shift.get(net, {}).get(xy(t.GetPosition())):
                t.SetPosition(vec(*end))
        elif net in ('FLED_X30_3', 'FLED_X30_5'):
            if net == 'FLED_X30_5':
                led5.append(tuple((x + .5, y) for x, y in (xy(t.GetStart()), xy(t.GetEnd()))))
            board.RemoveNative(t)
    for fp in board.GetFootprints():
        if fp.GetReference().startswith(('C_OUT_', 'C_BRK_BULK_2')):
            for pad in fp.Pads():
                pad.SetLocalThermalSpokeWidthOverride(nm(.50))
                pad.SetThermalGap(nm(.35))
        if fp.GetReference() in ('R_FUSE_X30_3', 'R_FUSE_X30_5'):
            next(p for p in fp.Pads() if p.GetNumber() == '1').SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)

    c = Copper(contract, board)
    led3 = c.at('LED_FUSE_X30_3', '2')
    diode3 = c.at('D_FUSE_X30_3', '1')
    res3 = c.at('R_FUSE_X30_3', '2')
    c.track('FLED_X30_3', 0, [res3, (65.9, res3[1]), (65.9, led3[1]), led3], .3)
    c.track('FLED_X30_3', 0, [(65.9, led3[1]), (65.9, diode3[1]), diode3], .3)
    for start, end in led5:
        c.track('FLED_X30_5', 0, [start, end], .3)
    c.track('FLED_X30_4', 0, [c.at('LED_FUSE_X30_4', '2'), (43.94, 45.24), (44.5, 45.8)], .3)
    c.via('FLED_X30_4', (44.5, 45.8))
    c.track('FLED_X30_4', 5, [(43.83, 40.4), (44.5, 41.07), (44.5, 45.8)], .3)

    # Place the cap escapes on separate inner planes so neither branch
    # steals a section of the front or rear fuse-to-connector path.
    branch_zone(board, 'VBUS_X30_1', 1,
                ((36.5, 12.23), (35.25, 10.98), (35.25, 3.75), (62.25, 3.75),
                 (62.25, 8.1), (63.25, 9.1), c.at('C_OUT_1', '1')),
                2.2, 'D88 outlet 1 reservoir branch')
    branch_zone(board, 'VBUS_X30_2', 3,
                ((60, 12.23), (62.2, 10.03), (65.2, 10.03), (70.65, 15.48), c.at('C_OUT_2', '1')),
                2.2, 'D88 outlet 2 reservoir branch')
    far_run = LineString(((85.83, 25.25), (81.2, 20.62), (81.2, 16.9),
                          (83.5, 14.6), (83.5, 12.23))).buffer(1.7)
    cap_tap = LineString((c.at('C_OUT_3', '1'), (81.2, 18.35))).buffer(1.0)
    add_zone(board, 'VBUS_X30_3', far_run.union(cap_tap), 3, 6, 'D88 outlet 3 bypass west of H_BRK_3')
    branch_zone(board, 'VBUS_X30_5', 1,
                ((48.83, 43.75), (52, 46.92), (59.5, 46.92), c.at('C_OUT_5', '1')),
                2.2, 'D88 outlet 5 reservoir branch')

    # The moved indicator remains visible beside its fuse. Its voltage
    # taps are pours, and the three junctions keep their 0.30 mm track.
    c.via('VBUS_X30_3', (68.8, 33.85), .8)
    branch_zone(board, 'VBUS_X30_3', 0,
                (c.at('LED_FUSE_X30_3', '1'), (68.8, 33.85), c.at('D_FUSE_X30_3','2')),
                1.5, 'Outlet 3 indicator positive')
    branch_zone(board, 'VBUS_X30_3', 2,
                ((68.8, 33.85), (72.4, 34.25), (81.0, 34.25), (85.83, 29.42), (85.83, 28.65)),
                1.55, 'Outlet 3 indicator spur')
    branch_zone(board, 'VBUS_MOTOR', 0, (c.at('R_FUSE_X30_3','1'), (66.85, 22.80), (65.9, 24.0)),
                1.45, 'Outlet 3 indicator supply')
    branch_zone(board, 'VBUS_MOTOR', 0, (c.at('R_FUSE_X30_5','1'), (60.35, 46.55), (60.35, 45.0)),
                1.45, 'Outlet 5 indicator supply')
    branch_zone(board, 'VBUS_X30_5', 0, (c.at('D_FUSE_X30_5','2'), c.at('LED_FUSE_X30_5','1'), (51.25, 47.35)),
                1.45, 'Outlet 5 indicator positive')
    c.via('PWR_GND', (68.35, 19.9), .8)
    branch_zone(board, 'PWR_GND', 0, (c.at('C_OUT_2', '2'), (66.3, 18.45), (65.9, 17.5)),
                3.0, 'Outlet 2 capacitor return', thermal=True)
    branch_zone(board, 'VBUS_X30_4', 0, (c.at('LED_FUSE_X30_4', '1'), (41.55, 44.0625), (40.35, 44.0625)),
                1.55, 'Outlet 4 indicator supply')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('target', type=Path)
    parser.add_argument('--contract', type=Path, required=True)
    args = parser.parse_args()
    contract = Contract(args.contract)
    placement = {'pdn': CORE, 'breakout6': BREAKOUT}[contract.name]
    board = prepare(args.source, contract, placement, args.target)
    if contract.name == 'pdn':
        core_copper(board, contract)
    else:
        breakout_copper(board, contract)
    fill(board)
    if not pcb.SaveBoard(str(args.target), board):
        raise OSError(f'Could not save {args.target}')


if __name__ == '__main__':
    main()
