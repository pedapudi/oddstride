"""Private hanging-pack assembly, matched views and six static envelope checks."""
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

D = Path(__file__).resolve().parent
ROOT = D.parents[1]
sys.path.insert(0, str(ROOT))
from assemble import P, I3, LEGS, apply, mat, mul, rot

BELLY = ROOT / "scratch/belly"
ENV = {**os.environ, "TINFOX_ASM_TAG": "hang", "RAYON_NUM_THREADS": "2",
       "SOLIDCRAFT_GPU": "software", "MESA_SHADER_CACHE_DISABLE": "true",
       "TMPDIR": str(D), "XDG_CACHE_HOME": str(D)}
DECK = P["deck_z"]
FLOOR_SKIN = 6.5  # Through-tapped aluminum for the M4 rail screws
BOARD_STACK = 1.6 + 25  # PCB and populated-component allowance
BASE = DECK - 3 - BOARD_STACK - 3 - FLOOR_SKIN
PACK_LENGTH, PACK_WIDTH, PACK_HEIGHT = 94, 134, 89
MOTOR_BACK = 98  # Fixed roll motor rear planes at X ±98
RUNNING_ALLOWANCE = (2*MOTOR_BACK - 2*PACK_LENGTH)/4
PACK_X = MOTOR_BACK - RUNNING_ALLOWANCE - PACK_LENGTH/2
PACK_STATIONS = (-PACK_X, PACK_X)  # Allowance on both sides of each pack
PLATE_THICK, RAIL_PROJECTION = 6, 3
RAIL_ENGAGEMENT = 64.5  # Existing pack's rail-head length
PACK_TOP = BASE - PLATE_THICK - RAIL_PROJECTION
PACK_BOTTOM = PACK_TOP - PACK_HEIGHT
FRAME_INNER = 145.45 - 13
HALF = FRAME_INNER - 0.8
ROLL_Y = P["roll_y"]
CROWN = 49.25
BLEND = 6
SHOULDER = DECK - BASE
CAMERAS = {
    "quarter": dict(target=[-14, 0, -90], distance=2300, yaw=.68, pitch=.235, fov=.30),
    "side": dict(target=[-14, 0, -90], distance=12000, yaw=0, pitch=0, fov=.055),
}

def cmd(command, **params):
    return {"command": command, "params": params}

def script(path):
    return json.loads(path.read_text())["commands"]

def execute(name, args, timeout=48):
    with (D / f"{name}.log").open("w") as log:
        result = subprocess.run([str(ROOT / "bin/sc"), *map(str, args)], cwd=ROOT,
                                env=ENV, stdout=log, stderr=log, timeout=timeout)
    if result.returncode:
        raise RuntimeError((D / f"{name}.log").read_text()[-1900:])

def run(name, commands, save=False, model=None):
    source = D / f"{name}.json"
    source.write_text(json.dumps({"commands": commands}, indent=1) + "\n")
    options = ["--save", D / f"{name}.sc"] if save else []
    output = D / f"{name}_results.json"
    # The inherited H0 cover has one face the kernel cannot total. It still renders.
    model_option = ["--in", model, "--allow-errors"] if model is not None else []
    execute(name, ["run", source, *model_option, *options, "--quiet", "--results", "--json-out", output],
            timeout=80 if save else 48)
    return json.loads(output.read_text())

def box(name, lo, hi, target=None, operation="new"):
    args = {"body_name": name} if target is None else {"targets": [target]}
    return cmd("solid.box", name=name, corner=lo, length=hi[0]-lo[0],
               width=hi[1]-lo[1], height=hi[2]-lo[2], operation=operation, **args)

def paint(name, color, metal=False):
    return [cmd("material.assign", bodies=[name], material="Aluminum" if metal else "PLA"),
            cmd("appearance.assign", bodies=[name], color=color)]

def drill(name, body, origin, diameter, depth, axis="Z"):
    return cmd("solid.cylinder", name=name, base=origin, diameter=diameter, height=depth,
               axis=axis, operation="cut", targets=[body])

