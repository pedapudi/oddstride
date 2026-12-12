"""Radial free map for the closed v4 front: about the +Y roll axis (Y 78, Z 0), for X stations and polar angles phi
(0 = inboard horizontal, 90 = up, -90 = down), the smallest radius beyond which every point keeps the 5.25 guard from
the FL/FR motion set at continuous roll -45..+60 (sweptdist2). Writes radial.json."""
import numpy as np, json
from sweptdist2 import swept
XS = np.arange(100., 271., 10.); PH = np.arange(-90., 121., 10.); RS = np.arange(20., 121., 1.)
X, F, R = np.meshgrid(XS, PH, RS, indexing='ij')
P = np.c_[X.ravel(), 78. - R.ravel() * np.cos(np.radians(F.ravel())), R.ravel() * np.sin(np.radians(F.ravel()))]
d = swept(P, 78., ('FL', 'FR'), fold=(-45, 60), full=(-45, 60), step=1.5).reshape(X.shape)
out = {}
for i, x in enumerate(XS):
    row = {}
    for j, ph in enumerate(PH):
        bad = np.where(d[i, j] < 5.25)[0]
        row[int(ph)] = float(RS[bad.max() + 1]) if len(bad) and bad.max() + 1 < len(RS) else (20. if not len(bad) else None)
    out[int(x)] = row; print(int(x), row, flush=True)
json.dump(out, open('radial.json', 'w'), indent=1)
