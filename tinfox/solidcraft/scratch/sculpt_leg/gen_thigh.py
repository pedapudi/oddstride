import math
#!/usr/bin/env python3
"""Generate the thigh part scripts (parts/thigh_inner.json, knee_stator_ring.json,
thigh_outer.json). Scratch generator; the JSON files it writes are the source of truth."""
import json, math, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "parts"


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
    P("th_cl_ro", "8.5 mm", comment="outline radius about each clamp axis (8.5: room for the R6 rim round beside the M4 counterbore)"),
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
N = dict(head_r=44, knee_r=16, fil_r=30, cl_x=-40.5, cl1_z=-66, cl2_dz=45, cl_ro=8.5, knee_z=-170)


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


# ---- shared stack parameters (thigh inner, ring and outer) -------------------------
STACK_PARAMS = [
    P("th_gap", "0.3 mm", comment="axial float: motor back above the cradle floor, ring above the rim, spine top below the plate"),
    P("th_rim_y", "knee_motor_face_y - th_gap", comment="cradle rim top, 0.3 below the stator ring"),
    P("th_collar_y1", "knee_motor_face_y + stator_ring_t - th_gap", comment="top of the inner collar and rear wall"),
    P("th_collar_ri", "th_head_r - 3 mm", comment="collar inner radius (3 mm wall)"),
    P("th_ring_r", "th_collar_ri - 0.4 mm", comment="stator ring OD radius between the lugs"),
    P("th_lug_ro", "th_head_r - 0.2 mm", comment="ring lug outer radius (0.2 inside the cradle OD)"),
    P("th_lug_w", "12 mm", comment="ring lug width"),
    P("th_notch_w", "th_lug_w + 0.4 mm", comment="collar notch width"),
    P("th_reveal", "0.8 mm", comment="reveal between the inner collar and the outer skirt"),
]
LUG_ANGLES = [0, 120, 240]


