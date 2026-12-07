#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Quick check of the neck sections (analytic, no CAD) against the leg sweep under the neck: for x in 180..300,
the lowest point of the neck section in each |y| band vs the highest swept voxel there (+3 mm wanted)."""
import sys, numpy as np, importlib
import masters as M
def bez(P, t):
    P = np.asarray(P, float); n = len(P) - 1
    from math import comb
    return sum(comb(n, i) * (1 - t) ** (n - i) * t ** i * P[i] for i in range(n + 1))
p = np.load('sweep_cloud.npz')['pts']
p = p[(p[:, 0] > 174) & (p[:, 0] < 330) & (np.abs(p[:, 1]) < 70)]
worst = 99
for x in range(180, 330, 5):
    try:
        S = M.neck_section(x)
    except Exception as e:
        continue
    pts = np.vstack([bez(S[k], t) for k in ('shoulder', 'under') for t in np.linspace(0, 1, 60)] + [np.array(S['bottom'])])
    q = p[(p[:, 0] >= x - 2.5) & (p[:, 0] < x + 2.5)]
    row = []
    lo = pts[np.argsort(pts[:, 0])]
    lower = lambda y: np.interp(y, lo[:, 0], np.minimum.accumulate(lo[::-1, 1])[::-1]) if False else None
    # lower surface z at |y|: min z of the section polyline over a small y window
    for y0 in range(0, 60, 10):
        r = q[(np.abs(q[:, 1]) >= y0) & (np.abs(q[:, 1]) < y0 + 10)]
        gs = []
        for v in r:
            s = pts[np.abs(pts[:, 0] - abs(v[1])) < 1.0]
            if len(s):
                gs.append(s[:, 1].min() - v[2])
        if gs:
            g = min(gs); worst = min(worst, g); row.append(f'{g:6.1f}')
        else:
            row.append('     .')
    _, w, zw = M.NECK_SIDE.at_x(x)
    print(x, f'top {M.NECK_TOP.at_x(x)[1]:5.1f} side ({w:5.1f},{zw:5.1f}) bot {M.NECK_BOTTOM.at_x(x)[1]:6.1f} |', ' '.join(row))
print('worst', round(worst, 1))
