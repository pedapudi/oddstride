"""Evaluate the LM5146 voltage-mode loop with the mixed raw capacitor bank (6.8 uH, 239.8 kHz since 2026-12-07),
the protected-rail response to a load step and the raw-rail response to a load release."""
from itertools import product
from math import pi
from cmath import phase

import numpy as np
from scipy.linalg import expm
from scipy.optimize import brentq
from buck_analysis import FSW, FSW_LO_RATIO, FSW_HI_RATIO, L_TYP, L_TOL, L_DCR

POLY_COUNT = 2           # 220 uF polymers on the raw rail (three before the 150 W rating)
POLY = POLY_COUNT*220e-6
LIQUID = 330e-6
# Protected rail: two 22 uF 25 V X5R 1206 (C_12V_1, C_12V_2) at the eFuse inputs. The three 220 uF polymer cans
# left on 2026-12-07; the loop margin and the load-step droop below are the checks that replaced their 470 uF rule.
PROTECTED_COUNT = 2
PROTECTED = PROTECTED_COUNT*22e-6
# Low end: about 40 % left at 12 V DC bias (the maker's curve for this 25 V 1206 part, read as an estimate), then
# 0.9 tolerance, 0.85 temperature and 0.875 ageing. High end: tolerance and temperature at zero bias.
PROT_TOL = (.40*.9*.85*.875, 1.1*1.15)
PROT_ESR = (0., .005)    # per capacitor
# Series path from the raw node to the protected bank: two BSC070N10NS5 in parallel (Q_OVP_FWD, Q_OVP_FWD_2),
# 6.0 mOhm typical cold / 2 at the low end, 7.0 mOhm x 1.7 hot / 2 plus 0.7 mOhm copper at the high end.
DISCONNECT_R = (.003, .0066)
FB_TOP = 28_000
# Initial maximum ESR at 100 kHz, and the 150% allowance after endurance.
POLY_ESR = (0., .045)
HOT_LIQUID = (0., .047)
COLD_LIQUID = (0., .047, 2.5*.047, 5*.047)
CAP_TOL = (.8, 1.2)
# Feed-forward pair: X7R with a 10 % allowance for bias (about 11 V across it) and ageing on top of tolerance and
# temperature; C0G at tolerance and its 30 ppm/K over 25-125 C.
X7R_FF = (.9*.85*.9, 1.1*1.15)
C0G_FF = (.948, 1.052)


def parallel(*z):
    return 1/sum(1/x for x in z)


def plant(s, poly, liquid, ep, el, protected, eo, rs, load, l):
    raw = ep/POLY_COUNT+1/(s*poly)
    if liquid:
        raw = parallel(raw, el+1/(s*liquid))
    out = parallel(raw, rs+parallel(eo/PROTECTED_COUNT+1/(s*protected), load)) if protected else raw
    return 15*out/(out+s*l+.003)


def gain(s, params, components, clock):
    r, cz, cp, rf, cf = components
    zf = parallel(r+1/(s*cz), 1/(s*cp))
    y = 1/FB_TOP+1/(rf+1/(s*cf))
    return plant(s,*params)*zf*y*np.exp(-s/(2*clock))


def verify(components, liquid_esrs, closed, *, liquid_present=True, ff_tol=C0G_FF):
    resistors = (.9835,1.0165)
    ceramic = (.9*.85,1.1*1.15)
    pole_tol = (.9*.85,1.1*1.15)    # C_BUCK_COMP_P: Basic X7R since 2026-12-07
    corners = product(CAP_TOL,CAP_TOL if liquid_present else (0.,),POLY_ESR,liquid_esrs,
                      PROT_TOL if closed else (0.,),PROT_ESR if closed else (0.,),
                      DISCONNECT_R if closed else (0.,),
                      (.6,1e6) if closed else (1.,),
                      (L_TYP*(1-L_TOL),L_TYP*(1+L_TOL)),(FSW*FSW_LO_RATIO,FSW*FSW_HI_RATIO),
                      resistors,ceramic,pole_tol,resistors,ff_tol)
    min_phase = 360.
    low_hz,high_hz = float('inf'),0.
    count,unclear = 0,0
    worst = None
    for p,e,rp,re,o,ro,rs,load,l,clock,*tol in corners:
        parameters = (p*POLY,e*LIQUID,rp,re,o*PROTECTED,ro,rs,load,l)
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


def compensation(resistance, capacitance):
    """Nominal compensation parts and the feed-forward tolerance: C_BUCK_FF (X7R) and C_BUCK_FF_2 (C0G) in
    parallel, at the sum's lowest and highest corners."""
    x7r, c0g = capacitance('C_BUCK_FF'), capacitance('C_BUCK_FF_2')
    cf = x7r+c0g
    ff_tol = ((x7r*X7R_FF[0]+c0g*C0G_FF[0])/cf, (x7r*X7R_FF[1]+c0g*C0G_FF[1])/cf)
    return (resistance('R_BUCK_COMP'),capacitance('C_BUCK_COMP_Z'),capacitance('C_BUCK_COMP_P'),
            resistance('R_BUCK_FF'),cf), ff_tol


