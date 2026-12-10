#!/usr/bin/env python3
"""Calculate the D85 current-regulated start and hardware off-delay margins."""
from rail5 import BAND   # +5V_PRI (pdn/rail5.py)

PACK_V = 58.8
MOTOR_CAP_F = 5.32e-3
ACTUATOR_IDLE_A = 0.48
CASE_C = 90
TJ_LIMIT_C = 150
READY_RATIO = 0.95
# Our own allowance for a rising rail to arm, not an owner figure: the supervisor waits this long before it reads a
# failed start (POWER-SEQUENCE.md). 0.50 s until the stall comparator went (2026-12-07); 0.75 s while the slowest 47 ohm
# ramp was taken as 0.70 s. Rev B: the TPS2490's power limit at its -32 % corner makes the slowest 58.8 V ramp about
# 1.32 s (sim/circuits/revb/precharge.py), so the allowance was 1.55 s. With the rev B ready stage (R_PR_E 82k, 2.13 V
# below the pack at the latest) that ramp is 1.59 s (pdn/sim.py, gate delay included), so the allowance is 1.85 s:
# about 1.16x that ramp and inside the 1.91 s shortest window the TPS2490 sees (555-form window, 2026-12-09).
ARM_LIMIT_S = 1.85
SENSE_OHM = 0.040
SENSE_TOLERANCE = 0.014
SENSE_LIMIT_V = (0.0448, 0.0552)  # TPS2490, normal current-limit mode
START_DELAY_S = 0.0164  # 246 nC at the controller's 15 µA minimum source current
FAILED_FET_OTHER_OHM = 0.045  # resistive example: 15 mΩ pack and 30 mΩ remaining path

# IPB017N10N5LF p. 6, diagrams 3 and 4. Values rounded toward less margin.
DC_SOA_AT_60V_A = 3.4
PULSE_SOA_10MS_AT_60V_A = 9.0
ZTH_35MS_K_W = 0.32
ZTH_DC_K_W = 0.40

# TPS2490 TIMER starts at current limit. A separate comparator checks
# the scaled motor voltage against TIMER, with a small starting allowance.
READY_DIVIDER = 4_700 / 104_700
MONITOR_BUS_R = 47_000 + 4_700 * 100_000 / 104_700
MONITOR_OFFSET_R = 10_000_000
MONITOR_OFFSET_V = 0.004
TIMER_C_F = (7.2e-6, 12.7e-6)
TIMER_CURRENT_A = (14.9e-6, 34.1e-6)


def ramp_result(current_a, load_a, sense_ohm):
    target = PACK_V * READY_RATIO
    slope = (current_a - load_a) / MOTOR_CAP_F
    duration = target / slope
    peak_w = current_a * (PACK_V - current_a * sense_ohm)
    energy_j = duration * (peak_w - current_a * target / 2)
    return duration, energy_j, peak_w


def delay_seconds(divider, resistance):
    return divider * resistance / 50_000 * 1e-6


