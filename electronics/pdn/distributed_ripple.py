"""D88 capacitor ripple with D86 power leads and independent motor PWM."""
from argparse import ArgumentParser
from math import hypot, pi, sin, sqrt

from brake_ripple import (FUSE_L, FUSE_R, LOCAL_BYPASS_C, MOTOR_ESL, MOTOR_ESR,
                          breakout_link, chopper_harmonic, motor_lead, z_cap)

BRAKE_COUNT = 10
OUTLET_COUNT = 6
CAN_C = 22e-6
CORE_CAN = (47e-6, 47e-6, CAN_C)
CORE_DAMP_OHM = .050
TRUNK_CAN = (220e-6, CAN_C)
ALLOWANCE_MOTORS = .004
ALLOWANCE_BOARD_BYPASS = 15e-6
MAX_PRECHARGE = .00532
PWM_FREQUENCY = 20_000
PWM_CURRENT = 7 * 1.10  # RS02 rated phase peak including the maker's ±10%
PWM_DUTY = .5
V_BRIDGE_RIPPLE = .05 * 30  # 5% peak-to-peak at the minimum operating rail
MOTOR_CAP_BOUND = (PWM_CURRENT * PWM_DUTY * (1 - PWM_DUTY)
                   / (PWM_FREQUENCY * (V_BRIDGE_RIPPLE - MOTOR_ESR * PWM_CURRENT)))
RAIL_V = 60.15
# Use minimum capacitance for the impedance model. Use the full positive
# tolerance separately for precharge. ESR is specified at 100 kHz.
MIN_C = .8
MAX_C = 1.2
PART_ESR = .030
PART_ESL = 15e-9
DAMPING_R = .150
CHOKE_DCR = .004
CHOKE_L = 1.5e-6
RATED_100K = 2.6
GROUPS = ('core', 'brake', 'breakout trunk', 'outlet')
BANKS = (CORE_CAN, (CAN_C,) * BRAKE_COUNT, TRUNK_CAN, (CAN_C,))
RATINGS = {CAN_C: RATED_100K, 47e-6: 2.9, 220e-6: 3.5}
BOARD_NOMINAL = sum(CORE_CAN) + BRAKE_COUNT * CAN_C + 2 * (sum(TRUNK_CAN) + OUTLET_COUNT * CAN_C)
BOARD_MAX = ALLOWANCE_BOARD_BYPASS + MAX_C * BOARD_NOMINAL
BRAKE_CASES = ((25_833, .56), (6_667, .94))


def part_rating(frequency, capacitance=CAN_C):
    rated = RATINGS[capacitance]
    if frequency < 1_000:
        return rated * .05
    if frequency < 10_000:
        return rated * .3
    if frequency < 100_000:
        return rated * .7
    # Above 300 kHz use the lower tabulated high-frequency factor, since
    # the 100% rating is specified only between 100 and 300 kHz.
    return rated * (1 if frequency < 300_000 else .7)


