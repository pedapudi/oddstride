"""Harmonic current sharing between the core, both breakouts and twelve motors."""
from cmath import exp
from math import ceil, hypot, pi, sin, sqrt

CAN_C = 176e-6  # 220 µF, −20% tolerance
CAN_ESR = .030  # datasheet at 100 kHz
CAN_ESL = 15e-9  # leaded capacitor estimate
MLCC_ESR = .0025  # TDK C3225X7R2A106K250AC equivalent circuit
MLCC_ESL = .6e-9
MLCC_BIASED_C = 2e-6  # TDK DC-bias curve has about 20% remaining at 60 V
LOCAL_BYPASS_C = 4.7e-6  # two 4.7 µF parts at 50% capacitance
FUSE_R, FUSE_L = .004, 27.1e-9
MOTOR_ESR, MOTOR_ESL = .030, 3e-9
# The six front leads and four rear roll/hip leads use the 0.40 m limit.
# The two rear knee leads use the 0.55 m limit.
MOTOR_GROUPS = (((6, False),), ((4, False), (2, True)))


def z_cap(w, c, esr, esl):
    return esr + 1j * (w * esl - 1 / (w * c))


def chopper_harmonic(frequency, duty, n, rail_v, resistance=2.2, inductance=5e-6):
    """One-sided RMS coefficient of the current drawn from the rail."""
    period = 1 / frequency
    on_time = duty * period
    a = resistance / inductance
    on_factor, off_factor = exp(-a * on_time).real, exp(-a * (period - on_time)).real
    applied_current = rail_v / resistance
    diode_current = .6 / resistance
    initial = max(0, (off_factor * (applied_current * (1 - on_factor) + diode_current)
                     - diode_current) / (1 - on_factor * off_factor))
    s = 2j * pi * n * frequency
    dc_integral = applied_current * (1 - exp(-s * on_time)) / s
    ramp_integral = (initial - applied_current) * (1 - exp(-(a + s) * on_time)) / (a + s)
    return sqrt(2) * abs(dc_integral + ramp_integral) / period


def motor_lead(w, long_lead):
    """Return the D86 power-loop impedance at 0.40 m or 0.55 m."""
    lead_r, lead_l = (.0175, .36e-6) if long_lead else (.013, .28e-6)
    return complex(lead_r, w * lead_l)


def motor_branch(w, c, rear):
    return motor_lead(w, rear) + z_cap(w, c, MOTOR_ESR, MOTOR_ESL)


def breakout_link(w, link_h):
    return complex(.005 if link_h > 20e-9 else .001, w * link_h)


def admittances(w, motor_c, link_h, mlcc_count=0, mlcc_c=0):
    can = 1 / z_cap(w, CAN_C, CAN_ESR, CAN_ESL)
    mlcc = mlcc_count / z_cap(w, mlcc_c, MLCC_ESR, MLCC_ESL) if mlcc_count else 0j
    bypass = 1 / (complex(FUSE_R, w * FUSE_L) + z_cap(w, LOCAL_BYPASS_C, .004, 1e-9))
    remote = []
    for rear in (False, True):
        y_breakout = can
        if motor_c:
            y_breakout += 6 / motor_branch(w, motor_c, rear)
        link = breakout_link(w, link_h)
        remote.append(1 / (link + 1 / y_breakout))
    return can, mlcc, sum(remote) + bypass


def rating(frequency):
    if frequency < 1000:
        return 3.5 * .05
    if frequency < 10_000:
        return 3.5 * .3
    if frequency < 100_000:
        return 3.5 * .7
    return 3.5  # frequency table ends at 300 kHz; the high harmonics are a bench item


def ripple(frequency, duty, rail_v, motor_c, link_h, count=0, effective_c=0):
    """Return fundamental branch currents, can RMS and frequency-rated loading."""
    i2 = load2 = 0
    for harmonic in range(1, 201):
        f = frequency * harmonic
        y_can, y_mlcc, y_remote = admittances(2*pi*f, motor_c, link_h, count, effective_c)
        total = 3*y_can + y_mlcc + y_remote
        amps = chopper_harmonic(frequency, duty, harmonic, rail_v)
        can = abs(amps * y_can / total)
        if harmonic == 1:
            fundamental = (amps, can, abs(amps * y_mlcc / total))
        i2 += can**2
        load2 += (can / rating(f))**2
    return fundamental, sqrt(i2), sqrt(load2)


