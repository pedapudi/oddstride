#!/usr/bin/env python3
"""Default the routed motor core to inhibited until the supervisor permits arming."""
import argparse
import os
from copy import copy
from pathlib import Path

from finish_pdn import Copper, fill, pcb, xy
from common import Contract
from gen import schematic
from repair_trial import remove_tracks


def interlock(board, contract, root, parts):
    footprints = {f.GetReference(): f for f in board.GetFootprints()}
    pullup = footprints['R_SOFT_DISARM_PD']
    ref = 'R_SOFT_DISARM_PU'
    ids = parts[ref]
    pullup.SetReference(ref)
    pullup.SetPath(pcb.KIID_PATH(f"/{root}/{ids['sheet']}/{ids['uuid']}"))
    supply_pad, = (pad for pad in pullup.Pads() if pad.GetNumber() == '2')
    supply_pad.SetNet(board.FindNet('+5V_PRI'))
    remove_tracks(board, 'PWR_GND', pcb.F_Cu, [
        ((91.625, 99.61), (91.6, 100.85)),
        ((91.55, 100.05), (91.6, 100.1)),
        ((91.6, 100.1), (91.6, 100.85)),
    ])
    # Reuse the drilled location of the pull-down's former ground drop.
    supply = (91.6, 100.85)
    ground_drop, = (t for t in board.GetTracks() if isinstance(t, pcb.PCB_VIA)
                    and t.GetNetname() == 'PWR_GND' and xy(t.GetPosition()) == supply)
    board.Remove(ground_drop)
    copper = Copper(contract, board)
    copper.via('+5V_PRI', supply)
    copper.track('+5V_PRI', 0, [(91.625, 99.61), supply])
    copper.track('+5V_PRI', 4, [supply, (91.6, 99.4), (89.0, 99.4)])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('source', type=Path)
    ap.add_argument('target', type=Path)
    ap.add_argument('--contract', type=Path, default=Path('pdn'))
    args = ap.parse_args()
    contract = Contract(args.contract)
    draft = copy(contract)
    draft.out = args.target.resolve().parent
    for variable, subdir in (('TMPDIR', 'tmp'), ('XDG_CONFIG_HOME', 'config'),
                             ('XDG_CACHE_HOME', 'cache'), ('XDG_DATA_HOME', 'data')):
        path = draft.out / subdir
        path.mkdir(exist_ok=True)
        os.environ[variable] = str(path)
    root, metadata = schematic(draft)
    board = pcb.LoadBoard(str(args.source))
    interlock(board, contract, root, metadata)
    fill(board)
    if not pcb.SaveBoard(str(args.target), board):
        raise OSError(f'Could not save {args.target}')


if __name__ == '__main__':
    main()
