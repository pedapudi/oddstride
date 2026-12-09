#!/usr/bin/env python3
"""Hand strength checks of the RS06 leg actuator mounts: carrier, roll housing, retainer, input crank.

Method (HAND, section properties; no finite elements):
- Load case, per leg, as the project's leg checks (scratch/report-phase2-draft.md, "Load cases as finally used",
  and scratch/chassis_e/NOTES.md "Hip mount"): twice operating load, 500 N normal and 300 N friction-limited
  side load (mu 0.6), the side load taken in the worst horizontal direction. Foot at y 81.2 (shin_y + hip_out_y),
  z -318 (leg straight, the longest lever), x up to +-100 (stride).
- The moments about the roll axis (X) and the hip pitch axis (Y) at the leg origin cannot exceed what the motors hold:
  the RS06 peak, 36 N m (motors.json). The yaw moment (about Z) has no motor and comes from the foot lever.
- At each section the moment is M_S = M_O + (O - S) x F; components are summed at their extremes (every term
  taken with the worst sign), which is conservative, as the project's checks do.
- Hard stop: the roll motor at its 36 N m peak drives a stop finger into the stop: F = 36 N m / r_contact.
- Allowables: 6061-T6 yield 276 MPa. Printed: the project's "15 MPa at 2x" screen is not used (it has no datasheet behind
  it and stacks a load factor on a reduced strength; scratch/chassis_e/neck/REPORT.md). Instead: datasheet tensile
  strength by layer direction x an as-printed factor 0.7 (judgement, range 0.5-0.85), and about 0.2 x strength for
  sustained (creep) loads. A PETG-CF datasheet was not obtained; Bambu PETG HF TDS (ISO 527, annealed coupons:
  34 MPa along layers, 23 MPa across) stands in, so: 24 / 16 MPa short-term, 7 / 4.6 MPa sustained (low-medium
  confidence for PETG-CF; carbon fill raises stiffness more than strength). Margin rule: worst case + 10-20 %.
- 6810 static rating C0 6.1 kN (Cor 1371 lbf, 6800-series table, bearingworks.com/bearing-sizes, read 2026-12-09;
  maker values vary, medium confidence).
- M4 12.9 preload 3.75 kN and dry aluminium friction 0.2 as scratch/chassis_e/NOTES.md; M3 12.9 preload 2.0 kN
  (about 1.2 N m), an assumption.
Run: python3 scratch/legs_cnc/strength.py
"""
import math, sys, pathlib
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import tinfox_params as T

V = T.values()
PEAK = 36000.0                     # N mm, RS06 peak (motors.json)
FZ, FH = 500.0, 300.0              # N
XF, YF, ZF = 100.0, V["shin_y"] + V["hip_out_y"], -318.0
Y_AL = 276.0
PR_ALONG, PR_ACROSS, PR_CREEP = 34 * 0.7, 23 * 0.7, 23 * 0.2   # MPa, see the header
rows = []


def moments_at(S):
    """worst-sign envelope of |M_S| components (N mm) and |F| components, over the side load along x or y"""
    best = np.zeros(3)
    for fx, fy in ((FH, 0.0), (0.0, FH)):
        F = np.array([fx, fy, FZ])
        MO = np.array([PEAK, PEAK, abs(XF * fy) + abs(YF * fx)])
        d = -np.asarray(S, float)                       # O - S
        t = np.abs(np.array([d[1] * F[2], d[2] * F[0], d[0] * F[1]])) + np.abs(np.array([d[2] * F[1], d[0] * F[2], d[1] * F[0]]))
        best = np.maximum(best, MO + t)
    return best, np.array([FH, FH, FZ])


def section(mask_fn, lo, hi, h=0.05):
    """area, centroid and second moments of a planar region given by mask_fn(u, v) on a grid"""
    u, v = np.meshgrid(np.arange(lo[0], hi[0], h) + h / 2, np.arange(lo[1], hi[1], h) + h / 2)
    m = mask_fn(u, v); a = h * h
    A = m.sum() * a; uc, vc = (u * m).sum() * a / A, (v * m).sum() * a / A
    Iu = (((v - vc) ** 2) * m).sum() * a; Iv = (((u - uc) ** 2) * m).sum() * a
    cu = np.abs(u[m] - uc).max(); cv = np.abs(v[m] - vc).max()
    return A, (uc, vc), Iu, Iv, cu, cv


