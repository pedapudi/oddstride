"""Smaller Tinfox body: one internal layout (upright PDN2 + end-frame breakouts), its checks and drawings.

Frame: x forward, y left, z up, mm, DL 56.7 (hips x +-250.25, roll axes y +-68 at z 0), as ../IDEAS.md.
Every derived value below is computed from the named parameters; each parameter carries its basis and whether
the limit behind it is HARD (physics, real parts, leg sweep, pack size and release) or SOFT (our rule of thumb).

  ../../../.venv/bin/python small_body.py          -> layout.json, checks.json, layout_*.svg, pdn2_length.svg, fans.svg
  ../../../.venv/bin/python small_body.py --pdn2 121   (any other PDN2 length; drawings keep the default name)
"""
import html, json, sys
from pathlib import Path
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
UP = HERE.parent
NS = '{http://www.w3.org/2000/svg}'

# ------------------------------------------------------------------ parameters (name: value, kind, basis)
PAR = {
    # fixed interfaces (IDEAS.md common table; params.json)
    'frame_in_x':  (160.8, 'hard', 'end-frame inner face, DL 56.7'),
    'frame_out_x': (173.8, 'hard', 'end-frame outer face'),
    'frame_z':     ((-46.0, 49.25), 'hard', 'end-frame bottom and top (params frame_z0/z1)'),
    'can_x0':      (121.25, 'hard', 'roll-motor can inboard end (gen_v10 CAPX)'),
    'can_r':       (45.2, 'hard', 'roll housing barrel radius about the roll axis (params barrel_r)'),
    'roll_y':      (68.0, 'hard', 'roll axes'),
    'deck_z':      ((49.25, 52.42), 'hard', 'pack bridge under the packs (frame top + plate)'),
    'pack':        ((-190.95, -56.35, 11.0, 97.4, 51.9, 140.8), 'hard', 'two M18 FORGE 8.0 packs, x0 x1 |y|0 |y|1 z0 z1'),
    'pack_slide':  (58.0, 'hard', 'rail travel to free a pack: latch wall to head stop 57.3 (M18-DIMENSIONS) + 0.7'),
    'camera':      ((168.5, 186.5, 42.5, -71.8, -47.8), 'hard', 'stereo camera reserve x0 x1 |y| z0 z1 (view-derived)'),
    # boards (envelopes from layout_compact.json; PDN2 length is the open one)
    'pdn2_L':      (100.0, 'param', 'PDN2 length along x; board being shrunk now; try 90 and 121'),
    'pdn2_H':      (76.0, 'hard', 'PDN2 height standing up, board plus parts on its edge'),
    'pdn2_D':      (41.0, 'hard', 'PDN2 depth across y: 20.5 component side + 1.6 PCB + 19 back-plate fins'),
    'core':        ((116.0, 130.0, 20.5, 1.6, 6.0, 1.6, 25.0), 'hard',
                    'PDN core: x, y, face-down parts, PCB, standoff gap, plate, top sink (58 x 61 patch)'),
    'core_sink':   ((31.0, 89.0, -21.0, 40.0), 'hard', 'core sink patch: core-local x from rear edge, y (layout_compact)'),
    'logic':       ((112.0, 110.0, 15.5, 1.6, 12.5, 19.0), 'hard',
                    'logic: x, y, under-sink, PCB, usual part height, tallest part (Jetson fuse holder)'),
    'opi':         ((65.0, 32.0, 15.0, 1.2, 8.5, 16.85), 'hard', 'Orange Pi: x, y, cooler, PCB, header, header pull'),
    'brk':         ((25.0, 93.0, 76.0), 'hard', 'end breakout zone: x deep, y wide, z tall (91 x 74 PCB on edge)'),
    'fan':         ((60.0, 25.0), 'hard', 'NF-A6x25 PWM baseline: frame and depth'),
    # our own allowances
    'skin':        (2.4, 'soft', 'printed wall'),
    'panel':       (3.175, 'soft', 'belly panel 1/8 in'),
    'gap':         (1.5, 'soft', 'board-to-skin and board-to-board air'),
    'dado':        (9.725, 'hard', 'flush T-track dado depth (19.05 x 9.525 track + 0.2)'),
    'track_boss':  (3.0, 'soft', 'track screw tip and boss below the dado skin'),
    'track_y':     (32.0, 'soft', 'T-track centre lines; owner wants flush track on a flat top'),
    'track_x':     ((-49.0, 110.0), 'soft', 'track run ahead of the packs, behind the C1 land'),
    'roof':        (76.0, 'soft-from-hard', 'roof the L2 head allows with no rise (owner: no saddle): collar top 74 '
                    'just under it; the brow under a 76 roof keeps 9.45 from the leg sweep, so the roof could drop about 4'),
    'shell_x':     (119.0, 'hard', 'lower shell ends 2.25 inboard of the roll cans'),
    'upper_z0':    (47.0, 'hard', 'underside of the parts of the shell that pass over the cans (can top 45.2)'),
    'L2_seat':     ((314.0, 0.0, 32.0), 'hard-limited', 'L2 base, 15 deg down; x is the closest the flat-backed collar '
                    'clears the front thigh at full forward swing (313.6 -> 5.43 >= 5.25, headtest2); was (322, 0, 42)'),
    'C1_seat':     ((145.0, -42.0), 'soft', 'C1 land on the right shoulder, level, on the roof'),
}
V = {k: v[0] for k, v in PAR.items()}
if '--pdn2' in sys.argv:
    V['pdn2_L'] = float(sys.argv[sys.argv.index('--pdn2') + 1])


