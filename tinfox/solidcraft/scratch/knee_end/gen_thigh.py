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
import form3

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "parts"

# ---- side outline stations: (s = mm below the hip axis at thigh_len 170, front x, rear x, crown exponent) ----
# Front/rear follow the Fusion v46 silhouette (scratch/leg_form/fusion_leg_ref.json), adjusted where this build's
# parts need room: rear >= 3 mm wall + 0.75 mm outside the pushrod stem (x -32.75) down to the fork top, knee
# lens R22.5 (covers the R22 shin hub), hub R44 (the cup seam radius).
# The first section lies just inside the hub drum and the last just inside the knee lens, so the loft leaves
# both revolved bodies across a clean crossing (sections that coincide with a revolved surface make the kernel's
# boolean fail: "the intersection loop is left open across the cut", see repro/).
# loft stations (s = mm below the hip axis at thigh_len 170, front x, rear x, upper exponent): front and rear follow the
# Fusion Leg v46 side outline (targets.json); the rear is fuller at s 80 .. 125 for the pushrod sweep (x -35.5)
ST = [(6, 43.0, -43.0, 4.3), (20, 44.0, -45.0, 4.2), (30, 41.5, -45.2, 4.1), (40, 37.5, -45.4, 4.0), (50, 31.8, -45.5, 3.85), (60, 24.5, -45.7, 3.7), (70, 17.2, -45.5, 3.6), (80, 9.9, -44.8, 3.5), (90, 4.7, -43.7, 3.5), (100, 1.6, -42.0, 3.5), (110, 0.5, -39.7, 3.5), (120, 1.1, -37.0, 3.5), (130, 3.5, -34.1, 3.5), (140, 7.9, -31.2, 3.5), (150, 13.6, -28.3, 3.5), (158, 18.1, -26.0, 3.5), (164, 20.3, -20.3, 3.5)]   # sampled from the form3 profile (s 20..158)
# knee_end rework: the rear stays >= 3 mm wall + 1.2 mm outside the pushrod stem sweep (x -32.75) down to s 120 (the shell
# swallows the rod corridor down to the band floor); below it the outline tapers steadily into the R21.5 knee hub
# (Fusion knee radius, = shin top R21); the narrowest width is 37.2 at s 130 (Fusion 32.5 at s 120).
WALL_Y = 8.0  # inboard and outboard limb walls (side-load bending)
WALL_F = 5.5  # front limb wall (inside: clear of the pushrod corridor x > -8.7); the rear wall stays WALL (rod sweep)
CAV_N = 6.0   # cavity section exponent (box-like, follows the master-outline form's rounded-rectangle section)
CAV_S = 120   # cavity ends at the band floor (rod corridor closed down to s 120); the cheeks below stay solid
N_DN = 3.0; N_HUB = 4.5; N_KNEE = 3.5
L0 = 170.0
RAIL = 61.5; YIN = 46.0; CR_HUB = 99.0; CR_LIMB = 96.0; CR_KNEE = 97.5; WALL = 3.0
BD_DROP = 1.0         # the limb's inboard face rises 1 mm from the hub to the knee (the knee lens stands proud)
HUB_R = 44.0; KNEE_R = 21.5
FORK_S = 110          # fork top (mm below the hip axis at thigh_len 170): stations up to here are hollow
K = 6                 # points per quadrant (24 per section)

