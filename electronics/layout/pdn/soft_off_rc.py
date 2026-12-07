#!/usr/bin/env python3
"""Fit the D85 comparator holds onto the routed motor core."""
import argparse
import json
import os
from pathlib import Path

from common import Contract, LAYERS, pcb, shape, vec
from copper import add_zone
from finish_pdn import Copper, fill, xy
from gen import schematic
from shapely.geometry import Polygon
from shapely.ops import unary_union
from soft_adopt import update_parts

PLACEMENT = {
    'U_OFF_CMP': (92.5, 72, 0),
    'C_OFF_BYP': (97.65, 69.6, 90),
    'R_OFF_TH_HI': (92.7, 68.4, 0),
    'R_OFF_TH_LO': (92.55, 76.4, -90),
    'R_OFF_MOTOR': (87.2, 71.6, 0),
    'R_OFF_PC': (97.6, 72.9, 90),
    'C_OFF_MOTOR': (86.45, 74.0, 180),
    'C_OFF_PC': (95.7, 76.65, 180),
    'D_OFF_RESET': (89.5, 76.75, 0),
    'D_OFF_OR': (116.8, 77.5, 90),
    'Q_OFF_HOLD': (112.55, 77.5, 90),
    'R_OFF_GATE': (109.65, 77.5, 90),
    'R_OFF_PULL': (120.3, 77.5, 90),
    'R_OFF_RESET': (85.9, 77.15, 0),
    'Q_OFF_SENSE': (89.5, 67.3, 90),
    'R_OFF_P6': (86.25, 69.3, 0),
}

# Cut the two former master feeds at their branch roots.
REMOVED = {
    ('MASTER_SRC', 3): {
        (52.7, 112.4), (52.8, 112.3), (62.25, 110.8), (62.25, 106.45),
    },
    ('SYS_PWR_EN', 0): {(64.0, 109.5), (65.4, 110.9)},
    ('SYS_PWR_EN', 2): {(54.3, 112.5), (54.3, 112.05)},
    ('PWR_GND', 0): {(87.8625, 90.975), (87.15, 90.9)},
}


def remove_master_escapes(board):
    for item in list(board.GetTracks()):
        key = item.GetNetname(), LAYERS.index(item.GetLayer())
        ends = {tuple(round(v, 5) for v in xy(p)) for p in (item.GetStart(), item.GetEnd())}
        moved_feed = key == ('+5V_PRI', 4) and ends in (
            {(86.3, 54.75), (87.35, 55.8)}, {(87.35, 55.8), (87.35, 77.1)},
            {(87.35, 77.1), (89.0, 78.75)},
        )
        if ends & REMOVED.get(key, set()) or moved_feed:
            board.RemoveNative(item)
        if (isinstance(item, pcb.PCB_VIA) and item.GetNetname() == 'PWR_GND'
                and ends == {(103.85, 79.45)}):
            # Make a signal crossing below the screw exclusion. The next
            # ground stitch stays on the same side of the AUX power path.
            item.SetPosition(vec(103.85, 80.65))


def reinforce_fuse_feed(board):
    """Join the two existing In4.Cu branch pours through the precharge vias."""
    names = {'Protected feed around clamp', 'Protected bulk feed'}
    sections = [z for z in board.Zones()
                if z.GetLayer() == pcb.In4_Cu and z.GetZoneName() in names
                and z.GetNetname() == 'VBAT_PROT']
    if len(sections) != len(names):
        raise ValueError('Expected two VBAT_PROT branch zones on In4.Cu')
    bridge = Polygon(((76, 58.9), (104.5, 58.9), (104.5, 81),
                      (90.5, 81), (90.5, 71), (76, 71)))
    feed = unary_union([bridge, *(shape(z.Outline()) for z in sections)])
    for section in sections:
        board.RemoveNative(section)
    add_zone(board, 'VBAT_PROT', feed, 4, 5, 'Protected fuse and bulk feed')


