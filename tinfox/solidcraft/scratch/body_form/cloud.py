"""Carrier-frame point cloud of each front leg (all parts that move relative to the body,
over every posture in the 701 states), voxel-deduplicated at 1 mm. Used for exact roll-swept
distances: d(P) = min over roll in [-62, 62] of |R(-roll) P - cloud|."""
import numpy as np
from common import *
kin, meshes = kinematics()
rng=np.random.default_rng(2)
def samples(V,F,dens=1.2):
    a,b,c=V[F[:,0]],V[F[:,1]],V[F[:,2]]
    area=.5*np.linalg.norm(np.cross(b-a,c-a),axis=1); n=rng.poisson(area*dens); i=np.repeat(np.arange(len(F)),n)
    u,v=rng.random(len(i)),rng.random(len(i)); m=u+v>1; u[m],v[m]=1-u[m],1-v[m]
    return np.vstack([V,a[i]+u[:,None]*(b-a)[i]+v[:,None]*(c-a)[i]])
out={}
for leg in ('FL','FR','RL','RR'):
    car=[o for o in kin.occ if kin.occ[o]==f'{leg}_carrier:1'][0]
    grp={}
    for n,(o,V,F) in meshes.items():
        if kin.occ[o].startswith(leg+'_'): grp.setdefault(o,[]).append(samples(V,F))
    grp={o:np.vstack(p) for o,p in grp.items()}
    sx=1 if leg[0]=='F' else -1; sy=1 if leg[1]=='L' else -1
    G=np.zeros((320,330,400),bool)   # local: x'=sx*X in -20..300, y'=sy*Y in -130..200, z -200..200
    for lab,q in poses(kin):
        D=kin.deltas(q); Tc=D[car]
        for o,P in grp.items():
            T=D[o]; Q=P@T[:3,:3].T+T[:3,3]; Pc=(Q-Tc[:3,3])@Tc[:3,:3]
            i=np.round(np.c_[sx*Pc[:,0]+20,sy*Pc[:,1]+130,Pc[:,2]+200]).astype(int)
            k=((i>=0)&(i<G.shape)).all(1); i=i[k]; G[i[:,0],i[:,1],i[:,2]]=True
    idx=np.argwhere(G); out[leg]=np.c_[sx*(idx[:,0]-20),sy*(idx[:,1]-130),idx[:,2]-200].astype(np.int16)
    print(leg,len(out[leg]),flush=True)
np.savez_compressed(HERE/'cloud.npz',**out)