def add(part, item, s_metal, note, printed=None):
    rows.append((part, item, s_metal, note, printed))


# ------------------------------------------------------------------ carrier
cb = 12.0
holes = [(cb * math.cos(math.radians(30 + 60 * k)), cb * math.sin(math.radians(30 + 60 * k))) for k in range(6)]


def disc_minus(R, hole_d, bore_r=0.0):
    def f(u, v):
        m = (u * u + v * v <= R * R) & (u * u + v * v >= bore_r * bore_r)
        for (a, b) in holes:
            m &= (u - a) ** 2 + (v - b) ** 2 > (hole_d / 2) ** 2
        return m
    return f


# C1 neck at x -52 (between the O56 shoulder face and the cup), O8.5 head counterbores
A, c, Iy, Iz, cu, cv = section(disc_minus(28.0, 8.5), (-28, -28), (28, 28))
M, F = moments_at((-52.0, 0, 0))
J = Iy + Iz
sb = math.hypot(M[1], M[2]) / (min(Iy, Iz) / 28.0); tq = M[0] * 28.0 / J
add("carrier", "neck x -52, O56 less six O8.5", math.hypot(sb, math.sqrt(3) * tq) + math.hypot(F[0], F[1]) / A,
    f"bending {math.hypot(M[1], M[2]) / 1e3:.0f} N m, torsion {M[0] / 1e3:.0f} N m on A {A:.0f} mm2")
s_c1 = rows[-1][2]

# C2 journal at the inboard 6810 (x -58.95, solid O50 less six O4.5) and at the pocket floor (x -62.3: ring r 21..25 + ribs)
A2, c2, Iy2, Iz2, _, _ = section(disc_minus(25.0, 4.5), (-25, -25), (25, 25))
M2, _ = moments_at((-58.95, 0, 0))
s2 = math.hypot(math.hypot(M2[1], M2[2]) / (min(Iy2, Iz2) / 25), math.sqrt(3) * M2[0] * 25 / (Iy2 + Iz2))
add("carrier", "journal at the inboard bearing, O50 less six O4.5", s2, f"bending {math.hypot(M2[1], M2[2]) / 1e3:.0f} N m")


def pocketed(u, v):
    r2 = u * u + v * v
    m = (r2 <= 625) & (r2 >= 36)
    ring = r2 >= 21 ** 2
    rib = np.zeros_like(m)
    for k in range(6):
        a = math.radians(30 + 60 * k)
        t = -u * math.sin(a) + v * math.cos(a); s = u * math.cos(a) + v * math.sin(a)
        rib |= (np.abs(t) <= 5.25) & (s > 0)
    m &= ring | rib
    for (a, b) in holes:
        m &= (u - a) ** 2 + (v - b) ** 2 > 2.25 ** 2
    return m


A3, c3, Iy3, Iz3, _, _ = section(pocketed, (-25, -25), (25, 25))
s3 = math.hypot(math.hypot(M2[1], M2[2]) * (1 - 3.35 / 14) / (min(Iy3, Iz3) / 25), math.sqrt(3) * M2[0] * 25 / (0.5 * (Iy3 + Iz3)))
add("carrier", "journal through the six pockets (x -62.3)", s3, f"A {A3:.0f} mm2; bending falls linearly between the bearings")

# Bolt group of the hip stator screws (8 x M3 on r 41, rigid motor): forces at the flange centre C (0, 6.6, 0)
n, rb = int(V["hip_m_n"]), V["hip_m_bc_r"]
ang = [math.radians(180 / n + 360 / n * k) for k in range(n)]
MC, FC = moments_at((0, 6.6, 0))
sum_d2 = n * rb * rb / 2
fs = []
for a in ang:
    x, z = rb * math.cos(a), rb * math.sin(a)
    shear = math.hypot(FC[0], FC[2]) / n + MC[1] / (n * rb)
    axial = FC[1] / n + MC[0] * abs(z) / sum_d2 + MC[2] * abs(x) / sum_d2
    fs.append((a, x, z, shear, axial))
ax_max = max(f[4] for f in fs); sh_max = max(f[3] for f in fs)
add("carrier", "hip stator M3 (8 on r 41): worst screw", ax_max / 5.03,
    f"tension {ax_max:.0f} N (preload ~2000 N: {'opens' if ax_max > 2000 else 'stays closed'}), shear {sh_max:.0f} N; stress on 5.03 mm2 vs 12.9 proof 970")

