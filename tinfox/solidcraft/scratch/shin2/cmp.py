#!/usr/bin/env python3
"""compare.py for the shin with the extra deviation bands of scratch/shin2/deviations.json merged in (targets.json is
not edited), plus the deviation binned by z and side.  usage: cmp.py FILE [FILE ...]"""
import sys, json, pathlib, numpy as np
H = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(H.parents[0] / 'leg_form'))
import compare
from shapely.geometry import Polygon
T = json.load(open(compare.H / 'targets.json'))
D = json.load(open(H / 'deviations.json')) if (H / 'deviations.json').exists() else {}
T['functional_deviations'].update({k: v for k, v in D.items() if k.startswith('shin')})
orig_load = json.load
compare.json = type('J', (), {'load': staticmethod(lambda f: T if str(getattr(f, 'name', '')).endswith('targets.json') else orig_load(f))})
sys.argv = ['compare.py', 'shin'] + sys.argv[1:]
compare.main()
# binned report
tgt = Polygon(T['outlines_xz']['shin']); B = compare.silhouette([compare.load(f) for f in sys.argv[2:]])
dev = []
for p in compare.sample(B):
    d = tgt.exterior.distance(p); dev.append((p.x, p.y, d if not tgt.contains(p) else -d))
for p in compare.sample(tgt):
    d = B.exterior.distance(p); dev.append((p.x, p.y, -d if not B.contains(p) else d))
dev = np.array(dev)
print("   z band       front max+/max-     rear max+/max-")
for z1 in range(-130, -330, -10):
    for side, nm in ((1, 'front'), (-1, 'rear')):
        m = (dev[:, 1] <= z1) & (dev[:, 1] > z1 - 10) & (np.sign(dev[:, 0] + 1e-9) == side)
        globals()[nm] = (dev[m, 2].max(), dev[m, 2].min()) if m.any() else (0, 0)
    print(f"   {z1:5d}..{z1-10:5d}   {front[0]:+5.2f} {front[1]:+5.2f}      {rear[0]:+5.2f} {rear[1]:+5.2f}")