def main():
    sense_lo = SENSE_OHM * (1 - SENSE_TOLERANCE)
    sense_hi = SENSE_OHM * (1 + SENSE_TOLERANCE)
    current_lo = SENSE_LIMIT_V[0] / sense_hi
    current_hi = SENSE_LIMIT_V[1] / sense_lo
    current_nom = sum(SENSE_LIMIT_V) / (2 * SENSE_OHM)

    # The DC curve bounds the entire operating trajectory at 90 °C case.
    # The case derating screens the design and still needs a hot-board test.
    dc_hot_a = DC_SOA_AT_60V_A * (TJ_LIMIT_C - CASE_C) / (TJ_LIMIT_C - 25)
    limit_hot_10ms_a = PULSE_SOA_10MS_AT_60V_A * (TJ_LIMIT_C - CASE_C) / (TJ_LIMIT_C - 25)
    print(f'Current {current_lo:.3f}–{current_hi:.3f} A, nominal {current_nom:.3f} A')
    print(f'Capacitor energy, full pack voltage: {MOTOR_CAP_F * PACK_V**2 / 2:.2f} J')
    for label, current, load, sense in (
        ('fast, no load', current_hi, 0, sense_lo),
        ('nominal, standby', current_nom, ACTUATOR_IDLE_A, SENSE_OHM),
        ('slow, standby', current_lo, ACTUATOR_IDLE_A, sense_hi),
    ):
        time, energy, peak = ramp_result(current, load, sense)
        print(f'Normal {label}: {1e3 * (time + START_DELAY_S):.1f} ms, '
              f'{energy:.2f} J in Q_PCH, {peak:.2f} W initial')
    max_power = PACK_V * current_hi
    longest_ramp = ramp_result(current_lo, ACTUATOR_IDLE_A, sense_hi)[0] + START_DELAY_S
    charge_time = ARM_LIMIT_S - START_DELAY_S
    required_current = ACTUATOR_IDLE_A + MOTOR_CAP_F * PACK_V * READY_RATIO / charge_time
    shared_copper_limit = SENSE_LIMIT_V[0] / required_current - sense_hi
    print(f'Additional resistance inside the sense taps for a {ARM_LIMIT_S:.2f} s start: '
          f'≤{shared_copper_limit * 1e3:.3f} mΩ')
    print(f'Normal junction upper bound: {CASE_C + max_power * ZTH_DC_K_W:.1f} °C')
    print(f'Minimum hot DC SOA margin: {dc_hot_a / current_hi:.2f}×')
    print(f'Hot 10 ms SOA current at 60 V: {limit_hot_10ms_a:.2f} A')

    score_weight = MONITOR_OFFSET_R / (MONITOR_BUS_R + MONITOR_OFFSET_R)
    offset_weight = 1 - score_weight
    timer_slope_lo = TIMER_CURRENT_A[0] / TIMER_C_F[1]
    timer_slope_hi = TIMER_CURRENT_A[1] / TIMER_C_F[0]
    normal_slope = (current_lo - ACTUATOR_IDLE_A) / MOTOR_CAP_F
    score_slope_lo = score_weight * READY_DIVIDER * normal_slope
    earliest_trip = (BAND[0] * offset_weight - MONITOR_OFFSET_V) / timer_slope_hi
    latest_trip = (BAND[1] * offset_weight + MONITOR_OFFSET_V) / timer_slope_lo
    print(f'Healthy monitor slopes: rail score ≥{score_slope_lo:.2f} V/s, '
          f'TIMER ≤{timer_slope_hi:.2f} V/s')
    print(f'Stalled rail trips {earliest_trip * 1e3:.1f}–{latest_trip * 1e3:.1f} ms '
          'after entering current regulation')
    fault_cutoff = latest_trip + 0.001
    print(f'Hard short by {fault_cutoff * 1e3:.1f} ms: {max_power * fault_cutoff:.2f} J '
          f'and junction ≤{CASE_C + max_power * ZTH_35MS_K_W:.1f} °C')
    assert longest_ramp < ARM_LIMIT_S
    assert current_hi < dc_hot_a
    assert score_slope_lo > timer_slope_hi
    assert fault_cutoff <= 0.035

    # A permanently shorted FET bypasses the current controller. This RC
    # example gives the branch's pulse integral for an initially empty rail.
    failed_fet_ohm = SENSE_OHM + FAILED_FET_OTHER_OHM
    pulse_a2s = MOTOR_CAP_F * PACK_V**2 / (2 * failed_fet_ohm)
    print(f'Failed-short Q_PCH, resistive example: {PACK_V / failed_fet_ohm:.0f} A peak, '
          f'{pulse_a2s:.1f} A²s and {SENSE_OHM * pulse_a2s:.2f} J in the shunt')

    # LTC6994-1 full-temperature delay accuracy at N >= 512. The
    # resistor tolerance also includes 100 ppm/K across 100 K.
    for label, divider in (('Motor', 32_768), ('Computer', 2_097_152)):
        nominal = delay_seconds(divider, 715_000)
        early = nominal * 0.98 * 0.97
        late = nominal * 1.02 * 1.03
        print(f'{label} deadline: {nominal:.4g} s nominal, {early:.4g}–{late:.4g} s')
        if label == 'Motor':
            assert late < 0.50


if __name__ == '__main__':
    main()
