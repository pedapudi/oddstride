#!/usr/bin/env python3
"""Rebuild the fitted motor-core precharge from the saved PI/SI board."""
from collections import Counter
from copy import copy
import argparse
import json
import os
from pathlib import Path

from finish_pdn import fill, pcb, vec, xy
from common import Contract
from gen import schematic
from soft_precharge import route_fitted_precharge

REFERENCE = Path('tools/out/pdn/.work/soft-on-off-round2')

PULSE_PARTS = {
    'R_PCH_CS': (99.3, 63.4, 90),
    'R_PCH_SENSE': (89.6, 34.8, 0),
    'R_PCH_SENSE_TOP': (91.5, 39.25, 0),
    'C_PCH_IN': (91.8, 31.35, 0),
    'R_PCH_OUT': (88.7, 39.0, 270),
    'D_PCH_OUT': (100.1, 43.2, 0),
}


def track_key(track):
    via = isinstance(track, pcb.PCB_VIA)
    return (track.GetNetname(), track.GetLayer(), xy(track.GetStart()), xy(track.GetEnd()),
            track.GetWidth(pcb.F_Cu) if via else track.GetWidth(),
            track.GetDrillValue() if via else 0)


def transfer_tracks(board, original, trial):
    old = Counter(map(track_key, original.GetTracks()))
    new = Counter(map(track_key, trial.GetTracks()))
    remove = old - new
    for track in list(board.GetTracks()):
        key = track_key(track)
        if remove[key]:
            board.RemoveNative(track)
            remove[key] -= 1
    if +remove:
        raise ValueError(f'Precharge routing removal targets missing from the source: {+remove}')
    for name, layer, start, end, width, drill in (new - old).elements():
        if drill:
            track = pcb.PCB_VIA(board)
            track.SetPosition(vec(*start))
            track.SetDrill(drill)
            track.SetLayerPair(pcb.F_Cu, pcb.B_Cu)
        else:
            track = pcb.PCB_TRACK(board)
            track.SetStart(vec(*start))
            track.SetEnd(vec(*end))
            track.SetLayer(layer)
        track.SetWidth(width)
        track.SetNet(board.FindNet(name))
        board.Add(track)


def update_parts(board, contract, positions, root, symbols, nc):
    current = {fp.GetReference(): fp for fp in board.GetFootprints()}
    for ref, footprint in current.items():
        if ref not in contract.byref:
            board.RemoveNative(footprint)
    for name in set(contract.nets) | set(nc.values()):
        if board.FindNet(name) is None:
            board.Add(pcb.NETINFO_ITEM(board, name))
    for ref, part in contract.byref.items():
        footprint = current.get(ref)
        if footprint is None:
            footprint = contract.footprint(part)
            symbol = symbols[ref]
            footprint.SetPath(pcb.KIID_PATH(f"/{root}/{symbol['sheet']}/{symbol['uuid']}"))
            x, y, angle = positions[ref]
            footprint.SetPosition(vec(x, y))
            footprint.SetOrientationDegrees(angle)
            footprint.Reference().SetVisible(False)
            footprint.Value().SetVisible(False)
            board.Add(footprint)
        footprint.SetValue(part['value'])
        for pad in footprint.Pads():
            key = ref, pad.GetNumber()
            pin = contract.pins[key]
            net = pin['net'] or nc.get(key, '')
            if pad.GetNetname() != net:
                pad.SetNet(board.FindNet(net))
                pad.SetPinFunction(pin['pin_name'])
                pad.SetPinType('passive' if pin['net'] else 'no_connect')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--contract', default=Path('pdn'), type=Path)
    args = parser.parse_args()
    contract = Contract(args.contract)
    draft = copy(contract)
    draft.config = Contract(Path('pdn')).config
    draft.out = args.output.resolve().parent
    for var, folder in (('TMPDIR', 'tmp'), ('XDG_CONFIG_HOME', 'config'),
                        ('XDG_CACHE_HOME', 'cache'), ('XDG_DATA_HOME', 'data')):
        directory = draft.out / folder
        directory.mkdir(exist_ok=True)
        os.environ[var] = str(directory)
    root, symbols = schematic(draft)
    nc_rows = json.loads((draft.out / 'nc-map.json').read_text())
    nc = {(r['ref'], r['pad']): r['kicad_net'] for r in nc_rows}
    original = pcb.LoadBoard(str(REFERENCE / 'base/pdn.kicad_pcb'))
    trial = pcb.LoadBoard(str(REFERENCE / 'precharge-only/pdn.kicad_pcb'))
    positions = {fp.GetReference(): (*xy(fp.GetPosition()), fp.GetOrientationDegrees())
                 for fp in trial.GetFootprints()}
    positions.update(PULSE_PARTS)
    board = pcb.LoadBoard(str(args.source))
    update_parts(board, contract, positions, root, symbols, nc)
    gate = board.FindFootprintByReference('R_PCH_G')
    x, y, angle = positions['R_PCH_G']
    gate.SetPosition(vec(x, y))
    gate.SetOrientationDegrees(angle)
    transfer_tracks(board, original, trial)
    route_fitted_precharge(board, contract)
    fill(board)
    if not pcb.SaveBoard(str(args.output), board):
        raise OSError(f'Could not save {args.output}')


if __name__ == '__main__':
    main()