# ---- thigh_inner -----------------------------------------------------------------
def thigh_inner():
    cmds = OUTLINE_PARAMS + STACK_PARAMS + [
        P("th_bore_r", "motor_r + 0.35 mm", comment="knee-motor cradle bore radius"),
        P("th_web_y0", "cup_flange_t + 0.8 mm", comment="thigh material outside hub_r starts here"),
        P("th_cb_seat", "5.5 mm", comment="hub screw seat thickness (y 0 .. seat)"),
        P("th_boss_r", "6.5 mm", comment="clamp boss radius on the spine"),
        P("th_sleeve_d", "sleeve_od + 0.1 mm"),
        P("th_sp_t", "6 mm", comment="spine wall thickness"),
        P("th_sp_z0", "-45 mm", comment="spine top"),
        P("th_sp_y1", "cheek_out_y0 - th_gap", comment="spine top face, 0.3 below the outer plate (sleeves carry the clamp)"),
        P("th_sp_xo", "th_cl_x - th_cl_ro", comment="spine outer face, flush with the outline"),
        P("th_sp_xt", "th_head_r * th_n1x + (th_cl_x + th_cl_ro * th_n1x - th_head_r * th_n1x)"
                      " * (th_sp_z0 - th_head_r * th_n1z) / (th_cl1_z + th_cl_ro * th_n1z - th_head_r * th_n1z)"),
        P("th_port_w", "20 mm", comment="port width: 10 deg connector spread (L/R clocking) + D7 stub + 2 x 1.5"),
        P("th_port_h", "16.3 mm", comment="port height along y from the cradle floor: connector y 12..24.4 + stub"),
        P("th_blend_r", "6 mm", comment="cradle-to-cheek blend (keeps r <= 50 below y 46: roll retainer at r 52.45)"),
        # hub and web
        cyl("Hub", r="hub_r", base=(0, 0, 0), h="hub_t", op="new", body="ThighInner"),
        cyl("WebWall", r="th_head_r", base=(0, "th_web_y0", 0), h="cheek_in_y0 - th_web_y0", op="join"),
    ]
    cmds += outline_cmds("InnerCheekSketch", "cheek_in_y0")
    cmds += [
        C("solid.extrude", distance="cheek_in_y1 - cheek_in_y0", operation="join", name="InnerCheek"),
        cyl("UpperWall", r="th_head_r", base=(0, "cheek_in_y1", 0), h="th_rim_y - cheek_in_y1", op="join"),
        # collar above the rim: a 3 mm ring that takes the stator-ring lugs
        C("sketch.create", plane="XZ", offset="th_rim_y", name="CollarSketch"),
        C("sketch.circle.center", center=[0, 0], radius="th_head_r"),
        C("sketch.circle.center", center=[0, 0], radius="th_collar_ri"),
        C("sketch.finish"),
        C("solid.extrude", distance="th_collar_y1 - th_rim_y", operation="join", name="Collar"),
        # rear wall: closes the rear line from the head down to the spine, up to the collar top
        C("sketch.create", plane="XZ", offset="cheek_in_y1", name="RearWallSketch"),
        C("sketch.line", points=[["th_head_r * th_n1x", "-(th_head_r * th_n1z)"], ["th_sp_xt", "-th_sp_z0"],
                                 ["th_sp_xt + th_sp_t", "-th_sp_z0"],
                                 ["th_collar_ri * th_n1x", "-(th_collar_ri * th_n1z)"]], closed=True),
        C("sketch.finish"),
        C("solid.extrude", distance="th_collar_y1 - cheek_in_y1", operation="join", name="RearWall"),
        # spine
        C("sketch.create", plane="XZ", offset="cheek_in_y1", name="SpineSketch"),
        C("sketch.line", points=[["th_sp_xt", "-th_sp_z0"], ["th_sp_xo", "-th_cl1_z"], ["th_sp_xo", "-th_cl2_z"],
                                 ["th_sp_xo + th_sp_t", "-th_cl2_z"], ["th_sp_xo + th_sp_t", "-th_cl1_z"],
                                 ["th_sp_xt + th_sp_t", "-th_sp_z0"]], closed=True),
        C("sketch.finish"),
        C("solid.extrude", distance="th_sp_y1 - cheek_in_y1", operation="join", name="Spine"),
        cyl("ClampBoss1", r="th_boss_r", base=("th_cl_x", "cheek_in_y1 - 1 mm", "th_cl1_z"),
            h="th_sp_y1 - cheek_in_y1 + 1 mm", op="join"),
        cyl("ClampBoss2", r="th_boss_r", base=("th_cl_x", "cheek_in_y1 - 1 mm", "th_cl2_z"),
            h="th_sp_y1 - cheek_in_y1 + 1 mm", op="join"),
        # R4 inside corners where the spine meets the bosses (Ø8 cutter from +Y)
        C("solid.fillet", edges=[[-42.5, 71, -59.82], [-42.5, 71, -72.18], [-42.5, 71, -118.82]], radius="4 mm",
          tangent_chain=False, name="SpineBossRounds"),
        # cradle bore: floor 0.3 below the motor back (the motor hangs on the ring and the outer bosses)
        cyl("CradleBore", r="th_bore_r", base=(0, "hub_t - th_gap", 0), h="knee_motor_face_y - hub_t + th_gap + 1 mm"),
        # lug notches in the collar, open to +Y (end mill from +Y, straight through the collar)
        C("sketch.create", plane="XZ", offset="th_rim_y", name="NotchSketch"),
        C("sketch.line", points=[["th_collar_ri - 2 mm", "-th_notch_w/2"], ["th_head_r + 2 mm", "-th_notch_w/2"],
                                 ["th_head_r + 2 mm", "th_notch_w/2"], ["th_collar_ri - 2 mm", "th_notch_w/2"]], closed=True),
        C("sketch.finish"),
        C("solid.extrude", distance="th_collar_y1 - th_rim_y + 1 mm", operation="cut", name="LugNotch"),
        C("solid.pattern.circular", features=["LugNotch"], axis="Y", count=3, name="LugNotches"),
        # cable ports: one radial port per knee-motor connector. With the motor clocked +200 deg about its own axis
        # (left leg) / +80 deg (right leg), the connectors sit at 115/295 deg (left) and 125/305 deg (right),
        # measured from +X toward +Z; one 20 mm port centred on 120/300 serves both mirrored thighs. Each port is a
        # rounded rectangle cut radially through the cradle wall (end mill along the port axis).
    ]
    for k, deg in enumerate((PORT_A, PORT_A + 180)):
        ca, sa = round(math.cos(math.radians(deg)), 9), round(math.sin(math.radians(deg)), 9)
        cmds += [
            C("sketch.create", plane={"origin": [f"(th_head_r + 2 mm) * {ca}", 0, f"(th_head_r + 2 mm) * {sa}"],
                                      "x_dir": [-sa, 0, ca], "y_dir": [0, 1, 0]},
              name=f"CablePort{k}Sketch"),
            C("sketch.rectangle.rounded", p0=["-th_port_w/2", "hub_t - th_gap"],
              p1=["th_port_w/2", "hub_t - th_gap + th_port_h"], radius="3 mm"),
            C("sketch.finish"),
            C("solid.extrude", distance="th_head_r + 2 mm - th_bore_r + 1 mm", operation="cut", name=f"CablePort{k}"),
        ]
    cmds += [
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
        # one flowing body: R6 blend where the cradle cylinder meets the cheek underside (tangent chain,
        # dies out at the two tangent points of the outline)
        C("solid.fillet", edges=[[0, 46, -44]], radius="th_blend_r", name="CradleBlend"),
        C("solid.fillet", edges=[[0, 46, -186]], radius="3 mm", name="CheekEdge"),   # soft underside perimeter
        C("solid.fillet", edges=[[-49, 87.7, -90]], radius="3 mm", name="SpineEdge"),   # rear spine top edge, tangent chain
        C("material.assign", bodies=["ThighInner"], material="PLA"),
        C("appearance.assign", bodies=["ThighInner"], color="#c4622d"),
    ]
    meta = {"bodies": ["ThighInner"], "mirror_y": True,
            "material": "PETG-CF print first (PLA stand-in), 6061 CNC later",
            "process": "FDM print hub face (y = 0) down; supports under the web annulus, the cheek and the R6 blend",
            "setups": ("+Y: cradle bore and floor, hub counterbores (long reach inside the bore), collar top and the three lug "
                       "notches (open slots, end mill from +Y), cheek top face, rear wall, spine and clamp bosses with R4 roots, "
                       "sleeve bores, knee hole. "
                       "-Y: hub face, web underside (y 6.8), cheek underside (y 46), R6 cradle blend (ball end mill from -Y: "
                       "the blend faces -Y and outward, no overhang), hub holes, centre hole. "
                       "Port axis (radial at 120/300 deg, two opposite setups): the two cable ports, end mill along the port axis through the cradle wall. "
                       "Outline profile from +Y or -Y.")}
    return {"meta": meta, "commands": cmds}


