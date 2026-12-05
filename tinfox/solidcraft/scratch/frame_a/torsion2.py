#!/usr/bin/env python3
"""Body torsion, one hand model for frame A (as built, and with the two-point clamped deck tie) and frame B.
SolidCraft has no FEA; these are hand models.

Load: T = 1.5 x 17 kg x 9.81 x 0.135 m = 33.8 N m about X between the hip pairs; limit 0.5 deg.
Two parallel paths:
 (1) two-flange (warping) path: the end diaphragms (posts / end frames) turn about X, so the deck and the
     floor are pushed sideways in opposite directions; each plate resists as a beam bent in its own plane
     whose ends are held against turning about Z by rotational springs kr (the joint to the diaphragm).
     Lateral compliance of one plate with antisymmetric end shear V and spring-restrained ends:
       c = int (L/2 - x)^2 / EI(x) dx + int 1.2 / (G A(x)) dx + L^2 / (2 kr)
     k_path = h^2 / (c_deck + c_floor)       (h = deck mid-plane to floor mid-plane)
 (2) St-Venant path: each plate as an open strip in torsion, k = G J / L (only if the diaphragm can put a
     torque into the plate: a couple of screws spread in Y).
Joints: M4 ISO 4762 clamped at 1.9 kN preload, friction coefficient 0.3 (bare aluminium), stick stiffness
5e4 N/mm per screw in shear and 1e5 N/mm per screw axially (assumed); slip when the friction demand at a
screw exceeds 0.3 x 1.9 kN = 570 N. Plates 6061/5052, E 69 GPa, G 26 GPa, t 3.175."""
import math

E, G, t = 69000.0, 26000.0, 3.175
T = 1.5 * 17 * 9.81 * 135.0
h = 98.4
mu, Fp = 0.3, 1900.0
ks_shear, ks_axial = 5e4, 1e5
slip = mu * Fp
LIM = 0.5


def plate_c(segs, kr):
    """segs: [(length, width)] along X, symmetric; kr: end rotational spring (N mm/rad), inf for fixed."""
    L = sum(s[0] for s in segs)
    c, x = 0.0, 0.0
    for Ls, b in segs:
        n = 200
        for i in range(n):
            xm = x + (i + 0.5) * Ls / n
            c += (L / 2 - xm) ** 2 / (E * t * b ** 3 / 12) * Ls / n
        c += 1.2 * Ls / (G * b * t)
        x += Ls
    c += L ** 2 / (2 * kr) if kr != math.inf else 0.0
    return c, L


def series(*k):
    return 1 / sum(1 / x for x in k)


def report(name, deck, floor, sv, notes, stresses):
    cd, Ld = plate_c(*deck)
    cf, Lf = plate_c(*floor)
    k_w = h ** 2 / (cd + cf)
    k = k_w + sum(sv)
    th = T / k
    Tw = T * k_w / k                    # share of the torque on the two-flange path
    F = Tw / h                          # lateral force in each plate
    print(f"\n== {name}")
    for n_ in notes:
        print("   ", n_)
    print(f"   two-flange path k = {k_w:.3g} N mm/rad (deck c = {cd:.3g}, floor c = {cf:.3g} mm/N); St-Venant paths {[f'{x:.3g}' for x in sv]}")
    print(f"   twist {math.degrees(th):.3f} deg  ->  {'PASS' if math.degrees(th) <= LIM else 'FAIL'} (limit {LIM})")
    print(f"   plate lateral force {F:.0f} N, deck end moment {F*Ld/2/1e3:.1f} N m, floor end moment {F*Lf/2/1e3:.1f} N m")
    for s in stresses:
        s(F, Ld, Lf, th)
    return th


INF = math.inf
# ---------------- frame A geometry ----------------
A_deck = [(41.5, 112.0), (192.0, 200.0), (41.5, 112.0)]       # X +-137.5; front prongs |Y| 44..100 (2 x 56), rear full 200 (conservative: prongs both ends)
A_floor = [(43.1, 50.0), (192.0, 200.0), (43.1, 50.0)]        # tongues |Y| <= 25 to the bend at X 139.1
# floor-to-post rotation about Z: the tongue's in-plane moment enters the flange through the two bottom-bend legs
# (|Y| 18..25, 7 wide, 3.175, about 13 mm free to the clamp at the Z -25 sleeve) in out-of-plane bending
leg_k = 3 * E * (7 * t ** 3 / 12) / 13 ** 3
kr_floor_A = 2 * leg_k * 21.5 ** 2
# deck-to-post with two clamped M4 at Y +-50 into the post's top edge; gusset out-of-plane bending (mean depth 20, 25 long)
kr_deck_joint = 2 * ks_shear * 50 ** 2
g_k = 3 * E * (20 * 9.525 ** 3 / 12) / 25 ** 3
kr_deck_gusset = g_k * 100 * 50
kr_deck_A2 = series(kr_deck_joint, kr_deck_gusset)
sv_deck_A = G * (2 * 56 * t ** 3 / 3) / 275      # deck torque from the end couple, prongs govern
sv_floor_A = 1 / ((86 / (G * 50 * t ** 3 / 3)) + (192 / (G * 200 * t ** 3 / 3)))


