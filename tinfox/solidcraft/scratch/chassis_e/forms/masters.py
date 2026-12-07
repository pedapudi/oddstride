"""Chassis E form masters: side, plan and section curves of one body skin (form stage).

Every curve is a cubic Bezier (4 control points) or a line, so SolidCraft and this file evaluate
exactly the same curve. Rails are the masters; each section is drawn through the rails at its station.
Body frame, mm: x forward, y left, z up; roll axes at y +-68, z 0; front end-frame face x 173.8.

What bounds the form (inner limits, checked by check.py, not copied into the curves):
  boards, fans, frames, spine, tracks, deck, camera   (build/asm_lite_E_e, chassis E envelopes)
  RS06 roll cans and roll housings                    (fixed to the body; the haunch cut clears them)
  swept leg envelope, 698 kit poses                   (forms/sweep_cloud.npz)
  leg removal: the leg module slides out +y, falling 0.35 mm per mm (checks/fastcheck.py removal)
"""
import math, os

# Form variant: 'arch' (shoulders swell over the roll cans, haunch opening lined as a wheel arch) or 'exposed'
# (the body side runs straight past the cans; the skin meets each can at a reveal and the cans stay outside it).
FORM = os.environ.get('CHASSIS_E_FORM', 'arch')

# ------------------------------------------------------------------ fixed interfaces
FO = 173.8            # end-frame outer face (hip mating face), front; rear is -FO
FI = 160.8            # end-frame inner face
HOUSING_X0 = 167.8    # roll housing inner end (rim r 45.7); the can (r 43.6 + bolt heads) is inboard of it
FRAME_Z0 = -47.3      # end-frame bottom edge
FRAME_BAND_Z1 = 43.0  # the end frame shows between the belly and the hood up to here (hood eave 44)
ROLL_Y = 68.0         # roll axes y
DRUM_R = 45.7         # roll housing rim radius (largest part of the leg module beside the body)
REMOVAL_SLOPE = 0.0   # leg module removal path: straight outward (+y). The 0.35 mm/mm fall came from chassis D's
                      # integration check (a pad corner there); on E a straight path clears every metal part (min 0.5,
                      # housing past the frame face), and it lets the can tunnel close under the can (no dust band)
CAN_X0 = 121.25       # RS06 roll can inboard cap
CAN_R = 44.11         # RS06 can, largest radius about the roll axis (mesh, x 121..168); the stator is bolted to the end frame
CAN_GAP = 1.0         # can to haunch-opening edge: static in use (stator), printed-edge tolerance; on removal the can
                      # leaves with the leg through the removal band, which is built from the same circle
T_SKIN = 2.4          # printed wall
TUNNEL_T = 2.4        # the can tunnel liner (in the tub) that seals the tunnel from the body interior: the skin wall;
                      # opening r + 2.4 = 47.51 leaves the logic PCB corner (r 48.55 about the roll axis at x 121..159)
                      # 1.04 mm of air, and its floor reaches below the tub foot plane, so the foot is cut flat there
HW = 70.0             # body half width at the waist and lower side: the PDN2 booster (|y| 66.5) and PDN2 (66) + 1 air + 2.4 skin
ROOF = 76.0           # flat roof: logic parts + track + skin
PACK_X1, PACK_Z0 = -56.35, 57.1   # pack front face, pack seat
PACK_Y0 = 11.0        # pack inner faces |y|
DECK_Z0 = 49.25       # rear deck underside on the rear frame top
# L2 head (head position waits on the plans study; pitch 15 deg)
HIP_X, HEAD_DX, L2_H, PITCH = 250.25, 126.5, 65.0, math.radians(15)
COL_R, COL_S0, COL_S1 = 43.5, 6.0, 12.0

# ------------------------------------------------------------------ look parameters
HEAD_DROP = 12.0      # collar lip top below the roof: the roof falls through the neck into the head (no saddle)
TAIL_X = -193.0       # tail end under the pack rear faces (x -190.95) + 2
W_END = 76.0          # eave half width at the end-frame faces; the swell over the drums peaks near 80
END_SLOPE = 0.30      # plan slope of the eave at the end-frame faces (turning in), carried on by the neck and the tail
J_Z = 64.0            # junction height: the neck and tail leave the body shoulder here; the swept carriers beside
                      # the neck reach z = |y| + 2 (x 215..265), so the under-curve must start high
