#!/usr/bin/env python3
"""Kicks and impacts on the hip-roll joint: gear torque and stop load. Standard library only.

Load path (CAD, parts/carrier.json, roll_housing.json, chassis_e_end_frame.json):
  thigh/shin --(hip-motor output bearing, thigh/shin shells)--> carrier (holds the hip stator)
  carrier journal --(6810 pair in the roll housing)--> housing --> end frame       (radial, moment)
  carrier journal --(6 x M4 on r 12)--> roll output flange --(gear)--> roll rotor  (roll torque)
  carrier lugs (r 44.5-47.5) --> stop bar on the end frame at +-62 deg             (roll torque at the stop)
The stop is in parallel with the gear: once a lug lands, the leg's momentum goes into the frame
through the lug, not through the gear. The gear then carries only (a) the motor's own torque and
(b) the torque that decelerates the roll rotor, whose inertia sits behind the gear.

Model, about the roll axis (one leg), three inertias in a chain:
  rotor J_r  --k_g (gear, flange screws)--  carrier J_c (lugs)  --k_leg (hip bearing, shells)--  distal leg J_d
  carrier --k_s (lug on stop bar, compression only, at +-62 deg)-- ground (end frame)
The kick is a half-sine torque pulse on the distal leg. The motor torque on the rotor is either
saturated braking (-peak x sign of rotor speed: the controller fights the kick with everything it
has) or zero (motor off, faulted, or a limp mode). No structural damping (conservative).
Integration: semi-implicit Euler, dt 1 us.

Unknown inputs and how sure we are:
  k_g   gear + output torsional stiffness: NOT published. 1500 / 4000 / 10000 N m/rad brackets
        small precision planetary gearheads of similar torque (catalogue torsional rigidity of
        40-60 mm frame planetaries, about 0.5-3 N m/arcmin). Factor-of-three uncertainty.
  k_s   lug on stop bar, 6061: about 1e5 N m/rad (contact 3 x 11 mm at r 46, short stubby
        members); a PETG-CF printed carrier about 1e4. Estimate, factor of three.
  k_leg leg lateral stiffness seen at the roll axis: about 5000 N m/rad (PLA thigh shells,
        aluminium shin spine, hip-motor output bearing). Estimate, factor of three.
  kick  see SCENARIOS: kicker effective mass, foot speed, restitution, contact time.
"""
import json, math, pathlib

HERE = pathlib.Path(__file__).resolve().parent
CAD = json.loads((HERE / "cad_inputs.json").read_text())

J_C = CAD["leg_groups"][0]["Ixx_roll_kgm2"]                 # carrier + hip motor, rigid with the lugs
J_D = CAD["leg_J_about_roll_axis_kgm2"] - J_C               # thigh (knee motor), crank, rod, shin
J_LEG = J_C + J_D
R_STOP = 0.046                                              # lug contact radius, m (ca_lr1..ca_lr2)
STOP_DEG = 62.0
STOP_DESIGN_N = 735.0                                       # stop hand-calc load (report-phase2-draft.md)

MOTORS = {  # electronics/ACTUATORS.md: output-side inertia (S), peak torque, gear ratio
    "RS02": {"J_r": 0.0042, "peak": 17.0, "ratio": 7.75},
    "RS06": {"J_r": 0.012, "peak": 36.0, "ratio": 9.0},
    "RS03": {"J_r": 0.020, "peak": 60.0, "ratio": 9.0},
}
K_G = (1500.0, 4000.0, 10000.0)
K_S = 1.0e5
K_LEG = 5000.0

# Kick scenarios. r: height of the strike below the roll axis (mid-shin 0.21 m, foot 0.29 m).
# m_k: effective striking mass of a person's foot and shank in a kick, 1-4 kg (2 used); a push
# with the sole has the body behind it (10 kg) but is slow and long. e: restitution of a shoe on
# the shin shell, 0.2-0.5 (0.3 used). T: contact time.
SCENARIOS = [
    {"name": "nudge with the foot", "r": 0.21, "m_k": 2.0, "v": 2.0, "e": 0.3, "T": 0.010},
    {"name": "firm kick", "r": 0.21, "m_k": 2.0, "v": 4.0, "e": 0.3, "T": 0.010},
    {"name": "hard kick", "r": 0.21, "m_k": 2.0, "v": 7.0, "e": 0.3, "T": 0.008},
    {"name": "hard kick, heavy leg (4 kg)", "r": 0.21, "m_k": 4.0, "v": 7.0, "e": 0.3, "T": 0.010},
    {"name": "push with the sole", "r": 0.25, "m_k": 10.0, "v": 1.5, "e": 0.0, "T": 0.080},
]


