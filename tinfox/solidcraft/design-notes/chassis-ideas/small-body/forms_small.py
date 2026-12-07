"""Exterior forms on the small body (layout.json from small_body.py): crowned shoulders, continuous keel,
shoulder extension, and the tube body (outer-half tubes and full tubes), all with the drums drawn true size.

Reuses the projection, painter and L2/collar helpers of sketch_forms.py (copied from ../). Each form is a
half-section built from a few named values and resampled to a fixed point count, so rings loft.

  ../../../.venv/bin/python forms_small.py         -> form_<key>_{side,plan,iso,front}.svg, forms_checks.json
  ../../../.venv/bin/python forms_small.py --sweep -> also runs the continuous leg-sweep distance on every surface
"""
import json, sys
from math import atan2, cos, pi, sin, sqrt, radians
from pathlib import Path
from itertools import pairwise
import sketch_forms as F

HERE = Path(__file__).resolve().parent
L = json.load(open(HERE / 'layout.json'))
D, PV = L['derived'], {k: v['value'] for k, v in L['params'].items()}
HO, ROOF, FL = D['half_out'], PV['roof'], D['floor']
DECK = PV['deck_z'][1]
XP = PV['pack'][1]
SX = PV['shell_x']
ZUP = PV['upper_z0']
FO = PV['frame_out_x']
RY = PV['roll_y']
CAN_R, CAN_X0, FI = PV['can_r'], PV['can_x0'], PV['frame_in_x']
TUBE_R = 46.6          # PDN2 envelope half-diagonal 43.2 + 1 air + 2.4 skin; 1.4 proud of the 45.2 drum barrel
F.NECK_SEAT = tuple(PV['L2_seat'])
XS, ZS = PV['L2_seat'][0], PV['L2_seat'][2]

# Head: a flat-backed collar (the tapered rear of the earlier collar was what met the thigh) under a short broad
# brow whose top continues the roof. headtest2: closest seat x 313.6 at z 30-34, binding the collar's lower side.
def collar_flat(key=None):
    return [F.axis_ring(s, r) for s, r in ((-3, 40.5), (0, 43.5), (6, 43.45), (11, 42.5), (12, 41.5))]
F.collar_rings = collar_flat
N = 44                                 # points per half-section

BROW_R = 6.0
NECKS = {
    'center': F.Neck('center', 'Brow', ((174, 0, 46, 47, 76), (215, 0, 40, 60, 76), (XS - 44, 0, 34, 64, 75),
                                       (XS - 14, 0, 26, ZS + 26, ZS + 43)), BROW_R),
    # shoulder extension: the brow grows out of the left shoulder and swings to the centred head
    'offset': F.Neck('offset', 'Left shoulder brow', ((172, 20, 40, 47, 76), (215, 10, 38, 60, 76),
                                                   (XS - 44, 2, 34, 64, 75), (XS - 14, 0, 26, ZS + 26, ZS + 43)), BROW_R),
}
# Stereo camera nose: a keel lofted out of the belly under the front drums and frame; the camera glass is its face.
CAMC = PV['camera']
NOSE = ((96, 0, 50, FL, FL + 14), (130, 0, 47.5, FL - 6, -46.5), (158, 0, 46.5, CAMC[3] - 3.2, -46.5),
        (CAMC[1] + 1.0, 0, 46.0, CAMC[3] - 3.2, -46.5))

# ---------------------------------------------------------------- path primitives -> resampled half-sections
def bez(a, b, c, d, n=14):
    return F.bezier(a, b, c, d, n)[1:]

def arc(cy, cz, r, a0, a1, n=24):
    return [(cy + r * cos(radians(a0 + (a1 - a0) * k / n)), cz + r * sin(radians(a0 + (a1 - a0) * k / n)))
            for k in range(1, n + 1)]

