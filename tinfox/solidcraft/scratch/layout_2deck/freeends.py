"""Free half-width below and beyond the end frames (|X| 126..216, Z -96..-36), union leg sweep, roll_y 78. -> freeends.npz"""
import sys, numpy as np
sys.path.insert(0, '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v7')
from uswept import swept
Y = np.arange(0., 121., 2.); Z = np.arange(-96., -35., 4.); out = {}
for tag, X, legs in (('front', np.arange(126., 217., 6.), ('FL',)), ('rear', -np.arange(126., 217., 6.), ('RL',))):
    P = np.stack(np.meshgrid(X, Y, Z, indexing='ij'), -1).reshape(-1, 3)
    D = swept(P, ry=78., legs=legs).reshape(len(X), len(Y), len(Z))
    ok = D >= 5.25; w = np.where(ok.all(1), Y[-1], np.argmin(ok, 1) * 2. - 2)
    print(tag, 'free |Y| rows X, cols Z', Z[::2]); [print(int(x), ' '.join('%4d' % v for v in w[i, ::2])) for i, x in enumerate(X)]
    out[tag + '_X'] = X; out[tag + '_w'] = w
np.savez_compressed('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/layout_2deck/freeends.npz', Y=Y, Z=Z, **out)
