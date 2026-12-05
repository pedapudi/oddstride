#!/usr/bin/env python3
"""Build Tinfox SolidCraft parts and assemblies.

  ./build.py parts/roll_housing.json ...   build the named part scripts
  ./build.py --all                         build every part, then every assembly

A part script is {"meta": {...}, "commands": [...]}. Before its commands run, every
entry of params.json is added as a design parameter, so parts share one set of
dimensions. Output: build/<name>.sc (parametric design) and build/step/<name>.step.
meta.base_recipe prefixes the commands from an unbuilt common feature recipe.
meta.dependencies lists the part recipes that must build first (e.g. boolean tools).
meta.mirror_y = true also builds build/<name>_R.sc, the right-hand copy mirrored
about the leg's XZ plane.
The CLI is always reached through bin/sc (see README: SOLIDCRAFT_CLI).
"""
import json, subprocess, sys, time, pathlib, os

ROOT = pathlib.Path(__file__).resolve().parent
SC = str(ROOT / "bin" / "sc")
MEM_KB = 16_000_000  # address-space cap per CLI process


def shared_params():
    p = json.loads((ROOT / "params.json").read_text())
    return [{"command": "parameters.add", "params": {"name": k, "expression": v}}
            for k, v in p.items() if not k.startswith("_")]


def run_script(commands, save=None, outs=(), extra=()):
    args = [SC, "run", "-", "--quiet", "--timings"]
    if save:
        args += ["--save", str(save)]
    for o in outs:
        args += ["--out", str(o)]
    args += list(extra)
    t = time.time()
    r = subprocess.run(["bash", "-c", f"ulimit -v {MEM_KB}; exec \"$@\"", "sc"] + args,
                       input=json.dumps({"commands": commands}), text=True, capture_output=True, cwd=ROOT)
    return r, time.time() - t


def build_part(path):
    path = pathlib.Path(path)
    src = json.loads(path.read_text())
    meta = src.get("meta", {})
    base_recipe = meta.get("base_recipe")
    base_commands = json.loads((ROOT / base_recipe).read_text())["commands"] if base_recipe else []
    name = path.stem
    (ROOT / "build" / "step").mkdir(parents=True, exist_ok=True)
    variants = [("", [])]
    if meta.get("mirror_y"):
        bodies = meta["bodies"]
        left = [f"{b}_L" for b in bodies]
        variants.append(("_R",
            [{"command": "body.rename", "params": {"body": b, "name": l}} for b, l in zip(bodies, left)]
            + [{"command": "solid.mirror", "params": {"bodies": left, "plane": "XZ", "name": "RightHand"}},
               {"command": "solid.remove", "params": {"bodies": left, "name": "RemoveLeftHand"}}]
            + [{"command": "body.rename", "params": {"body": f"{l} (2)", "name": b}} for b, l in zip(bodies, left)]))
    ok = True
    for suffix, tail in variants:
        cmds = shared_params() + base_commands + src["commands"] + tail
        r, dt = run_script(cmds, save=ROOT / "build" / f"{name}{suffix}.sc",
                           outs=[ROOT / "build" / "step" / f"{name}{suffix}.step"])
        status = "ok" if r.returncode == 0 else "FAILED"
        print(f"{name}{suffix}: {status} in {dt:.1f} s")
        if r.returncode != 0:
            ok = False
            print(r.stderr.strip()[-3000:])
        elif meta.get("assembly_from_step"):
            # Some sculpted bodies (scaled or stretched skins) build and export correctly but the kernel
            # cannot measure them or answer exact clearance queries on the parametric body. Their STEP
            # export re-imports as a clean solid, so assemblies link build/<name>_rt.sc instead.
            rt = subprocess.run([SC, "run", "--in", str(ROOT / "build" / "step" / f"{name}{suffix}.step"), "--quiet",
                                 "--save", str(ROOT / "build" / f"{name}{suffix}_rt.sc")], text=True, capture_output=True)
            print(f"{name}{suffix}_rt: {'ok' if rt.returncode == 0 else 'FAILED'} (STEP round trip)")
            if rt.returncode != 0:
                ok = False
                print(rt.stderr.strip()[-1500:])
    return ok


def build_parts(paths, pool):
    """Build any boolean-tool recipes before the parts that consume them."""
    pending = {}

    def collect(path):
        path = path.resolve()
        if path in pending:
            return
        meta = json.loads(path.read_text()).get("meta", {})
        dependencies = [ROOT / item for item in meta.get("dependencies", [])]
        pending[path] = {item.resolve() for item in dependencies}
        for item in dependencies:
            collect(item)

    for path in paths:
        collect(path)
    while pending:
        ready = [path for path, dependencies in pending.items() if not dependencies]
        if not ready:
            sys.exit("Circular part recipe dependencies")
        if not all(list(pool.map(build_part, ready))):
            return False
        for path in ready:
            del pending[path]
        for dependencies in pending.values():
            dependencies.difference_update(ready)
    return True


if __name__ == "__main__":
    args = sys.argv[1:]
    if args == ["--all"]:
        args = sorted(str(p) for p in (ROOT / "parts").glob("*.json"))
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(6) as pool:
        sys.exit(0 if build_parts(map(pathlib.Path, args), pool) else 1)
