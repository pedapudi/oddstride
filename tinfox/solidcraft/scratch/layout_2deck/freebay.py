"""Free space inside the bay from the union leg sweep (RS02 cloud2 + RS06 cloud_rs06, continuous roll -45..+60,
all motion-set postures; scratch/body_form/v7/uswept.py method). For each (X, Z) the largest |Y| reachable from the
centreline that keeps the 5.25 guard, for roll_y 78 (owner, body_form/notes.md) and 68 (INTERFACES.md / fixed export).
-> freebay.npz"""
import sys, numpy as np
sys.path.insert(0, '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v7')
from uswept import swept
X = np.arange(-132., 133., 6.); Z = np.arange(-90., 151., 4.); Y = np.arange(0., 121., 2.)
out = dict(X=X, Y=Y, Z=Z)
for ry in (78., 68.):
    P = np.stack(np.meshgrid(X, Y, Z, indexing='ij'), -1).reshape(-1, 3)
    dl = swept(P, ry=ry, legs=('FL', 'RL'))                     # +Y side
    Pm = P * (1, -1, 1); dr = swept(Pm, ry=ry, legs=('FR', 'RR'))  # -Y side, same |Y|
    D = np.minimum(dl, dr).reshape(len(X), len(Y), len(Z))
    ok = D >= 5.25
    w = np.where(ok.all(1), Y[-1], np.argmin(ok, 1) * 2. - 2)
    out[f'D{int(ry)}'] = D.astype(np.float32); out[f'w{int(ry)}'] = w
    print('ry', ry, 'free |Y| rows X cols Z', Z[::4]); [print(int(x), ' '.join('%4d' % v for v in w[i, ::4])) for i, x in enumerate(X)]
np.savez_compressed('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/layout_2deck/freebay.npz', **out)
