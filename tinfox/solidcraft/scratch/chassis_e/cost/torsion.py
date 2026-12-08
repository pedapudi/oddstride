#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Body twist of chassis E and its cost variants: one plan-view model with the end walls' own twist included.

Why a new model. NOTES' check (Structure) takes the two chords (floor below, spine/tongue/deck above) as beams
fixed at both end frames. Under body torsion the chords bend laterally in opposite directions, so at each end wall
the floor puts a moment about z into the wall's foot and the top chord puts the opposite moment into its top.
The wall is a plate in the y-z plane; that pair of moments twists it about z, and between the two motor windows
the wall is only a narrow column (|y| <= 22.5 at z 0). Its twist, and the deck tongue's Z-bend (a 38 wide riser
also twisted about z), are compliances the fixed-end model leaves out.

Model (hand-level, plan view, linear):
- Each chord is a chain of Euler-Bernoulli beams bending in the x-y plane, nodes (v, psi = rotation about z).
  The floor is one uniform beam whose EI matches lower/floor_fe.py's fixed-fixed 2,158 N/mm.
- A Z-bend or a lap joint inside a chord is a rotational spring between two nodes.
- At each wall, each chord end is joined to a wall rotation dof by its joint spring; the wall's bottom and top
  rotation dofs are joined by the wall column's St-Venant torsion spring k = G / integral(dz / J(z)),
  J(z) = b t^3 (1/3 - 0.21 t/b) of the wall section at height z between the two joints.
- The walls are rigid in their own plane: the front wall turns +phi/2 about x and the rear -phi/2, which sets the
  chord ends' lateral displacement v = -alpha z. The torque is 2U/phi.
Joint springs (screws sticking by friction): 5e4 N/mm per screw in shear and 1e5 N/mm axially, as
scratch/frame_a/torsion2.py; dowels 3e4 N/mm each in bearing. These are assumed stiffnesses (low confidence);
the result is printed with them and with rigid joints so their weight is visible.
6061: E 69 GPa, G 26 GPa.  T = 33.8 N m (1.5 x 17 kg x g x 0.135 m, diagonal support).
"""
import math, numpy as np

E, G = 69000.0, 26000.0
T_CASE = 33.8e3          # N mm
KS, KA, KD = 5e4, 1e5, 3e4
ROLL_Y, WIN_R = 68.0, 45.5


def wall_halfwidth(z, top_z, post_hy=22.0, bar_hy=30.0, ef_top=42.8):
    """Half width of the end wall's central column at height z (gen.end_frame profile, corner rounds ignored)."""
    if z < -34.0:
        return bar_hy                                   # bottom bar between the bottom lead gates
    if z <= 37.0:
        return ROLL_Y - math.sqrt(max(WIN_R ** 2 - z ** 2, 0.0))   # between the two motor windows
    if z <= ef_top:
        return 38.7                                     # under the top line, inboard of the window's top break
    return post_hy                                      # post (front) or deck land (rear)


def J_rect(b, t):
    a, c = max(b, t), min(b, t)
    return a * c ** 3 * (1 / 3 - 0.21 * c / a * (1 - c ** 4 / (12 * a ** 4)))


def k_column(t, z0, z1, **kw):
    zs = np.linspace(z0, z1, 801)
    f = [1.0 / J_rect(2 * wall_halfwidth(z, z1, **kw), t) for z in zs]
    return G / np.trapezoid(f, zs)


def k_strip(b, t, h):
    """St-Venant torsion spring of a flat strip b x t over a length h (a sheet riser twisted about its own axis)."""
    return G * J_rect(b, t) / h


def lap_k(pts, n_dowel=0, r_dowel=0.0):
    """Rotation stiffness about z of a screwed lap joint (screws in shear about their centroid) plus dowels."""
    cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
    return KS * sum((x - cx) ** 2 + (y - cy) ** 2 for x, y in pts) + n_dowel * KD * r_dowel ** 2


def flange_k(y_pull, y_push, k_leg_side):
    """Rotation stiffness of a bent flange screwed to a wall face: the end moment is a push-pull couple across the
    flange; the pull side yields by the flange leg's bending in series with the screws' axial stiffness, the push
    side bears on the wall. Lever = y_pull + y_push."""
    return (y_pull + y_push) ** 2 / (1 / k_leg_side + 1 / (2 * KA))


def leg_k(w, t, a):
    return 3 * E * (w * t ** 3 / 12) / a ** 3


class Chord:
    """segments: [(x0, x1, EI)] from rear to front, contiguous; springs: {x: k} internal rotational springs."""
    def __init__(self, name, segs, springs=None, z_front=0.0, z_rear=0.0):
        self.name, self.segs, self.springs, self.zf, self.zr = name, segs, springs or {}, z_front, z_rear


