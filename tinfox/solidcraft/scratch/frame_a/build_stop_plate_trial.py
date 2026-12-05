#!/usr/bin/env python3
"""Build a private Frame A lite assembly using the uninstalled stop profile."""

import json
import os
import subprocess
import sys
from pathlib import Path


WORK = Path(__file__).resolve().parent
ROOT = WORK.parents[1]
os.environ["TINFOX_ASM_TAG"] = "stop_plate_trial"
sys.argv.extend(["--lite", "--frame=A"])
sys.path.insert(0, str(ROOT))
import assemble as assembly


def build(commands, destination):
    subprocess.run(
        [ROOT / "bin/sc", "run", "-", "--quiet", "--save", destination],
        input=json.dumps({"commands": commands}), text=True, check=True,
    )


def main():
    trial = WORK / assembly.ASM.name
    trial.mkdir(exist_ok=True)
    reference = assembly.BUILD / "asm_lite_A"
    part = WORK / "stop_plate_candidate.sc"
    body = trial / "body_group.sc"
    body_commands = assembly.group_body()
    for command in body_commands:
        params = command["params"]
        if Path(params["path"]).stem in {"a_stop_block", "a_stop_block_rt"}:
            params["path"] = str(part)
            params["name"] = params["name"].replace("Block", "Plate")
    # Sleeve envelopes record the fit of the proposed stand-off stack.
    for sx in (-1, 1):
        for sz in (-1, 1):
            name = f"StopSpacer{'F' if sx > 0 else 'R'}{'U' if sz > 0 else 'L'}"
            base_x = 145.45 if sx > 0 else -164.2
            for diameter, height, x, operation in (
                (12, 18.75, base_x, "new"), (4.5, 18.77, base_x - 0.01, "cut")
            ):
                params = {"diameter": diameter, "height": height, "base": [x, 0, sz * 22],
                          "axis": "X", "operation": operation, "name": name + operation.title()}
                params.update({"body_name": name} if operation == "new" else {"targets": [name]})
                body_commands.append({"command": "solid.cylinder", "params": params})
    build(body_commands, body)
    assembly.ASM = reference
    commands = [
        {"command": "component.insert_design", "params": {"path": str(body), "name": "Body"}},
        {"command": "occurrence.ground", "params": {"occurrence": "Body:1", "grounded": True}},
    ]
    for leg in assembly.LEGS:
        commands.extend(assembly.leg_commands(leg, "Body:1"))
    for leg in assembly.LEGS:
        commands.extend(assembly.pose_commands(leg))
    build(commands, trial / "tinfox.sc")


if __name__ == "__main__":
    main()
