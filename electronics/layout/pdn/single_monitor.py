#!/usr/bin/env python3
"""D99: one INA237 reads the shunt current and the battery voltage.

The former main monitor (U_PDN_INA238) becomes an INA237 at 0x40 with its
VBUS pin on VBAT_PROT. The battery-only INA237 (U_BAT_MON), its bypass
capacitor and the 2.2 kohm motor-rail resistor (R_INA_VBUS) are removed.
Run from electronics/: stage, check DRC on the staged board, then --install.
"""
import argparse
from copy import copy
import json
import os
from pathlib import Path
from shutil import copyfile, copytree

from finish_pdn import E, Copper, fill, pcb, xy
from common import Contract, dump
from gen import schematic
from repair_trial import remove_tracks
from replace_can5_gh4 import main_fill
from soft_adopt import update_parts


RETIRED_REFS = {'U_BAT_MON', 'C_BATMON', 'R_INA_VBUS'}
RETIRED_NETS = {'INA_VBUS'}
WORK = E / 'tools/out/pdn/.work/d99'
PROJECT_FILES = ('pdn.kicad_pro', 'pdn.kicad_dru', 'fp-lib-table')

# Pad escapes of the removed battery monitor, its capacitor and the motor-rail
# resistor. The ground vias stay as plane stitches; the SDA via stays as a bus
# junction between B.Cu and In1.
RETIRED_TOP = {
    '+5V_PRI': (((78.48, 89.38), (78.46, 90.62)), ((78.48, 89.38), (78.48, 90.22)),
                ((78.48, 90.22), (77.825, 91.1)), ((79.98, 84.98), (80.45, 86.1))),
    'PDN_PRI_I2C_SCL': (((79.98, 89.38), (80.3, 88.7)), ((80.3, 88.7), (80.4, 88.8))),
    'PDN_PRI_I2C_SDA': (((79.48, 89.38), (79.38, 87.72)), ((79.4, 87.7), (79.95, 87.15))),
    'PWR_GND': (((77.98, 89.38), (77.52, 88.17)), ((79.375, 91.1), (79.68, 91.78)),
                ((79.48, 84.98), (79.45, 86.45)), ((77.98, 84.98), (78.48, 84.98)),
                ((77.98, 84.98), (78.18, 86.05))),
    'VBAT_PROT': (((78.98, 84.98), (78.98, 84.0)), ((78.98, 84.0), (78.25, 83.45))),
    # R_INA_VBUS motor-rail feed.
    'VBUS_MOTOR': (((33.95, 46.7), (34.0, 46.65)), ((34.0, 46.65), (34.0, 46.1))),
}
RETIRED_INNER = {
    (pcb.In4_Cu, '+5V_PRI'): (((80.45, 86.1), (80.95, 86.6)),),
    (pcb.In3_Cu, 'VBUS_MOTOR'): (((34.0, 46.1), (35.6, 44.5)), ((35.6, 44.5), (37.15, 44.5))),
}
# The SCL bus continues on In2 through the junction of the removed escape.
RETIRED_VIAS = {('+5V_PRI', (78.46, 90.62)), ('+5V_PRI', (80.45, 86.1)),
                ('VBUS_MOTOR', (34.0, 46.1)), ('PDN_PRI_I2C_SCL', (80.3, 88.7))}

# Battery sense: pad 8 leaves north between the pin-7 ground drop and the
# IN+ via, drops to In1 and runs south under the monitor, then east of the
# SDA via to a VBAT_PROT stitch via of the protected-battery pour. The
# old motor-rail lane on In3 is freed.
SENSE_VIA = (31.2, 57.45)
SENSE_TOP = ((33.0, 60.3), (33.0, 59.45), SENSE_VIA)
SENSE_IN1 = (SENSE_VIA, (31.1, 57.55), (31.1, 60.3), (32.9, 62.1), (32.9, 64.6),
             (34.6, 64.6), (35.6, 65.6), (35.6, 66.8), (37.95, 67.45))


def remove_retired(board):
    for net, segments in RETIRED_TOP.items():
        remove_tracks(board, net, pcb.F_Cu, segments)
    for (layer, net), segments in RETIRED_INNER.items():
        remove_tracks(board, net, layer, segments)
    wanted = set(RETIRED_VIAS)
    for item in list(board.GetTracks()):
        if item.GetNetname() in RETIRED_NETS:
            board.RemoveNative(item)
        elif isinstance(item, pcb.PCB_VIA):
            key = item.GetNetname(), xy(item.GetPosition())
            if key in wanted:
                board.RemoveNative(item)
                wanted.remove(key)
    if wanted:
        raise ValueError(f'Missing retired vias: {wanted}')


def route_sense(contract, board, top=SENSE_TOP, inner=None, layer=1):
    copper = Copper(contract, board)
    copper.via('VBAT_PROT', top[-1])
    copper.track('VBAT_PROT', 0, list(top))
    if inner:
        copper.track('VBAT_PROT', layer, list(inner))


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
    root, symbols = schematic(draft)

    board = pcb.LoadBoard(str(source))
    before = main_fill(board)
    remove_retired(board)
    update_parts(board, contract, {}, root, symbols, draft.nc_names)
    route_sense(contract, board, inner=SENSE_IN1)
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
        raise ValueError('Unexpected partial monitor removal in positions.csv')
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
    parser.add_argument('--base', type=Path, help='routed PCB before D99')
    parser.add_argument('--install', action='store_true', help='install the checked staged board')
    args = parser.parse_args()
    contract = Contract(E / 'pdn')
    if args.install:
        install(contract)
    else:
        stage(contract, args.base or contract.pcb)


if __name__ == '__main__':
    main()
