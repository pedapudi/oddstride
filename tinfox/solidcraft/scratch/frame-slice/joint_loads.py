#!/usr/bin/env python3
"""Static screens of the stop and cradle joints, using N, mm and MPa."""
from itertools import product
from math import cos, hypot, pi, radians, sin, sqrt
import json

from model import assembly, sculpt_profiles as profile

PROOF = 970
AL_YIELD = 241
AL_SHEAR = AL_YIELD / sqrt(3)
THREAD_AREA = 8.78
THREAD_PITCH_DIAMETER = 3.545
PEAK = 1_000 * assembly.MOTORS["roll"]["peak_Nm"]
STOP_RADIUS = 47.2
SLOPE = radians(10)
STOP_LAND_LENGTH = profile.STOP_FRONT_X-profile.STOP_BACK_X-profile.STOP_FRONT_ROUND
STOP_OFFSET = ((profile.STOP_BACK_X+profile.STOP_FRONT_X)/2-profile.STOP_MATE_X,
               68 - STOP_RADIUS * cos(SLOPE), STOP_RADIUS * sin(SLOPE))
STOP_PRELOAD, CRADLE_PRELOAD = 5_200, 9_000
PRELOAD_SCATTER, BOLT_LOAD_FRACTION = .05, .35
CRADLE_LOAD_FRACTION = (.20, .30)
EAR_PITCH_ARM, EAR_PRYING_ARM = 57.2, 6.8
SEVERE_NORMAL, SEVERE_HORIZONTAL = 500, 300
BEARING_LIMIT = .75*AL_YIELD
FINGER_TIP = 51.2
FACE_START = sqrt((STOP_RADIUS+profile.STOP_TIP)**2-profile.STOP_TIP**2)
FACE_AREA = (FINGER_TIP-FACE_START)*STOP_LAND_LENGTH
FACE_FIT_FRACTION = .75


def moment(r, f):
    x, y, z = r
    fx, fy, fz = f
    return y*fz-z*fy, z*fx-x*fz, x*fy-y*fx


def add(a, b):
    return tuple(x+y for x, y in zip(a, b))


def both_wings(left, right):
    fl, ml = left
    (fx, fy, fz), (mx, my, mz) = right
    # Reflect the other corner through the body centre plane. Force reflects
    # in Y, while a moment changes sign in X and Z.
    return add(fl, (fx, -fy, fz)), add(ml, (-mx, my, -mz))


def ear_reaction(force, torque, spacing, toe_y, toe_z):
    """Resultant in-plane force per locator and upper-bound axial joint load per screw."""
    fx, fy, fz = force
    mx, my, mz = torque
    return hypot(abs(fy) / 2 + abs(mx) / spacing, fz / 2), (
        max(0, fx) / 2 + abs(my) / (spacing + toe_z) + abs(mz) / (2 * toe_y))


def stop_load(torque):
    # Positive roll contacts the upper face; negative roll mirrors it in Z.
    direction = 1 if torque >= 0 else -1
    f = abs(torque) / STOP_RADIUS
    x, y, z = STOP_OFFSET
    load = (0, -f * sin(SLOPE), -direction * f * cos(SLOPE))
    return load, moment((x, y, direction * z), load)


def hard_stop(roll_deg, normal, side, motor_torque=0, fore_aft=0, bearing_depth=0, engaged=None, row_y=15):
    """Foot and motor load at one roll limit, using the E stand pose rotated about X."""
    q = 1 if roll_deg > 0 else -1
    a = radians(roll_deg)
    foot = (76, 139*cos(a) + 280*sin(a), 139*sin(a) - 280*cos(a))
    force = (fore_aft, side, normal)
    tend = q * moment(foot, force)[0] + motor_torque
    demand = max(0, tend) if engaged is None else tend if engaged else 0
    magnitude = demand / STOP_RADIUS
    contact = (0, -magnitude*sin(SLOPE), -q*magnitude*cos(SLOPE))
    stop_moment = moment((STOP_OFFSET[0], STOP_OFFSET[1], q*STOP_OFFSET[2]), contact)
    contact_arm = (STOP_OFFSET[0], STOP_OFFSET[1] - row_y, q * STOP_OFFSET[2])
    force_at_ear = add(force, tuple(-x for x in contact))
    torque_at_ear = add(moment(add(foot, (0, 68-row_y, 0)), force),
                        moment(contact_arm, tuple(-x for x in contact)))
    torque_at_ear = add(torque_at_ear, moment((bearing_depth,0,0), force_at_ear))
    return demand, contact, stop_moment, force_at_ear, torque_at_ear


