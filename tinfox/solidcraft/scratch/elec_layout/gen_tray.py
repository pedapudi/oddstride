#!/usr/bin/env python3
"""Generate the lift-out tray install JSON from the shared electronics layout."""
from layout import (
    BAND_FRONT, BAND_HALF_Y, BAND_REAR, BOLT_LAND, BREAKOUT_HOLES, BREAKOUT_PLUG_DEPTH, CLEARANCE,
    CORNER_R, FRONT_BOLT_X, FRONT_BOLT_Y, INSTALL, NECK_X0, NECK_X1, PCB_BOTTOM,
    POWER_FRONT, POWER_HALF_Y, POWER_HOLES, REAR_SHOULDER_X, SPACER_H, TRAY_POSTS,
    TRAY_T, breakout_front, breakout_rear, to_body, write_json,
)
C = []
def cmd(c, **p): C.append({"command": c, "params": p})
def par(n, e): cmd("parameters.add", name=n, expression=e)
ZM = PCB_BOTTOM - SPACER_H - TRAY_T / 2
par("tr_t", "4.76 mm")                                        # 3/16 in 6061 plate
par("tr_zt", "deck_z + sheet_t + 67.1 mm")                    # tray top: board plane Z 125.525 - 6 mm spacers
par("tr_zb", "tr_zt - tr_t")
par("tr_sp_h", "6 mm"); par("tr_sp_d", "6 mm")
# One flat outline. Relieve the band at the ear roots so the R3 inside
# corners stay below the cable lanes. Flare the ears only beyond those lanes.
root_relief = CORNER_R + 2 * CLEARANCE
root_y = BAND_HALF_Y - root_relief
root_run = 2 * CORNER_R + 1
neck_top = BAND_HALF_Y + BREAKOUT_PLUG_DEPTH + CLEARANCE
pad_x0, pad_x1 = FRONT_BOLT_X - BOLT_LAND, FRONT_BOLT_X + BOLT_LAND
pad_y = FRONT_BOLT_Y + BOLT_LAND
front_ear = [
    (NECK_X0 - 2 * root_run, BAND_HALF_Y),
    (NECK_X0 - root_run, root_y),
    (NECK_X0, root_y),
    (NECK_X0, neck_top),
    (pad_x0, neck_top + NECK_X0 - pad_x0),
    (pad_x0, pad_y),
    (pad_x1, pad_y),
    (pad_x1, neck_top + pad_x1 - NECK_X1),
    (NECK_X1, neck_top),
    (NECK_X1, root_y),
    (NECK_X1 + root_run, root_y),
    (NECK_X1 + 2 * root_run, BAND_HALF_Y),
]
positive = [(BAND_REAR, BAND_HALF_Y),
            (REAR_SHOULDER_X - 2 * root_run, BAND_HALF_Y),
            (REAR_SHOULDER_X - root_run, root_y), (REAR_SHOULDER_X, root_y),
            (REAR_SHOULDER_X, POWER_HALF_Y), (POWER_FRONT, POWER_HALF_Y),
            (POWER_FRONT, BAND_HALF_Y), *front_ear, (BAND_FRONT, BAND_HALF_Y)]
V = [(round(x, 3), -y) for x, y in positive] + [
    (round(x, 3), y) for x, y in reversed(positive)]
cmd("sketch.create", plane="XY", offset="tr_zb", name="TrayProfile")
cmd("sketch.line", points=[[x, y] for x, y in V], closed=True)
cmd("sketch.finish")
cmd("solid.extrude", distance="tr_t", operation="new", body_name="UpperTray", name="TraySheet")
cmd("solid.fillet", edges=[[x, y, round(ZM, 3)] for x, y in V], radius=f"{CORNER_R:g} mm", body="UpperTray", name="CornersR3")
# M3 spacer taps at all 18 PCB mounting holes.
taps = [transform(*xy) for transform in (breakout_front, breakout_rear) for xy in BREAKOUT_HOLES]
taps += [to_body(*xy) for xy in POWER_HOLES]
for i, (x, y) in enumerate(taps):
    cmd("solid.cylinder", name=f"SpacerTap{i+1}", operation="cut", targets=["UpperTray"], diameter="2.5 mm", height="tr_t + 2 mm",
        base=[round(x, 3), round(y, 3), "tr_zb - 1 mm"], axis="Z")