PORT_A = 120   # cable port centre angle (deg, from +X toward +Z); the second port is at +180


# ---- knee_stator_ring --------------------------------------------------------------
RING_HOLE_ANGLES = [20, 60, 100, 260, 300, 340]   # 140, 180, 220 removed: their screw heads would hit the crank fork


def stator_ring():
    cmds = OUTLINE_PARAMS[:1] + STACK_PARAMS + [
        cyl("Ring", r="th_ring_r", base=(0, "knee_motor_face_y", 0), h="stator_ring_t", op="new", body="KneeStatorRing"),
        C("solid.box", length="th_lug_ro - th_ring_r + 1 mm", width="stator_ring_t", height="th_lug_w",
          center=["(th_lug_ro + th_ring_r - 1 mm)/2", "knee_motor_face_y + stator_ring_t/2", "0 mm"],
          operation="join", name="Lug"),
        C("solid.pattern.circular", features=["Lug"], axis="Y", count=3, name="Lugs"),
        cyl("RingBore", d="58 mm", base=(0, "knee_motor_face_y - 1 mm", 0), h="stator_ring_t + 2 mm"),
    ]
    for a in RING_HOLE_ANGLES:
        cmds.append(cyl(f"RingHole{a}", d="m3_clear", base=(f"stator_bc_r * cos({a} deg)", "knee_motor_face_y - 1 mm",
                                                           f"stator_bc_r * sin({a} deg)"), h="stator_ring_t + 2 mm"))
    cmds += [
        C("material.assign", bodies=["KneeStatorRing"], material="Aluminum"),
        C("appearance.assign", bodies=["KneeStatorRing"], color="#9a9b98"),
    ]
    meta = {"bodies": ["KneeStatorRing"], "mirror_y": False,
            "material": "6061 aluminium sheet 4 mm",
            "process": "laser or waterjet cut from 4 mm sheet; flat, no machining",
            "setups": ("Sheet profile only (cut normal to the sheet, Y). Three radial lugs at 0/120/240 deg key the ring "
                       "into the cradle collar notches (knee reaction torque). Six M3 holes: 20, 60, 300, 340 deg (long "
                       "screws through the outer shell bosses) and 100, 260 deg (M3 x 8 through the ring only). "
                       "No mirrored copy: symmetric about z = 0, the right leg uses it turned about X.")}
    return {"meta": meta, "commands": cmds}


