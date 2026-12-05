#!/usr/bin/env python3
"""Apply the motor-core hardware, current-path and footprint review changes."""
import argparse
import csv
import json
from pathlib import Path
from shutil import copyfile

from shapely.geometry import Point, box

from copper import ALL, add_rule_area, add_zone
from finish_pdn import Copper, E, LAYERS, fill, pad_shape, pcb, shape, trace_shape, vec, xy
from common import Contract, dump, nm
from repair_trial import remove_tracks


def footprints(board):
    return {fp.GetReference(): fp for fp in board.GetFootprints()}


def replace_footprint(contract, board, ref):
    old = footprints(board)[ref]
    new = contract.footprint(contract.byref[ref])
    new.SetPosition(old.GetPosition())
    new.SetOrientationDegrees(old.GetOrientationDegrees())
    new.SetPath(old.GetPath())
    new.Reference().SetVisible(old.Reference().IsVisible())
    new.Value().SetVisible(old.Value().IsVisible())
    pads = {pad.GetNumber(): pad for pad in old.Pads()}
    board.RemoveNative(old)
    board.Add(new)
    for pad in new.Pads():
        previous = pads[pad.GetNumber()]
        pad.SetNet(board.FindNet(previous.GetNetname()))
        pad.SetPinFunction(previous.GetPinFunction())
        pad.SetPinType(previous.GetPinType())
        pad.SetLocalZoneConnection(previous.GetLocalZoneConnection())
    return new


def shunt(contract, board):
    new = replace_footprint(contract, board, 'R_SHUNT')
    sense = [pad for pad in new.Pads() if pad.GetNumber() in ('2', '3')]
    for pad in sense:
        # Clear only the stitch barrels in the new terminal notch. The
        # remaining field stays on the current lands on both ends.
        band = pad_shape(pad).buffer(.22)
        for item in list(board.GetTracks()):
            if isinstance(item, pcb.PCB_VIA) and item.GetNetname() in ('VBAT_PROT', 'HS_DRAIN_NODE') and band.intersects(trace_shape(item)):
                board.RemoveNative(item)
    copper = Copper(contract, board)
    for pad in sense:
        net = pad.GetNetname()
        positive = pad.GetNumber() == '2'
        old = [(52.8, 64.25), (52.8, 66.3)] if positive else [(52.8, 55.95), (52.8, 53.9)]
        old_branch = [(52.4, 65.5), (51.4, 65.5)] if positive else [(52.4, 54.6), (52.35, 54.55)]
        remove_tracks(board, net, pcb.F_Cu, [old, old_branch])
        x, y = xy(pad.GetPosition())
        fanout = [(52.35, 65.5), (52.35, 65.85), old[1]] if positive else [(52.35, 54.55), (52.35, 54.35), old[1]]
        copper.track(net, 0, [(x, y), (52.35, y), *fanout], width=.20)
        if positive:
            copper.track(net, 0, [(52.35, 65.5), (51.4, 65.5)], width=.20)


def bulk(contract, board):
    # The two 1 oz strips pass behind the AUX clips. The upper stitches
    # join the continuous three-layer VBAT_PROT branch at its east end.
    supply = box(97.5, 73.0, 104.5, 112.5)
    for layer in (1, 4):
        add_zone(board, 'VBAT_PROT', supply, layer, 5, 'Protected bulk feed')
    # Carry the branch around the top-layer capacitor bank and the
    # south-east clamp ring. Leave In1 for the main return.
    add_zone(board, 'VBAT_PROT', box(66.75, 62.75, 91.2, 70.75), 4, 5, 'Protected feed around clamp')
    copper = Copper(contract, board)
    for y in (75.0, 76.5):
        for x in (98.5, 100.0, 101.5, 103.0):
            copper.via('VBAT_PROT', (x, y))
    for pad in copper.footprints['C_PROT_BULK'].Pads():
        pad.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)


