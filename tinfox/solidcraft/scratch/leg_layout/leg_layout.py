#!/usr/bin/env python3
"""Tinfox leg layout: one script that derives the leg links' outer form from function and the shared parameters
(params.json), and writes the part scripts.

Thigh: ONE side sketch of four tangent arcs in the leg frame (x forward, z up, hip pitch axis at the origin):
  hip round  R th_hip_r about the hip axis: thigh_head_r, the cup seam radius or the knee motor's knee_m_r + 0.35 gap + 4.4
             wall, whichever is larger (params.json)
  knee round R th_knee_r about the knee axis (0, knee_z): 6201 seat R16 + 5.5 printed wall (the shin hub is the same circle)
  rod side (-x): a convex arc tangent to both rounds, the tautest one whose shell still encloses the pushrod's swept
      stem with 1.2 mm gap above the fork band floor (clearance.py, bisection)
  fold side (+x): a concave arc tangent to both rounds, the shallowest one that keeps 2 mm from the folded shin and
      foot over knee -48 .. -156 (clearance.py, bisection)
Thickness: outboard face one plane from th_face_out at the hip axis to th_face_knee at the knee axis (M8 head top under
a 1.5 mm cap); inboard limb face one plane from cheek_in_y0 to th_in_knee (M8 nyloc under the cap). The part inboard of
the limb face is the R44 barrel on the cup seam. ONE R1 perimeter round per face, then the same body is split at the
parting plane into the inner and outer halves. Interface features (motor cradle, stator ring collar and screws, hub
screws, cable ports, fork plates, clamp, dowels, knee bolt) are cut last.

usage: leg_layout.py [--clearance] [--build NAME...]
  --clearance  recompute the two arc radii from the kinematics and the current shin / foot meshes
  --build      write parts/<name>_wip.json and build them into scratch/leg_layout/wip/"""
import json, math, pathlib, sys
H = pathlib.Path(__file__).resolve().parent; ROOT = H.parents[1]
sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT))


def C(cmd, **p): return {"command": cmd, "params": p}
def P(n, e, why=None): return C("parameters.add", name=n, expression=e, **({"comment": why} if why else {}))
def mm(v): return f"{v:.4f} mm"
def cyl(name, base, h, d=None, r=None, op="cut", targets=None, body=None):
    p = {"base": list(base), "height": h, "axis": "Y", "operation": op, "name": name}
    p.update({"diameter": d} if d else {"radius": r})
    if targets: p["targets"] = targets
    if body: p["body_name"] = body
    return C("solid.cylinder", **p)


COMPUTED = H / "computed.json"
SHIN_BOW = 2.0      # look: depth of the shin's rear concave arc below the straight knee-ankle line (<= 2.0: spine skin)
if "--clearance" in sys.argv or not COMPUTED.exists():
    import clearance as CL
    Rr, need = CL.rod_side(); Rf, _ = CL.fold_side(H / "stl")
    sf = CL.shin_side(1); sr, skin = CL.shin_rear_concave(SHIN_BOW)
    COMPUTED.write_text(json.dumps({"th_rod_R": round(Rr, 1), "th_fold_R": round(Rf, 1), "rod_edge_need_x": round(need, 2),
                                    "sl_front_R": round(sf, 1), "sl_rear_R": round(sr, 1), "sl_rear_skin_margin": round(float(skin), 2)}, indent=1))
K = json.loads(COMPUTED.read_text())

# ---- thigh layout parameters (value, requirement) -------------------------------------------------------------------
THIGH = [
    P("th_hip_r", "thigh_head_r", "hip round = cup seam, or knee motor r + 0.35 gap + 4.4 wall if larger (RS02: R44)"),
    P("th_knee_r", "21.5 mm", "knee round = 6201 seat R16 + 5.5 printed wall; shared with the shin hub"),
    P("th_rod_R", "thigh_rod_R", "rod side convex arc: tautest arc enclosing the pushrod sweep + 1.2 gap + 3 wall (computed)"),
    P("th_fold_R", "thigh_fold_R", "fold side concave arc: shallowest arc keeping 2 mm from the folded shin and foot (computed)"),
    P("th_wall", "3 mm", "printed wall"),
    P("th_r1", "5 mm", "R1 perimeter round"), P("th_r2", "3.2 mm", "R2 blends, internal milled corners"),
    P("th_head_k", "8 mm", "M8 ISO 4762 head height"), P("th_nut_m", "8 mm", "M8 ISO 10511 nyloc height"),
    P("th_cap_h", "1.5 mm", "knee cap rise (look; <= 1.5)"), P("th_cap_ro", "14 mm", "knee cap foot radius (inside the R1 tangent line)"),
    P("th_pl_t", "5 mm", "6061 fork plate"),
    P("th_pl_in0", "cheek_in_y1 - th_pl_t"), P("th_pl_out1", "cheek_out_y0 + th_pl_t"),
    P("th_face_out", "cheek_out_y1 + 1 mm", "outboard face at the hip axis: outer cheek + 1"),
    P("th_face_knee", "th_pl_out1 + th_head_k - th_cap_h", "outboard face at the knee axis: bolt head top at the cap crown"),
    P("th_in_knee", "th_pl_in0 - th_nut_m + th_cap_h", "inboard face at the knee axis: nyloc top at the cap crown"),
    P("th_web_y0", "cup_flange_t + 0.8 mm", "thigh starts above the cup flange (cup seam)"),
    P("th_gap", "0.3 mm"), P("th_rim_y", "knee_motor_face_y - th_gap"),
    P("th_collar_y1", "knee_motor_face_y + stator_ring_t - th_gap", "inner half parting face"),
    P("th_reveal", "0.8 mm", "reveal between the halves"), P("to_skirt_y0", "th_collar_y1 + th_reveal", "outer half parting face"),
    P("th_collar_ri", "th_hip_r - 3 mm"), P("th_notch_w", "12.4 mm"),
    P("th_bore_r", "knee_m_r + 0.35 mm", "knee-motor cradle bore"),
    P("th_band_r", "69 mm", "fork band radius about the knee (folded shin)"), P("th_band_xo", "-6 mm"),
    P("th_band_zf", "knee_z * 0.6941", "band floor: below it the band y 54 .. 88 is open all round the knee"),
    P("th_cl_x", "0 mm"), P("th_cl_z", "knee_z * 0.4", "front clamp M4 x 45 (Ø8 tube between the plates)"),
    P("th_dw_z", "knee_z * 0.4412", "seam dowel 6 x 14, clear of the plate"), P("th_dw2_z", "knee_z * 0.2824"),
    P("th_rod_gap", "1.2 mm", "linkage running clearance rule"),
    P("th_dw_top", "rod_y - rod_t / 2 - th_rod_gap", "outer dowel boss top: the rod's inner face less the running gap"),
    P("th_m3_head", "3 mm", "ISO 4762 M3 head height"), P("th_m3_cb", "6 mm", "M3 head counterbore (head 5.5 + 0.5)"),
    P("th_land", "2 mm", "flat land inside the perimeter round around each counterbore"),
    P("th_cap_r", "knee_m_bc_r + th_m3_cb / 2 + th_land", "hub cap: flat recessed disc carrying the stator screw heads"),
    P("th_cap_d", "th_r1 - sqrt(th_r1^2 - (th_cap_r - (th_hip_r - th_r1))^2)",
      "hub cap depth: the R1 round's drop at th_cap_r, so the cap floor runs out into the round on the hub arc"),
    P("th_m3_seat", "th_face_out - th_cap_d - th_m3_head - 0.3 mm", "stator M3 head seat on the Ø6 sleeve: head 0.3 below the cap floor"),
    P("th_nut_af", "13.3 mm"), P("th_port_w", "20 mm"), P("th_port_h", "16.3 mm"),
    # centres of the two side arcs (tangent to both rounds), as expressions
    P("th_rd_h", "th_rod_R - th_hip_r"), P("th_rd_k", "th_rod_R - th_knee_r"),
    P("th_rc_z", "(th_rd_h^2 - th_rd_k^2 + knee_z^2) / (2 * knee_z)"), P("th_rc_x", "sqrt(th_rd_h^2 - th_rc_z^2)"),
    # seam dowels sit on the rod-side wall: centre 3.1 inside its inner face, so the R4.5 boss merges 1.4 into the wall
    P("th_dw_in", "3.1 mm", "dowel centre inside the rod-side inner wall (RS02: x -37.4 / -39.2)"),
    P("th_dw_x", "th_rc_x - sqrt((th_rod_R - th_wall)^2 - (th_dw_z - th_rc_z)^2) + th_dw_in"),
    P("th_dw2_x", "th_rc_x - sqrt((th_rod_R - th_wall)^2 - (th_dw2_z - th_rc_z)^2) + th_dw_in"),
    P("th_fd_h", "th_fold_R + th_hip_r"), P("th_fd_k", "th_fold_R + th_knee_r"),
    P("th_fc_z", "(th_fd_h^2 - th_fd_k^2 + knee_z^2) / (2 * knee_z)"), P("th_fc_x", "sqrt(th_fd_h^2 - th_fc_z^2)"),
]
SLOPE_OUT = 2.5 / 170          # hub-cap sketch tilt (numeric: plane directions take numbers)
SLOPE_IN = 3.5 / 170
# edge picks as expressions (build.py evaluates them): the rod-side arc at z = -60, and a face plane between its values
# at the hip axis and at the knee axis
ROD_X60 = "th_rc_x - sqrt(th_rod_R^2 - (-60 mm - th_rc_z)^2)"
def face_pick(y_hip, y_knee, z): return f"{y_hip} + ({y_knee} - {y_hip}) * ({z}) / knee_z"


