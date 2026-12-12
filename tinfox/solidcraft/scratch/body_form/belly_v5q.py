"""v5 block-out: static clearances (standing, belly rest; sphinx for information) of the legs to the new head, and
power-off gravity moments in the belly rest (roll +60, hip +80, knee -154) from the MJCF link masses and centres of mass.
Gravity moment about each joint axis: M = sum over the joint's subtree of m (c - p) x g . a  (RS02: no brake)."""
import numpy as np, trimesh, fcl, json, itertools, xml.etree.ElementTree as ET
from common import *
kin, meshes = kinematics()
def obj(V, F):
    m = fcl.BVHModel(); m.beginModel(len(V), len(F)); m.addSubModel(np.asarray(V, float), np.asarray(F, np.int32)); m.endModel()
    return fcl.CollisionObject(m, fcl.Transform())
skins = {n: obj(*(lambda m: (m.vertices, m.faces))(trimesh.load(f'out_V5Q_{n}.stl'))) for n in ('Head', 'Crown', 'Band')}
GROUND = -63.2
POSES = {'standing': None, 'belly': (60, 80, -154), 'sphinx (info)': None}
lab, q_stand = next(poses(kin))
out = {}
def place(l, q):
    return kin.deltas({l: kin.sc_values(l, q)} if q is not None else {l: q_stand[l]})
for name in POSES:
    res = {}
    for l in kin.legs:
        q = POSES[name]
        if name.startswith('sphinx'): q = (40, -90 if l[0] == 'F' else 90, -154)
        D = place(l, q); low, dmin, wit = 1e9, {}, {}
        for nm, (o, V, F) in meshes.items():
            if not kin.occ[o].startswith(l + '_'): continue
            M = D[o].copy(); M[1, 3] += 10 * (1 if l[1] == 'L' else -1)      # tree is roll_y 68: shift to 78
            Q = V @ M[:3, :3].T + M[:3, 3]; low = min(low, Q[:, 2].min())
            ob = obj(V, F); ob.setTransform(fcl.Transform(M[:3, :3], M[:3, 3]))
            for s, so in skins.items():
                r = fcl.DistanceResult(); d = fcl.distance(ob, so, fcl.DistanceRequest(enable_nearest_points=True), r)
                if d < dmin.get(s, 1e9): dmin[s] = round(float(d), 2); wit[s] = (nm, np.round(r.nearest_points[1], 1).tolist())
        res[l] = dict(lowest_z=round(float(low), 1), above_ground=round(float(low - GROUND), 1), skin_mm=dmin, nearest=wit)
        print(name, l, res[l], flush=True)
    out[name] = res
# ---- gravity moments from the MJCF (link frames at the XML pose = stand 0/30/-60; roll_y 68 does not change moments)
X = ET.parse(str(ROOT / 'export/mjcf/tinfox.xml')).getroot()
def T(el):
    p = np.array([float(v) for v in el.get('pos', '0 0 0').split()]); a = np.array([float(v) for v in el.get('xyaxes', '1 0 0 0 1 0').split()])
    x, y = a[:3], a[3:]; z = np.cross(x, y); M = np.eye(4); M[:3, :3] = np.c_[x, y, z]; M[:3, 3] = p; return M
def Rz(t): c, s = np.cos(t), np.sin(t); M = np.eye(4); M[:2, :2] = [[c, -s], [s, c]]; return M
def walk(el, W, q, acc, chain):
    for b in el.findall('body'):
        Wb = W @ T(b); j = b.find('joint'); ch = chain
        if j is not None and j.get('type') == 'hinge':
            Wb = Wb @ Rz(q.get(j.get('name'), float(j.get('ref', 0))) - float(j.get('ref', 0)))
            ch = chain + [(j.get('name'), Wb[:3, 3].copy(), Wb[:3, 2].copy())]
        i = b.find('inertial')
        if i is not None:
            acc.append((b.get('name'), float(i.get('mass')), (Wb @ np.r_[[float(v) for v in i.get('pos').split()], 1])[:3], ch))
        walk(b, Wb, q, acc, ch)
root = X.find('worldbody').find('body')
def links(q):
    acc = []; walk(root, np.eye(4), q, acc, []); return acc
def knee_pos(l, q):
    return {nm: p for _, _, _, ch in links(q) for nm, p, a in ch}[f'{l}_knee']
g = np.array([0, 0, -9.81]); grav = {}
for l in kin.legs:
    # SolidCraft knee-axis position at the belly pose (relative to the hip point) fixes each MJCF joint's sign
    kj = kin.J[f'{l}_knee']; D = place(l, POSES['belly']); k_sc = (D[kj['a']] @ np.r_[kj['origin'], 1.])[:3]
    hip = np.array([221.9 if l[0] == 'F' else -221.9, 68. if l[1] == 'L' else -68., 0])
    best = None
    for sr, sh, sk in itertools.product((1, -1), repeat=3):
        q = {f'{l}_roll': np.radians(60 * sr), f'{l}_hip': np.radians(80 * sh), f'{l}_knee': np.radians(-154 * sk)}
        err = np.linalg.norm(knee_pos(l, q) * 1000 - hip - (k_sc - hip))
        if best is None or err < best[0]: best = (err, q)
    err, q = best; L = [x for x in links(q) if x[0].startswith(l + '_')]
    r = {}
    for jn in ('roll', 'hip', 'knee'):
        Mj = 0.
        for nm, m, c, ch in L:
            for n_, p, a in ch:
                if n_ == f'{l}_{jn}': Mj += np.dot(np.cross(c - p, m * g), a)
        sgn = np.sign(q[f'{l}_{jn}']) if jn != 'knee' else -np.sign(q[f'{l}_knee'])
        # moment expressed in the robot's convention: + increases roll (outward) / hip / knee value
        r[jn] = round(float(Mj * (1 if q[f'{l}_{jn}'] == 0 else np.sign(q[f'{l}_{jn}']) * (1 if jn != 'knee' else -1) * (1 if jn != 'knee' else -1))), 3)
    mj_sign = {k: int(np.sign(v)) for k, v in q.items()}
    grav[l] = dict(knee_match_mm=round(float(err), 2), mjcf_signs=mj_sign, moment_Nm_mjcf_axis=r,
                   mass_kg=round(sum(m for _, m, _, _ in L), 3))
    print('gravity', l, grav[l], flush=True)
out['gravity_belly'] = grav
json.dump(out, open('belly_v5q.json', 'w'), indent=1)
