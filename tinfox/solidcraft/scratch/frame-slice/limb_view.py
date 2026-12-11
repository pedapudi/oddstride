#!/usr/bin/env python3
"""Export the front-left hip and its fasteners in neutral assembly coordinates."""
import json
import math
import subprocess

from model import (BUILD, CAD, HERE, ROOT, SC, CRADLE_SCREW_D, CRADLE_SCREW_L,
                   CRADLE_WASHER_OD, CRADLE_WASHER_ID, CRADLE_WASHER_T,
                   CRADLE_ROW, CRADLE_SEAT_X, assembly, bumper_path, build, c,
                   housing_path, insert, sculpt_profiles, wall_path)

VIEW = HERE / "view"
PARTS = VIEW / "limb-parts"
P = assembly.P
X, Y = (1, 0, 0), (0, 1, 0)
I = assembly.I3
HIP = (250.25, P["roll_y"], 0)
MATE = HIP[0] + P["hx0"]
ROLL_OUTPUT = HIP[0] + P["mface"]
PITCH_OUTPUT = HIP[1] + P["hip_out_y"]
RX = assembly.rot("y", 90)
RY = assembly.mul(assembly.rot("x", -90), assembly.rot("z", assembly.clock("hip", 90)))
FIXED, BEARING, ROLL = "Fixed to the body", "Roll bearings", "Turns with roll"
GREY, WARM, COOL = "#aab5bf", "#b78458", "#6b97ab"


def plus(a, b):
    return tuple(x + y for x, y in zip(a, b))


def along(axis, distance):
    return tuple(value * distance for value in axis)


def retain_motor_end(stem, positive):
    # The manufacturer's RS06 STEP is one merged solid. Use the motor-library
    # envelope and part its visible pilot at the stator face for this illustration.
    half_height = 28
    stator_plane = -P["roll_m_proud"]
    cut_z = stator_plane + (-half_height if positive else half_height)
    return build(stem, [
        c("solid.box", name="Separate at stator face", center=[0, 0, cut_z],
          length=92, width=92, height=2 * half_height, operation="cut", targets=["RS06"]),
    ], BUILD / "rs06_envelope.sc")


