"""Tinfox body frame A, version 2: flat-cut and bent sheet parts for SendCutSend.

Coordinates are the Tinfox assembly frame in mm: X forward, Y left, Z up.
Every part is defined by flat panels joined by 90-degree bends. The same panel
outlines produce the 3D solid (STEP) and the flat pattern (DXF), so the two
cannot drift apart.

Parts (one floor, one deck, one inner wall, two identical hip posts, two printed stops):
  floor      5052-H32 0.125 in, 5 bends: -Y wall, and a Z-profile at each hip
             (hip flange up behind the post, then a return over the post top
             that seats the sensor cradle).
  deck       5052-H32 0.125 in, 3 bends: a down-flange inside the -Y wall and
             a down-flange at each hip lapped on the floor's hip flange.
  inner_wall 5052-H32 0.125 in, 2 bends: Z-channel that closes the torsion cell
             and backs the contact carrier.
  hip_post   6061-T6 0.250 in, flat, quantity 2: the sleeve bearing plate.
  bump_stop  printed PETG, quantity 2: roll over-travel stop under each hip pair.

Run:  .venv/bin/python -I frame_a.py   (writes step/, dxf/ and mesh/frame_a.stl)
"""
from __future__ import annotations
import math, json
from pathlib import Path
import numpy as np
import cadquery as cq
from OCP.gp import gp_Trsf
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform

OUT = Path(__file__).resolve().parent
T_AL = 3.175          # 0.125 in 5052-H32
T_POST = 6.35         # 0.250 in 6061-T6
R_IN = T_AL           # inside bend radius 1t (SendCutSend 5052 page: as low as 1x thickness)
K = 0.42              # K-factor assumed; confirm in the SendCutSend bending calculator before ordering
BA = math.pi / 2 * (R_IN + K * T_AL)   # bend allowance for 90 degrees

# ---- key datums -------------------------------------------------------------
Z_FLOOR_TOP = -41.5            # pack housings rest here
Z_DECK_BOT = 49.0              # pack top rails reach Z 47; 2 mm clearance
X_POST_IN, X_POST_OUT = 139.10, 145.45   # post sits on the leg ear mating face (X 145.45)
X_FLANGE_IN = X_POST_IN - T_AL           # floor hip flange
X_DFLANGE_IN = X_FLANGE_IN - T_AL - 0.2  # deck hip flange; 0.2 mm assembly gap that the clamp screws close
Y_WALL_OUT = -96.0                       # -Y wall outer face
Z_RETURN_BOT = 39.625                    # return over post top; cradle feet sit at Z 42.8
POST_HALF_W = 25.0
POST_TOP = 36.0
HIP_HOLES = [(y, z) for y in (-15.0, 15.0) for z in (-25.0, 25.0)]
CLAMP = [(0.0, 26.0), (0.0, 2.0), (0.0, -27.0)]   # post clamp screws (Y, Z), between the left and right ears
D_SLEEVE_HOLE = 8.10
D_CLEAR = 4.50
D_PEM_M4 = 5.38       # S-M4-0 mounting hole 0.212 in (SendCutSend hardware catalog)
D_PEM_M3 = 4.27       # S-M3-0 mounting hole 0.168 in
WALL_SCREW_X = (-75.0, -40.0, 40.0)  # -Y wall to deck flange; reachable through the open -Y door
WALL_SCREW_Z = 10.0                  # below the shoulder-enclosure skirt, above the lower-shell wall
IW_SCREW_X = (-42.0, 0.0, 42.0)      # inner wall flanges to floor and deck
XWALL = 56.0                         # front end of the -Y wall (shoulder enclosure skirt lies beyond)


# ---- 2D helpers -------------------------------------------------------------
def fillet_path(pts):
    """pts: list of (u, v, r). Returns segments [('l', p0, p1) | ('a', p0, pm, p1)] for a closed outline."""
    n = len(pts); P = [np.array(p[:2], float) for p in pts]; R = [p[2] for p in pts]
    tang = []
    for i in range(n):
        a, p, b = P[i - 1], P[i], P[(i + 1) % n]; r = R[i]
        if r <= 0:
            tang.append((p, None, p)); continue
        d1 = (a - p) / np.linalg.norm(a - p); d2 = (b - p) / np.linalg.norm(b - p)
        th = math.acos(np.clip(d1 @ d2, -1, 1)) / 2
        L = r / math.tan(th); bis = (d1 + d2) / np.linalg.norm(d1 + d2)
        c = p + bis * r / math.sin(th)
        tang.append((p + d1 * L, c - bis * r, p + d2 * L))
    segs = []
    for i in range(n):
        t1, m, t2 = tang[i]
        if m is not None:
            segs.append(('a', t1, m, t2))
        nxt = tang[(i + 1) % n][0]
        if np.linalg.norm(nxt - t2) > 1e-6:
            segs.append(('l', t2, nxt))
    return segs


