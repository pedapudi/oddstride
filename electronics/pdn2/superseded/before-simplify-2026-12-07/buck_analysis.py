#!/usr/bin/env python3
"""First-order loss and output fault estimates for the 12 V supply."""
from math import sqrt

VOUT = 12.0
TIMING_OHMS = 75_000
FSW = 1e10/TIMING_OHMS
# LM5146 Table 7.5 gives ±5% at 400 kHz. Carry that oscillator
# allowance to 133 kHz and include the timing resistor tolerance and drift.
# 133.3 kHz is the lowest clock (Basic 75 kΩ) at which the first pulse into
# an output short stays on the inductor's published curve at 150 W.
FSW_LO_RATIO = .95/1.0175
FSW_HI_RATIO = 1.05/.9825
L_TYP = 10e-6
RATED_A = 12.5
GATE_BIAS_V = 8.29
GATE_SERIES_OHM = .22
# C247020 initial resistance tolerance and drift to 125 °C.
GATE_SERIES_MAX_OHM = GATE_SERIES_OHM*(1+.05+800e-6*(125-25))

# FC-SE2918-100M (C3037600). Inductance tolerance is ±20% at zero bias.
# The maker publishes one saturation point, a typical 30% drop at 32.1 A
# and 25 °C, and no L(I) curve: take a straight fall from zero bias to that
# point. Ferrite saturates earlier when hot; no hot figure is published.
L_TOL = .20
L_SATURATION_A = 32.1
L_FAULT = L_TYP*(1-L_TOL)*.7
FIRST_PULSE_VS = 94.37e-6   # worst first-pulse volt-seconds at 133.3 kHz, from the pdn/sim.py runs (1/f scaling between 130 and 150 kHz)

def limited_peak(valley, volt_seconds):
    """Peak current: integrate the tolerance-low L(I) from the valley until the volt-seconds are absorbed.
    Beyond the published point the inductance is held at 70%, so a result above L_SATURATION_A is off the curve."""
    l0, k = L_TYP*(1-L_TOL), .3/L_SATURATION_A
    flux = lambda i: l0*(i-k*i*i/2) if i<=L_SATURATION_A else flux(L_SATURATION_A)+L_FAULT*(i-L_SATURATION_A)
    target = flux(valley)+volt_seconds
    lo, hi = valley, valley+volt_seconds/L_FAULT
    for _ in range(60):
        mid = (lo+hi)/2
        lo, hi = (mid, hi) if flux(mid)<target else (lo, mid)
    return hi
C_RAW_MIN = (330e-6+2*220e-6)*.8
BUCK_SHUNT_OHM = .005


def losses(load, vin, *, slow_miller=False, fsw=FSW, winding_c=100.):
    duty = VOUT/vin
    ripple = VOUT*(1-duty)/(fsw*L_TYP)
    rms_sq = load**2+ripple**2/12
    # Use the datasheet 6 V maxima for the two buck MOSFETs. Apply
    # a 1.70× bound from the 125 °C on-resistance curves and a copper
    # DCR factor for the specified winding temperature.
    high_r = .0102*1.70
    low_r = .0034*1.70
    dcr = .0026*(1+.00393*(winding_c-25))
    # BSC070N10NS5 plateau 4.8 V, 6 nC typical / 10 nC max at 50 V.
    # Its internal gate resistance is 1 Ω typical and 1.5 Ω maximum.
    # The LM5146 driver has 1.5 Ω source and 0.9 Ω sink. Use minimum
    # gate bias, allow 0.90 V in the bootstrap and add 5 ns for
    # current commutation. Scale Miller charge with line voltage.
    q_miller, inner_gate = (10e-9,1.5) if slow_miller else (6e-9,1.)
    gate_r = GATE_SERIES_MAX_OHM if slow_miller else GATE_SERIES_OHM
    voltage_charge = q_miller*vin/50
    t_rise = voltage_charge*(1.5+gate_r+inner_gate)/(GATE_BIAS_V-.90-4.8)+2.5e-9
    t_fall = voltage_charge*(.9+gate_r+inner_gate)/4.8+2.5e-9
    # LM5146 Table 9-1 weights the turn-on and turn-off energies by
    # the inductor valley and peak currents respectively.
    switching_loss = .5*vin*fsw*((load-ripple/2)*t_rise+(load+ripple/2)*t_fall)
    # Datasheet charge at 50 A, scaled linearly to the inductor peak.
    # Bench double-pulse testing must check this approximation at our di/dt.
    q_rr = (178e-9 if slow_miller else 89e-9)*(load+ripple/2)/50
    q_oss = (55+152)*1e-9*(vin/50)
    gate_charge = (38+111)*1e-9
    gate_current = gate_charge*fsw
    return {
        'Q_BUCK_HS':rms_sq*duty*high_r + switching_loss + vin*(q_rr+q_oss/2)*fsw,
        'Q_BUCK_LS':rms_sq*(1-duty)*low_r + load*.8*40e-9*fsw,
        'R_BUCK_CS':rms_sq*(1-duty)*BUCK_SHUNT_OHM,
        # Core loss: the 0.65 W allowance at 11.46 A peak-to-peak ripple, scaled with ripple (estimate).
        'L_BUCK':rms_sq*dcr+.65*ripple/11.46,
        'U_BUCK':vin*.0021 + GATE_BIAS_V*(gate_current+.0023),
        'U_GATE_BIAS':(VOUT-GATE_BIAS_V)*(gate_current+.0023) + VOUT*.012,
        'Q_OVP':load**2*.001*1.70,
        'Q_OVP_FWD':load**2*.0027*1.70,
        'R_OVP_CS':load**2*.001,
    }

def fault_peak(vin, pre_trip_current, disconnect_time=10e-6):
    # Estimate post-threshold rise at fixed inductance and V across L at its initial
    # value and directing all inductor current into raw capacitance.
    threshold = .5075*(1+124_000*1.002875/(4990*.9825))
    return threshold+(pre_trip_current*disconnect_time +
                      .5*(vin-threshold)*disconnect_time**2/L_FAULT)/C_RAW_MIN

if __name__ == '__main__':
    for current in (3.86,5.58,RATED_A):
        for battery in (30.,42.,58.8):
            terms = losses(current,battery)
            loss = sum(terms.values())
            print(f'{battery:g} V, {current:g} A: {loss:.2f} W, {100*VOUT*current/(VOUT*current+loss):.2f}%')
    for battery in (58.8,80.):
        # Rated current plus worst-case nominal running ripple.
        inductor_peak = RATED_A+VOUT*(1-VOUT/battery)/(2*FSW*L_FAULT)
        pre_trip = sqrt(inductor_peak**2+2*C_RAW_MIN*(battery-12.0)*(13.0-12.0)/L_FAULT)
        print(f'{battery:g} V high-side short: {fault_peak(battery, pre_trip):.2f} V estimate, excluding deeper saturation and parasitic ringing')
