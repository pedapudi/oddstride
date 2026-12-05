#!/usr/bin/env python3
"""Build part scripts like build.py, but into scratch/sculpt_leg/wip/ (no shared build/ outputs).
usage: wip_build.py partsdir name [name...]"""
import sys, json, pathlib, time
from concurrent.futures import ThreadPoolExecutor
ROOT = pathlib.Path("/home/sunil/git/oddstride/tinfox/solidcraft")
sys.path.insert(0, str(ROOT))
import build as B
OUT = pathlib.Path(__file__).parent / "wip"; OUT.mkdir(exist_ok=True)
def one(args):
    src_dir, name = args
    src = json.loads((pathlib.Path(src_dir) / f"{name}.json").read_text()); meta = src["meta"]
    variants = [("", [])]
    if meta.get("mirror_y"):
        bodies = meta["bodies"]; left = [f"{b}_L" for b in bodies]
        variants.append(("_R", [{"command": "body.rename", "params": {"body": b, "name": l}} for b, l in zip(bodies, left)]
            + [{"command": "solid.mirror", "params": {"bodies": left, "plane": "XZ", "name": "RightHand"}},
               {"command": "solid.remove", "params": {"bodies": left, "name": "RemoveLeftHand"}}]
            + [{"command": "body.rename", "params": {"body": f"{l} (2)", "name": b}} for b, l in zip(bodies, left)]))
    res = []
    for sfx, tail in variants:
        r, dt = B.run_script(B.shared_params() + src["commands"] + tail, save=OUT / f"{name}{sfx}.sc")
        res.append(f"{name}{sfx}: {'ok' if r.returncode == 0 else 'FAILED'} {dt:.1f} s" + ("" if r.returncode == 0 else "\n" + r.stderr[-1500:]))
    return "\n".join(res)
if __name__ == "__main__":
    d = sys.argv[1]
    with ThreadPoolExecutor(6) as ex:
        for s in ex.map(one, [(d, n) for n in sys.argv[2:]]): print(s)
