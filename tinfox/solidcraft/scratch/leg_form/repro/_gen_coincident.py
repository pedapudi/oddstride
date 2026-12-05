#!/usr/bin/env python3
"""Thigh envelope generator: writes parts/thigh_inner.json and parts/thigh_outer.json (the JSON files are the source).

Form (both halves build the same solid, then keep their side of the parting plane):
  hub   = revolve about the hip pitch axis: Ø88 barrel from y 6.8 (tangent continuation of the hip cup) to the
          parting rail, then a superellipse dome (n 4.5) to the crown;
  limb  = loft through 12 rounded sections (four superellipse quadrants: crown n 4.5 -> 3.5, inner face n 3)
          whose front/rear extremes trace the side outline taken from the Fusion Leg v46 silhouette;
  knee  = revolve about the knee axis of the last section's profile (R th_knee_r lens drum).
The halves part on one plane through the widest line (rail, y 61.5), with a 0.8 reveal: inner y <= 61.1,
outer y >= 61.9. Hollow: a 3 mm offset loft (plus the dome's offset revolve in the outer half). Below
th_fork_z the band between the cheeks (y 54 .. 88) is open for the shin, rocker horn and pushrod eye."""
import json, math, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from formlib import C, P, f4, mm, section_points, profile_quarter, cyl

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "parts"

# ---- side outline stations: (s = mm below the hip axis at thigh_len 170, front x, rear x, crown exponent) ----
# Front/rear follow the Fusion v46 silhouette (scratch/leg_form/fusion_leg_ref.json), adjusted where this build's
# parts need room: rear >= 3 mm wall + 0.75 mm outside the pushrod stem (x -32.75) down to the fork top, knee
# lens R22.5 (covers the R22 shin hub), hub R44 (the cup seam radius).
# The first section lies just inside the hub drum and the last just inside the knee lens, so the loft leaves
# both revolved bodies across a clean crossing (sections that coincide with a revolved surface make the kernel's
# boolean fail: "the intersection loop is left open across the cut", see repro/).
ST = [(6, 43.0, -43.0, 4.3), (20, 40.6, -44.6, 4.2), (30, 36.4, -45.3, 4.1), (40, 33.0, -45.9, 4.0), (60, 22.0, -47.0, 3.7),
      (80, 9.0, -46.0, 3.5), (100, 0.5, -41.5, 3.5), (110, -1.0, -38.6, 3.5), (125, -0.5, -33.8, 3.5),
      (140, 6.0, -28.8, 3.5), (150, 12.0, -25.8, 3.5), (162, 20.6, -20.6, 3.5)]
N_DN = 3.0; N_HUB = 4.5; N_KNEE = 3.5
L0 = 170.0
RAIL = 61.5; YIN = 46.0; CR_HUB = 99.0; CR_LIMB = 96.0; CR_KNEE = 97.5; WALL = 3.0
BD_DROP = 1.0         # the limb's inboard face rises 1 mm from the hub to the knee (the knee lens stands proud)
HUB_R = 44.0; KNEE_R = 22.5
FORK_S = 110          # fork top (mm below the hip axis at thigh_len 170): stations up to here are hollow
K = 6                 # points per quadrant (24 per section)

