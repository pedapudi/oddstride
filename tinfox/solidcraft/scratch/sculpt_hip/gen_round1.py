#!/usr/bin/env python3
"""Sculpted hip parts (phase 2): writes parts/<name><suffix>.json for
carrier, roll_housing, roll_retainer.   usage: gen.py [suffix]   (suffix "_wip" for trials)

Leg frame: roll axis = X, hip-pitch axis = Y, +y outboard.  Everything about the roll
group is symmetric about z = 0 (the same part serves four hips by rotation)."""
import json, math, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
SUFFIX = sys.argv[1] if len(sys.argv) > 1 else ""


def C(cmd, **p):
    return {"command": cmd, "params": p}


def P(name, expr, comment=None):
    p = {"name": name, "expression": expr}
    if comment:
        p["comment"] = comment
    return C("parameters.add", **p)


def write(name, meta, cmds):
    (ROOT / "parts" / f"{name}{SUFFIX}.json").write_text(
        json.dumps({"meta": meta, "commands": cmds}, indent=1) + "\n")


DARK = "#1e211f"

# =====================================================================  carrier (hip cup)
lug_pts = {   # lug section in the YZ sketch (sketch x = leg y, sketch y = leg z), upper lug
    "Q1": ("cup_flange_t", "ca_lug_zr"),            # root, inside the neck
    "Q2": ("cup_flange_t", "ca_lug_zh"),            # overhang starts above the flange plane
    "Q3": ("ca_lug_by", "sqrt(ca_lug_r1^2 - ca_lug_by^2)"),   # tooth back foot on r1
    "Q4": ("ca_lug_by", "ca_lug_bz"),               # landing face, outer end (r2)
    "Q5": ("ca_lug_ay", "ca_lug_az"),               # landing face, inner end (r1)
    "QF": ("0 mm", "ca_lug_rf"),                    # inboard flank foot on the collar arc (straight up)
    "Q6": ("ca_lug_rf*cos(ca_lug_phj)", "ca_lug_rf*sin(ca_lug_phj)"),
    "Q7": ("ca_lug_rf*cos(ca_lug_phj)", "ca_lug_zr"),
}
web_pts = {
    "W1": ("cup_flange_t", "ca_lug_zr"),
    "W2": ("cup_flange_t", "sqrt(ca_lug_r1^2 - cup_flange_t^2)"),
    "W3": ("ca_lug_r1*cos(ca_lug_phj)", "ca_lug_r1*sin(ca_lug_phj)"),
    "W4": ("ca_lug_r1*cos(ca_lug_phj)", "ca_lug_zr"),
}


def neg(e):
    return f"-({e})"


def lug_sketch(name, plane_offset, pts, order, arc_from, arc_to, both=True, rounds=None):
    """Closed outline: straight segments between consecutive points except one arc about the
    origin (the roll axis) from arc_from to arc_to.  Upper outline plus its z-mirror."""
    cmds = [C("sketch.create", plane="YZ", offset=plane_offset, name=name)]
    ids = {}
    n = 0
    for sgn in ((1, -1) if both else (1,)):
        for k in order:
            y, z = pts[k]
            cmds.append(C("sketch.point", point=[y, z if sgn > 0 else neg(z)]))
            n += 1
            ids[(k, sgn)] = f"p{n}"
    for sgn in ((1, -1) if both else (1,)):
        ring = order + [order[0]]
        for a, b in zip(ring, ring[1:]):
            pa, pb = ids[(a, sgn)], ids[(b, sgn)]
            if (a, b) == (arc_from, arc_to):
                # upper: counter-clockwise (from +y toward +z); mirrored: clockwise
                cmds.append(C("sketch.arc.center_point", center="origin", start=pa, end=pb,
                              clockwise=(sgn < 0)))
            else:
                cmds.append(C("sketch.line", points=[pa, pb]))
    for k, r in (rounds or {}).items():
        cmds.append(C("sketch.fillet", points=[ids[(k, sg)] for sg in ((1, -1) if both else (1,))], radius=r))
    cmds.append(C("sketch.finish"))
    return cmds


