"""Build the clearance query from the revised install board stack."""
from copy import deepcopy
import json
from pathlib import Path

from v3_basis import FRONT_X0, REAR_X0, POWER_BOTTOM, POWER_SHIFT, H

DIR = Path(__file__).resolve().parent
ROOT = DIR.parents[1]
SHARED = [{"command": "parameters.add", "params": {"name": n, "expression": v}}
          for n,v in json.loads((ROOT/"params.json").read_text()).items() if not n.startswith("_")]
SOURCE = ROOT/"scratch/elec_layout/install/board_stack.json"
source = json.loads(SOURCE.read_text())["commands"]
built = []
standoffs_start = False
for step in deepcopy(source):
    command, p = step["command"], step["params"]
    name = p.get("name", "")
    # The revised component geometry and all five PCB outlines are retained.
    # The new layout uses a stepped tray, so the old tray supports are omitted.
    if name.startswith(("SO_", "Stud_")):
        standoffs_start = True
    if standoffs_start or command in {"appearance.assign", "material.assign"}:
        continue
    if command == "parameters.add":
        updated = {"bs_brF_x0": FRONT_X0, "bs_brR_x0": REAR_X0,
                   "bs_p_x0": -54.5+POWER_SHIFT, "bs_p_zb": POWER_BOTTOM}
        if name in updated:
            p["expression"] = f"{updated[name]:.4f} mm"
    elif name == "BreakFPartsBoxLow":
        p["corner"][0] = "bs_brF_x0 + 3 mm"
    elif name == "BreakRPartsBoxLow":
        p["corner"][0] = "bs_brR_x0 + 4 mm"
    elif name in ("BreakFPartsBoxFuse", "BreakRPartsBoxFuse"):
        front = name.startswith("BreakF")
        p["operation"] = "new"
        p["body_name"] = "BoardBreakFFuse" if front else "BoardBreakRFuse"
        del p["targets"]
        p["corner"][:2] = ["bs_brF_x0 + 2.3 mm", -22.5] if front else ["bs_brR_x0 + 22.4 mm", -15.5]
    elif name.startswith("CompPowerMount"):
        p["base"][0] += POWER_SHIFT
    elif p.get("body_name", "").startswith("BoardCompPower") and name != "CompPowerPCB":
        p["corner"][0] += POWER_SHIFT
    built.append(step)

targets = ["BoardBreakF", "BoardBreakR", "BoardBreakFFuse", "BoardBreakRFuse",
           "BoardCompPowerCapacitor", "BoardCompPower", "BoardCompPowerBrick"]
built.append({"command":"inspect.clearance","params":{
    "pairs":[["Enclosure", n] for n in targets]+[["BoardBreakR","BoardCompPowerBrick"]],
    "clearance":35,
}})
(DIR/"check_v3.json").write_text(json.dumps({"commands":SHARED+built}, indent=2)+"\n")

head = json.loads((ROOT/"parts/head_cradle.json").read_text())["commands"]
for step in head:
    p = step["params"]
    if step["command"] == "parameters.add" and p["name"] == "hd_h":
        p["expression"] = f"{H} mm"
    if step["command"] == "solid.fillet" and p.get("name") == "ArmBlend":
        # This point rides with the seat; the geometry is translated by the
        # same band increment and the fixed fascia land stays fixed.
        for point in p.get("edges", []):
            if isinstance(point,list):
                point[2] += H-63
(DIR/"head_v3.json").write_text(json.dumps({"commands":SHARED+head}, indent=2)+"\n")
