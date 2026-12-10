"""Rated fault pulse and timing bounds for the motor-core soft power circuit."""
from itertools import product
from math import log, sqrt

from rail5 import BAND

from soft_power_round2 import (
    ACTUATOR_IDLE_A, ARM_LIMIT_S, CASE_C, DC_SOA_AT_60V_A, PACK_V, MOTOR_CAP_F, READY_RATIO, SENSE_LIMIT_V,
    PULSE_SOA_10MS_AT_60V_A, START_DELAY_S, TIMER_CURRENT_A, TJ_LIMIT_C, ZTH_DC_K_W,
)

V_MAX = PACK_V
C_MAX = MOTOR_CAP_F
SENSE_BIAS_MAX_A = 20e-6
SENSE_BIAS_NOMINAL_A = 7.5e-6
COPPER_UNSHARED_OHM = .01
SHUNT_TOL = .017
# Sense divider on the stability basis (P59, 2026-12-09): each leg's earlier tolerance and TCR plus +-1 % after
# soldering heat and +-1 % load life. R_PCH_SENSE_TOP is UNI-ROYAL 0603WAF (V.3 p.7); R_PCH_SENSE (TE CRGP2512) is
# taken on the same terms (its sheet is not read here). The shunt keeps its own figure.
DIV_TOP_TOL = .024 + .02
DIV_BOTTOM_TOL = .017 + .02
SHUNT_PULSE_I2T_AT_25_C = 16.0
PULSE_ELEMENT_LIMIT_C = 275.0
FAILED_FET_TRANSIENT_S = .035
# TPS2490 fault timer (SLVS503, TIMER operation): 15-34 uA source current at VTIMER = 0 (TIMER_CURRENT_A), trips at
# 3.9-4.1 V and latches off. C_PCH_TIMER is a 22 uF 25 V X5R 1206: -10 % tolerance, -15 % X5R over temperature,
# -40 % at the 4 V end of the ramp (DC bias, our estimate: no maker curve read; the charge-weighted loss is smaller),
# -5 % ageing; +10 % and +5 % the other way.
TIMER_TRIP_V = (3.9, 4.1)
# TPS2490 power limit (SLVS503F, Feb 2020, section 6.5 and eq. 2): the sense threshold is the smaller of the current
# limit (45-55 mV) and VPROG / (2 VDS), so PLIM = 10 VPROG ILIM. With PROG on VREF (3.9-4.1 V, IPROG up to 5 uA through
# R_PCH_PROG) the part limits power whenever more than about 40 V lies across Q_PCH. The only published accuracy is
# VCL "with power limiting trip" 17 / 25 / 33 mV at VPROG 0.9 V and 2.4 V, i.e. -32 % / +32 %; none is given at
# VPROG 4 V, so the same ratio is applied there (a TI engineer on E2E gives the same +-32 %; thread 1253551).
# TI's model (sim/circuits/revb/precharge.py) confirms the law at the typical values.
POWER_LIMIT_TOL = (17 / 25, 33 / 25)
VREF_V = (3.9, 4.1)
IPROG_MAX_A = 5e-6
READY_BELOW_PACK_V = 3.13   # rev B ready sense: latest ready, V below the pack (sim/circuits/revb/REPORT.md)
TIMER_CAP_RATIO = (.90 * .85 * .60 * .95, 1.10 * 1.05)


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


def sense_corner(name, shunt_ohm, top_ohm, bottom_ohm, prog_ohm):
    """TPS2490 and sense-network values at the slow (least current) or fast (most current) corner."""
    if name == 'slow':
        return dict(vcl=SENSE_LIMIT_V[0], ib=SENSE_BIAS_MAX_A, vprog=VREF_V[0] - prog_ohm * IPROG_MAX_A,
                    pl=POWER_LIMIT_TOL[0], rcs=shunt_ohm * (1 + SHUNT_TOL) + COPPER_UNSHARED_OHM,
                    top=top_ohm * (1 + DIV_TOP_TOL), bot=bottom_ohm * (1 - DIV_BOTTOM_TOL))
    if name == 'fast':
        return dict(vcl=SENSE_LIMIT_V[1], ib=0.0, vprog=VREF_V[1] + prog_ohm * IPROG_MAX_A,
                    pl=POWER_LIMIT_TOL[1], rcs=shunt_ohm * (1 - SHUNT_TOL),
                    top=top_ohm * (1 - DIV_TOP_TOL), bot=bottom_ohm * (1 + DIV_BOTTOM_TOL))
    if name == 'typ':
        return dict(vcl=.05, ib=SENSE_BIAS_NOMINAL_A, vprog=4.0, pl=1.0, rcs=shunt_ohm, top=top_ohm, bot=bottom_ohm)
    raise ValueError(name)


def limited_current(c, vds):
    """Drain current the TPS2490 allows at a VDS across Q_PCH: current limit or power limit, through the divided sense."""
    k = c['top'] / (c['top'] + c['bot'])
    rpar = c['top'] * c['bot'] / (c['top'] + c['bot'])
    vs = min(c['vcl'], c['pl'] * c['vprog'] / (2 * max(vds, 1e-3)))
    return max(0.0, (vs - c['ib'] * rpar) / (c['rcs'] * k))


def ramp_limited(rail_v, cap_f, load_a, c, ready_below_v=READY_BELOW_PACK_V, dt=2e-5, tmax=10.0):
    """Ready time of a precharge under current and power limit (Euler); the standby load rises with the rail to 12 V."""
    v, t = 0.0, 0.0
    while v < rail_v - ready_below_v and t < tmax:
        i = min(limited_current(c, rail_v - v), (rail_v - v) / c['rcs'])
        v += dt * (i - load_a * min(1.0, v / 12)) / cap_f; t += dt
    return START_DELAY_S + t


def short_current(c, rail_v):
    """Current into a shorted rail (Q_PCH sees the pack less the shunt drop)."""
    i = limited_current(c, rail_v)
    for _ in range(20):
        i = limited_current(c, rail_v - i * c['rcs'])
    return i


def ramp_duration(rail_v, cap_f, load_a, current_a):
    return START_DELAY_S + cap_f * rail_v * READY_RATIO / (current_a - load_a)


def fault_timer_s(cap_f):
    """Shortest and longest TPS2490 fault time with the fitted timer capacitor."""
    return (cap_f * TIMER_CAP_RATIO[0] * TIMER_TRIP_V[0] / TIMER_CURRENT_A[1],
            cap_f * TIMER_CAP_RATIO[1] * TIMER_TRIP_V[1] / TIMER_CURRENT_A[0])


def power_limits(current_a, shunt_ohm, cap_f):
    """Screen the capacitor trajectory against diagram 3.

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
    return CASE_C + power * ZTH_DC_K_W, margin, edge_s


def short_limits(current_a, duration_s):
    """A shorted rail holds Q_PCH at the full pack voltage and the regulated current until the arm window or the
    fault timer ends the try. The DC line of diagram 3, derated to the 90 C case, bounds a pulse of any length.
    Returns the DC SOA margin, the junction bound and the energy of one try."""
    hot_factor = (TJ_LIMIT_C - CASE_C) / (TJ_LIMIT_C - 25)
    power = V_MAX * current_a
    return DC_SOA_AT_60V_A * hot_factor / current_a, CASE_C + power * ZTH_DC_K_W, power * duration_s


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
                BAND, (0, .05), (0, .05), (-.006, .006)):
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
