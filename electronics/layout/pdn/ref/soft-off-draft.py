#!/usr/bin/env python3
"""Preserve the D85 shutdown placement and checked route draft for review."""
import argparse
import json
import os
from pathlib import Path

from finish_pdn import Copper, LAYERS, fill, pcb, vec, xy
from common import Contract
from gen import schematic
from soft_adopt import update_parts

POSITIONS = {
    'Q_MASTER_ON': (110.3, 77.6, 0),
    'Q_MASTER_SNS': (114.3, 77.6, 0),
    'D_MASTER_OR': (118.3, 77.6, 0),
    'Q_HOLD_N': (122.3, 77.6, 0),
    'Q_HOLD_P': (126.45, 77.65, 180),
    'R_MASTER_SW_PD': (108.7, 73.95, 0),
    'R_MASTER_ON_PU': (111.2, 75.05, 0),
    'R_MASTER_PU': (99.0, 69.4, 0),
    'R_HOLD_BASE': (128.85, 74.25, 90),
    'R_HOLD_BE': (125.97, 75.08, 0),
    'R_MASTER_P6_ISO': (85.95, 77.0, 0),
    'Q_MASTER_WIN': (87.7, 61.25, 90),
    'Q_MOTOR_TIMEOUT': (91.7, 65.0, 0),
    'Q_PC_TIMEOUT': (91.02, 57.87, 180),
    'R_HOLD_EN_PU': (91.46, 61.4, 90),
    'R_HOLD_EN_PD': (93.55, 60.72, 90),
    'U_HOLD_RESET': (94.95, 57.9, 180),
    'U_OFF_CLOCK': (89.1, 77.05, 0),
    'R_OFF_CLOCK': (92.85, 76.6, -90),
    'C_OFF_CLOCK': (96.0, 78.0, 0),
    'R_OFF_TH_HI': (84.6, 68.5, 90),
    'R_OFF_TH_LO': (85.85, 71.6, 90),
    'R_OFF_TH_FB': (85.15, 74.55, 90),
    'U_OFF_COUNTER': (92.0, 71.35, 270),
    'C_OFF_BYP_CLOCK': (97.6, 70.95, 0),
    'C_OFF_BYP_COUNTER': (97.7, 75.55, -90),
}

OBSOLETE = {
    ('PWR_GND', 0): {(87.8625, 90.975), (87.15, 90.9)},
    ('SYS_PWR_EN', 2): {(54.3, 112.05), (54.3, 112.5)},
    ('SYS_PWR_EN', 0): {(65.4, 110.9), (64.0, 109.5)},
}


def point(value):
    return tuple(round(v, 5) for v in xy(value))


STITCH_MOVES = {
    (127.35, 76.7): (126.3, 75.75),
    (128.95, 76.95): (128.95, 77.75),
    (128.95, 72.95): (129.15, 72.1),
    (103.85, 79.45): (103.85, 80.7),
}


def strip_escapes(board):
    for item in list(board.GetTracks()):
        net = item.GetNetname()
        if net == 'PWR_GND' and isinstance(item, pcb.PCB_VIA):
            if target := STITCH_MOVES.get(point(item.GetPosition())):
                item.SetPosition(vec(*target))
        ends = {point(item.GetStart()), point(item.GetEnd())}
        if ends & OBSOLETE.get((net, LAYERS.index(item.GetLayer())), set()):
            board.RemoveNative(item)


