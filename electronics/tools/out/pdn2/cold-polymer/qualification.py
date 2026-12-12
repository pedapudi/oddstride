"""Apply the fitted buck's D81 and D85 screens to a raw-capacitor substitution."""
from math import sqrt
from pathlib import Path
import json

from buck_analysis import FSW, L_FAULT, RATED_A, VOUT


def fault_terms(vin):
    # LTC4368 divider at its upper trip corner from the fitted design.
    trip = .5075*(1+124_000*1.002875/(4990*.9825))
    before_short = RATED_A+VOUT*(1-VOUT/vin)/(2*FSW*L_FAULT)
    # Lossless energy balance during the rise from 12 V to the trip.
    energy_per_farads = ((vin-VOUT)**2-(vin-trip)**2)/L_FAULT
    # Fitted gate discharge estimate from verify.py's D85 calculation.
    time = 10.46e-6
    extra_charge = (vin-trip)*time**2/(2*L_FAULT)
    return trip,before_short,energy_per_farads,time,extra_charge


def fault_screen(vin, c):
    trip,i0,b,t,a = fault_terms(vin)
    # Same fixed-inductance and raw-bank-only screen as the mounted-board
    # notes. No credit for the protected bank or loads. After the trip
    # carry the initial voltage across L for the estimated discharge time.
    return trip+(sqrt(i0*i0+b*c)*t+a)/c


def minimum_cap(vin, ceiling):
    trip,i0,b,t,a = fault_terms(vin)
    d = ceiling-trip
    # Square (d*C-a)=t*sqrt(i0²+b*C), take the root with positive charge.
    linear = 2*d*a+t*t*b
    constant = a*a-(i0*t)**2
    return (linear+sqrt(linear*linear-4*d*d*constant))/(2*d*d)


def screen(nominal_per_cap):
    c_min = 4*nominal_per_cap*.8
    c_max = 4*nominal_per_cap*1.2+1.10*(2.2e-6+100e-9)
    # D85 maximum tracking current and 100 nF soft-start at its low corner.
    max_slope = (1+28_000/2_000)*12e-6/(100e-9*.9*.85)
    return dict(min_cap_uf=c_min*1e6,maximum_start_current_a=c_max*max_slope,
                fault_peaks_v={str(v):fault_screen(v,c_min) for v in (42.,58.8,80.)})


if __name__=='__main__':
    data = dict(
        fitted=screen(330e-6),c54915544=screen(220e-6),
        logic_regulator_recommended_limit_v=17.,
        d81_80_v_min_cap_uf=1e6*minimum_cap(80.,17.))
    print(json.dumps(data,indent=2))
    Path(__file__).with_suffix('.json').write_text(json.dumps(data,indent=2)+'\n')
