#!/usr/bin/env python3
"""Generate the thigh part scripts (parts/thigh_inner.json, knee_stator_ring.json,
thigh_outer.json). Scratch generator; the JSON files it writes are the source of truth."""
import json, math, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]


def C(command, **params):
    return {"command": command, "params": params}


def P(name, expr, unit=None, comment=None):
    p = {"name": name, "expression": expr}
    if unit is not None:
        p["unit"] = unit
    if comment:
        p["comment"] = comment
    return C("parameters.add", **p)


# ---- part-local parameters shared by both thigh plates ----------------------------
OUTLINE_PARAMS = [
    P("th_head_r", "44 mm", comment="thigh head radius about the motor axis (= cradle OD)"),
    P("th_knee_r", "16 mm", comment="knee boss radius; front edge x = th_knee_r"),
    P("th_fil_r", "30 mm", comment="concave blend between head and front edge"),
    P("th_cl_x", "-40.5 mm", comment="clamp-screw axis x (pushrod clears x >= -33)"),
    P("th_cl1_z", "-66 mm", comment="upper clamp screw z"),
    P("th_cl2_dz", "45 mm", comment="lower clamp screw height above the knee axis"),
    P("th_cl_ro", "7 mm", comment="outline radius about each clamp axis"),
    P("th_cl2_z", "knee_z + th_cl2_dz"),
    P("th_knee_x", "0 * knee_z", comment="knee axis x (0, written so the point is fixed)"),
    # concave blend centre and its tangent points
    P("th_fc_x", "th_knee_r + th_fil_r"),
    P("th_fc_z", "-sqrt((th_head_r + th_fil_r)^2 - th_fc_x^2)"),
    P("th_f1_x", "th_fc_x * th_head_r / (th_head_r + th_fil_r)"),
    P("th_f1_z", "th_fc_z * th_head_r / (th_head_r + th_fil_r)"),
    # head -> upper clamp circle, outer tangent (unit normal n1)
    P("th_l1", "sqrt(th_cl_x^2 + th_cl1_z^2)"),
    P("th_a1", "(th_head_r - th_cl_ro) / th_l1", unit=""),
    P("th_b1", "sqrt(1 - th_a1^2)", unit=""),
    P("th_n1x", "(th_a1 * th_cl_x + th_b1 * th_cl1_z) / th_l1", unit=""),
    P("th_n1z", "(th_a1 * th_cl1_z - th_b1 * th_cl_x) / th_l1", unit=""),
    # lower clamp circle -> knee boss, outer tangent (unit normal n2)
    P("th_l2", "sqrt(th_cl_x^2 + th_cl2_dz^2)"),
    P("th_a2", "(th_knee_r - th_cl_ro) / th_l2", unit=""),
    P("th_b2", "sqrt(1 - th_a2^2)", unit=""),
    P("th_n2x", "(th_a2 * th_cl_x - th_b2 * th_cl2_dz) / th_l2", unit=""),
    P("th_n2z", "(th_a2 * th_cl2_dz + th_b2 * th_cl_x) / th_l2", unit=""),
    P("th_knee_hole_d", "knee_bolt_d + 0.2 mm"),
]

# numeric mirror of the expressions (for arc directions and expected values)
N = dict(head_r=44, knee_r=16, fil_r=30, cl_x=-40.5, cl1_z=-66, cl2_dz=45, cl_ro=7, knee_z=-170)


