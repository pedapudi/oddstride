#!/usr/bin/env python3
"""Repair the adopted routed board with explicit copper edits."""
from finish_pdn import Copper, E, fill, pcb, xy, overlaps

from common import Contract

def remove_tracks(board, net, layer, endpoints):
    """Remove exactly the named segments of the adopted board."""
    wanted = {frozenset(points) for points in endpoints}
    found = []
    for item in board.GetTracks():
        if item.GetNetname() == net and item.GetLayer() == layer:
            key = frozenset((xy(item.GetStart()), xy(item.GetEnd())))
            if key in wanted:
                found.append((key, item))
    if {key for key, _ in found} != wanted:
        raise ValueError(f'Missing {net} segments: {wanted - {key for key, _ in found}}')
    for _, item in found:
        board.RemoveNative(item)


def repair(contract, board):
    # The wide west-side RAW entry is on F. Put the northbound fault signal
    # in the B slot beside CHOP_DRV_OUT, which already divides the B pour.
    remove_tracks(board, 'FAULT_N', pcb.F_Cu, [
        [(20.3, 68.7), (20.3, 89.5)], [(20.3, 89.5), (20.95, 90.15)],
    ])
    copper = Copper(contract, board)
    copper.via('FAULT_N', (20.95, 69.8))
    copper.via('FAULT_N', (21.6, 90.9))
    copper.track('FAULT_N', 0, [(20.3, 68.7), (20.3, 69.25), (20.85, 69.8)])
    copper.track('FAULT_N', 5, [(20.85, 69.8), (20.85, 90.15), (21.6, 90.9)])
    copper.track('FAULT_N', 0, [(21.6, 90.9), (20.95, 90.15)])

    # Join the test-point plane to the expander supply across the In4 slot.
    copper.stub('TP_5V_PRI', 1, (79.0, 94.25))
    copper.track('+5V_PRI', 4, [(79.0, 94.25), (79.0, 93.7), (80.85, 91.85)])

    # The two shield terminals share a designation. Join both to the plane.
    for pad in copper.footprints['SW_ONBOARD_MASTER_PWR'].Pads():
        if pad.GetNumber() == 'SH':
            pad.SetLocalZoneConnection(pcb.ZONE_CONNECTION_FULL)
    return copper


def open_mode_escape(contract, board):
    remove_tracks(board, 'PWR_GND', pcb.F_Cu, [
        [(46.4, 97.6), (47.05, 98.25)], [(47.05, 98.25), (49.15, 98.25)],
        [(37.87, 106.58), (37.87, 106.58)],
    ])
    copper = Copper(contract, board)
    copper.stub('Q_OV_14S', 2, (47.03, 97.91))
    copper.track('PWR_GND', 0, [(46.4, 97.6), (46.4, 98.2), (46.725, 98.525),
                                (46.9, 98.7), (47.43, 98.7), (47.88, 98.25), (49.15, 98.25)])
    copper.stub('U_CMP_C', 7, (42.0, 93.415), [(42.55, 92.865)])
    copper.stub('C_CB', 2, (36.78, 106.73))
    copper.stub('Q_UV_14S', 1, (37.803, 106.94))
    copper.track('MODE14', 1, [(47.03, 97.91), (53.65, 107.2)])
    copper.track('MODE14', 1, [(42.0, 93.415), (42.0, 95.7), (43.25, 96.95),
                               (46.07, 96.95), (47.03, 97.91)])
    copper.track('MODE14', 1, [(37.803, 106.94), (37.803, 106.497),
                               (44.15, 100.15), (47.03, 97.91)])
    return copper


def open_midpoint_escape(contract, board):
    # Replace the long top-side 5 V stubs with local drops into the In4 plane.
    remove_tracks(board, '+5V_PRI', pcb.F_Cu, [
        [(57.05, 103.95), (57.05, 106.7)], [(57.05, 106.7), (57.45, 107.1)],
        [(57.45, 107.1), (57.45, 108.1)], [(57.45, 108.1), (57.95, 108.6)],
        [(57.95, 108.6), (57.95, 110.0)], [(57.95, 110.0), (58.4, 110.45)],
        [(54.1, 110.1), (54.55, 110.55)], [(54.55, 110.55), (57.15, 110.55)],
        [(57.15, 110.55), (57.85, 109.85)],
    ])
    copper = Copper(contract, board)
    copper.stub('C_CMP_MID', 1, (57.05, 104.29))
    copper.stub('R_MIDOK_PU', 1, (54.1, 110.26))
    copper.stub('R_MID_B', 1, (57.706, 110.946), [(57.105, 110.345)])
    copper.stub('R_VW_B', 1, (57.1, 106.88))
    copper.track('VW_LO', 1, [(57.1, 106.88), (57.9, 106.08), (57.9, 100.85), (58.8, 99.95)])
    copper.track('MID_SNS', 4, [(57.706, 110.946), (57.052, 111.6), (48.7, 111.6),
                                 (47.85, 110.75), (47.85, 108.3)])
    return copper


def open_buck_escape(contract, board):
    # The backside DONE trace fenced both bypass pads together with the
    # In4 supply. Step it below the bypass so both vias clear the switch node.
    remove_tracks(board, 'DONE', pcb.B_Cu, [
        [(83.9, 97.7), (79.8, 97.7)], [(87.6, 101.4), (83.9, 97.7)],
    ])
    copper = Copper(contract, board)
    copper.track('DONE', 5, [(79.8, 97.7), (80.65, 98.55), (84.75, 98.55), (87.6, 101.4)])
    copper.stub('C_B5_VCC', 2, (81.37, 97.7))
    copper.stub('C_B5_VCC', 1, (83.32, 97.81))
    copper.stub('U_BUCK_5V', 6, (82.475, 101.635))
    copper.track('BUCK5_VCC', 1, [(83.32, 97.81), (83.32, 100.79), (82.475, 101.635)])
    return copper


