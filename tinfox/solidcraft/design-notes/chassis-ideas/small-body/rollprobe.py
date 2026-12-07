"""Leg-sweep distance per roll angle and per leg-cloud set (open, fold) at given body points; used to find what binds the L2 collar."""
import sys, numpy as np
sys.path.insert(0,'/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v9'); sys.argv=['x']
import sweep9, uswept
from scipy.spatial import cKDTree
C=uswept._C['CUR']
def per_roll(P, leg, kind, rhos, ry=68.0):
    P=np.asarray(P,float).copy(); P[:,0]-= sweep9.SH if leg[0]=='F' else -sweep9.SH
    T=cKDTree(C[f'{leg}_{kind}'].astype(float)); sy=1 if leg[1]=='L' else -1
    u=sy*P[:,1]-ry; v=P[:,2]; out=[]
    for rho in rhos:
        t=np.radians(rho); c,s=np.cos(t),np.sin(t)
        out.append(T.query(np.c_[P[:,0], sy*(c*u+s*v+68), -s*u+c*v], distance_upper_bound=60)[0])
    return np.array(out)
if __name__=='__main__':
    P=np.array([[303.2,26.5,3.2],[303.2,-26.5,3.2]])
    rhos=np.arange(-45,61,5)
    for leg in ('FL','FR'):
        for kind in ('open','fold'):
            d=per_roll(P,leg,kind,rhos)
            print(leg,kind,' '.join(f'{r}:{x:.0f}' for r,x in zip(rhos,d.min(1))))
