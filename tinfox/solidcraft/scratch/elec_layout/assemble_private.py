"""Reuse the normal lite assembly commands with all output under this task."""
import os
import runpy
import subprocess
import sys
from pathlib import Path

from layout import ROOT, WORK, write_json

PRIVATE = WORK / "private"
SC = ROOT / "bin/sc"
if not (ROOT / "scratch/integration/B.log").is_file():
    raise SystemExit("Waiting for scratch/integration/B.log")

sys.argv = ["assemble.py", "--lite"]
os.environ["TINFOX_ASM_TAG"] = "el"
source = runpy.run_path(str(ROOT / "assemble.py"))
cfg = source["group_body"].__globals__
shared_insert = cfg["insert"]


def insert(part, name=None, m=None, reuse=False):
    command = shared_insert(part, name, m, reuse)
    path = PRIVATE / f"{part}.sc"
    if path.is_file():
        command["params"]["path"] = str(path)
    return command


def run(name, commands, save, outs=(), results=False):
    script = save.with_suffix(".json")
    write_json(script, {"commands": commands})
    args = [str(SC), "run", str(script), "--quiet", "--save", str(save)]
    if results:
        args.extend(["--results", "--json-out", str(save.with_suffix(".results.json"))])
    subprocess.run(args, check=True)
    print(f"Built {save.relative_to(WORK)}", flush=True)


cfg.update(insert=insert, run=run)
for frame in ("B", "A"):
    cfg["FRAME"] = frame
    asm = PRIVATE / ("asm_lite_el" if frame == "B" else "asm_lite_A_el")
    cfg["ASM"] = asm
    asm.mkdir(exist_ok=True)
    if frame == "B":
        cfg["build_groups"]()
    else:
        for name in cfg["GROUPS"]:
            if name != "body_group":
                dst = asm / f"{name}.sc"
                if not dst.exists():
                    dst.symlink_to(Path("../asm_lite_el") / dst.name)
        cfg["build_groups"](["body_group"])
    cfg["build_tinfox"]()
