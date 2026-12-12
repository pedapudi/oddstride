#!/usr/bin/env python3
"""Flat-keyed hip cradles and stop: the wall pockets take the parts' own outlines.

Owner, 2026-12-11: "make the pocket the same shape as the cross-piece and the
ears and remove the blocks on the pieces themselves ... the cross-piece and the
ears then don't need a block machining on that face."

Ears: each ear's mating face must stay on the wall face, because the bearing
ring seats there and the hip position follows it. So the ear keeps a pad, but
the pad is the ear's own D outline (straight inner and lower sides, R9.2 end
round the screw) cut off by one straight shoulder where the ear meets the ring
body. The C-shaped key, its tapped island and its 2.4 mm cutter corners go.

Stop: its back face is the plain 12 mm rib (the wings are relieved behind
st_x0). The full rib (z +/-30) cannot drop into a pocket of its own outline:
its ends sit 1.4 mm from the ears, so the stop slot and the ear pockets would
leave 1.3 mm webs, and those webs are what the ears push against. The key is
therefore the rib's own section over |z| <= 13, a slot with R6 ends: its sides
are the rib's sides, so only the two end steps are machined.

Flat back (owner, 2026-12-11, ears "like the letter C"): the housing's whole
back is one plane in a clearance pocket, and each ear's bore wraps a Ø12 boss
left standing round its M6 in the wall. flat_back_cuts and boss_bearing screen
it; the ear-pad functions stay for the record (sculpt_profiles.FLAT_BACK).

The geometry lives in sculpt_profiles (FLAT_KEYS, FLAT_BACK). This module screens the
twist and the pocket bearing and checks the built wall against the model.
"""
from functools import cache
from itertools import product
from math import degrees, hypot, pi, sqrt
import json
import sys

import numpy as np
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve

import cradle_m6
import one_piece
import sculpt_loads as structure
import sculpt_profiles as p
import joint_loads as loads

torsion = structure.torsion

EAR_IN, EAR_LOW, EAR_BODY = p.EAR_PAD_IN, p.EAR_PAD_LOW, p.EAR_PAD_BODY
EAR_CENTRE, EAR_END_R = (p.M6_ROW, 25.0), p.M6_EAR_R
STOP_HALF, STOP_END = p.STOP_KEY_HALF, p.STOP_KEY_END
GAP = p.FIT_GAP


def ear_span(z, gap=GAP):
    """Y extent of the ear pocket (pad outline plus fit gap) at height |z|, or None."""
    z = abs(z)
    cy, cz = EAR_CENTRE
    r = EAR_END_R + gap
    if z < EAR_LOW - gap or z > cz + r:
        return None
    lo, hi = EAR_IN - gap, EAR_BODY + gap
    if z > cz:
        w = sqrt(max(0, r*r - (z-cz)**2))
        lo, hi = max(lo, cy-w), min(hi, cy+w)
    return (lo, hi) if hi > lo else None


def stop_half(z, gap=GAP, end=None):
    z = abs(z)
    r = STOP_HALF + gap
    centre = (end or STOP_END) - STOP_HALF
    if z <= centre:
        return r
    if z >= centre + r:
        return None
    return sqrt(r*r - (z-centre)**2)


@cache
def ratio(halfwidth, thickness, back_land, logic, h, rib, cuts):
    """Prandtl torsion constant of the pocketed strip over the solid strip.

    cuts: tuple of (y_lo, y_hi, depth) bands cut from the outer face, mirrored in y.
    Same finite-difference model as sculpt_loads.pocket_torsion_ratio.
    """
    y = np.arange(-halfwidth+h/2, halfwidth, h)
    rib_depth, rib_halfwidth = rib
    x = np.arange(h/2-rib_depth, thickness, h)
    yy, xx = np.meshgrid(y, x)

    def constant(mask):
        ids = np.full(mask.shape, -1, dtype=int)
        ids[mask] = np.arange(mask.sum())
        matrix = lil_matrix((int(mask.sum()), int(mask.sum())))
        for i, j in zip(*np.where(mask)):
            k = ids[i, j]
            matrix[k, k] = 4
            for a, b in ((i-1, j), (i+1, j), (i, j-1), (i, j+1)):
                if 0 <= a < len(x) and 0 <= b < len(y) and mask[a, b]:
                    matrix[k, ids[a, b]] = -1
        return 2*h*h*spsolve(matrix.tocsr(), np.full(int(mask.sum()), 2*h*h)).sum()

    cut = np.zeros_like(xx, dtype=bool)
    for lo, hi, depth in cuts:
        cut |= (abs(yy) >= lo) & (abs(yy) <= hi) & (xx > thickness-depth)
    cut |= (abs(yy) > back_land) & (xx < thickness-(173.8-structure.LINER_X))
    if logic:
        cut |= xx < thickness-(173.8-structure.LOGIC_X)
    cut |= (xx < 0) & (abs(yy) > rib_halfwidth)
    return constant(~cut)/constant(xx >= 0)