COL_J = math.radians(45)  # collar circle angle where its shoulder arc meets its under arc
COL_CHORD = math.radians(25)  # the neck's flat underside meets the collar circle this far below its axis
TAIL_UNDER = 51.0     # tail underside under the packs: the rear legs sweep to z 48 at x < -195
EAVE_Z = 44.0         # eave height: above the leg-removal band (37.9 at y 104) and 50 from the roll axis (rim 45.7 + 2 + skin)
FLAT_Y = 46.0         # flat roof band half width (tracks to 41.5)
WAIST_X = (-60.0, 60.0)  # waist straight over the core (x -58..58) and the PDN2 (x -54..46, full half width up to z 49)
WAIST_ZW = 54.0       # waist widest point height: PDN2 top corner 48.9 + air + skin under the shoulder round
TUCK_Z = 10.0         # where the shoulder's under-curve meets the straight lower side
FAN_EDGE = (60.0, -75.5)   # the 120 belly fan's lower outer edge at the body centre (fans_e.json): the only obstacle
                      # the lower round can touch (above it the flank stays at HW past the floor sheet, |y| 64)
BELLY_Z = -84.0       # belly line under the fan (bottom_rail)


def _r_low(clear=T_SKIN + 1.0):
    """Lower round radius: the largest circle tangent to the flank (y = HW) and the belly line that keeps skin + air
    outside the fan edge. With c = (HW - R, BELLY_Z + R): |edge - c| <= R - clear, a quadratic in R."""
    ey, ez = FAN_EDGE
    dy, dz = HW - ey, ez - BELLY_Z                 # the edge's inset from the flank and height over the belly line
    # (R - dy)^2 + (R - dz)^2 = (R - clear)^2  ->  R^2 - 2(dy + dz - clear) R + dy^2 + dz^2 - clear^2 = 0
    b_ = dy + dz - clear
    return b_ + math.sqrt(b_ * b_ - (dy * dy + dz * dz - clear * clear))


R_LOW = math.floor(_r_low() * 2) / 2   # 23.0 (limit 23.3): was a 12 x 36 corner from z -48
LOWER_K = 0.5523      # cubic handle ratio of a circular quarter
NECK_HOLD = 45.0      # neck junction rail: first handle length (leaves the root along the body taper)
NECK_ARRIVE = 60.0    # neck junction rail: last handle length (arrives along the L2 axis)
CHIN_X = 266.0        # neck underside level to here, then the chin curve
CHIN_A = math.radians(65)  # chin arrival angle at the collar's lower edge
CHIN_H = 15.0         # chin: last handle length
NECK_UNDER = 51.0     # neck underside: swept carriers reach z 44 at |y| < 40 (x 230-260) + 5
if FORM == "exposed":
    # the plan stays straight at the body half width to both end faces, the eave at the waist height: every body
    # section is the same section, only the belly line changes; the neck and tail leave it straight along x
    W_END, END_SLOPE, EAVE_Z = HW, 0.0, WAIST_ZW


def l2_frame():
    """L2 axis frame. The neck loft ends on the collar lip circle (seat + COL_S1 along the axis), whose top sits
    HEAD_DROP below the roof; the seat is COL_S1 behind it."""
    a = (math.cos(PITCH), 0.0, -math.sin(PITCH))     # L2 axis, forward and down
    n = (math.sin(PITCH), 0.0, math.cos(PITCH))      # up, square to the axis
    x_seat = HIP_X + HEAD_DX - L2_H * math.cos(PITCH)
    lip = (x_seat + COL_S1 * a[0], 0.0, ROOF - HEAD_DROP - COL_R * n[2])    # front of the collar ring
    seat = (x_seat, 0.0, lip[2] - COL_S1 * a[2])
    back = (x_seat - COL_S0 * a[0], 0.0, seat[2] - COL_S0 * a[2])
    return dict(a=a, n=n, seat=seat, lip=lip, back=back)


L2 = l2_frame()


def add(p, q, s=1.0):
    return tuple(a + s * b for a, b in zip(p, q))