# Signal vias give the timing loops a short return to In1.Cu and In2.Cu.
LANDINGS = {
    'R_MASTER_SW_PD.2': (109.8, 73.5),
    'R_MASTER_ON_PU.1': (110.425, 74.11), 'R_MASTER_ON_PU.2': (112.0, 74.15),
    'R_MASTER_PU.1': (97.75, 69.4), 'R_MASTER_PU.2': (100.5, 69.4),
    'Q_MASTER_ON.1': (108.65, 76.65), 'Q_MASTER_ON.3': (111.5, 78.85),
    'Q_MASTER_SNS.1': (112.8, 76.2), 'Q_MASTER_SNS.3': (115.32, 76.25),
    'D_MASTER_OR.1': (117.25, 75.65), 'D_MASTER_OR.3': (119.7, 76.4),
    'Q_HOLD_N.1': (120.4625, 76.65), 'Q_HOLD_N.3': (123.64, 76.25),
    'Q_HOLD_P.1': (128.35, 78.55), 'Q_HOLD_P.2': (127.9875, 77.1),
    'Q_HOLD_P.3': (124.8, 77.65),
    'R_HOLD_BE.1': (125, 74.3), 'R_HOLD_BE.2': (126.95, 74.25),
    'R_HOLD_BASE.1': (129.05, 75.25), 'R_HOLD_BASE.2': (128.65, 72.725),
    'R_MASTER_P6_ISO.1': (84.25, 77.05), 'R_MASTER_P6_ISO.2': (86.675, 75.5),
    'U_PDN_IO_EXP.11': (86.25, 91.025),
    'Q_MASTER_WIN.1': (86.0, 61.9), 'Q_MASTER_WIN.2': (89.35, 62.3875),
    'Q_MASTER_WIN.3': (86.7, 58.9125),
    'Q_MOTOR_TIMEOUT.1': (90.0, 63.9), 'Q_MOTOR_TIMEOUT.2': (90.5, 66.7),
    'Q_MOTOR_TIMEOUT.3': (93.0, 65.6),
    'Q_PC_TIMEOUT.1': (93.5575, 58.72), 'Q_PC_TIMEOUT.2': (93.2, 56.9),
    'Q_PC_TIMEOUT.3': (89.5625, 57.7),
    'R_HOLD_EN_PU.1': (94.05, 63.2), 'R_HOLD_EN_PU.2': (93.06, 60.775),
    'R_HOLD_EN_PD.1': (92.9, 61.525), 'R_HOLD_EN_PD.2': (94.35, 58.895),
    'U_HOLD_RESET.1': (96.8, 58.2), 'U_HOLD_RESET.2': (96.8, 56.0),
    'U_HOLD_RESET.3': (93.3125, 57.7),
    'U_OFF_CLOCK.1': (88.0125, 75.65), 'U_OFF_CLOCK.2': (88.8125, 76.85),
    'U_OFF_CLOCK.3': (88.55, 78.46), 'U_OFF_CLOCK.4': (90.9875, 78.45),
    'U_OFF_CLOCK.5': (90.2875, 75.35),
    'R_OFF_CLOCK.1': (93.25, 75.175), 'R_OFF_CLOCK.2': (92.7, 78.15),
    'C_OFF_CLOCK.1': (93.225, 78.65), 'C_OFF_CLOCK.2': (96.175, 78.7),
    'R_OFF_TH_HI.1': (83.9, 69.425), 'R_OFF_TH_HI.2': (85.35, 67.0),
    'R_OFF_TH_LO.1': (86.15, 73.525), 'R_OFF_TH_LO.2': (85.9, 69.9),
    'R_OFF_TH_FB.1': (84.55, 76.1), 'R_OFF_TH_FB.2': (84.55, 73.325),
    'U_OFF_COUNTER.2': (95.175, 67.75), 'U_OFF_COUNTER.6': (90.095, 67.55),
    'U_OFF_COUNTER.8': (86.655, 68.625), 'U_OFF_COUNTER.11': (90.095, 74.575),
    'U_OFF_COUNTER.12': (91.365, 74.775), 'U_OFF_COUNTER.16': (96.445, 74.7),
    'C_OFF_BYP_CLOCK.1': (96.825, 71.85), 'C_OFF_BYP_CLOCK.2': (98.375, 71.85),
    'C_OFF_BYP_COUNTER.1': (97.65, 72.95), 'C_OFF_BYP_COUNTER.2': (97.75, 76.0),
}


def route(c):
    for pad, target in LANDINGS.items():
        ref, number = pad.split('.')
        c.stub(ref, number, target)
    route_timers(c)
    route_master(c)


def path(c, net, layer, *points):
    c.track(net, layer, [LANDINGS.get(p, p) if isinstance(p, str) else p for p in points])


