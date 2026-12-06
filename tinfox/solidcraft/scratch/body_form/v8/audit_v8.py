"""Print fit on a 256 x 256 x 256 bed (minimum-volume oriented box) and straight-tool access for the v8 custom parts.
Access: surface samples (area-weighted, 12k per part) with their outward normals. A sample is reachable from setup
direction d (tool axis along -d, entering from the +d side) when n.d >= -0.02 (floor or wall, not a face turned away
from the tool) and the ray from the sample toward +d leaves the part without hitting it (the cutter shank's line).
Tool diameter is ignored (narrow pockets need a separate radius check). Directions: +-X, +-Y, +-Z, plus each part's own
axes where it has them (head: the L2 axis and the chin normal). Unreached samples are reported by area and location."""
import json, math, numpy as np, trimesh
P = json.load(open('body_v8_params.json'))
b = math.radians(P['BETA']); AX = np.array([math.cos(b), 0, -math.sin(b)])
PRINT = ['BandL', 'BandR', 'Fence', 'Hat', 'Neck', 'HeadShell', 'HeadHatch']
SHEET = ['BellyPan', 'HatPlate', 'SensorPlate', 'L2Bracket']
MACH = ['RootBlock']
BASE = [np.array(v, float) for v in ([1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1])]
EXTRA = {'HeadShell': [AX, -AX], 'HeadHatch': [AX, -AX]}
R = {'print_fit': {}, 'access': {}}
for n in PRINT + SHEET + MACH + ['GuardBail', 'VisorPane']:
    m = trimesh.load(f'out/{n}.stl')
    T, ext = trimesh.bounds.oriented_bounds(m); e = sorted(ext.tolist())
    R['print_fit'][n] = dict(obb_mm=[round(v, 1) for v in e], aabb_mm=[round(float(v), 1) for v in m.extents], fits_256=bool(e[2] <= 256 and e[1] <= 256))
for n in PRINT + MACH:
    m = trimesh.load(f'out/{n}.stl'); pts, fi = trimesh.sample.sample_surface_even(m, 12000); nrm = m.face_normals[fi]
    dirs = BASE + EXTRA.get(n, [])
    reach = np.zeros(len(pts), bool); by = {}
    for d in dirs:
        ok = nrm @ d >= -0.02
        idx = np.where(ok & ~reach)[0]
        if len(idx):
            o = pts[idx] + nrm[idx] * 0.2 + d * 0.05
            hit = np.zeros(len(idx), bool)
            for i in range(0, len(idx), 3000):
                hit[i:i + 3000] = m.ray.intersects_any(o[i:i + 3000], np.repeat(d[None], len(o[i:i + 3000]), 0))
            reach[idx[~hit]] = True; by[str(d.round(2).tolist())] = int((~hit).sum())
    un = pts[~reach]
    R['access'][n] = dict(unreached_pct=round(100 * (~reach).mean(), 2), dirs_used=by,
                          unreached_bbox=[un.min(0).round(1).tolist(), un.max(0).round(1).tolist()] if len(un) else None,
                          unreached_clusters=[c.round(1).tolist() for c in (trimesh.points.k_means(un, min(4, len(un)))[0] if len(un) >= 4 else un)])
    print(n, R['access'][n], flush=True)
json.dump(R, open('audit_v8.json', 'w'), indent=1); print(json.dumps(R['print_fit'], indent=0))
