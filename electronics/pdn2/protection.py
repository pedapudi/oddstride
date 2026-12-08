"""Tolerance helpers for the comparator and sequencing calculations (power_sequence.py).

The hardware temperature cutoff (thermistor RT_BUCK against the LM4040A divider, stage 2) left the board on
2026-12-07; its trip calculation (ntc_temperature, thresholds) is kept in superseded/before-circuit-cuts/protection.py.
The thermal stage is now the TMP1075 ALERT on the 12V EXT enable, a register threshold with the sensor's own 1 C
accuracy, checked in verify.py."""
# Basic thick-film resistors: 1 % initial and 100 ppm/K from 25 to 100 C.
BASIC_TOL = .0175


def bounds(nominal, fractional):
    return tuple(nominal * (1 + sign * fractional) for sign in (-1, 1))


def parallel(a, b):
    return a * b / (a + b)


def weighted_voltage(*branches):
    return sum(v / r for v, r in branches) / sum(1 / r for _, r in branches)