def rrect(u0, u1, v0, v1, r=(0, 0, 0, 0)):
    """Rounded rectangle as fillet_path input; radii for corners (u0v0, u1v0, u1v1, u0v1)."""
    return [(u0, v0, r[0]), (u1, v0, r[1]), (u1, v1, r[2]), (u0, v1, r[3])]


def face_from(path, xf):
    """Build a planar face in world XY from a fillet path, mapping local (u,v) through xf -> (x,y)."""
    segs = fillet_path(path)
    wp = cq.Workplane('XY')
    start = xf(segs[0][1]); wp = wp.moveTo(*start)
    for s in segs:
        if s[0] == 'l':
            wp = wp.lineTo(*xf(s[2]))
        else:
            wp = wp.threePointArc(tuple(xf(s[2])), tuple(xf(s[3])))
    return wp.close()


def rigid(shape, R, t):
    """Apply a proper rigid motion (rotation matrix R, translation t), keeping exact arcs and circles."""
    tr = gp_Trsf()
    tr.SetValues(*[float(v) for v in (R[0][0], R[0][1], R[0][2], t[0], R[1][0], R[1][1], R[1][2], t[1],
                                      R[2][0], R[2][1], R[2][2], t[2])])
    return cq.Shape.cast(BRepBuilderAPI_Transform(shape.wrapped, tr, True).Shape())


class Panel:
    """A flat region of a sheet part.

    outline: fillet path in local (u, v); holes: list of (u, v, d) circles or
    ('path', fillet path) cut-outs. place3d: (O, U, V, W) with thickness from
    w=0 to w=t along W. flat: (o2, u2, v2) 2D placement in the flat pattern.
    """
    def __init__(self, name, outline, holes, place3d, flat, t=T_AL):
        self.name, self.outline, self.holes, self.place3d, self.flat, self.t = name, outline, holes, place3d, flat, t

    def _solid_local(self):
        s = face_from(self.outline, lambda p: p).extrude(self.t)
        for h in self.holes:
            if h[0] == 'path':
                s = s.cut(face_from(h[1], lambda p: p).extrude(self.t))
            else:
                s = s.cut(cq.Workplane('XY').center(h[0], h[1]).circle(h[2] / 2).extrude(self.t))
        return s.val()

    def solid3d(self):
        O, U, V, W = (np.array(a, float) for a in self.place3d)
        return rigid(self._solid_local(), np.array([U, V, W]).T, O)

    def solid_flat(self):
        # (u2, v2) is the true unfolding of the panel; if it reverses handedness the
        # sheet thickness points down in the flat, so the map stays a proper rotation.
        o2, u2, v2 = (np.array(a, float) for a in self.flat)
        w, oz = (1, 0) if u2[0] * v2[1] - u2[1] * v2[0] > 0 else (-1, self.t)
        R = np.array([[u2[0], v2[0], 0], [u2[1], v2[1], 0], [0, 0, w]], float)
        return rigid(self._solid_local(), R, (o2[0], o2[1], oz))


class Bend:
    """90-degree bend: annular sector about an axis. e1, e2 span the bend plane; angles in degrees."""
    def __init__(self, axis, s0, s1, c, e1, e2, a0, a1, flat_rect, t=T_AL):
        self.axis, self.s0, self.s1, self.c, self.e1, self.e2, self.a0, self.a1, self.flat_rect, self.t = \
            np.array(axis, float), s0, s1, np.array(c, float), np.array(e1, float), np.array(e2, float), a0, a1, flat_rect, t

    def solid3d(self):
        A = self.axis; O = self.c + A * self.s0
        xd = self.e1; yd = np.cross(A, xd)
        def loc(r, a):
            p = self.c + r * (math.cos(math.radians(a)) * self.e1 + math.sin(math.radians(a)) * self.e2)
            return (float((p - self.c) @ xd), float((p - self.c) @ yd))
        r0, r1 = R_IN, R_IN + self.t; am = (self.a0 + self.a1) / 2
        wp = cq.Workplane(cq.Plane(origin=tuple(O), xDir=tuple(xd), normal=tuple(A)))
        wp = (wp.moveTo(*loc(r0, self.a0)).lineTo(*loc(r1, self.a0)).threePointArc(loc(r1, am), loc(r1, self.a1))
              .lineTo(*loc(r0, self.a1)).threePointArc(loc(r0, am), loc(r0, self.a0)).close())
        return wp.extrude(self.s1 - self.s0).val()

    def solid_flat(self):
        x0, x1, y0, y1 = self.flat_rect
        return cq.Workplane('XY').center((x0 + x1) / 2, (y0 + y1) / 2).rect(x1 - x0, y1 - y0).extrude(self.t).val()


