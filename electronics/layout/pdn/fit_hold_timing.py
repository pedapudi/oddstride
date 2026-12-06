#!/usr/bin/env python3
"""Fit the D85 timer changes without disturbing the power routing."""
import argparse
import json
from pathlib import Path

from common import Contract, pcb, shape, vec
from copper import add_zone
from finish_pdn import Copper, fill, xy
from gen import schematic
from shapely.geometry import Polygon
from soft_adopt import update_parts

PLACEMENT = {
    'C_OFF_MOTOR': (86.35, 73.8, 180),
    'TP_VBAT_PROT': (82.7, 71.7, 90),
    'U_OFF_PC_TMR': (92.0, 62.7, 0),
    'Q_OFF_PC_PWR': (87.0, 62.15, 180),
    'C_OFF_PC_BYP': (91.6, 58.7, 0),
    'R_OFF_PC_DIS': (92.15, 56.95, 0),
    'R_OFF_PC_SET': (92.45, 65.55, 0),
    'R_OFF_PC': (97.03, 72.9, 90),
    'R_OFF_PC_LOW': (98.60, 72.7, 90),
    'R_OFF_PC_TRIM': (100.15, 69.0, 0),
}
SENSE_LINK = ((86.85, 49.525), (87.35, 50.025), (87.35, 67.0),
              (86.15, 68.2), (77.2, 68.2), (74.9, 70.5), (74.9, 74.5))


def remove_superseded(board):
    old_cap = {(87.4, 74.0), (85.5, 74.0), (85.55, 73.15)}
    old_feed = {(97.6, 73.725), (98.37, 73.725), (98.9, 73.195), (98.9, 71.625)}
    test_escape = {(83.6, 71.7), (83.6, 70.05)}
    protected_stitches = {(92.1, 61.5): (92.1, 60.85), (92.1, 63.25): (92.1, 64.55)}
    old_sense = [set(pair) for pair in zip(SENSE_LINK, SENSE_LINK[1:])]
    for track in list(board.GetTracks()):
        endpoints = {xy(track.GetStart()), xy(track.GetEnd())}
        net = track.GetNetname()
        if net == 'VBUS_DIV' and track.GetLayer() == pcb.B_Cu and endpoints in old_sense:
            board.RemoveNative(track)
        elif track.GetLayer() == pcb.F_Cu and (
                net == '+5V_PRI' and endpoints & old_feed or
                net in ('OFF_MOTOR_RC', 'PWR_GND') and endpoints & old_cap or
                net == 'PWR_GND' and (96.95, 51.225) in endpoints or
                net == 'VBAT_PROT' and endpoints & test_escape or
                net == 'OFF_PC_RC' and (97.6, 72.075) in endpoints):
            board.RemoveNative(track)
        elif net == 'VBAT_PROT' and isinstance(track, pcb.PCB_VIA):
            if new_position := protected_stitches.get(xy(track.GetPosition())):
                track.SetPosition(vec(*new_position))
    board.RemoveNative(next(fp for fp in board.GetFootprints()
                           if fp.GetReference() == 'C_OFF_MOTOR'))


