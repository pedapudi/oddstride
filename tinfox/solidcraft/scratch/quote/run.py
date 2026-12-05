#!/usr/bin/env python3
"""Run a part script (shared params + part commands + optional tail) into scratch/quote/. Never touches build/."""
import json, subprocess, sys, pathlib
ROOT = pathlib.Path("/home/sunil/git/oddstride/tinfox/solidcraft")
Q = ROOT/"scratch/quote"
def run(name, tail, save, results="results"):
    src = json.loads((ROOT/f"parts/{name}.json").read_text())
    p = json.loads((ROOT/"params.json").read_text())
    pre = [{"command":"parameters.add","params":{"name":k,"expression":v}} for k,v in p.items() if not k.startswith("_")]
    cmds = pre + src["commands"] + tail
    r = subprocess.run([str(ROOT/"bin/sc"),"run","-","--quiet","--results","--json-out",str(Q/f"{name}.res.json"),"--save",str(Q/f"{save}.sc")],
                       input=json.dumps({"commands":cmds}),text=True,capture_output=True)
    print(name, r.returncode, r.stderr[-1500:])
if __name__=="__main__":
    spec = json.loads(sys.argv[1]); run(spec["name"], spec.get("tail",[]), spec.get("save",spec["name"]))
