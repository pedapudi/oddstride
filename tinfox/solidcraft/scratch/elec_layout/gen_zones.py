#!/usr/bin/env python3
"""Generate the service volumes for each private cover-off assembly."""
import json

from layout import (
    BAND_HALF_Y, BREAKOUT_COLS, BREAKOUT_PLUG_DEPTH, BREAKOUT_PLUG_HALF_WIDTH,
    COMPONENTS, PCB_BOTTOM, PCB_T, POSITIONS, POWER_HALF_Y, SPACER_H, TRAY_POSTS,
    WORK, breakout_front, breakout_rear, footprint, to_body, write_json,
)

Z = []     # (name, x0, x1, y0, y1, z0, z1)
def box(n, x0, x1, y0, y1, z0, z1): Z.append((n, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), z0, z1))
PCB_TOP = PCB_BOTTOM + PCB_T
# breakout6 (ENVELOPE.txt): plug columns x 32.08 55.58 79.08 (body c-8..c+8), N edge y 0, S edge y 69; fuses (x,y)
fuses = [(32.08, 19.15), (32.08, 34.25), (55.58, 26.95), (55.58, 42.05), (79.08, 26.95), (79.08, 42.05)]
for tag, transform in (("F", breakout_front), ("R", breakout_rear)):
    for k, c in enumerate(BREAKOUT_COLS, 1):
        width = 2 * BAND_HALF_Y
        depth = BREAKOUT_PLUG_DEPTH
        half = BREAKOUT_PLUG_HALF_WIDTH
        for edge, y0, y1 in (("N", 0.0, -depth), ("S", width, width + depth)):
            xa, ya = transform(c - half, y0)
            xb, yb = transform(c + half, y1)
            box(f"Z_Br{tag}_plug{edge}{k}", xa, xb, ya, yb, PCB_BOTTOM - 20, PCB_TOP + 20)
    for k, (fx, fy) in enumerate(fuses):
        xa, ya = transform(fx - 9.6, fy - 4.5); xb, yb = transform(fx + 9.6, fy + 4.5)
        box(f"Z_Br{tag}_fuse{k+1}", xa, xb, ya, yb, PCB_TOP + 19.0 + 0.1, PCB_TOP + 40.0)   # 40 above the board with the cover off
# Use the J_LINK/XT60 mating widths and separate 16 mm USB-C plug lanes.
# The existing outboard boundary of the cable bend volumes is |Y| 93.
for name in ("Link", "USB1", "USB2", "XT60"):
    sign = -1 if name == "Link" else 1
    x0, x1, _, _ = footprint(name)
    if name.startswith("USB"):
        x, _ = to_body(*POSITIONS[COMPONENTS[name][0]])
        x0, x1 = x - BREAKOUT_PLUG_HALF_WIDTH, x + BREAKOUT_PLUG_HALF_WIDTH
    box(f"Z_Comp_{name}", x0, x1, sign * POWER_HALF_Y, sign * 93.0, PCB_BOTTOM - 20, PCB_TOP + 20)

for name in ("Fan1", "Fan2", "Telemetry"):
    x0, x1, y0, y1 = footprint(name)
    box(f"Z_Comp_{name}", x0, x1, y0, y1, PCB_TOP + COMPONENTS[name][2] + 0.1, PCB_TOP + 40)

for i, (x, y) in enumerate(TRAY_POSTS, 1):
    key_room = 4.0
    head_top = PCB_BOTTOM - SPACER_H + 4.0
    box(f"Z_TrayKey{i}", x - key_room, x + key_room, y - key_room, y + key_room,
        head_top + 0.1, PCB_TOP + 40)
# core: battery posts (+Y) and J_LINK (-Y) edges, X -17..62 per the board_stack note: 20 above/below the PCB, 25 beyond
for sy, nm in ((1, "posts"), (-1, "JLINK")):
    box(f"Z_Core_{nm}", -17, 62, sy * 65.0, sy * 90.0, 82.425 - 20, 84.025 + 20)
# logic: N edge XT60 pair (X -132.3..-91.7, Y 56..89) and W edge USB-C cables along the rear wall
box("Z_Logic_XT60", -132.3, -91.7, 56, 89, 52.5, 94.0)
box("Z_Logic_USBC", -141, -133, -45, 24, 52.5, 94.0)
cmds = []
for n, x0, x1, y0, y1, z0, z1 in Z:
    cmds.append({"command": "solid.box", "params": {"name": n, "body_name": n, "operation": "new",
                 "corner": [round(x0, 3), round(y0, 3), round(z0, 3)], "length": round(x1 - x0, 3),
                 "width": round(y1 - y0, 3), "height": round(z1 - z0, 3)}})
cmds.append({"command": "solid.remove", "params": {"bodies": ["Enclosure", "CoverAccent"]}})
standins = ["Deck", "HeadCradle", "LidarPuck", "PackReceiver", "BayBracket", "UpperTray", "TraySpacers"]
standins += json.loads((WORK / "install/board_stack.json").read_text())["meta"]["bodies"]
names = [z[0] for z in Z]
cmds.append({"command": "inspect.interference", "params": {"bodies": names, "against": standins + names, "budget_s": 600}})
write_json(WORK / "private/zones_cmds.json", {"commands": cmds})
print(len(Z), "zones")