def support_points(gx, gy, x_limit, low_y, high_y):
    """Extrema candidates for a linear load over a friction disk clipped by pitch and stop limits."""
    radius = SEVERE_HORIZONTAL
    points = []
    if (norm := hypot(gx,gy)) and abs(gx*radius/norm) <= x_limit:
        x,y = gx*radius/norm, gy*radius/norm
        if low_y <= y <= high_y:
            points.append((x,y))
    for x in (-x_limit, x_limit):
        y_limit = sqrt(radius**2-x*x)
        for y in (max(low_y,-y_limit), min(high_y,y_limit)):
            if low_y <= y <= high_y and abs(y)<=y_limit:
                points.append((x,y))
    for y in (low_y,high_y):
        edge = min(x_limit, sqrt(max(0,radius**2-y*y)))
        points.extend(((-edge,y),(edge,y)))
    return points


def worst_stop_pull(roll, drive, pitch_arm=EAR_PITCH_ARM, yaw_arm=EAR_PRYING_ARM, row_y=15):
    # At this inherited stance datum the foot is below the pitch axis by
    # 280 mm and has zero fore–aft stride. Roll retains that pitch moment
    # arm, so static pitch support limits |Fx| to 36 N m / 0.280 m.
    x_limit = 1_000*assembly.MOTORS['hip']['peak_Nm']/280
    q = 1 if roll>0 else -1
    a = radians(roll)
    rz = 139*sin(a)-280*cos(a)
    ry = 139*cos(a)+280*sin(a)
    boundary = (q*ry*SEVERE_NORMAL+drive)/(q*rz)
    boundary = max(-SEVERE_HORIZONTAL,min(SEVERE_HORIZONTAL,boundary))
    ranges = ((-SEVERE_HORIZONTAL,boundary),(boundary,SEVERE_HORIZONTAL))
    cases = []
    # The moment referred to the pocket bearing plane is linear in its depth.
    # Checking the two end planes bounds every bearing centroid in between.
    for depth,(lo,hi) in product((0,profile.EAR_DEPTH),ranges):
        if hi<=lo:
            continue
        engaged = q*(ry*SEVERE_NORMAL-rz*(lo+hi)/2)+drive > 0
        for sx,sy,sz in product((0,.5),(-1,1),(-1,1)):
            def linear(x,y):
                _,_,_,f,m = hard_stop(roll,SEVERE_NORMAL,y,drive,x,depth,engaged,row_y)
                return sx*f[0] + sy*m[1]/pitch_arm + sz*m[2]/(2*yaw_arm)
            offset = linear(0,0)
            for fx,fy in support_points(linear(1,0)-offset,linear(0,1)-offset,x_limit,lo,hi):
                _,_,_,f,m = hard_stop(roll,SEVERE_NORMAL,fy,drive,fx,depth,row_y=row_y)
                _,pull = ear_reaction(f,m,50,yaw_arm,pitch_arm-50)
                cases.append({"roll_deg":roll,"drive_Nm":drive/1000,"foot_N":[fx,fy,SEVERE_NORMAL],
                              "bearing_depth_mm":depth,"cradle_force_N":f,"cradle_moment_Nm":[x/1000 for x in m],
                              "pitch_lift_N":abs(m[1])/pitch_arm,
                              "yaw_lift_N":abs(m[2])/(2*yaw_arm),
                              "direct_lift_N":max(0,f[0])/2,"external_pull_N":pull})
    return max(cases,key=lambda case:case["external_pull_N"])


def free_ear_cases():
    # Reference leg-strength check models the actuator-limited roll and pitch
    # moments at the pitch axis. Transfer those loads to the cradle ear centre.
    pitch_to_ear = (-assembly.P["hx0"], 53, 0)
    foot_y = assembly.P["shin_y"] + assembly.P["hip_out_y"]
    for name, f, yaw in (
        ("Vertical, long-leg screen", (0, 0, 500), 0),
        ("Lateral, long-leg screen", (0, 300, 500), 100 * 300),
        ("Fore–aft, long-leg screen", (300, 0, 500), foot_y * 300),
    ):
        transferred = moment(pitch_to_ear, f)
        maximum = add(tuple(map(abs, transferred)), (PEAK, PEAK, yaw))
        yield name, f, maximum


