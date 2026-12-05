#!/usr/bin/env python3
"""Volume after each solid feature of a part script (prefix replays)."""
import json, subprocess, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from build import shared_params
part = json.loads((ROOT / sys.argv[1]).read_text())
cmds = part["commands"]
feat = [i for i, c in enumerate(cmds) if c["command"].startswith("solid.") or c["command"] == "solid.revolve"]
prev = 0.0
tmp = ROOT / "scratch/shin/_prefix.json"
for i in feat:
    tmp.write_text(json.dumps({"commands": shared_params() + cmds[:i + 1]}))
    r = subprocess.run([str(ROOT / "bin/sc"), "eval", str(tmp), "--quiet", "--json-out", "/dev/stdout"],
                       capture_output=True, text=True)
    d = json.loads(r.stdout)
    v = d["total"]["volume_mm3"]
    print(f'{cmds[i]["params"].get("name"):16s} vol {v:10.1f}  delta {v - prev:9.1f}  faces {sum(b["faces"] for b in d["bodies"])}')
    prev = v
