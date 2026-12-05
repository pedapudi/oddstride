#!/usr/bin/env python3
"""Writes parts/carrier.json, parts/roll_retainer.json, parts/roll_stock.json."""
import json, math, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]


def C(cmd, **p):
    return {"command": cmd, "params": p}


def P(name, expr):
    return C("parameters.add", name=name, expression=expr)


def write(name, meta, cmds):
    (ROOT / "parts" / f"{name}.json").write_text(
        json.dumps({"meta": meta, "commands": cmds}, indent=1) + "\n")


# ---------------------------------------------------------------- carrier
def lead_relief_pts(ang_deg, r0=34.0, r1=50.0, half_w=13.0):
    """Rectangle across the cup wall, centred on angle ang (XZ plane, from +x toward +z).
    Returned in XZ-sketch coordinates (sx = X, sy = -Z)."""
    a = math.radians(ang_deg)
    u = (math.cos(a), math.sin(a))
    t = (-math.sin(a), math.cos(a))
    pts = []
    for r, s in ((r0, -1), (r0, 1), (r1, 1), (r1, -1)):
        x = r * u[0] + s * half_w * t[0]
        z = r * u[1] + s * half_w * t[1]
        pts.append([round(x, 3), round(-z, 3)])
    return pts


carrier = [
    P("ca_shoulder_r", "28 mm"),          # Ø56 shoulder and neck
    P("ca_flare_x0", "hx0 + 2*brg_w + brg_gap + retainer_t + 3.5 mm"),  # just past the M3 heads
    P("ca_flare_x1", "-10 mm"),
    P("ca_flare_r1", "40 mm"),
    P("ca_window_r", "17 mm"),            # Ø34 key window
    P("ca_relief_d", "14 mm"),            # lead relief depth from the back rim
    P("ca_key_d", "5 mm"),               # key bore through the +x flange, coaxial with the y = 6 screws
    # Journal and shoulder/neck about X
    C("solid.cylinder", radius="brg_id/2", height="2*brg_w + brg_gap - 0.2 mm",
      base=["hx0 + 0.2 mm", 0, 0], axis="X", operation="new", body_name="Carrier", name="Journal"),
    C("solid.cylinder", radius="ca_shoulder_r", height="ca_flare_x1 - (hx0 + 2*brg_w + brg_gap)",
      base=["hx0 + 2*brg_w + brg_gap", 0, 0], axis="X", operation="join", name="ShoulderNeck"),
    C("solid.cone", radius="ca_shoulder_r", top_radius="ca_flare_r1", height="ca_flare_x1 - ca_flare_x0",
      base=["ca_flare_x0", 0, 0], axis="X", operation="join", name="NeckFlare"),
    # Cup about Y
    C("solid.cylinder", radius="cup_r_out", height="-cup_back_y", base=[0, "cup_back_y", 0],
      axis="Y", operation="join", name="CupWall"),
    C("solid.cylinder", radius="cup_r_in", height="-cup_back_y + 1 mm", base=[0, "cup_back_y - 1 mm", 0],
      axis="Y", operation="cut", name="CupBore"),
    # Key window: cut before the flange exists, so it opens the wall (y < 0) only
    C("solid.cylinder", radius="ca_window_r", height="20 mm", base=["cup_r_in - 6 mm", 0, 0],
      axis="X", operation="cut", name="KeyWindow"),
    C("solid.cylinder", radius="cup_r_out", height="cup_flange_t", base=[0, 0, 0],
      axis="Y", operation="join", name="Flange"),
    C("solid.cylinder", radius="cup_hole_r", height="cup_flange_t + 2 mm", base=[0, "-1 mm", 0],
      axis="Y", operation="cut", name="FlangeHole"),
    # Nothing of the neck above the flange plane (thigh space), except the Ø56 head-seat disc
    C("solid.box", length="120 mm", width="60 mm", height="140 mm",
      corner=["journal_seat_x", "cup_flange_t", "-70 mm"], operation="cut", name="ThighSpaceTrim"),
    # Lead reliefs at the rear rim, -x side, top and bottom
    C("sketch.create", plane="XZ", offset="cup_back_y", name="LeadReliefSketch"),
    C("sketch.line", points=lead_relief_pts(135), closed=True),
    C("sketch.line", points=lead_relief_pts(225), closed=True),
    C("sketch.finish"),
    C("solid.extrude", distance="ca_relief_d", operation="cut", name="LeadRelief"),
    # Key bores through the +x flange, coaxial with the two output screws at y = 6 (half-round in the flange top)
    C("solid.cylinder", diameter="ca_key_d", height="30 mm",
      base=["20 mm", "output_bc_r*cos(60 deg)", "output_bc_r*sin(60 deg)"], axis="X", operation="cut", name="KeyBoreTop"),
    C("solid.cylinder", diameter="ca_key_d", height="30 mm",
      base=["20 mm", "output_bc_r*cos(60 deg)", "-output_bc_r*sin(60 deg)"], axis="X", operation="cut", name="KeyBoreBottom"),
    # Output screws: 6 x M4 along X on r 12, heads at journal_seat_x
    C("solid.cylinder", diameter="m4_clear", height="journal_seat_x - hx0 + 1 mm",
      base=["hx0 - 1 mm", "output_bc_r", 0], axis="X", operation="cut", name="OutputHole"),
    C("solid.cylinder", diameter="8.5 mm", height="-journal_seat_x",
      base=["journal_seat_x", "output_bc_r", 0], axis="X", operation="cut", name="OutputCbore"),
    C("solid.pattern.circular", features=["OutputHole", "OutputCbore"], axis="X", count=6, name="OutputHoles"),
    # Hip-motor stator screws: 9 x M3 on r 36.5 at 20 + 40k deg, counterbored from +y
    C("solid.cylinder", diameter="m3_clear", height="cup_flange_t + 2 mm",
      base=["stator_bc_r*cos(20 deg)", "-1 mm", "stator_bc_r*sin(20 deg)"], axis="Y",
      operation="cut", name="StatorHole"),
    C("solid.cylinder", diameter="6.5 mm", height="3.4 mm + 1 mm",
      base=["stator_bc_r*cos(20 deg)", "cup_flange_t - 3.4 mm", "stator_bc_r*sin(20 deg)"], axis="Y",
      operation="cut", name="StatorCbore"),
    C("solid.pattern.circular", features=["StatorHole", "StatorCbore"], axis="Y", count=9, name="StatorHoles"),
    C("material.assign", bodies=["Carrier"], material="Aluminum"),
    C("appearance.assign", bodies=["Carrier"], color="#1e211f"),
]
write("carrier", {
    "bodies": ["Carrier"], "mirror_y": False, "material": "6061-T6", "process": "CNC, 3 setups",
    "setups": ("-X: journal OD, shoulder face, Ø4.5 drills, Ø56 disc and y<6 neck profile. "
               "+X: key window Ø34 in the +x wall, two Ø5 key bores in the +x flange, then through the window (long reach, ~98 mm from the "
               "+x wall to the seats): Ø8.5 counterbores to x = journal_seat_x. "
               "-Y: cup bore, outer wall, back rim, lead reliefs (flat floor). "
               "+Y: flange face, Ø58 flange hole, thigh-space trim (y = 6 plane and x = journal_seat_x face), "
               "9 x M3 drill + Ø6.5 counterbore."),
}, carrier)