def responses(frequency, link_h, choke_h, victim=None, motor_c=MOTOR_CAP_BOUND,
              representatives=None):
    """Solve the radial network for a brake source and each of the 12 outlets."""
    w = 2 * pi * frequency
    representatives = representatives or tuple(max(bank) for bank in BANKS)
    def can(c, multiplier=MIN_C):
        return 1 / z_cap(w, multiplier * c, PART_ESR, PART_ESL)
    excess = (can(representatives[GROUPS.index(victim)], MAX_C)
              - can(representatives[GROUPS.index(victim)])) if victim else 0
    core_local, brake_local, trunk_cans, outlet_can = (sum(map(can, bank)) for bank in BANKS)
    fuse = complex(FUSE_R, w * FUSE_L)
    choke = complex(CHOKE_DCR, w * choke_h)
    brake_feed = fuse + 1 / (1 / choke + 1 / DAMPING_R)
    brake_local += 1 / z_cap(w, LOCAL_BYPASS_C, .004, 1e-9)
    if victim == 'core':
        core_local += excess
    if victim == 'brake':
        brake_local += excess
    brake_transfer = 1 / (1 + brake_feed * brake_local)
    link = breakout_link(w, link_h)
    outlet_local = [outlet_can] * (2 * OUTLET_COUNT)
    if victim == 'outlet':
        outlet_local[0] += excess
    motor_transfer = [1.] * len(outlet_local)
    if motor_c:
        motor_z = z_cap(w, motor_c, MOTOR_ESR, MOTOR_ESL)
        for i in range(len(outlet_local)):
            branch = motor_lead(w, long_lead=i >= 10) + motor_z
            motor_transfer[i] = motor_z / branch
            outlet_local[i] += 1 / branch
    outlet_transfer = [1 / (1 + fuse * y) for y in outlet_local]
    breakout_transfer = []
    breakout_entry_y = []
    for first in (0, OUTLET_COUNT):
        stop = first + OUTLET_COUNT
        y_local = trunk_cans + sum(y * g for y, g in zip(
            outlet_local[first:stop], outlet_transfer[first:stop]))
        if victim == 'breakout trunk' and first == 0:
            y_local += excess
        transfer = 1 / (1 + link * y_local)
        breakout_transfer.append(transfer)
        breakout_entry_y.append(y_local * transfer)

    core_cap_transfer = 1 / (1 + CORE_DAMP_OHM * core_local)
    total = core_local * core_cap_transfer + brake_local * brake_transfer + sum(breakout_entry_y)
    choke_split = DAMPING_R / (choke + DAMPING_R)

    def gains(brake, outlet):
        breakout_sources = [0, 0]
        outlet_i = 0j
        if outlet is not None:
            outlet_i = motor_transfer[outlet]
            breakout_sources[outlet // OUTLET_COUNT] = outlet_i * outlet_transfer[outlet]
        core_v = (brake * brake_transfer + sum(j * g for j, g in zip(
            breakout_sources, breakout_transfer))) / total
        brake_v = brake_transfer * (core_v + brake * brake_feed)
        trunk_v = breakout_transfer[0] * (core_v + breakout_sources[0] * link)
        outlet_v = outlet_transfer[0] * (trunk_v + (fuse * outlet_i if outlet == 0 else 0))
        choke_i = (core_v - brake_v) / brake_feed
        return (*(v * can(c, MAX_C if group == victim else MIN_C) for v, group, c in
                  zip((core_v * core_cap_transfer, brake_v, trunk_v, outlet_v), GROUPS, representatives)),
                choke_i * (1 - choke_split), choke_i * choke_split, brake_v)

    return gains(1, None), [gains(0, outlet) for outlet in range(2 * OUTLET_COUNT)]


def study(link_h, choke_h, brake_frequency, duty, victim=None, motor_c=MOTOR_CAP_BOUND,
          representatives=None):
    """Separate brake and uncorrelated PWM loading by RMS power addition."""
    estimates = [[0.] * 4 for _ in GROUPS]
    damping_i2 = choke_i2 = brake_v2 = 0.
    representatives = representatives or tuple(max(bank) for bank in BANKS)
    for n in range(1, 201):
        f_brake, f_pwm = brake_frequency * n, PWM_FREQUENCY * n
        brake, _ = responses(f_brake, link_h, choke_h, victim, motor_c, representatives)
        _, pwm = responses(f_pwm, link_h, choke_h, victim, motor_c, representatives)
        brake_source = chopper_harmonic(brake_frequency, duty, n, RAIL_V)
        pwm_source = sqrt(2) * PWM_CURRENT * abs(sin(pi * n * PWM_DUTY)) / (pi * n)
        columns = list(zip(*pwm))
        for i in range(len(GROUPS)):
            brake2 = abs(brake[i] * brake_source)**2
            pwm2 = sum(abs(gain)**2 for gain in columns[i]) * pwm_source**2
            row = (brake2, pwm2, brake2 / part_rating(f_brake, representatives[i])**2,
                   pwm2 / part_rating(f_pwm, representatives[i])**2)
            estimates[i] = [x + y for x, y in zip(estimates[i], row)]
        damping_i2 += abs(brake[4] * brake_source)**2 + sum(abs(j * pwm_source)**2 for j in columns[4])
        choke_i2 += abs(brake[5] * brake_source)**2 + sum(abs(j * pwm_source)**2 for j in columns[5])
        brake_v2 += abs(brake[6] * brake_source)**2 + sum(abs(j * pwm_source)**2 for j in columns[6])
        if n == 1:
            fundamental = (brake_source, abs(brake[0]) * brake_source,
                           BRAKE_COUNT * abs(brake[1]) * brake_source)
    return (fundamental, [[sqrt(x) for x in row] for row in estimates],
            damping_i2 * DAMPING_R, sqrt(choke_i2), sqrt(brake_v2))


def tolerance_envelope(motor_c, groups=GROUPS):
    """Return the worst mixed RMS load for each capacitor bank and brake occupancy."""
    worst = {group: (0, ()) for group in groups}
    brake_occupancy = 1.
    for link in (.35e-6, 20e-9):
        for choke in (.8 * CHOKE_L, 1.2 * CHOKE_L):
            for frequency, duty in BRAKE_CASES:
                case = (link, choke, frequency, duty)
                for group in groups:
                    bank = GROUPS.index(group)
                    for c in set(BANKS[bank]):
                        caps = [max(b) for b in BANKS]
                        caps[bank] = c
                        _, rows, *_ = study(*case, group, motor_c, caps)
                        brake, pwm, b_load, p_load = rows[bank]
                        load = hypot(b_load, p_load)
                        if load > worst[group][0]:
                            worst[group] = (load, (case, c, brake, pwm, b_load, p_load))
                        if group == 'brake' and b_load:
                            brake_occupancy = min(brake_occupancy, (1 - p_load**2) / b_load**2)
    return worst, brake_occupancy


if __name__ == '__main__':
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--mismatch', action='store_true', help='one high-tolerance can among low-tolerance cans')
    parser.add_argument('--bench', action='store_true', help='print the capacitance crossover and tolerance envelope')
    parser.add_argument('--motor-uf', type=float, default=MOTOR_CAP_BOUND * 1e6,
                        help='effective DC-link capacitance per motor in µF')
    args = parser.parse_args()
    motor_c = args.motor_uf * 1e-6
    total = ALLOWANCE_MOTORS + BOARD_MAX
    print(f'Board polymer capacitance: {BOARD_NOMINAL * 1e6:.1f} µF nominal. '
          f'Maximum with bypass and motors: {total * 1e3:.4f} mF / {MAX_PRECHARGE * 1e3:.2f} mF.')
    assert total <= MAX_PRECHARGE
    print(f'RS02 model: {PWM_CURRENT:.2f} A peak, {PWM_FREQUENCY / 1000:g} kHz, '
          f'{args.motor_uf:.2f} µF per motor. Rated ripple bound {MOTOR_CAP_BOUND * 1e6:.2f} µF.')
    if args.bench:
        # The trunk dominates near the crossover. Solve for its unity load
        # ratio, then report the full envelope at the rounded bench limit.
        low = MOTOR_CAP_BOUND
        high = 120e-6
        assert tolerance_envelope(low, ('breakout trunk',))[0]['breakout trunk'][0] > 1
        assert tolerance_envelope(high, ('breakout trunk',))[0]['breakout trunk'][0] <= 1
        while high - low > .1e-6:
            mid = (low + high) / 2
            if tolerance_envelope(mid, ('breakout trunk',))[0]['breakout trunk'][0] > 1:
                low = mid
            else:
                high = mid
        print(f'Trunk can crossover: {low * 1e6:.2f}–{high * 1e6:.2f} µF per motor.')
        for cap in (MOTOR_CAP_BOUND, 120e-6, ALLOWANCE_MOTORS / 12):
            envelope, occupancy = tolerance_envelope(cap)
            print(f'{cap * 1e6:.2f} µF per motor, maximum brake occupancy {occupancy:.1%}.')
            for group, (load, (case, can, brake, pwm, _, _)) in envelope.items():
                print(f'  {group:14s} {can * 1e6:g} µF: {hypot(brake, pwm):.3f} A RMS, '
                      f'{load:.1%} of rating at {case[2]:g} Hz and {case[3]:.0%} brake duty.')
    for link_name, link in (('cabled', .35e-6), ('stacked', 20e-9)):
        for frequency, duty in BRAKE_CASES:
            first, rows, resistance_loss, choke_ripple, brake_ripple = study(
                link, CHOKE_L * .8, frequency, duty, motor_c=motor_c)
            if args.mismatch:
                rows = [study(link, CHOKE_L * .8, frequency, duty, victim, motor_c)[1][i]
                        for i, victim in enumerate(GROUPS)]
            print(f'{link_name}, {frequency} Hz, duty {duty:.0%}: source/largest core can/brake bank '
                  f'fundamental {first[0]:.2f}/{first[1]:.2f}/{first[2]:.2f} A')
            for name, (brake, pwm, b_load, m_load) in zip(GROUPS, rows):
                print(f'  {name:14s} brake {brake:.2f}, PWM {pwm:.2f}, together '
                      f'{hypot(brake, pwm):.2f} A, rating load {hypot(b_load, m_load):.1%}; '
                      f'brake alone {b_load:.1%}, PWM alone {m_load:.1%}')
            print(f'  Damping {resistance_loss:.2f} W, choke ripple {choke_ripple:.2f} A RMS, '
                  f'brake-rail ripple {brake_ripple:.2f} V RMS')
