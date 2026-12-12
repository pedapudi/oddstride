"""Leg occupancy for the body form.
W: body-frame voxels (2 mm) touched by any moving leg part over standing, both tucks and the 698 poses.
P_<leg>: front-leg occupancy in its own carrier (roll) frame, polar about the roll axis
(s = |X| along the axis, alpha from outboard toward +Z, r), so the body-frame reach under roll
is that set rotated through the roll range. Parts that roll rigidly (carrier) are included."""
import numpy as np
from common import *

kin, meshes = kinematics()
rng = np.random.default_rng(1)
def samples(V, F, dens=0.6):
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    n = rng.poisson(area * dens)
    idx = np.repeat(np.arange(len(F)), n)
    u, v = rng.random(len(idx)), rng.random(len(idx)); m = u + v > 1; u[m], v[m] = 1 - u[m], 1 - v[m]
    P = a[idx] + u[:, None] * (b - a)[idx] + v[:, None] * (c - a)[idx]
    return np.vstack([V, P]).astype(np.float32)
groups = {}
for n, (o, V, F) in meshes.items():
    groups.setdefault(o, []).append(samples(V, F))
groups = {o: np.vstack(p) for o, p in groups.items()}
print('points', sum(len(p) for p in groups.values()), flush=True)
X0, Y0, Z0, H = -340., -200., -110., 2.
shape = (340, 200, 150)
W = np.zeros(shape, bool)
def mark(P):
    i = ((P - (X0, Y0, Z0)) / H).astype(int)
    k = ((i >= 0) & (i < shape)).all(1); i = i[k]
    W[i[:, 0], i[:, 1], i[:, 2]] = True
# polar carrier-frame maps for the two front legs: s 0..260, alpha -180..180 (2 deg), r 0..160
PS = (130, 180, 80)
P = {l: np.zeros(PS, bool) for l in ('FL', 'FR')}
carrier = {kin.occ[o].split('_')[0]: o for o in kin.occ if kin.occ[o].endswith('_carrier:1')}
def polar(Pc, leg):
    sy = 1 if leg == 'FL' else -1
    s = Pc[:, 0]; u = sy * Pc[:, 1] - 68; v = Pc[:, 2]
    r = np.hypot(u, v); a = np.degrees(np.arctan2(v, u))
    i = np.stack([s / 2, (a + 180) / 2, r / 2], 1).astype(int)
    k = ((i >= 0) & (i < PS)).all(1) & (s >= 0); i = i[k]
    P[leg][i[:, 0], i[:, 1], i[:, 2]] = True
labels = []
for lab, q in poses(kin):
    D = kin.deltas(q)
    for o, pts in groups.items():
        T = D[o]; Q = pts @ T[:3, :3].T.astype(np.float32) + T[:3, 3].astype(np.float32)
        mark(Q)
        leg = kin.occ[o][:2]
        if leg in P:
            Tc = D[carrier[leg]]
            Pc = (Q - Tc[:3, 3]) @ Tc[:3, :3]   # into the carrier frame (installed coordinates)
            polar(Pc, leg)
    labels.append(lab)
np.savez_compressed(HERE / 'envelope.npz', W=W, origin=(X0, Y0, Z0), h=H, PFL=P['FL'], PFR=P['FR'])
print('done', len(labels))