def solve(chords, walls, phi=1e-3, n_sub=20):
    """chords: [bottom, top]; walls: {'F': (kj_bottom, kcol, kj_top), 'R': (...)} -> (k N mm/rad, end moments)."""
    dofs = 0; K = {}
    def add(i, j, v):
        K[(i, j)] = K.get((i, j), 0.0) + v
    def new():
        nonlocal dofs; dofs += 1; return dofs - 1
    def spring(i, j, k):
        add(i, i, k); add(j, j, k); add(i, j, -k); add(j, i, -k)
    ends = {}; spring_log = []
    for ci, ch in enumerate(chords):
        xs = []
        for x0, x1, EI in ch.segs:
            for s in range(n_sub):
                xs.append((x0 + (x1 - x0) * s / n_sub, x0 + (x1 - x0) * (s + 1) / n_sub, EI))
        v = new(); p = new(); first = (v, p)
        for a, b, EI in xs:
            # an internal spring sits on the node at x == a
            for xs_, ks_ in ch.springs.items():
                if abs(xs_ - a) < 1e-6:
                    p2 = new(); spring(p, p2, ks_); spring_log.append((f"{ch.name} spring at x {xs_:g}", p, p2, ks_)); p = p2
            L = b - a; v2 = new(); p2 = new()
            k = EI / L ** 3 * np.array([[12, 6 * L, -12, 6 * L], [6 * L, 4 * L * L, -6 * L, 2 * L * L],
                                        [-12, -6 * L, 12, -6 * L], [6 * L, 2 * L * L, -6 * L, 4 * L * L]])
            d = [v, p, v2, p2]
            for i in range(4):
                for j in range(4):
                    add(d[i], d[j], k[i, j])
            v, p = v2, p2
        ends[ci] = {'R': first, 'F': (v, p)}
    wd = {}; named = []
    for w, (kjb, kcol, kjt) in walls.items():
        wb, wt = new(), new()
        spring(ends[0][w][1], wb, kjb); spring(ends[1][w][1], wt, kjt); spring(wb, wt, kcol)
        wd[w] = (wb, wt)
        named += [(f"{w} floor joint", ends[0][w][1], wb, kjb), (f"{w} top joint", ends[1][w][1], wt, kjt),
                  (f"{w} wall column", wb, wt, kcol)]
    Km = np.zeros((dofs, dofs))
    for (i, j), val in K.items():
        Km[i, j] += val
    u = np.zeros(dofs); fixed = np.zeros(dofs, bool)
    for ci, ch in enumerate(chords):
        for w, a, z in (('F', phi / 2, ch.zf), ('R', -phi / 2, ch.zr)):
            i = ends[ci][w][0]; u[i] = -a * z; fixed[i] = True
    fr = ~fixed
    u[fr] = np.linalg.solve(Km[np.ix_(fr, fr)], -Km[np.ix_(fr, fixed)] @ u[fixed])
    U = 0.5 * u @ Km @ u
    k = 2 * U / phi ** 2
    T = k * phi                                      # torque at this phi; moments scale to the case below
    mom = {n: abs(kk * (u[i] - u[j])) * T_CASE / T for n, i, j, kk in named + spring_log}
    return k, mom


def report(name, chords, walls, notes=()):
    k, mom = solve(chords, walls)
    kd = k / 1e3 * math.pi / 180
    print(f"\n== {name}")
    for n in notes:
        print("   ", n)
    print(f"   k = {kd:.1f} N m/deg  ->  twist {33.8 / kd:.2f} deg at 33.8 N m")
    print("   moments at the case (N m): " + ", ".join(f"{n} {m / 1e3:.0f}" for n, m in mom.items()))
    return 33.8 / kd, kd


# ------------------------------------------------------------------ shared geometry (frames/E.json, gen.py)
FI, FO = 160.8, 173.8                      # E frame inner / outer face (13 thick)
Z_FLOOR = -50.5 + 3.175 / 2                # floor mid-plane
EI_FLOOR = 2158 * (2 * FI) ** 3 / 12       # uniform beam with lower/floor_fe.py's fixed-fixed stiffness
EI = lambda b, t: E * t * b ** 3 / 12
SPINE_W, SPINE_T, SH = 38.1, 6.35, 3.175
Z_SPINE = 61.4 + SPINE_T / 2
Z_DECK = 49.25 + SH / 2
RISER_H = (61.4 + SPINE_T + SH / 2) - (49.25 + SH / 2)        # tongue mid-plane to deck mid-plane at the riser
DECK_W = 129.6


def top_chord_E(fi, spine_front=None):
    """E's top chord: deck (rear wall .. pack front), narrow deck neck, Z-riser at x -50, tongue, lap on the spine
    (x 28..46), spine to the front wall."""
    segs = [(-fi, -56.35, EI(DECK_W, SH)), (-56.35, -48.4, EI(SPINE_W, SH)), (-48.4, 28.0, EI(SPINE_W, SH)),
            (28.0, 46.0, EI(SPINE_W, SH) + EI(SPINE_W, SPINE_T)), (46.0, fi, EI(SPINE_W, SPINE_T))]
    springs = {-48.4: k_strip(SPINE_W, SH, RISER_H),
               28.0: lap_k([(4, -12), (4, 12), (14, -12), (14, 12)], 2, math.hypot(2.5, 6))}
    return Chord("top", segs, springs, z_front=Z_SPINE, z_rear=Z_DECK)