def q(v):
    return round(v*4)/4


def current_cuts(z):
    """The committed C keys and 13 x 25 stop key (cradle_m6.KEY_CHANGES)."""
    z = abs(z)
    cuts = []
    (y0, y1), (z0, z1) = cradle_m6.EAR_Y, cradle_m6.EAR_Z
    if z0 <= z <= z1:
        throat = cradle_m6.THROAT[0] <= z <= cradle_m6.THROAT[1]
        cuts.append((y0, p.EAR_ISLAND_Y if throat else y1, p.EAR_DEPTH))
    elif z <= p.STOP_KEY_Z[1]:
        cuts.append((0, p.STOP_KEY_Y[1], p.STOP_DEPTH))
    return cuts


def flat_cuts(ear_depth, stop_depth, stop_end=None):
    def cuts(z):
        out = []
        s = stop_half(z, end=stop_end)
        if s is not None:
            out.append((0, s, stop_depth))
        e = ear_span(z)
        if e is not None:
            out.append((*e, ear_depth))
        return out
    return cuts


def compliance(profile, top, thickness, cuts, rib=None, h=.5):
    dz = (top+47.3)/800
    zs = -47.3+(np.arange(800)+.5)*dz
    total = 0
    for z in zs:
        width = structure.halfwidth(profile, z)
        j = torsion.J_rect(2*width, thickness)
        land = 68-sqrt(max(0, structure.LINER_RADIUS**2-z**2))
        rib_section = (0, 0)
        if rib and abs(z) < rib[2]:
            depth, rib_halfwidth, halfheight, radius = rib
            corner_z = max(0, abs(z)-halfheight+radius)
            rib_section = (depth, q(rib_halfwidth-radius+sqrt(radius**2-corner_z**2)))
        bands = tuple((q(lo), q(hi), d) for lo, hi, d in cuts(z))
        j *= ratio(q(width), thickness, np.floor(4*min(land, width))/4, top > 60 and z >= structure.LOGIC_Z,
                   h, rib_section, bands)
        total += 1/j
    return dz*total


WALLS = (('F', 'wall_front', 61.4), ('R', 'wall_rear', 49.25))


def flat_back_cuts(z):
    """Outer-face bands of the flat-back wall (sculpt_profiles.flat_back_pockets) at height z.

    The pocket runs from its inner side out through the wall's edge, except
    over the stop land between the ears; above z 25 its inner side follows
    the ear end round. The M6 bosses standing in it are left out (a little
    conservative); so are the R2-R3 corner rounds.
    """
    z, g, D = abs(z), p.BACK_GAP, p.FLAT_EAR_DEPTH
    cy, cz, r = p.M6_ROW, 25.0, p.M6_EAR_R+g
    land_y, land_z = 68-45.35-g, 15.4-g
    out = []
    s = stop_half(z)
    if s is not None:
        out.append((0, s, p.FLAT_STOP_DEPTH))
    if z <= land_z:
        out.append((land_y, 1e3, D))
    elif z <= cz:
        out.append((cy-r, 1e3, D))
    elif z <= cz+r:
        out.append((cy-sqrt(r*r-(z-cz)**2), 1e3, D))
    return out


