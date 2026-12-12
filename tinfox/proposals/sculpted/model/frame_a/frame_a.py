"""Tinfox body frame A, version 3: flat-cut and bent sheet parts for SendCutSend.

Coordinates are the Tinfox assembly frame in mm: X forward, Y left, Z up.
Every sheet part is defined by flat panels joined by 90-degree bends. The same
panel outlines produce the 3D solid (STEP) and the flat pattern (DXF), so the
two cannot drift apart.

Frame A v3 takes the place of frame B's bodies only (two end frames, deck,
floor and their screws). The deck and floor keep frame B's datums and outlines,
so the shells, rails, packs and doors see the same interfaces as frame B.

Parts (one floor, one deck, two identical hip posts, two printed stops):
  floor     5052-H32 0.125 in, 4 bends. At each hip the floor tongue turns up
            into the outer hip flange (the ear seats on it and the sleeves pass
            through it), then out into a return that seats the sensor cradle.
            A flat bridge beside those bends closes the slot for the post tab.
  deck      6061-T6 0.125 in, flat (so it can be tapped). A tongue at each hip
            has a slot for the post's top tab; one M4 x 8 in the tab above the
            deck holds it down. Frame B's rail-tie holes are kept.
  hip_post  6061-T6 0.375 in, flat, quantity 2, five tapped M4 holes. The
            inner layer of each hip stack and the end bulkhead: its top tab
            sits in the deck slot and its bottom tab in the floor slot, and the
            bottom tab carries the stop.
  bump_stop printed PETG, quantity 2: roll over-travel stop under each hip pair.

Hip stack, from the leg inward: ear | floor flange | post.

Run:  .venv/bin/python -I frame_a.py   (writes step/, dxf/, mesh/ and frame_a_parts.json)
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
T_POST = 9.525        # 0.375 in 6061-T6
R_IN = T_AL           # inside bend radius 1t (SendCutSend 5052 0.125 in: 0.125 in effective radius)
K = 0.42              # K-factor assumed; confirm in the SendCutSend bending calculator before ordering
BA = math.pi / 2 * (R_IN + K * T_AL)   # bend allowance for 90 degrees

# ---- key datums (frame B's deck and floor planes) ------------------------------
Z_FLOOR_TOP = -46.0                      # floor 5052 0.125 in: Z -49.175 to -46 (frame B floor plane)
Z_FLOOR_BOT = Z_FLOOR_TOP - T_AL
Z_DECK_BOT = 49.25                       # deck: Z 49.25 to 52.425 (frame B deck plane, enclosure seat)
X_FACE = 145.45                          # ear mating face (frame B end-frame face)
X_FFL_IN = X_FACE - T_AL                 # floor flange inner face 142.275 = post outer face
X_POST_IN = X_FFL_IN - T_POST            # post inner face 132.75
CX_FLOOR = X_FFL_IN - R_IN               # floor base/flange bend centre X 139.1
CZ_FLOOR = Z_FLOOR_TOP + R_IN            # -42.825
Z_RET_BOT = 39.625                       # return under the cradle feet (cradle bottom Z 42.8)
CX_RET, CZ_RET = X_FACE + R_IN, Z_RET_BOT - R_IN   # top bend centre (148.625, 36.45)
X_RET_END = 160.5
HIP_HOLES = [(y, z) for y in (-15.0, 15.0) for z in (-25.0, 25.0)]
FL_HALF = 25.0                           # hip flange and post half-width
BEND_Y0 = 18.0                           # floor bottom bends at |Y| 18-25, beside the bridge strip
STRIP = 17.0                             # floor bridge strip half-width (1 mm relief to the bends)
X_BRIDGE = 152.0                         # the bridge closes the post-tab slot beyond the post
Z_FL_BOT_MID = -35.5                     # floor flange bottom edge over the bridge (|Y| < 18)
TAB_B = 12.0                             # post bottom tab half-width
SLOT_C = 0.1                             # slot clearance per side
TAB_T = 6.0                              # post top tab half-width (through the deck tongue)
Z_TAB_TOP = 62.0                         # top tab rises 9.6 mm above the deck (hood above from Z 71)
Z_DECK_PIN = 56.1                        # deck retaining screw: its head bears on the deck top (0.1 mm gap)
Z_POST_SEAT = Z_FLOOR_TOP                # post shoulders rest on the bridge strips
Z_POST_SIDE_BOT = -42.6                  # post bottom beside the bends (clears the bend fillet)
Z_POST_SIDE_TOP = 42.0                   # post top at |Y| > 15.5 (cradle feet from Z 42.8; 0.8 mm gap)
Y_POST_NECK = 15.5
TOP_BEND = 17.0                          # half-width of the floor top bend (wings beyond carry the cradle nuts)
WING_Y0, WING_Y1, WING_X0 = 18.0, 31.0, 145.5   # PEM edge distance 7.0 mm (S-M4-0 minimum 6.9)
ROOT_X, ROOT_Y = 152.5, 24.0             # sensor-cradle root screws (existing cradle holes)
D_SLEEVE_HOLE = 8.10
D_CLEAR = 4.50
D_PEM_M4 = 5.38       # S-M4-0 mounting hole 0.212 in (SendCutSend hardware catalog)
D_TAP_M4 = 3.40       # SendCutSend M4 x 0.7 tap hole 0.134 in, tapped by SendCutSend
DECK_NECK = 10.0      # deck tongue half-width (it runs in the cradle's centre gap)
X_DECK_TONGUE = 146.5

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
    """Frame B's floor outline. At each hip, two bends beside a flat bridge turn the tongue up into the outer hip
    flange, which then turns out into the cradle return. The bridge carries the slot for the post's bottom tab."""
    zb = Z_FLOOR_BOT; cx = CX_FLOOR; xb = X_BRIDGE
    def end(s):
        pts = [(96, -FL_HALF, 5), (cx, -FL_HALF, 0), (cx, -BEND_Y0, 0), (cx, -STRIP, 0), (xb, -STRIP, 3),
               (xb, STRIP, 3), (cx, STRIP, 0), (cx, BEND_Y0, 0), (cx, FL_HALF, 0), (96, FL_HALF, 5)]
        return [(s * x, s * y, r) for x, y, r in pts]
    base = [(-96, -100, 8), (96, -100, 8)] + end(1) + [(96, 100, 8), (-96, 100, 8)] + end(-1)
    slot = lambda s: ('path', rrect(*sorted((s * (X_POST_IN - SLOT_C), s * (X_FFL_IN + SLOT_C))), -TAB_B - SLOT_C, TAB_B + SLOT_C, (0.5,) * 4))
    panels = [Panel('base', base, [slot(1), slot(-1)], ((0, 0, zb), (1, 0, 0), (0, 1, 0), (0, 0, 1)), ((0, 0), (1, 0), (0, 1)))]
    bends = []
    f_fl0 = cx + BA                          # flat X where the flange starts
    fl_len = CZ_RET - CZ_FLOOR               # flange flat length (bend tangent to bend tangent) 79.275
    fl_side = 35.0 - CZ_FLOOR                # flange top beside the top bend (|Y| 17-25), Z 35
    v_mid = Z_FL_BOT_MID - CZ_FLOOR          # flange bottom over the bridge
    f_b2 = f_fl0 + fl_len
    f_ret0 = f_b2 + BA
    for sgn in (1, -1):
        for s0, s1 in ((BEND_Y0, FL_HALF), (-FL_HALF, -BEND_Y0)):
            bends.append(Bend((0, 1, 0), s0, s1, (sgn * cx, 0, CZ_FLOOR), (sgn, 0, 0), (0, 0, 1), -90, 0,
                              (cx, f_fl0, s0, s1) if sgn > 0 else (-f_fl0, -cx, s0, s1)))
        out = [(-FL_HALF, 0, 0), (-BEND_Y0, 0, 0), (-BEND_Y0, v_mid, 1.5), (BEND_Y0, v_mid, 1.5), (BEND_Y0, 0, 0),
               (FL_HALF, 0, 0), (FL_HALF, fl_side, 2), (TOP_BEND, fl_side, 0), (TOP_BEND, fl_len, 0),
               (-TOP_BEND, fl_len, 0), (-TOP_BEND, fl_side, 0), (-FL_HALF, fl_side, 2)]
        fh = [(y, z - CZ_FLOOR, D_SLEEVE_HOLE) for y, z in HIP_HOLES]
        if sgn > 0:
            place = ((X_FACE, 0, CZ_FLOOR), (0, -1, 0), (0, 0, 1), (-1, 0, 0)); fl = ((f_fl0, 0), (0, -1), (1, 0))
        else:
            place = ((-X_FACE, 0, CZ_FLOOR), (0, 1, 0), (0, 0, 1), (1, 0, 0)); fl = ((-f_fl0, 0), (0, 1), (-1, 0))
        panels.append(Panel('hip_flange_%+d' % sgn, out, fh, place, fl))
        bends.append(Bend((0, 1, 0), -TOP_BEND, TOP_BEND, (sgn * CX_RET, 0, CZ_RET), (sgn, 0, 0), (0, 0, 1), 90, 180,
                          (f_b2, f_ret0, -TOP_BEND, TOP_BEND) if sgn > 0 else (-f_ret0, -f_b2, -TOP_BEND, TOP_BEND)))
        L = X_RET_END - CX_RET; uw = WING_X0 - CX_RET
        ro = [(0, -WING_Y0, 0), (0, WING_Y0, 0), (uw, WING_Y0, 0), (uw, WING_Y1, 2), (L, WING_Y1, 5),
              (L, -WING_Y1, 5), (uw, -WING_Y1, 2), (uw, -WING_Y0, 0)]
        rh = [(ROOT_X - CX_RET, y, D_PEM_M4) for y in (-ROOT_Y, ROOT_Y)]
        if sgn > 0:
            place = ((CX_RET, 0, Z_RET_BOT), (1, 0, 0), (0, 1, 0), (0, 0, 1)); fl = ((f_ret0, 0), (1, 0), (0, 1))
        else:
            place = ((-CX_RET, 0, Z_RET_BOT), (-1, 0, 0), (0, -1, 0), (0, 0, 1)); fl = ((-f_ret0, 0), (-1, 0), (0, -1))
        panels.append(Panel('return_%+d' % sgn, ro, rh, place, fl))
    return SheetPart('floor', panels, bends, '5052-H32 aluminium 0.125 in')