def minimum_count(frequency, duty, rail_v, motor_c, link_h, mlcc_c):
    """Lower bound from the fundamental alone, including complex current division."""
    w = 2*pi*frequency
    y_can, y_unit, y_remote = admittances(w, motor_c, link_h, 1, mlcc_c)
    baseline = 3*y_can + y_remote
    target = chopper_harmonic(frequency, duty, 1, rail_v) * abs(y_can) / rating(frequency)
    if abs(baseline) >= target:
        return 0
    # Solve |baseline + n*y_unit|² = target² for the positive root.
    a = abs(y_unit)**2
    b = 2 * (baseline * y_unit.conjugate()).real
    c = abs(baseline)**2 - target**2
    return ceil((-b + sqrt(b*b - 4*a*c)) / (2*a))


def current_sharing(frequency, motor_c, link_h, core_cap):
    """Return current gain to one core can from the brake and each motor group."""
    w = 2 * pi * frequency
    y_core = 1 / z_cap(w, *core_cap, CAN_ESL)
    y_breakout_can = 1 / z_cap(w, CAN_C, CAN_ESR, CAN_ESL)
    y_total = 3 * y_core + 1 / (complex(FUSE_R, w * FUSE_L)
                                 + z_cap(w, LOCAL_BYPASS_C, .004, 1e-9))
    z_link = breakout_link(w, link_h)
    z_motor_cap = z_cap(w, motor_c, MOTOR_ESR, MOTOR_ESL) if motor_c else None
    motor_transfers = []
    for groups in MOTOR_GROUPS:
        y_breakout = y_breakout_can
        transfers = []
        for count, long_lead in groups:
            if z_motor_cap is None:
                transfer = 1
            else:
                branch = motor_lead(w, long_lead) + z_motor_cap
                y_breakout += count / branch
                transfer = z_motor_cap / branch
            transfers.append((count, transfer))
        link_transfer = 1 / (1 + z_link * y_breakout)
        y_total += y_breakout * link_transfer
        motor_transfers.extend((count, gain * link_transfer) for count, gain in transfers)
    gain = y_core / y_total
    return gain, [(count, transfer * gain) for count, transfer in motor_transfers]


def ripple_from_sources(motor_c, link_h, pwm_hz=20_000, pulse_a=10, pwm_duty=.5,
                        brake_hz=25_833, brake_duty=.56, rail_v=60.15,
                        core_cap=(CAN_C, CAN_ESR), current_rating=rating):
    """Find each source's per-can RMS current and frequency-weighted rating load.

    Independent motor phases add in mean square. The coherent result bounds
    aligned components by summing magnitudes per harmonic. The caller combines
    brake and motor contributions in mean square for distinct carriers.
    """
    brake_i2 = brake_load2 = pwm_i2 = pwm_load2 = coherent_i2 = coherent_load2 = 0
    for n in range(1, 201):
        f_brake = n * brake_hz
        gain, _ = current_sharing(f_brake, motor_c, link_h, core_cap)
        i_brake = abs(gain) * chopper_harmonic(brake_hz, brake_duty, n, rail_v)
        brake_i2 += i_brake**2
        brake_load2 += (i_brake / current_rating(f_brake))**2

        f_pwm = n * pwm_hz
        _, motor_gains = current_sharing(f_pwm, motor_c, link_h, core_cap)
        pulse_harmonic = sqrt(2) * pulse_a * abs(sin(pi * n * pwm_duty)) / (pi * n)
        independent = sum(count * abs(gain)**2 for count, gain in motor_gains)
        coherent = sum(count * abs(gain) for count, gain in motor_gains)**2
        pwm_i2 += independent * pulse_harmonic**2
        pwm_load2 += independent * (pulse_harmonic / current_rating(f_pwm))**2
        coherent_i2 += coherent * pulse_harmonic**2
        coherent_load2 += coherent * (pulse_harmonic / current_rating(f_pwm))**2
    return ((sqrt(brake_i2), sqrt(brake_load2)),
            (sqrt(pwm_i2), sqrt(pwm_load2)),
            (sqrt(coherent_i2), sqrt(coherent_load2)))


