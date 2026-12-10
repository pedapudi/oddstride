"""D85 startup bounds and battery undervoltage corner calculations."""
from itertools import product
from math import log

from protection import bounds, parallel, weighted_voltage

# X7R/X5R initial ±10% tolerance and ±15% temperature characteristic.
# The pass-FET gate network separately allows capacitance to fall to half
# its room-temperature nominal value with bias, temperature and tolerance.
CERAMIC_MIN = .90*.85
CERAMIC_MAX = 1.10*1.15
GATE_CAP_MIN = .50
DELAY_CAP_MIN = .50
FAN_EXTERNAL = 100e-6
ORIN_EXTERNAL = 1000e-6
# Output disconnect: two BSC070N10NS5 in parallel since 2026-12-07 (Q_OVP_FWD, Q_OVP_FWD_2), 38 nC maximum gate
# charge each at 10 V (Infineon Rev. 2.3).
DISCONNECT_FETS = 2
QG = 38e-9


def cutoff_time(resistance, cap):
    """Overvoltage turn-off, an estimate: LM2903B response (1 us typical at 5 mV overdrive; no maximum is published:
    1.5 us allowed), TPS48111 INP-to-PD 1 us maximum (47 nF load), then the 4 A PD sink removes both MOSFETs' gate
    charge and discharges the slew capacitor through R_OVP_DAMP (time constant about 0.1 us, three of them allowed).
    Q_OVP_FWD_2's own gate resistor R_OVP_G2 with its input capacitance (about 11 ohm x 3.8 nF, 0.04 us) discharges
    in parallel with the slew capacitor, so it adds no time of its own."""
    return 1.5e-6+1e-6+3*(1.34+resistance('R_OVP_DAMP'))*cap('C_OVP_SLEW')*1.265+DISCONNECT_FETS*QG/4.


def pump_delay_max(cap):
    """TPS48111 charge pump (80-126 uA from VS, the raw rail) charging C_OVP_BST to its BST UVLO before the gate moves."""
    return cap('C_OVP_BST')*CERAMIC_MAX*8.1/80e-6


def ext_delay_min(resistance, cap):
    """12V EXT enable (TPS25982 EN/UVLO, rising 1.18 V min, SLVSEI3D 6.5) from the start of the +12V_SUP rise: the
    R_USBC_EN_T/B divider charging C_USBC_EN, taken as a step to the 12.28 V regulation top (a ramp only delays it
    more), resistors at the 1.75 % corner that raises the divided voltage, capacitor at DELAY_CAP_MIN."""
    rt, rb = resistance('R_USBC_EN_T')*.9825, resistance('R_USBC_EN_B')*1.0175
    final = 12.28*rb/(rt+rb)
    return -parallel(rt, rb)*cap('C_USBC_EN')*DELAY_CAP_MIN*log(1-1.18/final)


def soft_start(resistance, cap, raw, protected, logic, usb, fans, orin_dvdt, orin_onboard):
    """Capacitances are high-corner farads. Slopes are V/s. fans: one capacitance per fan feed on this board
    (none since the fans moved to the logic board)."""
    feedback = 1+resistance('R_BUCK_FB_T')/resistance('R_BUCK_FB_B')
    ss = cap('C_BUCK_SS')
    # LM5146 SS/TRK current, reference voltage and SS-to-FB offset.
    t_ss = (.777*ss*CERAMIC_MIN/12e-6, .8*ss/10e-6, .823*ss*CERAMIC_MAX/8.5e-6)
    buck_slope = feedback*12e-6/(ss*CERAMIC_MIN)

    # Output disconnect (TPS48111): once BST-SRC passes its 7.0-8.1 V UVLO, PU charges the gate through
    # R_OVP_SLEW into C_OVP_SLEW (to ground); the source follows the gate. The drive across R_OVP_SLEW is the
    # charge-pump voltage (11.0-13.0 V) less the gate-source voltage (BSC070N10NS5 threshold 2.2 V, plateau 4.8 V).
    # The two MOSFETs' gate-drain capacitance adds to C_OVP_SLEW while the source follows the gate (Crss tens of pF
    # at 50 V, a few hundred pF near 0 V, read roughly from the sheet): at most about 0.6 nF on 10 nF, a ramp up to
    # 6 % slower. The fastest corner, which sets the inrush and the SOA stress, takes none of it.
    gate = cap('C_OVP_SLEW'); r_slew = resistance('R_OVP_SLEW')
    switch_slope = ((12.-4.)/(r_slew*gate), (13.-2.2)/(r_slew*.9825*gate*GATE_CAP_MIN))
    slope_min = (11.-4.8)/(r_slew*1.0175*gate*CERAMIC_MAX)
    pump_delay = pump_delay_max(cap)
    # End of the output ramp at the slowest corner, with both MOSFETs' full gate charge drawn through R_OVP_SLEW at
    # the slowest drive as an upper bound on their share.
    gate_start_max = pump_delay+13.2/slope_min+DISCONNECT_FETS*QG*r_slew*1.0175/(11.-4.8)
    cutoff_estimate = cutoff_time(resistance, cap)

    def slew(dvdt, nominal_gain, charging_current_max):
        return nominal_gain/dvdt, charging_current_max/(dvdt*CERAMIC_MIN)

    stages = {
        'output switch': (switch_slope, protected),
        **{f'fan {k}': (slew(cap(f'C_FAN_DVDT_{k}'),2e-6,3.82e-6), c+FAN_EXTERNAL) for k,c in enumerate(fans,1)},
        'logic': (slew(cap('C_LOGIC_DVDT'),4.6e-6,6.33e-6), logic),
        '12V EXT': (slew(cap('C_USBC_DVDT'),4.6e-6,6.33e-6), usb),   # TPS25982, as the logic outlet
        **({'Orin': (slew(orin_dvdt,3.3e-6,5.7e-6), ORIN_EXTERNAL+orin_onboard)} if orin_dvdt else {}),   # Jetson eFuse on the logic board, if it still has one
    }
    stages = {name: dict(nominal_v_ms=slopes[0]/1000, max_v_ms=slopes[1]/1000,
                         cap_uf=c*1e6, inrush_a=c*slopes[1]) for name,(slopes,c) in stages.items()}

    def fan_delay(rt, rb, supply, charge_cap, enable):
        return -parallel(rt,rb)*charge_cap*log(1-enable/(supply*rb/(rt+rb)))
    rt, rb = resistance('R_FAN_EN_T'), resistance('R_FAN_EN_B')
    delay = fan_delay(rt, rb, 12, cap('C_FAN_EN'), 1.2)
    delay_min = fan_delay(rt*.9825, rb*.9825, 12.28, cap('C_FAN_EN')*DELAY_CAP_MIN, 1.18)
    return t_ss, raw*buck_slope, stages, gate_start_max, cutoff_estimate, (delay, delay_min)