def profile(tag, d):
    """the four-arc profile inset by d (0 = outline): same centres, radii hip - d, knee - d, rod R - d, fold R + d.
    Returns parameter commands and the sketch-curve commands (XZ sketch: sketch y = -z)."""
    t = f"th_{tag}"; D = mm(d)
    ps = [  # tangent points
        P(f"{t}_rh_x", f"th_rc_x * (1 - (th_rod_R - {D}) / th_rd_h)"), P(f"{t}_rh_z", f"th_rc_z * (1 - (th_rod_R - {D}) / th_rd_h)"),
        P(f"{t}_rk_x", f"th_rc_x * (1 - (th_rod_R - {D}) / th_rd_k)"),
        P(f"{t}_rk_z", f"th_rc_z + (th_rod_R - {D}) * (knee_z - th_rc_z) / th_rd_k"),
        P(f"{t}_fh_x", f"th_fc_x * (th_hip_r - {D}) / th_fd_h"), P(f"{t}_fh_z", f"th_fc_z * (th_hip_r - {D}) / th_fd_h"),
        P(f"{t}_fk_x", f"th_fc_x * (th_knee_r - {D}) / th_fd_k"),
        P(f"{t}_fk_z", f"knee_z + (th_knee_r - {D}) * (th_fc_z - knee_z) / th_fd_k")]

    def mid(name, c, r, u1, u2, cw):
        """through point of the arc about c from direction u1 to u2 (unit expressions), clockwise or not: the
        direction is u2 - u1 turned by 90 deg, which holds for any span"""
        dx, dz = f"(({u2[0]}) - ({u1[0]}))", f"(({u2[1]}) - ({u1[1]}))"
        q = [P(f"{t}_{name}_l", f"sqrt({dx}^2 + {dz}^2)")]
        mx, mz = (f"-{dz}", dx) if cw else (dz, f"-{dx}")
        return q + [P(f"{t}_{name}_x", f"({c[0]}) + ({r}) * {mx} / {t}_{name}_l"),
                    P(f"{t}_{name}_z", f"({c[1]}) + ({r}) * {mz} / {t}_{name}_l")]
    uRH = ("-th_rc_x / th_rd_h", "-th_rc_z / th_rd_h"); uFH = ("th_fc_x / th_fd_h", "th_fc_z / th_fd_h")
    uFK = ("th_fc_x / th_fd_k", "(th_fc_z - knee_z) / th_fd_k"); uRK = ("-th_rc_x / th_rd_k", "(knee_z - th_rc_z) / th_rd_k")
    ps += mid("mh", ("0 mm", "0 mm"), f"th_hip_r - {D}", uRH, uFH, True)
    ps += mid("mf", ("th_fc_x", "th_fc_z"), f"th_fold_R + {D}", ("-" + uFH[0], "-(" + uFH[1] + ")"),
              ("-" + uFK[0], "-(" + uFK[1] + ")"), False)
    ps += mid("mk", ("0 mm", "knee_z"), f"th_knee_r - {D}", uFK, uRK, True)
    ps += mid("mr", ("th_rc_x", "th_rc_z"), f"th_rod_R - {D}", uRK, uRH, True)
    pt = lambda k: [f"{t}_{k}_x", f"-({t}_{k}_z)"]
    arc = lambda a, m, b: C("sketch.arc.three_point", start=pt(a), through=pt(m), end=pt(b))
    return ps, [arc("rh", "mh", "fh"), arc("fh", "mf", "fk"), arc("fk", "mk", "rk"), arc("rk", "mr", "rh")]


def face_y(base, knee, z):
    return f"{base} + ({knee} - {base}) * ({z}) / knee_z"


def wedge(name, pts):
    return [C("sketch.create", plane="YZ", name=f"{name}Sketch"), C("sketch.line", points=pts, closed=True), C("sketch.finish")]


