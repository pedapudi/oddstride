#!/usr/bin/env python3
"""Side-silhouette deviation of a built leg link from scratch/leg_form/targets.json.

usage: compare.py LINK FILE [FILE ...]      LINK: thigh | shin | foot
  FILE: a built part or composite (.sc, exported to STL with bin/sc), or .stl / .step; all files are unioned.
  Geometry must be in the leg frame with the leg straight (as the part files are built; composites at knee 0).
Reports, per link: max and RMS deviation (mm) of the build outline from the target outline (signed: + build outside
the target, - inside), the same excluding documented `functional_deviations` bands within their bounds, and the
front/rear edge deviation at each target station."""
import sys, json, pathlib, subprocess, tempfile, numpy as np, trimesh
from shapely.geometry import Polygon, LineString, Point, MultiPolygon
from shapely.ops import unary_union
H = pathlib.Path(__file__).resolve().parent; ROOT = H.parents[1]; SC = str(ROOT / 'bin' / 'sc')
def load(path):
    p = pathlib.Path(path)
    if p.suffix == '.sc':
        out = pathlib.Path(tempfile.mkdtemp()) / (p.stem + '.stl')
        subprocess.run([SC, 'run', '--in', str(p), '--out', str(out), '--quiet'], check=True)
        p = out
    m = trimesh.load(str(p), force='mesh')
    return m
def silhouette(meshes):
    polys = []
    for m in meshes:
        tri = m.vertices[m.faces][:, :, [0, 2]]
        a = 0.5 * np.abs((tri[:, 1, 0] - tri[:, 0, 0]) * (tri[:, 2, 1] - tri[:, 0, 1]) - (tri[:, 2, 0] - tri[:, 0, 0]) * (tri[:, 1, 1] - tri[:, 0, 1]))
        polys += [Polygon(t) for t in tri[a > 1e-6]]
    P = unary_union(polys).buffer(0.05).buffer(-0.05)
    return max(P.geoms, key=lambda g: g.area) if isinstance(P, MultiPolygon) else P
def sample(poly, step=0.5):
    ring = LineString(poly.exterior.coords); n = max(int(ring.length / step), 50)
    return [ring.interpolate(ring.length * i / n) for i in range(n)]
def main():
    link, files = sys.argv[1], [a for a in sys.argv[2:] if not a.startswith('--')]
    T = json.load(open(H.parent / 'leg_form' / 'targets.json'))
    dv = H / 'deviations.json'
    if dv.exists() and '--old-bands' not in sys.argv:   # knee_end bands replace the thigh bands of targets.json
        D = json.load(open(dv)); fd = {k: v for k, v in T['functional_deviations'].items() if not k.startswith('thigh')}
        fd.update(D['functional_deviations']); T['functional_deviations'] = fd
    tgt = Polygon(T['outlines_xz'][link]); tb = tgt.exterior
    B = silhouette([load(f) for f in files]); bb = B.exterior
    dev = []
    for p in sample(B):
        d = tb.distance(p); dev.append((p.x, p.y, d if not tgt.contains(p) else -d))
    for p in sample(tgt):                                  # target points the build misses entirely
        d = bb.distance(p); dev.append((p.x, p.y, -d if not B.contains(p) else d))
    dev = np.array(dev)
    bands = [v for k, v in T.get('functional_deviations', {}).items() if k.startswith(link)]
    ok = np.zeros(len(dev), bool)
    for b in bands:
        z1, z0 = max(b['z_range']), min(b['z_range'])
        sd = b.get('side', 'both'); side = 1 if sd == 'front' else -1
        inb = (dev[:, 1] <= z1) & (dev[:, 1] >= z0) & ((sd == 'both') | (np.sign(dev[:, 0] + 1e-9) == side))
        ok |= inb & (dev[:, 2] >= -b.get('max_inside_mm', 0) - 1e-6) & (dev[:, 2] <= b.get('max_outside_mm', 0) + 1e-6)
    a = np.abs(dev[:, 2]); r = np.abs(dev[~ok, 2])
    i = np.argmax(a); j = np.argmax(np.where(ok, 0, a))
    print(f"{link}: build outline vs target  max {a.max():.2f} mm at x {dev[i,0]:.1f} z {dev[i,1]:.1f} ({'outside' if dev[i,2] > 0 else 'inside'}), "
          f"RMS {np.sqrt((dev[:, 2] ** 2).mean()):.2f} mm, max outside {dev[:, 2].max():.2f}, max inside {-dev[:, 2].min():.2f}")
    print(f"   excluding documented deviations ({len(bands)} bands, {ok.sum()} of {len(dev)} samples): max {r.max():.2f} mm "
          f"at x {dev[j,0]:.1f} z {dev[j,1]:.1f}, RMS {np.sqrt((r ** 2).mean()):.2f} mm")
    print("   station    target rear/front     build rear/front     d_rear  d_front   (+ = build wider)")
    for s in T[f'{link}_stations'] if f'{link}_stations' in T else []:
        z = s['z']
        ln = B.intersection(LineString([(-300, z), (300, z)]))
        if ln.is_empty: print(f"   z {z:7.1f}  no build section"); continue
        x0, _, x1, _ = ln.bounds
        print(f"   z {z:7.1f}  {s['x_rear']:7.1f} {s['x_front']:7.1f}      {x0:7.1f} {x1:7.1f}      {s['x_rear'] - x0:+6.1f}  {x1 - s['x_front']:+6.1f}")
if __name__ == '__main__':
    main()
