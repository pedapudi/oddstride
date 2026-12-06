"""Fit the momentary power button and independent AUX feed switch."""
import argparse
from pathlib import Path

from common import Contract, LAYERS, pcb, shape, vec
from finish_pdn import Copper, fill, landings, layers, trace_shape, xy
from copper import add_zone
from gen import schematic
from shapely.geometry import Point, Polygon, box
from soft_adopt import update_parts


POSITIONS = {
    'U_BTN_LDO': (40.48, 84.5, 90),
    'R_BTN_LDO_H': (44.0, 84.9, 180),
    'R_BTN_LDO_L': (44.05, 86.65, 0),
    'C_BTN_LDO_IN': (43.30, 81.87, 90),
    'C_BTN_LDO_OUT': (40.3, 89.25, 0),
    'U_OFF_CMP': (63.6, 84.75, 0),
    'U_BTN_POR': (97.34, 69.2, 0),
    'U_BTN_LATCH': (51.0, 85.40, 90),
    'C_BTN_LATCH': (56.45, 87.2, 90),
    'R_BTN_CLR': (44.2, 88.95, 0),
    'R_BTN_PB': (70.25, 82.9, 0),
    'R_BTN_CLK': (57.35, 84.73, 0),
    'C_OFF_BYP': (66.42, 88.48, 0),
    'R_BTN_PIN_H': (59.6, 82.5, 90),
    'R_BTN_PIN_L': (62.15, 81.85, 0),
    'R_BTN_T_H': (67.9, 82.4, 90),
    'R_BTN_T_L': (67.9, 85.65, 90),
    'R_BTN_T_HYS': (72.12, 80.9, 0),
    'R_BTN_T': (58.75, 88.55, 0),
    'R_BTN_T_FINE': (72.95, 76.15, 0),
    'C_BTN_T': (62.55, 88.0, 0),
    'C_BTN_T2': (69.0, 75.95, 0),
    'C_BTN_DEBOUNCE': (65.2, 81.65, 0),
    'R_BTN_RESET': (72.0, 78.8, 0),
    'Q_OFF_SENSE': (68.5, 78.65, 0),
    'R_OFF_P6': (73.3, 83.25, 0),
    'Q_BTN_EN': (116.4, 77.52, 90),
    'U_AUX_SWITCH': (87.25, 72.35, 0),
    'Q_AUX_SWITCH': (94.7, 74.75, 90),
    'R_AUX_SH': (91.2, 68.3, 0),
    'R_AUX_PROG_L': (85.83, 68.72, 90),
    'R_AUX_PROG_H': (86.38, 65.1, 90),
    'R_AUX_SLEW': (90.75, 76.0, 90),
    'R_AUX_SW_GATE': (98.45, 73.0, 90),
    'C_AUX_SLEW': (87.8, 77.28, 0),
    'C_AUX_SW_TIMER': (85.45, 75.1, 0),
    'C_AUX_SW_IN': (92.4, 64.3, 90),
    'D_AUX_OUT': (104.65, 83.35, 90),
}

GND = 'PWR_GND'
AUX = 'VBAT_AUX'
SWITCHED = 'AUX_SWITCHED'
DRAIN = 'VBAT_AUX_DRAIN'


def changed_pad(track, layer, net, polygon):
    return track.GetNetname() == net and layer in layers(track) and any(
        polygon.covers(Point(xy(end))) for end in (track.GetStart(), track.GetEnd()))


