"""D91 continuous-press time from the contact, for -40 to 85 C.

Timer (D91 Basic parts, 2026-12-07): R_OFF_MOTOR charges C_BTN_TIME, a 10 uF 50 V X5R MLCC, from +5V_PRI; the
second half of Q_OFF_SENSE (2N7002DW) holds it discharged through R_BTN_DIS while the button is released. Its gate
is BUTTON_SENSE, which the contact pulls to ground through 100 ohm, so the time starts at the contact (the earlier
analog switch started after the 47 ms press filter). The 4.7 uF acrylic film version is in superseded/before-d91-basic/.
"""
from math import log
from soft_off import charge_time
from rail5 import LO5

# Capacitor: +-10 % initial, +-15 % X5R over -55 to 85 C, 5 % ageing allowance, and 0 to -3 % bias loss under 2.4 V on a
# 50 V part (estimate; the motor timers use 0.95 to 1.04 for X7R parts at higher bias).
C_LOW = .90 * .85 * .95 * .97
C_HIGH = 1.10 * 1.15
# Currents at the threshold, amperes. Into the node (shortens the press): comparator bias, which leaves the LM2903B's
# PNP inputs, 50 nA, plus 10 nA of board leakage. Out of the node (lengthens it): the off MOSFET 100 nA, the capacitor
# 50 nA (500 Mohm.uF at 25 C, 2.4 V), board 10 nA.
# The MOSFET figure is an estimate at 2.4 V and 85 C. Diodes gives 1 uA at 60 V and 25 C and 500 uA at 60 V and
# 125 C for the 2N7002DW; those are test ceilings that bound no timer this size, and the TS5A3167 it replaces was the
# only part with a rated hot leakage (50 nA). Bench item: measure the press time at 85 C.
SOURCE_A = 60e-9
SINK_A = 160e-9
RT = .01 + 65 * 100e-6        # 1 % resistors, 100 ppm/K over 65 K
V = LO5                       # worst fractional offset and leakage occur at minimum supply (pdn/rail5.py)


def _ref(upper, lower):
    ref_lo = lower * (1 - RT) / (lower * (1 - RT) + upper * (1 + RT))
    ref_hi = lower * (1 + RT) / (lower * (1 + RT) + upper * (1 - RT))
    err = .004 + 100e-9 * (upper * lower / (upper + lower)) * (1 + RT)
    return ref_lo, ref_hi, err


def limits(r, c, upper, lower, sink=SINK_A):
    """Nominal, earliest and latest forced power-off (s)."""
    ref_lo, ref_hi, err = _ref(upper, lower)
    fast = charge_time(r * (1 - RT), c * C_LOW, V, V * ref_lo - err, .001, SOURCE_A)
    if V - r * (1 + RT) * sink <= V * ref_hi + err:   # this sink holds the node under the threshold: never ends
        return r * c * log(1 + lower / upper), fast, float('inf')
    slow = charge_time(r * (1 + RT), c * C_HIGH, V, V * ref_hi + err, 0, -sink)
    return r * c * log(1 + lower / upper), fast, slow + .020


def sink_at(r, c, upper, lower, latest):
    """Largest current out of the node that still ends a press by `latest` (A)."""
    lo, hi = 0., 5e-6
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if limits(r, c, upper, lower, mid)[2] <= latest else (lo, mid)
    return lo
