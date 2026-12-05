#!/usr/bin/env python3
"""Apply the brake ratings and overload-timer bank to the routed board."""
import argparse
from copy import copy
import os
from pathlib import Path

from finish_pdn import Copper, fill, pcb, vec, xy
from common import Contract
from gen import schematic


TIMER_CAPS = {
    'C_HS_TMR_2': (37.3, 60.85, 90),
    'C_HS_TMR_3': (30.85, 52.30, 90),
    'C_HS_TMR_4': (29.2, 57.0, 270),
}


def add_timer_caps(board, contract, root, symbols):
    for ref, (x, y, angle) in TIMER_CAPS.items():
        footprint = contract.footprint(contract.byref[ref])
        symbol = symbols[ref]
        footprint.SetPath(pcb.KIID_PATH(f"/{root}/{symbol['sheet']}/{symbol['uuid']}"))
        footprint.SetPosition(vec(x, y))
        footprint.SetOrientationDegrees(angle)
        footprint.Reference().SetVisible(False)
        footprint.Value().SetVisible(False)
        for pad in footprint.Pads():
            pin = contract.pins[(ref, pad.GetNumber())]
            pad.SetNet(board.FindNet(pin['net']))
            pad.SetPinFunction(pin['pin_name'])
            pad.SetPinType('passive')
        board.Add(footprint)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--contract', type=Path, default=Path('pdn'))
    args = parser.parse_args()
    contract = Contract(args.contract)
    draft = copy(contract)
    draft.config = Contract(Path('pdn')).config
    draft.out = args.output.resolve().parent
    for name, folder in (('TMPDIR', 'tmp'), ('XDG_CONFIG_HOME', 'config'),
                         ('XDG_CACHE_HOME', 'cache'), ('XDG_DATA_HOME', 'data')):
        directory = draft.out / folder
        directory.mkdir(exist_ok=True)
        os.environ[name] = str(directory)
    root, symbols = schematic(draft)
    board = pcb.LoadBoard(str(args.source))
    for ref in ('Q_CHOP', 'D_BRAKE_FREEWHEEL', 'R_CHOP_G', 'C_HS_TMR', 'R_HS_TMR'):
        board.FindFootprintByReference(ref).SetValue(contract.byref[ref]['value'])
    if 'C_HS_TMR_2' in contract.byref:
        add_timer_caps(board, contract, root, symbols)
        route_timer_caps(contract, board)
        fill(board)
    if not pcb.SaveBoard(str(args.output), board):
        raise OSError(f'Could not save {args.output}')


def route_timer_caps(contract, board):
    """Join the timer branches to the existing quiet sense net and ground."""
    supply_start, supply_corner, supply_end = (26.65, 51.55), (31.7, 51.55), (33.0, 50.25)
    original_supply = {(supply_start, supply_corner), (supply_corner, supply_end)}
    old_tracks = [track for track in board.GetTracks()
                  if track.GetNetname() == '+5V_PRI' and track.GetLayer() == pcb.F_Cu
                  and (xy(track.GetStart()), xy(track.GetEnd())) in original_supply]
    if len(old_tracks) != len(original_supply):
        raise ValueError('Expected two existing +5V_PRI tracks beside the timer bank')
    for track in old_tracks:
        board.RemoveNative(track)
    c = Copper(contract, board)
    supply_drop = (28.25, 51.10)
    c.track('+5V_PRI', 0, [supply_start, (27.8, 51.55), supply_drop])
    c.via('+5V_PRI', supply_drop)
    c.via('+5V_PRI', supply_end)
    c.track('+5V_PRI', 2, [supply_drop, (28.7, 51.55), supply_corner, supply_end])
    mid, north, west = (37.05, 62.45), (30.05, 53.825), (29.2, 55.525)
    north_ground = (30.42, 50.9)
    for ref, via, ground in (
        ('C_HS_TMR_2', mid, (36.95, 60.95)),
        ('C_HS_TMR_3', north, north_ground),
        ('C_HS_TMR_4', west, (28.95, 56.95)),
    ):
        c.stub(ref, 1, via)
        c.track('PWR_GND', 0, [c.at(ref, 2), ground])
    c.via('PWR_GND', north_ground)

    c.track('HS_TMR', 4, [north, (29.85, 54.025), (29.85, 54.875), west])
    c.track('HS_TMR', 4, [mid, (39, 62.45), (39.25, 62.2), (42.48, 62.2), (43.1, 61.58),
                          (45.23, 61.58), (46.2, 62.55)])
    c.track('HS_TMR', 4, [west, (29.2, 55.8), (29.7, 56.3), (29.7, 62.0),
                          (30.15, 62.45), mid])


if __name__ == '__main__':
    main()