def bez(P, t):
    s = 1 - t
    return tuple(s**3 * a + 3 * s * s * t * b + 3 * s * t * t * c + t**3 * d for a, b, c, d in zip(*P))


def split(P, t):
    """de Casteljau: the two halves of a cubic at t."""
    lerp = lambda p, q: tuple(a + t * (b - a) for a, b in zip(p, q))
    a, b, c = lerp(P[0], P[1]), lerp(P[1], P[2]), lerp(P[2], P[3])
    d, e = lerp(a, b), lerp(b, c)
    f = lerp(d, e)
    return [P[0], a, d, f], [f, e, c, P[3]]


def t_at_x(P, x, i=0):
    lo, hi = 0.0, 1.0
    rising = P[3][i] > P[0][i]
    for _ in range(80):
        m = (lo + hi) / 2
        if (bez(P, m)[i] < x) == rising:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


class Chain:
    """G1 chain of segments ('line', p0, p1) or ('bez', [p0..p3]); points are tuples."""
    def __init__(self, segs):
        self.segs = segs

    def at_x(self, x):
        for kind, *g in self.segs:
            P = g[0] if kind == "bez" else [g[0], g[0], g[1], g[1]]
            if min(P[0][0], P[3][0]) - 1e-9 <= x <= max(P[0][0], P[3][0]) + 1e-9:
                if kind == "line":
                    u = (x - g[0][0]) / (g[1][0] - g[0][0])
                    return tuple(a + u * (b - a) for a, b in zip(g[0], g[1]))
                return bez(P, t_at_x(P, x))
        raise ValueError(x)

    def split_at(self, xs):
        """The same curve with a joint at every x in xs (a loft section must cross its rails at curve ends)."""
        out = []
        for kind, *g in self.segs:
            P = g[0] if kind == "bez" else [g[0], g[1]]
            lo, hi = sorted((P[0][0], P[-1][0]))
            cuts = sorted(x for x in xs if lo + 1e-6 < x < hi - 1e-6)
            if P[-1][0] < P[0][0]:
                cuts = cuts[::-1]
            for x in cuts:
                if kind == "line":
                    m = self.at_x_seg(("line", P[0], P[1]), x)
                    out.append(("line", P[0], m)); P = [m, P[1]]
                else:
                    a, b = split(P, t_at_x(P, x)); out.append(("bez", a)); P = b
            out.append(("line", P[0], P[1]) if kind == "line" else ("bez", P))
        return Chain(out)

    @staticmethod
    def at_x_seg(seg, x):
        _, p, q = seg
        u = (x - p[0]) / (q[0] - p[0])
        return tuple(a + u * (b - a) for a, b in zip(p, q))

    def sample(self, n=40):
        out = []
        for kind, *g in self.segs:
            if kind == "line":
                out += [g[0], g[1]]
            else:
                out += [bez(g[0], i / n) for i in range(n + 1)]
        return out


# ------------------------------------------------------------------ side master: top line (y = 0), (x, z)
def top_rails():
    """Flat roof over the whole body, tracks and packs, to the tail; it falls only in the neck, in one cubic that
    leaves the roof level at the front face and reaches the collar crest along the L2 axis. The end handle is short
    enough that the fall never rises above the roof (no saddle, no hump)."""
    a = L2["a"]; n = L2["n"]; cb = L2["back"]
    p_top = (cb[0] + COL_R * n[0], cb[2] + COL_R * n[2])
    L = p_top[0] - FO
    h2 = .7 * (ROOF - p_top[1]) / -a[2]
    fall = [(FO, ROOF), (FO + .5 * L, ROOF), (p_top[0] - h2 * a[0], p_top[1] - h2 * a[2]), p_top]
    return (Chain([("line", (-FO, ROOF), (FO, ROOF))]), Chain([("bez", fall)]),
            Chain([("line", (-FO, ROOF), (TAIL_X, ROOF))]))


def bottom_rail():
    """Belly line (y = 0): flat under the core and fans, rising toward each hip face; the rear rises more (no camera
    behind), the front stays deep for the camera (z -74.6 + skin)."""
    xr, xf = WAIST_X
    return Chain([("bez", [(-FO, -68.0), (-150.0, -79.0), (-110.0, -84.0), (xr, -84.0)]),
                  ("line", (xr, -84.0), (xf, -84.0)),
                  ("bez", [(xf, -84.0), (110.0, -84.0), (150.0, -82.5), (FO, -79.5)])])


