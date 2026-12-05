#!/usr/bin/env python3
"""Generate parts/board_stack.json (frame B, phase 2): board envelopes, heatsink keep-out and
deck standoffs in the body frame, placed for the re-sculpted cover (inner wall |Y| <= 93,
X -141..101, roof Z <= 100 within 12 mm of the walls, crown about Z 107).
Prints the deck tap list for parts/deck.json."""
import json, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
C = []
def cmd(c, **p): C.append({"command": c, "params": p})
def par(n, e): cmd("parameters.add", name=n, expression=e)

par("bs_deck_top", "deck_z + sheet_t")
par("bs_pcb", "1.6 mm")
par("bs_so_d", "5.5 mm")          # hex standoff across flats, modelled round
par("bs_stud_d", "2.5 mm")        # male stud, drawn at the tap drill so the tapped deck reads clean
par("bs_stud_l", "6 mm")
par("bs_in", "4 mm")
# core (board 1): 130 E-W x 116 N-S, E-W along body Y, E edge (J_LINK) at -Y, W edge (battery, brake) at +Y
par("bs_c_x0", "-17 mm"); par("bs_c_lx", "116 mm")
par("bs_c_y0", "-65 mm"); par("bs_c_ly", "130 mm")
par("bs_c_air", "5 mm")           # air under the heatsink fins (pdn/placement_notes.md)
par("bs_hs_h", "25 mm")           # 61 x 58 half-brick heatsink, 25 deep under the board
par("bs_c_s", "bs_c_air + bs_hs_h")           # M3 x 30 standoffs
par("bs_c_zb", "bs_deck_top + bs_c_s")
par("bs_c_h", "21.5 mm")
par("bs_c_edge_h", "3 mm")      # parts at the core front (+X) edge, rising 1:1 to bs_c_h (cover front flank)
par("bs_hs_lx", "61 mm"); par("bs_hs_ly", "58 mm")
par("bs_hs_x0", "bs_c_x0 + bs_c_lx/2 - bs_hs_lx/2"); par("bs_hs_y0", "-bs_hs_ly/2")
# logic: 110 E-W x 112 N-S, layout not turned: W edge (USB-C) at -X, N edge (XT60) at +Y
par("bs_l_x0", "-133 mm"); par("bs_l_lx", "110 mm")
par("bs_l_yn", "56 mm");   par("bs_l_ly", "112 mm")
par("bs_l_s", "20 mm")            # M3 x 20 standoffs: 20 mm clear under the edge plugs
par("bs_l_zb", "bs_deck_top + bs_l_s")
par("bs_l_h", "20 mm")
# computer power on the -Y face of the bay web (unchanged)
par("bs_web_y0", "-62.4 mm"); par("bs_boss", "3 mm")
par("bs_p_x0", "-62.5 mm"); par("bs_p_lx", "115 mm")
par("bs_p_z0", "-45 mm");   par("bs_p_lz", "90 mm")
par("bs_p_h", "25 mm")

def box(name, body, cx, cy, cz, lx, ly, lz):
    cmd("solid.box", name=name, body_name=body, operation="new", corner=[cx, cy, cz], length=lx, width=ly, height=lz)

box("CorePCB", "BoardCore", "bs_c_x0", "bs_c_y0", "bs_c_zb", "bs_c_lx", "bs_c_ly", "bs_pcb")
cmd("sketch.create", plane="XZ", offset="bs_c_y0", name="CorePartsSide")
cmd("sketch.line", closed=True, points=[["bs_c_x0", "-(bs_c_zb + bs_pcb)"], ["bs_c_x0 + bs_c_lx", "-(bs_c_zb + bs_pcb)"],
    ["bs_c_x0 + bs_c_lx", "-(bs_c_zb + bs_pcb + bs_c_edge_h)"], ["bs_c_x0 + bs_c_lx - (bs_c_h - bs_c_edge_h)", "-(bs_c_zb + bs_pcb + bs_c_h)"],
    ["bs_c_x0", "-(bs_c_zb + bs_pcb + bs_c_h)"]])