def resample(pts, n=N):
    seg = [sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2) for a, b in pairwise(pts)]
    tot = sum(seg)
    out, acc, i = [], 0.0, 0
    for k in range(n):
        s = tot * k / (n - 1)
        while i < len(seg) - 1 and acc + seg[i] < s:
            acc += seg[i]; i += 1
        t = 0 if seg[i] == 0 else (s - acc) / seg[i]
        a, b = pts[i], pts[i + 1]
        out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out

def taper(x, start=100.0, end_w=46.0):
    """Plan half-width of the upper body over the front cans: G1 easing from HO to the neck-root land."""
    if x <= start:
        return HO
    t = min(1, (x - start) / (FO - start))
    return HO - (HO - end_w) * (1 - cos(pi * t)) / 2

def keel_z(x):
    return 8 + 30 * min(1, max(0, (x + 119) / 238))

# ---------------------------------------------------------------- half-sections per form, y >= 0
def half(key, x, side=1):
    full = abs(x) <= SX + 1e-6 or (key.startswith('tube') and abs(x) <= CAN_X0 - 0.2)
    dock = x <= XP + 1e-6
    top = DECK if dock else ROOF
    W = HO
    if x > 0:
        W = taper(x, 150.0 if (key == 'shoulder' and side > 0) else 100.0,
                  60.0 if (key == 'shoulder' and side > 0) else 46.0)
    if key == 'crown':
        Fl, zc = min(46.0, W - 14), 30.0
        if dock:
            p = [(0, top), (97.5, top), *arc(97.5, top - 4.5, 4.5, 90, -40, 6),
                 *bez((100.9, top - 7.4), (92, 37), (W + 2, 36), (W, zc))]
        else:
            p = [(0, top), (Fl, top), *bez((Fl, top), (Fl + .72 * (W - Fl), top), (W, zc + .78 * (top - zc)), (W, zc))]
        p += bez((W, zc), (W - 1, zc - 30), (W - 9, FL + 6), (52, FL)) + [(0, FL)]
    elif key == 'keel':
        zk = keel_z(x)
        Fl = min(52.0, W - 12)
        if dock:
            p = [(0, top), (98, top), *arc(98, top - 2.5, 2.5, 90, -90, 6), (W + 6, top - 5),
                 *bez((W + 6, top - 5), (W + 1, top - 5), (W, top - 8), (W, top - 12))]
        else:
            p = [(0, top), (Fl, top), *bez((Fl, top), (Fl + 9, top), (W - 4, top - 4), (W - 5, top - 16))]
        p += [(W, zk)] + bez((W, zk), (W, zk - .55 * (zk - FL)), (W - 8, FL), (54, FL)) + [(0, FL)]
    elif key == 'shoulder':
        Fl = min(56.0, W - 12)
        if dock:
            p = [(0, top), (99, top), *arc(99, top - 3, 3, 90, -60, 6), (W + 3, 44), (W, 38)]
        else:
            p = [(0, top), (Fl, top), *bez((Fl, top), (Fl + .6 * (W - Fl), top), (W, top - 7), (W, top - 20))]
        p += [(W - 7, FL + 14)] + bez((W - 7, FL + 14), (W - 8, FL + 4), (W - 12, FL), (56, FL)) + [(0, FL)]
    elif key == 'tube_half':
        Fl = min(48.0, W - 14)
        if dock:
            p = [(0, top), (97, top), *arc(97, top - 2.5, 2.5, 90, -90, 6), (78, top - 5), (HO, 47.5)]
        else:
            p = [(0, top), (Fl, top), *bez((Fl, top), (Fl + .6 * (W - Fl), top), (W, top - 8), (W, top - 22))]
        zt = sqrt(TUBE_R ** 2 - (HO - RY) ** 2)
        a0 = atan2(zt, HO - RY) * 180 / pi
        p += [(HO, zt)] + arc(RY, 0, TUBE_R, a0, -90, 30) + bez((RY, -TUBE_R), (60, -TUBE_R), (52, FL), (44, FL)) + [(0, FL)]
    elif key == 'tube_full':
        Wu = 57.4                                   # logic 55 + skin: the narrowest upper body that shows the tube tops
        Fl = min(42.0, Wu - 12)
        if dock:
            p = [(0, top), (97, top), *arc(97, top - 2.5, 2.5, 90, -90, 6), (78, top - 5), (Wu, 47.5)]
        else:
            p = [(0, top), (Fl, top), *bez((Fl, top), (Fl + .6 * (Wu - Fl), top), (Wu, top - 8), (Wu, top - 18))]
        zt = sqrt(TUBE_R ** 2 - (Wu - RY) ** 2)
        a0 = atan2(zt, Wu - RY) * 180 / pi
        yk = 22.0
        a1 = -180 + atan2(sqrt(TUBE_R ** 2 - (RY - yk) ** 2), RY - yk) * 180 / pi
        p += [(Wu, zt)] + arc(RY, 0, TUBE_R, a0, a1 - 0.0 if a1 < a0 else a1, 40)
        p += [(yk, FL + 6)] + arc(yk - 6, FL + 6, 6, 0, -90, 4) + [(0, FL)]
    pts = resample(p)
    if not full:
        # over the cans only the upper body continues; tube flanks stop at the drums
        ycap = {'tube_half': W, 'tube_full': 57.4}.get(key, 1e9) if not dock else 1e9
        pts = [(min(y, ycap), max(z, ZUP)) for y, z in pts]
    return pts

