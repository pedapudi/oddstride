"""For each scanned lens height, the full static-pose feasibility over lens X 150-420 (1 mm): the static poses
(sphinx, tuck) are not monotonic in X, so derive_cam's forward push can skip a feasible X behind the thigh.
Reads CAM_OUT json, prints the lowest X that passes the monotonic bounds (legs, lane, view) and every static pose."""
import os, json, numpy as np
import derive_cam as d
G = d.GUARD + d.WALL
for r in json.load(open(os.environ.get('CAM_OUT', 'derive_cam_80_94.json'))):
    zL = r['zL']; lo = max(v for k, v in r.items() if k in ('legs', 'lane', 'view') and v is not None)
    ok = [x for x in np.arange(150., 421., 1.) if x >= lo and
          min(float(t.query(d.box(x, zL))[0].min()) for t in d.TREES.values()) >= G]
    stat = {k: round(float(t.query(d.box(ok[0], zL))[0].min()), 1) for k, t in d.TREES.items()} if ok else None
    print(dict(zL=zL, mono=lo, first_ok=ok[0] if ok else None, static=stat), flush=True)
