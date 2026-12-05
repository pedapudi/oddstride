#!/usr/bin/env python3
"""Frame A body torsion: hand models only (SolidCraft has no FEA). Load case from the frame B review:
T = 1.5 x 17 kg x 9.81 x 0.135 m = 33.8 N m about X between the front and rear hip pairs; limit 0.5 deg.
Dimensions are the built frame A parts (parts/a_*.json). Aluminium E 69 GPa, G 26 GPa.

Model 1 (as built): each hip post meets the deck at one tab in a slot (0.2 mm clearance per side), which
pins the deck in its plane, so the deck takes no torque. The whole torque passes through the floor:
tongue |Y| <= 25 (X 96 .. 139.1, both ends) in St-Venant torsion, plus the base (open plate, or a closed
box if the side door and panel carry shear).
Model 2 (proposed fix): the deck is tied to each post at two points spread in Y with no slop, so deck
and floor act as the two flanges of a box with rigid end posts (the frame B review's model): torsion
becomes opposite in-plane lateral bending of deck and floor, k = h^2 / (1/k_deck + 1/k_floor)."""
import math

E, G = 69000.0, 26000.0          # N/mm2
T = 1.5 * 17 * 9.81 * 135.0      # N mm
lim = 0.5
t = 3.175
h = (49.25 + t / 2) - (-46 - t / 2)          # deck mid-plane to floor mid-plane, 98.4
J = lambda b, th=t: b * th ** 3 / 3          # thin strip St-Venant constant
deg = math.degrees
tau_y_5052 = 0.58 * 193                       # shear yield estimate, 5052-H32 (MPa)

print(f"T = {T/1e3:.1f} N m, h = {h:.1f} mm, limit {lim} deg")
# ---- model 1 ----
L_tongue, b_tongue = 139.1 - 96, 50.0
L_base, b_base = 192.0, 200.0
k_tongue = G * J(b_tongue) / L_tongue
k_base_open = G * J(b_base) / L_base
th_tongues = 2 * T / k_tongue
th_base_open = T / k_base_open
tau_tongue = 3 * T / (b_tongue * t ** 2)
print("\nModel 1, as built (deck pinned at each post):")
print(f"  floor tongue J = {J(b_tongue):.0f} mm4, k = {k_tongue:.3g} N mm/rad per end, twist {deg(th_tongues):.1f} deg for both ends")
print(f"  floor base open plate J = {J(b_base):.0f} mm4, twist {deg(th_base_open):.1f} deg")
# closed middle: deck + floor + door and panel (PETG-CF skin, G about 1.3 GPa, 3 mm) as a Bredt cell over X +-96.5
A = h * 198.0
Gp, tp = 1300.0, 3.0
dth_dx = T / (4 * A ** 2) * (2 * 198.0 / (G * t) + 2 * h / (Gp * tp))
th_box = dth_dx * 193.0
q = T / (2 * A)
print(f"  base as a closed box with the doors as shear webs: twist {deg(th_box):.3f} deg, shear flow {q:.2f} N/mm, {q*193:.0f} N per door")
print(f"  total with doors closed: {deg(th_tongues + th_box):.1f} deg; open: {deg(th_tongues + th_base_open):.1f} deg  -> FAIL (limit {lim})")
print(f"  tongue shear stress 3T/(b t^2) = {tau_tongue:.0f} MPa vs about {tau_y_5052:.0f} MPa shear yield (5052-H32) -> yields")

# ---- model 2 ----
def lateral_k(segs):
    """series lateral stiffness of plate segments (length L, width b) loaded by an end shear with both ends held
    against rotation about Z (fixed-guided): bending 12EI/L^3 and shear GA/L in series per segment."""
    c = 0.0
    for L, b in segs:
        I = t * b ** 3 / 12
        c += L ** 3 / (12 * E * I) + L / (G * b * t / 1.2)
    return 1 / c
L_posts = 2 * 137.5
k_deck = lateral_k([(L_posts, 200.0)])
k_floor = lateral_k([(L_tongue, b_tongue), (L_base, b_base), (L_tongue, b_tongue)])
k_box = h ** 2 / (1 / k_deck + 1 / k_floor)
th2 = T / k_box
slop = 0.2
print("\nModel 2, deck tied to each post at two points spread in Y, no slop (frame B review model):")
print(f"  k_deck {k_deck:.0f} N/mm, k_floor {k_floor:.0f} N/mm (tongues included), k = {k_box:.3g} N mm/rad, twist {deg(th2):.3f} deg -> PASS if the joints are tight")
print(f"  free play: a {slop} mm slot clearance at the deck alone allows {deg(2*slop/h):.2f} deg before the deck takes load")
F_pair = T / h
print(f"  deck/post lateral shear {F_pair:.0f} N per end; with ties spread 2 x 53 mm (front) and 2 x 15 mm (rear) the tie couple "
      f"for the deck's end moment is carried by M4 screws in shear (no slot slop if the screws clamp)")
# warning on B's rigid-end-frame assumption: B end frame (13 mm 6061 plate, 194 wide, motor windows) racking
print("\nNote: the frame B review's k assumes rigid end frames; the end frames' own in-plane racking and the screw joints add compliance not in that number.")
