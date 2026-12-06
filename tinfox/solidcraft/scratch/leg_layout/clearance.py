"""Computed arcs of the thigh side profile (leg frame x, z; hip axis at the origin, knee at (0, knee_z)).
rod side (-x): convex arc tangent to the hip and knee rounds; the tautest (largest R) whose shell (wall + gap inside
the edge) still encloses the pushrod's swept stem from the hub down to the band floor.
fold side (+x): concave arc tangent to both rounds; the shallowest (largest R) that keeps the fold gap from the folded
shin and foot (knee -48 .. -156), outside the open fork band (cheek_in_y1 .. cheek_out_y0 within the band radius).
The results are params.json thigh_rod_R and thigh_fold_R (a variant overlay carries its own values).
usage: clearance.py [stl_dir]   (shin_inner, shin_outer, shin_spine, foot STLs in the leg frame)"""
import math, sys, pathlib, numpy as np
import os
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import tinfox_params                        # the variant overlay (TINFOX_PARAMS) sets the hip round and the band planes
_V = tinfox_params.values()
RH, RK, KZ = _V["thigh_head_r"], 21.5, _V["knee_z"]   # hip round (= cup seam: R44 on RS02), knee round (6201 seat R16 + 5.5 wall)
BAND_Y = (_V["cheek_in_y1"], _V["cheek_out_y0"])     # the open fork band between the cheeks (RS02: y 54 .. 88)
CR, PH, EYE, STEM = 28.0, 78.0, 7.5, 4.75  # crank / rocker radius, phase, rod eye radius, stem half width
WALL, ROD_GAP, FOLD_GAP = 3.0, 1.2, 2.0
BAND_R, BAND_FLOOR = 69.0, 0.6941 * KZ    # fork band (open between the cheeks) and its floor
KNEE_RANGE = (-48.0, -156.0)


def circle_centre(R, convex):
    """centre (x > 0) of a circle of radius R tangent to both rounds: internally (convex arc encloses them) or
    externally (concave arc)"""
    dH, dK = (R - RH, R - RK) if convex else (R + RH, R + RK)
    cz = (dH ** 2 - dK ** 2 + KZ ** 2) / (2 * KZ)
    return np.array([math.sqrt(dH ** 2 - cz ** 2), cz])


def edge_x(R, convex, z):
    """x of the arc at height z (rod side arc is the far side, -x; fold side arc the near side, +x)"""
    c = circle_centre(R, convex)
    return c[0] - math.sqrt(R ** 2 - (z - c[1]) ** 2) if convex else c[0] - math.sqrt(R ** 2 - (z - c[1]) ** 2)


def rod_extreme_x():
    """most -x point of the pushrod stem over the knee range: the stem is parallel to the thigh (parallelogram)"""
    a = [PH - kd for kd in np.linspace(*KNEE_RANGE, 109)]
    return min(CR * math.cos(math.radians(t)) for t in a) - STEM


def bisect(ok, lo, hi, n=40):
    """largest R in [lo, hi] with ok(R) (ok true at lo)"""
    for _ in range(n):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if ok(m) else (lo, m)
    return lo


def rod_side():
    """the shell's inner wall (the arc inset by WALL: same centre, radius R - WALL) keeps ROD_GAP horizontally from the
    vertical stem extreme at every height from the band floor up (the stem is vertical when it is outermost)"""
    need = rod_extreme_x() - ROD_GAP                          # inner wall at or beyond this x
    zs = np.linspace(BAND_FLOOR, -RH * 0.2, 60)
    def wall_x(R, z):
        c = circle_centre(R, True); return c[0] - math.sqrt((R - WALL) ** 2 - (z - c[1]) ** 2)
    ok = lambda R: all(wall_x(R, z) <= need for z in zs)
    return bisect(ok, 120.0, 5000.0), need - WALL


def folded_points(stl_dir):
    import trimesh
    pts = []
    for n in ("shin_inner", "shin_outer", "shin_spine", "foot"):
        m = trimesh.load(pathlib.Path(stl_dir) / f"{n}.stl"); pts.append(np.asarray(m.vertices))
    P = np.vstack(pts)
    out = []
    for kd in np.linspace(*KNEE_RANGE, 12):
        t = math.radians(kd); c, s = math.cos(t), math.sin(t)
        x, y, z = P[:, 0], P[:, 1], P[:, 2] - KZ
        X, Z = c * x + s * z, -s * x + c * z + KZ
        band = (y > BAND_Y[0]) & (y < BAND_Y[1]) & (np.hypot(X, Z - KZ) < BAND_R)
        out.append(np.c_[X, Z][~band])
    return np.vstack(out)


