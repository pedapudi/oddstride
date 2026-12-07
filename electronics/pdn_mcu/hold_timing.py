"""D85 timing bounds for the C0G motor timer and one-shot computer timer."""
from itertools import product

from soft_off import (COMPARATOR_OFFSET_V, COMPARATOR_SOURCE_A,
                      MAX_GROUND_LEAKAGE_A, RESET_DIODE_SOURCE_A, RESET_V,
                      SUPPLY_V, charge_time)

RESISTOR_TOL = .01 + 65 * 100e-6
SETTING_TOL = .001 + 65 * 25e-6
REF = ((1 - RESISTOR_TOL) / 2, (1 + RESISTOR_TOL) / 2)
OFFSET = (-COMPARATOR_OFFSET_V, COMPARATOR_OFFSET_V)
LEAK = (-MAX_GROUND_LEAKAGE_A, COMPARATOR_SOURCE_A + RESET_DIODE_SOURCE_A)
CONVERSION_MAX_S = .120
POWER_ON_ALLOWANCE_S = .030
GATE_RELEASE_S = .020


def span(nominal, tolerance):
    return nominal * (1 - tolerance), nominal * (1 + tolerance)


def motor_bounds(resistance, capacitance):
    c_limits = span(capacitance, .05 + 65 * 30e-6)
    times = [charge_time(r, c, v, v * ratio + off, start, leak)
             for r, c, v, ratio, off, start, leak in product(
                 span(resistance, RESISTOR_TOL), c_limits, SUPPLY_V, REF,
                 OFFSET, RESET_V, LEAK)]
    nominal = charge_time(resistance, capacitance, 5, 2.5, .42, 0)
    return nominal, min(times), max(times) + GATE_RELEASE_S


def period(resistance):
    """TPL5110 datasheet Eq. 1 inverted on the 0.1–90 s branch."""
    x = resistance / 100
    return (.1972 * x * x - 19.345 * x + 692.1201) / 100


def computer_bounds(setting, upper, lower, capacitance):
    # The guard still uses the fitted X7R. Only its short filtering delay
    # depends on capacitance. Use cold, bias, aging and initial tolerance.
    c_limits = (capacitance * .90 * .85 * .95 * .50,
                capacitance * 1.10 * 1.15 * 1.04)
    guard_delays = []
    for a, b, c, v, drop, ratio, off, start, leak in product(
            span(upper, RESISTOR_TOL), span(lower, RESISTOR_TOL), c_limits,
            SUPPLY_V, (0, .3), REF, OFFSET, (0, .75), LEAK):
        parallel = a * b / (a + b)
        drive = (v - drop) * b / (a + b)
        threshold = v * ratio + off
        assert drive + parallel * leak > threshold
        assert v * b / (a + b) + parallel * LEAK[1] <= v - 2
        # The TPL5110 DRV pin is rated for the assumed 0.3 V loss at 100 µA.
        assert v / a < 100e-6
        guard_delays.append(charge_time(parallel, c, drive, threshold, start, leak))
    assert min(guard_delays) > CONVERSION_MAX_S + POWER_ON_ALLOWANCE_S
    guard_nominal = charge_time(upper * lower / (upper + lower), capacitance,
                                5 * lower / (upper + lower), 2.5, .17, 0)
    # Oscillator tolerance, temperature and supply specifications plus a
    # 2% allowance for characterization-only setting and aging figures.
    budget = .005 + 65 * 400e-6 + .25 * .004 + .02
    r_min, r_max = span(setting, SETTING_TOL)
    # At the final edge the guard can start anywhere between ground and
    # its largest reset or DRV-low level. The minimum uses the latter.
    minimum = period(r_min) * (1 - budget) - .050 + min(guard_delays)
    maximum = (period(r_max) * (1 + budget) - .050 + max(guard_delays)
               + CONVERSION_MAX_S + POWER_ON_ALLOWANCE_S + GATE_RELEASE_S)
    return period(setting) + .100 - .050 + guard_nominal, minimum, maximum


if __name__ == '__main__':
    print('Motor (nominal, shortest, longest), s:', motor_bounds(2.2e6, 220e-9))
    print('Computer (nominal, shortest, longest), s:',
          computer_bounds(16.9e3, 100e3, 130e3, 22e-6))
