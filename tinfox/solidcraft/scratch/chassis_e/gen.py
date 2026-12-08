#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Chassis E (small body, shoulder-extension form, symmetric brow): writes the parameter block
parts/chassis_e_tools/e_params.json and the part scripts parts/chassis_e_*.json.

Every E part loads the parameter block as its meta.base_recipe, so a dimension is changed in one
place (PARAMS below, or `bin/sc run --in build/chassis_e_x.sc --param e_...=...` on a saved part).
Body frame, mm: x forward, y left, z up, hip-roll axes at z 0, hips at x +-e_hip_x (DL 56.7).
Run: python3 scratch/chassis_e/gen.py  (then ./build.py parts/chassis_e_<name>.json)
"""
import json, math, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
PARTS = ROOT / "parts"
BASE = "parts/chassis_e_tools/e_params.json"
FANS_FILE = "design-notes/chassis-ideas/small-body/fans_e.json"   # fan list and outlets (air-path study)

# (name, expression, basis). Order matters: later entries use earlier ones.
PARAMS = [
    # ---- frame and wheelbase
    ("e_dl", "56.7 mm", "wheelbase stretch of the small-body layout: the boards between the roll cans need x +-119 (small-body README)"),
    ("e_hip_x", "hip_px + e_dl/2", "front hip axis x; the legs keep their leg-frame parts"),
    ("e_fo", "e_hip_x + hx0", "end-frame outer face (hip mating face, INTERFACES)"),
    ("e_fi", "e_fo - frame_t", "end-frame inner face"),
    ("e_can_x0", "e_hip_x - 129 mm", "RS06 roll-motor rear cap, inboard end of the roll can"),
    # ---- section (small-body README)
    ("e_hw", "70 mm", "half width of the skin (forms/masters.py HW): core 130/2 + 2.6 air + 2.4 skin; the exposed-actuator form keeps it over the whole body"),
    ("e_roof", "76 mm", "flat roof: logic parts 60.9 + track boss 3 + dado 9.725 + skin 2.4"),
    ("e_sheet", "3.175 mm", "1/8 in 6061 sheet: floor and rear deck"),
    ("e_belly", "-50.5 mm", "belly outer face: core parts -45.825 - 1.5 air - sheet"),
    ("e_belly_in", "e_belly + e_sheet", "floor sheet top"),
    ("e_skin", "2.4 mm", "printed wall (soft, practice)"),
    ("e_shell_x", "119 mm", "shell ends of the earlier parametric lower body (form reference for the lobe flare), 2.25 inboard of the roll cans (can_x0 121.25)"),
    ("e_zup", "47 mm", "lid underside over the cans: can top 45.2 + 1.8"),
    ("e_reveal", "0.8 mm", "reveal between neighbouring printed pieces"),
    ("e_split_lo", "e_belly_in - e_reveal/2", "lower split at the floor top: tunnel ends above, belly bottom and nose below; the tunnel ends' foot blocks land on the floor sheet"),
    ("e_shoulder_x", "e_can_x0 - 2 mm", "start of the can tunnels (haunch openings), 2 inboard of the roll cans: the tunnel ends' walls close the body there"),
    ("e_tub_x", "e_fi - 0.8 mm", "outer ends of the tunnel ends: the frame-band edge of the skin (forms/masters.py FI - 0.8)"),
    ("e_deck_hw", "e_hw - e_skin - 2.8 mm", "rear deck half width: 0.4 inside the belly flank's top tongue (y 65.2..67.2), which drops past the deck edge when the belly comes off"),
    ("e_seat_z", "e_belly - 30 mm + 2.5 mm", "head seat of the M3 x 30 screws from below (belly and nose): 2.5 of thread in the floor sheet, tip under its top face"),
    # ---- radius family (look; R2 >= 3 for 6 mm cutters)
    ("e_R1", "9 mm", "primary perimeter round: roof shoulder, plan corners, lower body bottom edge, nose; 0.15-0.25 x local depth and the lid is 20 deep, so 9 keeps a flat flank band under the round (12 read as a pillow)"),
    ("e_R2", "3.5 mm", "feature blends (collar lip, window and slot ends), internal milled corners: >= 3 for a 6 mm cutter"),
    ("e_R3", "0.8 mm", "edge breaks on openings"),
    # ---- packs and dock
    ("e_pack_x1", "-56.35 mm", "pack front faces (two M18 FORGE 8.0, layout)"),
    ("e_pack_x0", "e_pack_x1 - 134.6 mm", "pack rear faces"),
    ("e_deck_z0", "frame_z1", "rear deck underside on the rear frame top land"),
    ("e_deck_z1", "e_deck_z0 + e_sheet", "rear deck top"),
    ("e_split", "e_deck_z0 + e_sheet", "upper split: lid and dock above, belly flanks and tunnel ends below, on one plane at the deck top, so every piece has one flat bed face (printability study); the lid and dock drop to the haunch openings over the shoulders"),
    ("e_dock_t", "4.675 mm", "dock tray (receiver) thickness, as chassis D's twin receiver"),
    ("e_pack_z0", "e_deck_z1 + e_dock_t", "pack underside on the dock tray"),
    # ---- frame tie (spine) and its joints
    ("e_spine_z0", "61.4 mm", "spine underside: logic and PDN2 part tops 60.875 + 0.5"),
    ("e_spine_t", "6.35 mm", "1/4 in 6061 plate"),
    ("e_spine_hy", "19.05 mm", "spine half width: 1/4 x 1.5 in 6061 bar stock, cut to length and drilled (no profile cut); between the T-tracks (track edge |y| 22.5)"),
    ("e_post_hy", "22 mm", "front-frame post half width (spine and brow joints)"),
    ("e_tongue_x0", "-50 mm", "deck tongue riser, ahead of the pack front and the PDN2 start"),
    ("e_tongue_x1", "46 mm", "deck tongue end: the tongue runs forward from the riser as the top chord and the panel of the E-stop and power button (3.175 sheet, inside the 1-6 mm clamping range of 22 mm operators, which the 6.35 spine is not), then laps 18 over the spine (four M4, two dowels) ahead of them"),
    ("e_spine_x0", "e_tongue_x1 - 18 mm", "spine rear end: 18 of lap under the tongue, as before; the void under the tongue (x -47..28, |y| < 22, z 17..67) takes the E-stop and button bodies"),
    ("e_estop_x", "-20 mm", "E-stop axis on the tongue: the body behind the panel (Schneider XB5AS8442, 42 fore-aft x 32 across, assumed envelope) clears the deck riser (x -46.8) by 5.8 and the T-track trough walls (|y| 20.1) by 4.1"),
    ("e_pwr_x", "16 mm", "power button axis on the tongue: its lid opening (21) keeps 4.7 of roof to the E-stop head's opening (41.6)"),
    ("e_ef_top", "42.8 mm", "end-frame top edge outboard of the post: lead gate floor (chassis D)"),
    # ---- tub
    ("e_tub_fz", "45.2 mm", "front tunnel end's wall top: logic PCB underside 46.775 - 1.5"),
    ("e_lip_w", "7 mm", "floor lip width of the earlier parametric lower body (kept for its generator; the split pieces do not use it)"),
    ("e_floor_hw", "64 mm", "floor sheet half width: 3.6 inside the belly flank (inner face 67.6), so the belly drops past it"),
    # ---- belly and fans (fan set: FANS_FILE envelopes; the 120 x 25 belly inlet is the first entry)
    ("e_fan_d", "25 mm", "belly fan depth (NF-F12 industrialPPC-3000, 120 x 25; fans_e.json)"),
    ("e_plenum", "5.8 mm", "inlet plenum and woven filter under the belly fan (fans.json belly_z -83.7)"),
    ("e_bot_z", "e_belly - e_fan_d - e_plenum - e_skin", "belly line: the body deepens by the belly fan (33.2) instead of gaining a pod"),
    ("e_bot_hw", "66 mm", "belly-line half width: slight inward chamfer of the lower flank; the R1 bottom round must clear the fan corners (inner R9.6 holds the 120 fan corner at 7.6 from its centre)"),
    ("e_bar_r", "700 mm", "lower-body flank: one large arc from (e_hw, split) to (e_bot_hw, belly line), a slight barrel (about 2 mm) on the dark sides; used by the earlier parametric lower body; the split pieces take their section from the master skin (forms/masters.py)"),
    ("e_bar_L", "sqrt((e_bot_hw - e_hw)^2 + (e_bot_z - e_split)^2)", "flank arc chord"),
    ("e_bar_h", "sqrt(e_bar_r^2 - (e_bar_L/2)^2)", "flank arc centre distance from the chord"),
    ("e_bar_cy", "(e_hw + e_bot_hw)/2 + e_bar_h*(e_bot_z - e_split)/e_bar_L", "flank arc centre y (+y side)"),
    ("e_bar_cz", "(e_split + e_bot_z)/2 - e_bar_h*(e_bot_hw - e_hw)/e_bar_L", "flank arc centre z"),
    # ---- tracks
    ("e_trk_y", "32 mm", "T-track centre lines (owner: flush track on a flat top)"),
    ("e_trk_x0", "-49 mm", "track run ahead of the packs"),
    ("e_trk_x1", "110 mm", "track run end"),
    ("e_trk_w", "19.05 mm", "3/4 in T-track"),
    ("e_trk_h", "9.525 mm", "3/8 in T-track"),
    ("e_dado_w", "e_trk_w + 0.4 mm", "dado width"),
    ("e_dado_d", "e_trk_h + 0.2 mm", "dado depth"),
    ("e_crown_r", "400 mm", "roof crown radius across Y (section master; look, >= 350): 6 mm fall from the centre to the waist edge"),
    ("e_roof_c", "e_roof + (e_trk_y + e_trk_w/2 + 1 mm)^2/(2*e_crown_r)", "crown apex: the crown passes through e_roof at the track spot faces' outer edges, so the flush tracks sit in planar spot faces at e_roof"),
    ("e_crn_zc", "e_roof_c - e_crown_r", "crown arc centre z"),
    # ---- head (plans study: dome front 126.5 ahead of the front hip axis; collar limit is the hip-pitch motor)
    ("e_head_dx", "126.5 mm", "L2 dome front ahead of the front hip axis"),
    ("e_l2_pitch", "15 deg", "L2 axis pitched down"),
    ("e_l2_h", "65 mm", "L2 overall height (lidars.json)"),
    ("e_l2_x", "e_hip_x + e_head_dx - e_l2_h*cos(e_l2_pitch)", "L2 seat centre x"),
    ("e_col_r", "43.5 mm", "collar outer radius: L2 base 37.5 + 3 air + 3 wall"),
    ("e_col_ri", "40.5 mm", "collar bore: L2 base 37.5 + 3 air (L2 manual: leave air around it)"),
    ("e_col_s0", "6 mm", "collar back disc thickness behind the seat"),
    ("e_col_s1", "12 mm", "collar ring length ahead of the seat"),
    ("e_head_drop", "12 mm", "collar lip top below the roof: the roof falls through the neck into the head (forms/masters.py HEAD_DROP)"),
    ("e_l2_z", "e_roof - e_head_drop - e_col_r*cos(e_l2_pitch) + e_col_s1*sin(e_l2_pitch)", "L2 seat centre z: the collar ring's top at its lip sits e_head_drop under the roof (forms/masters.py l2_frame)"),
    # ---- upper master layout (plan outline and side profile of lid + brow)
    ("e_lobe_hw", "roll_y + 45.7 mm + 2 mm + e_skin", "shoulder shrouds over the roll drums: roll-housing rim r 45.7 about the roll axis + 2 air + skin; they stop at the end-frame faces, ahead of everything that rolls"),
    ("e_skirt_z", "0 mm", "shoulder skirt lower edge: down to the drum axis, the drum's lower half shows below the shoulder. The skirts cover the drums' sides, so a leg slides out only after its shoulder piece is off (front: lid; rear: packs and dock); checked with the removal path"),
    ("e_flare_x0", "e_shell_x - (e_lobe_hw + e_R1 + 1 mm - e_hw)*tan(30 deg)", "lobe S-flare start, so the flare (60 deg to the axis) ends at e_shell_x"),
    ("e_flare_x1", "e_shell_x", "lobe S-flare end at the tub end: the whole flare lies below the lid, which stops at the split, so its round ends on the split face; the lobes run full width from e_shell_x over the drums"),
    ("e_lobe_r", "e_lobe_hw - roll_y", "shoulder lobe outer radius about the roll axis: the lobes are shells concentric with the drums (rim 45.7 + 2 running gap + skin)"),
    ("e_flank_a", "50 deg", "shoulder flank angle below horizontal (section master; look): tangent from the crown's R1 shoulder onto the drum-concentric lobe, so the shoulder wraps the drum over its upper 40 deg"),
    ("e_T_y", "roll_y + e_lobe_r*sin(e_flank_a)", "flank-to-lobe tangent point y"),
    ("e_T_z", "e_lobe_r*cos(e_flank_a)", "flank-to-lobe tangent point z"),
    ("e_plan_hw", "e_lobe_hw + e_R1 + 1 mm", "plan master half width at the lobes: its R1 corners stay outside the section, so the section shapes the lobe sides and the plan only ends them"),
    ("e_plan_r", "2*e_R1", "convex plan corners, and the shoulder of the rear (flat-topped) section where the flank turns 50 deg: twice the perimeter round, so R1 can run around and across them (equal radii degenerate)"),
    ("e_flare_r", "40 mm", "S-flare radii (look; concave >= 1.5 R1)"),
    ("e_lobe_x1", "e_fi - e_reveal", "lobe front face at the end-frame inner face (both ends): the concave root and the start of the nose taper then lie inside the lid, so the perimeter round runs along the nose sides and ends square on the lid/brow split"),
    ("e_root_r", "1.5*e_R1", "concave root from the lobe front into the nose (>= 1.5 R1 so the perimeter round survives)"),
    ("e_nose_hw0", "52 mm", "nose half width at the root (look: nearly the body width; front windows need the lobe face beside it)"),
    ("e_nose_x1", "e_l2_x + 14 mm", "nose plan ends at the collar crest (x l2 + 14), so the roof runs into the collar top and stays behind the front lip; the L2 bore is cut back out after the union"),
    ("e_nose_hw1", "22 mm", "nose half width at the collar: its R1 top corners then lie on the ring's outer surface (in-plane radius 43.6 against 43.5)"),
    ("e_brow_zb", "e_split", "nose underside over the hip-pitch motors: motor top 47 + 9 at stand; at roll 44 the motor top edge sweeps the line z = |y| - 1.6, 6+ under the nose corner"),
            # ---- camera nose
    ("e_cam_l", "18 mm", "camera reserve depth"),
    ("e_cam_x0", "e_fo - e_skin - 1 mm - e_cam_l", "stereo camera rear: the camera sits in the nose behind its front wall (1 air), under the floor sheet"),
    ("e_cam_hy", "42.5 mm", "camera reserve half width"),
    ("e_cam_z0", "-74.8 mm", "camera reserve bottom"),
    ("e_cam_z1", "-50.8 mm", "camera reserve top (24 tall, under the floor)"),
    ("e_nose_x0", "e_shoulder_x - e_skin", "belly/nose split, on the front tunnel end's inner face: the belly (bottom from the rear face, flanks between the tunnel ends) is 290.6 long and prints on end (H2D 325); the nose is the bottom under the front tunnel end and frame"),
    ("e_nose_hw", "e_cam_hy + 0.5 mm + e_skin", "nose half width"),
    # ---- boards (merge study pending: switch with e_core_l 116 / 176 and the PDN2 envelope part)
    ("e_core_l", "130 mm", "core power board along body x (board x 0..130 -> body x 65..-65; scratch/chassis_e/lower/core_map.py)"),
    ("e_core_w", "116 mm", "core power board along body y (board y 0..116 -> body y 58..-58)"),
    ("e_core_z0", "e_belly_in + 1.5 mm", "core face-down parts bottom"),
    ("e_core_top", "e_core_z0 + 29.7 mm", "core plate top (parts 20.5 + PCB 1.6 + gap 6 + plate 1.6)"),
    ("e_pdn2_y0", "-66 mm", "PDN2 outboard face of its envelope, 1.6 inside the belly flank (67.6); since 2026-12-07 the bare board's carrier (parts/pdn2_carrier_e.json) stands in Z 6..18 of the old 19 mm fin space, the rest is air"),
    ("e_pdn2_d", "41 mm", "PDN2 depth: parts 20.5 + PCB 1.6 + 19 behind the board (was the machined heatsink, now parts/superseded/; the bare board's standoffs and carrier use 18 of it and the open gap is the board's back-face air path, electronics/layout/pdn2/heatsink/README.md sections 0 and 7)"),
    ("e_pdn2_h", "64 mm", "PDN2 height on edge: 100 x 64 board (pdn2.kicad_pcb, 2026-12-07 re-placement)"),
    ("e_pdn2_z0", "-15.125 mm", "PDN2 bottom edge: kept where it was so the fin band covers the booster's 60 face (z -11..49); the top (48.9) is now under the split and 2 under the logic PCB"),
    ("e_logic_x0", "47 mm", "logic board rear"),
    ("e_logic_l", "112 mm", "logic board length"),
    ("e_logic_hw", "55 mm", "logic board half width"),
    ("e_logic_z0", "46.775 mm", "logic PCB underside: 1.5 over the front roll can"),
    ("e_pdn2_l", "100 mm", "PDN2 board length (100 x 64)"),
    ("e_pdn2_x0", "e_logic_x0 - 1 mm - e_pdn2_l", "PDN2 rear edge: front edge 1 behind the logic board (the PDN2 top at 48.9 is above the logic PCB underside 46.8, so they must not overlap in x); 7.5 ahead of the booster fan face (x -62) for the shroud"),
    ("e_pdn2_plug", "e_roof - e_skin - (e_pdn2_z0 + e_pdn2_h)", "room above the PDN2 top edge for the five upward plugs (XT30 x 3, GH x 2) and their cable bends, to the lid ceiling near |y| 45..66; the lid comes off for plug service"),
    ("e_cap_x", "-42.5 mm", "core C_PROT_DAMP (330 uF, 12.5 x 25) at board (107.5, 92.5): body x = 65 - board x, body y = 58 - board y (lower/core_map.py, checked against the layout); it hangs 25 below the PCB, 4.5 below the other core parts"),
    ("e_cap_y", "-34.5 mm", "see e_cap_x"),
    ("e_cap_d", "12.5 mm", "C_PROT_DAMP can diameter"),
    ("e_cap_z0", "e_core_z0 + 20.5 mm - 25 mm", "C_PROT_DAMP bottom: PCB underside -25.3 minus 25 = -50.3; passes through the floor's link-fuse window and sits 0.2 over the belly fan frame top (-50.5)"),
]

R1, R2, R3 = "e_R1", "e_R2", "e_R3"
import sys
sys.path.insert(0, str(ROOT))
import tinfox_params
_ENV = tinfox_params.values()
for _n, _e, _b in PARAMS:
    _ENV[_n] = tinfox_params.evaluate(_e, _ENV)


def num(*exprs):
    """Face picks (shell, print face) take numbers only: evaluate at generation time (fixed in the saved design)."""
    return [round(tinfox_params.evaluate(e, _ENV), 4) for e in exprs]
c = lambda command, **p: {"command": command, "params": p}


def params_recipe():
    cs = []
    for n, e, b in PARAMS:
        cs.append(c("parameters.add", name=n, expression=e, comment=b, **({"unit": ""} if n.endswith("_n") else {})))
    return {"commands": cs}


def write(name, meta, cmds):
    meta = {"base_recipe": BASE, "mirror_y": False, **meta}
    (PARTS / f"{name}.json").write_text(json.dumps({"meta": meta, "commands": cmds}, indent=1))


def box(name, x0, x1, y0, y1, z0, z1, op="new", body=None, targets=None):
    p = dict(length=f"({x1}) - ({x0})", width=f"({y1}) - ({y0})", height=f"({z1}) - ({z0})",
             corner=[x0, y0, z0], operation=op, name=name)
    if body:
        p["body_name"] = body
    if targets:
        p["targets"] = targets
    return c("solid.box", **p)


def rrect(sk, plane, off, p0, p1, r):
    return [c("sketch.create", plane=plane, offset=off, name=sk),
            c("sketch.rectangle.rounded", p0=p0, p1=p1, radius=r), c("sketch.finish")]


def cyl(name, base, axis, d, h, op="cut", targets=None):
    p = dict(name=name, base=base, axis=axis, diameter=d, height=h, operation=op)
    if targets:
        p["targets"] = targets
    return c("solid.cylinder", **p)


def dowels(name, xy, z, h):
    """Two Ø4 dowel holes (H7, reamed; ISO 2338 m6 x 12 pins) per frame joint: the pins carry the joint's in-plane
    couple in bearing, which the 4 M4 cannot hold by friction (about 30 N·m at 3.75 kN preload and mu 0.2, against
    30..48 N·m of chord-end moment at the 33.8 N·m torsion case; NOTES.md, Structure). Placed diagonally across
    the joint, 18..35 apart."""
    return [cyl(f"{name}{i}", [x, y, z], "Z", "4 mm", h) for i, (x, y) in enumerate(xy)]


def finish(body, color, material="Aluminum"):
    return [c("material.assign", bodies=[body], material=material),
            c("appearance.assign", bodies=[body], color=color)]


AL, IVORY, DARK, TRACK = "#9a9b98", "#e9e2d0", "#2a2d2b", "#3b3f43"


# ---------------------------------------------------------------- end frames
def end_frame(front):
    """6061 plate, YZ profile extruded along X from e_fi to e_fo. Keeps the chassis D actuator
    interface (motor windows R45.5, hip taps, stop bar, lead reliefs); the 194-wide top beam is cut
    back to the lead-gate floor, the bottom bar reaches the floor sheet, and the centre column rises
    to a post (front: spine and brow joint, top e_spine_z0) or to the deck land (rear: frame_z1)."""
    top = "e_spine_z0" if front else "frame_z1"
    # Profile (traversed counter-clockwise, material on the left). Every corner is rounded from the one radius family:
    # convex corners R2 (bottom bar, gate top where the window meets the top line, post or land top), inside corners
    # R2 (>= 3 for a 6 mm cutter), and the narrow tip where the bottom-gate ledge meets the window R3 (an R2 there
    # would consume the 4.8 ledge). The profile cut runs round the outline, so the rounds cost no operation.
    gy, gz, rc, R, r3 = "30 mm", "-34 mm", "e_R2", "e_R2", "e_R3"
    W = "frame_window_r"
    ph = "e_post_hy"
    # tip fillet (r3) between the gate ledge z = gz and the window circle (centre (roll_y, 0)), outside the circle
    t1y = f"(roll_y - sqrt(({W} + {r3})^2 - ({gz} + {r3})^2))"
    t2 = lambda s_: [f"{s_}(roll_y + ({W})/({W} + {r3})*({t1y} - roll_y))", f"({W})/({W} + {r3})*({gz} + {r3})"]
    # gate-top fillet (R) between the window circle and the top line z = e_ef_top
    t4y = f"(roll_y - sqrt(({W} + {R})^2 - (e_ef_top - {R})^2))"
    t3 = lambda s_: [f"{s_}(roll_y + ({W})/({W} + {R})*({t4y} - roll_y))", f"({W})/({W} + {R})*(e_ef_top - {R})"]
    k = []
    k.append(c("sketch.create", plane="YZ", offset="e_fi", name="FrameProfile"))
    L = lambda p0, p1: c("sketch.line", points=[p0, p1])
    A = lambda cen, p0, p1, cw: c("sketch.arc.center_point", center=cen, start=p0, end=p1, clockwise=cw)
    k += [L([f"-{gy} + {R}", "e_belly_in"], [f"{gy} - {R}", "e_belly_in"]),
          A([f"{gy} - {R}", f"e_belly_in + {R}"], [f"{gy} - {R}", "e_belly_in"], [gy, f"e_belly_in + {R}"], False),
          L([gy, f"e_belly_in + {R}"], [gy, f"{gz} - {rc}"]),
          A([f"{gy} + {rc}", f"{gz} - {rc}"], [gy, f"{gz} - {rc}"], [f"{gy} + {rc}", gz], True),
          L([f"{gy} + {rc}", gz], [t1y, gz]),
          A([t1y, f"{gz} + {r3}"], [t1y, gz], t2(""), False),
          A(["roll_y", "0 mm"], t2(""), t3(""), True),
          A([t4y, f"e_ef_top - {R}"], t3(""), [t4y, "e_ef_top"], False),
          L([t4y, "e_ef_top"], [f"{ph} + {rc}", "e_ef_top"]),
          A([f"{ph} + {rc}", f"e_ef_top + {rc}"], [f"{ph} + {rc}", "e_ef_top"], [ph, f"e_ef_top + {rc}"], True),
          L([ph, f"e_ef_top + {rc}"], [ph, f"{top} - {R}"]),
          A([f"{ph} - {R}", f"{top} - {R}"], [ph, f"{top} - {R}"], [f"{ph} - {R}", top], False),
          L([f"{ph} - {R}", top], [f"-{ph} + {R}", top]),
          A([f"-{ph} + {R}", f"{top} - {R}"], [f"-{ph} + {R}", top], [f"-{ph}", f"{top} - {R}"], False),
          L([f"-{ph}", f"{top} - {R}"], [f"-{ph}", f"e_ef_top + {rc}"]),
          A([f"-{ph} - {rc}", f"e_ef_top + {rc}"], [f"-{ph}", f"e_ef_top + {rc}"], [f"-{ph} - {rc}", "e_ef_top"], True),
          L([f"-{ph} - {rc}", "e_ef_top"], [f"-{t4y}", "e_ef_top"]),
          A([f"-{t4y}", f"e_ef_top - {R}"], [f"-{t4y}", "e_ef_top"], t3("-"), False),
          A(["-roll_y", "0 mm"], t3("-"), t2("-"), True),
          A([f"-{t1y}", f"{gz} + {r3}"], t2("-"), [f"-{t1y}", gz], False),
          L([f"-{t1y}", gz], [f"-{gy} - {rc}", gz]),
          A([f"-{gy} - {rc}", f"{gz} - {rc}"], [f"-{gy} - {rc}", gz], [f"-{gy}", f"{gz} - {rc}"], True),
          L([f"-{gy}", f"{gz} - {rc}"], [f"-{gy}", f"e_belly_in + {R}"]),
          A([f"-{gy} + {R}", f"e_belly_in + {R}"], [f"-{gy}", f"e_belly_in + {R}"], [f"-{gy} + {R}", "e_belly_in"], False)]
    k.append(c("sketch.finish"))
    k.append(c("solid.extrude", sketch="FrameProfile", distance="frame_t", operation="new", body_name="EndFrame", name="Plate"))
    # roll-stop bar: chassis D construction, carried with the hip (stop faces 20.05 / 31.45 beyond the frame face)
    k += [c("parameters.add", name="ef_stop_b", expression="10 deg"),
          c("parameters.add", name="ef_stop_r", expression="barrel_r + 2 mm"),
          c("parameters.add", name="ef_stop_x0", expression="e_fo + 20.05 mm", comment="housing ear-to-crown corner + leg-swap pull + 1.2 (chassis D 165.5)"),
          c("parameters.add", name="ef_stop_x1", expression="e_fo + 31.45 mm", comment="1 mm short of the cup's -X extreme (chassis D 176.9)"),
          c("parameters.add", name="ef_web_hy", expression="6 mm"),
          c("parameters.add", name="ef_bar_ye", expression="roll_y - ef_stop_r*cos(ef_stop_b)"),
          c("parameters.add", name="ef_bar_ze", expression="ef_stop_r*sin(ef_stop_b)"),
          c("parameters.add", name="ef_bar_zc", expression="roll_y*tan(ef_stop_b)")]
    k.append(c("sketch.create", plane="YZ", offset="e_fo - 1 mm", name="StopBarProfile"))
    k.append(c("sketch.arc.center_point", center=["roll_y", "0 mm"], start=["ef_bar_ye", "ef_bar_ze"], end=["ef_bar_ye", "-ef_bar_ze"], clockwise=False))
    k.append(c("sketch.line", points=[["ef_bar_ye", "-ef_bar_ze"], ["0 mm", "-ef_bar_zc"], ["-ef_bar_ye", "-ef_bar_ze"]]))
    k.append(c("sketch.arc.center_point", center=["-roll_y", "0 mm"], start=["-ef_bar_ye", "-ef_bar_ze"], end=["-ef_bar_ye", "ef_bar_ze"], clockwise=False))
    k.append(c("sketch.line", points=[["-ef_bar_ye", "ef_bar_ze"], ["0 mm", "ef_bar_zc"], ["ef_bar_ye", "ef_bar_ze"]]))
    k.append(c("sketch.finish"))
    k.append(c("solid.extrude", sketch="StopBarProfile", distance="ef_stop_x1 - e_fo + 1 mm", operation="new", body_name="StopBar", name="StopBarBlank"))
    k.append(c("sketch.create", plane="XY", offset="-ef_bar_zc - 2 mm", name="StopBarPlan"))
    k.append(c("sketch.line", points=[["e_fo - 2 mm", "-ef_web_hy"], ["ef_stop_x0 - 3 mm", "-ef_web_hy"]]))
    k.append(c("sketch.arc.center_point", center=["ef_stop_x0 - 3 mm", "-ef_web_hy - 3 mm"], start=["ef_stop_x0 - 3 mm", "-ef_web_hy"], end=["ef_stop_x0", "-ef_web_hy - 3 mm"], clockwise=True))
    k.append(c("sketch.line", points=[["ef_stop_x0", "-ef_web_hy - 3 mm"], ["ef_stop_x0", "-roll_y"], ["ef_stop_x1 + 2 mm", "-roll_y"], ["ef_stop_x1 + 2 mm", "roll_y"], ["ef_stop_x0", "roll_y"], ["ef_stop_x0", "ef_web_hy + 3 mm"]]))
    k.append(c("sketch.arc.center_point", center=["ef_stop_x0 - 3 mm", "ef_web_hy + 3 mm"], start=["ef_stop_x0", "ef_web_hy + 3 mm"], end=["ef_stop_x0 - 3 mm", "ef_web_hy"], clockwise=True))
    k.append(c("sketch.line", points=[["ef_stop_x0 - 3 mm", "ef_web_hy"], ["e_fo - 2 mm", "ef_web_hy"], ["e_fo - 2 mm", "-ef_web_hy"]]))
    k.append(c("sketch.finish"))
    k.append(c("solid.extrude", sketch="StopBarPlan", distance="2*ef_bar_zc + 4 mm", operation="intersect", targets=["StopBar"], name="StopBarPlanTrim"))
    k.append(c("solid.combine", target="EndFrame", tools=["StopBar"], operation="join", name="RollStopBar"))
    # hip joint: two M4 taps per hip with sleeve counterbores (unchanged interface, Y +-15, Z +-25)
    k.append(cyl("HipTap", ["e_fi - 1 mm", "-(ear_y + roll_y)", "-ear_z"], "X", "3.3 mm", "frame_t + 2 mm"))
    k.append(cyl("HipSleeveCbore", ["e_fo - 1.15 mm", "-(ear_y + roll_y)", "-ear_z"], "X", "8.06 mm", "2.15 mm"))
    k.append(c("solid.pattern.rectangular", features=["HipTap", "HipSleeveCbore"], dir1=[0, 1, 0], count1=2,
               spacing1="2*(ear_y + roll_y)", dir2=[0, 0, 1], count2=2, spacing2="2*ear_z", name="HipHoles"))
    # floor joint: four M4 taps from below in the bottom bar, spread for moment (spine stiffness check)
    for i, y in enumerate(("-24 mm", "-10 mm", "10 mm", "24 mm")):
        k.append(cyl(f"FloorTap{i}", ["e_fi + frame_t/2", y, "e_belly_in - 1 mm"], "Z", "3.3 mm", "11 mm"))
    k += dowels("FloorDowel", (("e_fi + 3.5 mm", "17 mm"), ("e_fo - 3.5 mm", "-17 mm")), "e_belly_in - 1 mm", "10 mm")
    # top joint: four M4 taps in the post (front: spine, inside its 38.1 bar) or land (rear: deck)
    for i, y in enumerate(("-13 mm", "-4 mm", "4 mm", "13 mm") if front else ("-16 mm", "-4 mm", "4 mm", "16 mm")):
        k.append(cyl(f"TopTap{i}", ["e_fi + frame_t/2", y, f"{top} - 9 mm"], "Z", "3.3 mm", "10 mm"))
    dy = "8.5 mm" if front else "10 mm"
    k += dowels("TopDowel", (("e_fi + 3.5 mm", dy), ("e_fo - 3.5 mm", f"-{dy}")), f"{top} - 9 mm", "10 mm")
    if front:
        # brow root: four M4 taps along X in the post's outer face
        for i, (y, z) in enumerate((("-16 mm", "57 mm"), ("-4 mm", "57 mm"), ("4 mm", "57 mm"), ("16 mm", "57 mm"))):   # brow flange row (split.py), clear of the top dowels
            k.append(cyl(f"BrowTap{i}", ["e_fo - 9 mm", y, z], "X", "3.3 mm", "10 mm"))
        # brake-resistor land on the inner face (no part yet): four M3 taps. On the front frame because the core's
        # brake terminal sits at the board's front edge (lower/core_map.json); the wire runs about 0.25 m.
        for i, (y, z) in enumerate((("-10 mm", "-30 mm"), ("10 mm", "-30 mm"), ("-10 mm", "-12 mm"), ("10 mm", "-12 mm"))):
            k.append(cyl(f"ResistorTap{i}", ["e_fi - 1 mm", y, z], "X", "2.5 mm", "9 mm"))
    # upper roll lead reliefs (chassis D)
    for s, n in ((1, "L"), (-1, "R")):
        k.append(c("sketch.create", plane="YZ", offset="e_fi", name=f"LeadRelief{n}"))
        k.append(c("sketch.rectangle.rounded", p0=[f"{s}*35 mm", "32 mm"], p1=[f"{s}*47 mm", "e_ef_top + 10 mm"], radius="3 mm"))
        k.append(c("sketch.finish"))
        k.append(c("solid.extrude", sketch=f"LeadRelief{n}", distance="2.5 mm", operation="cut", name=f"UpperRollLeadRelief{n}"))
    k += finish("EndFrame", AL)
    setups = ("+X: profile through-cut (2D, R3 inside corners), stop-bar faces and pockets, hip sleeve counterbores and M4 taps"
              + (", brow M4 taps" if front else "") + "; +Z: top taps; -Z: floor taps"
              + ("" if front else "; -X: resistor M3 taps"))
    write("chassis_e_end_frame" + ("" if front else "_rear"),
          dict(bodies=["EndFrame"], material="6061-T6", process="3-axis CNC from 13 plate",
               setups=setups, note="front copy: post for the spine and brow; rear copy: deck land (placed turned 180 deg about Z)"), k)


# ---------------------------------------------------------------- floor sheet (belly, bottom chord)
# Floor access windows (x0, x1, y0, y1 in mm; corners R2). The floor is the bottom torsion chord, so instead of one
# long opening (whose two side strips were the chord's weak point) it has a window under each group of core service
# items, sized for the tool or fingers that reach them from below with the belly off, with floor left between
# them and round the eight core standoffs. Items and their body positions: lower/core_map.json (board x 0..130 ->
# body x 65..-65, board y 0..116 -> body y 58..-58, parts down). Stiffness: lower/floor_fe.py (2,170 N/mm against
# 929 for the old opening). Access: lower/core_access.py.
# battery lead passes through the deck and the dock tray (lower/route_check.py): each lead rises from the core's posts
# beside the body wall and passes up into the dock under its pack's front end, where the pack adapter sits (not yet
# modelled). Left lead (battery -) at y 59 behind the core; right lead (battery +) at y -61.5 in the column behind the
# PDN2 booster. Slots x c +- 8, from 4.5 inboard of the lead to the deck edge (an open notch in the 2D cut).
LEAD_PASSES = [(-60.35, 42.95), (-110.0, -50.0), (-103.0, -57.5)]   # deck passes (lower/routes.py): battery -, battery +, pack GH4
def gen_hw_deck():
    return _ENV['e_deck_hw']


FLOOR_WINDOWS = [
    ("Link", -92, -65, -60, -18),          # link XT30 (2+2) and GH5 plugs pull out along -x (the XT30 withdraws 7.75 before
                                           # the rear breakout face at -90) and then drop out: plug x -73..-89 after 7 mm,
                                           # 3 mm each side; courtyards y -56.4..-21.7 + 3.5
    ("PostsOut", -64, -43, -14, 54),       # P_OUT +, -, -2 posts at x -53.5, y 43 / 20 / -3: lug, M5 x 8 key and fingers,
                                           # +-10.5 in x (the standoffs at x -37.9 / -37.1 keep 3 mm of land)
    ("FuseAux", -50, -23, -45, -21),       # link fuse F_AUX (x -32.5, y -40.6..-21.4) pulled straight down, puller or
                                           # fingers either side; also passes C_PROT_DAMP (Ø12.5 at -42.5, -34.5)
    ("FuseBrake", 6.9, 25.1, 31.7, 59),    # brake fuse F_BRAKE (x 16, y 35.7..54.9), as above
    ("BatMinusBrake", 43, 80, 1, 50.5),    # BAT- post (56, 14) and the brake terminal's two screws (57.5, 34.5 / 44.5),
                                           # with its wire entry at the board edge (x 65): wire fed in along -x
    ("BatPlus", 43, 69, -42, -20),         # BAT+ post (56, -31)
    ("EdgeA", -7, 17.5, -70, -47.7),       # power-button GH2 and master switch at the right edge (y -58): latch and pull -y
    ("EdgeB", 25.5, 57.5, -70, -47.7),     # arm switch, e-stop GH3, pack-mid GH4 (standoff land at x 21.5 between A and B)
    ("Air", -30, 38, -14, 24),             # belly-fan air into the core parts layer where no service item needs a window
]
CORE_MOUNTS = [(61.5, -54.5), (-37.1, 32.2), (-25.5, -54.5), (21.5, -54.5), (28.5, 54.5), (-38.7, -15.8), (61.5, 54.5), (-37.9, 8.5)]  # H_MOUNT 1..8


def floor():
    k = rrect("FloorPlan", "XY", "e_belly", ["-e_fo", "-e_floor_hw"], ["e_fo", "e_floor_hw"], R2)
    k.append(c("solid.extrude", sketch="FloorPlan", distance="e_sheet", operation="new", body_name="Floor", name="Sheet"))
    for n, x0, x1, y0, y1 in FLOOR_WINDOWS:
        k += rrect(f"Win{n}", "XY", "e_belly - 1 mm", [f"{x0} mm", f"{y0} mm"], [f"{x1} mm", f"{y1} mm"], R2)
        k.append(c("solid.extrude", sketch=f"Win{n}", distance="e_sheet + 2 mm", operation="cut", name=f"Win{n}Cut"))
    z = "e_belly - 1 mm"; h = "e_sheet + 2 mm"
    for sx in (1, -1):
        for i, y in enumerate(("-24 mm", "-10 mm", "10 mm", "24 mm")):
            k.append(cyl(f"FrameHole{sx}{i}", [f"{sx}*(e_fi + frame_t/2)", y, z], "Z", "4.5 mm", h))
        # dowels matching the frames' (the rear frame is turned 180 deg about Z, so its (x, y) maps to (-x, -y))
        k += dowels(f"FrameDowel{sx}", ((f"{sx}*(e_fi + 3.5 mm)", f"{sx}*17 mm"), (f"{sx}*(e_fo - 3.5 mm)", f"-{sx}*17 mm")), z, h)
        for sy in (1, -1):
            # tunnel ends: one M3 x 10 down through each end's foot block into the floor, between the two tunnels
            k.append(cyl(f"TunnelTap{sx}{sy}", [f"{sx}*(e_shoulder_x + 4 mm)", f"{sy}*11 mm", z], "Z", "2.5 mm", h))
    # core: eight M3 screws up through the floor into the M3 x 22 F-F hex standoffs at the board's H_MOUNT holes
    for i, (x, y) in enumerate(CORE_MOUNTS):
        k.append(cyl(f"CoreStandoff{i + 1}", [f"{x} mm", f"{y} mm", z], "Z", "3.4 mm", h))
    # belly and nose posts (M3 x 30 from below). The belly fan no longer screws into the floor: three of its corner
    # holes fall under core service windows, so it is held to the belly (M3 x 30 and a nut on its top flange)
    for i, (x, y) in enumerate(BELLY_SCREWS + NOSE_SCREWS):
        k.append(cyl(f"BellyTap{i}", [x, y, z], "Z", "2.5 mm", h))
    # camera ribbons (two 15-way FFC, 16 wide each) leave the camera's back and rise through one slot behind it, between the can tunnels
    k += rrect("CameraFfcSlot", "XY", "e_belly - 1 mm", ["e_cam_x0 - 9 mm", "-22 mm"], ["e_cam_x0 - 3 mm", "22 mm"], "2.9 mm")
    k.append(c("solid.extrude", sketch="CameraFfcSlot", distance="e_sheet + 2 mm", operation="cut", name="CameraFfcSlotCut"))
    k += finish("Floor", AL)
    write("chassis_e_floor", dict(bodies=["Floor"], material="6061-T6, 3.175 mm", process="Laser or waterjet, tap",
          setups="2D cut; taps from -Z; the windows are the core service openings (reached from below with the belly off) "
                 "and the belly fan's air inlet"), k)


# lap joint of the tongue on the spine (18 long from e_spine_x0): 4 M4 and 2 dowels diagonally; the rear lid screw between
TONGUE_M4 = [(f"e_spine_x0 + {dx} mm", f"{y} mm") for dx in (4, 14) for y in (-12, 12)]
TONGUE_DOWELS = (("e_spine_x0 + 6.5 mm", "6 mm"), ("e_spine_x0 + 11.5 mm", "-6 mm"))
LID_SCREWS = ("e_spine_x0 + 9 mm", "70 mm", "105 mm", "140 mm")    # lid to spine (the first through the lap)
DOCK_SCREWS = ("-150 mm", "-125 mm")    # dock rib to deck; the second moved from -75 so the pack series jumper (x -97) passes ahead of it
BELLY_SCREWS = [("-110 mm", "-35 mm"), ("-110 mm", "35 mm"), ("100 mm", "-30 mm"), ("100 mm", "30 mm")]   # outside the fan (|x| > 60)
NOSE_SCREWS = [("e_nose_x0 + 10 mm", "-30 mm"), ("e_nose_x0 + 10 mm", "30 mm"), ("e_cam_x0 - 8 mm", "-40 mm"), ("e_cam_x0 - 8 mm", "40 mm")]   # on the flat bottom (|y| <= 47), behind the camera


# ---------------------------------------------------------------- rear deck with the tongue that takes the spine
def deck():
    k = rrect("DeckPlan", "XY", "e_deck_z0", ["-e_fo", "-e_deck_hw"], ["e_pack_x1", "e_deck_hw"], R2)
    k.append(c("solid.extrude", sketch="DeckPlan", distance="e_sheet", operation="new", body_name="Deck", name="DeckSheet"))
    # tongue: flat to the riser, up to the top of the spine, forward over it (side profile, |y| <= e_spine_hy)
    t, tz = "e_sheet", "e_spine_z0 + e_spine_t"
    k.append(c("sketch.create", plane="XZ", offset="-e_spine_hy", name="TongueSide"))
    k.append(c("sketch.line", closed=True, points=[
        ["e_pack_x1 - 2 mm", "-e_deck_z0"], ["e_tongue_x0 + " + t, "-e_deck_z0"], ["e_tongue_x0 + " + t, f"-({tz})"],
        ["e_tongue_x1", f"-({tz})"], ["e_tongue_x1", f"-({tz} + {t})"], ["e_tongue_x0", f"-({tz} + {t})"],
        ["e_tongue_x0", "-e_deck_z1"], ["e_pack_x1 - 2 mm", "-e_deck_z1"]]))
    k.append(c("sketch.finish"))
    k.append(c("solid.extrude", sketch="TongueSide", distance="2*e_spine_hy", operation="join", targets=["Deck"], name="Tongue"))
    # bend radii (inside R = t)
    k.append(c("solid.fillet", edges=[["e_tongue_x0 + e_sheet", "0 mm", "e_deck_z0"], ["e_tongue_x0", "0 mm", f"{tz} + {t}"]], radius="e_sheet", tangent_chain=False, name="BendOuter"))
    k.append(c("solid.fillet", edges=[["e_tongue_x0", "0 mm", "e_deck_z1"], ["e_tongue_x0 + e_sheet", "0 mm", tz]], radius="1 mm", tangent_chain=False, name="BendInner"))
    z, h = "e_deck_z0 - 1 mm", "e_sheet + 2 mm"
    for i, y in enumerate(("-16 mm", "-4 mm", "4 mm", "16 mm")):
        k.append(cyl(f"FrameHole{i}", ["-(e_fi + frame_t/2)", y, z], "Z", "4.5 mm", h))
    k += dowels("FrameDowel", (("-(e_fi + 3.5 mm)", "-10 mm"), ("-(e_fo - 3.5 mm)", "10 mm")), z, h)
    for i, (x, y) in enumerate(TONGUE_M4):
        k.append(cyl(f"SpineHole{i}", [x, y, f"{tz} - 1 mm"], "Z", "4.5 mm", h))
    k += dowels("TongueDowel", TONGUE_DOWELS, f"{tz} - 1 mm", h)
    # the rear lid screw passes the lap into the spine tap; E-stop and power button through the tongue (fit.py)
    k.append(cyl("LidPass", [LID_SCREWS[0], "0 mm", f"{tz} - 1 mm"], "Z", "3.4 mm", h))
    k.append(cyl("EStopHole", ["e_estop_x", "0 mm", f"{tz} - 1 mm"], "Z", "22.3 mm", h))
    k.append(cyl("PowerHole", ["e_pwr_x", "0 mm", f"{tz} - 1 mm"], "Z", "16.2 mm", h))
    # PDN2 unit (PDN2 + heatsink + fan, electronics/layout/pdn2/heatsink): an ear of the deck sheet over the heatsink's
    # top rail, behind the board (y -64.8..-48, clear of the plugs on the parts side); two M3 x 8 down through it into
    # the rail (taps at heatsink X 98 / 76, chassis x -52 / -30, y -58), reached from above with the lid off
    k += rrect("DeckEar", "XY", "e_deck_z0", ["e_pack_x1 - 3 mm", "-e_deck_hw"], ["-24 mm", "-48 mm"], R2)
    k.append(c("solid.extrude", sketch="DeckEar", distance="e_sheet", operation="join", targets=["Deck"], name="DeckEarSheet"))
    for i, xx in enumerate(("-52 mm", "-30 mm")):
        k.append(cyl(f"Pdn2Hang{i}", [xx, "-58 mm", "e_deck_z0 - 1 mm"], "Z", "3.4 mm", "e_sheet + 2 mm"))
    sys.path.insert(0, str(ROOT / "scratch/chassis_e/lower"))
    import routes
    k += routes.deck_passes()      # battery leads and the pack GH4 through the deck (notches where they pass its front edge)
    for i, x in enumerate(DOCK_SCREWS):        # dock screws down the hollow rib between the packs
        k.append(cyl(f"DockTap{i}", [x, "0 mm", z], "Z", "2.5 mm", h))
    k += finish("Deck", AL)
    write("chassis_e_deck", dict(bodies=["Deck"], material="6061-T6, 3.175 mm", process="Laser cut, two brake bends (R 3.2), tap",
          setups="2D cut; bends; dock-tray M3 taps from +Z"), k)


# ---------------------------------------------------------------- spine (frame tie)
def spine():
    k = [c("sketch.create", plane="XY", offset="e_spine_z0", name="SpinePlan"),
         c("sketch.rectangle.rounded", p0=["e_spine_x0", "-e_spine_hy"], p1=["e_fo", "e_spine_hy"], radius=R2),   # cut from 1/4 plate
         c("sketch.finish"),
         c("solid.extrude", sketch="SpinePlan", distance="e_spine_t", operation="new", body_name="Spine", name="Plate")]
    z, h = "e_spine_z0 - 1 mm", "e_spine_t + 2 mm"
    for i, y in enumerate(("-13 mm", "-4 mm", "4 mm", "13 mm")):       # inside the 38.1 bar
        k.append(cyl(f"PostHole{i}", ["e_fi + frame_t/2", y, z], "Z", "4.5 mm", h))
    k += dowels("PostDowel", (("e_fi + 3.5 mm", "8.5 mm"), ("e_fo - 3.5 mm", "-8.5 mm")), z, h)
    k += dowels("TongueDowel", TONGUE_DOWELS, z, h)
    for i, (x, y) in enumerate(TONGUE_M4):
        k.append(cyl(f"TongueTap{i}", [x, y, z], "Z", "3.3 mm", h))
    for i, x in enumerate(LID_SCREWS):
        k.append(cyl(f"LidTap{i}", [x, "0 mm", z], "Z", "2.5 mm", h))
    k += finish("Spine", AL)
    write("chassis_e_spine", dict(bodies=["Spine"], material="6061-T6 plate 6.35 (1/4 in)", process="Laser or waterjet with the floor and deck, tap",
          setups="2D cut (R2 corners and every hole in the same program); taps from +Z; dowel holes reamed through the frame at first assembly"), k)


# ---------------------------------------------------------------- master layout of the body chain
# The light upper body (lid + brow) and the dark lower body (tub, belly, nose) are each cut from one master,
# so joint lines, widths and rounds agree by construction (elegant-part-design 2a, "a chain of parts").
FANS = json.loads((ROOT / FANS_FILE).read_text())
HOLE_PITCH = {120: 105.0, 80: 71.5, 60: 50.0, 40: 32.0}


def crown_z(y):
    return f"(e_crn_zc + sqrt(e_crown_r^2 - ({y})^2))"


def flank_y(z, ins="0 mm"):
    """y on the shoulder flank (+y side) at height z, for the section offset inward by ins."""
    return f"(roll_y + (e_lobe_r - {ins})*sin(e_flank_a) - (({z}) - (e_lobe_r - {ins})*cos(e_flank_a))/tan(e_flank_a))"


def upper_section(sk, x_off, ins="0 mm", zb="e_skirt_z", flat=None):
    """Section master of the light upper body (YZ, constant along X): crowned roof (e_crown_r), R1 shoulder built
    into the section, straight flank at e_flank_a tangent onto the lobe arc concentric with each roll drum
    (e_lobe_r about the roll axis) down to zb. ins > 0 gives the inner (cavity) section, every curve offset by ins:
    same centres, radii less ins, the flank moved in parallel."""
    r, Rc, a = f"(e_lobe_r - {ins})", f"(e_crown_r - {ins})", "e_flank_a"
    Ty, Tz = f"(roll_y + {r}*sin({a}))", f"({r}*cos({a}))"
    B = f"(-{Ty}*cos({a}) + ({Tz} - e_crn_zc)*sin({a}))"
    Cc = f"({Ty}^2 + ({Tz} - e_crn_zc)^2 - {Rc}^2)"
    t = f"(-{B} + sqrt({B}^2 - {Cc}))"
    Ey, Ez = f"({Ty} - {t}*cos({a}))", f"({Tz} + {t}*sin({a}))"
    Lx = f"(roll_y + sqrt({r}^2 - ({zb})^2))"
    if flat is not None:          # rear shoulders: the flank rises to a flat top (the pack seat) through the R1 shoulder
        Fy = f"({Ty} - (({flat}) - {Tz})/tan({a}))"
        return [c("sketch.create", plane="YZ", offset=x_off, name=sk),
                c("sketch.line", points=[[f"-{Lx}", zb], [Lx, zb]]),
                c("sketch.arc.center_point", center=["roll_y", "0 mm"], start="l1.end", end=[Ty, Tz], clockwise=False),
                c("sketch.line", points=["a1.end", [Fy, flat], [f"-{Fy}", flat], [f"-{Ty}", Tz]]),
                c("sketch.arc.center_point", center=["-roll_y", "0 mm"], start="l4.end", end="l1.start", clockwise=False),
                c("sketch.fillet", points=[{"a": "l2", "b": "l3"}], radius=f"e_plan_r - {ins}"),
                c("sketch.fillet", points=[{"a": "l3", "b": "l4"}], radius=f"e_plan_r - {ins}"),
                c("sketch.finish")]
    return [c("sketch.create", plane="YZ", offset=x_off, name=sk),
            c("sketch.line", points=[[f"-{Lx}", zb], [Lx, zb]]),
            c("sketch.arc.center_point", center=["roll_y", "0 mm"], start="l1.end", end=[Ty, Tz], clockwise=False),
            c("sketch.line", points=["a1.end", [Ey, Ez]]),
            c("sketch.arc.center_point", center=["0 mm", "e_crn_zc"], start="l2.end", end=[f"-{Ey}", Ez], clockwise=False),
            c("sketch.line", points=["a2.end", [f"-{Ty}", Tz]]),
            c("sketch.arc.center_point", center=["-roll_y", "0 mm"], start="l3.end", end="l1.start", clockwise=False),
            c("sketch.fillet", points=[{"a": "l2", "b": "a2"}], radius=f"e_R1 - {ins}"),
            c("sketch.fillet", points=[{"a": "a2", "b": "l3"}], radius=f"e_R1 - {ins}"),
            c("sketch.finish")]


def front_plan(sk, z, ins="0 mm"):
    """Plan master of the front upper body: rear edge, waist e_hw, S-flare out to the lobes (outside the section,
    so the section shapes the lobe sides), lobe front, concave root, nose taper to the collar. ins > 0 offsets it
    inward (convex radii less ins, concave more)."""
    x0 = f"e_pack_x1 + e_reveal + {ins}"
    hw, ph, n0, n1 = f"(e_hw - {ins})", f"(e_plan_hw - {ins})", f"(e_nose_hw0 - {ins})", f"(e_nose_hw1 - {ins})"
    lx, nx = f"(e_lobe_x1 - {ins})", f"(e_nose_x1 - {ins})"
    P = [[x0, f"-{hw}"], ["e_flare_x0", f"-{hw}"], ["e_flare_x1", f"-{ph}"], [lx, f"-{ph}"], [lx, f"-{n0}"], [nx, f"-{n1}"],
         [nx, n1], [lx, n0], [lx, ph], ["e_flare_x1", ph], ["e_flare_x0", hw], [x0, hw]]
    cv = f"e_plan_r - {ins}"
    ov = f"e_R1 - {ins}"                         # lobe outer corners lie outside the section: no round runs there
    radii = (f"e_flare_r + {ins}", f"e_flare_r - {ins}", ov, f"e_root_r + {ins}", cv, cv, f"e_root_r + {ins}", ov,
             f"e_flare_r - {ins}", f"e_flare_r + {ins}", cv, cv)
    k = [c("sketch.create", plane="XY", offset=z, name=sk), c("sketch.line", closed=True, points=P)]
    for i, r in enumerate(radii):
        k.append(c("sketch.fillet", points=[{"a": f"l{i + 1}", "b": f"l{(i + 1) % 12 + 1}"}], radius=r))
    return k + [c("sketch.finish")]


def upper_master(body):
    """The light upper body: plan master extruded, intersected with the section master (crown, R1 shoulder,
    flank, drum-concentric lobes) and the side master (underside rising over the hip-pitch motors), then one R1
    round on the plan-cut perimeter (two tangent chains: rear+waist+flares, and lobe fronts+nose)."""
    x0 = "e_pack_x1 + e_reveal"
    k = front_plan("MasterPlan", "e_skirt_z")
    k.append(c("solid.extrude", sketch="MasterPlan", distance="e_roof_c + 1 mm - e_skirt_z", operation="new", body_name=body, name="PlanMaster"))
    k += upper_section("MasterSection", "e_pack_x0 - 10 mm")
    k.append(c("solid.extrude", sketch="MasterSection", distance="e_nose_x1 + 80 mm - (e_pack_x0 - 10 mm)", operation="intersect", targets=[body], name="SectionMaster"))
    S = [[f"{x0} - 2 mm", "-(e_skirt_z - 1 mm)"], ["e_fo - e_reveal/2", "-(e_skirt_z - 1 mm)"], ["e_fo - e_reveal/2", "-(e_zup - 1 mm)"],
         ["e_fo + 8 mm", "-(e_zup - 1 mm)"], ["e_fo + 30 mm", "-e_brow_zb"],
         ["e_nose_x1 + 60 mm", "-e_brow_zb"], ["e_nose_x1 + 60 mm", "-(e_roof_c + 2 mm)"], [f"{x0} - 2 mm", "-(e_roof_c + 2 mm)"]]
    k += [c("sketch.create", plane="XZ", offset="-150 mm", name="MasterSide"), c("sketch.line", closed=True, points=S),
          c("sketch.fillet", points=[{"a": "l3", "b": "l4"}], radius="20 mm"),
          c("sketch.fillet", points=[{"a": "l4", "b": "l5"}], radius="20 mm"),
          c("sketch.finish"),
          c("solid.extrude", sketch="MasterSide", distance="300 mm", operation="intersect", targets=[body], name="SideMaster"),
          ]
    return k


def perimeter_round(picks):
    """The one R1 perimeter round, applied after the piece's split cuts so every tangent chain ends on a split face
    at an angle (a chain running down a lobe side to the skirt line would end where the plan face grazes the drum
    cylinder, which no round can follow)."""
    return [] if NOROUND else [c("solid.fillet", edges=[num(*p_) for p_ in picks], radius=R1, name="PerimeterRound")]


def upper_cavity(body, name, x0, x1, z0="e_skirt_z - 5 mm"):
    """Offset-pocket hollow of the upper master (solid.shell refuses the blended faces): the plan and section
    masters offset inward by the skin, limited to x0..x1 and open below z0, cut from body."""
    k = front_plan(name + "Plan", z0, "e_skin")
    k.append(c("solid.extrude", sketch=name + "Plan", distance=f"e_roof_c + 1 mm - ({z0})", operation="new", body_name=name, name=name + "PlanCut"))
    k += upper_section(name + "Section", "e_pack_x0 - 10 mm", "e_skin", "e_skirt_z - 5 mm")
    k.append(c("solid.extrude", sketch=name + "Section", distance="e_nose_x1 + 80 mm - (e_pack_x0 - 10 mm)", operation="intersect", targets=[name], name=name + "SectionCut"))
    k.append(box(name + "Span", x0, x1, "-150 mm", "150 mm", f"{z0} - 1 mm", "e_roof_c + 5 mm", op="intersect", targets=[name]))
    k.append(c("solid.combine", target=body, tools=[name], operation="cut", name=name + "Hollow"))
    return k


def collar(body):
    """L2 collar: one half-section revolved about the L2 axis (back disc + ring + outer lip round), then united
    with the nose and blended with R2."""
    a = "e_l2_pitch"
    def P(s, r):   # axial s, radial r (upward side) -> XZ sketch coords (X, -Z)
        return [f"e_l2_x + ({s})*cos({a}) + ({r})*sin({a})", f"-(e_l2_z - ({s})*sin({a}) + ({r})*cos({a}))"]
    ax = {"origin": ["e_l2_x", "0 mm", "e_l2_z"], "dir": [math.cos(math.radians(15)), 0, -math.sin(math.radians(15))]}
    return [c("sketch.create", plane="XZ", offset="0 mm", name="CollarSection"),
            c("sketch.line", closed=True, points=[P("-e_col_s0", "0 mm"), P("-e_col_s0", "e_col_r"), P("e_col_s1", "e_col_r"),
                                                  P("e_col_s1", "e_col_ri"), P("0 mm", "e_col_ri"), P("0 mm", "0 mm")]),
            c("sketch.fillet", points=[{"a": "l1", "b": "l2"}], radius=R1),
            c("sketch.fillet", points=[{"a": "l2", "b": "l3"}], radius=R3),
            c("sketch.finish"),
            c("solid.revolve", sketch="CollarSection", axis=ax, angle="360 deg", operation="new", body_name="Collar", name="CollarRevolve"),
            c("solid.combine", target=body, tools=["Collar"], operation="join", name="NoseCollar"),
            c("solid.cylinder", name="L2Bore", base=["e_l2_x", "0 mm", "e_l2_z"], axis={"x": math.cos(math.radians(15)), "y": 0, "z": -math.sin(math.radians(15))},
              diameter="2*e_col_ri", height="e_col_s1 + 20 mm", operation="cut")]


def bar_y(z, ins="0 mm"):
    """Lower-body flank (+y side) at height z: the e_bar_r arc, offset inward by ins."""
    return f"(e_bar_cy + sqrt((e_bar_r - {ins})^2 - (({z}) - e_bar_cz)^2))"


def lower_section(sk, x, inset="0 mm", top_extra="0 mm", z_top=None, z_bot=None, bottom_round=True):
    """Section master of the dark lower body (YZ at x): the flank is one large arc (e_bar_r) from e_hw at the split
    to e_bot_hw at the belly line, a slight barrel, then the R1 bottom round into the flat belly. The pieces take
    bands of it: tub (split to belly), belly and nose (belly to belly line). inset > 0 gives the inner section."""
    zt = z_top or f"e_belly + {top_extra}"
    zb = z_bot or f"e_bot_z + {inset}"
    yt, yb = bar_y(zt, inset), bar_y(zb, inset)
    k = [c("sketch.create", plane="YZ", offset=x, name=sk),
         c("sketch.line", points=[[yt, zt], [f"-{yt}", zt]]),
         c("sketch.arc.center_point", center=["-e_bar_cy", "e_bar_cz"], start="l1.end", end=[f"-{yb}", zb], clockwise=False),
         c("sketch.line", points=["a1.end", [yb, zb]]),
         c("sketch.arc.center_point", center=["e_bar_cy", "e_bar_cz"], start="l2.end", end="l1.start", clockwise=False)]
    if bottom_round:
        k += [c("sketch.fillet", points=[{"a": "a1", "b": "l2"}], radius=f"e_R1 - {inset}"),
              c("sketch.fillet", points=[{"a": "l2", "b": "a2"}], radius=f"e_R1 - {inset}")]
    return k + [c("sketch.finish")]


def window(k, name, plane, off, u0, u1, v0, v1, depth, rib="2 mm", pitch=18.0, targets=None):
    """Ribbed window (outlet): vertical slots of R2 ends across u0..u1, v0..v1 (sketch coords), cut `depth`
    along the plane normal, rims broken at R3 is left to the slot ends' R2 (the slot is its own round)."""
    L = tinfox_params.evaluate(f"({u1}) - ({u0})", _ENV)
    n = max(1, round(L / pitch))
    p = L / n
    k += [c("sketch.create", plane=plane, offset=off, name=name),
          c("sketch.rectangle.rounded", p0=[u0, v0], p1=[f"({u0}) + {p:.3f} mm - {rib}", v1], radius=R2),
          c("sketch.finish"),
          c("solid.extrude", sketch=name, distance=depth, direction="symmetric", operation="cut", name=name + "Cut", **({"targets": targets} if targets else {}))]
    if n > 1:
        k.append(c("solid.pattern.rectangular", features=[name + "Cut"], dir1=[1, 0, 0] if plane in ("XZ", "XY") else [0, 1, 0],
                   count1=n, spacing1=f"{p:.3f} mm", name=name + "Ribs"))
    return n, p


