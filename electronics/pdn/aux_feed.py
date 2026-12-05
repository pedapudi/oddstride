#!/usr/bin/env python3
"""Calculate the trial computer-feed ramp and pilot-loop timing."""
import csv
import itertools
import re
from math import log
from pathlib import Path

import numpy as np
from scipy.linalg import expm


BOARD = Path(__file__).resolve().parent
GATE_CAP = 47e-9 / 2
GATE_CAP_TOL = .05 + 65 * 30e-6
GATE_CURRENT = (15e-6, 22e-6, 35e-6)
ENABLE_R = 2.2e6
ENABLE_C = 33e-9


def computer_input():
    """Read the current companion BOM and apply its tolerance policy."""
    with (BOARD.parent / 'pdn2' / 'parts.csv').open(newline='') as source:
        parts = {p['ref']: p['value'] for p in csv.DictReader(source) if p['populate'] == '1'}

    def microfarads(value):
        return float(re.match(r'([\d.]+)uF', value)[1]) * 1e-6

    ceramic = sum(microfarads(value) for ref, value in parts.items()
                  if re.fullmatch(r'C_BUCK_HF_\d+', ref))
    bypass = float(re.match(r'([\d.]+)nF', parts['C_BUCK_HOT'])[1]) * 1e-9
    polymer = microfarads(parts['C_BUCK_IN'])
    return ceramic + bypass, polymer


def ramp_bounds():
    """Bound slew as gate source current divided by effective capacitance."""
    slowest = GATE_CURRENT[0] / (GATE_CAP * (1 + GATE_CAP_TOL) + 6e-9)
    nominal = GATE_CURRENT[1] / GATE_CAP
    fastest = GATE_CURRENT[2] / (GATE_CAP * (1 - GATE_CAP_TOL))
    return slowest, nominal, fastest


def link_charge(slew, voltage, ceramics, polymer, inductance, feed_r, damping_r):
    """Solve both phases of the cable, ceramic bank and damped reservoir."""
    mat = np.array([[-feed_r / inductance, -1 / inductance, 0],
                    [1 / ceramics, -1 / (damping_r * ceramics), 1 / (damping_r * ceramics)],
                    [0, 1 / (damping_r * polymer), -1 / (damping_r * polymer)]])
    # The supply voltage and its slope are two more state variables.
    ramp = np.zeros((5, 5))
    ramp[:3, :3] = mat
    ramp[0, 3] = 1 / inductance
    ramp[3, 4] = 1
    hold = ramp[:4, :4]
    samples = []
    if slew is None:
        # The loop may close before the power contacts. If those contacts
        # close after the local feed finishes its ramp, pdn2 sees this step.
        final = np.array([0., 0., 0., voltage, 0.])
    else:
        duration = voltage / slew
        initial = np.array([0., 0., 0., 0., slew])
        samples.extend((expm(ramp * t) @ initial)[:3]
                       for t in np.geomspace(.1e-6, duration, 120))
        final = expm(ramp * duration) @ initial
    samples.extend((expm(hold * t) @ final[:4])[:3]
                   for t in np.geomspace(.1e-6, .004, 120))
    states = np.column_stack(samples)
    return (float(states[0].max()), float(states[1].max()),
            float(((states[1] - states[2]) / damping_r).max()))


def contact_bounds():
    """Time from loop closure until the controller enable crosses threshold."""
    on_times = []
    for r_scale, c_scale, five, leak, threshold, initial in itertools.product(
            (.9835, 1.0165), (.90 * .85 * .95, 1.10 * 1.15), (4.75, 5.25),
            (-1.08e-6, 1.08e-6), (1.32, 1.38), (0., .65)):
        r = ENABLE_R * r_scale
        c = ENABLE_C * c_scale
        final = five - .02 + leak * r
        on_times.append(r * c * log((final - initial) / (final - threshold)))
    # The silicon reset diode sees less than 6 mA and returns the 33 nF
    # timer through the 1 kΩ load. Use 0.95 V as a cold forward-drop bound.
    off = 1.0165e3 * ENABLE_C * 1.10 * 1.15 * log((5.25 - .95) / (1.22 - .95))
    return min(on_times), max(on_times), off


def main():
    ceramics, polymer = computer_input()
    maximum_c = ceramics * 1.10 * 1.15 + polymer * 1.20
    print(f'Computer board input {1e6*(ceramics+polymer):.2f} uF nominal, {1e6*maximum_c:.2f} uF maximum')
    slow, nominal, fast = ramp_bounds()
    print(f'Slew {nominal/1000:.3f} V/ms nominal, {slow/1000:.3f}–{fast/1000:.3f} V/ms limits')
    print(f'58.8 V rise, {1e3*58.8/fast:.1f}–{1e3*58.8/slow:.1f} ms')
    print(f'Capacitor inrush bound {maximum_c*fast:.3f} A and ramp energy {maximum_c*58.8**2/2:.3f} J')
    cases = list(itertools.product((10.1e-6, ceramics*1.10*1.15), (.50e-6, 2.30e-6),
                                   (.008, .077), (.4406, .4744)))
    corners = [link_charge(fast, 58.8, c, polymer*1.20, l, r, rd) for c, l, r, rd in cases]
    current, voltage, damp = np.max(corners, axis=0)
    print(f'Cable/RLC result {current:.3f} A total, {voltage:.3f} V peak, {damp:.3f} A reservoir')
    print(f'Peak dissipation in one 220 mΩ damper: {.2222*damp**2:.4f} W')
    late_contact = [link_charge(None, 58.8, c, polymer*1.20, l, r, rd) for c, l, r, rd in cases]
    _, _, late_current = np.max(late_contact, axis=0)
    print(f'Late power contact after the ramp: {late_current:.1f} A reservoir, '
          f'{.2222*late_current**2/1000:.2f} kW in one damper')
    print(f'Power-good guard after nominal rail endpoint: at least {5-1.7/slow*1000:.2f} ms, before cable settling')
    mn, mx, off = contact_bounds()
    print(f'Closure qualifier {mn*1000:.1f}–{mx*1000:.1f} ms, EN discharge under {off*1000:.3f} ms after gate opens')
    assert fast <= 2000 and maximum_c * fast < .5 and 5 - 1.7 / slow * 1000 >= 1
    assert voltage < 59 and current < .5 and mn > 1e-3 and off < .001


if __name__ == '__main__':
    main()
