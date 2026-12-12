#!/usr/bin/env python3
"""Assemble the frame-slicing study from the shared E parts and private service details."""
import json
import struct
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CAD = HERE / "cad"
BUILD = ROOT / "build"
SC = ROOT / "bin" / "sc"
FRAME_REVISION = "Pocketed"
sys.path.insert(0, str(ROOT))
# assemble.py uses sys.argv for its frame and motor selection.
import assemble as assembly
import sculpt_profiles

WIDTH = 60
HEIGHT = 30
POCKET_X = 84
POCKET_Z = -31
SIDE = 70
# x, width along X, thickness along Y, and mated length along Z, in mm.
PLUGS = ((63.5, 16, 8.2, 28), (81.5, 16, 8.2, 28), (98.8, 16, 8.2, 28), (110.4, 6, 6, 20))
CAMERA = {
    "frame": ([6, 0, -2], 1410, -0.88, 0.48, 0.34),
    "exploded": ([0, 0, 5], 1680, -0.76, 0.48, 0.34),
    "service": ([45, -62, -110], 2010, -0.91, 0.39, 0.34),
    "pocket": ([86, -65, -28], 405, 0.32, 0.24, 0.39),
    "motor": ([43, 0, 0], 680, -0.49, 0.29, 0.38),
    "edges": ([56, 0, 32], 810, -0.88, 0.66, 0.38),
    "wall-stop": ([180, 0, 6], 355, -1.13, 0.23, 0.40),
    "inside-covers": ([0, 0, 3], 1250, -0.91, 0.64, 0.39),
}
STOP_FACE_X = 173.8
# Pull the cradle clear of everything that enters the wall before sliding it
# sideways. The ring's bearing pilot reaches about 5.6 mm into the motor window,
# deeper than the 5 mm flat ear pads (and level with the old 5.5 mm keys).
RELEASE_MM = 6.6
RECESSED_CRADLE = True
if RECESSED_CRADLE:
    CRADLE_SCREW_D, CRADLE_SCREW_L = 6, 30
    CRADLE_WASHER_OD, CRADLE_WASHER_ID, CRADLE_WASHER_T = 12, 6.4, 1.6
    CRADLE_ROW = sculpt_profiles.M6_ROW
    # Flat keys deepen the counterbore by the pad depth (cradle_m6.DROP).
    CRADLE_SEAT_X = (STOP_FACE_X + sculpt_profiles.M6_EAR_T - sculpt_profiles.M6_RECESS_DEPTH
                     - (sculpt_profiles.FLAT_EAR_DEPTH if sculpt_profiles.FLAT_KEYS and not sculpt_profiles.FLAT_BACK else 0))
    SERVICE_ROLL = sculpt_profiles.M6_SERVICE_ROLL
else:
    CRADLE_SCREW_D, CRADLE_SCREW_L = 5, 35
    CRADLE_WASHER_OD, CRADLE_WASHER_ID, CRADLE_WASHER_T = 15, 5.3, 1.2
    CRADLE_ROW, CRADLE_SEAT_X, SERVICE_ROLL = 15, 189.8, 0

TRANSLUCENT_SKIN = ("Belly", "Nose", "Lid", "Brow", "Dock", "TunnelFront", "TunnelRear",
                    "TTrack", "TTrack (2)", "Pack", "Pack (2)", "RubberBase", "RubberBase (2)")


def c(command, **params):
    return {"command": command, "params": params}


def box(name, x, y, z, dx, dy, dz, color):
    return [
        c("solid.box", body_name=name, name=name, center=[x, y, z],
          length=dx, width=dy, height=dz),
        c("appearance.assign", bodies=[name], color=color),
    ]


def insert(path, name, shift=(0, 0, 0), rotation=None):
    rotation = assembly.I3 if rotation is None else rotation
    return c("component.insert_design", path=str(path), name=name, matrix=assembly.mat(rotation, shift))