# ---------------------------------------------------------------- tub (dark, upper part of the lower body)
def tub():
    # one 0.8 reveal at each split: under the lid (z 56) and over the belly (z -50.5)
    # a band of the lower section master (barrel flank), ends rounded R1 in plan
    k = lower_section("TubSection", "-e_shell_x", z_top="e_split - e_reveal/2", z_bot="e_belly + e_reveal", bottom_round=False)
    k.append(c("solid.extrude", sketch="TubSection", distance="2*e_shell_x", operation="new", body_name="Tub", name="Primary"))
    k.append(c("solid.fillet", edges=[num(f"{sx}*e_shell_x", f"{sy}*{bar_y('0 mm')}", "0 mm") for sx in (1, -1) for sy in (1, -1)], radius=R1, name="EndRounds"))
    k.append(c("solid.shell", faces=[num("0 mm", "0 mm", "e_split - e_reveal/2"), num("0 mm", "0 mm", "e_belly + e_reveal")], thickness="e_skin", name="Hollow"))
    # rear: top steps down under the rear deck; front: end wall drops under the logic board
    k.append(box("DeckStep", "-e_shell_x - 5 mm", "e_pack_x1", "-e_hw - 5 mm", "e_hw + 5 mm", "e_deck_z0", "e_split + 5 mm", op="cut"))
    k.append(box("LogicPass", "e_shell_x - e_skin - 1 mm", "e_shell_x + 5 mm", "-e_hw + e_R1", "e_hw - e_R1", "e_tub_fz", "e_split + 5 mm", op="cut"))
    # end walls stand on the floor sheet, which runs through to the end frames (the flanks continue down to the belly line)
    for sx in (1, -1):
        k.append(box(f"FloorPass{sx}", f"min({sx}*(e_shell_x - e_R1), {sx}*(e_shell_x + 1 mm))", f"max({sx}*(e_shell_x - e_R1), {sx}*(e_shell_x + 1 mm))",
                     "-(e_floor_hw + 0.5 mm)", "e_floor_hw + 0.5 mm", "e_belly - 1 mm", "e_belly_in", op="cut"))
    # floor lip bands (M3 down into the floor sheet), outboard of the breakouts
    for sx in (1, -1):
        for sy in (1, -1):
            y0, y1 = (f"{sy}*(e_hw - e_skin - e_lip_w)", f"{sy}*(e_hw - e_skin + 0.5 mm)")
            x0, x1 = (f"{sx}*60 mm", f"{sx}*(e_shell_x - e_R1)")
            k.append(box(f"Lip{sx}{sy}", f"min({x0}, {x1})", f"max({x0}, {x1})", f"min({y0}, {y1})", f"max({y0}, {y1})",
                         "e_belly_in", "e_belly_in + 3 mm", op="join", targets=["Tub"]))
            for xx in ("70 mm", "106 mm"):
                k.append(cyl(f"LipHole{sx}{sy}{xx[:3]}", [f"{sx}*{xx}", f"{sy}*(e_hw - e_skin - e_lip_w/2)", "e_belly_in - 1 mm"], "Z", "3.4 mm", "5 mm"))
    # flank windows (outlets) from the air-path study, kept on the flat flank (inside the R1 plan corners)
    flat_x1 = tinfox_params.evaluate("e_shell_x - e_R1 - 2 mm", _ENV)
    rims = []
    for nm, w in FANS["outlets"].items():
        if not isinstance(w, dict) or w.get("side") not in ("+y", "-y"):
            continue
        x0, x1 = w["x"][0], min(w["x"][1], flat_x1)
        s = 1 if w["side"] == "+y" else -1
        tag = "".join(ch for ch in nm.title() if ch.isalnum())
        n, pp = window(k, tag, "XZ", f"{s}*(e_hw + 1 mm)", f"{x0} mm", f"{x1} mm", f"-{w['z'][0]} mm", f"-{w['z'][1]} mm", "2*e_skin + 4 mm")
        yr = tinfox_params.evaluate(bar_y(f"{w['z'][1]} mm"), _ENV)
        rims += [[round(x0 + i*pp + (pp - 2)/2, 3), round(s*yr, 3), w["z"][1]] for i in range(n)]
    k.append(c("solid.fillet", edges=rims, radius=R3, tangent_chain=True, name="WindowEdgeBreaks"))   # one pick per slot rim (R2 slot ends, R3 break)
    # internal fan pockets (fan list): two ribs with the fan bore and a ledge; the fan drops in from above
    for f in FANS["envelopes"]:
        if "pocket" not in f.get("grille", ""):
            continue
        sx, sy, sz = f["size"]; cx, cy, cz = f["centre"]
        assert f["axis"] in ("+x", "-x")
        tag = "".join(ch for ch in f["name"].title() if ch.isalnum())
        yi = "-e_hw" if cy < 0 else "e_hw"           # into the barrel wall (inner face 67..69 over the pocket height)
        ye = f"{cy - sy/2 - 2:.2f} mm" if cy > 0 else f"{cy + sy/2 + 2:.2f} mm"
        ya, yb = (yi, ye) if cy < 0 else (ye, yi)
        for side, xa in (("R", cx - sx/2 - 0.3 - 2.0), ("F", cx + sx/2 + 0.3)):
            k.append(box(f"{tag}Rib{side}", f"{xa:.2f} mm", f"{xa + 2.0:.2f} mm", ya, yb, f"{cz - sz/2 - 2.4:.2f} mm", f"{cz + sz/2 - 4:.2f} mm", op="join", targets=["Tub"]))
        k.append(box(f"{tag}Ledge", f"{cx - sx/2 - 0.3:.2f} mm", f"{cx + sx/2 + 0.3:.2f} mm", ya, yb, f"{cz - sz/2 - 2.4:.2f} mm", f"{cz - sz/2 - 0.3:.2f} mm", op="join", targets=["Tub"]))
        k.append(cyl(f"{tag}Bore", [f"{cx - sx/2 - 4:.2f} mm", f"{cy} mm", f"{cz} mm"], "X", f"{sz - 4} mm", f"{sx + 8} mm"))
    k += finish("Tub", DARK, "PLA")
    k.append(c("body.print_face", body="Tub", face=num("0 mm", "e_hw - e_skin/2", "e_belly + e_reveal")))
    write("chassis_e_tub", dict(bodies=["Tub"], material="ASA (PLA stand-in for mass)", process="FDM, printed foot down",
          setups="print foot down (z -50.5 face on the bed); windows through-cut along Y; fan pocket ribs vertical, open to +Z; no undercuts"), k)


