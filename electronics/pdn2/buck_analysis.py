#!/usr/bin/env python3
"""First-order loss and output fault estimates for the 12 V supply (150 W, 2026-12-07 circuit)."""
from math import sqrt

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

# MTP2915-6R8MC (C881788): 6.8 uH +-20 % at zero bias, 2.0 mOhm maximum DCR, and one published saturation
# point: a typical 20 % inductance drop at 40 A and 25 C. No L(I) curve: take a straight fall from zero bias
# to that point. Ferrite saturates earlier hot. HOT_FACTOR is an estimate, not a maker figure: the typical
# MnZn ferrite saturation flux falls to about 0.78 of its 25 C value at a 100 C core, which puts the hot
# point near 31.2 A. Measure L(I) hot on the first parts.
L_TYP = 6.8e-6
L_TOL = .20
L_DCR = .0020
L_SATURATION_A = 40.
L_DROP = .20
HOT_FACTOR = .78
L_SATURATION_HOT_A = L_SATURATION_A*HOT_FACTOR
L_FAULT = L_TYP*(1-L_TOL)*(1-L_DROP)
# Worst first-pulse volt-seconds at the 239.8 kHz nominal clock's low corner, from the pdn/sim.py surge runs
# (interpolated in 1/f between the 225 and 250 kHz rows of the clock study).
FIRST_PULSE_VS = 52.56e-6


def limited_peak(valley, volt_seconds, hot=True):
    """Peak current: integrate the tolerance-low L(I) from the valley until the volt-seconds are absorbed.
    hot=True scales the current axis by HOT_FACTOR. Beyond the drop point the inductance is held at its
    dropped value, so a result above that point is off the published curve."""
    point = L_SATURATION_HOT_A if hot else L_SATURATION_A
    l0, k = L_TYP*(1-L_TOL), L_DROP/point
    flux = lambda i: l0*(i-k*i*i/2) if i<=point else flux(point)+L_FAULT*(i-point)
    target = flux(valley)+volt_seconds
    lo, hi = valley, valley+volt_seconds/L_FAULT
    for _ in range(60):
        mid = (lo+hi)/2
        lo, hi = (mid, hi) if flux(mid)<target else (lo, mid)
    return hi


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


def fault_peak(vin, pre_trip_current, threshold, disconnect_time):
    """Protected-rail peak for a welded high-side switch: the rail rises from the overvoltage threshold for
    disconnect_time with the inductor current (at fixed L_FAULT) flowing into the raw bank alone."""
    return threshold+(pre_trip_current*disconnect_time +
                      .5*(vin-threshold)*disconnect_time**2/L_FAULT)/C_RAW_MIN


if __name__ == '__main__':
    for current in (4.95,RATED_A):
        for battery in (30.,42.,58.8):
            terms = losses(current,battery)
            loss = sum(terms.values())
            print(f'{battery:g} V, {current:g} A: {loss:.2f} W, {100*VOUT*current/(VOUT*current+loss):.2f}%')
