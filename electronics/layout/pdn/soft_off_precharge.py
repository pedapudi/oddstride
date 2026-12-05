#!/usr/bin/env python3
"""Update the stalled-ramp bias resistor without changing the power path."""
import argparse
import json
import os
from pathlib import Path

from common import Contract, fill, mm, pcb
from gen import schematic
from soft_adopt import update_parts


def replace_bias(board, contract, root, symbols, nc):
    ref = 'R_PCH_BIAS'
    old = board.FindFootprintByReference(ref)
    p = old.GetPosition()
    placement = {ref: (mm(p.x), mm(p.y), old.GetOrientationDegrees())}
    board.RemoveNative(old)
    update_parts(board, contract, placement, root, symbols, nc)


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
    replace_bias(board, contract, root, symbols, nc)
    fill(board)
    if not pcb.SaveBoard(str(args.output), board):
        raise OSError(f'Could not save {args.output}')


if __name__ == '__main__':
    main()