# ---------------------------------------------------------------- lid (light; cut from the upper master)
def lid():
    k = upper_master("Lid")
    k.append(box("BrowSide", "e_fo - e_reveal", "e_nose_x1 + 100 mm", "-150 mm", "150 mm", "0 mm", "100 mm", op="cut"))
    k.append(box("SplitStep", "e_pack_x1 - 5 mm", "e_shell_x", "-150 mm", "150 mm", "e_skirt_z - 1 mm", "e_split + e_reveal/2", op="cut"))
    k += perimeter_round([("0 mm", "e_hw", crown_z("e_hw")), ("e_lobe_x1", flank_y("40 mm"), "40 mm"), ("e_lobe_x1", f"-{flank_y('40 mm')}", "40 mm")])
    k += upper_cavity("Lid", "LidCavity", "e_pack_x1 + e_reveal + e_skin", "e_fo - e_reveal - e_skin")
    # the drums turn inside the lobes: clear everything within the lobe skin about each roll axis (the lobe front walls)
    for s_, n in ((1, "L"), (-1, "R")):
        k.append(cyl(f"DrumClear{n}", ["e_shell_x - 1 mm", f"{s_}*roll_y", "0 mm"], "X", "2*(e_lobe_r - e_skin)", "e_fo - e_shell_x + 2 mm"))
    k.append(box("FrameClear", "e_shell_x - 1 mm", "e_fo + 1 mm", "-roll_y", "roll_y", "e_skirt_z - 1 mm", "e_zup", op="cut"))   # end frame and post pass under the lid front
    for s in (1, -1):
        yc = f"{s}*e_trk_y"
        k.append(box(f"Trough{s}", "e_trk_x0 - 2.2 mm - e_skin", "e_trk_x1 + 2.2 mm + e_skin", f"{yc} - e_dado_w/2 - e_skin", f"{yc} + e_dado_w/2 + e_skin",
                     "e_roof - e_dado_d - 3 mm", "e_roof - 1 mm", op="join", targets=["Lid"]))
        k += rrect(f"Dado{s}", "XY", "e_roof - e_dado_d", ["e_trk_x0 - 2.2 mm", f"{yc} - e_dado_w/2"], ["e_trk_x1 + 2.2 mm", f"{yc} + e_dado_w/2"], "3.2 mm")
        k.append(c("solid.extrude", sketch=f"Dado{s}", distance="e_dado_d + 1 mm", operation="cut", name=f"DadoCut{s}"))
        for i, x in enumerate(("e_trk_x0 + 15 mm", "e_trk_x0 + 58 mm", "e_trk_x1 - 58 mm", "e_trk_x1 - 15 mm")):
            k.append(cyl(f"TrackHole{s}{i}", [x, yc, "e_roof - e_dado_d - 5 mm"], "Z", "3.4 mm", "6 mm"))
    for i, x in enumerate(("-10 mm", "40 mm", "95 mm", "140 mm")):
        k.append(cyl(f"Boss{i}", [x, "0 mm", "e_spine_z0 + e_spine_t"], "Z", "9 mm", "e_roof_c - e_spine_z0 - e_spine_t - 1 mm", op="join", targets=["Lid"]))
        k.append(cyl(f"BossHole{i}", [x, "0 mm", "e_spine_z0"], "Z", "3.4 mm", "e_roof_c - e_spine_z0 + 1 mm"))
        k.append(cyl(f"BossSpot{i}", [x, "0 mm", "e_roof_c - 0.2 mm"], "Z", "10 mm", "2 mm"))        # planar spot face at the crown apex
        k.append(cyl(f"BossCbore{i}", [x, "0 mm", "e_roof_c - 3.6 mm"], "Z", "6.5 mm", "5 mm"))
    k.append(box("PostNotch", "e_fo - e_reveal - e_skin - 1 mm", "e_fo", "-e_post_hy - 0.5 mm", "e_post_hy + 0.5 mm",
                 "e_zup - 1 mm", "e_spine_z0 + e_spine_t + 0.5 mm", op="cut"))
    # lid outlets for the logic top face: one R2-cornered window in each shoulder flank over the front drums, cut
    # square to the flank (stated setup: flank face up, tool along its normal); air leaves up and outward over the drums
    a = _ENV["e_flank_a"]                       # radians
    zc_ = "52 mm"
    for s_, n in ((1, "L"), (-1, "R")):
        org = ["(e_flare_x1 + e_lobe_x1)/2", f"{s_}*({flank_y(zc_)} + 1 mm*sin(e_flank_a))", f"{zc_} + 1 mm*cos(e_flank_a)"]
        plane = {"origin": org, "x_dir": [s_, 0, 0], "y_dir": [0, round(-s_*math.cos(a), 6), round(math.sin(a), 6)]}
        k += [c("sketch.create", plane=plane, name=f"FlankWindow{n}"),
              c("sketch.rectangle.rounded", p0=["-15 mm", "-6 mm"], p1=["15 mm", "6 mm"], radius=R2),
              c("sketch.finish"),
              c("solid.extrude", sketch=f"FlankWindow{n}", distance="e_skin + 3 mm", operation="cut", targets=["Lid"], name=f"FlankWindowCut{n}")]
    rim = num("(e_flare_x1 + e_lobe_x1)/2", flank_y("52 mm + 6 mm*sin(e_flank_a)"), "52 mm + 6 mm*sin(e_flank_a)")
    # no R3 break on these rims: a round on the flank-window rim builds but does not certify on insert (SMLib net
    # check) and a chamfer does not close; the window corners keep their R2
    k += finish("Lid", IVORY, "PLA")
    write("chassis_e_lid", dict(bodies=["Lid"], material="ASA (PLA stand-in for mass)", process="FDM, printed roof down (shoulder rounds on supports, about 5 mm per side)",
          setups="print roof down; dados and counterbores from +Z (roof), holes vertical; front windows along X; hollow opens downward"), k)