def fold_side(stl_dir):
    Q = folded_points(stl_dir)
    def ok(R):
        c = circle_centre(R, False); dH, dK = R + RH, R + RK
        zt0, zt1 = RH * c[1] / dH, KZ + RK * (c[1] - KZ) / dK        # tangent points on the hip and knee rounds
        q = Q[(Q[:, 1] < zt0) & (Q[:, 1] > zt1)]
        ex = c[0] - np.sqrt(R ** 2 - (q[:, 1] - c[1]) ** 2)
        return bool(np.all(q[:, 0] - ex >= FOLD_GAP))
    lo = (abs(KZ) - RH - RK) / 2 + 0.5
    return (bisect(ok, lo, 20000.0) if ok(lo) else None), len(Q)


if __name__ == "__main__" and "--shin" not in sys.argv:
    Rr, need = rod_side()
    print(f"rod side: stem extreme x {rod_extreme_x():.2f}, edge needs x <= {need:.2f} above z {BAND_FLOOR:.1f}: R_rod = {Rr:.1f}")
    c = circle_centre(Rr, True); print("  centre", c.round(2))
    if len(sys.argv) > 1:
        Rf, n = fold_side(sys.argv[1]); print(f"fold side: {n} folded points; R_fold = {Rf}")
        if Rf: print("  centre", circle_centre(Rf, False).round(2))


# ---- shin -----------------------------------------------------------------------------------------------------------
# side profile: knee round (same circle as the thigh's), ankle round R = half the ankle width at sh_bz (the foot cuff),
# front (+x) and rear (-x) convex arcs tangent to both: the tautest arcs that keep the printed skin over the 6061 spine
# and a flat land round each clamp counterbore inside the R1 round.
AZ, RA = KZ - 118.0, 12.0                  # ankle face sh_bz = foot_z + 30, ankle half width (24 wide foot interface)
SKIN, R1, LAND, CB_R = 2.5, 5.0, 2.0, 4.25


def shin_centre(R, side):
    """centre of a convex arc of radius R tangent (internally) to the knee and ankle rounds; side +1 = front arc
    (centre at -x), -1 = rear arc (centre at +x)"""
    L = KZ - AZ; dK, dA = R - RK, R - RA
    cz = (dA ** 2 - dK ** 2 - L ** 2) / (2 * L)          # relative to the knee centre
    return np.array([-side * math.sqrt(dK ** 2 - cz ** 2), KZ + cz])


def shin_side(side):
    from shapely.geometry import Polygon, LineString
    import json
    sp = Polygon(json.load(open(pathlib.Path(__file__).parents[1] / "knee_brg/spine_outline.json"))["outline"]).buffer(SKIN)
    zs = np.linspace(KZ - RK, AZ + 2, 50)
    need = []
    for z in zs:
        s = sp.intersection(LineString([(-100, z), (100, z)]))
        if not s.is_empty: need.append((z, s.bounds[2] if side > 0 else s.bounds[0]))
    S_CL = ((KZ - 37, 3.5 * math.sin(math.pi * 37 / 118)), (KZ - 105, 3.5 * math.sin(math.pi * 105 / 118)))
    need += [(z, x + side * (CB_R + LAND + R1)) for z, x in S_CL]
    def ok(R):
        c = shin_centre(R, side)
        for z, x in need:
            ex = c[0] + side * math.sqrt(R ** 2 - (z - c[1]) ** 2)
            if side * (ex - x) < 0: return False
        return True
    return bisect(ok, 60.0, 20000.0)


if __name__ == "__main__" and "--shin" in sys.argv:
    for sd, nm in ((1, "front"), (-1, "rear")):
        R = shin_side(sd); print(f"shin {nm}: R = {R:.1f}, centre {shin_centre(R, sd).round(2)}")


def shin_rear_concave(bow):
    """concave rear arc whose depth below the straight knee-ankle tangent line is `bow` (look parameter); checked
    against the spine skin"""
    from shapely.geometry import Polygon, LineString
    import json
    def centre(R):
        L = KZ - AZ; dK, dA = R + RK, R + RA
        cz = (dA ** 2 - dK ** 2 - L ** 2) / (2 * L)
        return np.array([-math.sqrt(dK ** 2 - cz ** 2), KZ + cz])
    def depth(R):
        c = centre(R); zm = (KZ + AZ) / 2
        x_arc = c[0] + math.sqrt(R ** 2 - (zm - c[1]) ** 2)
        tl = math.asin((RK - RA) / (KZ - AZ)); x_line = -(RK + RA) / 2 / math.cos(tl)
        return x_arc - x_line
    R = bisect(lambda R: depth(R) >= bow, 80.0, 50000.0)
    sp = Polygon(json.load(open(pathlib.Path(__file__).parents[1] / "knee_brg/spine_outline.json"))["outline"]).buffer(SKIN)
    c = centre(R); worst = 1e9
    for z in np.linspace(KZ - RK, AZ + 2, 40):
        s = sp.intersection(LineString([(-100, z), (100, z)]))
        if s.is_empty: continue
        worst = min(worst, s.bounds[0] - (c[0] + math.sqrt(R ** 2 - (z - c[1]) ** 2)))
    return R, worst
