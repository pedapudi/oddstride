#!/usr/bin/env python3
"""Apply localized power-integrity copper changes to the D81 motor core."""
import argparse
import os
from copy import copy
from pathlib import Path

from shapely.geometry import box

from finish_pdn import Copper, E, fill, pad_shape, pcb, trace_shape, vec, xy
from common import Contract, nm
from copper import add_zone
from gen import schematic
from repair_trial import remove_tracks
from review4 import replace_footprint


def larger_barrel(via):
    via.SetWidth(max(via.GetWidth(pcb.F_Cu), nm(.70)))
    via.SetDrill(nm(.40))


def current_transfer(board, contract):
    vias = {xy(v.GetPosition()): v for v in board.GetTracks() if isinstance(v, pcb.PCB_VIA)}
    for point in ((63.95, 39.8), (63.95, 40.8), (63.95, 41.8), (63.95, 42.8),
                  (62.25, 38.95), (96.95, 32.95), (60.95, 12.95), (57.95, 65.45),
                  (28.95, 40.95)):
        larger_barrel(vias[point])
    copper = Copper(contract, board)
    for number in (1, 4):
        pad = copper.pad('R_SHUNT', number)
        land = pad_shape(pad)
        in_pad = [v for v in vias.values() if v.GetNetname() == pad.GetNetname() and land.covers(trace_shape(v))]
        if len(in_pad) != 8:
            raise ValueError(f'Expected eight in-pad barrels at R_SHUNT.{number}, found {len(in_pad)}')
        for via in in_pad:
            larger_barrel(via)

    pickups = {
        'VBUS_MOTOR': [(63.45, y) for y in (39.35, 40.35, 41.35, 42.35)],
        'PWR_GND': [(95.95, 32.95), (96.95, 33.95), (97.95, 32.95), (61, 13.95), (62, 12.95)],
    }
    for net, points in pickups.items():
        for point in points:
            copper.via(net, point, size=.8)
            larger_barrel(next(v for v in board.GetTracks() if isinstance(v, pcb.PCB_VIA)
                               and xy(v.GetPosition()) == point))


def tab_spreader(board, contract):
    copper = Copper(contract, board)
    net = 'VBUS_MOTOR'
    # The top land feeds the back surface outside the Q_HS source transition.
    # Two inner wings connect to that transition while leaving In2/In4 for ground.
    wings = box(17.75, 32.6, 37.5, 55.5).union(box(34.5, 39.35, 39, 44.2))
    add_zone(board, net, wings, 5, 5, 'Chopper supply back heat spreader')
    add_zone(board, net, box(27.5, 39.9, 39, 44.1), 1, 5, 'Chopper supply tab thermal tie')
    for point in ((30.65, 42.25), (31.40, 42.2)):
        copper.via(net, point, size=.70)


def add_part(contract, board, ref, root, metadata, point, angle):
    part = contract.footprint(contract.byref[ref])
    sub = metadata[ref]
    part.SetPath(pcb.KIID_PATH(f"/{root}/{sub['sheet']}/{sub['uuid']}"))
    part.SetPosition(vec(*point))
    part.SetOrientationDegrees(angle)
    part.Reference().SetVisible(False)
    part.Value().SetVisible(False)
    board.Add(part)
    for pad in part.Pads():
        pin = contract.pins[ref, pad.GetNumber()]
        pad.SetNet(board.FindNet(pin['net']))
        pad.SetPinFunction(pin['pin_name'])
        pad.SetPinType('passive')
    return part


