"""Exact roll-swept distance from body-fixed points to the front legs (carrier-frame clouds)."""
import numpy as np
from scipy.spatial import cKDTree
ROLL=62.
_c=np.load('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/cloud.npz')
TREES={}
def tree(leg):
    if leg not in TREES: TREES[leg]=cKDTree(_c[leg].astype(float))
    return TREES[leg]
def swept(P, ry=68., legs=('FL','FR'), step=1.0, x_off=0.):
    """P (N,3) body-frame points (roll axes at Y=+-ry, Z=0; legs modelled at Y=+-68 and shifted
    with the axis). Returns min distance over roll in [-62,62] to either front leg."""
    P=np.asarray(P,float); d=np.full(len(P),np.inf)
    for leg in legs:
        sy=1 if leg[1]=='L' else -1
        u=sy*P[:,1]-ry; v=P[:,2]
        for rho in np.arange(-ROLL,ROLL+1e-9,step):
            t=np.radians(rho); c,s=np.cos(t),np.sin(t)
            uu=c*u+s*v; vv=-s*u+c*v
            Q=np.c_[P[:,0]-x_off, sy*(uu+68), vv]
            d=np.minimum(d,tree(leg).query(Q,distance_upper_bound=40)[0])
    return d
