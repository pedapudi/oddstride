"""Rated fault pulse and timing bounds for the motor-core soft power circuit."""
from itertools import product
from math import log, sqrt

from soft_power_round2 import (
    ACTUATOR_IDLE_A, CASE_C, DC_SOA_AT_60V_A, MONITOR_BUS_R,
    MONITOR_OFFSET_V, PACK_V, MOTOR_CAP_F, READY_DIVIDER, READY_RATIO, SENSE_LIMIT_V,
    PULSE_SOA_10MS_AT_60V_A,
    START_DELAY_S, TIMER_C_F, TIMER_CURRENT_A, TJ_LIMIT_C, ZTH_DC_K_W,
)

V_MAX = PACK_V
C_MAX = MOTOR_CAP_F
SENSE_BIAS_MAX_A = 20e-6
SENSE_BIAS_NOMINAL_A = 7.5e-6
COPPER_UNSHARED_OHM = .01
SHUNT_TOL = .017
DIV_TOP_TOL = .024
DIV_BOTTOM_TOL = .017
SHUNT_PULSE_I2T_AT_25_C = 16.0
PULSE_ELEMENT_LIMIT_C = 275.0
FAILED_FET_TRANSIENT_S = .035


def regulated_current(shunt_ohm, top_ohm, bottom_ohm):
    def current(threshold, bias, shunt, top, bottom):
        divider = top / (top + bottom)
        return (threshold - bias * top * (1 - divider)) / (shunt * divider)

    low = current(SENSE_LIMIT_V[0], SENSE_BIAS_MAX_A,
                  shunt_ohm * (1 + SHUNT_TOL) + COPPER_UNSHARED_OHM,
                  top_ohm * (1 + DIV_TOP_TOL), bottom_ohm * (1 - DIV_BOTTOM_TOL))
    nominal = current(.05, SENSE_BIAS_NOMINAL_A, shunt_ohm, top_ohm, bottom_ohm)
    high = current(SENSE_LIMIT_V[1], 0, shunt_ohm * (1 - SHUNT_TOL),
                   top_ohm * (1 - DIV_TOP_TOL), bottom_ohm * (1 + DIV_BOTTOM_TOL))
    return low, nominal, high


def ramp_duration(rail_v, cap_f, load_a, current_a):
    return START_DELAY_S + cap_f * rail_v * READY_RATIO / (current_a - load_a)


def tracking_bias(bias_ohm):
    """Bounds include the full 5 V supply range and comparator offset."""
    # 5% part plus 300 ppm/K over 90 K; the sense leg is 1% plus drift.
    low = MONITOR_BUS_R * .983 / (MONITOR_BUS_R * .983 + bias_ohm * 1.077)
    high = MONITOR_BUS_R * 1.017 / (MONITOR_BUS_R * 1.017 + bias_ohm * .923)
    return 4.75 * low - MONITOR_OFFSET_V, 5.35 * high + MONITOR_OFFSET_V


def stalled_cutoff_s(bias_ohm):
    _, offset_max = tracking_bias(bias_ohm)
    return offset_max * TIMER_C_F[1] / TIMER_CURRENT_A[0] + .001


def healthy_tracking_slope(cap_f, current_a, bias_ohm):
    weight = bias_ohm * .923 / (MONITOR_BUS_R * 1.017 + bias_ohm * .923)
    return weight * READY_DIVIDER * (current_a - ACTUATOR_IDLE_A) / cap_f


