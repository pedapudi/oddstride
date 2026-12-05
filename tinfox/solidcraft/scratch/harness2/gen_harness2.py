#!/usr/bin/env python3
"""Harness envelopes for Tinfox (frame B and frame A share these interfaces).

Writes
  parts/harness.json                    body-fixed runs, body frame (Harness_* bodies)
  scratch/harness/loops/<leg>_carrier.json  moving pieces fixed to the carrier, carrier-group frame
  scratch/harness/loops/<leg>_thigh.json    moving pieces fixed to the thigh, thigh-group frame
  scratch/harness/harness_ko.json       joint-range keep-outs (body frame, static check only)
  scratch/harness/runs.json             per-run table: diameter, length, bend radii, crossings
Breakout placement: option B of the report (upright in a 24 mm deeper -Y bay, see gen_board_stack_hb.py).
"""
import json, math, pathlib, os
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / "scratch" / "harness2"
(OUT / "loops").mkdir(exist_ok=True)

HIP_X, ROLL_Y = 221.9, 68.0
LEGS = {"FL": (1, 1), "FR": (1, -1), "RL": (-1, 1), "RR": (-1, -1)}
# roll-group rotations (assemble.py LEGS): body = hip + R @ local
ROT = {"FL": np.eye(3), "FR": np.diag([1, -1, -1]), "RL": np.diag([-1, 1, -1]), "RR": np.diag([-1, -1, 1])}
# minimum bend radii (centreline): 14 AWG silicone 3.6 OD, R27 fixed (UL3135 sheet as cited by the Fusion
# review; D41 gives 5 x OD = 18); CAN pair 4 OD -> 20; 8 AWG 6.5 OD -> 33; moving loops R27 (flex rating R54 NOT met)
R_CAN, R_LOOP = 20.0, 27.0
def R_PWR_of(d):   # D41: 5 x the 3.6 mm wire OD at the innermost wire of the bundle
    return 18.0 + (d - 3.6) / 2
R_PWR = 22.0       # used only for the Ø11.5 trunk (18 + 3.95)
R_BAT = 36.0       # 8 AWG 6.5 OD: 5 x OD at the inner wire of the pair (32.5 + 3.25)
D_TRUNK, D_ROLLX, D_PAIRCAN, D_PAIR, D_CAN, D_BATT, D_LINK = 11.5, 10.0, 8.0, 7.2, 4.0, 13.0, 14.0

RUNS = []
LOOPSIZE = {}


def unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