def track():
    k = rrect("TrackPlan", "XY", "e_roof - e_trk_h", ["e_trk_x0 + 0.2 mm", "-e_trk_w/2"], ["e_trk_x1 - 0.2 mm", "e_trk_w/2"], "0.5 mm")
    k.append(c("solid.extrude", sketch="TrackPlan", distance="e_trk_h", operation="new", body_name="TTrack", name="Bar"))
    k += rrect("SlotPlan", "XY", "e_roof - 6.35 mm", ["e_trk_x0 - 1 mm", "-6.4 mm"], ["e_trk_x1 + 1 mm", "6.4 mm"], "0.5 mm")
    k.append(c("solid.extrude", sketch="SlotPlan", distance="4 mm", operation="cut", name="TSlotBelow"))
    k += rrect("MouthPlan", "XY", "e_roof - 2.4 mm", ["e_trk_x0 - 1 mm", "-3.6 mm"], ["e_trk_x1 + 1 mm", "3.6 mm"], "0.5 mm")
    k.append(c("solid.extrude", sketch="MouthPlan", distance="3 mm", operation="cut", name="Mouth"))
    k += finish("TTrack", TRACK)
    write("chassis_e_track", dict(bodies=["TTrack"], material="Purchased: 3/4 x 3/8 aluminium T-track, 1/4-20 slot", process="Cut to length",
          setups="reference envelope; placed at y +-e_trk_y"), k)