def derive(V):
    """Stack the boards from the roof down (the roof is the binding top), then derive width and floor."""
    D = {}
    cx, cy, c_dn, c_pcb, c_so, c_pl, c_sink = V['core']
    lx, ly, l_sink, l_pcb, l_part, l_tall = V['logic']
    ox, oy, o_cool, o_pcb, o_hdr, o_pull = V['opi']
    skin, gap, panel = V['skin'], V['gap'], V['panel']
    roof = V['roof']
    # Track bands: the dado skin and its screw bosses set the highest part under a band.
    D['under_track'] = roof - V['dado'] - skin - V['track_boss']
    D['roof_in'] = roof - skin
    # PDN2 (tallest item) stands on the core plate under the right track band.
    pdn2_top = D['under_track']
    pdn2_bot = pdn2_top - V['pdn2_H']
    plate_top = pdn2_bot - 1.0
    pcb_top = plate_top - c_pl - c_so
    z_c0 = pcb_top - c_pcb - c_dn                      # lowest core part
    D['belly_in'] = z_c0 - gap
    D['floor'] = D['belly_in'] - panel
    D['height'] = roof - D['floor']
    # Width: the 130-wide core is the widest item; the upright PDN2 and the fans fit inside its span.
    D['half_in'] = cy / 2 + 2.0                         # 2 = core ledge / air
    D['half_out'] = D['half_in'] + skin
    D['width'] = 2 * D['half_out']
    hi = D['half_in']
    B = []

    def box(n, kind, a, b, note=''):
        B.append(dict(n=n, kind=kind, a=list(map(float, a)), b=list(map(float, b)), note=note))
    # frames, cans, deck, packs
    fz0, fz1 = V['frame_z']
    for s in (-1, 1):
        x0, x1 = sorted((s * V['frame_in_x'], s * V['frame_out_x']))
        box(f'EndFrame{s:+d}', 'frame', (x0, -97, fz0), (x1, 97, fz1))
    d0, d1 = V['deck_z']
    box('PackBridge', 'deck', (-V['frame_out_x'], -97, d0), (V['pack'][1], 97, d1))
    px0, px1, py0, py1, pz0, pz1 = V['pack']
    for s in (-1, 1):
        box(f'Pack{s:+d}', 'pack', (px0, min(s * py0, s * py1), pz0), (px1, max(s * py0, s * py1), pz1))
    # core
    xc0 = -cx / 2
    box('PDN core', 'board', (xc0, -cy / 2, z_c0), (xc0 + cx, cy / 2, plate_top), 'face-down parts, PCB, plate')
    sx0, sx1, sy0, sy1 = V['core_sink']
    box('Core sink', 'sink', (xc0 + sx0, sy0, pcb_top), (xc0 + sx1, sy1, pcb_top + c_sink))
    D['core_pcb'] = (pcb_top - c_pcb, pcb_top)
    D['plate_top'] = plate_top
    # PDN2 on the right (-y) over the sink-free strip; it may not pass under the deck (top above it)
    L = V['pdn2_L']
    p_x0 = V['pack'][1] + 1.35                         # just ahead of the pack bridge front edge
    box('PDN2', 'board', (p_x0, -hi + 1.0, pdn2_bot), (p_x0 + L, -hi + 1.0 + V['pdn2_D'], pdn2_top),
        'upright; fins outboard (duct to the exhaust), components and plugs inboard')
    D['pdn2'] = (p_x0, p_x0 + L)
    # logic over the front breakout and the front cans, ahead of PDN2
    l_pcb_top = D['under_track'] - l_part
    l_x0 = p_x0 + 100.0 + 2.0                          # fixed by the 100 board; longer boards collide (see variants)
    box('Logic', 'board', (l_x0, -ly / 2, l_pcb_top - l_pcb), (l_x0 + lx, ly / 2, l_pcb_top + l_part),
        'PCB and top parts; plugs on top')
    # Its sink patch (layout_compact: 38.5 x 41.5, 7.5 from the rear edge) is turned to the right half, away from
    # the inlet fan under the left edge. Corner standoffs are not modelled.
    box('Logic sink', 'sink', (l_x0 + 7.5, -43.5, l_pcb_top - l_pcb - l_sink), (l_x0 + 46.0, -2.0, l_pcb_top - l_pcb))
    D['logic_pcb'] = (l_pcb_top - l_pcb, l_pcb_top)
    D['logic_tall_top'] = l_pcb_top + l_tall
    # end breakouts, inboard of the roll cans, identical boards turned 180 deg about z (offset 6.5 in y)
    bx, by, bz = V['brk']
    off = 6.5
    box('Rear breakout', 'board', (-115, -by / 2 + off, z_c0), (-115 + bx, by / 2 + off, z_c0 + bz), 'faces +x')
    box('Front breakout', 'board', (115 - bx, -by / 2 - off, z_c0), (115, by / 2 - off, z_c0 + bz), 'faces -x')
    # Orange Pi over the core sink, left of PDN2 (keeps PDN2 plug room)
    o_z0 = pcb_top + c_sink + 1.0
    box('Orange Pi', 'board', (-50, 22, o_z0), (-50 + ox, 22 + oy, o_z0 + o_cool + o_pcb + o_hdr), 'own cooler fan')
    D['opi_pull_top'] = o_z0 + o_cool + o_pcb + o_hdr + o_pull
    # fans: inlet at the front left under the logic edge, exhaust at the rear right under the deck
    f, fd = V['fan']
    l_under = l_pcb_top - l_pcb - 1.0
    box('Inlet fan', 'fan', (47, hi - fd, l_under - f), (47 + f, hi, l_under), 'filtered, blows in')
    box('Exhaust fan', 'fan', (-119, -hi, plate_top), (-119 + f, -hi + fd, plate_top + f), 'pulls the PDN2 fin channel')
    # camera
    c = V['camera']
    box('Stereo camera', 'camera', (c[0], -c[2], c[3]), (c[1], c[2], c[4]))
    D['z_c0'] = z_c0
    return D, B