PARAMS = [
    P("th_head_r", "44 mm", comment="hub radius about the hip pitch axis (= cup seam radius)"),
    P("th_knee_r", "21.5 mm", comment="knee hub radius (Fusion knee hub; shin top R21)"),
    P("th_cap_rr", "10 mm", comment="knee cap recess radius (Ø20: socket / key access along Y)"),
    P("th_band_r", "69 mm", comment="band opening radius about the knee axis"),
    P("th_band_xo", "-6 mm", comment="rear edge of the front band opening above the band floor (folded shin passes in front)"),
    P("th_band_zf", "knee_z * 0.6941", comment="band floor: below it the band y 54 .. 88 is open all round the knee"),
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
    P("th_fork_z", f"knee_z * {f4(FORK_S / L0)}", comment="fork top at the joint line: below it the band y 54 .. 88 is open"),
    P("th_fork_r", "th_fork_z - knee_z + 9 mm", comment="fork arch radius about the knee axis"),
    P("th_web_y0", "cup_flange_t + 0.8 mm", comment="thigh material outside hub_r starts here (cup seam)"),
    # front clamp (the only through clamp; in front of the pushrod, behind the folded shin)
    P("th_cl_x", "0 mm"), P("th_cl_z", f"knee_z * {f4(68 / L0)}"),
    P("th_cl_r", "6.5 mm", comment="clamp column radius (inner half; 2.4 wall round the 7 AF nut pocket)"),
    P("th_cl_ro", "8.5 mm", comment="clamp column radius (outer half; 2.2 wall round the Ø12.6 washer counterbore)"),
    P("th_dw_x", "-39 mm", comment="rear seam dowel (ISO 8734 6 x 14 m6): rear wall, clear of the pushrod sweep (y >= 69.8)"),
    P("th_dw_z", f"knee_z * {f4(85 / L0)}"), P("th_dw_r", "4.5 mm", comment="dowel boss radius"),
    P("th_dw2_x", "-40.5 mm", comment="second rear seam dowel (same 5 x 14) between the hub and the first one"),
    P("th_dw2_z", f"knee_z * {f4(48 / L0)}"),
    P("th_dw_d", "6 mm"), P("th_dw_top", "rod_y - 4 mm", comment="outer dowel boss top (open bore; 0.8 below the rod eyes)"),
    P("th_pl_t", "5 mm", comment="6061 fork plate thickness (laser cut)"),
    P("th_pl_in0", "cheek_in_y1 - th_pl_t", comment="inner fork plate y 50 .. 54 (its +Y face is the cheek face)"),
    P("th_pl_out1", "cheek_out_y0 + th_pl_t", comment="outer fork plate y 88 .. 92"),
    P("th_cl_si", "th_pl_in0", comment="M4 x 45 clamp: nut on the inner plate's -Y face; Ø8 x 34 tube between the plates"),
    P("th_cl_so", "th_pl_out1", comment="clamp head seat on the outer plate's +Y face"),
    P("th_sboss_r", "7.2 mm", comment="stator-screw column radius (2.4 wall round the Ø9.6 washer counterbore)"),
    P("th_m3_seat", "th_crown_hub - 7 mm", comment="long M3 (M3 x 40) washer seat = tube top; 4.5 mm recess in the disc face"),
]


def bd_drop(s):
    return BD_DROP * (s - ST[0][0]) / (ST[-1][0] - ST[0][0])


def station_sections(prefix, inset=0.0, upto=None, nu_override=None, frm=None, inset_y=None, inset_f=None, nexp=None):
    """Loft section sketches; inset > 0 gives the cavity (front/rear semi-axes reduced by inset, the inboard and
    outboard ones by inset_y, default inset)."""
    iy = inset if inset_y is None else inset_y
    ifr = inset if inset_f is None else inset_f
    cmds, names = [], []
    for i, (s, xf, xr, nu) in enumerate(ST):
        if upto is not None and s > upto:
            break
        if frm is not None and s < frm:
            continue
        f = s / L0
        xc = (xf + xr) / 2; af = xf - xc - ifr; ar = xc - xr - inset
        bu_num = CR_LIMB - RAIL - iy
        bd_num = RAIL - YIN - bd_drop(s) - iy
        bu = "th_crown_limb - th_rail_y" + (f" - {mm(iy)}" if iy else "")
        bd = f"th_bd - {mm(bd_drop(s) + iy)}"
        pts = section_points(xc, af, ar, bu_num, bd_num, nexp or nu, nexp or N_DN, "th_rail_y", bu, bd, K)
        nm = f"{prefix}{i}"
        z = f"knee_z * {f4(f)}"
        cmds += [C("sketch.create", plane="XY", offset=z, name=nm),
                 C("sketch.spline.fit_point", points=pts, periodic=True),
                 C("sketch.finish")]
        names.append(nm)
    return cmds, names


