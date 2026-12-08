"""Chassis E cable routes: one source for the modelled cables (fit.cables), the dock grooves and deck passes cut for
them (fit.dock_seat, gen.deck) and the clearance check (route_check.py).

Each cable is a centre line through corner points (body frame, mm); every corner is rounded at the cable's bend
radius, or at a radius given as a fourth coordinate. Bends follow D41: fixed bends in fine-strand silicone wire at
2 x the wire's outer diameter, starting past the lug's or plug's heat-shrink. So each lug end keeps a straight run
from the stud centre (LUG): ring radius, barrel and 3 mm of heat-shrink past it (copper tube lugs, M5: 8 AWG about
26 long, 10 AWG about 22; medium confidence until the lugs are in hand). Pack leads leave the blade tabs straight
for 15 (solder joint and sleeve).

Cable outer diameters (silicone, fine strand): 8 AWG 6.5, 10 AWG 5.3, 12 AWG 3.8, 16 AWG 2.3. The link (two 16 AWG
in the XT30 2+2 plus the GH5 lead) is taken as a 6 mm bundle (bend 12) except where it leaves its plug, where the
wires are still separate (bend 2 x 2.3). GH leads are loose 26 AWG wires (OD about 1.0; bend 2.5 taken for the
group, drawn as 2.6). USB-C cable OD 4 (bend 8). The camera ribbons are drawn as 1.5 centre lines (16 wide flat
FFC; they fold flat, so the radius is not a limit).
"""
import math
import numpy as np

OD = {"8awg": 6.5, "10awg": 5.3, "12awg": 3.8, "link": 6.0, "gh": 2.6, "usb": 4.0, "ffc": 1.5}
R = {"8awg": 13.0, "10awg": 10.6, "12awg": 7.6, "link": 12.0, "gh": 2.5, "usb": 8.0, "ffc": 3.0}
LUG = {"8awg": 26.0, "10awg": 22.0}
COLOURS = {"8awg": "#b02e26", "10awg": "#c4572a", "12awg": "#8a5a2b", "link": "#2c4f7c", "gh": "#e0c341", "usb": "#3d3d3d", "ffc": "#c8a165"}
Z8, Z10, ZL = -43.0, -42.0, -36.0         # under-core levels: 8 AWG, 10 AWG; link bundle in the right-edge lane
LO, UP = 56.0, 62.6                        # dock layers (fit.LAYER): lower 0.33 over the deck, upper 6.6 over it
TAB = -60.35                               # blade tab x (fit.TAB_X + PX)
YB_IN, YB_OUT, YJ_IN, YJ_OUT = 42.95, 65.45, 48.57, 59.83   # |y| of the inner / outer B blades and J blades

