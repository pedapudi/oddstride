#!/usr/bin/env python3
"""Generate the install JSON for the board envelopes and deck hardware."""
from layout import (
    COMPONENTS, INSTALL, PCB_T, POWER_HALF_Y, POWER_HOLES, POWER_LENGTH,
    POWER_REAR, POWER_WIDTH, POSITIONS, SPACER_H, TRAY_POSTS, TRAY_T,
    footprint, to_body, write_json,
)
C = []
def cmd(c, **p): C.append({"command": c, "params": p})
def par(n, e): cmd("parameters.add", name=n, expression=e)

par("bs_deck_top", "deck_z + sheet_t")
par("bs_pcb", f"{PCB_T:g} mm")
par("bs_so_d", "5.5 mm")          # hex standoff across flats, modelled round
par("bs_stud_d", "2.5 mm")        # male stud, drawn at the tap drill so the tapped deck reads clean
par("bs_stud_l", "6 mm")
par("bs_stud_up", "3 mm")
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
# ---- ONE-COVER upper tier (derivation in the report; Z in body frame) ----
par("bs_u_zb", "bs_c_zb + bs_pcb + bs_c_h + 20 mm")      # 125.525: core keep-out top + 20 (20 mm below-plane rule over the core)
par("bs_br_lx", "91 mm"); par("bs_br_ly", "69 mm")
par("bs_br_h", "19 mm"); par("bs_br_low", "14 mm")        # fuse tops above the PCB top (ENVELOPE.txt); plug layer (height assumed, not in the library footprint)
par("bs_brF_x0", "21.5 mm")
par("bs_brR_x0", "-145.5 mm")
par("bs_p_lx", f"{POWER_WIDTH:g} mm"); par("bs_p_ly", f"{POWER_LENGTH:g} mm")
par("bs_p_x0", f"{POWER_REAR:g} mm"); par("bs_p_y0", f"{-POWER_HALF_Y:g} mm")
par("bs_p_zb", "bs_u_zb")
par("bs_joint_h", "3 mm")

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
box("BreakFPCB", "BoardBreakF", "bs_brF_x0", "-bs_br_ly/2", "bs_u_zb", "bs_br_lx", "bs_br_ly", "bs_pcb")
box("BreakRPCB", "BoardBreakR", "bs_brR_x0", "-bs_br_ly/2", "bs_u_zb", "bs_br_lx", "bs_br_ly", "bs_pcb")
def brkeep(name, body, x0, rear):
    # low layer x 4..88 of the board, plus a 19 mm fuse block x 22.4..88.7, y 12..50 (front: world Y = 34.5 - y; rear: y - 34.5)
    lw0 = f"{x0} mm + 4 mm" if not rear else f"{x0} mm + 91 mm - 88 mm"
    box(name + "Low", body, lw0, "-bs_br_ly/2", "bs_u_zb + bs_pcb", "84 mm", "bs_br_ly", "bs_br_low")
    xa, xb = 22.4, 88.7
    wx0 = f"{x0} mm + {xa} mm" if not rear else f"{x0} mm + 91 mm - {xb} mm"
    cmd("solid.box", name=name + "Fuse", operation="join", targets=[body], corner=[wx0, "34.5 mm - 50 mm" if not rear else "12 mm - 34.5 mm", "bs_u_zb + bs_pcb"],
        length=f"{xb - xa} mm", width="38 mm", height="bs_br_h")
brkeep("BreakFPartsBox", "BoardBreakFParts", 21.5, False)
brkeep("BreakRPartsBox", "BoardBreakRParts", -145.5, True)
box("CompPowerPCB", "BoardCompPower", "bs_p_x0", "bs_p_y0", "bs_p_zb", "bs_p_lx", "bs_p_ly", "bs_pcb")
for i, xy in enumerate(POWER_HOLES, 1):
    x, y = to_body(*xy)
    cmd("solid.cylinder", name=f"CompPowerMount{i}", operation="cut", targets=["BoardCompPower"],
        diameter="3.2 mm", height="bs_pcb + 2 mm", base=[x, y, "bs_p_zb - 1 mm"], axis="Z")

part_bodies, joint_bodies = [], []
for part, (ref, _, height, through_hole) in COMPONENTS.items():
    x0, x1, y0, y1 = footprint(part)
    y0, y1 = max(y0, -POWER_HALF_Y), min(y1, POWER_HALF_Y)
    if part.startswith("USB"):
        # The housing is 9.04 mm wide. Allow 4.6 mm each side here, which
        # also encloses the two rows of through-hole shell anchors.
        x, _ = to_body(*POSITIONS[ref])
        x0, x1 = x - 4.6, x + 4.6
    if through_hole:
        b = "BoardCompPowerJoints" + part
        joint_bodies.append(b)
        box(b, b, x0, y0, "bs_p_zb - bs_joint_h", round(x1-x0, 3), round(y1-y0, 3), "bs_joint_h")
    if part in ("Capacitor", "Brick"):
        x, y = to_body(*POSITIONS[ref])
        dx, dy = (6.25, 6.25) if part == "Capacitor" else (19.25, 30.0)
        x0, x1, y0, y1 = x - dx, x + dx, y - dy, y + dy
    b = "BoardCompPower" + part
    part_bodies.append(b)
    box(b, b, x0, y0, "bs_p_zb + bs_pcb", round(x1-x0, 3), round(y1-y0, 3), height)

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