# M4 bolt clearance holes (4 posts)
for i, (x, y) in enumerate(TRAY_POSTS):
    cmd("solid.cylinder", name=f"BoltHole{i+1}", operation="cut", targets=["UpperTray"], diameter="m4_clear", height="tr_t + 2 mm",
        base=[x, y, "tr_zb - 1 mm"], axis="Z")
# link pad windows: breakout6 pads at x 12.6, y 11.5 / 34.5 / 57.5 (M5 screws from below keep 8 mm free): D16
pads = [(21.5 + 12.6, 34.5 - y) for y in (11.5, 34.5, 57.5)] + [(-54.5 - 12.6, y - 34.5) for y in (11.5, 34.5, 57.5)]
for i, (x, y) in enumerate(pads):
    cmd("solid.cylinder", name=f"PadWindow{i+1}", operation="cut", targets=["UpperTray"], diameter="16 mm", height="tr_t + 2 mm",
        base=[round(x, 3), round(y, 3), "tr_zb - 1 mm"], axis="Z")
# air windows under the computer power board (isolated 12 V brick needs an air path): two R5 windows off the centre band
cmd("sketch.create", plane="XY", offset="tr_zb - 1 mm", name="AirWindows")
for sy in (-1, 1):
    y0, y1 = (38, 56) if sy > 0 else (-56, -38)
    cmd("sketch.rectangle.rounded", p0=[-44, y0], p1=[12, y1], radius="5 mm")
cmd("sketch.finish")
cmd("solid.extrude", distance="tr_t + 2 mm", operation="cut", targets=["UpperTray"], name="AirWindowCut")
# spacers: 6 mm round stand-ins (purchased M3 male-female hex spacers) on the tray top at every board hole
for i, (x, y) in enumerate(taps):
    first = i == 0
    cmd("solid.cylinder", name=f"Spacer{i+1}", operation="new" if first else "join", targets=[] if first else ["TraySpacers"],
        **({"body_name": "TraySpacers"} if first else {}), diameter="tr_sp_d", height="tr_sp_h", base=[round(x, 3), round(y, 3), "tr_zt"], axis="Z")
cmd("material.assign", bodies=["UpperTray"], material="Aluminum")
cmd("material.assign", bodies=["TraySpacers"], material="Brass")
cmd("appearance.assign", bodies=["UpperTray"], color="#9a9b98")
cmd("appearance.assign", bodies=["TraySpacers"], color="#b5a642")
meta = {"bodies": ["UpperTray", "TraySpacers"], "mirror_y": False,
        "material": "6061-T6 plate 3/16 in (4.76 mm); TraySpacers: purchased M3 male-female hex spacers, 6 mm, modelled round",
        "process": "laser or waterjet cut, one 2D profile (outline R3, 22 holes, 6 pad windows D16, 2 air windows R5); 18 M3 holes tapped (second operation); nothing else, flat",
        "setups": "Laser/waterjet: one profile normal to Z. Tap: 18 x M3 from the top. No machining, no bends, no undercuts.",
        "notes": [
            f"One lift-out tray, 18 M3 x 6 mm board spacers. Four M4 x 70 ISO 4762 bolts through 62.3 mm sleeves (OD 7, ID 4.5) into the deck at {TRAY_POSTS}. Their heads are accessible from above with the cover removed.",
            "The rear posts carry the band through the widened cross-arm shoulder. The front posts carry the band through two ears between breakout cable lanes. The cross arm reaches Y ±71; the front bolt lands reach Y ±75.",
            "Lift-out: remove the cover, unplug every plug and link cable of the upper boards, remove four M4 bolts, lift the tray with its three boards straight up (+Z).",
        ]}
write_json(INSTALL / "upper_tray.json", {"meta": meta, "commands": C})
print(len(C), "commands")
