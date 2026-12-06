"""Machined-variant split for the neck and head shell (note only; the printed parts stay one piece): a cap / body split on
the plane through the shoulder start, Z = ztop(x) - RSH (16 below the rising top line), checked with the same straight-tool
reach test as audit_v8.py (setup directions +-X, +-Y, +-Z, head also +-L2 axis)."""
import json, math, numpy as np, trimesh
P = json.load(open('body_v8_params.json')); b = math.radians(P['BETA']); AX = np.array([math.cos(b), 0, -math.sin(b)])
ZPK, KTOP, X0, RSH = P['ZPK'], P['KTOP'], 146.25, 16.0
nrm = np.array([-KTOP, 0, 1.0]); nrm /= np.linalg.norm(nrm); org = np.array([X0, 0, ZPK - RSH])
BASE = [np.array(v, float) for v in ([1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1])]
import itertools
TILT = [np.array(v, float) / np.linalg.norm(v) for v in itertools.product((-1, 0, 1), repeat=3) if sum(map(abs, v)) >= 2]   # 45 deg setups (edges, corners)
TILT += [np.array([math.sin(math.radians(30)) * c, math.sin(math.radians(30)) * s_, sz * math.cos(math.radians(30))]) for sz in (1, -1) for c, s_ in ((1, 0), (-1, 0), (0, 1), (0, -1))]   # 30 deg off +-Z
def reach(m, dirs):
    pts, fi = trimesh.sample.sample_surface_even(m, 12000); nr = m.face_normals[fi]; ok = np.zeros(len(pts), bool)
    for d in dirs:
        idx = np.where((nr @ d >= -0.02) & ~ok)[0]
        if not len(idx): continue
        o = pts[idx] + nr[idx] * 0.2 + d * 0.05; hit = np.zeros(len(idx), bool)
        for i in range(0, len(idx), 3000): hit[i:i + 3000] = m.ray.intersects_any(o[i:i + 3000], np.repeat(d[None], len(o[i:i + 3000]), 0))
        ok[idx[~hit]] = True
    un = pts[~ok]
    return round(100 * (~ok).mean(), 2), (un.min(0).round(1).tolist(), un.max(0).round(1).tolist()) if len(un) else None
R = dict(split_plane=dict(origin=org.round(2).tolist(), normal=nrm.round(5).tolist(), line='Z = ztop(X) - 16: the shoulder start, parallel to the rising top line'))
for n, extra in (('Neck', []), ('HeadShell', [AX, -AX])):
    m = trimesh.load(f'out/{n}.stl'); R[n] = {'one_piece': reach(m, BASE + extra), 'one_piece_with_45deg_setups': reach(m, BASE + extra + TILT)}
    for part, s in (('cap', 1), ('body', -1)):
        pc = trimesh.intersections.slice_mesh_plane(m, s * nrm, org, cap=False)
        R[n][part] = reach(pc, BASE + extra); R[n][part + '_with_45deg_setups'] = reach(pc, BASE + extra + TILT)
    print(n, R[n], flush=True)
json.dump(R, open('cnc_split.json', 'w'), indent=1)
