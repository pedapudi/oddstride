#!/usr/bin/env python3
"""Generate parts/enclosure.json (or parts/enclosure_wip.json with --wip): the sculpted printed cover.

Body frame, modelled in place on the deck top. Outer form (one continuous skin):
  the form is built Z-compressed by en_k: plan outline (front corners en_rf, rear en_rr) extruded with an inward
  taper, crowned by a torus (R k*en_cry across, k*en_crx along, apex X en_cx), one constant en_sr rolling-ball round
  crown-to-wall; then solid.scale stretches it by en_k in Z about the seat. The round becomes an elliptical
  shoulder (en_sr across, en_k*en_sr tall), the crown returns to R en_cry / en_crx, the walls to en_lean.
  A short wall band, the shoulder sweeping to the crown, then shell open at the bottom (wall en_wall).
  A 12 mm base band steps in en_bb_d under a brow (thickened inside to keep the wall), a fine panel line follows
  the plan outline en_pl_in inside it, one field of parallel vent slots over both fans.
(Earlier versions: gen_cover_flank.py (flat panel + 45 deg flank), gen_cover_torus28.py (torus + R28 round).)
Four corner screw columns are joined after the shell and trimmed to the outer skin by an intersect with a copy
of the unshelled form; M4 x 10 ISO 4762 from +Z down Ø9 wells onto seats 5 mm above the deck.
"""
import json, math, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
HH = 63.0     # one-cover build: uniform band height increment (straight wall under the shoulder)
EXF, EXR = 4.0, 7.0   #     # one-cover build: front and rear ends each move out (4.5 for the 258 stack in 249, +1.0: the base band (inner at 5.6 from the outer face) must clear the outer posts and the PCB corners)
C = []
def cmd(c, **p): C.append({"command": c, "params": p})
def par(n, e, unit=None):
    d = {"name": n, "expression": e}
    if unit is not None: d["unit"] = unit
    cmd("parameters.add", **d)

# default values (used only for edge/face pick points, which must be plain numbers)
X0, X1, HY, Z0, TOP = -145.0 - EXR, 112.5 + EXF, 97.0, 49.25 + 3.175, 113.0 + HH
RF, RR, SR, LEAN, WALL, K = 48.0, 48.0, 20.0, 1.5, 3.0, 2.2
CRY, CRX, CX = 820.0, 2200.0, 32.0
BB_H, BB_D = 12.0, 2.2
T = math.tan(math.radians(LEAN))