def k_wall(top, t_out, t_in=0.0, r_in=WIN_R, step_z=(-34.0, 42.8), relief_hy=35.0):
    """Wall column torsion spring, floor joint (z -47.3) to the top joint. t_out: the plate at the hip face; t_in: an
    inner layer (E-cnc2's column) between step_z, outside r_in of each roll axis and inside |y| relief_hy."""
    def J(z):
        bo = 2 * wall_halfwidth(z, top)
        if t_in <= 0 or not (step_z[0] <= z <= step_z[1]):
            return J_rect(bo, t_out)
        bi = min(2 * (ROLL_Y - math.sqrt(max(r_in ** 2 - z ** 2, 0.0))) if abs(z) < r_in else bo, 2 * relief_hy, bo)
        return J_rect(bi, t_out + t_in) + max(bo - bi, 0.0) * t_out ** 3 / 3
    zs = np.linspace(-47.3, top, 801)
    return G / np.trapezoid([1.0 / J(z) for z in zs], zs)


def floor_chord(fi):
    return Chord("floor", [(-fi, fi, EI_FLOOR)], z_front=Z_FLOOR, z_rear=Z_FLOOR)


# joint springs
J_FLOOR_LAP = lap_k([(0, -24), (0, -10), (0, 10), (0, 24)], 2, 17.3)        # E: 4 M4 up into the frame foot, 2 dowels
J_SPINE_LAP = lap_k([(0, -13), (0, -4), (0, 4), (0, 13)], 2, 9.0)           # E and both variants: spine on the post top
J_DECK_LAP = lap_k([(0, -16), (0, -4), (0, 4), (0, 16)], 2, 10.4)           # E: deck on the rear land
J_FLOOR_FLANGE = flange_k(17, 30, leg_k(40, 3.175, 8.9))   # variants: floor bent up on the wall's inner face, 4 M4 at y +-10, +-24
J_DECK_FLANGE = flange_k(20, 36, leg_k(36, 3.175, 10.8))   # variants: deck bent down on the rear wall's outer face, 4 M4 at y +-10, +-30

VARIANTS = {
    # name: (front wall (t_out, t_in), rear wall, floor joint, front top joint, rear top joint)
    "E (13 CNC frames)": ((13.0, 0.0), (13.0, 0.0), J_FLOOR_LAP, J_SPINE_LAP, J_DECK_LAP),
    "E-flat and E-cnc2 (1/2 in plate walls, E's laps)": ((12.7, 0.0), (12.7, 0.0), J_FLOOR_LAP, J_SPINE_LAP, J_DECK_LAP),
    "option: 3/4 in plate, column kept 19.05, post and foot faced to 12.7 (-X setup)":
        ((12.7, 6.35), (12.7, 6.35), J_FLOOR_LAP, J_SPINE_LAP, J_DECK_LAP),
    "rejected: 1/2 in walls with the floor and deck bent onto their faces":
        ((12.7, 0.0), (12.7, 0.0), J_FLOOR_FLANGE, J_SPINE_LAP, J_DECK_FLANGE),
}


def variant(name, rigid_walls=False, riser=True, rigid_joints=False):
    (tf, tif), (tr, tir), jf, jst, jdr = VARIANTS[name]
    fi = FO - tf
    r_in = 48.5 if tif else WIN_R
    kf = 1e15 if rigid_walls else k_wall(61.4, tf, tif, r_in)
    kr = 1e15 if rigid_walls else k_wall(49.25, tr, tir, r_in)
    if rigid_joints:
        jf = jst = jdr = 1e15
    top = top_chord_E(fi)
    if not riser:
        top.springs.pop(-48.4)
    return [floor_chord(fi), top], {'F': (jf, kf, jst), 'R': (jf, kr, jdr)}, (kf, kr)


if __name__ == "__main__":
    print("Wall column torsion springs (N mm/rad), floor joint to top joint (front / rear):")
    for n, ((tf, tif), (tr, tir), *_) in VARIANTS.items():
        r_in = 48.5 if tif else WIN_R
        print(f"   {n}: {k_wall(61.4, tf, tif, r_in):.3g} / {k_wall(49.25, tr, tir, r_in):.3g}")
    print(f"Deck tongue riser (38.1 x 3.175, {RISER_H:.1f} tall): {k_strip(SPINE_W, SH, RISER_H):.3g} N mm/rad; "
          f"joints: floor lap {J_FLOOR_LAP:.3g}, spine lap {J_SPINE_LAP:.3g}, deck lap {J_DECK_LAP:.3g}, "
          f"floor flange {J_FLOOR_FLANGE:.3g}, deck flange {J_DECK_FLANGE:.3g}")
    n0 = list(VARIANTS)[0]
    ch, w, _ = variant(n0, rigid_walls=True, riser=False, rigid_joints=True)
    report(f"{n0}: walls, joints and riser rigid (NOTES' assumptions, with the real top chord)", ch, w)
    for n in VARIANTS:
        report(n, *variant(n)[:2])
        report(n + ", riser made rigid", *variant(n, riser=False)[:2])
