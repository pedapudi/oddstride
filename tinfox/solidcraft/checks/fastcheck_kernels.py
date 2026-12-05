"""Pure mesh kernels for checks/fastcheck.py.

Copied (read-only source, not imported, so nothing under fusion_native/ is touched or loaded) from the
Fusion kit: tinfox/proposals/sculpted/model/fusion_native/kit/checks.py (`_bvh`, `_dist`, `_contacts`,
`_inside`, `overlap_volume`, `_cyl`). fastcheck records the sha256 of that file with every result
(KIT_CHECKS). Changes: overlap_volume takes world arrays instead of a kit Scene; `contains` is the
kit's single-point use of `_inside`; nothing else.
"""
import hashlib
from pathlib import Path
import numpy as np, fcl, trimesh

KIT_CHECKS = Path(__file__).resolve().parents[2] / 'proposals/sculpted/model/fusion_native/kit/checks.py'


def kit_sha256():
    return hashlib.sha256(KIT_CHECKS.read_bytes()).hexdigest() if KIT_CHECKS.exists() else None


def bvh(v, f):
    m = fcl.BVHModel(); m.beginModel(len(v), len(f)); m.addSubModel(np.ascontiguousarray(v, float), np.ascontiguousarray(f, np.int32)); m.endModel()
    return m


_REQ = fcl.DistanceRequest(enable_nearest_points=True)


def dist(o1, o2):
    """(distance >= 0, fcl result with nearest points). 0 means the meshes touch or overlap."""
    r = fcl.DistanceResult(); d = fcl.distance(o1, o2, _REQ, r)
    return max(0.0, d), r


def contacts(o1, o2):
    req = fcl.CollisionRequest(num_max_contacts=400, enable_contact=True); r = fcl.CollisionResult()
    if not fcl.collide(o1, o2, req, r):
        return None
    pts = np.array([c.pos for c in r.contacts]) if r.contacts else np.zeros((1, 3))
    return {'n': len(r.contacts), 'bbox': np.round(np.r_[pts.min(0), pts.max(0)], 2).tolist()}


def collides(o1, o2):
    return fcl.collide(o1, o2, fcl.CollisionRequest(), fcl.CollisionResult()) > 0


def inside(V, F, xs, ys, zs):
    """Boolean grid (nx, ny, nz): grid point strictly inside the closed mesh, by +Z ray parity."""
    nx, ny, nz = len(xs), len(ys), len(zs); h = xs[1] - xs[0] if nx > 1 else 1.0
    t = V[F]; a, b, c = t[:, 0], t[:, 1], t[:, 2]
    det = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
    ok = np.abs(det) > 1e-12; a, b, c, det = a[ok], b[ok], c[ok], det[ok]
    lo = np.minimum(np.minimum(a, b), c); hi = np.maximum(np.maximum(a, b), c)
    i0 = np.clip(np.ceil((lo[:, 0] - xs[0]) / h), 0, nx).astype(int); i1 = np.clip(np.floor((hi[:, 0] - xs[0]) / h), -1, nx - 1).astype(int)
    j0 = np.clip(np.ceil((lo[:, 1] - ys[0]) / h), 0, ny).astype(int); j1 = np.clip(np.floor((hi[:, 1] - ys[0]) / h), -1, ny - 1).astype(int)
    ni = np.maximum(0, i1 - i0 + 1); nj = np.maximum(0, j1 - j0 + 1); cnt = ni * nj
    if cnt.sum() == 0:
        return np.zeros((nx, ny, nz), bool)
    tri = np.repeat(np.arange(len(a)), cnt); off = np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)
    ii = i0[tri] + off // np.maximum(nj[tri], 1); jj = j0[tri] + off % np.maximum(nj[tri], 1)
    px, py = xs[ii], ys[jj]; A, B, Cc, D = a[tri], b[tri], c[tri], det[tri]
    u = ((B[:, 0] - px) * (Cc[:, 1] - py) - (Cc[:, 0] - px) * (B[:, 1] - py)) / D
    v = ((Cc[:, 0] - px) * (A[:, 1] - py) - (A[:, 0] - px) * (Cc[:, 1] - py)) / D
    w = 1 - u - v; m = (u >= 0) & (v >= 0) & (w >= 0)
    z = u[m] * A[m, 2] + v[m] * B[m, 2] + w[m] * Cc[m, 2]; col = (ii[m] * ny + jj[m]).astype(float)
    z0, zr = zs[0] - 1.0, (zs[-1] - zs[0]) + 2.0
    keys = np.sort(col + np.clip((z - z0) / zr, 0, 0.999999))
    cols = (np.arange(nx * ny, dtype=float)[:, None] + np.clip((zs[None, :] - z0) / zr, 0, 0.999999)).ravel()
    below = np.searchsorted(keys, cols) - np.searchsorted(keys, np.repeat(np.arange(nx * ny, dtype=float), nz))
    return (below % 2 == 1).reshape(nx, ny, nz)


def contains(V, F, p):
    """Point p strictly inside the closed mesh (V, F)."""
    return bool(inside(V, F, *[np.array([p[k]]) for k in range(3)])[0, 0, 0])


def overlap_volume(Va, Fa, Vb, Fb, max_pts=3e5, hmin=0.025, depth_eps=0.1):
    """(volume mm3, depth mm, grid step mm) of the overlap of two closed world meshes, sampled on a
    grid in the intersection of their AABBs. depth = largest inscribed half-thickness."""
    from scipy.ndimage import distance_transform_edt
    lo = np.maximum(Va.min(0), Vb.min(0)); hi = np.minimum(Va.max(0), Vb.max(0))
    if np.any(hi <= lo):
        return 0.0, 0.0, None
    h = max(hmin, (np.prod(hi - lo) / max_pts) ** (1 / 3)); g = 0.3819660113 * h   # irrational offset avoids edge rays
    xs, ys, zs = (np.arange(lo[k] + g, hi[k], h) for k in range(3))
    if min(len(xs), len(ys), len(zs)) == 0:
        return 0.0, 0.0, h
    both = inside(Va, Fa, xs, ys, zs) & inside(Vb, Fb, xs, ys, zs)
    n = int(both.sum())
    if not n:
        return 0.0, 0.0, h
    if h <= depth_eps / 2:
        return n * h ** 3, float(distance_transform_edt(np.pad(both, 1)).max()) * h, h
    ii = np.argwhere(both); ii = ii[np.random.default_rng(0).choice(len(ii), min(len(ii), 400), replace=False)]
    pts = np.c_[xs[ii[:, 0]], ys[ii[:, 1]], zs[ii[:, 2]]]
    da = trimesh.proximity.closest_point(trimesh.Trimesh(Va, Fa, process=False), pts)[1]
    db = trimesh.proximity.closest_point(trimesh.Trimesh(Vb, Fb, process=False), pts)[1]
    return n * h ** 3, float(np.minimum(da, db).max()), h


def cyl(p0, axis, r, length, sections=24):
    """Closed cylinder mesh from p0 along axis (length mm, radius r)."""
    A = np.asarray(axis, float); A /= np.linalg.norm(A)
    T = trimesh.geometry.align_vectors([0, 0, 1], A); T[:3, 3] = np.asarray(p0) + A * length / 2
    m = trimesh.creation.cylinder(radius=r, height=length, sections=sections, transform=T); return m.vertices, m.faces