# C3 cup ring meridional section at +z (plane x = 0): flange r 29..48.75 x y 3.6..9.6 plus wall r 44.35..48.75 from the
# lead-window top (y -29.3) to the flange. Bound: this one section carries the whole +x half's resultant.
yfl0, yfl1 = V["hip_seat_y"], V["hip_seat_y"] + V["cup_flange_t"]
ri, ro = V["cup_r_in"], V["cup_r_out"]
ywin = V["cup_back_y"] + 14.0


def cupsec(z, y):
    return ((z >= V["cup_hole_r"]) & (z <= ro) & (y >= yfl0) & (y <= yfl1)) | ((z >= ri) & (z <= ro) & (y >= ywin) & (y <= yfl0))


Ac, (zc, yc), Iz_c, Iy_c, cz, cy = section(cupsec, (25, -32), (50, 11), h=0.05)
S = np.array([0.0, yc, zc])
R = np.zeros(3); Ms = np.zeros(3)
for a, x, z, shear, axial in fs:
    if x <= 0:
        continue
    f = np.array([shear, axial, shear])          # every component at its extreme (conservative)
    p = np.array([x, yfl0, z])
    R += f; Ms += np.abs(np.cross(p - S, f))
J_open = (V["cup_r_out"] - V["cup_hole_r"]) * 6 ** 3 / 3 + (yfl0 - ywin) * (ro - ri) ** 3 / 3
sig = R[0] / Ac + Ms[1] * cz / Iz_c + Ms[2] * cy / Iy_c        # normal: axial (x) + bending about y and z
tau = Ms[0] * 6.0 / J_open + math.hypot(R[1], R[2]) / Ac
s_cup = math.sqrt(sig ** 2 + 3 * tau ** 2)
add("carrier", "cup ring at +-z (flange + wall, under the lead window), one section takes the +x half", s_cup,
    f"A {Ac:.0f} mm2; normal {sig:.1f}, open-section torsion+shear {tau:.1f} MPa (upper bound: two sections share it)")

# C4 flange over the key window: the flange strip r 29..48.75 x 6 between z +-21 carries the two screws at +-22.5 deg,
# each 15.7 from the centre line: bound as a cantilever from the window edge (lever 21 - 15.7) under the worst screw
lev = 21.0 - rb * math.sin(math.radians(22.5))
zf = (ro - V["cup_hole_r"]) * 6 ** 2 / 6
add("carrier", "flange strip over the key window", ax_max * lev / zf + sh_max / ((ro - V["cup_hole_r"]) * 6),
    f"worst screw {ax_max:.0f} N at {lev:.1f} mm from the window edge")

# C5 stop finger and root at the hard stop
r1 = V["barrel_r"] + 1.5; r2 = r1 + 3.0; rc = 0.5 * (r1 + r2)
Fst = PEAK / rc
Lf = (V["hx0"] + 2 * V["brg_w"] + V["brg_gap"] + V["retainer_t"] + 6.0) - (165.5 - V["hip_px"])
wf = rc * math.radians(25)
s_f = Fst * Lf / 2 / (3.0 * wf ** 2 / 6) + Fst / (3.0 * wf)
add("carrier", "stop finger (3 x 21, 10 long) at the hard stop", s_f, f"{Fst:.0f} N at r {rc:.1f} (36 N m)")
wr = 28.0 * math.radians(28); Lr = 183.7 - V["hip_px"] - (V["hx0"] + 2 * V["brg_w"] + V["brg_gap"] + V["retainer_t"] + 6.0)
s_r = Fst * (rc - 28.0) / (Lr * wr ** 2 / 6)
add("carrier", "stop root on the neck (13.7 x 8.25 at r 28)", s_r, f"{Fst:.0f} N at {rc - 28:.1f} above the neck (cup merge ignored)")

# journal M4 x 6 to the roll output: torque by friction
Tf = 6 * 3750 * 0.2 * 12.0
add("carrier", "journal M4 x 6 on r 12: slip torque", None, f"friction {Tf / 1e3:.0f} N m vs 36 N m roll peak: margin {Tf / PEAK:.2f}")