# ---------------------------------------------------------------- dock tray
def dock():
    # rear shoulders: the front masters mirrored about the body centre, under the packs. Section: the same
    # drum-concentric lobes and flank, rising through a 2 R1 shoulder to a flat top at the pack seat instead of the
    # crown. Over the tub end (x -119..-56) the shoulder stops a little under the tray, as the front shoulder stops
    # at the split over its flare; from the tub end back the lobes wrap the drums. The tray runs full width to the
    # pack rear faces because it carries the packs to there (where the front has the nose, the rear has the packs).
    # In plan the rear shoulder is straight (the 60 deg flare of the front would cross the flat top's shoulder at a
    # grazing angle, where no R1 can roll); each end face takes the R1 perimeter round as one chain.
    # plan: the section runs the full tray length (pack front to pack rear); the plan only ends it
    k = rrect("DockPlan", "XY", "e_skirt_z", ["e_pack_x0", "-e_plan_hw"], ["e_pack_x1", "e_plan_hw"], R1)
    k += [
          c("solid.extrude", sketch="DockPlan", distance="e_pack_z0 + 1 mm - e_skirt_z", operation="new", body_name="Dock", name="PlanMaster")]
    k += upper_section("DockSection", "e_pack_x0 - 10 mm", flat="e_pack_z0")
    k.append(c("solid.extrude", sketch="DockSection", distance="e_pack_x1 + 10 mm - (e_pack_x0 - 10 mm)", operation="intersect", targets=["Dock"], name="SectionMaster"))
    # over the tub end the flare stops a little under the tray, as the lid's flare stops at the split
    k.append(box("FlareCut", "-e_shell_x", "e_pack_x1 + 1 mm", "-150 mm", "150 mm", "e_skirt_z - 1 mm", "e_deck_z0 - 4 mm", op="cut"))
    k += [] if NOROUND else [c("solid.fillet", edges=[num("e_pack_x0", flank_y("40 mm"), "40 mm")], radius=R1, name="PerimeterRound"),
                             # the front end is only the 12 mm tray edge under the pack fronts: R2 (R1 cannot roll on it)
                             c("solid.fillet", edges=[num("e_pack_x1", flank_y("50 mm"), "50 mm")], radius=R2, name="FrontEdgeRound")]
    # hollow under the tray: the section offset by the skin, below the tray underside (tray = e_dock_t)
    k += upper_section("DockCavity", "e_pack_x0 - 10 mm", "e_skin", "e_skirt_z - 5 mm", flat="e_deck_z1")
    k.append(c("solid.extrude", sketch="DockCavity", distance="e_pack_x1 + 10 mm - (e_pack_x0 - 10 mm)", operation="new", body_name="Cav", name="CavitySection"))
    k.append(box("CavitySpan", "e_pack_x0 + e_skin", "e_pack_x1 + 1 mm", "-(e_plan_hw - e_skin)", "e_plan_hw - e_skin", "e_skirt_z - 6 mm", "e_deck_z1", op="intersect", targets=["Cav"]))
    k.append(c("solid.combine", target="Dock", tools=["Cav"], operation="cut", name="Hollow"))
    # over the deck, tub and end frame only the tray stays; behind the frame face nothing hangs below the tray
    k.append(box("OverBody", "e_pack_x0 - 1 mm", "e_pack_x1 + 1 mm", "-(e_hw + 2.5 mm)", "e_hw + 2.5 mm", "e_skirt_z - 1 mm", "e_deck_z1", op="cut"))
    k.append(box("BehindFrame", "e_pack_x0 - 1 mm", "-e_lobe_x1", "-150 mm", "150 mm", "e_skirt_z - 1 mm", "e_deck_z1", op="cut"))
    for s_, n in ((1, "L"), (-1, "R")):
        k.append(cyl(f"DrumClear{n}", ["-(e_fo + 1 mm)", f"{s_}*roll_y", "0 mm"], "X", "2*(e_lobe_r - e_skin)", "e_fo - e_shell_x + 2 mm"))
    for i, (x, y) in enumerate((("-150 mm", "-50 mm"), ("-150 mm", "50 mm"), ("-75 mm", "-50 mm"), ("-75 mm", "50 mm"))):
        k.append(cyl(f"DockHole{i}", [x, y, "e_deck_z1 - 1 mm"], "Z", "3.4 mm", "e_dock_t + 2 mm"))
        k.append(cyl(f"DockCbore{i}", [x, y, "e_pack_z0 - 3.4 mm"], "Z", "6.5 mm", "4 mm"))
    k += finish("Dock", DARK, "PLA")
    write("chassis_e_dock", dict(bodies=["Dock"], material="PETG-CF (PLA stand-in)", process="FDM, printed flat",
          setups="print top face down (the R1 round is a bed-edge overhang, skirts point up); counterbores from +Z; pack rail interface as chassis D receiver (not detailed here)"), k)