class SheetPart:
    def __init__(self, name, panels, bends, material, t=T_AL):
        self.name, self.panels, self.bends, self.material, self.t = name, panels, bends, material, t

    def solid(self):
        s = None
        for p in self.panels + self.bends:
            v = p.solid3d(); s = v if s is None else s.fuse(v)
        return s.clean()

    def flat(self):
        s = None
        for p in self.panels + self.bends:
            v = p.solid_flat(); s = v if s is None else s.fuse(v)
        return s.clean()


# ---- the floor --------------------------------------------------------------
def floor():
    t = T_AL; zt = Z_FLOOR_TOP; zb = zt - t
    cx_hip = X_FLANGE_IN - R_IN            # base/flange bend centre X (132.75)
    cz_low = zt + R_IN                      # (-38.325)
    cy_wall = Y_WALL_OUT + t + R_IN         # base/wall bend centre Y (-89.65)
    # Base outline (local u=X, v=Y, top-face plane at z=zb, thickness up)
    base = [(-95, cy_wall, 0), (XWALL, cy_wall, 0), (XWALL, cy_wall + 4, 0), (XWALL + 3.2, cy_wall + 4, 0),
            (XWALL + 3.2, cy_wall, 0), (95, cy_wall, 4), (95, -25, 8), (cx_hip, -25, 0), (cx_hip, 25, 0), (95, 25, 8),
            (95, 100, 14), (-95, 100, 14), (-95, 25, 8), (-cx_hip, 25, 0), (-cx_hip, -25, 0), (-95, -25, 8)]
    holes = []
    holes += [(x, IW_BOT_Y, D_CLEAR) for x in IW_SCREW_X]                 # inner-wall bottom flange screws (from below)
    holes += [(x, -35.0, D_PEM_M4) for x in (-78, -8, 8, 78)]             # contact carrier PEM nuts
    # no lightening holes under the packs: their 9 mm feet slide on the floor and would catch on hole edges
    panels = [Panel('base', base, holes, ((0, 0, zb), (1, 0, 0), (0, 1, 0), (0, 0, 1)), ((0, 0), (1, 0), (0, 1)))]
    bends = []
    # flat-pattern bookkeeping
    f_flange0 = cx_hip + BA                 # flat X where the hip flange starts
    fl_len = (Z_RETURN_BOT - R_IN) - cz_low  # flange flat length 74.775
    f_ret0 = f_flange0 + fl_len + BA
    ret_len_end = 160.5
    for sgn in (1, -1):
        # base -> hip flange (axis Y), centre (sgn*cx_hip, cz_low)
        bends.append(Bend((0, 1, 0), -POST_HALF_W, POST_HALF_W, (sgn * cx_hip, 0, cz_low), (sgn, 0, 0), (0, 0, 1), -90, 0,
                          (cx_hip, f_flange0, -POST_HALF_W, POST_HALF_W) if sgn > 0 else (-f_flange0, -cx_hip, -POST_HALF_W, POST_HALF_W)))
        # hip flange panel: local u=Y, v=Z-cz_low (0..fl_len); thickness along -sgn*X from post-side face
        fh = [(y, z - cz_low, D_PEM_M4) for y, z in HIP_HOLES]
        fh += [(y, z - cz_low, D_CLEAR) for y, z in CLAMP[:2]] + [(CLAMP[2][0], CLAMP[2][1] - cz_low, D_PEM_M4)]
        out = rrect(-POST_HALF_W, POST_HALF_W, 0, fl_len)
        if sgn > 0:
            place = ((X_POST_IN, 0, cz_low), (0, -1, 0), (0, 0, 1), (-1, 0, 0))
            fl = ((f_flange0, 0), (0, -1), (1, 0))
        else:
            place = ((-X_POST_IN, 0, cz_low), (0, 1, 0), (0, 0, 1), (1, 0, 0))
            fl = ((-f_flange0, 0), (0, 1), (-1, 0))
        panels.append(Panel('hip_flange_%+d' % sgn, out, fh, place, fl))
        # flange -> return bend (axis Y), centre (sgn*(X_POST_IN+R), Z_RETURN_BOT-R)
        crx, crz = X_POST_IN + R_IN, Z_RETURN_BOT - R_IN
        bends.append(Bend((0, 1, 0), -POST_HALF_W, POST_HALF_W, (sgn * crx, 0, crz), (sgn, 0, 0), (0, 0, 1), 90, 180,
                          (f_flange0 + fl_len, f_ret0, -POST_HALF_W, POST_HALF_W) if sgn > 0 else (-f_ret0, -(f_flange0 + fl_len), -POST_HALF_W, POST_HALF_W)))
        # return panel: local u = |X| - crx (0..), v = Y; bottom face at Z_RETURN_BOT, thickness up
        L = ret_len_end - crx
        ro = [(0, -POST_HALF_W, 0), (X_POST_OUT + 1.0 - crx, -POST_HALF_W, 3), (X_POST_OUT + 3.0 - crx, -31, 3), (L, -31, 5),
              (L, 31, 5), (X_POST_OUT + 3.0 - crx, 31, 3), (X_POST_OUT + 1.0 - crx, POST_HALF_W, 3), (0, POST_HALF_W, 0)]
        rh = [(152.5 - crx, y, D_PEM_M4) for y in (-24.0, 24.0)]
        if sgn > 0:
            place = ((crx, 0, Z_RETURN_BOT), (1, 0, 0), (0, 1, 0), (0, 0, 1)); fl = ((f_ret0, 0), (1, 0), (0, 1))
        else:
            place = ((-crx, 0, Z_RETURN_BOT), (-1, 0, 0), (0, -1, 0), (0, 0, 1)); fl = ((-f_ret0, 0), (-1, 0), (0, -1))
        panels.append(Panel('return_%+d' % sgn, ro, rh, place, fl))
    # base -> -Y wall (axis X), centre (cy_wall, cz_low)
    bends.append(Bend((1, 0, 0), -95, XWALL, (0, cy_wall, cz_low), (0, -1, 0), (0, 0, 1), -90, 0,
                      (-95, XWALL, cy_wall - BA, cy_wall)))
    wall_top = 48.5
    wl = wall_top - cz_low
    wh = [(x, WALL_SCREW_Z - cz_low, D_CLEAR) for x in WALL_SCREW_X]
    # wall panel: local u=X, v=Z-cz_low; plane on outer face Y_WALL_OUT, thickness +Y
    # local u = -X (so that U x V = +Y, the thickness direction); holes are symmetric in X
    panels.append(Panel('wall', rrect(-XWALL, 95, 0, wl, (0, 0, 6, 6)), [(-u, v, d) for u, v, d in wh],
                        ((0, Y_WALL_OUT, cz_low), (-1, 0, 0), (0, 0, 1), (0, 1, 0)), ((0, cy_wall - BA), (-1, 0), (0, -1))))
    return SheetPart('floor', panels, bends, '5052-H32 aluminium 0.125 in')


