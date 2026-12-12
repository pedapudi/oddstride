"""Free half-width below the roll axes for the hard stops inward -45 / outward +60 (all postures of the motion set,
folded and open, roll_y 78, guard 5.25): for each Z the largest |Y| that keeps the guard at every X of the pan
(-100..100). Also the same for the old +-62 range, for comparison. Writes freelow.json."""
import numpy as np, json
from sweptdist2 import swept
X = np.arange(-100., 100.1, 10.); Y = np.arange(0., 110.1, 1.)
Z = np.array([-62.2, -58., -54., -50., -45., -40., -35., -30., -25., -20., -15., -10.])
out = {}
for tag, win in (('new', (-45., 60.)), ('old', (-62., 62.))):
    P = np.array([[x, y, z] for z in Z for y in Y for x in X])
    d = np.minimum(swept(P, 78., ('FL', 'FR'), fold=win, full=win), swept(P, 78., ('RL', 'RR'), fold=win, full=win))
    d = d.reshape(len(Z), len(Y), len(X)).min(2)
    yf = {}
    for i, z in enumerate(Z):
        ok = d[i] >= 5.25; k = np.argmin(ok) if not ok.all() else len(Y)
        yf[float(z)] = float(Y[k - 1]) if k > 0 else None
    out[tag] = yf; print(tag, yf, flush=True)
json.dump(out, open('freelow.json', 'w'), indent=1)
