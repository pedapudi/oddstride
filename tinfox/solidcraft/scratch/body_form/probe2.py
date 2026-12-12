import json, numpy as np, trimesh, sys
idx = json.load(open('fixed/index.json'))
box = np.array([float(v) for v in sys.argv[1:7]]).reshape(2,3)
for n,i in idx.items():
    m=trimesh.load(f'fixed/{i}.stl'); V=m.vertices
    k=np.all((V>=box[0])&(V<=box[1]),1)
    if k.sum(): print(n[:40].ljust(40), k.sum(), np.round(V[k].min(0),1), np.round(V[k].max(0),1))
