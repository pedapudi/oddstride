#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Cross-check of torsion.py's wall column spring with a 3D solid model.

The end wall's y-z outline (torsion.wall_halfwidth: bottom bar, the column between the two motor windows, the top
beam and the post) is filled with 8-node hexahedra (h in y and z, n layers through the thickness). The bottom face
(the floor joint) is held; the top face of the post (the spine or deck joint) is turned about z by a small angle
with u_z free. The reaction moment over the angle is the column's torsion spring, to compare with
torsion.k_column. Linear elastic 6061 (E 69 GPa, nu 0.33).  Usage: wall_fe.py [t ...]
"""
import sys, math, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl
sys.path.insert(0, __import__('os').path.dirname(__file__))
from torsion import wall_halfwidth, k_column

E, NU = 69000.0, 0.33


def ke_hex(dx, dy, dz):
    lam, mu = E * NU / ((1 + NU) * (1 - 2 * NU)), E / (2 * (1 + NU))
    D = np.zeros((6, 6)); D[:3, :3] = lam; D[np.arange(3), np.arange(3)] += 2 * mu; D[3:, 3:] = np.eye(3) * mu
    s = np.array([[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1], [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]], float)
    g = 1 / math.sqrt(3); K = np.zeros((24, 24)); h = np.array([dx, dy, dz]) / 2
    for a in (-g, g):
        for b in (-g, g):
            for c in (-g, g):
                p = np.array([a, b, c])
                dN = np.array([[s[i, k] * np.prod([1 + s[i, m] * p[m] for m in range(3) if m != k]) / 8 for i in range(8)] for k in range(3)])
                dNx = dN / h[:, None]
                B = np.zeros((6, 24))
                for i in range(8):
                    B[0, 3 * i] = dNx[0, i]; B[1, 3 * i + 1] = dNx[1, i]; B[2, 3 * i + 2] = dNx[2, i]
                    B[3, 3 * i] = dNx[1, i]; B[3, 3 * i + 1] = dNx[0, i]
                    B[4, 3 * i + 1] = dNx[2, i]; B[4, 3 * i + 2] = dNx[1, i]
                    B[5, 3 * i] = dNx[2, i]; B[5, 3 * i + 2] = dNx[0, i]
                K += B.T @ D @ B * np.prod(h)
    return K


def k_wall(t, z0=-47.3, z1=61.4, h=1.5, nx=6):
    ny, nz = int(round(2 * 40 / h)), int(round((z1 - z0) / h))
    yc = -40 + (np.arange(ny) + .5) * h; zc = z0 + (np.arange(nz) + .5) * h
    on = np.array([[abs(y) <= wall_halfwidth(z, z1) for y in yc] for z in zc])     # [k (z), j (y)]
    dx = t / nx
    nid = lambda i, j, k: (k * (ny + 1) + j) * (nx + 1) + i
    K0 = ke_hex(dx, h, h).ravel(); R, C, V = [], [], []
    for k, j in zip(*np.nonzero(on)):
        for i in range(nx):
            n = [nid(i, j, k), nid(i + 1, j, k), nid(i + 1, j + 1, k), nid(i, j + 1, k),
                 nid(i, j, k + 1), nid(i + 1, j, k + 1), nid(i + 1, j + 1, k + 1), nid(i, j + 1, k + 1)]
            d = np.array([[3 * a, 3 * a + 1, 3 * a + 2] for a in n]).ravel()
            R.append(np.repeat(d, 24)); C.append(np.tile(d, 24)); V.append(K0)
    N = 3 * (nx + 1) * (ny + 1) * (nz + 1)
    K = sp.csr_matrix((np.concatenate(V), (np.concatenate(R), np.concatenate(C))), shape=(N, N))
    used = np.zeros(N // 3, bool); used[np.unique(np.concatenate(R)) // 3] = True
    ii, jj, kk = np.meshgrid(np.arange(nx + 1), np.arange(ny + 1), np.arange(nz + 1), indexing='ij')
    X = (ii * dx - t / 2).ravel(); Y = (-40 + jj * h).ravel(); Kz = kk.ravel()
    order = np.argsort([nid(a, b, c) for a, b, c in zip(ii.ravel(), jj.ravel(), kk.ravel())])
    X, Y, Kz = X[order], Y[order], Kz[order]
    bot = used & (Kz == 0); top = used & (Kz == nz)
    th = 1e-4; u = np.zeros(N); fixed = np.zeros(N, bool)
    for m in np.nonzero(bot)[0]:
        fixed[3 * m:3 * m + 3] = True
    for m in np.nonzero(top)[0]:
        fixed[3 * m] = fixed[3 * m + 1] = True
        u[3 * m] = -th * Y[m]; u[3 * m + 1] = th * X[m]
    act = np.repeat(used, 3); free = np.nonzero(~fixed & act)[0]; fx = np.nonzero(fixed)[0]
    u[free] = spl.spsolve(K[free][:, free].tocsc(), -K[free][:, fx] @ u[fx])
    F = K @ u
    tn = np.nonzero(top)[0]
    M = np.sum(X[tn] * F[3 * tn + 1] - Y[tn] * F[3 * tn])
    return M / th, int(on.sum()) * nx


if __name__ == "__main__":
    for t in [float(a) for a in sys.argv[1:]] or [13.0, 9.525]:
        k, ne = k_wall(t)
        print(f"t {t}: solid model {k:.3g} N mm/rad ({ne} hexahedra), St-Venant strip integral {k_column(t, -47.3, 61.4):.3g}")
