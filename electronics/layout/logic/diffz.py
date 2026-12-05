#!/usr/bin/env python3
"""2-D finite-difference field solve of an edge-coupled surface microstrip pair with solder mask
(quasi-static, lossless).  Differential impedance = 2 * Z_odd.

usage: diffz.py W GAP [H] [T] [ER] [MASK]   (mm; defaults: H 0.18 prepreg, T 0.07 copper (2 oz), ER 4.4, MASK 0.015 at er 3.8)
The plane is directly below the prepreg (L2).  Grid 2.5 um, box 5 mm wide, 2.5 mm tall, walls at 0 V far away.
"""
import sys, numpy as np, scipy.sparse as sp, scipy.sparse.linalg as sla

def solve(w, s, h=.18, t=.07, er=4.4, mask=.015, ermask=3.8, d=.0025, eps_on=True):
    X, Y = 5.0, 2.5
    nx, ny = int(X/d)+1, int(Y/d)+1
    x = np.arange(nx)*d - X/2; y = np.arange(ny)*d           # y=0 at plane
    eps = np.ones((ny, nx))
    if eps_on:
        eps[y < h, :] = er
        # mask: conformal over traces and the gap floor, thickness `mask`
        top = np.where((np.abs(np.abs(x) - (s/2+w/2)) <= w/2), h+t, h)
        for j in range(nx): eps[(y >= h) & (y < top[j]+mask), j] = np.where(eps[(y >= h) & (y < top[j]+mask), j] == 1, ermask, eps[(y >= h) & (y < top[j]+mask), j])
    V = np.full((ny, nx), np.nan)
    V[0, :] = 0; V[-1, :] = 0; V[:, 0] = 0; V[:, -1] = 0
    cond_p = (x >= s/2) & (x <= s/2+w); cond_n = (x <= -s/2) & (x >= -s/2-w)
    rows = (y >= h) & (y <= h+t)
    for j in np.where(cond_p)[0]: V[rows, j] = 1.0
    for j in np.where(cond_n)[0]: V[rows, j] = -1.0
    fixed = ~np.isnan(V); idx = -np.ones((ny, nx), int); free = np.where(~fixed); idx[free] = np.arange(len(free[0]))
    n = len(free[0]); I = []; J = []; A = []; b = np.zeros(n)
    # edge permittivity = mean of the two cells
    for (dy, dx) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        jj = free[0]+dy; ii = free[1]+dx
        e = 0.5*(eps[free]+eps[jj, ii])
        I.append(idx[free]); J.append(idx[free]); A.append(e)
        nb_free = ~fixed[jj, ii]
        I.append(idx[free][nb_free]); J.append(idx[jj, ii][nb_free]); A.append(-e[nb_free])
        b[~nb_free] += e[~nb_free]*V[jj, ii][~nb_free]
    M = sp.csr_matrix((np.concatenate(A), (np.concatenate(I), np.concatenate(J))), shape=(n, n))
    sol = sla.spsolve(M, b); V[free] = sol
    # charge on the + conductor: flux through a contour around it
    ex = np.where(cond_p)[0]; j0, j1 = ex[0]-3, ex[-1]+3; r = np.where(rows)[0]; i0, i1 = r[0]-3, r[-1]+3
    q = 0.0
    for i in range(j0, j1):   # bottom and top edges
        q += 0.5*(eps[i0, i]+eps[i0-1, i])*(V[i0, i]-V[i0-1, i]) if False else 0
    def flux(i0, i1, j0, j1):
        q = 0.0
        for j in range(j0, j1+1):
            q += 0.5*(eps[i0, j]+eps[i0-1, j])*(V[i0, j]-V[i0-1, j])      # through bottom (outward = -y)
            q += 0.5*(eps[i1, j]+eps[i1+1, j])*(V[i1, j]-V[i1+1, j])
        for i in range(i0, i1+1):
            q += 0.5*(eps[i, j0]+eps[i, j0-1])*(V[i, j0]-V[i, j0-1])
            q += 0.5*(eps[i, j1]+eps[i, j1+1])*(V[i, j1]-V[i, j1+1])
        return q
    return flux(i0, i1, j0, j1)*8.854e-12   # per metre, for +1 V (odd mode)

def zdiff(w, s, **k):
    c = solve(w, s, **k); c0 = solve(w, s, eps_on=False, **k)
    zodd = 1/(2.998e8*np.sqrt(c*c0)); return 2*zodd, c/c0

if __name__ == '__main__':
    a = [float(v) for v in sys.argv[1:]]
    w, s = a[0], a[1]; kw = dict(zip(['h', 't', 'er', 'mask'], a[2:]))
    z, ee = zdiff(w, s, **kw)
    print(f'W {w} gap {s} {kw}: Zdiff {z:.1f} ohm, eps_eff {ee:.2f}')