def legs_stress(F, Ld, Lf, th):
    M = F * Lf / 2
    Fl = M / 43.0
    s = Fl * 13 * 6 / (7 * t ** 2)
    print(f"   floor bend legs: {Fl:.0f} N each -> bending {s:.0f} MPa (5052-H32 yield 193)")


def tongue_tau(Tsv):
    def f(F, Ld, Lf, th):
        tau = 3 * Tsv(th) / (50 * t ** 2)
        print(f"   floor tongue St-Venant shear {tau:.0f} MPa (shear yield about 112)")
    return f


def deck_slip(F, Ld, Lf, th):
    M = F * Ld / 2
    per = math.hypot(M / 100.0, F / 2)
    Tsv = sv_deck_A * th
    vert = Tsv / 100.0
    print(f"   deck screws (Y +-50): friction demand {per:.0f} N vs {slip:.0f} N capacity -> {'holds' if per < slip else 'SLIPS'}; "
          f"axial from the deck torque {vert:.0f} N vs 1.9 kN preload")


# as built: deck on one tab per post (pinned in Z rotation, no torque couple)
report("Frame A as built (one tab per post, flange not clamped)",
       (A_deck, 1e-9), (A_floor, kr_floor_A), [sv_floor_A],
       [f"deck joint: one tab in a 0.2 mm slot -> free to turn; floor joint kr = {kr_floor_A:.3g} N mm/rad (bend legs)"],
       [legs_stress, tongue_tau(lambda th: sv_floor_A * th)])
# with the two-point clamped deck tie
report("Frame A with two clamped M4 per post at Y +-50 (proposed)",
       (A_deck, kr_deck_A2), (A_floor, kr_floor_A), [sv_floor_A, sv_deck_A],
       [f"deck joint kr = {kr_deck_A2:.3g} (screws {kr_deck_joint:.3g} in series with gussets {kr_deck_gusset:.3g}); floor joint kr = {kr_floor_A:.3g} (bend legs, unchanged)"],
       [legs_stress, tongue_tau(lambda th: sv_floor_A * th), deck_slip])
# what the floor joint would need: floor fixed to the post as well
report("Frame A, two-point deck tie AND a floor joint as stiff as the deck joint (not buildable with the current floor/post)",
       (A_deck, kr_deck_A2), (A_floor, kr_deck_A2), [sv_floor_A, sv_deck_A], ["bound: shows the floor joint is what governs"], [])

# ---------------- frame A v4 (current): flat 6061 end walls, bent 5052 floor and deck ----------------
# Spring stiffness of a joint that turns about Z with a push side (a) and a pull side (b) at +-y: the
# end moment is a couple, so the two sides act in series across the lever 2y: kr = (2y)^2 * series(ka, kb).
def cant(w, d, a):
    """out-of-plane cantilever stiffness, width w, thickness d, length a"""
    return 3 * E * (w * d ** 3 / 12) / a ** 3