def temperature_sensor(contract, board):
    sensor = footprints(board)['U_PDN_TEMP']
    old_escapes = {
        '+5V_PRI': [[(35.5, 48.1), (35.5, 48.55)]],
        'FAULT_N': [[(36.9, 50.9), (36.9, 50.35)], [(36.9, 50.35), (36.4, 49.85)]],
        'PDN_PRI_I2C_SDA': [[(35.5, 52.4), (34.2, 53.7)]],
        'PDN_PRI_I2C_SCL': [[(36.35, 52.4), (36.35, 53.7)], [(36.35, 53.7), (36.4, 53.75)]],
        'PWR_GND': [[(37.75, 51.4), (38.35, 51.4)], [(36.45, 46.6), (36.8, 46.25)],
                    [(37.45, 46.6), (36.8, 45.95)], [(36.8, 46.6), (36.8, 43.65)]],
    }
    for net, segments in old_escapes.items():
        remove_tracks(board, net, pcb.F_Cu, segments)
    sensor.SetPosition(vec(40.55, 48.35))
    ground = box(36.45, 44.6, 43.1, 51.95)
    remove_vias(board, ground, {'HS_DRAIN_NODE'})
    for layer in (0, 2):
        add_zone(board, 'PWR_GND', ground, layer, 12, 'TMP1075 thermal ground')
    copper = Copper(contract, board)
    routes = (
        (1, 4, (39.45, 51.35), [(38.65, 52.15), (35.75, 52.15), (34.2, 53.7)]),
        (2, 2, (40.225, 49.25), [(40.225, 50.15), (39.725, 50.65), (37.75, 50.65), (36.4, 52.0), (36.4, 53.75)]),
        (3, 1, (40.90, 48.55), [(37.7, 48.55), (36.4, 49.85)]),
    )
    copper.track('+5V_PRI', 0, [(35.5, 48.55), (37.2625, 48.55), copper.at('U_PDN_TEMP', 8)])
    for pin, layer, drop, continuation in routes:
        pad = copper.pad('U_PDN_TEMP', pin)
        net = pad.GetNetname()
        copper.via(net, drop)
        copper.track(net, 0, [xy(pad.GetPosition()), drop])
        copper.track(net, layer, [drop, *continuation])
    for point in ((42.15, 49.8), (42.15, 50.8), (41.55, 51.6), (42.50, 51.6),
                  (41.25, 45.15), (42.25, 45.15)):
        copper.via('PWR_GND', point)