def knee_cap(name, body, side):
    """shallow dome about the knee axis, crown th_cap_h above the face plane; one fair spline that meets the slanted
    face at about 3 deg and runs just below it, so it blends without a fillet"""
    face, sg = ("th_face_knee", "+") if side > 0 else ("th_in_knee", "-")
    rise = ((0, 1), (0.3, 0.93), (0.55, 0.72), (0.75, 0.42), (0.9, 0.17), (1.0, 0.05), (1.1, 0.0), (1.2, -0.07))
    prof = [[f"th_cap_ro * {t}" if t else "0 mm", f"{face} {sg} th_cap_h * {k}"] for t, k in rise]
    base = f"{face} {'-' if side > 0 else '+'} 2 mm"
    return [C("sketch.create", plane="XY", offset="knee_z", name=f"{name}Sketch"),
            C("sketch.spline.fit_point", points=prof),
            C("sketch.line", points=[prof[-1], ["th_cap_ro * 1.2", base], ["0 mm", base], prof[0]]),
            C("sketch.finish"),
            C("solid.revolve", sketch=f"{name}Sketch", axis={"origin": [0, 0, "knee_z"], "dir": [0, 1, 0]}, angle="360 deg",
              operation="join", targets=[body], name=name)]


def ring_cut(name, r, y0, y1):
    """cut everything outside radius r about the hip axis between y0 and y1"""
    return [C("sketch.create", plane="XZ", offset=y0, name=f"{name}Sketch"),
            C("sketch.rectangle.two_point", p0=["-300 mm", "-120 mm"], p1=["300 mm", "400 mm"]),
            C("sketch.circle.center", center=["0 mm", "0 mm"], radius=r), C("sketch.finish"),
            C("solid.extrude", profiles=[{"point": [250, 300]}], distance=f"({y1}) - ({y0})", operation="cut", name=name)]


def thigh_form(B):
    """the one primary solid: profile extrude, outboard and inboard face planes, barrel, R1 rounds, knee caps"""
    ps, curves = profile("o", 0.0)
    fo = lambda z: face_y("th_face_out", "th_face_knee", z)
    fi = lambda z: face_y("cheek_in_y0", "th_in_knee", z)
    cmds = ps + [C("sketch.create", plane="XZ", offset="th_web_y0", name="Profile")] + curves + [C("sketch.finish"),
        C("solid.extrude", sketch="Profile", distance="th_face_knee + 4 mm - th_web_y0", operation="new", body_name=B, name="Form")]
    cmds += wedge("OutFace", [[fo("60 mm"), "60 mm"], [fo("knee_z - 60 mm"), "knee_z - 60 mm"],
                              ["th_face_knee + 20 mm", "knee_z - 60 mm"], ["th_face_knee + 20 mm", "60 mm"]])
    cmds += [C("solid.extrude", sketch="OutFaceSketch", distance="300 mm", direction="symmetric", operation="cut", targets=[B], name="OutFace"),
             C("solid.fillet", edges=[[ROD_X60, face_pick("th_face_out", "th_face_knee", "-60 mm"), -60]], radius="th_r1", name="EdgeOut")]
    # inboard: the barrel on the cup seam inside the hip round, the limb's inboard face one plane outside it
    cmds += ring_cut("Barrel", "th_hip_r", "th_web_y0 - 1 mm", "th_in_knee")
    cmds += wedge("InFace", [["th_in_knee", "knee_z"], [fi("60 mm"), "60 mm"], ["th_in_knee", "60 mm"]])
    cmds += [C("solid.extrude", sketch="InFaceSketch", distance="300 mm", direction="symmetric", operation="new",
               body_name="InFaceTool", name="InFaceTool"),
             cyl("InFaceKeepBarrel", (0, 0, 0), "th_face_out", r="th_hip_r", targets=["InFaceTool"]),
             C("solid.combine", target=B, tools=["InFaceTool"], operation="cut", name="InFace"),
             cyl("HubDisc", (0, 0, 0), "th_web_y0 + 0.5 mm", r="hub_r", op="join", targets=[B]),
             C("solid.fillet", edges=[[0, face_pick("cheek_in_y0", "th_in_knee", "-th_hip_r"), "-th_hip_r"]], radius="th_r2", name="EdgeBarrel"),
             C("solid.fillet", edges=[[ROD_X60, face_pick("cheek_in_y0", "th_in_knee", "-60 mm"), -60]], radius="th_r1", name="EdgeIn")]
    cmds += knee_cap("KneeCapOut", B, 1) + knee_cap("KneeCapIn", B, -1)
    return cmds


def fork_cut(y0, y1, name):
    """the band arch limited at the rear to x >= th_slot_x (rod stem extreme less the gap), plus the circle swept by the
    rocker horn boss about the knee (crank_r + sh_boss_r + gap); the fold side keeps the full band"""
    zb = "(knee_z - sqrt(th_band_r^2 - th_slot_x^2))"
    A = ["th_band_xo", "-(knee_z + sqrt(th_band_r^2 - th_band_xo^2))"]
    D = ["th_band_xo", "-th_band_zf"]; S1 = ["th_slot_x", "-th_band_zf"]; S2 = ["th_slot_x", f"-{zb}"]
    return [P("th_slot_x", "-(crank_r + 4.75 mm + th_rod_gap)", "rear slot edge: pushrod stem extreme + gap"),
            P("th_horn_R", "crank_r + 11.25 mm + th_rod_gap", "rocker horn boss (shin sh_boss_r 11.25) sweep about the knee + gap"),
            C("sketch.create", plane="XZ", offset=y0, name=f"{name}Sketch"),
            C("sketch.arc.three_point", start=A, through=["th_band_r", "-knee_z"], end=["0 mm", "-knee_z + th_band_r"]),
            C("sketch.arc.three_point", start=["0 mm", "-knee_z + th_band_r"],
              through=["-th_band_r * sin(20 deg)", "-knee_z + th_band_r * cos(20 deg)"], end=S2),
            C("sketch.line", points=[S2, S1, D, A]), C("sketch.finish"),
            C("solid.extrude", distance=f"{y1} - ({y0})", operation="cut", name=f"{name}Arch"),
            C("solid.cylinder", radius="th_horn_R", height=f"{y1} - ({y0})", base=["0 mm", y0, "knee_z"], axis="Y",
              operation="cut", name=f"{name}Horn"),
            C("solid.box", length="200 mm", width=f"{y1} - ({y0})", height="80 mm",
              center=["0 mm", f"(({y0}) + ({y1}))/2", "knee_z - 40 mm"], operation="cut", name=name)]


def cavity(tool, y0, y1, keeps):
    """the shell's hollow: the profile inset by the wall, between y0 and y1, above the band floor, minus keep columns"""
    ps, curves = profile("c", 3.0)
    return ps + [C("sketch.create", plane="XZ", offset=y0, name=f"{tool}Sketch")] + curves + [C("sketch.finish"),
        C("solid.extrude", sketch=f"{tool}Sketch", distance=f"({y1}) - ({y0})", operation="new", body_name=tool, name=tool),
        C("solid.box", length="300 mm", width="200 mm", height="200 mm", center=["0 mm", "60 mm", "th_band_zf - 100 mm"],
          operation="cut", targets=[tool], name=f"{tool}Floor")] + keeps


