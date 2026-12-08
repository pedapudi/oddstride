#!/usr/bin/env python3
"""Mass, centre of mass and leg inertia about the hip-roll axis, read from the built CAD.

Reads the chassis E assembly (all RS06, the default since 2026-12-06) with SolidCraft's
assembly.mass_properties and inspect.center_of_mass, and the RS02-roll housing variant
(params_rs02roll.json) for the roll-corner mass change. Writes cad_inputs.json beside this file.

Usage: ./mass.py [ASSEMBLY_DIR] [RS02ROLL_ROLL_FIXED_SC]
Defaults are the shared builds in the main checkout (read only):
  build/asm_lite_E_e/tinfox.sc           chassis E, lite (no bearings, spacers, sleeves)
  build/asm_lite_D_rs02roll/roll_fixed.sc  RS02 roll housing + retainer + RS02 envelope

Body frame: X forward, Y left, Z up, origin at body centre on the roll-axis height.
The roll axes are lines along X through (y = +-roll_y, z = 0); roll_y = 68 mm (params.json).
"""
import hashlib, json, math, pathlib, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
SC_ROOT = pathlib.Path("/home/sunil/git/oddstride/tinfox/solidcraft")
SC = str(SC_ROOT / "bin" / "sc")
ASM = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else SC_ROOT / "build" / "asm_lite_E_e"
RS02ROLL = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else SC_ROOT / "build" / "asm_lite_D_rs02roll" / "roll_fixed.sc"
ROLL_Y = 68.0  # mm, params.json roll_y
G = 9.81

# Datasheet masses (electronics/ACTUATORS.md, M02 p10, M06 p9). The CAD envelopes carry their own
# densities; the RS06 envelope is set to 621 g, the RS02 envelope is not (378 g), so use these.
MOTOR_KG = {"RS02": 0.405, "RS06": 0.621, "RS03": 0.880}


