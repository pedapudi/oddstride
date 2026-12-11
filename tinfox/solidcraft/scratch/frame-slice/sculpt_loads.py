#!/usr/bin/env python3
"""Screen the sculpted frame with the prior E-flat load case and joint springs."""
import json
import math
import sys
from functools import cache

import numpy as np
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve
from shapely.geometry import LineString, Point, Polygon, box
import trimesh

from check import inspect
from model import CAD, FRAME_REVISION, ROOT, baseline_parts
from sculpt_profiles import (EAR_DEPTH, EAR_ISLAND_Y, EAR_ISLAND_Z, EAR_Y, EAR_Z, LINER_RADIUS, LINER_X,
                             LOGIC_X, LOGIC_Z, STOP_DEPTH, STOP_KEY_Y, STOP_KEY_Z, WALL_THICKNESS)

sys.path[:0] = [str(ROOT / "scratch/chassis_e/cost"), str(ROOT / "scratch/chassis_e/lower")]
import floor_fe
import torsion
import core_access


def section(variant, part, axis, station):
    name = f"{variant}_{part}"
    path = CAD / f"{name}.stl"
    design = CAD / f"{name}.sc"
    if not path.exists() or path.stat().st_mtime < design.stat().st_mtime:
        inspect(design, "file.export", {"path": str(path), "chord": .10})
    mesh = trimesh.load_mesh(path)
    normal = np.eye(3)[axis]
    cut = mesh.section(plane_normal=normal, plane_origin=normal * station)
    rings = [Polygon(np.delete(path, axis, axis=1)).buffer(0) for path in cut.discrete]
    area = Polygon()
    for ring in rings:
        area = area.symmetric_difference(ring)
    return area


def halfwidth(profile, z):
    outline = profile.intersection(LineString([(-100, z), (100, z)]))
    y0, _, y1, _ = outline.bounds
    return (y1 - y0) / 2


@cache
def pocket_torsion_ratio(halfwidth, thickness, pocket, back_land, logic, h, rib=(0, 0)):
    """Prandtl stress-function correction for the wall's two machined faces."""
    y = np.arange(-halfwidth+h/2, halfwidth, h)
    rib_depth, rib_halfwidth = rib
    x = np.arange(h/2-rib_depth, thickness, h)
    yy, xx = np.meshgrid(y,x)

    def torsion_constant(mask):
        ids = np.full(mask.shape,-1,dtype=int)
        ids[mask] = np.arange(mask.sum())
        matrix = lil_matrix((int(mask.sum()),int(mask.sum())))
        for i,j in zip(*np.where(mask)):
            k=ids[i,j]
            matrix[k,k]=4
            for a,b in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)):
                if 0<=a<len(x) and 0<=b<len(y) and mask[a,b]:
                    matrix[k,ids[a,b]]=-1
        return 2*h*h*spsolve(matrix.tocsr(), np.full(int(mask.sum()),2*h*h)).sum()

    if pocket in {"ears", "throat"}:
        end_y = EAR_ISLAND_Y if pocket == "throat" else EAR_Y[1]
        cut = (abs(yy)>=EAR_Y[0]) & (abs(yy)<=end_y) & (xx>thickness-EAR_DEPTH)
    elif pocket == "stop":
        cut = (abs(yy)<=STOP_KEY_Y[1]) & (xx>thickness-STOP_DEPTH)
    else:
        cut = np.zeros_like(xx, dtype=bool)
    cut |= (abs(yy)>back_land) & (xx<thickness-(173.8-LINER_X))
    if logic:
        cut |= xx<thickness-(173.8-LOGIC_X)
    cut |= (xx<0) & (abs(yy)>rib_halfwidth)
    return torsion_constant(~cut)/torsion_constant(xx>=0)


