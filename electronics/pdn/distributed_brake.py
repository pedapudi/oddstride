"""Time-domain brake clamp model for the D88 distributed capacitor network."""
from brake_ripple import FUSE_L, FUSE_R, LOCAL_BYPASS_C, MOTOR_ESR, MOTOR_GROUPS, motor_lead
from distributed_ripple import (BRAKE_COUNT, CAN_C, CHOKE_DCR, CHOKE_L, CORE_CAN,
                                CORE_DAMP_OHM, DAMPING_R, MIN_C, MOTOR_CAP_BOUND,
                                PART_ESR, TRUNK_CAN)


def circuit(current, main_on, threshold, hysteresis, sense_delay, switch_delay,
            dump_r, dump_l, duration, motor_cap=MOTOR_CAP_BOUND, link_h=.35e-6):
    """Build a SPICE transient with the regen split across twelve motor bridges."""
    initial = threshold - .3
    lines = [
        'D88 distributed brake clamp',
        f'RD core cd {CORE_DAMP_OHM}',
        f'RDC core ch {CHOKE_DCR}',
        f'LBR ch bf {CHOKE_L}',
        f'RDAMP core bf {DAMPING_R}',
        f'RFBR bf bfi {FUSE_R}',
        f'LFBR bfi brake {FUSE_L}',
        f'CHFC core 0 {LOCAL_BYPASS_C} IC={initial}',
        f'CHFB brake 0 {LOCAL_BYPASS_C} IC={initial}',
        f'RLOAD brake load_a {dump_r}',
        f'LDUMP load_a drain {dump_l}',
        'SQ drain 0 gate 0 FET',
        '.model FET SW(Ron=.0026 Roff=100Meg Vt=2.5 Vh=.025)',
        'DFREE drain brake DFW',
        '.model DFW D(Is=1e-8 Rs=.004 N=1)',
        'RSNS core sense 1000',
        f'CSNS sense 0 {sense_delay / 1000} IC={initial}',
        'VDD vdd 0 5',
        'SCMP vdd cmp sense 0 COMPARATOR',
        f'.model COMPARATOR SW(Ron=.1 Roff=100Meg Vt={threshold - hysteresis / 2} Vh={hysteresis / 2})',
        'RCMP cmp 0 1000',
        f'TDELAY cmp 0 gate 0 Z0=1000 TD={switch_delay}',
        'RGATE gate 0 1000',
    ]

    def reservoir(name, node, cap, esr=PART_ESR):
        lines.extend((f'R{name} {node} {name} {esr}', f'C{name} {name} 0 {cap} IC={initial}'))

    for i, cap in enumerate(CORE_CAN):
        reservoir(f'core{i}', 'cd', MIN_C * cap)
    reservoir('localbr', 'brake', MIN_C * BRAKE_COUNT * CAN_C, PART_ESR / BRAKE_COUNT)
    if main_on:
        reservoir('protected', 'core', MIN_C * 220e-6, PART_ESR)
    for side, groups in enumerate(MOTOR_GROUPS):
        trunk = f'trunk{side}'
        lines.extend((f'RLINK{side} core link{side} {.005 if link_h > 20e-9 else .001}',
                      f'LLINK{side} link{side} {trunk} {link_h}'))
        for i, cap in enumerate(TRUNK_CAN):
            reservoir(f't{side}{i}', trunk, MIN_C * cap)
        for idx, (count, long) in enumerate(groups):
            group = f'{side}{idx}'
            lead = motor_lead(1, long)
            out, motor = f'out{group}', f'm{group}'
            lines.extend((f'RF{group} {trunk} fx{group} {FUSE_R / count}',
                          f'LF{group} fx{group} {out} {FUSE_L / count}',
                          f'RW{group} {out} mid{group} {lead.real / count}',
                          f'LW{group} mid{group} {motor} {lead.imag / count}',
                          f'IREGEN{group} 0 {motor} PWL(0 0 10u {current * count / 12})'))
            reservoir(f'outc{group}', out, MIN_C * CAN_C * count, PART_ESR / count)
            reservoir(f'motc{group}', motor, motor_cap * count, MOTOR_ESR / count)
    lines.extend(('.save v(core) v(brake) v(gate) i(LBR) v(m00) v(m10) v(m11)',
                  '.options method=gear reltol=0.0002',
                  f'.tran .1u {duration} 0 .1u uic', '.end'))
    return '\n'.join(lines)