def plate_sketch(name, y_expr):
    pts = json.loads((ROOT / "scratch/knee_end/plate_outline.json").read_text())["pocket_xz"]
    sp = [[mm(x), f"-(knee_z * {-z / 170:.6f})"] for x, z in pts]
    return [C("sketch.create", plane="XZ", offset=y_expr, name=name), C("sketch.spline.fit_point", points=sp, periodic=True), C("sketch.finish")]


def hexagon(cx, cz, af, a0):
    r = f"({af}) / sqrt(3)"
    return [[f"{cx} + {r} * {math.cos(math.radians(a0 + 60 * k)):.6f}", f"-({cz} + {r} * {math.sin(math.radians(a0 + 60 * k)):.6f})"] for k in range(6)]


# stator screws through the outer shell: the four holes of the knee motor's pattern on the forward half, at +-a and +-3a,
# a = 180 deg / knee_m_n (patterns are symmetric about +x: RS02 20 / 60 deg, RS06 22.5 / 67.5 deg)
STATOR_A = ["(180 deg / knee_m_n)", "(3 * 180 deg / knee_m_n)", "(-3 * 180 deg / knee_m_n)", "(-180 deg / knee_m_n)"]


def thigh_inner():
    B = "ThighInner"
    cmds = list(THIGH) + thigh_form(B)
    cmds += [C("solid.box", length="300 mm", width="100 mm", height="400 mm", center=["0 mm", "th_collar_y1 + 50 mm", "-100 mm"],
               operation="cut", targets=[B], name="InnerSide")]
    cmds += cavity("CavTool", "th_pl_in0", "th_collar_y1 + 1 mm", [
        cyl("CavKeepBarrel", (0, "-1 mm", 0), "th_collar_y1 + 3 mm", r="th_hip_r", targets=["CavTool"]),
        cyl("CavKeepClamp", ("th_cl_x", "-1 mm", "th_cl_z"), "80 mm", r="6.5 mm", targets=["CavTool"]),
        cyl("CavKeepDowel", ("th_dw_x", "-1 mm", "th_dw_z"), "80 mm", r="4.5 mm", targets=["CavTool"]),
        cyl("CavKeepDowel2", ("th_dw2_x", "-1 mm", "th_dw2_z"), "80 mm", r="4.5 mm", targets=["CavTool"]),
        C("solid.combine", target=B, tools=["CavTool"], operation="cut", name="Cavity")])
    cmds += fork_cut("cheek_in_y1", "th_collar_y1 + 4 mm", "Fork")
    cmds += [cyl("CradleBore", (0, "hub_t - th_gap", 0), "th_collar_y1 - hub_t + th_gap + 1 mm", r="th_bore_r"),
             cyl("CollarBore", (0, "th_rim_y", 0), "stator_ring_t + 2 mm", r="th_collar_ri"),
             C("sketch.create", plane="XZ", offset="th_rim_y", name="NotchSketch"),
             C("sketch.line", points=[["th_collar_ri - 2 mm", "-th_notch_w/2"], ["th_hip_r + 2 mm", "-th_notch_w/2"],
                                      ["th_hip_r + 2 mm", "th_notch_w/2"], ["th_collar_ri - 2 mm", "th_notch_w/2"]], closed=True),
             C("sketch.finish"),
             C("solid.extrude", distance="th_collar_y1 - th_rim_y + 1 mm", operation="cut", name="LugNotch"),
             C("solid.pattern.circular", features=["LugNotch"], axis="Y", count=3, name="LugNotches")]
    for k, a in enumerate(("knee_port_a", "(knee_port_a + 180 deg)")):    # the knee motor's two sockets (params knee_port_a)
        cmds += [C("sketch.create", plane={"origin": [f"(th_hip_r + 2 mm) * cos({a})", 0, f"(th_hip_r + 2 mm) * sin({a})"],
                                           "x_dir": [f"-sin({a})", 0, f"cos({a})"], "y_dir": [0, 1, 0]}, name=f"CablePort{k}Sketch"),
                 C("sketch.rectangle.rounded", p0=["-th_port_w/2", "hub_t - th_gap"], p1=["th_port_w/2", "hub_t - th_gap + th_port_h"], radius="3 mm"),
                 C("sketch.finish"),
                 C("solid.extrude", distance="th_hip_r + 3 mm - th_bore_r", operation="cut", name=f"CablePort{k}")]
    cmds += [cyl("HubHole", ("output_bc_r", "-1 mm", 0), "hub_t + 2 mm", d="m4_clear"),
             cyl("HubCbore", ("output_bc_r", "5.5 mm", 0), "hub_t - 4.5 mm", d="8.5 mm"),
             C("solid.pattern.circular", features=["HubHole", "HubCbore"], axis="Y", count=6, name="HubScrews"),
             cyl("CentreHole", (0, "-1 mm", 0), "hub_t + 2 mm", d="10 mm"),
             cyl("ClampBore", ("th_cl_x", "th_pl_in0", "th_cl_z"), "th_collar_y1 - th_pl_in0 + 1 mm", d="sleeve_od + 0.1 mm"),
             cyl("DowelHole", ("th_dw_x", "th_collar_y1 - 7 mm", "th_dw_z"), "8 mm", d="5.95 mm"),
             cyl("DowelHole2", ("th_dw2_x", "th_collar_y1 - 7 mm", "th_dw2_z"), "8 mm", d="5.95 mm"),
             C("sketch.create", plane="XZ", offset="th_pl_in0", name="ClampNutSketch"),
             C("sketch.line", points=hexagon("th_cl_x", "th_cl_z", "7.1 mm", 30), closed=True), C("sketch.finish"),
             C("solid.extrude", distance="th_pl_in0 - cheek_in_y0 + 6 mm", direction="negative", operation="cut", name="ClampNutPocket"),
             cyl("KneeHole", (0, "th_in_knee - th_cap_h - 2 mm", "knee_z"), "cheek_in_y1 - th_in_knee + th_cap_h + 3 mm", d="knee_bolt_d + 0.2 mm"),
             C("sketch.create", plane="XZ", offset="th_pl_in0", name="KneeNutSketch"),
             C("sketch.line", points=hexagon("0 mm", "knee_z", "th_nut_af", 0), closed=True), C("sketch.finish"),
             C("solid.extrude", distance="th_pl_in0 - th_in_knee + th_cap_h + 2 mm", direction="negative", operation="cut", name="KneeNutPocket")]
    cmds += plate_sketch("PlatePocketSketch", "th_pl_in0") + [C("solid.extrude", distance="th_pl_t + 1 mm", operation="cut", name="PlatePocket"),
             C("material.assign", bodies=[B], material="PLA"), C("appearance.assign", bodies=[B], color="#c4622d")]
    meta = {"bodies": [B], "mirror_y": True, "material": "PETG-CF print (PLA stand-in)",
            "generator": "scratch/leg_layout/leg_layout.py",
            "process": "FDM, parting face (y th_collar_y1) on the bed; cavity, cradle and pockets open to +Y; no supports inside",
            "setups": "CNC variant: +Y (parting face: cavity, cradle bore, collar, notches, plate pocket, dowel holes, clamp bore), "
                      "-Y (inboard face: hub screws, centre hole, clamp nut hex, knee nut hex, knee hole), radial cable ports from "
                      "the 120 / 300 deg directions; outer form 3-axis with a ball end mill from -Y"}
    return {"meta": meta, "commands": cmds}