def window_sketch(name, ang_deg):
    """Lead window across the cup wall at angle ang (about Y, from +x toward +z), drawn on a
    plane tangent to the cup and cut radially inward: a U open at the back rim, R4 corners."""
    a = math.radians(ang_deg)
    u = (math.cos(a), 0.0, math.sin(a))
    t = (-math.sin(a), 0.0, math.cos(a))
    org = [round(60 * u[0], 6), 0, round(60 * u[2], 6)]
    return [C("sketch.create", plane={"origin": org, "x_dir": [round(t[0], 9), 0, round(t[2], 9)],
                                      "y_dir": [0, 1, 0]}, name=name),
            C("sketch.rectangle.rounded", p0=["-ca_win_hw", "cup_back_y - 8 mm"],
              p1=["ca_win_hw", "cup_back_y + ca_win_d"], radius="ca_win_rc"),
            C("sketch.finish")]


carrier = [
    P("ca_neck_r", "28 mm", "Ø56 shoulder and neck about the roll axis"),
    P("ca_neck_x1", "-18 mm", "neck end inside the cup (removed by the bore)"),
    P("ca_jf_r", "5 mm", "concave blend between neck and cup wall"),
    P("ca_sh_a", "3.75 mm", "elliptical shoulder: radial setback on the flange face"),
    P("ca_sh_b", "5 mm", "elliptical shoulder: axial run down the cup wall"),
    P("ca_th_r", "-journal_seat_x - 1.5 mm", "saddle turn about the hip axis: neck top cut to y = flange - sh_b inside this radius (thigh head is R44 from y 6.8)"),
    P("ca_rim_c", "0.8 mm", "back rim chamfer"),
    P("ca_win_hw", "13 mm", "lead window half width"),
    P("ca_win_d", "14 mm", "lead window depth from the back rim"),
    P("ca_win_rc", "4 mm", "lead window corner radius"),
    P("ca_fw_hw", "21 mm", "front window half width (z)"),
    P("ca_fw_y0", "10 mm", "front window starts this far above the back rim"),
    P("ca_fw_y1", "4 mm", "front window top, below the flange underside"),
    P("ca_fw_rc", "6 mm"),
    P("ca_key_d", "5 mm"),
    # outward roll-stop lug (contract with the end frame landing block, body Y = pad_half_y)
    P("ca_land_ang", "-51 deg", "landing face: the plane y = -ca_lug_d (leg frame, roll 0) rotated about +x by this angle"),
    P("ca_stop", "-ca_land_ang", "roll angle at which the lug face lands on the block"),
    P("ca_lug_d", "roll_y - pad_half_y", "block face distance from the roll axis (27.2)"),
    P("ca_lug_x0", "pad_x1 + 1.8 mm - hip_px", "lug x band inside the block's 177..184 body X"),
    P("ca_lug_x1", "pad_x1 + 8.2 mm - hip_px"),
    P("ca_lug_r1", "41 mm", "face starts here; below 41.24 nothing can reach the block"),
    P("ca_lug_r2", "49.5 mm", "face ends here (block z 41.4)"),
    P("ca_lug_phj", "100 deg", "inboard end of the lug collar"),
    P("ca_lug_rf", "36 mm", "collar radius inboard of the face: 5 mm under the block edge (r 41.24)"),
    P("ca_lug_zr", "20 mm", "root depth (inside the neck)"),
    P("ca_lug_zh", "27 mm", "overhang underside at the flange plane"),
    P("ca_lug_ri", "3 mm", "lug section inside corners"),
    P("ca_lug_ro", "4 mm", "lug back crown round"),
    P("ca_lug_rt", "1.5 mm", "lug tip and collar rounds (landing face edges)"),
    P("ca_fl_y", "cup_flange_t - ca_sh_b", "saddle floor the lug stands on"),
    P("ca_lug_h1", "sqrt(ca_lug_r1^2 - ca_lug_d^2)"),
    P("ca_lug_h2", "sqrt(ca_lug_r2^2 - ca_lug_d^2)"),
    P("ca_lug_ay", "-ca_lug_d*cos(ca_stop) + ca_lug_h1*sin(ca_stop)"),
    P("ca_lug_az", "ca_lug_d*sin(ca_stop) + ca_lug_h1*cos(ca_stop)"),
    P("ca_lug_by", "-ca_lug_d*cos(ca_stop) + ca_lug_h2*sin(ca_stop)"),
    P("ca_lug_bz", "ca_lug_d*sin(ca_stop) + ca_lug_h2*cos(ca_stop)"),
    P("ca_rs_l", "sqrt(ca_neck_r^2 - ca_fl_y^2) - ca_lug_zr", "root strip length along z: to the edge of the scooped neck top it stands on"),
    # journal pockets from the motor side
    P("ca_pk_e", "5.25 mm", "rib half width (Ø4.5 hole + 3 mm wall)"),
    P("ca_pk_ro", "brg_id/2 - 4 mm", "4 mm bearing-seat wall"),
    P("ca_pk_d", "14 mm", "pocket depth from the journal end"),
    P("ca_pk_rc", "3 mm"),
    P("ca_pk_ya", "sqrt(ca_pk_ro^2 - ca_pk_e^2)"),

    # --- cup blank about Y (tall: the thigh-clearance turn trims it to the flange face)
    C("sketch.create", plane="XY", name="CupSk"),
    C("sketch.line", points=[[0, "cup_back_y"], ["cup_r_out - ca_rim_c", "cup_back_y"],
                             ["cup_r_out", "cup_back_y + ca_rim_c"], ["cup_r_out", "cup_flange_t + 30 mm"],
                             [0, "cup_flange_t + 30 mm"]], closed=True),
    C("sketch.finish"),
    C("solid.revolve", sketch="CupSk", axis="Y", operation="new", body_name="Carrier", name="CupBlank"),
    # --- journal, Ø56 shoulder and neck about X
    C("sketch.create", plane="XY", name="NeckSk"),
    C("sketch.line", points=[["hx0 + 0.2 mm", 0], ["hx0 + 0.2 mm", "brg_id/2 - 0.5 mm"],
                             ["hx0 + 0.7 mm", "brg_id/2"], ["hx0 + 2*brg_w + brg_gap", "brg_id/2"],
                             ["hx0 + 2*brg_w + brg_gap", "ca_neck_r"], ["ca_neck_x1", "ca_neck_r"],
                             ["ca_neck_x1", 0]], closed=True),
    C("sketch.finish"),
    C("solid.revolve", sketch="NeckSk", axis="X", operation="join", name="JournalNeck"),
    C("solid.fillet", edges=[[-44.0, -28.0, 0.0]], radius="ca_jf_r", name="NeckBlend"),
    # --- shoulder + thigh-clearance turn (revolved cut about Y)
    C("sketch.create", plane="XY", name="TurnSk"),
    C("sketch.point", point=["cup_r_out - ca_sh_a", "cup_flange_t"]),
    C("sketch.point", point=["cup_r_out", "cup_flange_t - ca_sh_b"]),
    C("sketch.point", point=["cup_r_out", "cup_flange_t"]),
    C("sketch.line", points=[[0, "cup_flange_t"], "p1"]),
    C("sketch.conic", start="p1", end="p2", apex="p3", rho=0.41421356),
    C("sketch.line", points=["p2", ["ca_th_r", "cup_flange_t - ca_sh_b"], ["ca_th_r", "cup_flange_t + 40 mm"],
                             [0, "cup_flange_t + 40 mm"], [0, "cup_flange_t"]]),
    C("sketch.finish"),
    C("solid.revolve", sketch="TurnSk", axis="Y", operation="cut", name="ShoulderTurn"),
    # --- bore, flange hole
    C("solid.cylinder", radius="cup_r_in", height="-cup_back_y + 1 mm", base=[0, "cup_back_y - 1 mm", 0],
      axis="Y", operation="cut", name="CupBore"),
    C("solid.cylinder", radius="cup_hole_r", height="cup_flange_t + 2 mm", base=[0, "-1 mm", 0],
      axis="Y", operation="cut", name="FlangeHole"),
    # --- front window in the +x wall below the flange: key access to the four lower output screws, lightening
    C("sketch.create", plane="YZ", offset="sqrt(cup_r_in^2 - ca_fw_hw^2) - 0.5 mm", name="KeyWindowSk"),
    C("sketch.rectangle.rounded", p0=["cup_back_y + ca_fw_y0", "-ca_fw_hw"], p1=["-ca_fw_y1", "ca_fw_hw"], radius="ca_fw_rc"),
    C("sketch.finish"),
    C("solid.extrude", sketch="KeyWindowSk", distance="20 mm", operation="cut", name="KeyWindow"),
] + window_sketch("LeadWindowTopSk", 135) + [
    C("solid.extrude", sketch="LeadWindowTopSk", distance="30 mm", operation="cut", name="LeadWindowTop"),
] + window_sketch("LeadWindowBottomSk", 225) + [
    C("solid.extrude", sketch="LeadWindowBottomSk", distance="30 mm", operation="cut", name="LeadWindowBottom"),
    # --- outward roll-stop lugs (late features, after the sculpted cup and before the drilling: re-point by ca_land_ang, ca_lug_x0/x1, ca_lug_r1/r2)
] + lug_sketch("LugSk", "ca_lug_x0", lug_pts, ["Q1", "Q2", "Q3", "Q4", "Q5", "QF", "Q6", "Q7"], "QF", "Q6",
                     rounds={"Q2": "ca_lug_ri", "Q3": "ca_lug_ro", "Q4": "ca_lug_rt", "Q5": "ca_lug_ri", "Q6": "ca_lug_rt"}) + [
    C("solid.extrude", sketch="LugSk", distance="ca_lug_x1 - ca_lug_x0", operation="join", name="RollStopLugs"),
    # lug root rounds on the saddle floor: R3 along the foot (solid fillet) and an extruded R3 strip on the +x side
    # (the solid fillet's corner against the elliptical shoulder is not built). The -x side stays a floor/wall edge
    # cut from +Y: a root round there would pass 0.35 mm over the M3 x 35 head ring (head tops at x -47.45)
    C("solid.fillet", edges=[[-41.9, 1.0, 20.0], [-41.9, 1.0, -20.0]], radius="ca_lug_ri", name="LugFootRound"),
    C("sketch.create", plane="XY", offset="ca_lug_zr", name="LugRootStripTopSk"),
    C("sketch.point", point=["ca_lug_x1", "ca_fl_y"]),
    C("sketch.point", point=["ca_lug_x1 + ca_lug_ri", "ca_fl_y"]),
    C("sketch.point", point=["ca_lug_x1 + ca_lug_ri", "ca_fl_y + ca_lug_ri"]),
    C("sketch.point", point=["ca_lug_x1", "ca_fl_y + ca_lug_ri"]),
    C("sketch.line", points=["p1", "p2"]),
    C("sketch.arc.center_point", center="p3", start="p2", end="p4", clockwise=True),
    C("sketch.line", points=["p4", "p1"]),
    C("sketch.finish"),
    C("solid.extrude", sketch="LugRootStripTopSk", distance="ca_rs_l", operation="join", name="LugRootStripTop"),
    C("sketch.create", plane="XY", offset="-(ca_lug_zr + ca_rs_l)", name="LugRootStripBottomSk"),
    C("sketch.point", point=["ca_lug_x1", "ca_fl_y"]),
    C("sketch.point", point=["ca_lug_x1 + ca_lug_ri", "ca_fl_y"]),
    C("sketch.point", point=["ca_lug_x1 + ca_lug_ri", "ca_fl_y + ca_lug_ri"]),
    C("sketch.point", point=["ca_lug_x1", "ca_fl_y + ca_lug_ri"]),
    C("sketch.line", points=["p1", "p2"]),
    C("sketch.arc.center_point", center="p3", start="p2", end="p4", clockwise=True),
    C("sketch.line", points=["p4", "p1"]),
    C("sketch.finish"),
    C("solid.extrude", sketch="LugRootStripBottomSk", distance="ca_rs_l", operation="join", name="LugRootStripBottom"),
    # --- key bores through the +x flange, coaxial with the two output screws at y = 6
    C("solid.cylinder", diameter="ca_key_d", height="30 mm",
      base=["20 mm", "output_bc_r*cos(60 deg)", "output_bc_r*sin(60 deg)"], axis="X", operation="cut", name="KeyBoreTop"),
    C("solid.cylinder", diameter="ca_key_d", height="30 mm",
      base=["20 mm", "output_bc_r*cos(60 deg)", "-output_bc_r*sin(60 deg)"], axis="X", operation="cut", name="KeyBoreBottom"),
    # --- output screws: 6 x M4 along X on r 12, heads at journal_seat_x
    C("solid.cylinder", diameter="m4_clear", height="journal_seat_x - hx0 + 1 mm",
      base=["hx0 - 1 mm", "output_bc_r", 0], axis="X", operation="cut", name="OutputHole"),
    C("solid.cylinder", diameter="8.5 mm", height="-journal_seat_x",
      base=["journal_seat_x", "output_bc_r", 0], axis="X", operation="cut", name="OutputCbore"),
    C("solid.pattern.circular", features=["OutputHole", "OutputCbore"], axis="X", count=6, name="OutputHoles"),
    # --- hip-motor stator screws: 9 x M3 on r 36.5 at 20 + 40k deg, counterbored from +y
    C("solid.cylinder", diameter="m3_clear", height="cup_flange_t + 2 mm",
      base=["stator_bc_r*cos(20 deg)", "-1 mm", "stator_bc_r*sin(20 deg)"], axis="Y",
      operation="cut", name="StatorHole"),
    C("solid.cylinder", diameter="6.5 mm", height="3.4 mm + 1 mm",
      base=["stator_bc_r*cos(20 deg)", "cup_flange_t - 3.4 mm", "stator_bc_r*sin(20 deg)"], axis="Y",
      operation="cut", name="StatorCbore"),
    C("solid.pattern.circular", features=["StatorHole", "StatorCbore"], axis="Y", count=9, name="StatorHoles"),
    # --- journal lightening from the motor-side end face (not in the clamp path: 0.2 mm short of the washer)
    C("sketch.create", plane="YZ", offset="hx0 + 0.2 mm", name="JournalPocketSk"),
    C("sketch.point", point=["sqrt(3)*ca_pk_e", "ca_pk_e"]),
    C("sketch.point", point=["ca_pk_ya", "ca_pk_e"]),
    C("sketch.point", point=["0.5*ca_pk_ya + sqrt(3)/2*ca_pk_e", "sqrt(3)/2*ca_pk_ya - 0.5*ca_pk_e"]),
    C("sketch.line", points=["p1", "p2"]),
    C("sketch.arc.center_point", center="origin", start="p2", end="p3"),
    C("sketch.line", points=["p3", "p1"]),
    C("sketch.fillet", points=["p1", "p2", "p3"], radius="ca_pk_rc"),
    C("sketch.finish"),
    C("solid.extrude", sketch="JournalPocketSk", distance="ca_pk_d", operation="cut", name="JournalPocket"),
    C("solid.pattern.circular", features=["JournalPocket"], axis="X", count=6, name="JournalPockets"),
    C("solid.cylinder", diameter="12 mm", height="ca_pk_d + 1 mm", base=["hx0 - 0.8 mm", 0, 0], axis="X",
      operation="cut", name="JournalCentreBore"),
    C("material.assign", bodies=["Carrier"], material="Aluminum"),
    C("appearance.assign", bodies=["Carrier"], color=DARK),
]

