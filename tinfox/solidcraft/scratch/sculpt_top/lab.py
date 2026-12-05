"""Tiny harness: run a command list (with shared params) and summarise."""
import json, subprocess, time, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
SC = str(ROOT / "bin" / "sc")
def shared():
    p = json.loads((ROOT / "params.json").read_text())
    return [{"command": "parameters.add", "params": {"name": k, "expression": v}} for k, v in p.items() if not k.startswith("_")]
def C(c, **p): return {"command": c, "params": p}
def P(n, e, unit=None):
    d = {"name": n, "expression": e}
    if unit is not None: d["unit"] = unit
    return {"command": "parameters.add", "params": d}
def run(cmds, save=None, name="t", with_shared=True, quiet=False, extra=()):
    script = {"commands": (shared() if with_shared else []) + cmds}
    sp = pathlib.Path(__file__).parent / f"{name}.json"
    sp.write_text(json.dumps(script, indent=1))
    args = [SC, "run", str(sp), "--quiet", "--timings", "--results", "--json-out", str(sp.with_suffix(".out.json"))]
    if save: args += ["--save", str(save)]
    args += list(extra)
    t = time.time()
    r = subprocess.run(args, text=True, capture_output=True)
    dt = time.time() - t
    out = {}
    try: out = json.loads(sp.with_suffix(".out.json").read_text())
    except Exception: pass
    ok = r.returncode == 0
    if not quiet:
        print(f"[{name}] {'ok' if ok else 'FAILED'} {dt:.2f}s")
        if not ok: print(r.stderr[-2500:]); print(json.dumps(out.get("error"))[:2500] if isinstance(out, dict) else "")
    return ok, out, dt, r
def measure(sc):
    r = subprocess.run([SC, "eval", str(sc), "--quiet", "--json-out", "/dev/stdout"], text=True, capture_output=True)
    try: return json.loads(r.stdout)
    except Exception: return r.stdout + r.stderr
def summ(m):
    bs = m.get("bodies", m) if isinstance(m, dict) else m
    res = []
    for b in (bs if isinstance(bs, list) else []):
        res.append({k: b.get(k) for k in ("name", "volume_mm3", "bbox", "faces", "closed", "mass_g", "mass_kg")})
    return res