def neck_bottom_rail():
    """Neck underside: level over the swept hip carriers (z 44 at |y| 15..40 up to x 265), then one cubic, the chin,
    that turns down round the carriers' falling sweep (z 33 at x 280, 17 at x 290) into the collar's lower edge,
    meeting the lip circle at CHIN_A below horizontal (the L2 stands in front; no ring continues the neck)."""
    a = L2["a"]; n = L2["n"]; cb = L2["back"]
    v = -COL_R * math.sin(COL_CHORD)
    p_bot = (cb[0] + v * n[0], cb[2] + v * n[2])
    x1 = CHIN_X
    return Chain([("line", (FO, NECK_UNDER), (x1, NECK_UNDER)),
                  ("bez", [(x1, NECK_UNDER), (x1 + .45 * (p_bot[0] - x1), NECK_UNDER),
                           (p_bot[0] - CHIN_H * math.cos(CHIN_A), p_bot[1] + CHIN_H * math.sin(CHIN_A)), p_bot])])


# ------------------------------------------------------------------ plan master: eave (widest point), left side (x, y, z)
def side_rail():
    """Plan master: the eave, widest point of each body section. Straight over the core and PDN2 (the waist needs HW
    there), then one cubic each way that swells gently over the drums and arrives at the end-frame face already
    turning in (plan slope END_SLOPE), so the neck and tail carry the same taper on."""
    W, Z, k = W_END, EAVE_Z, END_SLOPE
    xr, xf = WAIST_X
    h = 45.0
    return Chain([("bez", [(-FO, W, Z), (-FO + 35.0, W + 35.0 * k, Z), (xr - h, HW, WAIST_ZW), (xr, HW, WAIST_ZW)]),
                  ("line", (xr, HW, WAIST_ZW), (xf, HW, WAIST_ZW)),
                  ("bez", [(xf, HW, WAIST_ZW), (xf + h, HW, WAIST_ZW), (FO - 35.0, W + 35.0 * k, Z), (FO, W, Z)])])


TOP, NECK_TOP, TAIL_TOP = top_rails()
BOTTOM = bottom_rail()
LOWER_SIDE = Chain([(k_, *([[(p[0], p[1] + R_LOW) for p in g[0]]] if k_ == 'bez' else [(g[0][0], g[0][1] + R_LOW), (g[1][0], g[1][1] + R_LOW)])) for k_, *g in BOTTOM.segs])   # where the flank meets the lower round
NECK_BOTTOM = neck_bottom_rail()
SIDE = side_rail()


# ------------------------------------------------------------------ section master
def body_section(x):
    """Half section (+y) at station x: top line, shoulder, tuck, side line, bottom round, bottom line.
    The shoulder leaves the flat roof horizontally and reaches the eave (on the plan rail) vertically;
    the tuck turns back under it to the straight lower side; the bottom round ends horizontal on the belly line."""
    zt = ROOF
    _, w, zw = SIDE.at_x(x)
    zb = BOTTOM.at_x(x)[1]
    y0, yb = FLAT_Y, HW - R_LOW
    sh = [(y0, zt), (y0 + .62 * (w - y0), zt), (w, zw + .62 * (zt - zw)), (w, zw)]
    tz = min(TUCK_Z, zw - 1)
    tk = [(w, zw), (w, zw - .55 * (zw - tz)), (HW, tz + .55 * (zw - tz)), (HW, tz)]
    zl = zb + R_LOW
    side = [(HW, tz), (HW, zl)]
    br = [(HW, zl), (HW, zl - LOWER_K * R_LOW), (yb + LOWER_K * R_LOW, zb), (yb, zb)]
    up, lo = split(sh, t_at_x(sh, J_Z, 1))      # split at the junction height: the neck and tail share the upper part
    return dict(top=[(0, zt), (y0, zt)], shoulder=up, shoulder2=lo, tuck=tk, side=side, round=br, bottom=[(yb, zb), (0, zb)])


def junction(x):
    """The shoulder's point at the junction height J_Z in the body section at x, as (x, y, z)."""
    p = body_section(x)["shoulder"][3]
    return (x, p[0], p[1])