def numeric(n):
    d = dict(n)
    d["cl2_z"] = d["knee_z"] + d["cl2_dz"]
    d["fc_x"] = d["knee_r"] + d["fil_r"]
    d["fc_z"] = -math.sqrt((d["head_r"] + d["fil_r"]) ** 2 - d["fc_x"] ** 2)
    k = d["head_r"] / (d["head_r"] + d["fil_r"])
    d["f1"] = (d["fc_x"] * k, d["fc_z"] * k)
    l1 = math.hypot(d["cl_x"], d["cl1_z"]); a1 = (d["head_r"] - d["cl_ro"]) / l1; b1 = math.sqrt(1 - a1 * a1)
    n1 = ((a1 * d["cl_x"] + b1 * d["cl1_z"]) / l1, (a1 * d["cl1_z"] - b1 * d["cl_x"]) / l1)
    l2 = math.hypot(d["cl_x"], d["cl2_dz"]); a2 = (d["knee_r"] - d["cl_ro"]) / l2; b2 = math.sqrt(1 - a2 * a2)
    n2 = ((a2 * d["cl_x"] - b2 * d["cl2_dz"]) / l2, (a2 * d["cl2_dz"] + b2 * d["cl_x"]) / l2)
    d["n1"], d["n2"] = n1, n2
    d["T1h"] = (d["head_r"] * n1[0], d["head_r"] * n1[1])
    d["T1c"] = (d["cl_x"] + d["cl_ro"] * n1[0], d["cl1_z"] + d["cl_ro"] * n1[1])
    d["V1"] = (d["cl_x"] - d["cl_ro"], d["cl1_z"])
    d["V2"] = (d["cl_x"] - d["cl_ro"], d["cl2_z"])
    d["T2c"] = (d["cl_x"] + d["cl_ro"] * n2[0], d["cl2_z"] + d["cl_ro"] * n2[1])
    d["T2k"] = (d["knee_r"] * n2[0], d["knee_z"] + d["knee_r"] * n2[1])
    d["KF"] = (d["knee_r"], d["knee_z"])
    d["F2"] = (d["knee_r"], d["fc_z"])
    return d


def ccw_flag(center, start, end, through):
    """Sketch coords (u, v) = (x, -z). Return clockwise flag so the arc passes `through`."""
    sk = lambda p: (p[0], -p[1])
    c, s, e, t = sk(center), sk(start), sk(end), sk(through)
    ang = lambda p: math.atan2(p[1] - c[1], p[0] - c[0])
    a_s, a_e, a_t = ang(s), ang(e), ang(t)
    sweep_e = (a_e - a_s) % (2 * math.pi)
    sweep_t = (a_t - a_s) % (2 * math.pi)
    return not (sweep_t < sweep_e)  # ccw contains through -> clockwise False


def outline_cmds(sketch_name, offset_expr):
    """Closed, G1-continuous thigh outline on an XZ plane (sketch x = X, sketch y = -Z)."""
    d = numeric(N)
    pts = [  # (id label, world x expr, world z expr)
        ("F1", "th_f1_x", "th_f1_z"),
        ("T1h", "th_head_r * th_n1x", "th_head_r * th_n1z"),
        ("T1c", "th_cl_x + th_cl_ro * th_n1x", "th_cl1_z + th_cl_ro * th_n1z"),
        ("V1", "th_cl_x - th_cl_ro", "th_cl1_z"),
        ("V2", "th_cl_x - th_cl_ro", "th_cl2_z"),
        ("T2c", "th_cl_x + th_cl_ro * th_n2x", "th_cl2_z + th_cl_ro * th_n2z"),
        ("T2k", "th_knee_r * th_n2x", "knee_z + th_knee_r * th_n2z"),
        ("KF", "th_knee_r", "knee_z"),
        ("F2", "th_knee_r", "th_fc_z"),
        ("C1", "th_cl_x", "th_cl1_z"),
        ("C2", "th_cl_x", "th_cl2_z"),
        ("K", "th_knee_x", "knee_z"),
        ("Fc", "th_fc_x", "th_fc_z"),
    ]
    ids = {lab: f"p{i + 1}" for i, (lab, _, _) in enumerate(pts)}
    cmds = [C("sketch.create", plane="XZ", offset=offset_expr, name=sketch_name)]
    for lab, x, z in pts:
        cmds.append(C("sketch.point", point=[x, f"-({z})"]))
    num = {k: d[k] for k in ["T1h", "T1c", "V1", "V2", "T2c", "T2k", "KF", "F2"]}
    num["F1"] = d["f1"]
    num["C1"] = (d["cl_x"], d["cl1_z"]); num["C2"] = (d["cl_x"], d["cl2_z"])
    num["K"] = (0, d["knee_z"]); num["Fc"] = (d["fc_x"], d["fc_z"]); num["O"] = (0, 0)

    def arc(center, s, e, through):
        cw = ccw_flag(num[center], num[s], num[e], through)
        cen = "origin" if center == "O" else ids[center]
        return C("sketch.arc.center_point", center=cen, start=ids[s], end=ids[e], clockwise=cw)

    def mid(a, b):
        return ((num[a][0] + num[b][0]) / 2, (num[a][1] + num[b][1]) / 2)

    # through-points: outward bulge for convex arcs, toward Fc for the concave blend
    def bulge(center, a, b, sign=1):
        m = mid(a, b); c = num[center]
        v = (m[0] - c[0], m[1] - c[1]); L = math.hypot(*v)
        r = math.hypot(num[a][0] - c[0], num[a][1] - c[1])
        return (c[0] + sign * v[0] / L * r, c[1] + sign * v[1] / L * r)

    cmds += [
        arc("O", "F1", "T1h", (0, 44)),
        C("sketch.line", points=[ids["T1h"], ids["T1c"]]),
        arc("C1", "T1c", "V1", bulge("C1", "T1c", "V1")),
        C("sketch.line", points=[ids["V1"], ids["V2"]]),
        arc("C2", "V2", "T2c", bulge("C2", "V2", "T2c")),
        C("sketch.line", points=[ids["T2c"], ids["T2k"]]),
        arc("K", "T2k", "KF", (0, d["knee_z"] - 16)),
        C("sketch.line", points=[ids["KF"], ids["F2"]]),
        arc("Fc", "F2", "F1", bulge("Fc", "F2", "F1")),
        C("sketch.finish"),
    ]
    return cmds


