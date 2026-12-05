"""Shared upper tray layout in board and body coordinates, in millimetres."""
import csv
import json
import math
from pathlib import Path

WORK = Path(__file__).resolve().parent
ROOT = WORK.parents[1]
INSTALL = WORK / "install"
POSITION_FILE = ROOT / "../../electronics/tools/out/pdn2/positions.csv"
with POSITION_FILE.open(newline="") as stream:
    POSITIONS = {row["ref"]: (float(row["x"]), float(row["y"])) for row in csv.DictReader(stream)}

POWER_LENGTH, POWER_WIDTH = 142.0, 76.0
POWER_REAR = -54.5
POWER_FRONT = POWER_REAR + POWER_WIDTH
POWER_HALF_Y = POWER_LENGTH / 2
PCB_BOTTOM, PCB_T, SPACER_H, TRAY_T = 125.525, 1.6, 6.0, 4.76
BAND_HALF_Y = 34.5
BREAKOUT_LENGTH = 91.0
BAND_REAR, BAND_FRONT = POWER_REAR - BREAKOUT_LENGTH, POWER_FRONT + BREAKOUT_LENGTH
BREAKOUT_COLS = (32.08, 55.58, 79.08)
BREAKOUT_PLUG_HALF_WIDTH, BREAKOUT_PLUG_DEPTH = 8.0, 25.0
BREAKOUT_HOLES = ((3.7, 18), (3.7, 51), (87.3, 18), (87.3, 51), (47.38, 18), (43.62, 51))
POWER_HOLES = [POSITIONS[f"H_MOUNT_{i}"] for i in range(1, 7)]
CORNER_R = 3.0
SLEEVE_R, CLEARANCE = 3.5, 0.5
BOLT_LAND = SLEEVE_R + 2.5

# The PCB coordinates are from its top view (y down). With board x toward body +Y
# and the populated side up, board y runs toward body +X.
def to_body(x, y):
    return round(POWER_REAR + y, 3), round(x - POWER_HALF_Y, 3)


def to_board(x, y):
    return round(y + POWER_HALF_Y, 3), round(x - POWER_REAR, 3)


def breakout_front(x, y):
    return round(POWER_FRONT + x, 3), round(BAND_HALF_Y - y, 3)


def breakout_rear(x, y):
    return round(POWER_REAR - x, 3), round(y - BAND_HALF_Y, 3)


# Rear pair uses the shoulder before the first rear breakout cable lane. Half a
# millimetre stands between the plate and that lane. The axes also clear the
# logic board, whose edge is at |Y| 56, by 2.5 mm beyond the sleeves.
REAR_SHOULDER_X = POWER_REAR - BREAKOUT_COLS[0] + BREAKOUT_PLUG_HALF_WIDTH + CLEARANCE
REAR_BOLT_X = REAR_SHOULDER_X + BOLT_LAND
REAR_BOLT_Y = 56.0 + SLEEVE_R + 2.5

# The first front cable gap ends at X 69.08 and is adjacent to the lower core
# plug zone (X <= 62). Use the next gap, centered on X 88.83. The sleeve clears
# the core PCB edge at |Y| 65 and the deck cable slot starting at X 99.
NECK_X0 = POWER_FRONT + BREAKOUT_COLS[1] + BREAKOUT_PLUG_HALF_WIDTH + CLEARANCE
NECK_X1 = POWER_FRONT + BREAKOUT_COLS[2] - BREAKOUT_PLUG_HALF_WIDTH - CLEARANCE
FRONT_BOLT_X = round((NECK_X0 + NECK_X1) / 2, 3)
FRONT_BOLT_Y = 65.0 + SLEEVE_R + CLEARANCE
TRAY_POSTS = [(round(x, 3), sign * y)
              for x, y in ((REAR_BOLT_X, REAR_BOLT_Y), (FRONT_BOLT_X, FRONT_BOLT_Y))
              for sign in (-1, 1)]
OLD_POSTS = {(x, y) for x in (-40.0, -25.0) for y in (-62.0, 62.0)}

# Courtyards from the PCB file, as local offsets around the position-file
# origins. Heights other than the specified capacitor and brick are proxies.
# Entries use (x low, x high, y low, y high) in the board frame.
COMPONENTS = {
    "Capacitor": ("C_ISO12_IN", (-6.525, 6.525, -4.025, 9.025), 25.0, True),
    "Brick": ("U_ISO_12V", (-30.025, 30.025, -19.225, 19.225), 14.9, True),
    "Link": ("J_LINK", (-14.425, 7.875, -32.625, 3.235), 14.0, True),
    "Fan1": ("J_PDN_NOCTUA_FAN_1", (-1.775, 9.375, -3.225, 3.825), 10.0, True),
    "Fan2": ("J_PDN_NOCTUA_FAN_2", (-1.775, 9.375, -3.225, 3.825), 10.0, True),
    "Telemetry": ("J_PDN_TELEM_QWIIC", (-4.755, 4.755, -3.325, 3.325), 7.0, False),
    "USB1": ("J_PDN_USBC_PD_1", (-5.295, 4.175, -9.025, 9.025), 4.0, True),
    "USB2": ("J_PDN_USBC_PD_2", (-5.295, 4.175, -9.025, 9.025), 4.0, True),
    "XT60": ("J_UMBILICAL_PDN_XT60", (-2.775, 15.875, -11.775, 11.775), 13.0, True),
}


def footprint(name):
    ref, (xa, xb, ya, yb), _, _ = COMPONENTS[name]
    x, y = POSITIONS[ref]
    x0, y0 = to_body(x + xa, y + ya)
    x1, y1 = to_body(x + xb, y + yb)
    return x0, x1, y0, y1


def footprint_clearance(post, name):
    """Surface distance in plan, from the actual bolt-head/sleeve envelope."""
    x, y = post
    x0, x1, y0, y1 = footprint(name)
    return math.hypot(max(x0 - x, x - x1, 0), max(y0 - y, y - y1, 0)) - SLEEVE_R


def write_json(path, data):
    path.write_text(json.dumps(data, indent=1) + "\n")