def wall_compliance(profile, top, thickness=12.7, pocketed=False, h=.5, rib=None):
    # Gross section stiffness matches the hand model's treatment of the wall.
    # Sample in cell centres to avoid the two terminal faces.
    dz = (top + 47.3) / 800
    zs = -47.3 + (np.arange(800) + .5) * dz
    inverse = []
    for z in zs:
        width = halfwidth(profile,z)
        j = torsion.J_rect(2*width,thickness)
        if pocketed:
            pocket = "flat"
            if EAR_Z[0] <= abs(z) <= EAR_Z[1]:
                pocket = "throat" if EAR_ISLAND_Z[0] <= abs(z) <= EAR_ISLAND_Z[1] else "ears"
            elif STOP_KEY_Z[0] <= z <= STOP_KEY_Z[1]:
                pocket = "stop"
            land = 68-math.sqrt(max(0, LINER_RADIUS**2-z**2))
            rib_section = (0,0)
            if rib and abs(z)<rib[2]:
                depth, rib_halfwidth, halfheight = rib[:3]
                radius = rib[3] if len(rib)>3 else 0
                corner_z = max(0,abs(z)-halfheight+radius)
                effective_width = rib_halfwidth-radius+math.sqrt(radius**2-corner_z**2)
                rib_section = (depth,round(effective_width*4)/4)
            j *= pocket_torsion_ratio(round(width*4)/4,thickness,pocket,
                                     math.floor(4*min(land,width))/4,top>60 and z>=LOGIC_Z,h,
                                     rib_section)
        inverse.append(1/j)
    return dz*sum(inverse)


def section_width(profile, x):
    outline = profile.intersection(LineString([(x, -100), (x, 100)]))
    _, y0, _, y1 = outline.bounds
    return y1 - y0


def twist_inputs():
    baseline_parts()
    cases = ("Edge", FRAME_REVISION)
    floors = [section(case, "floor", 2, -48.9) for case in cases]
    floors_k = {str(h): [floor_fe.stiffness(shape, h=h, lap_x=161.1)[0] for shape in floors]
                for h in (2, 1)}
    old_k, new_k = floors_k["1"]
    chords, walls, _ = torsion.variant(list(torsion.VARIANTS)[1])
    baseline_k, _ = torsion.solve(chords, walls)
    bottom, top = chords
    bottom.segs = [(a, b, ei * new_k / old_k) for a, b, ei in bottom.segs]
    wall_ratios = {}
    for abbrev, name, z in (("F", "wall_front", 61.4), ("R", "wall_rear", 49.25)):
        t = WALL_THICKNESS[name]
        old = section("Edge",name,0,167.7)
        new = section(FRAME_REVISION,name,0,172.5)
        ratio = wall_compliance(old,z) / wall_compliance(new,z,t,pocketed=True)
        lower_lap, column, upper_lap = walls[abbrev]
        walls[abbrev] = (lower_lap, column * ratio, upper_lap)
        wall_ratios[name] = ratio

    # Use the measured gross profile over the longitudinal spans. At the
    # spine/tongue lap widen only the spine's share of the composite chord.
    deck = [section(case, "deck", 2, 50.5) for case in cases]
    spine = [section(case, "spine", 2, 64.5) for case in cases]
    sculpted = []
    for a, b, ei in top.segs:
        profiles = deck if b <= -56.35 else spine if a >= 28 else None
        if profiles is None:
            sculpted.append((a, b, ei))
            continue
        stations = np.linspace(a, b, math.ceil((b-a) / 3) + 1)
        for left, right in zip(stations, stations[1:]):
            old_w, new_w = (section_width(shape, (left+right)/2) for shape in profiles)
            part_ei = ei if a != 28 else torsion.EI(torsion.SPINE_W, torsion.SPINE_T)
            sculpted.append((left, right, ei + part_ei * ((new_w / old_w)**3 - 1)))
    top.segs = sculpted
    return chords, walls, baseline_k, floors_k, wall_ratios


def twist():
    chords, walls, baseline_k, floors_k, wall_ratios = twist_inputs()
    stiffness, moments = torsion.solve(chords, walls, n_sub=3)
    degrees = lambda k: math.degrees(torsion.T_CASE / k)
    return {"torque_Nm": 33.8, "old_twist_deg": degrees(baseline_k),
            "sculpt_twist_deg": degrees(stiffness),
            "floor_lateral_stiffness_N_per_mm_old_new": floors_k, "wall_stiffness_ratio": wall_ratios,
            "joint_moments_Nm": {name: moment/1000 for name, moment in moments.items()}}


