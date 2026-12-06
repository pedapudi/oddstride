"""Free half-width ahead of the front end frame (shelf/neck-root region) from the union leg sweep, roll_y 78 (method as
freebay.py). -> freefront.npz"""
import sys, numpy as np
sys.path.insert(0, '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v7')
from uswept import swept
X = np.arange(132., 241., 6.); Z = np.arange(30., 131., 5.); Y = np.arange(0., 121., 2.)
P = np.stack(np.meshgrid(X, Y, Z, indexing='ij'), -1).reshape(-1, 3)
D = swept(P, ry=78., legs=('FL',)).reshape(len(X), len(Y), len(Z))
ok = D >= 5.25; w = np.where(ok.all(1), Y[-1], np.argmin(ok, 1) * 2. - 2)
print('free |Y| rows X, cols Z', Z[::2]); [print(int(x), ' '.join('%4d' % v for v in w[i, ::2])) for i, x in enumerate(X)]
np.savez_compressed('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/layout_2deck/freefront.npz', X=X, Y=Y, Z=Z, w=w)
