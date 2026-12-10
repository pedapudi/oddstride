"""+5V_PRI band from parts.csv: the one place verify.py, sim.py, button_timing.py, soft_off.py, soft_power.py and
sim/circuits/revb/precharge.py read the motor core's 5 V rail from (Neon pin review R3, 2026-12-09).

U_BUCK_5V is an LM5017 (SNVS783K). VOUT = V_FB,avg x (1 + R_B5_T/R_B5_B).
- The LM5017 starts each on-time when FB falls to its threshold (7.3.1: valley regulation; V_FB 1.20-1.25 V, 6.5).
- The type 3 network (R_RIP and C_RIP from SW, C_RAC into FB; Table 7-1) puts a triangle of (VIN - VOUT) x tON /
  (R_RIP x C_RIP) on FB, so FB averages half of it above the threshold.
- tON = 1e-10 x R_RON / VIN (Eq. 3). Test row tON3 (75 V, 250 kohm, nearest our 220k) gives 0.75-1.5x the
  equation (6.6).
- C_RIP is X7R: +-10 % and +-15 % over temperature. R_RON and R_RIP are at RTK.
- The high corner is at 58.8 V. The low corner is at 25 V, the lowest 10S running cutoff.
- The divider is at RTK, the stability basis (P59): tolerance, TCR, solder heat and the full 1000 h rated-load life
  shift, which a divider at about 80 uW will not see. The corner is the basis, not an expected value.
"""
import csv, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
RTK = .01 + 100e-6 * 65 + .01 + .01   # 1 % thick film on the stability basis (P59; verify.py RTK)


def _value(ref):
    row = next(r for r in csv.DictReader(open(f'{HERE}/parts.csv')) if r['ref'] == ref)
    m = re.match(r'([\d.]+)\s*(p|n|u|m|k|M)?', row['value'].replace('ohm', ''))
    return float(m[1]) * {'p': 1e-12, 'n': 1e-9, 'u': 1e-6, 'm': 1e-3, 'k': 1e3, 'M': 1e6, None: 1}[m[2]]


def _ripple(vin, k, c):
    """FB ripple p-p (V) at input vin, on-time factor k, C_RIP factor c."""
    return (vin - 5) / vin * k * 1e-10 * _value('R_RON') / (_value('R_RIP') * _value('C_RIP') * c)


def _gain(s):
    return 1 + _value('R_B5_T') * (1 + s * RTK) / (_value('R_B5_B') * (1 - s * RTK))


RIP5 = (_ripple(25, .75 * (1 - RTK) / (1 + RTK), 1.1 * 1.15), _ripple(58.8, 1.5 * (1 + RTK) / (1 - RTK), .9 * .85))
LO5 = (1.20 + RIP5[0] / 2) * _gain(-1)
HI5 = (1.25 + RIP5[1] / 2) * _gain(1)
BAND = (LO5, HI5)

if __name__ == '__main__':
    print(f'+5V_PRI {LO5:.3f} to {HI5:.3f} V; FB ripple {RIP5[0] * 1e3:.0f} to {RIP5[1] * 1e3:.0f} mV p-p')
