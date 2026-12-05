import sys, numpy as np, trimesh
sys.path.insert(0,'scratch/leg_form')
from fusion_scene import fl
def mesh(m): return trimesh.util.concatenate([trimesh.Trimesh(v,f,process=False) for n,v,f,T in fl(m)])
for k,m,dz in [('thigh','motor cradle and thigh',0),('thigh2','secondary structural',0),('shin_in','inner shin',-170),('shin_out','outer shin',-170),('foot','compliant foot',-170)]:
    M=mesh(m); b=M.bounds; print(k,(b[0]+[0,3,dz]).round(1),(b[1]+[0,3,dz]).round(1), len(fl(m)))
