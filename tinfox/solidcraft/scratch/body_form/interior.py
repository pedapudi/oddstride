"""Static fit: new skins and reserves vs the kept body parts (roll stacks moved to roll_y 78, lidar to Y 0)."""
import json, sys, numpy as np, trimesh, fcl
VAR = sys.argv[1]; XL = float(sys.argv[2])   # variant and lidar centre X
DROP = ('AccessDoor', 'Camera', 'CameraClamp', 'ColorLens', 'Crown', 'Fascia', 'LensLeft', 'LensRight', 'Neck',
        'NoseLid', 'Pan', 'Projector', 'RoundedShell', 'SensorBracket', 'RubberBase')
STACK = ('RollHousing', 'RollRetainer', '3_1_02_067')
idx = json.load(open('fixed/index.json'))
def obj(V, F):
    m = fcl.BVHModel(); m.beginModel(len(V), len(F)); m.addSubModel(np.asarray(V, float), np.asarray(F, np.int32)); m.endModel()
    return fcl.CollisionObject(m, fcl.Transform())
fixed = {}
for n, i in idx.items():
    base = n.split(' (')[0]
    if base in DROP: continue
    m = trimesh.load(f'fixed/{i}.stl'); V = m.vertices.copy()
    if base.startswith(STACK): V[:, 1] += np.sign(V[:, 1].mean()) * 10
    if base == 'LidarPuck': V[:, 1] -= 30; V[:, 0] += XL - 160.; V[:, 2] += float(__import__('os').environ.get('LIDAR_DZ', '0'))
    fixed[n] = (obj(V, m.faces), V)
res = {}
import os
for b in os.environ.get('BODIES', 'Hood,Pan,Nose,FanReserve,CameraReserve,LogicPlate').split(','):
    m = trimesh.load(f'out_{VAR}_{b}.stl'); o = obj(m.vertices, m.faces); lo, hi = m.bounds[0] - 3, m.bounds[1] + 3
    out = []
    for n, (f, V) in fixed.items():
        if (V.max(0) < lo).any() or (V.min(0) > hi).any(): continue
        r = fcl.DistanceResult(); fcl.distance(o, f, fcl.DistanceRequest(enable_nearest_points=True), r)
        cr = fcl.CollisionResult(); fcl.collide(o, f, fcl.CollisionRequest(num_max_contacts=1, enable_contact=True), cr)
        d = -1.0 if cr.is_collision else r.min_distance
        if d < 2.0: out.append((n, round(d, 2), np.round(cr.contacts[0].pos if cr.is_collision else r.nearest_points[0], 1).tolist()))
    res[b] = sorted(out, key=lambda t: t[1])
    print(b, len(out), res[b][:14])
# reserves inside the skin: the camera reserve and the nose
a = trimesh.load(f'out_{VAR}_CameraReserve.stl'); b = trimesh.load(f'out_{VAR}_' + os.environ.get('CAMSKIN', 'Nose') + '.stl')
r = fcl.DistanceResult(); fcl.distance(obj(a.vertices, a.faces), obj(b.vertices, b.faces), fcl.DistanceRequest(), r)
cr = fcl.CollisionResult(); fcl.collide(obj(a.vertices, a.faces), obj(b.vertices, b.faces), fcl.CollisionRequest(), cr)
res['camera_in_nose'] = -1.0 if cr.is_collision else round(r.min_distance, 2); print('camera reserve to nose skin', res['camera_in_nose'])
json.dump(res, open(f'interior_{VAR}.json', 'w'), indent=1)