# ---------------------------------------------------------------- brow with collar (light; cut from the upper master)
import os
NOROUND = bool(os.environ.get("E_NOROUND"))
COLLAR_BLEND = []   # nose-to-collar junction picks (read from model.edges at the default parameters)


def brow():
    a = "e_l2_pitch"
    k = upper_master("Brow")
    k.append(box("LidSide", "e_pack_x1 - 10 mm", "e_fo", "-150 mm", "150 mm", "e_skirt_z - 1 mm", "100 mm", op="cut"))
    # the perimeter round runs along the nose sides and around the nose end before the collar joins (the nose end
    # lies inside the collar ring, so the union takes it); it ends square on the root face
    xm = "(e_fo + e_l2_x)/2"
    hwm = f"(e_nose_hw0 - (e_nose_hw0 - e_nose_hw1)*(({xm}) - e_lobe_x1)/(e_nose_x1 - e_lobe_x1))"
    k += perimeter_round([(xm, hwm, crown_z(hwm))])
    k += collar("Brow")
    # nose-to-collar blend: junction edges, midpoints read from model.edges at the default parameters
    k += COLLAR_BLEND
    # hollow from below: the masters offset by the skin, between the root wall (screw land) and the collar seat
    k += upper_cavity("Brow", "BrowCavity", "e_fo + 8 mm", "e_l2_x - 16 mm")
    # root screws: four M4 along X into the front-frame post (hex key from below through the open underside)
    for i, (y, z) in enumerate((("-10 mm", "51 mm"), ("10 mm", "51 mm"), ("-10 mm", "57 mm"), ("10 mm", "57 mm"))):
        k.append(cyl(f"RootHole{i}", ["e_fo - 1 mm", y, z], "X", "4.5 mm", "10 mm"))
    # L2 seat: cable bore and 4 x M3 on PCD 51 (L2 manual), through the back disc
    k.append(c("solid.cylinder", name="CableBore", base=["e_l2_x - 20*cos(e_l2_pitch)", "0 mm", "e_l2_z + 20*sin(e_l2_pitch)"],
               axis={"x": math.cos(math.radians(15)), "y": 0, "z": -math.sin(math.radians(15))}, diameter="12.7 mm", height="21 mm", operation="cut"))
    for i in range(4):
        th = math.radians(22.5 + 90 * i)
        cy, cz = 25.5 * math.sin(th), 25.5 * math.cos(th)
        k.append(c("solid.cylinder", name=f"SeatHole{i}",
                   base=[f"e_l2_x - 10*cos(e_l2_pitch) + ({cz:.4f})*sin(e_l2_pitch)", f"{cy:.4f} mm", f"e_l2_z + 10*sin(e_l2_pitch) + ({cz:.4f})*cos(e_l2_pitch)"],
                   axis={"x": math.cos(math.radians(15)), "y": 0, "z": -math.sin(math.radians(15))}, diameter="3.4 mm", height="11 mm", operation="cut"))
    k += finish("Brow", IVORY, "PLA")
    write("chassis_e_brow", dict(bodies=["Brow"], material="ASA (PLA stand-in)", process="FDM, printed on its root face",
          setups="print standing on the root face (x = e_fo); hollow opens downward (+Z tool from below); root holes along X; seat holes along the L2 axis"), k)


