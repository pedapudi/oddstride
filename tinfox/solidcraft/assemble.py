#!/usr/bin/env python3
"""Generate and build the Tinfox assemblies from the built part designs.

  ./assemble.py groups          rigid groups (one design per moving link) -> build/asm_D/*.sc
  ./assemble.py leg             front-left leg on the front end frame      -> build/asm_D/leg.sc
  ./assemble.py tinfox          whole robot with 12 driven joints          -> build/asm_D/tinfox.sc
  ./assemble.py sim             tree version with mimic joints for URDF     -> build/asm_D/tinfox_sim.sc
  ./assemble.py export          export/urdf/tinfox.urdf and export/mjcf/tinfox.xml
  ./assemble.py all
  ./assemble.py --frame=A all   the same robot on the frame A body (frames/A.json) -> build/asm_A/
  ./assemble.py --frame=B all   superseded frame B body -> build/asm/
  TINFOX_URDF_CHORD=0.6 ./assemble.py export   mesh chord (mm) for the exported STLs; chassis E needs 0.6 to stay under MuJoCo's 200000-face limit
  TINFOX_ASM_TAG=x ./assemble.py ...   write to build/asm_D_x/ (private output)
  ./assemble.py --lite all      same without bearings, spacers and sleeves -> build/asm_lite_D/
                                (their line-to-line fits read as contact in mesh-based motion checks)
  TINFOX_PARAMS=params_rs06.json ./assemble.py ...   motor-complex variant (tinfox_params.py): parts from
                                build/v_rs06/ then build/, output build/asm..._rs06/

Each rigid group is a design that links its parts (and purchased parts) in place. The
top-level assemblies link each group once per leg and add the joints. The command
scripts that are run are also written to assemblies/*.json so they can be read, diffed
and replayed with `bin/sc run`.
"""
import json, math, pathlib, re, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import tinfox_params
SC = str(ROOT / "bin" / "sc")
BUILD = ROOT / "build"
VBUILD = tinfox_params.build_dir()          # variant parts (== BUILD without an overlay)
VTAG = tinfox_params.variant_tag()
LITE = "--lite" in sys.argv          # leave out bearings, spacers and sleeves (line-to-line fits) for motion checks
if LITE:
    sys.argv.remove("--lite")
import os
FRAME = "D"                          # body frame variant: frames/<FRAME>.json lists the body parts
for a in list(sys.argv):
    if a.startswith("--frame="):
        FRAME = a.split("=", 1)[1].upper(); sys.argv.remove(a)
TAG = os.environ.get("TINFOX_ASM_TAG", "")   # private output folder for an agent: build/asm_<tag>...
ASM = BUILD / ("asm" + ("_lite" if LITE else "") + ("" if FRAME == "B" else f"_{FRAME}") + (f"_{VTAG}" if VTAG else "")
              + (f"_{TAG}" if TAG else ""))
FIT_HARDWARE = ("brg_6810", "brg_6201", "roll_stock", "knee_stock", "pivot_sleeve", "rocker_pin")
MEM_KB = 20_000_000


# ---------- parameters (evaluated here only to place parts and joints) ----------
def load_params():
    return tinfox_params.values()       # motor sets + params.json (+ overlay); mm and radians


P = load_params()
MOTORS = {j: tinfox_params.motors()[m] for j, m in tinfox_params.selection().items()}   # library entry per joint
YO = P["hip_out_y"]                 # hip output plane: thigh, crank, rod and shin groups sit YO outboard of the leg frame


# ---------- small rigid-transform helpers (row-major 3x4) ----------
def rot(axis, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    c, s = round(c, 12), round(s, 12)
    return {"x": [[1, 0, 0], [0, c, -s], [0, s, c]],
            "y": [[c, 0, s], [0, 1, 0], [-s, 0, c]],
            "z": [[c, -s, 0], [s, c, 0], [0, 0, 1]]}[axis]


I3 = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]