# ---- parameters ----
par("en_h", "63 mm")                    # ONE-COVER: band height increment
par("en_exf", "4 mm"); par("en_exr", "7 mm")   # ONE-COVER: front / rear ends move out (rear more: the roof falls away from the apex at X 32, so the rear shoulder starts lower)
par("en_x0", "-145 mm - en_exr")                 # rear face (deck rear edge is -145.45)
par("en_x1", "112.5 mm + en_exf")                # front face ("front"): R48 front corner + band ring clear the bay bracket head at (92, -75); head cradle starts at X 117
par("en_hy", "97 mm")                   # half-width at the seat (deck may widen to +-100)
par("en_z0", "deck_z + sheet_t")        # seat on the deck top
par("en_top", "113 mm + en_h")                 # crown apex height ("crown")
par("en_rf", "48 mm"); par("en_rr", "48 mm")       # plan corner radii front / rear
par("en_cry", "820 mm"); par("en_crx", "2200 mm"); par("en_cx", "32 mm")   # crown radii across Y / along X, apex X
par("en_tw", "130 mm")                  # half-width of the crown tool
par("en_sr", "20 mm")                   # shoulder: en_sr across, en_k * en_sr tall (elliptical)
par("en_k", "2.2", unit="")             # vertical stretch of the shoulder (and build compression)
par("en_ht", "(en_top - en_h - en_z0) / en_k")   # compressed form height, independent of en_h
par("en_zf", "en_z0 + en_h / en_k")      # compressed seat plane: the stretch maps it to en_z0 + en_h  # compressed height
par("en_lean", "1.5 deg")               # inward wall lean = draft for a straight pull along +Z
par("en_leanc", "atan(en_k * tan(en_lean))")   # compressed wall lean
par("en_wall", "3 mm")
# screw columns: M4 x 10 ISO 4762 from +Z, Ø9 key/head well, seat 5 above the deck, column Ø14
par("en_col_r", "7 mm"); par("en_well_d", "9 mm"); par("en_seat", "5 mm")
par("en_rib_w", "6 mm")
par("en_cf_x", "77.4 mm"); par("en_cf_y", "78.4 mm")   # front columns at the deck taps
par("en_cf_d", "sqrt((en_cf_x - (en_x1 - en_rf))^2 + (en_cf_y - (en_hy - en_rf))^2)")   # radius from the front corner-arc centre
par("en_cr_x", "-80 mm"); par("en_cr_y", "80 mm")   # rear columns on the side walls at the deck taps (clear of the logic XT60 zone)
# cable gates (bottom edge notches), rear seat step over the deck-to-frame M4 heads
par("en_gf_hy", "44 mm"); par("en_gf_h", "20 mm")
par("en_gr_hy", "30 mm"); par("en_gr_h", "15.5 mm"); par("en_gate_r", "4 mm")
par("en_hd_x", "-(frame_face_x - frame_t/2)")     # rear deck screw heads (Ø7 x 4) at X -138.95
par("en_st_hy", "72 mm + 4 mm")                    # step covers the |Y| 56 and 72 heads (88 lies outside the corner)
par("en_st_h", "4.6 mm")
# display window, control accent, fans, label
par("en_disp_x", "52 mm"); par("en_disp_lx", "40 mm"); par("en_disp_ly", "25 mm"); par("en_disp_r", "3 mm")
par("en_disp_rw", "3 mm"); par("en_disp_rd", "1.6 mm")   # display frame recess: 3 mm border, floor en_disp_rd below the apex height
par("en_acc_x", "14 mm"); par("en_acc_y", "0 mm"); par("en_acc_d", "10 mm"); par("en_acc_h", "1.6 mm")   # on the centreline behind the display, ~1.5 deep
par("en_vx", "-90 mm"); par("en_vl", "56 mm"); par("en_vw", "2.2 mm"); par("en_vp", "5 mm")   # vent field over both fans (X -92, Y +-23)
cmd("parameters.add", name="en_vn", expression="14", unit="")
par("en_bb_h", "12 mm"); par("en_bb_d", "2.2 mm"); par("en_bb_t", "3.4 mm")   # base band: height, step-in, band wall
par("en_pl_in", "23 mm"); par("en_pl_w", "0.8 mm"); par("en_pl_d", "0.4 mm")   # roof panel line: inset from the plan outline, width, depth
par("en_lb_x", "-20 mm"); par("en_lb_z", "en_z0 + 3 mm"); par("en_lb_h", "6 mm"); par("en_lb_d", "0.4 mm")   # label in the base band


def inset(name, z, d):
    outline(name, z, f"(en_x0 + {d})", f"(en_x1 - {d})", f"(en_hy - {d})", f"(en_rf - {d})", f"(en_rr - {d})")


def outline(name, z, x0, x1, hy, rf, rr):
    cmd("sketch.create", plane="XY", offset=z, name=name)
    cmd("sketch.line", points=[[f"{x0} + {rr}", f"-{hy}"], [f"{x1} - {rf}", f"-{hy}"]])
    cmd("sketch.arc.center_point", center=[f"{x1} - {rf}", f"-{hy} + {rf}"], start="l1.end", end=[x1, f"-{hy} + {rf}"], clockwise=False)
    cmd("sketch.line", points=["a1.end", [x1, f"{hy} - {rf}"]])
    cmd("sketch.arc.center_point", center=[f"{x1} - {rf}", f"{hy} - {rf}"], start="l2.end", end=[f"{x1} - {rf}", hy], clockwise=False)
    cmd("sketch.line", points=["a2.end", [f"{x0} + {rr}", hy]])
    cmd("sketch.arc.center_point", center=[f"{x0} + {rr}", f"{hy} - {rr}"], start="l3.end", end=[x0, f"{hy} - {rr}"], clockwise=False)
    cmd("sketch.line", points=["a3.end", [x0, f"-{hy} + {rr}"]])
    cmd("sketch.arc.center_point", center=[f"{x0} + {rr}", f"-{hy} + {rr}"], start="l4.end", end="l1.start", clockwise=False)
    cmd("sketch.finish")


