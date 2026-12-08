#!/usr/bin/env python3
"""First-order loss and output fault estimates for the 12 V supply (150 W, 2026-12-07 circuit)."""
from math import sqrt

import numpy as np

VOUT = 12.0
# R_BUCK_RT 39 kOhm and R_BUCK_RT_2 2.7 kOhm in series (both Basic): 41.7 kOhm, 239.8 kHz.
TIMING_OHMS = 39_000 + 2_700
FSW = 1e10/TIMING_OHMS
# LM5146 Table 7.5 gives +-5 % at 400 kHz. Carry that oscillator allowance to 240 kHz and include the
# timing resistor tolerance and drift. The clock sets the first pulse into an output short; at 239.8 kHz its peak
# stays under the inductor's estimated hot 20 % drop point (below) with the Basic 1 % ILIM resistor (2026-12-07).
FSW_LO_RATIO = .95/1.0175
FSW_HI_RATIO = 1.05/.9825
RATED_A = 12.5
# Gate drive: LM5146 VCC comes from the protected 12 V rail through a B5819W (LM5146 Figure 8-2), 11.0 V at
# least and 12.2 V at most (verify.py). The external bias keeps the gate charge off the 58.8 V input: the
# internal 7.3-7.7 V regulator from VIN would add about 1 W inside the LM5146 at 240 kHz. The LP2951 that made
# 8.3-9.6 V from the same rail was removed on 2026-12-07; the LM5146 takes 8-13 V directly. Switching times use
# the lowest bias, driver dissipation the highest.
GATE_BIAS_V = 11.0
GATE_BIAS_MAX_V = 12.2
GATE_SERIES_OHM = 0.    # R_BUCK_HG is a Basic 0 Ohm link, kept as a pad for tuning switch-node ringing

# MTP2915-6R8MC (C881788): 6.8 uH +-20 % at zero bias, 2.0 mOhm maximum DCR, and a typical 20 % inductance drop at
# 40 A and 25 C (COILMX MTP2915 sheet Rev A/0, p. 3). Its L(I) curve (p. 5, 25 C) is flat to 24 A, 9.5 % down at
# 30 A, and ends there. HOT_FACTOR is an estimate, not a maker figure: MnZn power ferrites keep 0.76-0.82 of their
# 25 C saturation flux at 100 C (TDK N87, N97, PC40, PC95; Ferroxcube 3C90, 3C95), and the core of a gapped part
# saturates at a fixed flux, so the current axis scales with it: the hot drop point is near 31.2 A. The maker does not
# name the ferrite, and 40 A is typical, not a minimum: read the hot point as 28-34 A. Measure L(I) hot on the first
# parts.
L_TYP = 6.8e-6
L_TOL = .20
L_DCR = .0020
L_SATURATION_A = 40.
L_DROP = .20
HOT_FACTOR = .78
L_SATURATION_HOT_A = L_SATURATION_A*HOT_FACTOR
# Incremental inductance over zero-bias inductance against current over the 20 % drop point. Up to the point: the
# 6.8 uH curve's own points (p. 5) and the table point. Past it the 6.8 uH curve is not published. The family's
# 15 and 22 uH parts (same body, winding and 2.0 mOhm DCR; L x Isat is 240-270 uVs from 4.7 to 15 uH, one core
# and turn count with different gaps) are drawn past their points: they fall to 19-22 % of zero-bias inductance at
# 1.33 times their drop point, then to 1.5-3.5 uH, the winding with its core saturated. Gapped ferrite collapses
# once the core saturates; it does not roll off gradually. Taken here: a straight fall from 80 % at the point to
# L_RESIDUAL at 1.33 times it, then L_RESIDUAL. The family's lowest value within 2.5 times its point is 1.5 uH (22 uH
# part at 30 A). A larger gap makes the collapse sharper (in a gap-dominated core the collapse width scales about as
# the square root of the inductance), so the 6.8 uH part may reach L_RESIDUAL before 1.33; output_short() reports
# that sensitivity.
L_CURVE = ((0., .6, .75, 1.), (1., .985, .905, .80))
L_COLLAPSE_END = 1.33
L_RESIDUAL = 1.5e-6


def incremental_l(i, l0, point, collapse_end=L_COLLAPSE_END, residual=L_RESIDUAL):
    x = i/point
    if x <= 1.:
        return l0*float(np.interp(x, *L_CURVE))
    return max(residual, float(np.interp(x, (1., collapse_end), (.8*l0, residual))))


