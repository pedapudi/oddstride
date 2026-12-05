#!/usr/bin/env python3
"""Generate parts/board_stack.json: board envelopes and deck standoffs (body frame, in place).

Board numbers and their sources are in the meta.notes of the generated file.
"""
import json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
C = []
def cmd(c, **p): C.append({"command": c, "params": p})
def par(n, e): cmd("parameters.add", name=n, expression=e)

# ---- parameters (bs_ = board stack)
par("bs_deck_top", "deck_z + sheet_t")
par("bs_s", "15 mm")            # M3 x 15 male-female hex standoff
par("bs_pcb", "1.6 mm")
par("bs_zb", "bs_deck_top + bs_s")          # deck boards: PCB bottom
par("bs_zt", "bs_zb + bs_pcb")              # deck boards: PCB top
par("bs_so_d", "5.5 mm")                    # standoff across flats, modelled round
# core (board 1): 130 E-W x 116 N-S, E-W along body Y
par("bs_c_x0", "-134 mm"); par("bs_c_lx", "116 mm")
par("bs_c_y0", "-69 mm");  par("bs_c_ly", "130 mm")
par("bs_c_h", "21.5 mm")
par("bs_hs_x0", "-95 mm"); par("bs_hs_lx", "61 mm")
par("bs_hs_y0", "-39 mm");  par("bs_hs_ly", "58 mm")
par("bs_hs_h", "bs_s")   # spreader block, deck to board (pads included)
par("bs_in", "4 mm")                         # assumed hole inset
# logic: 110 E-W x 112 N-S, W edge at +X, N edge at -Y (180 deg turn of the layout)
par("bs_l_x0", "-15 mm"); par("bs_l_lx", "110 mm")
par("bs_l_y0", "-60 mm"); par("bs_l_ly", "112 mm")
par("bs_l_h", "20 mm")
# -Y bay: computer power on the -Y face of one printed web, parts toward the -Y door
par("bs_web_y0", "-62.4 mm"); par("bs_boss", "3 mm")
# breakout: NO compliant location; parked flat above the cover (outside the envelope) for visibility
par("bs_b_x0", "-140 mm"); par("bs_b_lx", "163 mm")
par("bs_b_y0", "-34.5 mm"); par("bs_b_ly", "69 mm")
par("bs_b_z0", "100 mm"); par("bs_b_h", "20 mm")
par("bs_p_x0", "-62.5 mm"); par("bs_p_lx", "115 mm")
par("bs_p_z0", "-45 mm");   par("bs_p_lz", "90 mm")
par("bs_p_h", "25 mm")

def box(name, body, cx, cy, cz, lx, ly, lz):
    cmd("solid.box", name=name, body_name=body, operation="new",
        corner=[cx, cy, cz], length=lx, width=ly, height=lz)

# ---- deck boards
box("CorePCB", "BoardCore", "bs_c_x0", "bs_c_y0", "bs_zb", "bs_c_lx", "bs_c_ly", "bs_pcb")
box("CoreParts", "BoardCoreParts", "bs_c_x0", "bs_c_y0", "bs_zt", "bs_c_lx", "bs_c_ly", "bs_c_h")
box("CoreHeatsink", "BoardCoreHeatsink", "bs_hs_x0", "bs_hs_y0", "bs_zb - bs_hs_h", "bs_hs_lx", "bs_hs_ly", "bs_hs_h")
box("LogicPCB", "BoardLogic", "bs_l_x0", "bs_l_y0", "bs_zb", "bs_l_lx", "bs_l_ly", "bs_pcb")
box("LogicParts", "BoardLogicParts", "bs_l_x0", "bs_l_y0", "bs_zt", "bs_l_lx", "bs_l_ly", "bs_l_h")
# ---- bay boards (vertical, PCB normal along Y)
box("BreakoutPCB", "BoardBreakout", "bs_b_x0", "bs_b_y0", "bs_b_z0", "bs_b_lx", "bs_b_ly", "bs_pcb")
box("BreakoutParts", "BoardBreakoutParts", "bs_b_x0", "bs_b_y0", "bs_b_z0 + bs_pcb", "bs_b_lx", "bs_b_ly", "bs_b_h")
box("CompPowerPCB", "BoardCompPower", "bs_p_x0", "bs_web_y0 - bs_boss - bs_pcb", "bs_p_z0", "bs_p_lx", "bs_pcb", "bs_p_lz")
box("CompPowerParts", "BoardCompPowerParts", "bs_p_x0", "bs_web_y0 - bs_boss - bs_pcb - bs_p_h", "bs_p_z0", "bs_p_lx", "bs_p_h", "bs_p_lz")

