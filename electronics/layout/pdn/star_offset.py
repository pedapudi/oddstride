#!/usr/bin/env python3
"""Measure the motor-current component of the link ground offset (D102: J_LINK_PWR pin 2 and J_LINK_SIG pin 2)."""
import argparse
from pathlib import Path

from finish_pdn import E
import numpy as np
from post import Board, Network


def offset(path, cell):
    board = Board(path, cell)
    contacts = ['J_LINK_PWR.2', 'J_LINK_SIG.2']
    terminals = {name: board.pad_list([name]) for name in contacts}
    for name in ('P_BAT_MINUS', 'P_OUT_MINUS', 'P_OUT_MINUS_2'):
        terminals[name] = board.pad_list([f'{name}.*'])
    return_net = Network(board, 'PWR_GND', terminals, .018)
    # Match the main 60 A model: 100 °C copper and equal current on the two lugs.
    rho = 1.724e-8 * (1 + .00393 * (100 - 20))
    weights = return_net.weights(board.st['t_mm'] * 1e-3 / rho, 1e-3 / rho)
    currents = np.zeros(return_net.n)
    for name in ('P_OUT_MINUS', 'P_OUT_MINUS_2'):
        currents[return_net.term[name]] = 30
    star = return_net.term['P_BAT_MINUS']
    currents[star] = -60
    volts = return_net.solve(weights, currents, [star])[:, 0]
    return {name: round(1000 * volts[return_net.term[name]], 3) for name in terminals if name != 'P_BAT_MINUS'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pcb', type=Path, nargs='?', default=E / 'tools/out/pdn/pdn.kicad_pcb')
    parser.add_argument('--cell-mm', type=float, default=.5)
    args = parser.parse_args()
    for terminal, millivolts in offset(args.pcb, args.cell_mm).items():
        print(f'{terminal} {millivolts:.3f} mV at 60 A relative to P_BAT_MINUS')