# Tray hardware. Bolt heads sit above the tray, with free vertical key access.
par("bs_tray_t", f"{TRAY_T:g} mm"); par("bs_sp_h", f"{SPACER_H:g} mm")
par("bs_tray_zt", "bs_u_zb - bs_sp_h")
par("bs_tray_zb", "bs_tray_zt - bs_tray_t")
for i, (x, y) in enumerate(TRAY_POSTS, 1):
    tag = f"T{i}"
    b = f"TraySleeve_{tag}"; so_bodies.append(b)
    cmd("solid.cylinder", name=f"Sleeve_{tag}", body_name=b, operation="new", diameter="7 mm", height="bs_tray_zb - bs_deck_top",
        base=[f"{x} mm", f"{y} mm", "bs_deck_top"], axis="Z")
    cmd("solid.cylinder", name=f"SleeveBore_{tag}", operation="cut", targets=[b], diameter="4.5 mm", height="bs_tray_zb - bs_deck_top + 2 mm",
        base=[f"{x} mm", f"{y} mm", "bs_deck_top - 1 mm"], axis="Z")
    b2 = f"TrayBolt_{tag}"; so_bodies.append(b2)
    # M4 x 70 ISO 4762: head 7 x 4 on the tray top, shank 70 under the head (tip 0.3 above the deck underside)
    cmd("solid.cylinder", name=f"Bolt_{tag}", body_name=b2, operation="new", diameter="4 mm", height="70 mm",
        base=[f"{x} mm", f"{y} mm", "bs_tray_zt - 70 mm"], axis="Z")
    cmd("solid.cylinder", name=f"BoltHead_{tag}", operation="join", targets=[b2], diameter="7 mm", height="4 mm",
        base=[f"{x} mm", f"{y} mm", "bs_tray_zt"], axis="Z")
cmd("material.create", name="PCB FR4", density_g_cm3=1.85, color="#2f6b3a")
cmd("material.create", name="Board parts envelope", density_g_cm3=0.12, color="#cfe3d2")
pcbs = ["BoardCore", "BoardLogic", "BoardBreakF", "BoardBreakR", "BoardCompPower"]
parts = ["BoardCoreParts", "BoardLogicParts", "BoardBreakFParts", "BoardBreakRParts"] + part_bodies + joint_bodies
cmd("material.assign", bodies=pcbs, material="PCB FR4")
cmd("material.assign", bodies=parts, material="Board parts envelope")
cmd("material.assign", bodies=["BoardCoreHeatsink"], material="Aluminum")
nylon = ["Standoff_L2", "Standoff_L5"]   # CAN side of the logic isolation gap (layout x > 96)
sleeves = [b for b in so_bodies if b.startswith("TraySleeve")]; bolts = [b for b in so_bodies if b.startswith("TrayBolt")]
brass = [b for b in so_bodies if b not in nylon and b not in sleeves and b not in bolts]
cmd("material.assign", bodies=sleeves, material="Aluminum"); cmd("material.assign", bodies=bolts, material="Steel")
cmd("appearance.assign", bodies=sleeves, color="#9a9b98"); cmd("appearance.assign", bodies=bolts, color="#b8bcc0")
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
  "Five boards under one cover. Lower tier unchanged (core X -17..99, Y +-65, PCB Z 82.4..84.0, parts to 105.5; logic X -133..-23, Y +-56, PCB 72.4..74.0, parts to 94.0). Upper tier, ONE flat plane: PCB bottom Z 125.5 (= core keep-out top + 20) for the two breakout6 boards (91 x 69, X 21.5..112.5 front and -145.5..-54.5 rear = front turned 180 deg, plugs +-Y, link ends toward the core) and the 76 x 142 computer power board between them (X -54.5..21.5, Y +-71, XT60/USB-C row at +Y, J_LINK at -Y). X stack 91 + 76 + 91 = 258, no gaps. Breakout keep-out: 14 mm plug layer (assumed, not in the library footprint) over x 4..88 plus a 19 mm fuse block (x 22.4..88.7, y 12..50); computer power capacitor 25 above the 1.6 mm PCB. The named underside keep-outs allow 3 mm for through-hole joints.",
  f"Upper tier support: 4.76 mm tray on four M4 x 70 ISO 4762 bolts and 62.3 mm sleeves (OD 7, ID 4.5) at {TRAY_POSTS}. The three upper boards sit on 18 M3 x 6 mm spacers. With the cover, upper plugs, link cables and tray bolts removed, lift the tray straight up.",
  "Cover screws unchanged: (77.4, +-78.4) and (-80, +-80).",
  "Studs: 6 mm M3 studs pass the tapped deck and stand 2.8 mm below it; the receiver top has 7 mm recesses under C7 and L4 (parts/pack_receiver.json)."
 ],
}
write_json(INSTALL / "board_stack.json", {"meta": meta, "commands": C})
print(len(C), "commands")