# ------------------------------------------------------------------ roll housing
Mb, Fb = moments_at((V["hx0"] + 10.5, 0, 0))
P0 = math.hypot(Mb[1], Mb[2]) / 14.0 + math.hypot(Fb[0], Fb[2]) / 2
add("roll housing", "6810 radial load, worst bearing", None,
    f"{P0 / 1e3:.2f} kN (bearing couple over 14 mm) vs C0 6.1 kN: s0 {6100 / P0:.2f} at 2x; {6100 / (P0 / 2):.2f} at 1x")
add("roll housing", "bearing seat pressure (O65 x 7)", P0 / (65 * 7), "projected; creep governs a printed seat (1x: half)",
    printed=P0 / 2 / (65 * 7))
# ear root: plane y -45, ear block 16 (x) x 66 (z)
Me, Fe = moments_at((V["hx0"] + 8, -45.0, 0))
b, t = 66.0, 16.0
alpha = 0.282
s_e = Me[0] / (t * b * b / 6) + Me[2] / (b * t * t / 6)
tau_e = Me[1] / (alpha * b * t * t)
add("roll housing", "ear root (16 x 66 at y -45)", math.sqrt(s_e ** 2 + 3 * tau_e ** 2),
    f"bending {s_e:.1f} MPa, torsion {tau_e:.1f} MPa")
# ear bolts: two M4 at y -53, z +-25; the frame contact is the ear outline outside the R45.5 window (y -61 .. about -38)
Mp, Fp = moments_at((V["hx0"], V["ear_y"], 0))
Ty = Mp[1] / (2 * 25.0 + 8.0)                    # about y: pivot at the far boss edge (z -33), one bolt
Tz = Mp[2] / (2 * 8.0)                            # about z: pivot at the pad edge y -61 (8 from the bolts), both bolts
add("roll housing", "ear M4 to the end frame: worst bolt tension", (Ty + Tz) / 8.78,
    f"{Ty + Tz:.0f} N vs preload 3750 N ({'joint opens' if Ty + Tz > 3750 else 'closed'}); 1x: {(Ty + Tz) / 2:.0f} N; in-plane "
    f"{Mp[0] / 1e3:.0f} N m on the two O8 sleeves 50 apart")
Ts = 8 * 2000 * 0.2 * V["roll_m_bc_r"]
add("roll housing", "roll stator M3 x 8 on r 41: slip torque", None, f"friction {Ts / 1e3:.0f} N m vs 36 N m: margin {Ts / PEAK:.2f}")

# ------------------------------------------------------------------ retainer
add("roll retainer", "outer-ring land under the leg thrust", 300.0 / (math.pi * (32.5 ** 2 - 30 ** 2)),
    "300 N side load on r 30..32.5; in the clamp stack of the 8 roll-stator M3 (preload, creep if printed)",
    printed=300.0 / (math.pi * (32.5 ** 2 - 30 ** 2)))

# ------------------------------------------------------------------ input crank
Frod = PEAK / (V["crank_r"] * math.cos(math.radians(54)))
tc = (V["fork_seat_span"] - V["fork_gap"]) / 2
add("input crank", "pin bearing in the fork cheeks", Frod / (2 * 6 * tc), f"rod {Frod:.0f} N at 36 N m (worst linkage angle 54 deg)")
add("input crank", "arm at the hub (two cheeks 4.9 x 16)", Frod * (V["crank_r"] - 18) / (2 * tc * 16 ** 2 / 6), "")
Tk = 6 * 3750 * 0.2 * 12
add("input crank", "hub M4 x 6 on r 12: slip torque", None, f"friction {Tk / 1e3:.0f} N m vs 36 N m: margin {Tk / PEAK:.2f}")

print(f"foot (x {XF}, y {YF:.1f}, z {ZF}); Fz {FZ}, side {FH} (x or y); motor-limited M_x, M_y {PEAK / 1e3:.0f} N m")
print(f"printed allowables: {PR_ALONG:.0f} along layers, {PR_ACROSS:.0f} across, {PR_CREEP:.1f} sustained; needed: worst case x 1.2")
print(f"{'part':14s} {'item':62s} {'MPa':>6s} {'6061 SF':>8s} {'print 1x/2x':>12s}  note")
for p, it, s, note, pr in rows:
    if s is None:
        print(f"{p:14s} {it:62s} {'':>6s} {'':>8s} {'':>12s}  {note}")
    else:
        printed = f"{(s / 2 if pr is None else pr):5.1f}/{s:5.1f}"
        print(f"{p:14s} {it:62s} {s:6.1f} {Y_AL / s:8.1f} {printed:>12s}  {note}")