def tube():
    # Roll-centred flank arcs meet the shallow flat floor through tangent R6 blends.
    body = "ShallowTube"
    blend_z = BASE + BLEND
    dy = math.sqrt((CROWN - BLEND)**2 - blend_z**2)
    blend_y = ROLL_Y + dy
    join = [ROLL_Y + dy * CROWN / (CROWN - BLEND), blend_z * CROWN / (CROWN - BLEND)]
    top, bottom = [ROLL_Y, DECK], [blend_y, BASE]
    mirror = lambda p: [-p[0], p[1]]
    arc = lambda center, start, end: cmd("sketch.arc.center_point", center=center, start=start, end=end, clockwise=False)
    line = lambda p, q: cmd("sketch.line", points=[p, q])
    out = [cmd("sketch.create", plane="YZ", offset=-HALF, name="RollCentredSection"),
           line(mirror(bottom), bottom), arc([blend_y, blend_z], bottom, join),
           arc([ROLL_Y, 0], join, top), line(top, mirror(top)),
           arc([-ROLL_Y, 0], mirror(top), mirror(join)),
           arc([-blend_y, blend_z], mirror(join), mirror(bottom)), cmd("sketch.finish"),
           cmd("solid.extrude", name="TubeBlank", body_name=body, distance=2*HALF, operation="new"),
           cmd("solid.fillet", name="ContinuousEndRound", body=body, radius=BLEND-.001,
               edges=[[-HALF, 0, DECK], [HALF, 0, DECK]]),
           cmd("sketch.create", name="PowerAndHarnessPocket", plane="XY", offset=BASE+FLOOR_SKIN),
           cmd("sketch.rectangle.rounded", p0=[-100, -52], p1=[100, 52], radius=6),
           cmd("sketch.finish"),
           cmd("solid.extrude", name="OpenTopPocket", distance=40, operation="cut", targets=[body])]
    for side in (-1, 1):
        for y in (-ROLL_Y, ROLL_Y):
            # Clear the fixed motor at each open end with a straight axial cutter.
            x = MOTOR_BACK-.8 if side > 0 else -HALF-1
            depth = HALF+1-(MOTOR_BACK-.8)
            out.append(drill(f"MotorRelief{side}_{y}", body, [x, y, 0], 2*(43.5+1), depth, "X"))
    for x0, x1 in ((-94, -9), (9, 94)):
        for y0, y1 in ((-100, -65), (65, 100)):
            out += [cmd("sketch.create", name=f"UndersideRelief{x0}_{y0}", plane="XY", offset=BASE-1),
                    cmd("sketch.rectangle.rounded", p0=[x0, y0], p1=[x1, y1], radius=4),
                    cmd("sketch.finish"),
                    cmd("solid.extrude", name="OpenBottomRelief", distance=30-BASE,
                        operation="cut", targets=[body])]
    for x in (-69, 69):
        for y in (-60, 60):
            out.append(drill(f"DeckTap{x}_{y}", body, [x, y, DECK-8], 3.3, 9))
    for x in PACK_STATIONS:
        for dx in (-30, 30):
            for y in (-24, 24):
                out.append(drill(f"AdapterTap{x}_{dx}_{y}", body, [x+dx, y, BASE-.1], 3.3, FLOOR_SKIN+.2))
    return out + paint(body, "#8d938f", True)

def adapter():
    # Open straight bars represent the contact rails. Clip and contact details are provisional.
    b = "RailAdapter"
    bottom = BASE-PLATE_THICK
    out = [box(b, [-39, -36, bottom], [39, 36, BASE])]
    for x in (-21, 21):
        out.append(box("SlideRail", [x-2, -RAIL_ENGAGEMENT/2, PACK_TOP],
                       [x+2, RAIL_ENGAGEMENT/2, bottom+.5], b, "join"))
    for x in (-30, 30):
        for y in (-24, 24):
            out.extend([drill(f"Clear{x}_{y}", b, [x, y, bottom-.1], 4.5, 6.2),
                        drill(f"Head{x}_{y}", b, [x, y, bottom-.1], 8.5, 4.1)])
    return out + paint(b, "#515956", True)

def pack():
    b = "ProvisionalPack"
    y = PACK_WIDTH/2
    z = PACK_TOP-22  # Release tab below the belly overhang
    out = [cmd("sketch.create", plane="XY", offset=PACK_BOTTOM, name="PackEnvelope"),
           cmd("sketch.rectangle.rounded", p0=[-PACK_LENGTH/2, -y], p1=[PACK_LENGTH/2, y], radius=4),
           cmd("sketch.finish"),
           cmd("solid.extrude", name="PackCase", body_name=b, operation="new", distance=PACK_HEIGHT),
           cmd("solid.fillet", name="CaseEdgeBreak", body=b, radius=1,
               edges=[[0, y, PACK_TOP], [0, y, PACK_BOTTOM]]),
           box("ReleaseSeat", [-14, y-.8, z-6], [14, y+.1, z+6], b, "cut"),
           box("ReleaseTab", [-14, y-.8, z-6], [14, y, z+6])]
    return out + paint(b, "#303a3d") + paint("ReleaseTab", "#c46d3a")