def mat(R=I3, t=(0, 0, 0)):
    return [R[0][0], R[0][1], R[0][2], t[0], R[1][0], R[1][1], R[1][2], t[1], R[2][0], R[2][1], R[2][2], t[2]]


def mul(A, B):
    return [[round(sum(A[i][k] * B[k][j] for k in range(3)), 12) for j in range(3)] for i in range(3)]


def apply(R, v):
    return [sum(R[i][j] * v[j] for j in range(3)) for i in range(3)]


# ---------- running scripts ----------
def run(name, commands, save, outs=(), results=False):
    generated = ASM / "recipes" if FRAME == "D" else ROOT / "scratch"
    script_dir = generated if (LITE or TAG) else ROOT / "assemblies"
    script_dir.mkdir(parents=True, exist_ok=True)
    script = script_dir / f"{name}{'-lite' if LITE else ''}{'-' + FRAME if FRAME != 'B' else ''}{'-' + TAG if TAG else ''}.json"
    script.write_text(json.dumps({"commands": commands}, indent=1))
    args = [SC, "run", str(script), "--quiet", "--save", str(save)]
    for o in outs:
        args += ["--out", str(o)]
    jout = None
    if results:
        jout = generated / f"{name}{'-' + FRAME if FRAME != 'B' else ''}{'-' + TAG if TAG else ''}-results.json"
        jout.parent.mkdir(parents=True, exist_ok=True)
        args += ["--results", "--json-out", str(jout)]
    t = time.time()
    r = subprocess.run(["bash", "-c", f"ulimit -v {MEM_KB}; exec \"$@\"", "sc"] + args,
                       text=True, capture_output=True, cwd=ROOT)
    dt = time.time() - t
    print(f"{name}: {'ok' if r.returncode == 0 else 'FAILED'} in {dt:.1f} s")
    if r.returncode != 0:
        print(r.stderr.strip()[-3000:])
        sys.exit(1)
    return json.loads(jout.read_text()) if jout else None


def insert(part, name=None, m=None, reuse=False):
    if LITE and part.replace("_R", "") in FIT_HARDWARE:
        return None
    path = VBUILD / f"{part}_rt.sc"         # STEP round-trip copy, when build.py made one (see build.py)
    for cand in (VBUILD / f"{part}.sc", BUILD / f"{part}_rt.sc", BUILD / f"{part}.sc"):
        if path.exists():
            break
        path = cand
    if not path.exists():
        path = ROOT / "purchased" / f"{part}.sc"
    if not path.exists():
        # a missing part must stop the build: a silently incomplete robot makes every check look clear
        sys.exit(f"assemble.py: part `{part}` has no build (looked in build/ and purchased/); run ./build.py first")
    p = {"path": str(path)}
    if name:
        p["name"] = name
    if m is not None:
        p["matrix"] = m
    if reuse:
        p["reuse"] = True
    return {"command": "component.insert_design", "params": p}


# ---------- rigid groups ----------
def motor_part(joint):
    """the joint's motor model (motors.json): the envelope in lite builds, the maker's solid otherwise"""
    m = MOTORS[joint]
    return m["part"] if LITE else m.get("vendor_canonical", m["part"])


def clock(joint, target_deg, side=1):
    """Turn the motor about its own axis by a whole number of stator pitches (so its taps stay on the part's
    pattern at 180/n + k 360/n) to bring its first socket nearest the leg-frame direction target_deg
    (XZ plane, from +x toward +z). The canonical +Z maps to +y on the left (socket angle a -> -a) and to -y
    on the right (a -> +a). RS02 at the knee gives the 200 / 80 deg of the earlier fixed clocking."""
    n = tinfox_params.evaluate(MOTORS[joint]["n"], {}); pitch = 360.0 / n
    a = math.degrees(tinfox_params.evaluate(MOTORS[joint]["port_a"], {}))
    want = (-target_deg - a) if side > 0 else (target_deg - a)
    return pitch * round(want / pitch)