def kick_impulse(s, J_tot):
    """Angular impulse delivered to a free leg (rotor coupled) by a two-body impact at radius r."""
    m_e = J_tot / s["r"] ** 2
    P = (1 + s["e"]) * s["m_k"] * m_e / (s["m_k"] + m_e) * s["v"]
    return P * s["r"]


def simulate(J_r, peak, k_g, k_s=K_S, k_leg=K_LEG, H_ang=0.0, T=0.01, theta0_deg=0.0, omega0=0.0,
             braking=True, t_end=0.25, dt=1e-6):
    """Return peak |gear torque|, peak stop torque, speed at the stop, max angle."""
    th_stop = math.radians(STOP_DEG)
    th = [math.radians(theta0_deg)] * 3          # rotor, carrier, distal
    w = [omega0] * 3
    J = (J_r, J_C, J_D)
    pre = 0.0
    g_max = s_max = 0.0
    w_at_stop = None
    th_max = th[1]
    t = 0.0
    tau_pk_kick = math.pi / 2 * H_ang / T if T else 0.0
    while t < t_end:
        tau_kick = tau_pk_kick * math.sin(math.pi * t / T) if t < T else 0.0
        tg = k_g * (th[1] - th[0])               # gear torque, + drives the rotor forward
        tl = k_leg * (th[2] - th[1])             # leg torque on the carrier
        pen = th[1] - th_stop
        ts = k_s * pen if pen > 0 else 0.0       # stop torque on the carrier (pushes back)
        if pen > 0 and w_at_stop is None:
            w_at_stop = w[1]
        tm = -peak * math.copysign(1.0, w[0]) if (braking and abs(w[0]) > 1e-3) else 0.0
        a0 = (tg + tm) / J[0]
        a1 = (-tg + tl - ts) / J[1]
        a2 = (tau_kick - tl) / J[2]
        w[0] += a0 * dt; w[1] += a1 * dt; w[2] += a2 * dt
        th[0] += w[0] * dt; th[1] += w[1] * dt; th[2] += w[2] * dt
        g_max = max(g_max, abs(tg)); s_max = max(s_max, ts)
        th_max = max(th_max, th[1])
        t += dt
        if t > T and w[0] < 0 and w[1] < 0 and w[2] < 0 and ts == 0:
            break                                # everything is moving back, off the stop
    return {"gear_max_Nm": g_max, "stop_max_Nm": s_max, "stop_max_N": s_max / R_STOP,
            "w_at_stop": w_at_stop, "theta_max_deg": math.degrees(th_max)}


def stop_impact_table():
    """Leg arriving at the stop at speed w, no kick force left, motor braking or off."""
    rows = []
    for name, M in MOTORS.items():
        for w in (3.0, 6.0, 10.0, 15.0):
            for k_g in K_G:
                for braking in (True, False):
                    r = simulate(M["J_r"], M["peak"], k_g, theta0_deg=STOP_DEG - 0.01, omega0=w,
                                 braking=braking, T=1e-9, t_end=0.05)
                    rows.append({"motor": name, "w": w, "k_g": k_g, "braking": braking,
                                 "gear_Nm": round(r["gear_max_Nm"], 1),
                                 "gear_over_peak": round(r["gear_max_Nm"] / M["peak"], 2),
                                 "stop_N": round(r["stop_max_N"])})
    return rows


