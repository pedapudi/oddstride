#!/usr/bin/env python3
"""Cost variants of the RS06 leg actuator mounts, derived from the current recipes (originals untouched).

Writes parts/carrier_2p5d.json, parts/roll_housing_2p5d.json, parts/roll_retainer_flat.json and
parts/input_crank_sub.json. Reasons and checks: scratch/legs_cnc/REPORT.md.

carrier_2p5d: every face reachable in four setups (-X, +X, +Y, -Y) by a flat or bull-nose end mill or a drill,
  no 3D contouring. The crowned cup becomes a straight cylinder R cup_r_out, stepped to R cv_rb below y cv_ys so
  the roll-stator screw heads (top at x -49.0, swept over r 38.25..43.75 about X) keep cv_head_gap; the conic rim
  round becomes a 45 deg chamfer. The neck no longer meets the curved barrel in a 3D saddle: it stands on a flat
  land (plane x = -cup_r_out) of a block whose outline (viewed along X) is a rectangle with R8 lower corners and a
  3 mm land around the neck; the neck root gets the end mill's R3 corner. The two U lead windows cut radially
  (along Z) become rim notches cut along Y with flat tops at the same height, so the +-Z setups go. The two
  upper head troughs are cut along X from the +X side and run on through the +x flange top (a shallow groove in a
  2 MPa region). Fingers, key window, journal, flange holes and pattern are unchanged.
roll_housing_2p5d: the crowned barrel becomes a straight cylinder R barrel_r (the contract radius; the frame window
  is R45.5), the hairline break goes; everything else (ears, R3 ear root by a bull-nose corner, R2 outline by a
  corner-rounding cutter, bore, pilot, reliefs) is 2.5D from +X and -X already.
roll_retainer_flat: a flat ring rf_t thick, OD 2 x barrel_r, bore and head seats as before: a 2.5D plate part,
  90.4 x 90.4 x 5, inside the subsidy's 200 x 200 x 15 class with no side features.
input_crank_sub: identical geometry with the pin bore drilled 5.8 (ISO 2768-m) for reaming to 6 H7 at assembly,
  so the part can be ordered under the 2768-m-only subsidy (the crank is already 2.5D plus one side setup).
"""
import copy, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]


def load(n):
    return json.loads((ROOT / f"parts/{n}.json").read_text())


def save(n, d):
    (ROOT / f"parts/{n}.json").write_text(json.dumps(d, indent=1) + "\n")


def C(cmd, **p):
    return {"command": cmd, "params": p}


def P(name, expr, comment=""):
    return C("parameters.add", name=name, expression=expr, comment=comment)


def idx(cmds, name, command=None):
    return next(i for i, c in enumerate(cmds) if c["params"].get("name") == name and (command is None or c["command"] == command))


# ---------------------------------------------------------------- carrier
d = load("carrier"); cm = copy.deepcopy(d["commands"])
first = next(i for i, c in enumerate(cm) if c["command"] != "parameters.add")
cm[first:first] = [
    P("cv_head_gap", "1.5 mm", "radial gap from the stepped barrel to the roll-stator M3 head tops (x -49.0)"),
    P("cv_ys", "-ca_neck_r - 5 mm", "barrel step, 2 below the neck block (a step level with the block edge leaves a face the mesher cannot follow): heads sweep r 38.25..43.75 about X, so the step must be at y >= -37.3; higher keeps the back of the cup off the brow on leg removal"),
    P("cv_rb", "-(hx0 + 2*brg_w + brg_gap + roll_retainer_head_top) - cv_head_gap", "barrel radius below the step"),
    P("cv_ch", "1 mm", "45 deg rim chamfer"),
    P("cv_land", "3 mm", "flat land around the neck on the block face"),
    P("cv_bc", "8 mm", "block outline lower corner radius"),
]
# head top above the retainer's bearing-side face: rr_t + ISO 4762 M3 head 3.0 (the value roll_retainer computes)
cm.insert(first, P("roll_retainer_head_top", "max(1.5 mm, roll_scr_l - 7 mm - (hx0 + 2*brg_w + brg_gap - roll_seat_x)) + 3 mm",
                   "rr_t of roll_retainer + M3 head height"))
