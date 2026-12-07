"""Evaluate the LM5146 voltage-mode loop with the mixed raw capacitor bank (6.8 uH, 239.8 kHz since 2026-12-07)."""
from itertools import product
from math import pi
from cmath import phase

import numpy as np
from scipy.optimize import brentq
from buck_analysis import FSW, FSW_LO_RATIO, FSW_HI_RATIO, L_TYP, L_TOL

POLY_COUNT = 2           # 220 uF polymers on the raw rail (three before the 150 W rating)
POLY = POLY_COUNT*220e-6
LIQUID = 330e-6
PROTECTED = 3*220e-6
FB_TOP = 28_000
# Initial maximum ESR at 100 kHz, and the 150% allowance after endurance.
POLY_ESR = (0., .045)
PROT_ESR = (0., .042)
HOT_LIQUID = (0., .047)
COLD_LIQUID = (0., .047, 2.5*.047, 5*.047)
CAP_TOL = (.8, 1.2)


def parallel(*z):
    return 1/sum(1/x for x in z)


def plant(s, poly, liquid, ep, el, protected, eo, load, l):
    raw = ep/POLY_COUNT+1/(s*poly)
    if liquid:
        raw = parallel(raw, el+1/(s*liquid))
    out = parallel(raw, .00655+parallel(eo/3+1/(s*protected), load)) if protected else raw
    return 15*out/(out+s*l+.003)


def gain(s, params, components, clock):
    r, cz, cp, rf, cf = components
    zf = parallel(r+1/(s*cz), 1/(s*cp))
    y = 1/FB_TOP+1/(rf+1/(s*cf))
    return plant(s,*params)*zf*y*np.exp(-s/(2*clock))


def verify(components, liquid_esrs, closed, *, liquid_present=True):
    resistors = (.9835,1.0165)
    ceramic = (.9*.85,1.1*1.15)
    pole_tol = (.9*.85,1.1*1.15)    # C_BUCK_COMP_P: Basic X7R since 2026-12-07
    ff_tol = (.948,1.052)           # C_BUCK_FF stays C0G: with X7R the margin falls to 49.8 deg and the crossing turns ambiguous
    corners = product(CAP_TOL,CAP_TOL if liquid_present else (0.,),POLY_ESR,liquid_esrs,
                      CAP_TOL if closed else (0.,),PROT_ESR if closed else (0.,),
                      (.6,1e6) if closed else (1.,),
                      (L_TYP*(1-L_TOL),L_TYP*(1+L_TOL)),(FSW*FSW_LO_RATIO,FSW*FSW_HI_RATIO),
                      resistors,ceramic,pole_tol,resistors,ff_tol)
    min_phase = 360.
    low_hz,high_hz = float('inf'),0.
    count,unclear = 0,0
    worst = None
    for p,e,rp,re,o,ro,load,l,clock,*tol in corners:
        parameters = (p*POLY,e*LIQUID,rp,re,o*PROTECTED,ro,load,l)
        parts = tuple(x*t for x,t in zip(components,tol))
        f = np.geomspace(10.,clock/3,200)
        response = gain(2j*pi*f,parameters,parts,clock)
        mag = np.abs(response)
        angle = np.unwrap(np.angle(response))
        crossings = np.flatnonzero((mag[:-1]>=1)!=(mag[1:]>=1))
        if len(crossings)!=1 or not mag[0]>1>mag[-1]:
            unclear += 1
        count += 1
        for idx in crossings:
            fc = brentq(lambda hz:abs(gain(2j*pi*hz,parameters,parts,clock))-1.,f[idx],f[idx+1])
            a = phase(gain(2j*pi*fc,parameters,parts,clock))
            a += 2*pi*round((angle[idx]-a)/(2*pi))
            pm = 180+a*180/pi
            if pm<min_phase:
                min_phase = pm
                worst = (parameters,clock,tol)
            low_hz = min(low_hz,fc)
            high_hz = max(high_hz,fc)
    return dict(phase_margin_deg=min_phase,crossover_hz=(low_hz,high_hz),
                ambiguous_corners=unclear,corners=count,worst=worst)


def phase_margins(resistance, capacitance):
    components = (resistance('R_BUCK_COMP'),capacitance('C_BUCK_COMP_Z'),
                  capacitance('C_BUCK_COMP_P'),resistance('R_BUCK_FF'),
                  capacitance('C_BUCK_FF'))
    return {temperature:{switch:verify(components,esr,switch=='closed',liquid_present=present)
                         for switch in ('open','closed')}
            for temperature,esr,present in ((-20,COLD_LIQUID,True),(85,HOT_LIQUID,True),
                                            ('liquid branch open',(0.,),False))}
