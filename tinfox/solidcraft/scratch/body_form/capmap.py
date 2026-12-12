"""v5 front cap rear boundary: for X stations ahead of the front drums, the swept distance from FL/FR (motion set,
continuous roll -45..+60, roll_y 78) to the cap's full section (|Y| <= CW, Z ZB..ZT). The cap rear face can sit at the
first X where the section keeps the 5.25 guard on the skin surface."""
import sys, numpy as np, json
from sweptdist3 import swept
CW, ZB, ZT = 70., -40., 100.
ys, zs = np.arange(0., CW + .1, 2.), np.arange(ZB, ZT + .1, 4.)
out = {}
for x in np.arange(262., 286.1, 2.):
    Y, Z = np.meshgrid(ys, zs, indexing='ij'); P = np.c_[np.full(Y.size, x), Y.ravel(), Z.ravel()]
    d = swept(P, 78., ('FL',), fold=(-45., 60.), full=(-45., 60.), step=1.5)
    i = int(np.argmin(d)); bad = P[d < 5.25]
    out[float(x)] = dict(min=round(float(d[i]), 2), at=P[i].round(1).tolist(),
                         zmax_bad=(float(bad[:, 2].max()) if len(bad) else None), n_bad=int(len(bad)))
    print(x, out[float(x)], flush=True)
json.dump(out, open('capmap.json', 'w'), indent=1)
