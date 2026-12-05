"""Private Frame B studio scenes from the previously saved standing pose."""
from copy import deepcopy
import json
import math
import os
from pathlib import Path
import subprocess
import sys

DIR = Path(__file__).resolve().parent
ROOT = DIR.parents[1]
SC = ROOT/"bin/sc"
WIDTH, HEIGHT = 1160, 1000
CAMERA = {"target": [5, 0, -106], "yaw": .66, "pitch": .55, "distance": 1120, "fov": .70}
ENV = {**os.environ, "SOLIDCRAFT_GPU": "software", "RAYON_NUM_THREADS": "2"}


def read_commands(path):
    return json.loads(path.read_text())["commands"]


def write_commands(name, commands):
    path = DIR/f"{name}.json"
    path.write_text(json.dumps({"commands": commands}, indent=2)+"\n")
    return path


def instruction(command, **params):
    return {"command": command, "params": params}


def translation(z):
    return [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, z]


def leg_commands():
    saved = json.loads((DIR/"studio_pose.json").read_text())["components"][0]["children"]
    poses = {entry["name"].rsplit(":",1)[0]: entry["transform"] for entry in saved}
    for step in read_commands(ROOT/"scratch/tinfox-lite-el.json"):
        if step["command"] != "component.insert_design" or step["params"]["name"] == "Body":
            continue
        params = step["params"]
        t = poses[params["name"]]
        # The pose reply displays matrix columns. Insert uses rows.
        params["matrix"] = [t[col][row] for row in range(3) for col in range(4)]
        yield step


def base_body():
    exclude = {"head_cradle", "lidar_puck", "enclosure_rt", "board_stack", "upper_tray"}
    return [step for step in read_commands(ROOT/"scratch/body_group-lite-el.json")
            if Path(step["params"]["path"]).stem not in exclude]


def head(tag):
    height = 0.0 if tag == "today" else 39.21
    return [
        instruction("component.insert_design", path=str(DIR/f"head_{tag}.sc")),
        instruction("component.insert_design", path=str(ROOT/"build/lidar_puck.sc"),
                    matrix=translation(height-63)),
    ]


def supports():
    z_deck = 52.425
    levels = [(108, [(-90,-67),(-22,-67),(-47.2,67)]),
              (125.525, [(102,-18),(102,18)]),
              (124.025, [(-75.5,-76),(-75.5,76)])]
    names = []
    for top, points in levels:
        for x, y in points:
            name = f"PlaceholderPost{len(names)+1}"
            names.append(name)
            yield instruction("solid.cylinder", body_name=name, operation="new",
                              radius=2.0, height=top-z_deck, base=[x,y,z_deck], axis="Z")
    names.append("PlaceholderStrip")
    yield instruction("solid.box", body_name=names[-1], operation="new",
                      corner=[-78,-78,124.025], length=5, width=156, height=1.5)
    yield instruction("appearance.assign", bodies=names, color="#9a9b98")


def boards():
    # The private V3 geometry already positions all parts from the revised
    # install board stack. Replay only its geometry, with the source colours.
    commands = [s for s in read_commands(DIR/"check_v3.json")
                if s["command"] != "inspect.clearance"]
    bodies = {s["params"]["body_name"] for s in commands if "body_name" in s["params"]}
    for step in read_commands(ROOT/"scratch/elec_layout/install/board_stack.json"):
        if step["command"] != "appearance.assign":
            continue
        p = deepcopy(step["params"])
        if p["color"] == "#cfe3d2":
            p["bodies"].extend(["BoardBreakFFuse","BoardBreakRFuse"])
        p["bodies"] = [name for name in p["bodies"] if name in bodies]
        if p["bodies"]:
            commands.append(instruction("appearance.assign", **p))
    return commands


def prepare():
    write_commands("studio_frame_b", base_body()+list(leg_commands()))
    write_commands("studio_today", head("today")+[
        instruction("component.insert_design", path=str(DIR/"today.sc"), name="OriginalCover"),
    ])
    write_commands("studio_v3_closed", head("v3")+[
        instruction("file.insert_mesh", path=str(DIR/"v3.obj"), name="V3Cover", crease_angle_degrees=35),
        instruction("appearance.assign", bodies=["Enclosure"], color="#e9e2d0"),
        instruction("appearance.assign", bodies=["CoverAccent"], color="#c4622d"),
    ])
    write_commands("studio_v3_open", head("v3")+boards()+list(supports()))


def capture(name, *, policy=None):
    args = [str(SC), "snapshot", str(DIR/f"studio_{name}.json"),
            "--in", str(DIR/"studio_frame_b.sc"), "--out", str(DIR/f"studio_{name}.png"),
            "--camera", json.dumps(CAMERA), "--width", str(WIDTH), "--height", str(HEIGHT),
            "--no-grid", "--no-axes", "--quality", "coarse"]
    env = ENV if policy is None else {**ENV,"SOLIDCRAFT_GPU":policy}
    subprocess.run(args, cwd=ROOT, env=env, check=True, timeout=55)


if __name__ == "__main__":
    if sys.argv[1] == "prepare":
        prepare()
    else:
        capture(sys.argv[1], policy=sys.argv[2] if len(sys.argv)>2 else None)