DISC_CROWN, DISC_RIM = 3.0, 4.0     # hub face: gently domed disc (3 mm crown) with a crisp R4 rim


def disc_profile(r_expr, top_expr, R, rim):
    """Hub face from (R, top - crown - rim) up the drum, round an R`rim` rim, then a 3 mm parabolic crown to (0, top).
    Coordinates are offsets from r_expr / top_expr, so the hub follows th_head_r and th_crown_hub."""
    c0 = R - rim; yr = -DISC_CROWN - rim                     # rim centre (relative to top)
    pts = [(c0 + rim * math.cos(math.radians(a)), yr + rim * math.sin(math.radians(a))) for a in (0, 30, 60, 85)]
    r1 = pts[-1][0]
    pts += [(r, -DISC_CROWN * (r / r1) ** 2) for r in (0.82 * r1, 0.62 * r1, 0.4 * r1, 0.18 * r1, 0.0)]
    return [[f"({r_expr}) - {mm(R - x)}" if x > 0 else "0 mm", f"({top_expr}) - {mm(-y)}"] for x, y in pts]


def hub_revolve(name, body, r_expr, top_expr, R, rim, y0_pts, op="new", targets=None):
    """Revolve about Y: polyline y0_pts (ending on the drum radius), up the drum, then the disc face to the axis."""
    face = disc_profile(r_expr, top_expr, R, rim)
    cmds = [C("sketch.create", plane="XY", name=f"{name}Sketch"),
            C("sketch.line", points=[face[-1]] + y0_pts + [face[0]]),
            C("sketch.spline.fit_point", points=face),
            C("sketch.finish")]
    p = dict(sketch=f"{name}Sketch", axis="Y", angle="360 deg", operation=op, name=name)
    if op == "new":
        p["body_name"] = body
    if targets:
        p["targets"] = targets
    cmds.append(C("solid.revolve", **p))
    return cmds


def _ell(cx, cy, a, b, t0, t1, n):
    return [(cx + a * math.cos(math.radians(t0 + (t1 - t0) * i / n)), cy + b * math.sin(math.radians(t0 + (t1 - t0) * i / n)))
            for i in range(n + 1)]


def knee_revolve(body):
    """Knee hub about the knee axis: R th_knee_r drum over y th_cap_in .. th_cap_out with rounded donut caps on both faces
    (R th_cap_rim rim, crown ring at r = knee_r - rim, rounded lip into the Ø20 recess); the band between the cheeks is cut
    later by the fork band, leaving one hub disc per cheek."""
    R, RIM, RR, LIP = 21.5, 6.0, 10.0, 1.5
    rc = R - RIM
    def ex(r, y_rel, side):        # r numeric offset from knee_r, y relative to the cap crown
        rr = "0 mm" if r <= 1e-9 else f"th_knee_r - {mm(R - r)}"
        return [rr, f"th_cap_out - {mm(-y_rel)}" if side > 0 else f"th_cap_in + {mm(-y_rel)}"]
    # outer: (R, -RIM) round the rim to the crown (rc, 0), then the lip down to (RR, -LIP)
    out = _ell(rc, -RIM, RIM, RIM, 0, 90, 6) + _ell(rc, -LIP, rc - RR, LIP, 90, 180, 4)[1:]
    outer = [ex(r, y, 1) for r, y in out]
    inner = [ex(r, y, -1) for r, y in reversed(out)]          # (RR, lip) .. crown .. (R, rim) on the inner face
    cmds = [C("sketch.create", plane="XY", offset="knee_z", name="KneeHubSketch"),
            C("sketch.spline.fit_point", points=inner),
            C("sketch.line", points=[inner[-1], outer[0]]),
            C("sketch.spline.fit_point", points=outer),
            C("sketch.line", points=[outer[-1], ["0 mm", outer[-1][1]], ["0 mm", inner[0][1]], inner[0]]),
            C("sketch.finish"),
            C("solid.revolve", sketch="KneeHubSketch", axis={"origin": [0, 0, "knee_z"], "dir": [0, 1, 0]},
              angle="360 deg", operation="join", targets=[body], name="KneeHub")]
    return cmds