def phase_margins(resistance, capacitance):
    components, ff_tol = compensation(resistance, capacitance)
    return {temperature:{switch:verify(components,esr,switch=='closed',liquid_present=present,ff_tol=ff_tol)
                         for switch in ('open','closed')}
            for temperature,esr,present in ((-20,COLD_LIQUID,True),(85,HOT_LIQUID,True),
                                            ('liquid branch open',(0.,),False))}


def step_model(L, poly_c, poly_esr, liq_c, liq_esr, r_ser, prot_c, prot_esr, comp, clock, l_ser=5e-9, output='protected'):
    """Small-signal state space of the closed loop: the inductor, the raw bank, the disconnect with its path
    inductance, the protected bank, the Type III compensator and a Pade(1,1) half-period modulator delay.
    Input: load current drawn from the protected rail. Output: protected-rail voltage, or with output='raw' the
    raw-rail voltage (the node the overvoltage comparator divides)."""
    R, Cz, Cp, Rff, Cff = comp
    tau = 1/(2*clock)

    def f(x, u):
        iL, vp, vl, iser, vpc, vcff, vcp, vcz, z = x
        gp, gl = 1/poly_esr, (1/liq_esr if liq_c else 0.)
        vraw = (iL-iser+vp*gp+vl*gl)/(gp+gl)
        vsup = vpc-prot_esr*(u-iser)
        iff = (vraw-vcff)/Rff
        iin = vraw/FB_TOP+iff
        usw = -15*vcp                          # modulator: VIN/VRAMP = 15 with line feed-forward
        return np.array([(-usw+z-L_DCR*iL-vraw)/L, (vraw-vp)*gp/poly_c, (vraw-vl)*gl/liq_c if liq_c else 0.,
                         (vraw-r_ser*iser-vsup)/l_ser, (iser-u)/prot_c, iff/Cff,
                         (iin-(vcp-vcz)/R)/Cp, (vcp-vcz)/(R*Cz), (2/tau)*(2*usw-z)]), (vraw if output=='raw' else vsup)
    n = 9
    A = np.array([f(e, 0.)[0] for e in np.eye(n)]).T
    B = f(np.zeros(n), 1.)[0]
    C = np.array([f(e, 0.)[1] for e in np.eye(n)])
    D = f(np.zeros(n), 1.)[1]
    return A, B, C, D


def _worst_unit_step(resistance, capacitance, output, t_end=1e-3, dt=.5e-6):
    """Lowest excursion (V per A, negative) of `output` for a 1 A load step, over the inductance, clock, capacitor,
    ESR, liquid-branch and disconnect-resistance corners, compensation nominal."""
    comp, _ = compensation(resistance, capacitance)
    worst = 0.
    for L, clock, p, ep, liquid, o, eo, rs in product(
            (L_TYP*(1-L_TOL), L_TYP*(1+L_TOL)), (FSW*FSW_LO_RATIO, FSW*FSW_HI_RATIO), CAP_TOL, POLY_ESR,
            ((.8*LIQUID, .047), (1.2*LIQUID, .047), (.8*LIQUID, 5*.047), (0., 0.)), PROT_TOL, PROT_ESR, DISCONNECT_R):
        A, B, C, D = step_model(L, p*POLY, max(ep, 1e-4)/POLY_COUNT, liquid[0], liquid[1] or 1e-4, rs,
                                o*PROTECTED, max(eo, 1e-4)/PROTECTED_COUNT, comp, clock, output=output)
        n = len(B)
        M = expm(np.block([[A, B[:, None]], [np.zeros((1, n+1))]])*dt)
        Phi, Gam = M[:n, :n], M[:n, n]
        x = np.zeros(n); low = 0.
        for _ in range(int(t_end/dt)):
            x = Phi@x+Gam
            low = min(low, C@x+D)
        worst = min(worst, low)
    return worst


def load_step(resistance, capacitance, amps):
    """Lowest protected-rail excursion (V, negative) for a load step of `amps`, over the inductance, clock,
    capacitor, ESR, liquid-branch and disconnect-resistance corners, compensation nominal. Includes the
    resistive drop through the disconnect."""
    return amps*_worst_unit_step(resistance, capacitance, 'protected')


def load_release(resistance, capacitance, amps):
    """Highest raw-rail rise (V) when a load of `amps` is released at once, over the same corners: the linear
    model's release is the step mirrored. The raw rail is what the overvoltage comparator divides. Two large-signal
    limits the linear model lacks were checked on 2026-12-07 by integrating the same equations with them added
    (layout/pdn2/release_check.py: switch-node average held at or above 0 V, and no negative inductor current as in
    diode emulation): at 12.5 A neither changes the peak, which comes as the inductor current falls through the
    released load."""
    return -amps*_worst_unit_step(resistance, capacitance, 'raw')