class Part:
    def __init__(self, xf=None):
        self.xf = xf or (lambda p: p)
        self.c = []
        self.bodies = []
        self.n = 0

    def cmd(self, c, **p):
        self.c.append({"command": c, "params": p})

    def polyline(self, name, pts, d, R, note, crossings="none", moving=False):
        """Pipe along a polyline with every corner filleted at R or the largest radius that fits."""
        P = [np.array(p, float) for p in pts]
        Q = [P[0]]                                   # drop collinear / duplicate points
        for i in range(1, len(P) - 1):
            a, b = unit(P[i] - Q[-1]), unit(P[i + 1] - P[i])
            if np.linalg.norm(P[i] - Q[-1]) > 1e-6 and np.dot(a, b) < 0.99999:
                Q.append(P[i])
        Q.append(P[-1])
        P = Q
        L = [np.linalg.norm(P[i + 1] - P[i]) for i in range(len(P) - 1)]
        th = []
        for i in range(1, len(P) - 1):
            a, b = unit(P[i] - P[i - 1]), unit(P[i + 1] - P[i])
            th.append(math.acos(max(-1, min(1, float(np.dot(a, b))))))
        radii = []
        for k, t in enumerate(th):        # corner k sits between segment k and k+1
            avail_prev = L[k] * (1.0 if k == 0 else 0.5)
            avail_next = L[k + 1] * (1.0 if k == len(th) - 1 else 0.5)
            rmax = min(avail_prev, avail_next) / math.tan(t / 2) * 0.999
            radii.append(min(R, rmax))
        length = sum(L) - sum(2 * r * math.tan(t / 2) - r * t for r, t in zip(radii, th))
        sk = f"Sk_{name}"
        self.cmd("sketch.create3d", name=sk)
        self.cmd("sketch.line3d", points=[[round(float(x), 3) for x in self.xf(p)] for p in P])
        nseg = len(P) - 1
        for k, r in enumerate(radii):
            self.cmd("sketch.fillet", points=[{"a": f"w{k + 1}", "b": f"w{k + 2}"}], radius=f"{r:.3f} mm")
        self.cmd("sketch.finish")
        path = []
        for k in range(nseg):
            path.append(f"w{k + 1}")
            if k < len(radii):
                path.append(f"w{nseg + k + 1}")
        self.cmd("solid.pipe", path_sketch=sk, path=path, diameter=f"{d} mm", body_name=f"Harness_{name}")
        self.bodies.append(f"Harness_{name}")
        RUNS.append(dict(name=f"Harness_{name}", d=d, length_mm=round(length, 1), r_req=R,
                         r_min=round(min(radii) if radii else float('inf'), 1), crossings=crossings,
                         moving=moving, note=note))

    def spline(self, name, pts, d, R, note, crossings="none", moving=False):
        P = np.array(pts, float)
        # length and minimum radius from a dense chordal resample of the Catmull-Rom equivalent
        s = sample_spline(P)
        L = float(np.sum(np.linalg.norm(np.diff(s, axis=0), axis=1)))
        rmin = min_radius(s)
        sk = f"Sk_{name}"
        self.cmd("sketch.create3d", name=sk)
        self.cmd("sketch.spline3d", points=[[round(float(x), 3) for x in self.xf(p)] for p in P])
        self.cmd("sketch.finish")
        self.cmd("solid.pipe", path_sketch=sk, path=["w1"], diameter=f"{d} mm", body_name=f"Harness_{name}")
        self.bodies.append(f"Harness_{name}")
        RUNS.append(dict(name=f"Harness_{name}", d=d, length_mm=round(L, 1), r_req=R, r_min=round(rmin, 1),
                         crossings=crossings, moving=moving, note=note))

    def finish(self, path, meta):
        self.cmd("material.create", name="Harness envelope", density_g_cm3=1.0, color="#2b2b2b")
        self.cmd("material.assign", bodies=self.bodies, material="Harness envelope")
        self.cmd("appearance.assign", bodies=self.bodies, color="#2b2b2b")
        meta = dict(meta, bodies=self.bodies)
        path.write_text(json.dumps({"meta": meta, "commands": self.c}, indent=1) + "\n")


def sample_spline(P, n=40):
    """Centripetal Catmull-Rom through P (estimate of the kernel's interpolating spline)."""
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-2])
    return np.array(out)


def min_radius(s):
    r = []
    for i in range(1, len(s) - 1):
        a, b, c = s[i - 1], s[i], s[i + 1]
        ab, bc, ca = np.linalg.norm(b - a), np.linalg.norm(c - b), np.linalg.norm(a - c)
        area = np.linalg.norm(np.cross(b - a, c - a)) / 2
        if area > 1e-9:
            r.append(ab * bc * ca / (4 * area))
    return min(r) if r else float('inf')


def cyl(H, phi_deg, r, u, sy):
    """Point on a cylinder about the hip (pitch) axis: angle from +X toward +Z, u = outboard offset."""
    p = math.radians(phi_deg)
    return [H[0] + r * math.cos(p), H[1] + sy * u, r * math.sin(p)]


body = Part()
def _xf_car(leg):
    sx, sy = LEGS[leg]; H = np.array([sx * HIP_X, sy * ROLL_Y, 0.0]); R = ROT[leg]
    return lambda p: R.T @ (np.asarray(p, float) - H)


def _xf_thi(leg):
    sx, sy = LEGS[leg]; H = np.array([sx * HIP_X, sy * ROLL_Y, 0.0])
    return lambda p: np.asarray(p, float) - H


