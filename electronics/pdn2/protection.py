"""D84 trip calculations for the output-current and temperature comparators."""
from itertools import product
from math import log

# 0.1% initial, 25 ppm/K from 25 to 100 °C and up to 0.2% load-life change.
PRECISION_STOP_DIVIDER_TOL = .001 + 25e-6*75 + .002

def bounds(nominal, fractional):
    return tuple(nominal * (1 + sign * fractional) for sign in (-1, 1))


def parallel(a, b):
    return a * b / (a + b)


def weighted_voltage(*branches):
    return sum(v / r for v, r in branches) / sum(1 / r for _, r in branches)


def thresholds(resistance, *, stop_divider_tolerance=.0175):
    # Basic resistors are ±1% with 100 ppm/K drift from 25 to 100 °C.
    def rb(ref):
        return bounds(resistance(ref), .0175)

    # LM4040A initial tolerance plus temperature drift, and LM2903B offset
    # plus input bias through the low-impedance comparator divider.
    ref_range = bounds(2.5, .007)
    offset = (-.005, .005)
    vol = (0., .4)
    vcc = (4.15, 5.35)
    crosses = []
    for ref, rt, rb_, rh, rp, low, vo, rsh, gain, vos in product(
            ref_range, bounds(resistance('R_TOTAL_REF'),.002875), rb('R_TOTAL_GND'), rb('R_TOTAL_HYS'), rb('R_TOTAL_PU'),
            vol, offset, bounds(.001, .015), bounds(100, .009), (-20e-6, 20e-6)):
        up = weighted_voltage((ref, rt), (0, rb_), (ref, rh+rp)) + vo
        down = weighted_voltage((ref, rt), (0, rb_), (low, rh)) + vo
        crosses.append(tuple((v/gain-vos)/rsh for v in (up, down)))

    def ntc_temperature(vref, v_sensor, rbottom, rin, rh, out):
        current = v_sensor/rbottom + (v_sensor-out)/(rin+rh)
        rntc = (vref-v_sensor)/current
        # Murata gives ±1% R25 and B25/50. Allow ±2% around its typical
        # 3434 K B25/85 value to cover the B-constant approximation at the trips.
        return [
            1/(1/298.15+log(rntc/r25)/beta)-273.15
            for r25,beta in product(bounds(10_000,.01), bounds(3434,.02))
        ]

    temperatures = {key:[] for key in ('usb_hot','usb_cool','all_hot','all_cool')}
    hysteresis = {'usb':[], 'all':[]}
    for vref, rt, rb_, rh, rp, rbottom, stop_in, stop_hys, low, vo in product(
            ref_range, rb('R_SHED_REF'), rb('R_SHED_GND'), rb('R_SHED_HYS'), rb('R_SHED_PU'),
            rb('R_THERM_GND'), rb('R_STOP_IN'), rb('R_STOP_HYS'), vol, offset):
        hot = weighted_voltage((vref,rt), (0,rb_), (vref,rh+rp)) + vo
        cool = weighted_voltage((vref,rt), (0,rb_), (low,rh)) + vo
        t_hot = ntc_temperature(vref,hot,rbottom,stop_in,stop_hys,low)
        t_cool = ntc_temperature(vref,cool,rbottom,stop_in,stop_hys,low)
        temperatures['usb_hot'].extend(t_hot)
        temperatures['usb_cool'].extend(t_cool)
        hysteresis['usb'].extend(h-c for h,c in zip(t_hot,t_cool))
    for vref, rt, rb_, rbottom, rin, rh, rp, low, supply, vo in product(
            ref_range, bounds(resistance('R_STOP_REF'),stop_divider_tolerance),
            bounds(resistance('R_STOP_GND'),stop_divider_tolerance), rb('R_THERM_GND'),
            rb('R_STOP_IN'), rb('R_STOP_HYS'), rb('R_STOP_PU'), vol, vcc, offset):
        threshold = vref*rb_/(rt+rb_)+vo
        # The positive input sees the thermistor through R_STOP_IN. When
        # the output is high the pull-up is in series with the feedback.
        trip_t = []
        for key, drive, path in (('all_hot',low,rh), ('all_cool',supply,rh+rp)):
            vs = threshold + rin/path*(threshold-drive)
            values = ntc_temperature(vref,vs,rbottom,rin,path,drive)
            temperatures[key].extend(values)
            trip_t.append(values)
        hysteresis['all'].extend(h-c for h,c in zip(*trip_t))
    result = {
        'trip_a': (min(up for up,_ in crosses), max(up for up,_ in crosses)),
        'rearm_a': (min(down for _,down in crosses), max(down for _,down in crosses)),
        'min_hysteresis_a': min(up-down for up,down in crosses),
        'usb_hysteresis_c': min(hysteresis['usb'])-.34,
        'all_hysteresis_c': min(hysteresis['all'])-.34,
        **{key:(min(values)-.34,max(values)) for key,values in temperatures.items()},
    }
    return result


def brake_thresholds(resistance):
    """Battery-voltage bounds at which the comparator sinks USB-C enable."""
    def limits(ref, tolerance=.0175):
        return bounds(resistance(ref),tolerance)

    top=limits('R_BRAKE_T')
    bottom=bounds(parallel(resistance('R_BRAKE_B'),resistance('R_BRAKE_B_HI')),.002875)
    rising,falling,hysteresis=[],[],[]
    # Retain the original allowance for offset, bias and low output even
    # after fitting the LM2903B. It also covers supply below 5 V.
    for ref,rt,rb,at,ab,rh,out_high,out_low,offset,i_pos,i_neg in product(
            bounds(2.5,.007),top,bottom,
            limits('R_BRAKE_RT',.002875),limits('R_BRAKE_RB',.002875),
            limits('R_BRAKE_H'),(1.95,2.38),(0.,.7),(-.009,.009),
            (-.4e-6,.4e-6),(-.4e-6,.4e-6)):
        def battery(out):
            v_pos=weighted_voltage((ref,at),(0,ab),(out,rh))-i_pos*parallel(parallel(at,ab),rh)
            return (v_pos+offset+i_neg*parallel(rt,rb))*(1+rt/rb)
        up,down=battery(out_high),battery(out_low)
        rising.append(up)
        falling.append(down)
        hysteresis.append(up-down)
    return {'brake_rise_v':(min(rising),max(rising)), 'brake_fall_v':(min(falling),max(falling)),
            'brake_hysteresis_min_v':min(hysteresis)}
