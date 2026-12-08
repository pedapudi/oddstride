#!/usr/bin/env python3
"""Hip-roll torque demand on Tinfox, quasi-static, per leg. Python standard library only.

Inputs come from cad_inputs.json (mass.py, read from the built chassis E assembly) and the maker's
figures in electronics/ACTUATORS.md. Writes torque_table.md and torque_table.json beside this file.

Model. One leg, seen along the roll axis (X). The ground force on the foot is (Fy, Fz): Fz up,
Fy positive OUTWARD (away from the body centreline). The foot contact sits d outboard of the roll
axis and h below it (roll 0). Rolling the leg outward by phi moves it to
    y' = d cos(phi) + h sin(phi),   z' = h cos(phi) - d sin(phi)   (below the axis)
and the joint torque the motor must supply is
    tau = y' Fz + z' Fy - m_leg g y_c(phi)
where the last term is the swinging leg's own weight (its centre of mass is outboard of the axis,
so it relieves the stance torque). In swing the joint holds only m_leg g y_c.
Because h/d = 3.7, a lateral foot force of only 27 % of Fz, pointed inward, cancels the vertical
moment; pointed outward it doubles it. The cases below state the lateral force they assume.

Each case gives Fz from the robot mass, the leg's share of support and a dynamic factor whose
basis is stated in the case text. Peaks are compared with the maker's peak torque and overload
table; sustained cases (RMS over a gait cycle) with the rated torque.
"""
import json, math, pathlib

HERE = pathlib.Path(__file__).resolve().parent
CAD = json.loads((HERE / "cad_inputs.json").read_text())
G = 9.81

# --- geometry from the CAD (chassis E, stand pose: hip 30 deg, knee -60 deg) ---
D = CAD["foot_lateral_offset_from_roll_axis_mm"] / 1000          # 0.0812 m, foot centroid
# contact depth: shin end at (thigh 170 + shin 148) cos 30 = 275.4 below the axis, foot radius 22
H = ((170 + 148) * math.cos(math.radians(30)) + 22) / 1000       # 0.2974 m
COM_Z = CAD["com_body_mm"][2] / 1000                              # robot COM relative to roll-axis height
H_CG = H + COM_Z                                                  # COM height above ground at stand
ROLL_Y = 0.068
HALF_TRACK = ROLL_Y + D                                           # foot from the centreline, 0.149 m
M_LEG = CAD["leg_swinging_mass_kg"]
YC = CAD["leg_first_moment_outboard_kgm"] / M_LEG                 # leg COM outboard of the axis, m
ZC = CAD["leg_first_moment_z_kgm"] / M_LEG                        # leg COM height (negative = below)
COM_X = CAD["com_body_mm"][0] / 1000
HIP_X = 0.25025
REAR_SHARE = (HIP_X - COM_X) / (2 * HIP_X)                        # rear pair carries 52.5 %

MASS = {"RS02 roll": CAD["mass_rs02roll_cad_kg"], "all RS06": CAD["mass_all_rs06_cad_kg"]}

# --- maker's figures (electronics/ACTUATORS.md sections 1, 4) ---
RS02 = {"rated": 6.0, "rated_S": 7.0, "peak": 17.0, "stall_rated": 6.0,
        # M02 p9, 260 x 280 plate, while turning (N m: s)
        "overload": [(7, math.inf), (9, 838), (10, 250), (11, 165), (12, 71), (13, 42), (14, 29), (15, 18), (16, 14), (17, 10)],
        # M02 p9, stalled (held still)
        "stalled": [(7, 867), (9, 174), (11, 40), (13, 22), (15, 10), (17, 6)]}
RS06 = {"rated": 11.0, "peak": 36.0, "stall_rated": 8.0,
        "overload": [(11, math.inf), (13, 1360), (15, 280), (18, 70), (23, 21), (28, 11), (32, 8), (34, 6), (36, 5)]}
MARGIN = 1.15   # owner's working margin, 10-20 % over the analysed worst case (D3)


