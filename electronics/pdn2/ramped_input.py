"""Input current, ripple and loss with the specified source inductance."""
from functools import lru_cache
from itertools import product
from math import pi

import numpy as np

from buck_analysis import FSW, FSW_HI_RATIO, FSW_LO_RATIO, L_TYP, L_TOL, VOUT
from input_ripple import BIAS

CERAMICS=7    # 150 W, 240 kHz: four would keep the polymer under its 3.5 A rating (2.72 A), but the 0.44 Ohm damper would then carry 3.3 W instead of 1.0 W at 58.8 V; seven kept
CERAMIC_C=2.2e-6
POLYMER_C=220e-6
POLYMER_ESR=(.010,.030)
DAMP_RESISTANCE=.22
POLYMER_CURRENT=3.5
MAX_RAMP_V_MS=2.
MAX_CAPACITANCE=POLYMER_C*1.2+CERAMICS*CERAMIC_C*1.1*1.15
LINK_L=(.50e-6,2.30e-6)
LINK_R=(.008,.077)
CORE_CAP=220e-6*.8
CORE_CER=9.4e-6
THERMAL_RESISTORS=('R_BUCK_DAMP_1','R_BUCK_DAMP_2')


def harmonics(vin,load,hz,n):
    duty=VOUT/vin
    ripple=VOUT*(1-duty)/(hz*L_TYP*(1-L_TOL)*.9)
    z=2j*pi*n
    end=np.exp(-z*duty)
    base=(1-end)/z
    slope=(base-duty*end)/z
    energy=2*abs((load-ripple/2)*base+ripple*slope/duty)**2
    total=load**2*duty*(1-duty)+duty*ripple**2/12
    return energy,max(0.,total-float(energy.sum()))


def transfer_bounds(shunt, source_real, source_lo, source_hi):
    """Bound the bus and cable response over every link L at each harmonic."""
    g,b=shunt.real,shunt.imag
    disc=np.hypot(1+2*g*source_real,2*b*source_real)
    with np.errstate(divide='ignore',invalid='ignore'):
        roots=((1+2*g*source_real+disc)/(2*b),
               -2*b*source_real**2/(1+2*g*source_real+disc))
    x=np.stack([source_lo,source_hi,*(np.clip(k,source_lo,source_hi) for k in roots),
                np.clip(b/abs(shunt)**2,source_lo,source_hi)])
    z=source_real+1j*x
    denominator=abs(1+shunt*z)**2
    return np.max(abs(z)**2/denominator,axis=0),np.max(1/denominator,axis=0)


@lru_cache
def switching(vin,load):
    bias=BIAS[min(BIAS,key=lambda v:abs(vin-v))]
    n=np.arange(1.,513.)
    branches_a=[]
    for hz in (FSW*FSW_LO_RATIO,FSW*FSW_HI_RATIO):
        ih,tail=harmonics(vin,load,hz,n)
        omega=2*pi*hz*n
        for r,cer,esl,cap,esr,bulk_l,core in product(
              LINK_R,(.9*.85,1.1*1.15),(.6e-9,6e-9),(.8,1.2),
              POLYMER_ESR,(10e-9,70e-9),(0.,.015,.030)):
            upstream=0j if not core else 1/(1j*omega*CORE_CER+1/(.024+1j*omega*2e-6)
                                            +1/(core-1j/(omega*CORE_CAP)))
            ceramic=1/(.002+1j*(omega*esl-1/(omega*CERAMICS*CERAMIC_C*cer*bias)))
            # Use the low resistor corner for transfer and the high one for loss.
            rc=1/(2*DAMP_RESISTANCE*.99+esr+1j*(omega*bulk_l-1/(omega*POLYMER_C*cap)))
            bus,feed=transfer_bounds(ceramic+rc,r+np.real(upstream),
                                     omega*LINK_L[0]+np.imag(upstream),omega*LINK_L[1]+np.imag(upstream))
            branches_a.append(np.sqrt(np.array([*(abs(y)**2@ (bus*ih) for y in (ceramic,rc)),
                                                 feed@ih])+tail))
    rms=np.max(branches_a,axis=0)
    return dict(ceramic_a=float(rms[0]),polymer_a=float(rms[1]),link_ac_a=float(rms[2]))


def input_heat(vin,load):
    currents=switching(vin,load)
    a=currents['polymer_a']
    return {'C_BUCK_IN':a*a*max(POLYMER_ESR),
            **{ref:a*a*DAMP_RESISTANCE*1.01 for ref in THERMAL_RESISTORS},
            **{f'C_BUCK_HF_{i}':currents['ceramic_a']**2*.002/CERAMICS for i in range(1,CERAMICS+1)}}