# ---- the deck (flat) --------------------------------------------------------
RAIL_X = (-80.0, 30.0)    # rail-tie screws (Chassis v38): tapped at Y +91 (right rail from above), clearance at Y -91
def deck():
    """Frame B's deck outline with a tongue at each hip in the cradle's centre gap. The post's top tab sits in a
    slot in the tongue, so the bulkhead's top reaction enters the deck in its own plane."""
    zb = Z_DECK_BOT; n = DECK_NECK; xt = X_DECK_TONGUE
    def end(s):
        pts = [(145.45, -48, 3), (114, -48, 5), (114, -n, 3), (xt, -n, 3), (xt, n, 3), (114, n, 3), (114, 48, 5), (145.45, 48, 3)]
        return [(s * x, s * y, r) for x, y, r in pts]
    base = [(-145.45, -100, 6), (145.45, -100, 6)] + end(1) + [(145.45, 97, 6), (13, 97, 2), (13, 77, 3), (-13, 77, 3),
            (-13, 97, 2), (-145.45, 97, 6)] + end(-1) + [(-145.45, -100, 6)][:0]
    slot = lambda s: ('path', rrect(*sorted((s * (X_POST_IN - SLOT_C), s * (X_FFL_IN + SLOT_C))), -TAB_T - SLOT_C, TAB_T + SLOT_C, (0.5,) * 4))
    rail = [(x, 91.0, D_TAP_M4) for x in RAIL_X] + [(x, -91.0, D_CLEAR) for x in RAIL_X]   # FUSION-11 rail ties
    panels = [Panel('base', base, [slot(1), slot(-1)] + rail, ((0, 0, zb), (1, 0, 0), (0, 1, 0), (0, 0, 1)), ((0, 0), (1, 0), (0, 1)))]
    return SheetPart('deck', panels, [], '6061-T6 aluminium 0.125 in, flat, 2 holes tapped M4 x 0.7 by SendCutSend')


