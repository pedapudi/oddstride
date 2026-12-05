#!/usr/bin/env python3
"""Roll sweeps from 0 to +-RANGE (outward-positive, kit convention) for each job of poses.json.
  sweep.py ASM_DIR OUT.json [--legs=FL,RL] [--fr] [--range=75] [--workers=12] [--only=id,id] [--step=1.5]
For each job the whole robot is set to the job's pose (all legs, kit values), the studied leg's roll is
put to 0 and swept both ways: (1) against Body + its own roll-fixed group, (2) against the other three
legs' moving groups. Roll joint limits are widened to +-90 first."""
import json, subprocess, pathlib, sys, time
from concurrent.futures import ThreadPoolExecutor
ROOT = pathlib.Path(__file__).resolve().parents[2]
SC = str(ROOT / "bin" / "sc")
HERE = pathlib.Path(__file__).parent
asm = pathlib.Path(sys.argv[1]); out = pathlib.Path(sys.argv[2])
arg = {a.split("=")[0]: a.split("=")[1] for a in sys.argv[3:] if "=" in a}
RNG = float(arg.get("--range", 75)); W = int(arg.get("--workers", 12)); STEP = float(arg.get("--step", 1.5))
only = set(arg["--only"].split(",")) if "--only" in arg else None
SIDE = {"FL": 1, "FR": -1, "RL": 1, "RR": -1}
MIR = {"FL": "FR", "FR": "FL", "RL": "RR", "RR": "RL"}
MOV = ("carrier", "thigh", "crank", "rod", "shin")
jobs0 = json.loads((HERE / "poses.json").read_text())
jobs = []
for j in jobs0:
    if only and j["id"] not in only:
        continue
    leg = "FL" if j["cls"] == "front" else "RL"
    jobs.append(dict(j, leg=leg))
    if "--fr" in sys.argv and j["id"] in ("fe", "fd", "fc", "fa05", "re", "rd"):
        k = dict(j, leg=MIR[leg], pose={MIR[a]: v for a, v in j["pose"].items()}, id=j["id"] + "-R")
        jobs.append(k)


def script(job):
    leg = job["leg"]; s = SIDE[leg]
    c = [{"command": "joint.limits", "params": {"joint": f"{L}_roll", "min": -90, "max": 90}} for L in SIDE]
    for L in SIDE:
        r, h, k = job["pose"][L]
        c += [{"command": "joint.drive", "params": {"joint": f"{L}_knee", "value": k}},
              {"command": "joint.drive", "params": {"joint": f"{L}_hip", "value": h}},
              {"command": "joint.drive", "params": {"joint": f"{L}_roll", "value": 0 if L == leg else s * 0 + SIDE[L] * r}}]
    occ = [f"{leg}_{m}" for m in MOV]
    others = [f"{L}_{m}" for L in SIDE if L != leg for m in MOV]
    for d in (1, -1):
        c.append({"command": "joint.sweep", "params": {"joint": f"{leg}_roll", "from": 0, "to": s * d * RNG, "step": STEP,
                  "occurrences": occ, "against": ["Body", f"{leg}_rollfixed"], "report_gaps": True, "budget_s": 900}})
    for d in (1, -1):
        c.append({"command": "joint.sweep", "params": {"joint": f"{leg}_roll", "from": 0, "to": s * d * RNG, "step": STEP,
                  "occurrences": occ, "against": others, "budget_s": 900}})
    return c


def summarize(r, s):
    sb = r.get("stopped_by"); at = r.get("stopped_at")
    o = {"to": s * r["to"], "stopped_at": None if at is None else round(s * at, 2), "budget": r.get("budget_ran_out")}
    if isinstance(sb, dict):
        o["by"] = [sb["a"], sb["b"], [x["path"][-1] for x in (sb["a_part"], sb["b_part"])]]
        o["at"] = [round(x, 1) for x in sb["at"]]
    else:
        o["by"] = sb
    if r.get("min_gap"):
        o["min_gap"] = {k: [round(v["mm"], 2), v["to"], round(s * v["at_value"], 1)] for k, v in r["min_gap"].items()
                        if not k.startswith(("FL_rollfixed", "FR_rollfixed", "RL_rollfixed", "RR_rollfixed"))}
    return o


def work(i):
    chunk = jobs[i::W]
    rows = []
    for job in chunk:
        f = HERE / f"_job-{job['id']}-{job['leg']}.json"
        t = time.time()
        r = subprocess.run([SC, "run", "-", "--in", str(asm), "--results", "--quiet", "--json-out", str(f)],
                           input=json.dumps({"commands": script(job)}), text=True, capture_output=True)
        try:
            d = json.loads(f.read_text()); f.unlink()
        except Exception:
            rows.append(dict(job, error=r.stderr[-500:])); continue
        res = d["results"] if isinstance(d, dict) else d
        s = SIDE[job["leg"]]
        sw = [x for x in res if "stopped_at" in x and "samples" in x]
        if len(sw) < 4:
            rows.append(dict(job, error=(d.get("error") if isinstance(d, dict) else None) or r.stderr[-500:])); continue
        rows.append({k: job[k] for k in ("id", "leg", "cls", "group", "hip", "knee", "roll_used", "src")} |
                    {"body_out": summarize(sw[0], s), "body_in": summarize(sw[1], s),
                     "legs_out": summarize(sw[2], s), "legs_in": summarize(sw[3], s), "s": round(time.time() - t, 1)})
    return rows


t = time.time()
with ThreadPoolExecutor(W) as ex:
    rows = [r for rs in ex.map(work, range(W)) for r in rs]
ver = subprocess.run([SC, "--version"], capture_output=True, text=True).stdout.strip()
json.dump({"solidcraft_version": ver, "assembly": str(asm), "range": RNG, "step": STEP, "wall_s": round(time.time() - t, 1), "rows": rows},
          open(out, "w"), indent=1)
print(len(rows), "jobs", round(time.time() - t, 1), "s")