# ---- the deck ---------------------------------------------------------------
def deck():
    t = T_AL; zb = Z_DECK_BOT
    cx = X_DFLANGE_IN - R_IN          # 129.575
    cz = zb - R_IN                    # 45.825
    cy = Y_WALL_OUT + t + t + R_IN    # -86.475 (deck flange sits inside the wall)
    TW = 10.0                         # hip tongue half-width (clears the hip PEM nut bodies at Y +/-15 by 1 mm)
    XR = -126.0                       # rear edge of the main plate
    XF = 60.0                         # front edge of the full-width plate (shoulder enclosure lowers beyond)
    NW = 20.0                         # neck half-width from XF to the front tongue
    base = [(-90, cy, 0), (XF - 4, cy, 0), (XF - 4, cy + 4, 0), (XF, cy + 4, 0), (XF, -NW, 8), (97, -NW, 6), (97, -TW, 3),
            (cx, -TW, 0), (cx, TW, 0), (97, TW, 3), (97, NW, 6), (XF, NW, 8), (XF, 98, 12),
            (13, 98, 2), (13, 92, 2), (5, 92, 2), (5, 76, 3), (-5, 76, 3), (-5, 92, 2), (-13, 92, 2), (-13, 98, 2),
            (-96, 98, 12), (-96, 88, 0), (XR, 88, 10), (XR, TW, 3),
            (-cx, TW, 0), (-cx, -TW, 0), (XR, -TW, 3), (XR, cy, 6), (-93.2, cy, 0), (-93.2, cy + 4, 0), (-90, cy + 4, 0)]
    holes = [(x, IW_TOP_Y, D_PEM_M4) for x in IW_TOP_X]                     # inner-wall top flange nuts (screws from below)
    holes += [('path', rrect(xc - 12, xc + 12, -78, -66, (5,) * 4)) for xc in (-40, 40)]   # carrier leads out of the cell
    for ys in ((30, 56), (-56, -30), (72, 92), (-80, -66)):               # rear motor lead pass-throughs
        holes.append(('path', rrect(-122, -100, ys[0], ys[1], (6,) * 4)))
    panels = [Panel('base', base, holes, ((0, 0, zb), (1, 0, 0), (0, 1, 0), (0, 0, 1)), ((0, 0), (1, 0), (0, 1)))]
    bends = []
    f0 = cx + BA
    fz_end = -6.0
    fl_len = cz - fz_end
    for sgn in (1, -1):
        bends.append(Bend((0, 1, 0), -TW, TW, (sgn * cx, 0, cz), (sgn, 0, 0), (0, 0, 1), 0, 90,
                          (cx, f0, -TW, TW) if sgn > 0 else (-f0, -cx, -TW, TW)))
        fh = [(y, cz - z, D_PEM_M4) for y, z in CLAMP[:2]]
        out = rrect(-TW, TW, 0, fl_len, (0, 0, 3, 3))
        if sgn > 0:
            place = ((X_DFLANGE_IN + T_AL, 0, cz), (0, 1, 0), (0, 0, -1), (-1, 0, 0)); fl = ((f0, 0), (0, 1), (1, 0))
            # local v runs downward from cz; W = U x V = (0,1,0)x(0,0,-1) = (-1,0,0): thickness from outer face inward
        else:
            place = ((-(X_DFLANGE_IN + T_AL), 0, cz), (0, -1, 0), (0, 0, -1), (1, 0, 0)); fl = ((-f0, 0), (0, -1), (-1, 0))
            fh = [(-u, v, d) for u, v, d in fh]
        panels.append(Panel('hip_flange_%+d' % sgn, out, fh, place, fl))
    # -Y down-flange inside the wall
    bends.append(Bend((1, 0, 0), -90, XF - 4, (0, cy, cz), (0, -1, 0), (0, 0, 1), 0, 90, (-90, XF - 4, cy - BA, cy)))
    wz_end = 0.0
    wl = cz - wz_end
    wh = [(x, cz - WALL_SCREW_Z, D_PEM_M4) for x in WALL_SCREW_X]
    # outer face at Y = cy - R - t = -92.825; local u = X, v = down; W = U x V = (1,0,0)x(0,0,-1) = (0,1,0)
    # flange spans X -90..XF-4; local u = X
    panels.append(Panel('wall_flange', [(-90, 0, 0), (XF - 4, 0, 0), (XF - 4, wl, 3), (-90, wl, 3)], wh,
                        ((0, cy - R_IN - t, cz), (1, 0, 0), (0, 0, -1), (0, 1, 0)), ((0, cy - BA), (1, 0), (0, -1))))
    return SheetPart('deck', panels, bends, '5052-H32 aluminium 0.125 in')