def overlap(a, b, eps=1e-6):
    return all(a['a'][i] < b['b'][i] - eps and b['a'][i] < a['b'][i] - eps for i in range(3))


def gap3(a, b):
    """Separation along the axis that separates two boxes (0 if they overlap)."""
    g = [max(b['a'][i] - a['b'][i], a['a'][i] - b['b'][i]) for i in range(3)]
    return max(g)


def checks(V, D, B):
    C = {}
    inner = [b for b in B if b['kind'] in ('board', 'fan', 'sink')]
    pairs = []
    for i, a in enumerate(inner):
        for b in inner[i + 1:]:
            if {a['n'], b['n']} in ({'PDN core', 'Core sink'}, {'Logic', 'Logic sink'}):
                continue
            pairs.append((round(gap3(a, b), 2), a['n'], b['n']))
    pairs.sort()
    C['closest_pairs'] = pairs[:8]
    C['overlaps'] = [p for p in pairs if p[0] <= 0]
    # every inside item within the skin, the deck and the roof
    hi, roof_in, belly_in = D['half_in'], D['roof_in'], D['belly_in']
    d0 = V['deck_z'][0]
    worst = []
    for b in [b for b in inner if b['kind'] != 'fan']:
        top_lim = d0 - 1.0 if b['a'][0] < V['pack'][1] else roof_in
        worst.append((b['n'], round(min(hi - max(abs(b['a'][1]), abs(b['b'][1])), top_lim - b['b'][2],
                                         b['a'][2] - belly_in), 2)))
    C['skin_margin'] = sorted(worst, key=lambda t: t[1])
    # cans: boards near |x| > can_x0 must clear the can cylinders
    C['logic_over_can'] = round(D['logic_pcb'][0] - (V['can_r'] ** 2 - (V['roll_y'] - V['logic'][1] / 2) ** 2) ** .5, 2)
    C['under_track'] = round(D['under_track'], 2)
    C['logic_tall_part_below_roof_in'] = round(D['roof_in'] - D['logic_tall_top'], 2)
    C['opi_header_pull_below_roof_in'] = round(D['roof_in'] - D['opi_pull_top'], 2)
    # plug withdrawal: free run from a plug face along its pull direction to the first obstacle
    by = {b['n']: b for b in B}

    def run(src, axis, sign, span_a, span_b, skip=()):
        best = 1e9
        o = [b for b in inner if b['n'] not in skip]
        for b in o:
            if all(b['a'][i] < span_b[i] and span_a[i] < b['b'][i] for i in range(3) if i != axis):
                d = (b['a'][axis] - src) if sign > 0 else (src - b['b'][axis])
                if d >= -1e-6:
                    best = min(best, d)
        return round(best, 1)
    rb, fb, core, p2 = by['Rear breakout'], by['Front breakout'], by['PDN core'], by['PDN2']
    C['plug_room'] = {
        'rear breakout leg outlets (+x)': run(rb['b'][0], 0, 1, rb['a'], rb['b'], ('Rear breakout',)),
        'front breakout leg outlets (-x)': run(fb['a'][0], 0, -1, fb['a'], fb['b'], ('Front breakout',)),
        'PDN2 face, above the core sink (+y)': run(p2['b'][1], 1, 1, [p2['a'][0], 0, 2.0], p2['b'], ('PDN2',)),
        'PDN2 face, lowest 17 mm (+y)': run(p2['b'][1], 1, 1, p2['a'], [p2['b'][0], 0, 1.3], ('PDN2', 'PDN core')),
        'core plugs, belly panel off (-z)': 'open below',
        'logic top plugs, top shell off (+z)': 'open above',
    }
    # pack release: forward path vs the roof step; rearward path over the rear leg silhouette at stand
    pz0 = V['pack'][4]
    C['pack_forward_step'] = round(V['roof'] - pz0, 2)
    legs = side_shapes('leg', 'rounded_tray_side.svg')
    x_lo, x_hi = V['pack'][0] - V['pack_slide'], V['pack'][1] - V['pack_slide']
    zmax = max((y for poly in legs for x, y in poly if x_lo <= x <= x_hi and x < -150), default=-1e9)
    C['pack_rear_slide_over_rear_leg'] = round(pz0 - zmax, 2)
    return C