A4_deck = [(249.6, 200.0), (6.4, 112.0)]       # X -129.6 (rear clip legs) .. 120 full width, 120..126.4 prongs |Y| 44..100
A4_floor = [(43.1, 84.0), (192.0, 200.0), (43.1, 84.0)]   # tongues |Y| <= 42 to the bottom bends at X +-139.1
WT = 9.525
k_tab = cant(12, t, 8.0)                         # front deck up-tab, 8 mm from the deck plane to the screw (Z 62.3)
k_fl = cant(25, t, 9.1)                          # floor flange: floor mid-plane (Z -47.6) to the screw (Z -38.5); width = head 7 + 2 x 9.1 (45 deg spread)
k_foot = cant(14, WT, 11.0) if False else 3 * E * (14 * WT ** 3 / 12) / 11.0 ** 3   # wall foot band, Y 25 -> 36, 14 deep
def a4_case(depth):
    k_band = 3 * E * (depth * WT ** 3 / 12) / 30.5 ** 3   # wall top band out of plane: gate edge |Y| 34 -> tooth 64.5
    kr_front = 129.0 ** 2 * series(k_band, series(k_band, k_tab, ks_axial))
    r_d = math.hypot(28.0, 3.94)                 # rear block: 4 deck screws at X -128.75/-120.875, Y +-28
    kr_rear = series(4 * ks_shear * r_d ** 2, 40.0 ** 2 * ks_axial)   # deck->block shear, block->wall: 2 M4 at Y +-20 (push side bears)
    kr_deck = 2 / (1 / kr_front + 1 / kr_rear)   # unequal end springs: c = L^2/4 (1/kr1 + 1/kr2)
    kr_floor = 72.0 ** 2 * series(k_foot, series(k_foot, k_fl, ks_axial))
    sv_d = series(G * (200 * t ** 3 / 3) / 256.0, 2 * ks_shear * 28.0 ** 2)
    sv_f = 1 / ((86.2 / (G * 84 * t ** 3 / 3)) + (192 / (G * 200 * t ** 3 / 3)))
    def stresses(F, Ld, Lf, th):
        Md, Mf = F * Ld / 2, F * Lf / 2
        Ft = Md / 129.0
        print(f"   front deck tab: {Ft:.0f} N per tab -> tab bending {Ft * 8 * 6 / (12 * t ** 2):.0f} MPa (5052-H32 yield 193); "
              f"screw axial {Ft:.0f} N vs 1.9 kN preload; wall band root (7 x 9.525) {Ft * 30.5 * 6 / (7 * WT ** 2):.0f} MPa (6061-T6 yield 276)")
        cap = 4 * slip * r_d
        print(f"   rear block: deck end moment {Md/1e3:.1f} N m vs friction capacity of the 4 deck screws {cap/1e3:.1f} N m -> "
              f"{'holds' if Md < cap else 'SLIPS'} (margin {cap/Md:.2f}); wall screws axial {Md/40:.0f} N vs 1.9 kN preload (margin {1900/(Md/40):.2f})")
        Ff = Mf / 72.0
        sf = Ff * 9.1 * 6 / (25 * t ** 2)
        print(f"   floor flange screws (Y +-36): {Ff:.0f} N axial vs 1.9 kN preload (margin {1900/Ff:.2f}); flange bending {sf:.0f} MPa (5052-H32 yield 193, margin {193/sf:.2f})")
        print(f"   front tab screws: friction is not needed (axial couple); margins tab {193/(Ft * 8 * 6 / (12 * t ** 2)):.2f}, band {276/(Ft * 30.5 * 6 / (7 * WT ** 2)):.2f}")
    report(f"Frame A v4, wall top band mean depth {depth} mm",
           (A4_deck, kr_deck), (A4_floor, kr_floor), [sv_d, sv_f],
           [f"deck kr: front {kr_front:.3g} (band {k_band:.3g} N/mm, tab {k_tab:.3g}), rear {kr_rear:.3g} (rear block) -> {kr_deck:.3g}",
            f"floor kr {kr_floor:.3g} (flange {k_fl:.3g} N/mm, wall foot band {k_foot:.3g})"],
           [stresses])
for depth in (7.0, 10.0):
    a4_case(depth)

# ---------------- frame B, same method ----------------
B_deck = [(277.9, 200.0)]                                         # end-frame screw rows at X +-138.95
B_floor = [(27.0, 48.0), (192.0, 200.0), (27.0, 48.0)]            # tongues |Y| <= 24 from X 96 to the frame foot screws (about 123)
# deck to end frame: 3 M4 per side at |Y| 56, 72, 88; the frame's top band over the motor window (13 thick in X,
# 6.45 deep at the window top, about 12 mean) bends out of plane from the central web (|Y| 25.2) to the screws
kr_B_deck_joint = ks_shear * 2 * (56 ** 2 + 72 ** 2 + 88 ** 2)
for depth in (6.45, 12.0):
    band_k = 3 * E * (depth * 13 ** 3 / 12) / 47 ** 3
    kr_B_band = 2 * band_k * 72 ** 2
    kr_B_deck = series(kr_B_deck_joint, kr_B_band)
    kr_B_floor = ks_shear * 4 * (10.5 ** 2 + 14 ** 2)               # 4 M4 at X 118/139, Y +-14 into the frame foot
    def b_slip(F, Ld, Lf, th, kd=kr_B_deck):
        Mf = F * Lf / 2
        cap = 4 * slip * math.hypot(10.5, 14)
        Md = F * Ld / 2
        capd = slip * 2 * (56 + 72 + 88) * 1.0                        # moment capacity of the six deck screws (friction x radius, X offsets 0)
        print(f"   floor joint moment {Mf/1e3:.1f} N m vs slip capacity {cap/1e3:.1f} N m -> {'holds' if Mf < cap else 'SLIPS'}; "
              f"deck joint {Md/1e3:.1f} N m vs {capd/1e3:.1f} N m")
    sv_B = [G * (200 * t ** 3 / 3) / 277.9, 1 / ((54 / (G * 48 * t ** 3 / 3)) + (192 / (G * 200 * t ** 3 / 3)))]
    report(f"Frame B, end-frame top band depth {depth} mm (racking) and screw-joint compliance included",
           (B_deck, kr_B_deck), (B_floor, kr_B_floor), sv_B,
           [f"deck joint kr = {kr_B_deck:.3g} (screws {kr_B_deck_joint:.3g}, band {kr_B_band:.3g}); floor joint kr = {kr_B_floor:.3g}"],
           [b_slip])
print("\nThe frame B review's 0.077 deg assumed rigid end frames and joints (kr infinite):")
report("Frame B, rigid joints (review assumption, same plates)", (B_deck, INF), (B_floor, INF), [], [], [])
