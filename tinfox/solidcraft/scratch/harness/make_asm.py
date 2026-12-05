#!/usr/bin/env python3
"""Private harness assembly: copies the private lite scripts of a tag directory, adds the option-B board stack,
the harness part and the per-leg loop pieces, and rebuilds the designs with bin/sc (no assemble.py edits).
usage: make_asm.py <asm dir name, e.g. asm_lite_hb or asm_lite_A_hb> <script suffix, e.g. -lite-hb or -lite-A-hb>"""
import json, pathlib, subprocess, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[2]
asm, suf = sys.argv[1], sys.argv[2]
ASM = ROOT / "build" / asm
H = ROOT / "scratch" / "harness"
def run(cmds, save, name):
    p = H / f"{name}.json"; p.write_text(json.dumps({"commands": cmds}, indent=1))
    t = time.time()
    r = subprocess.run([str(ROOT / "bin" / "sc"), "run", str(p), "--quiet", "--save", str(save)], capture_output=True, text=True, cwd=ROOT)
    print(name, "ok" if r.returncode == 0 else "FAILED", f"{time.time() - t:.1f} s")
    if r.returncode: print(r.stderr[-2000:]); sys.exit(1)
# body group: option-B board stack + harness
b = json.loads((ROOT / "scratch" / f"body_group{suf}.json").read_text())["commands"]
for c in b:
    if c["command"] == "component.insert_design" and c["params"]["path"].endswith("/board_stack.sc"):
        c["params"]["path"] = str(ROOT / "build" / "board_stack_hb.sc")
b.append({"command": "component.insert_design", "params": {"path": str(ROOT / "build" / "harness.sc"), "name": "Harness"}})
run(b, ASM / "body_group_harness.sc", f"asm_body{suf}")
# leg group variants
grp = {"carrier": "carrier_group", "thigh": "thigh_group"}
for leg in ("FL", "FR", "RL", "RR"):
    for g, base in grp.items():
        src = base + ("_R" if g == "thigh" and leg[1] == "R" else "")
        c = json.loads((ROOT / "scratch" / f"{src}{suf}.json").read_text())["commands"]
        extra = json.loads((H / "loops" / f"{leg}_{g}.json").read_text())["commands"]
        run(c + extra, ASM / f"{src}_{leg}_harness.sc", f"asm_{src}_{leg}{suf}")
# top level
t = json.loads((ROOT / "scratch" / f"tinfox{suf}.json").read_text())["commands"]
for c in t:
    if c["command"] != "component.insert_design": continue
    p, n = c["params"]["path"], c["params"].get("name", "")
    if p.endswith("/body_group.sc"):
        c["params"]["path"] = str(ASM / "body_group_harness.sc")
    for g, base in grp.items():
        leg = n.split("_")[0]
        if n.endswith("_" + g):
            src = base + ("_R" if g == "thigh" and leg[1] == "R" else "")
            c["params"]["path"] = str(ASM / f"{src}_{leg}_harness.sc")
run(t, ASM / "tinfox_harness.sc", f"asm_tinfox{suf}")