def route_timers(c):
    # Keep the timing-capacitor loop beside the comparator and the
    # short-stage output next to the motor inhibit transistor.
    path(c, 'OFF_CLK', 2, 'U_OFF_CLOCK.1', (88.6, 75.1), 'U_OFF_COUNTER.11')
    path(c, 'OFF_CLK', 3, 'U_OFF_COUNTER.11', (90.5, 74.1), (92.35, 74.1), 'R_OFF_CLOCK.1')
    path(c, 'OFF_CLK', 3, 'U_OFF_CLOCK.1', (87.9, 76.85), (86.95, 76.85), 'R_OFF_TH_FB.1')
    path(c, 'OFF_CLK_RC', 4, 'U_OFF_CLOCK.4', (92.4, 78.45), 'R_OFF_CLOCK.2')
    path(c, 'OFF_CLK_RC', 4, 'R_OFF_CLOCK.2', 'C_OFF_CLOCK.1')
    path(c, 'OFF_CLK_TH', 5, 'U_OFF_CLOCK.3', (86.12, 77.22), 'R_OFF_TH_FB.2')
    path(c, 'OFF_CLK_TH', 5, 'R_OFF_TH_FB.2', 'R_OFF_TH_LO.2')
    path(c, 'OFF_CLK_TH', 2, 'R_OFF_TH_LO.2', 'R_OFF_TH_HI.2')
    path(c, 'WIN', 0, 'Q_MASTER_WIN.3', (87.09, 59.3), (88.85, 59.3))
    path(c, 'FAULT_N', 5, 'Q_MOTOR_TIMEOUT.3', (95.6, 66.6), (95.6, 74.9), (93.0, 79.0),
         (91.2, 79.65), (90.6, 82.4), (88.1, 84.9), (85.5, 85.65),
         (84.2, 86.95), (84.2, 89.9))
    path(c, 'MOTOR_TIMEOUT', 1, 'U_OFF_COUNTER.6', (89.5, 66.85), (89.5, 64.4), 'Q_MOTOR_TIMEOUT.1')
    path(c, 'PC_TIMEOUT', 5, 'U_OFF_COUNTER.2', (94.1, 65.95), (93.75, 64.05), (93.55, 63.55), 'Q_PC_TIMEOUT.1')
    path(c, 'HOLD_EN', 1, 'Q_PC_TIMEOUT.3', (89.2, 56.65), (89.2, 55.4), (90.6, 54.0), (94.7, 54.0), 'U_HOLD_RESET.2')
    path(c, 'HOLD_EN', 1, 'Q_PC_TIMEOUT.3', (90.65, 58.0), (91.4, 58.9), (91.4, 61.15), 'R_HOLD_EN_PD.1')
    path(c, 'HOLD_EN', 4, 'R_HOLD_EN_PD.1', 'R_HOLD_EN_PU.2')
    path(c, '+5V_PRI', 5, 'U_OFF_CLOCK.5', (89.65, 76.8), (89.0, 78.75))
    path(c, '+5V_PRI', 1, 'U_OFF_CLOCK.5', (91.25, 76.05), (95.75, 76.05), 'U_OFF_COUNTER.16')
    path(c, '+5V_PRI', 2, 'U_OFF_COUNTER.16', 'C_OFF_BYP_COUNTER.1')
    path(c, '+5V_PRI', 2, 'C_OFF_BYP_COUNTER.1', 'C_OFF_BYP_CLOCK.1')
    path(c, '+5V_PRI', 4, 'R_OFF_TH_HI.1', (85.15, 69.425), (85.9, 68.0), (86.0, 66.8), (87.35, 66.8))
    path(c, '+5V_PRI', 1, 'U_HOLD_RESET.3', (94.4, 57.7), (95.5, 56.6), (96.0, 55.4), (96.0, 52.775))
    path(c, '+5V_PRI', 3, 'U_HOLD_RESET.3', (90.85, 57.7), (90.85, 62.0), 'R_HOLD_EN_PU.1')


