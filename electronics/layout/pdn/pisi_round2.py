#!/usr/bin/env python3
"""Apply the second power-integrity revision to the routed motor core."""
import argparse
import os
from copy import copy
from pathlib import Path

from shapely.geometry import box

from finish_pdn import Copper, fill, pcb, shape, vec, xy
from common import Contract
from copper import add_zone
from gen import schematic
from repair_trial import remove_tracks
from review4 import replace_footprint


def remove_net(board, *nets):
    for item in list(board.GetTracks()):
        if item.GetNetname() in nets:
            board.RemoveNative(item)


def place(board, ref, point, angle):
    footprint = board.FindFootprintByReference(ref)
    footprint.SetPosition(vec(*point))
    footprint.SetOrientationDegrees(angle)


def chopper(board, contract):
    replace_footprint(contract, board, 'R_CHOP_HYS')
    board.FindFootprintByReference('R_CHOP_PULLUP').SetValue(contract.byref['R_CHOP_PULLUP']['value'])
    spreader, = (z for z in board.Zones() if z.GetZoneName() == 'Chopper supply back heat spreader')
    outline = shape(spreader.Outline()).union(box(20, 54.75, 39, 67.75))
    outline = outline.union(box(8, 45.5, 24, 66))
    board.RemoveNative(spreader)
    add_zone(board, 'VBUS_MOTOR', outline, 5, 5, 'Chopper supply back heat spreader')


def reference_input(board, contract):
    remove_tracks(board, 'VCHOP', pcb.F_Cu, [((40.9, 106.55), (40.35, 106.0))])
    old_bypass_via, = (t for t in board.GetTracks() if isinstance(t, pcb.PCB_VIA)
                       and t.GetNetname() == 'VCHOP' and xy(t.GetPosition()) == (40.35, 106.0))
    board.RemoveNative(old_bypass_via)
    remove_tracks(board, 'PWR_GND', pcb.F_Cu, [
        ((36.65, 102.65), (34.65, 100.65)), ((34.65, 100.65), (34.65, 100.35)),
        ((35.1, 100.8), (34.65, 100.35)), ((30.2, 101.6), (29.65, 102.15)),
        ((29.65, 102.15), (29.65, 104.15)), ((29.65, 102.5), (29.65, 104.15)),
        ((28.85, 101.7), (29.65, 102.5))])
    remove_tracks(board, 'VBUS_SNS', pcb.F_Cu, [((35.8, 103.15), (36.7, 104.05))])
    ground_stitch, = (t for t in board.GetTracks() if isinstance(t, pcb.PCB_VIA)
                      and t.GetNetname() == 'PWR_GND' and xy(t.GetPosition()) == (34.65, 100.35))
    board.RemoveNative(ground_stitch)
    remove_tracks(board, 'PWR_GND', pcb.In1_Cu, [
        ((34.65, 100.35), (34.6, 100.3)), ((34.6, 100.3), (34.6, 99.9))])
    replace_footprint(contract, board, 'C_CHOP_REFIN')
    place(board, 'C_CHOP_REFIN', (35.25, 101.55), -90)
    place(board, 'C_OV', (33.91, 98.36), 90)
    place(board, 'R_OV_BOT', (35.43, 98.30), 90)
    place(board, 'R_CR_T2', (32.64, 101.5), 0)
    place(board, 'R_LOOP_WET', (30.31, 102.1), 90)
    place(board, 'R_CB_B', (42.0, 107.0), 0)
    copper = Copper(contract, board)
    at = copper.at
    copper.track('VCHOP', 0, [at('U_CHOP_REF', 2), (36.14, 100.365), at('C_CHOP_REFIN', 1)])
    ground = (35.46, 102.325)
    copper.via('PWR_GND', ground)
    copper.track('PWR_GND', 0, [ground, at('C_CHOP_REFIN', 2), at('U_CHOP_REF', 4)])
    copper.track('PWR_GND', 0, [at('R_CB_B', 2), (42.45, 106.55)])
    copper.track('VBUS_SNS', 0, [at('R_CB_B', 1), (41.225, 107.85)])
    copper.via('PWR_GND', at('D_LOOP', 2))
    copper.track('PWR_GND', 0, [at('R_LOOP_WET', 2), (29.3, 101.275), (28.85, 101.7), at('D_LOOP', 2)])
    copper.track('LOOP_SENSE', 0, [at('R_LOOP_WET', 1), (31.0, 103.15)])


