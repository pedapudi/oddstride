#!/usr/bin/env python3
"""Generate parts/enclosure.json (or parts/enclosure_wip.json with --wip): the sculpted printed cover.

Body frame, modelled in place on the deck top. Outer form, all analytic faces so shell stays exact and fast:
  plan outline (front corners en_rf, rear corners en_rr) extruded with an inward taper (wall lean),
  45 deg shoulder flank (chamfer en_ch on the roof edge chain), en_sr round from the flank into the walls,
  en_er round on the roof edge, then shell open at the bottom (wall en_wall).
The roof panel stays flat so the cover prints roof-down without supports (a crown would hang over the bed).
Four corner screw columns are joined after the shell and trimmed to the outer skin by an intersect with a copy
of the unshelled form; M4 x 10 ISO 4762 from +Z down Ø9 wells onto seats 5 mm above the deck.
"""
import json, math, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
C = []
def cmd(c, **p): C.append({"command": c, "params": p})
def par(n, e, unit=None):
    d = {"name": n, "expression": e}
    if unit is not None: d["unit"] = unit
    cmd("parameters.add", **d)

# default values (used only for edge/face pick points, which must be plain numbers)
X0, X1, HY, Z0, TOP = -145.0, 106.5, 97.0, 49.25 + 3.175, 111.0
RF, RR, CH, SR, ER, LEAN, WALL = 40.0, 36.0, 20.0, 30.0, 4.0, 1.5, 3.0
T = math.tan(math.radians(LEAN))

# ---- parameters ----
par("en_x0", "-145 mm")                 # rear face (deck rear edge is -145.45)
par("en_x1", "106.5 mm")                # front face ("front"): 1.2 mm from the core keep-out chamfer
par("en_hy", "97 mm")                   # half-width at the seat (deck may widen to +-100)
par("en_z0", "deck_z + sheet_t")        # seat on the deck top
par("en_top", "111 mm")                 # roof panel height ("crown")
par("en_rf", "40 mm"); par("en_rr", "36 mm")       # plan corner radii front / rear
par("en_ch", "20 mm")                   # 45 deg shoulder flank (chamfer legs)
par("en_sr", "30 mm")                   # shoulder round, flank into wall
par("en_er", "4 mm")                    # roof edge round (on the print bed: keep small)
par("en_lean", "1.5 deg")               # inward wall lean = draft for a straight pull along +Z
par("en_wall", "3 mm")
# screw columns: M4 x 10 ISO 4762 from +Z, Ø9 key/head well, seat 5 above the deck, column Ø14
par("en_col_r", "7 mm"); par("en_well_d", "9 mm"); par("en_seat", "5 mm")
par("en_col_in", "15.25 mm")             # column axis this far in from the outer wall: the Ø9 mouth lies on the 45 deg flank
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
par("en_acc_x", "52 mm"); par("en_acc_y", "-30 mm"); par("en_acc_d", "10 mm"); par("en_acc_h", "1.5 mm")
par("en_fan_x", "-92 mm"); par("en_fan_y", "23 mm")
par("en_fs_r0", "8 mm"); par("en_fs_r1", "18.5 mm"); par("en_fs_w", "2.4 mm")
cmd("parameters.add", name="en_fs_n", expression="12", unit="")
par("en_lb_x", "-20 mm"); par("en_lb_z", "62 mm"); par("en_lb_h", "9 mm"); par("en_lb_d", "0.6 mm")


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


