"""Assembly sequence for the shoulder-extension body as rendered (symmetric brow): one tub carries every board,
both fans and the sealed duct below a split at z 56; a 20-deep lid carries the T-tracks.
   ../../../.venv/bin/python assembly_sheet.py -> assembly_shoulder.svg"""
import json
from math import cos, sin, radians, sqrt
from pathlib import Path
import small_body as S
HERE = Path(__file__).resolve().parent
L = json.load(open(HERE / 'layout.json'))
PV, D = {k: v['value'] for k, v in L['params'].items()}, L['derived']
B = {b['n']: b for b in L['boxes']}
SPLIT, ROOF, FLR, BIN = 56.0, PV['roof'], D['floor'], D['belly_in']
XP, DK = PV['pack'][1], PV['deck_z']
SEAT = PV['L2_seat']
A15 = radians(15)
AX, PERP = (cos(A15), -sin(A15)), (sin(A15), cos(A15))

def axq(s0, s1, r):
    c = lambda s, t: (SEAT[0] + s * AX[0] + t * PERP[0], SEAT[2] + s * AX[1] + t * PERP[1])
    return [c(s0, -r), c(s1, -r), c(s1, r), c(s0, r)]

def dome():
    import math
    pts = []
    for k in range(0, 31):
        th = math.radians(-90 + 6 * k)
        s, t = 27.5 + 37.5 * math.cos(th), 37.5 * math.sin(th)
        if s >= 26:
            pts.append((SEAT[0] + s * AX[0] + t * PERP[0], SEAT[2] + s * AX[1] + t * PERP[1]))
    return pts

PIECES = {
    'frame': [('rect', (-173.8, -46, -160.8, 49.25), 'frame'), ('rect', (160.8, -46, 173.8, 49.25), 'frame'),
              ('rect', (-160.8, -45.2, -121.25, 45.2), 'can'), ('rect', (121.25, -45.2, 160.8, 45.2), 'can'),
              ('rect', (-160.8, FLR, 160.8, BIN), 'deck')],
    'tub': [('poly', [(-119, BIN), (119, BIN), (119, SPLIT), (XP, SPLIT), (XP, DK[0]), (-119, DK[0])], 'shell')],
    'core': [('box', 'PDN core'), ('box', 'Core sink'), ('box', 'Rear breakout'), ('box', 'Front breakout')],
    'pdn2': [('box', 'PDN2'), ('box', 'Orange Pi'), ('box', 'Inlet fan'), ('box', 'Exhaust fan')],
    'deck': [('rect', (-173.8, DK[0], XP, DK[1]), 'deck'), ('rect', (-192.5, DK[1], XP, DK[1] + 4), 'shell')],
    'logic': [('box', 'Logic'), ('box', 'Logic sink')],
    'lid': [('poly', [(XP, SPLIT), (119, SPLIT), (119, 50), (172, 50), (172, ROOF), (XP, ROOF)], 'shell'),
            ('rect', (PV['track_x'][0], ROOF - PV['dado'], PV['track_x'][1], ROOF), 'track')],
    'head': [('poly', [(174, 76), (215, 76), (270, 75), (300, 75), (300, 58), (270, 64), (215, 60), (174, 50)], 'shell'),
             ('poly', axq(-3, 12, 43.5), 'shell'), ('poly', axq(0, 26, 37.5), 'camera'), ('poly', dome(), 'camera')],
    'nose': [('poly', [(96, -36.5), (130, -46.5), (158, -46.5), (187.5, -46.5), (187.5, -75), (158, -75),
                       (130, -56.5), (96, FLR)], 'shell'), ('rect', (186.5, -71.8, 188, -47.8), 'camera')],
    'rear': [('rect', (-191, -40, -173.8, DK[0]), 'shell')],
    'packs': [('box', 'Pack+1')],
}

def draw_piece(s, P, items, dx=0.0, dz=0.0, cls_override=None):
    for kind, geo, *c in items:
        if kind == 'box':
            b = B[geo]
            a, e = P(b['a'][0] + dx, b['a'][2] + dz), P(b['b'][0] + dx, b['b'][2] + dz)
            s.rect(*a, *e, cls_override or b['kind'], 1.5 if b['kind'] in ('fan', 'pack') else 0)
        elif kind == 'rect':
            x0, z0, x1, z1 = geo
            s.rect(*P(x0 + dx, z0 + dz), *P(x1 + dx, z1 + dz), cls_override or c[0])
        else:
            s.poly([P(x + dx, z + dz) for x, z in geo], cls_override or c[0])