i0 = idx(cm, "CupSk", "sketch.create"); i1 = idx(cm, "CupBlank")
cm[i0:i1] = [
    C("sketch.create", plane="XY", name="CupSk"),
    C("sketch.line", points=[[0, "cup_back_y"], ["cv_rb - cv_ch", "cup_back_y"], ["cv_rb", "cup_back_y + cv_ch"], ["cv_rb", "cv_ys"],
                             ["cup_r_out", "cv_ys"], ["cup_r_out", "ca_fl_y1 + 30 mm"], [0, "ca_fl_y1 + 30 mm"]], closed=True),
    C("sketch.finish"),
]
# neck block (after the journal/neck revolve, before the shoulder turn)
j = idx(cm, "JournalNeck") + 1
cm[j:j] = [
    C("sketch.create", plane="YZ", offset="-cup_r_out", name="NeckBlockSk"),
    C("sketch.line", points=[["-ca_neck_r - cv_land", "-ca_neck_r - cv_land"], ["-ca_neck_r - cv_land", "ca_neck_r + cv_land"],
                             ["ca_fl_y1", "ca_neck_r + cv_land"], ["ca_fl_y1", "-ca_neck_r - cv_land"]], closed=True),
    C("sketch.fillet", points=["l1.start", "l1.end"], radius="cv_bc"),
    C("sketch.finish"),
    C("solid.extrude", sketch="NeckBlockSk", distance="cup_r_out - 30 mm", operation="join", name="NeckBlock"),
]
k = idx(cm, "NeckBlend")
cm[k] = C("solid.fillet", edges=[["-cup_r_out", "-ca_neck_r", 0.0]], radius="3 mm", name="NeckRoot")
# lead windows -> rim notches cut along +Y from the back rim
for nm, sgn in (("LeadWindowTop", 1), ("LeadWindowBottom", -1)):
    a = idx(cm, nm + "Sk", "sketch.create"); b = idx(cm, nm)
    zlo, zhi = ("-(cup_r_out + 1 mm)", "-(cup_r_in - 1 mm)") if sgn > 0 else ("cup_r_in - 1 mm", "cup_r_out + 1 mm")
    cm[a:b + 1] = [
        C("sketch.create", plane="XZ", offset="cup_back_y - 1 mm", name=nm + "Sk"),
        C("sketch.rectangle.two_point", p0=["-ca_win_hw", zlo], p1=["ca_win_hw", zhi]),
        C("sketch.finish"),
        C("solid.extrude", sketch=nm + "Sk", distance="ca_win_d + 1 mm", operation="cut", name=nm),
    ]
for nm, s in (("OutputTroughA", ""), ("OutputTroughB", "-")):
    t = idx(cm, nm)
    cm[t]["params"]["height"] = "cup_r_out + 2 mm - journal_seat_x"
d["commands"] = cm
d["meta"].update({
    "process": "CNC 3 axis, 4 setups, no 3D contouring",
    "setups": ("-X: journal OD and chamfer, O56 shoulder and neck, the neck block's flat land (floor) and outline, the neck "
               "root R3 (bull-nose corner), finger and root contours (prisms along X), six journal pockets R3, O12 centre "
               "bore, 6 x O4.5 drills. +X: key window, two O5 key bores, the O8.5 head counterbores (long reach through "
               "the window) and the two upper troughs along X (running on through the +x flange top). +Y: flange face and "
               "the R52 turn at the flange plane, O58 flange hole, hip_m_n x M3 drill + O6.5 counterbore. -Y: cup bore, "
               "barrel OD and its step (side milling), rim chamfer (chamfer mill), the two rim notches at +-z (flat tops)."),
    "notes": ["Cost variant of parts/carrier.json (scratch/legs_cnc/gen_variants.py): same interfaces and functions, "
              "2.5D form; see scratch/legs_cnc/REPORT.md."],
})
save("carrier_2p5d", d)