def brake_fundamental_floor(frequency=25_833, duty=.56, rail_v=60.15, link_h=.35e-6):
    """Bound brake ripple for any motor capacitance, even with zero motor ESR."""
    w = 2 * pi * frequency
    y_can = 1 / z_cap(w, CAN_C, CAN_ESR, CAN_ESL)
    center = 3 * y_can + 1 / (complex(FUSE_R, w * FUSE_L)
                              + z_cap(w, LOCAL_BYPASS_C, .004, 1e-9))
    radius = 0
    link = breakout_link(w, link_h)
    for groups in MOTOR_GROUPS:
        # Admittance 1/(R + jX) lies on a disk with center and radius 1/(2R).
        # Allow each motor's reactance to vary independently over all real X.
        rad = sum(count / (2 * motor_lead(w, long_lead).real) for count, long_lead in groups)
        midpoint = y_can + rad
        d = 1 + link * midpoint
        denominator = abs(d)**2 - abs(link * rad)**2
        # Map the breakout admittance disk through Y -> Y/(1 + Z_link*Y).
        center += (midpoint * d.conjugate() - rad**2 * link.conjugate()) / denominator
        radius += rad / denominator
    max_admittance = abs(center) + radius
    minimum_current = chopper_harmonic(frequency, duty, 1, rail_v) * abs(y_can) / max_admittance
    return minimum_current, max_admittance


def print_source_ripple():
    floor, max_y = brake_fundamental_floor()
    print(f'Cabled brake fundamental floor: {floor:.3f} A RMS per can '
          f'(total admittance at most {max_y:.2f} S, rating {rating(25_833):.2f} A)')
    for link_name, link_h in (('cabled', .35e-6), ('stacked', 20e-9)):
        print(f'{link_name}: µF/motor, brake A, independent PWM A, combined A, '
              'combined rating load, coherent PWM A')
        for capacitance_uf in (0, 10, 47, 100, 220, 333, 1000):
            brake, pwm, coherent = ripple_from_sources(capacitance_uf * 1e-6, link_h)
            print(f'  {capacitance_uf:4.0f}  {brake[0]:.3f}  {pwm[0]:.3f}  '
                  f'{hypot(brake[0], pwm[0]):.3f}  {hypot(brake[1], pwm[1]):.3f}  {coherent[0]:.3f}')


if __name__ == '__main__':
    from argparse import ArgumentParser

    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--from-source', action='store_true',
                        help='include PWM current sources and the D86 rear-knee lead count')
    if parser.parse_args().from_source:
        print_source_ripple()
        raise SystemExit
    for f in (20_000, 40_000, 100_000):
        w=2*pi*f
        cap=z_cap(w,100e-6,.030,3e-9)
        transfer=[abs(cap/motor_branch(w,100e-6,rear)) for rear in (False,True)]
        print(f'{f/1000:.0f} kHz motor PWM into a stiff breakout, front/rear current transfer {transfer}')
    for frequency,duty in ((34333,.578),(25833,.560),(6667,.94)):
        for motor_c,link_h in ((0,.35e-6),(100e-6,.35e-6),(333e-6,.35e-6),
                               (100e-6,20e-9),(333e-6,20e-9)):
            fit = ripple(frequency,duty,60.15,motor_c,link_h)
            trial = ripple(frequency,duty,60.15,motor_c,link_h,6,MLCC_BIASED_C)
            needed = [minimum_count(frequency,duty,60.15,motor_c,link_h,c) for c in (MLCC_BIASED_C,10e-6)]
            print(f'{frequency/1000:.2f} kHz, {motor_c*1e6:.0f} µF/motor, {link_h*1e6:.2f} µH link, '
                  f'fitted {fit}, six ceramics {trial}, fundamental minimum (2/10 µF) {needed}')