STEPS = [
    ('1  Frame', ['frame'], [], 'End frames with roll drums and legs (legs not drawn); the 1/8 in floor sheet ties '
     'them, with a belly hatch under the core.'),
    ('2  Tub, breakouts, core', ['frame'], [('tub', 0, 55), ('core', 0, 110)],
     'Tub drops between the drums onto the floor flange (6 M3). Breakouts stand at the tub ends; the core goes in '
     'face down, its plugs made through the belly hatch.'),
    ('3  PDN2, fans, Orange Pi', ['frame', 'tub', 'core'], [('pdn2', 0, 95)],
     'PDN2 slides down the right wall slot, fins outboard as the duct wall; fans fit wall pockets from outside '
     'behind filter covers; Orange Pi on standoffs; leg leads through the frame gates.'),
    ('4  Deck, dock, logic', ['frame', 'tub', 'core', 'pdn2'], [('deck', 0, 70), ('logic', 0, 70)],
     'Rear deck and dock tray onto the rear frame lands and the tub posts. Logic board onto the tub ledge at z 46, '
     'over the front breakout; it is the last board in.'),
    ('5  Lid with T-tracks', ['frame', 'tub', 'core', 'pdn2', 'deck', 'logic'], [('lid', 0, 70)],
     'Lid, 20 deep, tracks fitted beforehand from inside; 4 M3 into the deck front edge and the front-frame land. '
     'Tongue in the tub rim locates the sides.'),
    ('6  Head, nose, closure, packs', ['frame', 'tub', 'core', 'pdn2', 'deck', 'logic', 'lid'],
     [('head', 40, 40), ('nose', 45, -25), ('rear', -35, 0), ('packs', -70, 0)],
     'Brow, collar and L2 bolt to the front-frame land (4 M4), ahead of the lid edge, so the lid lifts without '
     'touching the L2. Nose with the camera; rear closure; packs slide on from the rear.'),
]

def wrap(t, n=46):
    out, line = [], ''
    for w in t.split():
        if len(line) + len(w) + 1 > n:
            out.append(line); line = w
        else:
            line = (line + ' ' + w).strip()
    return out + [line]

K = 0.40
PW, PH = 260, 235
s = S.Svg(0, -2 * PH - 290, 3 * PW + 10, 2 * PH + 320)
for i, (title, old, new, note) in enumerate(STEPS):
    col, row = i % 3, i // 3
    ox, oy = 5 + col * PW + 95, -row * PH - 140
    P = lambda x, z, ox=ox, oy=oy: (ox + K * x, oy + K * z)
    for name in old:
        draw_piece(s, P, PIECES[name])
    for name, dx, dz in new:
        draw_piece(s, P, PIECES[name], dx, dz)
        if dx or dz:
            items = PIECES[name]
            xs = []
            for kind, geo, *c in items:
                if kind == 'box':
                    xs.append(((B[geo]['a'][0] + B[geo]['b'][0]) / 2, B[geo]['a'][2]))
                elif kind == 'rect':
                    xs.append(((geo[0] + geo[2]) / 2, geo[1]))
                else:
                    xs.append((sum(p[0] for p in geo) / len(geo), min(p[1] for p in geo)))
            cx, cz = xs[0]
            s.line([P(cx + dx, cz + dz - 2), P(cx + dx * 0.15, cz + dz * 0.15)], 'flow')
    s.text(ox - 90, oy + 100, title, 'n')
    for j, ln in enumerate(wrap(note)):
        s.text(ox - 90, oy - 50 - 11 * j, ln, 'm')
    s.rect(ox - 95, oy - 102, ox - 95 + PW - 6, oy + 112, 'ref')
# section at x = 0: why the split at z 56 matters
ox, oy = 85, -2 * PH - 215
P = lambda y, z: (ox + 0.85 * y, oy + 0.85 * z)
sec = S.section_outline(S.V, *S.derive(S.V)[:1], 0.0) if False else None
import forms_small as FS
h = FS.half('shoulder', 0.0, -1)
s.poly([P(y, z) for y, z in h] + [P(-y, z) for y, z in reversed(h)], 'shell')
for n in ('PDN core', 'Core sink', 'PDN2', 'Orange Pi'):
    b = B[n]; s.rect(*P(b['a'][1], b['a'][2]), *P(b['b'][1], b['b'][2]), b['kind'])
for n in ('Logic', 'Inlet fan', 'Exhaust fan'):
    b = B[n]; s.rect(*P(b['a'][1], b['a'][2]), *P(b['b'][1], b['b'][2]), 'ref')
for z, lab, cls, dv in ((SPLIT, 'shoulder split z 56: above both fans and the logic ledge', 'seam', 22),
                        (30.0, 'crown chine z 30: crosses both fans', 'old', 2),
                        (23.0, 'keel line z 23 at x 0 (16 to 38): crosses both fans', 'old', -18)):
    s.line([P(-80, z), P(80, z), (P(80, z)[0] + 12, P(80, z)[1] + dv)], cls)
    s.text(P(80, z)[0] + 15, P(80, z)[1] + dv - 3, lab, 'm')
s.text(ox - 75, oy + 85, 'Section x = 0, fans and logic projected (dashed)', 'n')
# service table
tx, ty = 470, -2 * PH - 140
rows = [('Logic board', 'lid (4 M3)'), ('PDN2 plugs', 'lid; a later Jetson comes out first'),
        ('Core plugs', 'belly hatch (4 M3), robot on its back'),
        ('Front breakout', 'lid, then logic board; or a belly hatch'), ('Rear breakout', 'belly, under the deck'),
        ('Fan or filter', 'flank filter cover (2 M3); fan slides out'), ('L2', 'brow and collar (4 M4), lid stays')]
s.text(tx, ty, 'Service: what comes off', 'n')
for j, (a, b) in enumerate(rows):
    s.text(tx, ty - 14 * (j + 1), a, 'm')
    s.text(tx + 85, ty - 14 * (j + 1), b, 'm')
s.text(8, 4, 'Shoulder extension, symmetric brow: assembly sequence', 'h')
s.text(8, -10, 'Side elevation at 0.4 scale; each new part is drawn displaced along its insertion path. Legs not drawn.', 'm')
s.save(HERE / 'assembly_shoulder.svg', 'Assembly sequence, shoulder extension')