def group_roll_fixed(motor=None):
    hx0, w, gap = P["hx0"], P["brg_w"], P["brg_gap"]
    Rx = rot("y", 90)            # canonical +Z -> +x
    return [insert("roll_housing"), insert("roll_retainer"),
            insert("brg_6810", "RollBrgA", mat(Rx, (hx0, 0, 0))),
            insert("brg_6810", "RollBrgB", mat(Rx, (hx0 + w + gap, 0, 0)), reuse=True),
            motor or insert(motor_part("roll"), "RollMotor", mat(Rx, (P["mface"], 0, 0)))]


def group_carrier(motor=None):
    carrier = "chassis_d_carrier" if FRAME == "D" else "carrier"
    # +Z -> +y, output face on the hip output plane y = hip_out_y; the RS02 baseline keeps its unclocked envelope
    R = rot("x", -90) if MOTORS["hip"]["part"] == "rs02_envelope" else mul(rot("x", -90), rot("z", clock("hip", 90)))
    return [insert(carrier), insert("roll_stock"),
            motor or insert(motor_part("hip"), "HipMotor", mat(R, (0, YO, 0)))]


def sfx(s):
    return "" if s > 0 else "_R"


def group_thigh(s, motor=None):
    # +Z -> +y (left) or -y (right); the motor is first clocked about its own axis (200 deg left,
    # 80 deg right: multiples of the 40 deg stator pitch) so its two connectors sit at the thigh's
    # cable ports (about 120 and 300 deg) and a short cable stub clears the carrier at self-right.
    ta = math.degrees(P["knee_port_a"])
    R = mul(rot("x", -90), rot("z", clock("knee", ta, 1))) if s > 0 else mul(rot("x", 90), rot("z", clock("knee", ta, -1)))
    ring = insert("knee_stator_ring") if s > 0 else insert("knee_stator_ring", None, mat(rot("x", 180)))
    # two identical 6061 fork plates per leg (one part): inner as built, outer 39 mm further outboard
    plates = [insert("thigh_fork_plate" + sfx(s), "ForkPlateInner"),
              insert("thigh_fork_plate" + sfx(s), "ForkPlateOuter", mat(I3, (0, s * 39.0, 0)), reuse=True)]
    return plates + [insert("thigh_inner" + sfx(s)), ring, insert("thigh_outer" + sfx(s)), insert("knee_stock" + sfx(s)),
            motor or insert(motor_part("knee"), "KneeMotor", mat(R, (0, s * P["knee_motor_face_y"], 0)))]


def group_crank(s):
    return [insert("input_crank" + sfx(s)), insert("pivot_sleeve" + sfx(s), "CrankPin")]


def group_rod(s):
    # the pushrod is symmetric about its own mid-plane: the right-hand one is the left one turned about X
    return [insert("pushrod")] if s > 0 else [insert("pushrod", None, mat(rot("z", 0), (0, -2 * P["rod_y"], 0)))]


def group_shin(s):
    R = rot("x", -90)            # ring axis Z -> y, z 0..w -> y 0..w
    w = 10.0                     # 6201-2RS, 12 x 32 x 10 (owner decision; 6001 superseded at the knee)
    ya, yb = P["shin_y0"], P["shin_y1"] - w      # 54.6 and 77.4 on the left
    if s < 0:
        ya, yb = -(ya + w), -(yb + w)
    return [insert("shin_spine" + sfx(s)),      # 6061 plate inside the printed halves (hybrid limb)
            insert("shin_inner" + sfx(s)), insert("shin_outer" + sfx(s)), insert("foot" + sfx(s)),
            insert("brg_6201", "KneeBrgA", mat(R, (0, ya, P["knee_z"]))),
            insert("brg_6201", "KneeBrgB", mat(R, (0, yb, P["knee_z"])), reuse=True),
            insert("rocker_pin" + sfx(s), "RockerPin", mat(I3, (0, 0, P["knee_z"])))]


