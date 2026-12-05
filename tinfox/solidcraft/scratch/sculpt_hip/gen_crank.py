#!/usr/bin/env python3
"""Softened input crank: the phase 1 crank (scratch/small/gen_crank.py, copied to input_crank_phase1.json)
with the bridge-side corners rounded in the sketches (one R6 end round and one R4 heel round shared by the
inner cheek, bridge and outer cheek), an R3 arm-to-hub blend and R1.2 face rounds.
Writes parts/input_crank<suffix>.json.  Crank-local (u radial along crank_phase, v tangent)."""
import json, math, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
SUFFIX = sys.argv[1] if len(sys.argv) > 1 else ""
base = json.load(open(ROOT / "scratch" / "sculpt_hip" / "input_crank_phase1.json"))
ph = math.radians(78)
def X(u, v): return f"({u})*cos(crank_phase) - ({v})*sin(crank_phase)"
def Y(u, v): return f"-(({u})*sin(crank_phase) + ({v})*cos(crank_phase))"   # XZ sketch y = -z
def pt(u, v): return [X(u, v), Y(u, v)]
def leg(u, v, y):
    return [round(u * math.cos(ph) - v * math.sin(ph), 4), y, round(u * math.sin(ph) + v * math.cos(ph), 4)]
C = lambda cmd, **p: {"command": cmd, "params": p}
out = []
cmds = base["commands"]
k = 0
while k < len(cmds):
    c = cmds[k]
    nm = c["params"].get("name")
    if c["command"] == "parameters.add" and nm == "cr_wall_out":
        out.append(c)
        out += [C("parameters.add", name="cr_end_r", expression="10 mm", comment="bridge-side end round (inner cheek, bridge, outer cheek): keeps the crank inside r 36.05 about the motor axis"),
                C("parameters.add", name="cr_heel_r", expression="4 mm", comment="bridge-side heel round (bridge, outer cheek)"),
                C("parameters.add", name="cr_blend_r", expression="3 mm", comment="arm underside into the hub"),
                C("parameters.add", name="cr_edge_r", expression="1.2 mm", comment="face outline rounds")]
    elif c["command"] == "sketch.create" and nm in ("InnerOutlineSk", "OuterTabSk"):
        out += [c, cmds[k + 1]]                      # the closed polyline
        if nm == "InnerOutlineSk":                   # corner (tab_b, wall_out) is the end of l1
            out.append(C("sketch.fillet", points=["l1.end"], radius="cr_end_r"))
        else:                                        # tab: l1.end = (tab_b, wall_out), l4.end = (tab_a, wall_out)
            out.append(C("sketch.fillet", points=["l1.end"], radius="cr_end_r"))
            out.append(C("sketch.fillet", points=["l4.end"], radius="cr_heel_r"))
        k += 2
        continue
    elif c["command"] == "sketch.create" and nm == "BridgeSk":
        # bridge: v from wall_out to wall_in, both u-ends cut by the end and heel round circles
        cu_e, cv_e = "cr_tab_b - cr_end_r", "cr_wall_out + cr_end_r"
        cu_h, cv_h = "cr_tab_a + cr_heel_r", "cr_wall_out + cr_heel_r"
        out += [c,
                C("sketch.point", point=pt(cu_h, "cr_wall_out")),                                                    # p1
                C("sketch.point", point=pt(cu_e, "cr_wall_out")),                                                    # p2
                C("sketch.point", point=pt(f"{cu_e} + sqrt(cr_end_r^2 - (cr_wall_in - ({cv_e}))^2)", "cr_wall_in")),  # p3
                C("sketch.point", point=pt(f"{cu_h} - sqrt(cr_heel_r^2 - (cr_wall_in - ({cv_h}))^2)", "cr_wall_in")),  # p4
                C("sketch.point", point=pt(cu_e, cv_e)),                                                             # p5
                C("sketch.point", point=pt(cu_h, cv_h)),                                                             # p6
                C("sketch.line", points=["p1", "p2"]),
                C("sketch.arc.center_point", center="p5", start="p2", end="p3", clockwise=True),
                C("sketch.line", points=["p3", "p4"]),
                C("sketch.arc.center_point", center="p6", start="p4", end="p1", clockwise=True),
                C("sketch.finish")]
        k += 3          # skip the original polyline and finish
        continue
    elif nm == "PinBore":
        out += [C("solid.fillet", edges=[leg(18.0, 0.0, 63.7)], radius="cr_blend_r", name="ArmBlend"),
                C("solid.fillet", edges=[leg(36.0, 0.0, 82.3)], radius="cr_edge_r", name="OuterFaceRound"),
                C("solid.fillet", edges=[[18.0, 57.4, 0.0]], radius="cr_edge_r", name="HubEdgeRound"),
                c]
    else:
        out.append(c)
    k += 1
meta = dict(base["meta"])
meta["setups"] = base["meta"]["setups"] + (" Rounds: the R10 end and R4 heel rounds on the bridge side are part of the "
    "outlines (side milling from +Y and -Y with the contours); R3 arm-to-hub blend under the arm (ball end mill from -Y); "
    "R1.2 rounds on the outer seat face outline (+Y) and the hub face rim (-Y) with a corner-rounding cutter.")
(ROOT / "parts" / f"input_crank{SUFFIX}.json").write_text(json.dumps({"meta": meta, "commands": out}, indent=1) + "\n")
print("written", SUFFIX)
