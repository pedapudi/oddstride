"""C1 side seat beside the front-right roll actuator (FR = -Y: INTERFACES body frame has +Y left; cloud2.py sy = -1
for 'R'). The L2 option now lives in the head, so the side seat is sized for the C1 only (lidars.json).

1. Seat: the C1 base (55.6 square x 23.1, rotor 50 x 18.2, total 41.3) sits on the deck top (Z 52.425) at the
   front-right corner of the peripheral bay. Its outboard face goes to the leg-free limit of the FR union sweep
   (guard 5.25) over the C1's own X and Z span, less 1 mm; its front face 3 mm behind the end frame's outer face line.
2. Clearance: union swept distance (RS02 + RS06, roll -45..60) for FR at points on the C1 envelope.
3. Occlusion: rays in the optical plane (seat + 29.8) every 1 deg against the packs, the peripheral bay shell, the
   neck and head (fixed export boxes), and the four legs at roll 0 over every posture (the union clouds at rho 0,
   which include standing; conservative). Repeated for seat heights 0..60 mm above the deck: the height trade.
"""
import json, math, sys
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
sys.path.insert(0, '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v7')
from uswept import swept, _C

LJ = json.loads((HERE.parent.parent / 'lidars.json').read_text())['models']['C1']
BASE, BH, ROT_D, HT, OPT = LJ['base']['size'], LJ['base']['height'], LJ['rotor']['d'], LJ['height'], LJ['optical']['z']
DECK_TOP = 52.425
BAY_TOP = DECK_TOP + 44.1          # bay hat top (layout round 2: set by pdn2 hung under the hat, 44.1 mm)


def free_y(x0, x1, z0, z1):
    """Leg-free |Y| over the box (FR, guard 5.25) from a direct swept query on a 2 mm grid."""
    Y = np.arange(30., 100., 1.0); X = np.arange(x0, x1 + .1, 4.); Z = np.arange(z0, z1 + .1, 4.)
    P = np.stack(np.meshgrid(X, -Y, Z, indexing='ij'), -1).reshape(-1, 3)
    D = swept(P, legs=('FR',)).reshape(len(X), len(Y), len(Z))
    ok = (D >= 5.25).all(axis=(0, 2))
    return float(Y[np.argmin(ok)] if not ok.all() else Y[-1])


def seat(h):
    z0 = DECK_TOP + h
    xf = 145.45 - 3.0                                 # front face: end-frame outer face line less 3
    xc = xf - BASE / 2
    fy = free_y(xc - BASE / 2, xf, z0, z0 + HT)
    yc = -(fy - 1.0 - BASE / 2)
    # one correction: the grid query above is coarse; the envelope check below finds the true closest approach. Move
    # inboard by the remaining deficit (the sweep distance grows about 1:1 with inboard motion at the closest point).
    d = env_min(xc, yc, z0)
    if d < 5.25: yc += 5.25 - d + 0.1
    if h >= BAY_TOP - DECK_TOP - 1e-6:
        # on the hat top: keep the C1 base on the hat plate (hat edge |Y| 72 over the C1's X span, layout FENCE + 2 mm)
        yc = max(yc, -(72.0 - BASE / 2))
    return dict(h=h, x=xc, y=yc, z0=z0, free_y=fy, optical_z=z0 + OPT)


def env_min(xc, yc, z0):
    X = np.linspace(xc - BASE / 2, xc + BASE / 2, 7); Y = np.linspace(yc - BASE / 2, yc + BASE / 2, 7)
    Z = np.linspace(z0, z0 + HT, 5)
    P = np.stack(np.meshgrid(X, Y, Z, indexing='ij'), -1).reshape(-1, 3)
    return float(swept(P, legs=('FR',)).min())