def side_shapes(cls, svg):
    root = ET.parse(UP / svg).getroot()
    out = []
    for el in root.iter(NS + 'polygon'):
        if el.get('class') == cls:
            out.append([tuple(map(float, p.split(','))) for p in el.get('points').split()])
    return out


# ------------------------------------------------------------------ drawing
STYLE = """
.bg{fill:#faf9f5}.ground{stroke:#a8b6bc;stroke-width:.7}
.leg{fill:#f3f1ec;stroke:#a5a8a2;stroke-width:.9}.ref{fill:none;stroke:#b0b3ad;stroke-width:.8;stroke-dasharray:4 3}
.shell{fill:#e7ebe7;stroke:#23393c;stroke-width:1.4}.shell2{fill:none;stroke:#23393c;stroke-width:1.1}
.frame{fill:#d4dad8;stroke:#6d7f7e;stroke-width:.9}.can{fill:#c9ced0;stroke:#4f5b60;stroke-width:1}
.deck{fill:#cfd6d2;stroke:#4d6262;stroke-width:1}
.pack{fill:#e7e2d7;stroke:#675d49;stroke-width:1.3}
.board{fill:#d9e7d7;fill-opacity:.85;stroke:#487351;stroke-width:1}.sink{fill:#c4ccd2;stroke:#5d6c75;stroke-width:.8}
.fan{fill:#e9eef4;stroke:#3f5f80;stroke-width:1.1}.camera{fill:#becbd1;stroke:#364b57;stroke-width:1.1}
.track{fill:#faf9f5;stroke:#263d42;stroke-width:1}
.flow{fill:none;stroke:#2d6fa3;stroke-width:1.6;stroke-dasharray:6 3;marker-end:url(#arr)}
.warn{fill:#f3c9bf;fill-opacity:.7;stroke:#a33d2a;stroke-width:1.2}
.dim{fill:none;stroke:#536b69;stroke-width:.7}.seam{fill:none;stroke:#2e4b4d;stroke-width:1;stroke-dasharray:5 2}
.old{fill:none;stroke:#b47a3c;stroke-width:1.1;stroke-dasharray:7 3}
text{font:10px sans-serif;fill:#3e5657}.h{font:bold 16px sans-serif;fill:#23393c}
.n{font:bold 9px sans-serif;fill:#284848;paint-order:stroke;stroke:#faf9f5;stroke-width:2.4;stroke-linejoin:round}
.m{font:10px sans-serif;fill:#2f5a5c;paint-order:stroke;stroke:#faf9f5;stroke-width:2.4}
"""