write("carrier", {
    "bodies": ["Carrier"], "mirror_y": False, "material": "6061-T6 (PETG-CF print for the first prototypes)",
    "process": "CNC, 3+2 axis, 6 setups; or FDM on the back rim with supports",
    "setups": (
        "-X: journal OD and 0.5 chamfer, Ø56 shoulder face (lathe-style finish), six 3-sided journal pockets R3 "
        "and Ø12 centre bore (14 deep), 6 x Ø4.5 drills. "
        "+X: key window (half disc R17) in the +x wall; two Ø5 key bores in the +x flange; Ø8.5 counterbores "
        "of the four lower screws through the window (long reach). "
        "+Y: flange face, Ø58 flange hole, elliptical shoulder and the thigh-clearance turn R46.5 (ball end "
        "mill along -Y, or turned), 9 x M3 drill + Ø6.5 counterbore, top of the lug and web, Ø8.5 "
        "counterbores of the two upper screws (open from +y over the turn). "
        "-Y: cup bore, back rim chamfer, inside of the flange. "
        "Radial (3+2) at 135 and 225 deg about Y: the two U lead windows R4. "
        "+Z and -Z: outer wall, neck and NeckBlend R5 (ball end mill), lug flanks and landing faces "
        "(the landing face is a plane whose normal lies in the YZ plane: finished by the side of an end mill "
        "along X in the -X and +X setups)."),
}, carrier)