# 1. outer form
outline("CoverOutline", "en_z0", "en_x0", "en_x1", "en_hy", "en_rf", "en_rr")
cmd("solid.extrude", distance="en_top - en_z0", taper="-en_lean", operation="new", body_name="Enclosure", name="CoverBlock")
y_top = HY - (TOP - Z0) * T                       # roof edge on the +Y wall
cmd("solid.chamfer", edges=[[0, y_top, TOP]], distance="en_ch", body="Enclosure", name="ShoulderFlank")
z_lo = TOP - CH * math.cos(math.radians(LEAN)); y_lo = HY - (z_lo - Z0) * T
cmd("solid.fillet", edges=[[0, y_lo, z_lo]], radius="en_sr", body="Enclosure", name="ShoulderRound")
cmd("solid.fillet", edges=[[0, y_top - CH, TOP]], radius="en_er", body="Enclosure", name="RoofEdge")
# 2. keep a copy of the closed form to trim the columns, then hollow
cmd("solid.move", bodies=["Enclosure"], copy=True, translate=[0, 0, 0], body_names=["CoverSkinTool"], name="SkinCopy")
cmd("solid.shell", faces=[[0, 0, Z0]], thickness="en_wall", body="Enclosure", name="CoverShell")
# 3. four screw columns (front: corner arcs; rear: side walls), joined, then trimmed to the outer skin
for tag, sx, sy in (("FL", "en_cf_x", "en_cf_y"), ("FR", "en_cf_x", "-en_cf_y"),
                    ("RL", "en_cr_x", "en_cr_y"), ("RR", "en_cr_x", "-en_cr_y")):
    cmd("solid.cylinder", name=f"Col{tag}", operation="join", targets=["Enclosure"], radius="en_col_r",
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
    cmd("solid.extrude", distance="en_top - en_z0 + 2 mm", operation="join", targets=["Enclosure"], name=f"Rib{tag}")
cmd("solid.combine", target="Enclosure", tools=["CoverSkinTool"], operation="intersect", name="TrimToSkin")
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
cmd("sketch.create", plane="XY", offset="en_top - 10 mm", name="DisplaySketch")
cmd("sketch.rectangle.rounded", p0=["en_disp_x - en_disp_lx/2", "-en_disp_ly/2"],
    p1=["en_disp_x + en_disp_lx/2", "en_disp_ly/2"], radius="en_disp_r")
cmd("sketch.finish")
cmd("solid.extrude", distance="12 mm", operation="cut", targets=["Enclosure"], name="DisplayWindow")
cmd("solid.cylinder", name="AccentRecess", operation="cut", targets=["Enclosure"], diameter="en_acc_d",
    height="en_acc_h + 2 mm", base=["en_acc_x", "en_acc_y", "en_top - en_acc_h"], axis="Z")
cmd("solid.cylinder", name="AccentHole", operation="cut", targets=["Enclosure"], diameter="6 mm",
    height="en_wall + 4 mm", base=["en_acc_x", "en_acc_y", "en_top - en_wall - 2 mm"], axis="Z")
# 8. twin fan outlets: a ring of radial slots through the roof panel around each fan axis
for tag, sy in (("L", "en_fan_y"), ("R", "-en_fan_y")):
    cmd("sketch.create", plane="XY", offset="en_top - 10 mm", name=f"FanSlot{tag}Sketch")
    cmd("sketch.rectangle.rounded", p0=["en_fan_x + en_fs_r0", f"{sy} - en_fs_w/2"],
        p1=["en_fan_x + en_fs_r1", f"{sy} + en_fs_w/2"], radius="en_fs_w/2 - 0.05 mm")
    cmd("sketch.finish")
    cmd("solid.extrude", distance="12 mm", operation="cut", targets=["Enclosure"], name=f"FanSlot{tag}")
    cmd("solid.pattern.circular", features=[f"FanSlot{tag}"], axis={"origin": ["en_fan_x", sy, 0], "dir": [0, 0, 1]},
        count="en_fs_n", name=f"FanGrille{tag}")
# 9. debossed label on the +Y wall (plane normal +Y: x -> -X, y -> +Z, so it reads from outside)
cmd("sketch.create", plane={"origin": [0, "en_hy", 0], "x_dir": [-1, 0, 0], "y_dir": [0, 0, 1]}, name="LabelSketch")
cmd("sketch.text", text="TINFOX", at=["-en_lb_x", "en_lb_z"], height="en_lb_h", align="center", letter_spacing="1.5 mm")
cmd("sketch.finish")
z_lb = 66.0
cmd("solid.emboss", sketch="LabelSketch", depth="en_lb_d", mode="deboss", targets=["Enclosure"],
    face=[-20, HY - (z_lb - Z0) * T, z_lb], name="Label")
# 10. control accent: separate orange cap with a light-pipe/plunger stem
cmd("solid.cylinder", name="AccentCap", operation="new", body_name="CoverAccent", diameter="en_acc_d - 0.6 mm",
    height="en_acc_h - 0.4 mm", base=["en_acc_x", "en_acc_y", "en_top - en_acc_h + 0.2 mm"], axis="Z")
cmd("solid.cylinder", name="AccentStem", operation="join", targets=["CoverAccent"], diameter="5.4 mm",
    height="en_wall - en_acc_h + 0.7 mm", base=["en_acc_x", "en_acc_y", "en_top - en_wall - 0.5 mm"], axis="Z")
# 11. material, look, print face
cmd("material.assign", bodies=["Enclosure", "CoverAccent"], material="PLA")
cmd("appearance.assign", bodies=["Enclosure"], color="#e9e2d0")
cmd("appearance.assign", bodies=["CoverAccent"], color="#c4622d")
cmd("body.print_face", body="Enclosure", point=[0, 0, TOP])

meta = {
    "bodies": ["Enclosure", "CoverAccent"],
    "mirror_y": False,
    "material": "PETG-CF, modelled as PLA; ivory #e9e2d0. CoverAccent: PETG, orange #c4622d",
    "process": "FDM print roof-down (flat roof panel on the bed, open bottom up), no supports: the 45 deg shoulder flank and the R30 round into the walls are self-supporting, the R4 roof edge overhangs only its first ~1.2 mm; fan slots, display window and well mouths are holes in the bed face; the accent recess floor is a 2 mm ring overhang. 250 x 194 x 58.6 fits a 256 or 325 class bed. CoverAccent prints cap-down.",
    "setups": "Moulded/CNC variant, all features straight from one of: -Z (open bottom: cavity with ball/bull end mill along Z following the 45 deg flank and R27 inner round, columns left standing, rear seat step 4.6 high and the gate notches' upper edges reached from below); +Z (roof panel, R4 edge, 45 deg flank and R30 round with a ball end mill along Z (all faces visible from +Z: walls lean 1.5 deg inward), display window, accent recess and Ø6 hole, 2 x 12 fan slots, 4 key wells Ø9 to the seats and Ø4.5 holes); +X and -X (gate notches R4, end mill <= Ø8 along X); +Y (label deboss 0.6 deep, engraving cutter along -Y). Straight pull along +Z for a mould: no undercuts.",
    "notes": [
        "Four M4 x 10 ISO 4762 from +Z down Ø9 wells to seats at Z 57.425, into M4-tapped deck holes at (en_cf_x, +-en_cf_y) = (77.4, +-78.4) and (en_cr_x, +-en_cr_y) = (-80, +-80); straight 3 mm hex key along -Z with the cover on.",
        "Rear seat steps up 4.6 mm over X <= -134.95, |Y| <= 76 so the wall clears the deck-to-frame M4 heads at X -138.95, |Y| 56 and 72 with full 3 mm wall; the |Y| 88 heads sit outside the R36 rear corners (0.8 mm at the seat).",
        "Roof panel is flat at Z 111 (no crown): a crown would print over air roof-down. Inner clear height 108 on |Y| <= 71; see the agent report for the profile.",
    ],
}

if __name__ == "__main__":
    name = "enclosure_wip" if "--wip" in sys.argv else "enclosure"
    (ROOT / "parts" / f"{name}.json").write_text(json.dumps({"meta": meta, "commands": C}, indent=1) + "\n")
    print(name, len(C), "commands")
