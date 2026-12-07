#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Swept leg envelope as a voxel cloud (form-stage inner bound for the skin).

Moves every leg body through the kit's 698 working poses (fastcheck kinematics, limits in force),
keeps the vertices near the body (x within +-340, |y| < 135, z > -110) and voxelises them at 1 mm.
Writes forms/sweep_cloud.npz: pts (N x 3), one per occupied voxel, and leg (N) leg index.
"""
import json, sys, pathlib
import numpy as np
ROOT = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "checks"))
import fastcheck as F

CACHE = ROOT / "build/fastcheck_cache/b6d69f1b80b22ab6-chord0.05"
S = F.Scene(CACHE); kin = S.kin
poses = json.loads(F.KIT_POSES.read_text())["poses"]
uniq = {}
for p in poses:
    for l in kin.legs:
        v, _ = kin.clamp(l, kin.sc_values(l, p["joints_deg"][l]))
        uniq.setdefault(l, set()).add(v)
print({l: len(s) for l, s in uniq.items()})
out = []; legi = []
for li, l in enumerate(kin.legs):
    bodies = [i for i in range(len(S.names)) if S.leg[i] == l]
    sub = {i: S.v[i][:: 4] for i in bodies}
    vox = set()
    for v in uniq[l]:
        D = kin.deltas({l: v})
        for i in bodies:
            T = D[int(S.occ[i])]
            w = sub[i] @ T[:3, :3].T + T[:3, 3]
            m = (np.abs(w[:, 0]) < 340) & (np.abs(w[:, 1]) < 135) & (w[:, 2] > -110)
            if m.any():
                k = np.floor(w[m]).astype(np.int32)
                vox.update(map(tuple, np.unique(k, axis=0)))
    a = np.array(sorted(vox), np.float32) + .5
    out.append(a); legi.append(np.full(len(a), li, np.int8))
    print(l, len(bodies), len(a))
np.savez_compressed(pathlib.Path(__file__).with_name("sweep_cloud.npz"), pts=np.concatenate(out), leg=np.concatenate(legi),
                    legs=np.array(kin.legs))
