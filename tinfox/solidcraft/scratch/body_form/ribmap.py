"""Swept leg distance on the belly contact plane Z -62.2 (and 1 mm above) vs |Y|, over the pan length: where a skid
rib can stand with the 5.25 guard."""
import numpy as np
from sweptdist import swept
ys = np.arange(0., 52., 2.); xs = np.arange(-90., 91., 6.)
for z in (-62.2, -58.):
    P = np.array([[x, y, z] for y in ys for x in xs])
    d = np.minimum(swept(P, ry=78., legs=('FL', 'FR')), swept(P, ry=78., legs=('RL', 'RR'))).reshape(len(ys), len(xs)).min(1)
    print(z, [(int(y), round(float(v), 1)) for y, v in zip(ys, d)])