# 1. outer form, built compressed by en_k in Z, then stretched
outline("CoverOutline", "en_zf", "en_x0", "en_x1", "en_hy", "en_rf", "en_rr")
cmd("solid.extrude", distance="en_ht + 2 mm", taper="-en_leanc", operation="new", body_name="Enclosure", name="CoverBlock")
zc = "(en_zf + en_ht)"
zt = f"{zc} - en_k*en_cry + sqrt((en_k*en_cry)^2 - en_tw^2)"
cmd("sketch.create", plane="YZ", offset="en_cx", name="CrownArc")
cmd("sketch.arc.center_point", center=[0, f"{zc} - en_k*en_cry"], start=["-en_tw", zt], end=["en_tw", zt], clockwise=True)
cmd("sketch.line", points=["a1.end", ["en_tw", "0 mm"], ["-en_tw", "0 mm"], "a1.start"])
cmd("sketch.finish")
cmd("solid.revolve", sketch="CrownArc", axis={"origin": ["en_cx", 0, f"{zc} - en_k*en_crx"], "dir": [0, 1, 0]},
    angle="20 deg", direction="symmetric", operation="new", body_name="CrownTool", name="CrownTorus")
cmd("solid.combine", target="Enclosure", tools=["CrownTool"], operation="intersect", name="Crown")
HT = (TOP - HH - Z0) / K; Z0F = Z0 + HH / K; TC = K * math.tan(math.radians(LEAN))
def ztor(x, y):                                   # compressed crown height
    R1, R2 = K * CRY, K * CRX
    r = R2 - R1 + math.sqrt(R1 ** 2 - y * y)
    return Z0F + HT - R2 + math.sqrt(r * r - (x - CX) ** 2)
y_w = HY - (ztor(CX, 95.0) - Z0F) * TC             # crown-to-wall edge on the +Y wall at X = en_cx (compressed)
cmd("solid.fillet", edges=[[CX, y_w, ztor(CX, y_w)]], radius="en_sr", body="Enclosure", name="ShoulderRound")
cmd("solid.scale", bodies=["Enclosure"], factors=[1, 1, "en_k"], origin=[0, 0, 0], name="Stretch")
cmd("solid.move", bodies=["Enclosure"], translate=[0, 0, "-(en_k - 1) * en_z0"], name="StretchDrop")
# 2. keep copies of the closed form (column trim, panel line), then hollow
cmd("solid.move", bodies=["Enclosure"], copy=True, translate=[0, 0, 0], body_names=["CoverSkinTool"], name="SkinCopy")
cmd("solid.move", bodies=["Enclosure"], copy=True, translate=[0, 0, 0], body_names=["PanelSkin"], name="PanelSkinCopy")
cmd("solid.move", bodies=["Enclosure"], copy=True, translate=[0, 0, "-en_pl_d"], body_names=["PanelSkinDown"], name="PanelSkinDrop")
# 1b. straight wall below the stretched shoulder (ONE-COVER): the seat outline extruded straight up en_h (no draft change at the
# seat: base band, brow and label stay exactly as before); the formed wall, shoulder and crown start at its top, unscaled.
# The solid goes into the skin tool (post trim); the hollow ring (wall en_wall) joins the shelled cover.
d_ext = "0 mm"
def ext_outline(name, w):
    outline(name, "en_z0", f"(en_x0 - {d_ext} + {w})", f"(en_x1 + {d_ext} - {w})", f"(en_hy + {d_ext} - {w})", f"(en_rf + {d_ext} - {w})", f"(en_rr + {d_ext} - {w})")