def repair_reference_and_precharge_ground(contract, board):
    # This In4 branch feeds the low-current buck. Its jog leaves space for
    # the precharge switch's plane drop without cutting the AUX clip approach.
    remove_tracks(board, 'VBAT_AUX', pcb.In4_Cu, [[(84.8, 97.35), (94.25, 97.35)]])
    copper = Copper(contract, board)
    copper.track('VBAT_AUX', 4, [(84.8, 97.35), (86.25, 97.35), (87.0, 98.1),
                                 (88.65, 98.1), (89.4, 97.35), (94.25, 97.35)])
    copper.via('PWR_GND', (87.25, 97.12))

    # The IC's reference pad has an in-pad landing between the DONE escape
    # and the WIN pull-up. This via needs the same fill and cap as the tabs.
    copper.via('REF25', (64.475, 92.5))
    copper.stub('U_CMP_A', 6, (53.025, 92.635))
    copper.track('REF25', 1, [(53.025, 92.635), (53.025, 95.0), (53.575, 95.55),
                              (57.3, 95.55), (58.05, 94.8), (64.475, 94.8), (64.475, 92.5)])
    return copper


def repair_precharge_sense(contract, board):
    # The two window-divider signals crossed both prospective pad drops.
    # Move them around the landings on their existing copper layers.
    remove_tracks(board, 'VW_HI', pcb.In3_Cu, [[(69.1, 96.25), (64.35, 101.0)]])
    remove_tracks(board, 'VW_LO', pcb.B_Cu, [[(69.1, 96.25), (65.55, 99.8)]])
    copper = Copper(contract, board)
    copper.track('VW_HI', 3, [(69.1, 96.25), (69.65, 96.8), (69.65, 98.43), (69.05, 99.03),
                              (68.32, 99.03), (67.56, 98.27), (66.75, 98.27), (66.1, 98.92),
                              (64.35, 100.67), (64.35, 101.0)])
    copper.track('VW_LO', 5, [(69.1, 96.25), (69.1, 96.91), (67.3, 96.91), (66.2, 98.01),
                              (66.2, 99.15), (65.55, 99.8)])
    copper.via('FAULT_N', (67.46, 97.63))
    copper.track('FAULT_N', 1, [(67.46, 97.63), (67.46, 94.86), (65.85, 93.25)])
    copper.via('VPROT_DIV', (66.995, 98.93))
    copper.track('VPROT_DIV', 4, [(66.995, 98.93), (67.4, 98.93), (68.12, 98.21),
                                 (68.12, 97.35), (67.73, 96.96), (67.73, 95.47), (70.15, 93.05)])
    return copper


def repair_chopper_indication_and_sense(contract, board):
    # The brake indication crosses above the FET gates and turns south in
    # the east signal column. It stays out of the west battery-entry copper.
    remove_tracks(board, 'BAT_ID', pcb.In3_Cu, [[(24.05, 96.0), (34.2, 106.15)]])
    copper = Copper(contract, board)
    copper.via('CHOP_LED_SINK', (70.4, 37.65))
    copper.track('CHOP_LED_SINK', 4, [(33.9, 41.0), (36.7, 38.2), (64.5, 38.2),
                                     (66.05, 36.65), (69.4, 36.65), (70.4, 37.65)])
    copper.track('CHOP_LED_SINK', 1, [(70.4, 37.65), (70.4, 38.1), (72.4, 40.1),
                                     (72.4, 79.6), (72.15, 79.85), (72.15, 83.5),
                                     (73.05, 84.4), (78.5, 84.4), (79.45, 85.35),
                                     (82.45, 85.35), (82.65, 85.55)])

    # Jog the ID track on In3 off the chopper divider's VBUS landing.
    copper.track('BAT_ID', 3, [(24.05, 96.0), (30.0, 101.95), (31.15, 101.95),
                              (33.45, 104.25), (33.45, 105.4), (34.2, 106.15)])
    copper.via('VBUS_MOTOR', (32.175, 104.0))
    copper.track('VBUS_MOTOR', 4, [(32.175, 104.0), (34.0, 105.825), (34.65, 105.825),
                                  (35.675, 104.8), (43.7, 104.8), (44.0, 104.5),
                                  (47.1, 104.5), (48.5, 104.55), (54.35, 104.55),
                                  (54.6, 104.8), (54.6, 106.1), (55.4, 106.9)])


def main():
    contract = Contract(E / 'pdn')
    # Use the adopted PCB in the output project so the original clearance
    # rules and netclass assignments govern zone fill and schematic parity.
    board = pcb.LoadBoard(str(contract.pcb))
    repair(contract, board)
    open_mode_escape(contract, board)
    open_midpoint_escape(contract, board)
    open_buck_escape(contract, board)
    repair_reference_and_precharge_ground(contract, board)
    repair_precharge_sense(contract, board)
    repair_chopper_indication_and_sense(contract, board)
    if problems := overlaps(board):
        raise ValueError(f'Courtyard overlaps: {problems}')
    fill(board)
    pcb.SaveBoard(str(contract.pcb), board)


if __name__ == '__main__':
    main()