# ---- hip post (flat 6061-T6 0.375 in, quantity 2) -----------------------------
STOP_Z0 = -61.0                        # post tab and stop bottom (11.8 mm below the floor)
STOP_SCREW_Z = -54.0                   # stop retaining screw, tapped in the tab, 7 mm from its bottom
def hip_post(sgn=1):
    """Flat plate: the inner layer of the hip stack and the end bulkhead. Its shoulders rest on the floor bridge
    strips, its bottom tab sits in the floor slot and its top tab in the deck slot, so it is located positively in
    X, Y and Z. The hip screws thread into it. Above the deck, an M4 x 8 from the inner face holds the deck down
    under its head."""
    zs, zb2, zt2 = Z_POST_SEAT, Z_POST_SIDE_BOT, Z_POST_SIDE_TOP
    zd = Z_DECK_BOT - 0.1; zdt = Z_DECK_BOT + T_AL
    half = [(TAB_B, STOP_Z0, 3), (TAB_B, zs, 0), (STRIP, zs, 0), (STRIP, zb2, 0), (FL_HALF, zb2, 2), (FL_HALF, zt2, 3),
            (Y_POST_NECK, zt2, 2), (Y_POST_NECK, zd, 1), (TAB_T, zd, 0), (TAB_T, Z_TAB_TOP, 2)]
    out = half + [(-y, z, r) for y, z, r in reversed(half)]
    holes = [(y, z, D_TAP_M4) for y, z in HIP_HOLES] + [(0.0, STOP_SCREW_Z, D_TAP_M4), (0.0, Z_DECK_PIN, D_TAP_M4)]
    if sgn > 0:
        place = ((X_POST_IN, 0, 0), (0, 1, 0), (0, 0, 1), (1, 0, 0))
    else:
        place = ((-X_POST_IN, 0, 0), (0, -1, 0), (0, 0, 1), (-1, 0, 0)); holes = [(-u, v, d) for u, v, d in holes]
    p = Panel('post', out, holes, place, ((0, 0), (1, 0), (0, 1)), t=T_POST)
    return SheetPart('hip_post', [p], [], '6061-T6 aluminium 0.375 in, 6 holes tapped M4 x 0.7 by SendCutSend', t=T_POST)