def twist(variants):
    """Twist of the one-piece-top frame with each wall-pocket variant.

    The committed frame (one_piece.report's 1.84 deg) is the reference; each
    wall's column is rescaled by the compliance ratio from this model, which
    re-derives the committed C-key compliance first as a check.
    """
    chords, walls, _ = one_piece.current_frame()
    chords = one_piece.one_piece(chords)
    walls = one_piece.lap_walls(walls)
    reference, _ = one_piece.degrees(chords, walls)
    outlines = {part: structure.section('M6', f'{part}_rt', 0, p.WALL_OUTLINE_X) for _, part, _ in WALLS}
    base = {}
    for side, part, top in WALLS:
        rib = p.FRONT_WAIST if part == 'wall_front' else None
        base[part] = compliance(outlines[part], top, p.WALL_THICKNESS[part], current_cuts, rib)
    out = {"committed_deg": reference, "variants": {}}
    for label, cuts in variants.items():
        scaled = dict(walls)
        ratios = {}
        for side, part, top in WALLS:
            new = compliance(outlines[part], top, p.WALL_THICKNESS[part], cuts, p.column_land(part))
            lower, column, upper = scaled[side]
            scaled[side] = (lower, column*base[part]/new, upper)
            ratios[part] = base[part]/new
        out["variants"][label] = {"twist_deg": one_piece.degrees(chords, scaled)[0],
                                  "column_stiffness_ratio": ratios}
    return out


# Bearing band: the depth less the part's 0.6 mm tip chamfer (which clears the
# R0.5 pocket floor) and the pocket's 0.6 mm rim chamfer (which clears the
# part's R0.5 root). The stop key also stops 0.08 mm short of the floor.
EAR_LOSS = 2*p.KEY_BREAK
STOP_LOSS = 2*p.KEY_BREAK+.08


def bearing(ear_depth=p.FLAT_EAR_DEPTH, stop_depth=p.FLAT_STOP_DEPTH):
    """Average bearing on the pocket walls with no friction credit.

    Forces come from joint_loads' cases unchanged. As there, one ear takes all
    the vertical shear (its partner may have the clearance), and each ear's
    side load is half the transverse force plus the roll couple over the 50 mm
    pitch. The faces are the new outlines less the corner rounds; a round end
    bears on its projected width (close-fitting conforming contact).
    """
    free = list(loads.free_ear_cases())
    hits = []
    for name, torque in (("motor alone", 2*loads.PEAK), ("severe feet", 0), ("severe feet and powered", loads.PEAK)):
        normal, side = (0, 0) if torque == 2*loads.PEAK else (500, 300)
        for roll, fy in product((-62, 62), (-side, 0, side)):
            hits.append((name, loads.hard_stop(roll, normal, fy, torque)))
    cradle = [("motor", (0, 0, 0), (2*loads.PEAK, 0, 0))] + free + [(n, f, m) for n, (_, _, _, f, m) in hits]
    ear_side = max(abs(f[1])/2+abs(m[0])/50 for _, f, m in cradle)
    ear_vertical = max(abs(f[2]) for _, f, m in cradle)
    if p.FLAT_BACK:
        ear = boss_bearing(cradle)
    else:
        ear = pad_bearing(ear_side, ear_vertical, ear_depth)
    stop_cases = [(n, f, m) for n, (_, f, m, _, _) in hits]
    powered = [(f, m) for n, f, m in stop_cases if n == "severe feet and powered"]
    stop_cases += [("two powered severe feet", *loads.both_wings(a, b)) for a, b in product(powered, repeat=2)]
    d = stop_depth-STOP_LOSS
    width, half_length = 2*STOP_HALF, STOP_END-GAP
    # The old screen took the roll couple over 20 mm on a 25 mm key: keep the
    # same 0.8 of the key length for the 26 mm slot.
    lever = .8*2*STOP_END
    stop = {"force_N": max(hypot(*f) for _, f, _ in stop_cases),
            "end_MPa": max(abs(f[2]) for _, f, _ in stop_cases)/(width*d),
            "side_MPa": max(abs(m[0])/lever+abs(f[1]) for _, f, m in stop_cases)/(half_length*d)}
    # Shear-out of the wall between the slot end and the M4 tap at z 22, on two
    # planes over the slot depth (joint_loads' stop_wall_tearout_N, re-dimensioned).
    stop["wall_tearout_N"] = 2*(22-STOP_END-GAP-1.65)*d*loads.AL_SHEAR
    stop["tearout_margin"] = stop["wall_tearout_N"]/stop["force_N"]
    limit = loads.BEARING_LIMIT
    return {"ear_depth_mm": ear_depth, "stop_depth_mm": stop_depth, "ear": ear, "stop": stop,
            "screen_MPa": limit, "yield_MPa": loads.AL_YIELD,
            "margins_on_screen": {"ear": limit/max(ear["side_MPa"], ear["end_MPa"]),
                                  "stop": limit/max(stop["side_MPa"], stop["end_MPa"])},
            "margins_on_yield": {"ear": loads.AL_YIELD/max(ear["side_MPa"], ear["end_MPa"]),
                                 "stop": loads.AL_YIELD/max(stop["side_MPa"], stop["end_MPa"])}}