# Q_OVP_FWD (BSC070N10NS5) safe operating area at 12 V drain-source. Paralleled MOSFETs do not share current in
# their linear region (the one with the lower threshold takes it), so one device is checked for the whole ramp, read from its sheet (Rev. 2.3, Diagram 3,
# TC = 25 C, single pulse) at 12 V: 58 A for 0.1 ms, 7.7 A for 1 ms, 2.4 A for 10 ms, 1.16 A DC (taken as 0.1 s).
# Readings off a log-log plot: about +-15 %. Above about 3 V the lines fall as 1/V^2, steeper than constant power
# (OptiMOS 5 is not rated for linear mode), so a ramp is checked at its highest drain-source voltage.
SOA_12V = ((1e-4, 58.), (1e-3, 7.7), (1e-2, 2.4), (1e-1, 1.16))


def soa_12v(seconds, case_c):
    """Allowed drain current at 12 V for a single pulse of this length, interpolated in log-log between the
    readings and derated linearly from TC = 25 C to the 150 C junction limit."""
    t = min(max(seconds, SOA_12V[0][0]), SOA_12V[-1][0])
    for (t0, i0), (t1, i1) in zip(SOA_12V, SOA_12V[1:]):
        if t <= t1:
            f = log(t/t0)/log(t1/t0); amps = i0*(i1/i0)**f; break
    return amps*(150.-case_c)/125.


def ramp_stress(cap_f, slope_v_s):
    """Disconnect MOSFET during the output ramp: the capacitor charging current at the start, with the full 12 V
    across it, and the length of the energy-equivalent rectangle (the triangle's peak for half the ramp)."""
    return cap_f*slope_v_s, .5*12./slope_v_s


def undervoltage(resistance):
    # LM4040A reference (0.75 % over -40 to 85 C, SNOS633N 5.8 note) and LM2903B offset and bias match the D84 thermostat.
    # The core's measured minimum and its 15 V Zener with ±5% define AUX_EN.
    def resistance_bounds(ref):
        return bounds(resistance(ref), .0175)
    trips = []
    for vref, rref, rgnd, rt, rb, rh, rp, ri, aux_r, aux_v, vol, offset, bias in product(
            bounds(2.5,.0075), resistance_bounds('R_STOP_REF'), resistance_bounds('R_STOP_GND'),
            resistance_bounds('R_VBAT_UV_T'), resistance_bounds('R_VBAT_UV_B'),
            resistance_bounds('R_VBAT_UV_H'), resistance_bounds('R_BUCK_EN_PD'),
            resistance_bounds('R_BUCK_EN'), (98e3,114e3), (8.,15.75), (0.,.55),
            (-.005,.005), (-50e-9,50e-9)):
        threshold = vref*rgnd/(rref+rgnd)+offset
        # The buck injects 9 µA minimum once enabled. Omitting that current
        # here overestimates the falling threshold and understates hysteresis.
        en = weighted_voltage((threshold, rh),(0.,rp),(aux_v,aux_r+ri))
        def trip(drive):
            return threshold+rt*(threshold/rb+(threshold-drive)/rh+bias)
        trips.append((trip(vol),trip(en)))
    rising, falling = zip(*trips)
    hys = [on-off for on,off in trips]
    rt, rb, rh, rp = [resistance(ref) for ref in
                      ('R_VBAT_UV_T','R_VBAT_UV_B','R_VBAT_UV_H','R_BUCK_EN_PD')]
    rref, rgnd = resistance('R_STOP_REF'), resistance('R_STOP_GND')
    threshold = 2.5*rgnd/(rref+rgnd)
    en = weighted_voltage((threshold, rh),(0.,rp),(12.,101e3))+10e-6*parallel(rh,parallel(rp,101e3))
    nom_on = threshold+rt*(threshold/rb+(threshold-.11)/rh)
    nom_off = threshold+rt*(threshold/rb+(threshold-en)/rh)
    # The UVLO feedback cannot hold the buck enabled after AUX_EN is removed.
    sensed_max = 80*rb*1.0175/(rt*.9825+rb*1.0175)
    off_max = sensed_max*rp*1.0175/(rh*.9825+rp*1.0175)+11e-6*rp*1.0175
    return dict(nominal=(nom_on,nom_off,nom_on-nom_off), rising=(min(rising),max(rising)),
                falling=(min(falling),max(falling)), hysteresis=(min(hys),max(hys)),
                en_open_max=off_max)