def corners(hot=True):
    """Inductance tolerance corners as (zero-bias inductance, drop-point current). Low: -20 % inductance with the
    typical drop point (a wider gap would raise the point; not credited). High: +20 % inductance, whose narrower gap
    reaches the same saturation flux at a current 1/1.2 lower."""
    point = L_SATURATION_HOT_A if hot else L_SATURATION_A
    return ((L_TYP*(1-L_TOL), point), (L_TYP*(1+L_TOL), point/(1+L_TOL)))


def _flux_table(l0, point, top=400., step=.01, **curve):
    i = np.arange(0., top, step)
    l = np.array([incremental_l(x, l0, point, **curve) for x in i])
    return i, np.concatenate(([0.], np.cumsum((l[1:]+l[:-1])/2*step)))


def limited_peak(valley, volt_seconds, hot=True, **curve):
    """Peak current: integrate the incremental L(I) from the valley until the volt-seconds are absorbed, at the
    worse of the two tolerance corners. hot=True scales the current axis by HOT_FACTOR."""
    peaks = []
    for l0, point in corners(hot):
        i, flux = _flux_table(l0, point, **curve)
        peaks.append(float(np.interp(np.interp(valley, i, flux)+volt_seconds, flux, i)))
    return max(peaks)


# Hard output short (raw rail at 0 V), from LM5146-Q1 SNVSB32B:
# - Pulse width. Voltage mode with line feedforward: the ramp starts at 0.3 V (VRAMP(min)) and rises by VIN/15 (kFF)
#   per period, so a pulse ends at COMP or at the duty-cycle clamp, whichever is lower, after 15 x (V - 0.3) / VIN of
#   the period. The volt-seconds on the switch node are then 15 x (V - 0.3) / fsw, whatever VIN does during the pulse.
# - COMP. The output collapse pulls FB below 0.8 V through R_BUCK_FF / C_BUCK_FF, and the error amplifier drives COMP
#   up into C_BUCK_COMP_P (1 nF) and R_BUCK_COMP (1.2 kOhm) with C_BUCK_COMP_Z (220 nF). Its output current is
#   published only as "5 V at 1 mA sourcing". At 1 mA, with FB at 0 V, COMP settles 1 mA x 1.2 kOhm - 0.8 V = 0.4 V
#   higher within a few microseconds (R x Cp = 1.2 us) and then climbs 4.5 mV/us (1 mA into 220 nF); at a few mA it
#   reaches the clamp within the first pulse. The amplifier's current is not published, so the duty-cycle clamp is
#   the bound.
# - Duty-cycle clamp (8.3.11, Table 7.5): CLAMP sits 0.2 + VIN/75 V above COMP (typical; no limits published), so
#   the first pulse after the short carries at most (D x VIN + 3 + 0.2 x VIN) / fsw: the regulated pulse plus the
#   clamp's offset. Each further valley-limit event lowers CLAMP, towards 0.3 + VIN/150 (10 % duty) under a
#   continuous limit; no fold rate is published, so output_short() credits none: every pulse gets the full clamp.
# - Valley limit: the low side senses the shunt during the off time, and while the current is above the threshold
#   the next pulse is skipped. Every pulse therefore starts at or below the threshold.
# - Hiccup: 128 consecutive clock cycles in current limit, then 8192 cycles off and a soft start. In a hard short
#   the off-time decay is only I x (R_DS(on) + shunt + DCR), so every cycle trips the comparator.
# - Minimum off time (200 ns) and maximum duty: the clamp duty at 42-58.8 V is 0.46-0.57, far from either.
CLAMP_OFFSET = lambda vin: .2+vin/75


def full_load_dvin(vout):
    """Duty x VIN of the full-load pulse before the short: regulation plus the rated current through the low-side
    path (on-resistance hot, shunt, winding at 100 C), the larger of the two switch paths."""
    return vout+RATED_A*(FET['r10']*HOT_RDS+BUCK_SHUNT_OHM+L_DCR*1.35)