# =====================================================================  roll housing
ear_pts = {}
housing = [
    P("rh_ear_r", "8 mm", "ear boss radius about each sleeve bore (|z| <= ear_z + rh_ear_r = 33)"),
    P("rh_ear_f", "10 mm", "tangent blend between ear boss and barrel"),
    P("rh_sh_a", "1.2 mm", "+x shoulder, radial: half of the reveal against the retainer"),
    P("rh_sh_b", "1.6 mm", "+x shoulder, axial"),
    P("rh_nose", "1.5 mm", "pilot nose round at the motor face"),
    P("rh_ear_e", "2 mm", "ear outline round on the +x face"),
    P("rh_in_r", "3 mm", "inside corner, ear face to barrel"),
    # tangent blend circle (centre at barrel_r + f from the axis, ear_r + f from the boss centre)
    P("rh_d1", "sqrt(ear_y^2 + ear_z^2)"),
    P("rh_ca", "((barrel_r + rh_ear_f)^2 + rh_d1^2 - (rh_ear_r + rh_ear_f)^2) / (2*(barrel_r + rh_ear_f)*rh_d1)", ),
    P("rh_sa", "sqrt(1 - rh_ca^2)"),
    # unit vector to the boss centre (uy, uz) rotated toward +y by the angle (ca, sa) -> blend centre
    P("rh_uy", "ear_y / rh_d1"), P("rh_uz", "ear_z / rh_d1"),
    P("rh_fy", "(barrel_r + rh_ear_f)*(rh_uy*rh_ca + rh_uz*rh_sa)"),
    P("rh_fz", "(barrel_r + rh_ear_f)*(rh_uz*rh_ca - rh_uy*rh_sa)"),
    # barrel and pilot flange as one revolved profile about X: soft pilot nose, concave waist into the
    # barrel, elliptical +x shoulder that hands over to the retainer with an even reveal
    C("sketch.create", plane="XY", name="BarrelSk"),
    C("sketch.point", point=["hx0 - 6 mm", "pilot_r - rh_nose"]),                     # p1
    C("sketch.point", point=["hx0 - 6 mm + rh_nose", "pilot_r"]),                     # p2
    C("sketch.point", point=["hx0 - 6 mm", "pilot_r"]),                               # p3 apex
    C("sketch.point", point=["hx0 + 2*brg_w + brg_gap - rh_sh_b", "barrel_r"]),       # p4
    C("sketch.point", point=["hx0 + 2*brg_w + brg_gap", "barrel_r - rh_sh_a"]),       # p5
    C("sketch.point", point=["hx0 + 2*brg_w + brg_gap", "barrel_r"]),                 # p6 apex
    C("sketch.line", points=[["hx0 - 6 mm", 0], "p1"]),
    C("sketch.conic", start="p1", end="p2", apex="p3", rho=0.41421356),
    C("sketch.line", points=["p2", ["hx0", "pilot_r"], ["hx0", "barrel_r"], "p4"]),   # flat mating face at hx0
    C("sketch.conic", start="p4", end="p5", apex="p6", rho=0.41421356),
    C("sketch.line", points=["p5", ["hx0 + 2*brg_w + brg_gap", 0], ["hx0 - 6 mm", 0]]),
    C("sketch.finish"),
    C("solid.revolve", sketch="BarrelSk", axis="X", operation="new", body_name="RollHousing", name="Barrel"),
    # ear plate outline: two bosses on the sleeve axes, tangent blends into the barrel, straight back
    C("sketch.create", plane="YZ", offset="hx0", name="EarSketch"),
    C("sketch.point", point=["ear_y", "ear_z"]),                                   # p1 boss centre
    C("sketch.point", point=["ear_y", "-ear_z"]),                                  # p2
    C("sketch.point", point=["rh_fy", "rh_fz"]),                                   # p3 blend centre
    C("sketch.point", point=["rh_fy", "-rh_fz"]),                                  # p4
    C("sketch.point", point=["ear_y - rh_ear_r", "ear_z"]),                        # p5 boss outer side
    C("sketch.point", point=["ear_y - rh_ear_r", "-ear_z"]),                       # p6
    C("sketch.point", point=["rh_fy + rh_ear_f*(ear_y - rh_fy)/(rh_ear_r + rh_ear_f)",
                             "rh_fz + rh_ear_f*(ear_z - rh_fz)/(rh_ear_r + rh_ear_f)"]),       # p7 boss/blend
    C("sketch.point", point=["rh_fy + rh_ear_f*(ear_y - rh_fy)/(rh_ear_r + rh_ear_f)",
                             "-(rh_fz + rh_ear_f*(ear_z - rh_fz)/(rh_ear_r + rh_ear_f))"]),    # p8
    C("sketch.point", point=["rh_fy*barrel_r/(barrel_r + rh_ear_f)", "rh_fz*barrel_r/(barrel_r + rh_ear_f)"]),     # p9 blend/barrel
    C("sketch.point", point=["rh_fy*barrel_r/(barrel_r + rh_ear_f)", "-(rh_fz*barrel_r/(barrel_r + rh_ear_f))"]),  # p10
    C("sketch.point", point=["-20 mm", 0]),                                        # p11 inside the barrel
    C("sketch.line", points=["p5", "p6"]),
    C("sketch.arc.center_point", center="p2", start="p6", end="p8", clockwise=False),
    C("sketch.arc.center_point", center="p4", start="p8", end="p10", clockwise=True),
    C("sketch.line", points=["p10", "p11"]),
    C("sketch.line", points=["p11", "p9"]),
    C("sketch.arc.center_point", center="p3", start="p9", end="p7", clockwise=True),
    C("sketch.arc.center_point", center="p1", start="p7", end="p5", clockwise=False),
    C("sketch.finish"),
    C("solid.extrude", sketch="EarSketch", distance="ear_t", operation="join", name="Ears"),
    C("solid.cylinder", radius="brg_od/2", height="2*brg_w + brg_gap + 1 mm", base=["hx0", 0, 0], axis="X",
      operation="cut", name="BearingBore"),
    C("solid.cylinder", radius="30 mm", height="10 mm", base=["hx0 - 8 mm", 0, 0], axis="X",
      operation="cut", name="ShaftPassage"),
    C("solid.cylinder", radius="motor_r + 0.15 mm", height="mface - (hx0 - 6 mm) + 1 mm", base=["hx0 - 7 mm", 0, 0],
      axis="X", operation="cut", name="MotorPilot"),
    # fillets last: +x outer edge of the barrel, inside corner ear face / barrel, ear outline on the +x face
    C("solid.fillet", edges=[[-60.45, -43.0, 0.0]], radius="rh_in_r", name="EarRoot"),
    C("solid.fillet", edges=[[-60.45, -61.0, 0.0]], radius="rh_ear_e", name="EarOutline"),
    C("solid.cylinder", diameter="m3_clear", height="40 mm", base=["hx0 - 8 mm", "stator_bc_r", 0], axis="X",
      operation="cut", name="StatorHole"),
    C("solid.pattern.circular", features=["StatorHole"], axis="X", count=9, name="StatorHoles"),
    C("solid.cylinder", diameter="sleeve_od + 0.04 mm", height="ear_t + 2 mm", base=["hx0 - 1 mm", "ear_y", "ear_z"],
      axis="X", operation="cut", name="SleeveBoreTop"),
    C("solid.cylinder", diameter="sleeve_od + 0.04 mm", height="ear_t + 2 mm", base=["hx0 - 1 mm", "ear_y", "-ear_z"],
      axis="X", operation="cut", name="SleeveBoreBottom"),
    C("solid.cylinder", diameter="sleeve_od + 0.5 mm", height="ear_t - 6 mm + 1 mm", base=["hx0 + 6 mm", "ear_y", "ear_z"],
      axis="X", operation="cut", name="SleeveReliefTop"),
    C("solid.cylinder", diameter="sleeve_od + 0.5 mm", height="ear_t - 6 mm + 1 mm", base=["hx0 + 6 mm", "ear_y", "-ear_z"],
      axis="X", operation="cut", name="SleeveReliefBottom"),
    C("material.assign", bodies=["RollHousing"], material="Aluminum"),
    C("appearance.assign", bodies=["RollHousing"], color=DARK),
]
write("roll_housing", {
    "bodies": ["RollHousing"], "mirror_y": False, "material": "PETG-CF print first, 6061 CNC later",
    "process": "CNC 3 axis, 2 setups (or turn the barrel first); FDM on the mating face",
    "setups": ("+X: bearing bore Ø65, barrel OD and its R2.5 outer edge (corner-rounding or ball end mill), ear "
               "outline (tangent blends R10, bosses R8), ear face and the R3 ear-to-barrel corner (R3 ball/bull "
               "end mill), Ø8.5 sleeve reliefs. -X: mating face, pilot flange R41, motor pilot pocket Ø78.8, "
               "Ø60 passage, 9 x Ø3.4 through, Ø8.04 sleeve bores. Print on the mating face (x = hx0) with the "
               "pilot pocket up-facing support-free except the Ø60 web bridge."),
}, housing)