# (name, kind, start item, end item, straight at start, straight at end, points)
ROUTES = [
    # battery -: lug from the BAT- post toward the left rear, under the brake bulk cap (its underside -36), to the
    # left wall, then one straight rise along the wall (y 62.5, clear of the board edge and the brake fuse) to the rear
    # left corner and up into the left pack's inner tab, through a notch in the deck's front edge
    dict(name="battery-", kind="8awg", a="P_BAT_MINUS", e="Pack", s0=LUG["8awg"], s1=15,
         pts=[(56, 14, Z8), (36.8, 39.6, Z8), (36, 61.5, Z8), (-58, 61.5, 8), (TAB, YB_IN, 32), (TAB, YB_IN, 56)]),
    # battery +: lug -x from the BAT+ post, diagonal to the right edge lane (y -61.5), rear past the link plugs,
    # rising under the booster bracket to the column behind it (x -110), up through the deck into the dock's upper
    # layer (over the series jumper) and forward to the right pack's inner tab
    dict(name="battery+", kind="8awg", a="P_BAT_PLUS", e="Pack", s0=LUG["8awg"], s1=15,
         pts=[(56, -31, Z8), (26, -31, Z8), (-15, -61.5, Z8), (-104, -61.5, Z8), (-110, -50, -10), (-110, -50, UP),
              (-92, -45, UP), (-78, -YB_IN, LO), (TAB, -YB_IN, LO)]),
    # series jumper (left pack B+ to right pack B-), in the dock's lower layer: from each outer tab diagonally inboard
    # and rear to one cross run at x -97, under battery + where that runs in the upper layer; it leaves the outer tabs
    # 1.8 higher, over the belly flanks' top tongues (|y| 65..67, up to z 54)
    dict(name="series jumper", kind="8awg", a="Pack", e="Pack", s0=15, s1=15,
         pts=[(TAB, YB_OUT, 57.8), (-97, 58, LO), (-97, -58, LO), (TAB, -YB_OUT, 57.8)]),
    # pack middle and identity (GH4 to J_BAT_MID): from the right pack's J tabs with battery +, its own column beside
    # it behind the booster, along the right wall above battery + to the core's south-edge plug
    dict(name="pack mid GH4", kind="gh", a="Pack", e="BatMidPlug", s0=8, s1=4,
         pts=[(TAB, -YJ_IN, 56.5), (-78, -48.5, 56.5), (-92, -51, UP), (-103, -57.5, UP), (-103, -57.5, -16),
              (-103, -57.5, -20), (-92, -61.5, -23.1), (52, -61.5, -23.1), (52, -65.5, -23.1), (52, -65.5, -27.5),
              (52, -64, -27.5)]),
    # outputs to the rear breakout: straight lug runs to its face (x -90); the input posts are a column 25 in front
    # of the core posts (see NOTES, open items)
    dict(name="out+ rear", kind="10awg", a="P_OUT_PLUS", e="BreakoutRear", s0=LUG["10awg"], s1=0,
         pts=[(-53.5, 43, Z10), (-89.5, 43, Z10)]),
    dict(name="out- rear", kind="10awg", a="P_OUT_MINUS", e="BreakoutRear", s0=LUG["10awg"], s1=0,
         pts=[(-53.5, 20, Z10), (-89.5, 20, Z10)]),
    dict(name="out-2 rear", kind="10awg", a="P_OUT_MINUS_2", e="BreakoutRear", s0=LUG["10awg"], s1=0,
         pts=[(-53.5, -3, Z10), (-89.5, -3, Z10)]),
    # outputs to the front breakout: second lug of each post +x, converging under the board into three lanes
    # (y 0, -10, -20) that pass between the BAT- and BAT+ posts and run straight to the breakout's face (x 90)
    dict(name="out+ front", kind="10awg", a="P_OUT_PLUS", e="BreakoutFront", s0=LUG["10awg"], s1=0,
         pts=[(-53.5, 43, Z10), (-31.5, 43, Z10), (-5, 0, Z10), (89.5, 0, Z10)]),
    dict(name="out- front", kind="10awg", a="P_OUT_MINUS", e="BreakoutFront", s0=LUG["10awg"], s1=0,
         pts=[(-53.5, 20, Z10), (-31.5, 20, Z10), (-5, -10, Z10), (89.5, -10, Z10)]),
    dict(name="out-2 front", kind="10awg", a="P_OUT_MINUS_2", e="BreakoutFront", s0=LUG["10awg"], s1=0,
         pts=[(-53.5, -3, Z10), (-31.5, -3, Z10), (-5, -20, Z10), (89.5, -20, Z10)]),
    # link to PDN2: XT30 2+2 plug back at x -82; its wires turn at once toward -y (separate there, 2 x 2.3) clear of the
    # rear breakout, join the GH5 lead, forward along the right-edge lane above battery + to x -20, then inboard
    # under the board (y -50, clear of the right-edge plugs' fingertip room) to x 57, out again, up in front of PDN2
    # and the logic board's right edge, back over PDN2's front end and down onto its link plug, which mates upward.
    # The last part meets the lid's T-track trough: PDN2's link plug has no room under the lid (NOTES, open items)
    dict(name="link", kind="link", a="CoreLinkPlug", e="Pdn2LinkPlug", s0=3, s1=6,
         pts=[(-82, -33.3, -30.3), (-86.6, -33.3, -30.3, 4.6), (-86.6, -47, -30.3, 4.6), (-86.6, -61.5, ZL), (-20, -61.5, ZL),
              (-8, -50, -35), (57, -50, -35), (64, -61.5, -30), (64, -61.5, 72), (34.2, -40, 72), (34.2, -40, 66)]),
    # brake resistor: KF950 wires leave +x at the board edge, rise on a slant before the front breakout, over it under
    # the logic board and diagonally to the tunnel end wall's grommet (y 10, z 38), then down on a slant between the
    # front cans to the resistor land on the front frame
    dict(name="brake", kind="12awg", a="J_BRAKE_DUMP", e="resistor", s0=10, s1=10,
         pts=[(65, 39.5, -30), (80, 39.5, -30), (88, 32, 37), (112, 10, 38), (124, 10, 38), (141, 10, -21), (158, 10, -21)]),
    # E-stop (GH3) and power button (GH2): from the right-edge plugs (pull -y) straight up past the plug back, then in
    # one taped lane with the GH4 at y -61.5 over the plugs (z -17.5 / -20.3 / -23.1, above the plug and fingertip room
    # and under PDN2), up in front of PDN2 at x 48 and 51, across between PDN2 and the logic sink, back along the
    # centre line under the tongue to the button and to the E-stop body's front face. The turn at each plug back reaches
    # y -66: inside the belly flank's louvre slats (|y| 65.2) as the belly drops (NOTES, open items)
    dict(name="estop GH3", kind="gh", a="EStopPlug", e="EStopBody", s0=6, s1=4,
         pts=[(43, -64, -27.5), (43, -65.5, -27.5), (43, -65.5, -20.3), (47, -61.5, -20.3), (51, -61.5, -20.3), (51, -61.5, 36),
              (51, 1.5, 36), (1.2, 1.5, 34)]),
    dict(name="power GH2", kind="gh", a="PowerPlug", e="PowerButton", s0=6, s1=4,
         pts=[(0.53, -64, -27.5), (0.53, -65.5, -27.5), (0.53, -65.5, -17.5), (4.5, -61.5, -17.5), (48, -61.5, -17.5),
              (48, -61.5, 39), (48, -1.5, 39), (16, -1.5, 39), (16, -1.5, 41.5)]),
    # computer feed (D14): right-angle USB-C plug on the logic board's bank-2 port, cable out +y, over to the Orange
    # Pi's +x end and in through a straight plug (Orange Pi port position assumed)
    dict(name="computer USB-C", kind="usb", a="UsbLogicPlug", e="UsbPiPlug", s0=3, s1=3,
         pts=[(39, 7, 51), (39, 38, 51), (39, 38, 14), (30, 38, 14)]),
    # camera ribbons (reserve): from the camera's back inboard under the floor, up through the floor slot and the gap
    # between the front can tunnels (|y| < 20), through the end wall's ribbon slot (y -16..0, z 36.5..41.5, beside the
    # brake grommet), then over the front breakout and under the logic board, across to the left ahead of the logic
    # sink, to the Orange Pi
    dict(name="camera FFC L", kind="ffc", a="StereoCamera", e="OrangePi", s0=6, s1=3,
         pts=[(149.2, 25, -54), (147.5, -5, -54), (146.5, -5, -48), (146.5, -5, 39), (114, -5, 39), (106, 19, 45.2),
              (8, 19, 45.2), (8, 34, 27)]),
    dict(name="camera FFC R", kind="ffc", a="StereoCamera", e="OrangePi", s0=6, s1=3,
         pts=[(149.2, -25, -54), (147.5, -12, -54), (146.5, -12, -48), (146.5, -12, 39), (114, -12, 39), (106, 14, 43),
              (5, 14, 43), (5, 30, 27)]),
]