def form(body):
    return form3.form(body)


def form_old(body):
    cmds = hub_revolve("Hub", body, "th_head_r", "th_crown_hub", HUB_R, DISC_RIM,
                       [["0 mm", "0 mm"], ["hub_r", "0 mm"], ["hub_r", "th_web_y0"], ["th_head_r", "th_web_y0"]])
    sc, names = station_sections("Sec")
    cmds += sc
    cmds.append(C("solid.loft", sections=[{"sketch": n} for n in names], operation="join", targets=[body], name="Limb"))
    cmds += knee_revolve(body)
    return cmds


def cavity_loft(body):
    sc, names = station_sections("Cav", inset=WALL, upto=CAV_S, inset_y=WALL_Y, inset_f=WALL_F, nexp=CAV_N)
    return sc + [C("solid.loft", sections=[{"sketch": n} for n in names], operation="new", body_name=body,
                   name="CavityLoft")]


LIP_T, LIP_H, LIP_S0 = 1.5, 2.5, 20     # parting lip: 1.5 thick, 2.5 tall, inside the wall line, from s 20 to the fork


def lip_loft(prefix, inset, body):
    sc, names = station_sections(prefix, inset=inset, upto=CAV_S, frm=LIP_S0)
    return sc + [C("solid.loft", sections=[{"sketch": n} for n in names], operation="new", body_name=body, name=f"{prefix}Loft")]


def slab_keep(body, y0, y1, name):
    """Keep only y0 <= y <= y1 of a tool body (two box cuts)."""
    return [C("solid.box", length="400 mm", width="100 mm", height="500 mm", center=["0 mm", f"({y0}) - 50 mm", "-100 mm"],
              operation="cut", targets=[body], name=f"{name}Lo"),
            C("solid.box", length="400 mm", width="100 mm", height="500 mm", center=["0 mm", f"({y1}) + 50 mm", "-100 mm"],
              operation="cut", targets=[body], name=f"{name}Hi")]


def fork_cut(y0, y1, name):
    """open band between the cheeks (XZ profile, extruded y0 .. y1): everything within th_band_r of the knee axis below the
    band floor th_band_zf, and in front of x = th_band_xo above it (the folded shin's path); behind x th_band_xo the shell
    stays closed down to the floor, so the pushrod corridor is swallowed by the shell (rear wall >= 3 mm, 1.2 mm to the rod).
    Plus the open bottom below the knee axis."""
    A = ["th_band_xo", "-(knee_z + sqrt(th_band_r^2 - th_band_xo^2))"]
    D = ["th_band_xo", "-th_band_zf"]
    Cc = ["-sqrt(th_band_r^2 - (th_band_zf - knee_z)^2)", "-th_band_zf"]
    return [C("sketch.create", plane="XZ", offset=f"{y0}", name=f"{name}Sketch"),
            C("sketch.arc.three_point", start=A, through=["th_band_r", "-knee_z"], end=["0 mm", "-knee_z + th_band_r"]),
            C("sketch.arc.three_point", start=["0 mm", "-knee_z + th_band_r"], through=["-th_band_r", "-knee_z"], end=Cc),
            C("sketch.line", points=[Cc, D, A]),
            C("sketch.finish"),
            C("solid.extrude", distance=f"{y1} - ({y0})", operation="cut", name=f"{name}Arch"),
            C("solid.box", length="200 mm", width=f"{y1} - ({y0})", height="80 mm",
              center=["0 mm", f"(({y0}) + ({y1}))/2", "knee_z - 40 mm"], operation="cut", name=name)]


