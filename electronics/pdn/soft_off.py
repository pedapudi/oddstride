"""Electrical bounds for the comparator shutdown timers."""
from itertools import product
from math import log

from rail5 import BAND

BASE_TEMP_C = 25
TEMP_RANGE_C = (-40, 85)
SUPPLY_V = BAND   # +5V_PRI (pdn/rail5.py; was 4.75-5.25 V)
COMPARATOR_OFFSET_V = .004
COMPARATOR_SOURCE_A = 50e-9
RESET_DIODE_SOURCE_A = 80e-9
# Minimum assembly insulation at the threshold is about 10 MΩ. Include
# capacitor leakage and board leakage to ground in this measured limit.
MAX_GROUND_LEAKAGE_A = .25e-6
RESET_V = (.15, .75)


def charge_time(r, c, supply, threshold, initial, source_current):
    """Time to reach the trip point with a constant leakage-current bound."""
    asymptote = supply + r * source_current
    return r * c * log((asymptote - initial) / (asymptote - threshold))


def delay_limits(resistance, capacitance, motor):
    """Return nominal, shortest and longest intervals from master opening."""
    drift = max(abs(t - BASE_TEMP_C) for t in TEMP_RANGE_C)
    r_tolerance = .01 + 100e-6 * drift
    fractions = ((1 - r_tolerance) / 2, (1 + r_tolerance) / 2)
    # ±10% initial tolerance, ±15% X7R, 5% allowed aging and the
    # observed capacitance-versus-bias envelope over the timing ramp.
    bias_min, bias_max = (.95, 1.04) if motor else (.96, 1.04)
    c_limits = (capacitance * .90 * .85 * .95 * bias_min,
                capacitance * 1.10 * 1.15 * bias_max)
    r_limits = (resistance * (1 - r_tolerance), resistance * (1 + r_tolerance))
    times = [
        charge_time(r, c, supply, supply * fraction + offset, initial, source)
        for r, c, supply, fraction, offset, initial, source in product(
            r_limits, c_limits, SUPPLY_V, fractions,
            (-COMPARATOR_OFFSET_V, COMPARATOR_OFFSET_V), RESET_V,
            (-MAX_GROUND_LEAKAGE_A, COMPARATOR_SOURCE_A + RESET_DIODE_SOURCE_A))
    ]
    initial = .42 if motor else .40
    return charge_time(resistance, capacitance, 5.0, 2.5, initial, 0), min(times), max(times)


def held_enable(pack_v, master_feed, sys_pulldown, aux_feed, led_base, gate_pull, switch_pull,
                aux_receiver):
    """Conservative loaded enable voltage before the 15 V rail clamps."""
    # Both path resistors load the source while the master is closed.
    load = sum(1 / r for r in (sys_pulldown, aux_feed + aux_receiver,
                               led_base, gate_pull, switch_pull))
    system = pack_v / (1 + master_feed * load)
    return system, system * aux_receiver / (aux_feed + aux_receiver)
