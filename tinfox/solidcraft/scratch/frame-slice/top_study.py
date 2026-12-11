#!/usr/bin/env python3
"""Screen the top change and corner braces against the pocketed frame."""
from copy import deepcopy
import json
import math
import sys

import numpy as np

from check import inspect
from model import CAD, FRAME_REVISION, box, build, c, insert, sculpt_profiles as profile
from sculpt_loads import section, torsion, twist_inputs, wall_compliance

THICKNESS, REAR_Z, FRONT_Z = 3.175, 49.25, 61.4
BEND, INSIDE_R, K_FACTOR, BEND_START = math.radians(35), 5.25, .420, -52.35
DISTORTION, SHOP_MIN_OFFSET = 7.72, .383 * 25.4
CONSOLE_WIDTH = 38.1
E_STOP = (-20, 11.15)
POWER = (16, 8.1)
PACK_LOAD = (2 * 2.38 * .453592 + .15) * 9.81  # Packs and dock allowance
BOARD_LOAD = .5 * 9.81  # PDN2, booster and upper hardware allowance


def step_geometry(start=BEND_START, bend=BEND, inside_r=INSIDE_R, high_z=FRONT_Z):
    half = THICKNESS / 2
    radius = inside_r + half
    rise = high_z - REAR_Z
    delta_z = radius * (1 - math.cos(bend))
    delta_x = radius * math.sin(bend)
    flat = (rise - 2 * delta_z) / math.sin(bend)
    a = np.array([start, REAR_Z + half])
    b = a + [delta_x, delta_z]
    d = b + flat * np.array([math.cos(bend), math.sin(bend)])
    e = d + [delta_x, delta_z]
    allowance = (inside_r + K_FACTOR * THICKNESS) * bend
    # In the flat pattern the bend lines are at the middle of each allowance.
    return a, b, d, e, flat, allowance


def joggle():
    a, _, _, e, flat, allowance = step_geometry()
    hole_back = E_STOP[0] - E_STOP[1]
    # Virtual intersection of the upper flat midplane and the ramp midplane.
    front_apex = e[0] - (INSIDE_R + THICKNESS/2) * math.tan(BEND/2)
    earlier_start = a[0] + hole_back - front_apex - DISTORTION
    return {"rise_mm":FRONT_Z-REAR_Z, "bend_rotation_deg":math.degrees(BEND),
            "shop_min_offset_mm":SHOP_MIN_OFFSET, "straight_between_tangencies_mm":flat,
            "bend_allowance_each_mm":allowance, "flat_pattern_bend_line_spacing_mm":flat+allowance,
            "projected_span_mm":e[0]-a[0], "rear_tangent_x_mm":a[0], "front_tangent_x_mm":e[0],
            "front_apex_x_mm":front_apex,"estop_hole_edge_from_apex_mm":hole_back-front_apex,
            "shop_distortion_mm":DISTORTION,"earlier_start_to_clear_estop_x_mm":earlier_start}


def twist_degrees(chords, walls):
    k, moments = torsion.solve(chords,walls,n_sub=3)
    return math.degrees(torsion.T_CASE/k), moments


