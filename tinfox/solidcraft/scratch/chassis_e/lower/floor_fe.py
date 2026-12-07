#!/usr/bin/env python3
"""Lateral (y) stiffness of the floor sheet as the bottom torsion chord, by a plane-stress grid model.

NOTES' beam model treats each chord as a beam fixed at one end frame and guided at the other: k = 12 E I / L^3
for a plain strip. A floor with access windows is not a plain strip, so this computes the same quantity directly:
square 4-node plane-stress elements on a 1 mm grid over the floor outline minus its windows, the material inside
one end frame's lap (|x| >= 160.8, |y| <= 30, where the M4 screws and dowels hold it) fixed, the other lap moved
1 mm in y without rotation; k_f is the reaction. E 69 GPa, nu 0.33, t 3.175. Frames and joints rigid, as in NOTES.
Usage: floor_fe.py [layout ...]   layouts: old, new (floor_layout.py)
"""
import sys, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spl
from shapely.geometry import box, Point
from shapely.prepared import prep
import floor_layout as FL

E, NU, T = 69000.0, 0.33, 3.175


def ke_q4(h):
    """Bilinear square element stiffness (plane stress), side h, thickness T."""
    D = E / (1 - NU**2) * np.array([[1, NU, 0], [NU, 1, 0], [0, 0, (1 - NU) / 2]])
    g = 1 / np.sqrt(3); K = np.zeros((8, 8))
    xy = np.array([[-1, -1], [1, -1], [1, 1], [-1, 1]]) * h / 2
    for xi in (-g, g):
        for et in (-g, g):
            dN = 0.25 * np.array([[-(1 - et), (1 - et), (1 + et), -(1 + et)], [-(1 - xi), -(1 + xi), (1 + xi), (1 - xi)]])
            J = dN @ xy; dNx = np.linalg.solve(J, dN)
            B = np.zeros((3, 8)); B[0, 0::2] = dNx[0]; B[1, 1::2] = dNx[1]; B[2, 0::2] = dNx[1]; B[2, 1::2] = dNx[0]
            K += B.T @ D @ B * np.linalg.det(J) * T
    return K


def stiffness(geom, h=1.0, lap_x=160.8, lap_y=30.0):
    x0, y0, x1, y1 = geom.bounds
    nx, ny = int(round((x1 - x0) / h)), int(round((y1 - y0) / h))
    pg = prep(geom)
    xc = x0 + (np.arange(nx) + .5) * h; yc = y0 + (np.arange(ny) + .5) * h
    on = np.array([[pg.contains(Point(x, y)) for x in xc] for y in yc])          # [j, i]
    nid = lambda i, j: j * (nx + 1) + i
    K0 = ke_q4(h); rows, cols, vals = [], [], []
    for j, i in zip(*np.nonzero(on)):
        n = [nid(i, j), nid(i + 1, j), nid(i + 1, j + 1), nid(i, j + 1)]
        d = np.array([[2 * a, 2 * a + 1] for a in n]).ravel()
        rows.append(np.repeat(d, 8)); cols.append(np.tile(d, 8)); vals.append(K0.ravel())
    N = 2 * (nx + 1) * (ny + 1)
    K = sp.csr_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(N, N))
    X = x0 + np.arange(nx + 1) * h; Y = y0 + np.arange(ny + 1) * h
    XX, YY = np.meshgrid(X, Y); XX = XX.ravel(); YY = YY.ravel()
    used = np.zeros(N // 2, bool)
    for j, i in zip(*np.nonzero(on)):
        used[[nid(i, j), nid(i + 1, j), nid(i + 1, j + 1), nid(i, j + 1)]] = True
    fixA = used & (XX <= -lap_x) & (np.abs(YY) <= lap_y)
    fixB = used & (XX >= lap_x) & (np.abs(YY) <= lap_y)
    u = np.zeros(N); fixed = np.zeros(N, bool)
    for m in (fixA, fixB):
        fixed[2 * np.nonzero(m)[0]] = True; fixed[2 * np.nonzero(m)[0] + 1] = True
    u[2 * np.nonzero(fixB)[0] + 1] = 1.0
    free = np.nonzero(~fixed & np.repeat(used, 2))[0]
    rhs = -K[free][:, fixed] @ u[fixed]
    u[free] = spl.spsolve(K[free][:, free].tocsc(), rhs)
    R = K @ u
    return float(R[2 * np.nonzero(fixB)[0] + 1].sum()), on.sum() * h * h


if __name__ == "__main__":
    for name in (sys.argv[1:] or ["old", "new"]):
        g = FL.floor(name)
        k, a = stiffness(g)
        print(f"{name}: k_f = {k:7.0f} N/mm   area {a:7.0f} mm2   mass {a * T * 2.7e-3:5.0f} g")