# ---- inner wall (U-channel, both flanges toward -Y) -------------------------
Y_IW = -50.0           # web face toward the packs (contact carrier back is Y -41)
IW_TOP_Y = -36.0       # top-flange screws, driven upward from the empty bay (packs out)
IW_TOP_X = (-24.0, 0.0, 24.0)
IW_BOT_Y = -64.0       # bottom-flange screws, driven upward from the belly
def inner_wall():
    """Z-channel: bottom flange toward -Y (inside the cell), top flange toward +Y (over the pack ends)."""
    t = T_AL; XW = 56.0
    cyb = Y_IW - t - R_IN                 # -56.35  bottom bend centre
    cyt = Y_IW + R_IN                     # -46.825 top bend centre
    zb0 = Z_FLOOR_TOP + t + R_IN          # -35.15  web lower tangent
    zt0 = Z_DECK_BOT - t - R_IN           # 42.65   web upper tangent
    web_h = zt0 - zb0
    web_holes = [('path', rrect(xc - 15, xc + 15, 0.0 - zb0, 20.0 - zb0, (6,) * 4)) for xc in (-50 + 15, 50 - 15)]
    panels = [Panel('web', rrect(-XW, XW, 0, web_h), web_holes,
                    ((0, Y_IW - t, zb0), (-1, 0, 0), (0, 0, 1), (0, 1, 0)), ((0, 0), (-1, 0), (0, 1)))]
    fb = (cyb - IW_BOT_Y) + 8.0           # bottom flange flat length (nut 8 mm from its edge)
    bh = [(x, cyb - IW_BOT_Y, D_PEM_M4) for x in IW_SCREW_X]
    panels.append(Panel('bottom', rrect(-XW, XW, 0, fb, (0, 0, 4, 4)), bh,
                        ((0, cyb, Z_FLOOR_TOP + t), (1, 0, 0), (0, -1, 0), (0, 0, -1)), ((0, -BA), (1, 0), (0, -1))))
    ft = -22.0 - cyt                      # top flange reaches Y -22 (pack terminal bump starts at Y -16)
    th = [(x, IW_TOP_Y - cyt, D_CLEAR) for x in IW_TOP_X]
    panels.append(Panel('top', rrect(-XW, XW, 0, ft, (0, 0, 4, 4)), th,
                        ((0, cyt, Z_DECK_BOT - t), (1, 0, 0), (0, 1, 0), (0, 0, 1)), ((0, web_h + BA), (1, 0), (0, 1))))
    bends = [Bend((1, 0, 0), -XW, XW, (0, cyb, zb0), (0, 1, 0), (0, 0, 1), -90, 0, (-XW, XW, -BA, 0)),
             Bend((1, 0, 0), -XW, XW, (0, cyt, zt0), (0, 1, 0), (0, 0, 1), 90, 180, (-XW, XW, web_h, web_h + BA))]
    return SheetPart('inner_wall', panels, bends, '5052-H32 aluminium 0.125 in')