def route(c):
    def pin(ref_pad):
        return c.at(*ref_pad.split('.')) if isinstance(ref_pad, str) else ref_pad

    errors = []

    def wire(net, layer, *points):
        try:
            c.track(net, layer, list(map(pin, points)))
        except ValueError as exc:
            errors.append(str(exc))

    def drop(ref_pad, point, *corners):
        try:
            c.stub(*ref_pad.split('.'), point, corners)
        except ValueError as exc:
            errors.append(str(exc))

    # Use the existing endpoint vias and leave B.Cu continuous across
    # the protected feed's shared neck with the precharge branch.
    wire('VBUS_DIV', 1, *SENSE_LINK)
    wire('OFF_MOTOR_RC', 0, (88.025, 73.425), 'C_OFF_MOTOR.1',
         (87.95, 75.1875))
    drop('C_OFF_MOTOR.2', (85.15, 75.9))
    wire('VBAT_PROT', 0, 'TP_VBAT_PROT.1', (82.7, 69.75), (83.0, 69.45))
    # Escape the bypass ground to the west, away from the pulse-drain
    # throat at H_MOUNT_8. The positive bypass route remains in place.
    drop('C_SOFT_BYP.2', (95.0, 51.225))

    wire('OFF_PC_RC', 0, (96.1, 73.575), (96.1, 73.25), (96.6, 72.75), (96.6, 72.425), 'R_OFF_PC.2',
         (97.7, 72.075), 'R_OFF_PC_LOW.1')
    wire('OFF_PC_DIV', 0, 'R_OFF_PC_LOW.2', (98.85, 69.375), 'R_OFF_PC_TRIM.1')
    drop('R_OFF_PC_TRIM.2', (101.55, 68.3))
    drop('R_OFF_PC.1', (97.45, 74.35))

    wire('OFF_PC_VDD', 0, 'Q_OFF_PC_PWR.3', (88.5, 62.15),
         (89.85, 62.1), (90.2, 61.75), 'U_OFF_PC_TMR.1', 'C_OFF_PC_BYP.1',
         (90.825, 57.45), 'R_OFF_PC_DIS.1')
    wire('PWR_GND', 0, 'C_OFF_PC_BYP.2', (92.375, 57.55), 'R_OFF_PC_DIS.2')
    drop('C_OFF_PC_BYP.2', (93.45, 58.45))
    wire('PWR_GND', 0, 'U_OFF_PC_TMR.6', (92.1, 61.75), (92.1, 63.65), 'U_OFF_PC_TMR.4')
    wire('PWR_GND', 0, 'U_OFF_PC_TMR.2', (92.1, 62.7))
    drop('U_OFF_PC_TMR.4', (94.05, 64.15))
    wire('OFF_PC_SET', 0, 'U_OFF_PC_TMR.3', (90.8625, 64.6375), 'R_OFF_PC_SET.1')
    wire('PWR_GND', 0, 'R_OFF_PC_SET.2', (94.05, 64.775), (94.05, 64.15))
    drop('U_OFF_PC_TMR.5', (94.075, 62.7))
    wire('OFF_REQ_N', 0, 'Q_OFF_PC_PWR.1', (87.9375, 64.4875), (88.85, 65.4))
    drop('Q_OFF_PC_PWR.2', (86.6, 59.9), (87.2, 61.2), (86.6, 60.6))
    wire('+5V_PRI', 2, (86.6, 59.9), (87.35, 59.9))
    wire('OFF_PC_DRV', 1, (94.075, 62.7), (93.2, 62.7), (93.2, 65.85),
         (95.75, 68.4), (97.0, 69.65), (97.0, 73.9), (97.45, 74.35))
    if errors:
        raise ValueError('\n'.join(errors))


def reinforce_link_feed(board):
    # The outer feed narrows where the new timing cluster clears the
    # protected rail. Give the 30 A branch a parallel cut north of the
    # timer drills on In4.Cu, where the existing branch already lands.
    name = 'Protected fuse and bulk feed'
    zone = next(z for z in board.Zones() if z.GetZoneName() == name)
    bridge = Polygon(((76, 58.9), (80, 50.25), (93, 50.25),
                      (98.5, 55.75), (98.5, 60), (76, 60)))
    outline = shape(zone.Outline()).union(bridge)
    board.RemoveNative(zone)
    add_zone(board, 'VBAT_PROT', outline, 4, 5, name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('target', type=Path)
    parser.add_argument('--contract', type=Path, default=Path('pdn'))
    parser.add_argument('--placement', action='store_true')
    args = parser.parse_args()
    contract = Contract(args.contract)
    if contract.name != 'pdn':
        raise ValueError('The contract directory must be named pdn for schematic parity')
    contract.config = Contract('pdn').config
    contract.out = args.target.resolve().parent
    root, symbols = schematic(contract)
    nc = {(n['ref'], n['pad']): n['kicad_net']
          for n in json.loads((contract.out / 'nc-map.json').read_text())}
    board = pcb.LoadBoard(str(args.source.resolve()))
    remove_superseded(board)
    update_parts(board, contract, PLACEMENT, root, symbols, nc)
    for footprint in board.GetFootprints():
        if footprint.GetReference() in ('TP_VBAT_PROT', 'R_OFF_PC'):
            x, y, angle = PLACEMENT[footprint.GetReference()]
            footprint.SetPosition(vec(x, y))
            footprint.SetOrientationDegrees(angle)
    if not args.placement:
        route(Copper(contract, board))
        reinforce_link_feed(board)
        fill(board)
    if not pcb.SaveBoard(str(args.target), board):
        raise OSError(f'Could not save {args.target}')


if __name__ == '__main__':
    main()