# =====================================================================  retainer
retainer = [
    P("rr_t", "retainer_t + 2 mm", "5 mm: M3 x 35 seat (grip 28.05, 6.95 mm thread in the RS02 stator)"),
    P("rr_edge_r", "3 mm", "soft +x shoulder (flat seat for the M3 heads stays out to r 40)"),
    P("rr_rev_r", "1.2 mm", "-x outer edge: other half of the reveal against the housing shoulder"),
    C("solid.cylinder", radius="barrel_r", height="rr_t", base=["hx0 + 2*brg_w + brg_gap", 0, 0],
      axis="X", operation="new", body_name="RollRetainer", name="RetainerDisc"),
    C("solid.cylinder", radius="30 mm", height="rr_t + 2 mm", base=["hx0 + 2*brg_w + brg_gap - 1 mm", 0, 0],
      axis="X", operation="cut", name="RetainerBore"),
    C("solid.fillet", edges=[[-50.45, 0.0, 43.0]], radius="rr_edge_r", name="RetainerEdge"),
    C("solid.fillet", edges=[[-55.45, 0.0, 43.0]], radius="rr_rev_r", name="RetainerReveal"),
    C("solid.cylinder", diameter="m3_clear", height="rr_t + 2 mm",
      base=["hx0 + 2*brg_w + brg_gap - 1 mm", "stator_bc_r", 0], axis="X", operation="cut", name="RetainerHole"),
    C("solid.pattern.circular", features=["RetainerHole"], axis="X", count=9, name="RetainerHoles"),
    C("material.assign", bodies=["RollRetainer"], material="Aluminum"),
    C("appearance.assign", bodies=["RollRetainer"], color=DARK),
]
write("roll_retainer", {
    "bodies": ["RollRetainer"], "mirror_y": False, "material": "6061, 6 mm plate faced to 5 (or 3/16 in plate)",
    "process": "CNC, one setup (or waterjet + drill, then the edge round on a lathe)",
    "setups": "+X: profile OD/ID, R2 outer edge (corner-rounding end mill), 9 x Ø3.4 through.",
}, retainer)
print("written", SUFFIX)