class Svg:
    def __init__(self, x, y, w, h):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.g, self.t = [], []

    def poly(self, pts, cls, closed=True):
        tag = 'polygon' if closed else 'polyline'
        self.g.append(f'<{tag} class="{cls}" points="{" ".join(f"{a:.2f},{b:.2f}" for a, b in pts)}"/>')

    def rect(self, u0, v0, u1, v1, cls, rx=0):
        self.g.append(f'<rect class="{cls}" x="{min(u0, u1):.2f}" y="{min(v0, v1):.2f}" width="{abs(u1 - u0):.2f}" '
                      f'height="{abs(v1 - v0):.2f}" rx="{rx}"/>')

    def circle(self, u, v, r, cls):
        self.g.append(f'<circle class="{cls}" cx="{u:.2f}" cy="{v:.2f}" r="{r:.2f}"/>')

    def line(self, pts, cls):
        self.poly(pts, cls, False)

    def text(self, u, v, s, cls='', anchor='start'):
        self.t.append(f'<text class="{cls}" x="{u:.1f}" y="{-v:.1f}" text-anchor="{anchor}">{html.escape(s)}</text>')

    def save(self, path, title):
        x, y, w, h = self.x, self.y, self.w, self.h
        doc = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x} {-y - h} {w} {h}" width="{w}" height="{h}">',
               f'<title>{html.escape(title)}</title><style>{STYLE}</style>',
               '<defs><marker id="arr" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" '
               'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#2d6fa3"/></marker></defs>',
               f'<rect class="bg" x="{x}" y="{-y - h}" width="{w}" height="{h}"/>',
               '<g transform="scale(1,-1)">', *self.g, '</g>', *self.t, '</svg>']
        Path(path).write_text('\n'.join(doc) + '\n')

    def scale_bar(self, u, v):
        self.line(((u, v), (u + 50, v)), 'dim')
        for e in (u, u + 50):
            self.line(((e, v - 3), (e, v + 3)), 'dim')
        self.text(u + 12, v + 6, '50 mm')


def proj(b, view):
    a, c = b['a'], b['b']
    if view == 'side':
        return a[0], a[2], c[0], c[2]
    if view == 'plan':
        return a[0], a[1], c[0], c[1]
    return a[1], a[2], c[1], c[2]                       # section: y right, z up


def side_shell(V, D):
    """Side silhouette of the plain internal shell (no form language): lower box between the cans,
    upper deck over the rear cans, roof over the front cans."""
    sx, z0, roof, fl = V['shell_x'], V['upper_z0'], V['roof'], D['floor']
    d1 = V['deck_z'][1]
    return [(-V['frame_out_x'], z0), (-V['frame_out_x'], d1), (V['pack'][1], d1), (V['pack'][1], roof),
            (V['frame_out_x'], roof), (V['frame_out_x'], z0), (sx, z0), (sx, fl), (-sx, fl), (-sx, z0)]