def route(c):
    """Route each local timing loop before connecting the board signals."""
    def at(ref_pin):
        return c.at(*ref_pin.split('.')) if isinstance(ref_pin, str) else ref_pin

    def wire(net, layer, *points):
        c.track(net, layer, list(map(at, points)))

    def drop(ref_pin, point, *corners):
        c.stub(*ref_pin.split('.'), point, corners)

    wire('SYS_PWR_EN', 0, (64.0, 107.35), (64.0, 106.95))
    # The former positive contact is now a signal return. A short inner
    # bridge reaches the grounded switch shell across the thermal gap.
    wire('PWR_GND', 4, 'SW_ONBOARD_MASTER_PWR.1', (49.85, 113.2))

    # Both reference inputs share a short top-side link under the SOIC.
    wire('OFF_REF', 0, 'U_OFF_CMP.3', 'U_OFF_CMP.6')
    wire('OFF_REF', 0, 'R_OFF_TH_HI.2', (93.525, 72.635))
    wire('OFF_REF', 0, 'R_OFF_TH_LO.1', (92.55, 72.635))

    wire('OFF_MOTOR_RC', 0, 'U_OFF_CMP.2', (88.26, 71.365), 'R_OFF_MOTOR.2',
         (88.025, 73.425), 'C_OFF_MOTOR.1')
    wire('OFF_MOTOR_RC', 0, 'C_OFF_MOTOR.1', (87.95, 75.1875), 'D_OFF_RESET.1')
    wire('OFF_PC_RC', 0, 'U_OFF_CMP.5', (96.1, 73.905), (96.1, 73.575), 'R_OFF_PC.2')
    wire('OFF_PC_RC', 0, (96.1, 73.905), (96.1, 75.575), 'C_OFF_PC.1')
    drop('D_OFF_RESET.2', (88.25, 77.1))
    drop('C_OFF_PC.1', (97.85, 77.7), (97.275, 77.125))
    wire('OFF_PC_RC', 2, (88.25, 77.1), (88.65, 77.5), (97.65, 77.5), (97.85, 77.7))

    # Collect the comparator's bypass and local supply before the longer runs.
    wire('+5V_PRI', 0, 'U_OFF_CMP.8', (97.37, 70.095), 'C_OFF_BYP.1')
    wire('+5V_PRI', 0, 'R_OFF_PC.1', (98.37, 73.725), (98.9, 73.195),
         (98.9, 71.625), 'C_OFF_BYP.1')
    drop('U_OFF_CMP.8', (95.45, 69.4))
    drop('R_OFF_TH_HI.1', (91.25, 68.35))
    drop('R_OFF_P6.1', (85.35, 70.1))
    wire('+5V_PRI', 0, (85.35, 70.1), (85.35, 70.575), 'R_OFF_MOTOR.1')
    wire('+5V_PRI', 1, (85.35, 70.1), (87.05, 68.4), (91.2, 68.4), (91.25, 68.35),
         (94.4, 68.35), (95.45, 69.4))
    # Bring the precharge logic feed across the split on In2 so the full
    # In4 protected branch reaches the fuse on the new copper.
    wire('+5V_PRI', 2, (86.3, 54.75), (87.35, 55.8), (87.35, 74.9), (86.25, 76.0))
    wire('+5V_PRI', 2, (85.35, 70.1), (87.35, 70.1))

    for pin, point in (
        ('U_OFF_CMP.4', (89.7, 74.7)), ('C_OFF_BYP.2', (98.35, 68.8)),
        ('R_OFF_TH_LO.2', (93.05, 78.3)), ('C_OFF_MOTOR.2', (85.55, 73.15)),
        ('Q_OFF_SENSE.4', (90.55, 65.65)),
        ('Q_OFF_SENSE.1', (88.85, 69.35)),
    ):
        drop(pin, point)
    wire('PWR_GND', 0, 'C_OFF_PC.2', (93.975, 76.9), (92.875, 76.9), 'R_OFF_TH_LO.2')

    wire('MASTER_OFF', 0, 'Q_OFF_SENSE.2', 'Q_OFF_SENSE.5')
    drop('Q_OFF_SENSE.2', (89.5, 67.3))
    wire('MASTER_OFF', 0, 'R_OFF_RESET.2', (86.725, 76.45),
         (90.1375, 76.45), 'D_OFF_RESET.3')
    drop('D_OFF_RESET.3', (91.25, 75.6))
    drop('D_OFF_OR.1', (115.85, 79.1))
    drop('R_OFF_PULL.2', (120.3, 75.85))

    drop('Q_OFF_SENSE.3', (90.85, 67.1))
    drop('Q_OFF_SENSE.6', (88.85, 65.4))
    wire('OFF_REQ_N', 0, 'Q_OFF_SENSE.6', (87.5, 67.7625), (87.5, 68.75), 'R_OFF_P6.2')
    drop('U_PDN_IO_EXP.11', (86.25, 90.975))
    drop('U_OFF_CMP.1', (88.86, 70.52))
    drop('U_OFF_CMP.7', (96.15, 71.32))

    # Place the held-enable switch clear of the plug's swept hand space.
    drop('Q_OFF_HOLD.3', (112.55, 75.85))
    drop('Q_OFF_HOLD.2', (113.5, 79.15))
    drop('R_OFF_GATE.1', (109.65, 79.1))
    drop('R_OFF_PULL.1', (120.3, 79.1))
    drop('D_OFF_OR.2', (117.75, 79.1))
    drop('D_OFF_OR.3', (116.8, 75.8))
    drop('Q_OFF_HOLD.1', (111.6, 79.15))
    drop('R_OFF_GATE.2', (109.65, 75.9))

    # One via at each end of the expander and arm-inhibit runs.
    wire('OFF_REQ_N', 5, (88.85, 65.4), (88.2, 66.05), (88.2, 75.55),
         (87.48, 76.27), (87.48, 78.4), (88.2, 79.12), (88.2, 80.0),
         (88.9, 80.7), (88.9, 84.3), (86.9, 86.3), (86.9, 89.5),
         (86.25, 90.15), (86.25, 90.975))
    wire('WIN', 2, (90.85, 67.1), (89.9, 66.15), (89.9, 65.5),
         (88.35, 63.95), (88.35, 59.8), (88.85, 59.3))
    wire('FAULT_N', 3, (88.86, 70.52), (90.35, 72.01), (90.35, 83.25))
    c.via('FAULT_N', (90.35, 83.25))
    wire('FAULT_N', 4, (90.35, 83.25), (88.0, 85.6), (86.2, 85.6),
         (84.2, 87.6), (84.2, 91.45), (83.45, 92.2))

    # The fuse is fed on F.Cu, In3.Cu, In4.Cu and B.Cu. Cross that branch
    # on In2.Cu and change layers only east of the protected pour.
    wire('MASTER_OFF', 2, (89.5, 67.3), (89.5, 73.5), (91.25, 75.25), (91.25, 75.6))
    wire('MASTER_OFF', 3, (91.25, 75.6), (91.25, 78.7), (91.45, 78.9))
    c.via('MASTER_OFF', (91.45, 78.9))
    wire('MASTER_OFF', 2, (91.45, 78.9), (91.9, 79.35), (107.0, 79.35), (107.25, 79.6))
    c.via('MASTER_OFF', (107.25, 79.6))
    wire('MASTER_OFF', 5, (107.25, 79.6), (109.4, 77.45), (114.2, 77.45), (115.85, 79.1))
    wire('MASTER_OFF', 2, (115.85, 79.1), (115.85, 78.45),
         (117.5, 76.8), (119.35, 76.8), (120.3, 75.85))
    wire('OFF_AUX_HOLD_N', 2, (96.15, 71.32), (96.8, 71.97), (96.8, 75.9),
         (98.0, 77.1), (98.8, 77.1), (100.55, 78.85), (106.12, 78.85), (106.25, 78.72))
    c.via('OFF_AUX_HOLD_N', (106.25, 78.72))
    wire('OFF_AUX_HOLD_N', 3, (106.25, 78.72), (108.38, 78.72), (109.75, 77.35), (116, 77.35),
         (117.75, 79.1))
    wire('OFF_HOLD_GATE', 4, (109.65, 75.9), (110.5, 75.9), (111.6, 77.0), (111.6, 79.15))
    wire('OFF_HOLD_GATE', 4, (110.5, 75.9), (111.5, 74.9), (115.9, 74.9), (116.8, 75.8))

    # The two switch contacts share one signal. The original held enable
    # trunk remains in place from its pull-down to both regulators.
    drop('R_OFF_RESET.1', (85.15, 77.85))
    wire('MASTER_CONTACT', 2, 'SW_ONBOARD_MASTER_PWR.2', (54.3, 112.19),
         (54.91, 111.58), (58.91, 111.58), (59.19, 111.3), (60.20, 111.3), (61.35, 110.15),
         (64.12, 110.15), 'J_MASTER_PWR.2')   # the KF128 pad of that time; D104 moved the pad, see gh_signals.py
    c.via('MASTER_CONTACT', (60.20, 111.3))
    c.via('MASTER_CONTACT', (66.15, 104.3))
    wire('MASTER_CONTACT', 4, (60.2, 111.3), (60.2, 109.5), (62.45, 109.5),
         (66.15, 105.8), (66.15, 104.3))
    wire('MASTER_CONTACT', 1, (66.15, 104.3), (66.15, 102.55), (67.1, 101.6),
         (73.7, 101.6), (74.6, 100.7), (74.6, 99.25), (76.65, 97.2),
         (79.2, 97.2), (79.55, 96.85), (83.6, 96.85),
         (85.25, 95.2), (85.25, 92.5), (85.15, 92.4), (85.15, 90.7), (85.3, 90.55))
    c.via('MASTER_CONTACT', (85.3, 90.55))
    wire('MASTER_CONTACT', 3, (85.3, 90.55), (85.55, 90.3), (85.55, 87.2),
         (85.15, 86.8), (85.15, 77.85))
    wire('MASTER_SRC', 1, (61.1, 105.3), (62.5, 105.3), (62.75, 105.05),
         (68.2, 105.05), (68.7, 104.55), (75.4, 104.55), (80.1, 99.85), (86.9, 99.85),
         (87.65, 99.1), (89.15, 99.1), (91.6, 96.65), (91.6, 83.65))
    c.via('MASTER_SRC', (91.6, 83.65))
    c.via('MASTER_SRC', (95.7, 80.15))
    wire('MASTER_SRC', 2, (91.6, 83.65), (95.1, 80.15), (95.7, 80.15))
    wire('MASTER_SRC', 1, (95.7, 80.15), (96.3, 79.55), (106.4, 79.55),
         (107.8, 78.15), (108.7, 78.15), (109.65, 79.1))
    wire('MASTER_SRC', 1, (109.65, 79.1), (110.7, 78.05), (119.25, 78.05), (120.3, 79.1))
    wire('MASTER_SRC', 1, (113.5, 78.05), (113.5, 79.15))
    wire('SYS_PWR_EN', 4, (93.8, 100.0), (102.35, 100.0), (104.55, 97.8),
         (104.55, 93.15), (103.82, 92.42), (103.82, 90.5), (104.3, 90.02),
         (104.3, 81.61), (107.06, 78.85), (108.15, 77.35))
    c.via('SYS_PWR_EN', (108.15, 77.35))
    wire('SYS_PWR_EN', 2, (108.15, 77.35), (108.65, 77.85), (111.6, 77.85),
         (112.55, 76.9), (112.55, 75.85))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--contract', type=Path, default=Path('pdn'))
    parser.add_argument('--placement', action='store_true')
    args = parser.parse_args()
    contract = Contract(args.contract)
    contract.config = Contract('pdn').config
    contract.out = args.output.resolve().parent
    for variable, folder in (('TMPDIR', 'tmp'), ('XDG_CONFIG_HOME', 'config'),
                             ('XDG_CACHE_HOME', 'cache'), ('XDG_DATA_HOME', 'data')):
        directory = contract.out / folder
        directory.mkdir(exist_ok=True)
        os.environ[variable] = str(directory)
    root, symbols = schematic(contract)
    nc = {(entry['ref'], entry['pad']): entry['kicad_net']
          for entry in json.loads((contract.out / 'nc-map.json').read_text())}
    board = pcb.LoadBoard(str(args.source))
    remove_master_escapes(board)
    update_parts(board, contract, PLACEMENT, root, symbols, nc)
    if not args.placement:
        route(Copper(contract, board))
        reinforce_fuse_feed(board)
        fill(board)
    if not pcb.SaveBoard(str(args.output), board):
        raise OSError(f'Could not save {args.output}')


if __name__ == '__main__':
    main()
