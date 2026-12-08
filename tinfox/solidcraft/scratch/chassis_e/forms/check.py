#!/home/sunil/git/oddstride/tinfox/.venv/bin/python
"""Form-stage check of the skin (forms/skin.stl) against its inner bounds and the swept legs.

Inner bounds (saved pose of build/asm_lite_E_e, fastcheck cache): every board, fan, sheet and frame inside the
body needs skin + air from the outer surface (reported as the gap to the outer surface; wanted >= 2.4 skin + 1 air);
the fixed roll cans and housings need 2 mm. The camera reserve is checked where the form puts it (moved behind the
front frame face). The swept legs (forms/sweep_cloud.npz, 698 poses) need 3 mm from the skin.
"""
import json, sys, pathlib
import numpy as np, trimesh, fcl
from scipy.spatial import cKDTree
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "checks"))
import fastcheck_kernels as K
import masters as M

CACHE = ROOT / "build/fastcheck_cache/e2e2199e45edde7c-chord0.05"
INSIDE = ["Floor", "Deck", "Spine", "BellyFan", "Pdn2Booster", "Heatsink", "FanAdapter", "LogicSinkFan", "Core", "CoreCap", "CoreSink", "PDN2", "Logic",
          "LogicSink", "OrangePi", "BreakoutRear", "BreakoutFront", "EndFrame", "EndFrame (2)"]
DRUMS = ["RollHousing", "RollRetainer", "RS06"]


def main(stl="skin.stl"):
    sk = trimesh.load(HERE / stl)
    obj = fcl.CollisionObject(K.bvh(np.asarray(sk.vertices, float), np.asarray(sk.faces)))
    S = json.loads((CACHE / "scene.json").read_text()); z = np.load(CACHE / "meshes.npz")
    rows = []
    for i, b in enumerate(S["bodies"]):
        n = b["name"]; base = n.split(" (")[0]
        if not (n in INSIDE or base in DRUMS):
            continue
        if base in DRUMS and b["occ"] not in (5, 30, 55, 80):
            continue
        v = z[f"v{i}"].astype(float); f = z[f"f{i}"]
        d, r = K.dist(obj, fcl.CollisionObject(K.bvh(v, f)))
        inside = sk.contains(v[:: max(1, len(v) // 400)]).mean()
        need = (M.CAN_GAP - 0.05 if base == "RS06" else 2.0) if base in DRUMS else 3.4
        rows.append((n, round(d, 2), round(float(inside), 2), need, np.round(r.nearest_points[1], 1).tolist() if d > 0 else None))
    # camera reserve where the form puts it: behind the front face, under the floor
    cam = trimesh.creation.box(extents=[18, 85, 24]); cam.apply_translation([M.FO - 3.4 - 9, 0, -62.8])
    d, r = K.dist(obj, fcl.CollisionObject(K.bvh(np.asarray(cam.vertices, float), np.asarray(cam.faces))))
    rows.append(("Camera (moved)", round(d, 2), round(float(sk.contains(cam.vertices).mean()), 2), 3.4, None))
    # can tunnel wall (detailing): the Logic must keep 1 mm of air outside opening r + TUNNEL_T in the can zone
    for i, b in enumerate(S["bodies"]):
        if b["name"] == "Logic":
            v = z[f"v{i}"].astype(float); v = v[(np.abs(v[:, 0]) > M.CAN_X0 - 2) & (np.abs(v[:, 0]) < M.HOUSING_X0)]
            r = np.hypot(np.abs(v[:, 1]) - M.ROLL_Y, v[:, 2]).min()
            rows.append(("Logic to can tunnel wall", round(r - M.CAN_R - M.CAN_GAP - M.TUNNEL_T, 2), 1.0, 1.0, None))
    for row in rows:
        flag = "" if (row[1] >= row[3] and (row[2] > .5 or row[0].split(" (")[0] in DRUMS)) else "  <-- CHECK"
        print(f"{row[0]:28s} gap {row[1]:7.2f}  inside {row[2]:4.2f}  need {row[3]}{flag}  {row[4] or ''}")
    # swept legs
    cl = np.load(HERE / "sweep_cloud.npz")["pts"].astype(float)
    lo, hi = sk.bounds[0] - 5, sk.bounds[1] + 5
    cl = cl[np.all((cl > lo) & (cl < hi), axis=1)]
    pts, _ = trimesh.sample.sample_surface_even(sk, 400000)
    dd, ii = cKDTree(pts).query(cl)
    inside = sk.contains(cl[dd < 8]) if (dd < 8).any() else np.zeros(0, bool)
    print(f"swept legs: {len(cl)} voxels near the skin; inside the skin: {int(inside.sum())}; min distance {dd.min():.2f}")
    order = np.argsort(dd)[:2000]
    seen = []
    for k in order:
        p = cl[k]
        if all(np.linalg.norm(p - q) > 25 for q in seen):
            seen.append(p); print(f"   {dd[k]:6.2f} at {np.round(p, 0).tolist()} skin {np.round(pts[ii[k]], 0).tolist()}")
        if len(seen) >= 6:
            break


if __name__ == "__main__":
    main(*sys.argv[1:])