def twist_comparison(chords, walls):
    theta, moments = twist_degrees(chords,walls)
    # Angle contributions from twice the strain energy divided by torque.
    def rot(moment, spring):
        return math.degrees(moment**2/(spring*torsion.T_CASE))
    pieces = {}
    for end, values in walls.items():
        for label, k in zip(("floor joint","wall column","top joint"), values):
            name = f"{end} {label}"
            pieces[name] = rot(moments[name], k)
    for chord in chords:
        x0, x1 = chord.segs[0][0], chord.segs[-1][1]
        mr, mf = [-moments[f"R {chord.name} joint"], moments[f"F {chord.name} joint"]]
        def moment(x):
            return mr+(mf-mr)*(x-x0)/(x1-x0)
        integral = sum((r-l)*(moment(l)**2+moment(l)*moment(r)+moment(r)**2)/(3*ei)
                       for l,r,ei in chord.segs)
        pieces[f"{chord.name} span"] = math.degrees(integral/torsion.T_CASE)
        for x, k in chord.springs.items():
            name = f"{chord.name} spring at x {x:g}"
            pieces[name] = rot(moments[name],k)
    if abs(theta-sum(pieces.values())) > .001:
        raise ValueError("Strain energy does not sum to body twist")

    folded = deepcopy(chords)
    top = folded[1]
    loss = THICKNESS/6.35
    top.segs = [(x0,x1,ei*(loss if x0>=46 else 1)) for x0,x1,ei in top.segs]
    top.segs = [(x0,x1,torsion.EI(CONSOLE_WIDTH,THICKNESS) if 28<=x0<46 else ei)
                for x0,x1,ei in top.segs]
    # Lump the rolled transition at the model node closest to its centre.
    # Ignoring transverse flexibility of the inclined plate favours the fold.
    top.springs = {-48.4:torsion.k_strip(CONSOLE_WIDTH,THICKNESS,FRONT_Z-REAR_Z)}
    top.zf = FRONT_Z+THICKNESS/2
    ideal_return = deepcopy(folded)
    # Published flange size, treated as continuous on both edges, with no reliefs.
    web = CONSOLE_WIDTH
    flange = 12.69-THICKNESS
    gain = 1+2*THICKNESS*flange*(web/2-THICKNESS/2)**2/(THICKNESS*web**3/12)
    ideal_return[1].segs = [(x0,x1,ei*gain if x0>=46 else ei)
                            for x0,x1,ei in top.segs]
    rigid_lap = deepcopy(chords)
    del rigid_lap[1].springs[28.0]
    wall_joint_cap = deepcopy(walls)
    floor_k, column_k, _ = walls['F']
    wall_joint_cap['F'] = floor_k,column_k,1e12
    folded_twist, folded_moments = twist_degrees(folded,walls)
    span = top.segs[-1][1]-top.segs[0][0]
    shear = sum(folded_moments[f'{end} top joint'] for end in ('F','R'))/span
    # Bound the load at one of the two 4 mm locating dowels with no friction.
    pin_pressure = {end:(folded_moments[f'{end} top joint']/pitch+shear/2)/(4*THICKNESS)
                    for end,pitch in (('F',math.hypot(5.7,17)),('R',math.hypot(5.7,20)))}
    result = {"current_deg":theta, "contributions_deg":pieces,
              "rigid_middle_lap_deg":twist_degrees(rigid_lap,walls)[0],
              "single_fold_deg":folded_twist, "folded_no_friction_pin_bearing_MPa":pin_pressure,
              "fold_with_continuous_returns_deg":twist_degrees(ideal_return,walls)[0],
              "wall_cap_rigid_lap_best_deg":twist_degrees(folded,wall_joint_cap)[0]}

    # Opposite triangles at each lap. Only the compressed diagonal engages.
    # A diagonal at ±16 mm sees axial shortening along its X component.
    arm, projection, area = 16, 24, 12*12
    length = math.hypot(projection,projection)
    braces = {}
    for modulus in (1000,2000,3000,4000):
        brace_k = modulus*area/length*(projection/length)**2*arm**2
        all_laps = {end:(lower+brace_k,col,upper+brace_k) for end,(lower,col,upper) in walls.items()}
        fit_laps = all_laps.copy()
        lower, col, _ = fit_laps['F']
        fit_laps['F'] = lower,col,walls['F'][2]
        braces[str(modulus)] = {"per_lap_bypass_Nmm_rad":brace_k,
                               "all_corners_deg":twist_degrees(chords,all_laps)[0],
                               "excluding_front_top_deg":twist_degrees(chords,fit_laps)[0]}
    result['braces'] = braces
    rigid_ends = {end:(1e12,col,1e12) for end,(_,col,_) in walls.items()}
    result['all_end_laps_rigid_bound_deg'] = twist_degrees(chords,rigid_ends)[0]
    shape = section(FRAME_REVISION,"wall_front",0,172.5)
    t = profile.WALL_THICKNESS["wall_front"]
    front_compliance = wall_compliance(shape,FRONT_Z,t,pocketed=True)
    thicker_compliance = wall_compliance(shape,FRONT_Z,t,pocketed=True,rib=(2,17,33))
    gain = front_compliance/thicker_compliance
    result['thicker_front_waist'] = {"front_wall_stiffness_gain":gain,"nominal_added_g":2*34*66*.0027,
        "twist_deg":twist_degrees(chords,{**walls,'F':(walls['F'][0],walls['F'][1]*gain,walls['F'][2])})[0]}
    return result


