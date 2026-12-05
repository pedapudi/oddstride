#!/usr/bin/env python3
"""Build the YZ stop-plate proposal in scratch, ahead of the mounting decision."""

import json
import subprocess
from pathlib import Path

from gen_parts import Ev, ROOT, Sk, add_par, cmd, load_params


WORK = Path(__file__).resolve().parent


def plate():
    commands, ev = [], Ev()
    for name, expression in {
        "sp_t": "12.7 mm",
        "sp_x1": "176.9 mm",
        "sp_x0": "sp_x1 - sp_t",
        "sp_beta": "10 deg",
        "sp_r": "45 mm",
        "sp_y_end": "roll_y - sp_r*cos(sp_beta)",
        "sp_z_end": "sp_r*sin(sp_beta)",
        "sp_mount_z": "22 mm",
        "sp_clear": "4.5 mm",
        "sp_hy": "9 mm",
        "sp_hz": "31 mm",
        "sp_corner": "3 mm",
        "sp_root_cy": "sp_hy + sp_corner",
        "sp_root_cz": "(sp_corner + (roll_y - sp_root_cy)*sin(sp_beta))/cos(sp_beta)",
        "sp_root_fy": "sp_root_cy - sp_corner*sin(sp_beta)",
        "sp_root_fz": "sp_root_cz - sp_corner*cos(sp_beta)",
    }.items():
        add_par(commands, ev, name, expression)

    # One constant-thickness profile. The working flats and R45 arcs are the
    # lug datums. The ear shoulders and corners share a tangent R3.
    cmd(commands, "sketch.create", plane="YZ", offset="sp_x0", name="StopProfile")
    outline = Sk(commands)
    outline.lines(["sp_y_end", "sp_z_end"], ["sp_root_fy", "sp_root_fz"])
    outline.arc(["sp_root_cy", "sp_root_cz"], ["sp_hy", "sp_root_cz"], True)
    outline.lines(["sp_hy", "sp_hz - sp_corner"])
    outline.arc(["sp_hy - sp_corner", "sp_hz - sp_corner"], ["sp_hy - sp_corner", "sp_hz"], False)
    outline.lines(["sp_corner - sp_hy", "sp_hz"])
    outline.arc(["sp_corner - sp_hy", "sp_hz - sp_corner"], ["-sp_hy", "sp_hz - sp_corner"], False)
    outline.lines(["-sp_hy", "sp_root_cz"])
    outline.arc(["-sp_root_cy", "sp_root_cz"], ["-sp_root_fy", "sp_root_fz"], True)
    outline.lines(["-sp_y_end", "sp_z_end"])
    outline.arc(["-roll_y", "0 mm"], ["-sp_y_end", "-sp_z_end"], True)
    outline.lines(["-sp_root_fy", "-sp_root_fz"])
    outline.arc(["-sp_root_cy", "-sp_root_cz"], ["-sp_hy", "-sp_root_cz"], True)
    outline.lines(["-sp_hy", "sp_corner - sp_hz"])
    outline.arc(["sp_corner - sp_hy", "sp_corner - sp_hz"], ["sp_corner - sp_hy", "-sp_hz"], False)
    outline.lines(["sp_hy - sp_corner", "-sp_hz"])
    outline.arc(["sp_hy - sp_corner", "sp_corner - sp_hz"], ["sp_hy", "sp_corner - sp_hz"], False)
    outline.lines(["sp_hy", "-sp_root_cz"])
    outline.arc(["sp_root_cy", "-sp_root_cz"], ["sp_root_fy", "-sp_root_fz"], True)
    outline.lines(["sp_y_end", "-sp_z_end"])
    outline.arc(["roll_y", "0 mm"], "l1.start", True)
    for z in ("sp_mount_z", "-sp_mount_z"):
        cmd(commands, "sketch.circle.center", center=["0 mm", z], diameter="sp_clear")
    cmd(commands, "sketch.finish")
    cmd(commands, "solid.extrude", sketch="StopProfile", distance="sp_t", operation="new",
        body_name="StopPlate", name="Plate")
    cmd(commands, "sheet.manage_rules", name="AL6061_500", thickness="sp_t", bend_radius="sp_t",
        k_factor=0.42, active=True)
    cmd(commands, "sheet.convert", body="StopPlate", face=[ev("sp_x1"), 0, 0],
        rule="AL6061_500", name="StopPlateFlat")
    cmd(commands, "material.assign", bodies=["StopPlate"], material="Aluminum")
    cmd(commands, "appearance.assign", bodies=["StopPlate"], color="#8d8e8b")
    return commands


if __name__ == "__main__":
    commands = [
        {"command": "parameters.add", "params": {"name": key, "expression": value}}
        for key, value in load_params().items()
    ]
    commands.extend(plate())
    cmd(commands, "sheet.export_dxf", body="StopPlate", path=str(WORK / "stop_plate_candidate.dxf"),
        profile=str(ROOT / "scratch/quote/prof.json"), bend_notes=False, units="mm", curves="exact")
    subprocess.run(
        [ROOT / "bin/sc", "run", "-", "--quiet", "--save", WORK / "stop_plate_candidate.sc"],
        input=json.dumps({"commands": commands}), text=True, check=True,
    )
