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


def soft_start(resistance, cap, raw, protected, logic, usb, fans, orin_dvdt, orin_onboard):
    """Capacitances are high-corner farads. Slopes are V/s. fans: one capacitance per fan feed on this board
    (none since the fans moved to the logic board)."""
    feedback = 1+resistance('R_BUCK_FB_T')/resistance('R_BUCK_FB_B')
    ss = cap('C_BUCK_SS')
    # LM5146 SS/TRK current, reference voltage and SS-to-FB offset.
    t_ss = (.777*ss*CERAMIC_MIN/12e-6, .8*ss/10e-6, .823*ss*CERAMIC_MAX/8.5e-6)
    buck_slope = feedback*12e-6/(ss*CERAMIC_MIN)

    gate = cap('C_OVP_SLEW')
    switch_slope = (35e-6/gate, 60e-6/(gate*GATE_CAP_MIN))
    gate_top = 12.28+13.1
    # Maximum specified gate charge is 111 nC forward and 133 nC reverse.
    pass_fet_charge = (111+133)*1e-9
    gate_start_max = (gate_top*gate*CERAMIC_MAX+pass_fet_charge)/20e-6
    sink_available = .030-gate_top/(resistance('R_OVP_SLEW')*.9825)
    cutoff_estimate = 2e-6+pass_fet_charge/sink_available

    def slew(dvdt, nominal_gain, charging_current_max):
        return nominal_gain/dvdt, charging_current_max/(dvdt*CERAMIC_MIN)

    stages = {
        'output switch': (switch_slope, protected),
        **{f'fan {k}': (slew(cap(f'C_FAN_DVDT_{k}'),2e-6,3.82e-6), c+FAN_EXTERNAL) for k,c in enumerate(fans,1)},
        'logic': (slew(cap('C_LOGIC_DVDT'),4.6e-6,6.33e-6), logic),
        '12V EXT': (slew(cap('C_USBC_DVDT'),3.3e-6,5.7e-6), usb),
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


def undervoltage(resistance):
    # LM4040A reference and LM2903B offset and bias match the D84 thermostat.
    # The core's measured minimum and its 15 V Zener with ±5% define AUX_EN.
    def resistance_bounds(ref):
        return bounds(resistance(ref), .0175)
    trips = []
    for vref, rref, rgnd, rt, rb, rh, rp, ri, aux_r, aux_v, vol, offset, bias in product(
            bounds(2.5,.007), resistance_bounds('R_STOP_REF'), resistance_bounds('R_STOP_GND'),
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
