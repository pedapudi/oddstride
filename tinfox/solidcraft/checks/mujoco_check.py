#!/usr/bin/env python3
"""Fast physics check of the SolidCraft MJCF export in MuJoCo (headless).

Run with the local environment:  .venv/bin/python checks/mujoco_check.py

It takes export/mjcf/tinfox.xml as exported (bodies, inertias, joints, limits and the
knee-linkage loop constraints come from SolidCraft) and adds only what a simulation
needs and CAD does not hold: a free base, a floor, simple collision shapes (foot
spheres, shin capsules, a torso box), and position-controlled actuators limited to
the maker's command-limit torque of the motor model on each joint (MOTORS below, selected
by params.json "_motors"; RS06 on every joint since 2026-12-06, RS02 values kept in the table).
The knee actuator drives the crank, so knee torque reaches the shin through the pushrod loop,
as in the robot. Leg lengths and the foot radius come from params.json, not from constants.

Checks: standing for 2 s, a slow trot in place for 4 s. Reports base height and tilt,
peak and RMS actuator torque against the motor limits, joint-limit margins, loop-constraint
error and unexpected contacts. Results go to checks/mujoco_check-results.json.
"""
import json, math, pathlib, sys, time
import xml.etree.ElementTree as ET
import numpy as np
import mujoco

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import tinfox_params
SRC = ROOT / "export" / "mjcf" / "tinfox.xml"
SIM = ROOT / "export" / "mjcf" / "tinfox_sim.xml"
LEGS = ["FL", "FR", "RL", "RR"]
# Motor table. Torque limit and rated torque come from motors.json (peak_Nm, rated_Nm); the maker's
# command limits (electronics/ACTUATORS.md line 219: RS02 +-17, RS06 +-36 N m) equal its peak_Nm.
# Armature = the maker's output-side equivalent inertia (ACTUATORS.md section 3, spec sheet S p31,
# "低速端等效惯量"), kg m2: it is the rotor and gear inertia seen at the joint, so it belongs on the joint
# the motor drives. RS03 0.02 and RS04 0.04 are listed for completeness.
ARMATURE = {"RS02": 0.0042, "RS06": 0.012, "RS03": 0.02, "RS04": 0.04}
SEL = tinfox_params.selection()                 # joint family -> motor model (params.json "_motors")
LIB = tinfox_params.motors()
PAR = tinfox_params.values()                    # mm and radians
THIGH, SHIN, FOOT_R = (PAR[k] / 1000 for k in ("thigh_len", "shin_len", "foot_r"))
JOINT_MOTOR = {"roll": SEL["roll"], "hip": SEL["hip"], "crank": SEL["knee"]}   # the knee motor drives the crank
PEAK = {j: float(LIB[m]["peak_Nm"]) for j, m in JOINT_MOTOR.items()}           # N m
RATED = max(float(LIB[m]["rated_Nm"]) for m in JOINT_MOTOR.values())
KP, KD = 80.0, 2.0
STAND_H = (THIGH + SHIN) * math.cos(math.radians(30))   # hip height above the foot centre at 0/30/-60
# Torso collision proxy: floor and deck planes from params.json; x and y half-widths kept from the earlier model.
TORSO_HALF = (0.145, 0.10, (PAR["deck_z"] - PAR["floor_z"]) / 2000)
TORSO_Z = (PAR["deck_z"] + PAR["floor_z"]) / 2000


def mirror_unclosed_thighs(root):
    """SolidCraft leaves a body out of the exported inertia when its mesh does not close (ThighInner on the
    FL and RL legs in the current build, 0.199 kg each). The right-hand leg is the mirror of the left, so
    give a thigh that is lighter than its partner the partner's inertial mirrored about the thigh's z axis
    (derived from the carrier-frame mirror x -> -x). Returns the names repaired."""
    done = []
    bodies = {b.get("name"): b for b in root.iter("body")}
    for a, b in (("FL", "FR"), ("RL", "RR")):
        ba, bb = bodies[a + "_thigh"], bodies[b + "_thigh"]
        ia, ib = ba.find("inertial"), bb.find("inertial")
        if float(ib.get("mass")) - float(ia.get("mass")) < 0.01:
            continue
        pos = [float(x) for x in ib.get("pos").split()]
        ixx, iyy, izz, ixy, ixz, iyz = (float(x) for x in ib.get("fullinertia").split())
        ia.set("mass", ib.get("mass")); ia.set("pos", f"{pos[0]!r} {pos[1]!r} {-pos[2]!r}")
        ia.set("fullinertia", f"{ixx!r} {iyy!r} {izz!r} {ixy!r} {-ixz!r} {-iyz!r}")
        done.append(a + "_thigh")
    return done


