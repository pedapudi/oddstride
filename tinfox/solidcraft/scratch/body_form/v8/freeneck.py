"""Free half-width over the neck span (X 140..290) from the union leg sweep (RS02 + RS06, roll -45..+60, roll_y 78,
guard 5.25), front-left leg (mirror for the right). As layout_2deck/freefront.py, wider X and Z. -> freeneck.npz"""
import sys, numpy as np
sys.path.insert(0, '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v7')
from uswept import swept
X = np.arange(140., 291., 5.); Z = np.arange(-40., 131., 5.); Y = np.arange(0., 121., 1.)
P = np.stack(np.meshgrid(X, Y, Z, indexing='ij'), -1).reshape(-1, 3)
D = swept(P, ry=78., legs=('FL',)).reshape(len(X), len(Y), len(Z))
ok = D >= 5.25; w = np.where(ok.all(1), Y[-1], np.argmin(ok, 1) * 1. - 1)
print('free |Y| rows X, cols Z', Z[::2]); [print(int(x), ' '.join('%4d' % v for v in w[i, ::2])) for i, x in enumerate(X)]
np.savez_compressed('freeneck.npz', X=X, Y=Y, Z=Z, w=w)
