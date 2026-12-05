#!/usr/bin/env python3
"""Insert foot + shin_inner + shin_outer in place, static interference, save assembly, render."""
import json, subprocess, pathlib, sys
R = pathlib.Path(__file__).resolve().parents[2]
SC = str(R / "bin/sc")
side = sys.argv[1] if len(sys.argv) > 1 else ""
cmds = [{"command": "component.insert_design", "params": {"path": str(R / f"build/{p}{side}.sc"), "name": n}}
        for p, n in [("shin_inner", "ShinInner"), ("shin_outer", "ShinOuter"), ("foot", "Foot")]]
cmds.append({"command": "inspect.interference", "params": {}})
r = subprocess.run([SC, "run", "-", "--save", str(R / f"scratch/foot/asm{side}.sc")], input=json.dumps({"commands": cmds}), capture_output=True, text=True)
print(r.stdout[-3500:], r.stderr[-1500:])