def output_short(vin, threshold, dvin, fsw, start=None, hiccup_cycles=128, **curve):
    """Cycle-by-cycle inductor current into a hard output short (0 V) at input vin, at the worse tolerance corner.
    threshold: valley limit (A); dvin: duty x VIN of the regulated pulse before the short (V); fsw: clock (Hz);
    start: inductor current when the short arrives at the start of a pulse (default: the threshold).
    Returns the highest peak and the number of pulses before the hiccup."""
    period = 1/fsw
    r_on, r_off = FET['r10']*HOT_RDS+L_DCR*1.35, FET['r10']*HOT_RDS+BUCK_SHUNT_OHM+L_DCR*1.35   # 100 C winding
    worst = None
    for l0, point in corners():
        i_tab, f_tab = _flux_table(l0, point, **curve)
        cur = lambda lam: float(np.interp(lam, f_tab, i_tab))
        lam = float(np.interp(threshold if start is None else start, i_tab, f_tab))
        peak, pulses, steps = 0., 0, 100
        clamp = (dvin+15*CLAMP_OFFSET(vin))/vin           # duty at the clamp
        # Cycle 0 is the one the short arrives in; each of the next hiccup_cycles trips the comparator in its off time.
        for cycle in range(hiccup_cycles+1):
            on = 0. if cycle and cur(lam) > threshold else clamp*period
            pulses += on > 0
            for _ in range(steps):
                lam += (vin-cur(lam)*r_on)*on/steps
            peak = max(peak, cur(lam))
            for _ in range(steps):
                lam -= cur(lam)*r_off*(period-on)/steps
        if worst is None or peak > worst[0]:
            worst = (peak, pulses)
    return worst


# Current share of Q_OVP_FWD and Q_OVP_FWD_2. Copper from the inductor through each MOSFET to the eFuse inputs, solved
# by tools/post.py at 130 C (2026-12-07): 3.9 mOhm through Q_OVP_FWD, 8.7 mOhm through Q_OVP_FWD_2 (its drain is fed
# through the 0.5 oz In2 plane). With 11.9 mOhm hot on-resistance each: 57 % and 43 %. The hotter MOSFET's higher
# on-resistance pulls the split back a little toward equal.
DISCONNECT_SHARE = (.57, .43)
DISCONNECT_COPPER_OHM = (.0039, .0087)


def disconnect_drop(load):
    """Raw rail to the eFuse inputs (the far end of +12V_SUP) through the pair, hot: each path is one MOSFET with its
    copper, and the two paths carry the shares above."""
    return load*DISCONNECT_SHARE[0]*(FET['r10']*HOT_RDS+DISCONNECT_COPPER_OHM[0])


# Raw bank: C_RAW_1 (330 uF liquid) and C_RAW_2/3 (220 uF polymer), at initial minimum tolerance.
C_RAW_MIN = (330e-6+2*220e-6)*.8
BUCK_SHUNT_OHM = .005

# BSC070N10NS5 (C534364) is the one MOSFET type: buck high side, buck low side and the output disconnect.
# Datasheet Rev 2.3: RDS(on) max 10.2 mOhm at 6 V / 7.0 at 10 V; Qg 30/38 nC; Qgd 6/10 nC; Qoss 41/55 nC;
# Qrr 89/179 nC at 40 A, 100 A/us; internal gate resistance 1.0/1.5 Ohm.
FET = dict(r6=.0102, r10=.0070, qg=38e-9, qgd=(6e-9, 10e-9), qoss=55e-9, qrr=(89e-9, 179e-9), qrr_a=40., rg=(1., 1.5))
HOT_RDS = 1.70      # 125 C on-resistance factor from the maker's curves (Diagram 9, 10 V)
# Buck switch on-resistance: both gates are driven above 10 V, so the 10 V maximum applies. The low side is driven from
# VCC, at least 11.1 V (verify.py bias_low). The high side is driven from the bootstrap, VCC less the LM5146 boot diode
# (0.9 V maximum at 20 mA, Table 7.5): at least 10.2 V. The 6 V figure applied while the LP2951 made 8.3-9.6 V.
BUCK_RDS = FET['r10']