# cable-side plugs (simple blocks): name, (x0, x1, y0, y1, z0, z1), colour
PLUGS = [
    dict(name="CoreLinkPlug", box=(-82, -66, -39.5, -27.1, -33.3, -27.3), colour="#d9b44a"),     # XT30 2+2 on J_LINK_PWR
    dict(name="CoreLinkSigPlug", box=(-72, -66, -55, -47, -29.6, -25.4), colour="#efe7d6"),       # GH5 on J_LINK_SIG
    dict(name="Pdn2LinkPlug", box=(28.0, 40.4, -42.6, -37.4, 48.9, 66.0), colour="#d9b44a"),       # XT30 2+2 on PDN2's J_LINK_PWR
    dict(name="BatMidPlug", box=(48, 56, -64, -58, -29.6, -25.4), colour="#efe7d6"),               # GH4 on J_BAT_MID
    dict(name="EStopPlug", box=(39.5, 46.5, -64, -58, -29.6, -25.4), colour="#efe7d6"),            # GH3 on J_ESTOP
    dict(name="PowerPlug", box=(-2.5, 3.5, -64, -58, -29.6, -25.4), colour="#efe7d6"),             # GH2 on J_MASTER_PWR
    dict(name="UsbLogicPlug", box=(35, 47, -5, 7, 47.6, 54.4), colour="#3d3d3d"),                  # right-angle USB-C, logic bank 2
    dict(name="UsbPiPlug", box=(15, 30, 34, 42, 10.6, 17.4), colour="#3d3d3d"),                    # straight USB-C, Orange Pi
]