def junction_slope(x, e=1e-3):
    """dy/dx of the junction locus at x (z is J_Z everywhere)."""
    x0, x1 = max(x - e, -FO), min(x + e, FO)
    return (junction(x1)[1] - junction(x0)[1]) / (x1 - x0)


def root_section(x, under_z):
    """Neck or tail root on an end-frame face: the body section's roof and the upper part of its shoulder (split at
    the junction height J_Z, so the two lofts share those curves exactly), then an under-curve that carries on the
    shoulder's direction and turns in to a flat underside at under_z."""
    S = body_section(x)
    up = S["shoulder"]
    pj = up[3]
    d = (up[3][0] - up[2][0], up[3][1] - up[2][1]); L = math.hypot(*d); d = (d[0] / L, d[1] / L)
    yk = pj[0] - 30.0
    h = .45 * (pj[1] - under_z) / max(-d[1], .3)
    un = [pj, (pj[0] + h * d[0], pj[1] + h * d[1]), (yk + .5 * (pj[0] - yk), under_z), (yk, under_z)]
    return dict(top=S["top"], shoulder=up, under=un, bottom=[(yk, under_z), (0, under_z)]), d


def arc(r, a0, a1):
    k = 4 / 3 * math.tan((a1 - a0) / 4)
    p = lambda t: (r * math.cos(t), r * math.sin(t))
    t = lambda q: (-math.sin(q), math.cos(q))
    P0, P3 = p(a0), p(a1)
    return [P0, (P0[0] + k * r * t(a0)[0], P0[1] + k * r * t(a0)[1]), (P3[0] - k * r * t(a1)[0], P3[1] - k * r * t(a1)[1]), P3]


def collar_section():
    """The neck's last section, on the collar lip circle, in the root section's curve kinds (a loft on rails pairs
    curves by kind): a 1 mm top flat (0.01 mm off the circle), the shoulder arc from the top to COL_J, the under arc
    from there to COL_CHORD below the axis, and a flat chord: the neck keeps a flat underside of about its root's
    width all the way to the head instead of narrowing to a keel, and the L2's lower half stands clear below it.
    Plane coordinates (u along +y, v along L2['n'])."""
    r, e = COL_R, 1.0
    sh = arc(r, math.pi / 2, COL_J); sh[0] = (e, sh[0][1])
    un = arc(r, COL_J, -COL_CHORD)
    return dict(top=[(0, r), (e, r)], shoulder=sh, under=un, bottom=[un[3], (0, un[3][1])])


def collar_ring():
    """The collar ring's outline: the neck end section above the chord, then the circle below it (two cubic arcs per
    side, mirrored by section_cmds: here the right half's arc from the chord corner to the bottom)."""
    S = collar_section()
    low = arc(COL_R, -COL_CHORD, -math.pi / 2); low[3] = (1.0, -COL_R)
    return dict(top=S["top"], shoulder=S["shoulder"], under=S["under"], low=low, bottom=[(1.0, -COL_R), (0, -COL_R)])


def collar_points():
    """Back face of the collar ring: the neck loft's last section (plane through L2['back'], square to the L2 axis).
    The ring (COL_S0 + COL_S1 long) runs from there to the lip and cups the L2's back."""
    return L2["back"], COL_R