import json as _json, pathlib as _pl


def plate_sketch(name, y_expr, key="outline_xz"):
    """closed spline of the fork plate outline (or its 0.15 mm pocket offset) in an XZ sketch at y_expr
    (sketch y = -z; z scales with thigh_len)"""
    pts = _json.loads((_pl.Path(__file__).parent / "plate_outline.json").read_text())[key]
    sp = [[mm(x), f"-(knee_z * {f4(-z / L0)})"] for x, z in pts]
    return [C("sketch.create", plane="XZ", offset=y_expr, name=name), C("sketch.spline.fit_point", points=sp, periodic=True)]


PORT_A = 120
_HR = 7.1 / math.sqrt(3)       # 7.1 AF hex pocket (M4 nut 7 AF), flats facing +-x
HEX = [[f"th_cl_x + {mm(_HR * math.cos(math.radians(30 + 60 * k)))}",
        f"-(th_cl_z + {mm(_HR * math.sin(math.radians(30 + 60 * k)))})"] for k in range(6)]
STATOR_BOSS_ANGLES = [20, 60, -60, -20]
KNEE_HEX = [[f"th_nut_af / sqrt(3) * {f4(math.cos(math.radians(60 * k)))}",
             f"-(knee_z + th_nut_af / sqrt(3) * {f4(math.sin(math.radians(60 * k)))})"] for k in range(6)]