def tag(name):
    """feature-safe name of a route ('battery+' -> 'BatteryP')."""
    return "".join(ch for ch in name.replace("+", "P").replace("-", "M").title() if ch.isalnum())


def unit(v):
    return v / np.linalg.norm(v)


def corners(pts, Rdef):
    """drop duplicate and collinear points; per corner: radius (the wanted one, or the largest that fits)."""
    P = [np.array(p[:3], float) for p in pts]
    Rw = [p[3] if len(p) > 3 else Rdef for p in pts]
    Q, RQ = [P[0]], [Rw[0]]
    for i in range(1, len(P) - 1):
        a, b = unit(P[i] - Q[-1]), unit(P[i + 1] - P[i])
        if np.linalg.norm(P[i] - Q[-1]) > 1e-6 and float(a @ b) < 0.99999:
            Q.append(P[i]); RQ.append(Rw[i])
    Q.append(P[-1]); RQ.append(Rw[-1])
    L = [float(np.linalg.norm(Q[i + 1] - Q[i])) for i in range(len(Q) - 1)]
    th, radii = [], []
    for i in range(1, len(Q) - 1):
        a, b = unit(Q[i] - Q[i - 1]), unit(Q[i + 1] - Q[i])
        t = math.acos(max(-1.0, min(1.0, float(a @ b))))
        th.append(t)
        k = i - 1
        avail = min(L[k] * (1.0 if k == 0 else 0.5), L[k + 1] * (1.0 if k == len(L) - 2 else 0.5))
        radii.append(min(RQ[i], avail / math.tan(t / 2) * 0.999))
    return Q, L, th, radii


def sample(pts, Rdef, step=1.0):
    """centre line samples, the radius used at each corner, the length, and the straight left at each end."""
    Q, L, th, radii = corners(pts, Rdef)
    out, cur = [Q[0]], Q[0]
    tans = [r * math.tan(t / 2) for r, t in zip(radii, th)]
    for i in range(1, len(Q) - 1):
        a, b, c = Q[i - 1], Q[i], Q[i + 1]
        u, v = unit(b - a), unit(c - b)
        r, t = radii[i - 1], th[i - 1]
        p0, p1 = b - u * tans[i - 1], b + v * tans[i - 1]
        n = max(2, int(np.linalg.norm(p0 - cur) / step) + 1)
        out += list(np.linspace(cur, p0, n))[1:]
        w = unit(v - u); cen = b + w * (r / math.cos(t / 2))
        e0, e1 = (p0 - cen) / r, (p1 - cen) / r
        m = max(3, int(r * t / step) + 1)
        for s in np.linspace(0, 1, m)[1:]:
            out.append(cen + r * (math.sin((1 - s) * t) * e0 + math.sin(s * t) * e1) / math.sin(t))
        cur = p1
    n = max(2, int(np.linalg.norm(Q[-1] - cur) / step) + 1)
    out += list(np.linspace(cur, Q[-1], n))[1:]
    length = sum(L) - sum(2 * tn - r * t for tn, r, t in zip(tans, radii, th))
    st0 = L[0] - (tans[0] if tans else 0.0)
    st1 = L[-1] - (tans[-1] if tans else 0.0)
    return np.array(out), radii, length, st0, st1


def route(name):
    return next(r for r in ROUTES if r["name"] == name)


def pipe_cmds(body, r):
    """SolidCraft commands: 3D polyline, corner fillets, pipe of the cable's diameter."""
    Q, L, th, radii = corners(r["pts"], R[r["kind"]])
    c = lambda command, **p: {"command": command, "params": p}
    sk = "Sk" + body
    k = [c("sketch.create3d", name=sk), c("sketch.line3d", points=[[round(float(x), 3) for x in p] for p in Q])]
    nseg = len(Q) - 1
    for i, rr in enumerate(radii):
        k.append(c("sketch.fillet", points=[{"a": f"w{i + 1}", "b": f"w{i + 2}"}], radius=f"{rr:.3f} mm"))
    k.append(c("sketch.finish"))
    path = []
    for i in range(nseg):
        path.append(f"w{i + 1}")
        if i < len(radii):
            path.append(f"w{nseg + i + 1}")
    k.append(c("solid.pipe", path_sketch=sk, path=path, diameter=f"{OD[r['kind']]} mm", body_name=body))
    _, _, length, _, _ = sample(r["pts"], R[r["kind"]])
    return k, length, radii


