#!/usr/bin/env python3
"""Motion and interference checks on the single-leg assembly (build/asm/leg.sc).
Writes checks/leg_motion-results.json and prints a summary. Run: checks/leg_motion.py"""
import json, subprocess, pathlib, time
ROOT = pathlib.Path(__file__).resolve().parent.parent
SC = str(ROOT / "bin" / "sc")
L = "FL"
occ = [f"{L}_{n}" for n in ("rollfixed", "carrier", "thigh", "crank", "rod", "shin")]
cmds = [
 {"command": "motion.study", "params": {"name": "KneeSweep", "steps": 54, "keys": [
     {"joint": f"{L}_hip", "points": [[0, 30], [54, 30]]}, {"joint": f"{L}_knee", "points": [[0, -48], [54, -156]]}]}},
 {"command": "motion.interference", "params": {"study": "KneeSweep", "budget_s": 400}},
 {"command": "motion.study", "params": {"name": "HipSweep", "steps": 58, "keys": [
     {"joint": f"{L}_knee", "points": [[0, -130], [58, -130]]}, {"joint": f"{L}_hip", "points": [[0, -90], [58, 200]]}]}},
 {"command": "motion.interference", "params": {"study": "HipSweep", "budget_s": 400}},
 {"command": "motion.study", "params": {"name": "RollSweep", "steps": 40, "keys": [
     {"joint": f"{L}_hip", "points": [[0, 30], [40, 30]]}, {"joint": f"{L}_knee", "points": [[0, -60], [40, -60]]},
     {"joint": f"{L}_roll", "points": [[0, -60], [40, 60]]}]}},
 {"command": "motion.interference", "params": {"study": "RollSweep", "budget_s": 400}},
 {"command": "joint.sweep", "params": {"joint": f"{L}_roll", "from": 0, "to": 60, "step": 2,
     "occurrences": [f"{L}_thigh", f"{L}_shin", f"{L}_carrier"], "against": ["Frame"], "report_gaps": True}},
 {"command": "joint.sweep", "params": {"joint": f"{L}_roll", "from": 0, "to": -60, "step": 2,
     "occurrences": [f"{L}_thigh", f"{L}_shin", f"{L}_carrier"], "against": ["Frame"], "report_gaps": True}},
]
script = ROOT / "checks" / "leg_motion.json"
script.write_text(json.dumps({"commands": cmds}, indent=1))
out = ROOT / "checks" / "leg_motion-results.json"
t = time.time()
r = subprocess.run([SC, "run", str(script), "--in", str(ROOT / ("build/asm_lite" + ("_" + __import__("os").environ["TINFOX_ASM_TAG"] if __import__("os").environ.get("TINFOX_ASM_TAG") else "") + "/leg.sc")), "--results", "--timings", "--quiet",
                    "--json-out", str(out)], capture_output=True, text=True)
print("exit", r.returncode, f"{time.time()-t:.1f} s", r.stderr[-800:])
d = json.loads(out.read_text())
ver = subprocess.run([SC, "--version"], capture_output=True, text=True).stdout.strip()
d["solidcraft_version"] = ver
out.write_text(json.dumps(d, indent=1))
res = d["results"]
tm = {t["index"]: t["ms"] for t in d.get("timings", [])}
for i, (c, x) in enumerate(zip(cmds, res)):
    if c["command"] == "motion.interference":
        print(c["params"]["study"], "clear" if x["clear"] else "COLLISIONS", f"{tm.get(i,0)/1000:.1f} s", "pairs", x["pairs"], "samples", x["samples"])
        for col in x["collisions"]:
            print("   ", col["a"], col["b"], "steps", col["steps"], "depth", col["depth_mm"], "vol", col["volume_mm3"], col.get("not_measured") or "")
    if c["command"] == "joint.sweep":
        print("roll sweep to", c["params"]["to"], "stopped_at", x.get("stopped_at"), "by", x.get("stopped_by"), f"{tm.get(i,0)/1000:.1f} s")
        mg = x.get("min_gap", {})
        for k, v in mg.items():
            print("    min gap", k, round(v["mm"], 2), "to", v["to"], "at", round(v["at_value"], 1))