def build(name, commands, base=None, render_only=False):
    recipe, design = CAD / f"{name}.json", CAD / f"{name}.sc"
    recipe.write_text(json.dumps({"commands": commands}, indent=2) + "\n")
    args = [str(SC), "run", str(recipe), "--quiet", "--save", str(design)]
    if base:
        args += ["--in", str(base)]
    if render_only:
        args += ["--allow-errors"]
    subprocess.run(args, cwd=ROOT, check=True)
    return design


def frame_recipe(part):
    return sculpt_profiles.recipe(part)


def revised_housing(rs02=False):
    name = "PocketRS02Housing" if rs02 else "PocketRS06Housing"
    original = BUILD / "v_rs02roll/roll_housing.sc" if rs02 else BUILD / "roll_housing.sc"
    # The key floor and ear shoulder share the clamp reaction. Finish-fit the
    # two faces together so the inner toe has a broad compression land.
    depth = sculpt_profiles.EAR_DEPTH
    keys = sculpt_profiles.ear_insets("RollHousing",f"hx0 - {depth} mm",depth+.6,"join",local_y=-68)
    # Open between the ears and outside the bearing seats. The relief reaches
    # past the stop's Z=±15.13 cheek tangency and clears its 21.45 mm tip.
    release = sculpt_profiles.locating_box("Stop service relief", "RollHousing",
        "hx0 - 1 mm", 34, (-75,-45.35), (-15.4,15.4), 3, "cut")
    return build(name, keys+release, original)


def revised_carrier():
    "Build the widened and reinforced fingers on the original carrier datums."
    recipe = json.loads((ROOT/"parts/carrier.json").read_text())["commands"]
    changes = {"ca_lr2": "ca_lr1 + 4.5 mm", "ca_ra1": "ca_th1 + 14 deg"}
    # Reference the wider working face to the common wall mating plane.
    changes['ca_lx0'] = f'hx0 + {sculpt_profiles.STOP_BACK_X-sculpt_profiles.STOP_MATE_X:.2f} mm'
    for command in recipe:
        params = command["params"]
        if command["command"]=="parameters.add" and params["name"] in changes:
            params["expression"] = changes[params["name"]]
    import tinfox_params
    return build("JointCarrier", tinfox_params.resolve_picks(tinfox_params.commands()+recipe))


def machined_parts():
    if RECESSED_CRADLE:
        from cradle_m6 import wall
        parts = {part:wall(part) if part.startswith('wall') else build(f'{FRAME_REVISION}_{part}',frame_recipe(part))
                 for part in sculpt_profiles.PARTS}
    else:
        parts = {part:build(f'{FRAME_REVISION}_{part}',frame_recipe(part)) for part in sculpt_profiles.PARTS}
    if sculpt_profiles.ONE_PIECE_TOP:
        from top_one_piece import build_top
        parts["deck"] = build_top()
    return parts


def machined_parts_paths():
    """The built machined parts, without rebuilding them."""
    parts = {part: wall_path(part) if part.startswith('wall') else CAD / f'{FRAME_REVISION}_{part}.sc'
             for part in sculpt_profiles.PARTS}
    if sculpt_profiles.ONE_PIECE_TOP:
        parts["deck"] = CAD / "OnePieceTop.sc"
    return parts


def wall_path(part):
    return CAD / (f'M6_{part}_rt.sc' if RECESSED_CRADLE else f'{FRAME_REVISION}_{part}.sc')


def housing_path(motor='RS06'):
    return CAD / (f'M6_{motor}_housing.sc' if RECESSED_CRADLE else f'Pocket{motor}Housing.sc')


def bumper_path(side, end):
    return CAD/f"Bumper_{side:+}_{end:+}.sc"


def make_bumpers():
    for side,end in sculpt_profiles.PAD_POSITIONS:
        build(bumper_path(side,end).stem,sculpt_profiles.bumper_recipe(side,end))


def bumpers(shift=(0,0,0), rotation=None):
    return [insert(bumper_path(side,end),sculpt_profiles.pad_name(side,end),shift,rotation)
            for side,end in sculpt_profiles.PAD_POSITIONS]


def baseline_parts():
    from edge_parts import recipe

    parts = {name: CAD / f"Edge_{name}.sc" for name in sculpt_profiles.PARTS}
    for name, design in parts.items():
        if not design.exists():
            build(f"Edge_{name}", recipe(name))
    return parts