def allowed_s(table, tau):
    """Seconds allowed at tau from the maker's overload table (step: next row up), None over peak."""
    for t, s in table:
        if tau <= t:
            return s
    return None


def leg_torque(Fz, Fy=0.0, phi_deg=0.0, stance=True):
    p = math.radians(phi_deg)
    y = D * math.cos(p) + H * math.sin(p)
    z = H * math.cos(p) - D * math.sin(p)
    yc = YC * math.cos(p) - ZC * math.sin(p)
    grav = M_LEG * G * yc
    return (y * Fz + z * Fy - grav) if stance else -grav


def lateral_case(m, a_g, legs_per_side, phi_deg=0.0, g_eff=1.0, dyn=1.0, side_share=None):
    """Lateral acceleration a_g (in g) of the body, or a side slope (a_g = tan, g_eff = cos).
    Every stance foot takes a lateral force in proportion to its Fz (uniform friction use); the
    roll moment of the lateral force at COM height moves Fz to the far side (load transfer).
    Returns (tau on legs whose lateral force points outward, tau on legs whose force points inward)."""
    p = math.radians(phi_deg)
    half_track = ROLL_Y + D * math.cos(p) + H * math.sin(p)
    mg = m * G * g_eff * dyn
    transfer = 2 * H_CG * a_g / (2 * half_track)       # dFz / Fz_mean
    share = side_share if side_share else 1.0 / (2 * legs_per_side)
    Fz_mean = mg * share
    Fz_out = Fz_mean * (1 - transfer)     # side where the lateral force on the foot points outward
    Fz_in = Fz_mean * (1 + transfer)      # far side: force points inward
    return (leg_torque(max(Fz_out, 0), a_g * max(Fz_out, 0), phi_deg),
            leg_torque(Fz_in, -a_g * Fz_in, phi_deg), transfer)


