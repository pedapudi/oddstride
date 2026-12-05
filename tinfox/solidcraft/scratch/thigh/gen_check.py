#!/usr/bin/env python3
"""Write scratch/thigh/check.json: the three thigh parts inserted from build/*.sc plus
temporary stand-in bodies for the knee motor, crank, pushrod, rocker, shin and the hip
carrier flange. Nominal parameters (stand-ins use plain numbers)."""
import json, math, pathlib

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def C(command, **params):
    return {"command": command, "params": params}


def cylY(name, r, y0, h, x=0, z=0):
    return C("solid.cylinder", radius=r, height=h, base=[x, y0, z], axis="Y", operation="new", body_name=name)


def poly_prism(name, pts_xz, y0, h):
    """Prism along +Y of a world (x, z) polygon (XZ sketch: sketch y = -z)."""
    return [C("sketch.create", plane="XZ", offset=y0, name=name + "Sk"),
            C("sketch.line", points=[[round(x, 4), round(-z, 4)] for x, z in pts_xz], closed=True),
            C("sketch.finish"),
            C("solid.extrude", distance=h, operation="new", body_name=name, name=name)]


def sector(cx, cz, r0, r1, a0, a1, n=48):
    """Annular sector (r0 may be 0) about (cx, cz), angles in deg from +x toward +z."""
    outer = [(cx + r1 * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
              cz + r1 * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
    if r0 == 0:
        return [(cx, cz)] + outer
    inner = [(cx + r0 * math.cos(math.radians(a1 - (a1 - a0) * i / n)),
              cz + r0 * math.sin(math.radians(a1 - (a1 - a0) * i / n))) for i in range(n + 1)]
    return outer + inner


def shin(knee_deg, kz=-170, half_w=21, top=21, length=148):
    """Shin stand-in: a 42-wide bar from 21 above the knee to the foot, rotated about +Y."""
    t = math.radians(knee_deg)
    rect = [(-half_w, top), (half_w, top), (half_w, -length), (-half_w, -length)]
    # rotation about +Y by t: x' = x cos t + z sin t, z' = -x sin t + z cos t
    return [(x * math.cos(t) + z * math.sin(t), kz + (-x * math.sin(t) + z * math.cos(t))) for x, z in rect]


cmds = []
for part in ["thigh_inner", "knee_stator_ring", "thigh_outer"]:
    cmds.append(C("component.insert_design", path=str(ROOT / "build" / f"{part}.sc"), name=part))

# knee motor envelope and its rear connectors region is inside it
cmds.append(cylY("SI_KneeMotor", 39.25, 12, 45.4))
# hip carrier flange (y 0..6, hole R29, OD 44) and hip motor
cmds.append(C("solid.cylinder", radius=44, height=6, base=[0, 0, 0], axis="Y", operation="new", body_name="SI_CarrierFlange"))
cmds.append(C("solid.cylinder", radius=29, height=8, base=[0, -1, 0], axis="Y", operation="cut", targets=["SI_CarrierFlange"]))
# crank: conservative sector as specified (R36, 126..234 deg, y 57.4..83) and hub disc
cmds += poly_prism("SI_CrankSweep", sector(0, 0, 0, 36, 126, 234), 57.4, 25.6)
cmds.append(cylY("SI_CrankHub", 18, 57.4, 25.6))
# crank fork per INTERFACES (outer faces 73 -+ 9.3): r 36, 110..250 deg to cover the fork width
cmds += poly_prism("SI_CrankFork", sector(0, 0, 0, 36, 110, 250), 63.7, 18.6)
# five rear short M3 x 8 heads on the ring (ISO 4762 head 5.5 x 3)
for a in [100, 140, 180, 220, 260]:
    cmds.append(cylY(f"SI_RingHead{a}", 2.75, 61.4, 3, x=36.5 * math.cos(math.radians(a)), z=36.5 * math.sin(math.radians(a))))
# pushrod stem corridor and eye envelopes (crank end and rocker end), rod 6.35 on y 73
cmds.append(C("solid.box", length=21.5, width=8, height=216, center=[-22.25, 73, -72], operation="new", body_name="SI_RodCorridor"))
cmds += poly_prism("SI_RodEyeTop", sector(0, 0, 20.5, 35.5, 126, 234), 69.825, 6.35)
cmds += poly_prism("SI_RodEyeKnee", sector(0, -170, 20.5, 35.5, 126, 234), 69.825, 6.35)
# rocker fork on the shin, swept about the knee
cmds += poly_prism("SI_RockerFork", sector(0, -170, 0, 36, 110, 250), 63.7, 18.6)
# knee sleeve
cmds.append(cylY("SI_KneeSleeve", 6, 54, 34, z=-170))
# shin bar at several knee angles (folds forward, +x)
for k in [-48, -90, -120, -156]:
    cmds += poly_prism(f"SI_Shin{abs(k)}", shin(k), 54.6, 32.8)

(HERE / "check.json").write_text(json.dumps({"commands": cmds}, indent=1))
print(len(cmds), "commands")