def draw_layout(V, D, B, C, stem):
    by = {b['n']: b for b in B}
    names = {'PDN core': 'PDN core', 'PDN2': f'PDN2 {V["pdn2_L"]:.0f}', 'Logic': 'Logic', 'Orange Pi': 'Orange Pi',
             'Rear breakout': 'Rear breakout', 'Front breakout': 'Front breakout', 'Inlet fan': 'Inlet fan',
             'Exhaust fan': 'Exhaust fan', 'Core sink': 'core sink'}
    order = ['frame', 'deck', 'pack', 'board', 'sink', 'fan', 'camera']
    # ---- side
    s = Svg(-390, -335, 825, 533)
    s.line(((-376, -297.4), (420, -297.4)), 'ground')
    for poly in side_shapes('leg', 'rounded_tray_side.svg'):
        s.poly(poly, 'leg')
    for sgn in (-1, 1):
        s.rect(sgn * V['can_x0'], -V['can_r'], sgn * V['frame_in_x'], V['can_r'], 'can', 4)
    s.poly(side_shell(V, D), 'shell')
    for k in order:
        for b in B:
            if b['kind'] == k:
                u0, v0, u1, v1 = proj(b, 'side')
                s.rect(u0, v0, u1, v1, k, 2 if k in ('pack', 'fan') else 0)
    tx = V['track_x']
    s.rect(tx[0], V['roof'] - V['dado'], tx[1], V['roof'], 'track')
    s.line(((tx[0], D['under_track']), (tx[1], D['under_track'])), 'seam')
    s.text(tx[0] + 2, V['roof'] + 6, f'T-track; parts below it stay under z {D["under_track"]:.1f}', 'm')
    lab = {'PDN core': (0, -36), 'PDN2': (None, 42), 'Logic': (None, 51), 'Orange Pi': (None, None),
           'Rear breakout': (-102.5, -38), 'Front breakout': (102.5, -40), 'Inlet fan': (None, 12),
           'Exhaust fan': (None, 12)}
    for n, (u, v) in lab.items():
        b = by[n]
        u = (b['a'][0] + b['b'][0]) / 2 if u is None else u
        v = (b['a'][2] + b['b'][2]) / 2 if v is None else v
        s.text(u, v, names[n], 'n', 'middle')
    s.text(-124, 96, 'M18 pack pair', 'n', 'middle')
    s.line(((95, 25), (60, 40), (-30, 30), (-100, 15)), 'flow')
    s.text(-374, 180, f'Small body, combined layout / Side elevation', 'h')
    s.text(-374, 164, f'x forward → · z up ↑ · right legs at stand · roof z {V["roof"]:.0f}, belly z {D["floor"]:.1f} '
           f'({D["height"]:.1f} tall) · blue: air path, front-left inlet to rear-right exhaust')
    s.scale_bar(372, -325)
    s.save(HERE / f'{stem}_side.svg', 'Small body layout side')
    # ---- plan
    p = Svg(-390, -225, 825, 450)
    for poly in side_shapes('leg', 'rounded_tray_plan.svg'):
        p.poly(poly, 'leg')
    for sgn in (-1, 1):
        for sy in (-1, 1):
            p.rect(sgn * V['can_x0'], sy * (V['roll_y'] - V['can_r']), sgn * V['frame_in_x'],
                   sy * (V['roll_y'] + V['can_r']), 'can', 3)
    ho = D['half_out']
    p.poly([(-V['shell_x'], -ho), (V['shell_x'], -ho), (V['shell_x'], ho), (-V['shell_x'], ho)], 'shell')
    p.poly([(V['shell_x'], -ho), (V['frame_out_x'], -45), (V['frame_out_x'], 45), (V['shell_x'], ho)], 'shell2')
    for k in order:
        for b in B:
            if b['kind'] == k and k not in ('pack',):
                u0, v0, u1, v1 = proj(b, 'plan')
                p.rect(u0, v0, u1, v1, 'ref' if k == 'deck' else k, 2 if k == 'fan' else 0)
    for b in B:
        if b['kind'] == 'pack':
            u0, v0, u1, v1 = proj(b, 'plan')
            p.rect(u0, v0, u1, v1, 'ref', 3)
    for ty in (-1, 1):
        p.rect(tx[0], ty * V['track_y'] - 9.725, tx[1], ty * V['track_y'] + 9.725, 'ref')
    for n in ('PDN core', 'PDN2', 'Logic', 'Orange Pi', 'Rear breakout', 'Front breakout', 'Inlet fan', 'Exhaust fan'):
        b = by[n]
        u, v = (b['a'][0] + b['b'][0]) / 2, (b['a'][1] + b['b'][1]) / 2
        if n == 'PDN core':
            v = -12
        if n == 'Orange Pi':
            v = 46
        if n == 'Logic':
            v = -30
        p.text(u, v, names[n], 'n', 'middle')
    p.line(((80, 62), (40, 20), (-20, -38), (-80, -58)), 'flow')
    p.text(-124, 105, 'M18 packs (dashed, above the deck)', 'n', 'middle')
    p.text(-374, 205, 'Small body, combined layout / Plan', 'h')
    p.text(-374, 189, f'x forward → · y left ↑ · boards projected through the roof · width {D["width"]:.1f} '
           f'(core 130 + 2 + 2.4 skin per side) · dashed bands: T-track')
    p.scale_bar(372, -215)
    p.save(HERE / f'{stem}_plan.svg', 'Small body layout plan')
    # ---- three sections
    q = Svg(-330, -100, 900, 300)
    for i, (xs, title) in enumerate(((-100, 'x = −100, under the packs'), (0, 'x = 0, narrowest and tallest stack'),
                                     (75, 'x = 75, logic and inlet'))):
        du = -170 + i * 300
        def sh(pts):
            return [(u + du, v) for u, v in pts]
        sec = section_outline(V, D, xs)
        q.poly(sh(sec), 'shell')
        for b in B:
            if b['a'][0] <= xs <= b['b'][0] and b['kind'] in ('board', 'sink', 'fan', 'deck', 'pack'):
                u0, v0, u1, v1 = proj(b, 'section')
                cls = b['kind']
                q.rect(u0 + du, v0, u1 + du, v1, cls, 0)
                if b['kind'] in ('board', 'fan'):
                    q.text(du + (u0 + u1) / 2, (v0 + v1) / 2, names.get(b['n'], b['n']), 'n', 'middle')
        if V['track_x'][0] <= xs <= V['track_x'][1]:
            for ty in (-1, 1):
                q.rect(du + ty * V['track_y'] - 9.725, V['roof'] - V['dado'], du + ty * V['track_y'] + 9.725,
                       V['roof'], 'track')
        q.text(du, -92, title, 'm', 'middle')
        if abs(xs) < V['can_x0']:
            for sy in (-1, 1):
                q.circle(du + sy * V['roll_y'], 0, V['can_r'], 'ref')
        if xs == 0:
            # earlier wide bodies at the same cut, for scale
            q.rect(du - 100.3, -76.625, du + 100.3, 88, 'old', 18)
            q.text(du + 104, 80, 'rounded tray', 'm')
            q.text(du + 104, 69, '200.6 × 164.6', 'm')
            q.rect(du - 85, -76.625, du + 85, 70, 'old', 14)
            q.text(du + 104, -60, 'upright PDN2 study', 'm')
            q.text(du + 104, -71, '170 × 146.6', 'm')
        if xs == 0:
            ho = D['half_out']
            q.line(((du - ho, V['roof'] + 22), (du + ho, V['roof'] + 22)), 'dim')
            q.text(du, V['roof'] + 26, f'{D["width"]:.1f} wide', 'm', 'middle')
            q.line(((du - ho - 40, D['floor']), (du - ho - 40, V['roof'])), 'dim')
            q.text(du - ho - 43, 10, f'{D["height"]:.1f} high', 'm', 'end')
    q.text(-320, 185, 'Small body, combined layout / Sections, looking aft', 'h')
    q.text(-320, 170, '+y → · z up ↑ · the right side (−y) holds the upright PDN2 and the exhaust · dashed circles: '
           'roll cans beyond (r 45.2 on y ±68) · orange: earlier bodies')
    q.scale_bar(500, -80)
    q.save(HERE / f'{stem}_section.svg', 'Small body layout sections')