ext_outline("CoverExtOutline", "0 mm")
cmd("solid.extrude", distance="en_h", operation="new", body_name="CoverExtTool", name="CoverExtSolid")
cmd("solid.combine", target="CoverSkinTool", tools=["CoverExtTool"], operation="join", name="SkinWithExt")
cmd("solid.shell", faces=[[0, 0, Z0 + HH]], thickness="en_wall", body="Enclosure", name="CoverShell")
ext_outline("RingOuter", "0 mm")
cmd("solid.extrude", distance="en_h", operation="new", body_name="ExtRing", name="ExtRingOuter")
ext_outline("RingInner", "en_wall")
cmd("solid.extrude", distance="en_h + 1 mm", operation="cut", targets=["ExtRing"], name="ExtRingInner")
cmd("solid.combine", target="Enclosure", tools=["ExtRing"], operation="join", name="ExtJoin")
# 2b. base band: thicken the lower wall inside, then step the outside in by en_bb_d under a brow
inset("BandInOuter", "en_z0", "(en_wall - 0.6 mm)")
cmd("solid.extrude", distance="en_bb_h + en_bb_d", operation="new", body_name="BandRing", name="BandRingOuter")
inset("BandInInner", "en_z0", "(en_bb_d + en_bb_t)")
cmd("solid.extrude", distance="en_bb_h + en_bb_d", operation="cut", targets=["BandRing"], name="BandRingInner")
cmd("solid.combine", target="Enclosure", tools=["BandRing"], operation="join", name="BandThicken")
# 3. four screw columns (front: corner arcs; rear: side walls), joined, then trimmed to the outer skin
for tag, sx, sy in (("FL", "en_cf_x", "en_cf_y"), ("FR", "en_cf_x", "-en_cf_y"),
                    ("RL", "en_cr_x", "en_cr_y"), ("RR", "en_cr_x", "-en_cr_y")):
    first = tag == "FL"
    cmd("solid.cylinder", name=f"Col{tag}", operation="new" if first else "join", targets=[] if first else ["Posts"],
        **({"body_name": "Posts"} if first else {}), radius="en_col_r",
        height="en_top - en_z0 + 2 mm", base=[sx, sy, "en_z0"], axis="Z")
    # radial rib from the column to past the wall (the skin trim cuts it flush)
    front = tag[0] == "F"; sgn = "" if tag[1] == "L" else "-"
    pts = []
    if front:   # radial from the front corner-arc centre
        cx, cy, rr = "en_x1 - en_rf", "en_hy - en_rf", "en_rf"
        ux, uy = f"((en_cf_x - ({cx}))/en_cf_d)", f"((en_cf_y - ({cy}))/en_cf_d)"
        r1, r2 = "en_cf_d", f"({rr} + 2 mm)"
        for r, s_ in ((r1, -1), (r2, -1), (r2, 1), (r1, 1)):
            pts.append([f"({cx} + {r}*{ux} + {s_}*en_rib_w/2*(-{uy}))", f"{sgn}({cy} + {r}*{uy} + {s_}*en_rib_w/2*({ux}))"])
    else:       # straight out to the side wall
        for x_, y_ in (("en_cr_x - en_rib_w/2", "en_cr_y"), ("en_cr_x - en_rib_w/2", "en_hy + 2 mm"),
                       ("en_cr_x + en_rib_w/2", "en_hy + 2 mm"), ("en_cr_x + en_rib_w/2", "en_cr_y")):
            pts.append([x_, f"{sgn}({y_})"])
    cmd("sketch.create", plane="XY", offset="en_z0", name=f"Rib{tag}Sketch")
    cmd("sketch.line", points=pts, closed=True)
    cmd("sketch.finish")
    cmd("solid.extrude", distance="en_top - en_z0 + 2 mm", operation="join", targets=["Posts"], name=f"Rib{tag}")
