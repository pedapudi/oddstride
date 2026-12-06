"""Free half-width map ahead of the torso: for each (X, Z) the largest |Y| reachable from the centreline with the union
swept distance (RS02 + RS06, roll -45..+60, motion set) >= guard 5.25. FL only (FR mirrors). -> freemap_v7.npz"""
import numpy as np
from uswept import swept
X = np.arange(120, 324, 4.); Z = np.arange(-40, 132, 4.); Y = np.arange(0, 106, 2.)
P = np.stack(np.meshgrid(X, Y, Z, indexing='ij'), -1).reshape(-1, 3)
d = swept(P, legs=('FL',), per_model=True)
np.savez('freemap_v7.npz', X=X, Y=Y, Z=Z, RS02=d['RS02'].reshape(len(X), len(Y), len(Z)), RS06=d['RS06'].reshape(len(X), len(Y), len(Z)))
D = np.minimum(d['RS02'], d['RS06']).reshape(len(X), len(Y), len(Z))
ok = D >= 5.25
w = np.where(ok.all(1), Y[-1], np.argmin(ok, 1) * 2. - 2)   # first blocked Y index -> last free Y
print('free half-width |Y| (union), rows X, cols Z', Z[::3])
for i, x in enumerate(X): print(int(x), ' '.join('%4d' % v for v in w[i, ::3]))