# ---- thigh_outer -----------------------------------------------------------------
STATOR_BOSS_ANGLES = [20, 60, -60, -20]


# ---- thigh_outer full teardrop outline -------------------------------------------------
TEARDROP_PARAMS = [
    P("to_lobe_r", "20 mm", comment="knee lobe radius of the outer shell"),
    P("to_nfz", "(th_head_r - to_lobe_r) / knee_z", unit="", comment="front tangent normal (head circle -> knee lobe)"),
    P("to_nfx", "sqrt(1 - to_nfz^2)", unit=""),
    P("to_a3", "(to_lobe_r - th_cl_ro) / th_l2", unit=""),
    P("to_b3", "sqrt(1 - to_a3^2)", unit=""),
    P("to_n3x", "(to_a3 * th_cl_x - to_b3 * th_cl2_dz) / th_l2", unit=""),
    P("to_n3z", "(to_a3 * th_cl2_dz + to_b3 * th_cl_x) / th_l2", unit=""),
]


def teardrop_cmds(sketch_name, offset_expr, finish=True):
    """Outer shell outline: head circle, the shared rear line round the clamp bosses, an R20 knee lobe and a straight
    front tangent from the head circle to the lobe (no concave notch)."""
    d = numeric(N); lr = 20.0
    nfz = (d["head_r"] - lr) / d["knee_z"]; nfx = math.sqrt(1 - nfz * nfz)
    l2 = math.hypot(d["cl_x"], d["cl2_dz"]); a3 = (lr - d["cl_ro"]) / l2; b3 = math.sqrt(1 - a3 * a3)
    n3 = ((a3 * d["cl_x"] - b3 * d["cl2_dz"]) / l2, (a3 * d["cl2_dz"] + b3 * d["cl_x"]) / l2)
    pts = [
        ("FTh", "th_head_r * to_nfx", "th_head_r * to_nfz", (d["head_r"] * nfx, d["head_r"] * nfz)),
        ("T1h", "th_head_r * th_n1x", "th_head_r * th_n1z", d["T1h"]),
        ("T1c", "th_cl_x + th_cl_ro * th_n1x", "th_cl1_z + th_cl_ro * th_n1z", d["T1c"]),
        ("V1", "th_cl_x - th_cl_ro", "th_cl1_z", d["V1"]),
        ("V2", "th_cl_x - th_cl_ro", "th_cl2_z", d["V2"]),
        ("T3c", "th_cl_x + th_cl_ro * to_n3x", "th_cl2_z + th_cl_ro * to_n3z",
         (d["cl_x"] + d["cl_ro"] * n3[0], d["cl2_z"] + d["cl_ro"] * n3[1])),
        ("T3k", "to_lobe_r * to_n3x", "knee_z + to_lobe_r * to_n3z", (lr * n3[0], d["knee_z"] + lr * n3[1])),
        ("FTk", "to_lobe_r * to_nfx", "knee_z + to_lobe_r * to_nfz", (lr * nfx, d["knee_z"] + lr * nfz)),
        ("C1", "th_cl_x", "th_cl1_z", (d["cl_x"], d["cl1_z"])),
        ("C2", "th_cl_x", "th_cl2_z", (d["cl_x"], d["cl2_z"])),
        ("K", "th_knee_x", "knee_z", (0, d["knee_z"])),
    ]
    ids = {lab: f"p{i + 1}" for i, (lab, *_r) in enumerate(pts)}
    num = {lab: v for lab, _x, _z, v in pts}; num["O"] = (0, 0)
    cmds = [C("sketch.create", plane="XZ", offset=offset_expr, name=sketch_name)]
    for lab, x, z, _v in pts:
        cmds.append(C("sketch.point", point=[x, f"-({z})"]))

    def arc(center, s_, e, through):
        cw = ccw_flag(num[center], num[s_], num[e], through)
        cen = "origin" if center == "O" else ids[center]
        return C("sketch.arc.center_point", center=cen, start=ids[s_], end=ids[e], clockwise=cw)

    def bulge(center, a, b):
        m = ((num[a][0] + num[b][0]) / 2, (num[a][1] + num[b][1]) / 2); c = num[center]
        v = (m[0] - c[0], m[1] - c[1]); L = math.hypot(*v); r = math.hypot(num[a][0] - c[0], num[a][1] - c[1])
        return (c[0] + v[0] / L * r, c[1] + v[1] / L * r)

    cmds += [
        arc("O", "FTh", "T1h", (0, 44)),
        C("sketch.line", points=[ids["T1h"], ids["T1c"]]),
        arc("C1", "T1c", "V1", bulge("C1", "T1c", "V1")),
        C("sketch.line", points=[ids["V1"], ids["V2"]]),
        arc("C2", "V2", "T3c", bulge("C2", "V2", "T3c")),
        C("sketch.line", points=[ids["T3c"], ids["T3k"]]),
        arc("K", "T3k", "FTk", (0, d["knee_z"] - lr)),
        C("sketch.line", points=[ids["FTk"], ids["FTh"]]),
    ]
    if finish:
        cmds.append(C("sketch.finish"))
    return cmds


