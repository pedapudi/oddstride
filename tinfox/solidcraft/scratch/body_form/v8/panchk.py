"""All layout.json boxes against the v8 belly pan (the layout models the pan as a flat box; the v8 pan has joggled tabs)."""
import json, numpy as np, trimesh, fcl
B = json.load(open('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/layout_2deck/layout.json'))['boxes']
def ob(m):
    b = fcl.BVHModel(); b.beginModel(len(m.vertices), len(m.faces)); b.addSubModel(np.asarray(m.vertices, float), np.asarray(m.faces, np.int32)); b.endModel()
    return fcl.CollisionObject(b, fcl.Transform())
pan = ob(trimesh.load('out/BellyPan.stl'))
for q in B:
    if q['kind'] in ('pan', 'frame') or min(np.subtract(q['b'], q['a'])) < 0.05: continue
    d = fcl.distance(ob(trimesh.creation.box(bounds=[q['a'], q['b']])), pan, fcl.DistanceRequest(), fcl.DistanceResult())
    if d < 3: print(q['n'], q['a'], q['b'], round(d, 2))