def section_outline(V, D, x):
    """Plain internal-shell section (no form language): flat roof or deck, R14 shoulder, vertical flank, R8 belly."""
    ho, fl = D['half_out'], D['floor']
    top = V['deck_z'][1] if x < V['pack'][1] else V['roof']
    pts = []
    import math
    r1, r2 = 14.0, 8.0
    for k in range(9):
        t = math.pi / 2 * k / 8
        pts.append((ho - r1 + r1 * math.sin(t), top - r1 + r1 * math.cos(t)))
    for k in range(9):
        t = math.pi / 2 * k / 8
        pts.append((ho - r2 + r2 * math.cos(t), fl + r2 - r2 * math.sin(t)))
    right = pts
    return right + [(-u, v) for u, v in reversed(right)]


def variants(V0):
    """How PDN2 length changes the body: 90, 100, 121."""
    out = {}
    for L in (90.0, 100.0, 121.0):
        V = dict(V0)
        V['pdn2_L'] = L
        D, B = derive(V)
        by = {b['n']: b for b in B}
        p2, lg = by['PDN2'], by['Logic']
        clash = p2['b'][0] - lg['a'][0]                 # positive: PDN2 front runs under the logic
        res = dict(pdn2_x=(round(p2['a'][0], 2), round(p2['b'][0], 2)), gap_to_logic=round(-clash, 2))
        if clash > 0:
            # Options: lift the logic over the PDN2 top (+1 air), which lifts the roof by the same amount,
            # or keep the roof and push the logic forward over the front frame (it collides with the frame top).
            # with the logic sink turned to the left half, only the logic PCB has to clear the PDN2 top
            lift = by['PDN2']['b'][2] + 1.0 - lg['a'][2]
            res['logic_lift'] = round(lift, 2)
            res['roof_if_lifted'] = round(V['roof'] + lift, 2)
            res['logic_front_if_slid'] = round(lg['b'][0] + clash + 2.0, 2)
            res['frame_in'] = V['frame_in_x']
        out[f'{L:.0f}'] = res
    return out