FRAME_LAYOUT = json.loads((ROOT / "frames" / f"{FRAME}.json").read_text())
# A frame file may carry its own parameter block ("params_recipe", parameters.add commands) and move the
# hips along X ("hip_px", an expression over it); frame E uses this for its longer wheelbase. Leg parts are
# modeled in the leg frame and are unchanged.
if FRAME_LAYOUT.get("hip_px"):
    _env = dict(P)
    for _c in json.loads((ROOT / FRAME_LAYOUT.get("params_recipe", "")).read_text())["commands"] if FRAME_LAYOUT.get("params_recipe") else []:
        _env[_c["params"]["name"]] = tinfox_params.evaluate(_c["params"]["expression"], _env)
    P["hip_px"] = tinfox_params.evaluate(FRAME_LAYOUT["hip_px"], _env)
# Lite uses the standard rigid actuator envelopes. The harness check uses
# the full vendor solids and the per-corner mounting registers below.
INSTALLED_ACTUATORS = FRAME_LAYOUT.get("actuators") if not LITE else None
if INSTALLED_ACTUATORS and any(m["part"] != "rs02_envelope" for m in MOTORS.values()):
    INSTALLED_ACTUATORS = None      # the registered vendor mounts are for RS02 on every joint


def group_body():
    """Body parts come from frames/<FRAME>.json: [{"part": name, "name": optional, "matrix": optional 12 numbers,
    "rot_z_deg": optional, "reuse": optional}]. Shared parts (head, bay, packs) are listed in both files."""
    cmds = []
    for e in FRAME_LAYOUT["parts"]:
        m = e.get("matrix")
        if m is None and e.get("rot_z_deg"):
            m = mat(rot("z", e["rot_z_deg"]))
        # Independent occurrence IDs keep lite-body instances selectable in fastcheck.
        reuse = e.get("reuse", False) and (FRAME != "D" or not LITE)
        cmds.append(insert(e["part"], e.get("name"), m, reuse=reuse))
    return cmds


GROUPS = {"roll_fixed": group_roll_fixed, "carrier_group": group_carrier,
          "thigh_group": lambda: group_thigh(1), "thigh_group_R": lambda: group_thigh(-1),
          "crank_group": lambda: group_crank(1), "crank_group_R": lambda: group_crank(-1),
          "rod_group": lambda: group_rod(1), "rod_group_R": lambda: group_rod(-1),
          "shin_group": lambda: group_shin(1), "shin_group_R": lambda: group_shin(-1),
          "body_group": group_body}


def installed_actuator_groups():
    """Place the vendor motor at the specified mounting register on each link."""
    layout = INSTALLED_ACTUATORS
    if layout is None:
        return
    for leg, mounts in layout["mounts"].items():
        def motor(role):
            return insert(layout["part"], role.title() + "Motor", mounts[role])

        side = -1 if leg.endswith("R") else 1
        yield "roll_fixed", leg, group_roll_fixed(motor("roll"))
        yield "carrier_group", leg, group_carrier(motor("hip"))
        yield "thigh_group" + sfx(side), leg, group_thigh(side, motor("knee"))


def build_groups(only=None):
    ASM.mkdir(parents=True, exist_ok=True)
    for name, fn in GROUPS.items():
        if (INSTALLED_ACTUATORS and
                name in ("roll_fixed", "carrier_group", "thigh_group", "thigh_group_R")):
            continue
        if only and name not in only:
            continue
        cmds = [c for c in fn() if c]
        if cmds:
            run(name, cmds, ASM / f"{name}.sc")
    for name, leg, commands in installed_actuator_groups():
        placed_name = f"{name}_{leg}"
        if not only or name in only or placed_name in only:
            run(placed_name, [c for c in commands if c], ASM / f"{placed_name}.sc")


# ---------- top-level assemblies ----------
LEGS = {  # name: (sign of X, sign of Y, roll-group rotation, hip limits)
    "FL": (1, 1, I3, (-90, 200)),
    "FR": (1, -1, rot("x", 180), (-90, 200)),
    "RL": (-1, 1, rot("y", 180), (-30, 260)),
    "RR": (-1, -1, rot("z", 180), (-30, 260)),
}
NOMINAL = (0, 30, -60)