def cases(m):
    mg = m * G
    rows = []

    def add(name, tau, kind, basis, rms=None, dur=None):
        rows.append({"case": name, "tau_Nm": round(abs(tau), 2), "rms_Nm": None if rms is None else round(rms, 2),
                     "kind": kind, "basis": basis, "duration": dur})

    # 1. Standing, four feet, vertical forces (no squeeze)
    Fz = REAR_SHARE * mg / 2
    add("Standing, 4 feet", leg_torque(Fz), "held", "rear leg Fz = 0.525 mg/2; vertical force", dur="continuous, held still")

    # 2. Walk (crawl, duty 0.75): 3 feet; the diagonal pair carries up to about mg/2 each when the
    #    COM crosses the support diagonal; 10 % dynamic allowance for a slow gait.
    Fz_pk = 0.5 * mg * 1.1
    beta = 0.75
    Fz_stance_mean = REAR_SHARE * mg / 2 / beta * 1.0     # mean over stance
    rms = math.sqrt(beta * (1.1 * leg_torque(Fz_stance_mean)) ** 2 + (1 - beta) * leg_torque(0, stance=False) ** 2)
    add("Walk (crawl), stance peak", leg_torque(Fz_pk), "peak", "Fz = 0.55 mg (diagonal pair carries the weight as the COM crosses it)", rms=rms, dur="each stride")

    # 3. Trot, duty 0.5, half-sine vertical force: mean over the cycle = leg share of mg, so
    #    Fz_pk = (pi/2) share mg / beta. Lateral force 0 nominal, +-0.1 Fz band.
    for beta, label in ((0.5, "Trot, duty 0.5"), (0.35, "Fast trot, duty 0.35 (flight phase)")):
        share = REAR_SHARE / 2
        Fz_pk = math.pi / 2 * share * mg / beta
        def rms_of(fy_frac):
            n = 400
            acc = 0.0
            for i in range(n):
                t = (i + 0.5) / n
                if t < beta:
                    Fz = Fz_pk * math.sin(math.pi * t / beta)
                    tau = leg_torque(Fz, fy_frac * Fz)
                else:
                    tau = leg_torque(0, stance=False)
                acc += tau * tau
            return math.sqrt(acc / n)
        add(label + ", vertical force", leg_torque(Fz_pk), "peak",
            f"Fz_pk = (pi/2)(0.2625 mg)/{beta} = {Fz_pk/mg:.2f} mg", rms=rms_of(0.0), dur="continuous gait")
        add(label + ", lateral +0.1 Fz outward", leg_torque(Fz_pk, 0.1 * Fz_pk), "peak",
            "same, with a lateral force of 10 % of Fz pointing outward", rms=rms_of(0.1), dur="continuous gait")

    # 4. Turning in a trot: centripetal 0.3 g (1.5 m/s at R 0.76 m), trot peak as dynamic factor.
    t_out, t_in, tr = lateral_case(m, 0.3, legs_per_side=1, dyn=1.0, side_share=REAR_SHARE * math.pi / 2 / 0.5 / 2)
    add("Turn in trot, 0.3 g, inside leg (force outward)", t_out, "peak", f"trot peak Fz, load transfer {tr:.2f} of Fz off the inside leg")
    add("Turn in trot, 0.3 g, outside leg (force inward)", t_in, "peak", "trot peak Fz plus load transfer, lateral force inward")

    # 5. Lateral push recovery: body decelerated at 0.4 g (about 80 % of the tipping limit
    #    g*W/(2*H_cg) on this track), two feet in stance (trot), legs at roll 0 and stepped out 15 deg.
    a_tip = HALF_TRACK / H_CG
    for phi in (0.0, 15.0):
        t_out, t_in, tr = lateral_case(m, 0.4, legs_per_side=1, phi_deg=phi, side_share=0.5 * 1.2)
        add(f"Push recovery 0.4 g, 2 feet, roll {phi:.0f} deg, far leg (force outward)", t_out, "peak",
            f"tipping limit {a_tip:.2f} g; Fz 0.6 mg mean per side leg x(1 - {tr:.2f})")
        add(f"Push recovery 0.4 g, 2 feet, roll {phi:.0f} deg, near leg (force inward)", t_in, "peak",
            f"Fz 0.6 mg x(1 + {tr:.2f}); a leg stepped out carries the load")
    # 5b. Stepped-out leg with a vertical force (the controller does not lean the force inward)
    add("Stepped out 15 deg, vertical force 0.6 mg", leg_torque(0.6 * mg, 0.0, 15.0), "peak",
        "foot 15 deg outward, Fz 0.6 mg (two-foot stance with load transfer), no lateral force")

    # 6. Landing: drop height Hd, leg stroke s = 0.10 m, mean total force mg(1 + Hd/s), peak pi/2 x mean.
    for Hd in (0.15, 0.30):
        Ftot_pk = mg * (1 + Hd / 0.10) * math.pi / 2
        add(f"Landing, {Hd*100:.0f} cm drop, 4 feet", leg_torque(REAR_SHARE / 2 * Ftot_pk), "peak",
            f"stroke 0.10 m, peak total {Ftot_pk/mg:.1f} mg, rear leg 0.2625 of it", dur="about 0.1 s")
        add(f"Landing, {Hd*100:.0f} cm drop, 2 feet first", leg_torque(0.5 * Ftot_pk), "peak",
            "front pair lands first and takes the whole stop", dur="about 0.1 s")

    # 7. Side slope, body parallel to the slope, four feet standing: like a lateral acceleration
    #    of tan(theta) under gravity g cos(theta). Uphill legs: friction force points outward.
    for th in (15.0, 25.0):
        t = math.radians(th)
        t_up, t_dn, tr = lateral_case(m, math.tan(t), legs_per_side=2, g_eff=math.cos(t), side_share=REAR_SHARE / 2)
        add(f"Side slope {th:.0f} deg, uphill leg", t_up, "held", f"body parallel to slope; load transfer {tr:.2f}", dur="held while standing")
        add(f"Side slope {th:.0f} deg, downhill leg", t_dn, "held", "downhill leg: more load, force inward", dur="held while standing")

    # 8. Self-righting from lying on the side: the body tips about its lower floor edge
    #    (y -118, z -69 in the body frame); COM lever 69 + COM_Z mm. The two lower legs push the
    #    ground with the foot about 200 mm from their roll axis toward the body top, so each
    #    supplies half the tipping moment times 200/(200 + 69). x1.5 to start the motion.
    M_tip = mg * (0.069 + COM_Z)
    tau_sr = M_tip / 2 * 0.200 / (0.200 + 0.069) * 1.5
    add("Self-righting push (two lower legs)", tau_sr, "peak",
        f"tipping moment {M_tip:.1f} N m about the floor edge, half per leg, lever 0.74, x1.5 to accelerate; pose-dependent, +-50 %",
        dur="1-3 s")
    return rows


