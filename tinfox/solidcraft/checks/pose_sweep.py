#!/usr/bin/env python3
"""Whole-robot pose sweep: the 698 working poses used by the Fusion checks (stand, walk, trot,
turn, stairs, curb transfer, lie and rise, sit, self-right; read-only from the Fusion kit's
joint_range.json) are applied to the SolidCraft robot and each pose is checked for solid
interference between all bodies.

  checks/pose_sweep.py [--frame=A|B] [--every=N] [--workers=8] [--near=MM]

Uses the lite assembly (no bearings/sleeves: their line-to-line fits are not collisions).
--near also lists pairs of different links closer than MM (slower). Results:
checks/pose_sweep-<frame>-results.json."""
import json, subprocess, pathlib, sys, time, os
from concurrent.futures import ThreadPoolExecutor
ROOT = pathlib.Path(__file__).resolve().parent.parent
SC = str(ROOT / "bin" / "sc")
arg = {a.split("=")[0]: a.split("=")[1] for a in sys.argv[1:] if "=" in a}
FRAME = arg.get("--frame", "B").upper(); EVERY = int(arg.get("--every", 1)); WORKERS = int(arg.get("--workers", 8))
NEAR = float(arg.get("--near", 0))
TAG = os.environ.get("TINFOX_ASM_TAG", "")
asm = ROOT / "build" / ("asm_lite" + ("" if FRAME == "B" else f"_{FRAME}") + (f"_{TAG}" if TAG else "")) / "tinfox.sc"
KIT = ROOT.parent / "proposals/sculpted/model/fusion_native/kit/data/joint_range.json"
poses = json.loads(KIT.read_text())["poses"][::EVERY]
LEGS = {"FL": 1, "FR": -1, "RL": 1, "RR": -1}   # kit: positive roll splays outward; our roll joints are all about +X


def script(chunk):
    c = []
    for p in chunk:
        for leg, s in LEGS.items():
            r, h, k = p["joints_deg"][leg]
            c += [{"command": "joint.drive", "params": {"joint": f"{leg}_knee", "value": k}},
                  {"command": "joint.drive", "params": {"joint": f"{leg}_hip", "value": h}},
                  {"command": "joint.drive", "params": {"joint": f"{leg}_roll", "value": s * r}}]
        c.append({"command": "inspect.interference", "params": {"budget_s": 120}})
        if NEAR:
            c.append({"command": "inspect.clearance", "params": {"clearance": NEAR, "skip_within": "occurrence"}})
    return c


def work(i):
    chunk = poses[i::WORKERS]
    out = ROOT / "scratch" / f"pose_sweep-{FRAME}-{TAG}-{i}.json"
    r = subprocess.run([SC, "run", "-", "--in", str(asm), "--results", "--quiet", "--json-out", str(out)],
                       input=json.dumps({"commands": script(chunk)}), text=True, capture_output=True)
    d = json.loads(out.read_text()); out.unlink()
    res = d["results"] if isinstance(d, dict) else d
    rows, it = [], iter(res)
    per = 12 + 1 + (1 if NEAR else 0)
    for n, p in enumerate(chunk):
        blk = res[n * per:(n + 1) * per]
        if len(blk) < per:
            rows.append({"pose": p, "error": (d.get("error") if isinstance(d, dict) else None) or r.stderr[-300:]}); break
        clamped = [b["values"][0]["value"] for b in blk[:12]]
        req = [v for leg, s in LEGS.items() for v in (p["joints_deg"][leg][2], p["joints_deg"][leg][1], s * p["joints_deg"][leg][0])]
        inter = blk[12]
        row = {"motion": p["motion"], "phase": p["phase"], "joints_deg": p["joints_deg"],
               "not_reached": [round(a - b, 3) for a, b in zip(clamped, req) if abs(a - b) > 1e-3],
               "interferences": [{"a": x["a"], "b": x["b"], "a_in": x["a_part"]["path"][-1], "b_in": x["b_part"]["path"][-1],
                                  "volume_mm3": round(x["volume_mm3"], 2)} for x in inter["interferences"]],
               "unchecked": len(inter["unchecked"])}
        if NEAR:
            row["near"] = [{"a": x["a"], "b": x["b"], "mm": round(x["distance_mm"], 2)} for x in blk[13].get("near", []) if x["distance_mm"] > 1e-6]
        rows.append(row)
    return rows


t = time.time()
with ThreadPoolExecutor(WORKERS) as ex:
    rows = [r for rs in ex.map(work, range(WORKERS)) for r in rs]
ver = subprocess.run([SC, "--version"], capture_output=True, text=True).stdout.strip()
bad = [r for r in rows if r.get("interferences") or r.get("error") or r.get("not_reached") or r.get("unchecked")]
summary = {"solidcraft_version": ver, "frame": FRAME, "assembly": str(asm.relative_to(ROOT)), "poses": len(rows),
           "poses_with_findings": len(bad), "wall_seconds": round(time.time() - t, 1), "rows": rows}
(ROOT / "checks" / f"pose_sweep-{FRAME}{'-' + TAG if TAG else ''}-results.json").write_text(json.dumps(summary, indent=1))
print(f"frame {FRAME}: {len(rows)} poses, {len(bad)} with findings, {summary['wall_seconds']} s")
from collections import Counter
cnt = Counter((x["a_in"], x["a"], x["b_in"], x["b"]) for r in rows for x in r.get("interferences", []))
for k, v in cnt.most_common(15):
    print("  ", v, "poses:", k)
nr = [r for r in rows if r.get("not_reached")]
if nr:
    print("  joint targets clamped or blocked in", len(nr), "poses, e.g.", nr[0]["motion"], nr[0]["joints_deg"], nr[0]["not_reached"])