def thigh_outer():
    B = "ThighOuter"
    cmds = list(THIGH) + [P("to_knee_seat", "th_pl_out1", "M8 knee bolt head seat on the outer fork plate")] + thigh_form(B)
    cmds += [C("solid.box", length="300 mm", width="100 mm", height="400 mm", center=["0 mm", "to_skirt_y0 - 50 mm", "-100 mm"],
               operation="cut", targets=[B], name="OuterSide")]
    keeps = [cyl(f"CavKeepBoss{i}", (f"knee_m_bc_r * cos{a}", "to_skirt_y0 - 2 mm", f"knee_m_bc_r * sin{a}"), "60 mm",
                 r="5.2 mm", targets=["CavTool"]) for i, a in enumerate(STATOR_A, 1)]
    keeps += [cyl("CavKeepClamp", ("th_cl_x", "to_skirt_y0 - 2 mm", "th_cl_z"), "60 mm", r="8.5 mm", targets=["CavTool"]),
              cyl("CavKeepDowel", ("th_dw_x", "to_skirt_y0 - 2 mm", "th_dw_z"), "th_dw_top - to_skirt_y0 + 2 mm", r="4.5 mm", targets=["CavTool"]),
              cyl("CavKeepDowel2", ("th_dw2_x", "to_skirt_y0 - 2 mm", "th_dw2_z"), "th_dw_top - to_skirt_y0 + 2 mm", r="4.5 mm", targets=["CavTool"]),
              C("solid.combine", target=B, tools=["CavTool"], operation="cut", name="Cavity")]
    cmds += cavity("CavTool", "to_skirt_y0 - 1 mm", "th_face_out - th_wall", keeps)
    cmds += fork_cut("th_collar_y1", "cheek_out_y0", "Fork")
    for i, a in enumerate(STATOR_A, 1):
        b = lambda y: (f"knee_m_bc_r * cos{a}", y, f"knee_m_bc_r * sin{a}")
        cmds += [cyl(f"StatorTube{i}", b("th_collar_y1"), "th_m3_seat - th_collar_y1", d="6.1 mm"),
                 cyl(f"StatorCbore{i}", b("th_m3_seat"), "20 mm", d="th_m3_cb")]
    cmds += [cyl("ClampBore", ("th_cl_x", "th_collar_y1", "th_cl_z"), "th_pl_out1 - th_collar_y1", d="sleeve_od + 0.1 mm"),
             cyl("ClampCbore", ("th_cl_x", "th_pl_out1", "th_cl_z"), "20 mm", d="12.6 mm"),
             cyl("DowelBore", ("th_dw_x", "th_collar_y1", "th_dw_z"), "th_dw_top - th_collar_y1 + 1 mm", d="6.05 mm"),
             cyl("DowelBore2", ("th_dw2_x", "th_collar_y1", "th_dw2_z"), "th_dw_top - th_collar_y1 + 1 mm", d="6.05 mm"),
             cyl("KneeHole", (0, "cheek_out_y0 - 1 mm", "knee_z"), "to_knee_seat - cheek_out_y0 + 2 mm", d="knee_bolt_d + 0.2 mm"),
             cyl("KneeHeadRecess", (0, "to_knee_seat", "knee_z"), "th_face_knee + th_cap_h - to_knee_seat + 2 mm", r="7.25 mm")]
    cmds += plate_sketch("PlatePocketSketch", "cheek_out_y0 - 1 mm") + [
        C("solid.extrude", distance="th_pl_t + 1 mm", operation="cut", name="PlatePocket")]
    # hub cap: flat disc th_cap_r, th_cap_d deep, cut square to the slanted face: the stator screw lands (function), and its
    # rim is the cap reveal on the flat face (look)
    n = math.hypot(SLOPE_OUT, 1.0)
    cmds += [C("sketch.create", plane={"origin": [0, "th_face_out", 0], "x_dir": [1, 0, 0], "y_dir": [0, round(SLOPE_OUT / n, 9), round(-1 / n, 9)]},
               name="HubRevealSketch"),
             C("sketch.circle.center", center=["0 mm", "0 mm"], radius="th_cap_r"), C("sketch.finish"),
             C("solid.extrude", sketch="HubRevealSketch", distance="th_cap_d", direction="negative", operation="cut", name="HubCap"),
             C("material.assign", bodies=[B], material="PLA"), C("appearance.assign", bodies=[B], color="#c4622d")]
    meta = {"bodies": [B], "mirror_y": True, "material": "PETG-CF print (PLA stand-in)",
            "generator": "scratch/leg_layout/leg_layout.py",
            "process": "FDM, parting face (y to_skirt_y0) on the bed; cavity, sleeve tubes and plate pocket open to -Y",
            "setups": "CNC variant: -Y (parting face: cavity, plate pocket, sleeve and dowel bores), +Y (outboard face: stator and "
                      "clamp counterbores, knee head recess, hub reveal; the outboard face is one plane); outer form 3-axis ball end mill"}
    return {"meta": meta, "commands": cmds}