def draw_variants(V0, R):
    s = Svg(-75, -150, 430, 640)
    for key, dv in (('90', 300), ('100', 105), ('121', -90)):
        V = dict(V0)
        V['pdn2_L'] = float(key)
        D, B = derive(V)
        by = {b['n']: b for b in B}
        for b in B:
            if b['n'] in ('PDN2', 'Logic', 'Logic sink', 'PDN core', 'Front breakout', 'Inlet fan'):
                u0, v0, u1, v1 = proj(b, 'side')
                s.rect(u0, v0 + dv, u1, v1 + dv, b['kind'])
        s.rect(V['can_x0'], -V['can_r'] + dv, V['frame_in_x'], V['can_r'] + dv, 'can', 3)
        s.rect(V['frame_in_x'], V['frame_z'][0] + dv, V['frame_out_x'], V['frame_z'][1] + dv, 'frame')
        s.line(((-70, V['deck_z'][1] + dv), (V['pack'][1], V['deck_z'][1] + dv), (V['pack'][1], V['roof'] + dv),
                (175, V['roof'] + dv)), 'shell2')
        s.line(((-70, D['floor'] + dv), (V['shell_x'], D['floor'] + dv)), 'shell2')
        s.text(-30, 30 + dv, f'PDN2 {key}', 'n', 'middle')
        r = R[key]
        if r['gap_to_logic'] < 0:
            p2, lg = by['PDN2'], by['Logic']
            s.rect(lg['a'][0], lg['a'][2] + dv, p2['b'][0], p2['b'][2] + dv, 'warn')
            k = r['logic_lift']
            s.rect(lg['a'][0], lg['a'][2] + k + dv, lg['b'][0], lg['b'][2] + k + dv, 'old')
            s.line(((V['pack'][1], r['roof_if_lifted'] + dv), (175, r['roof_if_lifted'] + dv)), 'old')
            msg = [f'PDN2 {key}: front end at x {r["pdn2_x"][1]:.0f} runs {-r["gap_to_logic"]:.0f} under the logic.',
                   f'Lift the logic {k:.0f} (orange) and the roof goes to {r["roof_if_lifted"]:.0f}; sliding the',
                   f'logic forward instead puts its front at x {r["logic_front_if_slid"]:.0f}, through the front frame.']
        else:
            msg = [f'PDN2 {key}: x {r["pdn2_x"][0]:.0f} to {r["pdn2_x"][1]:.0f}; {r["gap_to_logic"]:.0f} mm to the logic.',
                   'Body unchanged.' + (' The extra 10 mm is plug room in front of PDN2.' if key == '90' else '')]
        for n, m in enumerate(msg):
            s.text(-70, dv + 128 - 12 * n, m, 'm')
    s.text(-70, 470, 'PDN2 length and the body', 'h')
    s.text(-70, 455, 'side, x −70 to 175 · PDN2 starts at the pack front, x −55')
    s.scale_bar(290, -140)
    s.save(HERE / 'pdn2_length.svg', 'PDN2 length variants')


if __name__ == '__main__':
    D, B = derive(V)
    C = checks(V, D, B)
    C['pdn2_variants'] = variants(V)
    json.dump(dict(params={k: dict(value=V[k], kind=PAR[k][1], basis=PAR[k][2]) for k in PAR},
                   derived=D, boxes=B), open(HERE / 'layout.json', 'w'), indent=1)
    json.dump(C, open(HERE / 'checks.json', 'w'), indent=1)
    draw_layout(V, D, B, C, 'layout')
    draw_variants(V, C['pdn2_variants'])
    print(json.dumps(dict(derived={k: (round(v, 2) if isinstance(v, float) else v) for k, v in D.items()}), indent=None))
    print(json.dumps(C, indent=1))