def beam(local_length, ea, ei):
    L = local_length
    return np.array([[ea/L,0,0,-ea/L,0,0],
        [0,12*ei/L**3,6*ei/L**2,0,-12*ei/L**3,6*ei/L**2],
        [0,6*ei/L**2,4*ei/L,0,-6*ei/L**2,2*ei/L],
        [-ea/L,0,0,ea/L,0,0],
        [0,-12*ei/L**3,-6*ei/L**2,0,12*ei/L**3,-6*ei/L**2],
        [0,6*ei/L**2,2*ei/L,0,-6*ei/L**2,4*ei/L]])


def rail_vertical(folded):
    # Upright side-plane frame elements use the measured top datums. The coarse
    # bend is represented by its centreline chords and the console hole by net width.
    a,b,d,e,*_ = step_geometry()
    h = e[1] if folded else 69.3375
    loci = [(-167.45,50.8375),(-124,50.8375),(-60,50.8375)]
    loci += [tuple(p) for p in (a,b,d,e)] if folded else [(-49.99,50.8375),(-48.4,h),(-46.0,h)]
    loci += [(E_STOP[0]-E_STOP[1],h),(-20,h),(E_STOP[0]+E_STOP[1],h),
             (POWER[0]-POWER[1],h),(16,h),(POWER[0]+POWER[1],h),(28,h)]
    if not folded:
        loci += [(38,66.1625),(49.2,64.575)]
    loci += [(70,loci[-1][1]),(103,loci[-1][1]),(140,loci[-1][1]),(167.45,loci[-1][1])]
    # The lead fold reaches its high plane a fraction beyond the back of the cut.
    loci.sort(key=lambda point:point[0])
    matrices = np.zeros((len(loci)*3,)*2)
    elements = []
    for i,(point,q) in enumerate(zip(loci,loci[1:])):
        dx,dz = np.array(q)-point
        x = (point[0]+q[0])/2
        length = math.hypot(dx,dz)
        width = 100 if x<-60 else CONSOLE_WIDTH
        for center,radius in (E_STOP,POWER):
            if abs(x-center)<radius:
                width -= 2*math.sqrt(radius**2-(x-center)**2)
        thickness = 6.35 if not folded and x>=28 else THICKNESS
        young = 70300 if folded else 69000
        area, inertia = width*thickness, width*thickness**3/12
        co,si = dx/length,dz/length
        rotation = np.array([[co,si,0],[-si,co,0],[0,0,1]])
        transform = np.zeros((6,6))
        transform[:3,:3] = transform[3:,3:] = rotation
        k = beam(length,young*area,young*inertia)
        dofs = slice(3*i,3*i+6)
        matrices[dofs,dofs] += transform.T @ k @ transform
        elements.append((dofs,k,transform,area,inertia,thickness,x))

    def response(packs, board, thrust, fix_rotations):
        force = np.zeros(len(loci)*3)
        nodes = [p[0] for p in loci]
        for x,fz in ((-124,-packs),(-20,-board)):
            force[3*nodes.index(x)+1] = fz
        force[-3] = thrust
        fixed = {0,1,len(force)-2}
        if fix_rotations: fixed.update((2,len(force)-1))
        selected = [j for j in range(len(force)) if j not in fixed]
        move = np.zeros(len(force))
        move[selected] = np.linalg.solve(matrices[np.ix_(selected,selected)],force[selected])
        peaks = []
        for idx,k,t,area,iy,thickness,x in elements:
            reactions = k@t@move[idx]
            stress = max(abs(reactions[0]),abs(reactions[3]))/area + max(abs(reactions[2]),abs(reactions[5]))*(thickness/2)/iy
            peaks.append((stress,x))
        logic_sag = -min(0.0, *(move[3*j+1] for j,p in enumerate(loci) if 47<=p[0]<=159))
        return {'peak_sag_mm':float(-min(move[1::3])), 'logic_peak_sag_mm':float(logic_sag),
                'logic_sag_at_board_centre_mm':float(-move[3*nodes.index(103)+1]),
                'pack_sag_mm':float(-move[3*nodes.index(-124)+1]), 'peak_nominal_MPa':float(max(peaks)[0]),
                'peak_stress_x_mm':float(max(peaks)[1])}

    # The two 500 N feet act 76 mm ahead of their wall. The end pitching moment
    # enters the two chords as an axial couple. The 300 N lateral component
    # enters the transverse load and torsion checks rather than gravity sag.
    thrust = 2*500*76/(loci[-1][1]-torsion.Z_FLOOR)
    return {"axial_force_from_severe_pair_N":thrust,
            "gravity_fixed":response(PACK_LOAD,BOARD_LOAD,0,True),
            "gravity_pinned":response(PACK_LOAD,BOARD_LOAD,0,False),
            "gravity_and_foot_compression_fixed":response(PACK_LOAD,BOARD_LOAD,-thrust,True),
            "gravity_and_foot_tension_fixed":response(PACK_LOAD,BOARD_LOAD,thrust,True)}