def remove_old_copper(board, contract, old_pads, new_pads):
    """Keep the button trunk, P6 and the reclaimed comparator channel."""
    keep_local = {'OFF_REQ_N', 'OFF_AUX_HOLD_N', 'MASTER_CONTACT', 'AUX_EN'}
    aux_start = (96.15, 71.32)
    for track in list(board.GetTracks()):
        net = track.GetNetname()
        ends = {xy(track.GetStart()), xy(track.GetEnd())}
        if track.Type() == pcb.PCB_VIA_T and net in {
            'VBAT_RAW', 'VBAT_PROT', 'HS_DRAIN_NODE', 'VBUS_MOTOR', GND
        }:
            # These barrels belong to the fitted current and return paths.
            # Keep their net even when a trial pad overlaps a barrel. The
            # collision must appear in DRC and the placement has to move.
            track.SetIsFree(True)
            continue
        if net == 'MASTER_CONTACT':
            if any(x < 60 or (x > 83 and y < 86.8) for x, y in ends):
                board.RemoveNative(track)
            else:
                track.SetNet(board.FindNet('BUTTON_N'))
        elif net == 'OFF_AUX_HOLD_N':
            if aux_start in ends or (117.75, 79.1) in ends:
                board.RemoveNative(track)
            else:
                track.SetNet(board.FindNet('BTN_RUN'))
        elif net == 'OFF_REQ_N' and all(y < 76.27 for _, y in ends):
            board.RemoveNative(track)
        elif net == GND and (52.0, 113.2) in ends:
            board.RemoveNative(track)
        elif net not in contract.nets and net:
            board.RemoveNative(track)
        elif net == 'AUX_EN' and any(x < 90.5 for x, y in ends):
            board.RemoveNative(track)
        elif net not in keep_local and any(changed_pad(track, layer, n, poly)
                                           for layer, n, poly, _ in old_pads):
            board.RemoveNative(track)
        elif any(n != net and layer in layers(track) and poly.distance(trace_shape(track)) < .205
                 for layer, n, poly, _ in new_pads):
            board.RemoveNative(track)


def power_copper(board):
    for zone in list(board.Zones()):
        if zone.GetNetname() != 'VBAT_PROT' or zone.GetIsRuleArea():
            continue
        outline = shape(zone.Outline())
        if not outline.intersects(box(92, 77.5, 101, 85)):
            continue
        if zone.GetAssignedPriority() == 10:
            zone.SetNet(board.FindNet(SWITCHED))
        else:
            # Keep the protected bulk reservoir fed on the east of the clip.
            clipped = outline.difference(box(88.4, 69.4, 101.45, 88.0))
            if clipped.is_empty:
                board.RemoveNative(zone)
            elif not clipped.equals(outline):
                n = zone.GetAssignedPriority()
                layer = LAYERS.index(zone.GetLayer())
                name = zone.GetZoneName()
                board.RemoveNative(zone)
                add_zone(board, 'VBAT_PROT', clipped, layer, n, name)
    switched = Polygon(((91.4, 76.35), (97.6, 76.35), (100.6, 79.5),
                        (100.6, 85.7), (93.95, 85.7), (91.4, 82.8)))
    drain = Polygon(((92.2, 66.35), (95.1, 66.35), (97.45, 70.0),
                     (97.45, 74.0), (91.8, 74.0), (90.95, 70.2)))
    supply = Polygon(((83.8, 62.4), (89.4, 63.6), (89.4, 70.3),
                      (84.8, 70.3), (81.5, 67.2)))
    for layer in (0, 3, 5):
        add_zone(board, SWITCHED, switched, layer, 7, 'D91 switched feed to fuse input')
        add_zone(board, DRAIN, drain, layer, 8, 'D91 sense resistor to AUX switch')
        add_zone(board, 'VBAT_PROT', supply, layer, 6, 'D91 protected fuse supply tap')