def leg_commands(leg, ground, loop=True):
    sx, sy, Rroll, hip_lim = LEGS[leg]
    hip = (sx * P["hip_px"], sy * P["roll_y"], 0.0)
    T = mat(I3, (hip[0], hip[1] + sy * YO, hip[2]))      # thigh-side groups: modeled from the hip output plane
    r = "" if sy > 0 else "_R"
    c = []

    def ins(group, name, m):
        p = {"path": str(ASM / f"{group}.sc"), "name": name, "matrix": m}
        c.append({"command": "component.insert_design", "params": p})

    mount_suffix = f"_{leg}" if INSTALLED_ACTUATORS else ""
    ins("roll_fixed" + mount_suffix, f"{leg}_rollfixed", mat(Rroll, hip))
    ins("carrier_group" + mount_suffix, f"{leg}_carrier", mat(Rroll, hip))
    ins("thigh_group" + r + mount_suffix, f"{leg}_thigh", T)
    ins("crank_group" + r, f"{leg}_crank", T)
    ins("rod_group" + r, f"{leg}_rod", T)
    ins("shin_group" + r, f"{leg}_shin", T)

    def w(local):   # thigh-group point of this side (y from the hip output plane) -> body frame
        return [hip[0] + local[0], hip[1] + sy * (local[1] + YO), hip[2] + local[2]]

    def rev(name, a, b, pt, z, limits=None):
        p = {"type": "revolute", "name": name, "flip": True,
             "a": {"occurrence": a, "point": pt, "z": z}, "b": {"occurrence": b, "point": pt, "z": z}}
        if limits:
            p["limits"] = [list(limits)]
        c.append({"command": "joint.create", "params": p})

    c.append({"command": "joint.rigid_group", "params": {"occurrences": [ground, f"{leg}_rollfixed:1"]}})
    X, Y = [1, 0, 0], [0, 1, 0]
    px, pz, ry, kz = P["crank_px"], P["crank_pz"], P["rod_y"], P["knee_z"]
    # Roll stops: the cup's two mirrored lugs land on the frame's stop bar at +62 (outward) and -62
    # (inward) on every leg. (Fusion v79 stops at -11 / +51; widened after the roll-range study.)
    roll_lim = (-62, 62)
    rev(f"{leg}_roll", f"{leg}_rollfixed", f"{leg}_carrier", [hip[0] + sx * (P["hx0"] + 10), hip[1], 0], X, roll_lim)
    rev(f"{leg}_hip", f"{leg}_carrier", f"{leg}_thigh", w([0, 0, 0]), Y, hip_lim)
    rev(f"{leg}_knee", f"{leg}_thigh", f"{leg}_shin", w([0, P["shin_split_y"], kz]), Y)
    rev(f"{leg}_crank", f"{leg}_thigh", f"{leg}_crank", w([0, P["knee_motor_face_y"], 0]), Y)
    rev(f"{leg}_crankpin", f"{leg}_crank", f"{leg}_rod", w([px, ry, pz]), Y)
    if loop:
        rev(f"{leg}_rodpin", f"{leg}_rod", f"{leg}_shin", w([px, ry, kz + pz]), Y)   # closes the loop
    else:
        # tree version for URDF: the parallelogram is written as two motion links (mimic joints)
        c.append({"command": "joint.motion_link", "params": {"a": f"{leg}_knee", "b": f"{leg}_crank", "ratio": 1}})
        c.append({"command": "joint.motion_link", "params": {"a": f"{leg}_knee", "b": f"{leg}_crankpin", "ratio": -1}})
    for j in ("roll", "hip", "knee"):   # the joint's motor (motors.json): peak torque, no-load speed
        c.append({"command": "joint.dynamics", "params": {"joint": f"{leg}_{j}", "effort": MOTORS[j]["peak_Nm"],
                                                          "velocity": MOTORS[j]["vel_rads"]}})
    return c