loops = {leg: {"carrier": Part(_xf_car(leg)), "thigh": Part(_xf_thi(leg))} for leg in LEGS}
ko = Part()
GEO = {}

# ---------------- breakout plug rows (option B: upright in the -Y bay, components toward -Y)
BRK_Y = -77.0          # mated XT30 plug centre (board face Y -72, plug 10 deep)
ROW = {"FL": ("bot", 1), "RL": ("bot", -1), "FR": ("top", 1), "RR": ("top", -1)}

for leg, (sx, sy) in LEGS.items():
    H = np.array([sx * HIP_X, sy * ROLL_Y, 0.0])
    row, xs = ROW[leg]
    X = lambda x: sx * x
    Yb = lambda y: sy * y
    # ---- trunk: breakout -> bay end -> corridor -> split S near the roll motor back
    if row == "bot":
        start = [[xs * 35.25, BRK_Y, -60], [xs * 35.25, BRK_Y, -73], [X(84), BRK_Y, -73], [X(96), -66, -60], [X(100), -60, -47]]
    else:
        start = [[xs * 35.25, BRK_Y, 29], [xs * 35.25, BRK_Y, 41], [xs * 35.25, -50, 41], [X(62), -49, 41], [X(66), -49, -30], [X(100), -46, -44]]
    if sy > 0:   # cross under the roll-motor gap to the +Y corridor (|Y| < 28.8 is open between the motors)
        cross = [[X(102), -40, -43], [X(102), 40, -43]]
    else:
        cross = [[X(110), -40, -43]]
    S = [X(122), Yb(40), -42]
    body.polyline(f"{leg}_Trunk", start + cross + [S], D_TRUNK, R_PWR,
                  "roll, hip and knee 14 AWG pairs plus the logic CAN cable, breakout plug row to the roll motor")
    # ---- roll motor ports (r 42 tip, 104 axial) : lower port receives the Y harness
    lower_out = sx * sy > 0       # FL, RR: outboard-down; FR, RL: inboard-down
    ang_low = -45 if lower_out else -135   # angle in the (outboard, up) plane
    ang_up = 135 if lower_out else 45

    def roll_pt(ang, r):
        a = math.radians(ang)
        return [X(104), sy * (ROLL_Y + r * math.cos(a)), r * math.sin(a)]

    tip_low, out_low = roll_pt(ang_low, 42), roll_pt(ang_low, 54)
    if lower_out:
        feed = [S, [X(116), Yb(72), -50], [X(104), Yb(112), -52], out_low, tip_low]
    else:
        feed = [S, [X(104), Yb(22), -54], out_low, tip_low]
    body.polyline(f"{leg}_RollFeed", feed, D_PAIRCAN, R_PWR_of(D_PAIRCAN), "roll power pair + logic CAN (Y harness) into the roll motor lower port")
    tip_up, out_up = roll_pt(ang_up, 42), roll_pt(ang_up, 54)
    G = [X(148), Yb(42), -41]
    GEO[leg] = dict(H=H, G=G, S=S)
    body.polyline(f"{leg}_GateRun", [S, [X(134), Yb(42), -41], G], D_ROLLX, R_PWR_of(D_ROLLX),
                  "hip + knee pairs (+ CAN link on FR/RL) to the end-frame bottom gate exit", crossings="end frame bottom gate")
    if lower_out:   # FL, RR: CAN link from the inboard-up port through the top-gate relief (Fusion route)
        link = [tip_up, out_up, [X(104), Yb(22), 30], [X(106), Yb(22), -30], [X(124), Yb(40), -46], [X(134), Yb(42), -44]]
        body.polyline(f"{leg}_RollLink", link, D_CAN, R_CAN, "CAN link roll -> hip, down the inboard side of the roll motor to the bottom gate")
    else:           # FR, RL: CAN link from the outboard-up port, down the outboard side, joins the gate run
        link = [tip_up, out_up, [X(104), Yb(110), 10], [X(106), Yb(110), -50], [X(118), Yb(60), -50], [X(134), Yb(44), -46]]
        body.polyline(f"{leg}_RollLink", link, D_CAN, R_CAN, "CAN link roll -> hip, outboard of the roll motor to the bottom gate")

    # ---------------- moving pieces (defined in body frame at zero pose, stored in group frames)
    car, thi = loops[leg]["carrier"], loops[leg]["thigh"]
    R = ROT[leg]
    C1 = [X(183), Yb(26), -38.9]                     # clamp at the body-facing lower window
    GEO[leg]["C1"] = C1
    # roll loop: free span gate exit -> carrier clamp, sagging below the roll housing
    def sized(A, B, base_mid, sag_dir, sy_):
        """mid points pushed along sag_dir until the spline length is 1.12 x the largest chord over roll +-62 + 5 mm"""
        A_, B_ = np.array(A, float), np.array(B, float)
        axis = np.array([0, sy_ * ROLL_Y, 0])
        ch = []
        for th in range(-62, 63, 2):
            t = math.radians(th)
            Rx = np.array([[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]])
            ch.append(np.linalg.norm(axis + Rx @ (B_ - axis) - A_))
        need = 1.12 * max(ch) + 5
        for sag in np.arange(0, 80, 0.5):
            pts = [A] + [list(np.array(m) + sag * np.array(sag_dir)) for m in base_mid] + [B]
            L = float(np.sum(np.linalg.norm(np.diff(np.array(pts, float), axis=0), axis=1))) - 6   # fillets shorten ~6 mm
            if L >= need:
                break
        LOOPSIZE[f"{leg}"] = LOOPSIZE.get(leg, []) + [dict(chord_min=round(min(ch), 1), chord_max=round(max(ch), 1), length=round(L, 1), sag=float(sag))]
        return pts
    car.polyline(f"{leg}_RollLoop", sized(G, C1, [[X(154), Yb(42), -41], [X(158), Yb(40), -46], [X(176), Yb(30), -46], [X(180), Yb(27), -41]], [0, 0, -1], sy), D_ROLLX, 15.0,
               "free roll-crossing loop at roll 0 (carried rigidly by the carrier in the sweep)", crossings="roll", moving=True)
    hip_up = sx * sy > 0          # FL, RR: hip feed port faces the body and points up
    hp_tip = [X(HIP_X - 29.7), Yb(29), 29.7 if hip_up else -29.7]
    hp_out = [X(HIP_X - 36.8), Yb(29), 36.8 if hip_up else -36.8]
    if hip_up:
        hipfeed = [C1, [X(184), Yb(10), -16], [X(184), Yb(10), 12], [X(186), Yb(22), 44], hp_out, hp_tip]
    else:
        hipfeed = [C1, hp_out, hp_tip]
    car.polyline(f"{leg}_HipFeed", hipfeed, D_PAIRCAN, R_PWR_of(D_PAIRCAN),
                 "hip power pair (+ CAN) on the carrier to the hip motor's body-facing port", moving=True)
    # pitch crossing: knee pair + hip->knee CAN from the hip motor's away port (no carrier window there: requested)
    away_phi = {"FL": 315, "FR": 45, "RL": 135, "RR": 225}[leg]
    port_phi = {"FL": 300, "FR": 120, "RL": 120, "RR": 300}[leg]
    d = {"FL": 1, "FR": -1, "RL": 1, "RR": -1}[leg]
    # turn point chosen 70 deg past both ends for the working hip range
    phi_U = (away_phi + d * 70) if d * (away_phi - port_phi) > 0 else (port_phi + d * 70)
    r = float(os.environ.get("PR", 49.0)); UU = float(os.environ.get("PU", 27.0))
    a_tip = cyl(H, away_phi, 40, -39, sy)
    a_out = cyl(H, away_phi, r, -39, sy)
    kneerun = [C1, [H[0] - sx * 10, Yb(20), -50], cyl(H, 270, 54, -27, sy)] if away_phi in (315, 225) else \
              [C1, [H[0] - sx * 10, Yb(20), -54], [H[0] + sx * 58, Yb(30), -8], cyl(H, away_phi - d * 10, r, -27, sy)]
    car.polyline(f"{leg}_KneeRunCarrier", kneerun, D_PAIR, R_PWR_of(D_PAIR), "knee power pair along the carrier underside to the pitch loop", moving=True)
    car.polyline(f"{leg}_KneeLinkStub", [a_tip, a_out, cyl(H, away_phi, r, -27, sy)], D_CAN, R_CAN,
                 "hip -> knee CAN from the away port (needs a carrier window)", moving=True)
    steps = 16
    cs = [cyl(H, away_phi - d * 10 + (phi_U - away_phi + d * 10) * k / steps, r, -UU, sy) for k in range(steps + 1)]
    # U turn (radius 27 in the developed surface): centre at phi_U, u 0
    ut = []
    for k in range(1, 12):
        a = -math.pi / 2 + math.pi * k / 12
        ut.append(cyl(H, phi_U + d * math.degrees(UU * math.cos(a) / r), r, UU * math.sin(a), sy))
    car.spline(f"{leg}_PitchLoopCarrier", cs + ut[:6], D_PAIRCAN, R_LOOP,
               "pitch rolling loop, carrier strand and half the U turn (u -27 -> 0)", crossings="hip pitch", moving=True)
    ts = [cyl(H, phi_U + (port_phi - phi_U) * k / steps, r - 5 * max(0, (k - 10) / 6), UU - 7 * max(0, (k - 10) / 6), sy)
          for k in range(steps + 1)]
    thi.spline(f"{leg}_PitchLoopThigh", ut[5:] + ts, D_PAIRCAN, R_LOOP,
               "pitch rolling loop, U turn (u 0 -> +27) and thigh strand into the thigh cable port", crossings="hip pitch", moving=True)
    GEO[leg].update(phi_U=phi_U, away_phi=away_phi, port_phi=port_phi, d=d)