def kelvin_pair(board, contract):
    positive = 'HS_VIN_KELVIN'
    negative = 'HS_SENSE_KELVIN'
    remove_tracks(board, positive, pcb.F_Cu, [
        ((42.2, 62.9), (42.4, 62.7)), ((42.4, 62.7), (42.4, 62.5)),
        ((42.7, 66.15), (43.2, 66.15)),
    ])
    branch = {
        positive: {(42.2, 62.9), (43.2, 66.15), (51.4, 65.5), (52.8, 66.3)},
        negative: {(52.8, 53.9), (44.2, 60.45)},
    }
    for item in list(board.GetTracks()):
        net = item.GetNetname()
        if net not in branch:
            continue
        start, end = xy(item.GetStart()), xy(item.GetEnd())
        if isinstance(item, pcb.PCB_VIA):
            obsolete = start in branch[net]
        elif net == positive:
            obsolete = item.GetLayer() in (pcb.In3_Cu, pcb.In4_Cu) or min(start[0], end[0]) >= 50
        else:
            obsolete = item.GetLayer() == pcb.In1_Cu or (
                item.GetLayer() == pcb.B_Cu) or (
                item.GetLayer() == pcb.F_Cu and min(start[0], end[0]) >= 43.8)
        if obsolete:
            board.RemoveNative(item)

    drain_stitches = {(51.95, 58.65): (51.85, 57.9), (52.95, 58.65): (53.2, 58.65)}
    for via in board.GetTracks():
        if isinstance(via, pcb.PCB_VIA) and via.GetNetname() == 'HS_DRAIN_NODE':
            if point := drain_stitches.get(xy(via.GetPosition())):
                via.SetPosition(vec(*point))
    copper = Copper(contract, board)
    for net, pad, drop, route in (
        (negative, 3, (52.55, 56.55), [(52.55, 59.4), (43.65, 59.4), (41.4, 60.85)]),
        (positive, 2, (52.65, 63.65),
         [(52.65, 59.8), (44.25, 59.8), (43.7, 60.35), (43.7, 61.0), (41.4, 62.9)]),
    ):
        copper.via(net, drop)
        copper.track(net, 0, [copper.at('R_SHUNT', pad), drop])
        copper.track(net, 1, [drop, *route])
    # Preserve the monitor tap at the hot-swap chip.
    copper.track(negative, 4, [(39.2, 54.05), (39.2, 56.95), (38.9, 57.25),
                               (38.9, 60.15), (39.4, 60.65), (41.4, 60.85)])
    copper.track(positive, 1, [(41.4, 62.9), (41.4, 63.35), (40.35, 64.4),
                               (37.5, 64.4), (37.4, 64.3)])