def pose_commands(leg, pose=NOMINAL, limits=True):
    c = [{"command": "joint.drive", "params": {"joint": f"{leg}_knee", "value": pose[2]}}]
    if limits:
        c.append({"command": "joint.limits", "params": {"joint": f"{leg}_knee", "min": -156, "max": -48}})
    c.append({"command": "joint.drive", "params": {"joint": f"{leg}_hip", "value": pose[1]}})
    c.append({"command": "joint.drive", "params": {"joint": f"{leg}_roll", "value": pose[0]}})
    return c


def build_leg():
    frame_part = "chassis_d_end_frame" if FRAME == "D" else "end_frame"
    c = [insert(frame_part, "Frame"),
         {"command": "occurrence.ground", "params": {"occurrence": "Frame:1", "grounded": True}}]
    c += leg_commands("FL", "Frame:1") + pose_commands("FL")
    c.append({"command": "joint.list", "params": {"summary": True}})
    return run("leg", c, ASM / "leg.sc", results=True)


def build_tinfox():
    c = [{"command": "component.insert_design", "params": {"path": str(ASM / "body_group.sc"), "name": "Body"}},
         {"command": "occurrence.ground", "params": {"occurrence": "Body:1", "grounded": True}}]
    for leg in LEGS:
        c += leg_commands(leg, "Body:1")
    for leg in LEGS:
        c += pose_commands(leg)
    c.append({"command": "joint.list", "params": {"summary": True}})
    return run("tinfox", c, ASM / "tinfox.sc", results=True)


def build_tinfox_sim():
    """Tree-structured robot for URDF (Isaac Sim): no loop-closing joint, mimic links instead."""
    c = [{"command": "component.insert_design", "params": {"path": str(ASM / "body_group.sc"), "name": "Body"}},
         {"command": "occurrence.ground", "params": {"occurrence": "Body:1", "grounded": True}}]
    for leg in LEGS:
        c += leg_commands(leg, "Body:1", loop=False)
    for leg in LEGS:
        c += pose_commands(leg)
    return run("tinfox_sim", c, ASM / "tinfox_sim.sc", results=True)


def export_sim():
    """URDF (tree + mimic) from tinfox_sim.sc, MJCF (loops kept as equality constraints) from tinfox.sc."""
    ex = ROOT / "export"
    (ex / "urdf").mkdir(parents=True, exist_ok=True)
    (ex / "mjcf").mkdir(parents=True, exist_ok=True)
    for src, cmd, params in (
        ("tinfox_sim", "file.export_urdf", {"path": str(ex / "urdf" / "tinfox.urdf"), "mimic": True, "chord": float(os.environ.get("TINFOX_URDF_CHORD", "0.3"))}),
        ("tinfox", "file.export_mjcf", {"path": str(ex / "mjcf" / "tinfox.xml")})):
        t = time.time()
        r = subprocess.run([SC, "exec", "--in", str(ASM / f"{src}.sc"), cmd, json.dumps(params)],
                           text=True, capture_output=True, cwd=ROOT)
        print(cmd, "ok" if r.returncode == 0 else "FAILED", f"{time.time()-t:.1f} s")
        if r.returncode != 0:
            print((r.stdout + r.stderr)[-1500:])
    # file.export_mjcf has no mesh tolerance option (0.55.0) and writes meshes MuJoCo refuses
    # (more than 200000 faces). The URDF export writes the same meshes, with the same names and
    # frames, at the chord asked for, so use those for the MJCF as well.
    import shutil
    for stl in (ex / "urdf").glob("*.stl"):
        shutil.copy(stl, ex / "mjcf" / stl.name)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("groups", "all"):
        build_groups(sys.argv[2:] or None)
    if what in ("leg", "all"):
        build_leg()
    if what in ("tinfox", "all"):
        build_tinfox()
    if what in ("sim", "all"):
        build_tinfox_sim()
    if what in ("export",):
        export_sim()