def crown_tool(targets, drop="0 mm", tag=""):
    """Crown: a body of revolution about an axis parallel to Z (the thigh line) at y = to_ax_y (cross radius 450).
    Its profile in the plane x = to_cx is an R to_r_up arc whose top is over the motor axis (z = 0), running
    tangent into a straight line that falls to_fall over 170 mm toward the knee: a ring torus cap and a cone.
    (A first version used a second long arc instead of the line; with arc radii larger than the cross radius
    the tori are spindle tori, and an inserted copy of the filleted part then fails face certification.)
    `drop` gives the same profile offset inward: the ceiling of the underside pockets."""
    r = f"(to_r_up - {drop})"
    cy = "(to_cy - to_r_up)"
    return [
        C("sketch.create", plane="YZ", offset="to_cx", name=f"Crown{tag}Sketch"),
        C("sketch.line", points=[["0 mm", "to_z_dn"], ["0 mm", "to_z_up"], [f"{cy} + sqrt({r}^2 - to_z_up^2)", "to_z_up"]]),
        C("sketch.arc.center_point", center=[cy, "0 mm"], start="l2.end",
          end=[f"{cy} + {r}*to_k", f"-to_s*{r}*to_k"], clockwise=True),
        C("sketch.line", points=["a1.end", [f"{cy} + {r}*to_k + to_s*(to_z_dn + to_s*{r}*to_k)", "to_z_dn"], "l1.start"]),
        C("sketch.finish"),
        C("solid.revolve", sketch=f"Crown{tag}Sketch", axis={"origin": ["to_cx", "to_ax_y", 0], "dir": [0, 0, 1]},
          operation="intersect", targets=targets, name=f"Crown{tag}"),
    ]


