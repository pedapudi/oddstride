#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Leg removal against the skin: each leg module (every body of the leg, kit pose 0,0,0) moves +1.5 mm along x away
from the body (off the end-frame pilot), then 225 mm outward along (0, side, -0.35) (fastcheck removal path), in
1 mm steps. Its vertices are voxelised at 1 mm and checked against forms/skin.stl: voxels inside the skin and the
smallest distance to it, per leg."""
import sys, json, pathlib
import numpy as np, trimesh
from scipy.spatial import cKDTree
ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "checks"))
import fastcheck as F
HERE = pathlib.Path(__file__).resolve().parent
CACHE = ROOT / "build/fastcheck_cache/b6d69f1b80b22ab6-chord0.05"
S = F.Scene(CACHE); kin = S.kin
sk = trimesh.load(HERE / (sys.argv[1] if len(sys.argv) > 1 else "skin.stl"))
pts, _ = trimesh.sample.sample_surface_even(sk, 400000); tree = cKDTree(pts)
for leg in kin.legs:
    occs = {o for o, n in kin.occ.items() if n.startswith(leg + '_')}
    mov = [i for i in range(len(S.names)) if int(S.occ[i]) in occs]
    vals, _ = kin.clamp(leg, kin.sc_values(leg, (0.0, 0.0, 0.0)), limits=False); D = kin.deltas({leg: vals})
    sx = 1 if kin.J[f'{leg}_roll']['origin'][0] > 0 else -1; sy = kin.side[leg]
    u = np.array([0, sy, -0.35]); u /= np.linalg.norm(u)
    W = np.vstack([S.v[i] @ D[int(S.occ[i])][:3, :3].T + D[int(S.occ[i])][:3, 3] for i in mov])
    vox = set()
    for s in [np.array([sx * d, 0, 0]) for d in np.arange(0, 1.6, .5)] + [np.array([sx * 1.5, 0, 0]) + u * d for d in range(0, 226)]:
        w = W + s
        w = w[np.all((w > sk.bounds[0] - 6) & (w < sk.bounds[1] + 6), axis=1)]
        if len(w):
            vox.update(map(tuple, np.unique(np.floor(w).astype(np.int32), axis=0)))
    if not vox:
        print(leg, "never near the skin"); continue
    a = np.array(sorted(vox), float) + .5
    d, k = tree.query(a)
    near = d < 6
    inside = sk.contains(a[near]).sum() if near.any() else 0
    j = np.argmin(d)
    print(f"{leg}: moving bodies {len(mov)}, voxels near the skin {int(near.sum())}, inside the skin {int(inside)}, "
          f"closest {d[j]:.2f} at {np.round(a[j]).tolist()}")