PARAMS = [
    P("th_head_r", "44 mm", comment="hub radius about the hip pitch axis (= cup seam radius)"),
    P("th_knee_r", "22.5 mm", comment="knee lens radius"),
    P("th_gap", "0.3 mm", comment="axial float: motor back above the cradle floor, ring above the rim"),
    P("th_rim_y", "knee_motor_face_y - th_gap", comment="cradle rim top, 0.3 below the stator ring"),
    P("th_collar_y1", "knee_motor_face_y + stator_ring_t - th_gap", comment="inner half parting face (collar top)"),
    P("th_collar_ri", "th_head_r - 3 mm", comment="collar inner radius (3 mm wall)"),
    P("th_ring_r", "th_collar_ri - 0.4 mm", comment="stator ring OD radius between the lugs"),
    P("th_lug_ro", "th_head_r - 0.2 mm", comment="ring lug outer radius"),
    P("th_lug_w", "12 mm", comment="ring lug width"),
    P("th_notch_w", "th_lug_w + 0.4 mm", comment="collar notch width"),
    P("th_reveal", "0.8 mm", comment="reveal between the halves"),
    P("to_skirt_y0", "th_collar_y1 + th_reveal", comment="outer half parting face"),
    P("th_rail_y", "th_collar_y1 + th_reveal/2", comment="widest line of every section (parting rail)"),
    P("th_y_in", "cheek_in_y0", comment="inner face of the limb (crown of the inboard side)"),
    P("th_crown_hub", "cheek_out_y1 + 3 mm", comment="outer crown of the hub drum"),
    P("th_crown_limb", "cheek_out_y1", comment="outer crown of the limb (3 below the hub: the hub bulges)"),
    P("th_crown_knee", "cheek_out_y1 + 1.5 mm", comment="outer crown of the knee lens"),
    P("th_bd", "th_rail_y - th_y_in", comment="inner-side section depth"),
    P("th_wall", "3 mm"),
    P("th_fork_z", f"knee_z * {f4(FORK_S / L0)}", comment="fork top: below it the band y 54 .. 88 is open"),
    P("th_web_y0", "cup_flange_t + 0.8 mm", comment="thigh material outside hub_r starts here (cup seam)"),
    # front clamp (the only through clamp; in front of the pushrod, behind the folded shin)
    P("th_cl_x", "3 mm"), P("th_cl_z", f"knee_z * {f4(68 / L0)}"),
    P("th_cl_r", "6.5 mm", comment="clamp column radius (inner half; 2.4 wall round the 7 AF nut pocket)"),
    P("th_cl_ro", "8.5 mm", comment="clamp column radius (outer half; 2.2 wall round the Ø12.6 washer counterbore)"),
    P("th_cl_si", "cheek_in_y0 + 8.5 mm", comment="clamp tube inner end = nut seat (M4 x 40: 1.5 mm past the nut)"),
    P("th_cl_so", "cheek_out_y1 - 7.2 mm", comment="clamp tube outer end = washer seat under the head"),
    P("th_sboss_r", "7.2 mm", comment="stator-screw column radius (2.4 wall round the Ø9.6 washer counterbore)"),
    P("th_m3_seat", "cheek_out_y1 - 9 mm", comment="long M3 washer seat (tube top)"),
]


def bd_drop(s):
    return BD_DROP * (s - ST[0][0]) / (ST[-1][0] - ST[0][0])


def station_sections(prefix, inset=0.0, upto=None, nu_override=None, frm=None):
    """Loft section sketches; inset > 0 gives the cavity (all four semi-axes reduced by inset)."""
    cmds, names = [], []
    for i, (s, xf, xr, nu) in enumerate(ST):
        if upto is not None and s > upto:
            break
        if frm is not None and s < frm:
            continue
        f = s / L0
        xc = (xf + xr) / 2; af = xf - xc - inset; ar = xc - xr - inset
        bu_num = CR_LIMB - RAIL - inset
        bd_num = RAIL - YIN - bd_drop(s) - inset
        bu = "th_crown_limb - th_rail_y" + (f" - {mm(inset)}" if inset else "")
        bd = f"th_bd - {mm(bd_drop(s) + inset)}"
        pts = section_points(xc, af, ar, bu_num, bd_num, nu, N_DN, "th_rail_y", bu, bd, K)
        nm = f"{prefix}{i}"
        z = f"knee_z * {f4(f)}"
        cmds += [C("sketch.create", plane="XY", offset=z, name=nm),
                 C("sketch.spline.fit_point", points=pts, periodic=True),
                 C("sketch.finish")]
        names.append(nm)
    return cmds, names


def hub_revolve(name, body, r_expr, b_expr, a_num, b_num, y0_pts, op="new", targets=None):
    """Revolve about Y: polyline y0_pts (ending at (r, rail)), then the dome quarter to the axis."""
    dome = profile_quarter(r_expr, a_num, b_num, N_HUB, "th_rail_y", b_expr, k=10, up=True)
    top = dome[-1]
    cmds = [C("sketch.create", plane="XY", name=f"{name}Sketch"),
            C("sketch.line", points=[top] + y0_pts + [dome[0]]),
            C("sketch.spline.fit_point", points=dome),
            C("sketch.finish")]
    p = dict(sketch=f"{name}Sketch", axis="Y", angle="360 deg", operation=op, name=name)
    if op == "new":
        p["body_name"] = body
    if targets:
        p["targets"] = targets
    cmds.append(C("solid.revolve", **p))
    return cmds