def prepare():
    tree = ET.parse(SRC)
    root = tree.getroot()
    global REPAIRED
    REPAIRED = mirror_unclosed_thighs(root)
    ET.SubElement(root, "option", timestep="0.0005", integrator="implicitfast")
    wb = root.find("worldbody")
    ET.SubElement(wb, "geom", name="floor", type="plane", size="5 5 0.1", friction="0.9 0.01 0.001", rgba="0.8 0.8 0.8 1")
    ET.SubElement(wb, "light", pos="0 0 2", dir="0 0 -1")
    body = wb.find("body[@name='Body']")
    body.insert(0, ET.Element("freejoint", name="root"))
    for g in root.iter("geom"):
        if g.get("type") == "mesh":
            g.set("contype", "0"); g.set("conaffinity", "0"); g.set("group", "2")
    ET.SubElement(body, "geom", name="torso_col", type="box", size=" ".join(f"{x:g}" for x in TORSO_HALF), pos=f"0 0 {TORSO_Z:g}", rgba="0 0 1 0.2", group="3")
    for b in root.iter("body"):
        n = b.get("name", "")
        if n.endswith("_shin"):
            # shin body frame: origin on the knee axis, x along the shin toward the foot
            ET.SubElement(b, "geom", name=n[:2] + "_foot_col", type="sphere", size=str(FOOT_R), pos=f"{SHIN} 0 0",
                          friction="0.9 0.01 0.001", rgba="1 0 0 0.3", group="3")
            ET.SubElement(b, "geom", name=n[:2] + "_shin_col", type="capsule", size="0.012",
                          fromto=f"0.03 0 0 {SHIN - 0.03} 0 0", rgba="0 1 0 0.3", group="3")
    # The loop constraints join very light parts (30 g rod and crank); MuJoCo's default soft
    # constraint lets them stretch by centimetres under knee torque, so stiffen them.
    for e in root.find("equality"):
        e.set("solref", "0.002 1"); e.set("solimp", "0.9995 0.9999 0.0001")
    for j in root.iter("joint"):
        j.set("damping", "0.05"); j.set("armature", str(ARMATURE[JOINT_MOTOR[j.get("name", "").split("_")[-1]]]) if j.get("name", "").split("_")[-1] in JOINT_MOTOR else "0")
    # The exporter writes its own <motor> block (ctrlrange from the CAD motor envelope: +-36 on RS06, +-17 on
    # RS02). Cross-check it against the table, then drop it: the position actuators below replace it.
    for blk in root.findall("actuator"):
        for m in blk.findall("motor"):
            cr = m.get("ctrlrange")
            if cr and m.get("name", "").split("_")[-1] in ("roll", "hip"):
                assert float(cr.split()[1]) == PEAK[m.get("name").split("_")[-1]], (m.get("name"), cr, PEAK)
        root.remove(blk)
    act = ET.SubElement(root, "actuator")
    for leg in LEGS:
        for j in ("roll", "hip", "crank"):
            ET.SubElement(act, "position", name=f"{leg}_{j}_act", joint=f"{leg}_{j}", kp=str(KP), kv=str(KD),
                          forcerange=f"{-PEAK[j]} {PEAK[j]}")
    tree.write(SIM)
    return mujoco.MjModel.from_xml_path(str(SIM))


def ik(x, z):
    """Hip pitch and knee angle (rad, robot convention) that put the foot at (x forward, z down>0) from the hip."""
    d = min(math.hypot(x, z), THIGH + SHIN - 1e-4)
    knee_in = math.acos((THIGH**2 + SHIN**2 - d**2) / (2 * THIGH * SHIN))     # interior angle
    knee = -(math.pi - knee_in)
    a = math.atan2(-x, z)                                                     # hip angle of the hip-foot line (+ = backward)
    b = math.acos((THIGH**2 + d**2 - SHIN**2) / (2 * THIGH * d))
    return a + b, knee