# ---- hip post (flat 6061-T6, quantity 2) -------------------------------------
def hip_post(sgn=1):
    """Flat plate; a tab below the body carries the printed roll stop (STOP_TAB_* below)."""
    zb = Z_FLOOR_TOP - T_AL
    hw_, zt = STOP_TAB_HALF, STOP_Z0
    out = [(-POST_HALF_W, zb, 4), (-hw_, zb, 2), (-hw_, zt, 3), (hw_, zt, 3), (hw_, zb, 2),
           (POST_HALF_W, zb, 4), (POST_HALF_W, POST_TOP, 3), (-POST_HALF_W, POST_TOP, 3)]
    holes = [(y, z, D_SLEEVE_HOLE) for y, z in HIP_HOLES] + [(y, z, D_CLEAR) for y, z in CLAMP]
    holes += [(0.0, STOP_SCREW_Z, D_PEM_M4)]          # stop retaining nut, body on the inner face
    if sgn > 0:
        place = ((X_POST_IN, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))
    else:
        place = ((-X_POST_IN, 0, 0), (0, -1, 0), (0, 0, 1), (-1, 0, 0)); holes = [(-u, v, d) for u, v, d in holes]
    p = Panel('post', out, holes, place, ((0, 0), (1, 0), (0, 1)), t=T_POST)
    return SheetPart('hip_post', [p], [], '6061-T6 aluminium 0.250 in', t=T_POST)


# ---- printed roll bump stop (PETG, one per end, shared by the left and right legs) ----
# The hip cups are nearly round about the roll axis close to the body, so a stop must reach
# their lower inner edges (Y +/-19.6) out at |X| 185-230, between the two cups and below the ears.
# The stop slides up over a tab of the hip post and bears on it on all four sides, so the
# over-travel load reaches the aluminium by bearing; one screw only retains the stop.
STOP_Z0 = -56.0                        # stop and post-tab bottom (11.3 mm below the belly)
STOP_TOP, STOP_FRONT = -33.5, 230.0    # fin below the ears (ear bottom Z -32); a taller fin
                                       # would meet the cups at +52 deg outward roll