def reference(board, contract, root, metadata):
    remove_tracks(board, 'PWR_GND', pcb.F_Cu, [((41.15, 105.35), (41.9, 106.1)),
        ((41.9, 106.1), (42.15, 106.1))])
    ref_out = replace_footprint(contract, board, 'C_CHOP_REF')
    for pad in ref_out.Pads():
        if pad.GetNumber() == '2':
            pad.SetNet(board.FindNet('CHOP_REF_ESR'))
    add_part(contract, board, 'R_CHOP_REF_ESR', root, metadata, (45.55, 107.4), 0)
    old_stitch = next(t for t in board.GetTracks() if isinstance(t, pcb.PCB_VIA)
                      and t.GetNetname() == 'PWR_GND' and xy(t.GetPosition()) == (45.6, 107.55))
    board.RemoveNative(old_stitch)
    copper = Copper(contract, board)
    copper.track('REF_CHOP', 0, [copper.at('C_CHOP_REF', 1), (39.5, 104.55)], width=.25)
    source = (41.25, 105.95)
    sink = (44.6, 107.5)
    copper.via('CHOP_REF_ESR', source)
    copper.via('CHOP_REF_ESR', sink)
    copper.track('CHOP_REF_ESR', 5, [source, (41.25, 106.65), (42.1, 107.5), sink], width=.25)
    copper.track('CHOP_REF_ESR', 0, [copper.at('C_CHOP_REF', 2), source], width=.25)
    ground = (46.65, 107.55)
    copper.via('PWR_GND', ground)
    copper.track('PWR_GND', 0, [copper.at('R_CHOP_REF_ESR', 2), ground], width=.3)
    # Leave a ground reference layer between the 25 mm forward lane and
    # driver feedback on the back surface.
    lane = [(19.7, 68), (19.7, 93)]
    remove_tracks(board, 'CHOP_N', pcb.B_Cu, [lane])
    copper.track('CHOP_N', 1, lane)


def snubber(board, contract):
    # Put the high-pulse-energy resistor and its capacitor side by side,
    # next to the existing wide drain escape at the north edge of Q_CHOP.
    for track in list(board.GetTracks()):
        if track.GetNetname() == 'BRAKE_SNUB_MID':
            board.RemoveNative(track)
    remove_tracks(board, 'BRAKE_DRAIN', pcb.F_Cu, [((47, 23.6), (45.25, 21.85))])
    remove_tracks(board, 'PWR_GND', pcb.F_Cu, [((45.95, 26.2), (46.35, 25.8))])
    resistor = replace_footprint(contract, board, 'R_BRAKE_SNUB')
    resistor.SetPosition(vec(40.6, 19.75))
    capacitor = next(f for f in board.GetFootprints() if f.GetReference() == 'C_BRAKE_SNUB')
    capacitor.SetPosition(vec(34.4, 19.75))
    capacitor.SetOrientationDegrees(180)
    copper = Copper(contract, board)
    copper.track('BRAKE_DRAIN', 0, [copper.at('R_BRAKE_SNUB', 1), (43.85, 21.85)], width=.8)
    copper.track('BRAKE_SNUB_MID', 0, [copper.at('R_BRAKE_SNUB', 2), copper.at('C_BRAKE_SNUB', 1)], width=.5)
    # Spread the return across the layer transition rather than make the
    # snubber's plane stitch a single-barrel path for motor current.
    for x in (32.2, 33.25, 34.3):
        ground = (x, 18.35)
        copper.via('PWR_GND', ground, size=.8)
        larger_barrel(next(v for v in board.GetTracks() if isinstance(v, pcb.PCB_VIA)
                           and xy(v.GetPosition()) == ground))
        copper.track('PWR_GND', 0, [copper.at('C_BRAKE_SNUB', 2), ground], width=.6)


def brake_bypass(board, contract, root, metadata):
    # BRAKE_POS is the diode cathode and the load side of the fuse. The
    # local capacitors supply the fast switch/diode transfer without the fuse.
    for i, x in enumerate((34.5, 40.1), 1):
        add_part(contract, board, f'C_BRAKE_HF_{i}', root, metadata, (x, 12.75), -90)
    copper = Copper(contract, board)
    for i, x in enumerate((34.5, 40.1), 1):
        ground = copper.at(f'C_BRAKE_HF_{i}', 2)
        for via in ((x - .68, 15.65), (x + .68, 15.65)):
            copper.via('PWR_GND', via, size=.8)
            copper.track('PWR_GND', 0, [ground, via], width=.6)
    # Restore the power cross-section between the mounting-hole circle and
    # the new ground returns. Use the existing fuse and diode-side barrels.
    add_zone(board, 'BRAKE_POS', box(22.5, .5, 52.9, 11.25), 1, 4, 'Brake fuse feed above bypass returns')


def gate_loop(board):
    # The north lane already feeds both gate resistors and ties the controller
    # source and sink. The east spur closes a loop back under the shunt sense runs.
    net = 'HS_GATE_COMMON'
    remove_tracks(board, net, pcb.In2_Cu, [((41.55, 59.7), (66.8, 59.7)),
        ((66.8, 59.7), (67.6, 58.9)), ((67.6, 58.9), (67.6, 38.1))])
    remove_tracks(board, net, pcb.F_Cu, [((67.6, 38.1), (67.2, 37.7))])
    for via in list(board.GetTracks()):
        if isinstance(via, pcb.PCB_VIA) and via.GetNetname() == net and xy(via.GetPosition()) in {
                (41.55, 59.7), (67.6, 38.1)}:
            board.RemoveNative(via)