# ---- deck standoffs (M3 x 15 M-F hex; male end in an M3-tapped deck hole)
core_holes = [  # assumed: 4 corners + mid of each edge, 4 mm inset (no core layout exists)
    ("C1", "bs_c_x0 + bs_in", "bs_c_y0 + bs_in"),
    ("C2", "bs_c_x0 + bs_c_lx - bs_in", "bs_c_y0 + bs_in"),
    ("C3", "bs_c_x0 + bs_in", "bs_c_y0 + bs_c_ly - bs_in"),
    ("C4", "bs_c_x0 + bs_c_lx - bs_in", "bs_c_y0 + bs_c_ly - bs_in"),
    ("C5", "bs_c_x0 + bs_in", "bs_c_y0 + bs_c_ly/2"),
    ("C6", "bs_c_x0 + 85 mm", "bs_c_y0 + bs_in"),   # second E-edge hole; the front-edge midpoint lands on the pack receiver top plate
    ("C7", "bs_c_x0 + bs_c_lx/2", "bs_c_y0 + bs_in"),
    ("C8", "bs_c_x0 + bs_c_lx/2", "bs_c_y0 + bs_c_ly - bs_in"),
]
# logic: logic/positions.csv H_LOGIC_HS_M3_1..7 (x, y in layout mm, y from the N edge)
LH = [(4.2, 107.8), (105.8, 107.8), (27.5, 44.0), (69.0, 76.0), (102.0, 7.5), (21.0, 4.5), (19.5, 61.5)]
logic_holes = [(f"L{i+1}", f"bs_l_x0 + bs_l_lx - {x} mm", f"bs_l_y0 + {y} mm") for i, (x, y) in enumerate(LH)]
so_bodies = []
for tag, x, y in core_holes + logic_holes:
    b = f"Standoff_{tag}"
    so_bodies.append(b)
    cmd("solid.cylinder", name=f"SO_{tag}", body_name=b, operation="new",
        diameter="bs_so_d", height="bs_s", base=[x, y, "bs_deck_top"], axis="Z")

# ---- materials and looks
cmd("material.create", name="PCB FR4", density_g_cm3=1.85, color="#2f6b3a")
cmd("material.create", name="Board parts envelope", density_g_cm3=0.12, color="#cfe3d2")

pcbs = ["BoardCore", "BoardLogic", "BoardBreakout", "BoardCompPower"]
parts = ["BoardCoreParts", "BoardLogicParts", "BoardBreakoutParts", "BoardCompPowerParts"]
cmd("material.assign", bodies=pcbs, material="PCB FR4")
cmd("material.assign", bodies=parts, material="Board parts envelope")
cmd("material.assign", bodies=["BoardCoreHeatsink"], material="Aluminum")
nylon = ["Standoff_L2", "Standoff_L5"]   # CAN side of the logic isolation gap (x > 96)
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
    "material": "envelopes: PCB FR4 1.6 mm (#2f6b3a), parts keep-outs (translucent), heatsink keep-out; purchased M3 x 15 male-female hex standoffs (brass; nylon at logic L2, L5)",
    "process": "reference envelopes and purchased hardware; nothing is made",
    "setups": "none (purchased / reference)",
    "notes": [
        "Deck boards (component side up) stand on M3 x 15 male-female hex standoffs in M3-tapped deck holes: PCB Z 67.425..69.025.",
        "Core 130 x 116 (pdn/CHANGES.md:267), E-W along Y: X -134..-18, Y -69..61; E edge (J_LINK) faces -Y, W edge (battery posts, brake terminal) faces +Y. Parts keep-out 21.5 (brake terminal 21.45, pdn/reference_single_board/CHANGES.md:103). Holes: 8 x H_MOUNT (pdn/parts.csv), positions ASSUMED.",
        "BoardCoreHeatsink: PROPOSED 6061 spreader block 61 x 58 x 15 (deck to board, pads included) at X -95..-34, Y -39..19, in place of the 61 x 58 x 25 finned half-brick below the board (pdn/placement_notes.md:20), for which no free volume exists. Heat goes into the deck; thermal performance unverified; needs electronics sign-off.",
        "Logic 110 x 112 (logic/placement_notes.md:3), layout turned 180 deg: W edge (USB-C) faces +X at X 95, N edge (XT60) faces -Y at Y -60. Body X = 95 - x, Y = -60 + y with (x, y) from logic/positions.csv H_LOGIC_HS_M3_1..7. Keep-out 20 (FUSE_ATO_BODY 20.0, logic/verify.py:282).",
        "Computer power 115 x 90 (pdn2/CHANGES.md:7; 115 assumed E-W) vertical on the bay web's -Y face, parts toward the -Y door: X -62.5..52.5 (W at -X), Z -45..45, PCB Y -67..-65.4, keep-out 25 (C_ISO12_IN, pdn2/placement_notes.md:13) to Y -92. Holes 6 x H_MOUNT, positions ASSUMED.",
        "Breakout 163 x 69 (pdn/breakout/placement_notes.md:6): NO location in the envelope meets the D40 hand space; PARKED flat above the cover at Z 100 for visibility only.",
    ],
}
out = {"meta": meta, "commands": C}
(ROOT / "parts" / "board_stack.json").write_text(json.dumps(out, indent=1) + "\n")
print(len(C), "commands")