def precharge(contract, board):
    fps = footprints(board)
    fps['C_PE_YCAP'].SetPosition(vec(85.4, 26.4))
    fps['R_PCH_G'].SetPosition(vec(91.0, 26.9))
    fps['C_PROT_HF'].SetPosition(vec(83.8, 65.0))
    fps['C_PROT_HF'].SetOrientationDegrees(-90)
    fps['TP_VBAT_PROT'].SetPosition(vec(83.6, 71.7))
    # Face both resistor rows toward the middle drain bus. Their outside
    # terminals join the protected rail on the inner layers and the south pour.
    for index, (x, y, angle) in enumerate(((88.15, 41.25, -90), (95.70, 41.25, -90),
                                         (88.65, 66.0, 90), (96.20, 66.0, 90)), start=1):
        fp = fps[f'R_PCH_{index}']
        fp.SetPosition(vec(x, y))
        fp.SetOrientationDegrees(angle)
        for pad in fp.Pads():
            pad.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
    fps['Q_PCH'].SetPosition(vec(78.73, 42.9))
    old_escape = box(94.0, 25.5, 104.2, 28.0)
    for track in list(board.GetTracks()):
        net = track.GetNetname()
        if net in ('PCH_GATE_Q', 'PCH_DRAIN') or (net == 'VBUS_MOTOR' and old_escape.covers(trace_shape(track))):
            board.RemoveNative(track)
    for zone in list(board.Zones()):
        if not zone.GetIsRuleArea() and zone.GetNetname() == 'PCH_DRAIN':
            board.RemoveNative(zone)
    drain = box(74.9, 36.5, 85.7, 51.5).union(box(81.25, 41.0, 103.9, 57.7))
    add_zone(board, 'PCH_DRAIN', drain, 0, 5, 'Precharge drain bus')
    # Only the north pair needs this feed. It joins VBAT_PROT on the
    # existing In3 power layer and leaves In1/In4 for the motor return.
    feed = box(88.25, 30.5, 97.05, 66.5).union(box(86.8, 28.0, 98.15, 34.0))
    add_zone(board, 'VBAT_PROT', feed, 3, 4, 'Precharge protected feed')
    remove_tracks(board, 'PCH_GATE', pcb.F_Cu, [[(67.2, 59.3), (90.65, 35.85)], [(90.65, 35.85), (90.65, 30.15)]])
    remove_tracks(board, '+5V_PRI', pcb.In2_Cu, [[(71.3, 61.05), (89.0, 78.75)]])
    remove_tracks(board, 'PWR_GND', pcb.F_Cu, [[(84.5, 30.2), (84.25, 30.2)], [(84.25, 30.2), (84.0, 30.45)],
                  [(85.7, 64.05), (86.5, 64.05)], [(85.0, 64.05), (86.5, 64.05)]])
    remove_tracks(board, 'CHASSIS_PE', pcb.F_Cu, [[(84.5, 27.25), (83.4, 27.25)]])
    remove_tracks(board, 'VBAT_PROT', pcb.F_Cu, [[(84.1, 69.65), (83.2, 69.65)], [(84.5, 65.45), (83.05, 64.0)]])
    copper = Copper(contract, board)
    gate = copper.at('Q_PCH', 1)
    old = copper.at('R_PCH_G', 2)
    # Bring the gate under the north resistor leg rather than between its
    # plated hole and the chassis bypass land on the top layer.
    copper.via('PCH_GATE_Q', (90.0, 24.9))
    copper.via('PCH_GATE_Q', (82.85, 33.6))
    copper.track('PCH_GATE_Q', 0, [old, (90.0, 24.9)])
    copper.track('PCH_GATE_Q', 1, [(90.0, 24.9), (87.05, 24.9), (86.2, 25.75),
                                    (86.2, 30.65), (83.25, 33.6), (82.85, 33.6)])
    copper.track('PCH_GATE_Q', 0, [(82.85, 33.6), gate])
    copper.via('PCH_GATE', (88.85, 59.3))
    copper.via('PCH_GATE', (91.0, 28.95))
    copper.track('PCH_GATE', 0, [(67.2, 59.3), (88.85, 59.3)])
    copper.track('PCH_GATE', 2, [(88.85, 59.3), (91.0, 57.15), (91.0, 28.95)])
    copper.track('PCH_GATE', 0, [(91.0, 28.95), copper.at('R_PCH_G', 1)])
    copper.track('+5V_PRI', 2, [(71.3, 61.05), (86.25, 76.0), (86.25, 77.7), (87.3, 78.75), (89.0, 78.75)])
    copper.track('CHASSIS_PE', 0, [copper.at('C_PE_YCAP', 2), (84.2, 24.925), (83.4, 25.725), (83.4, 27.25)])
    copper.track('PWR_GND', 0, [copper.at('C_PE_YCAP', 1), (84.5, 27.875), (84.5, 29.95), (84, 30.45)])
    copper.track('PWR_GND', 0, [copper.at('C_PROT_HF', 2), (83.0, 66.5)])
    copper.track('VBAT_PROT', 0, [copper.at('C_PROT_HF', 1), (83.0, 64.0)])
    copper.track('VBAT_PROT', 0, [copper.at('TP_VBAT_PROT', 1), (83.6, 70.05), (83.0, 69.45)])
    for pin in (5, 2):
        copper.via('VBUS_MOTOR', (copper.at('Q_PCH', pin)[0], 34.45))
    for y, columns in ((59.75, (92.1, 94.9, 97.7, 100.5)),
                       (61.5, (89.3, 92.1, 94.9, 97.7, 100.5)),
                       (63.25, (89.3, 92.1, 94.9, 97.7, 100.5))):
        for x in columns:
            copper.via('VBAT_PROT', (x, y))