def sc(path, cmd, params):
    r = subprocess.run([SC, "exec", "--in", str(path), cmd, json.dumps(params)],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()[:16]


def about_roll_axis(m, com, I_com, side):
    """Ixx of a body about the roll axis line (x, y = side*ROLL_Y, z = 0), kg m2."""
    dy, dz = (com[1] - side * ROLL_Y) / 1000, com[2] / 1000
    return I_com[0][0] * 1e-6 + m * (dy * dy + dz * dz)


def main():
    asm = ASM / "tinfox.sc"
    mp = sc(asm, "assembly.mass_properties", {"every_placement": True})
    bodies = []
    for o in mp["occurrences"]:
        for b in o["bodies"]:
            bodies.append({"occ": o["name"], "body": b["name"], "material": b["material"],
                           "density": b["density_g_cm3"], "kg": b["mass_kg"] or 0.0})
    total_cad = sum(b["kg"] for b in bodies)

    # Whole-robot centre of mass from the groups (fixed body group + 4 x 5 moving groups).
    M = sum(g["mass"]["mass_kg"] for g in mp["groups"] if g["mass"])
    com = [sum(g["mass"]["mass_kg"] * g["mass"]["center_of_mass_mm"][i] for g in mp["groups"] if g["mass"]) / M
           for i in range(3)]

    # The front-right leg (FR) is used: the FL and RL ThighInner meshes do not close in this build,
    # so their inertia is unknown (warnings below); FR and RR are complete and the legs are mirrors.
    occ = {o["name"]: o for o in mp["occurrences"]}
    leg_groups = ["FR_carrier:1", "FR_thigh:1", "FR_crank:1", "FR_rod:1", "FR_shin:1"]
    leg = []
    for n in leg_groups:
        m = occ[n]["mass"]
        leg.append({"group": n, "kg": m["mass_kg"], "com_mm": m["center_of_mass_mm"],
                    "Ixx_roll_kgm2": about_roll_axis(m["mass_kg"], m["center_of_mass_mm"],
                                                     m["inertia_world_kg_mm2"], -1)})
    m_leg = sum(x["kg"] for x in leg)
    J_leg = sum(x["Ixx_roll_kgm2"] for x in leg)
    # first moment of the swinging leg about the roll axis (outboard offset times mass), kg m
    my_leg = sum(x["kg"] * (-(x["com_mm"][1] + ROLL_Y)) / 1000 for x in leg)
    mz_leg = sum(x["kg"] * x["com_mm"][2] / 1000 for x in leg)

    foot = sc(asm, "inspect.center_of_mass", {"bodies": ["Foot (2)"]})["bodies"][0]["center"]
    roll_motor_fr = sc(asm, "inspect.center_of_mass", {"bodies": ["RS06 (4)"]})["bodies"][0]["center"]

    # RS02 roll corner (housing + retainer differ; chassis unchanged: params_rs02roll.json)
    rf02 = sc(RS02ROLL, "assembly.mass_properties", {})
    rf06 = sc(ASM / "roll_fixed.sc", "assembly.mass_properties", {})
    def corner(mpx):
        out = {}
        for o in mpx["occurrences"]:
            for b in o["bodies"]:
                out[b["name"]] = b["mass_kg"]
        return out
    c02, c06 = corner(rf02), corner(rf06)
    housing_delta = (c02["RollHousing"] - c06["RollHousing"]) + (c02["RollRetainer"] - c06["RollRetainer"])
    corner_delta = MOTOR_KG["RS02"] - MOTOR_KG["RS06"] + housing_delta

    # Envelopes at the "Default" density (1.29 g/cm3, boards, fans, lidar, skin pieces) are blocks,
    # not the real parts: listed so the reader can judge the uncertainty.
    default_density = sorted(((b["occ"], b["body"], round(b["kg"], 3)) for b in bodies
                              if b["material"] == "Default" and b["kg"] > 0.02), key=lambda x: -x[2])

    out = {
        "_source": {
            "assembly": str(asm), "assembly_sha256_16": sha(asm),
            "rs02roll_roll_fixed": str(RS02ROLL), "rs02roll_sha256_16": sha(RS02ROLL),
            "rs06_roll_fixed": str(ASM / "roll_fixed.sc"),
            "checker": "SolidCraft CLI 0.55.0 assembly.mass_properties {every_placement:true}, inspect.center_of_mass",
            "warnings": mp.get("warnings", []),
            "pose": "as built: hip pitch 30 deg, knee -60 deg relative (shin at -30 deg), roll 0",
        },
        "mass_all_rs06_cad_kg": round(total_cad, 3),
        "mass_rs02roll_cad_kg": round(total_cad + 4 * corner_delta, 3),
        "roll_corner_delta_rs02_kg": round(corner_delta, 4),
        "roll_housing_retainer_delta_rs02_kg": round(housing_delta, 4),
        "com_body_mm": [round(c, 1) for c in com],
        "foot_centroid_FR_mm": [round(c, 2) for c in foot],
        "roll_motor_FR_centroid_mm": [round(c, 2) for c in roll_motor_fr],
        "foot_lateral_offset_from_roll_axis_mm": round(-foot[1] - ROLL_Y, 2),
        "foot_centroid_below_roll_axis_mm": round(-foot[2], 2),
        "leg_swinging_mass_kg": round(m_leg, 4),
        "leg_first_moment_outboard_kgm": round(my_leg, 5),
        "leg_first_moment_z_kgm": round(mz_leg, 5),
        "leg_J_about_roll_axis_kgm2": round(J_leg, 5),
        "leg_groups": leg,
        "default_density_envelopes_kg": default_density,
    }
    (HERE / "cad_inputs.json").write_text(json.dumps(out, indent=1) + "\n")
    for k, v in out.items():
        if k not in ("leg_groups", "default_density_envelopes_kg", "_source"):
            print(f"{k}: {v}")


if __name__ == "__main__":
    main()
