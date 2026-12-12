"""Private Frame B layout study. Dimensions in body-frame mm unless local to a breakout."""
from copy import deepcopy
from pathlib import Path
import json
import math
import os
import subprocess
import sys

D = Path(__file__).resolve().parent
ROOT = D.parents[1]
REFERENCE = ROOT / "scratch/cover_opts"
SC = ROOT / "bin/sc"
ENV = {**os.environ, "TINFOX_ASM_TAG": "layout2", "SOLIDCRAFT_GPU": "software", "RAYON_NUM_THREADS": "2"}
CAMERA = dict(target=[0, 0, -112], yaw=0.85, pitch=0.08, distance=1120, fov=0.68)
SIZE = (930, 790)
BOARD_HOLES = [(3.7, 18), (3.7, 51), (87.3, 18), (87.3, 51), (47.38, 18), (43.62, 51)]
PLUG_X = (32.08, 55.58, 79.08)
FUSE_XY = [(32.08, 19.15), (32.08, 34.25), (55.58, 26.95),
           (55.58, 42.05), (79.08, 26.95), (79.08, 42.05)]
# End PCB upper edge is 43 mm barrel radius + 5 mm cable/assembly margin below the roll axis.
END_PCB = (145.45 + 3 + 8.5, 34.5, -43 - 5 - 91)
# The R1 cap ends at local X 100. The inner thigh in the closed-guard strip
# begins at X 125.63, so X 122.6 leaves 3.03 mm before plug detail.
BELLY_PCB = (22.6, 34.5, -49.175 - 3 - 8.5)


def op(command, **params):
    return dict(command=command, params=params)


def write(name, commands):
    path = D / f"{name}.json"
    path.write_text(json.dumps(dict(commands=commands), indent=1) + "\n")
    return path


def commands(path):
    return json.loads(path.read_text())["commands"]


def sc(*args, log, timeout=65):
    with (D / f"{log}.log").open("w") as output:
        subprocess.run([SC, *map(str, args)], cwd=ROOT, env=ENV, stdout=output,
                       stderr=subprocess.STDOUT, check=True, timeout=timeout)


def box(name, corner, size, target=None):
    return op("solid.box", name=name, **({"targets": [target]} if target else {"body_name": name}),
              corner=corner, length=size[0], width=size[1], height=size[2],
              operation="cut" if target else "new")


def bore(name, centre, radius, height, *, target=None, operation="new", axis="Z"):
    return op("solid.cylinder", name=name, radius=radius, base=centre, height=height,
              axis=axis, operation="cut" if target and operation == "new" else operation,
              **({"targets": [target]} if target else {"body_name": name}))


def paint(names, color):
    return op("appearance.assign", bodies=names, color=color)


def rounded(name, bounds, offset, depth, radius, *, target=None):
    return [
        op("sketch.create", plane="XY", offset=offset, name=f"{name}Profile"),
        op("sketch.rectangle.rounded", p0=bounds[:2], p1=bounds[2:], radius=radius),
        op("sketch.finish"),
        op("solid.extrude", name=name, distance=depth, operation="cut" if target else "new",
           **({"targets": [target]} if target else {"body_name": name})),
    ]


def cap():
    low, top = -0.5, 25.6
    yield from rounded("Cap", [-9, -5, 100, 74], low, top - low, 6)
    yield op("solid.fillet", name="ContinuousShoulder", body="Cap",
             edges=[[45.5, -5, top]], radius=4)
    yield from rounded("OpenCavity", [-3.5, -2.2, 94.5, 71.2], low - 1, top - low - 2.8 + 1,
                       3.2, target="Cap")
    for yy in (-6, 70):
        for xx in PLUG_X:
            yield box(f"CableExit{yy}_{xx}", [xx - 8.5, yy, low - 1], [17, 6, 17], "Cap")
    yield box("LinkExit", [-10, 6.5, low - 1], [7, 56, 18], "Cap")
    for xx in (-6, 97):
        yield bore(f"CapScrew{xx}", [xx, 34.5, low - 1], 1.7, top - low + 2, target="Cap")
    # Recessed key pockets enter on the flat short-end lands, away from the shoulder.
    yield paint(["Cap"], "#323d42")


def base(tag):
    bounds = [-9, -4.5, 105, 73.5] if tag == "ends" else [-9, -4.5, 100, 73.5]
    yield from rounded("Base", bounds, -11.5, 3, 5)
    for i, (x, y) in enumerate(BOARD_HOLES):
        yield bore(f"BoardSeat{i}", [x, y, -8.6], 3.6, 8.6, target="Base", operation="join")
        yield bore(f"BoardTap{i}", [x, y, -7], 1.25, 8, target="Base")
    for i, x in enumerate((-6, 97)):
        yield bore(f"CapSeat{i}", [x, 34.5, -8.6], 2.7, 8.1, target="Base", operation="join")
        yield bore(f"CapTap{i}", [x, 34.5, -7], 1.25, 7, target="Base")
    mount = [(100, 15), (100, 54)] if tag == "ends" else [(31, 18), (69, 51)]
    for i, (x, y) in enumerate(mount):
        yield bore(f"FrameClear{i}", [x, y, -12], 2.25, 5, target="Base")
    yield paint(["Base"], "#859092")


