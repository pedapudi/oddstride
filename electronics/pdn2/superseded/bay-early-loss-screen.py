#!/usr/bin/env python3
"""First-order loss and output fault estimates for the 12 V supply."""
from cmath import exp, phase
from itertools import product
from math import pi, degrees, sqrt

VOUT = 12.0
TIMING_OHMS = 90_900
FSW = 1e10/TIMING_OHMS
L_TYP = 6.8e-6
RATED_A = 20.0
# Coilcraft SER2918H-682KL. Inductance tolerance is ±10% at zero bias.
L_TOL = .10
L_KNEE_A = 42.0
L_SATURATION_A = 45.9
L_FAULT = L_TYP*(1-L_TOL)*.7

def limited_peak(valley, volt_seconds):
    """Bound the peak by integrating the datasheet's differential-L limits."""
    # Allow the full 10% inductance drop up to the first knee.
    before_knee = L_TYP*(1-L_TOL)*.9
    available = before_knee*max(0.,L_KNEE_A-valley)
    if volt_seconds<=available:
        return valley+volt_seconds/before_knee
    return max(valley,L_KNEE_A)+(volt_seconds-available)/L_FAULT
C_RAW_MIN = 4*330e-6*.8


def compensation_limit(resistance, capacitance, fsw=FSW):
    """TI voltage-mode averaged loop, including half-cycle PWM delay."""
    def parallel(*terms):
        return 1/sum(1/x for x in terms)

    def gain(f, inductance, raw_c, load_c, pwm, logic_r):
        s = 2j*pi*f
        raw = .047/4 + 1/(s*raw_c)
        # The hot pass MOSFETs and shunt add 6.55 mΩ.
        protected = .00655 + parallel(.028/3 + 1/(s*load_c), logic_r) if load_c else 1e5
        z = parallel(raw, protected)
        plant = 15*z/(z + s*inductance + .003)
        amp = parallel(resistance('R_BUCK_COMP') + 1/(s*capacitance('C_BUCK_COMP_Z')),
                       1/(s*capacitance('C_BUCK_COMP_P')))
        divider = parallel(resistance('R_BUCK_FB_T'),
                           resistance('R_BUCK_FF') + 1/(s*capacitance('C_BUCK_FF')))
        return plant*amp/divider*exp(-s/(2*pwm))

    margins, crossovers = [], []
    for factors in product((1-L_TOL,1+L_TOL),(.8,1.2),(0,.8,1.2),(.95,1.05),(.6,1.4)):
        el,cr,co,clock,resist = factors
        args = L_TYP*el, 1320e-6*cr, 660e-6*co, fsw*clock, resist
        lo,hi = 2000.,fsw/3
        if abs(gain(lo,*args)) <= 1 or abs(gain(hi,*args)) >= 1:
            raise ValueError('The compensation crossover is outside the modeled region')
        for _ in range(32):
            mid=(hi+lo)/2
            if abs(gain(mid,*args)) > 1:
                lo=mid
            else:
                hi=mid
        crossovers.append(mid)
        margins.append(180+degrees(phase(gain(mid,*args))))
    return (min(crossovers),max(crossovers)), min(margins)

def losses(load, vin):
    duty = VOUT/vin
    ripple = VOUT*(1-duty)/(FSW*L_TYP)
    rms_sq = load**2+ripple**2/12
    # Use the datasheet 6 V maxima for the two buck MOSFETs. Apply
    # a 1.5× thermal factor and a copper DCR factor for a 100 °C winding.
    high_r = .0056*1.5
    low_r = .0034*1.5
    dcr = .00286*(1+.00393*(100-25))
    # BSC040N10NS5 typical plateau 4.6 V, 12 nC Qgd at 50 V, and 1.3 Ω Rg.
    # The LM5146 driver has 1.5 Ω source and 0.9 Ω sink. Use minimum
    # regulator drive, allow 0.45 V in the bootstrap and add 5 ns for
    # current commutation. Scale Miller charge with line voltage.
    switching_time = 12e-9*(vin/50)*((1.5+1.0+1.3)/(7.3-.45-4.6)
                                    +(.9+1.0+1.3)/4.6)+5e-9
    q_rr = 45e-9
    q_oss = (100+152)*1e-9*(vin/50)
    gate_charge = (72+111)*1e-9
    gate_current = gate_charge*FSW
    return {
        'Q_BUCK_HS':rms_sq*duty*high_r + .5*vin*load*switching_time*FSW + vin*(q_rr+q_oss/2)*FSW,
        'Q_BUCK_LS':rms_sq*(1-duty)*low_r + load*.8*40e-9*FSW,
        'R_BUCK_CS':rms_sq*(1-duty)*.002,
        'L_BUCK':rms_sq*dcr+.65,
        'U_BUCK':vin*(gate_current+.0023),
        'Q_OVP':load**2*.001*1.5,
        'Q_OVP_FWD':load**2*.0027*1.5,
        'R_OVP_CS':load**2*.001,
    }

def fault_peak(vin, pre_trip_current, disconnect_time=10e-6):
    # Estimate post-threshold rise at fixed inductance and V across L at its initial
    # value and directing all inductor current into raw capacitance.
    threshold = .5075*(1+124_000*1.002875/(4990*.9825))
    return threshold+(pre_trip_current*disconnect_time +
                      .5*(vin-threshold)*disconnect_time**2/L_FAULT)/C_RAW_MIN

if __name__ == '__main__':
    for current in (8.6,12.6,RATED_A):
        for battery in (30.,42.,58.8):
            terms = losses(current,battery)
            loss = sum(terms.values())
            print(f'{battery:g} V, {current:g} A: {loss:.2f} W, {100*VOUT*current/(VOUT*current+loss):.2f}%')
    for battery in (58.8,80.):
        # Rated current plus worst-case nominal running ripple.
        inductor_peak = RATED_A+VOUT*(1-VOUT/battery)/(2*FSW*L_FAULT)
        pre_trip = sqrt(inductor_peak**2+2*C_RAW_MIN*(battery-12.0)*(13.0-12.0)/L_FAULT)
        print(f'{battery:g} V high-side short: {fault_peak(battery, pre_trip):.2f} V estimate, excluding deeper saturation and parasitic ringing')