def occluders(zp, pose_pts):
    """Obstacles crossing the plane Z = zp, as 2D point sets (X, Y)."""
    out = {}
    def rect(n, x0, x1, y0, y1, z0, z1):
        if z0 <= zp <= z1:
            xs = np.linspace(x0, x1, 60); ys = np.linspace(y0, y1, 60)
            out[n] = np.r_[np.c_[xs, np.full(60, y0)], np.c_[xs, np.full(60, y1)], np.c_[np.full(60, x0), ys], np.c_[np.full(60, x1), ys]]
    rect('pack L', -162.6, -28.0, 11, 97.4, 51.9, 140.8); rect('pack R', -162.6, -28.0, -97.4, -11, 51.9, 140.8)
    rect('neck', 231.9, 451.2, -12.7, 12.7, 81.3, 108.7); rect('camera head', 426.3, 470.5, -50.5, 50.5, 49.5, 93.4)
    rect('peripheral bay', -28.0, 145.45, -96.0, 96.0, DECK_TOP, BAY_TOP)
    band = pose_pts[np.abs(pose_pts[:, 2] - zp) < 2.0]
    if len(band): out['legs'] = band[:, :2]
    return out


def blocked(c, obs, rmax=12000.0):
    """Blocked azimuth (deg, 1 deg bins) from centre c by each occluder's angular extent within range."""
    res = {}
    for n, P in obs.items():
        d = P - c[:2]; r = np.hypot(d[:, 0], d[:, 1]); P = d[r < rmax]
        if not len(P): continue
        a = (np.degrees(np.arctan2(P[:, 1], P[:, 0])) + 360) % 360
        bins = np.zeros(360, bool); bins[np.floor(a).astype(int) % 360] = True
        res[n] = bins
    return res


def leg_points():
    """All four legs at roll 0 (every posture in the union clouds), body frame, roll_y 78 (clouds carry y 68)."""
    pts = []
    for n in ('RS02',):
        for leg in ('FL', 'FR', 'RL', 'RR'):
            sy = 1 if leg[1] == 'L' else -1
            for kind in ('open',):
                p = _C[n][f'{leg}_{kind}'][::40].astype(float)
                pts.append(np.c_[p[:, 0], p[:, 1] + sy * 10.0, p[:, 2]])
    return np.vstack(pts)


def main():
    legs = leg_points()
    rows = []
    for h in (0.0, 15.0, 30.0, 44.1, 60.0):
        s = seat(h); c = np.array([s['x'], s['y'], s['optical_z']])
        obs = occluders(s['optical_z'], legs)
        b = blocked(c, obs)
        tot = np.zeros(360, bool)
        for v in b.values(): tot |= v
        # the C1's own clearance check on its envelope (FR leg)
        X = np.linspace(s['x'] - BASE / 2, s['x'] + BASE / 2, 7); Y = np.linspace(s['y'] - BASE / 2, s['y'] + BASE / 2, 7)
        Z = np.linspace(s['z0'], s['z0'] + HT, 5)
        P = np.stack(np.meshgrid(X, Y, Z, indexing='ij'), -1).reshape(-1, 3)
        dmin = float(swept(P, legs=('FR',)).min())
        rows.append(dict(seat=s, min_dist_FR_mm=round(dmin, 2), guard_ok=dmin >= 5.25, blocked_deg=int(tot.sum()),
                         by={k: int(v.sum()) for k, v in b.items()},
                         arcs=arcs(tot)))
        print(json.dumps(rows[-1]))
    (HERE / 'lidar.json').write_text(json.dumps(rows, indent=1))


def arcs(m):
    out, i = [], 0
    idx = np.where(m)[0]
    if not len(idx): return out
    start = prev = idx[0]
    for k in idx[1:]:
        if k != prev + 1: out.append((int(start), int(prev) + 1)); start = k
        prev = k
    out.append((int(start), int(prev) + 1))
    if len(out) > 1 and out[0][0] == 0 and out[-1][1] == 360: out = [(out[-1][0], out[0][1] + 360)] + out[1:-1]
    return out


if __name__ == '__main__':
    main()