def ring(key, x):
    """Closed section at x: +y half then the -y half reversed; the shoulder form is asymmetric ahead of x 0."""
    r = [(x, y, z) for y, z in half(key, x, 1)]
    l = [(x, -y, z) for y, z in half(key, x, -1)]
    # Use a small front cut-back of the shell centre (as sketch_forms) so the front face reads as one land.
    return [*r, *reversed(l)]

def stations(key):
    xe = CAN_X0 - 0.2 if key.startswith('tube') else SX
    xs = [-FO, -160.0, -140.0, -xe - 0.01, -xe, -100.0, -80.0, XP, XP + 0.01, -30.0, 0.0, 30.0, 60.0, 90.0, 100.0,
          110.0, xe, xe + 0.01, 130.0, 140.0, 150.0, 160.0, 167.0, FO]
    return sorted(xs)

def rings_for(key):
    out = []
    for x in stations(key):
        if abs(x - XP) < 0.006:
            pass
        out.append(ring(key, x))
    return out

# ---------------------------------------------------------------- fixed parts drawn true size
def cylinder_x(x0, x1, cy, cz, r, n=40):
    return [[(x, cy + r * cos(2 * pi * k / n), cz + r * sin(2 * pi * k / n)) for k in range(n)] for x in (x0, x1)]

def drums():
    out = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            x0, x1 = sorted((sx * CAN_X0, sx * FI))
            out.append(cylinder_x(x0, x1, sy * RY, 0, CAN_R))
    return out

def box_rings(a, b, r=2.0):
    return F.rounded_box(a, b, r)

TONES = dict(F.TONES, drum=(92, 99, 104), frame=(170, 177, 176), tube=(198, 205, 200))
FORMS = [
    ('crown', 'Crowned shoulders', 'A flat track band rolls over broad shoulders to a chine at z 30 and a recessed belly.', 'center'),
    ('keel', 'Continuous keel', 'One flank line rises from under the packs into the neck; the dock is a thin shelf.', 'center'),
    ('shoulder', 'Shoulder extension', 'The left shoulder runs forward into the head brow; the right closes round the C1 land.', 'offset'),
    ('tube_half', 'Tube body, outer-half tubes', 'Flanks are tubes coaxial with the drums; the body side sits 1.4 outboard of their axes.', 'center'),
    ('tube_full', 'Tube body, full tubes', 'Whole tubes on the drum axes, a keel between them; the boards no longer fit (red).', 'center'),
]

