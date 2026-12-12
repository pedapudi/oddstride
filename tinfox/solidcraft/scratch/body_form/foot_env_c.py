"""Sphinx front-leg cloud near the nose shoulder: for a cheek facet with normal n = (-sin b, cos a cos b, sin a cos b)
(outward-up, tilted forward by b) the facet offset is min(n.p) - guard over the leg points; report where the facet
plane meets the nose shoulder line (Y = side(Z), Z = crown - R1) so the facet's rear end is known."""
import numpy as np, trimesh, math
from common import *
kin, meshes = kinematics()
P = []
for l, q in (('FL', (40, -90, -154)),):
    D = kin.deltas({l: kin.sc_values(l, q)})
    for nm, (o, V, F) in meshes.items():
        if not kin.occ[o].startswith(l + '_'): continue
        M = D[o].copy(); M[1, 3] += 10
        m = trimesh.Trimesh(V @ M[:3, :3].T + M[:3, 3], F, process=False); S, _ = trimesh.sample.sample_surface_even(m, 20000)
        P.append(np.vstack([S, m.vertices]))
P = np.vstack(P); P = P[(P[:, 2] > 60) & (P[:, 0] > 150)]
print('leg points above Z 60: X %.1f..%.1f  Y %.1f..%.1f  Z %.1f..%.1f' % (*P[:, 0].min(0).ravel(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max(), P[:, 2].min(), P[:, 2].max()))
for xs in range(200, 281, 10):
    Q = P[(P[:, 0] > xs - 5) & (P[:, 0] < xs + 5)]
    if len(Q): print(xs, 'min Y %.1f at Z %.1f; min Y for Z>90: %s' % (Q[:, 1].min(), Q[np.argmin(Q[:, 1]), 2], round(float(Q[Q[:, 2] > 90][:, 1].min()), 1) if (Q[:, 2] > 90).any() else '-'))
G = 5.25 + 0.75
for a in (30, 45, 60):
    for b in (0, 10, 20):
        A, B = math.radians(a), math.radians(b)
        n = np.array([-math.sin(B), math.cos(A) * math.cos(B), math.sin(A) * math.cos(B)]); c = (P @ n).min() - G
        # shoulder line: side 54 + (z - 60) tan 28 at z = 112 - 5 (R1 centre level approx) -> point (x, 54 + 47 tan28, 107)
        ys, zs = 54 + 47 * math.tan(math.radians(28)), 107.
        x_end = (n[1] * ys + n[2] * zs - c) / math.sin(B) if b else float('nan')
        print('a %d b %d: offset %.1f; facet reaches the shoulder for X > %.1f' % (a, b, c, x_end))