# ---------------------------------------------------------------- cuts derived from the routes
SPLIT, DECK0, DECK1 = 52.42, 49.25, 52.42      # deck top = dock underside (gen e_split), deck sheet


def _runs(mask):
    runs, i = [], 0
    while i < len(mask):
        if mask[i]:
            j = i
            while j < len(mask) and mask[j]:
                j += 1
            runs.append((i, j)); i = j
        else:
            i += 1
    return runs


def _band(P2, h):
    """closed outline of a band of half-width h round a plan polyline (no self-overlap for bends > h)."""
    P2 = [P2[0]] + [p for a, p in zip(P2, P2[1:]) if np.linalg.norm(p - a) > 0.3]
    if len(P2) < 2:
        return None
    P2 = np.array(P2)
    T = np.gradient(P2, axis=0); T = T / np.linalg.norm(T, axis=1)[:, None]
    N = np.stack([-T[:, 1], T[:, 0]], 1)
    left, right = P2 + N * h, P2 - N * h
    pts = np.vstack([left, right[::-1]])
    keep = [pts[0]]
    for p in pts[1:]:
        if np.linalg.norm(p - keep[-1]) > 0.4:
            keep.append(p)
    return np.array(keep)


def _cut_cmds(tag, P, r, z0, z1, clear):
    """plan band (plus end discs) from z0 to z1 round the samples P (the part of a route inside a sheet or piece)."""
    c = lambda command, **p: {"command": command, "params": p}
    k, h = [], r + clear
    xy = P[:, :2]
    if np.ptp(xy[:, 0]) < 0.5 and np.ptp(xy[:, 1]) < 0.5:       # vertical pass: one round hole
        x, y = xy.mean(0)
        return [c("solid.cylinder", name=tag, base=[f"{x:.2f} mm", f"{y:.2f} mm", f"{z0:.2f} mm"], axis="Z",
                  diameter=f"{2 * h:.2f} mm", height=f"{z1 - z0:.2f} mm", operation="cut")]
    poly = _band(list(xy), h)
    k += [c("sketch.create", plane="XY", offset=f"{z0:.2f} mm", name=tag),
          c("sketch.line", closed=True, points=[[f"{x:.2f} mm", f"{y:.2f} mm"] for x, y in poly]),
          c("sketch.finish"),
          c("solid.extrude", sketch=tag, distance=f"{z1 - z0:.2f} mm", operation="cut", name=tag + "Cut")]
    for j, (x, y) in enumerate((xy[0], xy[-1])):
        k.append(c("solid.cylinder", name=f"{tag}End{j}", base=[f"{x:.2f} mm", f"{y:.2f} mm", f"{z0:.2f} mm"], axis="Z",
                   diameter=f"{2 * h:.2f} mm", height=f"{z1 - z0:.2f} mm", operation="cut"))
    return k


def dock_grooves():
    """grooves in the dock's underside for the lead runs inside it: open below (the deck closes them), each band as
    tall as the cable's highest point there plus 0.5 (upper-layer crossings leave about 1.6 of pad under the head)."""
    k = []
    for r in ROUTES:
        P, _, _, _, _ = sample(r["pts"], R[r["kind"]], 0.5)
        rad = OD[r["kind"]] / 2
        inside = (P[:, 2] + rad > SPLIT) & (P[:, 0] < -56.0)
        for j, (i0, i1) in enumerate(_runs(inside)):
            seg = P[i0:i1]
            tg = "Groove" + tag(r["name"]) + str(j)
            kk = _cut_cmds(tg, seg, rad, SPLIT - 1.0, float(seg[:, 2].max()) + rad + 0.5, 0.75)
            for x in kk:
                if x["command"] in ("solid.extrude", "solid.cylinder"):
                    x["params"]["targets"] = ["Skin"]
            k += kk
    return k


def deck_passes():
    """holes or edge notches in the deck sheet where a route crosses it (cable radius + 1)."""
    k = []
    for r in ROUTES:
        P, _, _, _, _ = sample(r["pts"], R[r["kind"]], 0.5)
        rad = OD[r["kind"]] / 2
        inside = (P[:, 2] + rad > DECK0) & (P[:, 2] - rad < DECK1) & (P[:, 0] < -56.0)
        for j, (i0, i1) in enumerate(_runs(inside)):
            tg = "DeckPass" + tag(r["name"]) + str(j)
            k += _cut_cmds(tg, P[i0:i1], rad, DECK0 - 1.0, DECK1 + 1.0, 1.0)
    return k
