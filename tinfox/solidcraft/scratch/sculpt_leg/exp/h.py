"""Experiment harness: run a command list (with shared params) through `sc eval`, report time/volume/faces/errors."""
import json, subprocess, time, pathlib, sys, importlib.util
ROOT = pathlib.Path("/home/sunil/git/oddstride/tinfox/solidcraft")
SC = str(ROOT / "bin" / "sc")
sys.path.insert(0, str(ROOT))
def C(command, **params): return {"command": command, "params": params}
def shared():
    p = json.loads((ROOT / "params.json").read_text())
    return [C("parameters.add", name=k, expression=v) for k, v in p.items() if not k.startswith("_")]
def load_gen(path):
    spec = importlib.util.spec_from_file_location(pathlib.Path(path).stem + "_mod", path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m
def run(name, cmds, save=None, quiet=False):
    script = pathlib.Path(__file__).parent / f"{name}.json"
    script.write_text(json.dumps({"commands": shared() + cmds}, indent=1))
    args = [SC, "run" if save else "eval", str(script), "--quiet", "--json-out", "/dev/stdout"]
    if save: args += ["--save", str(save)]
    t = time.time(); r = subprocess.run(args, capture_output=True, text=True); dt = time.time() - t
    out = {"name": name, "ok": r.returncode == 0, "s": round(dt, 2)}
    try:
        d = json.loads(r.stdout)
        bodies = d.get("bodies") or d.get("measure", {}).get("bodies", [])
        out["bodies"] = [(b["name"], round(b["volume_mm3"]), b["faces"], b["closed"], [round(v, 2) for v in b["bbox"]["min"] + b["bbox"]["max"]]) for b in bodies]
        errs = [(f.get("name"), f.get("error"), f.get("warning")) for f in d.get("timeline", []) if f.get("error") or f.get("warning")]
        if errs: out["timeline"] = errs
    except Exception:
        out["stderr"] = (r.stderr or r.stdout)[-1500:]
    if not quiet: print(json.dumps(out))
    return out