STOP_FIN_HALF = 14.5
STOP_TAB_HALF = 14.5                   # post tab half-width
STOP_SCREW_Z = -49.0                   # retaining screw; 7 mm from the tab bottom (PEM edge distance 6.9)
X_STOP_REAR, X_STOP_FRONT_WALL = 133.2, 151.0
def bump_stop(sgn=1):
    """Inward roll over-travel lands the lower inner edge of either hip cup on a fin side at -7.5 deg
    (working limit -3 deg); outward roll to +60 deg stays 5 mm clear."""
    def box(xa, xb, ya, yb, za, zb):
        return cq.Workplane('XY').box(xb - xa, yb - ya, zb - za, centered=False).translate((xa, ya, za))
    c = 0.1                              # slip clearance around the tab
    yo = STOP_TAB_HALF + 3.5             # outer half-width of the socket
    s = box(X_STOP_REAR, X_POST_IN - c, -yo, yo, STOP_Z0, -45.5)                       # rear wall
    s = s.union(box(X_POST_IN - c - 0.5, X_POST_OUT + c + 0.5, STOP_TAB_HALF + c, yo, STOP_Z0, -47.0))   # cheeks
    s = s.union(box(X_POST_IN - c - 0.5, X_POST_OUT + c + 0.5, -yo, -STOP_TAB_HALF - c, STOP_Z0, -47.0))
    s = s.union(box(X_POST_OUT + c, X_STOP_FRONT_WALL, -yo, yo, STOP_Z0, -36.0))     # front wall
    s = s.union(box(X_STOP_FRONT_WALL - 1, STOP_FRONT, -STOP_FIN_HALF, STOP_FIN_HALF, STOP_Z0, STOP_TOP))   # fin
    try:
        s = s.edges('|Z').fillet(1.5)
    except Exception:
        pass
    # bottom-open notch for the nut body and screw tip behind the tab (straight access from below)
    s = s.cut(box(X_STOP_REAR + 1.3, X_POST_IN, -4.75, 4.75, STOP_Z0 - 1, -44.0))
    # key bore through the fin to the head seat, clearance hole through the front wall
    s = s.cut(cq.Workplane('YZ').workplane(offset=X_STOP_FRONT_WALL).center(0, STOP_SCREW_Z).circle(3.9).extrude(100))
    s = s.cut(cq.Workplane('YZ').workplane(offset=X_POST_OUT).center(0, STOP_SCREW_Z).circle(D_CLEAR / 2).extrude(10))
    v = s.val()
    if sgn < 0:
        v = v.mirror('YZ')
    return v


# ---- purchased hardware (for checks and renders) ----------------------------
def cyl(p0, axis, d, L):
    A = np.array(axis, float)
    xd = np.cross(A, [0, 0, 1]) if abs(A[2]) < 0.9 else np.cross(A, [1, 0, 0])
    return cq.Workplane(cq.Plane(origin=tuple(p0), xDir=tuple(xd), normal=tuple(A))).circle(d / 2).extrude(L).val()


def shcs(head_pt, axis, L, d=4.0, dk=7.0, k=4.0):
    """ISO 4762 screw: head_pt is the under-head point; axis points from head into the joint."""
    A = np.array(axis, float); H = np.array(head_pt, float)
    return cyl(H - A * k, A, dk, k).fuse(cyl(H, A, d, L))


def pem(face_pt, axis, body_d=7.9, body_h=2.0):
    """S-M4-0 body proud on the side `axis` points to, from the sheet face."""
    return cyl(face_pt, axis, body_d, body_h)


def hardware():
    hw = {'hip_screw': [], 'hip_sleeve': [], 'hip_washer': [], 'clamp_screw': [], 'stop_screw': [], 'cell_screw': [], 'pem_m4': []}
    x_ear_out = X_POST_OUT + 16.0
    for sgn in (1, -1):
        A = (-sgn, 0, 0)
        for y, z in HIP_HOLES:
            xw = x_ear_out + 0.10
            hw['hip_washer'].append(cyl((sgn * xw, y, z), (sgn, 0, 0), 15.0, 1.2).cut(cyl((sgn * xw, y, z), (sgn, 0, 0), 8.4, 1.2)))
            hw['hip_sleeve'].append(cyl((sgn * xw, y, z), A, 8.0, 16.0 + T_POST + 0.10).cut(cyl((sgn * xw, y, z), A, 5.0, 16.0 + T_POST + 0.10)))
            hw['hip_screw'].append(shcs((sgn * (xw + 1.2), y, z), A, 30.0))
            hw['pem_m4'].append(pem((sgn * X_FLANGE_IN, y, z), A))
        for i, (y, z) in enumerate(CLAMP):
            hw['clamp_screw'].append(shcs((sgn * X_POST_OUT, y, z), A, 16.0))
            face = X_DFLANGE_IN if i < 2 else X_FLANGE_IN
            hw['pem_m4'].append(pem((sgn * face, y, z), A))
        hw['stop_screw'].append(shcs((sgn * X_STOP_FRONT_WALL, 0.0, STOP_SCREW_Z), A, 16.0))   # stop retainer
        hw['pem_m4'].append(pem((sgn * X_POST_IN, 0.0, STOP_SCREW_Z), A))
        for y in (-24.0, 24.0):   # cradle root screw nuts under the floor return
            hw['pem_m4'].append(pem((sgn * 152.5, y, Z_RETURN_BOT), (0, 0, -1)))
    yo = Y_WALL_OUT
    for x in WALL_SCREW_X:    # wall / deck flange, screws along +Y from the -Y door side
        hw['cell_screw'].append(shcs((x, yo, WALL_SCREW_Z), (0, 1, 0), 10.0))
        hw['pem_m4'].append(pem((x, yo + 2 * T_AL, WALL_SCREW_Z), (0, 1, 0)))
    for x in IW_SCREW_X:      # inner wall bottom flange: from the belly into nuts inside the cell
        hw['cell_screw'].append(shcs((x, IW_BOT_Y, Z_FLOOR_TOP - T_AL), (0, 0, 1), 10.0))
        hw['pem_m4'].append(pem((x, IW_BOT_Y, Z_FLOOR_TOP + T_AL), (0, 0, 1)))
    for x in IW_TOP_X:        # inner wall top flange: from the empty bay into nuts on the deck top
        hw['cell_screw'].append(shcs((x, IW_TOP_Y, Z_DECK_BOT - T_AL), (0, 0, 1), 10.0))
        hw['pem_m4'].append(pem((x, IW_TOP_Y, Z_DECK_BOT + T_AL), (0, 0, 1)))
    for x in (-78, -8, 8, 78):  # contact carrier nuts under the floor
        hw['pem_m4'].append(pem((x, -35.0, Z_FLOOR_TOP - T_AL), (0, 0, -1)))
    return hw


