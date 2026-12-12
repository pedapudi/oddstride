"""Minimum nose length: the camera face X (at the crown edge, Z 112) such that
 (a) the camera reserve (100 x 30 x 30 + 20 mm USB end, pitched 19 deg) keeps 5.25 mm from every leg over
     continuous roll +-62 at all 701 postures, and
 (b) no standing leg point lies inside the 87 x 58 deg depth field (legs out of view standing).
Both are monotone in X, so each bound is found by bisection on its own physical condition."""
import numpy as np
from common import *
from sweptdist import swept
T, ZC, ZCAM, WALL = np.radians(19), 112., 84., 3.4
n = np.array([np.cos(T), 0, -np.sin(T)]); u = np.array([np.sin(T), 0, np.cos(T)])
def lens(xn):
    xf = xn - (ZC - ZCAM) * np.tan(T); return np.array([xf, 0, ZCAM]) - WALL * n
A, B, Y = np.meshgrid(np.linspace(0, 1, 7), np.linspace(-1, 1, 7), np.linspace(-60, 60, 25), indexing='ij')
def box(xn):
    c = lens(xn); P = c[None] - A.reshape(-1, 1) * 30 * n + B.reshape(-1, 1) * 15 * u
    P[:, 1] = Y.reshape(-1); return P
def box_ok(xn): return swept(box(xn), ry=78., legs=("FL", "FR")).min() >= 5.25 + WALL
kin, meshes = kinematics(); lab, q = next(poses(kin)); D = kin.deltas(q)
L = []
for nm, (o, V, F) in meshes.items():
    if kin.occ[o][:2] in ('FL', 'FR'):
        Tm = D[o]; Q = V @ Tm[:3, :3].T + Tm[:3, 3]; Q[:, 1] += np.sign(Q[:, 1].mean()) * 10; L.append(Q)
L = np.vstack(L)
def fov_ok(xn, h=np.radians(43.5), v=np.radians(29)):
    w = L - lens(xn); f = w @ n
    inside = (f > 0) & (np.abs(w[:, 1]) <= f * np.tan(h)) & (np.abs(w @ u) <= f * np.tan(v))
    return not inside.any()
def bound(ok, lo=200., hi=340.):
    assert ok(hi), 'no feasible X below %g' % hi
    while hi - lo > 0.25:
        m = (lo + hi) / 2; lo, hi = (lo, m) if ok(m) else (m, hi)
    return hi
xb, xv = bound(box_ok), bound(fov_ok)
print('camera reserve clear of legs: crown-edge X >= %.1f' % xb)
print('standing legs out of depth field: crown-edge X >= %.1f' % xv)
print('lens X at these:', lens(xb)[0].round(1), lens(xv)[0].round(1))
