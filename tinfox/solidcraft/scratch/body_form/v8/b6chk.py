"""Turned rear breakout (layout.json breakout6 boxes) against the v8 body parts below the deck and the shortened foot."""
import json, numpy as np, trimesh, fcl
B = [q for q in json.load(open('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/layout_2deck/layout.json'))['boxes'] if q.get('board') == 'breakout6']
def ob(m):
    b = fcl.BVHModel(); b.beginModel(len(m.vertices), len(m.faces)); b.addSubModel(np.asarray(m.vertices, float), np.asarray(m.faces, np.int32)); b.endModel()
    return fcl.CollisionObject(b, fcl.Transform())
bx = [ob(trimesh.creation.box(bounds=[q['a'], q['b']])) for q in B if min(np.subtract(q['b'], q['a'])) > 0.05]
ef = trimesh.load('/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad/r3/efD.stl')
ef.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [0, 0, 1]))     # rear frame: same part turned 180 deg about Z
R = {}
for n in ('BellyPan', 'Band', 'BandIn', 'Fence', 'Rear', 'EndFrameRear'):
    try: m = ef if n == 'EndFrameRear' else trimesh.load(f'out/{n}.stl')
    except Exception: continue
    o = ob(m); R[n] = round(min(fcl.distance(b, o, fcl.DistanceRequest(), fcl.DistanceResult()) for b in bx), 2)
print(R)
pan = ob(trimesh.load('out/BellyPan.stl')); L = [q for q in B if min(np.subtract(q['b'], q['a'])) > 0.05]
for q, b in zip(L, bx):
    d = fcl.distance(b, pan, fcl.DistanceRequest(), fcl.DistanceResult())
    if d < 2: print(q['n'], q['a'], q['b'], round(d, 2))
for n in ('BandL', 'BandR'):
    o = ob(trimesh.load(f'out/{n}.stl')); print(n, round(min(fcl.distance(b, o, fcl.DistanceRequest(), fcl.DistanceResult()) for b in bx), 2))
p = trimesh.load('out/BellyPan.stl'); print('pan bounds', p.bounds.round(2).tolist())
s = p.section(plane_origin=[-100, 0, 0], plane_normal=[1, 0, 0]); print('pan at X-100 z', s.vertices[:, 2].min().round(2), s.vertices[:, 2].max().round(2))
print([q for q in json.load(open('/home/sunil/git/oddstride/tinfox/solidcraft/scratch/layout_2deck/layout.json'))['boxes'] if q['kind'] == 'pan'])
