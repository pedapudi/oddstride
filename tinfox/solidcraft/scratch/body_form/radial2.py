"""Fine radial free map ahead of the end frame (X 180-265, phi 30-100 deg, 2 deg) about the +Y roll axis: the
smallest radius beyond which the outer skin keeps the 5.25 guard (motion set, roll -45..+60). Writes radial2.json."""
import numpy as np, json
from sweptdist2 import swept
XS = np.arange(180., 266., 5.); PH = np.arange(30., 101., 2.); RS = np.arange(40., 116., 0.5)
X, F, R = np.meshgrid(XS, PH, RS, indexing='ij')
P = np.c_[X.ravel(), 78. - R.ravel() * np.cos(np.radians(F.ravel())), R.ravel() * np.sin(np.radians(F.ravel()))]
d = swept(P, 78., ('FL', 'FR'), fold=(-45, 60), full=(-45, 60), step=1.5).reshape(X.shape)
out = {}
for i, x in enumerate(XS):
    row = []
    for j, ph in enumerate(PH):
        bad = np.where(d[i, j] < 5.25)[0]
        row.append(float(RS[bad.max() + 1]) if len(bad) and bad.max() + 1 < len(RS) else (40. if not len(bad) else 999.))
    out[int(x)] = row; print(int(x), row, flush=True)
json.dump(dict(phi=PH.tolist(), R=out), open('radial2.json', 'w'), indent=1)
