"""Knee linkage by virtual work on the measured pin coordinates (thigh frame, XZ; hip axis at the origin,
knee axis at (0, KZ)). Pins from inspect.holes on build/v_rs06/{input_crank,pushrod,shin_inner}.sc:
crank pin C0 about the hip axis, rocker pin R0 about the knee axis (leg straight), rod eye spacing L.
The loop is solved for the crank angle phi (relative to the thigh) at each knee angle th, on the branch
continuous with the assembled pose; no parallelogram is assumed. Ratio = dphi/dth; tau_motor = tau_knee * dth/dphi.
Transmission angle mu = angle between the rod and the rocker radius (90 = best); rod force F = tau_knee/(r sin mu).
Dead centre: crank radius parallel to the rod (mu = 0 / 180)."""
import numpy as np, json, sys
C0 = np.array([5.822, 27.388]); R0 = np.array([5.822, 27.388]); KZ = -170.0
L = 27.388 - (-142.612)                 # measured eye centres z 27.388 and -142.612
def rot(v, a):                           # right-handed about +Y in (x, z): x' = x cos + z sin, z' = -x sin + z cos
    c, s = np.cos(a), np.sin(a); return np.array([v[0]*c + v[1]*s, -v[0]*s + v[1]*c])
K = np.array([0.0, KZ])
def solve(th, guess):
    R = K + rot(R0, th); phi = guess
    for _ in range(60):                  # Newton on |C(phi) - R| = L
        C = rot(C0, phi); d = C - R; f = d @ d - L*L
        dC = rot(C0, phi + 1e-7) - C; g = 2 * d @ dC / 1e-7
        phi -= f / g
        if abs(f) < 1e-10: break
    return phi
ths = np.radians(np.arange(-48, -156.01, -0.5)); phi = np.radians(-48.0); rows = []
for th in ths:
    phi = solve(th, phi); rows.append((th, phi))
rows = np.array(rows)
ratio = np.gradient(rows[:, 1], rows[:, 0])
out = []
for (th, ph), q in zip(rows, ratio):
    R = K + rot(R0, th); C = rot(C0, ph); rod = (R - C) / np.linalg.norm(R - C)
    rr = R - K; rc = C
    mu_r = np.degrees(np.arccos(abs(rod @ rr) / np.linalg.norm(rr)))    # 90 = rod square to the rocker radius
    mu_c = np.degrees(np.arccos(abs(rod @ rc) / np.linalg.norm(rc)))
    out.append(dict(knee=round(np.degrees(th), 1), crank=round(np.degrees(ph), 3), ratio=round(q, 5), mu_rocker=round(90 - mu_r + 0 if False else 90 - (90 - mu_r), 2) if False else round(90 - abs(90 - (90 - mu_r)), 2), mu_crank=round(90 - abs(90 - (90 - mu_c)), 2)))
# transmission angle reported as the acute angle between the rod and the normal... keep it simple below
def mu(th, ph):
    R = K + rot(R0, th); C = rot(C0, ph); rod = (R - C) / L
    rr = (R - K) / 28.0; rc = C / 28.0
    cr = abs(rod[0]*rr[1] - rod[1]*rr[0]); cc = abs(rod[0]*rc[1] - rod[1]*rc[0])   # sin of the rod-radius angle
    return np.degrees(np.arcsin(min(cr, 1))), np.degrees(np.arcsin(min(cc, 1)))
tab = []
for (th, ph), q in zip(rows, ratio):
    mr, mc = mu(th, ph); tab.append((np.degrees(th), np.degrees(ph), q, mr, mc))
tab = np.array(tab)
print('measured: |C0| %.3f  |R0| %.3f  rod L %.3f  thigh %.1f' % (np.linalg.norm(C0), np.linalg.norm(R0), L, -KZ))
print('knee  crank  dphi/dth  mu_rocker  mu_crank   (mu = angle between rod and pin radius; 90 best, 0 dead centre)')
for r in tab[::12]: print('%6.1f %7.2f %8.5f %8.2f %8.2f' % tuple(r))
print('last  ', '%6.1f %7.2f %8.5f %8.2f %8.2f' % tuple(tab[-1]))
print('ratio min/max %.6f / %.6f' % (tab[:, 2].min(), tab[:, 2].max()))
print('min transmission angle %.2f deg at knee %.1f' % (tab[:, 3].min(), tab[np.argmin(tab[:, 3]), 0]))
# dead centre beyond the -156 stop: continue the knee until mu = 0
th, ph = ths[-1], rows[-1, 1]
for a in np.arange(-156, -260, -0.1):
    ph = solve(np.radians(a), ph); m, _ = mu(np.radians(a), ph)
    if m < 0.05: print('dead centre at knee %.1f deg: %.1f deg past the -156 stop' % (a, -156 - a)); break
json.dump(dict(table=tab.tolist()), open(sys.argv[1] if len(sys.argv) > 1 else '/dev/null', 'w'))