def extrude_outline(name, edges, y0, width, colour):
    local = [(kind,[(x,-z) for x,z in points]) for kind,points in edges]
    return [c("sketch.create",name=name,plane="XZ",offset=y0),*profile.sketch(local),c("sketch.finish"),
            c("solid.extrude",sketch=name,distance=width,body_name=name,operation="new"),
            c("appearance.assign",bodies=[name],color=colour)]


def bent_strip(name, start, x_end, bend=BEND, inside_r=INSIDE_R, high_z=FRONT_Z):
    a,_,_,e,*_ = step_geometry(start,bend,inside_r,high_z)
    rm = inside_r+THICKNESS/2
    lower_c = a+[0,rm]
    upper_c = e-[0,rm]
    sides = []
    for offset in (-THICKNESS/2,THICKNESS/2):
        def first(angle):
            return tuple(lower_c+(rm-offset)*np.array([math.sin(angle),-math.cos(angle)]))
        def last(angle):
            return tuple(upper_c+(rm+offset)*np.array([-math.sin(angle),math.cos(angle)]))
        low = (start-8, first(0)[1])
        high = (x_end,last(0)[1])
        sides.append([profile.line(low,first(0)),profile.arc(first(0),first(bend/2),first(bend)),
                      profile.line(first(bend),last(bend)),profile.arc(last(bend),last(bend/2),last(0)),
                      profile.line(last(0),high)])
    lower, upper = sides
    loop = [*lower,profile.line(lower[-1][1][-1],upper[-1][1][-1]),*profile.reverse(upper),
            profile.line(upper[0][1][0],lower[0][1][0])]
    return extrude_outline(name,loop,-CONSOLE_WIDTH/2,CONSOLE_WIDTH,"#b87e45")