# ---------------------------------------------------------------- roll housing
d = load("roll_housing"); cm = copy.deepcopy(d["commands"])
s = idx(cm, "BarrelSk", "sketch.create"); f = next(i for i in range(s, len(cm)) if cm[i]["command"] == "sketch.finish")
cm[s:f] = [
    C("sketch.create", plane="XY", name="BarrelSk"),
    C("sketch.point", point=["rh_xb", "pilot_r - rh_nose"]),
    C("sketch.point", point=["rh_xb + rh_nose", "pilot_r"]),
    C("sketch.point", point=["rh_xb", "pilot_r"]),
    C("sketch.line", points=[["rh_xb", 0], "p1"]),
    C("sketch.conic", start="p1", end="p2", apex="p3", rho=0.41421356),
    C("sketch.line", points=["p2", ["hx0", "pilot_r"], ["hx0", "barrel_r"], ["rh_x1", "barrel_r"], ["rh_x1", 0], ["rh_xb", 0]]),
]
cm[idx(cm, "EarRoot")]["params"]["edges"] = [["hx0 + ear_t", "-barrel_r", 0.0]]
d["commands"] = cm
d["meta"].update({
    "material": "6061-T6",
    "process": "CNC 3 axis, 2 setups, no 3D contouring",
    "setups": ("+X: barrel OD R barrel_r (side milling), ear outline (R12 blends, R8 bosses), ear face, R3 ear root "
               "(bull-nose corner), R2 outline round (corner-rounding cutter), bearing bore O65, O8.5 sleeve reliefs. -X: "
               "back plane, pilot ring R pilot_r with its 1.5 nose (corner-rounding cutter), motor barrel pocket down to "
               "the stator seat, lug reliefs and rib slot (straight end mill along X), O60 passage, roll_m_n x O3.4 "
               "through, O8.04 sleeve bores."),
    "notes": ["Cost variant of parts/roll_housing.json (scratch/legs_cnc/gen_variants.py): straight barrel instead of "
              "the crown; pairs with roll_retainer_flat (same R barrel_r at the joint)."],
})
save("roll_housing_2p5d", d)

# ---------------------------------------------------------------- roll retainer
d = load("roll_retainer"); cm = copy.deepcopy(d["commands"])
s = idx(cm, "RetainerSk", "sketch.create"); f = idx(cm, "RetainerDome")
cm[s:f + 1] = [
    C("sketch.create", plane="XY", name="RetainerSk"),
    C("sketch.line", points=[["rr_x0", "rr_bore"], ["rr_x0", "barrel_r"], ["rr_x0 + rf_t", "barrel_r"], ["rr_x0 + rf_t", "rr_bore"]], closed=True),
    C("sketch.finish"),
    C("solid.revolve", sketch="RetainerSk", axis="X", operation="new", body_name="RollRetainer", name="RetainerRing"),
]
first = next(i for i, c in enumerate(cm) if c["command"] != "parameters.add")
cm.insert(first, P("rf_t", "5 mm", "flat ring thickness: head seat rr_t (3.45) + 1.55 of counterbore wall; heads stand 1.45 proud "
                                   "as before (top at x -49.0)"))
d["commands"] = cm
d["meta"].update({
    "material": "6061",
    "process": "CNC 3 axis, 2 setups (or plate + one setup): flat ring, no 3D surfaces; ISO 2768-m",
    "setups": "Plate 6 mm or more: -X face (bearing side) flat, O60 bore and O90.4 OD profiles; +X face to 5.0, "
              "roll_m_n x O3.4 through and O6.5 spot faces down to rr_t. Break edges 0.5.",
    "notes": ["Cost variant of parts/roll_retainer.json (scratch/legs_cnc/gen_variants.py): flat ring sized for the "
              "JLCCNC subsidy class 200 x 200 x 15 with no side features."],
})
save("roll_retainer_flat", d)

# ---------------------------------------------------------------- input crank
d = load("input_crank"); cm = copy.deepcopy(d["commands"])
cm[idx(cm, "PinBore")]["params"]["diameter"] = "pivot_sleeve_od - 0.2 mm"
d["commands"] = cm
d["meta"].update({
    "process": "3 axis CNC, 3 setups; ISO 2768-m throughout; pin bore drilled 5.8, reamed 6 H7 at assembly",
    "notes": ["Cost variant of parts/input_crank.json (scratch/legs_cnc/gen_variants.py): only the pin bore differs "
              "(5.8 for an in-house 6 H7 hand reamer), so the part can go on the 2768-m-only subsidy."],
})
save("input_crank_sub", d)
print("wrote carrier_2p5d, roll_housing_2p5d, roll_retainer_flat, input_crank_sub")