cmd("sketch.finish")
cmd("solid.extrude", name="CoreParts", body_name="BoardCoreParts", operation="new", distance="bs_c_ly")
box("CoreHeatsink", "BoardCoreHeatsink", "bs_hs_x0", "bs_hs_y0", "bs_c_zb - bs_hs_h", "bs_hs_lx", "bs_hs_ly", "bs_hs_h")
box("LogicPCB", "BoardLogic", "bs_l_x0", "bs_l_yn - bs_l_ly", "bs_l_zb", "bs_l_lx", "bs_l_ly", "bs_pcb")
box("LogicParts", "BoardLogicParts", "bs_l_x0", "bs_l_yn - bs_l_ly", "bs_l_zb + bs_pcb", "bs_l_lx", "bs_l_ly", "bs_l_h")
# OPTION B: computer power stacked over the logic (PCB Z 114 = logic keep-out top 94 + 20 grip room), 115 along Y
par("bs_p2_z", "bs_l_zb + bs_pcb + bs_l_h + 20 mm")
box("CompPowerPCB", "BoardCompPower", "-123 mm", "-57.5 mm", "bs_p2_z", "90 mm", "115 mm", "bs_pcb")
box("CompPowerParts", "BoardCompPowerParts", "-123 mm", "-57.5 mm", "bs_p2_z + bs_pcb", "90 mm", "115 mm", "bs_p_h")
# OPTION B: breakout upright in the -Y bay (bay floor Z -80), components toward -Y, long edges horizontal
par("bs_b_y", "-70.4 mm")      # PCB back face (8 mm M3 standoffs off the bracket web at -62.4)
par("bs_b_z0", "-50 mm")
box("BreakoutPCB", "BoardBreakout", "-81.5 mm", "bs_b_y - bs_pcb", "bs_b_z0", "163 mm", "bs_pcb", "69 mm")
box("BreakoutParts", "BoardBreakoutParts", "-81.5 mm", "bs_b_y - bs_pcb - 19 mm", "bs_b_z0", "163 mm", "19 mm", "69 mm")
# plug zones: 10 mm mated plug + 20 mm bend room (R18 at 5 x OD) past each long edge, 20 mm grip either side
box("BreakoutZoneTop", "KeepoutBreakoutTop", "-72 mm", "bs_b_y - bs_pcb - 20 mm - 10 mm", "bs_b_z0 + 69 mm", "144 mm", "2 * 20 mm + 10 mm", "30 mm")
box("BreakoutZoneBot", "KeepoutBreakoutBot", "-72 mm", "bs_b_y - bs_pcb - 20 mm - 10 mm", "bs_b_z0 - 30 mm", "144 mm", "2 * 20 mm + 10 mm", "30 mm")
# core holes (8 x H_MOUNT, positions ASSUMED; no core layout exists): 4 mm inset except the E-edge row,
# inset 10 so the studs pass between the bay web and the receiver
core_holes = [
    ("C1", "bs_c_x0 + bs_in", "bs_c_y0 + 10 mm"),
    ("C2", "bs_c_x0 + bs_c_lx/2", "bs_c_y0 + 10 mm"),
    ("C3", "bs_c_x0 + bs_c_lx - bs_in", "bs_c_y0 + 10 mm"),
    ("C4", "bs_c_x0 + bs_in", "bs_c_y0 + bs_c_ly - bs_in"),
    ("C5", "bs_c_x0 + bs_c_lx/2", "bs_c_y0 + bs_c_ly - bs_in"),
    ("C6", "bs_c_x0 + bs_c_lx - bs_in", "bs_c_y0 + bs_c_ly - bs_in"),
    ("C7", "bs_c_x0 + bs_in", "bs_c_y0 + bs_c_ly/2"),
    ("C8", "bs_c_x0 + bs_c_lx - bs_in", "bs_c_y0 + bs_c_ly/2"),
]
LH = [(4.2, 107.8), (105.8, 107.8), (27.5, 44.0), (69.0, 76.0), (102.0, 7.5), (21.0, 4.5), (19.5, 61.5)]
logic_holes = [(f"L{i+1}", f"bs_l_x0 + {x} mm", f"bs_l_yn - {y} mm") for i, (x, y) in enumerate(LH)]
so_bodies = []
for tag, x, y in core_holes + logic_holes:
    s = "bs_c_s" if tag[0] == "C" else "bs_l_s"
    b = f"Standoff_{tag}"
    so_bodies.append(b)
    cmd("solid.cylinder", name=f"SO_{tag}", body_name=b, operation="new", diameter="bs_so_d", height=s,
        base=[x, y, "bs_deck_top"], axis="Z")
    cmd("solid.cylinder", name=f"Stud_{tag}", operation="join", targets=[b], diameter="bs_stud_d", height="bs_stud_l",
        base=[x, y, "bs_deck_top - bs_stud_l"], axis="Z")

cmd("material.create", name="PCB FR4", density_g_cm3=1.85, color="#2f6b3a")
cmd("material.create", name="Board parts envelope", density_g_cm3=0.12, color="#cfe3d2")
pcbs = ["BoardCore", "BoardLogic", "BoardCompPower", "BoardBreakout"]
parts = ["BoardCoreParts", "BoardLogicParts", "BoardCompPowerParts", "BoardBreakoutParts", "KeepoutBreakoutTop", "KeepoutBreakoutBot"]
cmd("material.assign", bodies=pcbs, material="PCB FR4")
cmd("material.assign", bodies=parts, material="Board parts envelope")
cmd("material.assign", bodies=["BoardCoreHeatsink"], material="Aluminum")
nylon = ["Standoff_L2", "Standoff_L5"]   # CAN side of the logic isolation gap (layout x > 96)
brass = [b for b in so_bodies if b not in nylon]
cmd("material.assign", bodies=brass, material="Brass")
cmd("material.assign", bodies=nylon, material="Nylon")
cmd("appearance.assign", bodies=pcbs, color="#2f6b3a")
cmd("appearance.assign", bodies=parts, color="#cfe3d2", opacity=0.35)
cmd("appearance.assign", bodies=["BoardCoreHeatsink"], color="#9a9b98")
cmd("appearance.assign", bodies=brass, color="#b5a642")
cmd("appearance.assign", bodies=nylon, color="#f2f0e8")

