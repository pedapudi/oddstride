import json, math, numpy as np, trimesh
P = json.load(open('body_v8_params.json')); b = math.radians(P['BETA']); ax = np.array([math.cos(b), 0, -math.sin(b)]); nx = np.array([math.sin(b), 0, math.cos(b)])
M = np.array([P['M'][0], 0, P['M'][1]]); hs = trimesh.load('out/HeadShell.stl')
for r in (20, 26, 30):
    for y in (46.0, 50.0):
        o = M + r * nx + np.array([0, y, 0]); loc, _, _ = hs.ray.intersects_location([o], [ax], multiple_hits=True)
        print(r, y, sorted(round(float((l - o) @ ax), 2) for l in loc))