def cyl(name, d=None, r=None, base=(0, 0, 0), h=None, op="cut", axis="Y", body=None):
    p = {"height": h, "base": list(base), "axis": axis, "operation": op, "name": name}
    if d is not None:
        p["diameter"] = d
    else:
        p["radius"] = r
    if body:
        p["body_name"] = body
    return C("solid.cylinder", **p)


# ---- thigh_inner -----------------------------------------------------------------
def thigh_inner():
    cmds = OUTLINE_PARAMS + [
        P("th_bore_r", "motor_r + 0.35 mm", comment="knee-motor cradle bore radius"),
        P("th_web_y0", "cup_flange_t + 0.8 mm", comment="thigh material outside hub_r starts here"),
        P("th_cb_seat", "5.5 mm", comment="hub screw seat thickness (y 0 .. seat)"),
        P("th_boss_r", "6.5 mm", comment="clamp boss radius on the spine"),
        P("th_sleeve_d", "sleeve_od + 0.1 mm"),
        P("th_sp_t", "6 mm", comment="spine wall thickness"),
        P("th_sp_z0", "-45 mm", comment="spine top"),
        P("th_sp_xo", "th_cl_x - th_cl_ro + 0.5 mm", comment="spine outer face, 0.5 inside the outline"),
        P("th_sp_xt", "th_head_r * th_n1x + (th_cl_x + th_cl_ro * th_n1x - th_head_r * th_n1x)"
                      " * (th_sp_z0 - th_head_r * th_n1z) / (th_cl1_z + th_cl_ro * th_n1z - th_head_r * th_n1z) + 0.5 mm"),
        P("th_win_h", "16 mm", comment="lead window height along y from the motor back"),
        P("th_win_z0", "17 mm"),
        P("th_win_z1", "38 mm"),
        # hub and web
        cyl("Hub", r="hub_r", base=(0, 0, 0), h="hub_t", op="new", body="ThighInner"),
        cyl("WebWall", r="th_head_r", base=(0, "th_web_y0", 0), h="cheek_in_y0 - th_web_y0", op="join"),
    ]
    cmds += outline_cmds("InnerCheekSketch", "cheek_in_y0")
    cmds += [
        C("solid.extrude", distance="cheek_in_y1 - cheek_in_y0", operation="join", name="InnerCheek"),
        cyl("UpperWall", r="th_head_r", base=(0, "cheek_in_y1", 0), h="knee_motor_face_y - cheek_in_y1", op="join"),
        # spine
        C("sketch.create", plane="XZ", offset="cheek_in_y1", name="SpineSketch"),
        C("sketch.line", points=[["th_sp_xt", "-th_sp_z0"], ["th_sp_xo", "-th_cl1_z"], ["th_sp_xo", "-th_cl2_z"],
                                 ["th_sp_xo + th_sp_t", "-th_cl2_z"], ["th_sp_xo + th_sp_t", "-th_cl1_z"],
                                 ["th_sp_xt + th_sp_t", "-th_sp_z0"]], closed=True),
        C("sketch.finish"),
        C("solid.extrude", distance="cheek_out_y0 - cheek_in_y1", operation="join", name="Spine"),
        cyl("ClampBoss1", r="th_boss_r", base=("th_cl_x", "cheek_in_y1 - 1 mm", "th_cl1_z"),
            h="cheek_out_y0 - cheek_in_y1 + 1 mm", op="join"),
        cyl("ClampBoss2", r="th_boss_r", base=("th_cl_x", "cheek_in_y1 - 1 mm", "th_cl2_z"),
            h="cheek_out_y0 - cheek_in_y1 + 1 mm", op="join"),
        # R4 inside corners where the spine meets the bosses (34 deep: Ø8 cutter from +Y, L/D 4.3)
        C("solid.fillet", edges=[[-41, 71, -59.52], [-41, 71, -72.48], [-41, 71, -118.52]], radius="4 mm",
          tangent_chain=False, name="SpineBossRounds"),
        # cradle bore
        cyl("CradleBore", r="th_bore_r", base=(0, "hub_t", 0), h="knee_motor_face_y - hub_t + 1 mm"),
        # lead windows (cut along +X from the rear: one -X setup reaches both)
        C("sketch.create", plane="YZ", offset="-th_head_r - 6 mm", name="LeadWindowSketch"),
        C("sketch.rectangle.rounded", p0=["knee_motor_back_y", "th_win_z0"],
          p1=["knee_motor_back_y + th_win_h", "th_win_z1"], radius="3 mm"),
        C("sketch.rectangle.rounded", p0=["knee_motor_back_y", "-th_win_z1"],
          p1=["knee_motor_back_y + th_win_h", "-th_win_z0"], radius="3 mm"),
        C("sketch.finish"),
        C("solid.extrude", distance="th_head_r - 4 mm", operation="cut", name="LeadWindows"),
        # hub screws
        cyl("HubHole", d="m4_clear", base=("output_bc_r", "-1 mm", 0), h="hub_t + 2 mm"),
        cyl("HubCbore", d="8.5 mm", base=("output_bc_r", "th_cb_seat", 0), h="hub_t - th_cb_seat + 1 mm"),
        C("solid.pattern.circular", features=["HubHole", "HubCbore"], axis="Y", count=6, name="HubScrews"),
        cyl("CentreHole", d="10 mm", base=(0, "-1 mm", 0), h="hub_t + 2 mm"),
        # clamp sleeve bores and knee hole
        cyl("ClampBore1", d="th_sleeve_d", base=("th_cl_x", "cheek_in_y0 - 1 mm", "th_cl1_z"),
            h="cheek_out_y0 - cheek_in_y0 + 2 mm"),
        cyl("ClampBore2", d="th_sleeve_d", base=("th_cl_x", "cheek_in_y0 - 1 mm", "th_cl2_z"),
            h="cheek_out_y0 - cheek_in_y0 + 2 mm"),
        cyl("KneeHole", d="th_knee_hole_d", base=("th_knee_x", "cheek_in_y0 - 1 mm", "knee_z"),
            h="cheek_in_y1 - cheek_in_y0 + 2 mm"),
        C("material.assign", bodies=["ThighInner"], material="PLA"),
        C("appearance.assign", bodies=["ThighInner"], color="#e9e2d0"),
    ]
    meta = {"bodies": ["ThighInner"], "mirror_y": True,
            "material": "PETG-CF print first (PLA stand-in), 6061 CNC later",
            "process": "FDM print hub face (y = 0) down, supports under the web annulus and the cheek; or CNC",
            "setups": ("+Y: cradle bore, bore floor, hub counterbores (long reach inside the bore), cheek top face, "
                       "spine and clamp bosses, sleeve bores, knee hole. "
                       "-Y: hub face, web underside (y 6.8), cheek underside (y 46), hub holes, centre hole. "
                       "-X (side): both lead windows, end mill along +X through the rear wall. "
                       "Outline profile from +Y or -Y.")}
    return {"meta": meta, "commands": cmds}