def hatch_openings():
    commands = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            suffix = f"{sx:+d}{sy:+d}"
            name = f"Hatch{suffix}"
            x, z = sx * POCKET_X, POCKET_Z
            commands += [
                c("sketch.create", plane="XZ", offset=sy * SIDE - 8, name=name),
                c("sketch.rectangle.rounded", p0=[x - WIDTH / 2, -z - HEIGHT / 2],
                  p1=[x + WIDTH / 2, -z + HEIGHT / 2], radius=3),
                c("sketch.finish"),
                c("solid.extrude", sketch=name, distance=16, operation="cut",
                  targets=["Belly"], name=f"{name}Cut"),
            ]
    return build("ServiceBelly", commands, BUILD / "chassis_e_belly_rt.sc")


def cover_block():
    # Flush insert with clearance at the edges. Mounting and seals are design details.
    return build("HatchCover", [
        c("sketch.create", plane="XZ", offset=-SIDE, name="CoverProfile"),
        c("sketch.rectangle.rounded", p0=[-WIDTH / 2 + .5, -HEIGHT / 2 + .5],
          p1=[WIDTH / 2 - .5, HEIGHT / 2 - .5], radius=2.5),
        c("sketch.finish"),
        c("solid.extrude", sketch="CoverProfile", distance=2.4, body_name="Cover", name="Cover"),
        c("appearance.assign", bodies=["Cover"], color="#535d64"),
    ])


def pocket(sx, sy, open_plugs):
    # The mated plugs lie along Z in the thin gap behind the flank.
    # Both halves draw out together on pigtails before separating outside.
    sides = []
    for i, (x, width, thick, length) in enumerate(PLUGS, 1):
        tag = "CAN" if i == 4 else f"Power{i}"
        key = f"{tag}_{sx:+d}{sy:+d}"
        y = sy * (84 if open_plugs else 63)
        gap = 6 if open_plugs else 0
        sides += box(f"{key}_socket", sx*x, y, POCKET_Z + length/4 + gap,
                     width, thick, length/2, "#82949d")
        sides += box(f"{key}_plug", sx*x, y, POCKET_Z - length/4 - gap,
                     width, thick, length/2, "#e1ac53")
    return sides


def roll_parts(corner, move=(0, 0, 0), motor=True):
    sx, sy, rotation, _ = assembly.LEGS[corner]
    hip = (sx * 250.25 + move[0], sy * 68 + move[1], move[2])
    parts = [insert(housing_path(), f"{corner}_roll_housing", hip, rotation),
             insert(BUILD/"roll_retainer.sc", f"{corner}_roll_retainer", hip, rotation)]
    if motor:
        motor_xyz = (hip[0] - sx * 78.5, hip[1], hip[2])
        parts.append(insert(ROOT / "purchased/rs06_step.sc", f"{corner}_RS06", motor_xyz,
                            assembly.mul(rotation, assembly.rot("y", 90))))
    return parts


def bare_frame(parts, explode=False):
    offsets = {
        "EndFrameFront": (37, 0, 0), "EndFrameRear": (-37, 0, 0),
        "StopFront": (83, 0, 0), "StopRear": (-83, 0, 0),
        "Floor": (0, 0, -63), "Deck": (0, 0, 49), "Spine": (0, 0, 98),
    } if explode else {}
    manifest = json.loads((ROOT / "frames/E_FLAT.json").read_text())["parts"]
    commands = []
    for e in manifest[:7]:
        if e["name"] == "Spine" and sculpt_profiles.ONE_PIECE_TOP:
            continue
        rotation = assembly.rot("z", e.get("rot_z_deg", 0))
        path = parts[e["part"].removeprefix("chassis_ev_")]
        shift = offsets.get(e["name"], (0, 0, 0))
        commands.append(insert(path, e["name"], shift, rotation))
        if e["name"] in ("StopFront","StopRear") and path.stem.startswith(FRAME_REVISION):
            commands += bumpers(shift,rotation)
    return commands