def pad_bearing(ear_side, ear_vertical, ear_depth):
    r = p.EAR_PAD_ROUND+GAP
    shoulder_top = EAR_CENTRE[1]+sqrt(EAR_END_R**2-(EAR_BODY-EAR_CENTRE[0])**2)
    faces = {"shoulder_side_mm": shoulder_top-EAR_LOW-2*r,              # +y, toward the ring
             "inner_side_projected_mm": EAR_CENTRE[1]+EAR_END_R-EAR_LOW-r,  # -y, straight side and end round
             "lower_end_mm": EAR_BODY-EAR_IN-2*r,                       # flat end
             "round_end_projected_mm": EAR_BODY-EAR_IN}                # R9.2 end
    d = ear_depth-EAR_LOSS
    return {"side_force_per_ear_N": ear_side, "vertical_force_one_ear_N": ear_vertical, "faces": faces,
           "side_MPa": ear_side/(min(faces["shoulder_side_mm"], faces["inner_side_projected_mm"])*d),
           "end_MPa": ear_vertical/(min(faces["lower_end_mm"], faces["round_end_projected_mm"])*d)}


def boss_bearing(cradle):
    """The flat back's Ø12 wall boss in the ear's bore, case by case.

    Each ear's side load (half the transverse force plus the roll couple over
    the 50 mm pitch) and the whole vertical shear (its partner may have the
    clearance) act on one boss together, so the boss takes their resultant.
    Band: the 5 mm pocket less the boss's 0.1 mm top drop, its 0.6 mm top
    chamfer and the bore's 0.6 mm mouth chamfer (which clears the R0.5 boss
    root). The round boss bears on its projected diameter.
    """
    D, depth = p.BOSS_D, p.FLAT_EAR_DEPTH
    band = depth - p.BOSS_TOP_DROP - 2*p.KEY_BREAK
    force = max(hypot(abs(f[1])/2+abs(m[0])/50, f[2]) for _, f, m in cradle)
    # Boss root: a stub of Ø12 round the 5 mm tap drill, loaded at mid-band.
    tap, arm = 5.0, p.KEY_BREAK + band/2
    area = pi/4*(D**2-tap**2)
    modulus = pi*(D**4-tap**4)/(32*D)
    # Ear ring round the bore: the load toward the ear's end round must shear
    # the ring on two planes over the bore depth and the bore-floor patch
    # behind it (the ear above the bore floor is solid round the M6 passage).
    rb = D/2 + p.BORE_GAP
    ligament = p.M6_EAR_R - rb
    tearout = (2*ligament*(depth+p.BOSS_TOP_DROP) + ligament*D)*loads.AL_SHEAR
    return {"resultant_per_boss_N": force, "boss_diameter_mm": D, "band_mm": band,
            "side_MPa": force/(D*band), "end_MPa": force/(D*band),
            "boss_root": {"shear_MPa": force/area, "bending_MPa": force*arm/modulus,
                          "note": "nominal; the R0.5 root raises the local bending peak (Kt about 2 for r/d 0.04)"},
            "ear_ring": {"ligament_mm": ligament, "tearout_N": tearout, "margin": tearout/force,
                         "note": "approximate block shear; ignores clamp friction"}}