# ---------------------------------------------------------------- belly (dark, removable belly panel carrying the fans)
def belly():
    x0, x1 = "-(e_fi - e_reveal)", "e_nose_x0 - e_reveal/2"
    k = lower_section("BellySection", x0)
    k.append(c("solid.extrude", sketch="BellySection", distance=f"({x1}) - ({x0})", operation="new", body_name="Belly", name="Primary"))
    k.append(c("solid.fillet", edges=[[x0, "0 mm", "e_bot_z"]], radius=R1, name="RearRound"))
    # hollow: inner section prism within the inset plan (offset pocket; walls follow the chamfer and R1)
    k += lower_section("BellyInner", f"{x0} + e_skin", "e_skin", "2 mm")
    k.append(c("solid.extrude", sketch="BellyInner", distance=f"({x1}) - ({x0}) - 2*e_skin", operation="new", body_name="Cavity", name="CavityBlank"))
    k += rrect("CavityPlan", "XY", "e_bot_z", [f"{x0} + e_skin", "-e_hw"], [f"{x1} - e_skin", "e_hw"], "e_R1 - e_skin")
    k.append(c("solid.extrude", sketch="CavityPlan", distance="e_belly - e_bot_z + 3 mm", operation="intersect", targets=["Cavity"], name="CavityPlanTrim"))
    k.append(c("solid.combine", target="Belly", tools=["Cavity"], operation="cut", name="Hollow"))
    zb = "e_bot_z"
    def post(tag, x, y, top):
        k.append(cyl(f"Post{tag}", [x, y, f"{zb} + 1 mm"], "Z", "8 mm", f"{top} - {zb} - 1 mm", op="join", targets=["Belly"]))
        k.append(cyl(f"PostHole{tag}", [x, y, f"{zb} - 1 mm"], "Z", "3.4 mm", f"{top} - {zb} + 2 mm"))
        k.append(cyl(f"PostCbore{tag}", [x, y, f"{zb} - 1 mm"], "Z", "6.5 mm", "4.4 mm"))
    # fans hosted by the belly (fan list): posts at the fan's hole pitch up to its face, grille under its disc
    for f in FANS["envelopes"]:
        sx, sy, sz = f["size"]; cx, cy, cz = f["centre"]
        if tinfox_params.evaluate(f"{cz} mm", _ENV) >= _ENV["e_belly"]:
            continue
        tag = "".join(ch for ch in f["name"].title() if ch.isalnum())
        h = HOLE_PITCH[int(sx)] / 2
        for i, (ux, uy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
            post(f"{tag}{i}", f"{cx + ux*h} mm", f"{cy + uy*h} mm", f"{cz - sz/2} mm")
        gx, gy = sx/2 - 15, sy/2 - 8           # grille field inside the posts; slots along X, ribs 2.4
        n = int((2*gy + 2.4) // 12.4)
        k += [c("sketch.create", plane="XY", offset=f"{zb} - 1 mm", name=f"{tag}Grille"),
              c("sketch.rectangle.rounded", p0=[f"{cx - gx} mm", f"{cy - gy} mm"], p1=[f"{cx + gx} mm", f"{cy - gy + 10} mm"], radius=R2),
              c("sketch.finish"),
              c("solid.extrude", sketch=f"{tag}Grille", distance="e_skin + 2 mm", operation="cut", name=f"{tag}GrilleCut"),
              c("solid.pattern.rectangular", features=[f"{tag}GrilleCut"], dir1=[0, 1, 0], count1=n, spacing1=f"{(2*gy - 10)/(n - 1):.3f} mm", name=f"{tag}GrilleRibs")]
    # end screws into the floor sheet (shared M3 x 35 with the fan screws)
    for i, (x, y) in enumerate((("-150 mm", "-40 mm"), ("-150 mm", "40 mm"), ("e_nose_x0 - 12 mm", "-40 mm"), ("e_nose_x0 - 12 mm", "40 mm"))):
        post(f"End{i}", x, y, "e_belly")
    k += finish("Belly", DARK, "PLA")
    k.append(c("body.print_face", body="Belly", face=num("0 mm", "e_hw - e_skin/2", "e_belly")))
    write("chassis_e_belly", dict(bodies=["Belly"], material="ASA (PLA stand-in)", process="FDM, printed open face down",
          setups="print open (z -50.5) face down; grille slots and post bores vertical from -Z; no undercuts"), k)


# ---------------------------------------------------------------- camera nose (dark; continues the lower section)
def nose():
    xr, xf = "e_nose_x0 + e_reveal/2", "e_cam_x0 + e_cam_l + e_skin"
    k = lower_section("NoseRear", xr)
    k += [c("sketch.create", plane="YZ", offset=xf, name="NoseFront"),
          c("sketch.line", closed=True, points=[["-e_nose_hw", "e_belly"], ["-e_nose_hw", "e_bot_z"], ["e_nose_hw", "e_bot_z"], ["e_nose_hw", "e_belly"]]),
          c("sketch.fillet", points=[{"a": "l1", "b": "l2"}], radius=R1),
          c("sketch.fillet", points=[{"a": "l2", "b": "l3"}], radius=R1),
          c("sketch.finish"),
          c("solid.loft", sections=[{"sketch": "NoseRear"}, {"sketch": "NoseFront"}], operation="new", body_name="Nose", name="NoseLoft")]
    # the camera face edge stays crisp: a fillet on the lofted flank does not certify when the part is inserted
    # (SMLib net check), so the face reads as the camera bezel (a deliberate G0 step)
    # camera pocket open to the top (camera drops in before the nose is bolted on); window in the face
    k.append(box("CameraPocket", "e_cam_x0", "e_cam_x0 + e_cam_l", "-e_cam_hy - 0.5 mm", "e_cam_hy + 0.5 mm", "e_cam_z0", "e_belly + 1 mm", op="cut"))
    k += rrect("Window", "YZ", "e_cam_x0 + e_cam_l - 1 mm", ["-(e_cam_hy - 4 mm)", "e_cam_z0 + 5 mm"], ["e_cam_hy - 4 mm", "e_cam_z1 - 4 mm"], R2)
    k.append(c("solid.extrude", sketch="Window", distance="e_skin + 20 mm", operation="cut", name="CameraWindow"))
    # lightening pocket behind the camera, from the top (flat floor at the camera bottom)
    # hollow from the top: the taper of the loft (ruled between the two sections) inset by the skin at the floor level
    fz = "e_bot_z + e_skin"
    wr = "e_bot_hw - e_R1 + sqrt(e_R1^2 - (e_R1 - e_skin)^2) - e_skin"      # rear section half width at the floor level, inset
    wf = "e_nose_hw - e_R1 + sqrt(e_R1^2 - (e_R1 - e_skin)^2) - e_skin"     # front section, same
    xa, xb = f"{xr} + e_skin", "e_cam_x0 - e_skin"
    L = f"(e_cam_x0 + e_cam_l + e_skin - ({xr}))"
    wb = f"({wr}) + (({wf}) - ({wr}))*(({xb}) - ({xr}))/{L}"
    k += [c("sketch.create", plane="XY", offset=fz, name="RearPocket"),
          c("sketch.line", closed=True, points=[[xa, f"-({wr})"], [xb, f"-({wb})"], [xb, wb], [xa, wr]]),
          c("sketch.finish"),
          c("solid.extrude", sketch="RearPocket", distance=f"e_belly - ({fz}) + 1 mm", operation="cut", name="RearPocketCut")]
    for sx in ("e_nose_x0 + 24 mm", "e_fo - 12 mm"):
        for sy in ("-30 mm", "30 mm"):
            k.append(cyl(f"NoseBoss{sx[:6]}{sy}", [sx, sy, "e_bot_z + 1 mm"], "Z", "8 mm", "e_belly - e_bot_z - 1 mm", op="join", targets=["Nose"]))
            k.append(cyl(f"NoseBossHole{sx[:6]}{sy}", [sx, sy, "e_bot_z - 1 mm"], "Z", "3.4 mm", "e_belly - e_bot_z + 3 mm"))
            k.append(cyl(f"NoseCbore{sx[:6]}{sy}", [sx, sy, "e_bot_z - 1 mm"], "Z", "6.5 mm", "4.4 mm"))
    k += finish("Nose", DARK, "PLA")
    write("chassis_e_nose", dict(bodies=["Nose"], material="ASA (PLA stand-in)", process="FDM, printed top face down",
          setups="print top (z -50.5) face down; camera and rear pockets open to that face; window along X; screw bores vertical from -Z"), k)


def fans():
    """Fan envelopes from the fan list (one place: FANS_FILE)."""
    k = []
    for f in FANS["envelopes"]:
        sx, sy, sz = f["size"]; cx, cy, cz = f["centre"]
        if f["axis"] in ("+x", "-x"):
            ex, ey, ez = sx, sy, sz
        else:
            ex, ey, ez = sx, sy, sz
        tag = "".join(ch for ch in f["name"].title() if ch.isalnum())
        k.append(box(tag + "X", f"{cx - ex/2} mm", f"{cx + ex/2} mm", f"{cy - ey/2} mm", f"{cy + ey/2} mm", f"{cz - ez/2} mm", f"{cz + ez/2} mm", body=tag))
        k.append(c("appearance.assign", bodies=[tag], color="#1b1c1e"))
    write("chassis_e_fans", dict(bodies=[], material="Envelope", process="Purchased fans",
          setups=f"fan envelopes read from {FANS_FILE} (size, centre, axis, flow)"), k)


# ---------------------------------------------------------------- envelopes (one place each, from the parameter block)
def boards(merged):
    k = []
    def b(n, *a, col="#2d5a3a"):
        k.append(box(n + "X", *a, body=n))
        k.append(c("appearance.assign", bodies=[n], color=col))
    b("Core", "-e_core_l/2", "e_core_l/2", "-e_core_w/2", "e_core_w/2", "e_core_z0", "e_core_top")
    k.append(cyl("CoreCapX", ["e_cap_x", "e_cap_y", "e_cap_z0"], "Z", "e_cap_d", "e_core_z0 - e_cap_z0", op="new"))   # the part below the core envelope
    k[-1]["params"]["body_name"] = "CoreCap"; k.append(c("appearance.assign", bodies=["CoreCap"], color="#2d5a3a"))
    b("CoreSink", "-20.5 mm", "40.5 mm", "-23.5 mm", "34.5 mm", "e_core_top + 1 mm", "e_core_top + 17.4 mm", col="#8c9196")   # 61 x 58 on the patch holes, board (55, 52.5)
    if not merged:
        # board and parts only: the heatsink and fan are parts (parts/pdn2_heatsink.json, pdn2_fan_adapter.json, frames/E.json)
        b("PDN2", "e_pdn2_x0", "e_pdn2_x0 + e_pdn2_l", "e_pdn2_y0 + 19 mm", "e_pdn2_y0 + e_pdn2_d", "e_pdn2_z0", "e_pdn2_z0 + e_pdn2_h")
    b("Logic", "e_logic_x0", "e_logic_x0 + e_logic_l", "-e_logic_hw", "e_logic_hw", "e_logic_z0", "e_spine_z0 - 0.525 mm")
    b("LogicSink", "54.5 mm", "93 mm", "-43.5 mm", "-2 mm", "e_logic_z0 - 15.5 mm", "e_logic_z0", col="#8c9196")
    b("OrangePi", "-50 mm", "15 mm", "22 mm", "54 mm", "2.275 mm", "26.975 mm")
    b("BreakoutRear", "-115 mm", "-90 mm", "-40 mm", "53 mm", "e_core_z0", "30.175 mm")
    b("BreakoutFront", "90 mm", "115 mm", "-53 mm", "40 mm", "e_core_z0", "30.175 mm")
    write("chassis_e_boards" + ("_merged" if merged else ""), dict(bodies=[], material="Envelope", process="Reference",
          setups="board envelopes from the layout (small-body layout.json) via the E parameter block"
                 + ("; merged set: PDN2 folded into the core (set e_core_l 176)" if merged else "")), k)


def l2():
    a = "e_l2_pitch"
    def P(s, r):
        return [f"e_l2_x + ({s})*cos({a}) + ({r})*sin({a})", f"-(e_l2_z - ({s})*sin({a}) + ({r})*cos({a}))"]
    k = [c("sketch.create", plane="XZ", offset="0 mm", name="L2Section"),
         c("sketch.line", closed=True, points=[P("0 mm", "0 mm"), P("0 mm", "37.5 mm"), P("24 mm", "37.5 mm"), P("24 mm", "37.5 mm - 0.5 mm"),
                                               P("e_l2_h - 20 mm", "37.5 mm - 0.5 mm"), P("e_l2_h", "20 mm"), P("e_l2_h", "0 mm")]),
         c("sketch.finish"),
         c("solid.revolve", sketch="L2Section", axis={"origin": ["e_l2_x", "0 mm", "e_l2_z"], "dir": [math.cos(math.radians(15)), 0, -math.sin(math.radians(15))]},
           angle="360 deg", operation="new", body_name="L2", name="L2Envelope"),
         c("appearance.assign", bodies=["L2"], color="#202326")]
    write("chassis_e_l2", dict(bodies=["L2"], material="Envelope", process="Purchased L2 (lidars.json)", setups="reference"), k)


def camera():
    k = [box("CamX", "e_cam_x0 + 0.2 mm", "e_cam_x0 + e_cam_l - 0.2 mm", "-e_cam_hy + 0.2 mm", "e_cam_hy - 0.2 mm", "e_cam_z0 + 0.2 mm", "e_cam_z1", body="StereoCamera"),
         c("appearance.assign", bodies=["StereoCamera"], color="#16181a")]
    write("chassis_e_camera", dict(bodies=["StereoCamera"], material="Envelope", process="Purchased", setups="stereo camera reserve 85 x 24 x 18"), k)


WAITS = {
    "e_head_dx": "head position from the plans study (current: dome front 126.5 ahead of the front hip axis)",
    "e_core_l": "PDN2/core merge decision (then drop the PDN2 envelope: chassis_e_boards_merged)",
    "e_pdn2_l": "PDN2/core merge decision (drop the envelope if merged)",
    "e_cap_x": "core layout (C_PROT_DAMP position)", "e_cap_y": "core layout",
    "e_logic_x0": "logic board layout", "e_logic_l": "logic board layout", "e_logic_hw": "logic board layout",
    "e_fan_d": "owner's yes on the 120 belly fan (fallback 2 x 60 would drop the belly line by 33 less)",
    "e_plenum": "owner's yes on the belly fan", "e_bot_z": "owner's yes on the belly fan",
    "e_cam_x0": "stereo camera choice (reserve 85 x 24 x 18)", "e_cam_hy": "stereo camera choice", "e_cam_z0": "stereo camera choice",
    "e_l2_pitch": "L2 mount pitch (study value 15 deg)",
}


def notes_table():
    rows = ["| Parameter | Expression | Value | Requirement / basis | Waits on |", "|---|---|---|---|---|"]
    for n, e, b in PARAMS:
        v = _ENV[n]
        val = f"{v:.2f}" if not n.endswith("_n") else f"{v:.0f}"
        rows.append(f"| `{n}` | `{e}` | {val} | {b} | {WAITS.get(n, '')} |")
    rows.append("")
    rows.append(f"Fan set and outlets: `{FANS_FILE}` (envelopes: " + ", ".join(f["name"] for f in FANS["envelopes"]) + "); waits on the owner's yes to the belly fan and on the air-path study.")
    path = ROOT / "scratch/chassis_e/NOTES.md"
    t = path.read_text()
    head = t.split("## Parameter table")[0]
    path.write_text(head + "## Parameter table\n\nGenerated by `gen.py` from PARAMS (values in mm unless noted; angles in deg).\n\n" + "\n".join(rows) + "\n")


if __name__ == "__main__":
    (PARTS / "chassis_e_tools").mkdir(exist_ok=True)
    (ROOT / BASE).write_text(json.dumps(params_recipe(), indent=1))
    end_frame(True); end_frame(False); floor(); deck(); spine(); track()
    # the printed pieces are split from the one skin (forms/masters.py); the round-2 builders above (tub, lid, dock,
    # brow, belly, nose) are kept for reference and no longer called
    import split; split.write_parts()
    boards(False); boards(True); fans(); l2()
    import fit; fit.write_all()     # packs, sleds, controls, camera and its mount, cables
    notes_table()
    print("written")
