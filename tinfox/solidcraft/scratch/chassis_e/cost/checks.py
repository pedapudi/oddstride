#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Hand checks for the chassis E cost variants (E-flat and E-cnc2 share the geometry; cost/gen_variants.py).

1. Wall laps at the 33.8 N m torsion case: friction of the four M4, then the two dowels for the rest
   (moments from cost/torsion.py; preload and friction as NOTES.md, Structure).
2. The rejected flange joint: a 1/8 in floor flange carrying the same moment as plate bending.
3. Hip mount: out-of-plane bending of the wall column at twice the operating leg load (report-phase2-draft.md,
   Load cases): 500 N normal and 300 N friction-limited side load per foot, both legs of one end at once.
4. Printed roll-stop block (PETG-CF, 15 MPa allowable as the leg checks use) at 590 N (twice the torque at the
   contact) and 735 N (the earlier hand figure).
HAND calculations on section properties; no finite elements except the wall check in cost/wall_fe.py.
"""
import math, sys, pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import torsion

T = 12.7
FO, FI = 173.8, 173.8 - 12.7
PRELOAD, MU = 3750.0, 0.2          # M4 12.9 into 6061 taps; dry aluminium (NOTES.md)

# ---------------------------------------------------------------- 1. laps
name = "E-flat and E-cnc2 (1/2 in plate walls, E's laps)"
ch, w, _ = torsion.variant(name)
k, mom = torsion.solve(ch, w)
print(f"1. Laps at the 33.8 N m case ({name}; twist {33.8 / (k / 1e3 * math.pi / 180):.2f} deg)")
LAPS = {   # joint: (model moment key, screw radii from the joint centre, dowel positions (x, y) in the wall)
    "front floor lap": ("F floor joint", (10, 10, 24, 24), ((FI + 3.5, 17), (FO - 3.5, -17))),
    "rear floor lap": ("R floor joint", (10, 10, 24, 24), ((FI + 3.5, 17), (FO - 3.5, -17))),
    "spine on front post": ("F top joint", (4, 4, 13, 13), ((FI + 3.5, 8.5), (FO - 3.5, -8.5))),
    "deck on rear land": ("R top joint", (4, 4, 16, 16), ((FI + 3.5, 10), (FO - 3.5, -10))),
}
for j, (key, radii, dw) in LAPS.items():
    M = mom[key]                                       # N mm
    Mf = MU * PRELOAD * sum(radii)
    s = math.dist(*dw)
    Fd = max(M - Mf, 0) / s
    tau = Fd / (math.pi * 4 ** 2 / 4)
    brg = Fd / (4 * 5.65)                              # 12 long pin: 6.35 in the sheet or spine, 5.65 in the wall
    # shear-out of the 1.5 ligament toward the face (the couple pushes the pins along x): two planes 2.5 long x 5.65
    so = 2 * 0.6 * 276 * 2.5 * 5.65
    print(f"   {j:20s} M {M / 1e3:4.0f} N m; friction {Mf / 1e3:4.1f}; pins {s:4.1f} apart carry {Fd:5.0f} N each: "
          f"pin shear {tau:4.0f} MPa, wall bearing {brg:3.0f} MPa, ligament shear-out capacity {so / 1e3:.1f} kN "
          f"({so / max(Fd, 1):.1f}x)")

# ---------------------------------------------------------------- 2. the rejected flange
M = mom["F floor joint"]
w_f = 60.0                                             # flange |y| <= 30 (the wall's foot width; lead gates beyond)
Tpull = M / (2 / 3 * w_f)                              # linear bearing across the width: resultant on the pulling half
for lever, width in ((7.2, w_f), (10.0, 30.0), (11.9, 27.0)):
    sig = Tpull * lever / (width * 3.175 ** 2 / 6)
    print(f"2. 1/8 floor flange, M {M / 1e3:.0f} N m: pull {Tpull:.0f} N, leg lever {lever} mm over {width:.0f} mm -> {sig:.0f} MPa "
          f"(6061-T6 yield 276)") if lever == 7.2 else print(f"   lever {lever} mm over {width:.0f} mm -> {sig:.0f} MPa")

# ---------------------------------------------------------------- 3. hip mount, out-of-plane wall bending
# foot at the stand pose relative to the hip's roll axis at the wall face: 76 ahead (x, hip axis e_fo - hx0),
# 139 out (y), 280 below (z) (cost/twist_limit.py). M_y = Fz * 76 goes to the two ear bolts (z +-25) as a couple.
Fz, Fy, rx = 500.0, 300.0, 76.0
My = Fz * rx                                           # per leg, N mm
P = 2 * My / 50.0                                      # both legs of one end: x-forces at z +25 and -25 on the column
print(f"3. Hip mount: each leg's normal load gives {My / 1e3:.0f} N m about y, {My / 50:.0f} N per ear bolt; "
      f"both legs together {P:.0f} N at z +-25")
for wall_name, z1 in (("front (to the spine lap)", 61.4), ("rear (to the deck land)", 49.25)):
    z0 = -47.3
    L = z1 - z0
    R = P * 50.0 / L                                   # pinned at the laps (they hold x, little moment about y)
    m_lo = R * (-25 - z0)
    m_hi = abs(R * (25 - z0) - P * 50.0)
    mmax, zat = (m_hi, 25) if m_hi > m_lo else (m_lo, -25)
    b = 2 * (68 - math.sqrt(45.5 ** 2 - zat ** 2)) - 2 * 3.3   # column width at the bolts, less the two taps
    sig = mmax / (b * T ** 2 / 6)
    print(f"   {wall_name}: column {L:.0f} long, peak {mmax / 1e3:.1f} N m at z {zat}, net width {b:.0f} -> {sig:.0f} MPa "
          f"(E at 13: {sig * (T / 13) ** 2:.0f})")
Mz = Fy * rx
print(f"   side load: {Mz / 1e3:.1f} N m about z per leg into its ears; both feet pushed outward put opposite couples on "
      f"the column between y +-15: {Mz / (60 * T ** 2 / 6):.0f} MPa over a 60 tall strip")

# ---------------------------------------------------------------- 4. printed stop block
print("4. Printed stop block (fin 12 x 60 over the block's length, E's lens head x +20.05 .. +31.45 from the wall face)")
for F in (590.0, 735.0):
    xl, yc = 31.45 - 11.4 / 2, 21.5                    # contact at the head's mid-length, at the lens tip (worst lever)
    h_arm = 2 * (12 - 3.8 * 6 / 21.5)                  # lens height where the head meets the fin (y 6)
    s_arm = F * (yc - 6) / (11.4 * h_arm ** 2 / 6)
    I = 12 * 60 ** 3 / 12 - 2 * (12 * 4.5 ** 3 / 12 + 12 * 4.5 * 22 ** 2)
    s_fin = F * xl / (I / 30)
    tau = F * yc / (0.291 * 12 ** 2 * 60)              # rectangular torsion, h/b = 5
    vm = math.sqrt(s_fin ** 2 + 3 * tau ** 2)
    t_scr = F * xl * 52 / (52 ** 2 + 8 ** 2)
    print(f"   {F:.0f} N: head arm {s_arm:4.1f} MPa, fin root bending {s_fin:3.1f} + torsion {tau:3.1f} -> {vm:4.1f} MPa "
          f"(allowable 15: margins {15 / s_arm:.2f}, {15 / vm:.2f}); far screw {t_scr:.0f} N, torque as screw shear "
          f"{F * yc / 44:.0f} N each")