def lug_indicator(contract, board):
    fps = footprints(board)
    fps['LED_VBUS'].SetPosition(vec(109.10, 2.0))
    fps['TP_VBUS_MOTOR'].SetPosition(vec(104.3, 6.7))
    remove_tracks(board, 'LED_VBUS_A', pcb.F_Cu, [[(110.2875, 2.0), (110.3, 1.0)]])
    remove_tracks(board, 'PWR_GND', pcb.F_Cu, [[(108.7125, 2.0), (108.7, .75)]])
    remove_tracks(board, 'VBUS_MOTOR', pcb.F_Cu, [[(106.35, 7.35), (106.85, 6.85)]])
    copper = Copper(contract, board)
    copper.track('LED_VBUS_A', 0, [copper.at('LED_VBUS', 2), (110.3, 1.0)])
    copper.track('PWR_GND', 0, [copper.at('LED_VBUS', 1), (108.7, .75)])


def silk(contract, board):
    replace_footprint(contract, board, 'U_HOTSWAP')
    edits = {
        '58 V ONLY. LINK 20 A, BRAKE 30 A': ((81.5, 1.27), 1.50, 0),
        'BAT -': ((8.9, 53.4), 1.20, 0),
        'BRAKE R': ((8.5, 34.5), 1.20, 0),
        'CAN 5V': ((126.5, 67.0), .90, 0),
    }
    for item in board.GetDrawings():
        if isinstance(item, pcb.PCB_TEXT) and item.GetLayer() == pcb.F_SilkS and item.GetText() in edits:
            point, size, angle = edits[item.GetText()]
            item.SetPosition(vec(*point))
            item.SetTextSize(vec(size, size))
            item.SetTextAngleDegrees(angle)
    for label, point, size, angle in [('5 V', (102.8, 115.22), .85, 0), ('MASTER ON', (72.42, 111.20), .95, 90)]:
        item = pcb.PCB_TEXT(board)
        item.SetLayer(pcb.F_SilkS)
        item.SetText(label)
        item.SetPosition(vec(*point))
        item.SetTextSize(vec(size, size))
        item.SetTextThickness(nm(.15))
        item.SetTextAngleDegrees(angle)
        board.Add(item)


def stitch_hot_vias(contract, board):
    copper = Copper(contract, board)
    # The hot VBUS via is at the end of the six-layer band. Fill the
    # spaces between the last two existing pitch columns.
    for point in [(66.45, y) for y in (40.30, 41.30, 42.30, 43.30)] + [(65.45, 43.30)]:
        copper.via('VBUS_MOTOR', point)
    # Share the bulk-cap return barrel with nearby plane transitions.
    for point in ((97.5, 7.75), (99, 7.5), (100.5, 7.75),
                  (96.75, 6.65), (98.25, 6.55), (99.75, 6.55), (101.25, 6.65)):
        copper.via('PWR_GND', point)


def remove_vias(board, areas, nets=None):
    for via in list(board.GetTracks()):
        if isinstance(via, pcb.PCB_VIA) and (nets is None or via.GetNetname() in nets) and areas.intersects(trace_shape(via)):
            board.RemoveNative(via)


def mount_keepout(board, ref):
    footprint = footprints(board)[ref]
    # 4.61 mm polygon radius leaves >4.60 mm even at an inscribed chord.
    area = Point(xy(footprint.GetPosition())).buffer(4.61, quad_segs=32)
    remove_vias(board, area)
    add_rule_area(board, area, ALL, f'{ref} copper hardware clearance', tracks=True, vias=True, pour=True)


def heatsink_clearance(board, ref, radius):
    footprint = footprints(board)[ref]
    area = Point(xy(footprint.GetPosition())).buffer(radius + .01, quad_segs=32)
    remove_vias(board, area, {'VBAT_RAW', 'VBAT_PROT', 'VBUS_MOTOR', 'HS_DRAIN_NODE', 'BRAKE_DRAIN', 'BRAKE_POS', 'VBAT_AUX', 'PCH_DRAIN'})
    # The PE pads and their traces are explicit copper, so only planes are
    # excluded by this ring. Check the remaining live pads separately.
    construction = 'insulated fastener' if radius < 4.5 else 'power pour'
    add_rule_area(board, area, ALL, f'{ref} {construction} clearance', pour=True)