def junction_rails():
    """Where the upper shoulder meets the next curve (left side, (x, y, z)), one G1 chain from tail to collar:
    body: the locus of the shoulder at J_Z, a cubic from each end face to the waist (leaving level along x, as the
    waist is straight) and a line over the waist; neck: one cubic leaving the root along the body locus's tangent to
    the collar's shoulder/under joint, arriving along the L2 axis; tail: a line carrying the body's tangent on."""
    xr, xf = WAIST_X
    def body_bez(x0, x1):
        p0, p1 = junction(x0), junction(x1)
        h = (x1 - x0) / 3
        s1 = junction_slope(x1) if abs(x1) > abs(x0) else 0.0
        s0 = junction_slope(x0) if abs(x0) > abs(x1) else 0.0
        return ("bez", [p0, (x0 + h, p0[1] + s0 * h, J_Z), (x1 - h, p1[1] - s1 * h, J_Z), p1])
    body = Chain([body_bez(-FO, xr), ("line", junction(xr), junction(xf)), body_bez(xf, FO)])
    a = L2["a"]; n = L2["n"]; lip = L2["back"]
    u, v = COL_R * math.cos(COL_J), COL_R * math.sin(COL_J)
    pc = (lip[0] + v * n[0], u, lip[2] + v * n[2])
    p0, k = junction(FO), junction_slope(FO)
    L1 = NECK_HOLD
    neck = Chain([("bez", [p0, (FO + L1, p0[1] + k * L1, J_Z), (pc[0] - NECK_ARRIVE * a[0], pc[1], pc[2] - NECK_ARRIVE * a[2]), pc])])
    p0, k = junction(-FO), junction_slope(-FO)
    lt = TAIL_X + FO
    tail = Chain([("line", p0, (TAIL_X, p0[1] + k * lt, J_Z))])
    return body, neck, tail


def tail_section():
    """Tail end (x = TAIL_X): the root section narrowed by the plan taper (same curve kinds)."""
    S, _ = root_section(-FO, TAIL_UNDER)
    w = TAIL_SIDE.segs[0][2][1]
    dy = w - S["shoulder"][3][0]
    sh = [(p[0] + dy * (p[0] - FLAT_Y) / (S["shoulder"][3][0] - FLAT_Y), p[1]) for p in S["shoulder"]]
    un = [(p[0] + dy, p[1]) for p in S["under"]]
    return dict(top=S["top"], shoulder=sh, under=un, bottom=[(un[3][0], TAIL_UNDER), (0, TAIL_UNDER)])


def neck_flat_rail():
    """Edge of the flat roof band along the neck (left side): leaves the root along the body's band edge (level, along
    x) and narrows into the collar's top flat, arriving along the L2 axis like the top line. With it every neck rail
    leaves the root along the body surface, so the neck leaves the body without a crease."""
    a = L2["a"]; n = L2["n"]; lip = L2["back"]
    c1 = (lip[0] + COL_R * n[0], 1.0, lip[2] + COL_R * n[2])
    L = c1[0] - FO
    h2 = .7 * (ROOF - c1[2]) / -a[2]
    return Chain([("bez", [(FO, FLAT_Y, ROOF), (FO + .5 * L, FLAT_Y, ROOF), (c1[0] - h2 * a[0], 1.0, c1[2] - h2 * a[2]), c1])])


JUNCTION, NECK_SIDE, TAIL_SIDE = junction_rails()
NECK_FLAT = neck_flat_rail()
BODY_STATIONS = [-FO, WAIST_X[0], WAIST_X[1], FO]   # sections at the rail joints only


def haunch_profile(r=DRUM_R + 2.0):
    """YZ profile of the haunch opening at one drum: the roll-housing rim + 2 mm, joined to the band the
    leg module sweeps as it slides out (+y, falling REMOVAL_SLOPE per mm). Returns tangent points and far points."""
    ph = math.atan(REMOVAL_SLOPE)
    tu = (ROLL_Y + r * math.sin(ph), r * math.cos(ph))
    tl = (ROLL_Y - r * math.sin(ph), -r * math.cos(ph))
    far = 170.0
    fu = (far, tu[1] - REMOVAL_SLOPE * (far - tu[0]))
    fl = (far, tl[1] - REMOVAL_SLOPE * (far - tl[0]))
    return dict(r=r, tu=tu, tl=tl, fu=fu, fl=fl)


# ------------------------------------------------------------------ inner neck (hollow by an offset pocket)
# The neck loft does not take a shell (the kernel's offset refuses its faces), so its cavity is a second loft from
# the same construction offset inward by t: each section curve by the Tiller-Hanson construction (each control-
# polygon edge moved t along its inward normal; for cubics whose radii are many times t this stays within a few
# hundredths of the true offset), each rail through the offset section vertices with its handles carried over
# unchanged. The cavity runs 1 mm past the root (it opens the neck into the body) and 0.5 mm into the collar ring.
def _isect(p, d, q, e):
    den = d[0] * e[1] - d[1] * e[0]
    if abs(den) < 1e-9:
        return None
    s = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / den
    return (p[0] + s * d[0], p[1] + s * d[1])