def cad_check():
    """Section the built walls inside the pockets and compare with the model's bands."""
    from shapely.geometry import Polygon
    if p.FLAT_BACK:
        return flat_back_cad_check()
    out = {}
    for _, part, _ in WALLS:
        out[part] = {}
        between = (p.FLAT_EAR_DEPTH+p.FLAT_STOP_DEPTH)/2
        for label, x, ear_d, stop_d in (("1 mm below face", 172.8, True, True),
                                        (f"{between} mm below face (stop slot only)", 173.8-between, False, True)):
            shape = structure.section('M6', f'{part}_rt', 0, x)
            holes = [Polygon(r) for r in shape.interiors]
            pockets = [h for h in holes if h.centroid.distance(Polygon([(0, 0), (0, 1e-3), (1e-3, 0)]).centroid) < 45
                       and h.area > 100]
            zs = np.arange(-40, 40, .05)
            model = 0
            for z in zs:
                if stop_d and stop_half(z) is not None:
                    model += 2*stop_half(z)*.05
                if ear_d and ear_span(z) is not None:
                    lo, hi = ear_span(z)
                    model += 2*(hi-lo)*.05
            out[part][label] = {"cad_pocket_area_mm2": sum(h.area for h in pockets), "model_area_mm2": model,
                                "pockets": len(pockets)}
    return out


def flat_back_cad_check():
    """Width the outer-face cuts remove 1 mm below the face, CAD against flat_back_cuts.

    At each height over the pocket (|z| <= 36): the plate section below the
    cuts less the section 1 mm below the face, so holes through both cancel;
    the model's bands are clipped to the plate width less the two M6 bosses'
    whole chords there (the pocket leaves the boss; its tap is open in both
    sections). Integrated over z.
    The model leaves out the pocket's R2-R3 corner rounds.
    """
    from shapely.geometry import LineString
    def chord(r, dz):
        return 2*sqrt(r*r-dz*dz) if abs(dz) < r else 0
    out = {}
    for _, part, _ in WALLS:
        plate = structure.section('M6', f'{part}_rt', 0, p.WALL_OUTLINE_X)
        face = structure.section('M6', f'{part}_rt', 0, 172.8)
        dz, cad, model, worst = .05, 0, 0, 0
        for z in np.arange(-36+dz/2, 36, dz):
            line = LineString([(-100, z), (100, z)])
            w = structure.halfwidth(plate, z)
            c = plate.intersection(line).length-face.intersection(line).length
            m = sum(2*max(0, min(hi, w)-lo) for lo, hi, _ in flat_back_cuts(z))
            m -= 2*chord(p.BOSS_D/2, abs(z)-25)
            cad, model, worst = cad+c*dz, model+m*dz, max(worst, abs(m-c))
        out[part] = {"cad_removed_mm2": cad, "model_removed_mm2": model, "worst_width_difference_mm": worst}
    return out


if __name__ == '__main__':
    if sys.argv[1:] == ['report']:
        pads = flat_cuts(p.FLAT_EAR_DEPTH, p.FLAT_STOP_DEPTH, p.STOP_KEY_END)
        variants = {"adopted": flat_back_cuts if p.FLAT_BACK else pads}
        if p.FLAT_BACK:
            variants["previous ear pads"] = pads
        result = {"twist": twist(variants), "bearing": bearing(), "cad_check": cad_check()}
        if not p.FLAT_BACK:
            result["depth_alternatives"] = {f"ear {e} stop {s}": bearing(e, s) for e, s in ((4, 5), (4.5, 5.5), (5.5, 6.5))}
        path = structure.ROOT/'scratch/frame-slice/flat-keys-results.json'
        if path.exists():  # keep the CAD checks recorded from cradle_m6.py
            result.setdefault("checks", json.loads(path.read_text()).get("checks"))
        path.write_text(json.dumps(result, indent=1)+"\n")
        print(json.dumps({k: result[k] for k in ("twist", "bearing", "cad_check")}, indent=1))

    elif sys.argv[1:] == ['twist']:
        variants = {f"ear {e} stop {s}": flat_cuts(e, s) for e, s in product((3, 4, 5.5), (3, 4, 5, 7.5))}
        variants["no pockets"] = lambda z: []
    elif sys.argv[1:] == ['short']:
        variants = {f"ear {e} stop key {s} to z {k}": flat_cuts(e, s, k)
                    for e, s, k in ((4, 5, 13), (3.5, 5, 13), (4, 4.5, 13), (5.5, 7.5, 13))}
    if sys.argv[1:] in (['twist'], ['short']):
        print(json.dumps(twist(variants), indent=1))