def parts():
    return {'floor': floor(), 'deck': deck(), 'inner_wall': inner_wall(), 'hip_post_front': hip_post(1), 'hip_post_rear': hip_post(-1)}


def main():
    (OUT / 'step').mkdir(exist_ok=True); (OUT / 'dxf').mkdir(exist_ok=True); (OUT / 'mesh').mkdir(exist_ok=True)
    ps = parts(); meta = {}
    asm = cq.Assembly(name='frame_a_v2')
    for sgn, nm in ((1, 'bump_stop_front'), (-1, 'bump_stop_rear')):
        st = bump_stop(sgn)
        cq.exporters.export(cq.Workplane().add(st), str(OUT / 'step' / f'{nm}.step'))
        cq.exporters.export(cq.Workplane().add(st), str(OUT / 'mesh' / f'{nm}.stl'), tolerance=0.05, angularTolerance=0.2)
        asm.add(st, name=nm, color=cq.Color(0.20, 0.20, 0.22))
    meta['bump_stop'] = dict(material='PETG, printed flat on the fin underside', volume_mm3=round(bump_stop(1).Volume(), 0), quantity=2)
    for name, p in ps.items():
        s = p.solid()
        cq.exporters.export(cq.Workplane().add(s), str(OUT / 'step' / f'{name}.step'))
        cq.exporters.export(cq.Workplane().add(s), str(OUT / 'mesh' / f'{name}.stl'), tolerance=0.05, angularTolerance=0.2)
        asm.add(s, name=name, color=cq.Color(0.36, 0.53, 0.70))
        if name != 'hip_post_rear':
            f = p.flat()
            sec = cq.Workplane('XY').add(f).section(p.t / 2)
            dxfname = 'hip_post' if name.startswith('hip_post') else name
            cq.exporters.export(sec, str(OUT / 'dxf' / f'{dxfname}_flat.dxf'))
            bb = f.BoundingBox()
            meta[dxfname] = dict(material=p.material, flat_mm=[round(bb.xlen, 1), round(bb.ylen, 1)], bends=len(p.bends),
                                 volume_mm3=round(s.Volume(), 0), mass_g=round(s.Volume() * (2.68e-3 if '5052' in p.material else 2.70e-3), 0))
    hw = hardware()
    for k, lst in hw.items():
        s = lst[0]
        for v in lst[1:]:
            s = s.fuse(v)
        cq.exporters.export(cq.Workplane().add(s), str(OUT / 'mesh' / f'hw_{k}.stl'), tolerance=0.05, angularTolerance=0.2)
        asm.add(s, name='hw_' + k, color=cq.Color(0.55, 0.55, 0.58))
        meta['count_' + k] = len(lst)
    asm.save(str(OUT / 'step' / 'frame_a_v2_assembly.step'))
    meta['bend_allowance_mm'] = round(BA, 3); meta['K'] = K
    (OUT / 'frame_a_parts.json').write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta, indent=1))


if __name__ == '__main__':
    main()
