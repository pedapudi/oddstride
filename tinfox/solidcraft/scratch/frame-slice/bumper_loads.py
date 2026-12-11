#!/usr/bin/env python3
"""Loading-work screen for one stationary roll bumper. SI except named mm/MPa fields."""
import json
from math import atan2, degrees, log, pi, radians, sqrt

from check import inspect, verify_bumper_backstop
from joint_loads import screen as joint_screen
from model import CAD, assembly, sculpt_profiles as shape

ROTOR_J = .012  # RS06 output-reflected, manufacturer's range sheet
BUS_MAX, TEST_VOLTAGE = 42, 48
PEAK_TORQUE = assembly.MOTORS["roll"]["peak_Nm"]
LATENCY_S, NET_BRAKE_NM = .020, 24  # commissioning assumptions
ZONE_DEG, SOFT_DEG, METAL_DEG = 45, 60, 62
RADIUS_M = sum(shape.PAD_RADIAL)/2_000
AREA_MM2 = (shape.PAD_AXIAL[1]-shape.PAD_AXIAL[0])*(
    shape.PAD_RADIAL[1]-shape.PAD_RADIAL[0]-2*shape.PAD_CORNER
)
TRAVEL_MM = shape.PAD_PROUD
CONTACT_DEG = METAL_DEG-degrees(atan2(TRAVEL_MM,shape.PAD_RADIAL[0]+shape.PAD_CORNER))

# Slow test anchors. For the harder printed grades, E/3 is a tensile-to-
# compression sensitivity proxy, not a measurement on the bumper.
INCOMPRESSIBLE_25 = .75**-2-.75
MATERIALS = (
    ("Print PolyFlex 95A, solid", 6.2/INCOMPRESSIBLE_25, .20, "León-Calero et al., Fig. A4"),
    ("Print PolyFlex 95A, 80% grid", 3.7/INCOMPRESSIBLE_25, .20, "León-Calero et al., Fig. A3"),
    ("Print Flex Medium 98A, solid proxy", 147.2/3, .15, "Spinfortec 2022, Table 3 tensile modulus"),
    ("Print Ultrafuse 64D, solid proxy", 205/3, .10, "Forward AM TPU 64D TDS v2, XY tensile modulus"),
    ("Cast polyether 80A", (820*.006894757)/INCOMPRESSIBLE_25, .20, "Precision Urethane PP1801 ASTM D575"),
    ("Cast polyether 90A", (939*.006894757)/INCOMPRESSIBLE_25, .15, "Precision Urethane PP1901 ASTM D575"),
    ("Cast GC1095 95A", (700*.006894757)/(.87**-2-.87), .10, "Gallagher at 13% and shape factor 0.5"),
    ("Cast polyether 60D", (2718*.006894757)/INCOMPRESSIBLE_25, .05, "Precision Urethane PP1602 ASTM D575"),
)


def limb_inertia():
    data=inspect(CAD/"FrontRightLeg.sc","assembly.mass_properties",{"every_placement":True})
    moving={"FR_carrier:1","FR_thigh:1","FR_crank:1","FR_rod:1","FR_shin:1"}
    parts={}
    for occ in data["occurrences"]:
        if occ["name"] in moving:
            mass=occ["mass"]
            y,z=mass["center_of_mass_mm"][1:]
            parts[occ["name"]]=1e-6*(mass["inertia_world_kg_mm2"][0][0]+mass["mass_kg"]*((y+68)**2+z*z))
    if parts.keys()!=moving:
        raise ValueError("Missing moving limb groups from inertia screen")
    return parts


def kinetic(inertia, speed):
    return .5*inertia*speed**2


def brake_speed(inertia, available_deg):
    # J*w²/(2*tau) + latency*w = angular travel. The rationalized positive
    # root returns zero directly when the available travel is zero.
    room=radians(available_deg)
    return 2*room/(LATENCY_S+sqrt(LATENCY_S**2+2*inertia*room/NET_BRAKE_NM))


def fault_stroke_speed(inertia,no_load):
    # Rated 48 V torque-speed curve gives peak through roughly 280 rpm.
    # Translate that knee by the nominal unloaded drop from 48 to 42 V.
    knee=(280-480*(1-BUS_MAX/TEST_VOLTAGE))*2*pi/60
    room=radians(METAL_DEG+CONTACT_DEG)
    at_knee=inertia*knee*knee/(2*PEAK_TORQUE)
    if room<=at_knee:
        return sqrt(2*PEAK_TORQUE*room/inertia)
    lo,hi=knee,no_load
    for _ in range(65):
        speed=(lo+hi)/2
        distance=at_knee+inertia*(no_load-knee)/PEAK_TORQUE*(
            no_load*log((no_load-knee)/(no_load-speed))-(speed-knee))
        if distance<room:
            lo=speed
        else:
            hi=speed
    return lo


def force(g_mpa,strain):
    return AREA_MM2*g_mpa*((1-strain)**-2-(1-strain))


