"""DFMA comparison of the four forms on the small body, as the studio renders read them (lid over a lower tub,
centred brow for every form, including a symmetric shoulder extension).
Measures: interior and free volume, the peripheral bay ahead of the packs and whether a Jetson carrier fits,
the print overhang each shell piece needs on its best face, and piece envelopes against a 256 mm cube bed.
   ../../../.venv/bin/python dfma_study.py   -> dfma.json"""
import json, sys
from math import atan2, degrees, hypot
from pathlib import Path
import numpy as np
from matplotlib.path import Path as MPath
HERE = Path(__file__).resolve().parent
sys.argv = sys.argv[:1]
import forms_small as FS
L = json.load(open(HERE / 'layout.json'))
PV, D = {k: v['value'] for k, v in L['params'].items()}, L['derived']
SKIN, BED = PV['skin'], 256.0
BOX = {b['n']: b for b in L['boxes']}
KEYS = ('crown', 'keel', 'shoulder', 'tube_half')

def section(key, x):
    """Closed outer section; the shoulder is taken symmetric (both halves use the plain taper), as rendered."""
    r = FS.half(key, x, -1 if key == 'shoulder' else 1)
    l = FS.half(key, x, -1)
    return [(y, z) for y, z in r] + [(-y, z) for y, z in reversed(l)]

YY, ZZ = np.meshgrid(np.arange(-130, 130, 1.0) + 0.5, np.arange(-60, 90, 1.0) + 0.5)
PTS = np.c_[YY.ravel(), ZZ.ravel()]
def inner_mask(sec):
    """1 mm cells inside the outer section and at least one skin from it."""
    P = MPath(sec)
    m = P.contains_points(PTS)
    if SKIN > 0:
        m &= P.contains_points(PTS, radius=-2 * SKIN) if False else m
        # erode by the skin: a cell stays if all cells within SKIN are inside
        g = m.reshape(YY.shape)
        k = int(np.ceil(SKIN))
        e = g.copy()
        for dy in range(-k, k + 1):
            for dz in range(-k, k + 1):
                if dy * dy + dz * dz <= SKIN * SKIN + 1e-9:
                    e &= np.roll(np.roll(g, dy, 1), dz, 0)
        m = e.ravel()
    return m.reshape(YY.shape)

def box_mask(b, x):
    a, c = b['a'], b['b']
    if not a[0] <= x <= c[0]:
        return np.zeros(YY.shape, bool)
    return (YY >= a[1]) & (YY <= c[1]) & (ZZ >= a[2]) & (ZZ <= c[2])

PARTS = [b for b in L['boxes'] if b['kind'] in ('board', 'sink', 'fan')]
XS = np.arange(-118.5, 119.0, 1.0)             # body between the end walls, 1 mm slices
JET = dict(x=(-55.0, 45.0), y=(-23.0, 66.0), z=(28.0, None))   # bay ahead of the packs, above the Orange Pi

def volumes(key):
    tot = free = bay = 0.0
    bay_h = []
    for x in XS:
        m = inner_mask(section(key, x))
        occ = np.zeros_like(m)
        for b in PARTS:
            occ |= box_mask(b, x)
        tot += m.sum(); free += (m & ~occ).sum()
        if JET['x'][0] <= x <= JET['x'][1]:
            sel = m & ~occ & (YY >= JET['y'][0]) & (YY <= JET['y'][1]) & (ZZ >= 1.3)
            bay += sel.sum()
            # clear height above z 28 across the 79-wide strip y -23..56 (Jetson carrier footprint 100 x 79)
            col = m & ~occ & (YY >= -23) & (YY <= 56) & (ZZ >= 28)
            hs = [col[:, j].sum() for j in range(col.shape[1]) if -23 <= YY[0, j] <= 56]
            bay_h.append(min(hs))
    return dict(interior_L=round(tot / 1e6, 2), free_L=round(free / 1e6, 2),
                bay_free_L=round(bay / 1e6, 3), jetson_strip_min_clear_above_z28=float(min(bay_h)))