def installed_skin(belly, cover, open_corner=None):
    commands = []
    manifest = json.loads((ROOT / "frames/E.json").read_text())["parts"]
    included = {"Belly", "Nose", "Lid", "Brow", "Dock", "TunnelFront", "TunnelRear",
                "TrackRight", "TrackLeft", "PackRight", "PackLeft", "Fans", "Boards",
                "Pdn2Carrier", "LidarL2", "StereoCamera"}
    for e in manifest:
        name = e.get("name")
        if name not in included:
            continue
        path = BUILD / f"{e['part']}.sc"
        roundtrip = BUILD / f"{e['part']}_rt.sc"
        if roundtrip.exists():
            path = roundtrip
        if name == "Belly":
            path = belly
        params = {"path": str(path), "name": name}
        if "matrix" in e:
            params["matrix"] = e["matrix"]
        elif e.get("rot_z_deg"):
            params["matrix"] = assembly.mat(assembly.rot("z", e["rot_z_deg"]))
        commands.append(c("component.insert_design", **params))
    for sx, sy, _, _ in assembly.LEGS.values():
        opened = (sx, sy) == open_corner
        commands += pocket(sx, sy, opened)
        commands += [insert(cover, f"ServiceCover_{sx:+d}{sy:+d}",
                            (sx * POCKET_X, sy * (25 if opened else 0), POCKET_Z - (38 if opened else 0)),
                            assembly.rot("z", 180 if sy == 1 else 0))]
    return commands


def front_right_leg(roll=0):
    assembly.ASM = CAD
    assembly.FRAME = "E"
    assembly.P["hip_px"] = 250.25
    groups = {
        "roll_fixed": assembly.group_roll_fixed,
        "carrier_group": assembly.group_carrier,
        "thigh_group_R": lambda: assembly.group_thigh(-1),
        "crank_group_R": lambda: assembly.group_crank(-1),
        "rod_group_R": lambda: assembly.group_rod(-1),
        "shin_group_R": lambda: assembly.group_shin(-1),
    }
    carrier = revised_carrier()
    for name, group in groups.items():
        features = group()
        if name == "roll_fixed":
            for feature in features:
                if Path(feature["params"].get("path","")).stem == "roll_housing":
                    feature["params"]["path"] = str(housing_path())
        if name == "carrier_group":
            for feature in features:
                if Path(feature["params"].get("path","")).stem == "carrier":
                    feature["params"]["path"] = str(carrier)
        build(name, features)
    commands = assembly.leg_commands("FR", "unused")
    sources = [entry for entry in commands if entry["command"] == "component.insert_design"]
    joints = [entry for entry in commands if entry["command"] in {"joint.create", "joint.dynamics"}]
    pose=assembly.pose_commands("FR")
    pose[-1]['params']['value']=roll
    return build("FrontRightLegService" if roll else "FrontRightLeg", sources + [
        c("occurrence.ground", occurrence="FR_rollfixed:1", grounded=True)
    ] + joints + pose)


def snap(stem, design, translucent=()):
    target, distance, yaw, pitch, fov = CAMERA[stem]
    subprocess.run([str(SC), "snapshot", "--in", str(design), "--out", str(HERE / f"{stem}.png"),
                    "--camera", json.dumps(dict(target=target, distance=distance, yaw=yaw, pitch=pitch, fov=fov)),
                    "--no-grid", "--no-axes", "--width", "1440", "--height", "900",
                    "--quality", "normal",
                    *[option for name in translucent for option in
                      ("--body", f"{name}:opacity=0.19")]],
                   cwd=ROOT, check=True)


def motor_detail():
    # On the bench the motor withdraws along its own axis, away from the bearing housing.
    # The carrier journal and bearing stack are shown in assembly order with extra spacings.
    shift = (150, 0, 0)
    commands = [
        insert(ROOT / "purchased/rs06_step.sc", "RS06 withdrawing", (-31, 0, 0), assembly.rot("y", 90)),
        insert(housing_path(), "RS06 cradle", (96, 0, 0)),
        insert(BUILD / "roll_retainer.sc", "Bearing retainer", (130, 0, 0)),
        insert(BUILD / "brg_6810.sc", "Inner 6810", (50, 0, 0), assembly.rot("y", 90)),
        insert(BUILD / "brg_6810.sc", "Outer 6810", (65, 0, 0), assembly.rot("y", 90)),
        insert(CAD / "JointCarrier.sc", "Carrier and common output journal", shift),
    ]
    return commands


