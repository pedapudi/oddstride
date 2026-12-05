"""Lines-and-tangent-arcs outline fit. front: H -> C(convex, internally tangent to H) -> line -> W(concave) -> line -> K;
rear: K -> line -> B(convex) -> line -> H. Points (x, z); z down negative."""
import numpy as np
from scipy.optimize import minimize
FRONT = [(20,41.5),(30,38.5),(40,35.8),(50,31.5),(60,25.2),(70,16.7),(80,8.4),(90,3.0),(100,1.4),(110,0.8),(120,1.0),(130,3.2),(140,7.3),(150,13.2),(158,17.9)]
REAR = [(20,-44.4),(30,-44.8),(40,-45.3),(50,-45.6),(60,-45.3),(70,-44.5),(80,-43.6),(90,-42.2),(100,-40.6),(110,-39.0),(120,-37.2),(130,-34.0),(140,-30.2),(150,-26.4),(158,-23.6)]
RH, RK = 44.6, 21.5
cH, cK = np.array([0., 0.]), np.array([0., -170.])
def tangents(c1, p1, c2, p2):
    """both common tangents; p = signed radius (+ convex). returns [(q1, q2, n)]: n.c_i + p_i = h"""
    D = c2 - c1; L = np.linalg.norm(D); u = D / L; v = np.array([-u[1], u[0]]); k = (p1 - p2) / L
    if abs(k) > 1: return []
    out = []
    for sd in (1, -1):
        n = k * u + sd * np.sqrt(1 - k * k) * v; out.append((c1 + p1 * n, c2 + p2 * n, n))
    return out
def pick(cands, ok):
    c = [t for t in cands if ok(t)]
    return c[0] if c else None
def arc(c, r, q0, q1, n=80):
    a0 = np.arctan2(q0[1] - c[1], q0[0] - c[0]); a1 = np.arctan2(q1[1] - c[1], q1[0] - c[0])
    d = (a1 - a0 + np.pi) % (2 * np.pi) - np.pi
    return np.array([c + r * np.array([np.cos(a), np.sin(a)]) for a in np.linspace(a0, a0 + d, n)])
def sample(seg, data, side):
    err = []
    for s, x in data:
        z = -s; m = seg[np.abs(seg[:, 1] - z) < 0.6]
        err.append((m[:, 0].max() if side > 0 else m[:, 0].min()) - x if len(m) else (9.0 if side > 0 else -9.0))
    return np.array(err)
def front(p, verbose=False):
    th, RC, RW, xw, zw = p
    e = np.array([np.cos(np.radians(th)), np.sin(np.radians(th))]); cC = (RH - RC) * e
    cW = np.array([xw, zw])
    t1 = pick(tangents(cC, RC, cW, -RW), lambda t: t[2][0] > 0 and t[0][1] > t[1][1])
    t2 = pick(tangents(cW, -RW, cK, RK), lambda t: t[2][0] > 0 and t[0][1] > t[1][1] and t[1][1] > -170)
    if t1 is None or t2 is None or t1[0][1] > RH * e[1] or t1[1][1] < t2[0][1]: return None
    seg = np.vstack([arc(cC, RC, RH * e, t1[0]), np.linspace(t1[0], t1[1], 80), arc(cW, RW, t1[1], t2[0]),
                     np.linspace(t2[0], t2[1], 80), arc(cK, RK, t2[1], cK + [RK, 0])])
    return dict(seg=seg, cC=cC, RC=RC, e=e, cW=cW, RW=RW, t1=t1, t2=t2)
def cost_f(p):
    f = front(p)
    if f is None or p[1] < 44.6 or p[2] < 8: return 1e3
    err = sample(f['seg'], FRONT, 1)
    return np.abs(err).max() + 0.2 * np.sqrt((err ** 2).mean()) + 3 * max(0, -err.min() - 0.5)
best = None
for th in (10, 0, -10):
    for RC in (60, 90):
        for RW in (40, 70):
            r = minimize(cost_f, [th, RC, RW, 0.8 + RW, -112], method='Nelder-Mead', options={'maxiter': 6000, 'xatol': 1e-5, 'fatol': 1e-6})
            if best is None or r.fun < best.fun: best = r
pf = best.x; f = front(pf); print('FRONT p', pf.round(3), 'cost', round(best.fun, 3), 'err', sample(f['seg'], FRONT, 1).round(2))
print('  C', f['cC'].round(3), 'H tangent', (RH * f['e']).round(3), 't1', [q.round(3) for q in f['t1'][:2]], 't2', [q.round(3) for q in f['t2'][:2]])
def rear(p):
    RB, xb, zb = p; cB = np.array([xb, zb])
    t1 = pick(tangents(cH, RH, cB, RB), lambda t: t[2][0] < 0 and t[0][1] > t[1][1] and abs(t[2][1]) < 0.5)
    t2 = pick(tangents(cB, RB, cK, RK), lambda t: t[2][0] < 0 and t[0][1] > t[1][1] and t[1][1] > -190)
    if t1 is None or t2 is None or t1[1][1] < t2[0][1]: return None
    seg = np.vstack([arc(cH, RH, cH + [-RH, 0], t1[0]), np.linspace(t1[0], t1[1], 80), arc(cB, RB, t1[1], t2[0], 300),
                     np.linspace(t2[0], t2[1], 80), arc(cK, RK, t2[1], cK + [-RK, 0])])
    return dict(seg=seg, cB=cB, RB=RB, t1=t1, t2=t2)
def cost_r(p):
    f = rear(p)
    if f is None or p[0] < 30: return 1e3
    err = sample(f['seg'], REAR, -1)       # positive = inward on the rear
    return np.abs(err).max() + 0.2 * np.sqrt((err ** 2).mean()) + 5 * max(0, err.max() - 0.3)
best = None
for RB in (120, 200, 300):
    r = minimize(cost_r, [RB, -45.6 + RB, -60], method='Nelder-Mead', options={'maxiter': 6000, 'xatol': 1e-5, 'fatol': 1e-6})
    if best is None or r.fun < best.fun: best = r
pr = best.x; f = rear(pr); print('REAR p', pr.round(3), 'cost', round(best.fun, 3), 'err', sample(f['seg'], REAR, -1).round(2))
print('  t1', [q.round(3) for q in f['t1'][:2]], 't2', [q.round(3) for q in f['t2'][:2]])
np.save('fit2.npy', np.concatenate([pf, pr]))
