"""D91 continuous-press time from the contact, for −40 to 85 °C."""
from math import log
from soft_off import charge_time

def limits(r, c, upper, lower, filter_r, filter_c):
    rt = .01 + 65*100e-6
    # Rubycon MU, ±10% initial and an additional ±6% environmental allowance.
    # Opposite divider corners include both comparator input currents and offset.
    ref_lo = lower*(1-rt)/(lower*(1-rt) + upper*(1+rt))
    ref_hi = lower*(1+rt)/(lower*(1+rt) + upper*(1-rt))
    v = 4.75  # Worst fractional offset and leakage occur at minimum supply.
    err = .004 + 100e-9*(upper*lower/(upper+lower))*(1+rt)
    # 150 nA switch leakage, 50 nA outward comparator bias, 40 nA capacitor
    # insulation at threshold and a 10 nA assembly leakage allowance.
    fast = charge_time(r*(1-rt), c*.90*.94, v, v*ref_lo-err, .001, 210e-9)
    slow = charge_time(r*(1+rt), c*1.10*1.06, v, v*ref_hi+err, 0, -200e-9)
    filter_max = -filter_r*(1+rt)*filter_c*1.10*1.15*log(1-2.4/(v-.05))
    nominal = r*c*log(1+lower/upper) - filter_r*filter_c*log(.5)
    return nominal, fast, slow + filter_max + .020