def insert(path, name, matrix=None, reuse=False):
    params = dict(path=str(path), name=name)
    if matrix is not None:
        params["matrix"] = matrix
    if reuse:
        params["reuse"] = True
    return cmd("component.insert_design", **params)

def assembly():
    sources = script(BELLY / "standing_belly_2.json")
    remove = {"floor2", "receiver7", "block_keeper", "bay_board_bracket", "m18_pack",
              "v2service", "v2door", "chord"}
    out = [q for q in sources if Path(q["params"]["path"]).stem not in remove]
    out.extend([
        insert(D / "tube.sc", "ShallowTube"),
        insert(D / "deck_hang.sc", "Deck"),
        insert(D / "power_envelope.sc", "LowerPowerEnvelope"),
    ])
    out = [q for q in out if Path(q["params"]["path"]).stem != "deck2"]
    for i, x in enumerate(PACK_STATIONS):
        out.extend([
            insert(D / "adapter.sc", f"SlideAdapter{i+1}", mat(I3, (x, 0, 0)), i > 0),
            insert(D / "pack.sc", f"HangingPack{i+1}", mat(rot("z", 180 if x < 0 else 0), (x, 0, 0)), i > 0),
        ])
    return out

def build_parts():
    holes = [drill(f"TubeMount{x}_{y}", "Deck", [x, y, DECK-1], 4.5, 6)
             for x in (-69, 69) for y in (-60, 60)]
    deck_source = BELLY / "deck2.sc"
    board = [box("PowerPCB", [-57.5, -45, DECK-4.6], [57.5, 45, DECK-3]),
             box("PopulatedEnvelope", [-57.5, -45, DECK-3-BOARD_STACK], [57.5, 45, DECK-4.6])]
    board += paint("PowerPCB", "#395146") + paint("PopulatedEnvelope", "#48504c")
    with ThreadPoolExecutor(3) as pool:
        futures = [pool.submit(run, name, commands, True) for name, commands in
                   [("tube", tube()), ("adapter", adapter()), ("pack", pack()), ("power_envelope", board)]]
        source = D / "deck_hang.json"
        source.write_text(json.dumps({"commands": holes}, indent=1)+"\n")
        futures.append(pool.submit(execute, "deck_hang",
                       ["run", source, "--in", deck_source, "--save", D / "deck_hang.sc", "--quiet"]))
        for future in futures:
            future.result()

def saved_scene():
    # Reuse the V2 standing occurrences, replacing just the belly in the review scene.
    vf = BELLY / "standing_belly_2"
    old = script(vf.with_suffix(".json"))
    placed = json.loads(vf.with_name(vf.name+"_placed.json").read_text())
    drop = {"deck2", "floor2", "receiver7", "block_keeper", "bay_board_bracket",
            "m18_pack", "v2service", "v2door", "chord"}
    paths = [[p["occurrence"]] for q, p in zip(old, placed)
             if Path(q["params"]["path"]).stem in drop]
    updates = [cmd("browser.visibility", paths=paths, visible=False)]
    updates.extend(q for q in assembly() if Path(q["params"]["path"]).parent == D)
    run("saved_hang", updates, True, vf.with_suffix(".sc"))

def capture(view, scene="saved_hang"):
    execute(view, ["snapshot", "--in", D / f"{scene}.sc", "--out", D / f"{view}.png",
                   "--width", 1000, "--height", 810, "--camera", json.dumps(CAMERAS[view]),
                   "--no-grid", "--no-axes", "--quality", "coarse"], timeout=75)

def compose(view):
    from PIL import Image, ImageDraw, ImageFont
    width, height, header = 1000, 810, 98
    image = Image.new("RGB", (3*width, height+header), "#e8eff2")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype("DejaVuSans.ttf", 31)
    small = ImageFont.truetype("DejaVuSans.ttf", 21)
    titles = ["Today", "V2 · Roll-section side beam", "Hanging packs · Shallower tube"]
    labels = ["Frame B · Cover H0", "Internal packs · Cover H0", "Pack envelope provisional · 94 × 134 × 89 mm each"]
    paths = [BELLY/f"{view}_0.png", BELLY/f"{view}_2.png", D/f"{view}.png"]
    for i, (title, label, path) in enumerate(zip(titles, labels, paths)):
        x = width*i
        with Image.open(path) as shot:
            image.paste(shot.convert("RGB"), (x, header))
        draw.text((x+32, 31), title, font=font, anchor="lm", fill="#25343e")
        draw.text((x+32, 68), label, font=small, anchor="lm", fill="#42535f")
        if i:
            draw.line((x, 0, x, image.height), fill="#aab6c0", width=2)
    name = "studio" if view == "quarter" else "side"
    image.save(ROOT / "renders" / f"hang_{name}.png")