def route_master(c):
    path(c, 'MASTER_P6', 4, 'R_MASTER_P6_ISO.2', (86.7, 81.0), (84.25, 83.45),
         (85.8, 86.8), (84.1, 88.5), (84.1, 90.0), 'U_PDN_IO_EXP.11')
    path(c, 'MASTER_ON_LOGIC', 4, 'R_MASTER_P6_ISO.1', (86.5, 78.1),
         (88.3, 78.1), (90.3, 76.4), 'U_OFF_COUNTER.12')
    path(c, 'MASTER_ON_LOGIC', 2, 'U_OFF_COUNTER.12', (92.5, 76), (95.0, 76), (99.4, 78.95),
         (106.4, 78.95), (109.05, 78.95), 'Q_MASTER_ON.3')
    path(c, 'MASTER_ON_LOGIC', 3, 'R_MASTER_ON_PU.2', (111.5, 75.35), 'Q_MASTER_ON.3')
    path(c, 'MASTER_OFF', 5, 'Q_MASTER_ON.1', (109.38, 77.4), (114.35, 77.4), 'Q_MASTER_SNS.3')
    path(c, 'MASTER_OFF', 4, 'Q_MASTER_ON.1', (107.45, 78.8), (100.8, 78.8), (98.95, 77.95), (97.1, 77.25), (96.4, 70.95), (99.45, 67.9), 'R_MASTER_PU.2')
    path(c, 'MASTER_OFF', 4, 'R_MASTER_PU.2', (97.2, 67.0), (94.0, 66.9), (87.0, 63.65), (85.9, 63.65), 'Q_MASTER_WIN.1')
    path(c, 'MASTER_SW', 1, 'Q_MASTER_SNS.1', (113.45, 75.3), (116.9, 75.3), 'D_MASTER_OR.1')
    path(c, 'HOLD_BASE', 4, 'Q_HOLD_P.1', (125.8, 78.2), (124.6, 76.55), 'R_HOLD_BE.1')
    path(c, 'HOLD_BASE', 4, 'Q_HOLD_P.1', (129.35, 78.55), (129.45, 77.35), (129.45, 76.1), 'R_HOLD_BASE.1')
    path(c, 'HOLD_SINK', 5, 'Q_HOLD_N.3', (124.3, 74.65), (126.225, 73.025), 'R_HOLD_BASE.2')
    path(c, 'MASTER_SW', 2, c.at('SW_ONBOARD_MASTER_PWR', 2), (58.75, 108.05), (61.1, 108.05),
         (64.0, 108.05), c.at('J_MASTER_PWR_SCREW', 2))
    path(c, 'MASTER_SW', 4, c.at('J_MASTER_PWR_SCREW', 2), (67.6, 109.97),
         (70.8, 108.85), (85.7, 108.85), (91.75, 102.80), (91.75, 85.55),
         (98.5, 78.8), (107.0, 78.8), (108.6, 77.2), 'Q_MASTER_SNS.1')
    path(c, 'MASTER_SW', 1, 'Q_MASTER_SNS.1', (111.25, 76.1), c.at('R_MASTER_SW_PD', 1))
    path(c, 'MASTER_SRC', 1, (61.1, 105.3), (64.5, 103.5), (69.1, 103.5),
         (71., 101.6), (87.2, 101.6), (92.2, 96.6), (92.2, 83.7),
         (97.1, 78.8), (106.6, 78.8), (110.2, 78.5), (125.4, 78.5), 'Q_HOLD_P.2')
    path(c, 'SYS_PWR_EN', 5, (93.8, 100.0), (91.85, 98.05), (91.85, 82.4),
         (95.45, 78.8), (106.75, 78.8), (108.95, 77.45),
         (123.45, 77.45), 'Q_HOLD_P.3')
    path(c, 'HOLD_EN', 4, 'R_HOLD_EN_PU.2', (92.9, 62.25), (94.25, 64.6),
         (94.25, 76.3), (97.2, 79.25), (106.8, 79.25), (109.2, 76.85), 'Q_HOLD_N.1')
    path(c, 'MASTER_SRC', 2, 'Q_HOLD_P.2', 'R_HOLD_BE.2')
    path(c, 'SYS_PWR_EN', 2, 'D_MASTER_OR.3', (120.5, 77.5), (122.95, 77.5), 'Q_HOLD_P.3')
    path(c, '+5V_PRI', 4, 'C_OFF_BYP_CLOCK.1', 'R_MASTER_PU.1')
    path(c, '+5V_PRI', 1, 'C_OFF_BYP_CLOCK.1', (96.75, 76.5), (100.1, 78.8),
         (106.85, 78.8), (107.55, 78.1), 'R_MASTER_ON_PU.1')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--contract', type=Path, default=Path('pdn'))
    parser.add_argument('--placement', action='store_true')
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
    strip_escapes(board)
    update_parts(board, contract, POSITIONS, root, symbols, nc)
    if not args.placement:
        route(Copper(contract, board))
        fill(board)
    if not pcb.SaveBoard(str(args.output), board):
        raise OSError(f'Could not save {args.output}')


if __name__ == '__main__':
    main()
