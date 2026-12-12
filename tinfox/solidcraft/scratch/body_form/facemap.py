"""Free half-width ahead of the front roll drums: for X stations and Z heights, the largest |Y| (from the centreline)
that keeps the 5.25 guard to FL/FR over every motion-set posture, for several inward roll stops (outward +60)."""
import numpy as np, json
from sweptdist2 import swept
out = {}
for lo in (-45., -30., -20., -10., -3.):
    rows = {}
    for x in (185., 200., 215., 230., 245., 260., 280., 300.):
        r = []
        for z in (-40., -20., 0., 20., 40., 60., 80., 100.):
            ys = np.arange(0., 80.1, 2.)
            P = np.c_[np.full_like(ys, x), ys, np.full_like(ys, z)]
            d = swept(P, 78., ('FL',), fold=(lo, 60.), full=(lo, 60.), step=1.5)
            bad = np.where(d < 5.25)[0]
            r.append(float(ys[bad[0]] - 2) if len(bad) else 80.)
        rows[x] = r
    out[lo] = rows
    print('inward stop', lo, '  Z -40 -20 0 20 40 60 80 100')
    for x, r in rows.items(): print('  X %5.0f' % x, r, flush=True)
json.dump({str(k): v for k, v in out.items()}, open('facemap.json', 'w'), indent=1)
