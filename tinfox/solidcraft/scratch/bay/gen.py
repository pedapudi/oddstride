#!/usr/bin/env python3
"""Write parts/pack_receiver.json, parts/block_keeper.json and parts/side_door.json.

Body frame, mm. All interface positions are parameter expressions; this file only
emits the command scripts (the JSON files are the source of truth once written).
"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]


def P(name, expr):
    return {"command": "parameters.add", "params": {"name": name, "expression": expr}}


def C(cmd, **params):
    return {"command": cmd, "params": params}


class Sketch:
    """Closed profiles of lines and arcs with sketch-local ids counted here."""

    def __init__(self, plane, offset, name):
        self.cmds = [C("sketch.create", plane=plane, offset=offset, name=name)]
        self.nl = 0
        self.na = 0

    def profile(self, start, segs):
        """segs: ('L', pt) or ('A', center, end, clockwise). Closes back to start."""
        first = None
        prev = None
        for i, s in enumerate(segs):
            if s[0] == "L":
                pts = [prev if prev else start, s[1]]
                self.cmds.append(C("sketch.line", points=pts))
                self.nl += 1
                ref = f"l{self.nl}"
                if first is None:
                    first = f"{ref}.start"
                prev = f"{ref}.end"
            else:
                _, ctr, end, cw = s
                st = prev if prev else start
                self.cmds.append(C("sketch.arc.center_point", center=ctr, start=st, end=end, clockwise=cw))
                self.na += 1
                ref = f"a{self.na}"
                if first is None:
                    first = f"{ref}.start"
                prev = f"{ref}.end"
        self.cmds.append(C("sketch.line", points=[prev, first]))
        self.nl += 1

    def done(self):
        self.cmds.append(C("sketch.finish"))
        return self.cmds


def box(name, x0, x1, y0, y1, z0, z1, op, **kw):
    return C("solid.box", length=f"({x1}) - ({x0})", width=f"({y1}) - ({y0})", height=f"({z1}) - ({z0})",
             center=[f"(({x0}) + ({x1}))/2", f"(({y0}) + ({y1}))/2", f"(({z0}) + ({z1}))/2"],
             operation=op, name=name, **kw)


def cyl(name, d, h, base, axis, op, **kw):
    return C("solid.cylinder", diameter=d, height=h, base=base, axis=axis, operation=op, name=name, **kw)


# ------------------------------------------------------------------ receiver
def receiver():
    c = []
    prm = [
        ("rc_c", "51 mm"),                 # pack centre |X|
        ("rc_stop", "-20 mm"),             # head stop plane Y (pack head front)
        ("rc_head_top", "floor_z + 79.5 mm"),  # pack on floor, M18-DIMENSIONS 79.5 (low)
        ("rc_roof", "rc_head_top + 1 mm"),
        ("rc_lip_top", "rc_roof - 9.2 mm"),
        ("rc_lip_bot", "rc_roof - 12.2 mm"),
        ("rc_slot_hw", "23.5 mm"),         # slot 47.0
        ("rc_lip_hw", "19.25 mm"),         # lip gap 38.5
        ("rc_wall_hw", "31 mm"),           # rail wall outer face
        ("rc_fr", "1.5 mm"),             # T-slot profile corners (clears a sharp head corner)
        ("rc_pr", "3 mm"),               # plunge-cut pocket corners
        ("rc_lip_len", "44.3 mm"),         # lips end where the latch pocket starts
        ("rc_latch", "57.3 mm"),           # latch wall to head stop
        ("rc_pocket_hw", "28.5 mm"),       # pocket span 57.0
        ("rc_cam", "1.7 mm"),              # 45 deg cam-out face of the latch landing
        ("rc_wall_len", "rc_latch + rc_cam"),  # 59.0: hump lean limit at lip bottom
        ("rc_roof_len", "63.5 mm"),        # <= 64 past the stop at the roof
        ("rc_xo", "rc_c + rc_wall_hw"),
        ("rc_yb", "-41 mm"),               # -Y face (electronics bay boundary)
        ("rc_blade_drop", "3.2 mm"),       # blade top below roof
        ("rc_fl_top", "rc_roof - rc_blade_drop + 6.13 mm"),  # vendor block: flange top 6.13 above blade top
        ("rc_fl_bot", "rc_fl_top - 28 mm"),
        ("rc_fl_y0", "rc_stop - 3.95 mm"), # flange front face (nose 12 past stop)
        ("rc_fl_t", "3.35 mm"),            # flange slot (3.1 flange)
        ("rc_fl_hw", "16.7 mm"),           # flange slot half width (33.0 flange)
        ("rc_cr_w", "2 mm"),
        ("rc_nose_hw", "13.7 mm"),         # 27.4 window for the 26.7 nose
        ("rc_nose_top", "rc_fl_top - 3.6 mm"),
        ("rc_tab_hw", "13.95 mm"),
        ("rc_tab_floor", "rc_fl_top - 17.1 mm"),
        ("rc_saddle_y", "rc_stop - 16.7 mm"),
        ("rc_saddle_top", "rc_tab_floor + 3.2 mm"),
        ("rc_kp_hx", "80.2 mm"),
        ("rc_kp_y1", "rc_fl_y0 + 1.65 mm"),
        ("rc_kp_z", "41 mm"),
        ("rc_ins_d", "5.6 mm"),            # M4 heat-set insert hole
        ("rc_ins_h", "10 mm"),
        ("rc_ks_y", "-32 mm"),
        ("rc_ks_x", "74 mm"),
        ("rc_rs_y", "rc_stop + 56 mm"),
        ("rc_fin_hw", "5 mm"),
        ("rc_fin_y0", "24 mm"),
        ("rc_fin_y1", "96.1 mm"),
        ("rc_fin_z0", "-14 mm"),
        ("rc_fs_y", "85 mm"),
        ("rc_ds_z1", "32 mm"),
        ("rc_ds_z2", "-8 mm"),
        ("rc_lt_z", "rc_roof + 4 mm"),
    ]
    c += [P(n, e) for n, e in prm]
    c.append(box("Plate", "-rc_xo", "rc_xo", "rc_yb", "rc_stop + rc_roof_len", "rc_roof", "deck_z", "new",
                 body_name="PackReceiver"))
    c.append(box("BlockZone", "-rc_xo", "rc_xo", "rc_yb", "rc_stop", "rc_lip_bot", "rc_roof", "join"))

    # Rail walls: XZ sketch (sketch y = -Z), extruded +Y from the stop.
    sk = Sketch("XZ", "rc_stop", "WallSketch")
    for k in (1, -1):            # pack side
        cx = "rc_c" if k > 0 else "(-rc_c)"
        for s in (1, -1):        # outer/inner wall of that slot
            sg = "+" if s > 0 else "-"
            X = lambda v: f"{cx} {sg} ({v})"
            sk.profile([X("rc_slot_hw"), "-rc_lip_bot"], [
                ("L", [X("rc_wall_hw"), "-rc_lip_bot"]),
                ("L", [X("rc_wall_hw"), "-rc_roof"]),
                ("L", [X("rc_slot_hw - rc_fr"), "-rc_roof"]),
                ("A", [X("rc_slot_hw - rc_fr"), "rc_fr - rc_roof"], [X("rc_slot_hw"), "rc_fr - rc_roof"], s < 0),
            ])
    c += sk.done()
    c.append(C("solid.extrude", distance="rc_wall_len", operation="join", name="Walls"))

    sk = Sketch("XZ", "rc_stop", "LipSketch")
    for k in (1, -1):
        cx = "rc_c" if k > 0 else "(-rc_c)"
        for s in (1, -1):
            sg = "+" if s > 0 else "-"
            X = lambda v: f"{cx} {sg} ({v})"
            sk.profile([X("rc_lip_hw"), "-rc_lip_bot"], [
                ("L", [X("rc_slot_hw"), "-rc_lip_bot"]),
                ("L", [X("rc_slot_hw"), "-(rc_lip_top + rc_fr)"]),
                ("A", [X("rc_slot_hw - rc_fr"), "-(rc_lip_top + rc_fr)"], [X("rc_slot_hw - rc_fr"), "-rc_lip_top"], s < 0),
                ("L", [X("rc_lip_hw"), "-rc_lip_top"]),
            ])
    c += sk.done()
    c.append(C("solid.extrude", distance="rc_lip_len", operation="join", name="Lips"))

    # Latch landings: cut from -Z through the rail walls (no lips under them).
    sk = Sketch("XY", "rc_lip_bot - 0.5 mm", "LatchSketch")
    for k in (1, -1):
        cx = "rc_c" if k > 0 else "(-rc_c)"
        for s in (1, -1):
            sg = "+" if s > 0 else "-"
            X = lambda v: f"{cx} {sg} ({v})"
            Y = lambda v: f"rc_stop + {v}"
            sk.profile([X("rc_slot_hw - rc_fr - 0.1 mm"), Y("rc_lip_len")], [
                ("L", [X("rc_pocket_hw - rc_pr"), Y("rc_lip_len")]),
                ("A", [X("rc_pocket_hw - rc_pr"), Y("rc_lip_len + rc_pr")], [X("rc_pocket_hw"), Y("rc_lip_len + rc_pr")], s < 0),
                ("L", [X("rc_pocket_hw"), Y("rc_latch")]),
                ("L", [X("rc_pocket_hw - rc_cam"), Y("rc_latch + rc_cam")]),
                ("L", [X("rc_pocket_hw - rc_cam"), Y("rc_latch + rc_cam + 0.5 mm")]),
                ("L", [X("rc_slot_hw - rc_fr - 0.1 mm"), Y("rc_latch + rc_cam + 0.5 mm")]),
            ])
    c += sk.done()
    c.append(C("solid.extrude", distance="rc_roof - rc_lip_bot + 0.5 mm", operation="cut", name="LatchLandings"))

    # Terminal block pockets, one per pack.
    for k, tag in ((1, "R"), (-1, "L")):
        cx = "rc_c" if k > 0 else "(-rc_c)"
        X = lambda v, sg: f"{cx} {sg} ({v})"
        c.append(box(f"NoseWindow{tag}", X("rc_nose_hw", "-"), X("rc_nose_hw", "+"), "rc_fl_y0 - 0.5 mm", "rc_stop + 0.5 mm",
                     "rc_lip_bot - 1 mm", "rc_nose_top", "cut", targets=["PackReceiver"]))
        c.append(box(f"Cradle{tag}", X("rc_fl_hw + rc_cr_w", "-"), X("rc_fl_hw + rc_cr_w", "+"),
                     "rc_fl_y0 - rc_fl_t - rc_cr_w", "rc_fl_y0", "rc_fl_bot - 0.2 mm - rc_cr_w", "rc_lip_bot", "join"))
        c.append(box(f"Saddle{tag}", X("rc_tab_hw + 2 mm", "-"), X("rc_tab_hw + 2 mm", "+"),
                     "rc_yb", "rc_saddle_y", "rc_saddle_top - 7.5 mm", "rc_lip_bot", "join"))
        c.append(box(f"FlangeSlot{tag}", X("rc_fl_hw", "-"), X("rc_fl_hw", "+"), "rc_fl_y0 - rc_fl_t", "rc_fl_y0",
                     "rc_fl_bot - 0.2 mm", "deck_z + 1 mm", "cut", targets=["PackReceiver"]))
        c.append(box(f"TabPocket{tag}", X("rc_tab_hw", "-"), X("rc_tab_hw", "+"), "rc_saddle_y", "rc_fl_y0 - rc_fl_t",
                     "rc_tab_floor", "deck_z + 1 mm", "cut", targets=["PackReceiver"]))
        c.append(box(f"LeadExit{tag}", X("rc_tab_hw", "-"), X("rc_tab_hw", "+"), "rc_yb - 1 mm", "rc_saddle_y",
                     "rc_saddle_top", "deck_z + 1 mm", "cut", targets=["PackReceiver"]))
    sk = Sketch("XY", "rc_kp_z", "KeeperRecessSketch")
    sk.cmds.append(C("sketch.rectangle.rounded", p0=["-rc_kp_hx", "rc_yb - 6 mm"], p1=["rc_kp_hx", "rc_kp_y1"], radius="rc_pr"))
    c += sk.done()
    c.append(C("solid.extrude", distance="deck_z - rc_kp_z + 1 mm", operation="cut", name="KeeperRecess"))

    # Lightening pockets from the deck face, R5 corners, 4 mm roof left over the slots.
    sk = Sketch("XY", "rc_lt_z", "LighteningSketch")
    for x0, x1 in (("rc_c - 19.5 mm", "rc_c + 19.5 mm"), ("-rc_c - 19.5 mm", "-rc_c + 19.5 mm"), ("-13 mm", "13 mm")):
        sk.cmds.append(C("sketch.rectangle.rounded", p0=[x0, "rc_stop + 4 mm"], p1=[x1, "rc_stop + 50 mm"], radius="5 mm"))
    c += sk.done()
    c.append(C("solid.extrude", distance="deck_z - rc_lt_z + 1 mm", operation="cut", name="Lightening"))

    # Centre fin: inner pack guide and door-screw carrier.
    # YZ sketch (sketch x = +Y, sketch y = +Z); underside slants up toward the receiver body.
    c.append(C("sketch.create", plane="YZ", offset="-rc_fin_hw", name="FinSketch"))
    c.append(C("sketch.line", closed=True, points=[
        ["rc_fin_y0", "deck_z"], ["rc_fin_y1", "deck_z"], ["rc_fin_y1", "rc_fin_z0"],
        ["rc_fin_y1 - 20 mm", "rc_fin_z0"], ["rc_fin_y0", "rc_roof - 4.5 mm"]]))
    c.append(C("sketch.finish"))
    c.append(C("solid.extrude", distance="2*rc_fin_hw", operation="join", name="Fin"))
    # Pockets from below between the terminal blocks (open toward -Z).
    sk = Sketch("XY", "rc_lip_bot - 1 mm", "UnderPocketSketch")
    for x0, x1 in (("6 mm", "rc_c - rc_fl_hw - rc_cr_w - 2 mm"), ("-(rc_c - rc_fl_hw - rc_cr_w - 2 mm)", "-6 mm")):
        sk.cmds.append(C("sketch.rectangle.rounded", p0=[x0, "rc_yb + 2 mm"], p1=[x1, "rc_fl_y0"], radius="rc_pr"))
    c += sk.done()
    c.append(C("solid.extrude", distance="rc_kp_z - 4 mm - rc_lip_bot + 1 mm", operation="cut", name="UnderPockets"))

    # M4 heat-set insert holes.
    ins = [("InsKeeperC", "0 mm", "rc_ks_y", "rc_kp_z"), ("InsKeeperR", "rc_ks_x", "rc_ks_y", "rc_kp_z"),
           ("InsKeeperL", "-rc_ks_x", "rc_ks_y", "rc_kp_z"), ("InsRearR", "rc_c", "rc_rs_y", "deck_z"),
           ("InsRearL", "-rc_c", "rc_rs_y", "deck_z"), ("InsFinTop", "0 mm", "rc_fs_y", "deck_z")]
    for n, x, y, z in ins:
        c.append(cyl(n, "rc_ins_d", "rc_ins_h + 1 mm", [x, y, f"{z} - rc_ins_h"], "Z", "cut"))
    for n, z in (("InsDoorTop", "rc_ds_z1"), ("InsDoorBot", "rc_ds_z2")):
        c.append(cyl(n, "rc_ins_d", "rc_ins_h + 1 mm", ["0 mm", "rc_fin_y1 - rc_ins_h", z], "Y", "cut"))

    c.append(C("material.assign", bodies=["PackReceiver"], material="PLA"))
    c.append(C("appearance.assign", bodies=["PackReceiver"], color="#1e211f"))
    meta = {"bodies": ["PackReceiver"], "mirror_y": False,
            "material": "PETG-CF print (PLA stand-in in the model)",
            "process": "FDM, printed upside down on the deck face (Z 49.25 on the bed): slots, lips, latch landings, "
                       "cradles and fin grow away from the bed; lips overhang 4.25 mm, lightening and keeper pockets "
                       "open at the bed. 4 walls, 30 % gyroid. 8 x M4 heat-set inserts after printing.",
            "setups": "-Z: rail walls, lip faces, latch landings (lip-free below), nose windows, cradles, under-pockets and fin "
                      "outline (end mill <= 6, R3 corners). +Y (accepted): T-slot under-lip faces along Y "
                      "from the open +Y end (end mill <= 3 for the R1.5 roof and lip corners). +Z: lightening "
                      "pockets, keeper recess, flange slots (3 mm end mill; lengthen to +-17.6 for full-radius ends on a CNC variant), tab pockets, lead exits, "
                      "6 insert holes. +Y: 2 door insert holes in the fin end."}
    return {"meta": meta, "commands": c}


# ------------------------------------------------------------------ keeper
def keeper():
    c = []
    prm = [("kp_c", "51 mm"), ("kp_hx", "80 mm"), ("kp_y0", "-41 mm"), ("kp_y1", "-22.5 mm"),
           ("kp_z0", "41 mm"),
           ("kp_fl_top", "floor_z + 79.5 mm + 1 mm - 3.2 mm + 6.13 mm"),  # = receiver rc_fl_top
           ("kp_fl_y0", "-23.95 mm"), ("kp_fl_t", "3.35 mm"),
           ("kp_cable_y", "-36.7 mm"), ("kp_cable_z", "30.5 mm"),  # 7.4 OD lead on the 23.53 saddle, 0.4 grip
           ("kp_sx", "74 mm"), ("kp_sy", "-32 mm")]
    c += [P(n, e) for n, e in prm]
    c.append(C("sketch.create", plane="XY", offset="kp_z0", name="KeeperSketch"))
    c.append(C("sketch.rectangle.rounded", p0=["-kp_hx", "kp_y0"], p1=["kp_hx", "kp_y1"], radius="3.5 mm"))
    c.append(C("sketch.finish"))
    c.append(C("solid.extrude", distance="deck_z - kp_z0", operation="new", body_name="BlockKeeper", name="KeeperPlate"))
    for k, tag in ((1, "R"), (-1, "L")):
        cx = "kp_c" if k > 0 else "(-kp_c)"
        c.append(box(f"FlangeTongue{tag}", f"{cx} - 16.5 mm", f"{cx} + 16.5 mm", "kp_fl_y0 - kp_fl_t + 0.2 mm",
                     "kp_fl_y0 - 0.2 mm", "kp_fl_top + 0.1 mm", "kp_z0", "join"))
        c.append(box(f"CableTongue{tag}", f"{cx} - 13.75 mm", f"{cx} + 13.75 mm", "kp_y0", "kp_cable_y - 0.2 mm",
                     "kp_cable_z", "kp_z0", "join"))
    for n, x in (("HoleC", "0 mm"), ("HoleR", "kp_sx"), ("HoleL", "-kp_sx")):
        c.append(cyl(n, "m4_clear", "deck_z - kp_z0 + 2 mm", [x, "kp_sy", "kp_z0 - 1 mm"], "Z", "cut"))
    c.append(C("material.assign", bodies=["BlockKeeper"], material="PLA"))
    c.append(C("appearance.assign", bodies=["BlockKeeper"], color="#1e211f"))
    meta = {"bodies": ["BlockKeeper"], "mirror_y": False,
            "material": "PETG-CF print (PLA stand-in in the model)",
            "process": "FDM, printed on its top face (Z 49.25 on the bed); tongues grow away from the bed.",
            "setups": "+Z: plate outline and 3 x 4.5 holes. -Z: tongue faces (open, straight end mill)."}
    return {"meta": meta, "commands": c}


# ------------------------------------------------------------------ door
def door():
    c = []
    prm = [("sd_hx", "96.5 mm"), ("sd_y_out", "104 mm"), ("sd_y_in", "100 mm"), ("sd_y_skin", "101 mm"),
           ("sd_z_bot", "floor_z - sheet_t"), ("sd_z_top", "deck_z + sheet_t"),
           ("sd_z_lo", "floor_z + 0.5 mm"), ("sd_z_hi", "deck_z - 0.5 mm"),
           ("sd_rim_y", "97 mm"), ("sd_rim_z", "sd_z_hi - 3.25 mm"),
           ("sd_hook_x", "60 mm"), ("sd_hook_hw", "10 mm"), ("sd_hook_y", "94 mm"), ("sd_hook_t", "2.725 mm"),
           ("sd_s_z1", "32 mm"), ("sd_s_z2", "-8 mm"), ("sd_boss_d", "11 mm"), ("sd_boss_y", "96.6 mm"),
           ("sd_cb_d", "8.5 mm"), ("sd_cb_h", "4.4 mm"),
           ("sd_rec_hw", "22 mm"), ("sd_rec_z", "44 mm"), ("sd_rec_w", "8 mm"), ("sd_rec_d", "2 mm")]
    c += [P(n, e) for n, e in prm]
    # Section in YZ (sketch x = +Y, sketch y = +Z), extruded along X.
    c.append(C("sketch.create", plane="YZ", offset="-sd_hx", name="DoorSection"))
    c.append(C("sketch.line", closed=True, points=[
        ["sd_y_out", "sd_z_bot"], ["sd_y_out", "sd_z_top"], ["sd_y_skin", "sd_z_top"], ["sd_y_skin", "sd_z_hi"],
        ["sd_rim_y", "sd_z_hi"], ["sd_rim_y", "sd_rim_z"], ["sd_y_in", "sd_rim_z"], ["sd_y_in", "sd_z_lo"],
        ["sd_y_skin", "sd_z_lo"], ["sd_y_skin", "sd_z_bot"]]))
    c.append(C("sketch.finish"))
    c.append(C("solid.extrude", distance="2*sd_hx", operation="new", body_name="SideDoor", name="Panel"))
    for k, tag in ((1, "R"), (-1, "L")):
        x = "sd_hook_x" if k > 0 else "(-sd_hook_x)"
        c.append(box(f"HookLeg{tag}", f"{x} - sd_hook_hw", f"{x} + sd_hook_hw", "sd_y_skin", "sd_y_out",
                     "sd_z_bot - sd_hook_t - 0.3 mm", "sd_z_bot", "join"))
        c.append(box(f"HookTongue{tag}", f"{x} - sd_hook_hw", f"{x} + sd_hook_hw", "sd_hook_y", "sd_y_skin",
                     "sd_z_bot - sd_hook_t - 0.3 mm", "sd_z_bot - 0.3 mm", "join"))
    for n, z in (("BossTop", "sd_s_z1"), ("BossBot", "sd_s_z2")):
        c.append(cyl(n, "sd_boss_d", "sd_y_in - sd_boss_y + 0.5 mm", ["0 mm", "sd_boss_y", z], "Y", "join"))
    for n, z in (("ScrewTop", "sd_s_z1"), ("ScrewBot", "sd_s_z2")):
        c.append(cyl(n + "Hole", "m4_clear", "sd_y_out - sd_boss_y + 2 mm", ["0 mm", "sd_boss_y - 1 mm", z], "Y", "cut"))
        c.append(cyl(n + "Cbore", "sd_cb_d", "sd_cb_h + 1 mm", ["0 mm", "sd_y_out - sd_cb_h", z], "Y", "cut"))
    # Finger recess: rounded slot (R3.5) on the outer face (XZ sketch: sketch y = -Z, normal +Y).
    c.append(C("sketch.create", plane="XZ", offset="sd_y_out", name="RecessSketch"))
    c.append(C("sketch.rectangle.rounded", p0=["-sd_rec_hw", "-(sd_rec_z + sd_rec_w/2)"],
               p1=["sd_rec_hw", "-(sd_rec_z - sd_rec_w/2)"], radius="sd_rec_w/2 - 0.5 mm"))
    c.append(C("sketch.finish"))
    c.append(C("solid.extrude", distance="sd_rec_d", direction="negative", operation="cut", name="FingerRecess"))
    c.append(C("material.assign", bodies=["SideDoor"], material="PLA"))
    c.append(C("appearance.assign", bodies=["SideDoor"], color="#e9e2d0"))
    meta = {"bodies": ["SideDoor"], "mirror_y": False,
            "material": "PETG-CF print (PLA stand-in in the model)",
            "process": "FDM, printed on its outer face (Y 104 on the bed); hooks, rim and bosses grow away from it. "
                       "Same part used twice: +Y battery door, and -Y service panel turned 180 deg about Z.",
            "setups": "+Y (outer face): outline, finger recess (R4 ends), 2 counterbores 8.5 x 4.4. "
                      "-Y (inner face): panel step, rim, bosses, hook tongues (side faces from -Y, open), "
                      "2 x 4.5 through holes."}
    return {"meta": meta, "commands": c}


if __name__ == "__main__":
    for name, fn in (("pack_receiver", receiver), ("block_keeper", keeper), ("side_door", door)):
        (ROOT / "parts" / f"{name}.json").write_text(json.dumps(fn(), indent=1) + "\n")
        print("wrote", name)