cmd("solid.combine", target="Posts", tools=["CoverSkinTool"], operation="intersect", name="TrimToSkin")
cmd("solid.combine", target="Enclosure", tools=["Posts"], operation="join", name="JoinPosts")
# base band step-in (after the posts so their ribs are cut back too)
cmd("sketch.create", plane="XY", offset="en_z0 - 1 mm", name="BandBoxSketch")
cmd("sketch.rectangle.two_point", p0=["en_x0 - 10 mm", "-en_hy - 10 mm"], p1=["en_x1 + 10 mm", "en_hy + 10 mm"])
cmd("sketch.finish")
cmd("solid.extrude", distance="en_bb_h + 1 mm", operation="new", body_name="BandCut", name="BandBox")
inset("BandFace", "en_z0 - 1 mm", "en_bb_d")
cmd("solid.extrude", distance="en_bb_h + 1 mm", taper="-en_lean", operation="cut", targets=["BandCut"], name="BandKeep")
cmd("solid.combine", target="Enclosure", tools=["BandCut"], operation="cut", name="BaseBand")
# 4. key wells (Ø9 from above to the seat) and M4 clearance holes through the seats
for tag, sx, sy in (("FL", "en_cf_x", "en_cf_y"), ("FR", "en_cf_x", "-en_cf_y"),
                    ("RL", "en_cr_x", "en_cr_y"), ("RR", "en_cr_x", "-en_cr_y")):
    cmd("solid.cylinder", name=f"Well{tag}", operation="cut", targets=["Enclosure"], diameter="en_well_d",
        height="en_top - en_z0 - en_seat + 2 mm", base=[sx, sy, "en_z0 + en_seat"], axis="Z")
    cmd("solid.cylinder", name=f"Hole{tag}", operation="cut", targets=["Enclosure"], diameter="m4_clear",
        height="en_seat + 2 mm", base=[sx, sy, "en_z0 - 1 mm"], axis="Z")
# 5. cable gates in the bottom edge of the front and rear walls (YZ plane: x -> +Y, y -> +Z)
cmd("sketch.create", plane="YZ", offset="en_x1 - 12 mm", name="FrontGateSketch")
cmd("sketch.rectangle.rounded", p0=["-en_gf_hy", "en_z0 - 5 mm"], p1=["en_gf_hy", "en_z0 + en_gf_h"], radius="en_gate_r")
cmd("sketch.finish")
cmd("solid.extrude", distance="20 mm", operation="cut", targets=["Enclosure"], name="FrontGate")
cmd("sketch.create", plane="YZ", offset="en_x0 - 8 mm", name="RearGateSketch")
cmd("sketch.rectangle.rounded", p0=["-en_gr_hy", "en_z0 - 5 mm"], p1=["en_gr_hy", "en_z0 + en_gr_h"], radius="en_gate_r")
cmd("sketch.finish")
cmd("solid.extrude", distance="20 mm", operation="cut", targets=["Enclosure"], name="RearGate")
# 6. rear seat step: the rear wall clears the deck-to-frame M4 heads at |Y| 56 and 72 (Ø7 x 4 + 0.5)
cmd("sketch.create", plane="XY", offset="en_z0 - 1 mm", name="HeadStepSketch")
cmd("sketch.rectangle.rounded", p0=["en_x0 - 3 mm", "-en_st_hy"], p1=["en_hd_x + 4 mm", "en_st_hy"], radius="3 mm")
cmd("sketch.finish")
cmd("solid.extrude", distance="en_st_h + 1 mm", operation="cut", targets=["Enclosure"], name="HeadStep")
# 7. display window and control accent recess (+ Ø6 stem hole)
cmd("sketch.create", plane="XY", offset="en_top - en_disp_rd", name="DisplayRecessSketch")
cmd("sketch.rectangle.rounded", p0=["en_disp_x - en_disp_lx/2 - en_disp_rw", "-en_disp_ly/2 - en_disp_rw"],
    p1=["en_disp_x + en_disp_lx/2 + en_disp_rw", "en_disp_ly/2 + en_disp_rw"], radius="en_disp_r + en_disp_rw")
cmd("sketch.finish")
cmd("solid.extrude", distance="6 mm", operation="cut", targets=["Enclosure"], name="DisplayRecess")
cmd("sketch.create", plane="XY", offset="en_top - 10 mm", name="DisplaySketch")
cmd("sketch.rectangle.rounded", p0=["en_disp_x - en_disp_lx/2", "-en_disp_ly/2"],
    p1=["en_disp_x + en_disp_lx/2", "en_disp_ly/2"], radius="en_disp_r")
