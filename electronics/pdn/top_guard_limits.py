"""Pack-terminal trip limits for the P62 weak-pack guard with P64 input protection."""
from itertools import product

THIN = .001 + 25e-6 * 65 + .0002 + .001
THICK = .01 + 100e-6 * 65 + .01 + .01
INPUT_CLAMP_LEAKAGE = 450e-9  # TI TVS2700 SLVSED6A 7.6, maximum at 27 V and 85 °C


def range_of(nominal, tolerance):
    return (nominal * (1 - tolerance), nominal * (1 + tolerance))


def threshold_windows(rin, pin_leak, gate_leak, *, middle_top=203333.333333,
                      middle_bottom=50000, sense_feed=70000, sense_load=13700,
                      adapter_resistor=1000, reference_tolerance=.0015):
    """Return (min, max) volts for each 5S guard and for the 10S stand-in.

    P59 life drift is included in the resistor bounds. Comparator bias can
    source 0–50 nA independently into each divider. Allow either sign of the
    LM358B's 50 nA bias on each pin, a superset of the maker's range.
    """
    lower, upper, standin = [], [], []
    reference = range_of(2.5, reference_tolerance)
    v_offset = (-.004, .004)
    cmp_bias = (0, 50e-9)
    amp_bias = (-50e-9, 50e-9)
    for rt, rb, ref in product(range_of(middle_top, THIN), range_of(middle_bottom, THIN), reference):
        rm = rt + rb
        lower_corners = [(ref + offset, bias) for offset, bias in product(v_offset, cmp_bias)]
        for r, il, ibp in product(range_of(rin, THICK), (0, pin_leak), amp_bias):
            load = il + ibp
            lower_mid = [(v * rm/rb - i * rt, i * rb/rm) for v, i in lower_corners]
            for ra, (mid, cmp_feed) in product(range_of(adapter_resistor, THICK), lower_mid):
                lower.append(mid + ra*(mid/rm - cmp_feed + load))
            for re, rl, offset, v_cmp, ibn, ic, ig in product(
                    range_of(sense_feed, THIN), range_of(sense_load, THIN),
                    v_offset, v_offset, amp_bias, cmp_bias, (0, gate_leak)):
                # Pack positive minus board midpoint at the upper trip.
                upper_drop = re*((ref + v_cmp)/rl - ic + ibn + ig) + offset - r*load
                for ra, vl, im in product(range_of(adapter_resistor, THICK), (12.5, 21), cmp_bias):
                    mid = (vl - ra*(load - im*rb/rm))/(1 + ra/rm)
                    upper.append(upper_drop + mid - vl)
                for rhi, rlo, (mid, cmp_feed) in product(range_of(49900, THIN),
                                                       range_of(61900, THIN), lower_mid):
                    # MID = k * VBAT - error, from KCL at the stand-in.
                    rth = 1/(1/rhi + 1/rlo + 1/rm)
                    k = rth/rhi
                    error = rth*(load - cmp_feed)
                    standin.append(max((mid + error)/k, (upper_drop - error)/(1-k)))
    return {name: (min(values), max(values)) for name, values in
            (('lower', lower), ('upper', upper), ('standin', standin))}
