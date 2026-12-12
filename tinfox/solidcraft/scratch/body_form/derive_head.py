"""Derive the head values (camera lens X bounds from the legs, the view and the fold reserve) over the full roll range +-62.

Head master profile (side view): crown rises from the hood crown Z 112 to the lidar seat Z 121.29 through the revolved
collar; the face is one half-round of R = (seat - chin)/2 from the seat crown to the chin floor, so the camera axis
(pitched 19 deg down) meets the face where its normal points along the axis. The lens sits wall + 1 mm behind the face.
Bounds on the lens X (each a physical condition, solved by bisection):
  legs:  the 100 x 30 x 30 camera reserve (Y +-60) keeps guard + wall from every leg over the variant's roll window;
  view:  no standing leg inside the 87 x 58 deg depth field;
  fold:  the reserve's underside stays wall + 1 mm over the nose floor (roll-fold reserve top 73.7 + 7) behind the chin.
Chest: the largest X to which the full torso section (half width 100) clears the map, and the head half width."""
import numpy as np, json, math
from common import *
from sweptdist2 import swept
T = math.radians(19); n = np.array([math.cos(T), 0, -math.sin(T)]); u = np.array([math.sin(T), 0, math.cos(T)])
ZS, WALL, GUARD, ZNF, XF, TW = 121.29, 3.4, 5.25, 81., 211.7 + 7., 2.4
# the head top is the lidar seat; the reserve's top-rear edge sits wall + 1 mm under it (highest the box can go)
zL = ZS - WALL - 15 * math.cos(T) - 30 * math.sin(T)
def lens(x): return np.array([x, 0, zL])
A_, B_, Y_ = np.meshgrid(np.linspace(0, 1, 7), np.linspace(-1, 1, 7), np.linspace(-60, 60, 25), indexing='ij')
def box(x):
    P = lens(x)[None] - A_.reshape(-1, 1) * 30 * n + B_.reshape(-1, 1) * 15 * u; P[:, 1] = Y_.reshape(-1); return P
kin, meshes = kinematics(); lab, q = next(poses(kin)); D = kin.deltas(q); L = []
for nm, (o, V, F) in meshes.items():
    if kin.occ[o][:2] in ('FL', 'FR'):
        M = D[o]; Q = V @ M[:3, :3].T + M[:3, 3]; Q[:, 1] += np.sign(Q[:, 1].mean()) * 10; L.append(Q)
L = np.vstack(L)
def view_ok(x, h=math.radians(43.5), v=math.radians(29)):
    w = L - lens(x); f = w @ n
    return not ((f > 0) & (np.abs(w[:, 1]) <= f * math.tan(h)) & (np.abs(w @ u) <= f * math.tan(v))).any()
def fold_ok(x):   # reserve underside wall + 1 mm over the nose floor (fold reserve top 73.7 + 7) while over the fold lane
    P = box(x); P = P[P[:, 0] <= XF]
    return (P[:, 2] >= ZNF - 0.3 + WALL - 1e-6).all() if len(P) else True
def bound(ok, lo=150., hi=340.):
    while hi - lo > 0.25:
        m = (lo + hi) / 2; lo, hi = (lo, m) if ok(m) else (m, hi)
    return hi
out = dict(lens_z=round(zL, 2), view=bound(view_ok), fold=bound(fold_ok))
for name, fold in (('A', (-62., 62.)),):
    legs = bound(lambda x: swept(box(x), ry=78., legs=('FL', 'FR'), fold=fold).min() >= GUARD + WALL)
    xl = max(legs, out['view'], out['fold'])
    yh = 60 + WALL + 10.
    # head start: first X from which the vertical head section side (|Y| = yh, Z 70..seat) keeps the guard
    zs_ = np.arange(70., ZS + .1, 3.); xs_ = np.arange(196., 300., 2.)
    P = np.array([[x, yh, z] for x in xs_ for z in zs_]); d = swept(P, 78., ('FL', 'FR'), fold=fold).reshape(len(xs_), len(zs_)).min(1)
    ok = d >= GUARD; first = next((float(x) for k, x in enumerate(xs_) if ok[k:].all()), None)
    out[name] = dict(lens_legs=legs, lens_x=xl, head_half=yh, head_fits_from=[first] if first else [], face={})
    print(name, out[name], flush=True)
print(out); json.dump(dict(json.load(open('derive_head.json')), **out, view=out['view'], fold=out['fold'], lens_z=out['lens_z']) if False else out, open('derive_head.json', 'w'), indent=1)
