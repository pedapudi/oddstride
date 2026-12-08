"""Trip calculation for the hardware temperature cutoff (stage 2).

Since 2026-12-07 the board has one hardware temperature channel: the buck thermistor RT_BUCK against a
divider from the 2.5 V reference turns the buck and the output disconnect off. The first thermal stage is the
TMP1075 ALERT output, which switches 12V EXT off at its programmed limit (80 C at power-up); its threshold is a
register value with the sensor's own 1 C accuracy, not a resistor network, so it is checked in verify.py.
The battery-voltage brake shed and the comparator thermal shed left the board on 2026-12-07 (CHANGES.md)."""
from itertools import product
from math import log

# Basic thick-film resistors: 1 % initial and 100 ppm/K from 25 to 100 C.
BASIC_TOL = .0175


def bounds(nominal, fractional):
    return tuple(nominal * (1 + sign * fractional) for sign in (-1, 1))


def parallel(a, b):
    return a * b / (a + b)


def weighted_voltage(*branches):
    return sum(v / r for v, r in branches) / sum(1 / r for _, r in branches)


def ntc_temperature(vref, v_sensor, rbottom, rin, rh, out):
    """Thermistor temperatures (C) that give v_sensor on the divider, for the NTC's tolerance corners.
    The comparator input also draws through R_STOP_IN and the hysteresis resistor to the output level."""
    current = v_sensor/rbottom + (v_sensor-out)/(rin+rh)
    rntc = (vref-v_sensor)/current
    # Murata gives +-1 % R25 and B25/50. Allow +-2 % around its typical 3434 K B25/85 value to cover the
    # B-constant approximation at the trip.
    return [1/(1/298.15+log(rntc/r25)/beta)-273.15
            for r25,beta in product(bounds(10_000,.01), bounds(3434,.02))]


def thresholds(resistance, *, stop_divider_tolerance=BASIC_TOL):
    """Stop (hot) and release (cool) temperature ranges of the hardware cutoff, and its minimum hysteresis."""
    def rb(ref):
        return bounds(resistance(ref), BASIC_TOL)
    # The divider and the thermistor both hang from the LM4040A, so its tolerance mostly cancels; it is kept.
    ref_range = bounds(2.5, .007)
    offset = (-.005, .005)          # LM2903B input offset, with bias through the low-impedance divider
    vol = (0., .4)
    vcc = (4.15, 5.35)
    temperatures = {'all_hot':[], 'all_cool':[]}
    hysteresis = []
    for vref, rt, rb_, rbottom, rin, rh, rp, low, supply, vo in product(
            ref_range, bounds(resistance('R_STOP_REF'),stop_divider_tolerance),
            bounds(resistance('R_STOP_GND'),stop_divider_tolerance), rb('R_THERM_GND'),
            rb('R_STOP_IN'), rb('R_STOP_HYS'), rb('R_STOP_PU'), vol, vcc, offset):
        threshold = vref*rb_/(rt+rb_)+vo
        # The positive input sees the thermistor through R_STOP_IN. When the output is high the pull-up is
        # in series with the feedback.
        trip_t = []
        for key, drive, path in (('all_hot',low,rh), ('all_cool',supply,rh+rp)):
            vs = threshold + rin/path*(threshold-drive)
            values = ntc_temperature(vref,vs,rbottom,rin,path,drive)
            temperatures[key].extend(values)
            trip_t.append(values)
        hysteresis.extend(h-c for h,c in zip(*trip_t))
    # .34 K: the comparator and divider self-heating allowance carried from the D84 calculation.
    return {'all_hysteresis_c': min(hysteresis)-.34,
            **{key:(min(values)-.34,max(values)) for key,values in temperatures.items()}}