def knee_revolve(body):
    bu_num = CR_KNEE - RAIL; bd_num = RAIL - YIN
    up = profile_quarter("th_knee_r", KNEE_R, bu_num, N_KNEE, "th_rail_y", "th_crown_knee - th_rail_y", k=8, up=True)
    dn = profile_quarter("th_knee_r", KNEE_R, bd_num, N_DN, "th_rail_y", "th_bd", k=6, up=False)
    pts = list(reversed(dn)) + up[1:]            # (0, y_in) .. (r, rail) .. (0, crown)
    return [C("sketch.create", plane="XY", offset="knee_z", name="KneeLensSketch"),
            C("sketch.spline.fit_point", points=pts),
            C("sketch.line", points=[pts[-1], pts[0]]),
            C("sketch.finish"),
            C("solid.revolve", sketch="KneeLensSketch", axis={"origin": [0, 0, "knee_z"], "dir": [0, 1, 0]},
              angle="360 deg", operation="join", targets=[body], name="KneeLens")]


def form(body):
    cmds = hub_revolve("Hub", body, "th_head_r", "th_crown_hub - th_rail_y", HUB_R, CR_HUB - RAIL,
                       [["0 mm", "0 mm"], ["hub_r", "0 mm"], ["hub_r", "th_web_y0"], ["th_head_r", "th_web_y0"]])
    sc, names = station_sections("Sec")
    cmds += sc
    cmds.append(C("solid.loft", sections=[{"sketch": n} for n in names], operation="join", targets=[body], name="Limb"))
    cmds += knee_revolve(body)
    return cmds


def cavity_loft(body):
    sc, names = station_sections("Cav", inset=WALL, upto=FORK_S)
    return sc + [C("solid.loft", sections=[{"sketch": n} for n in names], operation="new", body_name=body,
                   name="CavityLoft")]


LIP_T, LIP_H, LIP_S0 = 1.5, 2.5, 20     # parting lip: 1.5 thick, 2.5 tall, from 20 mm below the hip axis to the fork


def lip_loft(prefix, inset, body):
    sc, names = station_sections(prefix, inset=inset, upto=FORK_S, frm=LIP_S0)
    return sc + [C("solid.loft", sections=[{"sketch": n} for n in names], operation="new", body_name=body, name=f"{prefix}Loft")]


def slab_keep(body, y0, y1, name):
    """Keep only y0 <= y <= y1 of a tool body (two box cuts)."""
    return [C("solid.box", length="400 mm", width="100 mm", height="500 mm", center=["0 mm", f"({y0}) - 50 mm", "-100 mm"],
              operation="cut", targets=[body], name=f"{name}Lo"),
            C("solid.box", length="400 mm", width="100 mm", height="500 mm", center=["0 mm", f"({y1}) + 50 mm", "-100 mm"],
              operation="cut", targets=[body], name=f"{name}Hi")]


def fork_cut(y0, y1, name):
    return [C("solid.box", length="200 mm", width=f"{y1} - ({y0})", height="th_fork_z - knee_z + 80 mm",
              center=["0 mm", f"(({y0}) + ({y1}))/2", "(th_fork_z + knee_z - 80 mm)/2"], operation="cut",
              name=name)]


PORT_A = 120
_HR = 7.1 / math.sqrt(3)       # 7.1 AF hex pocket (M4 nut 7 AF), flats facing +-x
HEX = [[f"th_cl_x + {mm(_HR * math.cos(math.radians(30 + 60 * k)))}",
        f"-(th_cl_z + {mm(_HR * math.sin(math.radians(30 + 60 * k)))})"] for k in range(6)]
STATOR_BOSS_ANGLES = [20, 60, -60, -20]