def buck_bypass(board, contract):
    """Close the input and VCC loops on the top layer and move the FB lane."""
    remove_net(board, 'BUCK5_VCC')
    remove_tracks(board, 'VBAT_AUX', pcb.F_Cu, [((87.15, 102.25), (87.75, 102.25))])
    remove_tracks(board, 'VBAT_AUX', pcb.In3_Cu, [
        ((87.75, 102.25), (89.1, 100.9)), ((89.1, 100.9), (89.1, 100.25)),
        ((89.1, 100.25), (91.6, 97.75)),
    ])
    input_drop, = (t for t in board.GetTracks() if isinstance(t, pcb.PCB_VIA)
                   and t.GetNetname() == 'VBAT_AUX' and xy(t.GetPosition()) == (87.75, 102.25))
    board.RemoveNative(input_drop)
    remove_tracks(board, 'PWR_GND', pcb.F_Cu, [
        ((84.2, 103.25), (85.55, 104.6)), ((82.155, 97.56), (81.37, 97.7))])
    remove_tracks(board, 'SYS_PWR_EN', pcb.F_Cu, [
        ((75.65, 101.35), (75.0, 100.7)), ((75.0, 100.7), (72.0, 100.7))])
    enable, = (t for t in board.GetTracks() if isinstance(t, pcb.PCB_VIA)
               and t.GetNetname() == 'SYS_PWR_EN' and xy(t.GetPosition()) == (72.0, 100.7))
    board.RemoveNative(enable)
    sda = 'PDN_PRI_I2C_SDA'
    remove_tracks(board, sda, pcb.F_Cu, [
        ((85.5, 100.9), (86.25, 100.15)), ((85.5, 101.95), (85.5, 100.9)),
        ((86.25, 100.15), (86.25, 99.15))])
    remove_tracks(board, sda, pcb.In3_Cu, [((88.0, 104.45), (85.5, 101.95))])
    sda_via, = (t for t in board.GetTracks() if isinstance(t, pcb.PCB_VIA)
                and t.GetNetname() == sda and xy(t.GetPosition()) == (85.5, 101.95))
    sda_drop = (86.7, 103.55)
    sda_via.SetPosition(vec(*sda_drop))
    remove_tracks(board, '+5V_PRI', pcb.F_Cu, [((74.06, 103.105), (73.05, 103.1))])
    drop, = (t for t in board.GetTracks() if isinstance(t, pcb.PCB_VIA)
             and t.GetNetname() == '+5V_PRI' and xy(t.GetPosition()) == (73.05, 103.1))
    moved_supply = (72.85, 103.25)
    drop.SetPosition(vec(*moved_supply))
    remove_tracks(board, 'BUCK5_FB', pcb.F_Cu, [((74.55, 102.35), (73.95, 102.35)),
        ((74.9, 102.7), (74.55, 102.35)), ((74.06, 101.455), (73.05, 101.45)),
        ((73.05, 101.45), (70.85, 103.65)), ((73.95, 102.35), (73.05, 101.45)),
        ((80.2, 103.8), (75.75, 103.8)), ((80.6, 103.15), (80.6, 103.4)),
        ((75.75, 103.8), (74.9, 102.95)), ((80.6, 103.4), (80.2, 103.8)),
        ((74.9, 102.95), (74.9, 102.7)), ((70.85, 103.65), (70.85, 103.7)),
        ((71.4, 112.2), (71.4, 104.95)), ((71.4, 104.95), (70.85, 104.4)),
    ])
    for ref, point, angle in (
        ('C_AUX_1', (72.8, 101.6), 180), ('C_B5_VCC', (84.25, 101.56), 0),
        ('R_B5_B', (86.61, 101.22), 90),
        ('R_B5_T', (84.3, 103.28), 180), ('L_BUCK5', (80, 109.8), 0),
    ):
        place(board, ref, point, angle)
    c = Copper(contract, board)
    at = c.at
    c.track(sda, 4, [(86.25, 99.15), (87.45, 100.35), (87.45, 103.1), sda_drop])
    c.track(sda, 3, [sda_drop, (87.1, 103.55), (88.0, 104.45)])
    c.track('VBAT_AUX', 0, [at('C_AUX_1', 1), (75.55, 100.1)], width=.6)
    c.track('PWR_GND', 0, [at('C_AUX_1', 2), (72.3, 100.625), at('C_AUX_HF', 2)], width=.45)
    enable = (75.9, 101.635)
    c.via('SYS_PWR_EN', enable)
    c.track('SYS_PWR_EN', 0, [enable, at('U_BUCK_5V', 3)])
    c.track('SYS_PWR_EN', 2, [enable, (76.25, 100.9)])
    c.track('BUCK5_VCC', 0, [at('U_BUCK_5V', 6), at('C_B5_VCC', 1)])
    c.track('PWR_GND', 0, [at('C_B5_VCC', 2), (84.65, 101.56), (84.65, 102.39),
                        (83.0, 102.39), (82.4, 102.27), (80.0, 102.27), (79.7, 101.97)])
    fb_near, fb_far, fb_bottom = (82.4, 103.12), (72.35, 107.4), (86.25, 102.65)
    for via in (fb_near, fb_far, fb_bottom):
        c.via('BUCK5_FB', via)
    c.track('BUCK5_FB', 0, [at('U_BUCK_5V', 5), fb_near, at('R_B5_T', 2)])
    c.track('BUCK5_FB', 0, [(71.4, 112.2), (71.4, 107.4), fb_far])
    c.track('BUCK5_FB', 0, [at('R_B5_B', 1), fb_bottom])
    c.track('BUCK5_FB', 2, [fb_near, (80.55, 104.97), (72.35, 104.97), fb_far])
    c.track('BUCK5_FB', 2, [fb_near, (82.87, 102.65), fb_bottom])
    c.track('PWR_GND', 0, [at('R_B5_B', 2), (85.75, 100.7), at('C_B5_VCC', 2)])
    supply = (85.1, 103.95)
    c.via('+5V_PRI', supply)
    c.track('+5V_PRI', 0, [at('R_B5_T', 1), supply])
    c.track('+5V_PRI', 5, [supply, (85.1, 107.4), (83.0, 109.5)])
    c.track('+5V_PRI', 5, [moved_supply, (73.05, 103.1)])
    c.track('+5V_PRI', 4, [supply, (85.1, 105.0), (85.45, 105.35), (90.15, 105.35),
                         (91.6, 103.9), (91.6, 100.85)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--contract', type=Path, default=Path('pdn'))
    args = parser.parse_args()
    contract = Contract(args.contract)
    draft = copy(contract)
    draft.out = args.output.resolve().parent
    for name, folder in (('TMPDIR', 'tmp'), ('XDG_CONFIG_HOME', 'config'),
                         ('XDG_CACHE_HOME', 'cache'), ('XDG_DATA_HOME', 'data')):
        directory = draft.out / folder
        directory.mkdir(exist_ok=True)
        os.environ[name] = str(directory)
    schematic(draft)
    board = pcb.LoadBoard(str(args.source))
    for net in contract.nets:
        if board.FindNet(net) is None:
            board.Add(pcb.NETINFO_ITEM(board, net))
    chopper(board, contract)
    reference_input(board, contract)
    kelvin_pair(board, contract)
    buck_bypass(board, contract)
    fill(board)
    if not pcb.SaveBoard(str(args.output), board):
        raise OSError(f'Could not save {args.output}')


if __name__ == '__main__':
    main()
