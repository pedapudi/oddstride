#!/usr/bin/env python3
"""Remove the CAN 5 V branch from the routed review-4 board."""
import argparse
from copy import copy
import json
import os
from pathlib import Path
from shutil import copyfile, copytree

from finish_pdn import E, fill, pcb, vec, xy
from common import Contract, dump
from gen import schematic
from repair_trial import remove_tracks
from replace_can5_gh4 import main_fill


RETIRED_REFS = {'U_CAN5V_SW', 'J_CAN5V_OUT', 'R_CAN5_SET', 'C_CAN5', 'C_CAN5_IN'}
RETIRED_NETS = {'CAN_5V', 'CAN5_ISET'}
WORK = E / 'tools/out/pdn/.work/d81'
PROJECT_FILES = ('pdn.kicad_pro', 'pdn.kicad_dru', 'fp-lib-table')

# The 5 V spur starts at the end of the retained feed from the +5V_PRI
# distribution. The ground traces are pad escapes to shared plane stitches.
SUPPLY_TOP = (
    ((90.95, 80.45), (103.55, 80.45)),
    ((103.55, 80.45), (104.1, 81.0)),
    ((104.1, 81.0), (105.08, 81.025)),
    ((122.65, 77.05), (122.7, 77.05)),
    ((122.7, 77.05), (123.05, 77.4)),
    ((123.05, 77.4), (123.05, 78.15)),
    ((123.05, 78.15), (122.65, 78.55)),
    ((121.65, 78.95), (121.65, 79.5)),
)
SUPPLY_IN2 = (
    ((104.1, 81.0), (116.95, 81.0)),
    ((116.95, 81.0), (118.45, 79.5)),
    ((118.45, 79.5), (121.65, 79.5)),
)
GROUND_ESCAPES = (
    ((121.45, 78.0), (121.35, 78.0)),
    ((121.35, 78.0), (120.95, 78.4)),
    ((120.95, 78.4), (120.95, 80.95)),
    ((126.12, 76.725), (127.35, 76.7)),
    ((126.55, 76.7), (127.35, 76.7)),
    ((106.2, 79.45), (103.85, 79.45)),
    ((105.08, 79.475), (103.85, 79.45)),
    ((104.65, 79.45), (103.85, 79.45)),
)


def remove_branch(board, contract):
    footprints = {f.GetReference(): f for f in board.GetFootprints()}
    if footprints.keys() != contract.byref.keys() | RETIRED_REFS:
        raise ValueError('The source PCB must be the routed board before D81')
    for ref in sorted(RETIRED_REFS):
        board.RemoveNative(footprints[ref])

    remove_tracks(board, '+5V_PRI', pcb.F_Cu, SUPPLY_TOP)
    remove_tracks(board, '+5V_PRI', pcb.In2_Cu, SUPPLY_IN2)
    remove_tracks(board, 'PWR_GND', pcb.F_Cu, GROUND_ESCAPES)
    # Keep the junction with the southbound +5V_PRI lane and trim only
    # the extension to the retired spur.
    tap = next(item for item in board.GetTracks()
               if item.GetNetname() == '+5V_PRI' and item.GetLayer() == pcb.F_Cu
               and xy(item.GetStart()) == (89.15, 78.75) and xy(item.GetEnd()) == (90.9, 80.5))
    tap.SetEnd(vec(90.45, 80.05))
    supply_drops = {(104.1, 81.0), (121.65, 79.5)}
    for item in list(board.GetTracks()):
        net = item.GetNetname()
        if net in RETIRED_NETS:
            board.RemoveNative(item)
        elif net == '+5V_PRI' and isinstance(item, pcb.PCB_VIA):
            point = xy(item.GetPosition())
            if point in supply_drops:
                board.RemoveNative(item)
                supply_drops.remove(point)
    if supply_drops:
        raise ValueError(f'Missing CAN supply drops: {supply_drops}')

    labels = {('CAN 5V', (126.5, 67.0)), ('+', (120.775, 74.9))}
    for item in list(board.GetDrawings()):
        if isinstance(item, pcb.PCB_TEXT) and item.GetLayer() == pcb.F_SilkS:
            key = (item.GetText(), xy(item.GetPosition()))
            if key in labels:
                board.RemoveNative(item)
                labels.remove(key)
    if labels:
        raise ValueError(f'Missing CAN supply markings: {labels}')


def stage(contract, source):
    WORK.mkdir(parents=True, exist_ok=True)
    for key, name in (('TMPDIR', 'tmp'), ('XDG_CONFIG_HOME', 'config'),
                      ('XDG_CACHE_HOME', 'cache'), ('XDG_DATA_HOME', 'data')):
        path = WORK / name
        path.mkdir(exist_ok=True)
        os.environ[key] = str(path)
    draft = copy(contract)
    draft.out = WORK
    for name in PROJECT_FILES:
        copyfile(contract.out / name, WORK / name)
    copytree(contract.out / 'lib.pretty', WORK / 'lib.pretty', dirs_exist_ok=True)
    schematic(draft)

    board = pcb.LoadBoard(str(source))
    before = main_fill(board)
    remove_branch(board, contract)
    retained = {t.m_Uuid.AsString(): t.GetNetname() for t in board.GetTracks()}
    fill(board)
    if retained != {t.m_Uuid.AsString(): t.GetNetname() for t in board.GetTracks()}:
        raise ValueError('Refill changed a retained track or via assignment')
    after = main_fill(board)
    if before.keys() != after.keys():
        raise ValueError('The main-power zone set changed')
    for key, (net, new) in after.items():
        old = before[key][1]
        added, cleared = new.difference(old), old.difference(new)
        if added.area + cleared.area > .001:
            region = tuple(round(v, 3) for v in added.union(cleared).bounds)
            print(f'{net} {board.GetLayerName(key[1])}: added {added.area:.3f} mm², '
                  f'cleared {cleared.area:.3f} mm², bounds {region}')
    if not pcb.SaveBoard(str(WORK / contract.pcb.name), board):
        raise OSError('Could not save the staged PCB')


def install(contract):
    positions = contract.out / 'positions.csv'
    entries = positions.read_bytes().splitlines(keepends=True)
    active = [line for line in entries if line.split(b',', 1)[0].decode() not in RETIRED_REFS]
    if len(entries) - len(active) not in (0, len(RETIRED_REFS)):
        raise ValueError('Unexpected partial CAN supply removal in positions.csv')
    generated = [*WORK.glob('*.kicad_sch'), *(WORK / n for n in (
        contract.pcb.name, 'schematic.net', 'nc-map.json', 'schematic-check.json'))]
    for source in generated:
        target = contract.out / source.name
        data = source.read_bytes()
        if not target.exists() or target.read_bytes() != data:
            target.write_bytes(data)

    if active != entries:
        positions.write_bytes(b''.join(active))
    manifest = json.loads(contract.manifest.read_text())
    manifest.update(inputs=contract.input_hashes(), parts=len(contract.parts),
                    pins=len(contract.pins), nets=len(contract.nets))
    dump(contract.manifest, manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, help='routed PCB before D81')
    parser.add_argument('--install', action='store_true', help='install the checked staged board')
    args = parser.parse_args()
    contract = Contract(E / 'pdn')
    if args.install:
        install(contract)
    else:
        stage(contract, args.base or contract.pcb)


if __name__ == '__main__':
    main()