# ---- shin -----------------------------------------------------------------------------------------------------------
sys.path.insert(0, str(ROOT / "scratch/knee_brg"))
import gen_shin as GS                     # interface features only: bearing seats, horn gap, rod fan, clamp stack, hex
SHIN = [
    P("sl_knee_r", "21.5 mm", "knee round: the thigh's knee circle (6201 seat R16 + 5.5 wall)"),
    P("sl_ank_r", "12 mm", "ankle round: half the 24 mm foot interface width, centred on the ankle face sh_bz"),
    P("sl_front_R", mm(K["sl_front_R"]), "front convex arc: tautest arc keeping 2.5 skin over the spine and a 2 mm land inside R1 round each clamp counterbore (computed)"),
    P("sl_rear_R", mm(K["sl_rear_R"]), f"rear concave arc: bow {SHIN_BOW} mm below the straight line (look), limited by the spine skin"),
    P("sl_r1", "5 mm", "R1 perimeter round (thigh family)"),
    P("sl_t_ank", "26 mm", "thickness at the ankle face: the foot interface (spine tang 12.7 + 6.65 skins)"),
    P("sl_drop", "(shin_y1 - shin_y0 - sl_t_ank) / 2", "face drop from the knee (cheek gap 32.8) to the ankle"),
    P("sl_crown_R", "((knee_z - sh_bz)^2 + sl_drop^2) / (2 * sl_drop)", "lengthwise face crown: flat over the 6201 seats, ankle thickness at sh_bz"),
    P("sl_L", "knee_z - sh_bz"),
    # front convex arc centre (internally tangent to both rounds, centre at -x) and rear concave arc centre (externally)
    P("sl_fdk", "sl_front_R - sl_knee_r"), P("sl_fda", "sl_front_R - sl_ank_r"),
    P("sl_fcz", "(sl_fda^2 - sl_fdk^2 - sl_L^2) / (2 * sl_L)"), P("sl_fcx", "-sqrt(sl_fdk^2 - sl_fcz^2)"),
    P("sl_rdk", "sl_rear_R + sl_knee_r"), P("sl_rda", "sl_rear_R + sl_ank_r"),
    P("sl_rcz", "(sl_rda^2 - sl_rdk^2 - sl_L^2) / (2 * sl_L)"), P("sl_rcx", "-sqrt(sl_rdk^2 - sl_rcz^2)"),
]


def arc_mid(tag, c, r, u1, u2, cw):
    dx, dz = f"(({u2[0]}) - ({u1[0]}))", f"(({u2[1]}) - ({u1[1]}))"
    mx, mz = (f"-{dz}", dx) if cw else (dz, f"-{dx}")
    return [P(f"{tag}_l", f"sqrt({dx}^2 + {dz}^2)"), P(f"{tag}_x", f"({c[0]}) + ({r}) * {mx} / {tag}_l"),
            P(f"{tag}_z", f"({c[1]}) + ({r}) * {mz} / {tag}_l")]


def shin_profile():
    """knee round, horn (boss about the rocker pin, tangent lines), rear concave arc, ankle round, front convex arc.
    Directions are unit expressions from each centre; z is world z relative to the knee centre where noted."""
    ps = []
    cK, cA = ("0 mm", "knee_z"), ("0 mm", "sh_bz")
    cF = ("sl_fcx", "knee_z + sl_fcz"); cR = ("sl_rcx", "knee_z + sl_rcz")
    uKF = ("-sl_fcx / sl_fdk", "-sl_fcz / sl_fdk")                       # front arc centre -> knee centre (= F_K dir)
    uAF = ("-sl_fcx / sl_fda", "(sh_bz - knee_z - sl_fcz) / sl_fda")      # front arc centre -> ankle centre
    uKR = ("sl_rcx / sl_rdk", "sl_rcz / sl_rdk")                          # knee centre -> rear arc centre (= R_K dir)
    uAR = ("sl_rcx / sl_rda", "(knee_z + sl_rcz - sh_bz) / sl_rda")       # ankle centre -> rear arc centre
    a1, a2 = "(crank_phase - sh_al)", "(crank_phase + sh_al)"
    ps += [P("sl_fk_x", f"sl_knee_r * {uKF[0]}"), P("sl_fk_z", f"knee_z + sl_knee_r * {uKF[1]}"),
           P("sl_fa_x", f"sl_ank_r * {uAF[0]}"), P("sl_fa_z", f"sh_bz + sl_ank_r * {uAF[1]}"),
           P("sl_rk_x", f"sl_knee_r * {uKR[0]}"), P("sl_rk_z", f"knee_z + sl_knee_r * {uKR[1]}"),
           P("sl_ra_x", f"sl_ank_r * {uAR[0]}"), P("sl_ra_z", f"sh_bz + sl_ank_r * {uAR[1]}"),
           P("sl_t1_x", f"sl_knee_r * cos{a1}"), P("sl_t1_z", f"knee_z + sl_knee_r * sin{a1}"),
           P("sl_t2_x", f"sl_knee_r * cos{a2}"), P("sl_t2_z", f"knee_z + sl_knee_r * sin{a2}"),
           P("sl_b1_x", f"crank_px + sh_boss_r * cos{a1}"), P("sl_b1_z", f"knee_z + crank_pz + sh_boss_r * sin{a1}"),
           P("sl_b2_x", f"crank_px + sh_boss_r * cos{a2}"), P("sl_b2_z", f"knee_z + crank_pz + sh_boss_r * sin{a2}")]
    u1 = (f"cos{a1}", f"sin{a1}"); u2 = (f"cos{a2}", f"sin{a2}")
    ps += arc_mid("sl_m1", cK, "sl_knee_r", uKF, u1, False)                       # knee round, front, up to the horn
    ps += arc_mid("sl_m2", ("crank_px", "knee_z + crank_pz"), "sh_boss_r", u1, u2, False)   # horn boss
    ps += arc_mid("sl_m3", cK, "sl_knee_r", u2, uKR, False)                       # knee round, rear
    neg = lambda u: (f"-({u[0]})", f"-({u[1]})")
    ps += arc_mid("sl_m4", cR, "sl_rear_R", neg(uKR), neg(uAR), True)             # rear concave arc
    ps += arc_mid("sl_m5", cA, "sl_ank_r", uAR, uAF, False)                       # ankle round, bottom
    ps += arc_mid("sl_m6", cF, "sl_front_R", uAF, uKF, False)                     # front convex arc
    pt = lambda k: [f"sl_{k}_x", f"-(sl_{k}_z)"]
    arc = lambda a, m, b: C("sketch.arc.three_point", start=pt(a), through=pt(m), end=pt(b))
    line = lambda a, b: C("sketch.line", points=[pt(a), pt(b)])
    return ps, [arc("fk", "m1", "t1"), line("t1", "b1"), arc("b1", "m2", "b2"), line("b2", "t2"), arc("t2", "m3", "rk"),
                arc("rk", "m4", "ra"), arc("ra", "m5", "fa"), arc("fa", "m6", "fk")]


