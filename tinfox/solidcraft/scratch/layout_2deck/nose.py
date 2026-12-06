"""Free half-width ahead of the front end frame for a head nose (original-body X; add growth DL), union leg sweep
RS02+RS06, roll_y 78, guard 5.25 (freefront.py method, wider X and Z range). -> nose.npz"""
import sys, numpy as np
sys.path.insert(0, '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v7')
from uswept import swept
X = np.arange(146., 341., 8.); Z = np.arange(-90., 151., 6.); Y = np.arange(0., 121., 2.)
P = np.stack(np.meshgrid(X, Y, Z, indexing='ij'), -1).reshape(-1, 3)
D = swept(P, ry=78., legs=('FL',)).reshape(len(X), len(Y), len(Z))
ok = D >= 5.25; w = np.where(ok.all(1), Y[-1], np.argmin(ok, 1) * 2. - 2)
np.savez_compressed('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/layout_2deck/nose.npz', X=X, Z=Z, w=w)
print('Z', ' '.join('%4d' % z for z in Z[::2]))
for i, x in enumerate(X): print(int(x), ' '.join('%4d' % v for v in w[i, ::2]))
