"""Fit a lines-and-tangent-arcs outline (hub R44.6, knee R21.5) to the validated v1 stations. Points (x, z)."""
import numpy as np, sys
from scipy.optimize import minimize
sys.path.insert(0, '..')
FRONT = [(20,41.5),(30,38.5),(40,35.8),(50,31.5),(60,25.2),(70,16.7),(80,8.4),(90,3.0),(100,1.4),(110,0.8),(120,1.0),(130,3.2),(140,7.3),(150,13.2),(158,17.9)]
REAR = [(20,-44.4),(30,-44.8),(40,-45.3),(50,-45.6),(60,-45.3),(70,-44.5),(80,-43.6),(90,-42.2),(100,-40.6),(110,-39.0),(120,-37.2),(130,-34.0),(140,-30.2),(150,-26.4),(158,-23.6)]
H = (np.array([0., 0.]), 44.6, 1); K = (np.array([0., -170.]), 21.5, 1)
def tangent(c1, r1, s1, c2, r2, s2, sx):
    for side in (1, -1):
        t = _tangent(c1, r1, s1, c2, r2, s2, side)
        if t is not None and np.sign(t[2][0]) == sx: return t
    return None
def _tangent(c1, r1, s1, c2, r2, s2, side):
    """common tangent line of circles; s = +1 material inside (convex), -1 concave; side picks one of the two.
    returns tangent points p1, p2. Line n.x + d = 0 with n pointing out of the material at both: n.c_i + d = -s_i r_i"""
    D = c2 - c1; L = np.linalg.norm(D); u = D / L; v = np.array([-u[1], u[0]])
    k = -(s2 * r2 - s1 * r1) / L          # n.u
    if abs(k) > 1: return None
    n = k * u + side * np.sqrt(1 - k * k) * v
    return c1 + s1 * r1 * n, c2 + s2 * r2 * n, n
def arcpts(c, r, a0, a1, s, n=60):
    d = (a1 - a0 + np.pi) % (2 * np.pi) - np.pi; a1 = a0 + d
    return np.array([c + r * np.array([np.cos(a), np.sin(a)]) for a in np.linspace(a0, a1, n)])
def front_chain(p):
    RW, xw, zw = p; W = (np.array([xw, zw]), RW, -1)
    t1 = tangent(*H, *W, 1); t2 = tangent(*W, *K, 1)
    return t1, t2, W
def dev_front(p, verbose=False):
    t1, t2, W = front_chain(p)
    if t1 is None or t2 is None: return 1e3
    # polyline: H..t1 line t1a->t1b, W arc t1b->t2a, line t2a->t2b
    a = np.arctan2(*(t1[1] - W[0])[::-1]); b = np.arctan2(*(t2[0] - W[0])[::-1])
    seg = np.vstack([np.linspace(t1[0], t1[1], 50), arcpts(W[0], W[1], a, b, 1), np.linspace(t2[0], t2[1], 50)])
    err = []
    for s, x in FRONT:
        z = -s; m = seg[np.argsort(abs(seg[:, 1] - z))[:2]]
        if abs(m[0, 1] - z) > 3: err.append(5.0 if t2[1][1] > z or t1[0][1] < z else 0); continue
        err.append(m[0, 0] - x)
    err = np.array(err)
    if verbose: print('front t1', t1[0].round(2), t1[1].round(2), 't2', t2[0].round(2), t2[1].round(2), 'W', W[0].round(2), W[1], 'err', err.round(2))
    return np.max(np.abs(err)) + 0.1 * np.sqrt(np.mean(err ** 2))
best = None
for RW in (40, 60, 80, 100, 130):
    for zw in (-100, -110, -120):
        r = minimize(dev_front, [RW, 0.8 + RW, zw], method='Nelder-Mead', options={'maxiter': 3000, 'xatol': 1e-4, 'fatol': 1e-5})
        if best is None or r.fun < best.fun: best = r
print('FRONT', best.x.round(3), best.fun); dev_front(best.x, True)
# rear: hub -> line -> big convex arc B -> line -> knee  (B: RB, xb, zb)
def dev_rear(p, verbose=False):
    RB, xb, zb = p; B = (np.array([xb, zb]), RB, 1)
    t1 = tangent(*H, *B, -1); t2 = tangent(*B, *K, -1)
    if t1 is None or t2 is None: return 1e3
    a = np.arctan2(*(t1[1] - B[0])[::-1]); b = np.arctan2(*(t2[0] - B[0])[::-1])
    seg = np.vstack([np.linspace(t1[0], t1[1], 50), arcpts(B[0], RB, a, b, 1, 200), np.linspace(t2[0], t2[1], 50)])
    err = []
    for s, x in REAR:
        z = -s; i = np.argmin(abs(seg[:, 1] - z))
        err.append(seg[i, 0] - x if abs(seg[i, 1] - z) < 3 else 5.0)
    err = np.array(err)
    if verbose: print('rear t1', t1[0].round(2), t1[1].round(2), 't2', t2[0].round(2), t2[1].round(2), 'B', B[0].round(2), RB, 'err', err.round(2))
    # never inside the v1 rear (rod corridor): penalise inward error (positive = inward for the rear)
    return np.max(np.abs(err)) + 3 * max(0, err.max() - 0.3)
best = None
for RB in (100, 150, 250, 400):
    r = minimize(dev_rear, [RB, -45.6 + RB, -60], method='Nelder-Mead', options={'maxiter': 4000, 'xatol': 1e-4, 'fatol': 1e-5})
    if best is None or r.fun < best.fun: best = r
print('REAR', best.x.round(3), best.fun); dev_rear(best.x, True)
