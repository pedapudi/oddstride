"""v9 swept distance: the current RS06 leg cloud (cloud/cloud_rs06_cur.npz, rs06_fit/cloud_variant.py on
build/asm_lite_D/tinfox.sc, params.json default: RS06 roll, hip and knee) swept over continuous roll between the hard stops
(-45/+60) at every motion-set posture, the uswept method (roll axis at the cloud's y 68 = params roll_y 68, the current end frames).
v9 body frame: symmetric, hips at X +-HIP (221.9 + DL/2); the cloud carries hips at +-221.9, so front-leg queries shift
body X by -DL/2 and rear-leg queries by +DL/2."""
import sys, numpy as np
sys.path.insert(0, '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v7')
import uswept
DL = 56.7; SH = DL / 2; HIP = 221.9 + SH
uswept._C['CUR'] = {k: v for k, v in np.load('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v9/cloud/cloud_rs06_cur.npz').items()}
def swept(P, legs=('FL', 'FR', 'RL', 'RR'), ry=68.0, per_leg=False, step=1.0):
    P = np.asarray(P, float); out = {}
    for leg in legs:
        Q = P.copy(); Q[:, 0] -= SH if leg[0] == 'F' else -SH
        out[leg] = uswept.swept(Q, ry=ry, models=('CUR',), legs=(leg,), step=step)
    return out if per_leg else np.minimum.reduce(list(out.values()))
if __name__ == '__main__' and sys.argv[1:] == ['map']:
    # free half-width map (left legs; the right legs mirror): Y from 0 outward until the sweep comes within 5.25
    X = np.arange(-232., 329., 6.); Z = np.arange(-90., 157., 4.); Y = np.arange(0., 129., 2.)
    G = np.stack(np.meshgrid(X, Y, Z, indexing='ij'), -1).reshape(-1, 3)
    d = np.minimum(swept(G, legs=("FL",)), swept(G, legs=("RL",)))
    D = d.reshape(len(X), len(Y), len(Z)); ok = D >= 5.25
    w = np.where(ok.all(1), Y[-1], np.argmin(ok, 1) * 2. - 2)
    np.savez_compressed('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v9/free9.npz', X=X, Y=Y, Z=Z, w=w, D=D.astype(np.float32))
    print('done', D.shape)