def shin_form(B):
    ps, curves = shin_profile()
    cmds = ps + [C("sketch.create", plane="XZ", offset="shin_y0", name="ShinProfile")] + curves + [C("sketch.finish"),
        C("solid.extrude", sketch="ShinProfile", distance="shin_y1 - shin_y0", operation="new", body_name=B, name="ShinForm"),
        C("solid.cylinder", radius="sl_crown_R", height="200 mm", base=["-100 mm", "shin_y1 - sl_crown_R", "knee_z"], axis="X",
          operation="intersect", targets=[B], name="CrownOut"),
        C("solid.cylinder", radius="sl_crown_R", height="200 mm", base=["-100 mm", "shin_y0 + sl_crown_R", "knee_z"], axis="X",
          operation="intersect", targets=[B], name="CrownIn"),
        C("solid.fillet", edges=[[-17.0, "shin_y1 - 0.5 mm", -230]], radius="sl_r1", name="ShinEdgeOut"),
        C("solid.fillet", edges=[[-17.0, "shin_y0 + 0.5 mm", -230]], radius="sl_r1", name="ShinEdgeIn"),
        C("solid.box", length="200 mm", width="100 mm", height="100 mm", center=["0 mm", "shin_split_y", "sh_bz - 50 mm"],
          operation="cut", targets=[B], name="AnkleFace"),
        C("solid.cylinder", radius="sh_stub_r", height="sh_bz - sh_stub_z0 + 2 mm", base=["0 mm", "shin_split_y", "sh_stub_z0"],
          axis="Z", operation="join", targets=[B], name="FootStub")]
    return cmds


def shin_half(inner):
    B = "ShinInner" if inner else "ShinOuter"
    over = {"sh_boss_r": "sh_cb_d / 2 + 2 mm + sl_r1"}    # horn boss: pivot counterbore + 2 land + R1 (was 10.5)
    loc = [(n, over.get(n, e)) for n, e in GS.LOCAL]
    loc.sort(key=lambda t: t[0] != "sh_cb_d")          # sh_cb_d (a constant) first: the boss radius refers to it
    cmds = [C("parameters.add", name="sl_r1", expression="5 mm")] + [C("parameters.add", name=n, expression=e) for n, e in loc] + \
           [c for c in SHIN if c["params"]["name"] != "sl_r1"] + shin_form(B)
    cy = "shin_split_y + 100 mm" if inner else "shin_split_y - 100 mm"
    cmds += [C("solid.box", length="400 mm", width="200 mm", height="600 mm", center=["0 mm", cy, "knee_z"], operation="cut",
               targets=[B], name="SplitTrim")]
    gy, gd = ("sh_gap0", "shin_split_y - sh_gap0 + 1 mm") if inner else ("shin_split_y - 1 mm", "sh_gap1 - shin_split_y + 1 mm")
    cmds += GS.poly_sketch("HornGapSketch", gy, GS.horn_gap_pts()) + [C("solid.extrude", distance=gd, operation="cut", name="HornGap")]
    cmds += GS.poly_sketch("RodSweepSketch", gy, GS.fan_pts()) + [C("solid.extrude", distance=gd, operation="cut", name="RodSweep")]
    cy_ = GS.cyl_y
    cmds += [cy_("BearingPocket", "sh_brg_od", "0 mm", "knee_z", "shin_y0 - 1 mm", "sh_brg_in1 - shin_y0 + 1 mm") if inner else
             cy_("BearingPocket", "sh_brg_od", "0 mm", "knee_z", "sh_brg_out0", "shin_y1 - sh_brg_out0 + 1 mm"),
             cy_("SpacerPassage", "2*sh_shoulder_r", "0 mm", "knee_z", "shin_y0 - 1 mm", "shin_y1 - shin_y0 + 2 mm"),
             cy_("PivotBore", "pivot_sleeve_od + 0.1 mm", GS.PX, GS.PZ, "shin_y0 - 1 mm", "shin_y1 - shin_y0 + 2 mm")]
    if inner:
        cmds += [cy_("PivotNutBore", "sh_cb_d", GS.PX, GS.PZ, "shin_y0 - 1 mm", "sh_seat_in - sh_hex_h - shin_y0 + 1 mm")]
        cmds += GS.poly_sketch("PivotHexSketch", "sh_seat_in - sh_hex_h", GS.hex_pts(GS.PX, GS.PZ), "sh_hex_cr")
        cmds += [C("solid.extrude", distance="sh_hex_h", operation="cut", name="PivotHex")]
    else:
        cmds += [cy_("PivotHeadBore", "sh_cb_d", GS.PX, GS.PZ, "sh_seat_out", "shin_y1 - sh_seat_out + 1 mm")]
    for i, zc in ((1, "sh_cl_z1"), (2, "sh_cl_z2")):
        cx = f"sh_bow * {math.sin(math.pi * (GS.S_CL1 if i == 1 else GS.S_CL2)):.4f}"
        dy = "" if i == 1 else " - sh_cl2_dy"
        si, so = f"(sh_cl_seat_in{dy})", f"(sh_cl_seat_out{dy})"
        cmds += [cy_(f"ClampSleeve{i}", "sleeve_od + 0.1 mm", cx, zc, si, f"{so} - {si}")]
        if inner:
            cmds += [cy_(f"ClampNutBore{i}", "sh_cb_d", cx, zc, "shin_y0 - 1 mm", f"{si} - sh_hex_h - shin_y0 + 1 mm")]
            cmds += GS.poly_sketch(f"ClampHexSketch{i}", f"{si} - sh_hex_h", GS.hex_pts(cx, zc), "sh_hex_cr")
            cmds += [C("solid.extrude", distance="sh_hex_h", operation="cut", name=f"ClampHex{i}")]
        else:
            cmds += [cy_(f"ClampHeadBore{i}", "sh_cb_d", cx, zc, so, "sh_cb_h + sh_cl2_dy + 1 mm")]
    cmds += [cy_("FootPinHole", "m4_clear", "0 mm", "sh_pin_z", "shin_y0 - 1 mm", "shin_y1 - shin_y0 + 2 mm")]
    from spine_lib import plate_cmds
    cmds += plate_cmds("SpineTool", add_params=True, sk="SpinePocketSketch")
    cmds += [C("solid.combine", target=B, tools=["SpineTool"], operation="cut", offset="sp_cut_cl", keep_tools=False, name="SpinePocket"),
             C("material.assign", bodies=[B], material="PLA"), C("appearance.assign", bodies=[B], color="#9a9b98")]
    meta = {"bodies": [B], "mirror_y": True, "material": "PETG-CF print (PLA stand-in)", "generator": "scratch/leg_layout/leg_layout.py",
            "process": "FDM on the split face (y 71), layers parallel to XZ",
            "setups": ("split face (y 71): spine pocket, horn gap, rod fan; outer face: " +
                       ("6201 pocket D32, D22 passage, pivot and clamp nut bores + 7 AF hex, sleeve bores, foot pin hole" if inner else
                        "6201 pocket D32, D22 passage, pivot and clamp head counterbores D8.5, sleeve bores, foot pin hole") +
                       "; crowned faces and R1 round: ball end mill along Y")}
    return {"meta": meta, "commands": cmds}