def buck_input(board, contract):
    net = 'VBAT_AUX'
    remove_tracks(board, net, pcb.F_Cu, [((75.55, 100.1), (75, 99.55)),
        ((75, 99.55), (75, 98.65)), ((75, 98.65), (75.6, 98.05)),
        ((88.25, 106.1), (88.75, 105.6))])
    remove_tracks(board, net, pcb.In4_Cu, [((75.6, 98.05), (78.25, 98.05))])
    remove_tracks(board, net, pcb.B_Cu, [((88.75, 105.6), (92.95, 101.4)),
        ((92.95, 101.4), (92.95, 99.45)), ((92.95, 99.45), (94.65, 97.75))])
    remove_tracks(board, 'PWR_GND', pcb.F_Cu, [((87.57, 104.58), (86.3, 104.6))])
    remove_tracks(board, 'SYS_PWR_EN', pcb.In2_Cu, [((90.45, 99.95), (72.75, 99.95)),
        ((72.3, 99.5), (72.75, 99.95))])
    remove_tracks(board, 'SYS_PWR_EN', pcb.In3_Cu, [((72.3, 66.25), (72.3, 99.5))])
    for via in list(board.GetTracks()):
        if isinstance(via, pcb.PCB_VIA) and (via.GetNetname(), xy(via.GetPosition())) in {
                (net, (75.6, 98.05)), (net, (88.75, 105.6)), ('SYS_PWR_EN', (72.3, 99.5))}:
            board.RemoveNative(via)
    capacitor = next(f for f in board.GetFootprints() if f.GetReference() == 'C_AUX_HF')
    capacitor.SetPosition(vec(73.55, 98.88))
    capacitor.SetOrientationDegrees(180)
    copper = Copper(contract, board)
    feed = (75.55, 100.1)
    enable = (71.5, 99.5)
    copper.via('SYS_PWR_EN', enable)
    copper.track('SYS_PWR_EN', 3, [(72.3, 66.25), (72.3, 98.7), enable])
    copper.track('SYS_PWR_EN', 2, [enable, (72.3, 99.5), (72.75, 99.95)])
    copper.track('SYS_PWR_EN', 2, [(72.75, 99.95), (74, 99.95), (74.95, 100.9),
                                   (76.25, 100.9), (77.2, 99.95), (90.45, 99.95)])
    copper.via(net, feed, size=.7)
    copper.track(net, 4, [(78.25, 98.05), (77.6, 98.05), feed], width=.6)
    copper.track(net, 0, [copper.at('C_AUX_HF', 1), (74.65, 99.2), feed], width=.6)
    copper.track('PWR_GND', 0, [copper.at('C_AUX_HF', 2), (72.6, 97.7), (75.4, 97.7),
                               (76.25, 98.55), copper.at('U_BUCK_5V', 1)], width=.4)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--contract', type=Path, help='also apply the reference circuit from this contract')
    args = parser.parse_args()
    board = pcb.LoadBoard(str(args.source))
    contract = Contract(args.contract or E / 'pdn')
    current_transfer(board, contract)
    tab_spreader(board, contract)
    gate_loop(board)
    buck_input(board, contract)
    if args.contract:
        draft = copy(contract)
        draft.out = args.output.parent
        for variable, directory in (('TMPDIR', 'tmp'), ('XDG_CONFIG_HOME', 'config'),
                                    ('XDG_CACHE_HOME', 'cache'), ('XDG_DATA_HOME', 'data')):
            path = draft.out.resolve() / directory
            path.mkdir(exist_ok=True)
            os.environ[variable] = str(path)
        root, metadata = schematic(draft)
        for net in contract.nets:
            if board.FindNet(net) is None:
                board.Add(pcb.NETINFO_ITEM(board, net))
        reference(board, contract, root, metadata)
        snubber(board, contract)
        brake_bypass(board, contract, root, metadata)
        master = next(f for f in board.GetFootprints() if f.GetReference() == 'R_MSTR')
        master.SetValue(contract.byref['R_MSTR']['value'])
    fill(board)
    if not pcb.SaveBoard(str(args.output), board):
        raise OSError(f'Could not save {args.output}')


if __name__ == '__main__':
    main()
