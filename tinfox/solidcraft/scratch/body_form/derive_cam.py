"""Camera face ahead of the front limbs: for each lens height, the smallest lens X allowed by
  legs:  the 100x30x30 (+20 USB) reserve keeps guard 5.25 + wall 3.4 from FL/FR over every motion-set posture at
         continuous roll -45..+60 (sweptdist2, roll_y 78);
  lane:  the reserve keeps 2 mm moving clearance + 1 mm air + 2.4 wall from the inboard R70 harness fold
         (lanes X 185 / 211.7 + carrier rib, cable 7.22, arc alpha 111-178 deg about each roll axis);
  view:  no standing front-leg point inside the 87 x 58 deg depth field;
  sphinx: roll 40, hip -90, knee -154 (thighs forward) keeps the guard;  tuck: hip 80 knee -150 at roll -45..60.
Tilt follows height: the lower 29 deg FOV edge meets the ground 340 mm ahead (ground Z -297.4 standing)."""
import numpy as np, json, math, sys
from common import *
from sweptdist2 import swept
GUARD, WALL, GZ = 5.25, 3.4, -297.4
kin, meshes = kinematics()
def legs_at(q):
    D = kin.deltas(q); L = []
    for nm, (o, V, F) in meshes.items():
        if kin.occ[o][:2] in ('FL', 'FR'):
            M = D[o]; Q = V @ M[:3, :3].T + M[:3, 3]; Q[:, 1] += np.sign(Q[:, 1].mean()) * 10; L.append(Q)
    return np.vstack(L)
lab, q0 = next(poses(kin)); STAND = legs_at(q0)
def pose(roll, hip, knee):
    return {l: kin.sc_values(l, (roll, hip, knee)) for l in kin.legs}
def tilt(zL): return math.atan((zL - GZ) / 340.) - math.radians(29)
import os
CW, CH, CD = (float(os.environ.get(k, d)) for k, d in (('CAM_W', '60'), ('CAM_H', '15'), ('CAM_D', '30')))   # reserve half width, half height, depth
A_, B_, Y_ = np.meshgrid(np.linspace(0, 1, 7), np.linspace(-1, 1, 7), np.linspace(-CW, CW, 25), indexing='ij')
def frame(zL):
    T = tilt(zL); return np.array([math.cos(T), 0, -math.sin(T)]), np.array([math.sin(T), 0, math.cos(T)])
def box(x, zL):
    n, u = frame(zL); P = np.array([x, 0, zL])[None] - A_.reshape(-1, 1) * CD * n + B_.reshape(-1, 1) * CH * u
    P[:, 1] = Y_.reshape(-1); return P
def lane_d(P):
    d = np.full(len(P), np.inf)
    for sy in (1, -1):
        dy, dz = sy * P[:, 1] - 78., P[:, 2]
        r = np.hypot(dy, dz); a = np.degrees(np.arctan2(-dy, dz)) + 90.          # alpha: 90 up, 180 inboard
        ac = np.clip(a, 111, 178); ar = np.radians(ac - 90)
        cy, cz = -70 * np.sin(ar), 70 * np.cos(ar)
        dr = np.hypot(dy - cy, dz - cz) - 3.61                                    # to the cable centre arc
        dx = np.maximum(0, np.maximum(181.4 - P[:, 0], P[:, 0] - 215.3))
        d = np.minimum(d, np.hypot(np.maximum(dr, 0) * (dx == 0) + 0, dx) if False else np.where(dx > 0, np.hypot(dx, np.maximum(dr, 0)), np.maximum(dr, 0)))
    return d
def view_ok(x, zL, L=STAND, h=math.radians(43.5), v=math.radians(29)):
    n, u = frame(zL); w = L - np.array([x, 0, zL]); f = w @ n
    return not ((f > 0) & (np.abs(w[:, 1]) <= f * math.tan(h)) & (np.abs(w @ u) <= f * math.tan(v))).any()
STAT = {}
for nm, r, h, k in (('sphinx', 40, -90, -154), ('tuck-45', -45, 80, -150), ('tuck60', 60, 80, -150)):
    STAT[nm] = legs_at(pose(r, h, k))
from scipy.spatial import cKDTree
TREES = {k: cKDTree(v) for k, v in STAT.items()}
def bound(ok, lo=150., hi=420.):
    if not ok(hi): return None
    while hi - lo > 0.5:
        m = (lo + hi) / 2; lo, hi = (lo, m) if ok(m) else (m, hi)
    return round(hi, 1)
if __name__ == '__main__':
    out = []
    for zL in [float(z) for z in sys.argv[1:]] or [-40, -20, 0, 20, 40, 60, 80, 94]:
        row = dict(zL=zL, tilt=round(math.degrees(tilt(zL)), 1))
        row['legs'] = bound(lambda x: swept(box(x, zL), 78., ('FL', 'FR'), fold=(-45, 60), full=(-45, 60), step=1.5).min() >= GUARD + WALL)
        row['lane'] = bound(lambda x: lane_d(box(x, zL)).min() >= 2 + 1 + 2.4)
        row['view'] = bound(lambda x: view_ok(x, zL))
        x = max(v for k, v in row.items() if k not in ('zL', 'tilt') and v is not None)
        st = lambda x: {k: round(float(t.query(box(x, zL))[0].min()), 1) for k, t in TREES.items()}
        while min(st(x).values()) < GUARD + WALL and x < 420: x += 1.0
        row['static_at'] = st(x); row['lens_x'] = x
        print(row, flush=True); out.append(row)
    json.dump(out, open(os.environ.get('CAM_OUT', 'derive_cam.json'), 'w'), indent=1)
