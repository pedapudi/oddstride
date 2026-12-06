"""Pod + lidar column (R 41: L2 75 round + 3 reveal; the C1 55.6 square, R 39.3 at the corners, sits inside) from the
bay roof Z 63 up 100 mm: clearance to the union RS02+RS06 roll sweep (-45/+60), all legs. Min distance per centre."""
import numpy as np, json
from uswept import swept
def col(xc, yc, z0=63., z1=163., r=41.):
    a = np.radians(np.arange(0, 360, 5)); z = np.arange(z0, z1 + 1, 5)
    return np.array([(xc + r * np.cos(t), yc + r * np.sin(t), zz) for t in a for zz in z])
res = {}
for xc in (80., 95., 110., 125., 140.):
    for yc in (-30., -40., -50., -60.):
        P = col(xc, yc); d = swept(P, legs=('FR',), step=2.0)
        bad = P[d < 5.25]
        res[f'{xc:.0f},{yc:.0f}'] = dict(min=round(float(d.min()), 1), zmax_bad=(round(float(bad[:, 2].max()), 0) if len(bad) else None))
        print(xc, yc, res[f'{xc:.0f},{yc:.0f}'], flush=True)
json.dump(res, open('lidar_seat2.json', 'w'), indent=1)