# ---- printed roll bump stop (PETG, one per end, shared by the left and right legs) ----
# The hip cups are nearly round about the roll axis close to the body, so a stop must reach
# their lower inner edges (Y +/-19.6) out at |X| 185-230, between the two cups and below the ears.
# The stop's socket fits over the post tab below the floor and bears on it on all four sides.
STOP_FRONT = 230.0
STOP_TOP_EAR, STOP_TOP = -35.5, -33.5  # under the ears (bottom Z -32) the fin is lower, so the leg can leave
X_STOP_STEP = 172.0                    # along its descending path; beyond this it keeps the v2 contact height
X_STOP_REAR = X_POST_IN - SLOT_C - 3.5
X_STOP_HEAD = X_POST_IN - 2.55 + 40.0  # retaining-screw head seat (M4 x 40 tip 2.55 mm past the post)
def bump_stop(sgn=1):
    """Inward roll over-travel lands the lower inner edge of either hip cup on a fin side."""
    def box(xa, xb, ya, yb, za, zb):
        return cq.Workplane('XY').box(xb - xa, yb - ya, zb - za, centered=False).translate((xa, ya, za))
    c = SLOT_C
    zf = Z_FLOOR_BOT - c                                   # under the floor
    yo = TAB_B + 3.6
    s = box(X_STOP_REAR, X_POST_IN - c, -yo, yo, STOP_Z0, zf)                              # rear wall
    s = s.union(box(X_POST_IN - c - 0.5, X_FFL_IN + c + 0.5, TAB_B + c, yo, STOP_Z0, zf))   # cheeks
    s = s.union(box(X_POST_IN - c - 0.5, X_FFL_IN + c + 0.5, -yo, -TAB_B - c, STOP_Z0, zf))
    s = s.union(box(X_FFL_IN + c, X_BRIDGE + c, -yo, yo, STOP_Z0, zf))                     # front block under the bridge
    s = s.union(box(X_BRIDGE + c, X_STOP_STEP, -14.5, 14.5, STOP_Z0, STOP_TOP_EAR))        # fin under the ears
    s = s.union(box(X_STOP_STEP - 1, STOP_FRONT, -14.5, 14.5, STOP_Z0, STOP_TOP))          # fin at the cups
    try:
        s = s.edges('|Z').fillet(1.5)
    except Exception:
        pass
    s = s.cut(cq.Workplane('YZ').workplane(offset=X_FFL_IN).center(0, STOP_SCREW_Z).circle(D_CLEAR / 2).extrude(X_STOP_HEAD - X_FFL_IN))
    s = s.cut(cq.Workplane('YZ').workplane(offset=X_STOP_HEAD).center(0, STOP_SCREW_Z).circle(3.9).extrude(100))
    s = s.cut(cq.Workplane('YZ').workplane(offset=X_STOP_REAR - 1).center(0, STOP_SCREW_Z).circle(2.75).extrude(6))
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


