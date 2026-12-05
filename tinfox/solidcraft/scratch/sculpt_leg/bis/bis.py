import json, subprocess, sys, pathlib
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "/home/sunil/git/oddstride/tinfox/solidcraft"); import build as B
H = pathlib.Path(__file__).parent; SC = "/home/sunil/git/oddstride/tinfox/solidcraft/bin/sc"
src = json.loads((H.parent / "src/thigh_outer.json").read_text())["commands"]
names = [c["params"].get("name") for c in src]
cuts = [n for n in sys.argv[1:]]
def trial(n):
    i = names.index(n) + 1
    sc = H / f"to_{n}.sc"
    r, _ = B.run_script(B.shared_params() + src[:i], save=sc)
    if r.returncode: return f"{n}: build failed {r.stderr[-300:]}"
    asm = H / f"asm_{n}.json"; asm.write_text(json.dumps({"commands": [{"command": "component.insert_design", "params": {"path": str(sc)}},
        {"command": "inspect.measure", "params": {}}]}))
    r = subprocess.run([SC, "run", str(asm), "--quiet", "--results", "--json-out", "/dev/stdout", "--allow-errors"], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout); res = d["results"][-1]; b = res["bodies"][0]
        return f"{n}: " + (b.get("error", "")[:120] or f"ok {round(b['volume_mm3'])}")
    except Exception as e: return f"{n}: ? {r.stdout[-300:]} {r.stderr[-300:]}"
with ThreadPoolExecutor(8) as ex:
    for s in ex.map(trial, cuts): print(s)
