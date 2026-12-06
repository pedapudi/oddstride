"""Calculate timing and standby draw for the D91 button trial."""
from math import log


def threshold(high, low, feedback):
    """Trip fraction of the standby rail before the latch clears."""
    pull_up = 1 / high + 1 / feedback
    return pull_up / (pull_up + 1 / low)


def elapsed(resistance, capacitance, rail, trip, initial, bias=0, leakage=0):
    # C*dV/dt = (rail - V)/R - bias - leakage*V.
    time_resistance = 1 / (1 / resistance + leakage)
    final = (rail / resistance - bias) * time_resistance
    return time_resistance * capacitance * log((final - initial) / (final - trip))


def timing():
    resistance = 16.1e6  # 15 M, 1 M, and the 100 k clock pull-up.
    tolerance = .01 + 65 * 100e-6
    # The C0G pair contributes ±5% plus 30 ppm/K and rounding margin.
    capacitance = 440e-9
    cap_tolerance = .053
    # TLV1702 guarantees 20 nA. Allow another 10 nA for board leakage.
    # The 2 GΩ bound for the pair requires capacitor-lot confirmation.
    bias = 30e-9
    rail = 4.8
    offset = 5.5e-3
    trip = threshold(100e3, 100e3, 1e6)
    trip_min = threshold(100e3 * (1 + tolerance), 100e3 * (1 - tolerance),
                         1e6 * (1 + tolerance))
    trip_max = threshold(100e3 * (1 - tolerance), 100e3 * (1 + tolerance),
                         1e6 * (1 - tolerance))
    fast = elapsed(resistance * (1 - tolerance), capacitance * (1 - cap_tolerance),
                   rail, rail * trip_min - offset, .020, -bias, 1 / 2e9)
    slow = elapsed(resistance * (1 + tolerance), capacitance * (1 + cap_tolerance),
                   rail, rail * trip_max + offset, 0, bias, 1 / 2e9)
    nominal = elapsed(resistance, capacitance, 5.05, 5.05 * trip, 0)
    return fast, nominal, slow


def standby():
    rail = 5.05
    amps = (rail / 430e3 + rail / 171e3 + rail / 100e3
            + rail / (100e3 + 1 / (1 / 100e3 + 1 / 1e6)))
    # LDO, dual comparator, latch, reset detector and disabled hot-swap IC.
    amps += (25 + 2 * 55 + 2 + .3 + 90 + 18) * 1e-6
    return amps, amps + rail / 10e3


if __name__ == '__main__':
    low, typical, high = timing()
    off, lock = standby()
    print(f'Sustained press after a settled release: {low:.3f} to {high:.3f} s, {typical:.3f} s nominal')
    print(f'Trial circuit standby: {off * 1e6:.0f} µA, service lockout {lock * 1e6:.0f} µA')
    if not 4 <= low <= typical <= high <= 8:
        raise SystemExit('Long-press time crosses the 4–8 s requirement')