def run(model, name, seconds, target_fn):
    d = mujoco.MjData(model)
    mujoco.mj_resetData(model, d)
    jid = lambda n: mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)
    qadr = {n: model.jnt_qposadr[jid(n)] for leg in LEGS for n in (f"{leg}_roll", f"{leg}_hip", f"{leg}_knee", f"{leg}_crank")}
    # start pose: the exported pose (stand 0/30/-60, linkage loops closed), feet just above the floor
    d.qpos[2] = STAND_H + FOOT_R + 0.001
    mujoco.mj_forward(model, d)
    aid = {model.actuator(i).name: i for i in range(model.nu)}
    steps = int(seconds / model.opt.timestep)
    tq = np.zeros((steps, model.nu)); hz = np.zeros(steps); tilt = np.zeros(steps); eq = np.zeros(steps)
    margins = {}; odd = set()
    for k in range(steps):
        t = k * model.opt.timestep
        for leg in LEGS:
            roll, hip, knee = target_fn(leg, t)
            d.ctrl[aid[f"{leg}_roll_act"]] = roll
            d.ctrl[aid[f"{leg}_hip_act"]] = hip
            d.ctrl[aid[f"{leg}_crank_act"]] = knee
        mujoco.mj_step(model, d)
        tq[k] = d.actuator_force; hz[k] = d.qpos[2]
        w, x, y, z = d.qpos[3:7]
        tilt[k] = math.degrees(math.acos(max(-1, min(1, 1 - 2 * (x * x + y * y)))))
        eq[k] = np.abs(d.efc_pos[d.efc_type == mujoco.mjtConstraint.mjCNSTR_EQUALITY]).max() if d.nefc else 0
        if k % 20 == 0:
            for leg in LEGS:
                for j in ("roll", "hip", "knee"):
                    i = jid(f"{leg}_{j}"); q = d.qpos[model.jnt_qposadr[i]]; lo, hi = model.jnt_range[i]
                    m = math.degrees(min(q - lo, hi - q)); key = f"{leg}_{j}"
                    margins[key] = min(margins.get(key, 1e9), m)
            for c in d.contact[: d.ncon]:
                a, b = model.geom(c.geom1).name, model.geom(c.geom2).name
                if not ("floor" in (a, b) and (a.endswith("foot_col") or b.endswith("foot_col"))):
                    odd.add(tuple(sorted((a, b))))
    names = [model.actuator(i).name for i in range(model.nu)]
    peak = np.abs(tq).max(axis=0); rms = np.sqrt((tq**2).mean(axis=0))
    res = {"case": name, "seconds": seconds,
           "base_height_m": {"start": float(hz[0]), "end": float(hz[-1]), "min": float(hz.min())},
           "max_tilt_deg": float(tilt.max()), "end_tilt_deg": float(tilt[-1]),
           "fell": bool(hz.min() < 0.12 or tilt.max() > 35),
           "loop_constraint_error_max_mm": float(eq.max() * 1000),
           "torque_peak_Nm": {n: round(float(p), 2) for n, p in zip(names, peak)},
           "torque_rms_Nm": {n: round(float(p), 2) for n, p in zip(names, rms)},
           "torque_peak_max_Nm": float(peak.max()), "torque_rms_max_Nm": float(rms.max()),
           "saturated_actuators": [n for n, p in zip(names, peak) if p >= PEAK[n.split("_")[1]] - 1e-6],
           "over_rated_rms": [n for n, p in zip(names, rms) if p > RATED],
           "min_joint_limit_margin_deg": {k: round(v, 1) for k, v in margins.items()},
           "unexpected_contacts": sorted(map(list, odd))}
    return res


def stand(leg, t):
    hip, knee = ik(0.0, STAND_H)
    return 0.0, hip, knee


def trot(leg, t, period=0.5, lift=0.035, step=0.0):
    hip, knee = ik(0.0, STAND_H)
    if t < 1.0:
        return 0.0, hip, knee
    phase = ((t - 1.0) / period + (0.0 if leg in ("FL", "RR") else 0.5)) % 1.0
    z = STAND_H - (lift * math.sin(math.pi * phase / 0.5) if phase < 0.5 else 0.0)
    x = step * (0.25 - phase) if phase < 0.5 else step * (phase - 0.75)
    hip, knee = ik(x, z)
    return 0.0, hip, knee


if __name__ == "__main__":
    t0 = time.time()
    model = prepare()
    total_mass = float(sum(model.body_mass))
    out = {"mujoco_version": mujoco.__version__, "source": str(SRC.relative_to(ROOT)), "total_mass_kg": round(total_mass, 3),
           "bodies": model.nbody, "joints": model.njnt, "loop_constraints": model.neq, "actuators": model.nu,
           "actuator": {"type": "position", "kp": KP, "kd": KD, "torque_limit_Nm": PEAK, "rated_Nm": RATED,
                     "motors": JOINT_MOTOR, "armature_kgm2": {j: ARMATURE[m] for j, m in JOINT_MOTOR.items()}},
           "geometry_m": {"thigh": THIGH, "shin": SHIN, "foot_r": FOOT_R, "stand_height_hip_above_foot_centre": STAND_H},
           "inertials_mirrored_from_partner": REPAIRED,
           "cases": [run(model, "stand", 2.0, stand), run(model, "trot_in_place", 4.0, trot)]}
    out["wall_seconds"] = round(time.time() - t0, 1)
    (ROOT / "checks" / "mujoco_check-results.json").write_text(json.dumps(out, indent=1))
    print("mujoco", mujoco.__version__, "mass", out["total_mass_kg"], "kg", "wall", out["wall_seconds"], "s")
    for c in out["cases"]:
        print(c["case"], "fell" if c["fell"] else "upright", "height", round(c["base_height_m"]["end"], 3),
              "tilt", round(c["max_tilt_deg"], 1), "peak", round(c["torque_peak_max_Nm"], 1), "rms", round(c["torque_rms_max_Nm"], 1),
              "loop err mm", round(c["loop_constraint_error_max_mm"], 3), "odd contacts", c["unexpected_contacts"][:4],
              "min margin", min(c["min_joint_limit_margin_deg"].values()))