# ---------------- logic CAN trunk (4 cables, 4 mm each) : logic E-edge headers -> deck hole -> slot
body.polyline("CAN_Logic", [[-21, 42, 84], [-21, 42, 66], [-4, 20, 62], [-4, -38, 62], [84, -38, 62], [86, -49, 46], [86, -49, 6]], 9.2, R_CAN + 2.6,
              "four CAN cables from J_CAN_BUS_1..4 (logic E edge) under the core rear edge to deck hole H1 (-4, -50)",
              crossings="deck hole H1")
body.polyline("CAN_Front", [[86, -49, 6], [86, -49, -30], [100, -52, -44]], 6.0, R_CAN + 1,
              "FL + FR CAN along the receiver/bracket slot, down the bay end, joins the front trunks")
body.polyline("CAN_Rear", [[86, -49, 6], [60, -49, 4], [-88, -49, 4], [-88, -50, -30], [-100, -52, -44]], 6.0, R_CAN + 1,
              "RL + RR CAN along the slot to the rear trunks")
# ---------------- battery: pack receiver lead exits (X +-51, Y -39, under the deck) -> deck hole H2 -> core posts
for i, xp in enumerate((51, -51)):
    post = (55, 10)[i]
    if i == 0:
        pts = [[xp, -39, 44], [xp, -49, 34], [xp, -49, 10], [82, -49, 8], [82, -47, 72], [81, -10, 75], [81, 36, 75], [post, 50, 75], [post, 56, 80]]
    else:
        pts = [[xp, -39, 44], [xp, -49, 34], [xp, -49, 0], [88, -49, 0], [88, -47, 60], [81, -10, 61], [81, 36, 61], [34, 46, 61], [post, 50, 66], [post, 54, 80]]
    body.polyline(f"Battery_Pack{i + 1}", pts, D_BATT, R_BAT,
                  "one pack's 8 AWG pair (two 6.5 OD wires) from the receiver lead exit, down the slot behind the breakout, up through deck slot H2 to the core battery posts (from below)",
                  crossings="deck slot H2")