meta = {
 "bodies": pcbs + parts + ["BoardCoreHeatsink"] + so_bodies,
 "mirror_y": False,
 "material": "envelopes: PCB FR4 1.6 mm (#2f6b3a), parts keep-outs (translucent), heatsink keep-out; purchased M3 male-female hex standoffs, 6 mm stud (core M3 x 30 brass; logic M3 x 20 brass, nylon at L2, L5)",
 "process": "reference envelopes and purchased hardware; nothing is made",
 "setups": "none (purchased / reference)",
 "notes": [
  "PRIVATE option-B copy generated by scratch/harness/gen_board_stack_hb.py (breakout in a 34 mm deeper -Y bay, computer power over the logic). Base: scratch/frame_b/gen_board_stack.py. Placed for the re-sculpted cover: inner wall |Y| <= 93, X -141..101; roof Z <= 100 within 12 mm of the walls, about 107 at the crown.",
  "Core 130 x 116 (pdn/CHANGES.md:267), E-W along Y: X -17..99, Y -65..65, PCB Z 82.425..84.025 on 8 x M3 x 30 standoffs so the 61 x 58 x 25 half-brick heatsink (pdn/placement_notes.md, same for all robots) has 5 mm of air above the deck. Parts keep-out 21.5 to Z 105.525; fuse tops about Z 103. E edge (J_LINK) faces -Y, W edge (battery posts, brake terminal) faces +Y. Hole positions ASSUMED (no core layout): E-edge row inset 10 so the studs pass between the bay web and the receiver.",
  "Core layout constraints from this placement: parts at the front (+X) edge at most 3 mm tall, rising 1:1 to the full 21.5 mm at 18.5 mm from that edge (the keep-out body has this 45 deg chamfer, for the cover's front flank); J_LINK, battery posts and brake terminal within body X -17..62 of their edges (X 62..99 of both side edges stay free for the front cover-screw wells at (77.4, +-78.4)).",
  "Logic 110 x 112 (logic/placement_notes.md:3), layout not turned: W edge (USB-C) faces -X at X -133, N edge (XT60) faces +Y at Y 56. Body X = -133 + x, Y = 56 - y with (x, y) from logic/positions.csv. PCB Z 72.425..74.025 on 7 x M3 x 20 standoffs (20 mm clear under the N and W edge plugs). Keep-out 20 (FUSE_ATO_BODY) to Z 94.025.",
  "Logic N edge: XT60 input and Orin output at body X -124.4 and -99.6; 33 mm free past the edge (Y 56..89, X -132.3..-91.7, Z 52.4..94).",
  "EXCEPTION, logic W edge: the three USB-C ports (body Y 20, 2, -16) face the rear inner wall 8 mm away. They take right-angle USB-C plugs whose cable leaves sideways along the wall (25 mm bend room along the wall, toward -Y). Straight plugs need about 35 mm (10 mated plug + 25 bend) and do not fit: core + logic need 110 + 116 = 226 of the 242 mm inner length.",
  "EXCEPTION, logic E edge: the CAN headers (body X -23.6, Y 42, 17, 0, -25) have 6 mm to the core's rear edge instead of about 9.4 mm past the board edge for 10 mm of hand room east of each header; the core PCB there is at Z 82.4, above the mated XH plugs (about Z 84). Grip from the west side or with pliers.",
  "Computer power 115 x 90 (pdn2/CHANGES.md:7; 115 assumed E-W) vertical on the bay web's -Y face, parts toward the -Y panel: X -62.5..52.5, Z -45..45, PCB Y -67..-65.4, keep-out 25 to Y -92 (unchanged). Edge plugs at X -62.5 and 52.5 have the web windows behind them (24 mm or more to the keeper) and the open panel in front; E-edge USB-C has 35.5 mm to the bracket column (10 plug + 25 bend).",
  "Breakout 163 x 69 (pdn/breakout/placement_notes.md:6): NO compliant location. Flat it needs 163 x 119 of deck incl. its N and S plug zones; with its link posts it must overlap the core by 23 mm with a 10 mm gap, so core + breakout need 116 + 140 = 256 mm of length (242 available); stacked over the logic its fuse/plug rules need its PCB at Z 114 or higher; on edge it needs 119 mm of height (bay 95). Not modelled.",
  "Cover screws (deck M4 taps): front (77.4, +-78.4), rear (-80, +-80); the rear pair sits past the logic XT60 zone (X -132.3..-91.7) and 15 mm or more from the logic S-edge plugs.",
  "Studs: 6 mm M3 studs pass the tapped deck and stand 2.8 mm below it; the receiver top has 7 mm recesses under C7 and L4 (parts/pack_receiver.json)."
 ],
}
out = {"meta": meta, "commands": C}
(ROOT / "scratch" / "harness" / "board_stack_hb.json").write_text(json.dumps(out, indent=1) + "\n")
print(len(C), "commands")