def overhang(poly, up, base_tol=0.5):
    """Horizontal run of shell wall shallower than 45 deg from the bed, excluding the face on the bed.
    poly: open profile (y, z) of the outer surface; up = +1 prints as built, -1 prints inverted."""
    zs = [up * z for _, z in poly]
    zb = min(zs)
    run = 0.0
    for (y0, z0), (y1, z1) in zip(poly, poly[1:]):
        dy, dz = abs(y1 - y0), abs(z1 - z0)
        if dy < 1e-9:
            continue
        on_bed = abs(up * z0 - zb) < base_tol and abs(up * z1 - zb) < base_tol
        if not on_bed and dz < dy:
            run += dy
    return run

def split_z(key, x):
    return {'crown': 30.0, 'keel': FS.keel_z(x), 'shoulder': FS.ROOF - 20.0,
            'tube_half': (FS.TUBE_R ** 2 - (FS.HO - FS.RY) ** 2) ** 0.5}[key]

def print_study(key, x=0.0):
    h = FS.half(key, x, 1)
    zs = split_z(key, x)
    lid = [p for p in h if p[1] >= zs - 1e-6]
    tub = [p for p in h if p[1] <= zs + 1e-6]
    out = {'split_z_at_x0': round(zs, 1),
           'lid_depth': round(FS.ROOF - zs, 1), 'tub_depth': round(zs - FS.FL, 1),
           'lid_overhang_per_side_inverted': round(overhang(lid, -1), 1),
           'tub_overhang_per_side_as_built': round(overhang(tub, +1), 1)}
    # widest point must sit on the split line, or a piece hides part of its own wall from its tool direction
    ymax = max(y for y, _ in h)
    zw = [z for y, z in h if y > ymax - 0.3]
    out['widest_z'] = [round(min(zw), 1), round(max(zw), 1)]
    out['widest_on_split'] = min(zw) - 1 <= zs <= max(zw) + 1
    return out

R = {}
for k in KEYS:
    R[k] = dict(volumes(k), **print_study(k))
    if k == 'keel':
        R[k]['split_z_range_lid'] = [round(FS.keel_z(PV['pack'][1]), 1), round(FS.keel_z(119), 1)]
        R[k]['lid_depth_range'] = [round(FS.ROOF - FS.keel_z(119), 1), round(FS.ROOF - FS.keel_z(PV['pack'][1]), 1)]
# outer-half tubes split into separate tube flanks: each flank prints on end (axis vertical)
R['tube_half']['flank_piece_mm'] = [round(2 * FS.CAN_X0 - 0.4, 1), round(FS.TUBE_R + 1.4, 1), round(2 * FS.TUBE_R, 1)]
# envelopes (x, y, z) of the printed pieces common to every form
R['pieces_mm'] = {
    'lid': [round(FS.FO - PV['pack'][1], 1), round(2 * FS.HO, 1), None],
    'tub': [round(2 * FS.SX, 1), round(2 * FS.HO, 1), None],
    'tub_tube_half': [round(2 * FS.CAN_X0, 1), round(2 * (FS.RY + FS.TUBE_R), 1), None],
    'dock tray': [round(PV['pack'][1] - PV['pack'][0], 1), 200.0, 12.0],
    'brow and collar': [round(PV['L2_seat'][0] + 12 - 172, 1), 92.0, 70.0],
    'nose (front closure, camera face)': [round(PV['camera'][1] + 1.3 - 121, 1), 93.0, 100.0],
    'rear closure': [round(-PV['pack'][0] - FS.SX, 1), 138.8, 97.0],
}
R['bed'] = '256 x 256 x 256 (common enclosed FDM class)'
R['notes'] = ('volumes by 1 mm slices x -118.5..118.5 on 1 mm cells, skin 2.4 eroded; parts are the layout boxes; '
              'bay = free cells x -55..45, y -23..66, z >= 1.3; Jetson strip = y -23..56 (against the PDN2 air gap) above z 28')
json.dump(R, open(HERE / 'dfma.json', 'w'), indent=1)
print(json.dumps(R, indent=1))