# ---------------- breakout link cable (D54 cable option): breakout W end -> deck hole H2 -> core P_OUT pads (ASSUMED under the core)
body.polyline("BreakoutLink", [[-90, -77, -10], [-90, -52, -6], [40, -52, -6], [80, -52, -4], [80, -50, 60], [60, -40, 72], [40, -40, 76]], D_LINK, R_BAT,
              "3 x 8 AWG twisted link (plus, two grounds), breakout link pads -> core P_OUT pads; must stay <= 500 mm",
              crossings="bay bracket web window, deck hole H2")

# ---------------- keep-outs (static): roll loop sweep envelope and pitch band, at zero pose
for leg, (sx, sy) in LEGS.items():
    g = GEO[leg]
    H, G, C1 = g["H"], np.array(g["G"]), np.array(g["C1"])
    for k, th in enumerate((-3, 22, 47)):            # roll working range (kit, outward +)
        a = math.radians(th * sy)
        Rx = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
        axis = np.array([0, sy * ROLL_Y, 0])
        Ck = axis + Rx @ (C1 - axis)
        mid = (G + Ck) / 2 + np.array([0, 0, -12])
        ko.spline(f"KO_{leg}_Roll{k}", [list(G), list(mid), list(Ck)], 14.0, R_LOOP,
                  f"roll loop envelope at roll {th} (14 mm = cable 10 + 2 x 2 sway)", crossings="roll", moving=True)