def floor_service():
    """Check the prior service gauges that cross the middle of the floor sheet."""
    data = json.loads((ROOT / "scratch/chassis_e/lower/core_map.json").read_text())
    plate_z = -48.9
    plate = section(FRAME_REVISION, "floor", 2, plate_z)
    gauges = []
    for item in core_access.items(data):
        if not item.get("required", True):
            continue
        if item["shape"] == "cyl":
            z0, z1 = item["z"]
            footprint = Point(*item["centre"]).buffer(item["d"] / 2)
        else:
            x0, x1, y0, y1, z0, z1 = item["box"]
            footprint = box(x0, y0, x1, y1)
        if z0 <= plate_z <= z1:
            gauges.append((item["item"], footprint))

    # The 16 mm link plug slides 7 mm away from its face at x=-66, then down.
    _, _, y0, y1 = data["service"]["J_LINK_PWR"]["box"]
    gauges.append(("J_LINK_PWR", box(-89, y0, -73, y1)))
    return [{"item": item, "floor_gap_mm": round(plate.distance(footprint), 3),
             "overlap_mm2": round(plate.intersection(footprint).area, 3)}
            for item, footprint in gauges]


def thin_section_loads(twist_case):
    """Static screens using the existing loads, plus a 50 N local handling pull."""
    Fz, Fy = 500.0, 300.0
    ear_force = math.hypot(Fz/2, Fy/2)
    couple = 2 * Fz * 76 / 50
    wall_stats = {}
    for part, top in (("wall_front", 61.4), ("wall_rear", 49.25)):
        t = WALL_THICKNESS[part]
        sheet = section(FRAME_REVISION, part, 0, 172.5)
        levels = np.linspace(-47.3+.05, top-.05, 801)
        reaction = couple*50/(top+47.3)
        moment = reaction*(levels+47.3) - couple*np.maximum(levels+25,0) + couple*np.maximum(levels-25,0)
        widths = np.array([sheet.intersection(LineString([(-90,z),(90,z)])).length for z in levels])
        I = widths*t**3/12
        # Integrate beam curvature; remove the line between the two supported ends.
        dz = levels[1]-levels[0]
        displacement = np.cumsum(np.cumsum(moment/(69_000*I))*dz)*dz
        displacement -= np.linspace(displacement[0],displacement[-1],len(levels))
        bends = max(abs(moment)/I*t/2)
        side = Fy*76/(60*t*t/6)
        wall_stats[part] = {"vertical_case_bending_MPa": bends, "side_case_bending_MPa": side,
                            "conservative_sum_MPa": bends+side,
                            "vertical_case_deflection_mm": max(abs(displacement))}

    from thin_sections import VIEWS, openings, outline
    # Use the sum of bolt radii and the two-pin centre distance from the lap
    # drawings. Integrate the two shear planes through both rounded lips.
    keys = {"F floor joint": ("Floor","FrameDowel11",34,68),
            "R floor joint": ("Floor","FrameDowel-11",34,68),
            "F top joint": ("Spine","PostDowel1",17,34),
            "R top joint": ("Deck blank","FrameDowel1",20,40)}
    pins = {}
    for joint,(label,pin,pitch,bolt_radii) in keys.items():
        view = next(v for v in VIEWS if v.title == label)
        depth = np.linspace(view.levels[0]-view.t/2+.02, view.levels[0]+view.t/2-.02, 23)
        widths = []
        for z in depth:
            plate = outline(FRAME_REVISION,view,z)
            ring = openings(FRAME_REVISION,view,z,plate)[pin][0]
            widths.append(plate.exterior.distance(ring))
        shear_planes = 2*np.trapezoid(widths,depth)
        moment = 1000*twist_case["joint_moments_Nm"][joint]
        clamp_lever = 3750*bolt_radii
        force = max(moment-.2*clamp_lever,0)/pitch
        pins[joint] = {"pin_force_without_friction_N": moment/pitch,
                       "pin_force_with_dry_clamp_N": force,
                       "minimum_face_ligament_mm": min(widths),
                       "sheet_shear_out_without_friction_MPa": moment/(pitch*shear_planes),
                       "sheet_shear_out_with_dry_clamp_MPa": force/shear_planes,
                       "friction_needed_to_hold_139MPa": max(moment-139*shear_planes*pitch,0)/clamp_lever}

    draw = 33_800 / (64.575+48.9125)
    return {"per_ear_direct_in_plane_N": ear_force,
            "wall_section": wall_stats, "lap_dowels": pins, "twist_chord_force_bound_N": draw,
            "handling_force_N": 50, "tab_normal_snag_MPa": 50*16.3/(10*3.175**2/6),
            "pdn2_ear_normal_snag_MPa": 50*24/(17.8*3.175**2/6),
            "brow_thread_shear_4mm_engagement_MPa": 200/(math.pi*3.545*4/2),
            "brow_50N_snag_edge_shear_MPa": (200*50*.168/3.75)/(2*2.4*4)}