cmd("sketch.finish")
cmd("solid.extrude", distance="12 mm", operation="cut", targets=["Enclosure"], name="DisplayWindow")
cmd("solid.cylinder", name="AccentRecess", operation="cut", targets=["Enclosure"], diameter="en_acc_d",
    height="en_acc_h + 2 mm", base=["en_acc_x", "en_acc_y", "en_top - en_acc_h"], axis="Z")
cmd("solid.cylinder", name="AccentHole", operation="cut", targets=["Enclosure"], diameter="6 mm",
    height="en_wall + 4 mm", base=["en_acc_x", "en_acc_y", "en_top - en_wall - 2 mm"], axis="Z")
# 8. vent field: en_vn parallel slots along X over both fans (one cut)
cmd("sketch.create", plane="XY", offset="en_top - 30 mm", name="VentSketch")
for k_ in range(14):
    yy = f"({k_} - (en_vn - 1)/2) * en_vp"
    cmd("sketch.rectangle.rounded", p0=["en_vx - en_vl/2", f"{yy} - en_vw/2"], p1=["en_vx + en_vl/2", f"{yy} + en_vw/2"],
        radius="en_vw/2 - 0.05 mm")
cmd("sketch.finish")
cmd("solid.extrude", distance="35 mm", operation="cut", targets=["Enclosure"], name="VentField")
# 8b. roof panel line: a ring en_pl_in inside the plan outline, cut en_pl_d deep following the skin
inset("PanelOuter", "en_z0 + 20 mm", "en_pl_in")
cmd("solid.extrude", distance="en_top - en_z0", operation="new", body_name="PanelRing", name="PanelRingOuter")
inset("PanelInner", "en_z0 + 20 mm", "(en_pl_in + en_pl_w)")
cmd("solid.extrude", distance="en_top - en_z0", operation="cut", targets=["PanelRing"], name="PanelRingInner")
cmd("solid.combine", target="PanelRing", tools=["PanelSkin"], operation="intersect", name="PanelOnSkin")
cmd("solid.combine", target="PanelRing", tools=["PanelSkinDown"], operation="cut", name="PanelDepth")
cmd("solid.combine", target="Enclosure", tools=["PanelRing"], operation="cut", name="PanelLine")
# 9. debossed label in the +Y base band (plane normal +Y: x -> -X, y -> +Z, so it reads from outside)
cmd("sketch.create", plane={"origin": [0, "en_hy", 0], "x_dir": [-1, 0, 0], "y_dir": [0, 0, 1]}, name="LabelSketch")
cmd("sketch.text", text="TINFOX", at=["-en_lb_x", "en_lb_z"], height="en_lb_h", align="center", letter_spacing="1.5 mm")
cmd("sketch.finish")
z_lb = Z0 + 6.0
cmd("solid.emboss", sketch="LabelSketch", depth="en_lb_d", mode="deboss", targets=["Enclosure"],
    face=[-20, HY - BB_D, z_lb], name="Label")
# 10. control accent: separate orange cap with a light-pipe/plunger stem
cmd("solid.cylinder", name="AccentCap", operation="new", body_name="CoverAccent", diameter="en_acc_d - 0.6 mm",
    height="en_acc_h - 0.4 mm", base=["en_acc_x", "en_acc_y", "en_top - en_acc_h + 0.2 mm"], axis="Z")
cmd("solid.cylinder", name="AccentStem", operation="join", targets=["CoverAccent"], diameter="5.4 mm",
    height="en_wall - en_acc_h + 0.7 mm", base=["en_acc_x", "en_acc_y", "en_top - en_wall - 0.5 mm"], axis="Z")
# 11. material, look, print face
cmd("material.assign", bodies=["Enclosure", "CoverAccent"], material="PLA")
cmd("appearance.assign", bodies=["Enclosure"], color="#e9e2d0")
cmd("appearance.assign", bodies=["CoverAccent"], color="#c4622d")
cmd("body.print_face", body="Enclosure", point=[0, HY - WALL / 2, Z0])   # seat rim on the bed, roof up