def power_limits(current_a, shunt_ohm, bias_ohm, cap_f):
    """Screen the capacitor trajectory and a hard short against diagram 3.

    At 25 C, use the lower edge of the plotted DC line: 3.4 A at
    60 V, 3.50 A at 57.5 V, and 3.735 A at 55.6 V. The middle DC
    bound determines when to start counting the 10 ms high-current edge.
    """
    required_margin = 1.15
    r_min = shunt_ohm * (1 - SHUNT_TOL)
    hot_factor = (TJ_LIMIT_C - CASE_C) / (TJ_LIMIT_C - 25)
    first_dc_current = DC_SOA_AT_60V_A * hot_factor / required_margin
    second_dc_current = 3.50 * hot_factor / required_margin
    assert V_MAX - first_dc_current * r_min <= 57.5
    edge_v = max(0, V_MAX - second_dc_current * r_min - 55.6)
    edge_s = cap_f * edge_v / (second_dc_current - ACTUATOR_IDLE_A)
    # Bound the temperature before regulation using peak power throughout
    # the full gate charge delay. Infineon diagram 4 is below .27 K/W
    # there and below .22 K/W for a single 10 ms pulse.
    power = V_MAX * current_a
    start_hot = CASE_C + power * .27
    hot_pulse_a = PULSE_SOA_10MS_AT_60V_A * (TJ_LIMIT_C - start_hot) / (TJ_LIMIT_C - 25)
    margin = min(hot_pulse_a, 3.735 * hot_factor) / current_a
    short_s = stalled_cutoff_s(bias_ohm)
    return (CASE_C + power * ZTH_DC_K_W, start_hot + power * .22,
            margin, power * short_s, edge_s, hot_pulse_a / current_a)


def failed_fet_pulse(shunt_ohm, top_ohm, bottom_ohm):
    """Discharge the pack-to-rail voltage difference into an empty rail."""
    r_min = shunt_ohm * (1 - SHUNT_TOL)
    divider_min = top_ohm * (1 - DIV_TOP_TOL) + bottom_ohm * (1 - DIV_BOTTOM_TOL)
    parallel = 1 / (1 / r_min + 1 / divider_min)
    current = V_MAX / parallel
    tau = parallel * C_MAX
    idle = ACTUATOR_IDLE_A
    initial_excess = current - idle
    # Extend the exponential terms to infinity and include the DC term for
    # the first 35 ms. The remaining 0.48 A produces less than 0.24 W.
    copper_i2t = tau * (2 * idle * initial_excess + initial_excess**2 / 2)
    copper_i2t += idle**2 * FAILED_FET_TRANSIENT_S
    shunt_i2t = copper_i2t * (parallel / r_min)**2
    energy = r_min * shunt_i2t
    allowance = SHUNT_PULSE_I2T_AT_25_C * (PULSE_ELEMENT_LIMIT_C - CASE_C) / (PULSE_ELEMENT_LIMIT_C - 25)
    # Adiabatic copper heating applies to the millisecond pulse. Express the
    # cross-section as an equivalent width of 70 µm copper at 100 °C.
    width = sqrt(2.25e-8 * copper_i2t / (8960 * 385 * 20)) / 70e-6 * 1000
    return current, energy, shunt_i2t, allowance, width


def deadline_bounds(clock_r, clock_c, threshold_r):
    """Bound the Schmitt oscillator and asynchronous half-period counter taps."""
    periods = []
    for signs in product((-1, 1), repeat=3):
        conductance = [1 / (threshold_r * (1 + sign * .017)) for sign in signs]
        for supply, output_low, headroom, offset in product(
                (4.75, 5.35), (0, .05), (0, .05), (-.006, .006)):
            output_high = supply - headroom
            def trip(output):
                return (conductance[0] * supply + conductance[2] * output) / sum(conductance) + offset
            low, high = trip(output_low), trip(output_high)
            periods.append(log((output_high - low) / (output_high - high))
                           + log((high - output_low) / (low - output_low)))
    fast = clock_r * .9964 * clock_c * .947 * min(periods)
    slow = clock_r * 1.0036 * clock_c * 1.053 * max(periods)
    nominal = 2 * log(2) * clock_r * clock_c
    return ((64 * nominal, 63 * fast, 64 * slow),
            (4096 * nominal, 4095 * fast, 4096 * slow))
