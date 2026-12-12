import trimesh, numpy as np
m=trimesh.load('fixed/18.stl'); V=m.vertices
for z0 in (100, 90, 80, 60, 40, 20, 0):
    k=(V[:,2]>z0)&(V[:,2]<=z0+10)
    if k.sum(): print(z0, k.sum(), np.round(V[k].min(0),1), np.round(V[k].max(0),1))
for x0 in range(-80,70,10):
    k=(V[:,0]>=x0)&(V[:,0]<x0+10)&(V[:,2]>60)
    if k.sum(): print('x',x0, np.round(V[k].min(0),1), np.round(V[k].max(0),1))