def kick_table():
    rows = []
    for s in SCENARIOS:
        for name, M in MOTORS.items():
            J_tot = J_LEG + M["J_r"]
            H_ang = kick_impulse(s, J_tot)
            w0 = H_ang / J_tot
            # quasi-static share of the kick torque taken by the gear while the pulse acts
            tk_pk = math.pi / 2 * H_ang / s["T"]
            for theta0 in (0.0, 40.0):
                for braking in (True, False):
                    if not braking and theta0 == 0.0:
                        continue
                    res = {}
                    for k_g in K_G:
                        r = simulate(M["J_r"], M["peak"], k_g, H_ang=H_ang, T=s["T"], theta0_deg=theta0,
                                     braking=braking)
                        res[k_g] = r
                    mid = res[4000.0]
                    rows.append({
                        "scenario": s["name"], "motor": name, "theta0": theta0, "braking": braking,
                        "w0": round(w0, 1), "kick_torque_pk_Nm": round(tk_pk, 1),
                        "reaches_stop": mid["w_at_stop"] is not None,
                        "w_at_stop": None if mid["w_at_stop"] is None else round(mid["w_at_stop"], 1),
                        "theta_max_deg": round(mid["theta_max_deg"], 1),
                        "gear_Nm": [round(res[k]["gear_max_Nm"], 1) for k in K_G],
                        "gear_over_peak": [round(res[k]["gear_max_Nm"] / M["peak"], 2) for k in K_G],
                        "stop_N": round(mid["stop_max_N"]),
                    })
    return rows


def fall_onto_side(m, H_cg, H_side=0.15):
    """Energy a side fall puts into the two lower roll joints vs what they absorb at peak torque
    over their travel to the stop (0 to 62 deg)."""
    E = m * 9.81 * (H_cg - H_side)
    out = {"E_fall_J": round(E, 1)}
    for name, M in MOTORS.items():
        E_abs = 2 * M["peak"] * math.radians(STOP_DEG)
        out[name] = {"absorbed_to_stop_J": round(E_abs, 1), "ratio": round(E_abs / E, 2),
                     "travel_used_deg": round(min(STOP_DEG, math.degrees(E / (2 * M["peak"]))), 1)}
    return out


def main():
    geom = json.loads((HERE / "torque_table.json").read_text())["_geometry"]
    out = {"J_leg": round(J_LEG, 5), "J_carrier": round(J_C, 5), "J_distal": round(J_D, 5),
           "rotor_share_of_total": {k: round(M["J_r"] / (J_LEG + M["J_r"]), 3) for k, M in MOTORS.items()},
           "backdrive_force_at_shin_N": {k: round(M["peak"] / 0.21) for k, M in MOTORS.items()},
           "stop_impact": stop_impact_table(), "kicks": kick_table(),
           "fall_onto_side": {"RS02 roll": fall_onto_side(CAD["mass_rs02roll_cad_kg"], geom["H_cg_m"]),
                              "all RS06": fall_onto_side(CAD["mass_all_rs06_cad_kg"], geom["H_cg_m"])}}
    (HERE / "kick_results.json").write_text(json.dumps(out, indent=1) + "\n")

    print(f"J_leg {J_LEG:.4f} (carrier {J_C:.5f}, distal {J_D:.4f}) kg m2; rotor share", out["rotor_share_of_total"])
    print("\nStop impact, leg arriving at w (rad/s); gear torque N m (x motor peak) for k_g 1500/4000/10000; stop force N at k_g 4000")
    for name in MOTORS:
        for w in (3.0, 6.0, 10.0, 15.0):
            for braking in (True, False):
                rr = [r for r in out["stop_impact"] if r["motor"] == name and r["w"] == w and r["braking"] == braking]
                g = " / ".join(f"{r['gear_Nm']:.0f} ({r['gear_over_peak']:.1f}x)" for r in rr)
                print(f"  {name} w {w:4.0f} {'brake' if braking else 'off  '}: gear {g}; stop {rr[1]['stop_N']} N")
    print("\nKicks (k_g 1500/4000/10000)")
    for r in out["kicks"]:
        print(f"  {r['scenario']:28s} {r['motor']} start {r['theta0']:4.0f} {'brake' if r['braking'] else 'off  '} "
              f"w0 {r['w0']:5.1f} kick pk {r['kick_torque_pk_Nm']:6.1f} max {r['theta_max_deg']:5.1f} deg "
              f"stop@{r['w_at_stop']} gear {r['gear_Nm']} x{r['gear_over_peak']} stop {r['stop_N']} N")
    print("\nFall onto the side:", json.dumps(out["fall_onto_side"], indent=1))
    print("Backdrive force at mid-shin, quasi-static:", out["backdrive_force_at_shin_N"])


if __name__ == "__main__":
    main()