def heatsink_hardware(contract, board):
    # A 3 mm copper radius and insulating flat washer retain the 3.2 mm
    # drill and leave a full 1 mm radial gap beside the fixed chopper land.
    pad = next(iter(footprints(board)['H_HEATSINK_M3_1'].Pads()))
    pad.SetSize(vec(6.0, 6.0))
    heatsink_clearance(board, 'H_HEATSINK_M3_1', 4.02)
    for index in (2, 3):
        heatsink_clearance(board, f'H_HEATSINK_M3_{index}', 4.5)

    # The south-east insulated washer leaves the PE ring at r3.2. The
    # protected sense feed skirts the ring on the west in a two-layer pour.
    ref = 'H_HEATSINK_M3_4'
    hot_ring = Point(80.4, 76.65).buffer(4.24)
    for item in list(board.GetTracks()):
        if item.GetNetname() == 'VBAT_PROT' and not isinstance(item, pcb.PCB_VIA) and hot_ring.intersects(trace_shape(item)):
            board.RemoveNative(item)
    heatsink_clearance(board, ref, 4.22)
    for layer in (0, 5):
        add_zone(board, 'VBAT_PROT', box(73.75, 73.0, 79.45, 84.25), layer, 4, 'Protected sense feed west of clamp')
    copper = Copper(contract, board)
    copper.track('CHASSIS_PE', 2, [(31.1, 31.15), (30.87, 30.78)])
    copper.track('VBAT_PROT', 4, [(76.8, 88.1), (76.8, 83.85), (78.5, 82.15), (78.5, 81.75)])


def install(contract, candidate):
    board = pcb.LoadBoard(str(candidate))
    fps = footprints(board)
    positions = contract.out / 'positions.csv'
    with positions.open(newline='') as stream:
        rows = list(csv.DictReader(stream))
    if set(fps) != {r['ref'] for r in rows}:
        raise ValueError('Board and placement table must contain the same references')
    for row in rows:
        footprint = fps[row['ref']]
        point = xy(footprint.GetPosition())
        rotation = footprint.GetOrientationDegrees() % 360
        current = (float(row['x']), float(row['y']), float(row['rotation']) % 360)
        if any(abs(a - b) > .00001 for a, b in zip((*point, rotation), current)):
            row.update(x=str(point[0]), y=str(point[1]), rotation=str(rotation))
    with positions.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    for name in ('SHUNT_ASR5_KELVIN.kicad_mod', 'VSSOP-19_DGX0019A.kicad_mod'):
        copyfile(contract.src / 'lib.pretty' / name, contract.out / 'lib.pretty' / name)
    copyfile(candidate, contract.pcb)
    manifest = json.loads(contract.manifest.read_text())
    manifest['inputs'] = contract.input_hashes()
    dump(contract.manifest, manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path)
    operation = parser.add_mutually_exclusive_group(required=True)
    operation.add_argument('--out', type=Path)
    operation.add_argument('--install', type=Path)
    args = parser.parse_args()
    contract = Contract(E / 'pdn')
    if args.install:
        install(contract, args.install)
        return
    board = pcb.LoadBoard(str(args.base or contract.pcb))
    shunt(contract, board)
    bulk(contract, board)
    temperature_sensor(contract, board)
    precharge(contract, board)
    lug_indicator(contract, board)
    silk(contract, board)
    stitch_hot_vias(contract, board)
    fps = footprints(board)
    # M8 occupies the gap between the rotated row and the two lug circles.
    # This keeps the north brake and return corridor free of another ring.
    for index, center in ((2, (102.1, 25.8)), (7, (103.7, 73.8)), (8, (102.90, 49.50))):
        fps[f'H_MOUNT_{index}'].SetPosition(vec(*center))
    for index in (1, 2, 3, 6, 7, 8):
        mount_keepout(board, f'H_MOUNT_{index}')
    heatsink_hardware(contract, board)
    fill(board)
    if not pcb.SaveBoard(str(args.out), board):
        raise RuntimeError(f'Could not write {args.out}')


if __name__ == '__main__':
    main()