def losses(load, vin, *, slow_miller=False, fsw=FSW, winding_c=100.):
    duty = VOUT/vin
    ripple = VOUT*(1-duty)/(fsw*L_TYP)
    rms_sq = load**2+ripple**2/12
    dcr = L_DCR*(1+.00393*(winding_c-25))
    # Plateau 4.8 V. The LM5146 driver has 1.5 Ohm source and 0.9 Ohm sink. Use minimum gate bias, allow
    # 0.90 V in the bootstrap and add 5 ns for current commutation. Scale Miller charge with line voltage.
    q_miller = FET['qgd'][slow_miller]
    inner_gate = FET['rg'][slow_miller]
    voltage_charge = q_miller*vin/50
    t_rise = voltage_charge*(1.5+GATE_SERIES_OHM+inner_gate)/(GATE_BIAS_V-.90-4.8)+2.5e-9
    t_fall = voltage_charge*(.9+GATE_SERIES_OHM+inner_gate)/4.8+2.5e-9
    # LM5146 Table 9-1 weights the turn-on and turn-off energies by the inductor valley and peak currents.
    valley = max(load-ripple/2, 0.)
    switching_loss = .5*vin*fsw*(valley*t_rise+(load+ripple/2)*t_fall)
    # Low-side body-diode recovery charge. The high side turns on into the low side's body diode at the inductor
    # valley current (the dead time ends there), so scale the datasheet charge linearly from its 40 A test current to
    # the valley. Bench double-pulse testing must check this approximation at our di/dt.
    q_rr = FET['qrr'][slow_miller]*valley/FET['qrr_a']
    q_oss = 2*FET['qoss']*(vin/50)
    gate_current = 2*FET['qg']*fsw
    return {
        'Q_BUCK_HS':rms_sq*duty*BUCK_RDS*HOT_RDS + switching_loss + vin*(q_rr+q_oss/2)*fsw,
        'Q_BUCK_LS':rms_sq*(1-duty)*BUCK_RDS*HOT_RDS + load*.8*40e-9*fsw,
        'R_BUCK_CS':rms_sq*(1-duty)*BUCK_SHUNT_OHM,
        # Core loss: a 0.65 W allowance at 11.46 A peak-to-peak ripple and 110 kHz (an estimate carried from the first
        # 110 kHz design, no maker figure), scaled as MnZn ferrite does (Steinmetz, P ~ f^a dB^b with dB ~ ripple at a
        # fixed winding): a = 1.4, b = 2.6, typical of power ferrites at 100-300 kHz (the maker does not name the
        # material; each exponent about +-0.2). Linear in ripple, as before, matched the frequency trend at a fixed
        # input (f^-1 against f^-1.2) but not the input-voltage trend at a fixed clock (ripple^1 against ripple^2.6).
        'L_BUCK':rms_sq*dcr+.65*(fsw/110e3)**1.4*(ripple/11.46)**2.6,
        'U_BUCK':vin*.0021 + GATE_BIAS_MAX_V*(gate_current+.0023),
        # Output disconnect: two BSC070N10NS5 in parallel, driven 11 V or more above their source by the TPS48111
        # pump. Fully enhanced they share by the resistance of each MOSFET with its copper path (DISCONNECT_SHARE).
        'Q_OVP_FWD':(load*DISCONNECT_SHARE[0])**2*FET['r10']*HOT_RDS,
        'Q_OVP_FWD_2':(load*DISCONNECT_SHARE[1])**2*FET['r10']*HOT_RDS,
    }


def fault_peak(vin, start_current, threshold, disconnect_time, rail=VOUT, **curve):
    """Protected-rail peak for a welded high-side switch, at the worse tolerance corner: the full input across the
    inductor (a stiff source, which overstates the current) charges the raw bank alone from `rail` with the inductor
    starting at start_current, until the rail reaches the overvoltage threshold and for disconnect_time after.
    The current runs far past the drop point (hundreds of amps), so the inductance is the collapsed L(I); held at
    80 % of nominal, as it was until 2026-12-07, the peak read 0.8-1.0 V low."""
    worst = 0.
    for l0, point in corners():
        i_tab, f_tab = _flux_table(l0, point, top=3000., step=.05, **curve)
        lam, v, trip, t, dt = float(np.interp(start_current, i_tab, f_tab)), rail, None, 0., 2e-9
        while trip is None or t < trip+disconnect_time:
            i = float(np.interp(lam, f_tab, i_tab))
            lam += (vin-v)*dt
            v += i*dt/C_RAW_MIN
            t += dt
            if trip is None and v >= threshold:
                trip = t
        worst = max(worst, v)
    return worst


if __name__ == '__main__':
    for current in (4.95,RATED_A):
        for battery in (30.,42.,58.8):
            terms = losses(current,battery)
            loss = sum(terms.values())
            print(f'{battery:g} V, {current:g} A: {loss:.2f} W, {100*VOUT*current/(VOUT*current+loss):.2f}%')