def hardware_fit():
    """Check local sheet shapes and brace envelopes against the current package."""
    start_early = joggle()["earlier_start_to_clear_estop_x_mm"]
    probes = bent_strip("Bent top envelope", BEND_START, 173.8)+bent_strip("Earlier bend envelope",start_early,0)
    probes += bent_strip("Current pair 70 degree bend",-54,-24,math.radians(70),2.62,67.75)
    for center,radius in (E_STOP,POWER):
        probes.append(c("solid.cylinder",name=f"Control opening {center}",base=[center,0,47],axis="Z",
                        diameter=2*radius,height=25,operation="cut",targets=["Bent top envelope"]))
    # The full web sits 3.175 mm below the lid bosses at x 34/70/105/140.
    probes += box("Control case gauge",-20,0,55.5,42,32,24.5,"#ba6252")
    for sign in (-1,1):
        y = sign*(CONSOLE_WIDTH-THICKNESS)/2
        probes += box(f"Upward return {sign:+}",100,y,70.55,108,THICKNESS,7.08,"#b87e45")
        probes += box(f"Downward return {sign:+}",100,y,55.6,108,THICKNESS,7.08,"#b87e45")
    # The existing logic envelope and screw tips have only 0.525 mm below the web.
    for x in (70,105,140):
        probes.append(c("solid.cylinder",base=[x,0,FRONT_Z-1.5],diameter=6.35,height=1.5,
                        axis="Z",body_name=f"Proud nut {x}"))
    probes += box("Front wall cap gauge",165.8,0,66.1625,16,38.1,3.175,"#6a91a2")
    probes += [c("sketch.create",name="Front waist stock",plane="YZ",offset=155.8),
               c("sketch.rectangle.rounded",p0=[-17,-33],p1=[17,33],radius=4),c("sketch.finish"),
               c("solid.extrude",sketch="Front waist stock",distance=2,body_name="Front waist stock",operation="new")]
    for x,z,direction,n in [(157.8,61.4,-1,"Front top"),(157.8,-47.325,1,"Front floor"),
                             (-158.3,49.25,-1,"Rear top"),(-158.3,-47.325,1,"Rear floor")]:
        step = -24 if x>0 else 24
        a,b,d = (x,z),(x+step,z),(x,z+direction*24)
        for side in (-1,1):
            probes += extrude_outline(f"{n} brace {side:+}", [profile.line(a,b),profile.line(b,d),profile.line(d,a)],
                                      side*16-6,12,"#617b86")
    design = build("TopReviewFitProbes", probes, CAD/"PocketedPackageAudit.sc")
    primary = ("Lid","Brow","TTrack","TTrack (2)","Logic","Dock","PDN2","Pdn2Carrier","Pdn2Booster","Pack","Pack (2)")
    pairs = [["Bent top envelope",n] for n in primary]
    pairs += [["Bent top envelope","Control case gauge"],["Earlier bend envelope","Dock"],
              ["Current pair 70 degree bend","Control case gauge"],["Current pair 70 degree bend","Dock"],
              ["Current pair 70 degree bend","Lid"],
              ["Front wall cap gauge","Lid"],["Front wall cap gauge","Brow"]]
    for sign in (-1,1):
        for direction in ("Upward","Downward"):
            tag = f"{direction} return {sign:+}"
            pairs += [[tag,n] for n in ("Lid","Logic","TTrack","TTrack (2)")]
        for n in ("Front top","Front floor","Rear top","Rear floor"):
            tag = f"{n} brace {sign:+}"
            pairs += [[tag,k] for k in ("Lid","TunnelFront","TunnelRear","Belly","Core","PDN2","Logic","Dock")]
    pairs += [[f"Proud nut {x}","Logic"] for x in (70,105,140)]
    pairs += [["Front waist stock",n] for n in ("Brow","TunnelFront","Logic","Belly","Core","BreakoutFront")]
    result = inspect(design,"inspect.clearance",{"pairs":pairs,"clearance":.7,"min_volume":.001})
    return {key:result[key] for key in ("pairs_checked","pairs_pruned","overlaps","near","unchecked")}


def report():
    chords,walls,*_ = twist_inputs()
    return {"joggle":joggle(),"twist":twist_comparison(chords,walls),
            "vertical":{"existing":rail_vertical(False),"folded":rail_vertical(True)}}


if __name__ == '__main__':
    if sys.argv[1:] == ["fit"]:
        print(json.dumps(hardware_fit(),indent=2))
    else:
        print(json.dumps(report(),indent=2))