def thigh_inner():
    B = "ThighInner"
    cmds = list(PARAMS) + form3.PARAMS + [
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
             cyl("CavKeepDowel", r="th_dw_r", base=("th_dw_x", "th_y_in - 5 mm", "th_dw_z"), h="60 mm", targets=["CavTool"]),
             cyl("CavKeepDowel2", r="th_dw_r", base=("th_dw2_x", "th_y_in - 5 mm", "th_dw2_z"), h="60 mm", targets=["CavTool"]),
             C("solid.combine", target=B, tools=["CavTool"], operation="cut", name="Cavity")]
    # parting lip: a 1.5 x 2.5 band standing on the inner half's parting face along the limb's front and rear walls
    # (inner 1.5 of the 3 mm wall); it engages a rebate in the outer half: shear and torsion key between the halves
    # the lip stands inside the outer half's wall (inset 2.9 .. 4.4): the outer wall keeps 2.75 at its 0.25 rebate
    cmds += lip_loft("Lip", WALL - 0.1, "LipTool") + slab_keep("LipTool", "th_collar_y1 - 0.5 mm", f"th_collar_y1 + {mm(LIP_H)}", "LipSlab")
    cmds += station_sections("LipIn", inset=WALL - 0.1 + LIP_T, upto=CAV_S, frm=LIP_S0)[0]   # lip root overlaps the wall by 0.1 (coincident faces fail the union)
    cmds += [C("solid.loft", sections=[{"sketch": f"LipIn{i}"} for i, st in enumerate(ST) if LIP_S0 <= st[0] <= CAV_S],
               operation="cut", targets=["LipTool"], name="LipInner"),
             C("solid.combine", target=B, tools=["LipTool", "LipTool (1)"], operation="join", name="LipJoin"),
             # gaps in the lip where the outer half's dowel and clamp columns come down to the parting face
             cyl("LipGapDowel", r="th_dw_r + 0.3 mm", base=("th_dw_x", "th_collar_y1", "th_dw_z"), h="4 mm", targets=[B]),
             cyl("LipGapDowel2", r="th_dw_r + 0.3 mm", base=("th_dw2_x", "th_collar_y1", "th_dw2_z"), h="4 mm", targets=[B]),
             cyl("LipGapClamp", r="th_cl_ro + 0.3 mm", base=("th_cl_x", "th_collar_y1", "th_cl_z"), h="4 mm", targets=[B])]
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
            C("sketch.create", plane={"origin": [f"(th_in_r + 2 mm) * {ca}", 0, f"(th_in_r + 2 mm) * {sa}"],
                                      "x_dir": [-sa, 0, ca], "y_dir": [0, 1, 0]}, name=f"CablePort{k}Sketch"),
            C("sketch.rectangle.rounded", p0=["-th_port_w/2", "hub_t - th_gap"],
              p1=["th_port_w/2", "hub_t - th_gap + th_port_h"], radius="3 mm"),
            C("sketch.finish"),
            C("solid.extrude", distance="th_in_r + 2 mm - th_bore_r + 1 mm", operation="cut", name=f"CablePort{k}"),
        ]
    cmds += [
        cyl("HubHole", d="m4_clear", base=("output_bc_r", "-1 mm", 0), h="hub_t + 2 mm"),
        cyl("HubCbore", d="8.5 mm", base=("output_bc_r", "th_cb_seat", 0), h="hub_t - th_cb_seat + 1 mm"),
        C("solid.pattern.circular", features=["HubHole", "HubCbore"], axis="Y", count=6, name="HubScrews"),
        cyl("CentreHole", d="10 mm", base=(0, "-1 mm", 0), h="hub_t + 2 mm"),
        # front clamp: Ø8 x 4.3 tube from th_cl_si (nut + washer seat) to th_cl_so; nut side opens Ø12.6 to -Y
        cyl("ClampBore", d="sleeve_od + 0.1 mm", base=("th_cl_x", "th_cl_si", "th_cl_z"), h="th_collar_y1 - th_cl_si + 1 mm"),
        # rear seam dowel: blind Ø5 (press, m6 dowel) 7.5 deep from the parting face
        cyl("DowelHole", d="th_dw_d - 0.05 mm", base=("th_dw_x", "th_collar_y1 - 7 mm", "th_dw_z"), h="8 mm"),
        cyl("DowelHole2", d="th_dw_d - 0.05 mm", base=("th_dw2_x", "th_collar_y1 - 7 mm", "th_dw2_z"), h="8 mm"),
    ]
    cmds += [C("sketch.create", plane="XZ", offset="th_cl_si", name="ClampNutSketch"),
             C("sketch.polygon.circumscribed" if False else "sketch.line", points=HEX, closed=True),
             C("sketch.fillet", points=[f"l{i}.end" for i in range(1, 7)], radius="1 mm"),
             C("sketch.finish"),
             C("solid.extrude", distance="th_cl_si - th_y_in + 6 mm", direction="negative", operation="cut", name="ClampNutPocket")]
    cmds += [
        # knee: M8 hole, nut spot face on the inboard crown
        cyl("KneeHole", d="knee_bolt_d + 0.2 mm", base=(0, "th_in_knee - th_cap_h - 2 mm", "knee_z"), h="cheek_in_y1 - th_in_knee + th_cap_h + 3 mm"),
    ]
    # M8 nyloc held in a hex pocket (no wrench: the bolt head is turned from outboard); nut top at the cap crown
    cmds += [C("sketch.create", plane="XZ", offset="th_pl_in0", name="KneeNutSketch"),
             C("sketch.line", points=KNEE_HEX, closed=True),
             C("sketch.finish"),
             C("solid.extrude", distance="th_pl_in0 - th_in_knee + th_cap_h + 2 mm", direction="negative", operation="cut",
               name="KneeNutPocket")]
    cmds += plate_sketch("PlatePocketSketch", "th_pl_in0", "pocket_xz") + [C("sketch.finish"),
        C("solid.extrude", distance="th_pl_t + 1 mm", operation="cut", name="PlatePocket")]
    cmds += [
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
                       "3-axis ball end mill), fork band y 54 .. 61.1 below the fork top, clamp tube bore, two rear dowel holes Ø5.95 x 7, 5 mm fork-plate pocket (y 49 .. 54, plate outline + 0.15, open to +Y through the cavity and the fork band), parting lip (1.5 x 2.5, inside the wall line: open from +Y), knee hole. "
                       "-Y: hub face and web (y 6.8), inboard crown of the limb and the knee lens (3-axis ball end mill: the "
                       "surface narrows monotonically from the rail to y 46, no undercut), hub M4 counterbores, clamp nut "
                       "counterbore Ø12.6, knee hub donut cap (ball end mill) and the Ø20 nyloc recess y 41 .. 49 down to the plate face. -Z: band floor between the cheeks (z -118, end mill up through the open band); +X: band partition face x -6 "
                       "(end mill from the front through the band opening). Radial at 120/300 deg: the two cable ports.")}
    return {"meta": meta, "commands": cmds}