def board():
    yield box("PCB", [0, 0, 0], [91, 69, 1.6])
    for i, (x, y) in enumerate(BOARD_HOLES):
        yield bore(f"PCBMount{i}", [x, y, -1], 1.6, 4, target="PCB")
    yield paint(["PCB"], "#2f624a")
    for i, x in enumerate(PLUG_X):
        for side, y in enumerate((0.45, 55.92)):
            n = f"XT30_{i+1+3*side}"
            yield box(n, [x - (7.6 if side == 0 else 8), y, 1.6], [15.5 if side == 0 else 15.6, 12.63, 14])
            yield paint([n], "#323535")
    for i, (x, y) in enumerate(FUSE_XY):
        n = f"Fuse{i+1}"
        yield box(n, [x - 9.6, y - 2.6, 7.9], [19.2, 5.2, 12.7])
        yield paint([n], "#d77843")
        for side in (-1, 1):
            n = f"FuseClip{i+1}_{side}"
            yield box(n, [x + side * 6.75 - 1.4, y - 2.7, 1.6], [2.8, 5.4, 6.3])
            yield paint([n], "#9a9d92")
    yield bore("BulkCap", [25.5, 48.3, 1.6], 6.25, 17)
    yield paint(["BulkCap"], "#3c4243")
    for i, y in enumerate((11.5, 34.5, 57.5)):
        yield bore(f"LinkPad{i}", [12.6, y, 1.6], 7, 0.25)
        yield bore(f"LinkStud{i}", [12.6, y, 1.85], 4, 10)
        yield paint([f"LinkPad{i}", f"LinkStud{i}"], "#b5a26b")


def matrix(tag, end=1):
    x, y, z = END_PCB if tag == "ends" else BELLY_PCB
    if tag == "ends":
        return [0, 0, end, end*x, 0, -end, 0, end*y, 1, 0, 0, z]
    return [end, 0, 0, end*x, 0, -end, 0, end*y, 0, 0, -1, z]


def point(tag, end, pos):
    m = matrix(tag, end)
    return tuple(sum(m[4*i+j] * pos[j] for j in range(3)) + m[4*i+3] for i in range(3))


def insert(path, name, tf=None):
    return op("component.insert_design", path=str(path), name=name, **({"matrix": tf} if tf else {}))


def placed(tag, incl_board=True, incl_cap=True):
    for end, end_name in ((1, "Front"), (-1, "Rear")):
        tf = matrix(tag, end)
        yield insert(D / f"base_{tag}.sc", f"{end_name}Base", tf)
        if incl_board:
            yield insert(D / "breakout.sc", f"{end_name}Breakout", tf)
        if incl_cap:
            yield insert(D / "cap.sc", f"{end_name}Guard", tf)


def snapshot(name, steps, *, base_model=None, camera=CAMERA, size=SIZE):
    args = ["snapshot", write(name, steps)]
    if base_model:
        args += ["--in", base_model]
    sc(*args, "--out", D / f"{name}.png", "--camera", json.dumps(camera),
       "--width", size[0], "--height", size[1], "--no-grid", "--no-axes", "--quality", "coarse",
       log=name, timeout=56)


def today_top():
    top = commands(REFERENCE / "studio_today.json")
    # The read-only puck has since returned to its H 0 seat (Z 100).
    top[1]["params"].pop("matrix", None)
    return top


def scene(tag):
    base_ref = REFERENCE / "studio_frame_b.sc"
    top = today_top()
    snapshot(tag, top + ([] if tag == "today" else list(placed(tag))), base_model=base_ref)


def open_scene(tag):
    # Both insets use precisely the mounted PCB, viewed along its fuse pull axis.
    shot = dict(target=[45.5, 34.5, 6], yaw=-0.63, pitch=1.19, distance=212, fov=0.72)
    if tag == "ends":
        shot = dict(target=[166, 0, -93.5], yaw=-1.38, pitch=0.30, distance=224, fov=0.73)
    else:
        shot = dict(target=[68.1, 0, -67], yaw=-0.95, pitch=-1.19, distance=224, fov=0.73)
    tf = matrix(tag)
    snapshot(f"open_{tag}", [insert(D / f"base_{tag}.sc", "BaseMounted", tf),
                             insert(D / "breakout.sc", "ExposedFuses", tf)],
             camera=shot, size=(760, 300))


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "build":
        from concurrent.futures import ThreadPoolExecutor
        models = {"cap": list(cap()), "breakout": list(board()),
                  "base_ends": list(base("ends")), "base_belly": list(base("belly"))}
        with ThreadPoolExecutor(max_workers=3) as pool:
            jobs = [pool.submit(sc, "run", write(name, steps), "--quiet", "--save",
                                D / f"{name}.sc", log=name) for name, steps in models.items()]
            for job in jobs:
                job.result()
    elif mode == "closed":
        scene(sys.argv[2])
    elif mode == "open":
        open_scene(sys.argv[2])
