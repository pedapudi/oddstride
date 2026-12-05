#!/usr/bin/env python3
"""Hip sweeps of the thigh, crank, rod and shin against the leg's own carrier (lug clearance), for FL and RL
(and FR), at three knee angles, both directions from hip 0.  hip_lug.py ASM OUT"""
import json, subprocess, pathlib, sys
from concurrent.futures import ThreadPoolExecutor
ROOT = pathlib.Path(__file__).resolve().parents[2]; SC = str(ROOT / "bin" / "sc")
asm, out = sys.argv[1], sys.argv[2]
LIM = {"FL": (-90, 200), "FR": (-90, 200), "RL": (-30, 260), "RR": (-30, 260)}
jobs = [(L, k, d) for L in ("FL", "RL", "FR") for k in (-60, -100, -150) for d in (0, 1)]
def work(j):
    L, k, d = j
    lo, hi = LIM[L]
    c = [{"command": "joint.limits", "params": {"joint": f"{L}_hip", "min": -180, "max": 280}},
         {"command": "joint.drive", "params": {"joint": f"{L}_knee", "value": k}},
         {"command": "joint.drive", "params": {"joint": f"{L}_hip", "value": 0}},
         {"command": "joint.sweep", "params": {"joint": f"{L}_hip", "from": 0, "to": (lo - 20) if d == 0 else (hi + 20), "step": 2,
          "occurrences": [f"{L}_{m}" for m in ("thigh", "crank", "rod", "shin")], "against": [f"{L}_carrier"], "report_gaps": True, "budget_s": 900}}]
    f = ROOT / "scratch" / "roll_range" / f"_hip-{L}{k}{d}.json"
    subprocess.run([SC, "run", "-", "--in", asm, "--results", "--quiet", "--json-out", str(f)], input=json.dumps({"commands": c}), text=True, capture_output=True)
    dd = json.loads(f.read_text()); f.unlink()
    r = (dd if isinstance(dd, list) else dd["results"])[-1]
    sb = r.get("stopped_by")
    return {"leg": L, "knee": k, "to": r["to"], "stopped_at": r.get("stopped_at"), "budget": r.get("budget_ran_out"),
            "by": [sb["a"], sb["b"], [round(x, 1) for x in sb["at"]]] if isinstance(sb, dict) else sb,
            "touching_at_start": r.get("touching_at_start"),
            "min_gap": {k2: [round(v["mm"], 2), v["to"], round(v["at_value"], 1)] for k2, v in (r.get("min_gap") or {}).items()}}
with ThreadPoolExecutor(6) as ex:
    rows = list(ex.map(work, jobs))
json.dump(rows, open(out, "w"), indent=1)
for r in rows:
    print(r["leg"], r["knee"], "to", r["to"], "stop", r["stopped_at"], r["by"], r["budget"], "carrier gap", r["min_gap"].get(f'{r["leg"]}_carrier:1'), r["touching_at_start"])
