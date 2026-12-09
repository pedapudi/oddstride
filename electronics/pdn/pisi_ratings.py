"""Rating screens for the motor-core brake and overload timer."""
from math import log1p


BRAKE_LOOP_H = 27.1e-9
BRAKE_EDGE_S = 20e-9
BRAKE_R_MIN = 2.2 * .95
BRAKE_FET_V = 100  # HYG015N10NS1TA since P55 (IPT025N15NM6, 150 V, before)
BRAKE_DIODE_V = 150
GATE_CHARGE_C = 320e-9  # HYG015N10NS1TA: 205 nC typ at 10 V, about 53 nC more to 14.3 V (Ciss), +20 % for a maximum the sheet omits
SWITCH_CHARGE_C = (60 + 50 - 37) * 1e-9  # Qgs + Qgd less the charge to the 3 V threshold (Ciss 12.3 nF)
SWITCH_CHARGE_UPPER_C = (60 + 50) * 1e-9
FET_GATE_OHM = 1.3   # HYG015N10NS1TA internal gate resistance
PLATEAU_V = 5.0      # Miller plateau at 29 A with the 4 V maximum threshold (sim.py MOS: Kp 50)
BRAKE_RATE_MAX_HZ = 11.5e3  # sim.py highest brake rate is 11.0 kHz at the fast filter corner (P54); sim.py fails above this
GATE_RES_TOL = .018 + .02  # 1% initial and 100 ppm/K for an 80 K temperature span, plus soldering heat and load life (+-1 % each, UNI-ROYAL V.3 p.7; P59 2026-12-09)
GATE_DRIVER_SINK_OHM = FET_GATE_OHM + .7
BRAKE_FILTER_TOL = .055  # 5% C0G (2 x 330 pF since P54), resistor corners and temperature
HOT_FET_OHM = 1.5e-3 * 1.7
TIMER_CAP_RATIO = (.90 * .85 * .85 * .95, 1.10 * 1.15)
TIMER_HOT_INSULATION_OHM = 200_000
TIMER_RES_TOL = .021 + .02  # 1% initial and 100 ppm/K over a 100 K deviation, plus soldering heat and load life (+-1 % each, UNI-ROYAL V.3 p.7; P59 2026-12-09)


def brake_edges(rail_v, gate_resistance=10):
    # Scale the earlier 20 ns commutation estimate by the fastest sink path.
    edge_s = BRAKE_EDGE_S * (gate_resistance * (1 - GATE_RES_TOL) + GATE_DRIVER_SINK_OHM) / (
        10 * (1 - GATE_RES_TOL) + GATE_DRIVER_SINK_OHM)
    overshoot_v = BRAKE_LOOP_H * (rail_v / BRAKE_R_MIN) / edge_s
    return rail_v + 1.3 + overshoot_v, rail_v + overshoot_v


def brake_losses(rail_v, frequency_hz, duty, gate_resistance, charge_c=SWITCH_CHARGE_C):
    current_a = rail_v / BRAKE_R_MIN
    resistance = gate_resistance * (1 + GATE_RES_TOL) + FET_GATE_OHM
    rising_s = charge_c * (resistance + 1.5) / (13.7 - PLATEAU_V)
    falling_s = charge_c * (resistance + .7) / (PLATEAU_V - 1.5)
    overlap_j = .5 * rail_v * current_a * (rising_s + falling_s)
    output_charge_j = rail_v * 403e-9  # rectangle bounds the output-capacitance energy
    conduction_w = current_a**2 * HOT_FET_OHM * duty
    switching_w = (overlap_j + output_charge_j) * frequency_hz
    return conduction_w, switching_w


def gate_parallel(primary, first, second):
    return 1 / (1 / primary + 1 / (first + second))


def timer_seconds(cap_f, charge_a, trip_v, resistance_ohm):
    final_v = charge_a * resistance_ohm
    if final_v <= trip_v:
        return float('inf')
    return -resistance_ohm * cap_f * log1p(-trip_v / final_v)


def timer_bounds(cap_f, bleeder_ohm):
    cold_r = bleeder_ohm * (1 + TIMER_RES_TOL)
    hot_r = 1 / (1 / (bleeder_ohm * (1 - TIMER_RES_TOL)) + 1 / TIMER_HOT_INSULATION_OHM)
    return (timer_seconds(cap_f * TIMER_CAP_RATIO[0], 91e-6, 1.03, cold_r),
            timer_seconds(cap_f * TIMER_CAP_RATIO[1], 73e-6, 1.30, hot_r))