def free_pull_bound():
    # Use the long-leg reference's stride and lateral offsets. Support of
    # the linear yaw and withdrawal terms over the friction disk permits
    # a diagonal side load without stacking two separate 300 N loads.
    x = -assembly.P["hx0"] + profile.EAR_DEPTH
    y = 53 + assembly.P["shin_y"] + assembly.P["hip_out_y"]
    pitch = (x*SEVERE_NORMAL + 1000*assembly.MOTORS['hip']['peak_Nm'])/EAR_PITCH_ARM
    yaw_and_direct = SEVERE_HORIZONTAL*hypot((x+100)/(2*EAR_PRYING_ARM), y/(2*EAR_PRYING_ARM)+.5)
    return pitch+yaw_and_direct


def bolt_screen(pull, preload, effective_thread):
    low, high = preload*(1-PRELOAD_SCATTER), preload*(1+PRELOAD_SCATTER)
    proof = PROOF*THREAD_AREA
    peak = high+BOLT_LOAD_FRACTION*pull
    thread = pi*THREAD_PITCH_DIAMETER/2*effective_thread*AL_SHEAR
    return {"external_pull_N": pull, "minimum_preload_N": low,
            "clamp_margin_without_stiffness_credit_N": low-pull, "peak_screw_N": peak,
            "screw_proof_N": proof, "wall_thread_shear_capacity_N": thread,
            "screw_proof_margin": proof/peak, "wall_thread_margin": thread/peak}


def cradle_bolt_screen(pull):
    low,high = (CRADLE_PRELOAD*(1+k*PRELOAD_SCATTER) for k in (-1,1))
    low_share,high_share = CRADLE_LOAD_FRACTION
    separation = low/(1-low_share)
    peak = high+high_share*pull
    proof = 13_800  # ISO 898-1, M5 coarse, class 12.9
    effective_thread = 14.5
    thread = pi*4.480/2*effective_thread*AL_SHEAR
    seat_area = 90  # projected CAD support at 14.57 mm minimum washer OD
    return {"external_pull_N":pull,"preload_N":CRADLE_PRELOAD,"minimum_preload_N":low,
            "bolt_load_fraction_range":[low_share,high_share],"separation_load_N":separation,
            "separation_margin":separation/pull,"peak_screw_N":peak,"screw_proof_N":proof,
            "screw_proof_margin":proof/peak,"wall_thread_shear_capacity_N":thread,
            "wall_thread_margin":thread/peak,"effective_thread_mm":effective_thread,
            "washer_seat_MPa":peak/seat_area,"washer_seat_margin":AL_YIELD/(peak/seat_area)}