def verdict(row, A, label):
    tau = row["tau_Nm"]
    need = tau * MARGIN
    if row["kind"] == "held":
        lim = A["stall_rated"]
        if need <= lim:
            return f"OK (held {tau:.1f} <= stalled-rated {lim}/1.15)"
        return f"over held rating ({lim}); time-limited"
    if need <= A["peak"]:
        s = allowed_s(A["overload"], tau)
        return "OK" if s == math.inf or s is None or s > 5 else f"OK for {s} s"
    if tau <= A["peak"]:
        return f"within peak, margin {A['peak']/tau - 1:.0%} < 15 %"
    return f"OVER peak ({A['peak']})"


def main():
    out = {}
    md = []
    for label, m in MASS.items():
        rows = cases(m)
        A = RS02 if label == "RS02 roll" else RS06
        for r in rows:
            r["verdict"] = verdict(r, A, label)
            if r["rms_Nm"] is not None:
                r["rms_verdict"] = ("OK" if r["rms_Nm"] * MARGIN <= A["rated"]
                                    else f"RMS {r['rms_Nm']:.1f} vs rated {A['rated']}: no 15 % margin")
        out[label] = {"mass_kg": m, "rows": rows}
    out["_geometry"] = {"d_m": round(D, 4), "h_m": round(H, 4), "H_cg_m": round(H_CG, 4), "half_track_m": round(HALF_TRACK, 4),
                        "m_leg_kg": M_LEG, "leg_com_outboard_m": round(YC, 4), "leg_com_z_m": round(ZC, 4),
                        "rear_share": round(REAR_SHARE, 4), "tipping_limit_g": round(HALF_TRACK / H_CG, 3),
                        "leg_weight_moment_Nm": round(M_LEG * G * YC, 3)}
    (HERE / "torque_table.json").write_text(json.dumps(out, indent=1) + "\n")

    r02 = out["RS02 roll"]["rows"]
    r06 = out["all RS06"]["rows"]
    md.append(f"Masses: RS02 roll {MASS['RS02 roll']:.2f} kg, all RS06 {MASS['all RS06']:.2f} kg (CAD). "
              f"d {D*1000:.1f} mm, h {H*1000:.1f} mm, COM height {H_CG*1000:.0f} mm, half-track {HALF_TRACK*1000:.0f} mm.\n")
    md.append("| Case | RS02-roll demand, N·m (RMS) | RS02 rating used | RS02 verdict | All-RS06 demand (RMS) | RS06 verdict |")
    md.append("|---|---|---|---|---|---|")
    for a, b in zip(r02, r06):
        rating = "stalled-rated 6" if a["kind"] == "held" else ("rated 6, peak 17" if a["rms_Nm"] is not None else "peak 17, overload table")
        rv = a["verdict"] + ("; " + a["rms_verdict"] if a.get("rms_verdict") else "")
        bv = b["verdict"] + ("; " + b["rms_verdict"] if b.get("rms_verdict") else "")
        ra = f"{a['tau_Nm']:.1f}" + (f" ({a['rms_Nm']:.1f})" if a["rms_Nm"] is not None else "")
        rb = f"{b['tau_Nm']:.1f}" + (f" ({b['rms_Nm']:.1f})" if b["rms_Nm"] is not None else "")
        md.append(f"| {a['case']} | {ra} | {rating} | {rv} | {rb} | {bv} |")
    (HERE / "torque_table.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    print(json.dumps(out["_geometry"], indent=1))


if __name__ == "__main__":
    main()