def thigh_outer():
    B = "ThighOuter"
    cmds = list(PARAMS) + form3.PARAMS + [P("to_knee_seat", "th_pl_out1", comment="M8 knee bolt head seat on the outer fork plate")]
    cmds += form(B)
    cmds += [C("solid.box", length="300 mm", width="100 mm", height="400 mm",
               center=["0 mm", "to_skirt_y0 - 50 mm", "-100 mm"], operation="cut", targets=[B], name="OuterSide")]
    cmds += cavity_loft("CavTool")
    cmds += hub_revolve("HubCav", None, "th_head_r - th_wall", "th_crown_hub - th_wall", HUB_R - WALL, DISC_RIM - 2.0,
                        [["0 mm", "th_collar_y1 - 1 mm"], ["th_head_r - th_wall", "th_collar_y1 - 1 mm"]],
                        op="join", targets=["CavTool"])
    for i, a in enumerate(STATOR_BOSS_ANGLES, 1):
        cmds.append(cyl(f"CavKeepBoss{i}", r="th_sboss_r", base=(f"stator_bc_r * cos({a} deg)", "th_collar_y1 - 2 mm",
                                                              f"stator_bc_r * sin({a} deg)"), h="50 mm", targets=["CavTool"]))
    cmds += [cyl("CavKeepClamp", r="th_cl_ro", base=("th_cl_x", "th_collar_y1 - 2 mm", "th_cl_z"), h="50 mm", targets=["CavTool"]),
             cyl("CavKeepDowel", r="th_dw_r", base=("th_dw_x", "th_collar_y1 - 2 mm", "th_dw_z"), h="th_dw_top - th_collar_y1 + 2 mm",
                 targets=["CavTool"]),
             cyl("CavKeepDowel2", r="th_dw_r", base=("th_dw2_x", "th_collar_y1 - 2 mm", "th_dw2_z"), h="th_dw_top - th_collar_y1 + 2 mm",
                 targets=["CavTool"]),
             C("solid.combine", target=B, tools=["CavTool"], operation="cut", name="Cavity")]
    # 0.25 rebate for the inner half's parting lip (0.15 side and 0.3 top clearance; outer wall keeps 2.75), clear of the columns
    cmds += lip_loft("Rebate", WALL - 0.25, "RebateTool") + slab_keep("RebateTool", "to_skirt_y0 - 1 mm",
                                                                           f"th_collar_y1 + {mm(LIP_H + 0.3)}", "RebateSlab")
    for i, a in enumerate(STATOR_BOSS_ANGLES, 1):
        cmds.append(cyl(f"RebateKeepBoss{i}", r="th_sboss_r", base=(f"stator_bc_r * cos({a} deg)", "th_collar_y1 - 2 mm",
                                                                   f"stator_bc_r * sin({a} deg)"), h="20 mm", targets=["RebateTool"]))
    cmds += [cyl("RebateKeepClamp", r="th_cl_ro", base=("th_cl_x", "th_collar_y1 - 2 mm", "th_cl_z"), h="20 mm", targets=["RebateTool"]),
             cyl("RebateKeepDowel", r="th_dw_r", base=("th_dw_x", "th_collar_y1 - 2 mm", "th_dw_z"), h="20 mm", targets=["RebateTool"]),
             cyl("RebateKeepDowel2", r="th_dw_r", base=("th_dw2_x", "th_collar_y1 - 2 mm", "th_dw2_z"), h="20 mm", targets=["RebateTool"]),
             C("solid.combine", target=B, tools=["RebateTool"], operation="cut", name="Rebate")]
    cmds += fork_cut("th_collar_y1", "cheek_out_y0", "Fork")
    for i, a in enumerate(STATOR_BOSS_ANGLES, 1):
        base = lambda y: (f"stator_bc_r * cos({a} deg)", y, f"stator_bc_r * sin({a} deg)")
        cmds.append(cyl(f"StatorTube{i}", d="6.1 mm", base=base("th_collar_y1"), h="th_m3_seat - th_collar_y1"))
        cmds.append(cyl(f"StatorHole{i}", d="m3_clear", base=base("th_m3_seat - 1 mm"), h="3 mm"))
        cmds.append(cyl(f"StatorCbore{i}", d="7.6 mm", base=base("th_m3_seat"), h="20 mm"))
    cmds += [
        cyl("ClampBore", d="sleeve_od + 0.1 mm", base=("th_cl_x", "th_collar_y1", "th_cl_z"), h="th_cl_so - th_collar_y1"),
        cyl("ClampCbore", d="12.6 mm", base=("th_cl_x", "th_cl_so", "th_cl_z"), h="20 mm"),
        cyl("DowelBore", d="th_dw_d + 0.05 mm", base=("th_dw_x", "th_collar_y1", "th_dw_z"), h="th_dw_top - th_collar_y1 + 1 mm"),
        cyl("DowelBore2", d="th_dw_d + 0.05 mm", base=("th_dw2_x", "th_collar_y1", "th_dw2_z"), h="th_dw_top - th_collar_y1 + 1 mm"),
        cyl("KneeHole", d="knee_bolt_d + 0.2 mm", base=(0, "cheek_out_y0 - 1 mm", "knee_z"), h="to_knee_seat - cheek_out_y0 + 2 mm"),
        cyl("KneeHeadRecess", r="th_head_rr", base=(0, "to_knee_seat", "knee_z"), h="th_face_knee + th_cap_h - to_knee_seat + 2 mm"),
    ]
    cmds += plate_sketch("PlatePocketSketch", "cheek_out_y0 - 1 mm", "pocket_xz") + [C("sketch.finish"),
        C("solid.extrude", distance="th_pl_t + 1 mm", operation="cut", name="PlatePocket")]
    cmds += [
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
                       "washer counterbores of the four long M3, Ø12.6 clamp counterbore, knee hub donut cap (ball end mill along +Y) and Ø20 bolt-head recess y 93 .. 101 down to the plate face. "
                       "-Y (parting face y 61.9): face, cavity and hub interior (3 mm offset, opens to -Y, ball end mill), "
                       "stator, clamp and dowel columns, tube bores Ø6.1 / Ø8.1, two dowel bores Ø6.05, 5 mm fork-plate pocket (y 88 .. 93, open to -Y), 0.25 lip rebate, fork band y 61.9 .. 88 below the fork top. "
                       "-Z: band floor (z -118) between the cheeks; +X: band partition face x -6 through the band opening.")}
    return {"meta": meta, "commands": cmds}


if __name__ == "__main__":
    which = sys.argv[2:] or ["thigh_inner", "thigh_outer"]
    for name in which:
        OUT.joinpath(f"{name}.json").write_text(json.dumps({"thigh_inner": thigh_inner, "thigh_outer": thigh_outer}[name](), indent=1) + "\n")
        print("wrote", OUT / f"{name}.json")