def work(g_mpa,strain):
    # Integral of nominal neo-Hookean compressive stress d(strain).
    return AREA_MM2*shape.PAD_THICKNESS*g_mpa/1000*(
        1/(1-strain)-1-strain+strain*strain/2)


def landing(g_mpa,energy,metal_stiffness):
    limit=TRAVEL_MM/shape.PAD_THICKNESS
    residual=energy-work(g_mpa,limit)
    if residual>0:
        return {"pad_force_at_metal_N":force(g_mpa,limit),"residual_J":residual,
                "illustrative_metal_force_N":sqrt(2*metal_stiffness*residual)}
    lo,hi=0,limit
    for _ in range(50):
        strain=(lo+hi)/2
        if work(g_mpa,strain)<energy:
            lo=strain
        else:
            hi=strain
    return {"strain":hi,"pad_peak_N":force(g_mpa,hi)}


def main():
    groups=limb_inertia()
    limb=sum(groups.values())
    inertia=limb+ROTOR_J
    nominal=480*(BUS_MAX/TEST_VOLTAGE)*2*pi/60
    fault=1.10*nominal
    speeds={"prior_13":13,"prior_24":24,"entry_braking_to_soft":brake_speed(inertia,SOFT_DEG-ZONE_DEG),
            "powered_from_other_end":fault_stroke_speed(inertia,fault),"42_V_high_no_load":fault,
            "48_V_high_no_load":480*1.10*2*pi/60}
    energy={case:{"rad_s":speed,"limb_J":kinetic(limb,speed),"with_rotor_J":kinetic(inertia,speed)}
            for case,speed in speeds.items()}

    stop=joint_screen()
    land=verify_bumper_backstop()
    area_ratio=min(land['bumper']['volumes_mm3'])/max(land['before']['volumes_mm3'])
    baseline_area=stop["stop_contact"]["nominal_face_mm2"]*stop["stop_contact"]["required_face_imprint_fraction"]
    metal_area=baseline_area*area_ratio
    pressure_limit=stop["bearing_screen_MPa"]*metal_area
    static_force=stop["stop_contact"]["severe_foot_powered_MPa"]*baseline_area
    finger_limit=420*static_force/(1.15*stop["stop_root_nominal_MPa"])
    wing_limit=462*static_force/(1.15*stop["stop_wing_nominal_MPa"])
    f_limit=min(pressure_limit,finger_limit,wing_limit)
    metal_stiffness=(1/100_000+1/5_000)**-1/RADIUS_M**2
    results={}
    for name,g,eps,source in MATERIALS:
        top=TRAVEL_MM/shape.PAD_THICKNESS
        results[name]={"source":source,"stress_at_20pct_MPa":force(g,top)/AREA_MM2,
                       "force_at_metal_N":force(g,top),"work_to_metal_J":work(g,top),
                       "screen_repeated_strain":eps,"repeated_work_J":work(g,eps),
                       "repeated_force_N":force(g,eps),
                       "with_rotor_touch_limit_rad_s":sqrt(2*work(g,min(eps,top))/inertia),
                       "force_at_20pct_if_1_5x_stiffer_N":1.5*force(g,top),
                       "touch_at_0_5_rad_s":landing(g,kinetic(inertia,.5),metal_stiffness),
                       "impacts":{case:landing(g,energy[case]["with_rotor_J"],metal_stiffness)
                                  for case in ("prior_13","prior_24","42_V_high_no_load")}}
    bound=energy["42_V_high_no_load"]["with_rotor_J"]/f_limit*1000
    print(json.dumps({"model_inertia_kgm2":groups,"limb_inertia_kgm2":limb,"rotor_inertia_kgm2":ROTOR_J,
                      "energy":energy,"pad_working_area_mm2":AREA_MM2,"pad_first_contact_est_deg":CONTACT_DEG,
                      "firmware":{"entry_deg":ZONE_DEG,"soft_deg":SOFT_DEG,"latency_s":LATENCY_S,
                                  "net_brake_Nm":NET_BRAKE_NM,
                                  "entry_to_pad_rad_s":brake_speed(inertia,CONTACT_DEG-ZONE_DEG)},
                      "metal":{"retained_contact_fraction":area_ratio,"hard_land_probe":land,
                               "pressure_limited_N":pressure_limit,"finger_limited_N":finger_limit,
                               "wing_limited_N":wing_limit,"static_bearing_MPa":static_force/metal_area,
                               "absolute_local_work_bound_J":f_limit*TRAVEL_MM/1000,
                               "identical_pads_in_series_ideal_work_bound_J":2*f_limit*TRAVEL_MM/1000,
                               "minimum_constant_force_fault_travel_mm":bound,
                               "minimum_linear_force_fault_travel_mm":2*bound,
                               "estimated_series_stiffness_N_m":metal_stiffness},
                      "materials":results},indent=2))


if __name__=="__main__":
    main()