def front_corner():
    commands = []
    manifest = []

    def item(key, title, group, colour, movement, geometry, bodies, note=""):
        commands.extend(geometry)
        manifest.append(dict(id=key, title=title, group=group, colour=colour,
                             movement=movement, bodies=bodies, note=note))

    def source(key, title, group, colour, movement, path, body, at=HIP, rotation=I, note=""):
        item(key, title, group, colour, movement,
             [insert(path, key, at, rotation)], [body], note)

    def stock(key, title, group, colour, movement, part, body, at=HIP, rotation=I, note=""):
        source(key, title, group, colour, movement, BUILD / f"{part}.sc",
               body, at, rotation, note)

    def screw(key, title, group, head, direction, diameter, length, movement):
        head_radius = {3: 2.75, 4: 3.5, 5: 4.25, 6: 5}[diameter]
        tip = plus(head, along(direction, -length))
        # Show the screw at the mating datums, with a clearance for the
        # unmodelled male thread and a separate socket in the head.
        item(key, title, group, WARM if group == FIXED else "#b7a4ce", movement, [
            c("solid.cylinder", name=key, body_name=key, base=tip, axis=direction,
              diameter=diameter - .9, height=length, operation="new"),
            c("solid.cylinder", name=key + " head", base=head, axis=direction,
              radius=head_radius, height=diameter, operation="join", targets=[key]),
            c("solid.cylinder", name=key + " socket", base=plus(head, along(direction, diameter*.45)),
              axis=direction, diameter={3: 2.5, 4: 3, 5: 4, 6: 5}[diameter], height=diameter,
              operation="cut", targets=[key]),
        ], [key])

    def ring(key, title, base, od, bore, thickness, movement):
        item(key, title, FIXED, "#dbb080", movement, [
            c("solid.cylinder", name=key, body_name=key, base=base, axis=X,
              diameter=od, height=thickness, operation="new"),
            c("solid.cylinder", name=key + " bore", base=plus(base, (-1, 0, 0)),
              axis=X, diameter=bore, height=thickness + 2, operation="cut", targets=[key]),
        ], [key])

    from model import FRAME_REVISION
    wall = wall_path('wall_front')
    stop = CAD / f"{FRAME_REVISION}_stop.sc"
    source("end-wall", "Front end wall", FIXED, "#647888", (0, 0, 0), wall, "Wall", (0, 0, 0),
           note="The two milled ear pockets locate the limb and pass shear into the wall.")
    source("roll-stop", "Bolt-on roll stop", FIXED, "#548ab3", (118, 0, 0), stop, "Stop", (0, 0, 0),
           note="Its tongue transfers load into its wall pocket. The original metal lands set the hard travel limits.")
    for side,end in sculpt_profiles.PAD_POSITIONS:
        suffix = f"{side:+}_{end:+}"
        y,z = sculpt_profiles.face_yz(side,end,sculpt_profiles.PAD_SCREW_R,sculpt_profiles.PAD_SCREW_N)
        source(f"bumper-{suffix}","Stationary TPU roll bumper",FIXED,"#e69a42",(155,side*20,end*20),
               bumper_path(side,end),sculpt_profiles.pad_name(side,end),(0,0,0),
               note="The pad slides out along the roll axis after removing its M3 screw. The metal spacer carries the screw clamp.")
        ring(f"bumper-spacer-{suffix}","Bumper M3 steel spacer",(sculpt_profiles.PAD_TAB_X,y,z),
             5,3.3,3,(182,side*20,end*20))
        ring(f"bumper-washer-{suffix}","Bumper M3 flat washer",(sculpt_profiles.PAD_ACCESS_X,y,z),
             7,3.3,.5,(200,side*20,end*20))
        screw(f"bumper-screw-{suffix}","Bumper M3 × 8 screw",FIXED,
              (sculpt_profiles.PAD_ACCESS_X+.5,y,z),X,3,8,(221,side*20,end*20))
    for i, sign in enumerate((-1, 1), 1):
        head = (MATE + 21.95, 0, sign * 22)
        ring(f"stop-washer-{i}", f"Stop hardened washer {i}", head,
             9, 4.3, .8, (146, 0, 0))
        screw(f"stop-screw-{i}", f"Stop M4 × 35 screw {i}", FIXED,
              plus(head,(.8,0,0)), X, 4, 35, (168, 0, 0))
        seat = (CRADLE_SEAT_X, CRADLE_ROW, sign * P["ear_z"])
        ring(f"cradle-washer-{i}", f"Cradle M{CRADLE_SCREW_D} hardened washer {i}", seat,
             CRADLE_WASHER_OD, CRADLE_WASHER_ID, CRADLE_WASHER_T, (150, 0, 0))
        screw(f"cradle-screw-{i}", f"Cradle M{CRADLE_SCREW_D} × {CRADLE_SCREW_L} screw {i}", FIXED,
              plus(seat, (CRADLE_WASHER_T, 0, 0)), X, CRADLE_SCREW_D, CRADLE_SCREW_L, (195, 0, 0))

    motor_at = (ROLL_OUTPUT, HIP[1], 0)
    source("roll-stator", "RS06 roll stator and case", FIXED, "#697b8c", (-91, 0, 0),
           retain_motor_end("Limb_RS06_stator", False), "RS06", motor_at, RX)
    source("roll-output", "RS06 roll rotor / output", ROLL, "#ebae60", (54, 0, 0),
           retain_motor_end("Limb_RS06_output", True), "RS06 (2)", motor_at, RX,
           "The illustrated output pilot shows the visible rotating interface. Internal motor parts are omitted.")
    source("roll-housing", "Roll cradle housing and ears", FIXED, COOL, (81, 0, 0),
          housing_path(), "RollHousing", note="The ear keys seat in the wall, and two screws clamp the shoulder.")
    stock("roll-retainer", "Roll bearing retainer", FIXED, "#719c83", (232, 0, 0),
          "roll_retainer", "RollRetainer", note="The eight M3 screws run through the housing into the motor case.")
    for i, distance in enumerate((0, P["brg_w"] + P["brg_gap"]), 1):
        stock(f"bearing-{i}", ("Inboard" if i == 1 else "Outboard") + " 6810 bearing",
              BEARING, GREY if i == 1 else "#dee0c0", (118 if i == 1 else 193, 0, 0),
              "brg_6810", "Brg6810" + (" (2)" if i == 2 else ""),
              (MATE + distance, HIP[1], 0), RX,
              "The outer ring stays with the cradle. The inner ring follows the journal.")
    item("outer-spacer", "Outer-ring spacer", FIXED, "#879eaf", (152, 0, 0),
         [insert(BUILD / "roll_stock.sc", "roll-stock", HIP)], ["RollOuterSpacer"])
    item("inner-spacer", "Inner-ring spacer", ROLL, "#db9e6b", (160, 0, 0), [],
         ["RollInnerSpacer"])
    item("clamp-washer", "Roll output clamp washer", ROLL, "#d2c19c", (91, 0, 0), [],
         ["RollClampWasher"])
    source("carrier", "Carrier, journal and stop fingers", ROLL, "#c88256", (307, 0, 0),
          CAD / "JointCarrier.sc", "Carrier", note="The metal finger meets the stationary TPU first, then the original metal stop land.")
    rs06 = ROOT / "purchased/rs06_step.sc"
    source("pitch-motor", "RS06 hip-pitch motor", ROLL, "#9f89bb", (307, -72, 0),
           rs06, "RS06 (3)", (HIP[0], PITCH_OUTPUT, 0), RY)

    for i in range(8):
        a = math.radians(22.5 + i * 45)
        r = P["roll_m_bc_r"]
        screw(f"roll-m3-{i+1}", f"Retainer M3 × 35 screw {i+1}", FIXED,
              (ROLL_OUTPUT + 35 - 7 - P["roll_m_proud"], HIP[1] + r * math.cos(a), r * math.sin(a)),
              X, 3, 35, (267, 0, 0))
        r = P["hip_m_bc_r"]
        screw(f"pitch-m3-{i+1}", f"Pitch motor M3 × 10 screw {i+1}", ROLL,
              (HIP[0] + r * math.cos(a), HIP[1] + P["hip_seat_y"] + 2.6, r * math.sin(a)),
              Y, 3, 10, (307, 44, 0))
    for i in range(6):
        a = P["carrier_os_a"] + i * math.pi / 3
        r = P["output_bc_r"]
        screw(f"roll-m4-{i+1}", f"Roll output M4 × 30 screw {i+1}", ROLL,
              (HIP[0] + P["journal_seat_x"], HIP[1] + r * math.cos(a), r * math.sin(a)),
              X, 4, 30, (358, 0, 0))
        a = i * math.pi / 3
        screw(f"pitch-m4-{i+1}", f"Thigh output M4 × 15 screw {i+1}", ROLL,
              (HIP[0] + r * math.cos(a), PITCH_OUTPUT + P["hub_t"], r * math.sin(a)),
              Y, 4, 15, (307, 158, 0))

    thigh_at = (HIP[0], PITCH_OUTPUT, 0)
    for key, title, colour, distance, part, body in (
        ("thigh-inner", "Thigh inner hub", "#d0ad8b", 85, "thigh_inner", "ThighInner"),
        ("thigh-outer", "Thigh outer cheek", "#e09c6f", 134, "thigh_outer", "ThighOuter"),
        ("thigh-fork-inner", "Inner thigh fork plate", "#a1a1c1", 85, "thigh_fork_plate", "ThighForkPlate"),
        ("thigh-fork-outer", "Outer thigh fork plate", "#b7a8b6", 134, "thigh_fork_plate", "ThighForkPlate (2)"),
        ("knee-ring", "Knee stator ring", "#bd987c", 111, "knee_stator_ring", "KneeStatorRing"),
    ):
        at = plus(thigh_at, (0, 39, 0)) if key == "thigh-fork-outer" else thigh_at
        stock(key, title, ROLL, colour, (307, distance, 0), part, body, at)
    source("knee-motor", "RS06 knee motor", ROLL, "#aa9f82", (307, 105, 0), rs06,
           "RS06 (4)", plus(thigh_at, (0, P["knee_motor_face_y"], 0)),
           assembly.mul(assembly.rot("x", -90),
                        assembly.rot("z", assembly.clock("knee", math.degrees(P["knee_port_a"])))))
    return commands, manifest


def main():
    PARTS.mkdir(exist_ok=True)
    commands, manifest = front_corner()
    corner = build("LimbCorner", commands)
    measured = subprocess.check_output([str(SC), "exec", "--in", str(corner), "inspect.measure",
                                        '{"names_only":true}'], cwd=HERE, text=True)
    names = {body["name"] for body in json.loads(measured)["bodies"]}
    missing = {name for item in manifest for name in item["bodies"]} - names
    if missing:
        raise ValueError(f"Missing bodies {sorted(missing)}. Available bodies {sorted(names)}")
    exports = [
        c("file.export", path=str(PARTS / f'{item["id"]}.glb'), format="glb",
          bodies=item["bodies"], hierarchy=False, chord=.12)
        for item in manifest
    ]
    recipe = CAD / "LimbExports.json"
    recipe.write_text(json.dumps({"commands": exports}, indent=2) + "\n")
    subprocess.run([str(SC), "run", str(recipe), "--in", str(corner), "--quiet"], cwd=HERE, check=True)
    for item in manifest:
        del item["bodies"]
    (VIEW / "limb-parts.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    main()
