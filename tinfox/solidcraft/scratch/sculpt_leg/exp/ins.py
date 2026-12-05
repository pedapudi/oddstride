from h import *
from concurrent.futures import ThreadPoolExecutor
def ins_check(name, cmds):
    sc = pathlib.Path(__file__).parent / f"{name}.sc"
    r = run(name, cmds, save=sc, quiet=True)
    if not r["ok"]: return f"{name}: BUILD FAIL {r.get('stderr','')[-250:]}"
    asm = pathlib.Path(__file__).parent / f"{name}_asm.json"
    asm.write_text(json.dumps({"commands": [{"command": "component.insert_design", "params": {"path": str(sc)}}, {"command": "inspect.measure", "params": {}}]}))
    rr = subprocess.run([SC, "run", str(asm), "--quiet", "--results", "--json-out", "/dev/stdout", "--allow-errors"], capture_output=True, text=True)
    try:
        d = json.loads(rr.stdout); d = d if isinstance(d, list) else d["results"]; b = d[-1]["bodies"][0]
        return f"{name}: build {r['s']} s, part {r['bodies'][0][1]} faces {r['bodies'][0][2]}; inserted: " + (("FAIL " + b["error"][-90:]) if "error" in b else f"ok {round(b['volume_mm3'])}")
    except Exception as e: return f"{name}: ? {rr.stderr[-200:]}"
def many(jobs):
    with ThreadPoolExecutor(8) as ex:
        for s in ex.map(lambda kv: ins_check(*kv), jobs.items()): print(s)