body.finish(OUT / "body_unused.json", {
    "mirror_y": False,
    "material": "envelope only: light plastic stand-in, density 1.0 (not the cable mass), colour #2b2b2b",
    "process": "purchased wire and cable; envelopes for clearance only, nothing is made",
    "setups": "none (purchased / reference)",
    "notes": [
        "Generated by scratch/harness/gen_harness.py. Body frame. Body-fixed runs only: the moving roll and pitch loops are leg-frame pieces in scratch/harness/loops/ and are inserted into private group designs for the sweep.",
        "Assumes the breakout of option B (upright in the -Y bay, plug rows at Z 24 and -45, X +-11.75/35.25/58.75, plug centre Y -77) and one deck slot H2 (X 76..96, Y -57..-41) for the four CAN cables, both battery pairs and the breakout link (outside the breakout's top plug zone X -72..72).",
        "Bend radii: 14 AWG R27 fixed (UL3135 as cited by the Fusion review; D41 5 x OD = 18), CAN R20, 8 AWG R33; corners that cannot take the radius are filleted smaller and listed in scratch/harness/runs.json.",
    ]})
for leg in LEGS:
    for grp in ("carrier", "thigh"):
        loops[leg][grp].finish(OUT / "loops" / f"{leg}_{grp}.json", {"frame": f"{grp} group frame of {leg}"})
ko.finish(OUT / "harness_ko.json", {"frame": "body, zero pose", "mirror_y": False, "material": "keep-out",
                                    "process": "none", "setups": "none", "notes": ["static keep-outs, private"]})
(OUT / "runs.json").write_text(json.dumps(RUNS, indent=1))
(OUT / "loopsize.json").write_text(json.dumps(LOOPSIZE, indent=1))
print(json.dumps(LOOPSIZE))
(OUT / "geo.json").write_text(json.dumps({k: {kk: (vv.tolist() if isinstance(vv, np.ndarray) else vv) for kk, vv in v.items()} for k, v in GEO.items()}, indent=1))
for r in RUNS:
    flag = "" if r["r_min"] >= r["r_req"] - 0.05 else f"  << R{r['r_min']} < R{r['r_req']}"
    print(f"{r['name']:34s} d{r['d']:5.1f} L{r['length_mm']:7.1f} rmin{r['r_min']:7.1f}{flag}")
