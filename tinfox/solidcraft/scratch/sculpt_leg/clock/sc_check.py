#!/usr/bin/env python3
"""SolidCraft check: D7 x 22 radial stubs from the knee-motor connectors (y 18.2, r 38 -> 60) for clockings phi,
turned into the carrier frame by the hip angle, against the real Carrier, RollRetainer and RollHousing bodies
(leg frame, roll 0: roll turns carrier and stubs together, the retainer is round about X)."""
import json, math, subprocess, sys, pathlib
ROOT = pathlib.Path("/home/sunil/git/oddstride/tinfox/solidcraft"); SC = str(ROOT / "bin/sc"); H = pathlib.Path(__file__).parent
HIPS = (60, 80, -20, 0)
def run(phi):
    cmds = [{"command": "component.insert_design", "params": {"path": str(ROOT / f"build/{p}.sc")}} for p in ("carrier", "roll_retainer", "roll_housing")]
    names = []
    for a0 in (-45, 135):
        for h in HIPS:
            al = math.radians(a0 - phi - h)
            n = f"Stub_{a0}_{h}"; names.append(n)
            cmds.append({"command": "solid.cylinder", "params": {"diameter": 7, "height": float(__import__("os").environ.get("STUB_L", 22)), "axis": [math.cos(al), 0, math.sin(al)],
                         "base": [38 * math.cos(al), 18.2, 38 * math.sin(al)], "operation": "new", "body_name": n}})
    cmds.append({"command": "inspect.clearance", "params": {"bodies": names, "against": ["Carrier", "RollRetainer", "RollHousing"], "nearest": 1}})
    js = H / f"chk_{phi}.json"; js.write_text(json.dumps({"commands": cmds}))
    r = subprocess.run([SC, "run", str(js), "--quiet", "--results", "--json-out", "/dev/stdout"], capture_output=True, text=True)
    d = json.loads(r.stdout); d = d if isinstance(d, list) else d["results"]; c = d[-1]
    out = [(n, v[0]["body"], round(v[0]["distance_mm"], 2)) for n, v in c["nearest"].items()]
    return min(x[2] for x in out), out, c["overlaps"]
for phi in map(int, sys.argv[1:]):
    m, out, ov = run(phi)
    print(f"phi {phi}: min {m} mm; overlaps {[(o.get('a'), o.get('b'), round(o.get('volume_mm3', 0), 1)) for o in ov]}")
    for x in sorted(out, key=lambda t: t[2])[:4]: print("   ", x)