def deck_lap_planes():
    """Check solid limits on the mating lap when the Boolean sees coplanar faces."""
    from thin_sections import mesh_for

    spine = mesh_for(FRAME_REVISION, "spine")
    tongue = mesh_for(FRAME_REVISION, "deck").slice_plane([0,0,0], [1,0,0])
    spine_top, tongue_bottom = spine.bounds[1,2], tongue.bounds[0,2]
    return {"spine_top_z_mm": round(spine_top, 4), "tongue_bottom_z_mm": round(tongue_bottom, 4),
            "nominal_vertical_gap_mm": round(tongue_bottom-spine_top, 4)}


def cradle_compression_lands(joints, revision=FRAME_REVISION, housing_stems=None,
                             wall_suffix='', screw_row_y=15):
    """Bound the lever available from each projected compression patch."""
    pressure = joints['bearing_screen_MPa']
    toe_force = 1.10*joints['governing_ear_case']['yaw_lift_N']
    required_area = toe_force/pressure
    cases = {}
    for motor in ('RS02','RS06'):
        stem = housing_stems[motor] if housing_stems else f'Pocket{motor}Housing'
        path = CAD/f'{stem}_contact.stl'
        inspect(CAD/f'{stem}.sc','file.export',{'path':str(path),'chord':.035})
        mesh = trimesh.load_mesh(path)

        def housing(x):
            patch = Polygon()
            for ring in mesh.section([1,0,0],[x-250.25,0,0]).discrete:
                patch = patch.symmetric_difference(Polygon(ring[:,1:]+[68,0]).buffer(0))
            return patch

        shoulder, key_floor = housing(173.85), housing(168.35)
        for wall in ('wall_front','wall_rear'):
            contact = section(revision,wall+wall_suffix,0,173.77).intersection(shoulder).union(
                section(revision,wall+wall_suffix,0,168.25).intersection(key_floor))
            ears = {}
            for label,(z_low,z_high) in (('lower',(-42,0)),('upper',(0,42))):
                ear = contact.intersection(box(0,z_low,45,z_high))
                limits = {}
                for outboard in (False,True):
                    lo,hi = 0,30
                    # Solve for the outermost area that can carry the load
                    # at the projected pressure screen. Its centroid bounds
                    # the lever; elastic contact need not fill this patch.
                    for _ in range(30):
                        cut = (lo+hi)/2
                        patch = ear.intersection(box(cut,z_low,45,z_high) if outboard else
                                                 box(0,z_low,cut,z_high))
                        if (patch.area>required_area)==outboard:
                            lo=cut
                        else:
                            hi=cut
                    limits['outboard' if outboard else 'inboard'] = {
                        'best_centroid_arm_mm':abs(patch.centroid.x-screw_row_y),
                        'supporting_area_mm2':patch.area}
                ears[label]=limits
            cases[f'{motor} {wall}']=ears
    return {'toe_compression_N':toe_force,'projected_pressure_limit_MPa':pressure,'cases':cases}


if __name__ == "__main__":
    from joint_loads import screen

    structure = twist()
    joints = screen()
    print(json.dumps({"structure": structure, "joints": joints, "floor_service": floor_service(),
                      "thin_sections": thin_section_loads(structure), "cradle_compression_lands":cradle_compression_lands(joints),
                      "deck_spine_lap": deck_lap_planes()}, indent=2))