def export_review_scene(stem, design, translucent=()):
    view = HERE / "view"
    view.mkdir(exist_ok=True)
    path = view / f"{stem}.glb"
    params = {"path": str(path), "format": "glb", "chord": .15}
    subprocess.run([str(SC), "exec", "--in", str(design), "file.export", json.dumps(params)],
                   cwd=ROOT, check=True)
    if translucent:
        translucent_glb(path, translucent)


def translucent_glb(path, names):
    """Carry the cover opacity into GLB, which SolidCraft 0.55 exports opaque."""
    original = path.read_bytes()
    length, tag = struct.unpack_from("<I4s", original, 12)
    assert tag == b"JSON"
    data = json.loads(original[20:20+length])
    materials, meshes = data["materials"], data["meshes"]
    changed = set()
    replacements = {}
    for node in data["nodes"]:
        if node.get("name") not in names or "mesh" not in node:
            continue
        if node["mesh"] in changed:
            continue
        changed.add(node["mesh"])
        # Duplicate the material because the cover and an interior part can
        # otherwise share the same original material index.
        for primitive in meshes[node["mesh"]]["primitives"]:
            idx = primitive["material"]
            if idx not in replacements:
                mat = materials[idx]
                pbr = mat["pbrMetallicRoughness"].copy()
                pbr["baseColorFactor"] = [*pbr["baseColorFactor"][:3], .23]
                replacements[idx] = len(materials)
                materials.append({**mat, "pbrMetallicRoughness": pbr, "alphaMode": "BLEND"})
            primitive["material"] = replacements[idx]
    assert changed
    document = json.dumps(data, separators=(",", ":")).encode()
    document += b" " * (-len(document) % 4)
    binary = original[20+length:]
    path.write_bytes(struct.pack("<4sIII4s", b"glTF", 2, 20+len(document)+len(binary),
                                 len(document), b"JSON") + document + binary)


def frame_views(parts, belly, cover, leg):
    structure = bare_frame(parts)
    shell = installed_skin(belly, cover, open_corner=(1, -1))
    cad = {
        "frame": build("Frame", structure + sum([roll_parts(k) for k in assembly.LEGS], [])),
        "exploded": build("Exploded", bare_frame(parts, True) + roll_parts("FR", (36, -86, -2))),
        "service": build("Service", structure + shell
                         + sum([roll_parts(k) for k in ("FL", "RL", "RR")], [])
                         + [insert(leg, "FR limb out", (RELEASE_MM, -150, 0))]),
        "edges": build("Edges", structure),
        "wall-stop": build("WallStop", [
            insert(parts["wall_front"], "Front wall"),
            insert(parts["stop"], "Front stop"),
        ] + bumpers()),
        "inside-covers": build("InsideCovers", structure + installed_skin(belly, cover)),
    }
    for stem, design in cad.items():
        snap(stem, design, TRANSLUCENT_SKIN if stem == "inside-covers" else ())
    export_review_scene("frame", cad["frame"])
    export_review_scene("inside-covers", cad["inside-covers"], TRANSLUCENT_SKIN)


def main():
    CAD.mkdir(exist_ok=True)
    belly, cover = hatch_openings(), cover_block()
    parts = machined_parts()
    make_bumpers()
    if RECESSED_CRADLE:
        from cradle_m6 import housing
        for motor in ('RS06','RS02'):
            housing(motor)
    else:
        revised_housing()
        revised_housing(rs02=True)
    leg = front_right_leg()
    if SERVICE_ROLL:
        leg = front_right_leg(SERVICE_ROLL)
    frame_views(parts, belly, cover, leg)
    snap("motor", build("Motor", motor_detail()))
    snap("pocket", build("Pocket", installed_skin(belly, cover, open_corner=(1, -1))))


if __name__ == "__main__":
    main()