# ---- foot -----------------------------------------------------------------------------------------------------------
# Wedge foot: loft from the shin's ankle face (the same 24 x 26 section with the R1 corners) through three sections
# square to the stance vertical (30 deg: the shin angle at mid-stance), intersected with the R60 sole sphere whose lowest
# point is 22 below the foot centre at stance; one R1 rim round where the sole meets the flanks.
FOOT_OLD = json.loads((ROOT / "scratch/foot/foot_old.json").read_text())
FOOT_SECT = [("xy", 30, 0.0, 24.0, 26.0, 5.0),        # = shin ankle face (sl_ank_r * 2 x sl_t_ank, R1)
             ("g", 26, -8.25, 37.5, 30.0, 11.0), ("g", 18, -6.25, 46.5, 35.0, 13.0)]
# (the former a=36 section put its rear end 6 mm under the ankle face: the loft rose above the face there)


FOOT_RIM_OLD = [[-8.4081, 53.5, -335.5147], [4.9793, 68.4839, -343.3756], [-14.8036, 88.5, -331.4706], [-32.6474, 73.2332, -315.5469],
            [-32.1512, 63.2933, -315.491], [4.8139, 63.3457, -342.8852], [4.5288, 79.8746, -342.6395], [-32.1512, 78.7069, -315.491]]

FOOT_RIM = json.loads((H / "foot_rim.json").read_text()) if (H / "foot_rim.json").exists() else []
# the rim picks were found on the nominal foot (shin_split_y 71); the foot is built about shin_split_y, so the picks follow it
FOOT_RIM = [[x, f"shin_split_y + ({y - 71.0:.4f} mm)", z] for x, y, z in FOOT_RIM]


def foot():
    st = math.radians(30); f = (math.cos(st), 0, -math.sin(st))
    cmds = [c for c in FOOT_OLD["commands"] if c["command"] == "parameters.add"]
    cmds += [P("ft_stance", "30 deg", "shin angle at mid-stance (sole flat to the ground there)"),
             P("ft_sole_R", "60 mm", "sole rolling radius over the trot contact range"),
             P("ft_low", "22 mm", "lowest sole point below the foot centre at stance"), P("ft_r1", "5 mm", "R1 rim round")]
    names = []
    for i, (kind, a, cx, L, W, R) in enumerate(FOOT_SECT):
        n = f"PadSec{i}"; names.append(n)
        if kind == "xy":
            cmds.append(C("sketch.create", plane="XY", offset=f"foot_z + {a} mm", name=n)); Y = lambda v: f"shin_split_y + {v:.4f} mm"
        else:
            org = [f"(({a} mm) - ft_low)*sin(ft_stance)", "shin_split_y", f"foot_z + (({a} mm) - ft_low)*cos(ft_stance)"]
            cmds.append(C("sketch.create", plane={"origin": org, "x_dir": [round(f[0], 9), 0, round(f[2], 9)], "y_dir": [0, 1, 0]}, name=n))
            Y = lambda v: f"{v:.4f} mm"
        hx, hy = L / 2, W / 2; k = R * math.sqrt(0.5); ic = (hx - R, hy - R); X = lambda v: f"{cx + v:.4f} mm"
        cmds += [C("sketch.line", points=[[X(hx), Y(-ic[1])], [X(hx), Y(ic[1])]]),
                 C("sketch.arc.three_point", start=[X(hx), Y(ic[1])], through=[X(ic[0] + k), Y(ic[1] + k)], end=[X(ic[0]), Y(hy)]),
                 C("sketch.line", points=[[X(ic[0]), Y(hy)], [X(-ic[0]), Y(hy)]]),
                 C("sketch.arc.three_point", start=[X(-ic[0]), Y(hy)], through=[X(-ic[0] - k), Y(ic[1] + k)], end=[X(-hx), Y(ic[1])]),
                 C("sketch.line", points=[[X(-hx), Y(ic[1])], [X(-hx), Y(-ic[1])]]),
                 C("sketch.arc.three_point", start=[X(-hx), Y(-ic[1])], through=[X(-ic[0] - k), Y(-ic[1] - k)], end=[X(-ic[0]), Y(-hy)]),
                 C("sketch.line", points=[[X(-ic[0]), Y(-hy)], [X(ic[0]), Y(-hy)]]),
                 C("sketch.arc.three_point", start=[X(ic[0]), Y(-hy)], through=[X(ic[0] + k), Y(-ic[1] - k)], end=[X(hx), Y(-ic[1])]),
                 C("sketch.finish")]
    cmds += [C("solid.loft", sections=[{"sketch": n} for n in names], leave=[{"angle": 0, "strength": 0.6}, None], operation="new",
               body_name="Foot", name="PadLoft"),
             C("solid.extrude", sketch=names[-1], distance="24 mm", direction="negative", operation="join", targets=["Foot"], name="PadSkirt"),
             C("solid.sphere", radius="ft_sole_R", center=["(ft_sole_R - ft_low)*sin(ft_stance)", "shin_split_y",
               "foot_z + (ft_sole_R - ft_low)*cos(ft_stance)"], operation="intersect", targets=["Foot"], name="SoleCap"),
             # the eight sole-rim edges (sphere / flank intersections), found once with inspect.continuity on the unrounded pad
             C("solid.fillet", edges=FOOT_RIM, radius="ft_r1", tangent_chain=False, name="SoleRim")][:None if FOOT_RIM else -1]
    rest = [c for c in FOOT_OLD["commands"] if c["command"] != "parameters.add"]
    cmds += rest[next(j for j, c in enumerate(rest) if c["params"].get("name") == "StubSocket"):]
    meta = dict(FOOT_OLD["meta"]); meta["generator"] = "scratch/leg_layout/leg_layout.py"
    meta["process"] = ("FDM/TPU print standing on the flat ankle face (sole up); sole a stance-horizontal R60 sphere, "
                       "tilted 30 deg to the ankle plane")
    return {"meta": meta, "commands": cmds}


PARTS = {"thigh_inner": thigh_inner, "thigh_outer": thigh_outer,
         "shin_inner": lambda: shin_half(True), "shin_outer": lambda: shin_half(False), "foot": foot}

if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or list(PARTS)
    for n in names:
        (ROOT / "parts" / f"{n}_wip.json").write_text(json.dumps(PARTS[n](), indent=1) + "\n")
        print(f"parts/{n}_wip.json: {len(PARTS[n]()['commands'])} commands")
    if "--build" in sys.argv:
        import build as BLD
        from concurrent.futures import ThreadPoolExecutor
        OUT = H / "wip"; OUT.mkdir(exist_ok=True)
        def one(n):
            src = json.loads((ROOT / "parts" / f"{n}_wip.json").read_text())
            r, dt = BLD.run_script(BLD.tinfox_params.resolve_picks(BLD.shared_params() + src["commands"]), save=OUT / f"{n}.sc")
            return f"{n}: {'ok' if r.returncode == 0 else 'FAILED'} {dt:.1f} s" + ("" if r.returncode == 0 else "\n" + r.stderr[-1200:])
        with ThreadPoolExecutor(4) as ex:
            for s in ex.map(one, names): print(s)