def edges(sheet, key, body):
    """Feature lines: chine/keel crease, lid split, belly split, tracks, vents."""
    view = sheet.view
    if view in ('side', 'iso'):
        far = view == 'side'
        # the widest line of each full section (chine, keel line or tube equator), traced along the shell
        tr = []
        for r in body:
            x = r[0][0]
            if abs(x) > SX + 0.5 or abs(abs(x) - SX) < 0.005 and x < 0 and r[N // 2][2] >= ZUP - 1e-6:
                continue
            halfpts = [p for p in (r[N:] if far else r[:N]) if p[2] < 44.0]
            if not halfpts:
                continue
            tr.append(min(halfpts, key=lambda p: p[1]) if far else max(halfpts, key=lambda p: p[1]))
        if len(tr) > 1:
            sheet.draw(tr, 'edge')
        split = {'crown': 41, 'keel': 50, 'shoulder': 48, 'tube_half': 50, 'tube_full': 52}[key]
        line = [(x, (-1 if far else 1) * (taper(x) if x > 0 else HO) - (0 if far else 0), split)
                for x in (XP + 1, 0, 60, 100, 115)]
        sheet.draw(line, 'split')
    if view in ('plan', 'iso'):
        for y in (-PV['track_y'], PV['track_y']):
            z = ROOF + .09
            a, b = PV['track_x']
            sheet.draw([(a, y - 9.525, z), (b, y - 9.525, z), (b, y + 9.525, z), (a, y + 9.525, z)], 'track', True)
    if view in ('side', 'iso'):
        ys = -HO - .2 if view == 'side' else HO + .2
        if key.startswith('tube'):
            ys = -(RY + TUBE_R) - .2 if view == 'side' else (RY + TUBE_R) + .2
        # inlet (front left) and exhaust (rear right) grilles of the 60 mm fan layout
        xs = range(-114, -58, 7) if view == 'side' else range(52, 104, 7)
        for x in xs:
            sheet.draw(((x, ys, -10), (x, ys, 36)), 'vent')

def scene(key, label, desc, neckkey, view):
    sheet = F.Sheet(f'form_{key}_{view}', f'{label} / ' + dict(side='Side elevation', plan='Plan',
                    iso='Front three-quarter', front='Front elevation')[view], view)
    if view in F.SOURCE_SHAPES:
        svg, cls = F.SOURCE_SHAPES[view]
        import xml.etree.ElementTree as ET
        for el in ET.parse(HERE.parent / svg).getroot().iter(F.NS + 'polygon'):
            if el.get('class') == cls:
                sheet.g.append(f'<polygon class="leg" points="{el.attrib["points"]}"/>')
        if view in ('side', 'front'):
            x, y, w, h = sheet.bounds
            sheet.flat_line(((x + 14, -297.4), (x + w - 14, -297.4)), 'dim')
    body = rings_for(key)
    neck = NECKS[neckkey]
    nr = [F.ring_neck(r, neck.radius) for r in F.subdivide(neck.sections, 9)]
    col = F.collar_rings(neckkey)
    faces = F.surface(body, TONES['tube' if key.startswith('tube') else 'shell'])
    faces += F.surface(nr, TONES['neck'], caps=False) + F.surface(F.join_for_neck(nr, col), TONES['neck'], caps=False)
    faces += F.surface(col, TONES['neck'], caps=False) + F.surface(F.collar_interior(), TONES['base'], order=-1, caps=False)
    faces += F.surface([col[-1], F.collar_interior()[-1]], TONES['neck'], caps=False)
    faces += F.surface(F.l2_base(), TONES['base']) + F.surface(F.l2_arch(), TONES['cap'])
    for d in drums():
        faces += F.surface(d, TONES['drum'], order=-1)
    px0, px1, py0, py1, pz0, pz1 = PV['pack']
    for yp in (-1, 1):
        y0, y1 = sorted((py0 * yp, py1 * yp))
        faces += F.surface(F.rounded_box((px0, y0, pz0), (px1, y1, pz1), 3), TONES['pack'])
    c = PV['camera']
    nose = [F.ring_neck(r, 8) for r in F.subdivide(NOSE, 8)]
    faces += F.surface(nose, TONES['tube' if key.startswith('tube') else 'shell'])
    if view != 'plan':
        faces += F.surface(F.rounded_box((c[1] + 0.9, -c[2], c[3]), (c[1] + 1.3, c[2], c[4]), 5), TONES['pane'])
    sheet.faces(faces)
    # End frames as dashed outlines: they are 194 wide, wider than the new body, and are drawn as placeholders
    for sx in (-1, 1):
        x0, x1 = sorted((sx * FI, sx * FO))
        fr = box_rings((x0, -97, PV['frame_z'][0]), (x1, 97, PV['frame_z'][1]), 3)
        sheet.flat_line(F.outline(fr, view), 'ref', True)
    edges(sheet, key, body)
    if view == 'side':
        sheet.flat_line(F.outline(F.l2_base(), view), 'edge', True)
        sheet.flat_line(F.outline(F.l2_arch(), view), 'edge', True)
    if view in ('plan', 'iso', 'front'):
        for y in (-16, 16):
            r = sqrt(37.5 ** 2 - y * y)
            curve = [F.ax(27.5 + r * sin(t), y, -r * cos(t)) for t in (k * pi / 24 for k in range(25))]
            if view == 'iso':
                curve = [p for p in curve if p[2] >= 20]
            sheet.draw(curve, 'edge')
    if key == 'tube_full' and view == 'front':
        # the board envelopes that leave the full-tube section
        z0, pt = D['z_c0'], D['plate_top']
        sheet.flat_line(((-65, z0), (65, z0), (65, pt), (-65, pt)), 'alt', True)
        sheet.flat_line(((-66, pt + 1), (-25, pt + 1), (-25, D['under_track']), (-66, D['under_track'])), 'alt', True)
        sheet.g.append(f'<polygon points="-65,{z0:.1f} -20,{z0:.1f} -20,{pt:.1f} -65,{pt:.1f}" '
                       f'fill="#d2553a" fill-opacity=".25"/>')
    if view == 'front':
        # the mid-body section behind the drums, so the section language reads in this view
        sec = ring(key, 0.0)
        sheet.flat_line([(y, z) for _, y, z in sec], 'edge', True)
        sheet.text(-60, -100, 'Heavy line: section at x = 0, behind the drums', 'note')
    sub = dict(side='Stand pose · x forward → · z up ↑', plan='Stand pose · x forward → · y left ↑',
               front='Stand pose · y left → · z up ↑', iso=desc)[view]
    sheet.save(sub)
    return body, nr, col

def sweep_points(key, neckkey):
    body = rings_for(key)
    neck = NECKS[neckkey]
    nr = [F.ring_neck(r, neck.radius) for r in F.subdivide(neck.sections, 4)]
    col = F.collar_rings(neckkey)
    parts = {'body': body, 'brow': nr + F.join_for_neck(nr, col), 'collar': col, 'L2': F.l2_base() + F.l2_arch()}
    parts['camera nose'] = [F.ring_neck(r, 8) for r in F.subdivide(NOSE, 4)]
    return {k: [p for r in v for p in r] for k, v in parts.items()}

if __name__ == '__main__':
    import os
    os.chdir(HERE)
    F.ROOT = HERE
    for key, label, desc, nk in FORMS:
        for view in ('side', 'plan', 'iso', 'front'):
            scene(key, label, desc, nk, view)
    if '--sweep' in sys.argv:
        sys.path.insert(0, '/home/sunil/git/oddstride/tinfox/solidcraft/scratch/body_form/v9')
        sys.argv = sys.argv[:1]
        import numpy as np
        import sweep9
        res = {}
        for key, label, desc, nk in FORMS:
            res[key] = {}
            for part, pts in sweep_points(key, nk).items():
                P = np.array(pts, float)
                d = sweep9.swept(P, step=1.0)
                i = int(np.argmin(d))
                res[key][part] = dict(min=round(float(d[i]), 2), at=[round(float(v), 1) for v in P[i]],
                                      n_below_5_25=int((d < 5.25).sum()))
            print(key, res[key])
        json.dump(res, open(HERE / 'forms_sweep.json', 'w'), indent=1)