meta = {
    "bodies": ["Enclosure", "CoverAccent"],
    "mirror_y": False,
    "assembly_from_step": True,
    "material": "PETG-CF, modelled as PLA; ivory #e9e2d0. CoverAccent: PETG, orange #c4622d",
    "process": "FDM print roof-up: seat rim on the bed, open side down. The base band, the brow (2.2 mm ledge over the band, bridged), the 1.5 deg leaning wall, the elliptical shoulder (20 across x 44 tall) and the crowned roof (apex 113) build over tree supports standing on the bed inside the cover; every support contact is on hidden inner faces and comes out through the open bottom, so the crowned skin, panel line and vent field carry no support marks. A crowned roof cannot print roof-down without supports. 254.7 x 194 x 60.6 fits a 256 or 325 class bed. CoverAccent prints cap-down.",
    "setups": "CNC/moulded variant, every feature straight from one of: -Z (open bottom: cavity, inner shoulder and crown with a ball end mill along Z, columns, ribs and band thickening left standing, rear seat step 4.6 high, gate notches' upper edges; also the base band face and the brow underside, which face down); +Z (crown, shoulder and wall above the brow with a ball end mill: every outer face above the brow is visible from +Z because the walls lean 1.5 deg inward; panel line 0.8 x 0.4 with an engraving cutter following the skin; display recess and window, accent recess and Ø6 hole, 14 vent slots 2.2 wide (Ø2 cutter), 4 key wells Ø9 to the seats and Ø4.5 holes); +X and -X (gate notches R4, end mill <= Ø8); +Y (label deboss 0.4 deep in the band, engraving cutter along -Y). inspect.machinability: 0 undercuts, machinable in these setups. A two-part mould splits at the brow edge: the upper cavity pulls +Z, the core with the band ring pulls -Z.",
    "notes": [
        "ONE-COVER BUILD (scratch/elec_layout/gen_cover.py, copy of scratch/sculpt_top/gen_cover.py): en_h = 63 adds a straight leaning wall under the formed shoulder (seat outline extruded straight up en_h, as a hollow ring joined after the shell), so crown apex = 113 + en_h = 176, shoulder 20 x 44, brow, panel line, vents, display, label and the four screw wells are the original construction; en_ex = 4.5 moves the front (112.5 -> 118) and rear (-145 -> -150.5) ends out (4.5 each for the 258 board stack, 0.7 for the lean at the upper board plane).",
        "Four M4 x 10 ISO 4762 from +Z down Ø9 wells to seats at Z 57.425, into M4-tapped deck holes at (en_cf_x, +-en_cf_y) = (77.4, +-78.4) and (en_cr_x, +-en_cr_y) = (-80, +-80); straight 3 mm hex key along -Z with the cover on.",
        "Rear seat steps up 4.6 mm over X <= -134.95, |Y| <= 76 so the wall clears the deck-to-frame M4 heads at X -138.95, |Y| 56 and 72; the |Y| 88 heads sit outside the R48 rear corners.",
        "Crown apex Z 113 at X 32 (raised from 111 with the owner's allowance). Inner roof >= 106.6 over the core board keep-out (X -17..80.5, |Y| <= 65, top 105.6); measured clearances to board_stack: logic keep-out 1.05, core keep-out 1.34, core PCB 2.44 mm.",
        "The form is modelled Z-compressed by en_k and stretched with solid.scale; inspect.clearance cannot measure exact distances to the stretched faces (\"exact face query unavailable\"), so checks run on the STEP round-trip of the part (build/step/enclosure.step loaded with bin/sc run).",
    ],
}

if __name__ == "__main__":
    name = "enclosure_wip" if "--wip" in sys.argv else "enclosure"
    (ROOT / "parts" / f"{name}.json").write_text(json.dumps({"meta": meta, "commands": C}, indent=1) + "\n")
    print(name, len(C), "commands")