def thigh_inner():
    B = "ThighInner"
    cmds = list(PARAMS) + [
        P("th_bore_r", "motor_r + 0.35 mm", comment="knee-motor cradle bore radius"),
        P("th_cb_seat", "5.5 mm", comment="hub screw seat (y 0 .. seat)"),
        P("th_port_w", "20 mm"), P("th_port_h", "16.3 mm"),
    ]
    cmds += form(B)
    cmds += [C("solid.box", length="300 mm", width="100 mm", height="400 mm",
               center=["0 mm", "th_collar_y1 + 50 mm", "-100 mm"], operation="cut", targets=[B], name="InnerSide")]
    cmds += cavity_loft("CavTool")
    cmds += [cyl("CavKeepBarrel", r="th_head_r", base=(0, "-1 mm", 0), h="th_collar_y1 + 2 mm", targets=["CavTool"]),
             cyl("CavKeepClamp", r="th_cl_r", base=("th_cl_x", "th_y_in - 5 mm", "th_cl_z"), h="60 mm", targets=["CavTool"]),
             C("solid.combine", target=B, tools=["CavTool"], operation="cut", name="Cavity")]
    # parting lip: a 1.5 x 2.5 band standing on the inner half's parting face along the limb's front and rear walls
    # (inner 1.5 of the 3 mm wall); it engages a rebate in the outer half: shear and torsion key between the halves
    cmds += lip_loft("Lip", WALL - LIP_T, "LipTool") + slab_keep("LipTool", "th_collar_y1 - 0.5 mm", f"th_collar_y1 + {mm(LIP_H)}", "LipSlab")
    cmds += station_sections("LipIn", inset=WALL, upto=FORK_S, frm=LIP_S0)[0]   # 0.1 off the cavity face (coincident faces fail the union)
    cmds += [C("solid.loft", sections=[{"sketch": f"LipIn{i}"} for i, st in enumerate(ST) if LIP_S0 <= st[0] <= FORK_S],
               operation="cut", targets=["LipTool"], name="LipInner"),
             C("solid.combine", target=B, tools=["LipTool", "LipTool (1)"], operation="join", name="LipJoin")]
    cmds += fork_cut("cheek_in_y1", "th_collar_y1 + 4 mm", "Fork")
    cmds += [
        cyl("CradleBore", r="th_bore_r", base=(0, "hub_t - th_gap", 0), h="th_collar_y1 - hub_t + th_gap + 1 mm"),
        cyl("CollarBore", r="th_collar_ri", base=(0, "th_rim_y", 0), h="stator_ring_t + 2 mm"),
        C("sketch.create", plane="XZ", offset="th_rim_y", name="NotchSketch"),
        C("sketch.line", points=[["th_collar_ri - 2 mm", "-th_notch_w/2"], ["th_head_r + 2 mm", "-th_notch_w/2"],
                                 ["th_head_r + 2 mm", "th_notch_w/2"], ["th_collar_ri - 2 mm", "th_notch_w/2"]], closed=True),
        C("sketch.finish"),
        C("solid.extrude", distance="th_collar_y1 - th_rim_y + 1 mm", operation="cut", name="LugNotch"),
        C("solid.pattern.circular", features=["LugNotch"], axis="Y", count=3, name="LugNotches"),
    ]
    for k, deg in enumerate((PORT_A, PORT_A + 180)):
        ca, sa = round(math.cos(math.radians(deg)), 9), round(math.sin(math.radians(deg)), 9)
        cmds += [
            C("sketch.create", plane={"origin": [f"(th_head_r + 2 mm) * {ca}", 0, f"(th_head_r + 2 mm) * {sa}"],
                                      "x_dir": [-sa, 0, ca], "y_dir": [0, 1, 0]}, name=f"CablePort{k}Sketch"),
            C("sketch.rectangle.rounded", p0=["-th_port_w/2", "hub_t - th_gap"],
              p1=["th_port_w/2", "hub_t - th_gap + th_port_h"], radius="3 mm"),
            C("sketch.finish"),
            C("solid.extrude", distance="th_head_r + 2 mm - th_bore_r + 1 mm", operation="cut", name=f"CablePort{k}"),
        ]
    cmds += [
        cyl("HubHole", d="m4_clear", base=("output_bc_r", "-1 mm", 0), h="hub_t + 2 mm"),
        cyl("HubCbore", d="8.5 mm", base=("output_bc_r", "th_cb_seat", 0), h="hub_t - th_cb_seat + 1 mm"),
        C("solid.pattern.circular", features=["HubHole", "HubCbore"], axis="Y", count=6, name="HubScrews"),
        cyl("CentreHole", d="10 mm", base=(0, "-1 mm", 0), h="hub_t + 2 mm"),
        # front clamp: Ø8 x 4.3 tube from th_cl_si (nut + washer seat) to th_cl_so; nut side opens Ø12.6 to -Y
        cyl("ClampBore", d="sleeve_od + 0.1 mm", base=("th_cl_x", "th_cl_si", "th_cl_z"), h="th_collar_y1 - th_cl_si + 1 mm"),
    ]
    cmds += [C("sketch.create", plane="XZ", offset="th_cl_si", name="ClampNutSketch"),
             C("sketch.polygon.circumscribed" if False else "sketch.line", points=HEX, closed=True),
             C("sketch.fillet", points=[f"l{i}.end" for i in range(1, 7)], radius="1 mm"),
             C("sketch.finish"),
             C("solid.extrude", distance="th_cl_si - th_y_in + 6 mm", direction="negative", operation="cut", name="ClampNutPocket")]
    cmds += [
        # knee: M8 hole, nut spot face on the inboard crown
        cyl("KneeHole", d="knee_bolt_d + 0.2 mm", base=(0, "cheek_in_y0 - 6 mm", "knee_z"), h="cheek_in_y1 - cheek_in_y0 + 7 mm"),
        cyl("KneeSpotFace", d="17 mm", base=(0, "cheek_in_y0 - 6 mm", "knee_z"), h="6.5 mm"),
        C("material.assign", bodies=[B], material="PLA"),
        C("appearance.assign", bodies=[B], color="#c4622d"),
    ]
    meta = {"bodies": [B], "mirror_y": True,
            "material": "PETG-CF print first (PLA stand-in), 6061 CNC later",
            "process": ("FDM print standing on the hub face (y = 0) and the flat parting face is up; the inboard crown of "
                        "the limb overhangs the bed by at most 39 deg from the hub web: tree supports under the limb's inboard "
                        "crown and the cheek, none inside the cradle or tray (both open to +Y)."),
            "setups": ("+Y (parting face): face at y 61.1, cradle bore and floor, collar and three lug notches, limb tray "
                       "(3 mm offset of the crowned skin, opens to +Y because every section is widest at the parting rail: "
                       "3-axis ball end mill), fork band y 54 .. 61.1 below the fork top, clamp tube bore, knee hole. "
                       "-Y: hub face and web (y 6.8), inboard crown of the limb and the knee lens (3-axis ball end mill: the "
                       "surface narrows monotonically from the rail to y 46, no undercut), hub M4 counterbores, clamp nut "
                       "counterbore Ø12.6, knee nut spot face Ø17. -Z: fork top face between the cheeks (long end mill up "
                       "between the cheeks). Radial at 120/300 deg: the two cable ports.")}
    return {"meta": meta, "commands": cmds}


