#!/usr/bin/env python3
"""Add the parallel brake gate-drive branch and update the sense capacitor."""
import argparse
import json
import os
from pathlib import Path

from finish_pdn import Copper, fill, pcb, vec, xy
from common import Contract
from gen import schematic
from soft_adopt import update_parts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--contract', type=Path, default=Path('pdn'))
    args = parser.parse_args()
    contract = Contract(args.contract)
    contract.config = Contract(Path('pdn')).config
    contract.out = args.output.resolve().parent
    for var, folder in (('TMPDIR', 'tmp'), ('XDG_CONFIG_HOME', 'config'),
                        ('XDG_CACHE_HOME', 'cache'), ('XDG_DATA_HOME', 'data')):
        directory = contract.out / folder
        directory.mkdir(exist_ok=True)
        os.environ[var] = str(directory)
    root, symbols = schematic(contract)
    nc = {(r['ref'], r['pad']): r['kicad_net']
          for r in json.loads((contract.out / 'nc-map.json').read_text())}
    board = pcb.LoadBoard(str(args.source))
    positions = {'R_CHOP_G_A': (31.62, 36.46, 0), 'R_CHOP_G_B': (31.62, 37.99, 180)}
    update_parts(board, contract, positions, root, symbols, nc)
    primary = board.FindFootprintByReference('R_CHOP_G')
    primary.SetPosition(vec(31.62,34.93))
    primary.SetOrientationDegrees(0)
    board.FindFootprintByReference('C_VCHOP').SetPosition(vec(34.275,39.99))
    board.FindFootprintByReference('TP_VCHOP').SetPosition(vec(36.75,40.6))
    for track in list(board.GetTracks()):
        start, end = (tuple(round(v,4) for v in xy(p)) for p in (track.GetStart(),track.GetEnd()))
        ends = {start,end}
        if isinstance(track, pcb.PCB_VIA) and (track.GetNetname(),start) in {
                ('CHOP_DRV_OUT',(31.65,39.15)), ('VCHOP',(32.95,43.6))}:
            # Both joins now run on In3.Cu without a layer change.
            board.RemoveNative(track)
            continue
        if (track.GetNetname() == 'CHOP_LED_SINK'
                and ends & {(33.9,41.0), (34.6,41.0)}):
            board.RemoveNative(track)
            continue
        if track.GetNetname() == 'PWR_GND' and ends & {(32.6,39.05), (32.95,40.95)}:
            board.RemoveNative(track)
            continue
        if track.GetNetname() == 'CHOP_DRV_OUT' and ends == {(31.65,41.4),(34.2,43.95)}:
            board.RemoveNative(track)
            continue
        if (track.GetNetname() == 'VCHOP' and track.GetLayer() == pcb.F_Cu
                and (32.95,43.15) in ends):
            board.RemoveNative(track)
            continue
        if track.GetNetname() == 'CHOP_LED_SINK' and ends == {(35.65,42.6),(35.65,42.05)}:
            board.RemoveNative(track)
            continue
        if isinstance(track, pcb.PCB_VIA) or track.GetLayer() != pcb.F_Cu:
            continue
        if track.GetNetname() == 'CHOPPER_GATE' and start == (31.45,36.5):
            board.RemoveNative(track)
        if track.GetNetname() == 'CHOP_DRV_OUT' and {start,end} & {
                (30.15,37.55), (30.65,38.05), (31.35,38.75), (31.65,39.05)}:
            board.RemoveNative(track)
    copper = Copper(contract, board)
    at = copper.at
    copper.track('CHOP_DRV_OUT', 0, [(29.7,35.65), (30.075,35.65), at('R_CHOP_G',1)])
    copper.track('CHOP_DRV_OUT', 0, [(30.15,36.1), (30.51,36.46), at('R_CHOP_G_A',1)])
    feedback = (30.35,37.03)
    copper.track('CHOP_DRV_OUT', 0, [at('R_CHOP_G_A',1), (30.35,36.905), feedback])
    copper.via('CHOP_DRV_OUT', feedback)
    copper.track('CHOP_DRV_OUT', 3, [feedback, (30.35,38.65), (30.85,39.15), (31.65,39.15)])
    copper.track('CHOP_GATE_MID', 0, [at('R_CHOP_G_A',2),at('R_CHOP_G_B',1)])
    copper.track('CHOPPER_GATE', 0, [at('R_CHOP_G',2), (33.78,34.93), at('Q_CHOP',1)])
    gate_via, gate_landing = (31.50,37.99), (33.45,36.55)
    copper.stub('R_CHOP_G_B',2,gate_via)
    copper.via('CHOPPER_GATE',gate_landing)
    copper.track('CHOPPER_GATE', 0, [gate_landing, (33.9,36.55)])
    copper.track('CHOPPER_GATE', 2, [gate_via, (32.01,37.99), gate_landing])
    # Keep the driver bypass connected after clearing the third resistor.
    ground = (32.6,39.23)
    copper.via('PWR_GND',ground)
    copper.track('PWR_GND', 0, [ground, (33.11,38.72), (33.8,38.72)])
    bypass = (34.2,42.21)
    copper.stub('C_VCHOP', 1, bypass)
    copper.track('VCHOP', 3, [bypass, (35.2,43.21), (35.2,44.2)])
    copper.track('CHOP_DRV_OUT', 3, [(31.65,41.4),(31.85,41.6),(32.9,41.6),
                                     (33.52,42.22),(33.52,42.82),(34.2,43.5),(34.2,43.95)])
    led = (32.9,42.5)
    copper.track('CHOP_LED_SINK', 0, [at('Q_LED_CHOP',3), (35.4,42.88), (33.28,42.88),led])
    copper.via('CHOP_LED_SINK',led)
    copper.track('CHOP_LED_SINK', 2, [led, (33.7,41.7), (33.7,40.8), (33.05,40.15)])
    copper.track('CHOP_LED_SINK', 4, [led, (34.4,41.0), (34.4,40.5), (36.7,38.2)])
    fill(board)
    if not pcb.SaveBoard(str(args.output), board):
        raise OSError(f'Could not save {args.output}')


if __name__ == '__main__':
    main()
