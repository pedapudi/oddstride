"""Split LM5146 input current between the rated reservoir, ceramics and feed."""
from cmath import exp
from itertools import product
from math import pi, sqrt

from buck_analysis import FSW, FSW_HI_RATIO, FSW_LO_RATIO, L_TYP, L_TOL, VOUT

BULK_ESR = .047
BULK_CAPACITANCE = 330e-6
CERAMIC_CAPACITANCE = 6 * 2.2e-6
# Rounded-down values from the Murata DC-bias graph at each line case.
BIAS = {30.: .70, 42.: .57, 46.63: .52, 58.8: .40}


def bulk_current(line, load):
    duty = VOUT / line
    bias = BIAS[min(BIAS, key=lambda voltage: abs(line - voltage))]
    clock = (FSW * FSW_LO_RATIO, FSW * FSW_HI_RATIO)
    feed_resistance, feed_inductance = (.015, .060), (.5e-6, 1.5e-6)
    bulk_inductance, bank_inductance = (10e-9, 70e-9), (.6e-9, 6e-9)
    # Initial tolerance and X7R temperature limits apply independently.
    bank_capacitance = (.9*.85, 1.1*1.15)
    winding = L_TYP * (1-L_TOL) * .9
    worst = 0.
    for hz, feed_r, feed_l, bulk_l, bulk_c, bank_l, bank_c in product(
        clock, feed_resistance, feed_inductance, bulk_inductance,
        (.8*BULK_CAPACITANCE, 1.2*BULK_CAPACITANCE), bank_inductance, bank_capacitance,
    ):
        delta = VOUT * (1-duty) / (hz*winding)
        # Parseval total for a gated triangular current without its DC term.
        source_rms_sq = load**2 * duty * (1-duty) + duty * delta**2 / 12
        assigned_source, assigned_bulk = 0., 0.
        for harmonic in range(1,65):
            k = 2j*pi*harmonic
            end = exp(-k*duty)
            constant = (1-end)/k
            linear = (constant-duty*end)/k
            harmonic_rms_sq = 2*abs((load-delta/2)*constant+delta*linear/duty)**2
            omega = 2*pi*harmonic*hz
            bulk_y = 1/(BULK_ESR+1j*(omega*bulk_l-1/(omega*bulk_c)))
            bank_y = 1/(.002+1j*(omega*bank_l-1/(omega*CERAMIC_CAPACITANCE*bias*bank_c)))
            feed_y = 1/(feed_r+1j*omega*feed_l)
            assigned_bulk += harmonic_rms_sq * abs(bulk_y/(bulk_y+bank_y+feed_y))**2
            assigned_source += harmonic_rms_sq
        # The three branches are inductive above the evaluated harmonics.
        # Assign all omitted source RMS to the reservoir as an upper allowance.
        worst=max(worst, sqrt(assigned_bulk+max(0.,source_rms_sq-assigned_source)))
    return worst