def thigh_outer():
    B = "ThighOuter"
    cmds = list(PARAMS) + [P("to_knee_seat", "cheek_out_y1 - 0.5 mm", comment="M8 knee bolt spot face")]
    cmds += form(B)
    cmds += [C("solid.box", length="300 mm", width="100 mm", height="400 mm",
               center=["0 mm", "to_skirt_y0 - 50 mm", "-100 mm"], operation="cut", targets=[B], name="OuterSide")]
    cmds += cavity_loft("CavTool")
    cmds += hub_revolve("HubCav", None, "th_head_r - th_wall", "th_crown_hub - th_rail_y - th_wall", HUB_R - WALL,
                        CR_HUB - RAIL - WALL, [["0 mm", "th_collar_y1 - 1 mm"], ["th_head_r - th_wall", "th_collar_y1 - 1 mm"]],
                        op="join", targets=["CavTool"])
    for i, a in enumerate(STATOR_BOSS_ANGLES, 1):
        cmds.append(cyl(f"CavKeepBoss{i}", r="th_sboss_r", base=(f"stator_bc_r * cos({a} deg)", "th_collar_y1 - 2 mm",
                                                              f"stator_bc_r * sin({a} deg)"), h="50 mm", targets=["CavTool"]))
    cmds += [cyl("CavKeepClamp", r="th_cl_ro", base=("th_cl_x", "th_collar_y1 - 2 mm", "th_cl_z"), h="50 mm", targets=["CavTool"]),
             C("solid.combine", target=B, tools=["CavTool"], operation="cut", name="Cavity")]
    # rebate for the inner half's parting lip (0.15 side and 0.3 top clearance), clear of the screw columns
    cmds += lip_loft("Rebate", WALL - LIP_T - 0.15, "RebateTool") + slab_keep("RebateTool", "to_skirt_y0 - 1 mm",
                                                                           f"th_collar_y1 + {mm(LIP_H + 0.3)}", "RebateSlab")
    for i, a in enumerate(STATOR_BOSS_ANGLES, 1):
        cmds.append(cyl(f"RebateKeepBoss{i}", r="th_sboss_r", base=(f"stator_bc_r * cos({a} deg)", "th_collar_y1 - 2 mm",
                                                                   f"stator_bc_r * sin({a} deg)"), h="20 mm", targets=["RebateTool"]))
    cmds += [cyl("RebateKeepClamp", r="th_cl_ro", base=("th_cl_x", "th_collar_y1 - 2 mm", "th_cl_z"), h="20 mm", targets=["RebateTool"]),
             C("solid.combine", target=B, tools=["RebateTool"], operation="cut", name="Rebate")]
    cmds += fork_cut("th_collar_y1", "cheek_out_y0", "Fork")
    for i, a in enumerate(STATOR_BOSS_ANGLES, 1):
        base = lambda y: (f"stator_bc_r * cos({a} deg)", y, f"stator_bc_r * sin({a} deg)")
        cmds.append(cyl(f"StatorTube{i}", d="6.1 mm", base=base("th_collar_y1"), h="th_m3_seat - th_collar_y1"))
        cmds.append(cyl(f"StatorHole{i}", d="m3_clear", base=base("th_m3_seat - 1 mm"), h="3 mm"))
        cmds.append(cyl(f"StatorCbore{i}", d="9.6 mm", base=base("th_m3_seat"), h="20 mm"))
    cmds += [
        cyl("ClampBore", d="sleeve_od + 0.1 mm", base=("th_cl_x", "th_collar_y1", "th_cl_z"), h="th_cl_so - th_collar_y1"),
        cyl("ClampCbore", d="12.6 mm", base=("th_cl_x", "th_cl_so", "th_cl_z"), h="20 mm"),
        cyl("KneeHole", d="knee_bolt_d + 0.2 mm", base=(0, "cheek_out_y0 - 1 mm", "knee_z"), h="to_knee_seat - cheek_out_y0 + 2 mm"),
        cyl("KneeSpotFace", d="17 mm", base=(0, "to_knee_seat", "knee_z"), h="10 mm"),
        C("material.assign", bodies=[B], material="PLA"),
        C("appearance.assign", bodies=[B], color="#c4622d"),
    ]
    meta = {"bodies": [B], "mirror_y": True,
            "material": "PETG-CF print first (PLA stand-in), 6061 CNC later",
            "process": ("FDM print crown down on a contoured support bed (or lengthwise on its side with tree supports); "
                        "parting face up, cavity open to +Y in that orientation so it prints without internal supports. "
                        "Walls 3 mm (offset loft), columns R6 / R6.5 round the metal tubes."),
            "setups": ("+Y: crowned outer skin, hub dome and knee lens (3-axis ball end mill: every section narrows "
                       "monotonically from the parting rail to the crown, so the whole skin faces +Y or sideways), Ø9.6 "
                       "washer counterbores of the four long M3, Ø12.6 clamp counterbore, knee spot face Ø17. "
                       "-Y (parting face y 61.9): face, cavity and hub interior (3 mm offset, opens to -Y, ball end mill), "
                       "stator and clamp columns, tube bores Ø6.1 / Ø8.1, fork band y 61.9 .. 88 below the fork top. "
                       "-Z: fork top face between the cheeks.")}
    return {"meta": meta, "commands": cmds}


if __name__ == "__main__":
    which = sys.argv[2:] or ["thigh_inner", "thigh_outer"]
    for name in which:
        OUT.joinpath(f"{name}.json").write_text(json.dumps({"thigh_inner": thigh_inner, "thigh_outer": thigh_outer}[name](), indent=1) + "\n")
        print("wrote", OUT / f"{name}.json")