def screen():
    free = list(free_ear_cases())
    hits = []
    for load, torque in (("motor alone, 72 N m", 2*PEAK), ("severe feet", 0),
                         ("severe feet and powered", PEAK)):
        normal = 0 if torque==2*PEAK else 500
        side = 0 if torque==2*PEAK else 300
        for roll, fy in product((-62,62),(-side,0,side)):
            hits.append((load, hard_stop(roll,normal,fy,torque)))
    cradle = [("motor torque with free roll", (0,0,0),(2*PEAK,0,0))]+free
    cradle.extend((name,f,m) for name,(_,_,_,f,m) in hits)
    ear_cases = []
    ey = profile.EAR_Y[1]-profile.EAR_Y[0]-2*(profile.EAR_RADIUS+.08)
    ez = profile.EAR_ISLAND_Z[1]-profile.EAR_ISLAND_Z[0]-2*(profile.EAR_RADIUS+.08)
    depth = profile.EAR_DEPTH-.33  # bottom allowance and edge break
    for name, f, m in cradle:
        shear, pull = ear_reaction(f,m,50,EAR_PRYING_ARM,EAR_PITCH_ARM-50)
        fy = abs(f[1])/2+abs(m[0])/50
        # One end face takes all perpendicular shear if the second key has clearance.
        ear_cases.append({"name": name, "screw_external_pull_N": pull, "in_plane_force_per_ear_N": shear,
                          "pocket_side_MPa": fy/(ez*depth), "pocket_end_MPa": abs(f[2])/(ey*depth)})
    stop_cases = [(name,f,m) for name,(_,f,m,_,_) in hits]
    powered = [(f,m) for name,f,m in stop_cases if name=="severe feet and powered"]
    stop_cases.extend(("two powered severe feet", *both_wings(left,right))
                      for left,right in product(powered,repeat=2))
    stop_joint = []
    stop_face_width = profile.STOP_KEY_Y[1]-profile.STOP_KEY_Y[0]-2*(profile.STOP_RADIUS+.08)
    stop_side_width = (profile.STOP_KEY_Z[1]-profile.STOP_KEY_Z[0])/2-profile.STOP_RADIUS-.08
    stop_depth = profile.STOP_DEPTH-.33
    for name, f, m in stop_cases:
        _, pull = ear_reaction(f,m,44,6,8)
        stop_joint.append({"name":name, "screw_external_pull_N":pull, "stop_force_N":hypot(*f),
                           "pocket_end_MPa":abs(f[2])/(stop_face_width*stop_depth),
                           "pocket_side_MPa":(abs(m[0])/20+abs(f[1]))/(stop_side_width*stop_depth)})
    one = max(hypot(*f) for _,(_,f,_,_,_) in hits)
    single_foot = max(hypot(*f) for name,(_,f,_,_,_) in hits if name=="severe feet")
    travel_load = 2*PEAK/STOP_RADIUS
    governing_ear = max((worst_stop_pull(r,d) for r,d in product((-62,62),(0,PEAK))),
                        key=lambda row:row["external_pull_N"])
    max_stop = max(row["screw_external_pull_N"] for row in stop_joint)
    ear_screw = cradle_bolt_screen(max(governing_ear["external_pull_N"],free_pull_bound()))
    # Bound the thread's outward wedging load at the thin land. Even if all
    # threads are loaded at the mouth, at most half of the radial reaction
    # points toward the recess. The intact rear threads are not credited.
    thread_lip = 15-profile.EAR_ISLAND_Y-profile.FIT_GAP-profile.EAR_TAP_DRILL/2
    lip_demand = ear_screw["peak_screw_N"]/(2*sqrt(3))
    lip_capacity = 2*thread_lip*profile.EAR_DEPTH*AL_SHEAR
    return {
        "bearing_screen_MPa": BEARING_LIMIT,
        "ear_peak": {key:max(row[key] for row in ear_cases) for key in
                     ("pocket_side_MPa","pocket_end_MPa","in_plane_force_per_ear_N")},
        "ear_screw": ear_screw,
        "governing_ear_case": governing_ear,
        "free_roll_external_pull_bound_N": free_pull_bound(),
        "ear_arms_mm": {"pitch_pair":EAR_PITCH_ARM,"yaw_toe":EAR_PRYING_ARM},
        "ear_thread_lip": {"width_mm":thread_lip,"radial_demand_N":lip_demand,
                           "shearout_capacity_N":lip_capacity,"margin":lip_capacity/lip_demand},
        "stop_pocket_peak": {key:max(row[key] for row in stop_joint) for key in
                             ("pocket_side_MPa","pocket_end_MPa","stop_force_N")},
        "stop_screw": bolt_screen(max_stop,STOP_PRELOAD,35-21.95-.8-.7),
        "stop_wall_tearout_N": 2*(22-profile.STOP_KEY_Z[1]-1.65)*stop_depth*AL_SHEAR,
        "stop_contact": {"radial_band_mm": [FACE_START,FINGER_TIP], "nominal_face_mm2": FACE_AREA,
                         "required_face_imprint_fraction": FACE_FIT_FRACTION,
                         "motor_only_MPa":travel_load/(FACE_AREA*FACE_FIT_FRACTION),
                         "severe_foot_MPa":single_foot/(FACE_AREA*FACE_FIT_FRACTION),
                         "severe_foot_powered_MPa":one/(FACE_AREA*FACE_FIT_FRACTION),
                         "kick_6_4_to_10_kN_MPa": [f/(FACE_AREA*FACE_FIT_FRACTION) for f in (6400,10000)]},
        "stop_root_nominal_MPa":one*((FACE_START+FINGER_TIP)/2-28)/
                                   (8.25*(28*radians(33))**2/6),
        "stop_wing_nominal_MPa":one*12.2/(STOP_LAND_LENGTH*(2*(68-9.3)*sin(SLOPE)-.8)**2/6),
        "ear_cases":ear_cases, "stop_cases":stop_joint}


if __name__ == "__main__":
    print(json.dumps(screen(),indent=2))