def offset_cubic(P, t):
    """Inward offset of a cubic traversed clockwise (interior on the right of travel)."""
    def nrm(a, b):
        d = (b[0] - a[0], b[1] - a[1]); L = math.hypot(*d)
        return (d[0] / L, d[1] / L) if L > 1e-9 else None
    ds = [nrm(P[i], P[i + 1]) for i in range(3)]
    # degenerate edges take their neighbour's direction
    for i in range(3):
        if ds[i] is None:
            ds[i] = ds[i - 1] if i > 0 and ds[i - 1] else ds[i + 1]
    ns = [(d[1], -d[0]) for d in ds]
    Q = [(P[i][0] + t * ns[min(i, 2)][0], P[i][1] + t * ns[min(i, 2)][1]) for i in range(4)]
    out = [(P[0][0] + t * ns[0][0], P[0][1] + t * ns[0][1])]
    for i in (1, 2):
        a = (P[i][0] + t * ns[i - 1][0], P[i][1] + t * ns[i - 1][1])
        b = (P[i][0] + t * ns[i][0], P[i][1] + t * ns[i][1])
        x = _isect(a, ds[i - 1], b, ds[i])
        out.append(x if x else a)
    out.append((P[3][0] + t * ns[2][0], P[3][1] + t * ns[2][1]))
    return out


def root_inner(t):
    S, _ = root_section(FO, NECK_UNDER)
    sh, un = offset_cubic(S["shoulder"], t), offset_cubic(S["under"], t)
    un[0] = sh[3]
    return dict(top=[(0, ROOF - t), (sh[0][0], ROOF - t)], shoulder=sh, under=un, bottom=[(un[3][0], un[3][1]), (0, un[3][1])])


def collar_inner(t):
    r, e = COL_R - t, 1.0
    sh = arc(r, math.pi / 2, COL_J); sh[0] = (e, sh[0][1])
    v = -COL_R * math.sin(COL_CHORD) + t
    c2 = math.asin(-v / r)
    un = arc(r, COL_J, -c2)
    return dict(top=[(0, r), (e, r)], shoulder=sh, under=un, bottom=[un[3], (0, un[3][1])])


def neck_inner_rails(t, x_root=FO - 1.0, s_end=0.5, t_root=None):
    """Inner rails through the inner sections' vertices; returns (top, bottom, junction, flat) in the outer rails'
    coordinates (2D (x, z) for top and bottom, 3D (x, y, z) for junction and flat, left side)."""
    a, n, b = L2["a"], L2["n"], L2["back"]
    Ri, Ci = root_inner(t_root or t), collar_inner(t)
    def cw(u, v):    # collar-plane point -> world, moved s_end along the axis
        return (b[0] + v * n[0] + s_end * a[0], u, b[2] + v * n[2] + s_end * a[2])
    def tr(P, p0, p3):
        P = [tuple(p) for p in P]
        return [p0, tuple(p0[i] + P[1][i] - P[0][i] for i in range(len(p0))),
                tuple(p3[i] + P[2][i] - P[3][i] for i in range(len(p3))), p3]
    out = []
    # top
    Pt = NECK_TOP.segs[0][1]; c = cw(0, Ci["top"][0][1])
    out.append(Chain([("bez", tr(Pt, (x_root, Ri["top"][0][1]), (c[0], c[2])))]))
    # bottom: line then chin
    (_, l0, l1), (_, Pb) = NECK_BOTTOM.segs
    zb = Ri["bottom"][1][1]; c = cw(0, Ci["bottom"][1][1])
    out.append(Chain([("line", (x_root, zb), (l1[0], zb)), ("bez", tr(Pb, (l1[0], zb), (c[0], c[2])))]))
    # junction
    Pj = NECK_SIDE.segs[0][1]; j = Ri["shoulder"][3]; c = cw(*Ci["shoulder"][3])
    out.append(Chain([("bez", tr(Pj, (x_root, j[0], j[1]), c))]))
    # flat edge
    Pf = NECK_FLAT.segs[0][1]; f = Ri["top"][1]; c = cw(*Ci["top"][1])
    out.append(Chain([("bez", tr(Pf, (x_root, f[0], f[1]), c))]))
    return out
