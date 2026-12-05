#!/usr/bin/env python3
"""Private lite assembly for the roll-range study.
  asm_rr.py TAG CARRIER_PART END_FRAME_PART [--frame=A] [what...]
Builds build/asm_lite[_A]_<TAG>/ groups and tinfox.sc with the given carrier and end-frame parts
substituted (frames/<F>.json is read, not changed)."""
import os, sys, json, pathlib
tag, carrier, endf = sys.argv[1:4]
rest = sys.argv[4:]
frame = [a for a in rest if a.startswith("--frame=")]
what = [a for a in rest if not a.startswith("--")] or ["groups", "tinfox"]
os.environ["TINFOX_ASM_TAG"] = tag
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.argv = ["assemble.py", "--lite"] + frame
import assemble as A
SUB = dict(x.split("=") for x in os.environ.get("RR_SUB", "").split(",") if x)   # e.g. enclosure=rr_enclosure_snap

def group_carrier():
    return [A.insert(carrier, "Carrier"), A.insert("roll_stock"),
            A.insert(A.MOTOR, "HipMotor", A.mat(A.rot("x", -90), (0, 0, 0)))]

def group_body():
    cmds = []
    for e in json.loads((ROOT / "frames" / f"{A.FRAME}.json").read_text())["parts"]:
        m = e.get("matrix")
        if m is None and e.get("rot_z_deg"):
            m = A.mat(A.rot("z", e["rot_z_deg"]))
        part = endf if e["part"] == "end_frame" else SUB.get(e["part"], e["part"])
        cmds.append(A.insert(part, e.get("name") or e["part"], m, reuse=e.get("reuse", False)))
    return cmds

A.GROUPS["carrier_group"] = group_carrier
A.GROUPS["body_group"] = group_body
if "groups" in what:
    A.build_groups()
if "tinfox" in what:
    A.build_tinfox()
print("ASM", A.ASM)