SCREW_L = 40.0        # hip and stop screws ISO 4762 M4 x 40; deck retainers M4 x 8
SLEEVE_L = 16.0 + 0.10 + T_AL    # ear, 0.10 proud, floor flange: 19.275
def hardware():
    hw = {'hip_screw': [], 'hip_sleeve': [], 'hip_washer': [], 'stop_screw': [], 'deck_screw': [], 'pem_m4': []}
    x_ear_out = X_FACE + 16.0
    for sgn in (1, -1):
        A = (-sgn, 0, 0)
        for y, z in HIP_HOLES:
            xw = x_ear_out + 0.10
            hw['hip_washer'].append(cyl((sgn * xw, y, z), (sgn, 0, 0), 15.0, 1.2).cut(cyl((sgn * xw, y, z), (sgn, 0, 0), 8.4, 1.2)))
            hw['hip_sleeve'].append(cyl((sgn * xw, y, z), A, 8.0, SLEEVE_L).cut(cyl((sgn * xw, y, z), A, 5.0, SLEEVE_L)))
            hw['hip_screw'].append(shcs((sgn * (xw + 1.2), y, z), A, SCREW_L))
        hw['stop_screw'].append(shcs((sgn * X_STOP_HEAD, 0.0, STOP_SCREW_Z), A, SCREW_L))
        hw['deck_screw'].append(shcs((sgn * X_POST_IN, 0.0, Z_DECK_PIN), (sgn, 0, 0), 8.0))
        for y in (-ROOT_Y, ROOT_Y):   # cradle root screw nuts under the floor return wings
            hw['pem_m4'].append(pem((sgn * ROOT_X, y, Z_RET_BOT), (0, 0, -1)))
    return hw


def parts():
    return {'floor': floor(), 'deck': deck(), 'hip_post_front': hip_post(1), 'hip_post_rear': hip_post(-1)}


def main():
    for d in ('step', 'dxf', 'mesh'):
        (OUT / d).mkdir(exist_ok=True)
        for f in (OUT / d).glob('*'):
            f.unlink()
    ps = parts(); meta = {}
    asm = cq.Assembly(name='frame_a_v3')
    for sgn, nm in ((1, 'bump_stop_front'), (-1, 'bump_stop_rear')):
        st = bump_stop(sgn)
        cq.exporters.export(cq.Workplane().add(st), str(OUT / 'step' / f'{nm}.step'))
        cq.exporters.export(cq.Workplane().add(st), str(OUT / 'mesh' / f'{nm}.stl'), tolerance=0.05, angularTolerance=0.2)
        asm.add(st, name=nm, color=cq.Color(0.20, 0.20, 0.22))
    meta['bump_stop'] = dict(material='PETG, printed flat on the fin side', volume_mm3=round(bump_stop(1).Volume(), 0), quantity=2)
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
            meta[dxfname] = dict(material=p.material, flat_mm=[round(bb.xlen, 1), round(bb.ylen, 1)], bends=len({(tuple(b.c), tuple(b.axis)) for b in p.bends}),
                                 volume_mm3=round(s.Volume(), 0), mass_g=round(s.Volume() * (2.68e-3 if '5052' in p.material else 2.70e-3), 0),
                                 quantity=2 if dxfname == 'hip_post' else 1)
    hw = hardware()
    for k, lst in hw.items():
        s = lst[0]
        for v in lst[1:]:
            s = s.fuse(v)
        cq.exporters.export(cq.Workplane().add(s), str(OUT / 'mesh' / f'hw_{k}.stl'), tolerance=0.05, angularTolerance=0.2)
        asm.add(s, name='hw_' + k, color=cq.Color(0.55, 0.55, 0.58))
        meta['count_' + k] = len(lst)
    asm.save(str(OUT / 'step' / 'frame_a_v3_assembly.step'))
    meta['bend_allowance_mm'] = round(BA, 3); meta['K'] = K; meta['sleeve_length_mm'] = SLEEVE_L; meta['screw'] = 'ISO 4762 M4 x 40 (hip, stop), M4 x 8 (deck retainer)'
    (OUT / 'frame_a_parts.json').write_text(json.dumps(meta, indent=1))
    print(json.dumps(meta, indent=1))


if __name__ == '__main__':
    main()