# ---- knee_stator_ring --------------------------------------------------------------
def stator_ring():
    cmds = [
        cyl("Ring", r="th_ring_r", base=(0, "knee_motor_face_y", 0), h="stator_ring_t", op="new", body="KneeStatorRing"),
        cyl("RingBore", d="58 mm", base=(0, "knee_motor_face_y - 1 mm", 0), h="stator_ring_t + 2 mm"),
        cyl("RingHole", d="m3_clear", base=("stator_bc_r * cos(20 deg)", "knee_motor_face_y - 1 mm",
                                            "stator_bc_r * sin(20 deg)"), h="stator_ring_t + 2 mm"),
        C("solid.pattern.circular", features=["RingHole"], axis="Y", count=9, name="RingHoles"),
        C("material.assign", bodies=["KneeStatorRing"], material="Aluminum"),
        C("appearance.assign", bodies=["KneeStatorRing"], color="#9a9b98"),
    ]
    cmds = [P("th_ring_r", "44 mm", comment="ring OD radius (= cradle OD)")] + cmds
    meta = {"bodies": ["KneeStatorRing"], "mirror_y": False,
            "material": "6061 aluminium sheet 4 mm",
            "process": "laser or waterjet cut from 4 mm sheet; flat, no machining",
            "setups": "Sheet profile only (cut normal to the sheet, Y). No mirrored copy: symmetric part."}
    return {"meta": meta, "commands": cmds}


