#!/usr/bin/env python3
"""Run a part-style command list with the shared parameters prepended. usage: runprobe.py probe.json [save.sc]"""
import json, subprocess, sys, time, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
p = json.loads((ROOT / "params.json").read_text())
pre = [{"command": "parameters.add", "params": {"name": k, "expression": v}} for k, v in p.items() if not k.startswith("_")]
cmds = pre + json.load(open(sys.argv[1]))["commands"]
args = [str(ROOT / "bin" / "sc"), "run", "-", "--quiet", "--json-out", "/dev/null"]
if len(sys.argv) > 2: args += ["--save", sys.argv[2]]
t = time.time()
r = subprocess.run(args, input=json.dumps({"commands": cmds}), text=True, capture_output=True)
err = [l for l in (r.stderr + r.stdout).splitlines() if "error" in l.lower()]
print(f"{pathlib.Path(sys.argv[1]).name}: rc={r.returncode} {time.time()-t:.1f}s {err[0][:300] if err else ''}")
