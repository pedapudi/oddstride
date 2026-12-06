"""Round 3b pan: tab land under the end plates on the X 139 taps. Pan against both end frames (contact only, no overlap),
against every other v8 body, its flats and holes."""
import json, glob, numpy as np, trimesh, fcl
def ob(m):
    b = fcl.BVHModel(); b.beginModel(len(m.vertices), len(m.faces)); b.addSubModel(np.asarray(m.vertices, float), np.asarray(m.faces, np.int32)); b.endModel()
    return fcl.CollisionObject(b, fcl.Transform())
pan = trimesh.load('out/BellyPan.stl'); P = ob(pan)
ef = trimesh.load('/tmp/claude-1000/-home-sunil-git-oddstride/ea76f761-6ea2-407b-967b-0ad9f9799a4a/scratchpad/r3/efD.stl')
efr = ef.copy(); efr.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [0, 0, 1]))
R = dict(watertight=bool(pan.is_watertight), bounds=pan.bounds.round(2).tolist(), mass_g=round(pan.volume * 2.68e-3, 1))
for n, m in (('EndFrameFront', ef), ('EndFrameRear', efr)):
    sh = m.copy(); sh.apply_translation([0, 0, 0.05])      # lifted 0.05: any overlap beyond face contact shows as a hit
    R[n + '_gap_with_frame_lifted_0.05'] = round(fcl.distance(ob(sh), P, fcl.DistanceRequest(), fcl.DistanceResult()), 3)
    R[n + '_pan_vertices_inside'] = int(m.contains(pan.vertices[np.abs(pan.vertices[:, 0]) > 100] + [0, 0, -0.01]).sum())
near = {}
for f in sorted(glob.glob('out/*.stl')):
    n = f.split('/')[-1][:-4]
    if n in ('BellyPan', 'skin_v8'): continue
    d = fcl.distance(ob(trimesh.load(f)), P, fcl.DistanceRequest(), fcl.DistanceResult())
    if d < 5: near[n] = round(d, 2)
R['v8_bodies_within_5mm'] = near
for x in (110, 116, 125, 132.75, 136, 139, 142, 145.4):
    loc, _, _ = pan.ray.intersects_location([[-x, 14.0, -80]], [[0, 0, 1.]]); R[f'z_at_x-{x}_y14'] = sorted(np.asarray(loc).reshape(-1, 3)[:, 2].round(2).tolist())
print(json.dumps(R, indent=1)); json.dump(R, open('pan3b.json', 'w'), indent=1)
