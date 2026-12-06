"""Free half-width of the torso by uswept (union RS02+RS06, guard 5.25) on a grid X 40..100, Z 30..65: the largest Y
from the centre with every point clear. Used to set the torso top shoulder near the front roll housings."""
import sys, numpy as np; sys.path.insert(0, '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v7')
import uswept
xs = np.arange(40, 101, 10.0); zs = np.array([30, 36, 40, 44, 48, 52, 56, 60, 65.0]); ys = np.arange(70, 112, 1.0)
G = np.array([(x, y, z) for x in xs for y in ys for z in zs])
d = uswept.swept(np.vstack([G, G * [1, -1, 1]]), legs=('FL', 'FR'), step=2.0)
d = np.minimum(d[:len(G)], d[len(G):]).reshape(len(xs), len(ys), len(zs))
for i, x in enumerate(xs):
    row = []
    for k, z in enumerate(zs):
        bad = np.where(d[i, :, k] < 5.25)[0]; row.append((int(z), float(ys[bad[0]] - 1) if len(bad) else '>111'))
    print(int(x), row, flush=True)