def thigh_outer():
    cmds = OUTLINE_PARAMS + STACK_PARAMS + TEARDROP_PARAMS + [
        P("th_sboss_r", "6 mm", comment="stator-screw boss radius (2.75 wall round the M3 counterbore)"),
        P("th_sboss_y0", "knee_motor_face_y + stator_ring_t", comment="boss end face, clamps the stator ring"),
        P("to_skirt_y0", "th_collar_y1 + th_reveal", comment="skirt bottom edge"),
        P("to_skirt_t", "3 mm", comment="skirt wall"),
        P("to_cy", "cheek_out_y1 + 5 mm", comment="crown height over the motor axis (101)"),
        P("to_cx", "0 mm", comment="crown axis x (the thigh line)"),
        P("to_ax_y", "to_cy - 450 mm", comment="crown axis y: cross radius 450 (2.2 fall at the head sides)"),
        P("to_r_up", "220 mm", comment="cap arc radius over the motor axis (4.4 fall at the top of the head)"),
        P("to_fall", "4 mm", comment="fall of the cone toward the knee per 170 mm"),
        P("to_s", "to_fall / 170 mm", unit="", comment="cone slope"),
        P("to_k", "1 / sqrt(1 + to_s^2)", unit=""),
        P("to_z_up", "th_head_r + 20 mm"),
        P("to_z_dn", "knee_z - 40 mm"),
        P("to_rim_r", "6 mm", comment="perimeter round of the crowned face"),
        P("to_m3_seat", "cheek_out_y1 - 3.4 mm", comment="M3 x 40 head seat (unchanged)"),
        P("to_m4_seat", "cheek_out_y1 - 4.4 mm", comment="M4 clamp head seat (unchanged)"),
        P("to_knee_seat", "cheek_out_y1 - 0.5 mm", comment="M8 knee bolt spot face"),
        P("to_open_zr", "-45 mm + th_reveal", comment="rear end of the skirt, above the inner spine top"),
        P("to_wall", "4 mm", comment="crown wall over the underside pockets"),
        P("to_pk_in", "6.5 mm", comment="pocket inset from the outline (keeps the R6 rim solid)"),
        P("to_pk_xr", "th_cl_x + 7.5 mm", comment="pocket rear edge: 7.5 from the clamp axes"),
        P("to_pk_xf", "th_knee_r - to_pk_in", comment="(old pocket front edge, unused)"),
        P("to_pk_z0", "-25 mm", comment="lower pocket top (overlaps the head pocket)"),
        P("to_pk_z1", "knee_z + 18 mm", comment="lower pocket bottom: 7 mm wall round the R11 knee island"),
        P("to_pk_xd", "-24 mm", comment="lower pocket bottom-rear corner x (6.5 inside the rear outline)"),
        P("to_pk_ze", "th_cl2_z - 15 mm", comment="lower pocket rear corner z"),
        P("to_pk_xf0", "(th_head_r - to_pk_in - to_nfz * to_pk_z0) / to_nfx", comment="pocket front edge at its top"),
        P("to_pk_xf1", "(th_head_r - to_pk_in - to_nfz * to_pk_z1) / to_nfx", comment="pocket front edge at its bottom"),
    ]
    # shell blank: outline from the skirt bottom to above the crown
    cmds += teardrop_cmds("OuterSketch", "to_skirt_y0")
    cmds += [C("solid.extrude", distance="to_cy + 3 mm - to_skirt_y0", operation="new", body_name="ThighOuter",
               name="OuterBlank")]
    cmds += crown_tool(["ThighOuter"])
    cmds += [C("solid.fillet", edges=[[0, 96.557, 44]], radius="to_rim_r", name="RimRound")]
    # cavity: everything 3 mm inside the outline, up to the plate underside (y 88)
    cmds += outline_cmds("CavitySketch", "to_skirt_y0 - 1 mm")[:-1]
    cmds += [
        C("sketch.offset", curves=["a1"], distance="to_skirt_t", side=[0, 0]),
        C("sketch.finish"),
        C("solid.extrude", sketch="CavitySketch", profiles=[{"point": [0, 0]}], distance="cheek_out_y0 - to_skirt_y0 + 1 mm",
          operation="cut", name="Cavity"),
        # open the skirt below the head: front from the outline tangent point F1, rear from z -44.2 down
        C("sketch.create", plane="XZ", offset="to_skirt_y0 - 1 mm", name="OpenSketch"),
        C("sketch.line", points=[["th_f1_x + 40 mm", "-th_f1_z"], ["th_f1_x", "-th_f1_z"], ["th_cl_x - 40 mm", "-to_open_zr"],
                                 ["th_cl_x - 40 mm", "-(knee_z - 40 mm)"], ["th_f1_x + 40 mm", "-(knee_z - 40 mm)"]],
          closed=True),
        C("sketch.finish"),
        C("solid.extrude", distance="cheek_out_y0 - to_skirt_y0 + 1 mm", operation="cut", name="FrontOpen"),
    ]
    # the teardrop's extension beyond the shared outline is a canopy above y 88 only: below it the folded shin,
    # foot and linkage pass
    cmds += teardrop_cmds("ExtSketch", "to_skirt_y0 - 1 mm")
    cmds += [C("solid.extrude", distance="cheek_out_y0 - to_skirt_y0 + 1 mm", operation="new", body_name="ExtTool",
               name="ExtBlank")]
    cmds += outline_cmds("ExtKeepSketch", "to_skirt_y0 - 2 mm")
    cmds += [C("solid.extrude", distance="cheek_out_y0 - to_skirt_y0 + 3 mm", operation="cut", targets=["ExtTool"],
               name="ExtKeepOutline"),
             C("solid.cylinder", radius="th_head_r", height="cheek_out_y0 - to_skirt_y0 + 3 mm",
               base=[0, "to_skirt_y0 - 2 mm", 0], axis="Y", operation="cut", targets=["ExtTool"], name="ExtKeepHead"),
             C("solid.combine", target="ThighOuter", tools=["ExtTool"], operation="cut", name="ExtOpen"),
    ]
    cmds += [
        # underside pockets above y 88, 4 mm under the crown: the plate becomes a crowned shell
        C("sketch.create", plane="XZ", offset="cheek_out_y0", name="PocketHeadSketch"),
        C("sketch.circle.center", center=[0, 0], radius="th_head_r - to_pk_in"),
        C("sketch.finish"),
        C("solid.extrude", distance="to_cy + 2 mm - cheek_out_y0", operation="new", body_name="PocketTool", name="PocketHead"),
        C("sketch.create", plane="XZ", offset="cheek_out_y0", name="PocketLowSketch"),
        C("sketch.line", points=[["to_pk_xr", "-to_pk_z0"], ["to_pk_xf0", "-to_pk_z0"], ["to_pk_xf1", "-to_pk_z1"],
                                 ["to_pk_xd", "-to_pk_z1"], ["to_pk_xr", "-to_pk_ze"]], closed=True),
        C("sketch.fillet", points=["l1.end", "l2.end", "l3.end", "l4.end", "l5.end"], radius="5 mm"),
        C("sketch.finish"),
        C("solid.extrude", distance="to_cy + 2 mm - cheek_out_y0", operation="join", targets=["PocketTool"],
          name="PocketLow"),
    ]
    cmds += crown_tool(["PocketTool"], drop="to_wall", tag="Inner")
    for i, a in enumerate(STATOR_BOSS_ANGLES, 1):     # the bosses stay solid up into the crown wall
        cmds.append(C("solid.cylinder", radius="th_sboss_r", height="to_cy - cheek_out_y0 + 5 mm",
                      base=[f"stator_bc_r * cos({a} deg)", "cheek_out_y0 - 1 mm", f"stator_bc_r * sin({a} deg)"],
                      axis="Y", operation="cut", targets=["PocketTool"], name=f"PocketBossKeep{i}"))
    cmds += [
        C("solid.combine", target="ThighOuter", tools=["PocketTool"], operation="cut", name="Pockets"),
    ]
    for i, a in enumerate(STATOR_BOSS_ANGLES, 1):
        cmds.append(cyl(f"StatorBoss{i}", r="th_sboss_r",
                        base=(f"stator_bc_r * cos({a} deg)", "th_sboss_y0", f"stator_bc_r * sin({a} deg)"),
                        h="cheek_out_y0 - th_sboss_y0 + 1 mm", op="join"))
    for i, a in enumerate(STATOR_BOSS_ANGLES, 1):
        cmds.append(cyl(f"StatorHole{i}", d="m3_clear",
                        base=(f"stator_bc_r * cos({a} deg)", "th_sboss_y0 - 1 mm", f"stator_bc_r * sin({a} deg)"),
                        h="to_m3_seat - th_sboss_y0 + 2 mm"))
        cmds.append(cyl(f"StatorCbore{i}", d="6.5 mm",
                        base=(f"stator_bc_r * cos({a} deg)", "to_m3_seat", f"stator_bc_r * sin({a} deg)"),
                        h="to_cy - to_m3_seat + 2 mm"))
    for i, z in enumerate(["th_cl1_z", "th_cl2_z"], 1):
        cmds.append(cyl(f"ClampHole{i}", d="m4_clear", base=("th_cl_x", "cheek_out_y0 - 1 mm", z),
                        h="to_m4_seat - cheek_out_y0 + 2 mm"))
        cmds.append(cyl(f"ClampCbore{i}", d="8.5 mm", base=("th_cl_x", "to_m4_seat", z), h="to_cy - to_m4_seat + 2 mm"))
    cmds += [
        cyl("KneeHole", d="th_knee_hole_d", base=("th_knee_x", "cheek_out_y0 - 1 mm", "knee_z"),
            h="to_knee_seat - cheek_out_y0 + 2 mm"),
        cyl("KneeSpotFace", d="17 mm", base=("th_knee_x", "to_knee_seat", "knee_z"), h="to_cy - to_knee_seat + 2 mm"),
        C("material.assign", bodies=["ThighOuter"], material="PLA"),
        C("appearance.assign", bodies=["ThighOuter"], color="#c4622d"),
    ]
    meta = {"bodies": ["ThighOuter"], "mirror_y": True,
            "material": "PETG-CF print first (PLA stand-in), 6061 CNC later",
            "process": ("FDM print crown up, standing on the skirt edge and the stator-boss ends (y 61.4 / 61.9); the "
                        "plate underside (y 88) and the 4 mm crown-wall pockets are roofs over the cavity: tree supports "
                        "inside the cavity, removed through the open front below the motor. Walls: skirt 3, crown wall 4, "
                        "thinnest at the boss counterbores 2.75."),
            "setups": ("+Y: crowned face and R6 rim (3-axis ball end mill from +Y; every point of the crown and rim faces +Y "
                       "or outward), M3, M4 counterbores and the knee spot face, through holes. "
                       "-Y: skirt bottom, cavity and plate underside (y 88, open pocket inside a 3 mm skirt, R3+ corners "
                       "follow the outline offset), crown-wall pockets (R5 corners, floors 4 mm under the crown, 3-axis "
                       "ball end mill), stator bosses with their end faces. "
                       "Outline side wall: side of an end mill from +Y or -Y.")}
    return {"meta": meta, "commands": cmds}


if __name__ == "__main__":
    for name, fn in [("thigh_inner", thigh_inner), ("knee_stator_ring", stator_ring), ("thigh_outer", thigh_outer)]:
        OUT.joinpath(f"{name}.json").write_text(json.dumps(fn(), indent=1) + "\n")
        print("wrote", name)
    d = numeric(N)
    for k in ["f1", "T1h", "T1c", "V1", "V2", "T2c", "T2k", "KF", "F2", "fc_z"]:
        print(k, d[k])