def add(a, b):
    return [x+y for x, y in zip(a, b)]

def sub(a, b):
    return [x-y for x, y in zip(a, b)]

def leg_pose(item, pose):
    # Same body axes and crank/knee coupling as fastcheck. The pushrod remains
    # parallel to the thigh and translates with the rotating crank pin.
    p = dict(item["params"])
    leg, group = p["name"].split("_")
    if group == "rollfixed":
        return item
    side = 1 if leg.endswith("L") else -1
    hip = [P["hip_px"]*(1 if leg.startswith("F") else -1), side*ROLL_Y, 0]
    r, h, k = pose[leg] if isinstance(pose, dict) else pose
    roll = rot("x", side*r)
    pitch = rot("y", h)
    folded = rot("y", h+k)
    if group == "carrier":
        matrix = p["matrix"]
        straight = [matrix[i:i+3] for i in (0,4,8)]
        transform, shift = mul(roll, straight), [0,0,0]
    elif group == "thigh":
        transform, shift = mul(roll, pitch), [0,0,0]
    elif group == "crank":
        transform, shift = mul(roll, folded), [0,0,0]
    elif group == "rod":
        pin = [P["crank_px"], side*P["rod_y"], P["crank_pz"]]
        transform = mul(roll, pitch)
        shift = apply(roll, sub(apply(folded, pin), apply(pitch, pin)))
    else:
        knee = [0,side*P["shin_split_y"],P["knee_z"]]
        transform = mul(roll, folded)
        shift = apply(roll, sub(apply(pitch, knee), apply(folded, knee)))
    p["matrix"] = mat(transform, add(hip, shift))
    return cmd("component.insert_design", **p)

def query(name, pose, withdrawal=False):
    legs = [leg_pose(q, pose) for q in script(BELLY/"standing_belly_2.json")
            if q["params"].get("name", "")[:3] in ("FL_", "FR_", "RL_", "RR_")
            and (withdrawal or not q["params"]["name"].endswith("_rollfixed"))]
    boxes = []
    for i, x in enumerate(PACK_STATIONS):
        y = PACK_WIDTH/2
        # A continuously swept box is exact for a rectangular envelope and axial travel.
        travel = PACK_WIDTH/2 + RAIL_ENGAGEMENT/2 + 2 if withdrawal else 0
        lo_y, hi_y = (-y-travel, y) if i == 0 else (-y, y+travel)
        boxes.append(box(f"Pack{i+1}", [x-PACK_LENGTH/2, lo_y, PACK_BOTTOM],
                         [x+PACK_LENGTH/2, hi_y, PACK_TOP]))
    return run(name, legs + boxes + [cmd("inspect.clearance", against=["Pack1", "Pack2"],
               nearest=2 if withdrawal else 1, clearance=6)])[-1]


def checks():
    poses = {
        "roll_in": (-62, 30, -60), "roll_out": (62, 30, -60),
        "hip_min": {leg: (0, data[3][0], -130) for leg, data in LEGS.items()},
        "hip_max": {leg: (0, data[3][1], -130) for leg, data in LEGS.items()},
        "knee_min": (0, 30, -156), "knee_max": (0, 30, -48),
        "standing_withdrawal": (0, 30, -60),
    }
    with ThreadPoolExecutor(3) as pool:
        jobs = {name: pool.submit(query, name, pose, name == "standing_withdrawal")
                for name, pose in poses.items() if len(sys.argv) == 2 or name in sys.argv[2:]}
        for name, future in jobs.items():
            data = future.result()
            near = [(entry["distance_mm"], body, entry["body"])
                    for body, entries in data["nearest"].items() for entry in entries]
            foot = min(pair for pair in near if pair[1].startswith("Foot"))
            print(name, "leg", min(near), "foot", foot,
                  "overlaps", len(data["overlaps"]), "unchecked", len(data["unchecked"]), flush=True)

if __name__ == "__main__":
    task = sys.argv[1]
    if task == "build":
        build_parts()
        saved_scene()
    elif task == "scene":
        saved_scene()
    elif task == "parts":
        build_parts()
    elif task == "render":
        with ThreadPoolExecutor(2) as pool:
            for _ in pool.map(capture, CAMERAS):
                pass
        for view in CAMERAS:
            compose(view)
    elif task == "check":
        checks()