# ---- thigh_outer -----------------------------------------------------------------
STATOR_BOSS_ANGLES = [20, 60, -60, -20]


def thigh_outer():
    cmds = OUTLINE_PARAMS + [
        P("th_sboss_r", "5 mm", comment="stator-screw boss radius"),
        P("th_sboss_y0", "knee_motor_face_y + stator_ring_t", comment="boss end face, on the stator ring"),
    ]
    cmds += outline_cmds("OuterPlateSketch", "cheek_out_y0")
    cmds += [
        C("solid.extrude", distance="cheek_out_y1 - cheek_out_y0", operation="new", body_name="ThighOuter",
          name="OuterPlate"),
        C("solid.fillet", edges=[[0, 96, 44]], radius="1.5 mm", name="OuterEdgeRound"),
    ]
    for i, a in enumerate(STATOR_BOSS_ANGLES, 1):
        cmds.append(cyl(f"StatorBoss{i}", r="th_sboss_r",
                        base=(f"stator_bc_r * cos({a} deg)", "th_sboss_y0", f"stator_bc_r * sin({a} deg)"),
                        h="cheek_out_y0 - th_sboss_y0 + 1 mm", op="join"))
    for i, a in enumerate(STATOR_BOSS_ANGLES, 1):
        cmds.append(cyl(f"StatorHole{i}", d="m3_clear",
                        base=(f"stator_bc_r * cos({a} deg)", "th_sboss_y0 - 1 mm", f"stator_bc_r * sin({a} deg)"),
                        h="cheek_out_y1 - th_sboss_y0 + 2 mm"))
        cmds.append(cyl(f"StatorCbore{i}", d="6.5 mm",
                        base=(f"stator_bc_r * cos({a} deg)", "cheek_out_y1 - 3.4 mm", f"stator_bc_r * sin({a} deg)"),
                        h="4.4 mm"))
    for i, z in enumerate(["th_cl1_z", "th_cl2_z"], 1):
        cmds.append(cyl(f"ClampHole{i}", d="m4_clear", base=("th_cl_x", "cheek_out_y0 - 1 mm", z),
                        h="cheek_out_y1 - cheek_out_y0 + 2 mm"))
        cmds.append(cyl(f"ClampCbore{i}", d="8.5 mm", base=("th_cl_x", "cheek_out_y1 - 4.4 mm", z), h="5.4 mm"))
    cmds += [
        cyl("KneeHole", d="th_knee_hole_d", base=("th_knee_x", "cheek_out_y0 - 1 mm", "knee_z"),
            h="cheek_out_y1 - cheek_out_y0 + 2 mm"),
        C("material.assign", bodies=["ThighOuter"], material="PLA"),
        C("appearance.assign", bodies=["ThighOuter"], color="#c4622d"),
    ]
    meta = {"bodies": ["ThighOuter"], "mirror_y": True,
            "material": "PETG-CF print first (PLA stand-in), 6061 CNC later",
            "process": "FDM print outer face (y = 96) down, bosses upward, no supports",
            "setups": ("-Y: inner face, the four stator bosses (open pocketing round them), M3 and M4 holes. "
                       "+Y: outer face, M3 and M4 head counterbores, edge round, knee hole. "
                       "Outline profile from either side.")}
    return {"meta": meta, "commands": cmds}


if __name__ == "__main__":
    for name, fn in [("thigh_inner", thigh_inner), ("knee_stator_ring", stator_ring), ("thigh_outer", thigh_outer)]:
        (ROOT / "parts" / f"{name}.json").write_text(json.dumps(fn(), indent=1) + "\n")
        print("wrote", name)
    d = numeric(N)
    for k in ["f1", "T1h", "T1c", "V1", "V2", "T2c", "T2k", "KF", "F2", "fc_z"]:
        print(k, d[k])
