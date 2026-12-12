"""Governing envelope and mounting datums in body coordinates, mm."""
from pathlib import Path
import csv
import json
import math

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ELEC = ROOT / "../../electronics"

ROLL_Y, ROLL_R, WALL = 68, 49.25, 3
FRAME_X = 132.45
END_X = FRAME_X - 0.8                 # frame-to-cowl reveal
MOTOR_BACK = 98.0
FLOOR_INNER = -(ROLL_R - WALL)
CORE_Z = FLOOR_INNER + 5 + 25         # core sink height and under-sink air
PCB = 1.6
CORE_TOP = CORE_Z + PCB + 21.5
UPPER_Z = CORE_TOP + 4                # over core assembly
REAR_PLUG_TOP = UPPER_Z + PCB + 14
LOGIC_FACE = REAR_PLUG_TOP + 2 + 10  # 2 to downward-facing rear connectors
LOGIC_TOP = LOGIC_FACE + PCB
DECK_UNDER = LOGIC_TOP + 4           # solder side, tray removal tolerance
SHEET = 3.175
DECK = DECK_UNDER + SHEET
DECK_Y = ROLL_Y + math.sqrt(ROLL_R**2 - DECK_UNDER**2)
PACK_L, PACK_W, PACK_H = 134.6, 86.4, 88.9
PACK_X = 51.5                        # 2 x 44.45 half-packs plus 14.1 gap
PACK_BOTTOM = DECK + 3               # sliding/installation clearance
PACK_TOP = PACK_BOTTOM + PACK_W
SCAN = PACK_TOP + 2                   # vertical clearance for level ray
SCAN_OFFSET = 21.5                   # current modeled scan datum vs seat
SEAT = SCAN - SCAN_OFFSET
PDN_Y, PDN_Z0 = 68.5, UPPER_Z + PCB + 20 + 2 - 76  # low in flank; 3.5 from core
PDN_X0 = -71
FRONT_Z = FLOOR_INNER + 14            # 8 mm lug depth + 6 for service bottom
BREAK_X = {1: 24, -1: -96}           # four from core; rear edge clears motor 2
BRK_Y = -55.58                       # three plug columns centered on Y=0
LOGIC_X = -23                        # 4 from rear breakout, nose X87 < motor
CAP_HEIGHT = 25

# Breakouts are oriented with the 91-mm socket row across the body.
# (u,v) is the published board coordinate system; u is transverse.
def brk(sign, u, v, height=0):
    return (BREAK_X[sign] + v, BRK_Y + u,
            (FRONT_Z if sign == 1 else UPPER_Z) + height)

def logic(u, v, height=0):
    return (LOGIC_X + 110 - u, 56 - v, LOGIC_FACE + PCB - height)

def pdn(u, v, height=0):
    return (PDN_X0 + u, PDN_Y + height, PDN_Z0 + v)

def positions(path, prefix):
    with (ELEC / path).open() as stream:
        return {r["ref"]: (float(r["x"]), float(r["y"])) for r in csv.DictReader(stream)
                if r["ref"].startswith(prefix)}

LOGIC_HOLES = positions("tools/out/logic/positions.csv", "H_LOGIC_HS")
PDN_HOLES = positions("tools/out/pdn2/positions.csv", "H_MOUNT_")
CAPS = positions("tools/out/pdn2/positions.csv", ("C_ISO12_OUT_B", "C_ISO12_OUT_C",
                                                 "C_ISO12_OUT_D", "C_PD1_OB", "C_PD2_OB"))
BRK_HOLES = [(3.7,18),(3.7,51),(87.3,18),(87.3,51),(47.38,18),(43.62,51)]
CORE_HOLES = [(-92,-55),(-38,-55),(16,-55),(-92,61),(-38,61),(16,61),(-92,0),(16,0)]

def read(path):
    return json.loads(path.read_text())["commands"]