# ---------------------------------------------------------------- retainer
retainer = [
    C("solid.cylinder", radius="barrel_r", height="retainer_t", base=["hx0 + 2*brg_w + brg_gap", 0, 0],
      axis="X", operation="new", body_name="RollRetainer", name="RetainerDisc"),
    C("solid.cylinder", radius="30 mm", height="retainer_t + 2 mm", base=["hx0 + 2*brg_w + brg_gap - 1 mm", 0, 0],
      axis="X", operation="cut", name="RetainerBore"),
    C("solid.cylinder", diameter="m3_clear", height="retainer_t + 2 mm",
      base=["hx0 + 2*brg_w + brg_gap - 1 mm", "stator_bc_r", 0], axis="X", operation="cut", name="RetainerHole"),
    C("solid.pattern.circular", features=["RetainerHole"], axis="X", count=9, name="RetainerHoles"),
    C("material.assign", bodies=["RollRetainer"], material="Aluminum"),
    C("appearance.assign", bodies=["RollRetainer"], color="#1e211f"),
]
write("roll_retainer", {
    "bodies": ["RollRetainer"], "mirror_y": False, "material": "6061 plate 3 mm", "process": "CNC or waterjet + drill",
    "setups": "+X: profile OD/ID and 9 x Ø3.4 through (flat plate, one setup).",
}, retainer)

# ---------------------------------------------------------------- stock
x_sp = "hx0 + brg_w"
stock = [
    C("solid.cylinder", radius="brg_od/2", height="brg_gap", base=[x_sp, 0, 0], axis="X",
      operation="new", body_name="RollOuterSpacer", name="OuterSpacerOD"),
    C("solid.cylinder", radius="30.5 mm", height="brg_gap + 2 mm", base=[x_sp + " - 1 mm", 0, 0], axis="X",
      operation="cut", targets=["RollOuterSpacer"], name="OuterSpacerID"),
    C("solid.cylinder", radius="27 mm", height="brg_gap", base=[x_sp, 0, 0], axis="X",
      operation="new", body_name="RollInnerSpacer", name="InnerSpacerOD"),
    C("solid.cylinder", radius="brg_id/2", height="brg_gap + 2 mm", base=[x_sp + " - 1 mm", 0, 0], axis="X",
      operation="cut", targets=["RollInnerSpacer"], name="InnerSpacerID"),
    C("solid.cylinder", radius="28 mm", height="hx0 - mface", base=["mface", 0, 0], axis="X",
      operation="new", body_name="RollClampWasher", name="WasherDisc"),
    C("solid.cylinder", diameter="8 mm", height="hx0 - mface + 2 mm", base=["mface - 1 mm", 0, 0], axis="X",
      operation="cut", targets=["RollClampWasher"], name="WasherCentre"),
    C("solid.cylinder", diameter="m4_clear", height="hx0 - mface + 2 mm", base=["mface - 1 mm", "output_bc_r", 0],
      axis="X", operation="cut", targets=["RollClampWasher"], name="WasherHole"),
    C("solid.pattern.circular", features=["WasherHole"], axis="X", count=6, name="WasherHoles"),
    C("material.assign", bodies=["RollOuterSpacer", "RollInnerSpacer"], material="Aluminum"),
    C("material.assign", bodies=["RollClampWasher"], material="Steel"),
    C("appearance.assign", bodies=["RollOuterSpacer", "RollInnerSpacer"], color="#9a9b98"),
    C("appearance.assign", bodies=["RollClampWasher"], color="#b8bcc0"),
]
write("roll_stock", {
    "bodies": ["RollOuterSpacer", "RollInnerSpacer", "RollClampWasher"], "mirror_y": False,
    "material": "Spacers 6061 tube, washer steel plate (2.05 ground or shimmed)",
    "process": "Lathe cut-off and face (spacers); laser/waterjet + drill (washer)",
    "setups": "Spacers: lathe, face both ends to length. Washer: flat, one setup, Ø8 + 6 x Ø4.5 through.",
}, stock)
print("written")
