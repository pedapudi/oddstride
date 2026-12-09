#!/usr/bin/env python3
"""One-time rewrite of parts/carrier.json (the carrier the A, B, E and E_FLAT frames insert) for the RS06 hip.

parts/carrier.json was left at its RS02-era form when the RS06 default landed (commit 0927524): the RS06
changes went into parts/chassis_d_carrier.json only (frame D). With RS06 parameters its NeckBlend (R10 at a
fixed pick) no longer fits: the RS06 cup (R48.75) leaves 6.7 mm of exposed neck between the O56 shoulder
face (x -55.45) and the barrel (x -48.75), and the fixed pick x -43.281 sat on the RS02 barrel (R44).
Its flange, stator pattern (9 x on r 36.5), journal clocking and stop fingers were also RS02 values.

The new carrier.json takes the parametric RS06 construction of chassis_d_carrier (stator-face seating,
hip_m_n stator pattern, carrier_os_a clocking, troughs, barrel_r stop fingers, the guarded saddle blend)
without the frame-D extras (the eccentric window belt and the four hard-coded RS02 port cuts).
The saddle-blend pick is the exact point of the neck/barrel edge at y = -ca_neck_r, z = 0 (the barrel
profile there is the rho 0.5 conic, a parabola) instead of a fixed offset.
The two U lead windows move from 135/225 deg (the RS02 socket clock) to the RS06 socket directions,
+z and -z (assemble.py clocks the hip motor's first socket to 90 deg; RS06 sockets face +-canonical y,
y = hip_out_y - hip_m_port_z = -36.9). The plug mates radially and stands beyond the R44.35 bore, so
the window must be open at the back rim for the motor to enter with its plugs on and for a puller.
The old recipe is kept at parts/superseded/carrier.pre-rs06default.json.
"""
import copy, json, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
src = json.loads((ROOT / "parts/chassis_d_carrier.json").read_text())
cmds = copy.deepcopy(src["commands"])

names = [c["params"].get("name") for c in cmds]
# drop the frame-D window belt (sketch + revolve) and the RS02 port cuts (everything after appearance.assign)
belt0 = next(i for i, c in enumerate(cmds) if c["command"] == "sketch.create" and c["params"].get("name") == "WindowBeltSection")
belt1 = names.index("WindowBeltAllowance")
cmds = cmds[:belt0] + cmds[belt1 + 1:]
app = next(i for i, c in enumerate(cmds) if c["command"] == "appearance.assign")
cmds = cmds[:app + 1]


def P(name, expr, comment):
    return {"command": "parameters.add", "params": {"name": name, "expression": expr, "comment": comment}}


# exact saddle-blend pick: the cup barrel between (ca_e_r, ca_e_y) and (cup_r_out, ca_fl_y1) is a parabola
# with control point (cup_r_out, ca_a_y); solve y(t) = -ca_neck_r, then r(t)
pick = [
    P("ca_qa", "ca_e_y - 2*ca_a_y + ca_fl_y1", "barrel parabola y(t) = ca_e_y + ca_qb t + ca_qa t^2"),
    P("ca_qb", "2*(ca_a_y - ca_e_y)", ""),
    P("ca_pt", "(-ca_qb + sqrt(ca_qb^2 - 4*ca_qa*(ca_e_y + ca_neck_r)))/(2*ca_qa)", "parameter t where the barrel is at y = -ca_neck_r"),
    P("ca_pr", "cup_r_out - (1 - ca_pt)^2*(cup_r_out - ca_e_r)", "barrel radius at y = -ca_neck_r: the saddle-blend pick (neck/barrel edge at z = 0)"),
]
first_sketch = next(i for i, c in enumerate(cmds) if c["command"] != "parameters.add")
cmds = cmds[:first_sketch] + pick + cmds[first_sketch:]
for c in cmds:
    if c["params"].get("name") == "NeckBlend":
        c["params"]["edges"] = [["-ca_pr", "-ca_neck_r", 0.0]]
    if c["params"].get("name") == "ca_win_d":
        c["params"]["comment"] = ("lead window depth from the back rim; RS06 socket centre is 6.4 above the rim and the "
                                  "plug with puller jaws needs 4.0 above it (10.4 < 14)")
    if c["params"].get("name") == "ca_win_hw":
        c["params"]["comment"] = "lead window half width (RS06 plug with two 1.5 puller jaws and 0.6 clearance: 9.9)"
    if c["command"] == "sketch.create" and c["params"].get("name") == "LeadWindowTopSk":
        c["params"]["plane"] = {"origin": [0, 0, 60], "x_dir": [-1, 0, 0], "y_dir": [0, 1, 0]}     # normal -z
    if c["command"] == "sketch.create" and c["params"].get("name") == "LeadWindowBottomSk":
        c["params"]["plane"] = {"origin": [0, 0, -60], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]}     # normal +z

meta = {
    "bodies": ["Carrier"],
    "mirror_y": False,
    "material": "6061-T6",
    "process": "CNC, 3+2 axis (crowned cup and saddle blend by ball end mill)",
    "setups": ("-X: journal OD and 0.5 chamfer, O56 shoulder face, six 3-sided journal pockets R3 and O12 centre bore "
               "(14 deep), 6 x O4.5 drills, O8.5 counterbores through the -x cup wall. +X: key window (R6 corners) in "
               "the +x wall; two O5 key bores. +Y: flange face and the flat turn at the flange plane, O58 flange hole, "
               "hip_m_n x M3 drill + O6.5 x 3.4 counterbore, the two O8.5 troughs at +-carrier_tr_a. -Y: cup bore, "
               "rim round, inside of the flange. +Z and -Z: the two U lead windows R4 at the RS06 sockets (straight "
               "end mill along Z), crowned outer wall and the saddle blend (ball end mill, 3D contour), stop-finger "
               "flanks and landing faces (side of an end mill along X in the -X and +X setups)."),
    "notes": [
        "RS06 hip (2026-12-09): construction of chassis_d_carrier without the frame-D window belt and RS02 port cuts; "
        "lead windows at the RS06 sockets (+-z); saddle blend R = min(10, exposed neck - 1) with an exact pick. "
        "Written by scratch/legs_cnc/carrier_rs06.py; the RS02-era recipe is parts/superseded/carrier.pre-rs06default.json."
    ],
}
(ROOT / "parts/carrier.json").write_text(json.dumps({"meta": meta, "commands": cmds}, indent=1) + "\n")
print(len(cmds), "commands")
