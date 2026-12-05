#!/usr/bin/env python3
"""Generate parts/head_cradle.json, parts/sensor_fascia.json, parts/lidar_puck.json (phase 2 sculpted head).
Command lists live in h_cradle.py and h_fascia.py next to this file."""
import json, pathlib, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sculpt_top")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lab import C, P
import h_cradle, h_fascia
ROOT = pathlib.Path(__file__).resolve().parents[2]
HH = 63  # ONE-COVER head height (hd_h in h_cradle.py)
cradle = {"meta": {
    "bodies": ["HeadCradle"], "mirror_y": False,
    "material": "PETG-CF (modelled as PLA), printed; ivory #e9e2d0",
    "process": ("FDM, printed inverted: lidar seat face (Z 100) on the bed, the cone narrows away from the bed (12.6 deg, no support), "
                "the 4 mm bore floor needs tree supports inside the bore (pulled out through the open seat bore); other tree supports only under the arm's upper surface between the pedestal and the "
                "drop (X 205..262), which is the visible face that needs sanding. CNC variant from a 160 x 96 x 140 block."),
    "setups": ("+Z: seat face, bore R33 to the foot top, root counterbores 8.5 x 4.4 and 4.5 drills (through the bore), lidar 3.4 drills, "
               "arm and cone upper surfaces with a ball end mill. -Z: lidar head pockets 6.5 (open downward; the front pair rise through "
               "the arm root), foot underside, cone underside and arm underside with a ball end mill. +Y / -Y: arm flanks, R5.5 arm blend "
               "and cone sides with a ball end mill. -X: leg-back counterbores 8.5 to 12 mm from the land, 4.5 drills, cable port 14. "
               "+X: fascia land face. Mould: split on Y = 0, core pulls +Z (bore), -Z (lidar pockets), -X (leg screws, cable port)."),
    "notes": [
        "ONE-COVER BUILD: hd_h = 63 raises the lidar seat (Z 163), cone top, M3 seat and the arm start by the cover increment; the arm keeps its 12 deg run, arc and drop, so its drop leg is 63 longer; fascia land and hips unchanged.",
        "Root: two M4 x 16 ISO 4762 from +Z through the seat bore and 8.5 holes in the 4 mm bore floor into the frame pad at (160, +-28); foot disc R37 trimmed to the pad X 146..175.5; the floor ties the foot into the full cone wall.",
        "Lidar: 4 x M3 x 10 ISO 4762 from below on r41 at 45 deg; 2.5 mm key along the screw axis (front pair: 61 mm clear line under the arm root; rear pair: through the open groove).",
        "Fascia: 2 x M4 x 20 ISO 4762 from the leg back (Y 0, Z +-28, key along -X from behind the leg) into M4 heat-set inserts in the fascia bosses.",
        "Arm: loft of 4 rounded-rectangle sections along a tangent line-arc-line centerline; R5.5 blend into the cone (R6 is the limit next to the cone bottom edge, R8 refused); leg end R3.",
        "Hip-bolt key lines (Y +-15, Z +-25) pass the cradle (>= 2.2 mm) and run through 5 mm ports in the fascia.",
    ]},
    "commands": h_cradle.cradle("all")}
fascia = {"meta": {
    "bodies": ["SensorFascia", "SensorBezel", "CamL", "CamR", "CamCentre"], "mirror_y": False,
    "material": "PETG-CF (modelled as PLA): fascia ivory #e9e2d0, bezel dark #12201f; cameras are stand-ins",
    "process": ("Fascia: FDM with the back rim (X = hd_fx) on the bed, tree supports inside the crown (hidden face, removed through the open back); "
                "2 x M4 heat-set inserts. Bezel: printed on its back with the rib up, supports under the curved plate, or machined."),
    "setups": ("Fascia: -X: cavity (ball end mill, R1 inner corners), bosses, insert holes 5.6 x 10. +X: crowned front (torus, ball end mill), "
               "R4 perimeter round, window profile through. Bezel: +X crowned face, -X back face and rib, camera holes along X."),
    "notes": [
        "Crown: torus, vertical R = (fs_hh^2 + fs_cv^2)/(2 fs_cv) = 66.25 (10 mm crown), horizontal R = 629 (8 mm crown); back plane flat at hd_fx = hip_px + 52.5.",
        "Wall 3 mm (inner cavity is the exact torus offset); perimeter round R4 outside, R1 inside.",
        "Bezel: 3 mm plate 0.2 mm behind the front wall, seen through the window with an even 3 mm deep reveal; its rib stops 0.1 mm off the leg land (foam pad or adhesive).",
    ]},
    "commands": h_fascia.fascia("all")}
lidar = json.loads((ROOT / "scratch/sculpt_top/before_lidar_puck.json").read_text())
lidar["commands"].insert(0, {"command": "parameters.add", "params": {"name": "hd_h", "expression": "%d mm" % HH}})
for c in lidar["commands"]:
    if c["command"] == "parameters.add" and c["params"]["name"] == "hd_lz": c["params"]["expression"] = "100 mm + hd_h"
for name, d in [("head_cradle", cradle), ("sensor_fascia", fascia), ("lidar_puck", lidar)]:
    out = ROOT / "parts" / f"{name}{sys.argv[1] if len(sys.argv) > 1 else ''}.json"
    out.write_text(json.dumps(d, indent=1) + "\n")
    print("wrote", out)