def local_routes(board, contract):
    c = Copper(contract, board)
    misses = []

    def point(item):
        return c.at(*item.split('.')) if isinstance(item, str) else item

    def track(net, layer, *vertices, width=None):
        try:
            c.track(net, layer, [point(v) for v in vertices], width)
        except ValueError as failure:
            misses.append(str(failure))

    def drop(pad, at, *bends):
        ref, number = pad.split('.')
        try:
            c.stub(ref, number, at, bends)
        except ValueError as failure:
            misses.append(str(failure))

    # Keep the original ideal-diode gate trunk. Cross the button cluster
    # below its pad escapes, with the ground reference on In3.Cu.
    drop('R_ID_G1.1', (45.52, 84.02))
    drop('R_ID_G2.1', (57.05, 83.9))
    track('ID_GATE', 2, (45.52, 84.02), (56.93, 84.02), (57.05, 83.9))

    # Standby regulator and the latch. The exposed pad joins the local ground.
    track('BTN_5V', 0, 'U_BTN_LDO.1', (39.505, 87.77),
          (38.825, 88.45), 'C_BTN_LDO_OUT.1')
    drop('R_BTN_LDO_H.1', (45.59, 84.89))
    drop('C_BTN_LDO_OUT.1', (38.07, 88.65))
    drop('U_BTN_LDO.2', (40.16, 87.79))
    drop('R_BTN_LDO_H.2', (42.42, 84.9))
    drop('R_BTN_LDO_L.1', (43.23, 87.41))
    track('BTN_FB', 4, (40.16, 87.79), (42.85, 87.79), (43.23, 87.41),
          (43.23, 85.71), (42.42, 84.9))
    track('VBAT_PROT', 0, 'U_BTN_LDO.5', (41.455, 81.36),
          (39.505, 81.36), 'U_BTN_LDO.8')
    track('VBAT_PROT', 0, 'C_BTN_LDO_IN.1', (41.925, 82.82), 'U_BTN_LDO.5')
    drop('U_BTN_LDO.8', (39.50, 81.27))
    track('PWR_GND', 0, 'U_BTN_LDO.4', (41.455, 85.475), 'U_BTN_LDO.9')
    drop('U_BTN_LDO.4', (41.46, 87.75))
    drop('U_BTN_LDO.9', (40.6, 84.45))
    drop('C_BTN_LDO_OUT.2', (42.5, 89.54))
    drop('C_BTN_LDO_IN.2', (43.29, 79.88))
    track('PWR_GND', 0, 'U_BTN_LATCH.13', 'U_BTN_LATCH.12', 'U_BTN_LATCH.11')
    drop('U_BTN_LATCH.12', (49.73, 83.92))
    drop('U_BTN_LATCH.7', (54.81, 86.75))
    track('BTN_5V', 0, 'U_BTN_LATCH.14', (47.19, 81.94), (52.27, 81.94), 'U_BTN_LATCH.10')
    drop('U_BTN_LATCH.14', (47.19, 83.95))
    track('BTN_5V', 0, 'U_BTN_LATCH.2', (48.46, 86.68), (51, 86.68), 'U_BTN_LATCH.4')
    drop('U_BTN_LATCH.2', (48.46, 88.96))
    drop('C_BTN_LATCH.1', (56.4, 88.93))
    drop('C_BTN_LATCH.2', (55.92, 85.64))
    drop('U_BTN_POR.3', (98.61, 69.18))
    drop('U_BTN_POR.1', (95.64, 68.28))
    drop('U_BTN_POR.2', (95.64, 70.18))
    drop('R_BTN_CLR.1', (42.45, 89.1))
    track('BTN_CLR_N', 0, 'R_BTN_CLR.2', (46.115, 88.95), 'U_BTN_LATCH.1')
    drop('U_BTN_LATCH.1', (47.19, 86.8))
    drop('U_BTN_LATCH.3', (49.73, 88.94))
    drop('U_BTN_LATCH.5', (52.27, 88.94))

    # Comparator inputs escape to their own pads. The timer ramp and feedback
    # stay local to the comparator and avoid the motor switching nodes.
    track('BTN_SENSE', 0, 'R_BTN_PIN_H.2', 'R_BTN_PIN_L.1')
    track('BTN_SENSE', 0, 'R_BTN_PIN_L.1', (61.325, 82.49),
          (60.58, 83.235), (60.58, 84.425), 'U_OFF_CMP.2')
    drop('R_BTN_PIN_H.1', (59.57, 84.13))
    drop('R_BTN_PIN_L.2', (63.56, 82.29))
    track('BTN_CLK', 0, 'U_OFF_CMP.1', (60.14, 83.775), (59.185, 84.73), 'R_BTN_CLK.2')
    drop('R_BTN_CLK.2', (58.17, 83.78))
    drop('R_BTN_CLK.1', (56.53, 85.65))
    drop('R_BTN_T.1', (57.92, 89.3))
    track('BTN_CLK', 4, (49.73, 88.94), (57.56, 88.94), (57.92, 89.3))
    track('BTN_CLK', 4, (57.92, 89.3), (58.17, 89.05), (58.17, 83.78))
    track('BTN_RC', 0, 'R_BTN_T.2', (60.525, 88.55), 'C_BTN_T.1')
    drop('C_BTN_T.1', (60.15, 87.50))
    drop('C_BTN_T.2', (64.75, 88.77))
    drop('C_OFF_BYP.1', (57.45, 86.28))
    drop('C_OFF_BYP.2', (59.48, 87.07))
    drop('U_OFF_CMP.4', (60.5, 85.78))
    drop('U_OFF_CMP.3', (60.17, 85.0))
    drop('U_OFF_CMP.6', (66.58, 85.1))
    drop('U_OFF_CMP.7', (66.57, 84.18))
    drop('U_OFF_CMP.8', (66.62, 83.42))
    track('BTN_TRIP', 0, 'U_OFF_CMP.5', (67.15, 85.725), 'R_BTN_T_L.1')
    drop('R_BTN_T_L.1', (67.9, 87.36))
    drop('R_BTN_T_L.2', (68.64, 84.45))
    drop('R_BTN_T_H.1', (68.05, 84.05))
    drop('R_BTN_T_H.2', (67.1, 81.25))
    track('BTN_RC', 2, (60.15, 87.50), (61.98, 87.50), (64.38, 85.1), (66.58, 85.1))
    track('BTN_TRIP', 1, (60.17, 85.0), (62.53, 87.36), (67.9, 87.36))
    track('BTN_TRIP', 1, (67.9, 87.36), (67.1, 86.56), (67.1, 81.25))
    track('BTN_TRIP', 0, 'R_BTN_T_HYS.2', (71.75, 82.095), (68.42, 82.095), 'R_BTN_T_H.2')
    drop('R_BTN_T_HYS.1', (71.24, 81.65))
    drop('R_BTN_PB.1', (69.42, 83.66))
    drop('R_BTN_PB.2', (71.07, 82.12))
    drop('Q_OFF_SENSE.1', (66.85, 77.55))
    drop('Q_OFF_SENSE.2', (66.78, 78.55))
    drop('Q_OFF_SENSE.4', (69.67, 80.06))
    drop('Q_OFF_SENSE.5', (70.19, 78.69))
    drop('Q_OFF_SENSE.6', (69.39, 77.18))
    drop('Q_OFF_SENSE.3', (66.84, 79.58))
    drop('R_BTN_RESET.1', (71.17, 77.93))
    track('BTN_RESET', 0, 'R_BTN_RESET.2', (72.825, 78.15), (72.3, 77.625),
          (70.5, 77.625), (69.5, 76.625), (67.95, 76.625), (66.84, 77.735), (66.84, 79.58))
    drop('R_OFF_P6.1', (72.48, 82.41))
    drop('R_OFF_P6.2', (74.2, 82.36))
    track('OFF_REQ_N', 5, (69.39, 77.18), (70.95, 77.18), (74.2, 80.43), (74.2, 82.36),
          (83.52, 82.36), (87.48, 78.4))

    # The fuse is downstream of the switched source and stays in its cradle.
    track('AUX_FEED_TIMER', 0, 'U_AUX_SWITCH.4', (84.02, 72.85),
          (84.02, 74.445), 'C_AUX_SW_TIMER.1')
    drop('U_AUX_SWITCH.5', (84.32, 73.57))
    drop('U_AUX_SWITCH.1', (84.23, 70.96))
    drop('U_AUX_SWITCH.2', (84.17, 71.67))
    drop('U_AUX_SWITCH.3', (83.84, 72.25))
    drop('C_AUX_SW_TIMER.2', (86.72, 75.82))
    drop('R_AUX_PROG_L.1', (85.83, 70.36))
    drop('R_AUX_PROG_L.2', (85.0, 67.90))
    drop('R_AUX_PROG_H.1', (87.16, 65.73))
    drop('R_AUX_PROG_H.2', (86.42, 63.33))
    track('AUX_FEED_PROG', 2, (83.84, 72.25), (85.73, 70.36), (85.83, 70.36),
          (85.83, 63.92), (86.42, 63.33))
    track('AUX_FEED_REF', 1, (84.17, 71.67), (86.70, 69.14), (86.70, 66.19), (87.16, 65.73))
    drop('C_AUX_SLEW.2', (89.26, 78.21))
    track('AUX_FEED_SLEW', 0, 'C_AUX_SLEW.1', (86.85, 76.37),
          (88.045, 75.175), 'R_AUX_SLEW.2')
    drop('R_AUX_SLEW.1', (90.76, 77.66))
    drop('U_AUX_SWITCH.8', (90.47, 72.30))
    drop('U_AUX_SWITCH.6', (90.02, 74.18), (90.02, 73.35))
    drop('U_AUX_SWITCH.7', (91.13, 72.96), (90.93, 72.85))
    drop('U_AUX_SWITCH.9', (90.67, 71.55), (90.37, 71.85))
    drop('R_AUX_SW_GATE.1', (98.46, 74.78))
    track('AUX_FEED_GATE', 0, 'R_AUX_SW_GATE.2', (97.83, 72.795),
          (97.83, 76.425), 'Q_AUX_SWITCH.4')
    track('AUX_FEED_DRIVE', 4, (90.47, 72.30), (90.47, 77.37), (90.76, 77.66),
          (95.58, 77.66), (98.46, 74.78))
    drop('Q_BTN_EN.3', (116.4, 75.6))
    drop('Q_OFF_HOLD.1', (111.2, 79.15))
    track('OFF_HOLD_GATE', 2, (116.4, 75.6), (114.75, 75.6), (111.2, 79.15))
    drop('Q_BTN_EN.1', (115.13, 79.17))
    track('BTN_RUN', 3, (116.0, 77.35), (115.13, 78.22), (115.13, 79.17))
    for failure in misses:
        print(failure)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('target', type=Path)
    parser.add_argument('--contract', type=Path, required=True)
    args = parser.parse_args()
    contract = Contract(args.contract)
    contract.out = args.target.resolve().parent
    board = pcb.LoadBoard(str(args.source))
    old = {fp.GetReference(): fp for fp in board.GetFootprints()}
    old_pads = list(landings(fp for ref, fp in old.items() if ref not in contract.byref or ref in POSITIONS))
    board.RemoveNative(old['U_OFF_CMP'])
    root, symbols = schematic(contract)
    update_parts(board, contract, POSITIONS, root, symbols, contract.nc_names)
    for fp in board.GetFootprints():
        if fp.GetReference() in POSITIONS:
            x, y, r = POSITIONS[fp.GetReference()]
            fp.SetPosition(vec(x, y))
            fp.SetOrientationDegrees(r)
    new = {fp.GetReference(): fp for fp in board.GetFootprints()}
    new_pads = list(landings(fp for ref, fp in new.items() if ref in POSITIONS))
    remove_old_copper(board, contract, old_pads, new_pads)
    power_copper(board)
    local_routes(board, contract)
    fill(board)
    if not pcb.SaveBoard(str(args.target), board):
        raise OSError(args.target)


if __name__ == '__main__':
    main()
