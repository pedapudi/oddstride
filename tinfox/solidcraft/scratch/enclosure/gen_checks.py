#!/usr/bin/env python3
"""Write the static/clearance/sweep check script and the hand-space check script for the enclosure work."""
import json, pathlib
R = pathlib.Path(__file__).resolve().parents[2]
B = str(R / "build")
def ins(path, name, **kw):
    return {"command": "component.insert_design", "params": {"path": path, "name": name, **kw}}
base = [
    ins(f"{B}/end_frame.sc", "FrontFrame"),
    ins(f"{B}/end_frame.sc", "RearFrame", axis=[0, 0, 1], angle="180 deg"),
    ins(f"{B}/deck.sc", "Deck"),
    ins(f"{B}/floor.sc", "Floor"),
    ins(f"{B}/board_stack.sc", "Boards"),
    ins(f"{B}/bay_board_bracket.sc", "BayBracket"),
    ins(f"{B}/enclosure.sc", "Enclosure"),
    ins(f"{B}/pack_receiver.sc", "Receiver"),
    ins(f"{B}/block_keeper.sc", "Keeper"),
    ins(f"{B}/side_door.sc", "DoorPY"),
    ins(f"{B}/side_door.sc", "PanelNY", axis=[0, 0, 1], angle="180 deg"),
    ins(f"{B}/m18_pack.sc", "PackR", matrix=[-1, 0, 0, 51, 0, -1, 0, 98.4, 0, 0, 1, -46]),
    ins(f"{B}/m18_pack.sc", "PackL", matrix=[-1, 0, 0, -51, 0, -1, 0, 98.4, 0, 0, 1, -46]),
    ins(f"{B}/rs02_envelope.sc", "MotorFL", matrix=[0, 0, 1, 143.4, 0, 1, 0, 68, -1, 0, 0, 0]),
    ins(f"{B}/rs02_envelope.sc", "MotorRL", matrix=[0, 0, -1, -143.4, 0, 1, 0, 68, 1, 0, 0, 0]),
    ins(f"{B}/rs02_envelope.sc", "MotorFR", matrix=[0, 0, 1, 143.4, 0, 1, 0, -68, -1, 0, 0, 0]),
    ins(f"{B}/rs02_envelope.sc", "MotorRR", matrix=[0, 0, -1, -143.4, 0, 1, 0, -68, 1, 0, 0, 0]),
    ins(f"{B}/head_cradle.sc", "HeadCradle"),
]
(R / "scratch/enclosure/asm_names.json").write_text(json.dumps({"commands": base}, indent=1))

MINE = ["BoardCore", "BoardCoreParts", "BoardCoreHeatsink", "BoardLogic", "BoardLogicParts", "BoardBreakout",
        "BoardBreakoutParts", "BoardCompPower", "BoardCompPowerParts"] + \
       [f"Standoff_C{i}" for i in range(1, 9)] + [f"Standoff_L{i}" for i in range(1, 8)] + ["BayBracket", "Enclosure"]
OTHERS = ["EndFrame", "EndFrame (2)", "Deck", "Floor", "PackReceiver", "BlockKeeper", "SideDoor", "SideDoor (2)",
          "M18Pack", "M18Pack (2)", "RS02", "RS02 (2)", "RS02 (3)", "RS02 (4)", "HeadCradle"]
static = base + [
    {"command": "inspect.interference", "params": {"bodies": MINE}},
    {"command": "inspect.interference", "params": {"bodies": MINE, "against": OTHERS}},
    {"command": "inspect.clearance", "params": {"bodies": MINE, "clearance": 2}},
    {"command": "inspect.clearance", "params": {"bodies": MINE, "against": OTHERS, "clearance": 2}},
    {"command": "inspect.sweep_clearance", "params": {"occurrence": "Enclosure", "direction": [0, 0, 1], "from": 0, "to": 60, "step": 5,
        "against": [b for b in MINE + OTHERS if b not in ("Enclosure", "BoardBreakout", "BoardBreakoutParts")]}},
]
(R / "scratch/enclosure/static_check.json").write_text(json.dumps({"commands": static}, indent=1))

# ---- hand space (cover off) and hidden hardware stand-ins
ZT, ZB = 69.025, 67.425
def bx(name, x0, x1, y0, y1, z0, z1):
    return {"command": "solid.box", "params": {"body_name": name, "operation": "new", "corner": [x0, y0, z0],
            "length": x1 - x0, "width": y1 - y0, "height": z1 - z0, "name": name}}
HS = [
    bx("HS_LogicN_XT60", 49.6, 95, -93, -60, ZT - 20, ZT + 20),     # 33 past N edge, 20 below/above
    bx("HS_LogicW_USB", 95, 115, -33, 21, ZT - 20, ZT + 20),        # 20 past W edge (fingers)
    bx("HS_LogicFuse", 59, 79, -40.35, -30.35, ZT + 20, ZT + 40),   # 20 above the F_ORIN blade top
    bx("HS_CoreE_JLINK", -120, -36, -94, -69, ZT - 20, ZT + 20),    # 25 past E edge
    bx("HS_CoreW_Batt", -120, -36, 61, 91, ZT - 20, ZT + 20),       # 30 past W edge (lugs, leads)
    bx("HS_CoreFuses", -134, -18, -69, 61, ZT + 21.5, ZT + 61.5),            # 40 above the board (pdn notes:42)
    bx("HS_CompW", -87.5, -62.5, -87, -45.4, -45, 45),              # 25 past W edge, 20 both faces
    bx("HS_CompE", 52.5, 87.5, -87, -45.4, -45, 45),                # 35 past E edge, 20 both faces
]
CABLE = [bx("CB_LogicUSB", 95, 125, -30, 18, 69.5, 75)]             # cover on: USB cables out of the front gate
SO = [(-130, -65), (-22, -65), (-130, 57), (-22, 57), (-130, -4), (-49, -65), (-76, -65), (-76, 57),
      (90.8, 47.8), (-10.8, 47.8), (67.5, -16), (26, 16), (-7, -52.5), (74, -55.5), (75.5, 1.5)]
STUD = [{"command": "solid.cylinder", "params": {"body_name": f"StudTip{i+1}", "operation": "new", "diameter": 3,
         "height": 2.825, "base": [x, y, 46.425], "axis": "Z", "name": f"StudTip{i+1}"}} for i, (x, y) in enumerate(SO)]
STUD += [{"command": "solid.cylinder", "params": {"body_name": f"CoverScrewTip{i+1}", "operation": "new", "diameter": 4,
          "height": 2.65, "base": [x, y, 46.6], "axis": "Z", "name": f"CoverScrewTip{i+1}"}}
         for i, (x, y) in enumerate([(104, 87), (104, -87), (-128, 87), (-128, -87)])]
hsn = [c["params"]["body_name"] for c in HS]
stn = [c["params"]["body_name"] for c in STUD]
struct_off = [b for b in MINE + OTHERS if b not in ("Enclosure", "BoardBreakout", "BoardBreakoutParts")]
hand = base + HS + CABLE + STUD + [
    {"command": "inspect.interference", "params": {"bodies": hsn, "against": struct_off}},
    {"command": "inspect.interference", "params": {"bodies": ["CB_LogicUSB"], "against": ["Enclosure", "HeadCradle"]}},
    {"command": "inspect.clearance", "params": {"bodies": stn, "against": [b for b in struct_off if b != "Deck"], "clearance": 1}},
]
(R / "scratch/enclosure/hand_check.json").write_text(json.dumps({"commands": hand}, indent=1))
