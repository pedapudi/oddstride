#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Chassis E brow (neck) load cases: inertial duty, forward falls and a head-on bump.

Inputs, each with its source (REPORT.md lists how sure each is):
  - robot mass, centre of mass and pitch inertia: the chassis E build, read with SolidCraft's
    assembly.mass_properties (main checkout build/asm_lite_E_e, read only), as scratch/roll_actuator/mass.py does;
  - brow mass and centre of mass: build/chassis_e_brow.sc (SolidCraft eval; PLA 1.24 g/cm3 stand-in);
  - L2: 230 g (Unitree L2 User Manual v1.1, 2024.10, p. 15); centre of mass taken at the centroid of the
    CAD envelope build/chassis_e_l2.sc (the maker gives none);
  - landing model and dynamic factors: scratch/roll_actuator/REPORT.md (mean total force mg(1 + drop/stroke),
    stroke 0.10 m, peak pi/2 times the mean; trot half-sine over the stance fraction);
  - fall geometry: fall_geometry.json (fall_geometry.py, on the same build).
Writes loads.json beside this file. Body frame: X forward, Z up, mm; front hip axis x 250.25, root face x 173.8.
"""
import json, math, pathlib, subprocess, hashlib
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
SC_ROOT = pathlib.Path("/home/sunil/git/oddstride/tinfox/solidcraft")
WT_ROOT = HERE.parents[2]
ASM = SC_ROOT / "build/asm_lite_E_e/tinfox.sc"
G = 9.81
X_ROOT = 173.8          # e_fo: brow root face on the front-frame post
Z_BOLT = 57.0           # brow root bolt row (gen.py BrowTap, split.py RootHole)
FACTOR = 1.15           # owner's margin: 10-20 % over the analysed worst case (mid value)


def sc(path, cmd, params):
    r = subprocess.run([str(SC_ROOT / "bin/sc"), "exec", "--in", str(path), cmd, json.dumps(params)],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def robot():
    mp = sc(ASM, "assembly.mass_properties", {"every_placement": True})
    gs = [g["mass"] for g in mp["groups"] if g["mass"]]
    m = sum(g["mass_kg"] for g in gs)
    c = np.sum([np.array(g["center_of_mass_mm"]) * g["mass_kg"] for g in gs], axis=0) / m
    # pitch inertia about the CG (kg m2): each group's own Iyy plus m d^2 in the XZ plane. Two thigh groups (FL, RL)
    # have open meshes and no inertia: they take the own Iyy of their mirror group (same mass)
    def own(g):
        if g["inertia_world_kg_mm2"] is not None:
            return g["inertia_world_kg_mm2"][1][1]
        twin = min((h for h in gs if h["inertia_world_kg_mm2"] is not None), key=lambda h: abs(h["mass_kg"] - g["mass_kg"]))
        return twin["inertia_world_kg_mm2"][1][1]
    iyy = sum(own(g) * 1e-6 + g["mass_kg"] * ((g["center_of_mass_mm"][0] - c[0]) ** 2 +
              (g["center_of_mass_mm"][2] - c[2]) ** 2) * 1e-6 for g in gs)
    return m, c, iyy, mp["warnings"]


def part(sc_file, name):
    d = json.loads(subprocess.run([str(SC_ROOT / "bin/sc"), "eval", str(sc_file), "--quiet", "--json-out", "/dev/stdout"],
                                  capture_output=True, text=True, check=True).stdout)
    b = next(b for b in d["bodies"] if b["name"] == name)
    return b["mass_g"] / 1000, np.array(b["center_of_mass"])


def main():
    m, cg, iyy, warn = robot()
    m_brow, c_brow = part(WT_ROOT / "build/chassis_e_brow.sc", "Brow")
    _, c_l2 = part(WT_ROOT / "build/chassis_e_l2.sc", "L2")
    m_l2 = 0.230
    head = [(m_l2, c_l2), (m_brow, c_brow)]
    m_head = m_l2 + m_brow
    c_head = (m_l2 * c_l2 + m_brow * c_brow) / m_head
    # moment at the root per g: vertical acceleration (nose-down) and fore-aft acceleration (about the bolt row)
    Mz_per_g = sum(mi * G * (ci[0] - X_ROOT) / 1000 for mi, ci in head)
    Mx_per_g = sum(mi * G * (Z_BOLT - ci[2]) / 1000 for mi, ci in head)
    out = {"assembly": str(ASM), "assembly_sha256_16": hashlib.sha256(ASM.read_bytes()).hexdigest()[:16],
           "mass_warnings": warn,
           "robot": {"mass_kg": round(m, 2), "cg_mm": np.round(cg, 1).tolist(), "Iyy_cg_kgm2": round(iyy, 3)},
           "head": {"L2_kg": m_l2, "L2_cg_mm": np.round(c_l2, 1).tolist(), "brow_kg": round(m_brow, 3),
                    "brow_cg_mm": np.round(c_brow, 1).tolist(), "head_cg_mm": np.round(c_head, 1).tolist(),
                    "root_moment_per_g_vertical_Nm": round(Mz_per_g, 3), "root_moment_per_g_foreaft_Nm": round(Mx_per_g, 3)}}

    # ---- inertial cases: load factor n on the head (vertical, body frame), peak
    s = 0.10                                   # leg stroke (roll study)
    x_h = 250.25 - cg[0]                       # front hip axis from the CG, mm
    x_head = c_head[0] - cg[0]
    cases = {}
    for beta in (0.5, 0.35):                   # trot, diagonal pair carries the whole weight over the stance fraction
        cases[f"trot, duty {beta}"] = math.pi / 2 * 0.5 / beta
    for h in (0.15, 0.30):                     # four feet together
        cases[f"landing {h*100:.0f} cm, four feet"] = math.pi / 2 * (1 + h / s)
    for h in (0.15, 0.30):
        # front pair first: the front hip point is stopped over the stroke; the effective mass there includes the
        # body's pitch inertia, and the head ahead of the hips gets the pitch acceleration on top
        v2 = 2 * G * h
        inv_meff = 1 / m + (x_h / 1000) ** 2 / iyy
        F = math.pi / 2 * (v2 / (2 * s) + G) / inv_meff          # peak front-pair force, N
        a_head = F * (1 / m + (x_h / 1000) * (x_head / 1000) / iyy)  # upward acceleration of the head, m/s2
        cases[f"landing {h*100:.0f} cm, front pair first"] = a_head / G
    out["inertial"] = {k: {"n_head": round(v, 2), "root_moment_Nm": round(v * Mz_per_g, 2)} for k, v in cases.items()}
    worst_normal = max(cases["landing 30 cm, four feet"], cases["landing 15 cm, front pair first"])
    out["design_inertial"] = {"basis": "worst normal duty: 30 cm drop onto four feet (RS06 carries it, roll study)",
                              "n_head": round(worst_normal, 2), "factor": FACTOR,
                              "n_design": round(worst_normal * FACTOR, 2),
                              "root_moment_design_Nm": round(worst_normal * FACTOR * Mz_per_g, 2),
                              "sustained_1g_root_moment_Nm": round(Mz_per_g, 3)}

    # ---- forward falls (fall_geometry.json): energy at first head contact
    fg = json.loads((HERE / "fall_geometry.json").read_text())
    zg, px = fg["cases"]["stand (all legs 0,30,-60)"]["ground_z"], fg["cases"]["stand (all legs 0,30,-60)"]["pivot_x"]
    r = np.array([cg[0] - px, cg[2] - zg]) / 1000            # CG from the rear-foot pivot, m
    falls = {}
    for label, c in fg["cases"].items():
        th = math.radians(c["L2_deg"])
        dz = r[1] - (r[1] * math.cos(th) - r[0] * math.sin(th))
        falls[label] = {"first_contact": c["first"], "first_deg": c["first_deg"], "L2_deg": c["L2_deg"],
                        "head_first": c["first"] == "L2", "cg_drop_mm_at_L2": round(dz * 1000, 1),
                        "energy_J_at_L2": round(m * G * dz, 1)}
    out["fall_nose_down_about_rear_feet"] = falls
    # trip over the front feet (feet stopped, body pitches forward over them): speed needed to tip over, and the
    # energy left when the L2 meets the ground (L2 contact point from the stand pose, front foot at x 238.3)
    foot = np.array([238.3, zg]); l2p = np.array([347.9, -22.3])
    rc = np.array([cg[0], cg[2]]) - foot; R = np.linalg.norm(rc) / 1000; h0 = rc[1] / 1000
    I_foot = iyy + m * R ** 2
    rise = R - h0
    v_tip = math.sqrt(2 * m * G * rise * I_foot) / (m * h0)     # angular momentum m v h0 about the foot at the trip
    rl = l2p - foot; th_l2 = math.atan2(rl[1], rl[0])            # pitch at which the L2 reaches the ground
    th_cg0 = math.atan2(rc[0], rc[1])                           # CG angle from vertical (negative: behind)
    h_cg_contact = R * math.cos(th_cg0 + th_l2)        # after pitching forward by th_l2
    out["trip_over_front_feet"] = {"cg_rise_to_tip_mm": round(rise * 1000, 1), "v_to_tip_m_s": round(v_tip, 2),
                                   "pitch_at_L2_contact_deg": round(math.degrees(th_l2), 1),
                                   "cg_height_at_L2_contact_mm": round(h_cg_contact * 1000, 1), "cg_height_stand_mm": round(h0 * 1000, 1),
                                   "energy_at_L2_contact_J": "the kinetic energy above the tipping threshold plus m g (peak - contact) = "
                                   + f"{m * G * (R - h_cg_contact):.1f} J"}
    # head-on bump (L2 dome the most forward point at stand): kinetic energy at walking and trotting speeds
    out["bump_head_on"] = {f"{v} m/s": round(0.5 * m * v * v, 1) for v in (0.5, 1.0, 1.5)}
    (HERE / "loads.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
