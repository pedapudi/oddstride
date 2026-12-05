"""MPQ4242B hot package loss from the 12 V efficiency curves."""
import math

PROFILE = {'15V_3A': (15.,3.,.97), '20V_2A25': (20.,2.25,.96),
           '20V_2A26': (20.,2.26,.96), '16V_3A_PPS': (16.,3.,.96)}
PD_L = 4.7e-6
PD_FS = 420e3
PD_Q = 20.  # Bourns small-signal measurement at 100 kHz.
VREF = 12.
VIN = 11.6  # Conservative input after the eFuse and copper drop.
CU_TC = .00393
FET_TC = .006  # High-side engineering sensitivity per kelvin, not an MPS limit.

def boost(vin, vout, iout, eta):
    d = 1-vin/vout
    pp = vin*d/(PD_L*PD_FS)
    mean = vout*iout/(eta*vin)
    return d, mean**2+pp**2/12, pp**2/12


def heat_terms(vout, iout, eta, tc, tl, external_copper, core_credit):
    ref_d, ref_i2, _ = boost(VREF, vout, iout, eta)
    d, i2, ripple2 = boost(VIN, vout, iout, eta)
    ref_switch_r = .0163 + ref_d*.015 + (1-ref_d)*.0153
    hot_switch_r = .0163 + d*.015 + (1-d)*.0153
    dc = i2*.0084*(1+CU_TC*(tl-25))
    # Constant Q is a sensitivity estimate of AC winding and core loss.
    # The no-credit case keeps this unknown heat in the package.
    core = ripple2*max(0.,2*math.pi*PD_FS*PD_L/PD_Q-.0084) if core_credit else 0.
    sense = iout*iout*.010
    cold_total = vout*iout*(1/eta-1)
    temperature_extra = i2*hot_switch_r*(1+FET_TC*(tc-25))-ref_i2*ref_switch_r
    # Add the change in winding loss from the 9.3 mΩ coil used on the EVB.
    hot_total = cold_total + temperature_extra + dc - ref_i2*.0093
    pkg = hot_total - dc - sense - external_copper - core
    if pkg <= 0:
        raise ValueError('The calculated external losses exceed the converter loss')
    return dict(package_w=pkg, stage_w=hot_total, curve_w=cold_total,
                dc_coil_w=dc, ac_coil_w=core, shunt_w=sense, copper_w=external_copper,
                conduction_increment_w=temperature_extra,
                efficiency=vout*iout/(vout*iout+hot_total))


